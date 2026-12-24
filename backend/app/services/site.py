from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from ..models import MediaAsset, SiteSetting
from ..schemas import SETTING_GROUPS


def get_group(db: Session, group: str):
    """Saved values on top of the built-in defaults, so a new field never breaks an old record."""
    cls = SETTING_GROUPS[group]
    row = db.get(SiteSetting, group)
    saved = {k: v for k, v in (row.value if row else {}).items() if k in cls.model_fields}
    return cls(**saved)


def local_now(db: Session) -> datetime:
    return datetime.now(ZoneInfo(get_group(db, "system").timezone))


def media_out(m: MediaAsset | None) -> dict | None:
    if not m or m.deleted_at:
        return None
    return {"id": m.id, "alt": m.alt_text, "title": m.title, "caption": m.caption, "width": m.width, "height": m.height,
            "widths": m.widths, "category": m.category, "in_gallery": m.in_gallery, "is_public": m.is_public,
            "size_bytes": m.size_bytes, "created_at": m.created_at}


def pictures(db: Session, first, more) -> list[dict]:
    """All pictures of a banner in their order. Deleted ones are left out."""
    ids = dict.fromkeys(str(x) for x in [first, *(more or [])] if x)
    return [x for i in ids if (x := media_by_id(db, i))]


def media_by_id(db: Session, media_id) -> dict | None:
    return media_out(db.get(MediaAsset, media_id)) if media_id else None
