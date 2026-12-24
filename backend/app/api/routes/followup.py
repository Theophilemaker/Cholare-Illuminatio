"""Suivi des membres: who was absent, who was contacted, and who must be contacted again."""
from datetime import date, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, is_member, now, require
from ...models import User
from ...services.notify import active_members
from ...services.site import local_now

router = APIRouter(prefix="/followup", tags=["Follow-up of members"])
CAN, F, LAST = require("members.follow"), m.FollowUp, 8


@router.get("")
def overview(user: User = Depends(CAN), db: Session = Depends(get_db)):
    """The last eight recorded activities of each member in four months. An excuse is not an absence."""
    A, E = m.AttendanceRecord, m.Event
    marks: dict = {}
    for uid, status in db.execute(select(A.user_id, A.status).join(E, E.id == A.event_id).where(A.status.in_(m.COUNTED), E.starts_at > now() - timedelta(days=120), E.starts_at < now()).order_by(E.starts_at.desc())):
        if len(marks.setdefault(uid, [])) < LAST:
            marks[uid].append(status)
    contacts: dict = {}
    for x in db.scalars(select(F).order_by(F.created_at.desc())):
        contacts.setdefault(x.user_id, []).append(x)
    names, today, out = dict(db.execute(select(User.id, User.full_name)).all()), local_now(db).date(), []
    for u in active_members(db):
        if u.id == user.id:
            continue
        k, c = marks.get(u.id, []), contacts.get(u.id, [])
        row = next((i for i, s in enumerate(k) if s != "absent"), len(k))  # absences one after the other, up to now
        absent, due = k.count("absent"), min((x.next_on for x in c if x.next_on and not x.is_done), default=None)
        out.append({"id": u.id, "name": u.full_name, "phone": u.phone, "section": u.section.name if u.section else "", "family": u.family.name if u.family else "", "recorded": len(k), "absent": absent, "excused": k.count("excused"), "in_a_row": row,
                    "attention": row >= 2 or len(k) >= 4 and absent * 2 >= len(k), "last": {"at": c[0].created_at, "by": names.get(c[0].by_id, ""), "kind": c[0].kind} if c else None, "next_on": due, "due": bool(due and due <= today)})
    return sorted(out, key=lambda x: (not x["due"], not x["attention"], -x["in_a_row"], -x["absent"], x["name"]))


def person(uid: UUID, user: User = Depends(CAN), db: Session = Depends(get_db)) -> User:
    u = db.get(User, uid)
    if not u or not is_member(u) or u.id == user.id:  # nobody follows up themselves
        raise HTTPException(404, "Account not found.")
    return u


@router.get("/{uid}")
def history(u: User = Depends(person), db: Session = Depends(get_db)):
    names = dict(db.execute(select(User.id, User.full_name)).all())
    A, E = m.AttendanceRecord, m.Event
    return {"id": u.id, "name": u.full_name, "phone": u.phone, "email": u.email,
            "contacts": [{"id": x.id, "kind": x.kind, "note": x.note, "next_on": x.next_on, "is_done": x.is_done, "by": names.get(x.by_id, ""), "at": x.created_at} for x in db.scalars(select(F).where(F.user_id == u.id).order_by(F.created_at.desc()))],
            "activities": [{"title": t, "starts_at": s, "status": k} for t, s, k in db.execute(select(E.title, E.starts_at, A.status).join(A, A.event_id == E.id).where(A.user_id == u.id, E.starts_at < now()).order_by(E.starts_at.desc()).limit(LAST))]}


class ContactIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["call", "visit", "message", "talk"]
    note: str = Field(default="", max_length=1000)
    next_on: date | None = None


@router.post("/{uid}", status_code=201)
def contacted(body: ContactIn, request: Request, u: User = Depends(person), user: User = Depends(CAN), db: Session = Depends(get_db)):
    if body.next_on and body.next_on <= local_now(db).date():
        raise HTTPException(422, {"field": "next_on", "message": "Choose a day after today."})
    for x in db.scalars(select(F).where(F.user_id == u.id, ~F.is_done)):  # this contact answers the earlier plan
        x.is_done = True
    db.add(F(user_id=u.id, by_id=user.id, **body.model_dump()))
    audit(db, user, "member.contacted", "user", u.id, u.full_name, request=request)
    db.commit()
    return history(u, db)


@router.delete("/{uid}/{fid}")
def remove(fid: UUID, request: Request, u: User = Depends(person), user: User = Depends(CAN), db: Session = Depends(get_db)):
    x = db.get(F, fid)
    if not x or x.user_id != u.id or x.by_id != user.id:
        raise HTTPException(403, "Only the person who wrote this note can delete it.")
    db.delete(x)
    audit(db, user, "member.contact_deleted", "user", u.id, u.full_name, request=request)
    db.commit()
    return history(u, db)
