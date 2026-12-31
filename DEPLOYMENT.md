# Putting the MMT website online

The files are ready to run. You do not need to install anything on your computer to deploy on Render.

## 1. Replace the old passwords first

The old project was stored with its `.env` file inside, so anyone who could open that repository could read it. Create new values for:

- the MongoDB database user password
- `SECRET_KEY` (any random text of 50 or more characters)
- the Cloudinary API secret
- the Gmail app password
- the Mux token, which this version does not use, so you can simply delete it

EnejiStats uses the same MongoDB account. Update its settings too when you change that password.

## 2. The files on GitHub

Everything is in your private repository, `https://github.com/meksmedia2026/MMT`, on the `main` branch. There is nothing to upload.

Keep it private, and never add a `.env` file to it. Passwords go in Render only.

The old repository still holds the old `.env` file. Make it private, or delete it once the new website is live.

## 3. Point your existing Render service at it

Your address, `https://mmt-59av.onrender.com`, belongs to the service you already have. Update that one. A new service would get a different address.

1. In Render open **Account Settings**. Under **Git Deployment Credentials** add the GitHub account `meksmedia2026` and allow it to read the `MMT` repository.
2. Open **Environment** in your service and set the values in the table below. Do this before changing the source, because Render starts a deploy as soon as you change it.
3. Open **Settings** and set **Root Directory** to `backend`. Do this before the next step, or the first deploy will not find the files.
4. Still in **Settings**, under **Build**, next to **Source**, press **Edit**. Choose `meksmedia2026/MMT`, branch `main`, and enter:

| Setting | Value |
| --- | --- |
| Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'` |

5. Set **Health Check Path** to `/api/health`.
6. When the service shows **Live**, open `https://mmt-59av.onrender.com/api/health`. It should say `connected`.

Values for **Environment**:

| Name | What to enter |
| --- | --- |
| `MONGO_URI` | Same as before, with the new password |
| `SECRET_KEY` | Your new random text |
| `ADMIN_EMAIL` | The email you will sign in with |
| `ADMIN_PASSWORD` | At least 10 characters |
| `SITE_URL` | `https://mmt-59av.onrender.com`, with no slash at the end |
| `CLOUDINARY_URL` | Same as before, with the new secret |
| `SMTP_EMAIL`, `SMTP_PASSWORD` | Your Gmail address and its new app password |
| `UPSTASH_REDIS_URL` | Leave empty, or enter a new Upstash address. The old one no longer exists |
| `PING_PLATFORMS` | Leave empty, or `MMT=https://mmt-59av.onrender.com/ping;600` to keep a free server awake |

**Page keeps loading and never opens?** Look at **Logs** in Render. The last lines name the setting that is missing or wrong.

**Emails do not arrive?** Render blocks outgoing email on its Free plan. Customer requests and messages are still saved in the dashboard, but alert emails and the **Email** button on quotations need a paid instance. Download and WhatsApp sharing work on both.

**Starting on a new service instead?** Choose **New**, then **Blueprint**. Render reads `render.yaml`. Afterwards change `SITE_URL` to the new address Render gives you.

**Database refuses the connection?** In MongoDB Atlas open **Network Access** and allow the outgoing addresses Render lists for your service.

MMT creates its own database called `meksmediatech`. It never touches the `enejistats` database.

## 4. Replace the temporary logo

The site starts with a temporary "MM" logo. Change it in one of two ways:

- **In the dashboard**: open **Company settings**, upload your logo, press **Save company details**. It changes straight away.
- **In the files**: put your logo at `backend/static/brand/logo.png` in place of the temporary one, and upload it to GitHub. Render redeploys by itself.

Every page, the dashboard, browser tab icon, shared-link picture, quotation letterhead and alert email then use it. A logo uploaded in the dashboard is used before the file. A PNG with a clear background, at least 600 pixels wide, works best.

If your logo is wide, also add a square version for browser tabs: **Square icon** in Company settings, or `backend/static/brand/icon.png`.

## 5. Finish the setup in the dashboard

Sign in at `/login`, then:

1. **Company settings**: address, email, opening hours, CAC number, bank details and signatory.
2. **Services** and **Page text**: read the starting text and correct anything that does not match how you work.
3. **Photos and videos**: upload real jobs. Give each one a clear title, a location and a service.
4. **Materials and prices**: add what you charge for.
5. **Team**: add the people customers will meet.

## 6. Tell the search engines

Open **Search engines** in the dashboard. It shows your sitemap address and a box for each verification code.

1. **Google Search Console**: add a "URL prefix" property for `https://mmt-59av.onrender.com`, choose "HTML tag", paste the tag in the dashboard, save, press Verify. Then open Sitemaps and enter `sitemap.xml`.
2. **Bing Webmaster Tools**: import the site from Google Search Console, or use the meta tag the same way.
3. **Yandex Webmaster**: add the site, use the meta tag, then add the sitemap under Indexing.
4. Press **Send all pages to Bing and Yandex** once. After that, changes are sent as you save them.
5. Create a free **Google Business Profile** with the same name, phone and address as the website, and paste its link in Company settings. For "near me" and map searches this matters as much as the website.

New sites usually take days to weeks to appear. Nobody can guarantee a position. Real job photos, reviews and links from other sites move you up over time.

## Everyday notes

- **Buying your own domain later?** In Render open **Settings**, **Custom Domains**, add it and create the DNS records shown. Change `SITE_URL` to the new address, redeploy, and add the new address in the search engine tools too.
- **Forgot the password?** Change `ADMIN_PASSWORD` in Render and redeploy. That resets the owner's password and signs everyone else out of that account.
- **Backups**: quotations live in MongoDB. Turn on backups in Atlas, or export the `meksmediatech` database regularly.
- **Changed the source code of the dashboard or styles?** Run `npm ci && npm run build` in `backend/` and commit `static/dist/`.
