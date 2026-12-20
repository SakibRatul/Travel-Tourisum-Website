#!/usr/bin/env python3
"""Site health check used by CI (and runnable locally: python3 scripts/check_site.py).

Fails if any page:
  - links to a local file that does not exist
  - is missing the security headers (CSP, referrer policy, security.js)
  - has an inline <script> or inline event handler (blocked by the CSP)
  - opens an external link in a new tab without rel="noopener"
"""
import os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pages = sorted(f for f in os.listdir(ROOT) if f.endswith(".html"))
problems = []

for f in pages:
    s = open(os.path.join(ROOT, f), encoding="utf-8").read()
    head = s.split("</head>")[0]
    if 'http-equiv="Content-Security-Policy"' not in head: problems.append(f"{f}: missing Content-Security-Policy")
    if 'name="referrer"' not in head: problems.append(f"{f}: missing referrer policy")
    if 'src="js/security.js"' not in head: problems.append(f"{f}: missing js/security.js")
    if re.search(r"<script(?![^>]*\bsrc=)[^>]*>", s): problems.append(f"{f}: inline <script> (blocked by CSP)")
    if re.search(r"\son[a-z]+\s*=", re.sub(r"<script.*?</script>", "", s, flags=re.S)): problems.append(f"{f}: inline event handler")
    for tag in re.findall(r"<a\s[^>]*target=\"_blank\"[^>]*>", s):
        if "noopener" not in tag: problems.append(f"{f}: target=_blank without noopener: {tag[:80]}")
    if f == "404.html":
        continue  # uses <base href> for the GitHub Pages path
    refs = re.findall(r'(?:href|src|action)\s*=\s*"([^"]+)"', s) + re.findall(r"url\(\s*['\"]?([^'\")]+)", s)
    for r in refs:
        if re.match(r"^(https?:|mailto:|tel:|#|data:|javascript:|//)", r): continue
        p = urllib.parse.unquote(r.split("#")[0].split("?")[0])
        if p and not os.path.exists(os.path.join(ROOT, p)): problems.append(f"{f}: broken reference {r}")

for css in ("css/main.css", "css/custom.css"):
    s = open(os.path.join(ROOT, css), encoding="utf-8").read()
    for r in re.findall(r"url\(\s*['\"]?\.\./([^'\")?#]+)", s):
        if not os.path.exists(os.path.join(ROOT, r)) and "/elements/" not in r and "blog-home-banner" not in r:
            problems.append(f"{css}: missing {r}")

print(f"Checked {len(pages)} pages.")
for p in problems: print("  ✗", p)
if problems:
    print(f"{len(problems)} problem(s) found."); sys.exit(1)
print("All checks passed ✓")
