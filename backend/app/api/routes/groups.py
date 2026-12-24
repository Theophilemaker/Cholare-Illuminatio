"""My voice, my family, and the board on which Suivi des membres makes the mixed families."""
from datetime import timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, current_user, jsonable, member, now, permissions_of
from ...models import User
from ...services.groups import KINDS, leads, may_place, place
from ...services.notify import active_members, notify, users_with
from .site import media_by_id

router = APIRouter(prefix="/groups", tags=["Voices and families"])
Kind = Literal["section", "family"]
P, E, A = m.GroupPost, m.Event, m.AttendanceRecord


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ---------------------------------------------------------------- the board
@router.get("/board")
def board(user: User = Depends(current_user), db: Session = Depends(get_db)):
    can = permissions_of(user)
    if not can & {"members.view", "families.manage", "sections.manage"}:
        raise HTTPException(403, "Your role does not allow this action.")
    names = dict(db.execute(select(User.id, User.full_name)).all())
    show = lambda G: [{"id": g.id, "name": g.name, "leader": names.get(g.leader_id), "assistant": names.get(g.assistant_id)} for g in db.scalars(select(G).order_by(G.position, G.name))]
    return {"sections": show(m.VocalSection), "families": show(m.ChoirFamily), "can": {"section": bool(can & {"sections.manage", "members.manage"}), "family": "families.manage" in can},
            "people": [{"id": u.id, "name": u.full_name, "photo_id": u.photo_id, "section_id": u.section_id, "family_id": u.family_id} for u in sorted(active_members(db), key=lambda u: u.full_name)]}


class PlaceIn(Strict):
    kind: Kind
    group_id: UUID | None = None  # empty = take the person out
    user_ids: list[UUID] = Field(min_length=1, max_length=300)
    reason: str = Field(default="", max_length=300)


@router.post("/place")
def place_people(body: PlaceIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    people = {u.id: u for u in active_members(db)}
    n = 0
    for uid in dict.fromkeys(body.user_ids):
        u = people.get(uid)
        if not u:
            raise HTTPException(422, {"field": "user_ids", "message": "Choose active members."})
        may_place(db, user, u, body.group_id if body.kind == "section" else u.section_id, body.group_id if body.kind == "family" else u.family_id)
        n += place(db, user, u, body.kind, body.group_id, body.reason)
    if n:
        g = db.get(KINDS[body.kind], body.group_id) if body.group_id else None
        audit(db, user, "group.placed", body.kind, body.group_id or body.kind, f"{g.name if g else '–'}: {n}", request=request)
    db.commit()
    return board(user, db)


@router.get("/suggest")
def suggest(everyone: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """A fair division: every family gets members of every voice. Nothing changes until somebody accepts it."""
    if "families.manage" not in permissions_of(user):
        raise HTTPException(403, "Your role does not allow this action.")
    fams = list(db.scalars(select(m.ChoirFamily).order_by(m.ChoirFamily.position, m.ChoirFamily.name)))
    if not fams:
        raise HTTPException(409, "Create the families first.")
    people = sorted(active_members(db), key=lambda u: (u.section.position if u.section else 99, u.full_name))
    heads = {x: f.id for f in fams for x in (f.leader_id, f.assistant_id) if x}  # leaders stay with their family
    count: dict = {f.id: {} for f in fams}
    stay = lambda u: heads.get(u.id) or (None if everyone else u.family_id)
    put = lambda u, f: count[f].__setitem__(u.section_id, count[f].get(u.section_id, 0) + 1)
    for u in people:
        if stay(u):
            put(u, stay(u))
    out = []
    for u in people:
        f = stay(u)
        if not f:
            f = min((x.id for x in fams), key=lambda i: (count[i].get(u.section_id, 0), sum(count[i].values())))
            put(u, f)
        if f != u.family_id:
            out.append({"user_id": u.id, "family_id": f})
    return out


@router.get("/moves")
def moves(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not permissions_of(user) & {"families.manage", "sections.manage", "members.manage"}:
        raise HTTPException(403, "Your role does not allow this action.")
    names, V = dict(db.execute(select(User.id, User.full_name)).all()), m.GroupMove
    return [{**jsonable(x, hide=("by_id", "user_id")), "name": names.get(x.user_id, ""), "by": names.get(x.by_id, "")} for x in db.scalars(select(V).order_by(V.created_at.desc()).limit(200))]


# ---------------------------------------------------------------- one voice or one family
def group(kind: Kind, gid: str, user: User = Depends(member), db: Session = Depends(get_db)):
    G, own = KINDS[kind], getattr(user, f"{kind}_id")
    mine = {g.id for g in leads(db, user)[kind]}
    boss = bool(permissions_of(user) & ({"sections.manage"} if kind == "section" else {"families.manage"}))
    if gid == "mine":
        i = own or next(iter(mine), None)
    else:
        try:
            i = UUID(gid)
        except ValueError:
            raise HTTPException(404, "This group no longer exists.")
    g = db.get(G, i) if i else None
    if gid != "mine" and (not g or not (boss or i == own or i in mine)):
        raise HTTPException(404, "This group no longer exists.")
    return kind, g, bool(g and (boss or g.id in mine)), boss


@router.get("/{kind}/{gid}")
def read(x=Depends(group), user: User = Depends(member), db: Session = Depends(get_db)):
    kind, g, lead, boss = x
    if not g:
        return {"group": None}
    col = {"section": "section_id", "family": "family_id"}[kind]
    names = {u.id: u for u in active_members(db)}
    who = lambda i: {"id": i, "name": names[i].full_name, "photo_id": names[i].photo_id} if i in names else None
    people = sorted((u for u in names.values() if getattr(u, col) == g.id), key=lambda u: (u.section.position if u.section else 99, u.full_name))
    came: dict = {}
    if lead:  # the leader of a family sees the attendance of the activities of that family, and never the music side
        for uid, st, n in db.execute(select(A.user_id, A.status, func.count()).join(E, E.id == A.event_id).where(A.status.in_(m.COUNTED), A.user_id.in_([u.id for u in people]), E.starts_at > now() - timedelta(days=180),
                                     E.family_id == g.id if kind == "family" else E.family_id.is_(None)).group_by(A.user_id, A.status)):
            came.setdefault(uid, {})[st] = n
    ev = db.scalars(select(E).where(getattr(E, col) == g.id, E.status.in_(["published", "cancelled", "archived"])).order_by(E.starts_at.desc()).limit(20)).all()
    voices: dict = {}
    for u in people:
        k = u.section.name if u.section else ""
        voices[k] = voices.get(k, 0) + 1
    return {"kind": kind, "group": {"id": g.id, "name": g.name, "description": g.description, "image": media_by_id(db, g.image_id), "leader": who(g.leader_id), "assistant": who(g.assistant_id)},
            "members": [{"id": u.id, "name": u.full_name, "photo_id": u.photo_id, "section": u.section.name if u.section else "", **({"attendance": came.get(u.id, {})} if lead else {})} for u in people],
            "voices": voices, "can_lead": lead, "can_manage": boss,
            "events": [{**jsonable(e, hide=("budget", "decision_note", "checklist")), "past": e.starts_at < now()} for e in ev],
            "posts": [{"id": p.id, "title": p.title, "body": p.body, "at": p.created_at, "by": names[p.created_by].full_name if p.created_by in names else "", "mine": p.created_by == user.id} for p in db.scalars(select(P).where(getattr(P, col) == g.id).order_by(P.created_at.desc()).limit(20))]}


class PostIn(Strict):
    title: str = Field(min_length=3, max_length=160)
    body: str = Field(default="", max_length=4000)


@router.post("/{kind}/{gid}/posts", status_code=201)
def post(body: PostIn, request: Request, x=Depends(group), user: User = Depends(member), db: Session = Depends(get_db)):
    """An official announcement to the group. It cannot be answered, so it never becomes a chat."""
    kind, g, lead, _ = x
    if not lead:
        raise HTTPException(403, "Only the leaders of this group can do this.")
    db.add(P(**{f"{kind}_id": g.id}, title=body.title, body=body.body, created_by=user.id))
    people = [u for u in active_members(db, *((g.id, None) if kind == "family" else (None, g.id))) if u.id != user.id]
    notify(db, people, f"{g.name}: {body.title}", body.body[:300], "/dashboard/my-voice" if kind == "section" else "/dashboard/my-family")
    audit(db, user, "group.announced", kind, g.id, f"{g.name}: {body.title}", request=request)
    db.commit()
    return read(x, user, db)


@router.delete("/{kind}/{gid}/posts/{pid}")
def unpost(pid: UUID, request: Request, x=Depends(group), user: User = Depends(member), db: Session = Depends(get_db)):
    kind, g, lead, boss = x
    p = db.get(P, pid)
    if not p or getattr(p, f"{kind}_id") != g.id or not (boss or lead and p.created_by == user.id):
        raise HTTPException(403, "Only the person who wrote it can delete it.")
    db.delete(p)
    audit(db, user, "group.unannounced", kind, g.id, f"{g.name}: {p.title}", request=request)
    db.commit()
    return read(x, user, db)


class ReferIn(Strict):
    user_id: UUID
    note: str = Field(min_length=3, max_length=500)


@router.post("/{kind}/{gid}/refer", status_code=201)
def refer(body: ReferIn, request: Request, x=Depends(group), user: User = Depends(member), db: Session = Depends(get_db)):
    """A leader asks Suivi des membres to contact somebody. Only that office reads the note."""
    kind, g, lead, _ = x
    u = db.get(User, body.user_id)
    if not lead or not u or getattr(u, f"{kind}_id") != g.id:
        raise HTTPException(403, "Only the leaders of this group can do this.")
    notify(db, [o for o in users_with(db, "members.follow") if o.id not in (user.id, u.id)], f"Please follow up: {u.full_name}", f"{user.full_name}, {g.name}: {body.note}", "/dashboard/admin/followup")
    audit(db, user, "member.referred", "user", u.id, u.full_name, request=request)
    db.commit()
    return {"ok": True}
