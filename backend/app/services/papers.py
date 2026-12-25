"""Official documents: facts from CIMS that fill a part by themselves, and the printed edition."""
import re
from datetime import datetime

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, Spacer
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from xml.sax.saxutils import escape

from .. import models as m
from ..core.deps import now
from . import pdf
from .leaders import public_leaders
from .site import get_group

OPEN_POINT = re.compile(r"\[[^\[\]\n]{2,300}\](?!\()")  # [the leaders decide this], but not a [link](…)
WORDS = {"rehearsal": "Rehearsals", "mass": "Holy Mass", "concert": "Concerts", "prayer": "Prayer meetings", "workshop": "Workshops", "outreach": "Service in the community", "reunion": "Alumni reunions", "competition": "Competitions", "celebration": "Celebrations", "retreat": "Retreats"}


def lines(rows) -> str:
    return "\n".join(f"- {x}" for x in rows if x)


def fact(db: Session, key: str) -> str:
    """Names, offices and accepted work, never private details. The leaders read this text before they approve it and before visitors see it."""
    h, i, c = get_group(db, "home"), get_group(db, "identity"), get_group(db, "contact")
    R, OK = m.Record, ("approved", "running", "done")
    match key:
        case "motto":
            return lines([f"Motto: {i.motto}", f"Supporting phrase: {i.phrase}", f"Slogan: {i.slogan}"])
        case "mission" | "vision":
            return getattr(h, key)
        case "story":
            return h.intro_text
        case "values":
            return lines(h.values)
        case "pillars":
            return lines(f"{p.title}: {p.text}" for p in h.pillars)
        case "leaders":
            return lines(f"{x['role_title']}: {x['name']}" for x in public_leaders(db))
        case "offices":
            return lines(f"{o.name}: {o.responsibilities or o.description}".rstrip(": ") for o in db.scalars(select(m.LeadershipOffice).where(m.LeadershipOffice.is_active).order_by(m.LeadershipOffice.position)))
        case "voices" | "families":
            t = m.VocalSection if key == "voices" else m.ChoirFamily
            return lines(f"{x.name}: {x.description}".rstrip(": ") for x in db.scalars(select(t).order_by(t.position)))
        case "activities":
            E = m.Event
            n = db.execute(select(E.kind, func.count()).where(E.status == "published", E.starts_at < now(), E.audience == "public").group_by(E.kind)).all()
            return lines(f"{WORDS[k]}: {x}" for k, x in n if k in WORDS)
        case "service":
            P = m.OutreachProject
            return lines(x.title for x in db.scalars(select(P).where(P.status == "done", P.is_public).order_by(P.created_at.desc()).limit(10)))
        case "history" | "achievements":
            H = m.HistoryEntry
            kinds = select(H).where(H.is_published).order_by(H.happened_on)
            rows = [x for x in db.scalars(kinds) if (x.kind in ("award", "achievement")) == (key == "achievements")]
            return lines(f"{x.happened_on.year}: {x.title}" for x in rows[:40])
        case "partners":
            return lines(f"{r.title}, {r.data.get('country', '')}" for r in db.scalars(select(R).where(R.centre == "network", R.kind == "partner", R.is_public, R.status.in_(OK)).order_by(R.title)))
        case "goals":
            return lines(f"{r.title} ({r.data.get('area', '')})" for r in db.scalars(select(R).where(R.centre == "strategy", R.kind == "goal", R.status.in_(OK)).order_by(R.ends_at)))
        case "contact":
            return lines([c.location, c.email, c.phone])
    return ""


def complete(db: Session, sections: list[dict]) -> list[dict]:
    """The text of the leaders, followed by the facts of today."""
    out = []
    for s in sections:
        facts = "\n\n".join(x for k in s.get("auto", "").split("+") if k and (x := fact(db, k)))
        out.append({"title": s["title"], "body": s["body"], "facts": facts})
    return out


def open_points(sections: list[dict]) -> int:
    return sum(len(OPEN_POINT.findall(s["body"])) + (0 if s["body"].strip() or s.get("facts") else 1) for s in sections)


def _inline(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\(([^)]*)\)", r"\1", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(s))
    return re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", s)


def printed(db: Session, title: str, about: str, sections: list[dict], number: int, when: datetime | None, by: str, lang: str = "en", inline: bool = False):
    ident = get_group(db, "identity")
    navy, st = HexColor(ident.navy), pdf.style
    state = f"Edition {number}, approved on {pdf.day('en', when.date())}" if number and when else "Draft. Not approved."
    mid = dict(alignment=TA_CENTER)
    story = [Spacer(1, 62 * mm), pdf.text(ident.name.upper(), st(15, True, HexColor("#52607F"), **mid)), Spacer(1, 6 * mm), pdf.text(title, st(27, True, navy, spaceAfter=8, **mid)), pdf.text(about, st(12, **mid)), Spacer(1, 10 * mm), pdf.text(state, st(11, True, **mid))]
    if by:
        story.append(pdf.text(f"Approved by {by}", st(10, **mid)))
    story += [PageBreak(), pdf.text("Contents", st(16, True, navy, spaceAfter=8)), *(pdf.text(f"{i}.  {s['title']}", st(11, spaceAfter=3)) for i, s in enumerate(sections, 1)), PageBreak()]
    for i, s in enumerate(sections, 1):
        story.append(pdf.text(f"{i}. {s['title']}", st(14, True, navy, spaceBefore=12, spaceAfter=5, keepWithNext=1)))
        for raw in (s["body"] + "\n\n" + s.get("facts", "")).split("\n"):
            x = raw.strip()
            if not x:
                continue
            if x.startswith("#"):
                story.append(Paragraph(_inline(x.lstrip("# ")), st(11.5, True, spaceBefore=5, spaceAfter=2, keepWithNext=1)))
            elif x[:2] in ("- ", "* "):
                story.append(Paragraph(f"•  {_inline(x[2:])}", st(10.5, leftIndent=14, firstLineIndent=-10, spaceAfter=2)))
            elif n := re.match(r"(\d+)\. (.*)", x):
                story.append(Paragraph(f"{n[1]}.  {_inline(n[2])}", st(10.5, leftIndent=18, firstLineIndent=-14, spaceAfter=2)))
            else:
                story.append(Paragraph(_inline(x), st(10.5, spaceAfter=5)))
    return pdf.paper(db, re.sub(r"[^a-z0-9]+", "-", title.encode("ascii", "ignore").decode().lower()).strip("-") or "document", title, state, story, "en", inline=inline)
