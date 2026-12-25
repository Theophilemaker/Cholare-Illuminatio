"""Version 23: media centre, magazine, signature concert, exchange, sponsors and the approved public numbers."""
from datetime import timedelta

from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok
from test_version_twentythree import uid
from test_version_twentytwo import rec

from app.core.deps import now

C = "/api/centres"
day = lambda n: (now() + timedelta(days=n)).isoformat()  # noqa: E731


def state(c, centre, r, status, **k):
    return c.post(f"{C}/{centre}/records/{r['id']}/status", json={"status": status, **k})


def test_a_publication_needs_a_second_person_and_the_yes_of_the_people():
    s, v, a, web = staff("secretary"), staff("vicepresident"), staff("alto"), client()
    data = {"type": "Announcement", "people": "Not asked yet", "about": "We sing in Huye.", "check": [{"label": "Names", "done": False}], "audience": "Visitors"}
    r = ok(rec(s, "media", "post", "Concert in Huye", data, send=True))
    url = f"{C}/media/records/{r['id']}"
    assert r["status"] == "waiting" and s.post(url + "/publish", json={}).status_code == 409 and a.get(url).status_code == 404
    assert state(s, "media", r, "approved").status_code == 403 and state(v, "media", r, "approved").status_code == 422
    data |= {"people": "Everybody agreed"}
    ok(s.put(url, json={"kind": "post", "title": "Concert in Huye", "data": data}))
    assert "Tick every point" in state(v, "media", r, "approved").text
    ok(v.post(url + "/tick", json={"key": "check", "index": 0, "label": "Names", "done": True}))
    ok(state(v, "media", r, "approved"))
    news = lambda: str(ok(web.get("/api/site/news")))  # noqa: E731
    x = ok(s.post(url + "/publish", json={"on": str((now() + timedelta(days=3)).date())}))
    assert x["news"]["live"] and "Concert in Huye" not in news()  # planned for a later day
    ok(s.post(url + "/publish", json={}))
    assert "Concert in Huye" in news()
    # numbers may be added, but other words must be read again
    data["check"][0]["done"] = True
    x = ok(s.put(url, json={"kind": "post", "title": "Concert in Huye", "data": {**data, "seen": 120}}))
    assert x["status"] == "approved"
    x = ok(s.put(url, json={"kind": "post", "title": "Concert in Huye", "data": {**data, "seen": 120, "about": "Other words"}}))
    assert x["status"] == "waiting" and x["news"]["changed"] and "Other words" not in news()
    ok(state(v, "media", r, "stopped", note="Not now"))
    assert "Concert in Huye" not in news()
    d = ok(v.get(f"{C}/media"))
    assert dict(d["panel"]["reach"])["Views written down in 90 days"] >= 120 and "reach" not in ok(a.get(f"{C}/media"))["panel"]


def test_magazine_prints_only_stories_with_consent():
    s, v, a, web = staff("secretary"), staff("vicepresident"), staff("alto"), client()
    e = ok(rec(s, "magazine", "edition", "Illuminatio 2026", {"type": "Magazine", "year": now().year, "about": "Welcome to all."}, send=True))
    assert "at least one article" in state(v, "magazine", e, "approved").text
    ids = {}
    ok(rec(s, "magazine", "edition", "Draft", {"type": "Magazine", "year": 2026, "about": "x"}))
    # a story belongs to an accepted or an open edition: the member proposes, a leader places it
    for t, c in (("My first Mass", "Yes"), ("Secret story", "Not yet"), ("How we rehearse", "No person is named")):
        x = ok(rec(a, "magazine", "story", t, {"type": "Interview", "about": f"Text of {t}", "consent": c}, send=True, parent_id=e["id"]))
        ok(state(v, "magazine", x, "approved"))
        ids[t] = x
    assert state(s, "magazine", e, "approved").status_code == 403
    x = ok(state(v, "magazine", e, "approved"))
    assert web.get(f"/api/site/publications/{e['id']}").status_code == 404
    ok(state(v, "magazine", e, "approved", is_public=True))
    p = ok(web.get(f"/api/site/publications/{e['id']}"))
    assert {i["title"] for i in p["stories"]} == {"My first Mass", "How we rehearse"} and "Secret story" not in str(p)
    late = ok(rec(a, "magazine", "story", "Too late", {"type": "Interview", "about": "x", "consent": "Yes"}, send=True, parent_id=e["id"]))
    assert "already on the website" in state(v, "magazine", late, "approved").text
    for lang in ("en", "rw"):
        assert web.get(f"/api/site/publications/{e['id']}/pdf?lang={lang}").content[:5] == b"%PDF-"
    assert a.get(f"{C}/magazine/records/{e['id']}/pdf").status_code == 200 and "Illuminatio 2026" in str(ok(web.get("/api/site/centres/magazine")))
    ok(state(v, "magazine", ids["My first Mass"], "stopped", note="The person said no"))
    assert "My first Mass" not in str(ok(web.get(f"/api/site/publications/{e['id']}")))


def test_signature_concert_joins_the_other_pages_and_keeps_the_inside():
    p, a, t, web = staff("president"), staff("alto"), staff("treasurer"), client()
    ev = ok(p.post("/api/admin/content/events", json={"title": "Great concert", "kind": "concert", "starts_at": day(40), "status": "published", "audience": "public"}))
    assert rec(p, "signature", "concert", "Lux", {"about": "Light"}).status_code == 422
    r = ok(rec(p, "signature", "concert", "Lux in tenebris", {"about": "Light in the dark", "theme": "Light", "budget": 900000, "good": "Inside only", "venue": "400 seats", "steps": [{"label": "Venue", "done": True}, {"label": "Songs", "done": False}]}, event_id=ev["id"]))
    assert r["status"] == "running"
    ok(rec(p, "signature", "guest", "Choir of Butare", {"type": "Choir", "reply": "Confirmed", "contact": "0788 000 111"}, parent_id=r["id"]))
    ok(rec(p, "concerts", "plan", "Stage plan", {"tech": [{"label": "Light", "done": True}]}, event_id=ev["id"]))
    sp = ok(rec(p, "sponsors", "sponsor", "Quiet Company", {"type": "Company", "consent": "Not yet"}))
    ok(rec(p, "sponsors", "agreement", "Quiet deal", {"type": "Money", "amount": 5000, "about": "Light"}, parent_id=sp["id"], event_id=ev["id"], ends_at=day(60), send=True))
    d = ok(p.get(f"{C}/signature/records/{r['id']}"))
    lines = {x["label"]: (x["done"], x["total"]) for x in d["state"]["lines"]}
    assert lines["Preparation"] == (1, 2) and lines["Guest performers"] == (1, 1) and lines["Sound and stage"] == (1, 1) and d["state"]["days"] in (39, 40)
    assert {x["title"] for x in d["linked"]} == {"Stage plan", "Quiet deal"}
    m = ok(a.get(f"{C}/signature/records/{r['id']}"))
    assert "900000" not in str(m) and "Quiet" not in str(m) and "0788 000 111" not in str(m) and "Agreements with sponsors" not in str(m)
    ok(state(p, "signature", r, "running", is_public=True))
    w = ok(web.get("/api/site/centres/signature"))
    assert w["items"][0]["event_page"]["id"] == ev["id"] and not any(x in str(w) for x in ("Inside only", "400 seats", "900000", "What went well"))
    assert "Lux in tenebris" in str(ok(web.get("/api/site/home"))["updates"])


def test_exchange_uses_the_partners_and_a_member_can_ask_to_come():
    p, v, a, b = staff("president"), staff("vicepresident"), staff("alto"), staff("bass")
    partner = ok(rec(p, "network", "partner", "Choir of Kampala", {"country": "Uganda", "verified": "Call"}))
    x = ok(rec(a, "exchange", "exchange", "Visit to Kampala", {"type": "Choir visit", "about": "Learn", "good": "Private lesson"}, parent_id=partner["id"], send=True, starts_at=day(20), ends_at=day(22)))
    assert x["status"] == "waiting" and b.get(f"{C}/exchange/records/{x['id']}").status_code == 404
    ok(state(v, "exchange", x, "approved"))
    url = f"{C}/exchange/records/{x['id']}"
    assert ok(b.post(url + "/people", json={}))["me"] == "asked"
    assert [i["title"] for i in ok(p.get(f"{C}/network/records/{partner['id']}"))["linked"]] == ["Visit to Kampala"]
    d = ok(p.get(f"{C}/exchange"))
    assert "Choir of Kampala" in str(d["partners"]) and {n["label"]: n["value"] for n in d["numbers"]}["Coming visits"] == 1
    ok(state(v, "exchange", x, "approved", is_public=True))
    assert "Private lesson" not in str(ok(client().get("/api/site/centres/exchange")))


def test_sponsors_money_promises_and_consent():
    s, v, t, a, web = staff("secretary"), staff("vicepresident"), staff("treasurer"), staff("alto"), client()
    sp = ok(rec(s, "sponsors", "sponsor", "Good Bakery", {"type": "Company", "consent": "Not yet", "phone": "0788 123 456"}))
    assert a.get(f"{C}/sponsors/records/{sp['id']}").status_code == 404 and state(s, "sponsors", sp, "approved", is_public=True).status_code == 409
    deal = {"type": "Money", "amount": 300000, "about": "Bus for the concert", "promises": [{"label": "Name in the programme", "done": False}]}
    assert rec(s, "sponsors", "agreement", "Bakery 2027", deal, parent_id=sp["id"], send=True).status_code == 422  # no last day
    g = ok(rec(s, "sponsors", "agreement", "Bakery 2027", deal, parent_id=sp["id"], send=True, ends_at=day(30)))
    assert g["status"] == "waiting" and state(s, "sponsors", g, "approved").status_code == 403
    assert "Bakery 2027" not in str(ok(t.get("/api/finance/sponsors")))
    ok(state(v, "sponsors", g, "approved"))
    assert "Bakery 2027" in str(ok(t.get("/api/finance/sponsors"))) and a.get("/api/finance/sponsors").status_code == 403
    cat = {c["kind"]: c["id"] for c in ok(t.get("/api/finance/categories"))}
    base = {"amount": 100000, "occurred_on": str(now().date()), "description": "First part", "sponsor_id": g["id"]}
    assert t.post("/api/finance/entries", json={**base, "kind": "expense", "category_id": cat["expense"]}).status_code == 422
    e = ok(t.post("/api/finance/entries", json={**base, "kind": "income", "category_id": cat["income"]}))
    money = lambda c: ok(c.get(f"{C}/sponsors"))["panel"].get("money")  # noqa: E731
    row = lambda: next(x for x in money(v)["rows"] if x["id"] == g["id"])  # noqa: E731
    assert row()["received"] == 0
    ok(staff("president").post(f"/api/finance/entries/{e['id']}/decision", json={"decision": "approved"}))
    assert row() | {} == row() and row()["received"] == 100000 and row()["promised"] == 300000 and money(s) is None
    assert ok(v.get(f"{C}/sponsors/records/{g['id']}"))["received"] == 100000 and "received" not in ok(s.get(f"{C}/sponsors/records/{g['id']}"))
    ok(s.put(f"{C}/sponsors/records/{sp['id']}", json={"kind": "sponsor", "title": "Good Bakery", "data": {"type": "Company", "consent": "Yes", "phone": "0788 123 456"}}))
    ok(state(s, "sponsors", sp, "approved", is_public=True))
    w = str(ok(web.get("/api/site/centres/sponsors"))) + str(ok(web.get("/api/site/home"))["sponsors"])
    assert "Good Bakery" in w and "0788 123 456" not in w and "300000" not in w and "Bakery 2027" not in w
    ok(web.post("/api/site/centres/sponsors/ask", json={"title": "New Shop", "data": {"person": "Eva", "email": "eva@example.com", "message": "We want to help"}}))
    assert "New Shop" in str(ok(s.get(f"{C}/sponsors"))["items"])


def test_public_numbers_show_only_what_was_approved():
    p, s, v, a, web = staff("president"), staff("secretary"), staff("vicepresident"), staff("alto"), client()
    N = "/api/public-numbers"
    assert a.get(N).status_code == 403
    ok(p.post("/api/admin/content/events", json={"title": "Old concert", "kind": "concert", "starts_at": day(-10), "status": "published", "audience": "public"}))
    row = lambda c, code: next(x for x in ok(c.get(N))["items"] if x["code"] == code)  # noqa: E731
    x = row(s, "performances")
    assert x["now"] >= 1 and x["state"] == "off" and not [i for i in ok(web.get("/api/site/numbers"))["items"] if i["code"] == "performances"]
    assert s.post(f"{N}/performances", json={"action": "approve", "value": x["now"] + 5}).status_code == 409
    ok(s.post(f"{N}/performances", json={"action": "approve", "value": x["now"]}))
    ok(p.post("/api/admin/content/events", json={"title": "Older concert", "kind": "concert", "starts_at": day(-11), "status": "published", "audience": "public"}))
    w = ok(web.get("/api/site/numbers"))
    assert w["items"][0]["value"] == x["now"] and w["years"] and row(s, "performances")["state"] == "new"
    d = ok(s.put(f"{N}/new", json={"label": "Years of song", "source": "Founded in 1968, letter in the archive", "value": 58}))
    own = next(i for i in d["items"] if i["own"])
    assert s.post(f"{N}/{own['code']}", json={"action": "approve"}).status_code == 403
    ok(v.post(f"{N}/{own['code']}", json={"action": "approve"}))
    assert "Years of song" in str(ok(web.get("/api/site/home"))["numbers"])
    ok(s.put(f"{N}/{own['code']}", json={"label": "Years of singing", "source": "Founded in 1968, letter in the archive", "value": 58}))
    assert "Years of sing" not in str(ok(web.get("/api/site/numbers")))
    ok(s.post(f"{N}/performances", json={"action": "hide"}))
    assert "performances" not in str(ok(web.get("/api/site/numbers"))["items"])
