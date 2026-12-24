"""The report builder: choose a subject, columns, filters and a grouping; look at the result; save it; download it."""
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, permissions_of, rate_limit, require
from ...models import User
from ...services.notify import full_ids
from ...services.site import get_group, local_now
from ...services.table import csv_file

router = APIRouter(prefix="/report-builder", tags=["Reports"])
P = m.SavedReport
MOST = 10000


@dataclass
class Col:
    k: str
    label: str
    kind: str = "text"  # text | choice | date | time | number | money


@dataclass
class Source:
    label: str
    need: str
    day: str  # the column that the dates filter
    cols: list[Col]
    load: Callable


def day(t: datetime | None, tz) -> datetime | None:
    return t.astimezone(tz).replace(tzinfo=None, second=0, microsecond=0) if t else None


def between(col, since: date | None, until: date | None, tz=None):
    """The dates are the local days of the choir."""
    out = []
    if since:
        out.append(col >= (datetime.combine(since, datetime.min.time(), tz) if tz else since))
    if until:
        out.append(col < datetime.combine(until + timedelta(days=1), datetime.min.time(), tz) if tz else col <= until)
    return out


def members(db, f, tz):
    q = select(User).where(User.id.not_in(full_ids()), *between(User.joined_on, f.since, f.until)).order_by(User.full_name)
    for u in db.scalars(q.limit(MOST + 1)):
        yield {"number": u.membership_number, "name": u.full_name, "email": u.email, "phone": u.phone, "voice": u.section.name if u.section else "", "family": u.family.name if u.family else "",
               "membership": u.membership_status, "account": u.account_status, "joined": u.joined_on, "registered": day(u.created_at, tz), "last_seen": day(u.last_login_at, tz)}


def attendance(db, f, tz):
    A, E = m.AttendanceRecord, m.Event
    for a, e, u in db.execute(select(A, E, User).join(E, E.id == A.event_id).join(User, User.id == A.user_id)
                              .where(User.id.not_in(full_ids()), E.status != "private", *between(E.starts_at, f.since, f.until, tz)).order_by(E.starts_at.desc(), User.full_name).limit(MOST + 1)):
        yield {"date": day(e.starts_at, tz), "activity": e.title, "kind": e.kind, "name": u.full_name, "voice": u.section.name if u.section else "", "family": u.family.name if u.family else "", "status": a.status, "note": a.note}


def events(db, f, tz):
    E, A = m.Event, m.AttendanceRecord
    n: dict = {}
    for eid, st, c in db.execute(select(A.event_id, A.status, func.count()).where(A.status.in_(m.COUNTED), A.user_id.not_in(full_ids())).group_by(A.event_id, A.status)):
        n.setdefault(eid, {})[st] = c
    fams = dict(db.execute(select(m.ChoirFamily.id, m.ChoirFamily.name)).all())
    for e in db.scalars(select(E).where(E.status != "private", *between(E.starts_at, f.since, f.until, tz)).order_by(E.starts_at.desc()).limit(MOST + 1)):
        x = n.get(e.id, {})
        total, here = sum(x.values()), x.get("present", 0) + x.get("late", 0)
        yield {"date": day(e.starts_at, tz), "title": e.title, "kind": e.kind, "category": e.category, "venue": e.venue, "status": e.status, "audience": e.audience, "family": fams.get(e.family_id, ""),
               "present": here, "absent": total - here, "percent": round(100 * here / total) if total else None}


def tasks(db, f, tz):
    T = m.Task
    names, teams = dict(db.execute(select(User.id, User.full_name)).all()), dict(db.execute(select(m.Committee.id, m.Committee.name)).all())
    for t in db.scalars(select(T).where(*between(T.due_on, f.since, f.until)).order_by(T.due_on.desc().nulls_last()).limit(MOST + 1)):
        yield {"title": t.title, "people": ", ".join(sorted(names.get(a.user_id, "") for a in t.assignees)), "committee": teams.get(t.committee_id, ""), "category": t.category, "priority": t.priority, "status": t.status, "due": t.due_on, "finished": day(t.completed_at, tz)}


def practice(db, f, tz):
    S, Q, R, U = m.PracticeSession, m.QuizAttempt, m.MusicResource, m.ResourceUse
    mins = dict(db.execute(select(S.user_id, func.sum(S.minutes)).where(*between(S.practised_on, f.since, f.until)).group_by(S.user_id)).all())
    marks = {u: (round(float(a)), c) for u, a, c in db.execute(select(Q.user_id, func.avg(Q.score * 100.0 / Q.total), func.count()).where(*between(Q.created_at, f.since, f.until, tz)).group_by(Q.user_id))}
    done = dict(db.execute(select(U.user_id, func.count()).join(R, R.id == U.resource_id).where(U.done_at.is_not(None), R.is_published, *between(U.done_at, f.since, f.until, tz)).group_by(U.user_id)).all())
    for u in db.scalars(select(User).where(User.membership_status == "approved", User.account_status == "active", User.id.not_in(full_ids())).order_by(User.full_name).limit(MOST + 1)):
        yield {"name": u.full_name, "voice": u.section.name if u.section else "", "family": u.family.name if u.family else "", "lessons": done.get(u.id, 0), "minutes": mins.get(u.id, 0) or 0,
               "quiz": marks.get(u.id, (None, 0))[0], "tries": marks.get(u.id, (None, 0))[1]}


def finance(db, f, tz):
    E = m.FinanceEntry
    cats = dict(db.execute(select(m.FinanceCategory.id, m.FinanceCategory.name)).all())
    for e in db.scalars(select(E).where(*between(E.occurred_on, f.since, f.until)).order_by(E.occurred_on.desc(), E.number.desc()).limit(MOST + 1)):
        yield {"number": e.number, "date": e.occurred_on, "type": e.kind, "category": cats.get(e.category_id, ""), "description": e.description, "party": e.party, "method": e.method, "amount": e.amount, "status": e.status}


def alumni(db, f, tz):
    A = m.AlumniProfile
    for a in db.scalars(select(A).where(*between(A.created_at, f.since, f.until, tz)).order_by(A.full_name).limit(MOST + 1)):
        yield {"name": a.full_name, "email": a.email, "phone": a.phone, "years": a.years_active, "voice": a.voice_family, "work": a.occupation, "place": a.location, "mentor": "yes" if a.offers_mentorship else "no", "status": a.status, "registered": day(a.created_at, tz)}


VOICE, FAMILY = Col("voice", "Voice", "choice"), Col("family", "Family", "choice")
SOURCES = {
    "members": Source("Members", "members.view", "joined", [Col("number", "Number"), Col("name", "Name"), Col("email", "Email"), Col("phone", "Phone"), VOICE, FAMILY, Col("membership", "Membership", "choice"),
                                                              Col("account", "Account", "choice"), Col("joined", "Joined", "date"), Col("registered", "Registered", "time"), Col("last_seen", "Last sign-in", "time")], members),
    "attendance": Source("Attendance", "reports.view", "date", [Col("date", "Date", "time"), Col("activity", "Activity"), Col("kind", "Type", "choice"), Col("name", "Name"), VOICE, FAMILY, Col("status", "Status", "choice"), Col("note", "Note")], attendance),
    "events": Source("Activities", "reports.view", "date", [Col("date", "Date", "time"), Col("title", "Title"), Col("kind", "Type", "choice"), Col("category", "Category", "choice"), Col("venue", "Place"), Col("status", "Status", "choice"),
                                                             Col("audience", "Audience", "choice"), FAMILY, Col("present", "Present", "number"), Col("absent", "Absent", "number"), Col("percent", "Attendance %", "number")], events),
    "tasks": Source("Tasks", "tasks.manage", "due", [Col("title", "Title"), Col("people", "Responsible"), Col("committee", "Committee", "choice"), Col("category", "Category", "choice"), Col("priority", "Priority", "choice"), Col("status", "Status", "choice"), Col("due", "Due", "date"), Col("finished", "Finished", "time")], tasks),
    "practice": Source("Music learning", "music.teach", "", [Col("name", "Name"), VOICE, FAMILY, Col("lessons", "Lessons done", "number"), Col("minutes", "Practice minutes", "number"), Col("quiz", "Quiz average %", "number"), Col("tries", "Quizzes done", "number")], practice),
    "finance": Source("Finance", "finance.view", "date", [Col("number", "Number"), Col("date", "Date", "date"), Col("type", "Type", "choice"), Col("category", "Category", "choice"), Col("description", "Description"), Col("party", "From or to"),
                                                          Col("method", "Method", "choice"), Col("amount", "Amount", "money"), Col("status", "Status", "choice")], finance),
    "alumni": Source("Alumni", "alumni.manage", "registered", [Col("name", "Name"), Col("email", "Email"), Col("phone", "Phone"), Col("years", "Years"), Col("voice", "Voice", "choice"), Col("work", "Occupation"), Col("place", "Place"),
                                                                Col("mentor", "Mentor", "choice"), Col("status", "Status", "choice"), Col("registered", "Registered", "time")], alumni),
}
Key = Annotated[str, Field(max_length=20)]


class Setup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: Literal["members", "attendance", "events", "tasks", "practice", "finance", "alumni"]
    columns: list[Key] = Field(min_length=1, max_length=12)
    since: date | None = None
    until: date | None = None
    where: dict[Key, Annotated[list[Annotated[str, Field(max_length=120)]], Field(max_length=40)]] = Field(default={}, max_length=8)
    text: str = Field(default="", max_length=80)
    group: Key = ""


class SaveIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    is_shared: bool = False
    setup: Setup


def source(user: User, code: str) -> Source:
    s = SOURCES[code]
    if s.need not in permissions_of(user):
        raise HTTPException(403, "Your role does not allow this action.")
    return s


def allowed(user: User) -> dict[str, Source]:
    can = permissions_of(user)
    return {k: s for k, s in SOURCES.items() if s.need in can}


def build(db: Session, user: User, f: Setup) -> dict:
    """head, rows and totals. Groups count the rows and add up the numbers. A percentage is averaged, not added."""
    s = source(user, f.source)
    by = {c.k: c for c in s.cols}
    if f.since and f.until and f.until < f.since:
        raise HTTPException(422, {"field": "until", "message": "The end must be after the start."})
    unknown = [k for k in [*f.columns, *f.where, *([f.group] if f.group else [])] if k not in by]
    if unknown or any(by[k].kind != "choice" for k in f.where) or f.group and by[f.group].kind in ("number", "money"):
        raise HTTPException(422, {"field": "columns", "message": "Choose the columns from the list."})
    word = f.text.strip().lower()
    rows, choices, cut = [], {c.k: set() for c in s.cols if c.kind == "choice"}, False
    for i, r in enumerate(s.load(db, f, local_now(db).tzinfo)):
        if i >= MOST:
            cut = True
            break
        for k, seen in choices.items():
            seen.add(r[k] or "")
        if any(vals and (r[k] or "") not in vals for k, vals in f.where.items()):
            continue
        if word and not any(word in str(r[c.k] or "").lower() for c in s.cols if c.kind in ("text", "choice")):
            continue
        rows.append(r)
    cols = [by[k] for k in dict.fromkeys(f.columns)]
    # Money that waits, was refused or was cancelled does not count, and an expense is not an income.
    money = lambda r: (r["amount"] if r["type"] == "income" else -r["amount"]) if r["status"] == "approved" else Decimal(0)  # noqa: E731
    total = lambda c, rs: sum((money(r) for r in rs), Decimal(0)) if c.kind == "money" else mean(c, rs) if c.label.endswith("%") else sum(r[c.k] or 0 for r in rs)  # noqa: E731
    nums = [c for c in cols if c.kind in ("number", "money")]
    out = {"choices": {k: sorted(v) for k, v in choices.items()}, "count": len(rows), "cut": cut, "totals": {c.k: total(c, rows) for c in nums}}
    if f.group:
        g, groups = by[f.group], {}
        for r in rows:
            v = r[g.k]
            groups.setdefault(v.strftime("%Y-%m") if isinstance(v, date) else v or "", []).append(r)
        order = sorted(groups, reverse=True) if g.kind in ("date", "time") else sorted(groups, key=lambda k: (-len(groups[k]), k))
        return {**out, "head": [{"k": g.k, "label": g.label, "kind": "choice" if g.kind == "choice" else "text"}, {"k": "n", "label": "How many", "kind": "number"}, *({"k": c.k, "label": "Balance" if c.kind == "money" else c.label, "kind": c.kind} for c in nums)],
                "rows": [[k, len(groups[k]), *(total(c, groups[k]) for c in nums)] for k in order]}
    return {**out, "head": [{"k": c.k, "label": c.label, "kind": c.kind} for c in cols], "rows": [[r[c.k] for c in cols] for r in rows]}


def mean(c: Col, rs: list[dict]) -> int | None:
    v = [r[c.k] for r in rs if r[c.k] is not None]
    return round(sum(v) / len(v)) if v else None


def view(p, user: User, names: dict) -> dict:
    return {"id": p.id, "name": p.name, "is_shared": p.is_shared, "mine": p.created_by == user.id, "by": names.get(p.created_by, ""), "setup": p.setup}


@router.get("")
def overview(user: User = Depends(require("reports.view")), db: Session = Depends(get_db)):
    ok = allowed(user)
    names = dict(db.execute(select(User.id, User.full_name).where(User.id.in_(select(P.created_by)))).all())
    return {"sources": [{"code": k, "label": s.label, "by_date": s.day != "" or k == "practice", "columns": [{"k": c.k, "label": c.label, "kind": c.kind} for c in s.cols]} for k, s in ok.items()], "currency": get_group(db, "system").currency,
            "saved": [view(p, user, names) for p in db.scalars(select(P).where(or_(P.is_shared, P.created_by == user.id), P.source.in_(ok)).order_by(P.name))]}


@router.post("/preview")
def preview(body: Setup, user: User = Depends(require("reports.view")), db: Session = Depends(get_db)):
    d = build(db, user, body)
    return {**d, "rows": d["rows"][:200], "shown": min(200, len(d["rows"])), "lines": len(d["rows"])}


@router.post("/file.csv")
def download(body: Setup, request: Request, user: User = Depends(require("reports.view")), db: Session = Depends(get_db)):
    rate_limit(db, f"reports:{user.id}", 60, 3600)
    d = build(db, user, body)
    audit(db, user, "report.exported", "report", body.source, f"{body.source}: {len(d['rows'])} rows", request=request)
    db.commit()
    return csv_file(f"cims-{body.source}", [h["label"] for h in d["head"]], d["rows"])


@router.post("/saved", status_code=201)
def save(body: SaveIn, request: Request, user: User = Depends(require("reports.view")), db: Session = Depends(get_db)):
    source(user, body.setup.source)
    if db.scalar(select(func.count()).select_from(P).where(P.created_by == user.id)) >= 50:
        raise HTTPException(409, "You have 50 saved reports. Delete one first.")
    p = P(name=body.name.strip(), is_shared=body.is_shared, source=body.setup.source, setup=body.setup.model_dump(mode="json"), created_by=user.id)
    db.add(p)
    db.flush()
    audit(db, user, "report.saved", "report", p.id, p.name, request=request)
    db.commit()
    return view(p, user, {user.id: user.full_name})


@router.put("/saved/{pid}")
def change(pid: UUID, body: SaveIn, user: User = Depends(require("reports.view")), db: Session = Depends(get_db)):
    p = own(db, user, pid)
    source(user, body.setup.source)
    p.name, p.is_shared, p.source, p.setup = body.name.strip(), body.is_shared, body.setup.source, body.setup.model_dump(mode="json")
    db.commit()
    return view(p, user, {user.id: user.full_name})


@router.delete("/saved/{pid}", status_code=204)
def remove(pid: UUID, user: User = Depends(require("reports.view")), db: Session = Depends(get_db)):
    db.delete(own(db, user, pid))
    db.commit()


def own(db: Session, user: User, pid: UUID):
    p = db.get(P, pid)
    if not p or p.created_by != user.id:
        raise HTTPException(404, "Report not found.")
    return p
