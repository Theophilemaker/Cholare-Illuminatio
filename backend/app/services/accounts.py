from datetime import timedelta

from fastapi import Request, Response
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.deps import (COOKIE, IDLE_HOURS, REMEMBER_DAYS, client_ip, is_full_access, is_leader, is_member, now, permissions_of)
from ..core.security import new_token, token_hash
from ..models import LoginSession, OneTimeToken, Role, User, UserRole
from .emailer import send
from .notify import notify, users_with


def user_out(u: User) -> dict:
    return {
        "id": u.id, "email": u.email, "full_name": u.full_name, "phone": u.phone,
        "preferred_name": (u.profile.preferred_name if u.profile else "") or u.full_name.split(" ")[0],
        "photo_id": u.photo_id, "account_status": u.account_status, "membership_status": u.membership_status,
        "membership_number": u.membership_number, "joined_on": u.joined_on, "email_verified": bool(u.email_verified_at),
        "family": {"id": u.family.id, "name": u.family.name} if u.family else None,
        "roles": [{"code": r.role_code, "name": r.role.name} for r in sorted(u.roles, key=lambda r: r.role.position)],
        "permissions": sorted(permissions_of(u)), "is_full_access": is_full_access(u), "is_leader": is_leader(u),
        "is_member": is_member(u), "must_change_password": u.must_change_password, "totp_enabled": u.totp_enabled,
        "has_password": bool(u.password_hash), "email_updates": u.email_updates,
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
    db.commit()
    response.set_cookie(COOKIE, token, max_age=int(life.total_seconds()) if remember else None, httponly=True, samesite="lax",
                        secure=get_settings().is_production, path="/")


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
    return send(db, user.email, "verify", "Confirm your email for CIMS",
                [f"Hello {user.full_name},", "Please confirm this email address. The link works once and expires in 24 hours.",
                 "If you did not create a CIMS account, you can ignore this message."], ("Confirm my email", link))


def send_reset(db: Session, user: User) -> str:
    link = f"{get_settings().app_url}/reset-password#{issue_token(db, user, 'reset', timedelta(hours=1))}"
    return send(db, user.email, "reset", "Reset your CIMS password",
                [f"Hello {user.full_name},", "Use this link to choose a new password. It works once and expires in 1 hour.",
                 "If you did not ask for this, your password is unchanged and you can ignore this message."], ("Choose a new password", link))


def announce_application(db: Session, user: User) -> None:
    people = users_with(db, "members.manage")
    notify(db, people, "New membership application", f"{user.full_name} is waiting for review.", "/dashboard/admin/members")
    db.commit()


def give_role(db: Session, user: User, code: str) -> None:
    if code not in {r.role_code for r in user.roles}:
        user.roles.append(UserRole(role=db.get(Role, code), role_code=code))


def full_access_count(db: Session) -> int:
    return len({u for u in db.scalars(select(User).where(User.account_status == "active")) if is_full_access(u)})
