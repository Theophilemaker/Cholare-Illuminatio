"""The video studio: upload to the YouTube channel of the choir, and private videos for signed-in people."""
import base64
import hashlib
import json
import secrets
from datetime import date
from typing import Literal
from urllib.parse import urlencode
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, current_user, is_leader, is_member, jsonable, permissions_of, rate_limit, require
from ...core.security import decrypt, encrypt
from ...models import User
from ...services import bucket
from ...services import youtube as yt
from ...services.notify import active_members, notify

router = APIRouter(prefix="/videos", tags=["Videos"])
CAN = require("music.manage")
OWNER = require("music.manage", "settings.manage")
COOKIE, V, P, U = "cims_youtube", m.Video, m.PrivateVideo, m.YouTubeUpload
Category = Literal["performance", "worship", "rehearsal", "family_practice", "tutorial", "special_event", "other"]
MAX_YOUTUBE, MAX_PRIVATE = 2 * 1024 ** 3, 2 * 1024 ** 3


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def fail(e: yt.YouTubeError) -> HTTPException:
    return HTTPException(502, str(e))


# ---------------------------------------------------------------- YouTube: connect the channel
@router.get("/studio")
def studio(user: User = Depends(CAN), db: Session = Depends(get_db)):
    c, ch = get_settings(), db.get(m.YouTubeChannel, 1)
    return {"youtube": {"set_up": bool(c.google_client_id and c.google_client_secret), "channel": ch.title if ch else "", "url": f"https://www.youtube.com/channel/{ch.channel_id}" if ch else "", "problem": ch.problem if ch else "",
                        "can_connect": "settings.manage" in permissions_of(user), "redirect": redirect_url()},
            "private_ready": bucket.ready(),
            "unfinished": [{"id": u.id, "title": u.title, "size": u.size, "sent": u.sent} for u in db.scalars(select(U).where(U.user_id == user.id, U.video_id.is_(None)).order_by(U.created_at.desc()).limit(5))]}


def redirect_url() -> str:
    return f"{get_settings().app_url}/api/videos/youtube/callback"


@router.get("/youtube/connect")
def connect(user: User = Depends(OWNER)):
    c = get_settings()
    if not (c.google_client_id and c.google_client_secret):
        raise HTTPException(503, "Google sign-in is not set up yet.")
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    q = {"client_id": c.google_client_id, "redirect_uri": redirect_url(), "response_type": "code", "scope": yt.SCOPE, "state": state, "access_type": "offline", "prompt": "consent",
         "code_challenge": base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode(), "code_challenge_method": "S256"}
    res = RedirectResponse(yt.AUTH + "?" + urlencode(q), 303)
    res.set_cookie(COOKIE, encrypt(json.dumps({"s": state, "v": verifier, "u": str(user.id)})), max_age=600, httponly=True, samesite="lax", secure=c.is_production, path="/api/videos/youtube")
    return res


@router.get("/youtube/callback")
def callback(request: Request, code: str = "", state: str = "", user: User = Depends(OWNER), db: Session = Depends(get_db)):
    def back(result: str) -> RedirectResponse:
        res = RedirectResponse(f"{get_settings().app_url}/dashboard/videos?youtube={result}", 303)
        res.delete_cookie(COOKIE, path="/api/videos/youtube")
        return res
    try:
        saved = json.loads(decrypt(request.cookies.get(COOKIE, "")))
    except (HTTPException, ValueError):
        return back("failed")
    if not code or saved["u"] != str(user.id) or not secrets.compare_digest(saved["s"], state):
        return back("failed")
    try:
        t = yt.exchange(code, saved["v"], redirect_url())
        if not t.get("refresh_token") or yt.SCOPE not in t.get("scope", "").split():
            return back("scope")
        ch = yt.channel(t["access_token"])
    except yt.YouTubeError as e:
        return back("no_channel" if "no YouTube channel" in str(e) else "api" if "Data API" in str(e) else "failed")
    db.merge(m.YouTubeChannel(id=1, channel_id=ch["id"], title=ch["title"], refresh_token_enc=encrypt(t["refresh_token"]), problem="", connected_by=user.id))
    audit(db, user, "youtube.connected", "youtube", ch["id"], ch["title"], request=request)
    db.commit()
    return back("ok")


@router.delete("/youtube")
def disconnect(request: Request, user: User = Depends(OWNER), db: Session = Depends(get_db)):
    ch = db.get(m.YouTubeChannel, 1)
    if ch:
        yt.revoke(ch.refresh_token_enc)
        audit(db, user, "youtube.disconnected", "youtube", ch.channel_id, ch.title, request=request)
        db.delete(ch)
        db.commit()
    return {"ok": True}


def token(db: Session) -> str:
    ch = db.get(m.YouTubeChannel, 1)
    if not ch:
        raise HTTPException(409, "Connect the YouTube channel first.")
    try:
        t = yt.access_token(ch.refresh_token_enc)
    except yt.YouTubeError as e:
        if "ended" in str(e):
            ch.problem = str(e)
            db.commit()
        raise fail(e)
    return t


# ---------------------------------------------------------------- YouTube: upload
class StartIn(Strict):
    title: str = Field(min_length=2, max_length=100, pattern=r"^[^<>]*$")
    description: str = Field(default="", max_length=4500, pattern=r"^[^<>]*$")
    category: Category = "performance"
    recorded_on: date | None = None
    privacy: Literal["public", "unlisted", "private"] = "public"
    for_kids: bool = False
    size: int = Field(gt=0, le=MAX_YOUTUBE)
    mime: str = Field(default="video/mp4", pattern=r"^video/[\w.+-]{2,40}$")
    permission: Literal[True]  # the people in the video and the owner of the music agree


@router.post("/youtube/uploads", status_code=201)
def begin(body: StartIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    rate_limit(db, "youtube:uploads", 50, 86400)
    t = token(db)
    try:
        session = yt.begin(t, body.title, body.description, body.privacy, body.for_kids, body.size, body.mime)
    except yt.YouTubeError as e:
        raise fail(e)
    u = U(user_id=user.id, title=body.title, description=body.description, category=body.category, recorded_on=body.recorded_on, wanted=body.privacy, session_enc=encrypt(session), size=body.size)
    db.add(u)
    db.flush()
    audit(db, user, "youtube.upload_started", "youtube", u.id, body.title, request=request)
    db.commit()
    return {"id": u.id, "part": yt.PART, "sent": 0}


def mine(db: Session, uid: UUID, user: User) -> U:
    u = db.scalar(select(U).where(U.id == uid, U.user_id == user.id).with_for_update())
    if not u:
        raise HTTPException(404, "This upload is not available.")
    return u


def step(db: Session, u: U, r: dict, user: User, request: Request) -> dict:
    u.sent = r["sent"]
    if "video" in r and not u.video_id:
        x = r["video"]
        # It is a draft on our website. A person looks at it and publishes it under Videos.
        v = V(title=u.title, description=u.description, category=u.category, recorded_on=u.recorded_on, youtube_id=x["id"], youtube_privacy=x.get("status", {}).get("privacyStatus", ""), is_published=False)
        db.add(v)
        db.flush()
        u.video_id = v.id
        audit(db, user, "youtube.uploaded", "videos", v.id, u.title, request=request)
    db.commit()
    v = db.get(V, u.video_id) if u.video_id else None
    return {"sent": u.sent, "size": u.size, "part": yt.PART, "done": bool(v), "youtube_id": v.youtube_id if v else "", "privacy": v.youtube_privacy if v else "", "wanted": u.wanted}


@router.put("/youtube/uploads/{uid}")
async def part(uid: UUID, start: int, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    if int(request.headers.get("content-length") or 0) > yt.PART:
        raise HTTPException(413, "This part is too large.")
    data = await request.body()
    from starlette.concurrency import run_in_threadpool

    def work():
        u = mine(db, uid, user)
        if u.video_id:
            return step(db, u, {"sent": u.size}, user, request)
        last = start + len(data) == u.size
        if start != u.sent or not data or start + len(data) > u.size or not (last or len(data) == yt.PART):
            raise HTTPException(409, "The parts do not fit together. Continue the upload.")
        try:
            return step(db, u, yt.send(decrypt(u.session_enc), data, start, u.size), user, request)
        except yt.YouTubeError as e:
            raise fail(e)
    return await run_in_threadpool(work)


@router.get("/youtube/uploads/{uid}")
def ask_where(uid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """After a lost connection: how much does YouTube have?"""
    u = mine(db, uid, user)
    if u.video_id:
        return step(db, u, {"sent": u.size}, user, request)
    try:
        return step(db, u, yt.where(decrypt(u.session_enc), u.size), user, request)
    except yt.YouTubeError as e:
        raise fail(e)


@router.delete("/youtube/uploads/{uid}")
def forget(uid: UUID, user: User = Depends(CAN), db: Session = Depends(get_db)):
    db.delete(mine(db, uid, user))
    db.commit()
    return {"ok": True}


@router.post("/youtube/refresh")
def refresh(_: User = Depends(CAN), db: Session = Depends(get_db)):
    """Asks YouTube who can watch each video now."""
    vs = {v.youtube_id: v for v in db.scalars(select(V).order_by(V.created_at.desc()).limit(50))}
    if not vs:
        return {"checked": 0, "private": []}
    try:
        have = yt.privacy_of(token(db), list(vs))
    except yt.YouTubeError as e:
        raise fail(e)
    for k, v in vs.items():
        v.youtube_privacy = have.get(k, "missing")
    db.commit()
    return {"checked": len(vs), "private": [v.title for v in vs.values() if v.is_published and v.youtube_privacy in ("private", "missing")]}


# ---------------------------------------------------------------- private videos
class PrivateIn(Strict):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=4000)
    category: Category = "rehearsal"
    recorded_on: date | None = None
    audience: Literal["members", "section", "family", "leaders", "people"] = "members"
    section_id: UUID | None = None
    family_id: UUID | None = None
    people_ids: list[UUID] = Field(default=[], max_length=300)


class PrivateNew(PrivateIn):
    size: int = Field(gt=0, le=MAX_PRIVATE)
    mime: Literal["video/mp4", "video/webm", "video/quicktime"]
    permission: Literal[True]


def may_watch(v: P, user: User) -> bool:
    if "music.manage" in permissions_of(user) and is_leader(user):
        return True
    return v.status == "ready" and is_member(user) and (v.audience == "members" or v.audience == "section" and v.section_id == user.section_id and user.section_id is not None or v.audience == "family" and v.family_id == user.family_id and user.family_id is not None
                                                        or v.audience == "leaders" and is_leader(user) or v.audience == "people" and str(user.id) in v.people_ids)


def out(v: P, user: User) -> dict:
    boss = "music.manage" in permissions_of(user)
    return {**jsonable(v, hide=("file_key", "created_by", "updated_at") + (() if boss else ("people_ids",))), "can_manage": boss}


def check(db: Session, body: PrivateIn) -> dict:
    if body.audience == "section" and not (body.section_id and db.get(m.VocalSection, body.section_id)):
        raise HTTPException(422, {"field": "section_id", "message": "Choose a voice from the list."})
    if body.audience == "family" and not (body.family_id and db.get(m.ChoirFamily, body.family_id)):
        raise HTTPException(422, {"field": "family_id", "message": "Choose a family from the list."})
    if body.audience == "people" and not body.people_ids:
        raise HTTPException(422, {"field": "people_ids", "message": "Choose at least one person."})
    d = body.model_dump(include=set(PrivateIn.model_fields))
    d["section_id"] = body.section_id if body.audience == "section" else None
    d["family_id"] = body.family_id if body.audience == "family" else None
    d["people_ids"] = [str(i) for i in body.people_ids] if body.audience == "people" else []
    return d


@router.get("/private")
def private_list(user: User = Depends(current_user), db: Session = Depends(get_db)):
    boss = "music.manage" in permissions_of(user)
    return {"ready": bucket.ready(), "can_manage": boss, "items": [out(v, user) for v in db.scalars(select(P).order_by(P.recorded_on.desc().nulls_last(), P.created_at.desc())) if may_watch(v, user)],
            "people": [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else ""} for u in sorted(active_members(db), key=lambda u: u.full_name)] if boss else []}


def need_bucket() -> None:
    if not bucket.ready():
        raise HTTPException(503, "The private video storage is not set up yet.")


@router.post("/private", status_code=201)
def private_new(body: PrivateNew, user: User = Depends(CAN), db: Session = Depends(get_db)):
    need_bucket()
    rate_limit(db, f"private-video:{user.id}", 30, 86400)
    key = f"private-videos/{uuid4().hex}.{ {'video/mp4': 'mp4', 'video/webm': 'webm', 'video/quicktime': 'mov'}[body.mime] }"
    v = P(**check(db, body), file_key=key, file_mime=body.mime, file_size=body.size, created_by=user.id)
    db.add(v)
    db.commit()
    return {"id": v.id, "url": bucket.upload_link(key, body.mime, body.size)}


def find(db: Session, vid: UUID) -> P:
    v = db.get(P, vid)
    if not v:
        raise HTTPException(404, "This video is not available.")
    return v


@router.post("/private/{vid}/finish")
def finish(vid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """Looks at the file itself before anyone can watch it."""
    v = find(db, vid)
    if v.status == "ready":
        return out(v, user)
    got = bucket.look(v.file_key)
    if not got:
        raise HTTPException(409, "The file did not arrive. Please upload it again.")
    size, head = got
    if size != v.file_size or not (head[4:8] == b"ftyp" or head[:4] == b"\x1aE\xdf\xa3"):
        bucket.remove(v.file_key)
        db.delete(v)
        db.commit()
        raise HTTPException(422, {"field": "file", "message": "Use an MP4, MOV or WebM video."})
    v.status = "ready"
    people = [u for u in active_members(db) if u.id != user.id and may_watch(v, u)]
    notify(db, people, f"New video: {v.title}", "", "/dashboard/videos")
    audit(db, user, "video.private_added", "private_video", v.id, v.title, request=request)
    db.commit()
    return out(v, user)


@router.get("/private/{vid}/watch")
def watch(vid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    v = db.get(P, vid)
    if not v or v.status != "ready" or not may_watch(v, user):
        raise HTTPException(404, "This video is not available.")
    need_bucket()
    return {"url": bucket.watch_link(v.file_key, "video/mp4" if v.file_mime == "video/quicktime" else v.file_mime), "seconds": bucket.LINK_SECONDS}


@router.put("/private/{vid}")
def private_edit(vid: UUID, body: PrivateIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    v = find(db, vid)
    for k, x in check(db, body).items():
        setattr(v, k, x)
    audit(db, user, "video.private_changed", "private_video", v.id, f"{v.title}: {v.audience}", request=request)
    db.commit()
    return out(v, user)


@router.delete("/private/{vid}")
def private_delete(vid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    v = find(db, vid)
    need_bucket()
    bucket.remove(v.file_key)
    audit(db, user, "video.private_deleted", "private_video", v.id, v.title, request=request)
    db.delete(v)
    db.commit()
    return {"ok": True}


@router.get("/storage")
def storage(_: User = Depends(require("developer.manage"))):
    return {"ready": bucket.ready(), "rules": bucket.cors_rules()}


@router.post("/storage/allow")
def allow(request: Request, user: User = Depends(require("developer.manage")), db: Session = Depends(get_db)):
    need_bucket()
    ok = bucket.allow_website()
    audit(db, user, "video.storage_prepared", "private_video", "", "ok" if ok else "by hand", request=request)
    db.commit()
    return {"ok": ok}
