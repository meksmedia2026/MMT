"""Company details, search engine settings and the search health report."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.core import cache
from app.core.database import get_db
from app.core.security import require_admin
from app.core.templating import base_url
from app.data.nigeria import STATES
from app.data.page_schema import PAGES
from app.models.site import SECTION_MODELS, SectionName
from app.services import brand, content, indexing, sitemap

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)], include_in_schema=False)


@router.get("/settings")
async def get_settings_view():
    settings = await content.site_settings()
    return {**{k: settings[k] for k in SECTION_MODELS}, "states": STATES}


@router.get("/brand")
async def brand_view():
    await content.site_settings()
    return brand.active().summary()


@router.put("/settings/{section}")
async def update_settings(section: SectionName, body: dict, tasks: BackgroundTasks):
    try:
        data = SECTION_MODELS[section](**body).model_dump(mode="json")
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc
    await get_db().settings.replace_one({"_id": section}, data, upsert=True)
    await cache.invalidate("settings")
    if section == "company":
        await brand.refresh(data)
        tasks.add_task(indexing.submit_quietly, ["/", "/about", "/contact"])
    return data


def _length_issue(label: str, value: str, low: int, high: int) -> str | None:
    if not value:
        return f"{label} is empty"
    if len(value) < low:
        return f"{label} is short ({len(value)} characters)"
    if len(value) > high:
        return f"{label} is long ({len(value)} characters) and may be cut off"
    return None


@router.get("/seo")
async def seo_report(request: Request):
    """What search engines will find weak, taken from the live content."""
    pages = {d["_id"]: d["fields"] async for d in get_db().pages.find()}
    rows = []
    for key, definition in PAGES.items():
        values = pages.get(key, {})
        issues = [_length_issue("Title", values.get("seo_title", ""), 25, 65), _length_issue("Description", values.get("seo_description", ""), 70, 165)]
        rows.append({"name": definition["name"], "path": definition["path"], "tab": "pages", "issues": [i for i in issues if i]})
    for service in await content.services():
        issues = [
            _length_issue("Title", service["seo_title"] or f"{service['title']} | Meks Media Tech", 25, 65),
            _length_issue("Description", service["seo_description"], 70, 165),
            None if service["cover_url"] else "No cover photo",
            None if service["description"] else "No full description",
        ]
        rows.append({"name": service["title"], "path": f"/services/{service['slug']}", "tab": "services", "issues": [i for i in issues if i]})
    for item in await content.media():
        issues = [
            None if item["alt"] or item["type"] == "video" else "No image description",
            None if item["description"] else "No text about the job",
            None if item["service_id"] else "Not linked to a service",
            None if item["location"] else "No location",
        ]
        rows.append({"name": item["title"], "path": f"/gallery/{item['slug']}", "tab": "gallery", "issues": [i for i in issues if i]})
    base = base_url(request)
    return {"base_url": base, "rows": rows, "submissions": await indexing.history(), "sitemap": f"{base}/sitemap.xml",
            "pages": len(await sitemap.all_paths())}


@router.post("/seo/submit")
async def submit_all():
    result = await indexing.submit(await sitemap.all_paths())
    if not result["ok"]:
        raise HTTPException(502, result["detail"])
    return result
