"""Journeys with money, files and emergency contacts; check-in at meetings; what a mentor offers and who may fit."""
import re
from datetime import timedelta
from urllib.parse import unquote

from test_api import PW, SessionLocal, app, applicant, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_version_eleven import iso, titles
from test_version_fourteen import ok
from test_version_twelve import PDF
from test_work_and_finance import day, ids  # noqa: F401

from app.api.routes import community as co
from app.core.deps import now


def at(hours):
    return (now() + timedelta(hours=hours)).isoformat()


def test_journey():
    p, b, t, tr = staff("president"), staff("bass"), staff("tenor"), staff("treasurer")
    body = {"title": "Concert in Musanze", "destination": "Musanze", "purpose": "Sing at the cathedral", "budget": 300000, "leaves_at": at(200), "returns_at": at(220), "people_ids": [uid(b), uid(t)]}
    j = ok(p.post("/api/travel", json=body))
    u = f"/api/travel/{j['id']}"
    assert j["budget"] == 300000 and j["money"]["spent"] == "0" and not j["emergency"]
    f = f"/api/files/travel/{j['id']}"
    ok(p.post(f, files={"file": ("ticket.pdf", PDF, "x")}))
    assert b.get(f).status_code == 404  # still a draft
    ok(p.post(u + "/status", json={"status": "open"}))
    d = ok(b.get(f))
    assert len(d["items"]) == 1 and not d["can_add"] and b.get(f"/api/attachments/{d['items'][0]['id']}").content == PDF and staff("alto").get(f).status_code == 404
    mine = ok(b.get(u))
    assert mine["purpose"] and "budget" not in mine and "money" not in mine and "emergency" not in mine
    # money goes through finance
    c = next(x for x in ok(tr.get("/api/finance/categories")) if x["kind"] == "expense")["id"]
    assert any(x["id"] == j["id"] for x in ok(tr.get("/api/finance/journeys"))) and b.get("/api/finance/journeys").status_code == 403
    e = ok(tr.post("/api/finance/entries", json={"kind": "expense", "amount": "45000", "occurred_on": day(0), "category_id": c, "description": "Bus", "travel_id": j["id"]}))
    assert ok(p.get(u))["money"]["spent"] == "0"
    ok(p.post(f"/api/finance/entries/{e['id']}/decision", json={"decision": "approved"}))
    assert ok(p.get(u))["money"]["spent"].startswith("45000")
    assert tr.post("/api/finance/entries", json={"kind": "expense", "amount": "1", "occurred_on": day(0), "category_id": c, "description": "Bus", "travel_id": uid(b)}).status_code == 422
    # emergency contacts: only close to the journey, only for organisers, only for those who come
    ok(b.put(u + "/answer", json={"answer": "yes"}))
    assert p.post(u + "/emergency").status_code == 409
    ok(p.put(u, json={**body, "leaves_at": at(30), "returns_at": at(50)}))
    assert [x["id"] for x in ok(p.post(u + "/emergency"))] == [uid(b)] and b.post(u + "/emergency").status_code == 404
    with SessionLocal() as db:
        assert db.query(m.AuditLog).filter_by(action="travel.emergency").count() == 1


def test_meeting_check_in():
    s, b, t = staff("secretary"), staff("bass"), staff("tenor")
    x = ok(s.post("/api/meetings", json={"title": "Council", "starts_at": at(0.2), "people_ids": [uid(b), uid(s)]}))
    u = f"/api/meetings/{x['id']}"
    assert b.get(u + "/screen").status_code == 403
    d = ok(s.get(u + "/screen"))
    code = lambda step=0: co.door_code(f"meeting:{x['id']}", int(now().timestamp()) // co.SECONDS + step)
    assert d["came"] == 0 and d["qr"].startswith("data:image/svg")
    assert b.post(u + "/checkin", json={"code": code(-5)}).status_code == 409 and t.post(u + "/checkin", json={"code": code()}).status_code == 409
    assert b.post(u + "/checkin", json={"code": co.door_code(x["id"], int(now().timestamp()) // co.SECONDS)}).status_code == 409  # the code of an activity does not open a meeting
    assert not ok(b.post(u + "/checkin", json={"code": code()}))["again"] and ok(b.post(u + "/checkin", json={"code": code()}))["again"]
    # the card, scanned by the organiser
    b.get("/api/card"), s.get("/api/card"), t.get("/api/card")
    with SessionLocal() as db:
        card = {n: "CIMS:" + db.get(m.User, uid(c)).card_code for n, c in (("s", s), ("t", t))}
    assert ok(s.post(u + "/scan", json={"code": card["s"]}))["came"] == 2 and s.post(u + "/scan", json={"code": card["t"]}).status_code == 404 and b.post(u + "/scan", json={"code": card["s"]}).status_code == 403
    # notes that do not name anybody leave the presence as it is
    ok(s.put(u + "/minutes", json={"minutes": "We prayed.", "presence": {}}))
    assert {p["presence"] for p in ok(s.get(u))["people"]} == {"present"}


def test_mentor_matches():
    c, b = staff("alumni"), staff("bass")
    with SessionLocal() as db:
        role = db.get(m.Role, "alumni")
        for n, topics, skills, places in (("Match Teacher", ["technology"], "Python programming, websites", 1), ("Match Singer", ["music"], "Opera", 2)):
            u = m.User(email=n.replace(" ", ".").lower() + "@x.rw", full_name=n, password_hash="x", email_verified_at=now(), membership_status="approved", roles=[m.UserRole(role_code="alumni", role=role)])
            db.add(u)
            db.flush()
            db.add(m.AlumniProfile(user_id=u.id, email=u.email, full_name=n, status="approved", offers_mentorship=True, mentor_topics=topics, mentor_skills=skills, mentor_places=places))
        x = m.Mentorship(mentee_id=uid(b), topic="technology", goal="I hope to build websites with Python programming.")
        db.add(x)
        db.commit()
        i = str(x.id)
    r = ok(c.get(f"/api/mentorship/{i}/matches"))
    assert r[0]["name"] == "Match Teacher" and r[0]["topic"] and {"python", "programming", "websites"} <= set(r[0]["words"]) and r[0]["free"] == 1
    assert b.get(f"/api/mentorship/{i}/matches").status_code == 403
    ok(c.post(f"/api/mentorship/{i}", json={"action": "propose", "mentor_id": r[0]["id"]}))
    me = next(x for x in ok(b.get("/api/mentorship"))["mentors"] if x["name"] == "Match Teacher")
    assert me["free"] == 0 and me["topics"] == ["technology"] and me["skills"]
