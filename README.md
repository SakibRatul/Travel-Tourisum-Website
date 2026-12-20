# Travelista – Bangladesh Travel & Tourism Website

A multi-page travel website for exploring Bangladesh and nearby destinations: popular places, tour packages, hotels and resorts, travel blogs and tips, travel insurance, and a trip-booking form.

Built with HTML, CSS (Bootstrap 4, SCSS sources in `scss/`), jQuery and Owl Carousel, based on the free Colorlib "Travel" template (CC BY 3.0).

## Run locally

Any static file server works, for example:

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

## Deploy (GitHub Pages)

1. Repository **Settings → Pages**
2. **Source:** Deploy from a branch → `main` → `/ (root)` → Save
3. The site goes live at `https://<username>.github.io/Travel-Tourisum-Website/`

## Forms

The contact, booking and newsletter forms send submissions by email through [FormSubmit](https://formsubmit.co), so no server or database is needed. The very first submission sends a confirmation email to the receiving address; after confirming it, all submissions arrive normally. To change the receiving address, replace it in the forms' `action` URLs.

## Credits

Template: [Colorlib](https://colorlib.com) (CC BY 3.0). Photos belong to their respective owners.
