import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .api.routes import (accountability, agents, ai, alumni, appearance, auth, automation, belonging, birthdays, care, centre, centres, certificates, community, connect, custom_forms, daily, developer, documents, elections, finance, followup, forms, groups, guestbook, handover, info, inventory, languages, messages, music, oauth, outward, planner, space, offline, papers, people, pictures, plans, polls, recognition, report_builder, reports, resources, rules, search, social, spaces, statements, studio, training,
                         site, travel, videos, virtual, work)
from .core.config import get_settings
from .core.db import engine
from .services import push  # noqa: F401  sends notifications after each saved change
from .services.table import EXCEL

cfg = get_settings()
log = logging.getLogger("cims")
app = FastAPI(title="CIMS API", version="1.0", docs_url=None if cfg.is_production else "/api/docs", redoc_url=None,
              openapi_url=None if cfg.is_production else "/api/openapi.json")


@app.middleware("http")
async def guard(request: Request, call_next):
    """Changes are accepted only from our own pages: other sites cannot set this header or our Origin (CSRF)."""
    # Version 1 of the API is for programs: they send a key and never a cookie, so another website cannot misuse a sign-in.
    program = request.scope["path"].startswith("/api/v1/") and request.headers.get("authorization", "").startswith("Bearer cims_") and "cookie" not in request.headers
    if request.method not in ("GET", "HEAD", "OPTIONS") and not program:
        origin = request.headers.get("origin")
        if request.headers.get("x-cims-request") != "1" or (origin and origin.rstrip("/") != cfg.app_url):
            return JSONResponse({"message": "This request did not come from the CIMS website."}, 403)
    path = request.scope["path"]
    excel = path.startswith("/api/") and path.endswith(".xlsx")  # every list that exists as CSV exists as an Excel file too
    if excel:
        request.scope["path"] = path[:-5] + ".csv"
        request.scope["raw_path"] = request.scope["path"].encode()
    mark = EXCEL.set(excel)
    try:
        response = await call_next(request)
    finally:
        EXCEL.reset(mark)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, exc: RequestValidationError):
    err = exc.errors()[0]
    loc = [str(x) for x in err["loc"] if x not in ("body", "query", "path")]
    field = loc[0] if loc else ""
    msg = {"missing": "This is required.", "string_too_short": "This is too short.", "string_too_long": "This is too long.",
           "string_pattern_mismatch": "Check the format.", "literal_error": "Please choose or accept this."}.get(err["type"], err["msg"].removeprefix("Value error, "))
    if "email address" in msg:
        msg = "Enter a valid email address."
    return JSONResponse({"field": field, "message": msg}, 422)


from starlette.exceptions import HTTPException as StarletteHTTPException  # noqa: E402


@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, exc: StarletteHTTPException):
    body = exc.detail if isinstance(exc.detail, dict) else {"message": exc.detail}
    return JSONResponse(body, exc.status_code)


@app.exception_handler(Exception)
async def crash(_: Request, exc: Exception):
    ref = uuid4().hex[:8]
    log.error("Unhandled error %s", ref, exc_info=exc)
    return JSONResponse({"message": f"Something went wrong on our side. Please try again. Reference: {ref}"}, 500)


@app.get("/api/health", tags=["System"])
def health():
    """Says what is wrong in plain words, without showing any address or password."""
    try:
        with engine.connect() as c:
            tables = c.execute(text("select to_regclass('public.users') is not null and to_regclass('public.restore_logs') is not null")).scalar()
    except Exception as e:
        log.error("Health check failed", exc_info=e)
        t = str(e).lower()
        why = ("Neon refused the password in DATABASE_URL. Copy the address again after the last password reset." if "password" in t
               else "The server name in DATABASE_URL cannot be found." if "resolve" in t or "translate host" in t
               else "The database in DATABASE_URL does not exist." if "does not exist" in t else "The database did not answer.")
        return JSONResponse({"status": "error", "message": why}, 503)
    if not tables:
        return JSONResponse({"status": "error", "message": "The database is connected but its tables are not up to date. Run: alembic upgrade head"}, 503)
    return {"status": "ok"}


for r in (auth.router, oauth.router, site.router, resources.router, people.router, forms.router, birthdays.router, ai.router, work.router, finance.router, music.router, languages.router, documents.router, recognition.router, care.router, polls.router, inventory.router, guestbook.router, alumni.router, certificates.router, handover.router, reports.router, automation.router, developer.router, videos.router, travel.router, custom_forms.router, search.router, followup.router, groups.router, social.router, appearance.router, daily.router, report_builder.router, messages.router, spaces.router, rules.router, statements.router, elections.router, studio.router, community.router, centre.router, centres.router, info.router, plans.router, virtual.router, offline.router, agents.router, connect.router, connect.api, papers.router, training.router, training.one, belonging.router, accountability.router, outward.router, planner.router, space.router, pictures.router):
    app.include_router(r, prefix="/api")
