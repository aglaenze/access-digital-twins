// The bank bench of the nanoparticle modules (module 5, kit.bank_bench): the student's curve, colored by detector
// bank (rear, middle, front); the student switches banks on and off and the sphere model (sasmodels, the fit of LoKI's
// analysis) is fitted on the banks kept: its R and φ with their uncertainties. Every set tried is noted by the student
// in a list (only the sets they tried). Model "state": on [groups], noted [keys].
function render({ model, el: root }) {
  const c = model.get("ctx");
  const names = Object.keys(c.groups);
  const st = Object.assign({ on: names.slice(), noted: [] }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Which detector banks carry the radius and the volume fraction?" }, root);
  const todo = el("div", { class: "stl-todo", html: "Switch banks on and off: the sphere model is fitted on the points of the banks that are on. <b>Note</b> each set you try, at least the rear alone, the front alone and all of them." }, root);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your curve, by bank" }, pA);
  const svA = sv("svg", { viewBox: "0 0 640 380", class: "stl-svg" }, pA);
  const chips = el("div", { class: "stl-row" }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The fit on the banks that are on" }, pB);
  const res = el("div", { class: "stl-gauge" }, pB);
  const rowN = el("div", { class: "stl-row" }, pB);
  const tbl = el("div", {}, pB);
  const G = { rear: "var(--w-blue)", middle: "var(--w-green)", front: "var(--w-red)" };
  const key = () => names.filter((g) => st.on.includes(g)).join("+");
  function draw() {
    svA.innerHTML = "";
    const f = frame(svA, { W: 640, H: 380, x: [0.005, 0.5], y: [1e-4, 20], logx: true, logy: true, xt: "scattering vector Q (Å⁻¹)", yt: "intensity I (cm⁻¹ sr⁻¹)" });
    names.forEach((g) => { const [q, I, e] = c.groups[g]; points(f, q, I, e, { color: G[g], r: 2.5, logy: true, op: st.on.includes(g) ? 0.95 : 0.12 }); });
    chips.innerHTML = "";
    names.forEach((g) => { const ch = el("span", { class: "np-chip" + (st.on.includes(g) ? " on" : ""), html: `<i style="display:inline-block;width:10px;height:10px;border-radius:5px;background:${G[g]};margin-right:6px"></i>${g} bank${g === "rear" ? "" : "s"}` }, chips); ch.onclick = () => { st.on = st.on.includes(g) ? st.on.filter((x) => x !== g) : st.on.concat([g]); draw(); save(); }; });
    const k = key(), r = c.fits[k];
    rowN.innerHTML = "";
    if (!r) { res.className = "stl-gauge no"; res.innerHTML = k ? "Too few points to fit." : "No bank on."; }
    else {
      res.className = "stl-gauge";
      res.innerHTML = `<span class="c">${r.n} points, Q from ${r.q_lo.toFixed(4)} to ${r.q_hi.toFixed(3)} Å⁻¹</span><br>R = <span class="n">${r.R.toFixed(2)} ± ${r.dR.toFixed(2)}</span> <span class="u">Å</span> · φ = <span class="n">${(100 * r.phi).toFixed(3)} ± ${(100 * r.dphi).toFixed(3)}</span> <span class="u">%</span>`;
      const b = el("button", { class: "stl-go", text: st.noted.includes(k) ? "Noted" : "Note this set" }, rowN);
      b.disabled = st.noted.includes(k);
      b.onclick = () => { st.noted.push(k); draw(); save(); };
    }
    tbl.innerHTML = "";
    if (st.noted.length) {
      const t = el("table", { class: "stl-tbl" }, tbl);
      t.innerHTML = "<tr><th>banks on</th><th class='n'>σ of R (Å)</th><th class='n'>σ of φ (%)</th></tr>" + st.noted.map((k2) => { const x = c.fits[k2]; return `<tr><td>${k2.replace(/\+/g, " + ")}</td><td class='n'>${x.dR.toFixed(2)}</td><td class='n'>${(100 * x.dphi).toFixed(3)}</td></tr>`; }).join("");
      el("div", { class: "stl-cap", text: "σ: the statistical uncertainty of the fit. The questions below use your list." }, tbl);
    }
  }
  draw();
}

export default { render };
