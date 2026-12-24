"""Singing studio: exercises with pitch results, own recordings, practice tracks, notes on sheet music and concert programmes."""
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, jsonable, member, permissions_of, rate_limit, require
from ...models import User
from ...services import files
from ...services.groups import leads
from ...services.notify import active_members, for_person, notify, users_with
from .music import find as find_resource
from .music import lookups, sniff, teaches

router = APIRouter(prefix="/studio", tags=["Singing studio"])
X, S, V, N, T, I = m.VocalExercise, m.VocalResult, m.VoiceRecording, m.ScoreNote, m.TrackMark, m.ProgrammeItem
TEACH = require("music.teach")


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def my_singers(db: Session, user: User) -> set | None:
    """None = everybody. A voice leader sees the own voice."""
    if teaches(user):
        return None
    secs = {g.id for g in leads(db, user)["section"]}
    return {u.id for u in active_members(db) if u.section_id in secs} if secs else set()


# ---------------------------------------------------------------- vocal exercises
class ExerciseIn(In):
    title: str = Field(min_length=2, max_length=160)
    about: str = Field(default="", max_length=1000)
    notes: list[tuple[Annotated[int, Field(ge=36, le=96)], Annotated[float, Field(gt=0, le=8)]]] = Field(min_length=1, max_length=40)
    bpm: int = Field(default=72, ge=30, le=200)
    level: Literal["easy", "medium", "hard"] = "easy"
    section_id: UUID | None = None
    is_assigned: bool = False
    due_on: date | None = None
    is_published: bool = True


@router.get("/exercises")
def exercises(user: User = Depends(member), db: Session = Depends(get_db)):
    """My exercises with my best result, my history, and one simple recommendation."""
    boss = teaches(user)
    q = select(X).order_by(X.is_assigned.desc(), X.level, X.title)
    if not boss:
        q = q.where(X.is_published, or_(X.section_id.is_(None), X.section_id == user.section_id))
    mine = list(db.scalars(select(S).where(S.user_id == user.id).order_by(S.created_at.desc()).limit(200)))
    best, last = {}, {}
    for r in mine:
        best[r.exercise_id] = max(best.get(r.exercise_id, 0), r.score)
        last.setdefault(r.exercise_id, r.score)
    order = {"easy": 0, "medium": 1, "hard": 2}
    items = sorted(({**jsonable(x, hide=("created_by",)), "best": best.get(x.id), "last": last.get(x.id)} for x in db.scalars(q)), key=lambda x: (not x["is_assigned"], order[x["level"]], x["title"]))
    # The next step by a simple rule: first what was given and not tried, then the easiest one below 80.
    pick = next((x for x in items if x["is_assigned"] and x["best"] is None), None) or next((x for x in items if (x["best"] or 0) < 80), None)
    return {"items": items, "can_edit": boss, "can_see": boss or bool(leads(db, user)["section"]), "voice": user.section.name if user.section else "", "next": pick["id"] if pick else None,
            "history": [{"id": r.id, "title": r.title, "score": r.score, "rhythm": r.rhythm, "cents": r.cents, "created_at": r.created_at} for r in mine[:60]]}


def tell_exercise(db: Session, x, was: bool):
    if x.is_assigned and x.is_published and not was:
        notify(db, active_members(db, section_id=x.section_id), "New singing exercise", x.title, "/dashboard/vocal")


@router.post("/exercises", status_code=201)
def add_exercise(body: ExerciseIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    x = X(**{**body.model_dump(), "notes": [list(n) for n in body.notes]}, created_by=user.id)
    db.add(x)
    db.flush()
    tell_exercise(db, x, False)
    audit(db, user, "music.added", "music", x.id, x.title, request=request)
    db.commit()
    return {"id": x.id}


@router.put("/exercises/{xid}")
def edit_exercise(xid: UUID, body: ExerciseIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    x = db.get(X, xid)
    if not x:
        raise HTTPException(404, "This exercise no longer exists.")
    was = x.is_assigned and x.is_published
    for k, v in body.model_dump().items():
        setattr(x, k, [list(n) for n in v] if k == "notes" else v)
    tell_exercise(db, x, was)
    audit(db, user, "music.updated", "music", xid, x.title, request=request)
    db.commit()
    return {"ok": True}


@router.delete("/exercises/{xid}")
def drop_exercise(xid: UUID, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    x = db.get(X, xid)
    if x:
        audit(db, user, "music.deleted", "music", xid, x.title, before=jsonable(x), request=request)
        db.delete(x)
        db.commit()
    return {"ok": True}


class ResultIn(In):
    exercise_id: UUID
    timing: list[Annotated[int, Field(ge=-4000, le=4000)] | None] = Field(default=[], max_length=40)
    cents: list[Annotated[int, Field(ge=-1200, le=1200)] | None] = Field(min_length=1, max_length=40)


@router.post("/results", status_code=201)
def result(body: ResultIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """The phone measures, the server counts the points: 100 within 25 cents, none from 150 cents on or when nothing was heard."""
    rate_limit(db, f"sing:{user.id}", 120, 3600)
    x = db.get(X, body.exercise_id)
    if not x or len(body.cents) != len(x.notes):
        raise HTTPException(422, "This exercise has changed. Load the page again.")
    points = [0 if c is None else max(0, min(100, round(100 - (abs(c) - 25) * 0.8))) for c in body.cents]
    # Rhythm: full points within a tenth of a second, none from half a second on. A note that was not heard has none.
    heard_ = [t for t in body.timing if t is not None]
    on_time = [0 if t is None else max(0, min(100, round(100 - (abs(t) - 100) / 4))) for t in body.timing] if heard_ and len(body.timing) == len(x.notes) else []
    r = S(user_id=user.id, exercise_id=x.id, title=x.title, score=round(sum(points) / len(points)), cents=body.cents, timing=body.timing if on_time else [], rhythm=round(sum(on_time) / len(on_time)) if on_time else None)
    db.add(r)
    db.commit()
    return {"score": r.score, "points": points, "rhythm": r.rhythm, "on_time": on_time}


@router.get("/singers")
def singers(user: User = Depends(member), db: Session = Depends(get_db)):
    """Averages of the last results. Voice leaders see only their voice."""
    who = my_singers(db, user)
    if who == set():
        raise HTTPException(403, "Your role does not allow this page.")
    rows = {}
    for r in db.scalars(select(S).order_by(S.created_at.desc()).limit(5000)):
        rows.setdefault(r.user_id, []).append(r)
    out = []
    for u in sorted(active_members(db), key=lambda u: u.full_name):
        if who is None or u.id in who:
            x = rows.get(u.id, [])
            out.append({"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "tries": len(x), "now": round(sum(r.score for r in x[:5]) / len(x[:5])) if x else None,
                        "before": round(sum(r.score for r in x[5:10]) / len(x[5:10])) if len(x) > 5 else None, "last": x[0].created_at if x else None})
    return out


# ---------------------------------------------------------------- my voice: recordings
def rec_out(r, names: dict, songs: dict) -> dict:
    return {**jsonable(r, hide=("file_backend", "file_key", "file_name", "feedback_by")), "song": songs.get(r.song_id), "name": names.get(r.user_id, ""), "by": names.get(r.feedback_by, "")}


@router.get("/voice")
def voice(user: User = Depends(member), db: Session = Depends(get_db)):
    names, (songs, _) = dict(db.execute(select(User.id, User.full_name)).all()), lookups(db)
    who = my_singers(db, user)
    q = select(V).where(V.is_shared, V.user_id != user.id).order_by(V.created_at.desc()).limit(100)
    return {"mine": [rec_out(r, names, songs) for r in db.scalars(select(V).where(V.user_id == user.id).order_by(V.created_at.desc()))],
            "shared": [rec_out(r, names, songs) for r in db.scalars(q) if who is None or r.user_id in who], "leads": who is None or bool(who)}


def sound(d: bytes):
    if d[:4] == b"\x1aE\xdf\xa3":
        return "audio/webm", "webm"
    k = sniff(d)
    return k if k and k[0].startswith("audio/") else None


@router.post("/voice", status_code=201)
def record(file: UploadFile = File(), title: str = Form(min_length=1, max_length=160), note: str = Form("", max_length=1000), song_id: UUID | None = Form(None), is_shared: bool = Form(False), user: User = Depends(member), db: Session = Depends(get_db)):
    rate_limit(db, f"voice:{user.id}", 20, 3600)
    if db.scalar(select(func.count()).select_from(V).where(V.user_id == user.id)) >= 30:
        raise HTTPException(409, "You can keep 30 recordings. Delete an old one first.")
    if song_id and not db.get(m.Song, song_id):
        song_id = None
    r = V(user_id=user.id, title=title.strip(), note=note.strip(), song_id=song_id, is_shared=is_shared, **files.store(file, "voices", sound, "Use a recording of this page, or an MP3, M4A, OGG or WAV file."))
    db.add(r)
    if is_shared:
        tell_leaders(db, user, r)
    db.commit()
    return {"id": r.id}


def tell_leaders(db: Session, user: User, r):
    own = [db.get(User, i) for i in ((user.section.leader_id, user.section.assistant_id) if user.section else ()) if i and i != user.id]
    notify(db, own or [u for u in users_with(db, "music.teach") if u.id != user.id], "A member shares a recording with you", f"{user.full_name}: {r.title}", "/dashboard/voice")


def own_rec(db: Session, rid: UUID, user: User):
    r = db.get(V, rid)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "This recording is not available.")
    return r


@router.post("/voice/{rid}/share")
def share(rid: UUID, body: dict, user: User = Depends(member), db: Session = Depends(get_db)):
    r = own_rec(db, rid, user)
    new = body.get("shared") is True
    if new and not r.is_shared:
        tell_leaders(db, user, r)
    r.is_shared = new
    db.commit()
    return {"ok": True}


@router.delete("/voice/{rid}")
def drop_rec(rid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    r = own_rec(db, rid, user)
    key = r.file_backend, r.file_key
    db.delete(r)
    db.commit()
    files.discard(*key)
    return {"ok": True}


def heard(db: Session, rid: UUID, user: User):
    r, who = db.get(V, rid), my_singers(db, user)
    if not r or not (r.user_id == user.id or (r.is_shared and (who is None or r.user_id in who))):
        raise HTTPException(404, "This recording is not available.")
    return r


@router.get("/voice/{rid}/file")
def play(rid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    return files.send_file(heard(db, rid, user), request)


class FeedbackIn(In):
    text: str = Field(min_length=2, max_length=2000)


@router.post("/voice/{rid}/feedback")
def feedback(rid: UUID, body: FeedbackIn, user: User = Depends(member), db: Session = Depends(get_db)):
    r = heard(db, rid, user)
    if r.user_id == user.id:
        raise HTTPException(403, "Another person must do this.")
    r.feedback, r.feedback_by = body.text, user.id
    notify(db, [db.get(User, r.user_id)], "You have feedback on your recording", r.title, "/dashboard/voice")
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- practice tracks
@router.get("/songs")
def practice_songs(user: User = Depends(member), db: Session = Depends(get_db)):
    """Songs with at least one recording in the library."""
    R = m.MusicResource
    n = dict(db.execute(select(R.song_id, func.count()).where(R.kind == "audio", R.is_published, R.file_key != "", R.song_id.is_not(None)).group_by(R.song_id)).all())
    return [{"id": s.id, "title": s.title, "composer": s.composer, "difficulty": s.difficulty, "tracks": n[s.id]} for s in db.scalars(select(m.Song).where(m.Song.id.in_(n)).order_by(m.Song.title))]


@router.get("/songs/{sid}")
def practice_song(sid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    s, R = db.get(m.Song, sid), m.MusicResource
    if not s:
        raise HTTPException(404, "This song is not available.")
    _, secs = lookups(db)
    rows = list(db.scalars(select(R).where(R.song_id == sid, R.is_published).order_by(R.title)))
    used = {u.resource_id for u in db.scalars(select(m.ResourceUse).where(m.ResourceUse.user_id == user.id, m.ResourceUse.done_at.is_not(None)))}
    return {"id": s.id, "title": s.title, "composer": s.composer, "skills": s.skills, "guidance": s.guidance, "my_section": user.section.name if user.section else "",
            "tracks": [{"id": r.id, "title": r.title, "section": secs.get(r.section_id), "mine": bool(r.section_id and r.section_id == user.section_id), "done": r.id in used} for r in rows if r.kind == "audio" and r.file_key],
            "can_time": teaches(user), "lyrics": [{"id": r.id, "title": r.title, "body": r.body, "timing": r.timing} for r in rows if r.kind == "lyrics" and r.body], "sheets": [{"id": r.id, "title": r.title, "section": secs.get(r.section_id), "timing": r.timing} for r in rows if r.kind == "sheet" and r.file_mime == "application/pdf"],
            "marks": [{"id": x.id, "seconds": x.seconds, "label": x.label} for x in db.scalars(select(T).where(T.song_id == sid, T.user_id == user.id).order_by(T.seconds))]}


class TimingIn(In):
    timing: list[tuple[Annotated[float, Field(ge=0, le=7200)], Annotated[int, Field(ge=0, le=2000)]]] = Field(max_length=500)


@router.put("/timing/{rid}")
def save_timing(rid: UUID, body: TimingIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    """At which second each line of the words, or each page of the score, begins."""
    r = find_resource(db, rid, user)
    if r.kind not in ("lyrics", "sheet"):
        raise HTTPException(422, "Only words and sheet music can follow a recording.")
    r.timing = [list(x) for x in sorted(body.timing)]
    audit(db, user, "music.updated", "music", rid, r.title, request=request)
    db.commit()
    return {"timing": r.timing}


class MarkIn(In):
    seconds: float = Field(ge=0, le=7200)
    label: str = Field(min_length=1, max_length=120)


@router.post("/songs/{sid}/marks", status_code=201)
def add_mark(sid: UUID, body: MarkIn, user: User = Depends(member), db: Session = Depends(get_db)):
    if db.scalar(select(func.count()).select_from(T).where(T.song_id == sid, T.user_id == user.id)) >= 50:
        raise HTTPException(409, "You have 50 marks in this song. Delete one first.")
    db.add(T(song_id=sid, user_id=user.id, **body.model_dump()))
    db.commit()
    return practice_song(sid, user, db)["marks"]


@router.delete("/songs/{sid}/marks/{mid}")
def drop_mark(sid: UUID, mid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    x = db.get(T, mid)
    if x and x.user_id == user.id:
        db.delete(x)
        db.commit()
    return practice_song(sid, user, db)["marks"]


# ---------------------------------------------------------------- notes on sheet music
class NoteIn(In):
    page: int = Field(ge=1, le=500)
    kind: Literal["note", "mark", "bookmark"]
    x: float = Field(default=0, ge=0, le=1)
    y: float = Field(default=0, ge=0, le=1)
    w: float = Field(default=0, ge=0, le=1)
    words: str = Field(default="", max_length=500)
    is_public: bool = False


def reading(u) -> int | None:
    """Percent of the pages that were on the screen."""
    return round(100 * min(len(u.pages), u.page_count) / u.page_count) if u and u.page_count else None


@router.get("/scores")
def scores(user: User = Depends(member), db: Session = Depends(get_db)):
    songs, secs = lookups(db)
    R = m.MusicResource
    n = dict(db.execute(select(N.resource_id, func.count()).where(N.user_id == user.id).group_by(N.resource_id)).all())
    P, U = m.ResourcePerson, m.ResourceUse
    given = {p.resource_id: p for p in db.scalars(select(P).where(P.user_id == user.id))}
    use = {u.resource_id: u for u in db.scalars(select(U).where(U.user_id == user.id))}
    rows = db.scalars(select(R).where(R.kind == "sheet", R.file_mime == "application/pdf", *([] if teaches(user) else [R.is_published])).order_by(R.title))
    return [{"id": r.id, "title": r.title, "song": songs.get(r.song_id), "section": secs.get(r.section_id), "notes": n.get(r.id, 0), "level": r.level, "given": r.id in given, "due_on": given[r.id].due_on if r.id in given else None, "read": reading(use.get(r.id))} for r in rows]


@router.get("/scores/{rid}")
def score(rid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    r = find_resource(db, rid, user)
    names = dict(db.execute(select(User.id, User.full_name)).all())
    u = db.get(m.ResourceUse, (rid, user.id))
    return {"id": r.id, "title": r.title, "can_publish": teaches(user), "read": reading(u), "last_page": u.last_page if u else 0, "notes": [{**jsonable(x, hide=("user_id", "resource_id")), "mine": x.user_id == user.id, "by": names.get(x.user_id, "") if x.user_id != user.id else ""}
                                                                               for x in db.scalars(select(N).where(N.resource_id == rid, or_(N.user_id == user.id, N.is_public)).order_by(N.page, N.y))]}


class PageIn(In):
    page: int = Field(ge=1, le=500)
    pages: int = Field(ge=1, le=500)


@router.post("/scores/{rid}/read")
def read_page(rid: UUID, body: PageIn, user: User = Depends(member), db: Session = Depends(get_db)):
    find_resource(db, rid, user)
    U = m.ResourceUse
    db.execute(insert(U).values(resource_id=rid, user_id=user.id).on_conflict_do_nothing())
    u = db.scalar(select(U).where(U.resource_id == rid, U.user_id == user.id).with_for_update())
    u.pages, u.page_count, u.last_page = sorted({p for p in [*u.pages, body.page] if p <= body.pages}), body.pages, min(body.page, body.pages)
    db.commit()
    return {"read": reading(u)}


class GiveIn(In):
    user_ids: list[UUID] = Field(max_length=200)
    due_on: date | None = None


@router.get("/scores/{rid}/people")
def given_to(rid: UUID, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    find_resource(db, rid, user)
    P, U = m.ResourcePerson, m.ResourceUse
    given = {p.user_id: p for p in db.scalars(select(P).where(P.resource_id == rid))}
    use = {u.user_id: u for u in db.scalars(select(U).where(U.resource_id == rid))}
    return [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "given": u.id in given, "due_on": given[u.id].due_on if u.id in given else None, "read": reading(use.get(u.id)), "done": bool(u.id in use and use[u.id].done_at)}
            for u in sorted(active_members(db), key=lambda u: u.full_name)]


@router.put("/scores/{rid}/people")
def give_to(rid: UUID, body: GiveIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    r, P = find_resource(db, rid, user), m.ResourcePerson
    people = {u.id: u for u in active_members(db)}
    if set(body.user_ids) - set(people):
        raise HTTPException(422, {"field": "user_ids", "message": "Choose active members from the list."})
    if not r.is_published and body.user_ids:
        raise HTTPException(409, "Publish this material first, so that the person can open it.")
    old = {p.user_id: p for p in db.scalars(select(P).where(P.resource_id == rid))}
    for k, p in old.items():
        if k not in body.user_ids:
            db.delete(p)
        else:
            p.due_on = body.due_on
    new = [k for k in dict.fromkeys(body.user_ids) if k not in old]
    db.add_all(P(resource_id=rid, user_id=k, due_on=body.due_on, given_by=user.id) for k in new)
    notify(db, [people[k] for k in new if k != user.id], "You have sheet music to learn", r.title, "/dashboard/scores")
    audit(db, user, "music.given", "music", rid, r.title, request=request)
    db.commit()
    return given_to(rid, user, db)


@router.post("/scores/{rid}/notes", status_code=201)
def add_note(rid: UUID, body: NoteIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """Own notes are private. Only music leaders can show a note to everybody."""
    find_resource(db, rid, user)
    if body.is_public and not teaches(user):
        raise HTTPException(403, "Your role does not allow this action.")
    if body.kind == "note" and not body.words:
        raise HTTPException(422, {"field": "words", "message": "Write something first."})
    if db.scalar(select(func.count()).select_from(N).where(N.resource_id == rid, N.user_id == user.id)) >= 300:
        raise HTTPException(409, "There are too many notes on this sheet. Delete some first.")
    db.add(N(resource_id=rid, user_id=user.id, **body.model_dump()))
    db.commit()
    return score(rid, user, db)


@router.delete("/scores/{rid}/notes/{nid}")
def drop_note(rid: UUID, nid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    x = db.get(N, nid)
    if x and (x.user_id == user.id or (x.is_public and teaches(user))):
        db.delete(x)
        db.commit()
    return score(rid, user, db)


# ---------------------------------------------------------------- programmes of concerts and Masses
STATUS = Literal["not_started", "learning", "practice", "improve", "rehearsal", "approved"]
STEPS = ("not_started", "learning", "practice", "improve", "rehearsal", "approved")
KINDS = ("concert", "mass", "competition", "celebration", "outreach", "event", "retreat", "reunion")


class ItemIn(In):
    id: UUID | None = None
    song_id: UUID | None = None
    title: str = Field(min_length=1, max_length=200)
    status: STATUS = "not_started"
    target_on: date | None = None
    responsible_id: UUID | None = None
    needs: str = Field(default="", max_length=1000)


class ProgrammeIn(In):
    items: list[ItemIn] = Field(max_length=60)


def plans(user: User) -> bool:
    return bool({"music.teach", "events.manage"} & permissions_of(user))


@router.get("/programmes")
def programmes(user: User = Depends(member), db: Session = Depends(get_db)):
    Ev = m.Event
    s = select(Ev).where(Ev.kind.in_(KINDS), Ev.starts_at > func.now() - func.make_interval(0, 0, 0, 400), Ev.status.in_(["published", "draft"] if plans(user) else ["published"]))
    if not plans(user):
        s = s.where(for_person(Ev, user))
    rows = {}
    for i in db.scalars(select(I)):
        rows.setdefault(i.event_id, []).append(i.status)
    return [{"id": e.id, "title": e.title, "starts_at": e.starts_at, "venue": e.venue, "songs": len(rows.get(e.id, [])), "ready": sum(x in ("rehearsal", "approved") for x in rows.get(e.id, []))} for e in db.scalars(s.order_by(Ev.starts_at.desc()).limit(80))]


def programme_event(db: Session, eid: UUID, user: User):
    e = db.get(m.Event, eid)
    if not e or (not plans(user) and (e.status != "published" or not db.scalar(select(m.Event.id).where(m.Event.id == eid, for_person(m.Event, user))))):
        raise HTTPException(404, "Activity not found.")
    return e


@router.get("/programmes/{eid}")
def programme(eid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    e = programme_event(db, eid, user)
    songs = {s.id: s for s in db.scalars(select(m.Song))}
    names, secs = dict(db.execute(select(User.id, User.full_name)).all()), list(db.scalars(select(m.VocalSection).order_by(m.VocalSection.position)))
    mine = [str(g.id) for g in leads(db, user)["section"]]
    boss = plans(user)
    row = lambda i: {**jsonable(i, hide=("event_id",)), "responsible": names.get(i.responsible_id, ""), "composer": songs[i.song_id].composer if i.song_id in songs else "", "language": songs[i.song_id].language if i.song_id in songs else "",
                     "guidance": songs[i.song_id].guidance if i.song_id in songs else ""}
    return {"event": {"id": e.id, "title": e.title, "starts_at": e.starts_at, "venue": e.venue}, "items": [row(i) for i in db.scalars(select(I).where(I.event_id == eid).order_by(I.position))], "sections": [{"id": s.id, "name": s.name} for s in secs],
            "can_edit": boss, "can_approve": teaches(user), "my_sections": [str(s.id) for s in secs] if teaches(user) else mine,
            "people": [{"id": u.id, "name": u.full_name} for u in sorted(active_members(db), key=lambda u: u.full_name)] if boss else [], "songs": [{"id": s.id, "title": s.title} for s in sorted(songs.values(), key=lambda s: s.title)] if boss else []}


@router.put("/programmes/{eid}")
def save_programme(eid: UUID, body: ProgrammeIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """Order, songs and work. Only music leaders give the last approval of a song."""
    if not plans(user):
        raise HTTPException(403, "Your role does not allow this action.")
    e = programme_event(db, eid, user)
    old = {i.id: i for i in db.scalars(select(I).where(I.event_id == eid).with_for_update())}
    people = {u.id: u for u in active_members(db)}
    songs = set(db.scalars(select(m.Song.id)))
    keep = set()
    for n, x in enumerate(body.items):
        i = old.get(x.id) if x.id else None
        if (x.song_id and x.song_id not in songs) or (x.responsible_id and x.responsible_id not in people):
            raise HTTPException(422, "Choose songs and people from the list.")
        if x.status == "approved" and not teaches(user) and not (i and i.status == "approved" and i.song_id == x.song_id):
            raise HTTPException(403, "Only the Director of Music approves a song for the performance.")
        told = i.responsible_id if i else None
        i = i or I(event_id=eid)
        i.position = n
        for k, v in x.model_dump(exclude={"id"}).items():
            setattr(i, k, v)
        db.add(i)
        db.flush()
        keep.add(i.id)
        if x.responsible_id and x.responsible_id not in (told, user.id):
            notify(db, [people[x.responsible_id]], "You prepare a song of the programme", f"{x.title}. {e.title}", "/dashboard/programmes")
    for k, i in old.items():
        if k not in keep:
            db.delete(i)
    audit(db, user, "programme.saved", "event", eid, e.title, request=request)
    db.commit()
    return programme(eid, user, db)


class ReadyIn(In):
    section_id: UUID
    status: Literal["not_started", "learning", "practice", "improve", "rehearsal"]


@router.put("/programmes/{eid}/items/{iid}/voice")
def voice_ready(eid: UUID, iid: UUID, body: ReadyIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """A voice leader says how far the voice is."""
    programme_event(db, eid, user)
    if not teaches(user) and body.section_id not in {g.id for g in leads(db, user)["section"]}:
        raise HTTPException(403, "Your role does not allow this action.")
    i = db.scalar(select(I).where(I.id == iid, I.event_id == eid).with_for_update())
    if not i:
        raise HTTPException(404, "This song is not in the programme any more.")
    i.voices = {**i.voices, str(body.section_id): body.status}
    db.commit()
    return programme(eid, user, db)


