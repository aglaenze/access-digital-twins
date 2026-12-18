// The polarimeter bench of the magnet modules (experiments/magnet_field, module 2, kit.pol_bench). A · the setup: a
// polarizer sets the spin along +i or −i, a field (off, along x, y or z, turning the spin by φ), an analyzer passes the
// spin along j; "Measure" counts the two images N+ and N− and gives P = (N+ − N−) / (N+ + N−); a sphere shows the
// path of the spin. B · three tasks: 1 without a field (P0, the flipping ratio 22), 2 the nine elements predicted for
// a field along x, then measured, 3 a mystery field (axis and angle hidden) found with as few images as possible.
// Model "state" (Python keeps it): did0, pred (9 cells), checked, mys {axis, sign, phi}, got (cells measured),
// guess {axis, phi}, solved, images.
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
const AX = ["x", "y", "z"];
const E = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
function rotate(v, u, th) {                       // Rodrigues: v turned about the unit vector u by th
  const c = Math.cos(th), s = Math.sin(th), d = u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
  const cr = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  return [0, 1, 2].map((k) => v[k] * c + cr[k] * s + u[k] * d * (1 - c));
}
// the sense of the twin (odin_polarized.GAMMA_SIGN = −1): the spin turns by −φ about the field
const turn = (v, u, phi) => rotate(v, u, -phi);
const OPTS = ["1", "0", "cos φ", "sin φ", "−sin φ"];

function render({ model, el: root }) {
  const c = model.get("ctx");
  const P0 = c.P0, NT = 23000;
  const st = Object.assign({ did0: false, pred: Array(9).fill(null), checked: false, mys: null, got: {}, guess: { axis: null, phi: 90 }, solved: false, images: 0, tries: 0 }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "mg");
  el("div", { class: "stl-k", text: "The polarimeter · polarizer, field, analyzer" }, root);
  const set = { i: 1, s: 1, j: 1, field: "off", phi: 60 };
  let last = null;                                   // the last measurement: {i, j, Np, Nm, P}

  // ------------------------------------------------------------------ A: the setup
  const pA = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "A · The setup: set the spin, the field and the analyzer, then measure" }, pA);
  const gA = sv("svg", { viewBox: "0 0 900 230", class: "stl-svg mg-wide" }, pA);
  const ctl = el("div", { class: "mg-ctl3" }, pA);
  const seg = (parent, lab, items, get, setf) => {
    const r = el("div", { class: "stl-row" }, parent);
    el("span", { class: "stl-l", text: lab }, r);
    const bs = items.map(([t, v]) => { const b = el("button", { class: "stl-seg", text: t }, r); b.onclick = () => { setf(v); draw(); }; b._v = v; return b; });
    return () => bs.forEach((b) => b.classList.toggle("on", get() === b._v));
  };
  const c1 = el("div", {}, ctl), c2 = el("div", {}, ctl), c3 = el("div", {}, ctl);
  const updI = seg(c1, "spin in along", AX.map((a, k) => [a, k]), () => set.i, (v) => { set.i = v; });
  const updF = seg(c2, "field", [["off", "off"], ["along x", "x"], ["along y", "y"], ["along z", "z"], ["mystery", "?"]], () => set.field, (v) => { if (v === "?" && !st.checked) return; set.field = v; });
  const rowPhi = el("div", { class: "stl-row" }, c2);
  el("span", { class: "stl-l", text: "turn φ" }, rowPhi);
  const sPhi = el("input", { type: "range", min: 0, max: 360, step: 5, value: 60, class: "stl-range" }, rowPhi);
  const vPhi = el("b", { class: "stl-v" }, rowPhi);
  const updJ = seg(c3, "analyzer along", AX.map((a, k) => [a, k]), () => set.j, (v) => { set.j = v; });
  const rowM = el("div", { class: "stl-row" }, c3);
  const go = el("button", { class: "stl-go", text: "▶ Measure (2 images: spin in +i, then −i)" }, rowM);
  const readA = el("div", { class: "stl-read" }, pA);

  // ------------------------------------------------------------------ B: the tasks
  const pB = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "B · Three tasks" }, pB);
  const t1 = el("div", { class: "mg-task" }, pB);
  const t2 = el("div", { class: "mg-task" }, pB);
  const t3 = el("div", { class: "mg-task" }, pB);

  const fieldAxis = () => set.field === "?" ? E[AX.indexOf(st.mys.axis)].map((x) => x * st.mys.sign) : set.field === "off" ? null : E[AX.indexOf(set.field)];
  const fieldPhi = () => set.field === "?" ? st.mys.phi : set.phi * Math.PI / 180;
  function Pij(i, j) {                               // the true element (divided by P0): (spin out)_j for spin in e_i
    const u = fieldAxis();
    const out = u ? turn(E[i], u, fieldPhi()) : E[i];
    return out[j];
  }

  // ---------------------------------------------------------------- drawing A
  function proj(v, cx, cy, s) { return [cx + s * (v[2] - 0.5 * v[0]), cy - s * (v[1] - 0.32 * v[0])]; }
  function sphere(g, cx, cy, s) {
    sv("circle", { cx, cy, r: s, fill: "var(--w-field)", stroke: "var(--w-line2)" }, g);
    AX.forEach((a, k) => {
      const [x, y] = proj(E[k], cx, cy, s * 1.12);
      const [x0, y0] = proj(E[k].map((t) => -t), cx, cy, s);
      sv("line", { x1: x0, y1: y0, x2: x, y2: y, stroke: "var(--w-muted)", "stroke-width": 1 }, g);
      sv("text", { x: x + (k === 0 ? -8 : 6), y: y + (k === 0 ? 12 : k === 1 ? -2 : 4), class: "stl-tk", text: a }, g);
    });
    const u = fieldAxis();
    if (u && set.field !== "?") {
      const [x1, y1] = proj(u, cx, cy, s * 1.05), [x0, y0] = proj(u.map((t) => -t), cx, cy, s * 1.05);
      sv("line", { x1: x0, y1: y0, x2: x1, y2: y1, stroke: "var(--w-acc)", "stroke-width": 3, opacity: 0.8 }, g);
      sv("text", { x: x1 + 4, y: y1 - 4, class: "stl-t", fill: "var(--w-acc)", text: "B" }, g);
    }
    // the path of the spin in, turned by the field
    const v0 = E[set.i];
    let d = "";
    const n = 40, phi = u ? fieldPhi() : 0;
    for (let k = 0; k <= n; k++) { const v = u ? turn(v0, u, phi * k / n) : v0; const [x, y] = proj(v, cx, cy, s); d += (k ? " L" : "M") + `${x.toFixed(1)} ${y.toFixed(1)}`; }
    if (u && set.field !== "?") sv("path", { d, fill: "none", stroke: "var(--w-hl)", "stroke-width": 2, "stroke-dasharray": "4 3" }, g);
    const arr = (v, col, w) => { const [x, y] = proj(v, cx, cy, s); sv("line", { x1: cx, y1: cy, x2: x, y2: y, stroke: col, "stroke-width": w, "stroke-linecap": "round" }, g); sv("circle", { cx: x, cy: y, r: 4, fill: col }, g); };
    arr(v0, "var(--w-text2)", 2);
    const vf = u ? turn(v0, u, phi) : v0;
    if (set.field !== "?") {
      arr(vf, "var(--w-red)", 3.5);
      const pj = E[set.j].map((t) => t * vf[set.j]);
      const [px, py] = proj(pj, cx, cy, s), [fx, fy] = proj(vf, cx, cy, s);
      sv("line", { x1: fx, y1: fy, x2: px, y2: py, stroke: "var(--w-blue)", "stroke-dasharray": "3 3" }, g);
      sv("circle", { cx: px, cy: py, r: 4, fill: "var(--w-blue)" }, g);
    }
    sv("text", { x: cx, y: cy + s + 26, "text-anchor": "middle", class: "stl-tk", text: set.field === "?" ? "the field is hidden" : "gray: spin in · red: out · blue: analyzer reads" }, g);
  }
  function box(g, x, w, label, sub, col) {
    sv("rect", { x, y: 70, width: w, height: 90, rx: 8, fill: col, opacity: 0.25, stroke: col }, g);
    sv("text", { x: x + w / 2, y: 108, "text-anchor": "middle", class: "stl-t", text: label }, g);
    sv("text", { x: x + w / 2, y: 128, "text-anchor": "middle", class: "stl-t", fill: "var(--w-text)", text: sub }, g);
  }
  function draw() {
    updI(); updF(); updJ();
    vPhi.textContent = set.field === "?" ? "hidden" : `${set.phi}° = ${(set.phi * Math.PI / 180).toFixed(2)} rad`;
    sPhi.disabled = set.field === "off" || set.field === "?";
    gA.innerHTML = "";
    sv("line", { x1: 10, x2: 511, y1: 115, y2: 115, stroke: "var(--w-beam)", "stroke-width": 3 }, gA);
    sv("text", { x: 12, y: 100, class: "stl-t", text: "neutrons" }, gA);
    box(gA, 70, 110, "polarizer", `spin ±${AX[set.i]}`, "var(--w-blue)");
    box(gA, 225, 120, "field", set.field === "off" ? "none" : set.field === "?" ? "mystery" : `along ${set.field}, φ = ${set.phi}°`, "var(--w-acc)");
    box(gA, 390, 110, "analyzer", `passes spin ${AX[set.j]}`, "var(--w-blue)");
    // the counts
    const bx = 535, bw = 26, H = 120, base = 200;
    sv("rect", { x: bx - 24, y: 36, width: 114, height: 186, rx: 6, fill: "none", stroke: "var(--w-line2)" }, gA);
    sv("text", { x: bx + 40, y: 28, "text-anchor": "middle", class: "stl-t", text: "camera" }, gA);
    if (last) {
      [[last.Np, "N+", "var(--w-green)"], [last.Nm, "N−", "var(--w-red)"]].forEach(([n, lab, col], k) => {
        const h = H * n / NT;
        sv("rect", { x: bx + k * (bw + 12), y: base - h, width: bw, height: h, fill: col }, gA);
        sv("text", { x: bx + k * (bw + 12) + bw / 2, y: base + 14, "text-anchor": "middle", class: "stl-tk", text: lab }, gA);
        sv("text", { x: bx + k * (bw + 12) + bw / 2, y: base - h - 4, "text-anchor": "middle", class: "stl-tk", text: n.toLocaleString("en-US") }, gA);
      });
      sv("text", { x: bx - 8, y: base - H / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 ${bx - 8} ${base - H / 2})`, text: "neutrons counted" }, gA);
    } else sv("text", { x: bx + 40, y: 135, "text-anchor": "middle", class: "stl-tk", text: "press Measure" }, gA);
    sphere(gA, 770, 108, 72);
    if (last) {
      readA.innerHTML = `Spin in +${AX[last.i]}, analyzer ${AX[last.j]}: <b>N+ = ${last.Np.toLocaleString("en-US")}</b>; spin in −${AX[last.i]}: <b>N− = ${last.Nm.toLocaleString("en-US")}</b>. ` +
        `From these two counts, P<sub>${AX[last.i]}${AX[last.j]}</sub> = (N+ − N−) / (N+ + N−).`;
    } else readA.innerHTML = "Each measurement takes two images: the spin in along +i (N+ neutrons counted behind the analyzer), then along −i (N−).";
    drawB();
  }
  sPhi.oninput = () => { set.phi = +sPhi.value; draw(); };
  go.onclick = () => {
    const p = Pij(set.i, set.j);
    const noise = () => (set.field === "?" ? (Math.random() - 0.5) * 120 : 0);
    const Np = Math.max(0, Math.round(NT * (1 + P0 * p) / 2 + noise())), Nm = Math.max(0, Math.round(NT * (1 - P0 * p) / 2 + noise()));
    last = { i: set.i, j: set.j, Np, Nm, P: (Np - Nm) / (Np + Nm), field: set.field };
    if (set.field === "off" && set.i === set.j) st.did0 = true;
    if (set.field === "?") { st.got[`${set.i}${set.j}`] = Math.round(last.P / P0 * 100) / 100; st.images += 2; }
    save(); draw();
  };

  // ---------------------------------------------------------------- B: the tasks
  function grid(parent, cell) {
    const tb = el("table", { class: "mg-mat" }, parent);
    const hr = el("tr", {}, tb);
    el("th", { html: "spin in ↓ · analyzer →" }, hr);
    AX.forEach((a) => el("th", { text: a }, hr));
    AX.forEach((a, i) => { const r = el("tr", {}, tb); el("th", { text: a }, r); AX.forEach((b, j) => cell(el("td", {}, r), i, j)); });
    return tb;
  }
  function drawB() {
    // 1 · without a field
    t1.innerHTML = "";
    el("div", { class: "mg-tk", html: "<b>1 · Without a field.</b> Set the field <b>off</b>, the spin in and the analyzer along the <b>same</b> axis, and measure. Without a field the spin keeps its direction: what P do you expect, and what do you get?" }, t1);
    const f1 = el("div", { class: "stl-fb" + (st.did0 ? " ok" : "") }, t1);
    if (st.did0) f1.innerHTML = `Measured. Compute P from your N+ and N− (Q1 below): is it 1? N− is not zero: no polarizer is perfect. For every neutron with the wrong spin, it lets through R = N+ / N− with the right one (the <b>flipping ratio</b>). This P<sub>0</sub> is in every image: every P measured with a sample is <b>divided by P<sub>0</sub></b>.`;
    // 2 · predict the matrix for a field along x
    t2.innerHTML = "";
    el("div", { class: "mg-tk", html: "<b>2 · Nine numbers.</b> A field <b>along x</b> turns the spin by <b>φ</b>. The polarization matrix P<sub>ij</sub> is the component <b>j</b> of the spin out, for the spin in along <b>i</b>. Predict the nine: click each cell to choose. Use the sphere of A (field along x, any φ) to help, then check." }, t2);
    const okCell = (i, j) => { const t = i === j ? (i === 0 ? "1" : "cos φ") : (i === 1 && j === 2 ? "−sin φ" : i === 2 && j === 1 ? "sin φ" : "0"); return t; };
    grid(t2, (td, i, j) => {
      const k = 3 * i + j;
      td.className = "mg-cell" + (st.checked ? (st.pred[k] === okCell(i, j) ? " ok" : " no") : "");
      td.textContent = st.pred[k] || "?";
      if (st.checked && st.pred[k] !== okCell(i, j)) el("div", { class: "mg-cor", text: okCell(i, j) }, td);
      td.onclick = () => { if (st.checked) return; const cur = OPTS.indexOf(st.pred[k]); st.pred[k] = OPTS[(cur + 1) % OPTS.length]; save(); drawB(); };
    });
    const r2 = el("div", { class: "stl-row" }, t2);
    const chk = el("button", { class: "stl-go", text: "Check my nine" }, r2);
    chk.disabled = st.checked || st.pred.some((p) => p == null);
    chk.onclick = () => { st.checked = true; if (!st.mys) newMystery(); save(); drawB(); };
    if (st.checked) {
      const n = st.pred.filter((p, k) => p === okCell(Math.floor(k / 3), k % 3)).length;
      el("div", { class: "stl-fb " + (n === 9 ? "ok" : "no"), html: `${n} of 9 right. <b>The spin along the field does not turn</b>: P<sub>xx</sub> = 1. The two others turn in the yz plane: P<sub>yy</sub> = P<sub>zz</sub> = cos φ, and they pass into each other: P<sub>yz</sub> = −sin φ, P<sub>zy</sub> = sin φ. A spin along x never gets a y or z part, nor the reverse: the other four are 0. Check one in A: field along x, spin in y, analyzer z.` }, t2);
    }
    // 3 · the mystery field
    t3.innerHTML = "";
    t3.classList.toggle("mg-locked", !st.checked);
    el("div", { class: "mg-tk", html: "<b>3 · A mystery field.</b> Choose the field <b>mystery</b> in A: its direction (along x, y or z) and its angle are hidden. Measure the elements you need, each 2 images, and find them with <b>as few images as you can</b>." + (st.checked ? "" : " <i>(after task 2)</i>") }, t3);
    if (!st.checked) return;
    grid(t3, (td, i, j) => { const v = st.got[`${i}${j}`]; td.className = "mg-cell" + (v != null ? " got" : ""); td.textContent = v != null ? v.toFixed(2) : "·"; });
    el("div", { class: "stl-cap", html: `The elements you measured, P = (N+ − N−) / (N+ + N−) already divided by P<sub>0</sub> by the reduction of ODIN: ${Object.keys(st.got).length} elements, <b>${st.images} images</b>.` }, t3);
    const r3 = el("div", { class: "stl-row" }, t3);
    el("span", { class: "stl-l", text: "the field is along" }, r3);
    AX.forEach((a) => { const b = el("button", { class: "stl-seg" + (st.guess.axis === a ? " on" : ""), text: a }, r3); b.disabled = st.solved; b.onclick = () => { st.guess.axis = a; save(); drawB(); }; });
    const r4 = el("div", { class: "stl-row" }, t3);
    el("span", { class: "stl-l", text: "and turns by" }, r4);
    const gp = el("input", { type: "range", min: 0, max: 180, step: 1, value: st.guess.phi, class: "stl-range" }, r4);
    const gv = el("b", { class: "stl-v", text: `${st.guess.phi}°` }, r4);
    gp.disabled = st.solved;
    gp.oninput = () => { st.guess.phi = +gp.value; gv.textContent = `${st.guess.phi}°`; };
    gp.onchange = save;
    const r5 = el("div", { class: "stl-row" }, t3);
    const cg = el("button", { class: "stl-go", text: "Check my answer" }, r5);
    cg.disabled = st.solved || !st.guess.axis;
    const f3 = el("div", { class: "stl-fb" }, t3);
    const truePhi = st.mys.phi * 180 / Math.PI;
    cg.onclick = () => {
      st.tries += 1;
      const okA = st.guess.axis === st.mys.axis, okP = Math.abs(st.guess.phi - truePhi) <= 6;
      if (okA && okP) st.solved = true;
      st.fb = okA && okP ? "" : !okA ? "axis" : "phi";
      save(); drawB();
    };
    if (st.solved) {
      f3.className = "stl-fb ok";
      f3.innerHTML = `Found, with ${st.images} images: the field is along <b>${st.mys.axis}</b> and turns the spin by <b>${truePhi.toFixed(0)}°</b>. ` +
        (st.images <= 6 ? "The three diagonal elements are enough: the one that stays at 1 is the direction, and their sum is 1 + 2 cos φ." : "The three diagonal elements were enough (6 images): the one that stays at 1 is the direction, and their sum is 1 + 2 cos φ. On ODIN, every image costs beam.");
    } else if (st.fb === "axis") { f3.className = "stl-fb no"; f3.innerHTML = "Not this axis. Which spin does not turn? Its diagonal element stays at 1."; }
    else if (st.fb === "phi") { f3.className = "stl-fb no"; f3.innerHTML = "The right axis, not the right angle. The sum of the diagonal, P<sub>xx</sub> + P<sub>yy</sub> + P<sub>zz</sub> = 1 + 2 cos φ: solve it for φ."; }
  }
  function newMystery() {
    const a = AX[Math.floor(Math.random() * 3)];
    st.mys = { axis: a, sign: Math.random() < 0.5 ? -1 : 1, phi: (50 + Math.floor(Math.random() * 90)) * Math.PI / 180 };
  }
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
