// The sample changer bench of the nanoparticle modules (module 1, kit.changer_bench): the three positions of the
// changer (empty, the solvent in its quartz cell, the batch in its quartz cell). 1 · the student says what scatters
// neutrons in each; 2 · which difference leaves the particles alone; 3 · what the empty position is for.
// Model "state": put {pos: [items]}, checked, diff ([a, b]), empty (the choice).
function render({ model, el: root }) {
  const st = Object.assign({ put: { 1: [], 2: [], 3: [] }, checked: false, diff: [], empty: null }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  const ITEMS = [["cell", "quartz cell walls"], ["d2o", "heavy water D₂O"], ["si", "silica particles"]];
  const TRUE = { 1: [], 2: ["cell", "d2o"], 3: ["cell", "d2o", "si"] };
  const NAMES = { 1: "Position 1 · empty", 2: "Position 2 · the solvent", 3: "Position 3 · your batch" };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The sample changer · what does each position put in the beam?" }, root);
  const setStep = steps(root, ["what scatters in each", "the difference that keeps the particles", "the empty position"]);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-three" }, root);
  const slots = {};
  [1, 2, 3].forEach((p) => {
    const b = el("div", { class: "np-slot" }, grid);
    el("h4", { text: NAMES[p] }, b);
    const g = sv("svg", { viewBox: "0 0 300 120", class: "stl-svg" }, b);
    const chips = el("div", {}, b);
    const fb = el("div", { class: "stl-fb" }, b);
    slots[p] = { b, g, chips, fb };
  });
  const row = el("div", { class: "stl-row" }, root);
  const say = el("div", { class: "stl-fb" }, root);
  const say2 = el("div", { class: "stl-fb no" }, root);

  function cell(g, p) {
    g.innerHTML = "";
    sv("line", { x1: 0, x2: 300, y1: 60, y2: 60, stroke: "var(--w-beam)", "stroke-width": 10, opacity: 0.35 }, g);
    sv("text", { x: 4, y: 48, class: "stl-tk", text: "neutrons →" }, g);
    sv("rect", { x: 120, y: 18, width: 60, height: 84, rx: 6, fill: "none", stroke: "var(--w-muted)", "stroke-dasharray": p === 1 ? "4 3" : "" }, g);
    if (p > 1) {
      sv("rect", { x: 135, y: 24, width: 30, height: 72, fill: "var(--w-cyan, #7cc3d6)", opacity: 0.35, stroke: "var(--w-text2)", "stroke-width": 2.5 }, g);
      if (p === 3) for (let k = 0; k < 26; k++) sv("circle", { cx: 138 + 24 * ((k * 0.618034) % 1), cy: 28 + 64 * ((k * 0.7548 + 0.13) % 1), r: 2, fill: "var(--w-text)" }, g);
    } else sv("text", { x: 150, y: 64, "text-anchor": "middle", class: "stl-tk", text: "nothing" }, g);
    sv("text", { x: 150, y: 116, "text-anchor": "middle", class: "stl-tk", text: p === 1 ? "empty holder" : p === 2 ? "D₂O in a quartz cell" : "particles in D₂O, same cell" }, g);
  }
  function draw() {
    [1, 2, 3].forEach((p) => {
      const s = slots[p]; cell(s.g, p); s.chips.innerHTML = "";
      el("div", { class: "stl-cap", text: "What scatters neutrons here? (click)" }, s.chips);
      ITEMS.forEach(([k, name]) => {
        const on = st.put[p].includes(k);
        let cls = "np-chip" + (on ? " on" : "");
        if (st.checked) cls += (on === TRUE[p].includes(k)) ? " ok" : " no";
        const ch = el("span", { class: cls, text: name }, s.chips);
        ch.onclick = () => { if (st.diff.length) return; const a = st.put[p]; st.put[p] = on ? a.filter((x) => x !== k) : a.concat([k]); st.checked = false; draw(); save(); };
      });
      const right = ITEMS.every(([k]) => st.put[p].includes(k) === TRUE[p].includes(k));
      s.fb.className = "stl-fb" + (st.checked ? (right ? " ok" : " no") : "");
      s.fb.innerHTML = !st.checked ? "" : right ? "Right." : p === 1 ? "Nothing is in the beam: nothing scatters." : p === 2 ? "The cell has quartz walls, and the liquid scatters too." : "The batch is the particles <i>and</i> the D₂O around them, in the same kind of cell.";
      s.b.style.outline = st.diff.includes(p) ? "3px solid var(--w-acc)" : "";
      s.b.onclick = (ev) => {
        if (!allRight() || st.diff.length >= 2 || ev.target.classList.contains("np-chip")) return;
        if (!st.diff.includes(p)) { st.diff.push(p); draw(); save(); }
      };
      s.b.style.cursor = allRight() && st.diff.length < 2 ? "pointer" : "";
    });
    words();
  }
  const allRight = () => st.checked && [1, 2, 3].every((p) => ITEMS.every(([k]) => st.put[p].includes(k) === TRUE[p].includes(k)));
  function words() {
    row.innerHTML = ""; say.innerHTML = ""; say.className = "stl-fb"; say2.innerHTML = "";
    if (!allRight()) {
      setStep(0);
      todo.innerHTML = "Every count measures <b>all</b> that scatters neutrons in the beam. For each position, <b>click what scatters</b>, then <b>Check</b>.";
      const b = el("button", { class: "stl-go", text: "Check" }, row);
      b.onclick = () => { st.checked = true; draw(); save(); };
      return;
    }
    if (st.diff.length < 2 || !(st.diff[0] === 3 && st.diff[1] === 2)) {
      setStep(1);
      todo.innerHTML = "Fyr wants the particles <b>alone</b>. Which count minus which one leaves them? <b>Click the position you start from, then the one you subtract</b>.";
      if (st.diff.length === 2) {
        say.className = "stl-fb no";
        say.innerHTML = `Position ${st.diff[0]} − position ${st.diff[1]} leaves ${diffWords(st.diff[0], st.diff[1])}. Try again.`;
        const b = el("button", { class: "stl-seg", text: "Choose again" }, row);
        b.onclick = () => { st.diff = []; draw(); save(); };
      } else if (st.diff.length === 1) say.innerHTML = `From position ${st.diff[0]}: now the one you subtract.`;
      return;
    }
    setStep(st.empty === "t" ? 3 : 2);
    say.className = "stl-fb ok";
    say.innerHTML = "Position 3 − position 2: cell − cell, D₂O − D₂O, only the <b>particles</b> are left (each count first corrected for the neutrons it lets through, module 2).";
    todo.innerHTML = "Then why count <b>position 1</b>, where nothing scatters? Choose.";
    const opts = [["t", "Its full beam, on the monitor behind the sample, tells what fraction the cells let through (the transmission)."], ["n", "It measures the noise of the detector, to subtract it."], ["s", "It checks the size of the beam stop."]];
    const box = el("div", {}, row);
    opts.forEach(([k, txt]) => {
      const ch = el("span", { class: "np-chip" + (st.empty === k ? (k === "t" ? " on ok" : " on no") : ""), text: txt }, box);
      ch.onclick = () => { st.empty = k; draw(); save(); };
    });
    if (st.empty && st.empty !== "t") say2.innerHTML = st.empty === "n" ? "The detector hardly counts anything without neutrons. What changes on the monitor behind the sample between a cell in the beam and no cell?" : "The beam stop does not move. What does the full beam give that a cell in the beam cannot?";
    if (st.empty === "t") todo.innerHTML = "All three understood: the <b>batch</b> and the <b>solvent</b> give the particles by difference, the <b>empty beam</b> gives what each cell lets through. Now count them.";
  }
  function diffWords(a, b) {
    const left = ITEMS.filter(([k]) => TRUE[a].includes(k) && !TRUE[b].includes(k)).map(([, n]) => n);
    const neg = ITEMS.filter(([k]) => TRUE[b].includes(k) && !TRUE[a].includes(k)).map(([, n]) => n);
    if (!left.length && !neg.length) return "nothing at all";
    return (left.length ? left.join(" and ") : "") + (neg.length ? (left.length ? ", minus " : "minus ") + neg.join(" and ") : "") + (left.includes("silica particles") && left.length > 1 ? ": the particles, but not alone" : "");
  }
  draw();
}

export default { render };
