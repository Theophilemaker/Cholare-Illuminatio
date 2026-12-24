"""Journeys of the choir: who comes, which vehicle, which room, and what happens when."""
import secrets
from datetime import datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, is_member, jsonable, member, now, permissions_of, require
from ...models import User
from ...services.notify import active_members, notify
from ...services.site import get_group, local_now
from ...services.table import csv_file

router = APIRouter(prefix="/travel", tags=["Travel"])
T, W = m.Travel, m.TravelPerson
Short = Annotated[str, Field(max_length=160)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Vehicle(Strict):
    id: str = Field(default="", max_length=12)
    name: str = Field(min_length=1, max_length=80)
    seats: int = Field(ge=1, le=100)
    driver: Short = ""
    phone: str = Field(default="", max_length=30)


class Room(Strict):
    id: str = Field(default="", max_length=12)
    name: str = Field(min_length=1, max_length=80)
    beds: int = Field(ge=1, le=100)
    place: Short = ""


class Line(Strict):
    at: datetime
    what: str = Field(min_length=1, max_length=200)


class Todo(Strict):
    id: str = Field(default="", max_length=12)
    label: str = Field(min_length=1, max_length=200)
    done: bool = False


class TravelIn(Strict):
    title: str = Field(min_length=3, max_length=160)
    event_id: UUID | None = None
    coordinator_id: UUID | None = None
    destination: str = Field(min_length=2, max_length=200)
    purpose: str = Field(default="", max_length=500)
    budget: int = Field(default=0, ge=0, le=10_000_000_000)
    meeting_point: str = Field(default="", max_length=200)
    leaves_at: datetime
    returns_at: datetime | None = None
    advice: str = Field(default="", max_length=4000)
    vehicles: list[Vehicle] = Field(default=[], max_length=20)
    rooms: list[Room] = Field(default=[], max_length=60)
    timetable: list[Line] = Field(default=[], max_length=60)
    checklist: list[Todo] = Field(default=[], max_length=60)
    people_ids: list[UUID] = Field(default=[], max_length=400)


def manages(user: User) -> bool:
    return "travel.manage" in permissions_of(user)


def runs(t: T, user: User) -> bool:
    return manages(user) or t.coordinator_id == user.id


def find(db: Session, tid: UUID, user: User, lead: bool = False) -> T:
    t = db.scalar(select(T).where(T.id == tid).with_for_update())
    if not t or not (runs(t, user) or not lead and t.status != "draft" and any(p.user_id == user.id for p in t.people)):
        raise HTTPException(404, "This journey is not available.")
    return t


def brief(t: T, user: User) -> dict:
    me = next((p for p in t.people if p.user_id == user.id), None)
    return {**{k: getattr(t, k) for k in ("id", "title", "destination", "meeting_point", "leaves_at", "returns_at", "status")}, "can_run": runs(t, user), "my_answer": me.answer if me else None,
            "count": {a: sum(1 for p in t.people if p.answer == a) for a in ("yes", "no", "")} if runs(t, user) else None}


def emergency_open(t: T) -> bool:
    """The contacts are open from three days before the departure until three days after the return."""
    end = (t.returns_at or t.leaves_at + timedelta(days=2)) + timedelta(days=3)
    return t.status in ("open", "done") and t.leaves_at - timedelta(days=3) <= now() <= end


def full(db: Session, t: T, user: User) -> dict:
    d, lead = {**brief(t, user), **jsonable(t, hide=("people", "created_at", "updated_at", "checklist", "budget"))}, runs(t, user)
    names = {u.id: u for u in db.scalars(select(User).where(User.id.in_([p.user_id for p in t.people] + [t.coordinator_id])))}
    c = names.get(t.coordinator_id)
    d["coordinator"] = {"name": c.full_name, "phone": c.phone} if c else None
    d["event"] = db.get(m.Event, t.event_id).title if t.event_id else ""
    if lead:
        F = m.FinanceEntry
        sums = {k: str(v) for k, v in db.execute(select(F.kind, func.sum(F.amount)).where(F.travel_id == t.id, F.status == "approved").group_by(F.kind)).all()}
        d["budget"], d["money"] = t.budget, {"given": sums.get("income", "0"), "spent": sums.get("expense", "0"), "currency": get_group(db, "system").currency}
        d["emergency"] = bool(emergency_open(t))
        d["checklist"] = t.checklist
        d["people"] = sorted(({"id": p.user_id, "name": names[p.user_id].full_name, "phone": names[p.user_id].phone, "section": names[p.user_id].section.name if names[p.user_id].section else "", "family": names[p.user_id].family.name if names[p.user_id].family else "", "answer": p.answer, "needs": p.needs,
                               "vehicle": p.vehicle, "room": p.room} for p in t.people if p.user_id in names), key=lambda x: x["name"])
    me = next((p for p in t.people if p.user_id == user.id), None)
    if me:
        # A participant sees the own vehicle and room, and who shares them. Nothing about the others.
        same = lambda k: sorted(names[p.user_id].full_name for p in t.people if p.user_id != me.user_id and p.answer == "yes" and getattr(p, k) == getattr(me, k) and p.user_id in names) if getattr(me, k) else []  # noqa: E731
        d["me"] = {"answer": me.answer, "needs": me.needs, "vehicle": next((v for v in t.vehicles if v["id"] == me.vehicle), None), "room": next((r for r in t.rooms if r["id"] == me.room), None), "with_vehicle": same("vehicle"), "with_room": same("room")}
    if not lead:
        d.pop("vehicles"), d.pop("rooms")
    return d


@router.get("")
def journeys(user: User = Depends(member), db: Session = Depends(get_db)):
    rows = [t for t in db.scalars(select(T).order_by(T.leaves_at.desc()).limit(200)) if runs(t, user) or t.status != "draft" and any(p.user_id == user.id for p in t.people)]
    d = {"can_manage": manages(user), "items": [brief(t, user) for t in rows]}
    if manages(user) or any(t.coordinator_id == user.id for t in rows):
        d["people"] = [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else ""} for u in sorted(active_members(db), key=lambda u: u.full_name)]
        d["events"] = [{"id": e.id, "title": e.title, "starts_at": e.starts_at} for e in db.scalars(select(m.Event).where(m.Event.status != "archived", m.Event.starts_at > now()).order_by(m.Event.starts_at).limit(60))]
    return d


def fill(db: Session, t: T, body: TravelIn) -> list[User]:
    """Writes the plan and returns the people who are new on it."""
    if body.returns_at and body.returns_at < body.leaves_at:
        raise HTTPException(422, {"field": "returns_at", "message": "The return is before the departure."})
    if body.event_id and not db.get(m.Event, body.event_id):
        raise HTTPException(422, {"field": "event_id", "message": "Choose an activity from the list."})
    c = db.get(User, body.coordinator_id) if body.coordinator_id else None
    if body.coordinator_id and (not c or not is_member(c)):
        raise HTTPException(422, {"field": "coordinator_id", "message": "Choose an active member."})
    want = {u.id: u for u in db.scalars(select(User).where(User.id.in_(body.people_ids))) if is_member(u) and u.account_status == "active"}
    if len(want) != len(set(body.people_ids)):
        raise HTTPException(422, {"field": "people_ids", "message": "Choose active members from the list."})
    for k in ("title", "event_id", "coordinator_id", "destination", "purpose", "budget", "meeting_point", "leaves_at", "returns_at", "advice"):
        setattr(t, k, getattr(body, k))
    for k in ("vehicles", "rooms", "checklist"):
        rows, ids = [x.model_dump() for x in getattr(body, k)], set()
        for r in rows:
            if not r["id"] or r["id"] in ids:
                r["id"] = secrets.token_hex(4)
            ids.add(r["id"])
        setattr(t, k, rows)
    t.timetable = sorted((x.model_dump(mode="json") for x in body.timetable), key=lambda x: x["at"])
    have = {p.user_id for p in t.people}
    t.people = [p for p in t.people if p.user_id in want]
    new = [u for i, u in want.items() if i not in have]
    t.people += [W(user_id=u.id) for u in new]
    vs, rs = {v["id"] for v in t.vehicles}, {r["id"] for r in t.rooms}
    for p in t.people:
        p.vehicle, p.room = p.vehicle if p.vehicle in vs else "", p.room if p.room in rs else ""
    return new


def invite(db: Session, t: T, people) -> None:
    notify(db, people, f"Journey: {t.title}", f"{t.leaves_at.astimezone(local_now(db).tzinfo):%A %d %B, %H:%M}. {t.destination}", "/dashboard/travel")


@router.post("", status_code=201)
def create(body: TravelIn, request: Request, user: User = Depends(require("travel.manage")), db: Session = Depends(get_db)):
    t = T(status="draft", people=[])
    fill(db, t, body)
    db.add(t)
    db.flush()
    audit(db, user, "travel.created", "travel", t.id, t.title, request=request)
    db.commit()
    return full(db, t, user)


@router.get("/{tid}")
def one(tid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    return full(db, find(db, tid, user), user)


@router.put("/{tid}")
def edit(tid: UUID, body: TravelIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    t = find(db, tid, user, True)
    if t.status in ("done", "cancelled"):
        raise HTTPException(409, "This journey is over and locked.")
    if body.coordinator_id != t.coordinator_id and not manages(user):
        raise HTTPException(403, "Only a leader can choose another coordinator.")
    old = (t.leaves_at, t.meeting_point, t.destination)
    new = fill(db, t, body)
    if t.status == "open":
        invite(db, t, new)
        if old != (t.leaves_at, t.meeting_point, t.destination):
            ids = {u.id for u in new}
            notify(db, [db.get(User, p.user_id) for p in t.people if p.answer != "no" and p.user_id not in ids], f"Journey changed: {t.title}", f"{t.leaves_at.astimezone(local_now(db).tzinfo):%A %d %B, %H:%M}. {t.meeting_point or t.destination}", "/dashboard/travel")
    audit(db, user, "travel.updated", "travel", t.id, t.title, request=request)
    db.commit()
    return full(db, t, user)


class StatusIn(Strict):
    status: Literal["open", "done", "cancelled"]


@router.post("/{tid}/status")
def status(tid: UUID, body: StatusIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    t = find(db, tid, user, True)
    allowed = {"draft": ("open", "cancelled"), "open": ("done", "cancelled")}
    if body.status not in allowed.get(t.status, ()):
        raise HTTPException(409, "This journey is over and locked.")
    was, t.status = t.status, body.status
    people = [db.get(User, p.user_id) for p in t.people]
    if body.status == "open":
        invite(db, t, people)
    elif body.status == "cancelled" and was == "open":
        notify(db, people, f"Journey cancelled: {t.title}", "", "/dashboard/travel")
    audit(db, user, f"travel.{body.status}", "travel", t.id, t.title, request=request)
    db.commit()
    return full(db, t, user)


class AnswerIn(Strict):
    answer: Literal["yes", "no"]
    needs: str = Field(default="", max_length=500)


@router.put("/{tid}/answer")
def answer(tid: UUID, body: AnswerIn, user: User = Depends(member), db: Session = Depends(get_db)):
    t = find(db, tid, user)
    me = next((p for p in t.people if p.user_id == user.id), None)
    if not me or t.status != "open" or t.leaves_at < now():
        raise HTTPException(409, "You can answer only before the departure.")
    if body.answer == "no" and me.answer == "yes":
        me.vehicle = me.room = ""
        c = db.get(User, t.coordinator_id) if t.coordinator_id else None
        notify(db, [c] if c and c.id != user.id else [], f"No longer comes: {user.full_name}", t.title, "/dashboard/travel")
    me.answer, me.needs = body.answer, body.needs if body.answer == "yes" else ""
    db.commit()
    return full(db, t, user)


class Place(Strict):
    user_id: UUID
    vehicle: str = Field(default="", max_length=12)
    room: str = Field(default="", max_length=12)


@router.put("/{tid}/places")
def places(tid: UUID, body: list[Place], user: User = Depends(member), db: Session = Depends(get_db)):
    """Who sits where and sleeps where. A vehicle or room is never fuller than it is."""
    t = find(db, tid, user, True)
    if t.status in ("done", "cancelled"):
        raise HTTPException(409, "This journey is over and locked.")
    who = {p.user_id: p for p in t.people}
    for x in body:
        if x.user_id not in who:
            raise HTTPException(422, "Choose people of this journey.")
        who[x.user_id].vehicle, who[x.user_id].room = x.vehicle, x.room
    for key, rows, most in (("vehicle", t.vehicles, "seats"), ("room", t.rooms, "beds")):
        size = {r["id"]: r for r in rows}
        for i in {getattr(p, key) for p in t.people} - {""}:
            if i not in size:
                raise HTTPException(422, "Choose from the list.")
            if sum(1 for p in t.people if getattr(p, key) == i and p.answer != "no") > size[i][most]:
                raise HTTPException(409, f"Too many people: {size[i]['name']}")
    db.commit()
    return full(db, t, user)


@router.post("/{tid}/emergency")
def emergency(tid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """Whom to call for each traveller. Only the organisers, only around the journey, and each opening is written down."""
    t = find(db, tid, user, True)
    if not emergency_open(t):
        raise HTTPException(409, "The emergency contacts open three days before the departure and close three days after the return.")
    rows = [u for u in (db.get(User, p.user_id) for p in t.people if p.answer == "yes") if u]
    audit(db, user, "travel.emergency", "travel", t.id, t.title, request=request)
    db.commit()
    return [{"id": u.id, "name": u.full_name, "phone": u.phone, "contact": u.profile.emergency_contact if u.profile else ""} for u in sorted(rows, key=lambda u: u.full_name)]


@router.get("/{tid}/list.csv")
def export(tid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    d = full(db, find(db, tid, user, True), user)
    name = {x["id"]: x["name"] for x in d["vehicles"] + d["rooms"]}
    audit(db, user, "travel.exported", "travel", tid, d["title"], request=request)
    db.commit()
    return csv_file("cims-journey", ["Name", "Phone", "Voice", "Family", "Comes", "Vehicle", "Room"], [[p["name"], p["phone"], p["section"], p["family"], {"yes": "yes", "no": "no"}.get(p["answer"], ""), name.get(p["vehicle"], ""), name.get(p["room"], "")] for p in d["people"]])


@router.delete("/{tid}")
def delete(tid: UUID, request: Request, user: User = Depends(require("travel.manage")), db: Session = Depends(get_db)):
    t = find(db, tid, user, True)
    if t.status != "draft":
        raise HTTPException(409, "Only a draft can be deleted. Cancel the journey instead.")
    audit(db, user, "travel.deleted", "travel", tid, t.title, request=request)
    from .daily import drop_files
    drop_files(db, "travel", tid)
    db.delete(t)
    db.commit()
    return {"ok": True}
