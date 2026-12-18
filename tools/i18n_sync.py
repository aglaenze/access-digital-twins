"""The browser translator (i18n.js, the anywidget of the pages) copied as a plain script for the app
(app/shell/i18n.js) and the class page (Voila template static/i18n.js). Run after a change of i18n.js;
--check: exit code 1 if a copy is out of date (the CI)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPIES = [os.path.join(ROOT, "app", "shell", "i18n.js"),
          os.path.join(ROOT, "container", "app_data", "voila", "templates", "twin", "static", "i18n.js")]


def plain():
    src = open(os.path.join(ROOT, "i18n.js"), encoding="utf-8").read()
    cut = src.index("// as the anywidget of a page")
    return ("// GENERATED from twin/i18n.js by tools/i18n_sync.py: do not edit here.\n" + src[:cut].rstrip() + "\n")


if __name__ == "__main__":
    text, stale = plain(), []
    for p in COPIES:
        old = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
        if old != text:
            stale.append(p)
            if "--check" not in sys.argv:
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
    print(("out of date: " if "--check" in sys.argv else "written: ") + ", ".join(stale) if stale else "up to date")
    sys.exit(1 if stale and "--check" in sys.argv else 0)
