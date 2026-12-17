// The radius of the ball of "Measure Σ" (kit.noise_lab, module "How much water, and how sure?" of the meteorite, part
// 3; her request of 2026-12-11: the radius slider inside the visual). Left: the slice around the grain, the ball drawn
// on it; drag its rim (or anywhere: the radius is the distance to the center) to change the radius. Right: Σ measured
// in the ball against its radius, with the band ± σ/√N of the noise (σ from the student's points of matrix, N the
// voxels in the ball): small ball noisy, large ball diluted by the matrix. Model "r" (mm) is kept by Python.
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

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp", "cr", "rb");
  const head = el("div", { class: "cr-top" }, root);
  el("div", { class: "bp-h", text: "The radius of the ball of Measure Σ, at your grain" }, head);
  // the points of matrix (her remark of 2026-12-11: each point added goes on a graph)
  const pN = el("div", { class: "bp-p rb-pts" }, root);
  el("div", { class: "bp-h", text: "Your points of matrix: one voxel each" }, pN);
  const svN = sv("svg", { viewBox: "0 0 1000 170", class: "cr-svg" }, pN);
  function drawPts() {
    svN.innerHTML = "";
    const P = model.get("pts") || [], L = 60, R = 985, T = 14, B = 140;
    const lo = Math.min(0, ...P), hi = Math.max(1.2, ...P) * 1.1;
    const X = (i) => L + (R - L) * (i + 0.5) / Math.max(10, P.length), Y = (v) => B - (B - T) * (v - lo) / (hi - lo);
    for (let v = 0; v <= hi; v += 0.5) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, svN); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, svN); }
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "Σ (cm⁻¹)" }, svN);
    sv("text", { x: (L + R) / 2, y: 164, "text-anchor": "middle", class: "cr-ax", text: "point" }, svN);
    if (!P.length) { sv("text", { x: (L + R) / 2, y: (T + B) / 2, "text-anchor": "middle", class: "bb-l", fill: "var(--w-muted)", text: "Add points of matrix with the cross above: each one appears here." }, svN); return; }
    const m = P.reduce((a, v) => a + v, 0) / P.length;
    const sd = P.length > 1 ? Math.sqrt(P.reduce((a, v) => a + (v - m) ** 2, 0) / (P.length - 1)) : null;
    if (sd != null) {
      sv("rect", { x: L, width: R - L, y: Y(m + sd), height: Y(m - sd) - Y(m + sd), fill: "rgba(242,194,48,.12)" }, svN);
      sv("text", { x: R - 6, y: Y(m + sd) - 4, "text-anchor": "end", class: "bb-l", fill: "var(--w-hl)", text: `± σ = ${sd.toFixed(2)} cm⁻¹` }, svN);
    }
    sv("line", { x1: L, x2: R, y1: Y(m), y2: Y(m), stroke: "var(--w-hl)", "stroke-dasharray": "5 3" }, svN);
    sv("text", { x: R - 6, y: Y(m) + 14, "text-anchor": "end", class: "bb-l", fill: "var(--w-hl)", text: `mean ${m.toFixed(2)}` }, svN);
    P.forEach((v, i) => { sv("circle", { cx: X(i), cy: Y(v), r: 6, fill: "var(--w-matrix-l)", stroke: "var(--w-on-acc)", "stroke-width": 1.5 }, svN); sv("text", { x: X(i), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: i + 1 }, svN); });
  }
  model.on("change:pts", drawPts);
  drawPts();
  const grid = el("div", { class: "rb-grid" }, root);
  const pA = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "A · The ball on the slice" }, pA);
  // the picture with its axes (x across, z the depth, in mm) and its color bar of Σ (her remark of 2026-12-17)
  const fr = el("div", { class: "rb-fr" }, pA);
  const wrap = el("div", { class: "rb-img" }, fr);
  el("img", { src: "data:image/png;base64," + c.png }, wrap);
  const ov = sv("svg", { viewBox: "0 0 100 100", class: "rb-ov" }, wrap);
  {
    const yl = el("div", { class: "rb-axy" }, fr), xl = el("div", { class: "rb-axx" }, fr), cb = el("div", { class: "rb-cb" }, fr);
    const x0 = c.x0 != null ? c.x0 : 0, z0 = c.z0 != null ? c.z0 : 0, h = c.half;
    for (const d of [-h, -h / 2, 0, h / 2, h]) {
      const f = 50 + 50 * d / h;
      el("span", { class: "rb-tkx", style: `left:${f}%`, text: (x0 + d).toFixed(2) }, xl);
      el("span", { class: "rb-tky", style: `top:${100 - f}%`, text: (z0 + d).toFixed(2) }, yl);
    }
    el("span", { class: "rb-axt rb-axt-x", text: "x (mm)" }, xl);
    el("span", { class: "rb-axt rb-axt-y", text: "z, depth (mm)" }, yl);
    const vmax = c.vmax || 2.0, vmin = c.vmin || 0;
    el("div", { class: "rb-cbar" }, cb);
    for (let v = vmin; v <= vmax + 1e-9; v += 0.5) el("span", { class: "rb-tkc", style: `top:${100 * (1 - (v - vmin) / (vmax - vmin))}%`, text: v.toFixed(1) }, cb);
    el("span", { class: "rb-axt rb-axt-c", text: "Σ (cm⁻¹)" }, cb);
  }
  el("div", { class: "st-note", html: "Your grain, in the slice at its height (0.6 mm across). Drag the <b>rim of the ball</b> (yellow) in or out; the small squares are the voxels it holds." }, pA);
  const pB = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "B · What the ball reads" }, pB);
  const svB = sv("svg", { viewBox: "0 0 560 300", class: "cr-svg rb-drag" }, pB);
  el("div", { class: "st-note", html: "Each blue dot: the Σ that <i>Measure Σ</i> gives at your grain with a ball of that radius. A small ball stays inside the grain (high Σ) but holds few voxels: the band of the noise, ± σ/√N, is wide. A large ball holds many voxels (narrow band) but takes in the matrix around the grain: Σ falls toward the dashed line. Click or drag on the curve to choose a radius." }, pB);
  const out = el("div", { class: "wm-eq rb-out" }, root);

  const half = c.half;                              // mm from the center to the edge of the picture
  const P = (mm) => 50 + 50 * mm / half;            // mm → % of the picture
  let r = model.get("r") || 0.06;
  const errOf = (rr) => { const sd = model.get("sd"); if (!sd) return null; const n = 4 / 3 * Math.PI * (rr / c.pixel) ** 3; return sd / Math.sqrt(Math.max(1, n)); };
  const valOf = (rr) => { const R = c.radii, V = c.vals; if (rr <= R[0]) return V[0]; for (let i = 1; i < R.length; i++) if (rr <= R[i]) { const u = (rr - R[i - 1]) / (R[i] - R[i - 1]); return V[i - 1] + u * (V[i] - V[i - 1]); } return V[V.length - 1]; };

  function draw() {
    ov.innerHTML = "";
    sv("circle", { cx: 50, cy: 50, r: 50 * r / half, fill: "rgba(242,194,48,.12)", stroke: "var(--w-hl)", "stroke-width": 1.1 }, ov);
    sv("circle", { cx: 50 + 50 * r / half, cy: 50, r: 1.8, fill: "var(--w-hl)" }, ov);
    // the voxels, to see how many fall in the ball
    const px = 50 * c.pixel / half;
    if (px > 1.2) for (let i = -Math.ceil(r / c.pixel); i <= Math.ceil(r / c.pixel); i++) for (let j = -Math.ceil(r / c.pixel); j <= Math.ceil(r / c.pixel); j++) if ((i * c.pixel) ** 2 + (j * c.pixel) ** 2 <= r * r) sv("rect", { x: 50 + i * px - px / 2, y: 50 + j * px - px / 2, width: px, height: px, fill: "none", stroke: "rgba(242,194,48,.35)", "stroke-width": 0.15 }, ov);
    sv("text", { x: 50, y: 97, "text-anchor": "middle", class: "rb-t", text: `r = ${r.toFixed(3)} mm` }, ov);
    // B
    svB.innerHTML = "";
    const L = 60, R = 545, T = 16, B = 250, r0 = c.radii[0], r1 = c.radii[c.radii.length - 1];
    const errs = c.radii.map(errOf);
    // the axis starts at Σ = 0 (her remark of 2026-12-15): the matrix itself attenuates, well above zero
    const lo = 0, hi = Math.max(...c.vals.map((v, i) => v + (errs[i] || 0))) * 1.08;
    const X = (v) => L + (R - L) * (v - r0) / (r1 - r0), Y = (v) => B - (B - T) * (v - lo) / (hi - lo);
    const step = (hi - lo) > 1.5 ? 0.5 : 0.2;
    for (let v = 0; v <= hi + 1e-9; v += step) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, svB); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, svB); }
    sv("line", { x1: L, x2: R, y1: Y(0), y2: Y(0), stroke: "var(--w-muted)", "stroke-width": 1.4 }, svB);
    let lastX = -1e9;                                // (labels too close to the previous one are left out)
    for (const v of c.radii) { if (X(v) - lastX < 40) continue; lastX = X(v); sv("text", { x: X(v), y: B + 17, "text-anchor": "middle", class: "cr-tk", text: v.toFixed(2) }, svB); }
    sv("text", { x: (L + R) / 2, y: 290, "text-anchor": "middle", class: "cr-ax", text: "radius of the ball (mm)" }, svB);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "Σ in the ball (cm⁻¹)" }, svB);
    sv("line", { x1: L, x2: R, y1: Y(c.matrix), y2: Y(c.matrix), stroke: "var(--w-matrix-l)", "stroke-dasharray": "4 3" }, svB);
    sv("text", { x: R - 4, y: Y(c.matrix) + 16, "text-anchor": "end", class: "bb-l", fill: "var(--w-matrix)", text: `the matrix around, ${c.matrix.toFixed(2)} cm⁻¹: above zero, it attenuates too` }, svB);
    if (errs[0] != null) {
      let up = "", dn = "";
      c.radii.forEach((v, i) => { up += (i ? "L" : "M") + X(v) + " " + Y(c.vals[i] + errs[i]); });
      for (let i = c.radii.length - 1; i >= 0; i--) dn += "L" + X(c.radii[i]) + " " + Y(c.vals[i] - errs[i]);
      sv("path", { d: up + dn + "Z", fill: "rgba(42,159,214,.22)" }, svB);
    }
    let d = ""; c.radii.forEach((v, i) => { d += (i ? "L" : "M") + X(v) + " " + Y(c.vals[i]); });
    sv("path", { d, fill: "none", stroke: "var(--w-blue)", "stroke-width": 2.4 }, svB);
    c.radii.forEach((v, i) => sv("circle", { cx: X(v), cy: Y(c.vals[i]), r: 3.5, fill: "var(--w-blue)" }, svB));
    const v = valOf(r), e = errOf(r);
    sv("line", { x1: X(r), x2: X(r), y1: T, y2: B, stroke: "var(--w-hl)", "stroke-width": 2 }, svB);
    sv("circle", { cx: X(r), cy: Y(v), r: 6, fill: "var(--w-hl)", stroke: "var(--w-on-acc)", "stroke-width": 1.5 }, svB);
    if (e != null) sv("line", { x1: X(r), x2: X(r), y1: Y(v - e), y2: Y(v + e), stroke: "var(--w-hl)", "stroke-width": 5, opacity: 0.6 }, svB);
    sv("text", { x: L + 8, y: T + 14, class: "bb-l", fill: "var(--w-blue2)", text: "small ball: noisy" }, svB);
    sv("text", { x: R - 8, y: T + 14, "text-anchor": "end", class: "bb-l", fill: "var(--w-matrix)", text: "large ball: diluted by the matrix" }, svB);
    svB._X = { L, R, r0, r1 };
    const n = 4 / 3 * Math.PI * (r / c.pixel) ** 3;
    out.innerHTML = `radius <b>${r.toFixed(3)} mm</b> · about <b>${n.toFixed(0)}</b> voxels · Σ = <b>${v.toFixed(2)}</b>` +
      (e != null ? ` ± <b>${e.toFixed(2)}</b> cm⁻¹ (σ/√N, σ = ${model.get("sd").toFixed(2)} from your points)` : " cm⁻¹ · <span class='wm-no'>add at least 2 points of matrix above to see the noise</span>");
  }
  const clampR = (v) => Math.max(c.radii[0], Math.min(c.radii[c.radii.length - 1], Math.round(v * 200) / 200));
  let dragA = false, dragB = false;
  const fromA = (ev) => { const b = ov.getBoundingClientRect(); const x = (ev.clientX - b.left) / b.width * 100 - 50, y = (ev.clientY - b.top) / b.height * 100 - 50; return clampR(Math.hypot(x, y) / 50 * half); };
  const fromB = (ev) => { const b = svB.getBoundingClientRect(), g = svB._X; const x = (ev.clientX - b.left) * 560 / b.width; return clampR(g.r0 + (g.r1 - g.r0) * (x - g.L) / (g.R - g.L)); };
  const done = () => { model.set("r", r); model.save_changes(); };
  ov.addEventListener("pointerdown", (ev) => { dragA = true; ov.setPointerCapture(ev.pointerId); r = fromA(ev); draw(); });
  ov.addEventListener("pointermove", (ev) => { if (dragA) { r = fromA(ev); draw(); } });
  ov.addEventListener("pointerup", () => { if (dragA) { dragA = false; done(); } });
  svB.addEventListener("pointerdown", (ev) => { dragB = true; svB.setPointerCapture(ev.pointerId); r = fromB(ev); draw(); });
  svB.addEventListener("pointermove", (ev) => { if (dragB) { r = fromB(ev); draw(); } });
  svB.addEventListener("pointerup", () => { if (dragB) { dragB = false; done(); } });
  model.on("change:sd", draw);
  draw();
}
// the figures never grow past their drawing (her remark of 2026-12-16: on a large screen, with the frames on
// the whole width, the plots and their text were huge); the frame keeps the width, the figure is centered in it. Once
// per page, whichever widget loads first (the same lines in every odin_*.js with figures).
if (typeof window !== "undefined" && !window.__twinSvgCap) {
  window.__twinSvgCap = true;
  const capSvg = (s) => {
    if (s.dataset.capped || s.getAttribute("preserveAspectRatio") === "none" || s.getAttribute("width")) return;
    const w = parseFloat((s.getAttribute("viewBox") || "").split(/[ ,]+/)[2]);
    const cs = getComputedStyle(s);   // (an overlay on a picture, absolutely placed, keeps the size of the picture: 2026-12-17)
    if (!w || cs.maxWidth !== "none" || cs.position === "absolute") return;
    s.dataset.capped = "1";
    s.style.maxWidth = Math.round(1.0 * w) + "px";   // (1.3 until 2026-12-16: the text still grew too big)
    s.style.marginLeft = s.style.marginRight = "auto";
  };
  const scan = (n) => { if (n.nodeType !== 1) return; if (n.matches("svg[viewBox]")) capSvg(n); n.querySelectorAll("svg[viewBox]").forEach(capSvg); };
  const start = () => { scan(document.body); new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true }); };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
}

export default { render };
