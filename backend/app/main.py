import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .api.routes import ai, auth, birthdays, finance, forms, oauth, people, resources, site, work
from .core.config import get_settings
from .core.db import engine

cfg = get_settings()
log = logging.getLogger("cims")
app = FastAPI(title="CIMS API", version="1.0", docs_url=None if cfg.is_production else "/api/docs", redoc_url=None,
              openapi_url=None if cfg.is_production else "/api/openapi.json")


@app.middleware("http")
async def guard(request: Request, call_next):
    """Changes are accepted only from our own pages: other sites cannot set this header or our Origin (CSRF)."""
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if request.headers.get("x-cims-request") != "1" or (origin and origin.rstrip("/") != cfg.app_url):
            return JSONResponse({"message": "This request did not come from the CIMS website."}, 403)
    response = await call_next(request)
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
    with engine.connect() as c:
        c.execute(text("select 1"))
    return {"status": "ok"}


for r in (auth.router, oauth.router, site.router, resources.router, people.router, forms.router, birthdays.router, ai.router, work.router, finance.router):
    app.include_router(r, prefix="/api")
