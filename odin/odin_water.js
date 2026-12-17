// From Σ to water (kit.water_lab, module "How much water, and how sure?" of the meteorite, part 1; her request of
// 2026-12-11: the student fetches his cards, types the Σ he measured into the visual, and deduces the fraction of
// water himself). Three steps, all by hand:
//   1. pick a card (the grain to put in the paper);
//   2. type the Σ written on it (checked against the card);
//   3. fill a block of dry clast with water (drag the water level, or the slider): its Σ, the sum of the parts each
//      weighted by its share of the volume, climbs on the gauge until it meets the Σ typed. The fraction by volume f
//      is shown; the fraction by mass is left to the student (densities given).
// Python keeps the state (model "state": pick, sigma, f).
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const NS = "http://www.w3.org/2000/svg";
function sv(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ pick: null, sigma: null, f: 0 }, model.get("state") || {});
  const save = () => { model.set("state", { ...st }); model.save_changes(); };
  root.classList.add("bp", "cr", "wm");
  const head = el("div", { class: "cr-top" }, root);
  el("div", { class: "bp-h", text: "From Σ to water · the mixer" }, head);
  const steps = el("div", { class: "cr-steps" }, head);
  const stepEls = ["1 · Your card", "2 · Its Σ", "3 · Fill with water"].map((t) => el("span", { text: t }, steps));

  // Maja
  const mj = el("div", { class: "cr-maja" }, root);
  el("div", { class: "cr-face", html: c.maja.face || "" }, mj);
  const mjb = el("div", { class: "cr-bub" }, mj);
  el("div", { class: "cr-who", text: "Maja", style: `color:${c.maja.color}` }, mjb);
  const mjt = el("div", {}, mjb);
  const say = (h) => { mjt.innerHTML = h; };

  // 1. the cards
  const pickRow = el("div", { class: "cr-pick" }, root);
  // 2. the Σ typed
  const sigRow = el("div", { class: "cr-row wm-sig" }, root);
  el("div", { class: "cr-k", html: "Σ of your grain<br><small>as written on the card</small>" }, sigRow);
  const sigBox = el("div", { class: "wm-in" }, sigRow);
  const inp = el("input", { type: "text", inputmode: "decimal", placeholder: "e.g. 1.23", autocomplete: "off" }, sigBox);
  el("span", { class: "wm-u", text: "cm⁻¹" }, sigBox);
  const okb = el("button", { class: "bp-seg", text: "Enter" }, sigBox);
  const sigMsg = el("div", { class: "cr-why" }, sigRow);
  // 3. the mixer
  const mix = el("div", { class: "wm-mix" }, root);
  const pBlock = el("div", { class: "bp-p" }, mix);
  el("div", { class: "bp-h", text: "A · One cubic millimeter of the clast" }, pBlock);
  const svB = sv("svg", { viewBox: "0 0 300 300", class: "cr-svg wm-block" }, pBlock);
  el("div", { class: "st-note", text: "Drag the water level up or down, or use the slider." }, pBlock);
  const pG = el("div", { class: "bp-p" }, mix);
  el("div", { class: "bp-h", text: "B · Its Σ in ODIN's beam: the parts add up" }, pG);
  const svG = sv("svg", { viewBox: "0 0 620 190", class: "cr-svg wm-gauge" }, pG);
  const sl = el("input", { type: "range", min: 0, max: 0.6, step: 0.002, value: st.f, class: "wm-sl" }, pG);
  const eq = el("div", { class: "wm-eq" }, pG);
  const mass = el("div", { class: "fx-txt wm-mass" }, root);

  const cards = c.cards || [];
  const card = () => (st.pick != null && cards[st.pick]) || null;
  const typedOk = () => { const cd = card(); return cd && st.sigma != null && Math.abs(st.sigma - cd.sigma) <= Math.max(0.011, 0.006 * cd.sigma); };

  function drawCards() {
    pickRow.innerHTML = "";
    el("div", { class: "cr-k", html: `Your cards<br><small>${c.maja_cards ? "Maja's (you collected none)" : "collected in the tomography"}</small>` }, pickRow);
    const wrap = el("div", { class: "cr-cards" }, pickRow);
    cards.forEach((cd, i) => {
      const b = el("button", { class: "cr-card" + (st.pick === i ? " on" : "") }, wrap);
      el("div", { class: "cr-cn", text: `Card ${i + 1}` }, b);
      if (cd.png) el("img", { src: "data:image/png;base64," + cd.png }, b);
      else el("div", { class: "cr-cl", text: cd.label || "" }, b);
      // the card as collected: Σ, matrix, position (the ratio is not written: it is the student's to compare)
      el("div", { class: "wm-cl", html: `Σ <b class="wm-cs">${cd.sigma.toFixed(2)}</b> cm⁻¹` }, b);
      el("div", { class: "cr-cxy", text: `matrix ${cd.matrix.toFixed(2)} cm⁻¹` }, b);
      el("div", { class: "cr-cxy", text: `x ${cd.x.toFixed(2)} · y ${cd.y.toFixed(2)}` }, b);
      el("div", { class: "cr-cxy", text: `z ${cd.z.toFixed(2)} mm` }, b);
      b.onclick = () => { st.pick = i; st.sigma = null; inp.value = ""; save(); update(); };
    });
  }

  // the block: a cube in cabinet projection, filled with water from the bottom up to f of its height
  function drawBlock() {
    svB.innerHTML = "";
    const x0 = 50, y0 = 70, w = 170, h = 190, dx = 60, dy = -45;
    const lvl = y0 + h - st.f * h;
    const face = (pts, fill, op = 1) => sv("polygon", { points: pts.map((p) => p.join(",")).join(" "), fill, opacity: op, stroke: "var(--w-on-acc)", "stroke-width": 1 }, svB);
    // rock: front, side, top
    face([[x0, y0], [x0 + w, y0], [x0 + w, y0 + h], [x0, y0 + h]], "#8C6A4C");
    face([[x0 + w, y0], [x0 + w + dx, y0 + dy], [x0 + w + dx, y0 + h + dy], [x0 + w, y0 + h]], "#6E523A");
    face([[x0, y0], [x0 + dx, y0 + dy], [x0 + w + dx, y0 + dy], [x0 + w, y0]], "#A98563");
    // grains of the rock (a texture)
    for (let k = 0; k < 40; k++) { const u = (k * 37 % 97) / 97, v = (k * 61 % 89) / 89; sv("circle", { cx: x0 + 8 + u * (w - 16), cy: y0 + 8 + v * (h - 16), r: 3 + (k % 4), fill: "#7A5B40", opacity: 0.6 }, svB); }
    // the water, as the share f of the volume (drawn as a level for the eye: in the grain it fills the pores)
    if (st.f > 0) {
      face([[x0, lvl], [x0 + w, lvl], [x0 + w, y0 + h], [x0, y0 + h]], "var(--w-blue)", 0.78);
      face([[x0 + w, lvl], [x0 + w + dx, lvl + dy], [x0 + w + dx, y0 + h + dy], [x0 + w, y0 + h]], "var(--w-blue)", 0.78);
      face([[x0, lvl], [x0 + dx, lvl + dy], [x0 + w + dx, lvl + dy], [x0 + w, lvl]], "var(--w-blue2)", 0.85);
    }
    // the handle
    sv("line", { x1: x0 - 14, x2: x0 + w, y1: lvl, y2: lvl, stroke: "var(--w-hl)", "stroke-width": 2, "stroke-dasharray": "5 3" }, svB);
    sv("polygon", { points: `${x0 - 22},${lvl - 8} ${x0 - 8},${lvl} ${x0 - 22},${lvl + 8}`, fill: "var(--w-hl)" }, svB);
    sv("text", { x: x0 + w / 2, y: Math.min(y0 + h - 8, lvl + 20), "text-anchor": "middle", class: "wm-bt", text: st.f > 0.04 ? `water: f = ${(100 * st.f).toFixed(1)} % of the volume` : "" }, svB);
    sv("text", { x: x0 + w / 2, y: y0 + 22, "text-anchor": "middle", class: "wm-bt", text: "dry clast" }, svB);
    sv("text", { x: 150, y: 292, "text-anchor": "middle", class: "cr-tk", text: "ρ_matrix = 3.0 g/cm³ · ρ_water = 1.0 g/cm³" }, svB);
    svB._geo = { y0, h };
  }

  function drawGauge() {
    svG.innerHTML = "";
    const L = 30, R = 600, vmax = Math.max(3.0, (st.sigma || 0) * 1.15, c.sigma_clast + 0.6 * c.sigma_water);
    const X = (v) => L + (R - L) * v / vmax;
    for (let v = 0; v <= vmax + 1e-6; v += 0.5) {
      sv("line", { x1: X(v), x2: X(v), y1: 64, y2: 110, stroke: "var(--w-grid)" }, svG);
      sv("text", { x: X(v), y: 138, "text-anchor": "middle", class: "cr-tk", text: v.toFixed(1) }, svG);
    }
    const s = c.sigma_clast + st.f * c.sigma_water;
    sv("rect", { x: X(0), y: 66, width: X(c.sigma_clast) - X(0), height: 40, fill: "#8C6A4C", rx: 3 }, svG);
    sv("rect", { x: X(c.sigma_clast), y: 66, width: X(s) - X(c.sigma_clast), height: 40, fill: "var(--w-blue)", rx: 3 }, svG);
    sv("text", { x: X(0), y: 58, class: "wm-gl", fill: "#E2B988", text: `dry clast ${c.sigma_clast.toFixed(2)}` }, svG);
    if (st.f > 0.005) sv("text", { x: X(c.sigma_clast), y: 120, class: "wm-gl", fill: "var(--w-blue2)", text: `+ water: ${st.f.toFixed(3)} × ${c.sigma_water.toFixed(2)} = ${(st.f * c.sigma_water).toFixed(2)}` }, svG);
    // the matrix, for scale
    sv("polygon", { points: `${X(c.sigma_matrix) - 5},${150} ${X(c.sigma_matrix) + 5},${150} ${X(c.sigma_matrix)},${142}`, fill: "var(--w-text2)" }, svG);
    sv("text", { x: X(c.sigma_matrix), y: 163, "text-anchor": "middle", class: "cr-tk", text: "matrix" }, svG);
    if (typedOk()) {
      sv("line", { x1: X(st.sigma), x2: X(st.sigma), y1: 30, y2: 124, stroke: "var(--w-hl)", "stroke-width": 3 }, svG);
      sv("text", { x: X(st.sigma), y: 22, "text-anchor": "middle", class: "wm-yt", text: `your grain ${st.sigma.toFixed(2)}` }, svG);
    }
    sv("text", { x: (L + R) / 2, y: 182, "text-anchor": "middle", class: "cr-ax", text: `Σ (cm⁻¹) · the mixture: ${s.toFixed(2)}` }, svG);
    const hit = typedOk() && Math.abs(s - st.sigma) < 0.015;
    eq.innerHTML = `Σ = Σ<sub>clast</sub> + f × Σ<sub>water</sub> = ${c.sigma_clast.toFixed(2)} + <b>${st.f.toFixed(3)}</b> × ${c.sigma_water.toFixed(2)} = <b>${s.toFixed(2)}</b> cm⁻¹` +
      (typedOk() ? (hit ? ` <span class="wm-ok">✓ matched: f = ${st.f.toFixed(3)}</span>` : ` <span class="wm-no">${s < st.sigma ? "more water" : "less water"}</span>`) : "");
    mass.innerHTML = hit ?
      `<b>Now the mass.</b> f is a share of the <i>volume</i>. In this cubic millimeter, how many milligrams are water, and how many in all? The matrix weighs about 3.0 mg per mm³ (ρ_matrix = 3.0 g/cm³), water 1.0 mg (ρ_water = 1.0 g/cm³). Write down the water by mass in %: it is what Q1 asks.` :
      `<b>Σ of a mixture.</b> Each part removes neutrons in proportion to its share of the volume: a mm³ that is 90 % rock and 10 % water has 0.9 of the Σ of the rock plus 0.1 of the Σ of water. Here the dry clast is counted whole and the water added in its pores, so Σ = Σ<sub>clast</sub> + f × Σ<sub>water</sub>.`;
  }

  function update() {
    const k = st.pick == null ? 0 : !typedOk() ? 1 : 2;
    stepEls.forEach((s, i) => { s.classList.toggle("on", i === k); s.classList.toggle("done", i < k); });
    drawCards();
    sigRow.style.display = st.pick == null ? "none" : "";
    mix.style.opacity = typedOk() ? "1" : "0.35";
    mix.style.pointerEvents = typedOk() ? "" : "none";
    sl.value = st.f;
    if (st.pick == null) say("Which grain do we put in the paper? Take the one the colors said holds hydrogen, and among your cards the one with the <b>largest ratio</b> of Σ to the matrix: it is the richest, and the least spoiled by the blur.");
    else if (!typedOk()) say(`Card ${st.pick + 1}. Read its Σ on the card and type it in the box: it is the number we start from.`);
    else say(`Now the mixer: the dry clast is ${c.sigma_clast.toFixed(2)} cm⁻¹ (1.27 times the matrix, as measured on clasts without hydrogen), water ${c.sigma_water.toFixed(2)} cm⁻¹ in ODIN's beam (computed by NCrystal). Fill the clast with water until its Σ meets yours.`);
    drawBlock(); drawGauge();
  }

  okb.onclick = () => {
    const v = parseFloat(String(inp.value).replace(",", "."));
    const cd = card();
    if (!isFinite(v)) { sigMsg.textContent = "Type a number."; return; }
    st.sigma = v; save();
    if (typedOk()) sigMsg.innerHTML = "<span class='wm-ok'>✓ that is the Σ of the card</span>";
    else if (cd && Math.abs(v - cd.matrix) < 0.011) sigMsg.innerHTML = "<span class='wm-no'>that is the matrix around the grain: take the Σ of the grain</span>";
    else sigMsg.innerHTML = "<span class='wm-no'>not the Σ written on this card: read it again</span>";
    update();
  };
  inp.addEventListener("keydown", (e) => { if (e.key === "Enter") okb.onclick(); });
  sl.oninput = () => { st.f = +sl.value; update(); };
  sl.onchange = save;
  let drag = false;
  const toF = (ev) => { const r = svB.getBoundingClientRect(), y = (ev.clientY - r.top) * 300 / r.height, g = svB._geo; return Math.max(0, Math.min(0.6, Math.round(500 * (g.y0 + g.h - y) / g.h) / 500)); };
  svB.addEventListener("pointerdown", (ev) => { drag = true; svB.setPointerCapture(ev.pointerId); st.f = toF(ev); update(); });
  svB.addEventListener("pointermove", (ev) => { if (drag) { st.f = toF(ev); update(); } });
  svB.addEventListener("pointerup", () => { if (drag) { drag = false; save(); } });
  if (st.sigma != null) { inp.value = String(st.sigma); if (typedOk()) sigMsg.innerHTML = "<span class='wm-ok'>✓ that is the Σ of the card</span>"; }
  update();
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
