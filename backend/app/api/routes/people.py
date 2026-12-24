"""Own profile, member administration, staff accounts, roles, attendance and reports."""
import secrets
import string
from datetime import date, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator
from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import (audit, current_user, is_full_access, is_leader, is_member, jsonable, member, now, permissions_of, rate_limit, require)
from ...core.permissions import PERMISSIONS
from ...core.security import hash_password
from ...models import User
from ...services.accounts import end_sessions, full_access_count, give_role, send_verification, user_out
from ...services.emailer import send
from ...services.table import csv_file
from ...services.texts import say
from ...services.groups import leads, may_place, place
from ...services.notify import TOPICS, active_members, for_person, full_ids, is_alum, notify, reaches, users_with
from ...services.leaders import is_public_leader
from ...services.site import get_group, local_now
from .site import read_upload, store

router = APIRouter(tags=["People"])


# ---------------------------------------------------------------- own profile
class ProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    full_name: str = Field(min_length=3, max_length=120)
    phone: str = Field(default="", max_length=30, pattern=r"^(|\+?[0-9 ()\-]{7,30})$")
    email_updates: bool = False
    language: Literal["en", "rw", "fr", "sw"] = "en"
    public_text: str = Field(default="", max_length=400)
    public_photo: bool = True
    wedding_on: date | None = None
    wedding_greeting: Literal["no", "me", "choir"] = "no"
    preferred_name: str = Field(default="", max_length=80)
    date_of_birth: date | None = None
    birthday_visibility: Literal["choir", "leadership", "private"] = "private"
    show_birth_year: bool = False
    applicant_category: Literal["", "student", "graduate", "other"] = ""
    institution: str = Field(default="", max_length=160)
    college: str = Field(default="", max_length=160)
    department: str = Field(default="", max_length=160)
    programme: str = Field(default="", max_length=160)
    year_of_study: int | None = Field(default=None, ge=1, le=10)
    student_number: str = Field(default="", max_length=60)
    graduation_year: int | None = Field(default=None, ge=1950, le=2100)
    occupation: str = Field(default="", max_length=160)
    address: str = Field(default="", max_length=240)
    emergency_contact: str = Field(default="", max_length=240)
    vocal_range: str = Field(default="", max_length=40)
    interests: str = Field(default="", max_length=2000)
    biography: str = Field(default="", max_length=2000)
    free_times: list[Annotated[str, Field(pattern=r"^[0-6]-(morning|afternoon|evening)$")]] | None = Field(default=None, max_length=21)

    @field_validator("date_of_birth")
    @classmethod
    def dob(cls, v):
        if v and not (date(1920, 1, 1) <= v <= date.today() - timedelta(days=365 * 10)):
            raise ValueError("Check the date of birth")
        return v

    @model_validator(mode="after")
    def only_relevant(self):
        """Do not keep academic details that do not belong to the chosen category."""
        if self.applicant_category != "student":
            self.college = self.department = self.programme = self.student_number = ""
            self.year_of_study = None
        if self.applicant_category != "graduate":
            self.graduation_year = None
        if self.applicant_category not in ("student", "graduate"):
            self.institution = ""
        return self


USER_FIELDS = ("full_name", "phone", "email_updates", "language", "public_text", "public_photo")
OFFICIAL = ("full_name",)  # of an approved member: a leader accepts a change. A birthday stays private, so nobody checks it


def completion(u: User) -> dict:
    p = u.profile
    checks = {"Phone number": bool(u.phone), "Photo": bool(u.photo_id), "Date of birth": bool(p and p.date_of_birth),
              "Student, graduate or other": bool(p and p.applicant_category), "Vocal range": bool(p and p.vocal_range),
              "Emergency contact": bool(p and p.emergency_contact)}
    if p and p.applicant_category in ("student", "graduate"):
        checks["Institution"] = bool(p.institution)
    done = sum(checks.values())
    return {"percent": round(done * 100 / len(checks)), "missing": [k for k, v in checks.items() if not v]}


@router.get("/profile")
def my_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = jsonable(user.profile, hide=("created_at", "updated_at", "user_id")) if user.profile else {}
    return {**{k: getattr(user, k) for k in USER_FIELDS}, **d, "photo_id": user.photo_id, "completion": completion(user), "is_public": is_public_leader(user),
            "changes": {q.field: q.new for q in db.scalars(select(m.ChangeRequest).where(m.ChangeRequest.user_id == user.id, m.ChangeRequest.status == "waiting"))}}


def ask_changes(db: Session, user: User, values: dict) -> list[str]:
    """Takes the official details out of `values` and sends them to a leader instead."""
    Q, asked = m.ChangeRequest, []
    for k in OFFICIAL:
        old = getattr(user if k in USER_FIELDS else user.profile, k)
        new = values[k]
        waiting = db.scalar(select(Q).where(Q.user_id == user.id, Q.field == k, Q.status == "waiting"))
        if new == old:
            if waiting:
                db.delete(waiting)
            continue
        values[k] = old
        asked.append(k)
        if waiting:
            waiting.new = str(new)
        else:
            db.add(Q(user_id=user.id, field=k, old=str(old), new=str(new)))
            notify(db, [u for u in users_with(db, "members.manage") if u.id != user.id], f"Change to approve: {user.full_name}", "", "/dashboard/admin/members")
    return asked


@router.put("/profile")
def save_profile(body: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.profile = user.profile or m.MemberProfile()
    values = body.model_dump()
    if values["free_times"] is None:  # older pages do not send it
        values.pop("free_times")
    asked = ask_changes(db, user, values) if is_member(user) and not is_full_access(user) else []
    for k, v in values.items():
        setattr(user if k in USER_FIELDS else user.profile, k, v)
    db.commit()
    return {"completion": completion(user), "asked": asked, **{k: getattr(user if k in USER_FIELDS else user.profile, k) for k in OFFICIAL}}


@router.post("/profile/photo")
def photo(file: UploadFile = File(), user: User = Depends(current_user), db: Session = Depends(get_db)):
    rate_limit(db, f"photo:{user.id}", 10, 3600)
    a = store(db, read_upload(file), file.filename or "", user, title=user.full_name, alt_text=user.full_name, category="profile", is_public=False)
    if user.photo_id and (old := db.get(m.MediaAsset, user.photo_id)):
        old.deleted_at = now()
    user.photo_id = a.id
    db.commit()
    return {"photo_id": a.id}


# ---------------------------------------------------------------- member dashboard
@router.get("/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    from .birthdays import birthdays_for
    perms = permissions_of(user)
    d: dict = {"user": user_out(user), "completion": completion(user)}
    last = db.scalar(select(m.MembershipEvent).where(m.MembershipEvent.user_id == user.id).order_by(m.MembershipEvent.created_at.desc()))
    d["status_note"] = last.note if last else ""
    lay = db.get(m.DashboardLayout, user.id)
    d["layout"] = lay.layout if lay else {"order": [], "hidden": []}
    if "content.manage" in perms:
        d["pages_waiting"] = db.scalar(select(func.count()).select_from(m.PageProposal).where(m.PageProposal.status == "waiting"))
    if is_member(user):
        E = m.Event
        d["events"] = [jsonable(e, hide=("description",)) for e in db.scalars(
            select(E).where(E.status == "published", E.starts_at >= now() - timedelta(hours=3), for_person(E, user))
            .order_by(E.starts_at).limit(5))]
        d["attendance"] = dict(db.execute(select(m.AttendanceRecord.status, func.count()).where(m.AttendanceRecord.user_id == user.id, m.AttendanceRecord.status.in_(m.COUNTED))
                                          .group_by(m.AttendanceRecord.status)).all())
        d["birthdays"] = birthdays_for(db, user, 30)
        from .site import visible_news
        d["announcements"] = [{"title": n.title, "summary": n.summary, "slug": n.slug} for n in
                              db.scalars(visible_news(db, True).where(m.NewsPost.kind == "announcement").limit(4))]
        A, T = m.TaskAssignee, m.Task
        d["tasks"] = [{"id": t.id, "title": t.title, "due_on": t.due_on, "status": t.status, "overdue": bool(t.due_on and t.due_on < local_now(db).date())}
                      for t in db.scalars(select(T).join(A, A.task_id == T.id).where(A.user_id == user.id, T.status.in_(["pending", "in_progress"]))
                                          .order_by(T.due_on.nulls_last()).limit(5))]
        answered = set(db.scalars(select(m.PollVoter.poll_id).where(m.PollVoter.user_id == user.id)))
        d["polls"] = [{"id": p.id, "title": p.title, "closes_at": p.closes_at} for p in db.scalars(select(m.Poll).where(m.Poll.status == "open", or_(m.Poll.closes_at.is_(None), m.Poll.closes_at > now()),
                                                                                                                  for_person(m.Poll, user))) if p.id not in answered]
        d["awards"] = [{"title": a.title, "kind": a.kind, "awarded_on": a.awarded_on} for a in db.scalars(select(m.Award).where(m.Award.user_id == user.id).order_by(m.Award.awarded_on.desc()).limit(3))]
    d["certificates"] = db.scalar(select(func.count()).select_from(m.Certificate).where(m.Certificate.user_id == user.id, m.Certificate.revoked_at.is_(None)))
    H = m.Handover
    d["handover"] = [{"office": h.office, "due_on": h.due_on, "write": h.outgoing_id == user.id and h.status == "writing"} for h in db.scalars(select(H).where(or_((H.outgoing_id == user.id) & (H.status == "writing"), (H.incoming_id == user.id) & (H.status == "ready"))))]
    d["is_alum"] = is_alum(user)
    if is_member(user):
        from .custom_forms import my_forms
        d["forms_waiting"] = len(my_forms(user, db)["decide"]) if is_leader(user) else 0
        W, T = m.TravelPerson, m.Travel
        d["journeys"] = [{"title": t.title, "leaves_at": t.leaves_at, "answer": a} for t, a in db.execute(select(T, W.answer).join(W, W.travel_id == T.id).where(W.user_id == user.id, T.status == "open", T.leaves_at > now(), W.answer != "no").order_by(T.leaves_at)).all()]
    if "automation.manage" in perms:
        d["drafts_waiting"] = db.scalar(select(func.count()).select_from(m.AutomationRun).where(m.AutomationRun.status == "waiting"))
        d["automations_failed"] = db.scalar(select(func.count()).select_from(m.AutomationRun).where(m.AutomationRun.status == "failed"))
    if "alumni.manage" in perms:
        d["mentorship_waiting"] = db.scalar(select(func.count()).select_from(m.Mentorship).where(m.Mentorship.status == "requested"))
        d["opportunities_waiting"] = db.scalar(select(func.count()).select_from(m.Opportunity).where(m.Opportunity.status == "pending"))
    if "members.manage" in perms:
        d["changes_waiting"] = db.scalar(select(func.count()).select_from(m.ChangeRequest).where(m.ChangeRequest.status == "waiting", m.ChangeRequest.user_id != user.id))
    if "social.manage" in perms:
        d["social_waiting"] = db.scalar(select(func.count()).select_from(m.Event).where(m.Event.status == "proposed"))
    if "families.manage" in perms and is_member(user):
        d["no_family"] = sum(1 for u in active_members(db) if not u.family_id)
    if user.section or user.family:
        boss = lambda g: (x.full_name if (x := db.get(User, g.leader_id)) else "") if g and g.leader_id else ""  # noqa: E731
        d["leaders"] = {"section": boss(user.section), "family": boss(user.family)}
    from .care import waiting
    d["care_waiting"] = waiting(db, user)
    if "documents.approve" in perms:
        V = m.DocumentVersion
        d["documents_waiting"] = db.scalar(select(func.count()).select_from(V).join(m.Document, m.Document.id == V.document_id).where(V.status == "review", ~m.Document.is_archived, V.created_by.is_distinct_from(user.id)))
    if "inventory.manage" in perms:
        d["loans_waiting"] = db.scalar(select(func.count()).select_from(m.InventoryLoan).where(m.InventoryLoan.status == "requested"))
    if "finance.approve" in perms:
        E = m.FinanceEntry
        d["finance_waiting"] = db.scalar(select(func.count()).select_from(E).where(E.status == "pending", E.created_by.is_distinct_from(user.id)))
    if "settings.manage" in perms:
        d["registration_closed"] = not get_group(db, "system").registration_open
    if "members.view" in perms:
        d["counts"] = {
            "pending": db.scalar(select(func.count()).select_from(User).where(User.membership_status.in_(["pending", "under_review", "info_requested"]), User.email_verified_at.is_not(None))),
            "members": len(active_members(db)),
            "messages": db.scalar(select(func.count()).select_from(m.Submission).where(m.Submission.status == "new")) if "submissions.manage" in perms else None,
            "alumni": db.scalar(select(func.count()).select_from(m.AlumniProfile).where(m.AlumniProfile.status == "pending")) if "alumni.manage" in perms else None,
            "guestbook": db.scalar(select(func.count()).select_from(m.GuestbookEntry).where(m.GuestbookEntry.status == "pending")) if "submissions.manage" in perms else None}
    if "developer.manage" in perms:
        c = get_settings()
        d["setup"] = {"Email delivery (SMTP)": c.smtp_configured, "Google sign-in": bool(c.google_client_id), "Microsoft sign-in": bool(c.microsoft_client_id),
                      "AI provider": bool(db.scalar(select(m.AIProvider.id).where(m.AIProvider.is_enabled).limit(1))),
                      "Your two-step sign-in": user.totp_enabled}
    return d


@router.get("/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    N = m.Notification
    return {"muted": user.muted, "topics": list(TOPICS), "unread": db.scalar(select(func.count()).select_from(N).where(N.user_id == user.id, N.read_at.is_(None))),
            "items": [jsonable(n) for n in db.scalars(select(N).where(N.user_id == user.id).order_by(N.created_at.desc()).limit(50))]}


class MuteIn(BaseModel):
    muted: list[str] = Field(max_length=20)


@router.put("/notifications/settings")
def mute(body: MuteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not set(body.muted) <= set(TOPICS):
        raise HTTPException(422, "Unknown topic.")
    user.muted = sorted(set(body.muted))
    db.commit()
    return {"muted": user.muted}


@router.post("/notifications/read")
def read_all(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(m.Notification.__table__.update().where(m.Notification.user_id == user.id, m.Notification.read_at.is_(None)).values(read_at=now()))
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- members
def guard_target(actor: User, target: User) -> None:
    """Nobody may change the account of a person who can do more. Otherwise a new password would open doors that the role keeps closed."""
    if actor.id != target.id and not permissions_of(target) <= permissions_of(actor):
        raise HTTPException(403, "This person can do things in CIMS that you cannot. Ask the President or the Admin.")


def find(db: Session, uid: UUID) -> User:
    u = db.get(User, uid)
    if not u:
        raise HTTPException(404, "Account not found.")
    return u


@router.get("/admin/members")
def members(q: str = "", status: str = "", family: str = "", section: str = "", role: str = "", page: int = 1,
            actor: User = Depends(require("members.view")), db: Session = Depends(get_db)):
    s = select(User)
    if not is_full_access(actor):
        s = s.where(User.id.not_in(full_ids()))
    if q:
        s = s.where(or_(User.full_name.icontains(q, autoescape=True), User.email.icontains(q, autoescape=True), User.membership_number.icontains(q, autoescape=True)))
    if status in ("pending", "info_requested", "approved", "rejected"):
        s = s.where(User.membership_status == status)
    elif status in ("suspended", "deactivated"):
        s = s.where(User.account_status == status)
    for column, value in ((User.family_id, family), (User.section_id, section)):
        if value == "none":
            s = s.where(column.is_(None))
        elif value:
            try:
                s = s.where(column == UUID(value))
            except ValueError:
                raise HTTPException(422, "Choose a group from the list.")
    if role:
        s = s.where(User.id.in_(select(m.UserRole.user_id).where(m.UserRole.role_code == role)))
    total = db.scalar(select(func.count()).select_from(s.subquery()))
    rows = db.scalars(s.order_by(User.created_at.desc()).limit(50).offset((max(page, 1) - 1) * 50))
    mine = permissions_of(actor)
    return {"total": total, "items": [{**user_out(u), "permissions": [], "locked": u.id != actor.id and not permissions_of(u) <= mine, "created_at": u.created_at, "last_login_at": u.last_login_at} for u in rows]}


@router.get("/admin/members/{uid}")
def member_detail(uid: UUID, actor: User = Depends(require("members.manage")), db: Session = Depends(get_db)):
    u = find(db, uid)
    if is_full_access(u) and not is_full_access(actor):
        raise HTTPException(404, "Account not found.")
    p = jsonable(u.profile, hide=("user_id", "created_at", "updated_at")) if u.profile else {}
    if p.get("birthday_visibility") == "private":
        p["date_of_birth"] = None
    ev = db.scalars(select(m.MembershipEvent).where(m.MembershipEvent.user_id == uid).order_by(m.MembershipEvent.created_at.desc()))
    return {"user": {**user_out(u), "permissions": [], "locked": u.id != actor.id and not permissions_of(u) <= permissions_of(actor)}, "profile": p,
            "history": [{"from": e.from_status, "to": e.to_status, "note": e.note, "created_at": e.created_at,
                         "by": (db.get(User, e.actor_id).full_name if e.actor_id else "")} for e in ev]}


def give_number(db: Session, u: User) -> None:
    if u.membership_number:
        return
    # The lock stops two approvals at the same moment from taking the same number.
    db.execute(text("select pg_advisory_xact_lock(4207)"))
    year = u.joined_on.year
    last = db.scalar(select(func.max(User.membership_number)).where(User.membership_number.like(f"CI-{year}-%")))
    u.membership_number = f"CI-{year}-{(int(last.rsplit('-', 1)[1]) if last else 0) + 1:04d}"


class DecisionIn(BaseModel):
    decision: Literal["approved", "rejected", "info_requested", "under_review", "archived"]
    note: str = Field(default="", max_length=1000)
    section_id: UUID | None = None
    family_id: UUID | None = None


@router.post("/admin/members/{uid}/decision")
def decide(uid: UUID, body: DecisionIn, request: Request, actor: User = Depends(require("members.manage")), db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.id == uid).with_for_update())
    if not u:
        raise HTTPException(404, "Account not found.")
    guard_target(actor, u)
    if actor.id == u.id:
        raise HTTPException(403, "Another leader must decide on your own membership.")
    if body.decision == "archived" and u.membership_status == "approved":
        raise HTTPException(409, "An approved member is not archived here. Close the account, or move the person to the alumni.")
    if body.decision in ("under_review", "archived") and u.membership_status == body.decision:
        raise HTTPException(409, "This was already decided. Refresh the page.")
    if body.decision == "under_review" and u.membership_status == "approved":
        raise HTTPException(409, "This was already decided. Refresh the page.")
    if body.decision not in ("approved", "under_review") and not body.note.strip():
        raise HTTPException(422, {"field": "note", "message": "Write a short reason. The applicant will see it."})
    if body.decision == "approved" and not u.email_verified_at:
        raise HTTPException(409, "This person has not confirmed their email address yet.")
    may_place(db, actor, u, body.section_id, body.family_id)
    old = u.membership_status
    u.membership_status = body.decision
    if body.decision == "approved":
        give_role(db, u, "member")
        place(db, actor, u, "section", body.section_id or u.section_id, "")
        place(db, actor, u, "family", body.family_id or u.family_id, "")
        u.joined_on = u.joined_on or local_now(db).date()
        give_number(db, u)
    db.add(m.MembershipEvent(user_id=u.id, actor_id=actor.id, from_status=old, to_status=body.decision, note=body.note))
    if body.decision in ("under_review", "archived"):  # a step of the leaders: the applicant sees it on the dashboard, without an email
        audit(db, actor, f"member.{body.decision}", "user", u.id, u.full_name, before={"membership_status": old}, after={"membership_status": body.decision}, request=request)
        if body.decision == "under_review":
            notify(db, [u], "Your application is under review", "", "/dashboard")
        db.commit()
        return {"user": user_out(u), "email_status": "none"}
    title, line = say(db, u.language, body.decision + ".title"), say(db, u.language, body.decision)
    notify(db, [u], title, " ".join(x for x in (line, body.note) if x), "/dashboard/profile" if body.decision == "info_requested" else "/dashboard")
    audit(db, actor, f"member.{body.decision}", "user", u.id, u.full_name, before={"membership_status": old}, after={"membership_status": body.decision}, request=request)
    db.commit()
    status = send(db, u.email, "membership", title, [say(db, u.language, "hello", name=u.full_name), line] + ([body.note] if body.note else []), (say(db, u.language, "open"), get_settings().app_url + "/dashboard"))
    return {"user": user_out(u), "email_status": status}


class MemberEdit(BaseModel):
    section_id: UUID | None = None
    family_id: UUID | None = None
    account_status: Literal["active", "suspended", "deactivated"]
    reason: str = Field(default="", max_length=500)


@router.put("/admin/members/{uid}")
def edit_member(uid: UUID, body: MemberEdit, request: Request, actor: User = Depends(require("members.manage")), db: Session = Depends(get_db)):
    u = find(db, uid)
    guard_target(actor, u)
    may_place(db, actor, u, body.section_id, body.family_id)
    before = {"section_id": str(u.section_id), "family_id": str(u.family_id), "account_status": u.account_status}
    if body.account_status != u.account_status:
        if u.id == actor.id:
            raise HTTPException(403, "You cannot suspend your own account.")
        if body.account_status != "active" and is_full_access(u) and full_access_count(db) <= 1:
            raise HTTPException(409, "At least one full-access account must stay active.")
        if body.account_status != "active" and not body.reason.strip():
            raise HTTPException(422, {"field": "reason", "message": "Write a short reason."})
        u.account_status = body.account_status
        if body.account_status != "active":
            end_sessions(db, u.id)
    place(db, actor, u, "section", body.section_id, body.reason)
    place(db, actor, u, "family", body.family_id, body.reason)
    audit(db, actor, "member.updated", "user", u.id, f"{u.full_name}. {body.reason}".strip(), before=before,
          after={"section_id": str(u.section_id), "family_id": str(u.family_id), "account_status": u.account_status}, request=request)
    db.commit()
    db.refresh(u)
    return user_out(u)


@router.post("/admin/members/{uid}/verify-email")
def verify_by_hand(uid: UUID, request: Request, actor: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    """For when email delivery is not set up yet: the leader confirms the address in person."""
    u = find(db, uid)
    guard_target(actor, u)
    u.email_verified_at = u.email_verified_at or now()
    audit(db, actor, "member.email_confirmed", "user", u.id, f"{u.full_name}: confirmed by hand", request=request)
    db.commit()
    return user_out(u)


# ---------------------------------------------------------------- staff accounts and roles
def temporary_password() -> str:
    alphabet = "".join(c for c in string.ascii_letters + string.digits if c not in "Il1O0o")
    return "-".join("".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(4)) + str(secrets.randbelow(8) + 2)


def set_roles(db: Session, actor: User, u: User, codes: list[str]) -> None:
    roles = {r.code: r for r in db.scalars(select(m.Role).where(m.Role.code.in_(codes)))}
    old = {x.role_code: x.role for x in u.roles}
    if len(roles) != len(set(codes)):
        raise HTTPException(422, {"field": "roles", "message": "Choose roles from the list."})
    if not is_full_access(actor):
        mine = permissions_of(actor)
        for r in [r for c, r in {**old, **roles}.items() if (c in old) != (c in roles)]:  # only what changes
            if r.is_full_access or not {p.permission for p in r.permissions} <= mine:
                raise HTTPException(403, f"You cannot give the role {r.name}, because it can do more than you can.")
    was_full = is_full_access(u)
    if was_full and u.account_status == "active" and not any(r.is_full_access for r in roles.values()) and full_access_count(db) <= 1:
        raise HTTPException(409, "At least one full-access account must stay active.")
    u.roles = [x for x in u.roles if x.role_code in roles]
    for code in roles:
        give_role(db, u, code)


class StaffIn(BaseModel):
    full_name: str = Field(min_length=3, max_length=120)
    email: EmailStr
    phone: str = Field(default="", max_length=30, pattern=r"^(|\+?[0-9 ()\-]{7,30})$")
    roles: list[str] = Field(max_length=10)
    public_leader: Literal["auto", "yes", "no"] = "auto"  # on the public Leadership page


@router.post("/admin/users", status_code=201)
def create_staff(body: StaffIn, request: Request, actor: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, {"field": "email", "message": "This email already has an account."})
    pw = temporary_password()
    u = User(email=email, full_name=body.full_name, phone=body.phone, password_hash=hash_password(pw), must_change_password=True,
             email_verified_at=now(), membership_status="approved", joined_on=local_now(db).date(), profile=m.MemberProfile())
    u.public_leader = body.public_leader
    db.add(u)
    db.flush()
    set_roles(db, actor, u, list({*body.roles, "member"}))
    audit(db, actor, "account.created", "user", u.id, f"{u.full_name} ({', '.join(body.roles)})", request=request)
    db.commit()
    return {"user": user_out(u), "temporary_password": pw}


@router.put("/admin/users/{uid}")
def edit_staff(uid: UUID, body: StaffIn, request: Request, actor: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    u = find(db, uid)
    guard_target(actor, u)
    email = body.email.lower()
    if email != u.email and db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, {"field": "email", "message": "This email already has an account."})
    before = {"email": u.email, "full_name": u.full_name, "roles": [r.role_code for r in u.roles]}
    if email != u.email:
        end_sessions(db, u.id) if u.id != actor.id else None
    u.email, u.full_name, u.phone, u.public_leader = email, body.full_name, body.phone, body.public_leader
    set_roles(db, actor, u, body.roles)
    audit(db, actor, "account.updated", "user", u.id, u.full_name, before=before,
          after={"email": u.email, "full_name": u.full_name, "roles": body.roles}, request=request)
    db.commit()
    return user_out(u)


@router.post("/admin/users/{uid}/reset-password")
def admin_reset(uid: UUID, request: Request, actor: User = Depends(require("users.manage")), db: Session = Depends(get_db)):
    u = find(db, uid)
    guard_target(actor, u)
    if u.id == actor.id:
        raise HTTPException(409, "Change your own password on the Security page.")
    pw = temporary_password()
    u.password_hash, u.must_change_password, u.failed_logins, u.locked_until = hash_password(pw), True, 0, None
    u.totp_enabled, u.totp_secret_enc = False, None
    end_sessions(db, u.id)
    audit(db, actor, "account.password_reset", "user", u.id, f"{u.full_name}: temporary password set", request=request)
    db.commit()
    return {"temporary_password": pw}


@router.get("/admin/roles")
def roles(actor: User = Depends(require("members.view")), db: Session = Depends(get_db)):
    return {"permissions": [{"code": k, "label": v} for k, v in PERMISSIONS.items()],
            "roles": [{"code": r.code, "name": r.name, "description": r.description, "is_full_access": r.is_full_access, "own": r.code.startswith("office_"),
                       "permissions": list(PERMISSIONS) if r.is_full_access else sorted(p.permission for p in r.permissions)}
                      for r in db.scalars(select(m.Role).order_by(m.Role.position)) if not r.is_full_access or is_full_access(actor)]}


class NewRole(BaseModel):
    name: str = Field(min_length=3, max_length=60, pattern=r"^[^<>]+$")
    description: str = Field(default="", max_length=300)
    copy_from: str = ""


@router.post("/admin/roles", status_code=201)
def add_role(body: NewRole, request: Request, actor: User = Depends(require("roles.manage")), db: Session = Depends(get_db)):
    """An office that this choir has, for example Protocol or Logistics. It never starts with more than its maker has."""
    name = " ".join(body.name.split())
    if db.scalar(select(m.Role.code).where(func.lower(m.Role.name) == name.lower())):
        raise HTTPException(409, {"field": "name", "message": "A role with this name already exists."})
    src = db.get(m.Role, body.copy_from) if body.copy_from else None
    start = {p.permission for p in src.permissions} & permissions_of(actor) if src and not src.is_full_access else set()
    r = m.Role(code="office_" + secrets.token_hex(5), name=name, description=body.description.strip(), is_leadership=True, position=60, permissions=[m.RolePermission(permission=p) for p in sorted(start)])
    db.add(r)
    audit(db, actor, "role.created", "role", r.code, name, after={"permissions": sorted(start)}, request=request)
    db.commit()
    return {"code": r.code}


@router.delete("/admin/roles/{code}")
def remove_role(code: str, request: Request, actor: User = Depends(require("roles.manage")), db: Session = Depends(get_db)):
    r = db.get(m.Role, code)
    if not r or not code.startswith("office_"):
        raise HTTPException(409, "Only a role that you added yourself can be deleted.")
    if not {p.permission for p in r.permissions} <= permissions_of(actor):
        raise HTTPException(403, "You can only switch permissions that you have yourself.")
    if db.scalar(select(m.UserRole.user_id).where(m.UserRole.role_code == code).limit(1)):
        raise HTTPException(409, "Somebody still has this role. Take it away from the person first.")
    if any(code in f.steps for f in db.scalars(select(m.FormDef))) or any(code in e.steps for e in db.scalars(select(m.FormEntry).where(m.FormEntry.status == "waiting"))):
        raise HTTPException(409, "A form still uses this role. Change the form first.")
    audit(db, actor, "role.deleted", "role", code, r.name, request=request)
    db.delete(r)
    db.commit()
    return {"ok": True}


class RoleIn(BaseModel):
    permissions: list[str]


@router.put("/admin/roles/{code}")
def edit_role(code: str, body: RoleIn, request: Request, actor: User = Depends(require("roles.manage")), db: Session = Depends(get_db)):
    r = db.get(m.Role, code)
    if not r:
        raise HTTPException(404, "Role not found.")
    if r.is_full_access:
        raise HTTPException(409, "The Admin always has everything, so this role cannot be limited.")
    if not is_full_access(actor) and code == "president":
        raise HTTPException(403, "Only the Admin can change the role President.")
    wanted = set(body.permissions)
    if not wanted <= set(PERMISSIONS):
        raise HTTPException(422, "Unknown permission.")
    before = sorted(p.permission for p in r.permissions)
    if not (wanted ^ set(before)) <= permissions_of(actor):
        raise HTTPException(403, "You can only switch permissions that you have yourself.")
    r.permissions = [p for p in r.permissions if p.permission in wanted]
    have = {p.permission for p in r.permissions}
    r.permissions += [m.RolePermission(permission=p) for p in wanted - have]
    audit(db, actor, "role.updated", "role", code, r.name, before={"permissions": before}, after={"permissions": sorted(wanted)}, request=request)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- attendance
def attendance_scope(db: Session, user: User) -> dict | None:
    """None = everybody. The leader of a voice marks that voice. The leader of a family marks the activities of that family only."""
    if "attendance.manage" in permissions_of(user):
        return None
    mine = {k: {g.id for g in v} for k, v in leads(db, user).items()}
    if not any(mine.values()):
        raise HTTPException(403, "Your role does not allow recording attendance.")
    return mine


def sheet_people(db: Session, e: m.Event, mine: dict | None) -> list[User]:
    people = active_members(db, e.family_id, e.section_id)
    if mine is None or e.family_id in mine["family"]:
        return people
    return [u for u in people if u.section_id in mine["section"]] if not e.family_id else []


@router.get("/member/events")
def member_events(when: str = "upcoming", user: User = Depends(member), db: Session = Depends(get_db)):
    E = m.Event
    q = select(E).where(E.status.in_(["published", "cancelled"]), for_person(E, user))
    cut = now() - timedelta(hours=3)
    q = q.where(E.starts_at >= cut).order_by(E.starts_at) if when == "upcoming" else q.where(E.starts_at < cut).order_by(E.starts_at.desc())
    mine = {a.event_id: a.status for a in db.scalars(select(m.AttendanceRecord).where(m.AttendanceRecord.user_id == user.id))}
    reply = {r.event_id: r.answer for r in db.scalars(select(m.EventReply).where(m.EventReply.user_id == user.id))}
    rated = {r.event_id: {"stars": r.stars, "comment": r.comment} for r in db.scalars(select(m.EventRating).where(m.EventRating.user_id == user.id))}
    asked = {q.event_id: q.status for q in db.scalars(select(m.AttendanceRequest).where(m.AttendanceRequest.user_id == user.id))}
    return [{**jsonable(e, hide=("budget", "decision_note", "outcome")), "asked": asked.get(e.id), "my_attendance": mine.get(e.id), "my_rating": rated.get(e.id), "my_reply": reply.get(e.id), "checklist": [x for x in e.checklist if x.get("user_id") == str(user.id)]} for e in db.scalars(q.limit(100))]


class ReplyIn(BaseModel):
    answer: Literal["yes", "no", "maybe"]
    note: str = Field(default="", max_length=200)


class RatingIn(BaseModel):
    stars: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=600)


@router.put("/member/events/{eid}/rating")
def rate_event(eid: UUID, body: RatingIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """Only people who were there, up to 30 days later. The name is never shown to anybody."""
    A, e = m.AttendanceRecord, db.get(m.Event, eid)
    here = db.scalar(select(A.id).where(A.event_id == eid, A.user_id == user.id, A.status.in_(["present", "late"])))
    if not e or not here or e.starts_at > now() or e.starts_at < now() - timedelta(days=30):
        raise HTTPException(409, "You can evaluate an activity where you were present, up to 30 days later.")
    db.merge(m.EventRating(event_id=eid, user_id=user.id, stars=body.stars, comment=body.comment.strip()))
    db.commit()
    return {"ok": True}


@router.get("/events/evaluations")
def evaluations(_: User = Depends(require("events.manage")), db: Session = Depends(get_db)):
    """The last 60 activities that are over, with what is still missing."""
    E, R = m.Event, m.EventRating
    n = dict(db.execute(select(R.event_id, func.count()).group_by(R.event_id)).all())
    done = {r.event_id for r in db.scalars(select(m.RehearsalReview)) if r.went_well or r.to_improve or r.next_steps}
    return [{"id": e.id, "title": e.title, "kind": e.kind, "starts_at": e.starts_at, "answers": n.get(e.id, 0), "reviewed": e.id in done} for e in db.scalars(select(E).where(E.status == "published", E.starts_at < now()).order_by(E.starts_at.desc()).limit(60))]


REVIEW = ("went_well", "to_improve", "next_steps")


class ReviewIn(BaseModel):
    went_well: str = Field(default="", max_length=4000)
    to_improve: str = Field(default="", max_length=4000)
    next_steps: str = Field(default="", max_length=4000)


@router.get("/events/{eid}/evaluation")
def evaluation(eid: UUID, _: User = Depends(require("events.manage")), db: Session = Depends(get_db)):
    e = db.get(m.Event, eid)
    if not e or e.status == "private":
        raise HTTPException(404, "Activity not found.")
    return {"title": e.title, **rating_of(db, eid), "review": {k: getattr(rv, k) if (rv := db.get(m.RehearsalReview, eid)) else "" for k in REVIEW}}


def rating_of(db: Session, eid: UUID) -> dict:
    """With fewer than three answers a leader could guess who wrote them, so only the number is shown."""
    rows = list(db.scalars(select(m.EventRating).where(m.EventRating.event_id == eid)))
    enough = len(rows) >= 3
    return {"answers": len(rows), "average": round(sum(r.stars for r in rows) / len(rows), 1) if enough else None, "comments": sorted(r.comment for r in rows if r.comment) if enough else []}


@router.put("/events/{eid}/evaluation")
def write_evaluation(eid: UUID, body: ReviewIn, request: Request, user: User = Depends(require("events.manage")), db: Session = Depends(get_db)):
    e = db.get(m.Event, eid)
    if not e or e.status == "private":
        raise HTTPException(404, "Activity not found.")
    rv = db.get(m.RehearsalReview, eid)
    if not rv:
        rv = m.RehearsalReview(event_id=eid)
        db.add(rv)
    for k in REVIEW:
        setattr(rv, k, getattr(body, k).strip())
    rv.updated_by = user.id
    audit(db, user, "event.evaluated", "events", eid, e.title, request=request)
    db.commit()
    return evaluation(eid, user, db)


@router.put("/member/events/{eid}/reply")
def reply(eid: UUID, body: ReplyIn, user: User = Depends(member), db: Session = Depends(get_db)):
    e = db.get(m.Event, eid)
    if not e or e.status != "published" or not reaches(e, user):
        raise HTTPException(404, "Activity not found.")
    if e.starts_at < now():
        raise HTTPException(409, "This activity has already started.")
    if e.reply_until and e.reply_until < now():
        raise HTTPException(409, "The last day to answer is over. Tell your voice leader if something changes.")
    db.merge(m.EventReply(event_id=eid, user_id=user.id, answer=body.answer, note=body.note))
    db.commit()
    return {"ok": True}


@router.get("/admin/events/{eid}/people")
def event_people(eid: UUID, _: User = Depends(require("events.manage")), db: Session = Depends(get_db)):
    """Who said they can come, who has not answered yet, and who registered on the website."""
    R, G, e = m.EventReply, m.EventRegistration, db.get(m.Event, eid)
    if not e:
        raise HTTPException(404, "Activity not found.")
    told = set(db.scalars(select(R.user_id).where(R.event_id == eid)))
    return {"reply_until": e.reply_until, "silent": [{"name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else ""} for u in sorted(active_members(db, e.family_id, e.section_id), key=lambda u: u.full_name) if u.id not in told],
            "replies": [{"name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else "", "answer": r.answer, "note": r.note}
                        for r, u in db.execute(select(R, User).join(User, User.id == R.user_id).where(R.event_id == eid).order_by(R.answer.desc(), User.full_name))],
            "registrations": [{"name": g.full_name, "email": g.email, "phone": g.phone} for g in db.scalars(select(G).where(G.event_id == eid).order_by(G.created_at))]}


class Prep(BaseModel):
    id: str = Field(default="", max_length=12)
    label: str = Field(min_length=1, max_length=200)
    user_id: UUID | None = None
    done: bool = False


def event_checklist(db: Session, e: m.Event, user: User) -> dict:
    names, boss = dict(db.execute(select(User.id, User.full_name)).all()), "events.manage" in permissions_of(user)
    rows = [{**x, "name": names.get(UUID(x["user_id"]), "") if x.get("user_id") else ""} for x in e.checklist]
    return {"title": e.title, "can_manage": boss, "items": rows if boss else [x for x in rows if x.get("user_id") == str(user.id)]}


@router.get("/events/{eid}/checklist")
def read_checklist(eid: UUID, user: User = Depends(member), db: Session = Depends(get_db)):
    e = db.get(m.Event, eid)
    if not e or e.status == "draft" and "events.manage" not in permissions_of(user):
        raise HTTPException(404, "Activity not found.")
    return {**event_checklist(db, e, user), "people": [{"id": u.id, "name": u.full_name} for u in sorted(active_members(db), key=lambda u: u.full_name)] if "events.manage" in permissions_of(user) else []}


@router.put("/events/{eid}/checklist")
def write_checklist(eid: UUID, body: list[Prep], request: Request, user: User = Depends(require("events.manage")), db: Session = Depends(get_db)):
    e = db.scalar(select(m.Event).where(m.Event.id == eid).with_for_update())
    if not e or len(body) > 60:
        raise HTTPException(404, "Activity not found.")
    before, rows, ids = {x["id"]: x.get("user_id") for x in e.checklist}, [], set()
    for x in body:
        i = x.id if x.id and x.id not in ids else secrets.token_hex(4)
        ids.add(i)
        rows.append({"id": i, "label": x.label.strip(), "user_id": str(x.user_id) if x.user_id else None, "done": x.done})
    e.checklist = rows
    new = {x["user_id"] for x in rows if x["user_id"] and x["user_id"] != before.get(x["id"]) and x["user_id"] != str(user.id)}
    notify(db, [u for u in active_members(db) if str(u.id) in new], f"You help to prepare: {e.title}", "", "/dashboard/events")
    audit(db, user, "event.checklist", "events", eid, e.title, request=request)
    db.commit()
    return event_checklist(db, e, user)


class DoneIn(BaseModel):
    done: bool


@router.put("/events/{eid}/checklist/{item}")
def tick(eid: UUID, item: str, body: DoneIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """A person ticks the own points. Organisers tick every point."""
    e = db.scalar(select(m.Event).where(m.Event.id == eid).with_for_update())
    x = next((x for x in e.checklist if x["id"] == item), None) if e else None
    if not x or not (x.get("user_id") == str(user.id) or "events.manage" in permissions_of(user)):
        raise HTTPException(404, "Activity not found.")
    e.checklist = [{**y, "done": body.done} if y["id"] == item else y for y in e.checklist]
    db.commit()
    return event_checklist(db, e, user)


@router.get("/attendance/events")
def attendance_events(user: User = Depends(current_user), db: Session = Depends(get_db)):
    mine = attendance_scope(db, user)
    E = m.Event
    q = select(E).where(E.status == "published", E.starts_at < now() + timedelta(days=1))
    if mine:
        q = q.where(or_(E.family_id.in_(mine["family"]), E.section_id.in_(mine["section"]), and_(E.family_id.is_(None), E.section_id.is_(None), bool(mine["section"]))))
    counts = dict(db.execute(select(m.AttendanceRecord.event_id, func.count()).group_by(m.AttendanceRecord.event_id)).all())
    return [{**jsonable(e, hide=("description",)), "recorded": counts.get(e.id, 0)} for e in db.scalars(q.order_by(E.starts_at.desc()).limit(60))]


@router.get("/attendance/events/{eid}")
def attendance_sheet(eid: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    mine = attendance_scope(db, user)
    e = db.get(m.Event, eid)
    people = sheet_people(db, e, mine) if e else []
    if not e or mine and not people:
        raise HTTPException(404, "Activity not found.")
    marks = {a.user_id: a for a in db.scalars(select(m.AttendanceRecord).where(m.AttendanceRecord.event_id == eid))}
    day = e.starts_at.astimezone(local_now(db).tzinfo).date()
    away = {a.user_id for a in db.scalars(select(m.Absence).where(m.Absence.status == "accepted", m.Absence.from_on <= day, m.Absence.until_on >= day))}
    said = {r.user_id: r.answer for r in db.scalars(select(m.EventReply).where(m.EventReply.event_id == eid))}
    return {"event": jsonable(e), "people": [{"id": u.id, "full_name": u.full_name, "section": u.section.name if u.section else "", "family": u.family.name if u.family else "",
            "status": marks[u.id].status if u.id in marks else None, "note": marks[u.id].note if u.id in marks else "", "away": u.id in away, "said": said.get(u.id)}
            for u in sorted(people, key=lambda u: (u.section.position if u.section else 99, u.full_name))]}


class Mark(BaseModel):
    user_id: UUID
    status: Literal["present", "absent", "late", "excused", "pending", "na"]
    note: str = Field(default="", max_length=200)


class MarksIn(BaseModel):
    marks: list[Mark] = Field(max_length=500)


@router.put("/attendance/events/{eid}")
def save_attendance(eid: UUID, body: MarksIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    sheet = attendance_sheet(eid, user, db)
    allowed = {p["id"]: p for p in sheet["people"]}
    if any(x.user_id not in allowed for x in body.marks):
        raise HTTPException(403, "You can record attendance only for the people on this sheet.")
    old = {a.user_id: a for a in db.scalars(select(m.AttendanceRecord).where(m.AttendanceRecord.event_id == eid))}
    before, after = {}, {}
    for x in body.marks:
        a = old.get(x.user_id)
        if a and (a.status, a.note) == (x.status, x.note):
            continue
        before[str(x.user_id)], after[str(x.user_id)] = a.status if a else None, x.status
        if a:
            a.status, a.note, a.recorded_by = x.status, x.note, user.id
        else:
            db.add(m.AttendanceRecord(event_id=eid, user_id=x.user_id, status=x.status, note=x.note, recorded_by=user.id))
    if after:
        audit(db, user, "attendance.saved", "attendance", eid, f"{sheet['event']['title']}: {len(after)} marks", before=before, after=after, request=request)
    db.commit()
    return {"saved": len(after)}


class CorrectIn(BaseModel):
    wanted: Literal["present", "late", "excused"]
    note: str = Field(min_length=3, max_length=300)


@router.post("/member/events/{eid}/correct", status_code=201)
def ask_correction(eid: UUID, body: CorrectIn, user: User = Depends(member), db: Session = Depends(get_db)):
    """A member explains an absence or a mistake. The record changes only when a leader accepts."""
    e, Q = db.get(m.Event, eid), m.AttendanceRequest
    a = db.scalar(select(m.AttendanceRecord).where(m.AttendanceRecord.event_id == eid, m.AttendanceRecord.user_id == user.id))
    if not e or not a or e.starts_at < now() - timedelta(days=60):
        raise HTTPException(409, "You can ask for a correction up to 60 days after an activity with recorded attendance.")
    if a.status == body.wanted:
        raise HTTPException(409, "This is already your attendance.")
    q = db.scalar(select(Q).where(Q.event_id == eid, Q.user_id == user.id))
    if q and q.status != "waiting":
        raise HTTPException(409, "A leader has already decided about this.")
    if not q:
        db.add(Q(event_id=eid, user_id=user.id, wanted=body.wanted, note=body.note.strip()))
        notify(db, [u for u in correctors(db, e, user) if u.id != user.id], f"Attendance to check: {user.full_name}", e.title, "/dashboard/attendance")
    else:
        q.wanted, q.note = body.wanted, body.note.strip()
    db.commit()
    return {"ok": True}


def correctors(db: Session, e: m.Event, who: User) -> list[User]:
    G = db.get(m.ChoirFamily, e.family_id) if e.family_id else who.section
    own = [db.get(User, i) for i in ((G.leader_id, G.assistant_id) if G else ()) if i and i != who.id]
    return own or users_with(db, "attendance.manage")


@router.get("/attendance/requests")
def corrections(user: User = Depends(current_user), db: Session = Depends(get_db)):
    mine, Q = attendance_scope(db, user), m.AttendanceRequest
    out = []
    for q, e, u in db.execute(select(Q, m.Event, User).join(m.Event, m.Event.id == Q.event_id).join(User, User.id == Q.user_id).where(Q.status == "waiting", Q.user_id != user.id).order_by(Q.created_at)):
        if mine is None or u in sheet_people(db, e, mine):
            now_is = db.scalar(select(m.AttendanceRecord.status).where(m.AttendanceRecord.event_id == e.id, m.AttendanceRecord.user_id == u.id))
            out.append({"id": q.id, "name": u.full_name, "title": e.title, "starts_at": e.starts_at, "now": now_is, "wanted": q.wanted, "note": q.note})
    return out


class AcceptIn(BaseModel):
    accept: bool


@router.post("/attendance/requests/{qid}")
def decide_correction(qid: UUID, body: AcceptIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not any(x["id"] == qid for x in corrections(user, db)):
        raise HTTPException(404, "Somebody has already decided about this.")
    q = db.scalar(select(m.AttendanceRequest).where(m.AttendanceRequest.id == qid).with_for_update())
    e = db.get(m.Event, q.event_id)
    q.status, q.decided_by = "accepted" if body.accept else "declined", user.id
    if body.accept:
        a = db.scalar(select(m.AttendanceRecord).where(m.AttendanceRecord.event_id == q.event_id, m.AttendanceRecord.user_id == q.user_id))
        old, a.status, a.recorded_by = a.status, q.wanted, user.id
        audit(db, user, "attendance.corrected", "attendance", q.event_id, e.title, before={str(q.user_id): old}, after={str(q.user_id): q.wanted}, request=request)
    notify(db, [db.get(User, q.user_id)], f"{'Accepted' if body.accept else 'Not accepted'}: {e.title}", "", "/dashboard/events")
    db.commit()
    return corrections(user, db)


# ---------------------------------------------------------------- numbers for the first page of the leaders
@router.get("/dashboard/stats")
def stats(_: User = Depends(require("reports.view")), db: Session = Depends(get_db)):
    A, tz = m.AttendanceRecord, local_now(db)
    first = (tz.replace(day=1, hour=0, minute=0, second=0, microsecond=0))
    starts = [first]
    for _i in range(5):
        starts.insert(0, (starts[0] - timedelta(days=1)).replace(day=1))
    people = active_members(db)
    marks: dict = {}
    zone = func.timezone(str(tz.tzinfo), m.Event.starts_at)
    for month, st, n in db.execute(select(func.to_char(zone, "YYYY-MM"), A.status, func.count()).join(m.Event, m.Event.id == A.event_id).where(A.status.in_(m.COUNTED), m.Event.starts_at >= starts[0]).group_by(text("1"), A.status)):
        marks.setdefault(month, {})[st] = n
    joined: dict = {}
    for u in people:
        k = f"{u.joined_on:%Y-%m}" if u.joined_on else ""
        joined[k] = joined.get(k, 0) + 1
    names = [s.name for s in db.scalars(select(m.VocalSection).order_by(m.VocalSection.position))]
    rows = {f.name: {s: 0 for s in names} for f in db.scalars(select(m.ChoirFamily).order_by(m.ChoirFamily.position))}
    for u in people:
        if u.family and u.section:
            rows[u.family.name][u.section.name] += 1
    return {"months": [{"month": (k := f"{s:%Y-%m}"), "came": (x := marks.get(k, {})).get("present", 0) + x.get("late", 0), "all": sum(x.values()), "joined": joined.get(k, 0)} for s in starts],
            "voices": [{"name": s, "count": sum(1 for u in people if u.section and u.section.name == s)} for s in names], "no_voice": sum(1 for u in people if not u.section_id),
            "families": [{"name": f, "voices": v} for f, v in rows.items()], "no_family": sum(1 for u in people if not u.family_id), "members": len(people)}


# ---------------------------------------------------------------- reports
@router.get("/admin/reports")
def reports(days: int = 90, _: User = Depends(require("reports.view")), db: Session = Depends(get_db)):
    A = m.AttendanceRecord
    since = now() - timedelta(days=min(max(days, 1), 1100))
    live = (User.membership_status == "approved", User.account_status == "active", User.id.in_(select(m.UserRole.user_id).where(m.UserRole.role_code != "alumni")), User.id.not_in(full_ids()))

    def came(G, column, none):
        d: dict = {}
        for name, st, n in db.execute(select(G.name, A.status, func.count()).join(User, User.id == A.user_id).join(G, G.id == column, isouter=True)
                                      .join(m.Event, m.Event.id == A.event_id).where(A.status.in_(m.COUNTED), m.Event.starts_at >= since).group_by(G.name, A.status)):
            d.setdefault(name or none, {})[st] = n
        return d

    def sizes(G, column, none):
        return [{"name": n or none, "count": c} for n, c in db.execute(select(G.name, func.count()).select_from(User).join(G, G.id == column, isouter=True).where(*live).group_by(G.name).order_by(G.name))]
    V, F = (m.VocalSection, User.section_id, "No voice"), (m.ChoirFamily, User.family_id, "No family")
    return {"by_status": dict(db.execute(select(User.membership_status, func.count()).group_by(User.membership_status)).all()),
            "by_section": sizes(*V), "by_family": sizes(*F),
            "by_category": dict(db.execute(select(m.MemberProfile.applicant_category, func.count()).join(User, User.id == m.MemberProfile.user_id).where(*live)
                                           .group_by(m.MemberProfile.applicant_category)).all()),
            "attendance": came(*V), "attendance_family": came(*F)}


@router.get("/admin/reports/{name}.csv")
def export(name: Literal["members", "attendance", "registrations"], request: Request, event_id: UUID | None = None,
           user: User = Depends(require("reports.view")), db: Session = Depends(get_db)):
    if name == "members":
        head = ["Number", "Name", "Email", "Phone", "Voice", "Family", "Membership", "Account", "Joined"]
        rows = [[u.membership_number, u.full_name, u.email, u.phone, u.section.name if u.section else "", u.family.name if u.family else "", u.membership_status, u.account_status, u.joined_on]
                for u in db.scalars(select(User).where(User.id.not_in(full_ids())).order_by(User.full_name))]
    elif name == "attendance":
        head = ["Date", "Activity", "Name", "Status", "Note"]
        tz = local_now(db).tzinfo
        rows = [[e.starts_at.astimezone(tz).strftime("%Y-%m-%d %H:%M"), e.title, u.full_name, a.status, a.note] for a, e, u in db.execute(
            select(m.AttendanceRecord, m.Event, User).join(m.Event, m.Event.id == m.AttendanceRecord.event_id)
            .join(User, User.id == m.AttendanceRecord.user_id).where(User.id.not_in(full_ids())).order_by(m.Event.starts_at.desc(), User.full_name))]
    else:
        head = ["Event", "Name", "Email", "Phone", "Registered"]
        q = select(m.EventRegistration, m.Event).join(m.Event, m.Event.id == m.EventRegistration.event_id)
        if event_id:
            q = q.where(m.Event.id == event_id)
        rows = [[e.title, r.full_name, r.email, r.phone, r.created_at.isoformat()] for r, e in db.execute(q.order_by(m.EventRegistration.created_at))]
    audit(db, user, "report.exported", "report", name, f"{name}: {len(rows)} rows", request=request)
    db.commit()
    return csv_file(f"cims-{name}", head, rows)
