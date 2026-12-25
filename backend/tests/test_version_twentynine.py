"""Version 24.2: three developers, pictures in groups, the whole logo, and the short film of the homepage."""
import io

from PIL import Image, ImageDraw
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok

from app import models as m
from app.core.db import engine
from app.services.images import fit_logo


def up(c, name, **data):
    return c.post("/api/admin/media", files={"file": (f"{name}.png", png(), "image/png")}, data={"category": "event", **data})


def test_three_developers():
    a = staff("admin")
    f = ok(a.get("/api/admin/settings/footer"))
    f = {k: v for k, v in f.items() if not k.startswith("_")}
    ok(a.put("/api/admin/settings/footer", json={**f, "developer_name": "One", "developer2_name": "Two", "developer2_url": "two.example.com", "developer3_name": "Three", "developer3_url": "https://three.example.com"}))
    p = ok(client().get("/api/site"))["footer"]
    assert (p["developer_name"], p["developer2_name"], p["developer3_name"]) == ("One", "Two", "Three") and p["developer2_url"] == "https://two.example.com"
    assert a.put("/api/admin/settings/footer", json={**f, "developer3_url": "javascript:alert(1)"}).status_code == 422
    ok(a.put("/api/admin/settings/footer", json=f))


def test_pictures_in_groups():
    p, web = staff("president"), client()
    A = "/api/admin/albums"
    assert staff("alto").post(A, json={"title": "X"}).status_code == 403 and web.get(A).status_code == 401
    assert p.post(A, json={"title": ""}).status_code == 422
    mass = ok(p.post(A, json={"title": "Easter Mass", "happened_on": "2031-04-13", "place": "Huye", "description": "We sang at Easter.", "credit": "Ana"}))
    trip = ok(p.post(A, json={"title": "Journey to Kibeho", "happened_on": "2031-05-20"}))
    ids = [ok(up(p, f"IMG_{n}", album_id=mass["id"]))["id"] for n in range(3)]
    one = ok(up(p, "IMG_9", album_id=trip["id"]))
    assert one["title"] == "" and one["in_gallery"] and one["album"]["title"] == "Journey to Kibeho"
    assert up(p, "x", album_id="00000000-0000-0000-0000-000000000001").status_code == 404
    g = ok(p.get("/api/site/gallery"))
    assert [x["album"]["title"] for x in g[:2]] == ["Journey to Kibeho", "Easter Mass"]  # every event comes first with one picture
    assert next(x for x in g if x["id"] in ids)["album"]["count"] == 3
    # a picture that is already here comes into the group; its own words are not needed
    old = ok(up(p, "login1"))
    assert not old["in_gallery"]
    assert ok(p.post(f"{A}/{trip['id']}/pictures", json={"ids": [old["id"]]}))["added"] == 1
    body = {"title": "", "alt_text": "", "category": "event", "in_gallery": True}
    ok(p.put(f"/api/admin/media/{old['id']}", json={**body, "album_id": trip["id"]}))
    assert p.put(f"/api/admin/media/{old['id']}", json=body).status_code == 422
    assert len(ok(p.get(f"/api/admin/media?album={mass['id']}"))["items"]) == 3
    assert old["id"] not in {x["id"] for x in ok(p.get("/api/admin/media?album=none"))["items"]}
    ok(p.put(f"{A}/{mass['id']}", json={"title": "Mass of Easter", "place": "Huye"}))
    ok(p.delete(f"{A}/{mass['id']}"))
    x = next(x for x in ok(p.get("/api/site/gallery")) if x["id"] == ids[0])
    assert x["album"] is None and x["title"] == x["caption"] == "Mass of Easter" and x["place"] == "Huye"


def test_the_whole_logo():
    im = Image.new("RGB", (475, 400), "white")
    ImageDraw.Draw(im).ellipse((86, 50, 422, 386), fill=(255, 246, 208), outline=(110, 60, 30), width=8)
    b = io.BytesIO()
    im.save(b, "PNG")
    r = Image.open(io.BytesIO(fit_logo(b.getvalue())))
    assert abs(r.width - r.height) <= 3 and r.width >= 330
    assert r.getpixel((0, 0))[3] == 0 and r.getpixel((r.width // 2, 3))[:3] != (255, 255, 255) and r.getpixel((r.width // 2, r.height // 2))[3] == 255
    # letters on white stay on a white plate, a dark square stays as it is
    im = Image.new("RGB", (400, 200), "white")
    ImageDraw.Draw(im).line((100, 80, 300, 80, 300, 100, 110, 100), fill="black", width=5)
    b = io.BytesIO(); im.save(b, "PNG")
    r = Image.open(io.BytesIO(fit_logo(b.getvalue())))
    assert r.width > r.height * 4 and r.getpixel((r.width // 2, 2)) == (255, 255, 255, 255)
    b = io.BytesIO(); Image.new("RGB", (300, 300), "navy").save(b, "PNG")
    assert Image.open(io.BytesIO(fit_logo(b.getvalue()))).size == (300, 300)
    a = staff("admin")
    x = ok(up(a, "logo", category="logo"))
    r = client().get(f"/api/media/{x['id']}/logo")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png" and "public" in r.headers["cache-control"]


def test_short_film():
    p, web = staff("admin"), client()
    send = lambda c, d: c.post("/api/admin/film", files={"file": ("film.webm", d, "video/webm")})  # noqa: E731
    film = b"\x1aE\xdf\xa3" + b"0" * 5000
    assert not ok(web.get("/api/site"))["film"]["show"]  # nothing chosen, nothing shown
    assert send(staff("alto"), film).status_code == 403 and send(p, b"<html>" * 9).status_code == 422
    assert send(p, film + b"0" * 4 * 1024 * 1024).status_code == 413
    one = ok(send(p, film))["film_id"]
    s = ok(web.get("/api/site"))["film"]
    r = web.get(f"/api/film/{one}")
    assert s["show"] and s["film_id"] == one and r.content == film and r.headers["content-type"] == "video/webm"
    two = ok(send(p, film + b"1"))["film_id"]
    assert web.get(f"/api/film/{one}").status_code == 404
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(m.ShortFilm)) == 1
    v = {k: x for k, x in ok(p.get("/api/admin/settings/film")).items() if not k.startswith("_")}
    assert v["film_id"] == two
    assert p.put("/api/admin/settings/film", json={**v, "youtube_id": "hello"}).status_code == 422
    v = ok(p.put("/api/admin/settings/film", json={**v, "youtube_id": "https://youtu.be/dQw4w9WgXcQ"}))
    assert v["film_id"] is None and ok(web.get("/api/site"))["film"]["youtube_id"] == "dQw4w9WgXcQ"
    ok(p.put("/api/admin/settings/film", json={**v, "show": False}))
    assert not ok(web.get("/api/site"))["film"]["show"]
