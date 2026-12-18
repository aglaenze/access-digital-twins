// The map bench of the anode modules (experiments/anode_reduction, module 5, kit.map_bench). 1 · a prediction on the
// sketch of the bent bar (where will the reduction be fastest?); 2 · the map of the reduction degree of the loaded
// holder from the student's own files, cells of 0.5 to 2.5 mm, read cell by cell under the pointer, and the areas and
// slices averaged (their mean and error: kit.analysis); 3 · the profile across the height of the bent part.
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
// a perceptual scale (dark violet → orange → pale yellow), as matplotlib's inferno
const STOPS = [[0, [0, 0, 4]], [0.25, [87, 16, 110]], [0.5, [188, 55, 84]], [0.75, [249, 142, 9]], [1, [252, 255, 164]]];
function cmap(v) {
  v = Math.max(0, Math.min(1, v));
  for (let i = 1; i < STOPS.length; i++) if (v <= STOPS[i][0]) {
    const [a, ca] = STOPS[i - 1], [b, cb] = STOPS[i], f = (v - a) / (b - a);
    return ca.map((x, k) => Math.round(x + f * (cb[k] - x)));
  }
  return STOPS[STOPS.length - 1][1];
}
const ZONES = [["edges", "at the top and bottom edges, near the clamp"], ["middle", "along the middle line of the bar"],
  ["beyond", "beyond the load point"], ["even", "the same everywhere"]];

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ pred: null, block: 3, read: {} }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "an");
  el("div", { class: "stl-k", text: "Where did the load act? · the map of your loaded holder" }, root);

  // ------------------------------------------------------------------ 1. predict
  const p1 = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "1 · Predict: the bar bent as a cantilever" }, p1);
  el("div", { class: "stl-todo", html: "The top bar was clamped at its left end (x < −7 mm) and pushed down at x = +3 mm, at 700 °C in hydrogen. Between the clamp and the load point it bends: <b>stretched</b> along its top edge, <b>compressed</b> along its bottom edge; the bending is largest at the clamp and zero at the load point; beyond it the bar carries nothing. <b>Where do you expect the reduction to be fastest?</b>" }, p1);
  const gS = sv("svg", { viewBox: "0 0 760 190", class: "stl-svg" }, p1);
  const rowP = el("div", { class: "stl-row" }, p1);
  const pb = ZONES.map(([k, t]) => { const b = el("button", { class: "stl-seg", text: t }, rowP); b.onclick = () => { if (st.pred) return; st.pred = k; save(); draw(); }; b._k = k; return b; });
  function sketch() {
    gS.innerHTML = "";
    const X = (x) => 380 + x * 30, Y = (y) => 95 - y * 12;
    sv("rect", { x: X(-10), y: Y(3), width: 30 * 20, height: 72, fill: "var(--w-field)", stroke: "var(--w-text2)", rx: 2 }, gS);
    // the stress: largest at the clamp, at the edges; zero at the middle line and beyond the load point
    for (let x = -7; x < 3; x += 0.5) for (let y = -2.75; y <= 2.75; y += 0.5) {
      const s = (3 - x) / 10 * Math.abs(y) / 3;
      sv("rect", { x: X(x), y: Y(y + 0.25), width: 15, height: 6, fill: y > 0 ? "var(--w-red)" : "var(--w-blue)", opacity: (0.75 * s).toFixed(2) }, gS);
    }
    sv("rect", { x: X(-10), y: Y(3) - 8, width: 90, height: 88, fill: "var(--w-muted)", opacity: 0.6 }, gS);
    sv("text", { x: X(-8.5), y: Y(3) - 14, "text-anchor": "middle", class: "stl-t", text: "clamp" }, gS);
    sv("path", { d: `M${X(3)} ${Y(3) - 34} L${X(3)} ${Y(3) - 4}`, stroke: "var(--w-text)", "stroke-width": 3 }, gS);
    sv("path", { d: `M${X(3) - 6} ${Y(3) - 12} L${X(3)} ${Y(3) - 2} L${X(3) + 6} ${Y(3) - 12}`, fill: "none", stroke: "var(--w-text)", "stroke-width": 2 }, gS);
    sv("text", { x: X(3) + 10, y: Y(3) - 22, class: "stl-t", text: "push rod: the load, x = +3 mm" }, gS);
    sv("text", { x: X(-2), y: Y(3) - 6, "text-anchor": "middle", class: "stl-t", fill: "var(--w-red)", text: "stretched" }, gS);
    sv("text", { x: X(-2), y: Y(-3) + 16, "text-anchor": "middle", class: "stl-t", fill: "var(--w-blue)", text: "compressed" }, gS);
    sv("text", { x: X(6.5), y: Y(0) + 4, "text-anchor": "middle", class: "stl-t", text: "no stress" }, gS);
    sv("text", { x: X(0), y: 186, "text-anchor": "middle", class: "stl-tk", text: "the color: how hard the bar is stretched (red) or compressed (blue)" }, gS);
  }

  // ------------------------------------------------------------------ 2. the map
  const grid = el("div", { class: "stl-wideleft stl-two" }, root);
  const p2 = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "2 · The map of the reduction degree (your files)" }, p2);
  const todo2 = el("div", { class: "stl-todo" }, p2);
  const gM = sv("svg", { viewBox: "0 0 560 470", class: "stl-svg" }, p2);
  const rowB = el("div", { class: "stl-row" }, p2);
  el("span", { class: "stl-l", text: "cells of" }, rowB);
  const bs = [1, 2, 3, 4, 5].map((b) => { const x = el("button", { class: "stl-seg", text: `${(b * c.cell).toFixed(1)} mm` }, rowB); x.onclick = () => { st.block = b; save(); drawMap(); }; x._b = b; return x; });
  const hov = el("div", { class: "stl-read", html: "Move the pointer over the map: the reduction degree of each cell." }, p2);
  const p3 = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "Average an area (all its neutrons together)" }, p3);
  const rowA = el("div", { class: "an-col" }, p3);
  const ab = Object.keys(c.areas).map((k) => { const b = el("button", { class: "stl-seg", text: c.names[k] }, rowA); b.onclick = () => { if (!st.pred) return; st.read[k] = c.r[k][0]; st.sel = k; save(); drawMap(); table(); }; b._k = k; return b; });
  const tbl = el("div", {}, p3);
  const fb = el("div", { class: "stl-fb" }, p3);
  const p4 = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "3 · Across the height of the bent part (area A, cells of 0.5 mm, averaged along x)" }, p4);
  const gP = sv("svg", { viewBox: "0 0 760 230", class: "stl-svg" }, p4);

  const F = c.field, L = 60, T = 20, S = 400, vmax = 0.8;
  const PX = (x) => L + S * (x + F) / (2 * F), PY = (y) => T + S - S * (y + F) / (2 * F);
  function drawMap() {
    bs.forEach((b) => b.classList.toggle("on", b._b === st.block));
    gM.innerHTML = "";
    if (!st.pred) { todo2.innerHTML = "Make your prediction in 1 first: the map opens then."; sv("rect", { x: L, y: T, width: S, height: S, fill: "var(--w-field)" }, gM); return; }
    todo2.innerHTML = "Compare the map with your prediction. Then <b>change the size of the cells</b>: what do you win, what do you lose? And <b>average the areas</b> (right).";
    const m = c.maps[String(st.block)], ny = m.length, nx = m[0].length, w = st.block * c.cell;
    const cv = document.createElement("canvas"); cv.width = nx; cv.height = ny;
    const cx = cv.getContext("2d"), im = cx.createImageData(nx, ny);
    for (let i = 0; i < ny; i++) for (let j = 0; j < nx; j++) {
      const v = m[ny - 1 - i][j], k = 4 * (i * nx + j), col = v == null ? [128, 128, 128] : cmap(v / vmax);
      im.data[k] = col[0]; im.data[k + 1] = col[1]; im.data[k + 2] = col[2]; im.data[k + 3] = 255;
    }
    cx.putImageData(im, 0, 0);
    const Sw = S * nx * w / (2 * F), Sh = S * ny * w / (2 * F);
    const img = sv("image", { x: L, y: T + S - Sh, width: Sw, height: Sh, preserveAspectRatio: "none", style: "image-rendering:pixelated" }, gM);
    img.setAttribute("href", cv.toDataURL());
    sv("rect", { x: L, y: T, width: S, height: S, fill: "none", stroke: "var(--w-muted)" }, gM);
    [[c.clamp, "clamp"], [c.load, "load"]].forEach(([x, t]) => { sv("line", { x1: PX(x), x2: PX(x), y1: PY(6.5), y2: PY(0.5), stroke: "#fff", "stroke-width": 1.6 }, gM); sv("text", { x: PX(x), y: T - 6, "text-anchor": "middle", class: "stl-t", fill: "var(--w-text)", text: t }, gM); });
    sv("text", { x: PX(0), y: PY(-6.9) + 2, "text-anchor": "middle", class: "stl-tk", fill: "#fff", text: "reference bar" }, gM);
    if (st.sel) { const [x0, x1, y0, y1] = c.areas[st.sel]; sv("rect", { x: PX(x0), y: PY(y1), width: PX(x1) - PX(x0), height: PY(y0) - PY(y1), fill: "none", stroke: "var(--w-cyan)", "stroke-width": 2.5 }, gM); }
    [-6, -3, 0, 3, 6].forEach((v) => { sv("text", { x: PX(v), y: T + S + 15, "text-anchor": "middle", class: "stl-tk", text: v }, gM); sv("text", { x: L - 4, y: PY(v) + 4, "text-anchor": "end", class: "stl-tk", text: v }, gM); });
    sv("text", { x: L + S / 2, y: T + S + 34, "text-anchor": "middle", class: "stl-ax", text: "x, across the beam (mm)" }, gM);
    sv("text", { x: 16, y: T + S / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 16 ${T + S / 2})`, text: "y, height (mm)" }, gM);
    for (let i = 0; i < 40; i++) { const col = cmap(1 - i / 40); sv("rect", { x: L + S + 22, y: T + i * S / 40, width: 16, height: S / 40 + 0.5, fill: `rgb(${col.join(",")})` }, gM); }
    for (let v = 0; v <= vmax + 1e-9; v += 0.2) sv("text", { x: L + S + 42, y: T + S - S * v / vmax + 4, class: "stl-tk", text: Math.round(100 * v) }, gM);
    sv("text", { x: L + S + 76, y: T + S / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 ${L + S + 76} ${T + S / 2})`, text: "reduction degree r (%)" }, gM);
    gM.onmousemove = (ev) => {
      const b = gM.getBoundingClientRect(), px = (ev.clientX - b.left) * 560 / b.width, py = (ev.clientY - b.top) * 470 / b.height;
      const x = -F + 2 * F * (px - L) / S, y = -F + 2 * F * (T + S - py) / S;
      const j = Math.floor((x + F) / w), i = Math.floor((y + F) / w);
      if (i < 0 || j < 0 || i >= ny || j >= nx) return;
      const v = m[i][j];
      hov.innerHTML = `cell at x = ${(-F + (j + 0.5) * w).toFixed(2)} mm, y = ${(-F + (i + 0.5) * w).toFixed(2)} mm (${w.toFixed(1)} × ${w.toFixed(1)} mm): <b>r = ${v == null ? "?" : (100 * v).toFixed(0) + " %"}</b>`;
    };
  }
  function table() {
    let h = "<table class='stl-tbl'><tr><th>area</th><th class='n'>r ± error</th></tr>";
    Object.keys(c.areas).forEach((k) => { if (st.read[k] != null) h += `<tr><td>${c.names[k]}</td><td class='n'>${(100 * c.r[k][0]).toFixed(1)} ± ${(100 * c.r[k][1]).toFixed(1)} %</td></tr>`; });
    tbl.innerHTML = h + "</table>";
    ab.forEach((b) => b.classList.toggle("on", st.read[b._k] != null));
    const n = Object.keys(st.read).length;
    fb.className = "stl-fb";
    fb.innerHTML = n < 6 ? `${n} of 6 areas averaged.` : "All six averaged. Compare A with B and the reference, then the three slices of A.";
  }
  function profile() {
    gP.innerHTML = "";
    if (!st.pred) return;
    const m = c.maps["1"], ny = m.length, nx = m[0].length;
    const pts = [];
    for (let i = 0; i < ny; i++) {
      const y = -F + (i + 0.5) * c.cell; if (y < 0.75 || y > 6.25) continue;
      let a = 0, n = 0;
      for (let j = 0; j < nx; j++) { const x = -F + (j + 0.5) * c.cell; if (x >= -6.75 && x <= 2.75 && m[i][j] != null) { a += m[i][j]; n++; } }
      if (n) pts.push([y, a / n]);
    }
    const L2 = 60, R2 = 740, T2 = 14, B2 = 180, Xy = (y) => L2 + (R2 - L2) * (y - 0.5) / 6, Yr = (r) => B2 - (B2 - T2) * r / 0.7;
    for (let r = 0; r <= 0.7 + 1e-9; r += 0.1) { sv("line", { x1: L2, x2: R2, y1: Yr(r), y2: Yr(r), stroke: "var(--w-grid)" }, gP); sv("text", { x: L2 - 4, y: Yr(r) + 4, "text-anchor": "end", class: "stl-tk", text: Math.round(100 * r) }, gP); }
    for (let y = 1; y <= 6; y++) sv("text", { x: Xy(y), y: B2 + 16, "text-anchor": "middle", class: "stl-tk", text: y }, gP);
    sv("line", { x1: L2, x2: R2, y1: B2, y2: B2, stroke: "var(--w-muted)" }, gP);
    sv("line", { x1: L2, x2: L2, y1: T2, y2: B2, stroke: "var(--w-muted)" }, gP);
    sv("text", { x: (L2 + R2) / 2, y: B2 + 34, "text-anchor": "middle", class: "stl-ax", text: "y, height in the bar (mm): bottom edge (compressed) at 0.5, top edge (stretched) at 6.5" }, gP);
    sv("text", { x: 16, y: (T2 + B2) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 16 ${(T2 + B2) / 2})`, text: "reduction degree r (%)" }, gP);
    if (c.r.ref) { sv("line", { x1: L2, x2: R2, y1: Yr(c.r.ref[0]), y2: Yr(c.r.ref[0]), stroke: "var(--w-text2)", "stroke-dasharray": "5 3" }, gP); sv("text", { x: R2 - 2, y: Yr(c.r.ref[0]) - 4, "text-anchor": "end", class: "stl-t", text: "the reference bar" }, gP); }
    sv("path", { d: pts.map(([y, r], i) => (i ? "L" : "M") + Xy(y).toFixed(1) + " " + Yr(r).toFixed(1)).join(" "), fill: "none", stroke: "var(--w-red)", "stroke-width": 2 }, gP);
    pts.forEach(([y, r]) => sv("circle", { cx: Xy(y), cy: Yr(r), r: 4, fill: "var(--w-red)" }, gP));
  }
  function draw() {
    sketch();
    pb.forEach((b) => { b.classList.toggle("on", st.pred === b._k); b.disabled = !!st.pred && st.pred !== b._k; });
    drawMap(); table(); profile();
  }
  draw();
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
