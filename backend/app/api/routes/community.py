"""Longer absences, check-in with the own phone, nominations, meetings with a mentor, service projects, cards and posters."""
from datetime import date, timedelta
from typing import Literal
from uuid import UUID

import segno
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, current_user, is_member, jsonable, member, now, permissions_of, rate_limit, require
from ...core.security import sign
from ...models import User
from ...services.groups import leads
from ...services.notify import active_members, notify, reaches, users_with
from .recognition import valid_kind
from ...services.site import get_group, local_now, media_by_id

router = APIRouter(tags=["Community"])


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


names_of = lambda db: dict(db.execute(select(User.id, User.full_name)).all())  # noqa: E731


def first(db: Session, model, rid: UUID, lock: bool = True):
    x = db.get(model, rid, with_for_update=lock)
    if not x:
        raise HTTPException(404, "This record no longer exists.")
    return x


# ---------------------------------------------------------------- longer absences
A = m.Absence


class AbsenceIn(In):
    from_on: date
    until_on: date
    reason: str = Field(min_length=3, max_length=500)

    @model_validator(mode="after")
    def days(self):
        if self.until_on < self.from_on or (self.until_on - self.from_on).days > 400:
            raise ValueError("The last day must be after the first day")
        return self


class DecideIn(In):
    accept: bool
    note: str = Field(default="", max_length=300)


def their_leader(db: Session, user: User, who: User) -> bool:
    if who.id == user.id:
        return False
    if "attendance.manage" in permissions_of(user):
        return True
    g = leads(db, user)
    return who.section_id in {x.id for x in g["section"]} or who.family_id in {x.id for x in g["family"]}


@router.get("/absences")
def absences(user: User = Depends(member), db: Session = Depends(get_db)):
    n, today = names_of(db), local_now(db).date()
    row = lambda a: {**jsonable(a, hide=("decided_by", "user_id")), "name": n.get(a.user_id, ""), "by": n.get(a.decided_by, "")}
    others = [(a, u) for a, u in db.execute(select(A, User).join(User, User.id == A.user_id).where(A.status.in_(["waiting", "accepted"]), A.until_on >= today - timedelta(days=30)).order_by(A.from_on)) if their_leader(db, user, u)]
    return {"mine": [row(a) for a in db.scalars(select(A).where(A.user_id == user.id).order_by(A.created_at.desc()).limit(50))], "waiting": [row(a) for a, _ in others if a.status == "waiting"], "away": [row(a) for a, _ in others if a.status == "accepted"],
            "leads": "attendance.manage" in permissions_of(user) or any(leads(db, user).values())}


@router.post("/absences", status_code=201)
def ask_absence(body: AbsenceIn, user: User = Depends(member), db: Session = Depends(get_db)):
    rate_limit(db, f"absence:{user.id}", 10, 86400)
    if body.until_on < local_now(db).date() - timedelta(days=14):
        raise HTTPException(422, {"field": "until_on", "message": "These days are too long ago. Use the correction of your attendance."})
    db.add(A(user_id=user.id, **body.model_dump()))
    own = [db.get(User, i) for i in ((user.section.leader_id, user.section.assistant_id) if user.section else ()) if i and i != user.id]
    notify(db, own or [u for u in users_with(db, "attendance.manage") if u.id != user.id], "A member asks for an absence", user.full_name, "/dashboard/absences")
    db.commit()
    return absences(user, db)


@router.post("/absences/{aid}/withdraw")
def withdraw_absence(aid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    a = first(db, A, aid)
    if a.user_id != user.id or a.status not in ("waiting", "accepted"):
        raise HTTPException(409, "This was already decided. Refresh the page.")
    a.status = "withdrawn"
    db.commit()
    return absences(user, db)


@router.post("/absences/{aid}")
def decide_absence(aid: UUID, body: DecideIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    a = first(db, A, aid)
    who = db.get(User, a.user_id)
    if not their_leader(db, user, who):
        raise HTTPException(403, "Your role does not allow this action.")
    if a.status != "waiting":
        raise HTTPException(409, "This was already decided. Refresh the page.")
    a.status, a.note, a.decided_by = "accepted" if body.accept else "declined", body.note, user.id
    notify(db, [who], "Your absence was accepted" if body.accept else "Your absence was not accepted", body.note, "/dashboard/absences")
    audit(db, user, f"absence.{a.status}", "member", who.id, who.full_name, request=request)
    db.commit()
    return absences(user, db)


# ---------------------------------------------------------------- check-in with the own phone
SECONDS = 45


def door_code(eid, step: int) -> str:
    return sign(f"door|{eid}|{step}")[:24]


def open_now(e) -> bool:
    return bool(e and e.status == "published" and e.starts_at - timedelta(hours=1) <= now() <= (e.ends_at or e.starts_at + timedelta(hours=4)) + timedelta(minutes=30))


@router.get("/checkin/{eid}/screen")
def screen(eid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The code for a screen in the hall. It changes every 45 seconds, so a photo of it is soon worthless."""
    from .people import attendance_scope
    attendance_scope(db, user)
    e = db.get(m.Event, eid)
    if not open_now(e):
        raise HTTPException(409, "This code works from one hour before the activity until 30 minutes after it.")
    step = int(now().timestamp()) // SECONDS
    R = m.AttendanceRecord
    return {"title": e.title, "seconds": SECONDS - int(now().timestamp()) % SECONDS, "came": db.scalar(select(func.count()).select_from(R).where(R.event_id == eid, R.status.in_(["present", "late"]))),
            "qr": segno.make(f"{get_settings().app_url}/dashboard/checkin?e={eid}&c={door_code(eid, step)}", error="m").svg_data_uri(scale=10, dark="#071C46", light="#fff", border=2)}


def meeting_open(x) -> bool:
    return x.status != "cancelled" and x.minutes_status != "approved" and x.starts_at - timedelta(hours=1) <= now() <= x.starts_at + timedelta(hours=5)


@router.get("/meetings/{mid}/screen")
def meeting_screen(mid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    from .work import get_meeting
    x = get_meeting(db, mid, user, True)
    if not meeting_open(x):
        raise HTTPException(409, "This code works from one hour before the meeting until five hours after its start.")
    step = int(now().timestamp()) // SECONDS
    return {"title": x.title, "seconds": SECONDS - int(now().timestamp()) % SECONDS, "came": sum(p.presence == "present" for p in x.people),
            "qr": segno.make(f"{get_settings().app_url}/dashboard/checkin?m={mid}&c={door_code(f'meeting:{mid}', step)}", error="m").svg_data_uri(scale=10, dark="#071C46", light="#fff", border=2)}


class MeetingDoorIn(In):
    code: str = Field(min_length=10, max_length=40)


@router.post("/meetings/{mid}/checkin")
def check_in_meeting(mid: UUID, body: MeetingDoorIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """Only somebody who is invited, and only with the code of this minute."""
    rate_limit(db, f"door:{user.id}", 20, 3600)
    x, step = db.get(m.Meeting, mid), int(now().timestamp()) // SECONDS
    p = db.scalar(select(m.MeetingPerson).where(m.MeetingPerson.meeting_id == mid, m.MeetingPerson.user_id == user.id).with_for_update())
    if not x or not p or not meeting_open(x):
        raise HTTPException(409, "There is no check-in for you at this meeting now.")
    if body.code not in (door_code(f"meeting:{mid}", step), door_code(f"meeting:{mid}", step - 1)):
        raise HTTPException(409, "This code is too old. Scan the code on the screen again.")
    if p.presence == "present":
        return {"title": x.title, "status": "present", "again": True}
    if p.presence != "invited":
        raise HTTPException(409, "The organiser has already recorded something else. Speak with the organiser.")
    p.presence = "present"
    audit(db, user, "meeting.self", "meeting", mid, x.title, request=request)
    db.commit()
    return {"title": x.title, "status": "present", "again": False}


class DoorIn(In):
    event_id: UUID
    code: str = Field(min_length=10, max_length=40)


@router.post("/checkin")
def check_in_self(body: DoorIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    rate_limit(db, f"door:{user.id}", 20, 3600)
    e, step, R = db.get(m.Event, body.event_id), int(now().timestamp()) // SECONDS, m.AttendanceRecord
    if not open_now(e) or not reaches(e, user):
        raise HTTPException(409, "There is no check-in for you at this activity now.")
    if body.code not in (door_code(e.id, step), door_code(e.id, step - 1)):
        raise HTTPException(409, "This code is too old. Scan the code on the screen again.")
    a = db.scalar(select(R).where(R.event_id == e.id, R.user_id == user.id).with_for_update())
    if a and a.status in ("present", "late"):
        return {"title": e.title, "status": a.status, "again": True}
    if a and a.status != "pending":  # a leader has already written something else
        raise HTTPException(409, "A leader has already recorded your attendance. Ask for a correction under Events and rehearsals.")
    status = "late" if now() > e.starts_at + timedelta(minutes=15) else "present"
    if a:
        a.status, a.recorded_by = status, user.id
    else:
        db.add(R(event_id=e.id, user_id=user.id, status=status, note="", recorded_by=user.id))
    audit(db, user, "attendance.self", "attendance", e.id, f"{e.title}: {user.full_name}", request=request)
    db.commit()
    return {"title": e.title, "status": status, "again": False}


def card_seal(u: User) -> str:
    return sign(f"card|{u.id}|{u.card_code}")[:20]


@router.get("/site/card/{number}/{seal}")
def verify_card(number: str, seal: str, request: Request, db: Session = Depends(get_db)):
    """For anybody who holds a card. It says only what is needed to know if the card is true."""
    from ...core.deps import client_ip
    rate_limit(db, f"card-check:{client_ip(request)}", 60, 3600)
    try:
        u = db.get(User, UUID(hex=number)) if len(number) == 32 else db.scalar(select(User).where(User.membership_number == number.upper()))
    except ValueError:
        u = None
    if not u or not u.card_code or card_seal(u) != seal:
        return {"valid": False}
    return {"valid": u.account_status == "active" and is_member(u), "name": u.full_name, "number": u.membership_number, "since": u.joined_on, "voice": u.section.name if u.section else "", "choir": get_group(db, "identity").name}


# ---------------------------------------------------------------- short lists for the choir history
@router.get("/documents-pick")
def pick_documents(_: User = Depends(require("history.manage")), db: Session = Depends(get_db)):
    """Only documents that every member or visitor may read. Leaders' documents never appear here."""
    D_ = m.Document
    return [{"id": d.id, "name": d.title} for d in db.scalars(select(D_).where(D_.audience.in_(("members", "public")), ~D_.is_archived).order_by(D_.title).limit(500))]


@router.get("/events-pick")
def pick_events(_: User = Depends(require("history.manage")), user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": e.id, "name": f"{e.title} ({e.starts_at:%Y-%m-%d})"} for e in db.scalars(select(m.Event).where(m.Event.audience.in_(("members", "public"))).order_by(m.Event.starts_at.desc()).limit(500))]


# ---------------------------------------------------------------- nominations
N = m.Nomination


class NominateIn(In):
    user_id: UUID
    kind: str = Field(max_length=20)
    reason: str = Field(min_length=10, max_length=1000)


class NominationIn(DecideIn):
    title: str = Field(default="", max_length=160)


@router.get("/nominations")
def nominations(user: User = Depends(member), db: Session = Depends(get_db)):
    n, boss = names_of(db), "recognition.manage" in permissions_of(user)
    row = lambda x: {**jsonable(x, hide=("created_by", "decided_by", "user_id")), "name": n.get(x.user_id, ""), "by": n.get(x.created_by, "")}
    return {"mine": [row(x) for x in db.scalars(select(N).where(N.created_by == user.id).order_by(N.created_at.desc()).limit(30))], "waiting": [row(x) for x in db.scalars(select(N).where(N.status == "waiting", N.created_by != user.id, N.user_id != user.id).order_by(N.created_at))] if boss else [],
            "people": [{"id": u.id, "name": u.full_name} for u in sorted(active_members(db), key=lambda u: u.full_name) if u.id != user.id]}


@router.post("/nominations", status_code=201)
def nominate(body: NominateIn, user: User = Depends(member), db: Session = Depends(get_db)):
    rate_limit(db, f"nominate:{user.id}", 5, 86400)
    if body.user_id == user.id or body.user_id not in {u.id for u in active_members(db)}:
        raise HTTPException(422, {"field": "user_id", "message": "Choose another active member."})
    valid_kind(db, body.kind)
    db.add(N(created_by=user.id, **body.model_dump()))
    notify(db, [u for u in users_with(db, "recognition.manage") if u.id not in (user.id, body.user_id)], "A member is proposed for recognition", "", "/dashboard/recognition")
    db.commit()
    return nominations(user, db)


@router.post("/nominations/{nid}")
def decide_nomination(nid: UUID, body: NominationIn, request: Request, user: User = Depends(require("recognition.manage")), db: Session = Depends(get_db)):
    x = first(db, N, nid)
    if user.id in (x.created_by, x.user_id):
        raise HTTPException(403, "Another person must do this.")
    if x.status != "waiting":
        raise HTTPException(409, "This was already decided. Refresh the page.")
    if body.accept and len(body.title) < 2:
        raise HTTPException(422, {"field": "title", "message": "Write a title."})
    x.status, x.note, x.decided_by = "accepted" if body.accept else "declined", body.note, user.id
    if body.accept:
        db.add(m.Award(user_id=x.user_id, kind=x.kind, title=body.title, text=body.note, awarded_on=local_now(db).date(), created_by=user.id))
        notify(db, [db.get(User, x.user_id)], f"The choir recognises you: {body.title}", body.note, "/dashboard/recognition")
    if x.created_by:
        notify(db, [db.get(User, x.created_by)], "Your proposal was accepted" if body.accept else "Your proposal was not accepted", "" if body.accept else body.note, "/dashboard/recognition")
    audit(db, user, f"nomination.{x.status}", "award", nid, names_of(db).get(x.user_id, ""), request=request)
    db.commit()
    return nominations(user, db)


# ---------------------------------------------------------------- meetings of mentor and mentee
S = m.MentorSession


class SessionIn(In):
    at: AwareDatetime
    topic: str = Field(min_length=2, max_length=200)
    note: str = Field(default="", max_length=1000)
    is_done: bool = False


def pair(db: Session, mid: UUID, user: User, write: bool = False):
    x = db.get(m.Mentorship, mid)
    if not x or user.id not in (x.mentee_id, x.mentor_id) or x.status not in ("active", "ended"):
        raise HTTPException(404, "This mentorship is not available.")
    if write and x.status != "active":
        raise HTTPException(409, "This mentorship has ended.")
    return x


@router.get("/mentorships/{mid}/sessions")
def sessions(mid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Only the two people see their meetings."""
    pair(db, mid, user)
    return [jsonable(s, hide=("mentorship_id",)) for s in db.scalars(select(S).where(S.mentorship_id == mid).order_by(S.at.desc()))]


@router.post("/mentorships/{mid}/sessions", status_code=201)
def add_session(mid: UUID, body: SessionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    x = pair(db, mid, user, True)
    rate_limit(db, f"mentor-session:{user.id}", 20, 86400)
    db.add(S(mentorship_id=mid, **body.model_dump()))
    notify(db, [db.get(User, i) for i in (x.mentee_id, x.mentor_id) if i != user.id], "A meeting with your mentor or mentee is planned", body.topic, "/dashboard/mentorship")
    db.commit()
    return sessions(mid, user, db)


@router.put("/mentorships/{mid}/sessions/{sid}")
def edit_session(mid: UUID, sid: UUID, body: SessionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pair(db, mid, user, True)
    s = first(db, S, sid)
    if s.mentorship_id != mid:
        raise HTTPException(404, "This record no longer exists.")
    for k, v in body.model_dump().items():
        setattr(s, k, v)
    db.commit()
    return sessions(mid, user, db)


# ---------------------------------------------------------------- service to others
P, Vol = m.OutreachProject, m.OutreachVolunteer
LEAD = require("outreach.manage")


class Step(In):
    label: str = Field(min_length=1, max_length=200)
    done: bool = False


class ProjectIn(In):
    title: str = Field(min_length=3, max_length=160)
    kind: Literal["visit", "charity", "hospital", "education", "singing", "environment", "other"] = "other"
    goal: str = Field(min_length=10, max_length=4000)
    place: str = Field(default="", max_length=200)
    starts_on: date | None = None
    ends_on: date | None = None
    budget: int = Field(default=0, ge=0, le=1_000_000_000)
    coordinator_id: UUID | None = None
    target: str = Field(default="", max_length=300)
    resources: str = Field(default="", max_length=3000)
    helpers: int = Field(default=0, ge=0, le=1000)
    steps: list[Step] = Field(default=[], max_length=60)

    @model_validator(mode="after")
    def days(self):
        if self.starts_on and self.ends_on and self.ends_on < self.starts_on:
            raise ValueError("The last day must be after the first day")
        return self


class FinishIn(In):
    helped: int = Field(ge=0, le=1_000_000)
    outcome: str = Field(min_length=10, max_length=6000)
    image_id: UUID | None = None
    is_public: bool = False
    photo_consent: bool = False
    hours: dict[UUID, int] = {}


def runs(user: User, p) -> bool:
    return "outreach.manage" in permissions_of(user) or p.coordinator_id == user.id


def money(db: Session, pid) -> dict:
    F = m.FinanceEntry
    d = dict(db.execute(select(F.kind, func.sum(F.amount)).where(F.project_id == pid, F.status == "approved").group_by(F.kind)).all())
    return {"given": str(d.get("income") or 0), "spent": str(d.get("expense") or 0)}


def project_out(db: Session, p, user: User, n: dict) -> dict:
    vols = list(db.scalars(select(Vol).where(Vol.project_id == p.id)))
    d = {**jsonable(p, hide=("created_by", "decided_by")), "coordinator": n.get(p.coordinator_id, ""), "by": n.get(p.created_by, ""), "mine": p.created_by == user.id, "can_run": runs(user, p), "joined": any(v.user_id == user.id for v in vols),
         "volunteers": len(vols), "hours": sum(v.hours for v in vols), "image": media_by_id(db, p.image_id)}
    if runs(user, p) or "finance.view" in permissions_of(user):
        d |= {"people": [{"id": v.user_id, "name": n.get(v.user_id, ""), "hours": v.hours} for v in vols], "money": money(db, p.id)}
    return d


@router.get("/outreach")
def outreach(user: User = Depends(member), db: Session = Depends(get_db)):
    n, boss = names_of(db), "outreach.manage" in permissions_of(user)
    rows = [p for p in db.scalars(select(P).order_by(P.created_at.desc()).limit(200)) if boss or p.status in ("running", "done") or user.id in (p.created_by, p.coordinator_id)]
    done = [p for p in rows if p.status == "done"]
    return {"can_manage": boss, "currency": get_group(db, "system").currency, "items": [project_out(db, p, user, n) for p in rows], "totals": {"active": sum(p.status == "running" for p in rows), "coming": sum(p.status == "running" and bool(p.starts_on) and p.starts_on >= local_now(db).date() for p in rows), "volunteers": db.scalar(select(func.count(func.distinct(Vol.user_id)))), "done": len(done), "helped": sum(p.helped for p in done), "hours": db.scalar(select(func.coalesce(func.sum(Vol.hours), 0)))},
            "people": [{"id": u.id, "name": u.full_name} for u in sorted(active_members(db), key=lambda u: u.full_name)] if boss else []}


@router.post("/outreach", status_code=201)
def propose(body: ProjectIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """Each member may propose. A project starts only after another person has agreed."""
    rate_limit(db, f"outreach:{user.id}", 10, 86400)
    p = P(**body.model_dump(), created_by=user.id)
    if p.coordinator_id and p.coordinator_id not in {u.id for u in active_members(db)}:
        raise HTTPException(422, {"field": "coordinator_id", "message": "Choose an active member."})
    p.coordinator_id = p.coordinator_id or user.id
    db.add(p)
    db.flush()
    notify(db, [u for u in users_with(db, "outreach.manage") if u.id != user.id], "A service project waits for a decision", p.title, "/dashboard/outreach")
    audit(db, user, "outreach.proposed", "outreach", p.id, p.title, request=request)
    db.commit()
    return outreach(user, db)


@router.put("/outreach/{pid}")
def edit_project(pid: UUID, body: ProjectIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    p = first(db, P, pid)
    if not (runs(user, p) or (p.created_by == user.id and p.status == "proposed")) or p.status in ("done", "cancelled"):
        raise HTTPException(403, "Your role does not allow this action.")
    if p.status == "running" and body.budget > p.budget and p.created_by == user.id:
        raise HTTPException(403, "Another person must do this.")
    if body.coordinator_id and body.coordinator_id not in {u.id for u in active_members(db)}:
        raise HTTPException(422, {"field": "coordinator_id", "message": "Choose an active member."})
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    p.coordinator_id = p.coordinator_id or p.created_by
    audit(db, user, "outreach.updated", "outreach", pid, p.title, request=request)
    db.commit()
    return outreach(user, db)


@router.post("/outreach/{pid}/decide")
def decide_project(pid: UUID, body: DecideIn, request: Request, user: User = Depends(LEAD), db: Session = Depends(get_db)):
    p = first(db, P, pid)
    if p.created_by == user.id:
        raise HTTPException(403, "You proposed this project, so another leader must decide.")
    if p.status != "proposed":
        raise HTTPException(409, "This was already decided. Refresh the page.")
    p.status, p.note, p.decided_by = "running" if body.accept else "declined", body.note, user.id
    if body.accept:
        notify(db, active_members(db), "A new service project looks for helpers", p.title, "/dashboard/outreach")
    elif p.created_by:
        notify(db, [db.get(User, p.created_by)], "Your proposal was not accepted", body.note, "/dashboard/outreach")
    audit(db, user, f"outreach.{p.status}", "outreach", pid, p.title, request=request)
    db.commit()
    return outreach(user, db)


@router.post("/outreach/{pid}/join")
def join(pid: UUID, body: dict, user: User = Depends(member), db: Session = Depends(get_db)):
    p = first(db, P, pid)
    if p.status != "running":
        raise HTTPException(409, "This project does not look for helpers now.")
    v = db.get(Vol, (pid, user.id))
    if body.get("join") is True and not v:
        db.add(Vol(project_id=pid, user_id=user.id))
    elif body.get("join") is False and v:
        db.delete(v)
    db.commit()
    return outreach(user, db)


class TickIn(In):
    index: int = Field(ge=0, le=60)
    label: str = Field(max_length=200)
    done: bool


@router.post("/outreach/{pid}/tick")
def tick(pid: UUID, body: TickIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """The coordinator and the helpers tick what is ready."""
    p = db.scalar(select(P).where(P.id == pid).with_for_update())
    if not p or p.status != "running" or not (runs(user, p) or db.get(Vol, (pid, user.id))):
        raise HTTPException(403, "Your role does not allow this action.")
    steps = [dict(x) for x in p.steps]
    if body.index >= len(steps) or steps[body.index]["label"] != body.label:
        raise HTTPException(409, "This list was changed. Refresh the page.")
    steps[body.index]["done"] = body.done
    p.steps = steps
    db.commit()
    return outreach(user, db)


@router.get("/outreach/{pid}/pdf")
def project_paper(pid: UUID, lang: str = "en", user: User = Depends(member), db: Session = Depends(get_db)):
    """The report of one project. It never holds a name of a person who was helped."""
    from ...services import pdf
    p = first(db, P, pid)
    if not (runs(user, p) or p.status in ("running", "done") or p.created_by == user.id):
        raise HTTPException(404, "This entry was not found.")
    lang = lang if lang in ("en", "fr", "rw", "sw") else "en"
    say, d, cur = (lambda s, *a: pdf.say(lang, s, *a)), project_out(db, p, user, names_of(db)), get_group(db, "system").currency
    small, story = pdf.style(10), []

    def part(title, body):
        if body:
            story.extend([pdf.head(say(title)), pdf.text(str(body), small)])
    when = " – ".join(pdf.day(lang, x) for x in (p.starts_on, p.ends_on) if x)
    part("Goal", p.goal)
    part("For which community", p.target)
    part("Place", p.place)
    part("Date", when)
    part("Coordinator", d["coordinator"])
    part("What we need", p.resources)
    if p.steps:
        story.append(pdf.head(say("Steps")))
        story += [pdf.text(f"{'✓' if x['done'] else '–'} {x['label']}", small) for x in p.steps]
    part("Helpers", f"{d['volunteers']}. {say('Hours')}: {d['hours']}")
    if "money" in d:
        part("Money", f"{say('Planned')}: {p.budget:,} {cur}. {say('Given')}: {int(float(d['money']['given'])):,} {cur}. {say('Spent')}: {int(float(d['money']['spent'])):,} {cur}")
    if p.status == "done":
        part("People helped", p.helped)
        part("Result", p.outcome)
    return pdf.paper(db, "cims-service-project", p.title, say("Service project"), story, lang)


@router.post("/outreach/{pid}/finish")
def finish(pid: UUID, body: FinishIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """The result: how many people were helped, never their names."""
    p = first(db, P, pid)
    if not runs(user, p) or p.status not in ("running", "done"):
        raise HTTPException(403, "Your role does not allow this action.")
    if body.is_public and "outreach.manage" not in permissions_of(user):
        raise HTTPException(403, "A leader decides what visitors can read.")
    if body.image_id and not body.photo_consent:
        raise HTTPException(422, {"field": "photo_consent", "message": "Use the picture only if the people in it agreed."})
    p.photo_consent = body.photo_consent
    p.status, p.helped, p.outcome, p.image_id, p.is_public = "done", body.helped, body.outcome, body.image_id, body.is_public
    for v in db.scalars(select(Vol).where(Vol.project_id == pid)):
        v.hours = min(max(body.hours.get(v.user_id, v.hours), 0), 1000)
    audit(db, user, "outreach.done", "outreach", pid, p.title, request=request)
    db.commit()
    return outreach(user, db)


@router.post("/outreach/{pid}/cancel")
def cancel_project(pid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    p = first(db, P, pid)
    if not (runs(user, p) or p.created_by == user.id) or p.status not in ("proposed", "running"):
        raise HTTPException(403, "Your role does not allow this action.")
    p.status = "cancelled"
    notify(db, [u for v in db.scalars(select(Vol).where(Vol.project_id == pid, Vol.user_id != user.id)) if (u := db.get(User, v.user_id))], "A service project was cancelled", p.title, "/dashboard/outreach")
    audit(db, user, "outreach.cancelled", "outreach", pid, p.title, request=request)
    db.commit()
    return outreach(user, db)


@router.get("/site/outreach")
def public_projects(db: Session = Depends(get_db)):
    return [{"id": p.id, "title": p.title, "kind": p.kind, "place": p.place, "ends_on": p.ends_on or p.starts_on, "helped": p.helped, "outcome": p.outcome, "image": media_by_id(db, p.image_id)} for p in db.scalars(select(P).where(P.status == "done", P.is_public).order_by(P.starts_on.desc().nulls_last()).limit(60))]


# ---------------------------------------------------------------- cards and posters
D = m.Design


class DesignIn(In):
    title: str = Field(min_length=2, max_length=160)
    data: dict[str, str] = Field(max_length=20)

    @model_validator(mode="after")
    def short(self):
        if any(len(k) > 30 or len(v) > 600 for k, v in self.data.items()):
            raise ValueError("One of the texts is too long")
        return self


def design_out(d, n: dict, user: User) -> dict:
    return {**jsonable(d, hide=("created_by", "decided_by")), "by": n.get(d.created_by, ""), "mine": d.created_by == user.id}


@router.get("/designs")
def designs(user: User = Depends(member), db: Session = Depends(get_db)):
    """My designs, and the approved ones that everybody may use again."""
    n, boss = names_of(db), "media.manage" in permissions_of(user)
    s = select(D).order_by(D.updated_at.desc()).limit(200)
    s = s.where(or_(D.created_by == user.id, D.status == "approved", D.status == "waiting" if boss else D.created_by == user.id))
    return {"items": [design_out(d, n, user) for d in db.scalars(s)], "can_approve": boss}


@router.post("/designs", status_code=201)
def new_design(body: DesignIn, user: User = Depends(member), db: Session = Depends(get_db)):
    rate_limit(db, f"design:{user.id}", 60, 3600)
    d = D(created_by=user.id, **body.model_dump())
    db.add(d)
    db.commit()
    return design_out(d, names_of(db), user)


@router.put("/designs/{did}")
def save_design(did: UUID, body: DesignIn, user: User = Depends(member), db: Session = Depends(get_db)):
    d = first(db, D, did)
    if d.created_by != user.id:
        raise HTTPException(403, "Only the person who made it can change it.")
    d.title, d.data, d.status, d.decided_by = body.title, body.data, "draft", None  # a changed design needs a new look
    db.commit()
    return design_out(d, names_of(db), user)


@router.post("/designs/{did}/send")
def send_design(did: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    d = first(db, D, did)
    if d.created_by != user.id or d.status not in ("draft", "returned"):
        raise HTTPException(409, "This was already decided. Refresh the page.")
    d.status = "waiting"
    notify(db, [u for u in users_with(db, "media.manage") if u.id != user.id], "A design waits for your approval", d.title, "/dashboard/designs")
    db.commit()
    return design_out(d, names_of(db), user)


@router.post("/designs/{did}/decide")
def decide_design(did: UUID, body: DecideIn, request: Request, user: User = Depends(require("media.manage")), db: Session = Depends(get_db)):
    d = first(db, D, did)
    if d.created_by == user.id:
        raise HTTPException(403, "Another person must do this.")
    if d.status != "waiting":
        raise HTTPException(409, "This was already decided. Refresh the page.")
    d.status, d.note, d.decided_by = "approved" if body.accept else "returned", body.note, user.id
    if d.created_by:
        notify(db, [db.get(User, d.created_by)], "Your design was approved" if body.accept else "Your design was returned", body.note or d.title, "/dashboard/designs")
    audit(db, user, f"design.{d.status}", "media", did, d.title, request=request)
    db.commit()
    return design_out(d, names_of(db), user)


@router.delete("/designs/{did}")
def drop_design(did: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    d = first(db, D, did)
    if d.created_by != user.id and "media.manage" not in permissions_of(user):
        raise HTTPException(403, "Only the person who made it can change it.")
    db.delete(d)
    db.commit()
    return {"ok": True}


