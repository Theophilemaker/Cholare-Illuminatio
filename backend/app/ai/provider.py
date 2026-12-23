"""One adapter for every AI service that speaks the OpenAI chat format (Gemini, Groq and many others)."""
import ipaddress
import re
import socket
import time
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.security import decrypt
from ..models import AIProvider, AIUsage

PRESETS = {
    "Google Gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "Groq": "https://api.groq.com/openai/v1",
}


class AIUnavailable(Exception):
    pass


def check_base_url(url: str) -> str:
    """Only public https addresses, so this feature cannot be used to reach private systems."""
    url = url.strip().rstrip("/")
    p = urlparse(url)
    bad = HTTPException(422, {"field": "base_url", "message": "Use a public address that starts with https://"})
    if p.scheme != "https" or not p.hostname or p.username or p.query or p.fragment:
        raise bad
    if url in PRESETS.values():
        return url
    try:
        addresses = {i[4][0] for i in socket.getaddrinfo(p.hostname, p.port or 443)}
    except OSError:
        raise HTTPException(422, {"field": "base_url", "message": "This address cannot be found."})
    if not all(ipaddress.ip_address(a).is_global for a in addresses):
        raise bad
    return url


def _reason(e: Exception) -> str:
    if isinstance(e, httpx.HTTPStatusError):
        return {400: "The request was refused. Check the key and the model.", 401: "The API key is not accepted.", 403: "The API key is not allowed to do this.",
                404: "The model was not found. Choose another one.", 429: "The free limit or quota is used up for now."}.get(e.response.status_code, f"The service answered with error {e.response.status_code}.")
    if isinstance(e, httpx.TimeoutException):
        return "The service took too long to answer."
    return "The service could not be reached."


def list_models(p: AIProvider) -> list[str]:
    try:
        r = httpx.get(p.base_url + "/models", headers={"Authorization": f"Bearer {decrypt(p.api_key_enc)}"}, timeout=15)
        r.raise_for_status()
        return sorted(str(x["id"]).removeprefix("models/") for x in r.json()["data"])
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as e:
        raise HTTPException(502, _reason(e))


def chat(p: AIProvider, messages: list[dict], max_tokens: int = 2000) -> tuple[str, int]:
    r = httpx.post(p.base_url + "/chat/completions", headers={"Authorization": f"Bearer {decrypt(p.api_key_enc)}"}, timeout=40,
                   json={"model": p.model, "messages": messages, "max_tokens": max_tokens})
    r.raise_for_status()
    d = r.json()
    content = d["choices"][0]["message"].get("content") or ""
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()
    if not content:
        raise ValueError("empty answer")
    return content, int((d.get("usage") or {}).get("total_tokens") or 0)


def ask(db: Session, user_id, assistant: str, messages: list[dict]) -> dict:
    """Try each enabled provider in the order the administrators set."""
    providers = list(db.scalars(select(AIProvider).where(AIProvider.is_enabled, AIProvider.model != "").order_by(AIProvider.priority)))
    if not providers:
        raise AIUnavailable("No AI provider is switched on.")
    reason = ""
    for p in providers:
        t = time.monotonic()
        try:
            text, tokens = chat(p, messages)
            db.add(AIUsage(user_id=user_id, assistant=assistant, provider=p.name, model=p.model, ok=True, tokens=tokens, seconds=round(time.monotonic() - t, 2)))
            db.commit()
            return {"text": text, "provider": p.name}
        except (httpx.HTTPError, HTTPException, KeyError, IndexError, ValueError, TypeError) as e:
            reason = _reason(e)
            db.add(AIUsage(user_id=user_id, assistant=assistant, provider=p.name, model=p.model, ok=False, seconds=round(time.monotonic() - t, 2)))
            db.commit()
    raise AIUnavailable(reason)
