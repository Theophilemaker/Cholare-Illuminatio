"""The Automation Centre: see, switch, run again, and decide about drafts."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, now, permissions_of, rate_limit, require
from ...models import User
from ...services.automation import REGISTRY, Auto, config, run_one
from ...services.notify import notify, users_with

router = APIRouter(prefix="/admin/automation", tags=["Automation Centre"])
CAN, R = require("automation.manage"), m.AutomationRun


def out(r: R, user: User) -> dict:
    a = REGISTRY.get(r.code)
    may = bool(a and a.need in permissions_of(user))
    return {"id": r.id, "code": r.code, "name": a.name if a else r.code, "trigger": r.trigger, "status": r.status, "attempts": r.attempts, "error": r.error, "started_at": r.started_at,
            "detail": {k: v for k, v in r.detail.items() if isinstance(v, (int, str, bool))}, "draft_title": r.draft_title, "draft": r.draft if may else "", "can_decide": may and r.status == "waiting"}


@router.get("")
def centre(user: User = Depends(CAN), db: Session = Depends(get_db)):
    last = {r.code: r for r in db.scalars(select(R).distinct(R.code).order_by(R.code, R.started_at.desc()))}
    items = []
    for a in REGISTRY.values():
        on, p = config(db, a.code)
        items.append({"code": a.code, "group": a.group, "name": a.name, "description": a.description, "when": a.when, "draft": a.draft, "is_enabled": on, "last": out(last[a.code], user) if a.code in last else None,
                      "params": [{"k": x.k, "label": x.label, "kind": x.kind, "low": x.low, "high": x.high, "value": p[x.k]} for x in a.params]})
    daily = db.scalar(select(m.JobRun).where(m.JobRun.trigger == "schedule").order_by(m.JobRun.created_at.desc()).limit(1))
    return {"items": items, "schedule": {"ready": bool(get_settings().cron_secret), "last": daily.created_at if daily else None, "late": not daily or (now() - daily.created_at).total_seconds() > 30 * 3600},
            "waiting": [out(r, user) for r in db.scalars(select(R).where(R.status == "waiting").order_by(R.started_at.desc()))], "failed": [out(r, user) for r in db.scalars(select(R).where(R.status == "failed").order_by(R.started_at.desc()).limit(20))]}


@router.get("/runs")
def runs(code: str = "", page: int = 1, user: User = Depends(CAN), db: Session = Depends(get_db)):
    s = select(R).order_by(R.started_at.desc())
    if code:
        s = s.where(R.code == code)
    rows = list(db.scalars(s.limit(31).offset((max(page, 1) - 1) * 30)))
    return {"items": [out(r, user) for r in rows[:30]], "more": len(rows) > 30}


def known(code: str) -> Auto:
    if code not in REGISTRY:
        raise HTTPException(404, "This automation does not exist.")
    return REGISTRY[code]


class AutoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_enabled: bool
    params: dict[str, int | bool | str] = Field(default={}, max_length=10)


@router.put("/{code}")
def change(body: AutoIn, request: Request, a: Auto = Depends(known), user: User = Depends(CAN), db: Session = Depends(get_db)):
    clean = {}
    for x in a.params:
        v = body.params.get(x.k, x.default)
        ok = isinstance(v, bool) if x.kind == "bool" else v in ("en", "fr", "rw", "sw") if x.kind == "language" else isinstance(v, int) and not isinstance(v, bool) and x.low <= v <= x.high
        if not ok:
            raise HTTPException(422, {"field": x.k, "message": f"Choose a number from {x.low} to {x.high}." if x.kind == "number" else "Choose a value from the list."})
        clean[x.k] = v
    on, p = config(db, a.code)
    db.merge(m.Automation(code=a.code, is_enabled=body.is_enabled, params=clean, updated_by=user.id))
    audit(db, user, "automation.updated", "automation", a.code, f"{a.name}: {'on' if body.is_enabled else 'off'}", before={"is_enabled": on, **p}, after={"is_enabled": body.is_enabled, **clean}, request=request)
    db.commit()
    return {"ok": True}


@router.post("/{code}/run")
def run(request: Request, a: Auto = Depends(known), user: User = Depends(CAN), db: Session = Depends(get_db)):
    if not a.run:
        raise HTTPException(409, "This automation starts by itself when something changes.")
    if not config(db, a.code)[0]:
        raise HTTPException(409, "Switch this automation on first.")
    rate_limit(db, f"automation:{a.code}", 10, 3600)
    r = run_one(db, a.code, "manual", force=True)
    audit(db, user, "automation.run", "automation", a.code, a.name, request=request)
    db.commit()
    return r


class DecideIn(BaseModel):
    approve: bool
    title: str = Field(default="", max_length=160)
    text: str = Field(default="", max_length=8000)


@router.post("/runs/{rid}/decide")
def decide(rid: UUID, body: DecideIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    r = db.scalar(select(R).where(R.id == rid).with_for_update())
    if not r or r.status != "waiting":
        raise HTTPException(409, "This was already decided. Refresh the page.")
    a = REGISTRY[r.code]
    if a.need not in permissions_of(user):
        raise HTTPException(403, "Your role does not allow this action.")
    if body.approve:
        if len(body.text.strip()) < 10 or len(body.title.strip()) < 3:
            raise HTTPException(422, {"field": "text", "message": "The report needs a title and a text."})
        r.draft_title, r.draft = body.title.strip(), body.text.strip()
        n = notify(db, users_with(db, a.need), r.draft_title, r.draft, "")
        r.detail = {**r.detail, "notices": n}
    r.status, r.decided_by, r.finished_at = "ok" if body.approve else "rejected", user.id, now()
    audit(db, user, f"automation.{'approved' if body.approve else 'rejected'}", "automation", r.id, r.draft_title, request=request)
    db.commit()
    return out(r, user)
