// The game of the battery modules (experiments/battery_operando, the last module, kit.game_bench). Supplier B's cell,
// charged faster, runs its cycle once; ODIN is shared tonight: 8 images of 10 minutes. The student places them on the
// cycle (the cycler's current is known in advance), measures (the fast twin of kit.game_measure), reads the profiles of
// Δμ, converts with the calibration curve, and sends Fyr three answers; the score counts them and the images left.
// Model "state": times (the images placed), pick (the profile shown), xsent, losssent, fills. "result" (Python):
// y, times, dmu, sigma, then score, truth after the sending.
const NS = "http://www.w3.org/2000/svg";
function el(tag, a = {}, p = null) { const e = document.createElement(tag); for (const [k, v] of Object.entries(a)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); } if (p) p.appendChild(e); return e; }
function sv(tag, a, p) { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(a || {})) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); } if (p) p.appendChild(e); return e; }
function frame(g, o) {
  const X = (v) => o.L + (o.R - o.L) * (v - o.x0) / (o.x1 - o.x0), Y = (v) => o.B - (o.B - o.T) * (v - o.y0) / (o.y1 - o.y0);
  for (const v of o.yt) { sv("line", { x1: o.L, x2: o.R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, g); sv("text", { x: o.L - 5, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: (o.fy || String)(v) }, g); }
  for (const v of o.xt) { sv("line", { x1: X(v), x2: X(v), y1: o.B, y2: o.B + 4, stroke: "var(--w-muted)" }, g); sv("text", { x: X(v), y: o.B + 16, "text-anchor": "middle", class: "stl-tk", text: (o.fx || String)(v) }, g); }
  sv("line", { x1: o.L, x2: o.R, y1: o.B, y2: o.B, stroke: "var(--w-muted)" }, g); sv("line", { x1: o.L, x2: o.L, y1: o.T, y2: o.B, stroke: "var(--w-muted)" }, g);
  sv("text", { x: (o.L + o.R) / 2, y: o.B + 32, "text-anchor": "middle", class: "stl-ax", text: o.xl }, g);
  const ym = (o.T + o.B) / 2, yx = o.yx || 12; sv("text", { x: yx, y: ym, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 ${yx} ${ym})`, text: o.yl }, g);
  return { X, Y };
}
const interp = (v, xs, ys) => { if (v <= xs[0]) return ys[0]; for (let i = 1; i < xs.length; i++) if (v <= xs[i]) return ys[i - 1] + (ys[i] - ys[i - 1]) * (v - xs[i - 1]) / (xs[i] - xs[i - 1]); return ys[ys.length - 1]; };
const COLS = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#B279A2", "#9D755D", "#EECA3B"];

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ times: [], pick: 0, xsent: "", losssent: "", fills: null }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The game · supplier B's cell, one cycle, 8 images" }, root);
  const pT = el("div", { class: "stl-p" }, root);
  el("div", { class: "stl-h", text: "A · Place your images on the cycle (click to add, click an image to remove it)" }, pT);
  const todoT = el("div", { class: "stl-todo" }, pT);
  const gT = sv("svg", { viewBox: "0 0 900 210", class: "stl-svg bat-slot" }, pT);
  const rowT = el("div", { class: "stl-row" }, pT);
  const bM = el("button", { class: "stl-go", text: "Measure these images" }, rowT);
  const bAg = el("button", { class: "stl-seg", text: "Start again (a new cell)" }, rowT);
  const fbT = el("div", { class: "stl-fb" }, pT);

  const grid = el("div", { class: "stl-two", style: "margin-top:12px" }, root);
  const pP = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Your profiles" }, pP);
  const rowK = el("div", { class: "stl-row" }, pP);
  const gP = sv("svg", { viewBox: "0 0 470 270", class: "stl-svg" }, pP);
  const rdP = el("div", { class: "stl-read" }, pP);
  const pS = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "C · Convert and send to Fyr" }, pS);
  const gC = sv("svg", { viewBox: "0 0 470 230", class: "stl-svg" }, pS);
  const form = el("div", {}, pS);
  const r1 = el("div", { class: "stl-row" }, form); el("span", { class: "stl-l", text: "mean x at the end of the charge" }, r1);
  const iX = el("input", { class: "stl-num", type: "number", step: "0.01" }, r1);
  const r2 = el("div", { class: "stl-row" }, form); el("span", { class: "stl-l", text: "lithium lost (mAh/g)" }, r2);
  const iL = el("input", { class: "stl-num", type: "number", step: "1" }, r2);
  const r3 = el("div", { class: "stl-row" }, form); el("span", { class: "stl-l", text: "far side filled at the end of the charge?" }, r3);
  const bY = el("button", { class: "stl-seg", text: "yes, nearly as much as the near side" }, r3), bN = el("button", { class: "stl-seg", text: "no, clearly less" }, r3);
  const bS = el("button", { class: "stl-go", text: "Send to Fyr" }, el("div", { class: "stl-row" }, form));
  const score = el("div", {}, pS);

  const I = (t) => t < c.t_lith ? c.current : (t < c.t_lith + c.t_delith ? -c.current : 0);
  const oT = { L: 60, R: 880, T: 16, B: 150, x0: 0, x1: c.t_end, y0: -1.5 * c.current, y1: 1.5 * c.current, xt: [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55].filter((v) => v <= c.t_end), yt: [-c.current, 0, c.current], xl: "time of the cycle (h)", yl: "current (mA)", fy: (v) => v.toFixed(1) };
  function drawT() {
    const r = model.get("result") || {};
    const done = !!(r.dmu || r.no_ref);
    gT.innerHTML = "";
    const { X, Y } = frame(gT, oT);
    let d = ""; for (let t = 0; t <= c.t_end; t += 0.1) d += (d ? " L" : "M") + `${X(t).toFixed(1)} ${Y(I(t)).toFixed(1)}`;
    sv("path", { d, fill: "none", stroke: "var(--w-green)", "stroke-width": 2 }, gT);
    sv("text", { x: X(c.t_lith / 2), y: Y(I(1)) - 6, "text-anchor": "middle", class: "stl-tk", text: `charge (lithiation), C/${c.crate}` }, gT);
    sv("text", { x: X(c.t_lith + c.t_delith / 2), y: Y(-c.current) + 14, "text-anchor": "middle", class: "stl-tk", text: "discharge (delithiation)" }, gT);
    sv("text", { x: X((c.t_lith + c.t_delith + c.t_end) / 2), y: Y(0) - 6, "text-anchor": "middle", class: "stl-tk", text: "rest" }, gT);
    st.times.forEach((t, i) => {
      const g = sv("g", {}, gT);
      sv("rect", { x: X(t) - 5, y: oT.T, width: 10, height: oT.B - oT.T, fill: COLS[i % 8], opacity: 0.55, rx: 2 }, g);
      sv("text", { x: X(t), y: oT.T - 3, "text-anchor": "middle", class: "stl-tk", text: `${t.toFixed(1)}` }, g);
      g.addEventListener("click", (ev) => { ev.stopPropagation(); if (done) return; st.times.splice(i, 1); save(); draw(); });
    });
    bM.disabled = done || !st.times.length;
    bAg.disabled = !done;
    todoT.innerHTML = done ? "Measured. Read your profiles below." :
      `The cell runs its cycle once, tonight. You may take up to <b>${c.slots} images of ${c.exposure / 60} minutes</b>; each image you leave goes to the other user and adds points. Fyr wants: how full the electrode is at the end of the charge, whether the far side filled, and how much lithium is lost. <b>${c.slots - st.times.length} left.</b>`;
    fbT.className = "stl-fb " + (r.no_ref ? "no" : "");
    fbT.innerHTML = r.no_ref ? "No image of the pristine cell (0 h): nothing to divide by, no change of attenuation can be computed. Start again." : "";
  }
  gT.addEventListener("click", (ev) => {
    const r = model.get("result") || {};
    if (r.dmu || r.no_ref || st.times.length >= c.slots) return;
    const b = gT.getBoundingClientRect(), px = (ev.clientX - b.left) * 900 / b.width;
    let t = oT.x0 + (oT.x1 - oT.x0) * (px - oT.L) / (oT.R - oT.L);
    if (t < -0.5 || t > c.t_end + 0.5) return;
    t = Math.max(0, Math.min(c.t_end, Math.round(t * 2) / 2));
    if (st.times.some((v) => Math.abs(v - t) < 0.25)) return;
    st.times.push(t); st.times.sort((a, b) => a - b); save(); draw();
  });
  const meanIn = (p, y, z) => { let s = 0, m = 0; y.forEach((v, i) => { if (v > z[0] && v < z[1]) { s += p[i]; m++; } }); return s / m; };
  function drawP() {
    const r = model.get("result") || {};
    grid.classList.toggle("bat-lock", !r.dmu);
    gP.innerHTML = ""; rowK.innerHTML = "";
    const o = { L: 56, R: 455, T: 14, B: 220, x0: -0.4, x1: 0.6, y0: -0.2, y1: 1.4, xt: [-0.4, -0.2, 0, 0.2, 0.4, 0.6], yt: [0, 0.4, 0.8, 1.2], xl: "y, depth from the separator (mm)", yl: "Δμ since 0 h (cm⁻¹)", fx: (v) => v.toFixed(1), fy: (v) => v.toFixed(1) };
    const { X, Y } = frame(gP, o);
    sv("rect", { x: X(0), y: o.T, width: X(0.4) - X(0), height: o.B - o.T, fill: "var(--w-orange)", opacity: 0.1 }, gP);
    if (!r.dmu) return;
    el("span", { class: "stl-l", text: "show" }, rowK);
    r.times.forEach((t, i) => { const b = el("button", { class: "stl-seg" + (st.pick === i ? " on" : ""), text: `${t} h` }, rowK); b.style.borderColor = COLS[i % 8]; b.onclick = () => { st.pick = i; save(); drawP(); drawC(); }; });
    r.dmu.forEach((p, i) => {
      let d = ""; r.y.forEach((y, j) => { d += (d ? " L" : "M") + `${X(y).toFixed(1)} ${Y(Math.max(o.y0, Math.min(o.y1, p[j]))).toFixed(1)}`; });
      sv("path", { d, fill: "none", stroke: COLS[i % 8], "stroke-width": i === st.pick ? 2.6 : 1, opacity: i === st.pick ? 1 : 0.45 }, gP);
    });
    const p = r.dmu[st.pick] || r.dmu[0];
    rdP.innerHTML = `At <b>${r.times[st.pick]} h</b>: mean Δμ of the electrode <b>${meanIn(p, r.y, [0.03, 0.37]).toFixed(3)}</b>, near the separator ${meanIn(p, r.y, [0.03, 0.12]).toFixed(3)}, near the collector ${meanIn(p, r.y, [0.28, 0.37]).toFixed(3)} cm⁻¹ (noise of a row ${r.sigma.toFixed(3)}).`;
  }
  function drawC() {
    const r = model.get("result") || {};
    gC.innerHTML = "";
    const o = { L: 56, R: 455, T: 14, B: 180, x0: 0, x1: 1.2, y0: 0, y1: 1.3, xt: [0, 0.2, 0.4, 0.6, 0.8, 1, 1.2], yt: [0, 0.4, 0.8, 1.2], xl: "x in LiₓC₆", yl: "Δμ (cm⁻¹)", fx: (v) => v.toFixed(1), fy: (v) => v.toFixed(1) };
    const { X, Y } = frame(gC, o);
    let d = ""; c.dmu.x.forEach((x, i) => { if (x <= 1.2) d += (d ? " L" : "M") + `${X(x).toFixed(1)} ${Y(c.dmu.hard[i]).toFixed(1)}`; });
    sv("path", { d, fill: "none", stroke: "var(--w-text2)", "stroke-width": 2 }, gC);
    if (r.dmu) {
      const m = meanIn(r.dmu[st.pick], r.y, [0.03, 0.37]);          // the student reads x where this line meets the curve
      sv("line", { x1: o.L, x2: o.R, y1: Y(m), y2: Y(m), stroke: COLS[st.pick % 8], "stroke-dasharray": "4 3" }, gC);
      sv("text", { x: o.L + 6, y: Y(m) - 5, class: "stl-tk", text: `mean Δμ at ${r.times[st.pick]} h` }, gC);
      for (let x = 0.1; x < 1.2; x += 0.1) sv("line", { x1: X(x), x2: X(x), y1: o.T, y2: o.B, stroke: "var(--w-grid)" }, gC);
    }
    sv("text", { x: o.R - 4, y: o.B - 8, "text-anchor": "end", class: "stl-tk", text: `the calibration of module 4; 1 x = ${c.cap} mAh/g` }, gC);
  }
  function drawS() {
    const r = model.get("result") || {};
    bY.classList.toggle("on", st.fills === true); bN.classList.toggle("on", st.fills === false);
    const sent = !!r.score;
    [iX, iL, bY, bN, bS].forEach((b) => { b.disabled = sent || !r.dmu; });
    iX.value = st.xsent; iL.value = st.losssent;
    if (!sent) { score.innerHTML = ""; return; }
    score.innerHTML = `<table class="stl-tbl"><tr><th>answer</th><th>you</th><th>the cell</th><th class="n">points</th></tr>` +
      r.score.lines.map((l) => `<tr><td>${l[0]}</td><td>${l[1]}</td><td>${l[2]}</td><td class="n">${l[3]}</td></tr>`).join("") +
      `<tr><td colspan="3"><b>score</b></td><td class="n"><b>${r.score.points}</b></td></tr></table>`;
  }
  function draw() { drawT(); drawP(); drawC(); drawS(); }
  bM.onclick = () => { model.send({ do: "measure", times: st.times }); };
  bAg.onclick = () => { st.times = []; st.pick = 0; st.xsent = ""; st.losssent = ""; st.fills = null; save(); model.send({ do: "again" }); };
  iX.oninput = () => { st.xsent = iX.value; save(); };
  iL.oninput = () => { st.losssent = iL.value; save(); };
  bY.onclick = () => { st.fills = true; save(); drawS(); };
  bN.onclick = () => { st.fills = false; save(); drawS(); };
  bS.onclick = () => {
    if (st.xsent === "" || st.losssent === "" || st.fills == null) { score.innerHTML = "<div class='stl-fb no'>Fill the three answers first.</div>"; return; }
    model.send({ do: "send", x: +st.xsent, loss: +st.losssent, fills: st.fills });
  };
  model.on("change:result", draw);
  draw();
}
if (typeof window !== "undefined" && !window.__twinSvgCap) {
  window.__twinSvgCap = true;
  const capSvg = (s) => {
    if (s.dataset.capped || s.getAttribute("preserveAspectRatio") === "none" || s.getAttribute("width")) return;
    const w = parseFloat((s.getAttribute("viewBox") || "").split(/[ ,]+/)[2]);
    const cs = getComputedStyle(s);
    if (!w || cs.maxWidth !== "none" || cs.position === "absolute") return;
    s.dataset.capped = "1"; s.style.maxWidth = Math.round(1.0 * w) + "px"; s.style.marginLeft = s.style.marginRight = "auto";
  };
  const scan = (n) => { if (n.nodeType !== 1) return; if (n.matches("svg[viewBox]")) capSvg(n); n.querySelectorAll("svg[viewBox]").forEach(capSvg); };
  const start = () => { scan(document.body); new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true }); };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
}
export default { render };
