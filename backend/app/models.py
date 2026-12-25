"""Database models. Every change here needs an Alembic migration."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer, LargeBinary, Numeric,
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
    # Only the Admin has full access.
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
class VocalSection(Base, Stamped):
    """The musical structure: Soprano, Alto, Tenor, Bass. Each voice has its own leader."""
    __tablename__ = "vocal_sections"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(60), unique=True)
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    leader_id: Mapped[uuid.UUID | None] = fk("users.id", use_alter=True)
    assistant_id: Mapped[uuid.UUID | None] = fk("users.id", use_alter=True)
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class ChoirFamily(Base, Stamped):
    """The social structure: a mixed group with members of every voice, made by Suivi des membres."""
    __tablename__ = "choir_families"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(60), unique=True)
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    leader_id: Mapped[uuid.UUID | None] = fk("users.id", use_alter=True)
    assistant_id: Mapped[uuid.UUID | None] = fk("users.id", use_alter=True)
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class User(Base, Stamped):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = pk()
    email: Mapped[str] = mapped_column(String(254), unique=True)  # always stored lower-case
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(30), default="", server_default="")
    password_hash: Mapped[str | None] = mapped_column(Text)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    muted: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # notification topics switched off by the person
    # Email verification, account status and membership approval are three separate things.
    email_verified_at: Mapped[datetime | None] = ts()
    account_status: Mapped[str] = mapped_column(String(20), default="active", server_default="active")
    membership_status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending", index=True)
    membership_number: Mapped[str | None] = mapped_column(String(30), unique=True)
    joined_on: Mapped[date | None] = mapped_column(Date)
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id", index=True)  # the voice: chosen by the Director of Music
    family_id: Mapped[uuid.UUID | None] = fk("choir_families.id", index=True)  # the mixed family: chosen by Suivi des membres
    photo_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    totp_secret_enc: Mapped[str | None] = mapped_column(Text)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    totp_last_step: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    failed_logins: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = ts()
    last_login_at: Mapped[datetime | None] = ts()
    language: Mapped[str] = mapped_column(String(2), default="en", server_default="en")  # for emails: en, rw, fr, sw
    email_updates: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    terms_accepted_at: Mapped[datetime | None] = ts()
    # The public Leadership page. auto = shown while the person has one of the five main offices.
    public_leader: Mapped[str] = mapped_column(String(4), default="auto", server_default="auto")
    public_text: Mapped[str] = mapped_column(String(400), default="", server_default="")
    public_photo: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    card_code: Mapped[str | None] = mapped_column(String(32), unique=True)  # the QR code of the member card
    roles: Mapped[list[UserRole]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    profile: Mapped[MemberProfile | None] = relationship(cascade="all, delete-orphan", lazy="selectin", uselist=False)
    section: Mapped[VocalSection | None] = relationship(foreign_keys=[section_id], lazy="selectin")
    family: Mapped[ChoirFamily | None] = relationship(foreign_keys=[family_id], lazy="selectin")
    __table_args__ = (
        CheckConstraint("account_status in ('active','suspended','deactivated')", name="ck_users_account_status"),
        CheckConstraint("membership_status in ('pending','under_review','info_requested','approved','rejected','archived')", name="ck_users_membership_status"),
        CheckConstraint("email = lower(email)", name="ck_users_email_lower"),
        CheckConstraint("public_leader in ('auto','yes','no')", name="ck_users_public_leader"),
    )


class MemberProfile(Base, Stamped):
    __tablename__ = "member_profiles"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    preferred_name: Mapped[str] = mapped_column(String(80), default="", server_default="")
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    free_times: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # such as "5-evening": Saturday evening
    birthday_visibility: Mapped[str] = mapped_column(String(20), default="private", server_default="private")
    show_birth_year: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    wedding_on: Mapped[date | None] = mapped_column(Date)
    wedding_greeting: Mapped[str] = mapped_column(String(10), default="no", server_default="no")  # no | me | choir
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
        CheckConstraint("wedding_greeting in ('no','me','choir')", name="ck_profile_wedding_greeting"),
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
class Album(Base, Stamped):
    """What happened: the pictures of one Mass, concert or journey share these words."""
    __tablename__ = "albums"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    happened_on: Mapped[date | None] = mapped_column(Date)
    place: Mapped[str] = mapped_column(String(160), default="", server_default="")
    credit: Mapped[str] = mapped_column(String(120), default="", server_default="")


class ShortFilm(Base, Stamped):
    """The short film without sound that plays on the homepage. One small file; the browser makes it small before the upload."""
    __tablename__ = "short_films"
    id: Mapped[uuid.UUID] = pk()
    file_backend: Mapped[str] = mapped_column(String(20))
    file_key: Mapped[str] = mapped_column(String(200))
    file_mime: Mapped[str] = mapped_column(String(60))
    file_size: Mapped[int] = mapped_column(Integer)


class MediaAsset(Base, Stamped):
    __tablename__ = "media_assets"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160), default="", server_default="")
    alt_text: Mapped[str] = mapped_column(String(300), default="", server_default="")
    caption: Mapped[str] = mapped_column(String(300), default="", server_default="")
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    taken_on: Mapped[date | None] = mapped_column(Date)
    place: Mapped[str] = mapped_column(String(160), default="", server_default="")
    credit: Mapped[str] = mapped_column(String(120), default="", server_default="")  # who took the picture
    category: Mapped[str] = mapped_column(String(30), default="general", server_default="general")
    in_gallery: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    album_id: Mapped[uuid.UUID | None] = fk("albums.id")
    album: Mapped["Album | None"] = relationship(lazy="selectin")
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


class StoredFile(Base):
    """Picture files, used only when STORAGE_BACKEND=database (small or temporary sites). Never videos."""
    __tablename__ = "stored_files"
    key: Mapped[str] = mapped_column(String(300), primary_key=True)
    mime: Mapped[str] = mapped_column(String(60))
    data: Mapped[bytes] = mapped_column(LargeBinary)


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
    image_ids: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # more pictures behind the same words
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
    link_url: Mapped[str] = mapped_column(String(1500), default="", server_default="")  # a button, such as a form that everybody fills in
    link_label: Mapped[str] = mapped_column(String(60), default="", server_default="")
    is_important: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))  # stands first on the homepage
    record_id: Mapped[uuid.UUID | None] = fk("records.id", index=True)  # made in the Media Centre, after a second person approved it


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
    skills: Mapped[str] = mapped_column(String(1000), default="", server_default="")  # what a singer needs for it
    guidance: Mapped[str] = mapped_column(Text, default="", server_default="")  # how to prepare it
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
    youtube_privacy: Mapped[str] = mapped_column(String(10), default="", server_default="")  # what YouTube said last: public | unlisted | private


class YouTubeChannel(Base, Stamped):
    """The one channel of the choir. The key that YouTube gave us is encrypted."""
    __tablename__ = "youtube_channel"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    channel_id: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(200))
    refresh_token_enc: Mapped[str] = mapped_column(Text)
    problem: Mapped[str] = mapped_column(String(200), default="", server_default="")
    connected_by: Mapped[uuid.UUID | None] = fk("users.id")


class YouTubeUpload(Base):
    """A video on its way to YouTube, sent in small parts so that a weak connection can continue."""
    __tablename__ = "youtube_uploads"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False)
    title: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(40))
    recorded_on: Mapped[date | None] = mapped_column(Date)
    wanted: Mapped[str] = mapped_column(String(10))
    session_enc: Mapped[str] = mapped_column(Text)
    size: Mapped[int] = mapped_column(BigInteger)
    sent: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    video_id: Mapped[uuid.UUID | None] = fk("videos.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    description: Mapped[str] = mapped_column(Text, default="", server_default="")


class PrivateVideo(Base, Stamped):
    """Only for signed-in people. The file lives in a private bucket, and every link to it ends after an hour."""
    __tablename__ = "private_videos"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    category: Mapped[str] = mapped_column(String(40), default="rehearsal", server_default="rehearsal")
    recorded_on: Mapped[date | None] = mapped_column(Date)
    audience: Mapped[str] = mapped_column(String(10), default="members", server_default="members")
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id")
    family_id: Mapped[uuid.UUID | None] = fk("choir_families.id")
    people_ids: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    file_key: Mapped[str] = mapped_column(String(200))
    file_mime: Mapped[str] = mapped_column(String(60))
    file_size: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(10), default="uploading", server_default="uploading")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("audience in ('members','section','family','leaders','people')", name="ck_private_videos_audience"), CheckConstraint("status in ('uploading','ready')", name="ck_private_videos_status"))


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
    user_id: Mapped[uuid.UUID | None] = fk("users.id")  # filled when the office comes from an election
    office_id: Mapped[uuid.UUID | None] = fk("leadership_offices.id")
    election_id: Mapped[uuid.UUID | None] = fk("elections.id")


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
    reply_until: Mapped[datetime | None] = ts()  # members say until then if they can come
    venue: Mapped[str] = mapped_column(String(200), default="", server_default="")
    audience: Mapped[str] = mapped_column(String(20), default="public", server_default="public")  # public|members
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id")
    family_id: Mapped[uuid.UUID | None] = fk("choir_families.id")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    status: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft")
    registration_open: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    capacity: Mapped[int | None] = mapped_column(Integer)
    checklist: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{id, label, user_id, done}]
    # Social activities (family gatherings, celebrations, visits) use the same table, calendar and attendance.
    category: Mapped[str] = mapped_column(String(60), default="", server_default="", index=True)  # empty = not a social activity
    coordinator_id: Mapped[uuid.UUID | None] = fk("users.id")
    committee_id: Mapped[uuid.UUID | None] = fk("committees.id", index=True)  # who prepares it
    proposed_by: Mapped[uuid.UUID | None] = fk("users.id")
    budget: Mapped[int | None] = mapped_column(Integer)  # Rwandan francs, an estimate
    decision_note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    outcome: Mapped[str] = mapped_column(Text, default="", server_default="")
    __table_args__ = (
        CheckConstraint("status in ('draft','published','cancelled','archived','proposed','declined','private')", name="ck_events_status"),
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


# These four count in every number. "pending" and "na" (not applicable) never do.
COUNTED = ("present", "late", "excused", "absent")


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
        CheckConstraint("status in ('present','absent','late','excused','pending','na')", name="ck_attendance_status"),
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
    mentor_topics: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    mentor_skills: Mapped[str] = mapped_column(String(500), default="", server_default="")
    mentor_places: Mapped[int] = mapped_column(Integer, default=2, server_default="2")  # how many members at the same time
    consent_directory: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")  # pending|approved|rejected
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), unique=True)  # the account that opens the alumni area
    share_contact: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))  # other signed-in alumni may see email and phone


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


class Travel(Base, Stamped):
    """A journey of the choir."""
    __tablename__ = "travels"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    event_id: Mapped[uuid.UUID | None] = fk("events.id")
    coordinator_id: Mapped[uuid.UUID | None] = fk("users.id")
    destination: Mapped[str] = mapped_column(String(200))
    purpose: Mapped[str] = mapped_column(String(500), default="", server_default="")
    budget: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    meeting_point: Mapped[str] = mapped_column(String(200), default="", server_default="")
    leaves_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    returns_at: Mapped[datetime | None] = ts()
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft")
    advice: Mapped[str] = mapped_column(Text, default="", server_default="")
    vehicles: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{id, name, seats, driver, phone}]
    rooms: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{id, name, beds, place}]
    timetable: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{at, what}]
    checklist: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{id, label, done}]
    people: Mapped[list[TravelPerson]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    __table_args__ = (CheckConstraint("status in ('draft','open','done','cancelled')", name="ck_travels_status"), CheckConstraint("returns_at is null or returns_at >= leaves_at", name="ck_travels_times"))


class TravelPerson(Base):
    """What a person needs is private: only that person and the organisers read it. It is erased 30 days after the journey."""
    __tablename__ = "travel_people"
    travel_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("travels.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    answer: Mapped[str] = mapped_column(String(10), default="", server_default="")
    needs: Mapped[str] = mapped_column(String(500), default="", server_default="")
    vehicle: Mapped[str] = mapped_column(String(12), default="", server_default="")
    room: Mapped[str] = mapped_column(String(12), default="", server_default="")
    __table_args__ = (CheckConstraint("answer in ('','yes','no')", name="ck_travel_people_answer"),)


class FormDef(Base, Stamped):
    """A form that leaders build themselves."""
    __tablename__ = "form_defs"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    audience: Mapped[str] = mapped_column(String(10), default="members", server_default="members")
    fields: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{id, kind, label, hint, options, required}]
    steps: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # role codes that decide, one after the other
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft")
    closes_at: Mapped[datetime | None] = ts()
    once: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("audience in ('members','leaders','public')", name="ck_form_defs_audience"), CheckConstraint("status in ('draft','open','closed')", name="ck_form_defs_status"))


class FormEntry(Base, Stamped):
    """One filled-in form. The questions are copied, so a later change of the form never changes old answers."""
    __tablename__ = "form_entries"
    id: Mapped[uuid.UUID] = pk()
    reference: Mapped[str] = mapped_column(String(20), unique=True)
    form_id: Mapped[uuid.UUID] = fk("form_defs.id", "RESTRICT", False, index=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), default="", server_default="")
    fields: Mapped[list] = mapped_column(JSONB)
    answers: Mapped[dict] = mapped_column(JSONB)
    steps: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    step: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting", index=True)
    history: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{what, by, note, at}]
    __table_args__ = (CheckConstraint("status in ('waiting','returned','approved','rejected','received','withdrawn')", name="ck_form_entries_status"),)


class FollowUp(Base):
    """A contact with a member who was absent or needs attention. It is part of the member's own data and erased after a year."""
    __tablename__ = "follow_ups"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    by_id: Mapped[uuid.UUID | None] = fk("users.id")
    kind: Mapped[str] = mapped_column(String(10))
    note: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    next_on: Mapped[date | None] = mapped_column(Date, index=True)
    is_done: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("kind in ('call','visit','message','talk')", name="ck_follow_ups_kind"),)


class WelcomePath(Base, Stamped):
    """The first months of a new member: a companion and some steps. The person, the companion, the family leader and Suivi des membres see it."""
    __tablename__ = "welcome_paths"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    companion_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    done: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # codes of the steps that people tick
    finished_at: Mapped[datetime | None] = ts()


class Automation(Base, Stamped):
    """What a leader chose for one automation. The work itself is described in services/automation.py."""
    __tablename__ = "automations"
    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    params: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    updated_by: Mapped[uuid.UUID | None] = fk("users.id")


class AutomationRun(Base):
    """One run. The unique key (automation + period) makes sure that the same work is never done twice."""
    __tablename__ = "automation_runs"
    id: Mapped[uuid.UUID] = pk()
    code: Mapped[str] = mapped_column(String(40), index=True)
    key: Mapped[str] = mapped_column(String(120), unique=True)
    trigger: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    detail: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    draft_title: Mapped[str] = mapped_column(String(160), default="", server_default="")
    draft: Mapped[str] = mapped_column(Text, default="", server_default="")
    error: Mapped[str] = mapped_column(String(200), default="", server_default="")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    finished_at: Mapped[datetime | None] = ts()
    __table_args__ = (CheckConstraint("status in ('running','ok','failed','waiting','rejected')", name="ck_automation_runs_status"),)


class AIAnswer(Base):
    """An answer that a person chose to keep. Only that person can read it. It is deleted after 90 days."""
    __tablename__ = "ai_answers"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    assistant: Mapped[str] = mapped_column(String(40))
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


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
    price: Mapped[Decimal] = mapped_column(Numeric(10, 4), default=0, server_default="0")  # US dollars for a million tokens, from the price list of the service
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


# ---------------------------------------------------------------- committees, tasks, meetings
class EventReply(Base):
    """A member says in advance whether they can come."""
    __tablename__ = "event_replies"
    event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    answer: Mapped[str] = mapped_column(String(10))
    note: Mapped[str] = mapped_column(String(200), default="", server_default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    __table_args__ = (CheckConstraint("answer in ('yes','no','maybe')", name="ck_event_replies_answer"),)


class Committee(Base, Stamped):
    __tablename__ = "committees"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120), unique=True)
    mandate: Mapped[str] = mapped_column(Text, default="", server_default="")
    chair_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    members: Mapped[list[CommitteeMember]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class CommitteeMember(Base):
    __tablename__ = "committee_members"
    committee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("committees.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)


class Meeting(Base, Stamped):
    __tablename__ = "meetings"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    venue: Mapped[str] = mapped_column(String(200), default="", server_default="")
    committee_id: Mapped[uuid.UUID | None] = fk("committees.id", index=True)
    agenda: Mapped[str] = mapped_column(Text, default="", server_default="")
    status: Mapped[str] = mapped_column(String(20), default="planned", server_default="planned")
    minutes: Mapped[str] = mapped_column(Text, default="", server_default="")
    minutes_status: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft")
    minutes_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_at: Mapped[datetime | None] = ts()
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    people: Mapped[list[MeetingPerson]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    __table_args__ = (
        CheckConstraint("status in ('planned','held','cancelled')", name="ck_meetings_status"),
        CheckConstraint("minutes_status in ('draft','submitted','approved')", name="ck_meetings_minutes_status"),
    )


class MeetingPerson(Base):
    __tablename__ = "meeting_people"
    meeting_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("meetings.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    presence: Mapped[str] = mapped_column(String(10), default="invited", server_default="invited")
    __table_args__ = (CheckConstraint("presence in ('invited','present','absent','excused')", name="ck_meeting_people_presence"),)


class Decision(Base, Stamped):
    __tablename__ = "decisions"
    id: Mapped[uuid.UUID] = pk()
    number: Mapped[str] = mapped_column(String(20), unique=True)
    meeting_id: Mapped[uuid.UUID | None] = fk("meetings.id", index=True)
    title: Mapped[str] = mapped_column(String(200))
    detail: Mapped[str] = mapped_column(Text, default="", server_default="")
    decided_on: Mapped[date] = mapped_column(Date)
    responsible_id: Mapped[uuid.UUID | None] = fk("users.id")
    status: Mapped[str] = mapped_column(String(20), default="open", server_default="open")
    __table_args__ = (CheckConstraint("status in ('open','in_progress','done','withdrawn')", name="ck_decisions_status"),)


class Task(Base, Stamped):
    __tablename__ = "tasks"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    priority: Mapped[str] = mapped_column(String(10), default="normal", server_default="normal")
    category: Mapped[str] = mapped_column(String(20), default="", server_default="")
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending", index=True)
    due_on: Mapped[date | None] = mapped_column(Date, index=True)
    committee_id: Mapped[uuid.UUID | None] = fk("committees.id", index=True)
    meeting_id: Mapped[uuid.UUID | None] = fk("meetings.id", index=True)
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    completed_at: Mapped[datetime | None] = ts()
    assignees: Mapped[list[TaskAssignee]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    __table_args__ = (
        CheckConstraint("priority in ('low','normal','high','urgent')", name="ck_tasks_priority"),
        CheckConstraint("status in ('pending','in_progress','under_review','completed','cancelled')", name="ck_tasks_status"),
    )


class TaskAssignee(Base):
    __tablename__ = "task_assignees"
    task_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)


class TaskUpdate(Base):
    """History of a task: status changes, progress notes and proof of completion."""
    __tablename__ = "task_updates"
    id: Mapped[uuid.UUID] = pk()
    task_id: Mapped[uuid.UUID] = fk("tasks.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id")
    status: Mapped[str] = mapped_column(String(20))
    note: Mapped[str] = mapped_column(Text, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------- music learning
class MusicResource(Base, Stamped):
    """Sheet music, practice recordings, lyrics, lessons and exercises for members."""
    __tablename__ = "music_resources"
    id: Mapped[uuid.UUID] = pk()
    kind: Mapped[str] = mapped_column(String(20), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    body: Mapped[str] = mapped_column(Text, default="", server_default="")  # Markdown, for lessons, lyrics and exercises
    objectives: Mapped[str] = mapped_column(Text, default="", server_default="")
    topic: Mapped[str] = mapped_column(String(20), default="song", server_default="song")
    level: Mapped[str] = mapped_column(String(10), default="easy", server_default="easy")
    song_id: Mapped[uuid.UUID | None] = fk("songs.id", index=True)
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id", index=True)  # empty = for every voice
    youtube_id: Mapped[str] = mapped_column(String(20), default="", server_default="")
    is_assigned: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))  # everyone in the voice should complete it
    due_on: Mapped[date | None] = mapped_column(Date)
    rights_note: Mapped[str] = mapped_column(String(300), default="", server_default="")
    timing: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [[second, line or page], …], so words and score follow the music
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    file_backend: Mapped[str] = mapped_column(String(20), default="", server_default="")
    file_key: Mapped[str] = mapped_column(String(300), default="", server_default="")
    file_name: Mapped[str] = mapped_column(String(200), default="", server_default="")
    file_mime: Mapped[str] = mapped_column(String(60), default="", server_default="")
    file_size: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (
        CheckConstraint("kind in ('sheet','audio','lyrics','video','lesson','exercise')", name="ck_music_resources_kind"),
        CheckConstraint("level in ('easy','medium','hard')", name="ck_music_resources_level"),
    )


class ResourceUse(Base):
    """One row for each member and resource: how often it was opened, and whether it is completed."""
    __tablename__ = "resource_use"
    resource_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("music_resources.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    opened: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    last_opened_at: Mapped[datetime | None] = ts()
    done_at: Mapped[datetime | None] = ts()
    pages: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # pages of a score that were read
    page_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    last_page: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class PracticeGoal(Base, Stamped):
    __tablename__ = "practice_goals"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    title: Mapped[str] = mapped_column(String(200))
    target_on: Mapped[date | None] = mapped_column(Date)
    progress: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    __table_args__ = (CheckConstraint("progress between 0 and 100", name="ck_practice_goals_progress"),)


class PracticeSlot(Base):
    """The weekly practice plan. The daily job reminds the member on these days."""
    __tablename__ = "practice_slots"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    weekday: Mapped[int] = mapped_column(Integer)  # 0 = Monday
    minutes: Mapped[int] = mapped_column(Integer)
    focus: Mapped[str] = mapped_column(String(200), default="", server_default="")
    __table_args__ = (CheckConstraint("weekday between 0 and 6 and minutes between 5 and 300", name="ck_practice_slots_values"),)


class PracticeSession(Base):
    __tablename__ = "practice_sessions"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    practised_on: Mapped[date] = mapped_column(Date)
    minutes: Mapped[int] = mapped_column(Integer)
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("minutes between 1 and 600", name="ck_practice_sessions_minutes"),)


class Quiz(Base, Stamped):
    __tablename__ = "quizzes"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    category: Mapped[str] = mapped_column(String(20), default="theory", server_default="theory")
    level: Mapped[str] = mapped_column(String(10), default="easy", server_default="easy")
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    questions: Mapped[list[QuizQuestion]] = relationship(cascade="all, delete-orphan", lazy="selectin", order_by="QuizQuestion.position")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    id: Mapped[uuid.UUID] = pk()
    quiz_id: Mapped[uuid.UUID] = fk("quizzes.id", "CASCADE", False, index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    kind: Mapped[str] = mapped_column(String(10))  # choice | truefalse | short
    prompt: Mapped[str] = mapped_column(String(500))
    options: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    answers: Mapped[list[str]] = mapped_column(JSONB)  # accepted answers; never sent before the quiz is handed in
    explanation: Mapped[str] = mapped_column(String(800), default="", server_default="")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id: Mapped[uuid.UUID] = pk()
    quiz_id: Mapped[uuid.UUID] = fk("quizzes.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    score: Mapped[int] = mapped_column(Integer)
    total: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RehearsalItem(Base):
    """One line of the Maestro's rehearsal plan."""
    __tablename__ = "rehearsal_items"
    id: Mapped[uuid.UUID] = pk()
    event_id: Mapped[uuid.UUID] = fk("events.id", "CASCADE", False, index=True)
    position: Mapped[int] = mapped_column(Integer)
    minutes: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    song_id: Mapped[uuid.UUID | None] = fk("songs.id")
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id")
    instructions: Mapped[str] = mapped_column(String(1000), default="", server_default="")


class RehearsalReview(Base, Stamped):
    __tablename__ = "rehearsal_reviews"
    event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), primary_key=True)
    objectives: Mapped[str] = mapped_column(Text, default="", server_default="")
    went_well: Mapped[str] = mapped_column(Text, default="", server_default="")
    to_improve: Mapped[str] = mapped_column(Text, default="", server_default="")
    next_steps: Mapped[str] = mapped_column(Text, default="", server_default="")
    share_review: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    updated_by: Mapped[uuid.UUID | None] = fk("users.id")


class MusicFeedback(Base):
    """Personal feedback from the Maestro. Only the member and music leaders can read it."""
    __tablename__ = "music_feedback"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    author_id: Mapped[uuid.UUID | None] = fk("users.id")
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Course(Base, Stamped):
    """A course of the Vocal Development Academy or of the Leadership Academy."""
    __tablename__ = "courses"
    id: Mapped[uuid.UUID] = pk()
    academy: Mapped[str] = mapped_column(String(12), index=True)
    title: Mapped[str] = mapped_column(String(160))
    about: Mapped[str] = mapped_column(Text, default="", server_default="")
    goals: Mapped[str] = mapped_column(Text, default="", server_default="")
    category: Mapped[str] = mapped_column(String(40))
    level: Mapped[str] = mapped_column(String(10), default="easy", server_default="easy")
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id", index=True)  # empty = for every voice
    teacher_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    starts_on: Mapped[date | None] = mapped_column(Date)
    ends_on: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft")
    certificate: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    lessons: Mapped[list[CourseLesson]] = relationship(cascade="all, delete-orphan", lazy="selectin", order_by="CourseLesson.position")
    __table_args__ = (CheckConstraint("academy in ('vocal','leadership')", name="ck_courses_academy"), CheckConstraint("status in ('draft','open','closed')", name="ck_courses_status"))


class CourseLesson(Base):
    __tablename__ = "course_lessons"
    id: Mapped[uuid.UUID] = pk()
    course_id: Mapped[uuid.UUID] = fk("courses.id", "CASCADE", False, index=True)
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    youtube_id: Mapped[str] = mapped_column(String(20), default="", server_default="")
    resource_id: Mapped[uuid.UUID | None] = fk("music_resources.id")
    quiz_id: Mapped[uuid.UUID | None] = fk("quizzes.id")
    at: Mapped[datetime | None] = ts()  # a workshop or an assessment where people meet
    place: Mapped[str] = mapped_column(String(160), default="", server_default="")
    task: Mapped[str] = mapped_column(Text, default="", server_default="")  # what the learner does and answers
    needs_check: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class CourseStudent(Base, Stamped):
    __tablename__ = "course_students"
    course_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    is_assigned: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    finished_at: Mapped[datetime | None] = ts()  # only after a teacher has verified it
    verified_by: Mapped[uuid.UUID | None] = fk("users.id")
    note: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    certificate_id: Mapped[uuid.UUID | None] = fk("certificates.id")


class LessonResult(Base, Stamped):
    """What one learner did in one lesson. Only this person and the teachers of the course read it."""
    __tablename__ = "lesson_results"
    lesson_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("course_lessons.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    answer: Mapped[str] = mapped_column(Text, default="", server_default="")
    result: Mapped[str] = mapped_column(String(10), default="done", server_default="done")
    feedback: Mapped[str] = mapped_column(String(2000), default="", server_default="")
    checked_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("result in ('waiting','again','done')", name="ck_lesson_results_result"),)


# ---------------------------------------------------------------- languages
class Translation(Base, Stamped):
    """The English text is the key. When it is edited, its translation no longer matches and is listed as missing."""
    __tablename__ = "translations"
    lang: Mapped[str] = mapped_column(String(2), primary_key=True)
    source_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(10), index=True)  # content | interface
    source: Mapped[str] = mapped_column(Text)
    target: Mapped[str] = mapped_column(Text)
    updated_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("lang in ('fr','rw','sw')", name="ck_translations_lang"),)


# ---------------------------------------------------------------- finance
# ---------------------------------------------------------------- alumni area
class Opportunity(Base, Stamped):
    """Jobs, training and scholarships. An alumni coordinator checks each one first."""
    __tablename__ = "opportunities"
    id: Mapped[uuid.UUID] = pk()
    kind: Mapped[str] = mapped_column(String(20), default="job", server_default="job")
    title: Mapped[str] = mapped_column(String(160))
    organisation: Mapped[str] = mapped_column(String(160), default="", server_default="")
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    url: Mapped[str] = mapped_column(String(300), default="", server_default="")
    closes_on: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(10), default="pending", server_default="pending", index=True)
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("status in ('pending','approved','closed')", name="ck_opportunities_status"),)


class Mentorship(Base, Stamped):
    """A member asks, the coordinator chooses a mentor, the mentor agrees. Only then do both see how to reach each other."""
    __tablename__ = "mentorships"
    id: Mapped[uuid.UUID] = pk()
    mentee_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    mentor_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    wished_id: Mapped[uuid.UUID | None] = fk("users.id")
    topic: Mapped[str] = mapped_column(String(20))
    goal: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="requested", server_default="requested", index=True)
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    started_on: Mapped[date | None] = mapped_column(Date)
    ended_on: Mapped[date | None] = mapped_column(Date)
    feedback: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")  # {"mentee": {"stars", "text"}, "mentor": {…}}
    __table_args__ = (CheckConstraint("status in ('requested','proposed','active','ended','declined','cancelled')", name="ck_mentorships_status"),)


class Contribution(Base, Stamped):
    """Support from former members. Money must also be recorded in Finance: this list is for thanking people, not for accounts."""
    __tablename__ = "contributions"
    id: Mapped[uuid.UUID] = pk()
    alumni_id: Mapped[uuid.UUID] = fk("alumni_profiles.id", "CASCADE", False, index=True)
    kind: Mapped[str] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(String(300))
    given_on: Mapped[date] = mapped_column(Date)
    created_by: Mapped[uuid.UUID | None] = fk("users.id")


# ---------------------------------------------------------------- history, certificates, handover, annual report
class HistoryEntry(Base, Stamped):
    """One verified moment of the choir's history. The source says where the fact comes from."""
    __tablename__ = "history_entries"
    id: Mapped[uuid.UUID] = pk()
    happened_on: Mapped[date] = mapped_column(Date, index=True)
    precision: Mapped[str] = mapped_column(String(5), default="day", server_default="day")
    kind: Mapped[str] = mapped_column(String(20), default="milestone", server_default="milestone")
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    source: Mapped[str] = mapped_column(String(300), default="", server_default="")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    youtube_id: Mapped[str] = mapped_column(String(20), default="", server_default="")
    document_id: Mapped[uuid.UUID | None] = fk("documents.id")
    event_id: Mapped[uuid.UUID | None] = fk("events.id")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class CertificateTemplate(Base, Stamped):
    __tablename__ = "certificate_templates"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120), unique=True)
    kind: Mapped[str] = mapped_column(String(20))
    language: Mapped[str] = mapped_column(String(2), default="en", server_default="en")
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class Certificate(Base, Stamped):
    """Never edited or deleted after it is issued. A wrong one is withdrawn, and the public check says so."""
    __tablename__ = "certificates"
    id: Mapped[uuid.UUID] = pk()
    number: Mapped[str] = mapped_column(String(20), unique=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    holder_name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(20))
    language: Mapped[str] = mapped_column(String(2), default="en", server_default="en")
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text)
    event_id: Mapped[uuid.UUID | None] = fk("events.id")
    signers: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    issued_on: Mapped[date] = mapped_column(Date)
    issued_by: Mapped[uuid.UUID | None] = fk("users.id")
    revoked_at: Mapped[datetime | None] = ts()
    revoke_reason: Mapped[str] = mapped_column(String(300), default="", server_default="")


class Handover(Base, Stamped):
    __tablename__ = "handovers"
    id: Mapped[uuid.UUID] = pk()
    office: Mapped[str] = mapped_column(String(120))
    outgoing_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    incoming_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    due_on: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(10), default="writing", server_default="writing")
    summary: Mapped[str] = mapped_column(Text, default="", server_default="")
    projects: Mapped[str] = mapped_column(Text, default="", server_default="")
    contacts: Mapped[str] = mapped_column(Text, default="", server_default="")
    advice: Mapped[str] = mapped_column(Text, default="", server_default="")
    items: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    document_ids: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    submitted_at: Mapped[datetime | None] = ts()
    received_at: Mapped[datetime | None] = ts()  # the new leader says: I have the papers and things
    completed_at: Mapped[datetime | None] = ts()
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("status in ('writing','ready','completed')", name="ck_handovers_status"),)


class AnnualReport(Base, Stamped):
    """The words of the leaders. The numbers are always counted again from the records."""
    __tablename__ = "annual_reports"
    year: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    foreword: Mapped[str] = mapped_column(Text, default="", server_default="")
    highlights: Mapped[str] = mapped_column(Text, default="", server_default="")
    challenges: Mapped[str] = mapped_column(Text, default="", server_default="")
    plans: Mapped[str] = mapped_column(Text, default="", server_default="")
    updated_by: Mapped[uuid.UUID | None] = fk("users.id")


# ---------------------------------------------------------------- documents
class Document(Base, Stamped):
    """Members read the approved version. A newer version stays with the people who prepare it until another leader approves it."""
    __tablename__ = "documents"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(30), index=True)
    tags: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    audience: Mapped[str] = mapped_column(String(10), default="leaders", server_default="leaders")
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    summary: Mapped[str] = mapped_column(Text, default="", server_default="")
    summary_status: Mapped[str] = mapped_column(String(10), default="", server_default="")  # empty | draft (by AI, not checked) | checked
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    people: Mapped[list[DocumentPerson]] = relationship(cascade="all, delete-orphan", lazy="selectin")
    versions: Mapped[list[DocumentVersion]] = relationship(cascade="all, delete-orphan", lazy="selectin", order_by="DocumentVersion.number")
    __table_args__ = (CheckConstraint("audience in ('people','leaders','members','public')", name="ck_documents_audience"),)


class DocumentPerson(Base):
    __tablename__ = "document_people"
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class DocumentVersion(Base):
    __tablename__ = "document_versions"
    id: Mapped[uuid.UUID] = pk()
    document_id: Mapped[uuid.UUID] = fk("documents.id", "CASCADE", False)
    number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft")
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    file_backend: Mapped[str] = mapped_column(String(20))
    file_key: Mapped[str] = mapped_column(String(300))
    file_name: Mapped[str] = mapped_column(String(200))
    file_mime: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column(Integer)
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    submitted_at: Mapped[datetime | None] = ts()
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    decided_at: Mapped[datetime | None] = ts()
    decision_note: Mapped[str] = mapped_column(Text, default="", server_default="")
    __table_args__ = (UniqueConstraint("document_id", "number", name="uq_document_versions_number"),
                      CheckConstraint("status in ('draft','review','returned','approved')", name="ck_document_versions_status"))


class DocumentOpen(Base):
    """Who opened which version, for documents that are not public."""
    __tablename__ = "document_opens"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    document_id: Mapped[uuid.UUID] = fk("documents.id", "CASCADE", False, index=True)
    number: Mapped[int] = mapped_column(Integer)
    user_id: Mapped[uuid.UUID | None] = fk("users.id", "CASCADE")
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------- recognition
class Award(Base, Stamped):
    __tablename__ = "awards"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    kind: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(160))
    awarded_on: Mapped[date] = mapped_column(Date)
    is_shared: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))  # the member decides who sees it
    text: Mapped[str] = mapped_column(Text, default="", server_default="")
    certificate_id: Mapped[uuid.UUID | None] = fk("certificates.id")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")


class AwardKind(Base, Stamped):
    """A reason for recognition, with its own badge. The choir makes and changes them."""
    __tablename__ = "award_kinds"
    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    about: Mapped[str] = mapped_column(String(300), default="", server_default="")
    icon: Mapped[str] = mapped_column(String(20), default="star", server_default="star")
    colour: Mapped[str] = mapped_column(String(10), default="gold", server_default="gold")
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


# ---------------------------------------------------------------- feedback, prayer, welfare and safeguarding
class CareRequest(Base):
    """Private requests. An anonymous one has no user at all, and only the day is kept, not the hour."""
    __tablename__ = "care_requests"
    id: Mapped[uuid.UUID] = pk()
    reference: Mapped[str] = mapped_column(String(20), unique=True)
    kind: Mapped[str] = mapped_column(String(20), index=True)
    subject: Mapped[str] = mapped_column(String(160))
    message: Mapped[str] = mapped_column(Text)
    user_id: Mapped[uuid.UUID | None] = fk("users.id", "CASCADE", index=True)
    code_hash: Mapped[str] = mapped_column(String(64), default="", server_default="")  # lets an anonymous sender read the answer
    hidden_from: Mapped[uuid.UUID | None] = fk("users.id")
    status: Mapped[str] = mapped_column(String(20), default="new", server_default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_at: Mapped[datetime | None] = ts()
    topic: Mapped[str] = mapped_column(String(30), default="", server_default="")  # chosen by the leaders
    assigned_id: Mapped[uuid.UUID | None] = fk("users.id")  # who takes care of it; must be allowed to read it
    outcome: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    file_backend: Mapped[str] = mapped_column(String(20), default="", server_default="")
    file_key: Mapped[str] = mapped_column(String(300), default="", server_default="")
    file_name: Mapped[str] = mapped_column(String(200), default="", server_default="")
    file_mime: Mapped[str] = mapped_column(String(100), default="", server_default="")
    file_size: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    notes: Mapped[list[CareNote]] = relationship(cascade="all, delete-orphan", lazy="selectin", order_by="CareNote.created_at")
    __table_args__ = (CheckConstraint("kind in ('suggestion','concern','complaint','prayer','welfare','safeguarding')", name="ck_care_requests_kind"),
                      CheckConstraint("status in ('new','in_progress','closed')", name="ck_care_requests_status"))


class CareNote(Base):
    __tablename__ = "care_notes"
    id: Mapped[uuid.UUID] = pk()
    request_id: Mapped[uuid.UUID] = fk("care_requests.id", "CASCADE", False, index=True)
    author_id: Mapped[uuid.UUID | None] = fk("users.id")
    from_sender: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    to_sender: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CareView(Base):
    """Every leader who opened a private request."""
    __tablename__ = "care_views"
    request_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("care_requests.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    first_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------- polls and surveys
class Poll(Base, Stamped):
    __tablename__ = "polls"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id")
    family_id: Mapped[uuid.UUID | None] = fk("choir_families.id")
    is_anonymous: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    results: Mapped[str] = mapped_column(String(10), default="closed", server_default="closed")
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft")
    closes_at: Mapped[datetime | None] = ts()
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    questions: Mapped[list[PollQuestion]] = relationship(cascade="all, delete-orphan", lazy="selectin", order_by="PollQuestion.position")
    __table_args__ = (CheckConstraint("results in ('voted','closed','leaders')", name="ck_polls_results"), CheckConstraint("status in ('draft','open','closed')", name="ck_polls_status"))


class PollQuestion(Base):
    __tablename__ = "poll_questions"
    id: Mapped[uuid.UUID] = pk()
    poll_id: Mapped[uuid.UUID] = fk("polls.id", "CASCADE", False, index=True)
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    kind: Mapped[str] = mapped_column(String(10))
    prompt: Mapped[str] = mapped_column(String(500))
    options: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class PollVoter(Base):
    """Who has answered. It never says what: answers of an anonymous poll have no link to a person."""
    __tablename__ = "poll_voters"
    poll_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("polls.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class PollResponse(Base):
    __tablename__ = "poll_responses"
    id: Mapped[uuid.UUID] = pk()
    poll_id: Mapped[uuid.UUID] = fk("polls.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id", "CASCADE")
    answers: Mapped[dict] = mapped_column(JSONB)


# ---------------------------------------------------------------- inventory
class InventoryItem(Base, Stamped):
    __tablename__ = "inventory_items"
    id: Mapped[uuid.UUID] = pk()
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(20), index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    in_repair: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    missing: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    condition: Mapped[str] = mapped_column(String(10), default="good", server_default="good")
    location: Mapped[str] = mapped_column(String(160), default="", server_default="")
    serial_number: Mapped[str] = mapped_column(String(80), default="", server_default="")
    bought_on: Mapped[date | None] = mapped_column(Date)
    value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    keeper_id: Mapped[uuid.UUID | None] = fk("users.id")
    can_request: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    notes: Mapped[str] = mapped_column(Text, default="", server_default="")
    __table_args__ = (CheckConstraint("quantity >= 0 and in_repair >= 0 and missing >= 0", name="ck_inventory_items_numbers"),)


class InventoryLoan(Base, Stamped):
    __tablename__ = "inventory_loans"
    id: Mapped[uuid.UUID] = pk()
    item_id: Mapped[uuid.UUID] = fk("inventory_items.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10), default="requested", server_default="requested")
    reason: Mapped[str] = mapped_column(String(500), default="", server_default="")
    out_on: Mapped[date | None] = mapped_column(Date)
    due_on: Mapped[date | None] = mapped_column(Date)
    returned_on: Mapped[date | None] = mapped_column(Date)
    decision_note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    __table_args__ = (CheckConstraint("status in ('requested','out','returned','refused','cancelled')", name="ck_inventory_loans_status"), CheckConstraint("quantity > 0", name="ck_inventory_loans_quantity"))


class InventoryEvent(Base):
    """Every movement, repair and correction of an item."""
    __tablename__ = "inventory_events"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    item_id: Mapped[uuid.UUID] = fk("inventory_items.id", "CASCADE", False, index=True)
    kind: Mapped[str] = mapped_column(String(20))
    quantity: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    person: Mapped[str] = mapped_column(String(120), default="", server_default="")
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    actor_id: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GuestbookEntry(Base):
    __tablename__ = "guestbook_entries"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120))
    place: Mapped[str] = mapped_column(String(120), default="", server_default="")
    event_id: Mapped[uuid.UUID | None] = fk("events.id")
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="pending", server_default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("status in ('pending','approved','hidden')", name="ck_guestbook_entries_status"),)


class FinanceCategory(Base, Stamped):
    __tablename__ = "finance_categories"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(10))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    __table_args__ = (UniqueConstraint("kind", "name"), CheckConstraint("kind in ('income','expense')", name="ck_finance_categories_kind"))


class FinanceEntry(Base, Stamped):
    """Only approved entries count. An approved entry is never edited or deleted: it can only be voided with a reason."""
    __tablename__ = "finance_entries"
    id: Mapped[uuid.UUID] = pk()
    number: Mapped[str] = mapped_column(String(20), unique=True)
    kind: Mapped[str] = mapped_column(String(10))
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    currency: Mapped[str] = mapped_column(String(3))
    occurred_on: Mapped[date] = mapped_column(Date, index=True)
    category_id: Mapped[uuid.UUID] = fk("finance_categories.id", "RESTRICT", False, index=True)
    description: Mapped[str] = mapped_column(String(300))
    party: Mapped[str] = mapped_column(String(160), default="", server_default="")
    method: Mapped[str] = mapped_column(String(20), default="cash", server_default="cash")
    external_ref: Mapped[str] = mapped_column(String(80), default="", server_default="")
    receipt_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    receipt_file_id: Mapped[uuid.UUID | None] = fk("private_files.id")
    project_id: Mapped[uuid.UUID | None] = fk("outreach_projects.id", index=True)
    travel_id: Mapped[uuid.UUID | None] = fk("travels.id", index=True)
    sponsor_id: Mapped[uuid.UUID | None] = fk("records.id", index=True)  # the agreement of a sponsor
    status: Mapped[str] = mapped_column(String(10), default="pending", server_default="pending", index=True)
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    decided_at: Mapped[datetime | None] = ts()
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_finance_entries_amount"),
        CheckConstraint("kind in ('income','expense')", name="ck_finance_entries_kind"),
        CheckConstraint("status in ('pending','approved','rejected','voided')", name="ck_finance_entries_status"),
        CheckConstraint("status <> 'approved' or decided_by is distinct from created_by", name="ck_finance_entries_two_people"),
    )


class Budget(Base, Stamped):
    __tablename__ = "budgets"
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("finance_categories.id", ondelete="CASCADE"), primary_key=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    __table_args__ = (CheckConstraint("amount >= 0", name="ck_budgets_amount"),)


class FinanceReport(Base, Stamped):
    """A report for a month, a quarter or a year. The numbers are frozen when it is sent for approval. It never names a person or a company."""
    __tablename__ = "finance_reports"
    id: Mapped[uuid.UUID] = pk()
    year: Mapped[int] = mapped_column(Integer)
    part: Mapped[str] = mapped_column(String(4))  # year | q1…q4 | m01…m12
    words: Mapped[str] = mapped_column(Text, default="", server_default="")
    figures: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    audience: Mapped[str] = mapped_column(String(10), default="members", server_default="members")
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft")
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_at: Mapped[datetime | None] = ts()
    __table_args__ = (UniqueConstraint("year", "part"), CheckConstraint("status in ('draft','review','returned','approved')", name="ck_finance_reports_status"), CheckConstraint("audience in ('leaders','members')", name="ck_finance_reports_audience"))


class PublicStat(Base, Stamped):
    """A number for visitors. The website shows only the value that a leader approved, never the live one."""
    __tablename__ = "public_stats"
    id: Mapped[uuid.UUID] = pk()
    code: Mapped[str] = mapped_column(String(40), unique=True)  # a counted number, or own-… for a number that a leader wrote
    label: Mapped[str] = mapped_column(String(80), default="", server_default="")
    source: Mapped[str] = mapped_column(String(300), default="", server_default="")
    draft: Mapped[int | None] = mapped_column(Integer)
    value: Mapped[int | None] = mapped_column(Integer)  # approved
    chart: Mapped[list | None] = mapped_column(JSONB)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_at: Mapped[datetime | None] = ts()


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


# ---------------------------------------------------------------- voices and families
class GroupPost(Base):
    """An official announcement of a leader to one voice or one family. Nobody can answer here: CIMS has no chat."""
    __tablename__ = "group_posts"
    id: Mapped[uuid.UUID] = pk()
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id", "CASCADE", index=True)
    family_id: Mapped[uuid.UUID | None] = fk("choir_families.id", "CASCADE", index=True)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("(section_id is null) <> (family_id is null)", name="ck_group_posts_one"),)


class GroupMove(Base):
    """Every change of voice or family. The names stay, also when the group is deleted later."""
    __tablename__ = "group_moves"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    kind: Mapped[str] = mapped_column(String(10))
    from_name: Mapped[str] = mapped_column(String(60), default="", server_default="")
    to_name: Mapped[str] = mapped_column(String(60), default="", server_default="")
    reason: Mapped[str] = mapped_column(String(300), default="", server_default="")
    by_id: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("kind in ('section','family')", name="ck_group_moves_kind"),)


class AttendanceRequest(Base):
    """A member asks to correct the own attendance. A leader decides, and the member cannot change the record alone."""
    __tablename__ = "attendance_requests"
    id: Mapped[uuid.UUID] = pk()
    event_id: Mapped[uuid.UUID] = fk("events.id", "CASCADE", False)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False)
    wanted: Mapped[str] = mapped_column(String(10))
    note: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("event_id", "user_id"), CheckConstraint("wanted in ('present','late','excused')", name="ck_attendance_requests_wanted"),
                      CheckConstraint("status in ('waiting','accepted','declined')", name="ck_attendance_requests_status"))


# ---------------------------------------------------------------- appearance
class Theme(Base, Stamped):
    __tablename__ = "themes"
    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    description: Mapped[str] = mapped_column(String(200), default="", server_default="")
    category: Mapped[str] = mapped_column(String(20))
    light: Mapped[dict] = mapped_column(JSONB)
    dark: Mapped[dict] = mapped_column(JSONB)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    is_builtin: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class UserPreference(Base):
    """How one person wants to see CIMS. It follows the person to every device."""
    __tablename__ = "user_preferences"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    look: Mapped[dict] = mapped_column(JSONB)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ---------------------------------------------------------------- daily life of the choir
class BirthdayWish(Base):
    """One of the ready wishes, chosen by a member. There is no own text and no answer, so it never becomes a chat."""
    __tablename__ = "birthday_wishes"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    from_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    wish: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Attachment(Base):
    """A file that belongs to an activity, a meeting or a task."""
    __tablename__ = "attachments"
    id: Mapped[uuid.UUID] = pk()
    kind: Mapped[str] = mapped_column(String(10))
    target_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True)
    file_backend: Mapped[str] = mapped_column(String(20))
    file_key: Mapped[str] = mapped_column(String(300))
    file_name: Mapped[str] = mapped_column(String(200))
    file_mime: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column(Integer)
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("kind in ('event','meeting','task','travel')", name="ck_attachments_kind"),)


class ChangeRequest(Base):
    """An approved member wants to change an official detail. The old value stays until a leader accepts."""
    __tablename__ = "change_requests"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    field: Mapped[str] = mapped_column(String(20))
    old: Mapped[str] = mapped_column(String(120), default="", server_default="")
    new: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting")
    note: Mapped[str] = mapped_column(String(300), default="", server_default="")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("field in ('full_name')", name="ck_change_requests_field"), CheckConstraint("status in ('waiting','accepted','declined')", name="ck_change_requests_status"))


# ---------------------------------------------------------------- reports, email texts, phone notifications
class SavedReport(Base, Stamped):
    __tablename__ = "saved_reports"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120))
    source: Mapped[str] = mapped_column(String(20))
    setup: Mapped[dict] = mapped_column(JSONB)  # columns, filters, group
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_by: Mapped[uuid.UUID | None] = fk("users.id", "CASCADE")


class EmailText(Base):
    """The choir's own words for an email. Without a row, the built-in text is used."""
    __tablename__ = "email_texts"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    lang: Mapped[str] = mapped_column(String(2), primary_key=True)
    text: Mapped[str] = mapped_column(String(2000))
    updated_by: Mapped[uuid.UUID | None] = fk("users.id")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class PushSubscription(Base):
    __tablename__ = "push_subscriptions"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    endpoint: Mapped[str] = mapped_column(String(1000), unique=True)
    p256dh: Mapped[str] = mapped_column(String(120))
    auth: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ServerSecret(Base):
    """Keys that CIMS makes for itself, always encrypted."""
    __tablename__ = "server_secrets"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value_enc: Mapped[str] = mapped_column(Text)


# ---------------------------------------------------------------- version 11
class DocumentText(Base):
    """Short pieces of the approved documents, so that the assistant can find an answer. A document for named people is never stored here."""
    __tablename__ = "document_texts"
    id: Mapped[uuid.UUID] = pk()
    document_id: Mapped[uuid.UUID] = fk("documents.id", "CASCADE", False, index=True)
    version_id: Mapped[uuid.UUID] = fk("document_versions.id", "CASCADE", False)
    number: Mapped[int] = mapped_column(Integer)
    body: Mapped[str] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("version_id", "number", name="uq_document_texts_number"), Index("ix_document_texts_search", text("to_tsvector('simple', body)"), postgresql_using="gin"))


class AutomationRule(Base, Stamped):
    """An automation that a leader made on the screen."""
    __tablename__ = "automation_rules"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(100))
    trigger: Mapped[str] = mapped_column(String(20))
    params: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    target: Mapped[str] = mapped_column(String(60))  # person | voice_leader | family_leader | choir | role:<code>
    title: Mapped[str] = mapped_column(String(120))
    message: Mapped[str] = mapped_column(String(600), default="", server_default="")
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    last_run_at: Mapped[datetime | None] = ts()
    last_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")


class Livestream(Base, Stamped):
    __tablename__ = "livestreams"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    youtube_id: Mapped[str] = mapped_column(String(20), default="", server_default="")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime | None] = ts()
    audience: Mapped[str] = mapped_column(String(10), default="public", server_default="public")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    __table_args__ = (CheckConstraint("audience in ('public','members')", name="ck_livestreams_audience"), CheckConstraint("ends_at is null or ends_at > starts_at", name="ck_livestreams_times"))


class PageProposal(Base):
    """A page text that a leader prepared. The Admin publishes it or sends it back."""
    __tablename__ = "page_proposals"
    id: Mapped[uuid.UUID] = pk()
    page_id: Mapped[uuid.UUID] = fk("pages.id", "CASCADE", False, index=True)
    title: Mapped[str] = mapped_column(String(160))
    subtitle: Mapped[str] = mapped_column(String(300), default="", server_default="")
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting", index=True)
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("status in ('waiting','published','returned')", name="ck_page_proposals_status"),)


class DashboardLayout(Base):
    __tablename__ = "dashboard_layouts"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    layout: Mapped[dict] = mapped_column(JSONB)  # order and hidden


class FinanceStatement(Base, Stamped):
    """A statement of the bank, the mobile money or a count of the cash. After closing it never changes."""
    __tablename__ = "finance_statements"
    id: Mapped[uuid.UUID] = pk()
    method: Mapped[str] = mapped_column(String(20))
    ends_on: Mapped[date] = mapped_column(Date)
    opening: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    closing: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    is_closed: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (UniqueConstraint("method", "ends_on", name="uq_finance_statements_period"), CheckConstraint("method in ('cash','mobile_money','bank','cheque','other')", name="ck_finance_statements_method"))


class FinanceMatch(Base):
    """This record was found on this statement. A record is found once."""
    __tablename__ = "finance_matches"
    entry_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("finance_entries.id", ondelete="CASCADE"), primary_key=True)
    statement_id: Mapped[uuid.UUID] = fk("finance_statements.id", "CASCADE", False, index=True)


# ---------------------------------------------------------------- version 12
class PrivateFile(Base):
    """A file inside a form, or a receipt as PDF. Who may open it depends on the form or the finance record."""
    __tablename__ = "private_files"
    id: Mapped[uuid.UUID] = pk()
    kind: Mapped[str] = mapped_column(String(10))
    file_backend: Mapped[str] = mapped_column(String(20))
    file_key: Mapped[str] = mapped_column(String(300))
    file_name: Mapped[str] = mapped_column(String(200))
    file_mime: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column(Integer)
    created_by: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("kind in ('form','receipt','election')", name="ck_private_files_kind"),)


class EventRating(Base):
    """What a person thought of an activity. Leaders see the average, and the words without the name."""
    __tablename__ = "event_ratings"
    event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    stars: Mapped[int] = mapped_column(Integer)
    comment: Mapped[str] = mapped_column(String(600), default="", server_default="")
    __table_args__ = (CheckConstraint("stars between 1 and 5", name="ck_event_ratings_stars"),)



# ---------------------------------------------------------------- version 13: elections and leadership
class LeadershipOffice(Base, Stamped):
    """The offices of the choir. An election copies them, so a later change never touches an old election."""
    __tablename__ = "leadership_offices"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(80), unique=True)
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    responsibilities: Mapped[str] = mapped_column(Text, default="", server_default="")
    requirements: Mapped[str] = mapped_column(Text, default="", server_default="")
    rules: Mapped[str] = mapped_column(Text, default="", server_default="")
    seats: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    term_months: Mapped[int] = mapped_column(Integer, default=24, server_default="24")
    min_months: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # how long a candidate must have been a member
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class Election(Base, Stamped):
    __tablename__ = "elections"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    rules: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(12), default="draft", server_default="draft", index=True)
    method: Mapped[str] = mapped_column(String(10), default="single", server_default="single")  # single | seats
    min_months: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    min_attendance: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # percent of the last year
    quorum: Mapped[int] = mapped_column(Integer, default=50, server_default="50")
    majority: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    self_nomination: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    others_nominate: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    documents_needed: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    check_posts: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    nominate_from: Mapped[datetime | None] = ts()
    nominate_until: Mapped[datetime | None] = ts()
    opens_at: Mapped[datetime | None] = ts()
    ends_at: Mapped[datetime | None] = ts()
    excluded: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{user_id, reason}]
    submitted_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_by: Mapped[uuid.UUID | None] = fk("users.id")
    rules_approved_on: Mapped[date | None] = mapped_column(Date)
    rules_reference: Mapped[str] = mapped_column(String(300), default="", server_default="")
    seal: Mapped[str] = mapped_column(String(64), default="", server_default="")  # made when the vote closes
    result: Mapped[dict | None] = mapped_column(JSONB)
    published_at: Mapped[datetime | None] = ts()
    parent_id: Mapped[uuid.UUID | None] = fk("elections.id")  # a runoff knows its first election
    __table_args__ = (CheckConstraint("status in ('draft','pending','scheduled','open','closed','verifying','published','cancelled')", name="ck_elections_status"), CheckConstraint("method in ('single','seats')", name="ck_elections_method"),
                      CheckConstraint("quorum between 0 and 100 and min_attendance between 0 and 100", name="ck_elections_percent"))


class ElectionCommittee(Base):
    __tablename__ = "election_committee"
    election_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("elections.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    decision: Mapped[str] = mapped_column(String(10), default="", server_default="")  # about the result: empty | yes | no
    note: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    decided_at: Mapped[datetime | None] = ts()


class ElectionPosition(Base):
    __tablename__ = "election_positions"
    id: Mapped[uuid.UUID] = pk()
    election_id: Mapped[uuid.UUID] = fk("elections.id", "CASCADE", False, index=True)
    office_id: Mapped[uuid.UUID | None] = fk("leadership_offices.id")
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    responsibilities: Mapped[str] = mapped_column(Text, default="", server_default="")
    requirements: Mapped[str] = mapped_column(Text, default="", server_default="")
    rules: Mapped[str] = mapped_column(Text, default="", server_default="")
    seats: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    term_months: Mapped[int] = mapped_column(Integer, default=24, server_default="24")
    min_months: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class ElectionCandidate(Base):
    """The name is kept, so the result stays readable when an account is deleted."""
    __tablename__ = "election_candidates"
    id: Mapped[uuid.UUID] = pk()
    position_id: Mapped[uuid.UUID] = fk("election_positions.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id")
    nominated_by: Mapped[uuid.UUID | None] = fk("users.id")
    name: Mapped[str] = mapped_column(String(160))
    profile: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")  # the texts of the candidate
    photo_id: Mapped[uuid.UUID | None] = fk("private_files.id")
    document_ids: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    status: Mapped[str] = mapped_column(String(10), default="asked", server_default="asked")
    reason: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    __table_args__ = (UniqueConstraint("position_id", "user_id", name="uq_election_candidates_person"), CheckConstraint("status in ('asked','submitted','reviewing','info','approved','rejected','withdrawn')", name="ck_election_candidates_status"))


class ElectionPost(Base):
    """A campaign message of a candidate."""
    __tablename__ = "election_posts"
    id: Mapped[uuid.UUID] = pk()
    candidate_id: Mapped[uuid.UUID] = fk("election_candidates.id", "CASCADE", False, index=True)
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting")
    reason: Mapped[str] = mapped_column(String(500), default="", server_default="")
    reports: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("status in ('waiting','published','removed')", name="ck_election_posts_status"),)


class ElectionVoter(Base):
    """The list of voters, fixed when the vote opens. It says who has voted, without a time, and never for whom."""
    __tablename__ = "election_voters"
    id: Mapped[uuid.UUID] = pk()
    election_id: Mapped[uuid.UUID] = fk("elections.id", "CASCADE", False)
    user_id: Mapped[uuid.UUID | None] = fk("users.id")
    voted: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    __table_args__ = (UniqueConstraint("election_id", "user_id", name="uq_election_voters_person"),)


class ElectionBallot(Base):
    """An encrypted ballot. No person, no time and no order. The number was shown only to the voter."""
    __tablename__ = "election_ballots"
    ref: Mapped[str] = mapped_column(String(14), primary_key=True)
    election_id: Mapped[uuid.UUID] = fk("elections.id", "CASCADE", False, index=True)
    sealed: Mapped[str] = mapped_column(Text)


class ElectionLog(Base):
    """Official record. Each line carries a signature over itself and the line before, so a later change can be seen."""
    __tablename__ = "election_log"
    election_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("elections.id", ondelete="CASCADE"), primary_key=True)
    number: Mapped[int] = mapped_column(Integer, primary_key=True)
    action: Mapped[str] = mapped_column(String(40))
    detail: Mapped[str] = mapped_column(Text, default="", server_default="")
    by_name: Mapped[str] = mapped_column(String(160))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    signature: Mapped[str] = mapped_column(String(64))


# ---------------------------------------------------------------- version 14: singing studio
class VocalExercise(Base, Stamped):
    """A short melody to sing after. notes = [[midi number, beats], …], written for a soprano; other voices sing it lower."""
    __tablename__ = "vocal_exercises"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    about: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    notes: Mapped[list] = mapped_column(JSONB)
    bpm: Mapped[int] = mapped_column(Integer, default=72, server_default="72")
    level: Mapped[str] = mapped_column(String(10), default="easy", server_default="easy")
    section_id: Mapped[uuid.UUID | None] = fk("vocal_sections.id")
    is_assigned: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    due_on: Mapped[date | None] = mapped_column(Date)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    created_by: Mapped[uuid.UUID | None] = fk("users.id")


class VocalResult(Base):
    """Only numbers. The sound stays on the phone of the singer."""
    __tablename__ = "vocal_results"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    exercise_id: Mapped[uuid.UUID | None] = fk("vocal_exercises.id")
    title: Mapped[str] = mapped_column(String(160))
    score: Mapped[int] = mapped_column(Integer)
    cents: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # distance for each note, null = nothing heard
    rhythm: Mapped[int | None] = mapped_column(Integer)  # points for starting each note on time; null = not measured
    timing: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # for each note: thousandths of a second too early (-) or too late (+)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("score between 0 and 100", name="ck_vocal_results_score"),)


class VoiceRecording(Base):
    """A recording of a member. Leaders hear it only when the member shares it."""
    __tablename__ = "voice_recordings"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    title: Mapped[str] = mapped_column(String(160))
    note: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    song_id: Mapped[uuid.UUID | None] = fk("songs.id")
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    feedback: Mapped[str] = mapped_column(String(2000), default="", server_default="")
    feedback_by: Mapped[uuid.UUID | None] = fk("users.id")
    file_backend: Mapped[str] = mapped_column(String(20))
    file_key: Mapped[str] = mapped_column(String(300))
    file_name: Mapped[str] = mapped_column(String(200))
    file_mime: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ScoreNote(Base):
    """Something that a person writes on sheet music. x and y are parts of the page, from 0 to 1."""
    __tablename__ = "score_notes"
    id: Mapped[uuid.UUID] = pk()
    resource_id: Mapped[uuid.UUID] = fk("music_resources.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False)
    page: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(10))
    x: Mapped[float] = mapped_column(Float, default=0, server_default="0")
    y: Mapped[float] = mapped_column(Float, default=0, server_default="0")
    w: Mapped[float] = mapped_column(Float, default=0, server_default="0")
    words: Mapped[str] = mapped_column(String(500), default="", server_default="")
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    __table_args__ = (CheckConstraint("kind in ('note','mark','bookmark')", name="ck_score_notes_kind"),)


class TrackMark(Base):
    """A place in a song that a member wants to find again."""
    __tablename__ = "track_marks"
    id: Mapped[uuid.UUID] = pk()
    song_id: Mapped[uuid.UUID] = fk("songs.id", "CASCADE", False)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    seconds: Mapped[float] = mapped_column(Float)
    label: Mapped[str] = mapped_column(String(120))


class ProgrammeItem(Base):
    """One song or word in the programme of a concert or Mass."""
    __tablename__ = "programme_items"
    id: Mapped[uuid.UUID] = pk()
    event_id: Mapped[uuid.UUID] = fk("events.id", "CASCADE", False, index=True)
    position: Mapped[int] = mapped_column(Integer)
    song_id: Mapped[uuid.UUID | None] = fk("songs.id")
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(12), default="not_started", server_default="not_started")
    target_on: Mapped[date | None] = mapped_column(Date)
    responsible_id: Mapped[uuid.UUID | None] = fk("users.id")
    needs: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    voices: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")  # {section id: status}, written by the voice leaders


# ---------------------------------------------------------------- version 14: life of the choir
class Absence(Base):
    """A longer time away. When a leader accepts it, the attendance sheet proposes "excused"."""
    __tablename__ = "absences"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    from_on: Mapped[date] = mapped_column(Date)
    until_on: Mapped[date] = mapped_column(Date)
    reason: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting", index=True)
    note: Mapped[str] = mapped_column(String(300), default="", server_default="")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("until_on >= from_on", name="ck_absences_days"), CheckConstraint("status in ('waiting','accepted','declined','withdrawn')", name="ck_absences_status"))


class Nomination(Base):
    __tablename__ = "nominations"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False)
    kind: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting", index=True)
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("status in ('waiting','accepted','declined')", name="ck_nominations_status"),)


class MentorSession(Base):
    __tablename__ = "mentor_sessions"
    id: Mapped[uuid.UUID] = pk()
    mentorship_id: Mapped[uuid.UUID] = fk("mentorships.id", "CASCADE", False, index=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    topic: Mapped[str] = mapped_column(String(200))
    note: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    is_done: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class OutreachProject(Base, Stamped):
    """Service to others. Only how many people were helped is written down, never who."""
    __tablename__ = "outreach_projects"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    kind: Mapped[str] = mapped_column(String(20), default="other", server_default="other")
    goal: Mapped[str] = mapped_column(Text)
    place: Mapped[str] = mapped_column(String(200), default="", server_default="")
    starts_on: Mapped[date | None] = mapped_column(Date)
    ends_on: Mapped[date | None] = mapped_column(Date)
    budget: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    status: Mapped[str] = mapped_column(String(10), default="proposed", server_default="proposed", index=True)
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    coordinator_id: Mapped[uuid.UUID | None] = fk("users.id")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    target: Mapped[str] = mapped_column(String(300), default="", server_default="")  # which community, never names of people
    resources: Mapped[str] = mapped_column(Text, default="", server_default="")
    helpers: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # how many are needed; 0 = open
    steps: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{label, done}]
    photo_consent: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    helped: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    outcome: Mapped[str] = mapped_column(Text, default="", server_default="")
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    __table_args__ = (CheckConstraint("status in ('proposed','declined','running','done','cancelled')", name="ck_outreach_projects_status"),)


class OutreachVolunteer(Base):
    __tablename__ = "outreach_volunteers"
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("outreach_projects.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    hours: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class Design(Base, Stamped):
    """A card or poster from the studio. Only the words and choices are kept; the picture is drawn again each time."""
    __tablename__ = "designs"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    data: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft", index=True)
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("status in ('draft','waiting','approved','returned')", name="ck_designs_status"),)


class TextTranslation(Base, Stamped):
    """An announcement or letter in four languages. AI may write a draft, a person approves it."""
    __tablename__ = "text_translations"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    kind: Mapped[str] = mapped_column(String(20), default="announcement", server_default="announcement")
    source_lang: Mapped[str] = mapped_column(String(2), default="en", server_default="en")
    source: Mapped[str] = mapped_column(Text)
    targets: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft", index=True)
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("status in ('draft','waiting','approved')", name="ck_text_translations_status"),)


class SecurityEvent(Base):
    """Signs in, wrong passwords and locks. Kept for 180 days."""
    __tablename__ = "security_events"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id", "CASCADE", index=True)
    kind: Mapped[str] = mapped_column(String(20), index=True)
    device: Mapped[str] = mapped_column(String(255), default="", server_default="")
    ip: Mapped[str] = mapped_column(String(60), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class BackupJob(Base):
    __tablename__ = "backup_jobs"
    id: Mapped[uuid.UUID] = pk()
    trigger: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10))  # ok | failed
    records: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    size: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    sha256: Mapped[str] = mapped_column(String(64), default="", server_default="")
    file_key: Mapped[str] = mapped_column(String(200), default="", server_default="")
    error: Mapped[str] = mapped_column(String(200), default="", server_default="")
    tested_at: Mapped[datetime | None] = ts()
    test_ok: Mapped[bool | None] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------- version 15
class ResourcePerson(Base):
    """Material that a music leader gives to one person, not to a whole voice."""
    __tablename__ = "resource_people"
    resource_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("music_resources.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    due_on: Mapped[date | None] = mapped_column(Date)
    given_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CardEvent(Base):
    """The life of a member card. The code itself is never written here."""
    __tablename__ = "card_events"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    kind: Mapped[str] = mapped_column(String(10))  # issued | renewed
    by_id: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BackupFile(Base):
    """A picture or file that has an encrypted copy in the private storage."""
    __tablename__ = "backup_files"
    key: Mapped[str] = mapped_column(String(300), primary_key=True)
    backend: Mapped[str] = mapped_column(String(20))
    mime: Mapped[str] = mapped_column(String(100))
    size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    gone_at: Mapped[datetime | None] = ts()  # no record uses it any more; the copy is deleted 60 days later
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RestoreLog(Base):
    """Written each time when data was brought back, by hand or by CIMS."""
    __tablename__ = "restore_logs"
    id: Mapped[uuid.UUID] = pk()
    done_on: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(10))  # neon | files | test | other
    reason: Mapped[str] = mapped_column(String(500))
    result: Mapped[str] = mapped_column(String(500), default="", server_default="")
    by_id: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ---------------------------------------------------------------- version 17: member information, plans and the shared work space
class InfoRound(Base, Stamped):
    """A request of the President: every member checks and completes the own details. It opens with a link, like a form."""
    __tablename__ = "info_rounds"
    id: Mapped[uuid.UUID] = pk()
    title: Mapped[str] = mapped_column(String(160))
    note: Mapped[str] = mapped_column(Text, default="", server_default="")
    token: Mapped[str] = mapped_column(String(40), unique=True)
    needed: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # the fields that nobody may leave empty
    closes_on: Mapped[date | None] = mapped_column(Date)
    must: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))  # members fill it in before they go on
    guests: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))  # also for singers without an account
    is_open: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"), index=True)
    created_by: Mapped[uuid.UUID | None] = fk("users.id")


class InfoAnswer(Base, Stamped):
    __tablename__ = "info_answers"
    id: Mapped[uuid.UUID] = pk()
    round_id: Mapped[uuid.UUID] = fk("info_rounds.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id", "CASCADE", index=True)
    data: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")  # only for a guest, until a leader decides
    photo_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    status: Mapped[str] = mapped_column(String(10), default="done", server_default="done")
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (UniqueConstraint("round_id", "user_id"), CheckConstraint("status in ('done','waiting','declined')", name="ck_info_answers_status"))


class Plan(Base, Stamped):
    """A plan for one day, one week or one month. The dates come from CIMS, the words may come from AI."""
    __tablename__ = "plans"
    id: Mapped[uuid.UUID] = pk()
    period: Mapped[str] = mapped_column(String(5))
    starts_on: Mapped[date] = mapped_column(Date, index=True)
    ends_on: Mapped[date] = mapped_column(Date)
    title: Mapped[str] = mapped_column(String(160))
    language: Mapped[str] = mapped_column(String(2), default="en", server_default="en")
    body: Mapped[dict] = mapped_column(JSONB)
    by_ai: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("period in ('day','week','month')", name="ck_plans_period"),)


class Record(Base, Stamped):
    """One piece of work in a centre: a partner choir, a composition, a goal, a venue, a booking and so on. services/centres.py describes every kind."""
    __tablename__ = "records"
    id: Mapped[uuid.UUID] = pk()
    centre: Mapped[str] = mapped_column(String(20))
    kind: Mapped[str] = mapped_column(String(20))
    parent_id: Mapped[uuid.UUID | None] = fk("records.id", "CASCADE", index=True)
    event_id: Mapped[uuid.UUID | None] = fk("events.id", index=True)
    song_id: Mapped[uuid.UUID | None] = fk("songs.id")
    title: Mapped[str] = mapped_column(String(200))
    data: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    status: Mapped[str] = mapped_column(String(12), default="draft", server_default="draft")
    progress: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    starts_at: Mapped[datetime | None] = ts()
    ends_at: Mapped[datetime | None] = ts()
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    image_id: Mapped[uuid.UUID | None] = fk("media_assets.id")
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    created_by: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    decided_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (Index("ix_records_place", "centre", "kind", "status"), CheckConstraint("progress between 0 and 100", name="ck_records_progress"),
                      CheckConstraint("status in ('draft','waiting','returned','approved','running','done','stopped')", name="ck_records_status"))


class RecordPerson(Base):
    """Somebody who works on a record, or who asked to take part. A guest has a name and a country, but no account."""
    __tablename__ = "record_people"
    id: Mapped[uuid.UUID] = pk()
    record_id: Mapped[uuid.UUID] = fk("records.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id", "CASCADE", index=True)
    name: Mapped[str] = mapped_column(String(120), default="", server_default="")
    country: Mapped[str] = mapped_column(String(80), default="", server_default="")
    role: Mapped[str] = mapped_column(String(120), default="", server_default="")
    status: Mapped[str] = mapped_column(String(10), default="active", server_default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("record_id", "user_id"), CheckConstraint("status in ('asked','active','declined')", name="ck_record_people_status"))


class RecordNote(Base):
    """Comments and history. An edit keeps the version before it, so nothing is lost."""
    __tablename__ = "record_notes"
    id: Mapped[uuid.UUID] = pk()
    record_id: Mapped[uuid.UUID] = fk("records.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id")
    kind: Mapped[str] = mapped_column(String(10), default="note", server_default="note")  # note | edit | status | file | person
    text: Mapped[str] = mapped_column(Text, default="", server_default="")
    before: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class RecordFile(Base):
    __tablename__ = "record_files"
    id: Mapped[uuid.UUID] = pk()
    record_id: Mapped[uuid.UUID] = fk("records.id", "CASCADE", False, index=True)
    label: Mapped[str] = mapped_column(String(160), default="", server_default="")
    voice: Mapped[str] = mapped_column(String(20), default="", server_default="")
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting")
    review: Mapped[str] = mapped_column(String(500), default="", server_default="")
    sound: Mapped[dict | None] = mapped_column(JSONB)  # what the browser measured in a recording
    file_backend: Mapped[str] = mapped_column(String(20))
    file_key: Mapped[str] = mapped_column(String(300))
    file_name: Mapped[str] = mapped_column(String(200))
    file_mime: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column(Integer)
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("status in ('waiting','approved','again')", name="ck_record_files_status"),)


# ---------------------------------------------------------------- version 18: live room, offline work, AI agents and connections
class RoomState(Base):
    """What the conductor shows in a virtual rehearsal. Everybody in the room reads it every few seconds."""
    __tablename__ = "room_states"
    record_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("records.id", ondelete="CASCADE"), primary_key=True)
    state: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
    updated_by: Mapped[uuid.UUID | None] = fk("users.id")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class RoomVisit(Base):
    __tablename__ = "room_visits"
    id: Mapped[uuid.UUID] = pk()
    record_id: Mapped[uuid.UUID] = fk("records.id", "CASCADE", False, index=True)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    seconds: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    stars: Mapped[int | None] = mapped_column(Integer)
    comment: Mapped[str] = mapped_column(String(600), default="", server_default="")
    __table_args__ = (UniqueConstraint("record_id", "user_id"), CheckConstraint("stars between 1 and 5", name="ck_room_visits_stars"))


class OfflineItem(Base):
    """Something that a person did without internet. The phone makes the id, so the same thing never counts twice."""
    __tablename__ = "offline_items"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[uuid.UUID] = fk("users.id", "CASCADE", False, index=True)
    kind: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(200), default="", server_default="")
    status: Mapped[str] = mapped_column(String(10))
    message: Mapped[str] = mapped_column(String(300), default="", server_default="")
    made_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("status in ('done','conflict','failed')", name="ck_offline_items_status"),)


class AIAgent(Base):
    """The choices of the Admin for one agent. ai/agents.py describes what the agent does."""
    __tablename__ = "ai_agents"
    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    daily_limit: Mapped[int] = mapped_column(Integer, default=20, server_default="20")
    advice: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AITask(Base):
    """One piece of work of an agent. Its proposals do nothing until a person accepts them."""
    __tablename__ = "ai_tasks"
    id: Mapped[uuid.UUID] = pk()
    agent: Mapped[str] = mapped_column(String(20), index=True)
    user_id: Mapped[uuid.UUID | None] = fk("users.id", index=True)
    request: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text, default="", server_default="")
    actions: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    status: Mapped[str] = mapped_column(String(10), default="done", server_default="done", index=True)
    error: Mapped[str] = mapped_column(String(300), default="", server_default="")
    provider: Mapped[str] = mapped_column(String(60), default="", server_default="")
    seconds: Mapped[float] = mapped_column(Float, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    __table_args__ = (CheckConstraint("status in ('waiting','done','failed')", name="ck_ai_tasks_status"),)


class ApiClient(Base, Stamped):
    """Another system that may read approved data. Only a fingerprint of its key is kept."""
    __tablename__ = "api_clients"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120))
    contact: Mapped[str] = mapped_column(String(200), default="", server_default="")
    purpose: Mapped[str] = mapped_column(String(600), default="", server_default="")
    scopes: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    per_hour: Mapped[int] = mapped_column(Integer, default=300, server_default="300")
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting")
    key_start: Mapped[str] = mapped_column(String(16), default="", server_default="")
    key_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    expires_on: Mapped[date | None] = mapped_column(Date)
    last_used_at: Mapped[datetime | None] = ts()
    created_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_by: Mapped[uuid.UUID | None] = fk("users.id")
    __table_args__ = (CheckConstraint("status in ('waiting','active','stopped')", name="ck_api_clients_status"),)


class ApiCall(Base):
    __tablename__ = "api_calls"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    client_id: Mapped[uuid.UUID | None] = fk("api_clients.id", "CASCADE", index=True)
    method: Mapped[str] = mapped_column(String(8))
    path: Mapped[str] = mapped_column(String(200))
    status: Mapped[int] = mapped_column(Integer)
    ms: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class Webhook(Base, Stamped):
    __tablename__ = "webhooks"
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120))
    url: Mapped[str] = mapped_column(String(500))
    events: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")
    secret_enc: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    created_by: Mapped[uuid.UUID | None] = fk("users.id")


class WebhookDelivery(Base):
    __tablename__ = "webhook_deliveries"
    id: Mapped[uuid.UUID] = pk()
    webhook_id: Mapped[uuid.UUID] = fk("webhooks.id", "CASCADE", False, index=True)
    event: Mapped[str] = mapped_column(String(40))
    payload: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(10), default="waiting", server_default="waiting", index=True)
    code: Mapped[int | None] = mapped_column(Integer)
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    __table_args__ = (CheckConstraint("status in ('waiting','sent','failed')", name="ck_webhook_deliveries_status"),)


class Paper(Base, Stamped):
    """One of the official documents that the leaders write inside CIMS, part by part. Members read only the approved copy."""
    __tablename__ = "papers"
    id: Mapped[uuid.UUID] = pk()
    code: Mapped[str] = mapped_column(String(30), unique=True)
    title: Mapped[str] = mapped_column(String(160))
    about: Mapped[str] = mapped_column(String(300), default="", server_default="")
    sections: Mapped[list] = mapped_column(JSONB, default=list, server_default="[]")  # [{title, body, auto}]
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft")
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")  # counts every change, against two people who write at the same time
    number: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # the approved edition
    submitted_by: Mapped[uuid.UUID | None] = fk("users.id")
    note: Mapped[str] = mapped_column(String(500), default="", server_default="")
    document_id: Mapped[uuid.UUID | None] = fk("documents.id")
    __table_args__ = (CheckConstraint("status in ('draft','review','returned','approved')", name="ck_papers_status"),)


class PaperEdition(Base):
    """What was approved, word by word. It never changes."""
    __tablename__ = "paper_editions"
    id: Mapped[uuid.UUID] = pk()
    paper_id: Mapped[uuid.UUID] = fk("papers.id", "CASCADE", False)
    number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(160))
    sections: Mapped[list] = mapped_column(JSONB)
    written_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_by: Mapped[uuid.UUID | None] = fk("users.id")
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("paper_id", "number", name="uq_paper_editions_number"),)
