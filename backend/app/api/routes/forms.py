"""Public forms (contact, alumni, event registration, newsletter) and the admin inbox."""
import secrets
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, client_ip, jsonable, now, optional_user, rate_limit, require
from ...models import User
from ...services.emailer import send
from ...services.notify import notify, users_with
from ...services.site import get_group

router = APIRouter(tags=["Forms"])
Phone = Field(default="", max_length=30, pattern=r"^(|\+?[0-9 ()\-]{7,30})$")


class Form(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    website: str = ""  # hidden field: people leave it empty, simple bots fill it in

    def human(self) -> bool:
        return not self.website


class ContactIn(Form):
    kind: Literal["contact", "alumni", "support"] = "contact"
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Phone
    subject: str = Field(min_length=2, max_length=160)
    message: str = Field(min_length=5, max_length=5000)
    consent: Literal[True]


@router.post("/forms/contact", status_code=201)
def contact(body: ContactIn, request: Request, db: Session = Depends(get_db)):
    rate_limit(db, f"contact:{client_ip(request)}", 6, 3600)
    ref = "CI-" + "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
    if not body.human():
        return {"reference": ref}
    db.add(m.Submission(reference=ref, **body.model_dump(exclude={"consent", "website"}), history=[{"status": "new", "at": now().isoformat(), "by": "Website"}]))
    people = users_with(db, "submissions.manage")
    notify(db, people, f"New message: {body.subject}", f"From {body.full_name} ({ref})", "/dashboard/admin/messages")
    db.commit()
    to = get_group(db, "contact").email
    if to:
        send(db, to, "contact_alert", f"New website message {ref}", [f"{body.full_name} sent a message about: {body.subject}", "Open CIMS to read and answer it."],
             ("Open messages", get_settings().app_url + "/dashboard/admin/messages"))
    return {"reference": ref}


class AlumniForm(Form):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Phone
    years_active: str = Field(default="", max_length=40)
    voice_family: str = Field(default="", max_length=30)
    occupation: str = Field(default="", max_length=160)
    location: str = Field(default="", max_length=120)
    story: str = Field(default="", max_length=4000)
    offers_mentorship: bool = False
    consent_directory: bool = False
    consent: Literal[True]


@router.post("/forms/alumni", status_code=201)
def alumni(body: AlumniForm, request: Request, db: Session = Depends(get_db)):
    """An update is stored as a new pending record. It never changes an approved one until a leader checks it."""
    rate_limit(db, f"alumni:{client_ip(request)}", 5, 3600)
    if body.human():
        data = body.model_dump(exclude={"consent", "website"})
        data["email"] = data["email"].lower()
        db.add(m.AlumniProfile(**data))
        notify(db, users_with(db, "alumni.manage"), "New alumni registration", body.full_name, "/dashboard/admin/alumni")
        db.commit()
    return {"ok": True}


class RegisterForm(Form):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Phone


@router.post("/forms/events/{eid}/register", status_code=201)
def event_register(eid: UUID, body: RegisterForm, request: Request, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    rate_limit(db, f"event:{client_ip(request)}", 20, 3600)
    e = db.scalar(select(m.Event).where(m.Event.id == eid).with_for_update())  # the lock keeps the capacity exact
    if not e or e.status != "published" or not e.registration_open or e.starts_at < now() or (e.audience != "public" and not user):
        raise HTTPException(409, "Registration for this event is closed.")
    if not body.human():
        return {"ok": True}
    R, email = m.EventRegistration, body.email.lower()
    if db.scalar(select(R.id).where(R.event_id == eid, R.email == email)):
        return {"ok": True}
    if e.capacity and db.scalar(select(func.count()).select_from(R).where(R.event_id == eid)) >= e.capacity:
        raise HTTPException(409, "This event is full.")
    db.add(R(event_id=eid, user_id=user.id if user else None, full_name=body.full_name, email=email, phone=body.phone))
    db.commit()
    send(db, email, "event_registration", f"You are registered: {e.title}", [f"Hello {body.full_name},", f"Your place for {e.title} is recorded. Venue: {e.venue or 'to be announced'}."],
         ("See the event", f"{get_settings().app_url}/activities/events/{e.id}"))
    return {"ok": True}


class NewsletterIn(Form):
    email: EmailStr


@router.post("/forms/newsletter", status_code=201)
def newsletter(body: NewsletterIn, request: Request, db: Session = Depends(get_db)):
    rate_limit(db, f"newsletter:{client_ip(request)}", 10, 3600)
    if body.human():
        db.execute(insert(m.NewsletterSubscriber).values(email=body.email.lower(), unsubscribe_token=secrets.token_urlsafe(24)).on_conflict_do_nothing())
        db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- inbox
@router.get("/admin/submissions")
def inbox(status: str = "", q: str = "", page: int = 1, _: User = Depends(require("submissions.manage")), db: Session = Depends(get_db)):
    S = m.Submission
    s = select(S)
    if status:
        s = s.where(S.status == status)
    if q:
        s = s.where(or_(S.full_name.icontains(q, autoescape=True), S.subject.icontains(q, autoescape=True), S.reference.icontains(q, autoescape=True)))
    total = db.scalar(select(func.count()).select_from(s.subquery()))
    return {"total": total, "subscribers": db.scalar(select(func.count()).select_from(m.NewsletterSubscriber)),
            "items": [jsonable(x) for x in db.scalars(s.order_by(S.created_at.desc()).limit(50).offset((max(page, 1) - 1) * 50))]}


class StatusIn(BaseModel):
    status: Literal["new", "in_progress", "answered", "closed"]
    note: str = Field(default="", max_length=500)


@router.put("/admin/submissions/{sid}")
def update_submission(sid: UUID, body: StatusIn, request: Request, user: User = Depends(require("submissions.manage")), db: Session = Depends(get_db)):
    s = db.get(m.Submission, sid)
    if not s:
        raise HTTPException(404, "Message not found.")
    s.status = body.status
    s.history = [*s.history, {"status": body.status, "note": body.note, "at": now().isoformat(), "by": user.full_name}]
    audit(db, user, "message.updated", "submission", s.id, f"{s.reference}: {body.status}", request=request)
    db.commit()
    return jsonable(s)


@router.get("/admin/registrations/{eid}")
def registrations(eid: UUID, _: User = Depends(require("events.manage")), db: Session = Depends(get_db)):
    R = m.EventRegistration
    return [jsonable(r) for r in db.scalars(select(R).where(R.event_id == eid).order_by(R.created_at))]
