"""Member information: the President asks, everybody fills in the own details with one link, and the leaders print or save the complete list."""
import json
import secrets
from datetime import date
from typing import Literal
from uuid import UUID

import segno
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, client_ip, is_full_access, is_member, now, optional_user, permissions_of, rate_limit, require
from ...models import User
from ...services import pdf
from ...services.accounts import give_role
from ...services.notify import active_members, notify, users_with
from ...services.site import get_group, local_now
from ...services.table import xlsx_file
from .people import USER_FIELDS, ProfileIn, give_number, guard_target, save_profile
from .site import read_upload, store

router = APIRouter(tags=["Member information"])
LEAD = require("members.manage")
FIELDS = ("full_name", "phone", "photo", "date_of_birth", "address", "emergency_contact", "applicant_category", "institution", "occupation", "vocal_range")
ASKED = ("full_name", "phone", "preferred_name", "date_of_birth", "applicant_category", "institution", "college", "department", "programme", "year_of_study", "student_number", "graduation_year", "occupation", "address", "emergency_contact", "vocal_range")


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ---------------------------------------------------------------- the link
def current(db: Session, token: str) -> m.InfoRound:
    r = db.scalar(select(m.InfoRound).where(m.InfoRound.token == token[:60]))
    if not r:
        raise HTTPException(404, "This form does not exist. Check the link.")
    return r


def is_over(db: Session, r: m.InfoRound) -> bool:
    return not r.is_open or bool(r.closes_on and r.closes_on < local_now(db).date())


def due(db: Session, user: User) -> dict | None:
    """The form that this member has not finished."""
    if not is_member(user) or is_full_access(user):
        return None
    R, A = m.InfoRound, m.InfoAnswer
    r = db.scalar(select(R).where(R.is_open, or_(R.closes_on.is_(None), R.closes_on >= local_now(db).date()), R.id.not_in(select(A.round_id).where(A.user_id == user.id, A.status == "done"))).order_by(R.must.desc(), R.created_at.desc()).limit(1))
    return {"title": r.title, "token": r.token, "must": r.must and "members.manage" not in permissions_of(user), "closes_on": r.closes_on} if r else None  # who manages the form is only reminded


def values(u: User) -> dict:
    p = u.profile
    return {k: getattr(u if k in USER_FIELDS else p, k, None) if (k in USER_FIELDS or p) else None for k in ASKED}


@router.get("/info/{token}")
def open_form(token: str, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    r = current(db, token)
    d = {"title": r.title, "note": r.note, "closes_on": r.closes_on, "closed": is_over(db, r), "needed": r.needed, "guests": r.guests, "member": None}
    if user and is_member(user):
        done = db.scalar(select(m.InfoAnswer).where(m.InfoAnswer.round_id == r.id, m.InfoAnswer.user_id == user.id))
        d["member"] = {"values": values(user), "photo_id": user.photo_id, "email": user.email, "voice": user.section.name if user.section else "", "done_at": done.updated_at if done else None}
    else:
        d["voices"] = list(db.scalars(select(m.VocalSection.name).order_by(m.VocalSection.position)))
        d["signed_in"] = bool(user)
    return d


class AnswerIn(In):
    values: dict


def missing(needed: list, get) -> None:
    for k in needed:
        if k == "institution" and get("applicant_category") not in ("student", "graduate"):
            continue
        if not get(k):
            raise HTTPException(422, {"field": k, "message": "Add your photo." if k == "photo" else "This is required."})


def checked(raw: dict, base: dict) -> ProfileIn:
    try:
        return ProfileIn(**{**base, **{k: v for k, v in raw.items() if k in ASKED}})
    except ValidationError as e:
        err = e.errors()[0]
        raise HTTPException(422, {"field": str(err["loc"][0]) if err["loc"] else "", "message": {"string_too_short": "This is too short.", "string_too_long": "This is too long.", "string_pattern_mismatch": "Check the format."}.get(err["type"], "Check this answer.")})


def whole_profile(u: User) -> dict:
    p = u.profile
    return {k: v for k in ProfileIn.model_fields if (v := getattr(u if k in USER_FIELDS else p, k, None) if (k in USER_FIELDS or p) else None) is not None}


@router.post("/info/{token}")
def answer(token: str, body: AnswerIn, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    r = current(db, token)
    if not user or not is_member(user):
        raise HTTPException(401, "Please sign in.")
    if is_over(db, r):
        raise HTTPException(409, "This form is closed.")
    p = checked(body.values, whole_profile(user))
    v = p.model_dump()
    missing(r.needed, lambda k: user.photo_id if k == "photo" else v.get(k))
    a = db.scalar(select(m.InfoAnswer).where(m.InfoAnswer.round_id == r.id, m.InfoAnswer.user_id == user.id))
    if a:
        a.status, a.updated_at = "done", now()
    else:
        db.add(m.InfoAnswer(round_id=r.id, user_id=user.id))
    result = save_profile(p, user, db)  # the same rules as on the profile page: a new name waits for a leader
    return {"ok": True, "asked": result["asked"]}


class GuestIn(In):
    full_name: str = Field(min_length=3, max_length=120)
    email: EmailStr
    voice: str = Field(default="", max_length=60)
    joined_year: int | None = Field(default=None, ge=1968, le=2100)
    values: dict
    consent: Literal[True]
    website_url: str = Field(default="", max_length=200)


@router.post("/info/{token}/guest", status_code=201)
def guest(token: str, request: Request, data: str = Form(max_length=20000), photo: UploadFile | None = File(None), db: Session = Depends(get_db)):
    """A singer without an account. Nothing changes until a leader has checked it."""
    r = current(db, token)
    if is_over(db, r) or not r.guests:
        raise HTTPException(409, "This form is closed.")
    rate_limit(db, f"info:{client_ip(request)}", 30, 3600)  # many singers share the internet of the hall
    try:
        b = GuestIn(**json.loads(data))
    except (ValueError, TypeError) as e:
        errs = e.errors() if isinstance(e, ValidationError) else []
        key = str(errs[0]["loc"][0]) if errs and errs[0]["loc"] else ""
        raise HTTPException(422, {"field": key, "message": {"email": "Enter a valid email address.", "consent": "Please choose or accept this."}.get(key, "This is required.")})
    if b.website_url:
        return {"ok": True}
    v = {k: x for k, x in checked({**b.values, "full_name": b.full_name}, {}).model_dump(mode="json").items() if k in ASKED and x not in (None, "")}
    blob = read_upload(photo) if photo else b""
    missing(r.needed, lambda k: blob if k == "photo" else v.get(k))
    email, A = b.email.lower(), m.InfoAnswer
    old = db.scalar(select(A).where(A.round_id == r.id, A.status == "waiting", A.data["email"].astext == email))
    if old and db.scalar(select(func.count()).select_from(A).where(A.round_id == r.id, A.data["email"].astext == email)) >= 3:
        raise HTTPException(409, "We already have your answer. A leader will read it.")
    pic = store(db, blob, photo.filename or "", type("Nobody", (), {"id": None}), title=b.full_name, alt_text=b.full_name, category="applicant", is_public=False) if blob else None
    db.add(A(round_id=r.id, status="waiting", photo_id=pic.id if pic else None, data={**v, "email": email, "voice": b.voice, "joined_year": b.joined_year}))
    notify(db, users_with(db, "members.manage"), f"Member information to check: {b.full_name}"[:160], "", "/dashboard/member-info")
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- the leaders
class RoundIn(In):
    title: str = Field(min_length=3, max_length=160)
    note: str = Field(default="", max_length=3000)
    needed: list[Literal[FIELDS]] = Field(default_factory=lambda: ["full_name", "phone", "photo"], max_length=len(FIELDS))
    closes_on: date | None = None
    must: bool = False
    guests: bool = True


class NewRound(RoundIn):
    news: bool = True      # an announcement with a button
    banner: bool = False   # the running notice at the top of the website
    tell: bool = True


def address(r: m.InfoRound) -> str:
    return f"{get_settings().app_url}/info/{r.token}"


def round_out(db: Session, r: m.InfoRound, people: list[User]) -> dict:
    A = m.InfoAnswer
    done = {u: t for u, t in db.execute(select(A.user_id, A.updated_at).where(A.round_id == r.id, A.status == "done", A.user_id.is_not(None))).all()}
    link = address(r)
    return {"id": r.id, "title": r.title, "note": r.note, "needed": r.needed, "closes_on": r.closes_on, "must": r.must, "guests": r.guests, "is_open": r.is_open, "over": is_over(db, r), "link": link, "created_at": r.created_at,
            "qr": segno.make(link, error="m").svg_data_uri(scale=6, dark="#071C46", light="#fff", border=2), "done": sum(u.id in done for u in people), "all": len(people),
            "missing": [{"id": u.id, "name": u.full_name, "photo_id": u.photo_id, "section": u.section.name if u.section else ""} for u in people if u.id not in done]}


def everybody(db: Session) -> list[User]:
    return sorted(active_members(db), key=lambda u: u.full_name.lower())


@router.get("/member-info")
def rounds(user: User = Depends(LEAD), db: Session = Depends(get_db)):
    people, A = everybody(db), m.InfoAnswer
    waiting = []
    for a, title in db.execute(select(A, m.InfoRound.title).join(m.InfoRound, m.InfoRound.id == A.round_id).where(A.status == "waiting").order_by(A.created_at)).all():
        u = db.scalar(select(User).where(User.email == a.data.get("email", "")))
        waiting.append({"id": a.id, "round": title, "data": a.data, "photo_id": a.photo_id, "created_at": a.created_at, "match": u.full_name if u else ""})
    return {"rounds": [round_out(db, r, people) for r in db.scalars(select(m.InfoRound).order_by(m.InfoRound.created_at.desc()).limit(20))], "waiting": waiting, "fields": FIELDS,
            "people": [person(u, db) | {"id": u.id} for u in people], "sections": [{"id": s.id, "name": s.name} for s in db.scalars(select(m.VocalSection).order_by(m.VocalSection.position))], "families": [{"id": s.id, "name": s.name} for s in db.scalars(select(m.ChoirFamily).order_by(m.ChoirFamily.position))]}


@router.post("/member-info", status_code=201)
def start(body: NewRound, request: Request, user: User = Depends(LEAD), db: Session = Depends(get_db)):
    r = m.InfoRound(**body.model_dump(exclude={"news", "banner", "tell"}), token=secrets.token_urlsafe(12), created_by=user.id)
    db.add(r)
    db.flush()
    path = f"/info/{r.token}"
    if body.news:
        db.add(m.NewsPost(slug=f"member-information-{r.token[:8].lower().replace('_', 'x').strip('-')}", kind="announcement", audience="public" if body.guests else "members", title=body.title, summary=body.note[:380] or body.title, body=body.note,
                          is_published=True, published_on=local_now(db).date(), expires_on=body.closes_on, link_url=path, link_label="Open the form"))
    if body.banner:
        home = get_group(db, "home")
        v = {**home.model_dump(mode="json"), "notice": body.title, "notice_url": path}
        if row := db.get(m.SiteSetting, "home"):
            row.value, row.updated_by = v, user.id
        else:
            db.add(m.SiteSetting(group="home", value=v, updated_by=user.id))
    if body.tell:
        notify(db, [u for u in active_members(db) if u.id != user.id], body.title, body.note[:300], path)
    audit(db, user, "info.started", "info_round", r.id, r.title, request=request)
    db.commit()
    return rounds(user, db)


def one(db: Session, rid: UUID) -> m.InfoRound:
    r = db.get(m.InfoRound, rid)
    if not r:
        raise HTTPException(404, "This form does not exist.")
    return r


@router.put("/member-info/{rid}")
def change(rid: UUID, body: RoundIn, user: User = Depends(LEAD), db: Session = Depends(get_db)):
    r = one(db, rid)
    for k, v in body.model_dump().items():
        setattr(r, k, v)
    db.commit()
    return rounds(user, db)


class StepIn(In):
    action: Literal["open", "close", "remind"]


@router.post("/member-info/{rid}")
def step(rid: UUID, body: StepIn, request: Request, user: User = Depends(LEAD), db: Session = Depends(get_db)):
    r = one(db, rid)
    if body.action == "remind":
        if is_over(db, r):
            raise HTTPException(409, "This form is closed.")
        rate_limit(db, f"inforemind:{r.id}", 2, 86400)
        ids = {x["id"] for x in round_out(db, r, everybody(db))["missing"]}
        notify(db, [u for u in active_members(db) if u.id in ids], f"Please fill in: {r.title}"[:160], "", f"/info/{r.token}")
    else:
        r.is_open = body.action == "open"
        audit(db, user, f"info.{body.action}", "info_round", r.id, r.title, request=request)
    db.commit()
    return rounds(user, db)


class DecideIn(In):
    accept: bool


@router.post("/member-info/answers/{aid}")
def decide_guest(aid: UUID, body: DecideIn, request: Request, user: User = Depends(LEAD), db: Session = Depends(get_db)):
    """Accepting writes the details into the account with the same email. Without an account, a new member is made; the person chooses a password with "Forgot password"."""
    a = db.scalar(select(m.InfoAnswer).where(m.InfoAnswer.id == aid).with_for_update())
    if not a or a.status != "waiting":
        raise HTTPException(409, "This was already decided. Refresh the page.")
    a.decided_by = user.id
    d = a.data
    if not body.accept:
        a.status = "declined"
        if a.photo_id and (pic := db.get(m.MediaAsset, a.photo_id)):
            pic.deleted_at = now()
        a.photo_id, a.data = None, {"email": d.get("email", "")}
        audit(db, user, "info.declined", "info_answer", a.id, d.get("full_name", ""), request=request)
        db.commit()
        return rounds(user, db)
    u = db.scalar(select(User).where(User.email == d["email"]))
    if u:
        guard_target(user, u)
        if u.membership_status != "approved":
            raise HTTPException(409, "This person has an open application. Decide about it on the Members page first.")
    else:
        section = db.scalar(select(m.VocalSection).where(m.VocalSection.name == d.get("voice", "")))
        joined = date(d["joined_year"], 1, 1) if d.get("joined_year") else local_now(db).date()
        u = User(email=d["email"], full_name=d["full_name"], membership_status="approved", joined_on=min(joined, local_now(db).date()), section_id=section.id if section else None, terms_accepted_at=a.created_at, profile=m.MemberProfile())
        db.add(u)
        db.flush()
        give_role(db, u, "member")
        give_number(db, u)
        db.add(m.MembershipEvent(user_id=u.id, actor_id=user.id, from_status="pending", to_status="approved", note=""))
    u.profile = u.profile or m.MemberProfile()
    v = checked(d, whole_profile(u)).model_dump()
    for k in ASKED:
        if k in d:
            setattr(u if k in USER_FIELDS else u.profile, k, v[k])
    if a.photo_id and (pic := db.get(m.MediaAsset, a.photo_id)):
        if u.photo_id and (old := db.get(m.MediaAsset, u.photo_id)):
            old.deleted_at = now()
        pic.category, u.photo_id = "profile", pic.id
    if db.scalar(select(m.InfoAnswer.id).where(m.InfoAnswer.round_id == a.round_id, m.InfoAnswer.user_id == u.id)):
        db.delete(a)  # there is already an answer of this person
    else:
        a.user_id, a.status, a.data, a.photo_id = u.id, "done", {}, None
    audit(db, user, "info.accepted", "user", u.id, u.full_name, request=request)
    db.commit()
    return rounds(user, db)


# ---------------------------------------------------------------- the complete list on paper and in Excel
CATEGORY = {"student": "Student", "graduate": "Graduate", "other": "Other", "": ""}


def agreed(db: Session) -> set:
    """Who sent the form knows that the leaders read the date of birth. For everybody else the choice of the birthday page counts."""
    return set(db.scalars(select(m.InfoAnswer.user_id).where(m.InfoAnswer.status == "done", m.InfoAnswer.user_id.is_not(None))))


def person(u: User, db: Session, ok: set | None = None) -> dict:
    p = u.profile or m.MemberProfile()
    if ok is None:
        ok = db.info.setdefault("agreed", None) or db.info.update(agreed=agreed(db)) or db.info["agreed"]
    shown = u.id in ok or p.birthday_visibility in ("choir", "leadership")
    return {"photo_id": u.photo_id, "name": u.full_name, "preferred": p.preferred_name or "", "number": u.membership_number or "", "voice": u.section.name if u.section else "", "family": u.family.name if u.family else "", "section_id": u.section_id, "family_id": u.family_id,
            "offices": ", ".join(r.role.name for r in u.roles if r.role_code not in ("member", "alumni")), "phone": u.phone, "email": u.email, "born": p.date_of_birth if shown else None, "joined": u.joined_on, "address": p.address or "", "emergency": p.emergency_contact or "",
            "category": CATEGORY.get(p.applicant_category or "", ""), "occupation": p.occupation or "", "school": p.institution or "", "study": ", ".join(x for x in (p.college, p.department, p.programme, f"year {p.year_of_study}" if p.year_of_study else "") if x), "range": p.vocal_range or "", "complete": u.id in ok}


def chosen(db: Session, section: str, family: str) -> tuple[list[dict], str]:
    ok, people = agreed(db), everybody(db)
    for value, key, model in ((section, "section_id", m.VocalSection), (family, "family_id", m.ChoirFamily)):
        if value:
            try:
                g = db.get(model, UUID(value))
            except ValueError:
                g = None
            if not g:
                raise HTTPException(422, "Choose a group from the list.")
            people = [u for u in people if getattr(u, key) == g.id]
    return [person(u, db, ok) for u in people], ""


@router.get("/member-info/files/members.pdf")
def members_pdf(request: Request, style: Literal["cards", "list"] = "cards", section: str = "", family: str = "", lang: Literal["en", "fr", "rw", "sw"] = "en", view: bool = False, user: User = Depends(LEAD), db: Session = Depends(get_db)):
    rows, _ = chosen(db, section, family)
    audit(db, user, "members.exported", "user", "", f"PDF, {len(rows)} members", request=request)
    db.commit()
    return (pdf.member_cards if style == "cards" else pdf.member_list)(db, rows, lang, pdf.say(lang, "{0} members", len(rows)), view)


@router.get("/member-info/files/{uid}.pdf")
def one_pdf(uid: UUID, request: Request, lang: Literal["en", "fr", "rw", "sw"] = "en", view: bool = False, user: User = Depends(LEAD), db: Session = Depends(get_db)):
    u = db.get(User, uid)
    if not u or u.id not in {x.id for x in active_members(db)}:
        raise HTTPException(404, "Account not found.")
    audit(db, user, "members.exported", "user", u.id, f"PDF, {u.full_name}", request=request)
    db.commit()
    return pdf.member_cards(db, [person(u, db)], lang, u.full_name, view)


@router.get("/member-info/files/members-with-photos")
def members_excel(request: Request, section: str = "", family: str = "", user: User = Depends(LEAD), db: Session = Depends(get_db)):
    rows, _ = chosen(db, section, family)
    pics = pdf.photos(db, [p["photo_id"] for p in rows], 180)
    head = ["Photo", "Name", "Preferred name", "Membership number", "Voice", "Family", "Offices", "Phone", "Email", "Date of birth", "Joined", "Address", "Emergency contact", "Category", "Occupation", "School or university", "Study", "Vocal range", "Form completed"]
    keys = ("name", "preferred", "number", "voice", "family", "offices", "phone", "email", "born", "joined", "address", "emergency", "category", "occupation", "school", "study", "range", "complete")
    audit(db, user, "members.exported", "user", "", f"Excel, {len(rows)} members", request=request)
    db.commit()
    return xlsx_file("cims-members", [("Members", head, [["", *(p[k] for k in keys)] for p in rows])], [pics.get(p["photo_id"]) for p in rows])
