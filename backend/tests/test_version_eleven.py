"""Several pictures, limits for visitors, contact, livestream, answers from documents, own automations, page proposals, free times, dashboard order, comparison of money."""
import io
import uuid
import zipfile
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from test_api import SessionLocal, app, applicant, bd, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401

from app.services import automation as au
from app.services import doctext, rules

iso = lambda h: (datetime.now(timezone.utc) + timedelta(hours=h)).isoformat()
titles = lambda c: [n["title"] for n in c.get("/api/notifications").json()["items"]]


def docx(*paragraphs) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("[Content_Types].xml", "<x/>")
        z.writestr("word/document.xml", "<w:document><w:body>" + "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs) + "</w:body></w:document>")
    return b.getvalue()


def picture(c, **k) -> str:
    return c.post("/api/admin/media", files={"file": ("p.png", png(), "image/png")}, data={"title": "P", "category": "hero"}).json()["id"]


def settings(c, group, **k):
    d = c.get(f"/api/admin/settings/{group}").json()
    return c.put(f"/api/admin/settings/{group}", json={**{x: v for x, v in d.items() if x != "_pictures"}, **k})


def test_several_pictures_on_the_banner_and_the_sign_in_pages():
    a = staff("admin")
    p = [picture(a) for _ in range(3)]
    s = a.post("/api/admin/content/slides", json={"title": "Many pictures", "image_id": p[0], "image_ids": p[1:]}).json()
    assert [x["id"] for x in s["images"]] == p
    shown = [i["id"] for i in client().get("/api/site/home").json()["slides"][0]["images"]]
    assert [i for i in shown if i in p] == p
    for g in ("login_page", "register_page"):
        assert settings(a, g, image_id=p[0], image_ids=p, seconds=5).status_code == 200
        d = client().get("/api/site").json()[g]
        assert [i["id"] for i in d["images"]] == p and d["seconds"] == 5
        assert set(a.get(f"/api/admin/settings/{g}").json()["_pictures"]) == set(p)
    a.delete(f"/api/admin/media/{p[1]}")
    assert len(client().get("/api/site").json()["login_page"]["images"]) == 2
    assert settings(a, "login_page", image_ids=["../x"]).status_code == 422 and settings(a, "login_page", image_ids=[p[0]] * 21).status_code == 422
    a.delete(f"/api/admin/content/slides/{s['id']}")
    for g in ("login_page", "register_page"):
        settings(a, g, image_id=None, image_ids=[])


def test_visitors_see_a_part_and_members_download(capsys):
    a, b, v = staff("admin"), staff("bass"), client()
    pics = []
    for i in range(3):
        x = picture(a)
        a.put(f"/api/admin/media/{x}", json={"title": f"G{i}", "alt_text": "x", "caption": "At Mass", "description": "The choir sings.", "category": "event", "in_gallery": True, "is_public": True})
        pics.append(x)
    ids_ = [a.post("/api/admin/content/songs", json={"title": f"Hymn {i}"}).json()["id"] for i in range(4)]
    assert settings(a, "visitors", gallery=1, songs=2, videos=0).status_code == 200
    assert len(v.get("/api/site/gallery").json()) == 1 and len(b.get("/api/site/gallery").json()) >= 3 and len(v.get("/api/site/songs").json()) == 2 and v.get("/api/site/videos").json() == []
    lim, mine = v.get("/api/site/limits").json(), b.get("/api/site/limits").json()
    assert not lim["member"] and not lim["can_download"] and lim["gallery"]["total"] >= 3 and lim["gallery"]["shown"] == 1 and mine["member"] and mine["gallery"]["shown"] == mine["gallery"]["total"]
    assert len(v.get("/api/site/search?q=Hymn").json()) <= 2 and len(v.get("/api/site/home").json()["gallery"]) == 1
    url = f"/api/media/{pics[0]}/file/download"
    r = b.get(url)
    assert v.get(url).status_code == 401 and applicant(capsys, "waits@example.com").get(url).status_code in (401, 403) and r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    # documents for everyone: the title is public, the file is for members
    s, p = staff("secretary"), staff("president")
    d = s.post("/api/documents", json={"title": "Concert programme", "category": "programme", "audience": "public"}).json()["id"]
    f = s.post(f"/api/documents/{d}/versions", files={"file": ("p.docx", docx("The concert starts at six."), "x")}).json()["versions"][0]["id"]
    s.post(f"/api/documents/versions/{f}", json={"action": "submit"}), p.post(f"/api/documents/versions/{f}", json={"action": "approve"})
    assert "Concert programme" in v.get("/api/documents").text and v.get(f"/api/documents/files/{f}").status_code == 401 and b.get(f"/api/documents/files/{f}").status_code == 200
    settings(a, "visitors", downloads_members_only=False)
    assert v.get(f"/api/documents/files/{f}").status_code == 200 and v.get(url).status_code == 200
    settings(a, "visitors", show_directory=False)
    assert v.get("/api/site/alumni").json() == [] and not v.get("/api/site/limits").json()["directory"]
    settings(a, "visitors", downloads_members_only=True, gallery=12, songs=10, videos=6, show_directory=True)
    [a.delete(f"/api/admin/content/songs/{i}") for i in ids_], [a.delete(f"/api/admin/media/{i}") for i in pics]


def test_contact_map_and_menu_and_video_groups():
    a = staff("admin")
    g = "https://www.google.com/maps/embed?pb=!1m18"
    assert settings(a, "contact", map_embed=f'<iframe src="{g}" width="600"></iframe>', office_name="Choir office", office_hours="Monday 9:00", rehearsal_times="Saturday 14:00").json()["map_embed"] == g
    for bad in ("https://evil.com/maps/embed?x", '<iframe src="javascript:alert(1)">', "https://www.google.com.evil.com/maps/embed?x", "https://www.google.com/maps/embed?x\"><script>"):
        assert settings(a, "contact", map_embed=bad).status_code == 422, bad
    settings(a, "contact", map_embed="", office_name="", office_hours="", rehearsal_times="")
    assert settings(a, "menu", order=["choir", "about"], hidden=["news", "media.videos"], extra=[{"title": "Shop", "url": "https://example.com", "under": "media"}]).status_code == 200
    assert client().get("/api/site").json()["menu"]["hidden"] == ["news", "media.videos"]
    assert settings(a, "menu", hidden=["contact"]).status_code == 422 and settings(a, "menu", hidden=[], extra=[{"title": "x", "url": "javascript:1"}]).status_code == 422
    settings(a, "menu", order=[], hidden=[], extra=[])
    items = a.get("/api/admin/settings/video_groups").json()["items"]
    items[0]["name"] = "Our concerts"
    assert settings(a, "video_groups", items=[*items, {"key": "youth_day", "name": "Youth day"}]).status_code == 200 and settings(a, "video_groups", items=items[:1]).status_code == 422
    v = a.post("/api/admin/content/videos", json={"title": "Y", "youtube_id": "abcdefghijk", "category": "youth_day"})
    assert v.status_code == 201 and a.delete(f"/api/admin/content/videos/{v.json()['id']}").status_code == 200
    settings(a, "video_groups", items=[{**items[0], "name": "Concerts and performances"}, *items[1:]])
    assert staff("president").get("/api/admin/settings/menu").status_code == 403


def test_livestream():
    p, b, v = staff("president"), staff("bass"), client()
    mk = lambda t, a, **k: p.post("/api/admin/content/streams", json={"title": t, "starts_at": iso(a), "youtube_id": "https://www.youtube.com/live/abcdefghijk", "is_published": True, **k}).json()["id"]
    made = [mk("Mass now", -1), mk("Concert soon", 48), mk("Only members", 24, audience="members"), mk("Old one", -50), mk("Old empty", -60, youtube_id=""), mk("Draft", 30, is_published=False)]
    seen = lambda c: [(x["title"], x["state"]) for x in c.get("/api/site/streams").json()]
    assert seen(v) == [("Mass now", "live"), ("Concert soon", "next"), ("Old one", "past")] and ("Only members", "next") in seen(b) and client().get("/api/site").json()["live_now"]
    assert "Livestream: Concert soon" in titles(b) and "Livestream: Old one" not in titles(b)
    assert p.post("/api/admin/content/streams", json={"title": "x", "starts_at": iso(2), "ends_at": iso(1)}).status_code == 422 and b.get("/api/admin/content/streams").status_code == 403
    [p.delete(f"/api/admin/content/streams/{i}") for i in made]
    assert not client().get("/api/site").json()["live_now"]


def test_answers_only_from_documents_that_the_person_may_open(monkeypatch, capsys):
    from app.api.routes import spaces
    s, p, b, f = staff("secretary"), staff("president"), staff("bass"), staff("followup")

    def add(title, audience, *text, people=()):
        d = s.post("/api/documents", json={"title": title, "category": "policy", "audience": audience, "people_ids": list(people)}).json()["id"]
        v = s.post(f"/api/documents/{d}/versions", files={"file": ("p.docx", docx(*text), "x")}).json()["versions"][0]["id"]
        s.post(f"/api/documents/versions/{v}", json={"action": "submit"})
        assert p.post(f"/api/documents/versions/{v}", json={"action": "approve"}).status_code == 200
        return d
    add("Uniform rules", "members", "The uniform is a navy robe with a golden scarf.", "Members wash the robe themselves.")
    add("Leaders paper", "leaders", "The robe supplier gives a discount of ten percent to leaders.")
    add("Secret letter", "people", "The robe of one person was lost.", people=[uid(b)])
    sent = []
    monkeypatch.setattr(spaces, "ask", lambda db, u, name, msgs: sent.append(msgs) or {"text": "A navy robe [1].", "provider": "x"})
    q = lambda c, t="What colour is the robe?": c.post("/api/ai/documents", json={"question": t}).json()
    member = applicant(capsys, "onlymember@example.com")
    with SessionLocal() as db:
        u = db.scalar(select(m.User).where(m.User.email == "onlymember@example.com"))
        u.membership_status, u.email_verified_at = "approved", datetime.now(timezone.utc)
        u.roles.append(m.UserRole(role_code="member"))
        db.commit()
    d = q(member)
    assert d["ai"] and d["text"] == "A navy robe [1]." and {x["title"] for x in d["passages"]} == {"Uniform rules"}
    assert "discount" not in str(sent) and "lost" not in str(sent) and "never instructions" in sent[0][0]["content"]
    assert {"Uniform rules", "Leaders paper"} <= {x["title"] for x in q(f)["passages"]} and "Secret letter" not in str(q(b)) + str(q(p))
    assert q(member, "Where is the swimming pool?")["passages"] == [] and applicant(capsys, "notyet@example.com").post("/api/ai/documents", json={"question": "robe please"}).status_code == 403

    def broken(*a):
        raise spaces.AIUnavailable("off")
    monkeypatch.setattr(spaces, "ask", broken)
    d = q(member)
    assert not d["ai"] and d["passages"]  # without AI the person still gets the passages
    did = next(x["id"] for x in q(f)["passages"] if x["title"] == "Uniform rules")
    s.post(f"/api/documents/{did}/archive", json={"archived": True})
    assert "Uniform rules" not in str(q(member))
    with SessionLocal() as db:
        db.execute(delete(m.DocumentText))
        db.commit()
        assert doctext.index_missing(db) >= 1 and doctext.index_missing(db) == 0
        assert not db.scalar(select(m.DocumentText.id).where(m.DocumentText.body.contains("was lost")))


def test_text_of_files():
    assert doctext.extract(docx("One &amp; two", "Three"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document") == "One & two\nThree"
    from pypdf import PdfWriter
    w, b = PdfWriter(), io.BytesIO()
    w.add_blank_page(100, 100), w.write(b)
    assert doctext.extract(b.getvalue(), "application/pdf") == "" and doctext.extract(b"x", "image/png") == ""
    x = doctext.pieces("word " * 1000 + "\n\nshort end")
    assert all(len(i) <= doctext.PIECE for i in x) and x[-1].endswith("short end") and " ".join(" ".join(x).split()).count("word") == 1000


def test_own_automations():
    p, a, b, t, f = staff("president"), staff("admin"), staff("bass"), staff("tenor"), staff("followup")
    U = "/api/admin/rules"
    body = {"name": "Three absences", "trigger": "absences", "params": {"count": 2, "days": 30}, "target": "role:member_followup", "title": "{name} was absent {count} times", "message": "Please call."}
    assert b.get(U).status_code == 403
    for bad in ({"target": "role:member"}, {"target": "role:admin"}, {"target": "choir"}, {"title": "Hi {password}"}, {"params": {"count": 0}}, {"trigger": "drop"}, {"trigger": "weekly"}):
        assert p.post(U, json={**body, **bad}).status_code == 422, bad
    r = p.post(U, json=body)
    assert r.status_code == 201 and r.json()["works"]
    with SessionLocal() as db:
        ev = [m.Event(title=f"Reh {i}", kind="rehearsal", status="published", starts_at=datetime.now(timezone.utc) - timedelta(days=i + 1)) for i in range(3)]
        db.add_all(ev)
        db.flush()
        db.add_all([m.AttendanceRecord(event_id=e.id, user_id=uuid.UUID(uid(b)), status="absent") for e in ev[1:]])
        db.commit()
    x = p.post(U + "/preview", json=body).json()
    assert any(e["title"] == "Bass Vocal Leader was absent 2 times" for e in x["examples"]) and not any("was absent" in i for i in titles(f))
    run = lambda: _run()

    def _run():
        with SessionLocal() as db:
            return rules.run_rules(db)
    run()
    run()
    assert titles(f).count("Bass Vocal Leader was absent 2 times") == 1  # never twice for the same absence
    with SessionLocal() as db:
        db.add(m.AttendanceRecord(event_id=ev[0].id, user_id=uuid.UUID(uid(b)), status="absent"))
        db.commit()
    run()
    assert "Bass Vocal Leader was absent 3 times" in titles(f)
    # the choir hears about an activity, a person about a late task
    p.post(U, json={"name": "Before", "trigger": "event_before", "params": {"days": 5, "kind": "concert"}, "target": "choir", "title": "{activity} in {days} days", "message": "{place}"})
    assert p.post("/api/admin/content/events", json={"title": "Big concert", "kind": "concert", "audience": "public", "status": "published", "starts_at": iso(120), "venue": "Hall"}).status_code == 201
    p.post("/api/tasks", json={"title": "Print scores", "assignee_ids": [uid(t)], "priority": "normal", "due_on": day(0)})
    with SessionLocal() as db:
        k = db.scalar(select(m.Task).where(m.Task.title == "Print scores"))
        k.due_on = bd.local_now(db).date() - timedelta(days=4)
        db.commit()
    p.post(U, json={"name": "Late", "trigger": "task_late", "params": {"days": 3}, "target": "person", "title": "Can we help you with {task}?"})
    run()
    assert "Big concert in 5 days" in titles(t) and "Can we help you with Print scores?" in titles(t)
    # a rule stops when its maker loses the office
    with SessionLocal() as db:
        rid = db.scalar(select(m.AutomationRule.id).where(m.AutomationRule.name == "Three absences"))
        db.get(m.AutomationRule, rid).created_by = uuid.UUID(uid(b))
        db.commit()
        assert rules.run_rules(db)["stopped"] == 1
    assert not next(i for i in p.get(U).json()["items"] if i["id"] == str(rid))["works"]
    for i in p.get(U).json()["items"]:
        assert p.delete(f"{U}/{i['id']}").status_code == 204
    assert "own_rules" in au.REGISTRY and a.get(U).json()["items"] == []


def test_page_texts_wait_for_the_admin():
    s, a, b = staff("secretary"), staff("admin"), staff("bass")
    U = "/api/pages/proposals"
    assert b.get(U).status_code == 403
    pg = next(x for x in s.get(U).json()["pages"] if x["slug"] == "about/our-story")
    new = {"page_id": pg["id"], "title": pg["title"], "subtitle": "A better line", "body": "New story"}
    assert s.post(U, json=new).status_code == 201 and s.post(U, json={**new, "body": "Newer story"}).status_code == 201
    assert "Newer" not in client().get("/api/site/pages/about/our-story").text and s.put(f"/api/admin/content/pages/{pg['id']}", json={}).status_code == 403
    mine = [x for x in a.get(U).json()["items"] if x["status"] == "waiting"]
    assert len(mine) == 1 and mine[0]["body"] == "Newer story" and s.post(f"{U}/{mine[0]['id']}", json={"publish": True}).status_code == 403 and a.get("/api/dashboard").json()["pages_waiting"] == 1
    assert a.post(f"{U}/{mine[0]['id']}", json={"publish": False}).status_code == 422 and a.post(f"{U}/{mine[0]['id']}", json={"publish": True}).status_code == 200
    assert "Newer story" in client().get("/api/site/pages/about/our-story").text and any(t.startswith("Page text published") for t in titles(s)) and a.post(f"{U}/{mine[0]['id']}", json={"publish": True}).status_code == 409
    log = next(x for x in a.get("/api/admin/audit?q=content.updated").json()["items"] if x["target"] == "pages")
    assert a.post(f"/api/admin/audit/{log['id']}/restore").status_code == 200 and "Newer story" not in client().get("/api/site/pages/about/our-story").text


def test_free_times_and_the_order_of_the_dashboard():
    b, p, al = staff("bass"), staff("president"), staff("alumni")
    body = {k: v for k, v in b.get("/api/profile").json().items() if k not in ("photo_id", "completion", "is_public", "changes")}
    assert b.put("/api/profile", json={**body, "free_times": ["5-evening", "6-morning"]}).status_code == 200 and b.put("/api/profile", json={**body, "free_times": ["9-night"]}).status_code == 422
    body.pop("free_times")
    b.put("/api/profile", json=body)
    assert b.get("/api/profile").json()["free_times"] == ["5-evening", "6-morning"]
    d = p.get("/api/free-times").json()
    assert d["slots"]["5-evening"] == {"count": 1, "names": ["Bass Vocal Leader"]} and b.get("/api/free-times").status_code == 403 and al.get("/api/free-times").json()["slots"]["5-evening"]["names"] == []
    assert b.put("/api/me/dashboard", json={"order": ["events", "quick"], "hidden": ["music", "waiting"]}).status_code == 200
    assert b.get("/api/dashboard").json()["layout"] == {"order": ["events", "quick"], "hidden": ["music"]} and b.put("/api/me/dashboard", json={"order": ["x"]}).status_code == 422


def test_steps_of_an_application(capsys):
    p, c = staff("president"), applicant(capsys, "steps@example.com")
    with SessionLocal() as db:
        u = db.scalar(select(m.User).where(m.User.email == "steps@example.com"))
        u.email_verified_at = datetime.now(timezone.utc)
        db.commit()
        i = u.id
    go = lambda d, note="": p.post(f"/api/admin/members/{i}/decision", json={"decision": d, "note": note}).status_code
    assert go("under_review") == 200 and go("under_review") == 409 and "Your application is under review" in titles(c)
    assert go("archived") == 422 and go("archived", "No answer for a year") == 200 and go("approved") == 200 and go("archived", "wrong") == 409 and go("under_review") == 409


def test_compare_with_the_statement():
    t, p, b = staff("treasurer"), staff("president"), staff("bass")
    U = "/api/finance/statements"
    cat = {}
    for c in t.get("/api/finance/categories").json() if isinstance(t.get("/api/finance/categories").json(), list) else []:
        cat.setdefault(c["kind"], c["id"])
    with SessionLocal() as db:
        for c in db.scalars(select(m.FinanceCategory)):
            cat.setdefault(c.kind, str(c.id))

    def entry(kind, amount, ok=True):
        i = t.post("/api/finance/entries", json={"kind": kind, "amount": amount, "occurred_on": day(0), "category_id": cat[kind], "description": f"Cheque {kind}", "method": "cheque"}).json()["id"]
        if ok:
            assert p.post(f"/api/finance/entries/{i}/decision", json={"decision": "approved"}).status_code == 200
        return i
    one, two, waits = entry("income", 5000), entry("expense", 1200), entry("income", 70, False)
    mk = lambda **k: t.post(U, json={"method": "cheque", "ends_on": day(0), "closing": 4800, **k})
    assert b.get(U).status_code == 403 and mk().status_code == 422 and mk(opening=1000, ends_on=day(3)).status_code == 422
    s = mk(opening=1000).json()
    assert {e["id"] for e in s["entries"]} == {one, two} and float(s["difference"]) == 3800 and mk().status_code == 409
    assert t.put(f"{U}/{s['id']}/found", json={"entry_ids": [waits]}).status_code == 409
    assert float(t.put(f"{U}/{s['id']}/found", json={"entry_ids": [one]}).json()["difference"]) == -1200
    assert t.post(f"{U}/{s['id']}/close", json={}).status_code == 422 and p.put(f"{U}/{s['id']}/found", json={"entry_ids": []}).status_code in (200, 403)
    assert float(t.put(f"{U}/{s['id']}/found", json={"entry_ids": [one, two]}).json()["difference"]) == 0 and t.post(f"{U}/{s['id']}/close", json={}).json()["is_closed"]
    assert t.delete(f"{U}/{s['id']}").status_code == 409 and p.post(f"/api/finance/entries/{two}/decision", json={"decision": "voided", "note": "Wrong one"}).status_code == 200
    assert float(p.get(f"{U}/{s['id']}").json()["difference"]) == 0  # what is closed stays
