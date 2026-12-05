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

Then open <http://localhost:8000/>. Opening `dist/index.html` directly also works, except that
`404.html` uses root paths and needs the server. The local server does not show `404.html` for
unknown addresses; open <http://localhost:8000/404.html>.

## Change content

1. Edit `src/i18n/en.json`, `ru.json` and `kk.json` (all three).
2. Run `python build.py`.
3. Commit the source and `dist/` together.

E-mail and profile links are constants at the top of `build.py`. The lists of interests and
activities (proper names only) are in `src/templates/`.

## Deploy (Vercel)

`dist/` is committed, so Vercel runs no install or build step. `vercel.json` sets `dist/` as the
output directory. Import the Git repository into Vercel, or deploy with the Vercel CLI from the
project root. Always build and commit `dist/` before deploying.

## Layout

| Path | Content |
|---|---|
| `src/templates/` | Page templates |
| `src/i18n/` | Text, one file per language |
| `src/assets/` | `style.css`, `form.js` |
| `build.py` | Generator and key check |
| `dist/` | Generated site (do not edit by hand) |
| `design/` | Mermaid design sources |
| `docs/` | Reports; ignored by Git |

## Licence

Not chosen yet.
