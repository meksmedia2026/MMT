"""Responsive image addresses for bundled files and Cloudinary uploads."""
import re

WIDTHS = (480, 960, 1536)
_BUNDLED = re.compile(r"^(/static/images/.+)-(\d+)\.webp$")


def is_cloudinary(url: str) -> bool:
    return "/image/upload/" in url or "/video/upload/" in url


def resize(url: str, width: int, height: int | None = None, fmt: str = "auto") -> str:
    if "/image/upload/" in url:
        crop = f"c_fill,g_auto,h_{height}" if height else "c_limit"
        return url.replace("/image/upload/", f"/image/upload/f_{fmt},q_auto,{crop},w_{width}/", 1)
    match = _BUNDLED.match(url)
    if match:
        best = next((w for w in WIDTHS if w >= width), WIDTHS[-1])
        return f"{match[1]}-{best}.webp"
    return url


def srcset(url: str) -> str:
    if not url or not ("/image/upload/" in url or _BUNDLED.match(url)):
        return ""
    return ", ".join(f"{resize(url, w)} {w}w" for w in WIDTHS)


def video_poster(video_url: str, width: int = 1280, height: int = 720) -> str:
    """A still from the video, produced by Cloudinary."""
    base = video_url.rsplit(".", 1)[0]
    return base.replace("/video/upload/", f"/video/upload/so_1,c_fill,q_auto,w_{width},h_{height}/", 1) + ".jpg"
