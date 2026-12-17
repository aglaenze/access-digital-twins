// "Follow a grain in the sinogram" (kit.sino_tracer, module 3 of the meteorite): the radiograph at 0° with the height
// to drag, the sinogram of that height, and the slice seen from above with a point to drag (her request of 2026-12-10:
// the sliders were slow and badly laid out). Everything is drawn here: only a change of height asks Python for the
// sinogram of the new row (model "row"); while the line is dragged, a lighter copy of every row (ctx.preview) is drawn
// at once (her remark of 2026-12-11). A point (x, z) is seen at x' = x cos θ + z sin θ (odin_radiography).
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
function u8(b64) {
  const s = atob(b64), b = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i);
  return b;
}
const MAG = [[0, 0, 4], [28, 16, 68], [79, 18, 123], [129, 37, 129], [181, 54, 122], [229, 80, 100], [251, 135, 97],
             [254, 194, 135], [252, 253, 191]];
function mag(t) {
  t = Math.max(0, Math.min(1, t)) * (MAG.length - 1);
  const i = Math.min(MAG.length - 2, Math.floor(t)), f = t - i, a = MAG[i], b = MAG[i + 1];
  return [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2])];
}
const NS = "http://www.w3.org/2000/svg";
function sv(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const q = (v, lo, hi, st) => Math.round(Math.min(hi, Math.max(lo, v)) / st) * st;

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp", "st");
  const H = c.half;                                   // half field (mm): x' and y in [-H, H]
  const A = c.angles.length, a0 = c.angles[0], a1 = c.angles[A - 1], step = A > 1 ? (a1 - a0) / (A - 1) : 6;
  const tLo = a0 - step / 2, tHi = a1 + step / 2;

  el("div", { class: "bp-h", text: "Sinogram tracer · your tomography" }, root);
  const grid = el("div", { class: "st-grid" }, root);

  // ---------------------------------------------------------------- 1. the radiograph at 0°: choose the height
  const pR = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "1 · Choose a height" }, pR);
  const wR = el("div", { class: "bp-wrap st-sq" }, pR);
  const cvR = el("canvas", { class: "bp-cv" }, wR);
  const ovR = sv("svg", { class: "bp-ov st-drag-y", viewBox: "0 0 100 100", preserveAspectRatio: "none" }, wR);
  const yLine = sv("line", { x1: 0, x2: 100, stroke: "var(--w-hl)", "stroke-width": 0.8, "vector-effect": "non-scaling-stroke" }, ovR);
  const yBand = sv("rect", { x: 0, width: 100, height: 3, fill: "rgba(242,194,48,.18)" }, ovR);
  const yTask = c.y_task, fTask = 100 * (H - yTask) / (2 * H);
  if (yTask != null) {          // the height of the question "Your grain" (Q2)
    sv("line", { x1: 0, x2: 100, y1: fTask, y2: fTask, stroke: "var(--w-cyan)", "stroke-width": 1, "stroke-dasharray": "4 3", "vector-effect": "non-scaling-stroke" }, ovR);
    const tag = el("div", { class: "st-qtag", text: "Q2" }, wR);
    tag.style.top = `${fTask}%`;
  }
  const yRow = el("div", { class: "st-row" }, pR);
  const yRead = el("div", { class: "st-read" }, yRow);
  const bTask = el("button", { class: "bp-seg", text: "↺ Height of Q2" }, yRow);
  el("div", { class: "st-note", text: "Your radiograph at 0°. Drag the yellow line: the sinogram of that row of the camera follows. The dashed line is the height of Q2." }, pR);
  {
    const r = c.radio, n = r.n, d = u8(r.data);
    cvR.width = n; cvR.height = n;
    const g = cvR.getContext("2d"), im = g.createImageData(n, n);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const v = d[(n - 1 - y) * n + x], i = 4 * (y * n + x);
      im.data[i] = v; im.data[i + 1] = v; im.data[i + 2] = v; im.data[i + 3] = 255;
    }
    g.putImageData(im, 0, 0);
  }

  // ---------------------------------------------------------------- 2. the sinogram
  const pS = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "2 · The sinogram of this height" }, pS);
  const wS = el("div", { class: "bp-wrap st-sino" }, pS);
  const cvS = el("canvas", { class: "bp-cv st-cvs" }, wS);
  const ovS = sv("svg", { class: "bp-ov", viewBox: "0 0 100 100", preserveAspectRatio: "none", style: "pointer-events:none" }, wS);
  const curve = sv("polyline", { fill: "none", stroke: "var(--w-cyan)", "stroke-width": 2, "stroke-dasharray": "6 4", "vector-effect": "non-scaling-stroke" }, ovS);
  const dots = [0, 90].map(() => sv("circle", { r: 1.3, fill: "var(--w-cyan)", stroke: "var(--w-on-acc)", "stroke-width": 0.4 }, ovS));
  const axX = el("div", { class: "st-axx" }, pS);
  for (const t of [-4, -2, 0, 2, 4]) if (Math.abs(t) <= H) el("span", { text: `${t}`, style: `left:${50 + 50 * t / H}%` }, axX);
  el("div", { class: "st-axl", text: "x′ on the camera (mm)" }, pS);
  const axY = el("div", { class: "st-axy" }, wS);
  el("div", { class: "st-ayl", text: "angle θ" }, wS);
  for (const t of [0, 45, 90, 135, 180]) if (t >= tLo - 1e-6 && t <= tHi + 1e-6)
    el("span", { text: `${t}°`, style: `bottom:${100 * (t - tLo) / (tHi - tLo)}%` }, axY);
  const sRead = el("div", { class: "st-read" }, pS);
  const tg = el("div", { class: "st-tg" }, pS);
  const bFine = el("button", { class: "bp-seg", text: "Small details only" }, tg);
  const bCurve = el("button", { class: "bp-seg", text: "My curve" }, tg);
  el("span", { class: "st-note", text: "Small details only: the slow change across the piece removed, the thin traces of the grains stand out." }, tg);

  // ---------------------------------------------------------------- 3. the slice seen from above: the point to drag
  const pP = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "3 · Your point in the slice" }, pP);
  const W = 300, Hh = 270, X0 = c.piece_hw + 1.3, Z0 = c.piece_hd + 1.6;
  const sx = (x) => W / 2 + x * (W - 30) / (2 * X0), sz = (z) => Hh / 2 - z * (Hh - 20) / (2 * Z0);
  const pad = sv("svg", { viewBox: `0 0 ${W} ${Hh}`, class: "st-pad" }, pP);
  sv("rect", { x: sx(-X0), y: sz(Z0 - 0.15), width: sx(X0) - sx(-X0), height: 7, fill: "var(--w-green)", rx: 3 }, pad);
  sv("text", { x: sx(X0) - 4, y: sz(Z0 - 0.15) + 20, "text-anchor": "end", class: "st-svt", fill: "var(--w-green)", text: "camera" }, pad);
  for (let k = -3; k <= 3; k++) {
    const x = sx(k * X0 / 3.6);
    sv("path", { d: `M${x} ${Hh - 6} L${x} ${Hh - 26} M${x - 4} ${Hh - 20} L${x} ${Hh - 27} L${x + 4} ${Hh - 20}`, stroke: "var(--w-orange)", "stroke-width": 1.6, fill: "none" }, pad);
  }
  sv("text", { x: sx(-X0) + 2, y: Hh - 30, class: "st-svt", fill: "var(--w-orange)", text: "neutrons at 0°" }, pad);
  sv("rect", { x: sx(-c.piece_hw), y: sz(c.piece_hd), width: sx(c.piece_hw) - sx(-c.piece_hw), height: sz(-c.piece_hd) - sz(c.piece_hd), fill: "#6B5A48", stroke: "#B08A62", "stroke-width": 1.5, rx: 2 }, pad);
  sv("line", { x1: sx(-X0), x2: sx(X0), y1: sz(0), y2: sz(0), stroke: "rgba(var(--w-ink-rgb), .18)", "stroke-dasharray": "3 3" }, pad);
  sv("line", { x1: sx(0), x2: sx(0), y1: sz(c.piece_hd + 0.4), y2: sz(-c.piece_hd - 0.4), stroke: "rgba(var(--w-ink-rgb), .18)", "stroke-dasharray": "3 3" }, pad);
  sv("text", { x: sx(c.piece_hw) + 3, y: sz(c.piece_hd) + 10, class: "st-svt", fill: "var(--w-text2)", text: "back +" }, pad);
  sv("text", { x: sx(c.piece_hw) + 3, y: sz(-c.piece_hd), class: "st-svt", fill: "var(--w-text2)", text: "front −" }, pad);
  const shadow = sv("line", { stroke: "var(--w-cyan)", "stroke-width": 1, "stroke-dasharray": "2 3" }, pad);
  const halo = sv("circle", { r: 15, fill: "rgba(79,209,197,.18)" }, pad);
  const dot = sv("circle", { r: 8, fill: "var(--w-cyan)", stroke: "var(--w-card)", "stroke-width": 2, style: "cursor:grab" }, pad);
  const pRead = el("div", { class: "st-read" }, pP);
  el("div", { class: "st-note", text: "Drag the point anywhere in the piece: its sine curve follows on the sinogram. When the curve lies on a bright trace, the point is a grain." }, pP);

  // ---------------------------------------------------------------- drawing
  const N = Math.round(2 * H / c.pixel_mm), pv = c.preview;
  const pvRaw = pv ? u8(pv.raw) : null, pvFine = pv ? u8(pv.fine) : null;
  function paint(d, n) {
    cvS.width = n; cvS.height = A;
    const g = cvS.getContext("2d"), im = g.createImageData(n, A);
    for (let k = 0; k < A; k++) for (let x = 0; x < n; x++) {
      const [R, G, B] = mag(d[k * n + x] / 255), i = 4 * ((A - 1 - k) * n + x);
      im.data[i] = R; im.data[i + 1] = G; im.data[i + 2] = B; im.data[i + 3] = 255;
    }
    g.putImageData(im, 0, 0);
  }
  function drawPreview(y) {          // the lighter copy of the row at height y, while the line moves
    if (!pv) return;
    const r = Math.min(N - 1, Math.max(0, Math.round(y / c.pixel_mm + (N - 1) / 2)));
    const j = Math.min(pv.ny - 1, Math.floor(r / pv.ky)), sz = A * pv.nx;
    paint((bFine.classList.contains("on") ? pvFine : pvRaw).subarray(j * sz, (j + 1) * sz), pv.nx);
    sRead.innerHTML = `${A} angles, one every ${+step.toFixed(2)}° · <span class='st-busy'>preview</span>`;
  }
  let row = null;
  function drawSino() {
    const r = model.get("row");
    if (!r || !r.raw) return;
    row = r;
    if (Math.abs(r.y - model.get("y")) > 1e-6) { drawPreview(model.get("y")); return; }
    paint(u8(bFine.classList.contains("on") ? r.fine : r.raw), r.n);
    sRead.innerHTML = `${A} angles, one every ${+step.toFixed(2)}° · row at y = ${r.y.toFixed(2)} mm`;
  }
  function drawPoint() {
    const x = model.get("x"), z = model.get("z");
    dot.setAttribute("cx", sx(x)); dot.setAttribute("cy", sz(z));
    halo.setAttribute("cx", sx(x)); halo.setAttribute("cy", sz(z));
    shadow.setAttribute("x1", sx(x)); shadow.setAttribute("x2", sx(x));
    shadow.setAttribute("y1", sz(z)); shadow.setAttribute("y2", sz(Z0 - 0.15));
    const on = bCurve.classList.contains("on");
    const pts = [];
    for (let k = 0; k <= 120; k++) {
      const t = tLo + (tHi - tLo) * k / 120, r = t * Math.PI / 180;
      const xp = x * Math.cos(r) + z * Math.sin(r);
      pts.push(`${50 + 50 * xp / H},${100 - 100 * k / 120}`);
    }
    curve.setAttribute("points", pts.join(" "));
    curve.style.display = on ? "" : "none";
    [0, 90].forEach((t, i) => {
      const r = t * Math.PI / 180, xp = x * Math.cos(r) + z * Math.sin(r);
      dots[i].setAttribute("cx", 50 + 50 * xp / H); dots[i].setAttribute("cy", 100 - 100 * (t - tLo) / (tHi - tLo));
      dots[i].style.display = on && t >= tLo && t <= tHi ? "" : "none";
    });
    pRead.innerHTML = `x = <b>${x.toFixed(2)} mm</b> &nbsp; z = <b>${z.toFixed(2)} mm</b>`;
  }
  function drawY() {
    const y = model.get("y"), f = 100 * (H - y) / (2 * H);
    yLine.setAttribute("y1", f); yLine.setAttribute("y2", f);
    yBand.setAttribute("y", f - 1.5);
    yRead.innerHTML = `height y = <b>${y.toFixed(2)} mm</b>` + (model.get("busy") ? " <span class='st-busy'>reading…</span>" : "");
  }

  // ---------------------------------------------------------------- dragging
  function dragOn(target, move, end) {
    let on = false;
    target.addEventListener("pointerdown", (ev) => { on = true; target.setPointerCapture(ev.pointerId); move(ev); ev.preventDefault(); });
    target.addEventListener("pointermove", (ev) => { if (on) move(ev); });
    const stop = () => { if (on) { on = false; if (end) end(); } };
    target.addEventListener("pointerup", stop); target.addEventListener("pointercancel", stop);
  }
  dragOn(pad, (ev) => {
    const r = pad.getBoundingClientRect(), k = W / r.width;
    const x = ((ev.clientX - r.left) * k - W / 2) * (2 * X0) / (W - 30);
    const z = -((ev.clientY - r.top) * k - Hh / 2) * (2 * Z0) / (Hh - 20);
    model.set("x", q(x, -c.piece_hw, c.piece_hw, 0.025)); model.set("z", q(z, -c.piece_hd, c.piece_hd, 0.025));
    drawPoint();
  }, () => model.save_changes());
  let yLocal = model.get("y");
  dragOn(ovR, (ev) => {
    const r = ovR.getBoundingClientRect();
    yLocal = q(H - 2 * H * (ev.clientY - r.top) / r.height, -H, H, c.pixel_mm);
    model.set("y", yLocal); drawY(); drawPreview(yLocal);
  }, () => model.save_changes());          // the exact row is asked when the line is let go
  bTask.onclick = () => { if (yTask == null) return; model.set("y", yTask); drawY(); drawPreview(yTask); model.save_changes(); };

  bFine.classList.toggle("on", !!c.fine); bCurve.classList.add("on");
  bFine.onclick = () => { bFine.classList.toggle("on"); drawSino(); model.set("fine", bFine.classList.contains("on")); model.save_changes(); };
  bCurve.onclick = () => { bCurve.classList.toggle("on"); drawPoint(); };
  model.on("change:row", drawSino);
  model.on("change:x", drawPoint); model.on("change:z", drawPoint);
  model.on("change:y", drawY); model.on("change:busy", drawY);
  drawSino(); drawPoint(); drawY();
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
