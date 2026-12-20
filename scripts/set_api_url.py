#!/usr/bin/env python3
"""Switch the website's forms to the Travelista backend API (or back to FormSubmit).

    python3 scripts/set_api_url.py https://travelista-api.example.com   # use the API + database
    python3 scripts/set_api_url.py --off                                 # back to FormSubmit email

Updates js/config.js and the Content-Security-Policy (connect-src) of every
page in one go, so the browser is allowed to talk to that one address only.
"""
import os, re, sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if len(sys.argv) != 2:
    sys.exit(__doc__)
arg = sys.argv[1].strip()
if arg == "--off":
    url = origin = ""
else:
    u = urlparse(arg)
    local = u.hostname in ("localhost", "127.0.0.1")
    if u.scheme not in (("https", "http") if local else ("https",)) or not u.hostname or u.path not in ("", "/") or u.query:
        sys.exit("Give the API's base address only, e.g. https://api.example.com (https required).")
    origin = f"{u.scheme}://{u.netloc}"
    url = origin

cfg = os.path.join(ROOT, "js", "config.js")
s = open(cfg, encoding="utf-8").read()
s = re.sub(r'apiBaseUrl:\s*"[^"]*"', f'apiBaseUrl: "{url}"', s)
open(cfg, "w", encoding="utf-8").write(s)

changed = 0
for f in sorted(os.listdir(ROOT)):
    if not f.endswith(".html"):
        continue
    p = os.path.join(ROOT, f)
    html = open(p, encoding="utf-8").read()
    def fix(m):
        parts = [x for x in m.group(1).split() if x == "'self'" or x == "https://formsubmit.co"]
        if origin:
            parts.append(origin)
        return "connect-src " + " ".join(parts) + ";"
    new = re.sub(r"connect-src ([^;]*);", fix, html, count=1)
    if new != html:
        open(p, "w", encoding="utf-8").write(new); changed += 1

print(f"apiBaseUrl = {url or '(empty: forms use FormSubmit)'}; CSP updated on {changed} page(s).")
