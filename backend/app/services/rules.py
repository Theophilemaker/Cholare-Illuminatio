"""Automations that leaders make on the screen: a reason, the people who hear about it, and the words."""
import logging
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..core.deps import now, permissions_of
from ..models import User
from .automation import once
from .notify import active_members, full_ids, notify
from .site import local_now

log = logging.getLogger("cims.rules")
R = m.AutomationRule
KINDS = ("rehearsal", "concert", "mass", "prayer", "workshop", "meeting", "outreach", "reunion", "retreat", "competition", "celebration", "event")
# trigger: (permission of the leader who makes it, numbers with limits, words, about a person?, page for the person, page for leaders)
TRIGGERS = {
    "absences": ("members.follow", {"count": (1, 20, 3), "days": (7, 180, 30)}, ("name", "count", "days"), True, "/dashboard/events", "/dashboard/admin/followup"),
    "no_practice": ("music.teach", {"days": (7, 90, 14)}, ("name", "days"), True, "/dashboard/music", "/dashboard/music"),
    "no_signin": ("members.view", {"days": (14, 365, 60)}, ("name", "days"), True, "/dashboard", "/dashboard/admin/members"),
    "task_late": ("tasks.manage", {"days": (1, 60, 3)}, ("name", "task", "days"), True, "/dashboard/tasks", "/dashboard/tasks"),
    "joined": ("members.manage", {"days": (1, 365, 30)}, ("name", "days"), True, "/dashboard", "/dashboard/admin/members"),
    "event_before": ("events.manage", {"days": (1, 60, 3)}, ("activity", "date", "place", "days"), False, "/dashboard/events", "/dashboard/events"),
    "weekly": ("automation.manage", {"weekday": (0, 6, 0)}, (), False, "/dashboard", "/dashboard"),
    "monthly": ("automation.manage", {"day": (1, 28, 1)}, (), False, "/dashboard", "/dashboard"),
}


def absent(db: Session, today: date, tz, p: dict):
    A, E = m.AttendanceRecord, m.Event
    since = datetime.combine(today - timedelta(days=p["days"]), time(), tz).astimezone(UTC)
    rows = db.execute(select(A.user_id, func.count(), func.max(E.starts_at)).join(E, E.id == A.event_id).where(A.status == "absent", E.starts_at >= since, E.status != "private").group_by(A.user_id).having(func.count() >= p["count"])).all()
    return {u: (n, last) for u, n, last in rows}


def cases(db: Session, r: R) -> list[tuple[str, User | None, list[User], dict]]:
    """(key against repeats, the person it is about, people invited, words)"""
    p, t = r.params, local_now(db)
    today, tz = t.date(), t.tzinfo
    people = active_members(db)
    by = {u.id: u for u in people}
    if r.trigger == "absences":
        return [(f"{u}:{last:%Y%m%d%H}", by[u], [], {"name": by[u].full_name, "count": n, "days": p["days"]}) for u, (n, last) in absent(db, today, tz, p).items() if u in by]
    if r.trigger == "no_practice":
        S = m.PracticeSession
        did = set(db.scalars(select(S.user_id).where(S.practised_on > today - timedelta(days=p["days"]))))
        return [(f"{u.id}:{today:%Y-%m}", u, [], {"name": u.full_name, "days": p["days"]}) for u in people if u.id not in did and (not u.joined_on or u.joined_on <= today - timedelta(days=p["days"]))]
    if r.trigger == "no_signin":
        old = now() - timedelta(days=p["days"])
        return [(f"{u.id}:{today:%Y-%m}", u, [], {"name": u.full_name, "days": p["days"]}) for u in people if (u.last_login_at or u.created_at) < old]
    if r.trigger == "task_late":
        T, out = m.Task, []
        for x in db.scalars(select(T).where(T.status.in_(["pending", "in_progress"]), T.due_on <= today - timedelta(days=p["days"]), T.due_on > today - timedelta(days=p["days"] + 60))):
            out += [(f"{x.id}:{a.user_id}:{x.due_on}", by[a.user_id], [], {"name": by[a.user_id].full_name, "task": x.title, "days": (today - x.due_on).days}) for a in x.assignees if a.user_id in by]
        return out
    if r.trigger == "joined":  # three days of patience, if one daily run is missed
        return [(f"{u.id}", u, [], {"name": u.full_name, "days": p["days"]}) for u in people if u.joined_on and 0 <= (today - u.joined_on).days - p["days"] <= 3]
    if r.trigger == "event_before":
        E, d = m.Event, today + timedelta(days=p["days"])
        a, b = (datetime.combine(x, time(), tz).astimezone(UTC) for x in (d, d + timedelta(days=1)))
        q = select(E).where(E.status == "published", E.starts_at >= a, E.starts_at < b)
        if p.get("kind"):
            q = q.where(E.kind == p["kind"])
        return [(f"{e.id}:{d}", None, active_members(db, e.family_id, e.section_id), {"activity": e.title, "date": f"{e.starts_at.astimezone(tz):%A %d %B, %H:%M}", "place": e.venue, "days": p["days"]}) for e in db.scalars(q)]
    if r.trigger == "weekly":
        return [(str(today), None, people, {})] if today.weekday() == p["weekday"] else []
    if r.trigger == "monthly":
        return [(f"{today:%Y-%m}", None, people, {})] if 0 <= today.day - p["day"] <= 2 else []
    return []


def receivers(db: Session, r: R, who: User | None, invited: list[User]) -> list[User]:
    if r.target == "person":
        return [who] if who else []
    if r.target == "choir":
        return invited
    if r.target in ("voice_leader", "family_leader") and who:
        g = db.get(m.VocalSection, who.section_id) if r.target == "voice_leader" and who.section_id else db.get(m.ChoirFamily, who.family_id) if r.target == "family_leader" and who.family_id else None
        x = db.get(User, g.leader_id) if g and g.leader_id else None
        return [x] if x and x.account_status == "active" and x.id != who.id else []
    if r.target.startswith("role:"):
        hidden = set(db.scalars(full_ids())) if r.target != "role:admin" else set()
        q = select(User).join(m.UserRole, m.UserRole.user_id == User.id).where(m.UserRole.role_code == r.target[5:], User.account_status == "active")
        return [u for u in db.scalars(q) if u.id not in hidden and u is not who]
    return []


def fill(s: str, values: dict) -> str:
    for k, v in values.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def allowed(db: Session, r: R) -> bool:
    """A rule stops when the leader who made it may no longer see the records that it uses."""
    u = db.get(User, r.created_by) if r.created_by else None
    return bool(u and u.account_status == "active" and TRIGGERS[r.trigger][0] in permissions_of(u))


def plan(db: Session, r: R) -> list[tuple[str, list[User], str, str, str]]:
    out = []
    for key, who, invited, words in cases(db, r):
        to = receivers(db, r, who, invited)
        if to:
            _, _, _, about, mine, lead = TRIGGERS[r.trigger]
            out.append((key, to, fill(r.title, words)[:160], fill(r.message, words), mine if not about or r.target == "person" else lead))
    return out


def run_rules(db: Session) -> dict:
    total = failed = stopped = 0
    for rid in list(db.scalars(select(R.id).where(R.is_enabled).order_by(R.created_at))):
        r = db.get(R, rid)
        if not allowed(db, r):
            stopped += 1
            continue
        n = 0
        try:
            for key, to, title, body, url in plan(db, r):
                if once(db, f"job:rule:{r.id}:{key}"):
                    n += notify(db, to, title, body, url)
            r.last_run_at, r.last_count = now(), n
            db.commit()
            total += n
        except Exception as e:  # one rule never stops the others
            db.rollback()
            failed += 1
            log.error("Rule %s failed: %s", rid, type(e).__name__)
    return {"notices": total, **({"failed": failed} if failed else {}), **({"stopped": stopped} if stopped else {})}
