"""Music learning centre and translations."""
import json

from test_api import SessionLocal, app, applicant, bd, client, database, fresh_limits, png, staff, uid  # noqa: F401
from test_work_and_finance import day, ids  # noqa: F401

PDF = b"%PDF-1.4\n" + b"x" * 5000


def fam(c):
    return {f["name"]: f["id"] for f in c.get("/api/site/sections").json()}


def test_library_files_and_rights():
    t, b, s = staff("maestro"), staff("bass"), staff("secretary")
    mk = lambda **k: t.post("/api/music/resources", json={"kind": "sheet", "title": "Kyrie, bass line", **k})
    assert s.post("/api/music/resources", json={"kind": "sheet", "title": "x y"}).status_code == 403
    r = mk(section_id=fam(t)["Bass"], is_assigned=True, due_on=day(-1)).json()["id"]
    assert b.get(f"/api/music/resources/{r}").status_code == 404  # a draft is hidden
    up = lambda c, d, n="a.pdf": c.put(f"/api/music/resources/{r}/file", files={"file": (n, d, "application/pdf")}).status_code
    assert up(b, PDF) in (403, 404) and up(t, b"<html>", "x.pdf") == 422 and up(t, b"MZ" + b"0" * 99, "x.mp3") == 422 and up(t, PDF[:5] + b"0" * (4 * 1024 * 1024)) == 413 and up(t, PDF, "../../Kyrie <b>.pdf") == 200
    t.put(f"/api/music/resources/{r}", json={"kind": "sheet", "title": "Kyrie, bass line", "section_id": fam(t)["Bass"], "is_assigned": True, "due_on": day(-1), "is_published": True})
    assert any("New lesson" in n["title"] for n in b.get("/api/notifications").json()["items"])
    assert client().get(f"/api/music/resources/{r}/file").status_code == 401
    f = b.get(f"/api/music/resources/{r}/file")
    assert f.content == PDF and f.headers["content-type"] == "application/pdf" and "<" not in f.headers["content-disposition"] and "/" not in f.headers["content-disposition"].split("''")[1]
    part = b.get(f"/api/music/resources/{r}/file", headers={"Range": "bytes=0-4"})
    assert part.status_code == 206 and part.content == b"%PDF-" and part.headers["content-range"] == f"bytes 0-4/{len(PDF)}"
    assert b.get(f"/api/music/resources/{r}/file", headers={"Range": "bytes=-3"}).content == b"xxx"
    lesson = lambda: next(x for x in b.get("/api/music/overview").json()["lessons"] if x["id"] == r)
    assert lesson()["late"]
    b.post(f"/api/music/resources/{r}/done", json={"done": True})
    assert lesson()["done"] and not lesson()["late"]
    row = next(x for x in t.get("/api/music/progress").json() if x["name"] == "Bass Vocal Leader")
    assert row["done"] == 1 and {x["section"] for x in b.get("/api/music/progress").json()} == {"Bass"} and staff("secretary").get("/api/music/progress").status_code == 403
    assert t.delete(f"/api/music/resources/{r}").status_code == 200 and b.get(f"/api/music/resources/{r}/file").status_code == 404


def test_quiz_answers_stay_secret_until_handed_in():
    t, b = staff("maestro"), staff("bass")
    qs = [{"kind": "choice", "prompt": "Which clef do sopranos read?", "options": ["Treble", "Bass"], "answers": ["Treble"], "explanation": "It marks G."},
          {"kind": "truefalse", "prompt": "Forte means loud", "answers": ["True"]}, {"kind": "short", "prompt": "Word for gradually louder", "answers": ["crescendo", "cresc."]}]
    assert t.post("/api/music/quizzes", json={"title": "Basics", "questions": [{**qs[0], "answers": ["Alto"]}]}).status_code == 422
    q = t.post("/api/music/quizzes", json={"title": "Basics", "is_published": True, "questions": qs}).json()["id"]
    raw = b.get(f"/api/music/quizzes/{q}?edit=true")
    assert "answers" not in raw.text and "It marks G" not in raw.text and "answers" in t.get(f"/api/music/quizzes/{q}?edit=true").text
    x = [i["id"] for i in raw.json()["questions"]]
    r = b.post(f"/api/music/quizzes/{q}/submit", json={x[0]: "Treble", x[1]: "False", x[2]: "  Crescéndo! "}).json()
    assert (r["score"], r["total"]) == (2, 3) and r["result"][0]["explanation"] == "It marks G."
    assert next(i for i in b.get("/api/music/quizzes").json() if i["id"] == q)["best"] == 66
    assert t.delete(f"/api/music/quizzes/{q}").status_code == 409


def test_practice_is_private_and_reminded_once():
    b, a = staff("bass"), staff("alto")
    today = bd.local_now(SessionLocal()).date()
    assert b.put("/api/music/plan", json={"slots": [{"weekday": today.weekday(), "minutes": 20, "focus": "Scales"}]}).status_code == 200
    assert b.post("/api/music/sessions", json={"practised_on": day(1), "minutes": 20}).status_code == 422
    b.post("/api/music/sessions", json={"practised_on": day(), "minutes": 25, "note": "Kyrie"})
    b.post("/api/music/goals", json={"title": "Sing the Gloria by heart"})
    o = b.get("/api/music/overview").json()
    assert o["weeks"][-1]["minutes"] == 25 and a.get("/api/music/overview").json()["sessions"] == []
    assert a.delete(f"/api/music/goals/{o['goals'][0]['id']}").status_code == 404
    for _ in range(2):
        staff("secretary").post("/api/admin/jobs/daily")
    assert [n["title"] for n in b.get("/api/notifications").json()["items"]].count("Practice today") == 1


def test_rehearsal_plan_and_private_review():
    t, b = staff("maestro"), staff("bass")
    song = t.post("/api/admin/content/songs", json={"title": "Gloria"}).json()["id"]
    ev = t.post("/api/admin/content/events", json={"title": "Friday practice", "kind": "rehearsal", "audience": "members", "status": "published", "starts_at": day(2) + "T18:00:00+02:00"}).json()["id"]
    plan = {"objectives": "Clean entries", "to_improve": "Basses drag", "items": [{"minutes": 10, "title": "Warm-up"}, {"minutes": 30, "title": "Gloria", "song_id": song}]}
    assert b.put(f"/api/music/rehearsals/{ev}", json=plan).status_code == 403 and t.put(f"/api/music/rehearsals/{ev}", json=plan).status_code == 200
    d = b.get(f"/api/music/rehearsals/{ev}").json()
    assert [i["song"] for i in d["items"]] == [None, "Gloria"] and d["review"]["objectives"] == "Clean entries" and d["review"]["to_improve"] == ""
    t.put(f"/api/music/rehearsals/{ev}", json={**plan, "share_review": True})
    assert b.get(f"/api/music/rehearsals/{ev}").json()["review"]["to_improve"] == "Basses drag"
    t.post("/api/music/feedback", json={"user_id": ids(staff("secretary"))["Bass Vocal Leader"], "text": "Lovely low notes."})
    assert b.get("/api/music/overview").json()["feedback"][0]["text"] == "Lovely low notes." and staff("alto").get("/api/music/overview").json()["feedback"] == []


def test_ai_quiz_draft_keeps_only_valid_questions(monkeypatch):
    from app.api.routes import music
    good = {"kind": "choice", "prompt": "What is a chord?", "options": ["Notes together", "One note"], "answers": ["Notes together"]}
    monkeypatch.setattr(music, "ask", lambda *a: {"text": "Here:\n```json\n" + json.dumps([good, {"kind": "choice", "prompt": "Bad one", "options": ["A", "B"], "answers": ["C"]}]) + "\n```"})
    r = staff("maestro").post("/api/music/quizzes/draft", json={"topic": "chords", "count": 2})
    assert [q["prompt"] for q in r.json()] == ["What is a chord?"]


def test_translations_reach_the_website_and_expire_when_english_changes():
    s, c = staff("secretary"), client()
    assert staff("bass").get("/api/admin/translations/rw").status_code == 403
    texts = s.get("/api/admin/translations/rw").json()
    mission = next(t for t in texts if t["source"].startswith("To glorify God"))
    assert mission["target"].startswith("Guhesha Imana")  # built-in translation of the first text
    assert s.put("/api/admin/translations/rw", json={"kind": "content", "source": mission["source"], "target": "Guhimbaza Imana"}).status_code == 200
    assert c.get("/api/site?lang=rw").json()["home"]["mission"] == "Guhimbaza Imana" and c.get("/api/site").json()["home"]["mission"].startswith("To glorify") and c.get("/api/site?lang=xx").status_code == 200
    faq = c.get("/api/site/faqs").json()[0]
    s.put("/api/admin/translations/sw", json={"kind": "content", "source": faq["question"], "target": "Nani anaweza kujiunga?"})
    assert c.get("/api/site/faqs?lang=sw").json()[0]["question"] == "Nani anaweza kujiunga?"
    a = staff("admin")  # the design belongs to the Admin
    h = a.get("/api/admin/settings/home").json()
    a.put("/api/admin/settings/home", json={**h, "mission": "A new mission"})
    assert c.get("/api/site?lang=rw").json()["home"]["mission"] == "A new mission"
    assert next(t for t in s.get("/api/admin/translations/rw").json() if t["source"] == "A new mission")["target"] == ""
    a.put("/api/admin/settings/home", json=h)
    # drafts never leak: only texts that are part of a public answer are translated
    s.put("/api/admin/translations/fr", json={"kind": "interface", "source": "Save", "target": "Sauvegarder"})
    assert c.get("/api/site/interface/fr").json() == {"Save": "Sauvegarder"} and c.get("/api/site/interface/rw").json() == {}


def test_emails_use_the_members_language(capsys):
    r = client().post("/api/auth/register", json={"full_name": "Amina Juma", "email": "amina@example.com", "phone": "+255700000000", "password": "Sing-Loud-4ever", "accept_terms": True, "language": "sw"})
    assert r.status_code == 201 and "Thibitisha barua pepe" in capsys.readouterr().out
    from app.services.texts import T
    assert all(set(v) == {"en", "fr", "rw", "sw"} for v in T.values())
