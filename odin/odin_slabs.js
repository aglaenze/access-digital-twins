// The bench of the slabs (kit.slab_lab, her remark of 2026-12-09: as sophisticated as the control room): offcuts of
// the same rock, sawn into slabs; the student puts one in the beam (a click on the rack), measures its transmission
// (Python computes it: the true Σ never reaches the page), and the points go on a plot in T or in ln T, where a line
// through 0 can be turned by hand to read its slope.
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
  let sel = model.get("selected") || 1.0, scale = model.get("scale") || "lin", slope = model.get("slope") || 0;
  root.classList.add("sb");

  // ------------------------------------------------------------ the bench
  const top = el("div", { class: "sb-p" }, root);
  el("div", { class: "sb-h", text: "ODIN · the slabs of the Mars team · seen from above" }, top);
  const S = sv("svg", { viewBox: "0 0 1000 266", class: "sb-svg" }, top);
  const defs = sv("defs", {}, S);
  const g1 = sv("radialGradient", { id: "sbsrc" }, defs);
  sv("stop", { offset: "0", "stop-color": "#FFF3B0" }, g1); sv("stop", { offset: "1", "stop-color": "#F2C230", "stop-opacity": "0" }, g1);
  const g2 = sv("linearGradient", { id: "sbbeam", x1: 0, x2: 1 }, defs);
  sv("stop", { offset: "0", "stop-color": "#F2C230", "stop-opacity": ".55" }, g2); sv("stop", { offset: "1", "stop-color": "#F2C230", "stop-opacity": ".25" }, g2);
  sv("circle", { cx: 55, cy: 110, r: 42, fill: "url(#sbsrc)", class: "sb-pulse" }, S);
  sv("circle", { cx: 55, cy: 110, r: 9, fill: "#FFE58A" }, S);
  sv("text", { x: 55, y: 175, class: "sb-lab", "text-anchor": "middle" }, S).textContent = "neutrons";
  sv("rect", { x: 70, y: 82, width: 420, height: 56, fill: "url(#sbbeam)" }, S);
  for (let i = 0; i < 9; i++) sv("line", { x1: 90 + 44 * i, y1: 92 + (i % 3) * 18, x2: 112 + 44 * i, y2: 92 + (i % 3) * 18, class: "sb-flow" }, S);
  // the holder and the slab in the beam
  sv("rect", { x: 488, y: 60, width: 64, height: 100, rx: 6, fill: "#1A2633", stroke: "#3A4C5E" }, S);
  const inBeam = sv("rect", { x: 510, y: 70, width: 10, height: 80, rx: 2, fill: "#A0703F", stroke: "#E2B988", class: "sb-tr" }, S);
  sv("text", { x: 520, y: 52, class: "sb-lab", "text-anchor": "middle" }, S).textContent = "slab holder";
  // after the slab: the beam dimmed by T
  const after = sv("rect", { x: 552, y: 82, width: 300, height: 56, fill: "#F2C230", opacity: .3, class: "sb-tr" }, S);
  for (let i = 0; i < 6; i++) sv("line", { x1: 570 + 46 * i, y1: 92 + (i % 3) * 18, x2: 592 + 46 * i, y2: 92 + (i % 3) * 18, class: "sb-flow" }, S);
  sv("rect", { x: 852, y: 56, width: 16, height: 108, fill: "#2FB862", opacity: .85 }, S);
  sv("text", { x: 860, y: 182, class: "sb-lab", "text-anchor": "middle" }, S).textContent = "camera";
  const tBig = sv("text", { x: 700, y: 214, class: "sb-big", "text-anchor": "middle" }, S);
  // the rack: the slabs to choose
  sv("text", { x: 120, y: 214, class: "sb-lab" }, S).textContent = "the rack: click a slab to put it in the beam";
  const rack = sv("g", {}, S);
  slabs.forEach((L, i) => {
    const g = sv("g", { class: "sb-slab", "data-l": L }, rack);
    const x = 120 + i * 46;
    sv("rect", { x, y: 222, width: 38, height: 22, rx: 4, class: "sb-chip" }, g);
    sv("rect", { x: x + 19 - Math.max(1.5, 2.2 * L) / 2, y: 226, width: Math.max(1.5, 2.2 * L), height: 14, fill: "#A0703F" }, g);
    sv("text", { x: x + 19, y: 260, class: "sb-tick", "text-anchor": "middle" }, g).textContent = `${L} mm`;
    g.onclick = () => { sel = L; model.set("selected", L); model.save_changes(); draw(); };
  });

  // ------------------------------------------------------------ controls and the plot
  const row = el("div", { class: "sb-row" }, root);
  const left = el("div", { class: "sb-p" }, row);
  el("div", { class: "sb-h", text: "Measure" }, left);
  const selLab = el("div", { class: "sb-sel" }, left);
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

  const X0 = 62, X1 = 540, Y0 = 290, Y1 = 16, LMAX = 6.5;
  const xs = L => X0 + L / LMAX * (X1 - X0);
  function axes(lo, hi, lab) {
    const ys = v => Y0 - (v - lo) / (hi - lo) * (Y0 - Y1);
    sv("rect", { x: X0, y: Y1, width: X1 - X0, height: Y0 - Y1, fill: "#0B1118", stroke: "#2E4052" }, P);
    for (let L = 0; L <= 6; L++) {
      sv("line", { x1: xs(L), x2: xs(L), y1: Y1, y2: Y0, stroke: "#1A2633" }, P);
      sv("text", { x: xs(L), y: Y0 + 16, class: "sb-tick", "text-anchor": "middle" }, P).textContent = L;
    }
    for (let k = 0; k <= 4; k++) {
      const v = lo + (hi - lo) * k / 4;
      sv("line", { x1: X0, x2: X1, y1: ys(v), y2: ys(v), stroke: "#1A2633" }, P);
      sv("text", { x: X0 - 6, y: ys(v) + 4, class: "sb-tick", "text-anchor": "end" }, P).textContent = v.toFixed(2);
    }
    sv("text", { x: (X0 + X1) / 2, y: Y0 + 34, class: "sb-axl", "text-anchor": "middle" }, P).textContent = "thickness of the slab L (mm)";
    sv("text", { x: 14, y: (Y0 + Y1) / 2, class: "sb-axl", "text-anchor": "middle", transform: `rotate(-90 14 ${(Y0 + Y1) / 2})` }, P).textContent = lab;
    return ys;
  }

  function draw() {
    const pts = model.get("points") || [];
    // bench
    inBeam.setAttribute("width", Math.max(2, 4 * sel)); inBeam.setAttribute("x", 520 - 2 * sel);
    const mine = pts.filter(p => p[0] === sel);
    const tl = mine.length ? mine[mine.length - 1][1] : null;
    after.setAttribute("opacity", tl === null ? .12 : .55 * tl);
    tBig.textContent = tl === null ? "T = ?" : `T = ${tl.toFixed(3)}`;
    rack.querySelectorAll(".sb-slab").forEach(g => g.classList.toggle("on", +g.getAttribute("data-l") === sel));
    selLab.innerHTML = `In the beam: the slab of <b>${sel} mm</b>`;
    tbl.innerHTML = pts.length ? "<table><tr><th>slab</th><th>T</th><th>ln T</th></tr>" + [...pts].sort((a, b) => a[0] - b[0])
      .map(p => `<tr><td>${p[0]} mm</td><td>${p[1].toFixed(3)}</td><td>${Math.log(p[1]).toFixed(3)}</td></tr>`).join("") + "</table>" : "<i>No measurement yet.</i>";
    bT.classList.toggle("on", scale === "lin"); bL.classList.toggle("on", scale === "log");
    // plot
    while (P.firstChild) P.firstChild.remove();
    const log = scale === "log";
    const ys = log ? axes(-0.4, 0.02, "ln T") : axes(0.7, 1.01, "transmission T");
    sv("line", { x1: X0, x2: X1, y1: ys(log ? 0 : 1), y2: ys(log ? 0 : 1), stroke: "#4E6378", "stroke-dasharray": "4 3" }, P);
    if (log) {                                                    // the line through 0, turned by hand
      const yEnd = ys(-slope * LMAX / 10);
      sv("line", { x1: xs(0), y1: ys(0), x2: X1, y2: Math.min(Y0 + 30, yEnd), class: "sb-fit" }, P);
      const h = sv("circle", { cx: X1 - 6, cy: Math.min(Y0, yEnd), r: 8, class: "sb-handle" }, P);
      h.addEventListener("pointerdown", e => { e.preventDefault(); dragging = true; P.setPointerCapture(e.pointerId); });
      note.innerHTML = `Drag the <b style="color:#5FE0F0">handle</b> to lay the line on your points. Your line: ln T = −Σ L with <b>Σ = ${slope.toFixed(2)} cm⁻¹</b> (L in cm).`;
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
    const v = -0.4 + (Y0 - y) / (Y0 - Y1) * 0.42;               // ln T at L = LMAX
    slope = Math.max(0, Math.min(3, -v * 10 / LMAX));
    draw();
  });
  P.addEventListener("pointerup", () => { if (dragging) { dragging = false; model.set("slope", slope); model.save_changes(); } });
  bT.onclick = () => { scale = "lin"; model.set("scale", scale); model.save_changes(); draw(); };
  bL.onclick = () => { scale = "log"; model.set("scale", scale); model.save_changes(); draw(); };
  go.onclick = () => {
    if (go.disabled) return;
    go.disabled = true; fill.style.transition = "none"; fill.style.width = "0%";
    requestAnimationFrame(() => { fill.style.transition = "width 1.1s linear"; fill.style.width = "100%"; });
    setTimeout(() => { model.set("request", (model.get("request") || 0) + 1); model.save_changes(); go.disabled = false; }, 1100);
  };
  clr.onclick = () => { model.set("points", []); model.save_changes(); };
  model.on("change:points", draw);
  draw();
}

export default { render };
