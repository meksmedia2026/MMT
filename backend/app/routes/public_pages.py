"""Visitor pages, rendered on the server so search engines receive the full content."""
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import RedirectResponse

from app.core.database import get_db
from app.core.templating import base_url, render
from app.data.nigeria import QUOTE_EXTRAS, STATES
from app.services import content, seo
from app.services.text import excerpt

router = APIRouter(include_in_schema=False)
PER_PAGE = 24


def _meta(base: str, path: str, page: dict, company: dict, trail: list[tuple[str, str]] | None = None,
          kind: str = "WebPage", image: str = "", keywords: list[str] | None = None) -> seo.PageMeta:
    meta = seo.PageMeta(
        title=page["seo_title"] or f"{page.get('title') or company['name']} | {company['name']}",
        description=page["seo_description"] or excerpt(page.get("intro", "")) or company["description"],
        canonical=f"{base}{path}",
        image=seo.share_image(base, image, company),
        image_alt=company["name"],
        keywords=keywords or [],
    )
    meta.schema.append(seo.web_page(base, path, meta, kind, page.get("updated_at", "")))
    if trail:
        meta.schema.append(seo.breadcrumbs(base, trail))
    return meta


async def _context(request: Request, key: str):
    settings = await content.site_settings()
    return base_url(request), settings["company"], settings["seo"], await content.page_fields(key)


@router.api_route("/", methods=["GET", "HEAD"])
async def home(request: Request):
    base, company, seo_settings, page = await _context(request, "home")
    services, faqs, media, reviews = (
        await content.services(), await content.faqs(), await content.media(), await content.testimonials(),
    )
    general = [f for f in faqs if not f["service_id"]][:6]
    meta = _meta(base, "/", page, company, keywords=seo_settings["keywords"])
    meta.preload_image = page["hero_image"]
    meta.schema += [seo.website(base, company), seo.organization(base, company, services)]
    if general:
        meta.schema.append(seo.faq_schema(general))
    return await render(
        request, "pages/home.html", meta, page=page, services=services, faqs=general,
        photos=[m for m in media if m["type"] == "image"][:6], videos=[m for m in media if m["type"] == "video"][:3],
        reviews=reviews[:6], states=STATES, extras=QUOTE_EXTRAS,
    )


@router.api_route("/about", methods=["GET", "HEAD"])
async def about(request: Request):
    base, company, _, page = await _context(request, "about")
    services = await content.services()
    meta = _meta(base, "/about", page, company, [("About", "/about")], "AboutPage", page["image"])
    meta.schema.append(seo.organization(base, company, services))
    return await render(request, "pages/about.html", meta, page=page, services=services, team=await content.team())


@router.api_route("/services", methods=["GET", "HEAD"])
async def services_index(request: Request):
    base, company, _, page = await _context(request, "services")
    services, faqs = await content.services(), await content.faqs()
    meta = _meta(base, "/services", page, company, [("Services", "/services")], "CollectionPage")
    meta.schema.append(seo.organization(base, company, services))
    meta.schema += [seo.service_schema(base, s, company) for s in services]
    groups: dict[str, list[dict]] = {}
    for service in services:
        groups.setdefault(service["category"], []).append(service)
    return await render(request, "pages/services.html", meta, page=page, groups=groups,
                        faqs=[f for f in faqs if not f["service_id"]][:6])


@router.api_route("/services/{slug}", methods=["GET", "HEAD"])
async def service_detail(request: Request, slug: str):
    settings = await content.site_settings()
    base, company = base_url(request), settings["company"]
    services = await content.services()
    service = next((s for s in services if s["slug"] == slug), None)
    if service is None:
        moved = await get_db().services.find_one({"old_slugs": slug, "published": True}, {"slug": 1})
        if moved:
            return RedirectResponse(f"/services/{moved['slug']}", 301)
        raise HTTPException(404)
    path = f"/services/{slug}"
    media = [m for m in await content.media() if m["service_id"] == service["id"]]
    faqs = [f for f in await content.faqs() if f["service_id"] == service["id"]]
    meta = _meta(
        base, path,
        {"seo_title": service["seo_title"], "title": service["title"], "updated_at": service["updated_at"],
         "seo_description": service["seo_description"] or excerpt(service["summary"] or service["description"])},
        company, [("Services", "/services"), (service["title"], path)], image=service["cover_url"], keywords=service["keywords"],
    )
    meta.schema += [seo.organization(base, company, services), seo.service_schema(base, service, company)]
    if faqs:
        meta.schema.append(seo.faq_schema(faqs))
    return await render(request, "pages/service.html", meta, service=service, media=media[:9], faqs=faqs,
                        others=[s for s in services if s["id"] != service["id"]], areas=company["service_areas"])


@router.api_route("/gallery", methods=["GET", "HEAD"])
async def gallery(request: Request, type: Annotated[str, Query(pattern="^(photos|videos)?$")] = "",
                  page: Annotated[int, Query(ge=1, le=500)] = 1):
    base, company, _, fields = await _context(request, "gallery")
    everything = await content.media()
    wanted = {"photos": "image", "videos": "video"}.get(type)
    chosen = [m for m in everything if not wanted or m["type"] == wanted]
    pages = max(1, -(-len(chosen) // PER_PAGE))
    if page > pages:
        raise HTTPException(404)
    items = chosen[(page - 1) * PER_PAGE : page * PER_PAGE]
    query = "&".join(filter(None, (f"type={type}" if type else "", f"page={page}" if page > 1 else "")))
    path = "/gallery" + (f"?{query}" if query else "")
    meta = _meta(base, path, fields, company, [("Gallery", "/gallery")], "CollectionPage",
                 next((m["url"] for m in items if m["type"] == "image"), ""))
    if type:
        meta.title = f"{'Installation Photos' if type == 'photos' else 'Installation Videos'} | {company['name']}"
    if page > 1:
        meta.title = f"Page {page}: {meta.title}"
    # Each video has its own page, which is where search engines expect its details.
    meta.schema += [seo.media_schema(base, m, company) for m in items if m["type"] == "image"]
    counts = {"photos": sum(m["type"] == "image" for m in everything), "videos": sum(m["type"] == "video" for m in everything)}
    return await render(request, "pages/gallery.html", meta, page=fields, items=items, active=type, counts=counts,
                        number=page, pages=pages)


@router.api_route("/gallery/{slug}", methods=["GET", "HEAD"])
async def gallery_item(request: Request, slug: str):
    settings = await content.site_settings()
    base, company = base_url(request), settings["company"]
    everything = await content.media()
    index = next((i for i, m in enumerate(everything) if m["slug"] == slug), None)
    if index is None:
        raise HTTPException(404)
    item = everything[index]
    service = next((s for s in await content.services() if s["id"] == item["service_id"]), None)
    path = f"/gallery/{slug}"
    place = f" in {item['location']}" if item["location"] else ""
    # Files uploaded together share a title, so number them to keep every page title unique.
    group = [m["id"] for m in reversed(everything) if (m["title"], m["location"]) == (item["title"], item["location"])]
    number = f" ({group.index(item['id']) + 1} of {len(group)})" if len(group) > 1 else ""
    title = f"{item['title']}{place}{number} | {company['name']}"
    if len(title) > 65:
        title = f"{item['title']}{number} | {company['name']}"
    meta = _meta(
        base, path,
        {"seo_title": title, "seo_description": excerpt(f"{seo.media_description(item)}{number}", 165),
         "updated_at": item["updated_at"]},
        company, [("Gallery", "/gallery"), (item["title"], path)], "ItemPage",
        item["thumbnail"] if item["type"] == "video" else item["url"], service["keywords"] if service else [],
    )
    meta.schema += [seo.media_schema(base, item, company), seo.organization(base, company, await content.services())]
    if item["type"] == "video":
        meta.type, meta.video = "video.other", item
    return await render(
        request, "pages/media.html", meta, item=item, service=service,
        previous=everything[index - 1] if index else None,
        following=everything[index + 1] if index + 1 < len(everything) else None,
    )


@router.api_route("/testimonials", methods=["GET", "HEAD"])
async def testimonials(request: Request):
    base, company, _, page = await _context(request, "testimonials")
    meta = _meta(base, "/testimonials", page, company, [("Testimonials", "/testimonials")])
    return await render(request, "pages/testimonials.html", meta, page=page, reviews=await content.testimonials())


@router.api_route("/submit-testimonials", methods=["GET", "HEAD"])
async def submit_testimonials(request: Request):
    base, company, _, page = await _context(request, "submit-testimonials")
    path = "/submit-testimonials"
    meta = _meta(base, path, page, company, [("Testimonials", "/testimonials"), ("Leave a review", path)])
    return await render(request, "pages/submit_testimonial.html", meta, page=page, states=STATES)


@router.api_route("/faqs", methods=["GET", "HEAD"])
async def faqs_page(request: Request):
    base, company, _, page = await _context(request, "faqs")
    services, faqs = await content.services(), await content.faqs()
    meta = _meta(base, "/faqs", page, company, [("Questions", "/faqs")])
    if faqs:
        meta.schema.append(seo.faq_schema(faqs))
    groups = [("General", [f for f in faqs if not f["service_id"]])]
    groups += [(s["title"], [f for f in faqs if f["service_id"] == s["id"]]) for s in services]
    return await render(request, "pages/faqs.html", meta, page=page, groups=[g for g in groups if g[1]])


@router.api_route("/request-quote", methods=["GET", "HEAD"])
async def request_quote(request: Request, service: Annotated[str, Query(max_length=100)] = ""):
    base, company, _, page = await _context(request, "request-quote")
    meta = _meta(base, "/request-quote", page, company, [("Request a quote", "/request-quote")])
    return await render(request, "pages/request_quote.html", meta, page=page, states=STATES, extras=QUOTE_EXTRAS,
                        services=await content.services(), chosen=service)


@router.api_route("/contact", methods=["GET", "HEAD"])
async def contact(request: Request):
    base, company, _, page = await _context(request, "contact")
    meta = _meta(base, "/contact", page, company, [("Contact", "/contact")], "ContactPage")
    meta.schema.append(seo.organization(base, company, await content.services()))
    return await render(request, "pages/contact.html", meta, page=page, states=STATES)


@router.api_route("/privacy", methods=["GET", "HEAD"])
async def privacy(request: Request):
    base, company, _, page = await _context(request, "privacy")
    meta = _meta(base, "/privacy", page, company, [("Privacy", "/privacy")])
    return await render(request, "pages/privacy.html", meta, page=page)


# Addresses used by the previous website
LEGACY = {
    "/index": "/", "/index.html": "/", "/about.html": "/about", "/services.html": "/services",
    "/gallery.html": "/gallery", "/testimonials.html": "/testimonials", "/testimonial": "/testimonials",
    "/testimonial.html": "/testimonials", "/submit-testimonial": "/submit-testimonials",
    "/submit-testimonial.html": "/submit-testimonials", "/submit-testimonials.html": "/submit-testimonials",
    "/contact.html": "/contact", "/login.html": "/login", "/dashboard.html": "/dashboard",
}


def _redirect(target: str):
    async def handler():
        return RedirectResponse(target, 301)

    return handler


for old, new in LEGACY.items():
    router.add_api_route(old, _redirect(new), methods=["GET", "HEAD"])
