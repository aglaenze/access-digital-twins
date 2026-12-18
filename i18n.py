"""The languages of the pages (her request of 2026-12-18): the student reads the app and the pages in English,
French, Danish or Italian, by choice, or in the language the teacher fixed for the class.

Everything is written in English (American) in the sources; the other languages are catalogs next to them,
i18n/<lang>/<domain>.json, {English: translation}, made by tools/i18n_extract.py (the English strings) and translated
once. A string missing from the catalog stays in English: a new text never breaks a page, it waits for its
translation.

Two layers use the same catalogs:

  * here, in the kernel: the markdown of the pages (M.md, the markdown cells, the questions of quiz.py, inquiry.py)
    is translated whole, before it is turned into HTML (so that a sentence keeps its bold words and its formulas);
  * in the browser (i18n.js): every text node, button, label and canvas text that is left (the benches, ipywidgets,
    the app), piece by piece.

Keys. The English text, stripped, with its numbers replaced by ⟦0⟧, ⟦1⟧... (the numbers of a sentence change with
the sample, the build or the student: "Count 12 frames" and "Count 30 frames" share "Count ⟦0⟧ frames"), and its
inline pictures by ⟦img0⟧... (a figure and its caption: only the caption is translated). Strings of the code with
something filled in (f-strings, JS template literals) are keys with ⟦a⟧, ⟦b⟧...: anything there; they are matched as
patterns when no plain key fits. A translation keeps every ⟦...⟧ of its key, in any order.

The language: the one the class fixes (classes.setting("language")), else ?lang= in the address of the page (the
app adds the choice of the student), else TWIN_LANG, else English.
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(ROOT, "i18n")
LANGS = {"en": "English", "fr": "Français", "da": "Dansk", "it": "Italiano"}
DEFAULT = "en"

NUM = r"(?<![A-Za-z_\\⟦\d.])[-−]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?(?![A-Za-z_]?\d)"
_NUM = re.compile(r"(?<![A-Za-z_\\⟦\d.])([-−]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)(?![\d⟧])")
_IMG = re.compile(r"<img\b[^>]*>", re.S)
_TOK = re.compile(r"⟦(img\d+|\d+|[a-z])(?::([^|⟧]*)\|([^⟧]*))?⟧")

_lang = None
_cats = {}


# --------------------------------------------------------------------------- keys
def key(text):
    """(key, numbers, pictures) of a text: the key of the catalogs and what goes back into the translation."""
    s = str(text).strip()
    imgs = []

    def img(m):
        imgs.append(m.group(0))
        return f"⟦img{len(imgs) - 1}⟧"
    s = _IMG.sub(img, s) if "<img" in s else s
    nums = []

    def num(m):
        nums.append(m.group(1))
        return f"⟦{len(nums) - 1}⟧"
    s = _NUM.sub(num, s)
    return s, nums, imgs


def fill(tr, nums, imgs, wild=None):
    def put(m):
        k = m.group(1)
        if k.startswith("img"):
            i = int(k[3:])
            return imgs[i] if i < len(imgs) else m.group(0)
        if k.isdigit():
            i = int(k)
            return nums[i] if i < len(nums) else m.group(0)
        if m.group(2) is not None:            # ⟦b:singular|plural⟧: the English code filled "" or "s" there
            return m.group(2) if not (wild or {}).get(k) else m.group(3)
        return (wild or {}).get(k, m.group(0))
    return _TOK.sub(put, tr)


# --------------------------------------------------------------------------- the language
def lang():
    """The language of this page: fixed by the class, or chosen by the student (?lang=), or English."""
    global _lang
    if _lang is None:
        v = None
        try:
            import classes
            v = classes.setting("language")
        except Exception:
            v = None
        if not v:
            from urllib.parse import parse_qs
            v = (parse_qs(os.environ.get("QUERY_STRING", "")).get("lang") or [""])[0]
        if not v:
            v = os.environ.get("TWIN_LANG", "")
        _lang = v if v in LANGS else DEFAULT
    return _lang


def set_lang(code):
    """For the checks and the tools (a page takes it from its address)."""
    global _lang
    _lang = code if code in LANGS else DEFAULT


# --------------------------------------------------------------------------- the catalogs
def domains_of(path):
    """The catalogs a page reads: the common one, its instrument, its experiment (<instr>.<experiment>)."""
    parts = os.path.abspath(path).replace(os.sep, "/").split("/")
    out = ["common"]
    for i, p in enumerate(parts[:-1]):        # (the page itself, or the copy of a student: work/<user>/odin/...)
        if p in ("odin", "loki"):
            out.append(p)
            if i + 2 < len(parts) and parts[i + 1] == "experiments":
                out.append(f"{p}.{parts[i + 2]}")
            break
    return out


class Catalog:
    def __init__(self, entries):
        self.plain = {k: v for k, v in entries.items() if v and not re.search(r"⟦[a-z]⟧", k)}
        self.patterns = []
        for k, v in entries.items():
            if v and re.search(r"⟦[a-z]⟧", k):
                rx = ""
                for p in re.split(r"(⟦[a-z\d]+⟧)", k):
                    if re.fullmatch(r"⟦[a-z]⟧", p):
                        rx += "(?P<%s>.*?)" % p[1:-1]
                    elif re.fullmatch(r"⟦\d+⟧", p):
                        rx += "(?P<N%s>[-−]?\\d+(?:\\.\\d+)?(?:[eE][-+]?\\d+)?)" % p[1:-1]
                    else:
                        rx += re.escape(p)
                try:
                    self.patterns.append((re.compile(rx + r"\Z", re.S), k, v))
                except re.error:
                    pass

    def get(self, text):
        k, nums, imgs = key(text)
        tr = self.plain.get(k)
        if tr is not None:
            return fill(tr, nums, imgs)
        s = str(text).strip()
        for rx, k2, v in self.patterns:
            m = rx.match(s)
            if m:
                g = m.groupdict()
                wild = {n: (self.get(x) or x) for n, x in g.items() if not n.startswith("N")}
                nn = {int(n[1:]): x for n, x in g.items() if n.startswith("N")}
                return fill(v, [nn.get(i, "") for i in range(max(nn) + 1)] if nn else [], [], wild)
        return None


def entries(code, domains):
    out = {}
    for d in domains:
        p = os.path.join(DIR, code, d + ".json")
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                out.update({k: v for k, v in json.load(f).items() if isinstance(v, str) and v})
    return out


def catalog(code=None, domains=None):
    code = code or lang()
    domains = tuple(domains or _all_domains(code))
    if (code, domains) not in _cats:
        _cats[(code, domains)] = Catalog(entries(code, domains))
    return _cats[(code, domains)]


def _all_domains(code):
    """The catalogs of the page that runs here (a Voila kernel runs in the folder of its page), else all."""
    here = domains_of(os.getcwd())
    if len(here) > 1:
        return here + ["shell"]
    return sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(DIR, code, "*.json")))


# --------------------------------------------------------------------------- translating
def t(text, code=None):
    """The text in the language of the page (itself when it is English or has no translation yet)."""
    code = code or lang()
    if code == DEFAULT or not isinstance(text, str) or not text.strip():
        return text
    if len(text) > 60000 and "<img" not in text:
        return text
    tr = catalog(code).get(text)
    if tr is None:
        return text
    lead = text[:len(text) - len(text.lstrip())]
    tail = text[len(text.rstrip()):]
    return lead + tr + tail


def md(text):
    """A markdown cell of a page (modules.py turns them into calls of this, so that they are translated)."""
    from IPython.display import Markdown, display
    display(Markdown(t(text)))


_installed = False


def install():
    """Once per page: the markdown shown by any code is translated, and the browser gets its translator (i18n.js)
    with the catalog of the page. Nothing in English."""
    global _installed
    if _installed:
        return
    _installed = True
    if lang() == DEFAULT and not names():
        return
    try:
        import IPython.display as D
        _init = D.Markdown.__init__

        def init(self, data=None, *a, **k):
            _init(self, t(data) if isinstance(data, str) else data, *a, **k)
        D.Markdown.__init__ = init
    except Exception:
        pass
    try:
        from IPython.display import display
        display(browser_widget())
    except Exception:
        pass


def browser_widget(code=None):
    """The (invisible) widget that translates the browser side of the page."""
    import pathlib

    import anywidget
    import traitlets as tl

    class I18n(anywidget.AnyWidget):
        _esm = pathlib.Path(ROOT) / "i18n.js"
        lang = tl.Unicode("en").tag(sync=True)
        catalog = tl.Dict().tag(sync=True)
        names = tl.List().tag(sync=True)
    code = code or lang()
    return I18n(lang=code, catalog=entries(code, _all_domains(code)) if code != DEFAULT else {}, names=names())


# the instrument scientists of the story, renamed by the teacher of a class (classes.py, settings "scientist", her
# request of 2026-12-18): their name replaced in every text of the pages (the browser translator, i18n.js)
CHARACTERS = {"odin": ("Maja Holm", "Maja"), "loki": ("Tomas Berg", "Tomas")}


def face(instrument, default):
    """The face of an instrument scientist in the pages (the kits' message cards): the icon the teacher of the class chose
    for them (classes._scientist), or the default (Maja's drawn portrait). Renamed with the portrait kept: the initials,
    as the catalogue does (the portrait is Maja's)."""
    import html
    try:
        import classes
        o = (classes.setting("scientist") or {}).get(instrument) or {}
    except Exception:
        o = {}
    icon = o.get("icon") or "portrait"
    if icon == "portrait" and not o.get("name"):
        return default
    if icon not in ("portrait", "initials"):
        return f'<span style="font-size:40px;line-height:58px;display:inline-block;width:58px;text-align:center">{html.escape(icon)}</span>'
    ws = [w for w in (o.get("name") or "?").split() if w.rstrip(".").lower() not in ("dr", "prof", "professor", "mr", "ms", "mrs")] or ["?"]
    ini = (ws[0][0] + (ws[-1][0] if len(ws) > 1 else "")).upper()           # Dr Anne Smith: AS
    return (f'<svg width="58" height="58" viewBox="0 0 64 64"><circle cx="32" cy="32" r="32" fill="#1B5E9A"/>'
            f'<text x="32" y="40" text-anchor="middle" font-size="22" font-family="sans-serif" fill="#fff">{html.escape(ini)}</text></svg>')


def names():
    """[[from, to], ...]: the full name first, then the short one; [] when the class keeps the characters."""
    try:
        import classes
        sc = classes.setting("scientist") or {}
    except Exception:
        sc = {}
    out = []
    for k, (full, short) in CHARACTERS.items():
        o = sc.get(k) or {}
        if o.get("name"):
            out += [[full, o["name"]], [short, o.get("short") or o["name"]]]
    return out


def label(code):
    return LANGS.get(code, code)
