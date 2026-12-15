// The drawer of the page (quiz.CalcPad), on its right edge, opened by two separate tabs on the edge of the page,
// "logbook" and "calculator" (her requests of 2026-12-15; a single tab with both inside was not what she asked):
//  * Logbook: the student's scientific notebook. It writes itself as the student works (each measurement of the
//    proposal, each result found, with its method) and the student adds lines (logbook.py builds the entries);
//  * Calculator: the calculator of 2026-12-11 (the small button beside an answer opens it): squared paper, the lines
//    of calculation in ink; Python evaluates (quiz.calc_eval, request "eval") and puts a result into the boxes of the
//    question it was opened from (request "put").
// One drawer per page: several views of the one model may exist (each question holds one); only the first draws.
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
function dayOf(t) {                       // "2026-12-14 12:28:42" -> "Monday 14 December"
  const d = new Date(t.slice(0, 10) + "T12:00:00");
  return isNaN(d) ? "" : `${DAYS[d.getDay()]} ${d.getDate()} ${MONTHS[d.getMonth()]}`;
}
const KIND = { measure: "Measured", result: "Result", note: "Note" };

function render({ model, el: root }) {
  const live = document.querySelector(".cp-drawer");
  if (live && live.isConnected) return;               // the drawer is already on the page
  // on the body: a fixed drawer must not sit inside an output that clips or transforms it
  const drawer = el("div", { class: "cp-drawer" }, document.body);
  // the two tabs on the edge of the page; with the drawer open they stand on its edge, the open one marked
  const sides = el("div", { class: "cp-sides" }, document.body);
  const sLog = el("button", { class: "cp-tab", title: "Your logbook: what you measured, found and noted" }, sides);
  el("span", { text: "logbook" }, sLog);
  const sCalc = el("button", { class: "cp-tab", title: "Your calculator" }, sides);
  el("span", { text: "calculator" }, sCalc);
  const head = el("div", { class: "cp-head" }, drawer);
  const name = el("div", { class: "cp-name" }, head);
  const close = el("button", { class: "cp-x", text: "×", title: "Close" }, head);
  // the two tabs in one place: the drawer has one height, so changing tab never moves anything
  const log = el("div", { class: "cp-log" }, drawer);
  const logHead = el("div", { class: "lb-head" }, log);
  const logPage = el("div", { class: "lb-page" }, log);
  const logFoot = el("div", { class: "lb-foot" }, log);
  const noteIn = el("textarea", { class: "lb-in", rows: "2", placeholder: "Write a line in your logbook: what you did, what you saw, what you think…", spellcheck: "true" }, logFoot);
  const noteGo = el("button", { class: "lb-add", text: "Add" }, logFoot);
  const calc = el("div", { class: "cp-calc" }, drawer);
  const title = el("div", { class: "cp-title" }, calc);
  const page = el("div", { class: "cp-page" }, calc);
  const foot = el("div", { class: "cp-foot" }, calc);
  el("div", { class: "cp-help", html: "+ − × (*) ÷ (/) ^ ( ) · sqrt exp ln log10 sin cos tan · pi · <b>ans</b> = your last result. Enter to compute." }, foot);
  const clear = el("button", { class: "cp-clear", text: "Tear off the page" }, foot);

  const ask = (r) => { model.set("request", Object.assign({ n: Date.now() }, r)); model.save_changes(); };

  // ---------------------------------------------------------------- the logbook
  let seen = -1;
  function drawLog() {
    const E = model.get("entries") || [];
    const h = model.get("head");
    logHead.textContent = h || "";                       // (the name of the page is in the head of the drawer)
    logHead.style.display = h ? "" : "none";
    const atEnd = logPage.scrollHeight - logPage.scrollTop - logPage.clientHeight < 40;
    logPage.innerHTML = "";
    if (!E.length) {
      el("div", { class: "lb-empty", html: "Your logbook writes itself as you work: each <b>measurement</b> you take and each <b>result</b> you find, with its method. Add your own lines below." }, logPage);
      return;
    }
    let day = "";
    for (const e of E) {
      const d = e.time ? dayOf(e.time) : "Earlier";
      if (d !== day) { el("div", { class: "lb-day", text: d }, logPage); day = d; }
      const row = el("div", { class: `lb-e lb-${e.kind}` + (e.shown ? " lb-shown" : "") }, logPage);
      el("div", { class: "lb-time", text: e.time ? e.time.slice(11, 16) : "" }, row);
      const b = el("div", { class: "lb-b" }, row);
      const meta = el("div", { class: "lb-meta" }, b);
      el("span", { class: "lb-k", text: KIND[e.kind] || e.kind }, meta);
      if (e.tag) el("span", { class: "lb-tag", text: e.tag }, meta);
      if (e.kind === "note") {
        el("div", { class: "lb-ink", text: e.text }, b);
        const x = el("button", { class: "lb-del", text: "×", title: "Cross out this line" }, meta);
        x.onclick = () => ask({ kind: "unnote", id: e.id });
        continue;
      }
      el("div", { class: "lb-title", text: e.title || "" }, b);
      if (e.body) el("div", { class: "lb-body", html: e.body }, b);
      if (e.method) {
        const m = el("div", { class: "lb-method", html: e.method }, b);
        m.title = "Click to read it all";
        m.onclick = () => m.classList.toggle("open");
      }
    }
    if (window.MathJax && window.MathJax.typesetPromise) window.MathJax.typesetPromise([logPage]).catch(() => {});
    if (E.length !== seen || atEnd) logPage.scrollTop = logPage.scrollHeight;
    seen = E.length;
  }
  const addNote = () => { const t = noteIn.value.trim(); if (t) { ask({ kind: "note", text: t }); noteIn.value = ""; } };
  noteGo.onclick = addNote;
  noteIn.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); addNote(); } });

  // ---------------------------------------------------------------- the calculator
  let inp;
  function drawCalc() {
    title.innerHTML = model.get("title") ? `For <b>${model.get("title")}</b>` : "";
    title.style.display = model.get("title") ? "" : "none";
    page.innerHTML = "";
    const L = model.get("lines") || [];
    L.forEach((l, i) => {
      const last = i === L.length - 1;
      const row = el("div", { class: "cp-line" + (last ? " cp-last" : "") }, page);
      el("span", { class: "cp-expr", text: l.expr }, row);
      el("span", { class: l.ok ? "cp-res" : "cp-err", text: l.ok ? ` = ${l.out}` : `  ${l.out}` }, row);
    });
    const labs = model.get("labels") || [];
    const L1 = L[L.length - 1];
    if (L1 && L1.ok && labs.length) {
      const puts = el("div", { class: "cp-puts" }, page);
      labs.forEach((lab, k) => {
        const b = el("button", { class: "cp-put", text: `→ ${lab || "my answer"}` }, puts);
        b.onclick = () => ask({ kind: "put", k });
      });
    }
    const row = el("div", { class: "cp-line cp-new" }, page);
    inp = el("input", { class: "cp-in", placeholder: L.length ? "next line…" : "e.g. (1.64 − 0.50) / 5.6", spellcheck: "false" }, row);
    const eq = el("button", { class: "cp-eq", text: "=" }, row);
    const write = () => { if (inp.value.trim()) ask({ kind: "eval", expr: inp.value }); };
    inp.addEventListener("keydown", (ev) => { if (ev.key === "Enter") write(); });
    eq.onclick = write;
    page.scrollTop = page.scrollHeight;
  }

  // ---------------------------------------------------------------- the drawer
  function frame() {
    const open = !!model.get("shown"), onLog = model.get("tab") !== "calc";
    drawer.classList.toggle("open", open);
    sides.style.display = model.get("used") ? "" : "none";
    sides.classList.toggle("open", open);
    sLog.classList.toggle("on", open && onLog); sCalc.classList.toggle("on", open && !onLog);
    name.textContent = onLog ? "Logbook" : "Calculator";
    log.classList.toggle("off", !onLog); calc.classList.toggle("off", onLog);
    if (open && !onLog) setTimeout(() => inp && inp.focus(), 50);      // (the calculator: ready to type)
  }
  const show = (tab) => {
    model.set("tab", tab);
    if (tab === "log") ask({ kind: "refresh" });            // (a measurement taken since: it is read again)
    else model.save_changes();
  };
  close.onclick = () => { model.set("shown", false); model.save_changes(); };
  // a tab opens its page; the tab of the page already open closes the drawer
  const side = (tab) => () => {
    const here = model.get("shown") && (model.get("tab") === "calc") === (tab === "calc");
    if (here) { model.set("shown", false); model.save_changes(); return; }
    model.set("shown", true); show(tab);
  };
  sLog.onclick = side("log");
  sCalc.onclick = side("calc");
  clear.onclick = () => ask({ kind: "clear" });
  for (const k of ["shown", "used", "tab"]) model.on("change:" + k, frame);
  for (const k of ["lines", "labels", "title"]) model.on("change:" + k, drawCalc);
  for (const k of ["entries", "head"]) model.on("change:" + k, drawLog);
  drawLog(); drawCalc(); frame();
}
export default { render };
