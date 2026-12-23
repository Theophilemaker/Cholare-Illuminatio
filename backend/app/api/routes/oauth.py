"""Sign in with Google and Microsoft: OpenID Connect with PKCE, state and nonce."""
import base64
import hashlib
import json
import re
import secrets
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, client_ip, now, optional_user, rate_limit
from ...core.security import decrypt, encrypt
from ...models import MemberProfile, OAuthIdentity, User
from ...services.accounts import announce_application, end_sessions, send_verification, start_session
from ...services.site import get_group

router = APIRouter(prefix="/auth/oauth", tags=["Authentication"])
STATE_COOKIE = "cims_oauth"

PROVIDERS = {
    "google": {"auth": "https://accounts.google.com/o/oauth2/v2/auth", "token": "https://oauth2.googleapis.com/token",
               "jwks": "https://www.googleapis.com/oauth2/v3/certs"},
    "microsoft": {"auth": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
                  "token": "https://login.microsoftonline.com/common/oauth2/v2.0/token",
                  "jwks": "https://login.microsoftonline.com/common/discovery/v2.0/keys"},
}
_jwks: dict[str, jwt.PyJWKClient] = {}


def creds(provider: str) -> tuple[str, str]:
    c = get_settings()
    if provider not in PROVIDERS:
        raise HTTPException(404, "Unknown sign-in provider.")
    cid, sec = getattr(c, f"{provider}_client_id"), getattr(c, f"{provider}_client_secret")
    if not (cid and sec):
        raise HTTPException(503, f"{provider.title()} sign-in is not set up yet.")
    return cid, sec


def callback_url(provider: str) -> str:
    return f"{get_settings().app_url}/api/auth/oauth/{provider}/callback"


@router.get("/{provider}/start")
def start(provider: str, request: Request, link: bool = False, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    cid, _ = creds(provider)
    rate_limit(db, f"oauth:{client_ip(request)}", 30, 900)
    state, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(3))
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    q = {"client_id": cid, "redirect_uri": callback_url(provider), "response_type": "code", "scope": "openid email profile",
         "state": state, "nonce": nonce, "code_challenge": challenge, "code_challenge_method": "S256", "prompt": "select_account"}
    res = RedirectResponse(PROVIDERS[provider]["auth"] + "?" + urlencode(q), 303)
    data = {"p": provider, "s": state, "n": nonce, "v": verifier, "u": str(user.id) if link and user else None}
    res.set_cookie(STATE_COOKIE, encrypt(json.dumps(data)), max_age=600, httponly=True, samesite="lax",
                   secure=get_settings().is_production, path="/api/auth/oauth")
    return res


def read_id_token(provider: str, code: str, verifier: str, nonce: str) -> dict:
    cid, sec = creds(provider)
    r = httpx.post(PROVIDERS[provider]["token"], timeout=15, data={
        "grant_type": "authorization_code", "code": code, "client_id": cid, "client_secret": sec,
        "redirect_uri": callback_url(provider), "code_verifier": verifier})
    r.raise_for_status()
    token = r.json()["id_token"]
    client = _jwks.setdefault(provider, jwt.PyJWKClient(PROVIDERS[provider]["jwks"]))
    claims = jwt.decode(token, client.get_signing_key_from_jwt(token).key, algorithms=["RS256"], audience=cid,
                        options={"require": ["exp", "iat", "sub", "iss", "aud"], "verify_iss": False}, leeway=60)
    iss = claims["iss"]
    if provider == "google":
        ok = iss in ("https://accounts.google.com", "accounts.google.com")
    else:
        ok = bool(re.fullmatch(r"[0-9a-f-]{36}", claims.get("tid", ""))) and iss == f"https://login.microsoftonline.com/{claims['tid']}/v2.0"
    if not ok or not secrets.compare_digest(str(claims.get("nonce", "")), nonce):
        raise jwt.InvalidTokenError("issuer or nonce mismatch")
    return claims


def back(path: str) -> RedirectResponse:
    res = RedirectResponse(get_settings().app_url + path, 303)
    res.delete_cookie(STATE_COOKIE, path="/api/auth/oauth")
    return res


@router.get("/{provider}/callback")
def callback(provider: str, request: Request, code: str = "", state: str = "", current: User | None = Depends(optional_user),
             db: Session = Depends(get_db)):
    try:
        saved = json.loads(decrypt(request.cookies.get(STATE_COOKIE, "")))
    except (HTTPException, ValueError):
        return back("/login?error=oauth")
    if not code or saved["p"] != provider or not secrets.compare_digest(saved["s"], state):
        return back("/login?error=oauth")
    try:
        claims = read_id_token(provider, code, saved["v"], saved["n"])
    except (httpx.HTTPError, jwt.PyJWTError, KeyError, ValueError):
        return back("/login?error=oauth")

    sub, email = claims["sub"], str(claims.get("email", "")).lower()
    # Google states whether it verified the address. Microsoft's email claim can be set by any tenant owner, so it proves nothing.
    trusted_email = provider == "google" and claims.get("email_verified") is True
    identity = db.scalar(select(OAuthIdentity).where(OAuthIdentity.provider == provider, OAuthIdentity.subject == sub))

    if saved["u"]:  # connecting a provider to the account that is already signed in
        if not current or str(current.id) != saved["u"]:
            return back("/login?error=oauth")
        if identity and identity.user_id != current.id:
            return back("/dashboard/security?error=linked")
        if not identity:
            db.add(OAuthIdentity(user_id=current.id, provider=provider, subject=sub, email=email))
            audit(db, current, "account.linked", "user", current.id, f"Connected {provider}", request=request)
            db.commit()
        return back("/dashboard/security?linked=1")

    if identity:
        user = db.get(User, identity.user_id)
    else:
        if not email:
            return back("/login?error=no_email")
        user = db.scalar(select(User).where(User.email == email))
        if user and not trusted_email:
            return back("/login?error=link_first")
        if user:
            if not user.email_verified_at:
                # Someone may have registered this address without owning it. The proven owner takes over.
                user.password_hash = None
                end_sessions(db, user.id)
                user.email_verified_at = now()
        else:
            if not get_group(db, "system").registration_open:
                return back("/login?error=closed")
            user = User(email=email, full_name=(str(claims.get("name") or "") or email.split("@")[0])[:120], profile=MemberProfile(),
                        email_verified_at=now() if trusted_email else None, terms_accepted_at=now())
            db.add(user)
            db.flush()
            audit(db, user, "account.registered", "user", user.id, f"Registered with {provider}", request=request)
            if trusted_email:
                announce_application(db, user)
        db.add(OAuthIdentity(user_id=user.id, provider=provider, subject=sub, email=email))
        db.commit()
        if not user.email_verified_at:
            send_verification(db, user)
    if user.account_status != "active":
        return back("/login?error=blocked")
    if not user.email_verified_at:
        return back("/login?error=unverified")
    res = back("/login?step=code" if user.totp_enabled else "/dashboard")
    start_session(db, user, request, res, False, mfa_passed=not user.totp_enabled)
    return res
