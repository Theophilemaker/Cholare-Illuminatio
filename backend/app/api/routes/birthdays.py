"""Birthday celebrations: privacy first, templates only, and never twice for the same person and year."""
import calendar
import hmac
import random
from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, current_user, is_member, jsonable, member, now, permissions_of, require
from ...models import User
from ...services import automation
from ...services.emailer import send
from ...services.localize import in_language
from ...services.notify import active_members, notify
from ...services.site import get_group, local_now
from ...services.texts import say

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
            out.append({"id": u.id, "name": u.full_name, "photo_id": u.photo_id, "date": d, "days": (d - today).days, "me": u.id == viewer.id,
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
        if cfg.birthday_emails and send(db, u.email, "birthday", say(db, u.language, "birthday", name=name), [greeting, ident.motto]) == "accepted":
            emailed += 1
    return {"celebrated": done, "emails_accepted": emailed, "choir_notices": announced}


def run_daily(db: Session, trigger: str) -> dict:
    """The one call of the day. Each automation is recorded on its own, and this line is the summary."""
    d = automation.run_all(db, trigger)
    status = "failed" if any("error" in r for r in d.values()) else "ok"
    notices = lambda code: d[code].get("notices", 0)
    detail = {"birthdays": d["birthdays"], "reminders": notices("reminders"), "task_reminders": notices("task_reminders"), "practice_reminders": notices("practice_reminders"),
              "loan_and_poll_reminders": notices("loan_and_poll_reminders"), "old_requests_deleted": d["cleanup"].get("private_requests_deleted", 0)}
    if status == "failed":
        detail["failed"] = [c for c, r in d.items() if "error" in r]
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
    W, year = m.BirthdayWish, local_now(db).year
    sent = set(db.scalars(select(W.user_id).where(W.from_id == user.id, W.year == year)))
    got = db.execute(select(W.wish, User.full_name).join(User, User.id == W.from_id).where(W.user_id == user.id, W.created_at > now() - timedelta(days=30)).order_by(W.created_at)).all()
    return {"items": [{**x, "can_wish": x["days"] == 0 and not x["me"] and x["visibility"] == "choir", "wished": x["id"] in sent} for x in birthdays_for(db, user, 366)], "wishes": WISHES, "received": [{"text": WISHES[w], "by": n} for w, n in got if w < len(WISHES)], "my_card": {"name": p.preferred_name or user.full_name, "greeting": mine.greeting} if mine and is_today else None}


# New wishes go at the end: the number of each one is stored.
WISHES = ["Happy birthday! May God bless you today and always.", "Happy birthday! Your voice makes our choir richer.", "Congratulations! May this new year of life bring you joy and peace.",
          "Happy birthday! Thank you for your service in the choir.", "We thank God for your life. Have a beautiful day!", "Happy birthday! Keep singing to the Lord."]


class WishIn(BaseModel):
    wish: int = Field(ge=0, lt=len(WISHES))


@router.post("/birthdays/{uid}/wish", status_code=201)
def wish(uid: UUID, body: WishIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """Only today, only for a birthday that the whole choir may see, and once."""
    b = next((x for x in birthdays_for(db, user, 0) if x["id"] == uid), None)
    if not b or b["me"] or b["visibility"] != "choir":
        raise HTTPException(404, "You can send a wish only on the day of a shared birthday.")
    new = db.execute(insert(m.BirthdayWish).values(user_id=uid, from_id=user.id, year=b["date"].year, wish=body.wish).on_conflict_do_nothing().returning(m.BirthdayWish.wish)).scalar()
    if new is None:
        raise HTTPException(409, "You have already sent a wish.")
    notify(db, [db.get(User, uid)], f"Birthday wish from {user.full_name}", WISHES[body.wish], "/dashboard/birthdays")
    db.commit()
    return {"ok": True}
