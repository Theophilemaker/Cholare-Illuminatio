"""Notifications on the phone or computer, also when CIMS is closed (Web Push, RFC 8291 and VAPID).

Only a short title goes out, in the person's language. The text itself stays in CIMS, because a locked screen can be read by others."""
import base64
import json
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path
from time import time
from urllib.parse import urlsplit

import httpx
import jwt
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from sqlalchemy import delete, event, select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.db import SessionLocal
from ..core.security import decrypt, encrypt
from ..models import PushSubscription, ServerSecret, User

log = logging.getLogger("cims.push")
# The browser gives the address. Only the real push services are accepted, so nobody can make CIMS call another server.
HOSTS = re.compile(r"^(fcm\.googleapis\.com|(.+\.)?push\.services\.mozilla\.com|(.+\.)?notify\.windows\.com|(.+\.)?push\.apple\.com)$")
WORDS: dict[str, dict[str, str]] = json.loads((Path(__file__).parent.parent / "notification_translations.json").read_text("utf-8"))
QUIET = ("/dashboard/care", "/dashboard/admin/followup")  # nothing about these on a locked screen
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()  # noqa: E731
raw = lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))  # noqa: E731


def good_address(url: str) -> bool:
    u = urlsplit(url)
    return u.scheme == "https" and u.port in (None, 443) and not u.username and bool(HOSTS.match(u.hostname or ""))


def keys(db: Session) -> tuple[ec.EllipticCurvePrivateKey, str]:
    """The key pair of this website. It is made once and kept encrypted."""
    row = db.get(ServerSecret, "vapid")
    if row:
        try:
            pem = decrypt(row.value_enc)
            k = serialization.load_pem_private_key(pem.encode(), None)
            return k, b64(k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
        except Exception:  # APP_ENCRYPTION_KEY has changed: start again, and the phones subscribe again
            db.execute(delete(PushSubscription))
            db.delete(row)
            db.flush()
    k = ec.generate_private_key(ec.SECP256R1())
    pem = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    db.add(ServerSecret(key="vapid", value_enc=encrypt(pem)))
    db.commit()
    return k, b64(k.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))


def seal(payload: bytes, p256dh: str, auth: str) -> bytes:
    """Encrypts for one browser. The push service cannot read it."""
    theirs = raw(p256dh)
    mine = ec.generate_private_key(ec.SECP256R1())
    my_pub = mine.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    shared = mine.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), theirs))
    derive = lambda salt, info, key, n: HKDF(hashes.SHA256(), n, salt, info).derive(key)  # noqa: E731
    ikm, salt = derive(raw(auth), b"WebPush: info\x00" + theirs + my_pub, shared, 32), os.urandom(16)
    box = AESGCM(derive(salt, b"Content-Encoding: aes128gcm\x00", ikm, 16)).encrypt(derive(salt, b"Content-Encoding: nonce\x00", ikm, 12), payload + b"\x02", None)
    return salt + (4096).to_bytes(4, "big") + bytes([len(my_pub)]) + my_pub + box


def in_words(title: str, lang: str) -> str:
    d = WORDS.get(lang, {})
    if title in d:
        return d[title]
    head, sep, rest = title.partition(": ")
    if sep and head in d:
        return f"{d[head]}: {rest}"
    for en, t in d.items():
        if "{0}" in en and (g := re.fullmatch(".+".join(map(re.escape, en.split("{0}"))).replace(".+", "(.+)"), title)):
            return t.replace("{0}", g[1])
    return title


def send_all(items: list[tuple]) -> None:
    """items: (user id, title, address). Dead subscriptions are removed. A failure never disturbs the work of the person."""
    with SessionLocal() as db:
        subs = db.execute(select(PushSubscription, User.language).join(User, User.id == PushSubscription.user_id).where(PushSubscription.user_id.in_({i[0] for i in items}), User.account_status == "active")).all()
        if not subs:
            return
        key, pub = keys(db)
        by: dict = {}
        for uid, title, url in items:
            by.setdefault(uid, []).append((title, url))
        jobs = []
        for s, lang in subs:
            mine = by[s.user_id]
            title, url = mine[0]
            if url.startswith(QUIET):
                title = "New private message in CIMS"
            text = in_words(title, lang) if len(mine) == 1 else in_words("New messages in CIMS", lang)
            jobs.append((s.id, s.endpoint, s.p256dh, s.auth, json.dumps({"title": text, "url": url if len(mine) == 1 and url.startswith("/") else "/dashboard/notifications"}, ensure_ascii=False).encode()))

        def one(j):
            sid, endpoint, p256dh, auth, body = j
            try:
                u = urlsplit(endpoint)
                token = jwt.encode({"aud": f"{u.scheme}://{u.netloc}", "exp": int(time()) + 43200, "sub": get_settings().app_url if get_settings().app_url.startswith("https") else "mailto:info@choraleilluminatio.rw"}, key, algorithm="ES256")
                r = httpx.post(endpoint, content=seal(body, p256dh, auth), headers={"TTL": "86400", "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", "Authorization": f"vapid t={token}, k={pub}"}, timeout=4, follow_redirects=False)
                return sid if r.status_code in (404, 410) else None
            except Exception as e:
                log.warning("Push failed: %s", type(e).__name__)
        pool = ThreadPoolExecutor(max_workers=24)
        done, _ = wait([pool.submit(one, j) for j in jobs[:600]], timeout=8)  # the person who saved something never waits longer
        pool.shutdown(wait=False, cancel_futures=True)
        dead = [x for f in done if (x := f.result())]
        if dead:
            db.execute(delete(PushSubscription).where(PushSubscription.id.in_(dead)))
            db.commit()


@event.listens_for(Session, "after_commit")
def after_commit(db: Session) -> None:
    items = db.info.pop("push", None)
    if items:
        try:
            send_all(items)
        except Exception as e:
            log.error("Push stopped: %s", type(e).__name__)


@event.listens_for(Session, "after_rollback")
def after_rollback(db: Session) -> None:
    db.info.pop("push", None)
