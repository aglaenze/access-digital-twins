// Objection 1 of the referee, the blur, and Naver et al. like with like (kit.blur_bench, module "How much water, and
// how sure?" of the meteorite, part 2; her decision of 2026-12-11: the ratio published at ICON does not correct the
// blur, its beam is not ODIN's; compare instead what is comparable). Two panels:
//   A. the correction with the face of the piece: the profile of the grain across its center, the true grain (a step
//      of width d, height to find) and what the blur b leaves of it (its center keeps the fraction k); the student
//      drags the height of the true grain until its blurred center meets the Σ of his card;
//   B. Naver et al. at the same wavelength: Σ(λ) of the matrix (NCrystal), the published value at 25 meV (1.8 Å), the
//      student's own values in each slice of his color images (module 4), and the average over ODIN's spectrum (his
//      slabs, module 2): equal at 1.8 Å, different on average; so a ratio published at 1.8 Å is not the ratio in
//      ODIN's beam.
// The value found is kept (model "state": edge); the water by mass is left to Q2.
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
function erf(x) {                                  // Abramowitz-Stegun 7.1.26
  const s = Math.sign(x); x = Math.abs(x);
  const t = 1 / (1 + 0.3275911 * x);
  return s * (1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x));
}

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ edge: null }, model.get("state") || {});
  const save = () => { model.set("state", { ...st }); model.save_changes(); };
  root.classList.add("bp", "cr", "bb");
  const head = el("div", { class: "cr-top" }, root);
  el("div", { class: "bp-h", text: "Objection 1 · correct the blur, then compare with Naver et al." }, head);
  const grid = el("div", { class: "bb-grid" }, root);

  // ------------------------------------------------------------------------------------ A. the face of the piece
  const pA = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "A · Correct the blur with the face of the piece" }, pA);
  el("div", { class: "bb-steps", html: `<div><i>1</i>Your blur: <b>b = ${c.b.toFixed(0)} µm</b> (${c.b_src}).</div><div><i>2</i>Your grain, about <b>d = ${c.d.toFixed(2)} mm</b> across, is barely wider: its center keeps only <b>k = ${c.k.toFixed(2)}</b> of its excess over the matrix (the rest is spread around it).</div><div><i>3</i><b>Drag the top of the true grain</b> (dashed) until, blurred (solid), its center falls on your card (yellow).</div>` }, pA);
  const svA = sv("svg", { viewBox: "0 0 520 300", class: "cr-svg bb-drag" }, pA);
  const rA = el("div", { class: "wm-eq" }, pA);
  // the blurred profile: a step of width d convolved with a Gaussian whose σ makes the center keep k
  const sig = (() => { let lo = 1e-4, hi = 2; for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; (erf(c.d / (2 * Math.SQRT2 * m)) > c.k ? lo = m : hi = m); } return (lo + hi) / 2; })();
  const prof = (x) => 0.5 * (erf((x + c.d / 2) / (Math.SQRT2 * sig)) - erf((x - c.d / 2) / (Math.SQRT2 * sig)));
  const mA = c.matrix, top0 = st.edge != null ? st.edge : c.sigma;
  let tA = top0;
  const yMaxA = Math.max(c.sigma + 1.6 * (c.sigma - mA) / c.k, 2.5);
  function drawA() {
    svA.innerHTML = "";
    const L = 56, R = 505, T = 18, B = 250, xr = Math.max(0.45, 2.2 * c.d);
    const X = (x) => L + (R - L) * (x + xr) / (2 * xr), Y = (v) => B - (B - T) * v / yMaxA;
    for (let v = 0; v <= yMaxA + 1e-6; v += 0.5) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "#1F2D3B" }, svA); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, svA); }
    for (const x of [-0.4, -0.2, 0, 0.2, 0.4]) if (Math.abs(x) <= xr) sv("text", { x: X(x), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: x.toFixed(1) }, svA);
    sv("text", { x: (L + R) / 2, y: 292, "text-anchor": "middle", class: "cr-ax", text: "across the grain (mm)" }, svA);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "Σ (cm⁻¹)" }, svA);
    // the matrix
    sv("line", { x1: L, x2: R, y1: Y(mA), y2: Y(mA), stroke: "#9C8F80", "stroke-dasharray": "4 3" }, svA);
    sv("text", { x: R - 4, y: Y(mA) + 14, "text-anchor": "end", class: "bb-l", fill: "#C9BBA8", text: `matrix ${mA.toFixed(2)}` }, svA);
    // the true grain (step), the blurred one
    sv("path", { d: `M${L} ${Y(mA)} L${X(-c.d / 2)} ${Y(mA)} L${X(-c.d / 2)} ${Y(tA)} L${X(c.d / 2)} ${Y(tA)} L${X(c.d / 2)} ${Y(mA)} L${R} ${Y(mA)}`, fill: "rgba(127,208,245,.12)", stroke: "#7FD0F5", "stroke-width": 2, "stroke-dasharray": "6 4" }, svA);
    let d = ""; for (let i = 0; i <= 200; i++) { const x = -xr + 2 * xr * i / 200; d += (i ? "L" : "M") + X(x).toFixed(1) + " " + Y(mA + (tA - mA) * prof(x)).toFixed(1); }
    sv("path", { d, fill: "none", stroke: "#2A9FD6", "stroke-width": 2.6 }, svA);
    // the card
    sv("line", { x1: X(-xr * 0.55), x2: X(xr * 0.55), y1: Y(c.sigma), y2: Y(c.sigma), stroke: "#F2C230", "stroke-width": 2.5 }, svA);
    sv("text", { x: X(xr * 0.57), y: Y(c.sigma) + 4, class: "bb-l", fill: "#F2C230", text: `your card ${c.sigma.toFixed(2)}` }, svA);
    const cen = mA + (tA - mA) * prof(0);
    sv("circle", { cx: X(0), cy: Y(cen), r: 5, fill: "#2A9FD6", stroke: "#0E1620", "stroke-width": 1.5 }, svA);
    // the handle
    sv("rect", { x: X(-c.d / 2), y: Y(tA) - 6, width: X(c.d / 2) - X(-c.d / 2), height: 12, rx: 4, fill: "#F2C230", opacity: 0.9 }, svA);
    sv("text", { x: X(0), y: Y(tA) - 10, "text-anchor": "middle", class: "bb-l", fill: "#7FD0F5", text: `true grain ${tA.toFixed(2)}` }, svA);
    svA._geo = { Y, T, B };
    const hit = Math.abs(cen - c.sigma) < 0.012;
    rA.innerHTML = `blurred center = ${mA.toFixed(2)} + <b>${c.k.toFixed(2)}</b> × (${tA.toFixed(2)} − ${mA.toFixed(2)}) = <b>${cen.toFixed(2)}</b> cm⁻¹ ` +
      (hit ? `<span class="wm-ok">✓ meets your card: the true grain is ${tA.toFixed(2)} cm⁻¹</span>` : `<span class="wm-no">${cen < c.sigma ? "higher" : "lower"}</span>`);
    if (hit && st.edge !== +tA.toFixed(3)) { st.edge = +tA.toFixed(3); save(); summary(); }
  }
  let dragA = false;
  const toA = (ev) => { const r = svA.getBoundingClientRect(), y = (ev.clientY - r.top) * 300 / r.height, g = svA._geo; return Math.max(mA, Math.min(yMaxA, Math.round(200 * yMaxA * (g.B - y) / (g.B - g.T)) / 200)); };
  svA.addEventListener("pointerdown", (ev) => { dragA = true; svA.setPointerCapture(ev.pointerId); tA = toA(ev); drawA(); });
  svA.addEventListener("pointermove", (ev) => { if (dragA) { tA = toA(ev); drawA(); } });
  svA.addEventListener("pointerup", () => { dragA = false; });

  // ------------------------------------------------------------------------------------ B. Naver et al., like with like
  const pB = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "B · Naver et al., at the same wavelength" }, pB);
  el("div", { class: "st-note", html: `Naver <i>et al.</i> give Σ at <b>25 meV, 1.8 Å</b>. ODIN's camera sees many wavelengths at once (mean ${c.lam_mean.toFixed(1)} Å), and Σ grows with λ: compare only values taken at the <b>same</b> wavelength.` }, pB);
  const svB = sv("svg", { viewBox: "0 0 520 300", class: "cr-svg" }, pB);
  const rB = el("div", { class: "wm-eq" }, pB);
  function drawB() {
    svB.innerHTML = "";
    const L = 56, R = 505, T = 18, B = 250, x0 = 1, x1 = 8, y0 = 0.3, y1 = 0.8;
    const X = (x) => L + (R - L) * (x - x0) / (x1 - x0), Y = (v) => B - (B - T) * (v - y0) / (y1 - y0);
    for (let v = 0.3; v <= 0.8 + 1e-6; v += 0.1) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "#1F2D3B" }, svB); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, svB); }
    for (let x = 1; x <= 8; x++) sv("text", { x: X(x), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: x }, svB);
    sv("text", { x: (L + R) / 2, y: 292, "text-anchor": "middle", class: "cr-ax", text: "wavelength λ (Å)" }, svB);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "Σ of the matrix (cm⁻¹)" }, svB);
    // the matrix, computed (NCrystal)
    sv("path", { d: c.lam.map((l, i) => `${i ? "L" : "M"}${X(l).toFixed(1)},${Y(c.sig_matrix[i]).toFixed(1)}`).join(""), fill: "none", stroke: "#9C8F80", "stroke-width": 2 }, svB);
    sv("text", { x: X(7.9), y: Y(c.sig_matrix[c.sig_matrix.length - 1]) - 8, "text-anchor": "end", class: "bb-l", fill: "#C9BBA8", text: "the matrix (NCrystal)" }, svB);
    // the average over ODIN's spectrum (the slabs of module 2)
    sv("line", { x1: X(1), x2: X(8), y1: Y(c.sigma_matrix), y2: Y(c.sigma_matrix), stroke: "#2A9FD6", "stroke-dasharray": "6 4" }, svB);
    sv("text", { x: X(7.9), y: Y(c.sigma_matrix) + 16, "text-anchor": "end", class: "bb-l", fill: "#7FD0F5", text: `averaged over ODIN's beam: ${c.sigma_matrix.toFixed(2)} (your slabs)` }, svB);
    // the student's color images
    if (c.measured) for (const [l, v] of c.measured) sv("circle", { cx: X(l), cy: Y(v), r: 5, fill: "#F2C230", stroke: "#0E1620", "stroke-width": 1.5 }, svB);
    // Naver et al.
    const xn = X(1.8), yn = Y(c.icon_matrix);
    sv("polygon", { points: `${xn},${yn - 9} ${xn + 9},${yn} ${xn},${yn + 9} ${xn - 9},${yn}`, fill: "none", stroke: "#E8590C", "stroke-width": 2.5 }, svB);
    sv("text", { x: xn + 12, y: yn + 18, class: "bb-l", fill: "#F08C5A", text: `Naver et al.: ${c.icon_matrix.toFixed(2)} at 1.8 Å` }, svB);
    const m18 = c.measured ? c.measured.reduce((b, p) => (Math.abs(p[0] - 1.8) < Math.abs(b[0] - 1.8) ? p : b)) : null;
    rB.innerHTML = (m18 ? `<span style="color:#F2C230">●</span> Your color images (${c.module_color}): <b>${m18[1].toFixed(3)}</b> cm⁻¹ at ${m18[0].toFixed(2)} Å, against <b>${c.icon_matrix.toFixed(2)}</b> for Naver <i>et al.</i> at 1.8 Å. ` :
      `<i>Take the two color images of ${c.module_color} and your own points appear here (yellow).</i> `) +
      `The same rock gives ${c.sigma_matrix.toFixed(2)} averaged over ODIN's beam. And the hydrogen grain changes with λ differently from the matrix: its ratio to the matrix is <b>${c.ratio_18.toFixed(2)}</b> at 1.8 Å but <b>${c.ratio_odin.toFixed(2)}</b> in ODIN's beam (NCrystal).`;
  }

  // ------------------------------------------------------------------------------------ the values side by side
  const sum = el("div", { class: "bb-sum" }, root);
  function summary() {
    sum.innerHTML = "";
    const items = [["Measured", c.sigma, "your card", "#F2C230"], ["Corrected for the blur", st.edge, "panel A", "#7FD0F5"]];
    for (const [h, v, r, col] of items) {
      const d = el("div", { class: "bb-c" + (v == null ? " off" : "") }, sum);
      el("div", { class: "cr-k", text: h }, d);
      el("div", { class: "bb-v", html: v == null ? "—" : `Σ = <b style="color:${col}">${v.toFixed(2)}</b> cm⁻¹` }, d);
      el("div", { class: "cr-cxy", text: v == null ? `find it on ${r}` : r }, d);
    }
    if (st.edge != null) el("div", { class: "bb-agree", html: `The blur had hidden <b>${(100 * (1 - (c.sigma - c.matrix) / (st.edge - c.matrix))).toFixed(0)} %</b> of the excess of your grain. Ratio to the matrix, corrected: <b>${(st.edge / c.matrix).toFixed(2)}</b>, in ODIN's beam.` }, sum);
  }
  drawA(); drawB(); summary();
}
export default { render };
