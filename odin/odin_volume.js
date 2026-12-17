// "Look inside" (kit.explorer): the tomography, slice by slice, with a cross dragged on the slices themselves (her
// requests of 2026-12-10: the sliders were slow; drag on the image). Left: the horizontal slice at the height y (x
// across, z in depth, seen from above); right: the vertical slice at the depth z (x across, y up). Dragging moves the
// cross at once (drawn here); only when it is let go does Python compute the slice that changed (model "hslice",
// "vslice"). Σ under the mouse is read from the images (0 to vmax in 255 steps).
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
const q = (v, lo, hi, st) => Math.round(Math.min(hi, Math.max(lo, v)) / st) * st;

function render({ model, el: root }) {
  const c = model.get("ctx");            // box: {x0, x1, z0, z1, y0, y1} (mm), vmax, step, measure
  const B = c.box;
  root.classList.add("bp", "vx");
  el("div", { class: "bp-h", text: "Look inside · your tomography, filtered" }, root);
  const grid = el("div", { class: "vx-grid" }, root);
  const left = el("div", { class: "vx-left" }, grid);
  let host = left;

  function panel(title, note, aspect) {
    const p = el("div", { class: "bp-p" }, host);
    const h = el("div", { class: "bp-h" }, p);
    h.textContent = title;
    const w = el("div", { class: "bp-wrap vx-img" }, p);
    w.style.aspectRatio = aspect;
    const cv = el("canvas", { class: "vx-cv" }, w);
    const ov = el("canvas", { class: "vx-ov" }, w);
    const busy = el("div", { class: "vx-busy", text: "computing the slice…" }, w);
    const tip = el("div", { class: "bp-tip" }, w);
    el("div", { class: "st-note", text: note }, p);
    return { p, h, w, cv, ov, busy, tip };
  }
  const H = panel("", "Seen from above. Drag the cross: across (x) and in depth (z). The dashed line: the depth of the slice on the right.",
                  `${B.x1 - B.x0} / ${B.z1 - B.z0}`);
  // the zoom around the cross, on both slices (her idea of 2026-12-10), with the ball where Measure Σ is taken and the
  // ring of the matrix around it
  const zp = el("div", { class: "bp-p vx-zoom" }, left);
  el("div", { class: "bp-h", text: `Zoom ×${c.zoom} around the cross` }, zp);
  const zrow = el("div", { class: "vx-zrow" }, zp);
  const Z1 = el("canvas", { class: "vx-zc", width: 220, height: 220 }, zrow);
  const Z2 = el("canvas", { class: "vx-zc", width: 220, height: 220 }, zrow);
  const zinfo = el("div", { class: "vx-zinfo" }, zrow);
  zinfo.innerHTML = `<div><span class="vx-k a"></span>the ball where <b>Measure Σ</b> reads the spot (Ø ${(2 * c.r_spot * 1000).toFixed(0)} µm)</div>` +
    `<div><span class="vx-k b"></span>the ring where it reads the matrix around it (0.4–0.6 mm)</div>` +
    `<div class="st-note">Left: seen from above (x, z). Right: seen from the beam (x, y).</div>`;
  host = grid;
  const V = panel("", "Seen from the beam at 0°. Drag the cross: across (x) and up (y). The dashed line: the height of the slice on the left.",
                  `${B.x1 - B.x0} / ${B.y1 - B.y0}`);
  V.p.classList.add("vx-tall");

  // the colors, the position, the measure
  const side = el("div", { class: "vx-side" }, left);
  const bar = el("div", { class: "bp-cbar" }, side);
  bar.innerHTML = `<span>0</span><div class="bp-grad"></div><span>${c.vmax.toFixed(1)} cm⁻¹</span><span class="bp-u">Σ</span>`;
  const pos = el("div", { class: "vx-pos" }, side);
  // the two buttons side by side, never one under the other (her request of 2026-12-17)
  const btns = el("div", { class: "vx-btns" }, side);
  const meas = c.measure ? el("button", { class: "bp-play vx-go", text: "◎ Measure Σ here" }, btns) : null;
  const noise = c.cards === "noise";        // module 5, the error bar: points of matrix, one voxel each (2026-12-11)
  const keepB = c.cards ? el("button", { class: "vx-keep", text: noise ? "＋ Add this point of matrix" : "＋ Keep as a card" }, btns) : null;
  const dupNote = c.cards ? el("span", { class: "vx-dup" }, btns) : null;   // (already kept: her request of 2026-12-17)
  const res = el("div", { class: "vx-res" }, left);
  // the cards (module 4: her request of 2026-12-10, the same look as the explorer): each kept measure, a click on a card
  // brings the cross back to it, × removes it
  const shelf = c.cards ? el("div", { class: "vx-shelf" }, root) : null;

  // ------------------------------------------------------------ drawing
  function paint(cv, s) {
    if (!s || !s.data) return;
    const d = u8(s.data);
    cv.width = s.nx; cv.height = s.ny;
    const g = cv.getContext("2d"), im = g.createImageData(s.nx, s.ny);
    for (let j = 0; j < s.ny; j++) for (let i = 0; i < s.nx; i++) {
      const [r, gg, b] = mag(d[j * s.nx + i] / 255), k = 4 * ((s.ny - 1 - j) * s.nx + i);
      im.data[k] = r; im.data[k + 1] = gg; im.data[k + 2] = b; im.data[k + 3] = 255;
    }
    g.putImageData(im, 0, 0);
    cv._d = d; cv._s = s;
  }
  function cross(P, u, v, lineV) {           // u, v in [0, 1] (v from the bottom); lineV: the dashed line (fraction)
    const r = P.ov.getBoundingClientRect(), W = Math.max(1, Math.round(r.width)), Hh = Math.max(1, Math.round(r.height));
    P.ov.width = W; P.ov.height = Hh;
    const g = P.ov.getContext("2d"), x = u * W, y = (1 - v) * Hh;
    g.setLineDash([5, 4]); g.strokeStyle = "rgba(255,255,255,.55)"; g.lineWidth = 1;
    g.beginPath(); g.moveTo(0, (1 - lineV) * Hh); g.lineTo(W, (1 - lineV) * Hh); g.stroke();
    g.setLineDash([]);
    g.strokeStyle = "#4FD1C5"; g.lineWidth = 2;
    g.beginPath(); g.arc(x, y, 9, 0, 2 * Math.PI); g.stroke();
    g.beginPath(); g.moveTo(x - 18, y); g.lineTo(x - 11, y); g.moveTo(x + 11, y); g.lineTo(x + 18, y);
    g.moveTo(x, y - 18); g.lineTo(x, y - 11); g.moveTo(x, y + 11); g.lineTo(x, y + 18); g.stroke();
    g.fillStyle = "rgba(79,209,197,.15)"; g.beginPath(); g.arc(x, y, 9, 0, 2 * Math.PI); g.fill();
  }
  function ring(P, u, v) {
    const g = P.ov.getContext("2d"), W = P.ov.width, Hh = P.ov.height, x = u * W, y = (1 - v) * Hh;
    g.setLineDash([4, 3]); g.strokeStyle = "#FF7AB6"; g.lineWidth = 2;
    g.beginPath(); g.arc(x, y, 15, 0, 2 * Math.PI); g.stroke(); g.setLineDash([]);
    g.font = "bold 11px system-ui"; g.fillStyle = "#FF7AB6";
    const t = "your grain (part 2)", tw = g.measureText(t).width;
    g.fillText(t, Math.min(W - tw - 4, Math.max(4, x - tw / 2)), y > 30 ? y - 20 : y + 30);
  }
  const fx = (x) => (x - B.x0) / (B.x1 - B.x0), fz = (z) => (z - B.z0) / (B.z1 - B.z0), fy = (y) => (y - B.y0) / (B.y1 - B.y0);
  function zoom(cv, P, u, v, du, dv, scaleMm) {
    // cv: the zoom canvas; P: the panel whose image is magnified; (u, v): the cross (fractions, v from the bottom);
    // du, dv: the half width of the zoom (fractions of the image); scaleMm: canvas pixels per mm
    const g = cv.getContext("2d"), W = cv.width, Hh = cv.height, src = P.cv;
    g.fillStyle = "#000"; g.fillRect(0, 0, W, Hh);
    if (src.width) {
      g.imageSmoothingEnabled = false;
      const sx = (u - du) * src.width, sy = (1 - v - dv) * src.height;
      g.drawImage(src, sx, sy, 2 * du * src.width, 2 * dv * src.height, 0, 0, W, Hh);
    }
    const cx = W / 2, cy = Hh / 2;
    g.setLineDash([4, 4]); g.strokeStyle = "rgba(242,194,48,.9)"; g.lineWidth = 1.2;
    for (const r of [0.4, 0.6]) { g.beginPath(); g.arc(cx, cy, r * scaleMm, 0, 2 * Math.PI); g.stroke(); }
    g.setLineDash([]); g.strokeStyle = "#4FD1C5"; g.lineWidth = 2;
    g.beginPath(); g.arc(cx, cy, Math.max(3, c.r_spot * scaleMm), 0, 2 * Math.PI); g.stroke();
    g.fillStyle = "rgba(255,255,255,.75)"; g.font = "11px system-ui";
    g.fillText("0.5 mm", 10, Hh - 16);
    g.fillRect(10, Hh - 10, 0.5 * scaleMm, 3);
  }
  function drawZoom() {
    const x = model.get("x"), y = model.get("y"), z = model.get("z");
    const half = (B.x1 - B.x0) / (2 * c.zoom);                 // the half width of the zoom, in mm
    const pxmm = Z1.width / (2 * half);
    zoom(Z1, H, fx(x), fz(z), half / (B.x1 - B.x0), half / (B.z1 - B.z0), pxmm);
    zoom(Z2, V, fx(x), fy(y), half / (B.x1 - B.x0), half / (B.y1 - B.y0), pxmm);
  }
  function drawCross() {
    const x = model.get("x"), y = model.get("y"), z = model.get("z");
    drawZoom();
    cross(H, fx(x), fz(z), fz(z));
    cross(V, fx(x), fy(y), fy(y));
    if (c.mark) {                                  // the grain followed in part 2 (module 3)
      ring(H, fx(c.mark.x), fz(c.mark.z));
      ring(V, fx(c.mark.x), fy(c.mark.y));
    }
    H.h.textContent = `Horizontal slice at y = ${y.toFixed(2)} mm`;
    V.h.textContent = `Vertical slice at z = ${z.toFixed(2)} mm`;
    pos.innerHTML = `<div class="vx-c"><span>x</span><b>${x.toFixed(2)}</b><i>mm across</i></div>` +
      `<div class="vx-c"><span>y</span><b>${y.toFixed(2)}</b><i>mm up</i></div>` +
      `<div class="vx-c"><span>z</span><b>${z.toFixed(2)}</b><i>mm in depth (front −, back +)</i></div>`;
  }
  function drawBusy() {
    H.busy.style.display = model.get("hbusy") ? "" : "none";
    V.busy.style.display = model.get("vbusy") ? "" : "none";
  }

  // ------------------------------------------------------------ dragging the cross, reading Σ under the mouse
  function at(P, ev) {
    const r = P.ov.getBoundingClientRect();
    return [Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width)), Math.min(1, Math.max(0, 1 - (ev.clientY - r.top) / r.height))];
  }
  function sigmaAt(cv, u, v) {
    const s = cv._s;
    if (!s) return null;
    const i = Math.min(s.nx - 1, Math.floor(u * s.nx)), j = Math.min(s.ny - 1, Math.floor(v * s.ny));
    return cv._d[j * s.nx + i] / 255 * c.vmax;
  }
  function hook(P, set, after) {
    let on = false;
    P.ov.addEventListener("pointerdown", (ev) => { on = true; P.ov.setPointerCapture(ev.pointerId); set(...at(P, ev)); ev.preventDefault(); });
    P.ov.addEventListener("pointermove", (ev) => {
      const [u, v] = at(P, ev);
      if (on) set(u, v);
      const s = sigmaAt(P.cv, u, v), r = P.ov.getBoundingClientRect();
      if (s != null) {
        P.tip.style.display = "block";
        P.tip.style.left = `${ev.clientX - r.left + 14}px`; P.tip.style.top = `${ev.clientY - r.top + 10}px`;
        P.tip.textContent = `Σ ≈ ${s.toFixed(2)} cm⁻¹`;
      }
    });
    P.ov.addEventListener("pointerleave", () => { P.tip.style.display = "none"; });
    const stop = () => { if (on) { on = false; after(); } };
    P.ov.addEventListener("pointerup", stop); P.ov.addEventListener("pointercancel", stop);
  }
  hook(H, (u, v) => {
    model.set("x", q(B.x0 + u * (B.x1 - B.x0), B.x0, B.x1, c.step));
    model.set("z", q(B.z0 + v * (B.z1 - B.z0), c.zlim[0], c.zlim[1], c.step));
    drawCross();
  }, () => model.save_changes());               // z changed: Python computes the vertical slice
  hook(V, (u, v) => {
    model.set("x", q(B.x0 + u * (B.x1 - B.x0), B.x0, B.x1, c.step));
    model.set("y", q(B.y0 + v * (B.y1 - B.y0), B.y0, B.y1, c.step));
    drawCross();
  }, () => model.save_changes());               // y changed: the horizontal slice
  if (meas) meas.onclick = () => { model.set("request", model.get("request") + 1); model.save_changes(); };
  const act = (a) => { model.set("action", Object.assign({ n: Date.now() }, a)); model.save_changes(); };
  // a card already kept at the same place (within 5 µm in x, y and z) is not kept twice: say which one it is
  const SAME = 0.005;
  if (keepB) keepB.onclick = () => {
    const x = model.get("x"), y = model.get("y"), z = model.get("z");
    const cs = model.get("cards") || [];
    const i = cs.findIndex((k) => Math.abs(k.x - x) <= SAME && Math.abs(k.y - y) <= SAME && Math.abs(k.z - z) <= SAME);
    if (i >= 0) {
      dupNote.innerHTML = noise ? `Already in your list: point ${i + 1} is at this place. Move the cross to another voxel of plain matrix.`
                                : `Already kept: card ${i + 1} is at this place. Move the cross to another spot.`;
      const el_ = shelf && shelf.querySelectorAll(".vx-card")[i];
      if (el_) { el_.classList.remove("vx-flash"); void el_.offsetWidth; el_.classList.add("vx-flash"); }
      return;
    }
    dupNote.innerHTML = "";
    act({ kind: "keep" });
  };
  for (const k of ["x", "y", "z"]) model.on("change:" + k, () => { if (dupNote) dupNote.innerHTML = ""; });
  function drawCards() {
    if (!shelf) return;
    const cs = model.get("cards") || [];
    shelf.innerHTML = "";
    const head = el("div", { class: "vx-sh" }, shelf);
    let sd = null;
    if (noise && cs.length > 1) { const m = cs.reduce((a, k) => a + k.sigma, 0) / cs.length; sd = Math.sqrt(cs.reduce((a, k) => a + (k.sigma - m) ** 2, 0) / (cs.length - 1)); }
    head.innerHTML = noise ?
      `<span class="bp-h">Your points of matrix · ${cs.length}</span>` + (cs.length ? (sd != null ? `<span class="vx-sd">their scatter: <b>σ = ${sd.toFixed(2)} cm⁻¹</b> per voxel</span>` : "") :
        `<span class="st-note">Put the cross on plain matrix, away from any grain, and press <b>＋ Add this point of matrix</b>: it reads Σ in that one voxel. Collect 5.</span>`) :
      `<span class="bp-h">Your cards · ${cs.length}</span>` +
      (cs.length ? "" : `<span class="st-note">Put the cross on a grain and press <b>＋ Keep as a card</b>: it measures Σ there and keeps it. Collect the 4 to 6 brightest.</span>`);
    if (cs.length) { const clr = el("button", { class: "vx-clr", text: "Remove all" }, head); clr.onclick = () => act({ kind: "clear" }); }
    const row = el("div", { class: "vx-cards" }, shelf);
    cs.forEach((k, i) => {
      const r = k.sigma / k.matrix, d = el("div", { class: "vx-card" }, row);
      d.title = "Click: bring the cross back here";
      if (noise) d.innerHTML = `<div class="vx-ct"><b>Point ${i + 1}</b><span class="vx-x" title="remove">×</span></div>` +
        `<img src="data:image/png;base64,${k.png}">` +
        `<div class="vx-cr">Σ <b>${k.sigma.toFixed(2)}</b> cm⁻¹</div><div class="vx-cs">one voxel</div>` +
        `<div class="vx-cs">x ${k.x.toFixed(2)} · y ${k.y.toFixed(2)} · z ${k.z.toFixed(2)} mm</div>`;
      else d.innerHTML = `<div class="vx-ct"><b>Card ${i + 1}</b><span class="vx-x" title="remove">×</span></div>` +
        `<img src="data:image/png;base64,${k.png}">` +
        `<div class="vx-cr">ratio <b>${r.toFixed(2)}</b></div>` +
        `<div class="vx-rb"><i style="width:${Math.min(100, 100 * r / 6)}%"></i></div>` +
        `<div class="vx-cs">Σ ${k.sigma.toFixed(2)} · matrix ${k.matrix.toFixed(2)} cm⁻¹</div>` +
        `<div class="vx-cs">x ${k.x.toFixed(2)} · y ${k.y.toFixed(2)} · z ${k.z.toFixed(2)} mm</div>`;
      d.querySelector(".vx-x").onclick = (ev) => { ev.stopPropagation(); act({ kind: "drop", i }); };
      d.onclick = () => { model.set("x", k.x); model.set("y", k.y); model.set("z", k.z); drawCross(); model.save_changes(); };
    });
  }
  model.on("change:cards", drawCards);
  drawCards();

  model.on("change:hslice", () => { paint(H.cv, model.get("hslice")); drawZoom(); });
  model.on("change:vslice", () => { paint(V.cv, model.get("vslice")); drawZoom(); });
  model.on("change:x", drawCross); model.on("change:y", drawCross); model.on("change:z", drawCross);
  model.on("change:hbusy", drawBusy); model.on("change:vbusy", drawBusy);
  model.on("change:result", () => { res.innerHTML = model.get("result"); });
  paint(H.cv, model.get("hslice")); paint(V.cv, model.get("vslice"));
  res.innerHTML = model.get("result");
  drawBusy();
  requestAnimationFrame(drawCross);
  new ResizeObserver(drawCross).observe(H.w);
}
export default { render };
