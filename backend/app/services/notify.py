from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from ..core.deps import is_member, permissions_of
from ..models import Notification, Role, User, UserRole


# What a person may switch off. Tasks, activities, answers and decisions always arrive.
TOPICS = {"birthdays": "/dashboard/birthdays", "practice": "/dashboard/music", "polls": "/dashboard/polls", "news": "/news/", "recognition": "/dashboard/recognition"}


def notify(db: Session, users, title: str, body: str = "", url: str = "") -> int:
    n = 0
    topic = next((k for k, start in TOPICS.items() if url.startswith(start)), None)
    for u in users:
        if topic and topic in (u.muted or []):
            continue
        db.add(Notification(user_id=u.id, title=title[:160], body=body, url=url))
        db.info.setdefault("push", []).append((u.id, title[:160], url))  # sent after the change is saved
        n += 1
    return n


def users_with(db: Session, permission: str) -> list[User]:
    return [u for u in db.scalars(select(User).where(User.account_status == "active")) if permission in permissions_of(u)]


def is_alum(user: User) -> bool:
    return user.membership_status == "approved" and any(r.role_code == "alumni" for r in user.roles)


def alumni_users(db: Session) -> list[User]:
    return [u for u in db.scalars(select(User).where(User.account_status == "active", User.membership_status == "approved")) if is_alum(u)]


def for_person(model, user: User):
    """What this person may see: for everyone, for the own voice, or for the own family."""
    return and_(or_(model.section_id.is_(None), model.section_id == user.section_id), or_(model.family_id.is_(None), model.family_id == user.family_id))


def reaches(x, user: User) -> bool:
    return (x.section_id is None or x.section_id == user.section_id) and (x.family_id is None or x.family_id == user.family_id)


def full_ids():
    """Accounts of the Admin. They are technical: not in the lists of members, not counted, and hidden from everybody who is not Admin."""
    return select(UserRole.user_id).join(Role, Role.code == UserRole.role_code).where(Role.is_full_access)


def active_members(db: Session, family_id=None, section_id=None) -> list[User]:
    q = select(User).where(User.account_status == "active", User.membership_status == "approved")
    q = q.where(User.id.not_in(full_ids()))
    if family_id:
        q = q.where(User.family_id == family_id)
    if section_id:
        q = q.where(User.section_id == section_id)
    return [u for u in db.scalars(q) if is_member(u)]
