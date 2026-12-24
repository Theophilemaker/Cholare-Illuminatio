"""One search for the whole dashboard, and the copy of the own data. Each part follows the same rule as its own page."""
import json
from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Response
from fastapi.encoders import jsonable_encoder
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import Base, get_db
from ...core.deps import audit, current_user, is_member, now, permissions_of, rate_limit
from ...models import User
from ...services.notify import for_person, full_ids, is_alum
from .custom_forms import may_fill
from .documents import may_read
from .site import visible_news

router = APIRouter(tags=["Search and own data"])


@router.get("/search")
def search(q: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = q.strip()[:80]
    if len(q) < 2:
        return {"groups": []}
    rate_limit(db, f"search:{user.id}", 120, 600)
    mine, inside, has = permissions_of(user), is_member(user), lambda *c: or_(*[x.icontains(q, autoescape=True) for x in c])
    out: list[dict] = []

    def add(name: str, rows) -> None:
        rows = [{"title": t, "note": n, "url": u} for t, n, u in rows][:8]
        if rows:
            out.append({"name": name, "items": rows})
    E, D, S, T, K, V, P = m.Event, m.Document, m.Song, m.Task, m.Decision, m.Video, m.PrivateVideo
    if "members.view" in mine:
        add("Members", [(u.full_name, ", ".join(x.name for x in (u.section, u.family) if x), "/dashboard/admin/members") for u in db.scalars(select(User).where(User.id.not_in(full_ids()), has(User.full_name, User.email, User.membership_number)).order_by(User.full_name).limit(8))])
    if inside:
        s = select(E).where(has(E.title, E.venue, E.summary), E.status.in_(["published", "archived"]), or_(for_person(E, user), "events.manage" in mine))
        add("Activities", [(e.title, e.starts_at.date().isoformat(), "/dashboard/events") for e in db.scalars(s.order_by(E.starts_at.desc()).limit(8))])
        t = select(T).where(has(T.title, T.description))
        if "tasks.manage" not in mine:
            t = t.where(T.id.in_(select(m.TaskAssignee.task_id).where(m.TaskAssignee.user_id == user.id)))
        add("Tasks", [(x.title, x.due_on.isoformat() if x.due_on else "", "/dashboard/tasks") for x in db.scalars(t.order_by(T.created_at.desc()).limit(8))])
        add("Forms", [(f.title, "", "/dashboard/forms") for f in db.scalars(select(m.FormDef).where(has(m.FormDef.title))) if may_fill(f, user)])
        from .videos import may_watch
        add("Private videos", [(v.title, "", "/dashboard/videos") for v in db.scalars(select(P).where(has(P.title, P.description), P.status == "ready")) if may_watch(v, user)])
        add("Songs", [(x.title, x.composer, "/dashboard/admin/songs" if "music.manage" in mine else "/music/repertoire") for x in db.scalars(select(S).where(has(S.title, S.composer), or_(S.is_public, "music.manage" in mine)).order_by(S.title).limit(8))])
    if "meetings.manage" in mine:
        add("Decisions", [(f"{d.number} {d.title}", "", "/dashboard/meetings") for d in db.scalars(select(K).where(has(K.number, K.title)).order_by(K.decided_on.desc()).limit(8))])
    add("Documents", [(d.title, "", "/dashboard/documents") for d in db.scalars(select(D).where(has(D.title, D.description), ~D.is_archived).order_by(D.title)) if may_read(d, user)])
    if "alumni.manage" in mine:
        A = m.AlumniProfile
        add("Alumni", [(a.full_name, a.occupation, "/dashboard/admin/alumni") for a in db.scalars(select(A).where(has(A.full_name, A.occupation, A.location)).order_by(A.full_name).limit(8))])
    N = m.NewsPost
    add("News", [(n.title, "", f"/news/{n.slug}") for n in db.scalars(visible_news(db, members=inside, alumni=is_alum(user)).where(has(N.title, N.summary)).limit(8))])
    add("Videos", [(v.title, "", "/media/videos") for v in db.scalars(select(V).where(has(V.title, V.description), V.is_published).limit(8))])
    return {"groups": out}


SKIP = {"login_sessions", "one_time_tokens", "stored_files"}


@router.get("/my-data")
def my_data(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Everything that is stored under the own account, as one file. Keys and passwords stay out."""
    rate_limit(db, f"mydata:{user.id}", 5, 86400)
    show = lambda row: {c.key: getattr(row, c.key) for c in type(row).__mapper__.column_attrs if not c.key.endswith(("_enc", "_hash")) and "password" not in c.key and c.key not in ("file_key", "code", "card_code")}  # noqa: E731
    data = {"made_at": now(), "account": {**show(user), "roles": [r.role_code for r in user.roles]}}
    for mapper in sorted(Base.registry.mappers, key=lambda x: x.local_table.name):
        t, cls = mapper.local_table.name, mapper.class_
        col = next((getattr(cls, c) for c in ("user_id", "mentee_id") if c in mapper.columns), None)
        if col is None or t in SKIP or t == "users":
            continue
        rows = [show(r) for r in db.scalars(select(cls).where(col == user.id).limit(5000))]
        if rows:
            data[t] = rows
    audit(db, user, "account.data_copied", "user", user.id, user.full_name, request=request)
    db.commit()
    return Response(json.dumps(jsonable_encoder(data, custom_encoder={timedelta: str}), ensure_ascii=False, indent=2), media_type="application/json", headers={"Content-Disposition": 'attachment; filename="cims-my-data.json"', "Cache-Control": "no-store"})
