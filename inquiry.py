"""The inquiry cycle of a module (her request of 2026-12-18: the didactics of ILOs and IBSE). Two small widgets, the
first and the last step of the cycle of Pedaste et al. (Educ. Res. Rev. 14, 47, 2015) that the benches did not have:

  * hypothesis(M, prompt, options): at the top of a module, after its question, the student commits to a first guess
    (not graded: a hypothesis is not an answer); the choice is kept in the state of the experiment;
  * reflect(M): at the end of the module, before "What you know", the guess comes back and the student judges it
    against their own results (confirmed, partly, refuted) and says what changed their mind (metacognition).

experiment.yml: modules[].hypothesis: {prompt, options: [...]} (modules.py writes both calls). The clicks are handled
in the browser (anywidget; a Python button would wait behind the kernel), Python only keeps them.
"""
import html

_W = {}
_REFLECT = {}          # the reflection widget of each module, updated when the guess changes (the end of a module
                      # is drawn when the module opens, before the student guesses)

_ESM = r"""
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function render({ model, el: root }) {
  root.classList.add("iq");
  const draw = () => {
    root.innerHTML = "";
    const c = model.get("ctx"), st = Object.assign({}, model.get("state") || {});
    const save = (k, v) => { st[k] = v; model.set("state", Object.assign({}, st)); model.save_changes(); draw(); };
    if (c.kind === "guess") {
      root.appendChild(el("div", "iq-h", "Your first guess"));
      root.appendChild(el("div", "iq-p", c.prompt));
      const row = el("div", "iq-row");
      c.options.forEach((o, i) => {
        const b = el("button", "iq-b" + (st.guess === i ? " on" : ""), o);
        b.onclick = () => save("guess", i);
        row.appendChild(b);
      });
      root.appendChild(row);
      root.appendChild(el("div", "iq-note", st.guess == null
        ? "There is no wrong guess here: choose what you think now. The module will test it, and you will come back to it at the end."
        : "Kept. Now find out with the module, and change your mind as often as your results ask you to."));
    } else {
      root.appendChild(el("div", "iq-h", "Back to your first guess"));
      if (c.guess == null) { root.appendChild(el("div", "iq-p", "You did not make a guess at the start of this module.")); return; }
      root.appendChild(el("div", "iq-p", c.prompt));
      const g = el("div", "iq-g"); g.innerHTML = "<b>You guessed:</b> " + c.options[c.guess].replace(/</g, "&lt;"); root.appendChild(g);
      root.appendChild(el("div", "iq-p", "Compare it with what you found in this module. Your guess was:"));
      const row = el("div", "iq-row");
      ["confirmed by my results", "partly right", "refuted by my results"].forEach((o, i) => {
        const b = el("button", "iq-b" + (st.verdict === i ? " on" : ""), o); b.onclick = () => save("verdict", i); row.appendChild(b);
      });
      root.appendChild(row);
      if (st.verdict != null) {
        root.appendChild(el("div", "iq-p", "What decided it? Choose the result of this module that told you most."));
        const r2 = el("div", "iq-row");
        c.evidence.forEach((o, i) => { const b = el("button", "iq-b" + (st.why === i ? " on" : ""), o); b.onclick = () => save("why", i); r2.appendChild(b); });
        root.appendChild(r2);
        if (st.why != null) root.appendChild(el("div", "iq-note", st.verdict === 0
          ? "A guess confirmed by your own measurement is now a result: you can say why it is true."
          : "Changing your mind on the evidence is what a scientist does: note it in your logbook."));
      }
    }
  };
  draw();
  model.on("change:ctx", draw);
}
export default { render };
"""

_CSS = """
.iq {background:#F3F1FB; border-left:5px solid #7B61C9; border-radius:8px; padding:10px 14px; margin:6px 0 10px;
     font-family:inherit; color:#1E2430}
.iq-h {font-weight:600; color:#4B3A8F; margin-bottom:4px}
.iq-p {margin:4px 0}
.iq-row {display:flex; flex-wrap:wrap; gap:8px; margin:6px 0}
.iq-b {border:1px solid #B9AEE0; background:#fff; border-radius:16px; padding:5px 12px; cursor:pointer; font:inherit;
       color:#1E2430; flex:0 0 auto}
.iq-b.on {background:#4B3A8F; color:#fff; border-color:#4B3A8F}
.iq-g {background:#fff; border-radius:6px; padding:6px 10px; margin:4px 0}
.iq-note {font-size:13px; color:#5A5F6B; margin-top:4px}
"""


def _cls():
    if "W" not in _W:
        import anywidget
        import traitlets as t

        class Inquiry(anywidget.AnyWidget):
            _esm = _ESM
            _css = _CSS
            ctx = t.Dict().tag(sync=True)
            state = t.Dict().tag(sync=True)
        _W["W"] = Inquiry
    return _W["W"]


def _mine(M):
    return dict((M._state().get("inquiry") or {}).get(M.mod["id"]) or {})


def _keep(M, **kw):
    allq = dict(M._state().get("inquiry") or {})
    allq[M.mod["id"]] = dict(allq.get(M.mod["id"]) or {}, **kw)
    M._save_state(inquiry=allq)


def hypothesis(M, prompt, options):
    """The first guess of the module (not graded)."""
    from IPython.display import display
    st = _mine(M)
    wd = _cls()(ctx=dict(kind="guess", prompt=prompt, options=list(options)),
                state={k: st[k] for k in ("guess",) if k in st})
    def on(ch):
        g = ch["new"].get("guess")
        _keep(M, guess=g)
        r = _REFLECT.get(M.mod["id"])
        if r is not None:
            r.ctx = dict(r.ctx, guess=g)
    wd.observe(on, "state")
    display(wd)
    return wd


def reflect(M, evidence):
    """The guess judged against the student's own results (end of the module): evidence, the results of the module
    the student may name as decisive."""
    from IPython.display import display
    h = M.mod.get("hypothesis") or {}
    st = _mine(M)
    wd = _cls()(ctx=dict(kind="reflect", prompt=html.unescape(h.get("prompt", "")), options=list(h.get("options", [])),
                         guess=st.get("guess"), evidence=list(evidence)),
                state={k: st[k] for k in ("verdict", "why") if k in st})
    wd.observe(lambda ch: _keep(M, **{k: ch["new"].get(k) for k in ("verdict", "why")}), "state")
    _REFLECT[M.mod["id"]] = wd
    display(wd)
    return wd
