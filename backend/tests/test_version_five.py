"""Alumni area, mentorship, history, certificates, handover and printable reports."""
from sqlalchemy import select

from test_api import SessionLocal, app, applicant, bd, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401

NEW = "Sing-Loud-4ever"


def former(s, name="Alice Uwase", email="alice@example.com", **k):
    """Registers on the website, is approved, and gets an account."""
    assert client().post("/api/forms/alumni", json={"full_name": name, "email": email, "consent": True, "occupation": "Nurse", "years_active": "2015–2019", "phone": "+250788000111", "consent_directory": True, **k}).status_code == 201
    r = next(x for x in s.get("/api/admin/content/alumni", params={"q": email}).json()["items"])
    acc = lambda: s.post(f"/api/admin/alumni/{r['id']}/account")
    assert acc().status_code == 409  # not checked yet
    body = {a: r[a] for a in ("email", "full_name", "phone", "years_active", "voice_family", "occupation", "location", "story", "offers_mentorship", "consent_directory")}
    assert s.put(f"/api/admin/content/alumni/{r['id']}", json={**body, "status": "approved"}).status_code == 200
    pw = acc().json()["temporary_password"]
    assert acc().status_code == 409
    c = client()
    assert c.post("/api/auth/login", json={"email": email, "password": pw}).status_code == 200
    assert c.get("/api/alumni/home").status_code == 403  # must choose an own password first
    assert c.post("/api/auth/change-password", json={"current": pw, "password": NEW}).status_code == 200
    return c


def test_alumni_have_their_own_area_and_no_member_rights():
    s, b = staff("secretary"), staff("bass")
    a = former(s)
    home = a.get("/api/alumni/home").json()
    assert home["profile"]["full_name"] == "Alice Uwase" and b.get("/api/alumni/home").status_code == 403
    for path in ("/api/member/events", "/api/polls", "/api/care", "/api/inventory", "/api/recognition", "/api/music/overview", "/api/admin/members", "/api/finance/entries"):
        assert a.get(path).status_code == 403, path
    assert "Alice Uwase" not in ids(s)
    me = {k: home["profile"][k] for k in ("phone", "years_active", "voice_family", "occupation", "location", "story", "offers_mentorship", "consent_directory", "share_contact")}
    row = lambda: next(x for x in a.get("/api/alumni/directory").json() if x["full_name"] == "Alice Uwase")
    assert "email" not in row() and "alice@example.com" not in str(client().get("/api/site/alumni").json())
    assert a.put("/api/alumni/profile", json={**me, "share_contact": True}).json()["status"] == "approved" and row()["email"] == "alice@example.com"
    assert "alice@example.com" not in str(client().get("/api/site/alumni").json())  # shared with alumni only
    # a new public text waits for a leader again
    assert a.put("/api/alumni/profile", json={**me, "story": "Buy now"}).json()["status"] == "pending" and "Alice" not in str(client().get("/api/site/alumni").json())
    # news only for alumni
    s.post("/api/admin/content/news", json={"slug": "for-alumni", "kind": "announcement", "audience": "alumni", "title": "Reunion soon", "is_published": True})
    assert a.get("/api/alumni/home").json()["news"][0]["title"] == "Reunion soon" and a.get("/api/site/news/for-alumni").status_code == 200
    assert b.get("/api/site/news/for-alumni").status_code == 404 and client().get("/api/site/news/for-alumni").status_code == 404
    assert any(n["title"] == "Reunion soon" for n in a.get("/api/notifications").json()["items"]) and not any(n["title"] == "Reunion soon" for n in b.get("/api/notifications").json()["items"])
    # reunion: answer yes; a rehearsal of members cannot be opened
    ev = lambda kind, aud: s.post("/api/admin/content/events", json={"title": kind, "kind": kind, "audience": aud, "status": "published", "starts_at": f"{day(20)}T10:00:00+02:00"}).json()["id"]
    r, x = ev("reunion", "members"), ev("rehearsal", "members")
    assert a.put(f"/api/alumni/events/{r}/reply", json={"answer": "yes"}).status_code == 200 and a.put(f"/api/alumni/events/{x}/reply", json={"answer": "yes"}).status_code == 404


def test_member_becomes_alumni_and_loses_member_rights():
    s, p = staff("secretary"), staff("president")
    b = staff("bass")
    who = ids(s)
    assert s.post(f"/api/admin/members/{who['Bass Family Leader']}/to-alumni").status_code == 409  # still a leader
    pw = p.post("/api/admin/users", json={"full_name": "Paul Mugisha", "email": "paul@example.com", "roles": []}).json()
    u = pw["user"]["id"]
    c = client()
    c.post("/api/auth/login", json={"email": "paul@example.com", "password": pw["temporary_password"]})
    c.post("/api/auth/change-password", json={"current": pw["temporary_password"], "password": NEW})
    assert c.get("/api/polls").status_code == 200 and b.post(f"/api/admin/members/{u}/to-alumni").status_code == 403
    assert s.post(f"/api/admin/members/{u}/to-alumni").status_code == 200 and c.get("/api/polls").status_code == 401  # signed out
    c.post("/api/auth/login", json={"email": "paul@example.com", "password": NEW})
    assert c.get("/api/polls").status_code == 403 and c.get("/api/alumni/home").status_code == 200
    assert "Paul" not in str(client().get("/api/site/alumni").json()) and s.post(f"/api/admin/members/{u}/to-alumni").status_code == 409


def test_mentorship_needs_three_yeses():
    s, b, t = staff("secretary"), staff("bass"), staff("tenor")
    a = former(s, "Diane Mentor", "diane@example.com", offers_mentorship=True)
    ask = lambda c, **k: c.post("/api/mentorship", json={"topic": "career", "goal": "I would like to become a nurse", **k})
    mentor = next(x for x in b.get("/api/mentorship").json()["mentors"] if x["name"] == "Diane Mentor")
    assert "email" not in mentor and ask(a).status_code == 403 and ask(b, wished_id=ids(s)["Secretary"]).status_code == 422
    assert ask(b, wished_id=mentor["id"]).status_code == 201 and ask(b).status_code == 409
    q = s.get("/api/mentorship").json()["all"][0]
    u = f"/api/mentorship/{q['id']}"
    act = lambda c, action, **k: c.post(u, json={"action": action, **k}).status_code
    assert t.post(u, json={"action": "cancel"}).status_code == 404 and "all" not in b.get("/api/mentorship").json() and act(b, "accept") == 409 and act(a, "accept") == 404
    assert act(s, "propose", mentor_id=mentor["id"]) == 200 and act(b, "propose", mentor_id=mentor["id"]) == 409
    mine = b.get("/api/mentorship").json()["mine"][0]
    assert mine["contact"] is None and mine["mentor"] is None and a.get("/api/mentorship").json()["mentoring"][0]["contact"] is None
    assert act(a, "refuse", note="Too busy") == 200 and act(s, "propose", mentor_id=mentor["id"]) == 200 and act(a, "accept") == 200
    assert b.get("/api/mentorship").json()["mine"][0]["contact"]["email"] == "diane@example.com" and a.get("/api/mentorship").json()["mentoring"][0]["contact"]["name"] == "Bass Family Leader"
    assert act(b, "end") == 200 and b.get("/api/mentorship").json()["mine"][0]["contact"] is None


def test_opportunities_and_support_records():
    s, b = staff("secretary"), staff("bass")
    a = former(s, "Eric Donor", "eric@example.com")
    new = lambda c, **k: c.post("/api/opportunities", json={"title": "Teacher in Huye", "kind": "job", **k})
    assert new(a, url="javascript:alert(1)").status_code == 422 and new(a, closes_on=day(-1)).status_code == 422
    o = new(a, url="https://example.com").json()
    seen = lambda c: [x["title"] for x in c.get("/api/opportunities").json()["items"]]
    assert o["status"] == "pending" and "Teacher in Huye" not in seen(b) and a.post(f"/api/opportunities/{o['id']}", json={"status": "approved"}).status_code == 403
    assert s.post(f"/api/opportunities/{o['id']}", json={"status": "approved"}).status_code == 200 and "Teacher in Huye" in seen(b) and b.post(f"/api/opportunities/{o['id']}", json={"status": "deleted"}).status_code == 404
    who = next(x["id"] for x in s.get("/api/admin/alumni-report").json()["people"] if x["name"] == "Eric Donor")
    give = lambda c, **k: c.post("/api/admin/contributions", json={"alumni_id": who, "kind": "equipment", "description": "Two microphones", "given_on": day(), **k}).status_code
    assert give(b) == 403 and give(s, given_on=day(2)) == 422 and give(s) == 201 and a.get("/api/alumni/home").json()["contributions"][0]["description"] == "Two microphones"
    assert s.get("/api/admin/alumni-report").json()["support"]["equipment"] == 1 and "Eric Donor" in s.get("/api/admin/alumni.csv").text and b.get("/api/admin/alumni.csv").status_code == 403


def test_history_needs_a_source():
    s = staff("secretary")
    mk = lambda **k: s.post("/api/admin/content/history", json={"happened_on": "2015-03-01", "precision": "month", "title": "First rehearsal", **k})
    assert mk(is_published=True).json()["field"] in ("", "is_published", "source") and mk(is_published=True).status_code == 422 and mk().status_code == 201 and staff("bass").get("/api/admin/content/history").status_code == 403
    assert client().get("/api/site/history").json()["items"] == []
    mk(is_published=True, source="Minutes of 1 March 2015")
    h = client().get("/api/site/history").json()["items"]
    assert len(h) == 1 and h[0]["source"].startswith("Minutes")
    assert client().get("/api/site/pages/about/history").json()["body"] == ""  # "being prepared" would now be wrong
    from app.api.routes.ai import knowledge
    with SessionLocal() as db:
        assert "Source: Minutes of 1 March 2015" in knowledge(db)


def test_certificates_can_be_checked_and_withdrawn():
    v, b, a = staff("vicepresident"), staff("bass"), staff("alto")
    who = ids(v)
    body = {"user_ids": [who["Bass Family Leader"]], "guests": ["Guest Singer", "Guest Singer"], "kind": "service", "title": "Certificate of Service", "body": "served the choir.", "signers": [{"name": "Jean", "office": "President"}], "issued_on": day()}
    go = lambda c, **k: c.post("/api/certificates", json={**body, **k})
    assert go(b).status_code == 403 and go(staff("secretary")).status_code == 403 and go(v, user_ids=[who["Vice President"]]).status_code == 403 and go(v, user_ids=[], guests=[]).status_code == 422 and go(v, issued_on=day(1)).status_code == 422
    made = go(v).json()["ids"]
    assert len(made) == 2
    mine = b.get("/api/certificates").json()
    assert "issued" not in mine and len(mine["mine"]) == 1
    c = b.get(f"/api/certificates/{mine['mine'][0]['id']}").json()
    assert c["qr"].startswith("data:image/svg") and a.get(f"/api/certificates/{c['id']}").status_code == 404
    check = lambda code: client().get(f"/api/site/certificate/{code}").json()
    ok = check(c["code"].lower())
    assert ok["valid"] and ok["holder"] == "Bass Family Leader" and "user_id" not in ok and check("AAAAAAAAAAAA") == {"found": False}
    n = [x["number"] for x in v.get("/api/certificates").json()["issued"]]
    assert len(set(n)) == 2 and all(x.startswith("CERT-") for x in n)
    assert b.post(f"/api/certificates/{c['id']}/withdraw", json={"reason": "wrong"}).status_code == 403 and v.post(f"/api/certificates/{c['id']}/withdraw", json={"reason": "Wrong name"}).status_code == 200
    assert not check(c["code"])["valid"] and "Wrong name" not in str(check(c["code"])) and b.get("/api/certificates").json()["mine"] == []
    assert len(v.get("/api/certificates/options").json()["templates"]) == 24


def test_handover_moves_the_open_work():
    p, t, s = staff("president"), staff("treasurer"), staff("secretary")
    who = ids(p)
    s_id, t_id = who["Secretary"], who["Treasurer"]
    start = lambda c, **k: c.post("/api/handovers", json={"office": "Secretary", "outgoing_id": s_id, "incoming_id": t_id, **k})
    assert start(s).status_code == 403 and start(p, incoming_id=s_id).status_code == 422
    h = start(p).json()["id"]
    u = f"/api/handovers/{h}"
    with SessionLocal() as db:
        db.add(m.Task(title="Count the gowns", assignees=[m.TaskAssignee(user_id=uid(s))]))
        db.add(m.InventoryItem(code="HO-1", name="Archive box", category="other", keeper_id=uid(s)))
        db.commit()
    assert s.get("/api/dashboard").json()["handover"][0]["write"] and t.get(u).status_code == 404 and staff("bass").get(u).status_code == 404
    assert any(x["title"] == "Count the gowns" for x in s.get(u).json()["open_work"]["tasks"])
    rep = {"summary": "I kept the members list and wrote the minutes.", "items": [{"label": "Give the office key", "done": True}]}
    assert p.put(u + "/report", json=rep).status_code == 403 and s.put(u + "/report", json={**rep, "summary": "short", "ready": True}).status_code == 422
    assert p.post(u + "/complete", json={}).status_code == 409 and s.put(u + "/report", json={**rep, "ready": True}).json()["status"] == "ready"
    assert t.get(u).json()["summary"].startswith("I kept") and t.put(u + "/report", json=rep).status_code == 403 and s.post(u + "/complete", json={}).status_code == 403
    assert p.post(u + "/complete", json={"move_work": True}).json()["moved"] >= 2
    with SessionLocal() as db:
        task = db.scalar(select(m.Task).where(m.Task.title == "Count the gowns"))
        assert [str(a.user_id) for a in task.assignees] == [uid(t)] and str(db.scalar(select(m.InventoryItem.keeper_id).where(m.InventoryItem.code == "HO-1"))) == uid(t)
    assert s.put(u + "/report", json=rep).status_code == 403 and p.delete(u).status_code == 409


def test_reports_count_the_records():
    p, s, ma = staff("president"), staff("secretary"), staff("maestro")
    year = int(day()[:4])
    r = p.get(f"/api/reports/annual/{year}").json()
    assert r["finance"]["currency"] and r["members"]["now"] == len(ids(p)) and (r["attendance"]["rate"] is None) == (r["attendance"]["total"] == 0)
    assert "finance" not in s.get(f"/api/reports/annual/{year}").json() and staff("bass").get(f"/api/reports/annual/{year}").status_code == 403
    assert s.put(f"/api/reports/annual/{year}", json={"foreword": "Thank you all."}).status_code == 200 and ma.put(f"/api/reports/annual/{year}", json={}).status_code == 403
    assert ma.get(f"/api/reports/annual/{year}").json()["words"]["foreword"] == "Thank you all."
    o = p.get("/api/reports/options").json()
    assert o["events"] and p.get(f"/api/reports/event/{o['events'][0]['id']}").status_code == 200
    c = p.post("/api/committees", json={"name": "Report committee", "chair_id": ids(p)["Secretary"], "member_ids": []})
    cid = c.json().get("id") or p.get("/api/reports/options").json()["committees"][0]["id"]
    assert p.get(f"/api/reports/committee/{cid}/{year}").json()["year"] == year
