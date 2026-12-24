"""Elections and leadership: preparing, approving the rules, candidates, campaign, secret vote, check, result, runoff and new leaders.

Three groups with different powers:
- people with the right elections.manage prepare an election; a second one of them approves the rules of the choir and the dates;
- the election committee checks candidates and campaign, checks the ballots and approves the result;
- members name candidates and vote. A candidate can do nothing official in the same election."""
from datetime import date, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, current_user, is_full_access, member, now, permissions_of, rate_limit, require
from ...models import User
from ...services import elections as el
from ...services import files
from ...services.elections import URL, candidates, committee, log, positions, turnout
from ...services.notify import active_members, notify
from ...services.site import local_now
from ...services.table import csv_file

router = APIRouter(prefix="/elections", tags=["Elections and leadership"])
E, P, C, K, V, O, W = m.Election, m.ElectionPosition, m.ElectionCandidate, m.ElectionCommittee, m.ElectionVoter, m.LeadershipOffice, m.ElectionPost
CAN = require("elections.manage")
TEXTS = ("motivation", "biography", "background", "choir_experience", "experience", "manifesto", "objectives", "activities", "campaign")


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Seat(In):
    office_id: UUID
    seats: int = Field(default=1, ge=1, le=20)


class ElectionIn(In):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=4000)
    rules: str = Field(min_length=20, max_length=20000)
    method: Literal["single", "seats"] = "single"
    min_months: int = Field(default=0, ge=0, le=120)
    min_attendance: int = Field(default=0, ge=0, le=100)
    quorum: int = Field(default=50, ge=0, le=100)
    majority: bool = False
    self_nomination: bool = True
    others_nominate: bool = True
    documents_needed: bool = False
    check_posts: bool = True
    nominate_from: AwareDatetime
    nominate_until: AwareDatetime
    opens_at: AwareDatetime
    ends_at: AwareDatetime
    offices: list[Seat] = Field(min_length=1, max_length=20)
    committee: list[UUID] = Field(min_length=2, max_length=15)

    @model_validator(mode="after")
    def check(self):
        if not self.nominate_from < self.nominate_until <= self.opens_at < self.ends_at:
            raise ValueError("Put the dates in this order: candidates from, candidates until, vote opens, vote ends")
        if self.ends_at - self.opens_at < timedelta(hours=1) or self.ends_at - self.opens_at > timedelta(days=31):
            raise ValueError("The vote must last at least one hour and at most 31 days")
        if not (self.self_nomination or self.others_nominate):
            raise ValueError("Allow at least one way to name candidates")
        if len({o.office_id for o in self.offices}) != len(self.offices):
            raise ValueError("Choose each office only once")
        return self


class ApproveIn(In):
    approved_on: date
    reference: str = Field(min_length=3, max_length=300)


class ReasonIn(In):
    reason: str = Field(min_length=3, max_length=1000)


class ExtendIn(ReasonIn):
    ends_at: AwareDatetime


class ExcludeIn(In):
    user_id: UUID
    reason: str = Field(default="", max_length=300)  # empty = back on the list


class NameIn(In):
    position_id: UUID
    user_id: UUID


class CandidateIn(In):
    position_id: UUID
    texts: dict[str, str] = {}
    photo_id: UUID | None = None
    document_ids: list[UUID] = Field(default=[], max_length=5)
    submit: bool = True

    @model_validator(mode="after")
    def check(self):
        self.texts = {k: v.strip() for k, v in self.texts.items() if v.strip()}
        if set(self.texts) - set(TEXTS) or any(len(v) > 4000 for v in self.texts.values()):
            raise ValueError("One of the texts is too long")
        return self


class DecideIn(In):
    status: Literal["reviewing", "info", "approved", "rejected", "withdrawn"]
    reason: str = Field(default="", max_length=1000)


class PostIn(In):
    body: str = Field(min_length=3, max_length=2000)


class PostDecideIn(In):
    status: Literal["published", "removed"]
    reason: str = Field(default="", max_length=500)


class VoteIn(In):
    choices: dict[UUID, list[UUID]]


class JudgeIn(In):
    decision: Literal["yes", "no"]
    note: str = Field(default="", max_length=1000)


class RunoffIn(In):
    opens_at: AwareDatetime
    ends_at: AwareDatetime


class TermsIn(In):
    starts_on: date
    end_previous: bool = True
    publish: bool = False


# ---------------------------------------------------------------- who may do what
def manages(user: User) -> bool:
    return "elections.manage" in permissions_of(user)


def viewer(user: User = Depends(current_user), db: Session = Depends(get_db)) -> User:
    if not manages(user):
        member(user)
        if not el.is_on(db):
            raise HTTPException(403, "The elections are switched off.")
    return user


def on_committee(db: Session, e, user: User) -> bool:
    return bool(db.get(K, (e.id, user.id)))


def is_candidate(db: Session, e, user: User) -> bool:
    return any(c.user_id == user.id and c.status not in ("asked", "rejected", "withdrawn") for c in candidates(db, e))


def find(db: Session, eid: UUID, user: User, lock: bool = False):
    e = db.get(E, eid)
    if e:
        el.sync(db, e)
        if lock:
            e = db.get(E, eid, with_for_update=True, populate_existing=True)
    if not e or (e.status in ("draft", "pending") and not manages(user) and not on_committee(db, e, user)):
        raise HTTPException(404, "There is no such election.")
    return e


def manage(db: Session, eid: UUID, user: User):
    e = find(db, eid, user, True)
    if is_candidate(db, e, user):
        raise HTTPException(403, "You are a candidate, so another leader must do this.")
    return e


def officer(db: Session, eid: UUID, user: User):
    """A person of the committee. The Admin may help, but never approves a result."""
    e = find(db, eid, user, True)
    if not on_committee(db, e, user) and not is_full_access(user):
        raise HTTPException(403, "Only the election committee can do this.")
    if is_candidate(db, e, user):
        raise HTTPException(403, "You are a candidate, so another leader must do this.")
    return e


def need(e, *status, text: str = "This is not possible at this stage of the election."):
    if e.status not in status:
        raise HTTPException(409, text)


def record(db: Session, request: Request, user: User, e, action: str, detail: str = ""):
    log(db, e, user, action, detail)
    audit(db, user, f"election.{action}", "election", e.id, f"{e.title}{': ' if detail else ''}{detail}", request=request)


# ---------------------------------------------------------------- what people see
def photo(c) -> str | None:
    return f"/api/elections/files/{c.photo_id}" if c.photo_id else None


def cand(c, full: bool, me: User) -> dict:
    d = {"id": c.id, "position_id": c.position_id, "name": c.name, "photo": photo(c), "photo_id": c.photo_id, "texts": c.profile, "status": c.status, "mine": c.user_id == me.id}
    return d | ({"reason": c.reason, "document_ids": c.document_ids} if full or d["mine"] else {})


def short(db: Session, e, user: User, mine: dict) -> dict:
    a, v = turnout(db, e)
    return {k: getattr(e, k) for k in ("id", "title", "status", "nominate_from", "nominate_until", "opens_at", "ends_at", "published_at", "parent_id")} | {
        "voted": mine.get(e.id, False), "may_vote": e.status == "open" and mine.get(e.id) is False, "voters": a, "votes": v, "offices": [p.title for p in positions(db, e)]}


def out(db: Session, e, user: User) -> dict:
    boss, team = manages(user), on_committee(db, e, user)
    official = (boss or team) and not is_candidate(db, e, user)
    mine = db.scalar(select(V).where(V.election_id == e.id, V.user_id == user.id))
    name = lambda i: db.scalar(select(User.full_name).where(User.id == i)) if i else None  # noqa: E731
    d = short(db, e, user, {e.id: mine.voted} if mine else {})
    d |= {k: getattr(e, k) for k in ("description", "rules", "method", "min_months", "min_attendance", "quorum", "majority", "self_nomination", "others_nominate", "documents_needed", "check_posts", "rules_approved_on", "rules_reference")}
    t = now()
    d |= {"now": t, "on_list": bool(mine), "can_manage": boss and official, "is_officer": official and (team or is_full_access(user)), "on_committee": team, "i_am_candidate": is_candidate(db, e, user),
          "names_open": bool(e.status == "scheduled" and e.nominate_from and e.nominate_from <= t < e.nominate_until), "approved_by": name(e.approved_by),
          "may_approve": boss and official and e.status == "pending" and e.submitted_by != user.id,
          "committee": [{"id": k.user_id, "name": name(k.user_id), **({"decision": k.decision, "note": k.note, "decided_at": k.decided_at} if official or e.status == "published" else {})} for k in committee(db, e)],
          "runoffs": list(db.scalars(select(E.id).where(E.parent_id == e.id, E.status != "cancelled")))}
    d["positions"] = [{k: getattr(p, k) for k in ("id", "office_id", "title", "description", "responsibilities", "requirements", "rules", "seats", "term_months", "min_months")} for p in positions(db, e)]
    d["candidates"] = [cand(c, official, user) for c in candidates(db, e) if c.status == "approved" or c.user_id == user.id or official]
    if official and e.status in ("draft", "pending", "scheduled"):
        d["problems"] = el.problems(db, e) if e.status == "scheduled" else []
        d["voters"] = len(el.voters(db, e))
    if e.status == "published" or (e.status == "verifying" and official and team):
        d["result"] = e.result
    if e.status == "published":
        d["refs"] = sorted(db.scalars(select(m.ElectionBallot.ref).where(m.ElectionBallot.election_id == e.id)))
        d["terms_done"] = bool(db.scalar(select(m.Leader.id).where(m.Leader.election_id == e.id)))
    return d


@router.get("")
def elections(user: User = Depends(viewer), db: Session = Depends(get_db)):
    boss = manages(user)
    if el.is_on(db):
        el.sync_all(db)
    mine = {v.election_id: v.voted for v in db.scalars(select(V).where(V.user_id == user.id))}
    team = set(db.scalars(select(K.election_id).where(K.user_id == user.id)))
    s = select(E).order_by(func.coalesce(E.opens_at, E.created_at).desc()).limit(100)
    items = [short(db, e, user, mine) | {"on_committee": e.id in team} for e in db.scalars(s) if boss or e.id in team or e.status not in ("draft", "pending")]
    of = lambda *s: sum(1 for x in items if x["status"] in s)  # noqa: E731
    done = [x for x in items if x["status"] == "published" and x["voters"]]
    return {"items": items, "can_manage": boss, "enabled": el.is_on(db), "stats": {"total": len(items), "upcoming": of("scheduled"), "active": of("open"), "checking": of("closed", "verifying"), "completed": of("published"), "members": len(active_members(db)),
            "participation": round(100 * sum(x["votes"] for x in done) / sum(x["voters"] for x in done)) if done else None, "my_votes": sum(1 for x in items if x["voted"])}}


@router.get("/options")
def options(_: User = Depends(CAN), db: Session = Depends(get_db)):
    """Offices and people to choose from."""
    return {"offices": [{"id": o.id, "name": o.name, "seats": o.seats} for o in db.scalars(select(O).where(O.is_active).order_by(O.position, O.name))],
            "people": [{"id": u.id, "name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else ""} for u in sorted(active_members(db), key=lambda u: u.full_name)]}


@router.get("/leadership")
def leadership(_: User = Depends(viewer), db: Session = Depends(get_db)):
    """The leaders now and the teams of earlier years."""
    from ...services.leaders import public_leaders
    t, L = local_now(db).date(), m.Leader
    rows = list(db.scalars(select(L).where(or_(L.is_published, L.election_id.is_not(None))).order_by(L.position, L.name)))
    row = lambda x: {"id": x.id, "name": x.name, "role_title": x.role_title, "start_date": x.start_date, "end_date": x.end_date, "elected": bool(x.election_id)}  # noqa: E731
    today = [row(x) for x in rows if not x.end_date or x.end_date >= t]
    known = {x["name"].strip().lower() for x in today}
    today += [{"id": x["id"], "name": x["name"], "role_title": x["role_title"], "start_date": None, "end_date": None, "elected": False} for x in public_leaders(db) if x["name"].strip().lower() not in known]
    return {"now": today, "earlier": sorted((row(x) for x in rows if x.end_date and x.end_date < t), key=lambda x: x["end_date"], reverse=True)}


@router.get("/leadership/{lid}")
def appointment(lid: UUID, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """The facts for an appointment letter. Only for the leader and for people who manage elections."""
    x = db.get(m.Leader, lid)
    if not x or not x.election_id or not (manages(user) or x.user_id == user.id):
        raise HTTPException(404, "There is no such appointment.")
    e = db.get(E, x.election_id)
    p = db.scalar(select(P).where(P.election_id == e.id, P.office_id == x.office_id)) if x.office_id else None
    return {"name": x.name, "role_title": x.role_title, "start_date": x.start_date, "end_date": x.end_date, "election": e.title, "decided_on": e.published_at, "responsibilities": p.responsibilities if p else ""}


# ---------------------------------------------------------------- files
@router.post("/files", status_code=201)
def upload(file: UploadFile = File(), user: User = Depends(viewer), db: Session = Depends(get_db)):
    """A photo or a document of a candidate. Without a candidate it is deleted after two days."""
    rate_limit(db, f"files:{user.id}", 30, 3600)
    f = m.PrivateFile(kind="election", created_by=user.id, **files.store(file, "elections", files.sniff_document, "Upload a PDF, Word, Excel, PowerPoint, JPG or PNG file. Files with macros are not accepted."))
    db.add(f)
    db.commit()
    return {"id": f.id, "name": f.file_name, "image": f.file_mime.startswith("image/")}


@router.get("/files/{fid}")
def open_file(fid: UUID, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    f = db.get(m.PrivateFile, fid)
    ok = bool(f and f.kind == "election" and f.created_by == user.id)
    if f and f.kind == "election" and not ok:
        for c in db.scalars(select(C).where(C.user_id == f.created_by)):
            e = db.get(E, db.get(P, c.position_id).election_id)
            if (c.photo_id == fid and c.status == "approved") or ((c.photo_id == fid or str(fid) in c.document_ids) and (on_committee(db, e, user) or manages(user)) and not is_candidate(db, e, user)):
                ok = True
    if not ok:
        raise HTTPException(404, "There is no file here.")
    return files.send_file(f, request)


@router.get("/{eid}")
def election(eid: UUID, user: User = Depends(viewer), db: Session = Depends(get_db)):
    return out(db, find(db, eid, user), user)


# ---------------------------------------------------------------- preparing
def fill(db: Session, e, body: ElectionIn):
    people = {u.id: u for u in active_members(db)}
    if set(body.committee) - set(people):
        raise HTTPException(422, {"field": "committee", "message": "Choose active members for the committee."})
    offices = {o.id: o for o in db.scalars(select(O).where(O.is_active))}
    if {o.office_id for o in body.offices} - set(offices):
        raise HTTPException(422, {"field": "offices", "message": "Choose offices from the list."})
    for k, v in body.model_dump(exclude={"offices", "committee"}).items():
        setattr(e, k, v)
    e.status, e.submitted_by = "draft", None
    db.add(e)
    db.flush()
    for x in (*positions(db, e), *committee(db, e)):
        db.delete(x)
    db.flush()
    for i, s in enumerate(body.offices):
        o = offices[s.office_id]
        db.add(P(election_id=e.id, office_id=o.id, position=i, title=o.name, seats=s.seats, **{k: getattr(o, k) for k in ("description", "responsibilities", "requirements", "rules", "term_months", "min_months")}))
    db.add_all(K(election_id=e.id, user_id=u) for u in dict.fromkeys(body.committee))
    db.flush()


@router.post("", status_code=201)
def create(body: ElectionIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    e = E()
    fill(db, e, body)
    record(db, request, user, e, "created")
    db.commit()
    return out(db, e, user)


@router.put("/{eid}")
def change(eid: UUID, body: ElectionIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    e = manage(db, eid, user)
    need(e, "draft", "pending", text="The rules and offices cannot change any more. Cancel this election and make a new one.")
    fill(db, e, body)
    record(db, request, user, e, "changed")
    db.commit()
    return out(db, e, user)


@router.post("/{eid}/submit")
def submit(eid: UUID, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    e = manage(db, eid, user)
    need(e, "draft")
    if e.opens_at <= now():
        raise HTTPException(409, "The dates of this election are in the past. Change them first.")
    e.status, e.submitted_by = "pending", user.id
    notify(db, [u for u in el.managers(db) if u.id != user.id], "An election waits for your approval", e.title, URL)
    record(db, request, user, e, "submitted")
    db.commit()
    return out(db, e, user)


@router.post("/{eid}/approve")
def approve(eid: UUID, body: ApproveIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """A second leader confirms the dates, and records when and where the choir approved these rules."""
    e = manage(db, eid, user)
    need(e, "pending")
    if e.submitted_by == user.id:
        raise HTTPException(403, "You prepared this election, so another leader must approve it.")
    if body.approved_on > local_now(db).date():
        raise HTTPException(422, {"field": "approved_on", "message": "This day is in the future."})
    if e.opens_at <= now():
        raise HTTPException(409, "The dates of this election are in the past. Change them first.")
    e.status, e.approved_by, e.rules_approved_on, e.rules_reference = "scheduled", user.id, body.approved_on, body.reference
    record(db, request, user, e, "approved", f"{body.approved_on}, {body.reference}")
    notify(db, active_members(db), "A new election is announced", e.title, URL)
    db.commit()
    el.sync_all(db)
    return out(db, e, user)


@router.post("/{eid}/return")
def give_back(eid: UUID, body: ReasonIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    e = manage(db, eid, user)
    need(e, "pending")
    who, e.status, e.submitted_by = e.submitted_by, "draft", None
    notify(db, [u for u in (db.get(User, who),) if u], "Your election was returned", f"{e.title}: {body.reason}", URL)
    record(db, request, user, e, "returned", body.reason)
    db.commit()
    return out(db, e, user)


@router.post("/{eid}/cancel")
def cancel(eid: UUID, body: ReasonIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """A draft disappears. Everything later stays as cancelled with its reason. After the end of the vote nobody can cancel it."""
    e = manage(db, eid, user)
    need(e, "draft", "pending", "scheduled", "open", text="This election is over. It cannot be cancelled.")
    old = e.status
    record(db, request, user, e, "cancelled", body.reason)
    if old == "draft":
        db.delete(e)
        db.commit()
        return {"deleted": True}
    e.status = "cancelled"
    if old != "pending":
        notify(db, active_members(db), "An election was cancelled", f"{e.title}: {body.reason}", URL)
    db.commit()
    return out(db, e, user)


# ---------------------------------------------------------------- voters
@router.get("/{eid}/voters")
def voter_list(eid: UUID, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """Before the vote: who may take part and why not. Later: the fixed list. Who has voted is shown only after the end, so nobody can be pushed."""
    e = find(db, eid, user)
    if not (manages(user) or on_committee(db, e, user)) or is_candidate(db, e, user):
        raise HTTPException(403, "Only the election committee can do this.")
    voice = lambda u: u.section.name if u and u.section else ""  # noqa: E731
    if e.status in ("draft", "pending", "scheduled"):
        hand = {str(x["user_id"]) for x in e.excluded}
        return {"fixed": False, "items": sorted(({"id": u.id, "name": u.full_name, "voice": voice(u), "reason": r, "by_hand": str(u.id) in hand} for u, r in el.why_not(db, e).items()), key=lambda x: x["name"])}
    over, rows = e.status in ("closed", "verifying", "published"), []
    for v in db.scalars(select(V).where(V.election_id == e.id)):
        u = db.get(User, v.user_id) if v.user_id else None
        rows.append({"id": v.id, "name": u.full_name if u else "–", "voice": voice(u), **({"voted": v.voted} if over else {})})
    return {"fixed": True, "items": sorted(rows, key=lambda x: x["name"])}


@router.post("/{eid}/voters")
def exclude(eid: UUID, body: ExcludeIn, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """The committee takes a person off the list with a reason, or puts the person back."""
    e = officer(db, eid, user)
    need(e, "scheduled", text="The list of voters can change only between the approval and the opening of the vote.")
    who = next((u for u in active_members(db) if u.id == body.user_id), None)
    if not who:
        raise HTTPException(422, "Choose an active member.")
    e.excluded = [x for x in e.excluded if str(x["user_id"]) != str(who.id)] + ([{"user_id": str(who.id), "reason": body.reason}] if body.reason else [])
    record(db, request, user, e, "voter_removed" if body.reason else "voter_added", f"{who.full_name}{': ' if body.reason else ''}{body.reason}")
    if body.reason:
        notify(db, [who], "You are not on the list of voters", f"{e.title}: {body.reason}", URL)
    db.commit()
    return voter_list(eid, user, db)


# ---------------------------------------------------------------- candidates
def names_open(e):
    if e.status != "scheduled" or not e.nominate_from or not e.nominate_from <= now() < e.nominate_until:
        raise HTTPException(409, "Candidates can be named only between the dates of this election.")


def may_stand(db: Session, e, p, who: User):
    if on_committee(db, e, who):
        raise HTTPException(422, {"field": "user_id", "message": "A person of the election committee cannot be a candidate."})
    if who.id not in {u.id for u in el.voters(db, e)} or (p.min_months and not (who.joined_on and who.joined_on <= el.back(db, p.min_months))):
        raise HTTPException(422, {"field": "user_id", "message": "By the rules, this person cannot be a candidate for this office."})


def office_of(db: Session, e, pid: UUID):
    p = db.get(P, pid)
    if not p or p.election_id != e.id:
        raise HTTPException(422, {"field": "position_id", "message": "Choose an office."})
    return p


@router.get("/{eid}/people")
def people(eid: UUID, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """Names of the members who may be proposed."""
    e = find(db, eid, user)
    team = {k.user_id for k in committee(db, e)}
    return [{"id": u.id, "name": u.full_name} for u in sorted(el.voters(db, e), key=lambda u: u.full_name) if u.id not in team and u.id != user.id]


@router.post("/{eid}/propose")
def propose(eid: UUID, body: NameIn, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """A member proposes somebody. The person sees it and says yes or no; before that nobody else is told."""
    rate_limit(db, f"propose:{user.id}", 20, 3600)
    e = find(db, eid, user, True)
    names_open(e)
    if not e.others_nominate:
        raise HTTPException(403, "In this election each person stands without being proposed.")
    p, who = office_of(db, e, body.position_id), db.get(User, body.user_id)
    if not who:
        raise HTTPException(422, {"field": "user_id", "message": "Choose a person."})
    may_stand(db, e, p, who)
    if db.scalar(select(C).where(C.position_id == p.id, C.user_id == who.id)):
        raise HTTPException(409, "This person is already named for this office.")
    db.add(C(position_id=p.id, user_id=who.id, name=who.full_name, nominated_by=user.id, status="asked"))
    notify(db, [who], "Somebody proposed you for an office", f"{p.title}. {e.title}", URL)
    record(db, request, user, e, "proposed", f"{p.title}: {who.full_name}")
    db.commit()
    return out(db, e, user)


@router.post("/{eid}/stand")
def stand(eid: UUID, body: CandidateIn, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """A person stands for an office, says yes to a proposal, or corrects what the committee asked for."""
    e = find(db, eid, user, True)
    p = office_of(db, e, body.position_id)
    c = db.scalar(select(C).where(C.position_id == p.id, C.user_id == user.id))
    if not (c and c.status == "info" and e.status == "scheduled"):
        names_open(e)
    if c and c.status not in ("asked", "submitted", "info", "withdrawn"):
        raise HTTPException(409, "The committee is working on your application or has decided. Ask the committee if something must change.")
    if (not c or not c.nominated_by) and not e.self_nomination:
        raise HTTPException(403, "In this election another member must propose you.")
    may_stand(db, e, p, user)
    if not body.texts.get("motivation") or not body.texts.get("manifesto"):
        raise HTTPException(422, {"field": "motivation" if not body.texts.get("motivation") else "manifesto", "message": "Please write this text."})
    if e.documents_needed and not body.document_ids:
        raise HTTPException(422, {"field": "document_ids", "message": "This election asks for a document."})
    for i in {*body.document_ids, *([body.photo_id] if body.photo_id else [])}:
        f = db.get(m.PrivateFile, i)
        if not f or f.kind != "election" or f.created_by != user.id or (i == body.photo_id and not f.file_mime.startswith("image/")):
            raise HTTPException(422, {"field": "photo_id" if i == body.photo_id else "document_ids", "message": "Upload the file again."})
    c = c or C(position_id=p.id, user_id=user.id, name=user.full_name)
    c.name, c.profile, c.photo_id, c.document_ids, c.status, c.reason = user.full_name, body.texts, body.photo_id, [str(x) for x in body.document_ids], "submitted", ""
    db.add(c)
    notify(db, [db.get(User, k.user_id) for k in committee(db, e)], "A candidate waits for the committee", f"{p.title}: {c.name}", URL)
    record(db, request, user, e, "candidate", f"{p.title}: {c.name}")
    db.commit()
    return out(db, e, user)


def candidate_of(db: Session, e, cid: UUID):
    c = next((x for x in candidates(db, e) if x.id == cid), None)
    if not c:
        raise HTTPException(404, "There is no such candidate.")
    return c


@router.post("/{eid}/candidates/{cid}/withdraw")
def withdraw(eid: UUID, cid: UUID, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """The person says no to a proposal or does not want to stand any more."""
    e = find(db, eid, user, True)
    c = candidate_of(db, e, cid)
    if c.user_id != user.id:
        raise HTTPException(404, "There is no such candidate.")
    need(e, "scheduled", "open", text="The vote is over, so a candidate cannot withdraw here. Speak with the committee.")
    c.status = "withdrawn"
    record(db, request, user, e, "withdrawn", c.name)
    db.commit()
    return out(db, e, user)


WORD = {"info": "The committee asks you for more information", "approved": "You are a candidate now", "rejected": "The committee did not accept your application", "withdrawn": "The committee took your name off the list"}


@router.post("/{eid}/candidates/{cid}/decide")
def decide(eid: UUID, cid: UUID, body: DecideIn, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    e = officer(db, eid, user)
    need(e, "scheduled", *(["open"] if body.status == "withdrawn" else []), text="The list of candidates is fixed when the vote opens.")
    c = candidate_of(db, e, cid)
    if c.status in ("asked", "withdrawn") or (body.status == "withdrawn" and c.status != "approved") or (c.status == "approved" and body.status != "withdrawn"):
        raise HTTPException(409, "This is not possible for this candidate now.")
    if body.status in ("info", "rejected", "withdrawn") and len(body.reason) < 3:
        raise HTTPException(422, {"field": "reason", "message": "Write the reason. The candidate reads it."})
    p = db.get(P, c.position_id)
    if body.status == "approved":
        may_stand(db, e, p, db.get(User, c.user_id))
    c.status, c.reason = body.status, body.reason
    if body.status in WORD:
        notify(db, [db.get(User, c.user_id)], WORD[body.status], f"{p.title}. {body.reason}".strip(), URL)
    record(db, request, user, e, f"candidate_{body.status}", f"{p.title}: {c.name}{'. ' if body.reason else ''}{body.reason}")
    db.commit()
    return out(db, e, user)


# ---------------------------------------------------------------- campaign
@router.get("/{eid}/posts")
def posts(eid: UUID, user: User = Depends(viewer), db: Session = Depends(get_db)):
    e = find(db, eid, user)
    official = (manages(user) or on_committee(db, e, user)) and not is_candidate(db, e, user)
    rows = db.execute(select(W, C).join(C, C.id == W.candidate_id).join(P, P.id == C.position_id).where(P.election_id == e.id).order_by(W.created_at.desc()).limit(200))
    return [{"id": w.id, "candidate_id": c.id, "name": c.name, "photo": photo(c), "body": w.body, "status": w.status, "reason": w.reason, "created_at": w.created_at, "mine": c.user_id == user.id, **({"reports": w.reports} if official else {})}
            for w, c in rows if (w.status == "published" and c.status == "approved") or c.user_id == user.id or official]


@router.post("/{eid}/posts", status_code=201)
def write_post(eid: UUID, body: PostIn, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """The campaign ends when the vote opens."""
    rate_limit(db, f"campaign:{user.id}", 10, 86400)
    e = find(db, eid, user)
    c = next((x for x in candidates(db, e, "approved") if x.user_id == user.id), None)
    if not c or e.status != "scheduled":
        raise HTTPException(403, "Only approved candidates can write here, until the vote opens.")
    db.add(W(candidate_id=c.id, body=body.body, status="waiting" if e.check_posts else "published"))
    if e.check_posts:
        notify(db, [db.get(User, k.user_id) for k in committee(db, e)], "A campaign message waits for the committee", c.name, URL)
    db.commit()
    return posts(eid, user, db)


@router.post("/{eid}/posts/{wid}/decide")
def decide_post(eid: UUID, wid: UUID, body: PostDecideIn, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    e, w = officer(db, eid, user), db.get(W, wid)
    if not w or w.candidate_id not in {c.id for c in candidates(db, e)}:
        raise HTTPException(404, "There is no such message.")
    if body.status == "removed" and len(body.reason) < 3:
        raise HTTPException(422, {"field": "reason", "message": "Write the reason. The candidate reads it."})
    w.status, w.reason, w.reports = body.status, body.reason, 0
    c = db.get(C, w.candidate_id)
    if body.status == "removed":
        notify(db, [u for u in (db.get(User, c.user_id),) if u], "The committee removed a campaign message", body.reason, URL)
    record(db, request, user, e, f"message_{body.status}", f"{c.name}{'. ' if body.reason else ''}{body.reason}")
    db.commit()
    return posts(eid, user, db)


@router.post("/{eid}/posts/{wid}/report")
def report_post(eid: UUID, wid: UUID, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """A member tells the committee about a bad message. The name is not kept."""
    rate_limit(db, f"report:{wid}:{user.id}", 1, 86400 * 30)
    e, w = find(db, eid, user), db.get(W, wid)
    if not w or w.status != "published" or w.candidate_id not in {c.id for c in candidates(db, e)}:
        raise HTTPException(404, "There is no such message.")
    w.reports += 1
    notify(db, [db.get(User, k.user_id) for k in committee(db, e)], "A member reported a campaign message", e.title, URL)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- the vote
@router.post("/{eid}/open")
def open_vote(eid: UUID, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """Only needed when the opening time has passed but something was missing."""
    e = officer(db, eid, user)
    need(e, "scheduled")
    if e.opens_at > now():
        raise HTTPException(409, "The vote opens by itself at the planned time.")
    if e.ends_at <= now():
        raise HTTPException(409, "The planned end is over. Change the end of the vote first.")
    if p := el.problems(db, e):
        raise HTTPException(409, p[0])
    el.open_now(db, e, user)
    db.commit()
    return out(db, e, user)


@router.post("/{eid}/vote")
def vote(eid: UUID, body: VoteIn, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """Everything is saved together or not at all. No log says anything about the choices. The number is shown only once."""
    rate_limit(db, f"vote:{user.id}", 30, 3600)
    e = find(db, eid, user, True)  # one ballot after the other
    if e.status != "open" or e.ends_at <= now():
        raise HTTPException(409, "The vote is not open.")
    pos, ready = positions(db, e), {c.id: c.position_id for c in candidates(db, e, "approved")}
    if set(body.choices) != {p.id for p in pos}:
        raise HTTPException(422, "Answer for each office. You can also leave an office empty on purpose.")
    for p in pos:
        x = body.choices[p.id]
        if len(set(x)) != len(x) or len(x) > (p.seats if e.method == "seats" else 1):
            raise HTTPException(422, {"field": str(p.id), "message": "You chose too many people for this office."})
        if any(ready.get(c) != p.id for c in x):
            raise HTTPException(422, {"field": str(p.id), "message": "The list of candidates changed. Load the page again."})
    if not db.execute(update(V).where(V.election_id == e.id, V.user_id == user.id, ~V.voted).values(voted=True).returning(V.id)).scalar():
        raise HTTPException(409, "You have already voted, or you are not on the list of voters.")
    ref = el.put_ballot(db, e, {str(k): [str(i) for i in v] for k, v in body.choices.items()})
    notify(db, [user], "Your vote is recorded", e.title, URL)
    db.commit()
    return {"ref": ref, "election": out(db, e, user)}


@router.post("/{eid}/close")
def close(eid: UUID, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """Before the planned end only when everybody has voted."""
    e = officer(db, eid, user)
    need(e, "open")
    a, v = turnout(db, e)
    if v < a:
        raise HTTPException(409, "The vote ends by itself at the planned time. It can end earlier only when everybody has voted.")
    el.close_now(db, e, user)
    db.commit()
    return out(db, e, user)


@router.post("/{eid}/extend")
def extend(eid: UUID, body: ExtendIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """A later end, or a new opening before the ballots are counted. Always with a reason that everybody can read."""
    e = manage(db, eid, user)
    need(e, "scheduled", "open", "closed", text="The ballots are already counted, so the vote cannot open again.")
    if body.ends_at <= max(now() + timedelta(minutes=30), e.ends_at) or body.ends_at > now() + timedelta(days=31):
        raise HTTPException(422, {"field": "ends_at", "message": "Choose a later end, at least 30 minutes and at most 31 days from now."})
    again = e.status == "closed"
    e.ends_at = body.ends_at
    if again:
        e.status, e.seal = "open", ""
    record(db, request, user, e, "reopened" if again else "extended", f"{body.ends_at:%Y-%m-%d %H:%M} UTC. {body.reason}")
    notify(db, active_members(db), "The end of the vote has changed", f"{e.title}: {body.reason}", URL)
    db.commit()
    return out(db, e, user)


# ---------------------------------------------------------------- check and result
@router.get("/{eid}/check")
def check(eid: UUID, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """The state of the election for the committee: numbers, checks and the official record. Never a choice of a person."""
    e = find(db, eid, user)
    if not (manages(user) or on_committee(db, e, user)) or is_candidate(db, e, user):
        raise HTTPException(403, "Only the election committee can do this.")
    a, v = turnout(db, e)
    voices = [{"name": n or "–", "voters": x, "votes": y} for n, x, y in db.execute(select(m.VocalSection.name, func.count(), func.count().filter(V.voted)).select_from(V).join(User, User.id == V.user_id).outerjoin(m.VocalSection, m.VocalSection.id == User.section_id)
                                                                                    .where(V.election_id == e.id).group_by(m.VocalSection.name).order_by(m.VocalSection.name))]
    L = m.ElectionLog
    return {"voters": a, "votes": v, "voices": [x for x in voices if x["voters"] >= el.FEW], "checks": el.checks(db, e) if e.status not in ("draft", "pending", "scheduled", "cancelled") else [],
            "log": [{"number": x.number, "action": x.action, "detail": x.detail, "by": x.by_name, "at": x.at} for x in db.scalars(select(L).where(L.election_id == e.id).order_by(L.number.desc()))]}


@router.post("/{eid}/count")
def start_check(eid: UUID, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """The first count, or a recount. A recount clears the decisions of the committee."""
    e = officer(db, eid, user)
    need(e, "closed", "verifying", text="The ballots are counted after the end of the vote.")
    bad = [c["name"] for c in el.checks(db, e) if not c["ok"] and c["name"] not in ("Every ballot can be read", "A new count gives the same result")]
    if bad:
        record(db, request, user, e, "check_failed", "; ".join(bad))
        db.commit()
        raise HTTPException(409, f"The check found a problem: {bad[0]}. Do not publish a result.")
    again, e.result = e.status == "verifying", el.count(db, e)
    e.status = "verifying"
    for k in committee(db, e):
        k.decision, k.note, k.decided_at = "", "", None
    record(db, request, user, e, "recounted" if again else "counted")
    db.commit()
    return out(db, e, user)


@router.post("/{eid}/judge")
def judge(eid: UUID, body: JudgeIn, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """Each person of the committee approves the result or objects."""
    e = officer(db, eid, user)
    need(e, "verifying")
    k = db.get(K, (e.id, user.id))
    if not k:
        raise HTTPException(403, "Only the election committee can do this.")
    if body.decision == "no" and len(body.note) < 3:
        raise HTTPException(422, {"field": "note", "message": "Write the reason of your objection."})
    k.decision, k.note, k.decided_at = body.decision, body.note, now()
    record(db, request, user, e, "result_approved" if body.decision == "yes" else "result_objected", body.note)
    db.commit()
    return out(db, e, user)


@router.post("/{eid}/publish")
def publish(eid: UUID, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    """More than half of the committee must approve and nobody may object. The result must be the same in a new count."""
    e = officer(db, eid, user)
    need(e, "verifying", text="First the committee counts and checks the ballots.")
    team = committee(db, e)
    yes = sum(k.decision == "yes" for k in team)
    if any(k.decision == "no" for k in team):
        raise HTTPException(409, "A person of the committee objects. Solve this first, or count again.")
    if yes < 2 or yes * 2 <= len(team):
        raise HTTPException(409, "At least two people and more than half of the committee must approve the result first.")
    if not all(c["ok"] for c in el.checks(db, e) if c["name"] != "Every ballot can be read"):
        raise HTTPException(409, "The check found a problem. Do not publish a result.")
    e.status, e.published_at = "published", now()
    record(db, request, user, e, "published")
    notify(db, active_members(db), "The result of the election is published", e.title, URL)
    db.commit()
    return out(db, e, user)


@router.post("/{eid}/runoff", status_code=201)
def runoff(eid: UUID, body: RunoffIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """A second vote between the people with the same number of votes. Rules, voters and committee stay the same."""
    e = manage(db, eid, user)
    need(e, "published", text="First publish the result.")
    ties = [p for p in e.result["positions"] if p["tie"]]
    if not ties or e.result["hidden"]:
        raise HTTPException(409, "There is no equal number of votes to decide.")
    if db.scalar(select(E.id).where(E.parent_id == e.id, E.status != "cancelled")):
        raise HTTPException(409, "There is already a second vote for this election.")
    if not now() - timedelta(minutes=5) <= body.opens_at < body.ends_at <= body.opens_at + timedelta(days=31) or body.ends_at - body.opens_at < timedelta(hours=1):
        raise HTTPException(422, {"field": "ends_at", "message": "The vote must last at least one hour and at most 31 days."})
    r = E(title=f"{e.title} (2)"[:200], status="scheduled", method="single", opens_at=body.opens_at, ends_at=body.ends_at, parent_id=e.id,
          **{k: getattr(e, k) for k in ("description", "rules", "min_months", "min_attendance", "quorum", "check_posts", "excluded", "submitted_by", "approved_by", "rules_approved_on", "rules_reference")})
    db.add(r)
    db.flush()
    db.add_all(K(election_id=r.id, user_id=k.user_id) for k in committee(db, e))
    olds = {str(p.id): p for p in positions(db, e)}
    people_ = {(str(c.position_id), c.name): c for c in candidates(db, e, "approved")}
    for i, t in enumerate(ties):
        o = olds[t["id"]]
        p = P(election_id=r.id, position=i, seats=max(1, o.seats - sum(c["elected"] for c in t["candidates"])), **{k: getattr(o, k) for k in ("office_id", "title", "description", "responsibilities", "requirements", "rules", "term_months", "min_months")})
        db.add(p)
        db.flush()
        db.add_all(C(position_id=p.id, status="approved", **{k: getattr(c, k) for k in ("user_id", "nominated_by", "name", "profile", "photo_id", "document_ids")}) for n in t["tie"] if (c := people_.get((t["id"], n))))
    record(db, request, user, r, "runoff", e.title)
    record(db, request, user, e, "runoff_planned")
    notify(db, active_members(db), "There will be a second vote", r.title, URL)
    db.commit()
    el.sync(db, r)
    return out(db, r, user)


# ---------------------------------------------------------------- the new leaders
@router.post("/{eid}/terms")
def terms(eid: UUID, body: TermsIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """Writes the elected people into the leadership of the choir. It gives nobody a right in CIMS: a leader does that on purpose under Staff accounts."""
    e = manage(db, eid, user)
    need(e, "published", text="First publish the result.")
    r, L = e.result, m.Leader
    if r["hidden"] or not r["valid"]:
        raise HTTPException(409, "Too few people voted, so by the rules nobody is elected.")
    if db.scalar(select(L.id).where(L.election_id == e.id)):
        raise HTTPException(409, "The new leaders of this election are already recorded.")
    by_id, pos, new = {str(c.id): c for c in candidates(db, e)}, {str(p.id): p for p in positions(db, e)}, []
    for x in r["positions"]:
        p = pos[x["id"]]
        won = [by_id[c["id"]] for c in x["candidates"] if c["elected"]]
        if won and body.end_previous and p.office_id and not e.parent_id:
            db.execute(update(L).where(L.office_id == p.office_id, or_(L.end_date.is_(None), L.end_date >= body.starts_on)).values(end_date=body.starts_on - timedelta(days=1)))
        y, mo = divmod(body.starts_on.year * 12 + body.starts_on.month - 1 + p.term_months, 12)
        end = date(y, mo + 1, min(body.starts_on.day, 28)) - timedelta(days=1)
        new += [L(name=c.name[:120], role_title=p.title, start_date=body.starts_on, end_date=end, position=p.position, is_published=body.publish, user_id=c.user_id, office_id=p.office_id, election_id=e.id) for c in won]
    if not new:
        raise HTTPException(409, "Nobody is elected in this election.")
    db.add_all(new)
    notify(db, [u for x in new if (u := db.get(User, x.user_id) if x.user_id else None)], "Congratulations, you are elected", e.title, URL)
    record(db, request, user, e, "leaders_recorded", ", ".join(f"{x.role_title}: {x.name}" for x in new))
    db.commit()
    return out(db, e, user)


# ---------------------------------------------------------------- reports
@router.get("/{eid}/report.csv")
def report(eid: UUID, request: Request, kind: Literal["results", "candidates", "participation", "record"] = "results", user: User = Depends(viewer), db: Session = Depends(get_db)):
    """For the committee and the people who manage elections. A result only after its publication."""
    e = find(db, eid, user)
    if not (manages(user) or on_committee(db, e, user)) or is_candidate(db, e, user):
        raise HTTPException(403, "Only the election committee can do this.")
    title = {p.id: p.title for p in positions(db, e)}
    if kind == "results":
        need(e, "published", text="First publish the result.")
        head, rows = ["Office", "Seats", "Candidate", "Votes", "Elected", "Valid", "Invalid", "Left empty"], [[p["title"], p["seats"], c["name"], c["votes"], "Yes" if c["elected"] else "", p["valid"], p["invalid"], p["empty"]] for p in e.result["positions"] for c in p["candidates"]]
    elif kind == "candidates":
        head, rows = ["Office", "Candidate", "Status", "Reason"], [[title[c.position_id], c.name, c.status, c.reason] for c in candidates(db, e)]
    elif kind == "participation":
        d = voter_list(eid, user, db)
        head, rows = ["Name", "Voice", "Voted"], [[x["name"], x["voice"], ("Yes" if x["voted"] else "No") if "voted" in x else ""] for x in d["items"] if d["fixed"] or not x["reason"]]
    else:
        head, rows = ["Number", "Date", "Action", "Detail", "By", "Signature"], [[x.number, x.at.isoformat(timespec="seconds"), x.action, x.detail, x.by_name, x.signature] for x in db.scalars(select(m.ElectionLog).where(m.ElectionLog.election_id == e.id).order_by(m.ElectionLog.number))]
    audit(db, user, "report.exported", "report", f"election-{kind}", e.title, request=request)
    db.commit()
    return csv_file(f"cims-election-{kind}", head, rows)
