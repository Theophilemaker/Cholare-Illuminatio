"""What the choir shows to the world: publications, the magazine, the signature concert, exchanges, sponsors and the approved numbers.
The work itself lives in the centres (services/centres.py). Here are only the facts, the paper and the website around it."""
import io
from datetime import date, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, is_head, member, now, permissions_of, require
from ...models import Record, User
from ...services.centres import AGREED, OPEN, PIPE, kind_of
from ...services.hooks import emit
from ...services.notify import notify, users_with
from ...services.site import local_now, media_by_id

router = APIRouter(tags=["Media, partners and public numbers"])
R, E = Record, m.Event
CONCERTS = ["concert", "mass", "competition"]


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def ticks(r: Record) -> list[dict]:
    return [x for v in r.data.values() if isinstance(v, list) for x in v if isinstance(x, dict)]


def received(db: Session, ids=None) -> dict:
    """Approved income of Finance, for each agreement."""
    F = m.FinanceEntry
    q = select(F.sponsor_id, func.sum(F.amount)).where(F.sponsor_id.is_not(None), F.status == "approved", F.kind == "income").group_by(F.sponsor_id)
    return {i: float(n) for i, n in db.execute(q if ids is None else q.where(F.sponsor_id.in_(ids)))}


def posts(db: Session, ids) -> dict:
    N = m.NewsPost
    return {n.record_id: n for n in db.scalars(select(N).where(N.record_id.in_(ids), N.is_published))} if ids else {}


def stories(db: Session, edition: Record) -> list[Record]:
    """Accepted articles, in the order of the edition. Without the yes of the person, a story stays out."""
    rows = db.scalars(select(R).where(R.parent_id == edition.id, R.kind == "story", R.status.in_(OPEN)).order_by(R.created_at))
    return sorted((r for r in rows if r.data.get("consent") in AGREED), key=lambda r: r.data.get("place") or 999)


# ---------------------------------------------------------------- cards and panels of the centres
def cards(db: Session, centre: str, rows, is_, card, soon) -> list[dict]:
    t, today = now(), local_now(db).date()
    match centre:
        case "exchange":
            x, visits = is_("exchange", *OPEN), ("Choir visit", "International event")
            return [card("Accepted partner choirs", db.scalar(select(func.count()).select_from(R).where(R.centre == "network", R.kind == "partner", R.status.in_(OPEN)))), card("Active exchanges", len(is_("exchange", "approved", "running")), "exchange", "running"), card("Coming visits", sum(r.data.get("type") in visits for r in soon(x))),
                    card("Waiting for a decision", len(is_("exchange", "waiting")), "exchange", "waiting"), card("Joint performances", sum(r.data.get("type") == "Joint performance" for r in x)), card("Completed exchanges", len(is_("exchange", "done")), "exchange", "done")]
        case "signature":
            open_ = is_("concert", "approved", "running")
            g = [r for r in is_("guest", *OPEN) if r.parent_id in {x.id for x in open_}]
            return [card("Concerts in preparation", len(open_), "concert", "running"), card("Confirmed guest performers", sum(r.data.get("reply") == "Confirmed" for r in g), "guest"), card("Open tasks", sum(not x["done"] for r in open_ for x in ticks(r))), card("Concerts so far", len(is_("concert", "done")), "concert", "done")]
        case "media":
            live = {k: n for k, n in posts(db, [r.id for r in is_("post")]).items()}
            ok = is_("post", "approved", "running")
            return [card("On the website now", sum((n.published_on or today) <= today for n in live.values())), card("Drafts", len(is_("post", "draft", "returned")), "post", "draft"), card("Waiting for approval", len(is_("post", "waiting")), "post", "waiting"), card("Approved, not yet published", sum(r.id not in live for r in ok), "post", "approved"),
                    card("Planned for later", sum((n.published_on or today) > today for n in live.values())), card("In the archive", len(is_("post", "done")), "post", "done")]
        case "magazine":
            return [card("Published editions", sum(r.is_public for r in is_("edition", *OPEN)), "edition"), card("Editions in work", len(is_("edition", "draft", "returned", "waiting")), "edition"), card("Articles to read", len(is_("story", "waiting")), "story", "waiting"), card("Accepted articles", len(is_("story", *OPEN)), "story", "approved"),
                    card("Waiting for the yes of the person", sum(r.data.get("consent") not in AGREED for r in is_("story", "waiting", *OPEN))), card("Milestones in the history", db.scalar(select(func.count()).select_from(m.HistoryEntry).where(m.HistoryEntry.is_published)))]
        case _:
            a = is_("agreement", "approved", "running")
            live = [r for r in a if not r.ends_at or r.ends_at >= t]
            return [card("Active sponsors", len({r.parent_id for r in live})), card("Open offers", sum(r.data.get("stage") not in PIPE[4:] for r in is_("offer", "approved", "running")), "offer"), card("Active agreements", len(live), "agreement", "approved"), card("Waiting for approval", len(is_("agreement", "waiting")), "agreement", "waiting"),
                    card("Agreements that end in 90 days", sum(bool(r.ends_at and t <= r.ends_at <= t + timedelta(days=90)) for r in a)), card("Requests to answer", len(is_("request", "waiting")), "request", "waiting")]


def concert_state(db: Session, r: Record, user: User) -> dict:
    """How ready the concert is. Each line comes from the page where the work is done."""
    e, P = db.get(E, r.event_id) if r.event_id else None, m.ProgrammeItem
    songs = list(db.scalars(select(P.status).where(P.event_id == r.event_id))) if e else []
    side = lambda centre, kind: list(db.scalars(select(R).where(R.event_id == r.event_id, R.centre == centre, R.kind == kind, R.status.in_(OPEN)))) if e else []  # noqa: E731
    guests = [x.data.get("reply") for x in db.scalars(select(R).where(R.parent_id == r.id, R.kind == "guest", R.status.in_(OPEN)))]
    plan = [x for p in side("concerts", "plan") for x in ticks(p)]
    steps, V = ticks(r), m.EventRegistration
    line = lambda label, done, total, url: {"label": label, "done": done, "total": total, "url": url}  # noqa: E731
    lines = [line("Preparation", sum(x["done"] for x in steps), len(steps), ""), line("Songs that are ready", sum(s in ("rehearsal", "approved") for s in songs), len(songs), "/dashboard/programmes"),
             line("Guest performers", guests.count("Confirmed"), len(guests), ""), line("Sound and stage", sum(x["done"] for x in plan), len(plan), "/dashboard/centre/concerts"),
             line("Venue", min(1, len(side("venues", "booking"))), 1, "/dashboard/centre/venues"), line("Publicity", len(posts(db, [x.id for x in side("media", "post")])), max(1, len(side("media", "post"))), "/dashboard/centre/media")]
    if "sponsors.manage" in permissions_of(user):
        n = len(side("sponsors", "agreement"))
        lines.append(line("Agreements with sponsors", n, max(n, 1), "/dashboard/centre/sponsors"))
    voices = db.scalar(select(func.count()).select_from(E).where(E.kind == "rehearsal", E.status == "published", E.starts_at > now(), E.starts_at < e.starts_at)) if e else 0
    return {"id": r.id, "title": r.title, "theme": r.data.get("theme", ""), "image": media_by_id(db, r.image_id), "event_id": r.event_id, "starts_at": e.starts_at if e else None, "venue": e.venue if e else "", "cancelled": bool(e and e.status == "cancelled"),
            "days": (e.starts_at.astimezone(local_now(db).tzinfo).date() - local_now(db).date()).days if e else None, "lines": lines, "rehearsals": voices,
            "registered": db.scalar(select(func.count()).select_from(V).where(V.event_id == e.id)) if e else 0}


def facts(db: Session, centre: str, rows: list[Record], boss: bool, user: User) -> dict | None:
    t, today = now(), local_now(db).date()
    if centre == "exchange":
        return {"requests": db.scalar(select(func.count()).select_from(R).where(R.centre == "network", R.kind == "request", R.status == "waiting"))} if boss else None
    if centre == "signature":
        open_ = [r for r in rows if r.kind == "concert" and r.status in ("approved", "running")]
        dates = dict(db.execute(select(E.id, E.starts_at).where(E.id.in_({r.event_id for r in open_} - {None}))).all()) if open_ else {}
        r = min((r for r in open_ if dates.get(r.event_id) and dates[r.event_id] > t - timedelta(days=30)), key=lambda r: dates[r.event_id], default=None)
        return {"concert": concert_state(db, r, user) if r else None}
    if centre == "media":
        mine = [r for r in rows if r.kind == "post"]
        live = posts(db, [r.id for r in mine])
        day = lambda r: live[r.id].published_on if r.id in live else r.starts_at.astimezone(local_now(db).tzinfo).date() if r.starts_at else None  # noqa: E731
        plan = [{"id": r.id, "title": r.title, "type": r.data.get("type", ""), "on": day(r), "state": "live" if r.id in live and day(r) <= today else "planned" if r.id in live else r.status} for r in mine if r.status not in ("stopped", "done") and day(r)]
        d = {"calendar": sorted((x for x in plan if today - timedelta(days=31) <= x["on"] <= today + timedelta(days=62)), key=lambda x: x["on"])}
        if boss:
            told = {r.event_id for r in mine if r.status != "stopped"}
            soon = db.execute(select(E.id, E.title, E.starts_at).where(E.starts_at > t, E.starts_at < t + timedelta(days=45), E.status == "published", E.audience == "public", E.kind != "rehearsal").order_by(E.starts_at).limit(12)).all()
            G, V, N = m.GuestbookEntry, m.EventRegistration, m.NewsletterSubscriber
            month, n = t - timedelta(days=30), lambda M, *w: db.scalar(select(func.count()).select_from(M).where(*w))  # noqa: E731
            shared = [r for r in mine if r.updated_at > t - timedelta(days=90)]
            d |= {"quiet": [{"id": a, "title": b, "starts_at": c} for a, b, c in soon if a not in told][:5],
                  "reach": [["Newsletter readers", n(N)], ["New newsletter readers in 30 days", n(N, N.created_at > month)], ["Registrations for activities in 30 days", n(V, V.created_at > month)], ["Guestbook entries in 30 days", n(G, G.created_at > month)],
                            ["Views written down in 90 days", sum(r.data.get("seen") or 0 for r in shared)], ["Reactions written down in 90 days", sum(r.data.get("likes") or 0 for r in shared)]],
                  "templates": sum(1 for r in db.scalars(select(R).where(R.centre == "brand", R.kind == "asset", R.status.in_(OPEN))) if "template" in r.data.get("type", "")),
                  "pictures": db.scalar(select(func.count()).select_from(m.MediaAsset).where(m.MediaAsset.in_gallery, m.MediaAsset.deleted_at.is_(None)))}
        return d
    if centre == "magazine":
        out = []
        for r in [r for r in rows if r.kind == "edition" and r.status != "stopped"][:12]:
            mine = [x for x in rows if x.parent_id == r.id and x.kind == "story"]
            out.append({"id": r.id, "title": r.title, "year": r.data.get("year"), "status": r.status, "public": r.is_public, "until": r.ends_at, "image_id": r.image_id, "in": len(stories(db, r)), "waiting": sum(x.status == "waiting" for x in mine), "no_yes": sum(x.status in OPEN and x.data.get("consent") not in AGREED for x in mine)})
        return {"editions": out}
    if not boss:
        return None
    offers = [r for r in rows if r.kind == "offer" and r.status in ("approved", "running")]
    who = {r.id: r.title for r in rows if r.kind == "sponsor"}
    deals = [r for r in rows if r.kind == "agreement" and r.status in ("approved", "running")]
    d = {"pipe": [{"name": s, "items": [{"id": r.id, "title": r.title, "who": who.get(r.parent_id, ""), "until": r.ends_at} for r in offers if r.data.get("stage") == s]} for s in PIPE],
         "renew": [{"id": r.id, "title": r.title, "who": who.get(r.parent_id, ""), "until": r.ends_at, "late": r.ends_at < t} for r in sorted((r for r in deals if r.ends_at and r.ends_at < t + timedelta(days=90)), key=lambda r: r.ends_at)],
         "promises": [{"id": r.id, "who": who.get(r.parent_id, ""), "label": x["label"]} for r in deals for x in r.data.get("promises", []) if not x["done"]][:10]}
    if "finance.view" in permissions_of(user):
        got = received(db, [r.id for r in deals])
        money = [r for r in deals if r.data.get("amount")]
        d["money"] = {"promised": sum(r.data["amount"] for r in money), "received": sum(got.values()), "rows": [{"id": r.id, "title": r.title, "who": who.get(r.parent_id, ""), "promised": r.data.get("amount") or 0, "received": got.get(r.id, 0)} for r in deals if r.data.get("amount") or got.get(r.id)]}
    return d


# where the work for a concert, a partner or a sponsor is found: (centre, kind, tab)
SIDE = {("signature", "concert"): [("venues", "booking", "Venue"), ("concerts", "plan", "Sound and stage"), ("sponsors", "agreement", "Sponsors"), ("media", "post", "Media")], ("network", "partner"): [("exchange", "exchange", "")]}


def more(db: Session, r: Record, user: User, boss: bool) -> dict:
    """What other pages of CIMS know about this entry, as far as this person may read it."""
    from .centres import readable
    d: dict = {"linked": []}
    for centre, kind, tab in SIDE.get((r.centre, r.kind), []):
        where = R.parent_id == r.id if r.centre == "network" else R.event_id == r.event_id
        if r.centre == "network" or r.event_id:
            d["linked"] += [{"id": x.id, "centre": centre, "title": x.title, "one": kind_of(centre, kind)["one"], "status": x.status, "tab": tab} for x in db.scalars(select(R).where(where, R.centre == centre, R.kind == kind, R.status != "stopped").order_by(R.created_at)) if readable(db, x, user)]
    if (r.centre, r.kind) == ("signature", "concert"):
        d["state"] = concert_state(db, r, user)
    if (r.centre, r.kind) == ("sponsors", "agreement") and "finance.view" in permissions_of(user):
        d["received"] = received(db, [r.id]).get(r.id, 0)
    if (r.centre, r.kind) == ("media", "post"):
        n = db.scalar(select(m.NewsPost).where(m.NewsPost.record_id == r.id))
        d["news"] = {"slug": n.slug, "on": n.published_on, "live": n.is_published, "changed": (n.title, n.body) != (r.title[:160], text_of(r))} if n else None
        d["can_send"] = boss and r.status in OPEN and r.data.get("type") != "Social media post"
    return d


# ---------------------------------------------------------------- from the Media Centre to the website
def text_of(r: Record) -> str:
    return "\n\n".join(x for x in (r.data.get("about", ""), r.data.get("video", "")) if x)


class SendIn(In):
    on: date | None = None  # the day when visitors see it. Empty = today
    take_off: bool = False


@router.post("/centres/media/records/{rid}/publish")
def publish(rid: UUID, body: SendIn, request: Request, user: User = Depends(require("news.manage")), db: Session = Depends(get_db)):
    """An approved publication becomes an article of the website, today or on a later day. A picture goes with it only when the people agreed."""
    from ...core.config import get_settings
    from .centres import detail, find
    from .resources import address
    r = find(db, "media", rid, user)
    if r.kind != "post":
        raise HTTPException(404, "This entry was not found.")
    N, today = m.NewsPost, local_now(db).date()
    n = db.scalar(select(N).where(N.record_id == r.id).with_for_update())
    if body.take_off:
        if n:
            n.is_published = False
        audit(db, user, "news.unpublished", "record", r.id, r.title, request=request)
        db.commit()
        return detail(db, r, user)
    if r.status not in OPEN:
        raise HTTPException(409, "Another leader must approve it first.")
    if r.data.get("type") == "Social media post":
        raise HTTPException(409, "This text is for social media. Copy it there, and mark it as completed.")
    if r.data.get("people") == "Not asked yet":
        raise HTTPException(422, "Ask the people in the pictures first. Then it can be approved.")
    on = body.on or today
    if not today - timedelta(days=366) <= on <= today + timedelta(days=366):
        raise HTTPException(422, {"field": "on", "message": "Check the date."})
    new = n is None or not n.is_published
    if n is None:
        n = N(slug=address(db, N, r.title), record_id=r.id)
        db.add(n)
    kind = {"Announcement": "announcement", "Member achievement": "achievement"}.get(r.data.get("type"), "news")
    n.title, n.kind, n.summary, n.body, n.image_id = r.title[:160], kind, (r.data.get("summary") or r.data["about"].split("\n")[0])[:400], text_of(r), r.image_id
    n.audience, n.is_published, n.published_on = "members" if r.data.get("audience") == "Members" else "public", True, on
    db.flush()
    if new and on <= today and n.audience == "public":
        emit(db, "news.published", {"id": str(n.id), "title": n.title, "summary": n.summary, "url": f"{get_settings().app_url}/news/{n.slug}"})
    audit(db, user, "news.published", "record", r.id, f"{r.title}, {on}", request=request)
    db.commit()
    return detail(db, r, user)


# ---------------------------------------------------------------- the magazine
def edition_out(db: Session, r: Record) -> dict:
    """Everything of one edition that a reader sees. Names of the people who worked on it stay in the thanks, if the leaders wrote them there."""
    year, H = r.data.get("year"), m.HistoryEntry
    past = list(db.scalars(select(H).where(H.is_published, func.extract("year", H.happened_on) == year).order_by(H.happened_on))) if year and r.data.get("timeline") != "No" else []
    return {"id": r.id, "title": r.title, "type": r.data.get("type", ""), "year": year, "theme": r.data.get("theme", ""), "about": r.data.get("about", ""), "thanks": r.data.get("thanks", ""), "image": media_by_id(db, r.image_id), "at": r.ends_at or r.updated_at,
            "stories": [{"id": x.id, "type": x.data.get("type", ""), "title": x.title, "writer": x.data.get("writer", ""), "about": x.data.get("about", ""), "source": x.data.get("source", ""), "image": media_by_id(db, x.image_id)} for x in stories(db, r)],
            "timeline": [{"on": h.happened_on, "title": h.title} for h in past]}


def the_edition(db: Session, rid: UUID) -> Record:
    r = db.get(R, rid)
    if not r or (r.centre, r.kind) != ("magazine", "edition") or not r.is_public or r.status not in OPEN:
        raise HTTPException(404, "This entry was not found.")
    return r


@router.get("/site/publications/{rid}")
def read_edition(rid: UUID, db: Session = Depends(get_db)):
    return edition_out(db, the_edition(db, rid))


def big_picture(db: Session, pic: dict | None, wide: float, high: float):
    """A picture on paper, in its own shape."""
    from PIL import Image as Pil
    from reportlab.platypus import Image

    from ...services.storage import get_storage
    a = db.get(m.MediaAsset, pic["id"]) if pic else None
    if not a or a.deleted_at:
        return None
    try:
        w = next((x for x in sorted(a.widths) if x >= 900), max(a.widths))
        with Pil.open(io.BytesIO(get_storage(a.storage_backend).get(f"{a.storage_key}/{w}.webp"))) as i:
            i, b = i.convert("RGB"), io.BytesIO()
            i.save(b, "JPEG", quality=82)
            k = min(wide / i.width, high / i.height)
            return Image(io.BytesIO(b.getvalue()), i.width * k, i.height * k)
    except Exception:  # a missing picture must not stop the paper
        return None


def edition_pdf(db: Session, r: Record, lang: str):
    from reportlab.lib.colors import HexColor
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.units import mm
    from reportlab.platypus import CondPageBreak, PageBreak, Spacer

    from ...services import pdf
    lang = lang if lang in ("en", "fr", "rw", "sw") else "en"
    say, d, W = lambda s: pdf.say(lang, s), edition_out(db, r), 182 * mm  # noqa: E731
    big, mid = pdf.style(27, True, alignment=TA_CENTER, spaceAfter=8), pdf.style(13, color=HexColor("#8A5A00"), alignment=TA_CENTER, spaceAfter=6)
    body, small = pdf.style(10.5, spaceAfter=7), pdf.style(9, color=pdf.MUTED, spaceAfter=6)
    paras = lambda s: [pdf.text(p.strip().replace("**", "").lstrip("# "), body) for p in s.split("\n\n") if p.strip()]  # noqa: E731
    cover = big_picture(db, d["image"], W, 130 * mm)
    story = [Spacer(1, 12 * mm if cover else 60 * mm), *([cover, Spacer(1, 10 * mm)] if cover else []), pdf.text(d["title"], big), pdf.text(d["theme"], mid), pdf.text(f"{say(d['type'])}, {d['year']}", mid), PageBreak(), pdf.head(say("In this edition"))]
    story += [pdf.text(f"{n}. {x['title']}", body) for n, x in enumerate(d["stories"], 1)] + [pdf.head(say("Welcome")), *paras(d["about"])]
    for x in d["stories"]:
        pic = big_picture(db, x["image"], W, 85 * mm)
        story += [CondPageBreak(120 * mm if pic else 60 * mm), Spacer(1, 6 * mm), pdf.text(x["title"], pdf.style(17, True, spaceAfter=3)), pdf.text(", ".join(a for a in (say(x["type"]), x["writer"]) if a), small), *([pic, Spacer(1, 4 * mm)] if pic else []), *paras(x["about"])]
        if x["source"]:
            story.append(pdf.text(f"{say('Source')}: {x['source']}", small))
    if d["timeline"]:
        story += [pdf.head(say("Milestones of the year")), pdf.grid([[pdf.text(pdf.day(lang, h["on"]), pdf.style(9.5, True)), pdf.text(h["title"], pdf.style(9.5))] for h in d["timeline"]], [45 * mm, 137 * mm], header=False)]
    if d["thanks"]:
        story += [pdf.head(say("Who did what")), *paras(d["thanks"])]
    draft = "" if r.status in OPEN else say("Draft. Not approved.")
    return pdf.paper(db, f"illuminatio-{d['year']}", d["title"], str(d["year"] or ""), story, lang, foot=draft, inline=True)


@router.get("/site/publications/{rid}/pdf")
def edition_paper(rid: UUID, lang: str = "en", db: Session = Depends(get_db)):
    return edition_pdf(db, the_edition(db, rid), lang)


@router.get("/centres/magazine/records/{rid}/pdf")
def edition_proof(rid: UUID, lang: str = "en", user: User = Depends(member), db: Session = Depends(get_db)):
    from .centres import find
    r = find(db, "magazine", rid, user)
    if r.kind != "edition":
        raise HTTPException(404, "This entry was not found.")
    return edition_pdf(db, r, lang)


# ---------------------------------------------------------------- our journey in numbers
# code: (label, where it comes from). The order is the order on the website.
STATS = {"performances": ("Masses and concerts", "Published Masses, concerts and competitions of the calendar that visitors may see and that are over."),
         "events": ("Public activities", "All activities of the calendar that visitors may see and that are over."),
         "service": ("Service projects", "Finished service projects that are on the website."),
         "songs": ("Songs in our repertoire", "Songs that visitors may see."),
         "partners": ("Partner choirs", "Accepted partner choirs that are on the website."),
         "publications": ("Publications", "Editions of the magazine that are on the website."),
         "milestones": ("Milestones in our history", "Published entries of the choir history.")}
S = m.PublicStat


def counted(db: Session) -> dict[str, int]:
    """Only things that are public already. Nothing about members, money or care."""
    n = lambda M, *w: db.scalar(select(func.count()).select_from(M).where(*w))  # noqa: E731
    past, O = (E.status == "published", E.audience == "public", E.starts_at < now()), m.OutreachProject
    shown = lambda c, k: n(R, R.centre == c, R.kind == k, R.is_public, R.status.in_(OPEN))  # noqa: E731
    return {"performances": n(E, *past, E.kind.in_(CONCERTS)), "events": n(E, *past, E.kind != "rehearsal"), "service": n(O, O.is_public, O.status == "done"), "songs": n(m.Song, m.Song.is_public),
            "partners": shown("network", "partner"), "publications": shown("magazine", "edition"), "milestones": n(m.HistoryEntry, m.HistoryEntry.is_published)}


def by_year(db: Session) -> list[dict]:
    y = func.extract("year", E.starts_at)
    return [{"year": int(a), "count": b} for a, b in db.execute(select(y, func.count()).where(E.status == "published", E.audience == "public", E.starts_at < now(), E.kind.in_(CONCERTS)).group_by(y).order_by(y))][-10:]


def stat_rows(db: Session, user: User) -> dict:
    live, kept = counted(db), {s.code: s for s in db.scalars(select(S))}
    who = dict(db.execute(select(User.id, User.full_name).where(User.id.in_({s.approved_by for s in kept.values()} | {s.created_by for s in kept.values()}))).all()) if kept else {}
    rows = []
    for code in [*STATS, *sorted((c for c in kept if c not in STATS), key=lambda c: kept[c].created_at)]:
        s, own = kept.get(code), code not in STATS
        label, source = (s.label, s.source) if own else STATS[code]
        value = s.draft if own else live[code]
        public = bool(s and s.is_public)
        rows.append({"code": code, "own": own, "label": label, "source": source, "now": value, "shown": s.value if public else None, "state": "off" if not public else "new" if s.value != value else "on", "at": s.approved_at if s else None, "by": who.get(s.approved_by, "") if s else "", "writer": who.get(s.created_by, "") if own else "",
                     "can_approve": not own or s.created_by != user.id or is_head(user)})
    return {"items": rows, "years": by_year(db)}


@router.get("/public-numbers")
def manage_numbers(user: User = Depends(require("reports.annual")), db: Session = Depends(get_db)):
    return stat_rows(db, user)


class OwnIn(In):
    label: str = Field(min_length=3, max_length=80)
    source: str = Field(min_length=5, max_length=300)
    value: int = Field(ge=1, le=10_000_000)


@router.put("/public-numbers/{code}")
def own_number(code: str, body: OwnIn, request: Request, user: User = Depends(require("reports.annual")), db: Session = Depends(get_db)):
    """A number that CIMS cannot count, with its source. The old value stays on the website until a second leader approves the new one."""
    s = db.scalar(select(S).where(S.code == code, S.code.like("own-%")))
    if code == "new":
        if db.scalar(select(func.count()).select_from(S).where(S.code.like("own-%"))) >= 12:
            raise HTTPException(409, "Twelve own numbers are enough. Delete one first.")
        import secrets
        s = S(code=f"own-{secrets.token_hex(4)}")
        db.add(s)
    elif not s:
        raise HTTPException(404, "This entry was not found.")
    if s.is_public and (s.label, s.source) != (body.label, body.source):
        s.is_public = False  # other words can give the number another meaning
    s.label, s.source, s.draft, s.created_by = body.label, body.source, body.value, user.id
    notify(db, [u for u in users_with(db, "reports.annual") if u.id != user.id], f"To decide: {body.label}"[:160], "", "/dashboard/public-numbers")
    audit(db, user, "number.written", "number", s.code, f"{body.label}: {body.value}", request=request)
    db.commit()
    return stat_rows(db, user)


class DecideIn(In):
    action: Literal["approve", "hide", "delete"]
    value: int | None = None  # what the leader saw on the screen


@router.post("/public-numbers/{code}")
def decide_number(code: str, body: DecideIn, request: Request, user: User = Depends(require("reports.annual")), db: Session = Depends(get_db)):
    s = db.scalar(select(S).where(S.code == code).with_for_update())
    if not s and code not in STATS:
        raise HTTPException(404, "This entry was not found.")
    label = STATS[code][0] if code in STATS else s.label
    if body.action == "delete":
        if code in STATS:
            raise HTTPException(409, "This number belongs to CIMS. You can only take it off the website.")
        db.delete(s)
    elif body.action == "hide":
        if s:
            s.is_public = False
    else:
        value = counted(db)[code] if code in STATS else s.draft
        if not value:
            raise HTTPException(409, "There is nothing to show yet.")
        if body.value is not None and body.value != value:
            raise HTTPException(409, "The number changed a moment ago. Refresh the page and look again.")
        if code not in STATS and s.created_by == user.id and not is_head(user):
            raise HTTPException(403, "Another leader must approve a number that you wrote.")
        if not s:
            s = S(code=code)
            db.add(s)
        s.value, s.is_public, s.approved_by, s.approved_at = value, True, user.id, now()
        s.chart = by_year(db) if code == "performances" else None
    audit(db, user, f"number.{body.action}", "number", code, label, request=request)
    db.commit()
    return stat_rows(db, user)


def public_numbers(db: Session) -> list[dict]:
    kept = {s.code: s for s in db.scalars(select(S).where(S.is_public))}
    order = [*STATS, *sorted((c for c in kept if c not in STATS), key=lambda c: kept[c].created_at)]
    return [{"code": c, "label": STATS[c][0] if c in STATS else kept[c].label, "source": STATS[c][1] if c in STATS else kept[c].source, "value": kept[c].value, "on": kept[c].approved_at.date()} for c in order if c in kept]


@router.get("/site/numbers")
def numbers_page(db: Session = Depends(get_db)):
    H, N, today = m.HistoryEntry, m.NewsPost, local_now(db).date()
    chart = db.scalar(select(S.chart).where(S.code == "performances", S.is_public))
    return {"items": public_numbers(db), "years": chart or [], "milestones": [{"on": h.happened_on, "precision": h.precision, "title": h.title} for h in db.scalars(select(H).where(H.is_published).order_by(H.happened_on.desc()).limit(8))],
            "achievements": [{"title": n.title, "slug": n.slug, "on": n.published_on} for n in db.scalars(select(N).where(N.is_published, N.kind == "achievement", N.audience == "public", or_(N.published_on.is_(None), N.published_on <= today), or_(N.expires_on.is_(None), N.expires_on >= today)).order_by(N.published_on.desc().nulls_last()).limit(6))]}


def public_sponsors(db: Session) -> list[dict]:
    """Only with the yes of the sponsor. Never an amount."""
    rows = db.scalars(select(R).where(R.centre == "sponsors", R.kind == "sponsor", R.is_public, R.status.in_(OPEN)).order_by(R.title).limit(24))
    return [{"id": r.id, "title": r.title, "website": r.data.get("website", ""), "image": media_by_id(db, r.image_id)} for r in rows if r.data.get("consent") == "Yes"]
