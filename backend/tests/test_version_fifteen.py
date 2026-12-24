"""Rhythm, words that follow the music, scores for one person, badges, certificates from an award, files with requests, card history, copies of files, statuses that do not count."""
import re

from test_api import PW, SessionLocal, app, applicant, client, database, fresh_limits, m, png, staff, uid  # noqa: F401
from test_version_eleven import iso, titles
from test_version_fourteen import Box, bass_section, ok
from test_version_twelve import PDF
from test_work_and_finance import day, ids  # noqa: F401

from app.services import backup


def test_rhythm():
    b = staff("bass")
    x = ok(b.get("/api/studio/exercises"))["items"][0]
    n = len(x["notes"])
    r = ok(b.post("/api/studio/results", json={"exercise_id": x["id"], "cents": [0] * n, "timing": [0, 100, -500, None] + [50] * (n - 4)}))
    assert r["on_time"][:4] == [100, 100, 0, 0] and r["rhythm"] == round(100 * (n - 2) / n)
    assert ok(b.post("/api/studio/results", json={"exercise_id": x["id"], "cents": [0] * n}))["rhythm"] is None


def test_words_and_scores():
    mu, b, t = staff("maestro"), staff("bass"), staff("tenor")
    add = lambda **k: ok(mu.post("/api/music/resources", json={"is_published": True, **k}))["id"]
    s = ok(staff("admin").post("/api/admin/content/songs", json={"title": "Following song"}))["id"]
    w, r = add(kind="lyrics", title="Words", song_id=s, body="one\ntwo"), add(kind="sheet", title="Pages", song_id=s)
    assert b.put(f"/api/studio/timing/{w}", json={"timing": [[1, 0]]}).status_code == 403
    ok(mu.put(f"/api/studio/timing/{w}", json={"timing": [[4.5, 1], [0, 0]]}))
    assert ok(b.get(f"/api/studio/songs/{s}"))["lyrics"][0]["timing"] == [[0, 0], [4.5, 1]]
    ok(mu.put(f"/api/music/resources/{r}/file", files={"file": ("s.pdf", PDF, "x")}))
    assert b.put(f"/api/studio/scores/{r}/people", json={"user_ids": []}).status_code == 403
    ok(mu.put(f"/api/studio/scores/{r}/people", json={"user_ids": [uid(b)], "due_on": day(9)}))
    mine = lambda c: next(x for x in ok(c.get("/api/studio/scores")) if x["id"] == r)
    assert mine(b)["given"] and mine(b)["due_on"] == day(9) and not mine(t)["given"] and "You have sheet music to learn" in titles(b)
    ok(b.post(f"/api/studio/scores/{r}/read", json={"page": 1, "pages": 4}))
    assert ok(b.post(f"/api/studio/scores/{r}/read", json={"page": 3, "pages": 4}))["read"] == 50 and ok(b.get(f"/api/studio/scores/{r}"))["last_page"] == 3
    assert next(x for x in ok(mu.get(f"/api/studio/scores/{r}/people")) if x["id"] == uid(b))["read"] == 50


def test_badges_and_certificate():
    p, b, s = staff("president"), staff("bass"), staff("secretary")
    k = ok(p.post("/api/recognition/kinds", json={"name": "Helper of the year", "icon": "hands", "colour": "teal"}))
    assert b.post("/api/recognition/kinds", json={"name": "No"}).status_code == 403
    give = lambda kind: p.post("/api/recognition", json={"user_id": uid(b), "kind": kind, "title": "Thank you", "awarded_on": day(0)})
    assert give("nonsense").status_code == 422
    a = ok(give(k["code"]))["id"]
    ok(p.put(f"/api/recognition/kinds/{k['code']}", json={"name": "Helper", "is_active": False}))
    assert give(k["code"]).status_code == 422 and any(x["code"] == k["code"] for x in ok(b.get("/api/recognition"))["kinds"])
    ok(p.put(f"/api/recognition/{a}", json={"user_id": uid(b), "kind": k["code"], "title": "Many thanks", "awarded_on": day(0)}))  # the old reason stays allowed
    c = lambda who: p.post("/api/certificates", json={"user_ids": [who], "kind": "achievement", "title": "Many thanks", "body": "helped", "signers": [{"name": "President"}], "issued_on": day(0), "award_id": a})
    assert c(uid(s)).status_code == 422
    cid = ok(c(uid(b)))["ids"][0]
    assert c(uid(b)).status_code == 409 and next(x for x in ok(b.get("/api/recognition"))["mine"] if x["id"] == a)["certificate_id"] == cid


def test_request_with_a_file():
    b, p, t = staff("bass"), staff("president"), staff("tenor")
    f = {"file": ("My secret name.pdf", PDF, "x")}
    r = ok(b.post("/api/care", json={"kind": "suggestion", "subject": "A plan", "message": "Please read the plan."}))
    u = f"/api/care/{r['id']}/file"
    assert t.post(u, files=f).status_code == 404 and b.post(u, files={"file": ("a.pdf", b"MZ", "x")}).status_code == 422
    ok(b.post(u, files=f))
    assert b.post(u, files=f).status_code == 409 and b.get(u).content == PDF and p.get(u).content == PDF and t.get(u).status_code == 404
    r = ok(b.post("/api/care", json={"kind": "suggestion", "subject": "Quiet", "message": "No name please.", "anonymous": True}))
    ok(b.post("/api/care/code/file", data={"code": r["code"]}, files=f))
    assert ok(p.get(f"/api/care/inbox/{r['id']}"))["file"] == "file.pdf" and b.post("/api/care/code/open-file", json={"code": r["code"]}).content == PDF


def test_mentorship_feedback():
    b, t = staff("bass"), staff("tenor")
    with SessionLocal() as db:
        x = m.Mentorship(mentee_id=uid(b), mentor_id=uid(t), topic="technology", goal="Learn to program", status="active")
        db.add(x)
        db.commit()
        i = str(x.id)
    u = f"/api/mentorship/{i}/feedback"
    assert b.post(u, json={"stars": 5}).status_code == 409
    ok(t.post(f"/api/mentorship/{i}", json={"action": "end"}))
    ok(b.post(u, json={"stars": 5, "text": "Very patient"}))
    assert next(x for x in ok(t.get("/api/mentorship"))["mentoring"] if x["id"] == i)["feedback"]["mentee"]["text"] == "Very patient"
    assert staff("alto").post(u, json={"stars": 1}).status_code == 404 and b.post(u, json={"stars": 6}).status_code == 422


def test_statuses_that_do_not_count():
    p, b, s = staff("president"), staff("bass"), staff("secretary")
    with SessionLocal() as db:
        from datetime import timedelta

        from app.core.deps import now
        e = [m.Event(kind="rehearsal", title=f"Count {i}", starts_at=now() - timedelta(hours=i + 1), audience="members", status="published") for i in range(2)]
        db.add_all(e)
        db.commit()
        e = [str(x.id) for x in e]
    rate = lambda: ok(p.get("/api/insights?days=30"))["now"]["noted"]
    n = rate()
    ok(s.put(f"/api/attendance/events/{e[0]}", json={"marks": [{"user_id": uid(b), "status": "pending"}]}))
    ok(s.put(f"/api/attendance/events/{e[1]}", json={"marks": [{"user_id": uid(b), "status": "na"}]}))
    assert rate() == n and s.put(f"/api/attendance/events/{e[1]}", json={"marks": [{"user_id": uid(b), "status": "maybe"}]}).status_code == 422
    r = p.get("/api/insights.csv?days=30")
    assert r.status_code == 200 and "attendance" in r.text and p.get("/api/insights.xlsx?days=30").content[:2] == b"PK" and staff("treasurer").get("/api/dashboard").status_code == 200 and client().get("/api/insights.csv").status_code == 401


def test_card_history():
    b, s = staff("bass"), staff("secretary")
    b.get("/api/card")
    d = ok(b.post("/api/card/renew"))
    assert d["history"][0]["kind"] == "renewed" and d["history"][0]["by_me"] and "code" not in str(d["history"])
    old = d["qr"]
    assert b.post(f"/api/admin/members/{uid(s)}/card").status_code == 403
    ok(s.post(f"/api/admin/members/{uid(b)}/card"))
    d = ok(b.get("/api/card"))
    assert d["qr"] != old and not d["history"][0]["by_me"]


def test_copies_of_files(monkeypatch):
    from app.services import bucket
    from app.services.storage import get_storage
    a, mu = staff("admin"), staff("maestro")
    r = ok(mu.post("/api/music/resources", json={"kind": "sheet", "title": "Copy me", "is_published": True}))["id"]
    ok(mu.put(f"/api/music/resources/{r}/file", files={"file": ("s.pdf", PDF, "x")}))
    ok(a.post("/api/admin/media", files={"file": ("a.png", png(), "image/png")}, data={"title": "Picture"}))
    assert a.post("/api/admin/backups/files").status_code == 409
    box = Box()
    monkeypatch.setattr(bucket, "ready", lambda: True)
    monkeypatch.setattr(bucket, "client", lambda: box)
    d = ok(a.post("/api/admin/backups/files"))
    assert d["result"]["left"] == 0 and d["result"]["copied"] == d["files"]["copied"] > 3 and not any(PDF in x for x in box.f.values()) and d["result"]["missing"] == 0
    assert ok(a.post("/api/admin/backups/files"))["result"]["copied"] == 0
    with SessionLocal() as db:
        x = db.get(m.MusicResource, r)
        key, st = x.file_key, get_storage(x.file_backend)
        assert not any("voices/" in k or "care/" in k for k in backup.live_files(db))
    st.delete_folder(key.rsplit("/", 1)[0])
    assert mu.get(f"/api/music/resources/{r}/file").status_code == 404
    d = ok(a.post("/api/admin/backups/files/bring-back"))
    assert d["result"]["back"] == 1 and mu.get(f"/api/music/resources/{r}/file").content == PDF and d["restores"][0]["kind"] == "files"
    assert ok(a.post("/api/admin/backups/restores", json={"done_on": day(0), "kind": "test", "reason": "Practice"}))["restores"][0]["reason"] == "Practice"
    assert staff("president").post("/api/admin/backups/files/bring-back").status_code == 403


def test_command_centre_has_more():
    d = ok(staff("president").get("/api/command"))
    assert {"birthdays", "news"} <= set(d) and "plan" in ok(staff("treasurer").get("/api/command"))["money"] and "money" not in ok(staff("bass").get("/api/command"))
