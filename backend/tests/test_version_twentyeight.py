"""Version 24.1: space in the database, moving files to the private storage (a stand-in for R2), removing deleted pictures, and the start checklist."""
import boto3
from moto.server import ThreadedMotoServer
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from test_api import app, applicant, client, database, fresh_limits, png, staff  # noqa: F401
from test_version_fourteen import ok

from app import models as m
from app.core.config import get_settings
from app.core.db import engine
from app.services import bucket, space, storage

S = "/api/admin/storage"


def picture(c, name):
    return ok(c.post("/api/admin/media", files={"file": (f"{name}.png", png(), "image/png")}, data={"title": name, "category": "general"}))


def stored():
    with Session(engine) as db:
        return db.scalar(select(func.count()).select_from(m.StoredFile))


def test_move_to_the_private_storage(monkeypatch):
    a, p, web = staff("admin"), staff("president"), client()
    c = get_settings()
    monkeypatch.setattr(c, "storage_backend", "database")
    x, y = picture(p, "Mass"), picture(p, "Concert")
    n = stored()
    assert n >= 4 and p.get(S).status_code == 403 and staff("alto").get(S).status_code == 403
    d = ok(a.get(S))
    assert d["step"] == "connect" and d["waiting"] >= 2 and d["limit"] == 1024 * 1048576 and d["level"] == "good" and "Pictures" in {i["name"] for i in d["parts"]}
    assert a.post(f"{S}/test").status_code == 409 and a.post(f"{S}/move").status_code == 409
    srv = ThreadedMotoServer(port=0)
    srv.start()
    url = "http://%s:%s" % srv.get_host_and_port()
    for k, v in {"s3_endpoint_url": url, "s3_bucket": "cims-files", "s3_access_key_id": "k", "s3_secret_access_key": "topsecret", "s3_region": "us-east-1"}.items():
        monkeypatch.setattr(c, k, v)
    bucket.client.cache_clear()
    storage._cache.pop("s3", None)
    try:
        r = a.post(f"{S}/test")
        assert r.status_code == 502 and "no bucket" in r.text and "topsecret" not in r.text
        s3 = boto3.client("s3", endpoint_url=url, aws_access_key_id="k", aws_secret_access_key="s", region_name="us-east-1")
        s3.create_bucket(Bucket="cims-files")
        ok(a.post(f"{S}/test"))
        assert "Contents" not in s3.list_objects_v2(Bucket="cims-files")
        assert ok(a.get(S))["step"] == "switch" and a.post(f"{S}/move").status_code == 409
        monkeypatch.setattr(c, "storage_backend", "s3")
        assert ok(a.get(S))["step"] == "move"
        before = web.get(f"/api/media/{x['id']}/320").content
        # when the storage fails, nothing is lost
        real = storage.S3Storage.get
        monkeypatch.setattr(storage.S3Storage, "get", lambda self, key: b"broken")
        assert a.post(f"{S}/move").status_code == 502 and stored() == n and web.get(f"/api/media/{x['id']}/320").content == before
        monkeypatch.setattr(storage.S3Storage, "get", real)
        for _ in range(20):
            r = ok(a.post(f"{S}/move"))
            if not r["waiting"]:
                break
        assert r["waiting"] == 0 and web.get(f"/api/media/{x['id']}/320").content == before and len(before) > 50
        with Session(engine) as db:
            assert db.get(m.MediaAsset, x["id"]).storage_backend == "s3" and not db.scalar(select(func.count()).select_from(m.MediaAsset).where(m.MediaAsset.storage_backend == "database", select(m.StoredFile.key).where(m.StoredFile.key.startswith(m.MediaAsset.storage_key + "/")).exists()))
        assert ok(a.post(f"{S}/compact"))["step"] == "done"
        # a deleted picture stays until the Admin removes it for ever
        ok(p.delete(f"/api/admin/media/{y['id']}"))
        assert ok(a.get(S))["deleted"]["count"] >= 1 and ok(a.post(f"{S}/purge", json={"days": 30}))["result"]["removed"] == 0
        assert p.post(f"{S}/purge", json={"days": 0}).status_code == 403
        r = ok(a.post(f"{S}/purge", json={"days": 0}))
        assert r["result"]["removed"] >= 1 and r["deleted"]["count"] == 0
        with Session(engine) as db:
            key = db.scalar(select(m.AuditLog.id).where(m.AuditLog.action == "media.deleted", m.AuditLog.target_id == y["id"]))
        assert p.post(f"/api/admin/audit/{key}/restore").status_code == 404
        assert web.get(f"/api/media/{x['id']}/320").status_code == 200
    finally:
        srv.stop()
        bucket.client.cache_clear()
        storage._cache.pop("s3", None)
        with Session(engine) as db:  # the stand-in is gone; the other tests need no pictures from it
            db.execute(text("delete from media_assets where storage_backend = 's3'"))
            db.commit()


def test_every_file_table_is_known():
    names = {c.__tablename__ for c, *_ in space.owners()}
    columns = {t.name for t in m.Base.metadata.tables.values() if "file_backend" in t.c or "storage_backend" in t.c}
    assert names == columns and len(names) == 9


def test_warning_at_70_and_90(monkeypatch):
    from app.services.automation import run_one
    a, p = staff("admin"), staff("president")
    title = lambda c: str(c.get("/api/notifications").json())  # noqa: E731
    with Session(engine) as db:
        assert "notices" not in run_one(db, "storage_space", "test", force=True)
        monkeypatch.setattr(space, "percent", lambda _: 74)
        assert run_one(db, "storage_space", "test", force=True)["notices"] >= 1
        assert run_one(db, "storage_space", "test", force=True)["notices"] == 0
        monkeypatch.setattr(space, "percent", lambda _: 93)
        assert run_one(db, "storage_space", "test", force=True)["notices"] >= 1
    assert "almost full: 74%" in title(a) and "almost full: 93%" in title(a) and "almost full" not in title(p)


def test_start_checklist():
    a, p, s = staff("admin"), staff("president"), staff("secretary")
    assert s.get("/api/start").status_code == 403
    d = ok(p.get("/api/start"))
    items = {i["label"]: i for g in d["groups"] for i in g["items"]}
    assert items["CIMS can send emails"]["who"] == "Admin" and not items["CIMS can send emails"]["url"] and items["Official documents with an approved edition"]["want"] == 5
    assert ok(a.get("/api/start"))["groups"][4]["items"][1]["url"]
    n = d["done"]
    assert p.post("/api/start", json={"code": "nonsense", "done": True}).status_code == 422
    d = ok(p.post("/api/start", json={"code": "phones", "done": True}))
    h = next(x for x in d["hand"] if x["code"] == "phones")
    assert d["done"] == n + 1 and h["by"] and h["on"] and "start_ticks" not in client().get("/api/site").text
    assert ok(p.post("/api/start", json={"code": "phones", "done": False}))["done"] == n
