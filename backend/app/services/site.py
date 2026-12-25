from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Album, HeroSlide, MediaAsset, SiteSetting
from ..schemas import SETTING_GROUPS


def get_group(db: Session, group: str):
    """Saved values on top of the built-in defaults, so a new field never breaks an old record."""
    cls = SETTING_GROUPS[group]
    row = db.get(SiteSetting, group)
    saved = {k: v for k, v in (row.value if row else {}).items() if k in cls.model_fields}
    return cls(**saved)


def local_now(db: Session) -> datetime:
    return datetime.now(ZoneInfo(get_group(db, "system").timezone))


def album_out(a: Album | None) -> dict | None:
    return a and {"id": a.id, "title": a.title, "description": a.description, "happened_on": a.happened_on, "place": a.place, "credit": a.credit}


def media_out(m: MediaAsset | None) -> dict | None:
    if not m or m.deleted_at:
        return None
    return {"id": m.id, "alt": m.alt_text, "title": m.title, "caption": m.caption, "description": m.description, "taken_on": m.taken_on, "place": m.place, "credit": m.credit, "width": m.width, "height": m.height,
            "widths": m.widths, "category": m.category, "in_gallery": m.in_gallery, "is_public": m.is_public,
            "size_bytes": m.size_bytes, "created_at": m.created_at, "album": album_out(m.album)}


def pictures(db: Session, first, more) -> list[dict]:
    """All pictures of a banner in their order. Deleted ones are left out."""
    ids = dict.fromkeys(str(x) for x in [first, *(more or [])] if x)
    return [x for i in ids if (x := media_by_id(db, i))]


def home_pictures(db: Session) -> list[dict]:
    """The pictures that change behind the words of the homepage. Until the Admin chooses them, those of the older banners."""
    ids = get_group(db, "home").image_ids
    if ids is not None:
        return pictures(db, None, ids)
    own = {}
    for h in db.scalars(select(HeroSlide).where(HeroSlide.is_active).order_by(HeroSlide.position)):
        own |= {p["id"]: p for p in pictures(db, h.image_id, h.image_ids) if p["category"] != "logo" or p["id"] == h.image_id}
    return list(own.values())[:20]


def media_by_id(db: Session, media_id) -> dict | None:
    return media_out(db.get(MediaAsset, media_id)) if media_id else None
