"""Recognition by leaders, and milestones that CIMS counts from real records."""
from datetime import date, timedelta
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, is_member, now, jsonable, member, permissions_of, require
from ...models import User
from ...services.notify import active_members, alumni_users, is_alum, notify
from ...services.site import local_now

router = APIRouter(prefix="/recognition", tags=["Recognition"])
A, K = m.Award, m.AwardKind
CAN = require("recognition.manage")
STEPS = {"years": (1, 2, 3, 5, 10, 15, 20, 25), "attendance": (10, 25, 50, 100, 200, 300), "lessons": (5, 10, 25, 50), "quizzes": (5, 10, 25), "courses": (1, 3, 5, 10), "hours": (10, 25, 50, 100, 250)}


class AwardIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    user_id: UUID
    kind: str = Field(max_length=20)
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
            "courses": db.scalar(select(func.count()).select_from(m.CourseStudent).where(m.CourseStudent.user_id == uid, m.CourseStudent.finished_at.is_not(None))),
            "hours": db.scalar(select(func.coalesce(func.sum(m.OutreachVolunteer.hours), 0)).where(m.OutreachVolunteer.user_id == uid)),
            "quizzes": db.scalar(select(func.count(func.distinct(Q.quiz_id))).where(Q.user_id == uid))}


def milestones(db: Session, uid) -> list[dict]:
    got = count(db, uid)
    return [{"kind": k, "count": got[k], "reached": max((s for s in steps if s <= got[k]), default=0), "next": next((s for s in steps if s > got[k]), None)} for k, steps in STEPS.items()]


def coming(db: Session) -> list[dict]:
    """Members who reach a round number of years in the choir within 60 days."""
    today, out = local_now(db).date(), []
    for u in active_members(db):
        if not u.joined_on:
            continue
        for y in STEPS["years"]:
            try:
                on = u.joined_on.replace(year=u.joined_on.year + y)
            except ValueError:  # 29 February
                on = date(u.joined_on.year + y, 3, 1)
            if today <= on <= today + timedelta(days=60):
                out.append({"user_id": u.id, "name": u.full_name, "years": y, "on": on})
    return sorted(out, key=lambda x: x["on"])


@router.get("")
def overview(user: User = Depends(member), db: Session = Depends(get_db)):
    names, manage = dict(db.execute(select(User.id, User.full_name)).all()), "recognition.manage" in permissions_of(user)
    row = lambda a: {**jsonable(a, hide=("created_by",)), "name": names.get(a.user_id, ""), "by": names.get(a.created_by, "")}
    active = {u.id for u in active_members(db)} | {u.id for u in alumni_users(db)}
    since = local_now(db).date() - timedelta(days=365)
    s = select(A).order_by(A.awarded_on.desc(), A.created_at.desc()).limit(200)
    return {"numbers": {"year": db.scalar(select(func.count()).select_from(A).where(A.awarded_on > since)), "all": db.scalar(select(func.count()).select_from(A)), "waiting": db.scalar(select(func.count()).select_from(m.Nomination).where(m.Nomination.status == "waiting")) if manage else None, "certificates": db.scalar(select(func.count()).select_from(m.Certificate).where(m.Certificate.revoked_at.is_(None)))},
            "coming": coming(db) if manage else [], "alumni": [{"id": u.id, "name": u.full_name} for u in sorted(alumni_users(db), key=lambda u: u.full_name)] if manage else [],
            "kinds": [jsonable(k, hide=("created_at", "updated_at")) for k in db.scalars(select(K).order_by(K.position, K.name))], "mine": [row(a) for a in db.scalars(select(A).where(A.user_id == user.id).order_by(A.awarded_on.desc()))], "milestones": milestones(db, user.id),
            "wall": [row(a) for a in db.scalars(s if manage else s.where(A.is_shared)) if a.user_id in active]}


class KindIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=80)
    about: str = Field(default="", max_length=300)
    icon: Literal["star", "heart", "music", "crown", "calendar", "hands", "trophy", "sprout", "flame", "book", "mic", "medal"] = "star"
    colour: Literal["gold", "blue", "green", "wine", "purple", "teal"] = "gold"
    position: int = Field(default=0, ge=0, le=100)
    is_active: bool = True


@router.post("/kinds", status_code=201)
@router.put("/kinds/{code}")
def save_kind(body: KindIn, request: Request, code: str | None = None, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """A reason is switched off, never deleted, so that older awards keep their badge."""
    k = db.get(K, code) if code else K(code=uuid4().hex[:12])
    if not k:
        raise HTTPException(404, "This record no longer exists.")
    for f, v in body.model_dump().items():
        setattr(k, f, v)
    db.add(k)
    audit(db, user, "award.kind", "award", k.code, k.name, request=request)
    db.commit()
    return jsonable(k, hide=("created_at", "updated_at"))


@router.get("/ideas")
def ideas(_: User = Depends(CAN), db: Session = Depends(get_db)):
    """Facts from the records of the last 90 days. A leader decides; nothing is awarded automatically."""
    today, R = local_now(db).date(), m.AttendanceRecord
    out = []
    since = today - timedelta(days=90)
    rows: dict = {}
    for uid, st, n in db.execute(select(R.user_id, R.status, func.count()).join(m.Event, m.Event.id == R.event_id).where(R.status.in_(m.COUNTED), func.date(m.Event.starts_at) >= since).group_by(R.user_id, R.status)):
        rows.setdefault(uid, {})[st] = n
    for u in active_members(db):
        r = rows.get(u.id, {})
        total, came = sum(r.values()), r.get("present", 0) + r.get("late", 0)
        if total >= 5 and came / total >= 0.9:
            out.append({"user_id": u.id, "name": u.full_name, "kind": "attendance", "a": came, "b": total})
        if u.joined_on and u.joined_on.year < today.year and u.joined_on.month == today.month:
            out.append({"user_id": u.id, "name": u.full_name, "kind": "years", "a": today.year - u.joined_on.year, "b": u.joined_on.day})
    names = {u.id: u.full_name for u in active_members(db)}
    S, V, O = m.CourseStudent, m.OutreachVolunteer, m.OutreachProject
    for uid, n in db.execute(select(S.user_id, func.count()).where(S.finished_at > now() - timedelta(days=90)).group_by(S.user_id)):
        if uid in names:
            out.append({"user_id": uid, "name": names[uid], "kind": "courses", "a": n, "b": 0})
    for uid, h in db.execute(select(V.user_id, func.sum(V.hours)).join(O, O.id == V.project_id).where(O.status == "done", O.updated_at > now() - timedelta(days=90)).group_by(V.user_id).having(func.sum(V.hours) >= 5)):
        if uid in names:
            out.append({"user_id": uid, "name": names[uid], "kind": "hours", "a": h, "b": 0})
    return out


def person(db: Session, uid) -> User:
    u = db.get(User, uid)
    if not u or not (is_member(u) or is_alum(u)):
        raise HTTPException(422, {"field": "user_id", "message": "Choose an active member."})
    return u


def valid_kind(db: Session, code: str) -> None:
    k = db.get(K, code)
    if not k or not k.is_active:
        raise HTTPException(422, {"field": "kind", "message": "Choose a reason from the list."})


def valid(db: Session, body: AwardIn, old: str = "") -> User:
    if body.kind != old:
        valid_kind(db, body.kind)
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
    u = valid(db, body, a.kind)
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
