"""For the developer of CIMS: is everything working, and which addresses does the API have? Values of secrets are never shown."""
import io
import json
import platform
import sys
import time
import zipfile
from datetime import timedelta
from decimal import Decimal
from importlib.metadata import version
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy import LargeBinary, func, select, text
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, is_full_access, now, rate_limit, require
from ...core.security import verify_password
from ...models import Base, User
from ...services import bucket

router = APIRouter(prefix="/admin/developer", tags=["Developer"])
CAN = require("developer.manage")
VERSION = "12.0"


@router.get("")
def status(request: Request, _: User = Depends(CAN), db: Session = Depends(get_db)):
    c, since = get_settings(), now() - timedelta(days=7)
    t = time.monotonic()
    db.execute(text("select 1"))
    ms = round((time.monotonic() - t) * 1000)
    count = lambda model, *w: db.scalar(select(func.count()).select_from(model).where(*w))  # noqa: E731
    have = db.scalar(text("select version_num from alembic_version"))
    files = sorted(p.name[:4] for p in (Path(__file__).parents[3] / "alembic" / "versions").glob("0*.py"))
    newest = files[-1] if files else have  # some hosts leave the folder out
    cron = db.scalar(select(func.max(m.JobRun.created_at)).where(m.JobRun.trigger == "schedule"))
    E, U, R = m.EmailLog, m.AIUsage, m.AutomationRun
    checks = [
        ("Database", True, f"{ms} ms"), ("Tables are up to date", have == newest, f"{have} / {newest}"),
        ("Email (SMTP)", c.smtp_configured, ""), ("Google sign-in", bool(c.google_client_id and c.google_client_secret), ""), ("Microsoft sign-in", bool(c.microsoft_client_id and c.microsoft_client_secret), ""),
        ("Daily run", bool(cron and cron > now() - timedelta(hours=30)), ""), ("Website and server share PROXY_SECRET", bool(c.proxy_secret) and bool(request.headers.get("x-cims-proxy")), ""),
        ("Key for secrets (APP_ENCRYPTION_KEY)", bool(c.app_encryption_key), ""), ("AI service", bool(count(m.AIProvider, m.AIProvider.is_enabled)), ""), ("Storage for files", True, c.storage_backend), ("Storage for private videos", bucket.ready(), ""), ("YouTube channel", bool(db.get(m.YouTubeChannel, 1)) and not db.get(m.YouTubeChannel, 1).problem, "")]
    return {"version": VERSION, "environment": c.environment, "python": sys.version.split()[0], "system": platform.system(), "fastapi": version("fastapi"), "sqlalchemy": version("sqlalchemy"), "cron_at": cron,
            "checks": [{"name": n, "ok": ok, "note": note} for n, ok, note in checks],
            "numbers": {"Size of the database in MB": round(db.scalar(text("select pg_database_size(current_database())")) / 1048576), "Emails that failed in 7 days": count(E, E.status == "failed", E.created_at > since),
                        "AI requests that failed in 7 days": count(U, U.ok.is_(False), U.created_at > since), "Automations that failed": count(R, R.status == "failed"),
                        "People signed in now": db.scalar(select(func.count(func.distinct(m.LoginSession.user_id))).where(m.LoginSession.last_seen_at > now() - timedelta(minutes=30)))}}


@router.get("/api")
def api_list(request: Request, _: User = Depends(CAN)):
    """Read from the running code, so it is always right."""
    out: dict[str, list] = {}
    for path, ops in request.app.openapi()["paths"].items():
        for method, o in ops.items():
            out.setdefault((o.get("tags") or ["Other"])[0], []).append({"method": method.upper(), "path": path, "text": (o.get("description") or o.get("summary") or "").split("\n")[0]})
    return [{"group": g, "items": v} for g, v in sorted(out.items())]


# ---------------------------------------------------------------- backup
class BackupIn(BaseModel):
    password: str = Field(max_length=200)


SKIP = {"login_sessions", "one_time_tokens", "rate_limits", "stored_files", "server_secrets", "push_subscriptions", "oauth_identities", "document_texts", "care_requests", "care_notes", "care_views", "poll_voters", "event_ratings"}


@router.post("/backup")
def backup(body: BackupIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """The records as one zip file, for the Admin only. Passwords, keys, files and private requests stay out. Neon keeps the complete backup."""
    if not is_full_access(user):
        raise HTTPException(403, "Only the Admin can do this.")
    rate_limit(db, f"backup:{user.id}", 5, 3600)
    if not user.password_hash or not verify_password(body.password, user.password_hash):
        raise HTTPException(422, {"field": "password", "message": "The password is not correct."})
    hide = lambda c: c.endswith(("_enc", "_hash", "_token", "_key")) or c.startswith("totp") or "password" in c or c == "card_code"  # noqa: E731
    buf, total = io.BytesIO(), 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for t in Base.metadata.sorted_tables:
            if t.name in SKIP:
                continue
            cols = [c for c in t.columns if not hide(c.name) and not isinstance(c.type, LargeBinary)]
            rows = [dict(r._mapping) for r in db.execute(select(*cols))]
            total += len(rows)
            z.writestr(f"{t.name}.json", json.dumps(jsonable_encoder(rows, custom_encoder={Decimal: str}), ensure_ascii=False, indent=1))
        z.writestr("README.txt", f"CIMS {VERSION}, {now():%Y-%m-%d %H:%M} UTC, {total} records.\nThis file contains private information of people. Keep it in a safe place.\nIt has no passwords, keys, pictures, files or private requests. The complete backup is in Neon.\n")
    if buf.tell() > 4_200_000:
        raise HTTPException(413, "The records are too large for one download. Use the backup of Neon.")
    audit(db, user, "system.backup", "system", "backup", f"{total} records", request=request)
    db.commit()
    return Response(buf.getvalue(), media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="cims-backup-{now():%Y-%m-%d}.zip"', "Cache-Control": "no-store"})
