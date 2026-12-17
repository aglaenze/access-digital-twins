// The load bench of the steel modules (experiments/steel_strain, module 1, kit.load_bench). A · the specimen as the
// beam sees it, in the load frame: the student first clicks where the steel is pulled hardest, then the force
// slider colors each slice by how hard it is pulled (relative, no numbers: the questions compute them). Hovering
// the specimen reads the width and the cross-section A of the slice under the pointer. B · a little cube of the
// lattice at that point, its deformation magnified: stretched along the force (x), squeezed across it, also along
// the beam (z). Model ctx: wide, narrow, half, thick (mm), fmax (kN), E (GPa), nu. state: pred (x clicked), F, x.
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

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ pred: null, F: 0, x: 0 }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  const D = (c.wide - c.narrow) / 2, R = (c.half * c.half + D * D) / (2 * D);
  const h = (x) => (Math.abs(x) < c.half ? c.narrow + 2 * (R - Math.sqrt(R * R - x * x)) : c.wide);
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The load frame · where is the steel pulled hardest?" }, root);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);

  // ------------------------------------------------------------------ A: the specimen
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The specimen, as the beam sees it (x, y)" }, pA);
  const todo = el("div", { class: "stl-todo" }, pA);
  const gA = sv("svg", { viewBox: "0 0 560 278", class: "stl-svg", style: "max-width:560px" }, pA);
  const rowF = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "force F" }, rowF);
  const fr = el("input", { type: "range", min: "0", max: String(c.fmax), step: "0.05", value: String(st.F), class: "stl-range" }, rowF);
  const fV = el("b", { class: "stl-v" }, rowF);
  const read = el("div", { class: "stl-read" }, pA);
  const sayA = el("div", { class: "stl-fb" }, pA);

  // ------------------------------------------------------------------ B: the lattice
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The atoms at the point under the pointer" }, pB);
  const gB = sv("svg", { viewBox: "0 0 300 330", class: "stl-svg", style: "max-width:300px" }, pB);
  el("div", { class: "stl-cap", html: `Deformation drawn <b>${c.mag} times</b> larger than it is. Top: seen by the beam (x, y). Bottom: seen from above (x, z), the beam going up the page through the thickness.` }, pB);

  const S = 20, X0 = 280, Y0 = 136;                         // 20 px per mm
  const px = (x) => X0 + S * x, py = (y) => Y0 - S * y;
  const xmin = -12, xmax = 12, step = 0.2;
  const outline = () => {
    let d = "";
    for (let x = xmin; x <= xmax + 1e-9; x += step) d += (d ? " L" : "M") + `${px(x).toFixed(1)} ${py(h(x) / 2).toFixed(1)}`;
    for (let x = xmax; x >= xmin - 1e-9; x -= step) d += ` L${px(x).toFixed(1)} ${py(-h(x) / 2).toFixed(1)}`;
    return d + " Z";
  };
  const sig = (x, F) => (F * 1e3) / (h(x) * c.thick);         // MPa
  const sigMax = sig(0, c.fmax);

  function drawA() {
    gA.innerHTML = "";
    const F = +fr.value;
    // the grips of the frame
    for (const s of [-1, 1]) {
      sv("rect", { x: s < 0 ? px(-14.6) : px(12), y: py(6.2), width: S * 2.6, height: S * 12.4, rx: 4, fill: "var(--w-salt)", opacity: 0.55 }, gA);
      sv("text", { x: s < 0 ? px(-13.3) : px(13.3), y: 274, "text-anchor": "middle", class: "stl-tk", text: "grip" }, gA);
    }
    const clip = sv("clipPath", { id: "sbclip" }, gA);
    sv("path", { d: outline() }, clip);
    const body = sv("g", { "clip-path": "url(#sbclip)" }, gA);
    sv("rect", { x: px(xmin), y: py(5), width: S * 24, height: S * 10, fill: "var(--w-field)" }, body);
    if (st.pred != null && F > 0) {
      for (let x = xmin; x < xmax; x += step) {
        const a = Math.pow(sig(x + step / 2, F) / sigMax, 3);   // (cubed: the middle stands out)
        sv("rect", { x: px(x), y: py(5), width: S * step + 0.6, height: S * 10, fill: "var(--w-red)", opacity: (0.08 + 0.85 * a).toFixed(3) }, body);
      }
    }
    sv("path", { d: outline(), fill: "none", stroke: "var(--w-text2)", "stroke-width": 1.4 }, gA);
    // the force
    const len = 8 + 46 * F / c.fmax;
    for (const s of [-1, 1]) {
      const x1 = s < 0 ? px(-14.6) - 4 : px(14.6) + 4;
      if (F > 0) {
        sv("line", { x1, x2: x1 + s * len, y1: Y0, y2: Y0, stroke: "var(--w-orange)", "stroke-width": 3 }, gA);
        sv("path", { d: `M${x1 + s * (len + 8)} ${Y0} l${-s * 10} -6 l0 12 Z`, fill: "var(--w-orange)" }, gA);
      }
    }
    sv("text", { x: 280, y: 16, "text-anchor": "middle", class: "stl-t", text: F > 0 ? `the frame pulls each grip with F = ${F.toFixed(2)} kN` : "no force yet" }, gA);
    // the scale bar and the beam
    sv("line", { x1: px(-11), x2: px(-6), y1: 258, y2: 258, stroke: "var(--w-text2)", "stroke-width": 2 }, gA);
    sv("text", { x: px(-8.5), y: 272, "text-anchor": "middle", class: "stl-tk", text: "5 mm" }, gA);
    // the axes (her remark of 2026-12-17: which way are we looking?): x along the force, y up, z the beam, toward you
    const ox = px(3.2), oy = 262;
    sv("line", { x1: ox, x2: ox + 30, y1: oy, y2: oy, stroke: "var(--w-text)", "stroke-width": 1.6 }, gA);
    sv("path", { d: `M${ox + 36} ${oy} l-8 -4 l0 8 Z`, fill: "var(--w-text)" }, gA);
    sv("text", { x: ox + 40, y: oy + 4, class: "stl-tk", text: "x" }, gA);
    sv("line", { x1: ox, x2: ox, y1: oy, y2: oy - 26, stroke: "var(--w-text)", "stroke-width": 1.6 }, gA);
    sv("path", { d: `M${ox} ${oy - 32} l-4 8 l8 0 Z`, fill: "var(--w-text)" }, gA);
    sv("text", { x: ox - 10, y: oy - 24, "text-anchor": "end", class: "stl-tk", text: "y" }, gA);
    sv("circle", { cx: ox, cy: oy, r: 7, fill: "var(--w-card)", stroke: "var(--w-beam)", "stroke-width": 2 }, gA);
    sv("circle", { cx: ox, cy: oy, r: 2, fill: "var(--w-beam)" }, gA);
    sv("text", { x: ox + 52, y: oy + 4, class: "stl-tk", text: "z: the beam, toward you" }, gA);
    if (st.pred != null) {
      sv("line", { x1: px(st.pred), x2: px(st.pred), y1: py(5.6), y2: py(-5.6), stroke: "var(--w-blue)", "stroke-width": 2, "stroke-dasharray": "5 3" }, gA);
      sv("text", { x: px(st.pred), y: py(-6.3), "text-anchor": "middle", class: "stl-t", fill: "var(--w-blue)", text: "your guess" }, gA);
    }
    // the point read
    sv("line", { x1: px(st.x), x2: px(st.x), y1: py(h(st.x) / 2), y2: py(-h(st.x) / 2), stroke: "var(--w-hl)", "stroke-width": 2 }, gA);
    fV.textContent = `${F.toFixed(2)} kN`;
    const A = h(st.x) * c.thick;
    read.innerHTML = `At x = <b>${st.x.toFixed(1)} mm</b>: width <b>${h(st.x).toFixed(2)} mm</b> × thickness <b>${c.thick} mm</b>, cross-section A = <b>${A.toFixed(1)} mm²</b>. Force F = <b>${F.toFixed(2)} kN</b>.`;
    if (st.pred == null) {
      todo.innerHTML = "<b>First, a guess.</b> The frame pulls both ends with the same force. <b>Click on the specimen</b> where you think the steel is pulled hardest.";
      sayA.innerHTML = ""; sayA.className = "stl-fb";
    } else if (F === 0) {
      todo.innerHTML = "Now <b>pull</b>: move the force F. The color shows how hard each slice of the steel is pulled (darker red: harder).";
    } else {
      todo.innerHTML = "Move the pointer along the specimen: <b>A</b> gives the cross-section under it, <b>B</b> what the atoms there do.";
      const ok = Math.abs(st.pred) < c.half * 0.5;
      sayA.className = "stl-fb " + (ok ? "ok" : "no");
      sayA.innerHTML = ok ? "Right: the whole force crosses every slice, and the middle slices have the smallest cross-section, so each square millimeter of them carries the most."
        : "Not there: the whole force F crosses <b>every</b> slice of the specimen, the wide ends as the narrow middle. Which slice has the least steel to carry it?";
    }
  }

  function drawB() {
    gB.innerHTML = "";
    const F = +fr.value, s = sig(st.x, F) * 1e6;            // Pa
    const ex = s / (c.E * 1e9), et = -c.nu * ex;
    const k = c.mag;
    const boxes = [
      { y: 18, lab: "seen by the beam", ax: ["x (force)", "y"], a: ex, b: et, beam: false },
      { y: 184, lab: "seen from above", ax: ["x (force)", "z (beam)"], a: ex, b: et, beam: true },
    ];
    for (const B of boxes) {
      const cx = 150, cy = B.y + 70, n = 4, sp0 = 22;
      const sx = sp0 * (1 + k * B.a), sy = sp0 * (1 + k * B.b);
      sv("text", { x: 12, y: B.y + 4, class: "stl-t", text: B.lab }, gB);
      // the undeformed cell, dashed
      sv("rect", { x: cx - 2 * sp0, y: cy - 2 * sp0, width: 4 * sp0, height: 4 * sp0, fill: "none", stroke: "var(--w-line2)", "stroke-dasharray": "3 3" }, gB);
      for (let i = 0; i <= n; i++) for (let j = 0; j <= n; j++) {
        sv("circle", { cx: cx + (i - 2) * sx, cy: cy + (j - 2) * sy, r: 4, fill: B.beam && j % 1 === 0 ? "var(--w-text2)" : "var(--w-text2)" }, gB);
      }
      if (B.beam) {
        for (let j = 0; j <= n; j++) sv("line", { x1: cx - 2 * sx - 10, x2: cx + 2 * sx + 10, y1: cy + (j - 2) * sy, y2: cy + (j - 2) * sy, stroke: "var(--w-blue)", "stroke-width": 1.2, opacity: 0.7 }, gB);
        sv("line", { x1: 268, x2: 268, y1: cy + 62, y2: cy - 62, stroke: "var(--w-beam)", "stroke-width": 4 }, gB);
        sv("path", { d: `M268 ${cy - 70} l-6 10 l12 0 Z`, fill: "var(--w-beam)" }, gB);
        sv("text", { x: 258, y: cy + 74, "text-anchor": "end", class: "stl-tk", text: "beam" }, gB);
        sv("text", { x: 288, y: B.y + 4, "text-anchor": "end", class: "stl-tk", fill: "var(--w-blue)", text: "blue: planes facing the beam" }, gB);
      }
      sv("text", { x: cx, y: cy + 2 * sp0 + 30 + (B.beam ? 0 : 0), "text-anchor": "middle", class: "stl-tk", text: B.ax[0] + " →" }, gB);
      sv("text", { x: 26, y: cy + 4, "text-anchor": "middle", class: "stl-tk", text: B.ax[1] }, gB);
    }
  }

  gA.addEventListener("click", (ev) => {
    if (st.pred != null) return;
    const r = gA.getBoundingClientRect(), x = ((ev.clientX - r.left) * 560 / r.width - X0) / S;
    if (x < xmin || x > xmax) return;
    st.pred = Math.round(x * 10) / 10; st.x = st.pred; save(); draw();
  });
  gA.addEventListener("mousemove", (ev) => {
    const r = gA.getBoundingClientRect(), x = ((ev.clientX - r.left) * 560 / r.width - X0) / S;
    if (x < xmin || x > xmax) return;
    st.x = Math.round(x * 10) / 10; draw();
  });
  gA.addEventListener("mouseleave", save);
  function draw() { drawA(); drawB(); }
  fr.oninput = () => { st.F = +fr.value; draw(); };
  fr.onchange = save;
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
