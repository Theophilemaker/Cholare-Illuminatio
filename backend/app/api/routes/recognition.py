"""Recognition by leaders, and milestones that CIMS counts from real records."""
from datetime import date, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, is_member, jsonable, member, permissions_of, require
from ...models import User
from ...services.notify import active_members, notify
from ...services.site import local_now

router = APIRouter(prefix="/recognition", tags=["Recognition"])
A = m.Award
CAN = require("recognition.manage")
STEPS = {"years": (1, 2, 3, 5, 10, 15, 20, 25), "attendance": (10, 25, 50, 100, 200, 300), "lessons": (5, 10, 25, 50), "quizzes": (5, 10, 25)}


class AwardIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    user_id: UUID
    kind: Literal["attendance", "commitment", "improvement", "service", "leadership", "achievement"]
    title: str = Field(min_length=2, max_length=160)
    text: str = Field(default="", max_length=1000)
    awarded_on: date


def count(db: Session, uid) -> dict:
    u = db.get(User, uid)
    today = local_now(db).date()
    R, U, Q = m.AttendanceRecord, m.ResourceUse, m.QuizAttempt
    years = today.year - u.joined_on.year - ((today.month, today.day) < (u.joined_on.month, u.joined_on.day)) if u.joined_on else 0
    return {"years": years, "attendance": db.scalar(select(func.count()).select_from(R).where(R.user_id == uid, R.status.in_(["present", "late"]))),
            "lessons": db.scalar(select(func.count()).select_from(U).where(U.user_id == uid, U.done_at.is_not(None))),
            "quizzes": db.scalar(select(func.count(func.distinct(Q.quiz_id))).where(Q.user_id == uid))}


def milestones(db: Session, uid) -> list[dict]:
    got = count(db, uid)
    return [{"kind": k, "count": got[k], "reached": max((s for s in steps if s <= got[k]), default=0), "next": next((s for s in steps if s > got[k]), None)} for k, steps in STEPS.items()]


@router.get("")
def overview(user: User = Depends(member), db: Session = Depends(get_db)):
    names, manage = dict(db.execute(select(User.id, User.full_name)).all()), "recognition.manage" in permissions_of(user)
    row = lambda a: {**jsonable(a, hide=("created_by",)), "name": names.get(a.user_id, ""), "by": names.get(a.created_by, "")}
    active = {u.id for u in active_members(db)}
    s = select(A).order_by(A.awarded_on.desc(), A.created_at.desc()).limit(200)
    return {"mine": [row(a) for a in db.scalars(select(A).where(A.user_id == user.id).order_by(A.awarded_on.desc()))], "milestones": milestones(db, user.id),
            "wall": [row(a) for a in db.scalars(s if manage else s.where(A.is_shared)) if a.user_id in active]}


@router.get("/ideas")
def ideas(_: User = Depends(CAN), db: Session = Depends(get_db)):
    """Facts from the records of the last 90 days. A leader decides; nothing is awarded automatically."""
    today, R = local_now(db).date(), m.AttendanceRecord
    out = []
    since = today - timedelta(days=90)
    rows: dict = {}
    for uid, st, n in db.execute(select(R.user_id, R.status, func.count()).join(m.Event, m.Event.id == R.event_id).where(func.date(m.Event.starts_at) >= since).group_by(R.user_id, R.status)):
        rows.setdefault(uid, {})[st] = n
    for u in active_members(db):
        r = rows.get(u.id, {})
        total, came = sum(r.values()), r.get("present", 0) + r.get("late", 0)
        if total >= 5 and came / total >= 0.9:
            out.append({"user_id": u.id, "name": u.full_name, "kind": "attendance", "a": came, "b": total})
        if u.joined_on and u.joined_on.year < today.year and u.joined_on.month == today.month:
            out.append({"user_id": u.id, "name": u.full_name, "kind": "years", "a": today.year - u.joined_on.year, "b": u.joined_on.day})
    return out


def person(db: Session, uid) -> User:
    u = db.get(User, uid)
    if not u or not is_member(u):
        raise HTTPException(422, {"field": "user_id", "message": "Choose an active member."})
    return u


def valid(db: Session, body: AwardIn) -> User:
    if body.awarded_on > local_now(db).date():
        raise HTTPException(422, {"field": "awarded_on", "message": "The date cannot be in the future."})
    return person(db, body.user_id)


@router.post("", status_code=201)
def give(body: AwardIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    if body.user_id == user.id:
        raise HTTPException(403, "Another leader must recognise you.")
    u = valid(db, body)
    a = A(**body.model_dump(), created_by=user.id)
    db.add(a)
    db.flush()
    notify(db, [u], f"The choir recognises you: {a.title}", a.text[:300], "/dashboard/recognition")
    audit(db, user, "award.given", "award", a.id, f"{u.full_name}: {a.title}", request=request)
    db.commit()
    return {"id": a.id}


@router.put("/{aid}")
def edit(aid: UUID, body: AwardIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    a = db.get(A, aid)
    if not a:
        raise HTTPException(404, "This record no longer exists.")
    if user.id in (a.user_id, body.user_id):
        raise HTTPException(403, "Another leader must recognise you.")
    u = valid(db, body)
    for k, v in body.model_dump().items():
        setattr(a, k, v)
    audit(db, user, "award.updated", "award", a.id, f"{u.full_name}: {a.title}", request=request)
    db.commit()
    return {"id": a.id}


@router.delete("/{aid}")
def remove(aid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    a = db.get(A, aid)
    if a:
        audit(db, user, "award.deleted", "award", a.id, a.title, request=request)
        db.delete(a)
        db.commit()
    return {"ok": True}


@router.post("/{aid}/share")
def share(aid: UUID, body: dict, user: User = Depends(member), db: Session = Depends(get_db)):
    """The member decides if other members see it."""
    a = db.get(A, aid)
    if not a or a.user_id != user.id:
        raise HTTPException(404, "This record no longer exists.")
    a.is_shared = body.get("shared") is True
    db.commit()
    return {"shared": a.is_shared}
