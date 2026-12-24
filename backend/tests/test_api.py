"""End-to-end API tests on a real PostgreSQL database. Run:  pytest
Uses TEST_DATABASE_URL and EMPTIES that database first."""
import io
import os
import re
from datetime import date, datetime, timedelta, timezone

import pytest

TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/cims_test")
assert "test" in TEST_DB.rsplit("/", 1)[1], "The test database name must contain 'test'"
os.environ.update(DATABASE_URL=TEST_DB, DATABASE_URL_DIRECT=TEST_DB, ENVIRONMENT="development", APP_URL="http://localhost:3000", CRON_SECRET="test-cron-secret-123",
                  APP_ENCRYPTION_KEY="test-key", LOCAL_STORAGE_DIR="/tmp/cims-test-storage", STORAGE_BACKEND="local", SMTP_HOST="",
                  GOOGLE_CLIENT_ID="gid", GOOGLE_CLIENT_SECRET="gsec", MICROSOFT_CLIENT_ID="mid", MICROSOFT_CLIENT_SECRET="msec")

import pyotp  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
from sqlalchemy import select, text  # noqa: E402

from app import cli  # noqa: E402
from app import models as m  # noqa: E402
from app.api.routes import birthdays as bd  # noqa: E402
from app.api.routes import oauth  # noqa: E402
from app.core.db import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

H = {"X-CIMS-Request": "1", "Origin": "http://localhost:3000"}
PW = "Sing-Loud-4ever"


@pytest.fixture(scope="session", autouse=True)
def database(tmp_path_factory):
    with engine.begin() as c:
        c.execute(text("drop schema public cascade; create schema public"))
    command.upgrade(Config("alembic.ini"), "head")
    here = os.getcwd()
    os.chdir(tmp_path_factory.mktemp("seed"))
    cli.seed()
    global STAFF
    STAFF = {l.split()[-2]: l.split()[-1] for l in open("staff-accounts.txt") if "@" in l}
    os.chdir(here)


@pytest.fixture(autouse=True)
def fresh_limits():
    with SessionLocal() as db:
        db.execute(text("delete from rate_limits where key not like 'job:%'"))
        db.commit()


def client():
    return TestClient(app, headers=H)


def staff(name):
    email = f"{name}@choraleilluminatio.rw"
    c = client()
    r = c.post("/api/auth/login", json={"email": email, "password": PW})
    if r.status_code == 401:
        assert c.post("/api/auth/login", json={"email": email, "password": STAFF[email]}).status_code == 200
        assert c.get("/api/dashboard").json()["code"] == "password_change_required"  # locked until changed
        assert c.post("/api/auth/change-password", json={"current": STAFF[email], "password": PW}).status_code == 200
    return c


def link_token(capsys):
    return re.findall(r"#([\w-]+)", capsys.readouterr().out)[-1]


def applicant(capsys, email, name="Test Person"):
    c = client()
    r = c.post("/api/auth/register", json={"full_name": name, "email": email, "phone": "+250788000111", "password": PW, "accept_terms": True})
    assert r.status_code == 201, r.text
    assert r.json()["email_status"] == "not_configured"
    assert c.post("/api/auth/login", json={"email": email, "password": PW}).json()["code"] == "email_unverified"
    t = link_token(capsys)
    assert c.post("/api/auth/verify-email", json={"token": t}).status_code == 200
    assert c.post("/api/auth/verify-email", json={"token": t}).status_code == 400  # single use
    assert c.post("/api/auth/login", json={"email": email, "password": PW}).status_code == 200
    return c


def uid(c):
    return c.get("/api/auth/me").json()["user"]["id"]


def png(w=1200, h=800, fmt="PNG"):
    b = io.BytesIO()
    Image.new("RGB", (w, h), "#071C46").save(b, fmt)
    return b.getvalue()


def test_requests_from_other_sites_are_refused():
    c = TestClient(app)
    assert c.post("/api/auth/login", json={"email": "a@b.co", "password": "x"}).status_code == 403
    assert c.post("/api/auth/login", json={"email": "a@b.co", "password": "x"}, headers={**H, "Origin": "https://evil.example"}).status_code == 403


def test_admin_and_president_have_identical_control():
    a, p = staff("admin"), staff("president")
    ma, mp = a.get("/api/auth/me").json()["user"], p.get("/api/auth/me").json()["user"]
    assert ma["permissions"] == mp["permissions"] and ma["is_full_access"] and mp["is_full_access"]
    for c in (a, p):
        for path in ("settings/identity", "settings/login_page", "settings/register_page", "settings/home", "settings/system", "ai", "audit", "media", "members", "roles", "content/slides"):
            assert c.get(f"/api/admin/{path}").status_code == 200, path
        assert c.put("/api/admin/roles/president", json={"permissions": []}).status_code == 409


def test_membership_flow_and_boundaries(capsys):
    c = applicant(capsys, "uwase@example.com", "Uwase Aline")
    assert c.get("/api/birthdays").status_code == 403 and c.get("/api/member/events").status_code == 403
    for path in ("members", "settings/identity", "ai", "audit", "submissions", "content/slides", "media", "reports"):
        assert c.get(f"/api/admin/{path}").status_code == 403, path
    r = c.put("/api/profile", json={"full_name": "Uwase Aline", "phone": "+250788000111", "applicant_category": "other", "student_number": "X1", "institution": "UR"})
    assert r.status_code == 200 and c.get("/api/profile").json()["student_number"] == ""
    s, me = staff("secretary"), uid(c)
    assert s.post(f"/api/admin/members/{me}/decision", json={"decision": "rejected"}).status_code == 422  # reason required
    fam = s.get("/api/site/families").json()[1]["id"]
    r = s.post(f"/api/admin/members/{me}/decision", json={"decision": "approved", "family_id": fam})
    assert r.status_code == 200 and re.fullmatch(r"CI-\d{4}-0001", r.json()["user"]["membership_number"])
    assert c.get("/api/member/events").status_code == 200
    assert c.get("/api/notifications").json()["unread"] == 1
    # suspension signs the person out at once
    assert s.put(f"/api/admin/members/{me}", json={"account_status": "suspended", "family_id": fam, "reason": "Test"}).status_code == 200
    assert c.get("/api/dashboard").status_code == 401
    assert client().post("/api/auth/login", json={"email": "uwase@example.com", "password": PW}).status_code == 403
    s.put(f"/api/admin/members/{me}", json={"account_status": "active", "family_id": fam})


def test_nobody_can_raise_their_own_rights():
    a, s, v = staff("admin"), staff("secretary"), staff("vicepresident")
    pres = next(u for u in a.get("/api/admin/members?role=president").json()["items"])
    assert v.put(f"/api/admin/members/{pres['id']}", json={"account_status": "suspended", "reason": "x"}).status_code == 403
    assert s.post("/api/admin/users", json={"full_name": "Bad Idea", "email": "x@example.com", "roles": ["admin"]}).status_code == 403
    perms = next(r for r in a.get("/api/admin/roles").json()["roles"] if r["code"] == "secretary")["permissions"]
    assert a.put("/api/admin/roles/secretary", json={"permissions": perms + ["users.manage"]}).status_code == 200
    assert s.post("/api/admin/users", json={"full_name": "Bad Idea", "email": "x@example.com", "roles": ["admin"]}).status_code == 403
    assert s.post(f"/api/admin/users/{pres['id']}/reset-password").status_code == 403
    a.put("/api/admin/roles/secretary", json={"permissions": perms})


def test_last_full_access_account_is_protected():
    a = staff("admin")
    ids = {r: a.get(f"/api/admin/members?role={r}").json()["items"][0]["id"] for r in ("admin", "president", "super_admin")}
    for r in ("president", "super_admin"):
        assert a.put(f"/api/admin/members/{ids[r]}", json={"account_status": "suspended", "reason": "test"}).status_code == 200
    r = a.put(f"/api/admin/users/{ids['admin']}", json={"full_name": "Admin", "email": "admin@choraleilluminatio.rw", "roles": ["member"]})
    assert r.status_code == 409
    for r in ("president", "super_admin"):
        a.put(f"/api/admin/members/{ids[r]}", json={"account_status": "active"})


def test_staff_account_create_edit_reset():
    p = staff("president")
    r = p.post("/api/admin/users", json={"full_name": "New Helper", "email": "Helper@Example.com", "roles": ["maestro"]})
    assert r.status_code == 201
    u, pw = r.json()["user"], r.json()["temporary_password"]
    c = client()
    assert c.post("/api/auth/login", json={"email": "helper@example.com", "password": pw}).status_code == 200
    assert c.get("/api/profile").status_code == 403
    r = p.put(f"/api/admin/users/{u['id']}", json={"full_name": "New Name", "email": "renamed@example.com", "roles": ["secretary", "member"]})
    assert r.status_code == 200 and {x["code"] for x in r.json()["roles"]} == {"secretary", "member"}
    assert c.get("/api/auth/me").json()["user"] is None
    assert p.post(f"/api/admin/users/{u['id']}/reset-password").json()["temporary_password"] != pw


def test_pictures_logo_banner_and_undo():
    a = staff("admin")
    up = lambda data, name="p.png": a.post("/api/admin/media", files={"file": (name, data, "image/png")}, data={"category": "logo"})
    assert up(b"<script>alert(1)</script>").status_code == 422
    assert up(b"<svg xmlns='http://www.w3.org/2000/svg'/>", "x.svg").status_code == 422
    assert up(b"0" * (4 * 1024 * 1024 + 1)).status_code == 413
    pic = up(png()).json()
    r = client().get(f"/api/media/{pic['id']}/640")
    assert r.headers["content-type"] == "image/webp" and Image.open(io.BytesIO(r.content)).width == 640
    ident = a.get("/api/admin/settings/identity").json()
    assert a.put("/api/admin/settings/identity", json={**ident, "logo_id": pic["id"], "motto": "New motto"}).status_code == 200
    assert client().get("/api/site").json()["identity"]["logo"]["id"] == pic["id"]
    # deleting the picture falls back to the built-in logo; undo brings it back
    assert a.delete(f"/api/admin/media/{pic['id']}").status_code == 200
    assert client().get("/api/site").json()["identity"]["logo"] is None
    log = a.get("/api/admin/audit").json()["items"][0]
    assert log["can_undo"] and a.post(f"/api/admin/audit/{log['id']}/restore").status_code == 200
    assert client().get("/api/site").json()["identity"]["logo"]["id"] == pic["id"]
    log = next(x for x in a.get("/api/admin/audit?q=settings").json()["items"])
    a.post(f"/api/admin/audit/{log['id']}/restore")
    assert client().get("/api/site").json()["identity"]["motto"] == "Cantabo Domino in vita mea"
    # banner slides
    slides = client().get("/api/site/home").json()["slides"]
    assert len(slides) == 3
    new = a.post("/api/admin/content/slides", json={"title": "Christmas Concert", "image_id": pic["id"], "position": 9, "primary_label": "Go", "primary_url": "/x"})
    assert new.status_code == 201 and len(client().get("/api/site/home").json()["slides"]) == 4
    assert a.post("/api/admin/content/slides", json={"title": "Bad", "primary_url": "javascript:alert(1)"}).status_code == 422
    assert a.delete(f"/api/admin/content/slides/{new.json()['id']}").status_code == 200
    log = a.get("/api/admin/audit").json()["items"][0]
    assert a.post(f"/api/admin/audit/{log['id']}/restore").status_code == 200
    assert any(s["title"] == "Christmas Concert" for s in client().get("/api/site/home").json()["slides"])
    for g in ("login_page", "register_page"):
        d = a.get(f"/api/admin/settings/{g}").json()
        assert a.put(f"/api/admin/settings/{g}", json={**d, "title": "Hello " + g, "image_id": pic["id"]}).status_code == 200
        assert client().get("/api/site").json()[g]["title"] == "Hello " + g
        a.put(f"/api/admin/settings/{g}", json={**d, "image_id": None})


def test_events_registration_and_attendance(capsys):
    e = staff("maestro")
    soon = (datetime.now(timezone.utc) + timedelta(hours=5)).isoformat()
    ev = e.post("/api/admin/content/events", json={"title": "Open concert", "kind": "concert", "starts_at": soon, "status": "draft", "registration_open": True, "capacity": 1}).json()
    assert client().get(f"/api/site/events/{ev['id']}").status_code == 404  # drafts stay hidden
    body = {k: ev[k] for k in ("title", "kind", "starts_at", "registration_open", "capacity")}
    assert e.put(f"/api/admin/content/events/{ev['id']}", json={**body, "status": "published"}).status_code == 200
    reg = lambda mail: client().post(f"/api/forms/events/{ev['id']}/register", json={"full_name": "Guest", "email": mail}).status_code
    assert [reg("g1@example.com"), reg("g1@example.com"), reg("g2@example.com")] == [201, 201, 409]
    bad = e.post("/api/admin/content/events", json={"title": "x", "starts_at": soon, "ends_at": "2020-01-01T00:00:00Z"})
    assert bad.status_code == 422
    sheet = e.get(f"/api/attendance/events/{ev['id']}").json()["people"]
    alto = staff("alto")
    mine = alto.get(f"/api/attendance/events/{ev['id']}").json()["people"]
    assert mine and all(p["family"] == "Alto" for p in mine) and len(mine) < len(sheet)
    other = next(p for p in sheet if p["family"] == "Bass")
    put = lambda c, u, s="present": c.put(f"/api/attendance/events/{ev['id']}", json={"marks": [{"user_id": u, "status": s}]}).status_code
    assert put(alto, mine[0]["id"]) == 200 and put(alto, other["id"]) == 403 and put(staff("treasurer"), other["id"]) == 403
    assert e.delete(f"/api/admin/content/events/{ev['id']}").status_code == 409  # has history
    csv = e.get("/api/admin/reports/attendance.csv")
    assert "Open concert" in csv.text


def test_birthdays_once_and_private(capsys):
    a = staff("admin")
    today = bd.local_now(SessionLocal()).date()
    dob = date(2000, today.month, today.day).isoformat()
    who = {}
    for vis in ("choir", "leadership", "private"):
        c = applicant(capsys, f"{vis}@example.com", f"Born {vis.title()}")
        a.post(f"/api/admin/members/{uid(c)}/decision", json={"decision": "approved"})
        assert c.put("/api/profile", json={"full_name": f"Born {vis.title()}", "date_of_birth": dob, "birthday_visibility": vis}).status_code == 200
        who[vis] = c
    see = lambda c: {x["name"] for x in c.get("/api/birthdays").json()["items"]}
    assert see(staff("bass")) == {"Born Choir"}
    assert see(a) == {"Born Choir", "Born Leadership"}
    assert "Born Private" in see(who["private"])
    assert all(x["turns"] is None for x in a.get("/api/birthdays").json()["items"])
    cron = lambda key: client().get("/api/jobs/daily", headers={"Authorization": key})
    assert cron("Bearer wrong").status_code == 401
    r = cron("Bearer test-cron-secret-123").json()
    assert r["birthdays"]["celebrated"] == 3
    assert cron("Bearer test-cron-secret-123").json()["birthdays"]["celebrated"] == 0
    assert who["private"].get("/api/birthdays").json()["my_card"]["greeting"]
    titles = [n["title"] for n in staff("bass").get("/api/notifications").json()["items"]]
    assert titles.count("Today is Born Choir's birthday") == 1 and not any("Private" in t or "Born Leadership" in t for t in titles)


def test_leap_day_rule():
    d = date(2004, 2, 29)
    assert bd.celebrated_on(d, 2027, "feb28") == date(2027, 2, 28) and bd.celebrated_on(d, 2027, "mar1") == date(2027, 3, 1)
    assert bd.celebrated_on(d, 2028, "mar1") == date(2028, 2, 29)
    assert bd.next_birthday(date(2000, 1, 2), date(2026, 12, 31), "feb28") == date(2027, 1, 2)


def test_forms_and_alumni_privacy():
    c, s = client(), staff("secretary")
    f = {"full_name": "Visitor", "email": "v@example.com", "subject": "Invitation", "message": "Please sing with us", "consent": True}
    ref = c.post("/api/forms/contact", json=f).json()["reference"]
    assert c.post("/api/forms/contact", json={**f, "consent": False}).status_code == 422
    c.post("/api/forms/contact", json={**f, "website": "http://spam"})
    box = s.get("/api/admin/submissions").json()
    assert box["total"] == 1 and box["items"][0]["reference"] == ref
    assert len(s.put(f"/api/admin/submissions/{box['items'][0]['id']}", json={"status": "answered", "note": "Called"}).json()["history"]) == 2
    for name, ok in (("Listed One", True), ("Hidden One", False)):
        c.post("/api/forms/alumni", json={"full_name": name, "email": "al@example.com", "phone": "+250788111222", "consent": True, "consent_directory": ok})
    assert c.get("/api/site/alumni").json() == []
    for it in s.get("/api/admin/content/alumni").json()["items"]:
        body = {k: v for k, v in it.items() if k not in ("id", "created_at", "updated_at", "user_id", "share_contact")}
        assert s.put(f"/api/admin/content/alumni/{it['id']}", json={**body, "status": "approved"}).status_code == 200
    pub = c.get("/api/site/alumni").json()
    assert [p["full_name"] for p in pub] == ["Listed One"] and "email" not in pub[0] and "phone" not in pub[0]


def test_two_step_sign_in_and_lockout(capsys):
    c = applicant(capsys, "twostep@example.com", "Two Step")
    secret = c.post("/api/auth/2fa/setup").json()["secret"]
    code = pyotp.TOTP(secret).now()
    assert c.post("/api/auth/2fa/enable", json={"code": code}).status_code == 200
    d = client()
    assert d.post("/api/auth/login", json={"email": "twostep@example.com", "password": PW}).json()["mfa_required"]
    assert d.get("/api/dashboard").status_code == 401
    assert d.post("/api/auth/mfa", json={"code": code}).status_code == 401  # a code works once
    later = pyotp.TOTP(secret).at(datetime.now().timestamp() + 30)
    assert d.post("/api/auth/mfa", json={"code": later}).status_code == 200
    assert d.get("/api/dashboard").status_code == 200
    e = client()
    for _ in range(6):
        assert e.post("/api/auth/login", json={"email": "twostep@example.com", "password": "wrong-one-1"}).status_code == 401
    assert e.post("/api/auth/login", json={"email": "twostep@example.com", "password": PW}).status_code == 401  # paused


def test_password_reset(capsys):
    c = applicant(capsys, "forgot@example.com", "Forgetful Person")
    assert c.post("/api/auth/forgot-password", json={"email": "nobody@example.com"}).json() == c.post("/api/auth/forgot-password", json={"email": "forgot@example.com"}).json()
    t = link_token(capsys)
    assert client().post("/api/auth/reset-password", json={"token": t, "password": "password123"}).status_code == 422
    assert client().post("/api/auth/reset-password", json={"token": t, "password": "Another-Song-77"}).status_code == 200
    assert c.get("/api/dashboard").status_code == 401  # old sessions end


def oauth_login(monkeypatch, provider, claims, c=None, link=False):
    c = c or client()
    r = c.get(f"/api/auth/oauth/{provider}/start{'?link=true' if link else ''}", follow_redirects=False)
    state = re.search(r"state=([\w-]+)", r.headers["location"]).group(1)
    assert "code_challenge_method=S256" in r.headers["location"]
    monkeypatch.setattr(oauth, "read_id_token", lambda *a: claims)
    cb = lambda s: c.get(f"/api/auth/oauth/{provider}/callback?code=x&state={s}", follow_redirects=False).headers["location"]
    return c, cb(state)


def test_oauth_rules(monkeypatch, capsys):
    c = client()
    c.get("/api/auth/oauth/google/start", follow_redirects=False)
    forged = c.get("/api/auth/oauth/google/callback?code=x&state=forged", follow_redirects=False)
    assert forged.headers["location"].endswith("error=oauth")
    c, to = oauth_login(monkeypatch, "google", {"sub": "g1", "email": "New@Gmail.com", "email_verified": True, "name": "Google Person"})
    assert to.endswith("/dashboard")
    u = c.get("/api/auth/me").json()["user"]
    assert u["membership_status"] == "pending" and not u["is_member"]  # signing in never grants membership
    # Microsoft's email claim is not proof: it cannot take over an existing account
    _, to = oauth_login(monkeypatch, "microsoft", {"sub": "evil", "email": "admin@choraleilluminatio.rw"})
    assert to.endswith("error=link_first")
    a = staff("treasurer")
    a.get("/api/auth/me")
    _, to = oauth_login(monkeypatch, "microsoft", {"sub": "ok", "email": "t@outlook.com"}, a, link=True)
    assert to.endswith("linked=1")
    b, to = oauth_login(monkeypatch, "microsoft", {"sub": "ok", "email": "t@outlook.com"})
    assert to.endswith("/dashboard") and b.get("/api/auth/me").json()["user"]["email"].startswith("treasurer@")


def test_ai_keys_fallback_and_limits(monkeypatch):
    import httpx

    from app.ai import provider as pv
    a, c = staff("president"), client()
    assert c.post("/api/ai/chat", json={"message": "How do I join the choir?"}).json()["ai"] is False
    assert "Join Our Choir" in c.post("/api/ai/chat", json={"message": "How do I join the choir?"}).json()["text"]
    assert a.post("/api/admin/ai/providers", json={"name": "Inside", "base_url": "https://127.0.0.1/v1", "api_key": "abcdefgh"}).status_code == 422
    for i, n in enumerate(("Google Gemini", "Groq")):
        r = a.post("/api/admin/ai/providers", json={"name": n, "base_url": pv.PRESETS[n], "api_key": f"secret-key-{i}", "model": "m", "priority": i + 1, "is_enabled": True})
        assert r.status_code == 201 and "secret-key" not in r.text
    assert "secret-key" not in a.get("/api/admin/ai").text and "secret-key" not in a.get("/api/admin/audit").text
    with SessionLocal() as db:
        assert all("secret-key" not in p.api_key_enc for p in db.scalars(select(m.AIProvider)))
    calls = []

    def fake(p, messages, max_tokens=0):
        calls.append(p.name)
        if p.name == "Google Gemini":
            raise httpx.HTTPStatusError("quota", request=httpx.Request("POST", "https://x"), response=httpx.Response(429))
        return "answer", 12
    monkeypatch.setattr(pv, "chat", fake)
    r = a.post("/api/ai/assist", json={"assistant": "announcement", "text": "Rehearsal on Friday"})
    assert r.json() == {"text": "answer", "provider": "Groq"} and calls == ["Google Gemini", "Groq"]
    m2 = staff("bass")
    assert m2.post("/api/ai/assist", json={"assistant": "announcement", "text": "hello"}).status_code == 403
    assert m2.post("/api/ai/assist", json={"assistant": "tutor", "text": "What is a clef?"}).status_code == 200
    s = a.get("/api/admin/settings/system").json()
    a.put("/api/admin/settings/system", json={**s, "ai_daily_per_user": 1})
    assert m2.post("/api/ai/assist", json={"assistant": "tutor", "text": "Again"}).status_code == 429
    a.put("/api/admin/settings/system", json=s)


def test_search_does_not_leak():
    s = staff("secretary")
    base = {"title": "Secret zebra plan", "summary": "zebra", "body": "zebra"}
    s.post("/api/admin/content/news", json={**base, "slug": "zebra-draft"})
    s.post("/api/admin/content/news", json={**base, "slug": "zebra-members", "is_published": True, "audience": "members"})
    assert client().get("/api/site/search?q=zebra").json() == [] and client().get("/api/site/news/zebra-members").status_code == 404
    assert s.get("/api/site/news/zebra-members").status_code == 200
    assert client().get("/api/site/search?q=50%25").json() == []
