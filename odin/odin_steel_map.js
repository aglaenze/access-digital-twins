// The map bench of the steel modules (experiments/steel_strain, module 5, kit.map_bench). A · the transmission image
// of the specimen (the student's counts without load) with the three regions of the fits; clicking a region opens
// its strain (fitted on the student's files). Before an end is opened, the student predicts its strain on B. B · the
// strain against the stress of each region; the student turns a line through zero (dragging its end), reads its
// slope and ν = −slope × E, then fits it. ctx: image {x, y, T}, regions {name: box, A, e, de, sigma, lam, lam0}, F, E.
// state: open {region: true}, pred (ε of an end predicted, 10⁻³), slope (10⁻³ per 100 MPa), fitted.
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
  const st = Object.assign({ open: {}, pred: null, slope: -0.05, fitted: false }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Where is it strained? · the map, then strain against stress" }, root);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your specimen (transmission without load) and its three regions" }, pA);
  const gA = sv("svg", { viewBox: "0 0 480 300", class: "stl-svg", style: "max-width:480px" }, pA);
  el("div", { class: "stl-cap", html: "Click a region to open its strain, fitted on your files. Colors: blue = shorter along the beam (ε &lt; 0)." }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Strain along the beam against stress along the force" }, pB);
  const gB = sv("svg", { viewBox: "0 0 460 300", class: "stl-svg", style: "max-width:460px;touch-action:none" }, pB);
  const rowP = el("div", { class: "stl-row" }, pB);
  const pl = el("span", { class: "stl-l", text: "your prediction for an end" }, rowP);
  const pr = el("input", { type: "range", min: "-2", max: "0.5", step: "0.01", value: st.pred == null ? "0" : String(st.pred), class: "stl-range" }, rowP);
  const pV = el("b", { class: "stl-v" }, rowP);
  const pGo = el("button", { class: "stl-seg", text: "Keep it" }, rowP);
  const read = el("div", { class: "stl-read" }, pB);
  const rowF = el("div", { class: "stl-row" }, pB);
  const fitB = el("button", { class: "stl-go", text: "Fit the line" }, rowF);
  const say = el("div", { class: "stl-fb" }, pB);

  // A: the image
  const img = c.image, nx = img.x.length - 1, ny = img.y.length - 1;
  const cv = document.createElement("canvas"); cv.width = nx; cv.height = ny;
  const cx = cv.getContext("2d"), id = cx.createImageData(nx, ny);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const v = Math.max(0, Math.min(1, img.T[j][i] / 1.2)) * 255, k = 4 * ((ny - 1 - j) * nx + i);
    id.data[k] = id.data[k + 1] = id.data[k + 2] = v; id.data[k + 3] = 255;
  }
  cx.putImageData(id, 0, 0);
  const url = cv.toDataURL();
  const ax0 = 30, ax1 = 470, ay0 = 10, ay1 = 270;
  const xA = (x) => ax0 + (ax1 - ax0) * (x - img.x[0]) / (img.x[nx] - img.x[0]);
  const yA = (y) => ay1 - (ay1 - ay0) * (y - img.y[0]) / (img.y[ny] - img.y[0]);
  const col = (e) => { const a = Math.max(-1, Math.min(1, e * 1e3 / 1.2)); return a < 0 ? `rgba(31,111,178,${0.25 + 0.6 * -a})` : `rgba(179,38,30,${0.25 + 0.6 * a})`; };
  const ends = ["left end", "right end"];

  function drawA() {
    gA.innerHTML = "";
    sv("image", { href: url, x: ax0, y: ay0, width: ax1 - ax0, height: ay1 - ay0, preserveAspectRatio: "none", style: "image-rendering:pixelated" }, gA);
    for (const [name, r] of Object.entries(c.regions)) {
      const [x0, x1, y0, y1] = r.box, o = st.open[name];
      const g = sv("g", { style: "cursor:pointer", "data-r": name }, gA);
      sv("rect", { x: xA(x0), y: yA(y1), width: xA(x1) - xA(x0), height: yA(y0) - yA(y1), fill: o ? col(r.e) : "rgba(242,194,48,0.18)", stroke: o ? "#1B1F24" : "#F2C230", "stroke-width": 2 }, g);
      const tx = (xA(x0) + xA(x1)) / 2, ty = (yA(y0) + yA(y1)) / 2;
      sv("rect", { x: tx - 46, y: ty - 22, width: 92, height: 44, rx: 6, fill: "rgba(255,255,255,0.85)" }, g);
      sv("text", { x: tx, y: ty - 6, "text-anchor": "middle", style: "font-size:11.5px;fill:#1B1F24;font-weight:700", text: name }, g);
      sv("text", { x: tx, y: ty + 12, "text-anchor": "middle", style: "font-size:11.5px;fill:#1B1F24", text: o ? `${(r.e * 1e3).toFixed(2)} ± ${(r.de * 1e3).toFixed(2)} ‰` : "click to open" }, g);
    }
    sv("text", { x: (ax0 + ax1) / 2, y: 292, "text-anchor": "middle", class: "stl-tk", text: `x (mm) · the force pulls along x: ${c.F} kN` }, gA);
  }

  // B: strain against stress
  const L = 56, R = 440, T = 14, B = 250, s0 = 0, s1 = 700, e0 = -1.6, e1 = 0.4;
  const X = (s) => L + (R - L) * (s - s0) / (s1 - s0), Y = (e) => B - (B - T) * (e - e0) / (e1 - e0);
  let dragging = false;
  function fitLine() {
    let sw = 0, sxy = 0;
    for (const r of Object.values(c.regions)) { const w = 1 / (r.de * 1e3) ** 2; sw += w * r.sigma * r.sigma; sxy += w * r.sigma * r.e * 1e3; }
    return { a: sxy / sw, da: 1 / Math.sqrt(sw) };              // 10⁻³ per MPa
  }
  function drawB() {
    gB.innerHTML = "";
    for (let e = e0; e <= e1 + 1e-9; e += 0.4) {
      sv("line", { x1: L, x2: R, y1: Y(e), y2: Y(e), stroke: Math.abs(e) < 1e-9 ? "var(--w-line2)" : "var(--w-grid)" }, gB);
      sv("text", { x: L - 6, y: Y(e) + 4, "text-anchor": "end", class: "stl-tk", text: Math.abs(e) < 1e-9 ? "0" : e.toFixed(1) }, gB);
    }
    for (let s = 0; s <= 700; s += 100) sv("text", { x: X(s), y: B + 16, "text-anchor": "middle", class: "stl-tk", text: s }, gB);
    sv("text", { x: (L + R) / 2, y: B + 38, "text-anchor": "middle", class: "stl-ax", text: "stress σ along the force (MPa)" }, gB);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "strain ε along the beam (10⁻³)" }, gB);
    // the student's line through zero
    const sl = st.slope / 100;                                   // 10⁻³ per MPa
    sv("line", { x1: X(0), y1: Y(0), x2: X(650), y2: Y(sl * 650), stroke: "var(--w-orange)", "stroke-width": 2.5 }, gB);
    const hd = sv("circle", { cx: X(650), cy: Y(sl * 650), r: 8, fill: "var(--w-orange)", style: "cursor:ns-resize" }, gB);
    hd.setAttribute("data-h", "1");
    if (st.fitted) {
      const f = fitLine();
      sv("line", { x1: X(0), y1: Y(0), x2: X(700), y2: Y(f.a * 700), stroke: "var(--w-blue)", "stroke-width": 2, "stroke-dasharray": "6 4" }, gB);
    }
    if (st.pred != null) {
      const s = c.regions["left end"].sigma;
      sv("circle", { cx: X(s), cy: Y(st.pred), r: 6, fill: "none", stroke: "var(--w-blue)", "stroke-width": 2 }, gB);
      sv("text", { x: X(s) - 10, y: Y(st.pred) - 10, "text-anchor": "end", class: "stl-tk", fill: "var(--w-blue)", text: "your prediction" }, gB);
    }
    for (const [name, r] of Object.entries(c.regions)) {
      if (!st.open[name]) continue;
      const e = r.e * 1e3, d = r.de * 1e3, dx = name === "right end" ? 6 : name === "left end" ? -6 : 0;
      sv("line", { x1: X(r.sigma) + dx, x2: X(r.sigma) + dx, y1: Y(e - d), y2: Y(e + d), stroke: "var(--w-red)", "stroke-width": 1.5 }, gB);
      sv("circle", { cx: X(r.sigma) + dx, cy: Y(e), r: 4.5, fill: "var(--w-red)" }, gB);
    }
  }
  function drawText() {
    const n = Object.keys(st.open).length, endOpen = ends.some((e) => st.open[e]);
    pV.textContent = st.pred == null ? `${(+pr.value).toFixed(2)} ‰` : `${st.pred.toFixed(2)} ‰`;
    pr.disabled = pGo.disabled = st.pred != null || endOpen;
    const nu = -(st.slope / 100) * 1e-3 * c.E * 1e3;              // slope in 1/MPa × E in MPa
    read.innerHTML = `Your line: slope <b>${(st.slope / 100 * 1e3).toFixed(2)} × 10⁻⁶ per MPa</b>, so ν = −slope × E = <b>${nu.toFixed(3)}</b> (E = ${c.E} GPa).`;
    fitB.disabled = n < 3;
    if (!st.open.middle) todo.innerHTML = "Open the <b>middle</b> first (click it in A): your strain of module 4.";
    else if (st.pred == null && !endOpen) todo.innerHTML = "<b>Predict before you open an end.</b> Each end is 9.8 mm wide instead of about 6.5. Set the strain you expect there with the slider under B (‰ = 10⁻³), and <b>keep it</b>.";
    else if (n < 3) todo.innerHTML = "Now open both <b>ends</b> in A: are they where you predicted?";
    else if (!st.fitted) todo.innerHTML = "Three points. Hooke and Poisson say ε = −(ν / E) σ: a line through zero. <b>Drag the orange dot</b> to turn your line through the points, read ν, then <b>fit the line</b>.";
    else todo.innerHTML = "The dashed blue line is the fit: each point weighted by its error bar (1 / error²).";
    if (st.fitted) {
      const f = fitLine(), nuf = -f.a * 1e-3 * c.E * 1e3, dnu = f.da * 1e-3 * c.E * 1e3;
      say.className = "stl-fb";
      say.innerHTML = `Fitted: slope ${(f.a * 1e3).toFixed(2)} ± ${(f.da * 1e3).toFixed(2)} × 10⁻⁶ per MPa, so <b>ν = ${nuf.toFixed(2)} ± ${dnu.toFixed(2)}</b>.`;
    } else say.innerHTML = "";
  }
  function draw() { drawA(); drawB(); drawText(); }
  gA.addEventListener("click", (ev) => {
    const t = ev.target.closest("[data-r]");
    if (!t) return;
    const name = t.getAttribute("data-r");
    if (name !== "middle" && !st.open.middle) return;
    if (ends.includes(name) && st.pred == null) { todo.innerHTML = "<b>Predict first</b>: set the strain you expect at an end with the slider under B, and keep it."; return; }
    st.open = Object.assign({}, st.open, { [name]: true }); save(); draw();
  });
  pr.oninput = () => { pV.textContent = `${(+pr.value).toFixed(2)} ‰`; };
  pGo.onclick = () => { st.pred = +pr.value; save(); draw(); };
  gB.addEventListener("pointerdown", (ev) => { if (ev.target.getAttribute("data-h")) { dragging = true; gB.setPointerCapture(ev.pointerId); } });
  gB.addEventListener("pointermove", (ev) => {
    if (!dragging) return;
    const r = gB.getBoundingClientRect(), py = (ev.clientY - r.top) * 300 / r.height;
    const e = e0 + (B - py) / (B - T) * (e1 - e0);
    st.slope = Math.round(Math.max(-0.3, Math.min(0.05, e / 650 * 100)) * 10000) / 10000;
    drawB(); drawText();
  });
  gB.addEventListener("pointerup", () => { if (dragging) { dragging = false; save(); } });
  fitB.onclick = () => { st.fitted = true; save(); draw(); };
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
