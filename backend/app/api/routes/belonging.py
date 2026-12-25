"""Belonging: the first months of a new member with a companion, what the choir celebrates, and the two tools of the Family Day.
Voice and family stay two things: a family leader helps the new members of the own family, a voice leader does not decide here."""
from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, member, now, permissions_of
from ...models import User
from ...services.groups import leads
from ...services.notify import active_members, alumni_users, for_person, notify
from ...services.site import local_now
from .birthdays import birthdays_for
from .centres import find as find_record
from .centres import lead as leads_centre

router = APIRouter(prefix="/belonging", tags=["Belonging"])
W = m.WelcomePath
# CIMS sees the first four by itself. People tick the others.
SEEN = {"details": "Own details and photo are complete", "voice": "A voice is chosen", "family": "A choir family is found", "rehearsal": "Came to a first rehearsal"}
TICK = {"met": "Met the leaders and the family", "guide": "Read the guide for members", "dress": "Knows what we wear", "friends": "Has somebody to sit with", "talk": "Talk after one month: how is it going?"}
MONTHS = 6


def newcomers(db: Session) -> list[tuple[User, W | None]]:
    since = local_now(db).date() - timedelta(days=30 * MONTHS)
    paths = {w.user_id: w for w in db.scalars(select(W))}
    return [(u, paths.get(u.id)) for u in active_members(db) if u.joined_on and u.joined_on >= since and not (paths.get(u.id) and paths[u.id].finished_at)]


def row(db: Session, u: User, w: W | None, names: dict, came: set) -> dict:
    auto = {"details": bool(u.photo_id and u.phone), "voice": bool(u.section_id), "family": bool(u.family_id), "rehearsal": u.id in came}
    done = set(w.done if w else [])
    steps = [{"code": c, "label": t, "done": auto[c], "auto": True} for c, t in SEEN.items()] + [{"code": c, "label": t, "done": c in done, "auto": False} for c, t in TICK.items()]
    return {"id": u.id, "name": u.full_name, "joined_on": u.joined_on, "voice": u.section.name if u.section else "", "family": u.family.name if u.family else "", "companion_id": w.companion_id if w else None, "companion": names.get(w.companion_id, "") if w else "", "steps": steps, "progress": round(100 * sum(s["done"] for s in steps) / len(steps))}


def role(db: Session, user: User, u: User, w: W | None) -> str:
    """lead = Suivi des membres or the leader of this family, companion, me, or nothing."""
    if u.id == user.id:
        return "me"
    if "members.follow" in permissions_of(user) or u.family_id and u.family_id in {f.id for f in leads(db, user)["family"]}:
        return "lead"
    return "companion" if w and w.companion_id == user.id else ""


@router.get("")
def overview(user: User = Depends(member), db: Session = Depends(get_db)):
    can, t = permissions_of(user), now()
    A, E = m.AttendanceRecord, m.Event
    new = newcomers(db)
    names = dict(db.execute(select(User.id, User.full_name)).all())
    came = set(db.scalars(select(A.user_id).join(E, E.id == A.event_id).where(A.user_id.in_([u.id for u, _ in new]), A.status.in_(["present", "late"]), E.kind == "rehearsal"))) if new else set()
    seen = [(role(db, user, u, w), row(db, u, w, names, came)) for u, w in new]
    d = {"me": next((r for k, r in seen if k == "me"), None), "with_me": [r for k, r in seen if k == "companion"], "new": [r for k, r in seen if k == "lead"], "lead": "members.follow" in can,
         "birthdays": [{"id": b["id"], "name": b["name"], "date": b["date"], "days": b["days"]} for b in birthdays_for(db, user, 30)][:8],
         "social": [{"id": e.id, "title": e.title, "category": e.category, "starts_at": e.starts_at, "venue": e.venue} for e in db.scalars(select(E).where(E.category != "", E.status == "published", E.starts_at > t, for_person(E, user)).order_by(E.starts_at).limit(6))]}
    if d["new"]:
        d["people"] = [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else ""} for u in sorted(active_members(db), key=lambda u: u.full_name)]
    if "members.follow" in can:
        F = m.FollowUp
        marks = dict(db.execute(select(A.status, func.count()).join(E, E.id == A.event_id).where(A.status.in_(m.COUNTED), E.starts_at > t - timedelta(days=90), E.starts_at <= t).group_by(A.status)).all())
        total = sum(marks.values())
        d["follow"] = {"open": db.scalar(select(func.count()).select_from(F).where(~F.is_done, F.next_on.is_not(None))), "due": db.scalar(select(func.count()).select_from(F).where(~F.is_done, F.next_on <= local_now(db).date())), "present": round(100 * (marks.get("present", 0) + marks.get("late", 0)) / total) if total else None}
    if "care.welfare" in can:  # only the number; the requests stay in their own place
        C = m.CareRequest
        d["welfare"] = db.scalar(select(func.count()).select_from(C).where(C.kind.in_(["prayer", "welfare"]), C.status != "closed", or_(C.hidden_from.is_(None), C.hidden_from != user.id)))
    return d


class In(BaseModel):
    model_config = ConfigDict(extra="forbid")


def the_path(db: Session, uid: UUID, user: User, *allowed: str) -> tuple[User, W]:
    u = next((x for x, _ in newcomers(db) if x.id == uid), None)
    w = db.scalar(select(W).where(W.user_id == uid).with_for_update())
    if not u or role(db, user, u, w) not in allowed:
        raise HTTPException(404, "This entry was not found.")
    if not w:
        w = W(user_id=uid, done=[])
        db.add(w)
    return u, w


class CompanionIn(In):
    companion_id: UUID | None = None


@router.put("/{uid}")
def companion(uid: UUID, body: CompanionIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    u, w = the_path(db, uid, user, "lead")
    if body.companion_id and (body.companion_id == uid or body.companion_id not in {x.id for x in active_members(db)}):
        raise HTTPException(422, {"field": "companion_id", "message": "Choose another active member."})
    if body.companion_id and body.companion_id != w.companion_id:
        c = db.get(User, body.companion_id)
        notify(db, [c] if c.id != user.id else [], f"You accompany a new member: {u.full_name}"[:160], "", "/dashboard/centre/wellness")
        notify(db, [u], f"Your companion in the choir: {c.full_name}"[:160], "", "/dashboard/centre/wellness")
    w.companion_id = body.companion_id
    audit(db, user, "welcome.companion", "user", uid, u.full_name, request=request)
    db.commit()
    return overview(user, db)


class StepIn(In):
    code: str = Field(max_length=20)
    done: bool


@router.post("/{uid}/step")
def step(uid: UUID, body: StepIn, user: User = Depends(member), db: Session = Depends(get_db)):
    _, w = the_path(db, uid, user, "lead", "companion", "me")
    if body.code not in TICK:
        raise HTTPException(422, "Choose from the list.")
    w.done = [c for c in TICK if (c in w.done and c != body.code) or (c == body.code and body.done)]
    db.commit()
    return overview(user, db)


@router.post("/all-known")
def all_known(request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """For a choir that has just started with CIMS: everybody on the list already knows the choir."""
    if "members.follow" not in permissions_of(user):
        raise HTTPException(403, "Your role does not allow this action.")
    n = 0
    for u, w in newcomers(db):
        if w and w.companion_id:  # somebody accompanies this person already
            continue
        if not w:
            w = W(user_id=u.id, done=[])
            db.add(w)
        w.finished_at = now()
        n += 1
    audit(db, user, "welcome.all_known", "user", None, str(n), request=request)
    db.commit()
    return overview(user, db)


@router.post("/{uid}/finish")
def finish(uid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    u, w = the_path(db, uid, user, "lead")
    w.finished_at = now()
    audit(db, user, "welcome.finished", "user", uid, u.full_name, request=request)
    db.commit()
    return overview(user, db)


# ---------------------------------------------------------------- Family Day
class TeamsIn(In):
    count: int = Field(ge=2, le=20)


def the_day(db: Session, rid: UUID, user: User):
    r = find_record(db, "familyday", rid, user)
    if r.kind != "day" or not leads_centre(user, "familyday"):
        raise HTTPException(403, "Your role does not allow this action.")
    return r, db.get(m.Event, r.event_id)


def mix(people: list[User], count: int) -> list[list[User]]:
    """Every team gets people of every voice and of many families. The next person goes where the own voice, then the own family, is rarest."""
    teams: list[list[User]] = [[] for _ in range(count)]
    size: dict = {}
    for u in people:
        size[u.section_id] = size.get(u.section_id, 0) + 1
    for u in sorted(people, key=lambda u: (-size[u.section_id], str(u.section_id), str(u.family_id), u.full_name)):
        min(teams, key=lambda t: (sum(x.section_id == u.section_id for x in t), sum(x.family_id == u.family_id for x in t), len(t))).append(u)
    return teams


@router.post("/family-day/{rid}/teams")
def teams(rid: UUID, body: TeamsIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    r, e = the_day(db, rid, user)
    yes = set(db.scalars(select(m.EventReply.user_id).where(m.EventReply.event_id == e.id, m.EventReply.answer == "yes")))
    people = [u for u in active_members(db) if u.id in yes]
    if len(people) < body.count * 2:
        raise HTTPException(409, "Too few people have said yes. Choose fewer teams, or wait for more answers.")
    lines = []
    for n, team in enumerate(mix(people, body.count), 1):
        part = ""
        for name in (u.full_name for u in team):
            if part and len(part) + len(name) > 180:  # one cell of the table is short
                lines.append([str(n), part])
                part = ""
            part = f"{part}, {name}" if part else name
        lines.append([str(n), part])
    r.data = {**r.data, "teams": lines}
    r.version += 1
    audit(db, user, "familyday.teams", "record", r.id, f"{r.title}: {body.count}", request=request)
    db.commit()
    return {"ok": True}


@router.post("/family-day/{rid}/invite")
def invite(rid: UUID, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """Former members get one invitation. They answer in the alumni area."""
    from ...services.automation import once
    r, e = the_day(db, rid, user)
    if e.status != "published" or not (e.audience == "public" or e.kind == "reunion"):
        raise HTTPException(409, "Former members see an activity only when it is for everyone. Change this first under Manage activities.")
    who = [u for u in alumni_users(db) if u.id != user.id]
    if not who:
        raise HTTPException(409, "No former member has an account yet.")
    if not once(db, f"job:familyday:{r.id}"):
        raise HTTPException(409, "The former members were invited already.")
    notify(db, who, f"You are invited: {e.title}"[:160], "", "/dashboard/alumni")
    audit(db, user, "familyday.invited", "record", r.id, f"{r.title}: {len(who)}", request=request)
    db.commit()
    return {"invited": len(who)}
