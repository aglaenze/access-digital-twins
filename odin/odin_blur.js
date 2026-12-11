// Objection 1 of the referee, the blur (kit.blur_bench, module "How much water, and how sure?" of the meteorite, part
// 2; her request of 2026-12-11: sophisticated visuals that let the student measure what Q2 needs). Two benches:
//   A. with the face of the piece: the profile of the grain across its center, the true grain (a step of width d,
//      height to find) and what the blur b leaves of it (its center keeps the fraction k); the student drags the
//      height of the true grain until its blurred center meets the Σ of his card;
//   B. with the published measurement: Σ of the matrix and of the grain at ICON (Naver et al., no blur) beside ODIN;
//      the student drags the grain of ODIN until it stands to ODIN's matrix as ICON's grain to ICON's matrix (the
//      same ratio: the lines from zero through the two matrix bars and the two grain bars become parallel).
// The values found are kept (model "state": edge, icon); the water by mass is left to Q2.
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
  const st = Object.assign({ edge: null, icon: null }, model.get("state") || {});
  const save = () => { model.set("state", { ...st }); model.save_changes(); };
  root.classList.add("bp", "cr", "bb");
  const head = el("div", { class: "cr-top" }, root);
  el("div", { class: "bp-h", text: "Objection 1 · correct the blur, twice" }, head);
  const grid = el("div", { class: "bb-grid" }, root);

  // ------------------------------------------------------------------------------------ A. the face of the piece
  const pA = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "A · With the face of the piece" }, pA);
  el("div", { class: "st-note", html: `Your blur <b>b = ${c.b.toFixed(0)} µm</b> (${c.b_src}); your grain about <b>d = ${c.d.toFixed(2)} mm</b> across. So its center keeps <b>k = ${c.k.toFixed(2)}</b> of its excess over the matrix. <b>Drag the top of the true grain</b> (the dashed step) until its blurred center meets your card.` }, pA);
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

  // ------------------------------------------------------------------------------------ B. the published measurement
  const pB = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "B · With the published measurement" }, pB);
  el("div", { class: "st-note", html: `Naver <i>et al.</i> measured this piece at ICON (PSI), with voxels of 6 µm: no blur on the grain. Their Σ are for ICON's neutrons, not ODIN's, but the <b>ratio</b> grain / matrix hardly changes. <b>Drag the grain of ODIN</b> until it stands to ODIN's matrix as ICON's grain to ICON's matrix: the two arrows on the ruler of ratios then meet.` }, pB);
  const svB = sv("svg", { viewBox: "0 0 520 300", class: "cr-svg bb-drag" }, pB);
  const rB = el("div", { class: "wm-eq" }, pB);
  let gB = st.icon != null ? st.icon : c.sigma_matrix * 1.5;
  const yMaxB = Math.max(2.4, c.icon_h1 * 1.15, c.ratio_icon * c.sigma_matrix * 1.3);
  function drawB() {
    svB.innerHTML = "";
    const L = 56, R = 505, T = 18, B = 250, Y = (v) => B - (B - T) * v / yMaxB;
    for (let v = 0; v <= yMaxB + 1e-6; v += 0.5) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "#1F2D3B" }, svB); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, svB); }
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "Σ (cm⁻¹)" }, svB);
    const bar = (x, v, col, lab, w = 46) => { sv("rect", { x, y: Y(v), width: w, height: B - Y(v), fill: col, rx: 3 }, svB); sv("text", { x: x + w / 2, y: Y(v) - 6, "text-anchor": "middle", class: "bb-l", fill: "#DCE6EE", text: v.toFixed(2) }, svB); sv("text", { x: x + w / 2, y: B + 16, "text-anchor": "middle", class: "cr-tk", text: lab }, svB); };
    // ICON
    const xi = 90, xo = 330;
    bar(xi, c.icon_matrix, "#9C8F80", "matrix"); bar(xi + 60, c.icon_h1, "#C2410C", "grain");
    bar(xo, c.sigma_matrix, "#9C8F80", "matrix"); bar(xo + 60, gB, "#2A9FD6", "grain");
    sv("text", { x: xi + 53, y: 292, "text-anchor": "middle", class: "cr-ax", text: "ICON (Naver et al.)" }, svB);
    sv("text", { x: xo + 53, y: 292, "text-anchor": "middle", class: "cr-ax", text: "ODIN (your beam)" }, svB);
    // the ratios, as slopes: lines from the foot of each matrix bar through the top of the grain, scaled to the matrix
    const rI = c.icon_h1 / c.icon_matrix, rO = gB / c.sigma_matrix;
    // a ruler of ratios between the two groups
    const rx = 255, RY = (r) => B - (B - T) * r / 6;
    sv("line", { x1: rx, x2: rx, y1: RY(0), y2: RY(6), stroke: "#3A5064" }, svB);
    for (let r = 0; r <= 6; r++) sv("text", { x: rx - 6, y: RY(r) + 4, "text-anchor": "end", class: "cr-tk cr-sm", text: `${r}×` }, svB);
    sv("text", { x: rx, y: T - 4, "text-anchor": "middle", class: "cr-tk cr-sm", text: "grain / matrix" }, svB);
    sv("polygon", { points: `${rx - 1},${RY(rI)} ${rx - 13},${RY(rI) - 6} ${rx - 13},${RY(rI) + 6}`, fill: "#C2410C" }, svB);
    sv("polygon", { points: `${rx + 1},${RY(rO)} ${rx + 13},${RY(rO) - 6} ${rx + 13},${RY(rO) + 6}`, fill: "#2A9FD6" }, svB);
    sv("text", { x: rx - 16, y: RY(rI) + 4, "text-anchor": "end", class: "bb-l", fill: "#E98A5B", text: `${rI.toFixed(2)}×` }, svB);
    sv("text", { x: rx + 16, y: RY(rO) + 4, class: "bb-l", fill: "#7FD0F5", text: `${rO.toFixed(2)}×` }, svB);
    sv("rect", { x: xo + 60, y: Y(gB) - 6, width: 46, height: 12, rx: 4, fill: "#F2C230", opacity: 0.9 }, svB);
    svB._geo = { Y, T, B };
    const hit = Math.abs(rO - rI) / rI < 0.006;
    rB.innerHTML = `ODIN: ${gB.toFixed(2)} / ${c.sigma_matrix.toFixed(2)} = <b>${rO.toFixed(2)}</b> × · ICON: ${c.icon_h1.toFixed(2)} / ${c.icon_matrix.toFixed(2)} = <b>${rI.toFixed(2)}</b> × ` +
      (hit ? `<span class="wm-ok">✓ the same ratio: your grain without blur, in ODIN's beam, is ${gB.toFixed(2)} cm⁻¹</span>` : `<span class="wm-no">${rO < rI ? "higher" : "lower"}</span>`);
    if (hit && st.icon !== +gB.toFixed(3)) { st.icon = +gB.toFixed(3); save(); summary(); }
  }
  let dragB = false;
  const toB = (ev) => { const r = svB.getBoundingClientRect(), y = (ev.clientY - r.top) * 300 / r.height, g = svB._geo; return Math.max(0.05, Math.min(yMaxB, Math.round(500 * yMaxB * (g.B - y) / (g.B - g.T)) / 500)); };
  svB.addEventListener("pointerdown", (ev) => { dragB = true; svB.setPointerCapture(ev.pointerId); gB = toB(ev); drawB(); });
  svB.addEventListener("pointermove", (ev) => { if (dragB) { gB = toB(ev); drawB(); } });
  svB.addEventListener("pointerup", () => { dragB = false; });

  // ------------------------------------------------------------------------------------ the three values side by side
  const sum = el("div", { class: "bb-sum" }, root);
  function summary() {
    sum.innerHTML = "";
    const items = [["Measured", c.sigma, "your card", "#F2C230"], ["Corrected with the face", st.edge, "bench A", "#7FD0F5"], ["Corrected with the published ratio", st.icon, "bench B", "#2A9FD6"]];
    for (const [h, v, r, col] of items) {
      const d = el("div", { class: "bb-c" + (v == null ? " off" : "") }, sum);
      el("div", { class: "cr-k", text: h }, d);
      el("div", { class: "bb-v", html: v == null ? "—" : `Σ = <b style="color:${col}">${v.toFixed(2)}</b> cm⁻¹` }, d);
      el("div", { class: "cr-cxy", text: v == null ? `find it on ${r}` : r }, d);
    }
    const a = st.edge, b = st.icon;
    if (a != null && b != null) el("div", { class: "bb-agree", html: `The two corrections differ by <b>${(100 * Math.abs(a - b) / ((a + b) / 2)).toFixed(0)} %</b>. Each lifts your grain well above the card: the blur had hidden ${(100 * (1 - (c.sigma - c.matrix) / (((a + b) / 2) - c.matrix))).toFixed(0)} % of its excess.` }, sum);
  }
  drawA(); drawB(); summary();
}
export default { render };
