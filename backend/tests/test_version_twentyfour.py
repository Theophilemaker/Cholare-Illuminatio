"""Version 21: Family Day, legacy, community service, welcome of new members and recognition."""
from datetime import timedelta

from sqlalchemy import select
from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok
from test_version_twentythree import app_db, uid
from test_version_twentytwo import rec

from app import models as m
from app.api.routes.belonging import mix
from app.core.deps import now


def test_family_day_with_mixed_teams():
    p, t, voices = staff("president"), staff("treasurer"), [staff(x) for x in ("soprano", "alto", "tenor", "bass")]
    e = ok(p.post("/api/admin/content/events", json={"title": "Family Day 2027", "kind": "event", "starts_at": (now() + timedelta(days=30)).isoformat(), "status": "published", "audience": "members"}))["id"]
    assert rec(p, "familyday", "day", "Our day", {"about": "Together"}).status_code == 422 and rec(t, "familyday", "day", "Mine", {"about": "x"}, event_id=e).status_code == 403
    d = ok(rec(p, "familyday", "day", "Our day", {"about": "Together", "budget": 100000, "tasks": [{"label": "Food", "done": True}, {"label": "Place", "done": False}]}, event_id=e))
    g = ok(rec(t, "familyday", "game", "Sack race", {"type": "Game", "about": "Run"}, parent_id=d["id"]))
    assert g["status"] == "waiting"
    url = f"/api/belonging/family-day/{d['id']}"
    assert p.post(url + "/teams", json={"count": 2}).status_code == 409  # nobody has answered
    for v in [*voices, t, p]:
        ok(v.put(f"/api/member/events/{e}/reply", json={"answer": "yes"}))
    assert t.post(url + "/teams", json={"count": 2}).status_code == 403
    ok(p.post(url + "/teams", json={"count": 2}))
    x = ok(t.get("/api/centres/familyday"))["panel"]["day"]
    assert x["yes"] == 6 and x["teams"] == 2 and x["progress"] == 50 and x["money"] is None and {v["name"]: v["yes"] for v in x["voices"]}["Tenor"] >= 1
    assert "100000" not in str(ok(t.get("/api/centres/familyday"))) and ok(p.get("/api/centres/familyday"))["panel"]["day"]["asked"] == 1
    assert p.post(url + "/invite").status_code == 409  # only for members


def test_mixing_is_fair():
    class U:
        def __init__(self, s, f, n):
            self.section_id, self.family_id, self.full_name = s, f, n
    for n, k in ((24, 4), (23, 5), (9, 3)):
        teams = mix([U("SATB"[i % 4], i % 3, f"P{i:02d}") for i in range(n)], k)
        assert sum(map(len, teams)) == n and max(map(len, teams)) - min(map(len, teams)) <= 2
        for v in "SATB":
            c = [sum(u.section_id == v for u in t) for t in teams]
            assert max(c) - min(c) <= 1


def test_legacy_is_public_only_with_consent():
    p, t = staff("president"), staff("tenor")
    a = ok(rec(p, "legacy", "moment", "First concert abroad", {"type": "Memory", "about": "We sang in Uganda", "source": "Programme", "consent": "Not yet"}, send=False))
    url = f"/api/centres/legacy/records/{a['id']}"
    ok(p.post(url + "/status", json={"status": "approved"}))
    assert p.post(url + "/status", json={"status": "approved", "is_public": True}).status_code == 409
    ok(p.put(url, json={"kind": "moment", "title": "First concert abroad", "data": {**a["data"], "consent": "Yes"}}))
    ok(p.post(url + "/status", json={"status": "approved", "is_public": True}))
    seen = ok(client().get("/api/site/centres/legacy"))
    assert "Uganda" in str(seen) and "consent" not in seen["items"][0]["data"]
    ok(p.put(url, json={"kind": "moment", "title": "First concert abroad", "data": {**a["data"], "consent": "No"}}))
    assert "Uganda" not in client().get("/api/site/centres/legacy").text
    d = ok(t.get("/api/centres/legacy"))
    assert d["panel"]["waiting"] is None and len(d["numbers"]) == 6


def test_welcome_path_of_a_new_member():
    p, f, a, t = staff("president"), staff("followup"), staff("alto"), staff("tenor")
    tid, aid = uid(t), uid(a)
    with app_db() as db:
        old = {u.id: u.joined_on for u in db.scalars(select(m.User))}
        for u in db.scalars(select(m.User)):
            u.joined_on = now().date() - timedelta(days=10 if str(u.id) == str(tid) else 900)
        db.commit()
    try:
        d = ok(f.get("/api/belonging"))
        assert [x["id"] for x in d["new"]] == [tid] and d["follow"]["open"] >= 0
        assert ok(a.get("/api/belonging"))["new"] == [] and a.put(f"/api/belonging/{tid}", json={"companion_id": aid}).status_code == 404
        with app_db() as db:
            from app.services.automation import welcome
            assert welcome(db, {"days": 7})["notices"] >= 1 and welcome(db, {"days": 7})["notices"] == 0
        assert f.put(f"/api/belonging/{tid}", json={"companion_id": tid}).status_code == 422
        ok(f.put(f"/api/belonging/{tid}", json={"companion_id": aid}))
        mine = ok(a.get("/api/belonging"))
        assert mine["with_me"][0]["id"] == tid and "welfare" not in mine and "follow" not in mine
        before = mine["with_me"][0]["progress"]
        assert ok(a.post(f"/api/belonging/{tid}/step", json={"code": "met", "done": True}))["with_me"][0]["progress"] > before
        assert a.post(f"/api/belonging/{tid}/step", json={"code": "voice", "done": True}).status_code == 422 and staff("bass").post(f"/api/belonging/{tid}/step", json={"code": "met", "done": False}).status_code == 404
        assert ok(t.get("/api/belonging"))["me"]["companion"] and t.post(f"/api/belonging/{tid}/finish").status_code == 404
        assert ok(f.post(f"/api/belonging/{tid}/finish"))["new"] == [] and ok(t.get("/api/belonging"))["me"] is None
        assert "welfare" in ok(p.get("/api/belonging"))
        with app_db() as db:
            for u in db.scalars(select(m.User)):
                u.joined_on = now().date()
            db.commit()
        assert len(ok(f.get("/api/belonging"))["new"]) > 3 and a.post("/api/belonging/all-known").status_code == 403
        assert ok(f.post("/api/belonging/all-known"))["new"] == []
    finally:
        with app_db() as db:
            for u in db.scalars(select(m.User)):
                u.joined_on = old[u.id]
            db.commit()


def test_service_project_steps_report_and_consent():
    p, t, s, b = staff("president"), staff("tenor"), staff("secretary"), staff("bass")
    r = ok(t.post("/api/outreach", json={"title": "Visit the children's ward", "goal": "Sing and bring books", "target": "Children in the hospital", "resources": "20 books", "helpers": 6, "budget": 50000, "steps": [{"label": "Call the hospital"}, {"label": "Collect books"}]}))
    pid = next(x["id"] for x in r["items"] if x["title"].startswith("Visit the children"))
    ok(p.post(f"/api/outreach/{pid}/decide", json={"accept": True}))
    tick = {"index": 0, "label": "Call the hospital", "done": True}
    assert b.post(f"/api/outreach/{pid}/tick", json=tick).status_code == 403
    ok(b.post(f"/api/outreach/{pid}/join", json={"join": True}))
    x = next(x for x in ok(b.post(f"/api/outreach/{pid}/tick", json=tick))["items"] if x["id"] == pid)
    assert x["steps"][0]["done"] and "money" not in x and b.post(f"/api/outreach/{pid}/tick", json={**tick, "label": "Other"}).status_code == 409
    img = ok(p.post("/api/admin/media", files={"file": ("a.png", png(), "image/png")}, data={"category": "event", "alt_text": "x"}))["id"]
    end = {"helped": 30, "outcome": "We sang ten songs together.", "image_id": img, "is_public": True}
    assert p.post(f"/api/outreach/{pid}/finish", json=end).status_code == 422
    ok(p.post(f"/api/outreach/{pid}/finish", json={**end, "photo_consent": True, "hours": {uid(b): 6}}))
    for c in (s, b):
        f = c.get(f"/api/outreach/{pid}/pdf?lang=rw")
        assert f.status_code == 200 and f.content[:5] == b"%PDF-"
    assert ok(b.get("/api/outreach"))["totals"]["helped"] >= 30
    ideas = ok(p.get("/api/recognition/ideas"))
    assert any(i["kind"] == "hours" and i["a"] == 6 for i in ideas)


def test_recognition_numbers_and_milestones():
    p, t = staff("president"), staff("tenor")
    d, own = ok(p.get("/api/recognition")), ok(t.get("/api/recognition"))
    assert {"teamwork", "alumni", "training"} <= {k["code"] for k in d["kinds"]} and own["numbers"]["waiting"] is None and own["coming"] == []
    assert {x["kind"] for x in own["milestones"]} == {"years", "attendance", "lessons", "quizzes", "courses", "hours"}
