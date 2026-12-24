"""Committees, tasks, meetings, decisions and finance. Shares the database and helpers of test_api."""
from datetime import timedelta

from test_api import H, PW, SessionLocal, app, applicant, bd, client, database, fresh_limits, png, staff, uid  # noqa: F401


def ids(c):
    return {p["name"]: p["id"] for p in c.get("/api/work/options").json()["people"]}


def day(n=0):
    return (bd.local_now(SessionLocal()).date() + timedelta(days=n)).isoformat()


def test_committee_chair_leads_only_own_committee():
    s, chair, other = staff("secretary"), staff("tenor"), staff("bass")
    p = ids(s)
    T, B = p["Tenor Family Leader"], p["Bass Family Leader"]
    r = s.post("/api/committees", json={"name": "Liturgy", "chair_id": T, "member_ids": [B]})
    assert r.status_code == 201 and set(r.json()["member_ids"]) == {T, B}  # the chair is always a member
    liturgy = r.json()["id"]
    assert s.post("/api/committees", json={"name": "LITURGY"}).status_code == 409
    second = s.post("/api/committees", json={"name": "Logistics", "member_ids": []}).json()["id"]
    assert chair.post("/api/committees", json={"name": "Mine"}).status_code == 403
    task = {"title": "Choose songs", "assignee_ids": [B], "committee_id": liturgy, "due_on": day(1)}
    r = chair.post("/api/tasks", json=task)
    assert r.status_code == 201
    tid = r.json()["id"]
    assert chair.post("/api/tasks", json={**task, "committee_id": second}).status_code == 403
    assert chair.post("/api/tasks", json={**task, "committee_id": None}).status_code == 403
    assert chair.put(f"/api/tasks/{tid}", json={**task, "committee_id": second}).status_code == 403
    assert staff("soprano").get(f"/api/tasks/{tid}").status_code == 404
    # the doer reports, the organiser closes
    go = lambda c, st, note="": c.post(f"/api/tasks/{tid}/progress", json={"status": st, "note": note}).status_code
    assert go(other, "completed") == 403 and go(other, "under_review", "List is in the folder") == 200
    assert any("Ready to check" in n["title"] for n in chair.get("/api/notifications").json()["items"])
    assert go(chair, "in_progress", "Add one psalm") == 200 and go(other, "under_review") == 200 and go(chair, "completed") == 200
    assert go(other, "in_progress") == 403
    d = other.get(f"/api/tasks/{tid}").json()
    assert d["completed_at"] and len(d["updates"]) == 5
    assert other.get("/api/tasks").json()["total"] == 0


def test_task_reminders_are_sent_once():
    s, b = staff("secretary"), staff("bass")
    s.post("/api/tasks", json={"title": "Print programmes", "assignee_ids": [ids(s)["Bass Family Leader"]], "due_on": day(1)})
    s.post("/api/tasks", json={"title": "Late job", "assignee_ids": [ids(s)["Bass Family Leader"]], "due_on": day(-1)})
    assert b.get("/api/tasks?status=overdue").json()["items"][0]["title"] == "Late job"
    for _ in range(2):
        assert s.post("/api/admin/jobs/daily").json()["status"] == "ok"
    titles = [n["title"] for n in b.get("/api/notifications").json()["items"]]
    assert titles.count("Due tomorrow: Print programmes") == 1 and titles.count("Overdue: Late job") == 1


def test_minutes_need_a_second_person():
    s, v, b = staff("secretary"), staff("vicepresident"), staff("bass")
    p = ids(s)
    B = p["Bass Family Leader"]
    r = s.post("/api/meetings", json={"title": "Planning", "starts_at": day() + "T18:00:00+02:00", "people_ids": [B, p["Secretary"]], "agenda": "1. Concert"})
    assert r.status_code == 201
    mid = r.json()["id"]
    assert s.post("/api/meetings", json={"title": "No zone", "starts_at": "2027-01-01T10:00:00"}).status_code == 422
    assert staff("alto").get(f"/api/meetings/{mid}").status_code == 404
    s.put(f"/api/meetings/{mid}/minutes", json={"minutes": "Secret draft", "presence": {B: "present"}})
    assert b.get(f"/api/meetings/{mid}").json()["minutes"] == ""
    assert b.put(f"/api/meetings/{mid}/minutes", json={"minutes": "x"}).status_code == 403
    act = lambda c, d, note="": c.post(f"/api/meetings/{mid}/minutes/decision", json={"decision": d, "note": note}).status_code
    assert act(v, "approve") == 409
    s.put(f"/api/meetings/{mid}/minutes", json={"minutes": "We agreed.", "submit": True})
    assert act(s, "approve") == 403 and act(b, "approve") == 403 and act(v, "approve") == 200
    d = b.get(f"/api/meetings/{mid}").json()
    assert d["minutes"] == "We agreed." and next(x for x in d["people"] if x["id"] == B)["presence"] == "present"
    assert s.put(f"/api/meetings/{mid}/minutes", json={"minutes": "Changed"}).status_code == 409
    assert act(v, "reopen", "typo") == 403 and act(staff("president"), "reopen") == 422 and act(staff("president"), "reopen", "typo") == 200
    r = s.post("/api/decisions", json={"title": "Buy robes", "decided_on": day(), "meeting_id": mid, "responsible_id": B})
    assert r.status_code == 201 and r.json()["number"].endswith("-0001")
    assert b.post("/api/decisions", json={"title": "Mine", "decided_on": day()}).status_code == 403
    assert b.get("/api/decisions").status_code == 403


def test_finance_two_people_and_locked_history():
    t, a, pr, s = staff("treasurer"), staff("superadmin"), staff("president"), staff("secretary")
    for path in ("entries", "summary/2026", "categories", "export.csv"):
        assert s.get(f"/api/finance/{path}").status_code == 403, path
    cat = {(c["kind"], c["name"]): c["id"] for c in t.get("/api/finance/categories").json()}
    year = int(day()[:4])
    inc = {"kind": "income", "amount": "150000.10", "occurred_on": day(), "category_id": cat["income", "Donations"], "description": "Gift", "party": "=HYPERLINK(1)"}
    before = t.get(f"/api/finance/summary/{year}").json()
    e = t.post("/api/finance/entries", json=inc).json()
    assert e["status"] == "pending" and e["currency"] == "RWF" and e["amount"] == "150000.10"
    assert t.get(f"/api/finance/summary/{year}").json()["income"] == before["income"]  # pending money does not count
    for bad in ({"amount": "0"}, {"amount": "-5"}, {"amount": "1.005"}, {"occurred_on": day(1)}, {"category_id": cat["expense", "Transport"]}):
        assert t.post("/api/finance/entries", json={**inc, **bad}).status_code == 422, bad
    dec = lambda c, i, d, note="": c.post(f"/api/finance/entries/{i}/decision", json={"decision": d, "note": note}).status_code
    assert dec(t, e["id"], "approved") == 403 and dec(staff("vicepresident"), e["id"], "approved") == 403
    assert dec(a, e["id"], "approved") == 200 and dec(pr, e["id"], "approved") == 409
    assert t.put(f"/api/finance/entries/{e['id']}", json=inc).status_code == 409
    own = a.post("/api/finance/entries", json={**inc, "kind": "expense", "amount": "50000", "category_id": cat["expense", "Transport"], "description": "Bus"}).json()
    assert dec(a, own["id"], "approved") == 403 and dec(pr, own["id"], "approved") == 200  # even an Admin needs a second person
    x = t.get(f"/api/finance/summary/{year}").json()
    assert (x["income"], x["expense"], x["balance"]) == ("150000.10", "50000.00", "100000.10")
    assert t.get(f"/api/finance/summary/{year + 1}").json()["opening"] == "100000.10"
    # changing someone's rejected record makes you its author
    r = t.post("/api/finance/entries", json=inc).json()
    assert dec(a, r["id"], "rejected") == 422 and dec(a, r["id"], "rejected", "No receipt") == 200
    assert a.put(f"/api/finance/entries/{r['id']}", json=inc).status_code == 200 and dec(a, r["id"], "approved") == 403
    assert dec(pr, own["id"], "voided") == 422 and dec(pr, own["id"], "voided", "Paid twice") == 200
    assert t.get(f"/api/finance/summary/{year}").json()["expense"] == "0.00"
    csv = t.get(f"/api/finance/export.csv?year={year}")
    assert "'=HYPERLINK" in csv.text and "voided" in csv.text and t.get("/api/finance/entries?year=1").status_code == 422
    t.put(f"/api/finance/budget/{year}", json={"amounts": {cat["expense", "Transport"]: "80000"}})
    assert next(c for c in t.get(f"/api/finance/summary/{year}").json()["categories"] if c["id"] == cat["expense", "Transport"])["budget"] == "80000.00"
    cfg = a.get("/api/admin/settings/system").json()
    assert a.put("/api/admin/settings/system", json={**cfg, "currency": "USD"}).status_code == 409


def test_receipts_are_private():
    t = staff("treasurer")
    r = t.post("/api/finance/receipts", files={"file": ("r.png", png(), "image/png")}).json()["id"]
    assert t.get(f"/api/media/{r}/640").status_code == 200
    assert client().get(f"/api/media/{r}/640").status_code == 404 and staff("bass").get(f"/api/media/{r}/640").status_code == 404
    a = staff("admin")
    assert all(x["id"] != r for x in a.get("/api/admin/media").json()["items"]) and a.delete(f"/api/admin/media/{r}").status_code == 404


def test_replies_to_events(capsys):
    e, b = staff("maestro"), staff("bass")
    fams = {f["name"]: f["id"] for f in b.get("/api/site/families").json()}
    mk = lambda **k: e.post("/api/admin/content/events", json={"title": "Practice", "starts_at": day(3) + "T18:00:00+02:00", "status": "published", "audience": "members", **k}).json()["id"]
    ev, alto = mk(), mk(family_id=fams["Alto"])
    assert b.put(f"/api/member/events/{ev}/reply", json={"answer": "no", "note": "Exam"}).status_code == 200
    assert b.put(f"/api/member/events/{ev}/reply", json={"answer": "yes"}).status_code == 200
    assert b.put(f"/api/member/events/{alto}/reply", json={"answer": "yes"}).status_code == 404
    got = e.get(f"/api/admin/events/{ev}/people").json()["replies"]
    assert [(x["name"], x["answer"]) for x in got] == [("Bass Family Leader", "yes")]
    assert b.get(f"/api/admin/events/{ev}/people").status_code == 403


def test_upgrade_keeps_existing_data():
    """A system on version 0001 moves to the newest version, and its roles receive the new permissions."""
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text

    from app.core.db import engine
    cfg = Config("alembic.ini")
    with engine.connect() as c:
        users = c.execute(text("select count(*) from users")).scalar()
    command.downgrade(cfg, "0001")
    command.upgrade(cfg, "head")
    with engine.connect() as c:
        assert c.execute(text("select count(*) from users")).scalar() == users
        assert set(c.execute(text("select permission from role_permissions where role_code='treasurer' and permission like 'finance%'")).scalars()) == {"finance.view", "finance.manage"}
