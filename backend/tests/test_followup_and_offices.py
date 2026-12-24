"""The office Suivi des membres, and offices that the choir adds itself."""
from test_api import SessionLocal, app, applicant, bd, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401


def test_followup_finds_absent_members_and_reminds():
    f, b, s, t = staff("followup"), staff("bass"), staff("secretary"), staff("tenor")
    who = ids(s)
    B, T = who["Bass Family Leader"], who["Tenor Family Leader"]
    for n in (3, 2, 1):
        e = s.post("/api/admin/content/events", json={"title": f"Rehearsal {n}", "kind": "rehearsal", "audience": "members", "status": "published", "starts_at": f"{day(-n)}T10:00:00+02:00"}).json()["id"]
        assert f.put(f"/api/attendance/events/{e}", json={"marks": [{"user_id": B, "status": "absent"}, {"user_id": T, "status": "excused"}]}).status_code == 200
    rows = {x["name"]: x for x in f.get("/api/followup").json()}
    assert rows["Bass Family Leader"]["attention"] and rows["Bass Family Leader"]["in_a_row"] == 3 and not rows["Tenor Family Leader"]["attention"] and "Member Follow-up" not in rows
    assert b.get("/api/followup").status_code == s.get("/api/followup").status_code == staff("admin").get("/api/followup").status_code == 403 and staff("president").get("/api/followup").status_code == 200
    u = f"/api/followup/{B}"
    assert f.post(u, json={"kind": "call", "next_on": day()}).status_code == 422 and f.get(f"/api/followup/{uid(f)}").status_code == 404
    c = f.post(u, json={"kind": "call", "note": "Has exams", "next_on": day(3)}).json()["contacts"][0]
    assert staff("president").delete(f"{u}/{c['id']}").status_code == 403 and "Has exams" in b.get("/api/my-data").text
    with SessionLocal() as db:
        x = db.get(m.FollowUp, __import__("uuid").UUID(c["id"]))
        x.next_on = bd.local_now(db).date()
        db.commit()
        bd.run_daily(db, "schedule"), bd.run_daily(db, "schedule")
    assert [n["title"] for n in f.get("/api/notifications").json()["items"]].count("Contact again: Bass Family Leader") == 1 and f.get("/api/followup").json()[0]["due"]
    assert f.post(u, json={"kind": "visit"}).json()["contacts"][1]["is_done"] and f.get("/api/finance/entries").status_code == 403


def test_the_choir_adds_its_own_offices():
    p, a, s = staff("president"), staff("admin"), staff("secretary")
    mk = lambda c, **k: c.post("/api/admin/roles", json={"name": "Logistics", "copy_from": "treasurer", **k})
    assert mk(s).status_code == 403
    code = mk(p).json()["code"]
    assert mk(p, name="logistics").status_code == 409
    roles = lambda: {r["code"]: r for r in p.get("/api/admin/roles").json()["roles"]}
    assert "finance.manage" in roles()[code]["permissions"] and roles()[code]["own"]
    weak = mk(a, name="Helper").json()["code"]
    assert "finance.manage" not in roles()[weak]["permissions"]  # the Admin cannot give what the Admin does not have
    assert mk(a, name="Boss", copy_from="super_admin").status_code == 201 and all(not r["permissions"] for r in roles().values() if r["name"] == "Boss")
    u = p.post("/api/admin/users", json={"full_name": "Log Person", "email": "log@example.com", "roles": [code]}).json()["user"]
    assert "Logistics" in [r["name"] for r in u["roles"]] and p.delete(f"/api/admin/roles/{code}").status_code == 409 and p.delete("/api/admin/roles/secretary").status_code == 409
    p.put(f"/api/admin/users/{u['id']}", json={"full_name": "Log Person", "email": "log@example.com", "roles": ["member"]})
    assert a.delete(f"/api/admin/roles/{code}").status_code == 403 and p.delete(f"/api/admin/roles/{code}").status_code == 200
