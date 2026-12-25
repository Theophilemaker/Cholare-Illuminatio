"""Accountability: the scorecard of the choir, participation without ranking, and finance reports that members can read.
Every number says where it comes from. No page here lists people by their numbers."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, is_leader, member, now, permissions_of, require
from ...models import User
from ...services.notify import active_members, notify, users_with
from ...services.site import get_group, local_now

router = APIRouter(tags=["Accountability"])
E, A = m.Event, m.AttendanceRecord
CAME = ["present", "late"]


def share(a, b) -> int | None:
    return round(100 * a / b) if b else None


# ---------------------------------------------------------------- scorecard
def indicators(db: Session, start: datetime, end: datetime) -> dict[str, float | None]:
    """The numbers of one period."""
    n = lambda q: db.scalar(q) or 0  # noqa: E731
    cnt = lambda M, *w: n(select(func.count()).select_from(M).where(*w))  # noqa: E731
    inside = (E.starts_at >= start, E.starts_at < end)

    def came(*w):
        x = db.execute(select(func.count().filter(A.status.in_(CAME)), func.count()).join(E, E.id == A.event_id).where(A.status.in_(m.COUNTED), *inside, *w)).one()
        return share(*x)
    people, F, T, O = len(active_members(db)), m.FinanceEntry, m.Task, m.OutreachProject
    past = (*inside, E.starts_at < now(), E.status == "published")
    held, rv = cnt(E, *past), m.RehearsalReview
    written = n(select(func.count()).select_from(rv).join(E, E.id == rv.event_id).where(*past, or_(rv.went_well != "", rv.to_improve != "", rv.next_steps != "")))
    P = m.ProgrammeItem
    songs = db.execute(select(func.count().filter(P.status.in_(["rehearsal", "approved"])), func.count()).join(E, E.id == P.event_id).where(*inside)).one()
    due = (T.due_on >= start.date(), T.due_on < min(end, now()).date(), T.status != "cancelled")
    paid = (F.kind == "expense", F.status == "approved", F.occurred_on >= start.date(), F.occurred_on < end.date())
    made = (F.created_at >= start, F.created_at < end, F.status.in_(["approved", "rejected", "voided"]))
    M = m.Meeting
    met = (M.starts_at >= start, M.starts_at < min(end, now()), M.status != "cancelled")
    done = (O.status == "done", func.coalesce(O.ends_on, O.starts_on, func.date(O.updated_at)) >= start.date(), func.coalesce(O.ends_on, O.starts_on, func.date(O.updated_at)) < end.date())
    return {"rehearsals": came(E.kind == "rehearsal"), "songs": share(*songs), "courses": cnt(m.CourseStudent, m.CourseStudent.finished_at >= start, m.CourseStudent.finished_at < end),
            "attendance": came(), "active": share(n(select(func.count(func.distinct(A.user_id))).join(E, E.id == A.event_id).where(A.status.in_(CAME), *inside)), people), "joined": cnt(User, User.membership_status == "approved", User.joined_on >= start.date(), User.joined_on < end.date()),
            "activities": held, "reviews": share(written, held), "tasks": share(cnt(T, *due, T.status == "completed"), cnt(T, *due)), "minutes": share(cnt(M, *met, M.minutes_status == "approved"), cnt(M, *met)),
            "projects": cnt(O, *done), "helped": n(select(func.sum(O.helped)).where(*done)), "hours": n(select(func.sum(m.OutreachVolunteer.hours)).join(O, O.id == m.OutreachVolunteer.project_id).where(*done)),
            "alumni": cnt(m.AlumniProfile, m.AlumniProfile.status == "approved", m.AlumniProfile.created_at >= start, m.AlumniProfile.created_at < end), "mentors": cnt(m.Mentorship, m.Mentorship.started_on >= start.date(), m.Mentorship.started_on < end.date()),
            "receipts": share(cnt(F, *paid, or_(F.receipt_id.is_not(None), F.receipt_file_id.is_not(None))), cnt(F, *paid)), "decided": share(cnt(F, *made, F.decided_at <= F.created_at + timedelta(days=14)), cnt(F, *made)),
            "documents": cnt(m.DocumentVersion, m.DocumentVersion.status == "approved", m.DocumentVersion.created_at >= start, m.DocumentVersion.created_at < end), "practice": n(select(func.sum(m.PracticeSession.minutes)).where(m.PracticeSession.practised_on >= start.date(), m.PracticeSession.practised_on < end.date()))}


# group, [(code, name, unit, where it comes from, page)]
CARD = [("Music", [("rehearsals", "Participation in rehearsals", "%", "Present or late, divided by all recorded answers for rehearsals.", "attendance"), ("songs", "Songs that are ready", "%", "Songs of the performance planner with “Rehearsal” or “Approved”.", "programmes"), ("courses", "Finished courses", "", "Courses of the academies that a teacher confirmed.", "courses/vocal"), ("practice", "Minutes of practice", "", "Written down by the members themselves.", "music")]),
        ("Members", [("attendance", "Participation in all activities", "%", "Present or late, divided by all recorded answers.", "attendance"), ("active", "Members who came at least once", "%", "People with one or more “present”, divided by all active members.", "engagement"), ("joined", "New members", "", "Members whose first day is in this time.", "centre/wellness")]),
        ("Organisation", [("activities", "Activities that took place", "", "Published activities in the calendar.", "events"), ("reviews", "Activities with a review", "%", "Activities where a leader wrote what went well or what to improve.", "admin/evaluations"), ("tasks", "Tasks done", "%", "Completed tasks, divided by the tasks that were due.", "tasks"), ("minutes", "Meetings with approved minutes", "%", "Meetings whose minutes a leader approved.", "meetings"), ("documents", "Approved documents", "", "New versions in the knowledge centre.", "documents")]),
        ("Community service", [("projects", "Finished projects", "", "Service projects with a written result.", "outreach"), ("helped", "People helped", "", "The number that the coordinators wrote.", "outreach"), ("hours", "Hours of service", "", "Hours of all helpers together.", "outreach")]),
        ("Alumni", [("alumni", "New former members on the list", "", "Registrations that a leader checked.", "centre/legacy"), ("mentors", "Mentorships started", "", "Mentor and member both said yes.", "mentorship")]),
        ("Money", [("receipts", "Expenses with a receipt", "%", "Approved expenses with a file, divided by all approved expenses.", "transparency"), ("decided", "Decided within 14 days", "%", "Money records that a second leader decided in time.", "transparency")])]


def period_of(period: str, back: int, today: date) -> tuple[date, date, date]:
    """Start, end and the start of the same period one year or one step before."""
    if period == "month":
        k = today.year * 12 + today.month - 1 - back
        a, b, c = (date(x // 12, x % 12 + 1, 1) for x in (k, k + 1, k - 1))
    elif period == "quarter":
        k = today.year * 4 + (today.month - 1) // 3 - back
        a, b, c = (date(x // 4, x % 4 * 3 + 1, 1) for x in (k, k + 1, k - 1))
    else:
        a, b, c = date(today.year - back, 1, 1), date(today.year - back + 1, 1, 1), date(today.year - back - 1, 1, 1)
    return a, b, c


def scorecard(db: Session, period: str, back: int) -> dict:
    tz, today = local_now(db).tzinfo, local_now(db).date()
    a, b, c = period_of(period, back, today)
    at = lambda d: datetime.combine(d, time(), tz)  # noqa: E731
    this, before = indicators(db, at(a), at(b)), indicators(db, at(c), at(a))
    from .centres import kind_of, progress
    R = m.Record
    goals = list(db.scalars(select(R).where(R.centre == "strategy", R.kind == "goal", R.status.in_(["approved", "running", "done"]))))
    k = kind_of("strategy", "goal")
    p = [100 if r.status == "done" else progress(k, r) or 0 for r in goals]
    return {"period": period, "back": back, "start": a, "end": b - timedelta(days=1), "running": b > today,
            "strategy": {"goals": len(goals), "done": sum(r.status == "done" for r in goals), "late": sum(bool(r.ends_at and r.ends_at < now() and r.status != "done") for r in goals), "progress": round(sum(p) / len(p)) if p else None},
            "groups": [{"name": g, "items": [{"code": i, "name": x, "unit": u, "how": w, "page": to, "value": this[i], "before": before[i]} for i, x, u, w, to in rows]} for g, rows in CARD]}


def leaders_only(user: User = Depends(member)) -> User:
    if not (is_leader(user) or "reports.view" in permissions_of(user)):
        raise HTTPException(403, "Your role does not allow this page.")
    return user


Period = Literal["month", "quarter", "year"]
Back = Annotated[int, Field(ge=0, le=40)]


@router.get("/scorecard")
def read_scorecard(period: Period = "quarter", back: Back = 0, _: User = Depends(leaders_only), db: Session = Depends(get_db)):
    return scorecard(db, period, back)


@router.get("/scorecard/pdf")
def print_scorecard(period: Period = "quarter", back: Back = 0, lang: str = "en", _: User = Depends(leaders_only), db: Session = Depends(get_db)):
    from reportlab.lib.units import mm

    from ...services import pdf
    lang = lang if lang in ("en", "fr", "rw", "sw") else "en"
    d, say, small = scorecard(db, period, back), (lambda s: pdf.say(lang, s)), pdf.style(9)
    show = lambda v, u: "–" if v is None else f"{v:,}{' %' if u else ''}"  # noqa: E731
    story = []
    for g in d["groups"]:
        story += [pdf.head(say(g["name"])), pdf.grid([[pdf.text(say(x), pdf.style(8.5, True)) for x in ("Indicator", "Now", "Before", "Where it comes from")], *[[pdf.text(say(i["name"]), small), pdf.text(show(i["value"], i["unit"]), pdf.style(9, True)), pdf.text(show(i["before"], i["unit"]), small), pdf.text(say(i["how"]), pdf.style(8))] for i in g["items"]]], [w * mm for w in (58, 20, 20, 82)])]
    s = d["strategy"]
    story += [pdf.head(say("Goals of the plan")), pdf.text(f"{say('Progress')}: {show(s['progress'], '%')}. {say('Goals')}: {s['goals']}. {say('Completed')}: {s['done']}. {say('Late')}: {s['late']}.", pdf.style(10))]
    return pdf.paper(db, "cims-scorecard", say("Scorecard of the choir"), f"{pdf.day(lang, d['start'])} – {pdf.day(lang, d['end'])}", story, lang, foot=say("The numbers describe the choir. They never judge a person."))


# ---------------------------------------------------------------- participation
KINDS = {"Rehearsals": ("rehearsal",), "Mass and concerts": ("mass", "concert", "competition"), "Training": ("workshop",), "Service and social life": ("outreach", "celebration", "reunion", "retreat", "prayer", "event")}
FEW = 5  # a group with fewer answers is not shown, so nobody can be guessed


@router.get("/engagement")
def engagement(user: User = Depends(member), db: Session = Depends(get_db)):
    t, today = now(), local_now(db).date()
    since = t - timedelta(days=365)
    kind = case(*[(E.kind.in_(k), n) for n, k in KINDS.items()], else_="Service and social life")
    V, O, L, C = m.OutreachVolunteer, m.OutreachProject, m.CourseStudent, m.CommitteeMember
    rows = db.execute(select(kind, func.count().filter(A.status.in_(CAME)), func.count()).join(E, E.id == A.event_id).where(A.user_id == user.id, A.status.in_(m.COUNTED), E.starts_at > since, E.starts_at <= t).group_by(kind)).all()
    n = lambda q: db.scalar(q) or 0  # noqa: E731
    d = {"mine": {"kinds": [{"name": a, "came": b, "all": c} for a, b, c in rows], "hours": n(select(func.sum(V.hours)).join(O, O.id == V.project_id).where(V.user_id == user.id, O.status == "done")), "courses": n(select(func.count()).select_from(L).where(L.user_id == user.id, L.finished_at.is_not(None))),
                  "committees": n(select(func.count()).select_from(C).join(m.Committee, m.Committee.id == C.committee_id).where(C.user_id == user.id, m.Committee.is_active)), "waiting": n(select(func.count()).select_from(m.AttendanceRequest).where(m.AttendanceRequest.user_id == user.id, m.AttendanceRequest.status == "waiting"))}}
    if not {"reports.view", "members.follow"} & permissions_of(user):
        return d
    month = func.to_char(func.date_trunc("month", E.starts_at), "YYYY-MM")
    trend: dict = {}
    for mo, k, came, all_ in db.execute(select(month, kind, func.count().filter(A.status.in_(CAME)), func.count()).join(E, E.id == A.event_id).where(A.status.in_(m.COUNTED), E.starts_at > since, E.starts_at <= t).group_by(month, kind)):
        trend.setdefault(k, {})[mo] = share(came, all_) if all_ >= FEW else None
    first = today.replace(day=1)
    months = []
    for i in range(11, -1, -1):
        k = first.year * 12 + first.month - 1 - i
        months.append(f"{k // 12}-{k % 12 + 1:02d}")
    recent = (A.status.in_(m.COUNTED), E.starts_at > t - timedelta(days=90), E.starts_at <= t)

    def groups(G, col):
        q = select(G.name, func.count().filter(A.status.in_(CAME)), func.count(), func.count(func.distinct(A.user_id))).select_from(A).join(E, E.id == A.event_id).join(User, User.id == A.user_id).join(G, G.id == col).where(*recent).group_by(G.id, G.name, G.position).order_by(G.position, G.name)
        return [{"name": a, "present": share(b, c) if p >= 3 and c >= FEW else None, "people": p} for a, b, c, p in db.execute(q)]
    from .belonging import newcomers
    new = newcomers(db)
    d["choir"] = {"months": months, "trend": [{"name": k, "values": [trend.get(k, {}).get(x) for x in months]} for k in KINDS], "voices": groups(m.VocalSection, User.section_id), "families": groups(m.ChoirFamily, User.family_id),
                  "new": len(new), "companion": sum(bool(w and w.companion_id) for _, w in new), "volunteers": n(select(func.count(func.distinct(V.user_id)))), "learners": n(select(func.count(func.distinct(L.user_id)))), "people": len(active_members(db)),
                  "corrections": n(select(func.count()).select_from(m.AttendanceRequest).where(m.AttendanceRequest.status == "waiting")), "excused": n(select(func.count()).select_from(A).join(E, E.id == A.event_id).where(A.status == "excused", E.starts_at > t - timedelta(days=90), E.starts_at <= t))}
    return d


# ---------------------------------------------------------------- finance reports
F, R = m.FinanceEntry, m.FinanceReport
Part = Annotated[str, Field(pattern=r"^(year|q[1-4]|m(0[1-9]|1[0-2]))$")]


def span(year: int, part: str) -> tuple[date, date]:
    if part == "year":
        return date(year, 1, 1), date(year, 12, 31)
    a, months = (int(part[1]) * 3 - 2, 3) if part[0] == "q" else (int(part[1:]), 1)
    b = a + months
    return date(year, a, 1), (date(year + b // 13, (b - 1) % 12 + 1, 1) - timedelta(days=1))


def figures(db: Session, year: int, part: str) -> dict:
    """Sums of approved records by category. No name of a person or a company."""
    a, b = span(year, part)
    ok = F.status == "approved"
    signed = case((F.kind == "income", F.amount), else_=-F.amount)
    names = dict(db.execute(select(m.FinanceCategory.id, m.FinanceCategory.name)).all())
    by = db.execute(select(F.kind, F.category_id, func.sum(F.amount)).where(ok, F.occurred_on >= a, F.occurred_on <= b).group_by(F.kind, F.category_id)).all()
    plan = dict(db.execute(select(m.Budget.category_id, m.Budget.amount).where(m.Budget.year == year)).all()) if part == "year" else {}
    s = lambda v: str(Decimal(v or 0).quantize(Decimal("0.01")))  # noqa: E731
    before = db.scalar(select(func.sum(signed)).where(ok, F.occurred_on < a))
    inc, exp = (sum((x for k, _, x in by if k == kind), Decimal(0)) for kind in ("income", "expense"))
    paid = (F.kind == "expense", ok, F.occurred_on >= a, F.occurred_on <= b)
    all_ = db.scalar(select(func.count()).select_from(F).where(*paid))
    return {"currency": get_group(db, "system").currency, "opening": s(before), "income": s(inc), "expense": s(exp), "closing": s((before or 0) + inc - exp), "receipts": share(db.scalar(select(func.count()).select_from(F).where(*paid, or_(F.receipt_id.is_not(None), F.receipt_file_id.is_not(None)))), all_),
            "rows": [{"kind": k, "name": names.get(c, ""), "amount": s(x), "budget": s(plan[c]) if c in plan else None} for k, c, x in sorted(by, key=lambda x: (x[0] != "income", -x[2]))]}


def report_out(db: Session, r: R, user: User) -> dict:
    can, who = permissions_of(user), dict(db.execute(select(User.id, User.full_name).where(User.id.in_([i for i in (r.created_by, r.approved_by) if i]))).all())
    a, b = span(r.year, r.part)
    d = {"id": r.id, "year": r.year, "part": r.part, "start": a, "end": b, "words": r.words, "figures": r.figures, "status": r.status, "audience": r.audience, "approved_at": r.approved_at, "approved_by": who.get(r.approved_by, "")}
    if "finance.view" in can:
        d |= {"note": r.note, "by": who.get(r.created_by, ""), "can_write": "finance.manage" in can and r.status in ("draft", "returned"), "can_take_back": r.status == "review" and "finance.manage" in can, "can_decide": r.status == "review" and "finance.approve" in can and r.created_by != user.id}
    return d


@router.get("/transparency")
def transparency(user: User = Depends(member), db: Session = Depends(get_db)):
    """Members read the approved reports. People of the finance team also see what is still open."""
    can = permissions_of(user)
    rows = db.scalars(select(R).order_by(R.year.desc(), R.part.desc()).limit(200))
    d = {"reports": [report_out(db, r, user) for r in rows if "finance.view" in can or r.status == "approved" and (r.audience == "members" or is_leader(user))], "can_write": "finance.manage" in can, "view": "finance.view" in can}
    if "finance.view" in can:
        from .finance import summary
        year = local_now(db).year
        names = dict(db.execute(select(User.id, User.full_name)).all())
        line = lambda e: {"id": e.id, "number": e.number, "kind": e.kind, "amount": str(e.amount), "description": e.description, "on": e.occurred_on, "status": e.status, "by": names.get(e.created_by, ""), "decided_by": names.get(e.decided_by, "")}  # noqa: E731
        d |= {"year": year, "summary": summary(year, user, db), "recent": [line(e) for e in db.scalars(select(F).order_by(F.created_at.desc()).limit(6))], "missing": [line(e) for e in db.scalars(select(F).where(F.kind == "expense", F.status == "approved", F.receipt_id.is_(None), F.receipt_file_id.is_(None)).order_by(F.occurred_on.desc()).limit(20))],
              "decisions": [line(e) for e in db.scalars(select(F).where(F.decided_at.is_not(None)).order_by(F.decided_at.desc()).limit(8))]}
    return d


class ReportIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    year: int = Field(ge=2000, le=2100)
    part: Part
    words: str = Field(default="", max_length=6000)
    audience: Literal["leaders", "members"] = "members"


@router.put("/transparency/reports")
def write_report(body: ReportIn, request: Request, user: User = Depends(require("finance.manage")), db: Session = Depends(get_db)):
    if span(body.year, body.part)[0] > local_now(db).date():
        raise HTTPException(422, {"field": "part", "message": "This time has not begun yet."})
    r = db.scalar(select(R).where(R.year == body.year, R.part == body.part).with_for_update())
    if r and r.status not in ("draft", "returned"):
        raise HTTPException(409, "This report is already sent or approved.")
    r = r or R(year=body.year, part=body.part)
    r.words, r.audience, r.figures, r.created_by, r.status = body.words, body.audience, figures(db, body.year, body.part), user.id, "draft"
    db.add(r)
    db.flush()
    audit(db, user, "finance.report", "finance_report", r.id, f"{r.year} {r.part}", request=request)
    db.commit()
    return transparency(user, db)


class StepIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    action: Literal["submit", "take_back", "approve", "return", "delete"]
    note: str = Field(default="", max_length=500)


@router.post("/transparency/reports/{rid}")
def report_step(rid: UUID, body: StepIn, request: Request, user: User = Depends(require("finance.view")), db: Session = Depends(get_db)):
    r, can = db.scalar(select(R).where(R.id == rid).with_for_update()), permissions_of(user)
    if not r:
        raise HTTPException(404, "Record not found.")
    write = body.action in ("submit", "take_back", "delete")
    if ("finance.manage" if write else "finance.approve") not in can:
        raise HTTPException(403, "Your role does not allow this action.")
    if r.status not in {"submit": ("draft", "returned"), "delete": ("draft", "returned"), "take_back": ("review",), "approve": ("review",), "return": ("review",)}[body.action]:
        raise HTTPException(409, "This was already decided. Refresh the page.")
    if not write and r.created_by == user.id:
        raise HTTPException(403, "Another leader must approve the report that you wrote.")
    if body.action == "return" and not body.note:
        raise HTTPException(422, {"field": "note", "message": "Write a short reason."})
    title = f"{r.part.upper() if r.part != 'year' else ''} {r.year}".strip()
    if body.action == "delete":
        db.delete(r)
    elif body.action == "submit":
        r.figures, r.status, r.note = figures(db, r.year, r.part), "review", ""  # the numbers are frozen now
        notify(db, [u for u in users_with(db, "finance.approve") if u.id != user.id], f"Finance report to approve: {title}", "", "/dashboard/transparency")
    elif body.action == "approve":
        r.status, r.approved_by, r.approved_at = "approved", user.id, now()
        notify(db, [u for u in active_members(db) if u.id != user.id and (r.audience == "members" or is_leader(u))], f"New finance report: {title}", "", "/dashboard/transparency")
    else:
        r.status, r.note = "draft" if body.action == "take_back" else "returned", body.note
        if body.action == "return" and r.created_by:
            notify(db, [db.get(User, r.created_by)], f"Finance report returned: {title}", body.note, "/dashboard/transparency")
    audit(db, user, f"finance.report_{body.action}", "finance_report", rid, title, request=request)
    db.commit()
    return transparency(user, db)


@router.get("/transparency/reports/{rid}/pdf")
def report_paper(rid: UUID, lang: str = "en", user: User = Depends(member), db: Session = Depends(get_db)):
    from reportlab.lib.units import mm

    from ...services import pdf
    r = db.get(R, rid)
    if not r or not ("finance.view" in permissions_of(user) or r.status == "approved" and (r.audience == "members" or is_leader(user))):
        raise HTTPException(404, "Record not found.")
    lang = lang if lang in ("en", "fr", "rw", "sw") else "en"
    say, d, small, f = (lambda s: pdf.say(lang, s)), report_out(db, r, user), pdf.style(10), r.figures
    cash = lambda v: f"{Decimal(v):,.0f} {f['currency']}"  # noqa: E731
    story = [] if r.status == "approved" else [pdf.text(say("Draft. Not approved."), pdf.style(11, True))]
    story.append(pdf.grid([[pdf.text(say(a), small), pdf.text(cash(f[k]), pdf.style(10, True))] for a, k in (("Balance at the start", "opening"), ("Income", "income"), ("Expenses", "expense"), ("Balance at the end", "closing"))], [90 * mm, 90 * mm], header=False))
    for kind, title in (("income", "Income"), ("expense", "Expenses")):
        rows = [x for x in f["rows"] if x["kind"] == kind]
        if rows:
            story += [pdf.head(say(title)), pdf.grid([[pdf.text(say(x), pdf.style(8.5, True)) for x in ("Category", "Amount", "Budget")], *[[pdf.text(x["name"], small), pdf.text(cash(x["amount"]), small), pdf.text(cash(x["budget"]) if x["budget"] else "–", small)] for x in rows]], [w * mm for w in (90, 45, 45)])]
    if r.words:
        story += [pdf.head(say("Explanation")), *(pdf.text(x, small) for x in r.words.split("\n") if x.strip())]
    if d["approved_by"]:
        story.append(pdf.text(f"{say('Approved by')}: {d['approved_by']}, {pdf.day(lang, r.approved_at.date())}", small))
    return pdf.paper(db, f"cims-finance-{r.year}-{r.part}", say("Finance report"), f"{pdf.day(lang, d['start'])} – {pdf.day(lang, d['end'])}", story, lang)
