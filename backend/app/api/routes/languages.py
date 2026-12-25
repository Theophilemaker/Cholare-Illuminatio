"""Leaders write, correct and review translations of the website and of the interface."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ... import models as m
from ...ai.assistants import COMMON
from ...ai.provider import AIUnavailable, ask
from ...core.db import get_db
from ...core.deps import audit, jsonable, now, rate_limit, require
from ...models import User
from ...schemas import SETTING_GROUPS
from ...services.localize import BUILT_IN, FIELDS, key
from ...services.site import get_group

router = APIRouter(tags=["Languages"])
Lang = Literal["fr", "rw", "sw"]
NAMES = {"fr": "French", "rw": "Kinyarwanda", "sw": "Kiswahili"}


@router.get("/site/interface/{lang}")
def interface(lang: Lang, db: Session = Depends(get_db)):
    """Corrections of interface words. The built-in translations are part of the website itself."""
    T = m.Translation
    return dict(db.execute(select(T.source, T.target).where(T.lang == lang, T.kind == "interface")).all())


def website_texts(db: Session) -> dict[str, str]:
    """Every translatable text of the website, with the place where it appears."""
    out: dict[str, str] = {}

    def add(value, place: str) -> None:
        for v in value if isinstance(value, list) else [value]:
            if isinstance(v, dict):
                for k, x in v.items():
                    if k in FIELDS:
                        add(x, place)
            elif isinstance(v, str) and v.strip():
                out.setdefault(v.strip(), place)
    for g in SETTING_GROUPS:
        if g != "system":
            for k, v in get_group(db, g).model_dump().items():
                if k in FIELDS or k in ("highlights", "pillars"):
                    add(v, "Settings: " + g.replace("_", " "))
    for model, place, label in ((m.HeroSlide, "Banner", "title"), (m.Page, "Page", "slug"), (m.Faq, "Question", "question"), (m.ChoirFamily, "Family", "name"), (m.Leader, "Leadership", "name"),
                                (m.NewsPost, "News", "title"), (m.Event, "Activity", "title"), (m.Video, "Video", "title")):
        q = select(model)
        if model is m.Event:
            q = q.where(m.Event.audience == "public", m.Event.status == "published")
        for row in db.scalars(q.limit(500)):
            for k, v in jsonable(row).items():
                if k in FIELDS:
                    add(v, f"{place}: {str(getattr(row, label))[:60]}")
    for t in db.scalars(select(m.GreetingTemplate)):
        add(t.body, "Birthday greeting")
    return out


@router.get("/admin/translations/{lang}")
def content(lang: Lang, _: User = Depends(require("translations.manage")), db: Session = Depends(get_db)):
    T = m.Translation
    have = {t.source_hash: t.target for t in db.scalars(select(T).where(T.lang == lang, T.kind == "content"))}
    return [{"source": s, "place": p, "target": have.get(key(s)) or BUILT_IN[lang].get(s, "")} for s, p in website_texts(db).items()]


class TranslationIn(BaseModel):
    kind: Literal["content", "interface"]
    source: str = Field(min_length=1, max_length=40000)
    target: str = Field(max_length=60000)


@router.put("/admin/translations/{lang}")
def save(lang: Lang, body: TranslationIn, request: Request, user: User = Depends(require("translations.manage")), db: Session = Depends(get_db)):
    T, src, h = m.Translation, body.source.strip(), key(body.source)
    old = db.get(T, (lang, h))
    before = old.target if old else ""
    if not body.target.strip():
        if old:
            db.delete(old)
    else:
        db.execute(insert(T).values(lang=lang, source_hash=h, kind=body.kind, source=src, target=body.target.strip(), updated_by=user.id)
                   .on_conflict_do_update(index_elements=[T.lang, T.source_hash], set_={"target": body.target.strip(), "kind": body.kind, "updated_by": user.id, "updated_at": now()}))
    audit(db, user, "translation.saved", "translation", h[:40], f"{NAMES[lang]}: {src[:120]}", after={"before": before[:2000], "after": body.target[:2000]}, request=request)
    db.commit()
    return {"ok": True}


class SuggestIn(BaseModel):
    source: str = Field(min_length=1, max_length=12000)


@router.post("/admin/translations/{lang}/suggest")
def suggest(lang: Lang, body: SuggestIn, user: User = Depends(require("translations.manage")), db: Session = Depends(get_db)):
    rate_limit(db, f"suggest:{user.id}", 60, 3600)
    try:
        return ask(db, user.id, "translate", [{"role": "system", "content": COMMON + f"Translate the text into {NAMES[lang]}. Keep Markdown signs, links, names, dates and Latin words unchanged. Answer with the translation only."},
                                              {"role": "user", "content": body.source}])
    except AIUnavailable as e:
        raise HTTPException(503, f"The AI service is not available. {e}")
