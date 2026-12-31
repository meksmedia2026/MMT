"""Slugs and safe rendering of plain text written in the dashboard."""
import re
import unicodedata

from markupsafe import Markup, escape


def slugify(value: str, fallback: str = "item") -> str:
    ascii_text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")[:80].strip("-") or fallback


async def unique_slug(collection, value: str, exclude_id=None) -> str:
    base = slugify(value)
    slug, n = base, 2
    while await collection.find_one({"$or": [{"slug": slug}, {"old_slugs": slug}], "_id": {"$ne": exclude_id}}, {"_id": 1}):
        slug, n = f"{base}-{n}", n + 1
    return slug


def rich_text(value: str) -> Markup:
    """Paragraphs, '## ' headings and '- ' bullets. Everything else is escaped."""
    html: list[str] = []
    for block in re.split(r"\n\s*\n", (value or "").replace("\r\n", "\n").strip()):
        paragraph: list[str] = []
        bullets: list[str] = []

        def flush() -> None:
            if paragraph:
                html.append(f"<p>{'<br>'.join(paragraph)}</p>")
                paragraph.clear()
            if bullets:
                html.append("<ul>" + "".join(f"<li>{b}</li>" for b in bullets) + "</ul>")
                bullets.clear()

        for line in block.split("\n"):
            line = line.strip()
            if line.startswith("## "):
                flush()
                html.append(f"<h2>{escape(line[3:])}</h2>")
            elif line.startswith("- "):
                if paragraph:
                    flush()
                bullets.append(str(escape(line[2:])))
            elif line:
                if bullets:
                    flush()
                paragraph.append(str(escape(line)))
        flush()
    return Markup("".join(html))


def excerpt(value: str, limit: int = 155) -> str:
    text = re.sub(r"\s+", " ", re.sub(r"(^|\n)(## |- )", " ", value or "")).strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
