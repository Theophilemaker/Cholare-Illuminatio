"""The gaps found against the Version 5.0 specification."""
import io
import json
import uuid
import zipfile
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from test_api import SessionLocal, app, applicant, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_version_eleven import docx, iso, titles
from test_work_and_finance import day, ids  # noqa: F401

from app.services import automation as au

PDF = b"%PDF-1.4\n%test\n"


def event(kind="retreat", days=2, **who) -> str:
    with SessionLocal() as db:
        e = m.Event(title=f"{kind} test", kind=kind, status="published", starts_at=datetime.now(timezone.utc) - timedelta(days=days))
        db.add(e)
        db.flush()
        db.add_all(m.AttendanceRecord(event_id=e.id, user_id=uuid.UUID(u), status=s) for u, s in who.items())
        db.commit()
        return str(e.id)


def test_new_kinds_and_evaluation():
    p, b, t, tr, s = staff("president"), staff("bass"), staff("tenor"), staff("treasurer"), staff("secretary")
    for k in ("retreat", "competition", "celebration"):
        r = p.post("/api/admin/content/events", json={"title": k, "kind": k, "starts_at": iso(50), "status": "draft"})
        assert r.status_code == 201, r.text
        p.delete(f"/api/admin/content/events/{r.json()['id']}")
    e = event(**{uid(b): "present", uid(t): "late", uid(tr): "absent", uid(s): "present"})
    rate = lambda c, n, w="": c.put(f"/api/member/events/{e}/rating", json={"stars": n, "comment": w}).status_code
    assert rate(b, 5, "Good food") == 200 and rate(b, 4, "Good songs") == 200 and rate(tr, 1) == 409 and rate(b, 6) == 422 and rate(t, 2, "Too long") == 200
    d = p.get(f"/api/events/{e}/evaluation").json()
    assert d["answers"] == 2 and d["average"] is None and d["comments"] == []  # too few answers to stay without a name
    assert rate(s, 3) == 200
    d = p.get(f"/api/events/{e}/evaluation").json()
    assert d["average"] == 3.0 and d["comments"] == ["Good songs", "Too long"] and "Bass" not in str(d)
    assert b.get(f"/api/events/{e}/evaluation").status_code == 403
    assert p.put(f"/api/events/{e}/evaluation", json={"went_well": "All came", "to_improve": "", "next_steps": "Book early"}).json()["review"]["next_steps"] == "Book early"
    r = p.get(f"/api/reports/event/{e}").json()
    assert r["review"]["went_well"] == "All came" and r["rating"]["average"] == 3.0
    old = event(days=40, **{uid(b): "present"})
    assert b.put(f"/api/member/events/{old}/rating", json={"stars": 5}).status_code == 409
    assert next(x for x in b.get("/api/member/events?when=past").json() if x["id"] == e)["my_rating"] == {"stars": 4, "comment": "Good songs"}


def test_task_categories_and_song_guidance():
    p, b, a = staff("president"), staff("bass"), staff("admin")
    r = p.post("/api/tasks", json={"title": "Book the bus", "category": "logistics", "assignee_ids": [uid(b)]})
    assert r.json()["category"] == "logistics" and p.post("/api/tasks", json={"title": "Xx", "category": "unknown", "assignee_ids": [uid(b)]}).status_code == 422
    seen = lambda c: [t["title"] for t in b.get(f"/api/tasks?category={c}").json()["items"]]
    assert "Book the bus" in seen("logistics") and "Book the bus" not in seen("finance")
    x = a.post("/api/admin/content/songs", json={"title": "Guided song", "skills": "Long breath", "guidance": "Speak the text first"}).json()
    e = event("rehearsal", -2)
    with SessionLocal() as db:
        db.add(m.RehearsalItem(event_id=uuid.UUID(e), position=0, minutes=10, title="Sing", song_id=uuid.UUID(x["id"])))
        db.commit()
    i = b.get(f"/api/music/rehearsals/{e}").json()["items"][0]
    assert i["skills"] == "Long breath" and i["guidance"] == "Speak the text first"


def test_receipts_as_pdf():
    t, p, b = staff("treasurer"), staff("president"), staff("bass")
    up = t.post("/api/finance/receipts", files={"file": ("r.pdf", PDF, "application/pdf")}).json()
    assert up["file_id"] and not up["id"] and t.post("/api/finance/receipts", files={"file": ("r.png", png(), "image/png")}).json()["id"]
    with SessionLocal() as db:
        cat = str(db.scalar(select(m.FinanceCategory.id).where(m.FinanceCategory.kind == "expense")))
    e = t.post("/api/finance/entries", json={"kind": "expense", "amount": 10, "occurred_on": day(0), "category_id": cat, "description": "Paper", "receipt_file_id": up["file_id"]})
    assert e.status_code == 201 and e.json()["receipt_file_id"] == up["file_id"]
    u = f"/api/private-files/{up['file_id']}"
    assert p.get(u).content == PDF and b.get(u).status_code == 404 and client().get(u).status_code == 401


def test_files_in_forms():
    p, b, t = staff("president"), staff("bass"), staff("tenor")
    form = {"title": "Send your letter", "audience": "members", "steps": ["secretary"], "fields": [{"kind": "file", "label": "Letter"}, {"kind": "text", "label": "Note", "required": False}]}
    assert p.post("/api/form-builder", json={**form, "audience": "public"}).status_code == 422
    f = p.post("/api/form-builder", json=form).json()
    p.post(f"/api/form-builder/{f['id']}/status", json={"status": "open"})
    q = f["fields"][0]["id"]
    mine = b.post("/api/form-files", files={"file": ("letter.pdf", PDF, "x/y")}).json()["id"]
    assert b.post("/api/form-files", files={"file": ("x.exe", b"MZ123", "x/y")}).status_code == 422
    send = lambda c, v: c.post(f"/api/my-forms/{f['id']}", json={"answers": {q: v}})
    assert send(t, mine).status_code == 422 and send(b, "nonsense").status_code == 422 and send(b, None).status_code == 422
    e = send(b, mine).json()
    assert e["files"] == {mine: "letter.pdf"}
    u = f"/api/private-files/{mine}"
    assert b.get(u).content == PDF and staff("secretary").get(u).status_code == 200 and t.get(u).status_code == 404
    lost = b.post("/api/form-files", files={"file": ("lost.pdf", PDF, "x/y")}).json()["id"]
    with SessionLocal() as db:
        for i in (mine, lost):
            db.get(m.PrivateFile, uuid.UUID(i)).created_at = datetime.now(timezone.utc) - timedelta(days=3)
        db.commit()
        au.cleanup(db, {})
        db.commit()
    assert b.get(u).status_code == 200 and b.get(f"/api/private-files/{lost}").status_code == 404


def test_summaries_of_documents(monkeypatch):
    from app.ai import provider
    s, p, b = staff("secretary"), staff("president"), staff("bass")
    sent = []
    monkeypatch.setattr(provider, "ask", lambda db, u, name, msgs: sent.append(str(msgs)) or {"text": "Short words.", "provider": "x"})

    def add(title, audience, people=()):
        d = s.post("/api/documents", json={"title": title, "category": "policy", "audience": audience, "people_ids": list(people)}).json()["id"]
        version(d)
        return d

    def version(d):
        v = s.post(f"/api/documents/{d}/versions", files={"file": ("p.docx", docx("Come on time to every rehearsal."), "x")}).json()["versions"][0]["id"]
        s.post(f"/api/documents/versions/{v}", json={"action": "submit"}), p.post(f"/api/documents/versions/{v}", json={"action": "approve"})
    d, private = add("Time rules", "members"), add("Private paper", "people", [uid(b)])
    assert not au.config(SessionLocal(), "document_summaries")[0]  # nothing goes to an AI service before the Admin wants it
    with SessionLocal() as db:
        assert au.document_summaries(db, {"language": "en", "leaders": False})["summaries"] >= 1
    assert "Come on time" in str(sent) and "Private paper" not in str(sent)
    get = lambda c: c.get(f"/api/documents/{d}").json()
    assert "summary" not in get(b) and get(s)["summary_status"] == "draft"
    assert s.put(f"/api/documents/{d}/summary", json={"text": "Be on time."}).status_code == 200 and get(b)["summary"] == "Be on time."
    assert b.put(f"/api/documents/{d}/summary", json={"text": "x"}).status_code == 403 and p.post(f"/api/documents/{private}/summary").status_code == 409
    version(d)
    assert "summary" not in get(b)  # a new version needs a new summary
    assert s.post(f"/api/documents/{d}/summary").json()["summary_status"] == "draft"


def test_ai_cost():
    a = staff("admin")
    with SessionLocal() as db:
        db.add_all([m.AIProvider(name="Paid", base_url="https://example.com", api_key_enc="x", price=2), m.AIUsage(assistant="general", provider="Paid", model="m", ok=True, tokens=500_000, seconds=1)])
        db.commit()
    d = a.get("/api/admin/ai").json()
    assert next(u for u in d["usage"] if u["provider"] == "Paid")["cost"] == 1.0 and d["cost"] >= 1.0
    with SessionLocal() as db:
        db.delete(db.scalar(select(m.AIProvider).where(m.AIProvider.name == "Paid")))
        db.commit()


def test_report_drafts():
    with SessionLocal() as db:
        assert not au.config(db, "report_day")[0] and au.config(db, "report_week")[0]
        d = au.report_day(db, {"language": "fr", "ai": False})
        assert d["title"].startswith("Rapport du jour") and set(au.W["year"]) == {"en", "fr", "rw", "sw"}


def test_backup():
    from test_api import PW as PASSWORD
    a, p = staff("admin"), staff("president")
    assert p.post("/api/admin/developer/backup", json={"password": PASSWORD}).status_code == 403 and a.post("/api/admin/developer/backup", json={"password": "wrong"}).status_code == 422
    r = a.post("/api/admin/developer/backup", json={"password": PASSWORD})
    assert r.status_code == 200, r.text
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names, everything = z.namelist(), b"".join(z.read(n) for n in z.namelist())
    assert "users.json" in names and "events.json" in names and not {"login_sessions.json", "server_secrets.json", "care_requests.json", "stored_files.json"} & set(names)
    u = json.loads(z.read("users.json"))[0]
    assert u["email"] and not [k for k in u if "password" in k and k != "must_change_password" or k.endswith(("_hash", "_enc")) or "totp" in k or "recovery" in k], list(u)
    assert b"$argon2" not in everything and b"pbkdf2" not in everything and b"scrypt" not in everything


@pytest.mark.parametrize("path", ["/api/admin/developer/backup"])
def test_backup_needs_a_person(path):
    assert client().post(path, json={"password": "x"}).status_code == 401
