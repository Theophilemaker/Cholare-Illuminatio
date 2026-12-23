"""Database models. Every change here needs an Alembic migration."""
from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer,
                        String, Text, UniqueConstraint, func, text)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .core.db import Base


def pk():
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))


def fk(target: str, ondelete: str = "SET NULL", nullable: bool = True, use_alter: bool = False, **kw):
    return mapped_column(UUID(as_uuid=True), ForeignKey(target, ondelete=ondelete, use_alter=use_alter), nullable=nullable, **kw)


def ts():
    return mapped_column(DateTime(timezone=True), nullable=True)


class Stamped:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ---------------------------------------------------------------- access control
class Role(Base):
    __tablename__ = "roles"
    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    # Super Admin, Admin and President are all full-access: identical control, never editable apart.
    is_full_access: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    is_leadership: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    position: Mapped[int] = mapped_column(Integer, default=100, server_default="100")
    permissions: Mapped[list[RolePermission]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code", ondelete="CASCADE"), primary_key=True)
    permission: Mapped[str] = mapped_column(String(60), primary_key=True)


class UserRole(Base):
    __tablename__ = "user_roles"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code", ondelete="CASCADE"), primary_key=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    role: Mapped[Role] = relationship(lazy="joined")


# ---------------------------------------------------------------- people
class ChoirFamily(Base, Stamped):
    __tablename__ = "choir_families"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(60), unique=True)
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    leader_id: Mapped[uuid.UUID | None] = fk("users.id", use_alter=True)
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class User(Base, Stamped):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = pk()
    email: Mapped[str] = mapped_column(String(254), unique=True)  # always stored lower-case
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(30), default="", server_default="")
    password_hash: Mapped[str | None] = mapped_column(Text)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    # Email verification, account status and membership approval are three separate things.
    email_verified_at: Mapped[datetime | None] = ts()
    account_status: Mapped[str] = mapped_column(String(20), default="active", server_default="active")
    membership_status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending", index=True)
    membership_number: Mapped[str | None] = mapped_column(String(30), unique=True)
    joined_on: Mapped[date | None] = mapped_column(Date)
    family_id: Mapped[uuid.UUID | None] = fk("choir_families.id", index=True)
    photo_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    totp_secret_enc: Mapped[str | None] = mapped_column(Text)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    totp_last_step: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    failed_logins: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = ts()
    last_login_at: Mapped[datetime | None] = ts()
    email_updates: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    terms_accepted_at: Mapped[datetime | None] = ts()
    roles: Mapped[list[UserRole]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    profile: Mapped[MemberProfile | None] = relationship(cascade="all, delete-orphan", lazy="selectin", uselist=False)
    family: Mapped[ChoirFamily | None] = relationship(foreign_keys=[family_id], lazy="selectin")
    __table_args__ = (
        CheckConstraint("account_status in ('active','suspended','deactivated')", name="ck_users_account_status"),
        CheckConstraint("membership_status in ('pending','info_requested','approved','rejected')", name="ck_users_membership_status"),
        CheckConstraint("email = lower(email)", name="ck_users_email_lower"),
    )


class MemberProfile(Base, Stamped):
    __tablename__ = "member_profiles"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    preferred_name: Mapped[str] = mapped_column(String(80), default="", server_default="")
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    birthday_visibility: Mapped[str] = mapped_column(String(20), default="private", server_default="private")
    show_birth_year: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    applicant_category: Mapped[str] = mapped_column(String(20), default="", server_default="")
    institution: Mapped[str] = mapped_column(String(160), default="", server_default="")
    college: Mapped[str] = mapped_column(String(160), default="", server_default="")
    department: Mapped[str] = mapped_column(String(160), default="", server_default="")
    programme: Mapped[str] = mapped_column(String(160), default="", server_default="")
    year_of_study: Mapped[int | None] = mapped_column(Integer)
    student_number: Mapped[str] = mapped_column(String(60), default="", server_default="")
    graduation_year: Mapped[int | None] = mapped_column(Integer)
    occupation: Mapped[str] = mapped_column(String(160), default="", server_default="")
    address: Mapped[str] = mapped_column(String(240), default="", server_default="")
    emergency_contact: Mapped[str] = mapped_column(String(240), default="", server_default="")
    vocal_range: Mapped[str] = mapped_column(String(40), default="", server_default="")
    interests: Mapped[str] = mapped_column(Text, default="", server_default="")
    biography: Mapped[str] = mapped_column(Text, default="", server_default="")
    __table_args__ = (
        CheckConstraint("birthday_visibility in ('choir','leadership','private')", name="ck_profile_birthday_visibility"),
        CheckConstraint("applicant_category in ('','student','graduate','other')", name="ck_profile_category"),
    )


class MembershipEvent(Base):
    """Approval history: one row for each decision on an application."""
    __tablename__ = "membership_events"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    actor_id: Mapped[uuid.UUID | None] = fk("users.id")
    from_status: Mapped[str] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str] = mapped_column(Text, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OAuthIdentity(Base):
    __tablename__ = "oauth_identities"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    provider: Mapped[str] = mapped_column(String(20))
    subject: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(254), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("provider", "subject"),)


class LoginSession(Base):
    __tablename__ = "login_sessions"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)  # the token itself is never stored
    mfa_passed: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    remember: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    user_agent: Mapped[str] = mapped_column(String(255), default="", server_default="")
    ip: Mapped[str] = mapped_column(String(60), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OneTimeToken(Base):
    __tablename__ = "one_time_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    purpose: Mapped[str] = mapped_column(String(20))  # verify | reset
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = ts()


class RateLimit(Base):
    __tablename__ = "rate_limits"
    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    count: Mapped[int] = mapped_column(Integer, default=0)


# ---------------------------------------------------------------- website content
class MediaAsset(Base, Stamped):
    __tablename__ = "media_assets"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160), default="", server_default="")
    alt_text: Mapped[str] = mapped_column(String(300), default="", server_default="")
    caption: Mapped[str] = mapped_column(String(300), default="", server_default="")
    category: Mapped[str] = mapped_column(String(30), default="general", server_default="general")
    in_gallery: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    storage_backend: Mapped[str] = mapped_column(String(20))
    storage_key: Mapped[str] = mapped_column(String(200))  # folder that holds original + WebP sizes
    original_name: Mapped[str] = mapped_column(String(200), default="", server_default="")
    mime: Mapped[str] = mapped_column(String(60))
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    size_bytes: Mapped[int] = mapped_column(Integer)
    widths: Mapped[list[int]] = mapped_column(JSONB)
    uploaded_by: Mapped[uuid.UUID | None] = fk("users.id", use_alter=True)
    deleted_at: Mapped[datetime | None] = ts()


class SiteSetting(Base):
    """One JSON document per group: identity, login_page, register_page, home, contact ..."""
    __tablename__ = "site_settings"
    group: Mapped[str] = mapped_column("group_key", String(40), primary_key=True)
    value: Mapped[dict] = mapped_column(JSONB)
    updated_by: Mapped[uuid.UUID | None] = fk("users.id")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class HeroSlide(Base, Stamped):
    __tablename__ = "hero_slides"
    id: Mapped[uuid.UUID] = pk()
    eyebrow: Mapped[str] = mapped_column(String(80), default="", server_default="")
    title: Mapped[str] = mapped_column(String(120))
    subtitle: Mapped[str] = mapped_column(String(160), default="", server_default="")
    caption: Mapped[str] = mapped_column(String(400), default="", server_default="")
    primary_label: Mapped[str] = mapped_column(String(40), default="", server_default="")
    primary_url: Mapped[str] = mapped_column(String(300), default="", server_default="")
    secondary_label: Mapped[str] = mapped_column(String(40), default="", server_default="")
    secondary_url: Mapped[str] = mapped_column(String(300), default="", server_default="")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    fallback_image: Mapped[str] = mapped_column(String(200), default="", server_default="")
    focal_x: Mapped[int] = mapped_column(Integer, default=50, server_default="50")
    focal_y: Mapped[int] = mapped_column(Integer, default=40, server_default="40")
    overlay: Mapped[int] = mapped_column(Integer, default=70, server_default="70")
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class Page(Base, Stamped):
    __tablename__ = "pages"
    id: Mapped[uuid.UUID] = pk()
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    title: Mapped[str] = mapped_column(String(160))
    subtitle: Mapped[str] = mapped_column(String(300), default="", server_default="")
    body: Mapped[str] = mapped_column(Text, default="", server_default="")  # Markdown
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class NewsPost(Base, Stamped):
    __tablename__ = "news_posts"
    id: Mapped[uuid.UUID] = pk()
    slug: Mapped[str] = mapped_column(String(160), unique=True)
    kind: Mapped[str] = mapped_column(String(20), default="news", server_default="news")  # news|announcement|achievement|story
    audience: Mapped[str] = mapped_column(String(20), default="public", server_default="public")  # public|members
    title: Mapped[str] = mapped_column(String(160))
    summary: Mapped[str] = mapped_column(String(400), default="", server_default="")
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    published_on: Mapped[date | None] = mapped_column(Date)
    expires_on: Mapped[date | None] = mapped_column(Date)


class Faq(Base, Stamped):
    """Public questions and answers. Also the approved knowledge the AI assistant may use."""
    __tablename__ = "faqs"
    id: Mapped[uuid.UUID] = pk()
    question: Mapped[str] = mapped_column(String(300))
    answer: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class Song(Base, Stamped):
    __tablename__ = "songs"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(200))
    composer: Mapped[str] = mapped_column(String(160), default="", server_default="")
    arranger: Mapped[str] = mapped_column(String(160), default="", server_default="")
    language: Mapped[str] = mapped_column(String(60), default="", server_default="")
    category: Mapped[str] = mapped_column(String(80), default="", server_default="")
    difficulty: Mapped[str] = mapped_column(String(20), default="", server_default="")
    voice_parts: Mapped[str] = mapped_column(String(80), default="SATB", server_default="SATB")
    learning_status: Mapped[str] = mapped_column(String(30), default="planned", server_default="planned")
    notes: Mapped[str] = mapped_column(Text, default="", server_default="")
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class Video(Base, Stamped):
    """YouTube metadata only. Video files are never stored here."""
    __tablename__ = "videos"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    category: Mapped[str] = mapped_column(String(40), default="performance", server_default="performance")
    provider: Mapped[str] = mapped_column(String(20), default="youtube", server_default="youtube")
    youtube_id: Mapped[str] = mapped_column(String(20))
    recorded_on: Mapped[date | None] = mapped_column(Date)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class Leader(Base, Stamped):
    """People shown on the public Leadership page. History is kept through end_date."""
    __tablename__ = "leaders"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120))
    role_title: Mapped[str] = mapped_column(String(80))
    message: Mapped[str] = mapped_column(Text, default="", server_default="")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


# ---------------------------------------------------------------- activities
class Event(Base, Stamped):
    """Rehearsals, performances, meetings and every other dated activity."""
    __tablename__ = "events"
    id: Mapped[uuid.UUID] = pk()
    kind: Mapped[str] = mapped_column(String(30), default="event", server_default="event")
    title: Mapped[str] = mapped_column(String(160))
    summary: Mapped[str] = mapped_column(String(300), default="", server_default="")
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime | None] = ts()
    venue: Mapped[str] = mapped_column(String(200), default="", server_default="")
    audience: Mapped[str] = mapped_column(String(20), default="public", server_default="public")  # public|members
    family_id: Mapped[uuid.UUID | None] = fk("choir_families.id")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    status: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft")
    registration_open: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    capacity: Mapped[int | None] = mapped_column(Integer)
    __table_args__ = (
        CheckConstraint("status in ('draft','published','cancelled','archived')", name="ck_events_status"),
        CheckConstraint("ends_at is null or ends_at >= starts_at", name="ck_events_times"),
    )


class EventRegistration(Base):
    __tablename__ = "event_registrations"
    id: Mapped[uuid.UUID] = pk()
    event_id: Mapped[uuid.UUID] = fk("events.id", "CASCADE", False)
    user_id: Mapped[uuid.UUID | None] = fk("users.id")
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254))
    phone: Mapped[str] = mapped_column(String(30), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("event_id", "email"),)


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    id: Mapped[uuid.UUID] = pk()
    event_id: Mapped[uuid.UUID] = fk("events.id", "CASCADE", False)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    status: Mapped[str] = mapped_column(String(10))
    note: Mapped[str] = mapped_column(String(200), default="", server_default="")
    recorded_by: Mapped[uuid.UUID | None] = fk("users.id")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    __table_args__ = (
        UniqueConstraint("event_id", "user_id"),
        CheckConstraint("status in ('present','absent','late','excused')", name="ck_attendance_status"),
    )


# ---------------------------------------------------------------- forms and alumni
class Submission(Base, Stamped):
    """Messages from the public contact forms."""
    __tablename__ = "submissions"
    id: Mapped[uuid.UUID] = pk()
    reference: Mapped[str] = mapped_column(String(20), unique=True)
    kind: Mapped[str] = mapped_column(String(20), default="contact", server_default="contact")  # contact|alumni|support
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254))
    phone: Mapped[str] = mapped_column(String(30), default="", server_default="")
    subject: Mapped[str] = mapped_column(String(160))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="new", server_default="new")
    history: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default="[]")


class NewsletterSubscriber(Base):
    __tablename__ = "newsletter_subscribers"
    email: Mapped[str] = mapped_column(String(254), primary_key=True)
    unsubscribe_token: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AlumniProfile(Base, Stamped):
    __tablename__ = "alumni_profiles"
    id: Mapped[uuid.UUID] = pk()
    email: Mapped[str] = mapped_column(String(254), index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(30), default="", server_default="")
    years_active: Mapped[str] = mapped_column(String(40), default="", server_default="")
    voice_family: Mapped[str] = mapped_column(String(30), default="", server_default="")
    occupation: Mapped[str] = mapped_column(String(160), default="", server_default="")
    location: Mapped[str] = mapped_column(String(120), default="", server_default="")
    story: Mapped[str] = mapped_column(Text, default="", server_default="")
    offers_mentorship: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    consent_directory: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")  # pending|approved|rejected


# ---------------------------------------------------------------- notifications and birthdays
class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    url: Mapped[str] = mapped_column(String(300), default="", server_default="")
    read_at: Mapped[datetime | None] = ts()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (Index("ix_notifications_user_created", "user_id", "created_at"),)


class EmailLog(Base):
    __tablename__ = "email_log"
    id: Mapped[uuid.UUID] = pk()
    recipient: Mapped[str] = mapped_column(String(254))
    template: Mapped[str] = mapped_column(String(40))
    subject: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20))  # accepted | failed | not_configured
    error: Mapped[str] = mapped_column(String(300), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class GreetingTemplate(Base, Stamped):
    __tablename__ = "greeting_templates"
    id: Mapped[uuid.UUID] = pk()
    style: Mapped[str] = mapped_column(String(30), default="spiritual", server_default="spiritual")
    body: Mapped[str] = mapped_column(Text)  # may contain {name}
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class BirthdayCelebration(Base):
    __tablename__ = "birthday_celebrations"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False)
    year: Mapped[int] = mapped_column(Integer)
    greeting: Mapped[str] = mapped_column(Text)
    announced: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # This constraint is what makes repeated runs safe: one celebration per member per year.
    __table_args__ = (UniqueConstraint("user_id", "year"),)


class JobRun(Base):
    __tablename__ = "job_runs"
    id: Mapped[uuid.UUID] = pk()
    job: Mapped[str] = mapped_column(String(40))
    trigger: Mapped[str] = mapped_column(String(20))  # schedule | manual
    status: Mapped[str] = mapped_column(String(20))
    detail: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


# ---------------------------------------------------------------- AI
class AIProvider(Base, Stamped):
    __tablename__ = "ai_providers"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(60))
    base_url: Mapped[str] = mapped_column(String(300))
    api_key_enc: Mapped[str] = mapped_column(Text)
    key_hint: Mapped[str] = mapped_column(String(10), default="", server_default="")
    model: Mapped[str] = mapped_column(String(120), default="", server_default="")
    priority: Mapped[int] = mapped_column(Integer, default=1, server_default="1")  # 1 is tried first
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    last_test_ok: Mapped[bool | None] = mapped_column(Boolean)
    last_test_message: Mapped[str] = mapped_column(String(300), default="", server_default="")


class AIUsage(Base):
    """Numbers only: prompts and answers are not kept."""
    __tablename__ = "ai_usage"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID | None] = fk("users.id")
    assistant: Mapped[str] = mapped_column(String(40))
    provider: Mapped[str] = mapped_column(String(60), default="", server_default="")
    model: Mapped[str] = mapped_column(String(120), default="", server_default="")
    ok: Mapped[bool] = mapped_column(Boolean)
    tokens: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    seconds: Mapped[float] = mapped_column(Float, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


# ---------------------------------------------------------------- audit
class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    actor_id: Mapped[uuid.UUID | None] = fk("users.id")
    actor_name: Mapped[str] = mapped_column(String(120), default="", server_default="")
    action: Mapped[str] = mapped_column(String(60), index=True)
    target_type: Mapped[str] = mapped_column(String(40), default="", server_default="")
    target_id: Mapped[str] = mapped_column(String(60), default="", server_default="")
    summary: Mapped[str] = mapped_column(String(300), default="", server_default="")
    before: Mapped[dict | None] = mapped_column(JSONB)
    after: Mapped[dict | None] = mapped_column(JSONB)
    ip: Mapped[str] = mapped_column(String(60), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
