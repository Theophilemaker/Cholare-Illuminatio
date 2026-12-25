"""Puts translated website texts into the answers of the public API (…?lang=rw). A translation by a leader comes first,
then the built-in one for the first website texts, then English."""
import hashlib
import json
from collections.abc import Callable
from pathlib import Path

from fastapi import Request, Response
from fastapi.routing import APIRoute
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from ..core.db import SessionLocal
from ..models import Translation

LANGS = ("fr", "rw", "sw")
# Only these fields are texts for readers. Names of people, places, songs and web addresses stay as they are.
FIELDS = {"eyebrow", "title", "subtitle", "caption", "primary_label", "secondary_label", "summary", "body", "description", "question", "answer", "text", "headline", "benefits", "notice",
          "intro_title", "pillars_title", "pillars_text", "updates_title", "intro_text", "mission", "vision", "values", "alumni_title", "alumni_text", "join_title", "join_text", "slogan", "phrase", "caption_highlight", "copyright",
          "install_title", "install_text", "office_text", "office_hours", "rehearsal_times", "reply_text", "role_title", "message", "alt"}


BUILT_IN: dict[str, dict[str, str]] = json.loads((Path(__file__).parent.parent / "content_translations.json").read_text("utf-8"))


def key(source: str) -> str:
    return hashlib.sha256(source.strip().encode()).hexdigest()


def walk(node, change: Callable[[str], str], inside: bool = False):
    if isinstance(node, dict):
        return {k: walk(v, change, k in FIELDS) for k, v in node.items()}
    if isinstance(node, list):
        return [walk(v, change, inside) for v in node]
    return change(node) if inside and isinstance(node, str) and node.strip() else node


def localize(data, lang: str):
    found: set[str] = set()
    walk(data, lambda s: (found.add(key(s)), s)[1])
    if not found:
        return data
    with SessionLocal() as db:
        have = dict(db.execute(select(Translation.source_hash, Translation.target).where(Translation.lang == lang, Translation.kind == "content", Translation.source_hash.in_(found))).all())
    return walk(data, lambda s: have.get(key(s)) or BUILT_IN[lang].get(s.strip(), s))


def in_language(db, source: str, lang: str) -> str:
    """One website text in the language of a member, for messages that the server writes itself."""
    if lang not in LANGS:
        return source
    row = db.get(Translation, (lang, key(source)))
    return (row.target if row else "") or BUILT_IN[lang].get(source.strip(), source)


class LocalizedRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()

        def finish(response: Response, lang: str) -> Response:
            body = json.dumps(localize(json.loads(response.body), lang), ensure_ascii=False).encode()
            return Response(body, response.status_code, media_type="application/json")

        async def handler(request: Request) -> Response:
            response = await original(request)
            lang = request.query_params.get("lang", "")
            if lang in LANGS and request.url.path.startswith("/api/site") and response.media_type == "application/json":
                return await run_in_threadpool(finish, response, lang)
            return response
        return handler
