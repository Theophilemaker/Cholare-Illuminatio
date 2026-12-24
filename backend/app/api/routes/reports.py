"""Printable reports: the year, one activity, one committee. The numbers come from the records; leaders add the words."""
from datetime import UTC, date, datetime, time
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, is_member, permissions_of, require
from ...models import User
from .people import rating_of
from ...services.notify import active_members
from ...services.site import get_group, local_now

router = APIRouter(prefix="/reports", tags=["Printable reports"])
VIEW, Year = require("reports.view"), Annotated[int, Field(ge=2000, le=2100)]
R, E = m.AttendanceRecord, m.Event


def marks(rows) -> dict:
    d = {k: 0 for k in ("present", "late", "excused", "absent")} | {k: n for k, n in rows if k in m.COUNTED}
    total = sum(d.values())
    return {**d, "total": total, "rate": round((d["present"] + d["late"]) * 100 / total) if total else None}


def between(db: Session, year: int) -> tuple[datetime, datetime]:
    tz = local_now(db).tzinfo
    return tuple(datetime.combine(date(y, 1, 1), time(), tz).astimezone(UTC) for y in (year, year + 1))


@router.get("/options")
def options(_: User = Depends(VIEW), db: Session = Depends(get_db)):
    first = db.scalar(select(func.min(E.starts_at)))
    now = local_now(db).year
    return {"years": list(range(now, min(first.year if first else now, now) - 1, -1))[:30], "events": [{"id": e.id, "title": e.title, "starts_at": e.starts_at} for e in db.scalars(select(E).where(E.status != "draft").order_by(E.starts_at.desc()).limit(200))],
            "committees": [{"id": c.id, "name": c.name} for c in db.scalars(select(m.Committee).order_by(m.Committee.name))]}


@router.get("/annual/{year}")
def annual(year: Year, user: User = Depends(VIEW), db: Session = Depends(get_db)):
    a, b = between(db, year)
    d1, d2 = date(year, 1, 1), date(year, 12, 31)
    count = lambda model, *w: db.scalar(select(func.count()).select_from(model).where(*w))
    during = (E.starts_at >= a, E.starts_at < b, E.status.in_(["published", "archived"]))
    left = count(m.MembershipEvent, m.MembershipEvent.note == "Moved to alumni", m.MembershipEvent.created_at >= a, m.MembershipEvent.created_at < b)
    fam, sec = {}, {}
    for name, voice, st, n in db.execute(select(m.ChoirFamily.name, m.VocalSection.name, R.status, func.count()).select_from(R).join(E, E.id == R.event_id).join(User, User.id == R.user_id)
                                  .join(m.ChoirFamily, m.ChoirFamily.id == User.family_id, isouter=True).join(m.VocalSection, m.VocalSection.id == User.section_id, isouter=True).where(*during).group_by(m.ChoirFamily.name, m.VocalSection.name, R.status)):
        fam.setdefault(name or "No family", []).append((st, n))
        sec.setdefault(voice or "No voice", []).append((st, n))
    perms, T, p = permissions_of(user), m.Task, db.get(m.AnnualReport, year)
    names = dict(db.execute(select(User.id, User.full_name)).all())
    out = {"year": year, "now": year == local_now(db).year, "choir": get_group(db, "identity").name, "motto": get_group(db, "identity").motto,
           "words": {k: getattr(p, k) if p else "" for k in ("foreword", "highlights", "challenges", "plans")}, "can_write": "reports.annual" in perms,
           "members": {"now": len(active_members(db)), "joined": sum(1 for u in db.scalars(select(User).where(User.membership_status == "approved", User.joined_on.between(d1, d2))) if is_member(u)), "to_alumni": left},
           "activities": dict(db.execute(select(E.kind, func.count()).where(*during).group_by(E.kind)).all()),
           "attendance": marks(db.execute(select(R.status, func.count()).join(E, E.id == R.event_id).where(*during).group_by(R.status)).all()),
           "sections": [{"name": k, **marks(v)} for k, v in sorted(sec.items())],
           "families": [{"name": k, **marks(v)} for k, v in sorted(fam.items())],
           "leaders": [{"name": x.name, "office": x.role_title} for x in db.scalars(select(m.Leader).where(m.Leader.is_published, func.coalesce(m.Leader.start_date, d1) <= d2, func.coalesce(m.Leader.end_date, d2) >= d1).order_by(m.Leader.position))],
           "work": {"tasks_completed": count(T, T.status == "completed", T.completed_at >= a, T.completed_at < b), "meetings": count(m.Meeting, m.Meeting.status == "held", m.Meeting.starts_at >= a, m.Meeting.starts_at < b), "decisions": count(m.Decision, m.Decision.decided_on.between(d1, d2))},
           "music": {"lessons": count(m.ResourceUse, m.ResourceUse.done_at >= a, m.ResourceUse.done_at < b), "quizzes": count(m.QuizAttempt, m.QuizAttempt.created_at >= a, m.QuizAttempt.created_at < b),
                     "songs_ready": count(m.Song, m.Song.learning_status == "ready")},
           "awards": [{"name": names.get(x.user_id, ""), "title": x.title} for x in db.scalars(select(m.Award).where(m.Award.is_shared, m.Award.awarded_on.between(d1, d2)).order_by(m.Award.awarded_on))],
           "certificates": count(m.Certificate, m.Certificate.revoked_at.is_(None), m.Certificate.issued_on.between(d1, d2)),
           "alumni": {"registered": count(m.AlumniProfile, m.AlumniProfile.status == "approved"), "mentorships": count(m.Mentorship, m.Mentorship.started_on.between(d1, d2)), "support": count(m.Contribution, m.Contribution.given_on.between(d1, d2))},
           "history": [{"title": h.title, "date": h.happened_on, "precision": h.precision} for h in db.scalars(select(m.HistoryEntry).where(m.HistoryEntry.is_published, m.HistoryEntry.happened_on.between(d1, d2)).order_by(m.HistoryEntry.happened_on))]}
    if "finance.view" in perms:
        from .finance import summary
        s = summary(year, user, db)
        out["finance"] = {k: s[k] for k in ("currency", "opening", "income", "expense", "balance")} | {"categories": [c for c in s["categories"] if float(c["actual"]) or float(c["budget"])]}
    return out


class Words(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    foreword: str = Field(default="", max_length=8000)
    highlights: str = Field(default="", max_length=8000)
    challenges: str = Field(default="", max_length=8000)
    plans: str = Field(default="", max_length=8000)


@router.put("/annual/{year}")
def write(year: Year, body: Words, request: Request, user: User = Depends(require("reports.annual", "reports.view")), db: Session = Depends(get_db)):
    p = db.get(m.AnnualReport, year) or m.AnnualReport(year=year)
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    p.updated_by = user.id
    db.add(p)
    audit(db, user, "report.written", "report", year, str(year), request=request)
    db.commit()
    return {"ok": True}


@router.get("/event/{eid}")
def event(eid: UUID, _: User = Depends(VIEW), db: Session = Depends(get_db)):
    e = db.get(E, eid)
    if not e:
        raise HTTPException(404, "This event is not available.")
    names = dict(db.execute(select(User.id, User.full_name)).all())
    rows = list(db.scalars(select(R).where(R.event_id == eid)))
    rv = db.get(m.RehearsalReview, eid)
    return {"title": e.title, "kind": e.kind, "starts_at": e.starts_at, "venue": e.venue, "summary": e.summary, "status": e.status, "attendance": marks([(s, sum(1 for r in rows if r.status == s)) for s in {r.status for r in rows}]),
            "people": [{"name": names.get(r.user_id, ""), "status": r.status} for r in sorted(rows, key=lambda r: names.get(r.user_id, ""))],
            "registrations": db.scalar(select(func.count()).select_from(m.EventRegistration).where(m.EventRegistration.event_id == eid)),
            "rating": rating_of(db, eid), "review": {k: getattr(rv, k) for k in ("went_well", "to_improve", "next_steps")} if rv else None,
            "guestbook": [{"name": g.name, "note": g.message} for g in db.scalars(select(m.GuestbookEntry).where(m.GuestbookEntry.event_id == eid, m.GuestbookEntry.status == "approved"))]}


@router.get("/committee/{cid}/{year}")
def committee(cid: UUID, year: Year, _: User = Depends(VIEW), db: Session = Depends(get_db)):
    c = db.get(m.Committee, cid)
    if not c:
        raise HTTPException(404, "This record no longer exists.")
    a, b = between(db, year)
    names = dict(db.execute(select(User.id, User.full_name)).all())
    T, G, D = m.Task, m.Meeting, m.Decision
    tasks = list(db.scalars(select(T).where(T.committee_id == cid, T.created_at < b, (T.completed_at.is_(None)) | (T.completed_at >= a)).order_by(T.due_on.nulls_last())))
    meetings = list(db.scalars(select(G).where(G.committee_id == cid, G.starts_at >= a, G.starts_at < b).order_by(G.starts_at)))
    return {"name": c.name, "mandate": c.mandate, "chair": names.get(c.chair_id, ""), "members": sorted(names.get(p.user_id, "") for p in c.members), "year": year,
            "tasks": [{"title": t.title, "status": t.status, "due_on": t.due_on, "people": [names.get(x.user_id, "") for x in t.assignees]} for t in tasks if t.status != "cancelled"],
            "meetings": [{"title": g.title, "starts_at": g.starts_at, "status": g.status, "came": sum(1 for p in g.people if p.presence == "present"), "invited": len(g.people)} for g in meetings],
            "decisions": [{"number": d.number, "title": d.title, "status": d.status} for d in db.scalars(select(D).where(D.meeting_id.in_([g.id for g in meetings])).order_by(D.number))]}
