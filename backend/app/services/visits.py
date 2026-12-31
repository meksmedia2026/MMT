"""First-party page view counts. Stores a number per page and day, never anything about the visitor."""
import re
from datetime import timedelta

from fastapi import Request
from starlette.responses import Response

from app.core.database import get_db, utcnow
from app.core.logging import get_logger
from app.core.security import COOKIE_NAME

log = get_logger("visits")
BOTS = re.compile(r"bot|crawl|spider|slurp|preview|monitor|uptime|facebookexternalhit|curl|wget|python|lighthouse", re.I)


def should_count(request: Request, response: Response) -> bool:
    return (
        request.method == "GET"
        and response.status_code == 200
        and response.headers.get("content-type", "").startswith("text/html")
        and COOKIE_NAME not in request.cookies
        and not BOTS.search(request.headers.get("user-agent", "bot"))
    )


async def record_visit(path: str) -> None:
    try:
        await get_db().visits.update_one(
            {"day": utcnow().strftime("%Y-%m-%d"), "path": path[:200]}, {"$inc": {"views": 1}}, upsert=True
        )
    except Exception as exc:  # a failed count must never affect the page
        log.warning("Visit not counted: %s", type(exc).__name__)


async def visit_summary(days: int = 30) -> dict:
    db = get_db()
    today = utcnow().date()
    start = today - timedelta(days=days - 1)
    previous = start - timedelta(days=days)
    by_day: dict[str, int] = {}
    async for row in await db.visits.aggregate(
        [
            {"$match": {"day": {"$gte": previous.isoformat()}}},
            {"$group": {"_id": "$day", "views": {"$sum": "$views"}}},
        ]
    ):
        by_day[row["_id"]] = row["views"]
    pages = [
        {"path": row["_id"], "views": row["views"]}
        async for row in await db.visits.aggregate(
            [
                {"$match": {"day": {"$gte": start.isoformat()}}},
                {"$group": {"_id": "$path", "views": {"$sum": "$views"}}},
                {"$sort": {"views": -1}},
                {"$limit": 6},
            ]
        )
    ]
    series = [
        {"day": (start + timedelta(days=i)).isoformat(), "views": by_day.get((start + timedelta(days=i)).isoformat(), 0)}
        for i in range(days)
    ]
    before = sum(v for d, v in by_day.items() if d < start.isoformat())
    return {"series": series, "total": sum(s["views"] for s in series), "previous_total": before, "pages": pages}
