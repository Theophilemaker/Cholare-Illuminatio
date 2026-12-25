"""The alumni area: own details, directory, reunions, opportunities, mentorship, support records and the coordinator's report.
A former member never gets the rights of an active member, and nobody's email or phone is shown without their choice."""
import re
from datetime import date, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, current_user, is_full_access, is_member, jsonable, now, permissions_of, rate_limit, require
from ...core.security import hash_password
from ...models import User
from ...schemas import Url
from ...services.accounts import end_sessions, give_role
from ...services.notify import active_members, alumni_users, is_alum, notify, users_with
from ...services.site import local_now
from ...services.table import csv_file
from .people import find, guard_target, temporary_password
from .site import visible_news

router = APIRouter(tags=["Alumni"])
A, O, M, C = m.AlumniProfile, m.Opportunity, m.Mentorship, m.Contribution
CAN = require("alumni.manage")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def alum(user: User = Depends(current_user)) -> User:
    if not is_alum(user):
        raise HTTPException(403, "This area is for former members with an alumni account.")
    return user


def choir(user: User = Depends(current_user)) -> User:
    if not (is_alum(user) or is_member(user)):
        raise HTTPException(403, "This area opens when your membership is approved.")
    return user


def names(db: Session) -> dict:
    return dict(db.execute(select(User.id, User.full_name)).all())


def own(db: Session, user: User) -> A:
    p = db.scalar(select(A).where(A.user_id == user.id))
    if not p and user.email_verified_at and (p := db.scalar(select(A).where(A.user_id.is_(None), A.status == "approved", func.lower(A.email) == user.email).order_by(A.created_at.desc()).limit(1))):
        p.user_id = user.id  # the same confirmed address registered on the website earlier
        db.commit()
    if not p:  # an account that got the role in "Staff accounts" has no record yet
        p = A(user_id=user.id, email=user.email, full_name=user.full_name, phone=user.phone, voice_family=user.section.name if user.section else "", status="approved")
        db.add(p)
        db.commit()
    return p


MINE = ("full_name", "email", "phone", "years_active", "voice_family", "occupation", "location", "story", "offers_mentorship", "mentor_topics", "mentor_skills", "mentor_places", "consent_directory", "share_contact", "status")


# ---------------------------------------------------------------- the area of a former member
@router.get("/alumni/home")
def home(user: User = Depends(alum), db: Session = Depends(get_db)):
    p, E, today = own(db, user), m.Event, local_now(db).date()
    replies = dict(db.execute(select(m.EventReply.event_id, m.EventReply.answer).where(m.EventReply.user_id == user.id)).all())
    return {"profile": {k: getattr(p, k) for k in MINE},
            "events": [{"id": e.id, "title": e.title, "starts_at": e.starts_at, "venue": e.venue, "summary": e.summary, "kind": e.kind, "answer": replies.get(e.id, "")} for e in
                       db.scalars(select(E).where(E.status == "published", E.starts_at > now(), or_(E.kind == "reunion", E.audience == "public")).order_by(E.starts_at).limit(10))],
            "legacy": [{"id": r.id, "title": r.title, "about": r.data.get("about", ""), "type": r.data.get("type", ""), "kind": r.kind} for r in db.scalars(select(m.Record).where(m.Record.centre == "legacy", m.Record.is_public, m.Record.status.in_(["approved", "running", "done"])).order_by(m.Record.updated_at.desc()).limit(6))],
            "news": [{"title": n.title, "summary": n.summary, "slug": n.slug} for n in db.scalars(visible_news(db, alumni=True).where(m.NewsPost.kind != "story").limit(5))],
            "contributions": [{"kind": c.kind, "description": c.description, "given_on": c.given_on} for c in db.scalars(select(C).where(C.alumni_id == p.id).order_by(C.given_on.desc()))],
            "opportunities": db.scalar(select(func.count()).select_from(O).where(O.status == "approved", or_(O.closes_on.is_(None), O.closes_on >= today))),
            "mentoring": db.scalar(select(func.count()).select_from(M).where(M.mentor_id == user.id, M.status.in_(["proposed", "active"])))}


Topic = Literal["studies", "career", "music", "faith", "business", "technology", "leadership", "personal", "skills", "other"]


class OwnIn(Strict):
    phone: str = Field(default="", max_length=30, pattern=r"^(|\+?[0-9 ()\-]{7,30})$")
    years_active: str = Field(default="", max_length=40)
    voice_family: str = Field(default="", max_length=30)
    occupation: str = Field(default="", max_length=160)
    location: str = Field(default="", max_length=120)
    story: str = Field(default="", max_length=4000)
    offers_mentorship: bool = False
    mentor_topics: list[Topic] = Field(default=[], max_length=10)
    mentor_skills: str = Field(default="", max_length=500)
    mentor_places: int = Field(default=2, ge=1, le=10)
    consent_directory: bool = False
    share_contact: bool = False


@router.put("/alumni/profile")
def save_own(body: OwnIn, user: User = Depends(alum), db: Session = Depends(get_db)):
    """What the public can read is checked again when it changes. Hiding something works at once."""
    p = own(db, user)
    public = ("years_active", "voice_family", "occupation", "location", "story")
    changed = any(getattr(p, k) != getattr(body, k) for k in public)
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    if changed and p.consent_directory and p.status == "approved":
        p.status = "pending"
        notify(db, [u for u in users_with(db, "alumni.manage") if u.id != user.id], "Alumni details to check", p.full_name, "/dashboard/admin/alumni")
    db.commit()
    return {k: getattr(p, k) for k in MINE}


@router.get("/alumni/directory")
def directory(q: str = "", mentors: bool = False, _: User = Depends(alum), db: Session = Depends(get_db)):
    s = select(A).where(A.status == "approved", A.consent_directory)
    if q:
        s = s.where(or_(*[c.icontains(q, autoescape=True) for c in (A.full_name, A.occupation, A.location, A.years_active, A.voice_family)]))
    if mentors:
        s = s.where(A.offers_mentorship)
    return [{**{k: getattr(p, k) for k in ("full_name", "years_active", "voice_family", "occupation", "location", "story", "offers_mentorship")},
             **({"email": p.email, "phone": p.phone} if p.share_contact else {})} for p in db.scalars(s.order_by(A.full_name).limit(300))]


class ReplyIn(Strict):
    answer: Literal["yes", "no", "maybe"]


@router.put("/alumni/events/{eid}/reply")
def reply(eid: UUID, body: ReplyIn, user: User = Depends(alum), db: Session = Depends(get_db)):
    e = db.get(m.Event, eid)
    if not e or e.status != "published" or not (e.kind == "reunion" or e.audience == "public"):
        raise HTTPException(404, "This event is not available.")
    if e.starts_at <= now():
        raise HTTPException(409, "This activity has already started.")
    r = db.get(m.EventReply, (eid, user.id)) or m.EventReply(event_id=eid, user_id=user.id)
    r.answer = body.answer
    db.add(r)
    db.commit()
    return {"answer": r.answer}


# ---------------------------------------------------------------- opportunities
class OpportunityIn(Strict):
    kind: Literal["job", "training", "scholarship", "other"] = "job"
    title: str = Field(min_length=3, max_length=160)
    organisation: str = Field(default="", max_length=160)
    description: str = Field(default="", max_length=4000)
    url: Url = ""
    closes_on: date | None = None


@router.get("/opportunities")
def opportunities(user: User = Depends(choir), db: Session = Depends(get_db)):
    boss, n, today = "alumni.manage" in permissions_of(user), names(db), local_now(db).date()
    s = select(O).order_by(O.closes_on.nulls_last(), O.created_at.desc()).limit(200)
    if not boss:
        s = s.where(or_(O.created_by == user.id, (O.status == "approved") & or_(O.closes_on.is_(None), O.closes_on >= today)))
    return {"can_manage": boss, "items": [{**jsonable(o, hide=("created_by", "updated_at")), "by": n.get(o.created_by, ""), "mine": o.created_by == user.id, "over": bool(o.closes_on and o.closes_on < today)} for o in db.scalars(s)]}


@router.post("/opportunities", status_code=201)
def offer(body: OpportunityIn, request: Request, user: User = Depends(choir), db: Session = Depends(get_db)):
    rate_limit(db, f"opportunity:{user.id}", 10, 86400)
    if body.closes_on and body.closes_on < local_now(db).date():
        raise HTTPException(422, {"field": "closes_on", "message": "Choose a day from today on."})
    boss = "alumni.manage" in permissions_of(user)
    o = O(**body.model_dump(), created_by=user.id, status="approved" if boss else "pending")
    db.add(o)
    db.flush()
    if not boss:
        notify(db, users_with(db, "alumni.manage"), f"Opportunity to check: {o.title}", f"From {user.full_name}", "/dashboard/opportunities")
    audit(db, user, "opportunity.created", "opportunity", o.id, o.title, request=request)
    db.commit()
    return {"id": o.id, "status": o.status}


class StatusIn(Strict):
    status: Literal["approved", "closed", "deleted"]


@router.post("/opportunities/{oid}")
def decide_opportunity(oid: UUID, body: StatusIn, request: Request, user: User = Depends(choir), db: Session = Depends(get_db)):
    o, boss = db.get(O, oid), "alumni.manage" in permissions_of(user)
    if not o or not (boss or o.created_by == user.id):
        raise HTTPException(404, "This record no longer exists.")
    if body.status == "approved" and not boss:
        raise HTTPException(403, "Your role does not allow this action.")
    if body.status == "deleted":
        db.delete(o)
    else:
        if body.status == "approved" and o.status == "pending" and o.created_by and o.created_by != user.id:
            notify(db, [db.get(User, o.created_by)], f"Your opportunity is published: {o.title}", "", "/dashboard/opportunities")
        o.status = body.status
    audit(db, user, f"opportunity.{body.status}", "opportunity", oid, o.title, request=request)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- mentorship
def mentors(db: Session) -> list[tuple[User, A]]:
    return [(u, p) for u, p in db.execute(select(User, A).join(A, A.user_id == User.id).where(A.offers_mentorship, A.status == "approved", User.account_status == "active").order_by(User.full_name)) if is_alum(u)]


def guiding(db: Session) -> dict:
    """How many members each mentor guides, or was asked to guide."""
    return dict(db.execute(select(M.mentor_id, func.count()).where(M.status.in_(["active", "proposed"]), M.mentor_id.is_not(None)).group_by(M.mentor_id)).all())


COMMON_WORDS = {"about", "after", "again", "their", "there", "these", "would", "which", "learn", "better", "please", "think", "want", "with", "that", "this", "have", "from", "help", "your", "what", "when", "work", "like", "more", "need", "make"}


def words_of(text: str) -> set[str]:
    return {w for w in re.findall(r"[^\W\d_]{4,}", text.lower()) if w not in COMMON_WORDS}


def contact(u: User | None) -> dict | None:
    return {"name": u.full_name, "email": u.email, "phone": u.phone} if u else None


@router.get("/mentorship")
def mentorship(user: User = Depends(choir), db: Session = Depends(get_db)):
    n, boss, busy = names(db), "alumni.manage" in permissions_of(user), guiding(db)
    base = lambda x: jsonable(x, hide=("mentee_id", "mentor_id", "wished_id", "updated_at"))  # noqa: E731
    # Email and phone appear only after the mentor has agreed.
    person = lambda x, uid: contact(db.get(User, uid)) if x.status == "active" and uid else None
    order = lambda s: s.order_by(M.created_at.desc()).limit(200)
    d = {"member": is_member(user),
         "mentors": [{"id": u.id, "name": u.full_name, "occupation": p.occupation, "location": p.location, "topics": p.mentor_topics, "skills": p.mentor_skills, "free": max(0, p.mentor_places - busy.get(u.id, 0))} for u, p in mentors(db)],
         "mine": [{**base(x), "mentor": n.get(x.mentor_id) if x.status in ("active", "ended") else None, "contact": person(x, x.mentor_id)} for x in db.scalars(order(select(M).where(M.mentee_id == user.id)))],
         "mentoring": [{**base(x), "mentee": n.get(x.mentee_id), "contact": person(x, x.mentee_id)} for x in db.scalars(order(select(M).where(M.mentor_id == user.id, M.status.in_(["proposed", "active", "ended"]))))]}
    if boss:
        d["all"] = [{**base(x), "mentee": n.get(x.mentee_id, ""), "mentor": n.get(x.mentor_id, ""), "wished": n.get(x.wished_id, ""), "wished_id": x.wished_id} for x in db.scalars(order(select(M)))]
    return d


class AskIn(Strict):
    topic: Topic
    goal: str = Field(min_length=10, max_length=2000)
    wished_id: UUID | None = None


@router.post("/mentorship", status_code=201)
def ask(body: AskIn, user: User = Depends(choir), db: Session = Depends(get_db)):
    if not is_member(user):
        raise HTTPException(403, "Only active members can ask for a mentor.")
    if db.scalar(select(func.count()).select_from(M).where(M.mentee_id == user.id, M.status.in_(["requested", "proposed"]))):
        raise HTTPException(409, "You already have a request that waits for an answer.")
    if body.wished_id and body.wished_id not in {u.id for u, _ in mentors(db)}:
        raise HTTPException(422, {"field": "wished_id", "message": "Choose a mentor from the list."})
    rate_limit(db, f"mentor:{user.id}", 5, 86400)
    db.add(M(mentee_id=user.id, **body.model_dump()))
    notify(db, [u for u in users_with(db, "alumni.manage") if u.id != user.id], "New mentorship request", f"From {user.full_name}", "/dashboard/mentorship")
    db.commit()
    return {"ok": True}


@router.get("/mentorship/{mid}/matches")
def matches(mid: UUID, _: User = Depends(CAN), db: Session = Depends(get_db)):
    """Who may fit, with the reasons. Simple rules count: the topic, the same words, a free place, the wish of the member. The coordinator decides."""
    x = db.get(M, mid)
    if not x:
        raise HTTPException(404, "This request is not available.")
    busy, goal, out = guiding(db), words_of(x.goal), []
    for u, p in mentors(db):
        if u.id == x.mentee_id:
            continue
        same = sorted(goal & words_of(f"{p.mentor_skills} {p.occupation}"))[:5]
        free = p.mentor_places - busy.get(u.id, 0) + (x.mentor_id == u.id)
        fits = x.topic in p.mentor_topics
        out.append({"id": u.id, "name": u.full_name, "occupation": p.occupation, "skills": p.mentor_skills, "topic": fits, "words": same, "free": max(0, free), "wished": x.wished_id == u.id,
                    "points": (4 if fits else 0) + min(3, len(same)) + (3 if x.wished_id == u.id else 0) - (5 if free <= 0 else 0)})
    return sorted(out, key=lambda r: (-r["points"], r["name"]))


class StepIn(Strict):
    action: Literal["propose", "decline", "accept", "refuse", "end", "cancel"]
    mentor_id: UUID | None = None
    note: str = Field(default="", max_length=500)


@router.post("/mentorship/{mid}")
def step(mid: UUID, body: StepIn, request: Request, user: User = Depends(choir), db: Session = Depends(get_db)):
    x = db.scalar(select(M).where(M.id == mid).with_for_update())
    boss = "alumni.manage" in permissions_of(user)
    if not x or not (boss or user.id in (x.mentee_id, x.mentor_id)):
        raise HTTPException(404, "This request is not available.")
    a, url, today = body.action, "/dashboard/mentorship", local_now(db).date()
    allowed = {"propose": boss and x.status in ("requested", "proposed"), "decline": boss and x.status in ("requested", "proposed"), "accept": user.id == x.mentor_id and x.status == "proposed", "refuse": user.id == x.mentor_id and x.status == "proposed",
               "cancel": user.id == x.mentee_id and x.status in ("requested", "proposed"), "end": x.status == "active"}
    if not allowed[a]:
        raise HTTPException(409, "This was already decided. Refresh the page.")
    mentee, managers = db.get(User, x.mentee_id), [u for u in users_with(db, "alumni.manage") if u.id != user.id]
    if a == "propose":
        who = next((u for u, _ in mentors(db) if u.id == body.mentor_id), None)
        if not who or who.id == x.mentee_id:
            raise HTTPException(422, {"field": "mentor_id", "message": "Choose a mentor from the list."})
        x.mentor_id, x.status, x.note = who.id, "proposed", body.note
        notify(db, [who], "A member would like you as mentor", body.note, url)
    elif a == "decline":
        x.status, x.note = "declined", body.note
        notify(db, [mentee], "Your mentorship request was not accepted", body.note, url)
    elif a == "accept":
        x.status, x.started_on = "active", today
        notify(db, [mentee], f"You have a mentor: {user.full_name}", "", url)
    elif a == "refuse":  # back to the coordinator, who can ask somebody else
        x.status, x.mentor_id, x.note = "requested", None, body.note
        notify(db, managers, "A mentor could not accept", f"From {user.full_name}", url)
    elif a == "cancel":
        x.status = "cancelled"
    else:
        x.status, x.ended_on, x.note = "ended", today, body.note
        notify(db, [db.get(User, i) for i in {x.mentee_id, x.mentor_id} - {user.id, None}], "A mentorship has ended", "", url)
    audit(db, user, f"mentorship.{x.status}", "mentorship", mid, mentee.full_name, request=request)
    db.commit()
    return {"status": x.status}


class StarsIn(Strict):
    stars: int = Field(ge=1, le=5)
    text: str = Field(default="", max_length=1000)


@router.post("/mentorship/{mid}/feedback")
def mentorship_feedback(mid: UUID, body: StarsIn, user: User = Depends(choir), db: Session = Depends(get_db)):
    """After the end, both people may say how it was. The other person and the coordinator read it."""
    x = db.scalar(select(M).where(M.id == mid).with_for_update())
    if not x or user.id not in (x.mentee_id, x.mentor_id):
        raise HTTPException(404, "This request is not available.")
    if x.status != "ended":
        raise HTTPException(409, "You can write this after the mentorship has ended.")
    side = "mentee" if user.id == x.mentee_id else "mentor"
    first = side not in x.feedback
    x.feedback = {**x.feedback, side: body.model_dump()}
    if first:
        notify(db, [db.get(User, i) for i in {x.mentee_id, x.mentor_id} - {user.id, None}], "You have feedback on your mentorship", "", "/dashboard/mentorship")
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- the coordinator
@router.post("/admin/alumni/{aid}/account")
def open_account(aid: UUID, request: Request, actor: User = Depends(CAN), db: Session = Depends(get_db)):
    """Gives a checked record its own sign-in. The account can open the alumni area only."""
    p = db.scalar(select(A).where(A.id == aid).with_for_update())
    if not p or p.status != "approved":
        raise HTTPException(409, "Approve this record first.")
    if p.user_id:
        raise HTTPException(409, "This record already has an account.")
    email, pw = p.email.lower(), None
    u = db.scalar(select(User).where(User.email == email))
    if u:
        guard_target(actor, u)
        if not u.email_verified_at:
            raise HTTPException(409, "This person has not confirmed their email address yet.")
        if db.scalar(select(A.id).where(A.user_id == u.id)):
            raise HTTPException(409, "This account already belongs to another alumni record.")
        if not is_member(u):
            u.membership_status = "approved"
            give_role(db, u, "alumni")
    else:
        pw = temporary_password()
        u = User(email=email, full_name=p.full_name, phone=p.phone, password_hash=hash_password(pw), must_change_password=True, email_verified_at=now(), membership_status="approved", profile=m.MemberProfile())
        db.add(u)
        db.flush()
        give_role(db, u, "alumni")
    p.user_id = u.id
    audit(db, actor, "account.created", "alumni", p.id, p.full_name, request=request)
    db.commit()
    return {"email": u.email, "temporary_password": pw}


@router.post("/admin/members/{uid}/to-alumni")
def to_alumni(uid: UUID, request: Request, actor: User = Depends(require("members.manage", "alumni.manage")), db: Session = Depends(get_db)):
    """The person leaves the choir but stays connected. All other roles end now; the history stays."""
    u = find(db, uid)
    guard_target(actor, u)
    if u.id == actor.id:
        raise HTTPException(403, "Another leader must do this for you.")
    if not is_member(u):
        raise HTTPException(409, "This person is not an active member.")
    if is_full_access(u) or any(r.role_code not in ("member", "alumni") for r in u.roles):
        raise HTTPException(409, "This person still has a leadership role. Remove it under Staff accounts first.")
    lent = db.scalar(select(func.count()).select_from(m.InventoryLoan).where(m.InventoryLoan.user_id == uid, m.InventoryLoan.status == "out"))
    if lent:
        raise HTTPException(409, "This person still has things of the choir. Record their return in the inventory first.")
    u.roles = [r for r in u.roles if r.role_code == "alumni"]
    give_role(db, u, "alumni")
    start, end = u.joined_on.year if u.joined_on else None, local_now(db).year
    if not db.scalar(select(A.id).where(A.user_id == uid)):
        db.add(A(user_id=uid, email=u.email, full_name=u.full_name, phone=u.phone, years_active=f"{start}–{end}" if start and start != end else str(end), voice_family=u.section.name if u.section else "", status="approved"))
    u.family_id = u.section_id = None
    db.add(m.MembershipEvent(user_id=uid, actor_id=actor.id, from_status="approved", to_status="approved", note="Moved to alumni"))
    end_sessions(db, uid)
    notify(db, [u], "Welcome to the alumni of the choir", "", "/dashboard/alumni")
    audit(db, actor, "member.alumni", "user", uid, u.full_name, request=request)
    db.commit()
    return {"ok": True}


class ContributionIn(Strict):
    alumni_id: UUID
    kind: Literal["time", "skills", "equipment", "transport", "money", "other"]
    description: str = Field(min_length=3, max_length=300)
    given_on: date


@router.get("/admin/alumni-report")
def report(_: User = Depends(CAN), db: Session = Depends(get_db)):
    people = {p.id: p for p in db.scalars(select(A).where(A.status != "rejected"))}
    ok = [p for p in people.values() if p.status == "approved"]
    today = local_now(db).date()
    since = today - timedelta(days=365)
    users = alumni_users(db)
    group = lambda model, col: dict(db.execute(select(col, func.count()).select_from(model).group_by(col)).all())
    return {"numbers": {"approved": len(ok), "accounts": sum(1 for p in ok if p.user_id), "listed": sum(1 for p in ok if p.consent_directory), "mentors": sum(1 for p in ok if p.offers_mentorship),
                        "signed_in": sum(1 for u in users if u.last_login_at and u.last_login_at.date() >= since),
                        "mentorships": db.scalar(select(func.count()).select_from(M).where(M.status == "active")), "contributions": db.scalar(select(func.count()).select_from(C).where(C.given_on >= since))},
            "mentorship": group(M, M.status), "support": group(C, C.kind),
            "people": [{"id": p.id, "name": p.full_name} for p in sorted(ok, key=lambda p: p.full_name)],
            "without_account": [{"id": p.id, "name": p.full_name, "email": p.email} for p in sorted(ok, key=lambda p: p.full_name) if not p.user_id],
            "contributions": [{**jsonable(c, hide=("created_by", "created_at", "updated_at")), "name": people[c.alumni_id].full_name} for c in db.scalars(select(C).order_by(C.given_on.desc()).limit(300)) if c.alumni_id in people]}


@router.post("/admin/contributions", status_code=201)
def thank(body: ContributionIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    p = db.get(A, body.alumni_id)
    if not p or p.status != "approved":
        raise HTTPException(422, {"field": "alumni_id", "message": "Choose a person from the list."})
    if body.given_on > local_now(db).date():
        raise HTTPException(422, {"field": "given_on", "message": "The date cannot be in the future."})
    db.add(C(**body.model_dump(), created_by=user.id))
    if p.user_id:
        notify(db, [db.get(User, p.user_id)], "The choir thanks you for your support", body.description, "/dashboard/alumni")
    audit(db, user, "contribution.recorded", "alumni", p.id, f"{p.full_name}: {body.description}", request=request)
    db.commit()
    return {"ok": True}


@router.delete("/admin/contributions/{cid}")
def forget(cid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    c = db.get(C, cid)
    if c:
        audit(db, user, "contribution.deleted", "alumni", c.alumni_id, c.description, request=request)
        db.delete(c)
        db.commit()
    return {"ok": True}


@router.get("/admin/alumni.csv")
def export(request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(A).order_by(A.full_name)))
    audit(db, user, "report.exported", "report", "alumni", f"alumni: {len(rows)} rows", request=request)
    db.commit()
    return csv_file("cims-alumni", ["Name", "Email", "Phone", "Years", "Family", "Work", "Place", "Mentor", "Listed in public", "Status", "Account"],
                    [[p.full_name, p.email, p.phone, p.years_active, p.voice_family, p.occupation, p.location, "yes" if p.offers_mentorship else "no", "yes" if p.consent_directory else "no", p.status, "yes" if p.user_id else "no"] for p in rows])
