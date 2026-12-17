// The fit bench of the steel modules (experiments/steel_strain, module 4, kit.fit_bench): the student's own edges in
// the middle of the specimen (ctx.ref: without load, ctx.load: loaded; lam, T, dT and the fit p, lam_edge, dlam from
// odin_strain.edge). First by eye: two markers dragged onto the middle of each edge; then the fit, with the error of
// each position, and the strain on a ruler around zero. state: eye0, eye1 (λ by eye), fitted.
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
function erfc(x) {
  const z = Math.abs(x), t = 1 / (1 + 0.3275911 * z);
  const y = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * Math.exp(-z * z);
  return x >= 0 ? y : 2 - y;
}
const edge = (l, p) => p[2] + p[3] * (l - p[0]) + 0.5 * p[4] * erfc(-(l - p[0]) / (Math.SQRT2 * p[1]));

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ eye0: 4.06, eye1: 4.27, fitted: false, zoom: false }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Your edges in the middle · by eye, then fitted" }, root);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", html: `A · The transmission around the (111) edge, your ${c.n.reference} + ${c.n.loaded} counts` }, pA);
  const g = sv("svg", { viewBox: "0 0 560 310", class: "stl-svg", style: "max-width:560px;touch-action:none" }, pA);
  const row = el("div", { class: "stl-row" }, pA);
  const zoom = el("button", { class: "stl-seg", text: "Zoom on the edges" }, row);
  const fit = el("button", { class: "stl-go", text: "Fit both edges" }, row);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The strain" }, pB);
  const tbl = el("div", {}, pB);
  const gR = sv("svg", { viewBox: "0 0 300 120", class: "stl-svg", style: "max-width:300px" }, pB);
  const say = el("div", { class: "stl-fb" }, pB);

  const L = 52, R = 548, T = 14, B = 258;
  let x0 = 3.95, x1 = 4.40, y0, y1;
  const all = c.ref.T.concat(c.load.T);
  const X = (l) => L + (R - L) * (l - x0) / (x1 - x0), Y = (t) => B - (B - T) * (t - y0) / (y1 - y0);
  const lamOf = (px) => x0 + (x1 - x0) * (px - L) / (R - L);
  let drag = null;

  function drawA() {
    if (st.zoom) { x0 = 4.10; x1 = 4.23; } else { x0 = 3.95; x1 = 4.40; }
    const inside = (l) => l >= x0 && l <= x1;
    const vs = [];
    c.ref.lam.forEach((l, i) => { if (inside(l)) vs.push(c.ref.T[i], c.load.T[i]); });
    y0 = Math.floor((Math.min(...vs) - 0.01) * 50) / 50; y1 = Math.ceil((Math.max(...vs) + 0.01) * 50) / 50;
    g.innerHTML = "";
    for (let v = y0; v <= y1 + 1e-9; v += (y1 - y0 > 0.12 ? 0.04 : 0.02)) {
      sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, g);
      sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: v.toFixed(2) }, g);
    }
    const stp = st.zoom ? 0.02 : 0.1;
    for (let l = Math.ceil(x0 / stp) * stp; l <= x1 + 1e-9; l += stp) sv("text", { x: X(l), y: B + 16, "text-anchor": "middle", class: "stl-tk", text: l.toFixed(st.zoom ? 2 : 1) }, g);
    sv("text", { x: (L + R) / 2, y: B + 38, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, g);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "transmission T" }, g);
    for (const [d, col, dx] of [[c.ref, "var(--w-muted)", -1.5], [c.load, "var(--w-red)", 1.5]]) {
      d.lam.forEach((l, i) => {
        if (!inside(l)) return;
        sv("line", { x1: X(l) + dx, x2: X(l) + dx, y1: Y(d.T[i] - d.dT[i]), y2: Y(d.T[i] + d.dT[i]), stroke: col, opacity: 0.5 }, g);
        sv("circle", { cx: X(l) + dx, cy: Y(d.T[i]), r: 2.4, fill: col }, g);
      });
    }
    if (st.fitted) {
      for (const [d, col] of [[c.ref, "var(--w-muted)"], [c.load, "var(--w-red)"]]) {
        let p = "";
        for (let l = x0; l <= x1; l += (x1 - x0) / 400) p += (p ? " L" : "M") + `${X(l).toFixed(1)} ${Y(edge(l, d.p)).toFixed(1)}`;
        sv("path", { d: p, fill: "none", stroke: col, "stroke-width": 2 }, g);
        sv("rect", { x: X(d.lam_edge - d.dlam), y: T, width: Math.max(1, X(d.lam_edge + d.dlam) - X(d.lam_edge - d.dlam)), height: B - T, fill: col, opacity: 0.13 }, g);
        sv("line", { x1: X(d.lam_edge), x2: X(d.lam_edge), y1: T, y2: B, stroke: col, "stroke-width": 1, "stroke-dasharray": "2 2" }, g);
      }
    }
    // the markers by eye
    for (const [k, col, lab] of [["eye0", "var(--w-text2)", "0 kN"], ["eye1", "var(--w-orange)", `${c.F} kN`]]) {
      const x = X(st[k]);
      if (x < L || x > R) continue;
      sv("line", { x1: x, x2: x, y1: T, y2: B, stroke: col, "stroke-width": 2.5 }, g);
      const h = sv("g", { style: "cursor:ew-resize", "data-k": k }, g);
      sv("rect", { x: x - 30, y: k === "eye0" ? T + 2 : T + 26, width: 60, height: 20, rx: 6, fill: col }, h);
      sv("text", { x, y: (k === "eye0" ? T + 2 : T + 26) + 14, "text-anchor": "middle", class: "stl-t", fill: "var(--w-card)", text: lab }, h);
    }
  }

  function drawB() {
    const e0 = (st.eye1 - st.eye0) / st.eye0;
    let h = `<table class="stl-tbl"><tr><th></th><th>by eye</th><th>fitted</th></tr>` +
      `<tr><td>λ<sub>0</sub>, 0 kN</td><td class="n">${st.eye0.toFixed(3)} Å</td><td class="n">${st.fitted ? `${c.ref.lam_edge.toFixed(4)} ± ${c.ref.dlam.toFixed(4)}` : "?"}</td></tr>` +
      `<tr><td>λ, ${c.F} kN</td><td class="n">${st.eye1.toFixed(3)} Å</td><td class="n">${st.fitted ? `${c.load.lam_edge.toFixed(4)} ± ${c.load.dlam.toFixed(4)}` : "?"}</td></tr>` +
      `<tr><td>ε = (λ − λ<sub>0</sub>) / λ<sub>0</sub></td><td class="n">${(e0 * 1e3).toFixed(2)} × 10⁻³</td><td class="n">${st.fitted ? "your turn: Q2, Q3" : "?"}</td></tr></table>`;
    tbl.innerHTML = h;
    gR.innerHTML = "";
    const lo = -3, hi = 3, XL = 20, XR = 280, xr = (v) => XL + (XR - XL) * (v - lo) / (hi - lo);
    sv("line", { x1: XL, x2: XR, y1: 70, y2: 70, stroke: "var(--w-line2)", "stroke-width": 2 }, gR);
    for (let v = lo; v <= hi; v++) {
      sv("line", { x1: xr(v), x2: xr(v), y1: 66, y2: 74, stroke: "var(--w-muted)" }, gR);
      sv("text", { x: xr(v), y: 90, "text-anchor": "middle", class: "stl-tk", text: v }, gR);
    }
    sv("text", { x: 150, y: 110, "text-anchor": "middle", class: "stl-tk", text: "ε (× 10⁻³)" }, gR);
    sv("line", { x1: xr(0), x2: xr(0), y1: 40, y2: 78, stroke: "var(--w-text2)", "stroke-width": 1.5 }, gR);
    sv("text", { x: xr(0), y: 34, "text-anchor": "middle", class: "stl-tk", text: "no strain" }, gR);
    const ce = Math.max(lo, Math.min(hi, e0 * 1e3));
    sv("path", { d: `M${xr(ce)} 64 l-6 -10 l12 0 Z`, fill: "var(--w-orange)" }, gR);
    sv("text", { x: xr(ce), y: 50, "text-anchor": "middle", class: "stl-tk", fill: "var(--w-orange)", text: "by eye" }, gR);
    if (st.fitted) {
      const a = c.e * 1e3, d = c.de * 1e3;
      sv("rect", { x: xr(Math.max(lo, a - d)), y: 64, width: xr(Math.min(hi, a + d)) - xr(Math.max(lo, a - d)), height: 12, fill: "var(--w-red)", opacity: 0.3 }, gR);
      sv("circle", { cx: xr(a), cy: 70, r: 5, fill: "var(--w-red)" }, gR);
      sv("text", { x: xr(a), y: 20, "text-anchor": "middle", class: "stl-tk", fill: "var(--w-red)", text: "fit ± its error" }, gR);
    }
  }

  function draw() {
    drawA(); drawB();
    zoom.classList.toggle("on", st.zoom);
    if (!st.fitted) {
      todo.innerHTML = "<b>By eye first.</b> Drag the <b>0 kN</b> marker onto the middle of the gray edge, and the <b>" + c.F + " kN</b> marker onto the middle of the red one (the middle of the jump, halfway up). <b>Zoom</b> to place them better. Then <b>fit</b>.";
      say.innerHTML = "";
    } else {
      todo.innerHTML = "The fit moves a smoothed step (the model of an edge) until it passes closest to all the points, weighted by their error bars: it gives each position with its error (the shaded bands).";
      const n = Math.abs(c.e) / c.de;
      say.className = "stl-fb";
      say.innerHTML = `Your fitted strain is <b>${n.toFixed(1)} errors</b> away from zero. Your eye: ${(((st.eye1 - st.eye0) / st.eye0 - c.e) * 1e3).toFixed(2)} × 10⁻³ from the fit.`;
    }
  }
  g.addEventListener("pointerdown", (ev) => {
    const t = ev.target.closest("[data-k]");
    const r = g.getBoundingClientRect(), px = (ev.clientX - r.left) * 560 / r.width;
    if (t) drag = t.getAttribute("data-k");
    else drag = Math.abs(px - X(st.eye0)) < Math.abs(px - X(st.eye1)) ? "eye0" : "eye1";
    g.setPointerCapture(ev.pointerId);
    move(ev);
  });
  function move(ev) {
    if (!drag) return;
    const r = g.getBoundingClientRect(), px = (ev.clientX - r.left) * 560 / r.width;
    st[drag] = Math.round(Math.min(x1, Math.max(x0, lamOf(px))) * 1000) / 1000;
    draw();
  }
  g.addEventListener("pointermove", move);
  g.addEventListener("pointerup", () => { if (drag) { drag = null; save(); } });
  zoom.onclick = () => { st.zoom = !st.zoom; save(); draw(); };
  fit.onclick = () => { st.fitted = true; save(); draw(); };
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
