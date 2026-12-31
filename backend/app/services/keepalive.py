"""Pings the addresses in PING_PLATFORMS (name=url;seconds, separated by commas) so the host stays awake."""
import asyncio
import time

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger("keepalive")


def targets() -> list[tuple[str, str, int]]:
    result = []
    for entry in filter(None, (e.strip() for e in get_settings().ping_platforms.split(","))):
        try:
            address, interval = entry.rsplit(";", 1)
            name, url = address.split("=", 1)
            result.append((name.strip(), url.strip(), max(60, int(interval))))
        except ValueError:
            log.error("PING_PLATFORMS entry ignored, expected name=url;seconds")
    return result


async def run() -> None:
    due = {name: 0.0 for name, _, _ in targets()}
    async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
        while True:
            for name, url, interval in targets():
                if time.monotonic() >= due[name]:
                    due[name] = time.monotonic() + interval
                    try:
                        response = await client.get(url)
                        if response.status_code >= 400:
                            log.warning("Ping %s answered %s", name, response.status_code)
                    except (httpx.HTTPError, httpx.InvalidURL) as exc:
                        log.warning("Ping %s failed: %s", name, type(exc).__name__)
            await asyncio.sleep(30)
