# Instructions for coding agents

## Scope

Static trilingual personal website: root page that redirects to `/en/` (CHG-01), `/en/`, `/ru/`, `/kk/` with
`index`, `education`, `projects`, `contact`, `privacy`, and `404.html`. Hosting: GitHub Pages at
<https://ilyas-50.github.io/personal-website/>; pushing to `main` publishes the committed `dist/`.

Out of scope: login, accounts, database, CMS, server-side forms, comments, blog, analytics,
advertising, third-party libraries, fonts, icons or images.

## Sources of truth (local, not in Git; never edit)

- `docs/Requirements_Baseline.docx`: requirements and acceptance criteria
- `docs/Content_Privacy_Ethics.docx`: the only allowed content
- `docs/Design_UML.docx`, `design/*.mmd`: architecture

## Commands

- Build: `python build.py`
- Test: `python tests/check_site.py` (must pass before every commit that changes `dist/`)
- Preview: `python -m http.server 8000 --directory dist`
- Deploy: push to `main` (the author pushes; agents do not)

## Conventions

- Python standard library only; UTF-8 and LF line endings.
- Never edit `dist/` by hand. Rebuild and commit it with the source change.
- All visible text goes in `src/i18n/*.json`, with identical keys in all three languages.
- One CSS file. JavaScript only as progressive enhancement (`motion.js`, `terminal.js`,
  `pipeline.js`, `form.js`); every page stays readable and navigable without it.
- Motion must stop under `prefers-reduced-motion`; no endless animation faster than 0.5 s per cycle.
- Illustrations are inline SVG in `src/templates/svg/`, decorative, with `aria-hidden="true"`.
- The pipeline demo is a simulation and must say so; deploy is never shown as passing.
- Relative links, except in `404.html`, which uses `SITE_BASE` (`/personal-website/`).
- Small commits with a clear message.

## Content and privacy rules

- Use only facts from the content document. No placeholders or invented claims.
- Never state that the devops-api pipeline deploys anything: deployment is planned, not built.
- Never publish date of birth, student ID, grades, GPA, home address, phone number,
  photographs, scholarship information, other people's names, passwords, tokens or keys.

## Acceptance criteria

- AC-01 Selecting another language opens the same page in that language.
- AC-02 Text, title and meta description are in the page language; Kazakh letters display.
- AC-03 Home shows name, interests and the DevOps engineer goal.
- AC-04 Any section opens within 2 clicks.
- AC-05 Education lists KBTU, major, 2024–2028, Gymnasium No. 144 and completed subjects.
- AC-06 No grades or documents on Education.
- AC-07 Projects shows purpose, five stages, GitLab CI, Nexus, SonarQube, Vault, repository link.
- AC-08 No secret, token, internal IP or hostname in project text or images.
- AC-09 Submitting an empty form shows a message in the page language; no e-mail opens.
- AC-10 Valid input opens the mail client with the text pre-filled.
- AC-11 No horizontal scrolling or clipped text at 360 px (NFR-01 also requires 320 px).
- AC-12 Every control is reachable by keyboard with visible focus.
- AC-13 The footer privacy link opens the statement in the same language.
- AC-14 `http://` redirects to `https://` without warnings on the live site.
- AC-15 A changed language-file string appears on the live site after build and deployment.
- AC-16 A mistyped URL shows the trilingual 404 page with links to the home pages.
