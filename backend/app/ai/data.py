"""What an assistant may read from CIMS. Counts and published texts only: never names of members, money, contact details or private requests."""
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..core.deps import now
from ..models import User
from ..services.site import get_group, local_now


def knowledge(db: Session) -> str:
    from ..api.routes.site import visible_events
    c, i, h = get_group(db, "contact"), get_group(db, "identity"), get_group(db, "home")
    tz = local_now(db).tzinfo
    parts = [f"Choir: {i.name}. Motto: {i.motto}. {i.description}\nMission: {h.mission}\nVision: {h.vision}\nToday: {local_now(db):%A %d %B %Y}",
             f"Contact: {c.email}, {c.phone}, {c.location}"]
    ev = db.scalars(visible_events().where(m.Event.starts_at > now(), m.Event.status == "published").order_by(m.Event.starts_at).limit(8))
    parts += [f"Public event: {e.title}, {e.starts_at.astimezone(tz):%A %d %B %Y %H:%M}, {e.venue}. {e.summary}" for e in ev] or ["No public events are scheduled now."]
    parts += [f"Q: {f.question}\nA: {f.answer}" for f in db.scalars(select(m.Faq).where(m.Faq.is_published).order_by(m.Faq.position).limit(60))]
    H = m.HistoryEntry
    parts += [f"History ({h.happened_on:%Y}): {h.title}. {h.body[:300]} [Source: {h.source}]" for h in db.scalars(select(H).where(H.is_published).order_by(H.happened_on).limit(40))]
    parts += [f"Page {p.title}: {p.body[:700]}" for p in db.scalars(select(m.Page).where(m.Page.is_published, m.Page.body != "").order_by(m.Page.slug).limit(20))]
    return "\n\n".join(parts)[:14000]


def period(db: Session, user: User) -> str:
    from ..services.automation import W, numbers
    t, first = local_now(db).date(), local_now(db).date().replace(day=1)
    last = (first - timedelta(days=1)).replace(day=1)
    say = lambda n: "; ".join(f"{W[k]['en']}: {'not recorded' if v is None else v}" for k, v in n.items())  # noqa: E731
    return f"This month, until {t}: {say(numbers(db, first, t + timedelta(days=1)))}\nLast month ({last:%B %Y}): {say(numbers(db, last, first))}"


def songs(db: Session, user: User) -> str:
    return "\n".join(f"- {s.title}. Composer: {s.composer or 'unknown'}. Arranger: {s.arranger or 'unknown'}. Language: {s.language or 'unknown'}. Category: {s.category or 'unknown'}. Voices: {s.voice_parts or 'unknown'}."
                     for s in db.scalars(select(m.Song).order_by(m.Song.title).limit(150))) or "The song list is empty."


def library(db: Session, user: User) -> str:
    """Published knowledge, and the titles of documents that this person may open."""
    from ..api.routes.documents import may_read
    docs = [d for d in db.scalars(select(m.Document).where(~m.Document.is_archived).order_by(m.Document.title)) if may_read(d, user)][:60]
    return knowledge(db)[:9500] + "\n\nDOCUMENTS IN CIMS (title and description only)\n" + ("\n".join(f"- {d.title}: {d.description[:200]}" for d in docs) or "none")


def feedback(db: Session, user: User) -> str:
    """Results of closed polls, without written answers, because those can name people."""
    from ..api.routes.polls import results
    out = []
    for p in db.scalars(select(m.Poll).where(m.Poll.status == "closed").order_by(m.Poll.created_at.desc()).limit(8)):
        r = results(p, db)
        if not r["hidden"]:
            out.append(f"Poll: {p.title} ({r['count']} answers)")
            out += [f"  {q['prompt']}: " + ", ".join(f"{o['label']}={o['count']}" for o in q["options"]) for q in r["questions"] if "options" in q]
    C = m.CareRequest
    kinds = db.execute(select(C.kind, func.count()).where(C.kind.in_(["suggestion", "concern", "complaint"]), C.created_at > now() - timedelta(days=180)).group_by(C.kind)).all()
    return "\n".join(out or ["No closed poll with enough answers."]) + "\nRequests in the last 180 days: " + (", ".join(f"{k}: {n}" for k, n in kinds if n >= 3) or "too few to show")


def leading(db: Session, user: User) -> str:
    T, D, today = m.Task, m.Decision, local_now(db).date()
    tasks = list(db.scalars(select(T).where(T.status.in_(["pending", "in_progress", "under_review"])).order_by(T.due_on.nulls_last()).limit(30)))
    return period(db, user) + "\nOpen tasks:\n" + ("\n".join(f"- {t.title}, due {t.due_on or 'not set'}{', LATE' if t.due_on and t.due_on < today else ''}" for t in tasks) or "none") + \
        "\nOpen decisions:\n" + ("\n".join(f"- {d.number} {d.title}" for d in db.scalars(select(D).where(D.status.in_(["open", "in_progress"])).order_by(D.decided_on).limit(20))) or "none")


def applicants(db: Session, user: User) -> str:
    by = dict(db.execute(select(User.membership_status, func.count()).where(User.email_verified_at.is_not(None)).group_by(User.membership_status)).all())
    return "Accounts by membership status: " + ", ".join(f"{k}: {v}" for k, v in by.items()) + "\nSteps in CIMS: register, confirm the email address, complete the profile, a leader decides, the person gets a notice.\n" + \
        "\n".join(f"Q: {f.question}\nA: {f.answer}" for f in db.scalars(select(m.Faq).where(m.Faq.is_published).limit(30)))


def alumni(db: Session, user: User) -> str:
    A, c = m.AlumniProfile, lambda model, *w: db.scalar(select(func.count()).select_from(model).where(*w))
    ev = db.scalars(select(m.Event).where(m.Event.kind == "reunion", m.Event.status == "published", m.Event.starts_at > now()).order_by(m.Event.starts_at).limit(5))
    return f"Approved alumni records: {c(A, A.status == 'approved')}. Offer mentorship: {c(A, A.status == 'approved', A.offers_mentorship)}. Active mentorships: {c(m.Mentorship, m.Mentorship.status == 'active')}. " \
        f"Members who wait for a mentor: {c(m.Mentorship, m.Mentorship.status == 'requested')}.\nReunions: " + ("; ".join(f"{e.title}, {e.starts_at:%d %B %Y}, {e.venue}" for e in ev) or "none planned")


def attendance(db: Session, user: User) -> str:
    """Numbers by month and voice, and by activity. A person is never named, and very small groups are left out."""
    A, E, F = m.AttendanceRecord, m.Event, m.VocalSection
    month, came = func.to_char(E.starts_at, "YYYY-MM"), func.count().filter(A.status.in_(["present", "late"]))
    rows = db.execute(select(month, F.name, came, func.count()).join(E, E.id == A.event_id).join(User, User.id == A.user_id).join(F, F.id == User.section_id).where(A.status.in_(m.COUNTED), E.starts_at > now() - timedelta(days=185)).group_by(month, F.name).order_by(month, F.name)).all()
    ev = db.execute(select(E.title, E.starts_at, came, func.count()).join(A, A.event_id == E.id).where(A.status.in_(m.COUNTED), E.starts_at > now() - timedelta(days=95)).group_by(E.id).order_by(E.starts_at)).all()
    return "By month and voice (came / recorded):\n" + ("\n".join(f"{a} {b}: {c}/{n}" for a, b, c, n in rows if n >= 5) or "too few records") + "\nBy activity:\n" + ("\n".join(f"{t}, {s:%d %b}: {c}/{n}" for t, s, c, n in ev if n >= 5) or "too few records")


def history(db: Session, user: User) -> str:
    H, L = m.HistoryEntry, m.Leader
    return "\n".join([*(f"- {h.happened_on:%Y}{h.happened_on.strftime('-%m') if h.precision != 'year' else ''}: {h.title}. {h.body[:500]} [Source: {h.source}]" for h in db.scalars(select(H).where(H.is_published).order_by(H.happened_on).limit(80))),
                      *(f"- Leader: {x.name}, {x.role_title}, from {x.start_date.year} to {x.end_date.year if x.end_date else 'today'}" for x in db.scalars(select(L).where(L.is_published, L.start_date.is_not(None)).order_by(L.start_date)))]) or "No history is published yet."


SOURCES = {"report": period, "songs": songs, "knowledge": library, "feedback": feedback, "leadership": leading, "membership": applicants, "alumni": alumni, "attendance": attendance, "history": history}
