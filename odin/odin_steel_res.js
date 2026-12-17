// The resolution bench of the steel modules (experiments/steel_strain, module 3, kit.res_bench): is the edge sharp
// enough to see it move by a few thousandths of an ångström? The student first bets on a chopper mode (the natural
// pulse: eight times more neutrons, a wide edge; WFM: fewer neutrons, a sharp edge), then counts for a time of his
// choice: the points of the specimen without load (gray) and loaded (red) are drawn from the spectra the twin
// counted (ctx.modes[m].o: open beam per wavelength bin and second; .p: the edge fitted; .s1: the error of the edge
// position for 60 s, from the twin's fits), with their counting noise. The gauges give the error of one edge, of the
// strain, and how many errors the shift is. state: bet, mode, tmin, seed.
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
function erfc(x) {                                   // Abramowitz & Stegun 7.1.26
  const z = Math.abs(x), t = 1 / (1 + 0.3275911 * z);
  const y = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * Math.exp(-z * z);
  return x >= 0 ? y : 2 - y;
}
const model = (l, p) => p[2] + p[3] * (l - p[0]) + 0.5 * p[4] * erfc(-(l - p[0]) / (Math.SQRT2 * p[1]));
function rng(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
function gauss(r) { let u = 0, v = 0; while (u === 0) u = r(); v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
const TIMES = [1, 2, 4, 8, 15, 30, 60, 120, 240];

function render({ model: mdl, el: root }) {
  const c = mdl.get("ctx");
  const st = Object.assign({ bet: null, mode: "wfm", ti: 2, seed: 7 }, mdl.get("state") || {});
  const save = () => { mdl.set("state", Object.assign({}, st)); mdl.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Sharp enough? · the edge seen with the natural pulse and with WFM" }, root);
  const bet = el("div", { class: "stl-todo" }, root);
  const ctl = el("div", { class: "stl-row" }, root);
  el("span", { class: "stl-l", text: "choppers" }, ctl);
  const bN = el("button", { class: "stl-seg", text: "natural pulse" }, ctl);
  const bW = el("button", { class: "stl-seg", text: "WFM (δ = 0.30 m)" }, ctl);
  el("span", { class: "stl-l", text: "each count", style: "margin-left:14px;min-width:0" }, ctl);
  const tr = el("input", { type: "range", min: "0", max: String(TIMES.length - 1), step: "1", value: String(st.ti), class: "stl-range", style: "max-width:220px" }, ctl);
  const tV = el("b", { class: "stl-v" }, ctl);
  const again = el("button", { class: "stl-seg", text: "Count again" }, ctl);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The (111) edge in the middle of the specimen" }, pA);
  const g = sv("svg", { viewBox: "0 0 560 300", class: "stl-svg", style: "max-width:560px" }, pA);
  el("div", { class: "stl-cap", html: "Gray: without load. Red: pulled with 10.75 kN. Points: what a count of this time gives (the same time for the open beam, the specimen without load and loaded), with its error bars; lines: the edges without noise." }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · What a fit would give" }, pB);
  const gauges = el("div", {}, pB);
  const say = el("div", { class: "stl-fb" }, pB);

  const L = 52, R = 548, T = 16, B = 250, x0 = 3.95, x1 = 4.40;
  const X = (l) => L + (R - L) * (l - x0) / (x1 - x0);
  let y0 = 0.6, y1 = 0.85;
  const Y = (t) => B - (B - T) * (t - y0) / (y1 - y0);

  function draw() {
    const m = c.modes[st.mode], tmin = TIMES[st.ti], t = 60 * tmin;
    bN.classList.toggle("on", st.mode === "natural"); bW.classList.toggle("on", st.mode === "wfm");
    tV.textContent = tmin < 60 ? `${tmin} min` : `${tmin / 60} h`;
    const pl = m.p.slice(); pl[0] = m.p[0] + c.shift;
    // the vertical range from the curve
    y0 = Math.floor((m.p[2] - 0.03) * 50) / 50; y1 = Math.ceil((m.p[2] + m.p[4] + 0.03) * 50) / 50;
    g.innerHTML = "";
    for (let v = y0; v <= y1 + 1e-9; v += 0.02) {
      sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, g);
      sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: v.toFixed(2) }, g);
    }
    for (let l = 4.0; l <= 4.401; l += 0.1) sv("text", { x: X(l), y: B + 16, "text-anchor": "middle", class: "stl-tk", text: l.toFixed(1) }, g);
    sv("text", { x: (L + R) / 2, y: B + 36, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, g);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "transmission T" }, g);
    if (st.bet != null) {
      const r = rng(st.seed * 7919 + st.ti * 31 + (st.mode === "wfm" ? 1 : 2));
      for (const [p, col, dx] of [[m.p, "var(--w-muted)", -1.2], [pl, "var(--w-red)", 1.2]]) {
        c.lam.forEach((l, i) => {
          if (l < x0 || l > x1) return;
          const Tm = model(l, p), O = m.o[i] * t, E = O * Tm;
          if (O <= 0) return;
          const s = Tm * Math.sqrt(1 / Math.max(E, 1) + 1 / O), v = Tm + s * gauss(r);
          const cy = Math.min(Math.max(Y(v), T - 6), B + 4);
          sv("line", { x1: X(l) + dx, x2: X(l) + dx, y1: Y(v - s), y2: Y(v + s), stroke: col, "stroke-width": 1, opacity: 0.55 }, g);
          sv("circle", { cx: X(l) + dx, cy, r: 2.2, fill: col }, g);
        });
      }
      for (const [p, col] of [[m.p, "var(--w-muted)"], [pl, "var(--w-red)"]]) {
        let d = "";
        for (let l = x0; l <= x1; l += 0.002) d += (d ? " L" : "M") + `${X(l).toFixed(1)} ${Y(model(l, p)).toFixed(1)}`;
        sv("path", { d, fill: "none", stroke: col, "stroke-width": 1.8 }, g);
      }
      // the width of the edge: ± one standard deviation of its smoothing
      const yw = Y(m.p[2] + m.p[4] * 0.5) - 26;
      sv("line", { x1: X(m.p[0] - m.p[1]), x2: X(m.p[0] + m.p[1]), y1: yw, y2: yw, stroke: "var(--w-blue)", "stroke-width": 3 }, g);
      sv("text", { x: X(m.p[0] + m.p[1]) + 6, y: yw + 4, class: "stl-t", fill: "var(--w-blue)", text: `width of the edge: ± ${m.p[1].toFixed(3)} Å` }, g);
    }
    // the gauges
    const sl = m.s1 * Math.sqrt(1 / tmin), se = Math.SQRT2 * sl / c.lam0, n = Math.abs(c.shift) / (Math.SQRT2 * sl);
    if (st.bet == null) {
      bet.innerHTML = `<b>First, your bet.</b> Around the edge, the natural pulse brings about <b>${Math.round(c.ratio)} times more neutrons</b> than WFM, but its pulse is long. Which mode will measure the shift of ${Math.abs(c.shift).toFixed(4)} Å better in the same time? <b>Click it.</b>`;
      gauges.innerHTML = "<div class='stl-cap'>The gauges appear once you have bet.</div>";
      say.innerHTML = ""; return;
    }
    bet.innerHTML = `Your bet: <b>${st.bet === "wfm" ? "WFM" : "the natural pulse"}</b>. Now try both modes and several counting times. How long must each count be to see the shift?`;
    const ok = n >= 3;
    gauges.innerHTML =
      `<div class="stl-gauge"><div class="c">neutrons counted in one bin of 0.01 Å, open beam</div><div class="n">${Math.round(m.o[Math.floor(m.o.length / 2)] * t).toLocaleString("en-US")}</div></div>` +
      `<div class="stl-gauge ${m.rate > c.rate_max ? "no" : ""}"><div class="c">neutrons per second on the whole detector</div><div class="n">${(m.rate / 1e6).toFixed(2)} <span class="u">million</span></div>${m.rate > c.rate_max ? `<div class="c">above what a Timepix3 counts without losses (a few million per second): the twin does not model these losses</div>` : ""}</div>` +
      `<div class="stl-gauge"><div class="c">width of the edge (σ of its smoothing)</div><div class="n">${m.p[1].toFixed(4)} <span class="u">Å</span></div></div>` +
      `<div class="stl-gauge"><div class="c">error of the position of one edge σ<sub>λ</sub></div><div class="n">${sl.toFixed(4)} <span class="u">Å</span></div></div>` +
      `<div class="stl-gauge"><div class="c">error of the strain σ<sub>ε</sub> = √2 σ<sub>λ</sub> / λ<sub>0</sub></div><div class="n">${(se * 1e4).toFixed(1)} <span class="u">× 10⁻⁴</span></div></div>` +
      `<div class="stl-gauge ${ok ? "ok" : "no"}"><div class="c">the shift of ${Math.abs(c.shift).toFixed(4)} Å, in errors of the difference</div><div class="n">${n.toFixed(1)} σ</div><div class="c">${ok ? "seen: 3 σ or more" : "not seen yet: below 3 σ"}</div></div>`;
    if (st.seen && st.seen.natural && st.seen.wfm) {
      const good = st.bet === "wfm";
      say.className = "stl-fb " + (good ? "ok" : "no");
      say.innerHTML = (good ? "Your bet was right: " : "Not quite: ") + `in the same time, the sharp edge of WFM fixes the position a little better than the natural pulse, with ${Math.round(c.ratio)} times fewer neutrons. Per neutron, WFM tells far more. And the natural pulse would flood the detector.`;
    }
  }
  bN.onclick = () => { if (st.bet == null) st.bet = "natural"; st.mode = "natural"; st.seen = Object.assign({}, st.seen, { natural: true }); save(); draw(); };
  bW.onclick = () => { if (st.bet == null) st.bet = "wfm"; st.mode = "wfm"; st.seen = Object.assign({}, st.seen, { wfm: true }); save(); draw(); };
  tr.oninput = () => { st.ti = +tr.value; draw(); };
  tr.onchange = save;
  again.onclick = () => { st.seed = (st.seed * 48271) % 2147483647; save(); draw(); };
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
