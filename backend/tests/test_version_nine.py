"""Wishes, anniversaries, files, changed details, member card, public leaders, and Admin accounts that stay hidden."""
from datetime import datetime, timedelta, timezone

from test_api import SessionLocal, app, applicant, bd, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401
from sqlalchemy import delete, select

from app.services import automation as au

PDF = ("plan.pdf", b"%PDF-1.4 test", "application/pdf")


def row(db, c):
    return db.get(m.User, __import__("uuid").UUID(uid(c)))


def test_ready_birthday_wishes_only():
    b, a, t = staff("bass"), staff("alto"), staff("tenor")
    with SessionLocal() as db:
        today = bd.local_now(db).date()
        u = row(db, b)
        old = u.profile.date_of_birth, u.profile.birthday_visibility
        u.profile.date_of_birth, u.profile.birthday_visibility = today.replace(year=2000), "leadership"
        db.commit()
    url = f"/api/birthdays/{uid(b)}/wish"
    assert a.post(url, json={"wish": 1}).status_code == 404  # not shared with the choir
    with SessionLocal() as db:
        row(db, b).profile.birthday_visibility = "choir"
        db.commit()
    assert a.post(url, json={"wish": 1, "text": "hello"}).status_code == 201 and a.post(url, json={"wish": 2}).status_code == 409 and b.post(url, json={"wish": 2}).status_code == 404 and t.post(url, json={"wish": 99}).status_code == 422
    d = b.get("/api/birthdays").json()
    assert d["received"] == [{"text": d["wishes"][1], "by": "Alto Vocal Leader"}] and next(x for x in a.get("/api/birthdays").json()["items"] if x["id"] == uid(b))["wished"]
    with SessionLocal() as db:
        u = row(db, b)
        u.profile.date_of_birth, u.profile.birthday_visibility = old
        db.commit()


def test_anniversaries_respect_the_choice():
    b, a = staff("bass"), staff("alto")
    with SessionLocal() as db:
        today = bd.local_now(db).date()
        u = row(db, b)
        u.joined_on, u.profile.wedding_on = today.replace(year=today.year - 3) if (today.month, today.day) != (2, 29) else today.replace(year=today.year - 4), today.replace(year=2020)
        db.commit()
        au.anniversaries(db, {})
    titles = lambda c: [n["title"] for n in c.get("/api/notifications").json()["items"]]
    assert any(t.startswith("Years in the choir: ") for t in titles(b)) and "Happy wedding anniversary!" not in titles(b)
    with SessionLocal() as db:
        row(db, b).profile.wedding_greeting = "choir"
        db.commit()
        au.anniversaries(db, {}), au.anniversaries(db, {})
    assert titles(b).count("Happy wedding anniversary!") == 1 and titles(a).count("Wedding anniversary today: Bass Vocal Leader") == 1


def test_files_follow_the_rights_of_their_place():
    s, b, a, t = staff("secretary"), staff("bass"), staff("alto"), staff("treasurer")
    who = ids(s)
    mk = s.post("/api/meetings", json={"title": "Board", "starts_at": f"{day(1)}T10:00:00+02:00", "people_ids": [who["Bass Vocal Leader"]]}).json()["id"]
    up = lambda c, k, i, f=PDF: c.post(f"/api/files/{k}/{i}", files={"file": f})
    r = up(s, "meeting", mk)
    assert r.status_code == 201 and up(b, "meeting", mk).status_code == 403 and up(a, "meeting", mk).status_code == 404 and up(s, "meeting", mk, ("x.exe", b"MZ90", "application/pdf")).status_code == 422
    f = r.json()["items"][0]["id"]
    assert b.get(f"/api/attachments/{f}").content == PDF[1] and a.get(f"/api/attachments/{f}").status_code == 404 and client().get(f"/api/attachments/{f}").status_code == 401
    k = s.post("/api/tasks", json={"title": "Bring proof", "assignee_ids": [who["Bass Vocal Leader"]]}).json()["id"]
    g = up(b, "task", k).json()["items"][0]["id"]
    assert up(t, "task", k).status_code == 404 and a.delete(f"/api/attachments/{g}").status_code == 404 and b.delete(f"/api/attachments/{g}").json()["items"] == []
    e = s.post("/api/admin/content/events", json={"title": "Trip", "kind": "event", "audience": "members", "status": "draft", "starts_at": f"{day(3)}T10:00:00+02:00"}).json()["id"]
    h = up(s, "event", e).json()["items"][0]["id"]
    assert a.get(f"/api/attachments/{h}").status_code == 404  # still a draft
    s.delete(f"/api/admin/content/events/{e}")
    with SessionLocal() as db:
        assert not db.scalar(select(m.Attachment.id).where(m.Attachment.target_id == __import__("uuid").UUID(e)))


def test_a_leader_accepts_a_new_name():
    b, s, a = staff("bass"), staff("secretary"), staff("alto")
    p = b.get("/api/profile").json()
    body = {k: v for k, v in p.items() if k not in ("photo_id", "completion", "is_public", "changes")}
    r = b.put("/api/profile", json={**body, "full_name": "Jean Bosco", "address": "Kigali"}).json()
    assert r["asked"] == ["full_name"] and r["full_name"] == "Bass Vocal Leader" and b.get("/api/profile").json()["changes"] == {"full_name": "Jean Bosco"} and b.get("/api/profile").json()["address"] == "Kigali"
    assert a.get("/api/admin/changes").status_code == 403
    q = s.get("/api/admin/changes").json()[0]
    assert q["new"] == "Jean Bosco" and s.post(f"/api/admin/changes/{q['id']}", json={"accept": True}).json() == [] and b.get("/api/profile").json()["full_name"] == "Jean Bosco"
    b.put("/api/profile", json={**body, "full_name": "Bass Vocal Leader"})
    q = s.get("/api/admin/changes").json()[0]
    assert s.post(f"/api/admin/changes/{q['id']}", json={"accept": True}).status_code == 200


def test_member_card_and_check_in():
    b, a, s = staff("bass"), staff("alto"), staff("secretary")
    c1 = b.get("/api/card").json()
    with SessionLocal() as db:
        code = row(db, b).card_code
    at = lambda h: (datetime.now(timezone.utc) + timedelta(hours=h)).isoformat()
    mk = lambda h: s.post("/api/admin/content/events", json={"title": "Rehearsal now", "kind": "rehearsal", "audience": "members", "status": "published", "starts_at": at(h)}).json()["id"]
    now_, late, far = mk(0.5), mk(-1), mk(30)
    go = lambda c, e, x: c.post(f"/api/checkin/{e}", json={"code": x})
    r = go(s, now_, "CIMS:" + code).json()
    assert r["status"] == "present" and not r["again"] and r["came"] == 1 and go(s, now_, "CIMS:" + code).json()["again"] and go(s, late, "CIMS:" + code).json()["status"] == "late"
    assert go(s, far, "CIMS:" + code).status_code == 409 and go(s, now_, "CIMS:wrong").status_code == 404 and go(staff("treasurer"), now_, "CIMS:" + code).status_code == 403
    assert go(a, now_, "CIMS:" + code).status_code == 404 and go(b, late, "CIMS:" + code).json()["again"]  # each voice leader only for the own voice
    assert b.post("/api/card/renew").json()["qr"] != c1["qr"] and go(s, now_, "CIMS:" + code).status_code == 404 and code not in b.get("/api/my-data").text


def test_leaders_come_from_the_accounts():
    p, a, mu = staff("president"), staff("admin"), staff("maestro")
    names = lambda: [x["name"] for x in client().get("/api/site/leaders").json()]
    assert "President" not in names()  # nobody has written a real name yet
    edit = lambda c, who, name, role, **k: c.put(f"/api/admin/users/{uid(who)}", json={"full_name": name, "email": who.get('/api/auth/me').json()['user']['email'], "roles": [role, "member"], **k})
    assert edit(a, p, "Claire Uwera", "president").status_code == 200 and edit(p, mu, "Eric Mugisha", "maestro").status_code == 200
    second = p.post("/api/admin/users", json={"full_name": "Aline Second", "email": "maestro2@example.com", "roles": ["maestro"]})
    assert second.status_code == 201
    assert [n for n in names() if n in ("Claire Uwera", "Eric Mugisha", "Aline Second")] == ["Claire Uwera", "Aline Second", "Eric Mugisha"]
    pic = p.post("/api/profile/photo", files={"file": ("p.png", png(), "image/png")}).json()["photo_id"]
    other = staff("bass").post("/api/profile/photo", files={"file": ("p.png", png(), "image/png")}).json()["photo_id"]
    x = client().get("/api/site/leaders").json()[0]
    assert x["image"]["id"] == pic and "email" not in x and "phone" not in x and client().get(f"/api/media/{pic}/320").status_code == 200 and client().get(f"/api/media/{other}/320").status_code == 404
    b = staff("bass")
    assert edit(p, b, "Bosco Bass", "vocal_leader", public_leader="yes").status_code == 200 and "Bosco Bass" in names()
    assert edit(p, b, "Bass Vocal Leader", "vocal_leader").status_code == 200 and "Bass Vocal Leader" not in names()
    body = {k: v for k, v in p.get("/api/profile").json().items() if k not in ("photo_id", "completion", "is_public", "changes")}
    p.put("/api/profile", json={**body, "public_text": "Welcome to our choir", "public_photo": False})
    x = client().get("/api/site/leaders").json()[0]
    assert x["message"] == "Welcome to our choir" and x["image"] is None and client().get(f"/api/media/{pic}/320").status_code == 404
    edit(a, p, "President", "president"), edit(p, mu, "Maestro", "maestro")


def test_only_an_admin_sees_admin_accounts():
    p, a, f = staff("president"), staff("admin"), staff("followup")
    e = "admin@choraleilluminatio.rw"
    for u in ("/admin/members?q=admin", "/admin/members", "/groups/board", "/work/options", "/search?q=admin@", "/admin/reports/members.csv"):
        assert e not in p.get("/api" + u).text and uid(a) not in p.get("/api" + u).text, u
    assert e in a.get("/api/admin/members?q=admin").text and p.get(f"/api/admin/members/{uid(a)}").status_code == 404 and f.get(f"/api/admin/members/{uid(a)}").status_code == 404
    assert "admin" not in [r["code"] for r in p.get("/api/admin/roles").json()["roles"]] and "admin" in [r["code"] for r in a.get("/api/admin/roles").json()["roles"]]


def test_recommended_lessons_have_a_reason():
    t, b = staff("maestro"), staff("bass")
    v = {x["name"]: x["id"] for x in b.get("/api/site/sections").json()}
    mk = lambda title, **k: t.post("/api/music/resources", json={"kind": "lesson", "title": title, "topic": "theory", "is_published": True, "body": "Text", **k}).json()["id"]
    mine, alto = mk("Low notes", section_id=v["Bass"]), mk("High notes", section_id=v["Alto"])
    b.post("/api/music/goals", json={"title": "Better breathing", "target_on": None, "progress": 0})
    goal = mk("Breathing for singers")
    d = {x["id"]: x["why"] for x in b.get("/api/music/overview").json()["recommended"]}
    assert d.get(goal) == "Fits one of your goals" and alto not in d and len(d) <= 4 and (mine not in d or d[mine] == "For your voice")
    c = staff("alumni")
    assert c.get("/api/admin/content/alumni").status_code == 200 and c.get("/api/finance/entries").status_code == 403
