"""Entry point. If a setting is wrong, the server still answers and names the setting, instead of only crashing."""
import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import ValidationError

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

try:
    from .application import app as cims
except Exception as exc:  # setup problems only; errors in requests are handled in application.py
    # Values are never shown or logged here, because they can contain passwords.
    if isinstance(exc, ValidationError):
        problem = "; ".join(f"{str(e['loc'][0]).upper() + ': ' if e['loc'] else ''}{e['msg'].removeprefix('Value error, ')}" for e in exc.errors())
    else:
        problem = f"The server could not start ({type(exc).__name__}). Check DATABASE_URL first."
    logging.getLogger("cims").error("CIMS cannot start. %s", problem)

    @app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
    def not_ready(path: str):
        return JSONResponse({"status": "error", "message": problem}, 503)
else:
    app = cims
