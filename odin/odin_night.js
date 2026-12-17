// The night of beam (kit.night_planner, the game of the meteorite, part 1; her request of 2026-12-11: the game redone
// in the spirit of the modules: a sophisticated visual where the student plans, tries and measures).
// Left: the settings (camera, pinhole, angles, exposure) as the control room has them. Right: what the plan gives,
// from the rules of the series (no image): the timeline of the night, the ruler of the night (the ratio a water clast
// keeps after the blur, the ratio of a dry clast, the brightest specks of noise), the gauges with their calculation,
// and a sketch of a slice drawn from the same rules. Maja comments the plan. "Run my night" asks Python (request);
// each projection then arrives (progress) and fills the timeline. Model "plan" is kept by Python.
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const NS = "http://www.w3.org/2000/svg";
function sv(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const fmtT = (s) => s >= 3600 ? `${Math.floor(s / 3600)} h ${String(Math.round((s % 3600) / 60)).padStart(2, "0")}` : s >= 60 ? `${Math.round(s / 60)} min` : `${Math.round(s)} s`;

// what a plan gives: the same rules as kit.night_numbers (Python checks with them)
export function numbers(c, p) {
  const cam = c.cams[p.px], pin = c.pinholes.find((q) => q.D === p.D);
  const geo = c.l_mm * p.D * 1000 / c.L_mm;                    // mm: l·D/L
  const b = Math.hypot(geo, cam.scint, 2 * cam.pix);           // mm: the blur of a slice (setup + voxels + filter)
  const keep = (d) => 1 - Math.pow(2, -Math.pow(d / b, 2));
  const rH = 1 + (c.sh / c.sm - 1) * keep(c.d_h);
  const rDry = 1 + (c.sdry / c.sm - 1) * keep(c.d_dry);
  const g = c.noise[p.px], w = c.flux_ref / pin.flux / (p.n * p.t);
  const sVox = Math.sqrt(Math.pow(c.A * Math.pow(p.px / 128, 2), 2) * w + g.s * g.s);
  const sMeas = Math.sqrt(g.b * g.b * w + g.f * g.f);          // measured on the twin: Measure Σ in plain matrix
  const rBall = Math.max(c.r_ball, cam.pix);
  const nBall = Math.max(1, 4 / 3 * Math.PI * Math.pow(rBall / cam.pix, 3));
  const rGhost = 1 + c.k_ghost * sMeas / c.sm;
  const beam = p.t + c.t_open + p.n * p.t;
  const left = c.budget - beam;
  const nRule = Math.round(Math.PI / 2 * c.width_mm / cam.pix);
  return { geo, b, rH, rDry, sVox, rBall, nBall, sMeas, rGhost, beam, left, nRule, cam, pin,
           bonus: left >= 0 ? Math.floor(left / 120) : 0, fits: left >= 0, wall: Math.max(1, Math.round(((c.wall0 || 40) + (p.n + 2) * c.wall[p.px]) / 60)) };
}

// "module N" with the numbers of the page (her remark of 2026-12-15: a page without the first modules numbers them
// again; Python sends ctx.mods = {N: [its number in the page or "", its title]}, kit.mod_refs)
const modRef = (c, n) => { const m = (c.mods || {})[n]; return !m ? `module ${n}` : m[0] ? `module ${m[0]}` : "a module before this page"; };   // (not "an earlier step": a page may start later, her remark of 2026-12-17)
const modT = (c, n) => { const m = (c.mods || {})[n]; return m ? `${modRef(c, n)}, <i>${m[1]}</i>` : `module ${n}`; };

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp", "cr", "nt");
  const top = el("div", { class: "cr-top" }, root);
  el("div", { class: "bp-h", text: "Plan the night: 4 hours of beam for the second piece" }, top);
  const grid = el("div", { class: "nt-grid" }, root);
  // ---- the settings
  const pS = el("div", { class: "bp-p nt-set" }, grid);
  el("div", { class: "bp-h", text: "Your settings" }, pS);
  const rows = {};
  function row(key, label, opts, fmt) {
    const r = el("div", { class: "nt-row" }, pS);
    el("div", { class: "nt-k", text: label }, r);
    const b = el("div", { class: "nt-btns" }, r);
    rows[key] = opts.map((v) => {
      const x = el("button", { class: "nt-b", text: fmt(v) }, b);
      x.onclick = () => { if (locked()) return; const p = Object.assign({}, model.get("plan")); p[key] = v; model.set("plan", p); model.save_changes(); };
      return [v, x];
    });
  }
  row("px", "Camera", [128, 256, 512], (v) => `${v} px`);
  row("D", "Pinhole D", c.pinholes.map((q) => q.D), (v) => `${Math.round(v * 1000)} mm`);
  row("n", "Angles", c.angles, (v) => `${v}`);
  // each image: a slider in whole minutes (her request of 2026-12-16); the plan follows while it moves, saved when let go
  let tSync = () => {};
  {
    const r = el("div", { class: "nt-row" }, pS);
    el("div", { class: "nt-k", text: "Each image" }, r);
    const tIn = el("input", { type: "range", min: "1", max: String(Math.max(1, Math.round(Math.max(...c.exposures) / 60))), step: "1", class: "nt-range" }, r);
    const tOut = el("b", { class: "nt-tv" }, r);
    tIn.oninput = () => { if (locked()) return; const p = Object.assign({}, model.get("plan")); p.t = 60 * +tIn.value; model.set("plan", p); };
    tIn.onchange = () => { if (!locked()) model.save_changes(); };
    tSync = () => { const p = model.get("plan"); tIn.value = String(Math.max(1, Math.round(p.t / 60))); tOut.textContent = fmtT(60 * Math.max(1, Math.round(p.t / 60))); tIn.disabled = locked(); };
  }
  const fixed = el("div", { class: "st-note", html: `Fixed by Maja: the distance rock–scintillator <b>l = ${c.l_mm} mm</b> (the piece must turn), a dark of the same exposure as each image, and an <b>open beam of ${fmtT(c.t_open)}</b>.` }, pS);
  const camNote = el("div", { class: "st-note nt-cam" }, pS);
  const majaBox = el("div", { class: "nt-maja" }, pS);
  el("div", { class: "nt-face", html: "<span>M</span>" }, majaBox);
  const majaTxt = el("div", { class: "nt-say" }, majaBox);
  const go = el("button", { class: "nt-go", text: "▶ Run my night" }, pS);
  // her request of 2026-12-15: stop a night that runs (Abort), and discard a night done to plan another (Start
  // again); both ask a second click, nothing is lost by a slip
  const stopB = el("button", { class: "nt-stop" }, pS);
  let armed = false, armT = null;
  stopB.onclick = () => {
    const ph = model.get("phase");
    if (ph !== "running" && ph !== "done") return;
    if (!armed) { armed = true; clearTimeout(armT); armT = setTimeout(() => { armed = false; draw(); }, 5000); draw(); return; }
    armed = false; clearTimeout(armT);
    model.set("request", { kind: ph === "running" ? "abort" : "reset", n: Date.now() }); model.save_changes();
  };
  const runMsg = el("div", { class: "st-note nt-run" }, pS);
  go.onclick = () => { if (locked() || !numbers(c, model.get("plan")).fits) return; model.set("request", { kind: "run", n: Date.now() }); model.save_changes(); };
  // ---- what it gives
  const pR = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "A · The night" }, pR);
  const svT = sv("svg", { viewBox: "0 0 760 92", class: "cr-svg" }, pR);
  el("div", { class: "bp-h nt-h2", text: "B · The ruler of the night: what Measure Σ will read" }, pR);
  const svR = sv("svg", { viewBox: "0 0 760 150", class: "cr-svg" }, pR);
  const ruleNote = el("div", { class: "st-note" , html: "The ratio Σ / Σ of the matrix, as <i>Measure Σ</i> will read it in your slices. <b style='color:var(--w-blue)'>Water clast</b>: an H-rich region of about 0.08 mm across, its contrast cut by the blur of your slices (" + modT(c, 4) + "). <b style='color:var(--w-salt)'>Dry clast</b>: a clast of 0.25 mm without hydrogen. <b style='color:var(--w-red)'>Noise specks</b>: the brightest spots that only noise makes, somewhere in a slice. Hydrogen is told by a ratio of 3 or more (" + modT(c, 4) + "): the water clast must stand there, and the noise below it."}, pR);
  el("div", { class: "bp-h nt-h2", text: "C · The gauges, and their calculation" }, pR);
  const gauges = el("div", { class: "nt-g" }, pR);
  el("div", { class: "bp-h nt-h2", text: "D · A slice sketched from these rules (not a measurement)" }, pR);
  const skWrap = el("div", { class: "nt-sk" }, pR);
  const cv = el("canvas", { width: 220, height: 220 }, skWrap);
  const skNote = el("div", { class: "st-note", html: "1.2 mm of a slice: a clast with its H-rich region (blue arrow) and a dry clast (gray arrow), blurred by your setup, cut into your voxels, with the noise of your plan. Change a setting and watch." }, skWrap);
  const svSk = sv("svg", { viewBox: "0 0 100 100", class: "nt-sk-ov" }, skWrap);
  const locked = () => !!model.get("locked");

  function drawTimeline(N) {
    svT.innerHTML = "";
    const L = 10, R = 750, Y = 30, H = 26, sc = (R - L) / c.budget;
    const prog = model.get("progress") || {};
    sv("rect", { x: L, y: Y, width: R - L, height: H, fill: "var(--w-field)", stroke: "var(--w-line2)", rx: 4 }, svT);
    const p = model.get("plan");
    let x = L;
    const blk = (w, fill, label, done) => {
      const ww = Math.min(w * sc, R - x);
      if (ww > 0) { sv("rect", { x, y: Y, width: ww, height: H, fill, opacity: done ? 1 : 0.45, stroke: "var(--w-on-acc)", "stroke-width": 0.5 }, svT);
        if (label && ww > 34) sv("text", { x: x + ww / 2, y: Y + 17, "text-anchor": "middle", class: "nt-tl", text: label }, svT); }
      x += w * sc;
    };
    const k = prog.k || 0, started = prog.k != null;
    blk(p.t, "var(--w-muted)", "dark", started);
    blk(c.t_open, "var(--w-hl)", "open", started);
    for (let i = 0; i < p.n; i++) blk(p.t, i % 2 ? "var(--w-blue)" : "var(--w-blue)", "", i < k);
    if (!N.fits) sv("rect", { x: R - 4, y: Y - 6, width: 8, height: H + 12, fill: "var(--w-red)" }, svT);
    for (let h = 0; h <= c.budget / 3600; h++) {
      const xx = L + h * 3600 * sc;
      sv("line", { x1: xx, x2: xx, y1: Y + H, y2: Y + H + 5, stroke: "var(--w-muted)" }, svT);
      sv("text", { x: xx, y: Y + H + 17, "text-anchor": "middle", class: "cr-tk", text: `${h} h` }, svT);
    }
    sv("text", { x: L, y: 18, class: "nt-tt", text: `Beam: ${fmtT(N.beam)} of ${fmtT(c.budget)} · ${p.n} projections, one every ${(180 / p.n).toFixed(1)}°` }, svT);
    sv("text", { x: R, y: 18, "text-anchor": "end", class: "nt-tt", fill: N.fits ? "var(--w-green)" : "var(--w-red)",
                 text: N.fits ? `left: ${fmtT(N.left)} → +${N.bonus} points if you hit` : `${fmtT(-N.left)} over the night` }, svT);
  }

  function drawRuler(N) {
    svR.innerHTML = "";
    const L = 40, R = 740, lo = 0.5, hi = 5.5, X = (v) => L + (R - L) * (Math.min(hi, Math.max(lo, v)) - lo) / (hi - lo);
    sv("rect", { x: X(3), y: 22, width: X(hi) - X(3), height: 76, fill: "rgba(79,163,224,.10)" }, svR);
    sv("text", { x: X(3) + 6, y: 34, class: "bb-l", fill: "var(--w-blue)", text: `hydrogen: 3 and more (${modRef(c, 4)})` }, svR);
    sv("line", { x1: L, x2: R, y1: 98, y2: 98, stroke: "var(--w-muted)" }, svR);
    for (let v = 1; v <= 5; v++) { sv("line", { x1: X(v), x2: X(v), y1: 98, y2: 103, stroke: "var(--w-muted)" }, svR); sv("text", { x: X(v), y: 117, "text-anchor": "middle", class: "cr-tk", text: v }, svR); }
    sv("text", { x: (L + R) / 2, y: 140, "text-anchor": "middle", class: "cr-ax", text: "ratio Σ / Σ(matrix) read by Measure Σ" }, svR);
    const mark = (v, y, col, label, unc) => {
      if (unc) sv("rect", { x: X(v - unc), y: y - 7, width: Math.max(2, X(v + unc) - X(v - unc)), height: 14, fill: col, opacity: 0.22, rx: 3 }, svR);
      sv("line", { x1: X(v), x2: X(v), y1: y - 10, y2: 98, stroke: col, "stroke-dasharray": "3 3", opacity: 0.6 }, svR);
      sv("circle", { cx: X(v), cy: y, r: 7, fill: col, stroke: "var(--w-on-acc)", "stroke-width": 2 }, svR);
      const right = X(v) < R - 190;
      sv("text", { x: X(v) + (right ? 12 : -12), y: y + 4, "text-anchor": right ? "start" : "end", class: "bb-l", fill: col, text: `${label} ${v > hi ? "> " + hi : v.toFixed(1)}` }, svR);
    };
    const u = N.sMeas / c.sm;
    mark(N.rH, 50, "var(--w-blue)", "water clast", u);
    mark(N.rDry, 68, "var(--w-salt)", "dry clast", u);
    mark(N.rGhost, 86, "var(--w-red)", "noise specks up to", 0);
  }

  function gauge(k, v, calc, ok) {
    const g = el("div", { class: "nt-c " + (ok === true ? "nt-ok" : ok === false ? "nt-bad" : "") }, gauges);
    el("div", { class: "k", text: k }, g); el("div", { class: "v", html: v }, g); el("div", { class: "r", html: calc }, g);
  }
  const g0 = (p) => c.noise[p.px].s.toFixed(3);
  function drawGauges(N) {
    gauges.innerHTML = "";
    const p = model.get("plan");
    gauge("Blur of a slice", `${Math.round(N.b * 1000)} µm`, `√((l·D/L)² + scint² + (2·voxel)²) = √(${Math.round(N.geo * 1000)}² + ${Math.round(N.cam.scint * 1000)}² + ${Math.round(2 * N.cam.pix * 1000)}²) µm`, N.rH >= 3);
    gauge("Voxel", `${Math.round(N.cam.pix * 1000 * 10) / 10} µm`, `field ${c.field_mm} mm ÷ ${p.px} px`, null);
    gauge("Noise of one voxel σ", `${N.sVox.toPrecision(3)} cm⁻¹`, `√(counting² + texture²): counting noise ∝ (pixels across the camera)² / √(flux · n·t), n·t = ${fmtT(p.n * p.t)}; texture of the matrix (Σ really changes from voxel to voxel) ${g0(p)} cm⁻¹`, null);
    gauge("Noise of Measure Σ", `${N.sMeas.toPrecision(3)} cm⁻¹`, `a ball of ${Math.round(N.rBall * 1000)} µm holds ${N.nBall.toFixed(0)} voxels, but neighbors share the blur: it averages like ${Math.max(1, (N.sVox / N.sMeas) ** 2).toFixed(0)} independent ones, σ/√${Math.max(1, (N.sVox / N.sMeas) ** 2).toFixed(0)}`, N.rGhost < N.rH - 0.5);
    gauge("Streaks near the edges", p.n >= N.nRule / 16 ? "few" : p.n >= N.nRule / 32 ? "some" : "many", `(π/2)·(voxels across the piece) = ${N.nRule} angles would have none; ${modRef(c, 3)} took 30 with 512 px`, p.n >= N.nRule / 32);
    gauge("Twin's computing time", `≈ ${N.wall} min`, `${p.n + 2} images of ${p.px} px`, null);
  }

  // a seeded normal generator: the same sketch for the same plan
  function rng(seed) { let s = seed >>> 0; const u = () => ((s = (s * 1664525 + 1013904223) >>> 0) + 0.5) / 4294967296; return () => Math.sqrt(-2 * Math.log(u())) * Math.cos(2 * Math.PI * u()); }
  function drawSketch(N) {
    const p = model.get("plan"), W = 1.2, f = 0.005, nf = Math.round(W / f);           // fine grid of 5 µm
    const fine = new Float32Array(nf * nf);
    const clasts = [ { x: 0.38, z: 0.42, ax: 0.15, az: 0.12, s: c.sdry, h: { x: 0.45, z: 0.40, ax: c.d_h / 2, az: 0.11 } },
                     { x: 0.86, z: 0.80, ax: 0.13, az: 0.11, s: c.sdry } ];
    for (let j = 0; j < nf; j++) for (let i = 0; i < nf; i++) {
      const x = (i + 0.5) * f, z = (j + 0.5) * f; let s = c.sm;
      for (const q of clasts) {
        if (((x - q.x) / q.ax) ** 2 + ((z - q.z) / q.az) ** 2 < 1) s = q.s;
        if (q.h && ((x - q.h.x) / q.h.ax) ** 2 + ((z - q.h.z) / q.h.az) ** 2 < 1) s = c.sh;
      }
      fine[j * nf + i] = s;
    }
    // the blur of the setup and the filter (without the voxels: they come from the binning below)
    const sg = Math.hypot(N.geo, N.cam.scint, N.cam.pix) / 2.355 / f;
    const rad = Math.max(1, Math.ceil(3 * sg)), ker = [];
    let ks = 0; for (let k = -rad; k <= rad; k++) { const w = Math.exp(-k * k / (2 * sg * sg)); ker.push(w); ks += w; }
    const tmp = new Float32Array(nf * nf), bl = new Float32Array(nf * nf);
    for (let j = 0; j < nf; j++) for (let i = 0; i < nf; i++) { let a = 0; for (let k = -rad; k <= rad; k++) a += ker[k + rad] * fine[j * nf + Math.min(nf - 1, Math.max(0, i + k))]; tmp[j * nf + i] = a / ks; }
    for (let j = 0; j < nf; j++) for (let i = 0; i < nf; i++) { let a = 0; for (let k = -rad; k <= rad; k++) a += ker[k + rad] * tmp[Math.min(nf - 1, Math.max(0, j + k)) * nf + i]; bl[j * nf + i] = a / ks; }
    const nv = Math.max(4, Math.round(W / N.cam.pix)), g = rng(p.px * 7 + p.n * 13 + p.t);
    const ctx = cv.getContext("2d"), img = ctx.createImageData(220, 220), vox = new Float32Array(nv * nv);
    for (let J = 0; J < nv; J++) for (let I = 0; I < nv; I++) {
      let a = 0, m = 0;
      for (let j = Math.floor(J * nf / nv); j < Math.floor((J + 1) * nf / nv); j++) for (let i = Math.floor(I * nf / nv); i < Math.floor((I + 1) * nf / nv); i++) { a += bl[j * nf + i]; m++; }
      vox[J * nv + I] = a / Math.max(1, m) + N.sVox * g();
    }
    const cmap = (v) => { const t = Math.min(1, Math.max(0, v / 2.0)); return [Math.round(255 * Math.min(1, 1.6 * t)), Math.round(255 * Math.max(0, Math.min(1, 1.8 * t - 0.45))), Math.round(255 * Math.max(0, Math.min(1, 2.5 * t - 1.5)) * 0.9 + 40 * (1 - t))]; };
    for (let y = 0; y < 220; y++) for (let x = 0; x < 220; x++) {
      const v = vox[Math.floor(y * nv / 220) * nv + Math.floor(x * nv / 220)], [r, gg, b] = cmap(v), o = 4 * (y * 220 + x);
      img.data[o] = r; img.data[o + 1] = gg; img.data[o + 2] = b; img.data[o + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    svSk.innerHTML = "";
    const P = (v) => 100 * v / W;
    sv("path", { d: `M ${P(0.45) + 14} ${P(0.40) - 14} l -10 10`, stroke: "var(--w-blue)", "stroke-width": 1.6, "marker-end": "" }, svSk);
    sv("circle", { cx: P(0.45), cy: P(0.40), r: 1.2, fill: "var(--w-blue)" }, svSk);
    sv("path", { d: `M ${P(0.86) - 16} ${P(0.80) + 14} l 10 -10`, stroke: "var(--w-salt)", "stroke-width": 1.6 }, svSk);
    sv("line", { x1: 6, x2: 6 + P(0.2), y1: 94, y2: 94, stroke: "#fff", "stroke-width": 1.2 }, svSk);
    sv("text", { x: 6, y: 91, class: "nt-sb", text: "0.2 mm" }, svSk);
  }

  function say(N) {
    const p = model.get("plan");
    let t;
    if (!N.fits) t = `That does not fit in the night: ${fmtT(-N.left)} too many. Fewer angles, or shorter images.`;
    else if (N.rH < 2.2) t = `Look at the ruler: with this blur a water clast reads ${N.rH.toFixed(1)}, as a dry mineral would. You would not tell hydrogen from anything else. Smaller voxels.`;
    else if (N.rGhost > N.rH - 0.3) t = `Your noise makes specks as bright as a water clast (${N.rGhost.toFixed(1)}): you would chase ghosts. More neutrons in total (n·t), more flux, or larger voxels.`;
    else if (N.rH < 3) t = `The water clast reads ${N.rH.toFixed(1)}: below the 3 of hydrogen. Sharper slices would help.`;
    else if (N.left > 3600) t = `It works on the ruler, and ${fmtT(N.left)} are left for the bonus. Can you trim more and stay safe? Mind the noise specks.`;
    else t = `This should find a water clast and keep noise apart. ${N.bonus ? `${N.bonus} bonus points if you hit.` : "No bonus left, but a safe night."}`;
    if (p.D === 0.01) t += " (The 10 mm pinhole gives few neutrons: here the blur of l·D/L is tiny anyway.)";
    majaTxt.textContent = t;
  }

  function draw() {
    const p = model.get("plan"), N = numbers(c, p);
    for (const k of Object.keys(rows)) for (const [v, b] of rows[k]) { b.classList.toggle("on", v === p[k]); b.disabled = locked(); }
    tSync();
    camNote.innerHTML = `${c.cams[p.px].label}.`;
    drawTimeline(N); drawRuler(N); drawGauges(N); drawSketch(N); say(N);
    go.disabled = locked() || !N.fits;
    go.classList.toggle("off", go.disabled);
    const pr = model.get("progress") || {};
    runMsg.innerHTML = model.get("status") || "";
    if (pr.png) { shot.src = "data:image/png;base64," + pr.png; shotBox.style.display = ""; shotCap.textContent = pr.caption || ""; }
    else shotBox.style.display = "none";
    const ph = model.get("phase");
    stopB.style.display = ph === "running" || ph === "done" ? "" : "none";
    stopB.classList.toggle("armed", armed);
    stopB.textContent = ph === "running"
      ? (armed ? "■ Sure? Click again to abort: nothing of this night is kept" : "■ Abort the night")
      : (armed ? "↺ Sure? Click again: your slices and your cards are discarded" : "↺ Start again with another plan");
  }
  const shotBox = el("div", { class: "nt-shot", style: "display:none" }, pS);
  const shot = el("img", {}, shotBox);
  const shotCap = el("div", { class: "st-note" }, shotBox);
  for (const k of ["plan", "progress", "status", "locked", "phase"]) model.on("change:" + k, draw);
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
