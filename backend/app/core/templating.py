"""Jinja setup and page rendering shared by all public pages."""
from datetime import date, datetime

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.core.config import TEMPLATES_DIR, get_settings
from app.core.vite import vite_asset, vite_scripts, vite_styles
from app.services import brand, images
from app.services.content import services, site_settings
from app.services.text import excerpt, rich_text

templates = Jinja2Templates(directory=TEMPLATES_DIR)
templates.env.trim_blocks = True
templates.env.lstrip_blocks = True


def nice_date(value: str | datetime | date) -> str:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return value
    return f"{value.day} {value:%B %Y}"


def digits(value: str) -> str:
    return "".join(c for c in value if c.isdigit())


templates.env.globals.update(
    vite_asset=vite_asset, vite_styles=vite_styles, vite_scripts=vite_scripts, resize=images.resize, srcset=images.srcset,
    current_year=lambda: date.today().year, brand=brand.active,
)
templates.env.filters.update(rich_text=rich_text, excerpt=excerpt, nice_date=nice_date, digits=digits)


def base_url(request: Request) -> str:
    return get_settings().base_url or str(request.base_url).rstrip("/")


async def render(request: Request, template: str, meta, status_code: int = 200, **context) -> HTMLResponse:
    settings = await site_settings()
    return templates.TemplateResponse(
        request,
        template,
        {
            "meta": meta,
            "company": settings["company"],
            "seo": settings["seo"],
            "nav_services": await services(),
            "path": request.url.path,
            **context,
        },
        status_code=status_code,
    )


ERROR_TEXT = {
    404: ("We can't find that page", "It may have moved, or the address may be mistyped."),
    403: ("This page is private", "Sign in with an account that has access."),
    500: ("Something went wrong on our side", "Please try again in a moment. If it keeps happening, call or message us."),
}


async def render_error(request: Request, status_code: int) -> HTMLResponse:
    from app.services.seo import PageMeta

    title, text = ERROR_TEXT.get(status_code, ERROR_TEXT[500] if status_code >= 500 else ERROR_TEXT[404])
    try:
        meta = PageMeta(title=f"{title} | Meks Media Tech", description=text, canonical="", noindex=True)
        return await render(request, "pages/error.html", meta, status_code, title=title, text=text)
    except Exception:  # the database itself may be the problem
        html = templates.get_template("pages/offline.html").render(title=title, text=text)
        return HTMLResponse(html, status_code=status_code)
