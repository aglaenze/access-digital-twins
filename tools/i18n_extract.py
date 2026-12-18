"""The English strings to translate (i18n.py), by catalog: i18n/source/<domain>.json, the sorted list of the keys.

    python tools/i18n_extract.py            # writes the sources, then says what each language misses
    python tools/i18n_extract.py --missing fr odin.steel_strain   # the keys of a catalog still without translation

Domains:
  common               what every page shows (module_page, quiz, inquiry, the bars of the page...)
  odin, loki           the code of an instrument (benches *.js, *.py of odin/ or loki/)
  <instr>.<experiment> the pages of an experiment (built, default configuration: its markdown and the strings of its
                       cells) and its kit.py
  shell                the app and the class page (app/shell, the class page template, the texts of the catalogue)

A string is kept when it reads as text (letters, a space or a capital), not as code (identifiers, paths, CSS, URLs);
the strings with HTML are kept whole (markdown, translated whole by the kernel) and as their text pieces (the text
nodes the browser translates). What a translator gives back unchanged is stored as itself (i18n_merge.py).
"""
import ast
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import i18n  # noqa: E402

SRC = os.path.join(ROOT, "i18n", "source")
COMMON_PY = ["module_page.py", "quiz.py", "inquiry.py", "logbook.py", "page_output.py", "page_texts.py",
             "measure_control.py", "measure_panel.py", "intro_widgets.py", "source_power.py", "submit.py",
             "progress_summary.py", "live_view.py", "nbfig.py", "code_editor.py", "sample_library.py", "modules.py",
             "rock_shapes.py", "instrument_finder.py"]
# (not: the free beamtime, the proposal coach, the model builder: pages not in the modules, English for now)
COMMON_JS = ["page_nav.js", "calcpad.js", "beamline3d.js"]
SHELL = ["app/shell/*.js", "app/shell/index.html", "container/app_data/voila/templates/twin/tree-lab.html",
         "container/app_data/voila/templates/twin/static/finder.js"]
JS_STOP = {"click", "change", "input", "div", "span", "none", "block", "flex", "inline", "auto", "hidden", "absolute",
           "relative", "center", "left", "right", "top", "bottom", "middle", "start", "end", "bold", "normal", "true",
           "false", "null", "undefined", "number", "string", "object", "function", "button", "canvas", "svg", "path",
           "line", "rect", "circle", "text", "g", "use", "defs", "pointer", "default", "keydown", "keyup", "mousedown",
           "mouseup", "mousemove", "pointerdown", "pointerup", "pointermove", "resize", "scroll", "touchstart", "load",
           "error", "message", "open", "close", "submit", "select", "option", "label", "table", "tbody", "thead", "tr",
           "td", "th", "img", "a", "p", "b", "i", "em", "strong", "sup", "sub", "br", "hr", "ul", "ol", "li", "h1",
           "h2", "h3", "h4", "h5", "details", "summary", "section", "nav", "main", "header", "footer", "form",
           "checkbox", "radio", "range", "hidden", "disabled", "checked", "selected", "active", "visible", "solid",
           "dashed", "transparent", "inherit", "contain", "cover", "nowrap", "ellipsis", "grid", "round", "butt",
           "miter", "evenodd", "lighter", "source", "utf", "json", "html", "post", "get", "put", "delete", "blob",
           "linear", "log", "sans", "serif", "monospace", "matrix", "translate", "rotate", "scale", "style", "class",
           "id", "title", "name", "value", "type", "width", "height", "fill", "stroke", "opacity", "transform",
           "display", "color", "background", "border", "margin", "padding", "font", "cursor", "position", "x", "y"}

TAG = re.compile(r"<[^<>]*>")
ENT = {"&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&middot;": "·", "&times;": "×", "&minus;": "−",
       "&rarr;": "→", "&larr;": "←", "&quot;": '"', "&#39;": "'", "&ndash;": "–", "&mdash;": "—", "&deg;": "°"}


def unent(s):
    for a, b in ENT.items():
        s = s.replace(a, b)
    return s


def texty(s):
    """Whether a string reads as text to translate."""
    s = s.strip()
    if len(s) < 2 or not re.search(r"[A-Za-z]{2}", s):
        return False
    if re.search(r"https?://|www\.|\.(js|py|css|png|svg|json|yml|ipynb|html|h5|nxs|csv|txt|npz|npy|dat|instr)\b", s) \
            and " " not in s.strip():
        return False
    if re.fullmatch(r"[#.]?[\w\-./:@#\[\]=*>+~,()'\"$]+", s) and not re.fullmatch(r"[A-Z][a-z]+[.!?:]?|[A-Za-z]+[.!?:]", s):
        # one token: only a word with a capital (a label: "Count", "Fit") is text; identifiers, keys, paths are not
        return False
    if re.search(r"[;{}]\s*$|^\s*[.#]?[\w-]+\s*\{|:\s*[\w#().%-]+;", s) and not re.search(r"[A-Za-z]{3,} [a-z]{3,} [a-z]", s):
        return False                                         # CSS
    if re.fullmatch(r"[\w\s.,:;=<>!&|()\[\]{}+\-*/%'\"]+", s) and re.search(r"\b(var|let|const|function|return|def|"
                                                                            r"import|self|this)\b|==|=>|&&|\|\|", s):
        return False                                         # code
    if s.lower() in JS_STOP:
        return False
    if re.fullmatch(r"%[-\d.]*[sdfgex]|\{[^}]*\}", s):
        return False
    return True


def add(out, s, whole=True, pieces=True):
    """The keys of one string: whole (markdown, HTML of the kernel) and its text pieces (the browser)."""
    if not isinstance(s, str):
        return
    s = s.strip()
    if not s or len(s) > 40000:
        return
    if whole and texty(TAG.sub(" ", s)):
        out.add(i18n.key(s)[0])
    if pieces and re.search(r"<[a-zA-Z/][^<>]*>", s):
        for piece in re.split(r"<[^<>]*>", s):
            piece = unent(piece).strip()
            if piece and texty(piece) and "⟦img" not in piece:
                out.add(i18n.key(piece)[0])


# --------------------------------------------------------------------------- Python
def _template(parts):
    """A string with things filled in: the literal parts and ⟦a⟧, ⟦b⟧... (at most 26), or None."""
    holes, out = 0, ""
    for p in parts:
        if isinstance(p, str):
            out += p.replace("⟦", "[").replace("⟧", "]")
        else:
            if holes >= 26:
                return None
            out += "\x00%s\x01" % chr(97 + holes)
            holes += 1
    k = i18n.key(out)[0]
    return re.sub("\x00([a-z])\x01", r"⟦\1⟧", k)


def _py_strings(src):
    out = set()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                skip.add(id(first.value))                    # docstrings
        if isinstance(node, (ast.Raise, ast.Assert, ast.Import, ast.ImportFrom)):
            for sub in ast.walk(node):
                skip.add(id(sub))
        if isinstance(node, ast.Subscript):                  # d["key"]
            for sub in ast.walk(node.slice):
                skip.add(id(sub))
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            if name in ("join", "split", "replace", "startswith", "endswith", "get", "setdefault", "pop", "open",
                        "compile", "sub", "match", "search", "fullmatch", "findall", "getattr", "setattr", "hasattr",
                        "environ", "getenv", "format_exc", "warn", "filterwarnings", "observe", "on_msg", "savefig",
                        "load", "loadtxt", "save", "savez", "isfile", "isdir", "exists", "makedirs", "listdir",
                        "glob", "strftime", "strptime", "astype", "set_xscale", "set_yscale", "rc", "use",
                        "add_class", "remove_class", "Layout", "tag") and not isinstance(f, ast.Name) or \
                    name in ("open", "getattr", "setattr", "hasattr", "Layout", "isinstance"):
                for a in node.args:
                    for sub in ast.walk(a):
                        skip.add(id(sub))
            for kw in node.keywords:
                if kw.arg in ("style", "layout", "color", "colors", "cmap", "marker", "ls", "linestyle", "fmt", "ha",
                              "va", "loc", "encoding", "mode", "dtype", "button_style", "kind", "orientation",
                              "_view_name", "_model_name", "key", "sort", "how", "units", "unit_name", "family",
                              "weight", "bbox_inches", "format", "interpolation", "origin", "aspect", "shading",
                              "edgecolor", "facecolor", "mec", "mfc", "c", "lw", "linewidth", "zorder", "where",
                              "type", "name", "path", "file", "folder", "instrument", "kind_", "icon"):
                    for sub in ast.walk(kw.value):
                        skip.add(id(sub))
        if isinstance(node, ast.Dict):                       # keys of dicts
            for k in node.keys:
                if k is not None:
                    skip.add(id(k))
        if isinstance(node, ast.Compare):
            for sub in ast.walk(node):
                skip.add(id(sub))
    for node in ast.walk(tree):
        if id(node) in skip:
            continue
        if isinstance(node, ast.JoinedStr):
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant) and isinstance(v.value, str):
                    parts.append(v.value)
                else:
                    parts.append(None)
                skip.add(id(v))
            for sub in ast.walk(node):
                skip.add(id(sub))
            lit = "".join(p for p in parts if isinstance(p, str))
            if not texty(TAG.sub(" ", lit)):
                continue
            t = _template(parts)
            if t:
                if texty(TAG.sub(" ", t)):
                    out.add(t)
                if "<" in t:
                    for piece in re.split(r"<[^<>]*>", t):
                        piece = unent(piece).strip()
                        if piece and texty(re.sub(r"⟦[a-z]⟧", "", piece)) and re.search(r"[A-Za-z]{2}", piece):
                            out.add(piece)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            add(out, node.value)
    return out


# --------------------------------------------------------------------------- JavaScript
def _esc(src, j):
    """The character of the escape at src[j] (a backslash) and where the next one starts."""
    c = src[j + 1] if j + 1 < len(src) else ""
    if c == "u" and src[j + 2:j + 3] == "{":
        k = src.index("}", j)
        return chr(int(src[j + 3:k], 16)), k + 1
    if c == "u" and re.fullmatch(r"[0-9a-fA-F]{4}", src[j + 2:j + 6]):
        return chr(int(src[j + 2:j + 6], 16)), j + 6
    if c == "x" and re.fullmatch(r"[0-9a-fA-F]{2}", src[j + 2:j + 4]):
        return chr(int(src[j + 2:j + 4], 16)), j + 4
    return {"n": "\n", "t": "\t", "r": ""}.get(c, c), j + 2


def _js_strings(src):
    """The string literals of a JavaScript file (comments skipped; template literals with ⟦a⟧ for each ${...})."""
    out, i, n = [], 0, len(src)
    prev = ""                    # last significant char of the code (to tell a regex literal from a division)
    while i < n:
        c = src[i]
        if c == "/" and src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == "/" and (prev in "(,=:[!&|?{};+-*%<>~^" or prev == ""):
            j, cls = i + 1, False                        # a regex literal: skip it
            while j < n and src[j] != "\n":
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == "[":
                    cls = True
                elif src[j] == "]":
                    cls = False
                elif src[j] == "/" and not cls:
                    break
                j += 1
            i = j + 1
            prev = "x"
            continue
        if c in "'\"":
            j, buf = i + 1, ""
            while j < n and src[j] != c and src[j] != "\n":
                if src[j] == "\\" and j + 1 < n:
                    ch, j = _esc(src, j)
                    buf += ch
                    continue
                buf += src[j]
                j += 1
            out.append([buf])
            i, prev = j + 1, "x"
            continue
        if c == "`":
            parts, buf, j = [], "", i + 1
            while j < n and src[j] != "`":
                if src[j] == "\\" and j + 1 < n:
                    ch, j = _esc(src, j)
                    buf += ch
                    continue
                if src.startswith("${", j):
                    parts.append(buf)
                    buf, depth, k = "", 1, j + 2
                    while k < n and depth:                # the expression (nested strings and templates inside)
                        if src[k] in "'\"`":
                            q, k = src[k], k + 1
                            while k < n and src[k] != q:
                                k += 2 if src[k] == "\\" else 1
                        elif src[k] == "{":
                            depth += 1
                        elif src[k] == "}":
                            depth -= 1
                        k += 1
                    sub = src[j + 2:k - 1]
                    for s in _js_strings(sub):           # strings inside the expression
                        out.append(s)
                    parts.append(None)
                    j = k
                    continue
                buf += src[j]
                j += 1
            parts.append(buf)
            out.append(parts)
            i, prev = j + 1, "x"
            continue
        if not c.isspace():
            prev = c if c in "(,=:[!&|?{};+-*%<>~^)" else "x"
            if c == ")" or c == "]":
                prev = "x"
        i += 1
    return out


def js_keys(src):
    out = set()
    for parts in _js_strings(src):
        if len(parts) == 1 and isinstance(parts[0], str):
            add(out, parts[0])
            continue
        lit = "".join(p for p in parts if isinstance(p, str))
        if not texty(TAG.sub(" ", lit)):
            continue
        t = _template(parts)
        if not t:
            continue
        if texty(TAG.sub(" ", t)) and "<" not in t:
            out.add(t)
        for piece in re.split(r"<[^<>]*>", t):
            piece = unent(piece).strip()
            if piece and re.search(r"[A-Za-z]{2}", re.sub(r"⟦[a-z\d]+⟧", "", piece)) and texty(re.sub(r"⟦[a-z\d]+⟧", "x", piece)):
                out.add(piece)
    return out


def html_keys(src):
    out = set()
    for m in re.finditer(r"<script\b[^>]*>(.*?)</script>", src, re.S):
        out |= js_keys(m.group(1))
    body = re.sub(r"<script\b.*?</script>|<style\b.*?</style>|\{\{.*?\}\}|\{%.*?%\}", " ", src, flags=re.S)
    for m in re.finditer(r'(?:title|placeholder|aria-label|alt)="([^"]+)"', body):
        add(out, unent(m.group(1)))
    for piece in TAG.split(body):
        piece = unent(" ".join(piece.split()))
        if texty(piece):
            out.add(i18n.key(piece)[0])
    return out


# --------------------------------------------------------------------------- pages
def page_keys(path):
    nb = json.load(open(path, encoding="utf-8"))
    out = set()
    for c in nb["cells"]:
        src = "".join(c["source"])
        if c["cell_type"] == "markdown":
            add(out, src, pieces=False)
            continue
        for m in re.finditer(r"^(?:M\.md|i18n\.md)\((.*)\)\s*$", src, re.M | re.S):
            try:
                add(out, ast.literal_eval(m.group(1)), pieces=False)
            except (ValueError, SyntaxError):
                pass
        m = re.match(r"M\.run\(r'''\n(.*)\n'''\)\s*$", src, re.S)
        out |= _py_strings(m.group(1) if m else src)
    return out


def yml_texts(path):
    import yaml
    out = set()

    def walk(x, k=None):
        if isinstance(x, dict):
            for kk, v in x.items():
                if kk not in ("id", "generator", "notebook", "file", "page", "sample", "samples", "level", "kind",
                              "instrument", "image", "figure", "icon", "default", "dir", "presets", "questions"):
                    walk(v, kk)
        elif isinstance(x, list):
            for v in x:
                walk(v, k)
        elif isinstance(x, str):
            add(out, " ".join(x.split()) if "\n\n" not in x else x)
    walk(yaml.safe_load(open(path, encoding="utf-8")))
    return out


def extract():
    doms = {}
    common = set()
    for f in COMMON_PY:
        p = os.path.join(ROOT, f)
        if os.path.isfile(p):
            common |= _py_strings(open(p, encoding="utf-8").read())
    for f in COMMON_JS:
        p = os.path.join(ROOT, f)
        if os.path.isfile(p):
            common |= js_keys(open(p, encoding="utf-8").read())
    doms["common"] = common
    for instr in ("odin", "loki"):
        s = set()
        for p in glob.glob(os.path.join(ROOT, instr, "*.js")):
            s |= js_keys(open(p, encoding="utf-8").read())
        for p in glob.glob(os.path.join(ROOT, instr, "*.py")):
            if os.path.basename(p).startswith(("gen_", "test_", "fig_")):
                continue
            s |= _py_strings(open(p, encoding="utf-8").read())
        doms[instr] = s
        for e in sorted(glob.glob(os.path.join(ROOT, instr, "experiments", "*", "experiment.yml"))):
            d = os.path.dirname(e)
            name = f"{instr}.{os.path.basename(d)}"
            s = set()
            for p in glob.glob(os.path.join(d, "pages", "default", "experiment.ipynb")):
                s |= page_keys(p)
            for p in [os.path.join(d, "kit.py")] + glob.glob(os.path.join(d, "*_texts.py")):
                if os.path.isfile(p):
                    s |= _py_strings(open(p, encoding="utf-8").read())
            s |= yml_texts(e)
            doms[name] = s
    shell = set()
    for pat in SHELL:
        for p in glob.glob(os.path.join(ROOT, pat)):
            if os.path.basename(p) == "i18n.js":
                continue
            src = open(p, encoding="utf-8").read()
            shell |= html_keys(src) if p.endswith(".html") else js_keys(src)
    for p in glob.glob(os.path.join(ROOT, "*", "exercises", "*", "exercise.yml")) + \
            glob.glob(os.path.join(ROOT, "*", "experiments", "*", "experiment.yml")):
        import yaml
        y = yaml.safe_load(open(p, encoding="utf-8"))
        for k in ("title", "short", "sub", "what", "mission", "role", "client", "summary", "description", "teaser"):
            if isinstance(y.get(k), str):
                add(shell, " ".join(y[k].split()))
    doms["shell"] = shell
    # a key in the common catalog is not repeated in the others
    for d in list(doms):
        if d != "common":
            doms[d] -= doms["common"]
    return doms


def missing(code, dom):
    keys = json.load(open(os.path.join(SRC, dom + ".json"), encoding="utf-8"))
    p = os.path.join(ROOT, "i18n", code, dom + ".json")
    have = json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}
    return [k for k in keys if k not in have]


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--missing":
        print(json.dumps(missing(sys.argv[2], sys.argv[3]), ensure_ascii=False, indent=0))
        sys.exit(0)
    doms = extract()
    os.makedirs(SRC, exist_ok=True)
    for d, keys in doms.items():
        with open(os.path.join(SRC, d + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(sorted(keys), f, ensure_ascii=False, indent=0)
    for d, keys in sorted(doms.items()):
        words = sum(len(k.split()) for k in keys)
        miss = {c: len(missing(c, d)) for c in i18n.LANGS if c != "en"}
        print(f"{d:28s} {len(keys):5d} strings {words:7d} words   missing " + " ".join(f"{c}:{n}" for c, n in miss.items()))
