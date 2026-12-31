"""IndexNow: tells Bing, Yandex and other participating engines about new and changed pages at once."""
from urllib.parse import urlsplit

import httpx

from app.core.config import get_settings
from app.core.database import get_db, serialize, utcnow
from app.core.logging import get_logger
from app.services.content import site_settings

log = get_logger("indexing")
ENDPOINT = "https://api.indexnow.org/indexnow"


async def submit(paths: list[str]) -> dict:
    settings = get_settings()
    base = settings.base_url
    paths = list(dict.fromkeys(paths))[:10000]
    if not settings.is_public_https:
        return {"ok": False, "detail": "Set SITE_URL to your https:// address first", "count": 0}
    key = (await site_settings())["indexnow"]["key"]
    payload = {
        "host": urlsplit(base).netloc,
        "key": key,
        "keyLocation": f"{base}/{key}.txt",
        "urlList": [f"{base}{p}" for p in paths],
    }
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(ENDPOINT, json=payload)
        ok, detail = response.status_code in (200, 202), f"Answer {response.status_code}"
    except httpx.HTTPError as exc:
        ok, detail = False, "The search engine service could not be reached"
        log.warning("IndexNow failed: %s", type(exc).__name__)
    await get_db().index_submissions.insert_one(
        {"created_at": utcnow(), "count": len(paths), "paths": paths[:20], "ok": ok, "detail": detail}
    )
    return {"ok": ok, "detail": detail, "count": len(paths)}


async def submit_quietly(paths: list[str]) -> None:
    if not get_settings().is_public_https:
        return
    try:
        await submit(paths)
    except Exception as exc:
        log.warning("IndexNow submission skipped: %s", type(exc).__name__)


async def history() -> list[dict]:
    return [serialize(d) async for d in get_db().index_submissions.find().sort("created_at", -1).limit(10)]
