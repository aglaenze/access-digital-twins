// The game of the anode modules (experiments/anode_reduction, the last module, kit.game_bench). A bar from Fyr's stack
// test, reduced under a bending load: send the reduction degree of its bent part (A) and beyond its load point (B).
// 3 hours of beam to share between the open beam, the two holders of standards (or the standards of module 3, reused)
// and the bar. A · the plan and its predicted errors (the noise of the twin's counts, calib.json); B · the measurement
// (Python: kit.game_measure, the fast twin) and the answer sent (kit.game_score).
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
function sv(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (attrs && attrs.class && attrs.fill) e.style.fill = attrs.fill;      // (a class sets fill: the color given wins)
  if (parent) parent.appendChild(e);
  return e;
}

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ t_ob: 30, t_std: 30, t_bar: 60, reuse: false }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl", "an");
  el("div", { class: "stl-k", text: `The night shift · Fyr's bar, ${c.budget / 60} hours of beam` }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your plan" }, pA);
  const sl = (key, label, max) => {
    const r = el("div", { class: "stl-row" }, pA);
    el("span", { class: "stl-l", text: label }, r);
    const s = el("input", { type: "range", min: "5", max: String(max), step: "5", value: String(st[key]), class: "stl-range" }, r);
    const v = el("b", { class: "stl-v" }, r);
    s.oninput = () => { st[key] = +s.value; plan(); }; s.onchange = save;
    return [s, v];
  };
  const [sOb, vOb] = sl("t_ob", "open beam", 120);
  const [sStd, vStd] = sl("t_std", "each standards holder", 120);
  const [sBar, vBar] = sl("t_bar", "Fyr's bar", 180);
  const rr = el("div", { class: "stl-row" }, pA);
  const lab = el("label", { class: "an-tick" }, rr);
  const cb = el("input", { type: "checkbox" }, lab); cb.checked = st.reuse; cb.disabled = !c.have_std;
  el("span", { html: c.have_std ? " reuse my standards of module 3 (same setup, 1 h each): no beam for them" : " reuse my standards of module 3 (you have not counted them: module 3)" }, lab);
  cb.onchange = () => { st.reuse = cb.checked; save(); plan(); };
  const gA = sv("svg", { viewBox: "0 0 440 230", class: "stl-svg" }, pA);
  const readA = el("div", { class: "stl-read" }, pA);
  const rowGo = el("div", { class: "stl-row" }, pA);
  const go = el("button", { class: "stl-go", text: "Measure with this plan" }, rowGo);

  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Your measurement, and your answer to Fyr" }, pB);
  const out = el("div", {}, pB);
  const rowS = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", text: "r of A (%)" }, rowS);
  const inA = el("input", { type: "number", step: "0.1", class: "stl-num" }, rowS);
  el("span", { class: "stl-l", text: "r of B (%)" }, rowS);
  const inB = el("input", { type: "number", step: "0.1", class: "stl-num" }, rowS);
  const send = el("button", { class: "stl-go", text: "Send to Fyr" }, rowS);
  const fb = el("div", { class: "stl-fb" }, pB);
  const again = el("button", { class: "stl-seg", text: "Start again with another plan" }, pB);

  const err = (cells, tStd, tBar) => Math.sqrt(0.5 * c.s1 ** 2 * (60 / tBar + 60 / st.t_ob) / cells
    + 0.27 * 0.5 * c.s1 ** 2 * (60 / tStd + 60 / (st.reuse ? 60 : st.t_ob)) / c.nstd);
  function used() { return st.t_ob + (st.reuse ? 0 : 2 * st.t_std) + st.t_bar; }
  function plan() {
    [[sOb, vOb, "t_ob"], [sStd, vStd, "t_std"], [sBar, vBar, "t_bar"]].forEach(([s, v, k]) => { v.textContent = `${st[k]} min`; });
    sStd.disabled = st.reuse;
    const tStd = st.reuse ? 60 : st.t_std, eA = err(c.cellsA, tStd, st.t_bar), eB = err(c.cellsB, tStd, st.t_bar), u = used();
    gA.innerHTML = "";
    // the budget bar
    const W = 400, L = 20;
    sv("text", { x: L, y: 16, class: "stl-t", text: `beam: ${u} of ${c.budget} min` }, gA);
    let x = L;
    [["open beam", st.t_ob, "var(--w-muted)"], ["standards", st.reuse ? 0 : 2 * st.t_std, "var(--w-blue)"], ["the bar", st.t_bar, "var(--w-red)"]].forEach(([t, m, col]) => {
      const w = W * m / c.budget; if (w <= 0) return;
      sv("rect", { x, y: 24, width: Math.min(w, L + W - x), height: 18, fill: col, opacity: 0.8 }, gA);
      if (w > 50) sv("text", { x: x + 4, y: 37, class: "stl-tk", fill: "#fff", text: t }, gA);
      x += w;
    });
    sv("rect", { x: L, y: 24, width: W, height: 18, fill: "none", stroke: u > c.budget ? "var(--w-red)" : "var(--w-muted)", "stroke-width": u > c.budget ? 2 : 1 }, gA);
    // the predicted errors
    const T = 70, B = 190, ymax = Math.max(0.08, eA * 1.2, eB * 1.2), Y = (v) => B - (B - T) * Math.min(v, ymax) / ymax;
    for (let v = 0; v <= ymax + 1e-9; v += 0.02) { sv("line", { x1: 80, x2: 420, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, gA); sv("text", { x: 76, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: Math.round(100 * v) }, gA); }
    sv("text", { x: 16, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 16 ${(T + B) / 2})`, text: "expected error of r (%)" }, gA);
    sv("line", { x1: 80, x2: 420, y1: Y(0.03), y2: Y(0.03), stroke: "var(--w-green)", "stroke-dasharray": "5 3" }, gA);
    sv("text", { x: 418, y: Y(0.03) - 4, "text-anchor": "end", class: "stl-t", text: "±3 %: full points" }, gA);
    [["A: bent part", eA, 150], ["B: beyond the load", eB, 270]].forEach(([t, e, cx]) => {
      sv("rect", { x: cx - 40, y: Y(e), width: 80, height: B - Y(e), fill: e <= 0.03 ? "var(--w-green)" : "var(--w-orange)", opacity: 0.75 }, gA);
      const near = Math.abs(Y(e) - Y(0.03)) < 14 && B - Y(e) > 18;      // (next to the dashed line: inside the bar)
      sv("text", { x: cx, y: near ? Y(e) + 14 : Y(e) - 4, "text-anchor": "middle", class: "stl-t", fill: near ? "#fff" : "var(--w-text)", text: `±${(100 * e).toFixed(1)} %` }, gA);
      sv("text", { x: cx, y: B + 16, "text-anchor": "middle", class: "stl-t", text: t }, gA);
    });
    readA.innerHTML = `σ<sub>r</sub>² = (the counts of the area, in the bar <b>and</b> in the open beam that divides it) + (the calibration line, from the standards and their open beam). Area A has ${c.cellsA} cells of 0.5 mm, area B ${c.cellsB}. `;
    const r = model.get("result") || {};
    go.disabled = !!r.areas || u > c.budget;
    if (u > c.budget) readA.innerHTML += " <span class='stl-no'>Over the budget.</span>";
  }
  go.onclick = () => { model.send({ do: "measure", plan: { t_ob: st.t_ob, t_std: st.t_std, t_bar: st.t_bar, reuse: st.reuse } }); go.disabled = true; };
  send.onclick = () => { const a = parseFloat(inA.value), b = parseFloat(inB.value); if (!isFinite(a) || !isFinite(b)) { fb.className = "stl-fb no"; fb.textContent = "Type both reduction degrees, in %."; return; } model.send({ do: "send", rA: a / 100, rB: b / 100 }); };
  again.onclick = () => model.send({ do: "again" });
  function result() {
    const r = model.get("result") || {};
    out.innerHTML = "";
    if (!r.areas) { out.innerHTML = "<div class='stl-cap'>Plan in A, then measure: the results appear here.</div>"; send.disabled = true; again.style.display = "none"; fb.innerHTML = ""; plan(); return; }
    send.disabled = !!r.score; again.style.display = "";
    let h = `<table class='stl-tbl'><tr><th>area</th><th class='n'>r measured</th></tr>`;
    [["A", "A: bent part"], ["B", "B: beyond the load point"]].forEach(([k, t]) => { h += `<tr><td>${t}</td><td class='n'><b>${(100 * r.areas[k].r).toFixed(1)} ± ${(100 * r.areas[k].dr).toFixed(1)} %</b></td></tr>`; });
    out.innerHTML = h + `</table><div class='stl-cap'>Beam used: ${r.beam.toFixed(0)} min. Your calibration lines: ` + Object.entries(r.fit).map(([k, v]) => `${k}: h = ${v[0].toFixed(3)} ${v[1] >= 0 ? "+" : "−"} ${Math.abs(v[1]).toFixed(3)} r`).join("; ") + ".</div>";
    if (r.score) { const s = r.score; fb.className = "stl-fb " + (s.points >= 100 ? "ok" : "no"); fb.innerHTML = `Sent. <b>${s.score} points</b>: ${s.points} for the reduction degrees (A off by ${(100 * s.errA).toFixed(1)} %, B by ${(100 * s.errB).toFixed(1)} %), ${s.bonus} for the ${s.left.toFixed(0)} min of beam left. Fyr answers below.`; }
    plan();
  }
  model.on("change:result", result);
  result();
}
if (typeof window !== "undefined" && !window.__twinSvgCap) {
  window.__twinSvgCap = true;
  const capSvg = (s) => {
    if (s.dataset.capped || s.getAttribute("preserveAspectRatio") === "none" || s.getAttribute("width")) return;
    const w = parseFloat((s.getAttribute("viewBox") || "").split(/[ ,]+/)[2]);
    const cs = getComputedStyle(s);
    if (!w || cs.maxWidth !== "none" || cs.position === "absolute") return;
    s.dataset.capped = "1";
    s.style.maxWidth = Math.round(1.0 * w) + "px";
    s.style.marginLeft = s.style.marginRight = "auto";
  };
  const scan = (n) => { if (n.nodeType !== 1) return; if (n.matches("svg[viewBox]")) capSvg(n); n.querySelectorAll("svg[viewBox]").forEach(capSvg); };
  const start = () => { scan(document.body); new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true }); };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
}

export default { render };
