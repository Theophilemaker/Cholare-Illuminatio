"""Printed papers of the choir: member list, member cards, development passport and plans. Made on the server, so they look the same on every phone."""
import io
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from xml.sax.saxutils import escape

from fastapi import Response
from PIL import Image as Pil
from PIL import ImageOps
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from .. import models as m
from .site import get_group, local_now, media_by_id
from .storage import get_storage

FONTS = Path(__file__).parent.parent / "assets"
pdfmetrics.registerFont(TTFont("Cims", FONTS / "LiberationSans-Regular.ttf"))
pdfmetrics.registerFont(TTFont("CimsB", FONTS / "LiberationSans-Bold.ttf"))
pdfmetrics.registerFontFamily("Cims", normal="Cims", bold="CimsB", italic="Cims", boldItalic="CimsB")
INK, MUTED, LINE, SOFT = HexColor("#0B1B3F"), HexColor("#52607F"), HexColor("#DFE4EF"), HexColor("#F2F4F9")

WORDS = {  # English | French | Kinyarwanda | Kiswahili
    "Page {0}": ("Page {0}", "Urupapuro rwa {0}", "Ukurasa wa {0}"), "Printed on {0}": ("Imprimé le {0}", "Byacapwe ku wa {0}", "Imechapishwa tarehe {0}"),
    "Members of the choir": ("Membres du chœur", "Abanyamuryango ba korali", "Wanachama wa kwaya"), "{0} members": ("{0} membres", "Abanyamuryango {0}", "Wanachama {0}"),
    "Private information. Keep this paper in a safe place.": ("Informations privées. Gardez ce document en lieu sûr.", "Amakuru y’ibanga. Bika uru rupapuro ahantu hizewe.", "Taarifa za siri. Tunza karatasi hii mahali salama."),
    "Photo": ("Photo", "Ifoto", "Picha"), "Name": ("Nom", "Amazina", "Jina"), "Number": ("Numéro", "Nimero", "Namba"), "Phone": ("Téléphone", "Telefone", "Simu"), "Email": ("E-mail", "Imeri", "Barua pepe"),
    "Voice": ("Voix", "Ijwi", "Sauti"), "Family": ("Famille", "Umuryango", "Familia"), "Born on": ("Né(e) le", "Yavutse ku wa", "Tarehe ya kuzaliwa"), "Joined": ("Entrée", "Yinjiye", "Alijiunga"), "Address": ("Adresse", "Aho atuye", "Anwani"),
    "Emergency contact": ("Contact d’urgence", "Uwo bahamagara byihutirwa", "Mtu wa dharura"), "Occupation": ("Profession", "Umwuga", "Kazi"), "School or university": ("École ou université", "Ishuri cyangwa kaminuza", "Shule au chuo"), "Study": ("Études", "Ibyo yiga", "Masomo"), "Range": ("Étendue vocale", "Urugero rw’ijwi", "Upeo wa sauti"),
    "Offices": ("Fonctions", "Inshingano", "Nyadhifa"), "Details complete": ("Données complètes", "Umwirondoro wuzuye", "Taarifa zimekamilika"), "yes": ("oui", "yego", "ndiyo"), "no": ("non", "oya", "hapana"), "Signature": ("Signature", "Umukono", "Sahihi"), "No photo": ("Pas de photo", "Nta foto", "Hakuna picha"),
    "Plan of the day": ("Plan du jour", "Gahunda y’umunsi", "Mpango wa siku"), "Plan of the week": ("Plan de la semaine", "Gahunda y’icyumweru", "Mpango wa wiki"), "Plan of the month": ("Plan du mois", "Gahunda y’ukwezi", "Mpango wa mwezi"),
    "Most important": ("Priorités", "Iby’ingenzi", "Muhimu zaidi"), "Suggestions": ("Suggestions", "Ibitekerezo", "Mapendekezo"), "Tasks": ("Tâches", "Imirimo", "Kazi za kufanya"), "Nothing is planned.": ("Rien n’est prévu.", "Nta gahunda ihari.", "Hakuna kilichopangwa."), "Prepared by": ("Préparé par", "Byateguwe na", "Imeandaliwa na"), "Approved by": ("Approuvé par", "Byemejwe na", "Imeidhinishwa na"),
    "The words were written with the help of AI. The dates come from CIMS.": ("Texte rédigé avec l’aide de l’IA. Les dates viennent de CIMS.", "Amagambo yanditswe hifashishijwe AI. Amatariki ava muri CIMS.", "Maneno yameandikwa kwa msaada wa AI. Tarehe zinatoka CIMS."),
    "Development passport": ("Passeport de développement", "Pasiporo y’iterambere", "Pasipoti ya maendeleo"), "My way with the choir": ("Mon parcours avec le chœur", "Urugendo rwanjye muri korali", "Safari yangu na kwaya"), "Attendance": ("Présence", "Ubwitabire", "Mahudhurio"), "In numbers": ("En chiffres", "Mu mibare", "Kwa takwimu"),
    "Musical year": ("Année musicale", "Umwaka w’umuziki", "Mwaka wa muziki"), "Musical Excellence Centre": ("Centre d’excellence musicale", "Ikigo cy’ubuhanga mu muziki", "Kituo cha ubora wa muziki"), "Nothing is written down yet.": ("Rien n’est encore noté.", "Nta kintu cyanditswe.", "Hakuna kilichoandikwa bado."),
    "Musical goals": ("Objectifs musicaux", "Intego z’umuziki", "Malengo ya muziki"), "Song targets": ("Objectifs des chants", "Intego z’indirimbo", "Malengo ya nyimbo"), "Title": ("Titre", "Umutwe", "Kichwa"), "For": ("Pour", "Bigenewe", "Kwa"), "Status": ("État", "Uko bihagaze", "Hali"), "Progress": ("Progrès", "Aho bigeze", "Maendeleo"),
    "Rehearsal participation": ("Participation aux répétitions", "Ubwitabire mu myitozo", "Mahudhurio ya mazoezi"), "Participation of the voices in 90 days": ("Participation des voix en 90 jours", "Ubwitabire bw’amajwi mu minsi 90", "Mahudhurio ya sauti ndani ya siku 90"), "Month": ("Mois", "Ukwezi", "Mwezi"), "Present": ("Présents", "Abitabiriye", "Waliohudhuria"),
    "Review of our singing": ("Bilan de notre chant", "Isuzuma ry’uko turirimba", "Tathmini ya uimbaji wetu"), "Finished courses": ("Cours terminés", "Amasomo yarangiye", "Kozi zilizokamilika"), "Course": ("Cours", "Isomo", "Kozi"), "People": ("Personnes", "Abantu", "Watu"), "Whole choir": ("Toute la chorale", "Korali yose", "Kwaya nzima"),
    "Accepted": ("Accepté", "Byemewe", "Imekubaliwa"), "In progress": ("En cours", "Birimo gukorwa", "Inaendelea"), "Completed": ("Terminé", "Byarangiye", "Imekamilika"), "Soprano": ("Soprano", "Soprano", "Soprano"), "Alto": ("Alto", "Alto", "Alto"), "Tenor": ("Ténor", "Tenor", "Tenor"), "Bass": ("Basse", "Bass", "Besi"),
    "Service project": ("Projet de service", "Umushinga w’ubugiraneza", "Mradi wa huduma"), "Goal": ("Objectif", "Intego", "Lengo"), "For which community": ("Pour quelle communauté", "Bigenewe abahe", "Kwa jamii gani"), "Place": ("Lieu", "Ahantu", "Mahali"), "Date": ("Date", "Itariki", "Tarehe"), "Coordinator": ("Coordination", "Umuhuzabikorwa", "Mratibu"),
    "What we need": ("Ce qu’il nous faut", "Ibyo dukeneye", "Tunachohitaji"), "Steps": ("Étapes", "Intambwe", "Hatua"), "Helpers": ("Bénévoles", "Abafasha", "Wasaidizi"), "Hours": ("Heures", "Amasaha", "Saa"), "Money": ("Argent", "Amafaranga", "Fedha"), "Planned": ("Prévu", "Ateganyijwe", "Zilizopangwa"), "Given": ("Reçu", "Yatanzwe", "Zilizotolewa"), "Spent": ("Dépensé", "Yakoreshejwe", "Zilizotumika"),
    "People helped": ("Personnes aidées", "Abantu bafashijwe", "Watu waliosaidiwa"), "Result": ("Résultat", "Ibyavuyemo", "Matokeo"),
}
WORDS |= {k: tuple(v) for k, v in json.loads((Path(__file__).parent / "pdf_words.json").read_text("utf-8")).items() if k not in WORDS}
DAYS = {"en": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday", "fr": "lundi mardi mercredi jeudi vendredi samedi dimanche", "rw": "Ku_wa_mbere Ku_wa_kabiri Ku_wa_gatatu Ku_wa_kane Ku_wa_gatanu Ku_wa_gatandatu Ku_cyumweru", "sw": "Jumatatu Jumanne Jumatano Alhamisi Ijumaa Jumamosi Jumapili"}
SHORT = {k: v.split() for k, v in {"en": "Mon Tue Wed Thu Fri Sat Sun", "fr": "Lun Mar Mer Jeu Ven Sam Dim", "rw": "Mbe Kab Gat Kan Gnu Gnd Cyu", "sw": "Jtt Jnn Jtn Alh Iju Jms Jpl"}.items()}
MONTHS = {"en": "January February March April May June July August September October November December", "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre", "rw": "Mutarama Gashyantare Werurwe Mata Gicurasi Kamena Nyakanga Kanama Nzeri Ukwakira Ugushyingo Ukuboza", "sw": "Januari Februari Machi Aprili Mei Juni Julai Agosti Septemba Oktoba Novemba Desemba"}


def say(lang: str, s: str, *args) -> str:
    t = WORDS.get(s)
    s = t[("fr", "rw", "sw").index(lang)] if t and lang != "en" else s
    for i, a in enumerate(args):
        s = s.replace("{%d}" % i, str(a))
    return s


def day(lang: str, d: date | None, weekday: bool = False) -> str:
    if not d:
        return ""
    s = f"{d.day} {MONTHS[lang].split()[d.month - 1]} {d.year}"
    return f"{DAYS[lang].split()[d.weekday()].replace('_', ' ').capitalize()}, {s}" if weekday else s


def style(size=9.5, bold=False, color=INK, **k) -> ParagraphStyle:
    return ParagraphStyle("x", fontName="CimsB" if bold else "Cims", fontSize=size, leading=size * 1.32, textColor=color, **k)


def text(s, st=None) -> Paragraph:
    return Paragraph(escape(str(s or "")).replace("\n", "<br/>"), st or style())


def square(data: bytes | None, side: int = 260) -> bytes | None:
    """A small square photo. The upper part is kept, because the face is there."""
    if not data:
        return None
    try:
        im = Pil.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        return None
    b = io.BytesIO()
    ImageOps.fit(im, (side, side), centering=(0.5, 0.25)).save(b, "JPEG", quality=80)
    return b.getvalue()


def photos(db: Session, ids: list, side: int = 260) -> dict:
    """The profile photos, a few at the same time, because the storage is on another computer."""
    A = m.MediaAsset
    places = {a.id: (a.storage_backend, a.storage_key, a.widths[0]) for i in {x for x in ids if x} if (a := db.get(A, i)) and not a.deleted_at}

    def load(x):
        try:
            return x[0], square(get_storage(x[1][0]).get(f"{x[1][1]}/{x[1][2]}.webp"), side)
        except Exception:
            return x[0], None
    with ThreadPoolExecutor(8) as pool:
        return {k: v for k, v in pool.map(load, places.items()) if v}


def logo_file(db: Session, i) -> bytes | None:
    """The whole logo, without its empty edge."""
    from .images import fit_logo
    a = db.get(m.MediaAsset, i)
    try:
        return fit_logo(get_storage(a.storage_backend).get(f"{a.storage_key}/{a.widths[-1]}.webp"), 320)
    except Exception:
        return None


def picture(data: bytes | None, size: float, lang: str = "en"):
    if data:
        return Image(io.BytesIO(data), size, size)
    return Table([[text(say(lang, "No photo"), style(7, color=MUTED, alignment=TA_CENTER))]], size, size, TableStyle([("BOX", (0, 0), (-1, -1), .5, LINE), ("BACKGROUND", (0, 0), (-1, -1), SOFT), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))


def paper(db: Session, name: str, title: str, sub: str, story: list, lang: str = "en", wide: bool = False, foot: str = "", inline: bool = False) -> Response:
    ident, size = get_group(db, "identity"), landscape(A4) if wide else A4
    navy, gold = HexColor(ident.navy), HexColor(ident.gold)
    a = media_by_id(db, ident.logo_id)
    logo = logo_file(db, a["id"]) if a else None
    printed = say(lang, "Printed on {0}", day(lang, local_now(db).date()))

    def frame(c, doc):
        w, h = size
        c.saveState()
        c.setFillColor(navy)
        c.rect(0, h - 24 * mm, w, 24 * mm, stroke=0, fill=1)
        c.setFillColor(gold)
        c.rect(0, h - 25 * mm, w, 1 * mm, stroke=0, fill=1)
        x = 14 * mm
        if logo:
            from reportlab.lib.utils import ImageReader
            c.drawImage(ImageReader(io.BytesIO(logo)), x - 1 * mm, h - 21 * mm, 18 * mm, 18 * mm, mask="auto", preserveAspectRatio=True)
            x += 20 * mm
        c.setFillColor(white)
        c.setFont("CimsB", 14)
        c.drawString(x, h - 11 * mm, ident.name)
        c.setFillColor(gold)
        c.setFont("Cims", 9)
        c.drawString(x, h - 16.5 * mm, ident.motto)
        c.setFillColor(white)
        c.setFont("CimsB", 11)
        c.drawRightString(w - 14 * mm, h - 11 * mm, title[:70])
        c.setFont("Cims", 9)
        c.drawRightString(w - 14 * mm, h - 16.5 * mm, sub[:90])
        c.setFillColor(MUTED)
        c.setFont("Cims", 7.5)
        c.drawString(14 * mm, 8 * mm, " · ".join(x for x in (printed, foot) if x)[:150])
        c.drawRightString(w - 14 * mm, 8 * mm, say(lang, "Page {0}", doc.page))
        c.restoreState()
    b = io.BytesIO()
    SimpleDocTemplate(b, pagesize=size, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=31 * mm, bottomMargin=15 * mm, title=f"{title} - {ident.name}", author=ident.name, lang=lang).build(story, onFirstPage=frame, onLaterPages=frame)
    return Response(b.getvalue(), media_type="application/pdf", headers={"Content-Disposition": f'{"inline" if inline else "attachment"}; filename="{name}.pdf"', "Cache-Control": "no-store"})


def head(s: str) -> Paragraph:
    return text(s, style(12.5, True, spaceBefore=9, spaceAfter=4))


def grid(rows, widths, header=True, pad=3.5) -> Table:
    t = Table(rows, widths, repeatRows=1 if header else 0)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), .5, LINE), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), pad), ("BOTTOMPADDING", (0, 0), (-1, -1), pad)] + ([("BACKGROUND", (0, 0), (-1, 0), SOFT), ("LINEBELOW", (0, 0), (-1, 0), 1, INK)] if header else [])))
    return t


def member_list(db, people: list[dict], lang: str, sub: str, inline=False) -> Response:
    pics, h = photos(db, [p["photo_id"] for p in people], 160), style(8.5, True)
    rows = [[text(say(lang, x), h) for x in ("Photo", "Name", "Number", "Voice", "Family", "Phone", "Email", "Address")]]
    s = style(8.5)
    for p in people:
        rows.append([picture(pics.get(p["photo_id"]), 13 * mm, lang), text(p["name"], style(9, True)), text(p["number"], s), text(p["voice"], s), text(p["family"], s), text(p["phone"], s), text(p["email"], s), text(p["address"], s)])
    return paper(db, "cims-members", say(lang, "Members of the choir"), sub, [grid(rows, [w * mm for w in (18, 48, 27, 20, 30, 32, 52, 42)])], lang, True, say(lang, "Private information. Keep this paper in a safe place."), inline)


CARD = (("Number", "number"), ("Voice", "voice"), ("Family", "family"), ("Offices", "offices"), ("Phone", "phone"), ("Email", "email"), ("Born on", "born"), ("Joined", "joined"), ("Address", "address"), ("Emergency contact", "emergency"), ("Occupation", "occupation"), ("School or university", "school"), ("Study", "study"), ("Range", "range"))


def member_cards(db, people: list[dict], lang: str, sub: str, inline=False) -> Response:
    pics, story = photos(db, [p["photo_id"] for p in people]), []
    for p in people:
        val = lambda k: day(lang, p[k]) if isinstance(p[k], date) else p[k]  # noqa: E731, B023
        facts = [(say(lang, a), val(b)) for a, b in CARD if p.get(b)]
        cell = lambda x: Paragraph(f'<font size="7.5" color="#52607F">{escape(x[0])}</font><br/>{escape(str(x[1]))}', style(9.5))  # noqa: E731
        pairs = [[cell(facts[i]), cell(facts[i + 1]) if i + 1 < len(facts) else ""] for i in range(0, len(facts), 2)] or [["", ""]]
        inner = Table([[text(p["name"], style(13, True)), ""], *pairs], [66 * mm, 66 * mm], style=TableStyle([("SPAN", (0, 0), (1, 0)), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        story.append(KeepTogether([Table([[picture(pics.get(p["photo_id"]), 38 * mm, lang), inner]], [44 * mm, 136 * mm], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), .7, LINE), ("LINEBEFORE", (0, 0), (0, -1), 2.5, HexColor(get_group(db, "identity").gold)), ("LEFTPADDING", (0, 0), (0, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)])), Spacer(1, 4 * mm)]))
    return paper(db, "cims-member-cards", say(lang, "Members of the choir"), sub, story or [text(say(lang, "Nothing is planned."))], lang, foot=say(lang, "Private information. Keep this paper in a safe place."), inline=inline)


def plan_paper(db, p, by: str, inline=False) -> Response:
    lang, b, tz = p.language, p.body, local_now(db).tzinfo
    del tz
    story = [text(b["intro"], style(10.5))] if b.get("intro") else []
    if b.get("focus"):
        story += [head(say(lang, "Most important")), *(text(f"{i}. {x}", style(10, leftIndent=10, firstLineIndent=-10, spaceAfter=2)) for i, x in enumerate(b["focus"], 1))]
    for d in b["days"]:
        when = date.fromisoformat(d["date"])
        if not d["items"] and p.period == "month":
            continue
        rows = [[text(x["time"], style(9.5, True)), text(x["title"], style(9.5, True)), text(", ".join(y for y in (x.get("place"), x.get("note")) if y), style(9, color=MUTED))] for x in d["items"]] or [[text(""), text(say(lang, "Nothing is planned."), style(9.5, color=MUTED)), text("")]]
        story.append(KeepTogether([head(day(lang, when, True)), grid(rows, [28 * mm, 82 * mm, 72 * mm], header=False)]))
    if not any(d["items"] for d in b["days"]) and p.period == "month":
        story.append(text(say(lang, "Nothing is planned."), style(10, color=MUTED)))
    if b.get("tasks"):
        story += [head(say(lang, "Tasks")), grid([[text("☐" if False else "[  ]"), text(x["title"]), text(day(lang, date.fromisoformat(x["due"])) if x.get("due") else "", style(9, color=MUTED))] for x in b["tasks"]], [12 * mm, 120 * mm, 50 * mm], header=False)]
    if b.get("advice"):
        story += [head(say(lang, "Suggestions")), *(text(f"•  {x}", style(10, leftIndent=10, firstLineIndent=-10, spaceAfter=2)) for x in b["advice"])]
    story += [Spacer(1, 12 * mm), Table([[text(f'{say(lang, "Prepared by")}: {by}', style(9)), text(f'{say(lang, "Approved by")}: ______________________', style(9))]], [91 * mm, 91 * mm])]
    title = say(lang, {"day": "Plan of the day", "week": "Plan of the week", "month": "Plan of the month"}[p.period])
    span = day(lang, p.starts_on) if p.period == "day" else f"{day(lang, p.starts_on)} – {day(lang, p.ends_on)}"
    return paper(db, f"cims-plan-{p.period}-{p.starts_on}", title, span, story, lang, foot=say(lang, "The words were written with the help of AI. The dates come from CIMS.") if p.by_ai else "", inline=inline)


def passport_paper(db, d: dict, lang: str, inline=False) -> Response:
    pic = photos(db, [d["photo_id"]]).get(d["photo_id"])
    facts = [(say(lang, a), d.get(b)) for a, b in (("Number", "number"), ("Voice", "voice"), ("Family", "family"), ("Joined", "joined"), ("Offices", "offices"), ("Attendance", "attendance_text")) if d.get(b)]
    facts = [(a, day(lang, b) if isinstance(b, date) and not isinstance(b, datetime) else b) for a, b in facts]
    top = Table([[picture(pic, 40 * mm, lang), [text(d["name"], style(17, True, spaceAfter=6)), *(Paragraph(f'<font color="#52607F">{escape(a)}:</font> {escape(str(b))}', style(10.5, spaceAfter=2)) for a, b in facts)]]], [48 * mm, 134 * mm], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (0, -1), 0)]))
    story = [top, head(say(lang, "My way with the choir"))]
    rows = [[text(day(lang, x["on"]), style(9, color=MUTED)), text(x["title"], style(9.5, True)), text(x.get("note", ""), style(9))] for x in d["timeline"]]
    story.append(grid(rows, [38 * mm, 78 * mm, 66 * mm], header=False) if rows else text("–"))
    return paper(db, "cims-passport", say(lang, "Development passport"), d["name"], story, lang, inline=inline)
