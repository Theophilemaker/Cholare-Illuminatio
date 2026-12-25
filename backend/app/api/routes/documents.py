"""Document centre: categories, versions, approval by a second leader, who may read, and who opened."""
from datetime import timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import Text, cast, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, current_user, is_leader, is_member, now, optional_user, permissions_of, rate_limit, require
from ...models import User
from ...services import doctext
from ...services.files import discard, send_file, sniff_document, store
from ...services.notify import notify, users_with
from ...services.site import get_group
from .site import MEMBERS_ONLY, insider

router = APIRouter(tags=["Documents"])
D, V = m.Document, m.DocumentVersion
Category = Literal["constitution", "policy", "minutes", "report", "letter", "programme", "history", "handover", "form", "other"]
MANAGE, APPROVE = "documents.manage", "documents.approve"
WRONG_FILE = "Upload a PDF, Word, Excel, PowerPoint, JPG or PNG file. Files with macros are not accepted."


class DocIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=2, max_length=200)
    category: Category = "other"
    tags: list[str] = Field(default=[], max_length=12)
    description: str = Field(default="", max_length=2000)
    audience: Literal["people", "leaders", "members", "public"] = "leaders"
    people_ids: list[UUID] = Field(default=[], max_length=300)

    @field_validator("tags")
    @classmethod
    def words(cls, v):
        return list(dict.fromkeys(x.strip().lower()[:30] for x in v if x.strip()))


def staff(user: User | None) -> bool:
    return bool(user and {MANAGE, APPROVE} & permissions_of(user))


def current(d: D) -> V | None:
    return next((v for v in reversed(d.versions) if v.status == "approved"), None)


def may_read(d: D, user: User | None) -> bool:
    """A document for named people is also closed for other document managers. Only its author and an approver see it."""
    if user and d.audience == "people":
        return user.id == d.created_by or user.id in {p.user_id for p in d.people} or APPROVE in permissions_of(user)
    if staff(user):
        return True
    if not current(d) or d.is_archived:
        return False
    return d.audience == "public" or bool(user) and (d.audience == "members" and is_member(user) or d.audience == "leaders" and is_leader(user))


def out(d: D, user: User | None, names: dict, full: bool = False) -> dict:
    cur, last, work = current(d), d.versions[-1] if d.versions else None, staff(user)
    r = {"id": d.id, "title": d.title, "category": d.category, "tags": d.tags, "description": d.description, "audience": d.audience, "is_archived": d.is_archived, "updated_at": d.updated_at,
         "current": {"id": cur.id, "number": cur.number, "file_name": cur.file_name, "file_size": cur.file_size, "date": cur.decided_at} if cur else None}
    if cur and d.summary and (work or d.summary_status == "checked"):
        r["summary"], r["summary_status"] = d.summary, d.summary_status
    if work:
        r["last"] = {"status": last.status, "number": last.number} if last else None
        r["people_ids"] = [p.user_id for p in d.people]
    if work and full:
        r["versions"] = [{"id": v.id, "number": v.number, "status": v.status, "note": v.note, "file_name": v.file_name, "file_size": v.file_size, "by": names.get(v.created_by, ""), "created_at": v.created_at,
                          "decided_by": names.get(v.decided_by, ""), "decided_at": v.decided_at, "decision_note": v.decision_note, "mine": v.created_by == user.id} for v in reversed(d.versions)]
    return r


def names(db: Session) -> dict:
    return dict(db.execute(select(User.id, User.full_name)).all())


def find(db: Session, did: UUID, user: User | None) -> D:
    d = db.get(D, did)
    if not d or not may_read(d, user):
        raise HTTPException(404, "This document is not available.")
    return d


@router.get("/documents")
def documents(category: str = "", q: str = "", status: str = "", tag: str = "", user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    """Restricted documents never appear, not even their title."""
    if user and user.must_change_password:
        user = None
    s = select(D)
    if category:
        s = s.where(D.category == category)
    if q:
        s = s.where(or_(D.title.icontains(q, autoescape=True), D.description.icontains(q, autoescape=True), cast(D.tags, Text).icontains(q, autoescape=True)))
    if tag:
        s = s.where(D.tags.contains([tag]))
    s = s.where(D.is_archived == (status == "archived" and staff(user)))
    rows = [d for d in db.scalars(s.order_by(D.updated_at.desc()).limit(1000)) if may_read(d, user)]
    if status in ("draft", "review", "returned") and staff(user):
        rows = [d for d in rows if d.versions and d.versions[-1].status == status]
    if not user:
        rows = [d for d in rows if d.audience == "public"]
    open_ = [d for d in db.scalars(select(D).where(~D.is_archived)) if may_read(d, user) and (user or d.audience == "public")]
    ok, new = [d for d in open_ if current(d)], now() - timedelta(days=30)
    return {"items": [out(d, user, {}) for d in rows[:200]], "waiting": sum(1 for d in open_ if any(v.status == "review" and v.created_by != user.id for v in d.versions)) if staff(user) else 0,
            "tags": sorted({t for d in ok for t in d.tags}), "numbers": {"approved": len(ok), "new": sum(bool((x := current(d)).decided_at and x.decided_at >= new) for d in ok), "history": sum(d.category == "history" for d in ok), "rules": sum(d.category in ("constitution", "policy") for d in ok)}}


@router.get("/documents/{did}")
def document(did: UUID, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    d = find(db, did, user)
    n = names(db) if staff(user) else {}
    r = out(d, user, n, True)
    if staff(user):
        O = m.DocumentOpen
        r["opens"] = [{"name": n.get(o.user_id, ""), "number": o.number, "at": o.opened_at} for o in db.scalars(select(O).where(O.document_id == did).order_by(O.id.desc()).limit(50))]
    return r


@router.get("/documents/files/{vid}")
def download(vid: UUID, request: Request, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    v = db.get(V, vid)
    d = find(db, v.document_id, user) if v else None
    if not d or (v != current(d) and not staff(user)):
        raise HTTPException(404, "This document is not available.")
    if d.audience == "public" and get_group(db, "visitors").downloads_members_only and not staff(user) and not insider(user):
        raise HTTPException(403 if user else 401, MEMBERS_ONLY)
    if user and d.audience != "public":
        db.add(m.DocumentOpen(document_id=d.id, number=v.number, user_id=user.id))
        db.commit()
    return send_file(v, request)


def set_people(d: D, body: DocIn, db: Session) -> None:
    want = set(body.people_ids) if body.audience == "people" else set()
    if body.audience == "people" and not want:
        raise HTTPException(422, {"field": "people_ids", "message": "Choose at least one active member."})
    if want and len(set(db.scalars(select(User.id).where(User.id.in_(want), User.account_status == "active")))) != len(want):
        raise HTTPException(422, {"field": "people_ids", "message": "Choose active members from the list."})
    d.people = [p for p in d.people if p.user_id in want] + [m.DocumentPerson(user_id=i) for i in want - {p.user_id for p in d.people}]


def label(d: D) -> str:
    """The activity log is read by more people than a document for named people."""
    return "A private document" if d.audience == "people" else d.title


@router.post("/documents", status_code=201)
def create(body: DocIn, request: Request, user: User = Depends(require(MANAGE)), db: Session = Depends(get_db)):
    d = D(**body.model_dump(exclude={"people_ids"}), created_by=user.id)
    set_people(d, body, db)
    db.add(d)
    db.flush()
    audit(db, user, "document.created", "document", d.id, label(d), request=request)
    db.commit()
    return out(d, user, names(db), True)


@router.put("/documents/{did}")
def edit(did: UUID, body: DocIn, request: Request, user: User = Depends(require(MANAGE)), db: Session = Depends(get_db)):
    d = find(db, did, user)
    if current(d) and APPROVE not in permissions_of(user) and (body.audience != d.audience or body.audience == "people" and set(body.people_ids) != {p.user_id for p in d.people}):
        raise HTTPException(403, {"field": "audience", "message": "Only a leader who approves documents can change who reads an approved document."})
    for k, v in body.model_dump(exclude={"people_ids"}).items():
        setattr(d, k, v)
    set_people(d, body, db)
    if d.audience == "people":
        doctext.forget(db, d)
        d.summary = d.summary_status = ""
    audit(db, user, "document.updated", "document", d.id, label(d), request=request)
    db.commit()
    return out(d, user, names(db), True)


@router.post("/documents/{did}/versions", status_code=201)
def add_version(did: UUID, request: Request, note: str = Form("", max_length=500), file: UploadFile = File(), user: User = Depends(require(MANAGE)), db: Session = Depends(get_db)):
    """A draft that was not approved yet is replaced. An approved version always stays in the history."""
    rate_limit(db, f"upload:{user.id}", 120, 3600)
    d = db.scalar(select(D).where(D.id == find(db, did, user).id).with_for_update())
    last = d.versions[-1] if d.versions else None
    if last and last.status == "review":
        raise HTTPException(409, "A version is waiting for approval. Wait for the decision first.")
    saved = store(file, "documents", sniff_document, WRONG_FILE)
    d.versions.append(V(number=(last.number if last else 0) + 1, note=note.strip(), created_by=user.id, **saved))
    d.updated_at = now()
    audit(db, user, "document.version", "document", d.id, f"{label(d)}: version {d.versions[-1].number}", request=request)
    db.commit()
    return out(d, user, names(db), True)


class Decide(BaseModel):
    action: Literal["submit", "approve", "return"]
    note: str = Field(default="", max_length=2000)


@router.post("/documents/versions/{vid}")
def decide(vid: UUID, body: Decide, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    v = db.scalar(select(V).where(V.id == vid).with_for_update())
    d = find(db, v.document_id, user) if v else None
    perms = permissions_of(user)
    if not d or not staff(user):
        raise HTTPException(404, "This document is not available.")
    if body.action == "submit":
        if MANAGE not in perms:
            raise HTTPException(403, "Your role does not allow this action.")
        if v.status not in ("draft", "returned") or v is not d.versions[-1]:
            raise HTTPException(409, "Only the newest draft can be sent for approval.")
        v.status, v.submitted_at = "review", now()
        notify(db, [u for u in users_with(db, APPROVE) if u.id != v.created_by and may_read(d, u)], f"Document to approve: {d.title}", f"From {user.full_name}", "/dashboard/documents")
    else:
        if APPROVE not in perms:
            raise HTTPException(403, "Your role does not allow this action.")
        if v.created_by == user.id:
            raise HTTPException(403, "Another leader must approve the document that you prepared.")
        if v.status != "review":
            raise HTTPException(409, "This version is not waiting for approval.")
        if body.action == "return" and len(body.note.strip()) < 3:
            raise HTTPException(422, {"field": "note", "message": "Write a short reason."})
        v.status, v.decided_by, v.decided_at, v.decision_note = "approved" if body.action == "approve" else "returned", user.id, now(), body.note.strip()
        d.updated_at = now()
        if body.action == "approve":
            db.flush()
            doctext.index(db, d, v)
            d.summary = d.summary_status = ""  # the old summary belonged to the old text
        if v.created_by:
            notify(db, [db.get(User, v.created_by)], f"{'Document approved' if body.action == 'approve' else 'Document returned'}: {d.title}", v.decision_note[:300], "/dashboard/documents")
        if body.action == "approve" and d.audience == "people":
            notify(db, [db.get(User, p.user_id) for p in d.people if p.user_id != v.created_by], f"New document for you: {d.title}", "", "/dashboard/documents")
    audit(db, user, f"document.{ {'submit': 'submitted', 'approve': 'approved', 'return': 'returned'}[body.action]}", "document", d.id, f"{label(d)}: version {v.number}", request=request)
    db.commit()
    return out(d, user, names(db), True)


@router.post("/documents/{did}/archive")
def archive(did: UUID, body: dict, request: Request, user: User = Depends(require(MANAGE)), db: Session = Depends(get_db)):
    d = find(db, did, user)
    d.is_archived = body.get("archived") is True
    audit(db, user, "document.archived" if d.is_archived else "document.restored", "document", d.id, label(d), request=request)
    db.commit()
    return out(d, user, names(db), True)


@router.delete("/documents/{did}")
def delete(did: UUID, request: Request, user: User = Depends(require(MANAGE)), db: Session = Depends(get_db)):
    d = find(db, did, user)
    if any(v.status in ("approved", "review") for v in d.versions):
        raise HTTPException(409, "An approved document is part of the history. Archive it instead.")
    files = [(v.file_backend, v.file_key) for v in d.versions]
    audit(db, user, "document.deleted", "document", d.id, label(d), request=request)
    db.delete(d)
    db.commit()
    for f in files:
        discard(*f)
    return {"ok": True}


# ---------------------------------------------------------------- summaries
class SummaryIn(BaseModel):
    text: str = Field(max_length=4000)


@router.post("/documents/{did}/summary")
def make_summary(did: UUID, user: User = Depends(require(MANAGE)), db: Session = Depends(get_db)):
    """AI writes a draft. Readers see it only after a leader has checked it."""
    from ...ai.provider import AIUnavailable
    rate_limit(db, f"summary:{user.id}", 20, 3600)
    d = find(db, did, user)
    if not current(d) or d.audience == "people":
        raise HTTPException(409, "Only an approved document for a group can have a summary by AI.")
    try:
        done = doctext.summarise(db, d, current(d), user.id)
    except AIUnavailable as e:
        raise HTTPException(503, f"The AI service does not answer now. {e}".strip())
    if not done:
        raise HTTPException(409, "This file has no text that CIMS can read. Write the summary yourself.")
    return out(d, user, names(db), True)


@router.put("/documents/{did}/summary")
def check_summary(did: UUID, body: SummaryIn, request: Request, user: User = Depends(require(MANAGE)), db: Session = Depends(get_db)):
    d = find(db, did, user)
    if not current(d):
        raise HTTPException(409, "This document is not approved yet.")
    d.summary = body.text.strip()
    d.summary_status = "checked" if d.summary else ""
    audit(db, user, "document.summary_checked", "document", d.id, label(d), request=request)
    db.commit()
    return out(d, user, names(db), True)
