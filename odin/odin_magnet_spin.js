// The spin bench of the magnet modules (experiments/magnet_field, module 1, kit.spin_bench). A · a neutron flies
// through a field region (B along x, into the screen) and its spin turns about it, φ = c λ B L; the student sets λ, B,
// L and fires. B · two tasks: a guess (8 Å against 4 Å), then make the spin leave upside down. C · the hidden field of
// the sample: the student fires neutrons of chosen wavelengths, each angle a point of φ against λ, and drags a line
// through zero; its slope gives ∫B dl. Model "state" (Python keeps it): pred, shots, flip, hidden, slope.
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
const TAU = 2 * Math.PI;
const deg = (a) => (a * 180 / Math.PI);

function render({ model, el: root }) {
  const c = model.get("ctx");
  const C = c.c;                                       // rad per (Å · T · m)
  const st = Object.assign({ pred: null, shots: [], flip: false, hidden: [], slope: null, ok3: false }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "mg");
  el("div", { class: "stl-k", text: "The spin bench · a neutron crosses a magnetic field" }, root);

  // ------------------------------------------------------------------ A: the flight
  const pA = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "A · Fire a neutron through the field" }, pA);
  const g = sv("svg", { viewBox: "0 0 900 250", class: "stl-svg mg-wide" }, pA);
  const ctl = el("div", { class: "mg-ctl" }, pA);
  const slider = (lab, min, max, step, val, unit, digits) => {
    const r = el("div", { class: "stl-row" }, ctl);
    el("span", { class: "stl-l", text: lab }, r);
    const s = el("input", { type: "range", min, max, step, value: val, class: "stl-range" }, r);
    const v = el("b", { class: "stl-v" }, r);
    const sub = el("span", { class: "mg-sub" }, r);
    const upd = () => { v.textContent = `${(+s.value).toFixed(digits)} ${unit}`; };
    upd();
    return { s, v, sub, upd };
  };
  const sL = slider("wavelength λ", 1, 10, 0.1, 4, "Å", 1);
  const sB = slider("field B", 0, 3, 0.01, 0.5, "mT", 2);
  const sD = slider("length L", 1, 20, 0.5, 11, "mm", 1);
  const rowF = el("div", { class: "stl-row" }, ctl);
  const fire = el("button", { class: "stl-go", text: "▶ Fire" }, rowF);
  const readA = el("span", { class: "stl-read" }, rowF);

  // ------------------------------------------------------------------ B: the tasks
  const pB = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "B · Two tasks" }, pB);
  const t1 = el("div", { class: "mg-task" }, pB);
  const t2 = el("div", { class: "mg-task" }, pB);

  // ------------------------------------------------------------------ C: the hidden field
  const pC = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: `C · The hidden field of your sample: ${c.what}` }, pC);
  const lockC = el("div", { class: "stl-todo" }, pC);
  const gridC = el("div", { class: "stl-two" }, pC);
  const cL = el("div", {}, gridC), cR = el("div", {}, gridC);
  const gC = sv("svg", { viewBox: "0 0 440 230", class: "stl-svg" }, cL);
  const rowC = el("div", { class: "stl-row" }, cL);
  el("span", { class: "stl-l", text: "wavelength λ" }, rowC);
  const hL = el("input", { type: "range", min: 1, max: 10, step: 0.1, value: 3, class: "stl-range" }, rowC);
  const hLv = el("b", { class: "stl-v" }, rowC);
  const rowC2 = el("div", { class: "stl-row" }, cL);
  const fire2 = el("button", { class: "stl-go", text: "▶ Fire through the sample" }, rowC2);
  const clear2 = el("button", { class: "stl-seg", text: "Clear my points" }, rowC2);
  const readC = el("div", { class: "stl-fb" }, cL);
  const gP = sv("svg", { viewBox: "0 0 440 300", class: "stl-svg mg-drag" }, cR);
  const readP = el("div", { class: "stl-read" }, cR);

  // ---------------------------------------------------------------- drawing A
  const Y0 = 128, XS = 40, XE = 880;
  const region = () => { const w = 15 * +sD.s.value; const x0 = 470 - w / 2; return [x0, x0 + w]; };
  const phiOf = (lam, B, L) => C * lam * B * 1e-3 * L * 1e-3;
  function arrow(par, x, y, a, len, color, w) {          // a: angle of the spin from "up", counterclockwise
    const dx = -Math.sin(a) * len, dy = -Math.cos(a) * len;
    sv("line", { x1: x, y1: y, x2: x + dx, y2: y + dy, stroke: color, "stroke-width": w, "stroke-linecap": "round" }, par);
    const hx = x + dx, hy = y + dy, ux = dx / len, uy = dy / len;
    sv("path", { d: `M${hx + ux * 7} ${hy + uy * 7} L${hx - uy * 5} ${hy + ux * 5} L${hx + uy * 5} ${hy - ux * 5} Z`, fill: color }, par);
  }
  function dial(par, cx, cy, r, phi, label, extra) {
    sv("circle", { cx, cy, r, fill: "var(--w-field)", stroke: "var(--w-line2)" }, par);
    const a = ((phi % TAU) + TAU) % TAU;
    if (a > 0.01) {
      const x1 = cx, y1 = cy - r * 0.62, x2 = cx - Math.sin(a) * r * 0.62, y2 = cy - Math.cos(a) * r * 0.62;
      sv("path", { d: `M${x1} ${y1} A${r * 0.62} ${r * 0.62} 0 ${a > Math.PI ? 1 : 0} 0 ${x2} ${y2}`, fill: "none", stroke: "var(--w-hl)", "stroke-width": 2.5 }, par);
    }
    sv("line", { x1: cx, x2: cx, y1: cy, y2: cy - r, stroke: "var(--w-muted)", "stroke-dasharray": "3 3" }, par);
    for (let t = 0; t < 360; t += 30) {                 // a protractor: a tick every 30°, labels every 90°
      const q = t * Math.PI / 180, s1 = Math.sin(q), c1 = Math.cos(q);
      sv("line", { x1: cx - s1 * r, y1: cy - c1 * r, x2: cx - s1 * (r - (t % 90 ? 5 : 9)), y2: cy - c1 * (r - (t % 90 ? 5 : 9)), stroke: "var(--w-muted)" }, par);
      if (!(t % 90)) sv("text", { x: cx - s1 * (r + 11), y: cy - c1 * (r + 11) + 4, "text-anchor": "middle", class: "stl-tk", text: `${t}°` }, par);
    }
    (extra || []).forEach((b) => arrow(par, cx, cy, ((b % TAU) + TAU) % TAU, r * 0.7, "var(--w-blue)", 2.5));
    arrow(par, cx, cy, a, r * 0.85, "var(--w-red)", 3.5);
    sv("text", { x: cx, y: cy + r + 26, "text-anchor": "middle", class: "stl-t", text: label }, par);
  }
  let anim = null;
  function drawA(pos) {                                   // pos: x of the neutron in flight, or null
    g.innerHTML = "";
    const lam = +sL.s.value, B = +sB.s.value, L = +sD.s.value;
    const [x0, x1] = region();
    const phi = phiOf(lam, B, L);
    const op = Math.min(1, 0.15 + B / 3);
    sv("rect", { x: x0, y: 40, width: x1 - x0, height: 176, rx: 8, fill: "var(--w-acc-bg)", stroke: "var(--w-acc)", opacity: 0.25 + 0.6 * op }, g);
    if (B > 0) for (let x = x0 + 12; x < x1 - 4; x += 22) for (let y = 56; y < 210; y += 24) {
      sv("circle", { cx: x, cy: y, r: 5, fill: "none", stroke: "var(--w-acc)", "stroke-width": 1.3, opacity: op }, g);
      sv("path", { d: `M${x - 3.2} ${y - 3.2} L${x + 3.2} ${y + 3.2} M${x - 3.2} ${y + 3.2} L${x + 3.2} ${y - 3.2}`, stroke: "var(--w-acc)", "stroke-width": 1.2, opacity: op }, g);
    }
    sv("text", { x: (x0 + x1) / 2, y: 30, "text-anchor": "middle", class: "stl-t", text: `field B = ${B.toFixed(2)} mT along x (into the screen), over L = ${L.toFixed(1)} mm` }, g);
    sv("line", { x1: XS, x2: 760, y1: Y0, y2: Y0, stroke: "var(--w-beam)", "stroke-width": 2, "stroke-dasharray": "6 4" }, g);
    sv("text", { x: XS, y: 236, class: "stl-ax", text: "z, along the beam →" }, g);
    // ghost spins along the path: the spin before, inside and after the field
    const angleAt = (x) => x <= x0 ? 0 : x >= x1 ? phi : phi * (x - x0) / (x1 - x0);
    for (let x = 70; x <= 730; x += 44) arrow(g, x, Y0, angleAt(x), 26, "var(--w-text2)", 1.3);
    if (pos != null) {
      sv("circle", { cx: pos, cy: Y0, r: 9, fill: "var(--w-blue)" }, g);
      arrow(g, pos, Y0, angleAt(pos), 42, "var(--w-red)", 3.5);
    }
    dial(g, 830, 110, 46, phi, "the spin at the exit");
    readA.innerHTML = "Press <b>Fire</b> and watch the red arrow: the spin of the neutron. The dial on the right is a protractor: it shows the direction of the spin at the exit (the dashed line: its direction before the field).";
  }
  function animate(x1end, step, done) {
    if (anim) cancelAnimationFrame(anim);
    const lam = +sL.s.value, dur = 300 + 260 * lam;
    const t0 = performance.now();
    const tick = (now) => {
      const f = Math.min(1, (now - t0) / dur);
      step(XS + f * (x1end - XS));
      if (f < 1) anim = requestAnimationFrame(tick); else { anim = null; done(); }
    };
    anim = requestAnimationFrame(tick);
  }
  [sL, sB, sD].forEach((o) => { o.s.oninput = () => { o.upd(); drawA(null); }; });
  fire.onclick = () => {
    animate(760, (x) => drawA(x), () => {
      drawA(null);
      const lam = +sL.s.value, B = +sB.s.value, L = +sD.s.value;
      st.shots = st.shots.concat([{ lam, B, L, phi: phiOf(lam, B, L) }]).slice(-12);
      if (!st.flip && Math.abs(lam - 4) < 0.051 && Math.abs(L - 11) < 0.26 && Math.abs(phiOf(lam, B, L) - Math.PI) < 0.06) st.flip = true;
      save(); drawB(); drawC();
    });
  };

  // ---------------------------------------------------------------- B: the tasks
  function drawB() {
    t1.innerHTML = "";
    el("div", { class: "mg-tk", html: "<b>1 · A guess.</b> A neutron of <b>8 Å</b> crosses the same field as one of <b>4 Å</b>. Its spin turns:" }, t1);
    const row = el("div", { class: "stl-row" }, t1);
    const opts = [["less", 0.5], ["as far", 1], ["twice as far", 2], ["4 times as far", 4]];
    opts.forEach(([lab, k]) => {
      const b = el("button", { class: "stl-seg" + (st.pred === k ? " on" : ""), text: lab }, row);
      b.disabled = st.pred != null;
      b.onclick = () => { st.pred = k; save(); drawB(); };
    });
    const fb = el("div", { class: "stl-fb" }, t1);
    if (st.pred != null) {
      const pair = (() => {                              // a shot at 4 Å and one at 8 Å with the same B and L
        for (const a of st.shots) for (const b of st.shots)
          if (Math.abs(a.lam - 4) < 0.051 && Math.abs(b.lam - 8) < 0.051 && Math.abs(a.B - b.B) < 1e-6 && Math.abs(a.L - b.L) < 1e-6 && a.B > 0) return [a, b];
        return null;
      })();
      if (!pair) fb.innerHTML = "Now <b>try it</b> in A: fire a neutron of 4.0 Å, then one of 8.0 Å, without changing B and L.";
      else {
        const gd = sv("svg", { viewBox: "0 0 200 150", class: "stl-svg", style: "max-width:220px" }, t1);
        dial(gd, 100, 68, 46, pair[1].phi, "blue: 4 Å · red: 8 Å", [pair[0].phi]);
        el("div", { class: "stl-cap", html: "Compare the two arrows on the protractor: how many times as far did the 8 Å neutron turn? Q2 below asks why." }, t1);
      }
    }
    t2.innerHTML = "";
    el("div", { class: "mg-tk", html: "<b>2 · Upside down.</b> With <b>λ = 4.0 Å</b> and <b>L = 11 mm</b>, find the field B that makes the spin leave pointing <b>down</b> (turned by 180° = π rad). Then fire." }, t2);
    const fb2 = el("div", { class: "stl-fb" + (st.flip ? " ok" : "") }, t2);
    if (st.flip) { const f = st.shots.filter((x) => Math.abs(x.lam - 4) < 0.051 && Math.abs(x.L - 11) < 0.26 && Math.abs(x.phi - Math.PI) < 0.06).pop(); fb2.innerHTML = `Done: your field <b>B = ${f ? f.B.toFixed(2) : "?"} mT</b> turns this spin upside down. What would twice this field do? Try it: the arrow comes back up. A spin that points up at the exit may have turned by 0 or by a full turn: remember it for later.`; }
    else {
      const last = st.shots[st.shots.length - 1];
      if (last && Math.abs(last.lam - 4) < 0.051 && Math.abs(last.L - 11) < 0.26) fb2.innerHTML = `Your last neutron did not leave pointing down: ${(((last.phi % TAU) + TAU) % TAU) < Math.PI ? "it turned less than half a turn: more field" : "it turned more than half a turn: less field"}.`;
    }
    drawC();
  }

  // ---------------------------------------------------------------- C: the hidden field
  const PL = 54, PR = 424, PT = 14, PB = 252, LX = 10;
  const yMax = Math.max(2 * Math.PI, 1.15 * C * 10 * c.J * 1e-6);
  const X = (l) => PL + (PR - PL) * l / LX, Yp = (p) => PB - (PB - PT) * p / yMax;
  function drawC() {
    const open = st.flip;
    lockC.style.display = open ? "none" : "";
    lockC.innerHTML = "Do the two tasks of B first.";
    pC.classList.toggle("mg-locked", !open);
    fire2.disabled = !open; hL.disabled = !open; clear2.disabled = !open;
    hLv.textContent = `${(+hL.value).toFixed(1)} Å`;
    // the sample box
    gC.innerHTML = "";
    sv("line", { x1: 10, x2: 330, y1: 110, y2: 110, stroke: "var(--w-beam)", "stroke-width": 2, "stroke-dasharray": "6 4" }, gC);
    sv("rect", { x: 130, y: 40, width: 100, height: 140, rx: 10, fill: "var(--w-line2)", stroke: "var(--w-muted)" }, gC);
    sv("text", { x: 180, y: 112, "text-anchor": "middle", class: "stl-big", text: "?" }, gC);
    sv("text", { x: 180, y: 200, "text-anchor": "middle", class: "stl-t", text: c.coil ? "the coil, 11 mm" : "the fragment, 2 mm" }, gC);
    sv("text", { x: 10, y: 225, class: "stl-ax", text: "z, along the beam →" }, gC);
    arrow(gC, 60, 110, 0, 30, "var(--w-text2)", 2);
    const last = st.hidden[st.hidden.length - 1];
    dial(gC, 372, 100, 40, last ? last.phi : 0, last ? `exit: ${(((last.phi % TAU) + TAU) % TAU).toFixed(2)} rad` : "exit: fire first");
    // the plot φ against λ
    gP.innerHTML = "";
    for (let p = 0; p <= yMax + 1e-9; p += yMax > 8 ? 2 : 1) {
      sv("line", { x1: PL, x2: PR, y1: Yp(p), y2: Yp(p), stroke: "var(--w-grid)" }, gP);
      sv("text", { x: PL - 6, y: Yp(p) + 4, "text-anchor": "end", class: "stl-tk", text: p }, gP);
    }
    for (let l = 0; l <= LX; l += 2) sv("text", { x: X(l), y: PB + 16, "text-anchor": "middle", class: "stl-tk", text: l }, gP);
    sv("line", { x1: PL, x2: PR, y1: PB, y2: PB, stroke: "var(--w-muted)" }, gP);
    sv("line", { x1: PL, x2: PL, y1: PT, y2: PB, stroke: "var(--w-muted)" }, gP);
    sv("text", { x: (PL + PR) / 2, y: PB + 36, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, gP);
    sv("text", { x: 14, y: (PT + PB) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(PT + PB) / 2})`, text: "angle turned φ (rad)" }, gP);
    sv("line", { x1: PL, x2: PR, y1: Yp(Math.PI), y2: Yp(Math.PI), stroke: "var(--w-muted)", "stroke-dasharray": "2 4" }, gP);
    sv("text", { x: PR - 2, y: Yp(Math.PI) - 4, "text-anchor": "end", class: "stl-tk", text: "π" }, gP);
    if (st.slope != null) {
      const lEnd = Math.min(LX, yMax / st.slope);
      sv("line", { x1: X(0), y1: Yp(0), x2: X(lEnd), y2: Yp(st.slope * lEnd), stroke: "var(--w-acc)", "stroke-width": 2.5 }, gP);
      sv("circle", { cx: X(lEnd), cy: Yp(st.slope * lEnd), r: 7, fill: "var(--w-acc)", class: "mg-handle" }, gP);
    }
    st.hidden.forEach((h) => sv("circle", { cx: X(h.lam), cy: Yp(h.phi), r: 5, fill: "var(--w-red)" }, gP));
    if (!st.hidden.length && open) sv("text", { x: (PL + PR) / 2, y: (PT + PB) / 2, "text-anchor": "middle", class: "stl-t", text: "fire neutrons: each angle is a point here" }, gP);
    // the readings
    const lams = [...new Set(st.hidden.map((h) => h.lam.toFixed(1)))];
    if (st.slope != null) {
      let txt = `The slope of your line: <b>${st.slope.toFixed(3)} rad per Å</b> (the angle it gains for each Å).`;
      const far = st.hidden.filter((h) => Math.abs(h.phi - st.slope * h.lam) > 0.06 * Math.max(h.phi, 0.3));
      if (lams.length >= 3 && !far.length) { txt += " It passes through all your points."; if (!st.ok3) { st.ok3 = true; save(); } }
      else if (st.hidden.length) txt += ` ${far.length} of your points ${far.length === 1 ? "is" : "are"} off the line: drag it again.`;
      readP.innerHTML = txt;
    } else readP.innerHTML = lams.length >= 2 ? "<b>Drag on the plot</b> to turn the line through zero until it passes through your points." : "Fire at least three different wavelengths.";
    readC.innerHTML = last ? `λ = ${last.lam.toFixed(1)} Å: the protractor of the camera reads <b>${last.phi.toFixed(2)} rad</b> at the exit.` : "";
  }
  hL.oninput = () => { hLv.textContent = `${(+hL.value).toFixed(1)} Å`; };
  fire2.onclick = () => {
    const lam = +hL.value;
    const phi = C * lam * c.J * 1e-6;
    st.hidden = st.hidden.filter((h) => Math.abs(h.lam - lam) > 0.05).concat([{ lam, phi: ((phi % TAU) + TAU) % TAU }]).slice(-10);
    save(); drawC();
  };
  clear2.onclick = () => { st.hidden = []; st.ok3 = false; save(); drawC(); };
  let drag = false;
  const setSlope = (ev) => {
    const r = gP.getBoundingClientRect();
    const px = (ev.clientX - r.left) * 440 / r.width, py = (ev.clientY - r.top) * 300 / r.height;
    const l = (px - PL) / (PR - PL) * LX, p = (PB - py) / (PB - PT) * yMax;
    if (l > 0.3 && p >= 0) { st.slope = p / l; drawC(); }
  };
  gP.addEventListener("pointerdown", (ev) => { if (!st.flip) return; drag = true; gP.setPointerCapture(ev.pointerId); setSlope(ev); });
  gP.addEventListener("pointermove", (ev) => { if (drag) setSlope(ev); });
  gP.addEventListener("pointerup", () => { if (drag) { drag = false; save(); } });

  drawA(null); drawB();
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
