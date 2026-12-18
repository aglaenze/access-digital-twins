// The film bench of the battery modules (experiments/battery_operando, module 3, kit.movie_bench), on the student's
// own images (kit.profiles: rows y across the depth, the band ±2.75 mm along the layers averaged).
//   1. the reference: the open beam (μ of everything on the path) or the pristine cell (Δμ: only what changed);
//   2. a guess: where will the lithium enter first?
//   3. the film: a time slider; the image of Δμ, the cycler (current and charge passed), the profile Δμ(y) with two
//      probes (near the separator, near the collector) whose values pile up on a plot against time as the student
//      plays the film;
//   4. once most of the film is seen: the whole cycle at once, time across and depth up.
// Model "state": ref ("open"/"pristine"), tried (both references seen), guess, k (index of the time), seen [indices].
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
const VIR = [[68, 1, 84], [59, 82, 139], [33, 145, 140], [94, 201, 98], [253, 231, 37]];
function vir(t) { t = Math.max(0, Math.min(1, t)) * (VIR.length - 1); const i = Math.min(VIR.length - 2, Math.floor(t)), f = t - i; return VIR[i].map((v, k) => Math.round(v + f * (VIR[i + 1][k] - v))); }
const VMAX = 1.2;

function render({ model, el: root }) {
  const c = model.get("ctx"), P = c.P;
  const n = P.times.length;
  const st = Object.assign({ ref: null, tried: [], guess: null, k: 0, seen: [0] }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  const meanIn = (k, z) => { let s = 0, m = 0; P.y.forEach((y, i) => { if (y > z[0] && y < z[1]) { s += P.dmu[k][i]; m++; } }); return m ? s / m : 0; };
  const Q = (t) => t <= c.t_lith ? c.current * t : Math.max(c.current * (2 * c.t_lith - t), c.current * (c.t_lith - c.t_delith));
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Your film · the lithium across the depth of Fyr's electrode" }, root);

  // ---------------------------------------------------------------------------------------- 1 and 2: reference, guess
  const top = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, top);
  el("div", { class: "stl-h", text: "1 · Which reference?" }, pA);
  const todoA = el("div", { class: "stl-todo" }, pA);
  const rowR = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "divide by" }, rowR);
  const bO = el("button", { class: "stl-seg", text: "the open beam" }, rowR);
  const bP = el("button", { class: "stl-seg", text: "the pristine cell (0 h)" }, rowR);
  const gA = sv("svg", { viewBox: "0 0 470 260", class: "stl-svg" }, pA);
  const fbA = el("div", { class: "stl-fb" }, pA);
  const pG = el("div", { class: "stl-p" }, top);
  el("div", { class: "stl-h", text: "2 · Your guess" }, pG);
  const todoG = el("div", { class: "stl-todo" }, pG);
  const rowG = el("div", { class: "stl-row" }, pG);
  const guesses = [["near", "near the separator first"], ["far", "near the steel collector first"], ["even", "evenly through the depth"]];
  const gB = guesses.map(([k, t]) => { const b = el("button", { class: "stl-seg", text: t }, rowG); b.onclick = () => { if (st.guess) return; st.guess = k; save(); draw(); }; return [k, b]; });
  const fbG = el("div", { class: "stl-fb" }, pG);
  el("div", { class: "stl-cap", html: "The ions come through the separator (y below 0); the electrons through the steel collector (y above 0.40 mm)." }, pG);

  // ---------------------------------------------------------------------------------------- 3: the film
  const film = el("div", { class: "stl-p", style: "margin-top:12px" }, root);
  el("div", { class: "stl-h", text: "3 · Play the film" }, film);
  const todoF = el("div", { class: "stl-todo" }, film);
  const rowT = el("div", { class: "stl-row" }, film);
  el("span", { class: "stl-l", text: "time of the cycle" }, rowT);
  const tS = el("input", { type: "range", min: "0", max: String(n - 1), step: "1", value: String(st.k), class: "stl-range" }, rowT);
  const tV = el("b", { class: "stl-v" }, rowT);
  const play = el("button", { class: "stl-seg", text: "▶ play" }, rowT);
  const fg = el("div", { class: "stl-two" }, film);
  const left = el("div", {}, fg), right = el("div", {}, fg);
  const cv = el("canvas", { class: "bat-canvas" }, left);
  const gM = sv("svg", { viewBox: "0 0 470 46", class: "stl-svg" }, left);
  const gC = sv("svg", { viewBox: "0 0 470 200", class: "stl-svg" }, left);
  const gP = sv("svg", { viewBox: "0 0 470 260", class: "stl-svg" }, right);
  const gT = sv("svg", { viewBox: "0 0 470 230", class: "stl-svg" }, right);
  const rd = el("div", { class: "stl-read" }, film);

  // ---------------------------------------------------------------------------------------- 4: the whole cycle
  const whole = el("div", { class: "stl-p", style: "margin-top:12px" }, root);
  el("div", { class: "stl-h", text: "4 · The whole cycle at once" }, whole);
  const todoW = el("div", { class: "stl-todo" }, whole);
  const gW = sv("svg", { viewBox: "0 0 760 300", class: "stl-svg" }, whole);

  function drawA() {
    gA.innerHTML = "";
    const k = st.ref === "open" ? 0 : st.k;
    const pr = st.ref === "open";
    const vals = st.ref ? (pr ? P.mu[0] : P.dmu[st.k]) : null;
    const y1 = pr ? 7 : 1.4;
    const o = { L: 56, R: 455, T: 14, B: 214, x0: -1.3, x1: 0.75, y0: pr ? 0 : -0.2, y1, xt: [-1.2, -0.8, -0.4, 0, 0.4], yt: pr ? [0, 2, 4, 6] : [0, 0.4, 0.8, 1.2], xl: "y, depth from the separator (mm)", yl: pr ? "μ, all of the path (cm⁻¹)" : "Δμ since 0 h (cm⁻¹)", fx: (v) => v.toFixed(1), fy: (v) => pr ? String(v) : v.toFixed(1) };
    const { X, Y } = frame(gA, o);
    [[c.lithium, "lithium", "var(--w-blue)"], [c.separator, "sep.", "var(--w-muted)"], [c.electrode, "graphite", "var(--w-orange)"]].forEach(([z, t, col]) => {
      sv("rect", { x: X(z[0]), y: o.T, width: X(z[1]) - X(z[0]), height: o.B - o.T, fill: col, opacity: 0.1 }, gA);
      sv("text", { x: (X(z[0]) + X(z[1])) / 2, y: o.T + 12, "text-anchor": "middle", class: "stl-tk", text: t }, gA);
    });
    if (vals) {
      let d = ""; P.y.forEach((y, i) => { const v = Math.max(o.y0, Math.min(o.y1, vals[i])); d += (d ? " L" : "M") + `${X(y).toFixed(1)} ${Y(v).toFixed(1)}`; });
      sv("path", { d, fill: "none", stroke: "var(--w-red)", "stroke-width": 1.8 }, gA);
      sv("text", { x: o.R, y: o.T + 26, "text-anchor": "end", class: "stl-t", text: pr ? "the pristine cell, 0 h" : `${P.times[st.k]} h` }, gA);
    }
    bO.classList.toggle("on", st.ref === "open"); bP.classList.toggle("on", st.ref === "pristine");
    if (!st.ref) { todoA.innerHTML = "The camera sees everything on the path of the beam. To see the lithium move, each image is divided by a reference. <b>Try both.</b>"; fbA.textContent = ""; }
    else if (st.tried.length < 2) todoA.innerHTML = "Now try the <b>other</b> reference.";
    else todoA.innerHTML = "Which one shows only the lithium that moved? Keep it selected for the film.";
    if (st.ref === "open") { fbA.className = "stl-fb no"; fbA.innerHTML = `With the open beam, μ is already ${meanOpen().toFixed(2)} cm⁻¹ in the electrode at 0 h, before any lithium: the graphite, the electrolyte, the casing. The lithium metal is off the scale.`; }
    else if (st.ref === "pristine") { fbA.className = "stl-fb ok"; fbA.innerHTML = "With the pristine cell, everything that does not change cancels: at 0 h the profile is flat at zero, only noise. What rises later is the lithium."; }
  }
  const meanOpen = () => { let s = 0, m = 0; P.y.forEach((y, i) => { if (y > 0.03 && y < 0.37) { s += P.mu[0][i]; m++; } }); return s / m; };

  function drawMap() {
    const m = P.maps[st.k], h = m.length, w = m[0].length, S = 1;
    cv.width = w; cv.height = h * S;
    const ctx = cv.getContext("2d"), d = ctx.createImageData(w, h * S);
    for (let i = 0; i < h * S; i++) for (let j = 0; j < w; j++) { const v = m[h - 1 - Math.floor(i / S)][j], col = vir(v / VMAX), q = 4 * (i * w + j); d.data[q] = col[0]; d.data[q + 1] = col[1]; d.data[q + 2] = col[2]; d.data[q + 3] = 255; }
    ctx.putImageData(d, 0, 0);
    cv.style.aspectRatio = `14.1 / ${(5 * (P.map_y[1] - P.map_y[0])).toFixed(2)}`;
    gM.innerHTML = "";
    for (let i = 0; i <= 50; i++) sv("rect", { x: 60 + i * 7, y: 4, width: 7.5, height: 10, fill: `rgb(${vir(i / 50).join(",")})` }, gM);
    sv("text", { x: 54, y: 13, "text-anchor": "end", class: "stl-tk", text: "Δμ (cm⁻¹): 0" }, gM);
    sv("text", { x: 416, y: 13, class: "stl-tk", text: VMAX.toFixed(1) }, gM);
    sv("text", { x: 235, y: 32, "text-anchor": "middle", class: "stl-tk", text: `x, across the beam: ${P.x[0].toFixed(0)} to ${P.x[P.x.length - 1].toFixed(0)} mm · y, up the cell: ${P.map_y[0].toFixed(1)} (bottom) to ${P.map_y[1].toFixed(1)} mm, drawn 5 × taller` }, gM);
  }
  function drawCycler() {
    gC.innerHTML = "";
    const o = { L: 56, R: 455, T: 12, B: 150, x0: 0, x1: 55, y0: 0, y1: Math.ceil(c.current * c.t_lith / 10) * 10, xt: [0, 10, 20, 30, 40, 50], yt: [0, 10, 20, 30, 40], xl: "time of the cycle (h)", yl: "charge in (mAh)" };
    const { X, Y } = frame(gC, o);
    let d = ""; for (let t = 0; t <= 55; t += 0.25) d += (d ? " L" : "M") + `${X(t).toFixed(1)} ${Y(Q(t)).toFixed(1)}`;
    sv("path", { d, fill: "none", stroke: "var(--w-green)", "stroke-width": 2 }, gC);
    const t = P.times[st.k];
    sv("line", { x1: X(t), x2: X(t), y1: o.T, y2: o.B, stroke: "var(--w-hl)", "stroke-width": 1.5 }, gC);
    const I = t < c.t_lith ? c.current : (t < c.t_lith + c.t_delith ? -c.current : 0);
    sv("text", { x: o.R, y: o.T + 12, "text-anchor": "end", class: "stl-t", text: `the cycler: I = ${I.toFixed(2)} mA, ${Q(t).toFixed(1)} mAh in` }, gC);
    sv("text", { x: X(c.t_lith / 2), y: o.B - 6, "text-anchor": "middle", class: "stl-tk", text: "lithiation" }, gC);
    sv("text", { x: X(c.t_lith + c.t_delith / 2), y: o.B - 6, "text-anchor": "middle", class: "stl-tk", text: "delithiation" }, gC);
    sv("text", { x: X(53), y: o.B - 6, "text-anchor": "middle", class: "stl-tk", text: "rest" }, gC);
  }
  function drawProfile() {
    gP.innerHTML = "";
    const o = { L: 56, R: 455, T: 14, B: 214, x0: -0.4, x1: 0.6, y0: -0.2, y1: 1.4, xt: [-0.4, -0.2, 0, 0.2, 0.4, 0.6], yt: [0, 0.4, 0.8, 1.2], xl: "y, depth from the separator (mm)", yl: "Δμ (cm⁻¹)", fx: (v) => v.toFixed(1), fy: (v) => v.toFixed(1) };
    const { X, Y } = frame(gP, o);
    sv("rect", { x: X(c.electrode[0]), y: o.T, width: X(c.electrode[1]) - X(c.electrode[0]), height: o.B - o.T, fill: "var(--w-orange)", opacity: 0.1 }, gP);
    [[c.near, "near", "var(--w-blue)"], [c.far, "far", "var(--w-pink)"]].forEach(([z, t, col]) => {
      sv("rect", { x: X(z[0]), y: o.T, width: X(z[1]) - X(z[0]), height: o.B - o.T, fill: col, opacity: 0.18 }, gP);
      sv("text", { x: (X(z[0]) + X(z[1])) / 2, y: o.T + 12, "text-anchor": "middle", class: "stl-tk", text: t }, gP);
    });
    st.seen.filter((k) => k < st.k).forEach((k) => {
      let d = ""; P.y.forEach((y, i) => { if (y >= o.x0 && y <= o.x1) d += (d ? " L" : "M") + `${X(y).toFixed(1)} ${Y(Math.max(o.y0, Math.min(o.y1, P.dmu[k][i]))).toFixed(1)}`; });
      sv("path", { d, fill: "none", stroke: "var(--w-muted)", "stroke-width": 0.7, opacity: 0.5 }, gP);
    });
    let d = ""; P.y.forEach((y, i) => { if (y >= o.x0 && y <= o.x1) d += (d ? " L" : "M") + `${X(y).toFixed(1)} ${Y(Math.max(o.y0, Math.min(o.y1, P.dmu[st.k][i]))).toFixed(1)}`; });
    sv("path", { d, fill: "none", stroke: "var(--w-red)", "stroke-width": 2 }, gP);
    sv("text", { x: o.R, y: o.T + 26, "text-anchor": "end", class: "stl-t", text: `${P.times[st.k]} h (gray: earlier times seen)` }, gP);
  }
  function drawTrace() {
    gT.innerHTML = "";
    const o = { L: 56, R: 455, T: 12, B: 180, x0: 0, x1: 55, y0: -0.1, y1: 1.4, xt: [0, 10, 20, 30, 40, 50], yt: [0, 0.4, 0.8, 1.2], xl: "time of the cycle (h)", yl: "Δμ in the probe (cm⁻¹)", fy: (v) => v.toFixed(1) };
    const { X, Y } = frame(gT, o);
    const ks = [...st.seen].sort((a, b) => a - b);
    [[c.near, "near the separator", "var(--w-blue)"], [c.far, "near the collector", "var(--w-pink)"]].forEach(([z, t, col], j) => {
      let d = ""; ks.forEach((k) => { d += (d ? " L" : "M") + `${X(P.times[k]).toFixed(1)} ${Y(meanIn(k, z)).toFixed(1)}`; });
      if (ks.length > 1) sv("path", { d, fill: "none", stroke: col, "stroke-width": 1.6 }, gT);
      ks.forEach((k) => sv("circle", { cx: X(P.times[k]), cy: Y(meanIn(k, z)), r: 3, fill: col }, gT));
      sv("text", { x: o.R, y: o.T + 12 + 14 * j, "text-anchor": "end", class: "stl-t", style: `fill:${col}`, text: "● " + t }, gT);
    });
  }
  function drawWhole() {
    gW.innerHTML = "";
    const done = st.seen.length >= Math.ceil(0.85 * n);
    whole.classList.toggle("bat-lock", !done);
    todoW.innerHTML = done ? "Every column is one of your images: time across, depth up. Find the gradient early in the lithiation, the nearly even electrode at its end, and what stays after the delithiation."
      : `Play most of the film first (${st.seen.length} of ${n} images seen).`;
    if (!done) return;
    const o = { L: 60, R: 690, T: 12, B: 250, x0: 0, x1: 55, y0: -0.3, y1: 0.6, xt: [0, 10, 20, 30, 40, 50], yt: [-0.2, 0, 0.2, 0.4, 0.6], xl: "time of the cycle (h)", yl: "y, depth (mm)", fy: (v) => v.toFixed(1) };
    const X = (v) => o.L + (o.R - o.L) * (v - o.x0) / (o.x1 - o.x0), Y = (v) => o.B - (o.B - o.T) * (v - o.y0) / (o.y1 - o.y0);
    const dt = n > 1 ? (P.times[n - 1] - P.times[0]) / (n - 1) : 1;
    const dy = P.y[1] - P.y[0];
    const cp = sv("clipPath", { id: "batWclip" }, gW);
    sv("rect", { x: o.L, y: o.T, width: o.R - o.L, height: o.B - o.T }, cp);
    const gI = sv("g", { "clip-path": "url(#batWclip)" }, gW);
    for (let k = 0; k < n; k++) P.y.forEach((y, i) => {
      if (y < o.y0 - dy || y > o.y1 + dy) return;
      sv("rect", { x: X(P.times[k] - dt / 2), y: Y(y + dy / 2), width: X(dt) - X(0) + 0.5, height: Y(0) - Y(dy) + 0.5, fill: `rgb(${vir(P.dmu[k][i] / VMAX).join(",")})` }, gI);
    });
    frame(gW, o);
    [0, 0.4].forEach((v) => sv("line", { x1: o.L, x2: o.R, y1: Y(v), y2: Y(v), stroke: "#fff", "stroke-width": 1 }, gW));
    sv("line", { x1: X(c.t_lith), x2: X(c.t_lith), y1: o.T, y2: o.B, stroke: "#fff", "stroke-dasharray": "4 3" }, gW);
    sv("text", { x: X(c.t_lith) + 4, y: o.T + 12, class: "stl-tk", style: "fill:#fff", text: "the current reverses" }, gW);
    for (let i = 0; i <= 40; i++) sv("rect", { x: 712, y: o.B - (i + 1) * (o.B - o.T) / 41, width: 14, height: (o.B - o.T) / 41 + 0.5, fill: `rgb(${vir(i / 40).join(",")})` }, gW);
    sv("text", { x: 730, y: o.B, class: "stl-tk", text: "0" }, gW);
    sv("text", { x: 730, y: o.T + 8, class: "stl-tk", text: VMAX.toFixed(1) }, gW);
    sv("text", { x: 750, y: (o.T + o.B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 750 ${(o.T + o.B) / 2})`, text: "Δμ (cm⁻¹)" }, gW);
  }
  function draw() {
    drawA();
    const okRef = st.ref === "pristine" && st.tried.length >= 2;
    gB.forEach(([k, b]) => { b.classList.toggle("on", st.guess === k); b.disabled = !okRef || !!st.guess; });
    pG.classList.toggle("bat-lock", !okRef);
    todoG.innerHTML = st.guess ? "Now play the film below, and check your guess." : "Before you play the film: <b>where will the lithium enter the electrode first?</b>";
    if (st.guess) {
      const k5 = P.times.findIndex((t) => t >= 5), seenEarly = st.seen.some((k) => P.times[k] >= 4 && P.times[k] <= 12);
      if (seenEarly && k5 >= 0) {
        const nr = meanIn(k5, c.near), fr = meanIn(k5, c.far);
        fbG.className = "stl-fb " + (st.guess === "near" ? "ok" : "no");
        fbG.innerHTML = (st.guess === "near" ? "Your guess was right: " : "Look again: ") + `at ${P.times[k5]} h, near the separator Δμ = ${nr.toFixed(2)}, near the collector ${fr.toFixed(2)} cm⁻¹. The ions arrive through the separator and fill the near side first.`;
      } else fbG.textContent = "";
    }
    film.classList.toggle("bat-lock", !st.guess);
    todoF.innerHTML = !st.guess ? "Choose the reference and make your guess first." : "<b>Move the time</b> (or press play): the image, the cycler and the profile follow. The two probes pile up on the plot below the profile.";
    tV.textContent = `${P.times[st.k]} h`;
    drawMap(); drawCycler(); drawProfile(); drawTrace();
    const nr = meanIn(st.k, c.near), fr = meanIn(st.k, c.far), el_ = meanIn(st.k, [0.03, 0.37]);
    rd.innerHTML = `At <b>${P.times[st.k]} h</b>: Δμ near the separator <b>${nr.toFixed(3)}</b>, near the collector <b>${fr.toFixed(3)}</b>, mean of the electrode <b>${el_.toFixed(3)}</b> cm⁻¹ (noise of a row: ${P.noise[st.k].toFixed(3)} cm⁻¹).`;
    drawWhole();
  }
  bO.onclick = () => { st.ref = "open"; if (!st.tried.includes("open")) st.tried.push("open"); save(); draw(); };
  bP.onclick = () => { st.ref = "pristine"; if (!st.tried.includes("pristine")) st.tried.push("pristine"); save(); draw(); };
  const go = (k) => { st.k = k; if (!st.seen.includes(k)) st.seen.push(k); tS.value = String(k); draw(); };
  tS.oninput = () => go(+tS.value);
  tS.onchange = save;
  let timer = null;
  play.onclick = () => {
    if (timer) { clearInterval(timer); timer = null; play.textContent = "▶ play"; save(); return; }
    play.textContent = "❚❚ pause";
    if (st.k >= n - 1) go(0);
    timer = setInterval(() => { if (st.k >= n - 1) { clearInterval(timer); timer = null; play.textContent = "▶ play"; save(); return; } go(st.k + 1); }, 450);
  };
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
