"""First-start setup: initial content and the first administrator."""
import secrets

from app.core.config import get_settings
from app.core.database import get_db, utcnow
from app.core.logging import get_logger
from app.core.security import hash_password, sign
from app.data import initial_content as initial

log = get_logger("seed")


async def seed_content() -> None:
    db = get_db()
    marker = await db.settings.find_one_and_update(
        {"_id": "installation"}, {"$setOnInsert": {"created_at": utcnow()}}, upsert=True
    )
    if marker is not None:
        return
    try:
        await _insert_initial_content(db)
    except Exception:
        await db.settings.delete_one({"_id": "installation"})
        raise
    log.info("Initial website content created")


async def _insert_initial_content(db) -> None:
    now = utcnow()
    await db.settings.insert_many(
        [
            {"_id": "company", **initial.COMPANY},
            {"_id": "seo", **initial.SEO},
            {"_id": "notifications", **initial.NOTIFICATIONS},
            {"_id": "quotation", **initial.QUOTATION},
            {"_id": "indexnow", "key": secrets.token_hex(16)},
        ]
    )
    await db.pages.insert_many([{"_id": k, "fields": v, "updated_at": now} for k, v in initial.PAGES.items()])
    await db.services.insert_many(
        [
            {**service, "published": True, "order": i, "old_slugs": [], "created_at": now, "updated_at": now}
            for i, service in enumerate(initial.SERVICES)
        ]
    )
    await db.faqs.insert_many(
        [
            {"question": q, "answer": a, "service_id": "", "published": True, "order": i, "created_at": now, "updated_at": now}
            for i, (q, a) in enumerate(initial.FAQS)
        ]
    )


async def ensure_owner() -> None:
    """Create the owner from ADMIN_EMAIL and ADMIN_PASSWORD.

    Changing ADMIN_PASSWORD on the server later resets that owner's password on the next start, which is the
    recovery route when the password is forgotten.
    """
    settings = get_settings()
    db = get_db()
    email = settings.admin_email.strip().lower()
    password = settings.admin_password
    if not email or not password:
        if await db.admins.count_documents({}) == 0:
            log.warning("No administrator yet. Set ADMIN_EMAIL and ADMIN_PASSWORD and restart")
        return
    if "@" not in email:
        log.error("ADMIN_EMAIL is not an email address. No administrator was created or changed")
        return
    if len(password) < 10:
        log.error("ADMIN_PASSWORD must be at least 10 characters. No administrator was created or changed")
        return
    fingerprint = sign("admin-password", f"{email}:{password}")
    existing = await db.admins.find_one({"email": email})
    if existing and existing.get("env_fingerprint") == fingerprint:
        return
    await db.admins.update_one(
        {"email": email},
        {
            "$set": {"password_hash": hash_password(password), "env_fingerprint": fingerprint, "role": "owner"},
            "$inc": {"session_version": 1},
            "$setOnInsert": {"name": "Owner", "created_at": utcnow()},
        },
        upsert=True,
    )
    log.info("Owner account ready")
