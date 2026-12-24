"""Singing studio, programmes, absences, check-in by phone, nominations, mentoring meetings, service projects, designs, approvals, insights, security, translations, backups."""
import io
import json
import uuid
import zipfile
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from test_api import PW, SessionLocal, app, applicant, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_version_eleven import iso, titles
from test_version_twelve import PDF, event
from test_work_and_finance import day, ids  # noqa: F401

from app.services import automation as au

ok = lambda r: (r.status_code < 300 or print(r.text)) and r.json()
WEBM = b"\x1aE\xdf\xa3" + b"0" * 60


def bass_section():
    with SessionLocal() as db:
        return str(db.get(m.User, uuid.UUID(uid(staff("bass")))).section_id)


def test_singing():
    p, b, t, mu = staff("president"), staff("bass"), staff("treasurer"), staff("maestro")
    d = ok(b.get("/api/studio/exercises"))
    assert len(d["items"]) >= 5 and d["next"] and not d["can_edit"]
    x = d["items"][0]
    assert b.post("/api/studio/exercises", json={"title": "Xx", "notes": [[60, 1]]}).status_code == 403
    n = len(x["notes"])
    r = ok(b.post("/api/studio/results", json={"exercise_id": x["id"], "cents": [0, 20, 150, None] + [25] * (n - 4)}))
    assert r["points"][:4] == [100, 100, 0, 0] and r["score"] == round(100 * (n - 2) / n)
    assert b.post("/api/studio/results", json={"exercise_id": x["id"], "cents": [0]}).status_code == 422
    assert ok(b.get("/api/studio/exercises"))["history"][0]["score"] == r["score"]
    ok(mu.post("/api/studio/exercises", json={"title": "Low notes", "notes": [[55, 1], [52, 2]], "is_assigned": True, "section_id": bass_section()}))
    assert "New singing exercise" in titles(b) and "New singing exercise" not in titles(t)
    assert any(s["tries"] for s in ok(mu.get("/api/studio/singers"))) and {s["section"] for s in ok(b.get("/api/studio/singers"))} == {"Bass"} and t.get("/api/studio/singers").status_code == 403
    # recordings: private until shared, and then only for the own leaders
    up = lambda c, **f: c.post("/api/studio/voice", files={"file": ("a.webm", WEBM, "x")}, data={"title": "Ave verum", **f})
    rid = ok(up(t))["id"]
    f = f"/api/studio/voice/{rid}/file"
    assert t.get(f).content == WEBM and mu.get(f).status_code == 404 and t.post("/api/studio/voice", files={"file": ("a.exe", b"MZ12", "x")}, data={"title": "x"}).status_code == 422
    ok(t.post(f"/api/studio/voice/{rid}/share", json={"shared": True}))
    assert mu.get(f).status_code == 200 and b.get(f).status_code == 404 and p.get(f).status_code == 200
    ok(mu.post(f"/api/studio/voice/{rid}/feedback", json={"text": "Beautiful"}))
    assert ok(t.get("/api/studio/voice"))["mine"][0]["feedback"] == "Beautiful" and t.post(f"/api/studio/voice/{rid}/feedback", json={"text": "me"}).status_code == 403
    assert mu.delete(f"/api/studio/voice/{rid}").status_code == 404 and t.delete(f"/api/studio/voice/{rid}").status_code == 200


def test_tracks_marks_and_scores():
    mu, b, t = staff("maestro"), staff("bass"), staff("tenor")
    s = ok(staff("admin").post("/api/admin/content/songs", json={"title": "Studio song"}))["id"]
    a = ok(mu.post("/api/music/resources", json={"kind": "audio", "title": "Bass part", "song_id": s, "section_id": bass_section(), "is_published": True}))["id"]
    assert not [x for x in ok(b.get("/api/studio/songs")) if x["id"] == s]
    ok(mu.put(f"/api/music/resources/{a}/file", files={"file": ("a.mp3", b"ID3" + b"0" * 50, "x")}))
    d = ok(b.get(f"/api/studio/songs/{s}"))
    assert d["tracks"][0]["mine"] and not ok(t.get(f"/api/studio/songs/{s}"))["tracks"][0]["mine"]
    k = ok(b.post(f"/api/studio/songs/{s}/marks", json={"seconds": 12.5, "label": "Difficult"}))
    assert len(k) == 1 and ok(t.get(f"/api/studio/songs/{s}"))["marks"] == [] and ok(b.delete(f"/api/studio/songs/{s}/marks/{k[0]['id']}")) == []
    r = ok(mu.post("/api/music/resources", json={"kind": "sheet", "title": "Score", "song_id": s, "is_published": True}))["id"]
    ok(mu.put(f"/api/music/resources/{r}/file", files={"file": ("s.pdf", PDF, "x")}))
    u = f"/api/studio/scores/{r}"
    n = {"page": 1, "kind": "note", "x": .2, "y": .3, "words": "Breathe here"}
    ok(b.post(u + "/notes", json=n)), ok(mu.post(u + "/notes", json={**n, "words": "Softly", "is_public": True}))
    assert b.post(u + "/notes", json={**n, "is_public": True}).status_code == 403 and b.post(u + "/notes", json={**n, "x": 2}).status_code == 422
    assert [x["words"] for x in ok(t.get(u))["notes"]] == ["Softly"] and len(ok(b.get(u))["notes"]) == 2
    shown = next(x for x in ok(t.get(u))["notes"])
    assert len(ok(t.delete(f"{u}/notes/{shown['id']}"))["notes"]) == 1  # not the own note, so it stays


def test_programme():
    mu, b, v, t = staff("maestro"), staff("bass"), staff("vicepresident"), staff("treasurer")
    e = event("concert", -20)
    u = f"/api/studio/programmes/{e}"
    items = [{"title": "Welcome"}, {"title": "Ave", "status": "learning", "responsible_id": uid(b)}]
    assert b.put(u, json={"items": items}).status_code == 403
    assert v.put(u, json={"items": [{"title": "Ave", "status": "approved"}]}).status_code == 403  # music leaders approve
    d = ok(v.put(u, json={"items": items}))
    assert "You prepare a song of the programme" in titles(b) and [i["title"] for i in d["items"]] == ["Welcome", "Ave"]
    i = d["items"][1]
    assert ok(b.put(f"{u}/items/{i['id']}/voice", json={"section_id": bass_section(), "status": "improve"}))["items"][1]["voices"] == {bass_section(): "improve"}
    assert staff("tenor").put(f"{u}/items/{i['id']}/voice", json={"section_id": bass_section(), "status": "practice"}).status_code == 403
    d = ok(mu.put(u, json={"items": [{"id": i["id"], "title": "Ave", "status": "approved"}]}))
    assert len(d["items"]) == 1 and d["items"][0]["voices"] and next(x for x in ok(t.get("/api/studio/programmes")) if x["id"] == e)["ready"] == 1


def test_absence_and_reply_day():
    b, t, te, s = staff("bass"), staff("treasurer"), staff("tenor"), staff("secretary")
    with SessionLocal() as db:
        db.get(m.User, uuid.UUID(uid(t))).section_id = uuid.UUID(bass_section())
        db.commit()
    today = date.today()
    ask = lambda c, a, z: c.post("/api/absences", json={"from_on": str(today + timedelta(a)), "until_on": str(today + timedelta(z)), "reason": "Exams"})
    assert ask(t, 5, 2).status_code == 422 and ask(t, -60, -50).status_code == 422
    a = ok(ask(t, -1, 10))["mine"][0]
    assert "A member asks for an absence" in titles(b) and te.post(f"/api/absences/{a['id']}", json={"accept": True}).status_code == 403 and t.post(f"/api/absences/{a['id']}", json={"accept": True}).status_code == 403
    assert any(x["kind"] == "Absence" for x in ok(b.get("/api/approvals"))["waiting"]) and not any(x["kind"] == "Absence" for x in ok(te.get("/api/approvals"))["waiting"])
    ok(b.post(f"/api/absences/{a['id']}", json={"accept": True}))
    e = event("rehearsal", -1)
    row = next(p for p in ok(s.get(f"/api/attendance/events/{e}"))["people"] if p["id"] == uid(t))
    assert row["away"] and row["status"] is None  # proposed, never written by itself
    with SessionLocal() as db:
        x = db.get(m.Event, uuid.UUID(e))
        x.reply_until = datetime.now(timezone.utc) + timedelta(hours=3)
        db.commit()
        te.put(f"/api/member/events/{e}/reply", json={"answer": "yes"})
        au.reply_reminder(db, {})
        assert "Can you come? Please answer today" in titles(b) and "Can you come? Please answer today" not in titles(te)
        x.reply_until = datetime.now(timezone.utc) - timedelta(hours=1)
        db.commit()
    assert te.put(f"/api/member/events/{e}/reply", json={"answer": "no"}).status_code == 409
    d = ok(s.get(f"/api/admin/events/{e}/people"))
    assert any(x["name"].startswith("Bass") for x in d["silent"]) and not any(x["name"].startswith("Tenor") for x in d["silent"])


def test_check_in_with_the_phone(monkeypatch):
    from app.api.routes import community as c
    s, b, t = staff("secretary"), staff("bass"), staff("tenor")
    e = event("rehearsal", 0)
    assert staff("treasurer").get(f"/api/checkin/{e}/screen").status_code == 403
    d = ok(s.get(f"/api/checkin/{e}/screen"))
    assert d["qr"].startswith("data:image/svg") and 0 < d["seconds"] <= c.SECONDS
    step = int(datetime.now(timezone.utc).timestamp()) // c.SECONDS
    go = lambda w, code, ev=e: w.post("/api/checkin", json={"event_id": ev, "code": code})
    assert go(b, c.door_code(e, step - 3)).status_code == 409 and go(b, "x" * 24).status_code == 409
    assert go(b, c.door_code(event("mass", 0), step)).status_code == 409  # the code of another activity
    assert ok(go(b, c.door_code(e, step)))["status"] == "present" and ok(go(b, c.door_code(e, step)))["again"]
    ok(s.put(f"/api/attendance/events/{e}", json={"marks": [{"user_id": uid(t), "status": "absent"}]}))
    assert go(t, c.door_code(e, step)).status_code == 409  # a leader has already written
    # scanned without internet, sent two hours later
    old = event("rehearsal", 1)
    card = lambda w: "CIMS:" + SessionLocal().get(m.User, uuid.UUID(uid(w))).card_code
    b.get("/api/card")
    at = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    assert s.post(f"/api/checkin/{old}", json={"code": card(b)}).status_code == 409 and ok(s.post(f"/api/checkin/{old}", json={"code": card(b), "at": at}))["status"] == "present"
    link = ok(b.get("/api/card"))["check_link"]
    v = "/api/site/card/" + "/".join(link.split("/")[-2:])
    d = ok(client().get(v))
    assert d["valid"] and "email" not in str(d) and "phone" not in str(d) and ok(client().get(v[:-3] + "abc")) == {"valid": False}
    ok(b.post("/api/card/renew"))
    assert ok(client().get(v)) == {"valid": False}


def test_nominations_and_mentor_meetings():
    b, t, p, s = staff("bass"), staff("tenor"), staff("president"), staff("secretary")
    n = {"user_id": uid(t), "kind": "service", "reason": "He carries the instruments each week"}
    assert b.post("/api/nominations", json={**n, "user_id": uid(b)}).status_code == 422
    ok(b.post("/api/nominations", json=n))
    x = ok(s.get("/api/nominations"))["waiting"][0]
    assert t.post(f"/api/nominations/{x['id']}", json={"accept": True, "title": "x"}).status_code == 403 and s.post(f"/api/nominations/{x['id']}", json={"accept": True}).status_code == 422
    ok(s.post(f"/api/nominations/{x['id']}", json={"accept": True, "title": "Strong arms", "note": "Thank you"}))
    assert any(a["title"] == "Strong arms" for a in ok(t.get("/api/recognition"))["mine"]) and "Your proposal was accepted" in titles(b)
    with SessionLocal() as db:
        k = m.Mentorship(mentee_id=uuid.UUID(uid(b)), mentor_id=uuid.UUID(uid(p)), topic="music", goal="Sing better", status="active")
        db.add(k)
        db.commit()
        u = f"/api/mentorships/{k.id}/sessions"
    r = ok(b.post(u, json={"at": iso(20), "topic": "First steps"}))
    assert s.get(u).status_code == 404 and "A meeting with your mentor or mentee is planned" in titles(p)
    with SessionLocal() as db:
        au.mentor_sessions(db, {})
    assert "Your mentor meeting is tomorrow" in titles(p)
    assert ok(p.put(f"{u}/{r[0]['id']}", json={"at": iso(20), "topic": "First steps", "note": "Good", "is_done": True}))[0]["is_done"]


def test_service_projects():
    b, v, t, tr, p = staff("bass"), staff("vicepresident"), staff("tenor"), staff("treasurer"), staff("president")
    r = ok(b.post("/api/outreach", json={"title": "Visit the hospital", "kind": "hospital", "goal": "Sing for the sick people", "budget": 5000}))
    x = r["items"][0]
    u = f"/api/outreach/{x['id']}"
    assert not ok(t.get("/api/outreach"))["items"] and t.post(u + "/join", json={"join": True}).status_code == 409 and b.post(u + "/decide", json={"accept": True}).status_code == 403
    ok(v.post(u + "/decide", json={"accept": True}))
    assert ok(t.post(u + "/join", json={"join": True}))["items"][0]["joined"] and "people" not in ok(t.get("/api/outreach"))["items"][0]
    assert b.put(u, json={"title": "Visit the hospital", "goal": "Sing for the sick people", "budget": 9000}).status_code == 403  # not more money by oneself
    with SessionLocal() as db:
        cat = str(db.scalar(select(m.FinanceCategory.id).where(m.FinanceCategory.kind == "expense")))
    e = ok(tr.post("/api/finance/entries", json={"kind": "expense", "amount": 1200, "occurred_on": day(0), "category_id": cat, "description": "Fruit", "project_id": x["id"]}))
    ok(p.post(f"/api/finance/entries/{e['id']}/decision", json={"decision": "approved"}))
    fin = {"helped": 30, "outcome": "We sang for one hour in three rooms.", "hours": {uid(t): 3}}
    assert b.post(u + "/finish", json={**fin, "is_public": True}).status_code == 403
    d = ok(b.post(u + "/finish", json=fin))["items"][0]
    assert d["money"]["spent"] == "1200.00" and d["hours"] == 3 and ok(client().get("/api/site/outreach")) == []
    ok(v.post(u + "/finish", json={**fin, "is_public": True}))
    pub = ok(client().get("/api/site/outreach"))
    assert pub[0]["helped"] == 30 and "budget" not in pub[0] and "coordinator" not in pub[0]


def test_designs_and_translations():
    b, s, t, v = staff("bass"), staff("secretary"), staff("tenor"), staff("vicepresident")
    d = ok(b.post("/api/designs", json={"title": "Easter poster", "data": {"title": "Easter"}}))
    u = f"/api/designs/{d['id']}"
    assert not ok(t.get("/api/designs"))["items"] and s.put(u, json={"title": "Easter", "data": {}}).status_code == 403 and b.post(u + "/decide", json={"accept": True}).status_code == 403
    ok(b.post(u + "/send")), ok(s.post(u + "/decide", json={"accept": True}))
    assert ok(t.get("/api/designs"))["items"][0]["status"] == "approved" and ok(b.put(u, json={"title": "Easter 2", "data": {}}))["status"] == "draft"
    x = {"title": "Notice", "source": "The rehearsal of Saturday starts at 15:00.", "targets": {"fr": "La répétition de samedi commence à 15 h.", "en": "ignored"}}
    assert b.post("/api/translations", json=x).status_code == 403
    r = ok(s.post("/api/translations", json=x))
    assert set(r["targets"]) == {"fr"}
    words = lambda: ok(client().get("/api/site/interface/fr"))
    assert x["source"] not in json.dumps(words(), ensure_ascii=False)
    ok(s.post(f"/api/translations/{r['id']}/send"))
    assert any(w["kind"] == "Translation" for w in ok(v.get("/api/approvals"))["waiting"])
    ok(v.post(f"/api/translations/{r['id']}/approve"))
    with SessionLocal() as db:
        assert db.scalar(select(m.Translation.target).where(m.Translation.lang == "fr", m.Translation.source == x["source"])) == x["targets"]["fr"]
    assert ok(s.put(f"/api/translations/{r['id']}", json=x))["status"] == "draft" and s.post("/api/translations-draft", json={"source": "Hello all", "source_lang": "en", "target": "fr"}).status_code == 503


def test_centres_follow_the_role(monkeypatch):
    p, b, t, tr, a, f = staff("president"), staff("bass"), staff("tenor"), staff("treasurer"), staff("admin"), staff("maestro")
    whole = ok(p.get("/api/command"))
    assert "members" in whole and "money" in whole and "system" not in whole and "system" in ok(a.get("/api/command"))
    own = ok(b.get("/api/command"))
    assert own["engagement"]["scope"] == "Bass" and not {"members", "money", "work", "care", "system"} & set(own) and "money" not in ok(f.get("/api/command"))
    assert client().get("/api/command").status_code == 401
    d = ok(p.get("/api/insights?days=90"))
    assert d["scope"] == "" and "money" in d and d["now"]["people"] > 3 and "money" not in ok(f.get("/api/insights")) and [v["name"] for v in ok(b.get("/api/insights"))["voices"]] == ["Bass"]
    from app.api.routes import centre
    sent = []
    monkeypatch.setattr(centre, "ask", lambda db, u, n, msg: sent.append(str(msg)) or {"text": "Fine."})
    assert ok(p.post("/api/insights/summary", json={"language": "fr"}))["text"] == "Fine." and "Tenor Vocal" not in sent[0]


def test_security_centre():
    a, p, s, b = staff("admin"), staff("president"), staff("secretary"), staff("bass")
    for _ in range(4):
        assert client().post("/api/auth/login", json={"email": "bass@choraleilluminatio.rw", "password": "wrong-one"}).status_code == 401
    d = ok(a.get("/api/admin/security"))
    assert d["numbers"]["failed"] >= 4 and any("Bass" in str(x["args"]) for x in d["alerts"]) and s.get("/api/admin/security").status_code == 403
    assert not any(x["name"].startswith("Admin") for x in ok(p.get("/api/admin/security"))["leaders"]) and any(x["name"].startswith("Admin") for x in d["leaders"])
    assert any(x["kind"] == "failed" for x in ok(b.get("/api/auth/security"))["history"])
    other = client()
    r = other.post("/api/auth/login", json={"email": "bass@choraleilluminatio.rw", "password": PW}, headers={"User-Agent": "Mozilla/5.0 (iPhone) Safari"})
    assert r.status_code == 200 and "New sign-in to your account" in titles(b)
    ok(b.delete("/api/auth/sessions"))
    assert other.get("/api/dashboard").status_code == 401 and b.get("/api/dashboard").status_code == 200
    assert p.post(f"/api/admin/security/{uid(a)}/sign-out").status_code == 403


class Box:
    """Stands in for the private storage."""
    def __init__(self): self.f = {}
    def put_object(self, Bucket, Key, Body, ContentType): self.f[Key] = Body
    def get_object(self, Bucket, Key, **k): return {"Body": io.BytesIO(self.f[Key])}
    def delete_object(self, Bucket, Key): self.f.pop(Key, None)


def test_backups(monkeypatch):
    from app.services import bucket
    a, p = staff("admin"), staff("president")
    assert p.get("/api/admin/backups").status_code == 403 and a.post("/api/admin/backups").status_code == 409
    with SessionLocal() as db:
        assert "skipped" in au.backup_weekly(db, {"weekday": 0, "keep": 2})
    box = Box()
    monkeypatch.setattr(bucket, "ready", lambda: True)
    monkeypatch.setattr(bucket, "client", lambda: box)
    d = ok(a.post("/api/admin/backups"))["items"][0]
    assert d["status"] == "ok" and d["records"] > 50 and b"choraleilluminatio" not in next(iter(box.f.values()))  # encrypted
    u = f"/api/admin/backups/{d['id']}"
    assert ok(a.post(u + "/test"))["items"][0]["test_ok"] and a.post(u + "/file", json={"password": "no"}).status_code == 422
    z = zipfile.ZipFile(io.BytesIO(a.post(u + "/file", json={"password": PW}).content))
    assert "users.json" in z.namelist() and "voice_recordings.json" not in z.namelist() and b"password_hash" not in z.read("users.json")
    with SessionLocal() as db:
        for _ in range(3):
            au.backup_weekly(db, {"weekday": 0, "keep": 2})
    assert len(box.f) == 2  # older copies are gone
    k = next(iter(box.f))
    box.f[k] = box.f[k][:-8] + b"AAAAAAAA"
    with SessionLocal() as db:
        j = str(db.scalar(select(m.BackupJob.id).where(m.BackupJob.file_key == k)))
    t = next(x for x in ok(a.post(f"/api/admin/backups/{j}/test"))["items"] if x["id"] == j)
    assert t["test_ok"] is False and a.post(f"/api/admin/backups/{j}/file", json={"password": PW}).status_code == 409
