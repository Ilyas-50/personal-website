#!/usr/bin/env python3
"""Browser tests for the built site (T-02 to T-17 in TEST_REPORT.md).

Test tooling only, not part of the site: needs Playwright for Python with Chromium
(pip install playwright && python -m playwright install chromium).
Optional: axe-core (npm i axe-core) for the automated WCAG check.

Usage:
  python tests/browser_tests.py BASE_URL [path/to/axe.min.js]
BASE_URL is the site root ending in /personal-website/, for example the live site
https://ilyas-50.github.io/personal-website/ or a local copy served under that path.
"""
import json
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

LANGS = ("en", "ru", "kk")
PAGES = ("index.html", "education.html", "projects.html", "contact.html", "privacy.html")
WIDTHS = (320, 360, 768, 1366)
RESULTS = Path(__file__).resolve().parent / "evidence" / "browser_results.json"
EMAIL = "ilyasworkspace50@gmail.com"
NAV_CAPTURE = "window.__nav=[];if(window.navigation)navigation.addEventListener('navigate',e=>window.__nav.push(e.destination.url));"
ERRORS = {
    "en": ("Enter your name (1–60 characters).", "Enter a message (10–1000 characters)."),
    "ru": ("Введите имя (1–60 символов).", "Введите сообщение (10–1000 символов)."),
    "kk": ("Атыңызды енгізіңіз (1–60 таңба).", "Хабарлама енгізіңіз (10–1000 таңба)."),
}

results = []


def record(test_id, name, failures, detail):
    results.append({"id": test_id, "name": name, "passed": not failures,
                    "actual": detail if not failures else "; ".join(failures[:6]) + (f" (+{len(failures) - 6} more)" if len(failures) > 6 else "")})
    print(("PASS" if not failures else "FAIL"), test_id, name, "-", results[-1]["actual"])


def main(base, axe_path=None):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1366, "height": 800})
        page = ctx.new_page()
        console = []
        page.on("console", lambda m: console.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console.append(str(e)))
        all_pages = [f"{l}/{p_}" for l in LANGS for p_ in PAGES]

        # T-02 navigation: every menu item from every page, current item marked
        fails, clicks = [], 0
        for start in all_pages:
            lang = start.split("/")[0]
            for target in PAGES:
                page.goto(base + start)
                page.click(f'.main-nav a[href="{target}"]'); clicks += 1
                if not page.url.endswith(f"/{lang}/{target}"):
                    fails.append(f"{start} -> {target} opened {page.url}")
                cur = page.get_attribute(".main-nav a[aria-current=page]", "href")
                if cur != target:
                    fails.append(f"{target}: aria-current on {cur}")
        record("T-02", "Navigation from every page", fails, f"{clicks} menu clicks on 15 pages: every section opened in 1 click, current item marked")

        # T-03 language switch from every page keeps the page
        fails, n = [], 0
        for start in all_pages:
            for code in LANGS:
                if start.startswith(code + "/"):
                    continue
                page.goto(base + start)
                page.click(f'.language a[hreflang="{code}"]'); n += 1
                want = f"/{code}/{start.split('/')[1]}"
                lang = page.get_attribute("html", "lang")
                if not page.url.endswith(want) or lang != code:
                    fails.append(f"{start} -> {code}: {page.url} lang={lang}")
        record("T-03", "Language switch from every page", fails, f"{n} switches: same page opened, html lang changed")

        # T-04 root page opens the English home page at once, with and without JavaScript (CHG-01)
        fails = []
        for label, context in (("JS on", ctx), ("JS off", browser.new_context(java_script_enabled=False))):
            tab = context.new_page()
            tab.goto(base)
            try:
                tab.wait_for_url("**/en/index.html", timeout=3000)
            except Exception:
                fails.append(f"{label}: stayed on {tab.url}")
            if tab.get_attribute("html", "lang") != "en":
                fails.append(f"{label}: lang {tab.get_attribute('html', 'lang')}")
            tab.close()
        root = page.request.get(base).text()
        for want in ('<meta http-equiv="refresh" content="0; url=en/index.html">',
                     '<link rel="canonical" href="https://ilyas-50.github.io/personal-website/en/index.html">',
                     'href="en/index.html"', 'href="kk/index.html"', 'href="ru/index.html"'):
            if want not in root:
                fails.append(f"root page lacks {want}")
        record("T-04", "Root page redirects to English", fails, "root URL opens en/index.html at once with and without JavaScript; meta refresh 0, canonical URL and visible fallback links to en, kk, ru")

        # T-05 responsive: no horizontal scroll, no element wider than the viewport
        fails = []
        for w in WIDTHS:
            vp = browser.new_page(viewport={"width": w, "height": 800})
            for path in all_pages:
                vp.goto(base + path)
                sw = vp.evaluate("document.documentElement.scrollWidth")
                wide = vp.evaluate("""w=>[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>w+0.5&&getComputedStyle(e).position!=='absolute').map(e=>e.tagName+'.'+e.className).slice(0,3)""", w)
                # menu: nothing scrolled out of view, cut off or outside the viewport
                menu = vp.evaluate("""w=>[...document.querySelectorAll('.main-nav ul, .main-nav a, .language a, .site-name')].filter(e=>{const r=e.getBoundingClientRect();return r.left<-0.5||r.right>w+0.5||(e.clientWidth&&e.scrollWidth>e.clientWidth)}).map(e=>e.textContent.trim().slice(0,20)).slice(0,3)""", w)
                if sw > w or wide or menu:
                    fails.append(f"{w}px {path or '/'}: scrollWidth {sw} {wide} clipped {menu}")
            vp.close()
        record("T-05", "Responsive layout 320/360/768/1366 px", fails, f"{len(WIDTHS) * 15} page views: no horizontal scrolling, no element past the viewport, no clipped menu item")

        # T-06 touch targets >= 44 px, body text >= 16 px (NFR-02)
        fails = []
        vp = browser.new_page(viewport={"width": 360, "height": 800})
        for path in all_pages:
            vp.goto(base + path)
            small = vp.evaluate("""[...document.querySelectorAll('a,button,input,textarea')].filter(e=>e.offsetParent&&!e.matches('p a:not(.button)')&&!e.classList.contains('skip-link')).map(e=>{const r=e.getBoundingClientRect();return [e.textContent.trim().slice(0,15),Math.round(r.width),Math.round(r.height)]}).filter(x=>x[1]<44||x[2]<44)""")
            size = vp.evaluate("parseFloat(getComputedStyle(document.body).fontSize)")
            if small or size < 16:
                fails.append(f"{path or '/'}: {small} body {size}px")
        vp.close()
        record("T-06", "Touch targets and text size", fails, "all buttons, menu and form controls >= 44x44 px; body text 16 px (inline links in sentences excepted, WCAG 2.5.8)")

        # T-07 Home content (AC-03, CHG-01): sections in order, list sizes, role line and city
        fails = []
        headings = {"en": ["About me", "Currently working on", "Skills and tools", "Beyond technology", "Goals", "Contact"],
                    "ru": ["Обо мне", "Сейчас работаю над", "Навыки и инструменты", "Вне технологий", "Цели", "Контакты"],
                    "kk": ["Мен туралы", "Қазір немен айналысамын", "Дағдылар мен құралдар", "Технологиядан тыс", "Мақсаттар", "Байланыс"]}
        hero = {"en": ("Yelubayev Ilyas", "Almaty, Kazakhstan"), "ru": ("Елубаев Ильяс", "Алматы, Казахстан"),
                "kk": ("Елубаев Ильяс", "Алматы, Қазақстан")}
        for lang in LANGS:
            page.goto(base + f"{lang}/index.html")
            found = page.locator("main h2").all_inner_texts()
            if found != headings[lang]:
                fails.append(f"{lang}: headings {found}")
            name, city = hero[lang]
            if page.inner_text("main h1") != name or page.inner_text(".location") != city or not page.inner_text(".role").strip():
                fails.append(f"{lang}: hero name, role or city")
            sizes = page.evaluate("[...document.querySelectorAll('main .list')].map(u=>u.children.length)")
            chips = page.evaluate("[...document.querySelectorAll('.skill-group .chips')].map(u=>u.children.length)")
            if sizes != [4, 3, 3, 5] or chips != [5, 7, 5, 2]:
                fails.append(f"{lang}: list sizes {sizes}, skill groups {chips}")
            last = page.evaluate("[...document.querySelectorAll('main section')].pop().querySelectorAll('.actions a').length")
            if last != 3:
                fails.append(f"{lang}: contact buttons in last section: {last}")
        record("T-07", "Home: sections, role, city, contact buttons", fails, "6 sections in order in 3 languages; 4 interests, 3 current items, 4 skill groups (5/7/5/2 tools), 3 hobbies, 5 goals; role line and city; 3 contact buttons last")

        # T-08 Education (AC-05, AC-06)
        fails = []
        for lang, wants in (("en", ("KBTU", "Computer Systems and Software", "2024–2028", "Gymnasium No. 144")),
                            ("ru", ("КБТУ", "Вычислительная техника", "2024–2028", "Гимназия № 144")),
                            ("kk", ("ҚБТУ", "Есептеу техникасы", "2024–2028", "№ 144 гимназия"))):
            page.goto(base + f"{lang}/education.html")
            text = page.inner_text("main")
            fails += [f"{lang}: '{w}' missing" for w in wants if w not in text]
            count = page.locator(".subjects li").count()
            if count != 19:
                fails.append(f"{lang}: {count} subjects")
            if re.search(r"(?i)\bGPA\b|grade|оценк|балл|\b[A-F][+-]?\s*\(|\b\d\.\d{1,2}\b", text):
                fails.append(f"{lang}: grade-like text")
        record("T-08", "Education content, no grades", fails, "KBTU, major, 2024–2028, Gymnasium No. 144 and 19 subjects per language; no grades or GPA")

        # T-09 Projects (AC-07, AC-08)
        fails = []
        for lang in LANGS:
            page.goto(base + f"{lang}/projects.html")
            text = page.inner_text("main")
            fails += [f"{lang}: '{w}' missing" for w in ("GitLab CI", "Nexus", "SonarQube", "Vault") if w not in text]
            stages = page.locator(".pipeline .stage").count()
            planned = page.locator(".pipeline .stage-planned").count()
            href = page.get_attribute(".card a.button", "href")
            if stages != 6 or planned != 1:
                fails.append(f"{lang}: {stages} stages, {planned} planned")
            if href != "https://gitlab.com/ilyasworkspace50/cicd-pet-project":
                fails.append(f"{lang}: repository link {href}")
            if re.search(r"(?i)\bdeploys\b|deployed to|развёрнут|развернут|орналастырылды", text):
                fails.append(f"{lang}: deployment claim")
            # CHG-01: three project cards; server with 5 features; activities include the Startup Club
            titles = page.locator(".project-title").count()
            features = page.locator('[aria-labelledby="server-heading"] .list li').count()
            activities = page.locator("main .grid section:last-child .list li").all_inner_texts()
            if titles != 3 or features != 5 or not any("Startup Club" in a for a in activities):
                fails.append(f"{lang}: {titles} projects, {features} server features, activities {activities}")
            if "Playwright" not in page.inner_text('[aria-labelledby="schedule-heading"]'):
                fails.append(f"{lang}: schedule card without Playwright")
        record("T-09", "Projects: three project cards, pipeline, tools, repository", fails, "3 project cards (devops-api, home server with 5 features, schedule monitoring); 5 built stages plus deploy marked planned; GitLab CI, SonarQube, Nexus, Vault and the repository link in 3 languages; no deployment claim")

        # T-10 contact form: empty input (AC-09)
        fails = []
        for lang in LANGS:
            page.add_init_script(NAV_CAPTURE)
            page.goto(base + f"{lang}/contact.html")
            page.click("#contact-form button[type=submit]")
            shown = page.locator(".error").all_inner_texts()
            nav = page.evaluate("window.__nav")
            focused = page.evaluate("document.activeElement.id")
            if tuple(shown) != ERRORS[lang] or nav or focused != "name":
                fails.append(f"{lang}: {shown} nav={nav} focus={focused}")
        record("T-10", "Form: empty input", fails, "both messages shown in the page language, focus moved to Name, no e-mail opened")

        # T-11 contact form: too long and too short (FR-10 limits)
        fails = []
        cases = (("x" * 61, "Valid message text", (ERRORS["en"][0], "")),
                 ("Ann", "y" * 1001, ("", ERRORS["en"][1])),
                 ("Ann", "short", ("", ERRORS["en"][1])),
                 ("   ", "Valid message text", (ERRORS["en"][0], "")))
        for name, message, want in cases:
            page.goto(base + "en/contact.html")
            page.fill("#name", name); page.fill("#message", message)
            page.click("#contact-form button[type=submit]")
            got = tuple(page.locator(".error").nth(i).inner_text() for i in (0, 1))
            if got != want or page.evaluate("window.__nav"):
                fails.append(f"name {len(name)} / message {len(message)}: {got}")
        # limits are shown before submitting, and an error clears once the field is corrected
        page.goto(base + "en/contact.html")
        if page.locator(".hint").count() != 2 or not all(page.locator(".hint").nth(i).is_visible() for i in (0, 1)):
            fails.append("length hints not visible")
        page.click("#contact-form button[type=submit]")
        page.fill("#name", "Ann"); page.fill("#message", "Valid message text")
        if any(page.locator(".error").all_inner_texts()) or page.locator("[aria-invalid=true]").count():
            fails.append("errors stay after the fields are corrected")
        # boundaries that must pass
        for name, message in (("x" * 60, "y" * 1000), ("A", "y" * 10)):
            page.goto(base + "en/contact.html")
            page.fill("#name", name); page.fill("#message", message)
            page.click("#contact-form button[type=submit]")
            page.wait_for_timeout(200)
            if not page.evaluate("window.__nav"):
                fails.append(f"boundary name {len(name)} / message {len(message)} rejected")
        record("T-11", "Form: too long, too short, boundaries", fails, "61-char name, 1001-char and 5-char messages and a blank name rejected; 60/1000 and 1/10 accepted")

        # T-12 contact form: valid input opens mailto (AC-10)
        fails = []
        for lang, name, msg in (("en", "Test User", "Hello, I would like to talk about an internship."),
                                ("kk", "Әлия", "Сәлеметсіз бе! Қысқа хабарлама."),
                                ("ru", "Иван", "Здравствуйте!\nВторая строка.")):
            page.goto(base + f"{lang}/contact.html")
            page.fill("#name", name); page.fill("#message", msg)
            page.click("#contact-form button[type=submit]")
            page.wait_for_timeout(300)
            nav = page.evaluate("window.__nav")
            from urllib.parse import urlsplit, parse_qs
            if not nav or not nav[-1].startswith(f"mailto:{EMAIL}?"):
                fails.append(f"{lang}: {nav}"); continue
            q = parse_qs(urlsplit(nav[-1]).query)
            if q.get("subject") != [name] or q.get("body", [""])[0] != msg.replace("\n", "\r\n") + "\r\n\r\n" + name:
                fails.append(f"{lang}: {q}")
            if not page.locator("#no-app").is_visible() or EMAIL not in page.inner_text("#no-app"):
                fails.append(f"{lang}: no-app hint not shown")
        record("T-12", "Form: valid input opens e-mail", fails, "mailto to the author with name as subject and message plus name as body; Cyrillic, Kazakh letters and line breaks encoded correctly")

        # T-13 footer privacy link keeps the language (AC-13)
        fails = []
        for start in all_pages:
            page.goto(base + start)
            page.click('.footer-links a[href="privacy.html"]')
            lang = start.split("/")[0]
            if not page.url.endswith(f"/{lang}/privacy.html") or page.get_attribute("html", "lang") != lang:
                fails.append(f"{start}: {page.url}")
        record("T-13", "Footer privacy link", fails, "15 pages: footer link opens the privacy statement in the same language")

        # T-14 accessibility: automated WCAG 2.2 A/AA check with axe-core
        if axe_path:
            fails, n = [], 0
            axe = open(axe_path, encoding="utf-8").read()
            for w in (360, 1366):
                vp = browser.new_page(viewport={"width": w, "height": 800})
                for path in all_pages + ["no-such-page.html"]:
                    vp.goto(base + path); vp.add_script_tag(content=axe)
                    res = vp.evaluate("async()=>(await axe.run(document,{runOnly:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']})).violations.map(v=>v.id+':'+v.nodes.length)")
                    n += 1
                    if res:
                        fails.append(f"{w}px {path or '/'}: {res}")
                vp.close()
            record("T-14", "Accessibility: axe-core WCAG 2.2 AA", fails, f"{n} page views at 360 and 1366 px: 0 violations (contrast, lang, names, landmarks, alt)")

        # T-15 keyboard: skip link first, every control reachable with visible focus (AC-12)
        fails = []
        kb = browser.new_page(viewport={"width": 360, "height": 800})
        for path in all_pages:
            kb.goto(base + path)
            focusable = kb.evaluate("[...document.querySelectorAll('a[href],button,input,textarea')].filter(e=>e.offsetParent||e.classList.contains('skip-link')).length")
            kb.keyboard.press("Tab")
            first = kb.evaluate("[document.activeElement.className, document.activeElement.getBoundingClientRect().top>=0]")
            if first[0] != "skip-link" or not first[1]:
                fails.append(f"{path or '/'}: first Tab on {first}")
            kb.keyboard.press("Enter")
            if kb.evaluate("document.activeElement.id") != "main":
                fails.append(f"{path or '/'}: skip link did not move focus to main")
            kb.goto(base + path)
            for _ in range(focusable + 2):
                kb.keyboard.press("Tab")
                # Mark each focused element, so identical links (menu and footer) count separately
                info = kb.evaluate("(()=>{const e=document.activeElement;e.dataset.tabbed='1';const s=getComputedStyle(e);return [e.outerHTML.slice(0,60),s.outlineStyle,parseFloat(s.outlineWidth)]})()")
                if info[0].startswith("<body"):
                    break
                if info[1] == "none" or info[2] < 2:
                    fails.append(f"{path or '/'}: no visible focus on {info[0]}")
            reached = kb.evaluate("document.querySelectorAll('[data-tabbed]:not(body)').length")
            if reached < focusable:
                fails.append(f"{path or '/'}: reached {reached} of {focusable} controls")
        kb.close()
        record("T-15", "Keyboard and skip link", fails, "on 15 pages: first Tab is the skip link, Enter moves focus to main, Tab reaches every control with a 3 px outline")

        # T-16 without JavaScript (NFR-08)
        fails = []
        nojs = browser.new_context(java_script_enabled=False).new_page()
        for start in all_pages:
            nojs.goto(base + start)
            if nojs.locator(".main-nav a").count() != 5 or nojs.locator(".language a").count() != 3:
                fails.append(f"{start}: navigation missing")
        nojs.goto(base + "en/contact.html")
        if nojs.locator("#contact-form").is_visible() or nojs.locator(".contact-list a").count() != 3:
            fails.append("contact page without JS")
        nojs.goto(base + "kk/education.html")
        nojs.click('.language a[hreflang="ru"]')
        if not nojs.url.endswith("/ru/education.html"):
            fails.append("language switch without JS")
        record("T-16", "Works without JavaScript", fails, "content, menu and language switch work; form hidden, 3 contact links shown")

        # T-17 console errors and 404 for unknown paths
        fails = []
        for path in all_pages:
            page.goto(base + path)
        if console:
            fails.append(f"console errors: {console[:3]}")
        resp = page.goto(base + "en/no-such-page.html")
        if resp.status != 404 or page.locator(".error-code").count() != 1:
            fails.append(f"404: status {resp.status}")
        css = page.evaluate("getComputedStyle(document.body).backgroundColor")
        if css in ("rgba(0, 0, 0, 0)", "rgb(255, 255, 255)"):
            fails.append("404 page has no stylesheet")
        for code in LANGS:
            page.goto(base + "en/no-such-page.html")
            page.click(f'section[lang="{code}"] a')
            if not page.url.endswith(f"/{code}/index.html"):
                fails.append(f"404 -> {code}: {page.url}")
        record("T-17", "No script errors; 404 page", fails, "no console errors on 15 pages; unknown URL returns 404 with the styled trilingual page; its 3 links open the home pages")
        browser.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1].rstrip("/") + "/", sys.argv[2] if len(sys.argv) > 2 else None)
    json.dump(results, open(RESULTS, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    failed = sum(not r["passed"] for r in results)
    print(f"{len(results) - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
