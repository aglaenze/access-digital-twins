// The physicist's notebook (quiz.CalcPad, her request of 2026-12-11: the calculator as a small button beside the
// answer, opening a notebook on the side). One notebook per page, a drawer on the right edge: squared paper, a red
// margin, the student's lines of calculation written in ink; the last line is where she writes. Python evaluates
// (quiz.calc_eval, request "eval") and puts a result into the boxes of the question it was opened from (request
// "put"). Several views of the one model may exist (each question holds one): only the first one draws.
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}

function render({ model, el: root }) {
  const live = document.querySelector(".cp-drawer");
  if (live && live.isConnected) return;               // the notebook is already on the page
  // on the body: a fixed drawer must not sit inside an output that clips or transforms it
  const drawer = el("div", { class: "cp-drawer" }, document.body);
  const tab = el("button", { class: "cp-tab", title: "Your notebook" }, document.body);
  el("span", { text: "notebook" }, tab);
  const head = el("div", { class: "cp-head" }, drawer);
  const title = el("div", { class: "cp-title" }, head);
  const close = el("button", { class: "cp-x", text: "×", title: "Close" }, head);
  const page = el("div", { class: "cp-page" }, drawer);
  const foot = el("div", { class: "cp-foot" }, drawer);
  el("div", { class: "cp-help", html: "+ − × (*) ÷ (/) ^ ( ) · sqrt exp ln log10 sin cos tan · pi · <b>ans</b> = your last result. Enter to compute." }, foot);
  const clear = el("button", { class: "cp-clear", text: "Tear off the page" }, foot);

  function write() {
    model.set("request", { kind: "eval", expr: inp.value, n: Date.now() });
    model.save_changes();
  }
  let inp;
  function draw() {
    drawer.classList.toggle("open", !!model.get("shown"));
    tab.style.display = model.get("shown") || !model.get("used") ? "none" : "";
    title.innerHTML = `<b>Notebook</b>${model.get("title") ? " · " + model.get("title") : ""}`;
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
        b.onclick = () => { model.set("request", { kind: "put", k, n: Date.now() }); model.save_changes(); };
      });
    }
    const row = el("div", { class: "cp-line cp-new" }, page);
    inp = el("input", { class: "cp-in", placeholder: L.length ? "next line…" : "e.g. (1.64 − 0.50) / 5.6", spellcheck: "false" }, row);
    const eq = el("button", { class: "cp-eq", text: "=" }, row);
    inp.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && inp.value.trim()) write(); });
    eq.onclick = () => { if (inp.value.trim()) write(); };
    page.scrollTop = page.scrollHeight;
    if (model.get("shown")) setTimeout(() => inp.focus(), 50);
  }
  close.onclick = () => { model.set("shown", false); model.save_changes(); };
  tab.onclick = () => { model.set("shown", true); model.save_changes(); };
  clear.onclick = () => { model.set("request", { kind: "clear", n: Date.now() }); model.save_changes(); };
  for (const k of ["shown", "lines", "labels", "title", "used"]) model.on("change:" + k, draw);
  draw();
}
export default { render };
