"""Forms that leaders build themselves, with an approval by one to three roles. This is not a chat: the sender and the leaders only exchange decisions."""
import re
import secrets
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, client_ip, current_user, is_full_access, is_leader, is_member, jsonable, now, permissions_of, rate_limit, require
from ...models import User
from ...services import files
from ...services.emailer import send
from ...services.notify import active_members, notify
from ...services.table import csv_file

router = APIRouter(tags=["Forms builder"])
F, E = m.FormDef, m.FormEntry
CAN = require("forms.manage")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Question(Strict):
    id: str = Field(default="", max_length=12, pattern=r"^[a-z0-9]*$")
    kind: Literal["text", "area", "number", "date", "one", "many", "yes", "file"]
    label: str = Field(min_length=1, max_length=300)
    hint: str = Field(default="", max_length=300)
    options: list[Annotated[str, Field(min_length=1, max_length=160)]] = Field(default=[], max_length=30)
    required: bool = True

    @model_validator(mode="after")
    def choices(self):
        if self.kind in ("one", "many"):
            if len(set(self.options)) < 2:
                raise ValueError("Give at least two different choices")
        else:
            self.options = []
        return self


class FormIn(Strict):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=3000)
    audience: Literal["members", "leaders", "public"] = "members"
    fields: list[Question] = Field(min_length=1, max_length=40)
    steps: list[str] = Field(default=[], max_length=3)
    closes_at: datetime | None = None
    once: bool = False

    @model_validator(mode="after")
    def files_need_an_account(self):
        if self.audience == "public" and any(q.kind == "file" for q in self.fields):
            raise ValueError("Visitors cannot send files. Remove that question, or choose members")
        return self


def may_fill(f: F, user: User | None) -> bool:
    if f.status != "open" or f.closes_at and f.closes_at < now():
        return False
    return f.audience == "public" or bool(user) and (f.audience == "members" and is_member(user) or f.audience == "leaders" and is_leader(user))


def roles_of(user: User) -> set[str]:
    return {r.role_code for r in user.roles}


def decides(e: E, user: User) -> bool:
    """Only the role whose turn it is, never about the own form, and never two steps by the same person."""
    already = {h.get("id") for h in e.history[-e.step:]} if e.step else set()
    return str(user.id) not in already and e.status == "waiting" and e.step < len(e.steps) and e.user_id != user.id and (e.steps[e.step] in roles_of(user) or is_full_access(user))


def reads(e: E, user: User) -> bool:
    return e.user_id == user.id or bool(set(e.steps) & roles_of(user)) or is_full_access(user) or not e.steps and "forms.manage" in permissions_of(user)


def deciders(db: Session, e: E) -> list[User]:
    if e.step >= len(e.steps):
        return []
    q = select(User).join(m.UserRole, m.UserRole.user_id == User.id).where(User.account_status == "active", m.UserRole.role_code == e.steps[e.step])
    return [u for u in db.scalars(q) if u.id != e.user_id]


def form_out(f: F) -> dict:
    return jsonable(f, hide=("created_by",))


def entry_out(db: Session, e: E, user: User, whole: bool = False) -> dict:
    d = {"id": e.id, "reference": e.reference, "title": db.get(F, e.form_id).title, "name": e.name, "status": e.status, "step": e.step, "steps": e.steps, "created_at": e.created_at, "mine": e.user_id == user.id, "can_decide": decides(e, user)}
    if whole:
        ids = [UUID(e.answers[q["id"]]) for q in e.fields if q["kind"] == "file" and e.answers.get(q["id"])]
        d["files"] = {str(i): n for i, n in db.execute(select(m.PrivateFile.id, m.PrivateFile.file_name).where(m.PrivateFile.id.in_(ids)))} if ids else {}
        d |= {"fields": e.fields, "answers": e.answers, "history": [{k: v for k, v in h.items() if k != "id"} for h in e.history], "email": e.email if e.user_id != user.id else "", "can_edit": e.user_id == user.id and e.status == "returned", "can_withdraw": e.user_id == user.id and e.status in ("waiting", "returned")}
    return d


def clean(fields: list[dict], answers: dict, db: Session | None = None, user: User | None = None) -> dict:
    """Checks each answer against its question. Anything else is refused."""
    out = {}
    for q in fields:
        v, bad = answers.get(q["id"]), lambda msg: HTTPException(422, {"field": q["id"], "message": msg})  # noqa: B023
        if isinstance(v, str):
            v = v.strip()
        if v in (None, "", []) or q["kind"] == "yes" and v is False and not q["required"]:
            if q["required"]:
                raise bad("Please answer this question.")
            continue
        k = q["kind"]
        if k in ("text", "area"):
            if not isinstance(v, str) or len(v) > (300 if k == "text" else 5000):
                raise bad("This answer is too long.")
        elif k == "number":
            if not re.fullmatch(r"-?\d{1,12}([.,]\d{1,4})?", str(v)):
                raise bad("Write a number.")
            v = str(v).replace(",", ".")
        elif k == "date":
            try:
                v = date.fromisoformat(str(v)).isoformat()
            except ValueError:
                raise bad("Choose a date.")
        elif k == "one":
            if v not in q["options"]:
                raise bad("Choose from the list.")
        elif k == "many":
            if not isinstance(v, list) or not set(map(str, v)) <= set(q["options"]):
                raise bad("Choose from the list.")
            v = [o for o in q["options"] if o in v]
        elif k == "file":
            try:
                f = db.get(m.PrivateFile, UUID(str(v))) if db and user else None
            except ValueError:
                f = None
            if not f or f.kind != "form" or f.created_by != user.id:
                raise bad("Upload the file again.")
            v = str(f.id)
        elif v is not True:
            raise bad("Please tick this box.") if q["required"] else bad("Choose from the list.")
        out[q["id"]] = v
    return out


# ---------------------------------------------------------------- build
@router.get("/form-builder")
def builder(user: User = Depends(CAN), db: Session = Depends(get_db)):
    n = dict(db.execute(select(E.form_id, func.count()).group_by(E.form_id)).all())
    return {"items": [{**form_out(f), "entries": n.get(f.id, 0)} for f in db.scalars(select(F).order_by(F.created_at.desc()))],
            "roles": [{"code": r.code, "name": r.name} for r in db.scalars(select(m.Role).where(m.Role.is_leadership).order_by(m.Role.position))]}


def put(db: Session, f: F, body: FormIn) -> None:
    known = set(db.scalars(select(m.Role.code).where(m.Role.is_leadership)))
    if not set(body.steps) <= known or len(set(body.steps)) != len(body.steps):
        raise HTTPException(422, {"field": "steps", "message": "Choose different roles from the list."})
    d, ids = body.model_dump(), set()
    for q in d["fields"]:
        if not q["id"] or q["id"] in ids:
            q["id"] = secrets.token_hex(4)
        ids.add(q["id"])
    for k, v in d.items():
        setattr(f, k, v)


@router.post("/form-builder", status_code=201)
def new_form(body: FormIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    f = F(created_by=user.id, status="draft")
    put(db, f, body)
    db.add(f)
    db.flush()
    audit(db, user, "form.created", "form", f.id, f.title, request=request)
    db.commit()
    return form_out(f)


def find_form(db: Session, fid: UUID) -> F:
    f = db.get(F, fid)
    if not f:
        raise HTTPException(404, "This form is not available.")
    return f


@router.put("/form-builder/{fid}")
def edit_form(fid: UUID, body: FormIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    f = find_form(db, fid)
    before = {"steps": f.steps, "audience": f.audience}
    put(db, f, body)
    audit(db, user, "form.updated", "form", f.id, f.title, before=before, after={"steps": f.steps, "audience": f.audience}, request=request)
    db.commit()
    return form_out(f)


class StatusIn(Strict):
    status: Literal["open", "closed"]
    tell: bool = False


@router.post("/form-builder/{fid}/status")
def open_form(fid: UUID, body: StatusIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    f = find_form(db, fid)
    for code in f.steps if body.status == "open" else []:
        if not db.scalar(select(User.id).join(m.UserRole, m.UserRole.user_id == User.id).where(User.account_status == "active", m.UserRole.role_code == code).limit(1)):
            raise HTTPException(409, f"Nobody has the role {db.get(m.Role, code).name}, so nobody could decide.")
    f.status = body.status
    if body.status == "open" and body.tell and f.audience != "public":
        notify(db, [u for u in active_members(db) if u.id != user.id and may_fill(f, u)], f"New form: {f.title}", "", "/dashboard/forms")
    audit(db, user, f"form.{body.status}", "form", f.id, f.title, request=request)
    db.commit()
    return form_out(f)


@router.delete("/form-builder/{fid}")
def delete_form(fid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    f = find_form(db, fid)
    if db.scalar(select(E.id).where(E.form_id == fid).limit(1)):
        raise HTTPException(409, "This form already has answers. Close it instead, so the history is kept.")
    audit(db, user, "form.deleted", "form", fid, f.title, request=request)
    db.delete(f)
    db.commit()
    return {"ok": True}


@router.get("/form-builder/{fid}/answers.csv")
def export(fid: UUID, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    f = find_form(db, fid)
    rows = [e for e in db.scalars(select(E).where(E.form_id == fid).order_by(E.created_at)) if e.user_id != user.id and reads(e, user)]
    if not rows:
        raise HTTPException(404, "There is nothing here for you.")
    heads: dict[str, str] = {}
    for e in rows:
        heads.update({q["id"]: q["label"] for q in e.fields})
    say = lambda v: ", ".join(v) if isinstance(v, list) else "yes" if v is True else "" if v is None else str(v)  # noqa: E731
    audit(db, user, "form.exported", "form", fid, f"{f.title}: {len(rows)} rows", request=request)
    db.commit()
    return csv_file("cims-form", ["Reference", "Date", "Name", "Status", *heads.values()], [[e.reference, f"{e.created_at:%Y-%m-%d}", e.name, e.status, *(say(e.answers.get(k)) for k in heads)] for e in rows])


# ---------------------------------------------------------------- fill in and decide
@router.get("/my-forms")
def my_forms(user: User = Depends(current_user), db: Session = Depends(get_db)):
    done = set(db.scalars(select(E.form_id).where(E.user_id == user.id, E.status != "withdrawn")))
    mine = [entry_out(db, e, user) for e in db.scalars(select(E).where(E.user_id == user.id).order_by(E.created_at.desc()).limit(100))]
    others = [e for e in db.scalars(select(E).where(or_(E.user_id != user.id, E.user_id.is_(None))).order_by(E.created_at.desc()).limit(500)) if reads(e, user)] if is_leader(user) else []
    return {"open": [{**form_out(f), "done": f.once and f.id in done} for f in db.scalars(select(F).where(F.status == "open").order_by(F.title)) if may_fill(f, user)], "mine": mine,
            "decide": [entry_out(db, e, user) for e in others if decides(e, user)], "all": [entry_out(db, e, user) for e in others[:200]], "can_build": "forms.manage" in permissions_of(user)}


@router.get("/form-roles")
def role_names(_: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"code": r.code, "name": r.name} for r in db.scalars(select(m.Role).where(m.Role.is_leadership).order_by(m.Role.position))]


def reference(db: Session) -> str:
    from sqlalchemy import text
    db.execute(text("select pg_advisory_xact_lock(4212)"))
    year = now().year
    last = db.scalar(select(func.max(E.reference)).where(E.reference.like(f"FR-{year}-%")))
    return f"FR-{year}-{(int(last.rsplit('-', 1)[1]) if last else 0) + 1:05d}"


def log(e: E, what: str, by: str, note: str = "") -> None:
    e.history = [*e.history, {"what": what, "by": by, "note": note, "at": now().isoformat()}]


def tell_next(db: Session, e: E, title: str) -> None:
    notify(db, deciders(db, e), f"Form to decide: {title}", f"From {e.name} ({e.reference})", "/dashboard/forms")


class AnswersIn(Strict):
    answers: dict[str, str | bool | list[str] | int | float | None] = Field(max_length=60)


@router.post("/my-forms/{fid}", status_code=201)
def fill(fid: UUID, body: AnswersIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    f = find_form(db, fid)
    if not may_fill(f, user):
        raise HTTPException(409, "This form is closed.")
    if f.once and db.scalar(select(E.id).where(E.form_id == fid, E.user_id == user.id, E.status != "withdrawn").limit(1)):
        raise HTTPException(409, "You have already sent this form.")
    rate_limit(db, f"form:{user.id}", 20, 3600)
    answers = clean(f.fields, body.answers, db, user)
    e = E(reference=reference(db), form_id=fid, user_id=user.id, name=user.full_name, email=user.email, fields=f.fields, answers=answers, steps=f.steps, status="waiting" if f.steps else "received", history=[])
    log(e, "sent", user.full_name)
    db.add(e)
    db.flush()
    tell_next(db, e, f.title)
    db.commit()
    return entry_out(db, e, user, True)


def find_entry(db: Session, eid: UUID, user: User) -> E:
    e = db.scalar(select(E).where(E.id == eid).with_for_update())
    if not e or not reads(e, user):
        raise HTTPException(404, "This form is not available.")
    return e


@router.get("/form-entries/{eid}")
def one(eid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return entry_out(db, find_entry(db, eid, user), user, True)


@router.put("/form-entries/{eid}")
def again(eid: UUID, body: AnswersIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = find_entry(db, eid, user)
    if e.user_id != user.id or e.status != "returned":
        raise HTTPException(409, "This form can no longer be changed.")
    e.answers, e.status = clean(e.fields, body.answers, db, user), "waiting"
    log(e, "sent again", user.full_name)
    tell_next(db, e, db.get(F, e.form_id).title)
    db.commit()
    return entry_out(db, e, user, True)


@router.post("/form-entries/{eid}/withdraw")
def withdraw(eid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = find_entry(db, eid, user)
    if e.user_id != user.id or e.status not in ("waiting", "returned"):
        raise HTTPException(409, "This form can no longer be changed.")
    e.status = "withdrawn"
    log(e, "withdrawn", user.full_name)
    db.commit()
    return entry_out(db, e, user, True)


class DecideIn(Strict):
    decision: Literal["approve", "reject", "return"]
    note: str = Field(default="", max_length=1000)


@router.post("/form-entries/{eid}/decide")
def decide(eid: UUID, body: DecideIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = find_entry(db, eid, user)
    if not decides(e, user):
        raise HTTPException(409, "It is not your turn to decide about this form.")
    if body.decision != "approve" and not body.note:
        raise HTTPException(422, {"field": "note", "message": "Write a short reason. The sender will see it."})
    if body.decision == "return" and not e.user_id:
        raise HTTPException(409, "A visitor cannot change the form. Approve it or say no.")
    title = db.get(F, e.form_id).title
    what = {"approve": "approved", "reject": "rejected", "return": "returned"}[body.decision]
    log(e, what, user.full_name, body.note)
    e.history = [*e.history[:-1], {**e.history[-1], "id": str(user.id)}]
    if body.decision == "approve":
        e.step += 1
        if e.step < len(e.steps):
            tell_next(db, e, title)
        else:
            e.status = "approved"
    else:
        e.status, e.step = what, 0 if body.decision == "return" else e.step
    sender = db.get(User, e.user_id) if e.user_id else None
    if e.status != "waiting" and sender:
        notify(db, [sender], {"approved": f"Your form was approved: {title}", "rejected": f"Your form was not accepted: {title}", "returned": f"Please correct your form: {title}"}[e.status], body.note, "/dashboard/forms")
    audit(db, user, f"form.{what}", "form", e.id, f"{e.reference} {title}", request=request)
    db.commit()
    if e.status in ("approved", "rejected") and not sender and e.email:
        send(db, e.email, "form_decision", f"{title} ({e.reference})", [f"Hello {e.name},", "Your request was approved." if e.status == "approved" else "Your request was not accepted.", *([body.note] if body.note else [])])
    return entry_out(db, e, user, True)


@router.post("/form-files", status_code=201)
def form_file(file: UploadFile = File(), user: User = Depends(current_user), db: Session = Depends(get_db)):
    """A file that waits for its form. Without a form it is deleted after two days."""
    if not (is_member(user) or is_leader(user)):
        raise HTTPException(403, "This area opens when your membership is approved.")
    rate_limit(db, f"files:{user.id}", 30, 3600)
    f = m.PrivateFile(kind="form", created_by=user.id, **files.store(file, "forms", files.sniff_document, "Upload a PDF, Word, Excel, PowerPoint, JPG or PNG file. Files with macros are not accepted."))
    db.add(f)
    db.commit()
    return {"id": f.id, "name": f.file_name}


@router.get("/private-files/{fid}")
def open_private(fid: UUID, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    f = db.get(m.PrivateFile, fid)
    ok = False
    if f and f.kind == "receipt":
        ok = "finance.view" in permissions_of(user)
    elif f:
        ok = f.created_by == user.id or any(reads(e, user) for e in db.scalars(select(E).where(E.user_id == f.created_by)) if str(f.id) in e.answers.values())
    if not ok:
        raise HTTPException(404, "There is no file here.")
    return files.send_file(f, request)


# ---------------------------------------------------------------- visitors
@router.get("/site/forms")
def public_forms(db: Session = Depends(get_db)):
    return [{"id": f.id, "title": f.title, "summary": f.description[:200]} for f in db.scalars(select(F).where(F.status == "open", F.audience == "public").order_by(F.title)) if may_fill(f, None)]


@router.get("/site/forms/{fid}")
def public_form(fid: UUID, db: Session = Depends(get_db)):
    f = db.get(F, fid)
    if not f or f.audience != "public" or not may_fill(f, None):
        raise HTTPException(404, "This form is not available.")
    return {"id": f.id, "title": f.title, "description": f.description, "fields": f.fields}


class PublicIn(AnswersIn):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    consent: Literal[True]
    website: str = ""


@router.post("/site/forms/{fid}", status_code=201)
def public_fill(fid: UUID, body: PublicIn, request: Request, db: Session = Depends(get_db)):
    rate_limit(db, f"public-form:{client_ip(request)}", 6, 3600)
    f = db.get(F, fid)
    if not f or f.audience != "public" or not may_fill(f, None):
        raise HTTPException(404, "This form is not available.")
    if body.website:  # a hidden field that only simple robots fill in
        return {"reference": "FR-0000-00000"}
    answers = clean(f.fields, body.answers)
    e = E(reference=reference(db), form_id=fid, name=body.full_name, email=str(body.email).lower(), fields=f.fields, answers=answers, steps=f.steps, status="waiting" if f.steps else "received", history=[])
    log(e, "sent", body.full_name)
    db.add(e)
    db.flush()
    tell_next(db, e, f.title)
    db.commit()
    return {"reference": e.reference}
