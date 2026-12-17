// What limits your number? (kit.limits_compare, module "How much water, and how sure?" of the meteorite, before Q5;
// her request of 2026-12-17: a bench where the student does things, in place of a Compare button). Each click measures
// the water by mass of the grain again, with the noise of the tomography (± per measurement, from the student's points
// of matrix, × 2 for the voxels linked by the filter and the blur). A slider counts longer (the noise ÷ √time); a
// switch corrects the blur (the value of Q2 instead of the card's). The dots pile up on an axis of water by mass: the
// noise scatters them both ways, the blur moves them all, one way.
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const NS = "http://www.w3.org/2000/svg";
function sv(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const gauss = () => { let u = 0, v = 0; while (!u) u = Math.random(); while (!v) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
const TIMES = [1, 2, 4, 8, 16];

function render({ model, el: root }) {
  root.classList.add("bp", "cr", "lm");
  el("div", { class: "bp-h", text: "What limits your number? Measure again, count longer, correct the blur" }, root);
  const note = el("div", { class: "st-note" }, root);
  const ctlRow = el("div", { class: "lm-ctl" }, root);
  const bOne = el("button", { class: "bp-seg", type: "button", text: "▶ measure again" }, ctlRow);
  const bTen = el("button", { class: "bp-seg", type: "button", text: "▶▶ 10 more" }, ctlRow);
  const tBox = el("label", { class: "lm-t" }, ctlRow);
  el("span", { class: "eb-gt", text: "counting time" }, tBox);
  const tIn = el("input", { type: "range", min: 0, max: TIMES.length - 1, step: 1, value: 0, class: "eb-range" }, tBox);
  const tV = el("span", { class: "eb-dval" }, tBox);
  const sw = el("label", { class: "lm-sw" }, ctlRow);
  const bl = el("input", { type: "checkbox" }, sw); const swT = el("span", { text: "correct the blur" }, sw);
  const bClr = el("button", { class: "bp-seg", type: "button", text: "clear" }, ctlRow);
  const svP = sv("svg", { viewBox: "0 0 700 250", class: "cr-svg lm-svg" }, root);
  const read = el("div", { class: "wm-eq lm-read" }, root);
  let pts = [];                                    // {w, t, corr}
  let lastAsk = 0;
  const refresh = () => { const now = Date.now(); if (now - lastAsk > 2500) { lastAsk = now; model.set("request", { kind: "refresh", at: now }); model.save_changes(); } };
  root.addEventListener("pointerenter", refresh);

  const measure = (n) => {
    const c = model.get("ctx") || {};
    if (!c.ok) { refresh(); return; }
    const T = TIMES[+tIn.value], corr = bl.checked, s = c.nz_real / Math.sqrt(T), mu = corr ? c.w_corr : c.w_card;
    for (let i = 0; i < n; i++) pts.push({ w: mu + s * gauss(), t: T, corr });
    draw();
  };
  bOne.onclick = () => measure(1);
  bTen.onclick = () => measure(10);
  bClr.onclick = () => { pts = []; draw(); };
  tIn.oninput = draw; bl.onchange = draw;

  function draw() {
    const c = model.get("ctx") || {};
    tV.textContent = `× ${TIMES[+tIn.value]}`;
    swT.textContent = bl.checked ? "blur corrected" : "correct the blur";
    note.innerHTML = c.ok ? "" : (c.why || "First your card (part 1) and at least 2 points of matrix on the bench above.");
    svP.innerHTML = "";
    if (!c.ok) { read.innerHTML = ""; return; }
    const hi = Math.max(c.w_corr, c.w_card) + Math.max(2, 4 * c.nz_real), lo = Math.max(0, Math.min(c.w_corr, c.w_card) - Math.max(2, 4 * c.nz_real));
    const L = 50, R = 680, B = 200, T = 30, X = (v) => L + (R - L) * (v - lo) / (hi - lo);
    // axis
    sv("line", { x1: L, x2: R, y1: B, y2: B, stroke: "var(--w-muted)" }, svP);
    const step = hi - lo > 12 ? 2 : 1;
    for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) {
      sv("line", { x1: X(v), x2: X(v), y1: B, y2: B + 5, stroke: "var(--w-muted)" }, svP);
      sv("text", { x: X(v), y: B + 19, "text-anchor": "middle", class: "cr-tk", text: v.toFixed(0) }, svP);
    }
    sv("text", { x: (L + R) / 2, y: B + 40, "text-anchor": "middle", class: "cr-ax", text: "water by mass of your grain (%)" }, svP);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "measurements" }, svP);
    sv("line", { x1: L, x2: L, y1: T - 10, y2: B, stroke: "var(--w-muted)" }, svP);
    // the two references
    const ref = (v, col, txt, up) => {
      sv("line", { x1: X(v), x2: X(v), y1: T - 6, y2: B, stroke: col, "stroke-width": 2, "stroke-dasharray": "6 4" }, svP);
      sv("text", { x: X(v), y: up ? T - 12 : T + 2, "text-anchor": "middle", class: "bb-l", fill: col, text: txt }, svP);
    };
    ref(c.w_card, "var(--w-blue)", `your card, blurred (Q1): ${c.w_card.toFixed(1)} %`, true);
    ref(c.w_corr, "#1E8A4A", `corrected for the blur (Q2): ${c.w_corr.toFixed(1)} %`, false);
    // the dots, piled up in bins of a fifth of a point
    const bins = {};
    for (const p of pts) {
      const k = Math.round(p.w / 0.2), n = (bins[k] = (bins[k] || 0) + 1);
      sv("circle", { cx: X(k * 0.2), cy: B - 6 - (n - 1) * 9, r: 4, fill: p.corr ? "#1E8A4A" : "var(--w-blue)", "fill-opacity": 0.75 }, svP);
    }
    // the readout: the final result of these settings, with its error bar (her request of 2026-12-17)
    if (!pts.length) { read.innerHTML = "Press <b>measure again</b>: each dot is one more measurement of your grain, with the noise of your tomography."; return; }
    const Tn = TIMES[+tIn.value], now = pts.filter((p) => p.t === Tn && p.corr === bl.checked);
    if (!now.length) { read.innerHTML = "No measurement yet with these settings: press <b>measure again</b>."; return; }
    const n = now.length, m = now.reduce((a, p) => a + p.w, 0) / n;
    const s1 = c.nz_real / Math.sqrt(Tn), dm = s1 / Math.sqrt(n);
    const col = bl.checked ? "#1E8A4A" : "var(--w-blue)";
    // the final result drawn: the mean and its error bar, above the dots
    const yF = T + 34;
    sv("line", { x1: X(m - dm), x2: X(m + dm), y1: yF, y2: yF, stroke: "#222", "stroke-width": 2 }, svP);
    for (const v of [m - dm, m + dm]) sv("line", { x1: X(v), x2: X(v), y1: yF - 6, y2: yF + 6, stroke: "#222", "stroke-width": 2 }, svP);
    sv("circle", { cx: X(m), cy: yF, r: 5, fill: col, stroke: "#222" }, svP);
    const right = X(m) < (L + R) / 2;       // (the label on the side with room)
    sv("text", { x: right ? X(m + dm) + 8 : X(m - dm) - 8, y: yF + 4, "text-anchor": right ? "start" : "end", class: "bb-l", fill: "#222", text: `your result: ${m.toFixed(1)} ± ${dm.toFixed(2)} %` }, svP);
    const gap = c.w_corr - m;
    read.innerHTML =
      `<b>Your final result</b> (${n} measurement${n > 1 ? "s" : ""}, counting time × ${Tn}${bl.checked ? ", blur corrected" : ", blur not corrected"}):<br>` +
      `error of one measurement δw₁ = δw / √(time) = ${c.nz_real.toFixed(2)} / √${Tn} = ${s1.toFixed(2)} points ` +
      `(δw = ${c.nz_real.toFixed(2)}: the noise of Q4 × 2, the voxels being linked);<br>` +
      `error of the mean of n measurements = δw₁ / √n = ${s1.toFixed(2)} / √${n} = ${dm.toFixed(2)} points;<br>` +
      `<b>water by mass = ${m.toFixed(1)} ± ${dm.toFixed(2)} %</b>` +
      (bl.checked ? " — the blur corrected: the error bar is the noise only."
                  : ` — but the corrected value is ${c.w_corr.toFixed(1)} %: ${gap.toFixed(1)} points away, ${Math.abs(gap) > 3 * dm ? `<b>${(Math.abs(gap) / dm).toFixed(0)} times your error bar</b>` : "within a few error bars"}.`);
  }
  model.on("change:ctx", draw);
  draw();
}
export default { render };
