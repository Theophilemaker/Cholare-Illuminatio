"""Certificates with a number and a public check. An issued certificate never changes: a wrong one is withdrawn."""
import secrets
from datetime import date
from typing import Literal
from uuid import UUID

import segno
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, client_ip, current_user, jsonable, now, permissions_of, rate_limit, require
from ...models import User
from ...services.notify import active_members, notify
from ...services.site import get_group, local_now

router = APIRouter(tags=["Certificates"])
C = m.Certificate
CAN = require("certificates.issue")
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class Signer(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=120)
    office: str = Field(default="", max_length=80)


class IssueIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    user_ids: list[UUID] = Field(default=[], max_length=200)
    guests: list[str] = Field(default=[], max_length=100)  # people without an account, for example guests of a workshop
    kind: Literal["membership", "participation", "training", "service", "leadership", "achievement"]
    language: Literal["en", "fr", "rw", "sw"] = "en"
    title: str = Field(min_length=3, max_length=120)
    body: str = Field(min_length=3, max_length=1200)
    event_id: UUID | None = None
    signers: list[Signer] = Field(min_length=1, max_length=2)
    issued_on: date
    award_id: UUID | None = None


def row(c: C) -> dict:
    return {**jsonable(c, hide=("body", "issued_by", "updated_at", "user_id")), "valid": c.revoked_at is None}


@router.get("/certificates")
def certificates(q: str = "", user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = {"mine": [row(c) for c in db.scalars(select(C).where(C.user_id == user.id, C.revoked_at.is_(None)).order_by(C.issued_on.desc()))]}
    if "certificates.issue" in permissions_of(user):
        s = select(C)
        if q:
            s = s.where(or_(C.holder_name.icontains(q, autoescape=True), C.number.icontains(q, autoescape=True), C.title.icontains(q, autoescape=True)))
        d["issued"] = [row(c) for c in db.scalars(s.order_by(C.created_at.desc()).limit(200))]
    return d


@router.get("/certificates/options")
def options(_: User = Depends(CAN), db: Session = Depends(get_db)):
    T, E, R, L = m.CertificateTemplate, m.Event, m.AttendanceRecord, m.Leader
    came: dict = {}
    for eid, uid in db.execute(select(R.event_id, R.user_id).where(R.status.in_(["present", "late"]))):
        came.setdefault(eid, []).append(uid)
    today = local_now(db).date()
    return {"people": [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else ""} for u in sorted(active_members(db), key=lambda u: u.full_name)],
            "templates": [jsonable(t, hide=("created_at", "updated_at")) for t in db.scalars(select(T).where(T.is_active).order_by(T.name))],
            "events": [{"id": e.id, "title": e.title, "date": e.starts_at.astimezone(local_now(db).tzinfo).date(), "people": came.get(e.id, [])} for e in db.scalars(select(E).where(E.starts_at < now(), E.status != "draft").order_by(E.starts_at.desc()).limit(60))],
            "signers": [{"name": x.name, "office": x.role_title} for x in db.scalars(select(L).where(or_(L.end_date.is_(None), L.end_date >= today)).order_by(L.position))], "today": today}


@router.post("/certificates", status_code=201)
def issue(body: IssueIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    guests = [g for g in dict.fromkeys(x.strip()[:120] for x in body.guests) if len(g) >= 2]
    people = list(db.scalars(select(User).where(User.id.in_(body.user_ids), User.membership_status == "approved")))
    if len(people) != len(set(body.user_ids)):
        raise HTTPException(422, {"field": "user_ids", "message": "Choose active members from the list."})
    if not people and not guests:
        raise HTTPException(422, {"field": "user_ids", "message": "Choose at least one person."})
    if user.id in {u.id for u in people}:
        raise HTTPException(403, "Another leader must issue your certificate.")
    if body.issued_on > local_now(db).date():
        raise HTTPException(422, {"field": "issued_on", "message": "The date cannot be in the future."})
    if body.event_id and not db.get(m.Event, body.event_id):
        raise HTTPException(422, {"field": "event_id", "message": "Choose an activity from the list."})
    award = None
    if body.award_id:
        award = db.scalar(select(m.Award).where(m.Award.id == body.award_id).with_for_update())
        if not award or [award.user_id] != body.user_ids or guests:
            raise HTTPException(422, {"field": "user_ids", "message": "This recognition belongs to another person."})
        old = db.get(C, award.certificate_id) if award.certificate_id else None
        if old and not old.revoked_at:
            raise HTTPException(409, "This recognition already has a certificate.")
    # The lock stops two leaders from taking the same number at the same moment.
    db.execute(text("select pg_advisory_xact_lock(4211)"))
    year = body.issued_on.year
    last = db.scalar(select(func.max(C.number)).where(C.number.like(f"CERT-{year}-%")))
    n, made = int(last.rsplit("-", 1)[1]) if last else 0, []
    for u, name in [(u, u.full_name) for u in sorted(people, key=lambda u: u.full_name)] + [(None, g) for g in guests]:
        n += 1
        c = C(number=f"CERT-{year}-{n:05d}", code="".join(secrets.choice(LETTERS) for _ in range(12)), user_id=u.id if u else None, holder_name=name, issued_by=user.id,
              signers=[s.model_dump() for s in body.signers], **body.model_dump(include={"kind", "language", "title", "body", "event_id", "issued_on"}))
        db.add(c)
        made.append(c)
        if u:
            notify(db, [u], f"New certificate: {body.title}", "", "/dashboard/certificates")
    db.flush()
    if award:
        award.certificate_id = made[0].id
    audit(db, user, "certificate.issued", "certificate", made[0].id, f"{body.title}: {len(made)}, {made[0].number}", request=request)
    db.commit()
    return {"ids": [c.id for c in made]}


@router.get("/certificates/{cid}")
def certificate(cid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = db.get(C, cid)
    if not c or not (c.user_id == user.id and c.revoked_at is None or "certificates.issue" in permissions_of(user)):
        raise HTTPException(404, "This certificate is not available.")
    link = f"{get_settings().app_url}/certificate/{c.code}"
    return {**row(c), "body": c.body, "link": link, "qr": segno.make(link, error="m").svg_data_uri(scale=4, dark="#071C46", light="#fff", border=2), "choir": get_group(db, "identity").name}


class Revoke(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


@router.post("/certificates/{cid}/withdraw")
def withdraw(cid: UUID, body: Revoke, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    c = db.get(C, cid)
    if not c or c.revoked_at:
        raise HTTPException(404, "This certificate is not available.")
    if c.user_id == user.id:
        raise HTTPException(403, "Another leader must do this for you.")
    c.revoked_at, c.revoke_reason = now(), body.reason.strip()
    audit(db, user, "certificate.withdrawn", "certificate", cid, f"{c.number} {c.holder_name}: {c.revoke_reason}", request=request)
    db.commit()
    return row(c)


@router.get("/site/certificate/{code}")
def check(code: str, request: Request, db: Session = Depends(get_db)):
    """Anyone with the paper can check it. The answer shows only what is printed on the certificate."""
    rate_limit(db, f"cert:{client_ip(request)}", 60, 3600)
    c = db.scalar(select(C).where(C.code == code.strip().upper()))
    if not c:
        return {"found": False}
    return {"found": True, "valid": c.revoked_at is None, "number": c.number, "holder": c.holder_name, "certificate_title": c.title, "issued_on": c.issued_on, "withdrawn_on": c.revoked_at.date() if c.revoked_at else None}
