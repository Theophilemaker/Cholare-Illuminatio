"""Work without internet. The phone keeps a small, encrypted copy and sends the waiting things later. The server decides, and it never overwrites a newer answer without asking."""
from datetime import timedelta
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import member, now, permissions_of, rate_limit
from ...models import User
from ...services.groups import leads
from ...services.site import local_now
from . import centres, community, music, people

router = APIRouter(prefix="/offline", tags=["Offline"])


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


@router.get("/bundle")
def bundle(user: User = Depends(member), db: Session = Depends(get_db)):
    """Only what this person may see now. Never money, care, passwords or lists of members, except the attendance sheets of a leader for these days."""
    today, E, R = local_now(db).date(), m.Event, m.MusicResource
    events = people.member_events("upcoming", user, db)[:40]
    ids = select(m.TaskAssignee.task_id).where(m.TaskAssignee.user_id == user.id)
    tasks = [{"title": t.title, "due_on": t.due_on, "description": t.description[:600]} for t in db.scalars(select(m.Task).where(m.Task.id.in_(ids), m.Task.status.in_(["pending", "in_progress"])).order_by(m.Task.due_on.nulls_last()).limit(30))]
    lib = list(db.scalars(select(R).where(R.is_published, or_(R.section_id.is_(None), R.section_id == user.section_id)).order_by(R.title).limit(300)))
    songs = dict(db.execute(select(m.Song.id, m.Song.title)).all())
    news = db.scalars(select(m.NewsPost).where(m.NewsPost.kind == "announcement", m.NewsPost.is_published, m.NewsPost.audience.in_(["public", "members"]), or_(m.NewsPost.expires_on.is_(None), m.NewsPost.expires_on >= today)).order_by(m.NewsPost.created_at.desc()).limit(10))
    sheets = []
    if "attendance.manage" in permissions_of(user) or any(leads(db, user).values()):
        for e in db.scalars(select(E).where(E.starts_at > now() - timedelta(days=1), E.starts_at < now() + timedelta(days=3), E.status.in_(["published", "private"])).order_by(E.starts_at).limit(4)):
            try:
                s = people.attendance_sheet(e.id, user, db)
                sheets.append({"id": e.id, "title": e.title, "starts_at": e.starts_at, "people": [{k: p[k] for k in ("id", "full_name", "section", "status")} for p in s["people"]]})
            except HTTPException:
                continue
    plans = db.scalars(select(m.Plan).where(m.Plan.is_shared, m.Plan.ends_on >= today).order_by(m.Plan.starts_on).limit(3))
    return {"at": now(), "name": user.full_name, "voice": user.section.name if user.section else "", "family": user.family.name if user.family else "", "number": user.membership_number or "",
            "events": [{k: e[k] for k in ("id", "title", "kind", "starts_at", "ends_at", "venue", "summary", "reply_until")} | {"reply": e["my_reply"]} for e in events], "tasks": tasks,
            "news": [{"title": n.title, "text": (n.body or n.summary)[:3000], "on": n.published_on} for n in news], "plans": [{"title": p.title, "starts_on": p.starts_on, "ends_on": p.ends_on, "body": p.body} for p in plans],
            "texts": [{"id": x.id, "title": x.title, "song": songs.get(x.song_id, ""), "kind": x.kind, "body": x.body[:20000]} for x in lib if x.body][:120],
            "files": [{"id": x.id, "title": x.title, "song": songs.get(x.song_id, ""), "kind": x.kind, "size": x.file_size, "mime": x.file_mime} for x in lib if x.file_key], "sheets": sheets}


class Item(In):
    id: UUID
    kind: Literal["reply", "practice", "attendance", "absence", "draft"]
    title: str = Field(default="", max_length=200)
    made_at: AwareDatetime
    data: dict[str, Any]
    base: Any = None      # what the phone knew before
    force: bool = False   # the person saw the difference and chose the own answer


class SyncIn(In):
    items: list[Item] = Field(max_length=50)


def one(db: Session, x: Item, user: User, request: Request) -> dict:
    d = x.data
    match x.kind:
        case "reply":
            eid = UUID(str(d["event_id"]))
            cur = db.get(m.EventReply, (eid, user.id))
            have = cur.answer if cur else None
            if not x.force and have not in (x.base, d["answer"]):
                return {"status": "conflict", "message": "You gave another answer in the meantime.", "server": have, "mine": d["answer"]}
            people.reply(eid, people.ReplyIn(answer=d["answer"], note=d.get("note", "")), user, db)
        case "practice":
            music.add_session(music.SessionIn(**d), user, db)
        case "absence":
            community.ask_absence(community.AbsenceIn(**d), user, db)
        case "draft":
            centres.create(str(d.pop("centre", "")), centres.RecordIn(**{**d, "send": False}), request, user, db)
        case "attendance":
            eid, marks, base = UUID(str(d["event_id"])), {str(k): v for k, v in d["marks"].items()}, x.base or {}
            sheet = {str(p["id"]): p for p in people.attendance_sheet(eid, user, db)["people"]}
            bad = [{"id": k, "name": sheet[k]["full_name"], "server": sheet[k]["status"], "mine": v} for k, v in marks.items() if k in sheet and sheet[k]["status"] not in (base.get(k), v)]
            if bad and not x.force:
                return {"status": "conflict", "message": "Somebody else recorded these people in the meantime.", "people": bad}
            people.save_attendance(eid, people.MarksIn(marks=[{"user_id": k, "status": v} for k, v in marks.items()]), request, user, db)
    return {"status": "done", "message": ""}


@router.post("/sync")
def sync(body: SyncIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    rate_limit(db, f"sync:{user.id}", 60, 3600)
    out, uid = [], user.id
    for x in body.items:
        old = db.get(m.OfflineItem, x.id)
        if old and (old.user_id != uid or old.status == "done"):
            out.append({"id": x.id, "status": "done" if old.user_id == uid else "failed", "message": ""})
            continue
        try:
            r = one(db, x, user, request)
        except HTTPException as e:
            db.rollback()
            r = {"status": "failed", "message": str(e.detail["message"] if isinstance(e.detail, dict) else e.detail)[:300]}
        except (ValidationError, KeyError, ValueError, TypeError, AttributeError):
            db.rollback()
            r = {"status": "failed", "message": "This entry is not complete."}
        db.merge(m.OfflineItem(id=x.id, user_id=uid, kind=x.kind, title=x.title, status=r["status"], message=r["message"], made_at=x.made_at))
        db.commit()
        out.append({"id": x.id, **r})
    return {"items": out, "at": now()}


@router.get("/log")
def log(user: User = Depends(member), db: Session = Depends(get_db)):
    O = m.OfflineItem  # noqa: E741
    return [{"id": x.id, "kind": x.kind, "title": x.title, "status": x.status, "message": x.message, "made_at": x.made_at, "at": x.created_at} for x in db.scalars(select(O).where(O.user_id == user.id).order_by(O.created_at.desc()).limit(30))]
