"""Documents, recognition, private requests, polls, inventory and guestbook."""
import io
import zipfile

from sqlalchemy import select, text

from test_api import SessionLocal, app, applicant, bd, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401

PDF = b"%PDF-1.4\n" + b"x" * 500


def docx(extra=""):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("[Content_Types].xml", "x"), z.writestr("word/document.xml", "x")
        if extra:
            z.writestr(extra, "x")
    return b.getvalue()


def test_documents_need_a_second_leader_and_stay_closed():
    s, v, b, p, t = staff("secretary"), staff("vicepresident"), staff("bass"), staff("president"), staff("treasurer")
    mk = lambda **k: s.post("/api/documents", json={"title": "Constitution", "category": "constitution", "audience": "members", **k})
    up = lambda d, data=PDF, name="c.pdf", c=s: c.post(f"/api/documents/{d}/versions", files={"file": (name, data)}, data={"note": "First"})
    assert b.post("/api/documents", json={"title": "xx"}).status_code == 403
    d = mk().json()["id"]
    assert up(d, b"MZ000").status_code == 422 and up(d, docx("word/vbaProject.bin"), "a.docx").status_code == 422 and up(d, PDF + b"0" * 4 * 1024 * 1024).status_code == 413
    r = up(d, docx(), "../Rules <1>.docx").json()
    vid = r["versions"][0]["id"]
    assert r["versions"][0]["file_name"].endswith(".docx") and "<" not in r["versions"][0]["file_name"]
    act = lambda c, v_, a, n="": c.post(f"/api/documents/versions/{v_}", json={"action": a, "note": n}).status_code
    seen = lambda c: [x["title"] for x in c.get("/api/documents").json()["items"]]
    assert "Constitution" not in seen(b) and b.get(f"/api/documents/{d}").status_code == 404 and b.get(f"/api/documents/files/{vid}").status_code == 404 and act(b, vid, "approve") == 404
    assert act(s, vid, "approve") == 403 and act(v, vid, "approve") == 409 and act(s, vid, "submit") == 200 and up(d).status_code == 409
    assert v.get("/api/dashboard").json()["documents_waiting"] == 1
    assert act(v, vid, "return") == 422 and act(v, vid, "return", "Add article 3") == 200
    v2 = up(d).json()["versions"][0]["id"]
    assert act(s, vid, "submit") == 409 and act(s, v2, "submit") == 200 and act(v, v2, "approve") == 200
    assert "Constitution" in seen(b) and "Constitution" not in seen(client()) and b.get(f"/api/documents/files/{v2}").content == PDF and b.get(f"/api/documents/files/{vid}").status_code == 404
    assert "versions" not in b.get(f"/api/documents/{d}").json() and any(o["name"] == "Bass Vocal Leader" for o in s.get(f"/api/documents/{d}").json()["opens"])
    # the approved version stays while a new one is prepared
    v3 = up(d, PDF + b"3").json()["versions"][0]["id"]
    assert b.get(f"/api/documents/{d}").json()["current"]["number"] == 2 and b.get(f"/api/documents/files/{v3}").status_code == 404
    assert s.put(f"/api/documents/{d}", json={"title": "Constitution", "audience": "public"}).status_code == 403
    assert v.put(f"/api/documents/{d}", json={"title": "Constitution", "category": "constitution", "audience": "public"}).status_code == 200
    assert "Constitution" in seen(client()) and client().get(f"/api/documents/files/{v2}").status_code == 401 and b.get(f"/api/documents/files/{v2}").content == PDF  # visitors see the title, members open the file
    assert s.delete(f"/api/documents/{d}").status_code == 409 and s.post(f"/api/documents/{d}/archive", json={"archived": True}).status_code == 200 and "Constitution" not in seen(b) and client().get(f"/api/documents/files/{v2}").status_code == 404
    # nobody approves an own document, not even the President
    x = p.post("/api/documents", json={"title": "Letter", "audience": "leaders"}).json()["id"]
    y = up(x, c=p).json()["versions"][0]["id"]
    assert act(p, y, "submit") == 200 and act(p, y, "approve") == 403 and act(v, y, "approve") == 200 and "Letter" in seen(t)
    # a document for named people: other managers do not even see the title
    n = mk(title="Private letter", audience="people", people_ids=[ids(s)["Bass Vocal Leader"]]).json()["id"]
    y = up(n).json()["versions"][0]["id"]
    assert "Private letter" not in seen(staff("maestro")) and mk(audience="people").status_code == 422
    act(s, y, "submit"), act(v, y, "approve")
    assert "Private letter" in seen(b) and "Private letter" not in seen(staff("alto"))
    with SessionLocal() as db:
        assert not any("Private letter" in a.summary for a in db.scalars(select(m.AuditLog)))


def test_recognition_belongs_to_the_member():
    s, b, a = staff("secretary"), staff("bass"), staff("alto")
    who = ids(s)
    give = lambda c, name, **k: c.post("/api/recognition", json={"user_id": who[name], "kind": "service", "title": "Helped at Easter", "awarded_on": day(), **k})
    assert give(b, "Alto Vocal Leader").status_code == 403 and give(s, "Secretary").status_code == 403 and give(s, "Bass Vocal Leader", awarded_on=day(1)).status_code == 422
    i = give(s, "Bass Vocal Leader").json()["id"]
    wall = lambda c: [x["title"] for x in c.get("/api/recognition").json()["wall"]]
    assert "Helped at Easter" in wall(a) and a.post(f"/api/recognition/{i}/share", json={"shared": False}).status_code == 404
    b.post(f"/api/recognition/{i}/share", json={"shared": False})
    me = b.get("/api/recognition").json()
    assert "Helped at Easter" not in wall(a) and me["mine"][0]["title"] == "Helped at Easter" and {x["kind"] for x in me["milestones"]} == {"years", "attendance", "lessons", "quizzes", "courses", "hours"}
    assert s.get("/api/recognition/ideas").status_code == 200 and a.get("/api/recognition/ideas").status_code == 403 and b.get("/api/dashboard").json()["awards"]


def test_private_requests_reach_only_the_right_people():
    b, s, v, p, ad = staff("bass"), staff("secretary"), staff("vicepresident"), staff("president"), staff("admin")
    ask = lambda c=b, **k: c.post("/api/care", json={"kind": "suggestion", "subject": "More water", "message": "Water at rehearsals", **k})
    refs = lambda c: {x["reference"] for x in c.get("/api/care/inbox").json()}
    r1, r2, r3 = (ask(kind=k).json()["reference"] for k in ("suggestion", "welfare", "safeguarding"))
    assert r1 in refs(s) and r2 not in refs(s) and r3 not in refs(s) and {r1, r2} <= refs(v) and r3 not in refs(v) and {r1, r2, r3} <= refs(p) and b.get("/api/care/inbox").status_code == 403
    rid = next(x["id"] for x in p.get("/api/care/inbox").json() if x["reference"] == r3)
    assert v.get(f"/api/care/inbox/{rid}").status_code == 404 and v.post(f"/api/care/inbox/{rid}", json={"text": "hm"}).status_code == 404
    # the person it is about cannot see it, even with full control
    pid = ids(s)["President"]
    r4 = ask(kind="safeguarding", hidden_from=pid).json()["reference"]
    assert r4 not in refs(p) and r4 in refs(ad) and not any(r4 in n["title"] for n in p.get("/api/notifications").json()["items"])
    p.get(f"/api/care/inbox/{rid}")
    p.post(f"/api/care/inbox/{rid}", json={"text": "Internal note"})
    d = p.post(f"/api/care/inbox/{rid}", json={"text": "We will call you", "to_sender": True}).json()
    assert d["status"] == "in_progress" and d["sender"] == "Bass Vocal Leader" and d["seen_by"][0]["name"] == "President"
    mine = next(x for x in b.get("/api/care").json()["mine"] if x["reference"] == r3)
    assert [n["text"] for n in mine["notes"]] == ["We will call you"] and staff("alto").post(f"/api/care/{rid}/answer", json={"text": "hello"}).status_code == 404
    # anonymous: no name anywhere, and the code opens the answer
    x = ask(kind="complaint", anonymous=True, subject="Quiet voice").json()
    with SessionLocal() as db:
        row = db.scalar(select(m.CareRequest).where(m.CareRequest.reference == x["reference"]))
        assert row.user_id is None and x["code"] not in row.code_hash and row.created_at.minute == 0
        assert not any("Quiet voice" in (a.summary or "") or "More water" in a.summary for a in db.scalars(select(m.AuditLog)))
        qid = row.id
    assert x["reference"] not in str(b.get("/api/care").json())
    s.post(f"/api/care/inbox/{qid}", json={"text": "Thank you", "to_sender": True, "status": "closed"})
    code = lambda c, k: b.post("/api/care/code", json={"code": k, "text": c})
    assert code("", x["code"].lower()).json()["notes"][0]["text"] == "Thank you" and code("", "AAAA-AAAA-AAAA-AAAA").status_code == 404
    assert code("One more thing", x["code"]).json()["status"] == "in_progress"
    with SessionLocal() as db:  # closed requests are forgotten after the chosen time
        db.execute(text("update care_requests set status='closed', closed_at=now()-interval '25 months' where reference=:r"), {"r": r1})
        db.commit()
        assert bd.run_daily(db, "test")["old_requests_deleted"] == 1
    assert r1 not in refs(p) and r2 in refs(p)


def test_polls_one_answer_and_real_anonymity():
    s, b, a, t = staff("secretary"), staff("bass"), staff("alto"), staff("tenor")
    q = [{"kind": "one", "prompt": "Which day?", "options": ["Monday", "Friday"]}, {"kind": "many", "prompt": "Songs?", "options": ["Kyrie", "Gloria"], "is_required": False},
         {"kind": "rating", "prompt": "Last concert?"}, {"kind": "text", "prompt": "Ideas?", "is_required": False}]
    assert b.post("/api/polls", json={"title": "Day", "questions": q}).status_code == 403 and s.post("/api/polls", json={"title": "Day", "questions": [{**q[0], "options": ["A", "A"]}]}).status_code == 422
    p = s.post("/api/polls", json={"title": "Day", "questions": q}).json()
    k, u = [x["id"] for x in p["questions"]], f"/api/polls/{p['id']}"
    vote = lambda c, *v: c.post(u + "/vote", json=dict(zip(k, v)))
    assert b.get(u).status_code == 404 and s.post(u + "/status", json={"status": "open"}).status_code == 200 and s.put(u, json={"title": "Day", "questions": q}).status_code == 409
    assert vote(b).json()["field"] == k[0] and vote(b, "Sunday", [], 4).status_code == 422 and vote(b, "Friday", ["Kyrie", "Other"], 4).status_code == 422 and vote(b, "Friday", [], 9).status_code == 422 and vote(b, "Friday", [], True).status_code == 422
    r = vote(b, "Friday", ["Kyrie"], 4, "More psalms")
    assert r.status_code == 200 and not r.json()["can_see_results"] and vote(b, "Monday", [], 1).status_code == 409
    vote(a, "Friday", ["Kyrie", "Gloria"], 5)
    assert s.get(u).json()["outcome"]["hidden"] and s.get(u + "/export.csv").status_code == 409
    vote(t, "Monday", None, 3, "=cmd()")
    with SessionLocal() as db:
        assert all(x.user_id is None for x in db.scalars(select(m.PollResponse)))
    o = s.get(u).json()["outcome"]["questions"]
    assert [x["count"] for x in o[0]["options"]] == [1, 2] and [x["count"] for x in o[1]["options"]] == [2, 1] and o[2]["average"] == 4.0 and "'=cmd()" in s.get(u + "/export.csv").text
    s.post(u + "/status", json={"status": "closed"})
    assert b.get(u).json()["outcome"]["count"] == 3 and s.post(u + "/status", json={"status": "open"}).status_code == 409
    fam = next(f["id"] for f in s.get("/api/site/sections").json() if f["name"] == "Alto")
    f = s.post("/api/polls", json={"title": "Alto only", "section_id": fam, "questions": q[:1]}).json()["id"]
    s.post(f"/api/polls/{f}/status", json={"status": "open"})
    assert b.get(f"/api/polls/{f}").status_code == 404 and b.post(f"/api/polls/{f}/vote", json={}).status_code == 404 and a.get(f"/api/polls/{f}").status_code == 200


def test_inventory_numbers_always_add_up():
    t, b, a = staff("treasurer"), staff("bass"), staff("alto")
    i = t.post("/api/inventory/items", json={"name": "Choir gown", "category": "uniform", "quantity": 10, "value": "25000.00"}).json()["id"]
    u = f"/api/inventory/items/{i}"
    get = lambda: t.get(u).json()
    assert b.post("/api/inventory/items", json={"name": "xx"}).status_code == 403 and b.get(u).status_code == 403
    pub = next(x for x in b.get("/api/inventory").json()["items"] if x["id"] == i)
    assert pub["free"] == 10 and "value" not in pub and "loans" not in b.get("/api/inventory").json()
    assert b.post(u + "/loans", json={"quantity": 11}).status_code == 409 and b.post(u + "/loans", json={"quantity": 3, "reason": "Concert"}).status_code == 201
    loan = b.get("/api/inventory").json()["mine"][0]["id"]
    act = lambda c, **k: c.post(f"/api/inventory/loans/{loan}", json=k).status_code
    assert act(b, action="give") == 404 and act(a, action="cancel") == 404 and get()["free"] == 10 and act(t, action="give", due_on=day(-1)) == 200 and get()["free"] == 7
    assert next(x for x in t.get("/api/inventory").json()["loans"] if x["id"] == loan)["late"]
    with SessionLocal() as db:
        bd.run_daily(db, "test"), bd.run_daily(db, "test")
    assert sum("Overdue: Choir gown" == n["title"] for n in b.get("/api/notifications").json()["items"]) == 1
    assert t.post(u + "/move", json={"kind": "repair", "quantity": 8}).status_code == 422 and act(t, action="return", damaged=2, missing=2) == 422 and act(t, action="return", damaged=1, missing=1) == 200
    x = get()
    assert (x["free"], x["in_repair"], x["missing"], x["out"]) == (8, 1, 1, 0) and t.put(u, json={"name": "Choir gown", "quantity": 1}).status_code == 422
    t.post(u + "/move", json={"kind": "repaired"}), t.post(u + "/move", json={"kind": "written_off"})
    x = get()
    assert (x["quantity"], x["free"], x["in_repair"], x["missing"]) == (9, 9, 0, 0) and [e["kind"] for e in x["history"]] == ["written_off", "repaired", "missing", "repair", "returned", "lent", "added"]
    assert t.post("/api/inventory/items", json={"name": "Drum", "code": x["code"]}).status_code == 409 and "Choir gown" in t.get("/api/inventory/export.csv").text


def test_guestbook_waits_for_a_leader():
    c, s = client(), staff("secretary")
    say = lambda **k: c.post("/api/forms/guestbook", json={"name": "Visitor", "note": "Beautiful <b>singing</b>", "consent": True, **k})
    assert say(consent=False).status_code == 422 and say().status_code == 201 and say(website="spam", name="Robot").status_code == 201
    assert c.get("/api/site/guestbook").json()["items"] == [] and c.get("/api/admin/guestbook").status_code == 401
    q = s.get("/api/admin/guestbook").json()
    assert [x["name"] for x in q] == ["Visitor"]
    s.post(f"/api/admin/guestbook/{q[0]['id']}", json={"status": "approved"})
    assert c.get("/api/site/guestbook").json()["items"][0]["note"] == "Beautiful <b>singing</b>"
