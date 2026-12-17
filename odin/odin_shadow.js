// "Where are the grains?" (kit.shadow_lab): the slice of the rock seen from above, turned on the stage, the beam from
// below and the camera on top. The student puts grains in the slice (click), moves them (drag), sizes them (wheel or
// slider), turns the rock (slider or play), and compares the profile of his model with the one the camera measured.
// The profiles of the model are computed here, on the grid of the Python side (kit._shadow_profile).
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
function sv(tag, attrs = {}, parent = null) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.appendChild(e);
  return e;
}
const COL = { H: "var(--w-cyan2)", dry: "var(--w-orange)" };

function render({ model, el: root }) {
  const c = model.get("ctx");
  let grains = (model.get("grains") || []).map(g => g.slice());
  let theta = model.get("theta") || 0, sel = grains.length - 1, kind = "H", radius = 0.15, playing = null;
  root.classList.add("sg");

  // ------------------------------------------------------------ the grid and the profiles (as kit._shadow_profile)
  const nx = Math.round(c.W / c.step), nz = Math.round(c.T / c.step);
  const bins = c.bins, nb = bins.length - 1, bw = bins[1] - bins[0];
  function profile(gs, th) {
    const a = th * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), h = new Float64Array(nb);
    for (let j = 0; j < nz; j++) {
      const z = -c.T / 2 + (j + 0.5) * c.step;
      for (let i = 0; i < nx; i++) {
        const x = -c.W / 2 + (i + 0.5) * c.step;
        let s = c.sigma_matrix;
        for (const [k, gx, gz, r] of gs) if ((x - gx) ** 2 + (z - gz) ** 2 <= r * r) s += c.ds[k];
        const xp = x * ca + z * sa, b = Math.floor((xp - bins[0]) / bw);
        if (b >= 0 && b < nb) h[b] += s;
      }
    }
    for (let b = 0; b < nb; b++) h[b] *= c.step * c.step / bw / 10;
    return h;
  }
  function misfit(gs, angles) {
    let sum = 0;
    for (const th of angles) {
      const p = profile(gs, th), m = c.measured[String(th)];
      let q = 0;
      for (let b = 0; b < nb; b++) q += (p[b] - m[b]) ** 2;
      sum += Math.sqrt(q / nb) / c.noise;
    }
    return sum / angles.length;
  }

  // ------------------------------------------------------------ layout
  const top = el("div", { class: "sg-bar" }, root);
  const tools = el("div", { class: "sg-tools" }, top);
  el("span", { class: "sg-l", text: "New grain:" }, tools);
  const kH = el("button", { class: "sg-k", text: "H-rich (water)" }, tools);
  const kD = el("button", { class: "sg-k", text: "Clast without H" }, tools);
  el("span", { class: "sg-l", text: "Size:" }, tools);
  const rIn = el("input", { type: "range", min: 0.05, max: 0.5, step: 0.01, class: "sg-range" }, tools);
  const rLab = el("span", { class: "sg-v" }, tools);
  const del = el("button", { class: "sg-b", text: "🗑 Remove the grain" }, tools);
  const clr = el("button", { class: "sg-b", text: "Remove all" }, tools);
  const row = el("div", { class: "sg-row" }, root);
  const left = el("div", { class: "sg-p" }, row);
  el("div", { class: "sg-h", text: "The slice, seen from above · click in the rock to put a grain, drag it to move it" }, left);
  const S = sv("svg", { viewBox: "-56 -60 112 120", class: "sg-svg" }, left);
  const right = el("div", { class: "sg-p" }, row);
  el("div", { class: "sg-h", text: "What the camera sees" }, right);
  const P = sv("svg", { viewBox: "0 0 520 330", class: "sg-svg" }, right);
  const meters = el("div", { class: "sg-meters" }, right);
  const turn = el("div", { class: "sg-turn" }, root);
  const play = el("button", { class: "sg-play", text: "▶ Turn" }, turn);
  el("span", { class: "sg-l", text: "Rock turned by θ =" }, turn);
  const tIn = el("input", { type: "range", min: 0, max: 180, step: 15, class: "sg-range sg-wide" }, turn);
  const tLab = el("span", { class: "sg-v" }, turn);
  const reveal = el("button", { class: "sg-b", text: "👁 Show the true slice" }, turn);

  // the stage (mm × 10 in the drawing: the rock is 8 × 2 mm)
  const defs = sv("defs", {}, S);
  const mk = sv("marker", { id: "sgar", viewBox: "0 0 10 10", refX: 5, refY: 5, markerWidth: 4, markerHeight: 4, orient: "auto" }, defs);
  sv("path", { d: "M0,0 L10,5 L0,10 z", fill: "var(--w-hl)" }, mk);
  sv("rect", { x: -56, y: -60, width: 112, height: 120, fill: "var(--w-field)" }, S);
  const beam = sv("g", {}, S);
  for (let i = -5; i <= 5; i++) sv("line", { x1: i * 9.5, y1: 58, x2: i * 9.5, y2: 47, stroke: "var(--w-hl)", "stroke-width": 0.6,
                                             "marker-end": "url(#sgar)", class: "sg-flow" }, beam);
  sv("text", { x: -54, y: 57, fill: "var(--w-hl)", "font-size": 3.4 }, S).textContent = "neutrons";
  sv("rect", { x: -52, y: -57, width: 104, height: 5, rx: 1, fill: "var(--w-line2)", stroke: "var(--w-muted)", "stroke-width": 0.4 }, S);
  sv("text", { x: 0, y: -50, fill: "var(--w-text2)", "font-size": 3.4, "text-anchor": "middle" }, S).textContent = "camera";
  const shadows = sv("g", {}, S);
  const rockG = sv("g", { class: "sg-tr" }, S);
  const rock = sv("rect", { x: -c.W * 5, y: -c.T * 5, width: c.W * 10, height: c.T * 10, rx: 0.6, fill: "#C79A6E",
                            stroke: "#F0D2B0", "stroke-width": 0.5 }, rockG);
  sv("circle", { cx: -c.W * 5 + 1.6, cy: 0, r: 0.9, fill: "#3B2A1A" }, rockG);          // a mark to follow the turn
  const gG = sv("g", {}, rockG);
  const tG = sv("g", {}, rockG);
  sv("circle", { cx: 0, cy: 0, r: 0.6, fill: "#3B2A1A" }, S);

  // the profile plot
  const X0 = 52, X1 = 505, Y0 = 290, Y1 = 18;
  const xs = x => X0 + (x - bins[0]) / (bins[nb] - bins[0]) * (X1 - X0);
  let ymax = 0;
  for (const k in c.measured) for (const v of c.measured[k]) ymax = Math.max(ymax, v);
  ymax *= 1.15;
  const ys = y => Y0 - y / ymax * (Y0 - Y1);
  sv("rect", { x: X0, y: Y1, width: X1 - X0, height: Y0 - Y1, fill: "var(--w-plot)", stroke: "var(--w-line)" }, P);
  for (let x = -4; x <= 4; x += 2) {
    sv("line", { x1: xs(x), x2: xs(x), y1: Y0, y2: Y1, stroke: "var(--w-grid)" }, P);
    const t = sv("text", { x: xs(x), y: Y0 + 14, "font-size": 11, "text-anchor": "middle", fill: "var(--w-text2)" }, P); t.textContent = x;
  }
  for (let k = 0; k <= 4; k++) {
    const v = ymax * k / 4.6, t = sv("text", { x: X0 - 6, y: ys(v) + 4, "font-size": 11, "text-anchor": "end", fill: "var(--w-text2)" }, P);
    t.textContent = v.toFixed(2);
  }
  sv("text", { x: (X0 + X1) / 2, y: Y0 + 30, "font-size": 12, "text-anchor": "middle", fill: "var(--w-text)" }, P).textContent = "x′ on the camera (mm)";
  const yl = sv("text", { x: 14, y: (Y0 + Y1) / 2, "font-size": 12, "text-anchor": "middle", fill: "var(--w-text)",
                          transform: `rotate(-90 14 ${(Y0 + Y1) / 2})` }, P);
  yl.textContent = "−ln T (Σ × length crossed)";
  const meas = sv("g", {}, P);
  const modl = sv("polyline", { fill: "none", stroke: "var(--w-cyan2)", "stroke-width": 2.2 }, P);
  const leg = sv("g", {}, P);
  sv("circle", { cx: 360, cy: 32, r: 2.5, fill: "#555" }, leg);
  sv("text", { x: 368, y: 36, "font-size": 11.5 }, leg).textContent = "measured by the camera";
  sv("line", { x1: 352, x2: 368, y1: 50, y2: 50, stroke: "var(--w-cyan2)", "stroke-width": 2.2 }, leg);
  const legM = sv("text", { x: 372, y: 54, "font-size": 11.5 }, leg);

  // ------------------------------------------------------------ drawing
  function rot(x, z) {                          // the rock turned by θ: the camera sees x′ = x cos θ + z sin θ
    const a = theta * Math.PI / 180;
    return [x * Math.cos(a) + z * Math.sin(a), -x * Math.sin(a) + z * Math.cos(a)];
  }
  function draw() {
    rockG.setAttribute("transform", `rotate(${theta})`);
    while (gG.firstChild) gG.firstChild.remove();
    while (tG.firstChild) tG.firstChild.remove();
    while (shadows.firstChild) shadows.firstChild.remove();
    grains.forEach(([k, x, z, r], i) => {
      // in the drawing, z goes up (toward the camera) at θ = 0: drawn at y = −10 z
      const cpt = sv("circle", { cx: 10 * x, cy: -10 * z, r: 10 * r, fill: COL[k], "fill-opacity": 0.92,
                                 stroke: i === sel ? "#fff" : "var(--w-line2)", "stroke-width": i === sel ? 0.8 : 0.3,
                                 class: "sg-grain", "data-i": i }, gG);
      void cpt;
      const [xp, zp] = rot(x, z);
      sv("rect", { x: 10 * (xp - r), y: -52, width: 20 * r, height: 52 - 10 * zp, fill: COL[k], opacity: 0.16 }, shadows);
    });
    if (model.get("hidden").length) {
      for (const [k, x, z, r] of model.get("hidden")) {
        sv("circle", { cx: 10 * x, cy: -10 * z, r: 10 * r, fill: "none", stroke: "#fff", "stroke-width": 0.5,
                       "stroke-dasharray": "1.2 1" }, tG);
        void k;
      }
    }
    // the profiles at θ (measured: only at the angles measured)
    while (meas.firstChild) meas.firstChild.remove();
    const xc = i => 0.5 * (bins[i] + bins[i + 1]);
    const m = c.measured[String(theta)];
    if (m) m.forEach((v, i) => sv("circle", { cx: xs(xc(i)), cy: ys(v), r: 2, fill: "#555" }, meas));
    const p = profile(grains, theta);
    modl.setAttribute("points", Array.from(p, (v, i) => `${xs(xc(i))},${ys(v)}`).join(" "));
    legM.textContent = grains.length ? "your model" : "the rock without grains";
    // meters
    const here = misfit(grains, [theta]), all = misfit(grains, c.angles);
    const pct = v => Math.max(0, Math.min(100, Math.round(100 / Math.max(v, 1))));
    meters.innerHTML = [["Match at θ = " + theta + "°", here], ["Match at every angle", all]].map(([l, v]) =>
      `<div class="sg-m"><span>${l}</span><div class="sg-mb"><div style="width:${pct(v)}%;background:${v < 1.3 ? "var(--w-green)" : v < 2.5 ? "var(--w-hl)" : "var(--w-red)"}"></div></div><b>${pct(v)} %</b></div>`).join("") +
      `<div class="sg-note">100 %: your model explains everything the camera sees (up to its noise).</div>`;
    // tools
    kH.classList.toggle("on", kind === "H"); kD.classList.toggle("on", kind === "dry");
    rIn.value = radius; rLab.textContent = `${Math.round(2000 * radius)} µm across`;
    del.disabled = sel < 0;
    tIn.value = theta; tLab.textContent = `${theta}°`;
  }
  function save() {
    model.set("grains", grains.map(g => g.slice()));
    model.set("theta", theta);
    model.save_changes();
  }

  // ------------------------------------------------------------ interaction
  function rockXZ(e) {                          // the pointer, in the coordinates of the rock (mm)
    const pt = S.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY;
    const q = pt.matrixTransform(rockG.getScreenCTM().inverse());
    return [q.x / 10, -q.y / 10];
  }
  const inside = (x, z) => Math.abs(x) <= c.W / 2 && Math.abs(z) <= c.T / 2;
  let drag = null;
  S.addEventListener("pointerdown", e => {
    const [x, z] = rockXZ(e);
    const t = e.target.closest ? e.target.closest(".sg-grain") : null;
    if (t) {
      sel = +t.getAttribute("data-i");
      [kind, , , radius] = grains[sel];
      drag = [x - grains[sel][1], z - grains[sel][2]];
    } else if (inside(x, z)) {
      grains.push([kind, +x.toFixed(2), +z.toFixed(2), radius]);
      sel = grains.length - 1;
      drag = [0, 0];
    } else return;
    S.setPointerCapture(e.pointerId);
    draw();
  });
  S.addEventListener("pointermove", e => {
    if (!drag || sel < 0) return;
    let [x, z] = rockXZ(e);
    x = Math.max(-c.W / 2, Math.min(c.W / 2, x - drag[0]));
    z = Math.max(-c.T / 2, Math.min(c.T / 2, z - drag[1]));
    grains[sel][1] = +x.toFixed(2); grains[sel][2] = +z.toFixed(2);
    draw();
  });
  S.addEventListener("pointerup", () => { if (drag) { drag = null; save(); } });
  S.addEventListener("wheel", e => {            // the wheel sizes the grain chosen
    if (sel < 0) return;
    e.preventDefault();
    radius = Math.max(0.05, Math.min(0.5, +(grains[sel][3] + (e.deltaY < 0 ? 0.01 : -0.01)).toFixed(2)));
    grains[sel][3] = radius;
    draw(); save();
  }, { passive: false });
  kH.onclick = () => { kind = "H"; if (sel >= 0) { grains[sel][0] = "H"; save(); } draw(); };
  kD.onclick = () => { kind = "dry"; if (sel >= 0) { grains[sel][0] = "dry"; save(); } draw(); };
  rIn.oninput = () => { radius = +rIn.value; if (sel >= 0) grains[sel][3] = radius; draw(); };
  rIn.onchange = save;
  del.onclick = () => { if (sel >= 0) { grains.splice(sel, 1); sel = grains.length - 1; draw(); save(); } };
  clr.onclick = () => { grains = []; sel = -1; draw(); save(); };
  tIn.oninput = () => { theta = +tIn.value; draw(); };
  tIn.onchange = save;
  play.onclick = () => {                        // turn the rock from 0 to 180°, one measured angle after the other
    if (playing) { clearInterval(playing); playing = null; play.textContent = "▶ Turn"; save(); return; }
    play.textContent = "⏸ Stop";
    theta = theta >= 180 ? 0 : theta;
    playing = setInterval(() => {
      theta += 15;
      if (theta > 180) { clearInterval(playing); playing = null; theta = 180; play.textContent = "▶ Turn"; save(); }
      draw();
    }, 450);
  };
  reveal.onclick = () => { model.set("revealed", true); model.save_changes(); };
  model.on("change:hidden", draw);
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
