"""Private quotation workspace: price list, documents, archive, search, PDF, email and private links."""
import re
import secrets
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.database import get_db, object_id, serialize, utcnow
from app.core.security import Admin, require_admin
from app.core.templating import base_url
from app.models.quotation import DOCUMENT_TYPES, EmailIn, MaterialIn, QuotationIn, ShareIn, StatusIn
from app.services import quotations
from app.services.content import site_settings
from app.services.email import EmailError, send_email
from app.services.quotation_pdf import build_pdf

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)], include_in_schema=False)
private_links = APIRouter(include_in_schema=False)


# ----- Materials and prices -----
def _material(body: MaterialIn) -> dict:
    data = body.model_dump(mode="json")
    data["price"] = f"{body.price:.2f}"
    data["name_key"] = re.sub(r"\s+", " ", body.name).lower()
    return data


def _material_view(doc: dict) -> dict:
    view = serialize(doc)
    view.pop("name_key", None)
    return view


@router.get("/materials")
async def list_materials():
    return [_material_view(d) async for d in get_db().materials.find().sort([("category", 1), ("name_key", 1)])]


@router.post("/materials", status_code=201)
async def create_material(body: MaterialIn):
    now = utcnow()
    doc = {**_material(body), "created_at": now, "updated_at": now}
    try:
        doc["_id"] = (await get_db().materials.insert_one(doc)).inserted_id
    except DuplicateKeyError:
        raise HTTPException(409, f"“{body.name}” is already in your price list") from None
    return _material_view(doc)


@router.put("/materials/{item_id}")
async def update_material(item_id: str, body: MaterialIn):
    try:
        doc = await get_db().materials.find_one_and_update(
            {"_id": object_id(item_id)}, {"$set": {**_material(body), "updated_at": utcnow()}}, return_document=ReturnDocument.AFTER
        )
    except DuplicateKeyError:
        raise HTTPException(409, f"“{body.name}” is already in your price list") from None
    if doc is None:
        raise HTTPException(404, "This material no longer exists")
    return _material_view(doc)


@router.delete("/materials/{item_id}")
async def delete_material(item_id: str):
    if not (await get_db().materials.delete_one({"_id": object_id(item_id)})).deleted_count:
        raise HTTPException(404, "This material no longer exists")
    return {"message": "Material deleted"}


# ----- Documents -----
@router.get("/quotations")
async def list_quotations(
    q: Annotated[str, Query(max_length=200)] = "", year: int | None = None,
    month: Annotated[int | None, Query(ge=1, le=12)] = None, status: str = "", deleted: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
):
    return await quotations.search(q, year, month, status, deleted, page)


@router.get("/quotations/archive")
async def archive():
    return await quotations.archive()


@router.post("/quotations", status_code=201)
async def create_quotation(body: QuotationIn, admin: Admin):
    return quotations.public_view(await quotations.create(body, admin))


@router.get("/quotations/{item_id}")
async def get_quotation(item_id: str):
    return quotations.public_view(await quotations.get(item_id))


@router.put("/quotations/{item_id}")
async def update_quotation(item_id: str, body: QuotationIn, admin: Admin):
    return quotations.public_view(await quotations.update(item_id, body, admin))


@router.patch("/quotations/{item_id}/status")
async def set_status(item_id: str, body: StatusIn, admin: Admin):
    doc = await quotations.get(item_id)
    label = quotations.STATUS_LABELS[body.status]
    return quotations.public_view(await quotations.record(doc["_id"], admin, f"Marked as {label.lower()}", status=body.status))


@router.post("/quotations/{item_id}/duplicate", status_code=201)
async def duplicate_quotation(item_id: str, admin: Admin):
    return quotations.public_view(await quotations.duplicate(item_id, admin))


@router.delete("/quotations/{item_id}")
async def delete_quotation(item_id: str, admin: Admin, forever: bool = False):
    doc = await quotations.get(item_id)
    if not forever:
        await quotations.record(doc["_id"], admin, "Moved to the bin", deleted_at=utcnow(), share=None)
        return {"message": "Moved to the bin"}
    if not doc["deleted_at"]:
        raise HTTPException(409, "Move this quotation to the bin first")
    await get_db().quotations.delete_one({"_id": doc["_id"]})
    return {"message": "Deleted for good"}


@router.post("/quotations/{item_id}/restore")
async def restore_quotation(item_id: str, admin: Admin):
    doc = await quotations.get(item_id)
    return quotations.public_view(await quotations.record(doc["_id"], admin, "Restored from the bin", deleted_at=None))


def _pdf_response(data: bytes, name: str, download: bool) -> Response:
    disposition = "attachment" if download else "inline"
    return Response(
        data, media_type="application/pdf",
        headers={"Content-Disposition": f'{disposition}; filename="{name}"', "Cache-Control": "private, no-store"},
    )


@router.get("/quotations/{item_id}/pdf")
async def quotation_pdf(item_id: str, download: bool = False):
    doc = await quotations.get(item_id)
    return _pdf_response(await build_pdf(doc, await site_settings()), quotations.file_name(doc), download)


def _mark_sent(doc: dict) -> dict:
    return {"status": "sent"} if doc["status"] == "draft" else {}


@router.post("/quotations/{item_id}/email")
async def email_quotation(item_id: str, body: EmailIn, admin: Admin):
    doc = await quotations.get(item_id)
    settings = await site_settings()
    pdf = await build_pdf(doc, settings)
    try:
        await send_email(body.to, body.subject, body.message, reply_to=settings["company"]["email"],
                         attachment=(quotations.file_name(doc), pdf))
    except EmailError as exc:
        raise HTTPException(502, str(exc)) from exc
    return quotations.public_view(await quotations.record(doc["_id"], admin, "Emailed", f"to {body.to}", **_mark_sent(doc)))


@router.post("/quotations/{item_id}/share")
async def share_quotation(item_id: str, body: ShareIn, request: Request, admin: Admin):
    doc = await quotations.get(item_id)
    if doc["deleted_at"]:
        raise HTTPException(409, "Restore this quotation from the bin before sharing it")
    share = {"nonce": secrets.token_hex(8), "expires_at": (utcnow() + timedelta(days=body.days)).replace(microsecond=0)}
    doc = await quotations.record(doc["_id"], admin, "Private link created", f"for {body.days} days", share=share, **_mark_sent(doc))
    return {
        "url": f"{base_url(request)}/q/{quotations.share_token(doc)}", "expires_at": share["expires_at"].isoformat(),
        "document": DOCUMENT_TYPES[doc["document_type"]], "quotation": quotations.public_view(doc),
    }


@router.delete("/quotations/{item_id}/share")
async def stop_sharing(item_id: str, admin: Admin):
    doc = await quotations.get(item_id)
    return quotations.public_view(await quotations.record(doc["_id"], admin, "Private link turned off", share=None))


@private_links.get("/q/{token}")
async def open_private_link(token: str):
    doc = await quotations.from_share_token(token)
    return _pdf_response(await build_pdf(doc, await site_settings()), quotations.file_name(doc), False)
