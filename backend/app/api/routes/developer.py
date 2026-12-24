"""For the developer of CIMS: is everything working, and which addresses does the API have? Values of secrets are never shown."""
import platform
import sys
import time
from datetime import timedelta
from importlib.metadata import version
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import now, require
from ...models import User
from ...services import bucket

router = APIRouter(prefix="/admin/developer", tags=["Developer"])
CAN = require("developer.manage")
VERSION = "11.0"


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
