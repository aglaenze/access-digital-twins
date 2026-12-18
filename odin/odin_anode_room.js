// The holder room of the anode modules (experiments/anode_reduction, module 3, kit.room). ODIN is set as module 2
// chose (WFM δ = 0.30 m, pinhole 30 mm, Timepix3 in histogram mode). Left: the student chooses the holder on the sample
// changer, in the beam or out of it (the open beam), the shutter and the time, and counts (Python, in a thread: kit.room);
// the last image is shown with its axes, and the series fills. Right: the planner: the error of a reduction degree for
// an area and a counting time, from the noise of the twin's own counts (calib.json): σ_r = σ₁ₕ × √(60 min / t).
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
  const st = Object.assign({ holder: c.holders[0].key, out: false, shutter: "open", t: 3600, area: "area B" }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl", "an");
  el("div", { class: "stl-k", text: "The holder room · ODIN set for the series (WFM, δ = 0.30 m, pinhole 30 mm)" }, root);
  const grid = el("div", { class: "stl-two" }, root);

  // ------------------------------------------------------------------ left: count
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Count" }, pA);
  const seg = (label, opts, key, cb) => {
    const r = el("div", { class: "stl-row" }, pA);
    el("span", { class: "stl-l", text: label }, r);
    const bs = opts.map(([v, t]) => { const b = el("button", { class: "stl-seg", text: t }, r); b.onclick = () => { st[key] = v; save(); paint(); if (cb) cb(); }; b._v = v; return b; });
    return () => bs.forEach((b) => b.classList.toggle("on", st[key] === b._v));
  };
  const p1 = seg("holder", c.holders.map((h) => [h.key, h.label]), "holder");
  const p2 = seg("position", [[false, "in the beam (stage x = 0)"], [true, "out of the beam (stage x = 500 mm)"]], "out");
  const p3 = seg("shutter", [["open", "open"], ["closed", "closed (the dark)"]], "shutter");
  const p4 = seg("time", c.times.map((t) => [t, t < 3600 ? `${t / 60} min` : "1 h"]), "t");
  const rowGo = el("div", { class: "stl-row" }, pA);
  const go = el("button", { class: "stl-go", text: "Count" }, rowGo);
  const what = el("span", { class: "stl-cap" }, rowGo);
  const msg = el("div", { class: "stl-fb" }, pA);
  const gI = sv("svg", { viewBox: "0 0 330 300", class: "stl-svg" }, pA);
  const list = el("div", {}, pA);
  function paint() {
    p1(); p2(); p3(); p4();
    const t = st.shutter === "closed" ? c.dark : st.t;
    const name = st.shutter === "closed" ? "a dark" : (st.out ? "an open beam" : `the holder “${c.holders.find((h) => h.key === st.holder).label}”`);
    what.innerHTML = `${name}, ${t >= 3600 ? "1 h" : t / 60 + " min"}${st.shutter === "closed" ? " (a dark is always 60 s)" : ""}`;
  }
  go.onclick = () => {
    const r = model.get("result") || {};
    if (r.busy) return;
    go.disabled = true; msg.className = "stl-fb"; msg.textContent = "Counting (a few seconds to compute)...";
    model.send({ do: "count", holder: st.holder, out: st.out, shutter: st.shutter, t: st.t });
  };

  function image(r) {
    gI.innerHTML = "";
    if (!r.image) { sv("text", { x: 165, y: 150, "text-anchor": "middle", class: "stl-t", text: "your last image will appear here" }, gI); return; }
    const n = r.image.length, cv = document.createElement("canvas");
    cv.width = n; cv.height = n;
    const cx = cv.getContext("2d"), im = cx.createImageData(n, n);
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const v = r.image[n - 1 - i][j], k = 4 * (i * n + j);                 // row 0 of the data is the bottom
      im.data[k] = im.data[k + 1] = im.data[k + 2] = v; im.data[k + 3] = 255;
    }
    cx.putImageData(im, 0, 0);
    const L = 56, T = 22, S = 220;
    const img = sv("image", { x: L, y: T, width: S, height: S, preserveAspectRatio: "none", style: "image-rendering:pixelated" }, gI);
    img.setAttribute("href", cv.toDataURL());
    sv("rect", { x: L, y: T, width: S, height: S, fill: "none", stroke: "var(--w-muted)" }, gI);
    [-6, -3, 0, 3, 6].forEach((v) => {
      const p = L + S * (v + 7.05) / 14.1;
      sv("text", { x: p, y: T + S + 14, "text-anchor": "middle", class: "stl-tk", text: v }, gI);
      sv("text", { x: L - 4, y: T + S - S * (v + 7.05) / 14.1 + 4, "text-anchor": "end", class: "stl-tk", text: v }, gI);
    });
    sv("text", { x: L + S / 2, y: T + S + 32, "text-anchor": "middle", class: "stl-ax", text: "x, across the beam (mm)" }, gI);
    sv("text", { x: 14, y: T + S / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${T + S / 2})`, text: "y, height (mm)" }, gI);
    sv("text", { x: L + S / 2, y: 14, "text-anchor": "middle", class: "stl-t", text: `${r.last}: ${(r.n_last || 0).toLocaleString("en")} neutrons, all λ from 2.7 to 4.5 Å` }, gI);
    sv("text", { x: L + S + 8, y: T + 10, class: "stl-tk", text: "bright:" }, gI);
    sv("text", { x: L + S + 8, y: T + 24, class: "stl-tk", text: "more" }, gI);
    sv("text", { x: L + S + 8, y: T + 38, class: "stl-tk", text: "neutrons" }, gI);
  }
  function series(r) {
    const t = r.t || {}, need = c.need;
    const items = [["dark", "dark", (t.dark || 0) > 0 ? 1 : 0, 1, "count"]].concat(
      [["open beam", "open beam", (t["open beam"] || 0) / 60, need / 60, "min"]],
      c.holders.map((h) => [h.key, h.label, (t[h.key] || 0) / 60, need / 60, "min"]));
    let h = "<b>The series</b> (the counts of the same kind add up):";
    items.forEach(([k, lab, got, want, u]) => {
      const f = Math.min(1, got / want);
      h += `<div class="an-bar"><span>${lab}</span><div class="an-track"><div class="an-fill${f >= 1 ? " ok" : ""}" style="width:${(100 * f).toFixed(0)}%"></div></div><span class="an-n">${u === "min" ? `${got.toFixed(0)} of ${want.toFixed(0)} min` : `${got} of 1`}${f >= 1 ? " ✓" : ""}</span></div>`;
    });
    const beam = (t["open beam"] || 0) + c.holders.reduce((a, x) => a + (t[x.key] || 0), 0);
    h += `<div class="stl-cap">Beam used so far: <b>${(beam / 3600).toFixed(2)} h</b> (the shutter open).</div>`;
    list.innerHTML = h;
  }
  function onResult() {
    const r = model.get("result") || {};
    go.disabled = !!r.busy;
    if (r.busy) { msg.className = "stl-fb"; msg.textContent = r.msg || "Counting..."; }
    else if (r.error) { msg.className = "stl-fb no"; msg.innerHTML = r.error; }
    else if (r.last) { msg.className = "stl-fb ok"; msg.textContent = `Recorded: ${r.last}.`; }
    image(r); series(r);
  }
  model.on("change:result", onResult);

  // ------------------------------------------------------------------ right: the noise of the twin
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Before counting: how noisy is one hour?" }, pB);
  el("div", { class: "stl-todo", html: "Each edge is a jump of only 1 to 3 % of the transmission through 0.9 mm. Maja counted these holders on the twin before: the <b>error σ<sub>1h</sub> of a reduction degree after one hour</b> (the holder and the open beam 1 h each), for areas of several sizes. Choose an area: the cells of 0.5 mm it holds are drawn." }, pB);
  const ra = el("div", { class: "stl-row" }, pB);
  const ab = Object.keys(c.sig1h).map((k) => { const b = el("button", { class: "stl-seg", text: k }, ra); b.onclick = () => { st.area = k; save(); plan(); }; b._k = k; return b; });
  const gP = sv("svg", { viewBox: "0 0 400 190", class: "stl-svg" }, pB);
  const rd = el("div", { class: "stl-read" }, pB);
  const CELLS = { "whole bar": [27, 11], "area A": [19, 11], "area B": [7, 11], "a cell of 1.5 mm": [3, 3] };
  function plan() {
    ab.forEach((b) => b.classList.toggle("on", b._k === st.area));
    gP.innerHTML = "";
    const L = 56, T = 14, k = 11, X = (x) => L + (x + 7.05) * 20, Y = (y) => T + (6.5 - y) * 20;
    sv("rect", { x: X(-7.05), y: Y(6.5), width: 14.1 * 20, height: 6 * 20, fill: "var(--w-field)", stroke: "var(--w-text2)" }, gP);
    const [nx, ny] = CELLS[st.area] || [1, 1], x0 = st.area === "area B" ? 3.25 : -6.75, y0 = st.area === "a cell of 1.5 mm" ? 2.75 : 0.75;
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) sv("rect", { x: X(x0 + 0.5 * i) + 0.5, y: Y(y0 + 0.5 * (j + 1)) + 0.5, width: 9, height: 9, fill: "var(--w-acc)", opacity: 0.55 }, gP);
    [-6, -3, 0, 3, 6].forEach((v) => sv("text", { x: X(v), y: Y(0.5) + 16, "text-anchor": "middle", class: "stl-tk", text: v }, gP));
    [1, 3, 5].forEach((v) => sv("text", { x: L - 4, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: v }, gP));
    sv("text", { x: X(0), y: Y(0.5) + 34, "text-anchor": "middle", class: "stl-ax", text: "x, across the beam (mm)" }, gP);
    sv("text", { x: 14, y: Y(3.5), "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${Y(3.5)})`, text: "y, height (mm)" }, gP);
    rd.innerHTML = `${st.area}: ${nx * ny} cells of 0.5 mm · <b>σ<sub>1h</sub> = ${(100 * c.sig1h[st.area]).toFixed(2)} %</b> after one hour.`;
  }
  paint(); plan(); onResult();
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
