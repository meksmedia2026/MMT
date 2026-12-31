"""Meks Media Tech website and dashboard. Run from backend/: uvicorn app.main:app"""
import asyncio
import sys
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app.core import cache, database
from app.core.config import STATIC_DIR, ConfigurationError, get_settings
from app.core.errors import register_error_handlers
from app.core.logging import get_logger
from app.core.middleware import CachedStaticFiles, register_middleware
from app.routes import (
    admin_content, admin_leads, admin_quotations, admin_settings, auth, brand, crawlers, public_api, public_pages,
)
from app.services import keepalive, seed, storage

log = get_logger("app")

try:
    get_settings()
except ConfigurationError as problem:
    sys.exit(f"The website cannot start: {problem}. Set it in the hosting dashboard under Environment, then redeploy.")


@asynccontextmanager
async def lifespan(_: FastAPI):
    await database.check_connection()
    await database.ensure_indexes()
    await cache.connect()
    await seed.seed_content()
    await seed.ensure_owner()
    storage.configure()
    task = asyncio.create_task(keepalive.run()) if keepalive.targets() else None
    log.info("Meks Media Tech is ready")
    yield
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
    await cache.close()
    await database.close_db()


app = FastAPI(
    title="Meks Media Tech", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None,
    max_body_size=storage.MAX_VIDEO + 5 * storage.MB,
)
register_middleware(app)
register_error_handlers(app)
app.mount("/static", CachedStaticFiles(directory=STATIC_DIR), name="static")
for module in (brand, public_pages, public_api, auth, admin_content, admin_leads, admin_quotations, admin_settings):
    app.include_router(module.router)
app.include_router(admin_quotations.private_links)
app.include_router(crawlers.router)
