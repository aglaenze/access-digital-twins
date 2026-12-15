// Objection 1 of the referee, the blur, and Naver et al. like with like (kit.blur_bench, module "How much water, and
// how sure?" of the meteorite, part 2). Her remark of 2026-12-14: the two panels were not clear, not interactive
// enough ("the student must do it"), the steps and the reasoning were not visible; Q2 was hard to answer. Each panel is
// now a chain of steps the student does one after the other, each step unlocked by the one before:
//   A. lift the grain: 1 type your blur b (module 4); 2 drag d to the size of the grain on the curve of what its center
//      keeps, read k; 3 drag the top of the true grain until, blurred, its center falls on your card; 4 the way to the
//      water of Q2, with the numbers found;
//   B. like with like: 1 turn the 25 meV of Naver et al. into a wavelength; 2 click the point of your color images
//      (module 4) taken at that wavelength and compare; 3 the ratio grain / matrix against λ: drag the cursor to where
//      it equals the ratio in ODIN's beam.
// Saved in the model "state": b, k (step 2 done), edge (the true Σ found), lam, pt, cross.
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
function erf(x) {                                  // Abramowitz-Stegun 7.1.26
  const s = Math.sign(x); x = Math.abs(x);
  const t = 1 / (1 + 0.3275911 * x);
  return s * (1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x));
}
const num = (s) => parseFloat(String(s).replace(",", ".").trim());

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ b: null, k: null, edge: null, lam: null, pt: null, cross: null }, model.get("state") || {});
  const save = () => { model.set("state", { ...st }); model.save_changes(); };
  root.classList.add("bp", "cr", "bb");
  const head = el("div", { class: "cr-top" }, root);
  el("div", { class: "bp-h", text: "Objection 1 · is your number too low because of the blur?" }, head);
  const grid = el("div", { class: "bb-grid" }, root);
  const D_GRAIN = 0.12;                           // mm: the thinnest size of the largest H-rich grain (Naver et al.)
  const keep = (d, bum) => 1 - Math.pow(2, -Math.pow(1000 * d / bum, 2));

  // a step: number, title, body; locked (grayed) until the step before is done
  function step(parent, n, title) {
    const s = el("div", { class: "bs-step" }, parent);
    const h = el("div", { class: "bs-h" }, s);
    el("i", { text: n }, h);
    el("span", { html: title }, h);
    const tick = el("b", { class: "bs-tick", text: "" }, h);
    const body = el("div", { class: "bs-b" }, s);
    return { s, body, set(locked, done) { s.classList.toggle("lock", !!locked); s.classList.toggle("done", !!done); tick.textContent = done ? "✓" : ""; } };
  }
  function ask(parent, label, unit, check, onok, hint) {
    const r = el("div", { class: "bs-ask" }, parent);
    el("span", { html: label }, r);
    const inp = el("input", { type: "text", placeholder: "your value", class: "bs-in" }, r);
    if (unit) el("span", { html: unit }, r);
    const go = el("button", { class: "bp-seg", text: "Check" }, r);
    const fb = el("div", { class: "bs-fb" }, parent);
    let tries = 0;
    const run = () => {
      const v = num(inp.value);
      if (!isFinite(v)) { fb.innerHTML = "Type a number."; return; }
      const msg = check(v);
      if (msg === true) { fb.innerHTML = ""; onok(v); } else { tries++; fb.innerHTML = `<span class="wm-no">${msg}</span>` + (tries >= 1 && hint ? ` <span class="bs-hint">Hint: ${hint}</span>` : ""); }
    };
    go.onclick = run; inp.addEventListener("keydown", (e) => { if (e.key === "Enter") run(); });
    return inp;
  }

  // ======================================================================== A. lift the grain
  const pA = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "A · Lift your grain out of the blur" }, pA);
  el("div", { class: "st-note", html: `Your tomography is blurred: a grain barely wider than the blur spreads part of its excess of Σ into the matrix around it, so its <b>center</b>, where your card reads Σ, looks too pale. Four steps to find the Σ the grain really has.` }, pA);

  // step 1: the blur
  const a1 = step(pA, 1, "Your blur b");
  el("div", { class: "bs-t", html: `You measured it in ${c.module_edge}, on the sharp face of the piece (the width of the slope, panel 2 of the edge bench). What was it?` }, a1.body);
  const inB = ask(a1.body, "b =", "µm", (v) => Math.abs(v - c.b) <= Math.max(3, 0.05 * c.b) ? true : `Not the b of your edge.`,
    (v) => { st.b = c.b; save(); refresh(); },
    `it is in your answer to Q3 "Your blur" of ${c.module_edge}; here it is: <b>${c.b.toFixed(0)} µm</b>.`);
  const a1v = el("div", { class: "bs-ok" }, a1.body);

  // step 2: what the center keeps
  const a2 = step(pA, 2, "What the center of your grain keeps");
  el("div", { class: "bs-t", html: `The curve is the share of its excess that the center of a grain keeps, against its size d, with <b>your</b> blur (as in panel 3 of the edge bench). Your grain is about <b>${D_GRAIN.toFixed(2)} mm</b> across in its thinnest direction (Naver <i>et al.</i>). <b>Drag the yellow line to d = ${D_GRAIN.toFixed(2)} mm</b> and read k.` }, a2.body);
  const svK = sv("svg", { viewBox: "0 0 520 220", class: "cr-svg bb-drag" }, a2.body);
  const a2v = el("div", { class: "wm-eq" }, a2.body);
  let dK = 0.35, dragK = false;
  function drawK() {
    svK.innerHTML = "";
    const L = 56, R = 505, T = 12, B = 175, x1 = 0.4;
    const X = (x) => L + (R - L) * x / x1, Y = (v) => B - (B - T) * v;
    for (let v = 0; v <= 1.0001; v += 0.25) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, svK); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: `${Math.round(100 * v)} %` }, svK); }
    for (let x = 0; x <= x1 + 1e-6; x += 0.1) sv("text", { x: X(x), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: x.toFixed(1) }, svK);
    sv("text", { x: (L + R) / 2, y: 214, "text-anchor": "middle", class: "cr-ax", text: "size of the grain d (mm)" }, svK);
    sv("text", { x: 12, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 12 ${(T + B) / 2})`, text: "kept, k" }, svK);
    let d = ""; for (let i = 0; i <= 200; i++) { const x = x1 * i / 200; d += (i ? "L" : "M") + X(x).toFixed(1) + " " + Y(keep(x, c.b)).toFixed(1); }
    sv("path", { d, fill: "none", stroke: "var(--w-cyan)", "stroke-width": 2.5 }, svK);
    sv("line", { x1: X(c.b / 1000), x2: X(c.b / 1000), y1: T, y2: B, stroke: "var(--w-muted)", "stroke-dasharray": "3 3" }, svK);
    sv("text", { x: X(c.b / 1000) + 4, y: B - 6, class: "cr-tk", fill: "var(--w-muted)", text: `d = b` }, svK);
    const k = keep(dK, c.b);
    sv("line", { x1: X(dK), x2: X(dK), y1: T, y2: B, stroke: "var(--w-hl)", "stroke-width": 2 }, svK);
    sv("line", { x1: L, x2: X(dK), y1: Y(k), y2: Y(k), stroke: "var(--w-hl)", "stroke-dasharray": "4 3" }, svK);
    sv("circle", { cx: X(dK), cy: Y(k), r: 6, fill: "var(--w-hl)", stroke: "var(--w-on-acc)", "stroke-width": 1.5 }, svK);
    sv("rect", { x: X(dK) - 9, y: T, width: 18, height: 14, rx: 4, fill: "var(--w-hl)" }, svK);
    sv("text", { x: X(dK), y: T + 11, "text-anchor": "middle", class: "cr-tk", fill: "var(--w-on-acc)", text: "⇔" }, svK);
    svK._g = { L, R, x1 };
    const on = Math.abs(dK - D_GRAIN) < 0.004;
    a2v.innerHTML = `d = <b>${dK.toFixed(3)} mm</b>: the center keeps k = <b>${k.toFixed(2)}</b> of its excess ` +
      (on ? `<span class="wm-ok">✓ your grain: k = ${k.toFixed(2)}. The other ${(100 * (1 - k)).toFixed(0)} % is spread into the matrix around it.</span>` : `<span class="wm-no">${dK < D_GRAIN ? "→ larger" : "← smaller"}</span>`);
    if (on && st.k == null) { st.k = +k.toFixed(4); save(); refresh(); }
  }
  const toK = (ev) => { const r = svK.getBoundingClientRect(), g = svK._g, x = (ev.clientX - r.left) * 520 / r.width; let d = Math.max(0.005, Math.min(g.x1, g.x1 * (x - g.L) / (g.R - g.L))); d = Math.round(d * 1000) / 1000; if (Math.abs(d - D_GRAIN) < 0.004) d = D_GRAIN; return d; };
  svK.addEventListener("pointerdown", (ev) => { if (a2.s.classList.contains("lock")) return; dragK = true; svK.setPointerCapture(ev.pointerId); dK = toK(ev); drawK(); });
  svK.addEventListener("pointermove", (ev) => { if (dragK) { dK = toK(ev); drawK(); } });
  svK.addEventListener("pointerup", () => { dragK = false; });

  // step 3: lift the true grain
  const a3 = step(pA, 3, "Lift the true grain");
  el("div", { class: "bs-t", html: `Across your grain: the matrix (gray), your card (yellow, what you measured at the center), the <b>true grain</b> (dashed: a step of ${D_GRAIN.toFixed(2)} mm, height unknown) and what your blur makes of it (solid: its center keeps k). <b>Drag the top of the true grain</b> until the blurred center falls on your card.` }, a3.body);
  const svA = sv("svg", { viewBox: "0 0 520 290", class: "cr-svg bb-drag" }, a3.body);
  const rA = el("div", { class: "wm-eq" }, a3.body);
  const kA = () => (st.k != null ? st.k : keep(D_GRAIN, c.b));
  const sigOf = (k) => { let lo = 1e-4, hi = 2; for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; (erf(D_GRAIN / (2 * Math.SQRT2 * m)) > k ? lo = m : hi = m); } return (lo + hi) / 2; };
  const mA = c.matrix;
  let tA = st.edge != null ? st.edge : c.sigma, dragA = false;
  function drawA() {
    svA.innerHTML = "";
    const k = kA(), sg = sigOf(k);
    // a magnet near the answer (her remark of 2026-12-15: the drag never fell on it): one step of the handle moves
    // the blurred center by k × yMax/200, more than the window; close to it, the true grain snaps to its exact value
    const tExact = mA + (c.sigma - mA) / k;
    if (Math.abs(tA - tExact) * k < 0.04) tA = tExact;
    const prof = (x) => 0.5 * (erf((x + D_GRAIN / 2) / (Math.SQRT2 * sg)) - erf((x - D_GRAIN / 2) / (Math.SQRT2 * sg)));
    const yMax = Math.max(c.sigma + 1.6 * (c.sigma - mA) / k, 2.5);
    const L = 56, R = 505, T = 18, B = 245, xr = 0.3;
    const X = (x) => L + (R - L) * (x + xr) / (2 * xr), Y = (v) => B - (B - T) * v / yMax;
    for (let v = 0; v <= yMax + 1e-6; v += 0.5) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, svA); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, svA); }
    for (const x of [-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3]) sv("text", { x: X(x), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: x.toFixed(1) }, svA);
    sv("text", { x: (L + R) / 2, y: 284, "text-anchor": "middle", class: "cr-ax", text: "across the grain (mm)" }, svA);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "Σ (cm⁻¹)" }, svA);
    sv("line", { x1: L, x2: R, y1: Y(mA), y2: Y(mA), stroke: "var(--w-matrix-l)", "stroke-dasharray": "4 3" }, svA);
    sv("text", { x: R - 4, y: Y(mA) + 14, "text-anchor": "end", class: "bb-l", fill: "var(--w-matrix)", text: `matrix ${mA.toFixed(2)}` }, svA);
    sv("path", { d: `M${L} ${Y(mA)} L${X(-D_GRAIN / 2)} ${Y(mA)} L${X(-D_GRAIN / 2)} ${Y(tA)} L${X(D_GRAIN / 2)} ${Y(tA)} L${X(D_GRAIN / 2)} ${Y(mA)} L${R} ${Y(mA)}`, fill: "rgba(127,208,245,.12)", stroke: "var(--w-blue2)", "stroke-width": 2, "stroke-dasharray": "6 4" }, svA);
    let d = ""; for (let i = 0; i <= 200; i++) { const x = -xr + 2 * xr * i / 200; d += (i ? "L" : "M") + X(x).toFixed(1) + " " + Y(mA + (tA - mA) * prof(x)).toFixed(1); }
    sv("path", { d, fill: "none", stroke: "var(--w-blue)", "stroke-width": 2.6 }, svA);
    sv("line", { x1: X(-0.17), x2: X(0.17), y1: Y(c.sigma), y2: Y(c.sigma), stroke: "var(--w-hl)", "stroke-width": 2.5 }, svA);
    sv("text", { x: X(0.18), y: Y(c.sigma) + 4, class: "bb-l", fill: "var(--w-hl)", text: `your card ${c.sigma.toFixed(2)}` }, svA);
    const cen = mA + (tA - mA) * prof(0);
    sv("circle", { cx: X(0), cy: Y(cen), r: 5, fill: "var(--w-blue)", stroke: "var(--w-on-acc)", "stroke-width": 1.5 }, svA);
    sv("rect", { x: X(-D_GRAIN / 2) - 4, y: Y(tA) - 7, width: X(D_GRAIN / 2) - X(-D_GRAIN / 2) + 8, height: 14, rx: 4, fill: "var(--w-hl)", opacity: 0.95 }, svA);
    sv("text", { x: X(0), y: Y(tA) + 4, "text-anchor": "middle", class: "cr-tk", fill: "var(--w-on-acc)", text: "⇕" }, svA);
    sv("text", { x: X(0), y: Y(tA) - 12, "text-anchor": "middle", class: "bb-l", fill: "var(--w-blue2)", text: `true grain ${tA.toFixed(2)}` }, svA);
    svA._g = { Y, T, B, yMax };
    const hit = Math.abs(cen - c.sigma) < 0.005;
    rA.innerHTML = `blurred center = matrix + k × (true − matrix) = ${mA.toFixed(2)} + <b>${k.toFixed(2)}</b> × (${tA.toFixed(2)} − ${mA.toFixed(2)}) = <b>${cen.toFixed(2)}</b> cm⁻¹ ` +
      (hit ? `<span class="wm-ok">✓ on your card: the true grain is <b>${tA.toFixed(2)}</b> cm⁻¹. The same, in one line: true = matrix + (card − matrix) / k.</span>` : `<span class="wm-no">${cen < c.sigma ? "↑ higher" : "↓ lower"}</span>`);
    if (hit && st.edge !== +tA.toFixed(3)) { st.edge = +tA.toFixed(3); save(); refresh(); }
  }
  const toA = (ev) => { const r = svA.getBoundingClientRect(), y = (ev.clientY - r.top) * 290 / r.height, g = svA._g; return Math.max(mA, Math.min(g.yMax, Math.round(200 * g.yMax * (g.B - y) / (g.B - g.T)) / 200)); };
  svA.addEventListener("pointerdown", (ev) => { if (a3.s.classList.contains("lock")) return; dragA = true; svA.setPointerCapture(ev.pointerId); tA = toA(ev); drawA(); });
  svA.addEventListener("pointermove", (ev) => { if (dragA) { tA = toA(ev); drawA(); } });
  svA.addEventListener("pointerup", () => { dragA = false; });

  // step 4: toward the water (Q2)
  const a4 = step(pA, 4, "From the true Σ to the water (Q2)");
  const a4t = el("div", { class: "bs-t" }, a4.body);

  // ======================================================================== B. like with like
  const pB = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "B · Naver et al.: compare what is comparable" }, pB);
  el("div", { class: "st-note", html: `Naver <i>et al.</i> measured this grain at ICON, without blur: <b>1.9</b> cm⁻¹, against <b>0.45</b> for the matrix, with neutrons of <b>25 meV</b>. Could their numbers check or correct yours? Only if both are taken with the same neutrons: Σ changes with the wavelength.` }, pB);

  // step 1: 25 meV -> λ
  const b1 = step(pB, 1, "Their neutrons: which wavelength?");
  el("div", { class: "bs-t", html: `ICON's neutrons of 25 meV: what is their wavelength?` }, b1.body);
  const inL = ask(b1.body, "λ =", "Å", (v) => Math.abs(v - 1.81) <= 0.05 ? true : (Math.abs(v - 0.181) < 0.01 ? "Check the unit: in ångström." : "Not 25 meV."),
    () => { st.lam = 1.8; save(); refresh(); },
    `λ (Å) = 9.04 / √E (meV): the faster the neutron, the shorter its wavelength. 9.04 / √25 = 9.04 / 5.`);

  // step 2: the matrix at that wavelength
  const b2 = step(pB, 2, "The matrix at the same wavelength");
  const b2t = el("div", { class: "bs-t" }, b2.body);
  const svB = sv("svg", { viewBox: "0 0 520 270", class: "cr-svg" }, b2.body);
  const rB = el("div", { class: "wm-eq" }, b2.body);
  function drawB() {
    svB.innerHTML = "";
    const L = 56, R = 505, T = 14, B = 225, x0 = 1, x1 = 8, y0 = 0.3, y1 = 0.8;
    const X = (x) => L + (R - L) * (x - x0) / (x1 - x0), Y = (v) => B - (B - T) * (v - y0) / (y1 - y0);
    for (let v = 0.3; v <= 0.8 + 1e-6; v += 0.1) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, svB); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, svB); }
    for (let x = 1; x <= 8; x++) sv("text", { x: X(x), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: x }, svB);
    sv("text", { x: (L + R) / 2, y: 264, "text-anchor": "middle", class: "cr-ax", text: "wavelength λ (Å)" }, svB);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "Σ of the matrix (cm⁻¹)" }, svB);
    sv("path", { d: c.lam.map((l, i) => `${i ? "L" : "M"}${X(l).toFixed(1)},${Y(c.sig_matrix[i]).toFixed(1)}`).join(""), fill: "none", stroke: "var(--w-matrix-l)", "stroke-width": 2 }, svB);
    sv("text", { x: X(7.9), y: Y(c.sig_matrix[c.sig_matrix.length - 1]) - 8, "text-anchor": "end", class: "bb-l", fill: "var(--w-matrix)", text: "the matrix (NCrystal)" }, svB);
    if (st.lam != null) {
      const xn = X(1.8), yn = Y(c.icon_matrix);
      sv("line", { x1: xn, x2: xn, y1: T, y2: B, stroke: "var(--w-orange)", "stroke-dasharray": "3 3", opacity: 0.6 }, svB);
      sv("polygon", { points: `${xn},${yn - 9} ${xn + 9},${yn} ${xn},${yn + 9} ${xn - 9},${yn}`, fill: "none", stroke: "var(--w-orange)", "stroke-width": 2.5 }, svB);
      sv("text", { x: xn + 12, y: yn + 20, class: "bb-l", fill: "var(--w-orange)", text: `Naver et al.: ${c.icon_matrix.toFixed(2)} at 1.8 Å` }, svB);
    }
    if (c.measured) c.measured.forEach(([l, v], i) => {
      const on = st.pt === i;
      const p = sv("circle", { cx: X(l), cy: Y(v), r: on ? 8 : 6, fill: "var(--w-hl)", stroke: on ? "var(--w-text)" : "var(--w-on-acc)", "stroke-width": on ? 2.5 : 1.5, style: "cursor:pointer" }, svB);
      p.addEventListener("click", () => { if (b2.s.classList.contains("lock")) return; pick(i); });
    });
    if (st.pt != null) {
      sv("line", { x1: X(1), x2: X(8), y1: Y(c.sigma_matrix), y2: Y(c.sigma_matrix), stroke: "var(--w-blue)", "stroke-dasharray": "6 4" }, svB);
      sv("text", { x: X(7.9), y: Y(c.sigma_matrix) + 16, "text-anchor": "end", class: "bb-l", fill: "var(--w-blue2)", text: `ODIN's whole beam at once: ${c.sigma_matrix.toFixed(2)} (your slabs)` }, svB);
    }
  }
  const i18 = c.measured ? c.measured.reduce((bi, p, i) => (Math.abs(p[0] - 1.8) < Math.abs(c.measured[bi][0] - 1.8) ? i : bi), 0) : null;
  function pick(i) {
    const [l, v] = c.measured[i];
    if (i !== i18) { rB.innerHTML = `<span class="wm-no">This point is at ${l.toFixed(2)} Å, not at the wavelength of Naver et al.</span> Which of your points sits closest to their 1.8 Å?`; st.pt = null; drawB(); return; }
    st.pt = i; save(); refresh();
  }
  b2t.innerHTML = c.measured
    ? `The yellow points are the matrix in your color images (${c.module_color}), one per band of wavelength. <b>Click the one taken at the wavelength of Naver et al.</b>`
    : `<i>Your color images of ${c.module_color} are not taken: the curve stands in for them.</i> <button class="bp-seg" id="bb-nopt">Read the curve at 1.8 Å</button>`;
  const np = b2t.querySelector("#bb-nopt"); if (np) np.onclick = () => { if (b2.s.classList.contains("lock")) return; st.pt = -1; save(); refresh(); };

  // step 3: the ratio against λ
  const b3 = step(pB, 3, "And the ratio grain / matrix?");
  el("div", { class: "bs-t", html: `Their ratio, 1.9 / 0.45 = <b>${c.ratio_18.toFixed(2)}</b>, is the ratio at 1.8 Å. Your card is in ODIN's whole beam, where the ratio of this grain is <b>${c.ratio_odin.toFixed(2)}</b> (dashed). The curve is the ratio at each wavelength (NCrystal). <b>Drag the cursor</b> from 1.8 Å to where the curve meets the dashed line.` }, b3.body);
  const svR = sv("svg", { viewBox: "0 0 520 230", class: "cr-svg bb-drag" }, b3.body);
  const rR = el("div", { class: "wm-eq" }, b3.body);
  const rAt = (l) => { const L = c.lam; if (l <= L[0]) return c.ratio[0]; for (let i = 1; i < L.length; i++) if (l <= L[i]) { const u = (l - L[i - 1]) / (L[i] - L[i - 1]); return c.ratio[i - 1] + u * (c.ratio[i] - c.ratio[i - 1]); } return c.ratio[c.ratio.length - 1]; };
  let lR = st.cross != null ? st.cross : 1.8, dragR = false;
  const rLo = Math.floor(Math.min(...c.ratio, c.ratio_18) * 2) / 2 - 0.5, rHi = Math.ceil(Math.max(...c.ratio, c.ratio_odin) * 2) / 2 + 0.25;
  function drawR() {
    svR.innerHTML = "";
    const L = 56, R = 505, T = 12, B = 185, x0 = 1, x1 = 8;
    const X = (x) => L + (R - L) * (x - x0) / (x1 - x0), Y = (v) => B - (B - T) * (v - rLo) / (rHi - rLo);
    for (let v = Math.ceil(rLo * 2) / 2; v <= rHi + 1e-6; v += 0.5) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, svR); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, svR); }
    for (let x = 1; x <= 8; x++) sv("text", { x: X(x), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: x }, svR);
    sv("text", { x: (L + R) / 2, y: 224, "text-anchor": "middle", class: "cr-ax", text: "wavelength λ (Å)" }, svR);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "Σ grain / Σ matrix" }, svR);
    sv("path", { d: c.lam.map((l, i) => `${i ? "L" : "M"}${X(l).toFixed(1)},${Y(c.ratio[i]).toFixed(1)}`).join(""), fill: "none", stroke: "var(--w-orange)", "stroke-width": 2.5 }, svR);
    sv("line", { x1: L, x2: R, y1: Y(c.ratio_odin), y2: Y(c.ratio_odin), stroke: "var(--w-blue)", "stroke-dasharray": "6 4" }, svR);
    sv("text", { x: R - 4, y: Y(c.ratio_odin) - 6, "text-anchor": "end", class: "bb-l", fill: "var(--w-blue2)", text: `ODIN's whole beam: ${c.ratio_odin.toFixed(2)}` }, svR);
    const xn = X(1.8), yn = Y(c.ratio_18);
    sv("polygon", { points: `${xn},${yn - 8} ${xn + 8},${yn} ${xn},${yn + 8} ${xn - 8},${yn}`, fill: "none", stroke: "var(--w-orange)", "stroke-width": 2.5 }, svR);
    sv("text", { x: xn + 10, y: yn + 18, class: "bb-l", fill: "var(--w-orange)", text: `Naver et al. ${c.ratio_18.toFixed(2)}` }, svR);
    const rv = rAt(lR);
    sv("line", { x1: X(lR), x2: X(lR), y1: T, y2: B, stroke: "var(--w-hl)", "stroke-width": 2 }, svR);
    sv("circle", { cx: X(lR), cy: Y(rv), r: 6, fill: "var(--w-hl)", stroke: "var(--w-on-acc)", "stroke-width": 1.5 }, svR);
    sv("rect", { x: X(lR) - 9, y: T, width: 18, height: 14, rx: 4, fill: "var(--w-hl)" }, svR);
    sv("text", { x: X(lR), y: T + 11, "text-anchor": "middle", class: "cr-tk", fill: "var(--w-on-acc)", text: "⇔" }, svR);
    svR._g = { L, R };
    const on = Math.abs(rv - c.ratio_odin) < 0.03;
    rR.innerHTML = `at λ = <b>${lR.toFixed(2)} Å</b> the ratio is <b>${rv.toFixed(2)}</b> ` + (on
      ? `<span class="wm-ok">✓ the ratio of ODIN's beam is the one of neutrons of about ${lR.toFixed(1)} Å, not of 1.8 Å. Multiplying ODIN's matrix by their ${c.ratio_18.toFixed(2)} would give a grain ${(100 * (1 - c.ratio_18 / c.ratio_odin)).toFixed(0)} % too pale: their ratio can check a measurement at 1.8 Å, not correct yours.</span>`
      : `<span class="wm-no">${rv < c.ratio_odin ? "→ further" : "← back"}</span>`);
    if (on && st.cross == null) { st.cross = +lR.toFixed(2); save(); refresh(); }
  }
  const toR = (ev) => { const r = svR.getBoundingClientRect(), g = svR._g, x = (ev.clientX - r.left) * 520 / r.width; return Math.round(20 * Math.max(1, Math.min(8, 1 + 7 * (x - g.L) / (g.R - g.L)))) / 20; };
  svR.addEventListener("pointerdown", (ev) => { if (b3.s.classList.contains("lock")) return; dragR = true; svR.setPointerCapture(ev.pointerId); lR = toR(ev); drawR(); });
  svR.addEventListener("pointermove", (ev) => { if (dragR) { lR = toR(ev); drawR(); } });
  svR.addEventListener("pointerup", () => { dragR = false; });

  // ======================================================================== the state of the steps
  function refresh() {
    if (st.b != null && !inB.value) inB.value = c.b.toFixed(0);
    if (st.lam != null && !inL.value) inL.value = "1.81";
    a1.set(false, st.b != null);
    a1v.innerHTML = st.b != null ? `<span class="wm-ok">✓ b = ${c.b.toFixed(0)} µm: the blur spreads Σ over about ${(c.b / 1000).toFixed(2)} mm.</span>` : "";
    a2.set(st.b == null, st.k != null);
    if (st.k != null) dK = D_GRAIN;
    a3.set(st.k == null, st.edge != null);
    a4.set(st.edge == null, false);
    a4t.innerHTML = st.edge == null ? "The true Σ of your grain, once found, gives its water as in part 1." :
      `Your grain really has <b>Σ = ${st.edge.toFixed(2)} cm⁻¹</b> (your card said ${c.sigma.toFixed(2)}: the blur had hidden <b>${(100 * (1 - (c.sigma - mA) / (st.edge - mA))).toFixed(0)} %</b> of its excess). Now the mixer of part 1, with this Σ:` +
      `<div class="bs-chain"><div><i>a</i>the fraction of its volume filled with water: <b>f = (Σ − Σ<sub>clast</sub>) / Σ<sub>water</sub></b>, with Σ<sub>clast</sub> = ${c.sigma_clast.toFixed(2)} and Σ<sub>water</sub> = ${c.sigma_water.toFixed(2)} cm⁻¹;</div>` +
      `<div><i>b</i>by mass: <b>water = f × 1.0 / 3.0</b> (water weighs 1.0 g/cm³, the grain about 3.0).</div></div>Type the three numbers in Q2 below.`;
    b1.set(false, st.lam != null);
    b2.set(st.lam == null, st.pt != null);
    if (st.pt != null) {
      const own = st.pt >= 0 && c.measured ? c.measured[st.pt] : null;
      rB.innerHTML = own
        ? `<span class="wm-ok">✓ Your matrix at ${own[0].toFixed(2)} Å: <b>${own[1].toFixed(3)}</b> cm⁻¹, Naver et al. at 1.8 Å: <b>${c.icon_matrix.toFixed(2)}</b>. Same neutrons, same rock, same Σ.</span> But averaged over ODIN's whole beam (dashed), the same rock gives <b>${c.sigma_matrix.toFixed(2)}</b>: it is the other neutrons, not another rock.`
        : `<span class="wm-ok">✓ At 1.8 Å the curve gives ${(c.sig_matrix[c.lam.findIndex((l) => l >= 1.8)] || 0).toFixed(2)}, Naver et al. ${c.icon_matrix.toFixed(2)}.</span> Averaged over ODIN's whole beam (dashed): <b>${c.sigma_matrix.toFixed(2)}</b>.`;
    } else if (st.lam != null && !rB.innerHTML.includes("wm-no")) rB.innerHTML = "";
    b3.set(st.pt == null, st.cross != null);
    drawK(); drawA(); drawB(); drawR();
  }
  refresh();
}
export default { render };
