"""Version 18: live room, work without internet, AI agents with approval, keys, API version 1 and signed messages."""
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select
from test_api import PW, SessionLocal, app, applicant, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_version_eighteen import rec
from test_version_fourteen import ok

from app.api.routes import agents as ag
from app.services import hooks

NOW = lambda h=0: (datetime.now(timezone.utc) + timedelta(hours=h)).isoformat()  # noqa: E731


def event(c, title="Rehearsal", h=48, **k):
    r = c.post("/api/admin/content/events", json={"kind": "rehearsal", "title": title, "starts_at": NOW(h), "status": "published", "audience": "members", **k})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_live_room():
    p, t = staff("maestro"), staff("treasurer")
    room = rec(p, "rehearsal", "room", "Small church", {"scene": "Church", "seats": 8}).json()["id"]
    s = rec(p, "rehearsal", "session", "Alleluia", {"bpm": 80, "about": "Breathing"}, parent_id=room, starts_at=NOW(-0.1), ends_at=NOW(1)).json()
    far = rec(p, "rehearsal", "session", "Next week", {}, starts_at=NOW(100), ends_at=NOW(101)).json()
    assert s["status"] == "approved" and t.get(f"/api/virtual/{far['id']}").status_code == 409 and t.get(f"/api/virtual/{room}").status_code == 404
    u = f"/api/virtual/{s['id']}"
    d = ok(t.get(u))
    assert d["scene"] == "Church" and d["seats"] == 8 and d["bpm"] == 80 and not d["lead"] and not d["songs"]
    ok(t.post(u + "/here"))
    assert len(ok(p.post(u + "/here"))["people"]) == 2
    body = {"bpm": 90, "playing": True, "voice": "Alto", "say": "Softly"}
    assert t.put(u + "/state", json=body).status_code == 403
    a = ok(p.put(u + "/state", json=body))
    assert a["state"]["from"] > a["now"] and [x["conductor"] for x in a["people"]].count(True) == 1
    b = ok(p.put(u + "/state", json={**body, "say": "Louder"}))
    assert b["state"]["from"] == a["state"]["from"]  # new words do not move the beat
    assert ok(t.post(u + "/here"))["state"]["say"] == "Louder" and ok(p.put(u + "/state", json={**body, "playing": False}))["state"]["from"] is None
    ok(t.post(u + "/leave"))
    assert len(ok(p.post(u + "/here"))["people"]) == 1
    ok(t.post(u + "/opinion", json={"stars": 5, "comment": "Good"}))
    assert staff("secretary").post(u + "/opinion", json={"stars": 5}).status_code == 409
    r = ok(p.get(u + "/people"))
    assert r["count"] == 2 and r["stars"] == 5 and r["comments"] == ["Good"] and ok(t.get(u + "/people"))["people"] == []
    assert ok(p.get("/api/centres/rehearsal"))["numbers"][0]["value"] == 1


def test_offline():
    p, t = staff("president"), staff("treasurer")
    e = event(p, "Offline rehearsal")
    b = ok(t.get("/api/offline/bundle"))
    mine = next(x for x in b["events"] if x["id"] == e)
    assert mine["reply"] is None and "sheets" in b and not b["sheets"]
    item = lambda kind, data, **k: {"id": str(uuid4()), "kind": kind, "made_at": NOW(), "data": data, **k}  # noqa: E731
    send = lambda c, *x: ok(c.post("/api/offline/sync", json={"items": list(x)}))["items"]  # noqa: E731
    a = item("reply", {"event_id": e, "answer": "yes"}, base=None)
    prac = item("practice", {"practised_on": datetime.now(timezone.utc).date().isoformat(), "minutes": 20})
    bad = item("practice", {"minutes": "x"})
    late = item("practice", {"practised_on": "2020-01-01", "minutes": 20})
    r = send(t, a, prac, bad, late)
    assert [x["status"] for x in r] == ["done", "done", "failed", "failed"] and "60 days" in r[3]["message"]
    assert [x["status"] for x in send(t, a, prac)] == ["done", "done"]
    with SessionLocal() as db:
        assert len(list(db.scalars(select(m.PracticeSession).where(m.PracticeSession.minutes == 20)))) == 1  # the same thing never counts twice
    assert send(p, a)[0]["status"] == "failed"  # the id of another person
    c = item("reply", {"event_id": e, "answer": "no"}, base=None)
    r = send(t, c)[0]
    assert r["status"] == "conflict" and r["server"] == "yes" and send(t, {**c, "force": True})[0]["status"] == "done"
    # attendance: the server is asked, and a newer mark of somebody else is not lost
    now_ = event(p, "Today", -1)
    sheet = next(x for x in ok(p.get("/api/offline/bundle"))["sheets"] if x["id"] == now_)
    one, two = sheet["people"][0]["id"], sheet["people"][1]["id"]
    ok(staff("secretary").put(f"/api/attendance/events/{now_}", json={"marks": [{"user_id": one, "status": "late"}]}))
    base = {x["id"]: x["status"] for x in sheet["people"]}
    x = item("attendance", {"event_id": now_, "marks": {one: "present", two: "present"}}, base=base)
    r = send(p, x)[0]
    assert r["status"] == "conflict" and [i["server"] for i in r["people"]] == ["late"]
    assert send(p, {**x, "force": True})[0]["status"] == "done" and send(t, item("attendance", {"event_id": now_, "marks": {one: "absent"}}, base=base))[0]["status"] == "failed"
    d = send(t, item("draft", {"centre": "green", "kind": "action", "title": "Plant ten trees", "data": {}}))
    assert d[0]["status"] == "done" and any(i["title"] == "Plant ten trees" and i["status"] == "draft" for i in ok(t.get("/api/centres/green"))["items"])
    assert len(ok(t.get("/api/offline/log"))) >= 5


def test_agents(monkeypatch):
    p, t, admin = staff("president"), staff("treasurer"), staff("admin")
    assert "strategy" not in {a["code"] for a in ok(t.get("/api/agents"))["agents"]} and len(ok(admin.get("/api/agents"))["agents"]) == 13
    r = p.post("/api/agents/ask", json={"agent": "rehearsal", "text": "Plan a rehearsal"})
    assert r.status_code == 201 and r.json()["status"] == "failed" and r.json()["error"]
    seen = {}

    def fake(db, user_id, name, messages):
        seen["s"] = messages[0]["content"]
        return {"provider": "x", "text": "Sure:\n" + json.dumps({"answer": "Here is a plan.", "actions": [
            {"type": "event", "data": {"title": "Evening rehearsal", "kind": "rehearsal", "day": "2027-05-01", "time": "18:30", "venue": "Domus Pacis"}}, {"type": "task", "data": {"title": "Print the scores", "due_on": None}},
            {"type": "delete_member", "data": {"title": "x"}}, {"type": "news", "data": {"title": "Not allowed here"}}, {"type": "task", "data": {}}]})}
    monkeypatch.setattr(ag, "ask", fake)
    x = p.post("/api/agents/ask", json={"agent": "rehearsal", "text": "Plan a rehearsal", "language": "rw"}).json()
    assert x["status"] == "waiting" and [a["type"] for a in x["actions"]] == ["event", "task"] and "Kinyarwanda" in seen["s"]
    u = f"/api/agents/tasks/{x['id']}"
    with SessionLocal() as db:
        assert not db.scalar(select(m.Event).where(m.Event.title == "Evening rehearsal"))  # nothing happens before a person says yes
    assert t.get(u).status_code == 404 and t.post(u + "/decide", json={"index": 0, "accept": True}).status_code == 404
    assert p.post(u + "/decide", json={"index": 0, "accept": True, "data": {"day": "nonsense"}}).status_code == 422
    y = ok(p.post(u + "/decide", json={"index": 0, "accept": True, "data": {"venue": "Huye", "status": "published"}}))
    assert y["actions"][0]["status"] == "done" and y["waiting"] == 1 and p.post(u + "/decide", json={"index": 0, "accept": True}).status_code == 409
    with SessionLocal() as db:
        e = db.scalar(select(m.Event).where(m.Event.title == "Evening rehearsal"))
        assert e.status == "draft" and e.venue == "Huye" and not db.scalar(select(m.Task).where(m.Task.title == "Print the scores"))
    assert ok(p.post(u + "/decide", json={"index": 1, "accept": False}))["status"] == "done"
    monkeypatch.setattr(ag, "ask", lambda *a: {"provider": "x", "text": "Only words, no JSON"})
    assert t.post("/api/agents/ask", json={"agent": "music", "text": "What is a fermata?"}).json()["answer"] == "Only words, no JSON"
    assert t.post("/api/agents/ask", json={"agent": "strategy", "text": "Goals"}).status_code == 403
    assert p.put("/api/agents/settings/music", json={"is_enabled": False, "daily_limit": 5}).status_code == 403
    ok(admin.put("/api/agents/settings/music", json={"is_enabled": False, "daily_limit": 5}))
    assert t.post("/api/agents/ask", json={"agent": "music", "text": "What is a fermata?"}).status_code == 409
    ok(admin.put("/api/agents/settings/music", json={"is_enabled": True, "daily_limit": 1}))
    assert t.post("/api/agents/ask", json={"agent": "music", "text": "What is a fermata?"}).status_code == 429


def test_every_agent_action_makes_a_draft():
    from app.ai.agents import ACTIONS, AGENTS, carry_out
    assert {a for x in AGENTS.values() for a in x["actions"]} == set(ACTIONS)
    with SessionLocal() as db:
        u = db.scalar(select(m.User).where(m.User.email == "president@choraleilluminatio.rw"))
        data = {"title": "Made by an agent", "day": "2027-01-02", "source": "Hello", "rw": "Muraho", "about": "Text", "category": "Song"}
        for k in ACTIONS:
            url, made = carry_out(db, u, k, data)
            assert url.startswith("/dashboard/") and made
        db.rollback()


def test_api_and_webhooks(monkeypatch):
    from fastapi.testclient import TestClient
    admin, p, t = staff("admin"), staff("president"), staff("treasurer")
    assert t.get("/api/connect").status_code == 403
    body = {"name": "Choir platform", "contact": "a@b.co", "purpose": "Show our concerts", "scopes": ["events", "requests"], "per_hour": 10}
    d = p.post("/api/connect/clients", json=body)
    assert d.status_code == 201, d.text
    c = d.json()["clients"][0]
    assert c["status"] == "waiting" and p.post(f"/api/connect/clients/{c['id']}", json={"action": "approve"}).status_code == 403
    d = ok(admin.post(f"/api/connect/clients/{c['id']}", json={"action": "approve"}))
    k = d["key"]
    assert k.startswith("cims_") and k not in admin.get("/api/connect").text
    with SessionLocal() as db:
        assert k not in str(db.scalar(select(m.ApiClient)).key_hash)
    out = TestClient(app)
    get = lambda path, key=k: out.get("/api/v1" + path, headers={"Authorization": f"Bearer {key}"})  # noqa: E731
    assert out.get("/api/v1").status_code == 200 and out.get("/api/v1/events").status_code == 401 and get("/events", "cims_wrong").status_code == 401
    event(p, "Secret practice")
    pub = event(p, "Open concert, with guests", audience="public")
    names = [e["title"] for e in ok(get("/events"))["items"]]
    assert "Open concert, with guests" in names and "Secret practice" not in names and get("/numbers").status_code == 403
    ask = {"choir": "Coro", "country": "Italy", "person": "Anna", "email": "anna@example.com", "message": "Sing together"}
    r = out.post("/api/v1/collaboration-requests", json=ask, headers={"Authorization": f"Bearer {k}"})
    assert r.status_code == 201 and out.post("/api/v1/collaboration-requests", json=ask).status_code == 403
    for _ in range(12):
        r = get("/events")
    assert r.status_code == 429
    ics = out.get("/api/v1/calendar.ics")
    assert ics.status_code == 200 and "SUMMARY:Open concert\\, with guests" in ics.text and "Secret" not in ics.text and all(len(x.encode()) <= 75 for x in ics.text.split("\r\n"))
    d = ok(admin.get("/api/connect"))
    assert d["numbers"]["calls"] >= 10 and d["numbers"]["failed"] >= 3 and any(x["status"] == 429 for x in d["failed"])
    k2 = ok(admin.post(f"/api/connect/clients/{c['id']}", json={"action": "new_key"}))["key"]
    assert get("/partners").status_code == 401 and get("/partners", k2).status_code == 403
    ok(admin.post(f"/api/connect/clients/{c['id']}", json={"action": "stop"}))
    assert get("/events", k2).status_code == 401
    # signed messages
    hook = {"name": "Website", "url": "https://hooks.example.com/cims", "events": ["event.published"]}
    assert admin.post("/api/connect/webhooks", json={**hook, "url": "https://127.0.0.1/x"}).json()["field"] == "url" and admin.post("/api/connect/webhooks", json={**hook, "url": "http://example.com"}).status_code == 422
    from app.ai import provider
    from app.api.routes import connect
    monkeypatch.setattr(connect, "check_base_url", lambda u: u)
    monkeypatch.setattr(provider, "check_base_url", lambda u: u)
    sent = []

    class Answer:
        status_code, is_success = 200, True
    monkeypatch.setattr(hooks.httpx, "post", lambda url, content, headers, **k: sent.append((url, content, headers)) or Answer())
    d = admin.post("/api/connect/webhooks", json=hook).json()
    secret, w = d["secret"], d["webhooks"][0]
    assert secret not in admin.get("/api/connect").text
    event(p, "Members only")
    e = event(p, "For everyone", audience="public")
    assert len(sent) == 1
    url, content, h = sent[0]
    assert json.loads(content)["data"]["id"] == e and h["X-CIMS-Signature"] == "v1=" + hmac.new(secret.encode(), h["X-CIMS-Timestamp"].encode() + b"." + content, hashlib.sha256).hexdigest()
    ok(admin.post(f"/api/connect/webhooks/{w['id']}", json={"action": "test"}))
    assert len(sent) == 2 and ok(admin.get("/api/connect"))["deliveries"][0]["status"] == "sent"
    Answer.is_success, Answer.status_code = False, 500
    d = ok(admin.post(f"/api/connect/webhooks/{w['id']}", json={"action": "test"}))
    assert d["deliveries"][0]["status"] == "failed"
    Answer.is_success, Answer.status_code = True, 200
    assert ok(admin.post(f"/api/connect/deliveries/{d['deliveries'][0]['id']}"))["deliveries"][0]["attempts"] == 2
    ok(admin.post(f"/api/connect/webhooks/{w['id']}", json={"action": "delete"}))
    assert pub


def test_dashboard_tells_the_admin_when_registration_is_closed():
    a, p = staff("admin"), staff("president")
    st = {k: v for k, v in ok(a.get("/api/admin/settings/system")).items() if k[0] != "_"}
    ok(a.put("/api/admin/settings/system", json={**st, "registration_open": False}))
    assert ok(a.get("/api/dashboard"))["registration_closed"] is True
    ok(p.get("/api/dashboard"))
    ok(a.put("/api/admin/settings/system", json={**st, "registration_open": True}))
    assert ok(a.get("/api/dashboard"))["registration_closed"] is False
