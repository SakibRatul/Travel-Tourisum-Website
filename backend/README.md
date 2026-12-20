# Travelista Backend API

A small, hardened API that saves the website's **contact messages**, **tour bookings** and **newsletter sign-ups** in a database.

- **Framework:** FastAPI (Python 3.10+)
- **Database layer:** SQLAlchemy 2. You choose the database later just by changing `DATABASE_URL`: SQLite (default), PostgreSQL, MySQL/MariaDB, Oracle or SQL Server.
- **Tests:** 35 automated tests, including SQL-injection and other attack cases (`pytest`).

The website works without this backend (forms are then emailed through FormSubmit). Turn the backend on when you want the data stored in your own database.

## Run it locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                    # then edit .env
uvicorn app.main:app --reload                           # http://localhost:8000/api/health
pytest -q                                               # run the tests
```

Set `ENABLE_DOCS=true` in `.env` to get interactive API docs at `/docs` while developing.

## Choosing the database

| Database | `DATABASE_URL` example | Extra package |
| --- | --- | --- |
| SQLite (testing) | `sqlite:///./travelista.db` | none |
| PostgreSQL | `postgresql+psycopg://travelista_app:PASS@host:5432/travelista` | `psycopg[binary]` |
| MySQL / MariaDB | `mysql+pymysql://travelista_app:PASS@host:3306/travelista` | `pymysql` |
| Oracle | `oracle+oracledb://travelista_app:PASS@host:1521/?service_name=FREEPDB1` | `oracledb` |
| SQL Server | `mssql+pyodbc://travelista_app:PASS@dsn` | `pyodbc` |

The tables are created automatically on first start. Ready-made SQL for each database is in [`sql/`](sql/) if you'd rather create them yourself.

**Database user:** give the API its own user that can only `SELECT`, `INSERT` and `UPDATE` the three Travelista tables. It needs no `DROP`, no `ALTER` and no access to anything else. If the API were ever abused, the damage would stay limited.

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/health` | Checks that the API and database are up |
| POST | `/api/contact` | `{name, email, subject, message}` |
| POST | `/api/bookings` | `{name, email, phone, start_date, end_date, package, people, comments}` |
| POST | `/api/newsletter` | `{email}` |
| GET | `/api/admin/bookings` | List bookings (needs `Authorization: Bearer <ADMIN_TOKEN>`) |
| GET | `/api/admin/messages` | List contact messages (admin) |
| GET | `/api/admin/subscribers` | List subscribers (admin) |

Example of reading your bookings:

```bash
curl -H "Authorization: Bearer $ADMIN_TOKEN" "https://YOUR-API/api/admin/bookings?limit=20"
```

## Connect the website

After deploying the API (see below):

```bash
python3 scripts/set_api_url.py https://YOUR-API-ADDRESS     # from the repository root
git commit -am "Use backend API" && git push
```

This switches all forms to the API and adds the address to every page's security policy. `python3 scripts/set_api_url.py --off` switches back to email.

Also set `ALLOWED_ORIGINS=https://sakibratul.github.io` on the API so only your website can send it forms from a browser.

## Deploy

GitHub Pages only hosts static files, so the API needs a separate host. A `Dockerfile` is included, which works on Render, Railway, Fly.io, Google Cloud Run, Azure, or any VPS. On the host:

1. Set the environment variables from `.env.example`. Use long random values for `SECRET_KEY` and `ADMIN_TOKEN`:
   `python -c "import secrets; print(secrets.token_urlsafe(48))"`
2. Add your database driver to the `Dockerfile` (see the comment in it).
3. Serve it over **HTTPS** only.
4. If it runs behind the host's proxy, set `FORWARDED_ALLOW_IPS` to that proxy's address so rate limiting sees real visitor IPs.

## How it is protected

| Attack | Defence |
| --- | --- |
| **SQL injection** | All database access goes through SQLAlchemy with bound parameters. User input is never inserted into SQL text, so `'; DROP TABLE …` is stored as plain text. Tested. |
| **Malicious or oversized input** | Strict validation: unknown fields rejected, lengths limited (and mirrored in the column sizes), names letters-only, control characters refused, packages from a fixed list, dates and group size range-checked, emails validated. Bodies over 16 KB are rejected; chunked uploads are cut off as they stream in, never buffered. |
| **XSS through stored data** | Scripts in names are refused. The API only returns JSON with `nosniff` and a `default-src 'none'` CSP. The website shows messages with `.text()`, never as HTML. |
| **Spam / brute force / flooding** | Per-IP rate limit (5 requests/minute per endpoint by default), honeypot field, and the same answer for new or already-subscribed emails, so no one can probe who is subscribed. |
| **Cross-site requests** | CORS allows only the origins in `ALLOWED_ORIGINS`. No cookies are used, so there is nothing for CSRF to abuse. |
| **Admin access** | Admin endpoints are switched off unless `ADMIN_TOKEN` is set. The token is checked in constant time, an IP is locked out for 15 minutes after 10 wrong tries, and the endpoints are read-only and paginated. |
| **Information leaks** | Errors return short generic messages, with details only in the server log. API docs are hidden in production. No secrets in code (environment variables only). |
| **Privacy** | Visitor IPs are stored only as a keyed hash (HMAC-SHA256), never in plain form. |
| **Clickjacking / transport** | `X-Frame-Options: DENY`, `frame-ancestors 'none'`, HSTS, `Referrer-Policy: no-referrer`. The Docker container runs as a non-root user. |

**Database least privilege:** the API only ever INSERTs (forms) and SELECTs (admin), never UPDATE or DELETE. Create its database user with [`sql/least_privilege_postgresql.sql`](sql/least_privilege_postgresql.sql) or [`sql/least_privilege_mysql.sql`](sql/least_privilege_mysql.sql) so a leaked password cannot erase or alter data. On start the API logs warnings for weak settings (short `SECRET_KEY`/`ADMIN_TOKEN`, docs enabled, `*` origin). Set `ALLOWED_HOSTS` to your API's domain to block Host-header attacks.

Limits to know: the rate limiter lives in memory, so it is per server process. For several servers, move it to Redis or use your host's rate limiting.
