"""Birthday celebrations: privacy first, templates only, and never twice for the same person and year."""
import calendar
import hmac
import random
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, current_user, is_member, jsonable, member, now, permissions_of, require
from ...models import User
from ...services.emailer import send
from ...services.localize import in_language
from ...services.notify import active_members, notify
from ...services.site import get_group, local_now
from ...services.texts import say

from .care import forget_old
from .inventory import due_loans
from .polls import not_answered

router = APIRouter(tags=["Birthdays"])


def celebrated_on(dob: date, year: int, policy: str) -> date:
    if (dob.month, dob.day) == (2, 29) and not calendar.isleap(year):
        return date(year, 2, 28) if policy == "feb28" else date(year, 3, 1)
    return date(year, dob.month, dob.day)


def next_birthday(dob: date, today: date, policy: str) -> date:
    d = celebrated_on(dob, today.year, policy)
    return d if d >= today else celebrated_on(dob, today.year + 1, policy)


def birthdays_for(db: Session, viewer: User, days: int) -> list[dict]:
    """What this viewer may see. 'Private' birthdays are shown to nobody, leaders included."""
    allowed = {"choir"} | ({"leadership"} if "birthdays.manage" in permissions_of(viewer) else set())
    cfg, today = get_group(db, "system"), local_now(db).date()
    out = []
    for u in active_members(db):
        p = u.profile
        if not p or not p.date_of_birth or (p.birthday_visibility not in allowed and u.id != viewer.id):
            continue
        d = next_birthday(p.date_of_birth, today, cfg.leap_day_policy)
        if (d - today).days <= days:
            out.append({"name": u.full_name, "photo_id": u.photo_id, "date": d, "days": (d - today).days, "me": u.id == viewer.id,
                        "turns": d.year - p.date_of_birth.year if p.show_birth_year else None, "visibility": p.birthday_visibility})
    return sorted(out, key=lambda x: (x["days"], x["name"]))


def run_birthdays(db: Session) -> dict:
    cfg, ident, today = get_group(db, "system"), get_group(db, "identity"), local_now(db).date()
    if not cfg.birthdays_enabled:
        return {"skipped": "Birthdays are turned off"}
    templates = [t.body for t in db.scalars(select(m.GreetingTemplate).where(m.GreetingTemplate.is_active))] or \
        ["Happy birthday, {name}! Chorale Illuminatio celebrates you today."]
    people = active_members(db)
    done = emailed = announced = 0
    for u in people:
        p = u.profile
        if not p or not p.date_of_birth or celebrated_on(p.date_of_birth, today.year, cfg.leap_day_policy) != today:
            continue
        name = p.preferred_name or u.full_name.split(" ")[0]
        greeting = in_language(db, random.choice(templates), u.language).replace("{name}", name)
        public = p.birthday_visibility == "choir"
        # The unique (user, year) rule decides who goes on: a repeated or parallel run inserts nothing and stops here.
        new = db.execute(insert(m.BirthdayCelebration).values(user_id=u.id, year=today.year, greeting=greeting, announced=public)
                         .on_conflict_do_nothing().returning(m.BirthdayCelebration.id)).scalar()
        if not new:
            db.rollback()
            continue
        notify(db, [u], f"Happy birthday, {name}!", greeting, "/dashboard/birthdays")
        if public:
            announced += notify(db, [x for x in people if x.id != u.id], f"Today is {u.full_name}'s birthday", "Celebrate with us!", "/dashboard/birthdays")
        db.commit()
        done += 1
        if cfg.birthday_emails and send(db, u.email, "birthday", say(u.language, "birthday", name=name), [greeting, ident.motto]) == "accepted":
            emailed += 1
    return {"celebrated": done, "emails_accepted": emailed, "choir_notices": announced}


def once(db: Session, key: str) -> bool:
    """True only the first time a key is seen, so a repeated run never sends the same reminder twice."""
    return bool(db.execute(insert(m.RateLimit).values(key=key, window_start=now(), count=1).on_conflict_do_nothing().returning(m.RateLimit.key)).scalar())


def remind_tasks(db: Session) -> int:
    today, sent = local_now(db).date(), 0
    for t in db.scalars(select(m.Task).where(m.Task.status.in_(["pending", "in_progress"]), m.Task.due_on.in_([today + timedelta(days=1), today - timedelta(days=1)]))):
        late = t.due_on < today
        if once(db, f"job:task:{t.id}:{t.due_on}:{late}"):
            people = [db.get(User, a.user_id) for a in t.assignees]
            if late and t.created_by and t.created_by not in {p.id for p in people}:
                people.append(db.get(User, t.created_by))
            sent += notify(db, people, f"{'Overdue' if late else 'Due tomorrow'}: {t.title}", "", "/dashboard/tasks")
            db.commit()
    return sent


def remind_practice(db: Session) -> int:
    today, sent = local_now(db).date(), 0
    people = {u.id: u for u in active_members(db)}
    for s in db.scalars(select(m.PracticeSlot).where(m.PracticeSlot.weekday == today.weekday())):
        if s.user_id in people and once(db, f"job:practice:{s.id}:{today}"):
            sent += notify(db, [people[s.user_id]], "Practice today", f"{s.minutes} min. {s.focus}".strip(), "/dashboard/music")
            db.commit()
    return sent


def remind_loans_and_polls(db: Session) -> int:
    today, sent = local_now(db).date(), 0
    for x, item, who in due_loans(db, today):
        late = x.due_on < today
        if once(db, f"job:loan:{x.id}:{x.due_on}:{late}"):
            sent += notify(db, [who], f"{'Overdue' if late else 'Bring back tomorrow'}: {item}", "", "/dashboard/inventory")
            db.commit()
    for p, people in not_answered(db, now(), now() + timedelta(hours=36)):
        if once(db, f"job:poll:{p.id}"):
            sent += notify(db, people, f"Poll closes soon: {p.title}", "", "/dashboard/polls")
            db.commit()
    return sent


def run_daily(db: Session, trigger: str) -> dict:
    status, detail = "ok", {}
    try:
        detail["birthdays"] = run_birthdays(db)
        # Reminders for activities that start in the next 24 to 30 hours window of this daily run
        tz, sent = local_now(db).tzinfo, 0
        tomorrow = local_now(db).date() + timedelta(days=1)
        for e in db.scalars(select(m.Event).where(m.Event.status == "published", m.Event.starts_at > now(), m.Event.starts_at < now() + timedelta(days=2))):
            local = e.starts_at.astimezone(tz)
            if local.date() != tomorrow:
                continue
            key = f"job:reminder:{e.id}:{tomorrow}"
            if once(db, key):
                sent += notify(db, active_members(db, e.family_id), f"Tomorrow: {e.title}", f"{local:%H:%M}. {e.venue}", "/dashboard/events")
                db.commit()
        detail["reminders"] = sent
        detail["task_reminders"] = remind_tasks(db)
        detail["practice_reminders"] = remind_practice(db)
        detail["loan_and_poll_reminders"] = remind_loans_and_polls(db)
        detail["old_requests_deleted"] = forget_old(db)
        for t, col, keep in ((m.LoginSession, m.LoginSession.expires_at, 0), (m.OneTimeToken, m.OneTimeToken.expires_at, 7), (m.RateLimit, m.RateLimit.window_start, 7)):
            db.execute(delete(t).where(col < now() - timedelta(days=keep)))
    except Exception as e:  # the failure is recorded so that a leader can see it and run the job again
        db.rollback()
        status, detail["error"] = "failed", type(e).__name__
    db.add(m.JobRun(job="daily", trigger=trigger, status=status, detail=detail))
    db.commit()
    return {"status": status, **detail}


@router.get("/jobs/daily", include_in_schema=False)
def scheduled(request: Request, db: Session = Depends(get_db)):
    secret = get_settings().cron_secret
    if not secret or not hmac.compare_digest(request.headers.get("authorization", "").encode(), f"Bearer {secret}".encode()):
        raise HTTPException(401, "Unauthorized")
    return run_daily(db, "schedule")


@router.post("/admin/jobs/daily")
def run_now(request: Request, user: User = Depends(require("birthdays.manage")), db: Session = Depends(get_db)):
    r = run_daily(db, "manual")
    audit(db, user, "job.run", "job", "daily", "Ran the daily job by hand", after=r, request=request)
    db.commit()
    return r


@router.get("/admin/jobs")
def jobs(_: User = Depends(require("birthdays.manage")), db: Session = Depends(get_db)):
    return [jsonable(j) for j in db.scalars(select(m.JobRun).order_by(m.JobRun.created_at.desc()).limit(15))]


@router.get("/birthdays")
def birthdays(user: User = Depends(member), db: Session = Depends(get_db)):
    mine = db.scalar(select(m.BirthdayCelebration).where(m.BirthdayCelebration.user_id == user.id, m.BirthdayCelebration.year == local_now(db).year))
    p = user.profile
    is_today = bool(p and p.date_of_birth and next_birthday(p.date_of_birth, local_now(db).date(), get_group(db, "system").leap_day_policy) == local_now(db).date())
    return {"items": birthdays_for(db, user, 366), "my_card": {"name": p.preferred_name or user.full_name, "greeting": mine.greeting} if mine and is_today else None}
