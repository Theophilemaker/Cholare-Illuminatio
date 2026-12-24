"""Themes and the personal look of CIMS."""
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.deps import audit, current_user, jsonable, require
from ...models import User
from ...services.site import get_group
from ...theme_library import CATEGORIES, KEYS, THEMES, weak

router = APIRouter(tags=["Appearance"])
CAN, T = require("themes.manage"), m.Theme


class Look(BaseModel):
    model_config = ConfigDict(extra="forbid")
    theme: str = Field(default="navy-gold", max_length=40, pattern=r"^[a-z0-9-]+$")
    mode: Literal["light", "dark", "system"] = "light"
    contrast: Literal["normal", "high"] = "normal"
    text: Literal[90, 100, 112, 125, 150] = 100
    density: Literal["comfortable", "compact"] = "comfortable"
    sidebar: Literal["open", "closed"] = "open"
    motion: Literal["full", "reduced"] = "full"
    font: Literal["normal", "readable"] = "normal"
    gap: Literal["normal", "wide"] = "normal"
    links: Literal["normal", "marked"] = "normal"
    cursor: Literal["normal", "large"] = "normal"
    guide: Literal["off", "on"] = "off"
    colour: Literal["normal", "grey"] = "normal"


@router.put("/me/look")
def save_look(body: Look, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.scalar(select(T.code).where(T.code == body.theme, T.is_active)):
        raise HTTPException(422, {"field": "theme", "message": "This theme is not available."})
    db.merge(m.UserPreference(user_id=user.id, look=body.model_dump()))
    db.commit()
    return body


@router.delete("/me/look")
def forget_look(user: User = Depends(current_user), db: Session = Depends(get_db)):
    x = db.get(m.UserPreference, user.id)
    if x:
        db.delete(x)
        db.commit()
    return {"ok": True}


def everything(db: Session) -> dict:
    i = get_group(db, "identity")
    used: dict = {}
    for look in db.scalars(select(m.UserPreference.look)):
        used[look.get("theme")] = used.get(look.get("theme"), 0) + 1
    return {"themes": [{**jsonable(t, hide=("created_at", "updated_at")), "people": used.get(t.code, 0)} for t in db.scalars(select(T).order_by(T.position, T.name))], "default_theme": i.default_theme, "default_mode": i.default_mode, "categories": CATEGORIES, "keys": KEYS}


@router.get("/admin/themes")
def themes(_: User = Depends(CAN), db: Session = Depends(get_db)):
    return everything(db)


class ThemeIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=3, max_length=60)
    description: str = Field(default="", max_length=200)
    category: Literal["classic", "professional", "warm", "nature", "minimal"] = "classic"
    light: dict[str, str]
    dark: dict[str, str]
    is_active: bool = True

    @field_validator("light", "dark")
    @classmethod
    def colours(cls, v, info):
        if set(v) != set(KEYS) or any(not re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in v.values()):
            raise ValueError("Choose every colour")
        if bad := weak(v):
            raise ValueError(f"These colours are hard to read together: {bad}")
        return v


def spoil(db: Session, code: str) -> None:
    if get_group(db, "identity").default_theme == code:
        raise HTTPException(409, "This is the standard theme. Choose another standard first.")


@router.post("/admin/themes", status_code=201)
def add(body: ThemeIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    if db.scalar(select(func.count()).select_from(T)) >= 30:
        raise HTTPException(409, "CIMS keeps up to 30 themes. Delete one first.")
    if db.scalar(select(T.code).where(func.lower(T.name) == body.name.lower())):
        raise HTTPException(409, {"field": "name", "message": "Another theme already has this name."})
    base = re.sub(r"[^a-z0-9]+", "-", body.name.lower()).strip("-")[:32] or "theme"
    code, n = base, 2
    while db.get(T, code):
        code, n = f"{base}-{n}", n + 1
    t = T(code=code, position=100, **body.model_dump())
    db.add(t)
    audit(db, user, "theme.created", "theme", code, t.name, after=jsonable(t), request=request)
    db.commit()
    return everything(db)


@router.put("/admin/themes/{code}")
def change(code: str, body: ThemeIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    t = db.get(T, code)
    if not t:
        raise HTTPException(404, "This record no longer exists.")
    if db.scalar(select(T.code).where(func.lower(T.name) == body.name.lower(), T.code != code)):
        raise HTTPException(409, {"field": "name", "message": "Another theme already has this name."})
    if not body.is_active:
        spoil(db, code)
    before = jsonable(t)
    for k, v in body.model_dump().items():
        setattr(t, k, v)
    audit(db, user, "theme.updated", "theme", code, t.name, before=before, after=jsonable(t), request=request)
    db.commit()
    return everything(db)


@router.post("/admin/themes/{code}/reset")
def reset(code: str, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    t, src = db.get(T, code), next((x for x in THEMES if x[0] == code), None)
    if not t or not src:
        raise HTTPException(404, "This record no longer exists.")
    before = jsonable(t)
    _, t.name, t.description, t.category, t.light, t.dark = src
    audit(db, user, "theme.updated", "theme", code, t.name, before=before, after=jsonable(t), request=request)
    db.commit()
    return everything(db)


@router.delete("/admin/themes/{code}")
def remove(code: str, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    t = db.get(T, code)
    if not t or t.is_builtin:
        raise HTTPException(409, "The ten themes of CIMS cannot be deleted. Switch them off instead.")
    spoil(db, code)
    audit(db, user, "theme.deleted", "theme", code, t.name, before=jsonable(t), request=request)
    db.delete(t)
    db.commit()
    return everything(db)


class DefaultIn(BaseModel):
    theme: str = Field(max_length=40)
    mode: Literal["light", "dark", "system"]


@router.put("/admin/themes")
def standard(body: DefaultIn, request: Request, user: User = Depends(CAN), db: Session = Depends(get_db)):
    """The look of the website for a new visitor. Everybody can still choose another one."""
    t = db.get(T, body.theme)
    if not t or not t.is_active:
        raise HTTPException(422, {"field": "theme", "message": "This theme is not available."})
    row = db.get(m.SiteSetting, "identity") or m.SiteSetting(group="identity", value={})
    row.value, row.updated_by = {**row.value, "default_theme": body.theme, "default_mode": body.mode}, user.id
    db.add(row)
    audit(db, user, "theme.standard", "theme", body.theme, f"{t.name}, {body.mode}", request=request)
    db.commit()
    return everything(db)
