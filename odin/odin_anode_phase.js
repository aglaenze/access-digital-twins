// The phase bench of the anode modules (experiments/anode_reduction, module 1, kit.phase_bench).
// A · Σ(λ) of an anode support reduced to r (NCrystal, calib.json "theory"): the student first says, for each of the
//     four Bragg edges, whether it will grow or shrink as the NiO turns into Ni; then the slider r unlocks; the
//     contribution of each phase is drawn (NiO in proportion to 1 − r, Ni to r, the zirconia constant) under the total.
// B · The balance: the lab weighed four bars before and after their reduction; the student moves r until the mass the
//     reduction predicts, m0 (1 − k r), balances the mass weighed. The r found are kept (state.found).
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
const COL = { NiO: "var(--w-blue)", Ni: "var(--w-green)", YSZ: "var(--w-muted)", tot: "var(--w-red)" };

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ pred: {}, swept: [false, false], found: {}, bar: 0 }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "an");
  el("div", { class: "stl-k", text: "Two crystals in one bar · the edges, then the balance" }, root);
  const grid = el("div", { class: "stl-wideleft stl-two" }, root);

  // ------------------------------------------------------------------ A. the edges
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The attenuation of the support, reduced to r" }, pA);
  const todoA = el("div", { class: "stl-todo" }, pA);
  const chips = el("div", { class: "an-chips" }, pA);
  const g = sv("svg", { viewBox: "0 0 620 322", class: "stl-svg" }, pA);
  const rowR = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "reduction r" }, rowR);
  const rs = el("input", { type: "range", min: "0", max: "100", step: "1", value: "0", class: "stl-range" }, rowR);
  const rV = el("b", { class: "stl-v" }, rowR);
  const fbA = el("div", { class: "stl-fb" }, pA);
  el("div", { class: "stl-cap", html: "Σ = −ln T / thickness: how strongly 1 cm of the support removes neutrons. Blue: the part of the NiO, green: the part of the Ni, gray: the zirconia (YSZ), red: the sum, what a measurement sees. The dotted gray curve: the bar as sintered (r = 0)." }, pA);

  const th = c.th, lam = th.lam;
  const L = 52, R = 604, T = 30, B = 250, x0 = 2.7, x1 = 4.5, y0 = 0, y1 = 1.05;
  const X = (l) => L + (R - L) * (l - x0) / (x1 - x0), Y = (s) => B - (B - T) * (s - y0) / (y1 - y0);
  const path = (f) => lam.map((l, i) => (i ? "L" : "M") + X(l).toFixed(1) + " " + Y(f(i)).toFixed(1)).join(" ");

  c.edges.forEach((e) => {
    const box = el("div", { class: "an-chip" }, chips);
    el("span", { class: "an-chipn", html: `<b style="color:${COL[e.ph]}">${e.k}</b> ${e.lam.toFixed(2)} Å` }, box);
    ["grows", "shrinks"].forEach((w) => {
      const b = el("button", { class: "stl-seg" + (st.pred[e.k] === w ? " on" : ""), text: w === "grows" ? "grows ↑" : "shrinks ↓" }, box);
      b.onclick = () => { if (st.swept[0] && st.swept[1]) return; st.pred[e.k] = w; save(); box.querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b)); drawA(); };
    });
  });

  function drawA() {
    g.innerHTML = "";
    const r = +rs.value / 100;
    for (let s = 0; s <= 1.0001; s += 0.2) {
      sv("line", { x1: L, x2: R, y1: Y(s), y2: Y(s), stroke: "var(--w-grid)" }, g);
      sv("text", { x: L - 6, y: Y(s) + 4, "text-anchor": "end", class: "stl-tk", text: s.toFixed(1) }, g);
    }
    for (let l = 2.8; l <= 4.41; l += 0.2) sv("text", { x: X(l), y: B + 16, "text-anchor": "middle", class: "stl-tk", text: l.toFixed(1) }, g);
    sv("line", { x1: L, x2: R, y1: B, y2: B, stroke: "var(--w-muted)" }, g);
    sv("line", { x1: L, x2: L, y1: T, y2: B, stroke: "var(--w-muted)" }, g);
    sv("text", { x: (L + R) / 2, y: B + 36, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, g);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "attenuation Σ (cm⁻¹)" }, g);
    c.edges.forEach((e) => {
      sv("line", { x1: X(e.lam), x2: X(e.lam), y1: T, y2: B, stroke: COL[e.ph], "stroke-dasharray": "3 3", opacity: 0.7 }, g);
      const nx = e.k === "Ni(111)" ? -4 : (e.k === "NiO(200)" ? 4 : 0);
      sv("text", { x: X(e.lam) + nx, y: T - 6, "text-anchor": nx < 0 ? "end" : (nx > 0 ? "start" : "middle"), class: "stl-t", fill: COL[e.ph], text: e.k }, g);
    });
    const open = Object.keys(st.pred).length === 4;
    sv("path", { d: path((i) => th.s0[i]), fill: "none", stroke: "var(--w-muted)", "stroke-dasharray": "2 3", "stroke-width": 1.2 }, g);
    if (open) {
      sv("path", { d: path((i) => th.ysz[i]), fill: "none", stroke: COL.YSZ, "stroke-width": 1.4 }, g);
      sv("path", { d: path((i) => (1 - r) * th.nio[i]), fill: "none", stroke: COL.NiO, "stroke-width": 1.6 }, g);
      sv("path", { d: path((i) => r * th.ni[i]), fill: "none", stroke: COL.Ni, "stroke-width": 1.6 }, g);
      sv("path", { d: path((i) => th.s0[i] + r * (th.s1[i] - th.s0[i])), fill: "none", stroke: COL.tot, "stroke-width": 2.4 }, g);
      const lg = [["NiO × (1 − r)", COL.NiO], ["Ni × r", COL.Ni], ["zirconia", COL.YSZ], ["the bar: the sum", COL.tot]];
      lg.forEach(([t, cl], i) => { sv("line", { x1: 70 + i * 132, x2: 90 + i * 132, y1: B + 52, y2: B + 52, stroke: cl, "stroke-width": 2.4 }, g); sv("text", { x: 95 + i * 132, y: B + 56, class: "stl-t", text: t }, g); });
    }
    rV.textContent = `${rs.value} %`;
    rs.disabled = !open;
    if (!open) {
      todoA.innerHTML = "<b>First, predict.</b> As hydrogen turns the NiO of the bar into Ni, will each edge <b>grow or shrink</b>? Choose for the four edges: the slider unlocks then.";
      fbA.innerHTML = ""; return;
    }
    if (!(st.swept[0] && st.swept[1])) {
      todoA.innerHTML = "Now <b>move r</b> from 0 to 100 % and back, and watch each edge: the height of its jump in the red curve.";
      fbA.innerHTML = ""; return;
    }
    todoA.innerHTML = "Compare with your predictions. Then move r slowly: does the red curve move <b>in proportion</b> to r?";
    const right = { NiO: "shrinks", Ni: "grows" };
    const bad = c.edges.filter((e) => st.pred[e.k] !== right[e.ph]);
    fbA.className = "stl-fb " + (bad.length ? "no" : "ok");
    fbA.innerHTML = bad.length
      ? `Not quite: ${bad.map((e) => `<b>${e.k}</b> ${right[e.ph]}`).join(", ")}. An edge belongs to one crystal: its jump is made by the planes of that crystal alone, so its height follows the amount of that crystal in the bar.`
      : "All four right: the two NiO edges shrink with the NiO left, (1 − r), the two Ni edges grow with the Ni made, r. The zirconia does not take part.";
    chips.querySelectorAll(".an-chip").forEach((b, i) => b.classList.toggle(st.pred[c.edges[i].k] === right[c.edges[i].ph] ? "ok" : "no", true));
  }
  rs.oninput = () => {
    if (+rs.value >= 90) st.swept[1] = true;
    if (+rs.value <= 10 && st.swept[1]) st.swept[0] = true;
    drawA();
  };
  rs.onchange = save;

  // ------------------------------------------------------------------ B. the balance
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The balance: how reduced is each standard?" }, pB);
  const todoB = el("div", { class: "stl-todo" }, pB);
  todoB.innerHTML = "The lab weighed four bars before and after their reduction. NiO → Ni: each reduced NiO loses its oxygen (the hydrogen takes it away as water), so the bar gets lighter. <b>Move r</b> until the predicted mass balances the mass weighed.";
  const tabs = el("div", { class: "stl-tab" }, pB);
  const bt = c.bars.map((b, i) => { const x = el("button", { class: "stl-seg", text: b.name }, tabs); x.onclick = () => { st.bar = i; save(); drawB(); }; return x; });
  const gB = sv("svg", { viewBox: "0 0 360 210", class: "stl-svg" }, pB);
  const rowB = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", text: "try r" }, rowB);
  const rb = el("input", { type: "range", min: "0", max: "100", step: "0.5", value: "0", class: "stl-range" }, rowB);
  const rbV = el("b", { class: "stl-v" }, rowB);
  const eq = el("div", { class: "stl-read" }, pB);
  const tbl = el("div", {}, pB);

  function drawB() {
    const b = c.bars[st.bar], r = +rb.value / 100;
    bt.forEach((x, i) => x.classList.toggle("on", i === st.bar));
    const pred = b.m0 * (1 - c.k * r);
    const diff = (pred - b.m) * 1000;                     // mg: + the predicted bar is too heavy
    const ang = -Math.max(-14, Math.min(14, diff * 1.2));     // the heavier pan goes down
    gB.innerHTML = "";
    const cx = 180, cy = 70;
    sv("path", { d: `M${cx - 30} 196 L${cx + 30} 196 L${cx} ${cy} Z`, fill: "var(--w-field)", stroke: "var(--w-line2)" }, gB);
    const arm = sv("g", { transform: `rotate(${ang} ${cx} ${cy})` }, gB);
    sv("line", { x1: cx - 130, x2: cx + 130, y1: cy, y2: cy, stroke: "var(--w-text2)", "stroke-width": 4 }, arm);
    [[-1, "m₀ (1 − k r)", pred, "var(--w-red)"], [1, "weighed", b.m, "var(--w-blue)"]].forEach(([s, lab, m, col]) => {
      const px = cx + s * 120;
      sv("line", { x1: px, x2: px, y1: cy, y2: cy + 40, stroke: "var(--w-muted)" }, arm);
      sv("rect", { x: px - 36, y: cy + 40, width: 72, height: 10, rx: 3, fill: "var(--w-line2)" }, arm);
      sv("rect", { x: px - 26, y: cy + 26, width: 52, height: 14, rx: 2, fill: col, opacity: 0.85 }, arm);
      sv("text", { x: px, y: cy + 68, "text-anchor": "middle", class: "stl-t", text: lab }, arm);
      if (s > 0) sv("text", { x: px, y: cy + 84, "text-anchor": "middle", class: "stl-t", text: `${(1000 * m).toFixed(1)} mg` }, arm);
    });
    sv("circle", { cx, cy, r: 5, fill: "var(--w-text2)" }, gB);
    const ok = Math.abs(diff) < 0.15;
    sv("text", { x: cx, y: 20, "text-anchor": "middle", class: "stl-big", text: ok ? "balanced" : (diff > 0 ? "the predicted bar is too heavy: more reduction" : "the predicted bar is too light: less reduction") }, gB);
    rbV.textContent = `${(+rb.value).toFixed(1)} %`;
    eq.innerHTML = `Left pan: a bar of m₀ = <b>${(1000 * b.m0).toFixed(1)} mg</b> reduced to the r you try, m = m₀ (1 − k r), k = 0.120 (the box above). Right pan: the bar weighed after, <b>${(1000 * b.m).toFixed(1)} mg</b>.`;
    if (ok && st.found[b.name] == null) { st.found[b.name] = Math.round(+rb.value * 2) / 2; save(); }
    let h = "<table class='stl-tbl'><tr><th>bar</th><th class='n'>m₀ (mg)</th><th class='n'>m after (mg)</th><th class='n'>r found</th></tr>";
    c.bars.forEach((x) => { h += `<tr><td>${x.name}</td><td class='n'>${(1000 * x.m0).toFixed(1)}</td><td class='n'>${(1000 * x.m).toFixed(1)}</td><td class='n'>${st.found[x.name] != null ? st.found[x.name].toFixed(1) + " %" : "?"}</td></tr>`; });
    tbl.innerHTML = h + "</table>";
  }
  rb.oninput = drawB;
  drawA(); drawB();
}
// the figures never grow past their drawing (the same lines in every odin_*.js with figures)
if (typeof window !== "undefined" && !window.__twinSvgCap) {
  window.__twinSvgCap = true;
  const capSvg = (s) => {
    if (s.dataset.capped || s.getAttribute("preserveAspectRatio") === "none" || s.getAttribute("width")) return;
    const w = parseFloat((s.getAttribute("viewBox") || "").split(/[ ,]+/)[2]);
    const cs = getComputedStyle(s);
    if (!w || cs.maxWidth !== "none" || cs.position === "absolute") return;
    s.dataset.capped = "1";
    s.style.maxWidth = Math.round(1.0 * w) + "px";
    s.style.marginLeft = s.style.marginRight = "auto";
  };
  const scan = (n) => { if (n.nodeType !== 1) return; if (n.matches("svg[viewBox]")) capSvg(n); n.querySelectorAll("svg[viewBox]").forEach(capSvg); };
  const start = () => { scan(document.body); new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true }); };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
}

export default { render };
