"""Suggestions, concerns, complaints, prayer, welfare and safeguarding. Each kind has its own permission.
The activity log and the notifications name only the reference, never the person or the content."""
import hashlib
import hmac
import secrets
from datetime import timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Form, Request, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, current_user, is_leader, member, now, permissions_of, rate_limit
from ...core.security import token_hash
from ...models import User
from ...services import files
from ...services.notify import active_members, notify, users_with
from ...services.site import get_group, local_now

router = APIRouter(prefix="/care", tags=["Feedback and care"])
C = m.CareRequest
NEED = {"suggestion": "care.feedback", "concern": "care.feedback", "complaint": "care.feedback", "prayer": "care.welfare", "welfare": "care.welfare", "safeguarding": "care.safeguarding"}
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class CareIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["suggestion", "concern", "complaint", "prayer", "welfare", "safeguarding"]
    subject: str = Field(min_length=2, max_length=160)
    message: str = Field(min_length=5, max_length=6000)
    anonymous: bool = False
    hidden_from: UUID | None = None


class NoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(default="", max_length=4000)
    to_sender: bool = False
    status: Literal["", "new", "in_progress", "closed"] = ""


TOPICS = ("Rehearsals", "Music", "Activities", "Communication", "Members", "Leaders", "Places", "Money", "CIMS", "Other")


class SortIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    topic: str = Field(default="", max_length=30)
    assigned_id: UUID | None = None
    outcome: str = Field(default="", max_length=1000)


class CodeIn(BaseModel):
    code: str = Field(min_length=8, max_length=40)
    text: str = Field(default="", max_length=4000)


def handles(user: User, r: C) -> bool:
    return NEED[r.kind] in permissions_of(user) and r.hidden_from != user.id and r.user_id != user.id


def for_sender(r: C) -> dict:
    return {"id": r.id, "reference": r.reference, "kind": r.kind, "subject": r.subject, "message": r.message, "status": r.status, "created_at": r.created_at, "file": r.file_name,
            "notes": [{"text": n.text, "mine": n.from_sender, "created_at": n.created_at} for n in r.notes if n.to_sender or n.from_sender]}


@router.get("")
def overview(user: User = Depends(member), db: Session = Depends(get_db)):
    cfg, perms = get_group(db, "system"), permissions_of(user)
    leaders = [{"id": u.id, "name": u.full_name} for u in active_members(db) if is_leader(u) and u.id != user.id]
    return {"mine": [for_sender(r) for r in db.scalars(select(C).where(C.user_id == user.id).order_by(C.created_at.desc()))], "anonymous": cfg.anonymous_requests, "safety_note": cfg.safety_note, "keep_months": cfg.care_keep_months,
            "leaders": leaders, "handles": sorted({k for k, p in NEED.items() if p in perms})}


@router.post("", status_code=201)
def create(body: CareIn, user: User = Depends(member), db: Session = Depends(get_db)):
    # The key cannot be linked to a person without the server's secret, so it does not betray an anonymous sender.
    rate_limit(db, "care:" + hmac.new((get_settings().app_encryption_key or "cims").encode(), str(user.id).encode(), hashlib.sha256).hexdigest()[:24], 10, 86400)
    if body.anonymous and not get_group(db, "system").anonymous_requests:
        raise HTTPException(422, {"field": "anonymous", "message": "Anonymous requests are switched off."})
    if body.hidden_from and not db.get(User, body.hidden_from):
        raise HTTPException(422, {"field": "hidden_from", "message": "Choose a leader from the list."})
    readers = [u for u in users_with(db, NEED[body.kind]) if u.id != body.hidden_from and u.id != user.id]
    if not readers:
        raise HTTPException(409, "No other leader can read this kind of request yet. Please speak to a leader you trust.")
    ref = "RQ-" + "".join(secrets.choice(LETTERS) for _ in range(6))
    code = "-".join("".join(secrets.choice(LETTERS) for _ in range(4)) for _ in range(4)) if body.anonymous else ""
    when = local_now(db).replace(hour=12, minute=0, second=0, microsecond=0) if body.anonymous else now()
    r = C(reference=ref, kind=body.kind, subject=body.subject, message=body.message, hidden_from=body.hidden_from, user_id=None if body.anonymous else user.id, code_hash=token_hash(code) if code else "", created_at=when)
    db.add(r)
    db.flush()
    notify(db, readers, f"New private request: {ref}", "", "/dashboard/care")
    db.commit()
    return {"id": r.id, "reference": ref, "code": code}


def attach(db: Session, r: C, file: UploadFile) -> dict:
    """One file. The type is checked, and an anonymous request keeps no file name, because a name can show who sent it."""
    if r.file_key:
        raise HTTPException(409, "This request already has a file.")
    d = files.store(file, "care", files.sniff_document, "Use a PDF, a Word, Excel or PowerPoint file, or a JPG or PNG picture.")
    if not r.user_id:
        d["file_name"] = "file." + d["file_name"].rsplit(".", 1)[1]
    for k, v in d.items():
        setattr(r, k, v)
    db.commit()
    return {"file": r.file_name}


@router.post("/code/file")
def add_file_by_code(code: str = Form(min_length=8, max_length=40), file: UploadFile = File(), user: User = Depends(member), db: Session = Depends(get_db)):
    return attach(db, by_code(db, user, CodeIn(code=code)), file)


@router.post("/{rid}/file")
def add_file(rid: UUID, file: UploadFile = File(), user: User = Depends(member), db: Session = Depends(get_db)):
    r = db.get(C, rid)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "This request is not available.")
    rate_limit(db, f"carefile:{user.id}", 10, 86400)
    return attach(db, r, file)


@router.get("/{rid}/file")
def read_file(rid: UUID, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Only the sender and the leaders who may read the request."""
    r = db.get(C, rid)
    if not r or not (r.user_id == user.id or handles(user, r)):
        raise HTTPException(404, "This request is not available.")
    return files.send_file(r, request)


@router.post("/code/open-file")
def read_file_by_code(body: CodeIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    return files.send_file(by_code(db, user, body), request)


def by_code(db: Session, user: User, body: CodeIn) -> C:
    rate_limit(db, f"carecode:{user.id}", 20, 3600)
    r = db.scalar(select(C).where(C.code_hash == token_hash(body.code.strip().upper()), C.code_hash != ""))
    if not r:
        raise HTTPException(404, {"field": "code", "message": "No request has this code. Check each letter."})
    return r


def add_from_sender(db: Session, r: C, text: str) -> None:
    if len(text.strip()) < 2:
        raise HTTPException(422, {"field": "text", "message": "This is too short."})
    if r.status == "closed":
        r.status, r.closed_at = "in_progress", None
    r.notes.append(m.CareNote(text=text.strip(), from_sender=True, created_at=now() if r.user_id else local_now(db).replace(hour=12, minute=0, second=0, microsecond=0)))
    notify(db, [u for u in users_with(db, NEED[r.kind]) if handles(u, r)], f"New answer from the sender: {r.reference}", "", "/dashboard/care")
    db.commit()


@router.post("/code")
def read_by_code(body: CodeIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """An anonymous sender reads the answer, and may write back, with the code shown once."""
    r = by_code(db, user, body)
    if body.text:
        add_from_sender(db, r, body.text)
    return for_sender(r)


@router.post("/{rid}/answer")
def answer(rid: UUID, body: NoteIn, user: User = Depends(member), db: Session = Depends(get_db)):
    r = db.get(C, rid)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "This request is not available.")
    add_from_sender(db, r, body.text)
    return for_sender(r)


@router.get("/inbox")
def inbox(kind: str = "", status: str = "", user: User = Depends(current_user), db: Session = Depends(get_db)):
    kinds = [k for k, p in NEED.items() if p in permissions_of(user)]
    if not kinds:
        raise HTTPException(403, "Your role does not allow this action.")
    names_ = dict(db.execute(select(User.id, User.full_name)).all())
    s = select(C).where(C.kind.in_(kinds), C.hidden_from.is_distinct_from(user.id), C.user_id.is_distinct_from(user.id))
    if kind:
        s = s.where(C.kind == kind)
    if status:
        s = s.where(C.status == status)
    return [{"id": r.id, "reference": r.reference, "kind": r.kind, "subject": r.subject, "status": r.status, "created_at": r.created_at, "anonymous": r.user_id is None, "topic": r.topic, "assigned": names_.get(r.assigned_id, ""), "me": r.assigned_id == user.id} for r in db.scalars(s.order_by(C.status == "closed", C.created_at.desc()).limit(300))]


def open_one(db: Session, rid: UUID, user: User) -> C:
    r = db.get(C, rid)
    if not r or not handles(user, r):
        raise HTTPException(404, "This request is not available.")
    return r


def for_leader(db: Session, r: C) -> dict:
    n = dict(db.execute(select(User.id, User.full_name)).all())
    W = m.CareView
    return {"id": r.id, "reference": r.reference, "kind": r.kind, "subject": r.subject, "message": r.message, "status": r.status, "created_at": r.created_at, "file": r.file_name, "sender": n.get(r.user_id) if r.user_id else None,
            "hidden_from": n.get(r.hidden_from) if r.hidden_from else None, "topic": r.topic, "assigned_id": r.assigned_id, "outcome": r.outcome, "topics": TOPICS,
            "can_help": [{"id": u.id, "name": u.full_name} for u in users_with(db, NEED[r.kind]) if u.id not in (r.hidden_from, r.user_id)],
            "notes": [{"text": x.text, "by": n.get(x.author_id, ""), "from_sender": x.from_sender, "to_sender": x.to_sender, "created_at": x.created_at} for x in r.notes],
            "seen_by": [{"name": n.get(v.user_id, ""), "at": v.last_at} for v in db.scalars(select(W).where(W.request_id == r.id).order_by(W.first_at))]}


@router.get("/inbox/{rid}")
def one(rid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = open_one(db, rid, user)
    W = m.CareView
    db.execute(insert(W).values(request_id=rid, user_id=user.id).on_conflict_do_update(index_elements=[W.request_id, W.user_id], set_={"last_at": now()}))
    db.commit()
    return for_leader(db, r)


@router.post("/inbox/{rid}")
def handle(rid: UUID, body: NoteIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = open_one(db, rid, user)
    if not body.text and not body.status:
        raise HTTPException(422, {"field": "text", "message": "Write a note or choose a new status."})
    if body.text:
        r.notes.append(m.CareNote(author_id=user.id, text=body.text, to_sender=body.to_sender))
        if r.status == "new":
            r.status = "in_progress"
        if body.to_sender and r.user_id:
            notify(db, [db.get(User, r.user_id)], f"Answer to your request: {r.reference}", "", "/dashboard/care")
    if body.status:
        r.status, r.closed_at = body.status, now() if body.status == "closed" else None
    audit(db, user, "care.handled", "care", r.id, f"{r.reference}: {r.status}", request=request)
    db.commit()
    return for_leader(db, r)


@router.put("/inbox/{rid}")
def sort(rid: UUID, body: SortIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The subject, the responsible person and the result. Only somebody who may read this kind of request can become responsible."""
    r = open_one(db, rid, user)
    if body.topic and body.topic not in TOPICS:
        raise HTTPException(422, {"field": "topic", "message": "Choose from the list."})
    who = db.get(User, body.assigned_id) if body.assigned_id else None
    if body.assigned_id and (not who or not handles(who, r)):
        raise HTTPException(422, {"field": "assigned_id", "message": "Choose a person who may read this request."})
    if who and who.id != r.assigned_id and who.id != user.id:
        notify(db, [who], f"A request for you: {r.reference}", "", "/dashboard/care")
    r.topic, r.assigned_id, r.outcome = body.topic, body.assigned_id, body.outcome
    audit(db, user, "care.sorted", "care", r.id, r.reference, request=request)
    db.commit()
    return for_leader(db, r)


def forget_old(db: Session) -> int:
    """Closed requests are deleted after the time that the choir chose."""
    old = [C.status == "closed", C.closed_at < now() - timedelta(days=round(get_group(db, "system").care_keep_months * 30.44))]
    keys = db.execute(select(C.file_backend, C.file_key).where(*old, C.file_key != "")).all()
    n = db.execute(delete(C).where(*old)).rowcount
    db.commit()
    for backend, key in keys:
        files.discard(backend, key)
    return n


def waiting(db: Session, user: User) -> int:
    kinds = [k for k, p in NEED.items() if p in permissions_of(user)]
    return db.scalar(select(func.count()).select_from(C).where(C.kind.in_(kinds), C.status == "new", C.hidden_from.is_distinct_from(user.id), C.user_id.is_distinct_from(user.id))) if kinds else 0
