"""Files of activities, meetings and tasks; changes of official details; the member card and the check-in."""
import re
import secrets
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

import segno
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, current_user, is_member, member, now, permissions_of, rate_limit, require
from ...models import User
from ...services import files
from ...services.groups import leads
from ...services.notify import full_ids, notify, reaches
from ...services.site import get_group
from .community import card_seal
from .documents import WRONG_FILE
from .people import attendance_scope, attendance_sheet
from .travel import find as find_journey
from .travel import runs
from .work import can_run, get_meeting, get_task, manages

router = APIRouter(tags=["Daily life"])
A, Q = m.Attachment, m.ChangeRequest
Kind = Literal["event", "meeting", "task", "travel"]


# ---------------------------------------------------------------- files
def rights(db: Session, kind: Kind, tid: UUID, user: User) -> tuple[bool, bool]:
    """(may add, may delete everything). It raises when the person may not even open the thing itself."""
    if kind == "meeting":
        x = get_meeting(db, tid, user)
        boss = can_run(db, user, x)
        return boss, boss
    if kind == "travel":  # the travellers read, the organisers add
        boss = runs(find_journey(db, tid, user), user)
        return boss, boss
    if kind == "task":  # the person who does the task adds the proof
        t = get_task(db, tid, user)
        boss = manages(db, user, "tasks.manage", t.committee_id)
        return boss or any(a.user_id == user.id for a in t.assignees), boss
    e, can = db.get(m.Event, tid), permissions_of(user)
    boss = bool(e) and ("events.manage" in can and e.status != "private" or e.category != "" and ("social.manage" in can or user.id in (e.coordinator_id, e.proposed_by) or e.family_id in {f.id for f in leads(db, user)["family"]} and e.status != "private"))
    if not e or not boss and not (is_member(user) and e.status in ("published", "cancelled", "archived") and reaches(e, user)):
        raise HTTPException(404, "Activity not found.")
    return boss, boss


@router.get("/files/{kind}/{tid}")
def list_files(kind: Kind, tid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    add, boss = rights(db, kind, tid, user)
    names = dict(db.execute(select(User.id, User.full_name)).all())
    return {"can_add": add, "items": [{"id": a.id, "name": a.file_name, "size": a.file_size, "by": names.get(a.created_by, ""), "at": a.created_at, "can_delete": boss or a.created_by == user.id}
                                      for a in db.scalars(select(A).where(A.kind == kind, A.target_id == tid).order_by(A.created_at))]}


@router.post("/files/{kind}/{tid}", status_code=201)
def add_file(kind: Kind, tid: UUID, request: Request, file: UploadFile = File(), user: User = Depends(member), db: Session = Depends(get_db)):
    if not rights(db, kind, tid, user)[0]:
        raise HTTPException(403, "Your role does not allow this action.")
    rate_limit(db, f"files:{user.id}", 30, 3600)
    if db.scalar(select(func.count()).select_from(A).where(A.kind == kind, A.target_id == tid)) >= 15:
        raise HTTPException(409, "There can be up to 15 files here. Delete one first.")
    db.add(A(kind=kind, target_id=tid, created_by=user.id, **files.store(file, "attachments", files.sniff_document, WRONG_FILE)))
    audit(db, user, "file.added", kind, tid, "", request=request)
    db.commit()
    return list_files(kind, tid, user, db)


@router.get("/attachments/{aid}")
def open_file(aid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    a = db.get(A, aid)
    if not a:
        raise HTTPException(404, "There is no file here.")
    rights(db, a.kind, a.target_id, user)
    return files.send_file(a, request)


@router.delete("/attachments/{aid}")
def delete_file(aid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    a = db.get(A, aid)
    if not a:
        raise HTTPException(404, "There is no file here.")
    if not rights(db, a.kind, a.target_id, user)[1] and a.created_by != user.id:
        raise HTTPException(403, "Your role does not allow this action.")
    kind, tid, where = a.kind, a.target_id, (a.file_backend, a.file_key)
    db.delete(a)
    audit(db, user, "file.deleted", kind, tid, "", request=request)
    db.commit()
    files.discard(*where)
    return list_files(kind, tid, user, db)


def drop_files(db: Session, kind: str, tid: UUID) -> None:
    """When the activity itself is deleted."""
    for a in db.scalars(select(A).where(A.kind == kind, A.target_id == tid)).all():
        files.discard(a.file_backend, a.file_key)
        db.delete(a)


# ---------------------------------------------------------------- official details
CAN = require("members.manage")


@router.get("/admin/changes")
def changes(user: User = Depends(CAN), db: Session = Depends(get_db)):
    names = dict(db.execute(select(User.id, User.full_name)).all())
    return [{"id": q.id, "name": names.get(q.user_id, ""), "field": q.field, "old": q.old, "new": q.new, "at": q.created_at} for q in db.scalars(select(Q).where(Q.status == "waiting", Q.user_id != user.id).order_by(Q.created_at))]


class DecideIn(BaseModel):
    accept: bool
    note: str = Field(default="", max_length=300)


@router.post("/admin/changes/{qid}")
def decide(qid: UUID, body: DecideIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    q = db.scalar(select(Q).where(Q.id == qid, Q.status == "waiting").with_for_update())
    if not q or q.user_id == user.id:
        raise HTTPException(404, "Somebody has already decided about this.")
    u = db.get(User, q.user_id)
    q.status, q.note, q.decided_by = "accepted" if body.accept else "declined", body.note.strip(), user.id
    if body.accept:
        u.full_name = q.new
    notify(db, [u], f"{'Accepted' if body.accept else 'Not accepted'}: Full name", q.note, "/dashboard/profile")
    audit(db, user, "member.change_accepted" if body.accept else "member.change_declined", "user", u.id, f"{q.old} > {q.new}", request=request)
    db.commit()
    return changes(user, db)


# ---------------------------------------------------------------- the member card
def new_code() -> str:
    return secrets.token_urlsafe(18)


@router.get("/card")
def card(user: User = Depends(member), db: Session = Depends(get_db)):
    if not user.card_code:
        user.card_code = new_code()
        db.add(m.CardEvent(user_id=user.id, kind="issued", by_id=user.id))
        db.commit()
    i = get_group(db, "identity")
    link = f"{get_settings().app_url}/card/{user.membership_number or user.id.hex}/{card_seal(user)}"
    H = m.CardEvent
    history = [{"kind": h.kind, "at": h.created_at, "by_me": h.by_id == user.id} for h in db.scalars(select(H).where(H.user_id == user.id).order_by(H.id.desc()).limit(20))]
    return {"history": history, "check_link": link, "check_qr": segno.make(link, error="m").svg_data_uri(scale=5, dark="#071C46", light="#fff", border=2) if link else "", "status": "active" if user.account_status == "active" else user.account_status, "name": user.full_name, "number": user.membership_number, "photo_id": user.photo_id, "section": user.section.name if user.section else "", "family": user.family.name if user.family else "", "joined_on": user.joined_on, "choir": i.name,
            "qr": segno.make("CIMS:" + user.card_code, error="m").svg_data_uri(scale=6, dark="#071C46", light="#fff", border=2)}


@router.post("/card/renew")
def renew(user: User = Depends(member), db: Session = Depends(get_db)):
    """After a lost phone or a shared picture: the old code stops working at once."""
    rate_limit(db, f"card:{user.id}", 5, 86400)
    user.card_code = new_code()
    db.add(m.CardEvent(user_id=user.id, kind="renewed", by_id=user.id))
    db.commit()
    return card(user, db)


@router.post("/admin/members/{uid}/card")
def block_card(uid: UUID, request: Request, user: User = Depends(require("members.manage")), db: Session = Depends(get_db)):
    """A lost or stolen card: the old code stops at once, and the member finds a new one."""
    u = db.get(User, uid)
    if not u or not is_member(u) or u.id in set(db.scalars(full_ids())):
        raise HTTPException(404, "Account not found.")
    u.card_code = new_code()
    db.add(m.CardEvent(user_id=u.id, kind="renewed", by_id=user.id))
    notify(db, [u], "Your member card has a new code", "", "/dashboard/card")
    audit(db, user, "member.card", "user", u.id, u.full_name, request=request)
    db.commit()
    return {"ok": True}


def by_card(db: Session, code: str) -> User | None:
    code = code.strip()
    where = User.card_code == code[5:] if code.startswith("CIMS:") else User.membership_number == re.sub(r"\s", "", code).upper()
    return db.scalar(select(User).where(where, User.id.not_in(full_ids())))


class CheckIn(BaseModel):
    code: str = Field(min_length=3, max_length=80)
    at: datetime | None = None  # scanned without internet and sent later


@router.post("/meetings/{mid}/scan")
def scan_at_meeting(mid: UUID, body: CheckIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """The organiser scans the card of somebody who is invited."""
    x = get_meeting(db, mid, user, True)
    seen = body.at if body.at and body.at.tzinfo and now() - timedelta(hours=48) <= body.at <= now() + timedelta(minutes=5) else now()
    if x.status == "cancelled" or x.minutes_status == "approved" or not x.starts_at - timedelta(hours=3) <= seen <= x.starts_at + timedelta(hours=8):
        raise HTTPException(409, "Check-in is open from three hours before a meeting until eight hours after its start.")
    u = by_card(db, body.code)
    p = next((p for p in x.people if u and p.user_id == u.id), None)
    if not p:
        raise HTTPException(404, "This person is not on the list of this meeting.")
    again, p.presence = p.presence == "present", "present"
    if not again:
        audit(db, user, "meeting.checked_in", "meeting", mid, f"{x.title}: {u.full_name}", request=request)
    db.commit()
    return {"name": u.full_name, "photo_id": u.photo_id, "section": u.section.name if u.section else "", "status": "present", "again": again, "came": sum(q.presence == "present" for q in x.people)}


@router.post("/checkin/{eid}")
def check_in(eid: UUID, body: CheckIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """A leader scans the card, or types the member number. Fifteen minutes after the start it counts as late."""
    attendance_scope(db, user)
    e = db.get(m.Event, eid)
    seen = now()
    if body.at and body.at.tzinfo and now() - timedelta(hours=48) <= body.at <= now() + timedelta(minutes=5):
        seen = body.at
    if not e or e.status != "published" or not e.starts_at - timedelta(hours=3) <= seen <= (e.ends_at or e.starts_at + timedelta(hours=6)) + timedelta(hours=2):
        raise HTTPException(409, "Check-in is open from three hours before an activity until two hours after it.")
    u = by_card(db, body.code)
    if not u or u.id not in {p["id"] for p in attendance_sheet(eid, user, db)["people"]}:
        raise HTTPException(404, "This card does not belong to a member on this sheet.")
    R = m.AttendanceRecord
    a = db.scalar(select(R).where(R.event_id == eid, R.user_id == u.id).with_for_update())
    again = bool(a and a.status in ("present", "late"))
    status = a.status if again else "late" if seen > e.starts_at + timedelta(minutes=15) else "present"
    if not again:
        old = a.status if a else None
        if a:
            a.status, a.recorded_by = status, user.id
        else:
            db.add(R(event_id=eid, user_id=u.id, status=status, recorded_by=user.id))
        audit(db, user, "attendance.checked_in", "attendance", eid, f"{e.title}: {u.full_name}{' (sent later)' if body.at else ''}", before={str(u.id): old}, after={str(u.id): status}, request=request)
        db.commit()
    came = db.scalar(select(func.count()).select_from(R).where(R.event_id == eid, R.status.in_(["present", "late"])))
    return {"name": u.full_name, "photo_id": u.photo_id, "section": u.section.name if u.section else "", "status": status, "again": again, "came": came}
