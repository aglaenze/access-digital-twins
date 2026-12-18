// The configuration bench of the nanoparticle modules (module 5, kit.config_bench): Fyr's next particles are four
// times larger (R = 200 Å, Rg = 155 Å). The student computes where their Guinier range ends (Q·Rg = 1.3); the line
// is drawn at the student's value on their curve with Tomas's settings, and on the curve of the 8 m collimation once
// measured; the points below it are highlighted. The neutrons per second of each count are read from the logbook.
// Model "state": qin (typed), q_ok.
function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ qin: "", q_ok: false }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Larger particles · where does their Guinier range end, and which configuration reaches it?" }, root);
  const setStep = steps(root, ["the end of their Guinier range", "your two configurations"]);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your batch, measured with each configuration" }, pA);
  const svA = sv("svg", { viewBox: "0 0 640 400", class: "stl-svg" }, pA);
  const leg = el("div", { class: "np-legend" }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Compute" }, pB);
  el("div", { class: "np-eq", html: `Fyr's next particles: R = 200 Å, so Rg = √(3/5) · R = <b>${c.rg_large.toFixed(0)} Å</b>.<br>The Guinier law holds while Q · Rg &lt; 1.3: the range ends at Q<sub>G</sub> = 1.3 / Rg.` }, pB);
  const row = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", html: "Q<sub>G</sub> = 1.3 / Rg" }, row);
  const inp = el("input", { class: "np-in", type: "text", value: st.qin }, row);
  el("span", { class: "stl-tk", text: "Å⁻¹" }, row);
  const btn = el("button", { class: "stl-seg", text: "Check" }, row);
  const fb = el("div", { class: "stl-fb" }, pB);
  const rates = el("div", { class: "np-eq" }, pB);
  const qg = 1.3 / c.rg_large;
  inp.oninput = () => { st.qin = inp.value; };
  btn.onclick = () => {
    const v = +String(st.qin).replace(",", ".");
    if (Math.abs(v - qg) / qg < 0.02) { st.q_ok = true; draw(); save(); return; }
    fb.className = "stl-fb no";
    fb.innerHTML = Math.abs(v - 1.3 / 200) / (1.3 / 200) < 0.02 ? "That uses R: the condition is on Rg." : Math.abs(v - c.rg_large / 1.3) / (c.rg_large / 1.3) < 0.02 ? "Upside down: Q<sub>G</sub> = 1.3 / Rg." : "Q<sub>G</sub> = 1.3 / Rg, with Rg in Å: Q<sub>G</sub> comes in Å⁻¹.";
  };
  function draw() {
    svA.innerHTML = "";
    const f = frame(svA, { W: 640, H: 400, x: [0.002, 0.5], y: [1e-3, 20], logx: true, logy: true, xt: "scattering vector Q (Å⁻¹)", yt: "intensity I (cm⁻¹ sr⁻¹)" });
    const qv = st.q_ok ? +st.qin : null;
    const put = (cv, col) => { if (!cv) return; const [q, I, e] = cv; q.forEach((x, i) => { if (!(I[i] > 0)) return; const below = qv != null && x < qv; sv("circle", { cx: f.X(x), cy: f.Y(I[i]), r: below ? 4.2 : 2.3, fill: col, opacity: below ? 1 : 0.55, stroke: below ? "var(--w-text)" : "none" }, f.g); }); };
    put(c.c3, "var(--w-blue)"); put(c.c8, "var(--w-pink, #b04fb0)");
    if (qv != null) {
      sv("rect", { x: f.L, y: f.T, width: f.X(qv) - f.L, height: f.B - f.T, fill: "var(--w-acc)", opacity: 0.1 }, f.g);
      sv("line", { x1: f.X(qv), x2: f.X(qv), y1: f.T, y2: f.B, stroke: "var(--w-acc)", "stroke-width": 2, "stroke-dasharray": "6 4" }, f.g);
      sv("text", { x: f.X(qv) + 6, y: f.T + 16, class: "stl-t", text: "your line: the Guinier range of the 20 nm particles lies left of it" }, f.g);
    }
    leg.innerHTML = `<span><i style="background:var(--w-blue)"></i>3 m collimation, detector at 5 m (Tomas's settings)</span>` + (c.c8 ? `<span><i style="background:var(--w-pink, #b04fb0)"></i>8 m collimation, detector at 10 m</span>` : `<span>8 m collimation: not measured yet</span>`) + (qv != null ? "<span>large dots: below your Q<sub>G</sub></span>" : "");
    const rr = (v) => v ? `${(v / 1e6).toFixed(2)} million` : "(not in the logbook)";
    rates.innerHTML = `Neutrons detected per second from your batch (the logbook of LoKI):<br>3 m collimation: <b>${rr(c.rate3)}</b>` + (c.c8 ? `<br>8 m collimation: <b>${rr(c.rate8)}</b>` : "");
    if (!st.q_ok) { setStep(0); todo.innerHTML = "Compute in B where the Guinier range of Fyr's <b>next</b> particles ends. Your line will be drawn on your curve."; fb.innerHTML = ""; }
    else { setStep(1); fb.className = "stl-fb ok"; fb.innerHTML = "Right: the dashed line."; todo.innerHTML = c.c8 ? "Compare the points left of your line in the two configurations, and the neutrons per second of each: questions below." : "Look at the points of Tomas's settings left of your line. Then measure the 8 m collimation (below) and open this bench again."; }
  }
  draw();
}

export default { render };
