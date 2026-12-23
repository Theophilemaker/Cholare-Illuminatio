"""Checks and sends uploaded files. The type is decided by the real content, never by the file name."""
import io
import re
import zipfile
from urllib.parse import quote
from uuid import uuid4

from fastapi import HTTPException, Request, Response, UploadFile

from .storage import get_storage

MAX_FILE = 4 * 1024 * 1024  # Vercel accepts requests up to 4.5 MB
OFFICE = {"word/": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"),
          "xl/": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"),
          "ppt/": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", "pptx")}


def sniff_document(d: bytes) -> tuple[str, str] | None:
    if d[:5] == b"%PDF-":
        return "application/pdf", "pdf"
    if d[:3] == b"\xff\xd8\xff":
        return "image/jpeg", "jpg"
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png", "png"
    if d[:4] == b"PK\x03\x04":
        try:
            names = zipfile.ZipFile(io.BytesIO(d)).namelist()
        except zipfile.BadZipFile:
            return None
        if "[Content_Types].xml" in names and not any("vbaproject" in n.lower() for n in names):  # no macros
            return next((v for k, v in OFFICE.items() if any(n.startswith(k) for n in names)), None)
    return None


def store(file: UploadFile, folder: str, sniff, allowed: str) -> dict:
    """Saves the file and returns the values for the file_… columns."""
    data = file.file.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise HTTPException(413, {"field": "file", "message": "This file is larger than 4 MB. Make it smaller, for example by saving it as PDF."})
    kind = sniff(data)
    if not kind:
        raise HTTPException(422, {"field": "file", "message": allowed})
    st, k = get_storage(), f"{folder}/{uuid4().hex}/file.{kind[1]}"
    try:
        st.put(k, data, kind[0])
    except Exception:
        raise HTTPException(502, "The file could not be saved to storage. Please try again.")
    name = re.sub(r"[^\w .()-]", "", (file.filename or "").rsplit(".", 1)[0]).strip()[:150] or "file"
    return {"file_backend": st.name, "file_key": k, "file_mime": kind[0], "file_size": len(data), "file_name": f"{name}.{kind[1]}"}


def discard(backend: str, key: str) -> None:
    if key:
        get_storage(backend).delete_folder(key.rsplit("/", 1)[0])


def send_file(row, request: Request, cache: str = "private, no-store") -> Response:
    data = get_storage(row.file_backend).get(row.file_key) if row.file_key else None
    if data is None:
        raise HTTPException(404, "There is no file here.")
    show = "inline" if row.file_mime.startswith(("audio/", "image/")) or row.file_mime == "application/pdf" else "attachment"
    return Response(data, media_type=row.file_mime, headers={"Cache-Control": cache, "Content-Disposition": f"{show}; filename*=UTF-8''{quote(row.file_name)}"})
