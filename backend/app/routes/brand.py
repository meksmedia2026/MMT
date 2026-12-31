"""Serves the logo, icons and share picture made from the one logo source."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from app.services import brand, content

router = APIRouter(include_in_schema=False)
GET = ["GET", "HEAD"]
TYPES = {"png": "image/png", "jpg": "image/jpeg", "ico": "image/x-icon"}


async def _file(name: str, version: str) -> Response:
    await content.site_settings()
    current = brand.active()
    data = await run_in_threadpool(current.file, name)
    if data is None:
        raise HTTPException(404)
    lasting = version == current.version
    return Response(data, media_type=TYPES[name.rsplit(".", 1)[1]], headers={
        "Cache-Control": "public, max-age=31536000, immutable" if lasting else "public, max-age=3600",
    })


@router.api_route("/brand/{name}", methods=GET)
async def brand_file(name: str, request: Request):
    return await _file(name, request.query_params.get("v", ""))


@router.api_route("/favicon.ico", methods=GET)
async def favicon():
    return await _file("favicon.ico", "")


@router.api_route("/apple-touch-icon.png", methods=GET)
async def apple_icon():
    return await _file("icon-180.png", "")
