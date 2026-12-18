// The scattering bench of the nanoparticle modules (module 1, kit.scatter_bench): the rear bank of LoKI seen from the
// sample, 5 m away, and the neutrons scattered by spheres of a radius the student sets, at one wavelength or at all
// the wavelengths of LoKI at once. A · the bank (intensity in colors, the beam stop in the middle); B · the intensity
// against the distance from the beam, with the first dark ring marked. The task: the largest particles whose first
// dark ring stays outside the beam stop (model "state": R, lam, all, seen_big, big_R, seen_all).
function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ R: 5, lam: 6, all: false, big_R: null, seen_all: false, moved: false }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Why small angles · spheres scatter neutrons onto the rear bank of LoKI" }, root);
  const setStep = steps(root, ["move the radius", "the largest particles LoKI sees here", "all the wavelengths at once"]);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The rear bank, seen from the sample (5 m away)" }, pA);
  const H = 470, W = 58 + Math.round((H - 58) * c.half_x / c.half_y) + 16;   // the bank drawn to scale (x and y alike)
  const wrap = el("div", { class: "np-stack", style: `max-width:${W}px;margin:auto` }, pA);
  const cv = el("canvas", { width: 150, height: 234, class: "np-canvas", style: "position:absolute;left:0;top:0;opacity:0" }, wrap);
  const svA = sv("svg", { viewBox: `0 0 ${W} ${H}`, class: "stl-svg", style: `position:relative;max-width:${W}px` }, wrap);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · How many neutrons, against the distance from the beam" }, pB);
  const svB = sv("svg", { viewBox: "0 0 540 330", class: "stl-svg" }, pB);
  const rowR = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", text: "radius R" }, rowR);
  const sR = el("input", { type: "range", min: "1", max: "130", step: "0.5", value: String(st.R), class: "stl-range" }, rowR);
  const vR = el("b", { class: "stl-v" }, rowR);
  const rowL = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", text: "wavelength λ" }, rowL);
  const sL = el("input", { type: "range", min: "3", max: "11.5", step: "0.1", value: String(st.lam), class: "stl-range" }, rowL);
  const vL = el("b", { class: "stl-v" }, rowL);
  const rowA = el("div", { class: "stl-row" }, pB);
  el("span", { class: "stl-l", text: "neutrons" }, rowA);
  const b1 = el("button", { class: "stl-seg", text: "one wavelength" }, rowA);
  const b2 = el("button", { class: "stl-seg", text: "all of LoKI's: 3 to 11.5 Å" }, rowA);
  const say = el("div", { class: "stl-fb" }, pB);

  const L2 = c.L2, hx = c.half_x, hy = c.half_y, stop = c.stop;
  const lams = []; for (let l = c.lam_band[0]; l <= c.lam_band[1] + 1e-9; l += 0.25) lams.push(l);
  // the intensity at a distance r from the beam: spheres (radius in nm → Å), one λ or the band (flat spectrum)
  const Ir = (r) => {
    const th = Math.atan(r / L2) / 2, R = st.R * 10;
    const one = (lam) => Psphere(4 * Math.PI * Math.sin(th) / lam * R);
    if (!st.all) return one(st.lam);
    let s = 0; lams.forEach((l) => { s += one(l); }); return s / lams.length;
  };
  const ringR = () => { const q = 4.493 / (st.R * 10); const s = q * st.lam / (4 * Math.PI); return s >= 1 ? Infinity : L2 * Math.tan(2 * Math.asin(s)); };
  // panel A: the bank 1.0 m × 1.56 m in an image; colors: log of the intensity, 4 decades
  const pal = (t) => { t = Math.max(0, Math.min(1, t)); const a = [[16, 24, 48], [38, 70, 140], [40, 150, 170], [240, 200, 70], [255, 250, 220]]; const k = Math.min(3, Math.floor(t * 4)), u = t * 4 - k; return a[k].map((v, i) => Math.round(v + (a[k + 1][i] - v) * u)); };
  const A = { L: 58, R: W - 16, T: 12, B: H - 46 };
  const sx = (x) => A.L + (A.R - A.L) * (x + hx) / (2 * hx), sy = (y) => A.B - (A.B - A.T) * (y + hy) / (2 * hy);
  function drawA() {
    const ctx = cv.getContext("2d"), img = ctx.createImageData(cv.width, cv.height);
    for (let j = 0; j < cv.height; j++) for (let i = 0; i < cv.width; i++) {
      const x = -hx + 2 * hx * (i + 0.5) / cv.width, y = hy - 2 * hy * (j + 0.5) / cv.height;
      const inStop = Math.abs(x) < stop && Math.abs(y) < stop;
      const v = inStop ? 0 : Ir(Math.hypot(x, y));
      const col = inStop ? [12, 12, 12] : pal((Math.log10(Math.max(v, 1e-6)) + 4) / 4);
      const k = 4 * (j * cv.width + i); img.data[k] = col[0]; img.data[k + 1] = col[1]; img.data[k + 2] = col[2]; img.data[k + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    svA.innerHTML = "";
    const im = sv("image", { x: A.L, y: A.T, width: A.R - A.L, height: A.B - A.T, preserveAspectRatio: "none", href: cv.toDataURL() }, svA);
    im.style.imageRendering = "pixelated";
    sv("rect", { x: A.L, y: A.T, width: A.R - A.L, height: A.B - A.T, fill: "none", stroke: "var(--w-line2)" }, svA);
    [-0.5, -0.25, 0, 0.25, 0.5].forEach((v) => { sv("line", { x1: sx(v), x2: sx(v), y1: A.B, y2: A.B + 5, stroke: "var(--w-muted)" }, svA); sv("text", { x: sx(v), y: A.B + 17, "text-anchor": "middle", class: "stl-tk", text: v }, svA); });
    [-0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75].forEach((v) => { sv("line", { x1: A.L - 5, x2: A.L, y1: sy(v), y2: sy(v), stroke: "var(--w-muted)" }, svA); sv("text", { x: A.L - 8, y: sy(v) + 4, "text-anchor": "end", class: "stl-tk", text: v }, svA); });
    sv("text", { x: (A.L + A.R) / 2, y: H - 8, "text-anchor": "middle", class: "stl-ax", text: "x, across the beam (m)" }, svA);
    sv("text", { x: 13, y: (A.T + A.B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 13 ${(A.T + A.B) / 2})`, text: "y, across the beam, up (m)" }, svA);
    sv("text", { x: sx(0), y: sy(0) + 4, "text-anchor": "middle", class: "stl-tk", fill: "#fff", text: "stop" }, svA).style.fill = "#ddd";
    const rr = ringR();
    if (!st.all && isFinite(rr) && rr > stop) {
      const kx = (A.R - A.L) / (2 * hx), ky = (A.B - A.T) / (2 * hy);
      sv("ellipse", { cx: sx(0), cy: sy(0), rx: rr * kx, ry: rr * ky, fill: "none", stroke: "var(--w-hl)", "stroke-width": 1.4, "stroke-dasharray": "5 4" }, svA);
    }
  }
  function drawB() {
    svB.innerHTML = "";
    const f = frame(svB, { W: 540, H: 330, x: [0, 80], y: [1e-5, 1.5], logy: true, xticks: [0, 10, 20, 30, 40, 50, 60, 70, 80], xt: "distance from the beam on the bank, r (cm)", yt: "neutrons, relative to r = 0" });
    sv("rect", { x: f.X(0), y: f.T, width: f.X(100 * stop) - f.X(0), height: f.B - f.T, fill: "var(--w-muted)", opacity: 0.25 }, f.g);
    sv("text", { x: f.X(100 * stop) + 4, y: f.B - 24, class: "stl-tk", text: "beam stop" }, f.g);
    const xs = [], ys = []; for (let r = 0; r <= 80; r += 0.2) { xs.push(r); ys.push(Ir(r / 100)); }
    curve(f, xs, ys, { color: "var(--w-red)", w: 2 });
    const rr = ringR();
    if (!st.all && isFinite(rr) && rr < 0.8) {
      sv("line", { x1: f.X(100 * rr), x2: f.X(100 * rr), y1: f.T, y2: f.B, stroke: "var(--w-hl)", "stroke-dasharray": "5 4", "stroke-width": 1.4 }, f.g);
      sv("text", { x: f.X(100 * rr) + (rr > 0.6 ? -5 : 5), y: f.T + 14, "text-anchor": rr > 0.6 ? "end" : "start", class: "stl-t", text: `first dark ring, r = ${(100 * rr).toFixed(1)} cm` }, f.g);
    }
  }
  function words() {
    vR.textContent = `${st.R.toFixed(1)} nm`;
    vL.textContent = st.all ? "3–11.5 Å" : `${st.lam.toFixed(1)} Å`;
    sL.disabled = st.all;
    b1.classList.toggle("on", !st.all); b2.classList.toggle("on", st.all);
    const rr = ringR();
    if (!st.moved) {
      setStep(0);
      todo.innerHTML = "Spheres of radius <b>R = 5 nm</b> in the beam: the bright middle, and rings where the waves from the two sides of a particle cancel. <b>Move the radius</b> and watch the rings.";
    } else if (st.big_R == null) {
      setStep(1);
      todo.innerHTML = "At <b>λ = 6 Å</b>: find the <b>largest particles</b> whose first dark ring still lies <b>outside the beam stop</b> (3.5 cm from the beam). Larger ones would hide their rings behind it.";
    } else if (!st.seen_all) {
      setStep(2);
      todo.innerHTML = "LoKI does not send one wavelength: each pulse brings neutrons of <b>3 to 11.5 Å</b>. Press <b>all of LoKI's</b> and look at the rings.";
    } else {
      setStep(3);
      todo.innerHTML = "Compare the bank with one wavelength and with all of them (the two buttons), then answer the questions below the bench.";
    }
    if (st.all) { say.className = "stl-fb"; say.innerHTML = "All the wavelengths of LoKI at once, from 3 to 11.5 Å."; return; }
    if (!isFinite(rr) || rr > 0.8) { say.className = "stl-fb"; say.innerHTML = "The first dark ring of particles this small falls beyond the bank."; return; }
    if (rr < stop) { say.className = "stl-fb no"; say.innerHTML = `The first dark ring is at r = ${(100 * rr).toFixed(1)} cm: <b>behind the beam stop</b>. These particles are too large for this setting.`; return; }
    say.className = "stl-fb"; say.innerHTML = `R = ${st.R.toFixed(1)} nm, λ = ${st.lam.toFixed(1)} Å: read in B where the first dark ring sits (the dashed line).`;
  }
  function check() {
    if (st.big_R != null || st.all) return;
    const rr = ringR();
    if (Math.abs(st.lam - 6) < 0.05 && isFinite(rr) && rr >= stop && rr < stop * 1.08) { st.big_R = st.R; save(); }
  }
  function draw() { drawA(); drawB(); words(); }
  sR.oninput = () => { st.R = +sR.value; st.moved = true; check(); draw(); };
  sR.onchange = save;
  sL.oninput = () => { st.lam = +sL.value; check(); draw(); };
  sL.onchange = save;
  b1.onclick = () => { st.all = false; draw(); save(); };
  b2.onclick = () => { st.all = true; if (st.big_R != null) st.seen_all = true; draw(); save(); };
  draw();
}

export default { render };
