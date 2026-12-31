"""Every editable text on the public pages. The dashboard builds its page editor from this list."""

T, A, I, L = "text", "textarea", "image", "list"


def _seo(name: str) -> list[dict]:
    return [
        {"key": "seo_title", "label": "Search result title", "type": T, "group": "Search engines",
         "hint": f"Shown as the blue link for the {name} page. Aim for 30 to 60 characters."},
        {"key": "seo_description", "label": "Search result description", "type": A, "group": "Search engines",
         "hint": "Aim for 70 to 160 characters."},
    ]


def _heading(intro: str = "Introduction") -> list[dict]:
    return [
        {"key": "title", "label": "Main heading", "type": T, "group": "Heading"},
        {"key": "intro", "label": intro, "type": A, "group": "Heading"},
    ]


PAGES: dict[str, dict] = {
    "home": {
        "name": "Home",
        "path": "/",
        "fields": [
            {"key": "hero_title", "label": "Main heading", "type": T, "group": "Opening"},
            {"key": "hero_text", "label": "Text under the heading", "type": A, "group": "Opening"},
            {"key": "hero_image", "label": "Background photo", "type": I, "group": "Opening"},
            {"key": "system_title", "label": "Heading", "type": T, "group": "How it connects"},
            {"key": "system_text", "label": "Text", "type": A, "group": "How it connects"},
            {"key": "services_title", "label": "Heading", "type": T, "group": "Services"},
            {"key": "work_title", "label": "Heading", "type": T, "group": "Recent work"},
            {"key": "work_text", "label": "Text", "type": A, "group": "Recent work"},
            {"key": "process_title", "label": "Heading", "type": T, "group": "How we work"},
            {"key": "process", "label": "Steps", "type": L, "group": "How we work",
             "columns": [{"key": "title", "label": "Step"}, {"key": "text", "label": "What happens"}]},
            {"key": "stats", "label": "Figures", "type": L, "group": "Figures",
             "hint": "Only add figures you can prove. The strip stays hidden while this is empty.",
             "columns": [{"key": "value", "label": "Figure"}, {"key": "label", "label": "What it counts"}]},
            {"key": "faq_title", "label": "Heading", "type": T, "group": "Questions"},
            {"key": "quote_title", "label": "Heading", "type": T, "group": "Request a quote"},
            {"key": "quote_text", "label": "Text", "type": A, "group": "Request a quote"},
            *_seo("home"),
        ],
    },
    "about": {
        "name": "About",
        "path": "/about",
        "fields": [
            *_heading(),
            {"key": "image", "label": "Photo", "type": I, "group": "Heading"},
            {"key": "mission", "label": "Our mission", "type": A, "group": "Story"},
            {"key": "vision", "label": "Our vision", "type": A, "group": "Story"},
            {"key": "history", "label": "Our history", "type": A, "group": "Story",
             "hint": "When and why the company started. Hidden while empty."},
            {"key": "values_title", "label": "Heading", "type": T, "group": "How we work"},
            {"key": "values", "label": "Points", "type": L, "group": "How we work",
             "columns": [{"key": "title", "label": "Point"}, {"key": "text", "label": "Explanation"}]},
            {"key": "team_title", "label": "Team heading", "type": T, "group": "Team"},
            *_seo("About"),
        ],
    },
    "services": {"name": "Services", "path": "/services", "fields": [*_heading(), *_seo("Services")]},
    "gallery": {"name": "Gallery", "path": "/gallery", "fields": [*_heading(), *_seo("Gallery")]},
    "testimonials": {"name": "Testimonials", "path": "/testimonials",
                     "fields": [*_heading(), *_seo("Testimonials")]},
    "submit-testimonials": {"name": "Leave a review", "path": "/submit-testimonials",
                            "fields": [*_heading(), *_seo("Leave a review")]},
    "faqs": {"name": "Questions", "path": "/faqs", "fields": [*_heading(), *_seo("Questions")]},
    "request-quote": {"name": "Request a quote", "path": "/request-quote",
                      "fields": [*_heading(), *_seo("Request a quote")]},
    "contact": {"name": "Contact", "path": "/contact", "fields": [*_heading(), *_seo("Contact")]},
    "privacy": {"name": "Privacy", "path": "/privacy",
                "fields": [*_heading(), {"key": "body", "label": "Policy", "type": A, "group": "Policy",
                                         "hint": "Start a line with ## for a heading and - for a bullet."},
                           *_seo("Privacy")]},
}
