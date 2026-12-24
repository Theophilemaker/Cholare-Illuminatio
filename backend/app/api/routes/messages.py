"""The words of the emails, and notifications on the phone."""
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.deps import audit, current_user, rate_limit, require
from ...models import User
from ...services import push
from ...services.emailer import send
from ...services.texts import GROUPS, T, say

router = APIRouter(tags=["Messages"])
E, S = m.EmailText, m.PushSubscription
Lang = Literal["en", "fr", "rw", "sw"]
words = lambda t: set(re.findall(r"\{(\w+)\}", t))  # noqa: E731


class TextIn(BaseModel):
    key: str = Field(max_length=40)
    lang: Lang
    text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ""  # empty = the built-in text again


class Test(BaseModel):
    group: int = Field(ge=0, lt=len(GROUPS))
    lang: Lang


@router.get("/admin/emails")
def emails(user: User = Depends(require("content.manage")), db: Session = Depends(get_db)):
    own = {(e.key, e.lang): e.text for e in db.scalars(select(E))}
    L = m.EmailLog
    return {"ready": get_settings().smtp_configured,
            "groups": [{"name": name, "texts": [{"key": k, "words": sorted(words(T[k]["en"])), "langs": {n: {"text": own.get((k, n), T[k][n]), "own": (k, n) in own} for n in ("en", "fr", "rw", "sw")}} for k in keys]} for name, keys in GROUPS],
            "log": [{"to": x.recipient, "template": x.template, "subject": x.subject, "status": x.status, "at": x.created_at} for x in db.scalars(select(L).order_by(L.created_at.desc()).limit(20))]}


@router.put("/admin/emails")
def write(body: TextIn, request: Request, user: User = Depends(require("content.manage")), db: Session = Depends(get_db)):
    if body.key not in {k for _, keys in GROUPS for k in keys}:
        raise HTTPException(404, "Text not found.")
    need = words(T[body.key]["en"])
    if body.text and words(body.text) != need:
        raise HTTPException(422, {"field": "text", "message": "Keep the words in braces exactly as they are."})
    row = db.get(E, (body.key, body.lang))
    before = row.text if row else T[body.key][body.lang]
    if not body.text or body.text == T[body.key][body.lang]:
        if row:
            db.delete(row)
    elif row:
        row.text, row.updated_by = body.text, user.id
    else:
        db.add(E(key=body.key, lang=body.lang, text=body.text, updated_by=user.id))
    after = body.text or T[body.key][body.lang]
    if after != before:
        audit(db, user, "email.text_changed", "email", f"{body.key}.{body.lang}", f"{body.key} ({body.lang})", before={"text": before}, after={"text": after}, request=request)
    db.commit()
    return {"text": after, "own": after != T[body.key][body.lang]}


@router.post("/admin/emails/test")
def test(body: Test, user: User = Depends(require("content.manage")), db: Session = Depends(get_db)):
    """Goes only to the person who asks."""
    rate_limit(db, f"testmail:{user.id}", 10, 3600)
    name, keys = GROUPS[body.group]
    lines = [say(db, body.lang, k, name=user.full_name) for k in keys]
    subject = lines[0] if keys[0].endswith(".title") else name
    text = [x for k, x in zip(keys, lines) if not k.endswith((".title", ".button"))]
    if "hello" not in keys and body.group != 7:
        text.insert(0, say(db, body.lang, "hello", name=user.full_name))
    button = next((x for k, x in zip(keys, lines) if k.endswith(".button")), say(db, body.lang, "open"))
    return {"status": send(db, user.email, "test", subject, text, (button, get_settings().app_url))}


# ---------------------------------------------------------------- notifications on the phone
class Keys(BaseModel):
    p256dh: str = Field(max_length=120, pattern=r"^[A-Za-z0-9_-]{80,}$")
    auth: str = Field(max_length=40, pattern=r"^[A-Za-z0-9_-]{16,}$")


class Sub(BaseModel):
    endpoint: str = Field(max_length=1000)
    keys: Keys


class Gone(BaseModel):
    endpoint: str = Field(max_length=1000)


@router.get("/push/key")
def key(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"key": push.keys(db)[1], "devices": db.scalar(select(func.count()).select_from(S).where(S.user_id == user.id))}


@router.post("/push", status_code=201)
def subscribe(body: Sub, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rate_limit(db, f"push:{user.id}", 20, 3600)
    try:
        point = push.raw(body.keys.p256dh)
        push.ec.EllipticCurvePublicKey.from_encoded_point(push.ec.SECP256R1(), point)
        ok = push.good_address(body.endpoint) and len(push.raw(body.keys.auth)) == 16
    except ValueError:
        ok = False
    if not ok:
        raise HTTPException(422, "This browser cannot receive notifications from CIMS.")
    # A phone that another person used before now belongs to this person.
    db.execute(delete(S).where(S.endpoint == body.endpoint))
    old = list(db.scalars(select(S).where(S.user_id == user.id).order_by(S.created_at.desc()).offset(7)))
    for x in old:
        db.delete(x)
    db.add(S(user_id=user.id, endpoint=body.endpoint, p256dh=body.keys.p256dh, auth=body.keys.auth))
    db.commit()
    return {"ok": True}


@router.post("/push/off")
def unsubscribe(body: Gone, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(delete(S).where(S.endpoint == body.endpoint, S.user_id == user.id))
    db.commit()
    return {"ok": True}


@router.post("/push/test")
def try_push(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rate_limit(db, f"pushtest:{user.id}", 10, 3600)
    db.info.setdefault("push", []).append((user.id, "CIMS can reach you here", "/dashboard/notifications"))
    db.commit()
    return {"ok": True}
