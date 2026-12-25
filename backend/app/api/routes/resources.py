"""One tested create / edit / delete implementation for every kind of website content."""
import re
import unicodedata
from dataclasses import dataclass, field
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ... import models as m
from ... import schemas as sc
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, current_user, jsonable, now, permissions_of
from ...models import User
from ...services import automation
from ...services.groups import sync_leaders
from ...services.hooks import emit
from ...services.notify import active_members, alumni_users, notify
from ...services.site import local_now, media_by_id, pictures

router = APIRouter(prefix="/admin/content", tags=["Content management"])


@dataclass
class Resource:
    model: type
    schema: type[sc.In]
    permission: str
    label: str
    order: list = field(default_factory=list)
    search: list = field(default_factory=list)


RESOURCES: dict[str, Resource] = {
    "slides": Resource(m.HeroSlide, sc.HeroSlideIn, "content.manage", "title", [m.HeroSlide.position], [m.HeroSlide.title]),
    "pages": Resource(m.Page, sc.PageIn, "content.manage", "title", [m.Page.slug], [m.Page.title, m.Page.slug]),
    "news": Resource(m.NewsPost, sc.NewsIn, "news.manage", "title", [m.NewsPost.created_at.desc()], [m.NewsPost.title]),
    "faqs": Resource(m.Faq, sc.FaqIn, "news.manage", "question", [m.Faq.position], [m.Faq.question]),
    "leaders": Resource(m.Leader, sc.LeaderIn, "news.manage", "name", [m.Leader.position], [m.Leader.name]),
    "offices": Resource(m.LeadershipOffice, sc.OfficeIn, "elections.manage", "name", [m.LeadershipOffice.position, m.LeadershipOffice.name], [m.LeadershipOffice.name]),
    "history": Resource(m.HistoryEntry, sc.HistoryIn, "history.manage", "title", [m.HistoryEntry.happened_on.desc()], [m.HistoryEntry.title, m.HistoryEntry.body]),
    "certificate_templates": Resource(m.CertificateTemplate, sc.CertificateTemplateIn, "certificates.issue", "name", [m.CertificateTemplate.name], [m.CertificateTemplate.name]),
    "songs": Resource(m.Song, sc.SongIn, "music.manage", "title", [m.Song.title], [m.Song.title, m.Song.composer]),
    "videos": Resource(m.Video, sc.VideoIn, "music.manage", "title", [m.Video.created_at.desc()], [m.Video.title]),
    "streams": Resource(m.Livestream, sc.LivestreamIn, "events.manage", "title", [m.Livestream.starts_at.desc()], [m.Livestream.title]),
    "events": Resource(m.Event, sc.EventIn, "events.manage", "title", [m.Event.starts_at.desc()], [m.Event.title]),
    "sections": Resource(m.VocalSection, sc.FamilyIn, "sections.manage", "name", [m.VocalSection.position], [m.VocalSection.name]),
    "families": Resource(m.ChoirFamily, sc.FamilyIn, "families.manage", "name", [m.ChoirFamily.position], [m.ChoirFamily.name]),
    "greetings": Resource(m.GreetingTemplate, sc.GreetingIn, "birthdays.manage", "style", [m.GreetingTemplate.style], []),
    "alumni": Resource(m.AlumniProfile, sc.AlumniIn, "alumni.manage", "full_name", [m.AlumniProfile.created_at.desc()],
                       [m.AlumniProfile.full_name, m.AlumniProfile.email]),
}


def resource(name: str, user: User = Depends(current_user)) -> Resource:
    r = RESOURCES.get(name)
    if not r:
        raise HTTPException(404, "Unknown content type.")
    if r.permission not in permissions_of(user):
        raise HTTPException(403, "Your role does not allow this action.")
    return r


# First parts of addresses that already belong to a page of the website.
TAKEN = {"login", "numbers", "publications", "signature-concert", "exchange", "sponsors", "official", "legacy", "register", "forgot-password", "reset-password", "verify-email", "dashboard", "offline", "api", "api-guide", "brand", "icons", "card", "certificate", "documents", "forms", "global-choir", "guestbook",
         "heritage", "info", "live", "network", "performance", "research", "search", "service", "site-map", "news", "announcements", "achievements", "upcoming", "about", "our-choir", "activities", "music", "media", "alumni", "contact", "join", "help", "privacy", "terms", "events", "sitemap", "robots"}


def address(db: Session, model: type, title: str) -> str:
    """The web address of a page or an article, made from its title. It is always free."""
    s = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", re.sub(r"['`]", "", s)).strip("-")[:80].strip("-")
    base = s if len(s) > 1 and s not in TAKEN else f"{s}-page" if s else f"{model.__tablename__.split('_')[0]}-{local_now(db):%Y-%m-%d}"
    slug, n = base, 2
    while db.scalar(select(model.id).where(model.slug == slug)):
        slug, n = f"{base}-{n}", n + 1
    return slug


def opening(body: str) -> str:
    """The first words of a text, without signs and links."""
    t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", body)
    t = " ".join(re.sub(r"https?://\S+|[*_#>`]+|^\s*[-+] ", "", t, flags=re.M).split())
    return t if len(t) <= 200 else t[:200].rsplit(" ", 1)[0].rstrip(".,;:") + "…"


def fill_in(db: Session, name: str, v: dict, old=None) -> dict:
    """What CIMS can find out by itself, nobody has to write."""
    if name in ("pages", "news"):
        if old is not None and not old.slug.startswith("draft-"):
            v["slug"] = v["slug"] or old.slug
        elif not v["slug"] or v["slug"].startswith("draft-"):
            v["slug"] = address(db, RESOURCES[name].model, v["title"])
    if name == "news":
        if not v["summary"] or (old is not None and v["summary"] == old.summary == opening(old.body)):
            v["summary"] = opening(v["body"])
        if v["is_published"] and not v["published_on"]:
            v["published_on"] = local_now(db).date()
    return v


def parse(r: Resource, data: dict) -> dict:
    try:
        return r.schema(**data).model_dump()
    except ValidationError as e:
        err = e.errors()[0]
        raise HTTPException(422, {"field": str(err["loc"][0]) if err["loc"] else "", "message": err["msg"].removeprefix("Value error, ")})


def out(db: Session, obj) -> dict:
    d = jsonable(obj)
    if "image_id" in d:
        d["image"] = media_by_id(db, d["image_id"])
    if "image_ids" in d:
        d["images"] = pictures(db, d["image_id"], d["image_ids"])
    return d


def save(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        if "uq_" in str(e.orig):
            raise HTTPException(409, "Another record already uses this name or web address.")
        raise HTTPException(409, "This record points to something that no longer exists.")


def tell_members(db: Session, name: str, obj, old: dict | None) -> None:
    """Members hear about activities and announcements when they are first published or cancelled."""
    if name == "events" and obj.audience == "public" and obj.status in ("published", "cancelled") and (old or {}).get("status") != obj.status:
        emit(db, f"event.{obj.status}", {"id": str(obj.id), "title": obj.title, "kind": obj.kind, "starts_at": jsonable(obj)["starts_at"], "venue": obj.venue})
    if name == "news" and obj.audience == "public" and obj.is_published and not (old and old["is_published"]):
        emit(db, "news.published", {"id": str(obj.id), "title": obj.title, "summary": obj.summary, "url": f"{get_settings().app_url}/news/{obj.slug}"})
    if name == "events":
        was = old["status"] if old else None
        moved = old and was == "published" == obj.status and (jsonable(obj)["starts_at"], obj.venue) != (old["starts_at"], old["venue"])
        if moved and obj.starts_at > now() and automation.enabled(db, "event_changes"):
            when = obj.starts_at.astimezone(local_now(db).tzinfo).strftime("%A %d %B, %H:%M")
            n = notify(db, active_members(db, obj.family_id, obj.section_id), f"Changed: {obj.title}", f"{when}. {obj.venue}", "/dashboard/events")
            automation.log_event(db, "event_changes", {"title": obj.title, "notices": n})
            return
        if obj.status == was or obj.status not in ("published", "cancelled") or (obj.status == "cancelled" and was != "published"):
            return
        when = obj.starts_at.astimezone(local_now(db).tzinfo).strftime("%A %d %B, %H:%M")
        title = f"Cancelled: {obj.title}" if obj.status == "cancelled" else f"New {obj.kind}: {obj.title}"
        notify(db, active_members(db, obj.family_id, obj.section_id), title, f"{when}. {obj.venue}", "/dashboard/events")
    if name == "streams" and obj.is_published and not (old and old["is_published"]) and obj.starts_at > now():
        notify(db, active_members(db), f"Livestream: {obj.title}", obj.starts_at.astimezone(local_now(db).tzinfo).strftime("%A %d %B, %H:%M"), "/live")
    if name == "news" and obj.kind == "announcement" and obj.is_published and not (old and old["is_published"]):
        notify(db, alumni_users(db) if obj.audience == "alumni" else active_members(db), obj.title, obj.summary, f"/news/{obj.slug}")


def follow_leaders(db: Session, name: str, obj, before: dict) -> None:
    kind = {"sections": "section", "families": "family"}.get(name)
    if kind:
        old = [UUID(before[k]) for k in ("leader_id", "assistant_id") if before.get(k)]
        sync_leaders(db, kind, [*old, *((obj.leader_id, obj.assistant_id) if obj else ())])


@router.get("/{name}")
def list_items(q: str = "", page: int = 1, size: int = 50, r: Resource = Depends(resource), db: Session = Depends(get_db)):
    size, page = min(max(size, 1), 100), max(page, 1)
    query = select(r.model)
    if r.model is m.Event:  # proposals and private visits belong to the page of the social activities
        query = query.where(m.Event.status.in_(["draft", "published", "cancelled", "archived"]))
    if q and r.search:
        query = query.where(or_(*[c.icontains(q, autoescape=True) for c in r.search]))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(*r.order).limit(size).offset((page - 1) * size))
    return {"items": [out(db, o) for o in rows], "total": total}


@router.post("/{name}", status_code=201)
def create(name: str, request: Request, data: dict = Body(), r: Resource = Depends(resource), user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    obj = r.model(**fill_in(db, name, parse(r, data)))
    db.add(obj)
    save(db)
    follow_leaders(db, name, obj, {})
    tell_members(db, name, obj, None)
    audit(db, user, "content.created", name, obj.id, str(getattr(obj, r.label)), after=jsonable(obj), request=request)
    db.commit()
    return out(db, obj)


@router.put("/{name}/{item_id}")
def update(name: str, item_id: UUID, request: Request, data: dict = Body(), r: Resource = Depends(resource),
           user: User = Depends(current_user), db: Session = Depends(get_db)):
    obj = db.get(r.model, item_id)
    if not obj:
        raise HTTPException(404, "This record no longer exists.")
    if name == "events" and obj.status in ("proposed", "declined", "private"):
        raise HTTPException(404, "This record no longer exists.")
    before = jsonable(obj)
    for k, v in fill_in(db, name, parse(r, data), obj).items():
        setattr(obj, k, v)
    save(db)
    follow_leaders(db, name, obj, before)
    tell_members(db, name, obj, before)
    audit(db, user, "content.updated", name, obj.id, str(getattr(obj, r.label)), before=before, after=jsonable(obj), request=request)
    db.commit()
    return out(db, obj)


@router.delete("/{name}/{item_id}")
def remove(name: str, item_id: UUID, request: Request, r: Resource = Depends(resource), user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    obj = db.get(r.model, item_id)
    if not obj:
        raise HTTPException(404, "This record no longer exists.")
    if name == "events" and db.scalar(select(m.AttendanceRecord.id).where(m.AttendanceRecord.event_id == obj.id).limit(1)):
        raise HTTPException(409, "This activity has attendance records. Archive it instead, so the history is kept.")
    if name == "events" and obj.status in ("proposed", "declined", "private"):
        raise HTTPException(404, "This record no longer exists.")
    if name == "sections" and db.scalar(select(User.id).where(User.section_id == obj.id).limit(1)):
        raise HTTPException(409, "This voice still has members. Move them to another voice first.")
    if name == "families" and db.scalar(select(User.id).where(User.family_id == obj.id).limit(1)):
        raise HTTPException(409, "This family still has members. Move them to another family first.")
    before = jsonable(obj)
    if name == "events":
        from .daily import drop_files
        drop_files(db, "event", obj.id)
    db.delete(obj)
    db.flush()
    follow_leaders(db, name, None, before)
    audit(db, user, "content.deleted", name, item_id, str(before[r.label]), before=before, request=request)
    db.commit()
    return {"ok": True}
