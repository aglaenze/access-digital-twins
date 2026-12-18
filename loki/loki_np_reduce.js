// The subtraction bench of the nanoparticle modules (module 2, kit.reduce_bench): the student's batch and solvent,
// each reduced alone by esssans (wavelength, Q, monitor, transmission, solid angle, thickness), in cm⁻¹ sr⁻¹. The
// student subtracts a part f of the solvent and watches the curve of the particles appear; then sees which detector
// bank gave which points. Model "state": f, found (the f kept), banks (colors by bank seen).
function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ f: 0, found: null, banks: false }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The subtraction · your batch minus your solvent" }, root);
  const setStep = steps(root, ["subtract the solvent", "the three banks"]);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your two counts, reduced, and what is left" }, pA);
  const svA = sv("svg", { viewBox: "0 0 640 400", class: "stl-svg" }, pA);
  const leg = el("div", { class: "np-legend" }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · How much of the solvent to subtract" }, pB);
  const row = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", text: "f × solvent" }, row);
  const sF = el("input", { type: "range", min: "0", max: "1.6", step: "0.01", value: String(st.f), class: "stl-range" }, row);
  const vF = el("b", { class: "stl-v" }, row);
  const eq = el("div", { class: "np-eq" }, pB);
  const gauge = el("div", {}, pB);
  const say = el("div", { class: "stl-fb" }, pB);
  const rowB = el("div", { class: "stl-row" }, pB);
  const GC = { rear: "var(--w-blue)", middle: "var(--w-green)", front: "var(--w-red)" };
  const names = Object.keys(c.sample).filter((g) => c.solvent[g]);
  // the solvent on the Q points of the sample (same bins: matched by value)
  const pair = {};
  names.forEach((g) => {
    const [qs, Is, es] = c.sample[g], [qb, Ib, eb] = c.solvent[g], m = new Map(qb.map((q, i) => [q.toPrecision(4), i]));
    const q = [], I = [], e = [], b = [], be = [];
    qs.forEach((qq, i) => { const j = m.get(qq.toPrecision(4)); if (j != null) { q.push(qq); I.push(Is[i]); e.push(es[i]); b.push(Ib[j]); be.push(eb[j]); } });
    pair[g] = { q, I, e, b, be };
  });
  const highQ = (f) => {                   // the weighted mean of what is left above Q = 0.25 Å⁻¹ (the particles there: ~0)
    let n = 0, d = 0;
    names.forEach((g) => { const p = pair[g]; p.q.forEach((q, i) => { if (q > 0.25) { const v = p.I[i] - f * p.b[i], s2 = p.e[i] ** 2 + f * f * p.be[i] ** 2, w = 1 / s2; n += w * v; d += w; } }); });
    return d ? [n / d, 1 / Math.sqrt(d)] : [NaN, NaN];
  };
  function draw() {
    svA.innerHTML = "";
    const f = frame(svA, { W: 640, H: 400, x: [0.005, 0.5], y: [1e-3, 10], logx: true, logy: true, xt: "scattering vector Q (Å⁻¹)", yt: "intensity I (cm⁻¹ sr⁻¹)" });
    const fv = st.f;
    names.forEach((g) => {
      const p = pair[g];
      if (!st.banks) {
        points(f, p.q, p.I, null, { color: "var(--w-text2)", r: 2.2, op: 0.55, logy: true });
        points(f, p.q, p.b, null, { color: "var(--w-cyan, #3aa6c4)", r: 2.2, op: 0.55, logy: true });
      }
      const v = p.q.map((_, i) => p.I[i] - fv * p.b[i]), e = p.q.map((_, i) => Math.sqrt(p.e[i] ** 2 + fv * fv * p.be[i] ** 2));
      if (fv > 0) points(f, p.q, v, e, { color: st.banks ? GC[g] : "var(--w-red)", r: 2.8, logy: true, below: f.B });
    });
    leg.innerHTML = st.banks
      ? `<span><i style="background:var(--w-blue)"></i>rear bank</span><span><i style="background:var(--w-green)"></i>middle banks</span><span><i style="background:var(--w-red)"></i>front banks</span>`
      : `<span><i style="background:var(--w-text2)"></i>your batch, alone</span><span><i style="background:var(--w-cyan, #3aa6c4)"></i>your solvent, alone</span><span><i style="background:var(--w-red)"></i>batch − f × solvent</span><span>▼ at the bottom: below zero</span>`;
    vF.textContent = fv.toFixed(2);
    eq.innerHTML = `I<sub>particles</sub>(Q) = I<sub>batch</sub>(Q) − f × I<sub>solvent</sub>(Q), at every Q`;
    const [m, dm] = highQ(fv);
    gauge.style.display = "none";
    words(m, dm);
  }
  function words(m, dm) {
    rowB.innerHTML = "";
    if (st.found == null) {
      setStep(0);
      todo.innerHTML = "Gray: your <b>batch</b>, reduced alone. Blue: your <b>solvent</b>, reduced alone. At large Q they nearly meet: there the batch is mostly D₂O. <b>Drag f</b> until only the particles are left.";
      if (st.f === 0) { say.className = "stl-fb"; say.innerHTML = ""; }
      else if (m > 3 * dm) { say.className = "stl-fb no"; say.innerHTML = "Too little: at large Q a flat level is left, the D₂O and the cell still in."; }
      else if (m < -3 * dm) { say.className = "stl-fb no"; say.innerHTML = "Too much: at large Q what is left goes below zero (▼). You took away more solvent than the batch holds."; }
      else { say.className = "stl-fb ok"; say.innerHTML = `At large Q, the red points scatter around zero. Keep f = ${st.f.toFixed(2)}?`; const b = el("button", { class: "stl-go", text: "Keep this f" }, rowB); b.onclick = () => { st.found = st.f; draw(); save(); }; }
      return;
    }
    setStep(st.banks ? 2 : 1);
    say.className = "stl-fb ok";
    say.innerHTML = `You kept f = ${st.found.toFixed(2)}. Why that value: a question below the bench.`;
    todo.innerHTML = st.banks ? "Look where two banks overlap in Q (questions below the bench)." : "The red points are the curve of the <b>particles</b>, I(Q). They come from three detector banks. <b>Color them by bank</b>.";
    const b = el("button", { class: "stl-seg" + (st.banks ? " on" : ""), text: st.banks ? "colored by bank" : "color by bank" }, rowB);
    b.onclick = () => { st.banks = !st.banks; draw(); save(); };
  }
  sF.oninput = () => { st.f = +sF.value; draw(); };
  sF.onchange = save;
  draw();
}

export default { render };
