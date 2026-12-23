"""Messages from visitors. Nothing appears on the website before a leader has read it."""
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, client_ip, now, rate_limit, require
from ...models import User
from ...services.notify import notify, users_with
from ...services.site import get_group
from .forms import Form

router = APIRouter(tags=["Guestbook"])
G = m.GuestbookEntry


class GuestIn(Form):
    name: str = Field(min_length=2, max_length=120)
    place: str = Field(default="", max_length=120)
    event_id: UUID | None = None
    note: str = Field(min_length=3, max_length=1500)
    consent: Literal[True]


def rows(db: Session, status: str, limit: int, page: int = 1) -> list[dict]:
    ev = dict(db.execute(select(m.Event.id, m.Event.title)).all())
    return [{"id": g.id, "name": g.name, "place": g.place, "event": ev.get(g.event_id, ""), "note": g.message, "created_at": g.created_at}
            for g in db.scalars(select(G).where(G.status == status).order_by(G.created_at.desc()).limit(limit).offset((max(page, 1) - 1) * limit))]


@router.get("/site/guestbook")
def guestbook(page: int = 1, db: Session = Depends(get_db)):
    X = m.Event
    return {"open": get_group(db, "system").guestbook_open, "total": db.scalar(select(func.count()).select_from(G).where(G.status == "approved")), "items": rows(db, "approved", 30, page),
            "events": [{"id": i, "title_of_event": t} for i, t in db.execute(select(X.id, X.title).where(X.audience == "public", X.status.in_(["published", "archived"]), X.starts_at < now()).order_by(X.starts_at.desc()).limit(12))]}


@router.post("/forms/guestbook", status_code=201)
def write(body: GuestIn, request: Request, db: Session = Depends(get_db)):
    rate_limit(db, f"guest:{client_ip(request)}", 4, 3600)
    if not get_group(db, "system").guestbook_open:
        raise HTTPException(409, "The guestbook is closed at the moment.")
    if body.human():
        e = db.get(m.Event, body.event_id) if body.event_id else None
        db.add(G(name=body.name, place=body.place, message=body.note, event_id=e.id if e and e.audience == "public" and e.status in ("published", "archived") else None))
        notify(db, users_with(db, "submissions.manage"), "New guestbook message", f"From {body.name}", "/dashboard/admin/guestbook")
        db.commit()
    return {"ok": True}


@router.get("/admin/guestbook")
def queue(status: Literal["pending", "approved", "hidden"] = "pending", _: User = Depends(require("submissions.manage")), db: Session = Depends(get_db)):
    return rows(db, status, 200)


@router.post("/admin/guestbook/{gid}")
def decide(gid: UUID, body: dict, request: Request, user: User = Depends(require("submissions.manage")), db: Session = Depends(get_db)):
    g, status = db.get(G, gid), body.get("status")
    if not g:
        raise HTTPException(404, "This record no longer exists.")
    if status == "deleted":
        db.delete(g)
    elif status in ("approved", "hidden"):
        g.status = status
    else:
        raise HTTPException(422, "Please choose one of the answers.")
    audit(db, user, f"guestbook.{status}", "guestbook", gid, g.name, request=request)
    db.commit()
    return {"ok": True}
