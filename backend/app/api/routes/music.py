"""Music learning centre: library, SATB areas, practice planner, quizzes, rehearsal plans and the Maestro's feedback."""
import json
import re
import unicodedata
from datetime import date, timedelta
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ... import models as m
from ...ai.assistants import COMMON
from ...ai.provider import AIUnavailable, ask
from ...core.db import get_db
from ...core.deps import audit, jsonable, member, now, permissions_of, rate_limit, require
from ...models import User
from ...schemas import VideoIn
from ...services.groups import leads
from ...services.notify import for_person, reaches, active_members, notify
from ...services.site import local_now
from ...services.storage import get_storage

router = APIRouter(prefix="/music", tags=["Music learning"])
R, U = m.MusicResource, m.ResourceUse
Level = Literal["easy", "medium", "hard"]
MAX_FILE = 4 * 1024 * 1024
TEACH = require("music.teach")


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def teaches(user: User) -> bool:
    return "music.teach" in permissions_of(user)


def lookups(db: Session) -> tuple[dict, dict]:
    return (dict(db.execute(select(m.Song.id, m.Song.title)).all()), dict(db.execute(select(m.VocalSection.id, m.VocalSection.name)).all()))


# ---------------------------------------------------------------- library
def _yt(v: str) -> str:
    return VideoIn.yt(v) if v else ""


class ResourceIn(In):
    kind: Literal["sheet", "audio", "lyrics", "video", "lesson", "exercise"]
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=2000)
    body: str = Field(default="", max_length=40000)
    objectives: str = Field(default="", max_length=2000)
    topic: Literal["song", "theory", "notation", "rhythm", "breathing", "warmup", "technique", "terminology"] = "song"
    level: Level = "easy"
    song_id: UUID | None = None
    section_id: UUID | None = None
    youtube_id: Annotated[str, AfterValidator(_yt)] = ""
    is_assigned: bool = False
    due_on: date | None = None
    rights_note: str = Field(default="", max_length=300)
    is_published: bool = False


def out(r: R, songs: dict, secs: dict, use: m.ResourceUse | None, full: bool = False) -> dict:
    hide = ("file_backend", "file_key", "created_by") + (() if full else ("body",))
    return {**jsonable(r, hide=hide), "song": songs.get(r.song_id), "section": secs.get(r.section_id), "has_file": bool(r.file_key), "done": bool(use and use.done_at)}


def visible(user: User):
    return select(R) if teaches(user) else select(R).where(R.is_published)


@router.get("/resources")
def resources(kind: str = "", section: str = "", topic: str = "", song: UUID | None = None, q: str = "", page: int = 1, user: User = Depends(member), db: Session = Depends(get_db)):
    s = visible(user)
    if kind:
        s = s.where(R.kind.in_(kind.split(",")))
    if section:
        try:
            s = s.where(or_(R.section_id == UUID(section), R.section_id.is_(None)))
        except ValueError:
            raise HTTPException(422, "Unknown section.")
    if topic:
        s = s.where(R.topic == topic)
    if song:
        s = s.where(R.song_id == song)
    if q:
        s = s.outerjoin(m.Song, m.Song.id == R.song_id).where(or_(R.title.icontains(q, autoescape=True), m.Song.title.icontains(q, autoescape=True), m.Song.composer.icontains(q, autoescape=True)))
    total = db.scalar(select(func.count()).select_from(s.subquery()))
    songs, secs = lookups(db)
    use = {u.resource_id: u for u in db.scalars(select(U).where(U.user_id == user.id))}
    rows = db.scalars(s.order_by(R.is_assigned.desc(), R.created_at.desc()).limit(50).offset((max(page, 1) - 1) * 50))
    return {"total": total, "items": [out(r, songs, secs, use.get(r.id)) for r in rows]}


def find(db: Session, rid: UUID, user: User) -> R:
    r = db.get(R, rid)
    if not r or not (r.is_published or teaches(user)):
        raise HTTPException(404, "This material is not available.")
    return r


def touch(db: Session, rid: UUID, uid: UUID) -> None:
    db.execute(insert(U).values(resource_id=rid, user_id=uid, opened=1, last_opened_at=now())
               .on_conflict_do_update(index_elements=[U.resource_id, U.user_id], set_={"opened": U.opened + 1, "last_opened_at": now()}))
    db.commit()


@router.get("/resources/{rid}")
def resource(rid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    r = find(db, rid, user)
    touch(db, rid, user.id)
    return out(r, *lookups(db), db.get(U, (rid, user.id)), True)


@router.post("/resources/{rid}/done")
def done(rid: UUID, body: dict, user: User = Depends(member), db: Session = Depends(get_db)):
    find(db, rid, user)
    value = now() if body.get("done") is True else None
    db.execute(insert(U).values(resource_id=rid, user_id=user.id, done_at=value).on_conflict_do_update(index_elements=[U.resource_id, U.user_id], set_={"done_at": value}))
    db.commit()
    return {"done": bool(value)}


def announce(db: Session, r: R, was: bool) -> None:
    if r.is_published and r.is_assigned and not was:
        notify(db, active_members(db, section_id=r.section_id), f"New lesson: {r.title}", f"Due {r.due_on:%d %B %Y}" if r.due_on else "", "/dashboard/music")


@router.post("/resources", status_code=201)
def add(body: ResourceIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    r = R(**body.model_dump(), created_by=user.id)
    db.add(r)
    db.flush()
    announce(db, r, False)
    audit(db, user, "music.added", "music", r.id, r.title, request=request)
    db.commit()
    return out(r, *lookups(db), None, True)


@router.put("/resources/{rid}")
def edit(rid: UUID, body: ResourceIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    r = find(db, rid, user)
    was = r.is_published and r.is_assigned
    for k, v in body.model_dump().items():
        setattr(r, k, v)
    announce(db, r, was)
    audit(db, user, "music.updated", "music", r.id, r.title, request=request)
    db.commit()
    return out(r, *lookups(db), None, True)


@router.delete("/resources/{rid}")
def remove(rid: UUID, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    r = find(db, rid, user)
    folder, backend = r.file_key.rsplit("/", 1)[0] if r.file_key else "", r.file_backend
    audit(db, user, "music.deleted", "music", r.id, r.title, request=request)
    db.delete(r)
    db.commit()
    if folder:
        get_storage(backend).delete_folder(folder)
    return {"ok": True}


def sniff(d: bytes) -> tuple[str, str] | None:
    """Decide by the real content, never by the file name."""
    if d[:5] == b"%PDF-":
        return "application/pdf", "pdf"
    if d[:3] == b"ID3" or (len(d) > 2 and d[0] == 0xFF and d[1] & 0xE0 == 0xE0 and d[1] & 0x06 != 0):
        return "audio/mpeg", "mp3"
    if d[4:8] == b"ftyp" and d[8:11] in (b"M4A", b"mp4", b"iso", b"M4B", b"das"):
        return "audio/mp4", "m4a"
    if d[:4] == b"OggS":
        return "audio/ogg", "ogg"
    if d[:4] == b"RIFF" and d[8:12] == b"WAVE":
        return "audio/wav", "wav"
    return None


@router.put("/resources/{rid}/file")
def upload(rid: UUID, request: Request, file: UploadFile = File(), user: User = Depends(TEACH), db: Session = Depends(get_db)):
    rate_limit(db, f"upload:{user.id}", 120, 3600)
    r = find(db, rid, user)
    data = file.file.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise HTTPException(413, "This file is larger than 4 MB. Save the recording as MP3 with lower quality, or split the PDF.")
    kind = sniff(data)
    if not kind:
        raise HTTPException(422, "Upload a PDF, MP3, M4A, OGG or WAV file.")
    st, old, old_backend = get_storage(), r.file_key, r.file_backend
    k = f"music/{uuid4().hex}/file.{kind[1]}"
    try:
        st.put(k, data, kind[0])
    except Exception:
        raise HTTPException(502, "The file could not be saved to storage. Please try again.")
    name = re.sub(r"[^\w .()-]", "", (file.filename or "").rsplit(".", 1)[0]).strip()[:150] or "file"
    r.file_backend, r.file_key, r.file_mime, r.file_size, r.file_name = st.name, k, kind[0], len(data), f"{name}.{kind[1]}"
    audit(db, user, "music.file", "music", r.id, f"{r.title}: {r.file_name}", request=request)
    db.commit()
    if old:
        get_storage(old_backend).delete_folder(old.rsplit("/", 1)[0])
    return out(r, *lookups(db), None, True)


@router.get("/resources/{rid}/file")
def download(rid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    r = find(db, rid, user)
    data = get_storage(r.file_backend).get(r.file_key) if r.file_key else None
    if data is None:
        raise HTTPException(404, "There is no file here.")
    from urllib.parse import quote
    head = {"Cache-Control": "private, max-age=3600", "Accept-Ranges": "bytes", "Content-Disposition": f"inline; filename*=UTF-8''{quote(r.file_name)}"}
    # iPhones play audio only when parts of a file can be requested.
    rng = re.fullmatch(r"bytes=(\d*)-(\d*)", request.headers.get("range", ""))
    if rng and any(rng.groups()):
        a, b = rng.groups()
        start = int(a) if a else max(len(data) - int(b), 0)
        end = min(int(b), len(data) - 1) if a and b else len(data) - 1
        if start > end:
            return Response(status_code=416, headers={"Content-Range": f"bytes */{len(data)}"})
        return Response(data[start:end + 1], 206, head | {"Content-Range": f"bytes {start}-{end}/{len(data)}"}, r.file_mime)
    return Response(data, media_type=r.file_mime, headers=head)


# ---------------------------------------------------------------- my learning page
def recommend(db: Session, user: User, songs: dict, secs: dict, use: dict) -> list[dict]:
    """Up to four things that fit this person, each with its reason. Simple rules, no AI: songs of the next rehearsals, weak quizzes, own goals, own voice."""
    A, E = m.QuizAttempt, m.Event
    soon = set(db.scalars(select(m.RehearsalItem.song_id).join(E, E.id == m.RehearsalItem.event_id).where(E.status == "published", E.starts_at > now(), E.starts_at < now() + timedelta(days=30), m.RehearsalItem.song_id.is_not(None),
                                                                                                    or_(m.RehearsalItem.section_id.is_(None), m.RehearsalItem.section_id == user.section_id))))
    last: dict = {}
    for cat, score, total in db.execute(select(Q.category, A.score, A.total).join(Q, Q.id == A.quiz_id).where(A.user_id == user.id).order_by(A.created_at)):
        last[cat] = score / total if total else 1
    weak = {c for c, r in last.items() if r < 0.7}
    words = {w for g in db.scalars(select(m.PracticeGoal.title).where(m.PracticeGoal.user_id == user.id, m.PracticeGoal.progress < 100)) for w in g.lower().split() if len(w) > 3}
    rows = []
    for r in db.scalars(select(R).where(R.is_published, ~R.is_assigned, or_(R.section_id.is_(None), R.section_id == user.section_id)).order_by(R.created_at.desc()).limit(400)):
        if use.get(r.id) and use[r.id].done_at:
            continue
        why = ("For a song of the next rehearsals", 4) if r.song_id in soon else ("Your last quiz on this topic was difficult", 3) if r.topic in weak else ("Fits one of your goals", 2) if words & set(r.title.lower().split()) \
            else ("For your voice", 1) if r.section_id and r.section_id == user.section_id else None
        if why:
            rows.append((-why[1], {"easy": 0, "medium": 1}.get(r.level, 2), {**out(r, songs, secs, use.get(r.id)), "why": why[0]}))
    return [x for *_, x in sorted(rows, key=lambda x: x[:2])[:4]]


@router.get("/overview")
def overview(user: User = Depends(member), db: Session = Depends(get_db)):
    songs, secs = lookups(db)
    use = {u.resource_id: u for u in db.scalars(select(U).where(U.user_id == user.id))}
    today, S, A = local_now(db).date(), m.PracticeSession, m.QuizAttempt
    lessons = list(db.scalars(select(R).where(R.is_published, R.is_assigned, or_(R.section_id.is_(None), R.section_id == user.section_id)).order_by(R.due_on.nulls_last(), R.created_at)))
    monday = today - timedelta(days=today.weekday())
    weeks = []
    for i in range(7, -1, -1):
        a = monday - timedelta(weeks=i)
        weeks.append({"from": a, "minutes": db.scalar(select(func.coalesce(func.sum(S.minutes), 0)).where(S.user_id == user.id, S.practised_on >= a, S.practised_on < a + timedelta(days=7)))})
    names = dict(db.execute(select(User.id, User.full_name)).all())
    return {"recommended": recommend(db, user, songs, secs, use), "section": {"id": user.section_id, "name": secs.get(user.section_id)} if user.section_id else None,
            "lessons": [{**out(r, songs, secs, use.get(r.id)), "late": bool(r.due_on and r.due_on < today and not (use.get(r.id) and use[r.id].done_at))} for r in lessons],
            "goals": [jsonable(g) for g in db.scalars(select(m.PracticeGoal).where(m.PracticeGoal.user_id == user.id).order_by(m.PracticeGoal.progress == 100, m.PracticeGoal.target_on.nulls_last()))],
            "slots": [jsonable(x) for x in db.scalars(select(m.PracticeSlot).where(m.PracticeSlot.user_id == user.id).order_by(m.PracticeSlot.weekday))],
            "sessions": [jsonable(x) for x in db.scalars(select(S).where(S.user_id == user.id).order_by(S.practised_on.desc(), S.created_at.desc()).limit(20))], "weeks": weeks,
            "attempts": [{"quiz": t, "score": a.score, "total": a.total, "created_at": a.created_at} for a, t in
                         db.execute(select(A, m.Quiz.title).join(m.Quiz, m.Quiz.id == A.quiz_id).where(A.user_id == user.id).order_by(A.created_at.desc()).limit(20))],
            "feedback": [{"text": f.text, "by": names.get(f.author_id, ""), "created_at": f.created_at} for f in
                         db.scalars(select(m.MusicFeedback).where(m.MusicFeedback.user_id == user.id).order_by(m.MusicFeedback.created_at.desc()).limit(20))]}


class GoalIn(In):
    title: str = Field(min_length=2, max_length=200)
    target_on: date | None = None
    progress: int = Field(default=0, ge=0, le=100)


def mine(db: Session, model, oid: UUID, user: User):
    o = db.get(model, oid)
    if not o or o.user_id != user.id:
        raise HTTPException(404, "Not found.")
    return o


@router.post("/goals", status_code=201)
def add_goal(body: GoalIn, user: User = Depends(member), db: Session = Depends(get_db)):
    if db.scalar(select(func.count()).select_from(m.PracticeGoal).where(m.PracticeGoal.user_id == user.id)) >= 50:
        raise HTTPException(409, "You have 50 goals. Delete an old one first.")
    db.add(m.PracticeGoal(user_id=user.id, **body.model_dump()))
    db.commit()
    return {"ok": True}


@router.put("/goals/{gid}")
def edit_goal(gid: UUID, body: GoalIn, user: User = Depends(member), db: Session = Depends(get_db)):
    g = mine(db, m.PracticeGoal, gid, user)
    for k, v in body.model_dump().items():
        setattr(g, k, v)
    db.commit()
    return {"ok": True}


@router.delete("/goals/{gid}")
def drop_goal(gid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    db.delete(mine(db, m.PracticeGoal, gid, user))
    db.commit()
    return {"ok": True}


class SlotIn(In):
    weekday: int = Field(ge=0, le=6)
    minutes: int = Field(ge=5, le=300)
    focus: str = Field(default="", max_length=200)


class PlanIn(In):
    slots: list[SlotIn] = Field(max_length=21)


@router.put("/plan")
def save_plan(body: PlanIn, user: User = Depends(member), db: Session = Depends(get_db)):
    db.execute(delete(m.PracticeSlot).where(m.PracticeSlot.user_id == user.id))
    db.add_all(m.PracticeSlot(user_id=user.id, **s.model_dump()) for s in body.slots)
    db.commit()
    return {"ok": True}


class SessionIn(In):
    practised_on: date
    minutes: int = Field(ge=1, le=600)
    note: str = Field(default="", max_length=500)


@router.post("/sessions", status_code=201)
def add_session(body: SessionIn, user: User = Depends(member), db: Session = Depends(get_db)):
    today = local_now(db).date()
    if not today - timedelta(days=60) <= body.practised_on <= today:
        raise HTTPException(422, {"field": "practised_on", "message": "Choose a day in the last 60 days."})
    db.add(m.PracticeSession(user_id=user.id, **body.model_dump()))
    db.commit()
    return {"ok": True}


@router.delete("/sessions/{sid}")
def drop_session(sid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    db.delete(mine(db, m.PracticeSession, sid, user))
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- quizzes
class QuestionIn(In):
    kind: Literal["choice", "truefalse", "short"]
    prompt: str = Field(min_length=3, max_length=500)
    options: list[Annotated[str, Field(min_length=1, max_length=300)]] = Field(default=[], max_length=6)
    answers: list[Annotated[str, Field(min_length=1, max_length=300)]] = Field(min_length=1, max_length=10)
    explanation: str = Field(default="", max_length=800)

    @model_validator(mode="after")
    def fits(self):
        if self.kind == "truefalse":
            self.options = ["True", "False"]
        if self.kind == "short":
            self.options = []
        elif len(self.options) < 2 or len(set(self.options)) != len(self.options):
            raise ValueError("Give at least two different choices")
        elif len(self.answers) != 1 or self.answers[0] not in self.options:
            raise ValueError("Mark one of the choices as the right answer")
        return self


class QuizIn(In):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=2000)
    category: Literal["theory", "song", "vocal"] = "theory"
    level: Level = "easy"
    section_id: UUID | None = None
    is_published: bool = False
    questions: list[QuestionIn] = Field(min_length=1, max_length=50)


Q, A = m.Quiz, m.QuizAttempt


@router.get("/quizzes")
def quizzes(user: User = Depends(member), db: Session = Depends(get_db)):
    s = select(Q) if teaches(user) else select(Q).where(Q.is_published, or_(Q.section_id.is_(None), Q.section_id == user.section_id))
    _, secs = lookups(db)
    best = {q: (b, n) for q, b, n in db.execute(select(A.quiz_id, func.max(func.floor(A.score * 100.0 / A.total)), func.count()).where(A.user_id == user.id).group_by(A.quiz_id))}
    return [{**jsonable(q, hide=("created_by",)), "section": secs.get(q.section_id), "count": len(q.questions), "best": int(best[q.id][0]) if q.id in best else None, "tries": best.get(q.id, (None, 0))[1]}
            for q in db.scalars(s.order_by(Q.created_at.desc()).limit(200))]


def get_quiz(db: Session, qid: UUID, user: User) -> Q:
    q = db.get(Q, qid)
    if not q or not (teaches(user) or (q.is_published and q.section_id in (None, user.section_id))):
        raise HTTPException(404, "This quiz is not available.")
    return q


@router.get("/quizzes/{qid}")
def quiz(qid: UUID, edit: bool = False, user: User = Depends(member), db: Session = Depends(get_db)):
    q = get_quiz(db, qid, user)
    show = edit and teaches(user)
    return {**jsonable(q, hide=("created_by",)), "questions": [{"id": x.id, "kind": x.kind, "prompt": x.prompt, "options": x.options} | ({"answers": x.answers, "explanation": x.explanation} if show else {}) for x in q.questions]}


def plain(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^\w#♯♭ ]", " ", s.lower()).split())


@router.post("/quizzes/{qid}/submit")
def submit(qid: UUID, body: dict[UUID, Annotated[str, Field(max_length=300)]], user: User = Depends(member), db: Session = Depends(get_db)):
    q = get_quiz(db, qid, user)
    rate_limit(db, f"quiz:{user.id}", 40, 3600)
    result, score = [], 0
    for x in q.questions:
        given = body.get(x.id, "").strip()
        ok = given in x.answers if x.kind != "short" else bool(given) and plain(given) in {plain(a) for a in x.answers}
        score += ok
        result.append({"id": x.id, "ok": ok, "answer": x.answers[0], "explanation": x.explanation})
    db.add(A(quiz_id=q.id, user_id=user.id, score=score, total=len(q.questions)))
    db.commit()
    return {"score": score, "total": len(q.questions), "result": result}


def fill(db: Session, q: Q, body: QuizIn) -> None:
    for k, v in body.model_dump(exclude={"questions"}).items():
        setattr(q, k, v)
    q.questions = [m.QuizQuestion(position=i, **x.model_dump()) for i, x in enumerate(body.questions)]


@router.post("/quizzes", status_code=201)
def add_quiz(body: QuizIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    q = Q(created_by=user.id, questions=[])
    fill(db, q, body)
    db.add(q)
    db.flush()
    audit(db, user, "quiz.created", "quiz", q.id, q.title, request=request)
    db.commit()
    return {"id": q.id}


@router.put("/quizzes/{qid}")
def edit_quiz(qid: UUID, body: QuizIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    q = get_quiz(db, qid, user)
    fill(db, q, body)
    audit(db, user, "quiz.updated", "quiz", q.id, q.title, request=request)
    db.commit()
    return {"id": q.id}


@router.delete("/quizzes/{qid}")
def drop_quiz(qid: UUID, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    q = get_quiz(db, qid, user)
    if db.scalar(select(A.id).where(A.quiz_id == qid).limit(1)):
        raise HTTPException(409, "Members have already taken this quiz. Hide it instead, so their results are kept.")
    audit(db, user, "quiz.deleted", "quiz", q.id, q.title, request=request)
    db.delete(q)
    db.commit()
    return {"ok": True}


class DraftIn(In):
    topic: str = Field(min_length=3, max_length=6000)
    level: Level = "easy"
    count: int = Field(default=5, ge=1, le=15)


@router.post("/quizzes/draft")
def draft(body: DraftIn, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    """The AI suggests questions. Nothing is saved: the Maestro checks them in the editor first."""
    rate_limit(db, f"assist:{user.id}", 10, 60)
    prompt = (COMMON + f"Write {body.count} {body.level} quiz questions for choir members about the material. Answer ONLY with a JSON list. Each item: "
              '{"kind":"choice","prompt":"…","options":["…","…","…","…"],"answers":["the exact text of the right option"],"explanation":"one line"}. '
              'You may also use kind "truefalse" (answers ["True"] or ["False"]) and kind "short" (answers = accepted short answers, no options).')
    try:
        text = ask(db, user.id, "quiz", [{"role": "system", "content": prompt}, {"role": "user", "content": body.topic}])["text"]
    except AIUnavailable as e:
        raise HTTPException(503, f"The AI service is not available. {e}")
    good = []
    try:
        for item in json.loads(text[text.index("["):text.rindex("]") + 1]):
            try:
                good.append(QuestionIn(**{k: v for k, v in item.items() if k in QuestionIn.model_fields}).model_dump())
            except (ValidationError, AttributeError, TypeError):
                continue  # leave out a question that does not fit the rules
    except ValueError:
        pass
    if not good:
        raise HTTPException(502, "The AI answer could not be used. Please try again.")
    return good


# ---------------------------------------------------------------- rehearsal plans and reviews
class ItemIn(In):
    minutes: int = Field(ge=1, le=300)
    title: str = Field(min_length=1, max_length=200)
    song_id: UUID | None = None
    section_id: UUID | None = None
    instructions: str = Field(default="", max_length=1000)


class RehearsalIn(In):
    objectives: str = Field(default="", max_length=4000)
    went_well: str = Field(default="", max_length=4000)
    to_improve: str = Field(default="", max_length=4000)
    next_steps: str = Field(default="", max_length=4000)
    share_review: bool = False
    items: list[ItemIn] = Field(max_length=40)


def get_event(db: Session, eid: UUID, user: User) -> m.Event:
    e = db.get(m.Event, eid)
    if not e or not (teaches(user) or (e.status == "published" and reaches(e, user))):
        raise HTTPException(404, "Activity not found.")
    return e


@router.get("/rehearsals")
def rehearsals(user: User = Depends(member), db: Session = Depends(get_db)):
    E = m.Event
    s = select(E).where(E.kind.in_(["rehearsal", "workshop", "concert", "mass", "competition", "celebration", "outreach", "retreat"]), E.starts_at > now() - timedelta(days=60), E.status.in_(["published", "draft"] if teaches(user) else ["published"]))
    if not teaches(user):
        s = s.where(for_person(E, user))
    n = dict(db.execute(select(m.RehearsalItem.event_id, func.count()).group_by(m.RehearsalItem.event_id)).all())
    return [{**jsonable(e, hide=("description",)), "items": n.get(e.id, 0)} for e in db.scalars(s.order_by(E.starts_at.desc()).limit(60))]


@router.get("/rehearsals/{eid}")
def rehearsal(eid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    e, r = get_event(db, eid, user), db.get(m.RehearsalReview, eid)
    songs, secs = lookups(db)
    help_ = {i: (a, b) for i, a, b in db.execute(select(m.Song.id, m.Song.skills, m.Song.guidance))}
    items = [{**jsonable(i), "skills": help_.get(i.song_id, ("", ""))[0], "guidance": help_.get(i.song_id, ("", ""))[1], "song": songs.get(i.song_id), "section": secs.get(i.section_id)} for i in db.scalars(select(m.RehearsalItem).where(m.RehearsalItem.event_id == eid).order_by(m.RehearsalItem.position))]
    review = jsonable(r, hide=("event_id", "updated_by", "created_at", "updated_at")) if r else {"objectives": "", "went_well": "", "to_improve": "", "next_steps": "", "share_review": False}
    if not teaches(user) and not review["share_review"]:
        review = {**review, "went_well": "", "to_improve": "", "next_steps": ""}
    ids = {i["song_id"] for i in items if i["song_id"]}
    use = {u.resource_id: u for u in db.scalars(select(U).where(U.user_id == user.id))}
    mats = [out(x, songs, secs, use.get(x.id)) for x in db.scalars(visible(user).where(R.song_id.in_(ids), or_(R.section_id.is_(None), R.section_id == user.section_id, teaches(user))))] if ids else []
    return {"event": jsonable(e), "items": items, "review": review, "materials": mats, "can_edit": teaches(user)}


@router.put("/rehearsals/{eid}")
def save_rehearsal(eid: UUID, body: RehearsalIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    e = get_event(db, eid, user)
    songs, secs = lookups(db)
    if any((i.song_id and i.song_id not in songs) or (i.section_id and i.section_id not in secs) for i in body.items):
        raise HTTPException(422, "Choose songs and voices from the list.")
    db.execute(delete(m.RehearsalItem).where(m.RehearsalItem.event_id == eid))
    db.add_all(m.RehearsalItem(event_id=eid, position=n, **i.model_dump()) for n, i in enumerate(body.items))
    db.merge(m.RehearsalReview(event_id=eid, updated_by=user.id, **body.model_dump(exclude={"items"})))
    audit(db, user, "rehearsal.planned", "event", eid, e.title, request=request)
    db.commit()
    return rehearsal(eid, user, db)


# ---------------------------------------------------------------- feedback and progress of members
class FeedbackIn(In):
    user_id: UUID
    text: str = Field(min_length=3, max_length=4000)


@router.post("/feedback", status_code=201)
def feedback(body: FeedbackIn, request: Request, user: User = Depends(TEACH), db: Session = Depends(get_db)):
    target = next((u for u in active_members(db) if u.id == body.user_id), None)
    if not target:
        raise HTTPException(422, {"field": "user_id", "message": "Choose an active member."})
    db.add(m.MusicFeedback(user_id=target.id, author_id=user.id, text=body.text))
    notify(db, [target], "Feedback from the Maestro", "", "/dashboard/music")
    audit(db, user, "music.feedback", "user", target.id, target.full_name, request=request)
    db.commit()
    return {"ok": True}


@router.get("/progress")
def progress(user: User = Depends(member), db: Session = Depends(get_db)):
    """The leader of a voice sees that voice. What members completed. Practice minutes are what each person wrote down themselves."""
    voices = {s.id for s in leads(db, user)["section"]}
    if not teaches(user) and not voices:
        raise HTTPException(403, "Your role does not allow this action.")
    since = local_now(db).date() - timedelta(days=30)
    lessons = list(db.scalars(select(R).where(R.is_published, R.is_assigned)))
    done_by: dict = {}
    for uid, rid in db.execute(select(U.user_id, U.resource_id).where(U.done_at.is_not(None))):
        done_by.setdefault(uid, set()).add(rid)
    S = m.PracticeSession
    mins = dict(db.execute(select(S.user_id, func.sum(S.minutes)).where(S.practised_on >= since).group_by(S.user_id)).all())
    marks = {u: (round(float(a)), n) for u, a, n in db.execute(select(A.user_id, func.avg(A.score * 100.0 / A.total), func.count()).group_by(A.user_id))}
    rows = []
    for u in active_members(db):
        if not teaches(user) and u.section_id not in voices:
            continue
        todo = {r.id for r in lessons if r.section_id in (None, u.section_id)}
        rows.append({"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "lessons": len(todo), "done": len(todo & done_by.get(u.id, set())),
                     "minutes": mins.get(u.id, 0), "quiz": marks.get(u.id, (None, 0))[0], "tries": marks.get(u.id, (None, 0))[1]})
    return sorted(rows, key=lambda r: (r["section"], r["name"]))
