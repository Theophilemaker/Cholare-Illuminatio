"""Version 18.1: background pictures without words, and photos of the gallery with their information."""
from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok


def pic(c, cat="hero"):
    return ok(c.post("/api/admin/media", files={"file": ("a.png", png(), "image/png")}, data={"title": "Choir", "category": cat}))["id"]


def test_background_pictures_change_and_words_stay():
    a, p = staff("admin"), staff("president")
    assert p.get("/api/admin/backgrounds").status_code == 403 and client().get("/api/admin/backgrounds").status_code == 401
    ids = [pic(a) for _ in range(3)]
    before, site = ok(client().get("/api/site/home"))["slides"][0], ok(client().get("/api/site"))
    for k in ("home", "login_page", "register_page"):
        r = ok(a.put(f"/api/admin/backgrounds/{k}", json={"ids": ids, "seconds": 3, "effect": "ripple"}))
        assert [x["id"] for x in r["items"]] == ids and r["seconds"] == 3 and r["effect"] == "ripple"
        for bad in ({"seconds": 2}, {"seconds": 6}, {"effect": "jump"}, {"ids": ids * 7}):
            assert a.put(f"/api/admin/backgrounds/{k}", json={"ids": ids, "seconds": 4, "effect": "mix", **bad}).status_code == 422
        assert p.put(f"/api/admin/backgrounds/{k}", json={"ids": [], "seconds": 4, "effect": "mix"}).status_code == 403
    after, now = ok(client().get("/api/site/home"))["slides"], ok(client().get("/api/site"))
    assert len(after) == 1 and [x["id"] for x in after[0]["images"]] == ids and all(after[0][k] == before[k] for k in ("title", "caption", "subtitle", "eyebrow"))
    assert now["home"]["slide_seconds"] == 3 and now["login_page"]["title"] == site["login_page"]["title"] and [x["id"] for x in now["register_page"]["images"]] == ids
    ok(a.put("/api/admin/backgrounds/home", json={"ids": [], "seconds": 5, "effect": "mix"}))
    assert ok(client().get("/api/site/home"))["slides"][0]["images"] == []
    assert a.put("/api/admin/backgrounds/system", json={"ids": [], "seconds": 5, "effect": "mix"}).status_code == 404


def test_old_times_become_five_seconds():
    from app.schemas import Home, LoginPage
    assert Home(slide_seconds=7, transition="zoom").model_dump(include={"slide_seconds", "transition"}) == {"slide_seconds": 5, "transition": "mix"} and LoginPage(seconds=30).seconds == 5


def test_gallery_photo_needs_its_information():
    a = staff("admin")
    i = pic(a, "event")
    body = {"title": "Easter Mass", "alt_text": "The choir in church", "caption": "", "category": "event", "in_gallery": True, "taken_on": ""}
    r = a.put(f"/api/admin/media/{i}", json=body)
    assert r.status_code == 422 and "caption" in r.text
    ok(a.put(f"/api/admin/media/{i}", json={**body, "caption": "Easter 2026", "description": "We sang at the Easter Vigil.", "taken_on": "2026-04-04", "place": "Huye", "credit": "Paterne"}))
    x = next(x for x in ok(a.get("/api/site/gallery")) if x["id"] == i)
    assert x["description"].startswith("We sang") and x["taken_on"] == "2026-04-04" and x["place"] == "Huye" and x["credit"] == "Paterne"
