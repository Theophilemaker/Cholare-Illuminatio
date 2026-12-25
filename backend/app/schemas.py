"""Validation for everything that can be edited in the dashboard."""
import re
from datetime import date, datetime
from typing import Annotated, Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import UUID

from pydantic import BeforeValidator, AfterValidator, BaseModel, ConfigDict, Field, field_validator, model_validator


def _safe_url(v: str) -> str:
    v = v.strip()
    if v and not (re.match(r"^(https://|http://|mailto:|tel:|#)", v) or (v.startswith("/") and not v.startswith("//") and "\\" not in v)):
        raise ValueError("Use a page address such as /join, or a full address that starts with https://")
    return v


TRACK = re.compile(r"^(utm_.+|fbclid|gclid|igsh(id)?|avpt|is_from_webapp|sender_device|si|feature|ref_src)$")


def _clean_url(v: str) -> str:
    """A link that somebody copied from YouTube or Google goes through their page and stops working later. The real address is inside it."""
    v = v.strip()
    for _ in range(2):
        u = urlsplit(v)
        if (u.hostname or "").removeprefix("www.") in ("youtube.com", "google.com", "l.facebook.com", "l.instagram.com") and u.path in ("/redirect", "/url", "/l.php", "/"):
            inner = next((x for k, x in parse_qsl(u.query) if k in ("q", "url", "u") and x.startswith(("https://", "http://"))), "")
            if inner:
                v = inner
                continue
        break
    u = urlsplit(v)
    if u.scheme in ("http", "https") and u.query:
        keep = [(k, x) for k, x in parse_qsl(u.query, keep_blank_values=True) if not TRACK.match(k)]
        if len(keep) != len(parse_qsl(u.query, keep_blank_values=True)):
            v = urlunsplit(u._replace(query=urlencode(keep)))
    return v


NAMES = {"facebook": "https://www.facebook.com/{}", "instagram": "https://www.instagram.com/{}", "tiktok": "https://www.tiktok.com/@{}", "youtube": "https://www.youtube.com/@{}", "x": "https://x.com/{}", "linkedin": "https://www.linkedin.com/company/{}"}


def _easy_url(v):
    """People write example.com without https:// in front. That is enough."""
    if isinstance(v, str) and re.match(r"^[A-Za-z0-9][A-Za-z0-9-]*(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}([/?#]\S*)?$", v.strip()):
        return "https://" + v.strip()
    return v


Url = Annotated[str, Field(max_length=300), BeforeValidator(_easy_url), AfterValidator(_safe_url)]
Network = Annotated[str, Field(max_length=1500), BeforeValidator(_easy_url), AfterValidator(_safe_url), AfterValidator(_clean_url)]  # a long copied address is made short
PicId = Annotated[str, Field(pattern=r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")]
Pictures = Annotated[list[PicId], Field(max_length=12)]
Backgrounds = Annotated[list[PicId], Field(max_length=20)]
# Pictures change every 3 to 5 seconds. A longer time from an older version becomes 5.
Turn = Annotated[int, BeforeValidator(lambda v: max(3, min(5, v)) if isinstance(v, int) else v)]
Effect = Annotated[Literal["mix", "fade", "ripple"], BeforeValidator(lambda v: "mix" if v in ("slide", "zoom") else v)]
Color = Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")]
Pct = Annotated[int, Field(ge=0, le=100)]
# The address of a page. Nobody has to write it: empty means that CIMS makes it from the title.
Slug = Annotated[str, Field(max_length=120, pattern=r"^(|[a-z0-9]+([-/][a-z0-9]+)*)$")]


def S(n: int, required: bool = False):
    return Annotated[str, Field(max_length=n, min_length=1 if required else 0)]


class In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ---------------------------------------------------------------- site settings, one class per group
class Identity(In):
    name: S(80, True) = "Chorale Illuminatio"
    motto: S(120) = "Cantabo Domino in vita mea"
    phrase: S(120) = "Together in Song, Closer to God."
    slogan: S(160) = "Sing in Faith. Grow Together. Serve with Love."
    description: S(400) = "A vibrant choir community that sings in faith, grows in musical excellence, and serves with love."
    logo_id: UUID | None = None
    navy: Color = "#071C46"
    gold: Color = "#F5B51B"
    default_theme: S(40) = "navy-gold"  # code of a theme; it is chosen under Themes
    default_mode: Literal["light", "dark", "system"] = "light"

    @field_validator("default_theme", mode="before")
    @classmethod
    def older(cls, v):
        """An undo can bring back a choice from before the ten themes."""
        return "navy-gold" if v in ("light", "dark", "contrast", "auto") else "elegant-ivory" if v == "candle" else v


class LoginPage(In):
    title: S(80, True) = "Welcome Back!"
    subtitle: S(160) = "Sign in to your CIMS account"
    caption: S(160) = "Sing in Faith. Grow Together."
    caption_highlight: S(160) = "Serve with Love."
    image_id: UUID | None = None
    image_ids: Backgrounds = []  # more pictures, they change by themselves
    seconds: Turn = 5
    effect: Effect = "mix"
    focal_x: Pct = 35
    focal_y: Pct = 40
    overlay: Pct = 45


class RegisterPage(In):
    title: S(80, True) = "Create Your CIMS Account"
    subtitle: S(160) = "Start your journey with Chorale Illuminatio"
    headline: S(120) = "Join the Illuminatio Family!"
    text: S(400) = ("Be part of a vibrant choir community that sings in faith, grows in musical excellence, serves the Church, "
                    "and builds lasting fellowship.")
    benefits: list[S(80, True)] = Field(default=["Develop your musical talent", "Grow in faith and leadership", "Access learning and choir resources",
                                                 "Participate in concerts and events", "Be part of a caring choir family"], max_length=8)
    image_id: UUID | None = None
    image_ids: Backgrounds = []  # more pictures, they change by themselves
    seconds: Turn = 5
    effect: Effect = "mix"
    focal_x: Pct = 35
    focal_y: Pct = 30
    overlay: Pct = 55


class Highlight(In):
    icon: Literal["music", "users", "heart", "trophy", "book", "calendar", "star", "mic", "church", "sparkles", "globe"] = "music"
    title: S(40, True)
    text: S(80) = ""
    url: Url = ""


class Pillar(In):
    icon: Literal["music", "users", "heart", "trophy", "book", "calendar", "star", "mic", "church", "sparkles", "globe"] = "star"
    title: S(60, True)
    text: S(160) = ""
    url: Url = ""


class Home(In):
    pillars_title: S(120) = "Our five pillars"
    pillars_text: S(500) = "We want to inspire people, keep our history, help singers to grow and serve society, also long after today's members and leaders have moved on."
    pillars: list[Pillar] = Field(max_length=8, default=[
        Pillar(icon="church", title="Faith", text="Glorifying God through sacred music and service."),
        Pillar(icon="music", title="Excellence", text="Pursuing musical quality, discipline and creativity."),
        Pillar(icon="users", title="Unity", text="Building a loving, supportive choir family."),
        Pillar(icon="heart", title="Service", text="Serving communities with compassion and responsibility."),
        Pillar(icon="globe", title="Legacy and innovation", text="Preserving heritage, developing future generations and connecting with the world.")])
    show_pillars: bool = True
    updates_title: S(120) = "Important now"
    show_updates: bool = True
    show_service: bool = True
    show_papers: bool = True
    show_guestbook: bool = True
    show_numbers: bool = True
    show_sponsors: bool = True
    image_ids: Backgrounds | None = None  # the pictures behind the fixed words; None = the pictures of the older banners
    slide_seconds: Turn = 5
    transition: Effect = "mix"
    notice: S(200) = ""
    notice_url: Url = ""
    intro_title: S(120) = "Voices raised together in faith"
    intro_text: S(1200) = ("Chorale Illuminatio brings together students, graduates and friends who love to sing. We rehearse, learn and serve "
                           "as one choir: four voices in music, and mixed families in daily life.")
    mission: S(400) = "To glorify God through choral music, build a united community, and inspire others with our song."
    vision: S(400) = "A vibrant, united and inspiring choir for a better world."
    values: list[S(80, True)] = Field(default=["Faith", "Unity", "Musical excellence", "Service", "Love"], max_length=10)
    highlights: list[Highlight] = Field(max_length=8, default=[
        Highlight(icon="music", title="Musical Excellence", text="Grow your talent", url="/music/development"),
        Highlight(icon="users", title="Strong Community", text="Together always", url="/our-choir/families"),
        Highlight(icon="heart", title="Faith & Service", text="Serve with love", url="/about/motto-and-values"),
        Highlight(icon="trophy", title="Our Achievements", text="Celebrate success", url="/news/achievements"),
        Highlight(icon="book", title="Learning Resources", text="Learn and improve", url="/music/learning"),
        Highlight(icon="calendar", title="Our Events", text="Be part of our activities", url="/activities/events")])
    alumni_title: S(120) = "Once Illuminatio, always family"
    alumni_text: S(600) = "Former members stay close through reunions, mentorship and shared song. Register to stay connected."
    join_title: S(120) = "There is a place for your voice"
    join_text: S(600) = "Students, graduates and other friends of the choir can apply. Create an account, confirm your email, and our leaders will review your request."
    show_intro: bool = True
    show_families: bool = True
    show_events: bool = True
    show_news: bool = True
    show_leadership: bool = True
    show_gallery: bool = True
    show_videos: bool = True
    show_alumni: bool = True


class SocialLink(In):
    title: S(30, True)
    url: Annotated[str, Field(min_length=9, max_length=1500, pattern=r"^https://"), BeforeValidator(_easy_url), AfterValidator(_safe_url), AfterValidator(_clean_url)]


class Contact(In):
    email: S(254) = "info@choraleilluminatio.rw"
    phone: S(40) = "+250 788 123 456"
    location: S(160) = "Kigali, Rwanda"
    map_url: Url = ""
    rehearsal_place: S(160) = ""  # where the choir rehearses
    rehearsal_map_url: Url = ""
    facebook: Network = ""
    youtube: Network = ""
    x: Network = ""
    instagram: Network = ""
    linkedin: Network = ""
    tiktok: Network = ""
    whatsapp: Network = ""
    more_social: list[SocialLink] = Field(default=[], max_length=15)  # any other network
    office_name: S(120) = ""
    office_hours: S(300) = ""  # one line for each day or period
    office_text: S(600) = ""  # how to find the office
    rehearsal_times: S(300) = ""
    reply_text: S(200) = "We usually answer within two working days."
    map_embed: S(1200) = ""
    image_id: UUID | None = None

    @field_validator("facebook", "instagram", "tiktok", "youtube", "x", "linkedin", mode="before")
    @classmethod
    def name(cls, v, info):
        """The name of the account is enough: @choraleilluminatio."""
        if isinstance(v, str) and (m := re.fullmatch(r"@?([\w.-]{2,60})", v.strip())) and (v.strip()[0] == "@" or "." not in v):
            return NAMES[info.field_name].format(m[1])
        return v

    @field_validator("map_embed")
    @classmethod
    def frame(cls, v):
        """The Admin may paste the whole code of the map. Only the address is kept, and only from two known map services."""
        if not v:
            return ""
        x = re.search(r'src="([^"]+)"', v)
        url = (x.group(1) if x else v).replace("&amp;", "&")
        if len(url) > 1000 or not re.match(r"^https://(www\.google\.com/maps/embed\?|www\.openstreetmap\.org/export/embed\.html\?)[^\s\"'<>]+$", url):
            raise ValueError("Paste the map code from Google Maps: Share, then Embed a map")
        return url


class Visitors(In):
    """What people see who are not signed in as an approved member."""
    downloads_members_only: bool = True
    gallery: int = Field(default=12, ge=0, le=120)
    videos: int = Field(default=6, ge=0, le=100)
    songs: int = Field(default=10, ge=0, le=500)
    show_directory: bool = True


class MenuLink(In):
    title: S(40, True)
    url: Annotated[str, Field(min_length=1, max_length=300), BeforeValidator(_easy_url), AfterValidator(_safe_url)]
    under: Annotated[str, Field(pattern=r"^[a-zA-Z]{0,20}$")] = ""  # empty = in the first row


class Menu(In):
    order: list[Annotated[str, Field(pattern=r"^[a-zA-Z]{1,20}$")]] = Field(default=[], max_length=20)
    hidden: list[Annotated[str, Field(pattern=r"^[a-zA-Z]{1,20}(\.[a-zA-Z]{1,20})?$")]] = Field(default=[], max_length=60)
    extra: list[MenuLink] = Field(default=[], max_length=12)

    @field_validator("hidden")
    @classmethod
    def keep(cls, v):
        if {"home", "contact"} & set(v):
            raise ValueError("Home and Contact stay in the menu")
        return v


class VideoGroup(In):
    key: Annotated[str, Field(pattern=r"^[a-z0-9_]{2,40}$")]
    name: S(60, True)


VIDEO_GROUPS = [("performance", "Concerts and performances"), ("worship", "Worship and praise"), ("rehearsal", "Choir rehearsals"), ("family_practice", "Choir family practices"),
                ("tutorial", "Tutorials and vocal training"), ("special_event", "Special events"), ("other", "Other recordings")]


class VideoGroups(In):
    items: list[VideoGroup] = Field(default=[VideoGroup(key=k, name=n) for k, n in VIDEO_GROUPS], min_length=1, max_length=25)

    @field_validator("items")
    @classmethod
    def one_each(cls, v):
        if len({x.key for x in v}) != len(v) or len({x.name.lower() for x in v}) != len(v):
            raise ValueError("Two groups have the same name")
        if "other" not in {x.key for x in v}:
            raise ValueError("Keep the group for other recordings. You can rename it")
        return v


class Footer(In):
    copyright: S(160) = "Chorale Illuminatio. All rights reserved."
    install_title: S(60, True) = "Install CIMS App"
    install_text: S(200) = "Get the best experience by installing our web app."
    developer_name: S(100) = ""
    developer_url: Network = ""
    developer2_name: S(100) = ""
    developer2_url: Network = ""
    developer3_name: S(100) = ""
    developer3_url: Network = ""


class Film(In):
    """The short film on the homepage: an own file, or a video of the choir on YouTube."""
    show: bool = True
    title: S(80) = "Sing, serve and shine"
    subtitle: S(120) = "Chorale Illuminatio in motion"
    text: S(500) = "Hear the harmony of our four voices, and meet a family that praises God with one song."
    primary_label: S(40) = "Listen to the choir"
    primary_url: Url = "/media/videos"
    film_id: UUID | None = None
    youtube_id: str = ""

    @field_validator("youtube_id")
    @classmethod
    def yt(cls, v):
        return VideoIn.yt(v) if v.strip() else ""


class System(In):
    maintenance: bool = False
    maintenance_text: S(300) = "We are improving CIMS. Please come back soon."
    registration_open: bool = True
    timezone: S(60, True) = "Africa/Kigali"
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")] = "RWF"
    leap_day_policy: Literal["feb28", "mar1"] = "feb28"
    elections_enabled: bool = True
    birthdays_enabled: bool = True
    birthday_emails: bool = True
    ai_public_assistant: bool = True
    ai_daily_per_user: int = Field(default=30, ge=0, le=1000)
    ai_daily_public: int = Field(default=200, ge=0, le=10000)
    guestbook_open: bool = True
    anonymous_requests: bool = True
    database_mb: int = Field(default=1024, ge=100, le=1_000_000)  # what the plan of the database allows
    care_keep_months: int = Field(default=24, ge=1, le=120)
    safety_note: S(600) = "If someone is in danger now, do not wait for an answer here. In Rwanda, call 112 (police), 3512 (gender-based violence) or 116 (child helpline)."

    @field_validator("timezone")
    @classmethod
    def tz(cls, v):
        from zoneinfo import available_timezones
        if v not in available_timezones():
            raise ValueError("Use a time zone name such as Africa/Kigali")
        return v


class Custom(In):
    """Extra style rules of the developer. They work on the public website only, never on sign-in or the dashboard, so nobody can be locked out."""
    css: S(20000) = ""

    @field_validator("css")
    @classmethod
    def safe(cls, v):
        low = re.sub(r"/\*.*?\*/", "", v, flags=re.S).lower()
        if "<" in v or "\\" in v:
            raise ValueError("The characters < and \\ are not allowed here")
        if "@import" in low or "expression(" in low or any(not u.strip(" '\"").startswith(("/api/media/", "/brand/")) for u in re.findall(r"url\(([^)]*)", low)) or "image-set(" in low or "http" in low:
            raise ValueError("Load pictures from this website only: url(/api/media/…)")
        if low.count("{") != low.count("}"):
            raise ValueError("A bracket { or } is missing")
        return v


SETTING_GROUPS: dict[str, type[In]] = {"custom": Custom, "identity": Identity, "login_page": LoginPage, "register_page": RegisterPage, "home": Home, "film": Film,
                                       "contact": Contact, "footer": Footer, "system": System, "visitors": Visitors, "menu": Menu, "video_groups": VideoGroups}


# ---------------------------------------------------------------- content records
class HeroSlideIn(In):
    eyebrow: S(80) = ""
    title: S(120, True)
    subtitle: S(160) = ""
    caption: S(400) = ""
    primary_label: S(40) = ""
    primary_url: Url = ""
    secondary_label: S(40) = ""
    secondary_url: Url = ""
    image_id: UUID | None = None
    image_ids: Pictures = []
    fallback_image: Annotated[str, Field(pattern=r"^(|/brand/[a-z0-9-]+\.webp)$")] = ""
    focal_x: Pct = 50
    focal_y: Pct = 40
    overlay: Pct = 70
    position: int = Field(default=0, ge=0, le=999)
    is_active: bool = True


class PageIn(In):
    slug: Slug = ""
    title: S(160, True)
    subtitle: S(300) = ""
    body: S(40000) = ""
    image_id: UUID | None = None
    is_published: bool = True


class NewsIn(In):
    slug: Slug = ""
    kind: Literal["news", "announcement", "achievement", "story"] = "news"
    audience: Literal["public", "members", "alumni"] = "public"
    title: S(160, True)
    summary: S(400) = ""
    body: S(40000) = ""
    image_id: UUID | None = None
    is_published: bool = False
    published_on: date | None = None
    link_url: Network = ""
    link_label: S(60) = ""
    is_important: bool = False
    expires_on: date | None = None

    @field_validator("slug")
    @classmethod
    def one_part(cls, v):
        if "/" in v or v in ("announcements", "achievements", "upcoming"):
            raise ValueError("Choose another web address")
        return v


class FaqIn(In):
    question: S(300, True)
    answer: S(4000, True)
    position: int = Field(default=0, ge=0, le=999)
    is_published: bool = True


class SongIn(In):
    title: S(200, True)
    composer: S(160) = ""
    arranger: S(160) = ""
    language: S(60) = ""
    category: S(80) = ""
    difficulty: Literal["", "easy", "medium", "hard"] = ""
    voice_parts: S(80) = "SATB"
    learning_status: Literal["planned", "learning", "ready"] = "planned"
    notes: S(4000) = ""
    skills: S(1000) = ""
    guidance: S(4000) = ""
    is_public: bool = True


class VideoIn(In):
    title: S(200, True)
    description: S(4000) = ""
    category: Annotated[str, Field(pattern=r"^[a-z0-9_]{2,40}$")] = "performance"
    youtube_id: str
    recorded_on: date | None = None
    is_featured: bool = False
    is_published: bool = False

    @field_validator("youtube_id")
    @classmethod
    def yt(cls, v):
        m = re.search(r"(?:youtu\.be/|v=|embed/|shorts/|live/)([\w-]{11})", v) or re.fullmatch(r"([\w-]{11})", v)
        if not m:
            raise ValueError("Paste a YouTube link")
        return m.group(1)


class LivestreamIn(In):
    title: S(160, True)
    description: S(1000) = ""
    youtube_id: str = ""
    starts_at: datetime
    ends_at: datetime | None = None
    audience: Literal["public", "members"] = "public"
    image_id: UUID | None = None
    is_published: bool = False

    @field_validator("youtube_id")
    @classmethod
    def yt(cls, v):
        return VideoIn.yt(v) if v.strip() else ""

    @model_validator(mode="after")
    def times(self):
        if self.starts_at.tzinfo is None or (self.ends_at and self.ends_at.tzinfo is None):
            raise ValueError("Times need a time zone")
        if self.ends_at and self.ends_at <= self.starts_at:
            raise ValueError("The end time must be after the start time")
        return self


class LeaderIn(In):
    name: S(120, True)
    role_title: S(80, True)
    message: S(2000) = ""
    image_id: UUID | None = None
    start_date: date | None = None
    end_date: date | None = None
    position: int = Field(default=0, ge=0, le=999)
    is_published: bool = False


class OfficeIn(In):
    name: S(80, True)
    description: S(1000) = ""
    responsibilities: S(4000) = ""
    requirements: S(2000) = ""
    rules: S(2000) = ""
    seats: int = Field(default=1, ge=1, le=20)
    term_months: int = Field(default=24, ge=1, le=120)
    min_months: int = Field(default=0, ge=0, le=120)
    position: int = Field(default=0, ge=0, le=999)
    is_active: bool = True


class HistoryIn(In):
    happened_on: date
    precision: Literal["day", "month", "year"] = "day"
    kind: Literal["milestone", "performance", "leadership", "achievement", "other"] = "milestone"
    title: S(160, True)
    body: S(6000) = ""
    source: S(300) = ""
    image_id: UUID | None = None
    youtube_id: Annotated[str, AfterValidator(lambda v: VideoIn.yt(v) if v.strip() else "")] = ""
    document_id: UUID | None = None
    event_id: UUID | None = None
    is_published: bool = False

    @model_validator(mode="after")
    def proven(self):
        if self.is_published and not self.source:
            raise ValueError("Write where this fact comes from before you publish it")
        return self


class CertificateTemplateIn(In):
    name: S(120, True)
    kind: Literal["membership", "participation", "training", "service", "leadership", "achievement"] = "participation"
    language: Literal["en", "fr", "rw", "sw"] = "en"
    title: S(120, True)
    body: S(1200, True)
    is_active: bool = True


class FamilyIn(In):
    name: S(60, True)
    description: S(2000) = ""
    image_id: UUID | None = None
    leader_id: UUID | None = None
    assistant_id: UUID | None = None
    position: int = Field(default=0, ge=0, le=999)

    @model_validator(mode="after")
    def two_people(self):
        if self.leader_id and self.leader_id == self.assistant_id:
            raise ValueError("Choose two different people as leader and assistant")
        return self


class GreetingIn(In):
    style: Literal["spiritual", "friendly", "formal", "short"] = "spiritual"
    body: S(600, True)
    is_active: bool = True


class EventIn(In):
    kind: Literal["rehearsal", "event", "concert", "mass", "prayer", "workshop", "meeting", "outreach", "reunion", "retreat", "competition", "celebration"] = "event"
    title: S(160, True)
    summary: S(300) = ""
    description: S(10000) = ""
    starts_at: datetime
    ends_at: datetime | None = None
    reply_until: datetime | None = None
    venue: S(200) = ""
    audience: Literal["public", "members"] = "public"
    section_id: UUID | None = None
    family_id: UUID | None = None
    image_id: UUID | None = None
    status: Literal["draft", "published", "cancelled", "archived"] = "draft"
    registration_open: bool = False
    capacity: int | None = Field(default=None, ge=1, le=100000)
    coordinator_id: UUID | None = None
    committee_id: UUID | None = None

    @model_validator(mode="after")
    def times(self):
        if self.starts_at.tzinfo is None or (self.ends_at and self.ends_at.tzinfo is None):
            raise ValueError("Times need a time zone")
        if self.section_id and self.family_id:
            raise ValueError("Choose a voice or a family, not both")
        if self.reply_until and (self.reply_until.tzinfo is None or self.reply_until > self.starts_at):
            raise ValueError("The last day to answer must be before the start")
        if self.ends_at and self.ends_at < self.starts_at:
            raise ValueError("The end time must be after the start time")
        return self


class AlumniIn(In):
    email: S(254, True)
    full_name: S(120, True)
    phone: S(30) = ""
    years_active: S(40) = ""
    voice_family: S(30) = ""
    occupation: S(160) = ""
    location: S(120) = ""
    story: S(4000) = ""
    offers_mentorship: bool = False
    mentor_topics: list[Literal["studies", "career", "music", "faith", "business", "technology", "leadership", "personal", "skills", "other"]] = Field(default=[], max_length=10)
    mentor_skills: S(500) = ""
    mentor_places: int = Field(default=2, ge=1, le=10)
    consent_directory: bool = False
    status: Literal["pending", "approved", "rejected"] = "pending"
