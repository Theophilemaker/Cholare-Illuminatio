"""Leaders make their own automations. They choose from known reasons, so no rule can do something that its maker may not see."""
import re
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, permissions_of, require
from ...models import User
from ...services.rules import KINDS, TRIGGERS, allowed, plan

router = APIRouter(prefix="/admin/rules", tags=["Automation Centre"])
CAN, R = require("automation.manage"), m.AutomationRule
Line = lambda n, low=0: Annotated[str, StringConstraints(strip_whitespace=True, min_length=low, max_length=n)]  # noqa: E731


class RuleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Line(100, 3)
    trigger: Literal["absences", "no_practice", "no_signin", "task_late", "joined", "event_before", "weekly", "monthly"]
    params: dict[Annotated[str, Field(max_length=20)], int | str] = Field(default={}, max_length=5)
    target: str = Field(max_length=60)
    title: Line(120, 3)
    message: Line(600) = ""
    is_enabled: bool = True


def check(db: Session, b: RuleIn, user: User) -> dict:
    need, limits, words, about, _, _ = TRIGGERS[b.trigger]
    if need not in permissions_of(user):
        raise HTTPException(403, {"field": "trigger", "message": "Your role does not open the records for this automation."})
    clean = {}
    for k, (low, high, start) in limits.items():
        v = b.params.get(k, start)
        if not isinstance(v, int) or isinstance(v, bool) or not low <= v <= high:
            raise HTTPException(422, {"field": k, "message": f"Choose a number from {low} to {high}."})
        clean[k] = v
    if b.trigger == "event_before":
        kind = b.params.get("kind") or ""
        if kind and kind not in KINDS:
            raise HTTPException(422, {"field": "kind", "message": "Choose a value from the list."})
        clean["kind"] = kind
    ok = b.target in ("person", "voice_leader", "family_leader") if about else b.target == "choir"
    if b.target.startswith("role:"):  # facts about a person go only to offices of leaders
        role = db.get(m.Role, b.target[5:])
        ok = bool(role and role.is_leadership and not role.is_full_access)
    if not ok:
        raise HTTPException(422, {"field": "target", "message": "Choose who receives it."})
    for f in ("title", "message"):
        if set(re.findall(r"\{(\w*)\}", getattr(b, f))) - set(words):
            raise HTTPException(422, {"field": f, "message": "Use only the words in braces from the list."})
    return {**b.model_dump(), "params": clean}


def out(r: R, names: dict, ok: bool = True) -> dict:
    return {**{k: getattr(r, k) for k in ("id", "name", "trigger", "params", "target", "title", "message", "is_enabled", "last_run_at", "last_count")}, "by": names.get(r.created_by, ""), "works": ok}


@router.get("")
def rules(user: User = Depends(CAN), db: Session = Depends(get_db)):
    can, names = permissions_of(user), dict(db.execute(select(User.id, User.full_name)).all())
    return {"items": [out(r, names, allowed(db, r)) for r in db.scalars(select(R).order_by(R.name))], "kinds": KINDS,
            "roles": [{"code": x.code, "name": x.name} for x in db.scalars(select(m.Role).where(m.Role.is_leadership, ~m.Role.is_full_access).order_by(m.Role.position, m.Role.name))],
            "triggers": [{"code": k, "words": t[2], "about": t[3], "numbers": {n: {"low": a, "high": b, "start": c} for n, (a, b, c) in t[1].items()}} for k, t in TRIGGERS.items() if t[0] in can]}


@router.post("/preview")
def preview(body: RuleIn, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """Who would hear about it today, and in which words. Nothing is sent."""
    rows = plan(db, R(**check(db, body, user)))
    return {"notices": sum(len(to) for _, to, *_ in rows), "examples": [{"title": t, "text": x, "to": [u.full_name for u in to[:5]], "more": max(0, len(to) - 5)} for _, to, t, x, _ in rows[:5]]}


@router.post("", status_code=201)
def create(body: RuleIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    if db.scalar(select(func.count()).select_from(R)) >= 40:
        raise HTTPException(409, "There can be up to 40 own automations. Delete one first.")
    r = R(**check(db, body, user), created_by=user.id)
    db.add(r)
    db.flush()
    audit(db, user, "automation.created", "automation", r.id, r.name, request=request)
    db.commit()
    return out(r, {user.id: user.full_name})


def find(db: Session, rid: UUID) -> R:
    r = db.get(R, rid)
    if not r:
        raise HTTPException(404, "This automation does not exist.")
    return r


@router.put("/{rid}")
def change(rid: UUID, body: RuleIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    r = find(db, rid)
    for k, v in check(db, body, user).items():
        setattr(r, k, v)
    r.created_by = user.id  # it now works with the rights of the person who changed it
    audit(db, user, "automation.updated", "automation", r.id, r.name, request=request)
    db.commit()
    return out(r, {user.id: user.full_name})


@router.delete("/{rid}", status_code=204)
def remove(rid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    r = find(db, rid)
    audit(db, user, "automation.deleted", "automation", r.id, r.name, request=request)
    db.delete(r)
    db.commit()
