// "Without code" (MSc card): an MSc notebook: the notebook shown as a page of the BSc level. Run inside the notebook
// (Notebook 7), by the shell of the app (applyView in app.js): __twinCleanView(true) or __twinCleanView(false).
//   - no header, no menu bar, no toolbar (hidden as widgets: the layout closes the gap);
//   - code cells show their outputs only; no prompts, no cell selection (a click outside the outputs does not
//     reach the notebook), no collapsers, no cell toolbar;
//   - the keys that act on cells (a, b, d d, x, Enter, ...) do nothing outside the fields of the widgets;
//   - a button "Update the analysis with my new files", shown only after a new measurement (a file of the proposal
//     folder newer than at the last analysis), runs the whole notebook again (the newest files, the model, the answers).
window.__twinCleanView = function (on) {
  const a = window.jupyterapp;
  if (!a) return "no app";
  const sh = a.shell;
  // the header, the menus and the toolbar; done again later: at its first start Notebook 7 reads its settings once
  // ready (app.restored) and shows its header again, and a new widget or a resize brings its own toolbar or header
  const bars = () => {
    const c = !!window.__twinClean;
    try { c ? sh.collapseTop() : sh.expandTop(); } catch (e) { /* older API */ }
    try { if (sh.menu) { c ? sh.menu.hide() : sh.menu.show(); } } catch (e) { /* */ }
    const w = sh.currentWidget;
    try { if (w && w.toolbar) { c ? w.toolbar.hide() : w.toolbar.show(); } } catch (e) { /* */ }
  };
  window.__twinClean = on;
  bars();
  if (!window.__twinCleanBars) {
    window.__twinCleanBars = true;
    const later = () => { if (window.__twinClean) bars(); };
    try { a.restored.then(() => { later(); setTimeout(later, 300); setTimeout(later, 1500); }); } catch (e) { /* */ }
    try { sh.currentChanged.connect(later); } catch (e) { /* */ }
    try { a.formatChanged.connect(later); } catch (e) { /* */ }
    [1000, 3000, 6000].forEach((t) => setTimeout(later, t));
  }
  let st = document.getElementById("twin-clean-css");
  if (on && !st) {
    st = document.createElement("style");
    st.id = "twin-clean-css";
    st.textContent = `
      .jp-CodeCell .jp-Cell-inputWrapper { display: none !important; }
      .jp-InputPrompt, .jp-OutputPrompt, .jp-Collapser, .jp-InputCollapser, .jp-OutputCollapser,
      .jp-cell-toolbar, .jp-cell-menu, .jp-Notebook-footer { display: none !important; }
      /* the strip on the left of the outputs that folds them into a scroll box: without the prompts it lay over the
         answers of the questions (a click folded the output instead of ticking the answer) */
      .jp-OutputArea-promptOverlay { display: none !important; }
      .jp-Cell.jp-mod-outputsScrolled .jp-OutputArea { max-height: none !important; overflow: visible !important; }
      .jp-Notebook .jp-Cell, .jp-Notebook .jp-Cell.jp-mod-selected, .jp-Notebook .jp-Cell.jp-mod-active,
      .jp-Notebook.jp-mod-commandMode .jp-Cell.jp-mod-active.jp-mod-selected,
      .jp-Notebook.jp-mod-editMode .jp-Cell.jp-mod-active { background: transparent !important; box-shadow: none !important;
        border-color: transparent !important; outline: none !important; }
      .jp-Notebook .jp-Cell::before, .jp-Notebook .jp-Cell::after { display: none !important; }
      .jp-Notebook .jp-Cell .jp-InputArea, .jp-Notebook .jp-Cell .jp-Cell-inputArea, .jp-Notebook .jp-Cell .jp-InputArea-editor,
      .jp-Notebook .jp-Cell .jp-MarkdownOutput, .jp-Notebook .jp-Cell:focus, .jp-Notebook .jp-Cell *:focus:not(input):not(textarea):not(select) {
        border-color: transparent !important; box-shadow: none !important; outline: none !important; }
      .jp-MarkdownCell .jp-RenderedHTMLCommon { cursor: default; user-select: text; }
      .jp-Cell-outputWrapper { margin-top: 2px; }
      #top-panel-wrapper, #menu-panel-wrapper, .jp-NotebookPanel-toolbar { display: none !important; }
      /* "weird edges" while scrolling (2026-12-02): the notebook is drawn as a sheet (white, a shadow, a margin above
         it, its end mid-screen) on another gray: in this view the page has one paper everywhere, as a Voila page
         (twin.css: #ECEEE8), with no sheet edge, no shadow and no strip of another gray */
      html body, html body #main-panel, html body .jp-NotebookPanel, html body .jp-Notebook,
      html body .jp-WindowedPanel-outer, html body .jp-WindowedPanel-inner, html body .jp-WindowedPanel-viewport { background: #ECEEE8 !important; box-shadow: none !important; border: 0 !important;
        border-radius: 0 !important; }`;
    document.head.append(st);
  } else if (!on && st) {
    st.remove();
  }
  const isField = (t) => !!(t && t.matches && t.matches("input:not([type=radio]):not([type=checkbox]):not([type=button]), textarea, select, [contenteditable='true']"));
  if (!window.__twinCleanKeys) {
    window.__twinCleanKeys = true;
    window.addEventListener("keydown", (e) => {
      if (!window.__twinClean) return;
      const typing = e.target && e.target.closest &&
        e.target.closest("input, textarea, select, [contenteditable='true'], .widget-text, .widget-textarea");
      if (typing && isField(e.target)) {          // (the same mark as at focusin, if the focus came another way)
        const nbNode = e.target.closest(".jp-Notebook");
        if (nbNode && !nbNode.classList.contains("jp-mod-readWrite")) {
          nbNode.classList.add("jp-mod-readWrite");
          e.target.addEventListener("focusout", () => nbNode.classList.remove("jp-mod-readWrite"), { once: true });
        }
      }
      if (typing || e.ctrlKey || e.metaKey || e.altKey) return;     // the widgets' fields; Ctrl+S, copy...
      e.stopPropagation();                                          // not to the commands of the notebook
    }, true);
    // no cell selected by a click: outside the outputs (widgets, plots) the notebook never sees the click
    // (the text can still be selected and copied: only the notebook's own handler is skipped)
    // In the outputs (the questions, buttons, sliders), the event reaches its widget first, then stops before the
    // notebook: otherwise the notebook selects the cell and takes the focus, and the answer is not ticked (2026-11-16)
    for (const ev of ["mousedown", "pointerdown", "dblclick", "focusin"]) {
      window.addEventListener(ev, (e) => {
        if (!window.__twinClean || !e.target.closest || !e.target.closest(".jp-Notebook")) return;
        const out = e.target.closest(".jp-OutputArea");
        if (!out) { e.stopPropagation(); return; }
        // the cell of this output becomes the active cell (as the notebook would do itself): otherwise the notebook
        // gives the focus back to its active cell (the first text cell, locked) right after the click, and a field of
        // a widget (the title of a measurement) never gets the keys (2026-11-27)
        try {
          const w = a.shell.currentWidget, nb = w && w.content;
          const k = nb ? nb.widgets.findIndex((c) => c.node.contains(out)) : -1;
          if (k >= 0 && nb.activeCellIndex !== k) nb.activeCellIndex = k;
        } catch (err) { /* older API */ }
        // a field of a widget (a title, a value): the notebook must know that keys are typed into it. It marks itself
        // "jp-mod-readWrite" when it sees this focus (its shortcuts are ".jp-mod-commandMode:not(.jp-mod-readWrite)"),
        // but it does not see it here: done by hand, otherwise each letter is a command of the notebook (o hides the
        // outputs, b adds a cell, m and 1 change the cell: "the cell is read-only", 2026-11-27)
        if (ev === "focusin" && isField(e.target)) {
          const nbNode = e.target.closest(".jp-Notebook");
          nbNode.classList.add("jp-mod-readWrite");
          e.target.addEventListener("focusout", () => nbNode.classList.remove("jp-mod-readWrite"), { once: true });
        }
        out.addEventListener(ev, (e2) => e2.stopPropagation(), { once: true });
      }, true);
    }
  }
  let b = document.getElementById("twin-analyze");
  if (!on) { if (b) b.remove(); return "code shown"; }
  if (!b) {
    // shown only after a new measurement (her choice, 2026-11-27): the newest file of the proposal folder of the
    // notebook (its variable FOLDER), asked of the kernel every few seconds without running a cell; the button
    // appears when a file is newer than at the last analysis, and goes away once the analysis is made again
    const label = "↻  Update the analysis with my new files";
    b = document.createElement("button");
    b.id = "twin-analyze";
    b.textContent = label;
    b.title = "You measured again: every plot and result of this page is made again from your newest files";
    b.style.cssText = "position:fixed;right:24px;bottom:24px;z-index:1000;background:#1B1F24;color:#fff;border:0;" +
      "border-radius:6px;padding:11px 18px;font:600 14px 'IBM Plex Sans','Segoe UI',system-ui,sans-serif;box-shadow:0 4px 14px rgba(27,31,36,.25);cursor:pointer;display:none";
    const EXPR = "(lambda os, d: max([0] + [os.path.getmtime(os.path.join(d, f)) for f in os.listdir(d)]) " +
      "if d and os.path.isdir(d) else 0)(__import__('os'), globals().get('FOLDER'))";
    const stamp = async () => {
      try {
        const w = a.shell.currentWidget, k = w && w.sessionContext && w.sessionContext.session && w.sessionContext.session.kernel;
        if (!k || (w.sessionContext.kernelDisplayStatus || "") === "busy") return null;
        const r = await k.requestExecute({ code: "", silent: true, store_history: false, user_expressions: { s: EXPR } }).done;
        const v = r && r.content && r.content.user_expressions && r.content.user_expressions.s;
        return v && v.status === "ok" ? parseFloat(v.data["text/plain"]) || 0 : null;
      } catch (e) { return null; }
    };
    let base = null;
    const poll = async () => {
      if (!document.body.contains(b)) return;
      const s = await stamp();
      if (s !== null) {
        if (base === null) base = s;             // the files at the opening of the page: already analyzed
        b.style.display = s > base + 0.5 ? "" : "none";
      }
      setTimeout(poll, 4000);
    };
    setTimeout(poll, 4000);
    b.onclick = async () => {
      b.disabled = true; b.textContent = "Updating…";
      const s = await stamp();
      try { await window.jupyterapp.commands.execute("notebook:run-all-cells"); }
      finally {
        b.disabled = false; b.textContent = label;
        if (s !== null) base = s;
        b.style.display = "none";
      }
    };
    document.body.append(b);
  }
  return "code hidden";
};
