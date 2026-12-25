"""Checks an upload by its real content, strips metadata, and makes WebP sizes."""
import io
import warnings

from fastapi import HTTPException
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError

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


def fit_logo(data: bytes, side: int = 480) -> bytes:
    """Cuts the empty edge off, so that the logo fills its space. A round badge keeps its round shape and loses its white corners."""
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    im.thumbnail((900, 900), Image.LANCZOS)
    alpha = im.getchannel("A")
    ends = [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]
    corners = [im.getpixel(p) for p in ends]
    white = all(c[3] > 250 and min(c[:3]) > 225 for c in corners)
    if white:
        flat = im.convert("RGB")
        for p in ends:
            if flat.getpixel(p) != (255, 0, 255):
                ImageDraw.floodfill(flat, p, (255, 0, 255), thresh=60)
        mark = Image.new("RGB", im.size, (255, 0, 255))
        shape = ImageChops.difference(flat, mark).convert("L").point(lambda v: 255 if v else 0).filter(ImageFilter.MedianFilter(3))
    else:
        shape = alpha.point(lambda v: 255 if v > 24 else 0)
    box = shape.getbbox()
    if not box or min(box[2] - box[0], box[3] - box[1]) < 8:
        box = (0, 0, *im.size)
    im, shape = im.crop(box), shape.crop(box)
    w, h = im.size
    filled = shape.histogram()[255] / (w * h)
    if white and abs(w - h) <= .05 * max(w, h) and .74 < filled < .83:  # a round badge
        big = Image.new("L", (w * 4, h * 4), 0)
        ImageDraw.Draw(big).ellipse((5, 5, w * 4 - 6, h * 4 - 6), fill=255)
        im.putalpha(big.resize((w, h), Image.LANCZOS))
    elif white and filled < .97 or not white and filled < .7 and _dark(im):  # letters: they stay readable on a dark page
        edge = round(.06 * max(w, h))
        plate = Image.new("RGBA", (w + 2 * edge, h + 2 * edge), (255, 255, 255, 255))
        plate.alpha_composite(im, (edge, edge))
        round_ = Image.new("L", plate.size, 0)
        ImageDraw.Draw(round_).rounded_rectangle((0, 0, plate.width - 1, plate.height - 1), edge * 2, fill=255)
        plate.putalpha(round_)
        im = plate
    im.thumbnail((side * 2, side), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def _dark(im: Image.Image) -> bool:
    return ImageStat.Stat(im.convert("L"), im.getchannel("A").point(lambda v: 255 if v > 128 else 0)).mean[0] < 110
