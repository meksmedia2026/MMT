"""The logo and everything made from it.

There is one source: the logo uploaded in Company settings or, without one, static/brand/logo.png.
Page headers, icons, the share picture, the letterhead and emails are all drawn from that source,
so replacing it once changes them everywhere.
"""
import asyncio
import hashlib
import io
import time
from dataclasses import dataclass, field

import httpx
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, UnidentifiedImageError

from app.core.config import STATIC_DIR
from app.core.logging import get_logger
from app.services.images import resize

log = get_logger("brand")
LOGO_FILE = STATIC_DIR / "brand" / "logo.png"
ICON_FILE = STATIC_DIR / "brand" / "icon.png"
TEMPORARY_LOGO = STATIC_DIR / "images" / "temporary-logo.png"
SHARE_BACKGROUND = STATIC_DIR / "images" / "share-background.jpg"
FONTS = STATIC_DIR / "fonts"

LOGO = "meks-media-tech-logo.png"
LOGO_ON_DARK = "meks-media-tech-logo-on-dark.png"
SHARE = "meks-media-tech-share.jpg"
ICON_SIZES = (48, 180, 192, 512)
RETRY_SECONDS = 60
READ_ERRORS = (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError)


def _open(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    image.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
    box = image.getchannel("A").getbbox()
    return image.crop(box) if box else image


def _share_of(mask: Image.Image) -> float:
    return mask.histogram()[255] / (mask.width * mask.height)


def _outline_share(image: Image.Image, test) -> float:
    """How much of the logo's outline, where it meets the page behind it, passes a brightness test."""
    solid = image.getchannel("A").point(lambda a: 255 if a > 128 else 0)
    padded = Image.new("L", (solid.width + 4, solid.height + 4), 0)
    padded.paste(solid, (2, 2))
    outline = ImageChops.subtract(padded, padded.filter(ImageFilter.MinFilter(3))).crop(
        (2, 2, solid.width + 2, solid.height + 2)
    )
    total = outline.histogram()[255]
    passing = ImageChops.multiply(outline, image.convert("L").point(lambda v: 255 if test(v) else 0))
    return passing.histogram()[255] / total if total else 0


def _is_see_through(image: Image.Image) -> bool:
    return _share_of(image.getchannel("A").point(lambda a: 255 if a < 128 else 0)) > 0.1


def _on_plate(image: Image.Image, colour: str) -> Image.Image:
    pad = max(6, round(image.height * 0.16))
    plate = Image.new("RGBA", (image.width + 2 * pad, image.height + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle((0, 0, plate.width - 1, plate.height - 1), pad, fill=colour)
    plate.alpha_composite(image, (pad, pad))
    return plate


def _fit(image: Image.Image, width: int, height: int) -> Image.Image:
    scale = min(width / image.width, height / image.height)
    return image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.Resampling.LANCZOS)


def _encode(image: Image.Image, fmt: str = "PNG", **options) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, fmt, **options)
    return buffer.getvalue()


@dataclass
class Brand:
    logo: Image.Image
    icon: Image.Image | None = None
    name: str = "Meks Media Tech"
    tagline: str = ""
    temporary: bool = False
    version: str = ""
    _made: dict[str, bytes] = field(default_factory=dict)

    def __post_init__(self):
        clear = _is_see_through(self.logo)
        # A dark logo would vanish on the black header and a white one on paper, so those get a plate.
        self.on_dark = _on_plate(self.logo, "#ffffff") if clear and _outline_share(self.logo, lambda v: v < 60) > 0.3 else self.logo
        self.on_light = _on_plate(self.logo, "#000000") if clear and _outline_share(self.logo, lambda v: v > 215) > 0.3 else self.logo

    @property
    def wide(self) -> bool:
        """A wide logo already carries the name. A square one is shown with the name beside it."""
        return self.logo.width / self.logo.height >= 1.75

    def url(self, name: str) -> str:
        return f"/brand/{name}?v={self.version}"

    @property
    def logo_url(self) -> str:
        return self.url(LOGO)

    @property
    def dark_url(self) -> str:
        return self.url(LOGO_ON_DARK)

    @property
    def share_url(self) -> str:
        return self.url(SHARE)

    def icon_url(self, size: int) -> str:
        return self.url(f"icon-{size}.png")

    @property
    def dark_size(self) -> tuple[int, int]:
        """Header size: 40 pixels high when square, 44 when wide, never wider than 200."""
        return _box(self.on_dark, 200, 44 if self.wide else 40)

    def summary(self) -> dict:
        return {"logo": self.logo_url, "logoOnDark": self.dark_url, "icon": self.icon_url(192), "wide": self.wide,
                "temporary": self.temporary, "name": self.name}

    def file(self, name: str) -> bytes | None:
        if name not in self._made:
            data = self._make(name)
            if data is None:
                return None
            self._made[name] = data
        return self._made[name]

    def _make(self, name: str) -> bytes | None:
        if name == LOGO:
            return _encode(_fit(self.on_light, 1200, 400))
        if name == LOGO_ON_DARK:
            return _encode(_fit(self.on_dark, 600, 160))
        if name == SHARE:
            return _encode(self._share(), "JPEG", quality=86)
        if name == "favicon.ico":
            return _encode_ico(self._square(48))
        for size in ICON_SIZES:
            if name == f"icon-{size}.png":
                return _encode(self._square(size, rounded=size != 180))
        return None

    def _square(self, size: int, rounded: bool = True) -> Image.Image:
        source = self.icon or self.logo
        big = size * 2
        fills = 0.85 <= source.width / source.height <= 1.18 and not _is_see_through(source)
        dark = not fills and _outline_share(source, lambda v: v < 60) > 0.3
        colour = "#ffffff" if dark else "#000000"
        square = Image.new("RGBA", (big, big), (0, 0, 0, 0) if rounded else colour)
        if fills:
            inner = _fit(source, big, big)
        else:
            if rounded:
                ImageDraw.Draw(square).rounded_rectangle((0, 0, big - 1, big - 1), big // 5, fill=colour)
            inner = _fit(source, round(big * 0.8), round(big * 0.8))
        square.alpha_composite(inner, ((big - inner.width) // 2, (big - inner.height) // 2))
        return square.resize((size, size), Image.Resampling.LANCZOS)

    def _share(self) -> Image.Image:
        picture = Image.open(SHARE_BACKGROUND).convert("RGBA")
        draw = ImageDraw.Draw(picture)
        title = ImageFont.truetype(FONTS / "archivo-Display.ttf", 74)
        text = ImageFont.truetype(FONTS / "archivo-Regular.ttf", 30)
        logo = _fit(self.on_dark, 460, 130) if self.wide else _fit(self.on_dark, 84, 84)
        names = _lines(draw, self.name, title, 600)[:3]
        words = _lines(draw, self.tagline, text, 600)[:3]
        top = 558 - 41 * len(words) - (24 if words else 0) - 74 * len(names) - 34 - logo.height
        picture.alpha_composite(logo, (72, max(40, top)))
        y = max(40, top) + logo.height + 34
        for line in names:
            draw.text((72, y), line, font=title, fill="#ffffff")
            y += 74
        y += 24
        for line in words:
            draw.text((72, y), line, font=text, fill="#e9c787")
            y += 41
        return picture.convert("RGB")


def _box(image: Image.Image, width: int, height: int) -> tuple[int, int]:
    scale = min(width / image.width, height / image.height)
    return round(image.width * scale), round(image.height * scale)


def _encode_ico(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, "ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    return buffer.getvalue()


def _lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines: list[str] = []
    for word in text.split():
        joined = f"{lines[-1]} {word}" if lines else word
        if lines and draw.textlength(joined, font=font) <= width:
            lines[-1] = joined
        else:
            lines.append(word)
    return lines


async def _fetch(url: str) -> bytes:
    source = resize(url, 1200, fmt="png")
    if source.startswith("/static/"):
        return (STATIC_DIR / source.removeprefix("/static/")).read_bytes()
    async with httpx.AsyncClient(timeout=8, follow_redirects=True) as client:
        response = await client.get(source)
        response.raise_for_status()
        return response.content


def _from_files() -> tuple[Image.Image, bytes, bool]:
    """The logo file, or the temporary logo when the file is missing or is not a picture."""
    temporary = TEMPORARY_LOGO.read_bytes()
    try:
        data = LOGO_FILE.read_bytes()
        return _open(data), data, data == temporary
    except READ_ERRORS as exc:
        log.warning("static/brand/logo.png cannot be used (%s). Showing the temporary logo", type(exc).__name__)
        return _open(temporary), temporary, True


def _changed(path) -> int:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0


async def _build(company: dict) -> tuple[Brand, bool]:
    complete, data = True, b""
    logo = icon = None
    temporary = False
    if company.get("logo_url"):
        try:
            data = await _fetch(company["logo_url"])
            logo = _open(data)
        except (httpx.HTTPError, *READ_ERRORS) as exc:
            log.warning("The uploaded logo could not be read: %s", type(exc).__name__)
            complete, logo = False, None
    if logo is None:
        logo, data, temporary = _from_files()
    icon_data = b""
    try:
        if company.get("icon_url"):
            icon_data = await _fetch(company["icon_url"])
        elif ICON_FILE.exists():
            icon_data = ICON_FILE.read_bytes()
        icon = _open(icon_data) if icon_data else None
    except (httpx.HTTPError, *READ_ERRORS) as exc:
        log.warning("The square icon could not be read: %s", type(exc).__name__)
        complete, icon_data = False, b""
    name, tagline = company.get("name") or "Meks Media Tech", company.get("tagline") or ""
    version = hashlib.sha256(b"|".join((data, icon_data, name.encode(), tagline.encode()))).hexdigest()[:10]
    return Brand(logo, icon, name, tagline, temporary, version), complete


_lock = asyncio.Lock()
_active: Brand | None = None
_source: tuple = ()
_retry_at = 0.0


async def refresh(company: dict) -> Brand:
    """Rebuild the brand only when its source changed. An unreachable upload is tried again every minute."""
    global _active, _source, _retry_at
    source = (*(company.get(k) for k in ("logo_url", "icon_url", "name", "tagline")), _changed(LOGO_FILE), _changed(ICON_FILE))

    def current() -> bool:
        return _active is not None and source == _source and (not _retry_at or time.monotonic() < _retry_at)

    if current():
        return _active
    async with _lock:
        if not current():
            brand, complete = await _build(company)
            _active, _source = brand, source
            _retry_at = 0.0 if complete else time.monotonic() + RETRY_SECONDS
    return _active


def active() -> Brand:
    """The brand last loaded. Reading the site settings always refreshes it first."""
    global _active
    if _active is None:
        logo, data, temporary = _from_files()
        _active = Brand(logo, temporary=temporary, version=hashlib.sha256(data).hexdigest()[:10])
    return _active
