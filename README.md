# Personal website of Yelubayev Ilyas

Static website in English, Russian and Kazakh. No server code, database, cookies of its own,
analytics or third-party files.

## Requirements

Python 3.8 or newer (standard library only).

## Build

    python build.py

On Windows `py build.py` also works. The script checks that every translation key exists in all
three languages, then recreates `dist/`. If a check fails, `dist/` is left unchanged.

## Open locally

    python -m http.server 8000 --directory dist

Then open <http://localhost:8000/>: the root page opens the English home page at once
(`meta refresh`, no JavaScript); Kazakh and Russian are one click away in the header.
All pages use relative links and work this way. Only
`404.html` links to `/personal-website/...`, the path of the live site, so its links work on
GitHub Pages and not in this preview.

## Interactive parts (CHG-02)

All JavaScript is progressive enhancement; every page is readable and navigable without it.

| File | Page | Does |
|---|---|---|
| `src/assets/motion.js` | all | Scroll reveal, typed role line, staggered skill tags. Nothing moves with `prefers-reduced-motion` |
| `src/assets/terminal.js` | Home | Terminal: `help`, `whoami`, `about`, `skills`, `projects`, `contact`, `goals`, `lang kk|ru|en`, `clear`; Up/Down history |
| `src/assets/pipeline.js` | Projects | "Run pipeline" demo animation; deploy stays planned |
| `src/assets/form.js` | Contact | Form validation, then `mailto:` |

The terminal answers and the demo log come from `src/i18n/*.json` (`terminal`, `demo` and the
content keys): `build.py` writes them into each page as a JSON block. Illustrations are inline SVG
files in `src/templates/svg/`, inserted as `$svg_<name>`; all are decorative (`aria-hidden`).

## Test

    python tests/check_site.py

Checks every local link and asset under `/personal-website/`, `lang`, title and description,
placeholders, the root redirect and canonical URL, the Home sections and project cards,
overclaiming words, hidden SVG, page weight (≤ 500 KB with CSS and JS), terminal and pipeline
data, animation speed and the reduced-motion block, forbidden personal data and internal hostnames (in text, attributes and comments),
CSS resource loading, language-switch targets and translation keys. Browser tests and the results are
in `tests/` (`fault_injection.py` plants faults in a copy to confirm that the checker reports them. `browser_tests.py` needs Playwright; see `tests/TEST_REPORT.md`).

## Change content

1. Edit `src/i18n/en.json`, `ru.json` and `kk.json` (all three).
2. Run `python build.py`.
3. Commit the source and `dist/` together.

E-mail and profile links are constants at the top of `build.py`. The lists (`interests`,
`current`, `skill_groups`, `beyond`, `goals`, `server.features`, `server.tools`, `schedule.tools`,
`activities`, `subjects`, `stages`) are in `src/i18n/`. Any list of strings, at any depth, is
available in templates as `$<path>_items`, for example `$server_features_items`. A change to a list must be made in all
three files, including proper names that are not translated.

## Deploy (GitHub Pages)

Live site: <https://ilyas-50.github.io/personal-website/>

1. Run `python build.py` and `python tests/check_site.py`.
2. Commit the source and `dist/` together.
3. Push to `main`. The workflow `.github/workflows/pages.yml` publishes `dist/` as it is;
   after a check job has confirmed
   that a fresh build equals `dist/` and `tests/check_site.py` passes. Progress is shown under Actions on GitHub.

Every stylesheet and script URL ends in `?v=<content hash>`, written by `build.py`. A changed
file gets a new URL, so browsers never combine new pages with an old cached `style.css` (GitHub
Pages caches files for 10 minutes; D-15). Never edit files in `dist/` by hand: the hash would
no longer match, and `tests/check_site.py` fails.

The site path `/personal-website/` is set as `SITE_BASE` in `build.py` and in
`tests/check_site.py`; change both if the repository is renamed.

## Layout

| Path | Content |
|---|---|
| `src/templates/` | Page templates |
| `src/i18n/` | Text, one file per language |
| `src/assets/` | `style.css`, `form.js` |
| `build.py` | Generator and key check |
| `dist/` | Generated site (do not edit by hand) |
| `tests/` | Site checker, browser tests, test report and evidence |
| `.github/workflows/` | GitHub Pages deployment |
| `design/` | Mermaid design sources |
| `docs/` | Reports; ignored by Git |

## Licence

- **Code** (`build.py`, `src/templates/`, `src/assets/`, `tests/`, `.github/`): MIT License, see `LICENSE`.
- **Personal content** (texts in `src/i18n/`, and the generated pages in `dist/`): © 2026 Yelubayev Ilyas,
  all rights reserved. It may not be reused without permission.
- **Illustrations:** inline SVG drawn for this site. No third-party images, icons, fonts or libraries are used.
- **Build-time tools:** Python standard library (PSF License); the browser tests use Playwright (Apache 2.0)
  and axe-core (MPL 2.0) in the test environment only; nothing from them is published.
