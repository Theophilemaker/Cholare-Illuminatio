"""Voices and mixed families are two things. Social activities, corrections of attendance and themes."""
from test_api import SessionLocal, app, applicant, bd, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401

fams = {}


def fam(name, **k):
    f = staff("followup")
    if name not in fams:
        r = f.post("/api/admin/content/families", json={"name": name, "description": "A mixed family", **k})
        assert r.status_code == 201, r.text
        fams[name] = r.json()["id"]
    return fams[name]


def voices(c):
    return {x["name"]: x["id"] for x in c.get("/api/site/sections").json()}


def test_followup_makes_mixed_families_and_music_leads_the_voices():
    f, mu, b, s = staff("followup"), staff("maestro"), staff("bass"), staff("secretary")
    assert list(voices(b)) == ["Soprano", "Alto", "Tenor", "Bass"] and "Bass" not in str(b.get("/api/site/families").json())
    who = ids(s)
    A, B, T, S = (who[f"{n} Vocal Leader"] for n in ("Alto", "Bass", "Tenor", "Soprano"))
    for c in (mu, b, s, staff("tech")):
        assert c.post("/api/admin/content/families", json={"name": "Wrong"}).status_code == 403
    assert f.post("/api/admin/content/families", json={"name": "Same", "leader_id": A, "assistant_id": A}).status_code == 422
    one, two = fam("Family Shalom", leader_id=A), fam("Family Agape")
    assert "family_leader" in [r["code"] for r in staff("alto").get("/api/auth/me").json()["user"]["roles"]]  # the role comes with the office
    put = lambda c, g, *u, kind="family": c.post("/api/groups/place", json={"kind": kind, "group_id": g, "user_ids": list(u), "reason": "New year"})
    assert put(b, one, B).status_code == put(mu, one, B).status_code == put(s, one, B).status_code == 403
    assert put(f, one, A, B).status_code == 200 and put(f, two, B).status_code == 200
    u = b.get("/api/auth/me").json()["user"]
    assert u["section"]["name"] == "Bass" and u["family"]["name"] == "Family Agape"  # the voice does not change with the family
    mv = [x for x in f.get("/api/groups/moves").json() if x["name"] == "Bass Vocal Leader"]
    assert [(x["from_name"], x["to_name"], x["by"]) for x in mv] == [("Family Shalom", "Family Agape", "Member Follow-up"), ("", "Family Shalom", "Member Follow-up")]
    assert b.get("/api/groups/moves").status_code == 403 and put(mu, voices(mu)["Tenor"], B, kind="section").status_code == 200 and put(mu, voices(mu)["Bass"], B, kind="section").status_code == 200
    plan = f.get("/api/groups/suggest?everyone=true").json()
    assert all(x["user_id"] != A for x in plan)  # a leader stays with the own family
    left = {x["user_id"]: x["family_id"] for x in f.get("/api/groups/suggest").json()}
    assert {S, T} <= set(left) and set(left.values()) <= set(fams.values()) and mu.get("/api/groups/suggest").status_code == 403
    assert f.delete(f"/api/admin/content/families/{two}").status_code == 409


def test_a_leader_sees_and_writes_only_for_the_own_group():
    f, a, b, t = staff("followup"), staff("alto"), staff("bass"), staff("tenor")
    who, one, two = ids(staff("secretary")), fam("Family Shalom"), fam("Family Agape")
    B = who["Bass Vocal Leader"]
    f.post("/api/groups/place", json={"kind": "family", "group_id": one, "user_ids": [B]})
    mine = b.get("/api/groups/family/mine").json()
    assert mine["group"]["name"] == "Family Shalom" and not mine["can_lead"] and "attendance" not in mine["members"][0] and mine["voices"]["Bass"] == 1
    assert b.get(f"/api/groups/family/{two}").status_code == 404 and b.post("/api/groups/family/mine/posts", json={"title": "Hello"}).status_code == 403
    assert t.get("/api/groups/family/mine").json() == {"group": None}
    r = a.post("/api/groups/family/mine/posts", json={"title": "Visit on Sunday", "body": "We meet after Mass."})
    assert r.status_code == 201 and "Family Shalom: Visit on Sunday" in [n["title"] for n in b.get("/api/notifications").json()["items"]]
    p = r.json()["posts"][0]["id"]
    assert b.delete(f"/api/groups/family/mine/posts/{p}").status_code == 403 and f.delete(f"/api/groups/family/{one}/posts/{p}").status_code == 200
    assert a.post("/api/groups/family/mine/refer", json={"user_id": B, "note": "Looks tired"}).status_code == 201 and a.post("/api/groups/family/mine/refer", json={"user_id": who["Tenor Vocal Leader"], "note": "Not mine"}).status_code == 403
    assert "Please follow up: Bass Vocal Leader" in [n["title"] for n in f.get("/api/notifications").json()["items"]]
    rows = b.get("/api/music/progress").json()
    assert {x["section"] for x in rows} == {"Bass"} and staff("treasurer").get("/api/music/progress").status_code == 403


def test_social_activities_are_proposed_decided_and_finished():
    f, a, b, t, s = staff("followup"), staff("alto"), staff("bass"), staff("tenor"), staff("secretary")
    one, two = fam("Family Shalom"), fam("Family Agape")
    body = {"category": "Family gathering", "title": "Picnic by the lake", "starts_at": f"{day(3)}T10:00:00+02:00", "venue": "Kigali", "family_id": one}
    assert b.post("/api/social", json=body).status_code == s.get("/api/social").status_code == 403 and a.post("/api/social", json={**body, "family_id": two}).status_code == 422
    e = a.post("/api/social", json={**body, "status": "published"}).json()
    assert e["status"] == "proposed" and "Picnic by the lake" not in b.get("/api/member/events").text and "Picnic" not in s.get("/api/admin/content/events").text
    u = f"/api/social/{e['id']}"
    assert a.post(f"{u}/decide", json={"accept": True}).status_code == 403 and f.post(f"{u}/decide", json={"accept": False}).status_code == 422
    assert f.post(f"{u}/decide", json={"accept": True}).json()["status"] == "published" and f.post(f"{u}/decide", json={"accept": True}).status_code == 409
    assert "Picnic by the lake" in b.get("/api/member/events").text and "Picnic by the lake" not in t.get("/api/member/events").text
    assert "budget" not in b.get("/api/member/events").json()[0] and f.post(f"{u}/finish", json={"outcome": "Good day"}).status_code == 409
    # a private visit: only the office and the coordinator know about it
    v = f.post("/api/social", json={**body, "category": "Hospital visit", "title": "Visit to Jean", "starts_at": f"{day(-1)}T10:00:00+02:00", "family_id": None, "status": "private", "coordinator_id": ids(s)["Tenor Vocal Leader"]}).json()
    assert "Visit to Jean" in t.get("/api/social").text and "Picnic" not in t.get("/api/social").text
    for c in (a, b, s, staff("tech")):
        for p in ("/api/social", "/api/member/events", "/api/admin/content/events", "/api/admin/activity", "/api/search?q=Visit"):
            assert "Visit to Jean" not in c.get(p).text, p
    assert t.post(f"/api/social/{v['id']}/finish", json={"outcome": "He is better"}).json()["outcome"] == "He is better"


def test_attendance_follows_the_two_structures():
    f, a, b, s = staff("followup"), staff("alto"), staff("bass"), staff("secretary")
    who, one = ids(s), fam("Family Shalom")
    A, B = who["Alto Vocal Leader"], who["Bass Vocal Leader"]
    f.post("/api/groups/place", json={"kind": "family", "group_id": one, "user_ids": [A, B]})
    mk = lambda **k: s.post("/api/admin/content/events", json={"title": "Day", "kind": "rehearsal", "audience": "members", "status": "published", "starts_at": f"{day(-1)}T10:00:00+02:00", **k})
    everyone, family = mk().json()["id"], mk(family_id=one).json()["id"]
    assert mk(family_id=one, section_id=voices(s)["Alto"]).status_code == 422
    names = lambda c, e: {p["full_name"] for p in c.get(f"/api/attendance/events/{e}").json()["people"]}
    assert names(a, everyone) == {"Alto Vocal Leader"} and names(a, family) == {"Alto Vocal Leader", "Bass Vocal Leader"}  # Alto leads a voice and a family
    assert names(b, everyone) == {"Bass Vocal Leader"} and b.get(f"/api/attendance/events/{family}").status_code == 404
    assert f.put(f"/api/attendance/events/{everyone}", json={"marks": [{"user_id": B, "status": "absent"}]}).status_code == 200
    q = f"/api/member/events/{everyone}/correct"
    assert b.post(q, json={"wanted": "present", "note": "I stood at the back"}).status_code == 201 and a.post(q, json={"wanted": "present", "note": "No record"}).status_code == 409
    assert b.get("/api/attendance/requests").json() == [] and a.get("/api/attendance/requests").json() == []  # not the own request, not another voice
    x = f.get("/api/attendance/requests").json()[0]
    assert x["now"] == "absent" and f.post(f"/api/attendance/requests/{x['id']}", json={"accept": True}).json() == []
    assert next(e for e in b.get("/api/member/events?when=past").json() if e["id"] == everyone)["my_attendance"] == "present"
    st = staff("president").get("/api/dashboard/stats").json()
    assert len(st["months"]) == 6 and st["voices"][3] == {"name": "Bass", "count": 1} and any(x["voices"]["Alto"] == 1 for x in st["families"]) and b.get("/api/dashboard/stats").status_code == 403


def test_themes_and_the_personal_look():
    a, b, p = staff("tech"), staff("bass"), staff("president")
    site = b.get("/api/site").json()
    assert len(site["themes"]) == 10 and site["identity"]["default_theme"] == "navy-gold"
    look = {"theme": "ocean-breeze", "mode": "system", "contrast": "normal", "text": 112, "density": "compact", "sidebar": "closed", "motion": "reduced", "font": "readable", "gap": "wide", "links": "marked", "cursor": "large", "guide": "on", "colour": "grey"}
    assert b.get("/api/auth/me").json()["look"] is None and b.put("/api/me/look", json=look).status_code == 200 and staff("bass").get("/api/auth/me").json()["look"] == look
    assert b.put("/api/me/look", json={**look, "theme": "nothing"}).status_code == 422 and client().put("/api/me/look", json=look).status_code == 401
    assert b.get("/api/admin/themes").status_code == p.get("/api/admin/themes").status_code == 403
    t = {x["code"]: x for x in a.get("/api/admin/themes").json()["themes"]}
    assert t["ocean-breeze"]["people"] == 1
    base = {k: t["royal-purple"][k] for k in ("light", "dark")}
    assert a.post("/api/admin/themes", json={"name": "Bad", **base, "light": {**base["light"], "text": "#EEEEEE"}}).status_code == 422
    assert a.post("/api/admin/themes", json={"name": "Bad", **base, "light": {**base["light"], "text": "red;}body{display:none"}}).status_code == 422
    assert "jubilee" in [x["code"] for x in a.post("/api/admin/themes", json={"name": "Jubilee", **base}).json()["themes"]] and a.post("/api/admin/themes", json={"name": "jubilee", **base}).status_code == 409
    assert a.put("/api/admin/themes", json={"theme": "jubilee", "mode": "dark"}).status_code == 200 and b.get("/api/site").json()["identity"]["default_mode"] == "dark"
    assert a.delete("/api/admin/themes/jubilee").status_code == 409 and a.delete("/api/admin/themes/navy-gold").status_code == 409
    a.put("/api/admin/themes", json={"theme": "navy-gold", "mode": "light"})
    assert a.delete("/api/admin/themes/jubilee").status_code == 200
    off = {**{k: t["rose-elegance"][k] for k in ("name", "description", "category", "light", "dark")}, "is_active": False}
    assert a.put("/api/admin/themes/rose-elegance", json=off).status_code == 200 and "rose-elegance" not in [x["code"] for x in b.get("/api/site").json()["themes"]]
    a.put("/api/admin/themes/rose-elegance", json={**off, "is_active": True})
    assert b.delete("/api/me/look").status_code == 200
