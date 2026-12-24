"""Shared request helpers: who is calling, what may they do, how often, and the audit trail."""
import hmac
import uuid
from datetime import UTC, date, datetime, timedelta
from time import monotonic

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from ..models import AuditLog, LoginSession, User
from .config import get_settings
from .db import SessionLocal, get_db
from .permissions import PERMISSIONS
from .security import token_hash

COOKIE = "cims_session"
IDLE_HOURS = 12          # normal session: signed out after 12 hours without activity
REMEMBER_DAYS = 30       # "Remember me"


def now() -> datetime:
    return datetime.now(UTC)


def client_ip(request: Request) -> str:
    """Behind the website, Vercel shows us the website's address. The website therefore sends the visitor's address with a shared secret."""
    secret = get_settings().proxy_secret
    if secret and hmac.compare_digest(request.headers.get("x-cims-proxy", "").encode(), secret.encode()):
        return request.headers.get("x-cims-client-ip", "")[:60]
    fwd = request.headers.get("x-forwarded-for", "")
    return (fwd.split(",")[0].strip() or (request.client.host if request.client else ""))[:60]


def rate_limit(db: Session, key: str, limit: int, seconds: int) -> None:
    """Counted in PostgreSQL, because serverless instances do not share memory."""
    count = db.execute(text("""
        insert into rate_limits (key, window_start, count) values (:k, now(), 1)
        on conflict (key) do update set
          count = case when rate_limits.window_start < now() - make_interval(secs => :s) then 1 else rate_limits.count + 1 end,
          window_start = case when rate_limits.window_start < now() - make_interval(secs => :s) then now() else rate_limits.window_start end
        returning count"""), {"k": key[:200], "s": seconds}).scalar_one()
    db.commit()
    if count > limit:
        raise HTTPException(429, "Too many attempts. Please wait a few minutes and try again.")


def permissions_of(user: User) -> set[str]:
    perms: set[str] = set()
    for ur in user.roles:
        if ur.role.is_full_access:
            return set(PERMISSIONS)
        perms.update(p.permission for p in ur.role.permissions)
    return perms


def is_full_access(user: User) -> bool:
    return any(ur.role.is_full_access for ur in user.roles)


def is_head(user: User) -> bool:
    """The President or the Admin."""
    return is_full_access(user) or any(ur.role_code == "president" for ur in user.roles)


def is_leader(user: User) -> bool:
    return any(ur.role.is_leadership for ur in user.roles)


def is_member(user: User) -> bool:
    return user.membership_status == "approved" and any(ur.role_code != "alumni" for ur in user.roles)


def load_session(request: Request, db: Session = Depends(get_db)) -> LoginSession | None:
    token = request.cookies.get(COOKIE)
    if not token:
        return None
    s = db.scalar(select(LoginSession).where(LoginSession.token_hash == token_hash(token)))
    if not s or s.expires_at < now():
        return None
    if not s.remember and s.last_seen_at < now() - timedelta(hours=IDLE_HOURS):
        return None
    if s.last_seen_at < now() - timedelta(minutes=5):
        s.last_seen_at = now()
        db.commit()
    return s


def optional_user(s: LoginSession | None = Depends(load_session), db: Session = Depends(get_db)) -> User | None:
    if not s or not s.mfa_passed:
        return None
    user = db.get(User, s.user_id)
    return user if user and user.account_status == "active" else None


def basic_user(user: User | None = Depends(optional_user)) -> User:
    """Signed in, even if a password change is still due. Used only by account endpoints."""
    if not user:
        raise HTTPException(401, "Please sign in.")
    return user


_maintenance = {"at": 0.0, "on": False}


def closed_for(user: User) -> bool:
    """During maintenance only the Admin works in CIMS. The setting is read again after ten seconds."""
    from ..services.site import get_group
    if monotonic() - _maintenance["at"] > 10 or not _maintenance["at"]:
        with SessionLocal() as db:
            _maintenance.update(at=monotonic(), on=get_group(db, "system").maintenance)
    return _maintenance["on"] and not is_full_access(user)


def current_user(user: User = Depends(basic_user)) -> User:
    if closed_for(user):
        raise HTTPException(503, {"code": "maintenance", "message": "CIMS is closed for maintenance. Please come back soon."})
    if user.must_change_password:
        raise HTTPException(403, {"code": "password_change_required", "message": "Choose a new password first."})
    return user


def member(user: User = Depends(current_user)) -> User:
    if not is_member(user):
        raise HTTPException(403, "This area opens when your membership is approved.")
    return user


def require(*perms: str):
    """Dependency: the user must hold every permission named."""
    for p in perms:
        assert p in PERMISSIONS, p

    def check(user: User = Depends(current_user)) -> User:
        if not set(perms) <= permissions_of(user):
            raise HTTPException(403, "Your role does not allow this action.")
        return user
    return check


def require_any(*perms: str):
    def check(user: User = Depends(current_user)) -> User:
        if not set(perms) & permissions_of(user):
            raise HTTPException(403, "Your role does not allow this action.")
        return user
    return check


def jsonable(obj, hide: tuple[str, ...] = ()) -> dict:
    out = {}
    for c in obj.__mapper__.column_attrs:
        v = getattr(obj, c.key)
        if c.key in hide:
            continue
        out[c.key] = v.isoformat() if isinstance(v, (datetime, date)) else str(v) if isinstance(v, uuid.UUID) else v
    return out


def audit(db: Session, actor: User | None, action: str, target_type: str = "", target_id="", summary: str = "",
          before: dict | None = None, after: dict | None = None, request: Request | None = None) -> None:
    db.add(AuditLog(actor_id=actor.id if actor else None, actor_name=actor.full_name if actor else "System", action=action,
                    target_type=target_type, target_id=str(target_id), summary=summary[:300], before=before, after=after,
                    ip=client_ip(request) if request else ""))
