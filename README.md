# Meks Media Tech (MMT)

Public website and private dashboard for Meks Media Tech, served by one FastAPI service from `backend/`.
See [DEPLOYMENT.md](DEPLOYMENT.md) to put it online.

```text
backend/
├── app/
│   ├── main.py             Starts the app and registers the routes
│   ├── core/               Settings, database, cache, sign-in, errors, headers, templates, Vite manifest
│   ├── models/             What each form and API accepts
│   ├── routes/             public_pages, public_api, crawlers, auth, admin_content, admin_leads,
│   │                       admin_quotations, admin_settings
│   ├── services/           Content, search data, sitemap, IndexNow, uploads, email, quotation sums, archive, PDF
│   └── data/               States, editable page fields, first-start content
├── templates/              Server-rendered pages and the thin dashboard shell
├── static/                 brand/logo.png (the one logo source), images, fonts and the built files in dist/
├── tests/                  Logo rules: python -m unittest discover tests
├── frontend-src/
│   ├── site/               Styles and form behaviour for the public pages
│   └── dashboards/admin/   Self-contained Preact dashboard: own API client, types, styles, components and tabs
├── package.json, tsconfig.json, vite.config.ts
├── requirements.txt
└── .env.example
render.yaml                 Render blueprint
```

## Run it on a computer

```bash
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # then fill it in
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. The dashboard is at `/dashboard`.

## After changing anything in `frontend-src/`

```bash
cd backend && npm ci && npm run build
```

Commit the new `static/dist/` folder. The server reads the built files from there.

## The logo

`app/services/brand.py` draws every logo, icon, share picture and letterhead from one source: the logo uploaded in Company settings or, without one, `static/brand/logo.png`. In a template use `brand()` or `ui.logo(company)`, never a fixed image address.

## Adding another dashboard

1. Create `frontend-src/dashboards/<name>/` with its own `index.tsx`, API client, styles and components.
2. Add its `index.tsx` to `input` in `vite.config.ts`.
3. Copy `templates/admin-dashboard.html` and point both `vite_` lines at the new entry.
4. Add a route that checks the session and renders the template.
