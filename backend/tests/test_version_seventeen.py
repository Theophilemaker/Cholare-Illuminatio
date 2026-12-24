"""Links of networks are made clean, and the pages without own pictures show the pictures of the banner."""
from test_api import PW, SessionLocal, app, applicant, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_version_fourteen import ok

from app.schemas import SocialLink, _clean_url


def test_links_are_clean():
    y = "https://www.youtube.com/redirect?event=channel_description&redir_token=" + "Q" * 250 + "&q=https%3A%2F%2Faudiomack.com%2Fchorale-illuminatio"
    assert _clean_url(y) == "https://audiomack.com/chorale-illuminatio" and SocialLink(title="Audiomack", url=y).url == "https://audiomack.com/chorale-illuminatio"
    assert _clean_url("https://www.tiktok.com/@choir?is_from_webapp=1&sender_device=pc") == "https://www.tiktok.com/@choir"
    for same in ("https://www.youtube.com/watch?v=abc&t=5", "https://facebook.com/profile.php?id=1000", "https://wa.me/250780000000", ""):
        assert _clean_url(same) == same


def test_banner_pictures():
    a = staff("admin")
    up = lambda t, c: ok(a.post("/api/admin/media", files={"file": ("a.png", png(), "image/png")}, data={"title": t, "category": c}))["id"]
    pic, logo = up("Choir", "hero"), up("Mark", "logo")
    s = ok(a.get("/api/admin/content/slides"))["items"][0]
    body = {k: s[k] for k in s if k not in ("id", "created_at", "updated_at", "image", "images")}
    ok(a.put(f"/api/admin/content/slides/{s['id']}", json={**body, "image_ids": [pic, logo]}))
    ids = [p["id"] for p in ok(client().get("/api/site"))["banner_pictures"]]
    assert pic in ids and logo not in ids
