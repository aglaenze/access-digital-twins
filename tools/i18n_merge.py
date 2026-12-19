"""The translation of the catalogs (i18n.py), in pieces a translator can take one at a time.

    python tools/i18n_merge.py chunks fr [words]   # i18n/work/fr/<domain>.<n>.in.json: the keys still missing,
                                                   # about <words> English words a piece (default 4000)
    python tools/i18n_merge.py merge fr            # every <...>.out.json ({key: translation}) checked, then into
                                                   # i18n/fr/<domain>.json; what fails the checks is listed
    python tools/i18n_merge.py check fr            # the checks again on the catalogs

The checks: the translation keeps every ⟦...⟧ of its key, its formulas ($...$, the same number of them), its
HTML tags and its markdown marks (**, the headings #, the list dashes, the line breaks of a table); a translation
equal to its key is stored too (a name, a unit, code: known, not missing; the browser leaves it as it is).
"""
import glob
import json
import os
import re
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I18N = os.path.join(ROOT, "i18n")
WORK = os.path.join(I18N, "work")


def problems(k, v):
    out = []
    if not isinstance(v, str) or not v.strip():
        return ["empty"]
    toks = lambda s: Counter(re.sub(r":[^⟧]*", "", t) for t in re.findall(r"⟦[^⟧]*⟧", s))   # ⟦b:one|many⟧ is ⟦b⟧
    if toks(k) != toks(v):
        out.append("placeholders")
    if k.count("$") != v.count("$"):
        out.append("formulas ($)")
    tags = lambda s: Counter(re.sub(r"\s.*", "", t) for t in re.findall(r"</?[a-zA-Z][^<>]*>", s))
    if tags(k) != tags(v):
        out.append("HTML tags")
    if k.count("**") != v.count("**"):
        out.append("bold (**)")
    hk = re.findall(r"(?m)^#+ ", k)
    if hk != re.findall(r"(?m)^#+ ", v):
        out.append("headings")
    if k.count("\n|") != v.count("\n|"):
        out.append("table rows")
    return out


def load(p, default):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def chunks(code, words=4000):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from i18n_extract import missing
    d = os.path.join(WORK, code)
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(d, "*.in.json")):
        if not os.path.isfile(f.replace(".in.json", ".out.json")):
            os.remove(f)
    made = []
    for src in sorted(glob.glob(os.path.join(I18N, "source", "*.json"))):
        dom = os.path.basename(src)[:-5]
        keys = missing(code, dom)
        done = set()
        for f in glob.glob(os.path.join(d, f"{dom}.*.out.json")):
            done |= set(load(f, {}))
        keys = [k for k in keys if k not in done]
        piece, n, w = [], 0, 0
        for k in keys:
            piece.append(k)
            w += len(k.split())
            if w >= words:
                made.append(_write(d, dom, piece))
                piece, w = [], 0
        if piece:
            made.append(_write(d, dom, piece))
    return made


def _write(d, dom, keys):
    n = 1
    while os.path.exists(os.path.join(d, f"{dom}.{n}.in.json")):
        n += 1
    p = os.path.join(d, f"{dom}.{n}.in.json")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(keys, f, ensure_ascii=False, indent=0)
    return p, sum(len(k.split()) for k in keys)


def merge(code):
    bad, added = [], Counter()
    by_dom = {}
    for f in sorted(glob.glob(os.path.join(WORK, code, "*.out.json"))):
        dom = os.path.basename(f).rsplit(".", 3)[0]
        want = set(load(f.replace(".out.json", ".in.json"), []))
        for k, v in load(f, {}).items():
            if want and k not in want:
                bad.append((os.path.basename(f), k[:60], "not a key of the piece"))
                continue
            p = problems(k, v)
            if p:
                bad.append((os.path.basename(f), k[:60], ", ".join(p)))
                continue
            by_dom.setdefault(dom, {})[k] = v     # (also when equal to the key: then it is known not to be text)
    for dom, new in by_dom.items():
        p = os.path.join(I18N, code, dom + ".json")
        cat = load(p, {})
        n0 = len(cat)
        keys = set(load(os.path.join(I18N, "source", dom + ".json"), []))
        # only the keys still missing, and still in the sources: an older piece left in i18n/work never
        # overwrites a catalog entry (a proofread one) nor brings back a key the sources dropped
        for k, v in new.items():
            if k not in cat and (not keys or k in keys):
                cat[k] = v
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(sorted(cat.items())), f, ensure_ascii=False, indent=0)
        added[dom] = len(cat) - n0
    return added, bad


def check(code):
    bad = []
    for p in glob.glob(os.path.join(I18N, code, "*.json")):
        for k, v in load(p, {}).items():
            pr = problems(k, v)
            if pr:
                bad.append((os.path.basename(p), k[:60], ", ".join(pr)))
    return bad


if __name__ == "__main__":
    what, code = sys.argv[1], sys.argv[2]
    if what == "chunks":
        for p, w in chunks(code, int(sys.argv[3]) if len(sys.argv) > 3 else 4000):
            print(f"{w:6d} words  {os.path.relpath(p, ROOT)}")
    elif what == "merge":
        added, bad = merge(code)
        print("added:", dict(added))
        for b in bad:
            print("  REFUSED", *b)
    else:
        for b in check(code):
            print("  BAD", *b)
