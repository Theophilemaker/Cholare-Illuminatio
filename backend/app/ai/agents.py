"""The AI agents. An agent reads only what the person who asks may see, answers, and may propose drafts.
Nothing is written into CIMS until a person with the right permission accepts the proposal. There is no action for members, families, voices, money, roles, recordings or deleting."""
from datetime import timedelta

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import models as m
from ..core.deps import now, permissions_of
from ..models import User
from ..services.site import local_now
from .data import SOURCES, knowledge


class In(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)


class TaskData(In):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=3000)
    due_on: str = Field(default="", max_length=10)


class EventData(In):
    title: str = Field(min_length=3, max_length=160)
    kind: str = Field(default="rehearsal", max_length=20)
    day: str = Field(max_length=10)
    time: str = Field(default="17:00", max_length=5)
    venue: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=5000)


class NewsData(In):
    title: str = Field(min_length=3, max_length=160)
    summary: str = Field(default="", max_length=400)
    body: str = Field(default="", max_length=8000)


class TextData(In):
    title: str = Field(min_length=3, max_length=160)
    source_lang: str = Field(default="en", pattern="^(en|rw|fr|sw)$")
    source: str = Field(min_length=2, max_length=6000)
    en: str = Field(default="", max_length=8000)
    rw: str = Field(default="", max_length=8000)
    fr: str = Field(default="", max_length=8000)
    sw: str = Field(default="", max_length=8000)


class RecordData(In):
    title: str = Field(min_length=3, max_length=200)
    about: str = Field(default="", max_length=6000)
    category: str = Field(default="", max_length=60)


ACTIONS = {  # code: (words for people, permission of the person who accepts, fields, what the model reads)
    "task": ("Make a task", "tasks.manage", TaskData, '{"title","description","due_on":"YYYY-MM-DD"}'),
    "event": ("Make a draft activity", "events.manage", EventData, '{"title","kind":"rehearsal|concert|mass|meeting|workshop|event","day":"YYYY-MM-DD","time":"HH:MM","venue","description"}'),
    "news": ("Make a draft announcement", "news.manage", NewsData, '{"title","summary","body"}'),
    "text": ("Make a translation to check", "translations.manage", TextData, '{"title","source_lang":"en|rw|fr|sw","source","en","rw","fr","sw"}'),
    "goal": ("Make a draft goal", "reports.annual", RecordData, '{"title","about","category":"Members and community|Musical excellence|Leadership|Financial sustainability|Digital work|International partners|Cultural heritage|Youth and alumni"}'),
    "archive": ("Make a draft for the archive", "history.manage", RecordData, '{"title","about","category":"Song|Recording|Photograph|Interview|Document|Story|Research"}'),
    "study": ("Make a draft research project", "documents.manage", RecordData, '{"title","about","category":"Music education|Choir performance|African sacred music|Voice|Music technology|Other"}'),
}


def a(name, about, need, job, reads=(), acts=()):
    return {"name": name, "about": about, "need": need, "job": job, "reads": list(reads), "actions": list(acts)}


# `need` is the permission to use the agent. "" = every member.
AGENTS = {
    "rehearsal": a("Rehearsal planning", "Timed plans for rehearsals, from the calendar and the songs that are not ready.", "events.manage", "Plan rehearsals with warm-up, work in the voices, the whole choir and a closing prayer. The Director of Music decides.", ("calendar", "songs"), ("event", "task")),
    "event": a("Event planning", "Checklists and tasks for a concert, a Mass or a journey.", "events.manage", "Prepare events: responsibilities and tasks counted back from the day.", ("calendar",), ("event", "task", "news")),
    "music": a("Music education", "Explains notes, rhythm, breathing and theory, with exercises.", "", "Teach music theory and healthy singing at the level of the learner, with one small exercise. For pain or lasting hoarseness, advise rest and a doctor. Never write out the words or the melody of a song.", ("songs",)),
    "meeting": a("Meeting preparation", "Agendas, and minutes from your notes.", "meetings.manage", "Prepare an agenda, or turn notes into draft minutes with decisions and actions.", ("work",), ("task",)),
    "report": a("Report generation", "Reports from the numbers of CIMS, without names.", "reports.view", "Write a short report: summary, numbers, what went well, what needs attention, next steps. Say when a number is not recorded.", ("numbers", "work"), ("news",)),
    "translation": a("Translation", "English, Kinyarwanda, French and Kiswahili. A person checks each text.", "translations.manage", "Translate into the languages that are asked for. Keep names, dates and the Latin motto. Propose the text for checking.", (), ("text",)),
    "knowledge": a("Institutional knowledge", "Answers about the choir, its rules and documents.", "", "Answer from the published texts and the titles of the documents, and name the source.", ("library",)),
    "membership": a("Membership assistance", "Polite answers to questions about joining.", "members.manage", "Help with letters and answers about membership. Never decide or predict whether somebody is accepted.", ("numbers", "public"), ("news",)),
    "alumni": a("Alumni support", "Invitations and ideas for former members.", "alumni.manage", "Help to stay close to former members. Never put pressure on anybody to give money.", ("numbers", "calendar"), ("event", "news")),
    "research": a("Research assistance", "Questions, methods and structure for a study.", "", "Help to plan a study: question, method, steps and limits. Never invent a source; write [source needed].", ("public",), ("study",)),
    "strategy": a("Strategic planning", "Goals and steps for one year or five years.", "reports.annual", "Help leaders to write clear goals with steps and a way to measure them. Give options with advantages and risks.", ("numbers", "work"), ("goal", "task")),
    "archive": a("Music archive classification", "Sorts and describes songs and documents for the archive.", "history.manage", "Suggest title, type, country, language and tradition from the facts that are given. Never invent a composer, a date or an origin; say what must be checked.", ("songs",), ("archive",)),
    "office": a("Administrative assistance", "Letters, announcements and lists.", "tasks.manage", "Write letters, announcements and simple lists, short and polite.", ("calendar", "public"), ("news", "task")),
}


def calendar(db: Session, user: User) -> str:
    from ..api.routes.plans import gather
    t = local_now(db).date()
    d = gather(db, user, t, t + timedelta(days=45), "en")
    rows = [f"{x['date']} {i['time']} {i['title']} ({i['place']}). Songs: {i['note']}" for x in d["days"] for i in x["items"] if not i["title"].startswith("Birthday")]
    return "\n".join(rows[:60]) or "The calendar is empty for the next 45 days."


READS = {"calendar": ("Reads the calendar of the next 45 days.", calendar), "songs": ("Reads the song list.", SOURCES["songs"]), "numbers": ("Reads numbers, without names.", SOURCES["report"]), "work": ("Reads open tasks and decisions, without names of people.", SOURCES["leadership"]),
         "library": ("Reads published texts and titles of documents that you may open.", SOURCES["knowledge"]), "public": ("Reads the published texts of the website.", lambda db, user: knowledge(db))}


def facts(db: Session, user: User, agent: dict) -> str:
    return "\n\n".join(f"{k.upper()}\n{READS[k][1](db, user)[:7000]}" for k in agent["reads"])[:13000]


def carry_out(db: Session, user: User, kind: str, data: dict) -> tuple[str, str]:
    """After a person accepted. Everything is a draft: nothing is published and nobody is told."""
    from datetime import date, datetime, time

    from pydantic import ValidationError
    label, need, schema, _ = ACTIONS[kind]
    if need not in permissions_of(user):
        raise HTTPException(403, "Your role does not allow this action.")
    try:
        d = schema(**data)
    except ValidationError as e:
        raise HTTPException(422, {"field": str(e.errors()[0]["loc"][0]), "message": "Check this answer."})

    def day(s: str, field: str) -> date | None:
        try:
            return date.fromisoformat(s) if s else None
        except ValueError:
            raise HTTPException(422, {"field": field, "message": "Check the date."})
    if kind == "task":
        x, url = m.Task(title=d.title, description=d.description, due_on=day(d.due_on, "due_on"), created_by=user.id), "/dashboard/tasks"
    elif kind == "event":
        try:
            at = datetime.combine(day(d.day, "day") or now().date(), time.fromisoformat(d.time or "17:00"), local_now(db).tzinfo)
        except ValueError:
            raise HTTPException(422, {"field": "time", "message": "Check the time."})
        ok = ("rehearsal", "event", "concert", "mass", "prayer", "workshop", "meeting", "outreach", "reunion", "retreat", "competition", "celebration")
        x, url = m.Event(kind=d.kind if d.kind in ok else "event", title=d.title, description=d.description, venue=d.venue, starts_at=at, audience="members", status="draft"), "/dashboard/admin/events"
    elif kind == "news":
        from uuid import uuid4
        x, url = m.NewsPost(slug=f"draft-{uuid4().hex[:10]}", kind="announcement", audience="members", title=d.title, summary=d.summary, body=d.body, is_published=False), "/dashboard/admin/news"
    elif kind == "text":
        x, url = m.TextTranslation(title=d.title, source_lang=d.source_lang, source=d.source, targets={k: getattr(d, k) for k in ("en", "rw", "fr", "sw") if k != d.source_lang and getattr(d, k)}, created_by=user.id), "/dashboard/translate"
    else:
        from ..services.centres import kind_of
        centre, k, key = {"goal": ("strategy", "goal", "area"), "archive": ("heritage", "item", "type"), "study": ("research", "study", "category")}[kind]
        field = next(f for f in kind_of(centre, k)["fields"] if f["key"] == key)
        body = {("background" if centre == "heritage" else "about"): d.about, **({key: d.category} if d.category in field["options"] else {})}
        x, url = m.Record(centre=centre, kind=k, title=d.title, data=body, status="draft", created_by=user.id), f"/dashboard/centre/{centre}"
    db.add(x)
    db.flush()
    if isinstance(x, m.Record):
        db.add(m.RecordNote(record_id=x.id, user_id=user.id, kind="status", text="draft"))
        url += f"?open={x.id}"
    return url, str(x.id)
