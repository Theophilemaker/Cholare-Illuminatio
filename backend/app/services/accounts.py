from datetime import timedelta

from fastapi import Request, Response
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.deps import (COOKIE, IDLE_HOURS, REMEMBER_DAYS, client_ip, is_full_access, is_leader, is_member, now, permissions_of)
from ..core.security import new_token, token_hash
from ..models import LoginSession, OneTimeToken, Role, SecurityEvent, User, UserRole
from .emailer import send
from .notify import is_alum, notify, users_with
from .texts import say


def user_out(u: User) -> dict:
    return {
        "id": u.id, "email": u.email, "full_name": u.full_name, "phone": u.phone,
        "preferred_name": (u.profile.preferred_name if u.profile else "") or u.full_name.split(" ")[0],
        "photo_id": u.photo_id, "account_status": u.account_status, "membership_status": u.membership_status,
        "membership_number": u.membership_number, "joined_on": u.joined_on, "email_verified": bool(u.email_verified_at),
        "section": {"id": u.section.id, "name": u.section.name} if u.section else None,
        "family": {"id": u.family.id, "name": u.family.name} if u.family else None,
        "roles": [{"code": r.role_code, "name": r.role.name} for r in sorted(u.roles, key=lambda r: r.role.position)],
        "permissions": sorted(permissions_of(u)), "is_full_access": is_full_access(u), "is_leader": is_leader(u),
        "is_member": is_member(u), "is_alum": is_alum(u), "must_change_password": u.must_change_password, "totp_enabled": u.totp_enabled,
        "public_leader": u.public_leader, "has_password": bool(u.password_hash), "email_updates": u.email_updates, "language": u.language,
    }


def start_session(db: Session, user: User, request: Request, response: Response, remember: bool, mfa_passed: bool) -> None:
    """A new token is issued at every sign-in, so an old one can never be reused."""
    token = new_token()
    life = timedelta(days=REMEMBER_DAYS) if remember else timedelta(hours=IDLE_HOURS * 2)
    db.execute(delete(LoginSession).where(LoginSession.expires_at < now()))
    db.add(LoginSession(user_id=user.id, token_hash=token_hash(token), remember=remember, mfa_passed=mfa_passed,
                        user_agent=request.headers.get("user-agent", "")[:255], ip=client_ip(request), expires_at=now() + life))
    if mfa_passed:
        user.last_login_at = now()
        security_event(db, user, "signed_in", request)
    db.commit()
    response.set_cookie(COOKIE, token, max_age=int(life.total_seconds()) if remember else None, httponly=True, samesite="lax",
                        secure=get_settings().is_production, path="/")


def device(ua: str) -> str:
    """Only the kind of browser and system, without exact versions."""
    b = next((n for k, n in (("Edg", "Edge"), ("OPR", "Opera"), ("SamsungBrowser", "Samsung"), ("Chrome", "Chrome"), ("Firefox", "Firefox"), ("Safari", "Safari")) if k in ua), "Browser")
    o = next((n for k, n in (("Android", "Android"), ("iPhone", "iPhone"), ("iPad", "iPad"), ("Windows", "Windows"), ("Mac", "Mac"), ("Linux", "Linux")) if k in ua), "")
    return f"{b}, {o}" if o else b


def security_event(db: Session, user: User | None, kind: str, request: Request | None) -> None:
    """The caller saves it. A sign-in on a new kind of device is told to the person."""
    from .notify import notify
    E, d = SecurityEvent, device(request.headers.get("user-agent", "")) if request else ""
    if kind == "signed_in" and user.last_login_at and db.scalar(select(E.id).where(E.user_id == user.id, E.kind == "signed_in").limit(1)) and not db.scalar(select(E.id).where(E.user_id == user.id, E.kind == "signed_in", E.device == d).limit(1)):
        notify(db, [user], "New sign-in to your account", d, "/dashboard/security")
    db.add(E(user_id=user.id if user else None, kind=kind, device=d, ip=client_ip(request) if request else ""))


def end_sessions(db: Session, user_id, keep=None) -> None:
    q = delete(LoginSession).where(LoginSession.user_id == user_id)
    if keep:
        q = q.where(LoginSession.id != keep)
    db.execute(q)


def issue_token(db: Session, user: User, purpose: str, life: timedelta) -> str:
    db.execute(update(OneTimeToken).where(OneTimeToken.user_id == user.id, OneTimeToken.purpose == purpose,
                                          OneTimeToken.used_at.is_(None)).values(used_at=now()))
    token = new_token()
    db.add(OneTimeToken(token_hash=token_hash(token), user_id=user.id, purpose=purpose, expires_at=now() + life))
    db.commit()
    return token


def consume_token(db: Session, token: str, purpose: str) -> User | None:
    """Single use: the UPDATE succeeds for one request only, even if two arrive together."""
    uid = db.execute(update(OneTimeToken).where(OneTimeToken.token_hash == token_hash(token), OneTimeToken.purpose == purpose,
                                                OneTimeToken.used_at.is_(None), OneTimeToken.expires_at > now())
                     .values(used_at=now()).returning(OneTimeToken.user_id)).scalar()
    return db.get(User, uid) if uid else None


def send_verification(db: Session, user: User) -> str:
    # The token sits after '#', so it never reaches server logs or other sites.
    link = f"{get_settings().app_url}/verify-email#{issue_token(db, user, 'verify', timedelta(hours=24))}"
    n = user.language
    return send(db, user.email, "verify", say(db, n, "verify.title"), [say(db, n, "hello", name=user.full_name), say(db, n, "verify"), say(db, n, "verify.ignore")], (say(db, n, "verify.button"), link))


def send_reset(db: Session, user: User) -> str:
    link = f"{get_settings().app_url}/reset-password#{issue_token(db, user, 'reset', timedelta(hours=1))}"
    n = user.language
    return send(db, user.email, "reset", say(db, n, "reset.title"), [say(db, n, "hello", name=user.full_name), say(db, n, "reset"), say(db, n, "reset.ignore")], (say(db, n, "reset.button"), link))


def announce_application(db: Session, user: User) -> None:
    people = users_with(db, "members.manage")
    notify(db, people, "New membership application", f"{user.full_name} is waiting for review.", "/dashboard/admin/members")
    db.commit()
    n = user.language
    send(db, user.email, "received", say(db, n, "received.title"), [say(db, n, "hello", name=user.full_name), say(db, n, "received")], (say(db, n, "open"), get_settings().app_url + "/dashboard/profile"))


def give_role(db: Session, user: User, code: str) -> None:
    if code not in {r.role_code for r in user.roles}:
        user.roles.append(UserRole(role=db.get(Role, code), role_code=code))


def full_access_count(db: Session) -> int:
    return len({u for u in db.scalars(select(User).where(User.account_status == "active")) if is_full_access(u)})
