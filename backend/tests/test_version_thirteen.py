"""Elections: two leaders before the start, candidates, campaign, secret ballots, exact counts, checks, runoff, new leaders. Email test and opening list."""
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, text
from test_api import SessionLocal, app, applicant, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_version_eleven import iso, titles

from app.services import automation as au
from app.services import elections as el

NAMES = ("bass", "tenor", "alto", "soprano", "treasurer", "maestro")
APPROVE = {"approved_on": "2026-01-10", "reference": "General meeting"}
ok = lambda r: (r.status_code < 300 or print(r.text)) and r.json()


def body(**more):
    offices = {o["name"]: o["id"] for o in ok(staff("president").get("/api/elections/options"))["offices"]}
    return {"title": "Election of leaders", "rules": "Every active member has one vote. The vote is secret.", "quorum": 10, "nominate_from": iso(-1), "nominate_until": iso(24), "opens_at": iso(48), "ends_at": iso(96),
            "offices": [{"office_id": offices["Chairperson"]}, {"office_id": offices["Secretary"], "seats": 2}], "committee": [uid(staff("secretary")), uid(staff("vicepresident"))], "method": "seats", **more}


def move(eid, **times):
    """Turns the clock of an election."""
    with SessionLocal() as db:
        e = db.get(m.Election, uuid.UUID(eid))
        for k, h in times.items():
            setattr(e, k, datetime.now(timezone.utc) + timedelta(hours=h))
        db.commit()


def scheduled(**more):
    with SessionLocal() as db:
        db.execute(text("update leadership_offices set min_months = 0"))
        db.commit()
    p, s = staff("president"), staff("secretary")
    e = ok(p.post("/api/elections", json=body(**more)))
    u = f"/api/elections/{e['id']}"
    ok(p.post(u + "/submit")), ok(s.post(u + "/approve", json=APPROVE))
    return p, s, u, e["id"], [x["id"] for x in e["positions"]]


def stand(name, u, pos, **more):
    return staff(name).post(u + "/stand", json={"position_id": pos, "texts": {"motivation": f"I am {name}", "manifesto": "We sing."}, **more})


def ready(**more):
    p, s, u, eid, pos = scheduled(**more)
    for n, x in (("bass", pos[0]), ("tenor", pos[0]), ("alto", pos[1])):
        ok(stand(n, u, x))
    who = {c["texts"]["motivation"][5:]: c["id"] for c in ok(s.get(u))["candidates"]}
    for c in who.values():
        ok(s.post(f"{u}/candidates/{c}/decide", json={"status": "approved"}))
    return p, s, u, eid, pos, who


def test_two_leaders_and_right_order():
    p, s, b, a = staff("president"), staff("secretary"), staff("bass"), staff("admin")
    assert b.post("/api/elections", json=body()).status_code == 403
    for bad in ({"ends_at": iso(40)}, {"nominate_until": iso(50)}, {"offices": []}, {"committee": [uid(s)]}, {"self_nomination": False, "others_nominate": False}, {"committee": [uid(a), uid(s)]}):
        assert p.post("/api/elections", json=body(**bad)).status_code == 422, bad
    e = ok(p.post("/api/elections", json=body()))
    u = f"/api/elections/{e['id']}"
    assert b.get(u).status_code == 404 and s.post(u + "/approve", json=APPROVE).status_code == 409
    ok(p.post(u + "/submit"))
    assert p.post(u + "/approve", json=APPROVE).status_code == 403 and s.post(u + "/approve", json={**APPROVE, "approved_on": "2999-01-01"}).status_code == 422
    assert ok(s.post(u + "/return", json={"reason": "Wrong date"}))["status"] == "draft" and "Your election was returned" in titles(p)
    ok(p.post(u + "/submit"))
    assert ok(p.put(u, json=body(quorum=60)))["status"] == "draft"  # a change needs a new approval
    ok(p.post(u + "/submit"))
    assert ok(s.post(u + "/approve", json=APPROVE))["status"] == "scheduled"
    assert p.put(u, json=body()).status_code == 409 and ok(b.get(u))["rules_reference"] == "General meeting"
    assert ok(p.post(u + "/cancel", json={"reason": "Only a test"}))["status"] == "cancelled" and p.post(u + "/cancel", json={"reason": "Again"}).status_code == 409


def test_candidates_and_campaign():
    p, s, u, eid, pos = scheduled()
    b, t = staff("bass"), staff("tenor")
    assert stand("secretary", u, pos[0]).status_code == 422  # committee
    assert b.post(u + "/stand", json={"position_id": pos[0], "texts": {"motivation": "x"}}).status_code == 422
    f = ok(b.post("/api/elections/files", files={"file": ("me.png", png(), "image/png")}))["id"]
    d = ok(b.post("/api/elections/files", files={"file": ("cv.pdf", b"%PDF-1.4 x", "x")}))["id"]
    assert stand("tenor", u, pos[0], photo_id=f).status_code == 422 and stand("bass", u, pos[0], photo_id=d).status_code == 422
    ok(stand("bass", u, pos[0], photo_id=f, document_ids=[d]))
    c = next(x for x in ok(s.get(u))["candidates"])
    assert not ok(t.get(u))["candidates"] and t.get(f"/api/elections/files/{f}").status_code == 404 and s.get(f"/api/elections/files/{d}").status_code == 200
    dec = lambda w, i, st, r="": w.post(f"{u}/candidates/{i}/decide", json={"status": st, "reason": r})
    assert dec(p, c["id"], "approved").status_code == 403 and dec(s, c["id"], "info").status_code == 422
    ok(dec(s, c["id"], "info", "Tell us about your work"))
    move(eid, nominate_until=-0.5)
    ok(stand("bass", u, pos[0], photo_id=f, document_ids=[d]))  # an answer is possible also after the last day
    assert stand("tenor", u, pos[0]).status_code == 409
    ok(dec(s, c["id"], "approved"))
    assert ok(t.get(u))["candidates"][0]["name"] and "reason" not in ok(t.get(u))["candidates"][0]
    assert t.get(f"/api/elections/files/{f}").status_code == 200 and t.get(f"/api/elections/files/{d}").status_code == 404
    # somebody is proposed and says no
    move(eid, nominate_until=20)
    ok(t.post(u + "/propose", json={"position_id": pos[1], "user_id": uid(staff("alto"))}))
    x = next(x for x in ok(staff("alto").get(u))["candidates"] if x["mine"])
    assert x["status"] == "asked" and dec(s, x["id"], "approved").status_code == 409 and t.post(f"{u}/candidates/{x['id']}/withdraw").status_code == 404
    assert next(y for y in ok(staff("alto").post(f"{u}/candidates/{x['id']}/withdraw"))["candidates"] if y["mine"])["status"] == "withdrawn"
    # campaign
    assert t.post(u + "/posts", json={"body": "Vote for me"}).status_code == 403
    w = ok(b.post(u + "/posts", json={"body": "Let us sing more"}))[0]
    assert ok(t.get(u + "/posts")) == [] and "A campaign message waits for the committee" in titles(s)
    ok(s.post(f"{u}/posts/{w['id']}/decide", json={"status": "published"}))
    assert ok(t.get(u + "/posts"))[0]["body"] == "Let us sing more"
    ok(t.post(f"{u}/posts/{w['id']}/report"))
    assert t.post(f"{u}/posts/{w['id']}/report").status_code == 429 and ok(s.get(u + "/posts"))[0]["reports"] == 1
    assert s.post(f"{u}/posts/{w['id']}/decide", json={"status": "removed"}).status_code == 422
    ok(s.post(f"{u}/posts/{w['id']}/decide", json={"status": "removed", "reason": "Not friendly"}))
    assert ok(t.get(u + "/posts")) == [] and ok(b.get(u + "/posts"))[0]["reason"] == "Not friendly"
    with SessionLocal() as db:  # files of a candidate survive the cleaning
        for i in (f, d):
            db.get(m.PrivateFile, uuid.UUID(i)).created_at = datetime.now(timezone.utc) - timedelta(days=4)
        db.commit()
        au.cleanup(db, {})
        db.commit()
    assert s.get(f"/api/elections/files/{d}").status_code == 200


def test_the_vote_from_the_start_to_the_new_leaders():
    p, s, u, eid, pos, who = ready()
    v, b = staff("vicepresident"), staff("bass")
    x = uid(staff("treasurer"))
    r = ok(s.post(u + "/voters", json={"user_id": x, "reason": "Asked to stay out"}))
    assert next(i for i in r["items"] if i["id"] == x)["reason"] == "Asked to stay out"
    vote = lambda c, one, two: c.post(u + "/vote", json={"choices": {pos[0]: one, pos[1]: two}})
    assert vote(b, [], []).status_code == 409 and s.post(u + "/open").status_code == 409
    move(eid, nominate_until=-2, opens_at=-1)
    d = ok(b.get(u))
    assert d["status"] == "open" and d["may_vote"] and "The vote is open" in titles(b)  # a visit is enough
    assert s.post(u + "/voters", json={"user_id": x, "reason": ""}).status_code == 409 and vote(staff("treasurer"), [], []).status_code == 409
    assert vote(b, [who["bass"], who["tenor"]], []).status_code == 422  # one seat
    assert not ok(b.get(u))["voted"]
    assert vote(b, [who["alto"]], []).status_code == 422 and b.post(u + "/vote", json={"choices": {pos[0]: []}}).status_code == 422 and vote(staff("admin"), [], []).status_code == 409
    people = [n for n in NAMES if n != "treasurer"]
    cs = {n: staff(n) for n in people}
    with ThreadPoolExecutor(5) as ex:  # everybody at once, and one person several times
        rs = list(ex.map(lambda n: vote(cs[n], [who["tenor" if n == "maestro" else "bass"]], [who["alto"]] if n != "bass" else []), people))
        again = list(ex.map(lambda _: vote(b, [who["bass"]], []).status_code, range(4)))
    assert [r.status_code for r in rs] == [200] * 5 and again == [409] * 4
    refs = {r.json()["ref"] for r in rs}
    d = ok(b.get(u))
    assert len(refs) == 5 and d["voted"] and d["votes"] == 5 and "result" not in d and "refs" not in d and "Your vote is recorded" in titles(b)
    c = ok(s.get(u + "/check"))
    assert all(x["ok"] for x in c["checks"]) and "voted" not in ok(s.get(u + "/voters"))["items"][0] and b.get(u + "/check").status_code == 403
    assert s.post(u + "/count").status_code == 409 and s.post(u + "/close").status_code == 409 and p.get(u + "/report.csv?kind=results").status_code == 409
    with SessionLocal() as db:  # nothing connects a person with a ballot, not even the hidden columns of PostgreSQL
        assert {c.name for c in m.ElectionBallot.__table__.columns} == {"ref", "election_id", "sealed"} and {c.name for c in m.ElectionVoter.__table__.columns} == {"id", "election_id", "user_id", "voted"}
        q = {"e": eid}
        assert db.execute(text("select count(distinct xmin::text) from election_ballots where election_id = :e"), q).scalar() == 1
        assert db.execute(text("select count(distinct xmin::text) from election_voters where election_id = :e"), q).scalar() == 1
        sealed = list(db.scalars(select(m.ElectionBallot.sealed).where(m.ElectionBallot.election_id == uuid.UUID(eid))))
        import base64
        assert len({len(x) for x in sealed}) == 1 and len(set(sealed)) == 5 and all(base64.urlsafe_b64decode(x)[1:9] == bytes(8) for x in sealed)  # same length, no time
        assert not any(i in x for x in sealed for i in who.values()) and who["bass"] not in str([(a.summary, a.after) for a in db.scalars(select(m.AuditLog))])
    move(eid, ends_at=10)
    with SessionLocal() as db:
        au.election_reminder(db, {})
        db.commit()
    assert "The vote ends soon" in titles(p) and "The vote ends soon" not in titles(b)
    move(eid, ends_at=-0.1)
    assert vote(p, [], []).status_code == 409 and ok(b.get(u))["status"] == "closed"
    assert p.post(u + "/cancel", json={"reason": "I do not like it"}).status_code == 409 and s.post(u + "/publish").status_code == 409
    # a new opening is possible only before the count, with a reason
    ok(p.post(u + "/extend", json={"ends_at": iso(5), "reason": "The internet was down"}))
    ok(vote(p, [who["bass"]], [who["alto"]]))
    move(eid, ends_at=-0.1)
    assert any(x["voted"] for x in ok(s.get(u + "/voters"))["items"])
    d = ok(s.post(u + "/count"))
    assert [(c["votes"], c["elected"]) for c in d["result"]["positions"][0]["candidates"]] == [(5, True), (1, False)] and d["result"]["positions"][1]["empty"] == 1
    assert p.post(u + "/extend", json={"ends_at": iso(5), "reason": "More time"}).status_code == 409 and "result" not in ok(p.get(u)) and "result" not in ok(b.get(u))
    assert staff("admin").post(u + "/judge", json={"decision": "yes"}).status_code == 403
    ok(s.post(u + "/judge", json={"decision": "yes"}))
    assert s.post(u + "/publish").status_code == 409  # one is not enough
    ok(v.post(u + "/judge", json={"decision": "no", "note": "Count again please"}))
    assert s.post(u + "/publish").status_code == 409
    ok(s.post(u + "/count"))
    ok(s.post(u + "/judge", json={"decision": "yes"})), ok(v.post(u + "/judge", json={"decision": "yes"}))
    assert ok(v.post(u + "/publish"))["status"] == "published"
    d = ok(b.get(u))
    assert refs < set(d["refs"]) and d["result"]["valid"] and "The result of the election is published" in titles(b)
    for k in ("results", "candidates", "participation", "record"):
        assert p.get(f"{u}/report.csv?kind={k}").status_code == 200 and b.get(f"{u}/report.csv?kind={k}").status_code == 403
    # the new leaders
    rights = lambda: [r.role_code for r in SessionLocal().scalars(select(m.UserRole).where(m.UserRole.user_id == uuid.UUID(uid(b))).order_by(m.UserRole.role_code))]
    before = rights()
    t = {"starts_on": "2026-12-01", "publish": True}
    assert b.post(u + "/terms", json=t).status_code == 403
    assert ok(p.post(u + "/terms", json=t))["terms_done"] and p.post(u + "/terms", json=t).status_code == 409
    now = ok(b.get("/api/elections/leadership"))["now"]
    lead = next(x for x in now if x["role_title"] == "Chairperson" and x["elected"])
    assert lead["end_date"] == "2028-11-30" and ok(b.get(f"/api/elections/leadership/{lead['id']}"))["responsibilities"] and staff("tenor").get(f"/api/elections/leadership/{lead['id']}").status_code == 404
    assert before and rights() == before  # an election gives no rights in CIMS


def test_changes_behind_the_back_are_found():
    p, s, u, eid, pos, who = ready()
    move(eid, nominate_until=-2, opens_at=-1)
    for n in ("bass", "tenor", "alto"):
        ok(staff(n).post(u + "/vote", json={"choices": {pos[0]: [who["bass"]], pos[1]: []}}))
    move(eid, ends_at=-0.1)
    ok(s.get(u))
    fine = lambda: {x["name"]: x["ok"] for x in ok(s.get(u + "/check"))["checks"]}
    assert all(fine().values())
    with SessionLocal() as db:
        one = db.scalar(select(m.ElectionBallot).where(m.ElectionBallot.election_id == uuid.UUID(eid)))
        old, one.sealed = one.sealed, one.sealed[:-6] + "AAAAAA"
        db.commit()
    assert not fine()["The ballots were not changed after the end"] and not fine()["Every ballot can be read"] and s.post(u + "/count").status_code == 409
    with SessionLocal() as db:
        db.scalar(select(m.ElectionBallot).where(m.ElectionBallot.sealed.like("%AAAAAA"))).sealed = old
        db.scalar(select(m.ElectionLog).where(m.ElectionLog.election_id == uuid.UUID(eid), m.ElectionLog.number == 2)).detail = "Something else"
        db.commit()
    assert not fine()["The official record was not changed"] and fine()["Every ballot can be read"]


def test_a_candidate_has_no_power():
    p, s, u, eid, pos = scheduled()
    c = ok(stand("president", u, pos[0]))
    assert not c["can_manage"] and p.post(u + "/cancel", json={"reason": "No no"}).status_code == 403 and p.get(u + "/check").status_code == 403 and p.get(u + "/voters").status_code == 403


def test_tie_and_second_vote():
    p, s, u, eid, pos, who = ready(method="single")
    move(eid, nominate_until=-2, opens_at=-1)
    for n, w in (("bass", "bass"), ("alto", "bass"), ("tenor", "tenor"), ("soprano", "tenor")):
        ok(staff(n).post(u + "/vote", json={"choices": {pos[0]: [who[w]], pos[1]: [who["alto"]]}}))
    move(eid, ends_at=-0.1)
    ok(s.post(u + "/count")), ok(s.post(u + "/judge", json={"decision": "yes"})), ok(staff("vicepresident").post(u + "/judge", json={"decision": "yes"}))
    r = ok(s.post(u + "/publish"))["result"]["positions"]
    assert len(r[0]["tie"]) == 2 and not any(c["elected"] for c in r[0]["candidates"]) and r[1]["candidates"][0]["elected"]
    t = {"opens_at": iso(0), "ends_at": iso(24)}
    d = ok(p.post(u + "/runoff", json=t))
    assert d["status"] == "open" and len(d["positions"]) == 1 and len(d["candidates"]) == 2 and p.post(u + "/runoff", json=t).status_code == 409
    assert ok(staff("bass").get(f"/api/elections/{d['id']}"))["may_vote"]


def test_majority_quorum_and_few_ballots():
    with SessionLocal() as db:
        e = m.Election(title="Small", rules="x", status="open", quorum=60, method="seats", majority=True)
        db.add(e)
        db.flush()
        q = m.ElectionPosition(election_id=e.id, title="Two seats", seats=2)
        db.add(q)
        db.flush()
        cs = [m.ElectionCandidate(position_id=q.id, name=n, status="approved") for n in "ABC"]
        db.add_all([*cs, *(m.ElectionVoter(election_id=e.id, voted=i < 5) for i in range(10))])
        db.flush()
        k = str(q.id)
        a, b, c = (str(x.id) for x in cs)
        for x in ([a, b], [a, c]):
            el.put_ballot(db, e, {k: x})
        db.execute(text("update election_voters set voted = false"))
        assert el.count(db, e)["hidden"]
        for x in ([a], [b], []):
            el.put_ballot(db, e, {k: x})
        for v in list(db.scalars(select(m.ElectionVoter).where(m.ElectionVoter.election_id == e.id)))[:5]:
            v.voted = True
        db.flush()
        r = el.count(db, e)
        x = r["positions"][0]
        assert not r["valid"] and x["empty"] == 1 and x["valid"] == 4 and [(c["name"], c["votes"], c["elected"]) for c in x["candidates"]] == [("A", 3, True), ("B", 2, False), ("C", 1, False)]
        cs[0].status = "withdrawn"
        db.flush()
        x = el.count(db, e)["positions"][0]
        assert x["invalid"] == 1 and x["valid"] == 3
        db.rollback()


def test_switch_backup_email_and_opening():
    a, p, b = staff("admin"), staff("president"), staff("bass")
    st = {k: v for k, v in ok(a.get("/api/admin/settings/system")).items() if k[0] != "_"}
    ok(a.put("/api/admin/settings/system", json={**st, "elections_enabled": False}))
    assert b.get("/api/elections").status_code == 403 and ok(p.get("/api/elections"))["enabled"] is False
    ok(a.put("/api/admin/settings/system", json=st))
    assert ok(b.get("/api/elections"))["stats"]["members"] > 3
    assert ok(a.post("/api/admin/developer/test-email"))["status"] == "not_configured" and p.post("/api/admin/developer/test-email").status_code == 403
    rows = {x["name"]: x for x in ok(a.get("/api/admin/developer/opening"))}
    assert p.get("/api/admin/developer/opening").status_code == 403 and not rows["Email works"]["ok"] and rows["At least five approved members"]["ok"] and len(rows) == 9
