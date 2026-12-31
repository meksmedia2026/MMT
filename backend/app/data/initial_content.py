"""Content written to the database once, on the first start with an empty database.

Company name, tagline, contact handles and the six services come from the original MMT website.
After the first start the database is the only source: edits and deletions made in the dashboard are final.
"""

IMG = "/static/images/services/"
SUFFIX = "-meks-media-tech-nigeria-1536.webp"

COMPANY = {
    "name": "Meks Media Tech",
    "short_name": "MMT",
    "tagline": "Professional Solar, CCTV and Satellite Solutions",
    "description": "Meks Media Tech (MMT) installs solar power, inverters, CCTV, DSTV, GOTV and electrical wiring for homes and businesses across Nigeria.",
    "alternate_names": ["MMT", "MeksMediaTech", "Meks Media", "Meks Media Technology", "MMT Nigeria"],
    "phone": "+234 703 816 4548",
    "phone_alt": "",
    "whatsapp": "+234 703 816 4548",
    "email": "",
    "street": "", "city": "", "state": "", "postal_code": "", "latitude": "", "longitude": "",
    "hours": "", "registration_number": "", "founded_year": "",
    "service_areas": [],
    "instagram": "https://instagram.com/meksmediatech",
    "facebook": "https://facebook.com/meksmediatech",
    "x": "", "youtube": "", "tiktok": "", "linkedin": "", "google_business": "",
    "logo_url": "", "icon_url": "", "share_image_url": "",
}

SEO = {
    "google_verification": "", "bing_verification": "", "yandex_verification": "",
    "keywords": [
        "Meks Media Tech", "MeksMediaTech", "Meks Media", "MMT", "solar installation Nigeria",
        "inverter installation Nigeria", "CCTV installation Nigeria", "DSTV installer", "GOTV installation",
        "electrical wiring Nigeria",
    ],
    "allow_ai_crawlers": True,
}

NOTIFICATIONS = {"recipient": "", "notify_messages": True, "notify_quote_requests": True, "notify_testimonials": True}

QUOTATION = {
    "prefix": "MMT", "vat_enabled": False, "vat_rate": "7.5", "validity_days": 14,
    "payment_terms": "", "warranty": "", "notes": "", "bank_name": "", "account_name": "", "account_number": "",
    "signatory_name": "", "signatory_title": "", "tax_id": "",
}

SERVICES = [
    {
        "title": "Solar Installation", "slug": "solar-installation", "category": "Energy", "icon": "sun",
        "summary": "Rooftop solar systems planned around what you actually run, from a few lights and a fridge to a whole building.",
        "description": "A solar system only works well when it matches the load behind it. We start with the appliances you need to keep on and how long they run, then work out the panel, inverter and battery sizes from there.\n\nPanels go on rails fixed to the roof structure, positioned for sun and kept clear of shade. Cabling runs in conduit to the inverter, with protection on both the panel side and the building side.\n\nBefore we leave, we switch the system on with you, show you how to read the inverter and explain what to do when the weather is dull or the grid goes off.",
        "features": ["Load assessment and system sizing", "Panel mounting on tiled, long-span or concrete roofs", "Charge controller or hybrid inverter connection", "Surge protection, isolation and earthing", "Cleaning, checks and repair of existing systems"],
        "cover_url": f"{IMG}solar-panel-installation{SUFFIX}",
        "cover_alt": "Technician tightening a clamp on rooftop solar panels at sunset",
        "seo_title": "Solar Installation in Nigeria | Meks Media Tech",
        "seo_description": "Solar panel installation for homes and businesses across Nigeria. Meks Media Tech sizes, mounts and connects your solar system. Request a quote.",
        "keywords": ["solar installation", "solar panel installer Nigeria", "home solar system", "solar maintenance"],
    },
    {
        "title": "Inverter Installation", "slug": "inverter-installation", "category": "Energy", "icon": "battery-charging",
        "summary": "Inverter and battery backup that takes over when the grid drops, wired to the circuits that matter.",
        "description": "An inverter keeps chosen circuits running when public power fails. We help you decide which rooms and appliances to protect, then size the inverter and batteries for the hours you need.\n\nWe mount the equipment where it can stay cool and dry, separate the backed-up circuits at the distribution board and fit the right breakers and cable sizes.\n\nWe also service systems other people installed: checking batteries, loose terminals, overloads and charging faults.",
        "features": ["Backup circuits separated at the distribution board", "Lithium and tubular battery banks", "Battery health and load checks", "Changeover and protection devices", "Upgrades ready for solar later"],
        "cover_url": f"{IMG}inverter-battery-installation{SUFFIX}",
        "cover_alt": "Wall-mounted hybrid inverter above a stacked battery bank",
        "seo_title": "Inverter and Battery Installation in Nigeria | Meks Media Tech",
        "seo_description": "Inverter and battery installation, repair and upgrades across Nigeria. Keep key circuits running when power fails. Get a quote from Meks Media Tech.",
        "keywords": ["inverter installation", "inverter battery Nigeria", "power backup", "inverter repair"],
    },
    {
        "title": "CCTV Setup", "slug": "cctv-setup", "category": "Security", "icon": "cctv",
        "summary": "Cameras placed to cover gates, stock and blind spots, with recording and live viewing on your phone.",
        "description": "Good camera coverage begins with a walk around the property. We look at entrances, approach routes, lighting and places a person could stand unseen, then agree the camera positions with you.\n\nWe run and hide the cabling, set up the recorder and storage, and connect the system to your phone so you can check in from anywhere with internet access.\n\nYou keep the passwords. We show you how to play back footage, export a clip and add another viewer.",
        "features": ["Site survey and camera positioning", "Dome, bullet and pan-tilt cameras", "Recorder, storage and remote viewing setup", "Backup power for cameras and recorder", "Repairs and upgrades of older systems"],
        "cover_url": f"{IMG}cctv-camera-installation{SUFFIX}",
        "cover_alt": "Dome and bullet CCTV cameras on the corner of a perimeter wall at dusk",
        "seo_title": "CCTV Installation in Nigeria | Meks Media Tech",
        "seo_description": "CCTV camera installation for homes, shops and offices across Nigeria, with recording and phone viewing. Request a quote from Meks Media Tech.",
        "keywords": ["CCTV installation", "security camera installer Nigeria", "CCTV setup", "remote CCTV viewing"],
    },
    {
        "title": "DSTV Installation", "slug": "dstv-installation", "category": "Entertainment", "icon": "satellite-dish",
        "summary": "Dish mounting, alignment and decoder setup, including extra viewing points in other rooms.",
        "description": "A weak signal is usually a dish that has moved, a poor joint or tired cable. We mount the dish on a firm point, align it with a signal meter and seal every outdoor connection.\n\nWe connect the decoder, run cable neatly to each television and set up extra viewing points where you want them.\n\nIf your picture freezes or disappears when it rains, we can trace the fault and put it right.",
        "features": ["New dish mounting and alignment", "Decoder connection and setup", "Extra viewing points", "Signal fault finding", "Moving a dish to a new address"],
        "cover_url": f"{IMG}dstv-satellite-dish-installation{SUFFIX}",
        "cover_alt": "Technician aligning a satellite dish with a signal meter",
        "seo_title": "DSTV Installation and Dish Alignment | Meks Media Tech",
        "seo_description": "DSTV dish installation, alignment, decoder setup and signal repair across Nigeria by Meks Media Tech. Send us your location for a quote.",
        "keywords": ["DSTV installation", "DSTV installer near me", "satellite dish alignment", "DSTV signal repair"],
    },
    {
        "title": "GOTV Installation", "slug": "gotv-installation", "category": "Entertainment", "icon": "tv",
        "summary": "Aerial placement and decoder setup for a steady picture, tuned and tested before we leave.",
        "description": "GOTV depends on where the aerial sits and which way it faces. We test positions around the building and fix the aerial where the signal is strongest.\n\nThen we connect the decoder, tune the channels and tidy the cable run so nothing is left hanging.\n\nAlready have GOTV but losing channels? We check the aerial, cable and connectors and tell you what needs changing.",
        "features": ["Indoor and outdoor aerials", "Decoder connection and tuning", "Signal testing by position", "Cable replacement and tidying", "Connection to a second television"],
        "cover_url": f"{IMG}gotv-installation{SUFFIX}",
        "cover_alt": "Family watching a wall-mounted television with an outdoor aerial visible through the window",
        "seo_title": "GOTV Installation and Tuning | Meks Media Tech",
        "seo_description": "GOTV aerial installation, decoder setup and tuning across Nigeria. Meks Media Tech tests the signal before leaving. Request a visit.",
        "keywords": ["GOTV installation", "GOTV aerial", "GOTV decoder setup", "GOTV signal problem"],
    },
    {
        "title": "Electrical Wiring", "slug": "electrical-wiring", "category": "Electrical", "icon": "cable",
        "summary": "New wiring, rewiring and distribution boards, laid out and labelled so the next person can follow them.",
        "description": "Everything else we install depends on sound wiring. We wire new buildings, rewire older ones and correct boards that have been extended too many times.\n\nCircuits are split sensibly between lighting, sockets and heavy appliances, each with the right cable size and breaker. Boards are labelled so a fault can be isolated quickly.\n\nWe test continuity, polarity and earthing before we energise the installation.",
        "features": ["Wiring for new buildings", "Rewiring and fault correction", "Distribution boards and breakers", "Earthing and surge protection", "Lighting, sockets and appliance points"],
        "cover_url": f"{IMG}electrical-wiring-distribution-board{SUFFIX}",
        "cover_alt": "Electrician wiring an organised distribution board",
        "seo_title": "Electrical Wiring Services in Nigeria | Meks Media Tech",
        "seo_description": "Electrical wiring, rewiring and distribution boards for homes and businesses across Nigeria. Request a quote from Meks Media Tech.",
        "keywords": ["electrical wiring", "electrician Nigeria", "house rewiring", "distribution board installation"],
    },
]

FAQS = [
    ("What does Meks Media Tech do?", "Meks Media Tech, also known as MMT or Meks Media, installs solar power, inverters and batteries, CCTV, DSTV, GOTV and electrical wiring for homes and businesses."),
    ("Which parts of Nigeria do you cover?", "We take on installations across Nigeria. Choose your state on the quote form and we will confirm the visit when we reply."),
    ("How do I get a price?", "Send the quote form with your state, the service you need and a few details about the job. We review it and send back an itemised quotation listing materials, quantities and prices."),
    ("Can you inspect the site first?", "Yes. Tick Site Inspection under additional requirements on the quote form. An inspection helps us size solar and inverter systems and choose camera positions."),
    ("Can I choose an installation date?", "Yes. Add your preferred date on the quote form. We confirm the date once the quotation is agreed."),
]

PAGES = {
    "home": {
        "hero_title": "Power, security and signal, installed properly.",
        "hero_text": "Meks Media Tech installs solar, inverters, CCTV and satellite systems for homes and businesses across Nigeria.",
        "hero_image": "/static/images/meks-media-tech-solar-installers-nigeria-1536.webp",
        "system_title": "One team for the whole system",
        "system_text": "Panels feed the inverter, the inverter charges the battery, and the board shares clean power with your lights, cameras and television. We fit every part, so nothing falls between two contractors.",
        "services_title": "What we install",
        "work_title": "Recent work",
        "work_text": "Photos and videos from our own installations.",
        "process_title": "From first message to switch-on",
        "process": [
            {"title": "Tell us what you need", "text": "Send the quote form or a WhatsApp message with your state and the job."},
            {"title": "We size the job", "text": "We go through your load, layout and access, and inspect the site when it is needed."},
            {"title": "You get an itemised quotation", "text": "Every material, quantity and price is listed, so you can see what you are paying for."},
            {"title": "We install and hand over", "text": "We fit, test and switch on with you there, then show you how to run it."},
        ],
        "stats": [],
        "faq_title": "Questions we are asked",
        "quote_title": "Request a quote",
        "quote_text": "Tell us about the job and we will reply with a price or the next question.",
        "seo_title": "Meks Media Tech (MMT) | Solar, CCTV, DSTV Installers in Nigeria",
        "seo_description": "Meks Media Tech installs solar panels, inverters, CCTV, DSTV, GOTV and electrical wiring for homes and businesses across Nigeria. Request a free quote.",
    },
    "about": {
        "title": "We keep the lights, cameras and screens on",
        "intro": "Meks Media Tech, known to many clients as MMT, is a Nigerian installation company working across solar energy, security cameras, satellite television and electrical wiring.",
        "image": f"{IMG}solar-panel-installation{SUFFIX}",
        "mission": "To give homes and businesses across Nigeria fast, reliable and affordable installations they can depend on every day.",
        "vision": "",
        "history": "",
        "values_title": "How we work",
        "values": [
            {"title": "Clear prices", "text": "Quotations list each material and quantity before any work begins."},
            {"title": "Tidy installations", "text": "Cables are clipped, routed and labelled so the system is easy to maintain."},
            {"title": "Tested before handover", "text": "We switch everything on with you and explain how to use it."},
        ],
        "team_title": "The people behind the work",
        "seo_title": "About Meks Media Tech (MMT) | Solar and CCTV Installers",
        "seo_description": "Meet Meks Media Tech, also known as MMT and Meks Media: a Nigerian company installing solar, inverters, CCTV, DSTV, GOTV and electrical wiring.",
    },
    "services": {
        "title": "Our services",
        "intro": "Energy, security, entertainment and electrical work from one installation team.",
        "seo_title": "Solar, CCTV, DSTV and Electrical Services | Meks Media Tech",
        "seo_description": "Explore Meks Media Tech services: solar installation, inverters and batteries, CCTV, DSTV, GOTV and electrical wiring across Nigeria.",
    },
    "gallery": {
        "title": "Our work in photos and videos",
        "intro": "Installations by Meks Media Tech.",
        "seo_title": "Solar and CCTV Installation Photos and Videos | Meks Media Tech",
        "seo_description": "Photos and videos of solar, inverter, CCTV, DSTV and wiring installations by Meks Media Tech (MMT) in Nigeria.",
    },
    "testimonials": {
        "title": "What clients say",
        "intro": "Reviews sent in by people we have worked for. We check each one before it appears here.",
        "seo_title": "Meks Media Tech Reviews | Client Testimonials",
        "seo_description": "Read reviews of Meks Media Tech from clients who used us for solar, inverter, CCTV, DSTV, GOTV and electrical installations in Nigeria.",
    },
    "submit-testimonials": {
        "title": "Share your experience",
        "intro": "Tell us how the job went. Your review appears on the site after we have checked it.",
        "seo_title": "Leave a Review for Meks Media Tech",
        "seo_description": "Used Meks Media Tech for a solar, CCTV, DSTV or electrical installation? Share your experience with a short review, photo or video.",
    },
    "faqs": {
        "title": "Questions and answers",
        "intro": "The things clients ask us most before an installation.",
        "seo_title": "Solar, CCTV and DSTV Installation Questions | Meks Media Tech",
        "seo_description": "Answers about solar, inverter, CCTV, DSTV and wiring installations by Meks Media Tech: coverage, prices, site inspections and dates.",
    },
    "request-quote": {
        "title": "Request a quote",
        "intro": "Give us the basics and we will come back with an itemised price.",
        "seo_title": "Request a Solar, CCTV or Wiring Quote | Meks Media Tech",
        "seo_description": "Get an itemised quotation for solar, inverter, CCTV, DSTV, GOTV or electrical installation anywhere in Nigeria from Meks Media Tech.",
    },
    "contact": {
        "title": "Contact us",
        "intro": "Call, send a WhatsApp message or use the form. We read every message.",
        "seo_title": "Contact Meks Media Tech (MMT) | Phone and WhatsApp",
        "seo_description": "Contact Meks Media Tech for solar, CCTV, DSTV, GOTV and electrical work in Nigeria. Call, message on WhatsApp or send the contact form.",
    },
    "privacy": {
        "title": "Privacy",
        "intro": "What this website collects and what we do with it.",
        "body": "## What you send us\nWhen you use the contact, quote or review form we store what you type: your name, email address or phone number, state, message and any file you attach.\n\n## Why we keep it\nWe use it to answer you, prepare quotations and carry out the work. Reviews are published only after we approve them, with the name and state you gave.\n\n## Page visits\nWe count how many times each page is opened. The count does not identify you and we do not use advertising cookies.\n\n## Services that store data for us\n- MongoDB stores form entries.\n- Cloudinary stores photos and videos.\n- Our email provider delivers messages between us.\n\n## Your choices\nContact us to see, correct or delete the information we hold about you.",
        "seo_title": "Privacy | Meks Media Tech",
        "seo_description": "How Meks Media Tech collects, uses and protects the information you send through this website.",
    },
}
