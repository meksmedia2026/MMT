"""Public page list and sitemap XML with image and video entries."""
from xml.sax.saxutils import escape

from app.core.database import get_db
from app.services import content
from app.services.seo import absolute, media_description

# Pages whose content also depends on these collections
STATIC_PAGES = {
    "home": "/", "about": "/about", "services": "/services", "gallery": "/gallery", "testimonials": "/testimonials",
    "submit-testimonials": "/submit-testimonials", "faqs": "/faqs", "request-quote": "/request-quote",
    "contact": "/contact", "privacy": "/privacy",
}
NAMESPACES = (
    'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
    'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" '
    'xmlns:video="http://www.google.com/schemas/sitemap-video/1.1"'
)


async def all_paths() -> list[str]:
    return [
        *STATIC_PAGES.values(),
        *(f"/services/{s['slug']}" for s in await content.services()),
        *(f"/gallery/{m['slug']}" for m in await content.media()),
    ]


def _entry(base: str, path: str, modified: str, extra: str = "") -> str:
    lastmod = f"<lastmod>{escape(modified)}</lastmod>" if modified else ""
    return f"<url><loc>{escape(base + path)}</loc>{lastmod}{extra}</url>"


def _image(base: str, url: str) -> str:
    return f"<image:image><image:loc>{escape(absolute(base, url))}</image:loc></image:image>" if url else ""


def _video(item: dict) -> str:
    duration = item.get("duration")
    seconds = f"<video:duration>{max(1, min(28800, round(duration)))}</video:duration>" if duration else ""
    return (
        "<video:video>"
        f"<video:thumbnail_loc>{escape(item['thumbnail'])}</video:thumbnail_loc>"
        f"<video:title>{escape(item['title'][:100])}</video:title>"
        f"<video:description>{escape(media_description(item)[:2048])}</video:description>"
        f"<video:content_loc>{escape(item['url'])}</video:content_loc>"
        f"{seconds}<video:publication_date>{escape(item['created_at'])}</video:publication_date>"
        "<video:family_friendly>yes</video:family_friendly></video:video>"
    )


async def pages_xml(base: str) -> str:
    rows = {row["_id"]: row["updated_at"].isoformat() async for row in get_db().pages.find({}, {"updated_at": 1})}
    home, about = await content.page_fields("home"), await content.page_fields("about")
    images = {"home": home["hero_image"], "about": about["image"]}
    urls = [_entry(base, path, rows.get(key, ""), _image(base, images.get(key, ""))) for key, path in STATIC_PAGES.items()]
    media = await content.media()
    for service in await content.services():
        photos = [service["cover_url"], *(m["url"] for m in media if m["type"] == "image" and m["service_id"] == service["id"])]
        urls.append(_entry(base, f"/services/{service['slug']}", service["updated_at"], "".join(_image(base, p) for p in photos)))
    return _document(urls)


async def media_xml(base: str, kind: str) -> str:
    return _document(
        [
            _entry(base, f"/gallery/{m['slug']}", m["updated_at"], _video(m) if kind == "video" else _image(base, m["url"]))
            for m in await content.media()
            if m["type"] == kind
        ]
    )


def _document(urls: list[str]) -> str:
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset {NAMESPACES}>\n' + "\n".join(urls) + "\n</urlset>\n"


async def index_xml(base: str) -> str:
    media = await content.media()
    names = ["sitemap-pages.xml"]
    if any(m["type"] == "image" for m in media):
        names.append("sitemap-images.xml")
    if any(m["type"] == "video" for m in media):
        names.append("sitemap-videos.xml")
    rows = "\n".join(f"<sitemap><loc>{escape(base)}/{n}</loc></sitemap>" for n in names)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{rows}\n</sitemapindex>\n"
    )
