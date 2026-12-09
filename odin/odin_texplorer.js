// The transmission explorer (odin_console.TExplorer): the whole image with an orange box the student drags, the zoom
// of the box, and a probe of the size of a grain he puts on the zoom (click or drag): T inside it, around it, and how
// much darker. All in the page, at once: the image comes once, as float32.
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}

function render({ model, el: root }) {
  root.classList.add("tx");
  const wrap = el("div", { class: "tx-row" }, root);
  const L = el("div", { class: "tx-p" }, wrap);
  el("div", { class: "tx-h", text: "Transmission · drag the orange box" }, L);
  const cvA = el("canvas", { class: "tx-cv" }, L);
  const R = el("div", { class: "tx-p" }, wrap);
  const zh = el("div", { class: "tx-h", text: "Zoom · click or drag the probe onto a grain" }, R);
  const zbox = el("div", { class: "tx-zb" }, R);
  const cvB = el("canvas", { class: "tx-cv tx-zoom" }, zbox);
  const tip = el("div", { class: "tx-tip" }, zbox);
  const legend = el("div", { class: "tx-leg" }, root);
  const out = el("div", { class: "tx-out" }, root);
  let T = null, n = 0, half = 7.05;
  const box = { w: 2.6, h: 2.2 };                  // mm: the zoom
  let bx = -1.7, by = 1.8, px = -0.75, py = 2.85;  // box corner, probe (mm)
  const lo = 0.80, hi = 1.0, zlo = 0.84, zhi = 0.94;
  const base = document.createElement("canvas");   // the image at its own size, the display range of the zoom
  const SZ = 420;

  function load() {
    const d = model.get("data");
    if (!d || !d.b64) return;
    n = d.n; half = d.half_mm;
    const raw = atob(d.b64), buf = new ArrayBuffer(raw.length), u8 = new Uint8Array(buf);
    for (let i = 0; i < raw.length; i++) u8[i] = raw.charCodeAt(i);
    T = new Float32Array(buf);
    const p = model.get("probe") || {};
    if (p.bx !== undefined) { bx = p.bx; by = p.by; px = p.x; py = p.y; }
    draw();
  }
  const toPix = (x, y) => [(x + half) / (2 * half) * n, (y + half) / (2 * half) * n];      // mm -> pixel (x, row)
  function gray(cv, lo_, hi_, x0, y0, w, h) {     // pixels [x0, x0+w) x rows [y0, y0+h), top row on top
    cv.width = w; cv.height = h;
    const c = cv.getContext("2d"), im = c.createImageData(w, h);
    for (let r = 0; r < h; r++) for (let q = 0; q < w; q++) {
      const row = y0 + h - 1 - r, col = x0 + q;
      let v = (row >= 0 && row < n && col >= 0 && col < n) ? T[row * n + col] : NaN;
      v = isFinite(v) ? Math.max(0, Math.min(255, 255 * (v - lo_) / (hi_ - lo_))) : 0;
      const i = 4 * (r * w + q);
      im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255;
    }
    c.putImageData(im, 0, 0);
  }
  function stats() {
    const g = model.get("grain_mm"), pm = 2 * half / n;
    let si = 0, ni = 0, so = 0, no = 0;
    const [cx, cy] = toPix(px, py), rr = Math.ceil(2.5 * g / pm) + 1;
    for (let row = Math.floor(cy - rr); row <= cy + rr; row++) for (let col = Math.floor(cx - rr); col <= cx + rr; col++) {
      if (row < 0 || col < 0 || row >= n || col >= n) continue;
      const v = T[row * n + col]; if (!isFinite(v)) continue;
      const r = Math.hypot((col + 0.5 - cx) * pm, (row + 0.5 - cy) * pm);
      if (r <= g / 2) { si += v; ni++; } else if (r > g && r <= 2.5 * g) { so += v; no++; }
    }
    return [si / ni, so / no];
  }
  function draw() {
    if (!T) return;
    // the whole image, and the box
    const a = cvA.getContext("2d");
    cvA.width = SZ; cvA.height = SZ;
    gray(base, lo, hi, 0, 0, n, n);
    a.imageSmoothingEnabled = true;
    a.drawImage(base, 0, 0, SZ, SZ);
    const s = SZ / (2 * half);
    a.strokeStyle = "#FF9A2E"; a.lineWidth = 2.5;
    a.strokeRect((bx + half) * s, (half - by - box.h) * s, box.w * s, box.h * s);
    a.fillStyle = "rgba(255,154,46,.10)";
    a.fillRect((bx + half) * s, (half - by - box.h) * s, box.w * s, box.h * s);
    // the zoom: the box, averaged a little (as the eye from further away), with the range of the zoom
    const [x0, y0] = toPix(bx, by), [x1, y1] = toPix(bx + box.w, by + box.h);
    const zx = Math.floor(x0), zy = Math.floor(y0), zw = Math.max(2, Math.ceil(x1) - zx), zhh = Math.max(2, Math.ceil(y1) - zy);
    const sp = model.get("smooth_mm") / (2 * half / n), m = Math.ceil(3 * sp) + 2;   // a margin: no dark edges
    const zc = document.createElement("canvas");
    gray(zc, zlo, zhi, zx - m, zy - m, zw + 2 * m, zhh + 2 * m);
    const W = SZ, H = Math.round(SZ * box.h / box.w), f = W / zw;
    cvB.width = W; cvB.height = H;
    const b = cvB.getContext("2d");
    b.imageSmoothingEnabled = true;
    b.filter = `blur(${sp * f}px)`;
    b.drawImage(zc, -m * f, -m * H / zhh, (zw + 2 * m) * f, (zhh + 2 * m) * H / zhh);
    b.filter = "none";
    const k = W / box.w, g = model.get("grain_mm");
    const X = (px - bx) * k, Y = H - (py - by) * k;
    b.strokeStyle = "#FF3B30"; b.lineWidth = 2;
    b.beginPath(); b.arc(X, Y, g / 2 * k, 0, 2 * Math.PI); b.stroke();
    b.setLineDash([5, 4]); b.lineWidth = 1.2;
    b.beginPath(); b.arc(X, Y, 2.5 * g * k, 0, 2 * Math.PI); b.stroke(); b.setLineDash([]);
    b.fillStyle = "#22D3EE"; b.fillRect(12, H - 16, g * k, 4);
    b.font = "12px system-ui"; b.fillText(`${Math.round(1000 * g)} µm`, 12, H - 22);
    const [ti, to] = stats(), dark = 100 * (1 - ti / to);
    out.innerHTML = `Inside the red circle (one grain): <b>T = ${ti.toFixed(4)}</b> · around it (dashed ring): ` +
      `<b>${to.toFixed(4)}</b> · so <b class="${dark > 1 ? "tx-d" : ""}">${dark.toFixed(2)} %</b> darker than around it.`;
    legend.innerHTML = `Whole image: gray from T = ${lo} (black) to ${hi} (white). Zoom: from ${zlo} to ${zhi}, averaged over ` +
      `${Math.round(2000 * model.get("smooth_mm"))} µm.`;
    return dark;
  }
  function save() {
    const dark = draw();
    model.set("probe", { bx, by, x: px, y: py, dark_pct: dark });
    model.save_changes();
  }
  function mm(cv, e, x0, y0, w, h) {
    const r = cv.getBoundingClientRect();
    return [x0 + (e.clientX - r.left) / r.width * w, y0 + h - (e.clientY - r.top) / r.height * h];
  }
  // drag the box on the whole image (grab it anywhere, or click to put it there)
  let dragA = null;
  cvA.addEventListener("pointerdown", e => {
    const [x, y] = mm(cvA, e, -half, -half, 2 * half, 2 * half);
    const inside = x >= bx && x <= bx + box.w && y >= by && y <= by + box.h;
    dragA = inside ? [x - bx, y - by] : [box.w / 2, box.h / 2];
    cvA.setPointerCapture(e.pointerId);
    moveA(e);
  });
  function moveA(e) {
    if (!dragA) return;
    const [x, y] = mm(cvA, e, -half, -half, 2 * half, 2 * half);
    const nbx = Math.max(-half, Math.min(half - box.w, x - dragA[0]));
    const nby = Math.max(-half, Math.min(half - box.h, y - dragA[1]));
    px += nbx - bx; py += nby - by;               // the probe moves with the box
    bx = nbx; by = nby;
    draw();
  }
  cvA.addEventListener("pointermove", moveA);
  cvA.addEventListener("pointerup", () => { dragA = null; save(); });
  // put or drag the probe on the zoom
  let dragB = false;
  function tAt(x, y) {                            // T at (x, y) mm, averaged as the zoom shows it (smooth_mm around)
    const pm = 2 * half / n, rs = Math.max(model.get("smooth_mm"), pm / 2), [cx, cy] = toPix(x, y);
    let sum = 0, k = 0;
    const rr = Math.ceil(rs / pm) + 1;
    for (let row = Math.floor(cy - rr); row <= cy + rr; row++) for (let col = Math.floor(cx - rr); col <= cx + rr; col++) {
      if (row < 0 || col < 0 || row >= n || col >= n) continue;
      if (Math.hypot((col + 0.5 - cx) * pm, (row + 0.5 - cy) * pm) > rs) continue;
      const v = T[row * n + col]; if (isFinite(v)) { sum += v; k++; }
    }
    return k ? sum / k : NaN;
  }
  function hover(e) {                              // the value of T under the pointer, as soon as it moves
    if (!T) return;
    const [x, y] = mm(cvB, e, bx, by, box.w, box.h), r = cvB.getBoundingClientRect();
    tip.textContent = `T = ${tAt(x, y).toFixed(4)}`;
    tip.style.display = "block";
    const lx = e.clientX - r.left, ly = e.clientY - r.top;
    tip.style.left = `${Math.min(lx + 14, r.width - 110)}px`;
    tip.style.top = `${Math.max(ly - 30, 4)}px`;
  }
  cvB.addEventListener("pointermove", hover);
  cvB.addEventListener("pointerleave", () => { tip.style.display = "none"; });
  const moveB = e => {
    if (!dragB) return;
    [px, py] = mm(cvB, e, bx, by, box.w, box.h);
    draw();
  };
  cvB.addEventListener("pointerdown", e => { dragB = true; cvB.setPointerCapture(e.pointerId); moveB(e); });
  cvB.addEventListener("pointermove", moveB);
  cvB.addEventListener("pointerup", () => { dragB = false; save(); });
  model.on("change:data", load);
  load();
}

export default { render };
