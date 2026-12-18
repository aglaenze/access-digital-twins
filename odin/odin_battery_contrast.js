// The contrast bench of the battery modules (experiments/battery_operando, module 1, kit.contrast_bench).
// A · Fyr's cell seen edge-on, layer by layer, as a radiograph through the 16 mm of its disks (and the casing), with
//     X-rays (100 keV) or neutrons (ODIN's beam): the student first clicks the layer expected to be darkest with
//     neutrons, then switches the beam. B · the graphite filled with lithium (x in LixC6 from 0 to 1): the transmission
//     of 16 mm of electrode for both beams, drawn where the student has moved x. The attenuation coefficients come from
//     the twin (calib.json, gen_calib.py). Model "state": pick (layer predicted), beam, x, seen (x range swept).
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

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ pick: null, beam: "neutrons", x: 0, lo: 0, hi: 0 }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The contrast bench · what X-rays and neutrons see of Fyr's cell" }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const L = {}; c.layers.forEach((l) => { L[l.name] = l; });
  const casing = (b) => b === "neutrons" ? L["aluminum casing"].n * c.casing.al + L["PTFE lining"].n * c.casing.ptfe
    : L["aluminum casing"].x * c.casing.al + L["PTFE lining"].x * c.casing.ptfe;
  // the electrode: neutrons, the change of attenuation of the twin's beam behind the cell; X-rays, μ grows with Li
  const muEl = (b, x) => b === "neutrons" ? L["graphite, x = 0"].n + interp(x, c.dmu.x, c.dmu.hard) : L["graphite, x = 0"].x + x * c.xli;
  const stack = [                                         // from the bottom (mm), as the cell stands
    ["steel collector", 1.0, "steel collector"], ["lithium metal", 0.75, "lithium metal"], ["separator", 0.26, "separator"],
    ["graphite electrode", 0.40, "graphite, x = 0"], ["steel collector ", 1.0, "steel collector"]];
  const mu = (key, b) => key === "graphite, x = 0" ? muEl(b, st.x) : (b === "neutrons" ? L[key].n : L[key].x);
  const T = (key, b) => Math.exp(-mu(key, b) * c.chord - casing(b));

  // --------------------------------------------------------------------------------- A · the radiograph of the stack
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The cell edge-on: what reaches the camera behind each layer" }, pA);
  const todoA = el("div", { class: "stl-todo" }, pA);
  const rowB = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "beam" }, rowB);
  const bN = el("button", { class: "stl-seg", text: "neutrons (ODIN)" }, rowB);
  const bX = el("button", { class: "stl-seg", text: `X-rays (${c.note.split(",")[0]})` }, rowB);
  const gA = sv("svg", { viewBox: "0 0 520 330", class: "stl-svg" }, pA);
  const fbA = el("div", { class: "stl-fb" }, pA);

  function drawA() {
    gA.innerHTML = "";
    const y0 = 290, k = 64, xL = 250, xR = 400;           // 64 px per mm of the stack
    sv("text", { x: 260, y: 18, "text-anchor": "middle", class: "stl-t", text: st.pick == null ? "click a layer" : `${st.beam === "neutrons" ? "neutron" : "X-ray"} image, 16 mm crossed (+ casing)` }, gA);
    let y = y0;
    stack.forEach(([name, h, key], i) => {
      const hh = h * k, top = y - hh;
      const g = sv("g", { class: "bat-layer" }, gA);
      const show = st.pick != null;
      const t = T(key, st.beam);
      const gray = show ? Math.round(255 * Math.min(1, t / 0.45)) : 200;
      sv("rect", { x: xL, y: top, width: xR - xL, height: hh, fill: show ? `rgb(${gray},${gray},${gray})` : "var(--w-field)", stroke: "var(--w-line2)" }, g);
      const hit = sv("rect", { class: "bat-hit", x: 10, y: top, width: 500, height: hh, fill: "transparent", stroke: st.pick === i ? "var(--w-hl)" : "none", "stroke-width": 2 }, g);
      sv("text", { x: xL - 8, y: top + hh / 2 + 4, "text-anchor": "end", class: "stl-t", text: name.trim() + (key === "graphite, x = 0" ? ` (x = ${st.x.toFixed(2)})` : "") + `, ${h.toFixed(2)} mm` }, g);
      if (show) sv("text", { x: xR + 10, y: top + hh / 2 + 4, class: "stl-t", text: `T = ${t < 0.001 ? t.toExponential(1) : t.toFixed(3)}` }, g);
      g.addEventListener("click", () => { if (st.pick == null) { st.pick = i; save(); draw(); } });
      y = top;
    });
    sv("text", { x: 260, y: 318, "text-anchor": "middle", class: "stl-tk", text: "brighter = more of the beam reaches the camera (gray scale 0 to T = 0.45)" }, gA);
    bN.classList.toggle("on", st.beam === "neutrons"); bX.classList.toggle("on", st.beam === "xray");
    bN.disabled = bX.disabled = st.pick == null;
    if (st.pick == null) {
      todoA.innerHTML = "<b>First, a guess.</b> With neutrons, which layer will be the <b>darkest</b> in the image? <b>Click it.</b>";
      fbA.textContent = "";
    } else {
      todoA.innerHTML = "Now <b>switch the beam</b>: compare the same cell with X-rays and with neutrons.";
      const ok = stack[st.pick][2] === "lithium metal";
      fbA.className = "stl-fb " + (ok ? "ok" : "no");
      fbA.innerHTML = (ok ? "<b>Right:</b> " : `<b>Not the ${stack[st.pick][0].trim()}:</b> `) +
        `with neutrons the lithium metal lets through T = ${T("lithium metal", "neutrons").toExponential(1)} of the beam, μ = ${L["lithium metal"].n.toFixed(2)} cm⁻¹ against ${L["steel collector"].n.toFixed(2)} for the steel. With X-rays it is the most transparent layer: μ = ${L["lithium metal"].x.toFixed(3)} cm⁻¹.`;
    }
  }
  bN.onclick = () => { st.beam = "neutrons"; save(); draw(); };
  bX.onclick = () => { st.beam = "xray"; save(); draw(); };

  // --------------------------------------------------------------------------------- B · lithium in the electrode
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Fill the graphite with lithium" }, pB);
  const todoB = el("div", { class: "stl-todo" }, pB);
  const rowX = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", text: "x in LiₓC₆" }, rowX);
  const xs = el("input", { type: "range", min: "0", max: "1", step: "0.01", value: String(st.x), class: "stl-range" }, rowX);
  const xv = el("b", { class: "stl-v" }, rowX);
  const gB = sv("svg", { viewBox: "0 0 460 270", class: "stl-svg" }, pB);
  const rd = el("div", { class: "stl-read" }, pB);
  el("div", { class: "stl-cap", html: "T / T₀: the transmission of the 16 mm of electrode divided by its value before any lithium (x = 0). x = 1 is LiC₆: one lithium atom for six carbons." }, pB);

  function drawB() {
    gB.innerHTML = "";
    const o = { L: 56, R: 440, T: 14, B: 222, x0: 0, x1: 1, y0: 0, y1: 1.05, xt: [0, 0.2, 0.4, 0.6, 0.8, 1], yt: [0, 0.2, 0.4, 0.6, 0.8, 1], xl: "x in LiₓC₆ (lithium atoms per six carbons)", yl: "T / T₀ of the electrode", fy: (v) => v.toFixed(1) };
    const { X, Y } = frame(gB, o);
    if (st.hi > st.lo) {
      for (const [b, col] of [["neutrons", "var(--w-red)"], ["xray", "var(--w-blue)"]]) {
        let d = "";
        for (let x = st.lo; x <= st.hi + 1e-9; x += 0.01) d += (d ? " L" : "M") + `${X(x).toFixed(1)} ${Y(Math.exp(-(muEl(b, x) - muEl(b, 0)) * c.chord)).toFixed(1)}`;
        sv("path", { d, fill: "none", stroke: col, "stroke-width": 2.2 }, gB);
      }
      sv("text", { x: X(0.98), y: Y(0.93), "text-anchor": "end", class: "stl-t", style: "fill:var(--w-blue)", text: "X-rays" }, gB);
      sv("text", { x: X(0.98), y: Y(Math.exp(-(muEl("neutrons", 0.98) - muEl("neutrons", 0)) * c.chord)) - 8, "text-anchor": "end", class: "stl-t", style: "fill:var(--w-red)", text: "neutrons" }, gB);
    }
    sv("line", { x1: X(st.x), x2: X(st.x), y1: o.T, y2: o.B, stroke: "var(--w-hl)" }, gB);
    xv.textContent = st.x.toFixed(2);
    const Tn = Math.exp(-muEl("neutrons", st.x) * c.chord), Tn0 = Math.exp(-muEl("neutrons", 0) * c.chord);
    const Tx = Math.exp(-muEl("xray", st.x) * c.chord), Tx0 = Math.exp(-muEl("xray", 0) * c.chord);
    rd.innerHTML = `16 mm of electrode at x = ${st.x.toFixed(2)}: neutrons <b>T = ${Tn.toFixed(4)}</b> (x = 0: ${Tn0.toFixed(4)}), ` +
      `X-rays <b>T = ${Tx.toFixed(4)}</b> (x = 0: ${Tx0.toFixed(4)}).`;
    todoB.innerHTML = st.hi - st.lo < 0.95 ? "<b>Move x</b> from 0 to 1: the curves appear where you go."
      : "Read T at x = 0 and at x = 1 for each beam: how much darker does the lithium make the electrode?";
  }
  xs.oninput = () => { st.x = +xs.value; st.lo = Math.min(st.lo, st.x); st.hi = Math.max(st.hi, st.x); drawB(); drawA(); };
  xs.onchange = save;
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
