"""The storage page of the Admin, and the list of what is missing before the choir starts."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, is_full_access, is_head, member, now, require
from ...models import User
from ...services import bucket, space
from ...services.centres import OPEN
from ...services.notify import active_members
from ...services.site import get_group

router = APIRouter(tags=["Storage and start"])


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def owner(user: User = Depends(require("developer.manage"))) -> User:
    if not is_full_access(user):
        raise HTTPException(403, "Only the Admin can do this.")
    return user


@router.get("/admin/storage")
def storage(_: User = Depends(owner), db: Session = Depends(get_db)):
    return space.report(db)


@router.post("/admin/storage/test")
def test(_: User = Depends(owner)):
    if not bucket.ready():
        raise HTTPException(409, "The four values of the storage are not all in Vercel yet.")
    try:
        space.test_bucket()
    except Exception as e:
        # The kind of the error helps; the text of it could hold an address or a key.
        code = getattr(e, "response", {}).get("Error", {}).get("Code", "") if hasattr(e, "response") else ""
        raise HTTPException(502, {"NoSuchBucket": "The storage answers, but it has no bucket with this name. Check S3_BUCKET.", "AccessDenied": "The key may not write into this bucket. Make a new token with Object Read & Write.", "InvalidAccessKeyId": "The access key is wrong. Copy S3_ACCESS_KEY_ID again.",
                                  "SignatureDoesNotMatch": "The secret key is wrong. Copy S3_SECRET_ACCESS_KEY again."}.get(code, "The storage does not answer. Check S3_ENDPOINT_URL: it starts with https:// and has no bucket name at the end."))
    return {"ok": True}


@router.post("/admin/storage/move")
def move(request: Request, user: User = Depends(owner), db: Session = Depends(get_db)):
    if not bucket.ready() or get_settings().storage_backend != "s3":
        raise HTTPException(409, "First connect the new storage, and set STORAGE_BACKEND to s3 in Vercel.")
    r = space.move(db)
    if r["moved"]:
        audit(db, user, "storage.moved", "system", "storage", f"{r['moved']} ({round(r['bytes'] / 1048576, 1)} MB)", request=request)
        db.commit()
    if r["failed"] and not r["moved"]:
        raise HTTPException(502, "The storage does not answer. Nothing was lost: the files are still in the database.")
    return {**space.report(db), "result": r}


@router.post("/admin/storage/compact")
def compact(request: Request, user: User = Depends(owner), db: Session = Depends(get_db)):
    audit(db, user, "storage.compacted", "system", "storage", "", request=request)
    db.commit()
    try:
        space.compact()
    except Exception:
        raise HTTPException(502, "The database could not give the space back now. Try again when fewer people use CIMS.")
    return space.report(db)


class PurgeIn(In):
    days: Literal[0, 30] = 30


@router.post("/admin/storage/purge")
def purge(body: PurgeIn, request: Request, user: User = Depends(owner), db: Session = Depends(get_db)):
    n = space.purge(db, body.days)
    if n:
        audit(db, user, "storage.purged", "system", "storage", str(n), request=request)
        db.commit()
    return {**space.report(db), "result": {"removed": n}}


# ---------------------------------------------------------------- ready to start?
# What only a person can know. Somebody ticks it, and CIMS keeps the name and the day.
BY_HAND = {"phones": ("CIMS was tried on real phones, Android and iPhone", ""), "words": ("A fluent speaker read the Kinyarwanda and Kiswahili texts", "/dashboard/admin/languages"), "law": ("A person who knows the law read the constitution and the part about personal data", "/dashboard/papers"),
           "passwords": ("The first passwords and the database password were changed", "/dashboard/security"), "trial": ("Five to ten members used CIMS for two weeks and said what is difficult", "/dashboard/centre/feedback"), "train": ("Each leader knows the pages of the own office", "/dashboard/help")}
KEY = "start_ticks"


def head(user: User = Depends(member)) -> User:
    if not is_head(user):
        raise HTTPException(403, "Your role does not allow this action.")
    return user


def start_list(db: Session, user: User) -> dict:
    n = lambda M, *w: db.scalar(select(func.count()).select_from(M).where(*w))  # noqa: E731
    t, R, E, P, c = now(), m.Record, m.Event, m.Paper, get_settings()
    people, contact, home = active_members(db), get_group(db, "contact"), get_group(db, "home")
    own = is_full_access(user)
    rec = lambda centre, *kinds: n(R, R.centre == centre, R.kind.in_(kinds), R.status.in_(OPEN))  # noqa: E731
    lead = [u for u in people if any(r.role.is_leadership for r in u.roles)]
    safe = sum(u.totp_enabled for u in lead)
    papers, decided = n(P), n(P, P.number > 0)
    placed = sum(bool(u.section_id and u.family_id) for u in people)

    def line(label, have, want, url, admin=False):
        """admin: only the Admin can open the page, so the President reads who must do it."""
        return {"label": label, "have": min(have, want), "want": want, "done": have >= want > 0, "url": url if own or not admin else "", "who": "Admin" if admin and not own else ""}
    news = n(m.NewsPost, m.NewsPost.is_published)
    groups = [
        ("The website", [line("Own logo", int(bool(get_group(db, "identity").logo_id)), 1, "/dashboard/admin/design", True), line("Own pictures on the homepage", len(home.image_ids or []), 3, "/dashboard/admin/design", True), line("Email, phone, address and map", sum(bool(x) for x in (contact.email, contact.phone, contact.location, contact.map_url)), 4, "/dashboard/admin/design", True),
                         line("Published articles", news, 3, "/dashboard/admin/news"), line("Leaders on the leadership page", n(m.Leader, m.Leader.is_published), 3, "/dashboard/admin/leaders"), line("Milestones of the choir history with a source", n(m.HistoryEntry, m.HistoryEntry.is_published), 3, "/dashboard/admin/history"), line("Approved numbers for visitors", n(m.PublicStat, m.PublicStat.is_public), 2, "/dashboard/public-numbers")]),
        ("The members", [line("Approved members", len(people), 10, "/dashboard/admin/members"), line("Members with a voice and a family", placed, max(len(people), 1), "/dashboard/admin/placement"), line("Voices with a leader", n(m.VocalSection, m.VocalSection.leader_id.is_not(None)), max(n(m.VocalSection), 1), "/dashboard/admin/sections"),
                         line("Families with a leader", n(m.ChoirFamily, m.ChoirFamily.leader_id.is_not(None)), max(n(m.ChoirFamily), 1), "/dashboard/admin/families"), line("Songs in the repertoire", n(m.Song), 5, "/dashboard/admin/songs")]),
        ("The programme", [line("Rehearsals in the next 30 days", n(E, E.kind == "rehearsal", E.status == "published", E.starts_at.between(t, t + timedelta(days=30))), 4, "/dashboard/planner"), line("Other activities in the next 90 days", n(E, E.kind != "rehearsal", E.status == "published", E.starts_at.between(t, t + timedelta(days=90))), 2, "/dashboard/planner")]),
        ("The institution", [line("Official documents with an approved edition", decided, max(papers, 5), "/dashboard/papers"), line("Goals of the plan", rec("strategy", "goal"), 3, "/dashboard/centre/strategy"), line("Risks that are written down", rec("risk", "risk"), 3, "/dashboard/centre/risk"), line("Finance report for the members", n(m.FinanceReport, m.FinanceReport.status == "approved"), 1, "/dashboard/transparency")]),
        ("Safety and technology", [line("Leaders with two-step sign-in", safe, max(len(lead), 1), "/dashboard/admin/security"), line("CIMS can send emails", int(c.smtp_configured), 1, "/dashboard/admin/developer", True), line("Private storage for files and copies", int(bucket.ready()), 1, "/dashboard/admin/storage", True), line("Database less than 70% full", int(space.percent(db) < space.WARN), 1, "/dashboard/admin/storage", True),
                                   line("A backup in the last 14 days", n(m.BackupJob, m.BackupJob.status == "ok", m.BackupJob.created_at > t - timedelta(days=14)), 1, "/dashboard/admin/backups", True), line("The daily work of CIMS runs", n(m.JobRun, m.JobRun.trigger == "schedule", m.JobRun.created_at > t - timedelta(hours=30)), 1, "/dashboard/admin/automation")])]
    row = db.get(m.SiteSetting, KEY)
    ticks = row.value if row else {}
    hand = [{"code": k, "label": label, "url": url, "done": k in ticks, "by": ticks.get(k, {}).get("by", ""), "on": ticks.get(k, {}).get("on")} for k, (label, url) in BY_HAND.items()]
    all_ = [x["done"] for _, xs in groups for x in xs] + [x["done"] for x in hand]
    return {"groups": [{"name": g, "items": xs} for g, xs in groups], "hand": hand, "done": sum(all_), "all": len(all_)}


@router.get("/start")
def start(user: User = Depends(head), db: Session = Depends(get_db)):
    return start_list(db, user)


class TickIn(In):
    code: str = Field(max_length=20)
    done: bool


@router.post("/start")
def tick(body: TickIn, request: Request, user: User = Depends(head), db: Session = Depends(get_db)):
    if body.code not in BY_HAND:
        raise HTTPException(422, "Choose from the list.")
    row = db.get(m.SiteSetting, KEY, with_for_update=True)
    if not row:
        row = m.SiteSetting(group=KEY, value={})
        db.add(row)
    v = {k: x for k, x in row.value.items() if k != body.code}
    if body.done:
        v[body.code] = {"by": user.full_name, "on": now().date().isoformat()}
    row.value, row.updated_by = v, user.id
    audit(db, user, "start.ticked", "system", body.code, f"{BY_HAND[body.code][0]}: {'yes' if body.done else 'no'}", request=request)
    db.commit()
    return start_list(db, user)
