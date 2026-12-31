"""Reads for public content, cached until the dashboard changes it."""
from app.core import cache
from app.core.database import get_db, serialize
from app.services import brand


async def _all(collection: str, query: dict, sort: list) -> list[dict]:
    return [serialize(doc) async for doc in get_db()[collection].find(query).sort(sort)]


async def site_settings() -> dict:
    async def load():
        docs = await _all("settings", {}, [("_id", 1)])
        return {doc.pop("id"): doc for doc in docs}

    settings = await cache.get_or_load("settings", load)
    await brand.refresh(settings.get("company", {}))
    return settings


async def page_fields(key: str) -> dict:
    async def load():
        return {doc["id"]: doc for doc in await _all("pages", {}, [("_id", 1)])}

    pages = await cache.get_or_load("pages", load)
    page = pages.get(key, {})
    return {**page.get("fields", {}), "updated_at": page.get("updated_at", "")}


async def services() -> list[dict]:
    return await cache.get_or_load(
        "services", lambda: _all("services", {"published": True}, [("order", 1), ("created_at", 1)])
    )


async def faqs() -> list[dict]:
    return await cache.get_or_load(
        "faqs", lambda: _all("faqs", {"published": True}, [("order", 1), ("created_at", 1)])
    )


async def team() -> list[dict]:
    return await cache.get_or_load(
        "team", lambda: _all("team", {"published": True}, [("order", 1), ("created_at", 1)])
    )


async def testimonials() -> list[dict]:
    return await cache.get_or_load(
        "testimonials", lambda: _all("testimonials", {"approved": True}, [("created_at", -1)])
    )


async def media() -> list[dict]:
    return await cache.get_or_load(
        "media", lambda: _all("media", {"published": True}, [("order", 1), ("created_at", -1)])
    )
