# Test report: personal website of Yelubayev Ilyas

Date: 5 December 2026. Tester: Claude (AI assistant), on behalf of the author.
Updated for change request CHG-01 (root redirect, new content, richer Home and Projects).
Site under test: build at commit `74056a8` with tests at `11a75e4` (local) for T-01 to T-19.
The live tests T-20 to T-23 were run on the site <https://ilyas-50.github.io/personal-website/> as
deployed before commit `2fdb732` and have not been repeated.

## 1. Environment

| Item | Version or detail |
|---|---|
| Build and static checks | Python 3.10.12, standard library only (`build.py`, `tests/check_site.py`, `tests/fault_injection.py`) |
| Browser tests (local) | Python 3.13.18, Playwright 1.63 with headless Chromium 158, in a Linux cloud workspace; `dist/` served under `/personal-website/` by a local server that returns `404.html` with status 404 for unknown paths, as GitHub Pages does |
| Accessibility scanner | axe-core 4.14.1, rules WCAG 2.0/2.1 A and AA and WCAG 2.2 AA |
| Live tests | Built-in browser of the Claude desktop app (Chromium-based) on the author's Windows computer |
| Hosting | GitHub Pages, workflow `.github/workflows/pages.yml` publishes `dist/` on push to `main` |
| Not available | Firefox and WebKit engines could not be downloaded in the test environment; real phones; screen readers |

How to repeat: `python tests/check_site.py` and `python tests/fault_injection.py`; for browser tests install Playwright with Chromium and run
`python tests/browser_tests.py https://ilyas-50.github.io/personal-website/ [axe.min.js]`.

## 2. Test results

Screenshots in `tests/evidence/` were taken before the review fixes, so they show the old menu and form.
Evidence: files in `tests/evidence/`; `browser_results.json` holds the output of T-02 to T-17.

| ID | Requirement / AC | Steps | Expected | Actual | Result | Evidence |
|---|---|---|---|---|---|---|
| T-01 | FR-03, NFR-04, NFR-05, AC-02, AC-06, AC-08, CHG-01, CHG-02 | Run `tests/check_site.py` on `dist/` | All local links and assets resolve under `/personal-website/`; html `lang` matches folder; title, meta description, one h1 and skip link on every page; no placeholders, forbidden data or broken UTF-8; i18n keys equal. CHG-01: root redirect, Home sections, project cards, no overclaiming. CHG-02: every `<svg>` aria-hidden; page + CSS + JS ≤ 500 KB; terminal and pipeline data blocks complete (script text scanned too); reduced-motion block; no endless animation under 0.5 s | First run: 4 broken links in `404.html` (D-13). After fix: 0 problems. Re-run at `efaa6ea` (CHG-02): 17 pages, 0 problems; largest page 48.7 KB with CSS and JS | Pass at `efaa6ea` | Console output |
| T-02 | FR-01, AC-04 | From each of 15 pages click each of 5 menu items | Correct page opens in 1 click; current item has `aria-current` | 75 clicks, all correct | Pass | browser_results.json |
| T-03 | FR-02, AC-01 | From each of 15 pages switch to each other language | Same page opens; `html lang` changes | 30 switches, all correct | Pass | browser_results.json |
| T-04 | CHG-01 Part A, FR-02 | Open the root URL with JavaScript on and off; read the root page source | `en/index.html` opens at once; meta refresh `0; url=en/index.html`; `rel="canonical"` to the English home page; visible fallback links to en, kk, ru | As expected with and without JavaScript. Checked against a copy without the redirect: the test fails there, as it should | Pass | browser_results.json |
| T-05 | NFR-01, AC-11 | Open 15 language pages at 320, 360, 768, 1366 px | No horizontal scrolling; no element past the viewport (decoration clipped inside the viewport excepted); no menu item clipped | 60 page views, none, including the terminal and the illustrations. The first CHG-02 run flagged the hero network drawing, which the hero clips; the test now ignores clipped content, and a planted 900 px element still fails it | Pass | browser_results.json |
| T-06 | NFR-02 | Measure controls and body text at 360 px | Buttons, menu, form controls ≥ 44×44 px; body text ≥ 16 px | All met, now including the name input and message box, which the earlier version of this test skipped (inline links inside sentences are excepted, WCAG 2.5.8) | Pass | browser_results.json |
| T-07 | FR-04, AC-03, CHG-01 Part C | Read Home in 3 languages | Name, role line, city; sections About me, Currently working on, Skills and tools, Beyond technology, Goals, Contact in this order; 4 interests, 3 current items, 4 skill groups (5/7/5/2 tools), 3 hobbies with decorative icons, 5 goals; 3 contact buttons in the last section | As expected in en, ru and kk | Pass | browser_results.json |
| T-08 | FR-05, AC-05, AC-06 | Read Education in 3 languages | KBTU, major, 2024–2028, Gymnasium No. 144, 19 subjects; no grades or GPA | All present; 19 subjects each; no grade-like text | Pass | browser_results.json |
| T-09 | FR-06, FR-07, FR-12, AC-07, AC-08, CHG-01 | Read Projects in 3 languages | 3 project cards (devops-api, home Linux server with 5 items, schedule monitoring with Playwright); 5 built stages plus deploy marked planned; GitLab CI, SonarQube, Nexus, Vault; repository link; activities include the KBTU Startup Club; no deployment claim | As expected | Pass | browser_results.json |
| T-10 | FR-10, AC-09 | Submit empty form in en, ru, kk | Both messages in page language; focus to Name; no e-mail opens | As expected | Pass | local_ru_form_empty_*.png |
| T-11 | FR-10 | Submit name 61 chars; message 1001 and 5 chars; blank name; then 60/1000 and 1/10 chars | Invalid inputs rejected with message; boundary values accepted | As expected. Length hints visible before submitting; errors clear once fields are corrected | Pass | browser_results.json |
| T-12 | FR-10, AC-10 | Submit valid input in en, kk (Kazakh letters), ru (two lines) | `mailto:` to the author, subject = name, body = message + name, correctly encoded | Captured `mailto:` URL correct in all 3. Hint "If no e-mail app opened" with the address shown after submitting | Pass | browser_results.json |
| T-13 | FR-09, AC-13 | On 15 pages click footer Privacy link | Privacy page in the same language | All 15 correct | Pass | browser_results.json |
| T-14 | NFR-03 | axe-core on 15 language pages and the 404 page at 360 and 1366 px after all sections are revealed; again on Home after terminal commands and on Projects after a pipeline run, in 3 languages | 0 WCAG 2.2 AA violations | 35 page views, 0 violations | Pass | browser_results.json |
| T-15 | NFR-03, AC-12 | Keyboard only on 15 pages: Tab, Enter on skip link, Tab through all | Skip link first and visible; Enter moves focus to main; every control reached with visible outline | As expected (3 px outline) | Pass (see note) | local_skip_link_focus_360.png |
| T-16 | NFR-08 | JavaScript disabled: open 15 pages, Home, Projects, Contact; switch language | Content, menu, language switch work; contact form hidden, links shown; Home shows a static terminal with the whoami answer, no input or chips; all cards visible; pipeline as a static row without the demo | As expected | Pass | browser_results.json |
| T-17 | FR-11, AC-16 | Local: console on 15 pages; open unknown URL; click 3 links | No console errors; status 404; styled trilingual page; links open home pages | As expected | Pass | local_404_after_fix_*.png |
| T-18 | Checker reliability | Run `tests/fault_injection.py`: plant 23 faults one at a time in a copy (phone, birth date, GPA, token, password, private IP, other e-mail, wrong lang, placeholder, broken link, missing description, missing key, phone in an attribute, private IP in a comment, internal hostname, service with a port, CSS import, wrong language link, delayed root redirect, overclaiming word, missing project card, missing Home section, wrong canonical) and run T-01 | Every fault reported, exit code 1 | 23 of 23 reported | Pass | `tests/fault_injection.py` |
| T-19 | NFR-07, AC-15 (local part) | Change one string in `ru.json` in a copy, run `build.py` | Change appears in `ru/index.html` only; checker clean | As expected | Pass | Console output |
| T-20 | NFR-05 | Live: fetch 19 files; check protocol, secure context, charset, link schemes | All 200 over HTTPS; `UTF-8`; no `http:` links | All 200; secure context; UTF-8; 0 insecure links | Pass | Live browser |
| T-21 | NFR-05, AC-14 | Live: open `http://ilyas-50.github.io/personal-website/kk/education.html` | Redirect to `https://` and the page loads without warning | Landed on the `https://` URL, page shown | Pass | live_kk_education_after_http_redirect.jpg |
| T-22 | FR-11, AC-16 | Live: open `/personal-website/en/no-such-page.html` | Status 404; styled trilingual page; links to the 3 home pages | Status 404, but page unstyled and its links point to `/kk/index.html` etc. outside the site | Fail (D-13); re-test after push | live_404_before_fix_D-13.jpg |
| T-23 | FR-03, AC-02 | Live: read `kk/education.html` and `ru/index.html` | Kazakh letters (Ә Қ Ө Ұ Ү І …) and Cyrillic display; `lang="kk"` | Letters present and rendered; lang kk | Pass | live_kk_education_after_http_redirect.jpg |
| T-25 | CHG-02 feature A | Terminal in en, ru, kk: clear, help, whoami, xyz, projects, Up arrow, goals chip, clear, lang | 9 help rows; name in whoami; translated "command not found"; 3 project links; history; goals answer; empty after clear; lang opens Home in the target language; labelled input; polite live output | As expected in all three languages | Pass | browser_results.json, CHG-02_home_*.png |
| T-26 | CHG-02 feature B | Projects in en, ru, kk: Run pipeline twice | Stages pass in order; deploy stays dashed and never passed; last log line is the translated "planned, not built yet, skipped"; demo label shown; button reads "Run again" | As expected, both runs, all languages | Pass | browser_results.json, CHG-02_projects_*.png |
| T-27 | CHG-02, reduced motion | `prefers-reduced-motion: reduce`: open Home, Projects, Contact; run the pipeline | No running animations or transitions; all cards visible at once; no typing effect; pipeline runs without a spinning indicator | As expected | Pass | browser_results.json |
| T-28 | CHG-02, flashing (WCAG 2.3.1) | List endless animations on Home and Projects | Every cycle ≥ 0.334 s (≤ 3 per second) | Shortest 0.9 s (spinner); blinks and pulses 1–6 s | Pass | browser_results.json |
| T-29 | CHG-02, D-14 | 360 px: instant jump to the end of Home and Projects; open `projects.html#schedule-heading`; print emulation | No card above the bottom of the viewport stays hidden; all cards visible in print | Failed on the first CHG-02 build (D-14); passes after the fix | Fail, then Pass | browser_results.json |
| T-30 | D-15 | Block `style.css` (as with an old cached stylesheet) and open Home in en, ru, kk; count visible copies of the role line while typing and after | One visible copy at all times; the finished text equals the role line | Old build: 3 copies (reproduces D-15). After the fix: 1 copy while typing and after | Fail, then Pass | browser_results.json |
| T-31 | D-16 | Home in en, ru, kk at 320, 360 and 1366 px, before and after focusing the terminal input | Translated placeholder shown in full; input border with ≥ 3:1 contrast; blinking block cursor before focus, hidden on focus; translated hint line above the chips | Old build: no placeholder, transparent border (1.1:1), no cursor, no hint. After the fix: as expected | Fail, then Pass | browser_results.json |
| T-32 | D-17 | Education in en, ru, kk at 1366 and 360 px | Switch group bordered with ≥ 3:1 contrast; codes ≥ 15 px; from 768 px a translated label (Language / Язык / Тіл) before the codes | Old build: no border, 14 px codes, no label. After the fix: border 4.2:1, 15.2 px codes, label present | Fail, then Pass | browser_results.json |
| T-24 | NFR-08 (compatibility) | Run T-02 to T-17 in Chromium 158; T-20 to T-23 in the desktop app browser | Works in current browsers | Works in both Chromium-based browsers | Partial pass: Firefox, Safari and Edge not tested | — |

**Summary:** 29 tests. Local tests T-01 to T-19 and T-25 to T-29 pass at `efaa6ea` (CHG-02):
`check_site.py` 0 problems, `fault_injection.py` 30 of 30 faults reported, browser tests 21 of 21. After D-15: `check_site.py` 0 problems, 33 of 33 faults, 22 of 22 browser tests. After D-16 and D-17: `check_site.py` 0 problems, 35 of 35 faults, 24 of 24 browser tests.
Live tests T-20 to T-23 are from before CHG-01 and CHG-02 and have not been repeated, because
neither change is pushed yet; see section 5.

**Test-script correction (not a site defect):** the first run of T-15 reported that 1–2 controls
per page were not reached by Tab. The script identified elements by the start of their HTML,
and the footer Privacy and Contact links have the same HTML as the menu links, so they were
counted once. The script now marks each focused element; the site was not changed.

## 2a. Change request CHG-01

| Part | Change | Tests | Result |
|---|---|---|---|
| A | Root URL opens the English home page (meta refresh 0, canonical, visible fallback) | T-01, T-04, T-18 | Pass locally; live check pending push |
| B | New facts in en, ru, kk; no overclaiming words | T-01 (keys, tone), T-07, T-09, T-18 | Pass; wording needs the author's proofreading |
| C | Home: role line, city, About me, Currently working on, Skills by group, Beyond technology, Goals, contact buttons; Projects: three cards | T-01, T-05, T-06, T-07, T-09, T-14, T-15 | Pass |

## 2b. Change request CHG-02

| Item | Change | Tests | Result |
|---|---|---|---|
| Fact | 3rd-year student (enrolled 2024, expected 2028) in en, ru, kk | T-01, T-07 | Pass |
| Feature A | Interactive terminal in the Home hero; static whoami without JS | T-14, T-15, T-16, T-25 | Pass |
| Feature B | Simulated pipeline run, labelled as a demo; deploy never passes | T-14, T-16, T-26 | Pass |
| Illustrations | Inline SVG: hero network, three project drawings, three hobby icons, all aria-hidden | T-01, T-05, T-07, T-14 | Pass |
| Motion | Scroll reveal, card hover, nav underline, typed role line, staggered tags; reduced motion; no flashing | T-27, T-28, T-29 | Pass after D-14 |

## 3. Traceability: acceptance criteria → tests

| AC | Criterion (short) | Tests | Result |
|---|---|---|---|
| AC-01 | Language switch keeps the page | T-03 | Pass. The root page no longer offers a choice; it opens English (T-04) |
| AC-02 | Text, title, description in page language; Kazakh letters | T-01, T-23 | Pass (automatic); translation quality needs a human reader |
| AC-03 | Home: name, interests, goals | T-07 | Pass |
| AC-04 | Any section within 2 clicks | T-02 | Pass (1 click) |
| AC-05 | Education content | T-08 | Pass |
| AC-06 | No grades or documents | T-01, T-08 | Pass |
| AC-07 | Projects: purpose, five stages, tools, repository | T-09 | Pass |
| AC-08 | No secrets, tokens, internal IPs or hostnames | T-01, T-09, T-18 | Pass (the site has no images) |
| AC-09 | Empty form: message, no e-mail | T-10 | Pass |
| AC-10 | Valid form opens mail client pre-filled | T-12 | Pass for the generated `mailto:` link; opening a real mail application is manual |
| AC-11 | No horizontal scroll at 360 px | T-05 | Pass (also 320, 768, 1366 px) |
| AC-12 | Keyboard reachable, visible focus | T-15 | Pass |
| AC-13 | Footer privacy link, same language | T-13 | Pass |
| AC-14 | `http://` redirects to `https://` without warning | T-21 | Pass on the live site. The redirect and certificate are provided by GitHub Pages, not by this project; certificate details were not inspected |
| AC-15 | Changed string appears on the live site | T-19 | Partly tested: local build passes; the live part needs a push, which the author does |
| AC-16 | Mistyped URL shows trilingual 404 page | T-17, T-22 | Local pass; live fail (D-13), fixed in `2fdb732`, re-test after push |

## 4. Defects

| ID | Found by | Description | Cause | Fix | Commit | Re-test |
|---|---|---|---|---|---|---|
| D-13 | T-01, T-22 | On the live site the 404 page has no styles and its three home links lead to `https://ilyas-50.github.io/kk/index.html` etc., which do not exist | The site is a GitHub Pages project site under `/personal-website/`, but `build.py` wrote root-relative paths (`/assets/style.css`, `/<lang>/index.html`) for the 404 page, which was designed for a site at the domain root (Vercel) | `build.py` has `SITE_BASE = "/personal-website/"` and uses it for the 404 page's stylesheet and links | `2fdb732` | T-01 and T-17 pass locally. T-22 on the live site: pending the author's push |

| D-14 | T-29, screenshot review | After an instant jump (anchor link, find in page, full-page capture) cards in between stayed invisible; printing showed them blank | The scroll reveal only showed cards that crossed the viewport; a jump passes cards without an intersection event, and print kept the hidden state | `motion.js` also reveals every card above the bottom of the viewport on scroll, on hashchange and before printing; print CSS shows all cards without transition | `f1ce3a2` | T-29 passes; it fails on the build before the fix |

| D-15 | Author, live site in Chrome after the CHG-02 deploy; reproduced by T-30 | The page used the new HTML and JavaScript with the old `style.css` from the browser cache: unstyled terminal, command chips as a bullet list, very large black SVG icons, role line shown three times. Ctrl+F5 fixed it | GitHub Pages serves every file with a 10-minute cache lifetime, and the stylesheet and scripts kept the same URL, so a browser could combine fresh HTML with a cached old stylesheet. The typed role line relied on the stylesheet to hide its two helper copies | `build.py` adds `?v=<first 10 hex digits of the SHA-256 of the file>` to every CSS and JS reference, so a changed file has a new URL. `motion.js` keeps the original text in place (transparent, inline style) and lays one typed copy over it with inline styles, removed at the end; nothing depends on the stylesheet. `check_site.py` requires a matching hash on every local CSS and JS reference; `fault_injection.py` plants a stale hash, a missing version and a file changed after the build | see commit `fix(D-15)` | T-01 0 problems; T-18 33 of 33; T-30 passes; browser tests 22 of 22. Live re-test after the next push (section 5) |

| D-16 | Manual test with a second person | The tester did not realise that the terminal accepts typed commands and first took it for decoration | The input had no visible border, no placeholder and no cursor until it was focused; the chips had only the label "Commands" | Translated placeholder ("Type a command, e.g. help" / "Введите команду, напр. help" / "Команда жазыңыз, мысалы help"); input border (4.2:1) and a blinking block cursor before focus; hint line above the chips ("Type a command or tap one below" and translations). On screens up to 480 px the input gets its own line and a 12 px placeholder (typed text stays 16 px), so the whole placeholder is visible from 320 px; the Russian placeholder uses "напр." to fit | see commit `fix(D-16, D-17)` | T-31 passes; it fails on the build before the fix. `check_site.py` requires the placeholder, cursor and hint; 2 new faults, 35 of 35 reported |
| D-17 | Manual test with a second person | The tester noticed the KZ / RU / EN switch late | Small (14 px), muted codes with no frame, at the far end of the header | The switch is a bordered group (4.2:1) with 15 px bold codes; from 768 px a translated label (Language / Язык / Тіл) stands before it. The label is `aria-hidden`, because the navigation landmark already carries the same name | see commit `fix(D-16, D-17)` | T-32 passes; it fails on the build before the fix. `check_site.py` requires the label on every page |

D-01 to D-12 are the design defects from the visual review, fixed earlier.

## 5. Remaining manual tests (second person)

1. **After pushing the D-16 and D-17 fixes:** repeat the manual test with a new person who has not seen the site: without hints, do they type into the terminal and find the language switch within a minute? Check the Russian placeholder wording "напр.".
1. **After pushing the D-15 fix:** open the live site in a browser that still has the old pages cached (no Ctrl+F5); in DevTools > Network the stylesheet and scripts must load with `?v=` in their URL, and the page must look styled. Repeat after the next deploy that changes `style.css`.
1. **After pushing CHG-02:** try the terminal and the pipeline demo on a real phone (on-screen keyboard, chips, scrolling inside the terminal) and with a screen reader (NVDA or VoiceOver: announcements of terminal answers and of the pipeline log); check that the animations feel calm and that Windows "Show animations" off, or iOS "Reduce motion", stops them.
1. **After pushing CHG-01:** open <https://ilyas-50.github.io/personal-website/> and confirm it shows the English home page at once, and that the browser's Back button does not return to a blank page; check the new Home and Projects sections on a phone. Then confirm the new `check` job passes under GitHub Actions; repeat T-22 (live 404 page, styled, links work) and AC-15 (change a string, build, commit, push, see it live).
2. **Browsers:** Firefox, Edge and Safari on desktop; Chrome on Android and Safari on iPhone. Check layout, menu wrapping on the phone and the language switch.
3. **Real mail applications (AC-10):** submit the form with Gmail in the browser, Outlook and a phone mail app; check a long Kazakh or Russian message is not cut off.
4. **Screen reader:** NVDA or Narrator on Windows, VoiceOver on iPhone. Check that headings, language changes, language link names, form hints, errors and the "no e-mail app" hint are announced.
5. **Language review (AC-02):** a native Kazakh and Russian reader proofreads every page.
6. **Performance (NFR-06):** first Lighthouse run done (section 6.2); repeat for 3 runs, LCP ≤ 2.5 s. Page size is about 20 KB (HTML + CSS + JS), far below 500 KB.
7. **Zoom:** browser zoom to 200 % and larger text size without lost content.
8. **Certificate:** click the padlock on the live site and confirm a valid certificate for `*.github.io`.
9. **External links:** GitLab, repository and LinkedIn links open when signed out.
10. **Usability:** done once (section 6.1); repeat after D-16 and D-17.
11. **Lighthouse (NFR-03, NFR-06):** done once, all four scores 100 (section 6.2); two more runs and a run after D-15 to D-17 remain.
12. **WAVE (NFR-03), pending:** run the WAVE browser extension; 0 errors.

## 6. Executed manual and live tests (5–6 December 2026)

### 6.1 Manual test with a second person (T-33)

Tester: a second person who did not take part in the project, on the live site
<https://ilyas-50.github.io/personal-website/>, without help from the author. The tester's device and
browser were not recorded. Tested build: before the D-16 and D-17 fixes (commit `e9456af`).

| Task | Result | Observation |
|---|---|---|
| 1. Find which university the author studies at | Pass | Found at once on the home page |
| 2. Find the main project and open the link to its code | Pass | Found in 2 clicks; the GitLab link opened correctly |
| 3. Switch the site to Kazakh | Pass | Works, but the tester did not notice the language switch in the corner at first (D-17) |
| 4. Submit the contact form empty, then filled in | Pass | The empty form showed the error in Russian; the filled form opened the mail application |
| 5. Type `help` and `skills` in the terminal | Pass with a usability problem | `help` works and the command chips are available, but the tester first took the terminal for decoration and did not realise commands can be typed (D-16); with the hints the tester understood it |

Tester's main remark: make it more obvious that the terminal accepts commands, for example with a prompt
such as "Type a command…", a highlighted input field or a short first-visit hint. Both findings were
recorded as D-16 and D-17 and fixed in `30c1a1b` (section 4). A repeat with a new person is still open
(section 5, item 1).

### 6.2 Lighthouse on the live site (T-34, NFR-03 and NFR-06)

Chrome DevTools Lighthouse, mobile, page <https://ilyas-50.github.io/personal-website/ru/index.html>,
5 December 2026, 23:42, build `e775144` (CHG-02, before D-15).

| Category | Score | Target | Result |
|---|---|---|---|
| Performance | 100 | ≥ 90 (NFR-06) | Pass |
| Accessibility | 100 | ≥ 95 (NFR-03) | Pass |
| Best Practices | 100 | — | Pass |
| SEO | 100 | — | Pass |

Evidence: `tests/evidence/lighthouse_live_ru_mobile.png`. One run was recorded, not three; WAVE was not run.
