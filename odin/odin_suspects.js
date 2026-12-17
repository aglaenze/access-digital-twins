// The two suspects of the color test, step by step (kit.suspects_explain, module "water" of the meteorite, part 3; her
// remark of 2026-12-11: too much text, unclear why one goes from one figure to the other, and why the rescaling).
// Three steps, the student does each one himself:
//   1 · What stops the neutrons: at the wavelength of the slider, a bar per material, absorption + scattering;
//       below, Σ(λ) of each (the former panel a);
//   2 · The thickness trap: a grain of hydrogen and a grain of salt in the rock; the student sets the thickness of the
//       salt until both are equally dark at 7 Å: from one image, one cannot tell them apart (why the curves are scaled);
//   3 · Change the color: the same two grains, the slider moves the wavelength: they part ways at short wavelengths;
//       "scaled to 7 Å" gives the former panel b.
// ctx: lam [Å], and for matrix, hydrogen, salt: s (scattering) and a (absorption) Σ in cm⁻¹ at each lam; dH (mm).
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const NS = "http://www.w3.org/2000/svg";
function sv(tag, attrs, parent) { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); if (parent) parent.appendChild(e); return e; }
const COL = { matrix: "#9C8468", hydrogen: "var(--w-hl)", salt: "var(--w-cyan2)" };
const NAME = { matrix: "the matrix", hydrogen: "a grain with hydrogen", salt: "a grain of salt" };
// the color of a neutron of wavelength λ (a convention of this page: fast = violet, slow = red, as light)
function hue(l) { const t = Math.max(0, Math.min(1, (l - 1) / 7)); return `hsl(${270 - 270 * t}, 75%, 62%)`; }

// a plot in SVG: x from x0 to x1, y from y0 to y1; series [{x, y, color, dash, w}]; returns {svg, X, Y}
function chart(parent, o) {
  const W = 520, H = o.h || 230, L = 52, R = 14, T = 12, B = 38;
  const svg = sv("svg", { viewBox: `0 0 ${W} ${H}`, class: "su-chart" }, parent);
  const X = (x) => L + (W - L - R) * (x - o.x0) / (o.x1 - o.x0), Y = (y) => H - B - (H - B - T) * (y - o.y0) / (o.y1 - o.y0);
  for (const t of o.xt) { sv("line", { x1: X(t), x2: X(t), y1: T, y2: H - B, stroke: "rgba(var(--w-ink-rgb), .07)" }, svg); const e = sv("text", { x: X(t), y: H - B + 16, "text-anchor": "middle", class: "su-tick" }, svg); e.textContent = t; }
  for (const t of o.yt) { sv("line", { x1: L, x2: W - R, y1: Y(t), y2: Y(t), stroke: "rgba(var(--w-ink-rgb), .07)" }, svg); const e = sv("text", { x: L - 6, y: Y(t) + 4, "text-anchor": "end", class: "su-tick" }, svg); e.textContent = t; }
  const xl = sv("text", { x: (L + W - R) / 2, y: H - 4, "text-anchor": "middle", class: "su-lab" }, svg); xl.textContent = o.xl;
  const yl = sv("text", { x: 12, y: (T + H - B) / 2, "text-anchor": "middle", class: "su-lab", transform: `rotate(-90 12 ${(T + H - B) / 2})` }, svg); yl.textContent = o.yl;
  for (const s of o.series) {
    const d = s.x.map((x, i) => `${i ? "L" : "M"}${X(x).toFixed(1)},${Y(Math.max(o.y0, Math.min(o.y1, s.y[i]))).toFixed(1)}`).join("");
    sv("path", { d, fill: "none", stroke: s.color, "stroke-width": s.w || 2.5, "stroke-dasharray": s.dash || "none" }, svg);
  }
  (o.legend || []).forEach(([t, col], k) => { sv("line", { x1: L + 10, x2: L + 30, y1: T + 12 + 17 * k, y2: T + 12 + 17 * k, stroke: col, "stroke-width": 3 }, svg); const e = sv("text", { x: L + 36, y: T + 16 + 17 * k, class: "su-lab" }, svg); e.textContent = t; });
  return { svg, X, Y, T, B, H };
}

// every tab as tall as the tallest (her remark of 2026-12-15: a frame whose tabs change height jumps at each change of
// tab). Each tab is drawn once in turn and measured, all in the same frame (before the browser paints: nothing shows),
// then the tab in view comes back; again when the width changes (the text wraps differently).
function steadyTabs(root, n, show, keep) {
  // no fixed height any more: each tab takes its own height (her decision of 2026-12-16, "c'est moche"; the equal
  // height of 2026-12-15 is dropped)
  root.style.minHeight = "";
  return () => {};
}

function render({ model, el: root }) {
  const c = model.get("ctx"), lam = c.lam, n = lam.length;
  const tot = (m, i) => c[m].s[i] + c[m].a[i];
  const at = (arr, l) => { const k = Math.max(0, Math.min(n - 2, Math.floor((l - lam[0]) / (lam[1] - lam[0])))), f = (l - lam[k]) / (lam[1] - lam[0]); return arr[k] * (1 - f) + arr[k + 1] * f; };
  const S = (m, l) => at(lam.map((_, i) => tot(m, i)), l);
  const dS = (m, l) => S(m, l) - S("matrix", l);
  const dark = (m, l, dmm) => 100 * (1 - Math.exp(-dS(m, l) * dmm / 10));          // % the grain darkens the beam
  const i7 = 7, dMatch = c.dH * dS("hydrogen", i7) / dS("salt", i7);               // the salt as dark as H at 7 Å
  let step = 1, L = 3, dSalt = 0.05, matched = false, scaled = false;
  root.classList.add("bp", "su");
  const tabs = el("div", { class: "su-steps" }, root);
  const titles = ["What stops the neutrons", "The thickness trap", "Change the color"];
  const tb = titles.map((t, k) => { const b = el("button", { class: "su-step", html: `<i>${k + 1}</i>${t}` }, tabs); b.onclick = () => { step = k + 1; draw(); }; return b; });
  const goal = el("div", { class: "su-goal" }, root);
  // the goal of each step, the box as tall as the tallest (her remark of 2026-12-16: the bar of the wavelength below
  // it moved from one tab to the next): each text is put in once and measured, before the browser paints
  const GOALS = ["<b>Your goal:</b> see <i>how</i> each material stops neutrons. Move the wavelength and watch the bars.",
    "<b>Your goal:</b> in the image at 7 Å, make the grain of salt <b>exactly as dark</b> as the grain of hydrogen, by choosing its thickness.<div class='su-why'><i>Why 7 Å?</i> The choice is <b>arbitrary</b>: any wavelength would do, and 4 Å or 1.8 Å would lead to the same conclusion. 7 Å, in the red band, is where both grains are darkest, so the trap shows best.</div>",
    "<b>Your goal:</b> the two grains are equally dark at 7 Å. Move to <b>short wavelengths</b>: do they stay alike?"];
  let gw = 0, gh = 0;
  function fitGoal() {
    const w = goal.clientWidth;
    if (w && Math.abs(w - gw) >= 4) {
      const now = goal.innerHTML;
      goal.style.minHeight = ""; gh = 0;
      for (const g of GOALS) { goal.innerHTML = g; gh = Math.max(gh, goal.offsetHeight); }
      goal.innerHTML = now; gw = w;
    }
    goal.style.boxSizing = "border-box";
    // the goal box as tall as the longest goal: the wavelength bar stays at the same height in every tab (her request,
    // kept when the frames lost their fixed height on 2026-12-16: she wants this one)
    goal.style.minHeight = gh ? gh + "px" : "";
  }
  new ResizeObserver(() => fitGoal()).observe(goal);              // (measured again only when the width changes)
  const body = el("div", { class: "su-body" }, root);
  const nav = el("div", { class: "su-nav" }, root);

  function slider(parent, fixed) {
    const box = el("div", { class: "su-lam" }, parent);
    el("span", { class: "su-lamlab", html: fixed ? "Wavelength <b>7 Å</b> (fixed in this step)" : `Wavelength <b>${L.toFixed(1)} Å</b>` }, box);
    const r = el("input", { type: "range", min: 1, max: 8, step: 0.1, value: fixed ? 7 : L, class: "su-range" }, box);
    if (fixed) r.disabled = true;
    r.oninput = () => { L = +r.value; draw(); };
    const ends = el("div", { class: "su-ends" }, box);
    el("span", { text: "1 Å · fast neutrons" }, ends); el("span", { text: "8 Å · slow neutrons" }, ends);
    return box;
  }

  // the slab of rock with two grains, darkness exaggerated so that a few % show
  function slab(parent, l, dH, dB, labels) {
    const svg = sv("svg", { viewBox: "0 0 360 170", class: "su-slab" }, parent);
    const base = 205, ex = 14;
    const g = (p) => { const v = Math.round(base * (1 - Math.min(0.95, ex * p / 100))); return `rgb(${v},${Math.round(v * 0.93)},${Math.round(v * 0.82)})`; };
    sv("rect", { x: 10, y: 20, width: 340, height: 120, rx: 8, fill: g(0) }, svg);
    const pA = dark("hydrogen", l, dH), pB = dark("salt", l, dB);
    sv("circle", { cx: 110, cy: 80, r: 10 + 90 * dH, fill: g(pA) }, svg);
    sv("circle", { cx: 250, cy: 80, r: 10 + 90 * dB, fill: g(pB) }, svg);
    for (const [x, t, p, col] of [[110, labels[0], pA, COL.hydrogen], [250, labels[1], pB, COL.salt]]) {
      const a = sv("text", { x, y: 157, "text-anchor": "middle", class: "su-gl", fill: col }, svg); a.textContent = t;
      const b = sv("text", { x, y: 14, "text-anchor": "middle", class: "su-gv" }, svg); b.textContent = `${p.toFixed(1)} % darker`;
    }
    const n2 = sv("text", { x: 346, y: 134, "text-anchor": "end", class: "su-tick" }, svg); n2.textContent = "darkness × 14, to be seen";
    return [pA, pB];
  }

  function draw() {
    tb.forEach((b, k) => { b.classList.toggle("on", k + 1 === step); b.classList.toggle("done", k + 1 < step || (k === 1 && matched)); });
    body.innerHTML = ""; nav.innerHTML = "";
    if (step === 1) {
      goal.innerHTML = GOALS[0]; fitGoal();
      slider(body, false);
      const g = el("div", { class: "su-g2" }, body);
      const p1 = el("div", { class: "bp-p" }, g); el("div", { class: "bp-h", text: `At ${L.toFixed(1)} Å: how much each removes (Σ, cm⁻¹)` }, p1);
      const svg = sv("svg", { viewBox: "0 0 360 230", class: "su-bars" }, p1);
      const top = 4.2, Yb = (v) => 190 - 170 * v / top;
      // the axis of Σ (her rule: an axis on every figure)
      sv("line", { x1: 50, x2: 50, y1: Yb(0), y2: Yb(top), stroke: "var(--w-muted)" }, svg);
      for (let v = 0; v <= 4; v++) {
        sv("line", { x1: 46, x2: 50, y1: Yb(v), y2: Yb(v), stroke: "var(--w-muted)" }, svg);
        sv("line", { x1: 50, x2: 352, y1: Yb(v), y2: Yb(v), stroke: "var(--w-line)", "stroke-width": 0.6 }, svg);
        const tk = sv("text", { x: 43, y: Yb(v) + 4, "text-anchor": "end", class: "su-tick" }, svg); tk.textContent = String(v);
      }
      const yt = sv("text", { x: 14, y: Yb(top / 2), "text-anchor": "middle", class: "su-lab", transform: `rotate(-90 14 ${Yb(top / 2)})` }, svg); yt.textContent = "Σ (cm⁻¹)";
      ["matrix", "hydrogen", "salt"].forEach((m, k) => {
        const x = 70 + k * 98, a = at(c[m].a, L), s = at(c[m].s, L);
        sv("rect", { x, y: Yb(a), width: 64, height: 190 - Yb(a), fill: "var(--w-red)" }, svg);
        sv("rect", { x, y: Yb(a + s), width: 64, height: Yb(a) - Yb(a + s), fill: "var(--w-blue)" }, svg);
        const t = sv("text", { x: x + 32, y: Yb(a + s) - 6, "text-anchor": "middle", class: "su-gv" }, svg); t.textContent = (a + s).toFixed(2);
        const u = sv("text", { x: x + 32, y: 208, "text-anchor": "middle", class: "su-gl", fill: COL[m] }, svg); u.textContent = m === "hydrogen" ? "hydrogen grain" : m === "salt" ? "salt grain" : "matrix";
        const pc = sv("text", { x: x + 32, y: 224, "text-anchor": "middle", class: "su-tick" }, svg); pc.textContent = `${Math.round(100 * a / (a + s))} % absorbed`;
      });
      el("div", { class: "st-note", html: "<b style='color:var(--w-red)'>Red</b>: absorbed (the neutron is gone). <b style='color:var(--w-blue)'>Blue</b>: scattered (sent off to the side, it misses the camera). Both darken the image." }, p1);
      const p2 = el("div", { class: "bp-p" }, g); el("div", { class: "bp-h", text: "The same, at every wavelength" }, p2);
      const ch = chart(p2, { x0: 1, x1: 8, y0: 0, y1: 4.2, xt: [1, 2, 3, 4, 5, 6, 7, 8], yt: [0, 1, 2, 3, 4], xl: "wavelength λ (Å)", yl: "Σ (cm⁻¹)",
        legend: [["hydrogen grain", COL.hydrogen], ["salt grain", COL.salt], ["matrix", COL.matrix]],
        series: ["matrix", "hydrogen", "salt"].flatMap((m) => [{ x: lam, y: lam.map((_, i) => tot(m, i)), color: COL[m] }, { x: lam, y: c[m].a, color: COL[m], dash: "4 4", w: 1.6 }]) });
      sv("line", { x1: ch.X(L), x2: ch.X(L), y1: ch.T, y2: ch.H - ch.B, stroke: hue(L), "stroke-width": 2 }, ch.svg);
      el("div", { class: "st-note", html: "Solid: everything removed. Dashed: the absorption alone. The gap between them is the scattering." }, p2);
      const aH = at(c.hydrogen.a, L) / S("hydrogen", L), aS = at(c.salt.a, L) / S("salt", L);
      el("div", { class: "fx-txt", html: `At ${L.toFixed(1)} Å the hydrogen grain mostly <b>scatters</b> (${Math.round(100 * (1 - aH))} % of what it removes); the salt mostly <b>absorbs</b> (${Math.round(100 * aS)} %): its chlorine swallows neutrons, and the slower they are, the more (in proportion to λ: a slow neutron stays longer near each nucleus). So the two grains do not grow darker in the same way when the neutrons slow down. (The small steps of the salt are its Bragg edges: past each one, a family of planes of its crystal stops reflecting neutrons.)` }, body);
      const b = el("button", { class: "su-next", text: "Next: can one image tell them apart? →" }, nav); b.onclick = () => { step = 2; draw(); };
    } else if (step === 2) {
      // the reference wavelength said to be arbitrary (her request of 2026-12-15)
      goal.innerHTML = GOALS[1]; fitGoal();
      slider(body, true);
      const g = el("div", { class: "su-g2" }, body);
      const p1 = el("div", { class: "bp-p" }, g); el("div", { class: "bp-h", text: "Two grains in the rock, seen at 7 Å" }, p1);
      const [pA, pB] = slab(p1, 7, c.dH, dSalt, [`hydrogen, ${c.dH.toFixed(2)} mm`, `salt, ${dSalt.toFixed(3)} mm`]);
      const p2 = el("div", { class: "bp-p" }, g); el("div", { class: "bp-h", text: "The thickness of the grain of salt" }, p2);
      const r = el("input", { type: "range", min: 0.02, max: 0.3, step: 0.001, value: dSalt, class: "su-range" }, p2);
      r.oninput = () => { dSalt = +r.value; if (Math.abs(dark("salt", 7, dSalt) - dark("hydrogen", 7, c.dH)) < 0.04 * dark("hydrogen", 7, c.dH)) matched = true; draw(); };
      el("div", { class: "st-note", html: "Drag: a thicker grain stops more neutrons, so it is darker. The grain of hydrogen keeps its 0.12 mm." }, p2);
      const gap = pB - pA;
      el("div", { class: "su-meter", html: `Salt − hydrogen: <b style="color:${Math.abs(gap) < 0.04 * pA ? "var(--w-green)" : "var(--w-hl)"}">${gap >= 0 ? "+" : ""}${gap.toFixed(2)} %</b>` }, p2);
      const ok = Math.abs(gap) < 0.04 * pA;
      el("div", { class: "fx-txt", html: ok ?
        `<b>Same darkness.</b> A salt grain of ${dSalt.toFixed(3)} mm is as dark as a hydrogen grain of ${c.dH.toFixed(2)} mm. From one image at one wavelength nobody can tell them apart: the darkness mixes <i>what</i> the grain is made of with <i>how thick</i> it is, and a radiograph never gives the thickness of a grain. <b>That is why the curves are scaled</b> in the next step and in the room below: to compare only <i>how the darkness changes with the wavelength</i>, which does not depend on the thickness.` :
        `${gap < 0 ? "The salt is still paler: make it thicker." : "The salt is now darker: make it thinner."} A grain of salt is less dark than one of hydrogen of the same thickness, but a thicker one can catch up.` }, body);
      if (ok) { const b = el("button", { class: "su-next", text: "Next: change the color of the neutrons →" }, nav); b.onclick = () => { step = 3; draw(); }; }
      else { const h = el("button", { class: "bp-seg", text: "Do it for me" }, nav); h.onclick = () => { dSalt = dMatch; matched = true; draw(); }; }
    } else {
      const dB = matched ? dSalt : dMatch;
      goal.innerHTML = GOALS[2]; fitGoal();
      slider(body, false);
      const g = el("div", { class: "su-g2" }, body);
      const p1 = el("div", { class: "bp-p" }, g); el("div", { class: "bp-h", text: `The same two grains, at ${L.toFixed(1)} Å` }, p1);
      const [pA, pB] = slab(p1, L, c.dH, dB, ["hydrogen", "salt"]);
      const p2 = el("div", { class: "bp-p" }, g);
      const hh = el("div", { class: "bp-h su-hrow" }, p2); el("span", { text: "How dark each grain is, at every wavelength" }, hh);
      const sw = el("button", { class: "bp-seg" + (scaled ? " on" : ""), text: "scaled to 7 Å" }, hh); sw.onclick = () => { scaled = !scaled; draw(); };
      const yA = lam.map((l) => dark("hydrogen", l, c.dH)), yB = lam.map((l) => dark("salt", l, dB));
      const sA = dark("hydrogen", 7, c.dH), sB = dark("salt", 7, dB);
      const f = scaled ? [100 / sA, 100 / sB] : [1, 1], top = scaled ? 120 : Math.ceil(1.15 * Math.max(...yA, ...yB));
      const ch = chart(p2, { x0: 1, x1: 8, y0: 0, y1: top, xt: [1, 2, 3, 4, 5, 6, 7, 8], yt: scaled ? [0, 25, 50, 75, 100] : [0, 1, 2, 3, 4, 5].filter((v) => v <= top),
        xl: "wavelength λ (Å)", yl: scaled ? "% of its darkness at 7 Å" : "% darker than the rock",
        legend: [["hydrogen grain", COL.hydrogen], ["salt grain", COL.salt]],
        series: [{ x: lam, y: yA.map((v) => v * f[0]), color: COL.hydrogen }, { x: lam, y: yB.map((v) => v * f[1]), color: COL.salt }] });
      sv("line", { x1: ch.X(L), x2: ch.X(L), y1: ch.T, y2: ch.H - ch.B, stroke: hue(L), "stroke-width": 2 }, ch.svg);
      for (const [p, k, col] of [[pA, 0, COL.hydrogen], [pB, 1, COL.salt]]) sv("circle", { cx: ch.X(L), cy: ch.Y(p * f[k]), r: 5, fill: col }, ch.svg);
      el("div", { class: "st-note", html: scaled ? "Each curve divided by its own value at 7 Å: what stays is its <b>shape</b>, the same whatever the thickness of the grain. This is the plot the room below compares with your grain. The reference, 7 Å, is <b>arbitrary</b>: with another one, every percentage changes, but hydrogen still keeps much more of its darkness than salt toward short wavelengths." : "They meet at 7 Å, where you matched them in step 2." }, p2);
      const rA = pA / sA, rB = pB / sB;
      el("div", { class: "fx-txt", html: L > 6 ? "Move the wavelength to the left, toward the fast neutrons." :
        `At ${L.toFixed(1)} Å the hydrogen grain keeps <b>${Math.round(100 * rA)} %</b> of its darkness at 7 Å, the salt only <b>${Math.round(100 * rB)} %</b>: ${rA > rB ? "the salt fades faster, because its absorption falls in proportion to λ, while the scattering of hydrogen is already large at short wavelengths" : "here they are still alike"}. Equal in one color, different in another: that is the <b>color test</b>. Go back to step 2 and choose another thickness, then press <i>scaled to 7 Å</i>: the shapes do not move. Below, you do the same with your own grain.` }, body);
    }
  }
  draw();
  return steadyTabs(root, titles.length, (i) => { step = i + 1; draw(); },
    () => { const s = step; return () => { step = s; draw(); }; });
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
