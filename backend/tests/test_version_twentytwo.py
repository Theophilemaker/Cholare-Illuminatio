"""Version 19: official documents, brand, uniform, governance, strategic pillars and the knowledge centre."""
from datetime import timedelta

from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok

from app.core.deps import now

P, C = "/api/papers", "/api/centres"


def rec(c, centre, kind, title, data=None, **k):
    return c.post(f"{C}/{centre}/records", json={"kind": kind, "title": title, "data": data or {}, **k})


def save(c, d, **k):
    parts = [{"title": s["title"], "body": s["body"], "auto": s["auto"]} for s in d["sections"]]
    return c.put(f"{P}/{d['code']}", json={"title": d["title"], "about": d["about"], "sections": parts, "version": d["version"], **k})


def test_official_document_needs_two_leaders_and_no_open_points():
    s, p, t = staff("secretary"), staff("president"), staff("treasurer")
    all_ = ok(s.get(P))["items"]
    assert [x["code"] for x in all_] == ["profile", "strategy", "constitution", "music", "conduct"] and all(x["open"] > 0 for x in all_)
    # nobody else sees a draft, and visitors see nothing
    assert ok(t.get(P))["items"] == [] and t.get(f"{P}/music").status_code == 404 and t.get(f"{P}/music/pdf").status_code == 404 and client().get("/api/site/papers/music").status_code == 404
    d = ok(s.get(f"{P}/music"))
    r = s.post(f"{P}/music", json={"action": "submit"})
    assert r.status_code == 409 and "Open points" in r.text
    d["sections"] = [{"title": "Identity", "body": "We **sing** sacred music.\n\n- With faith\n1. Listen\n[Read more](https://example.com) <script>", "auto": ""}, {"title": "Motto", "body": "", "auto": "motto"}]
    new = ok(save(s, d))
    assert new["open"] == 0 and save(s, d).status_code == 409  # somebody else changed it in the meantime
    assert t.put(f"{P}/music", json={"title": "abc", "sections": [{"title": "ab"}], "version": 1}).status_code == 403
    ok(s.post(f"{P}/music", json={"action": "submit"}))
    assert save(s, new).status_code == 409 and s.post(f"{P}/music", json={"action": "approve"}).status_code == 403
    assert p.post(f"{P}/music", json={"action": "return"}).status_code == 422
    e = ok(p.post(f"{P}/music", json={"action": "approve"}))
    assert e["number"] == 1 and "Cantabo Domino" in e["edition"]["sections"][1]["facts"]
    # the own document cannot be approved by the same person
    ok(p.put(f"{P}/conduct", json={"title": "Conduct", "sections": [{"title": "Respect", "body": "Be kind."}], "version": 1}))
    ok(p.post(f"{P}/conduct", json={"action": "submit"}))
    assert p.post(f"{P}/conduct", json={"action": "approve"}).status_code == 403
    # members read the edition, also in the knowledge centre; a new draft stays inside
    assert [x["code"] for x in ok(t.get(P))["items"]] == ["music"]
    f = t.get(f"{P}/music/pdf")
    assert f.status_code == 200 and f.content[:5] == b"%PDF-" and t.get(f"{P}/music/pdf?draft=1").status_code == 403
    doc = next(x for x in ok(t.get("/api/documents?tag=official"))["items"] if x["category"] == "policy")
    assert t.get(f"/api/documents/files/{doc['current']['id']}").content[:5] == b"%PDF-"
    ok(save(s, {**e, "sections": [{"title": "Secret plan", "body": "Not yet", "auto": ""}]}))
    m = ok(t.get(f"{P}/music"))
    assert "sections" not in m and m["edition"]["sections"][0]["title"] == "Identity"
    # visitors, only after a leader shows it
    assert client().get("/api/site/papers/music").status_code == 404 and s.post(f"{P}/music", json={"action": "show"}).status_code in (200, 403)
    ok(p.post(f"{P}/music", json={"action": "show"}))
    v = ok(client().get("/api/site/papers/music"))
    assert v["sections"][0]["title"] == "Identity" and client().get("/api/site/papers/music/pdf").content[:5] == b"%PDF-"
    ok(p.post(f"{P}/music", json={"action": "hide"}))
    assert client().get("/api/site/papers/music/pdf").status_code == 404


def test_brand_governance_and_uniform():
    a, p, s, t = staff("admin"), staff("president"), staff("secretary"), staff("treasurer")
    # everybody may send a template, but the brand leaders decide
    x = ok(rec(t, "brand", "asset", "Poster of Easter", {"type": "Event poster", "rights": "Free to share"}, send=True))
    assert x["status"] == "waiting" and s.post(f"{C}/brand/records/{x['id']}/status", json={"status": "approved"}).status_code == 404
    ok(p.post(f"{C}/brand/records/{x['id']}/status", json={"status": "approved"}))
    b = ok(s.get(f"{C}/brand"))
    assert b["items"][0]["title"] == "Poster of Easter" and b["panel"]["colours"][0][1].startswith("#") and not b["lead"]
    # a declaration of interests is private
    d = ok(rec(t, "governance", "interest", "Shop of my brother", {"about": "Uniforms"}))
    assert d["status"] == "waiting" and staff("maestro").get(f"{C}/governance/records/{d['id']}").status_code == 404 and p.get(f"{C}/governance/records/{d['id']}").status_code == 200
    assert rec(t, "governance", "policy", "My rule", {"type": "Money", "about": "x"}).status_code == 403
    ok(rec(s, "governance", "policy", "Money", {"type": "Money", "about": "Two people sign."}, ends_at=(now() + timedelta(days=10)).isoformat()))
    g = ok(t.get(f"{C}/governance"))
    assert any(o["name"] for o in g["panel"]["offices"]) and next(n for n in g["numbers"] if n["label"] == "Rules to check again")["value"] == 1 and "Shop" not in str(ok(staff("maestro").get(f"{C}/governance")))
    # the dress for an activity reaches the members
    e = ok(a.post("/api/admin/content/events", json={"title": "Easter Mass", "kind": "mass", "starts_at": (now() + timedelta(days=5)).isoformat(), "status": "published", "audience": "public"}))
    assert [y["title"] for y in ok(p.get(f"{C}/uniform"))["panel"]["undressed"]].count("Easter Mass") == 1
    dress = ok(rec(p, "uniform", "dress", "White robe", {"type": "Holy Mass", "parts": [["Robe", "White", "Choir"]]}))
    assert rec(p, "uniform", "instruction", "Easter", parent_id=dress["id"]).status_code == 422
    ok(rec(p, "uniform", "instruction", "Easter", {"about": "At 14:00"}, parent_id=dress["id"], event_id=e["id"]))
    assert ok(p.get(f"{C}/uniform"))["panel"]["undressed"] == [] or all(y["title"] != "Easter Mass" for y in ok(p.get(f"{C}/uniform"))["panel"]["undressed"])
    assert "What to wear: Easter Mass" in str(ok(t.get("/api/notifications")))


def test_ten_pillars_risks_and_reminders():
    p, t = staff("president"), staff("treasurer")
    g = ok(rec(p, "strategy", "goal", "Pray together", {"area": "Spiritual growth", "about": "x", "budget": 5000, "steps": [{"label": "a", "done": True}, {"label": "b", "done": False}]}, ends_at=(now() + timedelta(days=20)).isoformat()))
    ok(rec(p, "strategy", "risk", "No bus", {"chance": "High", "harm": "High"}, parent_id=g["id"], ends_at=(now() + timedelta(days=5)).isoformat()))
    d, m = ok(p.get(f"{C}/strategy")), ok(t.get(f"{C}/strategy"))
    assert len(d["panel"]["areas"]) == 10 and next(x for x in d["panel"]["areas"] if x["name"] == "Spiritual growth")["progress"] == 50 and d["panel"]["risks"][0]["title"] == "No bus" and d["panel"]["money"] == 5000
    assert m["panel"]["risks"] is None and m["panel"]["money"] is None and "5000" not in str(m["items"]) and "No bus" not in str(m)
    from app.core.db import SessionLocal
    from app.services.automation import run_one
    with SessionLocal() as db:
        assert run_one(db, "institution_dates", "test")
        assert run_one(db, "institution_dates", "test", force=True)
    assert str(ok(p.get("/api/notifications"))).count("To check again: No bus") == 1


def test_pillars_of_the_website_and_tags():
    a, s, p = staff("admin"), staff("secretary"), staff("president")
    h = ok(client().get("/api/site"))["home"]
    assert [x["title"] for x in h["pillars"]] == ["Faith", "Excellence", "Unity", "Service", "Legacy and innovation"]
    v = {k: x for k, x in ok(a.get("/api/admin/settings/home")).items() if k[0] != "_"}
    ok(a.put("/api/admin/settings/home", json={**v, "pillars": [{"icon": "globe", "title": "World", "text": "x"}]}))
    assert ok(client().get("/api/site"))["home"]["pillars"][0]["title"] == "World"
    ok(a.put("/api/admin/settings/home", json=v))
    d = ok(s.post("/api/documents", json={"title": "Rules of the bus", "category": "policy", "audience": "members", "tags": ["Travel", "travel ", "Bus"]}))
    assert d["tags"] == ["travel", "bus"] and [x["title"] for x in ok(p.get("/api/documents?tag=travel"))["items"]] == ["Rules of the bus"] and "numbers" in ok(p.get("/api/documents"))
