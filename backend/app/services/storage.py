"""Photo and video uploads to Cloudinary."""
import io
import os
import secrets
from urllib.parse import parse_qsl, unquote, urlsplit

# The library reads CLOUDINARY_URL by itself on import and stops the whole website when it is mistyped.
# Hide it for that moment: configure() below passes on the checked value.
_unchecked = os.environ.pop("CLOUDINARY_URL", None)
import cloudinary  # noqa: E402
import cloudinary.uploader  # noqa: E402

if _unchecked is not None:
    os.environ["CLOUDINARY_URL"] = _unchecked

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.images import video_poster
from app.services.text import slugify

log = get_logger("storage")
MB = 1024 * 1024
MAX_IMAGE = 10 * MB
MAX_VIDEO = 100 * MB
FOLDER = "meksmediatech"


def configure() -> bool:
    url = get_settings().cloudinary_url
    if not url:
        log.warning("CLOUDINARY_URL is not set. Uploads are off")
        return False
    parts = urlsplit(url)
    cloudinary.config(
        cloud_name=parts.hostname and url.split("@", 1)[1].split("?", 1)[0].strip("/"),
        api_key=unquote(parts.username or ""),
        api_secret=unquote(parts.password or ""),
        secure=True,
        **dict(parse_qsl(parts.query)),
    )
    return True


def _is_image(head: bytes, data: bytes) -> bool:
    if head[4:8] == b"ftyp" and head[8:12] in (b"heic", b"heix", b"mif1", b"msf1", b"avif"):
        return True
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
            return image.format in ("JPEG", "PNG", "WEBP", "GIF")
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        return False


def _is_video(head: bytes) -> bool:
    return (head[4:8] == b"ftyp" and head[8:12] not in (b"heic", b"heix", b"mif1", b"msf1", b"avif")) or head[
        :4
    ] == b"\x1aE\xdf\xa3"


async def upload(file: UploadFile, title: str, allow: tuple[str, ...], max_image: int = MAX_IMAGE,
                 max_video: int = MAX_VIDEO, folder: str = "") -> dict:
    """Check the real file type and size, store it and return its address and dimensions."""
    if not get_settings().cloudinary_url:
        raise HTTPException(503, "Uploads are not set up on this server yet. Add CLOUDINARY_URL")
    size = file.size or 0
    head = await file.read(16)
    await file.seek(0)
    kind = "video" if _is_video(head) else "image"
    limit = max_video if kind == "video" else max_image
    if size > limit:
        raise HTTPException(413, f"This {kind} is {size / MB:.1f} MB. The limit is {limit // MB} MB")
    if kind == "image":
        data = await file.read()
        await file.seek(0)
        if not _is_image(head, data):
            raise HTTPException(415, "Choose a JPG, PNG, WebP or HEIC photo, or an MP4, MOV or WebM video")
    if kind not in allow:
        raise HTTPException(415, f"Choose a {allow[0]} file")

    # Descriptive file names help photos and videos appear in image and video search.
    public_id = f"{slugify(title, 'installation')}-meks-media-tech-{secrets.token_hex(3)}"
    options = {
        "public_id": public_id,
        "folder": f"{FOLDER}/{folder}".rstrip("/"),
        "resource_type": kind,
        "overwrite": False,
        "context": {"caption": title, "alt": title},
    }
    try:
        send = cloudinary.uploader.upload_large if kind == "video" else cloudinary.uploader.upload
        result = await run_in_threadpool(send, file.file, **options)
    except Exception as exc:
        log.error("Upload failed: %s", exc)
        raise HTTPException(502, "The file could not be stored. Please try again") from exc
    url = result["secure_url"]
    return {
        "type": kind,
        "url": url,
        "public_id": result["public_id"],
        "width": result.get("width"),
        "height": result.get("height"),
        "duration": result.get("duration"),
        "bytes": result.get("bytes"),
        "format": result.get("format"),
        "thumbnail": video_poster(url) if kind == "video" else url,
    }


async def remove(public_id: str | None, kind: str) -> None:
    if not public_id or not get_settings().cloudinary_url:
        return
    try:
        await run_in_threadpool(cloudinary.uploader.destroy, public_id, resource_type=kind, invalidate=True)
    except Exception as exc:
        log.error("Stored file %s could not be removed: %s", public_id, exc)
