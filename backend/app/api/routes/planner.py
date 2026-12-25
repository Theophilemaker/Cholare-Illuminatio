"""The annual planner. It writes no second calendar: it reads every dated thing that CIMS already knows, and shows what does not fit together.
Each person sees only what the own role allows."""
from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, aliased

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, member, now, permissions_of, rate_limit, require
from ...models import User
from ...services.centres import OPEN
from ...services.feasts import feasts
from ...services.notify import active_members, for_person, notify
from ...services.site import get_group, local_now
from ...services.table import csv_file

router = APIRouter(prefix="/planner", tags=["Annual planner"])
E = m.Event
PLAN = require("events.manage")
Lang = Literal["en", "fr", "rw", "sw"]
TYPE = {"rehearsal": "rehearsal", "concert": "concert", "competition": "concert", "mass": "mass", "prayer": "mass", "retreat": "mass", "workshop": "training", "meeting": "meeting", "outreach": "service", "reunion": "alumni", "celebration": "family"}
TYPES = {"rehearsal": "Rehearsals", "concert": "Concerts", "mass": "Mass and prayer", "meeting": "Meetings", "family": "Family and social life", "training": "Training", "service": "Community service", "alumni": "Alumni", "journey": "Journeys", "other": "Other activities", "booking": "Bookings of a venue",
         "deadline": "Deadlines", "birthday": "Birthdays", "church": "Church days", "holiday": "Public holidays"}
JOY = ("concert", "family", "alumni")  # not on a day of silence
TWO_HOURS = timedelta(hours=2)


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def type_of(e: m.Event) -> str:
    return "family" if e.category and e.kind in ("event", "celebration") else TYPE.get(e.kind, "other")


def gather(db: Session, user: User, a: date, b: date, deadlines: bool = True) -> list[dict]:
    """Every dated thing between two days that this person may see."""
    tz, can = local_now(db).tzinfo, permissions_of(user)
    lo, hi = datetime.combine(a, time.min, tz), datetime.combine(b + timedelta(days=1), time.min, tz)
    names = lambda M, col: dict(db.execute(select(M.id, col)).all())  # noqa: E731
    people, voices, families, groups = names(User, User.full_name), names(m.VocalSection, m.VocalSection.name), names(m.ChoirFamily, m.ChoirFamily.name), names(m.Committee, m.Committee.name)
    mine = set(db.scalars(select(m.CommitteeMember.committee_id).where(m.CommitteeMember.user_id == user.id))) | set(db.scalars(select(m.Committee.id).where(m.Committee.chair_id == user.id)))
    boss, out = "events.manage" in can, []

    def put(kind, i, title, start, end=None, place="", url="", **k):
        s, f = start.astimezone(tz), (end or start).astimezone(tz)
        out.append({"id": f"{kind}-{i}", "ref": str(i), "type": kind, "title": title, "on": s.date(), "until": max(s.date(), f.date()), "time": f"{s:%H:%M}", "end": f"{f:%H:%M}" if end else "", "start_at": start, "end_at": end, "place": place, "url": url, "status": "", "section": "", "family": "", "committee": "", "person": "", **k})

    def whole(kind, i, title, on, url="", **k):
        out.append({"id": f"{kind}-{i}", "ref": str(i), "type": kind, "title": title, "on": on, "until": on, "time": "", "end": "", "start_at": None, "end_at": None, "place": "", "url": url, "status": "", "section": "", "family": "", "committee": "", "person": "", **k})
    q = select(E).where(E.starts_at < hi, func.coalesce(E.ends_at, E.starts_at) >= lo, E.status.in_(["published", "cancelled", *(["draft"] if boss else [])]))
    for e in db.scalars((q if boss else q.where(for_person(E, user))).order_by(E.starts_at).limit(2000)):
        put(type_of(e), e.id, e.title, e.starts_at, e.ends_at, e.venue, "/dashboard/events", status="" if e.status == "published" else e.status, section=voices.get(e.section_id, ""), family=families.get(e.family_id, ""), committee=groups.get(e.committee_id, ""), person=people.get(e.coordinator_id, ""), event=True)
    M = m.Meeting
    q = select(M).where(M.starts_at >= lo, M.starts_at < hi, M.status != "cancelled")
    if "meetings.manage" not in can:
        q = q.where(or_(M.id.in_(select(m.MeetingPerson.meeting_id).where(m.MeetingPerson.user_id == user.id)), M.committee_id.in_(mine)))
    for x in db.scalars(q):
        put("meeting", x.id, x.title, x.starts_at, None, x.venue, "/dashboard/meetings", committee=groups.get(x.committee_id, ""), person=people.get(x.created_by, ""))
    T = m.Travel
    q = select(T).where(T.leaves_at < hi, func.coalesce(T.returns_at, T.leaves_at) >= lo, T.status.in_(["open", "done", *(["draft"] if "travel.manage" in can else [])]))
    if "travel.manage" not in can:
        q = q.where(T.id.in_(select(m.TravelPerson.travel_id).where(m.TravelPerson.user_id == user.id)))
    for x in db.scalars(q):
        put("journey", x.id, x.title, x.leaves_at, x.returns_at, x.destination, "/dashboard/travel", person=people.get(x.coordinator_id, ""), status="draft" if x.status == "draft" else "")
    C, L = m.Course, m.CourseLesson
    for c, x in db.execute(select(C, L).join(L, L.course_id == C.id).where(C.status == "open", L.at >= lo, L.at < hi)).all():
        if c.academy == "vocal" or "training.manage" in can or db.scalar(select(m.CourseStudent.id).where(m.CourseStudent.course_id == c.id, m.CourseStudent.user_id == user.id)):
            put("training", x.id, f"{c.title}: {x.title}", x.at, None, x.place, f"/dashboard/courses/{c.academy}")
    O = m.OutreachProject
    for x in db.scalars(select(O).where(O.status == "running", O.starts_on.between(a, b))):
        whole("service", x.id, x.title, x.starts_on, "/dashboard/outreach", person=people.get(x.coordinator_id, ""), place=x.place)
    R, V = m.Record, aliased(m.Record)
    for x, venue in db.execute(select(R, V.title).join(V, V.id == R.parent_id).where(R.centre == "venues", R.kind == "booking", R.status.in_(["approved", "running"]), R.starts_at >= lo, R.starts_at < hi, R.event_id.is_(None))).all():
        put("booking", x.id, x.title, x.starts_at, x.ends_at, venue, f"/dashboard/centre/venues?open={x.id}", person=people.get(x.created_by, ""))
    for x in db.scalars(select(R).where(R.centre == "exchange", R.status.in_(OPEN), R.starts_at < hi, func.coalesce(R.ends_at, R.starts_at) >= lo)):
        s, f = x.starts_at.astimezone(tz).date(), (x.ends_at or x.starts_at).astimezone(tz).date()
        whole("journey" if x.data.get("type") in ("Choir visit", "International event") else "other", x.id, x.title, s, f"/dashboard/centre/exchange?open={x.id}", until=f, place=x.data.get("place", ""))
    if deadlines:
        K = m.Task
        q = select(K).where(K.status.in_(["pending", "in_progress", "under_review"]), K.due_on.between(a, b))
        if "tasks.manage" not in can:
            q = q.where(or_(K.id.in_(select(m.TaskAssignee.task_id).where(m.TaskAssignee.user_id == user.id)), K.committee_id.in_(mine)))
        for x in db.scalars(q.limit(500)):
            whole("deadline", x.id, x.title, x.due_on, "/dashboard/tasks", committee=groups.get(x.committee_id, ""), person=", ".join(people.get(p.user_id, "") for p in x.assignees[:3]))
        for e in db.scalars(select(E).where(E.status == "published", E.reply_until >= lo, E.reply_until < hi, for_person(E, user))):
            put("deadline", f"{e.id}-answer", e.title, e.reply_until, None, "", "/dashboard/events", note="Last day to answer")
        # goals, songs, editions and offers with an end, each for the people who may read them
        for centre, kinds, need in (("strategy", ["goal"], ""), ("excellence", ["aim", "song"], ""), ("production", ["piece"], ""), ("magazine", ["edition"], ""), ("governance", ["policy"], ""), ("risk", ["risk"], "reports.annual"), ("sponsors", ["agreement", "offer"], "sponsors.manage")):
            if need and need not in can:
                continue
            for x in db.scalars(select(R).where(R.centre == centre, R.kind.in_(kinds), R.status.in_(["approved", "running"]), R.ends_at >= lo, R.ends_at < hi).limit(200)):
                whole("deadline", x.id, x.title, x.ends_at.astimezone(tz).date(), f"/dashboard/centre/{centre}?open={x.id}")
    from .birthdays import birthdays_for, celebrated_on
    policy = get_group(db, "system").leap_day_policy
    for x in birthdays_for(db, user, 400):
        for y in range(a.year, b.year + 1):
            d = celebrated_on(x["date"], y, policy)
            if a <= d <= b:
                whole("birthday", f"{x['id']}-{y}", x["name"], d, "/dashboard/birthdays")
    for y in range(a.year, b.year + 1):
        for d, name, kind in feasts(y):
            if a <= d <= b:
                whole("holiday" if kind == "holiday" else "church", f"{d}-{name}", name, d, quiet=kind == "quiet", fixed=True)
    return sorted(out, key=lambda x: (x["on"], x["time"] or "00", x["title"]))


# ---------------------------------------------------------------- what does not fit together
def apart(x: dict, y: dict) -> bool:
    """Two different voices, or two different families, can meet at the same time."""
    return bool(x["section"] and y["section"] and x["section"] != y["section"] or x["family"] and y["family"] and x["family"] != y["family"])


def clashes(items: list[dict]) -> list[dict]:
    live = [x for x in items if x["start_at"] and x["status"] != "cancelled" and x["type"] not in ("deadline",)]
    live.sort(key=lambda x: x["start_at"])
    end = lambda x: x["end_at"] or x["start_at"] + TWO_HOURS  # noqa: E731
    same = lambda s, t: bool(s and t and s.strip().lower() == t.strip().lower())  # noqa: E731
    out = []
    small = lambda x: {k: x[k] for k in ("id", "title", "time", "type", "url")}  # noqa: E731
    for i, x in enumerate(live):
        for y in live[i + 1:]:
            if y["start_at"] >= end(x):
                if x["type"] != "journey" and y["start_at"] > x["start_at"] + timedelta(days=2):
                    break
                continue
            why = "place" if same(x["place"], y["place"]) else "person" if same(x["person"], y["person"]) else ""
            if "booking" in (x["type"], y["type"]) and why != "place":
                continue
            if not apart(x, y) and "booking" not in (x["type"], y["type"]):
                why = why if why == "place" else "time"
            if why:
                out.append({"on": max(x["on"], y["on"]), "why": why, "a": small(x), "b": small(y)})
    quiet = {x["on"]: x["title"] for x in items if x.get("quiet")}
    for x in live:
        if x["type"] in JOY and x["on"] in quiet:
            out.append({"on": x["on"], "why": "quiet", "a": small(x), "b": {"id": "", "title": quiet[x["on"]], "time": "", "type": "church", "url": ""}})
    return sorted(out, key=lambda c: c["on"])


def preparations(db: Session, days: int = 45) -> list[dict]:
    """Coming activities with what is still missing. Rehearsals are not in the list."""
    rows = list(db.scalars(select(E).where(E.status.in_(["draft", "published"]), E.kind.not_in(["rehearsal", "meeting"]), E.starts_at > now(), E.starts_at < now() + timedelta(days=days)).order_by(E.starts_at).limit(30)))
    ids, P, out = [e.id for e in rows], m.ProgrammeItem, []
    songs = {i: (int(ok), n) for i, ok, n in db.execute(select(P.event_id, func.count().filter(P.status.in_(["rehearsal", "approved"])), func.count()).where(P.event_id.in_(ids)).group_by(P.event_id))}
    dressed = set(db.scalars(select(m.Record.event_id).where(m.Record.centre == "uniform", m.Record.kind == "instruction", m.Record.status.in_(OPEN), m.Record.event_id.in_(ids))))
    for e in rows:
        miss = [["It is still a draft", 0]] if e.status == "draft" else []
        miss += [["No place is written", 0]] if not e.venue else []
        miss += [["No end time is written", 0]] if not e.ends_at else []
        miss += [["Nobody is responsible", 0]] if not e.coordinator_id and not e.committee_id else []
        left = sum(not x.get("done") for x in e.checklist)
        miss += [["Open points on the checklist: {0}", left]] if left else []
        ok, n = songs.get(e.id, (0, 0))
        miss += [["Songs that are not ready: {0}", n - ok]] if n > ok else [["No songs are chosen", 0]] if e.kind in ("concert", "competition") and not n else []
        miss += [["No dress is chosen", 0]] if e.kind in ("concert", "mass", "competition") and e.id not in dressed else []
        if miss:
            out.append({"id": e.id, "title": e.title, "starts_at": e.starts_at, "type": type_of(e), "missing": miss})
    return out


@router.get("")
def planner(start: date, end: date, user: User = Depends(member), db: Session = Depends(get_db)):
    if end < start or (end - start).days > 400:
        raise HTTPException(422, "Choose a shorter time.")
    boss, today = "events.manage" in permissions_of(user), local_now(db).date()
    items = gather(db, user, start, end)
    near = gather(db, user, today, today + timedelta(days=90))
    real = [x for x in near if x["type"] not in ("birthday", "church", "holiday", "deadline") and x["status"] == ""]
    last = (today.replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    d = {"today": today, "can_plan": boss, "types": TYPES, "items": items,
         "numbers": {"today": sum(x["on"] <= today <= x["until"] for x in real), "week": sum(x["on"] <= today + timedelta(days=7) for x in real), "month": sum(x["on"] <= last for x in real), "deadlines": sum(x["type"] == "deadline" and x["on"] <= today + timedelta(days=30) for x in near)}}
    if boss:
        d |= {"clashes": clashes(near)[:30], "preparations": preparations(db), "drafts": db.scalar(select(func.count()).select_from(E).where(E.status == "draft", E.starts_at > now()))}
        d["numbers"] |= {"clashes": len(clashes(near)), "preparations": len(d["preparations"])}
    return d


@router.get("/choices")
def choices(_: User = Depends(PLAN), db: Session = Depends(get_db)):
    pick = lambda M, *w: [{"id": x.id, "name": x.name} for x in db.scalars(select(M).where(*w).order_by(M.name))]  # noqa: E731
    places = [v for v, _n in db.execute(select(E.venue, func.count()).where(E.venue != "").group_by(E.venue).order_by(func.count().desc()).limit(20))]
    R = m.Record
    known = list(db.scalars(select(R.title).where(R.centre == "venues", R.kind == "venue", R.status.in_(OPEN)).order_by(R.title)))
    return {"sections": pick(m.VocalSection), "families": pick(m.ChoirFamily), "committees": pick(m.Committee, m.Committee.is_active), "people": [{"id": u.id, "name": u.full_name} for u in sorted(active_members(db), key=lambda u: u.full_name)], "places": list(dict.fromkeys([*known, *places]))}


class CheckIn(In):
    title: str = Field(default="", max_length=160)
    kind: str = Field(default="event", max_length=20)
    starts_at: AwareDatetime
    ends_at: AwareDatetime | None = None
    venue: str = Field(default="", max_length=200)
    section_id: UUID | None = None
    family_id: UUID | None = None
    coordinator_id: UUID | None = None


def candidate(db: Session, b: CheckIn) -> dict:
    tz = local_now(db).tzinfo
    name = lambda M, i, col="name": getattr(db.get(M, i), col, "") if i else ""  # noqa: E731
    s = b.starts_at.astimezone(tz)
    return {"id": "new", "ref": "", "type": TYPE.get(b.kind, "other"), "title": b.title, "on": s.date(), "until": (b.ends_at or b.starts_at).astimezone(tz).date(), "time": f"{s:%H:%M}", "end": "", "start_at": b.starts_at, "end_at": b.ends_at, "place": b.venue, "url": "", "status": "",
            "section": name(m.VocalSection, b.section_id), "family": name(m.ChoirFamily, b.family_id), "committee": "", "person": name(User, b.coordinator_id, "full_name")}


@router.post("/check")
def check(body: CheckIn, user: User = Depends(PLAN), db: Session = Depends(get_db)):
    """Before saving: does it fit? A warning, never a refusal."""
    x = candidate(db, body)
    around = [i for i in gather(db, user, x["on"] - timedelta(days=1), x["until"] + timedelta(days=1), deadlines=False)]
    found = [c for c in clashes([*around, x]) if "new" in (c["a"]["id"], c["b"]["id"])]
    return {"clashes": found, "day": [i["title"] for i in around if i.get("fixed") and i["on"] == x["on"]]}


class RepeatIn(In):
    title: str = Field(min_length=2, max_length=160)
    kind: Literal["rehearsal", "event", "mass", "prayer", "workshop", "meeting"] = "rehearsal"
    days: list[int] = Field(min_length=1, max_length=7)  # 0 = Monday
    from_time: time
    to_time: time
    first: date
    last: date
    venue: str = Field(default="", max_length=200)
    section_id: UUID | None = None
    family_id: UUID | None = None
    coordinator_id: UUID | None = None
    committee_id: UUID | None = None
    skip_days: bool = True  # church days and public holidays
    publish: bool = False


@router.post("/repeat", status_code=201)
def repeat(body: RepeatIn, request: Request, user: User = Depends(PLAN), db: Session = Depends(get_db)):
    """The same activity on fixed days of the week. Members hear about it once, not for each date."""
    if any(not 0 <= d <= 6 for d in body.days):
        raise HTTPException(422, {"field": "days", "message": "Choose from the list."})
    if body.to_time <= body.from_time:
        raise HTTPException(422, {"field": "to_time", "message": "The end must be after the start."})
    if body.last < body.first or (body.last - body.first).days > 366:
        raise HTTPException(422, {"field": "last", "message": "Choose a time of one year at most."})
    if body.first < local_now(db).date():
        raise HTTPException(422, {"field": "first", "message": "Start today or later."})
    if body.section_id and body.family_id:
        raise HTTPException(422, {"field": "family_id", "message": "Choose a voice or a family, not both"})
    rate_limit(db, f"repeat:{user.id}", 20, 3600)
    tz = local_now(db).tzinfo
    free = {d for y in range(body.first.year, body.last.year + 1) for d, _n, _k in feasts(y)} if body.skip_days else set()
    have = set(db.scalars(select(E.starts_at).where(E.title == body.title, E.status != "archived", E.starts_at >= datetime.combine(body.first, time.min, tz))))
    d, made, skipped = body.first, [], 0
    while d <= body.last:
        if d.weekday() in body.days:
            at = datetime.combine(d, body.from_time, tz)
            if d in free or at in have:
                skipped += 1
            else:
                made.append(E(kind=body.kind, title=body.title, starts_at=at, ends_at=datetime.combine(d, body.to_time, tz), venue=body.venue, audience="members", section_id=body.section_id, family_id=body.family_id, coordinator_id=body.coordinator_id, committee_id=body.committee_id, status="published" if body.publish else "draft"))
        d += timedelta(days=1)
    if not made:
        raise HTTPException(409, "There is no free day in this time.")
    db.add_all(made)
    db.flush()
    if body.publish:
        notify(db, [u for u in active_members(db, body.family_id, body.section_id) if u.id != user.id], f"New in the calendar: {body.title}"[:160], f"{made[0].starts_at.astimezone(tz):%d.%m.%Y} – {made[-1].starts_at.astimezone(tz):%d.%m.%Y}, {body.from_time:%H:%M}. {body.venue}", "/dashboard/planner")
    audit(db, user, "planner.repeated", "event", made[0].id, f"{body.title} ({len(made)})", request=request)
    db.commit()
    return {"made": len(made), "skipped": skipped}


class CopyIn(In):
    year: int = Field(ge=2000, le=2100)


@router.post("/copy", status_code=201)
def copy_year(body: CopyIn, request: Request, user: User = Depends(PLAN), db: Session = Depends(get_db)):
    """Last year as a draft for the next one: same week, same day of the week. A leader checks each date before it is published."""
    tz, t = local_now(db).tzinfo, now()
    span = lambda y: (datetime(y, 1, 1, tzinfo=tz), datetime(y + 1, 1, 1, tzinfo=tz))  # noqa: E731
    a, b = span(body.year)
    old = list(db.scalars(select(E).where(E.starts_at >= a, E.starts_at < b, E.status.in_(["published", "archived"]), E.kind.not_in(["rehearsal", "meeting"])).order_by(E.starts_at).limit(300)))
    c, d = span(body.year + 1)
    have = {x.strip().lower() for x in db.scalars(select(E.title).where(E.starts_at >= c, E.starts_at < d))}
    made = 0
    for e in old:
        shift = lambda x: datetime.combine(x.astimezone(tz).date() + timedelta(days=364), x.astimezone(tz).time(), tz) if x else None  # noqa: E731
        at = shift(e.starts_at)
        title = e.title.replace(str(body.year), str(body.year + 1))
        if at < t or at < c or title.strip().lower() in have:
            continue
        db.add(E(kind=e.kind, title=title, summary=e.summary, description=e.description, starts_at=at, ends_at=shift(e.ends_at), venue=e.venue, audience=e.audience, section_id=e.section_id, family_id=e.family_id, image_id=e.image_id, category=e.category, coordinator_id=e.coordinator_id, committee_id=e.committee_id, status="draft",
                 checklist=[{**x, "done": False} for x in e.checklist]))
        made += 1
    if not made:
        raise HTTPException(409, "There is nothing new to copy from this year.")
    audit(db, user, "planner.copied", "event", None, f"{body.year} ({made})", request=request)
    db.commit()
    return {"made": made}


@router.post("/events/{eid}/publish")
def publish(eid: UUID, request: Request, user: User = Depends(PLAN), db: Session = Depends(get_db)):
    from .resources import jsonable, tell_members
    e = db.scalar(select(E).where(E.id == eid).with_for_update())
    if not e or e.status != "draft":
        raise HTTPException(404, "This entry was not found.")
    old = jsonable(e)
    e.status = "published"
    db.flush()
    tell_members(db, "events", e, old)
    audit(db, user, "event.published", "event", e.id, e.title, request=request)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- to take with you
def year_of(y: int) -> tuple[date, date]:
    if not 2000 <= y <= 2100:
        raise HTTPException(422, "Check the date.")
    return date(y, 1, 1), date(y, 12, 31)


@router.get("/list.csv")
def list_file(year: int, user: User = Depends(member), db: Session = Depends(get_db)):
    rows = gather(db, user, *year_of(year))
    return csv_file(f"cims-year-{year}", ["Date", "Until", "Time", "Type", "Title", "Place", "Voice", "Family", "Committee", "Responsible", "Status"], [[x["on"], x["until"], x["time"], TYPES[x["type"]], x["title"], x["place"], x["section"], x["family"], x["committee"], x["person"], x["status"]] for x in rows])


@router.get("/calendar.ics")
def phone(user: User = Depends(member), db: Session = Depends(get_db)):
    """My activities for the calendar of the phone. No birthdays and no deadlines, because the file can be passed on."""
    from .connect import fold
    today = local_now(db).date()
    esc = lambda s: (s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")  # noqa: E731
    z = lambda t: t.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")  # noqa: E731
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CIMS//Chorale Illuminatio//EN", f"X-WR-CALNAME:{esc(get_group(db, 'identity').name)}"]
    for x in gather(db, user, today, today + timedelta(days=365), deadlines=False):
        if x["type"] in ("birthday", "holiday", "church", "booking") or x["status"]:
            continue
        when = [f"DTSTART:{z(x['start_at'])}", f"DTEND:{z(x['end_at'] or x['start_at'] + TWO_HOURS)}"] if x["start_at"] else [f"DTSTART;VALUE=DATE:{x['on']:%Y%m%d}", f"DTEND;VALUE=DATE:{x['until'] + timedelta(days=1):%Y%m%d}"]
        out += ["BEGIN:VEVENT", f"UID:{x['id']}@cims", f"DTSTAMP:{z(now())}", *when, f"SUMMARY:{esc(x['title'])}", f"LOCATION:{esc(x['place'])}", "END:VEVENT"]
    return Response("\r\n".join(fold(x) for x in [*out, "END:VCALENDAR"]) + "\r\n", media_type="text/calendar; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="chorale-illuminatio.ics"', "Cache-Control": "no-store"})


@router.get("/year.pdf")
def year_paper(year: int, lang: Lang = "en", user: User = Depends(member), db: Session = Depends(get_db)):
    """The year on paper, for the wall: published activities of the whole choir. No birthdays, no meetings and no deadlines."""
    import calendar

    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import mm
    from reportlab.platypus import KeepTogether, PageBreak, Table, TableStyle

    from ...services import pdf
    a, b = year_of(year)
    say = lambda s: pdf.say(lang, s)  # noqa: E731
    rows = [x for x in gather(db, user, a, b, deadlines=False) if x["type"] not in ("birthday", "booking", "meeting") and not x["status"] and not x["section"] and not x["family"]]
    busy, months = defaultdict(set), pdf.MONTHS[lang].split()
    for x in rows:
        d = x["on"]
        while d <= min(x["until"], b):
            busy[d].add("feast" if x.get("fixed") else "rehearsal" if x["type"] == "rehearsal" else "event")
            d += timedelta(days=1)
    navy, gold, soft = HexColor("#071C46"), HexColor("#F5B51B"), HexColor("#DCE6FB")
    tiny = pdf.style(8.5, alignment=1)

    def one(n):
        weeks = calendar.Calendar(0).monthdatescalendar(year, n)
        look = [("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
        grid = [[pdf.text(w, pdf.style(6.5, True, pdf.MUTED, alignment=1)) for w in pdf.SHORT[lang]]]
        for r, week in enumerate(weeks, 1):
            line = []
            for c, d in enumerate(week):
                kinds = busy[d] if d.month == n else set()
                if "event" in kinds:
                    look.append(("BACKGROUND", (c, r), (c, r), navy))
                elif "rehearsal" in kinds:
                    look.append(("BACKGROUND", (c, r), (c, r), soft))
                if "feast" in kinds:
                    look.append(("LINEBELOW", (c, r), (c, r), 1.6, gold))
                line.append(pdf.text(d.day, pdf.style(8.5, True, HexColor("#FFFFFF"), alignment=1) if "event" in kinds else tiny) if d.month == n else "")
            grid.append(line)
        return [pdf.text(months[n - 1].capitalize(), pdf.style(10, True, spaceAfter=2)), Table(grid, [7.9 * mm] * 7, 6.9 * mm, TableStyle(look))]
    wall = Table([[one(r * 3 + c + 1) for c in range(3)] for r in range(4)], [60.6 * mm] * 3, style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("LEFTPADDING", (0, 0), (-1, -1), 2)]))
    key = pdf.text(f"{say('Dark: activity')}.  {say('Light: rehearsal')}.  {say('Golden line: church day or public holiday')}.", pdf.style(8.5, color=pdf.MUTED))
    story = [wall, key, PageBreak()]
    for n in range(1, 13):
        inside = [x for x in rows if x["on"].month == n and x["type"] != "rehearsal"]
        count = sum(x["on"].month == n and x["type"] == "rehearsal" for x in rows)
        if not inside and not count:
            continue
        lines = [[pdf.text(f"{x['on'].day}" + (f"–{x['until'].day}" if x["until"] != x["on"] and x["until"].month == n else ""), pdf.style(9, True)), pdf.text(x["time"], pdf.style(9)), pdf.text(say(x["title"]) if x.get("fixed") else x["title"], pdf.style(9, not x.get("fixed"), pdf.MUTED if x.get("fixed") else pdf.INK)), pdf.text(x["place"], pdf.style(8.5, color=pdf.MUTED))] for x in inside]
        if count:
            lines.append(["", "", pdf.text(f"{say('Rehearsals')}: {count}", pdf.style(9, color=pdf.MUTED)), ""])
        story.append(KeepTogether([pdf.head(months[n - 1].capitalize()), pdf.grid(lines, [16 * mm, 16 * mm, 92 * mm, 58 * mm], header=False, pad=2.5)]))
    return pdf.paper(db, f"cims-year-{year}", f"{say('The year of the choir')} {year}", get_group(db, "identity").motto, story, lang, inline=True)
