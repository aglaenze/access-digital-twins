// "Rebuild the slice yourself" (kit.backprojection_lab): from the shadows of the tomography (one per angle) to the
// map of Σ in a slice, in guided steps (her decision of 2026-12-09): 1. send the shadows back one by one, 2. sharpen
// with the filter, 3. fewer angles, 4. find your grain. The back-projection is done here, on the projections already
// filtered by Python (odin_radiography.fbp, the same geometry: a point (x, z) is seen at x' = x cos θ + z sin θ).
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
function f32(b64) {
  const s = atob(b64), b = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i);
  return new Float32Array(b.buffer);
}
// magma (a few stops, linear in between)
const MAG = [[0, 0, 4], [28, 16, 68], [79, 18, 123], [129, 37, 129], [181, 54, 122], [229, 80, 100], [251, 135, 97],
             [254, 194, 135], [252, 253, 191]];
function mag(t) {
  t = Math.max(0, Math.min(1, t)) * (MAG.length - 1);
  const i = Math.min(MAG.length - 2, Math.floor(t)), f = t - i, a = MAG[i], b = MAG[i + 1];
  return [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2])];
}
const FNAME = { none: "no filter", ramp: "ramp", "ramp + Hamming window": "ramp + window" };

// every tab as tall as the tallest (her remark of 2026-12-15: a frame whose tabs change height jumps at each change of
// tab). Each tab is drawn once in turn and measured, all in the same frame (before the browser paints: nothing shows),
// then the tab in view comes back; again when the width changes (the text wraps differently).
function steadyTabs(root, n, show, keep) {
  let w0 = 0;
  const fit = () => {
    const w = root.clientWidth;
    if (!w || Math.abs(w - w0) < 4) return;
    w0 = w;
    const back = keep();
    root.style.boxSizing = "border-box"; root.style.minHeight = "";
    let h = 0;
    for (let i = 0; i < n; i++) { show(i); h = Math.max(h, root.offsetHeight); }
    back();
    root.style.minHeight = `${h}px`;
  };
  const ro = new ResizeObserver(fit);
  ro.observe(root);
  return () => ro.disconnect();
}

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp");
  const n = c.n, px = c.px, A = c.angles.length;
  const P = {};
  for (const k in c.filt) P[k] = f32(c.filt[k]);           // P[filter][angle * n + column]
  // the grid of the slice shown: x from −4.6 to 4.6 mm, z from −1.6 to 1.6 mm, on the pixels of the camera
  const X0 = -4.6, Z0 = -1.6, nx = Math.round(9.2 / px), nz = Math.round(3.2 / px);
  const cache = {};                                          // one smeared projection: cache[filter + angle]
  function smear(f, ai) {
    const key = f + "|" + ai;
    if (cache[key]) return cache[key];
    const a = c.angles[ai] * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), out = new Float32Array(nx * nz);
    const p = P[f], off = ai * n;
    for (let j = 0; j < nz; j++) {
      const z = Z0 + (j + 0.5) * px;
      for (let i = 0; i < nx; i++) {
        const x = X0 + (i + 0.5) * px, s = (x * ca + z * sa) / px + (n - 1) / 2, k = Math.floor(s), t = s - k;
        out[(nz - 1 - j) * nx + i] = (k >= 0 && k + 1 < n) ? p[off + k] * (1 - t) + p[off + k + 1] * t : 0;
      }
    }
    return (cache[key] = out);
  }
  function slice(f, idx) {                                   // Σ (cm⁻¹) from the angles idx (as fbp: × π / N)
    const out = new Float32Array(nx * nz);
    for (const ai of idx) { const s = smear(f, ai); for (let q = 0; q < out.length; q++) out[q] += s[q]; }
    const k = Math.PI / idx.length / (px * 0.1);
    for (let q = 0; q < out.length; q++) out[q] *= k;
    return out;
  }
  function stats(sl) {                                       // the matrix at the center: |x| < 1.65, |z| < 0.41 mm
    let s = 0, s2 = 0, m = 0;
    for (let j = 0; j < nz; j++) {
      const z = Z0 + (nz - 1 - j + 0.5) * px;
      if (Math.abs(z) > 0.41) continue;
      for (let i = 0; i < nx; i++) {
        const x = X0 + (i + 0.5) * px;
        if (Math.abs(x) > 1.65) continue;
        const v = sl[j * nx + i]; s += v; s2 += v * v; m++;
      }
    }
    const mean = s / m;
    return [mean, Math.sqrt(Math.max(0, s2 / m - mean * mean))];
  }

  // ------------------------------------------------------------ layout
  const tabs = el("div", { class: "bp-tabs" }, root);
  const STEPS = ["1 · Send the shadows back", "2 · Sharpen", "3 · Fewer angles", "4 · Find your grain"];
  const tabEls = STEPS.map((s, i) => { const b = el("button", { class: "bp-tab", text: s }, tabs); b.onclick = () => go(i); return b; });
  const say = el("div", { class: "bp-say" }, root);
  const ctl = el("div", { class: "bp-ctl" }, root);
  const grid = el("div", { class: "bp-grid" }, root);
  const leftCol = el("div", { class: "bp-col" }, grid);
  const p1 = el("div", { class: "bp-p" }, leftCol);
  const h1 = el("div", { class: "bp-h" }, p1);
  const cv1 = el("canvas", { class: "bp-cv" }, p1);
  const p2 = el("div", { class: "bp-p" }, leftCol);
  const h2 = el("div", { class: "bp-h" }, p2);
  const cv2 = el("canvas", { class: "bp-cv" }, p2);
  const pr = el("div", { class: "bp-p bp-main" }, grid);
  const h3 = el("div", { class: "bp-h" }, pr);
  const wrap = el("div", { class: "bp-wrap" }, pr);
  const cv3 = el("canvas", { class: "bp-cv" }, wrap);
  const ov = el("canvas", { class: "bp-ov" }, wrap);
  const tip = el("div", { class: "bp-tip" }, wrap);
  const bar = el("div", { class: "bp-cbar" }, pr);
  const cards = el("div", { class: "bp-cards" }, pr);
  for (const cv of [cv3, ov]) { cv.width = nx; cv.height = nz; }

  let step = 0, k = 1, filter = "none", every = 1, playing = null, mark = model.get("mark") || null, last = null;

  function paint(cv, img, lo, hi) {
    cv.width = nx; cv.height = nz;
    const g = cv.getContext("2d"), d = g.createImageData(nx, nz);
    for (let q = 0; q < img.length; q++) {
      const [r, gg, b] = mag((img[q] - lo) / (hi - lo));
      d.data[4 * q] = r; d.data[4 * q + 1] = gg; d.data[4 * q + 2] = b; d.data[4 * q + 3] = 255;
    }
    g.putImageData(d, 0, 0);
  }
  function range(img) {
    const s = Array.from(img).sort((a, b) => a - b);
    return [s[Math.floor(0.01 * s.length)], s[Math.floor(0.995 * s.length)]];
  }
  function shadowPlot(cv, ai) {                              // the shadow −ln T at the angle ai, and its beam
    const W = 460, H = 150, g = cv.getContext("2d");
    cv.width = W; cv.height = H;
    g.fillStyle = TC("var(--w-plot)"); g.fillRect(0, 0, W, H);
    const p = P.none, off = ai * n;
    let hi = 0;
    for (let q = 0; q < A * n; q++) hi = Math.max(hi, p[q]);
    g.strokeStyle = TC("var(--w-grid)"); g.lineWidth = 1;
    for (let x = -4; x <= 4; x += 2) { const u = W / 2 + x / 5 * (W / 2 - 10); g.beginPath(); g.moveTo(u, 8); g.lineTo(u, H - 18); g.stroke(); }
    g.fillStyle = TC("var(--w-muted)"); g.font = "11px 'IBM Plex Mono', Consolas, monospace";
    for (let x = -4; x <= 4; x += 2) g.fillText(String(x), W / 2 + x / 5 * (W / 2 - 10) - 4, H - 4);
    g.strokeStyle = TC("var(--w-hl)"); g.lineWidth = 1.6; g.beginPath();
    for (let i = 0; i < n; i++) {
      const xm = (i - (n - 1) / 2) * px;
      if (Math.abs(xm) > 5) continue;
      const u = W / 2 + xm / 5 * (W / 2 - 10), v = H - 18 - p[off + i] / hi * (H - 34);
      if (Math.abs(xm + 5) < px) g.moveTo(u, v); else g.lineTo(u, v);
    }
    g.stroke();
  }
  function beamArrow(cv, ai, col) {                          // the direction the neutrons crossed the slice at θ
    const g = cv.getContext("2d"), a = c.angles[ai] * Math.PI / 180;
    // along a line of constant x' the direction is (−sin θ, cos θ) in (x, z); z up on the canvas
    const dx = -Math.sin(a), dz = Math.cos(a), cx = nx - 26, cy = nz - 22, L = 16;
    g.strokeStyle = col; g.fillStyle = col; g.lineWidth = 2.2;
    g.beginPath(); g.moveTo(cx - dx * L, cy + dz * L); g.lineTo(cx + dx * L, cy - dz * L); g.stroke();
    const hx = cx + dx * L, hy = cy - dz * L, ang = Math.atan2(-dz, dx);
    g.beginPath(); g.moveTo(hx, hy);
    g.lineTo(hx - 7 * Math.cos(ang - 0.45), hy - 7 * Math.sin(ang - 0.45));
    g.lineTo(hx - 7 * Math.cos(ang + 0.45), hy - 7 * Math.sin(ang + 0.45)); g.closePath(); g.fill();
    g.font = "bold 10px system-ui"; g.fillText("n", cx - dx * L - 10, cy + dz * L + 4);
  }
  function card(label, value, note, cls = "") {
    return `<div class="bp-card ${cls}"><div class="bp-cl">${label}</div><div class="bp-cv2">${value}</div><div class="bp-cn">${note}</div></div>`;
  }
  function used() { const out = []; for (let i = 0; i < A; i += every) out.push(i); return out; }

  // ------------------------------------------------------------ the steps
  const TXT = [
    `<b>Maja:</b> you have ${A} shadows of the piece, one every ${c.angles[1] - c.angles[0]}°. A dark spot in a shadow says only <i>"something along this line of the beam"</i>. So each shadow is spread back across the slice, along the path the neutrons took, and they are added: where the bands of all the angles cross, there is the grain. <b>Press ▶ and watch</b> the bands pile up one by one.`,
    `<b>Maja:</b> the grains are there, but blurred in a glow: each point became a star. Each shadow can go through a <b>filter</b> before it is spread back (the drawing above: the ramp adds negative dips beside every edge). <b>Try the three filters</b>: watch the edges of the piece, Σ of the matrix, and the noise.`,
    `<b>Maja:</b> each angle costs ${Math.round(c.t_image / 60)} minutes of beam. Could we take fewer? <b>Drop angles</b> and watch what appears in the slice.`,
    `<b>Maja:</b> your slice is at the height of the grain you followed in the sinogram. <b>Click on it</b> in the slice: where is it, and does it agree with what you found from its sine curve?`];
  ctl.innerHTML = "";
  const c1 = el("div", { class: "bp-row" }, ctl);
  const play = el("button", { class: "bp-play", text: "▶ Send them back" }, c1);
  el("span", { class: "bp-l", text: "Shadows added:" }, c1);
  const kIn = el("input", { type: "range", min: 1, max: A, step: 1, class: "bp-range" }, c1);
  const kLab = el("span", { class: "bp-v" }, c1);
  const c2 = el("div", { class: "bp-row" }, ctl);
  el("span", { class: "bp-l", text: "Filter:" }, c2);
  const fBtns = Object.keys(FNAME).map(f => { const b = el("button", { class: "bp-seg", text: FNAME[f] }, c2); b.onclick = () => { filter = f; draw(); }; return [f, b]; });
  const c3 = el("div", { class: "bp-row" }, ctl);
  el("span", { class: "bp-l", text: "Angles:" }, c3);
  const eBtns = [1, 3, 9].map(e => { const b = el("button", { class: "bp-seg" }, c3); b.onclick = () => { every = e; draw(); }; return [e, b]; });

  function preset(i) {                                       // what a step starts from
    step = i;
    if (i === 0) { filter = "none"; every = 1; }
    if (i === 1) { k = A; every = 1; if (filter === "none") filter = "none"; }
    if (i === 2) { k = A; filter = "ramp + Hamming window"; }
    if (i === 3) { k = A; every = 1; filter = "ramp + Hamming window"; }
  }
  function go(i) {
    if (playing) { clearInterval(playing); playing = null; }
    preset(i);
    model.set("step", i); model.save_changes();
    draw();
  }
  play.onclick = () => {
    if (playing) { clearInterval(playing); playing = null; draw(); return; }
    k = 0;
    playing = setInterval(() => {
      k += 1;
      if (k >= A) { k = A; clearInterval(playing); playing = null; }
      draw();
    }, Math.max(80, 11400 / A));      // about 11 s whatever the number of angles (380 ms for 30)
  };
  kIn.oninput = () => { k = +kIn.value; draw(); };

  function draw() {
    tabEls.forEach((b, i) => b.classList.toggle("on", i === step));
    say.innerHTML = TXT[step];
    c1.style.display = step === 0 ? "" : "none";
    c2.style.display = step === 1 ? "" : "none";
    c3.style.display = step === 2 ? "" : "none";
    play.textContent = playing ? "⏸ Stop" : "▶ Send them back";
    kIn.value = k; kLab.textContent = `${k} of ${A}`;
    fBtns.forEach(([f, b]) => b.classList.toggle("on", f === filter));
    eBtns.forEach(([e, b]) => {
      const m = Math.ceil(A / e);
      b.textContent = `${m} angles · ${(m * c.t_image / 3600).toFixed(1)} h of beam`;
      b.classList.toggle("on", e === every);
    });
    const idx = step === 0 ? Array.from({ length: Math.max(1, k) }, (_, i) => i) : used();
    const ai = idx[idx.length - 1];
    // left: in step 1 the shadow at θ and that shadow spread back; later the shadow and the sinogram
    p1.style.display = p2.style.display = step === 0 ? "" : "none";
    grid.classList.toggle("one", step !== 0);
    if (step === 0) {
      h1.textContent = `① The shadow at θ = ${c.angles[ai]}°`;
      shadowPlot(cv1, ai);
      h2.textContent = `② This shadow, spread back along the beam`;
      const s1 = smear("none", ai);
      const [lo1, hi1] = range(s1);
      paint(cv2, s1, lo1, hi1);
      beamArrow(cv2, ai, "#F2C230");          // (on the image: the yellow of the screens)
    }
    const sl = slice(filter, idx);
    last = sl;
    const fixed = filter !== "none";
    const [lo, hi] = fixed ? [0, c.vmax] : range(sl);
    paint(cv3, sl, lo, hi);
    h3.textContent = step === 0 ? `③ The sum: ${idx.length} of ${A} shadows spread back`
                    : `Your slice at y = ${c.y.toFixed(2)} mm (seen from above): ${idx.length} angles, ${FNAME[filter]}`;
    bar.innerHTML = `<span>${fixed ? "0" : "low"}</span><div class="bp-grad"></div><span>${fixed ? c.vmax.toFixed(1) + " cm⁻¹" : "high"}</span>` +
      `<span class="bp-u">${fixed ? "Σ (cm⁻¹)" : "not yet Σ: a blurred sum"}</span>`;
    const g = ov.getContext("2d");
    g.clearRect(0, 0, nx, nz);
    if (step === 0) beamArrow(ov, ai, "#F2C230");
    if (step === 3 && mark) {
      const u = (mark[0] - X0) / px, v = nz - (mark[1] - Z0) / px;
      g.strokeStyle = "#5FE0F0"; g.lineWidth = 1.5;
      g.beginPath(); g.arc(u, v, 7, 0, 2 * Math.PI); g.stroke();
      g.beginPath(); g.moveTo(u - 12, v); g.lineTo(u - 8, v); g.moveTo(u + 8, v); g.lineTo(u + 12, v);
      g.moveTo(u, v - 12); g.lineTo(u, v - 8); g.moveTo(u, v + 8); g.lineTo(u, v + 12); g.stroke();
    }
    // cards
    const [m, sd] = stats(sl);
    if (step === 0) cards.innerHTML = card("Shadows added", `${idx.length} / ${A}`, `the last one at θ = ${c.angles[ai]}°`) +
      card("What you see", idx.length < 4 ? "stripes" : idx.length < 12 ? "a star forms" : "the piece, blurred", "the lines cross at the grains");
    else if (step === 1) cards.innerHTML =
      card("Σ of the matrix (center)", fixed ? m.toFixed(3) + " cm⁻¹" : "—", fixed ? `the slabs of part 1: ${c.sigma_part1.toFixed(3)} cm⁻¹` : "no filter: not Σ yet", fixed && Math.abs(m - c.sigma_part1) < 0.08 ? "ok" : "") +
      card("Noise (std)", fixed ? sd.toFixed(3) + " cm⁻¹" : "—", "from pixel to pixel in the matrix") +
      card("Edges", filter === "none" ? "blurred" : "sharp", filter === "none" ? "each point is a star" : "the filter undid the star");
    else if (step === 2) cards.innerHTML =
      card("Angles", `${idx.length}`, `one every ${c.angles[1] * every - c.angles[0] * every}°`) +
      card("Beam time", `${(idx.length * c.t_image / 3600).toFixed(1)} h`, `${idx.length} × ${Math.round(c.t_image / 60)} min`, every === 1 ? "ok" : "") +
      card("Noise (std)", sd.toFixed(3) + " cm⁻¹", "in the matrix", "");
    else {
      const g4 = c.grain;
      cards.innerHTML = mark
        ? card("Your click", `x ${mark[0].toFixed(2)} · z ${mark[1].toFixed(2)} mm`, `Σ there: ${mark[2].toFixed(2)} cm⁻¹`, "ok") +
          (g4 ? card("From its sine curve (Q11)", `x ${g4[0].toFixed(2)} · z ${g4[1].toFixed(2)} mm`,
                     Math.hypot(mark[0] - g4[0], mark[1] - g4[1]) < 0.25 ? "the same grain: two ways, one place" : "not the same place: look again",
                     Math.hypot(mark[0] - g4[0], mark[1] - g4[1]) < 0.25 ? "ok" : "bad")
              : card("From its sine curve", "—", "answer Q11 above to compare"))
        : card("Your grain", "click on it", "the brightest small spot of the slice");
    }
  }
  // hover: Σ under the mouse; click in step 4: the grain
  function at(e) {
    const r = ov.getBoundingClientRect(), u = (e.clientX - r.left) / r.width * nx, v = (e.clientY - r.top) / r.height * nz;
    const i = Math.max(0, Math.min(nx - 1, Math.floor(u))), j = Math.max(0, Math.min(nz - 1, Math.floor(v)));
    return [X0 + (i + 0.5) * px, Z0 + (nz - 1 - j + 0.5) * px, last ? last[j * nx + i] : 0, e.clientX - r.left, e.clientY - r.top];
  }
  ov.addEventListener("mousemove", e => {
    const [x, z, s, u, v] = at(e);
    tip.style.display = "block"; tip.style.left = (u + 12) + "px"; tip.style.top = (v - 26) + "px";
    tip.textContent = `x ${x.toFixed(2)}  z ${z.toFixed(2)} mm` + (filter !== "none" ? `  ·  Σ ${s.toFixed(2)} cm⁻¹` : "");
  });
  ov.addEventListener("mouseleave", () => { tip.style.display = "none"; });
  ov.addEventListener("click", e => {
    if (step !== 3) return;
    const [x, z, s] = at(e);
    mark = [+x.toFixed(3), +z.toFixed(3), +s.toFixed(3)];
    model.set("mark", mark); model.save_changes();
    draw();
  });
  go(model.get("step") || 0);
  ON_THEME.add(draw);
  const off = steadyTabs(root, TXT.length, (i) => { preset(i); draw(); },
    () => { const s = [step, k, every, filter]; return () => { [step, k, every, filter] = s; draw(); }; });
  return () => { ON_THEME.delete(draw); off(); };
}

export default { render };
