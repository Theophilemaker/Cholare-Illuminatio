"""Public website data, site settings, pictures and undo."""
from datetime import date
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy import String, cast, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core import deps
from ...core.db import get_db
from ...core.deps import (audit, current_user, is_member, jsonable, now, optional_user, permissions_of, rate_limit, require, require_any)
from ...models import User
from ...schemas import SETTING_GROUPS
from ...services import images
from ...services.localize import LocalizedRoute
from ...services.notify import is_alum
from ...services.leaders import public_leaders, public_photo
from ...services.site import get_group, home_pictures, local_now, media_by_id, media_out, pictures
from ...services.storage import get_storage
from .resources import RESOURCES, out, parse, save

from .community import public_projects as public_service  # noqa: E402

router = APIRouter(tags=["Website"], route_class=LocalizedRoute)
MEMBERS_ONLY = "Only approved members of the choir can download this. Please sign in."
PRIVATE = ("profile", "receipt")  # never shown in the shared picture library


# ---------------------------------------------------------------- public reading
def public_settings(db: Session) -> dict:
    s = {g: get_group(db, g).model_dump() for g in SETTING_GROUPS if g != "system"}
    s["identity"]["logo"] = media_by_id(db, s["identity"]["logo_id"])
    for g in ("login_page", "register_page"):
        s[g]["image"] = media_by_id(db, s[g]["image_id"])
        s[g]["images"] = pictures(db, s[g]["image_id"], s[g]["image_ids"])
    # Without own pictures, the sign-in and registration pages show the pictures of the banner, and never a logo.
    s["banner_pictures"] = [p for p in home_pictures(db) if p["category"] != "logo"][:8]
    f = s["film"]
    f["film_id"] = f["film_id"] if f["film_id"] and db.get(m.ShortFilm, f["film_id"]) else None
    f["show"] = f["show"] and bool(f["film_id"] or f["youtube_id"])
    s["contact"]["image"] = media_by_id(db, s["contact"]["image_id"])
    s["live_now"] = any(x["state"] == "live" for x in streams(db, False))
    T = m.Theme
    s["themes"] = [{"code": t.code, "name": t.name, "description": t.description, "category": t.category, "light": t.light, "dark": t.dark} for t in db.scalars(select(T).where(T.is_active).order_by(T.position, T.name))]
    sysg = get_group(db, "system")
    s["maintenance"] = sysg.maintenance_text if sysg.maintenance else ""
    s["registration_open"], s["ai_public_assistant"], s["timezone"] = sysg.registration_open, sysg.ai_public_assistant, sysg.timezone
    return s


def visible_news(db: Session, members: bool = False, alumni: bool = False):
    today = local_now(db).date()
    N = m.NewsPost
    q = select(N).where(N.is_published, or_(N.published_on.is_(None), N.published_on <= today), or_(N.expires_on.is_(None), N.expires_on >= today))
    q = q.where(N.audience.in_(["public"] + ["members"] * members + ["alumni"] * alumni))
    return q.order_by(N.published_on.desc().nulls_last(), N.created_at.desc())


def visible_events(members: bool = False):
    E = m.Event
    q = select(E).where(E.status.in_(["published", "cancelled"]))
    return q if members else q.where(E.audience == "public")


@router.get("/site")
def site(db: Session = Depends(get_db)):
    return public_settings(db)


@router.get("/site/home")
def home(db: Session = Depends(get_db)):
    from datetime import timedelta
    E, L = m.Event, m.Leader
    events = db.scalars(visible_events().where(E.starts_at >= now() - timedelta(hours=6), E.status == "published").order_by(E.starts_at).limit(3))
    words = db.scalar(select(m.HeroSlide).where(m.HeroSlide.is_active).order_by(m.HeroSlide.position).limit(1))
    from ...services.updates import important, words_of_guests
    from .outward import public_numbers, public_sponsors
    h = get_group(db, "home")
    return {
        "updates": important(db) if h.show_updates else [], "guests": words_of_guests(db) if h.show_guestbook else [],
        "service": public_service(db)[:3] if h.show_service else [],
        "numbers": public_numbers(db)[:6] if h.show_numbers else [], "sponsors": public_sponsors(db) if h.show_sponsors else [],
        # The words stay the same. Only the pictures behind them change.
        "slides": [{**out(db, words), "images": home_pictures(db)}] if words else [],
        "events": [out(db, e) for e in events],
        "news": [out(db, n) for n in db.scalars(visible_news(db).where(m.NewsPost.kind != "story").limit(3))],
        "sections": sections(db)[:8], "families": families(db)[:8],
        "leaders": leaders(db)[:5],
        "gallery": all_pictures(db)[:min(6, get_group(db, "visitors").gallery)],
        "videos": all_videos(db)[:min(3, get_group(db, "visitors").videos)],
        "streams": [x for x in streams(db, False) if x["state"] != "past"][:1],
    }


@router.get("/site/pages/{slug:path}")
def page(slug: str, db: Session = Depends(get_db)):
    p = db.scalar(select(m.Page).where(m.Page.slug == slug, m.Page.is_published))
    if not p:
        raise HTTPException(404, "Page not found.")
    d = out(db, p)
    # The first text of this page says that the history is still being prepared. The timeline replaces it.
    if slug == "about/history" and p.body.startswith("Our verified history is being prepared.") and db.scalar(select(m.HistoryEntry.id).where(m.HistoryEntry.is_published).limit(1)):
        d["body"] = ""
    return d


@router.get("/site/page-list")
def page_list(db: Session = Depends(get_db)):
    return [{"slug": p.slug, "title": p.title, "updated_at": p.updated_at} for p in
            db.scalars(select(m.Page).where(m.Page.is_published).order_by(m.Page.slug))]


@router.get("/site/news")
def news(kind: str = "", db: Session = Depends(get_db)):
    q = visible_news(db)
    q = q.where(m.NewsPost.kind == kind) if kind else q.where(m.NewsPost.kind != "story")
    return [out(db, n) for n in db.scalars(q.limit(60))]


@router.get("/site/news/{slug}")
def news_item(slug: str, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    n = db.scalar(visible_news(db, bool(user and is_member(user)), bool(user and is_alum(user))).where(m.NewsPost.slug == slug))
    if not n:
        raise HTTPException(404, "This article is not available.")
    return out(db, n)


@router.get("/site/events")
def events(kind: str = "", when: str = "upcoming", db: Session = Depends(get_db)):
    from datetime import timedelta
    E = m.Event
    q = visible_events()
    if kind:
        q = q.where(E.kind.in_(kind.split(",")))
    cutoff = now() - timedelta(hours=6)
    q = q.where(E.starts_at >= cutoff).order_by(E.starts_at) if when == "upcoming" else q.where(E.starts_at < cutoff).order_by(E.starts_at.desc())
    return [out(db, e) for e in db.scalars(q.limit(100))]


@router.get("/site/events/{event_id}")
def event(event_id: UUID, db: Session = Depends(get_db)):
    e = db.scalar(visible_events().where(m.Event.id == event_id))
    if not e:
        raise HTTPException(404, "This event is not available.")
    return out(db, e)


def insider(user: User | None) -> bool:
    """An approved member of the choir who is signed in. Everybody else is a visitor."""
    return bool(user and not user.must_change_password and is_member(user))


def for_reader(db: Session, user: User | None, kind: str, rows: list) -> list:
    return rows if insider(user) else rows[:getattr(get_group(db, "visitors"), kind)]


@router.get("/site/limits")
def limits(user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    """How much more a member sees. The pages tell it to visitors."""
    v, mine = get_group(db, "visitors"), insider(user)
    r = {k: {"shown": len(rows) if mine else min(len(rows), getattr(v, k)), "total": len(rows)} for k, rows in (("gallery", all_pictures(db)), ("videos", all_videos(db)), ("songs", all_songs(db)))}
    return {"member": mine, "can_download": mine or not v.downloads_members_only, "directory": mine or bool(user and is_alum(user)) or v.show_directory, **r}


@router.get("/site/streams")
def site_streams(user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    return streams(db, insider(user))


def streams(db: Session, members: bool) -> list[dict]:
    """Live now first, then the next ones, then the old ones. Without an end time a stream counts as live for three hours."""
    from datetime import timedelta
    S, t = m.Livestream, now()
    q = select(S).where(S.is_published, S.starts_at > t - timedelta(days=400))
    rows = []
    for x in db.scalars(q if members else q.where(S.audience == "public")):
        end = x.ends_at or x.starts_at + timedelta(hours=3)
        state = "next" if t < x.starts_at - timedelta(minutes=10) else "live" if t < end else "past"
        if state != "past" or x.youtube_id:
            rows.append({**out(db, x), "state": state})
    rows.sort(key=lambda r: ({"live": 0, "next": 1, "past": 2}[r["state"]], r["starts_at"] if r["state"] != "past" else ""))
    first = [r for r in rows if r["state"] != "past"]
    return first + sorted((r for r in rows if r["state"] == "past"), key=lambda r: r["starts_at"], reverse=True)[:12]


@router.get("/site/gallery")
def gallery(user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    return for_reader(db, user, "gallery", all_pictures(db))


def all_pictures(db: Session) -> list[dict]:
    """The newest event comes first. One picture of each event, then the second one of each: so a visitor who sees only some pictures still sees every event."""
    A = m.MediaAsset
    groups: dict = {}
    for a in db.scalars(select(A).where(A.in_gallery, A.is_public, A.deleted_at.is_(None)).order_by(A.created_at.desc()).limit(400)):
        groups.setdefault(a.album_id, []).append(a)
    when = lambda g: (g[0].album.happened_on if g[0].album else None) or g[0].created_at.date()  # noqa: E731
    rows = []
    for g in sorted(groups.values(), key=when, reverse=True):
        for n, a in enumerate(g):
            x = media_out(a)
            if x["album"]:
                x["album"]["count"] = len(g)
            rows.append((n, x))
    return [x for _, x in sorted(rows, key=lambda r: r[0])]


@router.get("/site/videos")
def videos(user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    return for_reader(db, user, "videos", all_videos(db))


def all_videos(db: Session) -> list[dict]:
    V = m.Video
    return [jsonable(v) for v in db.scalars(select(V).where(V.is_published).order_by(V.is_featured.desc(), V.recorded_on.desc().nulls_last()).limit(100))]


@router.get("/site/songs")
def songs(user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    return for_reader(db, user, "songs", all_songs(db))


def all_songs(db: Session) -> list[dict]:
    return [jsonable(s, hide=("notes",)) for s in db.scalars(select(m.Song).where(m.Song.is_public).order_by(m.Song.title).limit(500))]


@router.get("/site/sections")
def sections(db: Session = Depends(get_db)):
    """The four voices."""
    return families(db, m.VocalSection)


@router.get("/site/families")
def public_families(db: Session = Depends(get_db)):
    return families(db)


def families(db: Session, F=m.ChoirFamily):
    return [{"id": f.id, "name": f.name, "description": f.description, "image": media_by_id(db, f.image_id)}
            for f in db.scalars(select(F).order_by(F.position, F.name))]


@router.get("/site/leaders")
def leaders(db: Session = Depends(get_db)):
    L, today = m.Leader, local_now(db).date()
    own = [out(db, x) for x in db.scalars(select(L).where(L.is_published, or_(L.end_date.is_(None), L.end_date >= today)).order_by(L.position))]
    written = {x["name"].strip().lower() for x in own}  # a text that a leader wrote by hand goes before the account
    return [x for x in public_leaders(db) if x["name"].strip().lower() not in written] + own


@router.get("/site/history")
def history(db: Session = Depends(get_db)):
    """Published moments, oldest first, and leaders of earlier years."""
    H, L = m.HistoryEntry, m.Leader
    docs = {d.id: d for d in db.scalars(select(m.Document).where(m.Document.audience == "public", ~m.Document.is_archived))}
    events = dict(db.execute(select(m.Event.id, m.Event.title).where(m.Event.audience == "public")).all())
    return {"items": [{**out(db, h), "source": h.source, "document": docs[h.document_id].title if h.document_id in docs else "", "event": events.get(h.event_id, "")} for h in db.scalars(select(H).where(H.is_published).order_by(H.happened_on))],
            "leaders": [{"name": x.name, "role_title": x.role_title, "start_date": x.start_date, "end_date": x.end_date} for x in
                        db.scalars(select(L).where(L.is_published, L.start_date.is_not(None)).order_by(L.start_date, L.position))]}


@router.get("/site/faqs")
def faqs(db: Session = Depends(get_db)):
    return [{"question": f.question, "answer": f.answer} for f in db.scalars(select(m.Faq).where(m.Faq.is_published).order_by(m.Faq.position))]


@router.get("/site/alumni")
def alumni(q: str = "", user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    """Only people who agreed to be listed, and never their email or phone."""
    if not get_group(db, "visitors").show_directory and not insider(user) and not (user and is_alum(user)):
        return []
    A = m.AlumniProfile
    s = select(A).where(A.status == "approved", A.consent_directory)
    if q:
        s = s.where(or_(A.full_name.icontains(q, autoescape=True), A.occupation.icontains(q, autoescape=True), A.location.icontains(q, autoescape=True)))
    return [{k: getattr(a, k) for k in ("full_name", "years_active", "voice_family", "occupation", "location", "story", "offers_mentorship")}
            for a in db.scalars(s.order_by(A.full_name).limit(300))]


@router.get("/site/search")
def search(q: str, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    q = q.strip()[:80]
    if len(q) < 2:
        return []
    has = lambda *cols: or_(*[c.icontains(q, autoescape=True) for c in cols])
    r = [{"type": "Page", "title": p.title, "text": p.subtitle, "url": "/" + p.slug} for p in
         db.scalars(select(m.Page).where(m.Page.is_published, has(m.Page.title, m.Page.subtitle, m.Page.body)).limit(10))]
    r += [{"type": "News", "title": n.title, "text": n.summary, "url": f"/news/{n.slug}"} for n in
          db.scalars(visible_news(db).where(has(m.NewsPost.title, m.NewsPost.summary, m.NewsPost.body)).limit(10))]
    r += [{"type": "Event", "title": e.title, "text": e.summary or e.venue, "url": f"/activities/events/{e.id}"} for e in
          db.scalars(visible_events().where(has(m.Event.title, m.Event.summary, m.Event.venue)).limit(10))]
    r += [{"type": "Question", "title": f.question, "text": f.answer[:160], "url": "/faq"} for f in
          db.scalars(select(m.Faq).where(m.Faq.is_published, has(m.Faq.question, m.Faq.answer)).limit(10))]
    shown = {x["id"] for x in for_reader(db, user, "songs", all_songs(db))}
    r += [{"type": "Song", "title": s.title, "text": s.composer, "url": "/music/repertoire"} for s in
          db.scalars(select(m.Song).where(m.Song.is_public, has(m.Song.title, m.Song.composer)).limit(50)) if str(s.id) in {str(x) for x in shown}][:10]
    return r


# ---------------------------------------------------------------- settings
def setting_permission(group: str, user: User) -> None:
    if group not in SETTING_GROUPS:
        raise HTTPException(404, "Unknown settings group.")
    if {"system": "settings.manage", "custom": "developer.manage"}.get(group, "content.manage") not in permissions_of(user):
        raise HTTPException(403, "Your role does not allow this action.")


@router.get("/admin/settings/{group}")
def read_settings(group: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    setting_permission(group, user)
    d = get_group(db, group).model_dump()
    for i in d.get("image_ids") or []:
        d.setdefault("_pictures", {})[i] = media_by_id(db, i)
    d["_images"] = {str(d[k]): media_by_id(db, d[k]) for k in ("logo_id", "image_id") if d.get(k)}
    return d


@router.put("/admin/settings/{group}")
def write_settings(group: str, request: Request, data: dict = Body(), user: User = Depends(current_user), db: Session = Depends(get_db)):
    setting_permission(group, user)
    before = get_group(db, group).model_dump(mode="json")
    data.pop("_images", None)
    data.pop("_pictures", None)
    try:
        value = SETTING_GROUPS[group](**data).model_dump(mode="json")
    except ValidationError as e:
        err = e.errors()[0]
        raise HTTPException(422, {"field": str(err["loc"][0]) if err["loc"] else "", "message": err["msg"].removeprefix("Value error, ")})
    if group == "contact":  # a new place needs a new map; without a saved link the website finds the place by its name
        for place, link in (("location", "map_url"), ("rehearsal_place", "rehearsal_map_url")):
            if value[place] != before[place] and value[link] == before[link]:
                value[link] = ""
    if group == "film" and value["youtube_id"] and value["youtube_id"] != before["youtube_id"]:
        value["film_id"] = None  # the newest choice plays
    if group == "system" and value["currency"] != before["currency"] and db.scalar(select(m.FinanceEntry.id).limit(1)):
        raise HTTPException(409, {"field": "currency", "message": "The currency cannot change after finance records exist, because the totals would be wrong."})
    if group == "system":
        deps._maintenance["at"] = 0.0
    row = db.get(m.SiteSetting, group)
    if row:
        row.value, row.updated_by = value, user.id
    else:
        db.add(m.SiteSetting(group=group, value=value, updated_by=user.id))
    audit(db, user, "settings.updated", "settings", group, f"Changed {group.replace('_', ' ')}", before=before, after=value, request=request)
    db.commit()
    return value


PLACES = {"home": "slide_seconds", "login_page": "seconds", "register_page": "seconds"}


class BackgroundIn(BaseModel):
    ids: list[UUID] = Field(max_length=20)
    seconds: int = Field(ge=3, le=5)
    effect: Literal["mix", "fade", "ripple"]


def background(db: Session, place: str) -> dict:
    g = get_group(db, place)
    return {"items": home_pictures(db) if place == "home" else pictures(db, g.image_id, g.image_ids), "seconds": getattr(g, PLACES[place]), "effect": g.transition if place == "home" else g.effect}


@router.get("/admin/backgrounds")
def backgrounds(_: User = Depends(require("content.manage")), db: Session = Depends(get_db)):
    """The changing pictures of the homepage, the sign-in page and the registration page. Without any words."""
    return {k: background(db, k) for k in PLACES}


@router.put("/admin/backgrounds/{place}")
def set_background(place: str, body: BackgroundIn, request: Request, user: User = Depends(require("content.manage")), db: Session = Depends(get_db)):
    """Only pictures, time and effect. The words of the page cannot change here."""
    if place not in PLACES:
        raise HTTPException(404, "Unknown settings group.")
    ids = [str(i) for i in dict.fromkeys(body.ids)]
    for i in ids:
        if not media_by_id(db, i):
            raise HTTPException(404, "Picture not found.")
    d = get_group(db, place).model_dump(mode="json")
    d[PLACES[place]] = body.seconds
    if place == "home":
        d |= {"image_ids": ids, "transition": body.effect}
    else:
        d |= {"image_id": ids[0] if ids else None, "image_ids": ids[1:], "effect": body.effect}
    write_settings(place, request, d, user, db)
    return background(db, place)


# ---------------------------------------------------------------- pictures
def store(db: Session, data: bytes, name: str, user: User, **meta) -> m.MediaAsset:
    r = images.process(data)
    st = get_storage()
    folder = f"media/{uuid4().hex}"
    try:
        for fname, (blob, mime) in r["files"].items():
            st.put(f"{folder}/{fname}", blob, mime)
    except Exception:
        raise HTTPException(502, "The picture could not be saved to storage. Check the storage settings and try again.")
    a = m.MediaAsset(storage_backend=st.name, storage_key=folder, original_name=name[:200], mime=r["mime"], width=r["width"], height=r["height"],
                     widths=r["widths"], size_bytes=len(data), uploaded_by=user.id, **meta)
    db.add(a)
    db.flush()
    return a


def read_upload(file: UploadFile) -> bytes:
    return file.file.read(images.MAX_BYTES + 1)


@router.get("/media/{media_id}/logo")
def serve_logo(media_id: UUID, db: Session = Depends(get_db)):
    """The logo without its empty white edge, so that all of it fits into the space of the page."""
    a = db.get(m.MediaAsset, media_id)
    data = get_storage(a.storage_backend).get(f"{a.storage_key}/{a.widths[-1]}.webp") if a and not a.deleted_at and a.is_public else None
    if data is None:
        raise HTTPException(404, "Picture not found.")
    return Response(images.fit_logo(data), media_type="image/png", headers={"Cache-Control": "public, max-age=86400, s-maxage=2592000", "Content-Disposition": "inline"})


@router.get("/media/{media_id}/{width}")
def serve(media_id: UUID, width: int, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    a = db.get(m.MediaAsset, media_id)
    hidden = not a or a.deleted_at or (not a.is_public and not user and not (a.category == "profile" and public_photo(db, a.id)))
    if hidden or (a.category == "receipt" and "finance.view" not in permissions_of(user)) or (a.category == "applicant" and "members.manage" not in permissions_of(user)):
        raise HTTPException(404, "Picture not found.")
    gated = a.in_gallery and width > 1280 and get_group(db, "visitors").downloads_members_only
    if gated and not insider(user):  # visitors see the picture, members get the full size
        width = 1280
        w = next((x for x in reversed(a.widths) if x <= width), a.widths[0])
    else:
        w = next((x for x in a.widths if x >= width), a.widths[-1])
    data = get_storage(a.storage_backend).get(f"{a.storage_key}/{w}.webp")
    if data is None:
        raise HTTPException(404, "Picture not found.")
    cache = "public, max-age=86400, s-maxage=2592000" if a.is_public and not gated else "private, max-age=3600" if user else "private, max-age=300"
    return Response(data, media_type="image/webp", headers={"Cache-Control": cache, "Content-Disposition": "inline"})


@router.get("/media/{media_id}/file/download")
def download_picture(media_id: UUID, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    """The largest size as a file. By default only for approved members who are signed in."""
    if get_group(db, "visitors").downloads_members_only and not insider(user):
        raise HTTPException(403 if user else 401, MEMBERS_ONLY)
    a = db.get(m.MediaAsset, media_id)
    if not a or a.deleted_at or not a.is_public:
        raise HTTPException(404, "Picture not found.")
    data = get_storage(a.storage_backend).get(f"{a.storage_key}/{a.widths[-1]}.webp")
    if data is None:
        raise HTTPException(404, "Picture not found.")
    return Response(data, media_type="image/webp", headers={"Cache-Control": "private, no-store", "Content-Disposition": f'attachment; filename="illuminatio-{str(a.id)[:8]}.webp"'})


@router.get("/admin/media")
def list_media(q: str = "", category: str = "", page: int = 1, album: str = "", _: User = Depends(require_any("media.manage", "content.manage", "news.manage")), db: Session = Depends(get_db)):
    A = m.MediaAsset
    s = select(A).where(A.deleted_at.is_(None), A.category.not_in(PRIVATE))
    if q:
        s = s.where(or_(A.title.icontains(q, autoescape=True), A.alt_text.icontains(q, autoescape=True)))
    if category:
        s = s.where(A.category == category)
    if album:
        s = s.where(A.album_id.is_(None), A.category != "logo") if album == "none" else s.where(cast(A.album_id, String) == album)
    rows = list(db.scalars(s.order_by(A.created_at.desc()).limit(49).offset((max(page, 1) - 1) * 48)))
    return {"items": [media_out(a) for a in rows[:48]], "more": len(rows) > 48}


@router.post("/admin/media", status_code=201)
def upload(request: Request, file: UploadFile = File(), title: str = Form("", max_length=160), alt_text: str = Form("", max_length=300),
           category: str = Form("general", pattern="^(general|logo|hero|login|register|event|news|people)$"),
           album_id: UUID | None = Form(None),
           user: User = Depends(require_any("media.manage", "content.manage", "news.manage")), db: Session = Depends(get_db)):
    rate_limit(db, f"upload:{user.id}", 120, 3600)
    if album_id and not db.get(m.Album, album_id):
        raise HTTPException(404, "This group of pictures does not exist.")
    more = {"album_id": album_id, "in_gallery": True} if album_id else {}
    a = store(db, read_upload(file), file.filename or "", user, **more, title=title if album_id else title or (file.filename or "Picture").rsplit(".", 1)[0][:160], alt_text=alt_text, category=category)
    audit(db, user, "media.uploaded", "media", a.id, a.title or a.original_name, request=request)
    db.commit()
    return media_out(a)


class MediaIn(BaseModel):
    title: str = Field(max_length=160)
    alt_text: str = Field(max_length=300)
    caption: str = Field(default="", max_length=300)
    category: str = Field(pattern="^(general|logo|hero|login|register|event|news|people)$")
    description: str = Field(default="", max_length=3000)
    taken_on: date | None = None
    place: str = Field(default="", max_length=160)
    credit: str = Field(default="", max_length=120)
    in_gallery: bool = False
    album_id: UUID | None = None

    @field_validator("taken_on", mode="before")
    @classmethod
    def no_date(cls, v):
        return v or None


@router.put("/admin/media/{media_id}")
def edit_media(media_id: UUID, body: MediaIn, request: Request, user: User = Depends(require("media.manage")), db: Session = Depends(get_db)):
    a = db.get(m.MediaAsset, media_id)
    if not a or a.deleted_at or a.category in PRIVATE:
        raise HTTPException(404, "Picture not found.")
    if body.album_id and not db.get(m.Album, body.album_id):
        raise HTTPException(404, "This group of pictures does not exist.")
    if body.in_gallery and not body.album_id:  # a photo in the gallery always comes with its information, its own or that of its group
        for k in ("title", "caption", "description"):
            if not getattr(body, k).strip():
                raise HTTPException(422, {"field": k, "message": "A photo in the gallery needs a title, a caption and a description."})
    before = jsonable(a)
    for k, v in body.model_dump().items():
        setattr(a, k, v)
    db.flush()
    audit(db, user, "media.updated", "media", a.id, a.title, before=before, after=jsonable(a), request=request)
    db.commit()
    return media_out(a)


@router.delete("/admin/media/{media_id}")
def delete_media(media_id: UUID, request: Request, user: User = Depends(require("media.manage")), db: Session = Depends(get_db)):
    """Pages that used the picture fall back to the built-in one. The file is kept, so this can be undone."""
    a = db.get(m.MediaAsset, media_id)
    if not a or a.deleted_at or a.category in PRIVATE:
        raise HTTPException(404, "Picture not found.")
    a.deleted_at = now()
    audit(db, user, "media.deleted", "media", a.id, a.title, before={"id": str(a.id)}, request=request)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- activity log and undo
PRIVATE_LOG = {"finance.": {"finance.view"}, "care.": {"care.feedback", "care.welfare", "care.safeguarding"}}


@router.get("/admin/audit")
def audit_list(q: str = "", page: int = 1, user: User = Depends(require("audit.view")), db: Session = Depends(get_db)):
    A = m.AuditLog
    s = select(A)
    # Money and private requests stay hidden from people who may not open those modules.
    mine = permissions_of(user)
    for start, need in PRIVATE_LOG.items():
        if not mine & need:
            s = s.where(~A.action.startswith(start))
    if q:
        s = s.where(or_(A.action.icontains(q, autoescape=True), A.summary.icontains(q, autoescape=True), A.actor_name.icontains(q, autoescape=True)))
    rows = list(db.scalars(s.order_by(A.id.desc()).limit(51).offset((max(page, 1) - 1) * 50)))
    can = lambda a: a.before is not None and (a.target_type in RESOURCES or a.target_type == "settings" or a.action == "media.deleted")
    return {"items": [{"id": a.id, "actor": a.actor_name, "action": a.action, "target": a.target_type, "summary": a.summary, "ip": a.ip,
                       "created_at": a.created_at, "can_undo": can(a)} for a in rows[:50]], "more": len(rows) > 50}


@router.post("/admin/audit/{log_id}/restore")
def restore(log_id: int, request: Request, user: User = Depends(require("audit.view")), db: Session = Depends(get_db)):
    """Put a setting, record or picture back to how it was before the logged change."""
    a = db.get(m.AuditLog, log_id)
    if not a or a.before is None:
        raise HTTPException(404, "There is nothing to undo here.")
    if a.target_type == "settings":
        return write_settings(a.target_id, request, dict(a.before), user, db)
    if a.action == "media.deleted":
        if "media.manage" not in permissions_of(user):
            raise HTTPException(403, "Your role does not allow this action.")
        asset = db.get(m.MediaAsset, UUID(a.target_id))
        if not asset:
            raise HTTPException(404, "This picture was removed forever. It cannot come back.")
        asset.deleted_at = None
        audit(db, user, "media.restored", "media", asset.id, asset.title, request=request)
        db.commit()
        return {"ok": True}
    r = RESOURCES.get(a.target_type)
    if not r:
        raise HTTPException(422, "This kind of change cannot be undone here.")
    if r.permission not in permissions_of(user):
        raise HTTPException(403, "Your role does not allow this action.")
    values = parse(r, {k: v for k, v in a.before.items() if k in r.schema.model_fields})
    obj = db.get(r.model, UUID(a.target_id))
    before = jsonable(obj) if obj else None
    if obj:
        for k, v in values.items():
            setattr(obj, k, v)
    else:
        obj = r.model(id=UUID(a.target_id), **values)
        db.add(obj)
    save(db)
    audit(db, user, "content.restored", a.target_type, obj.id, str(getattr(obj, r.label)), before=before, after=jsonable(obj), request=request)
    db.commit()
    return {"ok": True}
