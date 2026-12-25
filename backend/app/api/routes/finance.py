"""Finance records. One person records, a different person approves, and nothing approved is ever rewritten."""
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import case, extract, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, jsonable, now, rate_limit, require
from ...models import User
from ...services import files
from ...services.table import csv_file
from ...services.notify import notify, users_with
from ...services.site import get_group, local_now
from .site import read_upload, store
from .work import names, next_number

router = APIRouter(prefix="/finance", tags=["Finance"])
Money = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
E = m.FinanceEntry


class EntryIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["income", "expense"]
    amount: Money
    occurred_on: date
    category_id: UUID
    description: str = Field(min_length=2, max_length=300)
    party: str = Field(default="", max_length=160)
    method: Literal["cash", "mobile_money", "bank", "cheque", "other"] = "cash"
    external_ref: str = Field(default="", max_length=80)
    receipt_id: UUID | None = None
    receipt_file_id: UUID | None = None
    project_id: UUID | None = None
    travel_id: UUID | None = None
    sponsor_id: UUID | None = None


def out(e: E, n: dict, cats: dict) -> dict:
    return {**jsonable(e), "amount": str(e.amount), "category": cats.get(e.category_id), "creator": n.get(e.created_by), "decider": n.get(e.decided_by)}


def cats(db: Session) -> dict:
    return dict(db.execute(select(m.FinanceCategory.id, m.FinanceCategory.name)).all())


def find(db: Session, eid: UUID) -> E:
    e = db.scalar(select(E).where(E.id == eid).with_for_update())
    if not e:
        raise HTTPException(404, "Record not found.")
    return e


def filtered(year: int | None, kind: str, status: str, category: UUID | None, q: str):
    s = select(E)
    if year:
        s = s.where(E.occurred_on >= date(year, 1, 1), E.occurred_on <= date(year, 12, 31))
    if kind in ("income", "expense"):
        s = s.where(E.kind == kind)
    if status:
        s = s.where(E.status == status)
    if category:
        s = s.where(E.category_id == category)
    if q:
        s = s.where(or_(E.description.icontains(q, autoescape=True), E.party.icontains(q, autoescape=True), E.number.icontains(q, autoescape=True)))
    return s


Year = Annotated[int | None, Field(ge=2000, le=2100)]


@router.get("/entries")
def entries(year: Year = None, kind: str = "", status: str = "", category: UUID | None = None, q: str = "", page: int = 1,
            _: User = Depends(require("finance.view")), db: Session = Depends(get_db)):
    s, n, c = filtered(year, kind, status, category, q), names(db), cats(db)
    return {"total": db.scalar(select(func.count()).select_from(s.subquery())),
            "items": [out(e, n, c) for e in db.scalars(s.order_by(E.occurred_on.desc(), E.number.desc()).limit(50).offset((max(page, 1) - 1) * 50))]}


def check(db: Session, body: EntryIn, user: User) -> None:
    c = db.get(m.FinanceCategory, body.category_id)
    if not c or c.kind != body.kind:
        raise HTTPException(422, {"field": "category_id", "message": f"Choose a category for {body.kind}."})
    if body.occurred_on > local_now(db).date():
        raise HTTPException(422, {"field": "occurred_on", "message": "The date cannot be in the future."})
    if body.occurred_on.year < 2000:
        raise HTTPException(422, {"field": "occurred_on", "message": "Check the date."})
    if body.receipt_id:
        a = db.get(m.MediaAsset, body.receipt_id)
        if not a or a.category != "receipt":
            raise HTTPException(422, {"field": "receipt_id", "message": "Upload the receipt again."})
    if body.project_id:
        p = db.get(m.OutreachProject, body.project_id)
        if not p or p.status not in ("running", "done"):
            raise HTTPException(422, {"field": "project_id", "message": "Choose a service project from the list."})
    if body.travel_id:
        t = db.get(m.Travel, body.travel_id)
        if not t or t.status == "cancelled" and body.kind == "income":
            raise HTTPException(422, {"field": "travel_id", "message": "Choose a journey from the list."})
    if body.sponsor_id:
        a = db.get(m.Record, body.sponsor_id)
        if body.kind != "income" or not a or (a.centre, a.kind) != ("sponsors", "agreement") or a.status not in ("approved", "running", "done"):
            raise HTTPException(422, {"field": "sponsor_id", "message": "Choose an agreement from the list."})
    if body.receipt_file_id:
        f = db.get(m.PrivateFile, body.receipt_file_id)
        if not f or f.kind != "receipt":
            raise HTTPException(422, {"field": "receipt_id", "message": "Upload the receipt again."})


@router.post("/entries", status_code=201)
def add(body: EntryIn, request: Request, user: User = Depends(require("finance.manage")), db: Session = Depends(get_db)):
    check(db, body, user)
    e = E(**body.model_dump(), currency=get_group(db, "system").currency, status="pending", created_by=user.id,
          number=next_number(db, E.number, f"F-{body.occurred_on.year}", 4209))
    db.add(e)
    db.flush()
    notify(db, [u for u in users_with(db, "finance.approve") if u.id != user.id], f"Finance record to approve: {e.number}", f"{e.description}, {e.amount:,.2f} {e.currency}", "/dashboard/finance")
    audit(db, user, "finance.recorded", "finance", e.id, f"{e.number}: {e.description}", after={**jsonable(e), "amount": str(e.amount)}, request=request)
    db.commit()
    return out(e, names(db), cats(db))


@router.put("/entries/{eid}")
def edit(eid: UUID, body: EntryIn, request: Request, user: User = Depends(require("finance.manage")), db: Session = Depends(get_db)):
    e = find(db, eid)
    if e.status not in ("pending", "rejected"):
        raise HTTPException(409, "An approved record cannot be changed. Ask an approver to void it, then record it again.")
    check(db, body, user)
    before = {**jsonable(e), "amount": str(e.amount)}
    for k, v in body.model_dump().items():
        setattr(e, k, v)
    # Whoever changes the content becomes its author, so nobody can approve their own version.
    e.status, e.created_by, e.decided_by, e.decided_at, e.note = "pending", user.id, None, None, ""
    db.flush()
    audit(db, user, "finance.edited", "finance", e.id, f"{e.number}: {e.description}", before=before, after={**jsonable(e), "amount": str(e.amount)}, request=request)
    db.commit()
    return out(e, names(db), cats(db))


class DecideIn(BaseModel):
    decision: Literal["approved", "rejected", "voided"]
    note: str = Field(default="", max_length=500)


@router.post("/entries/{eid}/decision")
def decide(eid: UUID, body: DecideIn, request: Request, user: User = Depends(require("finance.approve")), db: Session = Depends(get_db)):
    e = find(db, eid)
    if e.status != ("approved" if body.decision == "voided" else "pending"):
        raise HTTPException(409, "This record was already decided. Refresh the page.")
    if body.decision == "approved" and e.created_by == user.id:
        raise HTTPException(403, "Another leader must approve the record that you made.")
    if body.decision != "approved" and not body.note.strip():
        raise HTTPException(422, {"field": "note", "message": "Write a short reason."})
    old = e.status
    e.status, e.decided_by, e.decided_at, e.note = body.decision, user.id, now(), body.note.strip()
    if e.created_by and e.created_by != user.id:
        notify(db, [db.get(User, e.created_by)], f"{e.number} was {body.decision}", " ".join(x for x in (e.description + ".", e.note) if x), "/dashboard/finance")
    audit(db, user, f"finance.{body.decision}", "finance", e.id, f"{e.number}: {e.description}. {e.note}".rstrip(". "), before={"status": old}, after={"status": e.status}, request=request)
    db.commit()
    return out(e, names(db), cats(db))


@router.post("/receipts", status_code=201)
def receipt(file: UploadFile = File(), user: User = Depends(require("finance.manage")), db: Session = Depends(get_db)):
    rate_limit(db, f"upload:{user.id}", 120, 3600)
    if file.file.read(5) == b"%PDF-":
        file.file.seek(0)
        f = m.PrivateFile(kind="receipt", created_by=user.id, **files.store(file, "receipts", files.sniff_document, "Upload a PDF or a photo."))
        db.add(f)
        db.commit()
        return {"id": None, "file_id": f.id, "name": f.file_name}
    file.file.seek(0)
    a = store(db, read_upload(file), file.filename or "", user, title="Receipt", alt_text="Receipt", category="receipt", is_public=False)
    db.commit()
    return {"id": a.id, "file_id": None}


# ---------------------------------------------------------------- categories, budgets, summary
class CategoryIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=80)
    kind: Literal["income", "expense"]
    is_active: bool = True


@router.get("/projects")
def projects(_: User = Depends(require("finance.view")), db: Session = Depends(get_db)):
    P = m.OutreachProject
    return [{"id": p.id, "name": p.title} for p in db.scalars(select(P).where(P.status.in_(("running", "done"))).order_by(P.created_at.desc()).limit(200))]


@router.get("/sponsors")
def agreements(_: User = Depends(require("finance.view")), db: Session = Depends(get_db)):
    """Accepted agreements, so that a gift can be booked on the right one."""
    R = m.Record
    return [{"id": r.id, "name": r.title} for r in db.scalars(select(R).where(R.centre == "sponsors", R.kind == "agreement", R.status.in_(("approved", "running", "done"))).order_by(R.created_at.desc()).limit(200))]


@router.get("/journeys")
def journeys(_: User = Depends(require("finance.view")), db: Session = Depends(get_db)):
    T = m.Travel
    return [{"id": t.id, "name": f"{t.title} ({t.leaves_at:%Y-%m-%d})"} for t in db.scalars(select(T).order_by(T.leaves_at.desc()).limit(200))]


@router.get("/categories")
def categories(_: User = Depends(require("finance.view")), db: Session = Depends(get_db)):
    C = m.FinanceCategory
    return [jsonable(c) for c in db.scalars(select(C).order_by(C.kind.desc(), C.name))]


@router.post("/categories", status_code=201)
@router.put("/categories/{cid}")
def save_category(body: CategoryIn, request: Request, cid: UUID | None = None, user: User = Depends(require("finance.manage")), db: Session = Depends(get_db)):
    C = m.FinanceCategory
    c = db.get(C, cid) if cid else C(kind=body.kind)
    if not c:
        raise HTTPException(404, "Category not found.")
    twin = db.scalar(select(C.id).where(C.kind == c.kind, func.lower(C.name) == body.name.lower()))
    if twin and twin != c.id:
        raise HTTPException(409, {"field": "name", "message": "This category already exists."})
    c.name, c.is_active = body.name, body.is_active
    db.add(c)
    db.flush()
    audit(db, user, "finance.category", "finance_category", c.id, f"{c.kind}: {c.name}", request=request)
    db.commit()
    return jsonable(c)


class BudgetIn(BaseModel):
    amounts: dict[UUID, Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]] = Field(max_length=200)


@router.put("/budget/{year}")
def budget(year: Annotated[int, Field(ge=2000, le=2100)], body: BudgetIn, request: Request, user: User = Depends(require("finance.manage")), db: Session = Depends(get_db)):
    known = cats(db)
    if not set(body.amounts) <= set(known):
        raise HTTPException(422, "Unknown category.")
    B = m.Budget
    before = {known[b.category_id]: str(b.amount) for b in db.scalars(select(B).where(B.year == year))}
    for c, a in body.amounts.items():
        db.execute(insert(B).values(year=year, category_id=c, amount=a).on_conflict_do_update(index_elements=[B.year, B.category_id], set_={"amount": a, "updated_at": func.now()}))
    audit(db, user, "finance.budget", "budget", year, f"Budget {year}", before=before, after={known[c]: str(a) for c, a in body.amounts.items()}, request=request)
    db.commit()
    return {"ok": True}


@router.get("/summary/{year}")
def summary(year: Annotated[int, Field(ge=2000, le=2100)], _: User = Depends(require("finance.view")), db: Session = Depends(get_db)):
    signed = case((E.kind == "income", E.amount), else_=-E.amount)
    ok, this = E.status == "approved", (E.occurred_on >= date(year, 1, 1), E.occurred_on <= date(year, 12, 31))
    total = lambda expr, *w: db.scalar(select(func.coalesce(func.sum(expr), 0)).where(ok, *w)) or Decimal(0)
    used = {(c, k): a for c, k, a in db.execute(select(E.category_id, E.kind, func.sum(E.amount)).where(ok, *this).group_by(E.category_id, E.kind))}
    plan = dict(db.execute(select(m.Budget.category_id, m.Budget.amount).where(m.Budget.year == year)).all())
    months: dict = {i: {"month": i, "income": Decimal(0), "expense": Decimal(0)} for i in range(1, 13)}
    for mo, k, a in db.execute(select(extract("month", E.occurred_on), E.kind, func.sum(E.amount)).where(ok, *this).group_by(extract("month", E.occurred_on), E.kind)):
        months[int(mo)][k] = a
    s = lambda v: str(Decimal(v).quantize(Decimal("0.01")))
    C = m.FinanceCategory
    return {"currency": get_group(db, "system").currency, "opening": s(total(signed, E.occurred_on < date(year, 1, 1))), "income": s(total(E.amount, E.kind == "income", *this)),
            "expense": s(total(E.amount, E.kind == "expense", *this)), "balance": s(total(signed, E.occurred_on <= date(year, 12, 31))),
            "pending": db.scalar(select(func.count()).select_from(E).where(E.status == "pending")),
            "months": [{"month": x["month"], "income": s(x["income"]), "expense": s(x["expense"])} for x in months.values()],
            "categories": [{"id": c.id, "name": c.name, "kind": c.kind, "is_active": c.is_active, "actual": s(used.get((c.id, c.kind), 0)), "budget": s(plan.get(c.id, 0))}
                           for c in db.scalars(select(C).order_by(C.kind.desc(), C.name)) if c.is_active or (c.id, c.kind) in used or c.id in plan]}


@router.get("/export.csv")
def export(request: Request, year: Year = None, kind: str = "", status: str = "", category: UUID | None = None, q: str = "",
           user: User = Depends(require("finance.view")), db: Session = Depends(get_db)):
    n, c = names(db), cats(db)
    rows = [[e.number, e.occurred_on, e.kind, c.get(e.category_id, ""), e.description, e.party, e.method, e.external_ref, e.amount, e.currency, e.status, n.get(e.created_by, ""), n.get(e.decided_by, ""), e.note]
            for e in db.scalars(filtered(year, kind, status, category, q).order_by(E.occurred_on, E.number))]
    audit(db, user, "report.exported", "report", "finance", f"finance: {len(rows)} rows", request=request)
    db.commit()
    return csv_file(f'cims-finance{"-" + str(year) if year else ""}', ["Number", "Date", "Type", "Category", "Description", "From or to", "Method", "Reference", "Amount", "Currency", "Status", "Recorded by", "Decided by", "Note"], rows)
