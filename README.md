# Travelista – Bangladesh Travel & Tourism Website

A multi-page travel website for exploring Bangladesh and nearby destinations: popular places, tour packages, hotels and resorts, travel blogs and tips, travel insurance, and a trip-booking form.

Built with HTML5, CSS (Bootstrap 4, SCSS sources in `scss/`, site-wide polish in `css/custom.css`), jQuery 3.7, Owl Carousel 2.3 and Magnific Popup, based on the free Colorlib "Travel" template (CC BY 3.0).

**Highlights:** responsive layout, WebP images, Open Graph previews, sitemap, accessible navigation, and forms that work on static hosting.

## Run locally

Any static file server works, for example:

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

## Deploy (GitHub Pages)

1. Repository **Settings → Pages**
2. **Source:** **GitHub Actions** (not "Deploy from a branch")
3. Every push to `main` runs [`deploy-pages.yml`](.github/workflows/deploy-pages.yml), which publishes **only** the website files (`*.html`, `css/`, `js/`, `fonts/`, `img/`, `robots.txt`, `sitemap.xml`). The backend code, SQL schemas, tests, scripts and SCSS sources are **not** served on the live site.
4. The site goes live at `https://<username>.github.io/Travel-Tourisum-Website/`

## Forms

Forms can be delivered in two ways:

- **Email (default):** through FormSubmit, as described below. No server needed.
- **Database:** through the included backend API in [`backend/`](backend/README.md), which stores contact messages, bookings and newsletter sign-ups in SQLite, PostgreSQL, MySQL, Oracle or SQL Server. Once it is deployed, run `python3 scripts/set_api_url.py https://YOUR-API` to switch the forms over.

### Email via FormSubmit

The contact, booking and newsletter forms send submissions by email through [FormSubmit](https://formsubmit.co), so no server or database is needed. The very first submission sends a confirmation email to the receiving address; after confirming it, all submissions arrive normally. To change the receiving address, replace it in the forms' `action` URLs.

## Credits

Template: [Colorlib](https://colorlib.com) (CC BY 3.0). Photos belong to their respective owners.

## Quality checks

Every push to `main` runs **Site check** (GitHub Actions): it runs the backend's 39 API and attack tests, validates all pages with the W3C HTML validator and runs `scripts/check_site.py`, which fails on broken links or images, missing security headers, inline scripts, or unsafe external links. Run it locally with:

```bash
python3 scripts/check_site.py
```

See [SECURITY.md](SECURITY.md) for how the site is protected.
