"""Version 18.2: people write only words. CIMS makes the web address, the summary, the date and the map link."""
from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok

N, P, C = "/api/admin/content/news", "/api/admin/content/pages", "/api/admin/settings/contact"


def test_article_needs_only_title_and_text():
    s = staff("secretary")
    x = ok(s.post(N, json={"title": "Noël à Huye: l'été du chœur!", "body": "## Joy\n\n**We sang** together.\n\nhttps://forms.gle/abc", "is_published": True}))
    assert x["slug"] == "noel-a-huye-lete-du-chur" or x["slug"].startswith("noel-a-huye-lete")
    assert x["summary"] == "Joy We sang together." and x["published_on"]
    y = ok(s.post(N, json={"title": "Noël à Huye: l'été du chœur!", "body": "Second"}))
    assert y["slug"] == x["slug"] + "-2" and y["published_on"] is None
    # a new title does not break the old link, and the summary follows the text
    z = ok(s.put(f"{N}/{x['id']}", json={**{k: x[k] for k in ("slug", "summary", "body", "is_published", "published_on")}, "title": "Other title", "body": "New words."}))
    assert z["slug"] == x["slug"] and z["summary"] == "New words."
    assert ok(s.put(f"{N}/{x['id']}", json={"title": "Again", "body": "a", "summary": "My own"}))["slug"] == x["slug"]
    assert client().get(f"/api/site/news/{y['slug']}").status_code == 404
    for t, want in (("Announcements", "announcements-page"), ("合唱团", "news-")):
        assert ok(s.post(N, json={"title": t}))["slug"].startswith(want)


def test_page_address_never_hides_a_page_of_the_website():
    a = staff("admin")
    assert ok(a.post(P, json={"title": "Login", "body": "x"}))["slug"] == "login-page"
    page = next(x for x in ok(a.get(P + "?size=100"))["items"] if x["slug"] == "about/our-story")
    assert ok(a.put(f"{P}/{page['id']}", json={"title": "Our Story", "body": page["body"], "subtitle": page["subtitle"]}))["slug"] == "about/our-story"


def test_names_and_places_are_enough():
    a = staff("admin")
    old = {k: v for k, v in ok(a.get(C)).items() if k[0] != "_"}
    v = ok(a.put(C, json={**old, "tiktok": "@choraleilluminatio", "facebook": "illuminatio", "linkedin": "linkedin.com/company/x", "map_url": "https://maps.app.goo.gl/abc", "location": "Huye"}))
    assert v["tiktok"] == "https://www.tiktok.com/@choraleilluminatio" and v["facebook"] == "https://www.facebook.com/illuminatio" and v["linkedin"] == "https://linkedin.com/company/x"
    assert ok(a.put(C, json={**v, "location": "Kigali"}))["map_url"] == ""
    for bad in ("javascript:alert(1)", "//evil.example", "data:text/html,x"):
        assert a.put(C, json={**v, "facebook": bad}).status_code == 422
    ok(a.put(C, json=old))
