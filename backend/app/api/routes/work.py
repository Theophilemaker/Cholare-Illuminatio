"""Committees, tasks, meetings with minutes, and the decision register."""
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, is_head, is_member, jsonable, member, now, permissions_of, require
from ...models import User
from ...services.notify import active_members, notify
from ...services.site import local_now

router = APIRouter(tags=["Committees, tasks and meetings"])


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def names(db: Session) -> dict:
    return dict(db.execute(select(User.id, User.full_name)).all())


def chaired(db: Session, user: User) -> set[UUID]:
    return set(db.scalars(select(m.Committee.id).where(m.Committee.chair_id == user.id, m.Committee.is_active))) if is_member(user) else set()


def my_committees(db: Session, user: User) -> set[UUID]:
    return set(db.scalars(select(m.CommitteeMember.committee_id).where(m.CommitteeMember.user_id == user.id)))


def manages(db: Session, user: User, permission: str, committee_id: UUID | None) -> bool:
    """A person with the permission manages everything. The chair of a committee manages that committee's work."""
    return permission in permissions_of(user) or (committee_id is not None and committee_id in chaired(db, user))


def check_people(db: Session, ids: list[UUID], field: str) -> list[User]:
    allowed = {u.id: u for u in active_members(db)}
    if any(i not in allowed for i in ids):
        raise HTTPException(422, {"field": field, "message": "Choose active members from the list."})
    return [allowed[i] for i in dict.fromkeys(ids)]


def sync(rows: list, wanted: list[UUID], make) -> set[UUID]:
    """Add and remove link rows in place. Returns the people who are new."""
    have = {r.user_id for r in rows}
    for r in [r for r in rows if r.user_id not in wanted]:
        rows.remove(r)
    new = [i for i in wanted if i not in have]
    rows.extend(make(i) for i in new)
    return set(new)


def next_number(db: Session, column, prefix: str, lock: int) -> str:
    db.execute(text("select pg_advisory_xact_lock(:n)"), {"n": lock})
    last = db.scalar(select(func.max(column)).where(column.like(f"{prefix}-%")))
    return f"{prefix}-{(int(last.rsplit('-', 1)[1]) if last else 0) + 1:04d}"


@router.get("/work/options")
def options(user: User = Depends(member), db: Session = Depends(get_db)):
    """What this person can choose from when creating work. Names only, and only for people who organise something."""
    perms, chair = permissions_of(user), chaired(db, user)
    organiser = bool({"tasks.manage", "meetings.manage", "committees.manage"} & perms or chair)
    every = bool({"tasks.manage", "meetings.manage"} & perms)
    C = m.Committee
    return {"people": [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else ""} for u in sorted(active_members(db), key=lambda u: u.full_name)] if organiser else [],
            "committees": [{"id": c.id, "name": c.name, "members": [x.user_id for x in c.members]} for c in db.scalars(select(C).where(C.is_active).order_by(C.name)) if every or c.id in chair],
            "tasks": "tasks.manage" in perms or bool(chair), "meetings": "meetings.manage" in perms or bool(chair),
            "tasks_all": "tasks.manage" in perms, "meetings_all": "meetings.manage" in perms}


# ---------------------------------------------------------------- committees
class CommitteeIn(In):
    name: str = Field(min_length=2, max_length=120)
    mandate: str = Field(default="", max_length=4000)
    chair_id: UUID | None = None
    member_ids: list[UUID] = Field(default=[], max_length=200)
    is_active: bool = True


def committee_out(c: m.Committee, n: dict, open_tasks: dict) -> dict:
    return {**jsonable(c), "chair": n.get(c.chair_id), "member_ids": [x.user_id for x in c.members], "members": sorted(n[x.user_id] for x in c.members), "open_tasks": open_tasks.get(c.id, 0)}


@router.get("/committees")
def committees(user: User = Depends(member), db: Session = Depends(get_db)):
    q = select(m.Committee).order_by(m.Committee.is_active.desc(), m.Committee.name)
    if "committees.manage" not in permissions_of(user):
        q = q.where(m.Committee.is_active, m.Committee.id.in_(my_committees(db, user)))
    T, n = m.Task, names(db)
    counts = dict(db.execute(select(T.committee_id, func.count()).where(T.status.in_(["pending", "in_progress", "under_review"])).group_by(T.committee_id)).all())
    return [committee_out(c, n, counts) for c in db.scalars(q)]


def save_committee(db: Session, c: m.Committee, body: CommitteeIn, actor: User, request: Request, new: bool) -> dict:
    taken = db.scalar(select(m.Committee.id).where(func.lower(m.Committee.name) == body.name.lower()))
    if taken and taken != c.id:
        raise HTTPException(409, {"field": "name", "message": "A committee with this name already exists."})
    ids = list(dict.fromkeys(body.member_ids + ([body.chair_id] if body.chair_id else [])))
    # People who already belong may stay even if their account is paused; only new people are checked.
    check_people(db, [i for i in ids if i not in {x.user_id for x in c.members}], "member_ids")
    c.name, c.mandate, c.chair_id, c.is_active = body.name, body.mandate, body.chair_id, body.is_active
    if new:
        db.add(c)
        db.flush()
    joined = sync(c.members, ids, lambda i: m.CommitteeMember(user_id=i))
    notify(db, [db.get(User, i) for i in joined if i != actor.id], f"You joined the committee {c.name}", c.mandate[:200], "/dashboard/committees")
    audit(db, actor, "committee.created" if new else "committee.updated", "committee", c.id, c.name, after={"chair": str(c.chair_id), "members": len(ids), "active": c.is_active}, request=request)
    db.commit()
    return committee_out(c, names(db), {})


@router.post("/committees", status_code=201)
def add_committee(body: CommitteeIn, request: Request, actor: User = Depends(require("committees.manage")), db: Session = Depends(get_db)):
    return save_committee(db, m.Committee(members=[]), body, actor, request, True)


@router.put("/committees/{cid}")
def edit_committee(cid: UUID, body: CommitteeIn, request: Request, actor: User = Depends(require("committees.manage")), db: Session = Depends(get_db)):
    c = db.get(m.Committee, cid)
    if not c:
        raise HTTPException(404, "Committee not found.")
    return save_committee(db, c, body, actor, request, False)


# ---------------------------------------------------------------- tasks
OPEN = ("pending", "in_progress", "under_review")


TaskCategory = Literal["", "music", "liturgy", "event", "members", "finance", "communication", "logistics", "documents", "other"]


class TaskIn(In):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=8000)
    priority: Literal["low", "normal", "high", "urgent"] = "normal"
    category: TaskCategory = ""
    due_on: date | None = None
    committee_id: UUID | None = None
    meeting_id: UUID | None = None
    assignee_ids: list[UUID] = Field(min_length=1, max_length=100)


def task_out(db: Session, t: m.Task, user: User, n: dict, com: dict, today: date) -> dict:
    return {**jsonable(t), "assignee_ids": [a.user_id for a in t.assignees], "assignees": sorted(n[a.user_id] for a in t.assignees), "committee": com.get(t.committee_id),
            "creator": n.get(t.created_by), "overdue": bool(t.due_on and t.due_on < today and t.status in ("pending", "in_progress")),
            "mine": any(a.user_id == user.id for a in t.assignees), "can_manage": manages(db, user, "tasks.manage", t.committee_id)}


def task_ctx(db: Session):
    return names(db), dict(db.execute(select(m.Committee.id, m.Committee.name)).all()), local_now(db).date()


@router.get("/tasks")
def tasks(view: Literal["mine", "all"] = "mine", status: str = "open", category: TaskCategory = "", q: str = "", page: int = 1, user: User = Depends(member), db: Session = Depends(get_db)):
    T, mine = m.Task, select(m.TaskAssignee.task_id).where(m.TaskAssignee.user_id == user.id)
    s = select(T)
    if view == "mine":
        s = s.where(T.id.in_(mine))
    elif "tasks.manage" not in permissions_of(user):
        s = s.where(or_(T.id.in_(mine), T.committee_id.in_(my_committees(db, user))))
    if category:
        s = s.where(T.category == category)
    n, com, today = task_ctx(db)
    if status == "open":
        s = s.where(T.status.in_(OPEN))
    elif status == "overdue":
        s = s.where(T.status.in_(["pending", "in_progress"]), T.due_on < today)
    elif status:
        s = s.where(T.status == status)
    if q:
        s = s.where(T.title.icontains(q, autoescape=True))
    total = db.scalar(select(func.count()).select_from(s.subquery()))
    rows = db.scalars(s.order_by(T.due_on.nulls_last(), T.created_at.desc()).limit(50).offset((max(page, 1) - 1) * 50))
    return {"total": total, "items": [task_out(db, t, user, n, com, today) for t in rows]}


def get_task(db: Session, tid: UUID, user: User) -> m.Task:
    t = db.get(m.Task, tid)
    if not t or not (manages(db, user, "tasks.manage", t.committee_id) or any(a.user_id == user.id for a in t.assignees) or t.committee_id in my_committees(db, user)):
        raise HTTPException(404, "Task not found.")
    return t


@router.get("/tasks/{tid}")
def task(tid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    t = get_task(db, tid, user)
    n, com, today = task_ctx(db)
    ups = db.scalars(select(m.TaskUpdate).where(m.TaskUpdate.task_id == tid).order_by(m.TaskUpdate.created_at.desc()))
    return {**task_out(db, t, user, n, com, today), "updates": [{"status": u.status, "note": u.note, "by": n.get(u.user_id, ""), "created_at": u.created_at} for u in ups]}


def save_task(db: Session, t: m.Task, body: TaskIn, actor: User, request: Request, new: bool) -> dict:
    if not manages(db, actor, "tasks.manage", body.committee_id):
        raise HTTPException(403, "You can create tasks only for a committee that you lead.")
    if body.committee_id and not db.get(m.Committee, body.committee_id):
        raise HTTPException(422, {"field": "committee_id", "message": "Choose a committee from the list."})
    if body.meeting_id and not can_run(db, actor, db.get(m.Meeting, body.meeting_id)):
        raise HTTPException(422, {"field": "meeting_id", "message": "This meeting is not available."})
    check_people(db, [i for i in body.assignee_ids if i not in {a.user_id for a in t.assignees}], "assignee_ids")
    for k in ("title", "description", "priority", "category", "due_on", "committee_id", "meeting_id"):
        setattr(t, k, getattr(body, k))
    if new:
        t.created_by, t.status = actor.id, "pending"
        db.add(t)
        db.flush()
        db.add(m.TaskUpdate(task_id=t.id, user_id=actor.id, status="pending", note="Task created"))
    added = sync(t.assignees, list(dict.fromkeys(body.assignee_ids)), lambda i: m.TaskAssignee(user_id=i))
    notify(db, [db.get(User, i) for i in added if i != actor.id], f"New task: {t.title}", f"Due {t.due_on:%d %B %Y}" if t.due_on else "", "/dashboard/tasks")
    audit(db, actor, "task.created" if new else "task.updated", "task", t.id, t.title, request=request)
    db.commit()
    return task_out(db, t, actor, *task_ctx(db))


@router.post("/tasks", status_code=201)
def add_task(body: TaskIn, request: Request, actor: User = Depends(member), db: Session = Depends(get_db)):
    return save_task(db, m.Task(assignees=[]), body, actor, request, True)


@router.put("/tasks/{tid}")
def edit_task(tid: UUID, body: TaskIn, request: Request, actor: User = Depends(member), db: Session = Depends(get_db)):
    t = get_task(db, tid, actor)
    if not manages(db, actor, "tasks.manage", t.committee_id):
        raise HTTPException(403, "Only the organiser can edit this task.")
    return save_task(db, t, body, actor, request, False)


class ProgressIn(In):
    status: Literal["pending", "in_progress", "under_review", "completed", "cancelled"]
    note: str = Field(default="", max_length=4000)


@router.post("/tasks/{tid}/progress")
def progress(tid: UUID, body: ProgressIn, request: Request, user: User = Depends(member), db: Session = Depends(get_db)):
    """The person doing the task reports progress. The organiser accepts it as completed, or sends it back."""
    t = get_task(db, tid, user)
    db.refresh(t, with_for_update={"of": m.Task})
    boss = manages(db, user, "tasks.manage", t.committee_id)
    mine = any(a.user_id == user.id for a in t.assignees)
    if not (boss or mine):
        raise HTTPException(403, "Only the people on this task can update it.")
    if not boss and (body.status in ("completed", "cancelled") or t.status in ("completed", "cancelled")):
        raise HTTPException(403, "The organiser closes the task. Choose “Ready to check” when your work is done.")
    if body.status == t.status and not body.note:
        raise HTTPException(422, {"field": "note", "message": "Write a note or choose a new status."})
    changed = body.status != t.status
    t.status, t.completed_at = body.status, (now() if body.status == "completed" else None)
    db.add(m.TaskUpdate(task_id=t.id, user_id=user.id, status=body.status, note=body.note))
    if body.status == "under_review" and changed and t.created_by and t.created_by != user.id:
        notify(db, [db.get(User, t.created_by)], f"Ready to check: {t.title}", f"From {user.full_name}", "/dashboard/tasks")
    elif boss and changed:
        words = {"completed": "Completed", "cancelled": "Cancelled", "in_progress": "Sent back", "pending": "Reopened", "under_review": "Being checked"}
        notify(db, [db.get(User, a.user_id) for a in t.assignees if a.user_id != user.id], f"{words[body.status]}: {t.title}", body.note[:200], "/dashboard/tasks")
    if changed:
        audit(db, user, "task." + body.status, "task", t.id, t.title, request=request)
    db.commit()
    return task(tid, user, db)


# ---------------------------------------------------------------- meetings
class MeetingIn(In):
    title: str = Field(min_length=2, max_length=160)
    starts_at: datetime
    venue: str = Field(default="", max_length=200)
    committee_id: UUID | None = None
    agenda: str = Field(default="", max_length=8000)
    status: Literal["planned", "held", "cancelled"] = "planned"
    people_ids: list[UUID] = Field(default=[], max_length=500)

    @field_validator("starts_at")
    @classmethod
    def zone(cls, v):
        if v.tzinfo is None:
            raise ValueError("Times need a time zone")
        return v


def can_run(db: Session, user: User, x: m.Meeting | None) -> bool:
    return bool(x) and manages(db, user, "meetings.manage", x.committee_id)


def meeting_out(db: Session, x: m.Meeting, user: User, n: dict, full: bool = False) -> dict:
    run = can_run(db, user, x)
    d = {**jsonable(x, hide=() if full else ("agenda", "minutes")), "committee": x.committee_id and db.get(m.Committee, x.committee_id).name, "can_manage": run,
         "people": sorted([{"id": p.user_id, "name": n[p.user_id], "presence": p.presence} for p in x.people], key=lambda p: p["name"]),
         "minutes_author": n.get(x.minutes_by), "approver": n.get(x.approved_by),
         "can_approve": run and "meetings.manage" in permissions_of(user) and x.minutes_status == "submitted" and x.minutes_by != user.id, "can_reopen": is_head(user)}
    if full:
        if not run and x.minutes_status != "approved":
            d["minutes"] = ""  # drafts stay with the organisers
        D, T = m.Decision, m.Task
        d["decisions"] = [decision_out(z, n) for z in db.scalars(select(D).where(D.meeting_id == x.id).order_by(D.number))] if run or x.minutes_status == "approved" else []
        com, today = dict(db.execute(select(m.Committee.id, m.Committee.name)).all()), local_now(db).date()
        d["tasks"] = [task_out(db, t, user, n, com, today) for t in db.scalars(select(T).where(T.meeting_id == x.id).order_by(T.created_at)) if run or any(a.user_id == user.id for a in t.assignees)]
    return d


@router.get("/meetings")
def meetings(when: Literal["upcoming", "past"] = "upcoming", user: User = Depends(member), db: Session = Depends(get_db)):
    M, start = m.Meeting, local_now(db).replace(hour=0, minute=0, second=0, microsecond=0)
    s = select(M).where(M.starts_at >= start).order_by(M.starts_at) if when == "upcoming" else select(M).where(M.starts_at < start).order_by(M.starts_at.desc())
    if "meetings.manage" not in permissions_of(user):
        s = s.where(or_(M.id.in_(select(m.MeetingPerson.meeting_id).where(m.MeetingPerson.user_id == user.id)), M.committee_id.in_(my_committees(db, user))))
    n = names(db)
    return [meeting_out(db, x, user, n) for x in db.scalars(s.limit(100))]


def get_meeting(db: Session, mid: UUID, user: User, run: bool = False) -> m.Meeting:
    x = db.get(m.Meeting, mid)
    boss = can_run(db, user, x)
    if not x or not (boss or any(p.user_id == user.id for p in x.people) or x.committee_id in my_committees(db, user)):
        raise HTTPException(404, "Meeting not found.")
    if run and not boss:
        raise HTTPException(403, "Only the organiser can change this meeting.")
    return x


@router.get("/meetings/{mid}")
def meeting(mid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    return meeting_out(db, get_meeting(db, mid, user), user, names(db), True)


def save_meeting(db: Session, x: m.Meeting, body: MeetingIn, actor: User, request: Request, new: bool) -> dict:
    if not manages(db, actor, "meetings.manage", body.committee_id):
        raise HTTPException(403, "You can plan meetings only for a committee that you lead.")
    if body.committee_id and not db.get(m.Committee, body.committee_id):
        raise HTTPException(422, {"field": "committee_id", "message": "Choose a committee from the list."})
    check_people(db, [i for i in body.people_ids if i not in {p.user_id for p in x.people}], "people_ids")
    moved = not new and (x.starts_at != body.starts_at or x.venue != body.venue)
    cancelled = not new and body.status == "cancelled" and x.status != "cancelled"
    for k in ("title", "starts_at", "venue", "committee_id", "agenda", "status"):
        setattr(x, k, getattr(body, k))
    if new:
        x.created_by = actor.id
        db.add(x)
        db.flush()
    added = sync(x.people, list(dict.fromkeys(body.people_ids)), lambda i: m.MeetingPerson(user_id=i, presence="invited"))
    when = x.starts_at.astimezone(local_now(db).tzinfo).strftime("%A %d %B, %H:%M")
    if x.status != "held":
        others = [db.get(User, p.user_id) for p in x.people if p.user_id != actor.id]
        if cancelled:
            notify(db, others, f"Cancelled: {x.title}", when, "/dashboard/meetings")
        elif x.status == "planned":
            notify(db, [u for u in others if moved or u.id in added], f"{'Changed' if moved else 'Meeting'}: {x.title}", f"{when}. {x.venue}", "/dashboard/meetings")
    audit(db, actor, "meeting.created" if new else "meeting.updated", "meeting", x.id, x.title, request=request)
    db.commit()
    return meeting_out(db, x, actor, names(db), True)


@router.post("/meetings", status_code=201)
def add_meeting(body: MeetingIn, request: Request, actor: User = Depends(member), db: Session = Depends(get_db)):
    return save_meeting(db, m.Meeting(people=[]), body, actor, request, True)


@router.put("/meetings/{mid}")
def edit_meeting(mid: UUID, body: MeetingIn, request: Request, actor: User = Depends(member), db: Session = Depends(get_db)):
    return save_meeting(db, get_meeting(db, mid, actor, True), body, actor, request, False)


class MinutesIn(In):
    minutes: str = Field(max_length=60000)
    presence: dict[UUID, Literal["invited", "present", "absent", "excused"]] = {}
    submit: bool = False


@router.put("/meetings/{mid}/minutes")
def save_minutes(mid: UUID, body: MinutesIn, request: Request, actor: User = Depends(member), db: Session = Depends(get_db)):
    x = get_meeting(db, mid, actor, True)
    db.refresh(x, with_for_update={"of": m.Meeting})
    if x.minutes_status == "approved":
        raise HTTPException(409, "These minutes are approved and locked.")
    if body.submit and not body.minutes:
        raise HTTPException(422, {"field": "minutes", "message": "Write the minutes first."})
    x.minutes, x.minutes_by, x.minutes_status = body.minutes, actor.id, "submitted" if body.submit else "draft"
    for p in x.people:
        p.presence = body.presence.get(p.user_id, p.presence)
    if body.submit:
        x.status = "held"
        from ...services.notify import users_with
        notify(db, [u for u in users_with(db, "meetings.manage") if u.id != actor.id], f"Minutes to approve: {x.title}", f"Written by {actor.full_name}", "/dashboard/meetings")
        audit(db, actor, "minutes.submitted", "meeting", x.id, x.title, request=request)
    db.commit()
    return meeting_out(db, x, actor, names(db), True)


class ApproveIn(In):
    decision: Literal["approve", "return", "reopen"]
    note: str = Field(default="", max_length=500)


@router.post("/meetings/{mid}/minutes/decision")
def decide_minutes(mid: UUID, body: ApproveIn, request: Request, actor: User = Depends(require("meetings.manage")), db: Session = Depends(get_db)):
    x = get_meeting(db, mid, actor, True)
    db.refresh(x, with_for_update={"of": m.Meeting})
    if body.decision == "reopen":
        if not is_head(actor) or x.minutes_status != "approved":
            raise HTTPException(403, "Only an Admin or the President can reopen approved minutes.")
        if not body.note:
            raise HTTPException(422, {"field": "note", "message": "Write a short reason."})
    elif x.minutes_status != "submitted":
        raise HTTPException(409, "These minutes are not waiting for approval.")
    elif body.decision == "approve" and x.minutes_by == actor.id:
        raise HTTPException(403, "Another leader must approve the minutes that you wrote.")
    ok = body.decision == "approve"
    x.minutes_status, x.approved_by, x.approved_at = ("approved", actor.id, now()) if ok else ("draft", None, None)
    if ok:
        notify(db, [db.get(User, p.user_id) for p in x.people if p.user_id != actor.id], f"Minutes approved: {x.title}", "", "/dashboard/meetings")
    elif x.minutes_by and x.minutes_by != actor.id:
        notify(db, [db.get(User, x.minutes_by)], f"Minutes returned: {x.title}", body.note, "/dashboard/meetings")
    audit(db, actor, f"minutes.{ {'approve': 'approved', 'return': 'returned', 'reopen': 'reopened'}[body.decision] }", "meeting", x.id, f"{x.title}. {body.note}".rstrip(". "), request=request)
    db.commit()
    return meeting_out(db, x, actor, names(db), True)


# ---------------------------------------------------------------- decisions
class DecisionIn(In):
    title: str = Field(min_length=2, max_length=200)
    detail: str = Field(default="", max_length=4000)
    decided_on: date
    meeting_id: UUID | None = None
    responsible_id: UUID | None = None
    status: Literal["open", "in_progress", "done", "withdrawn"] = "open"


def decision_out(d: m.Decision, n: dict) -> dict:
    return {**jsonable(d), "responsible": n.get(d.responsible_id)}


@router.get("/decisions")
def decisions(status: str = "", q: str = "", _: User = Depends(require("meetings.manage")), db: Session = Depends(get_db)):
    D, n = m.Decision, names(db)
    s = select(D)
    if status:
        s = s.where(D.status == status)
    if q:
        s = s.where(or_(D.title.icontains(q, autoescape=True), D.number.icontains(q, autoescape=True)))
    return [decision_out(d, n) for d in db.scalars(s.order_by(D.number.desc()).limit(200))]


def save_decision(db: Session, d: m.Decision, body: DecisionIn, actor: User, request: Request, new: bool) -> dict:
    if body.meeting_id:
        get_meeting(db, body.meeting_id, actor, True)
    elif "meetings.manage" not in permissions_of(actor):
        raise HTTPException(403, "Record the decision inside a meeting that you lead.")
    if body.responsible_id and body.responsible_id != d.responsible_id:
        check_people(db, [body.responsible_id], "responsible_id")
    before = None if new else jsonable(d)
    for k, v in body.model_dump().items():
        setattr(d, k, v)
    if new:
        d.number = next_number(db, m.Decision.number, f"D-{body.decided_on.year}", 4208)
        db.add(d)
        db.flush()
    if d.responsible_id and d.responsible_id != actor.id and (new or before["responsible_id"] != str(d.responsible_id)):
        notify(db, [db.get(User, d.responsible_id)], f"You are responsible for decision {d.number}", d.title, "/dashboard/meetings")
    db.flush()
    audit(db, actor, "decision.recorded" if new else "decision.updated", "decision", d.id, f"{d.number}: {d.title}", before=before, after=jsonable(d), request=request)
    db.commit()
    return decision_out(d, names(db))


@router.post("/decisions", status_code=201)
def add_decision(body: DecisionIn, request: Request, actor: User = Depends(member), db: Session = Depends(get_db)):
    return save_decision(db, m.Decision(), body, actor, request, True)


@router.put("/decisions/{did}")
def edit_decision(did: UUID, body: DecisionIn, request: Request, actor: User = Depends(member), db: Session = Depends(get_db)):
    d = db.get(m.Decision, did)
    if not d or not ("meetings.manage" in permissions_of(actor) or (d.meeting_id and can_run(db, actor, db.get(m.Meeting, d.meeting_id)))):
        raise HTTPException(404, "Decision not found.")
    return save_decision(db, d, body, actor, request, False)
