"""Sign-in page, dashboard shell and account management."""
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pymongo.errors import DuplicateKeyError

from app.core.config import get_settings
from app.core.database import get_db, object_id, serialize, utcnow
from app.core.security import (
    Admin, Owner, clear_throttle, client_ip, csrf_token, end_session, hash_password, read_session, start_session,
    throttle, verify_password,
)
from app.core.templating import render, templates
from app.models.auth import AdminIn, PasswordChange
from app.services import brand
from app.services.content import site_settings
from app.services.seo import PageMeta

router = APIRouter(include_in_schema=False)
# Compared against when the email is unknown, so timing does not reveal which emails exist.
DUMMY_HASH = hash_password("not-a-real-password")


async def _login_page(request: Request, error: str = "", email: str = "", status: int = 200):
    meta = PageMeta(title="Admin sign in | Meks Media Tech", description="", canonical="", noindex=True)
    ready = await get_db().admins.count_documents({}, limit=1) > 0
    return await render(request, "pages/login.html", meta, status, error=error, email=email, ready=ready)


@router.get("/login")
async def login_page(request: Request):
    if await read_session(request):
        return RedirectResponse("/dashboard", 303)
    return await _login_page(request)


@router.post("/login")
async def login(request: Request, email: Annotated[str, Form(max_length=200)] = "",
                password: Annotated[str, Form(max_length=200)] = "", remember: Annotated[bool, Form()] = False):
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).netloc != request.headers.get("host"):
        raise HTTPException(403)
    email = email.strip().lower()
    key = f"login:{email}:{client_ip(request)}"
    try:
        await throttle(key, 6, 900, "Too many attempts. Wait 15 minutes, then try again")
        await throttle(f"login:{email}", 30, 3600, "Too many attempts. Wait an hour, then try again")
    except HTTPException as exc:
        return await _login_page(request, exc.detail, email, 429)
    admin = await get_db().admins.find_one({"email": email})
    if not verify_password(password, admin["password_hash"] if admin else DUMMY_HASH) or not admin:
        return await _login_page(request, "That email and password do not match", email, 401)
    await clear_throttle(key)
    await clear_throttle(f"login:{email}")
    await get_db().admins.update_one({"_id": admin["_id"]}, {"$set": {"last_login_at": utcnow()}})
    response = RedirectResponse("/dashboard", 303)
    start_session(response, request, admin, remember)
    return response


@router.get("/dashboard")
async def dashboard(request: Request):
    admin = await read_session(request)
    if admin is None:
        return RedirectResponse("/login", 303)
    company = (await site_settings())["company"]
    settings = get_settings()
    bootstrap = {
        "admin": {"id": str(admin["_id"]), "name": admin["name"], "email": admin["email"], "role": admin["role"]},
        "csrf": csrf_token(admin),
        "brand": brand.active().summary(),
        "siteUrl": settings.base_url or str(request.base_url).rstrip("/"),
        "features": {
            "uploads": bool(settings.cloudinary_url), "email": settings.email_configured,
            "wording": bool(settings.openai_api_key), "indexing": settings.is_public_https,
        },
    }
    return templates.TemplateResponse(
        request, "admin-dashboard.html", {"bootstrap": bootstrap, "company": company}
    )


@router.post("/api/admin/logout")
async def logout(admin: Admin):
    response = JSONResponse({"message": "Signed out"})
    end_session(response)
    return response


@router.post("/api/admin/password")
async def change_password(request: Request, body: PasswordChange, admin: Admin):
    await throttle(f"password:{admin['_id']}", 8, 900, "Too many attempts. Wait 15 minutes, then try again")
    if not verify_password(body.current_password, admin["password_hash"]):
        raise HTTPException(422, "The current password is not correct")
    await get_db().admins.update_one(
        {"_id": admin["_id"]},
        {"$set": {"password_hash": hash_password(body.new_password)}, "$inc": {"session_version": 1}},
    )
    updated = await get_db().admins.find_one({"_id": admin["_id"]})
    response = JSONResponse({"csrf": csrf_token(updated)})
    start_session(response, request, updated, remember=False)  # every other device is signed out
    return response


def _admin_view(doc: dict) -> dict:
    return serialize({k: doc.get(k) for k in ("_id", "name", "email", "role", "created_at", "last_login_at")})


@router.get("/api/admin/admins")
async def list_admins(_: Admin):
    return [_admin_view(a) async for a in get_db().admins.find().sort("created_at", 1)]


@router.post("/api/admin/admins", status_code=201)
async def add_admin(body: AdminIn, _: Owner):
    doc = {
        "name": body.name, "email": body.email.lower(), "password_hash": hash_password(body.password),
        "role": "editor", "session_version": 1, "created_at": utcnow(),
    }
    try:
        await get_db().admins.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(409, "Someone with that email already has access") from None
    return _admin_view(doc)


@router.delete("/api/admin/admins/{admin_id}")
async def remove_admin(admin_id: str, admin: Owner):
    if str(admin["_id"]) == admin_id:
        raise HTTPException(409, "You cannot remove your own access")
    result = await get_db().admins.delete_one({"_id": object_id(admin_id), "role": {"$ne": "owner"}})
    if not result.deleted_count:
        raise HTTPException(404, "That person no longer has access")
    return {"message": "Access removed"}
