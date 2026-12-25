"""The Automation Centre. Every automation has a trigger, conditions, a key against repeats, a recorded result and a way to run it again.

The daily call from Vercel starts everything. Weekly and monthly work runs on the first daily call on or after its day, so one missed day loses nothing."""
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .. import models as m
from ..core.deps import now
from ..models import User
from . import bucket, files
from .emailer import send
from .notify import active_members, alumni_users, notify, users_with
from .site import get_group, local_now

log = logging.getLogger("cims.automation")
R = m.AutomationRun


@dataclass
class Param:
    k: str
    label: str
    default: int | str | bool
    kind: str = "number"  # number | weekday | language | bool
    low: int = 1
    high: int = 60


@dataclass
class Auto:
    code: str
    group: str
    name: str
    description: str
    when: str  # daily | weekly | monthly | event
    need: str  # people with this permission may read its draft and decide
    run: Callable | None = None
    params: list[Param] = field(default_factory=list)
    draft: bool = False
    on: bool = True  # before the Admin decides


REGISTRY: dict[str, Auto] = {}


def auto(code, group, name, description, when="daily", need="automation.manage", params=(), draft=False, on=True):
    def add(fn):
        REGISTRY[code] = Auto(code, group, name, description, when, need, fn, list(params), draft, on)
        return fn
    return add


def config(db: Session, code: str) -> tuple[bool, dict]:
    a, row = REGISTRY[code], db.get(m.Automation, code)
    saved = row.params if row else {}
    return (row.is_enabled if row else a.on), {p.k: saved.get(p.k, p.default) for p in a.params}


def enabled(db: Session, code: str) -> bool:
    return config(db, code)[0]


def once(db: Session, key: str) -> bool:
    """True only the first time a key is seen, so a repeated run never sends the same reminder twice."""
    return bool(db.execute(insert(m.RateLimit).values(key=key, window_start=now(), count=1).on_conflict_do_nothing().returning(m.RateLimit.key)).scalar())


def tell_once(db: Session, key: str, users, title: str, body: str = "", url: str = "") -> int:
    users = list(users)
    if not users or not once(db, "job:" + key):
        return 0
    n = notify(db, users, title, body, url)
    db.commit()
    return n


# ---------------------------------------------------------------- the engine
def period(a: Auto, today: date, p: dict) -> str | None:
    """The key of the current period, or None when it is not time yet."""
    if a.when == "daily":
        return today.isoformat()
    if a.when == "weekly":
        y, w, d = today.isocalendar()
        return f"{y}-W{w:02d}" if d - 1 >= int(p.get("weekday", 0)) else None
    if a.when == "monthly":
        return f"{today:%Y-%m}"
    return None


def run_one(db: Session, code: str, trigger: str, force: bool = False) -> dict:
    """Runs one automation and records what happened. force = a person pressed "Run now" for this one. One failure never stops the others."""
    a = REGISTRY[code]
    on, p = config(db, code)
    if not on:
        return {"skipped": "off"}
    today = local_now(db).date()
    part = period(a, today, p)
    if not part:
        if not force:
            return {"skipped": "not today"}
        part = f"{today}"
    key = f"{code}:{part}"
    row = db.scalar(select(R).where(R.key == key))
    if row and not force:
        if a.when != "daily" and row.status in ("ok", "waiting", "rejected"):
            return {"skipped": "done"}
        if a.when != "daily" and row.status == "failed" and row.attempts >= 3:
            return {"skipped": "failed three times"}
    if row and row.status == "running" and row.started_at > now() - timedelta(minutes=10):
        return {"skipped": "running"}
    if row and row.draft and force:  # a draft that people already saw is never overwritten
        key, row = f"{key}:{uuid4().hex[:6]}", None
    if row:
        row.status, row.trigger, row.attempts, row.started_at, row.finished_at, row.error = "running", trigger, row.attempts + 1 if row.status == "failed" else 1, now(), None, ""
        rid = row.id
    else:
        rid = db.execute(insert(R).values(code=code, key=key, trigger=trigger, status="running").on_conflict_do_nothing().returning(R.id)).scalar()
        if not rid:
            db.rollback()
            return {"skipped": "running"}
    db.commit()
    try:
        detail = a.run(db, p) or {}
        db.commit()
        row = db.get(R, rid)
        row.draft_title, row.draft = detail.pop("title", ""), detail.pop("text", "")
        row.status, row.detail, row.finished_at = "waiting" if row.draft else "ok", detail, now()
        if row.draft:
            notify(db, [u for u in users_with(db, "automation.manage") if u in users_with(db, a.need)], "A draft waits for your approval", row.draft_title, "/dashboard/admin/automation")
        db.commit()
        return detail
    except Exception as e:
        db.rollback()
        log.error("Automation %s failed", code, exc_info=e)
        row = db.get(R, rid)
        row.status, row.error, row.finished_at = "failed", type(e).__name__, now()
        if once(db, f"job:failed:{key}"):
            notify(db, users_with(db, "automation.manage"), f"Automation failed: {a.name}", "Open the Automation Centre and run it again.", "/dashboard/admin/automation")
        db.commit()
        return {"error": type(e).__name__}


def run_all(db: Session, trigger: str) -> dict:
    return {code: run_one(db, code, trigger) for code, a in REGISTRY.items() if a.run}


def log_event(db: Session, code: str, detail: dict) -> None:
    db.add(R(code=code, key=f"{code}:{uuid4().hex}", trigger="event", status="ok", detail=detail, finished_at=now()))


# ---------------------------------------------------------------- automations. Leaders switch them in the dashboard.
DAYS = lambda label, default, high=60: Param("days", label, default, "number", 1, high)  # noqa: E731
WEEKDAY = Param("weekday", "Day of the week", 0, "weekday", 0, 6)


def tomorrow_events(db: Session) -> list[m.Event]:
    tz, day = local_now(db).tzinfo, local_now(db).date() + timedelta(days=1)
    a, b = (datetime.combine(d, time(), tz).astimezone(UTC) for d in (day, day + timedelta(days=1)))
    return list(db.scalars(select(m.Event).where(m.Event.status == "published", m.Event.starts_at >= a, m.Event.starts_at < b).order_by(m.Event.starts_at)))


@auto("birthdays", "Members", "Birthday greetings", "Greets members on their birthday in their language and tells the choir, if the member allowed it.")
def birthdays(db, p):
    from ..api.routes.birthdays import run_birthdays
    return run_birthdays(db)


@auto("anniversaries", "Members", "Anniversaries", "Thanks members on the day they joined the choir, and greets for a wedding anniversary if the member asked for it.")
def anniversaries(db, p):
    from ..api.routes.birthdays import celebrated_on
    today, policy, n = local_now(db).date(), get_group(db, "system").leap_day_policy, 0
    people = active_members(db)
    for u in people:
        years = today.year - u.joined_on.year if u.joined_on else 0
        if years > 0 and celebrated_on(u.joined_on, today.year, policy) == today:
            n += tell_once(db, f"joined:{u.id}:{today.year}", [u], f"Years in the choir: {years}", "Thank you for singing and serving with us!", "/dashboard/card")
        q = u.profile
        if q and q.wedding_on and q.wedding_greeting != "no" and today.year > q.wedding_on.year and celebrated_on(q.wedding_on, today.year, policy) == today:
            n += tell_once(db, f"wedding:{u.id}:{today.year}", [u], "Happy wedding anniversary!", "May God keep blessing your love and your home.", "/dashboard/birthdays")
            if q.wedding_greeting == "choir":
                n += tell_once(db, f"wedding-choir:{u.id}:{today.year}", [x for x in people if x.id != u.id], f"Wedding anniversary today: {u.full_name}", "Celebrate with us!", "/dashboard/birthdays")
    return {"notices": n}


@auto("email_digest", "Members", "Daily news by email", "Sends one short email with the new notifications of the last day to members who asked for emails. It works when SMTP is set up.",
      params=[Param("most", "At most this many emails a day", 200, "number", 10, 400)])
def email_digest(db, p):
    from ..core.config import get_settings
    from .push import QUIET, in_words
    from .texts import say
    if not get_settings().smtp_configured:
        return {"skipped": "SMTP is not set up"}
    N, sent, start = m.Notification, 0, datetime.now(UTC)
    for u in active_members(db):
        if not u.email_updates or not u.email_verified_at:
            continue
        rows = [n for n in db.scalars(select(N).where(N.user_id == u.id, N.read_at.is_(None), N.created_at > now() - timedelta(hours=26)).order_by(N.created_at).limit(15))]
        if not rows or not once(db, f"job:digest:{u.id}:{local_now(db).date()}"):
            continue
        db.commit()
        lines = ["• " + in_words("New private message in CIMS" if n.url.startswith(QUIET) else n.title, u.language) for n in rows]
        sent += send(db, u.email, "digest", say(db, u.language, "digest.title"), [say(db, u.language, "hello", name=u.full_name), say(db, u.language, "digest"), *lines, say(db, u.language, "digest.end")],
                     (say(db, u.language, "open"), get_settings().app_url + "/dashboard/notifications")) == "accepted"
        if sent >= int(p["most"]) or datetime.now(UTC) - start > timedelta(seconds=40):
            break
    return {"emails": sent}


@auto("own_rules", "Own automations", "Automations of the leaders", "Runs every day the automations that leaders made on the screen.")
def own_rules(db, p):
    from .rules import run_rules
    return run_rules(db)


@auto("document_texts", "Documents", "Read new documents", "Prepares the text of approved documents, so that the document assistant can answer from them.", need="documents.manage")
def document_texts(db, p):
    from .doctext import index_missing
    return {"documents": index_missing(db)}


@auto("reminders", "Activities", "Activities of tomorrow", "Reminds the members, or the voice or family, one day before each published activity.")
def reminders(db, p):
    tz, n = local_now(db).tzinfo, 0
    for e in tomorrow_events(db):
        local = e.starts_at.astimezone(tz)
        n += tell_once(db, f"reminder:{e.id}:{local.date()}", active_members(db, e.family_id, e.section_id), f"Tomorrow: {e.title}", f"{local:%H:%M}. {e.venue}", "/dashboard/events")
    return {"notices": n}


REGISTRY["event_changes"] = Auto("event_changes", "Activities", "Changed time or place", "Tells members at once when the time or place of a published activity changes.", "event", "events.manage")


@auto("guest_reminders", "Activities", "Email to registered guests", "Writes to guests who registered on the website, one day before the activity. Needs working email.")
def guest_reminders(db, p):
    from ..core.config import get_settings
    if not get_settings().smtp_configured:
        return {"skipped": "Email is not set up"}
    tz, sent = local_now(db).tzinfo, 0
    G = m.EventRegistration
    for e in tomorrow_events(db):
        local = e.starts_at.astimezone(tz)
        for g in db.scalars(select(G).where(G.event_id == e.id).limit(200)):
            if once(db, f"job:guest:{g.id}:{local.date()}"):
                db.commit()
                sent += send(db, g.email, "event_reminder", f"Tomorrow / Ejo: {e.title}", [f"Hello {g.full_name},", f"We look forward to seeing you tomorrow at {local:%H:%M}, {e.venue}.",
                                                                                          f"Tubategereje ejo saa {local:%H:%M}, {e.venue}."]) == "accepted"
    return {"emails": sent}


@auto("event_preparation", "Activities", "Prepare big activities", "Reminds the organisers some days before a concert, mass, retreat, competition, outreach or reunion.", need="events.manage", params=[DAYS("Days before", 7, 30)])
def event_preparation(db, p):
    today, n, tz = local_now(db).date(), 0, local_now(db).tzinfo
    for e in db.scalars(select(m.Event).where(m.Event.status == "published", m.Event.kind.in_(["concert", "mass", "outreach", "reunion", "retreat", "competition", "celebration", "event"]), m.Event.starts_at > now(), m.Event.starts_at < now() + timedelta(days=int(p["days"]) + 1))):
        day = e.starts_at.astimezone(tz).date()
        if 1 < (day - today).days <= int(p["days"]):
            n += tell_once(db, f"prepare:{e.id}:{day}", users_with(db, "events.manage"), f"Prepare now: {e.title}", f"{e.starts_at.astimezone(tz):%A %d %B, %H:%M}", "/dashboard/events")
    return {"notices": n}


@auto("attendance_missing", "Activities", "Attendance not recorded", "Reminds the leaders, one day after an activity, when nobody or only some members were recorded.", need="attendance.manage")
def attendance_missing(db, p):
    n, A = 0, m.AttendanceRecord
    leaders = {g.id: g.leader_id for G in (m.VocalSection, m.ChoirFamily) for g in db.scalars(select(G))}
    for e in db.scalars(select(m.Event).where(m.Event.status == "published", m.Event.kind != "reunion", m.Event.starts_at < now() - timedelta(hours=12), m.Event.starts_at > now() - timedelta(days=4))):
        people = active_members(db, e.family_id, e.section_id)
        done = set(db.scalars(select(A.user_id).where(A.event_id == e.id, A.status != "pending")))
        missing = [u for u in people if u.id not in done]
        if not missing:
            continue
        who = {leaders.get(u.family_id if e.family_id else u.section_id) for u in missing} - {None}
        users = {u.id: u for u in [*users_with(db, "attendance.manage"), *(db.get(User, i) for i in who)] if u and u.account_status == "active"}
        n += tell_once(db, f"attendance:{e.id}", users.values(), f"Record the attendance: {e.title}", "", "/dashboard/attendance")
    return {"notices": n}


@auto("task_reminders", "Work", "Task deadlines", "Reminds people one day before a task is due, and them and the person who gave it one day after.")
def task_reminders(db, p):
    today, n = local_now(db).date(), 0
    for t in db.scalars(select(m.Task).where(m.Task.status.in_(["pending", "in_progress"]), m.Task.due_on.in_([today + timedelta(days=1), today - timedelta(days=1)]))):
        late = t.due_on < today
        people = [db.get(User, a.user_id) for a in t.assignees]
        if late and t.created_by and t.created_by not in {u.id for u in people}:
            people.append(db.get(User, t.created_by))
        n += tell_once(db, f"task:{t.id}:{t.due_on}:{late}", people, f"{'Overdue' if late else 'Due tomorrow'}: {t.title}", "", "/dashboard/tasks")
    return {"notices": n}


@auto("reply_reminder", "Work", "Who has not answered yet", "Reminds members on the last day to say if they can come. Nobody is marked absent because of a missing answer.")
def reply_reminder(db, p):
    n, E = 0, m.Event
    for e in db.scalars(select(E).where(E.status == "published", E.reply_until > now(), E.reply_until <= now() + timedelta(hours=26))).all():
        told = set(db.scalars(select(m.EventReply.user_id).where(m.EventReply.event_id == e.id)))
        n += tell_once(db, f"reply:{e.id}:{e.reply_until:%Y%m%d}", [u for u in active_members(db, e.family_id, e.section_id) if u.id not in told], "Can you come? Please answer today", e.title, "/dashboard/events")
    return {"notices": n}


@auto("mentor_sessions", "Members", "Meetings with a mentor", "Reminds mentor and mentee one day before their meeting.")
def mentor_sessions(db, p):
    n, S = 0, m.MentorSession
    for s, x in db.execute(select(S, m.Mentorship).join(m.Mentorship, m.Mentorship.id == S.mentorship_id).where(m.Mentorship.status == "active", ~S.is_done, S.at > now(), S.at <= now() + timedelta(hours=26))).all():
        n += tell_once(db, f"mentor:{s.id}:{s.at:%Y%m%d}", [u for i in (x.mentee_id, x.mentor_id) if i and (u := db.get(User, i))], "Your mentor meeting is tomorrow", s.topic, "/dashboard/mentorship")
    return {"notices": n}


@auto("backup_weekly", "System", "Backup of the records", "Writes an encrypted copy of the records to the private storage once a week, and reads it back to test it. Older copies are deleted. It tells the Admin when something fails.", "weekly", "developer.manage", [WEEKDAY, Param("keep", "Copies to keep", 8, "number", 2, 52)])
def backup_weekly(db, p):
    from ..api.routes.developer import VERSION
    from . import backup
    if not bucket.ready():
        return {"skipped": "The private storage is not set up yet"}
    j = backup.run(db, VERSION, "schedule", p["keep"])
    if j.status != "ok" or not backup.test(db, j):
        notify(db, users_with(db, "developer.manage"), "The backup did not work", j.error, "/dashboard/admin/backups")
        db.commit()
        return {"notices": 1}
    return {"records": j.records}


@auto("backup_files", "System", "Copies of pictures and files", "Writes encrypted copies of new pictures and files to the private storage, some each day. Private requests and voice recordings are left out.", "daily", "developer.manage")
def backup_files(db, p):
    from . import backup
    if not bucket.ready():
        return {"skipped": "The private storage is not set up yet"}
    return backup.copy_files(db, 8)


@auto("election_reminder", "Work", "Elections", "Opens and closes votes on time, and reminds members of the last day for candidates and for the vote. It tells the committee when a result waits.", need="elections.manage")
def election_reminder(db, p):
    from .elections import closed_people, late_voters, sync_all
    sync_all(db)
    n, soon = 0, now() + timedelta(hours=26)
    for e in db.scalars(select(m.Election).where(m.Election.status.in_(["scheduled", "open", "closed"]))).all():
        if e.status == "scheduled" and e.nominate_until and now() < e.nominate_until <= soon:
            n += tell_once(db, f"election_names:{e.id}", active_members(db), "Last day to name candidates", e.title, "/dashboard/elections")
        if e.status == "scheduled" and e.opens_at <= soon and e.nominate_until:
            people = [db.get(User, i) for i in closed_people(db, e)]
            n += tell_once(db, f"election_campaign:{e.id}", people, "The campaign ends when the vote opens", e.title, "/dashboard/elections")
        if e.status == "open" and e.ends_at <= soon:
            n += tell_once(db, f"election_end:{e.id}", late_voters(db, e), "The vote ends soon", e.title, "/dashboard/elections")
    return {"notices": n}


@auto("overdue_tasks", "Work", "Overdue work of the week", "Tells the leaders once a week how many tasks are late.", "weekly", "tasks.manage", [WEEKDAY])
def overdue_tasks(db, p):
    today = local_now(db).date()
    late = db.scalar(select(func.count()).select_from(m.Task).where(m.Task.status.in_(["pending", "in_progress"]), m.Task.due_on < today))
    n = notify(db, users_with(db, "tasks.manage"), f"Overdue tasks: {late}", "", "/dashboard/tasks") if late else 0
    return {"overdue": late, "notices": n}


@auto("practice_reminders", "Music", "Practice plan", "Reminds each member on the days of their own practice plan.")
def practice_reminders(db, p):
    today, n = local_now(db).date(), 0
    people = {u.id: u for u in active_members(db)}
    for s in db.scalars(select(m.PracticeSlot).where(m.PracticeSlot.weekday == today.weekday())):
        if s.user_id in people:
            n += tell_once(db, f"practice:{s.id}:{today}", [people[s.user_id]], "Practice today", f"{s.minutes} min. {s.focus}".strip(), "/dashboard/music")
    return {"notices": n}


@auto("loan_and_poll_reminders", "Work", "Borrowed things and polls", "Reminds people to bring things back and to answer a poll before it closes.")
def loan_and_poll_reminders(db, p):
    from ..api.routes.inventory import due_loans
    from ..api.routes.polls import not_answered
    today, n = local_now(db).date(), 0
    for x, item, who in due_loans(db, today):
        late = x.due_on < today
        n += tell_once(db, f"loan:{x.id}:{x.due_on}:{late}", [who], f"{'Overdue' if late else 'Bring back tomorrow'}: {item}", "", "/dashboard/inventory")
    for poll, people in not_answered(db, now(), now() + timedelta(hours=36)):
        n += tell_once(db, f"poll:{poll.id}", people, f"Poll closes soon: {poll.title}", "", "/dashboard/polls")
    return {"notices": n}


@auto("applications_waiting", "Members", "Applications that wait", "Reminds the leaders when an applicant waits longer than the chosen days.", need="members.manage", params=[DAYS("Days to wait", 3)])
def applications_waiting(db, p):
    today, n = local_now(db).date(), 0
    old = db.scalar(select(func.count()).select_from(User).where(User.membership_status == "pending", User.account_status == "active", User.email_verified_at < now() - timedelta(days=int(p["days"]))))
    if old:
        y, w, _ = today.isocalendar()
        n = tell_once(db, f"applications:{y}-{w}", users_with(db, "members.manage"), f"Applications that wait too long: {old}", "", "/dashboard/admin/members")
    return {"waiting": old, "notices": n}


@auto("follow_up_reminders", "Members", "Follow-up of members", "Reminds the person who planned to contact a member again, on the chosen day.", need="members.follow")
def follow_up_reminders(db, p):
    today, n, F = local_now(db).date(), 0, m.FollowUp
    for x in db.scalars(select(F).where(~F.is_done, F.next_on <= today, F.by_id.is_not(None))):
        by = db.get(User, x.by_id)
        if by.account_status == "active":
            n += tell_once(db, f"followup:{x.id}:{x.next_on}", [by], f"Contact again: {db.get(User, x.user_id).full_name}", "", "/dashboard/admin/followup")
    return {"notices": n}


@auto("reunion_reminders", "Alumni", "Reunions", "Reminds the alumni some days before a reunion.", need="alumni.manage", params=[DAYS("Days before", 7, 30)])
def reunion_reminders(db, p):
    tz, today, n = local_now(db).tzinfo, local_now(db).date(), 0
    for e in db.scalars(select(m.Event).where(m.Event.status == "published", m.Event.kind == "reunion", m.Event.starts_at > now())):
        local = e.starts_at.astimezone(tz)
        if (local.date() - today).days <= int(p["days"]):
            n += tell_once(db, f"reunion:{e.id}:{local.date()}", alumni_users(db), f"Reunion soon: {e.title}", f"{local:%A %d %B, %H:%M}. {e.venue}", "/dashboard/alumni")
    return {"notices": n}


@auto("mentorship_waiting", "Alumni", "Mentorship requests that wait", "Reminds the coordinator once a week about members who still have no mentor.", "weekly", "alumni.manage", [WEEKDAY])
def mentorship_waiting(db, p):
    c = db.scalar(select(func.count()).select_from(m.Mentorship).where(m.Mentorship.status == "requested"))
    return {"waiting": c, "notices": notify(db, users_with(db, "alumni.manage"), f"Mentorship requests that wait: {c}", "", "/dashboard/mentorship") if c else 0}


@auto("finance_waiting", "Finance", "Finance records that wait", "Reminds the approvers when a record waits longer than the chosen days. No amount is shown.", need="finance.approve", params=[DAYS("Days to wait", 3)])
def finance_waiting(db, p):
    today, n, E = local_now(db).date(), 0, m.FinanceEntry
    old = db.scalar(select(func.count()).select_from(E).where(E.status == "pending", E.created_at < now() - timedelta(days=int(p["days"]))))
    if old:
        y, w, _ = today.isocalendar()
        n = tell_once(db, f"finance:{y}-{w}", users_with(db, "finance.approve"), f"Finance records that wait: {old}", "", "/dashboard/finance")
    return {"waiting": old, "notices": n}


@auto("finance_month", "Finance", "Close the month", "Reminds the Treasurer at the start of a month to complete the records of the last month.", "monthly", "finance.manage")
def finance_month(db, p):
    treasurers = [u for u in users_with(db, "finance.manage") if any(r.role_code == "treasurer" for r in u.roles)] or users_with(db, "finance.manage")
    return {"notices": notify(db, treasurers, "Complete the finance records of last month", "", "/dashboard/finance")}


@auto("documents_waiting", "Work", "Documents that wait", "Reminds the reviewers when a document waits longer than the chosen days.", need="documents.approve", params=[DAYS("Days to wait", 3)])
def documents_waiting(db, p):
    n, V = 0, m.DocumentVersion
    for v, d in db.execute(select(V, m.Document).join(m.Document, m.Document.id == V.document_id).where(V.status == "review", ~m.Document.is_archived, V.created_at < now() - timedelta(days=int(p["days"])))).all():
        n += tell_once(db, f"document:{v.id}", [u for u in users_with(db, "documents.approve") if u.id != v.created_by], f"Document waits for approval: {d.title}", "", "/dashboard/documents")
    return {"notices": n}


@auto("annual_reminder", "Reports", "Annual report", "Reminds the leaders in January to write the annual report.", "monthly", "reports.annual")
def annual_reminder(db, p):
    t = local_now(db).date()
    if t.month != 1:
        return {"skipped": "Only in January"}
    return {"notices": notify(db, users_with(db, "reports.annual"), f"Write the annual report: {t.year - 1}", "", "/dashboard/reports")}


# ---------------------------------------------------------------- report drafts, always checked by a person
W = {"week": {"en": "Report of the week", "fr": "Rapport de la semaine", "rw": "Raporo y’icyumweru", "sw": "Ripoti ya wiki"}, "day": {"en": "Report of the day", "fr": "Rapport du jour", "rw": "Raporo y’umunsi", "sw": "Ripoti ya siku"}, "year": {"en": "Report of the year", "fr": "Rapport de l’année", "rw": "Raporo y’umwaka", "sw": "Ripoti ya mwaka"}, "month": {"en": "Report of the month", "fr": "Rapport du mois", "rw": "Raporo y’ukwezi", "sw": "Ripoti ya mwezi"},
     "members": {"en": "Active members", "fr": "Membres actifs", "rw": "Abanyamuryango bakora", "sw": "Wanachama hai"}, "joined": {"en": "New members", "fr": "Nouveaux membres", "rw": "Abanyamuryango bashya", "sw": "Wanachama wapya"},
     "applicants": {"en": "Applications that wait", "fr": "Demandes en attente", "rw": "Ubusabe butegereje", "sw": "Maombi yanayosubiri"}, "activities": {"en": "Activities held", "fr": "Activités réalisées", "rw": "Ibikorwa byabaye", "sw": "Shughuli zilizofanyika"},
     "attendance": {"en": "Attendance", "fr": "Présence", "rw": "Ubwitabire", "sw": "Mahudhurio"}, "tasks_done": {"en": "Tasks completed", "fr": "Tâches terminées", "rw": "Imirimo yarangiye", "sw": "Kazi zilizokamilika"},
     "tasks_late": {"en": "Overdue tasks", "fr": "Tâches en retard", "rw": "Imirimo yakerewe", "sw": "Kazi zilizochelewa"}, "next": {"en": "Next activities", "fr": "Prochaines activités", "rw": "Ibikorwa bikurikira", "sw": "Shughuli zijazo"},
     "none": {"en": "none planned", "fr": "aucune prévue", "rw": "nta biteganyijwe", "sw": "hakuna iliyopangwa"}, "nodata": {"en": "not recorded", "fr": "non enregistrée", "rw": "ntibyanditswe", "sw": "haijarekodiwa"}}
LANGUAGE = {"en": "English", "fr": "French", "rw": "Kinyarwanda", "sw": "Kiswahili"}
REPORT = [Param("language", "Language of the text", "en", "language"), Param("ai", "Let AI write the text", False, "bool")]


def numbers(db: Session, start: date, end: date) -> dict:
    """Counts only: no names, no money, no private requests."""
    tz, E, A, T = local_now(db).tzinfo, m.Event, m.AttendanceRecord, m.Task
    a, b = (datetime.combine(d, time(), tz).astimezone(UTC) for d in (start, end))
    count = lambda model, *w: db.scalar(select(func.count()).select_from(model).where(*w))  # noqa: E731
    marks = dict(db.execute(select(A.status, func.count()).join(E, E.id == A.event_id).where(A.status.in_(m.COUNTED), E.starts_at >= a, E.starts_at < b).group_by(A.status)).all())
    total = sum(marks.values())
    return {"members": len(active_members(db)), "joined": count(User, User.membership_status == "approved", User.joined_on >= start, User.joined_on < end), "applicants": count(User, User.membership_status == "pending", User.email_verified_at.is_not(None)),
            "activities": count(E, E.status.in_(["published", "archived"]), E.starts_at >= a, E.starts_at < b), "attendance": f"{round((marks.get('present', 0) + marks.get('late', 0)) * 100 / total)}%" if total else None,
            "tasks_done": count(T, T.status == "completed", T.completed_at >= a, T.completed_at < b), "tasks_late": count(T, T.status.in_(["pending", "in_progress"]), T.due_on < local_now(db).date())}


def draft(db: Session, kind: str, start: date, end: date, p: dict) -> dict:
    from ..ai.provider import AIUnavailable, ask
    lang, d, tz = p["language"], numbers(db, start, end), local_now(db).tzinfo
    coming = list(db.scalars(select(m.Event).where(m.Event.status == "published", m.Event.starts_at > now()).order_by(m.Event.starts_at).limit(5)))
    last = end - timedelta(days=1)
    title = f"{W[kind][lang]}, {start:%d/%m/%Y} – {last:%d/%m/%Y}"
    lines = [f"{W[k][lang]}: {W['nodata'][lang] if v is None else v}" for k, v in d.items()]
    lines += [f"{W['next'][lang]}: " + ("; ".join(f"{e.title} ({e.starts_at.astimezone(tz):%d/%m %H:%M})" for e in coming) or W["none"][lang])]
    text, by = "\n".join(lines), False
    if p["ai"]:
        try:
            text = ask(db, None, "report", [{"role": "system", "content": "You write short reports for the leaders of a Christian choir in Rwanda. Use only the facts given. Never invent numbers, names or reasons. "
                                             f"Write plain text without markdown in {LANGUAGE[lang]}, at most 150 words, and end with one question the leaders could discuss."}, {"role": "user", "content": f"{title}\n{text}"}])["text"]
            by = True
        except AIUnavailable:
            pass  # the numbers themselves are the draft
    return {"title": title, "text": text, "ai": by}


@auto("report_week", "Reports", "Report of the week", "Prepares a short report from the numbers in CIMS. A leader reads and approves it, then the leaders receive it.", "weekly", "reports.view", [WEEKDAY, *REPORT], True)
def report_week(db, p):
    t = local_now(db).date()
    return draft(db, "week", t - timedelta(days=7), t, p)


@auto("report_month", "Reports", "Report of the month", "The same for the last full month, on the first day of a month.", "monthly", "reports.view", REPORT, True)
def report_month(db, p):
    first = local_now(db).date().replace(day=1)
    return draft(db, "month", (first - timedelta(days=1)).replace(day=1), first, p)


@auto("report_day", "Reports", "Report of the day", "The same for yesterday, every morning. It is off at the start, because each draft needs a leader who reads it.", "daily", "reports.view", REPORT, True, False)
def report_day(db, p):
    t = local_now(db).date()
    return draft(db, "day", t - timedelta(days=1), t, p)


@auto("report_year", "Reports", "Report of the year", "The same for the last full year, in January. The long annual report with your own words is under Printable reports.", "monthly", "reports.view", REPORT, True)
def report_year(db, p):
    t = local_now(db).date()
    if t.month != 1:
        return {"skipped": "Only in January"}
    return draft(db, "year", date(t.year - 1, 1, 1), date(t.year, 1, 1), p)


@auto("document_summaries", "Documents", "Summaries of documents", "AI writes a short draft for newly approved documents. A leader checks it before readers see it. The text of the document goes to your AI service.", need="documents.manage",
      params=[Param("language", "Language of the text", "en", "language"), Param("leaders", "Also documents that only leaders read", False, "bool")], on=False)
def document_summaries(db, p):
    from ..ai.provider import AIUnavailable
    from .doctext import summarise
    n = 0
    for d in db.scalars(select(m.Document).where(~m.Document.is_archived, m.Document.summary_status == "", m.Document.audience.in_(["members", "public", *(["leaders"] if p["leaders"] else [])])).order_by(m.Document.updated_at.desc()).limit(40)).all():
        cur = next((v for v in reversed(d.versions) if v.status == "approved"), None)
        if not cur or not once(db, f"job:summary:{cur.id}"):
            continue
        try:
            n += summarise(db, d, cur, None, p["language"])
        except AIUnavailable as e:
            db.execute(delete(m.RateLimit).where(m.RateLimit.key == f"job:summary:{cur.id}"))  # try again tomorrow
            db.commit()
            return {"summaries": n, "skipped": str(e)}
        if n >= 3:
            break
    db.commit()
    if n:
        notify(db, users_with(db, "documents.manage"), "Summaries of documents to check", "", "/dashboard/documents")
        db.commit()
    return {"summaries": n}


@auto("travel_reminders", "Activities", "Journeys", "Reminds people to answer three days before a journey, and tells everyone the time and place one day before.", need="travel.manage")
def travel_reminders(db, p):
    tz, today, n = local_now(db).tzinfo, local_now(db).date(), 0
    for t in db.scalars(select(m.Travel).where(m.Travel.status == "open", m.Travel.leaves_at > now(), m.Travel.leaves_at < now() + timedelta(days=4))):
        local = t.leaves_at.astimezone(tz)
        left, people = (local.date() - today).days, {x.user_id: db.get(User, x.user_id) for x in t.people}
        if left <= 3:
            n += tell_once(db, f"journey-answer:{t.id}:{local.date()}", [people[x.user_id] for x in t.people if not x.answer], f"Please answer: {t.title}", "", "/dashboard/travel")
        if left == 1:
            n += tell_once(db, f"journey:{t.id}:{local.date()}", [people[x.user_id] for x in t.people if x.answer == "yes"], f"Tomorrow: {t.title}", f"{local:%H:%M}. {t.meeting_point or t.destination}", "/dashboard/travel")
    return {"notices": n}


@auto("institution_dates", "Leadership", "Terms, rules and risks", "Tells the leaders in time when a term of office or an agreement ends, and when a rule, a risk or a goal must be checked again.", params=[Param("days", "Days before", 30, low=7, high=120)])
def institution_dates(db, p):
    today, limit, n = local_now(db).date(), local_now(db) + timedelta(days=p["days"]), 0
    for x in db.scalars(select(m.Leader).where(m.Leader.end_date.between(today, limit.date()))):
        n += tell_once(db, f"term:{x.id}:{x.end_date}", users_with(db, "governance.manage"), f"A term of office ends: {x.name}", f"{x.role_title}, {x.end_date:%d.%m.%Y}", "/dashboard/centre/governance")
    for centre, kinds, need, words in (("governance", ["policy"], "governance.manage", "To check again"), ("strategy", ["goal"], "reports.annual", "To check again"), ("risk", ["risk"], "reports.annual", "To check again"),
                                       ("production", ["piece"], "music.manage", "To check again"), ("excellence", ["aim", "song"], "music.teach", "To check again"),
                                       ("magazine", ["edition"], "history.manage", "To check again"), ("sponsors", ["agreement"], "sponsors.manage", "To renew"), ("sponsors", ["offer"], "sponsors.manage", "To check again")):
        for r in db.scalars(select(m.Record).where(m.Record.centre == centre, m.Record.kind.in_(kinds), m.Record.status.in_(["draft", "approved", "running"]), m.Record.ends_at.between(now(), limit))):
            n += tell_once(db, f"check:{r.id}:{r.ends_at:%Y%m%d}", users_with(db, need), f"{words}: {r.title}"[:160], f"{r.ends_at:%d.%m.%Y}", f"/dashboard/centre/{centre}?open={r.id}")
    return {"notices": n}


@auto("calendar_clashes", "Activities", "Activities at the same time", "Tells the organisers once a week how many activities of the next 30 days do not fit together.", "weekly", "events.manage", [WEEKDAY])
def calendar_clashes(db, p):
    from ..api.routes.planner import clashes, gather
    today, bosses = local_now(db).date(), users_with(db, "events.manage")
    n = len(clashes(gather(db, bosses[0], today, today + timedelta(days=30), deadlines=False))) if bosses else 0
    return {"clashes": n, "notices": notify(db, bosses, f"Activities that do not fit together: {n}", "", "/dashboard/planner") if n else 0}


@auto("year_planning", "Activities", "Plan the next year", "Reminds the organisers in October, November and December while the next year has fewer activities than the chosen number.", "monthly", "events.manage", [Param("least", "Activities in the new year", 6, low=1, high=60)])
def year_planning(db, p):
    t, E = local_now(db), m.Event
    if t.month < 10:
        return {"skipped": "Only from October"}
    n = db.scalar(select(func.count()).select_from(E).where(E.status.in_(["draft", "published"]), E.kind.not_in(["rehearsal", "meeting"]), E.starts_at >= t.replace(year=t.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)))
    return {"activities": n, "notices": notify(db, users_with(db, "events.manage"), f"Plan the next year: {t.year + 1}", "", "/dashboard/planner") if n < p["least"] else 0}


@auto("handover_dates", "Leadership", "Handover of an office", "Reminds the leaving leader and the leaders some days before a handover must be ready.", need="handover.manage", params=[Param("days", "Days before", 7, low=1, high=30)])
def handover_dates(db, p):
    today, n, H = local_now(db).date(), 0, m.Handover
    for h in db.scalars(select(H).where(H.status == "writing", H.due_on.between(today, today + timedelta(days=p["days"])))):
        people = {u.id: u for u in [*users_with(db, "handover.manage"), db.get(User, h.outgoing_id) if h.outgoing_id else None] if u}
        n += tell_once(db, f"handover:{h.id}:{h.due_on}", people.values(), f"Finish the handover: {h.office}"[:160], f"{h.due_on:%d.%m.%Y}", "/dashboard/handover")
    return {"notices": n}


@auto("requests_waiting", "Members", "Private requests that wait", "Tells the responsible leaders when suggestions, concerns or complaints wait longer than the chosen days. Only a number is shown, never the text.", need="care.feedback", params=[DAYS("Days to wait", 5)])
def requests_waiting(db, p):
    C, today = m.CareRequest, local_now(db).date()
    old = db.scalar(select(func.count()).select_from(C).where(C.status == "new", C.kind.in_(["suggestion", "concern", "complaint"]), C.hidden_from.is_(None), C.created_at < now() - timedelta(days=int(p["days"]))))
    y, w, _ = today.isocalendar()
    return {"waiting": old, "notices": tell_once(db, f"requests:{y}-{w}", users_with(db, "care.feedback"), f"Private requests that wait: {old}", "", "/dashboard/care") if old else 0}


@auto("storage_space", "System", "Space in the database", "Warns the Admin when the database is 70% and 90% full, before it stops saving.", need="developer.manage")
def storage_space(db, p):
    from .notify import full_ids
    from .space import FULL, WARN, percent
    n, today = percent(db), local_now(db).date()
    level = FULL if n >= FULL else WARN if n >= WARN else 0
    if not level:
        return {"percent": n}
    part = f"{today}" if level == FULL else f"{today:%Y-%m}"  # 70%: once a month. 90%: every day
    return {"percent": n, "notices": tell_once(db, f"space:{level}:{part}", list(db.scalars(select(User).where(User.id.in_(full_ids()), User.account_status == "active"))), f"The database is almost full: {n}%", "", "/dashboard/admin/storage")}


@auto("welcome", "Members", "Welcome of new members", "Tells Suivi des membres once a week how many new members have no companion.", params=[Param("days", "Days after joining", 7, low=2, high=60)])
def welcome(db, p):
    from ..api.routes.belonging import newcomers
    today = local_now(db).date()
    alone = sum(not (w and w.companion_id) and (today - u.joined_on).days >= p["days"] for u, w in newcomers(db))
    week = today - timedelta(days=today.weekday())  # one message in a week, never one for each person
    return {"notices": tell_once(db, f"welcome:{week}", users_with(db, "members.follow"), f"New members need a companion: {alone}", "", "/dashboard/centre/wellness") if alone else 0}


@auto("course_meetings", "Music", "Workshops of the academies", "Reminds the people of a course one day before a workshop or an assessment.")
def course_meetings(db, p):
    from ..api.routes.training import remind
    tz, n = local_now(db).tzinfo, 0
    for c, x, people in remind(db):
        n += tell_once(db, f"course:{x.id}:{x.at:%Y%m%d%H}", people, f"Tomorrow: {x.title}"[:160], f"{x.at.astimezone(tz):%d.%m. %H:%M}. {x.place}", f"/dashboard/courses/{c.academy}?open={c.id}")
    return {"notices": n}


@auto("cleanup", "System", "Tidy up", "Deletes old sign-ins and links, closed private requests, AI answers, unfinished videos and the private needs of travellers after their time.", need="settings.manage")
def cleanup(db, p):
    from ..api.routes.care import forget_old
    n = forget_old(db)
    db.execute(delete(m.FollowUp).where(m.FollowUp.created_at < now() - timedelta(days=365), m.FollowUp.is_done | m.FollowUp.next_on.is_(None)))
    old = select(m.Travel.id).where(func.coalesce(m.Travel.returns_at, m.Travel.leaves_at) < now() - timedelta(days=30))
    db.execute(update(m.TravelPerson).where(m.TravelPerson.travel_id.in_(old), m.TravelPerson.needs != "").values(needs=""))
    db.execute(delete(m.YouTubeUpload).where(m.YouTubeUpload.created_at < now() - timedelta(days=7)))
    for v in db.scalars(select(m.PrivateVideo).where(m.PrivateVideo.status == "uploading", m.PrivateVideo.created_at < now() - timedelta(days=2))):
        bucket.remove(v.file_key)
        db.delete(v)
    used = {x for e in db.scalars(select(m.FormEntry.answers)) for x in e.values() if isinstance(x, str)}
    in_election = {str(x) for c in db.scalars(select(m.ElectionCandidate)) for x in (c.photo_id, *c.document_ids) if x}
    for f in db.scalars(select(m.PrivateFile).where(m.PrivateFile.created_at < now() - timedelta(days=2))).all():
        if f.kind == "election":
            gone = str(f.id) not in in_election
        else:
            gone = str(f.id) not in used if f.kind == "form" else not db.scalar(select(m.FinanceEntry.id).where(m.FinanceEntry.receipt_file_id == f.id))
        if gone:
            key = (f.file_backend, f.file_key)
            db.delete(f)
            db.flush()
            files.discard(*key)
    for t, col, keep in ((m.LoginSession, m.LoginSession.expires_at, 0), (m.OneTimeToken, m.OneTimeToken.expires_at, 7), (m.RateLimit, m.RateLimit.window_start, 40), (m.AIAnswer, m.AIAnswer.created_at, 90), (R, R.started_at, 400), (m.SecurityEvent, m.SecurityEvent.created_at, 180)):
        db.execute(delete(t).where(col < now() - timedelta(days=keep)))
    return {"private_requests_deleted": n}
