// How a slice is rebuilt from its shadows (kit.reconstruction_tabs, module "the tomography" of the meteorite, part 3;
// her request of 2026-12-11: the filters were better explained in the ICON notebook 02, with more sophisticated
// visuals, in tabs). One widget per tab, ctx.mode:
//   "point" (also "halo", "fourier": former tabs merged on 2026-12-14): one point, its shadows spread back without a
//              filter (the bands cross at the point, a halo around it, measured with a probe), then with the ramp;
//   "filters": a test slice rebuilt with each filter, its grain and the noise of its rock measured; and the ring an
//              open beam with one bad pixel draws.
// Everything is computed here (a few thousand points): nothing is asked of Python.
// the colors of the theme (odin_console.css, --w-*): a canvas does not read CSS, so it asks for them when it draws
const TV = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
function TC(v, alpha) {                     // a color for a canvas: var(--w-x) resolved, with an opacity if asked
  let s = typeof v === "string" && v.startsWith("var(") ? TV(v.slice(4, -1)) : v;
  if (alpha != null && /^#[0-9a-f]{6}$/i.test(s)) s = `rgba(${parseInt(s.slice(1, 3), 16)}, ${parseInt(s.slice(3, 5), 16)}, ${parseInt(s.slice(5, 7), 16)}, ${alpha})`;
  return s;
}
const INK = (a) => `rgba(${TV("--w-ink-rgb")}, ${a})`;      // the ink of the theme in transparency
// drawn again when the app changes its theme (app.js sets <html data-theme>)
const ON_THEME = new Set();
new MutationObserver(() => ON_THEME.forEach((f) => f())).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const RED = [214, 69, 65], BLUE = [66, 133, 214];
function div(v) {               // diverging: blue (−1) · dark (0) · red (+1), on the dark panels
  const t = Math.max(-1, Math.min(1, v)), a = Math.abs(t), c = t >= 0 ? RED : BLUE, z = TV("--w-zero").split(",").map(Number);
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
  g.strokeStyle = INK(.25); g.lineWidth = 1; g.beginPath(); g.moveTo(8, Y(0)); g.lineTo(W - 8, Y(0)); g.stroke();
  for (const s of series) {
    if (s.fill) {
      for (const sign of [1, -1]) {
        g.fillStyle = `rgba(${(sign > 0 ? RED : BLUE).join(",")},.45)`; g.beginPath(); g.moveTo(X(0), Y(0));
        for (let i = 0; i < n; i++) g.lineTo(X(i), Y(sign > 0 ? Math.max(0, s.y[i]) : Math.min(0, s.y[i])));
        g.lineTo(X(n - 1), Y(0)); g.fill();
      }
    }
    g.strokeStyle = TC(s.color); g.lineWidth = s.w || 3; if (s.dash) g.setLineDash([10, 8]); else g.setLineDash([]);
    g.beginPath(); for (let i = 0; i < n; i++) { const v = Math.max(lo, Math.min(hi, s.y[i])); i ? g.lineTo(X(i), Y(v)) : g.moveTo(X(i), Y(v)); } g.stroke();
  }
  g.setLineDash([]);
  if (opt.labels) { g.fillStyle = TC("var(--w-muted)"); g.font = "22px 'IBM Plex Sans', system-ui"; for (const [i, t, a] of opt.labels) { g.textAlign = a || "center"; g.fillText(t, X(i), H - 0); } }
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
  const lock = (on) => bs.forEach(([x, b], i) => { if (i) { b.disabled = on; b.title = on ? "first spread all the shadows back without a filter" : ""; } });
  set(value);
  return { set, lock };
}

// ------------------------------------------------------------------------------------------------- axes for plots
// A plot with real axes (her remark of 2026-12-14: "the shadow of the point has no axes"): series [{x, y, color, w,
// dash, fill}], ranges, ticks, labels; dots [{x, y, color}].
function axplot(cv, series, o) {
  const h = o.h || 200;
  cv.style.height = `${h}px`;
  const W = cv.width = Math.round((cv.clientWidth || 320) * 2), H = cv.height = h * 2, g = cv.getContext("2d");
  const L = 92, R = 18, T = 16, B = 74;
  const X = (x) => L + (W - L - R) * (x - o.xlo) / (o.xhi - o.xlo), Y = (y) => H - B - (H - T - B) * (y - o.ylo) / (o.yhi - o.ylo);
  g.clearRect(0, 0, W, H);
  g.font = "21px 'IBM Plex Mono', Consolas, monospace"; g.fillStyle = TC("var(--w-muted)"); g.strokeStyle = INK(.10); g.lineWidth = 1.5;
  for (const t of o.xticks) { g.beginPath(); g.moveTo(X(t), T); g.lineTo(X(t), H - B); g.stroke(); g.textAlign = o.xfmt && t === o.xhi ? "right" : o.xfmt && t === o.xlo ? "left" : "center"; g.fillText(o.xfmt ? o.xfmt(t) : t, X(t), H - B + 26); }
  for (const t of o.yticks) { g.beginPath(); g.moveTo(L, Y(t)); g.lineTo(W - R, Y(t)); g.stroke(); g.textAlign = "right"; g.fillText(o.yfmt ? o.yfmt(t) : t, L - 8, Y(t) + 7); }
  g.strokeStyle = INK(.45); g.beginPath(); g.moveTo(L, T); g.lineTo(L, H - B); g.lineTo(W - R, H - B); g.stroke();
  if (o.ylo < 0 && o.yhi > 0) { g.strokeStyle = INK(.35); g.beginPath(); g.moveTo(L, Y(0)); g.lineTo(W - R, Y(0)); g.stroke(); }
  g.fillStyle = TC("var(--w-text)"); g.font = "22px 'IBM Plex Sans', system-ui"; g.textAlign = "center"; g.fillText(o.xlabel, (L + W - R) / 2, H - 14);
  g.save(); g.translate(24, (T + H - B) / 2); g.rotate(-Math.PI / 2); g.fillText(o.ylabel, 0, 0); g.restore();
  g.save(); g.beginPath(); g.rect(L, T, W - L - R, H - T - B); g.clip();
  for (const s of series) {
    const n = s.y.length;
    if (s.fill) for (const sign of [1, -1]) {
      g.fillStyle = `rgba(${(sign > 0 ? RED : BLUE).join(",")},.45)`; g.beginPath(); g.moveTo(X(s.x[0]), Y(0));
      for (let i = 0; i < n; i++) g.lineTo(X(s.x[i]), Y(sign > 0 ? Math.max(0, s.y[i]) : Math.min(0, s.y[i])));
      g.lineTo(X(s.x[n - 1]), Y(0)); g.fill();
    }
    g.strokeStyle = TC(s.color); g.lineWidth = s.w || 3; g.setLineDash(s.dash ? [10, 8] : []);
    g.beginPath(); let up = false;
    for (let i = 0; i < n; i++) { if (!isFinite(s.y[i])) { up = false; continue; } up ? g.lineTo(X(s.x[i]), Y(s.y[i])) : g.moveTo(X(s.x[i]), Y(s.y[i])); up = true; }
    g.stroke();
  }
  g.setLineDash([]);
  for (const d of o.dots || []) { g.fillStyle = TC(d.color); g.beginPath(); g.arc(X(d.x), Y(Math.max(o.ylo, Math.min(o.yhi, d.y))), 10, 0, 7); g.fill(); }
  g.restore();
}

// ------------------------------------------------------------------------------------------------- 1. one point
// Her remarks of 2026-12-14: "sent back" was not understood; the shadow had no axes and no visible link with the
// slice; tabs "One point" and "Why a halo" said the same thing twice. One tab, in her order: first spread the shadows
// back WITHOUT filter, find where the bands cross (the point), see and measure the halo around it with a probe; only
// then the filter (unlocked once the plain sum is done), which removes the halo.
// Panel 1 draws the geometry itself: the slice, the beam crossing it at the angle θ, the camera behind it with the
// shadow measured on it, and that shadow spread back across the slice as a band (each point of a line of the beam gets
// the value of the shadow where that line meets the camera). Under it, the same shadow on axes. Panel 2: the sum of
// the bands so far, with a probe to drag. Panel 3: the sum against the distance from the point (the halo, 1/r).
function point(root) {
  const N = 121, C = (N - 1) / 2, sig = 1.6, PX = 0.03;      // the slice: 121 × 121 pixels of 0.03 mm; the point σ = 1.6 px
  const X0 = 22, Y0 = 13;                                     // the point, off the axis of rotation (pixels, y up)
  let K = 16, filt = "none", j = 0, timer = null, unlocked = false, probe = { x: X0 + 14, y: Y0 - 9 };
  const shadowAt = {};                                        // the shadow at the angle a, raw and filtered
  const H_RAMP = ramlak(N);
  function shadow(a) {
    const key = `${filt}${a.toFixed(6)}`;
    if (!shadowAt[key]) {
      const u0 = X0 * Math.cos(a) + Y0 * Math.sin(a);
      const p = Float64Array.from({ length: N }, (_, i) => Math.exp(-((i - C - u0) ** 2) / (2 * sig * sig)));
      shadowAt[key] = { raw: p, used: filt === "none" ? p : conv(p, H_RAMP) };
    }
    return shadowAt[key];
  }
  let acc = new Float64Array(N * N);

  const ctl = el("div", { class: "fx-ctl" }, root);
  const fSeg = seg(ctl, "Filter", [["none", "none"], ["ramp", "ramp"]], filt, (v) => { if (!unlocked && v !== "none") { fSeg.set("none"); return; } filt = v; reset(); });
  seg(ctl, "Angles over 180°", [[4, "4"], [8, "8"], [16, "16"], [32, "32"], [90, "90"]], K, (v) => { K = v; reset(); });
  const play = el("div", { class: "fx-seg" }, ctl);
  el("span", { class: "fx-lab", text: "Spread back" }, play);
  const bStep = el("button", { class: "bp-seg", text: "+1 shadow" }, play), bPlay = el("button", { class: "bp-seg", text: "▶ all" }, play), bRe = el("button", { class: "bp-seg", text: "↺ start again" }, play);
  const count = el("span", { class: "fx-count" }, play);
  const grid = el("div", { class: "fx-grid3" }, root);
  const pan = (t, n) => { const d = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: `${n} · ${t}` }, d); return d; };
  const p1 = pan("The shadow, spread back across the slice", 1), p2 = pan("The sum of the bands so far", 2), p3 = pan("The halo: the sum around the point", 3);
  const w1 = el("div", { class: "fx-sq" }, p1), cvG = el("canvas", {}, w1); const ang = el("div", { class: "fx-ang" }, w1);
  const cvP = el("canvas", { class: "fx-plot" }, p1);
  el("div", { class: "st-note", html: "Top: seen from above, the neutrons cross the slice and the <b>camera</b> (green) records the shadow (yellow curve). The shadow cannot tell how deep the point is: its value is copied along the whole path of the neutrons, a <b>band</b> across the slice. Bottom: the same shadow on axes." }, p1);
  const w2 = el("div", { class: "fx-sq" }, p2), cvS = el("canvas", { style: "cursor:crosshair;touch-action:none" }, w2);
  el("div", { class: "st-note", html: "<b style='color:var(--w-red)'>Red</b>: positive, <b style='color:var(--w-blue)'>blue</b>: negative, the plain background: zero. Once all the shadows are spread back, <b>drag the yellow probe</b> around the point." }, p2);
  const cvR = el("canvas", { class: "fx-plot" }, p3);
  const rd = el("div", { class: "fx-read" }, p3);
  el("div", { class: "st-note", html: "Yellow: the sum at a distance r from the point, in % of the sum at the point (average over a circle of radius r). Dot: your probe. Dashed gray: a curve falling as 1/r." }, p3);
  const txt = el("div", { class: "fx-txt" }, root);

  function band(a) {             // the shadow at angle a spread back: value at pixel (i, jj) = shadow(x cos a + y sin a)
    const s = shadow(a).used, c = Math.cos(a), sn = Math.sin(a), out = new Float64Array(N * N);
    for (let jj = 0; jj < N; jj++) for (let i = 0; i < N; i++) {
      const u = (i - C) * c + (C - jj) * sn + C, k = Math.floor(u), f = u - k;
      out[jj * N + i] = k >= 0 && k < N - 1 ? s[k] * (1 - f) + s[k + 1] * f : 0;
    }
    return out;
  }
  const off = document.createElement("canvas");
  function geometry(a, b, top) {  // panel 1: the slice with the band, the beam, the camera and the shadow on it
    const S = Math.round((cvG.clientWidth || 300) * 2); cvG.width = cvG.height = S;
    const g = cvG.getContext("2d"), cx = S / 2, cy = S / 2, side = S * 0.40, k = side / N;
    g.fillStyle = TC("var(--w-plot)"); g.fillRect(0, 0, S, S);
    image(off, N, (i, jj) => (b ? div(b[jj * N + i] / top) : TV("--w-zero").split(",").map(Number)));
    g.imageSmoothingEnabled = true; g.drawImage(off, cx - side / 2, cy - side / 2, side, side);
    g.strokeStyle = TC("var(--w-muted)"); g.lineWidth = 2; g.strokeRect(cx - side / 2, cy - side / 2, side, side);
    g.fillStyle = TC("var(--w-muted)"); g.font = `${Math.round(S / 26)}px system-ui`; g.textAlign = "left";
    g.fillText("the slice", cx - side / 2, cy - side / 2 - 8);
    if (!b) return;
    // directions in canvas coordinates (y down): along the camera e, toward the camera n
    const e = [Math.cos(a), -Math.sin(a)], n = [Math.sin(a), Math.cos(a)], Rc = side * 0.72;
    const P = (u, d) => [cx + u * e[0] + d * n[0], cy + u * e[1] + d * n[1]];
    // the neutrons: arrows from the source side, across the slice, to the camera
    g.strokeStyle = TC("var(--w-hl)", .55); g.lineWidth = 2.5;
    for (const u of [-0.42, -0.21, 0, 0.21, 0.42]) {
      const [x1, y1] = P(u * side * 1.3, -Rc), [x2, y2] = P(u * side * 1.3, -side * 0.62);
      g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
      const [hx, hy] = [x2 - 12 * n[0], y2 - 12 * n[1]];
      g.beginPath(); g.moveTo(x2, y2); g.lineTo(hx + 7 * e[0], hy + 7 * e[1]); g.moveTo(x2, y2); g.lineTo(hx - 7 * e[0], hy - 7 * e[1]); g.stroke();
    }
    const [lx, ly] = P(0, -Rc - 16); g.fillStyle = TC("var(--w-hl)"); g.textAlign = "center"; g.fillText("neutrons", lx, ly);
    // the camera, and the shadow measured on it (drawn outward, beyond the camera)
    const half = side * 0.62, [c1x, c1y] = P(-half, Rc), [c2x, c2y] = P(half, Rc);
    g.strokeStyle = TC("var(--w-green)"); g.lineWidth = 7; g.beginPath(); g.moveTo(c1x, c1y); g.lineTo(c2x, c2y); g.stroke();
    const sh = shadow(a), amp = side * 0.17;
    for (const [arr, col, wdt, raw] of [[sh.raw, INK(.35), 2, true], [sh.used, "var(--w-hl)", 4, false]]) {
      if (raw && filt === "none") continue;
      g.strokeStyle = TC(col); g.lineWidth = wdt; g.beginPath();
      const sc = raw ? Math.max(...arr) : top;          // the measured shadow and the filtered one, each to its peak
      for (let i = 0; i < N; i++) { const [x, y] = P((i - C) * k, Rc + 6 + amp * arr[i] / sc); i ? g.lineTo(x, y) : g.moveTo(x, y); }
      g.stroke();
    }
    const [tx, ty] = P(half + 8, Rc + 26); g.fillStyle = TC("var(--w-green)"); g.fillText("camera", tx, ty);
    // the line from the peak of the shadow back across the slice: the band
    const u0 = (X0 * Math.cos(a) + Y0 * Math.sin(a)) * k;
    g.strokeStyle = INK(.55); g.setLineDash([8, 7]); g.lineWidth = 1.5;
    const [qx, qy] = P(u0, Rc), [rx, ry] = P(u0, -side * 0.62); g.beginPath(); g.moveTo(qx, qy); g.lineTo(rx, ry); g.stroke(); g.setLineDash([]);
  }
  function draw() {
    const top = Math.max(...shadow(0).used);
    const a = Math.PI * Math.max(0, j - 1) / K, b = j ? band(a) : null;
    geometry(a, b, top);
    ang.textContent = j ? `θ = ${(180 * (j - 1) / K).toFixed(0)}°` : "";
    // the shadow on axes: x′ along the camera (mm), how much the point stops (peak = 1)
    const xs = Array.from({ length: N }, (_, i) => (i - C) * PX), sh = shadow(a);
    axplot(cvP, (filt === "none" ? [] : [{ x: xs, y: Array.from(sh.raw, (v) => v * top), color: INK(.35), w: 2 }])
      .concat([{ x: xs, y: Array.from(sh.used), color: "var(--w-hl)", fill: filt !== "none" }]),
      { h: 160, xlo: xs[0], xhi: xs[N - 1], ylo: filt === "none" ? -0.1 : -0.45 * top, yhi: 1.1 * top,
        xticks: [-1.5, -1, -0.5, 0, 0.5, 1, 1.5], yticks: filt === "none" ? [0, 0.5, 1] : [0], xlabel: "x′ along the camera (mm)",
        ylabel: filt === "none" ? "stopped (peak = 1)" : "after the filter", yfmt: (t) => t });
    // panel 2: the sum, the point (once found) and the probe
    const S = Math.round((cvS.clientWidth || 300) * 2);
    const mx = Math.max(1e-9, ...acc.map(Math.abs));
    image(off, N, (i, jj) => div(acc[jj * N + i] / mx));
    cvS.width = cvS.height = S; const g = cvS.getContext("2d"); g.imageSmoothingEnabled = true; g.drawImage(off, 0, 0, S, S);
    const toC = (x, y) => [S * (x + C + 0.5) / N, S * (C - y + 0.5) / N];
    const done = j >= K;
    if (done) {
      const [px, py] = toC(X0, Y0); g.strokeStyle = TC("var(--w-text)"); g.lineWidth = 2; g.beginPath(); g.arc(px, py, S * 0.035, 0, 7); g.stroke();
      const [qx, qy] = toC(probe.x, probe.y); g.strokeStyle = TC("var(--w-hl)"); g.lineWidth = 4; g.beginPath(); g.arc(qx, qy, S * 0.03, 0, 7); g.stroke();
      g.setLineDash([6, 6]); g.lineWidth = 1.5; g.beginPath(); g.moveTo(px, py); g.lineTo(qx, qy); g.stroke(); g.setLineDash([]);
    }
    // panel 3: the halo against r (mm)
    const at = (x, y) => { const i = Math.round(x + C), jj = Math.round(C - y); return i >= 0 && i < N && jj >= 0 && jj < N ? acc[jj * N + i] : 0; };
    const Rm = 40, ring = new Float64Array(Rm + 1), cnt = new Float64Array(Rm + 1);
    for (let jj = 0; jj < N; jj++) for (let i = 0; i < N; i++) { const r = Math.round(Math.hypot(i - C - X0, C - jj - Y0)); if (r <= Rm) { ring[r] += acc[jj * N + i]; cnt[r]++; } }
    for (let r = 0; r <= Rm; r++) ring[r] /= Math.max(1, cnt[r]);
    const v0 = Math.max(1e-9, Math.abs(ring[0])), rs = Array.from({ length: Rm + 1 }, (_, r) => r * PX);
    const y = done ? Array.from(ring, (v) => 100 * v / v0) : rs.map(() => NaN);
    const ref = rs.map((r, i) => (done && filt === "none" && i >= 3 ? 100 * 2.0 / i : NaN));
    const pr = Math.hypot(probe.x - X0, probe.y - Y0), pv = 100 * at(probe.x, probe.y) / v0;
    axplot(cvR, [{ x: rs, y: ref, color: "var(--w-muted)", dash: true, w: 2 }, { x: rs, y, color: "var(--w-hl)" }],
      { h: 230, xlo: 0, xhi: Rm * PX, ylo: -20, yhi: 100, xticks: [0, 0.3, 0.6, 0.9, 1.2], yticks: [-20, 0, 20, 40, 60, 80, 100],
        xlabel: "distance r from the point (mm)", ylabel: "sum (% of the point)", yfmt: (t) => `${t}`,
        dots: done ? [{ x: Math.min(pr * PX, Rm * PX), y: pv, color: "var(--w-hl)" }] : [] });
    rd.innerHTML = done ? `Your probe: r = <b>${(pr * PX).toFixed(2)} mm</b> from the point, the sum there is <b>${pv.toFixed(1)} %</b> of the point.` : "";
    count.innerHTML = `<b>${j}</b> of ${K}`;
    const halo = ring.slice(10, 31).reduce((s1, v) => s1 + v, 0) / 21 / v0;
    const u0 = (X0 * Math.cos(a) + Y0 * Math.sin(a)) * PX;
    txt.innerHTML = j === 0 ? (filt === "none"
      ? "A small grain (the <b>point</b>) sits somewhere in the slice: where? Press <b>+1 shadow</b>: the camera records its first shadow (panel 1), and that shadow is <b>spread back</b> across the slice."
      : "Now the same shadows, but each one goes through the <b>ramp filter</b> before it is spread back. Press <b>+1 shadow</b> or <b>▶ all</b>.")
      : j === 1 ? `At θ = 0° the shadow has a bump at x′ = ${u0.toFixed(2)} mm: something stops neutrons on that line of the beam, but how deep? The camera cannot tell. So the value of the shadow is copied along the whole line the neutrons followed: a <b>band</b> across the slice (panel 1). That is <b>spreading a shadow back</b> (back-projection). The point is somewhere on this band.${filt === "ramp" ? " With the ramp the shadow, and so the band, has a positive center (red) between two negative sides (blue): a step of the calculation, not negative neutrons." : ""}`
      : j < K ? `Each angle gives another band, from another direction (panel 1). In panel 2 they add up: where do they all cross?`
      : filt === "none" ? `All ${K} shadows are spread back. The bands cross at one place: <b>the point</b> (the thin circle), found without knowing its depth. But look around it: the slice is not dark. Every band adds a positive value wherever it passes, and near the point many bands pass. That glow is the <b>halo</b>. Drag the probe (panel 2) and read panel 3: the sum falls as 1/r, ${(100 * halo).toFixed(0)} % of the point on average between 0.3 and 0.9 mm, and never reaches 0. A small grain is spread over the rock around it. <br><b>Next:</b> choose the filter <b>ramp</b> above, and spread the shadows back again.`
      : `With the ramp, each band is a red center between two blue sides. At the point the red centers add up; around it, the red of the few bands that pass and the blue sides of the many others cancel: the halo is gone (${Math.abs(100 * halo).toFixed(1)} % between 0.3 and 0.9 mm${K < 16 ? "; with so few angles, the bands still show as streaks: add angles" : ""}). That is the job of the filter: <b>remove the halo</b>, so that each point of the slice gets its own value of Σ.`;
    if (done && filt === "none" && !unlocked) unlocked = true;
    fSeg.lock(!unlocked);
  }
  function step() { if (j >= K) return false; j++; const b = band(Math.PI * (j - 1) / K); for (let k = 0; k < acc.length; k++) acc[k] += b[k]; draw(); return true; }
  function reset() { if (timer) { clearInterval(timer); timer = null; } j = 0; acc = new Float64Array(N * N); draw(); }
  bStep.onclick = () => { if (timer) { clearInterval(timer); timer = null; } step(); };
  bPlay.onclick = () => { if (timer) return; timer = setInterval(() => { if (!step()) { clearInterval(timer); timer = null; } }, Math.max(25, 1500 / K)); };
  bRe.onclick = reset;
  let drag = false;
  const moveProbe = (ev) => { if (j < K) return; const r = cvS.getBoundingClientRect(); probe = { x: (ev.clientX - r.left) / r.width * N - C - 0.5, y: C + 0.5 - (ev.clientY - r.top) / r.height * N }; draw(); };
  cvS.addEventListener("pointerdown", (ev) => { drag = true; cvS.setPointerCapture(ev.pointerId); moveProbe(ev); });
  cvS.addEventListener("pointermove", (ev) => { if (drag) moveProbe(ev); });
  cvS.addEventListener("pointerup", () => { drag = false; });
  reset();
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
  // the ramp times a Hamming window (0.54 + 0.46 cos 2πk, as tomo.fbp), written in real space
  for (let k = 0; k < h.length; k++) hw[k] = 0.54 * h[k] + 0.23 * ((h[k - 1] || 0) + (h[k + 1] || 0));
  const ctl = el("div", { class: "fx-ctl" }, root);
  seg(ctl, "Filter", [["none", "none"], ["ramp", "ramp"], ["window", "ramp + Hamming window"]], filt, (v) => { filt = v; draw(); });
  seg(ctl, "Counting noise", [[0, "none"], [1, "normal"], [2, "short images"]], noise, (v) => { noise = v; draw(); });
  seg(ctl, "Open beam", [[false, "good"], [true, "one pixel 3 % off"]], ring, (v) => { ring = v; draw(); });
  const grid = el("div", { class: "fx-grid3" }, root);
  const a = el("div", { class: "bp-p" }, grid); el("div", { class: "bp-h", text: "1 · One shadow, at 0°" }, a);
  const cvA = el("canvas", { class: "fx-plot" }, a);
  el("div", { class: "st-note", html: "Across the camera (left to right): how much the slice stops along each line of the beam. Gray: as measured. <b>Solid line</b>: after the filter, what is spread back (red +, blue −)." }, a);
  el("div", { class: "bp-h", text: "What each filter does to the details of a shadow", style: "margin-top:10px" }, a);
  const cvF = el("canvas", { class: "fx-plot" }, a);
  el("div", { class: "st-note", html: "A shadow is a sum of details, from broad (left) to the finest the pixels can show (right): the filter multiplies each by a weight. The <b>ramp</b> gives each detail a weight proportional to its fineness: back-projection blurs the fine details most, the ramp gives them back. The <b>Hamming window</b> (dashed) is a weight that goes smoothly from 1 for the broad details to 0.08 for the finest: multiplied with the ramp, it turns it down where the details are mostly counting noise." }, a);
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
    plot(cvA, [{ y: Array.from(p, (v) => v / mp * mq), color: INK(.35), w: 2 }, { y: Array.from(q), color: "var(--w-text)", fill: !!k, w: 2 }], k ? -mq : -0.1 * mq, mq, { h: 190, labels: [[0, "camera left", "left"], [N - 1, "right", "right"]] });
    // measures: the small grain (3 × 3 at its center), the rock (a box away from the grains), its scatter
    const fk = Array.from({ length: 51 }, (_, i) => i / 100), ham = fk.map((k) => 0.54 + 0.46 * Math.cos(2 * Math.PI * k));
    axplot(cvF, [{ x: fk, y: ham, color: "var(--w-muted)", dash: true, w: 2 },
      { x: fk, y: fk.map((k) => 2 * k), color: filt === "ramp" ? "var(--w-hl)" : TC("var(--w-hl)", .45), w: filt === "ramp" ? 4 : 2 },
      { x: fk, y: fk.map((k, i) => 2 * k * ham[i]), color: filt === "window" ? "var(--w-cyan2)" : TC("var(--w-cyan2)", .45), w: filt === "window" ? 4 : 2 }],
      { h: 170, xlo: 0, xhi: 0.5, ylo: 0, yhi: 1.05, xticks: [0, 0.25, 0.5], yticks: [0, 0.5, 1],
        xfmt: (t) => (t === 0 ? "broad" : t === 0.25 ? "4 pixels" : "2 pixels"), xlabel: "size of the detail (broad → finest)",
        ylabel: "weight", yfmt: (t) => t });
    const at = (i, j) => acc[j * N + i];
    let g = 0; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) g += at(Math.round(C + 12 + di), Math.round(C - 4 + dj)); g /= 9;
    const rock = []; for (let j = Math.round(C + 8); j < C + 18; j++) for (let i = Math.round(C + 22); i < C + 38; i++) rock.push(at(i, j));
    const m = rock.reduce((s, v) => s + v, 0) / rock.length, sd = Math.sqrt(rock.reduce((s, v) => s + (v - m) ** 2, 0) / rock.length);
    meas.innerHTML = k ?
      `<div class="fx-m"><span>Grain</span><b>${g.toFixed(2)}</b><i>cm⁻¹ (true 1.9)</i></div><div class="fx-m"><span>Rock</span><b>${m.toFixed(2)}</b><i>cm⁻¹ (true 0.53)</i></div><div class="fx-m"><span>Noise of the rock</span><b>± ${sd.toFixed(2)}</b><i>cm⁻¹</i></div>` :
      `<div class="fx-m"><span>Grain</span><b>—</b><i>no unit: the plain sum is not Σ</i></div><div class="fx-m"><span>Contrast grain / rock</span><b>${(g / m).toFixed(2)}</b><i>(true 3.6)</i></div>`;
    txt.innerHTML = ring ?
      "One pixel of the open beam is 3 % too bright. Every image is divided by this same open beam, so one column of the camera is a little off <b>at every angle</b>. Spread back from all the angles, that column draws an <b>arc of a circle around the axis</b> (the middle of the slice; half a circle, as the stage turns 180°): an error that is the same in every image does not average out." :
      filt === "none" ? "Without a filter the slice is a glow: the edges of the rock are soft, the small grain is spread into the rock around it (contrast far below the true 3.6), and the values are not Σ (the halo of tab 1)." :
      filt === "ramp" ? `The ramp gives the true Σ (read panel 3): sharp edges, the small grain at its value. But look at the rock: it is speckled. The ramp raises what changes fastest, and the counting noise changes fastest of all${noise === 2 ? " (with short images, twice as much)" : ""}.` :
      "Why a window? The ramp raises the finest details most, and in a measured shadow the finest details are mostly counting noise. A <b>window</b> is a second weight, multiplied with the ramp, that turns it down smoothly on the finest details (curve in panel 1; Hamming is one common shape, named after the engineer who proposed it). The rock is smoother (compare its noise in panel 3), and the small grain loses a little of its peak: a little sharpness for a lot less noise, the usual choice of tomography software.";
  }
  draw();
  return draw;
}

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp", "fx");
  const draw = ({ point, fourier: point, halo: point, filters })[c.mode](root);
  // a tab not shown has no width: the plots are drawn again when it appears or changes size
  let w0 = 0;
  const ro = new ResizeObserver(() => { const wd = root.clientWidth; if (wd && Math.abs(wd - w0) > 4) { w0 = wd; draw(); } });
  ro.observe(root);
  ON_THEME.add(draw);
  return () => { ro.disconnect(); ON_THEME.delete(draw); };
}
export default { render };
