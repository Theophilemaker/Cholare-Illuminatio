"""Leadership handover: the leaving leader writes, the new leader reads, a senior leader completes and moves the open work."""
from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, current_user, is_member, jsonable, now, permissions_of, require
from ...models import User
from ...services.notify import active_members, notify
from .documents import may_read

router = APIRouter(prefix="/handovers", tags=["Leadership handover"])
H = m.Handover
CAN = require("handover.manage")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class HandoverIn(Strict):
    office: str = Field(min_length=2, max_length=120)
    outgoing_id: UUID
    incoming_id: UUID | None = None
    due_on: date | None = None


class Item(Strict):
    label: str = Field(min_length=1, max_length=300)
    done: bool = False


class ReportIn(Strict):
    summary: str = Field(default="", max_length=8000)
    projects: str = Field(default="", max_length=8000)
    contacts: str = Field(default="", max_length=8000)
    advice: str = Field(default="", max_length=8000)
    items: list[Item] = Field(default=[], max_length=60)
    document_ids: list[UUID] = Field(default=[], max_length=60)
    ready: bool = False


def boss(user: User) -> bool:
    return "handover.manage" in permissions_of(user)


def open_work(db: Session, uid) -> dict:
    """What CIMS knows about the open responsibilities of a person."""
    T, S, D, K, I = m.Task, m.TaskAssignee, m.Decision, m.Committee, m.InventoryItem
    return {"tasks": list(db.scalars(select(T).join(S, S.task_id == T.id).where(S.user_id == uid, T.status.in_(["pending", "in_progress", "under_review"])).order_by(T.due_on.nulls_last()))),
            "decisions": list(db.scalars(select(D).where(D.responsible_id == uid, D.status.in_(["open", "in_progress"])).order_by(D.decided_on))),
            "committees": list(db.scalars(select(K).where(K.chair_id == uid, K.is_active))),
            "inventory": list(db.scalars(select(I).where(I.keeper_id == uid, I.is_active)))}


def out(db: Session, h: H, user: User, full: bool = False) -> dict:
    n = dict(db.execute(select(User.id, User.full_name)).all())
    d = {**jsonable(h, hide=("summary", "projects", "contacts", "advice", "items", "document_ids", "created_by")), "outgoing": n.get(h.outgoing_id, ""), "incoming": n.get(h.incoming_id, ""),
         "can_write": h.status != "completed" and user.id == h.outgoing_id, "can_manage": boss(user)}
    old = db.get(User, h.outgoing_id) if h.outgoing_id else None
    # The way of a handover. CIMS sees each step by itself.
    closed = old is None or not any(r.role.is_leadership for r in old.roles)
    d["steps"] = [{"label": a, "done": bool(b)} for a, b in (("The handover is started", True), ("The new leader is chosen", h.incoming_id), ("The report is written", h.status != "writing"), ("The papers are added", h.document_ids), ("The things are passed on", h.items and all(i.get("done") for i in h.items)),
                                                            ("The new leader has received everything", h.received_at), ("The old access is closed", closed), ("The handover is completed and locked", h.status == "completed"))]
    d["can_receive"] = user.id == h.incoming_id and h.status == "ready" and not h.received_at
    if full:
        d |= {k: getattr(h, k) for k in ("summary", "projects", "contacts", "advice", "items", "document_ids")}
        docs = {x.id: x for x in db.scalars(select(m.Document).where(m.Document.id.in_([UUID(i) for i in h.document_ids])))}
        d["documents"] = [{"id": i, "title": docs[UUID(i)].title} for i in h.document_ids if UUID(i) in docs and may_read(docs[UUID(i)], user)]
        if h.status != "completed" and h.outgoing_id:
            w = open_work(db, h.outgoing_id)
            d["open_work"] = {"tasks": [{"title": t.title, "due_on": t.due_on} for t in w["tasks"]], "decisions": [{"title": f"{x.number} {x.title}"} for x in w["decisions"]],
                              "committees": [{"title": x.name} for x in w["committees"]], "inventory": [{"title": x.name} for x in w["inventory"]]}
        if d["can_write"]:
            d["my_documents"] = [{"id": x.id, "title": x.title} for x in db.scalars(select(m.Document).where(~m.Document.is_archived).order_by(m.Document.title)) if may_read(x, user)]
    return d


def find(db: Session, hid: UUID, user: User, lock: bool = False) -> H:
    h = db.scalar(select(H).where(H.id == hid).with_for_update()) if lock else db.get(H, hid)
    # The new leader reads the report when it is ready, not while it is being written.
    if not h or not (boss(user) or user.id == h.outgoing_id or user.id == h.incoming_id and h.status != "writing"):
        raise HTTPException(404, "This handover is not available.")
    return h


@router.get("")
def handovers(user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = select(H).order_by(H.created_at.desc())
    if not boss(user):
        s = s.where(or_(H.outgoing_id == user.id, (H.incoming_id == user.id) & (H.status != "writing")))
    rows = list(db.scalars(s.limit(200)))
    extra: dict = {}
    if boss(user):
        L, today = m.Leader, now().date()
        open_ = [h for h in rows if h.status != "completed"]
        extra = {"numbers": {"writing": sum(h.status == "writing" for h in rows), "ready": sum(h.status == "ready" for h in rows), "completed": sum(h.status == "completed" for h in rows), "work": sum(len(v) for h in open_ if h.outgoing_id for v in open_work(db, h.outgoing_id).values())},
                 "ending": [{"name": x.name, "office": x.role_title, "until": x.end_date} for x in db.scalars(select(L).where(L.end_date >= today, L.end_date <= today + timedelta(days=120)).order_by(L.end_date))]}
    return {**extra, "can_manage": boss(user), "items": [out(db, h, user) for h in rows],
            "people": [{"id": u.id, "name": u.full_name} for u in sorted(active_members(db), key=lambda u: u.full_name)] if boss(user) else []}


@router.get("/{hid}")
def one(hid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return out(db, find(db, hid, user), user, True)


def check(db: Session, body: HandoverIn) -> None:
    if body.outgoing_id == body.incoming_id:
        raise HTTPException(422, {"field": "incoming_id", "message": "Choose two different people."})
    for k in ("outgoing_id", "incoming_id"):
        uid = getattr(body, k)
        u = db.get(User, uid) if uid else None
        if uid and (not u or not is_member(u) or u.account_status != "active"):
            raise HTTPException(422, {"field": k, "message": "Choose an active member."})


@router.post("", status_code=201)
def start(body: HandoverIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    check(db, body)
    h = H(**body.model_dump(), created_by=user.id)
    db.add(h)
    db.flush()
    notify(db, [db.get(User, body.outgoing_id)], f"Please write your handover: {h.office}", f"Due {h.due_on:%d %B %Y}" if h.due_on else "", "/dashboard/handover")
    audit(db, user, "handover.created", "handover", h.id, h.office, request=request)
    db.commit()
    return out(db, h, user)


@router.put("/{hid}")
def edit(hid: UUID, body: HandoverIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    h = find(db, hid, user, True)
    if h.status == "completed":
        raise HTTPException(409, "This handover is completed and locked.")
    if h.status == "ready" and body.outgoing_id != h.outgoing_id:
        raise HTTPException(409, "The report is already written, so the leaving leader cannot change.")
    check(db, body)
    new = body.incoming_id if h.status == "ready" and body.incoming_id != h.incoming_id else None
    for k, v in body.model_dump().items():
        setattr(h, k, v)
    if new:
        notify(db, [db.get(User, new)], f"A handover is ready for you: {h.office}", "", "/dashboard/handover")
    audit(db, user, "handover.updated", "handover", hid, h.office, request=request)
    db.commit()
    return out(db, h, user, True)


@router.put("/{hid}/report")
def write(hid: UUID, body: ReportIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    h = find(db, hid, user, True)
    if user.id != h.outgoing_id or h.status == "completed":
        raise HTTPException(403, "Only the leaving leader can write this report, before it is completed.")
    if body.ready and len(body.summary) < 20:
        raise HTTPException(422, {"field": "summary", "message": "Write a few sentences about the work first."})
    docs = [d for d in db.scalars(select(m.Document).where(m.Document.id.in_(body.document_ids))) if may_read(d, user)]
    for k in ("summary", "projects", "contacts", "advice"):
        setattr(h, k, getattr(body, k))
    h.items, h.document_ids = [i.model_dump() for i in body.items], [str(d.id) for d in docs]
    if body.ready and h.status == "writing":
        h.status, h.submitted_at = "ready", now()
        notify(db, [db.get(User, i) for i in {h.incoming_id, h.created_by} - {None, user.id}], f"A handover is ready for you: {h.office}", "", "/dashboard/handover")
        audit(db, user, "handover.submitted", "handover", hid, h.office, request=request)
    db.commit()
    return out(db, h, user, True)


@router.post("/{hid}/receive")
def receive(hid: UUID, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The new leader confirms: I have read the report and I have the papers and things."""
    h = find(db, hid, user, True)
    if user.id != h.incoming_id or h.status != "ready" or h.received_at:
        raise HTTPException(409, "This step is not possible now.")
    h.received_at = now()
    notify(db, [u for u in (db.get(User, i) for i in {h.outgoing_id, h.created_by} - {None, user.id}) if u], f"The new leader has received everything: {h.office}"[:160], "", "/dashboard/handover")
    audit(db, user, "handover.received", "handover", hid, h.office, request=request)
    db.commit()
    return out(db, h, user, True)


@router.get("/{hid}/pdf")
def paper(hid: UUID, lang: str = "en", user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The transition report with two lines to sign. After completion it never changes."""
    from reportlab.lib.units import mm

    from ...services import pdf
    h = find(db, hid, user)
    lang = lang if lang in ("en", "fr", "rw", "sw") else "en"
    say, d, small = (lambda s: pdf.say(lang, s)), out(db, h, user, True), pdf.style(10)
    story = [pdf.grid([[pdf.text(say(a), pdf.style(9, True)), pdf.text(b or "–", small)] for a, b in (("Leaving leader", d["outgoing"]), ("New leader", d["incoming"]), ("Completed on", pdf.day(lang, h.completed_at.date()) if h.completed_at else say("Not completed yet")))], [45 * mm, 135 * mm], header=False)]
    for k, t in (("summary", "What I did"), ("projects", "Open projects and next steps"), ("contacts", "Important contacts"), ("advice", "Advice for the next leader")):
        if getattr(h, k):
            story += [pdf.head(say(t)), *(pdf.text(x, small) for x in getattr(h, k).split("\n") if x.strip())]
    for t, rows in (("Things to hand over", [f"{'√' if i['done'] else '–'} {i['label']}" for i in h.items]), ("Documents to read", [x["title"] for x in d["documents"]]), ("Steps", [f"{'√' if x['done'] else '–'} {say(x['label'])}" for x in d["steps"]])):
        if rows:
            story += [pdf.head(say(t)), *(pdf.text(x, small) for x in rows)]
    story += [pdf.text(" ", pdf.style(20)), pdf.grid([[pdf.text(f"{say('Signature')}: {d['outgoing']}", small), pdf.text(f"{say('Signature')}: {d['incoming']}", small)]], [90 * mm, 90 * mm], header=False, pad=16)]
    audit(db, user, "handover.printed", "handover", hid, h.office)
    db.commit()
    return pdf.paper(db, "cims-handover", h.office, say("Leadership handover"), story, lang, foot=say("Private information. Keep this paper in a safe place."))


class Finish(Strict):
    move_work: bool = True


@router.post("/{hid}/complete")
def complete(hid: UUID, body: Finish, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    h = find(db, hid, user, True)
    if h.status != "ready":
        raise HTTPException(409, "The leaving leader must finish the report first.")
    if not h.incoming_id:
        raise HTTPException(422, {"field": "incoming_id", "message": "Choose the new leader first."})
    if user.id == h.outgoing_id:
        raise HTTPException(403, "Another leader must complete your handover.")
    new = db.get(User, h.incoming_id)
    if not new or not is_member(new) or new.account_status != "active":
        raise HTTPException(422, {"field": "incoming_id", "message": "Choose an active member."})
    moved = 0
    if body.move_work and h.outgoing_id:
        w = open_work(db, h.outgoing_id)
        for t in w["tasks"]:
            t.assignees = [a for a in t.assignees if a.user_id != h.outgoing_id]
            if new.id not in {a.user_id for a in t.assignees}:
                t.assignees.append(m.TaskAssignee(user_id=new.id))
        for x in w["decisions"]:
            x.responsible_id = new.id
        for x in w["committees"]:
            x.chair_id = new.id
            if new.id not in {p.user_id for p in x.members}:
                x.members.append(m.CommitteeMember(user_id=new.id))
        for x in w["inventory"]:
            x.keeper_id = new.id
        moved = sum(len(v) for v in w.values())
    h.status, h.completed_at = "completed", now()
    notify(db, [u for u in (new, db.get(User, h.outgoing_id) if h.outgoing_id else None) if u], f"Handover completed: {h.office}", "", "/dashboard/handover")
    audit(db, user, "handover.completed", "handover", hid, f"{h.office}: {moved} open items moved", request=request)
    db.commit()
    return {**out(db, h, user, True), "moved": moved}


@router.delete("/{hid}")
def delete(hid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    h = find(db, hid, user, True)
    if h.status == "completed":
        raise HTTPException(409, "This handover is completed and locked.")
    audit(db, user, "handover.deleted", "handover", hid, h.office, request=request)
    db.delete(h)
    db.commit()
    return {"ok": True}
