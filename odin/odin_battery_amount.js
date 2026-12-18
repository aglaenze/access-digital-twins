// The lithium bench of the battery modules (experiments/battery_operando, module 4, kit.amount_bench), on the
// student's film (kit.series_x: the mean Δμ of the electrode at each time).
//   A · the calibration curve Δμ(x) of the twin (the spectrum behind the cell): the student's Δμ at the end of the
//       lithiation as a horizontal line; the student drags the marker x along the axis until it meets the curve;
//   B · x of every image, once A is done, and the line of the cycler (x = t / 35 h) once the student adds it;
//   C · the lithium left: the student drags a horizontal line onto the last images (at rest).
// Model "state": xa (x read in A), cyc (cycler line shown), left (x left read in C).
const NS = "http://www.w3.org/2000/svg";
function el(tag, a = {}, p = null) { const e = document.createElement(tag); for (const [k, v] of Object.entries(a)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); } if (p) p.appendChild(e); return e; }
function sv(tag, a, p) { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(a || {})) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); } if (p) p.appendChild(e); return e; }
function frame(g, o) {
  const X = (v) => o.L + (o.R - o.L) * (v - o.x0) / (o.x1 - o.x0), Y = (v) => o.B - (o.B - o.T) * (v - o.y0) / (o.y1 - o.y0);
  for (const v of o.yt) { sv("line", { x1: o.L, x2: o.R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, g); sv("text", { x: o.L - 5, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: (o.fy || String)(v) }, g); }
  for (const v of o.xt) { sv("line", { x1: X(v), x2: X(v), y1: o.B, y2: o.B + 4, stroke: "var(--w-muted)" }, g); sv("text", { x: X(v), y: o.B + 16, "text-anchor": "middle", class: "stl-tk", text: (o.fx || String)(v) }, g); }
  sv("line", { x1: o.L, x2: o.R, y1: o.B, y2: o.B, stroke: "var(--w-muted)" }, g); sv("line", { x1: o.L, x2: o.L, y1: o.T, y2: o.B, stroke: "var(--w-muted)" }, g);
  sv("text", { x: (o.L + o.R) / 2, y: o.B + 32, "text-anchor": "middle", class: "stl-ax", text: o.xl }, g);
  const ym = (o.T + o.B) / 2, yx = o.yx || 12; sv("text", { x: yx, y: ym, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 ${yx} ${ym})`, text: o.yl }, g);
  return { X, Y };
}
const interp = (v, xs, ys) => { if (v <= xs[0]) return ys[0]; for (let i = 1; i < xs.length; i++) if (v <= xs[i]) return ys[i - 1] + (ys[i] - ys[i - 1]) * (v - xs[i - 1]) / (xs[i] - xs[i - 1]); return ys[ys.length - 1]; };
function dragger(svg, W, onMove, onEnd) {
  let on = false;
  const at = (ev) => { const r = svg.getBoundingClientRect(); return [(ev.clientX - r.left) * W / r.width, (ev.clientY - r.top) * W / r.width]; };
  svg.addEventListener("pointerdown", (ev) => { on = true; svg.setPointerCapture(ev.pointerId); onMove(...at(ev)); });
  svg.addEventListener("pointermove", (ev) => { if (on) onMove(...at(ev)); });
  svg.addEventListener("pointerup", () => { if (on) { on = false; onEnd(); } });
}

function render({ model, el: root }) {
  const c = model.get("ctx"), S = c.S;
  const st = Object.assign({ xa: null, cyc: false, left: null, xdrag: 0.5, ydrag: 0.5 }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  const k30 = S.t.reduce((b, t, i) => Math.abs(t - c.t_lith) < Math.abs(S.t[b] - c.t_lith) ? i : b, 0);
  const d30 = S.dmu[k30], x30 = interp(d30, c.dmu.hard, c.dmu.x);
  const rest = S.t.map((t, i) => [t, i]).filter(([t]) => t >= c.t_lith + c.t_delith + 0.5).map(([, i]) => i);
  const xLeft = rest.length ? rest.reduce((s, i) => s + S.x[i], 0) / rest.length : S.x[S.x.length - 1];
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The lithium bench · from your Δμ to lithium atoms, against the cycler" }, root);
  const grid = el("div", { class: "stl-two" }, root);

  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Read x on the calibration curve" }, pA);
  const todoA = el("div", { class: "stl-todo" }, pA);
  const gA = sv("svg", { viewBox: "0 0 470 290", class: "stl-svg bat-drag" }, pA);
  const fbA = el("div", { class: "stl-fb" }, pA);
  el("div", { class: "stl-cap", html: "The curve: Δμ of 16 mm of electrode for each x, computed by the twin from the cross-sections of lithium and graphite (NCrystal) and the spectrum of the neutrons that reach the camera through the cell." }, pA);

  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Your images against the cycler" }, pB);
  const todoB = el("div", { class: "stl-todo" }, pB);
  const rowB = el("div", { class: "stl-row" }, pB);
  const bCyc = el("button", { class: "stl-seg", text: "add what the cycler counted: x = t / 35 h" }, rowB);
  const gB = sv("svg", { viewBox: "0 0 470 290", class: "stl-svg bat-dragy" }, pB);
  const fbB = el("div", { class: "stl-fb" }, pB);

  const oA = { L: 56, R: 455, T: 14, B: 236, x0: 0, x1: 1.2, y0: 0, y1: 1.3, xt: [0, 0.2, 0.4, 0.6, 0.8, 1, 1.2], yt: [0, 0.4, 0.8, 1.2], xl: "x in LiₓC₆", yl: "Δμ of the electrode (cm⁻¹)", fx: (v) => v.toFixed(1), fy: (v) => v.toFixed(1) };
  const oB = { L: 56, R: 455, T: 14, B: 236, x0: 0, x1: 55, y0: 0, y1: 1.1, xt: [0, 10, 20, 30, 40, 50], yt: [0, 0.2, 0.4, 0.6, 0.8, 1.0], xl: "time of the cycle (h)", yl: "mean x in LiₓC₆", fy: (v) => v.toFixed(1) };
  function drawA() {
    gA.innerHTML = "";
    const { X, Y } = frame(gA, oA);
    let d = ""; c.dmu.x.forEach((x, i) => { if (x <= 1.2) d += (d ? " L" : "M") + `${X(x).toFixed(1)} ${Y(c.dmu.hard[i]).toFixed(1)}`; });
    sv("path", { d, fill: "none", stroke: "var(--w-text2)", "stroke-width": 2 }, gA);
    sv("line", { x1: oA.L, x2: oA.R, y1: Y(d30), y2: Y(d30), stroke: "var(--w-red)", "stroke-dasharray": "5 3" }, gA);
    sv("text", { x: oA.L + 6, y: Y(d30) - 6, class: "stl-t", style: "fill:var(--w-red)", text: `your Δμ at ${S.t[k30]} h: ${d30.toFixed(3)} cm⁻¹` }, gA);
    const xd = st.xa != null ? st.xa : st.xdrag;
    sv("line", { x1: X(xd), x2: X(xd), y1: oA.T, y2: oA.B, stroke: "var(--w-hl)", "stroke-width": 2 }, gA);
    sv("circle", { cx: X(xd), cy: Y(interp(xd, c.dmu.x, c.dmu.hard)), r: 5, fill: "var(--w-hl)" }, gA);
    sv("text", { x: X(xd) + 6, y: oA.B - 8, class: "stl-t", text: `x = ${xd.toFixed(2)}` }, gA);
    if (st.xa == null) { todoA.innerHTML = `<b>Drag</b> the yellow line along x until its dot sits on your Δμ (the red line), then let go.`; fbA.textContent = ""; }
    else {
      const ok = Math.abs(st.xa - x30) < 0.03;
      todoA.innerHTML = ok ? "Read. Every image is converted the same way in B." : "Not quite on your line: drag again.";
      fbA.className = "stl-fb " + (ok ? "ok" : "no");
      fbA.innerHTML = ok ? `Δμ = ${d30.toFixed(3)} cm⁻¹ meets the curve at <b>x = ${x30.toFixed(2)}</b>: ${x30.toFixed(2)} lithium atoms for six carbons, on average, at ${S.t[k30]} h.` : `At x = ${st.xa.toFixed(2)} the curve gives Δμ = ${interp(st.xa, c.dmu.x, c.dmu.hard).toFixed(3)}, not ${d30.toFixed(3)} cm⁻¹.`;
    }
  }
  const okA = () => st.xa != null && Math.abs(st.xa - x30) < 0.03;
  function drawB() {
    gB.innerHTML = "";
    pB.classList.toggle("bat-lock", !okA());
    const { X, Y } = frame(gB, oB);
    if (!okA()) { todoB.innerHTML = "Read x in A first."; return; }
    if (st.cyc) {
      let d = ""; for (let t = 0; t <= 55; t += 0.25) { const x = t <= c.t_lith ? t / c.crate : Math.max((2 * c.t_lith - t) / c.crate, (c.t_lith - c.t_delith) / c.crate); d += (d ? " L" : "M") + `${X(t).toFixed(1)} ${Y(x).toFixed(1)}`; }
      sv("path", { d, fill: "none", stroke: "var(--w-green)", "stroke-width": 2, "stroke-dasharray": "6 3" }, gB);
      sv("text", { x: X(c.t_lith) - 4, y: Y(c.t_lith / c.crate) - 8, "text-anchor": "end", class: "stl-t", style: "fill:var(--w-green)", text: "the cycler: x = t / 35 h" }, gB);
    }
    S.t.forEach((t, i) => sv("circle", { cx: X(t), cy: Y(S.x[i]), r: 3.5, fill: "var(--w-red)" }, gB));
    sv("text", { x: oB.R, y: oB.T + 12, "text-anchor": "end", class: "stl-t", style: "fill:var(--w-red)", text: "your images" }, gB);
    const yl = st.left != null ? st.left : st.ydrag;
    if (st.cyc) {
      sv("line", { x1: X(40), x2: oB.R, y1: Y(yl), y2: Y(yl), stroke: "var(--w-hl)", "stroke-width": 2 }, gB);
      sv("text", { x: X(40), y: Y(yl) - 6, class: "stl-t", text: `x left = ${yl.toFixed(2)}` }, gB);
    }
    bCyc.classList.toggle("on", st.cyc);
    if (!st.cyc) { todoB.innerHTML = "Each dot is one of your images, converted as in A. Now <b>add the cycler</b>: it only knows the charge that went in."; fbB.textContent = ""; }
    else if (st.left == null) { todoB.innerHTML = "After the delithiation the cycle rests: <b>drag the yellow line</b> up or down onto your last images, the lithium that stayed."; fbB.textContent = ""; }
    else {
      const ok = Math.abs(st.left - xLeft) < 0.04;
      todoB.innerHTML = ok ? "Images and cycler agree while the lithium goes in; they part when it comes back." : "Not on your last images: drag again.";
      fbB.className = "stl-fb " + (ok ? "ok" : "no");
      fbB.innerHTML = ok ? `About <b>x = ${xLeft.toFixed(2)}</b> stays in the electrode after the cycle: lithium that went in and never came back.` : `Your last images sit at x ≈ ${xLeft.toFixed(2)}, not ${st.left.toFixed(2)}.`;
    }
  }
  dragger(gA, 470, (px) => { if (okA()) return; st.xa = null; st.xdrag = Math.max(0, Math.min(1.2, oA.x0 + (oA.x1 - oA.x0) * (px - oA.L) / (oA.R - oA.L))); drawA(); },
    () => { if (okA()) return; st.xa = st.xdrag; save(); draw(); });
  dragger(gB, 470, (_px, py) => { if (!st.cyc || (st.left != null && Math.abs(st.left - xLeft) < 0.04)) return; st.left = null; st.ydrag = Math.max(0, Math.min(1.1, oB.y0 + (oB.y1 - oB.y0) * (oB.B - py) / (oB.B - oB.T))); drawB(); },
    () => { if (!st.cyc || (st.left != null && Math.abs(st.left - xLeft) < 0.04)) return; st.left = st.ydrag; save(); drawB(); });
  bCyc.onclick = () => { st.cyc = true; save(); drawB(); };
  function draw() { drawA(); drawB(); }
  draw();
}
if (typeof window !== "undefined" && !window.__twinSvgCap) {
  window.__twinSvgCap = true;
  const capSvg = (s) => {
    if (s.dataset.capped || s.getAttribute("preserveAspectRatio") === "none" || s.getAttribute("width")) return;
    const w = parseFloat((s.getAttribute("viewBox") || "").split(/[ ,]+/)[2]);
    const cs = getComputedStyle(s);
    if (!w || cs.maxWidth !== "none" || cs.position === "absolute") return;
    s.dataset.capped = "1"; s.style.maxWidth = Math.round(1.0 * w) + "px"; s.style.marginLeft = s.style.marginRight = "auto";
  };
  const scan = (n) => { if (n.nodeType !== 1) return; if (n.matches("svg[viewBox]")) capSvg(n); n.querySelectorAll("svg[viewBox]").forEach(capSvg); };
  const start = () => { scan(document.body); new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true }); };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
}
export default { render };
