"""Tables as files: CSV, and real Excel files (.xlsx) without an extra library."""
import csv
import io
import re
import zipfile
from contextvars import ContextVar
from datetime import date, datetime
from decimal import Decimal
from xml.sax.saxutils import escape

from fastapi import Response

EXCEL: ContextVar[bool] = ContextVar("excel", default=False)  # set for addresses that end with .xlsx
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def safe(v) -> str:
    """A text that starts like a formula must not run in Excel."""
    v = "" if v is None else str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def csv_file(name: str, head: list[str], rows) -> Response:
    if EXCEL.get():
        return xlsx_file(name, [(name, head, rows)])
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(head)
    w.writerows([[x if isinstance(x, (int, Decimal)) else safe(x) for x in r] for r in rows])
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{name}.csv"', "Cache-Control": "no-store"})


def column(n: int) -> str:
    s = ""
    while n >= 0:
        s, n = chr(65 + n % 26) + s, n // 26 - 1
    return s


def cell(ref: str, v, style: int = 0) -> str:
    """Texts are stored as texts, so nothing can run as a formula."""
    if v is None or v == "":
        return ""
    if isinstance(v, bool):
        v = "yes" if v else "no"
    if isinstance(v, datetime):
        v = v.replace(tzinfo=None)
        return f'<c r="{ref}" s="3"><v>{(v - datetime(1899, 12, 30)).total_seconds() / 86400:.6f}</v></c>'
    if isinstance(v, date):
        return f'<c r="{ref}" s="2"><v>{(v - date(1899, 12, 30)).days}</v></c>'
    if isinstance(v, (int, float, Decimal)):
        return f'<c r="{ref}" s="{4 if isinstance(v, Decimal) else 0}"><v>{v}</v></c>'
    t = escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(v))[:32000])
    return f'<c r="{ref}" t="inlineStr" s="{style}"><is><t xml:space="preserve">{t}</t></is></c>'


def xlsx_bytes(sheets: list[tuple[str, list[str], list]], photos: list[bytes | None] | None = None) -> bytes:
    """`photos`: one JPEG for each row of the first sheet. The pictures stand in its first column."""
    X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    M = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    P = "http://schemas.openxmlformats.org/package/2006"
    buf, names = io.BytesIO(), []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i, (title, head, rows) in enumerate(sheets, 1):
            rows = [list(r) for r in rows]
            n = re.sub(r"[\[\]:*?/\\']", " ", title)[:28].strip() or f"Sheet {i}"
            names.append(n if n not in names else f"{n} {i}")
            wide = [min(60, max([len(str(h))] + [len(str(r[c])) if c < len(r) and r[c] is not None else 0 for r in rows[:300]]) + 3) for c, h in enumerate(head)]
            pics = photos if photos and i == 1 else None
            if pics:
                wide[0] = 13
            tall = lambda y: ' ht="66" customHeight="1"' if pics and y > 1 else ""  # noqa: E731, B023
            body = "".join(f'<row r="{y}"{tall(y)}>' + "".join(cell(f"{column(c)}{y}", v, 1 if y == 1 else 0) for c, v in enumerate(r)) + "</row>" for y, r in enumerate([head, *rows], 1))
            last = f"{column(max(len(head) - 1, 0))}{len(rows) + 1}"
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'{X}<worksheet xmlns="{M}"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
                       f'<cols>{"".join(f"<col min=\"{c}\" max=\"{c}\" width=\"{w}\" customWidth=\"1\"/>" for c, w in enumerate(wide, 1))}</cols><sheetData>{body}</sheetData><autoFilter ref="A1:{last}"/>{'<drawing r:id="rId1"/>' if pics else ""}</worksheet>'.replace("<worksheet xmlns", f'<worksheet xmlns:r="{R}" xmlns', 1))
            if pics:
                add_photos(z, pics, X, R, P)
        z.writestr("xl/styles.xml", f'{X}<styleSheet xmlns="{M}"><numFmts count="2"><numFmt numFmtId="164" formatCode="yyyy\\-mm\\-dd"/><numFmt numFmtId="165" formatCode="yyyy\\-mm\\-dd\\ hh:mm"/></numFmts>'
                   '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Calibri"/></font></fonts>'
                   '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF071C46"/></patternFill></fill></fills>'
                   '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="5"><xf xfId="0"/><xf fontId="1" fillId="2" applyFont="1" applyFill="1" xfId="0"/>'
                   '<xf numFmtId="164" applyNumberFormat="1" xfId="0"/><xf numFmtId="165" applyNumberFormat="1" xfId="0"/><xf numFmtId="4" applyNumberFormat="1" xfId="0"/></cellXfs></styleSheet>')
        z.writestr("xl/workbook.xml", f'{X}<workbook xmlns="{M}" xmlns:r="{R}"><sheets>{"".join(f"<sheet name=\"{escape(n)}\" sheetId=\"{i}\" r:id=\"rId{i}\"/>" for i, n in enumerate(names, 1))}</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f'{X}<Relationships xmlns="{P}/relationships">{"".join(f"<Relationship Id=\"rId{i}\" Type=\"{R}/worksheet\" Target=\"worksheets/sheet{i}.xml\"/>" for i in range(1, len(names) + 1))}<Relationship Id="rId99" Type="{R}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("_rels/.rels", f'{X}<Relationships xmlns="{P}/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("[Content_Types].xml", f'{X}<Types xmlns="{P}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   + ('<Default Extension="jpg" ContentType="image/jpeg"/><Override PartName="/xl/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>' if photos else "") +
                   f'<Override PartName="/xl/workbook.xml" ContentType="{XLSX}.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1, len(names) + 1)) + "</Types>")
    return buf.getvalue()


def add_photos(z: zipfile.ZipFile, pics: list[bytes | None], X: str, R: str, P: str) -> None:
    D, G = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing", "http://schemas.openxmlformats.org/drawingml/2006/main"
    parts, rels, side, gap = [], [], 762000, 38100  # 80 pixels
    for n, data in enumerate(pics, 1):
        if not data:
            continue
        z.writestr(f"xl/media/photo{n}.jpg", data)
        rels.append(f'<Relationship Id="rId{n}" Type="{R}/image" Target="../media/photo{n}.jpg"/>')
        parts.append(f'<xdr:oneCellAnchor><xdr:from><xdr:col>0</xdr:col><xdr:colOff>{gap}</xdr:colOff><xdr:row>{n}</xdr:row><xdr:rowOff>{gap}</xdr:rowOff></xdr:from><xdr:ext cx="{side}" cy="{side}"/><xdr:pic><xdr:nvPicPr><xdr:cNvPr id="{n + 1}" name="Photo {n}"/><xdr:cNvPicPr><a:picLocks noChangeAspect="1"/></xdr:cNvPicPr></xdr:nvPicPr>'
                     f'<xdr:blipFill><a:blip r:embed="rId{n}"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill><xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{side}" cy="{side}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic><xdr:clientData/></xdr:oneCellAnchor>')
    z.writestr("xl/drawings/drawing1.xml", f'{X}<xdr:wsDr xmlns:xdr="{D}" xmlns:a="{G}" xmlns:r="{R}">{"".join(parts)}</xdr:wsDr>')
    z.writestr("xl/drawings/_rels/drawing1.xml.rels", f'{X}<Relationships xmlns="{P}/relationships">{"".join(rels)}</Relationships>')
    z.writestr("xl/worksheets/_rels/sheet1.xml.rels", f'{X}<Relationships xmlns="{P}/relationships"><Relationship Id="rId1" Type="{R}/drawing" Target="../drawings/drawing1.xml"/></Relationships>')


def xlsx_file(name: str, sheets, photos=None) -> Response:
    return Response(xlsx_bytes(sheets, photos), media_type=XLSX, headers={"Content-Disposition": f'attachment; filename="{name}.xlsx"', "Cache-Control": "no-store"})
