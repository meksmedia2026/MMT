"""Storage, archive folders and full-document search for quotations."""
import hmac
import re
from datetime import date, timedelta

from fastapi import HTTPException
from pymongo import ReturnDocument

from app.core.database import get_db, object_id, serialize, utcnow
from app.core.security import sign
from app.models.quotation import DOCUMENT_TYPES, QuotationIn
from app.services.quotation_math import compute, naira

STATUS_LABELS = {"draft": "Draft", "sent": "Sent", "accepted": "Accepted", "declined": "Declined"}
TEXT_FIELDS = {
    "introduction": "Introduction", "scope": "Scope of work", "timeline": "Timeline",
    "payment_terms": "Payment terms", "warranty": "Warranty", "notes": "Notes",
}
LIST_FIELDS = {
    "number": 1, "document_type": 1, "status": 1, "client_name": 1, "client_company": 1, "client_email": 1,
    "client_phone": 1, "project_title": 1, "issue_date": 1, "valid_until": 1, "totals": 1, "item_count": 1,
    "year": 1, "month": 1, "created_at": 1, "updated_at": 1, "deleted_at": 1, "revision": 1,
}


def _normal(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().lower()


def search_index(doc: dict) -> list[dict]:
    """Every word on the document, labelled by where it appears."""
    issued = date.fromisoformat(doc["issue_date"])
    entries = [
        ("Number", doc["number"]),
        ("Document", DOCUMENT_TYPES[doc["document_type"]]),
        ("Client", " ".join(filter(None, (doc["client_name"], doc["client_company"])))),
        ("Client contact", " ".join(filter(None, (doc["client_email"], doc["client_phone"], doc["client_address"])))),
        ("Project", " ".join(filter(None, (doc["project_title"], doc["project_location"])))),
        ("Date", f"{issued.day} {issued:%B %Y} {doc['issue_date']} {issued:%d/%m/%Y}"),
        ("Total", naira(doc["totals"]["total"])),
    ]
    for section in doc["sections"]:
        if section["title"]:
            entries.append(("Section", section["title"]))
        for item in section["items"]:
            entries.append(
                ("Item", " ".join(filter(None, (
                    item["name"], item["category"], item["description"], item["unit"], naira(item["unit_price"]),
                    naira(item["amount"]),
                ))))
            )
    entries += [(label, doc[key]) for key, label in TEXT_FIELDS.items()]
    return [{"label": label, "text": re.sub(r"\s+", " ", text).strip()} for label, text in entries if text.strip()]


def _prepare(body: QuotationIn) -> dict:
    data = body.model_dump(mode="json", exclude={"revision"})
    try:
        doc = compute(data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    doc["year"], doc["month"] = body.issue_date.year, body.issue_date.month
    return doc


def _index(doc: dict) -> dict:
    entries = search_index(doc)
    # Amounts are also indexed without commas, so 3239306 finds ₦3,239,306.58
    amounts = [doc["totals"]["total"], *(i[k] for s in doc["sections"] for i in s["items"] for k in ("unit_price", "amount"))]
    text = " \n ".join([*(_normal(e["text"]) for e in entries), *amounts])
    return {"search_entries": entries, "search_text": text}


async def _next_number(year: int) -> str:
    db = get_db()
    prefix = (await db.settings.find_one({"_id": "quotation"}))["prefix"] or "MMT"
    counter = await db.counters.find_one_and_update(
        {"_id": f"quotation-{year}"}, {"$inc": {"value": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return f"{prefix}-{year}-{counter['value']:04d}"


def _event(action: str, admin: dict, detail: str = "") -> dict:
    return {"at": utcnow(), "action": action, "by": admin["name"], "detail": detail}


def public_view(doc: dict) -> dict:
    result = serialize(doc)
    for key in ("search_entries", "search_text", "share", "total_kobo"):
        result.pop(key, None)
    share = doc.get("share")
    result["share_expires_at"] = share["expires_at"].isoformat() if share and share["expires_at"] > utcnow() else None
    return result


async def create(body: QuotationIn, admin: dict) -> dict:
    db = get_db()
    doc = _prepare(body)
    doc["number"] = await _next_number(doc["year"])
    now = utcnow()
    doc.update(_index(doc), revision=1, created_at=now, updated_at=now, deleted_at=None, history=[_event("Created", admin)])
    doc["_id"] = (await db.quotations.insert_one(doc)).inserted_id
    if doc["quote_request_id"]:
        await db.quote_requests.update_one(
            {"_id": object_id(doc["quote_request_id"])},
            {"$set": {"status": "quoted", "quotation_id": str(doc["_id"]), "quotation_number": doc["number"]}},
        )
    return doc


async def get(quotation_id: str) -> dict:
    doc = await get_db().quotations.find_one({"_id": object_id(quotation_id)})
    if not doc:
        raise HTTPException(404, "This quotation no longer exists")
    return doc


async def update(quotation_id: str, body: QuotationIn, admin: dict) -> dict:
    current = await get(quotation_id)
    if current["deleted_at"]:
        raise HTTPException(409, "Restore this quotation from the bin before editing it")
    doc = _prepare(body)
    doc["number"] = current["number"]
    doc.update(_index(doc), updated_at=utcnow())
    saved = await get_db().quotations.find_one_and_update(
        {"_id": current["_id"], "revision": body.revision},
        {"$set": doc, "$inc": {"revision": 1}, "$push": {"history": _event("Edited", admin)}},
        return_document=ReturnDocument.AFTER,
    )
    if saved is None:
        raise HTTPException(409, "Someone else saved this quotation while you were editing. Reload it to see their changes")
    return saved


async def record(quotation_id, admin: dict, action: str, detail: str = "", **changes) -> dict:
    return await get_db().quotations.find_one_and_update(
        {"_id": quotation_id},
        {"$push": {"history": _event(action, admin, detail)}, "$set": {"updated_at": utcnow(), **changes}},
        return_document=ReturnDocument.AFTER,
    )


async def duplicate(quotation_id: str, admin: dict) -> dict:
    source = await get(quotation_id)
    settings = await get_db().settings.find_one({"_id": "quotation"})
    fields = {k: source[k] for k in QuotationIn.model_fields if k in source and k not in ("revision", "quote_request_id")}
    fields["sections"] = [
        {"title": s["title"], "items": [{k: v for k, v in i.items() if k != "amount"} for i in s["items"]]}
        for s in source["sections"]
    ]
    today = utcnow().date()
    fields.update(status="draft", issue_date=today, valid_until=today + timedelta(days=settings["validity_days"]))
    copy = await create(QuotationIn(**fields), admin)
    return await record(copy["_id"], admin, "Copied", f"from {source['number']}")


def _query(q: str, year: int | None, month: int | None, status: str, deleted: bool) -> dict:
    query: dict = {"deleted_at": {"$ne": None} if deleted else None}
    if year:
        query["year"] = year
    if month:
        query["month"] = month
    if status:
        query["status"] = status
    words = _normal(q).split(" ") if q.strip() else []
    if words:
        query["$and"] = [{"search_text": {"$regex": re.escape(word)}} for word in words[:12]]
    return query


def _matches(entries: list[dict], q: str) -> list[dict]:
    """Short extracts that show why a document matched, best first."""
    phrase = _normal(q)
    words = [phrase] + [w for w in phrase.split(" ") if w != phrase]
    found, used = [], set()
    for needle in words:
        for i, entry in enumerate(entries):
            position = entry["text"].lower().find(needle)
            if position < 0 or i in used:
                continue
            used.add(i)
            start, end = max(0, position - 36), min(len(entry["text"]), position + len(needle) + 48)
            found.append(
                {
                    "label": entry["label"],
                    "before": ("…" if start else "") + entry["text"][start:position],
                    "match": entry["text"][position : position + len(needle)],
                    "after": entry["text"][position + len(needle) : end] + ("…" if end < len(entry["text"]) else ""),
                }
            )
            if len(found) == 3:
                return found
        if found and needle == phrase:
            return found
    return found


async def search(q: str = "", year: int | None = None, month: int | None = None, status: str = "",
                 deleted: bool = False, page: int = 1, size: int = 25) -> dict:
    collection = get_db().quotations
    query = _query(q, year, month, status, deleted)
    fields = {**LIST_FIELDS, **({"search_entries": 1} if q.strip() else {})}
    cursor = collection.find(query, fields).sort([("issue_date", -1), ("created_at", -1)]).skip((page - 1) * size).limit(size)
    items = []
    async for doc in cursor:
        entries = doc.pop("search_entries", [])
        items.append({**serialize(doc), "matches": _matches(entries, q) if q.strip() else []})
    return {"items": items, "total": await collection.count_documents(query), "page": page, "size": size}


async def archive() -> dict:
    """Year and month folders with counts and value."""
    collection = get_db().quotations
    years: dict[int, dict] = {}
    cursor = await collection.aggregate(
        [
            {"$match": {"deleted_at": None}},
            {"$group": {"_id": {"year": "$year", "month": "$month"}, "count": {"$sum": 1}, "kobo": {"$sum": "$total_kobo"}}},
            {"$sort": {"_id.year": -1, "_id.month": -1}},
        ]
    )
    async for row in cursor:
        year = years.setdefault(row["_id"]["year"], {"year": row["_id"]["year"], "count": 0, "kobo": 0, "months": []})
        year["count"] += row["count"]
        year["kobo"] += row["kobo"]
        year["months"].append({"month": row["_id"]["month"], "count": row["count"], "total": _from_kobo(row["kobo"])})
    for year in years.values():
        year["total"] = _from_kobo(year.pop("kobo"))
    return {"years": list(years.values()), "deleted": await collection.count_documents({"deleted_at": {"$ne": None}})}


def _from_kobo(kobo: int) -> str:
    return f"{kobo // 100}.{kobo % 100:02d}"


# Private share links: unguessable, expiring and revocable. They are never listed or indexed anywhere.
def share_token(doc: dict) -> str:
    share = doc["share"]
    expires = int(share["expires_at"].timestamp())
    signature = sign("quotation-share", f"{doc['_id']}:{expires}:{share['nonce']}")[:40]
    return f"{doc['_id']}-{expires}-{signature}"


async def from_share_token(token: str) -> dict:
    invalid = HTTPException(404, "This link has expired")
    parts = token.split("-")
    if len(parts) != 3:
        raise invalid
    doc = await get_db().quotations.find_one({"_id": object_id(parts[0]), "deleted_at": None})
    share = doc.get("share") if doc else None
    if not share or share["expires_at"] <= utcnow() or not hmac.compare_digest(share_token(doc), token):
        raise invalid
    return doc


def file_name(doc: dict) -> str:
    client = re.sub(r"[^A-Za-z0-9]+", "-", doc["client_company"] or doc["client_name"]).strip("-")[:40]
    return f"{doc['number']}-{client}.pdf"


