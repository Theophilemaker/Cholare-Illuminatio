"""Copies of the records. Passwords, keys, pictures, files and private requests are never inside.
The weekly copy is encrypted and goes to the private storage, away from the database."""
import base64
import hashlib
import io
import json
import time
import zipfile
from datetime import timedelta
from decimal import Decimal

from cryptography.fernet import Fernet, InvalidToken
from fastapi.encoders import jsonable_encoder
from sqlalchemy import LargeBinary, select
from sqlalchemy.orm import Session

from .. import models as m
from ..core.config import get_settings
from ..core.deps import now
from ..core.security import _key_material
from ..models import Base
from . import bucket
from .images import FORMATS
from .storage import get_storage

SKIP = {"login_sessions", "one_time_tokens", "rate_limits", "stored_files", "server_secrets", "push_subscriptions", "oauth_identities", "document_texts", "care_requests", "care_notes", "care_views", "poll_voters",
        "election_voters", "election_ballots", "election_posts", "event_ratings", "security_events", "voice_recordings", "score_notes", "mentor_sessions", "backup_files", "info_answers"}
hidden = lambda c: c.endswith(("_enc", "_hash", "_token", "_key")) or c.startswith("totp") or "password" in c or c == "card_code"  # noqa: E731


def private(t) -> list:
    """Requests for support stay out of the copy."""
    r = m.Record.__table__
    if t.name == "records":
        return [t.c.centre != "inclusion"]
    return [t.c.record_id.in_(select(r.c.id).where(r.c.centre != "inclusion"))] if t.name.startswith("record_") else []


def make_zip(db: Session, version: str) -> tuple[bytes, int]:
    buf, counts = io.BytesIO(), {}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for t in Base.metadata.sorted_tables:
            if t.name in SKIP:
                continue
            rows = [dict(r._mapping) for r in db.execute(select(*[c for c in t.columns if not hidden(c.name) and not isinstance(c.type, LargeBinary)]).where(*private(t)))]
            counts[t.name] = len(rows)
            z.writestr(f"{t.name}.json", json.dumps(jsonable_encoder(rows, custom_encoder={Decimal: str}), ensure_ascii=False, indent=1))
        z.writestr("contents.json", json.dumps(counts))
        z.writestr("README.txt", f"CIMS {version}, {now():%Y-%m-%d %H:%M} UTC, {sum(counts.values())} records.\nThis file contains private information of people. Keep it in a safe place.\n"
                                 "It has no passwords, keys, pictures, files or private requests. The complete backup is in Neon.\n")
    return buf.getvalue(), sum(counts.values())


def _box() -> Fernet:
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(b"cims backup" + _key_material()).digest()))


def run(db: Session, version: str, trigger: str, keep: int = 8) -> m.BackupJob:
    job = m.BackupJob(trigger=trigger, status="failed")
    db.add(job)
    try:
        if not bucket.ready():
            raise RuntimeError("The storage keys are missing")
        data, job.records = make_zip(db, version)
        db.flush()
        sealed = _box().encrypt(data)
        key = f"backups/{now():%Y-%m-%d}-{job.id.hex[:12]}.cims"
        bucket.client().put_object(Bucket=get_settings().s3_bucket, Key=key, Body=sealed, ContentType="application/octet-stream")
        job.file_key, job.size, job.sha256, job.status = key, len(sealed), hashlib.sha256(sealed).hexdigest(), "ok"
    except Exception as e:
        job.error = str(e)[:200] if isinstance(e, RuntimeError) else type(e).__name__
    db.commit()
    if job.status == "ok":
        for old in db.scalars(select(m.BackupJob).where(m.BackupJob.status == "ok", m.BackupJob.file_key != "").order_by(m.BackupJob.created_at.desc()).offset(keep)).all():
            try:
                bucket.remove(old.file_key)
                old.file_key = ""
            except Exception:
                break  # try again next time
        db.commit()
    return job


def fetch(job: m.BackupJob) -> bytes:
    """The readable zip, only when the file is exactly the one that was written."""
    sealed = bucket.client().get_object(Bucket=get_settings().s3_bucket, Key=job.file_key)["Body"].read()
    if hashlib.sha256(sealed).hexdigest() != job.sha256:
        raise ValueError("The file was changed")
    try:
        return _box().decrypt(sealed)
    except InvalidToken:
        raise ValueError("The key of the server has changed")


def test(db: Session, job: m.BackupJob) -> bool:
    """Reads the copy back and counts every table. It never touches the live data."""
    try:
        z = zipfile.ZipFile(io.BytesIO(fetch(job)))
        counts = json.loads(z.read("contents.json"))
        job.test_ok = all(len(json.loads(z.read(f"{t}.json"))) == n for t, n in counts.items()) and sum(counts.values()) == job.records
        job.error = "" if job.test_ok else "The numbers do not fit"
    except Exception as e:
        job.test_ok, job.error = False, str(e)[:200] if isinstance(e, ValueError) else type(e).__name__
    job.tested_at = now()
    db.commit()
    return job.test_ok


# ---------------------------------------------------------------- pictures and files
FORMATS_BY_MIME = {mime: ext for mime, ext in FORMATS.values()}
PRIVATE = {"voice_recordings", "care_requests"}  # nobody but the few people concerned may keep these


def live_files(db: Session) -> dict[str, tuple[str, str]]:
    """Every picture and file that a record uses: key -> (where it lives, type)."""
    out = {}
    for t in Base.metadata.sorted_tables:
        if t.name not in PRIVATE and {"file_backend", "file_key"} <= set(t.columns.keys()):
            for b, k, mime in db.execute(select(t.c.file_backend, t.c.file_key, t.c.file_mime).where(t.c.file_key != "")):
                out[k] = (b, mime)
    A = m.MediaAsset
    for b, folder, widths, mime in db.execute(select(A.storage_backend, A.storage_key, A.widths, A.mime).where(A.deleted_at.is_(None))):
        out[f"{folder}/original.{FORMATS_BY_MIME.get(mime, 'jpg')}"] = (b, mime)
        for w in widths:
            out[f"{folder}/{w}.webp"] = (b, "image/webp")
    return out


def copy_key(key: str) -> str:
    return "backups/files/" + hashlib.sha256(key.encode()).hexdigest()


def copy_files(db: Session, seconds: float) -> dict:
    """Copies what has no copy yet, until the time is over. The next run goes on from there."""
    F, end, live = m.BackupFile, time.monotonic() + seconds, live_files(db)
    have = {f.key: f for f in db.scalars(select(F))}
    for f in have.values():  # what somebody deleted does not stay for ever
        if f.key in live:
            f.gone_at = None
        elif not f.gone_at:
            f.gone_at = now()
        elif f.gone_at < now() - timedelta(days=60) and time.monotonic() < end:
            bucket.remove(copy_key(f.key))
            db.delete(f)
    db.commit()
    todo = [(k, v) for k, v in live.items() if k not in have]
    done = missing = 0
    for k, (backend, mime) in todo:
        if time.monotonic() > end:
            break
        data = get_storage(backend).get(k)
        if data is None:
            missing += 1
            continue
        bucket.client().put_object(Bucket=get_settings().s3_bucket, Key=copy_key(k), Body=_box().encrypt(data), ContentType="application/octet-stream")
        db.add(F(key=k, backend=backend, mime=mime or "application/octet-stream", size=len(data), sha256=hashlib.sha256(data).hexdigest()))
        db.commit()
        done += 1
    return {"copied": done, "left": len(todo) - done - missing, "missing": missing}


def bring_back(db: Session, seconds: float) -> dict:
    """Writes back only a file that a record still uses and that is gone. A file that exists is never replaced."""
    F, end, live = m.BackupFile, time.monotonic() + seconds, live_files(db)
    back = failed = looked = 0
    rows = [f for f in db.scalars(select(F).order_by(F.key)) if f.key in live]
    for f in rows:
        if time.monotonic() > end:
            break
        looked += 1
        st = get_storage(live[f.key][0])
        if st.get(f.key) is not None:
            continue
        try:
            data = _box().decrypt(bucket.client().get_object(Bucket=get_settings().s3_bucket, Key=copy_key(f.key))["Body"].read())
            if hashlib.sha256(data).hexdigest() != f.sha256:
                raise ValueError
            st.put(f.key, data, f.mime)
            back += 1
        except Exception:
            failed += 1
    return {"back": back, "failed": failed, "left": len(rows) - looked}


def file_state(db: Session) -> dict:
    live, F = live_files(db), m.BackupFile
    sizes = dict(db.execute(select(F.key, F.size)).all())
    return {"all": len(live), "copied": sum(k in sizes for k in live), "size": sum(sizes.values())}
