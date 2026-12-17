// The analysis bench of a beamtime on ODIN (odin_analysis.py; free_beamtime_page step "Analyze", her request of
// 2026-12-15: every big step of the modules of the meteorite possible in a beamtime, without code). Tabs:
//   Images      the transmission of a camera image; a box (mean, scatter, error of the mean, −ln T, Σ for a thickness
//               L), a line (profile; an edge fitted on it: its blur, the FWHM of an error function);
//   Tomography  a series rebuilt; a horizontal and a vertical slice; a ball measures Σ, the matrix around, the ratio,
//               the excess summed; kept as cards; a line across an edge of a slice: the blur of the tomography;
//   Wavelength  a histogram image of the Timepix3 and its open beam: −ln T(λ) in two boxes and their ratio;
//   Kept        what was kept, for the answer.
// Python computes the heavy parts (model "request" -> "result"); the boxes, lines and fits are computed here.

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
  if (parent) parent.appendChild(e);
  return e;
}
const f32 = (b64) => { const s = atob(b64), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return new Float32Array(u.buffer); };
const fmt = (v, d = 3) => (v == null || !isFinite(v)) ? "–" : Math.abs(v) >= 1000 || (Math.abs(v) < 0.001 && v !== 0) ? v.toExponential(2) : v.toPrecision(d);
function erfc(x) {                                   // Abramowitz-Stegun 7.1.26
  const z = Math.abs(x), t = 1 / (1 + 0.3275911 * z);
  const y = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * Math.exp(-z * z);
  return x >= 0 ? y : 2 - y;
}
// a colormap (magma-like) and gray
const MAGMA = [[0, 0, 4], [40, 11, 84], [101, 21, 110], [159, 42, 99], [212, 72, 66], [245, 125, 21], [250, 193, 39], [252, 253, 191]];
function color(t, map) {
  t = Math.min(1, Math.max(0, t));
  if (map === "gray") { const g = Math.round(255 * t); return [g, g, g]; }
  const x = t * (MAGMA.length - 1), i = Math.min(MAGMA.length - 2, Math.floor(x)), f = x - i;
  return MAGMA[i].map((a, k) => Math.round(a + (MAGMA[i + 1][k] - a) * f));
}
function pct(arr, p) { const a = Array.from(arr).filter(isFinite).sort((x, y) => x - y); return a.length ? a[Math.min(a.length - 1, Math.floor(p * a.length))] : 0; }

// ------------------------------------------------------------------------------------------------- an image viewer
// data[r * nc + c]; field [x0, x1, y0, y1] (mm): column c -> x, row r -> y (drawn with y up). Tools: box, line, point.
function viewer(parent, opts = {}) {
  const wrap = el("div", { class: "ab-view" }, parent);
  const cv = el("canvas", {}, wrap);
  const ov = sv("svg", { class: "ab-ov", preserveAspectRatio: "none" }, wrap);
  const V = { data: null, nr: 0, nc: 0, field: [0, 1, 0, 1], map: opts.map || "gray", lo: 0, hi: 1, tool: "box", onBox: null, onLine: null, onPoint: null, marks: [] };
  V.set = (data, nr, nc, field, lo, hi) => {
    Object.assign(V, { data, nr, nc, field });
    V.lo = lo != null ? lo : pct(data, 0.01); V.hi = hi != null ? hi : pct(data, 0.995);
    cv.width = nc; cv.height = nr;
    wrap.style.aspectRatio = String((field[1] - field[0]) / (field[3] - field[2]) || 1);
    ov.setAttribute("viewBox", `0 0 ${nc} ${nr}`);
    V.paint();
  };
  V.paint = () => {
    if (!V.data) return;
    const ctx = cv.getContext("2d"), im = ctx.createImageData(V.nc, V.nr), d = V.data, span = (V.hi - V.lo) || 1;
    for (let r = 0; r < V.nr; r++) for (let c = 0; c < V.nc; c++) {
      const [R, G, B] = color((d[r * V.nc + c] - V.lo) / span, V.map), k = ((V.nr - 1 - r) * V.nc + c) * 4;
      im.data[k] = R; im.data[k + 1] = G; im.data[k + 2] = B; im.data[k + 3] = 255;
    }
    ctx.putImageData(im, 0, 0);
  };
  V.mm = (c, r) => [V.field[0] + (c + 0.5) / V.nc * (V.field[1] - V.field[0]), V.field[2] + (r + 0.5) / V.nr * (V.field[3] - V.field[2])];
  V.px = (x, y) => [(x - V.field[0]) / (V.field[1] - V.field[0]) * V.nc - 0.5, (y - V.field[2]) / (V.field[3] - V.field[2]) * V.nr - 0.5];
  const sy = (r) => V.nr - 1 - r + 0.5, sx = (c) => c + 0.5;          // data pixel -> overlay coordinates
  const at = (ev) => { const b = ov.getBoundingClientRect(); return [(ev.clientX - b.left) / b.width * V.nc - 0.5, V.nr - 1 - ((ev.clientY - b.top) / b.height * V.nr - 0.5)]; };
  let start = null, shape = null;
  ov.addEventListener("pointerdown", (ev) => {
    if (!V.data) return;
    const p = at(ev);
    if (V.tool === "point") { V.onPoint && V.onPoint(V.mm(p[0], p[1]), p); return; }
    start = p; ov.setPointerCapture(ev.pointerId);
    shape && shape.remove();
    shape = V.tool === "box" ? sv("rect", { class: "ab-box" }, ov) : sv("line", { class: "ab-line" }, ov);
  });
  ov.addEventListener("pointermove", (ev) => {
    if (!start || !shape) return;
    const p = at(ev);
    if (V.tool === "box") {
      const c0 = Math.min(start[0], p[0]), c1 = Math.max(start[0], p[0]), r0 = Math.min(start[1], p[1]), r1 = Math.max(start[1], p[1]);
      Object.entries({ x: sx(c0) - 0.5, y: sy(r1) - 0.5, width: c1 - c0 + 1, height: r1 - r0 + 1 }).forEach(([k, v]) => shape.setAttribute(k, v));
    } else Object.entries({ x1: sx(start[0]), y1: sy(start[1]), x2: sx(p[0]), y2: sy(p[1]) }).forEach(([k, v]) => shape.setAttribute(k, v));
  });
  ov.addEventListener("pointerup", (ev) => {
    if (!start) return;
    const p = at(ev), s = start; start = null;
    if (V.tool === "box") {
      const c0 = Math.max(0, Math.round(Math.min(s[0], p[0]))), c1 = Math.min(V.nc - 1, Math.round(Math.max(s[0], p[0])));
      const r0 = Math.max(0, Math.round(Math.min(s[1], p[1]))), r1 = Math.min(V.nr - 1, Math.round(Math.max(s[1], p[1])));
      if (c1 >= c0 && r1 >= r0) V.onBox && V.onBox(c0, r0, c1, r1);
    } else if (Math.hypot(p[0] - s[0], p[1] - s[1]) > 2) V.onLine && V.onLine(s, p);
  });
  // marks drawn by the tabs (a cross, a ball, kept boxes): [{kind, ...}] in data pixels
  V.mark = (list) => {
    ov.querySelectorAll(".ab-mk").forEach((e) => e.remove());
    for (const m of list) {
      if (m.kind === "cross") {
        sv("line", { class: "ab-mk ab-cross", x1: 0, x2: V.nc, y1: sy(m.r), y2: sy(m.r) }, ov);
        sv("line", { class: "ab-mk ab-cross", y1: 0, y2: V.nr, x1: sx(m.c), x2: sx(m.c) }, ov);
        if (m.rad) sv("circle", { class: "ab-mk ab-ball", cx: sx(m.c), cy: sy(m.r), r: m.rad }, ov);
      } else if (m.kind === "box") {
        sv("rect", { class: "ab-mk ab-kbox", x: m.c0, y: sy(m.r1) - 0.5, width: m.c1 - m.c0 + 1, height: m.r1 - m.r0 + 1, stroke: m.color || "var(--w-hl)" }, ov);
      }
    }
  };
  V.clearShape = () => { shape && shape.remove(); shape = null; };
  return V;
}

// statistics of a box of a viewer
function boxStats(V, c0, r0, c1, r1) {
  let n = 0, s = 0, s2 = 0;
  for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) { const v = V.data[r * V.nc + c]; if (isFinite(v)) { n++; s += v; s2 += v * v; } }
  const mean = s / n, sd = Math.sqrt(Math.max(0, (s2 - n * mean * mean) / Math.max(1, n - 1)));
  return { n, mean, sd, err: sd / Math.sqrt(n) };
}
// a profile along a line, averaged over a band of ±hw pixels across it
function profile(V, a, b, hw) {
  const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(2, Math.round(L)), ux = (b[0] - a[0]) / L, uy = (b[1] - a[1]) / L;
  const pxmm = (V.field[1] - V.field[0]) / V.nc, out = [];
  for (let k = 0; k <= n; k++) {
    const c = a[0] + ux * L * k / n, r = a[1] + uy * L * k / n;
    let s = 0, m = 0;
    for (let j = -hw; j <= hw; j++) {
      const cc = Math.round(c - uy * j), rr = Math.round(r + ux * j);
      if (cc >= 0 && cc < V.nc && rr >= 0 && rr < V.nr) { const v = V.data[rr * V.nc + cc]; if (isFinite(v)) { s += v; m++; } }
    }
    out.push([L * k / n * pxmm, m ? s / m : NaN]);
  }
  return out;
}
// an edge: p(s) = a + h·½·erfc((s − s0) / (√2 σ)); s0 and σ on a grid, a and h by least squares. FWHM = 2.355 σ.
function fitEdge(pts) {
  const P = pts.filter((p) => isFinite(p[1]));
  if (P.length < 6) return null;
  const smax = P[P.length - 1][0];
  let best = null;
  for (let i = 1; i < 120; i++) {
    const s0 = smax * i / 120;
    for (let j = 1; j <= 60; j++) {
      const sg = smax * 0.25 * Math.pow(j / 60, 2) + 1e-4;
      let n = 0, sx = 0, sy = 0, sxx = 0, sxy = 0;
      for (const [s, y] of P) { const x = 0.5 * erfc((s - s0) / (Math.SQRT2 * sg)); n++; sx += x; sy += y; sxx += x * x; sxy += x * y; }
      const det = n * sxx - sx * sx; if (Math.abs(det) < 1e-12) continue;
      const h = (n * sxy - sx * sy) / det, a = (sy - h * sx) / n;
      let chi = 0; for (const [s, y] of P) { const r = y - a - h * 0.5 * erfc((s - s0) / (Math.SQRT2 * sg)); chi += r * r; }
      if (!best || chi < best.chi) best = { s0, sg, a, h, chi };
    }
  }
  if (best) { best.fwhm = 2.3548 * best.sg; best.rms = Math.sqrt(best.chi / P.length); }
  return best;
}
// a small line plot
function plot(parent, series, o = {}) {
  const W = o.w || 420, H = o.h || 200, L = 66, R = 12, T = 12, B = 38;
  const g = sv("svg", { viewBox: `0 0 ${W} ${H}`, class: "ab-plot" }, parent);
  const all = series.flatMap((s) => s.pts.filter((p) => isFinite(p[1])));
  if (!all.length) return g;
  let x0 = o.x0 ?? Math.min(...all.map((p) => p[0])), x1 = o.x1 ?? Math.max(...all.map((p) => p[0]));
  let y0 = o.y0 ?? Math.min(...all.map((p) => p[1] - (p[2] || 0))), y1 = o.y1 ?? Math.max(...all.map((p) => p[1] + (p[2] || 0)));
  if (o.zero) { y0 = Math.min(0, y0); }
  const pad = (y1 - y0) * 0.08 || 0.1; y0 -= o.zero && y0 === 0 ? 0 : pad; y1 += pad;
  if (x1 === x0) x1 = x0 + 1;
  const X = (x) => L + (W - L - R) * (x - x0) / (x1 - x0), Y = (y) => T + (H - T - B) * (1 - (y - y0) / (y1 - y0));
  for (let k = 0; k <= 4; k++) {
    const y = y0 + (y1 - y0) * k / 4;
    sv("line", { x1: L, x2: W - R, y1: Y(y), y2: Y(y), class: "ab-grid" }, g);
    sv("text", { x: L - 6, y: Y(y) + 4, "text-anchor": "end", class: "ab-tk", text: fmt(y, 3) }, g);
  }
  for (let k = 0; k <= 4; k++) { const x = x0 + (x1 - x0) * k / 4; sv("text", { x: X(x), y: H - B + 16, "text-anchor": "middle", class: "ab-tk", text: fmt(x, 3) }, g); }
  if (o.zero && y0 < 0 && y1 > 0) sv("line", { x1: L, x2: W - R, y1: Y(0), y2: Y(0), class: "ab-zero" }, g);
  sv("text", { x: (L + W - R) / 2, y: H - 4, "text-anchor": "middle", class: "ab-ax", text: o.xl || "" }, g);
  sv("text", { x: 12, y: (T + H - B) / 2, "text-anchor": "middle", class: "ab-ax", transform: `rotate(-90 12 ${(T + H - B) / 2})`, text: o.yl || "" }, g);
  for (const s of series) {
    const pts = s.pts.filter((p) => isFinite(p[1]));
    if (s.line !== false) sv("path", { d: pts.map((p, k) => (k ? "L" : "M") + X(p[0]).toFixed(1) + " " + Y(p[1]).toFixed(1)).join(""), fill: "none", stroke: s.color, "stroke-width": s.width || 1.6, "stroke-dasharray": s.dash || "" }, g);
    if (s.dots) for (const p of pts) {
      if (p[2]) sv("line", { x1: X(p[0]), x2: X(p[0]), y1: Y(p[1] - p[2]), y2: Y(p[1] + p[2]), stroke: s.color, "stroke-width": 1 }, g);
      sv("circle", { cx: X(p[0]), cy: Y(p[1]), r: 2.6, fill: s.color }, g);
    }
  }
  if (series.some((s) => s.name)) {
    let x = L + 6;
    for (const s of series.filter((s) => s.name)) { sv("rect", { x, y: T + 2, width: 10, height: 3, fill: s.color }, g); const t = sv("text", { x: x + 14, y: T + 8, class: "ab-tk", text: s.name }, g); x += 22 + s.name.length * 6.2; }
  }
  return g;
}

function render({ model, el: root }) {
  root.classList.add("ab");
  const tabsBar = el("div", { class: "ab-tabs" }, root);
  const busy = el("div", { class: "ab-busy" }, root);
  const panes = {}, tabs = {};
  const NAMES = [["img", "Images: transmission, boxes, edges"], ["tomo", "Tomography: slices, Σ in a ball"], ["tof", "Wavelength: Σ(λ) in two boxes"], ["kept", "What you kept"]];
  for (const [k, label] of NAMES) {
    tabs[k] = el("button", { class: "ab-tab", type: "button", text: label }, tabsBar);
    panes[k] = el("div", { class: "ab-pane" }, root);
    tabs[k].onclick = () => show(k);
  }
  function show(k) { for (const [j] of NAMES) { tabs[j].classList.toggle("on", j === k); panes[j].style.display = j === k ? "" : "none"; } if (k === "kept") drawKept(); }
  let rid = 0;
  const pending = {};
  function ask(rq, cb) { rid += 1; pending[rid] = cb; model.set("request", Object.assign({}, rq, { rid, n: Date.now() })); model.save_changes(); }
  model.on("change:result", () => {
    const r = model.get("result") || {};
    const cb = pending[r.rid]; delete pending[r.rid];
    if (r.kind === "error") { busy.innerHTML = `<b>Not possible:</b> ${r.text}`; busy.className = "ab-busy err"; return; }
    busy.className = "ab-busy"; busy.innerHTML = "";
    cb && cb(r);
  });
  model.on("change:busy", () => { const b = model.get("busy"); if (b) { busy.className = "ab-busy on"; busy.textContent = b; } });
  const files = () => model.get("files") || {};
  function keep(item) { const k = (model.get("kept") || []).slice(); k.push(Object.assign({ at: new Date().toTimeString().slice(0, 5) }, item)); model.set("kept", k); model.save_changes(); }
  function select(parent, label, opts, value) {
    const row = el("label", { class: "ab-sel" }, parent);
    el("span", { text: label }, row);
    const s = el("select", {}, row);
    for (const [v, t] of opts) { const o = el("option", { value: v, text: t }, s); if (v === value) o.selected = true; }
    return s;
  }
  // the open beam and the dark proposed: the newest taken with the same camera (pixels) as the image
  function match(sO, sD, refs, px) {
    const o = refs.find((m) => m.role === "open beam" && m.px === px), d = refs.find((m) => m.role === "dark" && m.px === px);
    if (o) sO.value = o.name;
    sD.value = d ? d.name : "";
  }
  const fileLabel = (m) => `${m.name.replace(/^odin_0*/, "#").replace(".nxs", "")} · ${m.title || "(no title)"} · ${m.px} px · ${m.t} s`;
  const refresh = el("button", { class: "ab-btn ab-refresh", type: "button", text: "↻ Refresh the list of files" }, tabsBar);
  refresh.onclick = () => { ask({ kind: "files" }); };
  model.on("change:files", () => { buildImg(); buildTomo(); buildTof(); });

  // ---------------------------------------------------------------------------------------------------- Images
  function buildImg() {
    const p = panes.img; p.innerHTML = "";
    const F = files(), imgs = F.images || [], refs = F.refs || [];
    el("div", { class: "ab-note", html: "The transmission of an image: <b>T = (I − dark) / (open beam − dark)</b>, each divided by its exposure. Choose the three images (taken with the same camera), then <b>Make T</b>." }, p);
    const row = el("div", { class: "ab-row" }, p);
    const sS = select(row, "Image", imgs.filter((m) => m.role === "sample").map((m) => [m.name, fileLabel(m)]));
    const sO = select(row, "Open beam", refs.filter((m) => m.role === "open beam").map((m) => [m.name, fileLabel(m)]));
    const sD = select(row, "Dark", [["", "(none)"]].concat(refs.filter((m) => m.role === "dark").map((m) => [m.name, fileLabel(m)])));
    const pxOf = (name) => ((imgs.concat(refs)).find((m) => m.name === name) || {}).px;
    sS.onchange = () => match(sO, sD, refs, pxOf(sS.value)); match(sO, sD, refs, pxOf(sS.value));
    const go = el("button", { class: "ab-btn ab-go", type: "button", text: "Make T" }, row);
    const grid = el("div", { class: "ab-two" }, p);
    const left = el("div", {}, grid), right = el("div", { class: "ab-side" }, grid);
    const V = viewer(left, { map: "gray" });
    const scale = el("div", { class: "ab-note" }, left);
    const toolRow = el("div", { class: "ab-row" }, right);
    const tb = el("button", { class: "ab-btn on", type: "button", text: "▭ Box" }, toolRow);
    const tl = el("button", { class: "ab-btn", type: "button", text: "╱ Line (profile, edge)" }, toolRow);
    tb.onclick = () => { V.tool = "box"; tb.classList.add("on"); tl.classList.remove("on"); };
    tl.onclick = () => { V.tool = "line"; tl.classList.add("on"); tb.classList.remove("on"); };
    const Lrow = el("label", { class: "ab-sel" }, right);
    el("span", { text: "Thickness L crossed (mm)" }, Lrow);
    const Lin = el("input", { type: "number", step: "0.1", min: "0", value: "2" }, Lrow);
    const out = el("div", { class: "ab-out" }, right);
    el("div", { class: "ab-note", text: "Drag a box on the image: what it holds. Drag a line across an edge: the profile, and the edge fitted." }, out);
    let title = "", last = null;
    go.onclick = () => {
      if (!sS.value || !sO.value) { busy.className = "ab-busy err"; busy.innerHTML = "Choose an image and an open beam."; return; }
      busy.className = "ab-busy on"; busy.textContent = "Making T...";
      ask({ kind: "T", sample: sS.value, open: sO.value, dark: sD.value }, (r) => {
        const T = f32(r.T); title = r.title;
        V.set(T, r.n, r.n, r.field);
        scale.innerHTML = `T of <b>${r.title}</b>, ${r.n} × ${r.n} pixels of ${fmt((r.field[1] - r.field[0]) / r.n * 1000, 3)} µm. Gray scale: T from ${fmt(V.lo, 3)} (black) to ${fmt(V.hi, 3)} (white), the darkest and brightest pixels left out.`;
      });
    };
    V.onBox = (c0, r0, c1, r1) => {
      const s = boxStats(V, c0, r0, c1, r1), L = parseFloat(Lin.value), mu = -Math.log(s.mean);
      const sig = L > 0 ? mu / (L / 10) : NaN, sigErr = L > 0 ? s.err / s.mean / (L / 10) : NaN;
      last = { what: `Box on ${title}`, text: `T = ${fmt(s.mean, 4)} ± ${fmt(s.err, 2)} (${s.n} pixels, scatter of one pixel ${fmt(s.sd, 3)}); −ln T = ${fmt(mu, 4)}` + (L > 0 ? `; Σ = −ln T / L = ${fmt(sig, 4)} ± ${fmt(sigErr, 2)} cm⁻¹ for L = ${L} mm` : "") };
      out.innerHTML = "";
      el("div", { class: "ab-res", html: `<table>
        <tr><td>pixels in the box</td><td><b>${s.n}</b></td></tr>
        <tr><td>mean T</td><td><b>${fmt(s.mean, 4)}</b></td></tr>
        <tr><td>scatter of one pixel σ</td><td>${fmt(s.sd, 3)} <span class="ab-m">(${fmt(100 * s.sd / s.mean, 2)} % of T)</span></td></tr>
        <tr><td>error of the mean σ / √N</td><td>${fmt(s.err, 2)}</td></tr>
        <tr><td>−ln T</td><td><b>${fmt(mu, 4)}</b></td></tr>
        ${L > 0 ? `<tr><td>Σ = −ln T / L (L = ${L} mm)</td><td><b>${fmt(sig, 4)}</b> ± ${fmt(sigErr, 2)} cm⁻¹</td></tr>` : ""}</table>` }, out);
      const k = el("button", { class: "ab-btn", type: "button", text: "＋ Keep this result" }, out);
      k.onclick = () => { keep(last); k.textContent = "Kept"; k.disabled = true; };
    };
    V.onLine = (a, b) => lineTool(V, a, b, out, `T of ${title}`, "T");
  }

  // a line: its profile, and an edge fitted on it (shared by Images and Tomography)
  function lineTool(V, a, b, out, what, ylab) {
    out.innerHTML = "";
    const hwRow = el("label", { class: "ab-sel" }, out);
    el("span", { text: "Band across the line (pixels on each side)" }, hwRow);
    const hw = el("input", { type: "number", min: "0", max: "20", step: "1", value: "3" }, hwRow);
    const box = el("div", {}, out);
    function draw() {
      box.innerHTML = "";
      const pts = profile(V, a, b, parseInt(hw.value) || 0);
      const fit = fitEdge(pts);
      const ser = [{ pts, color: "var(--w-red)", dots: true, line: false, name: "measured" }];
      if (fit) ser.push({ pts: pts.map(([s]) => [s, fit.a + fit.h * 0.5 * erfc((s - fit.s0) / (Math.SQRT2 * fit.sg))]), color: "var(--w-cyan)", name: "edge fitted" });
      plot(box, ser, { xl: "distance along the line (mm)", yl: ylab });
      if (fit) {
        const txt = `edge at ${fmt(fit.s0, 3)} mm along the line, step ${fmt(fit.h, 3)}, blur b (FWHM) = ${fmt(1000 * fit.fwhm, 3)} µm (σ = ${fmt(1000 * fit.sg, 3)} µm; scatter around the fit ${fmt(fit.rms, 2)})`;
        el("div", { class: "ab-res", html: `Edge fitted (an error function): blur <b>b = ${fmt(1000 * fit.fwhm, 3)} µm</b> (FWHM; σ = ${fmt(1000 * fit.sg, 3)} µm), step ${fmt(fit.h, 3)}, edge at ${fmt(fit.s0, 3)} mm along the line.<br><span class="ab-m">Check that the line crosses one edge only, square to it; a wider band averages more pixels (less noise).</span>` }, box);
        const k = el("button", { class: "ab-btn", type: "button", text: "＋ Keep this result" }, box);
        k.onclick = () => { keep({ what: `Edge on ${what}`, text: txt }); k.textContent = "Kept"; k.disabled = true; };
      }
    }
    hw.oninput = draw;
    draw();
  }

  // ---------------------------------------------------------------------------------------------------- Tomography
  let T = null;                   // the tomography rebuilt: {key, open, dark, n, pixel, half}
  function buildTomo() {
    const p = panes.tomo; p.innerHTML = "";
    const F = files(), tomos = F.tomos || [], refs = F.refs || [];
    el("div", { class: "ab-note", html: "A tomography: the projections of one title over 180°, rebuilt by <b>filtered back-projection</b> with its open beam and dark (same camera). Then the slices: click to place the cross, measure Σ in a ball around it." }, p);
    const row = el("div", { class: "ab-row" }, p);
    const sT = select(row, "Projections", tomos.map((m) => [m.key, `${m.title} · ${m.n} angles · ${m.px} px · ${m.t} s each`]));
    const sO = select(row, "Open beam", refs.filter((m) => m.role === "open beam").map((m) => [m.name, fileLabel(m)]));
    const sD = select(row, "Dark", [["", "(none)"]].concat(refs.filter((m) => m.role === "dark").map((m) => [m.name, fileLabel(m)])));
    const pxT = () => ((tomos.find((m) => m.key === sT.value)) || {}).px;
    sT.onchange = () => match(sO, sD, refs, pxT()); match(sO, sD, refs, pxT());
    const go = el("button", { class: "ab-btn ab-go", type: "button", text: "Rebuild" }, row);
    const body = el("div", {}, p);
    go.onclick = () => {
      if (!sT.value || !sO.value) { busy.className = "ab-busy err"; busy.innerHTML = "Choose the projections and an open beam."; return; }
      ask({ kind: "tomo", key: sT.value, open: sO.value, dark: sD.value }, (r) => {
        T = { key: sT.value, open: sO.value, dark: sD.value, n: r.n, pixel: r.pixel, half: r.half };
        slices(body);
      });
    };
    if (T) slices(body);
  }
  function slices(body) {
    body.innerHTML = "";
    const base = { key: T.key, open: T.open, dark: T.dark }, h = T.half;
    const cur = { x: 0, y: 0, z: 0 };
    const grid = el("div", { class: "ab-two" }, body);
    const left = el("div", {}, grid), right = el("div", { class: "ab-side" }, grid);
    const hb = el("div", { class: "ab-gt" }, left);
    const VH = viewer(left, { map: "magma" });
    const yRow = el("label", { class: "ab-sel" }, left);
    el("span", { text: "height y of the horizontal slice (mm)" }, yRow);
    const yIn = el("input", { type: "range", min: String(-h), max: String(h), step: String(T.pixel), value: "0", class: "ab-range" }, yRow);
    const vb = el("div", { class: "ab-gt" }, left);
    const VV = viewer(left, { map: "magma" });
    const zRow = el("label", { class: "ab-sel" }, left);
    el("span", { text: "depth z of the vertical slice (mm)" }, zRow);
    const zIn = el("input", { type: "range", min: String(-h), max: String(h), step: String(T.pixel), value: "0", class: "ab-range" }, zRow);
    const scale = el("div", { class: "ab-note" }, left);
    // the tools
    const toolRow = el("div", { class: "ab-row" }, right);
    const tp = el("button", { class: "ab-btn on", type: "button", text: "✛ Place the cross" }, toolRow);
    const tl = el("button", { class: "ab-btn", type: "button", text: "╱ Line (an edge: the blur)" }, toolRow);
    const setTool = (k) => { [VH, VV].forEach((V) => { V.tool = k; }); tp.classList.toggle("on", k === "point"); tl.classList.toggle("on", k === "line"); };
    tp.onclick = () => setTool("point"); tl.onclick = () => setTool("line");
    const where = el("div", { class: "ab-res" }, right);
    const rRow = el("div", { class: "ab-row" }, right);
    const lab = (t, v, st) => { const l = el("label", { class: "ab-sel ab-small" }, rRow); el("span", { text: t }, l); return el("input", { type: "number", step: st, min: "0", value: v }, l); };
    const rIn = lab("ball radius r (mm)", "0.06", "0.01"), s0In = lab("matrix: shell from (mm)", "0.4", "0.05"), s1In = lab("to (mm)", "0.6", "0.05");
    const meas = el("button", { class: "ab-btn ab-go", type: "button", text: "Measure Σ in the ball" }, right);
    const out = el("div", { class: "ab-out" }, right);
    let lo = null, hi = null;
    const drawMarks = () => {
      const rad = parseFloat(rIn.value) / T.pixel;
      const [ch, rh] = VH.px(cur.x, cur.z), [cv, rv] = VV.px(cur.x, cur.y);
      VH.mark([{ kind: "cross", c: ch, r: rh, rad }]); VV.mark([{ kind: "cross", c: cv, r: rv, rad }]);
      where.innerHTML = `Cross at <b>x = ${cur.x.toFixed(3)}</b>, <b>y = ${cur.y.toFixed(3)}</b>, <b>z = ${cur.z.toFixed(3)}</b> mm (x across, y up, z along the beam at 0°).`;
    };
    const slice = (axis, at, V, cap) => ask(Object.assign({ kind: "slice", axis, at }, base), (r) => {
      const S = f32(r.S);
      if (lo == null) { lo = pct(S, 0.01); hi = pct(S, 0.997); }
      V.set(S, r.n, r.n, [-h, h, -h, h], lo, hi);
      cap.innerHTML = axis === "h" ? `Horizontal slice at y = ${(+at).toFixed(3)} mm (seen from above: x across, z along the beam)` : `Vertical slice at z = ${(+at).toFixed(3)} mm (seen from the beam: x across, y up)`;
      scale.innerHTML = `Σ from ${fmt(lo, 3)} (black) to ${fmt(hi, 3)} cm⁻¹ (white); voxels of ${fmt(1000 * T.pixel, 3)} µm.`;
      drawMarks();
    });
    yIn.onchange = () => { cur.y = +yIn.value; slice("h", cur.y, VH, hb); };
    zIn.onchange = () => { cur.z = +zIn.value; slice("v", cur.z, VV, vb); };
    VH.onPoint = (mm) => { cur.x = mm[0]; cur.z = mm[1]; zIn.value = cur.z; drawMarks(); slice("v", cur.z, VV, vb); };
    VV.onPoint = (mm) => { cur.x = mm[0]; cur.y = mm[1]; yIn.value = cur.y; drawMarks(); slice("h", cur.y, VH, hb); };
    VH.onLine = (a, b) => lineTool(VH, a, b, out, `the slice at y = ${cur.y.toFixed(2)} mm`, "Σ (cm⁻¹)");
    VV.onLine = (a, b) => lineTool(VV, a, b, out, `the slice at z = ${cur.z.toFixed(2)} mm`, "Σ (cm⁻¹)");
    rIn.oninput = drawMarks;
    setTool("point");
    meas.onclick = () => {
      out.innerHTML = "<div class='ab-note'>Measuring...</div>";
      ask(Object.assign({ kind: "ball", x: cur.x, y: cur.y, z: cur.z, r: rIn.value, s0: s0In.value, s1: s1In.value }, base), (b) => {
        out.innerHTML = "";
        const txt = `Σ = ${fmt(b.mean, 4)} ± ${fmt(b.err, 2)} cm⁻¹ in a ball of r = ${b.r} mm at (${b.x.toFixed(2)}, ${b.y.toFixed(2)}, ${b.z.toFixed(2)}) mm (${b.n} voxels, scatter ${fmt(b.sd, 3)}); matrix ${fmt(b.matrix, 4)} (shell ${s0In.value}-${s1In.value} mm); ratio ${fmt(b.ratio, 3)}; excess summed ${fmt(b.excess, 3)} mm³·cm⁻¹`;
        el("div", { class: "ab-res", html: `<table>
          <tr><td>voxels in the ball (N)</td><td><b>${b.n}</b> <span class="ab-m">(${fmt(b.vol, 3)} mm³)</span></td></tr>
          <tr><td>mean Σ</td><td><b>${fmt(b.mean, 4)}</b> cm⁻¹</td></tr>
          <tr><td>scatter of one voxel σ</td><td>${fmt(b.sd, 3)} cm⁻¹</td></tr>
          <tr><td>error of the mean σ / √N</td><td>${fmt(b.err, 2)} cm⁻¹ <span class="ab-m">(if the voxels were independent: neighbors share the blur, so the true error is larger)</span></td></tr>
          <tr><td>matrix around (median of the shell)</td><td><b>${fmt(b.matrix, 4)}</b> cm⁻¹ <span class="ab-m">(scatter ${fmt(b.matrix_sd, 3)})</span></td></tr>
          <tr><td>ratio Σ / Σ<sub>matrix</sub></td><td><b>${fmt(b.ratio, 3)}</b></td></tr>
          <tr><td>excess summed ∫(Σ − Σ<sub>matrix</sub>) dV</td><td>${fmt(b.excess, 3)} mm³·cm⁻¹</td></tr></table>` }, out);
        const k = el("button", { class: "ab-btn", type: "button", text: "＋ Keep as a card" }, out);
        k.onclick = () => {
          // a ball already kept at the same place (within 5 µm) is not kept twice (her request of 2026-12-17)
          const old = (model.get("kept") || []).findIndex((it) => it.card && ["x", "y", "z"].every((a) => Math.abs(it.card[a] - b[a]) <= 0.005));
          if (old >= 0) { k.textContent = `Already kept (item ${old + 1})`; k.disabled = true; return; }
          keep({ what: "Σ in a ball", text: txt, card: b }); k.textContent = "Kept"; k.disabled = true;
        };
      });
    };
    slice("h", 0, VH, hb); slice("v", 0, VV, vb);
  }

  // ---------------------------------------------------------------------------------------------------- Wavelength
  function buildTof() {
    const p = panes.tof; p.innerHTML = "";
    const hs = files().hists || [];
    el("div", { class: "ab-note", html: "A <b>histogram image</b> of the Timepix3 counts the neutrons of each pixel in bins of wavelength λ. With its open beam: T(λ) in each pixel. Drag box <b style='color:var(--w-blue)'>A</b> on what you test, then box <b style='color:var(--w-orange)'>B</b> on a reference (the matrix around it, say)." }, p);
    const row = el("div", { class: "ab-row" }, p);
    const sS = select(row, "Image", hs.filter((m) => m.role === "sample").map((m) => [m.name, fileLabel(m)]));
    const sO = select(row, "Open beam", hs.filter((m) => m.role === "open beam").map((m) => [m.name, fileLabel(m)]));
    const go = el("button", { class: "ab-btn ab-go", type: "button", text: "Load" }, row);
    const grid = el("div", { class: "ab-two" }, p);
    const left = el("div", {}, grid), right = el("div", { class: "ab-side" }, grid);
    const V = viewer(left, { map: "gray" });
    const cap = el("div", { class: "ab-note" }, left);
    const which = el("div", { class: "ab-row" }, right);
    const bA = el("button", { class: "ab-btn on", type: "button", text: "Box A" }, which);
    const bB = el("button", { class: "ab-btn", type: "button", text: "Box B" }, which);
    let target = "A"; bA.onclick = () => { target = "A"; bA.classList.add("on"); bB.classList.remove("on"); }; bB.onclick = () => { target = "B"; bB.classList.add("on"); bA.classList.remove("on"); };
    const binRow = el("label", { class: "ab-sel" }, right);
    el("span", { text: "bins of λ grouped by" }, binRow);
    const bin = el("input", { type: "number", min: "1", max: "60", step: "1", value: "1" }, binRow);
    const Lrow = el("label", { class: "ab-sel" }, right);
    el("span", { text: "thickness L (mm; 0: −ln T only)" }, Lrow);
    const Lin = el("input", { type: "number", min: "0", step: "0.1", value: "0" }, Lrow);
    const out = el("div", { class: "ab-out" }, right);
    let D = null; const boxes = {};
    go.onclick = () => {
      if (!sS.value || !sO.value) { busy.className = "ab-busy err"; busy.innerHTML = "Choose a histogram image and its open beam."; return; }
      busy.className = "ab-busy on"; busy.textContent = "Loading the wavelength bins...";
      ask({ kind: "tof", sample: sS.value, open: sO.value }, (r) => {
        D = { S: f32(r.S), O: f32(r.O), nl: r.nl, n: r.n, e: r.edges, k: r.to / r.ts, refs: r.refs || [] };     // T = (S / ts) / (O / to)
        const n2 = r.n * r.n, t = new Float32Array(n2);
        for (let i = 0; i < n2; i++) { let s = 0, o = 0; for (let l = 0; l < r.nl; l++) { s += D.S[l * n2 + i]; o += D.O[l * n2 + i]; } t[i] = o > 0 ? D.k * s / o : NaN; }
        V.set(t, r.n, r.n, r.field);
        cap.innerHTML = `Gray scale: T from ${fmt(V.lo, 3)} (black) to ${fmt(V.hi, 3)} (white). T over all wavelengths (${fmt(r.edges[0], 3)} to ${fmt(r.edges[r.edges.length - 1], 3)} Å, ${r.nl} bins).`;
        draw();
      });
    };
    V.onBox = (c0, r0, c1, r1) => { boxes[target] = { c0, r0, c1, r1 }; V.clearShape(); V.mark(Object.entries(boxes).map(([k, b]) => Object.assign({ kind: "box", color: k === "A" ? "var(--w-blue)" : "var(--w-orange)" }, b))); draw(); };
    bin.oninput = draw; Lin.oninput = draw;
    function curve(b) {
      const g = Math.max(1, parseInt(bin.value) || 1), n2 = D.n * D.n, L = parseFloat(Lin.value), pts = [];
      for (let l0 = 0; l0 < D.nl; l0 += g) {
        const ref = D.refs.map((m) => { let s = 0; for (let l = l0; l < Math.min(D.nl, l0 + g); l++) s += m.sigma[l]; return s / (Math.min(D.nl, l0 + g) - l0); });
        let s = 0, o = 0; const l1 = Math.min(D.nl, l0 + g);
        for (let l = l0; l < l1; l++) for (let r = b.r0; r <= b.r1; r++) for (let c = b.c0; c <= b.c1; c++) { s += D.S[l * n2 + r * D.n + c]; o += D.O[l * n2 + r * D.n + c]; }
        if (s <= 0 || o <= 0) continue;
        const lam = 0.5 * (D.e[l0] + D.e[l1]), mu = -Math.log(D.k * s / o), err = Math.sqrt(1 / s + 1 / o);   // counts: σ(ln T)
        pts.push(L > 0 ? [lam, mu / (L / 10), err / (L / 10), ref] : [lam, mu, err, ref]);
      }
      return pts;
    }
    // the excess of A over B, Δ(λ) = (−ln T_A) − (−ln T_B), against the shape Σ(λ) of each reference material scaled
    // by least squares (k = Σ Δ·s/σ² / Σ s²/σ²) and a flat line; χ² per point tells which shape fits
    function excess(A, B, yl) {
      const pts = A.map((p, j) => B[j] ? [p[0], p[1] - B[j][1], Math.hypot(p[2], B[j][2]), p[3]] : null).filter((p) => p && p[2] > 0);
      if (pts.length < 3) return;
      const shapes = D.refs.map((m, i) => ({ name: m.name, s: pts.map((p) => p[3][i]) })).concat([{ name: "flat (no change with λ)", s: pts.map(() => 1) }]);
      const COL = ["var(--w-blue)", "var(--w-orange)", "var(--w-muted)", "var(--w-cyan)"];
      const fits = shapes.map((sh, i) => {
        let a = 0, b = 0; pts.forEach((p, j) => { a += p[1] * sh.s[j] / p[2] ** 2; b += sh.s[j] ** 2 / p[2] ** 2; });
        const k = a / b; let chi = 0; pts.forEach((p, j) => { chi += ((p[1] - k * sh.s[j]) / p[2]) ** 2; });
        return { name: sh.name, k, chi: chi / pts.length, color: COL[i % COL.length], pts: pts.map((p, j) => [p[0], k * sh.s[j]]) };
      });
      el("div", { class: "ab-gt", html: `<b>The excess of A over B</b>, ${yl.startsWith("Σ") ? "Σ<sub>A</sub> − Σ<sub>B</sub>" : "(−ln T<sub>A</sub>) − (−ln T<sub>B</sub>)"}: what box A holds more than B, against the shape of Σ(λ) of a few materials, each scaled to fit at best.` }, out);
      plot(out, [{ pts: pts.map((p) => [p[0], p[1], p[2]]), color: "var(--w-text)", dots: true, line: false, name: "A − B" }].concat(fits.map((f) => ({ pts: f.pts, color: f.color, name: f.name.split(" ")[0], dash: f.name.startsWith("flat") ? "4 3" : "" }))), { xl: "wavelength λ (Å)", yl: "excess", zero: true });
      const best = fits.reduce((m, f) => f.chi < m.chi ? f : m, fits[0]);
      el("div", { class: "ab-res", html: "<table><tr><td><b>shape</b></td><td><b>χ² per point</b></td></tr>" + fits.map((f) => `<tr><td><i style="display:inline-block;width:10px;height:3px;background:${f.color};margin-right:6px;vertical-align:middle"></i>${f.name}</td><td>${f === best ? "<b>" + fmt(f.chi, 3) + "</b>" : fmt(f.chi, 3)}</td></tr>`).join("") + "</table><span class='ab-m'>χ² per point: the squared gap between the points and the curve, in error bars, averaged. Near 1: the shape fits within the noise; much larger: it does not.</span>" }, out);
    }
    function draw() {
      out.innerHTML = "";
      if (!D || !boxes.A) { el("div", { class: "ab-note", text: "Load an image, then drag box A (and B)." }, out); return; }
      const L = parseFloat(Lin.value), yl = L > 0 ? "Σ = −ln T / L (cm⁻¹)" : "−ln T";
      const A = curve(boxes.A), ser = [{ pts: A, color: "var(--w-blue)", dots: true, name: "A" }];
      let B = null;
      if (boxes.B) { B = curve(boxes.B); ser.push({ pts: B, color: "var(--w-orange)", dots: true, name: "B" }); }
      plot(out, ser, { xl: "wavelength λ (Å)", yl, zero: true });
      if (B) {
        const R = A.map((p, k) => B[k] && B[k][1] > 0 ? [p[0], p[1] / B[k][1]] : [p[0], NaN]);
        plot(out, [{ pts: R, color: "var(--w-text)", dots: true, name: "A / B" }], { xl: "wavelength λ (Å)", yl: "ratio A / B" });
        excess(A, B, yl);
        const k = el("button", { class: "ab-btn", type: "button", text: "＋ Keep these curves" }, out);
        k.onclick = () => { keep({ what: "Wavelength: A and B", text: `λ (Å), ${yl} in A, in B, A/B: ` + A.map((p, j) => `${fmt(p[0], 3)}: ${fmt(p[1], 3)}, ${B[j] ? fmt(B[j][1], 3) : "–"}, ${R[j] ? fmt(R[j][1], 3) : "–"}`).join("; ") }); k.textContent = "Kept"; k.disabled = true; };
      }
      el("div", { class: "ab-note", html: "Error bars: counting noise only (√N of the counts in each box and bin)." }, out);
    }
  }

  // ---------------------------------------------------------------------------------------------------- Kept
  function drawKept() {
    const p = panes.kept; p.innerHTML = "";
    const k = model.get("kept") || [];
    el("div", { class: "ab-note", html: "What you kept, for your answer (the next step): copy what you need into it. It stays with your proposal." }, p);
    if (!k.length) { el("div", { class: "ab-note", text: "Nothing kept yet." }, p); return; }
    const t = el("table", { class: "ab-kept" }, p);
    k.forEach((it, i) => {
      const tr = el("tr", {}, t);
      el("td", { text: String(i + 1) }, tr); el("td", { html: `<b>${it.what}</b> <span class="ab-m">${it.at || ""}</span><br>${it.text}` }, tr);
      const del = el("button", { class: "ab-btn", type: "button", text: "✕" }, el("td", {}, tr));
      del.onclick = () => { const kk = (model.get("kept") || []).slice(); kk.splice(i, 1); model.set("kept", kk); model.save_changes(); drawKept(); };
    });
  }

  buildImg(); buildTomo(); buildTof();
  show("img");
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
