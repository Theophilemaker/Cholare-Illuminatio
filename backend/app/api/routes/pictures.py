"""Groups of pictures (what happened), and the short film of the homepage."""
from datetime import date
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.deps import audit, get_db, rate_limit, require, require_any
from ...models import User
from ...schemas import In, S
from ...services.site import album_out, get_group
from ...services.storage import get_storage

router = APIRouter(tags=["Website"])
FILM_MAX = 4 * 1024 * 1024  # Vercel accepts requests and answers up to about 4.5 MB
EDITORS = require_any("media.manage", "content.manage", "news.manage")


class AlbumIn(In):
    title: S(160, True)
    description: S(3000) = ""
    happened_on: date | None = None
    place: S(160) = ""
    credit: S(120) = ""

    @field_validator("happened_on", mode="before")
    @classmethod
    def no_date(cls, v):
        return v or None


class PutIn(In):
    ids: list[UUID] = Field(min_length=1, max_length=200)


def album(db: Session, i: UUID) -> m.Album:
    a = db.get(m.Album, i)
    if not a:
        raise HTTPException(404, "This group of pictures does not exist.")
    return a


@router.get("/admin/albums")
def albums(_: User = Depends(EDITORS), db: Session = Depends(get_db)):
    A, P = m.Album, m.MediaAsset
    n = dict(db.execute(select(P.album_id, func.count()).where(P.deleted_at.is_(None), P.album_id.is_not(None)).group_by(P.album_id)).all())
    first = dict(db.execute(select(P.album_id, P.id).distinct(P.album_id).where(P.deleted_at.is_(None), P.album_id.is_not(None)).order_by(P.album_id, P.created_at.desc())).all())
    return [{**album_out(a), "count": n.get(a.id, 0), "cover": first.get(a.id)} for a in db.scalars(select(A).order_by(A.happened_on.desc().nulls_last(), A.created_at.desc()).limit(500))]


@router.post("/admin/albums", status_code=201)
def add_album(body: AlbumIn, request: Request, user: User = Depends(EDITORS), db: Session = Depends(get_db)):
    a = m.Album(**body.model_dump())
    db.add(a)
    db.flush()
    audit(db, user, "media.added", "media", a.id, a.title, request=request)
    db.commit()
    return album_out(a)


@router.put("/admin/albums/{album_id}")
def edit_album(album_id: UUID, body: AlbumIn, request: Request, user: User = Depends(require("media.manage")), db: Session = Depends(get_db)):
    a = album(db, album_id)
    for k, v in body.model_dump().items():
        setattr(a, k, v)
    audit(db, user, "media.edited", "media", a.id, a.title, request=request)
    db.commit()
    return album_out(a)


@router.post("/admin/albums/{album_id}/pictures")
def put_in(album_id: UUID, body: PutIn, request: Request, user: User = Depends(require("media.manage")), db: Session = Depends(get_db)):
    """Pictures that are already here come into the group and into the gallery."""
    a, P = album(db, album_id), m.MediaAsset
    rows = list(db.scalars(select(P).where(P.id.in_(body.ids), P.deleted_at.is_(None), P.is_public, P.category.in_(("general", "hero", "login", "register", "event", "news", "people")))))
    for p in rows:
        p.album_id, p.in_gallery = a.id, True
    audit(db, user, "media.edited", "media", a.id, f"{a.title}: {len(rows)}", request=request)
    db.commit()
    return {"added": len(rows)}


@router.delete("/admin/albums/{album_id}")
def delete_album(album_id: UUID, request: Request, user: User = Depends(require("media.manage")), db: Session = Depends(get_db)):
    """The pictures stay. Each one keeps the words of the group, unless it has its own."""
    a, P = album(db, album_id), m.MediaAsset
    for p in db.scalars(select(P).where(P.album_id == a.id)):
        p.title, p.caption, p.description = p.title or a.title, p.caption or a.title, p.description or a.description or a.title
        p.taken_on, p.place, p.credit, p.album_id = p.taken_on or a.happened_on, p.place or a.place, p.credit or a.credit, None
    db.flush()
    db.delete(a)
    audit(db, user, "media.edited", "media", album_id, a.title, request=request)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- the short film
def film_kind(data: bytes) -> str:
    if data[4:8] == b"ftyp":
        return "video/mp4"
    if data[:4] == b"\x1aE\xdf\xa3":
        return "video/webm"
    raise HTTPException(422, "This is not an MP4 or WebM film.")


@router.post("/admin/film", status_code=201)
def upload_film(request: Request, file: UploadFile = File(), user: User = Depends(require("content.manage")), db: Session = Depends(get_db)):
    """The new film takes the place of the old one, so that films never fill the storage."""
    rate_limit(db, f"film:{user.id}", 20, 3600)
    data = file.file.read(FILM_MAX + 1)
    if len(data) > FILM_MAX:
        raise HTTPException(413, "The film is larger than 4 MB. Choose a shorter one.")
    kind, st, key = film_kind(data), get_storage(), f"films/{uuid4().hex}/film"
    try:
        st.put(key, data, kind)
    except Exception:
        raise HTTPException(502, "The film could not be saved to storage. Check the storage settings and try again.")
    old = list(db.scalars(select(m.ShortFilm)))
    x = m.ShortFilm(file_backend=st.name, file_key=key, file_mime=kind, file_size=len(data))
    db.add(x)
    db.flush()
    before = get_group(db, "film").model_dump(mode="json")
    value, row = before | {"film_id": str(x.id), "youtube_id": "", "show": True}, db.get(m.SiteSetting, "film")
    if row:
        row.value, row.updated_by = value, user.id
    else:
        db.add(m.SiteSetting(group="film", value=value, updated_by=user.id))
    for o in old:
        db.delete(o)
    audit(db, user, "settings.updated", "settings", "film", "Changed film", request=request)
    places = [(o.file_backend, o.file_key) for o in old]
    db.commit()
    for place, k in places:
        try:
            get_storage(place).delete_folder(k.rsplit("/", 1)[0])
        except Exception:
            pass  # the old file stays unused; the new film already plays
    return value


@router.get("/film/{film_id}")
def film(film_id: UUID, db: Session = Depends(get_db)):
    x = db.get(m.ShortFilm, film_id)
    data = get_storage(x.file_backend).get(x.file_key) if x else None
    if data is None:
        raise HTTPException(404, "This film does not exist.")
    return Response(data, media_type=x.file_mime, headers={"Cache-Control": "public, max-age=604800, s-maxage=2592000, immutable", "Content-Disposition": "inline"})
