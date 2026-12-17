// The Bragg bench of the steel modules (experiments/steel_strain, module 1, kit.bragg_bench). Left: one grain of the
// steel, its planes (111) or (200), turned by the student; a neutron of wavelength λ comes from the left and is
// reflected only when λ = 2 d sin θ. Right: many grains (the polycrystal of the specimen): the transmission through
// 2.8 mm of steel, drawn only where the student has swept λ, after a prediction of where it jumps. Model "state"
// (Python keeps it): pred (the λ predicted), lo/hi (the range swept), found1 (a reflection found), beyond (λ > 2d seen).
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
  const st = Object.assign({ pred: null, lo: null, hi: null, found1: false, beyond: false }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Bragg's law · one grain, then many" }, root);
  const grid = el("div", { class: "stl-two" }, root);

  // ------------------------------------------------------------------ left: one grain
  const pL = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · One grain of the steel" }, pL);
  const g1 = sv("svg", { viewBox: "0 0 360 250", class: "stl-svg", style: "max-width:400px" }, pL);
  const rowP = el("div", { class: "stl-row" }, pL);
  el("span", { class: "stl-l", text: "planes" }, rowP);
  const fams = c.planes.map((p, i) => { const b = el("button", { class: "stl-seg" + (i === 0 ? " on" : ""), text: `${p.hkl}  (d = ${p.d.toFixed(3)} Å)` }, rowP); return b; });
  let fam = 0;
  fams.forEach((b, i) => { b.onclick = () => { fam = i; fams.forEach((x, j) => x.classList.toggle("on", j === i)); draw(); }; });
  const rowT = el("div", { class: "stl-row" }, pL);
  el("span", { class: "stl-l", text: "grain turned θ" }, rowT);
  const th = el("input", { type: "range", min: "2", max: "90", step: "0.5", value: "20", class: "stl-range" }, rowT);
  const thV = el("b", { class: "stl-v" }, rowT);
  const rowL = el("div", { class: "stl-row" }, pL);
  el("span", { class: "stl-l", text: "wavelength λ" }, rowL);
  const lm = el("input", { type: "range", min: "1.0", max: "6.0", step: "0.01", value: "3.00", class: "stl-range" }, rowL);
  const lmV = el("b", { class: "stl-v" }, rowL);
  const say1 = el("div", { class: "stl-fb" }, pL);

  // ------------------------------------------------------------------ right: many grains
  const pR = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Many grains: 2.8 mm of the steel" }, pR);
  const todo = el("div", { class: "stl-todo" }, pR);
  const g2 = sv("svg", { viewBox: "0 0 420 260", class: "stl-svg", style: "max-width:460px" }, pR);
  const say2 = el("div", { class: "stl-fb" }, pR);
  el("div", { class: "stl-cap", html: "The transmission T = fraction of the neutrons that cross the steel, at each wavelength. It is drawn only where you have moved λ (the slider of A)." }, pR);

  const L = 46, R = 408, T = 14, B = 222, x0 = 1.0, x1 = 6.0, y0 = 0.6, y1 = 0.85;
  const X = (l) => L + (R - L) * (l - x0) / (x1 - x0), Y = (t) => B - (B - T) * (t - y0) / (y1 - y0);
  const lamOf = (px) => x0 + (x1 - x0) * (px - L) / (R - L);

  function drawGrain() {
    g1.innerHTML = "";
    const d = c.planes[fam].d, lam = +lm.value, t = +th.value * Math.PI / 180;
    const cx = 200, cy = 125, sp = 13 * d / 2.08;          // the spacing drawn, in proportion to d
    // the planes, turned by θ: the beam comes along +x; θ is the angle between the beam and the planes
    const gp = sv("g", { transform: `rotate(${-th.value} ${cx} ${cy})` }, g1);
    sv("rect", { x: cx - 70, y: cy - 70, width: 140, height: 140, rx: 10, fill: "var(--w-field)", stroke: "var(--w-line2)" }, gp);
    for (let k = -5; k <= 5; k++) {
      sv("line", { x1: cx - 64, x2: cx + 64, y1: cy + k * sp, y2: cy + k * sp, stroke: "var(--w-matrix)", "stroke-width": 1.6 }, gp);
      for (let j = -4; j <= 4; j++) sv("circle", { cx: cx + j * 15, cy: cy + k * sp, r: 2.6, fill: "var(--w-text2)" }, gp);
    }
    const need = lam / (2 * d);                            // sin θ needed
    const ok = need <= 1 && Math.abs(Math.sin(t) - need) < 0.025;
    sv("line", { x1: 8, x2: cx, y1: cy, y2: cy, stroke: "var(--w-beam)", "stroke-width": 4 }, g1);
    sv("text", { x: 10, y: cy - 10, class: "stl-t", text: `neutrons, λ = ${lam.toFixed(2)} Å` }, g1);
    if (ok) {
      const a = 2 * t;                                     // the reflected beam leaves at 2θ from the beam
      sv("line", { x1: cx, y1: cy, x2: cx + 150 * Math.cos(a), y2: cy - 150 * Math.sin(a), stroke: "var(--w-hl)", "stroke-width": 4 }, g1);
      sv("line", { x1: cx, x2: 352, y1: cy, y2: cy, stroke: "var(--w-beam)", "stroke-width": 1.2, "stroke-dasharray": "4 3", opacity: 0.6 }, g1);
      sv("text", { x: 352, y: cy + 18, "text-anchor": "end", class: "stl-t", text: "fewer go through" }, g1);
    } else sv("line", { x1: cx, x2: 352, y1: cy, y2: cy, stroke: "var(--w-beam)", "stroke-width": 4 }, g1);
    sv("text", { x: 352, y: 242, "text-anchor": "end", class: "stl-t", text: `2 d sin θ = ${(2 * d * Math.sin(t)).toFixed(2)} Å` }, g1);
    thV.textContent = `${(+th.value).toFixed(1)}°`;
    lmV.textContent = `${lam.toFixed(2)} Å`;
    if (ok) {
      say1.className = "stl-fb ok";
      say1.innerHTML = `<b>Reflected.</b> λ = 2 d sin θ: ${lam.toFixed(2)} = 2 × ${d.toFixed(3)} × sin ${(+th.value).toFixed(1)}°. These neutrons leave the beam.`;
      if (!st.found1) { st.found1 = true; save(); }
    } else if (need > 1) {
      say1.className = "stl-fb no";
      say1.innerHTML = `No angle reflects λ = ${lam.toFixed(2)} Å on these planes: it would need sin θ = λ / 2d = ${need.toFixed(2)}, and a sine never exceeds 1.`;
      if (!st.beyond && fam === 0) { st.beyond = true; save(); }
    } else {
      say1.className = "stl-fb";
      say1.innerHTML = `Not reflected at this angle. <b>Turn the grain</b> until these planes reflect λ = ${lam.toFixed(2)} Å.`;
    }
  }

  function drawCurve() {
    g2.innerHTML = "";
    for (let t = 0.6; t <= 0.851; t += 0.05) {
      sv("line", { x1: L, x2: R, y1: Y(t), y2: Y(t), stroke: "var(--w-grid)" }, g2);
      sv("text", { x: L - 6, y: Y(t) + 4, "text-anchor": "end", class: "stl-tk", text: t.toFixed(2) }, g2);
    }
    for (let l = 1; l <= 6; l++) sv("text", { x: X(l), y: B + 16, "text-anchor": "middle", class: "stl-tk", text: l }, g2);
    sv("text", { x: (L + R) / 2, y: B + 34, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, g2);
    sv("text", { x: 12, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 12 ${(T + B) / 2})`, text: "transmission T" }, g2);
    sv("line", { x1: L, x2: R, y1: B, y2: B, stroke: "var(--w-muted)" }, g2);
    if (st.pred != null) {
      sv("line", { x1: X(st.pred), x2: X(st.pred), y1: T, y2: B, stroke: "var(--w-blue)", "stroke-dasharray": "5 3", "stroke-width": 1.5 }, g2);
      sv("text", { x: X(st.pred) + (st.pred > 4.6 ? -4 : 4), y: T + 12, "text-anchor": st.pred > 4.6 ? "end" : "start", class: "stl-t", fill: "var(--w-blue)", text: `your guess ${st.pred.toFixed(2)} Å` }, g2);
    }
    if (st.lo != null) {
      let d = "";
      c.lam.forEach((l, i) => { if (l >= st.lo - 1e-9 && l <= st.hi + 1e-9) d += (d ? " L" : "M") + `${X(l).toFixed(1)} ${Y(c.T[i]).toFixed(1)}`; });
      if (d) sv("path", { d, fill: "none", stroke: "var(--w-red)", "stroke-width": 2 }, g2);
    }
    const lam = +lm.value;
    sv("line", { x1: X(lam), x2: X(lam), y1: T, y2: B, stroke: "var(--w-hl)", "stroke-width": 1.2 }, g2);
    if (st.lo != null && st.lo <= 3.4 && st.hi >= 4.6) {
      c.planes.forEach((p, i) => sv("text", { x: X(2 * p.d) + (i ? -6 : 6), y: Y(0.615), "text-anchor": i ? "end" : "start", class: "stl-t", fill: "var(--w-text2)", text: `${p.hkl} edge: 2d = ${(2 * p.d).toFixed(2)} Å` }, g2));
    }
    if (st.pred == null) {
      todo.innerHTML = "<b>First, a guess.</b> Above which wavelength can no grain reflect the (111) planes any more? <b>Click on the plot</b> where you think the transmission jumps up.";
      say2.innerHTML = ""; say2.className = "stl-fb";
    } else if (!(st.lo != null && st.lo <= 3.4 && st.hi >= 4.6)) {
      todo.innerHTML = "Now <b>move λ</b> (slider of A) from about 3 Å to 5 Å: the curve appears where you go.";
    } else {
      todo.innerHTML = "Compare the curve with your guess. Each jump is a <b>Bragg edge</b>: the last wavelength some grain can still reflect on a family of planes.";
      const err = Math.abs(st.pred - 2 * c.planes[0].d);
      say2.className = "stl-fb " + (err < 0.08 ? "ok" : "no");
      say2.innerHTML = err < 0.08 ? `Your guess was right: the last jump is at λ = 2 d<sub>111</sub> = 2 × ${c.planes[0].d.toFixed(3)} = ${(2 * c.planes[0].d).toFixed(3)} Å.`
        : `The last jump is at λ = 2 d<sub>111</sub> = 2 × ${c.planes[0].d.toFixed(3)} = ${(2 * c.planes[0].d).toFixed(3)} Å (your guess: ${st.pred.toFixed(2)} Å). The largest sin θ is 1, so the largest λ reflected is 2d.`;
    }
  }
  g2.addEventListener("click", (ev) => {
    if (st.pred != null) return;
    const r = g2.getBoundingClientRect(), px = (ev.clientX - r.left) * 420 / r.width;
    const l = lamOf(px);
    if (l < 1 || l > 6) return;
    st.pred = Math.round(l * 100) / 100;
    save(); drawCurve();
  });
  function draw() { drawGrain(); drawCurve(); }
  th.oninput = drawGrain;
  lm.oninput = () => {
    const l = +lm.value;
    if (st.pred != null) { st.lo = st.lo == null ? l : Math.min(st.lo, l); st.hi = st.hi == null ? l : Math.max(st.hi, l); }
    draw();
  };
  lm.onchange = save;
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
