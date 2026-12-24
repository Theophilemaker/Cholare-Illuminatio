"""The public Leadership page. It follows the accounts: whoever holds an office appears, and leaves the page when the office ends."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..core.deps import is_full_access
from ..models import User
from ..seed_content import STAFF
from .site import media_by_id

OFFICES = ("president", "vice_president", "maestro", "secretary", "treasurer")
EXAMPLES = {name for name, *_ in STAFF}  # an account that nobody has named yet, for example "President"


def is_public_leader(u: User) -> bool:
    if u.account_status != "active" or u.public_leader == "no" or is_full_access(u) or u.full_name in EXAMPLES:
        return False
    return u.public_leader == "yes" or any(r.role_code in OFFICES for r in u.roles)


def public_leaders(db: Session) -> list[dict]:
    """Name, office, voice, own words and photo. Never an email address or a phone number."""
    rows = []
    for u in db.scalars(select(User).where(User.account_status == "active", User.membership_status == "approved")):
        if not is_public_leader(u):
            continue
        offices = sorted((r.role for r in u.roles if r.role.is_leadership), key=lambda r: (OFFICES.index(r.code) if r.code in OFFICES else 20, r.position))
        rows.append(((OFFICES.index(offices[0].code) if offices and offices[0].code in OFFICES else 20, u.full_name),
                     {"id": u.id, "name": u.full_name, "role_title": ", ".join(r.name for r in offices[:2]) or "Choir Member", "message": u.public_text, "voice": u.section.name if u.section else "",
                      "image": media_by_id(db, u.photo_id) if u.public_photo else None}))
    return [r for _, r in sorted(rows, key=lambda x: x[0])]


def public_photo(db: Session, media_id) -> bool:
    u = db.scalar(select(User).where(User.photo_id == media_id, User.public_photo))
    return bool(u and is_public_leader(u))
