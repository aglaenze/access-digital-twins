// What the benches of the nanoparticle modules share (loki_np_*.js; kit.widget puts this file in front of each bench,
// so that every bench stays one module of anywidget): elements, SVG, a plot frame with titled axes (linear or
// logarithmic), the pointer in the coordinates of a plot, the sphere model in absolute units, a small minimizer.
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
  if (parent) parent.appendChild(e);
  return e;
}
const fmt = (v, n = 3) => (v == null || !isFinite(v)) ? "–" : (Math.abs(v) >= 1e4 || (Math.abs(v) < 1e-3 && v !== 0) ? v.toExponential(n - 1) : (+v.toPrecision(n)).toString());
function supNum(k) { const s = "⁰¹²³⁴⁵⁶⁷⁸⁹"; return (k < 0 ? "⁻" : "") + String(Math.abs(k)).split("").map((d) => s[+d]).join(""); }
function decLabel(k) { return (k >= -3 && k <= 3) ? (+Math.pow(10, k).toPrecision(1)).toString() : "10" + supNum(k); }

// A plot frame in an SVG: o = {W, H, L, R, T, B, x: [x0, x1], y: [y0, y1], logx, logy, xt: title, yt: title,
// xticks, yticks (lists, for linear axes)}. Returns {X, Y, ix, iy, g}: v → px, px → v, the group of the data.
function frame(svg, o) {
  const L = o.L ?? 56, R = (o.W ?? 540) - (o.R ?? 14), T = o.T ?? 12, B = (o.H ?? 300) - (o.B ?? 44);
  const tx = (v) => o.logx ? Math.log10(v) : v, ty = (v) => o.logy ? Math.log10(v) : v;
  const [a0, a1] = o.x.map(tx), [b0, b1] = o.y.map(ty);
  const X = (v) => L + (R - L) * (tx(v) - a0) / (a1 - a0), Y = (v) => B - (B - T) * (ty(v) - b0) / (b1 - b0);
  const ix = (px) => { const u = a0 + (a1 - a0) * (px - L) / (R - L); return o.logx ? Math.pow(10, u) : u; };
  const iy = (py) => { const u = b0 + (b1 - b0) * (B - py) / (B - T); return o.logy ? Math.pow(10, u) : u; };
  const ax = sv("g", {}, svg);
  sv("rect", { x: L, y: T, width: R - L, height: B - T, fill: "var(--w-plot, var(--w-field))", stroke: "var(--w-line)" }, ax);
  const tick = (v, horiz, label, major = true) => {
    if (horiz) {
      const x = X(v); if (x < L - 0.5 || x > R + 0.5) return;
      if (major) sv("line", { x1: x, x2: x, y1: T, y2: B, stroke: "var(--w-grid)" }, ax);
      sv("line", { x1: x, x2: x, y1: B, y2: B + (major ? 5 : 3), stroke: "var(--w-muted)" }, ax);
      if (label != null) sv("text", { x, y: B + 17, "text-anchor": "middle", class: "stl-tk", text: label }, ax);
    } else {
      const y = Y(v); if (y < T - 0.5 || y > B + 0.5) return;
      if (major) sv("line", { x1: L, x2: R, y1: y, y2: y, stroke: "var(--w-grid)" }, ax);
      sv("line", { x1: L - (major ? 5 : 3), x2: L, y1: y, y2: y, stroke: "var(--w-muted)" }, ax);
      if (label != null) sv("text", { x: L - 8, y: y + 4, "text-anchor": "end", class: "stl-tk", text: label }, ax);
    }
  };
  const ticks = (horiz, lim, log, list, lab) => {
    if (log) {
      const k0 = Math.floor(Math.log10(Math.min(...lim))), k1 = Math.ceil(Math.log10(Math.max(...lim)));
      for (let k = k0; k <= k1; k++) {
        tick(Math.pow(10, k), horiz, decLabel(k));
        for (let m = 2; m < 10; m++) tick(m * Math.pow(10, k), horiz, (k1 - k0 <= 1 && (m === 2 || m === 5)) ? (+(m * Math.pow(10, k)).toPrecision(1)).toString() : null, false);
      }
    } else (list || []).forEach((v) => tick(v, horiz, lab ? lab(v) : fmt(v, 3)));
  };
  ticks(true, o.x, o.logx, o.xticks, o.xlab);
  ticks(false, o.y, o.logy, o.yticks, o.ylab);
  if (o.xt) sv("text", { x: (L + R) / 2, y: B + 36, "text-anchor": "middle", class: "stl-ax", text: o.xt }, ax);
  if (o.yt) sv("text", { x: 13, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 13 ${(T + B) / 2})`, text: o.yt }, ax);
  const clip = "c" + Math.random().toString(36).slice(2, 9);
  const defs = sv("defs", {}, svg);
  const cp = sv("clipPath", { id: clip }, defs);
  sv("rect", { x: L, y: T, width: R - L, height: B - T }, cp);
  const g = sv("g", { "clip-path": `url(#${clip})` }, svg);
  return { X, Y, ix, iy, g, L, R, T, B };
}
function svgXY(svg, ev) {                      // the pointer in the coordinates of the viewBox
  const p = svg.createSVGPoint(); p.x = ev.clientX; p.y = ev.clientY;
  const m = svg.getScreenCTM(); if (!m) return { x: 0, y: 0 };
  const r = p.matrixTransform(m.inverse()); return { x: r.x, y: r.y };
}
// points with error bars; opts {color, r, below (y of the marks of values ≤ 0 on a log axis)}
function points(f, xs, ys, es, o = {}) {
  const c = o.color || "var(--w-blue)", r = o.r ?? 2.6;
  for (let i = 0; i < xs.length; i++) {
    const x = f.X(xs[i]);
    if (!(ys[i] > 0) && o.logy) { if (o.below != null) sv("path", { d: `M${x - 3} ${o.below - 5} L${x + 3} ${o.below - 5} L${x} ${o.below}z`, fill: "var(--w-red)", opacity: 0.8 }, f.g); continue; }
    const y = f.Y(ys[i]);
    if (es) {
      const lo = o.logy ? Math.max(ys[i] - es[i], ys[i] * 0.05) : ys[i] - es[i];
      sv("line", { x1: x, x2: x, y1: f.Y(lo), y2: f.Y(ys[i] + es[i]), stroke: c, "stroke-width": 0.8, opacity: 0.6 }, f.g);
    }
    sv("circle", { cx: x, cy: y, r, fill: c, opacity: o.op ?? 0.9 }, f.g);
  }
}
function curve(f, xs, ys, o = {}) {
  let d = "";
  for (let i = 0; i < xs.length; i++) { if (!(isFinite(ys[i])) || (o.logy && !(ys[i] > 0))) { continue; } d += (d ? " L" : "M") + f.X(xs[i]).toFixed(1) + " " + f.Y(ys[i]).toFixed(1); }
  return sv("path", { d, fill: "none", stroke: o.color || "var(--w-red)", "stroke-width": o.w ?? 2, "stroke-dasharray": o.dash || "", opacity: o.op ?? 1 }, f.g);
}

// The form factor of a full sphere, P(x) = [3 (sin x − x cos x) / x³]², and the intensity of spheres in absolute units:
// I(Q) = φ Δρ² ⟨V² P⟩ / ⟨V⟩ × 10⁸ cm⁻¹ (Δρ in Å⁻², V in Å³; φ the volume fraction) + background; spread: the relative
// width of a Gaussian distribution of the radius; smear: the resolution, a Gaussian in Q of width smear × Q.
function Psphere(x) { if (x < 1e-3) return 1 - x * x / 5; const v = 3 * (Math.sin(x) - x * Math.cos(x)) / (x * x * x); return v * v; }
function sphereI(q, p, drho) {
  const R = p.R, sp = p.spread || 0, sm = p.smear || 0;
  const rs = [], ws = [];
  if (sp > 0.002) { for (let k = -7; k <= 7; k++) { const r = R * (1 + sp * k * 2.5 / 7); if (r > 1) { rs.push(r); ws.push(Math.exp(-0.5 * Math.pow(k * 2.5 / 7, 2))); } } } else { rs.push(R); ws.push(1); }
  let nv = 0; for (let i = 0; i < rs.length; i++) nv += ws[i] * Math.pow(rs[i], 3);
  const one = (qq) => { let s = 0; for (let i = 0; i < rs.length; i++) { const V = Math.pow(rs[i], 3); s += ws[i] * V * V * Psphere(qq * rs[i]); } return s / nv; };
  let v;
  if (sm > 0.002) { v = 0; let wsum = 0; for (let k = -4; k <= 4; k++) { const w = Math.exp(-0.5 * Math.pow(k * 0.6, 2)); v += w * one(q * (1 + sm * k * 0.6)); wsum += w; } v /= wsum; } else v = one(q);
  return p.phi * drho * drho * (4 / 3) * Math.PI * v * 1e8 + (p.B || 0);
}
// Nelder-Mead on a function of a vector (a few parameters): returns the best vector
function minimize(fn, x0, step, iters = 400) {
  const n = x0.length; let s = [x0.slice()];
  for (let i = 0; i < n; i++) { const x = x0.slice(); x[i] += step[i]; s.push(x); }
  let fv = s.map(fn);
  for (let it = 0; it < iters; it++) {
    const o = fv.map((v, i) => i).sort((a, b) => fv[a] - fv[b]); s = o.map((i) => s[i]); fv = o.map((i) => fv[i]);
    const c = new Array(n).fill(0); for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) c[j] += s[i][j] / n;
    const at = (t) => c.map((cj, j) => cj + t * (s[n][j] - cj));
    const xr = at(-1), fr = fn(xr);
    if (fr < fv[0]) { const xe = at(-2), fe = fn(xe); if (fe < fr) { s[n] = xe; fv[n] = fe; } else { s[n] = xr; fv[n] = fr; } }
    else if (fr < fv[n - 1]) { s[n] = xr; fv[n] = fr; }
    else { const xc = at(0.5), fc = fn(xc); if (fc < fv[n]) { s[n] = xc; fv[n] = fc; } else { for (let i = 1; i <= n; i++) { s[i] = s[i].map((v, j) => s[0][j] + 0.5 * (v - s[0][j])); fv[i] = fn(s[i]); } } }
  }
  const b = fv.indexOf(Math.min(...fv)); return s[b];
}
function steps(parent, names) {                // the steps of a bench, as chips: set(k) marks step k as current
  const box = el("div", { class: "np-steps" }, parent);
  const chips = names.map((n, i) => el("span", { class: "np-step", text: `${i + 1}. ${n}` }, box));
  return (k) => chips.forEach((c, i) => { c.className = "np-step" + (i < k ? " done" : i === k ? " on" : ""); });
}
// the figures never grow past their drawing (the same lines as the odin_*.js benches: once per page)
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
