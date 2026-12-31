"""Dashboard management of services, questions, team, pages, media and reviews."""
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from pymongo import ReturnDocument

from app.core import cache
from app.core.database import get_db, object_id, serialize, utcnow
from app.core.security import require_admin
from app.data.page_schema import PAGES
from app.models.content import EnhanceIn, FaqIn, MediaIn, PageIn, ReorderIn, ReviewIn, ServiceIn, TeamIn
from app.services import enhance, storage
from app.services.indexing import submit_quietly
from app.services.text import unique_slug

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)], include_in_schema=False)

# Pages that show each collection, resubmitted to search engines after a change
AFFECTED = {"services": ["/", "/services"], "faqs": ["/", "/faqs", "/services"], "team": ["/about"], "media": ["/", "/gallery"]}


async def _list(collection: str) -> list[dict]:
    return [serialize(d) async for d in get_db()[collection].find().sort([("order", 1), ("created_at", -1)])]


async def _create(collection: str, data: dict, tasks: BackgroundTasks, paths: list[str] | None = None) -> dict:
    db, now = get_db(), utcnow()
    last = await db[collection].find_one({}, {"order": 1}, sort=[("order", -1)])
    doc = {**data, "order": (last["order"] + 1) if last else 0, "created_at": now, "updated_at": now}
    doc["_id"] = (await db[collection].insert_one(doc)).inserted_id
    await _changed(collection, tasks, paths)
    return serialize(doc)


async def _update(collection: str, item_id: str, data: dict, tasks: BackgroundTasks, paths: list[str] | None = None,
                  extra: dict | None = None) -> dict:
    doc = await get_db()[collection].find_one_and_update(
        {"_id": object_id(item_id)}, {"$set": {**data, "updated_at": utcnow()}, **(extra or {})},
        return_document=ReturnDocument.AFTER,
    )
    if doc is None:
        raise HTTPException(404, "This item no longer exists")
    await _changed(collection, tasks, paths)
    return serialize(doc)


async def _delete(collection: str, item_id: str, tasks: BackgroundTasks, paths: list[str] | None = None) -> dict:
    doc = await get_db()[collection].find_one_and_delete({"_id": object_id(item_id)})
    if doc is None:
        raise HTTPException(404, "This item no longer exists")
    await _changed(collection, tasks, paths)
    return doc


async def _changed(collection: str, tasks: BackgroundTasks, paths: list[str] | None = None) -> None:
    await cache.invalidate(collection)
    tasks.add_task(submit_quietly, AFFECTED.get(collection, []) + (paths or []))


async def _reorder(collection: str, body: ReorderIn, tasks: BackgroundTasks) -> dict:
    for position, item_id in enumerate(body.ids):
        await get_db()[collection].update_one({"_id": object_id(item_id)}, {"$set": {"order": position}})
    await _changed(collection, tasks)
    return {"message": "Order saved"}


# ----- Services -----
@router.get("/services")
async def list_services():
    return await _list("services")


@router.post("/services", status_code=201)
async def create_service(body: ServiceIn, tasks: BackgroundTasks):
    slug = await unique_slug(get_db().services, body.title)
    return await _create("services", {**body.model_dump(), "slug": slug, "old_slugs": []}, tasks, [f"/services/{slug}"])


@router.put("/services/order")
async def order_services(body: ReorderIn, tasks: BackgroundTasks):
    return await _reorder("services", body, tasks)


@router.put("/services/{item_id}")
async def update_service(item_id: str, body: ServiceIn, tasks: BackgroundTasks):
    db = get_db()
    current = await db.services.find_one({"_id": object_id(item_id)})
    if current is None:
        raise HTTPException(404, "This service no longer exists")
    data, extra, slug = body.model_dump(), {}, current["slug"]
    if body.title != current["title"]:
        slug = await unique_slug(db.services, body.title, current["_id"])
        if slug != current["slug"]:  # the old address keeps working and forwards to the new one
            data["slug"] = slug
            data["old_slugs"] = [s for s in {*current["old_slugs"], current["slug"]} if s != slug]
    return await _update("services", item_id, data, tasks, [f"/services/{slug}"], extra)


@router.delete("/services/{item_id}")
async def delete_service(item_id: str, tasks: BackgroundTasks):
    doc = await _delete("services", item_id, tasks)
    tasks.add_task(submit_quietly, [f"/services/{doc['slug']}"])
    for collection in ("media", "faqs"):
        await get_db()[collection].update_many({"service_id": item_id}, {"$set": {"service_id": ""}})
        await cache.invalidate(collection)
    return {"message": "Service deleted"}


# ----- Questions -----
@router.get("/faqs")
async def list_faqs():
    return await _list("faqs")


@router.post("/faqs", status_code=201)
async def create_faq(body: FaqIn, tasks: BackgroundTasks):
    return await _create("faqs", body.model_dump(), tasks)


@router.put("/faqs/order")
async def order_faqs(body: ReorderIn, tasks: BackgroundTasks):
    return await _reorder("faqs", body, tasks)


@router.put("/faqs/{item_id}")
async def update_faq(item_id: str, body: FaqIn, tasks: BackgroundTasks):
    return await _update("faqs", item_id, body.model_dump(), tasks)


@router.delete("/faqs/{item_id}")
async def delete_faq(item_id: str, tasks: BackgroundTasks):
    await _delete("faqs", item_id, tasks)
    return {"message": "Question deleted"}


# ----- Team -----
@router.get("/team")
async def list_team():
    return await _list("team")


@router.post("/team", status_code=201)
async def create_member(body: TeamIn, tasks: BackgroundTasks):
    return await _create("team", body.model_dump(), tasks)


@router.put("/team/order")
async def order_team(body: ReorderIn, tasks: BackgroundTasks):
    return await _reorder("team", body, tasks)


@router.put("/team/{item_id}")
async def update_member(item_id: str, body: TeamIn, tasks: BackgroundTasks):
    return await _update("team", item_id, body.model_dump(), tasks)


@router.delete("/team/{item_id}")
async def delete_member(item_id: str, tasks: BackgroundTasks):
    await _delete("team", item_id, tasks)
    return {"message": "Team member deleted"}


# ----- Photos and videos -----
@router.get("/media")
async def list_media():
    return [serialize(d) async for d in get_db().media.find().sort([("order", 1), ("created_at", -1)])]


@router.post("/media", status_code=201)
async def create_media(
    tasks: BackgroundTasks, file: Annotated[UploadFile, File()], title: Annotated[str, Form()],
    description: Annotated[str, Form()] = "", alt: Annotated[str, Form()] = "", location: Annotated[str, Form()] = "",
    service_id: Annotated[str, Form()] = "", published: Annotated[bool, Form()] = True,
):
    body = MediaIn(title=title, description=description, alt=alt, location=location, service_id=service_id, published=published)
    stored = await storage.upload(file, " ".join(filter(None, (body.title, body.location))), ("image", "video"), folder="gallery")
    db, now = get_db(), utcnow()
    slug = await unique_slug(db.media, " ".join(filter(None, (body.title, body.location))))
    doc = {**body.model_dump(), **stored, "slug": slug, "old_slugs": [], "order": 0, "created_at": now, "updated_at": now}
    doc["_id"] = (await db.media.insert_one(doc)).inserted_id
    await _changed("media", tasks, [f"/gallery/{slug}"])
    return serialize(doc)


@router.put("/media/order")
async def order_media(body: ReorderIn, tasks: BackgroundTasks):
    return await _reorder("media", body, tasks)


@router.put("/media/{item_id}")
async def update_media(item_id: str, body: MediaIn, tasks: BackgroundTasks):
    current = await get_db().media.find_one({"_id": object_id(item_id)}, {"slug": 1})
    if current is None:
        raise HTTPException(404, "This file no longer exists")
    return await _update("media", item_id, body.model_dump(), tasks, [f"/gallery/{current['slug']}"])


@router.delete("/media/{item_id}")
async def delete_media(item_id: str, tasks: BackgroundTasks):
    doc = await _delete("media", item_id, tasks)
    tasks.add_task(storage.remove, doc["public_id"], doc["type"])
    tasks.add_task(submit_quietly, [f"/gallery/{doc['slug']}"])
    return {"message": "Deleted"}


@router.post("/uploads", status_code=201)
async def upload_image(file: Annotated[UploadFile, File()], title: Annotated[str, Form(max_length=160)] = "photo"):
    """Images used inside services, team, pages and settings."""
    return await storage.upload(file, title, ("image",), folder="site")


# ----- Reviews -----
@router.get("/testimonials")
async def list_testimonials():
    return [serialize(d) async for d in get_db().testimonials.find().sort("created_at", -1)]


@router.patch("/testimonials/{item_id}")
async def review_testimonial(item_id: str, body: ReviewIn, tasks: BackgroundTasks):
    result = await _update("testimonials", item_id, {"approved": body.approved}, tasks, ["/", "/testimonials"])
    return result


@router.delete("/testimonials/{item_id}")
async def delete_testimonial(item_id: str, tasks: BackgroundTasks):
    doc = await _delete("testimonials", item_id, tasks, ["/testimonials"])
    if doc["public_id"]:
        tasks.add_task(storage.remove, doc["public_id"], doc["media_type"])
    return {"message": "Review deleted"}


# ----- Page text -----
@router.get("/pages")
async def list_pages():
    stored = {d["_id"]: d async for d in get_db().pages.find()}
    return [
        {"key": key, **definition, "values": stored.get(key, {}).get("fields", {}),
         "updated_at": serialize(stored.get(key, {}).get("updated_at"))}
        for key, definition in PAGES.items()
    ]


@router.put("/pages/{key}")
async def update_page(key: str, body: PageIn, tasks: BackgroundTasks):
    definition = PAGES.get(key)
    if definition is None:
        raise HTTPException(404, "This page no longer exists")
    clean: dict = {}
    for field in definition["fields"]:
        value = body.fields.get(field["key"], [] if field["type"] == "list" else "")
        if field["type"] == "list":
            if not isinstance(value, list):
                raise HTTPException(422, f"{field['label']} is not a list")
            columns = [c["key"] for c in field["columns"]]
            rows = [{c: str(row.get(c, "")).strip()[:1000] for c in columns} for row in value[:30]]
            clean[field["key"]] = [row for row in rows if any(row.values())]
        else:
            if not isinstance(value, str):
                raise HTTPException(422, f"{field['label']} is not text")
            value = value.strip()[:12000]
            if field["type"] == "image" and value and not value.startswith(("https://", "/static/")):
                raise HTTPException(422, f"{field['label']} must be an uploaded photo")
            clean[field["key"]] = value
    await get_db().pages.update_one({"_id": key}, {"$set": {"fields": clean, "updated_at": utcnow()}}, upsert=True)
    await cache.invalidate("pages")
    tasks.add_task(submit_quietly, [definition["path"]])
    return {"message": "Page saved"}


@router.post("/improve-wording")
async def improve_wording(body: EnhanceIn):
    return {"text": await enhance.improve(body.text, body.kind)}
