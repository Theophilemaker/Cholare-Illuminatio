"""The rules of an election: who may vote, the secret ballots, the count, the official record and the calendar.

Secrecy: the list of voters says who has voted, the ballots say what was chosen, and nothing connects them. A ballot has no
person and no time. PostgreSQL itself remembers which transaction wrote a row, so after each vote all ballots and all lines
of the list are written again, in a new random order. Then every row has the same origin."""
import json
import secrets
from datetime import date, timedelta, timezone

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from .. import models as m
from ..core.deps import now
from ..core.security import _key_material, sign
from ..models import User
from .notify import active_members, notify, users_with
from .site import get_group, local_now

E, P, C, V, B, K, L = m.Election, m.ElectionPosition, m.ElectionCandidate, m.ElectionVoter, m.ElectionBallot, m.ElectionCommittee, m.ElectionLog
URL = "/dashboard/elections"
FEW = 3  # with fewer ballots the result could show who chose whom
NOBODY = "0" * 36
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


# ---------------------------------------------------------------- reading
def positions(db: Session, e) -> list:
    return list(db.scalars(select(P).where(P.election_id == e.id).order_by(P.position)))


def candidates(db: Session, e, *status) -> list:
    q = select(C).join(P, P.id == C.position_id).where(P.election_id == e.id).order_by(C.name, C.id)
    return list(db.scalars(q.where(C.status.in_(status)) if status else q))


def committee(db: Session, e) -> list:
    return list(db.scalars(select(K).where(K.election_id == e.id)))


def turnout(db: Session, e) -> tuple[int, int]:
    return tuple(db.execute(select(func.count(), func.count().filter(V.voted)).where(V.election_id == e.id)).one())


def back(db: Session, months: int) -> date:
    t = local_now(db).date()
    y, mo = divmod(t.year * 12 + t.month - 1 - months, 12)
    return date(y, mo + 1, min(t.day, 28))


def why_not(db: Session, e) -> dict:
    """For each active member the reason why the person cannot take part, or an empty text."""
    first, out = back(db, e.min_months), {str(x["user_id"]): x["reason"] for x in e.excluded}
    came = {}
    if e.min_attendance:
        A = m.AttendanceRecord
        came = {u: round(100 * a / n) for u, a, n in db.execute(select(A.user_id, func.count().filter(A.status.in_(["present", "late"])), func.count()).join(m.Event, m.Event.id == A.event_id)
                                                               .where(A.status.in_(m.COUNTED), m.Event.starts_at > now() - timedelta(days=365)).group_by(A.user_id))}
    d = {}
    for u in active_members(db):
        d[u] = (out.get(str(u.id)) or ("Not a member for long enough" if e.min_months and not (u.joined_on and u.joined_on <= first) else "")
                or ("Attendance is below the limit" if came.get(u.id, 100) < e.min_attendance else ""))
    return d


def voters(db: Session, e) -> list[User]:
    return [u for u, reason in why_not(db, e).items() if not reason]


def late_voters(db: Session, e) -> list[User]:
    return list(db.scalars(select(User).join(V, V.user_id == User.id).where(V.election_id == e.id, ~V.voted, User.account_status == "active")))


def closed_people(db: Session, e) -> list:
    return [c.user_id for c in candidates(db, e, "approved") if c.user_id]


# ---------------------------------------------------------------- the official record
def _line(e_id, n: int, action: str, detail: str, name: str, at, before: str) -> str:
    return sign("\n".join([str(e_id), str(n), action, detail, name, at.astimezone(timezone.utc).isoformat(), before]))


def log(db: Session, e, user: User | None, action: str, detail: str = "") -> None:
    db.flush()
    last = db.scalar(select(L).where(L.election_id == e.id).order_by(L.number.desc()).limit(1))
    n, at, name = (last.number if last else 0) + 1, now(), user.full_name if user else "CIMS"
    db.add(L(election_id=e.id, number=n, action=action, detail=detail, by_name=name, at=at, signature=_line(e.id, n, action, detail, name, at, last.signature if last else "")))
    db.flush()


def log_is_whole(db: Session, e) -> bool:
    before = ""
    for i, x in enumerate(db.scalars(select(L).where(L.election_id == e.id).order_by(L.number)), 1):
        if x.number != i or x.signature != _line(e.id, x.number, x.action, x.detail, x.by_name, x.at, before):
            return False
        before = x.signature
    return bool(before)


# ---------------------------------------------------------------- the ballots
def _box() -> Fernet:
    import base64
    import hashlib
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(b"cims elections" + _key_material()).digest()))


def put_ballot(db: Session, e, choices: dict[str, list[str]]) -> str:
    """The caller holds the lock on the election and has marked the voter in the same transaction."""
    # Every ballot of an election has the same length, and the encryption gets no time.
    full = {str(p.id): (choices[str(p.id)] + [NOBODY] * p.seats)[:p.seats] for p in positions(db, e)}
    old = [(r, s) for r, s in db.execute(select(B.ref, B.sealed).where(B.election_id == e.id))]
    taken = {r for r, _ in old}
    while True:
        ref = "-".join("".join(secrets.choice(LETTERS) for _ in range(4)) for _ in range(3))
        if ref not in taken:
            break
    rows = [*old, (ref, _box().encrypt_at_time(json.dumps(full).encode(), 0).decode())]
    secrets.SystemRandom().shuffle(rows)
    db.execute(delete(B).where(B.election_id == e.id))
    db.execute(insert(B), [{"ref": r, "election_id": e.id, "sealed": s} for r, s in rows])
    db.execute(update(V).where(V.election_id == e.id).values(voted=V.voted))
    return ref


def make_seal(db: Session, e) -> str:
    rows = sorted(f"{r}:{s}" for r, s in db.execute(select(B.ref, B.sealed).where(B.election_id == e.id)))
    return sign("\n".join([str(e.id), *map(str, turnout(db, e)), *rows]))


def open_ballots(db: Session, e) -> tuple[list[dict], int]:
    """The readable choices without their numbers, and how many ballots could not be read."""
    good, bad = [], 0
    pos = {str(p.id): p for p in positions(db, e)}
    ok = {str(c.id): str(c.position_id) for c in candidates(db, e, "approved", "withdrawn")}
    most = lambda p: p.seats if e.method == "seats" else 1  # noqa: E731
    for (s,) in db.execute(select(B.sealed).where(B.election_id == e.id)):
        try:
            d = {k: [x for x in v if x != NOBODY] for k, v in json.loads(_box().decrypt(s.encode())).items()}
            if set(d) != set(pos) or any(len(v) > most(pos[k]) or len(set(v)) < len(v) or any(ok.get(x) != k for x in v) for k, v in d.items()):
                raise ValueError
            good.append(d)
        except (InvalidToken, ValueError, AttributeError, TypeError):
            bad += 1
    return good, bad


def count(db: Session, e) -> dict:
    """The sums for each office. A person who withdrew during the vote gets no seat; those votes count as invalid."""
    good, bad = open_ballots(db, e)
    a, v = turnout(db, e)
    if v < FEW:
        return {"hidden": True, "voters": a, "votes": v, "invalid": bad, "valid": False, "positions": []}
    out = []
    for p in positions(db, e):
        k, running = str(p.id), {str(c.id): c for c in candidates(db, e, "approved") if c.position_id == p.id}
        gone = sum(1 for b in good if b[k] and not any(x in running for x in b[k]))
        empty = sum(1 for b in good if not b[k])
        valid = len(good) - empty - gone
        got = sorted(((i, sum(i in b[k] for b in good)) for i in running), key=lambda x: (-x[1], running[x[0]].name))
        won = [x for x in got if x[1] > 0 and (not e.majority or x[1] * 2 > valid)]
        edge = won[p.seats - 1][1] if len(won) > p.seats and won[p.seats - 1][1] == won[p.seats][1] else None  # the same number for the last seat
        elected = [i for n, (i, x) in enumerate(won) if n < p.seats and x != edge]
        out.append({"id": k, "title": p.title, "seats": p.seats, "valid": valid, "invalid": bad + gone, "empty": empty, "tie": [running[i].name for i, x in won if x == edge] if edge else [],
                    "candidates": [{"id": i, "name": running[i].name, "votes": x, "elected": i in elected} for i, x in got]})
    return {"hidden": False, "voters": a, "votes": v, "invalid": bad, "valid": v * 100 >= e.quorum * a, "positions": out}


def checks(db: Session, e) -> list[dict]:
    a, v = turnout(db, e)
    n = db.scalar(select(func.count()).select_from(B).where(B.election_id == e.id))
    rows = [("As many ballots as people who voted", n == v), ("Nobody voted who is not on the list", v <= a), ("The official record was not changed", log_is_whole(db, e))]
    if e.status in ("closed", "verifying", "published"):
        rows += [("The ballots were not changed after the end", bool(e.seal) and e.seal == make_seal(db, e)), ("Every ballot can be read", open_ballots(db, e)[1] == 0)]
    if e.status in ("verifying", "published"):
        rows.append(("A new count gives the same result", e.result == count(db, e)))
    return [{"name": x, "ok": bool(ok)} for x, ok in rows]


# ---------------------------------------------------------------- the calendar
def problems(db: Session, e) -> list[str]:
    """What still stops the vote from opening."""
    ready, out = candidates(db, e, "approved"), []
    if any(not any(c.position_id == p.id for c in ready) for p in positions(db, e)):
        out.append("Each office needs at least one approved candidate.")
    if len(voters(db, e)) < FEW:
        out.append("An election needs at least three voters.")
    return out


def open_now(db: Session, e, user: User | None) -> None:
    who = voters(db, e)
    db.add_all(V(election_id=e.id, user_id=u.id) for u in who)
    e.status = "open"
    log(db, e, user, "opened", f"{len(who)} voters")
    notify(db, who, "The vote is open", e.title, URL)


def close_now(db: Session, e, user: User | None) -> None:
    e.status = "closed"
    db.flush()
    e.seal = make_seal(db, e)
    a, v = turnout(db, e)
    log(db, e, user, "closed", f"{v} / {a}. {e.seal[:16]}")
    notify(db, active_members(db), "The vote is closed", e.title, URL)
    notify(db, [db.get(User, k.user_id) for k in committee(db, e)], "The ballots wait for the check of the committee", e.title, URL)


def sync(db: Session, e) -> None:
    """Moves an election on when its time has come. It needs no clock in the background: each visit does it, and the daily run too."""
    due = (e.status == "scheduled" and e.opens_at <= now()) or (e.status == "open" and e.ends_at <= now())
    if not due:
        return
    e = db.get(E, e.id, with_for_update=True, populate_existing=True)
    if e.status == "scheduled" and e.opens_at <= now() < e.ends_at and not problems(db, e):
        open_now(db, e, None)
    elif e.status == "open" and e.ends_at <= now():
        close_now(db, e, None)
    db.commit()


def sync_all(db: Session) -> None:
    for e in db.scalars(select(E).where(E.status.in_(["scheduled", "open"]))).all():
        sync(db, e)
    for e in db.scalars(select(E).where(E.status == "scheduled", E.nominate_from <= now(), E.nominate_until > now())).all():
        from .automation import tell_once
        tell_once(db, f"election_start:{e.id}", active_members(db), "You can now name candidates", e.title, URL)


def is_on(db: Session) -> bool:
    return get_group(db, "system").elections_enabled


def managers(db: Session) -> list[User]:
    return users_with(db, "elections.manage")
