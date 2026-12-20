FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Add your database driver here, e.g.:  RUN pip install --no-cache-dir "psycopg[binary]"

COPY app ./app

# Run as an unprivileged user, never root
RUN useradd --create-home --uid 10001 api && chown -R api /app
USER api

# Only trust X-Forwarded-For from your own reverse proxy, otherwise visitors could fake
# their IP address to dodge the rate limit. Set FORWARDED_ALLOW_IPS to the proxy's IP.
ENV FORWARDED_ALLOW_IPS=127.0.0.1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status==200 else 1)"
# --no-server-header: do not advertise the server software to attackers
CMD uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-server-header --proxy-headers --forwarded-allow-ips="$FORWARDED_ALLOW_IPS"
