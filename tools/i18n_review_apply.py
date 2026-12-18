"""Apply a reviewer's corrections (i18n/work/review/<file>: {domain: {key: value}}) to i18n/<lang>/<domain>.json,
after the checks of i18n_merge.py. --dry: check only.   python tools/i18n_review_apply.py fr.1.json [--dry]"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from i18n_merge import problems  # noqa: E402

name = sys.argv[1]
lang = name.split(".")[0]
fixes = json.load(open(os.path.join(ROOT, "i18n", "work", "review", name), encoding="utf-8"))
n, bad = 0, []
for dom, d in fixes.items():
    p = os.path.join(ROOT, "i18n", lang, dom + ".json")
    cat = json.load(open(p, encoding="utf-8"))
    for k, v in d.items():
        if k not in cat:
            bad.append((dom, k[:60], "not a key of the catalog"))
            continue
        pr = problems(k, v)
        if pr:
            bad.append((dom, k[:60], ", ".join(pr)))
            continue
        if cat[k] != v:
            cat[k] = v
            n += 1
    if "--dry" not in sys.argv:
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(sorted(cat.items())), f, ensure_ascii=False, indent=0)
for b in bad:
    print("REFUSED", *b)
print(("would change " if "--dry" in sys.argv else "changed ") + str(n))
