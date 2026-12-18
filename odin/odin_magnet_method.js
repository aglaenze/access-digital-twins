// The method bench of the magnet modules (experiments/magnet_field, module 5, kit.method_bench). The student changes
// the choices of the method (the view 0° or 90°, the wavelengths of the fit, the pixels added, P0 divided or not) and
// asks Python for the map of ∫B dl of his own images (kit.method_map); the true field of the twin on the same grid is
// shown on request. A · the choices; B · the map, and the truth; C · the profile across the strongest line; D · the
// angle against λ at the strongest pixel; E · the student's own computations (the floor outside the sample).
// Model "state": rot, lo, hi, rebin, divide, truth (shown).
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
  if (parent) parent.appendChild(e);
  return e;
}
function magma(t) {
  const s = [[0, 0, 4], [59, 15, 112], [140, 41, 129], [222, 73, 104], [254, 159, 109], [252, 253, 191]];
  const x = Math.max(0, Math.min(0.9999, t)) * (s.length - 1), k = Math.floor(x), f = x - k;
  return s[k].map((v, q) => Math.round(v + (s[k + 1][q] - v) * f));
}
const EXT = 7.05;

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ rot: 0, lo: 2.0, hi: 5.0, rebin: 4, divide: true, truth: false, log: [] }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "mg");
  el("div", { class: "stl-k", text: "The method bench · push the method until it breaks" }, root);
  const pA = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "A · Your choices" }, pA);
  const seg = (lab, items, key) => {
    const r = el("div", { class: "stl-row" }, pA);
    el("span", { class: "stl-l", text: lab }, r);
    const bs = items.map(([t, v, dis]) => { const b = el("button", { class: "stl-seg", text: t }, r); b.disabled = !!dis; b.onclick = () => { st[key] = v; save(); drawA(); }; b._v = v; return b; });
    return () => bs.forEach((b) => b.classList.toggle("on", st[key] === b._v));
  };
  const u1 = seg("view", [["0° (front)", 0], [c.have90 ? "90° (side)" : "90° (not measured yet: module 3)", 90, !c.have90]], "rot");
  const u2 = seg("pixels added", [["1 × 1 (0.11 mm)", 1], ["2 × 2", 2], ["4 × 4", 4], ["8 × 8 (0.88 mm)", 8]], "rebin");
  const u3 = seg("P0", [["divided", true], ["not divided", false]], "divide");
  const rowL = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "fit from λ =" }, rowL);
  const sLo = el("input", { type: "range", min: c.lam_min, max: c.lam_max, step: 0.01, value: st.lo, class: "stl-range" }, rowL);
  const vLo = el("b", { class: "stl-v" }, rowL);
  el("span", { class: "stl-l", text: "to λ =" }, rowL);
  const sHi = el("input", { type: "range", min: c.lam_min, max: c.lam_max, step: 0.01, value: st.hi, class: "stl-range" }, rowL);
  const vHi = el("b", { class: "stl-v" }, rowL);
  const rowG = el("div", { class: "stl-row" }, pA);
  const go = el("button", { class: "stl-go", text: "▶ Compute my map" }, rowG);
  const tr = el("button", { class: "stl-seg", text: "Show the true field of the twin" }, rowG);
  const msg = el("span", { class: "stl-fb" }, rowG);
  const grid = el("div", { class: "stl-two" }, root);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Your map of ∫B dl, and the true one" }, pB);
  const gB = sv("svg", { viewBox: "0 0 620 326", class: "stl-svg" }, pB);
  const pC = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "C · Across the strongest line · D · the angle at its strongest pixel" }, pC);
  const gC = sv("svg", { viewBox: "0 0 440 250", class: "stl-svg" }, pC);
  const gD = sv("svg", { viewBox: "0 0 440 250", class: "stl-svg" }, pC);
  const pE = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "E · Your computations" }, pE);
  const tE = el("div", {}, pE);

  function drawA() {
    u1(); u2(); u3();
    vLo.textContent = `${(+sLo.value).toFixed(2)} Å`; vHi.textContent = `${(+sHi.value).toFixed(2)} Å`;
    tr.classList.toggle("on", st.truth);
    tr.textContent = st.truth ? "Hide the true field" : "Show the true field of the twin";
  }
  sLo.oninput = () => { st.lo = Math.min(+sLo.value, st.hi - 0.5); sLo.value = st.lo; drawA(); };
  sHi.oninput = () => { st.hi = Math.max(+sHi.value, st.lo + 0.5); sHi.value = st.hi; drawA(); };
  sLo.onchange = sHi.onchange = save;
  go.onclick = () => { msg.textContent = "Computing from your 18 images..."; go.disabled = true; model.send({ do: "map", rot: st.rot, lo: st.lo, hi: st.hi, rebin: st.rebin, divide: st.divide }); };
  tr.onclick = () => { st.truth = !st.truth; save(); drawA(); drawR(); };

  function imgURL(A, vmax) {
    const n = A.length, cv = document.createElement("canvas"); cv.width = n; cv.height = n;
    const ctx = cv.getContext("2d"), im = ctx.createImageData(n, n);
    for (let iy = 0; iy < n; iy++) for (let ix = 0; ix < n; ix++) { const [r, g, b] = magma(Math.max(0, A[iy][ix]) / vmax), o = 4 * ((n - 1 - iy) * n + ix); im.data[o] = r; im.data[o + 1] = g; im.data[o + 2] = b; im.data[o + 3] = 255; }
    ctx.putImageData(im, 0, 0);
    return cv.toDataURL();
  }
  function map(g, A, x, y, S, vmax, title, hidden) {
    if (hidden) { sv("rect", { x, y, width: S, height: S, fill: "var(--w-field)", stroke: "var(--w-line2)" }, g); sv("text", { x: x + S / 2, y: y + S / 2, "text-anchor": "middle", class: "stl-t", text: "hidden" }, g); }
    else sv("image", { href: imgURL(A, vmax), x, y, width: S, height: S, preserveAspectRatio: "none", style: "image-rendering:pixelated" }, g);
    sv("rect", { x, y, width: S, height: S, fill: "none", stroke: "var(--w-line2)" }, g);
    sv("text", { x: x + S / 2, y: y - 6, "text-anchor": "middle", class: "stl-t", text: title }, g);
    [-5, 0, 5].forEach((t) => { sv("text", { x: x + (t + EXT) / (2 * EXT) * S, y: y + S + 13, "text-anchor": "middle", class: "stl-tk", text: t }, g); sv("text", { x: x - 4, y: y + S - (t + EXT) / (2 * EXT) * S + 4, "text-anchor": "end", class: "stl-tk", text: t }, g); });
    sv("text", { x: x + S / 2, y: y + S + 30, "text-anchor": "middle", class: "stl-ax", text: "x, across the beam (mm)" }, g);
    sv("text", { x: x - 26, y: y + S / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 ${x - 26} ${y + S / 2})`, text: "y, vertical (mm)" }, g);
  }
  function axes(g, PL, PR, PT, PB, x0, x1, y0, y1, xl, yl, xt, yt) {
    const X = (v) => PL + (PR - PL) * (v - x0) / (x1 - x0), Y = (v) => PB - (PB - PT) * (v - y0) / (y1 - y0);
    yt.forEach((v) => { sv("line", { x1: PL, x2: PR, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, g); sv("text", { x: PL - 5, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: +v.toFixed(2) }, g); });
    xt.forEach((v) => sv("text", { x: X(v), y: PB + 14, "text-anchor": "middle", class: "stl-tk", text: v }, g));
    sv("line", { x1: PL, x2: PR, y1: PB, y2: PB, stroke: "var(--w-muted)" }, g);
    sv("line", { x1: PL, x2: PL, y1: PT, y2: PB, stroke: "var(--w-muted)" }, g);
    sv("text", { x: (PL + PR) / 2, y: PB + 32, "text-anchor": "middle", class: "stl-ax", text: xl }, g);
    sv("text", { x: 12, y: (PT + PB) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 12 ${(PT + PB) / 2})`, text: yl }, g);
    return [X, Y];
  }
  const ticks = (a, b, k) => { const s = (b - a) / k, p = Math.pow(10, Math.floor(Math.log10(s))), q = [1, 2, 5, 10].map((m) => m * p).find((m) => m >= s); const out = []; for (let v = Math.ceil(a / q) * q; v <= b + 1e-9; v += q) out.push(+v.toFixed(6)); return out; };
  function drawR() {
    const r = model.get("result") || {};
    go.disabled = !!r.busy;
    if (r.error) msg.innerHTML = `<span style="color:var(--w-red)">${r.error}</span>`;
    else if (r.busy) msg.textContent = "Computing from your 18 images...";
    else msg.textContent = "";
    gB.innerHTML = ""; gC.innerHTML = ""; gD.innerHTML = "";
    if (!r.J) { sv("text", { x: 310, y: 160, "text-anchor": "middle", class: "stl-t", text: "choose, then Compute my map" }, gB); drawE(); return; }
    const vmax = Math.max(1, ...r.T.flat());
    map(gB, r.J, 56, 22, 220, vmax, `your map (${r.rec.rot}°, ${r.rec.lo.toFixed(2)}–${r.rec.hi.toFixed(2)} Å, ${r.rec.rebin} × ${r.rec.rebin}, P0 ${r.rec.divide ? "divided" : "not divided"})`, false);
    map(gB, r.T, 340, 22, 220, vmax, "the true field of the twin", !st.truth);
    if (st.truth) sv("text", { x: 450, y: 318, "text-anchor": "middle", class: "stl-t", text: `largest true ∫B dl: ${r.rec.tmax.toFixed(1)} µT·m` }, gB);
    const cx = 570;
    for (let q = 0; q < 50; q++) { const [a, b, cc] = magma(1 - q / 49); sv("rect", { x: cx, y: 22 + q * 220 / 50, width: 12, height: 5, fill: `rgb(${a},${b},${cc})` }, gB); }
    [0, 0.5, 1].forEach((f) => sv("text", { x: cx + 15, y: 22 + (1 - f) * 220 + 4, class: "stl-tk", text: (f * vmax).toFixed(0) }, gB));
    sv("text", { x: cx + 40, y: 132, "text-anchor": "middle", class: "stl-ax", transform: "rotate(-90 610 132)", text: "∫B dl (µT·m)" }, gB);
    sv("line", { x1: 56, x2: 276, y1: 22 + 220 - (r.row + 0.5) / r.n * 220, y2: 22 + 220 - (r.row + 0.5) / r.n * 220, stroke: "#3CF", "stroke-dasharray": "4 3" }, gB);
    // C: the profile along the strongest row
    const n = r.n, xs = Array.from({ length: n }, (_, k) => (k + 0.5) / n * 2 * EXT - EXT);
    const ymax = Math.max(vmax, ...r.J[r.row]) * 1.1, ymin = Math.min(0, ...r.J[r.row]);
    const [X, Y] = axes(gC, 52, 425, 12, 200, -EXT, EXT, ymin, ymax, "x, across the beam (mm), along the dashed line of B", "∫B dl (µT·m)", [-6, -3, 0, 3, 6], ticks(ymin, ymax, 4));
    const path = (vals, col, w, dash) => { let p = ""; vals.forEach((v, k) => { p += (k ? " L" : "M") + `${X(xs[k]).toFixed(1)} ${Y(v).toFixed(1)}`; }); sv("path", { d: p, fill: "none", stroke: col, "stroke-width": w, "stroke-dasharray": dash || "" }, gC); };
    if (st.truth) path(r.T[r.row], "var(--w-text2)", 2, "6 3");
    path(r.J[r.row], "var(--w-red)", 1.8);
    sv("text", { x: 60, y: 24, class: "stl-tk", text: st.truth ? "red: yours · dashed: the twin's truth" : "red: yours" }, gC);
    // D: the angle at the strongest pixel against λ
    const ph = r.phi, dph = r.dphi;
    const pmax = Math.max(3.5, ...(st.truth ? r.phi_true : [0]).map((v) => Math.min(v, 8)));
    const [X2, Y2] = axes(gD, 52, 425, 12, 200, 0, 6.2, 0, pmax, "wavelength λ (Å)", "angle φ (rad)", [0, 1, 2, 3, 4, 5, 6], ticks(0, pmax, 4));
    sv("rect", { x: X2(r.rec.lo), y: 12, width: X2(r.rec.hi) - X2(r.rec.lo), height: 188, fill: "var(--w-acc-bg)", opacity: 0.35 }, gD);
    sv("line", { x1: 52, x2: 425, y1: Y2(Math.PI), y2: Y2(Math.PI), stroke: "var(--w-muted)", "stroke-dasharray": "2 4" }, gD);
    sv("text", { x: 422, y: Y2(Math.PI) - 4, "text-anchor": "end", class: "stl-tk", text: "π" }, gD);
    if (st.truth) { let p = ""; r.lam.forEach((l, k) => { p += (k ? " L" : "M") + `${X2(l).toFixed(1)} ${Y2(Math.min(r.phi_true[k], pmax)).toFixed(1)}`; }); sv("path", { d: `M${X2(0)} ${Y2(0)} ` + p.replace(/^M/, "L"), fill: "none", stroke: "var(--w-text2)", "stroke-width": 2, "stroke-dasharray": "6 3" }, gD); }
    r.lam.forEach((l, k) => { sv("line", { x1: X2(l), x2: X2(l), y1: Y2(Math.max(0, ph[k] - dph[k])), y2: Y2(Math.min(pmax, ph[k] + dph[k])), stroke: "var(--w-red)" }, gD); sv("circle", { cx: X2(l), cy: Y2(ph[k]), r: 3, fill: "var(--w-red)" }, gD); });
    sv("text", { x: 60, y: 24, class: "stl-tk", text: st.truth ? "red: from your trace · dashed: c λ ∫B dl of the twin" : "red: from your trace" }, gD);
    drawE();
  }
  function drawE() {
    const r = model.get("result") || {};
    if (r.rec && r.ask !== undefined && !st.log.some((x) => JSON.stringify(x) === JSON.stringify(r.rec))) { st.log = st.log.concat([r.rec]).slice(-12); save(); }
    if (!st.log.length) { tE.innerHTML = "<i>Each map you compute is added here.</i>"; return; }
    tE.innerHTML = "<table class='stl-tbl'><tr><th>view</th><th>fit range</th><th>pixels added</th><th>P0</th><th class='n'>rms difference from the true map, where the field is (µT·m)</th><th class='n'>largest ∫B dl of your map (µT·m)</th></tr>" +
      st.log.map((x) => `<tr><td>${x.rot}°</td><td>${x.lo.toFixed(2)}–${x.hi.toFixed(2)} Å</td><td>${x.rebin} × ${x.rebin}</td><td>${x.divide ? "divided" : "not divided"}</td><td class='n'>${x.err.toFixed(3)}</td><td class='n'>${x.jmax.toFixed(1)}</td></tr>`).join("") + "</table>" +
      "<div class='stl-cap'>The rms difference compares your map with the true field of the twin, pixel by pixel, where the true ∫B dl is over 30 % of its largest: the square root of the mean of (yours − true)². The true map is sampled at the center of each of your pixels. A real instrument has no true map: the twin lets you see what each choice costs.</div>";
  }
  model.on("change:result", drawR);
  drawA(); drawR();
}

// the figures never grow past their drawing (her remark of 2026-12-16: on a large screen, with the frames on
// the whole width, the plots and their text were huge); the frame keeps the width, the figure is centered in it. Once
// per page, whichever widget loads first (the same lines in every odin_*.js with figures).
if (typeof window !== "undefined" && !window.__twinSvgCap) {
  window.__twinSvgCap = true;
  const capSvg = (s) => {
    if (s.dataset.capped || s.getAttribute("preserveAspectRatio") === "none" || s.getAttribute("width")) return;
    const w = parseFloat((s.getAttribute("viewBox") || "").split(/[ ,]+/)[2]);
    const cs = getComputedStyle(s);   // (an overlay on a picture, absolutely placed, keeps the size of the picture: 2026-12-17)
    if (!w || cs.maxWidth !== "none" || cs.position === "absolute") return;
    s.dataset.capped = "1";
    s.style.maxWidth = Math.round(1.0 * w) + "px";   // (1.3 until 2026-12-16: the text still grew too big)
    s.style.marginLeft = s.style.marginRight = "auto";
  };
  const scan = (n) => { if (n.nodeType !== 1) return; if (n.matches("svg[viewBox]")) capSvg(n); n.querySelectorAll("svg[viewBox]").forEach(capSvg); };
  const start = () => { scan(document.body); new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true }); };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
}

export default { render };
