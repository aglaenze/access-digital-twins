// How much of the stone is H-rich? (kit.phase_lab, module "How much water, and how sure?" of the meteorite, part 4;
// her request of 2026-12-11: the module lacked visuals where the student measures). The voxels of 24 slices spread
// through the piece, as ratios to the matrix (Python sends their histograms and a few slices, for each smoothing).
// Left: the histogram (log scale) with the threshold dragged on it; the noise alone is the mirror of the left side of
// the matrix peak (noise is symmetric, H-rich regions only add on the right); what is above the threshold splits into
// noise (red) and excess (blue). Right: the excess against the threshold, the point of the student on it. Below: a
// slice with the voxels above the threshold painted. Models "thr" and "smooth" are kept by Python.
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
  const c = model.get("ctx");              // {bins: [edges], smooth: {key: {h: counts, n, slices: [{data b64 uint8, nx, ny, y}]}}, vmax}
  root.classList.add("bp", "cr", "ph");
  const top = el("div", { class: "cr-top" }, root);
  el("div", { class: "bp-h", text: "How much of the stone is H-rich? Count the voxels of your slices" }, top);
  const sm = el("div", { class: "nt-btns" }, top);
  el("span", { class: "st-note", text: "Smoothing of the slices:" }, sm);
  const smB = Object.keys(c.smooth).map((k) => { const b = el("button", { class: "nt-b", text: c.smooth[k].label }, sm); b.onclick = () => { model.set("smooth", k); model.save_changes(); }; return [k, b]; });
  const grid = el("div", { class: "ph-grid" }, root);
  const pH = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "A · The voxels of 24 slices: Σ / Σ of the matrix" }, pH);
  const svH = sv("svg", { viewBox: "0 0 560 300", class: "cr-svg ph-drag" }, pH);
  el("div", { class: "st-note", html: "Gray: how many voxels read each ratio (log scale). <b style='color:var(--w-red)'>Dashed red</b>: the left side of the peak folded to the right, the false alarms of the noise (matrix voxels the noise pushes up). Drag the <b style='color:var(--w-hl)'>threshold</b>: above it, the red part is noise, the <b style='color:var(--w-blue)'>blue</b> part is the excess the H-rich regions make." }, pH);
  const pC = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "B · The excess against the threshold" }, pC);
  const svC = sv("svg", { viewBox: "0 0 460 300", class: "cr-svg ph-drag" }, pC);
  el("div", { class: "st-note", html: "The excess (blue part of A), in % of the voxels, for every threshold: your threshold is the yellow dot. Too much noise, and the fold cannot remove it cleanly; too high a threshold misses the regions the blur (and the smoothing) has faded. A part where the curve is about flat is a count you can defend." }, pC);
  const pS = el("div", { class: "bp-p ph-sl" }, root);
  const sHead = el("div", { class: "cr-top" }, pS);
  el("div", { class: "bp-h", text: "C · A slice, the voxels above the threshold painted" }, sHead);
  el("div", { class: "st-note", html: "The piece cut across (8 mm × 1.6 mm). The rings around the middle are an artifact of the reconstruction, around the axis of rotation: they are counted too, one reason the fold is not perfect." }, pS);
  const sNav = el("div", { class: "nt-btns" }, sHead);
  const cv = el("canvas", {}, pS);
  const out = el("div", { class: "ph-out" }, root);
  let iS = 0;

  const L = 74, R = 545, T = 14, B = 250, lo = c.bins[0], hi = c.bins[c.bins.length - 1];
  const X = (v) => L + (R - L) * (v - lo) / (hi - lo), Xi = (px) => lo + (hi - lo) * (px - L) / (R - L);
  const centers = c.bins.slice(0, -1).map((b, i) => (b + c.bins[i + 1]) / 2), dB = c.bins[1] - c.bins[0];
  function stats(k, thr) {
    const S = c.smooth[k], h = S.h, n = S.n;
    let peak = 0; for (let i = 1; i < h.length; i++) if (h[i] > h[peak]) peak = i;
    const mode = centers[peak];
    // the mirror: counts at mode − d, folded to mode + d
    const mirror = centers.map((v) => { const j = Math.round((2 * mode - v - lo) / dB - 0.5); return j >= 0 && j < h.length ? h[j] : 0; });
    let a = 0, m = 0;
    centers.forEach((v, i) => { if (v > thr) { a += h[i]; m += Math.min(mirror[i], h[i]); } });
    return { h, n, mode, mirror, above: 100 * a / n, noise: 100 * m / n, excess: 100 * (a - m) / n };
  }
  function drawH() {
    svH.innerHTML = "";
    const k = model.get("smooth"), thr = model.get("thr"), s = stats(k, thr);
    const top_ = Math.log10(Math.max(...s.h) * 2), Y = (n) => n > 0 ? B - (B - T) * Math.log10(n) / top_ : B;
    for (let e = 0; e <= top_; e++) { sv("line", { x1: L, x2: R, y1: Y(10 ** e), y2: Y(10 ** e), stroke: "var(--w-grid)" }, svH); sv("text", { x: L - 6, y: Y(10 ** e) + 4, "text-anchor": "end", class: "cr-tk", text: e === 0 ? "1" : `10${"⁰¹²³⁴⁵⁶⁷"[e]}` }, svH); }
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "number of voxels (log)" }, svH);
    centers.forEach((v, i) => {
      const x0 = X(v - dB / 2), w = Math.max(1, X(v + dB / 2) - x0 - 0.5);
      sv("rect", { x: x0, y: Y(s.h[i]), width: w, height: B - Y(s.h[i]), fill: v > thr ? "var(--w-blue)" : "var(--w-muted)" }, svH);
      if (v > thr && s.mirror[i] > 0) sv("rect", { x: x0, y: Y(Math.min(s.mirror[i], s.h[i])), width: w, height: B - Y(Math.min(s.mirror[i], s.h[i])), fill: "var(--w-red)", opacity: 0.85 }, svH);
    });
    let d = ""; centers.forEach((v, i) => { if (v >= s.mode && s.mirror[i] > 0) d += (d ? " L " : "M ") + `${X(v)} ${Y(s.mirror[i])}`; });
    sv("path", { d, fill: "none", stroke: "var(--w-red)", "stroke-width": 2, "stroke-dasharray": "5 3" }, svH);
    for (let v = Math.ceil(lo); v <= hi; v++) sv("text", { x: X(v), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: v }, svH);
    sv("text", { x: (L + R) / 2, y: 292, "text-anchor": "middle", class: "cr-ax", text: "ratio Σ / Σ(matrix) of a voxel" }, svH);
    sv("line", { x1: X(thr), x2: X(thr), y1: T, y2: B, stroke: "var(--w-hl)", "stroke-width": 3 }, svH);
    sv("text", { x: X(thr) + 6, y: T + 12, class: "bb-l", fill: "var(--w-hl)", text: `threshold ${thr.toFixed(2)}` }, svH);
    sv("rect", { x: L, y: T, width: R - L, height: B - T, fill: "transparent" }, svH);
    return s;
  }
  function drawC() {
    svC.innerHTML = "";
    const k = model.get("smooth"), thr = model.get("thr");
    const L2 = 66, R2 = 445, T2 = 14, B2 = 250, t0 = 1.2, t1 = 4;
    const ts = []; for (let t = t0; t <= t1 + 1e-9; t += 0.05) ts.push(t);
    const ex = ts.map((t) => stats(k, t).excess);
    const ymax = Math.max(1, Math.ceil(Math.max(...ex.map(Math.abs)) * 1.2 * 2) / 2);
    const Xc = (t) => L2 + (R2 - L2) * (t - t0) / (t1 - t0), Yc = (v) => B2 - (B2 - T2) * (v + ymax * 0.1) / (ymax * 1.1);
    for (let v = 0; v <= ymax; v += ymax > 2 ? 1 : 0.25) { sv("line", { x1: L2, x2: R2, y1: Yc(v), y2: Yc(v), stroke: "var(--w-grid)" }, svC); sv("text", { x: L2 - 6, y: Yc(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(v < 1 && ymax <= 2 ? 2 : 0) }, svC); }
    for (let t = 2; t <= 4; t++) sv("text", { x: Xc(t), y: B2 + 16, "text-anchor": "middle", class: "cr-tk", text: t }, svC);
    sv("text", { x: (L2 + R2) / 2, y: 292, "text-anchor": "middle", class: "cr-ax", text: "threshold" }, svC);
    sv("text", { x: 12, y: (T2 + B2) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 12 ${(T2 + B2) / 2})`, text: "excess (% of the voxels)" }, svC);
    sv("path", { d: ts.map((t, i) => `${i ? "L" : "M"} ${Xc(t)} ${Yc(ex[i])}`).join(" "), fill: "none", stroke: "var(--w-blue)", "stroke-width": 2.5 }, svC);
    const s = stats(k, thr);
    if (thr >= t0 && thr <= t1) sv("circle", { cx: Xc(thr), cy: Yc(s.excess), r: 7, fill: "var(--w-hl)", stroke: "var(--w-on-acc)", "stroke-width": 2 }, svC);
    sv("rect", { x: L2, y: T2, width: R2 - L2, height: B2 - T2, fill: "transparent" }, svC);
    svC._map = (px) => t0 + (t1 - t0) * (px - L2) / (R2 - L2);
  }
  function drawS() {
    const k = model.get("smooth"), thr = model.get("thr"), S = c.smooth[k].slices[iS];
    const raw = Uint8Array.from(atob(S.data), (ch) => ch.charCodeAt(0));
    const sc = 3; cv.width = S.nx * sc; cv.height = S.ny * sc;
    const g = cv.getContext("2d"), img = g.createImageData(S.nx, S.ny);
    for (let i = 0; i < S.nx * S.ny; i++) {
      const v = raw[i] / 255 * c.vmax, o = 4 * i;
      if (v > thr) { img.data[o] = 79; img.data[o + 1] = 163; img.data[o + 2] = 224; }
      else { const q = Math.round(255 * Math.min(1, v / 2.5)); img.data[o] = q; img.data[o + 1] = q; img.data[o + 2] = q; }
      img.data[o + 3] = 255;
    }
    const tmp = document.createElement("canvas"); tmp.width = S.nx; tmp.height = S.ny; tmp.getContext("2d").putImageData(img, 0, 0);
    g.imageSmoothingEnabled = false; g.drawImage(tmp, 0, 0, S.nx * sc, S.ny * sc);
    sNav.innerHTML = "";
    el("span", { class: "st-note", text: `height y = ${S.y.toFixed(1)} mm · ` }, sNav);
    c.smooth[k].slices.forEach((q, j) => { const b = el("button", { class: "nt-b" + (j === iS ? " on" : ""), text: `${q.y.toFixed(1)}` }, sNav); b.onclick = () => { iS = j; drawS(); }; });
  }
  function draw() {
    const k = model.get("smooth");
    smB.forEach(([kk, b]) => b.classList.toggle("on", kk === k));
    const s = drawH(); drawC(); drawS();
    out.innerHTML = `<div class="ph-read"><span>above the threshold <b>${s.above.toFixed(2)} %</b></span><span>− false alarms of the noise <b style="color:var(--w-red)">${s.noise.toFixed(2)} %</b></span><span>= excess <b style="color:var(--w-blue);font-size:17px">${s.excess.toFixed(2)} %</b> of the volume</span></div>` +
      // (her question of 2026-12-17: "noise alone" said nothing)
      `<div class="st-note" style="margin-top:4px"><b style="color:var(--w-red)">False alarms of the noise</b>: voxels of plain matrix that the noise pushes above the threshold, without any H-rich region there. They are not seen one by one; their number is the red dashed curve of the histogram (the left side of the matrix peak folded to the right, since the noise goes as often down as up). Taking them away leaves the <b style="color:var(--w-blue)">excess</b>: what the H-rich regions really add.</div>`;
  }
  function drag(svg, map) {
    let on = false;
    const go = (ev) => { const r = svg.getBoundingClientRect(), vb = svg.viewBox.baseVal; const px = (ev.clientX - r.left) / r.width * vb.width; const t = Math.round(Math.min(4.5, Math.max(1.05, map(px))) * 20) / 20; if (t !== model.get("thr")) { model.set("thr", t); model.save_changes(); } };
    svg.addEventListener("pointerdown", (ev) => { on = true; svg.setPointerCapture(ev.pointerId); go(ev); });
    svg.addEventListener("pointermove", (ev) => { if (on) go(ev); });
    svg.addEventListener("pointerup", () => { on = false; });
  }
  drag(svH, Xi);
  drag(svC, (px) => svC._map(px));
  model.on("change:thr", draw);
  model.on("change:smooth", draw);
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
