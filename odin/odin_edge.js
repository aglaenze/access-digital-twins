// "Why does a small grain look fainter?" (kit.edge_lab, module 4 of the meteorite, part 2; her requests of 2026-12-10:
// more sophisticated, more visual, and of 2026-12-15: one tab per step, something to do in each). Three tabs, the
// steps of the idea: 1. click on the face of the piece in the slice; 2. take the median of Σ over more and more
// depths: the noise goes, the slope stays; then fit the slope with a model edge blurred by b, by dragging its two handles
// (the bracket between them, from 88 % to 12 % of the step, is b itself, the FWHM); 4. a grain of size d, sharp and
// blurred by b, with its profile and what its center keeps (1 - 2^-(d/b)^2, exact for a disk blurred by a Gaussian).
// Everything is drawn here; Python only keeps b and d (on release).
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
function u8(b64) {
  const s = atob(b64), b = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i);
  return b;
}
const MAG = [[0, 0, 4], [28, 16, 68], [79, 18, 123], [129, 37, 129], [181, 54, 122], [229, 80, 100], [251, 135, 97],
             [254, 194, 135], [252, 253, 191]];
function mag(t) {
  t = Math.max(0, Math.min(1, t)) * (MAG.length - 1);
  const i = Math.min(MAG.length - 2, Math.floor(t)), f = t - i, a = MAG[i], b = MAG[i + 1];
  return [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2])];
}
const NS = "http://www.w3.org/2000/svg";
function sv(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
function erfc(x) {                                   // Abramowitz-Stegun 7.1.26 (1.5e-7)
  const z = Math.abs(x), t = 1 / (1 + 0.3275911 * z);
  const r = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * Math.exp(-z * z);
  return x >= 0 ? r : 2 - r;
}
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

// The equal height of the tabs (as odin_backproj.js): the frame keeps the height of its tallest tab
function steadyTabs(root, n, show, keep) {
  // no fixed height any more: each tab takes its own height (her decision of 2026-12-16, "c'est moche"; the equal
  // height of 2026-12-15 is dropped)
  root.style.minHeight = "";
  return () => {};
}
function paintImg(cv, im) {
  const d = u8(im.data);
  cv.width = im.nx; cv.height = im.nz;
  const g = cv.getContext("2d"), id = g.createImageData(im.nx, im.nz);
  for (let j = 0; j < im.nz; j++) for (let i = 0; i < im.nx; i++) {
    const [r, gg, b] = mag(d[j * im.nx + i] / 255), q = 4 * ((im.nz - 1 - j) * im.nx + i);
    id.data[q] = r; id.data[q + 1] = gg; id.data[q + 2] = b; id.data[q + 3] = 255;
  }
  g.putImageData(id, 0, 0);
}
// axes around an image (her demand of 2026-12-16: an axis on every figure, and say from where we look): the image
// (a .bp-wrap of a set aspect ratio) goes into a frame with its ticks in mm on the left and below, a title on each
// axis; [x0, x1] left to right, [y0, y1] bottom to top
function niceStep(span) {
  const raw = span / 5, p = Math.pow(10, Math.floor(Math.log10(raw)));
  return [1, 2, 5, 10].map((m) => m * p).find((s) => s >= raw) || 10 * p;
}
function axes(w, x0, x1, y0, y1, xt, yt) {
  // the axes hang on the image itself (left of it, under it): they follow its size whatever limits it
  const fr = el("div", { class: "eb-axf" });
  w.parentNode.insertBefore(fr, w);
  fr.appendChild(w);
  const yl = el("div", { class: "eb-axy" }, w), xl = el("div", { class: "eb-axx" }, w);
  el("span", { class: "eb-axt eb-axt-y", text: yt }, yl);
  el("span", { class: "eb-axt eb-axt-x", text: xt }, xl);
  const dec = (s) => Math.max(0, -Math.floor(Math.log10(s) + 1e-9));
  const sx = niceStep(x1 - x0), sy = niceStep(y1 - y0);
  for (let v = Math.ceil(x0 / sx) * sx; v <= x1 + 1e-9; v += sx)
    el("span", { class: "eb-tkx", text: v.toFixed(dec(sx)), style: `left:${100 * (v - x0) / (x1 - x0)}%` }, xl);
  for (let v = Math.ceil(y0 / sy) * sy; v <= y1 + 1e-9; v += sy)
    el("span", { class: "eb-tky", text: v.toFixed(dec(sy)), style: `top:${100 * (1 - (v - y0) / (y1 - y0))}%` }, yl);
  return fr;
}
const SEEN = "Seen from above: a horizontal slice of your tomography (x across the piece, z its depth along the beam at 0°).";
const median = (a) => { const s = a.slice().sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };

// "module N" with the numbers of the page (her remark of 2026-12-15: a page without the first modules numbers them
// again; Python sends ctx.mods = {N: [its number in the page or "", its title]}, kit.mod_refs)
const modRef = (c, n) => { const m = (c.mods || {})[n]; return !m ? `module ${n}` : m[0] ? `module ${m[0]}` : "a module before this page"; };   // (not "an earlier step": a page may start later, her remark of 2026-12-17)
const modT = (c, n) => { const m = (c.mods || {})[n]; return m ? `${modRef(c, n)}, <i>${m[1]}</i>` : `module ${n}`; };

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp", "eb");
  el("div", { class: "bp-h", text: "The blur of your tomography · measured on an edge" }, root);

  // ---------------------------------------------------------------- the three steps, as tabs (her request of
  // 2026-12-15: one tab per step, with something to do in each; the strip of the idea is the row of tabs)
  const heads = el("div", { class: "eb-strip eb-tabs", role: "tablist" }, root);
  const body = el("div", { class: "eb-body" }, root);
  const steps = [
    ["A face of the piece is a <b>sharp step</b>: rock, then air.", "M6 10 H26 V34 H46"],
    ["Your tomography shows it as a <b>slope</b>: its <b>width</b> is the blur <b>b</b> of your tomography.", "M6 10 C24 10 26 34 46 34"],
    ["A grain narrower than a few <b>b</b> is mixed with the matrix: its <b>center looks fainter</b>.", ""],
  ];
  const tabs = [], panes = [], done = [false, false, false];
  steps.forEach(([t, d], k) => {
    const s = el("button", { class: "eb-step eb-tab", role: "tab", type: "button" }, heads);
    const g = sv("svg", { viewBox: "0 0 52 44", class: "eb-ico" }, s);
    if (k < 2) {
      sv("path", { d, fill: "none", stroke: k ? "var(--w-cyan)" : "var(--w-text2)", "stroke-width": 2.4 }, g);
      if (k === 1) {
        sv("line", { x1: 17, x2: 35, y1: 40, y2: 40, stroke: "var(--w-hl)", "stroke-width": 2 }, g);
        sv("line", { x1: 17, x2: 17, y1: 36, y2: 44, stroke: "var(--w-hl)", "stroke-width": 2 }, g);
        sv("line", { x1: 35, x2: 35, y1: 36, y2: 44, stroke: "var(--w-hl)", "stroke-width": 2 }, g);
      }
    } else {
      const gr = sv("radialGradient", { id: "ebg" + k }, sv("defs", {}, g));
      sv("stop", { offset: "0%", "stop-color": "#FEC287" }, gr);
      sv("stop", { offset: "60%", "stop-color": "#B5367A" }, gr);
      sv("stop", { offset: "100%", "stop-color": "#2B114A", "stop-opacity": 0 }, gr);
      sv("rect", { x: 2, y: 4, width: 48, height: 36, rx: 6, fill: "#1C1040" }, g);
      sv("circle", { cx: 26, cy: 22, r: 14, fill: `url(#ebg${k})` }, g);
    }
    el("span", { class: "eb-n", text: String(k + 1) }, s);
    el("span", { class: "eb-t", html: t }, s);
    s.onclick = () => show(k);
    tabs.push(s);
    panes.push(el("div", { class: "eb-pane" }, body));
  });
  let cur = 0;
  function show(k) {
    cur = k;
    tabs.forEach((t, i) => { t.classList.toggle("on", i === k); t.setAttribute("aria-selected", i === k ? "true" : "false"); });
    panes.forEach((p, i) => { p.style.display = i === k ? "" : "none"; });
  }
  function finish(k) {
    if (done[k]) return;
    done[k] = true;
    tabs[k].classList.add("done");
  }
  const todo = (pane, html) => { const t = el("div", { class: "eb-todo" }, pane); el("div", { class: "eb-todo-h", text: "To do" }, t); el("div", { html }, t); return t; };
  const next = (pane, k) => { const b = el("button", { class: "bp-go eb-next", type: "button", text: `Next: step ${k + 2} →` }, pane); b.onclick = () => show(k + 1); return b; };
  const im = c.img;
  const IXf = (f) => im.x0 + f * (im.x1 - im.x0);

  // ---------------------------------------------------------------- step 1: find the face in your slice
  {
    const p = panes[0], grid = el("div", { class: "eb-two eb-two-fit" }, p);
    const left = el("div", { class: "bp-p" }, grid), right = el("div", { class: "eb-side" }, grid);
    el("div", { class: "bp-h", text: "The right end of the piece, in your slice" }, left);
    const w1 = el("div", { class: "bp-wrap eb-im eb-click" }, left);
    paintImg(el("canvas", { class: "bp-cv" }, w1), im);
    w1.style.aspectRatio = String((im.x1 - im.x0) / (im.z1 - im.z0));
    axes(w1, im.x0, im.x1, im.z0, im.z1, "x (mm)", "z, depth (mm)");
    el("div", { class: "eb-seen", text: SEEN }, left);
    const ov = sv("svg", { class: "bp-ov", viewBox: "0 0 100 100", preserveAspectRatio: "none" }, w1);
    const fx = (x) => 100 * (x - im.x0) / (im.x1 - im.x0);
    const mark = sv("line", { y1: 0, y2: 100, stroke: "var(--w-hl)", "stroke-width": 2, "vector-effect": "non-scaling-stroke", visibility: "hidden" }, ov);
    const labs = [el("span", { class: "eb-lab", text: "rock", style: `left:${fx((im.x0 + c.z0) / 2)}%;visibility:hidden` }, w1),
                  el("span", { class: "eb-lab", text: "air", style: `left:${fx((c.z0 + im.x1) / 2)}%;visibility:hidden` }, w1)];
    // the To do across the whole width, as in step 3 (her request of 2026-12-16)
    p.insertBefore(todo(p, "Where does the rock end? <b>Drag the arrow</b> onto the face of the piece in the enlarged picture, and let go."), grid);
    const fb = el("div", { class: "eb-fb" }, right);
    const ov0 = el("div", { class: "eb-over" }, right);
    el("div", { class: "eb-gt", text: "where it is: your whole slice" }, ov0);
    if (c.whole) {
      const wh = c.whole, ww = el("div", { class: "bp-wrap eb-whole" }, ov0);
      paintImg(el("canvas", { class: "bp-cv" }, ww), wh);
      ww.style.aspectRatio = String((wh.x1 - wh.x0) / (wh.z1 - wh.z0));
      axes(ww, wh.x0, wh.x1, wh.z0, wh.z1, "x (mm)", "z, depth (mm)");
      const ow = sv("svg", { class: "bp-ov", viewBox: "0 0 100 100", preserveAspectRatio: "none" }, ww);
      const X = (x) => 100 * (x - wh.x0) / (wh.x1 - wh.x0), Z = (z) => 100 * (1 - (z - wh.z0) / (wh.z1 - wh.z0));
      sv("rect", { x: X(im.x0), width: X(im.x1) - X(im.x0), y: Z(im.z1), height: Z(im.z0) - Z(im.z1), fill: "none",
                   stroke: "var(--w-hl)", "stroke-width": 1.6, "vector-effect": "non-scaling-stroke" }, ow);
    }
    el("div", { class: "eb-cap", html: "The <span style='color:var(--w-hl)'>yellow frame</span> is the part enlarged on the left. The same slice, seen from above." }, ov0);
    const more = el("details", { class: "eb-more" }, right);
    el("summary", { text: "Spots in the air, and two bright lines?" }, more);
    el("div", { html: `<b>Spots</b>: the noise of the reconstruction, raised by its filter (${modRef(c, 3)}): ± ${(c.air_sd || 0).toFixed(2)} cm⁻¹ around 0 in the air. Step 2 removes it.<br>`
      + "<b>Bright lines</b> along the front and back faces: <b>streaks</b> of the reconstruction, from the image at 90° that looked along these flat faces." }, more);
    const nx1 = next(right, 0);
    nx1.style.visibility = "hidden";
    // a line with an arrow to drag onto the face (her remark of 2026-12-15: rather an arrow to move than a click)
    const hd = el("div", { class: "eb-hd" }, w1);
    el("div", { class: "eb-hd-k", text: "◀ ▶" }, hd);
    let hx = im.x0 + 0.2 * (im.x1 - im.x0), dragging = false;
    const place = (x) => { hx = Math.min(im.x1, Math.max(im.x0, x)); hd.style.left = fx(hx) + "%"; };
    place(hx);
    const at = (ev) => { const r = w1.getBoundingClientRect(); return IXf((ev.clientX - r.left) / r.width); };
    hd.addEventListener("pointerdown", (ev) => { dragging = true; hd.setPointerCapture(ev.pointerId); ev.preventDefault(); });
    hd.addEventListener("pointermove", (ev) => { if (dragging) place(at(ev)); });
    hd.addEventListener("pointerup", () => { if (!dragging) return; dragging = false; judge(hx); });
    function judge(x) {
      const dx = x - c.z0;
      if (Math.abs(dx) <= 0.08) {
        fb.className = "eb-fb ok";
        fb.innerHTML = `Yes: the face is at <b>x = ${c.z0.toFixed(2)} mm</b>. Rock on the left, air on the right: on the real piece, Σ drops at once there.`;
        labs.forEach((l) => { l.style.visibility = "visible"; });
        place(c.z0);
        nx1.style.visibility = "visible";
        finish(0);
      } else {
        fb.className = "eb-fb no";
        fb.innerHTML = dx < 0 ? "Still rock there: the bright, grainy part. Move the arrow to where it stops." : "That is already air: the dark part. The face is where the bright rock stops.";
      }
    }
  }

  // ---------------------------------------------------------------- step 2: the median over the depths shows a
  // slope; fit it (her remark of 2026-12-15: the former steps 2 and 3, merged: the slider of the depths, then the handles)
  const br = c.band_rows;
  let drawGrain = () => {};
  {
    const p = panes[1], grid = el("div", { class: "eb-two" }, p);
    const p2 = el("div", { class: "bp-p" }, grid), right = el("div", { class: "eb-side" }, grid);
    el("div", { class: "bp-h", text: "Σ across the face, at each x" }, p2);
    const W = 420, Hh = 250, L = 46, R = 12, T = 12, B = 34;
    const g2 = sv("svg", { viewBox: `0 0 ${W} ${Hh}`, class: "eb-plot" }, p2);
    const base = c.c || 0, top = base + c.a;
    const zs = c.z, ps = c.p, xsB = br ? br.x : [], nR = br ? br.rows.length : 0;
    const xmin = Math.min(...zs, ...xsB), xmax = Math.max(...zs, ...xsB);
    const ymax = nR ? 1.6 * top : 1.18 * Math.max(top, ...ps), ymin = nR ? -0.45 * top : Math.min(0, ...ps) - 0.05 * ymax;
    const PX = (x) => L + (W - L - R) * (x - xmin) / (xmax - xmin), PY = (y) => T + (Hh - T - B) * (1 - (y - ymin) / (ymax - ymin));
    const IX = (px) => xmin + (px - L) / (W - L - R) * (xmax - xmin);
    for (let k = 0; k <= 4; k++) {
      const y = ymin + (ymax - ymin) * k / 4;
      sv("line", { x1: L, x2: W - R, y1: PY(y), y2: PY(y), stroke: "var(--w-line)" }, g2);
      sv("text", { x: L - 6, y: PY(y) + 4, "text-anchor": "end", class: "eb-tk", text: y.toFixed(1) }, g2);
    }
    for (let x = Math.ceil(xmin * 5) / 5; x <= xmax + 1e-9; x += 0.2)
      sv("text", { x: PX(x), y: Hh - B + 16, "text-anchor": "middle", class: "eb-tk", text: x.toFixed(1) }, g2);
    sv("text", { x: (L + W - R) / 2, y: Hh - 4, "text-anchor": "middle", class: "eb-ax", text: "x across the face (mm)" }, g2);
    sv("text", { x: 12, y: (T + Hh - B) / 2, "text-anchor": "middle", class: "eb-ax", transform: `rotate(-90 12 ${(T + Hh - B) / 2})`, text: "Σ (cm⁻¹)" }, g2);
    sv("path", { d: `M${PX(xmin)} ${PY(top)} H${PX(c.z0)} V${PY(base)} H${PX(xmax)}`, fill: "none", stroke: "var(--w-muted)", "stroke-dasharray": "4 3" }, g2);
    const dots = sv("g", {}, g2);
    const curve = sv("path", { fill: "none", stroke: "var(--w-cyan)", "stroke-width": 2.6 }, g2);
    const brk = sv("g", {}, g2);
    const hL = sv("circle", { r: 7, class: "eb-h" }, g2), hR = sv("circle", { r: 7, class: "eb-h" }, g2);
    el("div", { class: "eb-leg", html: "<span><i style='background:var(--w-red);border-radius:50%'></i>median of Σ over the rows taken</span><span><i style='border-top:2px dashed var(--w-muted)'></i>a perfectly sharp face</span><span><i style='background:var(--w-cyan)'></i>the sharp face, blurred by b</span>" }, p2);
    // her request of 2026-12-16: where the points come from. The end of the piece in your slice; the rows (depths)
    // taken by the slider light up, from the middle of the piece outward: at each x, a point is the median of the
    // lit rows. The last stop adds 15 slices at other heights (drawn as a stack)
    // the To do across the whole width, as in step 3; the picture of the depths small, under the slider, its caption
    // beside it (her request of 2026-12-16: a lower, better arranged frame)
    p.insertBefore(todo(p, "<b>1.</b> One row of your slice is noisy. <b>Drag the slider</b>: at each x, the median of Σ over more and more rows, at more depths and more heights. The noise goes; does the face become a jump, or stay a slope?<br><b>2.</b> <b>Drag a yellow handle</b> until the blue curve follows your points <b>on the slope</b>, not only their two levels."), grid);
    const row = el("div", { class: "eb-drow" }, right);
    el("span", { class: "eb-gt", text: "rows taken" }, row);
    // progressive (her request of 2026-12-16: the last stop added 15 slices at once): at stop k, the k nearest heights
    // (slices at y ± up to 0.4 mm) and more and more depths of each, the readout says how many of each
    const H = br && br.stack ? br.stack : br ? [br.rows] : [], nH = H.length, S = Math.max(nH, 2);
    const nDep = (k) => Math.max(1, Math.round(1 + (nR - 1) * (k - 1) / (S - 1))), nHei = (k) => Math.min(nH, k);
    const nIn = el("input", { type: "range", min: "1", max: String(S), step: "1", value: "1", class: "eb-range" }, row);
    // the readout under the slider (her remark of 2026-12-16: beside it, its longer text at the last stop made the
    // slider jump)
    const nOut = el("div", { class: "eb-dval eb-dval-under" }, right);
    const dBox = el("div", { class: "eb-dbox" }, right);
    const dFig = el("div", {}, dBox);
    el("div", { class: "eb-gt", text: "which part of your slice makes the points" }, dFig);
    const wD = el("div", { class: "bp-wrap eb-im eb-dimg" }, dFig);
    paintImg(el("canvas", { class: "bp-cv" }, wD), im);
    wD.style.aspectRatio = String((im.x1 - im.x0) / (im.z1 - im.z0));
    axes(wD, im.x0, im.x1, im.z0, im.z1, "x (mm)", "z, depth (mm)");
    const ovD = sv("svg", { class: "bp-ov", viewBox: "0 0 100 100", preserveAspectRatio: "none" }, wD);
    const capD = el("div", { class: "eb-cap" }, dBox);
    const noise = el("div", { class: "eb-big" }, right);
    const bRead = el("div", { class: "eb-big" }, right);
    el("div", { class: "eb-cap", html: "b is the width over which the slope rises from 12 % to 88 % of the step: the full width at half maximum of the blur. Fit at the last stop of the slider: the most rows, the least noise." }, right);
    next(right, 1);
    function drawPts() {
      const k = +nIn.value, n = nDep(k), m = nHei(k);
      const pts = !nR ? zs.map((x, i) => [x, ps[i]])
        : xsB.map((x, i) => [x, median(H.slice(0, m).flatMap((rs) => rs.slice(0, n).map((r) => r[i])))]);
      dots.innerHTML = "";
      const air = [];
      pts.forEach(([x, v]) => {
        if (x > c.z0 + 0.15) air.push(v);
        sv("circle", { cx: PX(x), cy: PY(clamp(v, ymin, ymax)), r: 3.2, fill: "var(--w-red)", stroke: "var(--w-on-acc)", "stroke-width": 0.8 }, dots);
      });
      const sd = Math.sqrt(air.reduce((a, v) => a + v * v, 0) / Math.max(1, air.length));
      nOut.textContent = `${n} depth${n > 1 ? "s" : ""} × ${m} height${m > 1 ? "s" : ""} = ${n * m} row${n * m > 1 ? "s" : ""}`;
      drawDepths(n, m);
      noise.innerHTML = `Scatter in the air: <b>± ${sd.toFixed(2)} cm⁻¹</b> <span>(Σ = 0 there)</span>`;
    }
    function drawDepths(n, m) {
      ovD.innerHTML = "";
      if (!br) return;
      const fx = (x) => 100 * (x - im.x0) / (im.x1 - im.x0), fz = (z) => 100 * (1 - (z - im.z0) / (im.z1 - im.z0));
      const dz = br.z.length > 1 ? Math.abs(br.z[1] - br.z[0]) || 0.0275 : 0.0275;
      const xa = fx(br.x[0]), xb = fx(br.x[br.x.length - 1]), all = m > 1;
      const zt = Math.max(...br.z) + dz / 2, zb = Math.min(...br.z) - dz / 2;
      if (all) for (let k = Math.min(3, m - 1); k >= 1; k--)        // the slices at other heights, as a stack behind
        sv("rect", { x: xa + 1.2 * k, y: fz(zt) - 1.6 * k, width: xb - xa, height: fz(zb) - fz(zt),
                     fill: "rgba(242,194,48,.10)", stroke: "var(--w-hl)", "stroke-width": 0.8, "stroke-dasharray": "2 2", "vector-effect": "non-scaling-stroke" }, ovD);
      sv("rect", { x: xa, y: fz(zt), width: xb - xa, height: fz(zb) - fz(zt), fill: "none",
                   stroke: "var(--w-hl)", "stroke-width": 1.4, "vector-effect": "non-scaling-stroke" }, ovD);
      for (const z of br.z.slice(0, n))
        sv("rect", { x: xa, y: fz(z + dz / 2), width: xb - xa, height: fz(z - dz / 2) - fz(z + dz / 2), fill: "rgba(242,194,48,.55)" }, ovD);
      sv("line", { x1: fx(c.z0), x2: fx(c.z0), y1: 0, y2: 100, stroke: "var(--w-cyan)", "stroke-width": 1.2, "stroke-dasharray": "3 2", "vector-effect": "non-scaling-stroke" }, ovD);
      const span = br.dy ? Math.max(...br.dy.slice(0, m).map(Math.abs)) : 0;
      capD.innerHTML = `<b style="color:var(--w-hl)">Yellow</b>: the ${n} depth${n > 1 ? "s" : ""} z taken (rows of the slice, from the middle of the piece outward)` +
        (all ? `, in <b>${m} slices</b> at different heights y (this one and ${m - 1} more, up to ${span.toFixed(2)} mm above and below: the stack behind)` : ", in this slice only") +
        `: ${n * m} rows in all. At each x, the red point is the median of Σ over them. <span style="color:var(--w-cyan)">Dashed</span>: the face. The slice is seen from above: a row is one depth z.`;
    }
    function drawFit() {
      const b = model.get("b") / 1000, s = b / 2.3548;
      let d = "";
      for (let k = 0; k <= 200; k++) {
        const x = xmin + (xmax - xmin) * k / 200;
        d += (k ? "L" : "M") + PX(x).toFixed(1) + " " + PY(base + c.a / 2 * erfc((x - c.z0) / (Math.SQRT2 * s))).toFixed(1);
      }
      curve.setAttribute("d", d);
      const xl = c.z0 - b / 2, xr = c.z0 + b / 2, yl = PY(base + 0.881 * c.a), yr = PY(base + 0.119 * c.a);
      hL.setAttribute("cx", PX(xl)); hL.setAttribute("cy", yl);
      hR.setAttribute("cx", PX(xr)); hR.setAttribute("cy", yr);
      brk.innerHTML = "";
      const yb = PY(base + 1.08 * c.a);
      sv("line", { x1: PX(xl), x2: PX(xl), y1: yl, y2: yb, stroke: "var(--w-hl)", "stroke-dasharray": "2 2" }, brk);
      sv("line", { x1: PX(xr), x2: PX(xr), y1: yr, y2: yb, stroke: "var(--w-hl)", "stroke-dasharray": "2 2" }, brk);
      sv("line", { x1: PX(xl), x2: PX(xr), y1: yb, y2: yb, stroke: "var(--w-hl)", "stroke-width": 2 }, brk);
      sv("text", { x: (PX(xl) + PX(xr)) / 2, y: yb - 5, "text-anchor": "middle", class: "eb-b", text: `b = ${model.get("b").toFixed(0)} µm` }, brk);
      bRead.innerHTML = `Your blur <b>b = ${model.get("b").toFixed(0)} µm</b>`;
    }
    let drag = false;
    const toB = (ev) => {
      const r = g2.getBoundingClientRect(), px = (ev.clientX - r.left) / r.width * W;
      model.set("b", clamp(Math.round(2000 * Math.abs(IX(px) - c.z0) / 2) * 2, 10, 300));
      drawFit(); drawGrain();
    };
    [hL, hR].forEach((h) => h.addEventListener("pointerdown", (ev) => { drag = true; g2.setPointerCapture(ev.pointerId); ev.preventDefault(); }));
    g2.addEventListener("pointermove", (ev) => { if (drag) toB(ev); });
    g2.addEventListener("pointerup", () => { if (drag) { drag = false; model.save_changes(); finish(1); } });
    model.on("change:b", drawFit);
    nIn.addEventListener("input", drawPts);
    drawPts(); drawFit();
  }

  // ---------------------------------------------------------------- step 3: what the blur does to a grain
  {
    const p3 = el("div", { class: "bp-p eb-p3" }, panes[2]);
    todo(p3, "<b>Give the grain a size d</b> with the slider and read what its center keeps. Change <b>b</b> too: the blurred grain follows.");
    const dRow = el("div", { class: "eb-drow" }, p3);
    el("span", { class: "eb-gt", text: "size of the grain d" }, dRow);
    const dIn = el("input", { type: "range", min: "0.03", max: "1", step: "0.01", class: "eb-range" }, dRow);
    const dOut = el("b", { class: "eb-dval" }, dRow);
    dIn.value = String(model.get("d"));
    dIn.addEventListener("input", () => { model.set("d", +dIn.value); drawGrain(); });
    dIn.addEventListener("change", () => { model.save_changes(); finish(2); });
    const bRow = el("div", { class: "eb-drow" }, p3);
    el("span", { class: "eb-gt", text: "your blur b (step 2)" }, bRow);
    const bIn = el("input", { type: "range", min: "10", max: "300", step: "2", class: "eb-range" }, bRow);
    const bOut = el("b", { class: "eb-dval" }, bRow);
    bIn.addEventListener("input", () => { model.set("b", +bIn.value); drawGrain(); });
    bIn.addEventListener("change", () => { model.save_changes(); finish(2); });
    const row = el("div", { class: "eb-row" }, p3);
    const N = 120, F = 1.2;
    const mk = (t) => { const b = el("div", { class: "eb-gb" }, row); el("div", { class: "eb-gt", text: t }, b); const w = el("div", { class: "bp-wrap eb-sq" }, b); const cv = el("canvas", { class: "bp-cv", width: N, height: N }, w); axes(w, -F / 2, F / 2, -F / 2, F / 2, "x (mm)", "z (mm)"); return [cv, w]; };
    // the size by the slider only (her remark of 2026-12-15: the handle on the true grain was confusing)
    const [cvT] = mk("the true grain"), [cvB] = mk("in your tomogram");
    const pf = el("div", { class: "eb-gb eb-pf" }, row);
    el("div", { class: "eb-gt", text: "across its center" }, pf);
    const PW = 300, PH = 200, g3 = sv("svg", { viewBox: `0 0 ${PW} ${PH}`, class: "eb-plot" }, pf);
    const gauge = el("div", { class: "eb-gauge" }, row);
    function blurDisk(dmm, bmm) {
      const s = bmm / 2.3548 / (F / N), r = dmm / 2 / (F / N), K = Math.ceil(3 * s);
      const ker = []; let sum = 0;
      for (let k = -K; k <= K; k++) { const v = Math.exp(-k * k / (2 * s * s)); ker.push(v); sum += v; }
      const a = new Float32Array(N * N), t = new Float32Array(N * N), o = new Float32Array(N * N);
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
        const x = i - N / 2 + 0.5, y = j - N / 2 + 0.5;
        a[j * N + i] = x * x + y * y <= r * r ? 1 : 0;
      }
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
        let v = 0; for (let k = -K; k <= K; k++) { const ii = i + k; if (ii >= 0 && ii < N) v += ker[k + K] * a[j * N + ii]; } t[j * N + i] = v / sum;
      }
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
        let v = 0; for (let k = -K; k <= K; k++) { const jj = j + k; if (jj >= 0 && jj < N) v += ker[k + K] * t[jj * N + i]; } o[j * N + i] = v / sum;
      }
      return [a, o];
    }
    const paint = (cv, arr) => {
      const g = cv.getContext("2d"), id = g.createImageData(N, N);
      for (let k = 0; k < N * N; k++) { const [r, gg, b] = mag(0.22 + 0.74 * arr[k]); id.data[4 * k] = r; id.data[4 * k + 1] = gg; id.data[4 * k + 2] = b; id.data[4 * k + 3] = 255; }
      g.putImageData(id, 0, 0);
    };
    drawGrain = function () {
      const d = model.get("d"), b = model.get("b") / 1000, keep = 1 - Math.pow(2, -Math.pow(d / b, 2));
      const [a, o] = blurDisk(d, b);
      paint(cvT, a); paint(cvB, o);
      dIn.value = String(d); dOut.textContent = `${d.toFixed(2)} mm`;
      bIn.value = String(model.get("b")); bOut.textContent = `${model.get("b").toFixed(0)} µm`;
      g3.innerHTML = "";
      const X = (i) => 62 + (PW - 72) * i / (N - 1), Y = (v) => 14 + (PH - 44) * (1 - v);
      sv("line", { x1: 62, x2: PW - 10, y1: Y(0), y2: Y(0), stroke: "var(--w-faint)" }, g3);
      sv("line", { x1: 62, x2: PW - 10, y1: Y(1), y2: Y(1), stroke: "var(--w-line)" }, g3);
      sv("text", { x: 58, y: Y(1) + 4, "text-anchor": "end", class: "eb-tk", text: "grain" }, g3);
      sv("text", { x: 58, y: Y(0) + 4, "text-anchor": "end", class: "eb-tk", text: "matrix" }, g3);
      sv("text", { x: 11, y: (Y(0) + Y(1)) / 2, "text-anchor": "middle", class: "eb-ax", transform: `rotate(-90 11 ${(Y(0) + Y(1)) / 2})`, text: "Σ" }, g3);
      let pa = "", po = "";
      for (let i = 0; i < N; i++) { pa += (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(a[(N / 2) * N + i]).toFixed(1); po += (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(o[(N / 2) * N + i]).toFixed(1); }
      sv("path", { d: pa, fill: "none", stroke: "var(--w-muted)", "stroke-dasharray": "4 3" }, g3);
      sv("path", { d: po + `L${X(N - 1)} ${Y(0)} L${X(0)} ${Y(0)}Z`, fill: "rgba(229,80,100,.18)", stroke: "none" }, g3);
      sv("path", { d: po, fill: "none", stroke: "#FB8761", "stroke-width": 2.4 }, g3);
      const xc = X((N - 1) / 2);
      sv("line", { x1: xc, x2: xc, y1: Y(0), y2: Y(keep), stroke: "var(--w-hl)", "stroke-width": 3 }, g3);
      sv("line", { x1: xc - 10, x2: xc + 10, y1: Y(1), y2: Y(1), stroke: "var(--w-hl)", "stroke-dasharray": "2 2" }, g3);
      sv("circle", { cx: xc, cy: Y(keep), r: 4.5, fill: "var(--w-hl)", stroke: "var(--w-on-acc)" }, g3);
      for (const v of [-0.6, -0.3, 0, 0.3, 0.6]) {
        const xx = X((v / F + 0.5) * (N - 1));
        sv("line", { x1: xx, x2: xx, y1: Y(0), y2: Y(0) + 4, stroke: "var(--w-muted)" }, g3);
        sv("text", { x: xx, y: Y(0) + 15, "text-anchor": "middle", class: "eb-tk", text: v.toFixed(1) }, g3);
      }
      sv("text", { x: PW / 2, y: PH - 4, "text-anchor": "middle", class: "eb-ax", text: "x across the grain, from its center (mm)" }, g3);
      const col = keep > 0.8 ? "var(--w-cyan)" : keep > 0.5 ? "var(--w-hl)" : "var(--w-red)";
      gauge.innerHTML = `<div class="eb-gt">its center keeps</div>
        <div class="eb-ring" style="background:conic-gradient(${col} ${360 * keep}deg,var(--w-line) 0)"><div><b>${Math.round(100 * keep)}</b>%</div></div>
        <div class="eb-gs">of its excess of Σ over the matrix</div>`;
    };
    el("div", { class: "st-note", html: "Same colors on both pictures: the matrix is dark, a grain pure bright. The <span style='color:var(--w-hl)'>yellow bar</span> is what the center of the blurred grain still shows." }, p3);
    model.on("change:b", drawGrain);
    drawGrain();
  }

  show(0);
  steadyTabs(body, 4, show, () => { const k = cur; return () => show(k); });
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
