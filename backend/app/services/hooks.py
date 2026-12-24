"""Messages to other systems when something is published. Each one is signed, and only public facts go out."""
import hashlib
import hmac
import json
import logging
import time

import httpx
from fastapi import HTTPException
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from .. import models as m
from ..core.db import SessionLocal
from ..core.security import decrypt

log = logging.getLogger("cims")
EVENTS = {"event.published": "An activity for everyone was published", "event.cancelled": "An activity for everyone was cancelled", "news.published": "News for everyone was published", "partner.published": "A partner choir was published", "test": "Test"}


def emit(db: Session, name: str, payload: dict, only=None) -> None:
    W = m.Webhook
    for w in db.scalars(select(W).where(W.is_active)):
        if (only is None and name in w.events) or w.id == only:
            d = m.WebhookDelivery(webhook_id=w.id, event=name, payload=payload)
            db.add(d)
            db.flush()
            db.info.setdefault("hooks", []).append(d.id)


def signature(secret: str, at: str, body: bytes) -> str:
    return "v1=" + hmac.new(secret.encode(), at.encode() + b"." + body, hashlib.sha256).hexdigest()


def deliver(db: Session, d: m.WebhookDelivery) -> None:
    from ..ai.provider import check_base_url
    w = db.get(m.Webhook, d.webhook_id)
    body, at = json.dumps({"id": str(d.id), "event": d.event, "data": d.payload}, ensure_ascii=False).encode(), str(int(time.time()))
    d.attempts += 1
    try:
        url = check_base_url(w.url)  # looked up again: an address may point to another place today
        r = httpx.post(url, content=body, headers={"Content-Type": "application/json", "User-Agent": "CIMS-Webhook/1", "X-CIMS-Event": d.event, "X-CIMS-Timestamp": at, "X-CIMS-Signature": signature(decrypt(w.secret_enc), at, body)}, timeout=5, follow_redirects=False)
        d.code, d.status = r.status_code, "sent" if r.is_success else "failed"
    except (httpx.HTTPError, HTTPException):
        d.code, d.status = None, "failed"


def send(ids: list) -> None:
    with SessionLocal() as db:
        for d in db.scalars(select(m.WebhookDelivery).where(m.WebhookDelivery.id.in_(ids[:10]))):
            deliver(db, d)
        db.commit()


@event.listens_for(Session, "after_commit")
def after_commit(db: Session) -> None:
    ids = db.info.pop("hooks", None)
    if ids:
        try:
            send(ids)
        except Exception as e:
            log.error("Webhooks stopped: %s", type(e).__name__)


@event.listens_for(Session, "after_rollback")
def after_rollback(db: Session) -> None:
    db.info.pop("hooks", None)
