"""The live room of a virtual rehearsal. The room shows who is there, the song, the beat and the words of the conductor.
It does not send voices: over the internet they arrive too late to sing together, so each singer sings with the recording."""
from datetime import timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import member, now
from ...models import User
from ...services.centres import OPEN
from .centres import find, lead
from .studio import practice_song

router = APIRouter(prefix="/virtual", tags=["Virtual rehearsal"])
V, AWAY = m.RoomVisit, 45  # after 45 seconds without a sign the seat is free


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def session(db: Session, sid: UUID, user: User, enter: bool = False) -> m.Record:
    r = find(db, "rehearsal", sid, user)
    if r.kind != "session":
        raise HTTPException(404, "This entry was not found.")
    if enter and not lead(user, "rehearsal"):
        if r.status not in ("approved", "running") or not r.starts_at or now() < r.starts_at - timedelta(minutes=30) or now() > r.ends_at + timedelta(hours=1):
            raise HTTPException(409, "The room opens 30 minutes before the rehearsal.")
    return r


def look(db: Session, r: m.Record, user: User) -> dict:
    since = now() - timedelta(seconds=AWAY)
    rows = db.execute(select(User).join(V, V.user_id == User.id).where(V.record_id == r.id, V.last_seen_at > since).order_by(V.joined_at)).scalars()
    s = db.get(m.RoomState, r.id)
    return {"now": now(), "people": [{"id": u.id, "name": u.profile.preferred_name if u.profile and u.profile.preferred_name else u.full_name, "voice": u.section.name if u.section else "", "photo_id": u.photo_id, "conductor": bool(s and s.updated_by == u.id), "me": u.id == user.id} for u in rows], "state": s.state if s else {}}


@router.get("/{sid}")
def room(sid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    r = session(db, sid, user, True)
    s = db.get(m.RoomState, r.id)
    song = (s.state.get("song_id") if s else None) or r.song_id
    place = db.get(m.Record, r.parent_id) if r.parent_id else None
    mine = db.scalar(select(V).where(V.record_id == r.id, V.user_id == user.id))
    return {"id": r.id, "title": r.title, "about": r.data.get("about", ""), "order": r.data.get("order", []), "call": r.data.get("call", ""), "bpm": r.data.get("bpm") or 72, "scene": (place.data.get("scene") if place else "") or "Church", "room": place.title if place else "", "seats": min((place.data.get("seats") if place else 0) or 12, 24), "starts_at": r.starts_at, "ends_at": r.ends_at,
            "lead": lead(user, "rehearsal"), "stars": mine.stars if mine else None, "song": practice_song(UUID(str(song)), user, db) if song and db.get(m.Song, UUID(str(song))) else None,
            "songs": [{"id": i, "title": t} for i, t in db.execute(select(m.Song.id, m.Song.title).order_by(m.Song.title).limit(500))] if lead(user, "rehearsal") else [], **look(db, r, user)}


@router.post("/{sid}/here")
def here(sid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    """Sent every few seconds. Time counts only while the room is open on the screen."""
    r = session(db, sid, user, True)
    v = db.scalar(select(V).where(V.record_id == r.id, V.user_id == user.id).with_for_update())
    if not v:
        db.add(V(record_id=r.id, user_id=user.id))
    else:
        gone = (now() - v.last_seen_at).total_seconds()
        v.seconds += int(gone) if gone <= AWAY else 0
        v.last_seen_at = now()
    try:
        db.commit()
    except Exception:  # the same person opened the room twice at the same moment
        db.rollback()
    return look(db, r, user)


class StateIn(In):
    song_id: UUID | None = None
    bpm: int = Field(default=72, ge=30, le=220)
    beats: int = Field(default=4, ge=2, le=6)
    playing: bool = False
    voice: Literal["", "Soprano", "Alto", "Tenor", "Bass"] = ""
    say: str = Field(default="", max_length=300)
    step: int = Field(default=0, ge=0, le=80)


@router.put("/{sid}/state")
def conduct(sid: UUID, body: StateIn, user: User = Depends(member), db: Session = Depends(get_db)):
    r = session(db, sid, user, True)
    if not lead(user, "rehearsal"):
        raise HTTPException(403, "Only the leader of the rehearsal conducts.")
    if body.song_id and not db.get(m.Song, body.song_id):
        raise HTTPException(422, {"field": "song_id", "message": "Choose from the list."})
    s = db.get(m.RoomState, r.id) or m.RoomState(record_id=r.id, state={})
    old = s.state
    # The beat starts a moment later, so that every phone hears of it before.
    again = body.playing and not (old.get("playing") and old.get("bpm") == body.bpm and old.get("beats") == body.beats and old.get("song_id") == (str(body.song_id) if body.song_id else None))
    s.state = {**body.model_dump(mode="json"), "from": ((now() + timedelta(seconds=6)).isoformat() if again else old.get("from")) if body.playing else None}
    s.updated_by = user.id
    db.add(s)
    if r.status == "approved":
        r.status = "running"
        db.add(m.RecordNote(record_id=r.id, user_id=user.id, kind="status", text="running"))
    db.commit()
    return look(db, r, user)


@router.post("/{sid}/leave")
def leave(sid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    v = db.scalar(select(V).where(V.record_id == sid, V.user_id == user.id))
    if v and (now() - v.last_seen_at).total_seconds() <= AWAY:
        v.seconds += int((now() - v.last_seen_at).total_seconds())
        v.last_seen_at = now() - timedelta(seconds=AWAY + 1)
        db.commit()
    return {"ok": True}


class OpinionIn(In):
    stars: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=600)


@router.post("/{sid}/opinion")
def opinion(sid: UUID, body: OpinionIn, user: User = Depends(member), db: Session = Depends(get_db)):
    r = session(db, sid, user)
    v = db.scalar(select(V).where(V.record_id == r.id, V.user_id == user.id))
    if not v:
        raise HTTPException(409, "Only people who were in the room can answer.")
    v.stars, v.comment = body.stars, body.comment
    db.commit()
    return {"ok": True}


@router.get("/{sid}/people")
def report(sid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    """Everybody sees how many came. Names and opinions are for the leaders; an opinion has no name."""
    r = session(db, sid, user)
    n, stars = db.execute(select(func.count(), func.avg(V.stars)).where(V.record_id == r.id)).one()
    boss = lead(user, "rehearsal")
    rows = db.execute(select(V, User).join(User, User.id == V.user_id).where(V.record_id == r.id).order_by(User.full_name)).all() if boss else []
    return {"count": n, "stars": round(float(stars), 1) if stars else None, "open": r.status in OPEN, "people": [{"name": u.full_name, "voice": u.section.name if u.section else "", "minutes": round(v.seconds / 60)} for v, u in rows], "comments": sorted(v.comment for v, _ in rows if v.comment)}
