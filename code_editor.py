"""Code level 3 of the module pages: "Write your own analysis" in the Voila page itself (her request of 2026-12-02:
write code in a nice Voila page, no JupyterLab).

    M.own(given, check, solution)          # in a cell of a module page (modules.Page.own writes it)

shows, under the task of the module (a text of the page):
  * "Already done for you": the lines that load the data (given), run again before each run, with what they print;
  * an editor (CodeEditor: a small Python editor written here, no server extension, nothing from the internet: line
    numbers, colors, Tab / Shift+Tab, automatic indentation, Ctrl+Enter to run); a plain text box if anywidget is
    missing;
  * Run, Stop, Start from scratch; what the code prints and the figures it makes; the test of the result (check, an
    expression such as "M.check('R', R, Rg / np.sqrt(0.6), 0.005, rel=True)"); the solution, folded, once the student
    has run the code once.

The code runs in the kernel of the page, in a copy of the namespace of the module (the variables of the page are
there; the student cannot break them), in a thread of its own: the page stays alive while it runs, Stop interrupts it,
and it is stopped by itself after TIMEOUT seconds. The code of each module is kept in the state of the proposal
(own_code), and given back when the page is opened again.

In a class the code of the students runs on the server of the class: classes.code3_in_class() allows level 3 only when
the classes run in the container (their server sees its data volume only).
"""
import html
import io
import sys
import threading
import time
import traceback

TIMEOUT = 20.0                    # seconds: the longest run of a student's code
BLOCKS = []                        # the blocks displayed in this kernel (code_editor.own)
SOURCE = "<your code>"            # the file name of the student's code in the tracebacks
START = "# Your code here. The lines above have run: their variables are yours.\n"

try:
    import anywidget
    import traitlets
except ImportError:               # (the editor falls back on a plain text box)
    anywidget = None

ESM = r"""
const KW = new Set(("False None True and as assert async await break class continue def del elif else except finally for "
  + "from global if import in is lambda nonlocal not or pass raise return try while with yield").split(" "));
const BI = new Set(("abs all any bool dict enumerate float format int len list max min print range round set sorted str "
  + "sum tuple zip np plt").split(" "));
function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
function color(src) {
  const re = /(#[^\n]*)|("{3}[\s\S]*?(?:"{3}|$)|'{3}[\s\S]*?(?:'{3}|$)|[rbfRBF]{0,2}"(?:\\.|[^"\\\n])*"?|[rbfRBF]{0,2}'(?:\\.|[^'\\\n])*'?)|(\b\d+\.?\d*(?:[eE][+-]?\d+)?\b|\.\d+\b)|([A-Za-z_]\w*)/g;
  let out = "", last = 0, m;
  while ((m = re.exec(src))) {
    out += esc(src.slice(last, m.index));
    const t = esc(m[0]);
    if (m[1]) out += '<span class="c">' + t + "</span>";
    else if (m[2]) out += '<span class="s">' + t + "</span>";
    else if (m[3]) out += '<span class="n">' + t + "</span>";
    else if (KW.has(m[4])) out += '<span class="k">' + t + "</span>";
    else if (BI.has(m[4])) out += '<span class="b">' + t + "</span>";
    else out += t;
    last = re.lastIndex;
  }
  return out + esc(src.slice(last)) + "\n";
}
function render({ model, el }) {
  const box = document.createElement("div"); box.className = "twin-ed";
  const gut = document.createElement("pre"); gut.className = "g";
  const zone = document.createElement("div"); zone.className = "z";
  const pre = document.createElement("pre"); pre.className = "h"; pre.setAttribute("aria-hidden", "true");
  const ta = document.createElement("textarea"); ta.spellcheck = false; ta.autocapitalize = "off";
  ta.setAttribute("autocomplete", "off"); ta.setAttribute("aria-label", "Your Python code");
  zone.append(pre, ta); box.append(gut, zone); el.append(box);
  function paint() {
    pre.innerHTML = color(ta.value);
    const n = ta.value.split("\n").length;
    gut.textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n");
    const lines = Math.min(Math.max(n + 1, 8), 26);
    zone.style.height = gut.style.height = (lines * 19.5 + 16) + "px";
  }
  function sync() { model.set("value", ta.value); model.save_changes(); paint(); }
  ta.value = model.get("value"); paint();
  model.on("change:value", () => { if (model.get("value") !== ta.value) { ta.value = model.get("value"); paint(); } });
  ta.addEventListener("input", sync);
  ta.addEventListener("scroll", () => { pre.scrollTop = ta.scrollTop; pre.scrollLeft = ta.scrollLeft; gut.scrollTop = ta.scrollTop; });
  function edit(text, a, b, selA, selB) {          // replaces [a, b) by text, keeps the undo history when possible
    ta.focus(); ta.setSelectionRange(a, b);
    if (!document.execCommand || !document.execCommand("insertText", false, text)) ta.setRangeText(text, a, b, "end");
    ta.setSelectionRange(selA, selB); sync();
  }
  ta.addEventListener("keydown", (e) => {
    e.stopPropagation();                          // (the page must not take the keys of the editor as shortcuts)
    const v = ta.value, s = ta.selectionStart, t = ta.selectionEnd;
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey || e.shiftKey)) {
      e.preventDefault(); model.set("run", model.get("run") + 1); model.save_changes(); return;
    }
    if (e.key === "Tab") {
      e.preventDefault();
      const a = v.lastIndexOf("\n", s - 1) + 1, b = t;
      if (s === t && !e.shiftKey) { edit("    ", s, t, s + 4, s + 4); return; }
      const block = v.slice(a, b), lines = block.split("\n");
      const done = e.shiftKey ? lines.map((l) => l.replace(/^ {1,4}/, "")) : lines.map((l) => "    " + l);
      const text = done.join("\n");
      edit(text, a, b, s === t ? Math.max(a, s + (text.length - block.length)) : a, a + text.length);
      return;
    }
    if (e.key === "Enter") {
      e.preventDefault();
      const a = v.lastIndexOf("\n", s - 1) + 1, line = v.slice(a, s);
      let ind = line.match(/^\s*/)[0];
      if (/:\s*(#.*)?$/.test(line)) ind += "    ";
      edit("\n" + ind, s, t, s + 1 + ind.length, s + 1 + ind.length);
    }
  });
}
export default { render };
"""

CSS = """
.twin-ed {display: flex; border: 1px solid #BFC5BC; border-radius: 10px; overflow: hidden; background: #FBFCFA;
  font: 13px/19.5px "JetBrains Mono", Consolas, Menlo, monospace; max-width: 860px}
.twin-ed:focus-within {border-color: #1B5E9A; box-shadow: 0 0 0 2px rgba(27,94,154,.15)}
.twin-ed pre, .twin-ed textarea {margin: 0; padding: 8px 10px; font: inherit; tab-size: 4; white-space: pre;
  box-sizing: border-box; border: 0}
.twin-ed .g {background: #EEF0EB; color: #8A938A; text-align: right; min-width: 40px; overflow: hidden; user-select: none}
.twin-ed .z {position: relative; flex: 1 1 auto; min-width: 0}
.twin-ed .h, .twin-ed textarea {position: absolute; inset: 0; width: 100%; height: 100%; overflow: auto}
.twin-ed .h {color: #1B1F24; pointer-events: none; overflow: hidden}
.twin-ed textarea {color: transparent; background: transparent; caret-color: #1B1F24; resize: none; outline: none}
.twin-ed textarea::selection {background: rgba(27,94,154,.22); color: transparent}
.twin-ed .k {color: #7B3FA0; font-weight: 600} .twin-ed .b {color: #1B5E9A} .twin-ed .s {color: #1E7A3E}
.twin-ed .n {color: #B5540B} .twin-ed .c {color: #8A938A; font-style: italic}
"""

PAGE_CSS = """<style>
.own-given {background: #F4F5F1; border-left: 5px solid #BFC5BC; border-radius: 8px; padding: 8px 12px; margin: 6px 0;
  max-width: 860px}
.own-given pre {margin: 4px 0 0 0; font: 12.5px/1.5 "JetBrains Mono", Consolas, Menlo, monospace; white-space: pre-wrap;
  color: #3A423A; background: none; border: 0; padding: 0}
.own-given .t {font-size: 12px; font-weight: 700; letter-spacing: .6px; text-transform: uppercase; color: #566057}
.own-status {font-size: 13px; color: #566057}
.own-sol summary {cursor: pointer; color: #1B5E9A; font-weight: 600}
.own-sol pre {background: #F7F8F5; border: 1px solid #D5D9D1; border-radius: 8px; padding: 10px; font-size: 12.5px}
</style>"""

if anywidget is not None:
    class CodeEditor(anywidget.AnyWidget):
        """A small Python editor (value: the code; run: +1 at each Ctrl+Enter)."""
        _esm = ESM
        _css = CSS
        value = traitlets.Unicode("").tag(sync=True)
        run = traitlets.Int(0).tag(sync=True)


def editor(value=""):
    """The editor (CodeEditor), or a plain text box if anywidget is missing."""
    import ipywidgets as w
    if anywidget is not None:
        return CodeEditor(value=value, layout=w.Layout(width="100%"))
    return w.Textarea(value=value, layout=w.Layout(width="100%", max_width="860px", height="240px"))


class _Stopped(Exception):
    pass


_tls = threading.local()           # in the thread of a student's code: own (True), num (its current figure), mine


def _own_figures():
    """The current figure of pyplot, per thread for the student's code: pyplot keeps ONE current figure for the whole
    kernel (the last one of Gcf.figs), and the page may make figures in the main thread while the student's code runs
    (its plots would land in them). In the student's thread, the current figure is the last one IT made; its figures
    are kept at the front of Gcf.figs so that the page never takes one of them as its current figure."""
    from matplotlib import _pylab_helpers as ph
    G = ph.Gcf
    if getattr(G, "_twin_own_figures", False):
        return
    get0, set0 = G.get_active.__func__, G.set_active.__func__

    def get_active(cls):
        if getattr(_tls, "own", False):
            return cls.figs.get(getattr(_tls, "num", None))
        return get0(cls)

    def set_active(cls, manager):
        set0(cls, manager)
        if getattr(_tls, "own", False):
            _tls.num = manager.num
            _tls.mine.add(manager.num)
            cls.figs.move_to_end(manager.num, last=False)

    G.get_active = classmethod(get_active)
    G.set_active = classmethod(set_active)
    G._twin_own_figures = True


def _figures(out, nums):
    """The figures of the student's code (their numbers), as images in out, then closed."""
    import matplotlib.pyplot as plt
    from matplotlib import _pylab_helpers as ph
    from IPython.display import Image
    for n in sorted(nums):
        nums.discard(n)
        manager = ph.Gcf.figs.get(n)
        if manager is None:
            continue
        fig = manager.canvas.figure
        if not fig.axes:                             # (an empty figure: nothing drawn)
            plt.close(fig)
            continue
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
        plt.close(fig)
        out.append_display_data(Image(buf.getvalue()))


def _short_traceback(e):
    """The error of the student's code, its own lines only."""
    tb = [f for f in traceback.extract_tb(e.__traceback__) if f.filename == SOURCE]
    where = f"line {tb[-1].lineno}: " if tb else ""
    lines = [f"Error in your code, {where}{type(e).__name__}: {e}"]
    if tb and tb[-1].line:
        lines.append(f"    {tb[-1].line}")
    return "\n".join(lines) + "\n"


def _without_prints(code):
    """The lines of `code` shown under "Already done for you": without the print lines (what they print is shown
    below), nor a loop or condition whose body would be only print lines."""
    lines = code.splitlines()
    ind = lambda l: len(l) - len(l.lstrip())
    keep = [not l.lstrip().startswith("print(") for l in lines]
    for i in range(len(lines) - 1, -1, -1):             # from the end: inner blocks first
        if keep[i] and lines[i].split("#")[0].rstrip().endswith(":"):
            body = [j for j in range(i + 1, len(lines)) if lines[j].strip()]
            body = body[:next((k for k, j in enumerate(body) if ind(lines[j]) <= ind(lines[i])), len(body))]
            if body and not any(keep[j] for j in body):
                keep[i] = False
    return [l for l, k in zip(lines, keep) if k]


class OwnAnalysis:
    """The block "Write your own analysis" of a module (see the docstring of the file)."""

    def __init__(self, M, ns, given, check, solution, timeout=TIMEOUT, name=None):
        import ipywidgets as w
        self.M, self.ns, self.given = M, ns, given.strip()
        self.check, self.solution = (check or "").strip(), (solution or "").strip()
        self.timeout = timeout
        # the key of the block in the state of the proposal (own_code, own_result): the module, and a name when the
        # module has several blocks ("m2_reduction:background"); "page:free" for the free block at the end of a page
        mid = M.mod["id"] if getattr(M, "mod", None) else "page"
        self.key = f"{mid}:{name}" if name else mid
        saved = (M._state().get("own_code") or {}).get(self.key)
        self.ed = editor(saved or START)
        self.given_out = w.Output()
        self.out = w.Output()
        self.test = w.Output()
        self.status = w.HTML()
        self.sol = w.HTML()
        self.go = w.Button(description="Run", icon="play", button_style="primary", tooltip="Run your code (Ctrl+Enter)",
                           layout=w.Layout(width="auto"))
        self.stop_btn = w.Button(description="Stop", icon="stop", disabled=True, layout=w.Layout(width="auto"))
        self.again = w.Button(description="Start from scratch", icon="undo", layout=w.Layout(width="auto"),
                              tooltip="Your code is replaced by the empty start (it cannot be undone)")
        # the teacher view (quiz.teacher_view): the solution one click away, as the answers of the questions, and it
        # can be put into the editor and run (her request of 2026-12-07)
        self.teach = []
        try:
            import quiz
            teacher = quiz.teacher_view()
        except Exception:                              # noqa: BLE001
            teacher = False
        if teacher and self.solution:
            show = w.Button(description="Show the solution (teacher)", icon="eye", layout=w.Layout(width="auto"),
                            tooltip="Only in the teacher view: the students see it after their first run")
            use = w.Button(description="Put it in the editor", icon="paste", layout=w.Layout(width="auto"),
                           tooltip="Replaces the code of the editor by the solution: then Run")
            use.layout.display = "none"

            def reveal(_):
                self.sol.value = (PAGE_CSS + "<details class='own-sol' open><summary>The solution (teacher)</summary>"
                                  f"<pre>{html.escape(self.solution)}</pre></details>")
                show.layout.display, use.layout.display = "none", None
            show.on_click(reveal)
            use.on_click(lambda _: setattr(self.ed, "value", self.solution))
            self.teach = [show, use]
        self.go.on_click(lambda _: self.start())
        self.stop_btn.on_click(lambda _: self._stop.set())
        self.again.on_click(lambda _: setattr(self.ed, "value", START))
        if hasattr(self.ed, "run"):
            self.ed.observe(lambda _: self.start(), "run")
        self._stop = threading.Event()
        self.running = False
        self.runs = 0
        shown = "\n".join(_without_prints(self.given))
        self.head = w.HTML(PAGE_CSS + "<div class='own-given'><span class='t'>Already done for you</span>"
                           f"<pre>{html.escape(shown)}</pre></div>")
        self._load()                                   # what the given lines print now (the values of the page)
        self.status.value = ("<span class='own-status'>Write below, then <b>Run</b> (or Ctrl+Enter). "
                             f"A run stops by itself after {timeout:.0f} s.</span>")

    def widget(self):
        import ipywidgets as w
        return w.VBox([self.head, self.given_out, self.ed,
                       w.HBox([self.go, self.stop_btn, self.again, *self.teach[:1], self.status],
                              layout=w.Layout(align_items="center", flex_flow="row wrap", gap="8px")),
                       self.out, self.test, self.sol, *self.teach[1:]])

    def _load(self):
        """A fresh copy of the namespace of the module, with the given lines run in it (they print into given_out)."""
        from page_output import into
        env = dict(self.ns)
        with into(self.given_out):
            exec(compile(self.given, "<given>", "exec"), env)
        return env

    def start(self):
        if self.running:
            return
        code = self.ed.value
        try:                                           # the code is kept with the state of the proposal
            st = dict(self.M._state().get("own_code") or {})
            st[self.key] = code
            self.M._save_state(own_code=st)
        except OSError:
            pass
        self.out.outputs = ()
        self.test.outputs = ()
        try:
            env = self._load()
        except Exception:                              # noqa: BLE001
            self.status.value = "<span class='own-status'>The data of the page are not ready: do the steps above first.</span>"
            return
        try:
            compiled = compile(code, SOURCE, "exec")
        except SyntaxError as e:
            self.out.append_stderr(f"Your code cannot be read, line {e.lineno}: {e.msg}\n"
                                   + (f"    {e.text.rstrip()}\n" if e.text else ""))
            self.status.value = "<span class='own-status'>Correct the line shown, then run again.</span>"
            return
        self.running = True
        self._stop.clear()
        self.go.disabled, self.stop_btn.disabled = True, False
        self.status.value = "<span class='own-status'>Running…</span>"
        threading.Thread(target=self._work, args=(compiled, env), daemon=True).start()

    def _work(self, compiled, env):
        import builtins
        import matplotlib.pyplot as plt
        out, stop = self.out, self._stop
        deadline = time.monotonic() + self.timeout

        def say(*a, sep=" ", end="\n", file=None, flush=False):     # print, into the output of the block
            if file not in (None, sys.stdout, sys.stderr):
                return builtins.print(*a, sep=sep, end=end, file=file, flush=flush)
            (out.append_stderr if file is sys.stderr else out.append_stdout)(sep.join(map(str, a)) + end)

        def show(*a, **k):
            for x in a:
                out.append_display_data(x)

        def tracer(frame, event, arg):
            if stop.is_set() or time.monotonic() > deadline:
                raise _Stopped()
            return tracer if frame.f_code.co_filename == SOURCE else None

        env.update(print=say, display=show)
        _own_figures()
        _tls.own, _tls.num, _tls.mine = True, None, set()
        mine = _tls.mine
        real_show = plt.show
        plt.show = lambda *a, **k: (_figures(out, mine) if getattr(_tls, "own", False) else real_show(*a, **k))
        t0 = time.monotonic()
        error = None
        sys.settrace(tracer)
        try:
            exec(compiled, env)
        except _Stopped:
            error = "stopped"
        except BaseException as e:                   # noqa: BLE001 (SystemExit, KeyboardInterrupt too)
            error = e
        finally:
            sys.settrace(None)
            plt.show = real_show
        try:
            _figures(out, mine)
        except Exception:                            # noqa: BLE001
            pass
        _tls.own = False
        dt = time.monotonic() - t0
        if error == "stopped":
            why = "you stopped it" if stop.is_set() else f"it took more than {self.timeout:.0f} s"
            out.append_stderr(f"Your code was stopped: {why}. A loop that never ends? Too many points?\n")
        elif error is not None:
            out.append_stderr(_short_traceback(error))
        self.M._in_main(lambda: self._finish(env, error, dt))

    def _finish(self, env, error, dt):
        from page_output import into
        self.running = False
        self.runs += 1
        self.go.disabled, self.stop_btn.disabled = False, True
        if error is None:
            self.status.value = f"<span class='own-status'>Done in {dt:.1f} s.</span>"
            ok = None
            if self.check:                           # a free block (no task) has no test
                try:
                    with into(self.test):
                        ok = eval(compile(self.check, "<test>", "eval"), env)
                except Exception as e:               # noqa: BLE001
                    self.test.append_stderr(f"The test could not run: {type(e).__name__}: {e}\n")
            try:                                     # the result of the test, for the file of Submit
                st = dict(self.M._state().get("own_result") or {})
                st[self.key] = dict(ok=bool(ok) if self.check else None, time=time.strftime("%Y-%m-%d %H:%M:%S"))
                self.M._save_state(own_result=st)
            except OSError:
                pass
        else:
            self.status.value = "<span class='own-status'>Not finished: read the message below.</span>"
        if self.runs == 1 and self.solution and not self.teach:     # (teacher: the button above)
            self.sol.value = (PAGE_CSS + "<details class='own-sol'><summary>A solution (open it once you have tried)"
                              f"</summary><pre>{html.escape(self.solution)}</pre></details>")


def own(M, ns, given, check, solution, timeout=TIMEOUT, name=None):
    """Displays the block "Write your own analysis" of module M (ns: the namespace of the module). name: to tell
    apart several blocks of one module; check="" and solution="": a free block (no test, no solution)."""
    from IPython.display import display
    block = OwnAnalysis(M, ns, given, check, solution, timeout, name=name)
    BLOCKS.append(block)                             # (the checks of the pages run each solution through its block)
    display(block.widget())
    return block
