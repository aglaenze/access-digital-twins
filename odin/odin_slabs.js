// The bench of the slabs (kit.slab_lab, her remark of 2026-12-09: as sophisticated as the control room): offcuts of
// the same rock, sawn into slabs; the student puts one in the beam (a click on the rack), measures its transmission
// (Python computes it: the true Σ never reaches the page), and the points go on a plot in T or in ln T, where a line
// through 0 can be turned by hand to read its slope.
// Her choice of 2026-12-14: the slabs are STACKED in the holder (several of each thickness, up to STACK_MAX mm), so
// that ΣL reaches 1 to 2 and the curve of T = exp(−Σ L) shows (with single slabs of 0.5 to 6 mm, ΣL ≤ 0.3 and the
// points looked aligned: 0.005 from a line). A click on the rack adds a slab, a click on a slab of the holder takes it
// out. Model "stack": the thicknesses in the holder (mm); Python measures T of their sum.
const STACK_MAX = 40;
const PX_MM = 4;                                   // the holder: 4 px per mm of rock
const round2 = v => Math.round(v * 100) / 100;
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, parent = null, svg = false) {
  const e = svg ? document.createElementNS(NS, tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const sv = (t, a, p) => el(t, a, p, true);

function render({ model, el: root }) {
  const slabs = model.get("slabs");
  let scale = model.get("scale") || "lin", slope = model.get("slope") || 0;
  root.classList.add("sb");

  // ------------------------------------------------------------ the bench
  const top = el("div", { class: "sb-p" }, root);
  el("div", { class: "sb-h", text: "ODIN · the slabs of the Mars team · seen from above" }, top);
  const S = sv("svg", { viewBox: "0 0 1000 266", class: "sb-svg" }, top);
  const defs = sv("defs", {}, S);
  const g1 = sv("radialGradient", { id: "sbsrc" }, defs);
  sv("stop", { offset: "0", "stop-color": "var(--w-acc-ink)" }, g1); sv("stop", { offset: "1", "stop-color": "var(--w-hl)", "stop-opacity": "0" }, g1);
  const g2 = sv("linearGradient", { id: "sbbeam", x1: 0, x2: 1 }, defs);
  sv("stop", { offset: "0", "stop-color": "var(--w-hl)", "stop-opacity": ".55" }, g2); sv("stop", { offset: "1", "stop-color": "var(--w-hl)", "stop-opacity": ".25" }, g2);
  sv("circle", { cx: 55, cy: 110, r: 42, fill: "url(#sbsrc)", class: "sb-pulse" }, S);
  sv("circle", { cx: 55, cy: 110, r: 9, fill: "var(--w-beam)" }, S);
  sv("text", { x: 55, y: 175, class: "sb-lab", "text-anchor": "middle" }, S).textContent = "neutrons";
  const HX0 = 420, HX1 = HX0 + STACK_MAX * PX_MM + 24;       // the holder, long enough for STACK_MAX mm
  sv("rect", { x: 70, y: 82, width: HX0 - 68, height: 56, fill: "url(#sbbeam)" }, S);
  for (let i = 0; i < 8; i++) sv("line", { x1: 90 + 40 * i, y1: 92 + (i % 3) * 18, x2: 110 + 40 * i, y2: 92 + (i % 3) * 18, class: "sb-flow" }, S);
  // the holder and the stack of slabs in the beam
  sv("rect", { x: HX0, y: 60, width: HX1 - HX0, height: 100, rx: 6, fill: "var(--w-btn)", stroke: "var(--w-line2)" }, S);
  const inBeam = sv("g", {}, S);
  const holdLab = sv("text", { x: (HX0 + HX1) / 2, y: 52, class: "sb-lab", "text-anchor": "middle" }, S);
  // after the stack: the beam dimmed by T
  const after = sv("rect", { x: HX1, y: 82, width: 852 - HX1, height: 56, fill: "var(--w-hl)", opacity: .3, class: "sb-tr" }, S);
  for (let i = 0; i < 3; i++) sv("line", { x1: HX1 + 18 + 46 * i, y1: 92 + (i % 3) * 18, x2: HX1 + 40 + 46 * i, y2: 92 + (i % 3) * 18, class: "sb-flow" }, S);
  sv("rect", { x: 852, y: 56, width: 16, height: 108, fill: "var(--w-green)", opacity: .85 }, S);
  sv("text", { x: 860, y: 182, class: "sb-lab", "text-anchor": "middle" }, S).textContent = "camera";
  const tBig = sv("text", { x: 760, y: 214, class: "sb-big", "text-anchor": "middle" }, S);
  // the rack: the slabs to choose
  sv("text", { x: 120, y: 214, class: "sb-lab" }, S).textContent = "the rack (several of each): click a slab to add it to the stack";
  const rack = sv("g", {}, S);
  slabs.forEach((L, i) => {
    const g = sv("g", { class: "sb-slab", "data-l": L }, rack);
    const x = 120 + i * 46;
    sv("rect", { x, y: 222, width: 38, height: 22, rx: 4, class: "sb-chip" }, g);
    sv("rect", { x: x + 19 - Math.max(1.5, 2.2 * L) / 2, y: 226, width: Math.max(1.5, 2.2 * L), height: 14, fill: "#A0703F" }, g);
    sv("text", { x: x + 19, y: 260, class: "sb-tick", "text-anchor": "middle" }, g).textContent = `${L} mm`;
    g.onclick = () => {
      const st = model.get("stack") || [];
      if (total(st) + L > STACK_MAX + 1e-9) { full = true; draw(); return; }
      setStack([...st, L]);
    };
  });

  // ------------------------------------------------------------ controls and the plot
  const row = el("div", { class: "sb-row" }, root);
  const left = el("div", { class: "sb-p" }, row);
  el("div", { class: "sb-h", text: "Measure" }, left);
  const selLab = el("div", { class: "sb-sel" }, left);
  const empty = el("button", { class: "sb-b", text: "Empty the holder" }, left);
  const go = el("button", { class: "sb-go", text: "▶ MEASURE T" }, left);
  const bar = el("div", { class: "sb-bar" }, left); const fill = el("div", {}, bar);
  const tbl = el("div", { class: "sb-tbl" }, left);
  const clr = el("button", { class: "sb-b", text: "Clear my points" }, left);
  const right = el("div", { class: "sb-p" }, row);
  el("div", { class: "sb-h", text: "Your points" }, right);
  const seg = el("div", { class: "sb-seg" }, right);
  const bT = el("button", { text: "T" }, seg), bL = el("button", { text: "ln T" }, seg);
  const P = sv("svg", { viewBox: "0 0 560 330", class: "sb-svg" }, right);
  const note = el("div", { class: "sb-note" }, right);

  const X0 = 62, X1 = 540, Y0 = 290, Y1 = 16;
  let LMAX = 6.5, LO = -0.4, HI = 0.02;          // the ranges of the plot, from the points (set in draw)
  const xs = L => X0 + L / LMAX * (X1 - X0);
  const total = st => round2(st.reduce((a, b) => a + b, 0));
  let full = false;
  function setStack(st) { full = false; model.set("stack", st); model.save_changes(); draw(); }
  empty.onclick = () => setStack([]);
  function axes(lo, hi, lab, top) {               // ticks: lo to top (1 or 0) in 4 round steps; hi a little above
    const ys = v => Y0 - (v - lo) / (hi - lo) * (Y0 - Y1);
    sv("rect", { x: X0, y: Y1, width: X1 - X0, height: Y0 - Y1, fill: "var(--w-field)", stroke: "var(--w-line2)" }, P);
    const step = LMAX <= 8 ? 1 : LMAX <= 22 ? 2 : 5;
    for (let L = 0; L <= LMAX; L += step) {
      sv("line", { x1: xs(L), x2: xs(L), y1: Y1, y2: Y0, stroke: "var(--w-line)" }, P);
      sv("text", { x: xs(L), y: Y0 + 16, class: "sb-tick", "text-anchor": "middle" }, P).textContent = L;
    }
    for (let k = 0; k <= 4; k++) {
      const v = lo + (top - lo) * k / 4;
      sv("line", { x1: X0, x2: X1, y1: ys(v), y2: ys(v), stroke: "var(--w-line)" }, P);
      sv("text", { x: X0 - 6, y: ys(v) + 4, class: "sb-tick", "text-anchor": "end" }, P).textContent = (+v.toFixed(3)).toString();
    }
    sv("text", { x: (X0 + X1) / 2, y: Y0 + 34, class: "sb-axl", "text-anchor": "middle" }, P).textContent = "thickness of rock in the beam L (mm)";
    sv("text", { x: 14, y: (Y0 + Y1) / 2, class: "sb-axl", "text-anchor": "middle", transform: `rotate(-90 14 ${(Y0 + Y1) / 2})` }, P).textContent = lab;
    return ys;
  }

  function draw() {
    const pts = model.get("points") || [];
    // bench: the stack, slab by slab (a click takes one out)
    const st = model.get("stack") || [], sel = total(st);
    while (inBeam.firstChild) inBeam.firstChild.remove();
    const wid = st.reduce((a, L) => a + Math.max(2, PX_MM * L) + 1, 0);
    let x = (HX0 + HX1) / 2 - wid / 2;
    st.forEach((L, i) => {
      const w = Math.max(2, PX_MM * L);
      const r = sv("rect", { x, y: 70, width: w, height: 80, rx: 1.5, fill: "#A0703F", stroke: "#E2B988", class: "sb-in" }, inBeam);
      sv("title", {}, r).textContent = `${L} mm: click to take it out`;
      r.onclick = () => { const s2 = [...st]; s2.splice(i, 1); setStack(s2); };
      x += w + 1;
    });
    holdLab.textContent = full ? `the holder takes ${STACK_MAX} mm at most` : "slab holder: click a slab to take it out";
    const mine = pts.filter(p => Math.abs(p[0] - sel) < 1e-6);
    const tl = mine.length ? mine[mine.length - 1][1] : null;
    after.setAttribute("opacity", tl === null ? .12 : .55 * tl);
    tBig.textContent = !st.length ? "" : tl === null ? "T = ?" : `T = ${tl.toFixed(3)}`;
    selLab.innerHTML = !st.length ? "The holder is empty: click slabs on the rack."
      : `In the beam: ${st.length > 1 ? st.join(" + ") + " = " : ""}<b>${sel} mm</b> of rock`;
    go.disabled = !st.length;
    tbl.innerHTML = pts.length ? "<table><tr><th>L</th><th>T</th><th>ln T</th></tr>" + [...pts].sort((a, b) => a[0] - b[0])
      .map(p => `<tr><td>${p[0]} mm</td><td>${p[1].toFixed(3)}</td><td>${Math.log(p[1]).toFixed(3)}</td></tr>`).join("") + "</table>" : "<i>No measurement yet.</i>";
    bT.classList.toggle("on", scale === "lin"); bL.classList.toggle("on", scale === "log");
    // plot
    while (P.firstChild) P.firstChild.remove();
    const log = scale === "log";
    const lmax = Math.max(6, sel, ...pts.map(p => p[0]));
    LMAX = lmax <= 6 ? 6.5 : lmax <= 20 ? Math.ceil(lmax * 1.08 / 2) * 2 : Math.ceil(lmax * 1.05 / 5) * 5;
    const tmin = Math.min(1, ...pts.map(p => p[1]));
    if (log) { LO = -Math.max(0.4, Math.ceil((0.05 - Math.log(Math.max(tmin, 1e-3))) / 0.4) * 0.4); HI = -LO * 0.04; }
    const lo = Math.max(0, Math.min(0.8, Math.floor((tmin - 0.03) / 0.2) * 0.2));
    const ys = log ? axes(LO, HI, "ln T", 0) : axes(lo, 1 + (1 - lo) * 0.04, "transmission T", 1);
    sv("line", { x1: X0, x2: X1, y1: ys(log ? 0 : 1), y2: ys(log ? 0 : 1), stroke: "var(--w-faint)", "stroke-dasharray": "4 3" }, P);
    if (log) {                                                    // the line through 0, turned by hand
      const yEnd = ys(-slope * LMAX / 10);
      sv("line", { x1: xs(0), y1: ys(0), x2: X1, y2: Math.min(Y0 + 30, yEnd), class: "sb-fit" }, P);
      const h = sv("circle", { cx: X1 - 6, cy: Math.min(Y0, yEnd), r: 8, class: "sb-handle" }, P);
      h.addEventListener("pointerdown", e => { e.preventDefault(); dragging = true; P.setPointerCapture(e.pointerId); });
      note.innerHTML = `Drag the <b style="color:var(--w-cyan2)">handle</b> to lay the line on your points. Your line: ln T = −Σ L with <b>Σ = ${slope.toFixed(2)} cm⁻¹</b> (L in cm).`;
    } else note.innerHTML = "Switch to <b>ln T</b> to see whether your points lie on a straight line.";
    for (const [L, T] of pts) {
      const v = log ? Math.log(T) : T;
      const c = sv("circle", { cx: xs(L), cy: ys(v), r: 5.5, class: "sb-pt" }, P);
      sv("title", {}, c).textContent = `L = ${L} mm, T = ${T.toFixed(3)}, ln T = ${Math.log(T).toFixed(3)}`;
    }
  }
  let dragging = false;
  P.addEventListener("pointermove", e => {
    if (!dragging) return;
    const r = P.getBoundingClientRect(), y = (e.clientY - r.top) / r.height * 330;
    const v = LO + (Y0 - y) / (Y0 - Y1) * (HI - LO);            // ln T at L = LMAX
    slope = Math.max(0, Math.min(3, -v * 10 / LMAX));
    draw();
  });
  P.addEventListener("pointerup", () => { if (dragging) { dragging = false; model.set("slope", slope); model.save_changes(); } });
  bT.onclick = () => { scale = "lin"; model.set("scale", scale); model.save_changes(); draw(); };
  bL.onclick = () => { scale = "log"; model.set("scale", scale); model.save_changes(); draw(); };
  go.onclick = () => {
    if (go.disabled || !(model.get("stack") || []).length) return;
    go.disabled = true; fill.style.transition = "none"; fill.style.width = "0%";
    requestAnimationFrame(() => { fill.style.transition = "width 1.1s linear"; fill.style.width = "100%"; });
    setTimeout(() => { model.set("request", (model.get("request") || 0) + 1); model.save_changes(); go.disabled = false; draw(); }, 1100);
  };
  clr.onclick = () => { model.set("points", []); model.save_changes(); };
  model.on("change:points", draw);
  model.on("change:stack", draw);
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
