#!/usr/bin/env python3
"""Fail-closed local checks for the non-operational hosted preview."""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
EXPECTED_SITE_FILES = {"index.html", "styles.css", "_headers"}
REQUIRED_HEADERS = {
    "content-security-policy": ["default-src 'none'", "script-src 'none'", "connect-src 'none'", "form-action 'none'", "frame-ancestors 'none'"],
    "x-content-type-options": ["nosniff"],
    "referrer-policy": ["no-referrer"],
    "permissions-policy": ["camera=()", "microphone=()", "geolocation=()", "payment=()"],
    "strict-transport-security": ["max-age=31536000", "includesubdomains"],
    "x-frame-options": ["deny"],
}

class AuditHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.refs = []
    def handle_starttag(self, tag, attrs):
        self.tags.append(tag.lower())
        for key, value in attrs:
            if key.lower() in {"src", "href", "action", "srcset"} and value:
                self.refs.append((tag.lower(), key.lower(), value.strip()))


def fail(message):
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)

if not SITE.is_dir():
    fail("site directory missing")
actual = {p.name for p in SITE.iterdir() if p.is_file()}
if actual != EXPECTED_SITE_FILES:
    fail(f"unexpected or missing published files: {sorted(actual)}")

html_path, css_path, headers_path = (SITE / name for name in ("index.html", "styles.css", "_headers"))
html = html_path.read_text(encoding="utf-8")
css = css_path.read_text(encoding="utf-8")
headers = headers_path.read_text(encoding="utf-8")
render = (ROOT / "render.yaml").read_text(encoding="utf-8")

parser = AuditHTML()
parser.feed(html)
parser.close()
for forbidden in ("form", "input", "script", "iframe", "object", "embed"):
    if forbidden in parser.tags:
        fail(f"active or collecting HTML element found: <{forbidden}>")
if "no sign-in" not in html.lower() or "do not enter credentials or codes" not in html.lower():
    fail("conspicuous non-operational warnings missing")
if not ("no customer accounts" in html.lower() and "no payments" in html.lower() and "real-money controls" in html.lower()):
    fail("no-data / no-real-money warning missing")
for tag, attr, value in parser.refs:
    if value.startswith(("/", "//", "http:", "https:", "data:", "javascript:")):
        fail(f"non-local or data URL reference: {tag} {attr}={value!r}")
    if value != "styles.css":
        fail(f"unapproved local asset reference: {value!r}")
if "@import" in css.lower() or "url(" in css.lower():
    fail("CSS external/embedded resource reference found")

combined = "\n".join((html, css, headers, render))
for pattern in (
    r"(?i)supabase|service[_ -]?role|anon[_ -]?key|publishable[_ -]?key|access[_ -]?token|secret[_ -]?key",
    r"(?i)[a-z0-9-]+\.supabase\.co",
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\b",
    r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
):
    if re.search(pattern, combined):
        fail(f"sensitive configuration / identifier pattern detected ({pattern})")

header_map = {}
for line in headers.splitlines():
    line = line.strip()
    if not line or line == "/*":
        continue
    if ":" not in line:
        fail(f"malformed _headers line: {line}")
    name, value = line.split(":", 1)
    header_map[name.strip().lower()] = value.strip().lower()
for name, fragments in REQUIRED_HEADERS.items():
    value = header_map.get(name)
    if not value or any(fragment.lower() not in value for fragment in fragments):
        fail(f"required _headers directive missing or incomplete: {name}")
for name, value in REQUIRED_HEADERS.items():
    for fragment in value:
        if name not in render.lower() or fragment.lower() not in render.lower():
            fail(f"Render Blueprint is missing {name}: {fragment}")
if "staticPublishPath: site" not in render or "python3 verify_preview.py" not in render:
    fail("Render static publish/build settings are incomplete")

print("PASS: published directory contains only index.html, styles.css, and _headers")
print("PASS: no forms, inputs, scripts, frames, embedded objects, outbound links, or CSS imports")
print("PASS: prominent non-operational and no-real-money notices are present")
print("PASS: sensitive configuration/identifier patterns are absent from served files and Render config")
print("PASS: CSP and required security headers are present in _headers and Render Blueprint")
print("PASS: Render build command and static publish path are configured")
