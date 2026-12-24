"""Copies of the records. Passwords, keys, pictures, files and private requests are never inside.
The weekly copy is encrypted and goes to the private storage, away from the database."""
import base64
import hashlib
import io
import json
import zipfile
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

SKIP = {"login_sessions", "one_time_tokens", "rate_limits", "stored_files", "server_secrets", "push_subscriptions", "oauth_identities", "document_texts", "care_requests", "care_notes", "care_views", "poll_voters",
        "election_voters", "election_ballots", "election_posts", "event_ratings", "security_events", "voice_recordings", "score_notes", "mentor_sessions"}
hidden = lambda c: c.endswith(("_enc", "_hash", "_token", "_key")) or c.startswith("totp") or "password" in c or c == "card_code"  # noqa: E731


def make_zip(db: Session, version: str) -> tuple[bytes, int]:
    buf, counts = io.BytesIO(), {}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for t in Base.metadata.sorted_tables:
            if t.name in SKIP:
                continue
            rows = [dict(r._mapping) for r in db.execute(select(*[c for c in t.columns if not hidden(c.name) and not isinstance(c.type, LargeBinary)]))]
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
