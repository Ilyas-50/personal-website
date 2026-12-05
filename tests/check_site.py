#!/usr/bin/env python3
"""Static checks of the generated site in dist/. Python standard library only.

Run from the project root:  python tests/check_site.py
Exit code 0 means every check passed; otherwise each failure is listed.
"""
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote, parse_qs
from posixpath import normpath, join, dirname

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
I18N = ROOT / "src" / "i18n"
SITE_BASE = "/personal-website/"  # path of the live site on GitHub Pages
SITE_URL = "https://ilyas-50.github.io" + SITE_BASE  # the live site; only rel="canonical" uses it
ROOT_REDIRECT = "0; url=en/index.html"  # the root page opens the English home page (CHG-01)
LANGUAGES = ("en", "ru", "kk")
PAGES = ("index.html", "education.html", "projects.html", "contact.html", "privacy.html")
ALLOWED_EMAIL = "ilyasworkspace50@gmail.com"
EXTERNAL_ALLOWED = ("https://gitlab.com/", "https://www.linkedin.com/", f"mailto:{ALLOWED_EMAIL}")

# Forbidden data (NFR-04, NFR-05). Patterns look for values, not for the words
# themselves: the project text may say that a password is kept in Vault.
FORBIDDEN = {
    "phone number": r"(?:\+7|\b8)[\s(-]*7\d{2}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}",
    "student ID": r"(?i)(student\s*id|студенческ\w*\s+(?:билет|номер)|студенттік\s+билет)",
    "birth date": r"(?i)(date of birth|\bborn\b|дата рождения|туған күн|\b\d{2}\.\d{2}\.(?:19|20)\d{2}\b)",
    "GPA or grades": r"(?i)(\bGPA\b|\bgrade[sd]?\b|оценк|\bбалл|\bбаға\b|\bA[+-]?\s*\(\d)",
    "token or key": r"(glpat-[\w-]{10,}|ghp_\w{20,}|github_pat_\w+|AKIA[0-9A-Z]{16}|hvs\.\w{20,}|-----BEGIN [A-Z ]*PRIVATE KEY)",
    "password value": r"(?i)(password|пароль|құпиясөз\w*)\s*[:=]\s*\S",
    "private IP": r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b|\b127\.0\.0\.1\b|localhost",
    "other e-mail": r"[\w.+-]+@[\w-]+\.[\w.]+",
    # Names under private suffixes, any dotted host with a port, and the project's services with a port
    "internal hostname": (r"(?i)\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:local|internal|corp|lan|intranet|home\.arpa)\b(?!-)"
                          r"|\b[a-z][a-z0-9-]*(?:\.[a-z0-9-]+)+:\d{2,5}\b"
                          r"|\b(?:nexus|sonarqube|vault|gitlab|registry|runner)[a-z0-9-]*:\d{2,5}\b"),
}
# Tone (CHG-01): no self-praise or claims of production experience, in any language.
OVERCLAIM = r"(?i)passionat|\bexpert|innovat|\bproduction\b|страстн|эксперт|инновац|продакшн|промышленн|сарапшы|инновация|өндірістік"

# Home and Projects sections (CHG-01): selector-free counts of headings and list items per page.
SECTIONS = {
    "index.html": {"h2": 6, "skill-group": 4, "list": 3, "icon-list": 1, "icon": 3,
                   "terminal-cursor": 1, "terminal-hint": 1},  # D-16: the input looks like an input
    "projects.html": {"project-title": 3, "card-art": 3},
}

# CHG-02: page weight with its stylesheet and scripts, data blocks for the terminal and the
# pipeline demo, and animation limits (no flashing; a reduced-motion block must exist).
PAGE_BUDGET = 500 * 1024
TERMINAL_COMMANDS = ("help", "whoami", "about", "skills", "projects", "contact", "goals", "lang", "clear")
MIN_LOOP_SECONDS = 0.5  # endless animations: at most 2 cycles per second, below the 3 flashes/s limit

# The stylesheet uses no external or image resources at all.
CSS_RESOURCE = r"(?i)@import|\burl\s*\("


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = ""
        self.description = None
        self.links = []      # (tag, attribute, value)
        self.ids = set()
        self.images_without_alt = 0
        self.h1 = 0
        self.text = []
        self.values = []     # all attribute values and comments: published, though not shown
        self.language_links = []  # (hreflang, href)
        self.classes = {}         # class name -> number of elements
        self.h2 = 0
        self.refresh = None
        self.placeholders = {}    # input id -> placeholder
        self.svg_visible = 0      # <svg> without aria-hidden="true"
        self.data = {}            # id -> text of <script type="application/json">
        self.assets = []          # local stylesheet and script URLs
        self._data_id = None
        self.canonical = None
        self._in_title = False
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.values += [value for _, value in attrs if value]
        if tag == "a" and "hreflang" in a:
            self.language_links.append((a["hreflang"], a.get("href", "")))
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "title":
            self._in_title = True
        if tag == "meta" and a.get("name") == "description":
            self.description = a.get("content")
        if tag == "meta" and (a.get("http-equiv") or "").lower() == "refresh":
            self.refresh = a.get("content")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag == "h1":
            self.h1 += 1
        if tag == "h2":
            self.h2 += 1
        for name in (a.get("class") or "").split():
            self.classes[name] = self.classes.get(name, 0) + 1
        if tag == "input" and a.get("id"):
            self.placeholders[a["id"]] = a.get("placeholder") or ""
        if tag == "svg" and a.get("aria-hidden") != "true":
            self.svg_visible += 1
        if tag == "script" and a.get("type") == "application/json":
            self._data_id = a.get("id", "")
            self.data[self._data_id] = ""
        if (tag == "script" and a.get("src")) or (tag == "link" and a.get("rel") == "stylesheet"):
            self.assets.append(a.get("src") or a.get("href"))
        if tag == "img" and "alt" not in a:
            self.images_without_alt += 1
        if "id" in a:
            self.ids.add(a["id"])
        for attribute in ("href", "src"):
            if a.get(attribute):
                self.links.append((tag, attribute, a[attribute]))
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in ("script", "style"):
            self._skip -= 1
        if tag == "script":
            self._data_id = None

    def handle_comment(self, data):
        self.values.append(data)

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if not self._skip:
            self.text.append(data)
        elif self._data_id is not None:
            self.data[self._data_id] += data
            self.values.append(data)  # published: scanned for forbidden data


def flatten(value, prefix=""):
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, list):
        items = enumerate(value)
    else:
        return {prefix}
    keys = set()
    for key, child in items:
        keys |= flatten(child, f"{prefix}.{key}" if prefix else str(key))
    return keys


def site_url(path):
    """URL path of a dist/ file on the live site."""
    return SITE_BASE + path.relative_to(DIST).as_posix()


def resolve(page_path, link):
    """Map a local link to a file in dist/, or return an error text."""
    parts = urlsplit(link)
    url_path = unquote(parts.path)
    if not url_path:
        return page_path, parts.fragment
    if url_path.startswith("/"):
        if not url_path.startswith(SITE_BASE):
            return f"absolute path outside {SITE_BASE}", None
        target = url_path
    else:
        target = normpath(join(dirname(site_url(page_path)), url_path))
        if not (target + "/").startswith(SITE_BASE):
            return f"leaves {SITE_BASE}", None
    relative = target[len(SITE_BASE):] if target != SITE_BASE.rstrip("/") else ""
    file = DIST / relative
    if file.is_dir() or url_path.endswith("/"):
        file = file / "index.html"
    if not file.is_file():
        return f"missing file dist/{file.relative_to(DIST).as_posix()}", None
    return file, parts.fragment


def check():
    errors = []
    pages = {}
    for path in sorted(DIST.rglob("*.html")):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        pages[path] = page

    expected = {DIST / "index.html", DIST / "404.html"} | {DIST / l / p for l in LANGUAGES for p in PAGES}
    for missing in sorted(expected - set(pages)):
        errors.append(f"missing page {missing.relative_to(DIST)}")

    for path, page in pages.items():
        name = path.relative_to(DIST).as_posix()
        folder = path.parent.name if path.parent != DIST else "en"
        if page.lang != folder:
            errors.append(f"{name}: html lang is {page.lang!r}, expected {folder!r}")
        if not page.title.strip():
            errors.append(f"{name}: empty <title>")
        if not (page.description or "").strip():
            errors.append(f"{name}: no meta description")
        if page.h1 != 1:
            errors.append(f"{name}: {page.h1} <h1> elements, expected 1")
        if page.images_without_alt:
            errors.append(f"{name}: {page.images_without_alt} image(s) without alt")
        if "main" not in page.ids or ("#main", "href") not in [(v, a) for _, a, v in page.links]:
            errors.append(f"{name}: skip link to #main missing")
        for tag, attribute, value in page.links:
            if value.startswith(SITE_URL):  # the site's own address: check it as a local path
                value = urlsplit(value).path
            if value.startswith(("http:", "https:", "mailto:", "data:")):
                if value.startswith("http:"):
                    errors.append(f"{name}: insecure link {value}")
                elif not value.startswith(EXTERNAL_ALLOWED) and not value.startswith("data:"):
                    errors.append(f"{name}: unexpected external link {value}")
                continue
            target, fragment = resolve(path, value)
            if isinstance(target, str):
                errors.append(f"{name}: <{tag} {attribute}={value!r}> {target}")
            elif fragment and fragment not in pages.get(target, page).ids:
                errors.append(f"{name}: anchor #{fragment} not found for {value!r}")

    # Home and Projects contain the CHG-01 sections in every language
    for lang in LANGUAGES:
        for filename, wanted in SECTIONS.items():
            page = pages.get(DIST / lang / filename)
            if not page:
                continue
            for name, count in wanted.items():
                found = page.h2 if name == "h2" else page.classes.get(name, 0)
                if found != count:
                    errors.append(f"{lang}/{filename}: {found} x {name}, expected {count}")

    # CHG-02: decorative SVG hidden from screen readers; page weight; terminal and pipeline data
    for path, page in pages.items():
        name = path.relative_to(DIST).as_posix()
        if page.svg_visible:
            errors.append(f"{name}: {page.svg_visible} <svg> without aria-hidden=\"true\"")
        weight = path.stat().st_size
        for asset in page.assets:
            target = resolve(path, asset)[0]
            if not isinstance(target, str):
                weight += target.stat().st_size
                # Cache busting (D-15): ?v= must be the current content hash of the file
                version = parse_qs(urlsplit(asset).query).get("v", [""])[0]
                expected = hashlib.sha256(target.read_bytes()).hexdigest()[:10]
                if version != expected:
                    errors.append(f"{name}: {asset!r} has version {version!r}, file hash is {expected!r}")
        if weight > PAGE_BUDGET:
            errors.append(f"{name}: {weight} bytes with CSS and JS, over {PAGE_BUDGET}")
        for block_id, text in page.data.items():
            try:
                block = json.loads(text)
            except ValueError as error:
                errors.append(f"{name}: data block #{block_id} is not valid JSON ({error})")
                continue
            if block_id == "terminal-data":
                commands = [row[0] for row in block.get("help", [])[1:]]
                if tuple(commands) != TERMINAL_COMMANDS:
                    errors.append(f"{name}: terminal commands {commands}")
                if "{cmd}" not in block.get("notFound", ""):
                    errors.append(f"{name}: terminal 'not found' text lacks {{cmd}}")
                if sorted(block.get("languages", {})) != sorted(LANGUAGES):
                    errors.append(f"{name}: terminal lang targets {sorted(block.get('languages', {}))}")
            if block_id == "pipeline-data" and len(block.get("logs", [])) != 6:
                errors.append(f"{name}: pipeline demo has {len(block.get('logs', []))} log lines, expected 6")
    for lang in LANGUAGES:
        if "terminal-data" not in pages.get(DIST / lang / "index.html", Page()).data:
            errors.append(f"{lang}/index.html: no terminal data block")
        if "pipeline-data" not in pages.get(DIST / lang / "projects.html", Page()).data:
            errors.append(f"{lang}/projects.html: no pipeline data block")

    css = (DIST / "assets" / "style.css").read_text(encoding="utf-8")
    if not re.search(r"@media\s*\(prefers-reduced-motion:\s*reduce\)", css):
        errors.append("assets/style.css: no prefers-reduced-motion block")
    for declaration in re.findall(r"animation\s*:\s*([^;}]*infinite[^;}]*)", css):
        seconds = re.search(r"(\d*\.?\d+)(m?s)\b", declaration)
        duration = float(seconds.group(1)) / (1000 if seconds and seconds.group(2) == "ms" else 1) if seconds else 0
        if duration < MIN_LOOP_SECONDS:
            errors.append(f"assets/style.css: endless animation faster than {MIN_LOOP_SECONDS}s: {declaration.strip()!r}")

    # D-16, D-17: terminal placeholder on Home; visible language label in every page header
    for lang in LANGUAGES:
        home = pages.get(DIST / lang / "index.html")
        if home and not home.placeholders.get("terminal-input", "").strip():
            errors.append(f"{lang}/index.html: terminal input without a placeholder")
        for filename in PAGES:
            page = pages.get(DIST / lang / filename)
            if page and page.classes.get("language-label", 0) != 1:
                errors.append(f"{lang}/{filename}: no visible language label")

    # Root page: immediate redirect to the English home page, canonical URL and a visible link (CHG-01)
    root = pages.get(DIST / "index.html")
    if root:
        if root.refresh != ROOT_REDIRECT:
            errors.append(f"index.html: meta refresh is {root.refresh!r}, expected {ROOT_REDIRECT!r}")
        if root.canonical != SITE_URL + "en/index.html":
            errors.append(f"index.html: canonical is {root.canonical!r}, expected {SITE_URL}en/index.html")
        if ("a", "href", "en/index.html") not in root.links:
            errors.append("index.html: no visible link to en/index.html")
    for path, page in pages.items():
        if path != DIST / "index.html" and page.refresh:
            errors.append(f"{path.relative_to(DIST).as_posix()}: unexpected meta refresh")

    # Language switch and root fallback links: each link opens the same page in its own language (AC-01).
    for path, page in pages.items():
        if path.name == "404.html" and path.parent == DIST:
            continue
        name = path.relative_to(DIST).as_posix()
        found = sorted(code for code, _ in page.language_links)
        if found != sorted(LANGUAGES):
            errors.append(f"{name}: language links for {found}, expected one each for {sorted(LANGUAGES)}")
        filename = "index.html" if path.parent == DIST else path.name
        for code, href in page.language_links:
            if resolve(path, href)[0] != DIST / code / filename:
                errors.append(f"{name}: language link {code} goes to {href!r}, expected {code}/{filename}")

    for path in sorted(DIST.rglob("*")):
        if path.suffix not in (".html", ".css", ".js", ".json"):
            continue
        name = path.relative_to(DIST).as_posix()
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"\$\{?[A-Za-z_]\w*\}?", text):
            if path.suffix == ".html" or "$" in match.group():
                if not (path.suffix == ".js" and match.group() == "$"):
                    errors.append(f"{name}: template placeholder {match.group()}")
        # For HTML: visible text, then every attribute value and comment
        searched = [" ".join(pages[path].text), *pages[path].values] if path in pages else [text]
        if path.suffix == ".css":
            for match in re.finditer(CSS_RESOURCE, text):
                errors.append(f"{name}: CSS loads a resource: {match.group()!r}")
        if path in pages:
            for match in re.finditer(OVERCLAIM, " ".join(pages[path].text + list(pages[path].data.values()))):
                errors.append(f"{name}: overclaiming word {match.group()!r}")
        for label, pattern in FORBIDDEN.items():
            for match in (m for part in searched for m in re.finditer(pattern, part)):
                if label == "other e-mail" and match.group().rstrip(".") == ALLOWED_EMAIL:
                    continue
                errors.append(f"{name}: possible {label}: {match.group()!r}")
        if "�" in text:
            errors.append(f"{name}: replacement character (broken UTF-8)")

    keys = {lang: flatten(json.loads((I18N / f"{lang}.json").read_text(encoding="utf-8"))) for lang in LANGUAGES}
    every = set().union(*keys.values())
    for lang in LANGUAGES:
        for key in sorted(every - keys[lang]):
            errors.append(f"i18n/{lang}.json: missing key {key}")
    return errors, len(pages)


if __name__ == "__main__":
    problems, count = check()
    for problem in problems:
        print("FAIL", problem)
    print(f"{count} pages checked, {len(problems)} problem(s)")
    sys.exit(1 if problems else 0)
