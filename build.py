#!/usr/bin/env python3
"""Generate the static site in dist/ from src/. Standard library only."""
import hashlib
import json
import shutil
import sys
from html import escape
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
STAGING = ROOT / ".dist-new"  # pages are built here, then renamed to dist/

LANGUAGES = ("en", "ru", "kk")
SWITCH_ORDER = ("kk", "ru", "en")  # order of the language buttons
PAGES = {"home": "index.html", "education": "education.html", "projects": "projects.html",
         "contact": "contact.html", "privacy": "privacy.html"}

# Decorative icons for the "Beyond technology" list, in the order of the language files
BEYOND_ICONS = ("chess", "mountains", "map")

# Page-specific scripts after motion.js (all are progressive enhancement)
PAGE_SCRIPTS = {"contact": ("form.js",), "home": ("terminal.js",), "projects": ("pipeline.js",)}
# Commands of the Home terminal, in the order of the help list and the chips
TERMINAL_COMMANDS = ("help", "whoami", "about", "skills", "projects", "contact", "goals", "lang", "clear")

# Path of the live site on GitHub Pages. Only 404.html uses it: GitHub serves that
# page at any depth, so its links cannot be relative.
SITE_BASE = "/personal-website/"
SITE_URL = "https://ilyas-50.github.io" + SITE_BASE  # used for rel="canonical"
DEFAULT_LANGUAGE = "en"  # the root page redirects here
ROOT_ORDER = ("en", "kk", "ru")  # fallback links on the root page

# Public, language-independent facts
EMAIL = "ilyasworkspace50@gmail.com"
GITLAB = "gitlab.com/ilyasworkspace50"
LINKEDIN = "www.linkedin.com/in/yelubayev-ilyas"
REPOSITORY = "gitlab.com/ilyasworkspace50/cicd-pet-project"


ASSETS = {}  # file name in src/assets/ -> content hash, filled by build()


class BuildError(Exception):
    pass


def read(path):
    return path.read_text(encoding="utf-8")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def flatten(value, prefix=""):
    """Turn nested dicts and lists into {"nav.home": "Home", "subjects.0": ...}."""
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, list):
        items = enumerate(value)
    else:
        return {prefix: value}
    result = {}
    for key, child in items:
        result.update(flatten(child, f"{prefix}.{key}" if prefix else str(key)))
    return result


def load_translations():
    """Load all languages; fail if any key is missing or any text is empty."""
    data = {lang: json.loads(read(SRC / "i18n" / f"{lang}.json")) for lang in LANGUAGES}
    flat = {lang: flatten(data[lang]) for lang in LANGUAGES}
    every_key = set().union(*flat.values())
    problems = []
    for lang in LANGUAGES:
        problems += [f"{lang}.json: missing key '{key}'" for key in sorted(every_key - set(flat[lang]))]
        problems += [f"{lang}.json: empty or non-text value '{key}'" for key, value in flat[lang].items()
                     if not isinstance(value, str) or not value.strip()]
    if problems:
        raise BuildError("\n".join(problems))
    return data


def render(template_name, values):
    template = Template(read(SRC / "templates" / template_name))
    try:
        return template.substitute(values)
    except KeyError as error:
        raise BuildError(f"{template_name}: no value or translation for ${error.args[0]}") from error


def list_items(values, indent=8):
    """<li> elements for a list of plain strings."""
    return "\n".join(f"{' ' * indent}<li>{escape(item)}</li>" for item in values)


def string_lists(value, prefix=""):
    """Yield (key, list) for every list of strings, at any depth: server.tools -> server_tools."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield from string_lists(child, f"{prefix}_{key}" if prefix else key)
    elif isinstance(value, list) and value and all(isinstance(item, str) for item in value):
        yield prefix, value


def illustrations():
    """Inline SVG drawings from src/templates/svg/: $svg_network, $svg_server, ... (decorative)."""
    return {f"svg_{path.stem}": read(path).strip() for path in sorted((SRC / "templates" / "svg").glob("*.svg"))}


def beyond_items(text, svgs):
    """'Beyond technology' list with one decorative icon per item."""
    if len(text["beyond"]) != len(BEYOND_ICONS):
        raise BuildError(f"beyond: {len(text['beyond'])} items but {len(BEYOND_ICONS)} icons in BEYOND_ICONS")
    return "\n".join(f'            <li>{svgs["svg_" + icon]}<span>{escape(item)}</span></li>'
                     for icon, item in zip(BEYOND_ICONS, text["beyond"]))


def skill_groups(text):
    """Skills grouped by area: a heading and a row of tags per group, no levels."""
    return "\n".join(
        f'          <section class="skill-group">\n'
        f'            <h3>{escape(group["name"])}</h3>\n'
        f'            <ul class="chips">\n{list_items(group["items"], 14)}\n            </ul>\n'
        f'          </section>'
        for group in text["skill_groups"])


def stage_items(text):
    """CI/CD stages as list items; the deploy stage is marked as planned, not built (FR-12)."""
    rows = []
    for stage in text["stages"]:
        tool = f'<span class="stage-tool">{escape(stage["tool"])}</span>' if "tool" in stage else ""
        rows.append(f'        <li class="stage"><span class="stage-name">{escape(stage["name"])}</span>{tool}</li>')
    rows.append(f'        <li class="stage stage-planned"><span class="stage-name">{escape(text["deploy"])}</span>'
                f'<span class="stage-status">{escape(text["ui"]["planned"])}</span></li>')
    return "\n".join(rows)


def page_values(text):
    """Escaped template values: "nav.home" becomes $nav_home."""
    values = {key.replace(".", "_"): escape(value) for key, value in flatten(text).items()}
    values.update(email=EMAIL, repo_url=f"https://{REPOSITORY}", repo_text=REPOSITORY)
    # Every list of strings in the language file becomes $<key>_items, e.g. $subjects_items
    # or $server_features_items.
    for key, value in string_lists(text):
        values[f"{key}_items"] = list_items(value)
    values["skill_groups"] = skill_groups(text)
    svgs = illustrations()
    values.update(svgs)
    values["beyond_icon_items"] = beyond_items(text, svgs)
    values["stage_items"] = stage_items(text)
    links = ((f"mailto:{EMAIL}", values["contact_email"], EMAIL),
             (f"https://{GITLAB}", values["contact_gitlab"], GITLAB),
             (f"https://{LINKEDIN}", values["contact_linkedin"], LINKEDIN))
    items = "\n".join(f'          <li><a href="{url}"><span class="contact-label">{label}</span>'
                      f'<span class="contact-value">{shown}</span></a></li>'
                      for url, label, shown in links)
    values["contact_links"] = f'        <ul class="contact-list">\n{items}\n        </ul>'
    buttons = "\n".join(f'          <li><a class="button button-quiet" href="{url}">{label}</a></li>'
                        for url, label, _ in links)
    values["contact_buttons"] = f'        <ul class="actions">\n{buttons}\n        </ul>'
    return values


def terminal_data(lang, text, data):
    """Answers of the Home terminal, taken only from the language file (CHG-02).

    Returned as JSON for <script type="application/json">; "</" is escaped so the
    text cannot end the script element."""
    term = text["terminal"]
    missing = [name for name in TERMINAL_COMMANDS if name not in term["help"]]
    if missing:
        raise BuildError(f"{lang}.json: terminal.help lacks {missing}")
    answers = {
        "prompt": term["prompt"], "notFound": term["not_found"], "langUsage": term["lang_usage"],
        "opening": term["opening"], "current": lang,
        "help": [term["help_title"]] + [[name, term["help"][name]] for name in TERMINAL_COMMANDS],
        "whoami": [text["name"], text["role"], text["location"]],
        "about": [text["about"]] + [f"• {item}" for item in text["interests"]],
        "skills": [f'{group["name"]}: {", ".join(group["items"])}' for group in text["skill_groups"]],
        "projects": [{"text": text["project_name"], "href": "projects.html#project-heading"},
                     {"text": text["server"]["name"], "href": "projects.html#server-heading"},
                     {"text": text["schedule"]["name"], "href": "projects.html#schedule-heading"}],
        "contact": [{"text": f'{text["contact"]["email"]}: {EMAIL}', "href": f"mailto:{EMAIL}"},
                    {"text": f'{text["contact"]["gitlab"]}: {GITLAB}', "href": f"https://{GITLAB}"},
                    {"text": f'{text["contact"]["linkedin"]}: {LINKEDIN}', "href": f"https://{LINKEDIN}"}],
        "goals": [f"• {goal}" for goal in text["goals"]] + [f'{text["ui"]["long_term"]}: {text["long_term"]}'],
        "languages": {code: {"name": data[code]["language"]["name"], "href": f"../{code}/index.html"}
                      for code in LANGUAGES},
    }
    return json.dumps(answers, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def asset_versions():
    """Short content hash of every file in src/assets/, used as ?v= on each reference.

    A changed file gets a new URL, so no browser can combine new HTML with an old cached
    style.css or script after a deploy (D-15)."""
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest()[:10]
            for path in sorted((SRC / "assets").iterdir()) if path.is_file()}


def asset_url(prefix, name):
    return f"{prefix}assets/{name}?v={ASSETS[name]}"


def build_page(lang, page, text, data):
    values = page_values(text)
    filename = PAGES[page]
    values["lang"] = lang
    values["title"] = f"{values['name']}: {values['nav_' + page]}"
    values["nav_links"] = "\n".join(
        '          <li><a href="{}"{}>{}</a></li>'.format(
            target, ' aria-current="page"' if key == page else "", values["nav_" + key])
        for key, target in PAGES.items())
    values["language_links"] = "\n".join(
        '          <li><a href="../{0}/{1}" lang="{0}" hreflang="{0}" aria-label="{3}, {4}"{2}>{3}</a></li>'.format(
            code, filename, ' aria-current="true"' if code == lang else "",
            escape(data[code]["language"]["code"]), escape(data[code]["language"]["name"]))
        for code in SWITCH_ORDER)
    if page == "projects":
        demo = text["demo"]
        if len(demo["logs"]) != len(text["stages"]) + 1:
            raise BuildError(f"{lang}.json: demo.logs needs one line per stage plus one for deploy")
        values["pipeline_json"] = json.dumps(
            {key: demo[key] for key in ("run", "again", "running", "passed", "logs")},
            ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    if page == "home":
        values["terminal_json"] = terminal_data(lang, text, data)
        values["terminal_chip_items"] = "\n".join(
            f'            <li><button class="chip-button" type="button" data-command="{name}">{name}</button></li>'
            for name in TERMINAL_COMMANDS if name != "lang")
        values["terminal"] = render("terminal.html", values).rstrip()
    values["content"] = render(f"{page}.html", values).rstrip()
    values["style_url"] = asset_url("../", "style.css")
    values["scripts"] = "".join(f'  <script src="{asset_url("../", name)}" defer></script>\n'
                                for name in ("motion.js",) + PAGE_SCRIPTS.get(page, ()))
    write(STAGING / lang / filename, render("layout.html", values))


def build_standalone(data):
    """Root page that redirects to the English home page, and the trilingual 404 page."""
    en = data["en"]
    shared = {"description": escape(en["description"]), "skip": escape(en["ui"]["skip"])}

    # Root: immediate redirect without JavaScript; the links are a visible fallback.
    target = f"{DEFAULT_LANGUAGE}/index.html"
    head = (f'  <meta http-equiv="refresh" content="0; url={target}">\n'
            f'  <link rel="canonical" href="{SITE_URL}{target}">\n')
    blocks = "\n".join(
        f'      <section lang="{code}">\n'
        f'        <p>{escape(data[code]["redirect"]["text"])}</p>\n'
        f'        <p><a class="button button-light" href="{code}/index.html" hreflang="{code}">'
        f'{escape(data[code]["redirect"]["link"])}</a></p>\n'
        f'      </section>'
        for code in ROOT_ORDER)
    content = f'      <h1>{escape(en["name"])}</h1>\n{blocks}'
    write(STAGING / "index.html", render("standalone.html", dict(
        shared, style_url=asset_url("", "style.css"), head_extra=head, title=escape(en["name"]), content=content)))

    # 404.html is served at any depth, so its links start at SITE_BASE.
    blocks = "\n".join(
        f'      <section lang="{code}">\n'
        f'        <h2>{escape(data[code]["not_found"]["title"])}</h2>\n'
        f'        <p><a class="button button-light" href="{SITE_BASE}{code}/index.html">'
        f'{escape(data[code]["not_found"]["home"])}</a></p>\n'
        f'      </section>'
        for code in SWITCH_ORDER)
    content = f'      <h1 class="error-code">404</h1>\n{blocks}'
    write(STAGING / "404.html", render("standalone.html", dict(
        shared, style_url=asset_url(SITE_BASE, "style.css"), head_extra="", title=f'404: {escape(en["not_found"]["title"])}', content=content)))


def build():
    global ASSETS
    data = load_translations()
    ASSETS = asset_versions()
    shutil.rmtree(STAGING, ignore_errors=True)  # left over from an interrupted build
    try:
        for lang in LANGUAGES:
            for page in PAGES:
                build_page(lang, page, data[lang], data)
        build_standalone(data)
        shutil.copytree(SRC / "assets", STAGING / "assets")
        # Everything rendered: only now replace the old site.
        if DIST.exists():
            shutil.rmtree(DIST)
        STAGING.rename(DIST)
    finally:
        shutil.rmtree(STAGING, ignore_errors=True)
    print(f"Built {len(LANGUAGES) * len(PAGES)} pages, index.html and 404.html in {DIST}")


if __name__ == "__main__":
    try:
        build()
    except (BuildError, OSError, ValueError) as error:
        sys.exit(f"Build failed:\n{error}")
