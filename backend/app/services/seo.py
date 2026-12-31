"""Page metadata and schema.org structured data."""
from dataclasses import dataclass, field

from app.data.nigeria import STATES
from app.services import brand
from app.services.images import resize
from app.services.text import excerpt


@dataclass
class PageMeta:
    title: str
    description: str
    canonical: str
    image: str = ""
    image_alt: str = ""
    type: str = "website"
    noindex: bool = False
    keywords: list[str] = field(default_factory=list)
    schema: list[dict] = field(default_factory=list)
    video: dict | None = None
    preload_image: str = ""


def absolute(base: str, url: str) -> str:
    return url if url.startswith("http") else f"{base}{url}"


def share_image(base: str, url: str, company: dict) -> str:
    chosen = url or company["share_image_url"] or brand.active().share_url
    return absolute(base, resize(chosen, 1200, 630, "jpg"))


def _clean(value):
    """Drop empty values so the structured data never claims something blank."""
    if isinstance(value, dict):
        return {k: v for k, v in ((k, _clean(v)) for k, v in value.items()) if v not in ("", None, [], {})}
    if isinstance(value, list):
        return [v for v in (_clean(v) for v in value) if v not in ("", None, [], {})]
    return value


def organization(base: str, company: dict, services: list[dict]) -> dict:
    located = bool(company["street"] and company["city"])
    areas = company["service_areas"] or STATES
    return _clean(
        {
            "@context": "https://schema.org",
            "@type": ["Organization", "Electrician"] if located else "Organization",
            "@id": f"{base}/#organization",
            "name": company["name"],
            "alternateName": company["alternate_names"],
            "legalName": company["name"] if company["registration_number"] else "",
            "url": f"{base}/",
            "logo": {"@type": "ImageObject", "url": absolute(base, brand.active().logo_url)},
            "image": share_image(base, "", company),
            "slogan": company["tagline"],
            "description": company["description"],
            "telephone": company["phone"],
            "email": company["email"],
            "foundingDate": company["founded_year"],
            "address": {
                "@type": "PostalAddress",
                "streetAddress": company["street"],
                "addressLocality": company["city"],
                "addressRegion": company["state"],
                "postalCode": company["postal_code"],
                "addressCountry": "NG",
            },
            "geo": {"@type": "GeoCoordinates", "latitude": company["latitude"], "longitude": company["longitude"]}
            if company["latitude"] and company["longitude"] else "",
            "areaServed": [{"@type": "Country", "name": "Nigeria"}]
            + [{"@type": "AdministrativeArea", "name": f"{s}, Nigeria"} for s in areas],
            "sameAs": [company[k] for k in ("facebook", "instagram", "x", "youtube", "tiktok", "linkedin", "google_business")],
            "contactPoint": {
                "@type": "ContactPoint", "contactType": "sales", "telephone": company["phone"],
                "email": company["email"], "areaServed": "NG", "availableLanguage": "en",
            },
            "knowsAbout": sorted({k for s in services for k in s["keywords"]}),
            "hasOfferCatalog": {
                "@type": "OfferCatalog",
                "name": f"{company['name']} services",
                "itemListElement": [
                    {"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["title"], "url": f"{base}/services/{s['slug']}"}}
                    for s in services
                ],
            },
        }
    )


def website(base: str, company: dict) -> dict:
    return _clean(
        {
            "@context": "https://schema.org", "@type": "WebSite", "@id": f"{base}/#website", "url": f"{base}/",
            "name": company["name"], "alternateName": company["alternate_names"], "inLanguage": "en-NG",
            "publisher": {"@id": f"{base}/#organization"},
        }
    )


def breadcrumbs(base: str, trail: list[tuple[str, str]]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": f"{base}{path}"}
            for i, (name, path) in enumerate([("Home", "/"), *trail], 1)
        ],
    }


def web_page(base: str, path: str, meta: PageMeta, kind: str = "WebPage", modified: str = "") -> dict:
    return _clean(
        {
            "@context": "https://schema.org", "@type": kind, "@id": f"{base}{path}#page", "url": f"{base}{path}",
            "name": meta.title, "description": meta.description, "inLanguage": "en-NG", "dateModified": modified,
            "isPartOf": {"@id": f"{base}/#website"}, "about": {"@id": f"{base}/#organization"},
        }
    )


def service_schema(base: str, service: dict, company: dict) -> dict:
    areas = company["service_areas"]
    return _clean(
        {
            "@context": "https://schema.org", "@type": "Service", "@id": f"{base}/services/{service['slug']}#service",
            "name": service["title"], "serviceType": service["title"], "category": service["category"],
            "description": service["seo_description"] or service["summary"] or excerpt(service["description"]),
            "url": f"{base}/services/{service['slug']}",
            "image": absolute(base, service["cover_url"]) if service["cover_url"] else "",
            "provider": {"@id": f"{base}/#organization"},
            "areaServed": [{"@type": "AdministrativeArea", "name": f"{a}, Nigeria"} for a in areas]
            or {"@type": "Country", "name": "Nigeria"},
        }
    )


def faq_schema(faqs: list[dict]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["question"], "acceptedAnswer": {"@type": "Answer", "text": f["answer"]}}
            for f in faqs
        ],
    }


def iso_duration(seconds: float | None) -> str:
    if not seconds:
        return ""
    minutes, rest = divmod(max(1, round(seconds)), 60)
    return f"PT{minutes}M{rest}S" if minutes else f"PT{rest}S"


def media_description(item: dict) -> str:
    """The text written for the job, completed with title, place and company when it is short or missing."""
    text = excerpt(item["description"], 300)
    if len(text) >= 90:
        return text
    place = f" in {item['location']}" if item["location"] else ""
    kind = "video" if item["type"] == "video" else "photo"
    if text and text[-1] not in ".!?…":
        text += "."
    return f"{text} {item['title']}{place}: installation {kind} by Meks Media Tech (MMT), Nigeria.".strip()


def media_schema(base: str, item: dict, company: dict) -> dict:
    page = f"{base}/gallery/{item['slug']}"
    common = {
        "@context": "https://schema.org", "@id": f"{page}#media", "name": item["title"],
        "description": media_description(item), "contentUrl": item["url"], "uploadDate": item["created_at"],
        "width": item.get("width"), "height": item.get("height"),
        "contentLocation": {"@type": "Place", "name": f"{item['location']}, Nigeria"} if item["location"] else "",
        "creator": {"@id": f"{base}/#organization"}, "publisher": {"@id": f"{base}/#organization"},
    }
    if item["type"] == "video":
        return _clean({**common, "@type": "VideoObject", "thumbnailUrl": [item["thumbnail"]],
                       "duration": iso_duration(item.get("duration")), "mainEntityOfPage": page})
    return _clean({**common, "@type": "ImageObject", "caption": item["alt"] or item["title"],
                   "creditText": company["name"], "copyrightNotice": company["name"],
                   "acquireLicensePage": f"{base}/contact", "representativeOfPage": True})
