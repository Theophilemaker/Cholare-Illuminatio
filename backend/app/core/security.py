"""Password hashing, tokens and encryption of stored secrets."""
import base64
import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException

from .config import get_settings

_hasher = PasswordHasher()  # Argon2id
_DUMMY = _hasher.hash("not-a-real-password")

_COMMON = {"password", "password1", "password123", "qwertyuiop", "1234567890", "12345678910", "choraleilluminatio",
           "illuminatio", "iloveyou123", "admin12345", "welcome123", "letmein123"}


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, stored: str | None) -> bool:
    """Always spends the hashing time, so a missing account is not faster than a wrong password."""
    try:
        return _hasher.verify(stored or _DUMMY, password) and stored is not None
    except (VerificationError, InvalidHashError):
        return False


def check_password_strength(password: str, *personal: str) -> None:
    problem = None
    low = password.lower()
    if len(password) < 10:
        problem = "Use at least 10 characters."
    elif len(password) > 200:
        problem = "Use at most 200 characters."
    elif not (any(c.isalpha() for c in password) and any(not c.isalpha() for c in password)):
        problem = "Mix letters with at least one number or symbol."
    elif low in _COMMON or len(set(low)) < 5:
        problem = "This password is too easy to guess."
    elif any(len(p) > 3 and p.lower() in low for part in personal for p in part.replace("@", " ").replace(".", " ").split()):
        problem = "Do not use your name or email in the password."
    if problem:
        raise HTTPException(422, {"field": "password", "message": problem})


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _key_material() -> bytes:
    key = get_settings().app_encryption_key or "development-only-key"
    return hashlib.sha256(key.encode()).digest()


def encrypt(value: str) -> str:
    return Fernet(base64.urlsafe_b64encode(_key_material())).encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    try:
        return Fernet(base64.urlsafe_b64encode(_key_material())).decrypt(value.encode()).decode()
    except InvalidToken:
        raise HTTPException(409, "A stored secret cannot be read because APP_ENCRYPTION_KEY has changed. Enter it again.")


def sign(value: str) -> str:
    return hmac.new(_key_material(), value.encode(), hashlib.sha256).hexdigest()
