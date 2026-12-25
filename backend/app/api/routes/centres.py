"""The centres of version 17: heritage, network, projects, compositions, audio, concerts, research, languages, strategy, green choir, venues and inclusion.
One set of rules for all of them. services/centres.py says what each kind of work contains."""
from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, TypeAdapter, ValidationError
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, client_ip, is_head, member, now, permissions_of, rate_limit
from ...models import Record, User
from ...schemas import _safe_url
from ...services import files
from ...services.centres import AGREED, CENTRES, FREE, OPEN, READY, STAGES, STATUS, VOICES, kind_of
from ...services.hooks import emit
from ...services.notify import active_members, notify, users_with
from ...services.leaders import public_leaders
from ...services.site import get_group, media_by_id
from ...services.table import csv_file
from .music import sniff as sniff_sound

router = APIRouter(tags=["Centres"])


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def lead(user: User, centre: str) -> bool:
    return CENTRES[centre]["need"] in permissions_of(user)


def the_centre(centre: str) -> dict:
    if centre not in CENTRES:
        raise HTTPException(404, "This page does not exist.")
    return CENTRES[centre]


def works_on(db: Session, r: Record, user: User) -> bool:
    P = m.RecordPerson
    return bool(db.scalar(select(P.id).where(P.record_id == r.id, P.user_id == user.id, P.status == "active")))


def readable(db: Session, r: Record, user: User) -> bool:
    k = kind_of(r.centre, r.kind)
    if r.created_by == user.id or lead(user, r.centre):
        return True
    if k["see"] == "people":
        return r.status in OPEN and works_on(db, r, user)
    return k["see"] == "member" and (r.status in OPEN or works_on(db, r, user))


def hush(k: dict) -> bool:
    """About one person: the title stays out of logs and lists."""
    return bool(k.get("secret")) or k["see"] == "people"


def find(db: Session, centre: str, rid: UUID, user: User) -> Record:
    the_centre(centre)
    r = db.get(Record, rid)
    if not r or r.centre != centre or not readable(db, r, user):
        raise HTTPException(404, "This entry was not found.")
    return r


def may_edit(db: Session, r: Record, user: User) -> bool:
    k = kind_of(r.centre, r.kind)
    if lead(user, r.centre):
        return not k.get("secret") or r.created_by != user.id or r.status != "waiting"
    if r.status in ("draft", "returned", "waiting") and r.created_by == user.id:
        return True
    return k.get("edit") == "people" and r.status in ("draft", "returned", "running") and works_on(db, r, user)


def clean(k: dict, raw: dict, old: dict, is_lead: bool, full: bool) -> dict:
    """Checks every answer by its type. Unknown keys are dropped. `full` asks for the required fields."""
    out = {}

    def bad(key, msg):
        raise HTTPException(422, {"field": key, "message": msg})
    for x in k["fields"]:
        key, t = x["key"], x["type"]
        if key == "approved_by" or key == "answer" and not is_lead:  # written by CIMS, or by the leaders
            if old.get(key):
                out[key] = old[key]
            continue
        v = raw.get(key)
        if t in ("check", "rows"):
            rows = v if isinstance(v, list) else []
            if len(rows) > 80:
                bad(key, "This list is too long.")
            if t == "check":
                v = [{"label": str(i.get("label", "")).strip()[:200], "done": bool(i.get("done"))} for i in rows if isinstance(i, dict) and str(i.get("label", "")).strip()]
            else:
                v = [[str(c).strip()[:200] for c in (i + [""] * len(x["cols"]))[:len(x["cols"])]] for i in rows if isinstance(i, list) and any(str(c).strip() for c in i)]
        elif t == "number":
            if v in (None, ""):
                v = None
            else:
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    bad(key, "Write a number.")
                if not 0 <= v <= 10_000_000:
                    bad(key, "Write a number.")
        else:
            v = str(v or "").strip()[:8000 if t == "area" else 1500 if t == "url" else 300]
            if t == "date" and v:
                try:
                    v = date.fromisoformat(v).isoformat()
                except ValueError:
                    bad(key, "Check the date.")
            if t == "select" and v and v not in x["options"]:
                bad(key, "Choose from the list.")
            if t == "url" and v:
                try:
                    v = _safe_url(v)
                except ValueError as e:
                    bad(key, str(e))
        if full and x["required"] and v in (None, "", []):
            bad(key, "This is required.")
        if v not in (None, "", []):
            out[key] = v
    return out


def names(db: Session, ids) -> dict:
    ids = {i for i in ids if i}
    return dict(db.execute(select(User.id, User.full_name).where(User.id.in_(ids))).all()) if ids else {}


def out(r: Record, k: dict, who: dict, titles: dict, user: User | None = None) -> dict:
    data = r.data if user and (lead(user, r.centre) or r.created_by == user.id) else {x["key"]: r.data[x["key"]] for x in k["fields"] if x["key"] in r.data and not x["private"]}
    return {"id": r.id, "kind": r.kind, "title": r.title, "data": data, "status": r.status, "progress": progress(k, r), "starts_at": r.starts_at, "ends_at": r.ends_at, "is_public": r.is_public, "parent_id": r.parent_id, "parent": titles.get(r.parent_id, ""),
            "event_id": r.event_id, "event": titles.get(r.event_id, ""), "song_id": r.song_id, "song": titles.get(r.song_id, ""), "image_id": r.image_id, "version": r.version, "by": who.get(r.created_by, ""), "mine": bool(user and r.created_by == user.id), "created_at": r.created_at, "updated_at": r.updated_at}


def progress(k: dict, r: Record) -> int | None:
    """Counted from the ticked steps. Without steps, the number that a leader wrote."""
    steps = [s for x in k["fields"] if x["type"] == "check" for s in r.data.get(x["key"], [])]
    if steps:
        return round(100 * sum(s["done"] for s in steps) / len(steps))
    return r.progress if k.get("progress") else None


def titles_of(db: Session, rows: list[Record]) -> dict:
    d = {}
    for model, ids in ((Record, {r.parent_id for r in rows}), (m.Event, {r.event_id for r in rows}), (m.Song, {r.song_id for r in rows})):
        if ids - {None}:
            d |= dict(db.execute(select(model.id, model.title).where(model.id.in_(ids - {None}))).all())
    return d


def visible(db: Session, centre: str, user: User) -> list[Record]:
    rows = list(db.scalars(select(Record).where(Record.centre == centre).order_by(Record.updated_at.desc()).limit(1000)))
    if lead(user, centre):
        return rows
    mine = set(db.scalars(select(m.RecordPerson.record_id).where(m.RecordPerson.user_id == user.id, m.RecordPerson.status == "active")))
    return [r for r in rows if r.created_by == user.id or (kind_of(centre, r.kind) and kind_of(centre, r.kind)["see"] in ("member", "people") and (r.id in mine and (r.status in OPEN or kind_of(centre, r.kind)["see"] == "member") or r.status in OPEN and kind_of(centre, r.kind)["see"] == "member"))]


def numbers(db: Session, centre: str, rows: list[Record], user_id=None) -> list[dict]:
    """The cards at the top. Every number is counted now, from the entries that this person may see."""
    is_ = lambda kind, *st: [r for r in rows if r.kind == kind and (not st or r.status in st)]  # noqa: E731
    card = lambda label, n, kind="", status="": {"label": label, "value": n, "kind": kind, "status": status}  # noqa: E731
    t, soon = now(), lambda xs: [r for r in xs if r.starts_at and r.starts_at >= now()]  # noqa: E731
    F = m.RecordFile
    ids = [r.id for r in rows]
    sounds = dict(db.execute(select(F.status, func.count()).where(F.record_id.in_(ids), F.file_mime.like("audio/%")).group_by(F.status)).all()) if centre in ("projects", "audio", "compositions", "heritage") and ids else {}
    total = lambda key, xs: sum(r.data.get(key) or 0 for r in xs)  # noqa: E731
    many = lambda key, xs: len({r.data.get(key) for r in xs if r.data.get(key)})  # noqa: E731
    match centre:
        case "heritage":
            ok = is_("item", *OPEN)
            return [card("Archived items", len(ok), "item"), card("Countries", many("country", ok)), card("Music traditions", many("tradition", ok)), card("Historical documents", sum(r.data.get("type") in ("Document", "Photograph", "Interview") for r in ok)), card("Recordings", sum(r.data.get("type") == "Recording" for r in ok) + sum(sounds.values())), card("Waiting for a decision", len(is_("item", "waiting")), "item", "waiting")]
        case "network":
            ok = is_("partner", *OPEN)
            return [card("Partner choirs", len(ok), "partner"), card("Countries", many("country", ok)), card("Active partnerships", len(is_("partner", "running")), "partner", "running"), card("Requests to answer", len(is_("request", "waiting")), "request", "waiting"), card("Exchanges", db.scalar(select(func.count()).select_from(Record).where(Record.centre == "exchange", Record.status.in_(OPEN))))]
        case "rehearsal":
            V = m.RoomVisit
            live = db.scalar(select(func.count(func.distinct(V.record_id))).where(V.last_seen_at > t - timedelta(seconds=45)))
            return [card("Rooms in use now", live), card("Coming rehearsals", len(soon(is_("session", "approved", "running"))), "session", "approved"), card("Virtual rooms", len(is_("room", *OPEN)), "room"), card("My virtual rehearsals", db.scalar(select(func.count()).where(V.user_id == user_id)) if user_id else 0), card("My minutes in the rooms", round((db.scalar(select(func.sum(V.seconds)).where(V.user_id == user_id)) or 0) / 60) if user_id else 0)]
        case "projects" | "audio":
            kind = "project"
            return [card("Active projects", len(is_(kind, "approved", "running")), kind), card("Recordings sent", sum(sounds.values())), card("Recordings to check", sounds.get("waiting", 0)), card("Accepted recordings", sounds.get("approved", 0)), card("Completed", len(is_(kind, "done")), kind, "done")]
        case "compositions":
            return [card("In progress", len(is_("work", "running")), "work", "running"), card("Drafts", len(is_("work", "draft", "returned")), "work", "draft"), card("Waiting for a decision", len(is_("work", "waiting")), "work", "waiting"), card("Accepted", len(is_("work", "approved", "done")), "work", "approved")]
        case "concerts":
            open_ = is_("plan", "draft", "approved", "running")
            steps = [s for r in open_ for key in ("tech", "tasks") for s in r.data.get(key, [])]
            return [card("Active production plans", len(open_), "plan"), card("Open tasks", sum(not s["done"] for s in steps)), card("Finished tasks", sum(s["done"] for s in steps)), card("Completed", len(is_("plan", "done")), "plan", "done")]
        case "research":
            return [card("Active projects", len(is_("study", "approved", "running")), "study", "running"), card("Finished studies", len(is_("study", "done")), "study", "done"), card("Waiting for a decision", len(is_("study", "waiting")), "study", "waiting"), card("Looking for people to work with", sum(r.data.get("open") == "Yes" for r in is_("study", "approved", "running")))]
        case "languages":
            ok = is_("text", *OPEN)
            return [card("Accepted texts", len(ok), "text", "approved"), card("Waiting for a decision", len(is_("text", "waiting")), "text", "waiting"), card("Complete in four languages", sum(all(r.data.get(x) for x in ("en", "rw", "fr", "sw")) for r in ok)), card("On the website", sum(r.is_public for r in ok))]
        case "strategy":
            g = is_("goal", *OPEN)
            p = [progress(kind_of("strategy", "goal"), r) or 0 for r in g]
            return [card("Active goals", len(is_("goal", "approved", "running")), "goal", "running"), card("Completed", len(is_("goal", "done")), "goal", "done"), card("Average progress (%)", round(sum(p) / len(p)) if p else 0), card("Goals that are late", sum(bool(r.ends_at and r.ends_at < t and r.status != "done") for r in g))]
        case "risk":
            live = [r for r in is_("risk") if r.status not in ("done", "stopped")]
            grade = {"Low": 0, "Medium": 1, "High": 2}
            return [card("Open risks", len(live), "risk"), card("High risks", sum(grade.get(r.data.get("chance"), 0) + grade.get(r.data.get("harm"), 0) >= 3 for r in live)), card("Steps still to do", sum(not x["done"] for r in live for x in r.data.get("steps", []))), card("Late checks", sum(bool(r.ends_at and r.ends_at < t) for r in live)), card("Solved risks", len(is_("risk", "done")), "risk", "done"),
                    card("Incidents in 12 months", sum(r.created_at > t - timedelta(days=365) for r in is_("incident")), "incident")]
        case "feedback":
            return [card("New proposals", len(is_("proposal", "waiting")), "proposal", "waiting"), card("Accepted proposals", len(is_("proposal", "approved", "running")), "proposal", "approved"), card("Steps still to do", sum(not x["done"] for r in is_("proposal", "approved", "running") for x in r.data.get("steps", []))), card("Improvements made", len(is_("proposal", "done")), "proposal", "done")]
        case "familyday":
            d = family_day(db, rows, False)["day"] or {}
            return [card("People who come", d.get("yes", 0)), card("Accepted games and activities", len(is_("game", *OPEN)), "game", "approved"), card("Waiting for a decision", len(is_("game", "waiting")), "game", "waiting"), card("Organisers", d.get("organisers", 0)), card("Family Days so far", len(is_("day", "done")), "day", "done")]
        case "legacy":
            P, M = m.AlumniProfile, m.Mentorship
            n = lambda *c: db.scalar(select(func.count()).select_from(P).where(*c))  # noqa: E731
            return [card("Registered former members", n(P.status != "rejected")), card("Checked by a leader", n(P.status == "approved")), card("Mentors", n(P.status == "approved", P.offers_mentorship)), card("Active mentorships", db.scalar(select(func.count()).select_from(M).where(M.status == "active"))), card("Memories and achievements", len(is_("moment", *OPEN)), "moment"), card("Legacy projects", len(is_("project", "approved", "running")), "project")]
        case "wellness":
            fresh = t - timedelta(days=60)
            return [card("Good news in 60 days", sum(r.created_at > fresh for r in is_("milestone", *OPEN)), "milestone"), card("Ideas in progress", len(is_("idea", "approved", "running")), "idea", "approved"), card("Ideas we did", len(is_("idea", "done")), "idea", "done")]
        case "excellence":
            open_, review = is_("aim", "approved", "running"), [r for r in is_("review", *OPEN) if r.created_at >= t - timedelta(days=365)]
            C = m.Course
            mine = [card("My personal plans", len(is_("personal", "approved", "running")), "personal")] if is_("personal") else []
            return [card("Musical goals", len(open_), "aim", "running"), card("Goals we reached", len(is_("aim", "done")), "aim", "done"), card("Song targets", len(is_("song", "approved", "running")), "song"), card("Reviews in 12 months", len(review), "review"), card("Open courses", db.scalar(select(func.count()).select_from(C).where(C.academy == "vocal", C.status == "open"))), *mine]
        case "production":
            p = is_("piece", "approved", "running", "done")
            at = lambda *names_: sum(r.data.get("stage") in names_ for r in p)  # noqa: E731
            return [card("Planned songs", at(*STAGES[:2]), "piece"), card("In recording", at(*STAGES[2:4])), card("Waiting for approval", at(STAGES[4])), card("Approved songs", at(STAGES[5])), card("Published songs", at(*STAGES[6:])), card("Deadlines in 30 days", sum(bool(r.ends_at and t <= r.ends_at <= t + timedelta(days=30) and r.data.get("stage") not in STAGES[6:]) for r in p)), card("Albums", len(is_("album", *OPEN)), "album")]
        case "green":
            ok = is_("action", *OPEN)
            return [card("Active actions", len(is_("action", "approved", "running")), "action", "running"), card("Completed", len(is_("action", "done")), "action", "done"), card("Sheets of paper saved", total("sheets", ok)), card("Cars left at home", total("cars", ok)), card("Plastic bottles avoided", total("bottles", ok)), card("Trees planted", total("trees", ok))]
        case "venues":
            busy = {r.parent_id for r in is_("booking", "approved", "running") if r.starts_at and r.ends_at and r.starts_at <= t <= r.ends_at}
            v = is_("venue", *OPEN)
            return [card("Venues", len(v), "venue"), card("Free now", sum(r.id not in busy for r in v)), card("Coming bookings", len(soon(is_("booking", "approved", "running"))), "booking", "approved"), card("Requests to answer", len(is_("booking", "waiting")), "booking", "waiting"), card("Open repairs", len(is_("repair", "waiting", "approved", "running")), "repair")]
        case "exchange" | "signature" | "media" | "magazine" | "sponsors":
            from .outward import cards
            return cards(db, centre, rows, is_, card, soon)
        case "brand":
            ok = is_("asset", *OPEN)
            return [card("Official brand files", len(ok), "asset", "approved"), card("Accepted templates", sum("template" in r.data.get("type", "") for r in ok)), card("Rules for the look", len(is_("rule", *OPEN)), "rule"), card("Waiting for a decision", len(is_("asset", "waiting")), "asset", "waiting")]
        case "uniform":
            I, L = m.InventoryItem, m.InventoryLoan
            mine = lambda *c: select(func.coalesce(func.sum(L.quantity), 0)).join(I, I.id == L.item_id).where(I.category == "uniform", *c)  # noqa: E731
            have, repair, gone = db.execute(select(func.coalesce(func.sum(I.quantity), 0), func.coalesce(func.sum(I.in_repair), 0), func.coalesce(func.sum(I.missing), 0)).where(I.category == "uniform", I.is_active)).one()
            given = db.scalar(mine(L.status == "out"))
            return [card("Official dress", len(is_("dress", *OPEN)), "dress"), card("Uniforms in the store", max(0, have - repair - gone - given)), card("Uniforms with members", given), card("Requests to answer", db.scalar(mine(L.status == "requested"))), card("Damaged or missing", repair + gone), card("Coming activities with a dress", len({r.event_id for r in is_("instruction", *OPEN)} & set(db.scalars(select(m.Event.id).where(m.Event.starts_at >= t)))), "instruction")]
        case "governance":
            o = offices(db)
            soon_ends = sum(bool(h["until"] and h["until"] <= (t + timedelta(days=90)).date()) for x in o for h in x["people"])
            return [card("Offices", len(o)), card("Leaders in office", sum(len(x["people"]) for x in o)), card("Free offices", sum(x["free"] for x in o)), card("Terms that end in 90 days", soon_ends), card("Active committees", db.scalar(select(func.count()).select_from(m.Committee).where(m.Committee.is_active))), card("Rules to check again", sum(bool(r.ends_at and r.ends_at < t + timedelta(days=30)) for r in is_("policy", "approved", "running")), "policy")]
        case _:
            return [card("Support requests", len(is_("support")), "support"), card("Waiting for an answer", len(is_("support", "waiting")), "support", "waiting"), card("Ideas", len(is_("idea")), "idea"), card("Improvements made", len(is_("idea", "done")), "idea", "done")]


def offices(db: Session) -> list[dict]:
    """Each office with the people who hold it today. The names come from the leadership page and from the accounts, never from two lists."""
    today, L = now().date(), m.Leader
    held = list(db.scalars(select(L).where(L.is_published, (L.end_date.is_(None)) | (L.end_date >= today), (L.start_date.is_(None)) | (L.start_date <= today))))
    by_role: dict[str, list[str]] = {}
    for x in public_leaders(db):
        for role in x["role_title"].split(", "):
            by_role.setdefault(role.lower(), []).append(x["name"])
    rows = []
    for o in db.scalars(select(m.LeadershipOffice).where(m.LeadershipOffice.is_active).order_by(m.LeadershipOffice.position, m.LeadershipOffice.name)):
        people = {x.name: x.end_date for x in held if x.office_id == o.id or (not x.office_id and x.role_title.lower() == o.name.lower())}
        for n in by_role.get(o.name.lower(), []):
            people.setdefault(n, None)
        rows.append({"id": o.id, "name": o.name, "about": o.responsibilities or o.description, "seats": o.seats, "people": [{"name": n, "until": e} for n, e in people.items()], "free": max(0, o.seats - len(people))})
    return rows


def panel(db: Session, centre: str, rows: list[Record], boss: bool, user: User) -> dict | None:
    """Facts from other parts of CIMS that belong on this page."""
    if centre == "brand":
        i = get_group(db, "identity")
        return {"colours": [["Main colour", i.navy], ["Accent colour", i.gold], ["White", "#FFFFFF"], ["Light background", "#F7F8FC"]], "logo": media_by_id(db, i.logo_id), "words": [["Name", i.name], ["Motto", i.motto], ["Supporting phrase", i.phrase], ["Slogan", i.slogan]]}
    if centre in ("exchange", "signature", "media", "magazine", "sponsors"):
        from .outward import facts
        return facts(db, centre, rows, boss, user)
    if centre == "governance":
        return {"offices": offices(db)}
    if centre == "uniform":
        E = m.Event
        dressed = {r.event_id for r in rows if r.kind == "instruction" and r.status in OPEN}
        soon = db.execute(select(E.id, E.title, E.starts_at).where(E.starts_at >= now(), E.starts_at <= now() + timedelta(days=60), E.status == "published", E.kind.in_(["concert", "mass", "competition", "celebration", "reunion", "outreach", "event"])).order_by(E.starts_at).limit(20)).all()
        return {"undressed": [{"id": a, "title": b, "starts_at": c} for a, b, c in soon if a not in dressed]} if boss else None
    if centre == "excellence":
        return music_facts(db, boss)
    if centre == "risk":
        if not boss:
            return None
        t, live = now(), [r for r in rows if r.kind == "risk" and r.status not in ("done", "stopped")]
        return {"risks": [{"id": r.id, "title": r.title, "chance": r.data.get("chance"), "harm": r.data.get("harm"), "who": r.data.get("who", ""), "until": r.ends_at, "late": bool(r.ends_at and r.ends_at < t), "progress": progress(kind_of("risk", "risk"), r)} for r in live]}
    if centre == "feedback":
        return feedback_facts(db, rows, user, boss)
    if centre == "familyday":
        return family_day(db, rows, boss)
    if centre == "legacy":
        P, C, E = m.AlumniProfile, m.Contribution, m.Event
        meet = db.execute(select(E.id, E.title, E.starts_at, E.venue).where(E.kind == "reunion", E.status == "published", E.starts_at > now()).order_by(E.starts_at).limit(5)).all()
        given = db.execute(select(C.kind, func.count()).group_by(C.kind).order_by(func.count().desc())).all()  # how often, never how much
        past = db.scalars(select(m.HistoryEntry).order_by(m.HistoryEntry.happened_on.desc()).limit(5))
        return {"reunions": [{"id": a, "title": b, "starts_at": c, "venue": d} for a, b, c, d in meet], "given": [{"kind": a, "count": b} for a, b in given], "history": [{"id": h.id, "title": h.title, "on": h.happened_on} for h in past],
                "waiting": db.scalar(select(func.count()).select_from(P).where(P.status == "pending")) if boss else None}
    if centre == "production":
        t, year = now(), next((r for r in rows if r.kind == "plan" and r.status == "running"), None)
        work = [r for r in rows if r.kind == "piece" and r.status in ("approved", "running", "done")]
        songs = titles_of(db, work)
        return {"year": {"id": year.id, "title": year.title, "target": year.data.get("target"), "ends_at": year.ends_at} if year else None, "stages": list(STAGES),
                "pieces": [{"id": r.id, "title": r.title, "song": songs.get(r.song_id, ""), "stage": r.data.get("stage", STAGES[0]), "type": r.data.get("type", ""), "until": r.ends_at, "late": bool(r.ends_at and r.ends_at < t and r.data.get("stage") not in STAGES[6:]), "free": r.data.get("rights") in FREE, "approved_by": r.data.get("approved_by", "")} for r in work if not year or r.parent_id == year.id]}
    if centre == "strategy":
        goals = [r for r in rows if r.kind == "goal" and r.status in OPEN]
        k, areas = kind_of("strategy", "goal"), {}
        for r in goals:
            areas.setdefault(r.data.get("area", ""), []).append(progress(k, r) or 0)
        return {"areas": [{"name": a, "goals": len(areas.get(a, [])), "progress": round(sum(areas[a]) / len(areas[a])) if areas.get(a) else 0} for a in next(x["options"] for x in k["fields"] if x["key"] == "area")],
                "money": sum(r.data.get("budget") or 0 for r in goals) if boss else None}
    return None


def feedback_facts(db: Session, rows: list[Record], user: User, boss: bool) -> dict:
    """What changed because somebody spoke, what I can still evaluate, and for the leaders the open requests as numbers only."""
    E, A, R, C = m.Event, m.AttendanceRecord, m.EventRating, m.CareRequest
    t, can = now(), permissions_of(user)
    mine = db.execute(select(E.id, E.title, E.starts_at).join(A, A.event_id == E.id).where(A.user_id == user.id, A.status.in_(["present", "late"]), E.starts_at > t - timedelta(days=30), E.starts_at < t, E.id.not_in(select(R.event_id).where(R.user_id == user.id))).order_by(E.starts_at.desc()).limit(4)).all()
    d = {"to_rate": [{"id": a, "title": b, "starts_at": c} for a, b, c in mine], "polls": db.scalar(select(func.count()).select_from(m.Poll).where(m.Poll.status == "open")),
         "changed": [{"id": r.id, "title": r.title, "result": r.data["result"], "at": r.updated_at} for r in rows if r.kind == "proposal" and r.status == "done" and r.data.get("result")][:6]}
    if boss:
        mine_ = (C.kind.in_(["suggestion", "concern", "complaint"]), C.hidden_from.is_distinct_from(user.id), C.user_id.is_distinct_from(user.id))
        by = dict(db.execute(select(C.status, func.count()).where(*mine_).group_by(C.status)).all())
        d["requests"] = {"new": by.get("new", 0), "working": by.get("in_progress", 0), "closed": by.get("closed", 0), "me": db.scalar(select(func.count()).select_from(C).where(*mine_, C.assigned_id == user.id, C.status != "closed")),
                         "topics": [{"name": a, "count": b} for a, b in db.execute(select(C.topic, func.count()).where(*mine_, C.topic != "").group_by(C.topic).order_by(func.count().desc())).all()]}
    if "events.manage" in can:
        rated = db.execute(select(E.id, E.title, E.starts_at, func.count(), func.avg(R.stars)).join(R, R.event_id == E.id).group_by(E.id).order_by(E.starts_at.desc()).limit(8)).all()
        d["ratings"] = [{"id": a, "title": b, "starts_at": c, "answers": n, "average": round(float(x), 1) if n >= 3 else None} for a, b, c, n, x in rated]
    return d


def family_day(db: Session, rows: list[Record], boss: bool) -> dict:
    """The next Family Day. Numbers of the voices and families show if everybody is there. No list of who says no."""
    E, Y = m.Event, m.EventReply
    days = {r.event_id: r for r in rows if r.kind == "day" and r.status in OPEN and r.event_id}
    e = db.scalar(select(E).where(E.id.in_(days), E.starts_at > now(), E.status == "published").order_by(E.starts_at).limit(1)) if days else None
    if not e:
        return {"day": None}
    r = days[e.id]
    said = dict(db.execute(select(Y.answer, func.count()).where(Y.event_id == e.id).group_by(Y.answer)).all())
    S, F = m.VocalSection, m.ChoirFamily
    part = lambda G, col: [{"name": n, "yes": c} for n, c in db.execute(select(G.name, func.count(Y.user_id)).select_from(G).outerjoin(User, col == G.id).outerjoin(Y, (Y.user_id == User.id) & (Y.event_id == e.id) & (Y.answer == "yes")).group_by(G.id, G.name, G.position).order_by(G.position, G.name)).all()]  # noqa: E731
    games = [x for x in rows if x.kind == "game" and x.parent_id == r.id]
    return {"day": {"id": r.id, "title": r.title, "event_id": e.id, "starts_at": e.starts_at, "venue": e.venue, "open": e.audience == "public" or e.kind == "reunion", "yes": said.get("yes", 0), "maybe": said.get("maybe", 0), "progress": progress(kind_of("familyday", "day"), r), "teams": len({x[0] for x in r.data.get("teams", [])}),
                    "games": sum(x.status in OPEN for x in games), "asked": sum(x.status == "waiting" for x in games) if boss else 0, "organisers": db.scalar(select(func.count()).select_from(m.RecordPerson).where(m.RecordPerson.record_id == r.id, m.RecordPerson.status == "active")),
                    "voices": part(S, User.section_id), "families": part(F, User.family_id), "money": {"planned": r.data.get("budget") or 0, "spent": r.data.get("spent") or 0} if boss else None}}


def music_facts(db: Session, boss: bool) -> dict:
    """How we rehearse and how ready the songs are. Counted for the choir and, for the music leaders, for each voice. Never for one person."""
    E, A, S, P = m.Event, m.AttendanceRecord, m.VocalSection, m.ProgrammeItem
    t = now()
    start = t.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    counted = (A.status.in_(["present", "late", "absent", "excused"]), E.kind == "rehearsal", E.starts_at <= t)
    came = func.sum(case((A.status.in_(["present", "late"]), 1), else_=0))
    month = func.date_trunc("month", E.starts_at)
    months = {a.month: (round(100 * int(c) / n), n) for a, c, n in db.execute(select(month, came, func.count()).join(E, E.id == A.event_id).where(*counted, E.starts_at >= start).group_by(month))}
    voices = []
    if boss:
        by = {i: (int(c), n) for i, c, n in db.execute(select(User.section_id, came, func.count()).join(E, E.id == A.event_id).join(User, User.id == A.user_id).where(*counted, E.starts_at > t - timedelta(days=90)).group_by(User.section_id))}
        for i, name in db.execute(select(S.id, S.name).order_by(S.position, S.name)):
            c, n = by.get(i, (0, 0))
            voices.append({"name": name, "present": round(100 * c / n) if n else None, "answers": n})
    soon = list(db.scalars(select(E).where(E.status == "published", E.starts_at > t, E.starts_at < t + timedelta(days=90), E.id.in_(select(P.event_id))).order_by(E.starts_at).limit(4)))
    concerts = []
    for e in soon:
        st = list(db.scalars(select(P.status).where(P.event_id == e.id)))
        concerts.append({"id": e.id, "title": e.title, "starts_at": e.starts_at, "songs": len(st), "ready": sum(x in ("rehearsal", "approved") for x in st)})
    training = [{"id": e.id, "title": e.title, "starts_at": e.starts_at} for e in db.scalars(select(E).where(E.status == "published", E.kind.in_(["rehearsal", "workshop"]), E.starts_at > t).order_by(E.starts_at).limit(6))]
    ideas = []
    if boss:
        ideas += [["low_voice", v["name"], v["present"]] for v in voices if v["present"] is not None and v["answers"] >= 10 and v["present"] < 70]
        ideas += [["not_ready", c["title"], c["songs"] - c["ready"]] for c in concerts if c["ready"] < c["songs"] and c["starts_at"] < t + timedelta(days=30)]
        done = db.scalar(select(func.count()).select_from(E).where(E.kind == "rehearsal", E.status == "published", E.starts_at < t, E.starts_at > t - timedelta(days=30)))
        written = db.scalar(select(func.count()).select_from(m.RehearsalReview).join(E, E.id == m.RehearsalReview.event_id).where(E.starts_at < t, E.starts_at > t - timedelta(days=30), m.RehearsalReview.went_well != ""))
        if done > written:
            ideas.append(["no_review", "", done - written])
        L, C = m.LessonResult, m.Course
        wait = db.scalar(select(func.count()).select_from(L).join(m.CourseLesson, m.CourseLesson.id == L.lesson_id).join(C, C.id == m.CourseLesson.course_id).where(C.academy == "vocal", L.result == "waiting"))
        if wait:
            ideas.append(["to_check", "", wait])
    return {"months": [{"month": i, "present": months[i][0] if i in months else None} for i in range(1, 13)], "voices": voices, "concerts": concerts, "training": training, "ideas": ideas}


def label_of(db: Session, r: Record) -> str:
    return CENTRES[r.centre]["title"]


@router.get("/centres/{centre}")
def dashboard(centre: str, user: User = Depends(member), db: Session = Depends(get_db)):
    c, rows = the_centre(centre), visible(db, centre, user)
    who, titles, boss = names(db, {r.created_by for r in rows}), titles_of(db, rows), lead(user, centre)
    ids = {r.id: r for r in rows}
    # The names of people who asked for support stay out of the activity list.
    N = m.RecordNote
    log = [x for x in db.scalars(select(N).where(N.record_id.in_(ids)).order_by(N.created_at.desc()).limit(12)) if not hush(kind_of(centre, ids[x.record_id].kind))] if ids else []
    by = names(db, {x.user_id for x in log})
    events = db.execute(select(m.Event.id, m.Event.title, m.Event.starts_at).where(m.Event.starts_at >= now() - timedelta(days=30), m.Event.status.in_(["published", "private"])).order_by(m.Event.starts_at).limit(100)).all() if any(k.get("event") for k in c["kinds"].values()) else []
    songs = db.execute(select(m.Song.id, m.Song.title).order_by(m.Song.title).limit(500)).all() if any(k.get("song") for k in c["kinds"].values()) else []
    return {"code": centre, "title": c["title"], "about": c["about"], "public": c.get("public", ""), "map": c.get("map", False), "browse": c.get("browse", []), "lead": boss,
            "kinds": [{"code": code, **{x: k.get(x) for x in ("one", "many", "add", "fields", "public", "dates", "times", "event", "song", "people", "files", "audio", "voices", "parent", "need_parent", "progress", "apply", "join", "roadmap", "secret", "form", "live", "need_event", "need_song", "need_dates", "second", "image", "parent_centre")}, "may_add": boss or k["make"] in ("member",) or (k["make"] == "guest" and boss)} for code, k in c["kinds"].items()],
            "status": STATUS, "numbers": numbers(db, centre, rows, user.id), "panel": panel(db, centre, rows, boss, user), "items": [out(r, kind_of(centre, r.kind), who, titles, user) for r in rows[:400]],
            "activity": [{"id": x.id, "record_id": x.record_id, "title": ids[x.record_id].title, "kind": x.kind, "text": x.text if x.kind == "status" else "", "by": by.get(x.user_id, ""), "at": x.created_at} for x in log],
            "events": [{"id": i, "title": t, "starts_at": s} for i, t, s in events], "songs": [{"id": i, "title": t} for i, t in songs],
            "partners": [{"id": i, "title": t} for i, t in db.execute(select(Record.id, Record.title).where(Record.centre == "network", Record.kind == "partner", Record.status.in_(OPEN)).order_by(Record.title)).all()] if any(k.get("parent_centre") for k in c["kinds"].values()) else []}


@router.get("/centres/excellence/report")
def music_report(year: int = 0, lang: str = "en", user: User = Depends(member), db: Session = Depends(get_db)):
    """The musical year on paper, for the leaders. It holds no result of a single person."""
    from reportlab.lib.units import mm

    from ...services import pdf
    if not lead(user, "excellence"):
        raise HTTPException(403, "Your role does not allow this action.")
    t = now()
    year, lang = year if 2000 <= year <= t.year else t.year, lang if lang in ("en", "fr", "rw", "sw") else "en"
    say = lambda s: pdf.say(lang, s)  # noqa: E731
    rows = [r for r in db.scalars(select(Record).where(Record.centre == "excellence", Record.kind != "personal", Record.status.in_(OPEN)).order_by(Record.created_at)) if r.created_at.year <= year and (r.ends_at or t).year >= year or r.created_at.year == year]
    facts, small = music_facts(db, True), pdf.style(9)
    story = []

    def table(title, heads, body, widths):
        story.append(pdf.head(say(title)))
        story.append(pdf.grid([[pdf.text(say(h), pdf.style(8.5, True)) for h in heads], *[[pdf.text(str(c), small) for c in line] for line in body]], [w * mm for w in widths]) if body else pdf.text(say("Nothing is written down yet."), small))
    k = {x: kind_of("excellence", x) for x in ("aim", "song", "review")}
    table("Musical goals", ("Title", "For", "Status", "Progress"), [(r.title, say(r.data.get("voice", "")), say(STATUS[r.status]), f"{progress(k['aim'], r) or 0} %") for r in rows if r.kind == "aim"], (85, 35, 35, 25))
    table("Song targets", ("Title", "For", "Status", "Progress"), [(r.title, say(r.data.get("voice", "")), say(STATUS[r.status]), f"{progress(k['song'], r) or 0} %") for r in rows if r.kind == "song"], (85, 35, 35, 25))
    if year == t.year:
        table("Rehearsal participation", ("Month", "Present"), [(f"{x['month']:02d}.{year}", f"{x['present']} %") for x in facts["months"] if x["present"] is not None], (60, 40))
        table("Participation of the voices in 90 days", ("Voice", "Present"), [(say(v["name"]), f"{v['present']} %") for v in facts["voices"] if v["present"] is not None], (60, 40))
    for r in rows:
        if r.kind == "review" and r.created_at.year == year:
            story += [pdf.head(f"{say('Review of our singing')}: {r.title}"), pdf.text(r.data.get("about", ""), pdf.style(10))] + ([pdf.text(r.data["next"], pdf.style(10))] if r.data.get("next") else [])
    C, P = m.Course, m.CourseStudent
    done = db.execute(select(C.title, func.count()).join(P, P.course_id == C.id).where(C.academy == "vocal", func.extract("year", P.finished_at) == year).group_by(C.title).order_by(C.title)).all()
    table("Finished courses", ("Course", "People"), [(a, n) for a, n in done], (120, 30))
    return pdf.paper(db, f"cims-music-{year}", f"{say('Musical year')} {year}", say("Musical Excellence Centre"), story, lang)


@router.get("/centres/{centre}/list.csv")
def list_file(centre: str, request: Request, kind: str = "", user: User = Depends(member), db: Session = Depends(get_db)):
    c = the_centre(centre)
    kind = kind if kind in c["kinds"] else next(iter(c["kinds"]))
    k = c["kinds"][kind]
    rows = [r for r in visible(db, centre, user) if r.kind == kind]
    who, titles = names(db, {r.created_by for r in rows}), titles_of(db, rows)

    def text(v):
        return "; ".join((("[x] " if i["done"] else "[ ] ") + i["label"]) if isinstance(i, dict) else " | ".join(i) for i in v) if isinstance(v, list) else v
    body = []
    for r in rows:
        o = out(r, k, who, titles, user)
        body.append([r.title, STATUS[r.status], o["progress"], r.starts_at, r.ends_at, o["parent"], o["event"], *(text(o["data"].get(x["key"], "")) for x in k["fields"]), o["by"], r.created_at])
    audit(db, user, "centre.exported", "centre", centre, f"{k['many']} ({len(rows)})", request=request)
    db.commit()
    return csv_file(f"cims-{centre}-{kind}", ["Title", "Status", "Progress", "Start", "End", "Belongs to", "Activity", *(x["label"] for x in k["fields"]), "Made by", "Made on"], body)


# ---------------------------------------------------------------- write
class RecordIn(In):
    kind: str = Field(max_length=20)
    title: str = Field(min_length=2, max_length=200)
    data: dict = Field(default_factory=dict)
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    parent_id: UUID | None = None
    event_id: UUID | None = None
    song_id: UUID | None = None
    image_id: UUID | None = None
    progress: int = Field(default=0, ge=0, le=100)
    send: bool = False  # a member sends it to the leaders
    version: int = 0


def fill(db: Session, r: Record, k: dict, b: RecordIn, user: User) -> None:
    boss = lead(user, r.centre)
    if len(str(b.data)) > 120_000:
        raise HTTPException(422, "This text is too long.")
    r.data = clean(k, b.data, r.data or {}, boss, full=b.send or r.status not in ("draft", "returned"))
    r.title = b.title
    if b.starts_at and b.ends_at and b.ends_at < b.starts_at:
        raise HTTPException(422, {"field": "ends_at", "message": "The end must be after the start."})
    dated = k.get("dates") or k.get("times")
    if k.get("times") and not (b.starts_at and b.ends_at and b.ends_at > b.starts_at):
        raise HTTPException(422, {"field": "starts_at" if not b.starts_at else "ends_at", "message": "Write the start and the end."})
    r.starts_at, r.ends_at = (b.starts_at, b.ends_at) if dated else (None, None)
    if k.get("need_dates") and not r.ends_at:
        raise HTTPException(422, {"field": "ends_at", "message": "Write the last day. CIMS reminds you in time."})
    if k.get("parent"):
        p = db.get(Record, b.parent_id) if b.parent_id else None
        if (b.parent_id and (not p or p.centre != k.get("parent_centre", r.centre) or p.kind != k["parent"])) or (k.get("need_parent") and not p):
            raise HTTPException(422, {"field": "parent_id", "message": "Choose from the list."})
        moved = r.parent_id != (p.id if p else None)
        r.parent_id = p.id if p else None
        if moved and r.kind == "story" and r.status in OPEN:
            closed(db, r)
    for flag, model, key in (("event", m.Event, "event_id"), ("song", m.Song, "song_id")):
        if k.get(flag):
            v = getattr(b, key)
            if not v and k.get(f"need_{flag}"):
                raise HTTPException(422, {"field": key, "message": "Choose from the list."})
            if v and not db.get(model, v):
                raise HTTPException(422, {"field": key, "message": "Choose from the list."})
            setattr(r, key, v)
    if r.centre == "production" and r.kind == "piece":
        stage_rule(r, user)
    if b.image_id and b.image_id != r.image_id:
        a = db.get(m.MediaAsset, b.image_id)
        if not a or a.deleted_at or a.category in ("profile", "receipt", "applicant"):
            raise HTTPException(422, {"field": "image_id", "message": "Choose a picture from the library."})
    r.image_id = b.image_id
    if boss and k.get("progress"):
        r.progress = b.progress
    if r.is_public and not public_ok(k, r):
        r.is_public = False


def stage_rule(r: Record, user: User) -> None:
    """A song is approved only with a clear permission, and by another leader than the one who entered it."""
    if r.data.get("stage") not in READY:
        r.data = {x: v for x, v in r.data.items() if x != "approved_by"}
        return
    if r.data.get("rights") not in FREE:
        raise HTTPException(422, {"field": "rights", "message": "Write the permission first. Then the song can be approved."})
    if not r.data.get("approved_by"):
        if r.created_by == user.id and not is_head(user):
            raise HTTPException(422, {"field": "stage", "message": "Another leader must approve this song."})
        r.data = {**r.data, "approved_by": user.full_name}


def public_ok(k: dict, r: Record) -> bool:
    if any(x["key"] == "consent" for x in k["fields"]) and r.data.get("consent") not in AGREED:
        return False
    has_rights = any(x["key"] == "rights" for x in k["fields"])
    return bool(k.get("public")) and r.status in OPEN and (not has_rights or r.data.get("rights") in FREE)


def clash(db: Session, r: Record) -> Record | None:
    """Another accepted booking of the same venue at the same time."""
    if not (r.centre == "venues" and r.kind == "booking" and r.starts_at and r.ends_at):
        return None
    return db.scalar(select(Record).where(Record.centre == "venues", Record.kind == "booking", Record.parent_id == r.parent_id, Record.id != r.id, Record.status.in_(["approved", "running"]), Record.starts_at < r.ends_at, Record.ends_at > r.starts_at).limit(1))


def last_hand(db: Session, r: Record):
    """Who changed the content last. That person cannot approve it."""
    N = m.RecordNote
    return db.scalar(select(N.user_id).where(N.record_id == r.id, N.kind == "edit").order_by(N.created_at.desc()).limit(1))


def ready(db: Session, r: Record) -> None:
    """What must be true before a leader accepts a publication or an edition."""
    if r.centre == "media" and r.kind == "post":
        if r.data.get("people") == "Not asked yet":
            raise HTTPException(422, "Ask the people in the pictures first. Then it can be approved.")
        if any(not x["done"] for x in r.data.get("check", [])):
            raise HTTPException(422, "Tick every point of the check first. Then it can be approved.")
    if r.centre == "magazine" and r.kind == "edition":
        from .outward import stories
        if not stories(db, r):
            raise HTTPException(422, "Accept at least one article first. Then the edition can be approved.")
    if r.centre == "magazine" and r.kind == "story":
        closed(db, r)


def closed(db: Session, r: Record) -> None:
    e = db.get(Record, r.parent_id) if r.parent_id else None
    if e and e.is_public:
        raise HTTPException(422, "This edition is already on the website. Take it off the website first, or choose another edition.")


def tell(db: Session, r: Record, k: dict, user: User) -> None:
    to = [u for u in users_with(db, CENTRES[r.centre]["need"]) if u.id != user.id]
    notify(db, to, f"To decide: {k['one'] if k.get('secret') else r.title}", "", f"/dashboard/centre/{r.centre}?open={r.id}")


def tell_dress(db: Session, r: Record, user: User) -> None:
    """The people of an activity hear what to wear. Nobody sees who wears what."""
    e, dress = db.get(m.Event, r.event_id), db.get(Record, r.parent_id)
    if e and dress and e.starts_at > now():
        notify(db, [u for u in active_members(db, e.family_id, e.section_id) if u.id != user.id], f"What to wear: {e.title}"[:160], f"{dress.title}. {r.data.get('about', '')}"[:300], f"/dashboard/centre/uniform?open={r.id}")


def note(db: Session, r: Record, user: User | None, kind: str, text: str = "", before: dict | None = None) -> None:
    db.add(m.RecordNote(record_id=r.id, user_id=user.id if user else None, kind=kind, text=text, before=before))


STRAIGHT = {"support", "idea", "booking", "repair", "milestone", "game", "proposal"}  # there is no draft: the request goes to the leaders at once


@router.post("/centres/{centre}/records", status_code=201)
def create(centre: str, body: RecordIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    the_centre(centre)
    k, boss = kind_of(centre, body.kind), lead(user, centre)
    if not k or not (boss or k["make"] == "member"):
        raise HTTPException(403, "Your role does not allow this action.")
    rate_limit(db, f"record:{user.id}", 60, 3600)
    r = Record(centre=centre, kind=body.kind, created_by=user.id, data={}, status="draft")
    if k.get("secret") or (body.kind in STRAIGHT and not boss):
        body.send = True
    fill(db, r, k, body, user)
    if body.send:
        r.status = "waiting"
    elif boss and not k.get("second") and (k["make"] == "lead" or body.kind in STRAIGHT):
        r.data = {**r.data, **clean(k, body.data, {}, True, full=True)}
        r.status = "running" if body.kind in ("project", "plan", "goal", "aim", "song", "piece", "personal", "concert", "offer") else "approved"
    if r.status == "approved" and (c := clash(db, r)):
        raise HTTPException(409, {"field": "starts_at", "message": f"This venue is already booked at that time: {c.title}."})
    db.add(r)
    db.flush()
    note(db, r, user, "status", r.status)
    if r.status == "waiting":
        tell(db, r, k, user)
    if k.get("tells") and r.status in OPEN:
        tell_dress(db, r, user)
    audit(db, user, "record.created", "record", r.id, f"{CENTRES[centre]['title']}: {'' if hush(k) else r.title}", request=request)
    db.commit()
    return detail(db, r, user)


def detail(db: Session, r: Record, user: User) -> dict:
    k, boss = kind_of(r.centre, r.kind), lead(user, r.centre)
    N, P, F = m.RecordNote, m.RecordPerson, m.RecordFile
    log = list(db.scalars(select(N).where(N.record_id == r.id).order_by(N.created_at.desc()).limit(100)))
    people = list(db.scalars(select(P).where(P.record_id == r.id).order_by(P.created_at)))
    inside = boss or r.created_by == user.id or any(p.user_id == user.id and p.status == "active" for p in people)
    fs = [x for x in db.scalars(select(F).where(F.record_id == r.id).order_by(F.created_at.desc())) if boss or x.status == "approved" or x.created_by == user.id or (inside and not k.get("apply"))]
    who = names(db, {r.created_by, r.decided_by, *(x.user_id for x in log), *(p.user_id for p in people), *(x.created_by for x in fs)})
    d = out(r, k, who, titles_of(db, [r]), user)
    kids = [x for x in visible(db, r.centre, user) if x.parent_id == r.id]
    programme = [{"title": x.title, "status": x.status} for x in db.scalars(select(m.ProgrammeItem).where(m.ProgrammeItem.event_id == r.event_id).order_by(m.ProgrammeItem.position))] if k.get("programme") and r.event_id else []
    c = clash(db, r) if r.status == "waiting" else None
    from .outward import more
    hidden = set() if boss or r.created_by == user.id else {x["key"] for x in k["fields"] if x["private"]}
    old = lambda b: {**b, "data": {a: v for a, v in b.get("data", {}).items() if a not in hidden}} if b else None  # noqa: E731
    return {**d, **more(db, r, user, boss), "definition": r.kind, "lead": boss, "can_edit": may_edit(db, r, user), "can_decide": boss and (is_head(user) or (r.created_by != user.id or k["make"] != "member" and not k.get("second")) and not (k.get("second") and last_hand(db, r) == user.id) or r.status in OPEN), "can_publish": boss and bool(k.get("public")), "can_add_files": bool(k.get("files")) and inside,
            "decided_by": who.get(r.decided_by, ""), "image": media_by_id(db, r.image_id), "clash": c.title if c else "", "programme": programme, "children": [out(x, kind_of(x.centre, x.kind), {}, {}, user) for x in kids],
            "me": next((p.status for p in people if p.user_id == user.id), ""),
            "people": [{"id": p.id, "user_id": p.user_id, "name": who.get(p.user_id) or p.name, "country": p.country, "role": p.role, "status": p.status} for p in people if p.status == "active" or boss],
            "files": [{"id": x.id, "label": x.label, "voice": x.voice, "status": x.status, "review": x.review, "sound": x.sound, "name": x.file_name, "mime": x.file_mime, "size": x.file_size, "by": who.get(x.created_by, ""), "mine": x.created_by == user.id, "at": x.created_at} for x in fs],
            "log": [{"id": x.id, "kind": x.kind, "text": x.text, "by": who.get(x.user_id, ""), "at": x.created_at, "before": old(x.before) if inside else None} for x in log if inside or x.kind == "status"]}


@router.get("/centres/{centre}/records/{rid}")
def read(centre: str, rid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    return detail(db, find(db, centre, rid, user), user)


@router.put("/centres/{centre}/records/{rid}")
def change(centre: str, rid: UUID, body: RecordIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    r = find(db, centre, rid, user)
    r = db.scalar(select(Record).where(Record.id == r.id).with_for_update().execution_options(populate_existing=True))
    if not may_edit(db, r, user):
        raise HTTPException(403, "Your role does not allow this action.")
    if body.version and body.version != r.version:
        raise HTTPException(409, "Somebody else changed this a moment ago. Close this window, look at the new version, and write your change again.")
    k = kind_of(centre, r.kind)
    before = {"title": r.title, "data": r.data, "version": r.version}
    old_status = r.status
    fill(db, r, k, body, user)
    if body.send and r.status in ("draft", "returned"):
        r.status = "waiting"
        tell(db, r, k, user)
    if r.status in ("approved", "running") and (c := clash(db, r)):
        raise HTTPException(409, {"field": "starts_at", "message": f"This venue is already booked at that time: {c.title}."})
    if r.data != before["data"] or r.title != before["title"]:
        r.version += 1
        note(db, r, user, "edit", f"{before['version']}", before)
        # What a second leader approved cannot change in silence: it goes back to be read again.
        core = lambda d: {x["key"]: d.get(x["key"]) for x in k["fields"] if not x["after"]}  # noqa: E731
        if k.get("second") and r.status in OPEN and not is_head(user) and (r.title != before["title"] or core(r.data) != core(before["data"])):
            r.status, r.is_public, r.decided_by = "waiting", False, None
            tell(db, r, k, user)
    if r.status != old_status:
        note(db, r, user, "status", r.status)
    audit(db, user, "record.updated", "record", r.id, "" if hush(k) else r.title, request=request)
    db.commit()
    return detail(db, r, user)


class TickIn(In):
    key: str
    index: int = Field(ge=0, le=80)
    label: str = Field(max_length=200)
    done: bool


@router.post("/centres/{centre}/records/{rid}/tick")
def tick(centre: str, rid: UUID, body: TickIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """One step of a checklist. Everybody who works on it may tick."""
    r = find(db, centre, rid, user)
    r = db.scalar(select(Record).where(Record.id == r.id).with_for_update().execution_options(populate_existing=True))
    if not (may_edit(db, r, user) or works_on(db, r, user)):
        raise HTTPException(403, "Your role does not allow this action.")
    steps = [dict(x) for x in r.data.get(body.key, []) if isinstance(x, dict)]
    if body.index >= len(steps) or steps[body.index]["label"] != body.label:
        raise HTTPException(409, "This list was changed. Refresh the page.")
    steps[body.index]["done"] = body.done
    r.data = {**r.data, body.key: steps}
    db.commit()
    return detail(db, r, user)


class StageIn(In):
    stage: str


@router.post("/centres/production/records/{rid}/stage")
def next_stage(rid: UUID, body: StageIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """Moves a song one or more steps on the board. The rules about permission and approval stay the same."""
    r = find(db, "production", rid, user)
    r = db.scalar(select(Record).where(Record.id == r.id).with_for_update().execution_options(populate_existing=True))
    if r.kind != "piece" or not lead(user, "production"):
        raise HTTPException(403, "Your role does not allow this action.")
    if body.stage not in STAGES:
        raise HTTPException(422, "Choose from the list.")
    r.data = {**r.data, "stage": body.stage}
    stage_rule(r, user)
    r.version += 1
    note(db, r, user, "note", body.stage)
    audit(db, user, "record.updated", "record", r.id, f"{r.title}: {body.stage}", request=request)
    db.commit()
    return {"ok": True}


class StateIn(In):
    status: str
    note: str = Field(default="", max_length=1000)
    is_public: bool | None = None


@router.post("/centres/{centre}/records/{rid}/status")
def state(centre: str, rid: UUID, body: StateIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    r = find(db, centre, rid, user)
    r = db.scalar(select(Record).where(Record.id == r.id).with_for_update().execution_options(populate_existing=True))
    k, boss, old = kind_of(centre, r.kind), lead(user, centre), r.status
    if body.status not in STATUS:
        raise HTTPException(422, "Choose from the list.")
    if not boss:
        if r.created_by != user.id or (old, body.status) not in {("draft", "waiting"), ("returned", "waiting"), ("waiting", "draft"), ("draft", "stopped"), ("waiting", "stopped"), ("returned", "stopped"), ("approved", "stopped")}:
            raise HTTPException(403, "Your role does not allow this action.")
    elif (r.created_by == user.id or k.get("second") and last_hand(db, r) == user.id) and (k["make"] == "member" or k.get("second")) and body.status in OPEN and old not in OPEN and not is_head(user):
        raise HTTPException(403, "Another leader must decide about your own proposal.")
    if body.status == "returned" and not body.note:
        raise HTTPException(422, {"field": "note", "message": "Write a short reason. The other person will see it."})
    if body.status in ("waiting", *OPEN):
        r.data = clean(k, r.data, r.data, True, full=True)
    if body.status in OPEN and old not in OPEN:
        ready(db, r)
    r.status = body.status
    if body.status in ("approved", "running") and (c := clash(db, r)):
        raise HTTPException(409, f"This venue is already booked at that time: {c.title}.")
    if body.is_public is not None and boss:
        if body.is_public and not public_ok(k, r):
            raise HTTPException(409, "It can be public only after it is accepted, and when the rights and the person allow it.")
        if body.is_public and not r.is_public and r.kind == "partner":
            emit(db, "partner.published", {"id": str(r.id), "name": r.title, "country": r.data.get("country", ""), "city": r.data.get("city", "")})
        r.is_public = body.is_public
    if r.status not in OPEN:
        r.is_public = False
        if r.centre == "media":
            for n in db.scalars(select(m.NewsPost).where(m.NewsPost.record_id == r.id)):
                n.is_published = False
    if boss and body.status != old:
        r.decided_by = user.id
        if body.status == "done" and k.get("progress"):
            r.progress = 100
    if body.status != old:
        note(db, r, user, "status", r.status)
        if body.status == "waiting":
            tell(db, r, k, user)
        elif r.created_by and r.created_by != user.id and (u := db.get(User, r.created_by)):
            notify(db, [u], f"Answer of the leaders: {k['one'] if k.get('secret') else r.title}"[:160], body.note, f"/dashboard/centre/{centre}?open={r.id}")
    if body.note:
        note(db, r, user, "note", body.note)
    audit(db, user, "record.status", "record", r.id, f"{'' if hush(k) else r.title}: {STATUS[r.status]}{', public' if r.is_public else ''}", before={"status": old}, after={"status": r.status}, request=request)
    db.commit()
    return detail(db, r, user)


@router.delete("/centres/{centre}/records/{rid}")
def remove(centre: str, rid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """Only something that was never accepted, or that was stopped. Everything else keeps its history."""
    r = find(db, centre, rid, user)
    if not (lead(user, centre) or r.created_by == user.id) or r.status not in ("draft", "stopped", "returned"):
        raise HTTPException(409, "Stop it first. Then it can be deleted.")
    if db.scalar(select(Record.id).where(Record.parent_id == r.id).limit(1)):
        raise HTTPException(409, "Other entries belong to this one. It cannot be deleted.")
    for x in db.scalars(select(m.RecordFile).where(m.RecordFile.record_id == r.id)):
        files.discard(x.file_backend, x.file_key)
    audit(db, user, "record.deleted", "record", r.id, "" if hush(kind_of(centre, r.kind)) else r.title, request=request)
    db.delete(r)
    db.commit()
    return {"ok": True}


class NoteIn(In):
    text: str = Field(min_length=1, max_length=3000)


@router.post("/centres/{centre}/records/{rid}/notes")
def comment(centre: str, rid: UUID, body: NoteIn, user: User = Depends(member), db: Session = Depends(get_db)):
    r = find(db, centre, rid, user)
    if not (lead(user, centre) or r.created_by == user.id or works_on(db, r, user)):
        raise HTTPException(403, "Only the people who work on it can write here.")
    rate_limit(db, f"recordnote:{user.id}", 60, 3600)
    note(db, r, user, "note", body.text)
    db.commit()
    return detail(db, r, user)


# ---------------------------------------------------------------- people
class PersonIn(In):
    user_id: UUID | None = None
    name: str = Field(default="", max_length=120)
    country: str = Field(default="", max_length=80)
    role: str = Field(default="", max_length=120)


@router.get("/centres/{centre}/people")
def choose(centre: str, user: User = Depends(member), db: Session = Depends(get_db)):
    from ...services.notify import active_members
    the_centre(centre)
    return [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else ""} for u in sorted(active_members(db), key=lambda u: u.full_name)]


@router.post("/centres/{centre}/records/{rid}/people")
def add_person(centre: str, rid: UUID, body: PersonIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """A leader adds somebody. A member adds only himself or herself: as a helper, or as an applicant."""
    r = find(db, centre, rid, user)
    k, boss = kind_of(centre, r.kind), lead(user, centre) or (r.created_by == user.id and kind_of(centre, r.kind).get("edit") == "people")
    if not k.get("people"):
        raise HTTPException(409, "This is not possible here.")
    P, me = m.RecordPerson, body.user_id in (None, user.id) and not body.name
    if not boss and not (me and (k.get("apply") or k.get("join")) and r.status in ("approved", "running")):
        raise HTTPException(403, "Your role does not allow this action.")
    uid = user.id if me else body.user_id
    if uid and not db.get(User, uid):
        raise HTTPException(422, {"field": "user_id", "message": "Choose a person from the list."})
    if not uid and not body.name:
        raise HTTPException(422, {"field": "name", "message": "Write the name."})
    p = db.scalar(select(P).where(P.record_id == r.id, P.user_id == uid)) if uid else None
    status = "active" if boss or k.get("join") else "asked"
    if p:
        if p.status == "declined" and not boss:
            raise HTTPException(409, "A leader has already answered. Please speak with the leader.")
        p.role, p.status = body.role or p.role, "active" if p.status == "active" else status
    else:
        db.add(P(record_id=r.id, user_id=uid, name="" if uid else body.name, country=body.country, role=body.role, status=status))
    note(db, r, user, "person", names(db, [uid]).get(uid, body.name))
    if status == "asked":
        tell(db, r, k, user)
    elif uid and uid != user.id:
        notify(db, [db.get(User, uid)], f"You take part: {r.title}"[:160], body.role, f"/dashboard/centre/{centre}?open={r.id}")
    db.commit()
    return detail(db, r, user)


class AnswerIn(In):
    status: str = Field(pattern="^(active|declined|remove)$")


@router.post("/centres/{centre}/records/{rid}/people/{pid}")
def answer_person(centre: str, rid: UUID, pid: UUID, body: AnswerIn, user: User = Depends(member), db: Session = Depends(get_db)):
    r, p = find(db, centre, rid, user), db.get(m.RecordPerson, pid)
    if not p or p.record_id != r.id:
        raise HTTPException(404, "This entry was not found.")
    if not lead(user, centre) and not (body.status == "remove" and p.user_id == user.id) and not (r.created_by == user.id and kind_of(centre, r.kind).get("edit") == "people"):
        raise HTTPException(403, "Your role does not allow this action.")
    if body.status == "remove":
        db.delete(p)
    else:
        p.status = body.status
        if p.user_id and p.user_id != user.id:
            notify(db, [db.get(User, p.user_id)], f"Answer of the leaders: {r.title}"[:160], "", f"/dashboard/centre/{centre}?open={r.id}")
    db.commit()
    return detail(db, r, user)


# ---------------------------------------------------------------- files and recordings
def sniff(d: bytes):
    return files.sniff_document(d) or sniff_sound(d) or (("audio/webm", "webm") if d[:4] == b"\x1aE\xdf\xa3" else None)


class Sound(BaseModel):
    """Measured by the browser. It helps a person to listen, it does not judge."""
    seconds: float = Field(ge=0, le=7200)
    peak: float = Field(ge=-120, le=6)
    loud: float = Field(ge=-120, le=6)
    floor: float = Field(ge=-120, le=6)
    clipped: int = Field(ge=0, le=10**9)
    wave: list[float] = Field(max_length=240)


@router.post("/centres/{centre}/records/{rid}/files", status_code=201)
def add_file(centre: str, rid: UUID, file: UploadFile = File(), label: str = Form("", max_length=160), voice: str = Form("", pattern="^(|Soprano|Alto|Tenor|Bass|All)$"), sound: str = Form("", max_length=6000), user: User = Depends(member), db: Session = Depends(get_db)):
    r = find(db, centre, rid, user)
    k, boss = kind_of(centre, r.kind), lead(user, centre)
    if not k.get("files") or not (boss or r.created_by == user.id or works_on(db, r, user)):
        raise HTTPException(403, "Only the people who work on it can add files.")
    rate_limit(db, f"recordfile:{user.id}", 40, 3600)
    measured = None
    if sound:
        try:
            measured = Sound.model_validate_json(sound).model_dump()
        except ValidationError:
            measured = None
    saved = files.store(file, "centres", sniff, "Upload a PDF, a picture, an Office file or a recording (MP3, M4A, OGG, WAV or WebM).")
    x = m.RecordFile(record_id=r.id, label=label.strip() or saved["file_name"], voice=voice, sound=measured if saved["file_mime"].startswith("audio/") else None, status="approved" if boss and not saved["file_mime"].startswith("audio/") else "waiting", created_by=user.id, **saved)
    db.add(x)
    note(db, r, user, "file", x.label)
    if x.status == "waiting" and not boss:
        tell(db, r, k, user)
    db.commit()
    return detail(db, r, user)


def a_file(db: Session, r: Record, fid: UUID) -> m.RecordFile:
    x = db.get(m.RecordFile, fid)
    if not x or x.record_id != r.id:
        raise HTTPException(404, "There is no file here.")
    return x


@router.get("/centres/{centre}/records/{rid}/files/{fid}")
def open_file(centre: str, rid: UUID, fid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    r = find(db, centre, rid, user)
    a_file(db, r, fid)
    if str(fid) not in {str(x["id"]) for x in detail(db, r, user)["files"]}:
        raise HTTPException(404, "There is no file here.")
    return files.send_file(a_file(db, r, fid), request)


class ReviewIn(In):
    status: str = Field(pattern="^(approved|again|waiting)$")
    review: str = Field(default="", max_length=500)


@router.post("/centres/{centre}/records/{rid}/files/{fid}")
def review_file(centre: str, rid: UUID, fid: UUID, body: ReviewIn, user: User = Depends(member), db: Session = Depends(get_db)):
    r = find(db, centre, rid, user)
    x = a_file(db, r, fid)
    if not lead(user, centre):
        raise HTTPException(403, "Your role does not allow this action.")
    x.status, x.review = body.status, body.review
    if x.created_by and x.created_by != user.id:
        notify(db, [db.get(User, x.created_by)], f"Your file was checked: {x.label}"[:160], body.review, f"/dashboard/centre/{centre}?open={r.id}")
    db.commit()
    return detail(db, r, user)


@router.delete("/centres/{centre}/records/{rid}/files/{fid}")
def drop_file(centre: str, rid: UUID, fid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    r = find(db, centre, rid, user)
    x = a_file(db, r, fid)
    if not (lead(user, centre) or (x.created_by == user.id and x.status != "approved")):
        raise HTTPException(403, "Your role does not allow this action.")
    db.delete(x)
    db.commit()
    files.discard(x.file_backend, x.file_key)
    return detail(db, r, user)


# ---------------------------------------------------------------- the website
def public_out(db: Session, r: Record, titles: dict) -> dict:
    k = kind_of(r.centre, r.kind)
    d = out(r, k, {}, titles)
    inner = ("steps", "guide", "needs", "verified", "translator", "consent") if r.kind != "project" else ("steps",)
    inner = {*inner, *(x["key"] for x in k["fields"] if x["inside"])}
    e = db.get(m.Event, r.event_id) if r.event_id and r.centre == "signature" else None
    seen = e if e and e.audience == "public" and e.status in ("published", "cancelled") else None
    return {**{x: d[x] for x in ("id", "kind", "title", "status", "starts_at", "ends_at", "parent", "event", "song")}, "event_page": {"id": e.id, "starts_at": e.starts_at, "venue": e.venue, "cancelled": e.status == "cancelled"} if seen else None, "data": {a: b for a, b in d["data"].items() if a not in inner}, "image": media_by_id(db, r.image_id)}


@router.get("/site/centres/{centre}")
def site_list(centre: str, db: Session = Depends(get_db)):
    c = the_centre(centre)
    if not c.get("public"):
        raise HTTPException(404, "This page does not exist.")
    rows = [r for r in db.scalars(select(Record).where(Record.centre == centre, Record.is_public, Record.status.in_(OPEN)).order_by(Record.starts_at.desc().nulls_last(), Record.title).limit(300)) if public_ok(kind_of(centre, r.kind), r)]
    titles = titles_of(db, rows)
    form = next(({"kind": code, "title": k["form"], "fields": k["fields"]} for code, k in c["kinds"].items() if k["make"] == "guest"), None)
    return {"title": c["title"], "about": c["about"], "map": c.get("map", False), "browse": c.get("browse", []), "form": form, "fields": {code: [x for x in k["fields"] if not x["private"] and not x["inside"]] for code, k in c["kinds"].items() if k.get("public")}, "items": [public_out(db, r, titles) for r in rows]}


class GuestIn(In):
    title: str = Field(min_length=2, max_length=200)
    data: dict
    website_url: str = Field(default="", max_length=200)  # a trap: people do not see this field


@router.post("/site/centres/{centre}/ask", status_code=201)
def guest(centre: str, body: GuestIn, request: Request, db: Session = Depends(get_db)):
    c = the_centre(centre)
    code, k = next(((a, b) for a, b in c["kinds"].items() if b["make"] == "guest"), (None, None))
    if not k:
        raise HTTPException(404, "This page does not exist.")
    rate_limit(db, f"ask:{client_ip(request)}", 5, 3600)
    if body.website_url:
        return {"ok": True}
    data = clean(k, body.data, {}, False, full=True)
    try:
        TypeAdapter(EmailStr).validate_python(data.get("email", ""))
    except ValidationError:
        raise HTTPException(422, {"field": "email", "message": "Enter a valid email address."})
    r = Record(centre=centre, kind=code, title=body.title, data=data, status="waiting")
    db.add(r)
    db.flush()
    note(db, r, None, "status", "waiting")
    notify(db, users_with(db, c["need"]), f"To decide: {r.title}"[:160], "", f"/dashboard/centre/{centre}?open={r.id}")
    db.commit()
    return {"ok": True}
