"""Messages, quote requests and the dashboard overview."""
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo import ReturnDocument

from app.core.database import get_db, object_id, serialize, utcnow
from app.core.security import require_admin
from app.models.leads import MessageUpdate, QuoteRequestUpdate
from app.services import brand, quotations, visits

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)], include_in_schema=False)
SEARCHABLE = {
    "messages": ("name", "contact", "state", "message", "note"),
    "quote_requests": ("fullname", "contact", "state", "service", "details", "note", "quotation_number"),
}


async def _search(collection: Literal["messages", "quote_requests"], q: str, status: str, page: int, size: int = 20) -> dict:
    query: dict = {"status": status} if status else {}
    words = q.strip().split()[:8]
    if words:
        query["$and"] = [
            {"$or": [{f: {"$regex": re.escape(w), "$options": "i"}} for f in SEARCHABLE[collection]]} for w in words
        ]
    table = get_db()[collection]
    cursor = table.find(query).sort("created_at", -1).skip((page - 1) * size).limit(size)
    return {"items": [serialize(d) async for d in cursor], "total": await table.count_documents(query), "page": page, "size": size}


async def _save(collection: str, item_id: str, data: dict) -> dict:
    doc = await get_db()[collection].find_one_and_update(
        {"_id": object_id(item_id)}, {"$set": {**data, "updated_at": utcnow()}}, return_document=ReturnDocument.AFTER
    )
    if doc is None:
        raise HTTPException(404, "This entry no longer exists")
    return serialize(doc)


async def _remove(collection: str, item_id: str) -> dict:
    result = await get_db()[collection].delete_one({"_id": object_id(item_id)})
    if not result.deleted_count:
        raise HTTPException(404, "This entry no longer exists")
    return {"message": "Deleted"}


@router.get("/messages")
async def list_messages(q: str = "", status: str = "", page: Annotated[int, Query(ge=1)] = 1):
    return await _search("messages", q, status, page)


@router.patch("/messages/{item_id}")
async def update_message(item_id: str, body: MessageUpdate):
    return await _save("messages", item_id, body.model_dump())


@router.delete("/messages/{item_id}")
async def delete_message(item_id: str):
    return await _remove("messages", item_id)


@router.get("/quote-requests")
async def list_quote_requests(q: str = "", status: str = "", page: Annotated[int, Query(ge=1)] = 1):
    return await _search("quote_requests", q, status, page)


@router.get("/quote-requests/{item_id}")
async def get_quote_request(item_id: str):
    doc = await get_db().quote_requests.find_one({"_id": object_id(item_id)})
    if doc is None:
        raise HTTPException(404, "This request no longer exists")
    return serialize(doc)


@router.patch("/quote-requests/{item_id}")
async def update_quote_request(item_id: str, body: QuoteRequestUpdate):
    return await _save("quote_requests", item_id, body.model_dump())


@router.delete("/quote-requests/{item_id}")
async def delete_quote_request(item_id: str):
    return await _remove("quote_requests", item_id)


@router.get("/overview")
async def overview():
    db = get_db()
    now = utcnow()
    month = {"deleted_at": None, "year": now.year, "month": now.month}
    value = {"count": 0, "kobo": 0, "accepted": 0}
    async for row in await db.quotations.aggregate(
        [{"$match": month}, {"$group": {"_id": "$status", "count": {"$sum": 1}, "kobo": {"$sum": "$total_kobo"}}}]
    ):
        value["count"] += row["count"]
        value["kobo"] += row["kobo"]
        if row["_id"] == "accepted":
            value["accepted"] = row["kobo"]
    company = await db.settings.find_one({"_id": "company"})
    return {
        "visits": await visits.visit_summary(),
        "waiting": {
            "messages": await db.messages.count_documents({"status": "new"}),
            "quote_requests": await db.quote_requests.count_documents({"status": "new"}),
            "testimonials": await db.testimonials.count_documents({"approved": False}),
        },
        "content": {
            "services": await db.services.count_documents({"published": True}),
            "photos": await db.media.count_documents({"published": True, "type": "image"}),
            "videos": await db.media.count_documents({"published": True, "type": "video"}),
        },
        "quotations": {
            "count": value["count"], "total": f"{value['kobo'] / 100:.2f}", "accepted": f"{value['accepted'] / 100:.2f}",
        },
        "recent_requests": (await _search("quote_requests", "", "", 1, 5))["items"],
        "recent_quotations": (await quotations.search(size=5))["items"],
        "setup": {
            "logo": not brand.active().temporary, "address": bool(company["street"]), "email": bool(company["email"]),
            "hours": bool(company["hours"]),
            "photos": await db.media.count_documents({}, limit=1) > 0,
            "team": await db.team.count_documents({}, limit=1) > 0,
        },
    }
