"""Version 20: the two academies, the Musical Excellence Centre and the yearly production."""
from datetime import timedelta

from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok
from test_version_twentytwo import rec

from app.core.deps import now


def uid(c):
    return ok(c.get("/api/auth/me"))["user"]["id"] if "user" in ok(c.get("/api/auth/me")) else ok(c.get("/api/auth/me"))["id"]


def put(c, d, **k):
    keys = ("title", "about", "goals", "category", "level", "section_id", "teacher_id", "starts_on", "ends_on", "certificate", "version")
    lk = ("id", "title", "body", "youtube_id", "resource_id", "quiz_id", "at", "place", "task", "needs_check")
    return c.put(f"/api/course/{d['id']}", json={**{x: d[x] for x in keys}, "lessons": [{x: i[x] for x in lk} for i in d["items"]], **k})


def test_course_from_draft_to_certificate():
    m, p, t, a = staff("maestro"), staff("president"), staff("tenor"), staff("alto")
    assert t.post("/api/courses/vocal", json={"title": "My course", "category": "Breathing"}).status_code == 403 and m.post("/api/courses/leadership/examples").status_code == 403
    ok(m.post("/api/courses/vocal/examples"))
    d = ok(m.get("/api/courses/vocal"))
    assert len(d["courses"]) == 6 and m.post("/api/courses/vocal/examples").status_code == 409 and {c["voice"] for c in d["courses"]} >= {"Soprano", "Alto", "Tenor", "Bass"}
    c = next(x for x in d["courses"] if x["title"].startswith("Tenor"))
    assert ok(t.get("/api/courses/vocal"))["courses"] == [] and t.get(f"/api/course/{c['id']}").status_code == 404  # a draft stays with the teachers
    full = ok(m.get(f"/api/course/{c['id']}"))
    assert put(t, full).status_code == 404 and put(m, full, category="Cooking").status_code == 422
    full = ok(put(m, full, about="For our tenors"))
    assert put(m, {**full, "version": 1}).status_code == 409
    ok(m.post(f"/api/course/{c['id']}/status", json={"status": "open"}))
    # who has not joined sees titles, not the lessons
    seen = ok(t.get(f"/api/course/{c['id']}"))
    assert not seen["inside"] and "body" not in seen["items"][0] and "people" not in seen
    x = ok(t.post(f"/api/course/{c['id']}/join"))
    first, last = x["items"][0], x["items"][-1]
    assert first["body"] and last["needs_check"]
    ok(t.post(f"/api/course/{c['id']}/lessons/{first['id']}", json={"answer": "It was easy"}))
    assert t.post(f"/api/course/{c['id']}/lessons/{last['id']}", json={}).status_code == 422 and a.post(f"/api/course/{c['id']}/lessons/{last['id']}", json={"answer": "x"}).status_code == 404
    r = ok(t.post(f"/api/course/{c['id']}/lessons/{last['id']}", json={"answer": "Softly was better"}))
    assert r["progress"] == 50 and r["items"][-1]["my"]["result"] == "waiting"
    who = ok(m.get("/api/courses/vocal"))["teach"]
    assert who["learners"] == 1 and who["check"][0]["lesson"] == last["title"]
    tid = ok(m.get(f"/api/course/{c['id']}"))["people"][0]["id"]
    fin = {"user_id": tid, "note": "Well done"}
    assert m.post(f"/api/course/{c['id']}/finish", json=fin).status_code == 409
    chk = {"lesson_id": last["id"], "user_id": tid}
    assert m.post(f"/api/course/{c['id']}/check", json={**chk, "result": "again"}).status_code == 422 and t.post(f"/api/course/{c['id']}/check", json={**chk, "result": "done"}).status_code == 403
    ok(m.post(f"/api/course/{c['id']}/check", json={**chk, "result": "done", "feedback": "Good breath"}))
    assert p.post(f"/api/course/{c['id']}/certificate", json={"user_id": tid}).status_code == 409  # not verified yet
    ok(m.post(f"/api/course/{c['id']}/finish", json=fin))
    assert m.post(f"/api/course/{c['id']}/certificate", json={"user_id": tid}).status_code == 403
    ok(p.post(f"/api/course/{c['id']}/certificate", json={"user_id": tid}))
    assert p.post(f"/api/course/{c['id']}/certificate", json={"user_id": tid}).status_code == 409
    mine = ok(t.get(f"/api/course/{c['id']}"))
    assert mine["finished"] and mine["certificate_id"] and any(y["title"] == c["title"] for y in ok(t.get("/api/certificates"))["mine"])
    # a lesson with work of a learner cannot disappear; a course with learners cannot be deleted
    cur = ok(m.get(f"/api/course/{c['id']}"))
    assert put(m, {**cur, "items": cur["items"][1:]}).status_code == 409 and m.delete(f"/api/course/{c['id']}").status_code == 409


def test_leadership_course_assigned_with_own_teacher():
    p, s, b = staff("president"), staff("secretary"), staff("bass")
    sid, bid = uid(s), uid(b)
    c = ok(p.post("/api/courses/leadership", json={"title": "Good meetings now", "category": "Administrative leadership", "teacher_id": sid, "lessons": [{"title": "Agenda", "body": "Write it", "at": (now() + timedelta(hours=20)).isoformat(), "place": "Hall"}]}))
    assert b.get(f"/api/course/{c['id']}").status_code == 404 and p.post(f"/api/course/{c['id']}/people", json={"user_ids": [bid]}).status_code == 409
    ok(s.post(f"/api/course/{c['id']}/status", json={"status": "open"}))  # the teacher runs the own course
    ok(s.post(f"/api/course/{c['id']}/people", json={"user_ids": [bid]}))
    d = ok(b.get("/api/courses/leadership"))
    assert d["todo"][0]["title"] == "Agenda" and d["meetings"][0]["place"] == "Hall" and "teach" not in d and d["courses"][0]["assigned"]
    assert put(s, ok(s.get(f"/api/course/{c['id']}")), teacher_id=bid).status_code == 403
    with app_db() as db:
        from app.services.automation import course_meetings
        assert course_meetings(db, {})["notices"] == 1 and course_meetings(db, {})["notices"] == 0


def app_db():
    from app.core.db import SessionLocal
    return SessionLocal()


def test_music_goals_and_personal_plan_stay_private():
    m, t, a = staff("maestro"), staff("tenor"), staff("alto")
    g = ok(rec(m, "excellence", "aim", "Better harmony", {"voice": "Whole choir", "area": "Harmony", "about": "Sing in tune", "steps": [{"label": "One", "done": True}, {"label": "Two", "done": False}]}))
    assert g["status"] == "running" and g["progress"] == 50 and rec(t, "excellence", "aim", "No", {}).status_code == 403
    x = ok(rec(m, "excellence", "personal", "Plan for the high notes", {"good": "Rhythm", "about": "Breath"}))
    assert t.get(f"/api/centres/excellence/records/{x['id']}").status_code == 404
    ok(m.post(f"/api/centres/excellence/records/{x['id']}/people", json={"user_id": uid(t)}))
    assert ok(t.get(f"/api/centres/excellence/records/{x['id']}"))["title"] == "Plan for the high notes" and a.get(f"/api/centres/excellence/records/{x['id']}").status_code == 404
    seen = ok(a.get("/api/centres/excellence"))
    assert "high notes" not in str(seen) and seen["panel"]["voices"] == [] and len(seen["panel"]["months"]) == 12
    assert "high notes" not in str(ok(staff("president").get("/api/audit"))) if staff("president").get("/api/audit").status_code == 200 else True
    boss = ok(m.get("/api/centres/excellence"))["panel"]
    assert len(boss["voices"]) == 4
    f = m.get("/api/centres/excellence/report?lang=rw")
    assert f.status_code == 200 and f.content[:5] == b"%PDF-" and t.get("/api/centres/excellence/report").status_code == 403


def test_a_song_needs_permission_and_a_second_leader():
    m, p, t = staff("maestro"), staff("president"), staff("tenor")
    song = ok(p.post("/api/admin/content/songs", json={"title": "Ave Verum"}))["id"]
    y = ok(rec(m, "production", "plan", "Production 2027", {"about": "Three songs", "target": 3}))
    base = {"type": "Audio", "stage": "Chosen", "rights": "Not checked"}
    assert rec(m, "production", "piece", "Ave", base).status_code == 422 and rec(m, "production", "piece", "Ave", base, parent_id=y["id"]).status_code == 422
    r = ok(rec(m, "production", "piece", "Ave", {**base, "approved_by": "Me"}, parent_id=y["id"], song_id=song))
    assert "approved_by" not in r["data"]
    put_ = lambda c, **d: c.put(f"/api/centres/production/records/{r['id']}", json={"kind": "piece", "title": "Ave", "parent_id": y["id"], "song_id": song, "data": {**base, **d}})  # noqa: E731
    assert put_(p, stage="Approved").status_code == 422
    assert put_(m, stage="Approved", rights="Free to share").status_code == 422  # the same person
    d = ok(put_(p, stage="Approved", rights="Free to share"))
    assert d["data"]["approved_by"]
    d = ok(put_(m, stage="Published", rights="Free to share"))
    assert d["data"]["approved_by"] and d["data"]["stage"] == "Published"
    assert "approved_by" not in ok(put_(m, stage="Editing", rights="Free to share"))["data"]
    go = lambda c, x: c.post(f"/api/centres/production/records/{r['id']}/stage", json={"stage": x})  # noqa: E731
    assert go(t, "Recording").status_code == 403 and go(m, "Approved").status_code == 422 and go(p, "Dreaming").status_code == 422
    ok(go(p, "Approved"))
    ok(go(m, "Editing"))
    b = ok(t.get("/api/centres/production"))
    assert b["panel"]["pieces"][0]["stage"] == "Editing" and b["panel"]["year"]["target"] == 3
    ok(rec(m, "production", "licence", "Letter of the publisher", {"owner": "Publisher", "allowed": "Record it"}))
    assert "publisher" not in str(ok(t.get("/api/centres/production"))).lower()
