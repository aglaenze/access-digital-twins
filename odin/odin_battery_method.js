// The method bench of the battery modules (experiments/battery_operando, module 5, kit.method_bench).
//   A · beam hardening: the spectrum of ODIN's beam (natural mode, what the camera sees) before the cell and after a
//       thickness of cell the student chooses; Δμ for x = 1 with that beam; then the two conversions of the student's
//       Δμ at the end of the lithiation, against the charge of the cycler (the student picks the one to trust);
//   B · the band along the layers: its half-width a; the noise of a profile falls as 1/√N, the chord 2√(R² − a²) of
//       the disk shortens away from its center: a bias if L = 16 mm is used everywhere; the student picks a.
// Model "state": L (mm of cell), pickA ("lin"/"hard"), a (mm), pickB (a chosen).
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
  const c = model.get("ctx"), sp = c.spec, S = c.S;
  const st = Object.assign({ L: 0, pickA: null, a: 0.5, pickB: null }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The method bench · the two biases of the conversion, and the error of x" }, root);
  const grid = el("div", { class: "stl-two" }, root);
  // the casing (Al, PTFE): what the stored spectrum behind 16 mm has beyond the graphite (per wavelength)
  const cas = sp.lam.map((_, i) => sp.behind[i] / Math.max(1e-12, sp.open[i] * Math.exp(-1.6 * sp.S0[i])));
  const behind = (Lmm) => sp.lam.map((_, i) => sp.open[i] * Math.exp(-sp.S0[i] * Lmm / 10) * (Lmm > 0 ? cas[i] : 1));
  const dmu1 = (w) => { let a = 0, b = 0; w.forEach((v, i) => { a += v * Math.exp(-c.chord * sp.dS[i]); b += v; }); return -Math.log(a / b) / c.chord; };
  const lin = c.dmu.lin;
  const has = S && S.t && S.t.length;
  const k30 = has ? S.t.reduce((b, t, i) => Math.abs(t - 30) < Math.abs(S.t[b] - 30) ? i : b, 0) : 0;
  const d30 = has ? S.dmu[k30] : null;

  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The beam behind the cell" }, pA);
  const todoA = el("div", { class: "stl-todo" }, pA);
  const rL = el("div", { class: "stl-row" }, pA); el("span", { class: "stl-l", text: "cell crossed" }, rL);
  const sL = el("input", { type: "range", min: "0", max: "32", step: "1", value: String(st.L), class: "stl-range" }, rL);
  const vL = el("b", { class: "stl-v" }, rL);
  const gA = sv("svg", { viewBox: "0 0 470 260", class: "stl-svg" }, pA);
  const rdA = el("div", { class: "stl-read" }, pA);
  const rowP = el("div", { class: "stl-row" }, pA);
  const bLin = el("button", { class: "stl-seg" }, rowP), bHard = el("button", { class: "stl-seg" }, rowP);
  const fbA = el("div", { class: "stl-fb" }, pA);

  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · How wide a band along the layers?" }, pB);
  const todoB = el("div", { class: "stl-todo" }, pB);
  const rA = el("div", { class: "stl-row" }, pB); el("span", { class: "stl-l", text: "half-width a" }, rA);
  const sA = el("input", { type: "range", min: "0.25", max: "7.5", step: "0.05", value: String(st.a), class: "stl-range" }, rA);
  const vA = el("b", { class: "stl-v" }, rA);
  const gD = sv("svg", { viewBox: "0 0 470 130", class: "stl-svg" }, pB);
  const gB = sv("svg", { viewBox: "0 0 470 260", class: "stl-svg" }, pB);
  const bKeep = el("button", { class: "stl-go", text: "Keep this band" }, pB);
  const fbB = el("div", { class: "stl-fb" }, pB);

  const xNow = (has ? interp(d30, c.dmu.hard, c.dmu.x) : c.x_lith);
  const meanChord = (a) => { let s = 0; const N = 200; for (let i = 0; i < N; i++) { const u = (i + 0.5) * a / N; s += 2 * Math.sqrt(Math.max(0, c.R * c.R - u * u)); } return s / N; };
  const slope = (interp(xNow + 0.05, c.dmu.x, c.dmu.hard) - interp(xNow - 0.05, c.dmu.x, c.dmu.hard)) / 0.1;   // Δμ per x near the student's x
  const nRows = 0.34 / c.pix;                         // rows of the electrode averaged (0.03 to 0.37 mm)
  const noiseX = (a) => c.sig_pix * Math.sqrt(120 / c.t_img) / Math.sqrt(2 * a / c.pix * nRows) / slope;
  const biasX = (a) => xNow * (1 - meanChord(a) / (10 * c.chord));
  const tot = (a) => Math.hypot(noiseX(a), biasX(a));
  let best = 0.25; for (let a = 0.25; a <= 7.5; a += 0.05) if (tot(a) < tot(best)) best = a;

  function drawA() {
    gA.innerHTML = "";
    const o = { L: 56, R: 455, T: 14, B: 214, x0: 0.5, x1: 9, y0: 0, y1: 1.1, xt: [1, 2, 3, 4, 5, 6, 7, 8, 9], yt: [0, 0.5, 1], xl: "wavelength λ (Å)", yl: "neutrons (each curve scaled to 1)", fy: (v) => v.toFixed(1) };
    const { X, Y } = frame(gA, o);
    const w = behind(st.L), m = Math.max(...w);
    const path = (arr, mm) => { let d = ""; sp.lam.forEach((l, i) => { if (l >= o.x0 && l <= o.x1) d += (d ? " L" : "M") + `${X(l).toFixed(1)} ${Y(arr[i] / mm).toFixed(1)}`; }); return d; };
    sv("path", { d: path(sp.open, Math.max(...sp.open)), fill: "none", stroke: "var(--w-muted)", "stroke-width": 2 }, gA);
    sv("path", { d: path(w, m), fill: "none", stroke: "var(--w-red)", "stroke-width": 2.2 }, gA);
    const mean = (arr) => { let a = 0, b = 0; arr.forEach((v, i) => { a += v * sp.lam[i]; b += v; }); return a / b; };
    sv("text", { x: o.R, y: o.T + 12, "text-anchor": "end", class: "stl-t", text: `gray: the open beam, mean λ = ${mean(sp.open).toFixed(2)} Å` }, gA);
    sv("text", { x: o.R, y: o.T + 26, "text-anchor": "end", class: "stl-t", style: "fill:var(--w-red)", text: `red: behind ${st.L} mm of cell, mean λ = ${mean(w).toFixed(2)} Å` }, gA);
    vL.textContent = `${st.L} mm`;
    const dm = dmu1(w);
    rdA.innerHTML = `Δμ for x = 1 with this beam: <b>${dm.toFixed(3)} cm⁻¹</b> (the open-beam conversion, Δμ proportional to x: ${lin.toFixed(3)} cm⁻¹).`;
    const xl = has ? d30 / lin : null, xh = has ? xNow : null;
    bLin.textContent = "the open-beam spectrum";
    bHard.textContent = "the spectrum behind the cell";
    const ready = st.L >= 16;
    bLin.disabled = bHard.disabled = !ready || !has;
    bLin.classList.toggle("on", st.pickA === "lin"); bHard.classList.toggle("on", st.pickA === "hard");
    todoA.innerHTML = !ready ? "<b>Move the slider</b> up to the 16 mm the beam crosses in the cell, and beyond: watch the slow neutrons go."
      : (has ? `Your Δμ at ${S.t[k30]} h is ${d30.toFixed(3)} cm⁻¹; the cycler passed x = t / 35 h. <b>Which spectrum should convert Δμ into x?</b> (Q2 below: you compute both.)` : "No film yet: module 2.");
    if (st.pickA) {
      const ok = st.pickA === "hard";
      fbA.className = "stl-fb " + (ok ? "ok" : "no");
      fbA.innerHTML = ok ? `The beam that crosses the electrode has already lost its slow neutrons, the ones lithium absorbs most (absorption ∝ λ): Δμ per x is smaller than with the open beam, ${dmu1(behind(16)).toFixed(2)} against ${lin.toFixed(2)} cm⁻¹ for x = 1. With the open beam, x would come out too low: Q2 below.`
        : `Move the slider of the cell crossed from 0 to 16 mm and watch the spectrum. The open beam is not what crosses the electrode: the slow neutrons are gone after a few mm of cell.`;
    }
  }
  function drawB() {
    vA.textContent = `${st.a.toFixed(2)} mm`;
    gD.innerHTML = "";                                   // the disk seen from above, the band, the beam
    const cx = 110, cy = 65, r = 52, k = r / c.R;
    sv("circle", { cx, cy, r, fill: "var(--w-field)", stroke: "var(--w-line2)" }, gD);
    sv("rect", { x: cx - r - 4, y: cy - st.a * k, width: 2 * r + 8, height: 2 * st.a * k, fill: "var(--w-acc)", opacity: 0.3 }, gD);
    sv("line", { x1: cx - r - 30, x2: cx + r + 30, y1: cy, y2: cy, stroke: "var(--w-beam)", "stroke-width": 2 }, gD);
    sv("line", { x1: cx - r - 30, x2: cx + r + 30, y1: cy - st.a * k, y2: cy - st.a * k, stroke: "var(--w-beam)", "stroke-width": 1, "stroke-dasharray": "3 2" }, gD);
    sv("text", { x: cx + r + 36, y: cy + 14, class: "stl-t", text: `through the center: 2R = ${(2 * c.R).toFixed(0)} mm` }, gD);
    sv("text", { x: cx + r + 36, y: cy - st.a * k - 6, class: "stl-t", text: "at a: L(a) = 2√(R² − a²)" }, gD);
    sv("text", { x: cx, y: 126, "text-anchor": "middle", class: "stl-tk", text: "the disk seen from above, beam from the left" }, gD);
    gB.innerHTML = "";
    const o = { L: 56, R: 455, T: 14, B: 214, x0: 0, x1: 7.5, y0: 0, y1: 0.03, xt: [0, 1, 2, 3, 4, 5, 6, 7], yt: [0, 0.01, 0.02, 0.03], xl: "half-width of the band a (mm)", yl: "error of the mean x", fy: (v) => v.toFixed(2) };
    const { X, Y } = frame(gB, o);
    [[noiseX, "var(--w-blue)", "noise σ/√N"], [(a) => Math.abs(biasX(a)), "var(--w-orange)", "bias of the chord"], [tot, "var(--w-red)", "both, √(σ² + b²)"]].forEach(([f, col, lab], j) => {
      let d = "", up = true; for (let a = 0.25; a <= 7.5; a += 0.05) { const v = f(a); if (v > o.y1) { up = true; continue; } d += (up ? " M" : " L") + `${X(a).toFixed(1)} ${Y(v).toFixed(1)}`; up = false; }
      sv("path", { d, fill: "none", stroke: col, "stroke-width": j === 2 ? 2.4 : 1.6 }, gB);
      sv("text", { x: o.R, y: o.T + 12 + 14 * j, "text-anchor": "end", class: "stl-t", style: "fill:" + col, text: lab }, gB);
    });
    sv("line", { x1: X(st.a), x2: X(st.a), y1: o.T, y2: o.B, stroke: "var(--w-hl)", "stroke-width": 1.5 }, gB);
    todoB.innerHTML = st.pickB == null ? "Average more pixels along the layers and the noise falls; but away from the center the beam crosses less than 16 mm of the disk. <b>Move a</b> and keep the band you would use." : `You kept a = ${st.pickB.toFixed(2)} mm.`;
    if (st.pickB != null) {
      const ok = tot(st.pickB) <= 1.15 * tot(best);
      fbB.className = "stl-fb " + (ok ? "ok" : "no");
      fbB.innerHTML = `At a = ${st.pickB.toFixed(2)} mm: noise ${noiseX(st.pickB).toFixed(4)}, bias ${biasX(st.pickB).toFixed(4)}, error of x <b>${tot(st.pickB).toFixed(4)}</b>. ` +
        (ok ? "Near the best band." : `The smallest error is ${tot(best).toFixed(4)}, at a ≈ ${best.toFixed(1)} mm.`) + ` The pages used a = 2.75 mm, where the chord dominates (Q5 below): dividing each column by its own chord 2√(R² − a²) removes that bias, and then a wide band only gains.`;
    }
  }
  sL.oninput = () => { st.L = +sL.value; drawA(); };
  sL.onchange = save;
  sA.oninput = () => { st.a = +sA.value; drawB(); };
  sA.onchange = save;
  bLin.onclick = () => { st.pickA = "lin"; save(); drawA(); };
  bHard.onclick = () => { st.pickA = "hard"; save(); drawA(); };
  bKeep.onclick = () => { st.pickB = st.a; save(); drawB(); };
  drawA(); drawB();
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
