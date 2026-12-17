// The control room of ODIN's camera (odin_console.py): an animated beamline, the controls, dial gauges and the
// screen of the camera. The gauges are computed here, at once, from the same rules as odin_console.plan (Python);
// Python counts the images (count_request) and sends the frames of the image building up.
const NS = "http://www.w3.org/2000/svg";

function fmtT(s) {
  if (s < 120) return `${Math.round(s)} s`;
  const m = Math.floor(Math.round(s) / 60), r = Math.round(s) % 60;
  return r ? `${m} min ${r} s` : `${m} min`;
}
function thousands(x) { return Math.round(x).toString().replace(/\B(?=(\d{3})+(?!\d))/g, " "); }
function el(tag, attrs = {}, parent = null, ns = false) {
  const e = ns ? document.createElementNS(NS, tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v);
  }
  if (parent) parent.appendChild(e);
  return e;
}
const svg = (tag, attrs, parent) => el(tag, attrs, parent, true);

// Maja's limits (kit: BLUR_MAX_MM, PIX_MAX_MM, NOISE_MAX)
const limits = c => c.limits || { blur_mm: c.grain_mm / 2, pix_mm: c.grain_mm / 2, noise: c.contrast / c.rose };

export function plan(c, s) {
  const LIM = limits(c);
  const rate = c.rate[s.D.toFixed(2)] * (128 / s.px) ** 2;
  const geo = s.l_mm * s.D * 1000 / c.L_mm, scint = c.scint[s.px];
  const blur = Math.hypot(geo, scint), pix = c.field_mm / s.px;
  // the dark of the camera adds its noise twice, in the image and in the dark subtracted: its read noise and the
  // Poisson noise of its dark current (c.dark: odin_camera.ctx; its offset is not noise; 2026-12-14)
  const dk = c.dark || { read: 0, cur128: 0 };
  const darkVar = dk.read ** 2 + dk.cur128 * (128 / s.px) ** 2 * s.t;
  const n1 = rate * c.T * s.t, noisePx = Math.sqrt(n1 + 2 * darkVar) / n1;
  const nGrain = Math.max(1, Math.PI / 4 * (c.grain_mm / pix) ** 2);
  const noise = noisePx / Math.sqrt(nGrain);
  return { rate, geo, scint, blur, pix, n1, noisePx, nGrain, noise, room: s.l_mm - c.radius_mm,
           ok: { blur: blur <= LIM.blur_mm + 1e-9, pix: pix <= LIM.pix_mm + 1e-9, noise: noise <= LIM.noise,
                 room: s.l_mm >= c.radius_mm + 1 } };
}
function kindOf(s) { return s.shutter === "closed" ? "dark" : (s.place !== "in" ? "open beam" : "meteorite"); }
export function titleOf(s) {
  const k = kindOf(s);
  return `${k}, ${s.px} px, pinhole ${Math.round(1000 * s.D)} mm, l ${s.l_mm} mm, ${fmtT(s.t)}` +
         (k === "meteorite" ? `, ${s.rot}°` : "");
}

function render({ model, el: root }) {
  const c = model.get("ctx");
  const LIM = limits(c);
  let s = Object.assign({}, model.get("settings"));
  root.classList.add("oc");

  // ---------------------------------------------------------------- the beamline, seen from above
  const top = el("div", { class: "oc-pn oc-syn" }, root);
  el("div", { class: "oc-h", text: "ODIN · imaging station · seen from above" }, top);
  const S = svg("svg", { viewBox: "0 0 1000 250", class: "oc-svg" }, top);
  const defs = svg("defs", {}, S);
  const g1 = svg("radialGradient", { id: "ocglow" }, defs);
  svg("stop", { offset: "0%", "stop-color": "var(--w-beam)" }, g1);
  svg("stop", { offset: "100%", "stop-color": "var(--w-hl)", "stop-opacity": "0" }, g1);
  const g2 = svg("linearGradient", { id: "ocbeam", x1: "0", x2: "1" }, defs);
  svg("stop", { offset: "0%", "stop-color": "var(--w-hl)", "stop-opacity": "0.55" }, g2);
  svg("stop", { offset: "100%", "stop-color": "var(--w-hl)", "stop-opacity": "0.18" }, g2);
  const Y = 120;
  // source and guide
  svg("circle", { cx: 38, cy: Y, r: 34, fill: "url(#ocglow)", class: "oc-pulse" }, S);
  svg("circle", { cx: 38, cy: Y, r: 9, fill: "var(--w-beam)" }, S);
  svg("text", { x: 38, y: Y + 52, class: "oc-lab", "text-anchor": "middle" }, S).textContent = "source";
  svg("rect", { x: 60, y: Y - 9, width: 120, height: 18, rx: 3, fill: "var(--w-field)", stroke: "var(--w-faint)" }, S);
  svg("text", { x: 120, y: Y + 34, class: "oc-lab", "text-anchor": "middle" }, S).textContent = "guide + choppers";
  for (const x of [100, 150]) {                 // spinning choppers
    const ch = svg("g", { class: "oc-spin", style: `transform-origin:${x}px ${Y}px` }, S);
    svg("circle", { cx: x, cy: Y, r: 15, fill: "var(--w-line2)", stroke: "var(--w-muted)", "stroke-width": 1.2 }, ch);
    svg("path", { d: `M${x} ${Y} L${x + 15} ${Y - 4} A15 15 0 0 1 ${x + 15} ${Y + 4} Z`, fill: "var(--w-field)" }, ch);
  }
  // pinhole wheel: four holes, the chosen one turned into the beam
  const PX = 215;
  svg("text", { x: PX, y: Y + 66, class: "oc-lab", "text-anchor": "middle" }, S).textContent = "pinhole wheel";
  const wheel = svg("g", { class: "oc-tr", style: `transform-origin:${PX}px ${Y}px` }, S);
  svg("circle", { cx: PX, cy: Y, r: 46, fill: "var(--w-line2)", stroke: "var(--w-muted)", "stroke-width": 1.5 }, wheel);
  c.pinholes.forEach((d, i) => {
    const a = -i * 90 * Math.PI / 180, x = PX + 30 * Math.cos(a) * 0 - 30 * Math.sin(a) * 0;
    const g = svg("g", { transform: `rotate(${i * 90} ${PX} ${Y})` }, wheel);
    svg("circle", { cx: PX - 30, cy: Y, r: 2 + 2.2 * d * 100, fill: "var(--w-field)", stroke: "var(--w-hl)", "stroke-width": 0.8 }, g);
    void x; void a;
  });
  svg("circle", { cx: PX, cy: Y, r: 5, fill: "var(--w-muted)" }, wheel);
  const pinLab = svg("text", { x: PX, y: Y - 58, class: "oc-val", "text-anchor": "middle" }, S);
  // shutter
  const SX = 300;
  svg("rect", { x: SX - 16, y: Y - 70, width: 32, height: 26, rx: 3, fill: "var(--w-field)", stroke: "var(--w-faint)" }, S);
  const shut = svg("rect", { x: SX - 11, y: Y - 64, width: 22, height: 56, rx: 2, class: "oc-tr oc-shut" }, S);
  const shutLab = svg("text", { x: SX, y: Y + 66, class: "oc-lab", "text-anchor": "middle" }, S);
  // the beam: from the pinhole to the scintillator (cut at the shutter when it is closed)
  const beam = svg("polygon", { fill: "url(#ocbeam)", class: "oc-beam" }, S);
  const flow = svg("g", {}, S);
  const flows = [-1, -0.5, 0, 0.5, 1].map(k => svg("line", { class: "oc-flow", "data-k": k }, flow));
  svg("line", { x1: 380, y1: Y, x2: 560, y2: Y, stroke: "var(--w-muted)", "stroke-dasharray": "2 5" }, S);
  svg("text", { x: 470, y: Y - 8, class: "oc-lab", "text-anchor": "middle" }, S).textContent = "L = 10.5 m (not to scale)";
  for (const x of [372, 568]) svg("path", { d: `M${x - 5} ${Y + 8} l6 -16 M${x + 1} ${Y + 8} l6 -16`, stroke: "var(--w-muted)" }, S);
  // the sample stage, the rock, its circle of rotation; the scintillator, mirror and camera
  const RX = 680, k = 7.2;                         // rotation axis; drawing units per mm around the rock
  const stage = svg("g", { class: "oc-tr" }, S);
  svg("circle", { cx: RX, cy: Y, r: c.radius_mm * k + 6, fill: "var(--w-btn)", stroke: "var(--w-faint)" }, stage);
  const sweep = svg("circle", { cx: RX, cy: Y, r: c.radius_mm * k, fill: "none", "stroke-dasharray": "4 4",
                                "stroke-width": 1.2 }, stage);
  const rock = svg("rect", { x: RX - c.rock_mm[1] * k / 2, y: Y - c.rock_mm[0] * k / 2, width: c.rock_mm[1] * k,
                             height: c.rock_mm[0] * k, rx: 2, class: "oc-tr oc-rock",
                             style: `transform-origin:${RX}px ${Y}px` }, stage);
  const rockLab = svg("text", { x: RX, y: Y + c.radius_mm * k + 26, class: "oc-lab", "text-anchor": "middle" }, stage);
  const det = svg("g", { class: "oc-tr" }, S);
  svg("rect", { x: -4, y: Y - 62, width: 8, height: 124, rx: 2, fill: "var(--w-green)", class: "oc-scint" }, det);
  svg("text", { x: 8, y: Y + 72, class: "oc-lab oc-green", "text-anchor": "start" }, det).textContent = "scintillator";
  // the mirror at 45° (her remark of 2026-12-10): the light of the scintillator, horizontal, turns up to the camera
  svg("path", { d: `M4 ${Y} L61 ${Y}`, stroke: "var(--w-blue2)", "stroke-dasharray": "3 3", class: "oc-light" }, det);
  svg("line", { x1: 61 - 24, y1: Y + 24, x2: 61 + 24, y2: Y - 24, stroke: "var(--w-text)", "stroke-width": 3,
                "stroke-linecap": "round" }, det);
  svg("text", { x: 64, y: Y + 50, class: "oc-lab", "text-anchor": "middle" }, det).textContent = "mirror";
  svg("path", { d: `M61 ${Y} L61 ${Y - 78}`, stroke: "var(--w-blue2)", "stroke-dasharray": "3 3", class: "oc-light" }, det);
  svg("rect", { x: 38, y: Y - 120, width: 46, height: 42, rx: 5, fill: "var(--w-line2)", stroke: "var(--w-muted)" }, det);
  svg("circle", { cx: 61, cy: Y - 78, r: 7, fill: "var(--w-field)", stroke: "var(--w-muted)" }, det);
  const camLab = svg("text", { x: 61, y: Y - 95, class: "oc-lab", "text-anchor": "middle" }, det);
  const dimL = svg("line", { y1: Y + 78, y2: Y + 78, stroke: "var(--w-text)", "marker-start": "", "stroke-width": 1 }, S);
  const dimLab = svg("text", { y: Y + 96, class: "oc-val", "text-anchor": "middle" }, S);
  const hitLab = svg("text", { x: 820, y: 22, class: "oc-warn", "text-anchor": "middle" }, S);

  function scintX(l) {                              // to scale up to 20 mm, then shortened (log) up to 100 mm
    return RX + k * Math.min(l, 20) + (l > 20 ? 60 * Math.log(l / 20) / Math.log(5) : 0);
  }

  // ---------------------------------------------------------------- the three panels
  const row = el("div", { class: "oc-row" }, root);
  const pc = el("div", { class: "oc-pn" }, row);
  el("div", { class: "oc-h", text: "Controls" }, pc);
  const pg = el("div", { class: "oc-pn" }, row);
  el("div", { class: "oc-h", text: "Your image, before you count it" }, pg);
  const pm = el("div", { class: "oc-pn" }, row);
  el("div", { class: "oc-h", text: "Camera" }, pm);

  function ctlRow(label, tip) {
    const r = el("div", { class: "oc-ctl" }, pc);
    el("div", { class: "oc-cl", text: label, title: tip || "" }, r);
    return el("div", { class: "oc-cv" }, r);
  }
  function segmented(parent, opts, key, conv = x => x) {
    const box = el("div", { class: "oc-seg" }, parent);
    const bs = opts.map(([lab, v, sub]) => {
      const b = el("button", { class: "oc-sb" }, box);
      b.innerHTML = lab + (sub ? `<small>${sub}</small>` : "");
      b.onclick = () => set({ [key]: conv(v) });
      return [b, v];
    });
    return () => bs.forEach(([b, v]) => b.classList.toggle("on", s[key] === v));
  }
  // shutter: a switch
  const shV = ctlRow("Shutter", "Closed: no neutron reaches the rock.");
  const sw = el("button", { class: "oc-switch" }, shV);
  el("span", { class: "oc-knob" }, sw);
  const swLab = el("span", { class: "oc-swl" }, shV);
  sw.onclick = () => set({ shutter: s.shutter === "open" ? "closed" : "open" });
  const upPlace = segmented(ctlRow("Rock", "The sample stage can move the rock out of the beam."),
                            [["in the beam", "in"], ["out of the beam", "out"]], "place");
  // rotation: a dial and two buttons
  const rotV = ctlRow("Rotation", "The angle of the rotation stage.");
  const rb1 = el("button", { class: "oc-sb oc-small", text: "− 15°" }, rotV);
  const dial = svg("svg", { viewBox: "0 0 60 60", class: "oc-dial" }, rotV);
  svg("circle", { cx: 30, cy: 30, r: 26, fill: "var(--w-field)", stroke: "var(--w-faint)", "stroke-width": 2 }, dial);
  const dialRock = svg("rect", { x: 26, y: 12, width: 8, height: 36, rx: 1.5, fill: "#B07A4A", class: "oc-tr",
                                 style: "transform-origin:30px 30px" }, dial);
  const rb2 = el("button", { class: "oc-sb oc-small", text: "+ 15°" }, rotV);
  const rotLab = el("span", { class: "oc-digit" }, rotV);
  rb1.onclick = () => set({ rot: Math.max(0, s.rot - 15) });
  rb2.onclick = () => set({ rot: Math.min(180, s.rot + 15) });
  if (c.rotation === false) {                     // module 1: the rock is not turned yet (her remark of 2026-12-10)
    rotV.parentElement.classList.add("oc-off");
    rotV.parentElement.title = "The rock stays at 0° here: turning it comes with the tomography.";
    rb1.disabled = rb2.disabled = true;
    el("span", { class: "oc-swl", text: "turning comes with the tomography" }, rotV);
  }
  // pinhole: four holes
  const pinV = ctlRow("Pinhole D", "The hole the beam comes through, 10.5 m before the rock.");
  const pinBs = c.pinholes.map(d => {
    const b = el("button", { class: "oc-hole", title: `${Math.round(1000 * d)} mm` }, pinV);
    el("span", { style: `width:${6 + 4 * d * 100}px;height:${6 + 4 * d * 100}px` }, b);
    el("small", { text: `${Math.round(1000 * d)} mm` }, b);
    b.onclick = () => set({ D: d });
    return [b, d];
  });
  // distance: a slider over the positions of the scintillator
  const dV = ctlRow("Distance l", "From the rock to the scintillator.");
  const dIn = el("input", { type: "range", min: 0, max: c.distances.length - 1, step: 1, class: "oc-range" }, dV);
  const dLab = el("span", { class: "oc-digit" }, dV);
  dIn.oninput = () => set({ l_mm: c.distances[+dIn.value] });
  const upCam = segmented(ctlRow("Camera", "The camera and its scintillator."),
                          Object.keys(c.scint).map(px => [`${px} px`, +px, `${(1000 * c.field_mm / px).toFixed(1)} µm`]),
                          "px");
  // exposure: a stepper with a digital display
  // exposure: a slider in whole minutes (her request of 2026-12-16: 7, 8 or 9 min may suit better than 5 or 10);
  // the picture and the gauges follow while it moves, the setting is saved when it is let go
  const eV = ctlRow("Exposure", "How long the camera counts, in whole minutes.");
  const eIn = el("input", { type: "range", min: "1", max: String(Math.max(1, Math.round(Math.max(...c.exposures) / 60))), step: "1", class: "oc-range" }, eV);
  const eLab = el("span", { class: "oc-digit oc-wide" }, eV);
  eIn.oninput = () => { if (model.get("busy")) return; s = Object.assign({}, s, { t: 60 * +eIn.value }); model.set("settings", s); update(); };
  eIn.onchange = () => { if (!model.get("busy")) model.save_changes(); };
  const fileV = ctlRow("File title", "Written by the instrument from its settings, as at ESS.");
  const fileLab = el("span", { class: "oc-file" }, fileV);
  const go = el("button", { class: "oc-count" }, pc);
  const nicos = el("pre", { class: "oc-nicos" }, pc);
  go.onclick = () => { if (!model.get("busy")) { model.set("count_request", model.get("count_request") + 1); model.save_changes(); } };

  // gauges: three dials and three readouts
  const gw = el("div", { class: "oc-gauges" }, pg);
  function dialGauge(label, max, limit, unit, digits, tip) {
    const b = el("div", { class: "oc-g", title: tip }, gw);
    const v = svg("svg", { viewBox: "0 0 120 74" }, b);
    const arc = (a0, a1, col, w) => {
      const p = a => [60 + 48 * Math.cos(Math.PI * (1 - a)), 64 - 48 * Math.sin(Math.PI * (1 - a))];
      const [x0, y0] = p(a0), [x1, y1] = p(a1);
      svg("path", { d: `M${x0} ${y0} A48 48 0 0 1 ${x1} ${y1}`, stroke: col, "stroke-width": w, fill: "none" }, v);
    };
    const f = Math.min(1, limit / max);
    arc(0, f, "var(--w-green)", 8); arc(f, 1, "var(--w-red)", 8);
    for (let i = 0; i <= 4; i++) {
      const a = Math.PI * (1 - i / 4);
      svg("line", { x1: 60 + 38 * Math.cos(a), y1: 64 - 38 * Math.sin(a), x2: 60 + 33 * Math.cos(a),
                    y2: 64 - 33 * Math.sin(a), stroke: "var(--w-muted)" }, v);
    }
    const needle = svg("line", { x1: 60, y1: 64, x2: 60, y2: 20, stroke: "var(--w-text)", "stroke-width": 2.5,
                                 "stroke-linecap": "round", class: "oc-tr", style: "transform-origin:60px 64px" }, v);
    svg("circle", { cx: 60, cy: 64, r: 4, fill: "var(--w-text)" }, v);
    el("div", { class: "oc-gl", text: label }, b);
    const val = el("div", { class: "oc-gv" }, b);
    el("div", { class: "oc-gr", text: `Maja: at most ${limit < 1 ? (100 * limit).toFixed(1) : limit} ${unit}` }, b);
    return (x, ok, detail) => {
      needle.style.transform = `rotate(${-90 + 180 * Math.min(1.04, x / max)}deg)`;
      val.innerHTML = `<span class="oc-led ${ok ? "g" : "r"}"></span>${(unit === "%" ? 100 * x : x).toFixed(digits)} ${unit}`;
      val.title = detail;
    };
  }
  const gBlur = dialGauge("Blur", 150, 1000 * LIM.blur_mm, "µm", 1, "How much a point of the rock is spread on the camera: by the pinhole " +
    "(its size D and the distance l) and by the scintillator itself (100 µm for the thick one, 20 µm for the thin one).");
  const gPix = dialGauge("Pixel", 120, 1000 * LIM.pix_mm, "µm", 1, "The size of one pixel of the camera on the rock.");
  const gNoise = dialGauge("Noise over a grain", 0.008, LIM.noise, "%", 2,
    "N counted neutrons fluctuate by √N: the relative noise of one pixel is 1/√N. Longer exposures and larger pinholes " +
    "give more neutrons; more pixels on a grain average the noise.");
  const rd = el("div", { class: "oc-reads" }, pg);
  const read = (lab, tip) => { const r = el("div", { class: "oc-read", title: tip }, rd); el("span", { text: lab }, r); return el("b", {}, r); };
  const rN = read("Neutrons per pixel", "Counted by one pixel behind the rock during the exposure.");
  const rT = read("Exposure of this image", "Every second is taken from the beam time of the Mars team.");
  const rR = read("Room to turn", "The rock turns later: it must stay clear of the scintillator (at least 1 mm).");

  // the camera: its screen, the progress of the count, what was written
  const scrRow = el("div", { class: "oc-scrrow" }, pm);
  const scr = el("div", { class: "oc-screen" }, scrRow);
  const cv = el("canvas", { width: 128, height: 128 }, scr);
  const none = el("div", { class: "oc-none", text: "no image yet" }, scr);
  // the scale of the screen: counts per pixel, from black to white (her remark of 2026-12-10)
  const scale = el("div", { class: "oc-scale" }, scrRow);
  el("div", { class: "oc-sbar" }, scale);
  const ticks = el("div", { class: "oc-sticks" }, scale);
  const tickLabs = [1, 0.75, 0.5, 0.25, 0].map(() => el("span", { text: "" }, ticks));
  el("div", { class: "oc-sunit", text: "counts per pixel" }, scale);
  const bar = el("div", { class: "oc-bar" }, pm);
  const barIn = el("div", {}, bar);
  const st = el("div", { class: "oc-status" }, pm);
  const used = el("div", { class: "oc-used" }, pm);

  function set(ch) {
    if (model.get("busy")) return;
    s = Object.assign({}, s, ch);
    model.set("settings", s);
    model.save_changes();
    update();
  }

  function update() {
    const p = plan(c, s);
    const open = s.shutter === "open", inb = s.place === "in";
    // beamline
    wheel.style.transform = `rotate(${-90 * c.pinholes.indexOf(s.D)}deg)`;
    pinLab.textContent = `D = ${Math.round(1000 * s.D)} mm`;
    shut.style.transform = open ? "translateY(0px)" : "translateY(58px)";
    shut.setAttribute("fill", open ? "var(--w-muted)" : "var(--w-red)");
    shutLab.textContent = `shutter ${s.shutter}`;
    shutLab.setAttribute("class", open ? "oc-lab" : "oc-lab oc-red");
    const xd = scintX(s.l_mm), hp = 2 + 2.2 * s.D * 100, end = open ? xd : SX - 12;
    const spread = open ? 40 + 6 * s.D * 100 : hp + 2;
    beam.setAttribute("points", `${PX - 30},${Y - hp} ${end},${Y - spread} ${end},${Y + spread} ${PX - 30},${Y + hp}`);
    flows.forEach(f => {
      const kk = +f.getAttribute("data-k");
      f.setAttribute("x1", PX - 30); f.setAttribute("y1", Y + kk * hp * 0.6);
      f.setAttribute("x2", end); f.setAttribute("y2", Y + kk * spread * 0.6);
    });
    stage.style.transform = inb ? "translateY(0px)" : "translateY(-112px)";
    rock.style.transform = `rotate(${s.rot}deg)`;
    rockLab.textContent = inb ? `rock, ${s.rot}°` : `rock, ${s.rot}°, out of the beam`;
    det.style.transform = `translateX(${xd}px)`;
    camLab.textContent = `${s.px} px`;
    dimL.setAttribute("x1", RX); dimL.setAttribute("x2", xd);
    dimLab.setAttribute("x", (RX + xd) / 2);
    dimLab.textContent = `l = ${s.l_mm} mm` + (s.l_mm > 20 ? " (drawn shorter)" : "");
    sweep.setAttribute("stroke", p.ok.room ? "var(--w-muted)" : "var(--w-red)");
    hitLab.textContent = p.ok.room ? "" : "⚠ the rock would hit the scintillator when it turns";
    // controls
    sw.classList.toggle("on", open);
    swLab.textContent = open ? "OPEN" : "CLOSED";
    swLab.className = "oc-swl " + (open ? "g" : "r");
    upPlace();
    dialRock.style.transform = `rotate(${s.rot}deg)`;
    rotLab.textContent = `${s.rot}°`;
    pinBs.forEach(([b, d]) => b.classList.toggle("on", d === s.D));
    dIn.value = c.distances.indexOf(s.l_mm);
    dLab.textContent = `${s.l_mm} mm`;
    upCam();
    eLab.textContent = fmtT(s.t);
    eIn.value = String(Math.max(1, Math.round(s.t / 60))); eIn.disabled = !!model.get("busy");
    fileLab.textContent = titleOf(s);
    // gauges
    gBlur(1000 * p.blur, p.ok.blur, "the blur of the pinhole and that of the scintillator together, √(a² + b²)");
    gPix(1000 * p.pix, p.ok.pix, `${c.field_mm} mm ÷ ${s.px} pixels`);
    gNoise(p.noise, p.ok.noise, `one pixel ${(100 * p.noisePx).toFixed(1)} % (1/√${thousands(p.n1)}) ÷ √${p.nGrain.toFixed(1)} pixels on a grain`);
    rN.textContent = thousands(p.n1);
    rT.textContent = fmtT(s.t);
    rR.innerHTML = `<span class="oc-led ${p.ok.room ? "g" : "r"}"></span>${p.room.toFixed(2)} mm`;
    // count or NICOS
    const isN = model.get("nicos");
    go.style.display = isN ? "none" : "";
    nicos.style.display = isN ? "" : "none";
    if (isN) {
      nicos.textContent = `move(sample_holder, '${c.sample}', choppers, 'natural', pinhole, ${s.D}, diffuser, 'in')\n` +
        `move(detector_distance, ${s.l_mm}, shutter, '${s.shutter}', stage_x, ${inb ? 0 : 500}, stage_rot, ${s.rot})\n` +
        `radiograph(${s.t}, '${titleOf(s)}', ${s.px})`;
    }
    busy();
  }

  function busy() {
    const b = model.get("busy");
    go.disabled = b;
    go.innerHTML = b ? "<span class='oc-led a'></span>COUNTING…" : "▶ COUNT";
    root.classList.toggle("oc-busy", b);
    barIn.style.width = `${100 * model.get("progress")}%`;
  }

  function frame() {
    const f = model.get("frame");
    if (!f || !f.data) return;
    const n = f.n, raw = atob(f.data), ctx2 = cv.getContext("2d");
    cv.width = n; cv.height = n;
    const im = ctx2.createImageData(n, n);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const v = raw.charCodeAt((n - 1 - y) * n + x), i = 4 * (y * n + x);   // (row 0 at the bottom)
      im.data[i] = v * 0.93; im.data[i + 1] = v * 0.98; im.data[i + 2] = v; im.data[i + 3] = 255;
    }
    ctx2.putImageData(im, 0, 0);
    none.style.display = "none";
    if (f.vmax) [1, 0.75, 0.5, 0.25, 0].forEach((q, i) => {
      const v = q * f.vmax;
      tickLabs[i].textContent = v >= 1000 ? Math.round(v).toLocaleString("en").replace(/,/g, " ") : v === 0 ? "0" : v.toFixed(v < 10 ? 1 : 0);
    });
  }

  model.on("change:busy", busy);
  model.on("change:progress", busy);
  model.on("change:frame", frame);
  model.on("change:status", () => { st.innerHTML = model.get("status"); });
  model.on("change:used", () => { used.innerHTML = model.get("used"); });
  model.on("change:nicos", update);
  st.innerHTML = model.get("status");
  used.innerHTML = model.get("used");
  update();
  frame();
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
