"""Polls and surveys. One answer for each member. Answers of an anonymous poll are saved without any name.
This is not made for official elections: the choir must first agree on rules for those."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, member, now, permissions_of, require
from ...models import User
from ...services.notify import for_person, reaches, active_members, notify
from ...services.table import csv_file

router = APIRouter(prefix="/polls", tags=["Polls and surveys"])
P, R, W = m.Poll, m.PollResponse, m.PollVoter
CAN = require("polls.manage")
FEW = 3  # results of an anonymous poll stay hidden until this many people answered


class QIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["one", "many", "rating", "text"]
    prompt: str = Field(min_length=2, max_length=500)
    options: list[str] = Field(default=[], max_length=12)
    is_required: bool = True

    @model_validator(mode="after")
    def check(self):
        self.options = [o for o in dict.fromkeys(x.strip()[:200] for x in self.options) if o] if self.kind in ("one", "many") else []
        if self.kind in ("one", "many") and len(self.options) < 2:
            raise ValueError("Give at least two different choices")
        return self


class PollIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=3000)
    section_id: UUID | None = None
    family_id: UUID | None = None
    is_anonymous: bool = True
    results: Literal["voted", "closed", "leaders"] = "closed"
    closes_at: AwareDatetime | None = None
    questions: list[QIn] = Field(min_length=1, max_length=30)


def is_open(p: P) -> bool:
    return p.status == "open" and (not p.closes_at or p.closes_at > now())


def manages(user: User) -> bool:
    return "polls.manage" in permissions_of(user)


def results(p: P, db: Session) -> dict:
    rows = list(db.scalars(select(R).where(R.poll_id == p.id).order_by(R.id)))  # random order: nobody can see who answered first
    if p.is_anonymous and len(rows) < FEW:
        return {"count": len(rows), "hidden": True}
    out = []
    for q in p.questions:
        v = [r.answers[str(q.id)] for r in rows if r.answers.get(str(q.id)) not in (None, "", [])]
        item = {"id": q.id, "kind": q.kind, "prompt": q.prompt, "answered": len(v)}
        if q.kind in ("one", "many"):
            item["options"] = [{"label": o, "count": sum(1 for x in v if x == o or isinstance(x, list) and o in x)} for o in q.options]
        elif q.kind == "rating":
            item["options"] = [{"label": str(i), "count": v.count(i)} for i in range(1, 6)]
            item["average"] = round(sum(v) / len(v), 1) if v else None
        else:
            item["texts"] = v
        out.append(item)
    return {"count": len(rows), "hidden": False, "questions": out}


def out(p: P, user: User, voted: bool, db: Session, full: bool = False) -> dict:
    d = {"id": p.id, "title": p.title, "description": p.description, "section_id": p.section_id, "family_id": p.family_id, "is_anonymous": p.is_anonymous, "results": p.results, "status": "closed" if p.status == "open" and not is_open(p) else p.status,
         "closes_at": p.closes_at, "voted": voted, "for_me": reaches(p, user)}
    d["can_see_results"] = p.status != "draft" and (manages(user) or p.results == "voted" and (voted or not is_open(p)) or p.results == "closed" and not is_open(p))
    if manages(user):
        d["count"] = db.scalar(select(func.count()).select_from(W).where(W.poll_id == p.id))
    if full:
        d["questions"] = [{"id": q.id, "kind": q.kind, "prompt": q.prompt, "options": q.options, "is_required": q.is_required} for q in p.questions]
        if d["can_see_results"]:
            d["outcome"] = results(p, db)
    return d


def find(db: Session, pid: UUID, user: User, lock: bool = False) -> P:
    p = db.scalar(select(P).where(P.id == pid).with_for_update()) if lock else db.get(P, pid)
    if not p or not manages(user) and (p.status == "draft" or not reaches(p, user)):
        raise HTTPException(404, "This poll is not available.")
    return p


@router.get("")
def polls(user: User = Depends(member), db: Session = Depends(get_db)):
    s = select(P) if manages(user) else select(P).where(P.status != "draft", for_person(P, user))
    mine = set(db.scalars(select(W.poll_id).where(W.user_id == user.id)))
    rows = [out(p, user, p.id in mine, db) for p in db.scalars(s.order_by(P.created_at.desc()).limit(200))]
    return sorted(rows, key=lambda d: {"open": 0, "draft": 1, "closed": 2}[d["status"]])


@router.get("/{pid}")
def poll(pid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    return out(find(db, pid, user), user, bool(db.get(W, (pid, user.id))), db, True)


def fill(p: P, body: PollIn, db: Session) -> None:
    if body.section_id and (body.family_id or not db.get(m.VocalSection, body.section_id)):
        raise HTTPException(422, {"field": "section_id", "message": "Choose a voice or a family, not both."})
    if body.family_id and not db.get(m.ChoirFamily, body.family_id):
        raise HTTPException(422, {"field": "family_id", "message": "Choose a family from the list."})
    for k, v in body.model_dump(exclude={"questions"}).items():
        setattr(p, k, v)
    p.questions = [m.PollQuestion(position=i, **q.model_dump()) for i, q in enumerate(body.questions)]


@router.post("", status_code=201)
def create(body: PollIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    p = P(created_by=user.id)
    fill(p, body, db)
    db.add(p)
    db.flush()
    audit(db, user, "poll.created", "poll", p.id, p.title, request=request)
    db.commit()
    return out(p, user, False, db, True)


@router.put("/{pid}")
def edit(pid: UUID, body: PollIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    p = find(db, pid, user, True)
    if p.status != "draft":
        raise HTTPException(409, "Members can already see this poll, so its questions cannot change. Close it and make a new one.")
    fill(p, body, db)
    audit(db, user, "poll.updated", "poll", p.id, p.title, request=request)
    db.commit()
    return out(p, user, False, db, True)


class State(BaseModel):
    status: Literal["open", "closed"]
    closes_at: AwareDatetime | None = None


@router.post("/{pid}/status")
def status(pid: UUID, body: State, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    p = find(db, pid, user, True)
    if body.status == "open":
        end = body.closes_at or p.closes_at
        if end and end <= now():
            raise HTTPException(422, {"field": "closes_at", "message": "Choose an end in the future."})
        if p.status != "draft" and p.results != "leaders" and not is_open(p):
            raise HTTPException(409, "Members have seen the results of this poll, so it cannot open again.")
        first = p.status == "draft"
        p.status, p.closes_at = "open", end
        if first:
            notify(db, active_members(db, p.family_id, p.section_id), f"New poll: {p.title}", p.description[:200], "/dashboard/polls")
    elif p.status == "open":
        p.status = "closed"
    audit(db, user, f"poll.{p.status}", "poll", p.id, p.title, request=request)
    db.commit()
    return out(p, user, bool(db.get(W, (pid, user.id))), db, True)


@router.delete("/{pid}")
def delete(pid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    p = find(db, pid, user, True)
    if p.status == "open":
        raise HTTPException(409, "Close the poll before you delete it.")
    audit(db, user, "poll.deleted", "poll", p.id, p.title, request=request)
    db.delete(p)
    db.commit()
    return {"ok": True}


def check(q: m.PollQuestion, v):
    empty = v is None or v == "" or v == []
    if empty:
        if q.is_required:
            raise HTTPException(422, {"field": str(q.id), "message": "Please answer this question."})
        return None
    ok = (q.kind == "one" and v in q.options or q.kind == "many" and isinstance(v, list) and all(isinstance(x, str) and x in q.options for x in v)
          or q.kind == "rating" and type(v) is int and 1 <= v <= 5 or q.kind == "text" and isinstance(v, str) and len(v) <= 3000)
    if not ok:
        raise HTTPException(422, {"field": str(q.id), "message": "Please choose one of the answers."})
    return v.strip() if q.kind == "text" else list(dict.fromkeys(v)) if q.kind == "many" else v


@router.post("/{pid}/vote")
def vote(pid: UUID, body: dict, user: User = Depends(member), db: Session = Depends(get_db)):
    p = find(db, pid, user)
    if not is_open(p):
        raise HTTPException(409, "This poll is closed.")
    if not reaches(p, user):
        raise HTTPException(403, "This poll is for another group of the choir.")
    answers = {str(q.id): check(q, body.get(str(q.id))) for q in p.questions}
    # The unique (poll, user) row makes a second answer impossible, also when somebody clicks twice.
    if not db.execute(insert(W).values(poll_id=pid, user_id=user.id).on_conflict_do_nothing().returning(W.user_id)).scalar():
        raise HTTPException(409, "You have already answered this poll.")
    db.add(R(poll_id=pid, user_id=None if p.is_anonymous else user.id, answers=answers))
    db.commit()
    return out(p, user, True, db, True)


@router.get("/{pid}/export.csv")
def export(pid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    p = find(db, pid, user)
    rows = list(db.scalars(select(R).where(R.poll_id == pid).order_by(R.id)))
    if p.is_anonymous and len(rows) < FEW:
        raise HTTPException(409, "Too few people have answered. Results appear after 3 answers, to protect the members.")
    names = dict(db.execute(select(User.id, User.full_name)).all())
    audit(db, user, "report.exported", "report", "poll", p.title, request=request)
    db.commit()
    text = lambda v: "; ".join(v) if isinstance(v, list) else v
    return csv_file("cims-poll", ([] if p.is_anonymous else ["Name"]) + [q.prompt for q in p.questions],
                    [([] if p.is_anonymous else [names.get(r.user_id, "")]) + [text(r.answers.get(str(q.id))) for q in p.questions] for r in rows])


def not_answered(db: Session, start: datetime, end: datetime):
    """Polls that end soon, with the members who have not answered yet."""
    for p in db.scalars(select(P).where(P.status == "open", P.closes_at > start, P.closes_at <= end)):
        done = set(db.scalars(select(W.user_id).where(W.poll_id == p.id)))
        yield p, [u for u in active_members(db, p.family_id, p.section_id) if u.id not in done]
