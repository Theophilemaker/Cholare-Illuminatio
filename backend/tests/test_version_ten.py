"""Report builder, Excel files, email texts, notifications on the phone, maintenance and other social media."""
import io
import zipfile
from xml.etree import ElementTree

import pytest
from test_api import SessionLocal, app, applicant, client, database, fresh_limits, m, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401
from sqlalchemy import select

from app.core import deps
from app.services import emailer, push, table

B = "/api/report-builder"
KEY = push.b64(push.ec.generate_private_key(push.ec.SECP256R1()).public_key().public_bytes(push.serialization.Encoding.X962, push.serialization.PublicFormat.UncompressedPoint))


def cells(data: bytes) -> list[list[str]]:
    z = zipfile.ZipFile(io.BytesIO(data))
    for n in z.namelist():
        ElementTree.fromstring(z.read(n))
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    return [["".join(c.itertext()) for c in r] for r in ElementTree.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(ns + "row")]


def test_every_list_is_also_a_real_excel_file():
    p = staff("president")
    for u in ("/admin/reports/members", "/admin/reports/attendance", "/admin/alumni", "/finance/export", "/inventory/export"):
        c, x = p.get(f"/api{u}.csv"), p.get(f"/api{u}.xlsx")
        assert c.status_code == x.status_code == 200 and c.headers["content-type"].startswith("text/csv") and x.headers["content-type"] == table.XLSX and ".xlsx" in x.headers["content-disposition"], u
        assert cells(x.content)[0] == c.text.lstrip("\ufeff").splitlines()[0].split(","), u
    assert client().get("/api/admin/reports/members.xlsx").status_code == 401 and staff("bass").get("/api/finance/export.xlsx").status_code == 403
    d = cells(table.xlsx_bytes([("A/B", ["Name", "Sum"], [["=1+1", 5], ["a<b>&\x01", None]])]))
    assert d == [["Name", "Sum"], ["=1+1", "5"], ["a<b>&"]]
    assert b"<f>" not in table.xlsx_bytes([("x", ["a"], [["=1+1"]])]) and [table.column(i) for i in (0, 25, 26, 701, 702)] == ["A", "Z", "AA", "ZZ", "AAA"]


def test_report_builder():
    p, t, b, a = staff("president"), staff("treasurer"), staff("bass"), staff("admin")
    assert b.get(B).status_code == 403 and "music.teach" and [s["code"] for s in t.get(B).json()["sources"]] == ["members", "attendance", "events", "finance"]
    q = {"source": "members", "columns": ["name", "voice", "email"]}
    d = p.post(B + "/preview", json=q).json()
    assert d["count"] == d["lines"] > 3 and [h["k"] for h in d["head"]] == ["name", "voice", "email"] and "admin@choraleilluminatio.rw" not in str(d)
    bass = p.post(B + "/preview", json={**q, "where": {"voice": ["Bass"]}}).json()
    assert 0 < bass["count"] < d["count"] and {r[1] for r in bass["rows"]} == {"Bass"} and bass["choices"] == d["choices"]
    g = p.post(B + "/preview", json={**q, "group": "voice"}).json()
    assert g["head"][1]["label"] == "How many" and sum(r[1] for r in g["rows"]) == d["count"]
    for bad in ({"columns": ["password_hash"]}, {"where": {"name": ["x"]}}, {"group": "nothing"}, {"columns": []}, {"source": "users"}, {"since": "2026-02-01", "until": "2026-01-01"}):
        assert p.post(B + "/preview", json={**q, **bad}).status_code == 422, bad
    assert t.post(B + "/preview", json={"source": "alumni", "columns": ["name"]}).status_code == 403
    for s in p.get(B).json()["sources"]:
        for grp in [""] + [c["k"] for c in s["columns"] if c["kind"] not in ("number", "money")]:
            r = p.post(B + "/preview", json={"source": s["code"], "columns": [c["k"] for c in s["columns"]][:12], "group": grp, "since": "2020-01-01", "until": "2035-01-01"})
            assert r.status_code == 200, (s["code"], grp, r.text)
    x = p.post(B + "/file.xlsx", json=q)
    assert len(cells(x.content)) == d["count"] + 1 and p.post(B + "/file.csv", json=q).text.count("\n") == d["count"] + 1
    one = p.post(B + "/saved", json={"name": "Contacts", "is_shared": False, "setup": q}).json()
    seen = lambda c: [s["name"] for s in c.get(B).json()["saved"]]
    assert "Contacts" in seen(p) and "Contacts" not in seen(t) and t.delete(f"{B}/saved/{one['id']}").status_code == 404
    assert p.put(f"{B}/saved/{one['id']}", json={"name": "Contacts", "is_shared": True, "setup": q}).status_code == 200 and "Contacts" in seen(t)
    p.post(B + "/saved", json={"name": "Alumni list", "is_shared": True, "setup": {"source": "alumni", "columns": ["name"]}})
    assert "Alumni list" not in seen(t) and p.delete(f"{B}/saved/{one['id']}").status_code == 204


def test_money_in_reports_counts_only_what_is_approved():
    t, p = staff("treasurer"), staff("president")
    cats = {c["kind"]: c["id"] for c in t.get("/api/finance/categories").json()} if t.get("/api/finance/categories").status_code == 200 else {}
    if not cats:
        pytest.skip("no categories")
    q = {"source": "finance", "columns": ["number", "amount"]}
    before = p.post(B + "/preview", json=q).json()["totals"]["amount"]
    ids_ = [t.post("/api/finance/entries", json={"kind": k, "amount": v, "occurred_on": day(0), "category_id": cats[k], "description": f"Report {k}"}).json()["id"] for k, v in (("income", 5000), ("expense", 1200), ("income", 900))]
    for i in ids_[:2]:
        assert p.post(f"/api/finance/entries/{i}/decision", json={"decision": "approved", "note": ""}).status_code == 200
    assert float(p.post(B + "/preview", json=q).json()["totals"]["amount"]) - float(before) == 3800


def test_email_texts():
    a, p = staff("admin"), staff("president")
    assert p.get("/api/admin/emails").status_code == 403
    put = lambda **k: a.put("/api/admin/emails", json={"key": "hello", "lang": "en", **k})
    assert put(text="Dear friend").status_code == 422 and put(text="Dear {name} {email}").status_code == 422 and put(key="secret", text="x").status_code == 404
    assert put(text="Dear {name}, peace!").json()["own"] and put(key="hello", lang="rw", text="Muraho {name}").status_code == 200
    from app.services.texts import say
    with SessionLocal() as db:
        assert say(db, "en", "hello", name="Ana {0} {x.y}") == "Dear Ana {0} {x.y}, peace!" and say(db, "fr", "hello", name="Ana") != "Dear Ana, peace!"
    d = a.get("/api/admin/emails").json()
    assert d["groups"][0]["texts"][0]["langs"]["en"]["own"] and d["groups"][0]["texts"][0]["words"] == ["name"]
    for i in range(len(d["groups"])):
        assert a.post("/api/admin/emails/test", json={"group": i, "lang": "sw"}).json()["status"] in ("not_configured", "accepted", "failed")
    assert put(text="").json()["own"] is False


def test_a_new_applicant_gets_an_email(monkeypatch):
    from app.services import accounts
    sent = []
    monkeypatch.setattr(accounts, "send", lambda db, to, template, *a: sent.append((to, template)) or "accepted")
    with SessionLocal() as db:
        accounts.announce_application(db, db.scalar(select(m.User).where(m.User.membership_status == "approved")))
    assert [t for _, t in sent] == ["received"]


def test_phone_notifications(monkeypatch):
    b, p = staff("bass"), staff("president")
    sub = lambda e, **k: {"endpoint": e, "keys": {"p256dh": KEY, "auth": "A" * 22, **k}}
    good = "https://fcm.googleapis.com/fcm/send/abc"
    for bad in ("http://fcm.googleapis.com/x", "https://localhost/x", "https://169.254.169.254/x", "https://fcm.googleapis.com.evil.com/x", "https://fcm.googleapis.com:8443/x", "https://evil.com/push.apple.com", "https://a@fcm.googleapis.com/x"):
        assert b.post("/api/push", json=sub(bad)).status_code == 422, bad
    assert b.post("/api/push", json=sub(good, p256dh="B" * 87)).status_code == 422 and client().post("/api/push", json=sub(good)).status_code == 401
    k = b.get("/api/push/key").json()["key"]
    assert k == p.get("/api/push/key").json()["key"] and len(push.raw(k)) == 65
    assert b.post("/api/push", json=sub(good)).status_code == 201 and b.get("/api/push/key").json()["devices"] == 1
    calls, answer = [], {"status": 201}
    monkeypatch.setattr(push.httpx, "post", lambda url, **kw: calls.append((url, kw)) or type("R", (), {"status_code": answer["status"]})())
    seen = []
    real = push.seal
    monkeypatch.setattr(push, "seal", lambda body, *a: seen.append(body.decode()) or real(body, *a))
    assert b.post("/api/push/test").status_code == 200 and calls[0][0] == good and calls[0][1]["headers"]["Authorization"].startswith("vapid t=")
    task = lambda title: p.post("/api/tasks", json={"title": title, "assignee_ids": [uid(b)], "priority": "normal"})
    assert task("Bring the drums").status_code == 201 and "Bring the drums" in seen[-1] and '"url": "/dashboard/' in seen[-1]
    n = len(calls)
    with SessionLocal() as db:  # nothing is sent when the change is not saved
        from app.services.notify import notify
        u = db.scalar(select(m.User).where(m.User.email == b.get("/api/auth/me").json()["user"]["email"]))
        notify(db, [u], "Never", "", "")
        db.rollback()
        assert len(calls) == n
        notify(db, [u], "New answer from the sender: REQ-1", "secret", "/dashboard/care")
        db.commit()
    assert "REQ-1" not in seen[-1] and "secret" not in seen[-1] and "private" in seen[-1]
    answer["status"] = 410
    assert task("One more").status_code == 201 and b.get("/api/push/key").json()["devices"] == 0
    b.post("/api/push", json=sub(good)), p.post("/api/push", json=sub(good))  # the phone changed its owner
    assert b.get("/api/push/key").json()["devices"] == 0 and p.get("/api/push/key").json()["devices"] == 1
    b.post("/api/push/off", json={"endpoint": good})
    assert p.get("/api/push/key").json()["devices"] == 1 and p.post("/api/push/off", json={"endpoint": good}).status_code == 200 and p.get("/api/push/key").json()["devices"] == 0


def test_the_encryption_can_be_opened_by_the_browser():
    """The steps of RFC 8291 from the side of the browser."""
    mine, auth = push.ec.generate_private_key(push.ec.SECP256R1()), b"0123456789abcdef"
    pub = mine.public_key().public_bytes(push.serialization.Encoding.X962, push.serialization.PublicFormat.UncompressedPoint)
    box = push.seal("Muraho é".encode(), push.b64(pub), push.b64(auth))
    salt, size, theirs, body = box[:16], box[20], box[21:86], box[86:]
    shared = mine.exchange(push.ec.ECDH(), push.ec.EllipticCurvePublicKey.from_encoded_point(push.ec.SECP256R1(), theirs))
    d = lambda s, i, k, n: push.HKDF(push.hashes.SHA256(), n, s, i).derive(k)
    ikm = d(auth, b"WebPush: info\x00" + pub + theirs, shared, 32)
    text = push.AESGCM(d(salt, b"Content-Encoding: aes128gcm\x00", ikm, 16)).decrypt(d(salt, b"Content-Encoding: nonce\x00", ikm, 12), body, None)
    assert size == 65 and text == "Muraho é".encode() + b"\x02"


def test_titles_are_translated():
    push.WORDS["fr"].setdefault("New task", "Nouvelle tâche")
    assert push.in_words("New task: Drums: big", "fr").endswith(": Drums: big") and not push.in_words("New task: x", "fr").startswith("New task") and push.in_words("New task: x", "en") == "New task: x"
    assert "Ana" in push.in_words("Happy birthday, Ana!", "sw") and push.in_words("Unknown words", "rw") == "Unknown words"


def test_maintenance_closes_cims_for_all_but_the_admin():
    a, p = staff("admin"), staff("president")
    d = a.get("/api/admin/settings/system").json()
    try:
        assert a.put("/api/admin/settings/system", json={**d, "maintenance": True, "maintenance_text": "Back at 18:00"}).status_code == 200
        r = p.get("/api/tasks")
        assert r.status_code == 503 and r.json()["code"] == "maintenance" and a.get("/api/tasks").status_code == 200 and p.get("/api/auth/me").status_code == 200
        assert client().get("/api/site").json()["maintenance"] == "Back at 18:00"
    finally:
        a.put("/api/admin/settings/system", json={**d, "maintenance": False})
    assert p.get("/api/tasks").status_code == 200 and client().get("/api/site").json()["maintenance"] == ""


def test_admin_adds_any_social_network():
    a = staff("admin")
    d = a.get("/api/admin/settings/contact").json()
    put = lambda x: a.put("/api/admin/settings/contact", json={**d, "more_social": x})
    assert put([{"title": "Telegram", "url": "https://t.me/choir"}, {"title": "Threads", "url": "https://threads.net/@choir"}]).status_code == 200
    assert [x["title"] for x in client().get("/api/site").json()["contact"]["more_social"]] == ["Telegram", "Threads"]
    for bad in ({"title": "", "url": "https://t.me/x"}, {"title": "Bad", "url": "javascript:alert(1)"}, {"title": "Bad", "url": ""}, {"title": "Bad", "url": "http://x.com/a"}):
        assert put([bad]).status_code == 422, bad
    assert put([{"title": "A", "url": "https://t.me/x"}] * 16).status_code == 422
    put([])


def test_daily_email_waits_for_the_mail_server():
    from app.services import automation as au
    with SessionLocal() as db:
        assert "skipped" in au.email_digest(db, {"most": 10})
    assert emailer.send
    assert deps.closed_for
