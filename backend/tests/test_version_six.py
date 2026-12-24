"""Separate jobs for Admin and President, the Automation Centre, the new assistants and the developer page."""
from datetime import timedelta

import pytest
from sqlalchemy import select

from test_api import PW, SessionLocal, app, applicant, bd, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401

from app.services import automation as au


def test_admin_is_the_developer_and_president_leads_the_choir():
    a, p, s = staff("admin"), staff("president"), staff("superadmin")
    code = lambda c, u: c.get("/api" + u).status_code
    for u in ("/admin/settings/identity", "/admin/settings/custom", "/admin/content/pages", "/admin/content/slides", "/admin/ai", "/admin/developer", "/admin/developer/api"):
        assert (code(a, u), code(p, u), code(s, u)) == (200, 403, 200), u
    for u in ("/finance/entries", "/documents?status=review", "/admin/alumni-report", "/admin/reports", "/admin/content/events", "/admin/content/families", "/admin/content/history"):
        assert (code(p, u), code(s, u)) == (200, 200), u
    for u in ("/finance/entries", "/admin/alumni-report", "/admin/reports", "/admin/content/events", "/admin/content/families", "/admin/content/history"):
        assert code(a, u) == 403, u
    for u in ("/admin/content/news", "/admin/content/faqs", "/admin/audit", "/admin/automation", "/admin/settings/system"):
        assert code(a, u) == code(p, u) == 200, u
    assert staff("secretary").get("/api/admin/content/news").status_code == 200 and staff("secretary").get("/api/admin/content/pages").status_code == 403


def test_nobody_can_climb_to_more_power():
    a, p, s, sec = staff("admin"), staff("president"), staff("superadmin"), staff("secretary")
    reset = lambda c, u: c.post(f"/api/admin/users/{uid(u)}/reset-password").status_code
    assert reset(a, p) == reset(p, a) == reset(a, s) == reset(p, s) == reset(a, sec) == 403
    make = lambda c, roles, n: c.post("/api/admin/users", json={"full_name": "New Person", "email": f"{n}@example.com", "roles": roles}).status_code
    assert make(a, ["treasurer"], "x1") == make(a, ["president"], "x2") == make(p, ["admin"], "x3") == make(p, ["super_admin"], "x4") == 403
    assert make(p, ["treasurer"], "x5") == make(a, [], "x6") == make(s, ["admin", "president"], "x7") == 201
    # a role that was there already is no obstacle when the Admin corrects a name... but a stronger person is
    roles = {r["code"]: r["permissions"] for r in s.get("/api/admin/roles").json()["roles"]}
    put = lambda c, r, perms: c.put(f"/api/admin/roles/{r}", json={"permissions": perms})
    assert put(a, "admin", roles["admin"] + ["finance.view"]).status_code == 403 and put(p, "admin", []).status_code == 403 and put(p, "president", roles["president"] + ["ai.configure"]).status_code == 403
    assert put(a, "member", ["finance.view"]).status_code == 403 and put(p, "member", ["finance.view"]).status_code == 200 and put(p, "member", []).status_code == 200
    assert put(s, "super_admin", []).status_code == 409


def test_admin_does_not_see_money_or_care_in_the_log():
    a, p = staff("admin"), staff("president")
    with SessionLocal() as db:
        for act in ("finance.created", "care.handled", "content.updated"):
            db.add(m.AuditLog(actor_name="x", action=act, summary="zzlog " + act))
        db.commit()
    seen = lambda c: {x["action"] for x in c.get("/api/admin/audit?q=zzlog").json()["items"]}
    assert seen(a) == {"content.updated"} and len(seen(p)) == 3


def test_own_style_is_safe():
    a = staff("admin")
    put = lambda css: a.put("/api/admin/settings/custom", json={"css": css}).status_code
    for bad in ("</style><script>", "@import 'x'", "a{background:url(https://evil.example)}", "a{background:url( 'http://x')}", "a{color:red", "a{content:'\\3c'}", "a{b:url(//x.example/a)}"):
        assert put(bad) == 422, bad
    assert put(".btn-gold{border-radius:4px} a{background:url(/brand/x.svg)}") == 200
    assert "border-radius:4px" in client().get("/api/site").json()["custom"]["css"] and put("") == 200


def test_automation_centre():
    p, a, s = staff("president"), staff("admin"), staff("secretary")
    c = p.get("/api/admin/automation").json()
    assert len(c["items"]) >= 17 and s.get("/api/admin/automation").status_code == 403
    put = lambda code, **k: p.put(f"/api/admin/automation/{code}", json={"is_enabled": True, "params": {}, **k}).status_code
    assert put("nothing") == 404 and put("applications_waiting", params={"days": 0}) == 422 and put("report_week", params={"language": "xx"}) == 422 and put("report_week", params={"language": "rw", "weekday": 2}) == 200
    # a draft waits for a person
    assert p.post("/api/admin/automation/report_week/run").status_code == 200
    w = p.get("/api/admin/automation").json()["waiting"][0]
    assert w["draft_title"].startswith("Raporo") and w["can_decide"]
    other = a.get("/api/admin/automation").json()["waiting"][0]
    assert other["draft"] == "" and not other["can_decide"]
    decide = lambda c, **k: c.post(f"/api/admin/automation/runs/{w['id']}/decide", json={"approve": True, "title": w["draft_title"], "text": w["draft"], **k}).status_code
    assert decide(a) == 403 and decide(p, text="") == 422 and decide(p) == 200 and decide(p) == 409
    assert any(n["title"] == w["draft_title"] for n in s.get("/api/notifications").json()["items"]) and not any(n["title"] == w["draft_title"] for n in staff("bass").get("/api/notifications").json()["items"])
    # switched off = nothing happens
    assert put("report_week", is_enabled=False) == 200 and p.post("/api/admin/automation/report_week/run").status_code == 409 and put("report_week") == 200
    assert p.post("/api/admin/automation/event_changes/run").status_code == 409


def test_one_failure_is_recorded_and_does_not_stop_the_others(monkeypatch):
    p = staff("president")
    monkeypatch.setattr(au.REGISTRY["overdue_tasks"], "run", lambda db, p: 1 / 0)
    with SessionLocal() as db:
        db.query(m.AutomationRun).filter(m.AutomationRun.code == "overdue_tasks").delete()
        db.merge(m.Automation(code="overdue_tasks", params={"weekday": 0}))
        db.commit()
        r = [bd.run_daily(db, "schedule") for _ in range(4)]
        assert r[0]["status"] == "failed" and r[0]["failed"] == ["overdue_tasks"] and "celebrated" in r[0]["birthdays"]
        assert r[3]["status"] == "ok"  # after three attempts it waits for a person
        assert db.scalar(select(m.AutomationRun.attempts).where(m.AutomationRun.code == "overdue_tasks")) == 3
    f = p.get("/api/admin/automation").json()["failed"]
    assert f[0]["error"] == "ZeroDivisionError" and sum(n["title"].startswith("Automation failed") for n in p.get("/api/notifications").json()["items"]) == 1
    monkeypatch.undo()
    assert p.post("/api/admin/automation/overdue_tasks/run").status_code == 200 and p.get("/api/admin/automation").json()["failed"] == []


def test_weekly_work_runs_once_and_changes_are_told():
    s, b = staff("secretary"), staff("bass")
    with SessionLocal() as db:
        db.query(m.AutomationRun).delete()
        db.merge(m.Automation(code="report_week", params={"weekday": 0}))
        db.commit()
        for _ in range(3):
            bd.run_daily(db, "schedule")
        assert db.query(m.AutomationRun).filter(m.AutomationRun.code == "report_week").count() == 1
    ev = {"title": "Moved concert", "kind": "concert", "audience": "members", "status": "published", "starts_at": f"{day(9)}T10:00:00+02:00", "venue": "A"}
    i = s.post("/api/admin/content/events", json=ev).json()["id"]
    put = lambda **k: s.put(f"/api/admin/content/events/{i}", json={**ev, **k})
    titles = lambda: [n["title"] for n in b.get("/api/notifications").json()["items"]]
    put(summary="new words")
    assert "Changed: Moved concert" not in titles()
    put(venue="B")
    assert titles().count("Changed: Moved concert") == 1
    past = s.post("/api/admin/content/events", json={**ev, "title": "Old rehearsal", "kind": "rehearsal", "starts_at": f"{day(-1)}T05:00:00+02:00"})
    assert past.status_code == 201
    with SessionLocal() as db:
        bd.run_daily(db, "schedule"), bd.run_daily(db, "schedule")
    assert titles().count("Record the attendance: Old rehearsal") == 1 and "Prepare now: Moved concert" not in titles()


def test_a_person_can_silence_topics():
    b = staff("bass")
    assert b.put("/api/notifications/settings", json={"muted": ["tasks"]}).status_code == 422 and b.put("/api/notifications/settings", json={"muted": ["news"]}).status_code == 200
    staff("secretary").post("/api/admin/content/news", json={"slug": "quiet", "kind": "announcement", "title": "Quiet news", "is_published": True})
    has = lambda c: any(n["title"] == "Quiet news" for n in c.get("/api/notifications").json()["items"])
    assert not has(b) and has(staff("alto"))
    b.put("/api/notifications/settings", json={"muted": []})


def test_assistants_obey_permissions_and_send_no_names(monkeypatch):
    import app.api.routes.ai as ai
    sent = []
    monkeypatch.setattr(ai, "ask", lambda db, u, a, msgs: sent.append(msgs[0]["content"]) or {"text": "Answer", "provider": "x"})
    can = lambda c: {x["code"] for x in c.get("/api/ai/assistants").json()["items"]}
    b, s, a, p, t = staff("bass"), staff("secretary"), staff("admin"), staff("president"), staff("treasurer")
    assert {"songs", "knowledge", "history", "tutor"} <= can(b) and not {"report", "attendance", "feedback", "leadership", "membership", "alumni"} & can(b)
    assert len(can(p)) == 19 and "membership" in can(s) and not {"membership", "attendance", "alumni"} & can(a) and "membership" not in can(t)
    go = lambda c, k, **x: c.post("/api/ai/assist", json={"assistant": k, "text": "Please help", **x})
    assert go(b, "attendance").status_code == 403 and go(a, "membership").status_code == 403
    names = [u for u in ids(p)]
    for k in ("report", "attendance", "leadership", "membership", "alumni", "feedback", "knowledge", "songs", "history"):
        assert go(p, k).status_code == 200, k
        assert "FACTS FROM CIMS" in sent[-1] and not any(n in sent[-1] for n in names if " " in n) and "@example.com" not in sent[-1], k
    # kept answers are private
    assert go(b, "tutor").status_code == 200 and b.get("/api/ai/answers").json() == []
    go(b, "tutor", keep=True)
    x = b.get("/api/ai/answers").json()[0]
    assert p.get("/api/ai/answers").json() == [] and p.delete(f"/api/ai/answers/{x['id']}").status_code == 200 and len(b.get("/api/ai/answers").json()) == 1
    b.delete(f"/api/ai/answers/{x['id']}")
    assert b.get("/api/ai/answers").json() == []


def test_developer_page_shows_no_secret():
    a = staff("admin")
    from app.core.config import get_settings
    r = a.get("/api/admin/developer")
    c = get_settings()
    assert r.json()["checks"][1]["ok"] and all(v not in r.text for v in (c.app_encryption_key, c.cron_secret, c.proxy_secret) if v)
    g = a.get("/api/admin/developer/api").json()
    assert sum(len(x["items"]) for x in g) > 150
