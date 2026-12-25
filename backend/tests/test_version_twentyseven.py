"""Version 24: the annual planner. One calendar from everything, clashes, repeated activities, copy of a year, files."""
from datetime import date, datetime, time, timedelta

from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok
from test_version_twentythree import uid

from app.core.deps import now
from app.services.feasts import easter, feasts

P, X = "/api/planner", "/api/admin/content/events"


def event(c, title, at, hours=2, **k):
    return ok(c.post(X, json={"title": title, "kind": "event", "starts_at": at.isoformat(), "ends_at": (at + timedelta(hours=hours)).isoformat(), "status": "published", "audience": "members", **k}))


def noon(days, h=12):
    from zoneinfo import ZoneInfo
    tz = ZoneInfo("Africa/Kigali")
    return datetime.combine(now().astimezone(tz).date() + timedelta(days=days), time(h), tz)


def see(c, a=-1, b=80):
    t = noon(0).date()
    return ok(c.get(f"{P}?start={t + timedelta(days=a)}&end={t + timedelta(days=b)}"))


def test_church_days():
    assert [easter(y) for y in (2024, 2025, 2026, 2027, 2038)] == [date(2024, 3, 31), date(2025, 4, 20), date(2026, 4, 5), date(2027, 3, 28), date(2038, 4, 25)]
    f = {n: d for d, n, _ in feasts(2027)}
    assert f["Ash Wednesday"] == date(2027, 2, 10) and f["Pentecost"] == date(2027, 5, 16) and f["First Sunday of Advent"] == date(2027, 11, 28) and f["Umuganura"] == date(2027, 8, 6)
    assert {n: d for d, n, _ in feasts(2022)}["First Sunday of Advent"] == date(2022, 11, 27) and {n: d for d, n, _ in feasts(2023)}["First Sunday of Advent"] == date(2023, 12, 3)


def test_everybody_sees_only_what_the_role_allows():
    p, a, b = staff("president"), staff("alto"), staff("bass")
    sec = {s["name"]: s["id"] for s in ok(p.get(f"{P}/choices"))["sections"]}
    event(p, "Whole choir picnic", noon(5))
    event(p, "Bass only", noon(5, 16), section_id=sec["Bass"])
    event(p, "Secret draft", noon(6), status="draft")
    d = see(a)
    t = {x["title"] for x in d["items"]}
    assert "Whole choir picnic" in t and "Bass only" not in t and "Secret draft" not in t and not d["can_plan"] and "clashes" not in d and "preparations" not in d
    assert "Bass only" in str(see(b)["items"]) and "Secret draft" in str(see(p)["items"])
    assert a.get(f"{P}/choices").status_code == 403 and a.post(f"{P}/copy", json={"year": 2026}).status_code == 403
    assert a.get(f"{P}?start=2027-01-01&end=2029-01-01").status_code == 422
    assert any(x["type"] in ("church", "holiday") for x in ok(a.get(f"{P}?start=2027-01-01&end=2027-12-31"))["items"])


def test_clashes():
    p = staff("president")
    sec = {s["name"]: s["id"] for s in ok(p.get(f"{P}/choices"))["sections"]}
    event(p, "Choir A", noon(12))
    event(p, "Choir B", noon(12, 13))
    event(p, "Alto room", noon(13), section_id=sec["Alto"], venue="Hall 1")
    event(p, "Tenor elsewhere", noon(13), section_id=sec["Tenor"], venue="Hall 2")
    event(p, "Bass same hall", noon(13), section_id=sec["Bass"], venue="hall 1 ")
    event(p, "Cancelled one", noon(12), status="cancelled")
    pairs = {(c["a"]["title"], c["b"]["title"], c["why"]) for c in see(p)["clashes"]}
    assert ("Choir A", "Choir B", "time") in pairs and ("Alto room", "Bass same hall", "place") in pairs
    assert not any("Tenor elsewhere" in x or "Cancelled one" in x for x in pairs)
    r = ok(p.post(f"{P}/check", json={"kind": "concert", "title": "New", "starts_at": noon(12, 11).isoformat(), "ends_at": noon(12, 14).isoformat()}))
    assert {c["a"]["title"] for c in r["clashes"]} | {c["b"]["title"] for c in r["clashes"]} >= {"New", "Choir A", "Choir B"}
    r = ok(p.post(f"{P}/check", json={"kind": "concert", "title": "Party", "starts_at": "2027-04-07T16:00:00+02:00"}))
    assert r["clashes"][0]["why"] == "quiet" and "Memorial of the Genocide against the Tutsi" in r["day"]
    assert not ok(p.post(f"{P}/check", json={"kind": "mass", "title": "Prayer", "starts_at": "2027-04-07T16:00:00+02:00"}))["clashes"]


def test_repeat_publish_and_copy():
    p, a = staff("president"), staff("alto")
    first = noon(20).date()
    body = {"title": "Evening rehearsal", "days": [1, 3], "from_time": "17:00", "to_time": "19:30", "first": str(first), "last": str(first + timedelta(days=27)), "venue": "Domus Pacis", "skip_days": False}
    before = len([n for n in ok(a.get("/api/notifications"))["items"]]) if a.get("/api/notifications").status_code == 200 and isinstance(a.get("/api/notifications").json(), dict) else None
    r = ok(p.post(f"{P}/repeat", json=body))
    assert r == {"made": 8, "skipped": 0} and "Evening rehearsal" not in str(see(a)["items"])
    assert p.post(f"{P}/repeat", json=body).status_code == 409  # the same dates are not made twice
    assert p.post(f"{P}/repeat", json={**body, "to_time": "16:00"}).status_code == 422 and p.post(f"{P}/repeat", json={**body, "last": str(first + timedelta(days=500))}).status_code == 422
    x = next(i for i in see(p)["items"] if i["title"] == "Evening rehearsal")
    assert x["time"] == "17:00" and x["end"] == "19:30" and x["status"] == "draft"
    ok(p.post(f"{P}/events/{x['ref']}/publish"))
    assert p.post(f"{P}/events/{x['ref']}/publish").status_code == 404 and "Evening rehearsal" in str(see(a)["items"])
    r = ok(p.post(f"{P}/repeat", json={**body, "title": "Morning prayer", "kind": "prayer", "publish": True}))
    msgs = str(a.get("/api/notifications").json())
    assert msgs.count("New in the calendar: Morning prayer") == 1, before
    # Christmas is skipped
    r = ok(p.post(f"{P}/repeat", json={**body, "title": "Christmas test", "days": [0, 1, 2, 3, 4, 5, 6], "first": f"{first.year + (first.month == 12 and first.day > 20)}-12-24", "last": f"{first.year + (first.month == 12 and first.day > 20)}-12-27", "skip_days": True}))
    assert r == {"made": 2, "skipped": 2}
    y = noon(0).year
    old = noon(0).replace(year=y, month=11, day=10)
    event(p, f"Feast {y}", old)
    r = ok(p.post(f"{P}/copy", json={"year": y}))
    got = [i for i in ok(p.get(f"{P}?start={y + 1}-01-01&end={y + 1}-12-31"))["items"] if i["title"] == f"Feast {y + 1}"]
    assert r["made"] >= 1 and got[0]["status"] == "draft" and date.fromisoformat(got[0]["on"]).weekday() == old.weekday() and abs((date.fromisoformat(got[0]["on"]) - old.date()).days) == 364
    assert p.post(f"{P}/copy", json={"year": y}).status_code == 409


def test_preparations_and_files():
    p, a = staff("president"), staff("alto")
    ok(p.post(X, json={"title": "Bare concert", "kind": "concert", "starts_at": noon(9, 18).isoformat(), "status": "published", "audience": "public"}))
    m = next(x for x in see(p)["preparations"] if x["title"] == "Bare concert")["missing"]
    assert {"No place is written", "No end time is written", "Nobody is responsible", "No songs are chosen", "No dress is chosen"} <= {t for t, _ in m}
    y = noon(9).year
    for lang in ("en", "rw", "sw", "fr"):
        f = a.get(f"{P}/year.pdf?year={y}&lang={lang}")
        assert f.status_code == 200 and f.content[:5] == b"%PDF-"
    assert "Bare concert" in a.get(f"{P}/list.csv?year={y}").text
    ics = a.get(f"{P}/calendar.ics")
    assert "SUMMARY:Bare concert" in ics.text and ics.text.count("BEGIN:VEVENT") == ics.text.count("END:VEVENT") and "Christmas\r" not in ics.text
    # the person and the committee of an activity can be written, and an older save without them still works
    e = event(p, "With somebody", noon(15), coordinator_id=uid(a))
    assert next(x for x in see(p)["items"] if x["title"] == "With somebody")["person"]
    assert e["coordinator_id"] == uid(a)


def test_new_reminders_run():
    from sqlalchemy.orm import Session

    from app.core.db import engine
    from app.services.automation import REGISTRY, run_one
    with Session(engine) as db:
        for code in ("calendar_clashes", "year_planning", "handover_dates", "requests_waiting"):
            assert code in REGISTRY and "error" not in run_one(db, code, "test", force=True)
