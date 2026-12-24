"""YouTube upload (with a stand-in for Google), private videos (with a stand-in for the bucket), journeys, forms, checklists and search."""
import json
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import httpx
from sqlalchemy import select

from test_api import SessionLocal, app, applicant, bd, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401

from app.core.config import get_settings
from app.services import bucket
from app.services import youtube as yt


class FakeYouTube:
    def __init__(self):
        self.data, self.size, self.drop, self.privacy, self.dead = b"", 0, False, "private", False

    def __call__(self, method, url, **k):
        R = lambda c, j=None, h=None: httpx.Response(c, json=j, headers=h) if j is not None else httpx.Response(c, headers=h)
        h = k.get("headers", {})
        if url == yt.TOKEN:
            if self.dead:
                return R(400, {"error": "invalid_grant"})
            assert k["data"]["client_secret"] == "sec"
            return R(200, {"access_token": "AT", "refresh_token": "RT-secret", "scope": yt.SCOPE})
        if url.endswith("/channels"):
            return R(200, {"items": [{"id": "UC1", "snippet": {"title": "Chorale Illuminatio"}}]})
        if url == yt.UPLOAD:
            assert h["Authorization"] == "Bearer AT" and k["json"]["status"]["privacyStatus"] == "public"
            self.size, self.data = int(h["X-Upload-Content-Length"]), b""
            return R(200, {}, {"location": "https://session.example/abc"})
        if url == "https://session.example/abc":
            rng = h["Content-Range"]
            if not rng.startswith("bytes *"):
                if self.drop:
                    self.drop = False
                    raise httpx.ReadTimeout("x")
                a = int(rng.split()[1].split("-")[0])
                assert a == len(self.data)
                self.data += k["content"]
            if len(self.data) == self.size:
                return R(200, {"id": "abcdefghijk", "status": {"privacyStatus": self.privacy}})
            return R(308, None, {"range": f"bytes=0-{len(self.data) - 1}"} if self.data else {})
        if url.endswith("/videos"):
            return R(200, {"items": [{"id": "abcdefghijk", "status": {"privacyStatus": self.privacy}}]})
        return R(200, {})


def test_youtube_channel_upload_and_resume(monkeypatch):
    f, real = FakeYouTube(), httpx.request
    monkeypatch.setattr(yt.httpx, "request", f)
    c = get_settings()
    monkeypatch.setattr(c, "google_client_id", "cid"), monkeypatch.setattr(c, "google_client_secret", "sec")
    a, mae, b = staff("admin"), staff("maestro"), staff("bass")
    body = {"title": "Easter concert", "size": yt.PART + 1000, "mime": "video/mp4", "permission": True}
    start = lambda who, **k: who.post("/api/videos/youtube/uploads", json={**body, **k})
    assert start(b).status_code == 403 and start(a).status_code == 409 and mae.get("/api/videos/youtube/connect", follow_redirects=False).status_code == 403
    r = a.get("/api/videos/youtube/connect", follow_redirects=False)
    q = parse_qs(urlparse(r.headers["location"]).query)
    assert q["access_type"] == ["offline"] and q["code_challenge_method"] == ["S256"]
    go = lambda state: a.get(f"/api/videos/youtube/callback?code=x&state={state}", follow_redirects=False).headers["location"]
    assert "failed" in go("wrong")
    r = a.get("/api/videos/youtube/connect", follow_redirects=False)
    assert go(parse_qs(urlparse(r.headers["location"]).query)["state"][0]).endswith("youtube=ok")
    s = mae.get("/api/videos/studio")
    assert s.json()["youtube"]["channel"] == "Chorale Illuminatio" and "RT-secret" not in s.text
    with SessionLocal() as db:
        assert "RT-secret" not in db.get(m.YouTubeChannel, 1).refresh_token_enc
    assert start(mae, permission=False).status_code == 422 and start(mae, title="<b>").status_code == 422
    u = start(mae).json()
    put = lambda at, data, who=mae: who.put(f"/api/videos/youtube/uploads/{u['id']}?start={at}", content=data)
    assert put(0, b"x" * 500).status_code == 409 and put(0, b"x" * yt.PART, a).status_code == 404
    f.drop = True
    assert put(0, b"x" * yt.PART).status_code == 502  # the connection broke
    assert mae.get(f"/api/videos/youtube/uploads/{u['id']}").json()["sent"] == 0
    assert put(0, b"x" * yt.PART).json()["sent"] == yt.PART
    d = put(yt.PART, b"y" * 1000).json()
    assert d["done"] and d["privacy"] == "private" and d["wanted"] == "public" and len(f.data) == body["size"]
    assert not any(v["youtube_id"] == "abcdefghijk" for v in client().get("/api/site/videos").json())  # waits for a person
    f.privacy = "public"
    assert mae.post("/api/videos/youtube/refresh").json()["checked"] >= 1
    f.dead = True
    assert start(mae).status_code == 502 and "ended" in mae.get("/api/videos/studio").json()["youtube"]["problem"]
    assert mae.delete("/api/videos/youtube").status_code == 403 and a.delete("/api/videos/youtube").status_code == 200
    assert real is not None


def test_private_videos_with_a_real_s3_stand_in(monkeypatch):
    from moto.server import ThreadedMotoServer
    import boto3
    mae, b, alto, a = staff("maestro"), staff("bass"), staff("alto"), staff("admin")
    data = b"\0\0\0\x20ftypisom" + b"v" * 5000
    body = {"title": "Rehearsal in May", "audience": "family", "family_id": next(f["id"] for f in b.get("/api/site/families").json() if f["name"] == "Bass"), "size": len(data), "mime": "video/mp4", "permission": True}
    assert not mae.get("/api/videos/private").json()["ready"] and mae.post("/api/videos/private", json=body).status_code == 503
    srv = ThreadedMotoServer(port=0)
    srv.start()
    url = "http://%s:%s" % srv.get_host_and_port()
    c = get_settings()
    for k, v in {"s3_endpoint_url": url, "s3_bucket": "cims", "s3_access_key_id": "k", "s3_secret_access_key": "secretkey", "s3_region": "us-east-1"}.items():
        monkeypatch.setattr(c, k, v)
    bucket.client.cache_clear()
    boto3.client("s3", endpoint_url=url, aws_access_key_id="k", aws_secret_access_key="s", region_name="us-east-1").create_bucket(Bucket="cims")
    try:
        new = lambda who=mae, **k: who.post("/api/videos/private", json={**body, **k})
        assert new(b).status_code == 403 and new(mime="text/html").status_code == 422 and new(audience="people").status_code == 422
        v = new().json()
        w = f"/api/videos/private/{v['id']}"
        assert mae.post(w + "/finish").status_code == 409 and b.get(w + "/watch").status_code == 404
        assert httpx.put(v["url"], content=data, headers={"Content-Type": "video/mp4"}).status_code == 200
        assert mae.post(w + "/finish").json()["status"] == "ready"
        r = b.get(w + "/watch").json()
        assert httpx.get(r["url"]).content == data and "Expires=3600" in r["url"] and "secretkey" not in r["url"]
        assert alto.get(w + "/watch").status_code == 404 and not alto.get("/api/videos/private").json()["items"] and client().get(w + "/watch").status_code == 401
        seen = b.get("/api/videos/private")
        assert len(seen.json()["items"]) == 1 and "private-videos/" not in seen.text
        assert alto.get("/api/search?q=Rehearsal in May").json()["groups"] == [] and b.get("/api/search?q=Rehearsal in May").json()["groups"][0]["name"] == "Private videos"
        assert mae.put(w, json={"title": "Now for all", "audience": "members"}).status_code == 200 and alto.get(w + "/watch").status_code == 200
        x = new(size=20).json()
        httpx.put(x["url"], content=b"<html>not a video</ht", headers={"Content-Type": "video/mp4"})
        assert mae.post(f"/api/videos/private/{x['id']}/finish").status_code == 422
        assert mae.post("/api/videos/storage/allow").status_code == 403 and a.post("/api/videos/storage/allow").json()["ok"]
        assert mae.delete(w).status_code == 200 and httpx.get(r["url"]).status_code in (403, 404)
    finally:
        srv.stop()
        bucket.client.cache_clear()


def test_journey_with_seats_rooms_and_private_needs():
    s, b, alto, t = staff("secretary"), staff("bass"), staff("alto"), staff("tenor")
    who = ids(s)
    B, A, T = (who[f"{n} Family Leader"] for n in ("Bass", "Alto", "Tenor"))
    body = {"title": "Concert in Musanze", "destination": "Musanze", "meeting_point": "Church", "leaves_at": f"{day(1)}T06:00:00+02:00", "returns_at": f"{day(2)}T18:00:00+02:00", "coordinator_id": T, "people_ids": [B, A],
            "vehicles": [{"name": "Bus", "seats": 1}], "rooms": [{"name": "Room 1", "beds": 2, "place": "Guest house"}], "timetable": [{"at": f"{day(1)}T09:00:00+02:00", "what": "Arrive"}], "checklist": [{"label": "Pay the bus"}]}
    assert b.post("/api/travel", json=body).status_code == 403 and s.post("/api/travel", json={**body, "returns_at": f"{day()}T06:00:00+02:00"}).status_code == 422
    j = s.post("/api/travel", json=body).json()
    u, bus, room = f"/api/travel/{j['id']}", j["vehicles"][0]["id"], j["rooms"][0]["id"]
    assert b.get(u).status_code == 404 and t.get(u).status_code == 200  # a draft is only for the organisers
    assert b.post(u + "/status", json={"status": "open"}).status_code == 404 and t.post(u + "/status", json={"status": "open"}).status_code == 200
    assert b.put(u + "/answer", json={"answer": "yes", "needs": "No peanuts"}).status_code == 200
    alto.put(u + "/answer", json={"answer": "yes"})
    seen = alto.get(u)
    assert "No peanuts" not in seen.text and "people" not in seen.json() and "checklist" not in seen.json() and "No peanuts" in t.get(u).text
    put = lambda c, rows: c.put(u + "/places", json=rows)
    assert put(b, []).status_code == 404 and put(t, [{"user_id": B, "vehicle": bus}, {"user_id": A, "vehicle": bus}]).status_code == 409
    assert put(t, [{"user_id": B, "vehicle": bus, "room": room}, {"user_id": A, "room": room}]).status_code == 200
    me = b.get(u).json()["me"]
    assert me["vehicle"]["name"] == "Bus" and me["with_room"] == ["Alto Family Leader"] and me["with_vehicle"] == []
    with SessionLocal() as db:
        bd.run_daily(db, "schedule"), bd.run_daily(db, "schedule")
    titles = [n["title"] for n in b.get("/api/notifications").json()["items"]]
    assert titles.count("Tomorrow: Concert in Musanze") == 1 and titles.count("Journey: Concert in Musanze") == 1
    assert t.put(u, json={**body, "coordinator_id": B, "vehicles": j["vehicles"], "rooms": j["rooms"]}).status_code == 403
    csv = t.get(u + "/list.csv").text
    assert "Bus" in csv and "peanuts" not in csv
    # private needs are erased later
    with SessionLocal() as db:
        x = db.get(m.Travel, __import__("uuid").UUID(j["id"]))
        x.leaves_at, x.returns_at = x.leaves_at - timedelta(days=60), x.returns_at - timedelta(days=60)
        db.commit()
        bd.run_daily(db, "schedule")
        assert not any(p.needs for p in db.scalars(select(m.TravelPerson)))


def test_form_with_two_steps():
    s, b, tr, p, v, a = staff("secretary"), staff("bass"), staff("treasurer"), staff("president"), staff("vicepresident"), staff("alto")
    q = [{"kind": "text", "label": "Name of the activity"}, {"kind": "number", "label": "Cost"}, {"kind": "one", "label": "Kind", "options": ["Concert", "Visit"]}, {"kind": "many", "label": "Needs", "options": ["Bus", "Sound"], "required": False}, {"kind": "date", "label": "Date", "required": False}, {"kind": "yes", "label": "I read the rules"}]
    f = {"title": "Activity proposal", "fields": q, "steps": ["treasurer", "president"], "once": False}
    mk = lambda c, **k: c.post("/api/form-builder", json={**f, **k})
    assert mk(b).status_code == 403 and mk(s, steps=["member"]).status_code == 422 and mk(s, fields=[{"kind": "one", "label": "x", "options": ["a"]}]).status_code == 422
    d = mk(s).json()
    i = [x["id"] for x in d["fields"]]
    good = {i[0]: "Visit the sick", i[1]: "1500,50", i[2]: "Visit", i[3]: ["Bus"], i[5]: True}
    fill = lambda c, **k: c.post(f"/api/my-forms/{d['id']}", json={"answers": {**good, **k}})
    assert fill(b).status_code == 409 and s.post(f"/api/form-builder/{d['id']}/status", json={"status": "open", "tell": True}).status_code == 200
    for bad in ({i[1]: "many"}, {i[2]: "Party"}, {i[3]: ["Plane"]}, {i[4]: "tomorrow"}, {i[5]: False}, {i[0]: ""}):
        assert fill(b, **bad).status_code == 422, bad
    e = fill(b).json()
    u = f"/api/form-entries/{e['id']}"
    dec = lambda c, k, note="": c.post(u + "/decide", json={"decision": k, "note": note}).status_code
    assert e["answers"][i[1]] == "1500.50" and a.get(u).status_code == 404 and s.get(u).status_code == 404  # the builder does not read answers that have deciders
    assert dec(p, "approve") == 409 and dec(tr, "return") == 422 and dec(tr, "return", "Add the date") == 200
    assert b.put(u, json={"answers": {**good, i[4]: day(9)}}).json()["status"] == "waiting" and dec(tr, "approve") == 200 and dec(tr, "approve") == 409
    assert p.get("/api/dashboard").json()["forms_waiting"] == 1 and dec(p, "approve", "Good idea") == 200
    x = b.get(u).json()
    assert x["status"] == "approved" and [h["what"] for h in x["history"]] == ["sent", "returned", "sent again", "approved", "approved"] and all("id" not in h for h in x["history"])
    assert any(n["title"] == "Your form was approved: Activity proposal" for n in b.get("/api/notifications").json()["items"])
    # the leader's own form is decided by somebody else, and old answers keep their questions
    own = fill(p).json()["id"]
    assert tr.post(f"/api/form-entries/{own}/decide", json={"decision": "approve"}).status_code == 200 and p.post(f"/api/form-entries/{own}/decide", json={"decision": "approve"}).status_code == 409
    s.put(f"/api/form-builder/{d['id']}", json={**f, "fields": q[:1]})
    assert len(b.get(u).json()["fields"]) == 6 and s.delete(f"/api/form-builder/{d['id']}").status_code == 409
    assert "Visit the sick" in tr.get(f"/api/form-builder/{d['id']}/answers.csv").text and a.get(f"/api/form-builder/{d['id']}/answers.csv").status_code == 404
    # visitors
    pub = mk(s, title="Invite the choir", audience="public", steps=["secretary"], fields=[{"kind": "area", "label": "What do you celebrate?"}]).json()
    c, url = client(), f"/api/site/forms/{pub['id']}"
    assert c.get(url).status_code == 404 and s.post(f"/api/form-builder/{pub['id']}/status", json={"status": "open"}).status_code == 200
    ans = {"answers": {pub["fields"][0]["id"]: "A wedding"}, "full_name": "Visitor", "email": "v@example.com", "consent": True}
    assert "steps" not in c.get(url).json() and c.post(url, json={**ans, "consent": False}).status_code == 422 and c.post(url, json=ans).json()["reference"].startswith("FR-") and c.get(f"/api/site/forms/{d['id']}").status_code == 404
    assert any(x["name"] == "Visitor" for x in s.get("/api/my-forms").json()["decide"]) and not v.get("/api/my-forms").json()["decide"]


def test_checklist_search_and_own_data():
    s, b, a = staff("secretary"), staff("bass"), staff("admin")
    e = s.post("/api/admin/content/events", json={"title": "Feast day", "kind": "mass", "audience": "members", "status": "published", "starts_at": f"{day(5)}T10:00:00+02:00"}).json()["id"]
    u, B = f"/api/events/{e}/checklist", ids(s)["Bass Family Leader"]
    assert b.put(u, json=[]).status_code == 403
    rows = s.put(u, json=[{"label": "Bring candles", "user_id": B}, {"label": "Call the priest"}]).json()["items"]
    assert [x["label"] for x in b.get(u).json()["items"]] == ["Bring candles"]
    assert b.put(f"{u}/{rows[0]['id']}", json={"done": True}).status_code == 200 and b.put(f"{u}/{rows[1]['id']}", json={"done": True}).status_code == 404 and s.get(u).json()["items"][0]["done"]
    groups = lambda c, q: {g["name"] for g in c.get("/api/search", params={"q": q}).json()["groups"]}
    assert "Activities" in groups(b, "feast") and "Members" in groups(s, "Bass Family") and "Members" not in groups(b, "Bass Family") and groups(b, "%") == set() and client().get("/api/search?q=feast").status_code == 401
    r = b.get("/api/my-data")
    d = json.loads(r.text)
    assert d["account"]["email"].startswith("bass@") and "notifications" in d and "password" not in r.text and "Secretary" not in json.dumps(d["account"])
    assert a.get("/api/my-data").status_code == 200
