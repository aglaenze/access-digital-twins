// How a slice is rebuilt from its shadows (kit.reconstruction_tabs, module "the tomography" of the meteorite, part 3;
// her request of 2026-12-11: the filters were better explained in the ICON notebook 02, with more sophisticated
// visuals, in tabs). One widget per tab, ctx.mode:
//   "point":   the example of ICON 02 §1.2, live: one point; its shadow, the band it is sent back as, the sum angle
//              after angle (red +, blue −), and the value of the sum against the distance from the point (halo 1/r
//              without filter, zero with the ramp);
//   "halo" (or "fourier", its former name): why a filter: a probe dragged around a point reads the bands that cross
//              it (1/r without filter, 0 with the ramp);
//   "filters": a test slice rebuilt with each filter, its grain and the noise of its rock measured; and the ring an
//              open beam with one bad pixel draws.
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

// ------------------------------------------------------------------------------------------------- 2. why a halo
// Her remark of 2026-12-11 (the frequencies were incomprehensible): the halo shown and measured in the slice itself.
// One point in the middle; the bands of its shadows sent back. A probe (a small circle) is dragged anywhere: the
// bands that cross it are lit, and the probe reads what they bring there. Without a filter every band brings a
// positive value, and the bands crowd near the point: the probe reads more the closer it is (about 1/r) and never 0.
// With the ramp each band is a positive line between two negative ones: near the point but off it, the probe gets the
// positive center of a few bands and the negative sides of the others, and reads 0.
function halo(root) {
  const S = 100, R0 = 2.2;                 // the slice: −50 to 50 units; the point σ = 2.2; bands as wide
  let K = 24, filt = "none", P = { x: 18, y: -10 };
  const q = (d) => {                        // the profile of one band at a distance d from its center line
    const g = Math.exp(-d * d / (2 * R0 * R0));
    if (filt === "none") return g;
    // the ramp-filtered Gaussian, written in real space (positive center, negative sides; integral 0)
    const u = d / R0; return (1 - u * u) * Math.exp(-u * u / 2) * 0.9 + 0.1 * g - 0.1 * Math.exp(-d * d / (2 * (3 * R0) ** 2)) / 3;
  };
  const read = (x, y) => { let s = 0; for (let k = 0; k < K; k++) { const t = Math.PI * k / K; s += q(Math.abs(x * Math.sin(t) - y * Math.cos(t))); } return s / K; };
  const ctl = el("div", { class: "fx-ctl" }, root);
  seg(ctl, "Filter", [["none", "none"], ["ramp", "ramp"]], filt, (v) => { filt = v; draw(); });
  seg(ctl, "Shadows (angles)", [[6, "6"], [12, "12"], [24, "24"], [90, "90"]], K, (v) => { K = v; draw(); });
  const grid = el("div", { class: "fx-grid2" }, root);
  const a = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: "1 · The point, its bands, and your probe" }, a);
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "-50 -50 100 100"); svg.setAttribute("class", "fx-wheel fx-probe"); a.appendChild(svg);
  el("div", { class: "st-note", html: "The point is in the middle. Each band is one shadow sent back (<b style='color:#D64541'>red</b>: positive, <b style='color:#4285D6'>blue</b>: negative). <b>Drag the yellow probe</b>: the bands that cross it are lit." }, a);
  const b = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: "2 · What the probe reads, against its distance to the point" }, b);
  const cv = el("canvas", { class: "fx-plot" }, b);
  const rd = el("div", { class: "fx-read" }, b);
  el("div", { class: "st-note", html: "Yellow curve: the reading of a probe at distance r from the point, in % of the point itself (top of the frame: 100 %; gray line: 0). Dot: your probe. Dashed: 1/r." }, b);
  const txt = el("div", { class: "fx-txt" }, root);
  const mk = (t, at, par = svg) => { const e = document.createElementNS("http://www.w3.org/2000/svg", t); for (const [k, v] of Object.entries(at)) e.setAttribute(k, v); par.appendChild(e); return e; };
  function draw() {
    svg.innerHTML = "";
    mk("rect", { x: -50, y: -50, width: 100, height: 100, fill: "#0B1219" });
    const lit = [];
    for (let k = 0; k < K; k++) {
      const t = Math.PI * k / K, c = Math.cos(t), s = Math.sin(t);
      const d = Math.abs(P.x * s - P.y * c), on = d < 3.2 * R0;
      lit.push(on);
      const g = mk("g", { transform: `rotate(${(180 * t / Math.PI).toFixed(2)})`, opacity: on ? 0.95 : 0.28 });
      if (filt === "ramp") { mk("rect", { x: -80, y: -2.6 * R0, width: 160, height: 1.6 * R0, fill: "#4285D6" }, g); mk("rect", { x: -80, y: R0, width: 160, height: 1.6 * R0, fill: "#4285D6" }, g); }
      mk("rect", { x: -80, y: -R0, width: 160, height: 2 * R0, fill: "#D64541" }, g);
    }
    mk("circle", { cx: 0, cy: 0, r: 2, fill: "#fff" });
    mk("circle", { cx: P.x, cy: P.y, r: 4, fill: "none", stroke: "#F2C230", "stroke-width": 1.4 });
    mk("line", { x1: 0, y1: 0, x2: P.x, y2: P.y, stroke: "#F2C230", "stroke-dasharray": "2 2", "stroke-width": 0.6 });
    // the curve: reading against r, averaged over the directions
    const v0 = read(0, 0), n = 48, rs = Array.from({ length: n }, (_, i) => 1 + i), dirs = 16;
    const y = rs.map((r) => { let s = 0; for (let j = 0; j < dirs; j++) { const t = (j + 0.37) * Math.PI / dirs; s += read(r * Math.cos(t), r * Math.sin(t)); } return 100 * s / dirs / v0; });
    const inv = rs.map((r) => (filt === "none" && r > 3 ? 100 * 2 * R0 * 1.25 / (Math.PI * r) : NaN));
    plot(cv, [{ y, color: "#F2C230" }].concat(filt === "none" ? [{ y: inv.map((v) => (isNaN(v) ? 1e3 : v)), color: "#8EA3B5", dash: true, w: 2 }] : []), -25, 105, { h: 230, labels: [[0, "r = 1", "left"], [n - 1, "r = 48", "right"]] });
    const r = Math.hypot(P.x, P.y), my = 100 * read(P.x, P.y) / v0;
    const g = cv.getContext("2d"), W = cv.width, H = cv.height, X = (i) => 12 + (W - 24) * i / (n - 1), Y = (v) => H - 16 - (H - 32) * (v + 25) / 130;
    const ix = Math.max(0, Math.min(n - 1, r - 1));
    g.fillStyle = "#F2C230"; g.beginPath(); g.arc(X(ix), Y(Math.max(-25, Math.min(105, my))), 9, 0, 7); g.fill();
    const nl = lit.filter(Boolean).length;
    rd.innerHTML = `Probe at r = <b>${r.toFixed(0)}</b> · bands crossing it: <b>${nl}</b> of ${K} · it reads <b>${my.toFixed(1)} %</b> of the point`;
    txt.innerHTML = filt === "none" ?
      `Every band brings a positive value to whatever it crosses. Near the point many bands pass through the probe, far away only the few that happen to be aimed at it: the reading falls as <b>1/r</b> but never reaches 0. That is the <b>halo</b> around every point: a small grain is spread over the matrix around it. Move the probe closer and farther, and read the dot.` :
      `With the ramp, each band is a red line between two blue ones, and the blue cancels the red on average. Off the point, the probe gets the red center of some bands and the blue sides of others: it reads about <b>0</b>${K < 12 ? ", except along the few directions measured (streaks): add angles" : ""}. Only where all the red centers meet, at the point, does something remain. That is the job of the filter: <b>remove the halo</b>.`;
  }
  let drag = false;
  const at = (ev) => { const r = svg.getBoundingClientRect(); P = { x: Math.max(-46, Math.min(46, (ev.clientX - r.left) / r.width * 100 - 50)), y: Math.max(-46, Math.min(46, (ev.clientY - r.top) / r.height * 100 - 50)) }; draw(); };
  svg.addEventListener("pointerdown", (ev) => { drag = true; svg.setPointerCapture(ev.pointerId); at(ev); });
  svg.addEventListener("pointermove", (ev) => { if (drag) at(ev); });
  svg.addEventListener("pointerup", () => { drag = false; });
  draw();
  return draw;
}

// ------------------------------------------------------------------------------------------------- 3. the filters
// Her remark of 2026-12-11: what each filter does, shown on a slice rebuilt here (a test slice: a slab of rock with
// two grains), with two numbers measured on it: the contrast of the small grain and the noise in the rock. And the
// rings: an open beam with one pixel off, the same in every image, draws a ring (her Q6).
function filters(root) {
  const N = 96, A = 90, C = (N - 1) / 2;
  let filt = "ramp", noise = 1, ring = false;
  // the test slice (Σ in cm⁻¹, pixels of 27.5 µm): a slab 2.6 mm × 1.3 mm of matrix (0.53), a grain of 0.16 mm
  // (1.9), a larger grain of 0.3 mm (0.9)
  const truth = new Float64Array(N * N);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const x = i - C, y = j - C; let v = 0;
    if (Math.abs(x) < 42 && Math.abs(y) < 22) v = 0.53;
    if ((x - 12) ** 2 + (y + 4) ** 2 < 9) v = 1.9;
    if ((x + 20) ** 2 + (y - 6) ** 2 < 30) v = 0.9;
    truth[j * N + i] = v;
  }
  // the projections (sums along the beam, by sampling), once
  const P0 = []; for (let a = 0; a < A; a++) {
    const t = Math.PI * a / A, c = Math.cos(t), s = Math.sin(t), p = new Float64Array(N);
    for (let u = 0; u < N; u++) { let sum = 0; for (let v = 0; v < N; v++) { const x = (u - C) * c - (v - C) * s + C, y = (u - C) * s + (v - C) * c + C, xi = Math.round(x), yi = Math.round(y); if (xi >= 0 && xi < N && yi >= 0 && yi < N) sum += truth[yi * N + xi]; } p[u] = sum; }
    P0.push(p);
  }
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-12)) * Math.cos(2 * Math.PI * rnd());
  const E = Array.from({ length: A }, () => Float64Array.from({ length: N }, gauss));    // the counting noise, fixed
  const h = ramlak(N), hw = new Float64Array(h.length);
  for (let k = 0; k < h.length; k++) hw[k] = 0.5 * h[k] + 0.25 * ((h[k - 1] || 0) + (h[k + 1] || 0));
  const ctl = el("div", { class: "fx-ctl" }, root);
  seg(ctl, "Filter", [["none", "none"], ["ramp", "ramp"], ["window", "ramp + window"]], filt, (v) => { filt = v; draw(); });
  seg(ctl, "Counting noise", [[0, "none"], [1, "normal"], [2, "short images"]], noise, (v) => { noise = v; draw(); });
  seg(ctl, "Open beam", [[false, "good"], [true, "one pixel 3 % off"]], ring, (v) => { ring = v; draw(); });
  const grid = el("div", { class: "fx-grid3" }, root);
  const a = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: "1 · One shadow, at 0°" }, a);
  const cvA = el("canvas", { class: "fx-plot" }, a);
  el("div", { class: "st-note", html: "Across the camera (left to right): how much the slice stops along each line of the beam. Gray: as measured. <b style='color:#E6FFFB'>White</b>: after the filter, what is sent back (red +, blue −)." }, a);
  const b = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: "2 · The slice rebuilt from 90 shadows" }, b);
  const wb = el("div", { class: "fx-sq" }, b), cvS = el("canvas", {}, wb);
  el("div", { class: "st-note", html: "A test slice: a slab of rock, a small bright grain (right), a larger faint one (left). The filtered slices share one color scale; the plain sum (no filter) has no unit and is scaled to show." }, b);
  const c3 = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: "3 · Measured on the slice" }, c3);
  const meas = el("div", { class: "fx-meas" }, c3);
  el("div", { class: "st-note", html: "<b>Grain</b>: Σ at the small grain (truly 1.9). <b>Rock</b>: Σ of the rock (truly 0.53) and its noise, the scatter between its pixels." }, c3);
  const txt = el("div", { class: "fx-txt" }, root);
  function draw() {
    const k = filt === "none" ? null : filt === "ramp" ? h : hw;
    const acc = new Float64Array(N * N);
    let shown = null;
    for (let a = 0; a < A; a++) {
      // −ln T in units of Σ (cm⁻¹) × pixels (27.5 µm): an error of 0.03 in −ln T is 0.03 / 0.00275 ≈ 11
      const p = Float64Array.from(P0[a], (v, u) => v + noise * 2.9 * E[a][u] + (ring && u === 62 ? 11 : 0));
      const q = k ? conv(p, k) : p;
      if (a === 0) shown = [p, q];
      const t = Math.PI * a / A, c = Math.cos(t), s = Math.sin(t);
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
        const u = (i - C) * c + (j - C) * s + C, u0 = Math.floor(u), f = u - u0;
        if (u0 >= 0 && u0 < N - 1) acc[j * N + i] += q[u0] * (1 - f) + q[u0 + 1] * f;
      }
    }
    // the filtered sum is Σ (cm⁻¹); the plain sum has no unit: scaled so that its peak sits at the grain's color
    const scale = k ? Math.PI / A : 1.9 / Math.max(...acc);
    for (let i = 0; i < acc.length; i++) acc[i] *= scale;
    const vmax = 2.2;
    image(cvS, N, (i, j) => { const v = Math.max(0, Math.min(1, acc[j * N + i] / vmax)); return [255 * Math.min(1, 1.6 * v), 255 * Math.max(0, Math.min(1, 1.8 * v - 0.45)), 255 * Math.max(0, Math.min(1, 2.5 * v - 1.5)) * 0.9 + 40 * (1 - v)]; });
    const [p, q] = shown, mq = Math.max(...Array.from(q, Math.abs)) * 1.1, mp = Math.max(...p) * 1.1;
    plot(cvA, [{ y: Array.from(p, (v) => v / mp * mq), color: "rgba(175,192,207,.6)", w: 2 }, { y: Array.from(q), color: "#E6FFFB", fill: !!k, w: 2 }], k ? -mq : -0.1 * mq, mq, { h: 190, labels: [[0, "camera left", "left"], [N - 1, "right", "right"]] });
    // measures: the small grain (3 × 3 at its center), the rock (a box away from the grains), its scatter
    const at = (i, j) => acc[j * N + i];
    let g = 0; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) g += at(Math.round(C + 12 + di), Math.round(C - 4 + dj)); g /= 9;
    const rock = []; for (let j = Math.round(C + 8); j < C + 18; j++) for (let i = Math.round(C + 22); i < C + 38; i++) rock.push(at(i, j));
    const m = rock.reduce((s, v) => s + v, 0) / rock.length, sd = Math.sqrt(rock.reduce((s, v) => s + (v - m) ** 2, 0) / rock.length);
    meas.innerHTML = k ?
      `<div class="fx-m"><span>Grain</span><b>${g.toFixed(2)}</b><i>cm⁻¹ (true 1.9)</i></div><div class="fx-m"><span>Rock</span><b>${m.toFixed(2)}</b><i>cm⁻¹ (true 0.53)</i></div><div class="fx-m"><span>Noise of the rock</span><b>± ${sd.toFixed(2)}</b><i>cm⁻¹</i></div>` :
      `<div class="fx-m"><span>Grain</span><b>—</b><i>no unit: the plain sum is not Σ</i></div><div class="fx-m"><span>Contrast grain / rock</span><b>${(g / m).toFixed(2)}</b><i>(true 3.6)</i></div>`;
    txt.innerHTML = ring ?
      "One pixel of the open beam is 3 % too bright. Every image is divided by this same open beam, so one column of the camera is a little off <b>at every angle</b>. Sent back from all the angles, that column draws an <b>arc of a circle around the axis</b> (the middle of the slice; half a circle, as the stage turns 180°): an error that is the same in every image does not average out." :
      filt === "none" ? "Without a filter the slice is a glow: the edges of the rock are soft, the small grain is spread into the rock around it (contrast far below the true 3.6), and the values are not Σ (the halo of tab 2)." :
      filt === "ramp" ? `The ramp gives the true Σ (read panel 3): sharp edges, the small grain at its value. But look at the rock: it is speckled. The ramp raises what changes fastest, and the counting noise changes fastest of all${noise === 2 ? " (with short images, twice as much)" : ""}.` :
      "The window rolls the ramp off on the finest details, which are mostly noise: the rock is smoother (compare its noise in panel 3), and the small grain loses a little of its peak. A little sharpness for a lot less noise: the usual choice.";
  }
  draw();
  return draw;
}

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp", "fx");
  const draw = ({ point, fourier: halo, halo, filters })[c.mode](root);
  // a tab not shown has no width: the plots are drawn again when it appears or changes size
  let w0 = 0;
  const ro = new ResizeObserver(() => { const wd = root.clientWidth; if (wd && Math.abs(wd - w0) > 4) { w0 = wd; draw(); } });
  ro.observe(root);
  return () => ro.disconnect();
}
export default { render };
