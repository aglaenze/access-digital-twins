// The field bench of the magnet modules (experiments/magnet_field, module 4, kit.field_bench), on the student's own
// matrix (kit.analysis). A · the map of the angle turned φ at one wavelength; a click chooses a point. B · the three
// diagonal elements at that point at 4.2 Å (the student computes φ from them, Q1), then φ at the 16 wavelengths with
// its error, the line through zero dragged by the student, then fitted (weighted, 2 to 5 Å): its slope a ± σ_a.
// C · (after the fit) the map of ∫B dl, the fit made at every pixel, with the direction of the field.
// Model "state": lam, pt, near, all (the 16 angles shown), slope (dragged), fit {a, da}, J (for the questions).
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
function magma(t) {                                   // a sequential map, dark to bright
  const s = [[0, 0, 4], [59, 15, 112], [140, 41, 129], [222, 73, 104], [254, 159, 109], [252, 253, 191]];
  const x = Math.max(0, Math.min(0.9999, t)) * (s.length - 1), k = Math.floor(x), f = x - k;
  return s[k].map((v, q) => Math.round(v + (s[k + 1][q] - v) * f));
}
const EXT = 7.05;

function render({ model, el: root }) {
  const c = model.get("ctx");
  const d = c.data, n = d.n, nl = d.nlam, lam = d.lam;
  const P = b64(d.P, Int8Array), PH = b64(d.phi, Uint16Array), DPH = b64(d.dphi, Uint16Array);
  const Pat = (k, i, j, iy, ix) => P[(((k * 3 + i) * 3 + j) * n + iy) * n + ix] / 100;
  const st = Object.assign({ lam: 9, pt: null, near: false, all: false, slope: null, fit: null, J: null }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "mg");
  el("div", { class: "stl-k", text: "The field bench · from the turn of the spins to the field" }, root);
  const top = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, top);
  el("div", { class: "stl-h", text: "A · How far the spins turned, at one wavelength (click a point)" }, pA);
  const todoA = el("div", { class: "stl-todo" }, pA);
  const gA = sv("svg", { viewBox: "0 0 420 400", class: "stl-svg mg-click" }, pA);
  const rowL = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "wavelength λ" }, rowL);
  const sl = el("input", { type: "range", min: 0, max: nl - 1, step: 1, value: st.lam, class: "stl-range" }, rowL);
  const slv = el("b", { class: "stl-v" }, rowL);
  const pB = el("div", { class: "stl-p" }, top);
  el("div", { class: "stl-h", text: "B · The angle at your point, at every wavelength" }, pB);
  const diag = el("div", { class: "stl-read" }, pB);
  const rowAll = el("div", { class: "stl-row" }, pB);
  const showAll = el("button", { class: "stl-go", text: "Show the angle at the 16 wavelengths" }, rowAll);
  const gB = sv("svg", { viewBox: "0 0 440 320", class: "stl-svg mg-drag" }, pB);
  const rowF = el("div", { class: "stl-row" }, pB);
  const fitB = el("button", { class: "stl-go", text: "Fit the line (weighted, 2 to 5 Å)" }, rowF);
  const readB = el("div", { class: "stl-read" }, pB);
  const pC = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "C · The map of ∫B dl: the same fit at every pixel" }, pC);
  const lockC = el("div", { class: "stl-todo" }, pC);
  const gC = sv("svg", { viewBox: "0 0 700 430", class: "stl-svg" }, pC);
  const readC = el("div", { class: "stl-read" }, pC);

  const K4 = lam.reduce((b, l, k) => (Math.abs(l - 4.2) < Math.abs(lam[b] - 4.2) ? k : b), 0);
  const idx = (mm) => Math.max(1, Math.min(n - 2, Math.round((mm + EXT) / (2 * EXT) * n - 0.5)));
  function at(arr, k, iy, ix, scale) {                // the pixel of the point (4 × 4 camera pixels, 0.44 mm)
    return arr[(k * n + iy) * n + ix] / scale;
  }
  function imageURL(val, vmax, cmap) {
    const cv = document.createElement("canvas"); cv.width = n; cv.height = n;
    const ctx = cv.getContext("2d"), im = ctx.createImageData(n, n);
    for (let iy = 0; iy < n; iy++) for (let ix = 0; ix < n; ix++) {
      const [r, g, b] = cmap(val(iy, ix) / vmax), o = 4 * ((n - 1 - iy) * n + ix);
      im.data[o] = r; im.data[o + 1] = g; im.data[o + 2] = b; im.data[o + 3] = 255;
    }
    ctx.putImageData(im, 0, 0);
    return cv.toDataURL();
  }
  function frame(g, x, y, S, vmax, unit) {             // axes and color bar of a map
    [-5, 0, 5].forEach((t) => {
      const px = x + (t + EXT) / (2 * EXT) * S, py = y + S - (t + EXT) / (2 * EXT) * S;
      sv("text", { x: px, y: y + S + 14, "text-anchor": "middle", class: "stl-tk", text: t }, g);
      sv("text", { x: x - 5, y: py + 4, "text-anchor": "end", class: "stl-tk", text: t }, g);
    });
    sv("rect", { x, y, width: S, height: S, fill: "none", stroke: "var(--w-line2)" }, g);
    sv("text", { x: x + S / 2, y: y + S + 32, "text-anchor": "middle", class: "stl-ax", text: "x, across the beam (mm)" }, g);
    sv("text", { x: x - 30, y: y + S / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 ${x - 30} ${y + S / 2})`, text: "y, vertical (mm)" }, g);
    const cx = x + S + 14;
    for (let q = 0; q < 50; q++) { const [r, gg, b] = magma(1 - q / 49); sv("rect", { x: cx, y: y + q * S / 50, width: 12, height: S / 50 + 0.6, fill: `rgb(${r},${gg},${b})` }, g); }
    [0, 0.5, 1].forEach((f) => sv("text", { x: cx + 16, y: y + (1 - f) * S + 4, class: "stl-tk", text: (f * vmax).toFixed(vmax < 3 ? 1 : 0) }, g));
    sv("text", { x: cx + 46, y: y + S / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 ${cx + 46} ${y + S / 2})`, text: unit }, g);
  }
  const SA = 300, XA = 52, YA = 10;
  const phiMax = Math.max(0.5, ...Array.from(PH).map((v) => v / 1000).sort((a, b) => b - a).slice(5, 6));
  function drawA() {
    slv.textContent = `${lam[st.lam].toFixed(2)} Å`;
    gA.innerHTML = "";
    const k = st.lam;
    sv("image", { href: imageURL((iy, ix) => PH[(k * n + iy) * n + ix] / 1000, phiMax, magma), x: XA, y: YA, width: SA, height: SA, preserveAspectRatio: "none", style: "image-rendering:pixelated" }, gA);
    frame(gA, XA, YA, SA, phiMax, "angle turned φ (rad)");
    if (st.pt) sv("rect", { x: XA + (st.pt[0] + EXT) / (2 * EXT) * SA - 7, y: YA + SA - (st.pt[1] + EXT) / (2 * EXT) * SA - 7, width: 14, height: 14, fill: "none", stroke: "#3CF", "stroke-width": 2.5 }, gA);
    todoA.innerHTML = c.coil ? "<b>Click the center of the coil</b> (x = 0, y = 0): the line of sight across its middle." : "<b>Click where the spins turned most</b> (the brightest part of the fragment, at a long wavelength).";
  }
  const PL = 50, PR = 420, PT = 12, PB = 262;
  const yTop = () => { const m = Math.max(...phis().map((p) => p.phi + p.dphi), 1); return Math.min(3.3, Math.ceil(m * 2) / 2); };
  function phis() {
    if (!st.pt) return [];
    const iy = idx(st.pt[1]), ix = idx(st.pt[0]);
    return lam.map((l, k) => ({ l, phi: at(PH, k, iy, ix, 1000), dphi: at(DPH, k, iy, ix, 1000) }));
  }
  function drawB() {
    gB.innerHTML = "";
    if (!st.pt) { diag.innerHTML = "Click a point on the map of A."; sv("text", { x: 220, y: 140, "text-anchor": "middle", class: "stl-t", text: "click a point on the map of A" }, gB); return; }
    const iy = idx(st.pt[1]), ix = idx(st.pt[0]);
    const dv = [0, 1, 2].map((i) => Pat(K4, i, i, iy, ix));
    diag.innerHTML = `Your point: x = ${st.pt[0].toFixed(1)} mm, y = ${st.pt[1].toFixed(1)} mm. At <b>λ = ${lam[K4].toFixed(2)} Å</b> (divided by P0, one pixel of 0.44 mm): <b>P<sub>xx</sub> = ${dv[0].toFixed(2)}, P<sub>yy</sub> = ${dv[1].toFixed(2)}, P<sub>zz</sub> = ${dv[2].toFixed(2)}</b>. Compute the angle φ from them (Q1 below).`;
    showAll.disabled = st.all;
    fitB.disabled = !st.all || !!st.fit;
    const ym = yTop(), X = (l) => PL + (PR - PL) * l / 6.2, Y = (p) => PB - (PB - PT) * p / ym;
    for (let p = 0; p <= ym + 1e-9; p += 0.5) { sv("line", { x1: PL, x2: PR, y1: Y(p), y2: Y(p), stroke: "var(--w-grid)" }, gB); sv("text", { x: PL - 6, y: Y(p) + 4, "text-anchor": "end", class: "stl-tk", text: p }, gB); }
    for (let l = 0; l <= 6; l++) sv("text", { x: X(l), y: PB + 16, "text-anchor": "middle", class: "stl-tk", text: l }, gB);
    sv("line", { x1: PL, x2: PR, y1: PB, y2: PB, stroke: "var(--w-muted)" }, gB);
    sv("line", { x1: PL, x2: PL, y1: PT, y2: PB, stroke: "var(--w-muted)" }, gB);
    sv("text", { x: (PL + PR) / 2, y: PB + 36, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, gB);
    sv("text", { x: 14, y: (PT + PB) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(PT + PB) / 2})`, text: "angle turned φ (rad)" }, gB);
    sv("rect", { x: X(c.lo), y: PT, width: X(c.hi) - X(c.lo), height: PB - PT, fill: "var(--w-acc-bg)", opacity: 0.35 }, gB);
    sv("text", { x: X(c.lo) + 4, y: PT + 12, class: "stl-tk", text: "range of the fit" }, gB);
    if (!st.all) { sv("text", { x: (PL + PR) / 2, y: (PT + PB) / 2, "text-anchor": "middle", class: "stl-t", text: "after Q1: Show the angle at the 16 wavelengths" }, gB); readB.innerHTML = ""; return; }
    phis().forEach((p) => {
      const inR = p.l >= c.lo - 1e-9 && p.l <= c.hi + 1e-9, col = inR ? "var(--w-red)" : "var(--w-muted)";
      sv("line", { x1: X(p.l), x2: X(p.l), y1: Y(Math.max(0, p.phi - p.dphi)), y2: Y(Math.min(ym, p.phi + p.dphi)), stroke: col }, gB);
      sv("circle", { cx: X(p.l), cy: Y(p.phi), r: 3.5, fill: col }, gB);
    });
    const line = (a, col, w, dash) => { const lEnd = Math.min(6.2, ym / a); sv("line", { x1: X(0), y1: Y(0), x2: X(lEnd), y2: Y(a * lEnd), stroke: col, "stroke-width": w, "stroke-dasharray": dash || "" }, gB); return [X(lEnd), Y(a * lEnd)]; };
    if (st.slope != null) { const [hx, hy] = line(st.slope, "var(--w-acc)", 2.5); sv("circle", { cx: hx, cy: hy, r: 7, fill: "var(--w-acc)" }, gB); }
    if (st.fit) line(st.fit.a, "var(--w-blue)", 2, "6 3");
    let t = st.slope != null ? `Your line: slope <b>${st.slope.toFixed(3)} rad per Å</b>. ` : "<b>Drag on the plot</b> to turn the line through zero through the red points. ";
    if (st.fit) t += `The fit (blue, dashed): slope <b>a = ${st.fit.a.toFixed(4)} ± ${st.fit.da.toFixed(4)} rad per Å</b>.`;
    readB.innerHTML = t;
  }
  showAll.onclick = () => { st.all = true; save(); drawB(); };
  fitB.onclick = () => {
    let sw = 0, swy = 0;
    phis().forEach((p) => { if (p.l >= c.lo - 1e-9 && p.l <= c.hi + 1e-9) { const w = 1 / Math.max(p.dphi, 1e-3) ** 2; sw += w * p.l * p.l; swy += w * p.l * p.phi; } });
    st.fit = { a: swy / sw, da: 1 / Math.sqrt(sw) };
    st.J = st.fit.a / c.c * 1e6;
    save(); drawB(); drawC();
  };
  let drag = false;
  const setSlope = (ev) => {
    const r = gB.getBoundingClientRect(), px = (ev.clientX - r.left) * 440 / r.width, py = (ev.clientY - r.top) * 320 / r.height;
    const l = (px - PL) / (PR - PL) * 6.2, p = (PB - py) / (PB - PT) * yTop();
    if (l > 0.3 && p >= 0) { st.slope = p / l; drawB(); }
  };
  gB.addEventListener("pointerdown", (ev) => { if (!st.all) return; drag = true; gB.setPointerCapture(ev.pointerId); setSlope(ev); });
  gB.addEventListener("pointermove", (ev) => { if (drag) setSlope(ev); });
  gB.addEventListener("pointerup", () => { if (drag) { drag = false; save(); } });

  // ---------------------------------------------------------------- C: the map of ∫B dl
  const J = d.J, Jmax = Math.max(1, ...J.flat().slice().sort((a, b) => b - a).slice(3, 4));
  const SC = 330, XC = 60, YC = 12;
  function drawC() {
    gC.innerHTML = "";
    const open = !!st.fit;
    lockC.style.display = open ? "none" : "";
    lockC.innerHTML = "Fit the line at your point in B first.";
    gC.style.display = open ? "" : "none";
    if (!open) return;
    sv("image", { href: imageURL((iy, ix) => Math.max(0, J[iy][ix]), Jmax, magma), x: XC, y: YC, width: SC, height: SC, preserveAspectRatio: "none", style: "image-rendering:pixelated" }, gC);
    frame(gC, XC, YC, SC, Jmax, "∫B dl along the beam (µT·m)");
    // the direction: arrows of the part across the beam (x, y); their color tells how much is along the beam
    const ax = d.axis, step = 3;
    for (let iy = 1; iy < n; iy += step) for (let ix = 1; ix < n; ix += step) {
      if (J[iy][ix] < 0.3 * Jmax) continue;
      const ux = ax[0][iy][ix], uy = ax[1][iy][ix], uz = ax[2][iy][ix];
      const cx = XC + (ix + 0.5) / n * SC, cy = YC + SC - (iy + 0.5) / n * SC, L = 13;
      if (Math.hypot(ux, uy) < 0.35) { sv("circle", { cx, cy, r: 4, fill: "none", stroke: "#3CF", "stroke-width": 1.6 }, gC); continue; }
      sv("line", { x1: cx - ux * L, y1: cy + uy * L, x2: cx + ux * L, y2: cy - uy * L, stroke: "#3CF", "stroke-width": 2 }, gC);
    }
    sv("text", { x: XC + SC + 80, y: YC + 30, class: "stl-t", text: "cyan lines: the direction" }, gC);
    sv("text", { x: XC + SC + 80, y: YC + 46, class: "stl-t", text: "of the field across the beam;" }, gC);
    sv("text", { x: XC + SC + 80, y: YC + 62, class: "stl-t", text: "circles: mostly along the beam" }, gC);
    sv("text", { x: XC + SC + 80, y: YC + 78, class: "stl-t", text: "(the sign is not shown)" }, gC);
    readC.innerHTML = "Move the mouse over the map: the value of ∫B dl at each pixel.";
  }
  gC.addEventListener("mousemove", (ev) => {
    if (!st.fit) return;
    const r = gC.getBoundingClientRect(), px = (ev.clientX - r.left) * 560 / r.width, py = (ev.clientY - r.top) * 430 / r.height;
    const ix = Math.floor((px - XC) / SC * n), iy = Math.floor((YC + SC - py) / SC * n);
    if (ix < 0 || iy < 0 || ix >= n || iy >= n) return;
    readC.innerHTML = `x = ${((ix + 0.5) / n * 2 * EXT - EXT).toFixed(1)} mm, y = ${((iy + 0.5) / n * 2 * EXT - EXT).toFixed(1)} mm: <b>∫B dl = ${J[iy][ix].toFixed(2)} ± ${d.dJ[iy][ix].toFixed(2)} µT·m</b>`;
  });
  sl.oninput = () => { st.lam = +sl.value; drawA(); };
  sl.onchange = save;
  gA.addEventListener("click", (ev) => {
    const r = gA.getBoundingClientRect(), px = (ev.clientX - r.left) * 420 / r.width, py = (ev.clientY - r.top) * 400 / r.height;
    if (px < XA || px > XA + SA || py < YA || py > YA + SA) return;
    st.pt = [Math.round(((px - XA) / SA * 2 * EXT - EXT) * 10) / 10, Math.round(((YA + SA - py) / SA * 2 * EXT - EXT) * 10) / 10];
    st.near = Math.hypot(st.pt[0] - c.point[0], st.pt[1] - c.point[1]) < 1.2;
    st.all = false; st.slope = null; st.fit = null; st.J = null;
    save(); drawA(); drawB(); drawC();
  });
  drawA(); drawB(); drawC();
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
