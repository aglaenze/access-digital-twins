// How a slice is rebuilt from its shadows (kit.reconstruction_tabs, module "the tomography" of the meteorite, part 3;
// her request of 2026-12-11: the filters were better explained in the ICON notebook 02, with more sophisticated
// visuals, in tabs). One widget per tab, ctx.mode:
//   "point":   the example of ICON 02 §1.2, live: one point; its shadow, the band it is sent back as, the sum angle
//              after angle (red +, blue −), and the value of the sum against the distance from the point (halo 1/r
//              without filter, zero with the ramp);
//   "fourier": why the ramp |k|: the shadows fill the plane of the spatial frequencies like the spokes of a wheel,
//              crowded at the center (1/|k| of the measurements per ring); the ramp gives every frequency one weight;
//   "filters": one shadow through no filter, the ramp, the ramp with a window: the negative dips, the noise.
// Everything is computed here (a few thousand points): nothing is asked of Python.
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const RED = [214, 69, 65], BLUE = [66, 133, 214];
function div(v) {               // diverging: blue (−1) · dark (0) · red (+1), on the dark panels
  const t = Math.max(-1, Math.min(1, v)), a = Math.abs(t), c = t >= 0 ? RED : BLUE, z = [18, 26, 36];
  return [z[0] + (c[0] - z[0]) * Math.sqrt(a), z[1] + (c[1] - z[1]) * Math.sqrt(a), z[2] + (c[2] - z[2]) * Math.sqrt(a)];
}
// the ramp filter written in real space (Ram-Lak, Kak & Slaney eq. 3.61; ICON 02 §6.1), bins of 1
function ramlak(n) { const h = new Float64Array(2 * n - 1); for (let k = -(n - 1); k < n; k++) h[k + n - 1] = k === 0 ? 0.25 : (k % 2 ? -1 / (Math.PI * k) ** 2 : 0); return h; }
function conv(p, h) {           // p filtered by the kernel h (length 2n−1), same length as p
  const n = p.length, q = new Float64Array(n);
  for (let i = 0; i < n; i++) { let s = 0; for (let j = 0; j < n; j++) if (p[j]) s += p[j] * h[i - j + n - 1]; q[i] = s; }
  return q;
}
// a small plot on a canvas: series [{y, color, fill}], x from 0 to n−1, y range [lo, hi]
function plot(cv, series, lo, hi, opt = {}) {
  cv.style.height = `${opt.h || 150}px`;
  const W = cv.width = Math.round((cv.clientWidth || 300) * 2), H = cv.height = (opt.h || 150) * 2, g = cv.getContext("2d");
  g.clearRect(0, 0, W, H);
  const n = series[0].y.length, X = (i) => 12 + (W - 24) * i / (n - 1), Y = (v) => H - 16 - (H - 32) * (v - lo) / (hi - lo);
  g.strokeStyle = "rgba(255,255,255,.25)"; g.lineWidth = 1; g.beginPath(); g.moveTo(8, Y(0)); g.lineTo(W - 8, Y(0)); g.stroke();
  for (const s of series) {
    if (s.fill) {
      for (const sign of [1, -1]) {
        g.fillStyle = `rgba(${(sign > 0 ? RED : BLUE).join(",")},.45)`; g.beginPath(); g.moveTo(X(0), Y(0));
        for (let i = 0; i < n; i++) g.lineTo(X(i), Y(sign > 0 ? Math.max(0, s.y[i]) : Math.min(0, s.y[i])));
        g.lineTo(X(n - 1), Y(0)); g.fill();
      }
    }
    g.strokeStyle = s.color; g.lineWidth = s.w || 3; if (s.dash) g.setLineDash([10, 8]); else g.setLineDash([]);
    g.beginPath(); for (let i = 0; i < n; i++) { const v = Math.max(lo, Math.min(hi, s.y[i])); i ? g.lineTo(X(i), Y(v)) : g.moveTo(X(i), Y(v)); } g.stroke();
  }
  g.setLineDash([]);
  if (opt.labels) { g.fillStyle = "#8EA3B5"; g.font = "22px system-ui"; for (const [i, t, a] of opt.labels) { g.textAlign = a || "center"; g.fillText(t, X(i), H - 0); } }
}
function image(cv, N, f) {      // an N×N picture, f(i, j) -> [r, g, b]
  cv.width = N; cv.height = N;
  const g = cv.getContext("2d"), im = g.createImageData(N, N);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const [r, gg, b] = f(i, j), k = 4 * (j * N + i); im.data[k] = r; im.data[k + 1] = gg; im.data[k + 2] = b; im.data[k + 3] = 255; }
  g.putImageData(im, 0, 0);
}
function seg(parent, label, opts, value, on) {    // a row of buttons, one chosen
  const row = el("div", { class: "fx-seg" }, parent);
  el("span", { class: "fx-lab", text: label }, row);
  const bs = opts.map(([v, t]) => { const b = el("button", { class: "bp-seg", text: t }, row); b.onclick = () => { set(v); on(v); }; return [v, b]; });
  const set = (v) => bs.forEach(([x, b]) => b.classList.toggle("on", x === v));
  set(value);
  return { set };
}

// ------------------------------------------------------------------------------------------------- 1. one point
function point(root) {
  const N = 121, M = 121, C = (N - 1) / 2, sig = 1.6;       // the picture and the detector: 121 bins, the point σ = 1.6 bin
  let K = 16, filt = "none", j = 0, timer = null;
  const p = new Float64Array(M); for (let i = 0; i < M; i++) p[i] = Math.exp(-((i - C) ** 2) / (2 * sig * sig));
  const q = { none: p, ramp: conv(p, ramlak(M)) };
  let acc = new Float64Array(N * N);
  const ctl = el("div", { class: "fx-ctl" }, root);
  seg(ctl, "Filter", [["none", "none"], ["ramp", "ramp"]], filt, (v) => { filt = v; reset(); });
  seg(ctl, "Angles over 180°", [[4, "4"], [8, "8"], [16, "16"], [32, "32"], [90, "90"]], K, (v) => { K = v; reset(); });
  const play = el("div", { class: "fx-seg" }, ctl);
  el("span", { class: "fx-lab", text: "Shadows sent back" }, play);
  const bStep = el("button", { class: "bp-seg", text: "+1" }, play), bPlay = el("button", { class: "bp-seg", text: "▶ all" }, play), bRe = el("button", { class: "bp-seg", text: "↺" }, play);
  const count = el("span", { class: "fx-count" }, play);
  const grid = el("div", { class: "fx-grid4" }, root);
  const pan = (t, n) => { const d = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: `${n} · ${t}` }, d); return d; };
  const p1 = pan("The shadow of the point", 1), p2 = pan("Sent back along the beam", 2), p3 = pan("The sum so far", 3), p4 = pan("The sum against the distance", 4);
  const cvP = el("canvas", { class: "fx-plot" }, p1); el("div", { class: "st-note", text: "Measured on the camera: a peak where the point is, at any angle. The filter (if any) is applied here." }, p1);
  const w2 = el("div", { class: "fx-sq" }, p2), cvB = el("canvas", {}, w2); const ang = el("div", { class: "fx-ang" }, w2);
  el("div", { class: "st-note", text: "The shadow does not say how deep the point is: its value is copied along the whole path of the neutrons." }, p2);
  const w3 = el("div", { class: "fx-sq" }, p3), cvS = el("canvas", {}, w3);
  el("div", { class: "st-note", text: "Red: positive, blue: negative, dark: zero. The bands all cross at the point." }, p3);
  const cvR = el("canvas", { class: "fx-plot" }, p4); el("div", { class: "st-note", text: "Average of the sum on a circle of radius r around the point. Dashed: 1/r." }, p4);
  const txt = el("div", { class: "fx-txt" }, root);

  function band(a) {             // the shadow at angle a sent back: value at pixel (i, j) = q(x cos a + z sin a)
    const s = q[filt], c = Math.cos(a), sn = Math.sin(a), out = new Float64Array(N * N);
    for (let jj = 0; jj < N; jj++) for (let i = 0; i < N; i++) {
      const u = (i - C) * c + (C - jj) * sn + C, k = Math.floor(u), f = u - k;
      out[jj * N + i] = k >= 0 && k < M - 1 ? s[k] * (1 - f) + s[k + 1] * f : 0;
    }
    return out;
  }
  function draw() {
    const s = q[filt], top = Math.max(...s);
    plot(cvP, [{ y: Array.from(s), color: "#F2C230", fill: true }], -0.45 * top, 1.1 * top, { h: 200 });
    const a = Math.PI * Math.max(0, j - 1) / K, b = j ? band(a) : new Float64Array(N * N);
    image(cvB, N, (i, jj) => div(b[jj * N + i] / top));
    ang.textContent = j ? `θ = ${(180 * (j - 1) / K).toFixed(0)}°` : "";
    const mx = Math.max(1e-9, ...acc.map(Math.abs));
    image(cvS, N, (i, jj) => div(acc[jj * N + i] / mx));
    // radial average of the sum, r from 0 to 50 bins, scaled by the value at the point
    const R = 50, ring = new Float64Array(R + 1), cnt = new Float64Array(R + 1);
    for (let jj = 0; jj < N; jj++) for (let i = 0; i < N; i++) { const r = Math.round(Math.hypot(i - C, jj - C)); if (r <= R) { ring[r] += acc[jj * N + i]; cnt[r]++; } }
    for (let r = 0; r <= R; r++) ring[r] /= Math.max(1, cnt[r]);
    const v0 = Math.max(1e-9, Math.abs(ring[0]));
    const y = Array.from(ring, (v) => v / v0), ref = Array.from(ring, (_, r) => (r < 3 ? NaN : (filt === "none" && j ? 2.0 / r : NaN)));
    plot(cvR, [{ y, color: "#F2C230" }].concat(filt === "none" && j ? [{ y: ref.map((v) => (isNaN(v) ? 9 : v)), color: "#8EA3B5", dash: true, w: 2 }] : []), -0.15, 0.6, { h: 200, labels: [[0, "r = 0", "left"], [R, `${R} px`, "right"]] });
    count.innerHTML = `<b>${j}</b> of ${K}`;
    const halo = y.slice(15, 45).reduce((s1, v) => s1 + v, 0) / 30;
    txt.innerHTML = j === 0 ? "Press <b>+1</b> to send back the first shadow, or <b>▶ all</b>." :
      j < Math.min(4, K) ? `${j === 1 ? "One shadow: a band across the whole slice. The point is somewhere on it." : "The bands cross at the point: there they add up, elsewhere each band lights its own line."}` :
      filt === "none" ? `Without a filter every value is positive, and positive values never add up to zero: around the point stays a <b>halo</b>, ${(100 * halo).toFixed(0)} % of the peak on average between 15 and 45 px, falling as 1/r (panel 4). That is the blur of the plain back-projection.` :
      `With the ramp, each band is a red line between two blue ones. At the point the red lines add up; elsewhere, the red of the few bands that pass and the blue of the many others cancel: the halo is gone (${Math.abs(100 * halo).toFixed(1)} % between 15 and 45 px)${K < 16 ? ", except along the few directions measured: with so few angles, the lines show (streaks)" : ""}. The negative values are steps of the calculation, not negative neutrons: they vanish in the sum.`;
  }
  function step() { if (j >= K) return false; j++; const b = band(Math.PI * (j - 1) / K); for (let k = 0; k < acc.length; k++) acc[k] += b[k]; draw(); return true; }
  function reset() { if (timer) { clearInterval(timer); timer = null; } j = 0; acc = new Float64Array(N * N); draw(); }
  bStep.onclick = () => { if (timer) { clearInterval(timer); timer = null; } step(); };
  bPlay.onclick = () => { if (timer) return; timer = setInterval(() => { if (!step()) { clearInterval(timer); timer = null; } }, Math.max(25, 1500 / K)); };
  bRe.onclick = reset;
  reset();
  return draw;
}

// ------------------------------------------------------------------------------------------------- 2. the frequencies
function fourier(root) {
  let K = 12, filt = "none";
  const ctl = el("div", { class: "fx-ctl" }, root);
  seg(ctl, "Shadows (angles)", [[6, "6"], [12, "12"], [24, "24"], [48, "48"]], K, (v) => { K = v; draw(); });
  seg(ctl, "Weight of each measurement", [["none", "the same (no filter)"], ["ramp", "× |k| (ramp)"]], filt, (v) => { filt = v; draw(); });
  const grid = el("div", { class: "fx-grid2" }, root);
  const a = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: "1 · What the shadows measure: the plane of the spatial frequencies" }, a);
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg"); svg.setAttribute("viewBox", "-110 -110 220 220"); svg.setAttribute("class", "fx-wheel"); a.appendChild(svg);
  el("div", { class: "st-note", html: "Each shadow gives one line through the center (the central-slice theorem): its fine details far out, its slow changes near the center. Dots: the measurements, as many on every line." }, a);
  const b = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: "2 · The weight each frequency gets in the sum" }, b);
  const cv = el("canvas", { class: "fx-plot" }, b);
  el("div", { class: "st-note", html: "<span style='color:#8EA3B5'>gray</span>: measurements per ring of the plane, ∝ 1/|k|; <span style='color:#4FD1C5'>teal</span>: the filter; <span style='color:#F2C230'>yellow</span>: what the slice gets, their product." }, b);
  const txt = el("div", { class: "fx-txt" }, root);
  function draw() {
    svg.innerHTML = "";
    const mk = (t, at) => { const e = document.createElementNS(NS, t); for (const [k, v] of Object.entries(at)) e.setAttribute(k, v); svg.appendChild(e); return e; };
    for (const r of [25, 50, 75, 100]) mk("circle", { cx: 0, cy: 0, r, fill: "none", stroke: "rgba(255,255,255,.12)" });
    for (let k = 0; k < K; k++) {
      const t = Math.PI * k / K, c = Math.cos(t), s = Math.sin(t);
      mk("line", { x1: -100 * c, y1: -100 * s, x2: 100 * c, y2: 100 * s, stroke: "rgba(242,194,48,.35)", "stroke-width": 0.8 });
      for (let m = -10; m <= 10; m++) if (m) {
        const w = filt === "ramp" ? Math.abs(m) / 10 : 0.45;
        mk("circle", { cx: 10 * m * c, cy: 10 * m * s, r: 1.2 + 2.6 * w, fill: filt === "ramp" ? "#F2C230" : "#4FD1C5", opacity: 0.85 });
      }
    }
    mk("circle", { cx: 0, cy: 0, r: 3, fill: "#E6FFFB" });
    const lab = (x, y, t, a) => { const e = mk("text", { x, y, "text-anchor": a, fill: "#AFC0CF", "font-size": 8, stroke: "#0B1118", "stroke-width": 2.5, "paint-order": "stroke" }); e.textContent = t; };
    lab(0, 16, "center: slow changes", "middle");
    lab(108, 107, "far out: fine details", "end");
    const n = 100, ks = Array.from({ length: n }, (_, i) => (i + 1) / n);
    const dens = ks.map((k) => 0.06 / k), filtr = ks.map((k) => (filt === "ramp" ? k : 1)), prod = ks.map((k, i) => dens[i] * filtr[i] / (filt === "ramp" ? 0.06 : 1));
    plot(cv, [{ y: dens.map((v) => Math.min(v, 1.6)), color: "rgba(142,163,181,.55)", w: 9 }, { y: filtr, color: "#4FD1C5", w: 2, dash: true }, { y: prod.map((v) => Math.min(v, 1.6)), color: "#F2C230" }], 0, 1.65, { h: 260, labels: [[0, "|k| small: slow changes", "left"], [n - 1, "fine details", "right"]] });
    txt.innerHTML = filt === "none" ?
      `All the lines pass through the center: near it the measurements are crowded, far out they spread apart. Adding the shadows with one weight gives each frequency the weight of its crowd, <b>1/|k|</b>: the slow changes count far too much, the fine details too little. That is the halo of tab 1. More angles (${K}) fill the gaps between the lines far out, but the center stays as crowded.` :
      `The ramp multiplies each measurement by |k|, its distance to the center: 1/|k| × |k| = 1, <b>every frequency gets the same weight</b>, the slice is sharp. The price: the fine details are mostly noise, and the ramp raises them most (tab 3).`;
  }
  draw();
  return draw;
}

// ------------------------------------------------------------------------------------------------- 3. the filters
function filters(root) {
  const n = 160, C = n / 2;
  let filt = "ramp";
  // a shadow like those of the piece (made up): the chord of a slab of rock, two small grains, counting noise
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-12)) * Math.cos(2 * Math.PI * rnd());
  const clean = new Float64Array(n), noisy = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const x = (i - C) / 60;
    clean[i] = (Math.abs(x) < 1 ? 0.6 * Math.sqrt(1 - x * x) : 0) + 0.25 * Math.exp(-((i - 98) ** 2) / 4) + 0.18 * Math.exp(-((i - 60) ** 2) / 3);
    noisy[i] = clean[i] + 0.012 * gauss();
  }
  const h = ramlak(n);
  // the window: the ramp rolled off at the finest scale (Hann), as a kernel: the ramp kernel smoothed by [1/4, 1/2, 1/4]
  const hw = new Float64Array(h.length); for (let k = 0; k < h.length; k++) hw[k] = 0.5 * h[k] + 0.25 * ((h[k - 1] || 0) + (h[k + 1] || 0));
  const out = { none: noisy, ramp: conv(noisy, h), window: conv(noisy, hw) };
  const outClean = { none: clean, ramp: conv(clean, h), window: conv(clean, hw) };
  const ctl = el("div", { class: "fx-ctl" }, root);
  seg(ctl, "Filter", [["none", "none"], ["ramp", "ramp"], ["window", "ramp + window"]], filt, (v) => { filt = v; draw(); });
  const grid = el("div", { class: "fx-grid2" }, root);
  const a = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: "1 · One shadow (made up: a slab of rock, two grains)" }, a);
  const cvA = el("canvas", { class: "fx-plot" }, a);
  el("div", { class: "st-note", text: "What the camera gives at one angle: a wide hump (the rock), two narrow bumps (the grains), and the noise of the counting." }, a);
  const b = el("div", { class: "bp-p" }, grid); const hb = el("div", { class: "bp-h" }, b);
  const cvB = el("canvas", { class: "fx-plot" }, b);
  el("div", { class: "st-note", text: "What is sent back across the slice. Red: positive, blue: negative." }, b);
  const txt = el("div", { class: "fx-txt" }, root);
  function draw() {
    plot(cvA, [{ y: Array.from(noisy), color: "#F2C230" }], -0.1, 0.95, { h: 170 });
    hb.textContent = `2 · After the filter: ${filt === "none" ? "none" : filt === "ramp" ? "the ramp" : "the ramp + window"}`;
    const y = out[filt], m = Math.max(...Array.from(outClean[filt], Math.abs)) * 1.15;
    plot(cvB, [{ y: Array.from(y), color: "#E6FFFB", fill: true, w: 2 }], -m, m, { h: 170 });
    // the noise: the spread of (noisy − clean) after the filter, compared with the height of the bump of the grain
    let s = 0; for (let i = 0; i < n; i++) s += (y[i] - outClean[filt][i]) ** 2;
    const noise = Math.sqrt(s / n), bump = Math.abs(outClean[filt][98]) || 1e-9;
    txt.innerHTML = filt === "none" ?
      "Without a filter the shadow is sent back as it is: positive everywhere, hence the halo (tab 1). Its noise is small compared with the bumps." :
      filt === "ramp" ?
      `The ramp keeps what changes fast and removes what changes slowly: the wide hump of the rock is nearly flattened, each edge and each grain gets a <b>negative dip on each side</b>, the ones that cancel the halo. But the noise changes fastest of all: it is raised most (here <b>${(100 * noise / bump).toFixed(0)} %</b> of the bump of the grain).` :
      `The window rolls the ramp off at the finest scale, where there is mostly noise: the noise falls to <b>${(100 * noise / bump).toFixed(0)} %</b> of the bump of the grain, and the bump gets a little wider: a little sharpness for a lot less noise. In the lab (tab 4), compare the slices with each filter.`;
  }
  draw();
  return draw;
}

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp", "fx");
  const draw = ({ point, fourier, filters })[c.mode](root);
  // a tab not shown has no width: the plots are drawn again when it appears or changes size
  let w0 = 0;
  const ro = new ResizeObserver(() => { const wd = root.clientWidth; if (wd && Math.abs(wd - w0) > 4) { w0 = wd; draw(); } });
  ro.observe(root);
  return () => ro.disconnect();
}
export default { render };
