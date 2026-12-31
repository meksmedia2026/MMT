"""Admin sessions, CSRF protection, password hashing and throttling."""
import hashlib
import hmac
from datetime import timedelta
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, Response
from pymongo import ReturnDocument

from app.core.config import get_settings
from app.core.database import get_db, object_id, utcnow

COOKIE_NAME = "mmt_session"
ALGORITHM = "HS256"
SESSION_HOURS = 12
REMEMBER_DAYS = 30


def hash_password(password: str) -> str:
    return bcrypt.hashpw(hashlib.sha256(password.encode()).hexdigest().encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(hashlib.sha256(password.encode()).hexdigest().encode(), hashed.encode())


def sign(purpose: str, value: str) -> str:
    return hmac.new(get_settings().secret_key.encode(), f"{purpose}:{value}".encode(), hashlib.sha256).hexdigest()


def is_secure(request: Request) -> bool:
    return request.url.scheme == "https" or get_settings().is_public_https


def start_session(response: Response, request: Request, admin: dict, remember: bool) -> None:
    lifetime = timedelta(days=REMEMBER_DAYS) if remember else timedelta(hours=SESSION_HOURS)
    token = jwt.encode(
        {"sub": str(admin["_id"]), "ver": admin["session_version"], "exp": utcnow() + lifetime, "iat": utcnow()},
        get_settings().secret_key,
        algorithm=ALGORITHM,
    )
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(lifetime.total_seconds()) if remember else None,
        httponly=True,
        secure=is_secure(request),
        samesite="lax",
        path="/",
    )


def end_session(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")


async def read_session(request: Request) -> dict | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    admin = await get_db().admins.find_one({"_id": object_id(payload["sub"])})
    if not admin or admin["session_version"] != payload["ver"]:
        return None
    return admin


def csrf_token(admin: dict) -> str:
    return sign("csrf", f"{admin['_id']}:{admin['session_version']}")


async def require_admin(request: Request) -> dict:
    admin = await read_session(request)
    if admin is None:
        raise HTTPException(status_code=401, detail="Please sign in again")
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        if not hmac.compare_digest(request.headers.get("x-csrf-token", ""), csrf_token(admin)):
            raise HTTPException(status_code=403, detail="Your session could not be confirmed. Reload the page and try again")
    return admin


async def require_owner(admin: Annotated[dict, Depends(require_admin)]) -> dict:
    if admin["role"] != "owner":
        raise HTTPException(status_code=403, detail="Only the owner can do this")
    return admin


Admin = Annotated[dict, Depends(require_admin)]
Owner = Annotated[dict, Depends(require_owner)]


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


async def throttle(key: str, limit: int, window_seconds: int, message: str) -> None:
    """Refuse the call once a key was used more than `limit` times inside the window."""
    db = get_db()
    now = utcnow()
    await db.throttles.delete_one({"_id": key, "expires_at": {"$lte": now}})
    record = await db.throttles.find_one_and_update(
        {"_id": key},
        {"$inc": {"count": 1}, "$setOnInsert": {"expires_at": now + timedelta(seconds=window_seconds)}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    if record["count"] > limit:
        raise HTTPException(status_code=429, detail=message)


async def clear_throttle(key: str) -> None:
    await get_db().throttles.delete_one({"_id": key})
