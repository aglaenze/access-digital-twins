// The game of the steel modules (experiments/steel_strain, the last module, kit.game_bench): Fyr's rig holds a
// specimen of the same steel at a force nobody knows. The student shares 180 min of beam between the open beam, the
// spare specimen without load (the reference) and the specimen in the rig, chooses the regions to analyze, and sees
// what the plan gives before measuring (the error of a shift: var = ks (1/t_ref + 1/t_load) + ko / t_ob, from the
// fast twin, kit.gen_calib). Measure: Python draws the spectra (kit.game_measure) and fits them; result: the strain of
// each region. The student computes the force of the middle himself (F = −ε E A / ν), then sends a force to Fyr.
// ctx: budget, regions {name: A, mc {ks, ko}}, E, nu, lam0, points. state: plan. result (Python): regions, F, dF,
// beam, plan, sent, score.
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const NAMES = ["middle", "left end", "right end"];

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ t_ob: 20, t_ref: 60, t_load: 60, regions: ["middle"], mine: null }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: `The game · ${c.budget} min of beam to find the force of Fyr's rig` }, root);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your plan" }, pA);
  const sl = {};
  for (const [k, lab] of [["t_ob", "open beam"], ["t_ref", "spare specimen, 0 kN"], ["t_load", "specimen in the rig"]]) {
    const r = el("div", { class: "stl-row" }, pA);
    el("span", { class: "stl-l", text: lab, style: "min-width:150px" }, r);
    const i = el("input", { type: "range", min: "5", max: "120", step: "5", value: String(st[k]), class: "stl-range" }, r);
    const v = el("b", { class: "stl-v" }, r);
    sl[k] = { i, v };
    i.oninput = () => { st[k] = +i.value; draw(); };
    i.onchange = save;
  }
  const rr = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "regions analyzed", style: "min-width:150px" }, rr);
  const rb = {};
  for (const n of NAMES) {
    const b = el("button", { class: "stl-seg", text: n }, rr);
    rb[n] = b;
    b.onclick = () => {
      const s = new Set(st.regions);
      if (s.has(n)) { if (s.size > 1) s.delete(n); } else s.add(n);
      st.regions = NAMES.filter((x) => s.has(x)); save(); draw();
    };
  }
  const budget = el("div", { class: "stl-gauge" }, pA);
  const go = el("button", { class: "stl-go", text: "Measure" }, el("div", { class: "stl-row" }, pA));
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · What your plan gives" }, pB);
  const pred = el("div", {}, pB);
  const res = el("div", { class: "stl-p", style: "margin-top:12px" }, root);

  const kN = (A) => c.E * 1e9 * A * 1e-6 / c.nu / 1e3;           // kN per unit of −ε
  function sigmaF(n) {
    const m = c.regions[n].mc, s = Math.sqrt(m.ks * (1 / st.t_ref + 1 / st.t_load) + m.ko / st.t_ob);
    return { sl: s, se: s / c.lam0, sF: s / c.lam0 * kN(c.regions[n].A) };
  }
  function draw() {
    const r = model.get("result") || {};
    const done = !!(r.regions && Object.keys(r.regions).length);
    for (const k in sl) { sl[k].v.textContent = `${st[k]} min`; sl[k].i.disabled = done; }
    for (const n of NAMES) { rb[n].classList.toggle("on", st.regions.includes(n)); rb[n].disabled = done; }
    const used = st.t_ob + st.t_ref + st.t_load, left = c.budget - used, ok = left >= 0;
    budget.className = "stl-gauge " + (ok ? "ok" : "no");
    budget.innerHTML = `<div class="c">beam used</div><div class="n">${used} <span class="u">of ${c.budget} min</span></div>` +
      `<div class="c">${ok ? `${left} min left: ${Math.floor(left / 3)} bonus points if the force is right` : "over the budget: shorten a count"}</div>`;
    go.disabled = !ok || done;
    let h = "<table class='stl-tbl'><tr><th>region</th><th class='n'>section A</th><th class='n'>error of ε</th><th class='n'>error of F</th></tr>";
    let inv = 0;
    for (const n of st.regions) {
      const s = sigmaF(n); inv += 1 / (s.sF * s.sF);
      h += `<tr><td>${n}</td><td class="n">${c.regions[n].A.toFixed(1)} mm²</td><td class="n">${(s.se * 1e4).toFixed(2)} × 10⁻⁴</td><td class="n">± ${s.sF.toFixed(2)} kN</td></tr>`;
    }
    const sAll = 1 / Math.sqrt(inv);
    h += "</table>" + `<div class="stl-gauge ${sAll <= c.points[0][0] ? "ok" : "no"}"><div class="c">error of the force, regions combined</div><div class="n">± ${sAll.toFixed(2)} kN</div>` +
      `<div class="c">100 points within ${c.points[0][0]} kN of the true force, ${c.points[1][1]} within ${c.points[1][0]} kN, ${c.points[2][1]} within ${c.points[2][0]} kN</div></div>` +
      "<div class='stl-cap'>The error of a shift has two parts: the counts of the two specimens, and the open beam that divides both (its noise moves both edges together, so most of it cancels in the shift).</div>";
    pred.innerHTML = h;
    if (!done) {
      todo.innerHTML = "<b>Plan first.</b> Share the beam between the three counts and choose the regions: B gives the error of the force your plan will reach. Then <b>Measure</b>: only one measurement counts (you may start again, the last one counts).";
      res.style.display = "none"; return;
    }
    res.style.display = "";
    todo.innerHTML = "Measured. Read the strain of each region below, compute the force of the middle yourself, then send your force to Fyr.";
    let t = `<div class="stl-h">C · Your measurement (${r.beam.toFixed(0)} min of beam)</div><table class="stl-tbl"><tr><th>region</th><th class='n'>λ<sub>0</sub>, spare (Å)</th><th class='n'>λ, rig (Å)</th><th class='n'>ε (10⁻³)</th><th class='n'>F (kN)</th></tr>`;
    const okMid = st.mine != null && r.regions.middle && Math.abs(st.mine - r.regions.middle.F) <= 0.03 * Math.abs(r.regions.middle.F) + 0.05;
    for (const n of NAMES) {
      const q = r.regions[n]; if (!q) continue;
      const showF = okMid || !r.regions.middle;
      t += `<tr><td>${n}</td><td class="n">${q.lam0.toFixed(4)}</td><td class="n">${q.lam.toFixed(4)}</td><td class="n">${(q.e * 1e3).toFixed(3)} ± ${(q.de * 1e3).toFixed(3)}</td>` +
        `<td class="n">${showF ? `${q.F.toFixed(2)} ± ${q.dF.toFixed(2)}` : "?"}</td></tr>`;
    }
    t += "</table><div class='stl-cap'>The error of ε is the error of the shift λ − λ<sub>0</sub>: the noise of the open beam that divides both spectra cancels in it (Q1), so it is smaller than the errors of the two fits added.</div>";
    res.innerHTML = t;
    if (r.regions.middle && !okMid) {
      const rw = el("div", { class: "stl-row" }, res);
      el("span", { class: "stl-l", html: `the force from the <b>middle</b> (A = ${c.regions.middle.A.toFixed(1)} mm², E = ${c.E} GPa, ν = ${c.nu})`, style: "min-width:0" }, rw);
      const inp = el("input", { class: "stl-num", type: "number", step: "0.01", value: st.mine == null ? "" : String(st.mine) }, rw);
      el("span", { text: "kN" }, rw);
      const b = el("button", { class: "stl-seg", text: "Check" }, rw);
      const fb = el("div", { class: "stl-fb" }, res);
      if (st.mine != null) { fb.className = "stl-fb no"; fb.innerHTML = "Not this. Hooke and Poisson along the beam: ε = −ν σ / E, with σ = F / A. Solve for F, and put E in N/m² and A in m² (1 GPa = 10⁹ N/m², 1 mm² = 10⁻⁶ m²): F comes in newtons."; }
      b.onclick = () => { st.mine = +inp.value; save(); draw(); };
    }
    if (okMid || !r.regions.middle) {
      if (r.regions.middle) el("div", { class: "stl-fb ok", html: "Right: F = −ε E A / ν. The other regions are computed the same way, each with its own section." }, res);
      el("div", { class: "stl-read", html: `All your regions together (each weighted by 1 / error²): <b>F = ${r.F.toFixed(2)} ± ${r.dF.toFixed(2)} kN</b>.` }, res);
      const rw = el("div", { class: "stl-row" }, res);
      el("span", { class: "stl-l", text: "the force you send to Fyr", style: "min-width:0" }, rw);
      const inp = el("input", { class: "stl-num", type: "number", step: "0.01", value: r.sent != null ? String(r.sent) : "" }, rw);
      el("span", { text: "kN" }, rw);
      const b = el("button", { class: "stl-go", text: "Send to Fyr" }, rw);
      b.onclick = () => { if (inp.value !== "") model.send({ do: "send", F: +inp.value }); };
      if (r.score) el("div", { class: "stl-fb", html: `Sent: ${r.sent.toFixed(2)} kN. Fyr answers under the bench.` }, res);
    }
    const again = el("button", { class: "stl-seg", text: "Start again with another plan" }, el("div", { class: "stl-row" }, res));
    again.onclick = () => { st.mine = null; save(); model.send({ do: "again" }); };
  }
  go.onclick = () => {
    go.disabled = true; go.textContent = "Measuring...";
    model.send({ do: "measure", plan: { t_ob: st.t_ob, t_ref: st.t_ref, t_load: st.t_load, regions: st.regions } });
  };
  model.on("change:result", () => { go.textContent = "Measure"; draw(); });
  draw();
}
export default { render };
