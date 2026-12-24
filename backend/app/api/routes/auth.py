from datetime import timedelta
from typing import Literal
from uuid import UUID

import pyotp
import segno
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import COOKIE, audit, basic_user, client_ip, current_user, load_session, now, optional_user, rate_limit
from ...core.security import check_password_strength, decrypt, encrypt, hash_password, verify_password
from ...models import LoginSession, MemberProfile, OAuthIdentity, SecurityEvent, User, UserPreference
from ...services.accounts import (announce_application, consume_token, end_sessions, security_event, send_reset, send_verification, start_session,
                                  user_out)
from ...services.groups import leads
from ...services.site import get_group

router = APIRouter(prefix="/auth", tags=["Authentication"])
Phone = Field(min_length=7, max_length=30, pattern=r"^\+?[0-9 ()\-]{7,30}$")


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=3, max_length=120)
    email: EmailStr
    phone: str = Phone
    password: str
    accept_terms: bool
    email_updates: bool = False
    language: Literal["en", "rw", "fr", "sw"] = "en"

    @field_validator("full_name")
    @classmethod
    def tidy(cls, v):
        return " ".join(v.split())


@router.get("/providers")
def providers():
    c = get_settings()
    return {"google": bool(c.google_client_id and c.google_client_secret),
            "microsoft": bool(c.microsoft_client_id and c.microsoft_client_secret), "email": c.smtp_configured}


@router.post("/register", status_code=201)
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    rate_limit(db, f"register:{client_ip(request)}", 10, 3600)
    if not get_group(db, "system").registration_open:
        raise HTTPException(403, "Registration is closed at the moment.")
    if not body.accept_terms:
        raise HTTPException(422, {"field": "accept_terms", "message": "Please accept the terms to continue."})
    check_password_strength(body.password, body.full_name, body.email)
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, {"field": "email", "message": "This email already has an account. Sign in or reset your password."})
    user = User(email=email, full_name=body.full_name, phone=body.phone, password_hash=hash_password(body.password),
                email_updates=body.email_updates, language=body.language, terms_accepted_at=now(), profile=MemberProfile())
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, {"field": "email", "message": "This email already has an account."})
    audit(db, user, "account.registered", "user", user.id, "Registered with email", request=request)
    db.commit()
    return {"email_status": send_verification(db, user)}


class TokenIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)


@router.post("/verify-email")
def verify_email(body: TokenIn, request: Request, db: Session = Depends(get_db)):
    rate_limit(db, f"verify:{client_ip(request)}", 30, 3600)
    user = consume_token(db, body.token, "verify")
    if not user:
        db.rollback()
        raise HTTPException(400, "This link has expired or was already used. Ask for a new one from the sign-in page.")
    first = user.email_verified_at is None
    user.email_verified_at = user.email_verified_at or now()
    db.commit()
    if first and user.membership_status == "pending":
        announce_application(db, user)
    return {"ok": True}


class EmailIn(BaseModel):
    email: EmailStr


@router.post("/resend-verification")
def resend(body: EmailIn, request: Request, db: Session = Depends(get_db)):
    email = body.email.lower()
    rate_limit(db, f"resend:{client_ip(request)}", 10, 3600)
    rate_limit(db, f"resend:{email}", 3, 3600)
    user = db.scalar(select(User).where(User.email == email))
    if user and not user.email_verified_at:
        send_verification(db, user)
    return {"ok": True}


@router.post("/forgot-password")
def forgot(body: EmailIn, request: Request, db: Session = Depends(get_db)):
    """Same answer whether or not the account exists."""
    email = body.email.lower()
    rate_limit(db, f"forgot:{client_ip(request)}", 10, 3600)
    rate_limit(db, f"forgot:{email}", 3, 3600)
    user = db.scalar(select(User).where(User.email == email, User.account_status == "active"))
    if user:
        send_reset(db, user)
    return {"ok": True}


class ResetIn(TokenIn):
    password: str


@router.post("/reset-password")
def reset(body: ResetIn, request: Request, db: Session = Depends(get_db)):
    rate_limit(db, f"reset:{client_ip(request)}", 20, 3600)
    check_password_strength(body.password)
    user = consume_token(db, body.token, "reset")
    if not user:
        db.rollback()
        raise HTTPException(400, "This link has expired or was already used. Ask for a new one.")
    user.password_hash = hash_password(body.password)
    user.must_change_password = False
    user.failed_logins, user.locked_until = 0, None
    newly = user.email_verified_at is None
    user.email_verified_at = user.email_verified_at or now()  # the link proved the address
    end_sessions(db, user.id)
    audit(db, user, "account.password_reset", "user", user.id, "Password reset by email link", request=request)
    db.commit()
    if newly and user.membership_status == "pending":
        announce_application(db, user)
    return {"ok": True}


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=200)
    remember: bool = False


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    rate_limit(db, f"login:{client_ip(request)}", 40, 900)
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    locked = bool(user and user.locked_until and user.locked_until > now())
    good = verify_password(body.password, user.password_hash if user else None)
    if not user or locked or not good:
        if not user:
            security_event(db, None, "failed", request)
        if user and not locked:
            user.failed_logins += 1
            security_event(db, user, "failed", request)
            if user.failed_logins >= 6:
                user.locked_until, user.failed_logins = now() + timedelta(minutes=15), 0
                security_event(db, user, "locked", request)
                audit(db, None, "account.locked", "user", user.id, f"{user.email}: too many wrong passwords", request=request)
        db.commit()
        raise HTTPException(401, "The email or password is not correct. After several wrong tries an account pauses for 15 minutes.")
    user.failed_logins, user.locked_until = 0, None
    db.commit()
    if user.account_status != "active":
        raise HTTPException(403, f"This account is {user.account_status}. Please contact the choir administrator.")
    if not user.email_verified_at:
        raise HTTPException(403, {"code": "email_unverified", "message": "Confirm your email address first. Check your inbox for our link."})
    start_session(db, user, request, response, body.remember, mfa_passed=not user.totp_enabled)
    return {"mfa_required": user.totp_enabled}


def check_code(db: Session, user: User, code: str) -> bool:
    totp = pyotp.TOTP(decrypt(user.totp_secret_enc))
    step = int(now().timestamp()) // 30
    for s in (step - 1, step, step + 1):
        if s > user.totp_last_step and pyotp.utils.strings_equal(totp.at(s * 30), code):
            user.totp_last_step = s  # the same code cannot be used twice
            return True
    return False


class CodeIn(BaseModel):
    code: str = Field(pattern=r"^\d{6}$")


@router.post("/mfa")
def mfa(body: CodeIn, request: Request, response: Response, s: LoginSession | None = Depends(load_session), db: Session = Depends(get_db)):
    if not s:
        raise HTTPException(401, "Your sign-in expired. Please start again.")
    rate_limit(db, f"mfa:{s.user_id}", 8, 900)
    user = db.scalar(select(User).where(User.id == s.user_id).with_for_update())
    if not user.totp_enabled or not check_code(db, user, body.code):
        raise HTTPException(401, "That code is not correct. Wait for the next code and try again.")
    remember = s.remember
    db.delete(s)
    start_session(db, user, request, response, remember, True)
    return {"ok": True}


@router.post("/logout")
def logout(response: Response, s: LoginSession | None = Depends(load_session), db: Session = Depends(get_db)):
    if s:
        db.delete(s)
        db.commit()
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    from .info import due
    look = db.get(UserPreference, user.id) if user else None
    return {"user": {**user_out(user), "leads": {k: [{"id": g.id, "name": g.name} for g in v] for k, v in leads(db, user).items()}, "info_due": due(db, user)} if user else None, "look": look.look if look else None}


class PasswordIn(BaseModel):
    current: str = Field(default="", max_length=200)
    password: str


@router.post("/change-password")
def change_password(body: PasswordIn, request: Request, user: User = Depends(basic_user), s: LoginSession = Depends(load_session),
                    db: Session = Depends(get_db)):
    rate_limit(db, f"changepw:{user.id}", 10, 900)
    if user.password_hash and not verify_password(body.current, user.password_hash):
        raise HTTPException(422, {"field": "current", "message": "Your current password is not correct."})
    if body.current and body.current == body.password:
        raise HTTPException(422, {"field": "password", "message": "Choose a password that is different from the current one."})
    check_password_strength(body.password, user.full_name, user.email)
    user.password_hash, user.must_change_password = hash_password(body.password), False
    end_sessions(db, user.id, keep=s.id)
    audit(db, user, "account.password_changed", "user", user.id, "Changed own password", request=request)
    db.commit()
    return {"ok": True}


@router.get("/security")
def security(user: User = Depends(current_user), s: LoginSession = Depends(load_session), db: Session = Depends(get_db)):
    sessions = db.scalars(select(LoginSession).where(LoginSession.user_id == user.id, LoginSession.expires_at > now())
                          .order_by(LoginSession.last_seen_at.desc()))
    E = SecurityEvent
    return {"totp_enabled": user.totp_enabled, "history": [{"kind": e.kind, "device": e.device, "at": e.created_at} for e in db.scalars(select(E).where(E.user_id == user.id).order_by(E.id.desc()).limit(30))],
            "identities": [{"provider": i.provider, "email": i.email} for i in
                           db.scalars(select(OAuthIdentity).where(OAuthIdentity.user_id == user.id))],
            "sessions": [{"id": x.id, "device": x.user_agent, "ip": x.ip, "last_seen_at": x.last_seen_at, "current": x.id == s.id}
                         for x in sessions]}


@router.delete("/sessions")
def drop_others(user: User = Depends(current_user), s: LoginSession = Depends(load_session), db: Session = Depends(get_db)):
    """Signs out everywhere except here."""
    end_sessions(db, user.id, keep=s.id)
    security_event(db, user, "signed_out", None)
    db.commit()
    return {"ok": True}


@router.delete("/sessions/{sid}")
def drop_session(sid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.get(LoginSession, sid)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found.")
    db.delete(s)
    db.commit()
    return {"ok": True}


@router.post("/2fa/setup")
def totp_setup(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.totp_enabled:
        raise HTTPException(409, "Two-step sign-in is already on.")
    secret = pyotp.random_base32()
    user.totp_secret_enc = encrypt(secret)
    db.commit()
    uri = pyotp.TOTP(secret).provisioning_uri(user.email, issuer_name="CIMS Chorale Illuminatio")
    return {"secret": secret, "qr": segno.make(uri).svg_data_uri(scale=5, dark="#071C46", light="#fff", border=2)}


@router.post("/2fa/enable")
def totp_enable(body: CodeIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rate_limit(db, f"mfa:{user.id}", 8, 900)
    if not user.totp_secret_enc or not check_code(db, user, body.code):
        raise HTTPException(422, {"field": "code", "message": "That code is not correct."})
    user.totp_enabled = True
    audit(db, user, "account.2fa_on", "user", user.id, "Turned on two-step sign-in", request=request)
    db.commit()
    return {"ok": True}


@router.post("/2fa/disable")
def totp_disable(body: CodeIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rate_limit(db, f"mfa:{user.id}", 8, 900)
    if not user.totp_enabled or not check_code(db, user, body.code):
        raise HTTPException(422, {"field": "code", "message": "That code is not correct."})
    user.totp_enabled, user.totp_secret_enc = False, None
    audit(db, user, "account.2fa_off", "user", user.id, "Turned off two-step sign-in", request=request)
    db.commit()
    return {"ok": True}
