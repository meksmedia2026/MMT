"""Resolves the hashed files Vite writes to static/dist from its manifest."""
import json
from functools import lru_cache

from markupsafe import Markup

from app.core.config import DIST_DIR

BASE = "/static/dist/"


@lru_cache
def _manifest() -> dict:
    path = DIST_DIR / ".vite" / "manifest.json"
    if not path.exists():
        raise RuntimeError("Frontend files are missing. Run 'npm ci && npm run build' inside backend/")
    return json.loads(path.read_text(encoding="utf-8"))


def _collect(entry: str) -> tuple[list[str], list[str]]:
    manifest = _manifest()
    styles: list[str] = []
    preloads: list[str] = []
    seen: set[str] = set()

    def walk(key: str) -> None:
        if key in seen:
            return
        seen.add(key)
        chunk = manifest[key]
        for imported in chunk.get("imports", []):
            walk(imported)
            preloads.append(manifest[imported]["file"])
        styles.extend(css for css in chunk.get("css", []) if css not in styles)

    walk(entry)
    return styles, preloads


def vite_styles(entry: str) -> Markup:
    styles, _ = _collect(entry)
    return Markup("\n".join(f'<link rel="stylesheet" href="{BASE}{css}">' for css in styles))


def vite_scripts(entry: str) -> Markup:
    _, preloads = _collect(entry)
    tags = [f'<link rel="modulepreload" href="{BASE}{file}">' for file in preloads]
    tags.append(f'<script type="module" src="{BASE}{_manifest()[entry]["file"]}"></script>')
    return Markup("\n".join(tags))


def vite_asset(source: str) -> str:
    """Address of a file that Vite copied and renamed, such as a font."""
    return BASE + _manifest()[source]["file"]
