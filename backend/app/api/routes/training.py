"""The two academies: courses with lessons, exercises that a teacher checks, and a certificate after the verification.
A learner sees only the own results. Teachers see the learners of their courses. Nobody is ranked."""
from datetime import date, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, jsonable, member, now, permissions_of, rate_limit
from ...models import User
from ...schemas import VideoIn
from ...services.course_texts import EXAMPLES
from ...services.notify import active_members, notify, users_with
from ...services.site import local_now
from .certificates import IssueIn, Signer
from .certificates import issue as issue_certificate
from .music import lookups, recommend

router = APIRouter(prefix="/courses", tags=["Academies"])
C, L, S, R = m.Course, m.CourseLesson, m.CourseStudent, m.LessonResult
Academy = Literal["vocal", "leadership"]
NEED = {"vocal": "music.teach", "leadership": "training.manage"}
CATEGORIES = {
    "vocal": ["Vocal technique", "Music theory", "Pitch development", "Rhythm and timing", "Breathing", "Pronunciation", "Care of the voice", "Sight-reading", "Harmony"],
    "leadership": ["Executive leadership", "Musical leadership", "Administrative leadership", "Financial management", "Care and follow-up of members", "Leading a committee", "Digital leadership"]}


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def runs(user: User, academy: str) -> bool:
    return NEED[academy] in permissions_of(user)


def teaches(user: User, c: C) -> bool:
    return c.teacher_id == user.id or runs(user, c.academy)


def bad(field: str, message: str):
    raise HTTPException(422, {"field": field, "message": message})


def enrolment(db: Session, c: C, uid) -> S | None:
    return db.get(S, (c.id, uid))


def find(db: Session, cid: UUID, user: User) -> C:
    c = db.get(C, cid)
    if not c or not (teaches(user, c) or c.status == "open" or c.status == "closed" and (enrolment(db, c, user.id) or "certificates.issue" in permissions_of(user))):
        raise HTTPException(404, "This course is not available.")
    return c


def taught(db: Session, cid: UUID, user: User) -> C:
    c = find(db, cid, user)
    if not teaches(user, c):
        raise HTTPException(403, "Your role does not allow this action.")
    return c


def share(done: int, all_: int) -> int:
    return round(100 * done / all_) if all_ else 0


def names(db: Session, ids) -> dict:
    ids = {i for i in ids if i}
    return dict(db.execute(select(User.id, User.full_name).where(User.id.in_(ids))).all()) if ids else {}


def card(c: C, who: dict, secs: dict, done: int = 0, s: S | None = None) -> dict:
    return {"id": c.id, "title": c.title, "about": c.about, "category": c.category, "level": c.level, "voice": secs.get(c.section_id, ""), "section_id": c.section_id, "teacher": who.get(c.teacher_id, ""), "status": c.status,
            "starts_on": c.starts_on, "ends_on": c.ends_on, "certificate": c.certificate, "lessons": len(c.lessons), "joined": bool(s), "assigned": bool(s and s.is_assigned), "progress": share(done, len(c.lessons)), "finished": bool(s and s.finished_at)}


@router.get("/{academy}")
def dashboard(academy: Academy, user: User = Depends(member), db: Session = Depends(get_db)):
    boss = runs(user, academy)
    all_ = list(db.scalars(select(C).where(C.academy == academy).order_by(C.created_at)))
    joined = {s.course_id: s for s in db.scalars(select(S).where(S.user_id == user.id, S.course_id.in_([c.id for c in all_])))} if all_ else {}
    mine = {r.lesson_id: r for r in db.scalars(select(R).where(R.user_id == user.id))}
    who, (songs, secs) = names(db, [c.teacher_id for c in all_]), lookups(db)
    count = lambda c: sum(x.id in mine and mine[x.id].result == "done" for x in c.lessons)  # noqa: E731
    rows = [card(c, who, secs, count(c), joined.get(c.id)) for c in all_ if teaches(user, c) or c.status == "open" or c.status == "closed" and c.id in joined]
    active = [c for c in all_ if c.id in joined and c.status != "draft" and not joined[c.id].finished_at]
    todo = [{"course_id": c.id, "course": c.title, "id": x.id, "title": x.title, "again": x.id in mine} for c in active if c.status == "open" for x in c.lessons if x.id not in mine or mine[x.id].result == "again"]
    t = now()
    meet = [{"course_id": c.id, "course": c.title, "title": x.title, "at": x.at, "place": x.place} for c in all_ if c.status == "open" and (c.id in joined or teaches(user, c)) for x in c.lessons if x.at and x.at > t]
    d = {"academy": academy, "lead": boss, "teacher": boss or any(c.teacher_id == user.id for c in all_), "categories": CATEGORIES[academy], "courses": rows, "section": secs.get(user.section_id, ""), "voices": [{"id": i, "name": n} for i, n in secs.items()] if academy == "vocal" else [],
         "todo": todo[:12], "meetings": sorted(meet, key=lambda x: x["at"])[:8], "examples": boss and not all_,
         "numbers": {"courses": sum(c.status == "open" for c in all_), "mine": len(active), "done": sum(count(c) for c in all_ if c.id in joined), "finished": sum(bool(s.finished_at) for s in joined.values())}}
    new = [x for x in rows if x["status"] == "open" and not x["joined"] and (not x["voice"] or x["voice"] == d["section"])]
    d["ideas"] = sorted(new, key=lambda x: (x["voice"] != d["section"] or not d["section"], {"easy": 0, "medium": 1}.get(x["level"], 2)))[:3]
    if academy == "vocal":
        d["library"] = recommend(db, user, songs, secs, {u.resource_id: u for u in db.scalars(select(m.ResourceUse).where(m.ResourceUse.user_id == user.id))})
    if d["teacher"]:
        own = [c for c in all_ if teaches(user, c)]
        by_lesson = {x.id: (c, x) for c in own for x in c.lessons}
        wait = list(db.scalars(select(R).where(R.lesson_id.in_(by_lesson), R.result == "waiting").order_by(R.updated_at).limit(60))) if by_lesson else []
        people = db.execute(select(func.count(func.distinct(S.user_id)), func.count(S.finished_at), func.count(S.certificate_id)).where(S.course_id.in_([c.id for c in own]))).one() if own else (0, 0, 0)
        n = names(db, [r.user_id for r in wait])
        d["teach"] = {"learners": people[0], "finished": people[1], "certificates": people[2], "check": [{"course_id": by_lesson[r.lesson_id][0].id, "course": by_lesson[r.lesson_id][0].title, "lesson": by_lesson[r.lesson_id][1].title, "name": n.get(r.user_id, ""), "at": r.updated_at} for r in wait]}
    return d


# ---------------------------------------------------------------- write a course
class LessonIn(In):
    id: UUID | None = None
    title: str = Field(min_length=2, max_length=160)
    body: str = Field(default="", max_length=20000)
    youtube_id: Annotated[str, AfterValidator(lambda v: VideoIn.yt(v) if v else "")] = ""
    resource_id: UUID | None = None
    quiz_id: UUID | None = None
    at: AwareDatetime | None = None
    place: str = Field(default="", max_length=160)
    task: str = Field(default="", max_length=3000)
    needs_check: bool = False


class CourseIn(In):
    title: str = Field(min_length=3, max_length=160)
    about: str = Field(default="", max_length=2000)
    goals: str = Field(default="", max_length=3000)
    category: str = Field(max_length=40)
    level: Literal["easy", "medium", "hard"] = "easy"
    section_id: UUID | None = None
    teacher_id: UUID | None = None
    starts_on: date | None = None
    ends_on: date | None = None
    certificate: bool = True
    version: int = 0
    lessons: list[LessonIn] = Field(default=[], max_length=60)


def fill(db: Session, c: C, b: CourseIn, user: User) -> None:
    if b.category not in CATEGORIES[c.academy]:
        bad("category", "Choose from the list.")
    if b.section_id and (c.academy != "vocal" or not db.get(m.VocalSection, b.section_id)):
        bad("section_id", "Choose a voice from the list.")
    if b.starts_on and b.ends_on and b.ends_on < b.starts_on:
        bad("ends_on", "The end must be after the start.")
    if b.teacher_id != c.teacher_id:
        if not runs(user, c.academy):
            raise HTTPException(403, "Your role does not allow this action.")
        if b.teacher_id and b.teacher_id not in {u.id for u in active_members(db)}:
            bad("teacher_id", "Choose an active member.")
    for k, v in b.model_dump(exclude={"lessons", "version"}).items():
        setattr(c, k, v)
    old, keep = {x.id: x for x in c.lessons}, []
    resources = {x.resource_id for x in b.lessons if x.resource_id}
    quizzes = {x.quiz_id for x in b.lessons if x.quiz_id}
    if resources - set(db.scalars(select(m.MusicResource.id).where(m.MusicResource.id.in_(resources)))) or quizzes - set(db.scalars(select(m.Quiz.id).where(m.Quiz.id.in_(quizzes)))):
        bad("lessons", "Choose from the list.")
    for i, x in enumerate(b.lessons):
        o = old.get(x.id) or L()
        for k, v in x.model_dump(exclude={"id"}).items():
            setattr(o, k, v)
        o.position = i
        if o not in keep:
            keep.append(o)
    gone = [i for i, x in old.items() if x not in keep]
    if gone and db.scalar(select(func.count()).select_from(R).where(R.lesson_id.in_(gone))):
        raise HTTPException(409, "Somebody has already worked on this lesson. Change it, but do not delete it.")
    c.lessons = keep


@router.post("/{academy}", status_code=201)
def create(academy: Academy, body: CourseIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    if not runs(user, academy):
        raise HTTPException(403, "Your role does not allow this action.")
    c = C(academy=academy, created_by=user.id, category="")
    fill(db, c, body, user)
    db.add(c)
    db.flush()
    audit(db, user, "course.created", "course", c.id, c.title, request=request)
    db.commit()
    return detail(db, c, user)


@router.post("/{academy}/examples", status_code=201)
def examples(academy: Academy, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """The first courses, as drafts."""
    if not runs(user, academy):
        raise HTTPException(403, "Your role does not allow this action.")
    if db.scalar(select(func.count()).select_from(C).where(C.academy == academy)):
        raise HTTPException(409, "There are courses already.")
    secs = {n: i for i, n in lookups(db)[1].items()}
    for title, about, goals, category, level, voice, lessons in EXAMPLES[academy]:
        db.add(C(academy=academy, title=title, about=about, goals=goals, category=category, level=level, section_id=secs.get(voice), created_by=user.id,
                 lessons=[L(position=i, title=a, body=b, task=t, needs_check=n) for i, (a, b, t, n) in enumerate(lessons)]))
        db.flush()
    audit(db, user, "course.examples", "course", None, academy, request=request)
    db.commit()
    return {"ok": True}


one = APIRouter(prefix="/course", tags=["Academies"])


def detail(db: Session, c: C, user: User) -> dict:
    boss, me = teaches(user, c), enrolment(db, c, user.id)
    songs, secs = lookups(db)
    ids = [x.id for x in c.lessons]
    mine = {r.lesson_id: r for r in db.scalars(select(R).where(R.user_id == user.id, R.lesson_id.in_(ids)))}
    lib = dict(db.execute(select(m.MusicResource.id, m.MusicResource.title).where(m.MusicResource.id.in_([x.resource_id for x in c.lessons if x.resource_id]))).all())
    tests = dict(db.execute(select(m.Quiz.id, m.Quiz.title).where(m.Quiz.id.in_([x.quiz_id for x in c.lessons if x.quiz_id]))).all())
    A = m.QuizAttempt
    best = {q: int(b) for q, b in db.execute(select(A.quiz_id, func.max(func.floor(A.score * 100.0 / A.total))).where(A.user_id == user.id, A.quiz_id.in_(tests)).group_by(A.quiz_id))} if tests else {}
    inside = boss or bool(me)
    lessons = [{**(jsonable(x, hide=("course_id", "position")) if inside else {"id": x.id, "title": x.title, "at": x.at, "place": x.place}), "resource": lib.get(x.resource_id, "") if inside else "", "quiz": tests.get(x.quiz_id, "") if inside else "", "best": best.get(x.quiz_id),
                "my": {"result": r.result, "answer": r.answer, "feedback": r.feedback} if (r := mine.get(x.id)) else None} for x in c.lessons]
    who = names(db, [c.teacher_id])
    d = {**card(c, who, secs, sum(r.result == "done" for r in mine.values()), me), "academy": c.academy, "goals": c.goals, "teacher_id": c.teacher_id, "version": c.version, "teach": boss, "lead": runs(user, c.academy), "inside": inside, "note": me.note if me else "", "certificate_id": me.certificate_id if me else None, "items": lessons,
         "learners": db.scalar(select(func.count()).select_from(S).where(S.course_id == c.id))}
    if boss:
        st = list(db.scalars(select(S).where(S.course_id == c.id)))
        res: dict = {}
        for r in db.scalars(select(R).where(R.lesson_id.in_(ids))):
            res.setdefault(r.user_id, []).append(r)
        n = names(db, [s.user_id for s in st])
        d["people"] = sorted([{"id": s.user_id, "name": n.get(s.user_id, ""), "assigned": s.is_assigned, "progress": share(sum(r.result == "done" for r in res.get(s.user_id, [])), len(ids)), "finished_at": s.finished_at, "note": s.note, "certificate_id": s.certificate_id, "me": s.user_id == user.id,
                               "results": [{"lesson_id": r.lesson_id, "result": r.result, "answer": r.answer, "feedback": r.feedback, "at": r.updated_at} for r in res.get(s.user_id, [])]} for s in st], key=lambda x: x["name"])
        d["categories"] = CATEGORIES[c.academy]
        d["voices"] = [{"id": i, "name": x} for i, x in secs.items()] if c.academy == "vocal" else []
    d["may_issue"] = c.certificate and "certificates.issue" in permissions_of(user)
    if d["may_issue"] and not boss:  # who issues certificates sees only who has finished, never the answers
        st = list(db.scalars(select(S).where(S.course_id == c.id, S.finished_at.is_not(None))))
        n = names(db, [s.user_id for s in st])
        d["issue"] = [{"id": s.user_id, "name": n.get(s.user_id, ""), "finished_at": s.finished_at, "certificate_id": s.certificate_id, "me": s.user_id == user.id} for s in st]
    return d


@one.get("/options/{academy}")
def options(academy: Academy, user: User = Depends(member), db: Session = Depends(get_db)):
    """The lists for the course form."""
    if not runs(user, academy) and not db.scalar(select(func.count()).select_from(C).where(C.teacher_id == user.id, C.academy == academy)):
        raise HTTPException(403, "Your role does not allow this action.")
    return {"people": [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else ""} for u in sorted(active_members(db), key=lambda u: u.full_name)],
            "resources": [{"id": i, "title": t} for i, t in db.execute(select(m.MusicResource.id, m.MusicResource.title).where(m.MusicResource.is_published).order_by(m.MusicResource.title).limit(500))],
            "quizzes": [{"id": i, "title": t} for i, t in db.execute(select(m.Quiz.id, m.Quiz.title).where(m.Quiz.is_published).order_by(m.Quiz.title).limit(300))]}


@one.get("/{cid}")
def read(cid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    return detail(db, find(db, cid, user), user)


@one.put("/{cid}")
def change(cid: UUID, body: CourseIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    c = taught(db, cid, user)
    c = db.scalar(select(C).where(C.id == cid).with_for_update().execution_options(populate_existing=True))
    if body.version != c.version:
        raise HTTPException(409, "Somebody else changed this course. Open it again, so that nothing gets lost.")
    if c.status != "draft" and not body.lessons:
        bad("lessons", "Write at least one lesson.")
    fill(db, c, body, user)
    c.version += 1
    audit(db, user, "course.updated", "course", c.id, c.title, request=request)
    db.commit()
    return detail(db, c, user)


@one.delete("/{cid}")
def remove(cid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    c = taught(db, cid, user)
    if c.status != "draft" or db.scalar(select(func.count()).select_from(S).where(S.course_id == c.id)):
        raise HTTPException(409, "People take part in this course. Close it, then its history stays.")
    audit(db, user, "course.deleted", "course", c.id, c.title, request=request)
    db.delete(c)
    db.commit()
    return {"ok": True}


class StateIn(In):
    status: Literal["draft", "open", "closed"]


@one.post("/{cid}/status")
def state(cid: UUID, body: StateIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    c = taught(db, cid, user)
    old = c.status
    if body.status == "open" and not c.lessons:
        raise HTTPException(409, "Write at least one lesson.")
    if body.status == "draft" and db.scalar(select(func.count()).select_from(S).where(S.course_id == c.id)):
        raise HTTPException(409, "People take part in this course. Close it, then its history stays.")
    c.status = body.status
    if body.status == "open" and old == "draft":
        notify(db, [u for u in active_members(db, None, c.section_id) if u.id != user.id], f"New course: {c.title}"[:160], c.about[:300], f"/dashboard/courses/{c.academy}?open={c.id}")
    audit(db, user, "course.status", "course", c.id, f"{c.title}: {body.status}", before={"status": old}, after={"status": body.status}, request=request)
    db.commit()
    return detail(db, c, user)


# ---------------------------------------------------------------- learners
@one.post("/{cid}/join")
def join(cid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    c = find(db, cid, user)
    if c.status != "open":
        raise HTTPException(409, "This course is not open.")
    if not enrolment(db, c, user.id):
        db.add(S(course_id=c.id, user_id=user.id))
        db.commit()
    return detail(db, c, user)


@one.post("/{cid}/leave")
def leave(cid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    c = find(db, cid, user)
    s = enrolment(db, c, user.id)
    if s and s.finished_at:
        raise HTTPException(409, "You finished this course already.")
    if s:
        db.delete(s)
        db.commit()
    return {"ok": True}


class PeopleIn(In):
    user_ids: list[UUID] = Field(default=[], max_length=300)
    section_id: UUID | None = None
    everyone: bool = False


@one.post("/{cid}/people")
def assign(cid: UUID, body: PeopleIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    c = taught(db, cid, user)
    if c.status != "open":
        raise HTTPException(409, "Open the course first.")
    all_ = active_members(db)
    chosen = [u for u in all_ if body.everyone or u.id in body.user_ids or body.section_id and u.section_id == body.section_id]
    if not chosen:
        bad("user_ids", "Choose at least one person.")
    have = {s.user_id: s for s in db.scalars(select(S).where(S.course_id == c.id))}
    new = [u for u in chosen if u.id not in have]
    for u in chosen:
        if u.id in have:
            have[u.id].is_assigned = True
        else:
            db.add(S(course_id=c.id, user_id=u.id, is_assigned=True))
    notify(db, [u for u in new if u.id != user.id], f"A course for you: {c.title}"[:160], c.about[:300], f"/dashboard/courses/{c.academy}?open={c.id}")
    audit(db, user, "course.assigned", "course", c.id, f"{c.title}: {len(new)}", request=request)
    db.commit()
    return detail(db, c, user)


class DoneIn(In):
    answer: str = Field(default="", max_length=5000)
    done: bool = True


@one.post("/{cid}/lessons/{lid}")
def work(cid: UUID, lid: UUID, body: DoneIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """A learner finishes a lesson. An exercise that needs a check waits for the teacher."""
    c = find(db, cid, user)
    s, x = enrolment(db, c, user.id), next((x for x in c.lessons if x.id == lid), None)
    if not s or not x:
        raise HTTPException(404, "This lesson is not available.")
    if c.status != "open" or s.finished_at:
        raise HTTPException(409, "This course is closed for you.")
    rate_limit(db, f"lesson:{user.id}", 120, 3600)
    r = db.get(R, (lid, user.id))
    if not body.done:
        if r:
            db.delete(r)
            db.commit()
        return detail(db, c, user)
    if x.needs_check and not body.answer:
        bad("answer", "Write your answer first.")
    if x.quiz_id and not db.scalar(select(func.count()).select_from(m.QuizAttempt).where(m.QuizAttempt.quiz_id == x.quiz_id, m.QuizAttempt.user_id == user.id)):
        bad("quiz", "Do the quiz first.")
    if not r:
        r = R(lesson_id=lid, user_id=user.id)
        db.add(r)
    r.answer, r.result, r.checked_by = body.answer, "waiting" if x.needs_check else "done", None
    if x.needs_check:
        to = [db.get(User, c.teacher_id)] if c.teacher_id else users_with(db, NEED[c.academy])
        notify(db, [u for u in to if u and u.id != user.id], f"Exercise to check: {c.title}"[:160], x.title, f"/dashboard/courses/{c.academy}?open={c.id}")
    db.commit()
    return detail(db, c, user)


class CheckIn(In):
    lesson_id: UUID
    user_id: UUID
    result: Literal["done", "again"]
    feedback: str = Field(default="", max_length=2000)


@one.post("/{cid}/check")
def check(cid: UUID, body: CheckIn, user: User = Depends(member), db: Session = Depends(get_db)):
    c = taught(db, cid, user)
    r = db.get(R, (body.lesson_id, body.user_id))
    x = next((x for x in c.lessons if x.id == body.lesson_id), None)
    if not r or not x:
        raise HTTPException(404, "This entry was not found.")
    if body.user_id == user.id:
        raise HTTPException(403, "Another teacher must check your own work.")
    if body.result == "again" and not body.feedback:
        bad("feedback", "Write what the person can improve.")
    r.result, r.feedback, r.checked_by = body.result, body.feedback, user.id
    notify(db, [db.get(User, body.user_id)], f"Your exercise was checked: {x.title}"[:160], body.feedback[:300], f"/dashboard/courses/{c.academy}?open={c.id}")
    db.commit()
    return detail(db, c, user)


class FinishIn(In):
    user_id: UUID
    note: str = Field(default="", max_length=1000)


@one.post("/{cid}/finish")
def finish(cid: UUID, body: FinishIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """The verification. Only then a certificate is possible."""
    c = taught(db, cid, user)
    s, u = enrolment(db, c, body.user_id), db.get(User, body.user_id)
    if not s or s.finished_at:
        raise HTTPException(409, "This step is not possible now.")
    if u.id == user.id:
        raise HTTPException(403, "Another teacher must confirm your own course.")
    done = db.scalar(select(func.count()).select_from(R).where(R.user_id == u.id, R.result == "done", R.lesson_id.in_([x.id for x in c.lessons])))
    if done < len(c.lessons) or not c.lessons:
        raise HTTPException(409, "Some lessons are not finished yet.")
    s.finished_at, s.verified_by, s.note = now(), user.id, body.note
    notify(db, [u], f"Course finished: {c.title}"[:160], body.note[:300], f"/dashboard/courses/{c.academy}?open={c.id}")
    if c.certificate:
        notify(db, [x for x in users_with(db, "certificates.issue") if x.id not in (user.id, u.id)], f"Certificate to issue: {c.title}"[:160], u.full_name, f"/dashboard/courses/{c.academy}?open={c.id}")
    audit(db, user, "course.finished", "user", u.id, f"{c.title}: {u.full_name}", request=request)
    db.commit()
    return detail(db, c, user)


class CertIn(In):
    user_id: UUID


@one.post("/{cid}/certificate")
def certificate(cid: UUID, body: CertIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    c = db.get(C, cid)
    if not c or "certificates.issue" not in permissions_of(user):
        raise HTTPException(403, "Your role does not allow this action.")
    s = db.scalar(select(S).where(S.course_id == cid, S.user_id == body.user_id).with_for_update())
    old = db.get(m.Certificate, s.certificate_id) if s and s.certificate_id else None
    if not c.certificate or not s or not s.finished_at or old and not old.revoked_at:
        raise HTTPException(409, "This step is not possible now.")
    office = next((r.role.name for r in user.roles), "")
    signers = [Signer(name=user.full_name, office=office)]
    if c.teacher_id and c.teacher_id != user.id and (t := db.get(User, c.teacher_id)):
        signers.append(Signer(name=t.full_name, office="Teacher"))
    made = issue_certificate(IssueIn(user_ids=[body.user_id], kind="training" if c.academy == "vocal" else "leadership", title=c.title[:120], body=f"has completed the course “{c.title}” with {len(c.lessons)} lessons.", signers=signers, issued_on=local_now(db).date()), request, user, db)
    s.certificate_id = made["ids"][0]
    db.commit()
    return detail(db, c, user)


def remind(db: Session, days: int = 1) -> list[tuple[C, L, list[User]]]:
    """Meetings of open courses that start soon, with their learners."""
    t = now()
    rows = db.execute(select(C, L).join(L, L.course_id == C.id).where(C.status == "open", L.at > t, L.at <= t + timedelta(days=days))).all()
    return [(c, x, list(db.scalars(select(User).join(S, S.user_id == User.id).where(S.course_id == c.id, User.account_status == "active")))) for c, x in rows]
