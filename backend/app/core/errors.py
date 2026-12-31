"""JSON errors for the API and a branded page for everything else."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.logging import get_logger
from app.core.templating import render_error

log = get_logger("errors")


def _field_name(error: dict) -> str:
    parts = [str(p) for p in error["loc"] if p not in ("body", "query", "path")]
    return ".".join(parts)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        if request.url.path.startswith("/api"):
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers)
        return await render_error(request, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        fields = {_field_name(e): e["msg"].removeprefix("Value error, ") for e in exc.errors()}
        if request.url.path.startswith("/api"):
            first = next(iter(fields.items()), ("", "Please check the form"))
            detail = first[1] if not first[0] else f"{first[0].replace('_', ' ').replace('.', ' ')}: {first[1]}"
            return JSONResponse({"detail": detail, "fields": fields}, status_code=422)
        return await render_error(request, 404)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        log.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
        if request.url.path.startswith("/api"):
            return JSONResponse({"detail": "Something went wrong on our side. Please try again"}, status_code=500)
        return await render_error(request, 500)
