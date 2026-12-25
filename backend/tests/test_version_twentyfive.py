"""Version 22: handover steps and paper, finance reports, scorecard, participation, risks, feedback and the homepage updates."""
from datetime import timedelta

from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok
from test_version_twentythree import uid
from test_version_twentytwo import rec

from app.api.routes.accountability import period_of, span
from app.core.deps import now


def test_periods():
    from datetime import date as d
    assert span(2027, "q4") == (d(2027, 10, 1), d(2027, 12, 31)) and span(2028, "m02") == (d(2028, 2, 1), d(2028, 2, 29)) and span(2027, "m12")[1] == d(2027, 12, 31) and span(2027, "q1")[1] == d(2027, 3, 31)
    assert period_of("month", 1, d(2027, 1, 15)) == (d(2026, 12, 1), d(2027, 1, 1), d(2026, 11, 1))
    assert period_of("quarter", 0, d(2027, 2, 1)) == (d(2027, 1, 1), d(2027, 4, 1), d(2026, 10, 1)) and period_of("year", 0, d(2027, 2, 1))[2] == d(2026, 1, 1)


def test_finance_report_needs_two_people_and_names_nobody():
    t, p, a = staff("treasurer"), staff("president"), staff("alto")
    cat = {c["kind"]: c["id"] for c in ok(t.get("/api/finance/categories"))}
    today = now().date()
    for k, amount in (("income", 90000), ("expense", 25000)):
        e = ok(t.post("/api/finance/entries", json={"kind": k, "amount": amount, "occurred_on": str(today), "category_id": cat[k], "description": "Secret Shop bill", "party": "Secret Shop"}))
        ok(p.post(f"/api/finance/entries/{e['id']}/decision", json={"decision": "approved"}))
    body = {"year": today.year, "part": f"m{today.month:02d}", "words": "We bought water."}
    assert a.put("/api/transparency/reports", json=body).status_code == 403 and t.put("/api/transparency/reports", json={**body, "year": today.year + 1}).status_code == 422
    r = next(x for x in ok(t.put("/api/transparency/reports", json=body))["reports"] if x["part"] == body["part"])
    url = f"/api/transparency/reports/{r['id']}"
    assert float(r["figures"]["income"]) >= 90000 and r["figures"]["receipts"] is not None
    assert ok(a.get("/api/transparency")) == {"reports": [], "can_write": False, "view": False} and a.get(url + "/pdf").status_code == 404
    ok(t.post(url, json={"action": "submit"}))
    assert t.post(url, json={"action": "approve"}).status_code == 403 and t.put("/api/transparency/reports", json=body).status_code == 409 and p.post(url, json={"action": "return"}).status_code == 422
    ok(p.post(url, json={"action": "approve"}))
    seen = ok(a.get("/api/transparency"))
    assert len(seen["reports"]) == 1 and "Secret Shop" not in str(seen) and "note" not in seen["reports"][0] and "summary" not in seen
    f = a.get(url + "/pdf?lang=rw")
    assert f.status_code == 200 and f.content[:5] == b"%PDF-"
    boss = ok(p.get("/api/transparency"))
    assert boss["missing"] and boss["decisions"] and boss["summary"]["currency"]


def test_scorecard_and_participation_without_names():
    p, a = staff("president"), staff("alto")
    d = ok(p.get("/api/scorecard?period=month"))
    assert [g["name"] for g in d["groups"]][0] == "Music" and all(i["how"] for g in d["groups"] for i in g["items"]) and d["running"]
    assert p.get("/api/scorecard?period=week").status_code == 422 and p.get("/api/scorecard/pdf?period=year&lang=sw").content[:5] == b"%PDF-"
    names = [x["full_name"] for x in ok(p.get("/api/admin/members"))["items"]] if "items" in ok(p.get("/api/admin/members")) else []
    e = ok(p.get("/api/engagement"))
    assert len(e["choir"]["months"]) == 12 and len(e["choir"]["trend"]) == 4 and not any(n in str(e) for n in names)
    t = staff("treasurer")
    assert "mine" in ok(a.get("/api/engagement")) and "choir" not in ok(a.get("/api/engagement")) and t.get("/api/scorecard").status_code == 200


def test_risks_and_incidents_stay_with_the_leaders():
    p, a, b = staff("president"), staff("alto"), staff("bass")
    ok(rec(p, "risk", "risk", "No generator", {"type": "Places and transport", "chance": "High", "harm": "Medium", "steps": [{"label": "Rent one", "done": False}]}, ends_at=(now() - timedelta(days=2)).isoformat()))
    i = ok(rec(a, "risk", "incident", "Microphone broke", {"type": "Activities", "about": "It fell"}))
    assert i["status"] == "waiting" and b.get(f"/api/centres/risk/records/{i['id']}").status_code == 404
    seen = ok(b.get("/api/centres/risk"))
    assert seen["items"] == [] and seen["panel"] is None and "generator" not in str(seen)
    d = ok(p.get("/api/centres/risk"))
    n = {x["label"]: x["value"] for x in d["numbers"]}
    assert n["High risks"] >= 1 and n["Late checks"] >= 1 and d["panel"]["risks"][0]["title"]
    assert "risks" not in ok(p.get("/api/centres/strategy"))["panel"]


def test_feedback_has_a_responsible_person_and_a_result():
    p, a, b, s = staff("president"), staff("alto"), staff("bass"), staff("secretary")
    ref = ok(a.post("/api/care", json={"kind": "suggestion", "subject": "Start on time", "message": "Rehearsals start late"}))["reference"]
    x = next(r for r in ok(p.get("/api/care/inbox")) if r["reference"] == ref)
    one = ok(p.get(f"/api/care/inbox/{x['id']}"))
    assert uid(s) in [u["id"] for u in one["can_help"]] and uid(a) not in [u["id"] for u in one["can_help"]]
    put = lambda c, **d: c.put(f"/api/care/inbox/{x['id']}", json=d)  # noqa: E731
    assert put(p, topic="Cooking").status_code == 422 and put(p, assigned_id=uid(b)).status_code == 422 and put(b, topic="Music").status_code == 404
    ok(put(p, topic="Rehearsals", assigned_id=uid(s), outcome="We start at 14:00."))
    assert ok(s.get("/api/centres/feedback"))["panel"]["requests"]["me"] == 1 and {"name": "Rehearsals", "count": 1} in ok(s.get("/api/centres/feedback"))["panel"]["requests"]["topics"]
    g = ok(rec(b, "feedback", "proposal", "Songs earlier", {"area": "Music", "about": "Send the songs a week before"}))
    assert g["status"] == "waiting"
    url = f"/api/centres/feedback/records/{g['id']}"
    ok(p.post(url + "/status", json={"status": "running"}))
    ok(p.put(url, json={"kind": "proposal", "title": "Songs earlier", "data": {**g["data"], "result": "Songs come on Monday."}}))
    ok(p.post(url + "/status", json={"status": "done"}))
    d = ok(a.get("/api/centres/feedback"))["panel"]
    assert d["changed"][0]["result"] == "Songs come on Monday." and "requests" not in d and "Start on time" not in str(ok(a.get("/api/centres/feedback")))


def test_handover_steps_receipt_and_paper():
    p, s, b, a = staff("president"), staff("secretary"), staff("bass"), staff("alto")
    h = ok(p.post("/api/handovers", json={"office": "Secretary", "outgoing_id": uid(s), "incoming_id": uid(b)}))
    url = f"/api/handovers/{h['id']}"
    assert b.post(url + "/receive").status_code == 404
    ok(s.put(url + "/report", json={"summary": "I kept the minutes and the letters of the choir.", "items": [{"label": "Keys", "done": True}], "ready": True}))
    x = ok(b.get(url))
    assert x["can_receive"] and s.post(url + "/receive").status_code == 409
    x = ok(b.post(url + "/receive"))
    done = {i["label"]: i["done"] for i in x["steps"]}
    assert done["The new leader has received everything"] and not done["The old access is closed"] and not done["The handover is completed and locked"]
    assert b.get(url + "/pdf?lang=fr").content[:5] == b"%PDF-" and a.get(url + "/pdf").status_code == 404
    d = ok(p.get("/api/handovers"))
    assert d["numbers"]["ready"] >= 1 and "numbers" not in ok(a.get("/api/handovers"))
    ok(p.post(url + "/complete", json={"move_work": False}))


def test_homepage_puts_the_most_important_first():
    p, v = staff("president"), client()
    news = lambda t, **k: ok(p.post("/api/admin/content/news", json={"title": t, "body": "Text", "is_published": True, "published_on": str(now().date()), **k}))  # noqa: E731
    news("Older one")
    news("Bus leaves earlier", is_important=True)
    news("Only for us", is_important=True, audience="members")
    ok(p.post("/api/admin/content/events", json={"title": "Big concert", "kind": "concert", "starts_at": (now() + timedelta(days=3)).isoformat(), "status": "published", "audience": "public"}))
    c = ok(p.post("/api/admin/content/events", json={"title": "Open practice", "kind": "event", "starts_at": (now() + timedelta(days=5)).isoformat(), "status": "published", "audience": "public"}))
    ok(p.put(f"/api/admin/content/events/{c['id']}", json={"title": "Open practice", "kind": "event", "starts_at": c["starts_at"], "status": "cancelled", "audience": "public"}))
    ok(p.post("/api/admin/content/events", json={"title": "Secret meeting", "kind": "event", "starts_at": (now() + timedelta(days=1)).isoformat(), "status": "published", "audience": "members"}))
    u = ok(v.get("/api/site/home"))["updates"]
    t = [x["title"] for x in u]
    assert t[:3] == ["Bus leaves earlier", "Open practice", "Big concert"], t
    assert "Only for us" not in str(u) and "Secret meeting" not in str(u) and u[0]["badge"] == "Important" and [x["level"] for x in u] == sorted((x["level"] for x in u), reverse=True)
