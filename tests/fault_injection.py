#!/usr/bin/env python3
"""Plant one fault at a time in a copy of the project and require check_site.py to report it.

Run from anywhere:  python tests/fault_injection.py   (standard library only; T-18)
Exit code 0 means every fault was reported. The project itself is not changed.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = "dist/en/index.html"
END = "</main>"

# (name, file, text to replace or None to append, replacement, expected in the checker output)
FAULTS = (
    ("phone number", HOME, END, "<p>+7 701 234 56 78</p></main>", "possible phone number"),
    ("birth date", HOME, END, "<p>01.02.2005</p></main>", "possible birth date"),
    ("GPA", HOME, END, "<p>GPA 3.5</p></main>", "possible GPA"),
    ("token", HOME, END, "<p>glpat-aaaaaaaaaaaaaaaaaaaa</p></main>", "possible token"),
    ("password", HOME, END, "<p>password: example123</p></main>", "possible password"),
    ("private IP", HOME, END, "<p>192.168.1.10</p></main>", "possible private IP"),
    ("other e-mail", HOME, END, "<p>someone@example.com</p></main>", "possible other e-mail"),
    ("wrong lang", HOME, '<html lang="en">', '<html lang="ru">', "html lang is"),
    ("placeholder", HOME, END, "<p>$unfilled</p></main>", "template placeholder"),
    ("broken link", HOME, 'href="education.html"', 'href="missing.html"', "missing file"),
    ("missing description", HOME, 'name="description"', 'name="other"', "no meta description"),
    ("missing key", "src/i18n/ru.json", '"planned":', '"renamed":', "missing key"),
    ("phone in an attribute", HOME, 'content="Personal', 'content="+7 701 234 56 78 Personal', "possible phone number"),
    ("private IP in a comment", HOME, END, "<!-- 10.0.0.5 --></main>", "possible private IP"),
    ("internal hostname", HOME, END, "<p>vault.internal</p></main>", "possible internal hostname"),
    ("service with a port", HOME, END, "<p>nexus:8082</p></main>", "possible internal hostname"),
    ("CSS import", "dist/assets/style.css", None, "\n@import url(https://example.com/a.css);\n", "CSS loads a resource"),
    ("wrong language link", HOME, 'href="../ru/index.html"', 'href="../ru/privacy.html"', "language link ru"),
    ("delayed root redirect", "dist/index.html", 'content="0; url=en/index.html"', 'content="5; url=en/index.html"', "meta refresh is"),
    ("overclaiming word", HOME, END, "<p>Passionate DevOps expert</p></main>", "overclaiming word"),
    ("missing project card", "dist/en/projects.html", 'class="project-title"', 'class="title"', "x project-title"),
    ("missing Home section", HOME, "<h2>", "<h3>", "x h2"),
    ("visible SVG", "dist/en/projects.html", '<svg class="card-art" aria-hidden="true"', '<svg class="card-art"', "without aria-hidden"),
    ("fast endless animation", "dist/assets/style.css", None, "\n.x { animation: blink 0.2s infinite; }\n", "endless animation faster"),
    ("no reduced-motion block", "dist/assets/style.css", "@media (prefers-reduced-motion: reduce)", "@media (min-width: 1px)", "no prefers-reduced-motion"),
    ("page over 500 KB", HOME, END, "<!--" + " " * 520000 + "--></main>", "over 512000"),
    ("pipeline log missing", "dist/en/projects.html", ',"[demo] deploy: planned, not built yet, skipped"', '', "pipeline demo has"),
    ("terminal command missing", HOME, '["clear",', '["cls",', "terminal commands"),
    ("secret in terminal data", HOME, '"prompt":"', '"prompt":"glpat-aaaaaaaaaaaaaaaaaaaa ', "possible token"),
    ("stale CSS hash", HOME, "style.css?v=", "style.css?v=0", "file hash is"),
    ("JS without version", HOME, "motion.js?v=", "motion.js?x=", "file hash is"),
    ("changed CSS, old hash", "dist/assets/style.css", None, "\n/* edited after the build */\n", "file hash is"),
    ("terminal placeholder missing", HOME, 'placeholder="Type a command, e.g. help"', 'placeholder=""', "without a placeholder"),
    ("language label missing", "dist/ru/projects.html", 'class="language-label"', 'class="label"', "no visible language label"),
    ("wrong canonical", "dist/index.html", 'personal-website/en/index.html"', 'personal-website/ru/index.html"', "canonical is"),
)


def run_checker(project):
    return subprocess.run([sys.executable, str(project / "tests" / "check_site.py")],
                          capture_output=True, encoding="utf-8", errors="replace",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def main():
    reported = 0
    with tempfile.TemporaryDirectory() as temp:
        for number, (name, file, old, new, expected) in enumerate((("none", None, None, None, None),) + FAULTS):
            project = Path(temp) / str(number)
            for folder in ("dist", "src", "tests"):
                shutil.copytree(ROOT / folder, project / folder, ignore=shutil.ignore_patterns("evidence", "__pycache__"))
            if file is None:  # control run: the unchanged copy must pass
                if run_checker(project).returncode:
                    sys.exit("The checker fails on the unchanged site; fix that first.")
                continue
            path = project / file
            text = path.read_text(encoding="utf-8")
            if old is not None and old not in text:
                sys.exit(f"{name}: {old!r} not found in {file}; update this script")
            path.write_text(text + new if old is None else text.replace(old, new, 1), encoding="utf-8")
            result = run_checker(project)
            caught = result.returncode == 1 and expected in result.stdout
            reported += caught
            print("REPORTED" if caught else "MISSED  ", name)
    print(f"{reported} of {len(FAULTS)} faults reported")
    sys.exit(0 if reported == len(FAULTS) else 1)


if __name__ == "__main__":
    main()
