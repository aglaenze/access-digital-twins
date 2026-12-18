// The matrix bench of the magnet modules (experiments/magnet_field, module 3, kit.matrix_bench): the student's own
// polarization matrix (kit.analysis: 18 images, 4 × 4 pixels added, divided by the P0 measured). A · the nine maps
// P_ij(x, y) at the wavelength of the slider (rows: spin in along i; columns: analyzer along j), colors from −1 to 1;
// a click chooses a point. B · the nine elements at that point against the wavelength (3 × 3 pixels averaged).
// Model "state": lam (index), pt [x, y] in mm.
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
function b64(s, T) { const b = Uint8Array.from(atob(s), (ch) => ch.charCodeAt(0)); return new T(b.buffer); }
// diverging colors (blue −1, white 0, red +1)
function rdbu(v) {
  const t = Math.max(-1, Math.min(1, v));
  const a = [33, 102, 172], w = [247, 247, 247], r = [178, 24, 43];
  const f = Math.abs(t), to = t < 0 ? a : r;
  return w.map((x, k) => Math.round(x + (to[k] - x) * f));
}
const AX = ["x", "y", "z"];
const EXT = 7.05;

function render({ model, el: root }) {
  const c = model.get("ctx");
  const d = c.data, n = d.n, nl = d.nlam;
  const P = b64(d.P, Int8Array);                     // (nlam, 3, 3, n, n) × 100
  const at = (k, i, j, iy, ix) => P[(((k * 3 + i) * 3 + j) * n + iy) * n + ix] / 100;
  const st = Object.assign({ lam: 8, pt: null }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "mg");
  el("div", { class: "stl-k", text: `Your polarization matrix · ${d.rot}°, divided by your P0 = ${(d.P0 || 0.913).toFixed(3)}` }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The nine maps at one wavelength (click a point)" }, pA);
  const gA = sv("svg", { viewBox: "0 0 560 520", class: "stl-svg mg-click" }, pA);
  const rowL = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "wavelength λ" }, rowL);
  const sl = el("input", { type: "range", min: 0, max: nl - 1, step: 1, value: st.lam, class: "stl-range" }, rowL);
  const sv_ = el("b", { class: "stl-v" }, rowL);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The nine elements at your point, against the wavelength" }, pB);
  const gB = sv("svg", { viewBox: "0 0 460 360", class: "stl-svg" }, pB);
  const rd = el("div", { class: "stl-read" }, pB);

  const S = 130, G = 16, L0 = 74, T0 = 46;          // size of a map, gap, left and top margins
  const mx = (j) => L0 + j * (S + G), my = (i) => T0 + i * (S + G + 6);
  const imgCache = {};
  function mapURL(k, i, j) {
    const key = `${k}${i}${j}`;
    if (imgCache[key]) return imgCache[key];
    const cv = document.createElement("canvas"); cv.width = n; cv.height = n;
    const ctx = cv.getContext("2d"), im = ctx.createImageData(n, n);
    for (let iy = 0; iy < n; iy++) for (let ix = 0; ix < n; ix++) {
      const [r, g, b] = rdbu(at(k, i, j, iy, ix)), o = 4 * ((n - 1 - iy) * n + ix);
      im.data[o] = r; im.data[o + 1] = g; im.data[o + 2] = b; im.data[o + 3] = 255;
    }
    ctx.putImageData(im, 0, 0);
    return (imgCache[key] = cv.toDataURL());
  }
  const toPx = (mm) => (mm + EXT) / (2 * EXT) * S;
  function drawA() {
    const k = st.lam;
    sv_.textContent = `${d.lam[k].toFixed(2)} Å`;
    gA.innerHTML = "";
    AX.forEach((a, j) => sv("text", { x: mx(j) + S / 2, y: T0 - 22, "text-anchor": "middle", class: "stl-t", text: `analyzer along ${a}` }, gA));
    AX.forEach((a, i) => sv("text", { x: 14, y: my(i) + S / 2, "text-anchor": "middle", class: "stl-t", transform: `rotate(-90 14 ${my(i) + S / 2})`, text: `spin in along ${a}` }, gA));
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
      const x = mx(j), y = my(i);
      sv("image", { href: mapURL(k, i, j), x, y, width: S, height: S, preserveAspectRatio: "none", style: "image-rendering:pixelated" }, gA);
      sv("rect", { x, y, width: S, height: S, fill: "none", stroke: "var(--w-line2)" }, gA);
      sv("text", { x: x + 4, y: y + 14, class: "mg-lbl", text: `P${AX[i]}${AX[j]}` }, gA);
      if (st.pt) {
        sv("rect", { x: x + toPx(st.pt[0]) - 5, y: y + S - toPx(st.pt[1]) - 5, width: 10, height: 10, fill: "none", stroke: "#111", "stroke-width": 2 }, gA);
      }
      if (i === 2) [-5, 0, 5].forEach((t) => sv("text", { x: x + toPx(t), y: y + S + 13, "text-anchor": "middle", class: "stl-tk", text: t }, gA));
      if (j === 0) [-5, 0, 5].forEach((t) => sv("text", { x: x - 4, y: y + S - toPx(t) + 4, "text-anchor": "end", class: "stl-tk", text: t }, gA));
    }
    sv("text", { x: mx(1) + S / 2, y: my(2) + S + 30, "text-anchor": "middle", class: "stl-ax", text: "x, across the beam (mm)" }, gA);
    sv("text", { x: 34, y: my(1) + S / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 34 ${my(1) + S / 2})`, text: "y, vertical (mm)" }, gA);
    // the color bar
    const cx = mx(2) + S + 18, cy0 = my(0), ch = my(2) + S - my(0);
    for (let q = 0; q < 60; q++) { const v = 1 - 2 * q / 59; const [r, g, b] = rdbu(v); sv("rect", { x: cx, y: cy0 + q * ch / 60, width: 14, height: ch / 60 + 0.6, fill: `rgb(${r},${g},${b})` }, gA); }
    [1, 0, -1].forEach((v) => sv("text", { x: cx + 18, y: cy0 + (1 - v) / 2 * ch + 4, class: "stl-tk", text: v }, gA));
    sv("text", { x: cx + 38, y: cy0 + ch / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 ${cx + 38} ${cy0 + ch / 2})`, text: "P (divided by P0)" }, gA);
  }
  function curve(i, j) {
    const ix = Math.round((st.pt[0] + EXT) / (2 * EXT) * n - 0.5), iy = Math.round((st.pt[1] + EXT) / (2 * EXT) * n - 0.5);
    const out = [];
    for (let k = 0; k < nl; k++) {
      let s = 0, m = 0;
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { const y = iy + a, x = ix + b; if (y >= 0 && y < n && x >= 0 && x < n) { s += at(k, i, j, y, x); m++; } }
      out.push(s / m);
    }
    return out;
  }
  const COL = ["#C0392B", "#1F77B4", "#2CA02C", "#9467BD", "#FF7F0E", "#8C564B", "#E377C2", "#7F7F7F", "#17BECF"];
  function drawB() {
    gB.innerHTML = "";
    const PL = 50, PR = 360, PT = 14, PB = 300, x0 = 1.4, x1 = 6.1;
    const X = (l) => PL + (PR - PL) * (l - x0) / (x1 - x0), Y = (p) => PB - (PB - PT) * (p + 1.05) / 2.1;
    for (let p = -1; p <= 1.001; p += 0.5) { sv("line", { x1: PL, x2: PR, y1: Y(p), y2: Y(p), stroke: "var(--w-grid)" }, gB); sv("text", { x: PL - 6, y: Y(p) + 4, "text-anchor": "end", class: "stl-tk", text: p }, gB); }
    for (let l = 2; l <= 6; l++) sv("text", { x: X(l), y: PB + 16, "text-anchor": "middle", class: "stl-tk", text: l }, gB);
    sv("line", { x1: PL, x2: PR, y1: PB, y2: PB, stroke: "var(--w-muted)" }, gB);
    sv("line", { x1: PL, x2: PL, y1: PT, y2: PB, stroke: "var(--w-muted)" }, gB);
    sv("text", { x: (PL + PR) / 2, y: PB + 36, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, gB);
    sv("text", { x: 14, y: (PT + PB) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(PT + PB) / 2})`, text: "P (divided by P0)" }, gB);
    sv("line", { x1: X(d.lam[st.lam]), x2: X(d.lam[st.lam]), y1: PT, y2: PB, stroke: "var(--w-hl)", "stroke-dasharray": "3 3" }, gB);
    if (!st.pt) { sv("text", { x: (PL + PR) / 2, y: (PT + PB) / 2, "text-anchor": "middle", class: "stl-t", text: "click a point on a map of A" }, gB); rd.innerHTML = ""; return; }
    let leg = 0;
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
      const v = curve(i, j), col = COL[3 * i + j], diag = i === j;
      const big = v.some((x) => Math.abs(x) > 0.25) || diag;
      if (!big) continue;
      let p = "";
      v.forEach((x, k) => { p += (k ? " L" : "M") + `${X(d.lam[k]).toFixed(1)} ${Y(x).toFixed(1)}`; });
      sv("path", { d: p, fill: "none", stroke: col, "stroke-width": diag ? 2.6 : 1.6, "stroke-dasharray": diag ? "" : "5 3" }, gB);
      v.forEach((x, k) => sv("circle", { cx: X(d.lam[k]), cy: Y(x), r: diag ? 2.8 : 2, fill: col }, gB));
      sv("line", { x1: 372, x2: 392, y1: 24 + 20 * leg, y2: 24 + 20 * leg, stroke: col, "stroke-width": 2.5, "stroke-dasharray": diag ? "" : "5 3" }, gB);
      sv("text", { x: 398, y: 28 + 20 * leg, class: "stl-t", text: `P${AX[i]}${AX[j]}` }, gB);
      leg++;
    }
    sv("text", { x: 372, y: 34 + 20 * leg, class: "stl-tk", text: "(elements near 0" }, gB);
    sv("text", { x: 372, y: 48 + 20 * leg, class: "stl-tk", text: "are not drawn)" }, gB);
    const diag = [0, 1, 2].map((i) => curve(i, i)[st.lam]);
    rd.innerHTML = `At x = ${st.pt[0].toFixed(1)} mm, y = ${st.pt[1].toFixed(1)} mm, λ = ${d.lam[st.lam].toFixed(2)} Å: P<sub>xx</sub> = ${diag[0].toFixed(2)}, P<sub>yy</sub> = ${diag[1].toFixed(2)}, P<sub>zz</sub> = ${diag[2].toFixed(2)}.`;
  }
  sl.oninput = () => { st.lam = +sl.value; drawA(); drawB(); };
  sl.onchange = save;
  gA.addEventListener("click", (ev) => {
    const r = gA.getBoundingClientRect(), px = (ev.clientX - r.left) * 560 / r.width, py = (ev.clientY - r.top) * 520 / r.height;
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
      const x = mx(j), y = my(i);
      if (px >= x && px <= x + S && py >= y && py <= y + S) {
        st.pt = [Math.round(((px - x) / S * 2 * EXT - EXT) * 10) / 10, Math.round(((y + S - py) / S * 2 * EXT - EXT) * 10) / 10];
        save(); drawA(); drawB(); return;
      }
    }
  });
  drawA(); drawB();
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
