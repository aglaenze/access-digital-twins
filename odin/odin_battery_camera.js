// The camera bench of the battery modules (experiments/battery_operando, module 2, kit.camera_bench): which camera,
// pinhole and exposure show the lithium across the 0.4 mm electrode? The true profile of the change of attenuation
// at a time of the cycle (the twin's model of the cell), blurred by the setup (pinhole l·D/L and scintillator, as the
// twin's camera), averaged over each row of pixels, with the noise measured on pairs of the twin's images
// (calib.json). The student sets pixels, pinhole, exposure and the time; three gauges say what the setup gives; the
// student keeps a setup ("chosen" in the state). Model "state": pixels, D, t (s), time (h), chosen.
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
function gauss(seed) { let s = seed >>> 0; const r = () => { s = (s * 1664525 + 1013904223) >>> 0; return (s + 0.5) / 4294967296; }; return () => Math.sqrt(-2 * Math.log(r())) * Math.cos(2 * Math.PI * r()); }

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ pixels: 128, D: 30, t: 120, time: 10, chosen: null }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The camera bench · can this setup see the lithium across 0.4 mm?" }, root);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);
  const pL = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The profile across the electrode, as this setup would give it" }, pL);
  const todo = el("div", { class: "stl-todo" }, pL);
  const g = sv("svg", { viewBox: "0 0 620 300", class: "stl-svg" }, pL);
  el("div", { class: "stl-cap", html: "Dashed: the true change of attenuation Δμ across the depth y at this time of the cycle (the twin's model of the cell). Dots: what one image gives, row of pixels by row of pixels, each the mean over ±" + c.band + " mm along the layers, with its noise (bars: ± one standard deviation)." }, pL);

  const pR = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The setup" }, pR);
  const seg = (label, opts, key, fmt) => {
    const r = el("div", { class: "stl-row" }, pR); el("span", { class: "stl-l", text: label }, r);
    const bs = opts.map((v) => { const b = el("button", { class: "stl-seg", text: fmt(v) }, r); b.onclick = () => { st[key] = v; save(); draw(); }; return [v, b]; });
    return () => bs.forEach(([v, b]) => b.classList.toggle("on", st[key] === v));
  };
  const u1 = seg("camera", [128, 512], "pixels", (v) => v === 128 ? "128 px of 110 µm" : "512 px of 27.5 µm");
  const u2 = seg("pinhole D", [10, 30], "D", (v) => `${v} mm`);
  const rT = el("div", { class: "stl-row" }, pR); el("span", { class: "stl-l", text: "exposure" }, rT);
  const tS = el("input", { type: "range", min: "1", max: "3.3", step: "0.01", value: String(Math.log10(st.t)), class: "stl-range" }, rT);
  const tV = el("b", { class: "stl-v" }, rT);
  const rH = el("div", { class: "stl-row" }, pR); el("span", { class: "stl-l", text: "time of the cycle" }, rH);
  const hb = Object.keys(c.prof).map((k) => { const b = el("button", { class: "stl-seg", text: `${(+k).toFixed(0)} h` }, rH); b.onclick = () => { st.time = +k; save(); draw(); }; return [+k, b]; });
  const gauges = el("div", {}, pR);
  const keep = el("button", { class: "stl-go", text: "Keep this setup for the film" }, pR);
  const fb = el("div", { class: "stl-fb" }, pR);

  function cam() { return c.cams[`${st.pixels}_${st.D}`]; }
  function draw() {
    u1(); u2(); hb.forEach(([v, b]) => b.classList.toggle("on", st.time === v));
    tV.textContent = st.t >= 60 ? `${(st.t / 60).toFixed(st.t < 600 ? 1 : 0)} min` : `${st.t.toFixed(0)} s`;
    const k = cam();
    const pix = k.pix_mm, blur = k.blur_um / 1000;              // mm; blur: standard deviation of the Gaussian
    const ys = c.y, prof = c.prof[String(st.time.toFixed(1))] || c.prof[Object.keys(c.prof)[0]];
    // blur the true profile, then average over each row of pixels
    const dy = ys[1] - ys[0], half = Math.ceil(3 * blur / dy);
    const bl = ys.map((_, i) => { let s = 0, w = 0; for (let j = -half; j <= half; j++) { const q = i + j; if (q < 0 || q >= ys.length) continue; const ww = Math.exp(-0.5 * (j * dy / blur) ** 2); s += ww * prof[q]; w += ww; } return s / w; });
    const ncol = 2 * c.band / pix;
    const sig = k.sig_pix_120 * Math.sqrt(120 / st.t) / Math.sqrt(ncol);
    const rnd = gauss(st.pixels * 7 + st.D * 13 + Math.round(st.t) + st.time * 101);
    const rows = [];
    for (let y0 = -0.6 + ((0.6 % pix) + pix) % pix - pix; y0 < 1.0; y0 += pix) {
      let s = 0, n = 0; ys.forEach((y, i) => { if (y >= y0 && y < y0 + pix) { s += bl[i]; n++; } });
      if (n) rows.push([y0 + pix / 2, s / n + sig * rnd()]);
    }
    g.innerHTML = "";
    const o = { L: 56, R: 600, T: 16, B: 236, x0: -0.6, x1: 1.0, y0: -0.2, y1: 1.4, xt: [-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0], yt: [0, 0.4, 0.8, 1.2], xl: "y, depth from the separator (mm)", yl: "Δμ (cm⁻¹)", fx: (v) => v.toFixed(1), fy: (v) => v.toFixed(1) };
    const { X, Y } = frame(g, o);
    sv("rect", { x: X(c.electrode[0]), y: o.T, width: X(c.electrode[1]) - X(c.electrode[0]), height: o.B - o.T, fill: "var(--w-orange)", opacity: 0.12 }, g);
    sv("text", { x: X(0.2), y: o.T + 14, "text-anchor": "middle", class: "stl-t", text: "graphite electrode" }, g);
    sv("text", { x: X(-0.35), y: o.T + 14, "text-anchor": "middle", class: "stl-t", text: "separator, lithium" }, g);
    sv("text", { x: X(0.72), y: o.T + 14, "text-anchor": "middle", class: "stl-t", text: "steel collector" }, g);
    let d = ""; ys.forEach((y, i) => { d += (d ? " L" : "M") + `${X(y).toFixed(1)} ${Y(prof[i]).toFixed(1)}`; });
    sv("path", { d, fill: "none", stroke: "var(--w-muted)", "stroke-dasharray": "5 3", "stroke-width": 1.4 }, g);
    for (const [y, v] of rows) {
      sv("line", { x1: X(y), x2: X(y), y1: Y(v - sig), y2: Y(v + sig), stroke: "var(--w-red)", "stroke-width": 1 }, g);
      sv("circle", { cx: X(y), cy: Y(v), r: st.pixels === 512 ? 2.6 : 4, fill: "var(--w-red)" }, g);
    }
    // gauges
    const nAcross = (c.electrode[1] - c.electrode[0]) / pix, dx = st.t / 3600 / c.crate;
    const inEl = rows.filter(([y]) => y > 0 && y < 0.4);
    const near = inEl.length ? inEl[0][1] : 0, far = inEl.length ? inEl[inEl.length - 1][1] : 0;
    const okP = nAcross >= 8, okB = 2.355 * blur <= 0.1, okN = sig <= 0.03, okM = dx <= 0.01;
    // the gauges say only whether each condition holds: the numbers behind them are the student's to compute (Q1 to Q3)
    const gauge = (ok, u, cap) => `<div class="stl-gauge ${ok ? "ok" : "no"}"><span class="n">${ok ? "✓" : "✗"}</span> <span class="u">${u}</span><div class="c">${cap}</div></div>`;
    gauges.innerHTML =
      gauge(okP, "at least 8 pixels across the electrode", "a gradient needs several points inside the 0.40 mm layer") +
      gauge(okB, "blur below 0.1 mm (full width)", "the pinhole and the scintillator together") +
      gauge(okN, `noise of a row below 0.03 cm⁻¹ (now ${sig.toFixed(3)} cm⁻¹)`, "it falls as 1/√(exposure), and with more pixels along the layers") +
      gauge(okM, "x gains less than 0.01 during one image", "the electrode must not change while the image is taken");
    const all = okP && okB && okN && okM;
    keep.disabled = !all;
    if (!st.chosen) todo.innerHTML = "<b>Find a setup</b> that shows how the lithium is spread <b>inside</b> the electrode: try both cameras, both pinholes, short and long exposures. The four gauges turn green when it works.";
    else todo.innerHTML = `You kept <b>${st.chosen.pixels} pixels, pinhole ${st.chosen.D} mm, ${st.chosen.t.toFixed(0)} s</b>. Use it in the camera room below.`;
    fb.className = "stl-fb " + (all ? "ok" : "");
    fb.innerHTML = all ? "The points inside the electrode follow the dashed profile: the gradient stands out of the noise."
      : (!okP ? "Too few points inside the electrode: the gradient is lost in one or two pixels." : !okB ? "The blur smears the profile over the whole electrode: a smaller pinhole makes it sharper (and darker)." : !okN ? "Too noisy: count longer, or average more pixels." : "The cell changes during the image: shorter exposures.");
  }
  tS.oninput = () => { st.t = Math.round(10 ** +tS.value); draw(); };
  tS.onchange = save;
  keep.onclick = () => { st.chosen = { pixels: st.pixels, D: st.D, t: st.t }; save(); draw(); };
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
