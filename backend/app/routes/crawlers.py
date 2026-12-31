"""robots.txt, sitemaps, IndexNow key, web manifest and health checks."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse, Response

from app.core.database import get_client, utcnow
from app.core.templating import base_url
from app.services import brand, content, sitemap

router = APIRouter(include_in_schema=False)
GET = ["GET", "HEAD"]
AI_CRAWLERS = ("GPTBot", "ClaudeBot", "CCBot", "Google-Extended", "Applebot-Extended", "Bytespider")


def _xml(body: str) -> Response:
    return Response(body, media_type="application/xml", headers={"Cache-Control": "public, max-age=600"})


@router.api_route("/robots.txt", methods=GET)
async def robots(request: Request):
    private = ["Disallow: /dashboard", "Disallow: /login", "Disallow: /api/"]
    # Private quotation links are not named here. They answer with a noindex header instead.
    lines = ["User-agent: *", *private, "Allow: /", ""]
    if not (await content.site_settings())["seo"]["allow_ai_crawlers"]:
        for bot in AI_CRAWLERS:
            lines += [f"User-agent: {bot}", "Disallow: /", ""]
    lines.append(f"Sitemap: {base_url(request)}/sitemap.xml")
    return PlainTextResponse("\n".join(lines) + "\n", headers={"Cache-Control": "public, max-age=600"})


@router.api_route("/sitemap.xml", methods=GET)
async def sitemap_index(request: Request):
    return _xml(await sitemap.index_xml(base_url(request)))


@router.api_route("/sitemap-pages.xml", methods=GET)
async def sitemap_pages(request: Request):
    return _xml(await sitemap.pages_xml(base_url(request)))


@router.api_route("/sitemap-images.xml", methods=GET)
async def sitemap_images(request: Request):
    return _xml(await sitemap.media_xml(base_url(request), "image"))


@router.api_route("/sitemap-videos.xml", methods=GET)
async def sitemap_videos(request: Request):
    return _xml(await sitemap.media_xml(base_url(request), "video"))


@router.api_route("/BingSiteAuth.xml", methods=GET)
async def bing_file():
    code = (await content.site_settings())["seo"]["bing_verification"]
    if not code.isalnum():
        raise HTTPException(404)
    return _xml(f'<?xml version="1.0"?>\n<users>\n\t<user>{code}</user>\n</users>\n')


@router.api_route("/site.webmanifest", methods=GET)
async def manifest():
    company = (await content.site_settings())["company"]
    icons = [{"src": brand.active().icon_url(s), "sizes": f"{s}x{s}", "type": "image/png"} for s in (192, 512)]
    return JSONResponse(
        {"name": company["name"], "short_name": company["short_name"] or company["name"], "start_url": "/",
         "display": "browser", "background_color": "#000000", "theme_color": "#000000", "icons": icons},
        media_type="application/manifest+json",
    )


@router.api_route("/ping", methods=GET)
async def ping(platform: str = "unknown"):
    return {"status": "ok", "platform": platform[:60], "timestamp": utcnow().isoformat()}


@router.api_route("/api/health", methods=GET)
async def health():
    try:
        await get_client().admin.command("ping")
    except Exception:
        return JSONResponse({"status": "unavailable", "database": "disconnected"}, status_code=503)
    return {"status": "healthy", "database": "connected"}


@router.api_route("/{name}.txt", methods=GET)
async def indexnow_key(name: str):
    key = (await content.site_settings())["indexnow"]["key"]
    if name != key:
        raise HTTPException(404)
    return PlainTextResponse(key)
