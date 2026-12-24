"""Social activities: family gatherings, celebrations, visits. They use the calendar and the attendance of every other activity.
A family leader proposes for the own family. Suivi des membres plans and decides."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, jsonable, member, now, permissions_of
from ...models import User
from ...services.groups import leads
from ...services.notify import active_members, notify, users_with
from .daily import drop_files
from .resources import tell_members

router = APIRouter(prefix="/social", tags=["Social activities"])
E = m.Event


class SocialIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    category: str = Field(min_length=3, max_length=60)
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=6000)
    starts_at: datetime
    ends_at: datetime | None = None
    venue: str = Field(default="", max_length=200)
    family_id: UUID | None = None  # empty = the whole choir
    coordinator_id: UUID | None = None
    budget: int | None = Field(default=None, ge=0, le=1_000_000_000)
    status: Literal["draft", "published", "private", "cancelled"] = "draft"

    @model_validator(mode="after")
    def times(self):
        if self.starts_at.tzinfo is None or (self.ends_at and self.ends_at.tzinfo is None):
            raise ValueError("Times need a time zone")
        if self.ends_at and self.ends_at < self.starts_at:
            raise ValueError("The end time must be after the start time")
        return self


def scope(user: User = Depends(member), db: Session = Depends(get_db)):
    boss, fams = "social.manage" in permissions_of(user), leads(db, user)["family"]
    if not boss and not fams and not db.scalar(select(E.id).where(E.coordinator_id == user.id, E.category != "").limit(1)):
        raise HTTPException(403, "Your role does not allow this action.")
    return boss, {f.id: f for f in fams}


def out(db: Session, e: m.Event, boss: bool, user: User) -> dict:
    names = dict(db.execute(select(User.id, User.full_name)).all())
    fam = db.get(m.ChoirFamily, e.family_id) if e.family_id else None
    came = db.scalar(select(func.count()).select_from(m.AttendanceRecord).where(m.AttendanceRecord.event_id == e.id, m.AttendanceRecord.status.in_(["present", "late"])))
    return {**jsonable(e, hide=("checklist",)), "family": fam.name if fam else "", "coordinator": names.get(e.coordinator_id, ""), "proposer": names.get(e.proposed_by, ""), "came": came, "past": e.starts_at < now(),
            "can_edit": boss or e.proposed_by == user.id and e.status in ("proposed", "declined"), "can_finish": e.status in ("published", "private") and e.starts_at < now() and (boss or e.coordinator_id == user.id or e.proposed_by == user.id)}


@router.get("")
def overview(x=Depends(scope), user: User = Depends(member), db: Session = Depends(get_db)):
    boss, fams = x
    s = select(E).where(E.category != "")
    if not boss:
        s = s.where(or_(E.family_id.in_(fams) & (E.status != "private") & (E.status != "draft"), E.coordinator_id == user.id, E.proposed_by == user.id))
    used = db.scalars(select(E.category).where(E.category != "").distinct())
    return {"items": [out(db, e, boss, user) for e in db.scalars(s.order_by(E.starts_at.desc()).limit(300))], "can_manage": boss, "used": sorted(used),
            "families": [{"id": f.id, "name": f.name} for f in (db.scalars(select(m.ChoirFamily).order_by(m.ChoirFamily.position)) if boss else fams.values())],
            "people": [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else ""} for u in sorted(active_members(db), key=lambda u: u.full_name) if boss or u.family_id in fams]}


def fill(db: Session, e: m.Event, body: SocialIn, boss: bool, fams: dict) -> None:
    if not boss and body.family_id not in fams:
        raise HTTPException(422, {"field": "family_id", "message": "Choose your own family."})
    if body.family_id and not db.get(m.ChoirFamily, body.family_id):
        raise HTTPException(422, {"field": "family_id", "message": "Choose a family from the list."})
    if body.coordinator_id and body.coordinator_id not in {u.id for u in active_members(db)}:
        raise HTTPException(422, {"field": "coordinator_id", "message": "Choose an active member."})
    for k, v in body.model_dump(exclude={"status"}).items():
        setattr(e, k, v)
    e.status = body.status if boss else "proposed"


def label(e: m.Event) -> str:
    """The activity log can be read by technical people. A private visit stays without its title there."""
    return "–" if e.status == "private" else e.title


@router.post("", status_code=201)
def create(body: SocialIn, request: Request, x=Depends(scope), user: User = Depends(member), db: Session = Depends(get_db)):
    boss, fams = x
    e = E(kind="event", audience="members", proposed_by=user.id)
    fill(db, e, body, boss, fams)
    db.add(e)
    db.flush()
    if e.status == "proposed":
        notify(db, [u for u in users_with(db, "social.manage") if u.id != user.id], f"Activity to decide: {e.title}", f"{user.full_name}, {fams[e.family_id].name}", "/dashboard/social")
    tell(db, e, None, user)
    audit(db, user, "social.created", "events", e.id, label(e), request=request)
    db.commit()
    return out(db, e, boss, user)


def tell(db: Session, e: m.Event, old: dict | None, user: User) -> None:
    tell_members(db, "events", e, old)
    if e.coordinator_id and e.coordinator_id != user.id and (not old or old["coordinator_id"] != str(e.coordinator_id)) and e.status in ("published", "private"):
        notify(db, [db.get(User, e.coordinator_id)], f"You coordinate: {e.title}", e.venue, "/dashboard/social")


def one(eid: UUID, db: Session) -> m.Event:
    e = db.scalar(select(E).where(E.id == eid, E.category != "").with_for_update())
    if not e:
        raise HTTPException(404, "Activity not found.")
    return e


@router.put("/{eid}")
def change(eid: UUID, body: SocialIn, request: Request, x=Depends(scope), user: User = Depends(member), db: Session = Depends(get_db)):
    (boss, fams), e = x, one(eid, db)
    if not out(db, e, boss, user)["can_edit"]:
        raise HTTPException(403, "Your role does not allow this action.")
    old = jsonable(e)
    fill(db, e, body, boss, fams)
    tell(db, e, old, user)
    audit(db, user, "social.updated", "events", e.id, label(e), request=request)
    db.commit()
    return out(db, e, boss, user)


class DecideIn(BaseModel):
    accept: bool
    note: str = Field(default="", max_length=500)


@router.post("/{eid}/decide")
def decide(eid: UUID, body: DecideIn, request: Request, x=Depends(scope), user: User = Depends(member), db: Session = Depends(get_db)):
    (boss, _), e = x, one(eid, db)
    if not boss:
        raise HTTPException(403, "Your role does not allow this action.")
    if e.status != "proposed":
        raise HTTPException(409, "Somebody has already decided about this.")
    if e.proposed_by == user.id:
        raise HTTPException(403, "Another leader must decide about your own proposal.")
    if not body.accept and not body.note.strip():
        raise HTTPException(422, {"field": "note", "message": "Write a short reason."})
    old = jsonable(e)
    e.status, e.decision_note = "published" if body.accept else "declined", body.note.strip()
    if e.proposed_by:
        notify(db, [db.get(User, e.proposed_by)], f"{'Accepted' if body.accept else 'Not accepted'}: {e.title}", e.decision_note, "/dashboard/social")
    tell(db, e, old, user)
    audit(db, user, "social.accepted" if body.accept else "social.declined", "events", e.id, e.title, request=request)
    db.commit()
    return out(db, e, True, user)


class OutcomeIn(BaseModel):
    outcome: str = Field(min_length=3, max_length=4000)


@router.post("/{eid}/finish")
def finish(eid: UUID, body: OutcomeIn, request: Request, x=Depends(scope), user: User = Depends(member), db: Session = Depends(get_db)):
    (boss, _), e = x, one(eid, db)
    if not out(db, e, boss, user)["can_finish"]:
        raise HTTPException(409, "Write the result after the activity has taken place.")
    e.outcome = body.outcome.strip()
    audit(db, user, "social.finished", "events", e.id, label(e), request=request)
    db.commit()
    return out(db, e, boss, user)


@router.delete("/{eid}")
def remove(eid: UUID, request: Request, x=Depends(scope), user: User = Depends(member), db: Session = Depends(get_db)):
    (boss, _), e = x, one(eid, db)
    if not out(db, e, boss, user)["can_edit"] or e.status == "published":
        raise HTTPException(409, "Cancel this activity first, so that everybody knows about it.")
    if db.scalar(select(m.AttendanceRecord.id).where(m.AttendanceRecord.event_id == e.id).limit(1)):
        raise HTTPException(409, "This activity has attendance records, so it stays in the history.")
    audit(db, user, "social.deleted", "events", e.id, label(e), request=request)
    drop_files(db, "event", e.id)
    db.delete(e)
    db.commit()
    return {"ok": True}
