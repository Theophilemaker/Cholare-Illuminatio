"""Version 17: member information with a link, papers with photos, plans, passport, forecast, organisation and the centres."""
import io
import json
import zipfile
from datetime import date, datetime, timedelta, timezone

from pypdf import PdfReader
from test_api import PW, SessionLocal, app, applicant, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_version_fourteen import ok

from app.api.routes import plans as pl


def words(r):
    assert r.status_code == 200, r.text
    return " ".join(p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages)


def start(p, **k):
    return ok(p.post("/api/member-info", json={"title": "Member information 2027", "note": "Please complete it.", "needed": ["full_name", "phone", "photo"], **k}))["rounds"][0]


def test_member_information():
    p, s = staff("president"), staff("secretary")
    r = start(p, must=True, banner=True)
    t = r["link"].rsplit("/", 1)[1]
    assert staff("treasurer").get("/api/member-info").status_code == 403 and client().get("/api/member-info/files/members.pdf").status_code == 401
    news = [n for n in ok(client().get("/api/site/news"))["items"] if n["title"] == "Member information 2027"] if isinstance(ok(client().get("/api/site/news")), dict) else [n for n in ok(client().get("/api/site/news")) if n["title"] == "Member information 2027"]
    assert news and news[0]["link_url"] == f"/info/{t}" and ok(client().get("/api/site"))["home"]["notice_url"] == f"/info/{t}"
    # a member
    assert s.get("/api/auth/me").json()["user"]["info_due"]["must"] is False and staff("treasurer").get("/api/auth/me").json()["user"]["info_due"]["must"] is True
    f = ok(s.get(f"/api/info/{t}"))
    assert f["member"]["email"].startswith("secretary") and f["member"]["done_at"] is None
    v = {**f["member"]["values"], "phone": "+250788111222", "address": "Huye, Ngoma", "date_of_birth": "1995-05-05"}
    assert s.post(f"/api/info/{t}", json={"values": v}).json()["field"] == "photo"
    ok(s.post("/api/profile/photo", files={"file": ("a.png", png(), "image/png")}))
    assert s.post(f"/api/info/{t}", json={"values": {**v, "phone": "abc"}}).json()["field"] == "phone"
    ok(s.post(f"/api/info/{t}", json={"values": v}))
    assert s.get("/api/auth/me").json()["user"]["info_due"] is None
    # a singer without an account
    g = client()
    assert g.post(f"/api/info/{t}", json={"values": v}).status_code == 401
    body = {"full_name": "Mutoni Grâce", "email": "Mutoni@example.com", "voice": "Alto", "joined_year": 2020, "values": {"phone": "+250788333444", "address": "Kigali"}, "consent": True}
    assert g.post(f"/api/info/{t}/guest", data={"data": json.dumps(body)}).json()["field"] == "photo"
    pic = {"photo": ("a.png", png(), "image/png")}
    assert g.post(f"/api/info/{t}/guest", data={"data": json.dumps({**body, "email": "x"})}, files=pic).json()["field"] == "email"
    assert g.post(f"/api/info/{t}/guest", data={"data": json.dumps(body)}, files=pic).status_code == 201
    w = ok(p.get("/api/member-info"))["waiting"]
    assert len(w) == 1 and w[0]["match"] == "" and staff("treasurer").get(f"/api/media/{w[0]['photo_id']}/320").status_code == 404 and p.get(f"/api/media/{w[0]['photo_id']}/320").status_code == 200
    d = ok(p.post(f"/api/member-info/answers/{w[0]['id']}", json={"accept": True}))
    new = next(x for x in d["people"] if x["name"] == "Mutoni Grâce")
    assert new["number"].startswith("CI-2020-") and new["voice"] == "Alto" and new["complete"] and not d["waiting"]
    assert p.post(f"/api/member-info/answers/{w[0]['id']}", json={"accept": True}).status_code == 409
    # an answer for an existing account changes the details, never the email or the offices
    assert g.post(f"/api/info/{t}/guest", data={"data": json.dumps({**body, "email": "admin@choraleilluminatio.rw", "full_name": "Not Admin"})}, files=pic).status_code == 201
    w = ok(p.get("/api/member-info"))["waiting"]
    assert p.post(f"/api/member-info/answers/{w[0]['id']}", json={"accept": True}).status_code == 403
    ok(p.post(f"/api/member-info/answers/{w[0]['id']}", json={"accept": False}))
    # paper and Excel
    for q in ("style=cards", "style=list&lang=rw"):
        x = words(p.get(f"/api/member-info/files/members.pdf?{q}"))
        assert "Mutoni Grâce" in x and "+250788333444" in x
    assert "Mutoni" in words(p.get(f"/api/member-info/files/{new['id']}.pdf?lang=fr"))
    e = p.get("/api/member-info/files/members-with-photos")
    z = zipfile.ZipFile(io.BytesIO(e.content))
    assert e.status_code == 200 and len([n for n in z.namelist() if n.startswith("xl/media/")]) == 2 and "Mutoni Grâce" in z.read("xl/worksheets/sheet1.xml").decode()
    assert s.get("/api/member-info/files/members.pdf?section=nope").status_code == 422
    assert ok(p.post(f"/api/member-info/{r['id']}", json={"action": "remind"})) and ok(p.post(f"/api/member-info/{r['id']}", json={"action": "close"}))
    assert s.post(f"/api/info/{t}", json={"values": v}).status_code == 409 and ok(client().get(f"/api/info/{t}"))["closed"]


def test_plans(monkeypatch):
    p = staff("president")
    day = (datetime.now(timezone.utc) + timedelta(days=3)).replace(hour=16, minute=0, second=0, microsecond=0)
    ev = p.post("/api/admin/content/events", json={"kind": "rehearsal", "title": "Rehearsal of Easter", "starts_at": day.isoformat(), "ends_at": (day + timedelta(hours=2)).isoformat(), "status": "published", "venue": "Domus Pacis"})
    assert ev.status_code == 201, ev.text
    for period in ("day", "week", "month"):
        x = p.post("/api/plans", json={"period": period, "start": day.date().isoformat(), "language": "rw", "ai": False})
        assert x.status_code == 201 and any(i["title"] == "Rehearsal of Easter" for d in x.json()["body"]["days"] for i in d["items"]), x.text
    assert "Rehearsal of Easter" in words(p.get(f"/api/plans/{x.json()['id']}.pdf")) and "Domus Pacis" in p.get(f"/api/plans/{x.json()['id']}.csv").text
    x = p.post("/api/plans", json={"period": "week", "start": day.date().isoformat()}).json()
    assert not x["by_ai"] and x["message"]
    seen = {}

    def fake(db, user_id, name, messages):
        seen["text"] = messages[1]["content"]
        return {"text": 'Here: {"intro": "A **good** week.", "focus": ["Learn the Alleluia"], "advice": ["Drink water"]}', "provider": "x"}
    monkeypatch.setattr(pl, "ask", fake)
    x = p.post("/api/plans", json={"period": "week", "start": day.date().isoformat(), "wish": "More practice"}).json()
    assert x["by_ai"] and x["body"]["intro"] == "A good week." and "Rehearsal of Easter" in seen["text"]
    t = staff("treasurer")
    assert t.post("/api/plans", json={"period": "day", "start": "2027-01-01"}).status_code == 403 and t.get(f"/api/plans/{x['id']}.pdf").status_code == 404
    ok(p.put(f"/api/plans/{x['id']}", json={"intro": "Good", "focus": ["One"], "advice": [], "is_shared": True}))
    assert "One" in words(t.get(f"/api/plans/{x['id']}.pdf")) and len(ok(t.get("/api/plans"))["items"]) == 1


def test_passport_forecast_and_organisation():
    p, s, t = staff("president"), staff("secretary"), staff("treasurer")
    me = ok(s.get("/api/passport?lang=sw"))
    assert me["name"] and "timeline" in me and me["people"]
    assert t.get(f"/api/passport?uid={me['id']}").status_code == 404 and me["name"] in words(p.get(f"/api/passport.pdf?uid={me['id']}"))
    f = ok(p.get("/api/forecast"))
    assert len(f["series"]) == 12 and f["ideas"] and f["guess"] is None
    assert pl.trend([(0, 80), (1, 70), (2, 60), (3, 50)])[0] == 40 and pl.trend([(0, 1)]) is None
    o = ok(t.get("/api/organisation"))
    assert [v["name"] for v in o["voices"]] == ["Soprano", "Alto", "Tenor", "Bass"] and all("Admin" != x["office"] for x in o["leadership"])
    assert "care" not in json.dumps(o)


def rec(c, centre, kind, title, data=None, **k):
    return c.post(f"/api/centres/{centre}/records", json={"kind": kind, "title": title, "data": data or {}, **k})


def test_centres_rules():
    p, s, t = staff("president"), staff("secretary"), staff("treasurer")
    for c in ("heritage", "network", "projects", "compositions", "audio", "concerts", "research", "languages", "strategy", "green", "venues", "inclusion"):
        d = ok(t.get(f"/api/centres/{c}"))
        assert d["numbers"] and d["kinds"] and not d["items"], c
    # a member proposes, a leader decides, and only free works become public
    r = rec(t, "heritage", "item", "Psalm of the hills", {"type": "Song", "country": "Rwanda"})
    assert r.status_code == 201 and r.json()["status"] == "draft"
    u = f"/api/centres/heritage/records/{r.json()['id']}"
    assert t.post(u + "/status", json={"status": "waiting"}).json()["field"] == "rights"
    full = {"type": "Song", "country": "Rwanda", "rights": "Not checked", "source": "Father Paul", "unknown": "x"}
    b = {"kind": "item", "title": "Psalm of the hills", "data": full, "send": True, "version": 1}
    x = ok(t.put(u, json=b))
    assert x["status"] == "waiting" and "unknown" not in x["data"] and x["version"] == 2
    assert t.put(u, json={**b, "version": 1}).status_code == 409 and t.post(u + "/status", json={"status": "approved"}).status_code == 403
    assert p.post(u + "/status", json={"status": "approved", "is_public": True}).status_code == 409
    assert p.post(u + "/status", json={"status": "returned"}).json()["field"] == "note"
    ok(p.put(u, json={**b, "data": {**full, "rights": "Permission given"}, "version": 2, "send": False}))
    assert ok(p.post(u + "/status", json={"status": "approved", "is_public": True}))["is_public"]
    site = ok(client().get("/api/site/centres/heritage"))["items"]
    assert len(site) == 1 and "by" not in site[0] and t.put(u, json=b).status_code == 403
    assert any(x["before"] for x in ok(p.get(u))["log"])
    # a visitor asks, contact details stay with the leaders
    g = client()
    ask = {"title": "Coro de Lisboa", "data": {"country": "Portugal", "person": "Ana", "email": "ana@example.com", "message": "A concert"}}
    assert g.post("/api/site/centres/network/ask", json={**ask, "data": {**ask["data"], "email": "bad"}}).json()["field"] == "email"
    assert g.post("/api/site/centres/network/ask", json=ask).status_code == 201 and g.post("/api/site/centres/heritage/ask", json=ask).status_code == 404
    assert not ok(t.get("/api/centres/network"))["items"] and ok(p.get("/api/centres/network"))["items"][0]["title"] == "Coro de Lisboa"
    r = rec(p, "network", "partner", "Chœur du Lac", {"country": "Burundi", "verified": "Call with the director", "email": "secret@example.com"}).json()
    ok(p.post(f"/api/centres/network/records/{r['id']}/status", json={"status": "running", "is_public": True}))
    assert "secret@example.com" not in g.get("/api/site/centres/network").text + t.get("/api/centres/network").text and "Burundi" in g.get("/api/site/centres/network").text
    # bookings of one venue never overlap
    v = rec(p, "venues", "venue", "Domus Pacis", {"place": "Huye"}).json()["id"]
    a, h = datetime(2027, 3, 1, 14, tzinfo=timezone.utc), timedelta(hours=1)
    book = lambda c, x, y: rec(c, "venues", "booking", "Practice", {}, parent_id=v, starts_at=(a + x * h).isoformat(), ends_at=(a + y * h).isoformat())  # noqa: E731
    one, two = book(t, 0, 2).json(), book(t, 1, 3).json()
    assert one["status"] == "waiting" and book(t, 2, 1).status_code == 422
    dec = lambda i: p.post(f"/api/centres/venues/records/{i}/status", json={"status": "approved"})  # noqa: E731
    ok(dec(one["id"]))
    assert ok(p.get(f"/api/centres/venues/records/{two['id']}"))["clash"] == "Practice" and dec(two["id"]).status_code == 409 and book(p, 1, 2).status_code == 409 and book(p, 2, 4).status_code == 201
    # a private request
    q = rec(t, "inclusion", "support", "Stairs", {"type": "Transport", "about": "I cannot climb", "answer": "I write my own answer"}).json()
    assert q["status"] == "waiting" and "answer" not in q["data"]
    assert s.get(f"/api/centres/inclusion/records/{q['id']}").status_code == 404 and not ok(s.get("/api/centres/inclusion"))["items"] and "Stairs" in p.get("/api/centres/inclusion").text
    with SessionLocal() as db:
        from app.services.backup import make_zip
        z = zipfile.ZipFile(io.BytesIO(make_zip(db, "x")[0]))
        assert "Stairs" not in z.read("records.json").decode() and "Psalm" in z.read("records.json").decode()


def test_projects_with_people_and_recordings():
    p, t = staff("maestro"), staff("treasurer")
    r = rec(p, "projects", "project", "One world, one song", {"about": "Together", "steps": [{"label": "Choose singers", "done": False}, {"label": "Mix", "done": False}]}).json()
    u = f"/api/centres/projects/records/{r['id']}"
    wav = b"RIFF" + b"\x00" * 4 + b"WAVEfmt " + b"\x00" * 200
    up = lambda c, **k: c.post(u + "/files", files={"file": ("a.wav", wav, "audio/wav")}, data={"label": "Alto part", "voice": "Alto", **k})  # noqa: E731
    assert up(t).status_code == 403
    assert ok(t.post(u + "/people", json={"role": "Alto"}))["me"] == "asked" if False else t.post(u + "/people", json={"role": "Alto"}).json()["me"] == "asked"
    pid = next(x["id"] for x in ok(p.get(u))["people"] if x["status"] == "asked")
    ok(p.post(f"{u}/people/{pid}", json={"status": "active"}))
    x = up(t, sound=json.dumps({"seconds": 3, "peak": -1, "loud": -18, "floor": -60, "clipped": 0, "wave": [0.1, 0.5]}))
    assert x.status_code == 201 and x.json()["files"][0]["sound"]["peak"] == -1 and x.json()["files"][0]["status"] == "waiting"
    fid = x.json()["files"][0]["id"]
    assert t.post(f"{u}/files/{fid}", json={"status": "approved"}).status_code == 403 and t.get(f"{u}/files/{fid}").status_code == 200 and staff("secretary").get(f"{u}/files/{fid}").status_code == 404
    ok(p.post(f"{u}/files/{fid}", json={"status": "approved"}))
    d = ok(t.post(u + "/tick", json={"key": "steps", "index": 0, "label": "Choose singers", "done": True}))
    assert d["progress"] == 50 and t.post(u + "/tick", json={"key": "steps", "index": 0, "label": "Other", "done": True}).status_code == 409
    assert p.get("/api/centres/projects/list.csv").status_code == 200 and p.get("/api/centres/projects/list.xlsx").content[:2] == b"PK"
    assert p.delete(u).status_code == 409 and ok(p.post(u + "/status", json={"status": "stopped"})) and ok(p.delete(u))
