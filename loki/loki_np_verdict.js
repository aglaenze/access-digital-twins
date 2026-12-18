// The verdict bench of the nanoparticle modules (module 5, kit.verdict_bench): Fyr's window of 4.5-5.5 nm on a ruler;
// the student converts their radius and its uncertainty to nm and computes the gap between their two analyses
// (sphere fit and Guinier); each number, once right, is drawn on the ruler. The verdict itself is the first question of the
// page. Model "state": in {r, s, d} (typed), ok {r, s, d}.
function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ in: { r: "", s: "", d: "" }, ok: { r: false, s: false, d: false } }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  const R = c.R_mine ?? c.R_fit, dR = c.dR_fit, Rg = c.R_g;
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Your radius against Fyr's window" }, root);
  const setStep = steps(root, ["your radius in nm", "its statistical uncertainty", "the gap between your two analyses"]);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · What you have (module 4 and module 3)" }, pA);
  el("div", { class: "np-eq", html: `Sphere fit: R = <b>${R.toFixed(1)} Å</b>; its statistical uncertainty (fit of LoKI's analysis): σ<sub>R</sub> = <b>${dR.toFixed(2)} Å</b>`
    + (Rg ? `<br>Guinier: R<sub>G</sub> = √(5/3) · Rg = <b>${Rg.toFixed(1)} Å</b>` : "") + "<br>1 nm = 10 Å" }, pA);
  const box = el("div", {}, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The ruler (radius, nm)" }, pB);
  const svB = sv("svg", { viewBox: "0 0 520 180", class: "stl-svg" }, pB);
  const ITEMS = [["r", "R in nm", "nm", R / 10, "R (nm) = R (Å) / 10."],
    ["s", "σ<sub>R</sub> in nm", "nm", dR / 10, "σ<sub>R</sub> (nm) = σ<sub>R</sub> (Å) / 10."],
    ["d", "|R − R<sub>G</sub>| in nm", "nm", Rg ? Math.abs(R - Rg) / 10 : null, "The gap: |R − R<sub>G</sub>|, both in Å, then / 10."]];
  function drawBox() {
    box.innerHTML = "";
    ITEMS.forEach(([k, lab, unit, want, hint], j) => {
      if (want == null) return;
      if (j > 0 && !st.ok[ITEMS[j - 1][0]]) return;
      const r = el("div", { class: "stl-row" }, box);
      el("span", { class: "stl-l", html: lab }, r);
      const i = el("input", { class: "np-in", type: "text", value: st.in[k] }, r);
      el("span", { class: "stl-tk", text: unit }, r);
      const b = el("button", { class: "stl-seg", text: "Check" }, r);
      const fb = el("div", { class: "stl-fb" + (st.ok[k] ? " ok" : "") }, box);
      if (st.ok[k]) fb.textContent = "Right: drawn on the ruler.";
      i.oninput = () => { st.in[k] = i.value; };
      b.onclick = () => {
        const v = +String(st.in[k]).replace(",", ".");
        const tol = Math.max(0.01 * Math.abs(want), k === "s" ? 0.0006 : 0.006);
        if (Math.abs(v - want) <= tol) { st.ok[k] = true; draw(); save(); return; }
        fb.className = "stl-fb no"; fb.innerHTML = Math.abs(v - 10 * want) <= 10 * tol ? "That is in Å: the box asks nm." : hint;
      };
    });
  }
  function drawB() {
    svB.innerHTML = "";
    const x0 = 3.5, x1 = 6.5, L = 30, Rr = 500, X = (v) => L + (Rr - L) * (v - x0) / (x1 - x0), y = 80;
    sv("rect", { x: X(c.lo / 10), y: y - 30, width: X(c.hi / 10) - X(c.lo / 10), height: 60, fill: "var(--w-green)", opacity: 0.14 }, svB);
    sv("text", { x: (X(c.lo / 10) + X(c.hi / 10)) / 2, y: y - 36, "text-anchor": "middle", class: "stl-t", text: "Fyr's window: released" }, svB);
    sv("line", { x1: L, x2: Rr, y1: y + 30, y2: y + 30, stroke: "var(--w-muted)" }, svB);
    for (let v = 3.5; v <= 6.501; v += 0.25) { const maj = Math.abs(v * 2 - Math.round(v * 2)) < 1e-6; sv("line", { x1: X(v), x2: X(v), y1: y + 30, y2: y + (maj ? 37 : 34), stroke: "var(--w-muted)" }, svB); if (maj) sv("text", { x: X(v), y: y + 52, "text-anchor": "middle", class: "stl-tk", text: v.toFixed(1) }, svB); }
    sv("text", { x: (L + Rr) / 2, y: y + 72, "text-anchor": "middle", class: "stl-ax", text: "radius of the particles, R (nm)" }, svB);
    [c.lo / 10, c.hi / 10].forEach((v) => sv("line", { x1: X(v), x2: X(v), y1: y - 30, y2: y + 30, stroke: "var(--w-green)", "stroke-width": 2 }, svB));
    if (st.ok.r) {
      const r = +st.in.r;
      if (st.ok.d) { const d = +st.in.d; sv("rect", { x: X(r - d), y: y - 6, width: Math.max(2, X(r + d) - X(r - d)), height: 12, fill: "var(--w-orange, #e39a2d)", opacity: 0.45 }, svB); }
      if (st.ok.s) { const s = +st.in.s; sv("line", { x1: X(r - s), x2: X(r + s), y1: y, y2: y, stroke: "var(--w-text)", "stroke-width": 3 }, svB); }
      sv("circle", { cx: X(r), cy: y, r: 5, fill: "var(--w-red)" }, svB);
      sv("text", { x: X(r), y: y - 12, "text-anchor": "middle", class: "stl-t", text: "your R" }, svB);
    }
  }
  function words() {
    const k = !st.ok.r ? 0 : !st.ok.s ? 1 : (Rg && !st.ok.d) ? 2 : 3;
    setStep(k);
    todo.innerHTML = ["Convert your radius to <b>nm</b>: Fyr's window is in nm.", "Its <b>statistical uncertainty</b> σ<sub>R</sub>, in nm: what counting alone leaves uncertain.",
      "Your two analyses do not assume the same things (module 3: any shape; module 4: full spheres). Their <b>gap</b> |R − R<sub>G</sub>| is a check of the model, which the statistical uncertainty does not include.",
      "Everything is on the ruler (black: σ<sub>R</sub>; orange: the gap of your two analyses). Your verdict is the first question below."][k];
  }
  function draw() { drawBox(); drawB(); words(); }
  draw();
}

export default { render };
