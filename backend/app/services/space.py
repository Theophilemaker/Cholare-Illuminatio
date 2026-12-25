"""How full the database is, what uses the space, and how to move files out of it.
A file is moved in this order: copy, read the copy back, point to the copy, delete the original. If something fails, the original stays."""
import time as clock

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session, undefer

from .. import models as m
from ..core.config import get_settings
from ..core.db import engine
from . import bucket
from .site import get_group
from .storage import get_storage

F = m.StoredFile
# the first word of the key says where a file comes from
KIND = {"media": "Pictures", "films": "Short film of the homepage", "documents": "Documents", "attachments": "Files of activities, meetings and tasks", "receipts": "Receipts", "centres": "Files and recordings of the centres", "voices": "Voice recordings", "forms": "Files of forms", "care": "Files of private requests", "elections": "Files of candidates"}
WARN, FULL = 70, 90


def owners():
    """Every table that points to files: (model, column of the place, column of the key, is it a folder?)"""
    for x in m.Base.registry.mappers:
        c = x.class_
        if c is m.MediaAsset:
            yield c, c.storage_backend, c.storage_key, True
        elif hasattr(c, "file_backend") and hasattr(c, "file_key"):
            yield c, c.file_backend, c.file_key, False


def used(db: Session) -> tuple[int, int]:
    return db.scalar(text("select pg_database_size(current_database())")), db.scalar(text("select pg_total_relation_size('stored_files')"))


def percent(db: Session) -> int:
    return round(100 * used(db)[0] / (get_group(db, "system").database_mb * 1048576))


def deleted(db: Session, days: int = 0):
    A = m.MediaAsset
    from ..core.deps import now
    from datetime import timedelta
    return select(A).where(A.deleted_at.is_not(None), A.deleted_at <= now() - timedelta(days=days), A.category.not_in(("profile", "receipt")))


def sizes(db: Session) -> dict:
    """Bytes of the files in the database, for each kind. octet_length does not load the files."""
    first = func.split_part(F.key, "/", 1)
    rows = db.execute(select(first, func.count(), func.sum(func.octet_length(F.data))).group_by(first)).all()
    return {k: (n, int(b or 0)) for k, n, b in rows}


def waiting(db: Session) -> int:
    """How many pictures and files still have their bytes in the database."""
    n = 0
    for c, place, key, folder in owners():
        n += db.scalar(select(func.count()).select_from(c).where(place == "database", key != "", select(F.key).where(F.key.startswith(key + "/") if folder else F.key == key).exists()))
    return n


def report(db: Session) -> dict:
    c = get_settings()
    total, files = used(db)
    limit = get_group(db, "system").database_mb * 1048576
    kinds = sizes(db)
    inside = sum(b for _, b in kinds.values())
    log = db.scalar(text("select pg_total_relation_size('audit_logs')"))
    gone = list(db.scalars(deleted(db)))
    freed = sum(db.scalar(select(func.coalesce(func.sum(func.octet_length(F.data)), 0)).where(F.key.startswith(a.storage_key + "/", autoescape=True))) for a in gone if a.storage_backend == "database")
    parts = [{"name": KIND.get(k, "Other files"), "files": n, "bytes": b} for k, (n, b) in kinds.items()]
    parts += [{"name": "Activity log", "files": 0, "bytes": log}, {"name": "Members, activities and all other records", "files": 0, "bytes": max(0, total - files - log)}]
    empty = max(0, files - inside)
    if empty > 5 * 1048576:
        parts.append({"name": "Empty space that can be given back", "files": 0, "bytes": empty})
    left = waiting(db)
    ready, on = bucket.ready(), c.storage_backend == "s3"
    step = "connect" if not ready else "switch" if not on else "move" if left else "compact" if empty > 5 * 1048576 else "done"
    p = round(100 * total / limit)
    return {"total": total, "limit": limit, "percent": p, "level": "full" if p >= FULL else "warn" if p >= WARN else "good", "parts": sorted(parts, key=lambda x: -x["bytes"]), "backend": c.storage_backend, "ready": ready, "step": step, "waiting": left, "empty": empty,
            "deleted": {"count": len(gone), "bytes": int(freed), "old": len(list(db.scalars(deleted(db, 30))))}}


def test_bucket() -> None:
    """Writes, reads and deletes a small file. Raises when one of these does not work."""
    st, key = get_storage("s3"), "test/cims/check.txt"
    st.put(key, b"CIMS", "text/plain")
    if st.get(key) != b"CIMS":
        raise RuntimeError("different")
    st.delete_folder("test/cims")


def move(db: Session, seconds: float = 20, most: int = 60) -> dict:
    """Moves some files, then stops, because one request may not take long. The screen asks again until nothing is left."""
    end, moved, size, failed, st = clock.monotonic() + seconds, 0, 0, 0, get_storage("s3")
    for c, place, key, folder in owners():
        has = select(F.key).where(F.key.startswith(key + "/") if folder else F.key == key).exists()
        for i in list(db.scalars(select(c.id).where(place == "database", key != "", has).limit(most))):
            if moved + failed >= most or clock.monotonic() > end:
                break
            row = db.scalar(select(c).where(c.id == i, place == "database").with_for_update(skip_locked=True))
            if not row:
                continue
            k = getattr(row, key.key)
            blobs = list(db.scalars(select(F).options(undefer("*")).where(F.key.startswith(k + "/", autoescape=True) if folder else F.key == k)))
            try:
                for b in blobs:
                    st.put(b.key, b.data, b.mime)
                    if st.get(b.key) != b.data:
                        raise RuntimeError("different")
            except Exception:
                db.rollback()
                failed += 1
                if failed >= 3:  # the storage does not answer; do not try all of them
                    return {"moved": moved, "bytes": size, "failed": failed}
                continue
            setattr(row, place.key, "s3")
            size += sum(len(b.data) for b in blobs)
            db.execute(delete(F).where(F.key.in_([b.key for b in blobs])))
            db.commit()
            moved += 1
    return {"moved": moved, "bytes": size, "failed": failed}


def compact() -> None:
    """Gives the empty space of moved files back. The table is closed for a few seconds."""
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        c.execute(text("vacuum full stored_files"))


def purge(db: Session, days: int, most: int = 100) -> int:
    """Removes pictures that somebody deleted. After this, nobody can bring them back."""
    n = 0
    for a in list(db.scalars(deleted(db, days).limit(most))):
        place, key = a.storage_backend, a.storage_key
        try:
            get_storage(place).delete_folder(key)
        except Exception:
            continue
        db.delete(a)
        db.commit()
        n += 1
    return n
