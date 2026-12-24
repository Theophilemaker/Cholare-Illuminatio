import re
from datetime import timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...ai.assistants import ASSISTANTS, COMMON, PUBLIC
from ...ai.provider import PRESETS, AIUnavailable, ask, chat, check_base_url, list_models
from ...core.db import get_db
from ...core.deps import audit, client_ip, current_user, is_member, now, optional_user, permissions_of, rate_limit, require
from ...core.security import encrypt
from ...models import User
from ...services.site import get_group, local_now
from .site import visible_events

router = APIRouter(tags=["AI"])


def knowledge(db: Session) -> str:
    c, i, h = get_group(db, "contact"), get_group(db, "identity"), get_group(db, "home")
    tz = local_now(db).tzinfo
    parts = [f"Choir: {i.name}. Motto: {i.motto}. {i.description}\nMission: {h.mission}\nVision: {h.vision}\nToday: {local_now(db):%A %d %B %Y}",
             f"Contact: {c.email}, {c.phone}, {c.location}"]
    ev = db.scalars(visible_events().where(m.Event.starts_at > now(), m.Event.status == "published").order_by(m.Event.starts_at).limit(8))
    parts += [f"Public event: {e.title}, {e.starts_at.astimezone(tz):%A %d %B %Y %H:%M}, {e.venue}. {e.summary}" for e in ev] or ["No public events are scheduled now."]
    parts += [f"Q: {f.question}\nA: {f.answer}" for f in db.scalars(select(m.Faq).where(m.Faq.is_published).order_by(m.Faq.position).limit(60))]
    H = m.HistoryEntry
    parts += [f"History ({h.happened_on:%Y}): {h.title}. {h.body[:300]} [Source: {h.source}]" for h in db.scalars(select(H).where(H.is_published).order_by(H.happened_on).limit(40))]
    parts += [f"Page {p.title}: {p.body[:700]}" for p in db.scalars(select(m.Page).where(m.Page.is_published, m.Page.body != "").order_by(m.Page.slug).limit(20))]
    return "\n\n".join(parts)[:14000]


STOP = set("the a an is are do does how what when where who can i to of in for and or my me you your it on at with be this that".split())


def simple_answer(db: Session, q: str) -> str:
    """Works without any AI: the closest published question and answer."""
    words = set(re.findall(r"\w{2,}", q.lower())) - STOP
    best, score = None, 0
    for f in db.scalars(select(m.Faq).where(m.Faq.is_published)):
        s = 2 * len(words & set(re.findall(r"\w{2,}", f.question.lower()))) + len(words & set(re.findall(r"\w{2,}", f.answer.lower())))
        if s > score:
            best, score = f, s
    if best and score >= 2:
        return best.answer
    c = get_group(db, "contact")
    return f"I am not sure about that. Please send us a message on the Contact page, or write to {c.email}."


class ChatIn(BaseModel):
    message: str = Field(min_length=2, max_length=600)


def used_today(db: Session, *where) -> int:
    return db.scalar(select(func.count()).select_from(m.AIUsage).where(m.AIUsage.created_at > now() - timedelta(days=1), *where))


@router.post("/ai/chat")
def public_chat(body: ChatIn, request: Request, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    cfg = get_group(db, "system")
    if not cfg.ai_public_assistant:
        raise HTTPException(404, "The assistant is switched off.")
    rate_limit(db, f"chat:{client_ip(request)}", 20, 3600)
    if used_today(db, m.AIUsage.assistant == "website") < cfg.ai_daily_public:
        try:
            r = ask(db, user.id if user else None, "website", [{"role": "system", "content": PUBLIC + knowledge(db)}, {"role": "user", "content": body.message}])
            return {"text": r["text"], "ai": True}
        except AIUnavailable:
            pass
    return {"text": simple_answer(db, body.message), "ai": False}


def may_use(user: User, a: dict) -> bool:
    return "ai.use" in permissions_of(user) or (not a["staff"] and is_member(user))


@router.get("/ai/assistants")
def assistants(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"ready": bool(db.scalar(select(m.AIProvider.id).where(m.AIProvider.is_enabled, m.AIProvider.model != "").limit(1))),
            "limit": get_group(db, "system").ai_daily_per_user, "used": used_today(db, m.AIUsage.user_id == user.id, m.AIUsage.assistant != "website"),
            "items": [{"code": k, "name": a["name"], "hint": a["hint"]} for k, a in ASSISTANTS.items() if may_use(user, a)]}


class AssistIn(BaseModel):
    assistant: str
    text: str = Field(min_length=3, max_length=12000)


@router.post("/ai/assist")
def assist(body: AssistIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    a = ASSISTANTS.get(body.assistant)
    if not a or not may_use(user, a):
        raise HTTPException(403, "Your role does not allow this assistant.")
    rate_limit(db, f"assist:{user.id}", 10, 60)
    if used_today(db, m.AIUsage.user_id == user.id, m.AIUsage.assistant != "website") >= get_group(db, "system").ai_daily_per_user:
        raise HTTPException(429, "You have reached today's AI limit. An administrator can change it in System settings.")
    try:
        return ask(db, user.id, body.assistant, [{"role": "system", "content": COMMON + a["prompt"]}, {"role": "user", "content": body.text}])
    except AIUnavailable as e:
        raise HTTPException(503, f"The AI service is not available. {e}")


# ---------------------------------------------------------------- provider settings
def provider_out(p: m.AIProvider) -> dict:
    return {k: getattr(p, k) for k in ("id", "name", "base_url", "key_hint", "model", "priority", "is_enabled", "last_test_ok", "last_test_message")}


class ProviderIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    base_url: str = Field(max_length=300)
    api_key: str = Field(default="", max_length=500)
    model: str = Field(default="", max_length=120)
    priority: int = Field(default=1, ge=1, le=99)
    is_enabled: bool = False


@router.get("/admin/ai")
def ai_settings(_: User = Depends(require("ai.configure")), db: Session = Depends(get_db)):
    U = m.AIUsage
    usage = db.execute(select(U.assistant, U.provider, func.count(), func.count().filter(U.ok.is_(False)), func.coalesce(func.sum(U.tokens), 0))
                       .where(U.created_at > now() - timedelta(days=30)).group_by(U.assistant, U.provider).order_by(func.count().desc())).all()
    return {"presets": PRESETS, "providers": [provider_out(p) for p in db.scalars(select(m.AIProvider).order_by(m.AIProvider.priority))],
            "usage": [{"assistant": a, "provider": p, "requests": n, "failed": f, "tokens": t} for a, p, n, f, t in usage]}


def apply(p: m.AIProvider, body: ProviderIn) -> None:
    url = check_base_url(body.base_url)
    if p.id and url != p.base_url and not body.api_key:
        raise HTTPException(422, {"field": "api_key", "message": "Enter the key again when you change the address."})
    p.name, p.base_url, p.model, p.priority, p.is_enabled = body.name, url, body.model.strip(), body.priority, body.is_enabled
    if body.api_key:
        key = body.api_key.strip()
        p.api_key_enc, p.key_hint = encrypt(key), "…" + key[-4:]
    if not p.api_key_enc:
        raise HTTPException(422, {"field": "api_key", "message": "Enter the API key."})
    if p.is_enabled and not p.model:
        raise HTTPException(422, {"field": "model", "message": "Choose a model before you switch this on."})


@router.post("/admin/ai/providers", status_code=201)
def add_provider(body: ProviderIn, request: Request, user: User = Depends(require("ai.configure")), db: Session = Depends(get_db)):
    p = m.AIProvider()
    apply(p, body)
    db.add(p)
    db.flush()
    audit(db, user, "ai.provider_added", "ai_provider", p.id, p.name, request=request)
    db.commit()
    return provider_out(p)


def provider(pid: UUID, _: User = Depends(require("ai.configure")), db: Session = Depends(get_db)) -> m.AIProvider:
    p = db.get(m.AIProvider, pid)
    if not p:
        raise HTTPException(404, "Provider not found.")
    return p


@router.put("/admin/ai/providers/{pid}")
def edit_provider(body: ProviderIn, request: Request, p: m.AIProvider = Depends(provider), user: User = Depends(current_user), db: Session = Depends(get_db)):
    apply(p, body)
    audit(db, user, "ai.provider_updated", "ai_provider", p.id, f"{p.name}, model {p.model or 'none'}, {'on' if p.is_enabled else 'off'}"
          + (", new key" if body.api_key else ""), request=request)
    db.commit()
    return provider_out(p)


@router.delete("/admin/ai/providers/{pid}")
def delete_provider(request: Request, p: m.AIProvider = Depends(provider), user: User = Depends(current_user), db: Session = Depends(get_db)):
    audit(db, user, "ai.provider_deleted", "ai_provider", p.id, p.name, request=request)
    db.delete(p)
    db.commit()
    return {"ok": True}


@router.get("/admin/ai/providers/{pid}/models")
def models(p: m.AIProvider = Depends(provider)):
    return list_models(p)


@router.post("/admin/ai/providers/{pid}/test")
def test_provider(p: m.AIProvider = Depends(provider), db: Session = Depends(get_db)):
    from ...ai.provider import _reason
    if not p.model:
        raise HTTPException(422, {"field": "model", "message": "Choose a model first."})
    try:
        chat(p, [{"role": "user", "content": "Reply with the word: ready"}], 300)
        p.last_test_ok, p.last_test_message = True, "It works."
    except HTTPException as e:
        p.last_test_ok, p.last_test_message = False, str(e.detail)
    except Exception as e:
        p.last_test_ok, p.last_test_message = False, _reason(e)
    db.commit()
    return provider_out(p)
