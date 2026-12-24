"""Voices and families: who leads what, and who may place a member where."""
from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import models as m
from ..core.deps import permissions_of
from ..models import User
from .accounts import give_role
from .notify import notify

KINDS = {"section": m.VocalSection, "family": m.ChoirFamily}
ROLE = {"section": "vocal_leader", "family": "family_leader"}


def leads(db: Session, user: User) -> dict[str, list]:
    """The voices and families of which this person is the leader or the assistant."""
    return {k: list(db.scalars(select(G).where(or_(G.leader_id == user.id, G.assistant_id == user.id)).order_by(G.position))) for k, G in KINDS.items()}


def may_place(db: Session, actor: User, u: User, section_id, family_id) -> None:
    """Two offices: the voice belongs to the music leaders and the follow-up of members, the family only to the follow-up of members."""
    can = permissions_of(actor)
    for kind, new, need in (("section", section_id, {"sections.manage", "members.manage"}), ("family", family_id, {"families.manage"})):
        if new and not db.get(KINDS[kind], new):
            raise HTTPException(422, {"field": f"{kind}_id", "message": "Choose a voice from the list." if kind == "section" else "Choose a family from the list."})
        if new != getattr(u, f"{kind}_id") and not can & need:
            raise HTTPException(403, "Only the Director of Music places members in a voice." if kind == "section" else "Only Suivi des membres places members in a family.")


def place(db: Session, actor: User, u: User, kind: str, new_id, reason: str) -> bool:
    """Moves one person and keeps the history. The person and the leader of the new group hear about it."""
    old_id = getattr(u, f"{kind}_id")
    if new_id == old_id:
        return False
    G = KINDS[kind]
    old, new = db.get(G, old_id) if old_id else None, db.get(G, new_id) if new_id else None
    setattr(u, f"{kind}_id", new_id)
    db.add(m.GroupMove(user_id=u.id, kind=kind, from_name=old.name if old else "", to_name=new.name if new else "", reason=reason.strip()[:300], by_id=actor.id))
    if new:
        page = "/dashboard/my-voice" if kind == "section" else "/dashboard/my-family"
        notify(db, [u], f"{'Your voice' if kind == 'section' else 'Your family'}: {new.name}", "", page)
        boss = db.get(User, new.leader_id) if new.leader_id else None
        if boss and boss.id not in (u.id, actor.id):
            notify(db, [boss], f"New in your group: {u.full_name}", new.name, page)
    return True


def sync_leaders(db: Session, kind: str, people) -> None:
    """The role follows the office: it comes with the appointment and goes with it."""
    G = KINDS[kind]
    for uid in {p for p in people if p}:
        u = db.get(User, uid)
        if not u:
            continue
        if db.scalar(select(G.id).where(or_(G.leader_id == uid, G.assistant_id == uid)).limit(1)):
            give_role(db, u, ROLE[kind])
        else:
            u.roles = [r for r in u.roles if r.role_code != ROLE[kind]]
