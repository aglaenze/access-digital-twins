// The sphere bench of the nanoparticle modules (module 4, kit.sphere_bench): the student's whole curve and the model
// of full spheres in absolute units, I(Q) = φ Δρ² V P(QR) × 10⁸ + B. 1 · drag the marker onto the first dip: R from
// QR = 4.49; 2 · move R and φ until the model meets the points (χ² live, residuals below); 3 · fit R, φ, B;
// 4 · the dips: a spread of radii, a smearing of Q (the resolution), and a fit with the smearing.
// Model "state": qdip, R, phi, B, spread, smear (sliders), fit {R, phi, B, chi2, smear}, fit2 (with the smearing).
function render({ model, el: root }) {
  const c = model.get("ctx");
  const R0 = c.rg ? c.rg / Math.sqrt(0.6) : 50;
  const st = Object.assign({ qdip: 0.03, dip_in: "", dip_ok: false, R: 30, phi: 0.5, B: 0, spread: 0, smear: 0, fit: null, fit2: null }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "A model of spheres on your whole curve" }, root);
  const setStep = steps(root, ["the first dip", "R and φ by hand", "the fit", "the dips: what fills them?"]);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your curve I(Q), the model, and the residuals" }, pA);
  const svA = sv("svg", { viewBox: "0 0 640 500", class: "stl-svg" }, pA);
  const leg = el("div", { class: "np-legend" }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The model" }, pB);
  const eq = el("div", { class: "np-eq" }, pB);
  const sl = {};
  const SL = [["R", "radius R", 20, 90, 0.1, (v) => `${v.toFixed(1)} Å`], ["phi", "volume fraction φ", 0.1, 3, 0.01, (v) => `${v.toFixed(2)} %`],
    ["B", "background B", 0, 0.005, 0.0001, (v) => `${(1e3 * v).toFixed(1)} × 10⁻³`], ["spread", "spread of R", 0, 25, 0.5, (v) => `${v.toFixed(1)} %`], ["smear", "smearing of Q", 0, 20, 0.5, (v) => `${v.toFixed(1)} %`]];
  SL.forEach(([k, lab, a, b, s, f]) => {
    const row = el("div", { class: "stl-row" }, pB);
    el("span", { class: "stl-l", text: lab }, row);
    const inp = el("input", { type: "range", min: String(a), max: String(b), step: String(s), value: String(st[k]), class: "stl-range" }, row);
    const v = el("b", { class: "stl-v" }, row);
    inp.oninput = () => { st[k] = +inp.value; draw(); };
    inp.onchange = save;
    sl[k] = { row, inp, v, f };
  });
  const gauge = el("div", { class: "stl-gauge" }, pB);
  const rowF = el("div", { class: "stl-row" }, pB);
  const say = el("div", { class: "stl-fb" }, pB);
  const G = { rear: "var(--w-blue)", middle: "var(--w-green)", front: "var(--w-red)" };
  const names = Object.keys(c.groups);
  const all = []; names.forEach((g) => { const [q, I, e] = c.groups[g]; q.forEach((v, i) => all.push([v, I[i], e[i], g])); });
  all.sort((a, b) => a[0] - b[0]);
  const P = () => ({ R: st.R, phi: st.phi / 100, B: st.B, spread: st.spread / 100, smear: st.smear / 100 });
  const chi2 = (p) => { let s = 0; all.forEach(([q, I, e]) => { const r = (I - sphereI(q, p, c.drho)) / e; s += r * r; }); return s / Math.max(1, all.length - 3); };

  function drawA() {
    svA.innerHTML = "";
    const f = frame(svA, { W: 640, H: 390, B: 40, x: [0.005, 0.5], y: [1e-4, 20], logx: true, logy: true, xt: "", yt: "intensity I (cm⁻¹ sr⁻¹)" });
    all.forEach(([q, I, e, g]) => {
      if (!(I > 0)) return;
      sv("line", { x1: f.X(q), x2: f.X(q), y1: f.Y(Math.max(I - e, I * 0.05)), y2: f.Y(I + e), stroke: G[g], opacity: 0.5 }, f.g);
      sv("circle", { cx: f.X(q), cy: f.Y(I), r: 2.4, fill: G[g] }, f.g);
    });
    const p = P(), xs = [], ys = [];
    if (st.dip_ok) { for (let k = 0; k <= 300; k++) { const q = 0.005 * Math.pow(100, k / 300); xs.push(q); ys.push(sphereI(q, p, c.drho)); } curve(f, xs, ys, { color: "var(--w-text)", w: 1.8, dash: st.fit ? "" : "6 4" }); }
    // the marker of the first dip
    const xd = f.X(st.qdip);
    sv("line", { x1: xd, x2: xd, y1: f.T, y2: f.B, stroke: "var(--w-acc)", "stroke-width": 2, "stroke-dasharray": "6 4" }, svA);
    sv("rect", { x: xd - 8, y: f.T - 2, width: 16, height: 16, rx: 3, fill: "var(--w-acc)" }, svA);
    sv("text", { x: xd + 6, y: f.T + 28, class: "stl-t", text: `Q = ${st.qdip.toFixed(4)} Å⁻¹` }, svA);
    if (st.dip_ok) [4.493, 7.725, 10.904].forEach((x, k) => { const q = x / st.R; if (q < 0.5) sv("text", { x: f.X(q), y: f.B - 6 - 14 * k, "text-anchor": "middle", class: "stl-tk", stroke: "#F4F5F2", "stroke-width": 3, "paint-order": "stroke", text: `QR = ${x.toFixed(2)}` }, f.g); });
    // residuals
    const r = frame(svA, { W: 640, H: 500, T: 400, B: 44, x: [0.005, 0.5], y: [-6, 6], logx: true, yticks: [-4, 0, 4], xt: "scattering vector Q (Å⁻¹)", yt: "" });
    sv("text", { x: 13, y: 445, "text-anchor": "middle", class: "stl-ax", transform: "rotate(-90 13 445)", text: "residual (σ)" }, svA);
    sv("rect", { x: r.L, y: r.Y(2), width: r.R - r.L, height: r.Y(-2) - r.Y(2), fill: "var(--w-green)", opacity: 0.08 }, r.g);
    if (st.dip_ok) all.forEach(([q, I, e, g]) => { const v = Math.max(-5.8, Math.min(5.8, (I - sphereI(q, p, c.drho)) / e)); sv("circle", { cx: r.X(q), cy: r.Y(v), r: 2, fill: G[g] }, r.g); });
    let drag = false;
    svA.onpointerdown = (ev) => { const pt = svgXY(svA, ev); if (pt.y > f.B || Math.abs(pt.x - xd) > 30 && st.dip_ok) return; drag = true; svA.setPointerCapture(ev.pointerId); mv(pt); };
    const mv = (pt) => { if (st.dip_ok) return; st.qdip = Math.min(0.4, Math.max(0.01, f.ix(pt.x))); draw(); };
    svA.onpointermove = (ev) => { if (drag) mv(svgXY(svA, ev)); };
    svA.onpointerup = () => { if (drag) { drag = false; save(); } };
    leg.innerHTML = `<span><i style="background:var(--w-blue)"></i>rear bank</span><span><i style="background:var(--w-green)"></i>middle banks</span><span><i style="background:var(--w-red)"></i>front banks</span>${st.dip_ok ? `<span><i style="background:var(--w-text)"></i>model${st.fit ? "" : " (dashed: by hand)"}</span>` : ""}<span>below: (data − model) / error bar; green: ±2</span>`;
  }
  function panel() {
    SL.forEach(([k]) => { sl[k].v.textContent = sl[k].f(st[k]); sl[k].inp.value = st[k]; });
    const show = (k, on) => { sl[k].row.style.display = on ? "" : "none"; };
    show("R", st.dip_ok); show("phi", st.dip_ok); show("B", !!st.fit); show("spread", !!st.fit); show("smear", !!st.fit);
    const p = P(), x2 = st.dip_ok ? chi2(p) : NaN;
    eq.innerHTML = st.dip_ok ? `I(Q) = φ Δρ² V P(QR) × 10⁸ + B, with V = 4πR³/3, P(x) = [3 (sin x − x cos x) / x³]², x = QR`
      : `The first zero of P(QR) is at <b>QR = 4.49</b>: R = 4.49 / Q<sub>dip</sub>. Your marker: Q<sub>dip</sub> = ${st.qdip.toFixed(4)} Å⁻¹.`;
    gauge.className = "stl-gauge" + (st.dip_ok ? (x2 < 3 ? " ok" : " no") : "");
    gauge.style.display = st.dip_ok ? "" : "none";
    gauge.innerHTML = `<span class="c">reduced χ² of the model on your points:</span> <span class="n">${fmt(x2, 3)}</span>`;
  }
  function doFit(withSmear) {
    const p0 = [st.R, st.phi, st.B * 1e3].concat(withSmear ? [Math.max(st.smear, 2)] : []);
    const fn = (v) => { if (v[0] < 5 || v[1] <= 0 || (withSmear && (v[3] < 0 || v[3] > 30))) return 1e12; return chi2({ R: v[0], phi: v[1] / 100, B: v[2] / 1e3, spread: st.spread / 100, smear: (withSmear ? v[3] : st.smear) / 100 }); };
    const b = minimize(fn, p0, [3, 0.1, 0.5].concat(withSmear ? [2] : []), withSmear ? 500 : 350);
    st.R = b[0]; st.phi = b[1]; st.B = Math.max(0, b[2] / 1e3); if (withSmear) st.smear = b[3];
    const out = { R: st.R, phi: st.phi / 100, B: st.B, chi2: fn(b), smear: st.smear / 100, spread: st.spread / 100 };
    if (withSmear) st.fit2 = out; else st.fit = out;
    draw(); save();
  }
  function words() {
    rowF.innerHTML = ""; say.className = "stl-fb"; say.innerHTML = "";
    if (!st.dip_ok) {
      setStep(0);
      todo.innerHTML = "<b>Drag the marker</b> (dashed) onto the first dip of <b>your</b> curve, then compute R = 4.49 / Q<sub>dip</sub>.";
      el("span", { class: "stl-l", html: "R = 4.49 / Q<sub>dip</sub>" }, rowF);
      const i = el("input", { class: "np-in", type: "text", value: st.dip_in }, rowF);
      el("span", { class: "stl-tk", text: "Å" }, rowF);
      const b = el("button", { class: "stl-go", text: "Check" }, rowF);
      i.oninput = () => { st.dip_in = i.value; };
      b.onclick = () => {
        const v = +String(st.dip_in).replace(",", "."), want = 4.493 / st.qdip;
        say.className = "stl-fb no";
        if (c.rg && Math.abs(st.qdip - 4.493 / R0) / (4.493 / R0) > 0.08) { say.innerHTML = "Your marker is not on the first dip: the first deep minimum after the curve has fallen from its flat start."; return; }
        if (Math.abs(v - want) / want > 0.015) { say.innerHTML = Math.abs(v - 1 / st.qdip) / (1 / st.qdip) < 0.02 ? "Multiply by 4.49: R = 4.49 / Q<sub>dip</sub>." : "R = 4.49 / Q<sub>dip</sub>, Q<sub>dip</sub> in Å⁻¹ read at your marker: R comes in Å."; return; }
        st.dip_ok = true; st.R = Math.round(v * 10) / 10; draw(); save();
      };
      return;
    }
    const x2 = chi2(P());
    if (!st.fit) {
      setStep(1);
      todo.innerHTML = `Your dip gave R = ${st.R.toFixed(1)} Å. Now the height: <b>move R and φ</b> until the dashed model meets your points (χ² below 30), then <b>fit</b>.`;
      const b = el("button", { class: "stl-go", text: "Fit R, φ and B" }, rowF);
      b.disabled = !(x2 < 30);
      if (b.disabled) el("span", { class: "stl-cap", text: "(bring χ² below 30 by hand first: a fit starts from where you are)" }, rowF);
      b.onclick = () => { b.disabled = true; b.textContent = "Fitting..."; setTimeout(() => doFit(false), 30); };
      return;
    }
    setStep(st.fit2 ? 4 : 3);
    say.className = "stl-fb ok";
    say.innerHTML = `Your fit: <b>R = ${st.fit.R.toFixed(1)} Å</b>, <b>φ = ${(100 * st.fit.phi).toFixed(2)} %</b>, B = ${(1e3 * st.fit.B).toFixed(2)} × 10⁻³ cm⁻¹ sr⁻¹, reduced χ² = ${st.fit.chi2.toFixed(2)}`
      + (st.fit.smear > 0 || st.fit.spread > 0 ? ` (with a smearing of ${(100 * st.fit.smear).toFixed(1)} % and a spread of ${(100 * st.fit.spread).toFixed(1)} %)` : "")
      + (st.fit2 ? `<br>With the smearing fitted: R = ${st.fit2.R.toFixed(1)} Å, smearing ${(100 * st.fit2.smear).toFixed(1)} % of Q, χ² = ${st.fit2.chi2.toFixed(2)}.` : "");
    todo.innerHTML = st.fit2 ? "Compare your two fits and their residuals around the dips, then answer the questions below the bench." : "Look at the <b>residuals around the dips</b>. Move the <b>spread of R</b>, then the <b>smearing of Q</b>, and watch the dips. Then fit with the smearing.";
    const b0 = el("button", { class: "stl-seg", text: "Fit again (R, φ, B)" }, rowF);
    b0.onclick = () => { b0.textContent = "Fitting..."; setTimeout(() => doFit(false), 30); };
    const b2 = el("button", { class: "stl-go", text: "Fit with the smearing" }, rowF);
    b2.onclick = () => { b2.disabled = true; b2.textContent = "Fitting..."; setTimeout(() => doFit(true), 30); };
  }
  function draw() { drawA(); panel(); words(); }
  draw();
}

export default { render };
