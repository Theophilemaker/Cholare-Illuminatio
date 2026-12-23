"""Instruments, uniforms and equipment: what the choir owns, who has it, what is broken or missing."""
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, is_member, jsonable, member, permissions_of, rate_limit, require
from ...models import User
from ...services.notify import notify, users_with
from ...services.site import get_group, local_now
from ...services.table import csv_file

router = APIRouter(prefix="/inventory", tags=["Inventory"])
I, L, E = m.InventoryItem, m.InventoryLoan, m.InventoryEvent
CAN = require("inventory.manage")
Count = Annotated[int, Field(ge=1, le=100000)]


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ItemIn(In):
    name: str = Field(min_length=2, max_length=160)
    code: str = Field(default="", max_length=30, pattern=r"^[\w ./-]*$")
    category: Literal["instrument", "uniform", "sound", "computer", "book", "furniture", "other"] = "other"
    quantity: int = Field(default=1, ge=0, le=100000)
    condition: Literal["new", "good", "worn", "damaged"] = "good"
    location: str = Field(default="", max_length=160)
    serial_number: str = Field(default="", max_length=80)
    bought_on: date | None = None
    value: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    keeper_id: UUID | None = None
    can_request: bool = True
    is_active: bool = True
    notes: str = Field(default="", max_length=2000)


class LoanIn(In):
    user_id: UUID | None = None
    quantity: Count = 1
    due_on: date | None = None
    reason: str = Field(default="", max_length=500)


class LoanAction(In):
    action: Literal["give", "refuse", "cancel", "return"]
    damaged: int = Field(default=0, ge=0)
    missing: int = Field(default=0, ge=0)
    due_on: date | None = None
    note: str = Field(default="", max_length=500)


class Move(In):
    kind: Literal["repair", "repaired", "missing", "found", "written_off"]
    quantity: Count = 1
    note: str = Field(default="", max_length=500)


def manages(user: User) -> bool:
    return "inventory.manage" in permissions_of(user)


def lent(db: Session) -> dict:
    return dict(db.execute(select(L.item_id, func.sum(L.quantity)).where(L.status == "out").group_by(L.item_id)).all())


def free(i: I, out_now: int) -> int:
    return max(i.quantity - i.in_repair - i.missing - out_now, 0)


def item_out(i: I, out_now: int, names: dict, full: bool) -> dict:
    base = {"id": i.id, "code": i.code, "name": i.name, "category": i.category, "free": free(i, out_now), "can_request": i.can_request and i.is_active}
    if not full:
        return base
    return {**jsonable(i), **base, "can_request": i.can_request, "value": str(i.value) if i.value is not None else None, "out": int(out_now), "keeper": names.get(i.keeper_id, "")}


def loan_out(x: L, items: dict, names: dict, today: date) -> dict:
    return {**jsonable(x, hide=("created_at", "updated_at")), "item": items.get(x.item_id, ""), "name": names.get(x.user_id, ""), "late": bool(x.status == "out" and x.due_on and x.due_on < today)}


def names_of(db: Session) -> dict:
    return dict(db.execute(select(User.id, User.full_name)).all())


def log(db: Session, item: I, kind: str, n: int, user: User, person: str = "", note: str = "") -> None:
    db.add(E(item_id=item.id, kind=kind, quantity=n, actor_id=user.id, person=person, note=note))


@router.get("")
def items(q: str = "", category: str = "", state: str = "", user: User = Depends(member), db: Session = Depends(get_db)):
    boss, n, o = manages(user), names_of(db), lent(db)
    s = select(I)
    if not boss:
        s = s.where(I.is_active, I.can_request)
    elif state != "all":
        s = s.where(I.is_active if state != "retired" else ~I.is_active)
    if category:
        s = s.where(I.category == category)
    if q:
        s = s.where(or_(I.name.icontains(q, autoescape=True), I.code.icontains(q, autoescape=True), I.location.icontains(q, autoescape=True) if boss else False))
    if boss and state in ("repair", "missing"):
        s = s.where((I.in_repair if state == "repair" else I.missing) > 0)
    rows = list(db.scalars(s.order_by(I.category, I.name).limit(1000)))
    today, titles = local_now(db).date(), dict(db.execute(select(I.id, I.name)).all())
    d = {"items": [item_out(i, o.get(i.id, 0), n, boss) for i in rows], "mine": [loan_out(x, titles, {}, today) for x in db.scalars(select(L).where(L.user_id == user.id).order_by(L.created_at.desc()).limit(50))]}
    if boss:
        d["loans"] = [loan_out(x, titles, n, today) for x in db.scalars(select(L).where(L.status.in_(["requested", "out"])).order_by(L.status.desc(), L.due_on.nulls_last()))]
        every = list(db.scalars(select(I).where(I.is_active)))
        d["totals"] = {"quantity": sum(i.quantity for i in every), "out": int(sum(o.values())), "repair": sum(i.in_repair for i in every), "missing": sum(i.missing for i in every),
                       "value": str(sum((i.value or 0) * i.quantity for i in every)), "currency": get_group(db, "system").currency}
    return d


def get(db: Session, iid: UUID, lock: bool = False) -> I:
    i = db.scalar(select(I).where(I.id == iid).with_for_update()) if lock else db.get(I, iid)
    if not i:
        raise HTTPException(404, "This item is not available.")
    return i


@router.get("/items/{iid}")
def one(iid: UUID, _: User = Depends(CAN), db: Session = Depends(get_db)):
    i, n, today = get(db, iid), names_of(db), local_now(db).date()
    return {**item_out(i, lent(db).get(iid, 0), n, True), "history": [{"kind": e.kind, "quantity": e.quantity, "person": e.person, "note": e.note, "by": n.get(e.actor_id, ""), "at": e.created_at} for e in db.scalars(select(E).where(E.item_id == iid).order_by(E.id.desc()).limit(200))],
            "loans": [loan_out(x, {iid: i.name}, n, today) for x in db.scalars(select(L).where(L.item_id == iid, L.status == "out"))]}


def write(db: Session, i: I, body: ItemIn) -> None:
    v = body.model_dump()
    if v["keeper_id"] and not db.get(User, v["keeper_id"]):
        raise HTTPException(422, {"field": "keeper_id", "message": "Choose an active member."})
    used = i.in_repair + i.missing + lent(db).get(i.id, 0) if i.id else 0
    if v["quantity"] < used:
        raise HTTPException(422, {"field": "quantity", "message": "Some pieces are lent, in repair or missing, so the number cannot be lower than those."})
    if not v["is_active"] and i.id and lent(db).get(i.id, 0):
        raise HTTPException(409, "Some pieces are still lent. Record their return first.")
    v["code"] = v["code"] or i.code or f"CI-{(db.scalar(select(func.count()).select_from(I)) or 0) + 1:04d}"
    for k, x in v.items():
        setattr(i, k, x)


def commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, {"field": "code", "message": "Another item already uses this code."})


@router.post("/items", status_code=201)
def add(body: ItemIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    i = I(in_repair=0, missing=0, code="")
    write(db, i, body)
    db.add(i)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, {"field": "code", "message": "Another item already uses this code."})
    log(db, i, "added", i.quantity, user)
    audit(db, user, "inventory.added", "inventory", i.id, f"{i.code} {i.name}", request=request)
    commit(db)
    return {"id": i.id}


@router.put("/items/{iid}")
def edit(iid: UUID, body: ItemIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    i = get(db, iid, True)
    old, was = i.quantity, i.is_active
    with db.no_autoflush:
        write(db, i, body)
    if i.quantity != old:
        log(db, i, "corrected", i.quantity - old, user)
    if i.is_active != was:
        log(db, i, "back" if i.is_active else "retired", i.quantity, user)
    audit(db, user, "inventory.updated", "inventory", iid, f"{i.code} {i.name}", request=request)
    commit(db)
    return {"id": iid}


@router.post("/items/{iid}/move")
def move(iid: UUID, body: Move, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    i, n = get(db, iid, True), body.quantity
    limit = {"repair": free(i, lent(db).get(iid, 0)), "missing": free(i, lent(db).get(iid, 0)), "repaired": i.in_repair, "found": i.missing, "written_off": i.missing + i.in_repair}[body.kind]
    if n > limit:
        raise HTTPException(422, {"field": "quantity", "message": f"This can be {limit} at most."})
    if body.kind == "repair":
        i.in_repair += n
    elif body.kind == "repaired":
        i.in_repair -= n
    elif body.kind == "missing":
        i.missing += n
    elif body.kind == "found":
        i.missing -= n
    else:  # written off: first the missing pieces, then the broken ones
        a = min(n, i.missing)
        i.missing, i.in_repair, i.quantity = i.missing - a, i.in_repair - (n - a), i.quantity - n
    log(db, i, body.kind, n, user, note=body.note)
    audit(db, user, "inventory.moved", "inventory", iid, f"{i.name}: {body.kind} {n}", request=request)
    db.commit()
    return one(iid, user, db)


@router.post("/items/{iid}/loans", status_code=201)
def lend(iid: UUID, body: LoanIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """A manager lends directly. A member sends a request."""
    i, boss, today = get(db, iid, True), manages(user), local_now(db).date()
    direct = boss and body.user_id is not None
    who = db.get(User, body.user_id) if direct else user
    if not who or not is_member(who) or who.account_status != "active":
        raise HTTPException(422, {"field": "user_id", "message": "Choose an active member."})
    if not i.is_active or not (i.can_request or direct):
        raise HTTPException(404, "This item is not available.")
    if body.due_on and body.due_on < today:
        raise HTTPException(422, {"field": "due_on", "message": "Choose a day from today on."})
    if body.quantity > free(i, lent(db).get(iid, 0)):
        raise HTTPException(409, {"field": "quantity", "message": "Not enough pieces are free."})
    if not direct:
        rate_limit(db, f"loan:{user.id}", 20, 86400)
        i = get(db, iid, True)
    db.add(L(item_id=iid, user_id=who.id, quantity=body.quantity, due_on=body.due_on, reason=body.reason, status="out" if direct else "requested", out_on=today if direct else None))
    if direct:
        log(db, i, "lent", body.quantity, user, who.full_name, body.reason)
        notify(db, [who] if who.id != user.id else [], f"You received: {i.name}", f"Due {body.due_on:%d %B %Y}" if body.due_on else "", "/dashboard/inventory")
        audit(db, user, "inventory.lent", "inventory", iid, f"{i.name}: {body.quantity}, {who.full_name}", request=request)
    else:
        notify(db, [u for u in users_with(db, "inventory.manage") if u.id != user.id], f"Equipment request: {i.name}", f"From {user.full_name}", "/dashboard/inventory")
    db.commit()
    return {"ok": True}


@router.post("/loans/{lid}")
def loan(lid: UUID, body: LoanAction, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    x = db.get(L, lid)
    boss = manages(user)
    if not x or not (boss or x.user_id == user.id and body.action == "cancel"):
        raise HTTPException(404, "This request is not available.")
    i = get(db, x.item_id, True)  # one change at a time for each item
    db.refresh(x)
    who, today = db.get(User, x.user_id), local_now(db).date()
    if x.status != ("out" if body.action == "return" else "requested"):
        raise HTTPException(409, "This was already decided. Refresh the page.")
    x.decision_note = body.note
    if body.action == "cancel":
        x.status = "cancelled"
    elif body.action == "refuse":
        x.status = "refused"
        notify(db, [who], f"Request not accepted: {i.name}", body.note, "/dashboard/inventory")
    elif body.action == "give":
        if x.quantity > free(i, lent(db).get(i.id, 0)):
            raise HTTPException(409, "Not enough pieces are free.")
        x.status, x.out_on, x.due_on = "out", today, body.due_on or x.due_on
        log(db, i, "lent", x.quantity, user, who.full_name, x.reason)
        notify(db, [who] if who.id != user.id else [], f"You received: {i.name}", f"Due {x.due_on:%d %B %Y}" if x.due_on else "", "/dashboard/inventory")
    else:
        if body.damaged + body.missing > x.quantity:
            raise HTTPException(422, {"field": "damaged", "message": "Damaged and missing together cannot be more than the pieces that were lent."})
        x.status, x.returned_on = "returned", today
        i.in_repair += body.damaged
        i.missing += body.missing
        log(db, i, "returned", x.quantity, user, who.full_name, body.note)
        if body.damaged:
            log(db, i, "repair", body.damaged, user, who.full_name)
        if body.missing:
            log(db, i, "missing", body.missing, user, who.full_name)
    if boss:
        audit(db, user, f"inventory.{x.status}", "inventory", i.id, f"{i.name}: {x.quantity}, {who.full_name}", request=request)
    db.commit()
    return {"ok": True}


@router.get("/export.csv")
def export(request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    n, o = names_of(db), lent(db)
    rows = list(db.scalars(select(I).order_by(I.category, I.name)))
    audit(db, user, "report.exported", "report", "inventory", f"inventory: {len(rows)} rows", request=request)
    db.commit()
    return csv_file("cims-inventory", ["Code", "Name", "Category", "Quantity", "Free", "Lent", "In repair", "Missing", "Condition", "Location", "Serial number", "Bought on", "Value of one", "Keeper", "In use", "Notes"],
                    [[i.code, i.name, i.category, i.quantity, free(i, o.get(i.id, 0)), o.get(i.id, 0), i.in_repair, i.missing, i.condition, i.location, i.serial_number, i.bought_on, i.value, n.get(i.keeper_id, ""), "yes" if i.is_active else "no", i.notes] for i in rows])


def due_loans(db: Session, today: date):
    for x in db.scalars(select(L).where(L.status == "out", L.due_on.in_([today + timedelta(days=1), today - timedelta(days=1)]))):
        yield x, db.get(I, x.item_id).name, db.get(User, x.user_id)
