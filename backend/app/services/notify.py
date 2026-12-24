from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.deps import is_member, permissions_of
from ..models import Notification, User


# What a person may switch off. Tasks, activities, answers and decisions always arrive.
TOPICS = {"birthdays": "/dashboard/birthdays", "practice": "/dashboard/music", "polls": "/dashboard/polls", "news": "/news/", "recognition": "/dashboard/recognition"}


def notify(db: Session, users, title: str, body: str = "", url: str = "") -> int:
    n = 0
    topic = next((k for k, start in TOPICS.items() if url.startswith(start)), None)
    for u in users:
        if topic and topic in (u.muted or []):
            continue
        db.add(Notification(user_id=u.id, title=title[:160], body=body, url=url))
        n += 1
    return n


def users_with(db: Session, permission: str) -> list[User]:
    return [u for u in db.scalars(select(User).where(User.account_status == "active")) if permission in permissions_of(u)]


def is_alum(user: User) -> bool:
    return user.membership_status == "approved" and any(r.role_code == "alumni" for r in user.roles)


def alumni_users(db: Session) -> list[User]:
    return [u for u in db.scalars(select(User).where(User.account_status == "active", User.membership_status == "approved")) if is_alum(u)]


def active_members(db: Session, family_id=None) -> list[User]:
    q = select(User).where(User.account_status == "active", User.membership_status == "approved")
    if family_id:
        q = q.where(User.family_id == family_id)
    return [u for u in db.scalars(q) if is_member(u)]
