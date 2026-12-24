"""Connections with other systems: keys with limits, a small API with approved data only, signed messages and a log."""
import secrets
import time
from datetime import timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...ai.provider import check_base_url
from ...core.config import get_settings
from ...core.db import SessionLocal, get_db
from ...core.deps import audit, client_ip, now, permissions_of, rate_limit, require, require_any
from ...core.security import encrypt, token_hash
from ...models import User
from ...services import bucket, hooks
from ...services.centres import OPEN
from ...services.notify import active_members, notify, users_with
from ...services.site import get_group, local_now
from .centres import clean, kind_of, note
from .site import visible_events, visible_news

C, L, W, D = m.ApiClient, m.ApiCall, m.Webhook, m.WebhookDelivery
SCOPES = {"events": "Public activities", "songs": "Public song list", "news": "Public news", "partners": "Published partner choirs", "heritage": "Published archive", "numbers": "Numbers of the choir, without names", "requests": "Send collaboration requests"}


# ================================================================ version 1 of the API
class Logged(APIRoute):
    """Writes every call into the log: who, what, the answer and the time. Never the key or the content."""
    def get_route_handler(self):
        go = super().get_route_handler()

        async def handler(request: Request) -> Response:
            t, status = time.monotonic(), 500
            try:
                r = await go(request)
                status = r.status_code
                return r
            except HTTPException as e:
                status = e.status_code
                raise
            finally:
                cid = getattr(request.state, "api_client", None)
                if cid or status == 401:
                    try:
                        with SessionLocal() as db:
                            db.add(L(client_id=cid, method=request.method, path=request.url.path[:200], status=status, ms=int((time.monotonic() - t) * 1000)))
                            db.commit()
                    except Exception:  # the log must never stop an answer
                        pass
        return handler


api = APIRouter(prefix="/v1", tags=["API version 1"], route_class=Logged)


def key(scope: str):
    def check(request: Request, db: Session = Depends(get_db)) -> m.ApiClient:
        token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
        if not token.startswith("cims_"):
            rate_limit(db, f"apibad:{client_ip(request)}", 60, 3600)
            raise HTTPException(401, "Send your key: Authorization: Bearer cims_…")
        c = db.scalar(select(C).where(C.key_hash == token_hash(token)))
        if not c or c.status != "active" or (c.expires_on and c.expires_on < local_now(db).date()):
            rate_limit(db, f"apibad:{client_ip(request)}", 60, 3600)
            raise HTTPException(401, "This key is not valid, or it was stopped.")
        request.state.api_client = c.id
        if scope not in c.scopes:
            raise HTTPException(403, f"This key may not use: {scope}")
        cid = c.id
        rate_limit(db, f"api:{cid}", c.per_hour, 3600)
        c = db.get(C, cid)
        if not c.last_used_at or c.last_used_at < now() - timedelta(minutes=5):
            c.last_used_at = now()
            db.commit()
        return c
    return check


@api.get("")
def about(db: Session = Depends(get_db)):
    """What this API offers. No key is needed here."""
    return {"name": f"{get_group(db, 'identity').name} API", "version": "1", "documentation": f"{get_settings().app_url}/api-guide", "scopes": SCOPES}


def event_out(e: m.Event) -> dict:
    return {"id": e.id, "title": e.title, "kind": e.kind, "summary": e.summary, "starts_at": e.starts_at, "ends_at": e.ends_at, "venue": e.venue, "status": e.status}


@api.get("/events")
def events(_: m.ApiClient = Depends(key("events")), db: Session = Depends(get_db)):
    """Public activities from today on, at most 100."""
    return {"items": [event_out(e) for e in db.scalars(visible_events().where(m.Event.starts_at >= now() - timedelta(hours=6)).order_by(m.Event.starts_at).limit(100))]}


@api.get("/songs")
def songs(_: m.ApiClient = Depends(key("songs")), db: Session = Depends(get_db)):
    """Public song list, without words or notes."""
    return {"items": [{"id": s.id, "title": s.title, "composer": s.composer, "arranger": s.arranger, "language": s.language, "category": s.category, "voices": s.voice_parts} for s in db.scalars(select(m.Song).where(m.Song.is_public).order_by(m.Song.title).limit(500))]}


@api.get("/news")
def news(_: m.ApiClient = Depends(key("news")), db: Session = Depends(get_db)):
    """The last 30 public articles."""
    return {"items": [{"id": n.id, "title": n.title, "summary": n.summary, "published_on": n.published_on, "url": f"{get_settings().app_url}/news/{n.slug}"} for n in db.scalars(visible_news(db).limit(30))]}


def published(db: Session, centre: str, kind: str, keys: tuple) -> dict:
    R = m.Record
    return {"items": [{"id": r.id, "title": r.title, **{k: r.data.get(k, "") for k in keys}} for r in db.scalars(select(R).where(R.centre == centre, R.kind == kind, R.is_public, R.status.in_(OPEN)).order_by(R.title).limit(500))]}


@api.get("/partners")
def partners(_: m.ApiClient = Depends(key("partners")), db: Session = Depends(get_db)):
    """Partner choirs that a leader published. Never contact details."""
    return published(db, "network", "partner", ("country", "city", "tradition", "website", "about"))


@api.get("/heritage")
def heritage(_: m.ApiClient = Depends(key("heritage")), db: Session = Depends(get_db)):
    """The archive, only entries that may be shared."""
    return published(db, "heritage", "item", ("type", "country", "language", "tradition", "composer", "period", "background", "rights", "source"))


@api.get("/numbers")
def numbers(_: m.ApiClient = Depends(key("numbers")), db: Session = Depends(get_db)):
    """Counts only."""
    people = active_members(db)
    return {"members": len(people), "voices": {s.name: sum(u.section_id == s.id for u in people) for s in db.scalars(select(m.VocalSection).order_by(m.VocalSection.position))}, "coming_public_activities": db.scalar(select(func.count()).select_from(visible_events().where(m.Event.starts_at >= now()).subquery()))}


class RequestIn(BaseModel):
    choir: str = Field(min_length=2, max_length=200)
    country: str = Field(min_length=2, max_length=80)
    city: str = Field(default="", max_length=120)
    person: str = Field(min_length=2, max_length=120)
    email: EmailStr
    website: str = Field(default="", max_length=300)
    message: str = Field(min_length=5, max_length=4000)


@api.post("/collaboration-requests", status_code=201)
def send_request(body: RequestIn, c: m.ApiClient = Depends(key("requests")), db: Session = Depends(get_db)):
    """Another platform sends the wish of a choir. A leader answers it in CIMS."""
    k = kind_of("network", "request")
    r = m.Record(centre="network", kind="request", title=body.choir, data=clean(k, body.model_dump(exclude={"choir"}), {}, False, True), status="waiting")
    db.add(r)
    db.flush()
    note(db, r, None, "note", f"API: {c.name}")
    notify(db, users_with(db, "outreach.manage"), f"To decide: {r.title}"[:160], "", f"/dashboard/centre/network?open={r.id}")
    db.commit()
    return {"id": r.id, "status": "waiting"}


@api.get("/calendar.ics")
def ical(db: Session = Depends(get_db)):
    """Public activities for Google Calendar, Outlook or a phone. No key is needed."""
    esc = lambda s: (s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")  # noqa: E731
    z = lambda t: t.strftime("%Y%m%dT%H%M%SZ")  # noqa: E731
    from datetime import UTC
    name, url = get_group(db, "identity").name, get_settings().app_url
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CIMS//Chorale Illuminatio//EN", f"X-WR-CALNAME:{esc(name)}"]
    for e in db.scalars(visible_events().where(m.Event.starts_at >= now() - timedelta(days=60)).order_by(m.Event.starts_at).limit(300)):
        a = e.starts_at.astimezone(UTC)
        out += ["BEGIN:VEVENT", f"UID:{e.id}@cims", f"DTSTAMP:{z(e.updated_at.astimezone(UTC))}", f"DTSTART:{z(a)}", f"DTEND:{z((e.ends_at or e.starts_at + timedelta(hours=2)).astimezone(UTC))}", f"SUMMARY:{esc(e.title)}", f"LOCATION:{esc(e.venue)}", f"DESCRIPTION:{esc(e.summary)}", f"URL:{url}/activities/events/{e.id}", f"STATUS:{'CANCELLED' if e.status == 'cancelled' else 'CONFIRMED'}", "END:VEVENT"]

    def fold(line: str) -> str:
        """A line has at most 75 bytes; the rest continues on the next line."""
        parts, cur = [], b""
        for ch in line:
            c = ch.encode()
            if len(cur) + len(c) > 74:
                parts.append(cur.decode())
                cur = b" "
            cur += c
        return "\r\n".join([*parts, cur.decode()])
    return Response("\r\n".join(fold(x) for x in [*out, "END:VCALENDAR"]) + "\r\n", media_type="text/calendar; charset=utf-8", headers={"Cache-Control": "public, max-age=900"})


# ================================================================ the centre in the dashboard
router = APIRouter(prefix="/connect", tags=["Connections"])
SEE, ADMIN = require_any("developer.manage", "settings.manage"), require("developer.manage")


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def services(db: Session) -> list[dict]:
    """The real state. "Ready" means that the settings are there; it does not prove that the other side answers."""
    c, G = get_settings(), m.YouTubeChannel
    yt = db.get(G, 1)
    return [{"name": n, "about": a, "ok": bool(ok), "url": u} for n, a, ok, u in (
        ("Google sign-in", "People sign in with a Google account.", c.google_client_id and c.google_client_secret, ""), ("Microsoft sign-in", "People sign in with a Microsoft account.", c.microsoft_client_id and c.microsoft_client_secret, ""),
        ("Email", "Confirmations, new passwords and news.", c.smtp_configured, "/dashboard/admin/developer"), ("YouTube", "Upload of videos to the channel of the choir.", yt and not yt.problem, "/dashboard/admin/videos"), ("AI service", "Assistants, agents and plans.", db.scalar(select(m.AIProvider.id).where(m.AIProvider.is_enabled, m.AIProvider.model != "").limit(1)), "/dashboard/admin/ai"),
        ("Private storage", "Private videos and backups.", bucket.ready(), "/dashboard/admin/developer"), ("Calendar link", "Public activities in Google Calendar, Outlook or a phone.", True, "/api/v1/calendar.ics"), ("Payments", "There is no payment service. Money is recorded in Finance.", False, "/dashboard/finance"))]


@router.get("")
def centre(user: User = Depends(SEE), db: Session = Depends(get_db)):
    db.execute(delete(L).where(L.created_at < now() - timedelta(days=60)))
    db.commit()
    clients = list(db.scalars(select(C).order_by(C.created_at.desc())))
    calls = dict(db.execute(select(L.client_id, func.count()).where(L.created_at > now() - timedelta(days=30)).group_by(L.client_id)).all())
    nm, tz, first = {c.id: c.name for c in clients}, str(local_now(db).tzinfo), local_now(db).date() - timedelta(days=13)
    d = func.date(func.timezone(tz, L.created_at))
    per = {a: (b, f) for a, b, f in db.execute(select(d, func.count(), func.count().filter(L.status >= 400)).where(L.created_at > now() - timedelta(days=15)).group_by(d)).all()}
    log = lambda *w: [{"id": x.id, "client": nm.get(x.client_id, ""), "method": x.method, "path": x.path, "status": x.status, "ms": x.ms, "at": x.created_at} for x in db.scalars(select(L).where(*w).order_by(L.created_at.desc()).limit(25))]  # noqa: E731
    week = L.created_at > now() - timedelta(days=30)
    hk = list(db.scalars(select(W).order_by(W.created_at)))
    hn = {w.id: w.name for w in hk}
    return {"admin": "developer.manage" in permissions_of(user), "scopes": SCOPES, "events": {k: v for k, v in hooks.EVENTS.items() if k != "test"}, "services": services(db), "address": f"{get_settings().app_url}/api/v1",
            "clients": [{k: getattr(c, k) for k in ("id", "name", "contact", "purpose", "scopes", "per_hour", "status", "key_start", "expires_on", "last_used_at", "created_at")} | {"calls": calls.get(c.id, 0)} for c in clients],
            "webhooks": [{"id": w.id, "name": w.name, "url": w.url, "events": w.events, "is_active": w.is_active} for w in hk],
            "deliveries": [{"id": x.id, "webhook": hn.get(x.webhook_id, ""), "event": x.event, "status": x.status, "code": x.code, "attempts": x.attempts, "at": x.created_at} for x in db.scalars(select(D).order_by(D.created_at.desc()).limit(25))],
            "calls": log(), "failed": log(L.status >= 400), "days": [{"day": x, "all": per.get(x, (0, 0))[0], "failed": per.get(x, (0, 0))[1]} for x in (first + timedelta(days=i) for i in range(14))],
            "numbers": {"services": sum(s["ok"] for s in services(db)), "clients": sum(c.status == "active" for c in clients), "waiting": sum(c.status == "waiting" for c in clients), "calls": db.scalar(select(func.count()).select_from(L).where(week)), "failed": db.scalar(select(func.count()).select_from(L).where(week, L.status >= 400)), "webhooks": sum(w.is_active for w in hk)}}


class ClientIn(In):
    name: str = Field(min_length=2, max_length=120)
    contact: str = Field(min_length=3, max_length=200)
    purpose: str = Field(min_length=5, max_length=600)
    scopes: list[Literal["events", "songs", "news", "partners", "heritage", "numbers", "requests"]] = Field(min_length=1, max_length=7)
    per_hour: int = Field(default=300, ge=10, le=5000)
    expires_on: str | None = Field(default=None, max_length=10)


def the_client(db: Session, cid: UUID) -> m.ApiClient:
    c = db.get(C, cid)
    if not c:
        raise HTTPException(404, "This entry was not found.")
    return c


def fill(c: m.ApiClient, b: ClientIn) -> None:
    from datetime import date
    for k in ("name", "contact", "purpose", "per_hour"):
        setattr(c, k, getattr(b, k))
    c.scopes = sorted(set(b.scopes))
    try:
        c.expires_on = date.fromisoformat(b.expires_on) if b.expires_on else None
    except ValueError:
        raise HTTPException(422, {"field": "expires_on", "message": "Check the date."})


@router.post("/clients", status_code=201)
def register(body: ClientIn, request: Request, user: User = Depends(SEE), db: Session = Depends(get_db)):
    """A leader registers another system. It has no key until the Admin approves it."""
    c = C(created_by=user.id)
    fill(c, body)
    db.add(c)
    db.flush()
    audit(db, user, "api.registered", "api_client", c.id, c.name, request=request)
    notify(db, [u for u in users_with(db, "developer.manage") if u.id != user.id], f"To decide: {c.name}"[:160], "", "/dashboard/connections")
    db.commit()
    return centre(user, db)


@router.put("/clients/{cid}")
def edit(cid: UUID, body: ClientIn, request: Request, user: User = Depends(ADMIN), db: Session = Depends(get_db)):
    c = the_client(db, cid)
    fill(c, body)
    audit(db, user, "api.changed", "api_client", c.id, f"{c.name}: {', '.join(c.scopes)}", request=request)
    db.commit()
    return centre(user, db)


class StepIn(In):
    action: Literal["approve", "new_key", "stop", "delete"]


@router.post("/clients/{cid}")
def step(cid: UUID, body: StepIn, request: Request, user: User = Depends(ADMIN), db: Session = Depends(get_db)):
    c, token = the_client(db, cid), None
    if body.action in ("approve", "new_key"):  # the key is shown once; the old one stops at the same moment
        if (body.action == "approve") == (c.status == "active"):
            raise HTTPException(409, "This was already decided. Refresh the page.")
        token = "cims_" + secrets.token_urlsafe(32)
        c.key_hash, c.key_start, c.status, c.approved_by = token_hash(token), token[:11], "active", user.id
    elif body.action == "stop":
        c.status, c.key_hash = "stopped", None
    audit(db, user, f"api.{body.action}", "api_client", c.id, c.name, request=request)
    if body.action == "delete":
        if c.status == "active":
            raise HTTPException(409, "Stop it first. Then it can be deleted.")
        db.delete(c)
    db.commit()
    return centre(user, db) | {"key": token}


class HookIn(In):
    name: str = Field(min_length=2, max_length=120)
    url: str = Field(max_length=500)
    events: list[Literal["event.published", "event.cancelled", "news.published", "partner.published"]] = Field(min_length=1, max_length=4)
    is_active: bool = True


@router.post("/webhooks", status_code=201)
def add_hook(body: HookIn, request: Request, user: User = Depends(ADMIN), db: Session = Depends(get_db)):
    secret = "whsec_" + secrets.token_urlsafe(24)
    try:
        url = check_base_url(body.url)
    except HTTPException as e:
        raise HTTPException(422, {"field": "url", "message": e.detail["message"]})
    w = W(name=body.name, url=url, events=sorted(set(body.events)), is_active=body.is_active, secret_enc=encrypt(secret), created_by=user.id)
    db.add(w)
    db.flush()
    audit(db, user, "webhook.added", "webhook", w.id, w.name, request=request)
    db.commit()
    return centre(user, db) | {"secret": secret}


def the_hook(db: Session, wid: UUID) -> m.Webhook:
    w = db.get(W, wid)
    if not w:
        raise HTTPException(404, "This entry was not found.")
    return w


class HookStep(In):
    action: Literal["on", "off", "test", "delete"]


@router.post("/webhooks/{wid}")
def hook_step(wid: UUID, body: HookStep, request: Request, user: User = Depends(ADMIN), db: Session = Depends(get_db)):
    w = the_hook(db, wid)
    if body.action == "test":
        rate_limit(db, f"hooktest:{wid}", 10, 3600)
        w = the_hook(db, wid)
        if not w.is_active:
            raise HTTPException(409, "Switch it on first.")
        hooks.emit(db, "test", {"message": "Hello from CIMS"}, only=w.id)
    elif body.action == "delete":
        db.delete(w)
    else:
        w.is_active = body.action == "on"
    audit(db, user, f"webhook.{body.action}", "webhook", wid, w.name, request=request)
    db.commit()
    db.expire_all()
    return centre(user, db)


@router.post("/deliveries/{did}")
def again(did: UUID, user: User = Depends(ADMIN), db: Session = Depends(get_db)):
    x = db.get(D, did)
    if not x or x.status == "sent":
        raise HTTPException(409, "This was already decided. Refresh the page.")
    rate_limit(db, f"hookagain:{did}", 5, 3600)
    x = db.get(D, did)
    hooks.deliver(db, x)
    db.commit()
    return centre(user, db)
