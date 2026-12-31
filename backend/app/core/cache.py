"""Read-through cache for public content. Uses Redis when configured, otherwise reads go straight to MongoDB."""
import json
from collections.abc import Awaitable, Callable
from typing import Any

from redis import asyncio as aioredis
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger("cache")
PREFIX = "mmt:"
KEYS = ("settings", "pages", "services", "faqs", "team", "testimonials", "media")
_redis: aioredis.Redis | None = None


async def connect() -> None:
    global _redis
    settings = get_settings()
    url = settings.upstash_redis_url
    if not url:
        return
    if url.startswith("redis://") and ".upstash.io" in url:
        url = "rediss://" + url[len("redis://"):]  # Upstash accepts encrypted connections only
    options: dict[str, Any] = {"decode_responses": True, "socket_connect_timeout": 5, "socket_timeout": 3}
    if settings.upstash_redis_token:
        options["password"] = settings.upstash_redis_token
    client = aioredis.Redis.from_url(url, **options)
    try:
        await client.ping()
        _redis = client
        await invalidate(*KEYS)
        log.info("Redis cache connected")
    except (RedisError, OSError) as exc:
        await client.aclose()
        log.warning("Redis unavailable, continuing without a cache: %s", type(exc).__name__)


async def close() -> None:
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None


def is_connected() -> bool:
    return _redis is not None


async def get_or_load(key: str, loader: Callable[[], Awaitable[Any]], ttl: int = 600) -> Any:
    if _redis is not None:
        try:
            cached = await _redis.get(PREFIX + key)
            if cached is not None:
                return json.loads(cached)
        except (RedisError, OSError) as exc:
            log.warning("Cache read failed: %s", type(exc).__name__)
    value = await loader()
    if _redis is not None:
        try:
            await _redis.set(PREFIX + key, json.dumps(value), ex=ttl)
        except (RedisError, OSError) as exc:
            log.warning("Cache write failed: %s", type(exc).__name__)
    return value


async def invalidate(*keys: str) -> None:
    if _redis is None or not keys:
        return
    try:
        await _redis.delete(*(PREFIX + key for key in keys))
    except (RedisError, OSError) as exc:
        log.warning("Cache invalidation failed: %s", type(exc).__name__)
