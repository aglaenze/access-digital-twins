// The method bench of the anode modules (experiments/anode_reduction, module 6, MSc, kit.method_bench), all from the
// student's own files. A · which edges: the calibration line of each of the four edges, how far the standards scatter
// around it (in units of r), and the reduction degrees with the edges the student ticks; B · edge heights against the
// whole spectrum (unmixing between the standards 0 % and 92 %), side by side with their errors; C · the size of the
// cells: the scatter of r between the cells of the reference bar (a uniform bar: the scatter is noise), against 1/size.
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
const STD = ["std0", "std11", "std52", "std92"];
const AR = ["A", "B", "ref"];

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ use: ["NiO(220)", "Ni(200)"], seenC: false }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "an");
  el("div", { class: "stl-k", text: "A method Fyr can trust · which edges, which method, which cells" }, root);

  // ------------------------------------------------------------------ A. which edges
  const pA = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "A · Which edges? Your four calibration lines" }, pA);
  el("div", { class: "stl-todo", html: "Each small plot: the heights of your four standards against r, and the best line. Below each: how far the standards sit from it, in units of r. <b>Tick the edges</b> the method uses and watch the reduction degrees and their errors." }, pA);
  const four = el("div", { class: "an-four" }, pA);
  const tblA = el("div", {}, pA);
  const resid = (k) => { const a = c.cal[k][0], b = c.cal[k][1]; return Math.sqrt(STD.reduce((t, s) => t + ((c.H[s][k] - a - b * c.r_std[s]) / b) ** 2, 0) / 2); };
  const rOf = (area, use) => { const rs = use.map((k) => (c.H[area][k] - c.cal[k][0]) / c.cal[k][1]), es = use.map((k) => c.E[area][k] / Math.abs(c.cal[k][1])); return [rs.reduce((a, b) => a + b, 0) / use.length, Math.sqrt(es.reduce((a, b) => a + b * b, 0)) / use.length]; };
  function drawA() {
    four.innerHTML = "";
    c.edges.forEach((e) => {
      const k = e.k, box = el("div", { class: "an-mini" + (st.use.includes(k) ? " on" : "") }, four);
      const lab = el("label", { class: "an-tick" }, box);
      const cb = el("input", { type: "checkbox" }, lab); cb.checked = st.use.includes(k);
      el("span", { html: ` <b>${k}</b> (${e.lam.toFixed(2)} Å)` }, lab);
      cb.onchange = () => { st.use = cb.checked ? st.use.concat([k]) : st.use.filter((x) => x !== k); if (!st.use.length) st.use = [k]; save(); drawA(); };
      const g = sv("svg", { viewBox: "0 0 240 170", class: "stl-svg" }, box);
      const a = c.cal[k][0], b = c.cal[k][1], hs = STD.map((s) => c.H[s][k]);
      let y0 = Math.min(...hs, a, a + b), y1 = Math.max(...hs, a, a + b); const p = 0.15 * (y1 - y0 + 0.01); y0 -= p; y1 += p;
      const L = 46, R = 232, T = 8, B = 128, X = (r) => L + (R - L) * r, Y = (h) => B - (B - T) * (h - y0) / (y1 - y0);
      [0, 0.5, 1].forEach((r) => sv("text", { x: X(r), y: B + 13, "text-anchor": "middle", class: "stl-tk", text: Math.round(100 * r) }, g));
      [y0 + p, y1 - p].forEach((v) => sv("text", { x: L - 3, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: v.toFixed(2) }, g));
      sv("line", { x1: L, x2: R, y1: B, y2: B, stroke: "var(--w-muted)" }, g); sv("line", { x1: L, x2: L, y1: T, y2: B, stroke: "var(--w-muted)" }, g);
      sv("text", { x: (L + R) / 2, y: B + 28, "text-anchor": "middle", class: "stl-ax", text: "r weighed (%)" }, g);
      sv("text", { x: 10, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 10 ${(T + B) / 2})`, text: "h (cm⁻¹)" }, g);
      sv("line", { x1: X(0), x2: X(1), y1: Y(a), y2: Y(a + b), stroke: "var(--w-green)", "stroke-width": 1.6 }, g);
      STD.forEach((s) => { const e2 = c.E[s][k] * (B - T) / (y1 - y0); sv("line", { x1: X(c.r_std[s]), x2: X(c.r_std[s]), y1: Y(c.H[s][k]) - e2, y2: Y(c.H[s][k]) + e2, stroke: "var(--w-text2)" }, g); sv("circle", { cx: X(c.r_std[s]), cy: Y(c.H[s][k]), r: 3.5, fill: "var(--w-text2)" }, g); });
      el("div", { class: "stl-cap", html: `standards off the line by <b>±${(100 * resid(k)).toFixed(1)} %</b> of r (rms)` }, box);
    });
    let h = `<table class='stl-tbl'><tr><th>area</th><th class='n'>r with ${st.use.join(" + ")}</th>${c.edges.map((e) => `<th class='n'>${e.k} alone</th>`).join("")}</tr>`;
    AR.forEach((a) => { const [r, d] = rOf(a, st.use); h += `<tr><td>${c.names[a]}</td><td class='n'><b>${(100 * r).toFixed(1)} ± ${(100 * d).toFixed(1)} %</b></td>${c.edges.map((e) => { const [x, dx] = rOf(a, [e.k]); return `<td class='n'>${(100 * x).toFixed(1)} ± ${(100 * dx).toFixed(1)}</td>`; }).join("")}</tr>`; });
    tblA.innerHTML = h + "</table><div class='stl-cap'>The errors count the neutrons of each area only; the scatter of the standards around their line (above) is an error of the calibration, on top of them.</div>";
  }

  // ------------------------------------------------------------------ B. edge heights or whole spectrum
  const grid = el("div", { class: "stl-two" }, root);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Edge heights, or the whole spectrum?" }, pB);
  el("div", { class: "stl-todo", html: "<b>Whole spectrum</b>: Σ(λ) of an area is fitted, bin by bin from 2.8 to 4.4 Å, as Σ<sub>0</sub>(λ) + r (Σ<sub>92</sub>(λ) − Σ<sub>0</sub>(λ)) / 0.92, with the spectra of your standards 0 % and 92 %. <b>Edge heights</b>: NiO(220) and Ni(200), as in module 4." }, pB);
  const gB = sv("svg", { viewBox: "0 0 440 272", class: "stl-svg" }, pB);
  function drawB() {
    gB.innerHTML = "";
    const L = 120, R = 360, T = 10, Bt = 200;
    const vals = AR.flatMap((a) => { const [r, d] = rOf(a, ["NiO(220)", "Ni(200)"]); return [r - d, r + d, c.unmix[a][0] - c.unmix[a][1], c.unmix[a][0] + c.unmix[a][1]]; });
    const x0 = Math.floor(20 * Math.min(...vals)) / 20, x1 = Math.ceil(20 * Math.max(...vals)) / 20;
    const X = (r) => L + (R - L) * (r - x0) / (x1 - x0);
    for (let r = x0; r <= x1 + 1e-9; r += 0.05) { sv("line", { x1: X(r), x2: X(r), y1: T, y2: Bt, stroke: "var(--w-grid)" }, gB); sv("text", { x: X(r), y: Bt + 15, "text-anchor": "middle", class: "stl-tk", text: Math.round(100 * r) }, gB); }
    sv("text", { x: (L + R) / 2, y: Bt + 34, "text-anchor": "middle", class: "stl-ax", text: "reduction degree r (%)" }, gB);
    AR.forEach((a, i) => {
      const y = T + 30 + i * 62;
      sv("text", { x: L - 8, y: y + 12, "text-anchor": "end", class: "stl-t", text: c.names[a].split(":")[0].replace("reference bar (no load)", "reference") }, gB);
      [[rOf(a, ["NiO(220)", "Ni(200)"]), "var(--w-blue)", "edge heights", 0], [c.unmix[a], "var(--w-orange)", "whole spectrum", 22]].forEach(([[r, d], col, t, dy]) => {
        sv("line", { x1: X(r - d), x2: X(r + d), y1: y + dy, y2: y + dy, stroke: col, "stroke-width": 2.5 }, gB);
        sv("circle", { cx: X(r), cy: y + dy, r: 5, fill: col }, gB);
        sv("text", { x: X(r + d) + 6, y: y + dy + 4, class: "stl-tk", text: `${(100 * r).toFixed(1)} ± ${(100 * d).toFixed(1)}` }, gB);
      });
    });
    sv("circle", { cx: 124, cy: 258, r: 5, fill: "var(--w-blue)" }, gB); sv("text", { x: 134, y: 262, class: "stl-t", text: "edge heights" }, gB);
    sv("circle", { cx: 234, cy: 258, r: 5, fill: "var(--w-orange)" }, gB); sv("text", { x: 244, y: 262, class: "stl-t", text: "whole spectrum" }, gB);
  }

  // ------------------------------------------------------------------ C. the size of the cells
  const pC = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "C · How small can a cell be?" }, pC);
  el("div", { class: "stl-todo", html: "The reference bar was reduced evenly: the cells of its map should all read the same r. Their <b>scatter</b> is the noise of one cell. <b>Click each size</b> to measure it on your map." }, pC);
  const rowC = el("div", { class: "stl-row" }, pC);
  const gC = sv("svg", { viewBox: "0 0 440 250", class: "stl-svg" }, pC);
  const readC = el("div", { class: "stl-read" }, pC);
  const seen = st.seen || (st.seen = {});
  const scatter = (b) => {
    const m = c.maps[String(b)], w = b * c.cell, [x0, x1, y0, y1] = c.ref, F = c.field, v = [];
    m.forEach((row, i) => row.forEach((r, j) => { const xa = -F + j * w, ya = -F + i * w; if (r != null && xa >= x0 - 1e-6 && xa + w <= x1 + 1e-6 && ya >= y0 - 1e-6 && ya + w <= y1 + 1e-6) v.push(r); }));
    if (v.length < 3) return null;
    const mu = v.reduce((a, b2) => a + b2, 0) / v.length;
    return [Math.sqrt(v.reduce((a, b2) => a + (b2 - mu) ** 2, 0) / (v.length - 1)), v.length];
  };
  [1, 2, 3, 4, 5].forEach((b) => { const x = el("button", { class: "stl-seg", text: `${(b * c.cell).toFixed(1)} mm` }, rowC); x.onclick = () => { seen[b] = scatter(b); save(); drawC(); }; });
  function drawC() {
    gC.innerHTML = "";
    const L = 56, R = 428, T = 10, B = 200, X = (s) => L + (R - L) * s / 2.7;
    const ks = Object.keys(seen).filter((k) => seen[k]);
    const ymax = Math.max(0.3, ...ks.map((k) => seen[k][0] * 1.15)), Y = (v) => B - (B - T) * v / ymax;
    for (let s = 0.5; s <= 2.51; s += 0.5) sv("text", { x: X(s), y: B + 15, "text-anchor": "middle", class: "stl-tk", text: s.toFixed(1) }, gC);
    for (let v = 0; v <= ymax + 1e-9; v += 0.05) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, gC); sv("text", { x: L - 4, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: Math.round(100 * v) }, gC); }
    sv("line", { x1: L, x2: R, y1: B, y2: B, stroke: "var(--w-muted)" }, gC); sv("line", { x1: L, x2: L, y1: T, y2: B, stroke: "var(--w-muted)" }, gC);
    sv("text", { x: (L + R) / 2, y: B + 34, "text-anchor": "middle", class: "stl-ax", text: "size of a cell (mm)" }, gC);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "scatter of r between cells (%)" }, gC);
    if (seen[1] && ks.length >= 3) {
      let d = ""; for (let s = 0.4; s <= 2.6; s += 0.02) d += (d ? " L" : "M") + X(s).toFixed(1) + " " + Y(Math.min(ymax, seen[1][0] * 0.5 / s)).toFixed(1);
      sv("path", { d, fill: "none", stroke: "var(--w-green)", "stroke-dasharray": "5 3", "stroke-width": 1.6 }, gC);
      sv("text", { x: R - 4, y: T + 14, "text-anchor": "end", class: "stl-t", fill: "var(--w-green)", text: "the scatter of 0.5 mm × (0.5 mm / size)" }, gC);
    }
    ks.forEach((k) => sv("circle", { cx: X(k * c.cell), cy: Y(seen[k][0]), r: 5, fill: "var(--w-red)" }, gC));
    readC.innerHTML = ks.length ? ks.map((k) => `${(k * c.cell).toFixed(1)} mm: ±${(100 * seen[k][0]).toFixed(1)} % (${seen[k][1]} cells)`).join(" · ") + `. Counted ${c.t_h.toFixed(1)} h.` : "No size measured yet.";
  }
  drawA(); drawB(); drawC();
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
