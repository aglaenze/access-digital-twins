// The Guinier bench of the nanoparticle modules (module 3, kit.guinier_bench): the student's own curve as ln I against
// Q². A · the student drags the two ends of the window; the straight line is fitted on the points inside, weighted by
// their error bars, live: Rg and Qₘₐₓ·Rg. B · every fit kept: Rg against Qₘₐₓ·Rg (where does Rg stop depending on
// the window?). C · three shapes with the same Rg, drawn to scale. Model "state": lo, hi (Q, Å⁻¹), kept [{x, rg,
// drg, n}], rg, drg, x (the fit chosen).
function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ lo: c.q[0], hi: 0.05, kept: [], rg: null, drg: null, x: null, pend: null }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The Guinier plot · your curve as ln I against Q²" }, root);
  const setStep = steps(root, ["a first window", "where the law holds", "your Rg", "the same Rg, three shapes"]);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Drag the two ends of the window (the dashed lines)" }, pA);
  const svA = sv("svg", { viewBox: "0 0 640 380", class: "stl-svg np-drag" }, pA);
  const read = el("div", { class: "stl-gauge" }, pA);
  const rowA = el("div", { class: "stl-row" }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Your fits: Rg against the end of the window" }, pB);
  const svB = sv("svg", { viewBox: "0 0 440 330", class: "stl-svg" }, pB);
  const say = el("div", { class: "stl-fb" }, pB);
  const pC = el("div", { class: "stl-p", style: "margin-top:12px" }, root);
  el("div", { class: "stl-h", text: "C · Three shapes with the same radius of gyration Rg, drawn to scale" }, pC);
  const svC = sv("svg", { viewBox: "0 0 900 230", class: "stl-svg" }, pC);

  const Q2max = 0.0036, ys = c.I.map(Math.log), es = c.I.map((v, i) => c.dI[i] / v);
  const yAll = ys.filter((v, i) => c.q[i] ** 2 <= Q2max);
  const y0 = Math.floor(Math.min(...yAll) - 0.3), y1 = Math.ceil(Math.max(...yAll) + 0.3);
  function fit(lo, hi) {
    let S = 0, Sx = 0, Sy = 0, Sxx = 0, Sxy = 0, n = 0;
    c.q.forEach((q, i) => { if (q >= lo - 1e-9 && q <= hi + 1e-9) { const x = q * q, w = 1 / (es[i] * es[i]); S += w; Sx += w * x; Sy += w * ys[i]; Sxx += w * x * x; Sxy += w * x * ys[i]; n++; } });
    if (n < 3) return null;
    const D = S * Sxx - Sx * Sx, b = (S * Sxy - Sx * Sy) / D, a = (Sxx * Sy - Sx * Sxy) / D, sb = Math.sqrt(S / D);
    if (b >= 0) return { a, b, n, rg: NaN };
    const rg = Math.sqrt(-3 * b);
    return { a, b, sb, n, rg, drg: 1.5 / rg * sb, x: hi * rg, qmax: hi };
  }
  let F = null;
  function drawA() {
    svA.innerHTML = "";
    const f = frame(svA, { W: 640, H: 380, x: [0, Q2max], y: [y0, y1], xticks: [0, 0.0005, 0.001, 0.0015, 0.002, 0.0025, 0.003, 0.0035], xlab: (v) => (1e3 * v).toFixed(1), yticks: Array.from({ length: y1 - y0 + 1 }, (_, k) => y0 + k), xt: "Q² (10⁻³ Å⁻²)", yt: "ln of the intensity I (I in cm⁻¹ sr⁻¹)" });
    sv("rect", { x: f.X(st.lo ** 2), y: f.T, width: Math.max(0, f.X(st.hi ** 2) - f.X(st.lo ** 2)), height: f.B - f.T, fill: "var(--w-acc)", opacity: 0.09 }, f.g);
    const inn = (q) => q >= st.lo - 1e-9 && q <= st.hi + 1e-9;
    c.q.forEach((q, i) => {
      if (q * q > Q2max) return;
      const col = inn(q) ? "var(--w-blue)" : "var(--w-muted)";
      sv("line", { x1: f.X(q * q), x2: f.X(q * q), y1: f.Y(ys[i] - es[i]), y2: f.Y(ys[i] + es[i]), stroke: col, opacity: 0.6 }, f.g);
      sv("circle", { cx: f.X(q * q), cy: f.Y(ys[i]), r: 2.8, fill: col }, f.g);
    });
    F = fit(st.lo, st.hi);
    if (F) curve(f, [0, Q2max], [F.a, F.a + F.b * Q2max], { color: "var(--w-red)", w: 2 });
    [["lo", st.lo], ["hi", st.hi]].forEach(([k, q]) => {
      const x = f.X(q * q);
      sv("line", { x1: x, x2: x, y1: f.T, y2: f.B, stroke: "var(--w-acc)", "stroke-width": 2, "stroke-dasharray": "6 4" }, svA);
      sv("rect", { x: x - 7, y: f.T - 2, width: 14, height: 16, rx: 3, fill: "var(--w-acc)" }, svA);
      sv("text", { x, y: f.T + 10, "text-anchor": "middle", class: "stl-tk", text: "↔" }, svA).style.fill = "var(--w-on-acc, #fff)";
    });
    let drag = null;
    svA.onpointerdown = (ev) => {
      const p = svgXY(svA, ev), q2 = Math.max(0, f.ix(p.x)), q = Math.sqrt(q2);
      drag = Math.abs(f.X(st.lo ** 2) - p.x) < Math.abs(f.X(st.hi ** 2) - p.x) ? "lo" : "hi";
      svA.setPointerCapture(ev.pointerId); move(q);
    };
    const move = (q) => {
      q = Math.min(Math.sqrt(Q2max), Math.max(c.q[0], q));
      if (drag === "lo") st.lo = Math.min(q, st.hi - 0.002); else st.hi = Math.max(q, st.lo + 0.002);
      draw();
    };
    svA.onpointermove = (ev) => { if (drag) { const p = svgXY(svA, ev); move(Math.sqrt(Math.max(0, f.ix(p.x)))); } };
    svA.onpointerup = () => { if (drag) { drag = null; save(); } };
  }
  function drawB() {
    svB.innerHTML = "";
    const rgs = st.kept.map((k) => k.rg);
    const lo = rgs.length ? Math.min(...rgs) : 30, hi = rgs.length ? Math.max(...rgs) : 50;
    const pad = Math.max(2, 0.15 * (hi - lo));
    const f = frame(svB, { W: 440, H: 330, x: [0, 3], y: [Math.floor(lo - pad), Math.ceil(hi + pad)], xticks: [0, 0.5, 1, 1.3, 2, 2.5, 3], yticks: null, xt: "end of the window, Qₘₐₓ · Rg", yt: "Rg of the fit (Å)" });
    const yt = []; const step = (hi - lo + 2 * pad) > 12 ? 5 : (hi - lo + 2 * pad) > 5 ? 2 : 1;
    for (let v = Math.ceil((lo - pad) / step) * step; v <= hi + pad; v += step) yt.push(v);
    yt.forEach((v) => { sv("line", { x1: f.L - 5, x2: f.L, y1: f.Y(v), y2: f.Y(v), stroke: "var(--w-muted)" }, svB); sv("text", { x: f.L - 8, y: f.Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: v }, svB); sv("line", { x1: f.L, x2: f.R, y1: f.Y(v), y2: f.Y(v), stroke: "var(--w-grid)" }, f.g); });
    sv("rect", { x: f.X(1.3), y: f.T, width: f.X(3) - f.X(1.3), height: f.B - f.T, fill: "var(--w-red)", opacity: 0.07 }, f.g);
    sv("text", { x: f.X(1.3) + 6, y: f.T + 14, class: "stl-tk", text: "Qₘₐₓ · Rg > 1.3" }, f.g);
    st.kept.forEach((k, j) => {
      const chosen = st.x != null && Math.abs(k.x - st.x) < 1e-9;
      sv("line", { x1: f.X(k.x), x2: f.X(k.x), y1: f.Y(k.rg - k.drg), y2: f.Y(k.rg + k.drg), stroke: "var(--w-blue)" }, f.g);
      const d = sv("circle", { cx: f.X(k.x), cy: f.Y(k.rg), r: chosen ? 7 : 4.5, fill: chosen ? "var(--w-hl)" : "var(--w-blue)", stroke: "var(--w-text)", "stroke-width": chosen ? 1.5 : 0 }, f.g);
      d.style.cursor = "pointer";
      d.addEventListener("click", () => { if (!ready()) return; st.rg = k.rg; st.drg = k.drg; st.x = k.x; draw(); save(); });
    });
  }
  function drawC() {
    svC.innerHTML = "";
    if (st.rg == null) { sv("text", { x: 450, y: 115, "text-anchor": "middle", class: "stl-t", text: "(once you have chosen your Rg in B)" }, svC); return; }
    const u = 40;                                         // px for one Rg
    const shapes = [
      ["a full sphere", "R = √(5/3) · Rg ≈ 1.29 Rg", (g, x) => sv("circle", { cx: x, cy: 100, r: 1.291 * u, fill: "var(--w-blue)", opacity: 0.55, stroke: "var(--w-blue)" }, g)],
      ["a hollow shell, thin", "R = Rg", (g, x) => sv("circle", { cx: x, cy: 100, r: u, fill: "none", stroke: "var(--w-green)", "stroke-width": 4 }, g)],
      ["a thin rod", "length = √12 · Rg ≈ 3.46 Rg", (g, x) => sv("rect", { x: x - 1.732 * u, y: 95, width: 3.464 * u, height: 10, rx: 5, fill: "var(--w-red)", opacity: 0.8 }, g)],
    ];
    shapes.forEach(([name, rel, draw_], k) => {
      const x = 150 + 300 * k;
      draw_(svC, x);
      sv("line", { x1: x, x2: x + u, y1: 168, y2: 168, stroke: "var(--w-text)", "stroke-width": 2 }, svC);
      sv("text", { x: x + u / 2, y: 162, "text-anchor": "middle", class: "stl-tk", text: "Rg" }, svC);
      sv("text", { x, y: 196, "text-anchor": "middle", class: "stl-t", text: name }, svC);
      sv("text", { x, y: 214, "text-anchor": "middle", class: "stl-tk", text: rel }, svC);
    });
  }
  const ready = () => st.kept.some((k) => k.x <= 1.3) && st.kept.some((k) => k.x > 1.8) && st.kept.length >= 3;
  function words() {
    rowA.innerHTML = "";
    if (F && isFinite(F.rg)) {
      read.className = "stl-gauge";
      read.innerHTML = `<span class="c">the straight line fitted on the ${F.n} blue points: slope</span> <span class="n">b = ${F.b.toFixed(0)} ± ${F.sb.toFixed(0)}</span> <span class="u">Å²</span> · <span class="c">the window ends at</span> <b>Qₘₐₓ = ${F.qmax.toFixed(4)} Å⁻¹</b>`;
      if (!st.pend) {
        const b = el("button", { class: "stl-go", text: "Keep this fit" }, rowA);
        b.onclick = () => { st.pend = { b: F.b, qmax: F.qmax, rg: F.rg, drg: F.drg, x: F.x, n: F.n, in1: "", in2: "" }; draw(); save(); };
      }
    } else { read.className = "stl-gauge no"; read.innerHTML = F ? "The line goes up: no Rg from these points." : "Fewer than 3 points in the window."; }
    const c1 = el("button", { class: "stl-seg", text: "Clear my fits" }, rowA);
    c1.onclick = () => { st.kept = []; st.rg = st.drg = st.x = null; st.pend = null; draw(); save(); };
    if (st.pend) {
      const p = st.pend, box = el("div", { class: "np-eq", style: "width:100%" }, rowA);
      box.innerHTML = `The fit you keep: b = ${p.b.toFixed(0)} Å², Qₘₐₓ = ${p.qmax.toFixed(4)} Å⁻¹. Compute:`;
      const mk = (lab, key, unit) => { const r = el("div", { class: "stl-row" }, box); el("span", { class: "stl-l", html: lab }, r); const i = el("input", { class: "np-in", type: "text", value: p[key] }, r); el("span", { class: "stl-tk", text: unit }, r); i.oninput = () => { p[key] = i.value; }; return r; };
      mk("Rg = √(−3 b)", "in1", "Å"); mk("Qₘₐₓ · Rg", "in2", "(no unit)");
      const fb = el("div", { class: "stl-fb no" }, box);
      const b = el("button", { class: "stl-go", text: "Check and keep" }, box);
      b.onclick = () => {
        const v1 = +String(p.in1).replace(",", "."), v2 = +String(p.in2).replace(",", ".");
        if (!(Math.abs(v1 - p.rg) / p.rg < 0.015)) { fb.innerHTML = Math.abs(v1 - Math.sqrt(-p.b)) / Math.sqrt(-p.b) < 0.02 ? "Rg = √(−3 b): did you forget the 3?" : Math.abs(v1 + 3 * p.b) < 1 ? "Take the square root of −3 b." : "Rg = √(−3 × b), with b (negative) in Å²: Rg comes in Å."; return; }
        if (!(Math.abs(v2 - p.qmax * v1) / (p.qmax * v1) < 0.03)) { fb.innerHTML = "Qₘₐₓ · Rg: multiply the end of the window Qₘₐₓ (Å⁻¹) by your Rg (Å)."; return; }
        st.kept.push({ x: v2, rg: v1, drg: p.drg, n: p.n }); st.pend = null; draw(); save();
      };
      const b2 = el("button", { class: "stl-seg", text: "Cancel" }, box); b2.onclick = () => { st.pend = null; draw(); save(); };
    }
    say.className = "stl-fb";
    if (!st.kept.length) { setStep(0); todo.innerHTML = "<b>Drag the ends of the window</b> (the dashed lines): a straight line is fitted on the points inside. <b>Keep</b> a fit, and compute its Rg."; say.innerHTML = ""; return; }
    if (!ready()) { setStep(1); todo.innerHTML = "<b>Keep fits with windows that end farther and farther</b>: at least three, some with Qₘₐₓ · Rg below 1.3 and one beyond 1.8. Watch your Rg in B."; say.innerHTML = `${st.kept.length} fit${st.kept.length > 1 ? "s" : ""} kept.`; return; }
    if (st.rg == null) { setStep(2); todo.innerHTML = "Where does your Rg stop depending on the end of the window? <b>Click in B the fit you trust</b>: that is your Rg."; say.innerHTML = ""; return; }
    setStep(3);
    say.className = st.x <= 1.3 ? "stl-fb ok" : "stl-fb no";
    say.innerHTML = st.x <= 1.3 ? `You chose Rg = <b>${st.rg.toFixed(1)} Å</b> (Qₘₐₓ · Rg = ${st.x.toFixed(2)}).` : `This window ends at Qₘₐₓ · Rg = ${st.x.toFixed(2)}, beyond 1.3, where the Guinier law no longer holds. Choose another fit.`;
    todo.innerHTML = "Rg is a size whatever the shape. To turn it into a radius you need a shape: see C, then the questions.";
  }
  function draw() { drawA(); drawB(); drawC(); words(); }
  draw();
}

export default { render };
