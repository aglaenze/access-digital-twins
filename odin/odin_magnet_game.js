// The game of the magnet modules (experiments/magnet_field, the last module, kit.game_bench): the display of the
// coil's power supply broke; the current is unknown. A · the plan: an element of the matrix (P_yy, P_zz, P_yz, P_zy)
// and an exposure, measured at the center of the coil (two images: Python, the fast twin calibrated on the twin's
// counts); 20 min of beam (shown on the right). A · the points against λ and the model of a field along the coil's axis for the ∫B dl of
// the slider: the student moves it until the curves pass through the points. C · the current, computed by the student
// (I = 0.6 A × ∫B dl / ∫B dl at 0.6 A), typed and sent. Model "state": comp, t, J; "result": meas, sent, score.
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
function rotate(v, u, th) {
  const c = Math.cos(th), s = Math.sin(th), d = u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
  const cr = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  return [0, 1, 2].map((k) => v[k] * c + cr[k] * s + u[k] * d * (1 - c));
}
const COMPS = ["yy", "zz", "yz", "zy"];
const COL = { yy: "#1F77B4", zz: "#2CA02C", yz: "#C0392B", zy: "#9467BD" };
const E = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ comp: "yy", t: 30, J: 3.0 }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl", "mg");
  el("div", { class: "stl-k", text: "The current of the coil · 20 minutes of beam" }, root);
  const grid = el("div", { class: "stl-two mg-wideleft" }, root);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your points, and the model of the field" }, pB);
  const g = sv("svg", { viewBox: "0 0 560 330", class: "stl-svg" }, pB);
  const rowJ = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", text: "model: ∫B dl" }, rowJ);
  const sJ = el("input", { type: "range", min: 0.5, max: 16, step: 0.01, value: st.J, class: "stl-range" }, rowJ);
  const vJ = el("b", { class: "stl-v" }, rowJ);
  const rowJ2 = el("div", { class: "stl-row" }, pB);
  const fine = [-0.1, -0.01, 0.01, 0.1].map((d) => { const b = el("button", { class: "stl-seg", text: (d > 0 ? "+" : "−") + Math.abs(d) }, rowJ2); b.onclick = () => { st.J = Math.max(0.5, Math.min(16, Math.round((st.J + d) * 100) / 100)); sJ.value = st.J; save(); draw(); }; return b; });
  el("span", { class: "stl-cap", text: "µT·m: fine steps" }, rowJ2);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Plan and measure" }, pA);
  const beam = el("div", { class: "stl-gauge" }, pA);
  const rowC = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "element" }, rowC);
  const cb = COMPS.map((k) => { const b = el("button", { class: "stl-seg", html: `P<sub>${k}</sub>` }, rowC); b.onclick = () => { st.comp = k; save(); draw(); }; b._v = k; return b; });
  const rowT = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "each image" }, rowT);
  const tb = [5, 10, 30, 60, 120].map((t) => { const b = el("button", { class: "stl-seg", text: `${t} s` }, rowT); b.onclick = () => { st.t = t; save(); draw(); }; b._v = t; return b; });
  const rowM = el("div", { class: "stl-row" }, pA);
  const go = el("button", { class: "stl-go", text: "▶ Measure (2 images)" }, rowM);
  const again = el("button", { class: "stl-seg", text: "Start again" }, rowM);
  el("div", { class: "stl-cap", html: "The center of the coil (0.9 mm × 0.9 mm), the field along x, the axis of the coil. Each element takes two images: the spin in along +i and −i. Divided by P<sub>0</sub>." }, pA);
  el("div", { class: "stl-h", text: "C · Send the current", style: "margin-top:10px" }, pA);
  el("div", { class: "stl-cap", html: `At 0.6 A the center gives <b>∫B dl = ${c.J06.toFixed(2)} µT·m</b> (${c.own ? "your module 4" : "the twin's calculation"}). The field of a coil is proportional to its current.` }, pA);
  const rowS = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "current I (A)" }, rowS);
  const inp = el("input", { type: "number", step: "0.001", min: "0", max: "3", class: "stl-num" }, rowS);
  const send = el("button", { class: "stl-go", text: "Send to the workshop" }, rowS);
  const fb = el("div", { class: "stl-fb" }, pA);

  function model_(comp, l) {
    const i = "xyz".indexOf(comp[0]), j = "xyz".indexOf(comp[1]);
    return rotate(E[i], c.u, -c.c * l * st.J * 1e-6)[j];
  }
  function draw() {
    const r = model.get("result") || {};
    const meas = r.meas || [];
    const used = meas.reduce((s, m) => s + 2 * m.t, 0) / 60, left = c.budget - used;
    beam.innerHTML = `<span class="c">beam left</span> <span class="n">${left.toFixed(1)}</span> <span class="u">of ${c.budget} min</span>`;
    beam.className = "stl-gauge" + (left < 2 ? " no" : "");
    cb.forEach((b) => b.classList.toggle("on", b._v === st.comp));
    tb.forEach((b) => b.classList.toggle("on", b._v === st.t));
    go.disabled = !!r.sent || 2 * st.t / 60 > left + 1e-9;
    go.textContent = `▶ Measure P${st.comp} (2 × ${st.t} s)`;
    send.disabled = !!r.sent || !meas.length; inp.disabled = !!r.sent;
    vJ.textContent = `${(+st.J).toFixed(2)} µT·m`;
    // the plot
    g.innerHTML = "";
    const PL = 52, PR = 470, PT = 12, PB = 280, X = (l) => PL + (PR - PL) * (l - 1.4) / 4.7, Y = (p) => PB - (PB - PT) * (p + 1.1) / 2.2;
    for (let p = -1; p <= 1.001; p += 0.5) { sv("line", { x1: PL, x2: PR, y1: Y(p), y2: Y(p), stroke: "var(--w-grid)" }, g); sv("text", { x: PL - 6, y: Y(p) + 4, "text-anchor": "end", class: "stl-tk", text: p }, g); }
    for (let l = 2; l <= 6; l++) sv("text", { x: X(l), y: PB + 16, "text-anchor": "middle", class: "stl-tk", text: l }, g);
    sv("line", { x1: PL, x2: PR, y1: PB, y2: PB, stroke: "var(--w-muted)" }, g);
    sv("line", { x1: PL, x2: PL, y1: PT, y2: PB, stroke: "var(--w-muted)" }, g);
    sv("text", { x: (PL + PR) / 2, y: PB + 36, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, g);
    sv("text", { x: 14, y: (PT + PB) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(PT + PB) / 2})`, text: "P (divided by P0)" }, g);
    const shown = [...new Set(meas.map((m) => m.comp))];
    shown.forEach((k, q) => {
      let d = "";
      for (let l = 1.5; l <= 6.0; l += 0.02) d += (d ? " L" : "M") + `${X(l).toFixed(1)} ${Y(model_(k, l)).toFixed(1)}`;
      sv("path", { d, fill: "none", stroke: COL[k], "stroke-width": 2, opacity: 0.85 }, g);
      sv("line", { x1: 482, x2: 500, y1: 24 + 20 * q, y2: 24 + 20 * q, stroke: COL[k], "stroke-width": 2.5 }, g);
      sv("text", { x: 504, y: 28 + 20 * q, class: "stl-t", text: `P${k}` }, g);
    });
    meas.forEach((m) => m.P.forEach((p, k) => {
      const l = c.lam[k];
      sv("line", { x1: X(l), x2: X(l), y1: Y(p - m.dP[k]), y2: Y(p + m.dP[k]), stroke: COL[m.comp] }, g);
      sv("circle", { cx: X(l), cy: Y(p), r: 3, fill: COL[m.comp] }, g);
    }));
    if (!meas.length) sv("text", { x: (PL + PR) / 2, y: (PT + PB) / 2, "text-anchor": "middle", class: "stl-t", text: "measure an element in B" }, g);
    if (r.sent) {
      const s = r.score || {};
      fb.className = "stl-fb " + (s.points >= 100 ? "ok" : "no");
      fb.innerHTML = `Sent: <b>${(+r.sent).toFixed(3)} A</b>. Score: <b>${s.score} points</b> (${s.points} for the current, ${s.bonus} for the ${(+s.left).toFixed(1)} min of beam left). The workshop answers below.`;
    } else fb.innerHTML = meas.length ? "Move ∫B dl until the curves pass through your points, compute I, type it and send." : "";
  }
  sJ.oninput = () => { st.J = +sJ.value; draw(); };
  sJ.onchange = save;
  go.onclick = () => { go.disabled = true; model.send({ do: "measure", comp: st.comp, t: st.t }); };
  again.onclick = () => { model.send({ do: "again" }); };
  send.onclick = () => { const v = parseFloat(inp.value); if (!(v > 0)) { fb.innerHTML = "Type a current in A first."; return; } model.send({ do: "send", I: v }); };
  model.on("change:result", draw);
  draw();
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
