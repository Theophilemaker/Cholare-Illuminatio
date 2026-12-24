"""Finance reconciliation: compare the records of CIMS with the statement of the bank or the mobile money, or with the counted cash."""
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, require
from ...models import User
from ...services.site import get_group, local_now

router = APIRouter(prefix="/finance/statements", tags=["Finance"])
S, X, E = m.FinanceStatement, m.FinanceMatch, m.FinanceEntry
VIEW, MANAGE = require("finance.view"), require("finance.manage")
Sum = Annotated[Decimal, Field(max_digits=14, decimal_places=2)]


class StatementIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    method: Literal["cash", "mobile_money", "bank", "cheque", "other"]
    ends_on: date
    opening: Sum | None = None  # asked only for the first statement of an account
    closing: Sum
    note: str = Field(default="", max_length=500)


def signed(e: E) -> Decimal:
    return e.amount if e.kind == "income" else -e.amount


def totals(db: Session, s: S) -> dict:
    found = list(db.scalars(select(E).join(X, X.entry_id == E.id).where(X.statement_id == s.id, *([] if s.is_closed else [E.status == "approved"]))))  # a closed comparison stays as it was
    moved = sum((signed(e) for e in found), Decimal(0))
    return {"id": s.id, "method": s.method, "ends_on": s.ends_on, "opening": str(s.opening), "closing": str(s.closing), "note": s.note, "is_closed": s.is_closed, "found": len(found),
            "moved": str(moved), "difference": str(s.closing - s.opening - moved)}


def find(db: Session, sid: UUID, change: bool = False) -> S:
    s = db.scalar(select(S).where(S.id == sid).with_for_update()) if change else db.get(S, sid)
    if not s:
        raise HTTPException(404, "Record not found.")
    if change and s.is_closed:
        raise HTTPException(409, "This comparison is closed. It can no longer change.")
    return s


def last(db: Session, method: str, but=None) -> S | None:
    q = select(S).where(S.method == method)
    return db.scalar((q.where(S.id != but) if but else q).order_by(S.ends_on.desc()).limit(1))


@router.get("")
def statements(_: User = Depends(VIEW), db: Session = Depends(get_db)):
    return {"currency": get_group(db, "system").currency, "items": [totals(db, s) for s in db.scalars(select(S).order_by(S.ends_on.desc(), S.method).limit(100))], "started": sorted(set(db.scalars(select(S.method))))}


@router.post("", status_code=201)
def create(body: StatementIn, request: Request, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    if body.ends_on > local_now(db).date():
        raise HTTPException(422, {"field": "ends_on", "message": "The date cannot be in the future."})
    before = last(db, body.method)
    if before and not before.is_closed:
        raise HTTPException(409, "Close the last comparison of this account first.")
    if before and body.ends_on <= before.ends_on:
        raise HTTPException(422, {"field": "ends_on", "message": "Choose a date after the last comparison of this account."})
    if not before and body.opening is None:
        raise HTTPException(422, {"field": "opening", "message": "Write the balance at the start. Later CIMS knows it."})
    s = S(**{**body.model_dump(), "opening": before.closing if before else body.opening}, created_by=user.id)
    db.add(s)
    db.flush()
    audit(db, user, "finance.statement_added", "finance", s.id, f"{s.method}, {s.ends_on}", request=request)
    db.commit()
    return one(s.id, user, db)


@router.get("/{sid}")
def one(sid: UUID, _: User = Depends(VIEW), db: Session = Depends(get_db)):
    """Records of this account up to that day which no other statement has."""
    s = find(db, sid)
    mine = set(db.scalars(select(X.entry_id).where(X.statement_id == sid)))
    taken = select(X.entry_id).where(X.statement_id != sid)
    q = select(E).where(E.method == s.method, E.status == "approved", E.occurred_on <= s.ends_on, E.id.not_in(taken))
    if s.is_closed:
        q = select(E).where(E.id.in_(mine))
    return {**totals(db, s), "currency": get_group(db, "system").currency,
            "entries": [{"id": e.id, "number": e.number, "date": e.occurred_on, "description": e.description, "party": e.party, "amount": str(signed(e)), "found": e.id in mine} for e in db.scalars(q.order_by(E.occurred_on, E.number).limit(2000))]}


class FoundIn(BaseModel):
    entry_ids: list[UUID] = Field(max_length=2000)


@router.put("/{sid}/found")
def found(sid: UUID, body: FoundIn, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    s = find(db, sid, True)
    want = set(body.entry_ids)
    ok = set(db.scalars(select(E.id).where(E.id.in_(want), E.method == s.method, E.status == "approved", E.occurred_on <= s.ends_on, E.id.not_in(select(X.entry_id).where(X.statement_id != sid)))))
    if ok != want:
        raise HTTPException(409, "The records have changed. Refresh the page.")
    db.execute(delete(X).where(X.statement_id == sid))
    db.add_all([X(entry_id=i, statement_id=sid) for i in ok])
    db.commit()
    return one(sid, user, db)


class CloseIn(BaseModel):
    note: str = Field(default="", max_length=500)


@router.post("/{sid}/close")
def close(sid: UUID, body: CloseIn, request: Request, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    s = find(db, sid, True)
    diff = Decimal(totals(db, s)["difference"])
    if diff and len(body.note.strip()) < 5:
        raise HTTPException(422, {"field": "note", "message": "There is a difference. Explain it before you close."})
    s.is_closed, s.note = True, body.note.strip() or s.note
    audit(db, user, "finance.statement_closed", "finance", s.id, f"{s.method}, {s.ends_on}. Difference: {diff}", request=request)
    db.commit()
    return one(sid, user, db)


@router.delete("/{sid}", status_code=204)
def remove(sid: UUID, request: Request, user: User = Depends(MANAGE), db: Session = Depends(get_db)):
    s = find(db, sid, True)
    audit(db, user, "finance.statement_deleted", "finance", s.id, f"{s.method}, {s.ends_on}", request=request)
    db.delete(s)
    db.commit()
