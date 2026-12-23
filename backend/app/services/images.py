"""Checks an upload by its real content, strips metadata, and makes WebP sizes."""
import io
import warnings

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 4 * 1024 * 1024  # Vercel functions reject request bodies above about 4.5 MB
MAX_SIDE = 8000
WIDTHS = (320, 640, 1024, 1600, 2200)
FORMATS = {"JPEG": ("image/jpeg", "jpg"), "PNG": ("image/png", "png"), "WEBP": ("image/webp", "webp")}


def process(data: bytes) -> dict:
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "This picture is larger than 4 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            img = Image.open(io.BytesIO(data), formats=list(FORMATS))
            fmt = img.format
            if max(img.size) > MAX_SIDE:
                raise HTTPException(422, f"This picture is too large. The longest side can be {MAX_SIDE} pixels.")
            img.load()
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise HTTPException(422, "Upload a JPG, PNG or WebP picture.")
    img = ImageOps.exif_transpose(img)
    img = img.convert("RGBA" if img.has_transparency_data else "RGB")
    files: dict[str, tuple[bytes, str]] = {}
    mime, ext = FORMATS[fmt]
    # The original is re-encoded: that removes GPS data and anything hidden behind the image.
    buf = io.BytesIO()
    img.save(buf, fmt, **({"quality": 92} if fmt != "PNG" else {}))
    files[f"original.{ext}"] = (buf.getvalue(), mime)
    widths = [w for w in WIDTHS if w < img.width] + [min(img.width, WIDTHS[-1])]
    widths = sorted(set(widths))
    for w in widths:
        r = img if w == img.width else img.resize((w, max(1, round(img.height * w / img.width))), Image.LANCZOS)
        buf = io.BytesIO()
        r.save(buf, "WEBP", quality=82, method=4)
        files[f"{w}.webp"] = (buf.getvalue(), "image/webp")
    return {"files": files, "mime": mime, "width": img.width, "height": img.height, "widths": widths}
