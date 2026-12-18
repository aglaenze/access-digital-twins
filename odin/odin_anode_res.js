// The resolution bench of the anode modules (experiments/anode_reduction, module 2, kit.res_bench).
// A · The two edges near 4.1 Å, Ni(111) and NiO(200), in a support half reduced (NCrystal), blurred by a wavelength
//     resolution Δλ/λ (FWHM) the student chooses, after a guess on a ruler of where they stop being two; the bench says
//     at each setting whether two jumps or one are seen (the slope dΣ/dλ has two dips or one).
// B · Where the resolution comes from: the time of flight. Neutrons of the two wavelengths leave the source during a
//     pulse of length Δt; their arrival times at the camera, 60.5 m away, overlap or not.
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

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ guess: null, best: null, tried: [], dt: 2.86 }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "an");
  el("div", { class: "stl-k", text: "Two edges 0.11 Å apart · how sharp must ODIN be?" }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const th = c.th, lam = th.lam;
  const e1 = c.edges.find((e) => e.k === "Ni(111)"), e2 = c.edges.find((e) => e.k === "NiO(200)");
  const base = lam.map((l, i) => th.s0[i] + 0.5 * (th.s1[i] - th.s0[i]));

  // ------------------------------------------------------------------ A
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The two edges, seen with a resolution δλ/λ" }, pA);
  const todo = el("div", { class: "stl-todo" }, pA);
  const gR = sv("svg", { viewBox: "0 0 460 74", class: "stl-svg" }, pA);
  const g = sv("svg", { viewBox: "0 0 460 292", class: "stl-svg" }, pA);
  const row = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "resolution δλ/λ" }, row);
  const rs = el("input", { type: "range", min: "0", max: "1000", step: "1", value: "500", class: "stl-range" }, row);
  const rV = el("b", { class: "stl-v" }, row);
  const row2 = el("div", { class: "stl-row" }, pA);
  const bNat = el("button", { class: "stl-seg", text: `natural pulse of ESS (${(100 * c.nat).toFixed(1)} %)` }, row2);
  const bW = el("button", { class: "stl-seg", text: `WFM, δ = 0.30 m (${(100 * c.wfm).toFixed(2)} %)` }, row2);
  const fb = el("div", { class: "stl-fb" }, pA);
  el("div", { class: "stl-cap", html: "A support half reduced (r = 50 %): it has both edges. δλ/λ: the full width at half height of the spread of wavelengths that ODIN puts in one bin, divided by λ. Below: the slope dΣ/dλ, how fast Σ changes with λ; each edge is a dip." }, pA);
  const lo = Math.log(0.001), hi = Math.log(0.08);
  const resOf = (v) => Math.exp(lo + (hi - lo) * v / 1000), valOf = (r) => 1000 * (Math.log(r) - lo) / (hi - lo);
  const RX0 = 30, RX1 = 440, rx = (r) => RX0 + (RX1 - RX0) * (Math.log(r) - lo) / (hi - lo);

  function blur(rel) {
    const s = (rel / 2.355) * 4.12, h = lam[1] - lam[0], n = Math.ceil(4 * s / h);
    const w = []; let tot = 0;
    for (let k = -n; k <= n; k++) { const v = Math.exp(-0.5 * (k * h / s) ** 2); w.push(v); tot += v; }
    return base.map((_, i) => { let a = 0, ww = 0; for (let k = -n; k <= n; k++) { const j = i + k; if (j < 0 || j >= base.length) continue; a += w[k + n] * base[j]; ww += w[k + n]; } return a / ww; });
  }
  function dips(y) {           // the dips of the slope between 3.95 and 4.30 Å, deep enough to count
    const d = y.map((v, i) => (i && i < y.length - 1 ? (y[i + 1] - y[i - 1]) / (lam[i + 1] - lam[i - 1]) : 0));
    const idx = lam.map((l, i) => i).filter((i) => lam[i] > 3.95 && lam[i] < 4.30);
    const mn = Math.min(...idx.map((i) => d[i]));
    const m = idx.filter((i) => d[i] < d[i - 1] && d[i] <= d[i + 1] && d[i] < 0.25 * mn);
    // two dips count only if the slope between them comes back up by a fifth of the shallower one
    if (m.length >= 2) {
      const a = m[0], b = m[m.length - 1];
      const top = Math.max(...d.slice(a, b + 1));
      if (top - Math.max(d[a], d[b]) > 0.2 * Math.abs(Math.max(d[a], d[b]))) return [d, [a, b]];
      return [d, [d[a] < d[b] ? a : b]];
    }
    return [d, m];
  }
  function drawRuler() {
    gR.innerHTML = "";
    sv("line", { x1: RX0, x2: RX1, y1: 34, y2: 34, stroke: "var(--w-muted)", "stroke-width": 2 }, gR);
    [0.001, 0.002, 0.005, 0.01, 0.02, 0.05].forEach((r) => { sv("line", { x1: rx(r), x2: rx(r), y1: 28, y2: 40, stroke: "var(--w-muted)" }, gR); sv("text", { x: rx(r), y: 54, "text-anchor": "middle", class: "stl-tk", text: `${100 * r} %` }, gR); });
    sv("text", { x: (RX0 + RX1) / 2, y: 70, "text-anchor": "middle", class: "stl-ax", text: "resolution δλ/λ (%, full width at half height)" }, gR);
    if (st.guess != null) { sv("path", { d: `M${rx(st.guess)} 34 l-7 -14 h14 z`, fill: "var(--w-blue)" }, gR); sv("text", { x: rx(st.guess), y: 14, "text-anchor": "middle", class: "stl-t", fill: "var(--w-blue)", text: `your guess ${(100 * st.guess).toFixed(1)} %` }, gR); }
    if (st.guess != null) sv("circle", { cx: rx(resOf(+rs.value)), cy: 34, r: 5, fill: "var(--w-hl)" }, gR);
  }
  gR.addEventListener("click", (ev) => {
    if (st.guess != null) return;
    const b = gR.getBoundingClientRect(), px = (ev.clientX - b.left) * 460 / b.width;
    if (px < RX0 || px > RX1) return;
    st.guess = Math.exp(lo + (hi - lo) * (px - RX0) / (RX1 - RX0)); save(); draw();
  });
  const L = 52, R = 444, T = 30, B1 = 150, B2 = 250, xl0 = 3.85, xl1 = 4.40;
  const X = (l) => L + (R - L) * (l - xl0) / (xl1 - xl0);
  function draw() {
    drawRuler();
    g.innerHTML = "";
    const rel = resOf(+rs.value);
    rV.textContent = `${(100 * rel).toFixed(2)} %`;
    rs.disabled = st.guess == null;
    if (st.guess == null) {
      todo.innerHTML = "<b>First, a guess.</b> The two edges are 4.18 − 4.07 = 0.11 Å apart. Above which resolution δλ/λ do they blur into one step? <b>Click on the ruler.</b> The curves appear then.";
    } else todo.innerHTML = "Now <b>move the resolution</b>, from sharp (left) to blurred (right), and find where the two jumps become one. Try the two modes of ODIN.";
    if (st.guess == null) { sv("text", { x: 250, y: 140, "text-anchor": "middle", class: "stl-t", text: "your guess first, on the ruler above" }, g); return; }
    const y = blur(rel), [d, m] = dips(y);
    const sel = lam.map((l, i) => i).filter((i) => lam[i] >= xl0 && lam[i] <= xl1);
    const ys = sel.map((i) => y[i]), ymin = Math.min(...sel.map((i) => base[i])) - 0.01, ymax = Math.max(...sel.map((i) => base[i])) + 0.01;
    const Y = (v) => B1 - (B1 - T) * (v - ymin) / (ymax - ymin);
    const ds = sel.map((i) => d[i]), dmn = Math.min(...ds, -1e-3);
    const YD = (v) => 182 + (B2 - 182) * (v / dmn);
    for (let l = 3.9; l <= 4.41; l += 0.1) { sv("text", { x: X(l), y: B2 + 16, "text-anchor": "middle", class: "stl-tk", text: l.toFixed(1) }, g); sv("line", { x1: X(l), x2: X(l), y1: T, y2: B2, stroke: "var(--w-grid)" }, g); }
    sv("text", { x: (L + R) / 2, y: B2 + 34, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, g);
    sv("text", { x: 12, y: (T + B1) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 12 ${(T + B1) / 2})`, text: "Σ (cm⁻¹)" }, g);
    sv("text", { x: 12, y: (182 + B2) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 12 ${(182 + B2) / 2})`, text: "slope dΣ/dλ" }, g);
    [ymin + 0.01, (ymin + ymax) / 2, ymax - 0.01].forEach((v) => sv("text", { x: L - 4, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: v.toFixed(2) }, g));
    sv("line", { x1: L, x2: R, y1: 182, y2: 182, stroke: "var(--w-muted)" }, g);
    sv("text", { x: L - 4, y: 186, "text-anchor": "end", class: "stl-tk", text: "0" }, g);
    sv("line", { x1: L, x2: L, y1: T, y2: B2, stroke: "var(--w-muted)" }, g);
    [e1, e2].forEach((e, k) => { sv("line", { x1: X(e.lam), x2: X(e.lam), y1: T, y2: B2, stroke: k ? "var(--w-blue)" : "var(--w-orange)", "stroke-dasharray": "3 3" }, g); sv("text", { x: X(e.lam) + (k ? 4 : -4), y: T - 8, "text-anchor": k ? "start" : "end", class: "stl-t", text: e.k }, g); });
    sv("path", { d: sel.map((i, j) => (j ? "L" : "M") + X(lam[i]).toFixed(1) + " " + Y(base[i]).toFixed(1)).join(" "), fill: "none", stroke: "var(--w-muted)", "stroke-dasharray": "2 3" }, g);
    sv("path", { d: sel.map((i, j) => (j ? "L" : "M") + X(lam[i]).toFixed(1) + " " + Y(ys[j]).toFixed(1)).join(" "), fill: "none", stroke: "var(--w-red)", "stroke-width": 2.2 }, g);
    sv("path", { d: sel.map((i, j) => (j ? "L" : "M") + X(lam[i]).toFixed(1) + " " + YD(ds[j]).toFixed(1)).join(" "), fill: "none", stroke: "var(--w-hl)", "stroke-width": 1.6 }, g);
    m.forEach((i) => sv("circle", { cx: X(lam[i]), cy: YD(d[i]), r: 4, fill: "var(--w-hl)" }, g));
    const two = m.length >= 2;
    if (st.guess != null) {
      if (two && (st.best == null || rel > st.best)) { st.best = rel; save(); }
      const r100 = (100 * rel).toFixed(2);
      fb.className = "stl-fb " + (two ? "ok" : "no");
      fb.innerHTML = two ? `<b>Two jumps</b> at ${r100} %: the two dips of the slope are apart. Each edge can be read on its own.` : `<b>One blurred step</b> at ${r100} %: the two dips have merged; the heights of Ni(111) and NiO(200) can no longer be told apart.`;
      if (st.best != null) fb.innerHTML += `<br>The largest δλ/λ where you still saw two jumps: <b>${(100 * st.best).toFixed(2)} %</b> (your guess: ${(100 * st.guess).toFixed(1)} %).`;
    }
  }
  rs.oninput = draw; rs.onchange = save;
  bNat.onclick = () => { if (st.guess == null) return; rs.value = valOf(c.nat); draw(); };
  bW.onclick = () => { if (st.guess == null) return; rs.value = valOf(c.wfm); draw(); };

  // ------------------------------------------------------------------ B. the time of flight
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Where the resolution comes from: the time of flight" }, pB);
  el("div", { class: "stl-todo", html: `ODIN finds λ from the time t a neutron takes to fly L = ${c.L} m: <b>λ = h t / (m L)</b>, that is λ (Å) = 3956 × t (s) / L (m). But a neutron may leave the source at any time during the pulse. <b>Change the length Δt of the pulse</b> and watch the two wavelengths arrive.` }, pB);
  const gB = sv("svg", { viewBox: "0 0 460 300", class: "stl-svg" }, pB);
  const rowB = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", text: "pulse length Δt" }, rowB);
  const ts = el("input", { type: "range", min: "0.05", max: "3.0", step: "0.01", value: String(st.dt), class: "stl-range" }, rowB);
  const tV = el("b", { class: "stl-v" }, rowB);
  const readB = el("div", { class: "stl-read" }, pB);
  function drawB() {
    gB.innerHTML = "";
    const dt = +ts.value, L0 = 52, R0 = 444, T0 = 14, B0 = 150;
    const tmax = 70, Xt = (t) => L0 + (R0 - L0) * t / tmax, Yd = (z) => B0 - (B0 - T0) * z / c.L;
    for (let t = 0; t <= 70; t += 10) { sv("text", { x: Xt(t), y: B0 + 16, "text-anchor": "middle", class: "stl-tk", text: t }, gB); }
    [0, 20, 40, 60].forEach((z) => sv("text", { x: L0 - 4, y: Yd(z) + 4, "text-anchor": "end", class: "stl-tk", text: z }, gB));
    sv("line", { x1: L0, x2: R0, y1: B0, y2: B0, stroke: "var(--w-muted)" }, gB);
    sv("line", { x1: L0, x2: L0, y1: T0, y2: B0, stroke: "var(--w-muted)" }, gB);
    sv("text", { x: (L0 + R0) / 2, y: B0 + 32, "text-anchor": "middle", class: "stl-ax", text: "time since the pulse began t (ms)" }, gB);
    sv("text", { x: 12, y: (T0 + B0) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 12 ${(T0 + B0) / 2})`, text: "distance (m)" }, gB);
    const arr = [e1, e2].map((e, k) => {
      const t0 = e.lam * c.L / 3956 * 1000, col = k ? "var(--w-blue)" : "var(--w-orange)";
      sv("path", { d: `M${Xt(0)} ${Yd(0)} L${Xt(dt)} ${Yd(0)} L${Xt(t0 + dt)} ${Yd(c.L)} L${Xt(t0)} ${Yd(c.L)} Z`, fill: col, opacity: 0.35, stroke: col }, gB);
      return [t0, t0 + dt, col, e];
    });
    sv("text", { x: Xt(0) + 4, y: Yd(c.L) + 14, class: "stl-t", text: `the camera, ${c.L} m` }, gB);
    // the zoom: arrival times at the camera
    const lo2 = 60, hi2 = 68, Z0 = 52, Z1 = 444, Xa = (t) => Z0 + (Z1 - Z0) * (t - lo2) / (hi2 - lo2);
    sv("text", { x: Z0, y: 196, class: "stl-t", text: "Zoom: when they reach the camera" }, gB);
    arr.forEach(([a, b, col, e], k) => {
      sv("rect", { x: Xa(a), y: 206 + k * 24, width: Math.max(1, Xa(b) - Xa(a)), height: 18, fill: col, opacity: 0.6 }, gB);
      const rt = Xa(b) + 4 > 340;      // (no room on the right: the label goes left of the bar)
      sv("text", { x: rt ? Xa(a) - 4 : Xa(b) + 4, y: 219 + k * 24, class: "stl-t", "text-anchor": rt ? "end" : "start", text: `${e.k}, ${e.lam.toFixed(3)} Å` }, gB);
    });
    for (let t = 60; t <= 68; t += 2) sv("text", { x: Xa(t), y: 270, "text-anchor": "middle", class: "stl-tk", text: t }, gB);
    sv("line", { x1: Z0, x2: Z1, y1: 256, y2: 256, stroke: "var(--w-muted)" }, gB);
    sv("text", { x: (Z0 + Z1) / 2, y: 290, "text-anchor": "middle", class: "stl-ax", text: "arrival time at the camera (ms)" }, gB);
    const over = arr[0][1] > arr[1][0];
    tV.textContent = `${dt.toFixed(2)} ms`;
    readB.innerHTML = `A neutron that arrives at a time t may have left at any moment of the pulse, Δt = ${dt.toFixed(2)} ms long: its λ is uncertain by δλ = 3956 × Δt / L (Δt in s, L in m). ` + (over ? "<span class='stl-no'>The two arrivals overlap: one time, two possible wavelengths.</span>" : "<span class='stl-ok'>The two arrivals are apart: each time belongs to one wavelength.</span>");
  }
  ts.oninput = drawB; ts.onchange = () => { st.dt = +ts.value; save(); };
  draw(); drawB();
}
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
