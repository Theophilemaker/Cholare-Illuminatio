"""The official documents: written part by part, checked by a second leader, kept in editions, printed as PDF and shown to visitors."""
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, member, now, permissions_of, rate_limit, require
from ...models import User
from ...services import doctext
from ...services.notify import notify, users_with
from ...services.papers import complete, open_points, printed
from ...services.storage import get_storage

router = APIRouter(tags=["Official documents"])
P, Ed = m.Paper, m.PaperEdition
WRITE, APPROVE = "documents.manage", "documents.approve"
KIND = {"constitution": "constitution", "music": "policy", "conduct": "policy", "strategy": "report"}


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Part(In):
    title: str = Field(min_length=2, max_length=160)
    body: str = Field(default="", max_length=20000)
    auto: str = Field(default="", max_length=60, pattern=r"^[a-z+]*$")


class PaperIn(In):
    title: str = Field(min_length=3, max_length=160)
    about: str = Field(default="", max_length=300)
    sections: list[Part] = Field(min_length=1, max_length=60)
    version: int


class Step(In):
    action: str = Field(pattern="^(submit|approve|return|take_back|show|hide)$")
    note: str = Field(default="", max_length=500)
    version: int | None = None


def find(db: Session, code: str, lock: bool = False) -> P:
    q = select(P).where(P.code == code)
    p = db.scalar(q.with_for_update() if lock else q)
    if not p:
        raise HTTPException(404, "This document is not available.")
    return p


def last(db: Session, p: P, number: int | None = None) -> Ed | None:
    return db.scalar(select(Ed).where(Ed.paper_id == p.id, Ed.number == (number or p.number)))


def staff(user: User) -> bool:
    return bool({WRITE, APPROVE} & permissions_of(user))


def name(db: Session, uid) -> str:
    return db.scalar(select(User.full_name).where(User.id == uid)) or "" if uid else ""


def row(db: Session, p: P, user: User) -> dict:
    e = last(db, p) if p.number else None
    d = {"code": p.code, "title": p.title if staff(user) else e.title, "about": p.about, "number": p.number, "approved_at": e.approved_at if e else None, "is_public": p.is_public}
    if staff(user):
        d |= {"status": p.status, "open": open_points(complete(db, p.sections)), "parts": len(p.sections), "updated_at": p.updated_at}
    return d


def whole(db: Session, p: P, user: User) -> dict:
    d, e, perms = row(db, p, user), last(db, p) if p.number else None, permissions_of(user)
    d["edition"] = {"number": e.number, "title": e.title, "sections": e.sections, "approved_at": e.approved_at, "approved_by": name(db, e.approved_by)} if e else None
    if staff(user):
        d |= {"version": p.version, "sections": [{**s, "facts": f["facts"]} for s, f in zip(p.sections, complete(db, p.sections), strict=True)], "note": p.note, "submitted_by": name(db, p.submitted_by), "can_write": WRITE in perms and p.status != "review",
              "can_submit": WRITE in perms and p.status in ("draft", "returned"), "can_decide": APPROVE in perms and p.status == "review" and p.submitted_by != user.id, "can_show": APPROVE in perms and bool(e),
              "editions": [{"number": x.number, "at": x.approved_at, "by": name(db, x.approved_by)} for x in db.scalars(select(Ed).where(Ed.paper_id == p.id).order_by(Ed.number.desc()))]}
    return d


@router.get("/papers")
def papers(user: User = Depends(member), db: Session = Depends(get_db)):
    rows = [p for p in db.scalars(select(P).order_by(P.created_at, P.title)) if staff(user) or p.number]
    order = ["profile", "strategy", "constitution", "music", "conduct"]
    rows.sort(key=lambda p: order.index(p.code) if p.code in order else 9)
    return {"staff": staff(user), "items": [row(db, p, user) for p in rows]}


@router.get("/papers/{code}")
def paper(code: str, user: User = Depends(member), db: Session = Depends(get_db)):
    p = find(db, code)
    if not staff(user) and not p.number:
        raise HTTPException(404, "This document is not available.")
    return whole(db, p, user)


@router.put("/papers/{code}")
def write(code: str, body: PaperIn, request: Request, user: User = Depends(require(WRITE)), db: Session = Depends(get_db)):
    p = find(db, code, True)
    if p.status == "review":
        raise HTTPException(409, "This document waits for a decision. Take it back before you change it.")
    if body.version != p.version:
        raise HTTPException(409, "Somebody else changed this document. Open it again, so that nothing gets lost.")
    p.title, p.about, p.sections, p.version = body.title, body.about, [s.model_dump() for s in body.sections], p.version + 1
    p.status = "draft"
    audit(db, user, "paper.updated", "paper", p.id, p.title, request=request)
    db.commit()
    return whole(db, p, user)


@router.post("/papers/{code}")
def step(code: str, body: Step, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    p, perms, url = find(db, code, True), permissions_of(user), f"/dashboard/papers?open={code}"
    if (WRITE if body.action in ("submit", "take_back") else APPROVE) not in perms:
        raise HTTPException(403, "Your role does not allow this action.")
    if body.action in ("submit", "take_back"):
        if p.status not in (("draft", "returned") if body.action == "submit" else ("review",)):
            raise HTTPException(409, "This step is not possible now.")
        if body.action == "submit":
            if n := open_points(complete(db, p.sections)):
                raise HTTPException(409, f"Open points: {n}")
            p.status, p.submitted_by, p.note = "review", user.id, ""
            notify(db, [u for u in users_with(db, APPROVE) if u.id != user.id], f"Document to approve: {p.title}", f"From {user.full_name}", url)
        else:
            p.status = "draft"
    elif body.action in ("approve", "return"):
        if p.status != "review" or (body.version is not None and body.version != p.version):
            raise HTTPException(409, "This version is not waiting for approval.")
        if p.submitted_by == user.id:
            raise HTTPException(403, "Another leader must approve the document that you prepared.")
        if body.action == "return":
            if len(body.note) < 3:
                raise HTTPException(422, {"field": "note", "message": "Write a short reason."})
            p.status, p.note = "returned", body.note
        else:
            p.status, p.note, p.number = "approved", body.note, p.number + 1
            e = Ed(paper_id=p.id, number=p.number, title=p.title, sections=complete(db, p.sections), written_by=p.submitted_by, approved_by=user.id, approved_at=now())
            db.add(e)
            db.flush()
            keep(db, p, e, user)
        if w := db.get(User, p.submitted_by) if p.submitted_by else None:
            notify(db, [w], f"{'Document approved' if body.action == 'approve' else 'Document returned'}: {p.title}", body.note[:300], url)
    else:
        if not p.number:
            raise HTTPException(409, "This document is not approved yet.")
        p.is_public = body.action == "show"
    audit(db, user, f"paper.{body.action}", "paper", p.id, f"{p.title}{f', edition {p.number}' if body.action == 'approve' else ''}", request=request)
    db.commit()
    return whole(db, p, user)


def keep(db: Session, p: P, e: Ed, user: User) -> None:
    """The approved edition also goes into the knowledge centre, where members search it and the assistant finds its answers."""
    data = printed(db, e.title, p.about, e.sections, e.number, e.approved_at, user.full_name).body
    st, key = get_storage(), f"documents/{uuid4().hex}/file.pdf"
    try:
        st.put(key, data, "application/pdf")
    except Exception:
        raise HTTPException(502, "The file could not be saved to storage. Please try again.")
    d = db.get(m.Document, p.document_id) if p.document_id else None
    if not d:
        d = m.Document(title=p.title, category=KIND.get(p.code, "other"), description=p.about, audience="members", tags=["official"], created_by=e.written_by)
        db.add(d)
        db.flush()
        p.document_id = d.id
    d.title, d.updated_at, d.is_archived = p.title, now(), False
    v = m.DocumentVersion(number=(d.versions[-1].number if d.versions else 0) + 1, status="approved", note=f"Edition {e.number}", file_backend=st.name, file_key=key, file_name=f"{p.code}-{e.number}.pdf", file_mime="application/pdf", file_size=len(data),
                          created_by=e.written_by, submitted_at=e.approved_at, decided_by=user.id, decided_at=e.approved_at)
    d.versions.append(v)
    db.flush()
    doctext.index(db, d, v)


def file(db: Session, p: P, e: Ed | None, inline: bool = False):
    if e:
        return printed(db, e.title, p.about, e.sections, e.number, e.approved_at, name(db, e.approved_by), inline=inline)
    return printed(db, p.title, p.about, complete(db, p.sections), 0, None, "", inline=inline)


@router.get("/papers/{code}/pdf")
def as_pdf(code: str, draft: bool = False, number: int | None = None, view: bool = False, user: User = Depends(member), db: Session = Depends(get_db)):
    p = find(db, code)
    rate_limit(db, f"pdf:{user.id}", 60, 3600)
    if (draft or number) and not staff(user):
        raise HTTPException(403, "Your role does not allow this action.")
    e = None if draft else last(db, p, number)
    if not draft and not e:
        raise HTTPException(404, "This document is not available.")
    return file(db, p, e, view)


@router.get("/papers/{code}/editions/{number}")
def edition(code: str, number: int, user: User = Depends(member), db: Session = Depends(get_db)):
    e = last(db, find(db, code), number) if staff(user) else None
    if not e:
        raise HTTPException(404, "This document is not available.")
    return {"number": e.number, "title": e.title, "sections": e.sections, "approved_at": e.approved_at, "approved_by": name(db, e.approved_by)}


# ---------------------------------------------------------------- for visitors
@router.get("/site/papers")
def site_papers(db: Session = Depends(get_db)):
    return [{"code": p.code, "title": e.title, "about": p.about, "approved_at": e.approved_at} for p in db.scalars(select(P).where(P.is_public, P.number > 0).order_by(P.title)) if (e := last(db, p))]


@router.get("/site/papers/{code}")
def site_paper(code: str, db: Session = Depends(get_db)):
    p = find(db, code)
    e = last(db, p) if p.is_public and p.number else None
    if not e:
        raise HTTPException(404, "This document is not available.")
    return {"code": p.code, "title": e.title, "about": p.about, "number": e.number, "approved_at": e.approved_at, "sections": e.sections}


@router.get("/site/papers/{code}/pdf")
def site_pdf(code: str, request: Request, db: Session = Depends(get_db)):
    from ...core.deps import client_ip
    rate_limit(db, f"paper:{client_ip(request)}", 20, 3600)
    p = find(db, code)
    if not (p.is_public and p.number):
        raise HTTPException(404, "This document is not available.")
    return file(db, p, last(db, p))
