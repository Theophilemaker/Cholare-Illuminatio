"""The box "Important now" on the homepage. CIMS puts the most urgent first, by clear rules and without AI:
a live Mass, a cancelled activity, news that a leader marked as important, activities of this week, then everything else that is new."""
from datetime import datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..core.deps import now
from .site import local_now, media_by_id


def important(db: Session, most: int = 7) -> list[dict]:
    from ..api.routes.site import streams, visible_events, visible_news
    t, tz, E, found = now(), local_now(db).tzinfo, m.Event, []

    def add(level: int, kind: str, title: str, url: str, at=None, text: str = "", image=None, badge: str = ""):
        found.append({"level": level, "kind": kind, "title": title, "url": url, "at": at, "text": text[:220], "image": media_by_id(db, image) if image else None, "badge": badge})
    for s in streams(db, False):
        if s["state"] == "live":
            add(110, "live", s["title"], "/live", s["starts_at"], badge="Live now")
        elif s["state"] != "past" and s["starts_at"] < t + timedelta(days=3):
            add(88, "live", s["title"], "/live", s["starts_at"], badge="Livestream")
    for i, e in enumerate(db.scalars(visible_events().where(E.starts_at >= t - timedelta(hours=6), E.starts_at < t + timedelta(days=60)).order_by(E.starts_at).limit(12))):
        days, url = (e.starts_at - t).days, f"/activities/events/{e.id}"
        if e.status == "cancelled":
            if days < 21:
                add(97, "cancelled", e.title, url, e.starts_at, "", e.image_id, "Cancelled")
        elif days < 8 or i > 1:  # the two next ones stand in the calendar box already
            big = e.kind in ("concert", "mass", "competition", "reunion")
            add((92 if big else 84) if days < 2 else (86 if big else 78) if days < 8 else 45 + 5 * big, "event", e.title, url, e.starts_at, e.summary, e.image_id, "Today" if e.starts_at.astimezone(tz).date() == t.astimezone(tz).date() else "This week" if days < 8 else "Coming up")
    N = m.NewsPost
    for i, n in enumerate(db.scalars(visible_news(db).where(N.kind != "story").limit(12))):
        at = datetime.combine(n.published_on, time(12), tz) if n.published_on else n.created_at
        old = (t - at).days
        level = 100 if n.is_important else 0 if i < 2 or old > 60 else 72 if n.kind == "announcement" and old < 15 else 48 if old < 15 else 30
        if level:
            add(level, "news", n.title, f"/news/{n.slug}", at, n.summary, n.image_id, "Important" if n.is_important else {"announcement": "Announcement", "achievement": "Achievement"}.get(n.kind, "News"))
    P, D = m.Paper, m.PaperEdition
    for p, at in db.execute(select(P, D.approved_at).join(D, (D.paper_id == P.id) & (D.number == P.number)).where(P.is_public)):
        if (t - at).days < 60:
            add(42, "paper", p.title, f"/official/{p.code}", at, p.about, None, "Official document")
    O = m.OutreachProject
    for p in db.scalars(select(O).where(O.is_public, O.status == "done", O.updated_at > t - timedelta(days=60)).order_by(O.updated_at.desc()).limit(2)):
        add(40, "service", p.title, "/service", p.updated_at, p.outcome, p.image_id, "Service to others")
    R = m.Record
    page = {"legacy": (28, "/legacy", "Memory"), "projects": (34, "/global-choir", "Global virtual choir"), "magazine": (55, "/publications", "New edition"), "exchange": (38, "/exchange", "Exchange"), "signature": (58, "/signature-concert", "Signature concert")}
    for r in db.scalars(select(R).where(R.is_public, R.status.in_(["approved", "running", "done"]), R.centre.in_(page), R.updated_at > t - timedelta(days=45)).order_by(R.updated_at.desc()).limit(8)):
        level, url, badge = page[r.centre]
        if r.centre == "signature" and r.status == "done":
            continue
        add(level, r.centre, r.title, f"{url}/{r.id}" if r.centre == "magazine" else url, r.updated_at if r.centre != "signature" else None, r.data.get("theme") or r.data.get("about", ""), r.image_id, badge)
    V = m.Video
    for v in db.scalars(select(V).where(V.is_published, V.created_at > t - timedelta(days=30)).order_by(V.created_at.desc()).limit(2)):
        add(36, "video", v.title, "/media/videos", v.created_at, v.description, None, "New video")
    found.sort(key=lambda x: (-x["level"], abs(((x["at"] or t) - t).total_seconds())))
    out, count = [], {}
    for x in found:  # at most three of one kind, so that the box stays varied
        count[x["kind"]] = count.get(x["kind"], 0) + 1
        if count[x["kind"]] <= 3 and len(out) < most:
            out.append(x)
    return out


def words_of_guests(db: Session) -> list[dict]:
    G = m.GuestbookEntry
    return [{"name": g.name, "place": g.place, "message": g.message[:280]} for g in db.scalars(select(G).where(G.status == "approved").order_by(G.created_at.desc()).limit(3))]
