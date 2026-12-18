"""Interactive questions of the digital twins, for work without a teacher in the room (Voila pages and notebooks).

Every question can be answered several times. A wrong answer gets an explanation of why it is wrong; after three
wrong tries (REVEAL_AFTER) the student can reveal the right answer and its explanation; each wrong try gives a new hint
that helps to think (the hints written for the question, then questions on the method), never a range or ruled-out
options. Answers are kept in a small logbook
(TWIN_RUN_ROOT/progress/<user>/<quiz>.jsonl, <user> = the account of the app, TWIN_USER; without the app
TWIN_RUN_ROOT/progress/<quiz>.jsonl) and the student can download a report of the session. When the page or notebook is
opened again, the questions already answered right (or whose answer was shown) are shown as they were left.

    import quiz
    q = quiz.Quiz("odin_iron_bsc")                       # one per page or notebook
    q.choice("Which ...?", ["A", "B", "C"], answer=1,
             why={0: "A is wrong because ...", 2: "..."}, explanation="B, because ...")
    q.number("Which d?", value=2.027, tol=0.03, unit="Å",
             mistakes=[(4.054, "this is λ itself: λ_max = 2d")], hints=["Bragg: λ = 2 d sin θ"],
             explanation="d = λ_edge / 2 = ...")
    q.solution("Task 6.2", code="...", explanation="...")   # a worked solution behind a button (MSc)
    q.report()                                               # score and "Download my report"

Texts may contain $...$ formulas (rendered by MathJax in the app, by Jupyter in notebooks).
"""
import base64
import datetime
import hashlib
import html
import json
import math
import os
import random
import time

import ipywidgets as w
from IPython.display import display

# ipykernel with Python 3.14 sometimes logs "Task was destroyed but it is pending!" and "coroutine
# 'Kernel.shell_main' was never awaited" while the app runs the cells: harmless, but shown in red under a question
import logging as _logging
import warnings as _warnings
_logging.getLogger("asyncio").setLevel(_logging.CRITICAL)
_warnings.filterwarnings("ignore", message="coroutine .* was never awaited", category=RuntimeWarning)

CSS = """<style>
.twq {border: 1px solid #D5D9D1; border-radius: 8px; padding: 10px 16px; margin: 10px 0; background: #FFFFFF}
.twq-q {font-weight: 600; margin-bottom: 4px}
.twq-fmt {font-size: 92%; color: #566057; margin: 6px 0 2px}
.twq-fb {border-radius: 8px; padding: 8px 12px; margin-top: 6px; line-height: 1.45}
.twq-ok {background: #E3F2E9; border-left: 4px solid #1E7B4E}
.twq-no {background: #FDF0EE; border-left: 4px solid #B3261E}
.twq-ans {background: #ECEEE8; border-left: 4px solid #1B1F24}
.twq-sol pre {background: #F4F5F1; padding: 8px; border-radius: 6px; overflow-x: auto}
.twq-calc {background: #F4F5F1; border: 1px dashed #BFC5BC; border-radius: 8px; padding: 8px 10px; margin: 4px 0 6px}
.twq-calc-in input {font-family: ui-monospace, Consolas, monospace}
.twq-calc-r {font-family: ui-monospace, Consolas, monospace; font-size: 15px; margin-left: 6px}
.twq-calc-err {color: #B3261E; margin-left: 6px}
.twq-calc-hist {font-family: ui-monospace, Consolas, monospace; font-size: 12.5px; color: #566057; margin-top: 4px}
.twq-calc-h {font-size: 12px; color: #566057; margin-top: 4px}
html[data-theme="dark"] .twq-calc {background: #16212C; border-color: #2E4052}
html[data-theme="dark"] .twq-calc-hist, html[data-theme="dark"] .twq-calc-h {color: #AFC0CF}
</style>"""
_css_shown = [False]


def teacher_view():
    """The teacher view of the app (twin_app.py sets TWIN_TEACHER): every answer one click away ("Show the answer
    (teacher)", shown from the start; until 2026-12-03 the answers were shown at once), nothing recorded as revealed. Never in the online version of the students (TWIN_WEB)."""
    return os.environ.get("TWIN_TEACHER") == "1" and os.environ.get("TWIN_WEB") != "1"


def _css():
    if not _css_shown[0]:
        display(w.HTML(CSS))
        _css_shown[0] = True


def _md(text):
    """Small markdown subset (bold, italic, code) to HTML, formulas left for MathJax; in the language of the page
    (i18n.py)."""
    try:
        import i18n
        text = i18n.t(text)
    except Exception:
        pass
    try:
        import mistune
        return mistune.html(text)
    except Exception:
        return "<p>" + html.escape(text) + "</p>"


def _tol(t):
    """A tolerance as shown ("accepted within ±..."): 2 significant figures, never more than 2 decimals (her rule of
    2026-12-11), never 0."""
    v = float(_round(t, 2))
    v = max(round(v, 2), 0.01) if abs(v) < 100 else v
    return f"{v:.2f}".rstrip("0").rstrip(".") if v < 100 else f"{v:g}"


def _sig_figures(value, tol):
    """Significant figures of a value given down to the digit of its tolerance (2.027 ± 0.03: 3, as in 2.03)."""
    if not value or not tol or tol <= 0:
        return 3
    n = math.floor(math.log10(abs(value))) - math.floor(math.log10(tol)) + 1
    return max(1, min(n, 6))


def _round(value, sig):
    """The value with sig significant figures, never in powers of ten (600 with 2: "600"; 0.0634 with 2: "0.063")."""
    if not value:
        return "0"
    from decimal import Decimal, ROUND_HALF_UP
    decimals = max(0, sig - 1 - math.floor(math.log10(abs(value))))
    q = Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)   # 2.8665: 2.867
    return f"{q:.{decimals}f}"


def _box(kind, text):
    return f'<div class="twq-fb twq-{kind}">{_md(text)}</div>'


_REVEAL = None


def _reveal_button():
    """The button "Show the answer", the click handled in the browser (her remark of 2026-12-16: a delay in the
    teacher view): the answer, computed in advance (`answer`, _ready), is shown under the question at once; Python
    then writes it in the feedback as before (on_click), and the copy of the browser goes (`done`, _shown). A plain
    button waited behind whatever the page was computing. A plain button where anywidget is missing."""
    global _REVEAL
    if _REVEAL is None:
        try:
            import anywidget
            import traitlets as t
        except ImportError:
            _REVEAL = False
        else:
            class Reveal(anywidget.AnyWidget):
                _esm = """
                function render({ model, el }) {
                  const b = document.createElement("button");
                  b.className = "jupyter-widgets jupyter-button widget-button";
                  const label = () => { b.innerHTML = '<i class="fa fa-eye"></i> ' + model.get("description"); };
                  label(); model.on("change:description", label);
                  let tmp = null;
                  b.onclick = () => {
                    const ans = model.get("answer"), q = el.closest(".twq");
                    if (ans && q && !tmp) {
                      tmp = document.createElement("div");
                      tmp.className = "twq-tmp"; tmp.style.cssText = "display:inline-block;max-width:100%";
                      tmp.innerHTML = ans;
                      q.appendChild(tmp);
                      const mj = window.MathJax;
                      try { if (mj && mj.typesetPromise) mj.typesetPromise([tmp]); else if (mj && mj.Hub) mj.Hub.Queue(["Typeset", mj.Hub, tmp]); } catch (e) { /* plain text */ }
                      el.style.display = "none";
                    }
                    model.set("n", model.get("n") + 1); model.save_changes();
                  };
                  model.on("change:done", () => { if (tmp) { tmp.remove(); tmp = null; } });
                  el.appendChild(b);
                }
                export default { render };"""
                description = t.Unicode("Show the answer").tag(sync=True)
                answer = t.Unicode("").tag(sync=True)
                n = t.Int(0).tag(sync=True)
                done = t.Int(0).tag(sync=True)

                def on_click(self, fn):
                    self.observe(lambda ch: fn(self), "n")
            _REVEAL = Reveal
    if _REVEAL is False:
        return w.Button(description="Show the answer", icon="eye", layout=w.Layout(display="none"))
    r = _REVEAL()
    r.layout.display = "none"
    return r


def _ready(reveal, fb, show_answer):
    """The answer of a question, computed in advance for the browser (the feedback and the button left as they were)."""
    if not hasattr(reveal, "answer"):
        return
    before, disp = fb.value, reveal.layout.display
    try:
        show_answer()
        reveal.answer = fb.value
    except Exception:                                # noqa: BLE001 (then Python shows it, as before)
        reveal.answer = ""
    fb.value, reveal.layout.display = before, disp


def _shown(reveal):
    if hasattr(reveal, "done"):
        reveal.done += 1


REVEAL_AFTER = 3          # "Show the answer" is offered only after this many wrong tries (her choice, 2026-11-26)


def _wrong(item):
    return sum(1 for a in item["answers"] if a != "revealed") - (1 if item["state"] == "right" else 0)


# Hints after the written ones: questions on the method, to help the student think (her request, 2026-11-30: a hint
# must help to reason, never give a range of values or rule options out). One more at each wrong try.
THINK_NUMBER = [
    "write the relation between what you know and what is asked (the formula of the page) before computing anything.",
    "check your result: is its order of magnitude plausible for this instrument or sample, and are all the units "
    "converted (m, mm, Å, ms, s)?",
]
# never "read the question again" or "go back to the page above": not a hint, and irritating (her remark, 2026-12-11)
THINK_CHOICE = [
    "for each option, ask what would have to be true for it to be right. Which one agrees with what the page (its "
    "figure, your measurement) shows?",
]


def _hint(item, hints, auto=()):
    """The hint for the current wrong try: the hints written for the question first, one more at each try, then the
    questions on the method (auto: THINK_NUMBER or THINK_CHOICE), so that every new try gives something to think
    with, without narrowing the answer down."""
    every = list(hints) + list(auto)
    if not every:
        return ""
    n = _wrong(item)
    return "<br>**Hint:** " + every[min(max(n, 1), len(every)) - 1]


# ------------------------------------------------------------------ the calculator (her request of 2026-12-11: a space to
# do the operations of every answer that needs a calculation, in every module). Safe: the expression is parsed (ast),
# only numbers, + - * / ^ ( ), a few functions and constants; nothing else is evaluated.
import ast as _ast
import math as _math

_FUN = dict(sqrt=_math.sqrt, exp=_math.exp, ln=_math.log, log=_math.log, log10=_math.log10, sin=_math.sin,
            cos=_math.cos, tan=_math.tan, abs=abs)
_CONST = dict(pi=_math.pi, e=_math.e)


def calc_eval(expr, ans=None):
    """The value of a typed expression: 2*(1.64-0.5)/5.6, 3^2, sqrt(2), ln(0.9), ans/3 (ans: the last result).
    Accepts × ÷ − and a decimal comma. Raises ValueError with a short reason."""
    t = (expr or "").strip().replace("×", "*").replace("·", "*").replace("÷", "/").replace("−", "-").replace("^", "**")
    t = t.replace(",", ".").replace("%", "/100")
    if not t:
        raise ValueError("type an operation, for example (1.64 - 0.50) / 5.6")
    try:
        tree = _ast.parse(t, mode="eval")
    except SyntaxError:
        raise ValueError("this is not an operation I can read") from None

    def ev(n):
        if isinstance(n, _ast.Expression):
            return ev(n.body)
        if isinstance(n, _ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return float(n.value)
        if isinstance(n, _ast.Name):
            if n.id == "ans":
                if ans is None:
                    raise ValueError("no earlier result for ans")
                return ans
            if n.id in _CONST:
                return _CONST[n.id]
            raise ValueError(f"unknown name: {n.id}")
        if isinstance(n, _ast.UnaryOp) and isinstance(n.op, (_ast.USub, _ast.UAdd)):
            v = ev(n.operand)
            return -v if isinstance(n.op, _ast.USub) else v
        if isinstance(n, _ast.BinOp) and isinstance(n.op, (_ast.Add, _ast.Sub, _ast.Mult, _ast.Div, _ast.Pow)):
            x, y = ev(n.left), ev(n.right)
            if isinstance(n.op, _ast.Add):
                return x + y
            if isinstance(n.op, _ast.Sub):
                return x - y
            if isinstance(n.op, _ast.Mult):
                return x * y
            if isinstance(n.op, _ast.Div):
                if y == 0:
                    raise ValueError("division by zero")
                return x / y
            if abs(y) > 1000:
                raise ValueError("exponent too large")
            return x ** y
        if (isinstance(n, _ast.Call) and isinstance(n.func, _ast.Name) and n.func.id in _FUN and len(n.args) == 1
                and not n.keywords):
            try:
                return float(_FUN[n.func.id](ev(n.args[0])))
            except (ValueError, OverflowError):
                raise ValueError(f"{n.func.id} cannot take this value") from None
        raise ValueError("only numbers, + − × ÷ ^ ( ), sqrt exp ln log10 sin cos tan, pi and ans")

    v = ev(tree)
    if isinstance(v, complex) or v != v or abs(v) == float("inf"):
        raise ValueError("the result is not a real number")
    return float(v)


_PAD = []                # the drawer of the page (calcpad.js): its logbook and its calculator, made once
_LOG = dict(quizzes=[], module=None, notes=None)     # what the logbook reads (logbook.py)


def _log_changed():
    """A result found, an answer shown, a note: the logbook of the page is drawn again (if the drawer exists)."""
    if _PAD:
        _PAD[0]._refresh()


def logbook_attach(module):
    """The page of a module (module_page.Module.start): the logbook gets its proposal (the measurements, the notes in
    the state of the experiment) and shows its tab on the edge of the page from the start."""
    import logbook
    _LOG["module"] = module
    _LOG["notes"] = logbook.Notes(module=module)
    pad = _pad()
    if pad is None:
        return
    for q in _LOG["quizzes"]:
        if not getattr(q, "module_title", ""):
            q.module_title = module.mod.get("title", "")
    pad.head = module.exp.get("title", "") if getattr(module, "exp", None) else ""
    pad.used = True
    pad._refresh()
    from IPython.display import display
    display(pad)


def _book_page():
    """(experiment, chosen module ids, {module id: quiz name}) of the page, when its modules have a notebook in
    experiment.yml (logbook.book); None otherwise (then the logbook is the list of the day)."""
    page = _LOG["module"]
    exp = getattr(page, "exp", None)
    if page is None or not exp:
        return None
    chosen = list(getattr(page, "chosen", None) or [page.mod["id"]])
    names = dict(getattr(page, "quizzes", None) or {})
    if not names and _LOG["quizzes"]:
        names = {page.mod["id"]: _LOG["quizzes"][0].name}
    mods = {m["id"]: m for m in exp.get("modules", [])}
    if not any(mods.get(m, {}).get("notebook") for m in chosen):
        return None
    return exp, chosen, names


def _pad():
    """The drawer of the page (an anywidget), or None where anywidget is missing (then the folded calculator)."""
    if _PAD:
        return _PAD[0]
    try:
        import anywidget
        import traitlets
    except ImportError:
        return None
    here = os.path.dirname(os.path.abspath(__file__))

    class CalcPad(anywidget.AnyWidget):
        _esm = os.path.join(here, "calcpad.js")
        _css = os.path.join(here, "calcpad.css")
        shown = traitlets.Bool(False).tag(sync=True)
        used = traitlets.Bool(False).tag(sync=True)
        tab = traitlets.Unicode("log").tag(sync=True)          # "log": the logbook; "calc": the calculator
        head = traitlets.Unicode("").tag(sync=True)            # the experiment, over the logbook
        entries = traitlets.List().tag(sync=True)              # the lines of the logbook (logbook.entries)
        book = traitlets.Dict().tag(sync=True)                 # the logbook step by step (logbook.book), if a page
        title = traitlets.Unicode("").tag(sync=True)
        labels = traitlets.List().tag(sync=True)
        lines = traitlets.List().tag(sync=True)
        request = traitlets.Dict().tag(sync=True)

    pad = CalcPad()
    st = dict(ans=None, targets=[])

    def refresh():
        import logbook
        notes = _LOG["notes"]
        if notes is None and _LOG["quizzes"]:      # (a page without a proposal: the notes beside the answers)
            notes = _LOG["notes"] = logbook.Notes(path=_LOG["quizzes"][0].log[:-len(".jsonl")] + ".notes.json")
        folder = getattr(_LOG["module"], "folder", None) if _LOG["module"] is not None else None
        page = _book_page()
        try:
            if page:
                pad.book = logbook.book(*page, _LOG["quizzes"], folder, notes, _md)
            else:
                pad.entries = logbook.entries(_LOG["quizzes"], folder, notes, _md)
        except Exception as e:                     # noqa: BLE001 (the logbook never breaks the page)
            pad.book = {}
            pad.entries = [dict(kind="note", id=0, time="", text=f"(the logbook could not be read: {e})")]

    def on_req(change):
        a = change["new"] or {}
        if a.get("kind") == "eval":
            e = str(a.get("expr", "")).strip()
            try:
                v = calc_eval(e, st["ans"])
                st["ans"] = v
                line = dict(expr=e, out=f"{v:.6g}", ok=True)
            except ValueError as err:
                line = dict(expr=e, out=str(err), ok=False)
            pad.lines = (list(pad.lines) + [line])[-12:]
        elif a.get("kind") == "put":
            k = int(a.get("k", -1))
            if st["ans"] is not None and 0 <= k < len(st["targets"]):
                st["targets"][k][1].value = f"{st['ans']:.4g}"
        elif a.get("kind") == "clear":
            pad.lines = []
            st["ans"] = None
        elif a.get("kind") in ("note", "unnote"):
            refresh()                              # (makes the notes of a page without a proposal)
            if _LOG["notes"] is not None:
                if a["kind"] == "note":
                    page = _book_page()
                    where = None
                    if page:
                        import logbook
                        where = logbook.here(logbook.progress(*page, _LOG["quizzes"]))
                    _LOG["notes"].add(a.get("text", ""), where)
                else:
                    _LOG["notes"].remove(a.get("id", 0))
            refresh()
        elif a.get("kind") == "refresh":
            refresh()

    pad.observe(on_req, "request")
    pad._st = st
    pad._refresh = refresh
    _PAD.append(pad)
    refresh()
    return pad


def _calculator(targets, title=""):
    """A small button beside the answer that opens the drawer of the page on its calculator (her request of
    2026-12-11), aimed at this question: its title, and "→ box" for each of its boxes. targets: [(label, Text box)]."""
    pad = _pad()
    if pad is None:
        return _folded_calculator(targets)
    btn = w.Button(icon="calculator", tooltip="Open the calculator",
                   layout=w.Layout(width="36px", height="30px")).add_class("twq-calc-b")

    def open_(_):
        pad._st["targets"] = list(targets)
        pad.title = title
        pad.labels = [lab for lab, _ in targets]
        pad.used = True
        pad.tab = "calc"
        pad.shown = True
    btn.on_click(open_)
    return w.HBox([btn, pad])


def _folded_calculator(targets):
    """A folded calculator under a question. targets: [(label, Text box)], the boxes a result can be put into."""
    toggle = w.Button(description="Calculator", icon="calculator", tooltip="A space for your operations",
                      layout=w.Layout(width="auto")).add_class("twq-calc-b")
    expr = w.Text(placeholder="e.g. (1.64 - 0.50) / 5.6", continuous_update=False,
                  layout=w.Layout(width="300px")).add_class("twq-calc-in")
    go = w.Button(description="=", layout=w.Layout(width="44px"))
    res = w.HTML()
    hist = w.HTML()
    puts = [w.Button(description=f"→ {lab}" if lab else "→ answer", layout=w.Layout(width="auto", display="none"))
            for lab, _ in targets]
    state = dict(ans=None, lines=[])
    help_ = w.HTML('<div class="twq-calc-h">+ − × (*) ÷ (/) ^, parentheses, sqrt( ) exp( ) ln( ) log10( ) sin( ) '
                   'cos( ) tan( ) (radians), pi; <b>ans</b> is your last result.</div>')

    def run(_=None):
        # once per expression: leaving the box (or Enter) evaluates it, and the click on "=" that follows must not
        # evaluate it again (with "ans" in it, it would give a second, different value)
        if expr.value == state.get("done"):
            return
        state["done"] = expr.value
        try:
            v = calc_eval(expr.value, state["ans"])
        except ValueError as e:
            state["done"] = None
            res.value = f'<span class="twq-calc-err">{html.escape(str(e))}</span>'
            for b_ in puts:
                b_.layout.display = "none"
            return
        state["ans"] = v
        shown = f"{v:.6g}"
        res.value = f'<span class="twq-calc-r">= <b>{shown}</b></span>'
        # only the last result (her remark of 2026-12-11: "=" shows the last value computed, no list)
        hist.value = ""
        for b_ in puts:
            b_.layout.display = ""

    def put(k):
        def f(_):
            if state["ans"] is not None:
                targets[k][1].value = f"{state['ans']:.4g}"
        return f

    go.on_click(run)
    expr.observe(lambda ch: run() if ch["new"] else None, "value")
    for k, b_ in enumerate(puts):
        b_.on_click(put(k))
    panel = w.VBox([w.HBox([expr, go, res]), w.HBox(puts), hist, help_],
                   layout=w.Layout(display="none")).add_class("twq-calc")

    def flip(_):
        panel.layout.display = "" if panel.layout.display == "none" else "none"
    toggle.on_click(flip)
    return w.VBox([toggle, panel])


def _can_reveal(item):
    return _wrong(item) >= REVEAL_AFTER


def _run_root():
    return os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))


def progress_dir(user=None):
    """Folder of the logbooks of one student: progress/<user> (the account of the app), or progress/ without the app."""
    user = os.environ.get("TWIN_USER", "") if user is None else user
    return os.path.join(_run_root(), "progress", *([user] if user else []))


def _written(f):
    """A text for the logbook, or "" if it cannot be made (it never stops the answer from being recorded)."""
    try:
        return str(f())
    except Exception:                       # noqa: BLE001
        return ""


def _previous(log, by="question"):
    """What the logbook says of each question: {id: {"right": bool, "revealed": bool, "answer": last, "tries": n}}.
    by="key": the same, for each text of question (its key), whatever its number was (her remark of 2026-12-17: a
    question numbered Q11 in one session and Q1 in the next lost its answer)."""
    out = {}
    try:
        with open(log, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if by == "key" and not e.get("key"):
                    continue
                s = out.setdefault(e.get(by), dict(right=False, revealed=False, answer=None, tries=0))
                if e.get("key") and s.get("key") and e["key"] != s["key"]:     # the question changed: start again
                    s.clear()
                    s.update(right=False, revealed=False, answer=None, tries=0)
                if e.get("key"):
                    s["key"] = e["key"]
                for k in ("title", "shown"):           # (the logbook: the answer as written, the title)
                    if e.get(k) and (e.get("right") or e.get("answer") == "revealed") and not s.get("right"):
                        s[k] = e[k]
                if e.get("answer") == "revealed":
                    s["revealed"] = True
                    s.setdefault("time", e.get("time"))
                    continue
                s["tries"] += 1
                if e.get("right"):
                    if not s["right"]:
                        s["time"] = e.get("time")          # (the logbook: when it was found)
                    s["right"], s["answer"] = True, e.get("answer")
    except OSError:
        pass
    return out


class Quiz:
    """The questions of one page or notebook."""

    def __init__(self, name):
        self.name = name
        self.items = []          # dicts: id, kind, text, state ("open", "right", "revealed"), tries, answers
        self.log = os.path.join(progress_dir(), f"{name}.jsonl")
        self.before = _previous(self.log)       # the answers of earlier sessions
        self.before_key = _previous(self.log, by="key")     # the same, by the text of the question
        self.module_title = ""                  # (the logbook: the module of these questions, set by the page)
        _LOG["quizzes"].append(self)

    # ------------------------------------------------------------------ bookkeeping
    def when_done(self, qid, fn):
        """Call fn() once question qid is answered right or its answer shown, now if it already is (her request of
        2026-12-17: a bench that would give the answer waits until the student has computed it)."""
        item = next((i for i in self.items if i["id"] == qid), None)
        if item is not None and item["state"] != "open":
            fn()
        else:
            self.__dict__.setdefault("_done_fns", {}).setdefault(qid, []).append(fn)

    def _fire(self, item):
        for fn in self.__dict__.get("_done_fns", {}).pop(item["id"], []):
            try:
                fn()
            except Exception:                    # noqa: BLE001 (a bench never breaks the question)
                pass

    def _record(self, item, answer, right):
        item["tries"] += 1
        item["answers"].append(answer)
        item.setdefault("times", []).append(datetime.datetime.now().isoformat(timespec="seconds"))   # (statistics)
        if right and item["state"] == "open":
            item["state"] = "right"
            item["time"], item["given"] = time.strftime("%Y-%m-%d %H:%M:%S"), answer
            _log_changed()
            self._fire(item)
        rec = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "question": item["id"], "key": item.get("key"),
               "answer": answer, "right": right}
        if right and item.get("log"):          # (the logbook: the answer as written, read without the page)
            rec.update(title=item["log"]["title"], shown=_written(lambda: item["log"]["fmt"](answer)))
        try:
            os.makedirs(os.path.dirname(self.log), exist_ok=True)
            with open(self.log, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
        except OSError:
            pass

    def _revealed(self, item):
        if item["state"] == "open":
            item["state"] = "revealed"
            item.setdefault("times", []).append(datetime.datetime.now().isoformat(timespec="seconds"))
            item["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
            _log_changed()
            self._fire(item)
            try:
                os.makedirs(os.path.dirname(self.log), exist_ok=True)
                with open(self.log, "a", encoding="utf-8") as f:
                    rec = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "question": item["id"],
                           "key": item.get("key"), "answer": "revealed", "right": False}
                    if item.get("log"):
                        r = item["log"]["right"]
                        rec.update(title=item["log"]["title"], shown=_written(r if callable(r) else lambda: r))
                    f.write(json.dumps(rec) + "\n")
            except OSError:
                pass

    def _new(self, kind, text):
        # the "Going further" questions (prefix "X", set by the cell of modules.Page.further) are numbered apart: X1,
        # X2... Switching them on or off never renumbers the base questions, whose logbook (earlier answers, answers
        # shown) would otherwise land on the wrong question (2026-12-03)
        pre = getattr(self, "prefix", "Q")
        key = hashlib.md5(str(text).encode("utf-8")).hexdigest()[:10]
        # the same question shown again in this page (a section drawn again): it keeps its number, and replaces the
        # first one (it was given the next number, Q11 for Q1, and lost its answer: her remark of 2026-12-17)
        same = next((i for i in self.items if i["key"] == key and i["kind"] == kind != "solution"), None)
        if same is not None:
            qid = same["id"]
            self.items.remove(same)
        else:
            qid = f"{pre}{1 + sum(1 for i in self.items if (i['id'][:1] == 'X') == (pre == 'X'))}"
        item = dict(id=qid, kind=kind, text=text, state="open", tries=0, answers=[], key=key)
        self.items.append(item)
        if same is not None and same["state"] != "open":          # answered in this session already: as it was left
            item.update({k: same[k] for k in ("state", "tries", "time", "given") if k in same})
            return item
        if kind != "solution":          # the number of questions, for the progress shown in the catalogue of the app
            n = sum(i["kind"] != "solution" for i in self.items)
            meta = self.log[:-len(".jsonl")] + ".meta.json"
            try:
                old = 0
                if os.path.isfile(meta):
                    with open(meta, encoding="utf-8") as f:
                        old = json.load(f).get("questions", 0)
                if n > old:
                    os.makedirs(os.path.dirname(meta), exist_ok=True)
                    with open(meta, "w", encoding="utf-8") as f:
                        json.dump({"questions": n}, f)
            except (OSError, ValueError):
                pass
        b = self.before.get(item["id"])
        # an earlier answer counts only for the same question: the questions are numbered (Q1, Q2...), and a module
        # rewritten puts another question under the same number (her error of 2026-12-09: the number answered to the
        # former Q1 given to the new Q1, a choice). The logbook keeps a key of the text of each question; without one
        # (older logbooks), at least an answer of the right type
        if b and ((b.get("key") and b["key"] != item["key"])
                  or (not b.get("key") and b["answer"] is not None
                      and ((kind == "choice" and not isinstance(b["answer"], list))
                           or (kind == "number" and not isinstance(b["answer"], (int, float)))
                           or (kind == "numbers" and not isinstance(b["answer"], list))))):
            self.before.pop(item["id"], None)
            b = None
        if not b or not (b.get("right") or b.get("revealed")):
            # not under its number: under its text, if it was answered under another number
            bk = self.before_key.get(item["key"])
            if bk and (bk.get("right") or bk.get("revealed")):
                b = bk
        if b:
            item["tries"] = b["tries"]
            item["state"] = "right" if b["right"] else ("revealed" if b["revealed"] else "open")
            item["time"] = b.get("time")
            if b["right"]:
                item["given"] = b.get("answer")
        return item

    # ------------------------------------------------------------------ question types
    def choice(self, text, options, answer, why=None, hints=(), explanation="", title=None):
        """Multiple choice. answer: index of the right option (or a set of indices: several right options, ticked
        with checkboxes). why: {index of a wrong option: why it is wrong}. hints: clues toward the right answer, one
        more precise at each wrong try. explanation: shown when right or revealed."""
        _css()
        item = self._new("choice", text)
        multi = not isinstance(answer, int)
        right = set(answer) if multi else {answer}
        why = why or {}
        item["log"] = dict(title=title or item["id"], explanation=explanation,
                           right="; ".join(str(options[k]).rstrip(".") for k in sorted(right)),
                           fmt=lambda g: "; ".join(str(x).rstrip(".") for x in (g if isinstance(g, list) else [g])))
        # the options in a shuffled order (the right one is not always first), the same at every opening: drawn from
        # the name of the quiz and the question
        rng = random.Random(hashlib.sha256(f"{self.name}|{text}".encode()).hexdigest())
        order = list(range(len(options)))
        rng.shuffle(order)
        if not multi:
            # the right option at the place used least so far in this quiz (ties drawn): over a page, the right
            # answers are spread over all the places, never first every time
            used = getattr(self, "_right_places", {})
            n = len(options)
            least = min(used.get(k, 0) for k in range(n))
            place = rng.choice([k for k in range(n) if used.get(k, 0) == least])
            used[place] = used.get(place, 0) + 1
            self._right_places = used
            wrong = [k for k in order if k != answer]
            order = wrong[:place] + [answer] + wrong[place:]
        new_index = {old: new for new, old in enumerate(order)}
        options = [options[k] for k in order]
        right = {new_index[k] for k in right}
        why = {new_index[k]: v for k, v in why.items()}
        head = w.HTMLMath(f'<div class="twq-q">{html.escape(title or item["id"])}</div>{_md(text)}')
        if multi:
            boxes = [w.Checkbox(description=o, indent=False, layout=w.Layout(width="auto")) for o in options]
            picker = w.VBox(boxes)
            chosen = lambda: {k for k, b in enumerate(boxes) if b.value}
        else:
            picker = w.RadioButtons(options=list(options), value=None, layout=w.Layout(width="auto"))
            chosen = lambda: set() if picker.index is None else {picker.index}
        check = w.Button(description="Check", button_style="primary", icon="check")
        reveal = _reveal_button()
        fb = w.HTMLMath()

        def on_check(_):
            c = chosen()
            if not c:
                fb.value = _box("no", "Choose an answer first.")
                return
            ok = c == right
            self._record(item, sorted(options[k] for k in c), ok)
            if ok:
                fb.value = _box("ok", "**Right.** " + explanation)
                reveal.layout.display = "" if teacher_view() else "none"   # (the teacher keeps it: 2026-12-10)
                return
            parts = [why[k] for k in sorted(c) if k in why]
            if multi and c < right:
                parts.append("Some right answers are missing.")
            elif multi and not parts:
                parts.append("At least one of the ticked answers is wrong.")
            fb.value = _box("no", "**Not quite.** " + " ".join(parts or ["Think again, and try another answer."])
                            + _hint(item, hints, THINK_CHOICE))
            reveal.layout.display = "" if _can_reveal(item) or teacher_view() else "none"

        def show_answer():
            good = "; ".join(f"**{options[k].rstrip('.')}**" for k in sorted(right))     # (". " follows)
            fb.value = _box("ans", f"Answer: {good}. {explanation}")
            reveal.layout.display = "none"

        def on_reveal(_):
            if not teacher_view():           # (the teacher's look at an answer is not the student's "answer shown")
                self._revealed(item)
            show_answer()
            _shown(reveal)

        check.on_click(on_check)
        reveal.on_click(on_reveal)
        b = self.before.get(item["id"])
        if item["state"] == "right":            # answered right in an earlier session
            given = b["answer"] or []
            if multi:
                for k, box_ in enumerate(boxes):
                    box_.value = options[k] in given
            elif given and given[0] in options:
                picker.value = given[0]
            fb.value = _box("ok", "**Right** (answered earlier). " + explanation)
            if teacher_view():                 # (the teacher keeps the answer one click away)
                reveal.description, reveal.layout.display = "Show the answer (teacher)", ""
        elif item["state"] == "revealed":
            show_answer()
        elif teacher_view():
            # the teacher view: the answer one click away, never shown in advance (her remark of 2026-12-02: "you
            # show the answers!"); Check works as for a student
            reveal.description = "Show the answer (teacher)"
            reveal.layout.display = ""
        elif b and b["tries"] >= REVEAL_AFTER:
            reveal.layout.display = ""
        _ready(reveal, fb, show_answer)
        display(w.VBox([head, picker, w.HBox([check, reveal]), fb]).add_class("twq"))

    def number(self, text, value, tol=None, unit="", mistakes=(), hints=(), explanation="", rel=False, title=None,
               sig=None, accept=None, calc=True):
        """A value to compute. tol: accepted distance to value (relative if rel). mistakes: [(value of a typical
        wrong answer, what went wrong)], recognized within the same tolerance. hints: given one by one, try after try.
        The question says how many significant figures to give (sig; by default those down to the digit of the
        tolerance) and the tolerance accepted, without giving the value; the right answer is shown with them too.
        accept=(lo, hi): a value MEASURED by the student (her decision, 2026-12-02): every value a correct measurement
        can give is right, e.g. a ratio lowered by the blur, from 2.5 up to the true ratio. value stays the true value
        (shown with the answer); tol then only recognizes the typical mistakes (default: half the width of the range).
        value, mistakes and explanation may be functions (no argument), called at each check: a question on what the
        student chose or measured in the page (e.g. the blur of the setup the student chose), whose answer is only known
        when the student checks (give tol, rel and sig then; not with accept)."""
        _css()
        item = self._new("number", text)
        dyn = callable(value)
        V = value if callable(value) else (lambda: value)
        E = explanation if callable(explanation) else (lambda: explanation)
        MI = mistakes if callable(mistakes) else (lambda: mistakes)
        if callable(value):
            if accept is not None:
                raise TypeError("number(): a value that is a function does not go with accept")
            try:
                value = float(V())
            except Exception:                    # noqa: BLE001 (nothing chosen yet: only the number of figures)
                value = 1.0
        if accept is not None:
            lo, hi = sorted(float(x) for x in accept)
            if tol is None:
                tol = (hi - lo) / 2 if hi > lo else 0.05 * abs(value)
                rel = False
        elif tol is None:
            raise TypeError("number(): give tol, or accept=(lo, hi)")
        # a whole number to give (a count: "how many grains?", her remark of 2026-12-10): no rule of significant
        # figures, which read "3 significant figures" for the answer 2
        count = accept is None and not dyn and not rel and tol < 0.5 and float(value).is_integer()
        sig = sig or (max(1, len(str(int(abs(value))))) if count else _sig_figures(value, tol * abs(value) if rel else tol))
        u = f" {unit}" if unit else ""
        item["log"] = dict(title=title or item["id"], explanation=E,
                           right=lambda: (f"{_round(lo, sig)} to {_round(hi, sig)}{u}" if accept is not None
                                          else f"{_round(float(V()), sig)}{u}"),
                           fmt=lambda g: f"{g:g}{u}" if isinstance(g, (int, float)) else str(g))
        rule = "" if count else (f'<div class="twq-fmt">Give your answer with <b>{sig} significant figure{"s" if sig > 1 else ""}</b>'
                + (" (every value that a correct measurement can give is accepted)." if accept is not None
                   else f" (accepted within ±{_tol(tol * 100)} %)." if rel
                   # an answer in % with an absolute tolerance: "±6 %" would read as relative
                   else f" (accepted within ±{_tol(tol)} percentage point{'s' if tol != 1 else ''})." if unit.strip() == "%"
                   else f" (accepted within ±{_tol(tol)}{u}).") + "</div>")
        head = w.HTMLMath(f'<div class="twq-q">{html.escape(title or item["id"])}</div>{_md(text)}{rule}')
        box = w.Text(placeholder="your value", layout=w.Layout(width="140px"))     # empty at first; 4,05 = 4.05
        check = w.Button(description="Check", button_style="primary", icon="check")
        reveal = _reveal_button()
        fb = w.HTMLMath()
        close = lambda x, v: abs(x - v) <= (tol * abs(v) if rel else tol)
        good = (lambda x: lo - 1e-12 <= x <= hi + 1e-12) if accept is not None else (lambda x: close(x, V()))

        def on_check(_):
            try:
                x = float(box.value.strip().replace(",", ".").replace(" ", "").replace("−", "-"))
            except ValueError:
                fb.value = _box("no", "Type a number first (for example 4.05).")
                return
            try:
                v_now = float(V())
            except Exception as e:                   # noqa: BLE001 (e.g. nothing chosen yet in the page)
                fb.value = _box("no", str(e))
                return
            ok = good(x)
            self._record(item, x, ok)
            if ok:
                fb.value = _box("ok", (f"**Right**: {x:g} {unit} is a value a correct measurement can give (true "
                                       f"value {_round(value, sig)} {unit}). " if accept is not None else
                                       f"**Right** ({_round(v_now, sig)} {unit}). ") + E())
                reveal.layout.display = "" if teacher_view() else "none"   # (the teacher keeps it: 2026-12-10)
                return
            known = next((txt for v, txt in MI() if close(x, v)), None)
            ref_hi, ref_lo = (hi, lo) if accept is not None else (v_now, v_now)
            msg = known or ("too large." if x > ref_hi else "too small.")
            msg = msg if msg.rstrip()[-1:] in ".!?" else msg + "."
            fb.value = _box("no", f"**Not quite**: {x:g} {unit} is {msg}" + _hint(item, hints, THINK_NUMBER))
            reveal.layout.display = "" if _can_reveal(item) or teacher_view() else "none"

        def show_answer():
            su = f" {unit}" if unit else ""          # no space before the closing ** (else the bold is not rendered)
            if accept is not None:
                fb.value = _box("ans", f"Answer: any value from **{_round(lo, sig)} to {_round(hi, sig)}{su}** (true "
                                       f"value {_round(value, sig)}{su}). {E()}")
                reveal.layout.display = "none"
                return
            try:
                fb.value = _box("ans", f"Answer: **{_round(float(V()), sig)}{su}**. {E()}")
            except Exception as e:                   # noqa: BLE001
                fb.value = _box("no", str(e))
            reveal.layout.display = "none"

        def on_reveal(_):
            if not teacher_view():           # (the teacher's look at an answer is not the student's "answer shown")
                self._revealed(item)
            show_answer()
            _shown(reveal)

        check.on_click(on_check)
        reveal.on_click(on_reveal)
        b = self.before.get(item["id"])
        if item["state"] == "right":            # answered right in an earlier session
            box.value = f"{b['answer']:g}" if isinstance(b["answer"], (int, float)) else ""
            shown = (f"{b['answer']:g}" if dyn and isinstance(b["answer"], (int, float)) else _round(value, sig))
            try:
                more = E()
            except Exception:                        # noqa: BLE001 (e.g. the choice it depends on is gone)
                more = ""
            fb.value = _box("ok", f"**Right** ({shown} {unit}, answered earlier). " + more)
            if teacher_view():                 # (the teacher keeps the answer one click away)
                reveal.description, reveal.layout.display = "Show the answer (teacher)", ""
        elif item["state"] == "revealed":
            show_answer()
        elif teacher_view():
            # the teacher view: the answer one click away, never shown in advance (her remark of 2026-12-02: "you
            # show the answers!"); Check works as for a student
            reveal.description = "Show the answer (teacher)"
            reveal.layout.display = ""
        elif b and b["tries"] >= REVEAL_AFTER:
            reveal.layout.display = ""
        kids = [head, w.HBox([box, w.Label(unit)] + ([_calculator([("", box)], title or item["id"])] if calc else [])),
                w.HBox([check, reveal]), fb]
        if not dyn:                          # (an answer known only at the check: Python shows it)
            _ready(reveal, fb, show_answer)
        display(w.VBox(kids).add_class("twq"))

    def numbers(self, text, parts, hints=(), explanation="", title=None, calc=True):
        """Several values in one question, checked together (her remark of 2026-12-09: "x" and "z" of the same grain
        were two questions). parts: [dict(label, value, tol, unit="", sig=None, hint=None)], one box each (hint: shown
        when this part is wrong); right when every value
        is within its tolerance; the feedback says which are right. A part may give f(answers) -> its value, computed
        from the values typed in the other boxes (her remark of 2026-12-11: "what the center keeps" depends on the b the
        student found, not only on the fitted one); its "value" is then the one shown by Show the answer."""
        _css()
        item = self._new("numbers", text)
        # explanation may be a function, called at each check (as in number); a part's f may raise ValueError with a
        # message for the student (her Q4 of 2026-12-17: the σ of her own points, none added yet)
        _E = explanation if callable(explanation) else (lambda: explanation)

        def E():
            try:
                return _E()
            except ValueError as e:
                return str(e)
        P = [dict(unit="", sig=None) | dict(p) for p in parts]
        for p in P:
            p["sig"] = p["sig"] or _sig_figures(p["value"], p["tol"])
        pu = lambda p: f" {p['unit']}" if p["unit"] else ""
        item["log"] = dict(title=title or item["id"], explanation=E,
                           right=lambda: ", ".join(f"{p['label']} = {_round(p['value'], p['sig'])}{pu(p)}" for p in P),
                           fmt=lambda g: (", ".join(f"{p['label']} = {x:g}{pu(p)}" for p, x in zip(P, g))
                                          if isinstance(g, list) else str(g)))
        rule = ('<div class="twq-fmt">' + "; ".join(
            f"{html.escape(p['label'])}: <b>{p['sig']} significant figure{'s' if p['sig'] > 1 else ''}</b> (accepted "
            f"within ±{_tol(p['tol'])}{' percentage points' if p['unit'] == '%' else (' ' + p['unit'] if p['unit'] else '')}"
            # a part computed from the other boxes (her remark of 2026-12-14: "kept" was checked against the value of
            # her own b, which the rule did not say)
            f"{' of the value your other answers give' if p.get('f') else ''})" for p in P) + ".</div>")
        head = w.HTMLMath(f'<div class="twq-q">{html.escape(title or item["id"])}</div>{_md(text)}{rule}')
        boxes = [w.Text(placeholder="your value", layout=w.Layout(width="120px")) for _ in P]
        row = w.HBox([w.HBox([w.Label(p["label"]), b_, w.Label(p["unit"])], layout=w.Layout(margin="0 18px 0 0"))
                      for p, b_ in zip(P, boxes)])
        check = w.Button(description="Check", button_style="primary", icon="check")
        reveal = _reveal_button()
        fb = w.HTMLMath()
        ans = lambda vals=None: ", ".join(
            f"{p['label']} = **{_round(v, p['sig'])}{' ' + p['unit'] if p['unit'] else ''}**"
            for p, v in zip(P, vals or [p["value"] for p in P]))

        def on_check(_):
            try:
                xs = [float(b_.value.strip().replace(",", ".").replace(" ", "").replace("−", "-")) for b_ in boxes]
            except ValueError:
                fb.value = _box("no", "Type a number in every box first (for example 1.25).")
                return
            try:
                vals = [p["f"](xs) if p.get("f") else p["value"] for p in P]
            except ValueError as e:
                fb.value = _box("no", str(e))
                return
            oks = [abs(x - v) <= p["tol"] for x, v, p in zip(xs, vals, P)]
            self._record(item, xs, all(oks))
            if all(oks):
                fb.value = _box("ok", f"**Right** ({ans(xs)}). {E()}")
                reveal.layout.display = "" if teacher_view() else "none"   # (the teacher keeps it: 2026-12-10)
                return
            each = "; ".join(f"{p['label']}: " + ("right" if ok else ("too large" if x > v else "too small"))
                             for p, x, v, ok in zip(P, xs, vals, oks))
            # the hint of the part that is wrong, if it has one (her remark of 2026-12-11: b right, kept wrong, and the
            # hint was about b); else the hints of the question, one per try
            own = [p["hint"] for p, ok in zip(P, oks) if not ok and p.get("hint")]
            fb.value = _box("no", f"**Not quite**: {each}." + (f"<br>**Hint:** {' '.join(own)}" if own else
                                                                  _hint(item, hints, THINK_NUMBER)))
            reveal.layout.display = "" if _can_reveal(item) or teacher_view() else "none"

        def show_answer():
            mine = ""
            try:                     # a part computed from the other boxes: its value for what the student typed
                xs = [float(b_.value.strip().replace(",", ".").replace(" ", "").replace("−", "-")) for b_ in boxes]
                own = [(p, p["f"](xs)) for p in P if p.get("f")]
                if own:
                    given = ", ".join(f"{q['label']} = {x:g}{' ' + q['unit'] if q['unit'] else ''}"
                                      for q, x in zip(P, xs) if not q.get("f"))
                    mine = (" With the values you typed (" + given + "), the expected value is " + ", ".join(
                        f"{p['label']} = **{_round(v, p['sig'])}{' ' + p['unit'] if p['unit'] else ''}**" for p, v in own)
                        + ": that is what your answer is checked against.")
            except (ValueError, TypeError, ZeroDivisionError):
                pass
            fb.value = _box("ans", f"Answer: {ans()}.{mine} {E()}")
            reveal.layout.display = "none"

        def on_reveal(_):
            if not teacher_view():
                self._revealed(item)
            show_answer()
            _shown(reveal)

        check.on_click(on_check)
        reveal.on_click(on_reveal)
        b = self.before.get(item["id"])
        if item["state"] == "right":
            if isinstance(b["answer"], list):
                for b_, x in zip(boxes, b["answer"]):
                    b_.value = f"{x:g}"
            fb.value = _box("ok", f"**Right** ({ans()}, answered earlier). {E()}")
            if teacher_view():                 # (the teacher keeps the answer one click away)
                reveal.description, reveal.layout.display = "Show the answer (teacher)", ""
        elif item["state"] == "revealed":
            show_answer()
        elif teacher_view():
            reveal.description = "Show the answer (teacher)"
            reveal.layout.display = ""
        elif b and b["tries"] >= REVEAL_AFTER:
            reveal.layout.display = ""
        if calc:
            row = w.HBox([row, _calculator([(p["label"], b_) for p, b_ in zip(P, boxes)], title or item["id"])],
                         layout=w.Layout(align_items="center", flex_flow="row wrap"))
        kids = [head, row, w.HBox([check, reveal]), fb]
        _ready(reveal, fb, show_answer)
        display(w.VBox(kids).add_class("twq"))

    def solution(self, title, code="", explanation=""):
        """A worked solution behind a button (MSc notebooks: after a check cell). Opening it is recorded."""
        _css()
        item = self._new("solution", title)
        btn = w.Button(description=f"Show the solution ({title})", icon="lightbulb-o", layout=w.Layout(width="auto"))
        out = w.HTMLMath()

        def on_click(_):
            item["state"] = "revealed"
            self._record(item, "opened", False)
            body = _md(explanation) if explanation else ""
            if code:
                body += f"<pre>{html.escape(code.strip())}</pre>"
            out.value = f'<div class="twq-fb twq-ans twq-sol">{body}</div>'
            btn.layout.display = "none"

        btn.on_click(on_click)
        display(w.VBox([btn, out]))

    # ------------------------------------------------------------------ the session
    def summary_text(self):
        qs = [i for i in self.items if i["kind"] != "solution"]
        right = sum(i["state"] == "right" for i in qs)
        first = sum(i["state"] == "right" and i["tries"] == 1 for i in qs)
        revealed = sum(i["state"] == "revealed" for i in qs)
        return (f"{right} of {len(qs)} questions answered right ({first} at the first try), {revealed} answers shown, "
                f"{sum(i['kind'] == 'solution' and i['state'] == 'revealed' for i in self.items)} solutions opened.")

    def report(self, extra=""):
        """Score and a "Download my report" link (an HTML file: questions, answers given, logbook text in extra)."""
        _css()
        btn = w.Button(description="My results", icon="list", button_style="info")
        out = w.HTML()

        def on_click(_):
            rows = "".join(
                f"<tr><td>{i['id']}</td><td>{html.escape(i['text'][:140])}</td><td>{i['state']}</td>"
                f"<td>{i['tries']}</td><td>{html.escape(str(i['answers'][-3:]))}</td></tr>" for i in self.items)
            doc = (f"<html><head><meta charset='utf-8'><title>{self.name}</title></head><body style='font-family:"
                   f"sans-serif'><h2>{self.name}</h2><p>{time.strftime('%Y-%m-%d %H:%M')}</p><p>{self.summary_text()}"
                   f"</p><table border=1 cellpadding=4 style='border-collapse:collapse'><tr><th>#</th><th>question"
                   f"</th><th>state</th><th>tries</th><th>last answers</th></tr>{rows}</table>"
                   f"<pre>{html.escape(extra)}</pre></body></html>")
            b64 = base64.b64encode(doc.encode("utf-8")).decode()
            out.value = (f'<div class="twq-fb twq-ans">{html.escape(self.summary_text())} '
                         f'<a download="{self.name}_report.html" href="data:text/html;base64,{b64}">'
                         f'<b>Download my report</b></a></div>')

        btn.on_click(on_click)
        display(w.VBox([btn, out]))
