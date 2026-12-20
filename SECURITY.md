# Security Policy

## Reporting a vulnerability

If you find a security problem in this website, please email **sakibratul7@gmail.com** instead of opening a public issue. You will get a reply within 7 days.

## How the site is protected

Travelista is a **static website** (HTML, CSS and JavaScript) with an **optional backend API** in [`backend/`](backend/) that stores form submissions in a database. The website itself has no server code and no user accounts. The backend's protections (SQL-injection-proof database layer, strict validation, rate limiting, CORS, admin token, hashed IPs) are described in [backend/README.md](backend/README.md#how-it-is-protected).

In the browser:

| Threat | Protection |
| --- | --- |
| Cross-site scripting (XSS) | Content-Security-Policy on every page: scripts only load from this site, no inline scripts or inline event handlers, no `eval`, no browser plugins (`object-src 'none'`). Form messages are written with `.text()`, never as HTML. |
| Clickjacking | `js/security.js` refuses to run inside another site's frame (a `<meta>` CSP cannot set `frame-ancestors`). |
| Data sent to the wrong place | CSP `form-action` and `connect-src` only allow this site, FormSubmit and (once configured) the site's own API. |
| Reverse tabnabbing / referrer leaks | All external links use `rel="noopener noreferrer"`; site-wide `strict-origin-when-cross-origin` referrer policy. |
| Malicious links | `javascript:`, `data:` and `vbscript:` links are removed at load time. |
| Spam and form abuse | Hidden honeypot field, required fields, length limits, email check, 30-second resend cooldown, FormSubmit's own CAPTCHA on the booking form. |
| Mixed content | `upgrade-insecure-requests`; all links and assets use HTTPS. |
| Known library vulnerabilities | jQuery 3.7.1, Bootstrap 4.6.2, Popper 1.16.1, Owl Carousel 2.3.4. Unused plugins (jQuery UI, Magnific Popup, Nice Select, Mailchimp) were removed. |
| Source code exposed on the live site | GitHub Pages is deployed by a workflow that publishes only the website files. `backend/`, SQL schemas, tests, scripts and SCSS are never served, and the build fails if a `.py`, `.sql`, `.env`, `.db`, `.scss` or `.md` file would be published. |
| Leaked secrets | The repository contains no API keys, passwords or tokens. |

## Settings to keep switched on (GitHub)

- **Settings → Pages → Source: GitHub Actions** (so only website files are public) and **Enforce HTTPS**
- **Settings → Code security → Dependabot alerts** and **Secret scanning**

## Changing the form email

Forms post to `https://formsubmit.co/<address>`. After confirming the first submission, FormSubmit gives you a random alias. Replacing the email in the forms' `action` URLs with that alias hides your address from spam bots.
