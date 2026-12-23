"""The whole upload path with pictures kept in PostgreSQL."""
from test_api import app, client, database, fresh_limits, png, staff  # noqa: F401

from app.api.routes import site
from app.services import storage


def test_pictures_in_the_database(monkeypatch):
    monkeypatch.setattr(site, "get_storage", lambda name=None: storage.get_storage(name or "database"))
    pic = staff("admin").post("/api/admin/media", files={"file": ("p.png", png(), "image/png")}).json()
    r = client().get(f"/api/media/{pic['id']}/640")
    assert r.status_code == 200 and r.headers["content-type"] == "image/webp"
    s = storage.get_storage("database")
    s.put("media/zz/1.webp", b"a", "image/webp")
    s.put("media/zz2/1.webp", b"b", "image/webp")
    s.delete_folder("media/zz")
    assert s.get("media/zz/1.webp") is None and s.get("media/zz2/1.webp") == b"b"


def test_visitor_address_needs_the_secret(monkeypatch):
    from types import SimpleNamespace

    from app.core import deps
    monkeypatch.setattr(deps, "get_settings", lambda: SimpleNamespace(proxy_secret="right-secret-value"))
    ask = lambda s: deps.client_ip(SimpleNamespace(headers={"x-cims-proxy": s, "x-cims-client-ip": "9.9.9.9", "x-forwarded-for": "1.1.1.1"}, client=None))
    assert ask("right-secret-value") == "9.9.9.9" and ask("wrong") == "1.1.1.1" and ask("") == "1.1.1.1"
