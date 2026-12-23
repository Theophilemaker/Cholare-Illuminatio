"""CSV files that open correctly in Excel."""
import csv
import io

from fastapi import Response


def safe(v) -> str:
    """A text that starts like a formula must not run in Excel."""
    v = "" if v is None else str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def csv_file(name: str, head: list[str], rows) -> Response:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(head)
    w.writerows([[safe(x) for x in r] for r in rows])
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{name}.csv"', "Cache-Control": "no-store"})
