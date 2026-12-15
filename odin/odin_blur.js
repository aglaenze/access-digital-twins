// Objection 1 of the referee, the blur (kit.blur_bench, module "How much water, and how sure?" of the meteorite,
// part 2). Her request of 2026-12-15: the old bench was only obvious moves (type b again, drag to a target), nothing
// to think about; recall what earlier modules found instead of asking it again; a bench for a Master student, where
// every interaction makes the student predict, then see. Five tabs, each with something to do:
//   1. what your card reads: the voxels of the grain against the distance to its center; why is the card lower than
//      the central voxels?
//   2. fit your grain: a ball of diameter d and Σ, blurred by your b, against all the voxels; the χ² map;
//   3. and if your b were off? the same fit with other b: Σ moves a lot, χ² hardly (a small rich grain and a larger
//      poorer one look alike once blurred): the edge of module 4 decides;
//   4. what the blur cannot change: blur the voxels more on purpose; the center falls, the sum of the excess
//      ∫(Σ − Σ_matrix) dV over a ball large enough stays; the radius of that sum is a compromise; then the amount of
//      water is sure, its concentration goes as 1/d³;
//   5. like with like: Naver et al. measured at 1.8 Å; predict how the ratio grain / matrix changes in ODIN's beam.
// The numbers were checked on her tomography (kit.grain_voxels). Saved in the model "state".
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
function erf(x) {                                  // Abramowitz-Stegun 7.1.26
  const s = Math.sign(x); x = Math.abs(x);
  const t = 1 / (1 + 0.3275911 * x);
  return s * (1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x));
}
// a ball of diameter d (mm), excess 1, blurred by a 3D gaussian of FWHM b (mm), at the distance r (as kit.ball_blurred)
function ball(r, d, b) {
  const s = b / 2.3548, R = d / 2, q = Math.SQRT2 * s; r = Math.max(r, 1e-6);
  return 0.5 * (erf((R - r) / q) + erf((R + r) / q)) - s / r / Math.sqrt(2 * Math.PI) * (Math.exp(-((r - R) ** 2) / (2 * s * s)) - Math.exp(-((r + R) ** 2) / (2 * s * s)));
}
function steadyTabs(root, n, show, keep) {        // (as odin_edge.js: one height for all the tabs)
  let w0 = 0;
  const fit = () => {
    const w = root.clientWidth;
    if (!w || Math.abs(w - w0) < 4) return;
    w0 = w;
    const back = keep();
    root.style.boxSizing = "border-box"; root.style.minHeight = "";
    let h = 0;
    for (let i = 0; i < n; i++) { show(i); h = Math.max(h, root.offsetHeight); }
    back();
    root.style.minHeight = `${h}px`;
  };
  new ResizeObserver(fit).observe(root);
}
// the axes of a plot; returns its X and Y
function axes(g, o) {
  const { L, R, T, B } = o;
  const X = (x) => L + (R - L) * (x - o.x0) / (o.x1 - o.x0), Y = (v) => B - (B - T) * (v - o.y0) / (o.y1 - o.y0);
  for (const v of o.yt) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, g); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: o.yf ? o.yf(v) : v.toFixed(1) }, g); }
  for (const x of o.xt) sv("text", { x: X(x), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: o.xf ? o.xf(x) : x.toFixed(2) }, g);
  sv("line", { x1: L, x2: R, y1: B, y2: B, stroke: "var(--w-muted)" }, g);
  sv("text", { x: (L + R) / 2, y: B + 36, "text-anchor": "middle", class: "cr-ax", text: o.xl }, g);
  sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: o.yl }, g);
  return { X, Y };
}
const ticks = (a, b, s) => { const out = []; for (let v = Math.ceil(a / s - 1e-9) * s; v <= b + 1e-9; v += s) out.push(+v.toFixed(6)); return out; };

// "module N" with the numbers of the page (her remark of 2026-12-15: a page without the first modules numbers them
// again; Python sends ctx.mods = {N: [its number in the page or "", its title]}, kit.mod_refs)
const modRef = (c, n) => { const m = (c.mods || {})[n]; return !m ? `module ${n}` : m[0] ? `module ${m[0]}` : "an earlier step"; };
const modT = (c, n) => { const m = (c.mods || {})[n]; return m ? `${modRef(c, n)}, <i>${m[1]}</i>` : `module ${n}`; };

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({}, model.get("state") || {});
  const save = () => { model.set("state", { ...st }); model.save_changes(); };
  root.classList.add("bp", "eb", "bb");
  el("div", { class: "bp-h", text: "Objection 1 · is your number too low because of the blur?" }, root);
  if (!c.pts) {
    el("div", { class: "st-note", html: "<i>Your tomography (" + modRef(c, 3) + ") and a card (part 1) are needed: the bench reads the voxels around your grain.</i>" }, root);
    return;
  }
  const bg = c.bg, sd = c.sd, b0 = c.b / 1000;
  const P = c.pts, rr = P.map((p) => p[0]), yy = P.map((p) => p[1] - bg);
  const C2 = yy.reduce((a, v) => a + v * v, 0);
  const DS = []; for (let d = 0.05; d <= 0.2501; d += 0.005) DS.push(+d.toFixed(3));
  // for each d, the sums that give χ² for any Σ at once (ΔΣ enters linearly): χ²(a) = (C − 2aB + a²A) / sd²
  const fitCache = {};
  function fitTable(b) {
    const key = b.toFixed(4);
    if (fitCache[key]) return fitCache[key];
    const rows = DS.map((d) => { let A = 0, Bs = 0; for (let i = 0; i < rr.length; i++) { const f = ball(rr[i], d, b); A += f * f; Bs += f * yy[i]; } return { d, A, B: Bs }; });
    let best = null;
    for (const r of rows) { const a = r.B / r.A, chi = (C2 - r.B * r.B / r.A) / (sd * sd); if (!best || chi < best.chi) best = { d: r.d, s: bg + a, chi }; }
    return (fitCache[key] = { rows, best });
  }
  const chiOf = (tb, d, s) => { const r = tb.rows.reduce((p, q) => (Math.abs(q.d - d) < Math.abs(p.d - d) ? q : p)); const a = s - bg; return (C2 - 2 * a * r.B + a * a * r.A) / (sd * sd); };
  const S0 = 1.0, S1 = 5.0;
  // the χ² map of (d, Σ) for one b, compared with chiRef: dark blue where it fits, red where it does not
  function drawMap(svg, tb, chiRef) {
    svg.innerHTML = "";
    const L = 44, R = 278, T = 8, B = 164;
    const X = (x) => L + (R - L) * (x - 0.05) / 0.2, Y = (v) => B - (B - T) * (v - S0) / (S1 - S0);
    const nx = tb.rows.length, ny = 40;
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
      const s_ = S0 + (j + 0.5) * (S1 - S0) / ny, r = tb.rows[i], a = s_ - bg;
      const dchi = (C2 - 2 * a * r.B + a * a * r.A) / (sd * sd) - chiRef;
      const u = Math.min(1, Math.log10(1 + Math.max(0, dchi)) / 3.2);
      sv("rect", { x: X(r.d) - (R - L) / nx / 2, y: Y(S0 + (j + 1) * (S1 - S0) / ny), width: (R - L) / nx + 0.4, height: (B - T) / ny + 0.4, fill: `hsl(${(205 - 190 * u).toFixed(0)}, 70%, ${(26 + 46 * u).toFixed(0)}%)` }, svg);
    }
    for (const v of [1, 2, 3, 4, 5]) sv("text", { x: L - 5, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v }, svg);
    for (const x of [0.05, 0.1, 0.15, 0.2, 0.25]) sv("text", { x: X(x), y: B + 14, "text-anchor": "middle", class: "cr-tk", text: x.toFixed(2) }, svg);
    sv("text", { x: (L + R) / 2, y: 194, "text-anchor": "middle", class: "cr-ax", text: "d (mm)" }, svg);
    sv("text", { x: 10, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 10 ${(T + B) / 2})`, text: "Σ (cm⁻¹)" }, svg);
    svg._g = { L, R, T, B, X, Y };
    return svg._g;
  }

  // ---------------------------------------------------------------- the tabs
  const heads = el("div", { class: "eb-strip eb-tabs", role: "tablist" }, root);
  const body = el("div", { class: "eb-body" }, root);
  const titles = [
    "What your <b>card</b> reads",
    "<b>Fit</b> your grain",
    "And if your <b>b</b> were off?",
    "What the blur <b>cannot change</b>",
    "<b>Like with like</b>: Naver et al.",
  ];
  const tabs = [], panes = [];
  titles.forEach((t, k) => {
    const s = el("button", { class: "eb-step eb-tab", role: "tab", type: "button" }, heads);
    el("span", { class: "eb-n", text: String(k + 1) }, s);
    el("span", { class: "eb-t", html: t }, s);
    s.onclick = () => show(k);
    tabs.push(s);
    panes.push(el("div", { class: "eb-pane" }, body));
  });
  let cur = 0;
  function show(k) {
    cur = k;
    tabs.forEach((t, i) => { t.classList.toggle("on", i === k); t.setAttribute("aria-selected", i === k ? "true" : "false"); });
    panes.forEach((p, i) => { p.style.display = i === k ? "" : "none"; });
  }
  const finish = (k) => tabs[k].classList.add("done");
  const todo = (pane, html) => { const t = el("div", { class: "eb-todo" }, pane); el("div", { class: "eb-todo-h", text: "To do" }, t); el("div", { html }, t); return t; };
  const next = (pane, k) => { const b = el("button", { class: "bp-go eb-next", type: "button", text: `Next: step ${k + 2} →` }, pane); b.onclick = () => show(k + 1); return b; };
  // a question with options [text, right, feedback]: the feedback of the option clicked; the right one is kept
  function question(parent, head, opts, key, onRight) {
    const q = el("div", { class: "eb-q" }, parent);
    el("div", { class: "eb-q-h", html: head }, q);
    const fb = el("div", { class: "eb-fb" }, parent);
    const answer = (i) => {
      const [, right, why] = opts[i];
      fb.className = "eb-fb " + (right ? "ok" : "no");
      fb.innerHTML = (right ? "✓ " : "") + why;
      if (right) { if (st[key] == null) { st[key] = i; save(); } if (onRight) onRight(); }
    };
    opts.forEach(([t], i) => { const b = el("button", { class: "bp-seg", type: "button", html: t }, q); b.onclick = () => answer(i); });
    if (st[key] != null) answer(st[key]);
    return q;
  }
  const recall = (pane, html) => el("div", { class: "su-why", html: "<b>Recall.</b> " + html }, pane);

  // the voxels against r (tabs 1 and 2)
  function scatter(g) {
    const yMax = Math.max(3.5, ...c.prof[0]) + 0.5;
    const A = axes(g, { L: 56, R: 505, T: 14, B: 236, x0: 0, x1: 0.25, y0: -0.5, y1: yMax, xt: ticks(0, 0.25, 0.05), yt: ticks(0, yMax, 1), xl: "distance to the center of the grain (mm)", yl: "Σ of a voxel (cm⁻¹)" });
    sv("line", { x1: A.X(0), x2: A.X(0.25), y1: A.Y(0), y2: A.Y(0), stroke: "var(--w-muted)", "stroke-width": 1.2 }, g);
    const dots = sv("g", { fill: "var(--w-blue)", opacity: 0.3 }, g);
    for (const p of P) sv("circle", { cx: A.X(p[0]).toFixed(1), cy: A.Y(p[1]).toFixed(1), r: 1.6 }, dots);
    sv("line", { x1: A.X(0), x2: A.X(0.25), y1: A.Y(bg), y2: A.Y(bg), stroke: "var(--w-matrix-l)", "stroke-dasharray": "5 4" }, g);
    sv("text", { x: A.X(0.248), y: A.Y(bg) - 6, "text-anchor": "end", class: "bb-l", fill: "var(--w-matrix)", text: `the matrix around, ${bg.toFixed(2)}` }, g);
    c.shells.forEach((x, i) => { if (x <= 0.25) sv("circle", { cx: A.X(x), cy: A.Y(c.prof[0][i]), r: 3.4, fill: "var(--w-text)", stroke: "var(--w-card)", "stroke-width": 1 }, g); });
    return A;
  }

  // ======================================================================== 1. what your card reads
  {
    const p = panes[0];
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    const g = sv("svg", { viewBox: "0 0 520 290", class: "cr-svg" }, left);
    const A = scatter(g);
    sv("rect", { x: A.X(0), y: 14, width: A.X(0.06) - A.X(0), height: 222, fill: "rgba(242,194,48,.16)" }, g);
    sv("text", { x: A.X(0.03), y: 30, "text-anchor": "middle", class: "bb-l", fill: "var(--w-hl)", text: "your ball" }, g);
    sv("line", { x1: A.X(0), x2: A.X(0.06), y1: A.Y(c.card), y2: A.Y(c.card), stroke: "var(--w-hl)", "stroke-width": 3 }, g);
    sv("text", { x: A.X(0.065), y: A.Y(c.card) + 4, class: "bb-l", fill: "var(--w-hl)", text: `your card ${c.card.toFixed(2)}` }, g);
    el("div", { class: "eb-cap", html: "Each blue dot is one voxel within 0.25 mm of your grain, placed by its distance to the center: in its slice, above, below, all at once. Black dots: the mean of the voxels at each distance." }, left);
    recall(right, `your card is <i>Measure Σ</i> (${modRef(c, 3)}): the mean of the voxels in a ball of <b>0.06 mm</b> around your click. Your blur, measured on the face of the piece (${modRef(c, 4)}): <b>b = ${c.b.toFixed(0)} µm</b>.`);
    todo(right, "Compare your card with the voxels at the very center, then answer.");
    question(right, `The voxels at the center read about <b>${c.prof[0][0].toFixed(1)}</b>, your card <b>${c.card.toFixed(2)}</b>. Why is the card lower?`, [
      ["Inside the ball, the voxels toward the rim are already pulled down by the blur: the card averages them with the center.", true,
        `The black dots fall from ${c.prof[0][0].toFixed(1)} at the center to ${c.prof[0][3].toFixed(1)} at 0.05 mm, inside your ball. One number from a ball mixes the grain with its blurred rim, and depends on the size of the ball. To find the true Σ, use <b>all</b> the voxels and a model of the blur: step 2.`],
      ["The voxels of the center are high by chance: the noise.", false,
        `One voxel scatters by ± ${sd.toFixed(2)} cm⁻¹, but dozens of voxels sit near the center and their mean (black dots) is ${c.prof[0][0].toFixed(1)}: not chance. Look how the black dots fall inside the yellow band.`],
      ["The card was taken in another slice than the grain.", false,
        "The dots are counted from the center of your grain, in its slice and the slices around; the ball too. Look at how Σ changes inside the yellow band."],
    ], "q1", () => finish(0));
    next(right, 0);
  }

  // ======================================================================== 2. fit your grain
  const tb0 = fitTable(b0);
  let fd = st.fit ? st.fit.d : 0.10, fs = st.fit ? st.fit.s : Math.round(10 * c.card) / 10;
  {
    const p = panes[1];
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    const g = sv("svg", { viewBox: "0 0 520 290", class: "cr-svg" }, left);
    const A = scatter(g);
    el("div", { class: "eb-cap", html: `The <span style="color:var(--w-hl)">yellow</span> curve: a ball of diameter <b>d</b> and <b>Σ</b>, blurred by your b = ${c.b.toFixed(0)} µm: what your tomography would show of it.` }, left);
    todo(right, "Move <b>d</b> and <b>Σ</b> until the curve runs through the voxels, through the black dots at every distance. Or click on the map.");
    const mk = (lab, min, max, stepv, val) => {
      const r = el("div", { class: "eb-drow" }, right);
      el("span", { class: "eb-gt", html: lab }, r);
      const i = el("input", { type: "range", min, max, step: stepv, value: val, class: "eb-range" }, r);
      const v = el("span", { class: "eb-dval" }, r);
      return { i, v };
    };
    const sD = mk("d", 0.05, 0.25, 0.005, fd), sS = mk("Σ", S0, S1, 0.01, fs);
    const map = sv("svg", { viewBox: "0 0 300 200", class: "cr-svg eb-click" }, right);
    el("div", { class: "eb-cap", html: "The map: how badly each (d, Σ) fits, χ² above the best (green to dark blue: good; red: bad). The cross is your curve." }, right);
    const out = el("div", { class: "eb-fb" }, right);
    let fitDone = !!st.fit;
    function draw() {
      sD.v.textContent = `${fd.toFixed(3)} mm`; sS.v.textContent = `${fs.toFixed(2)} cm⁻¹`;
      g.querySelectorAll(".bb-fit").forEach((n) => n.remove());
      let d = ""; for (let i = 0; i <= 100; i++) { const r = 0.25 * i / 100; d += (i ? "L" : "M") + A.X(r).toFixed(1) + " " + A.Y(bg + (fs - bg) * ball(r, fd, b0)).toFixed(1); }
      sv("path", { d, fill: "none", stroke: "var(--w-hl)", "stroke-width": 3, class: "bb-fit" }, g);
      const G = drawMap(map, tb0, tb0.best.chi);
      sv("line", { x1: G.X(fd) - 7, x2: G.X(fd) + 7, y1: G.Y(fs), y2: G.Y(fs), stroke: "#fff", "stroke-width": 2.5 }, map);
      sv("line", { x1: G.X(fd), x2: G.X(fd), y1: G.Y(fs) - 7, y2: G.Y(fs) + 7, stroke: "#fff", "stroke-width": 2.5 }, map);
      const dchi = chiOf(tb0, fd, fs) - tb0.best.chi;
      const ok = dchi < 2.3;
      out.className = "eb-fb " + (ok ? "ok" : "no");
      out.innerHTML = `χ² above the best fit: <b>${dchi < 1e4 ? dchi.toFixed(1) : "≫ 1000"}</b>. ` + (ok
        ? `✓ Within one σ (Δχ² < 2.3 for two parameters). Your grain: <b>d ≈ ${fd.toFixed(3)} mm</b>, <b>Σ ≈ ${fs.toFixed(2)} cm⁻¹</b>, from all ${P.length} voxels at once, not one ball.`
        : `Within one σ of the best means Δχ² < 2.3 (two parameters).`);
      if (ok) { st.fit = { d: fd, s: fs }; save(); if (!fitDone) { fitDone = true; finish(1); } }
    }
    sD.i.oninput = () => { fd = +sD.i.value; draw(); };
    sS.i.oninput = () => { fs = +sS.i.value; draw(); };
    map.addEventListener("pointerdown", (ev) => {
      const r = map.getBoundingClientRect(), G = map._g;
      const x = (ev.clientX - r.left) * 300 / r.width, y = (ev.clientY - r.top) * 200 / r.height;
      if (x < G.L || x > G.R || y < G.T || y > G.B) return;
      fd = Math.round((0.05 + 0.2 * (x - G.L) / (G.R - G.L)) / 0.005) * 0.005;
      fs = Math.round(100 * (S0 + (S1 - S0) * (G.B - y) / (G.B - G.T))) / 100;
      sD.i.value = fd; sS.i.value = fs; draw();
    });
    draw();
    if (st.fit) finish(1);
    next(right, 1);
  }

  // ======================================================================== 3. and if your b were off?
  {
    const p = panes[2];
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    const bs = [-20, -10, 0, 10, 20].map((x) => c.b + x).filter((x) => x >= 30);
    st.bseen = st.bseen || [];
    let bSel = c.b;
    const map = sv("svg", { viewBox: "0 0 300 200", class: "cr-svg", style: "max-width:460px" }, left);
    const tbl = el("div", { class: "eb-cap" }, left);
    recall(right, `the blur measured on the face of the piece is <b>${c.b.toFixed(0)} µm</b>, from a fit with its own error bar: another face, another slice, and it would come out a little different.`);
    todo(right, "Redo the fit with other values of b: click each one. Watch the best Σ, and how well each fits.");
    const row = el("div", { class: "eb-drow", style: "flex-wrap:wrap" }, right);
    const btns = bs.map((b) => { const x = el("button", { class: "bp-seg", type: "button", text: `${b.toFixed(0)} µm` + (b === c.b ? " (yours)" : "") }, row); x.onclick = () => { bSel = b; if (!st.bseen.includes(b)) { st.bseen.push(b); save(); } draw(); }; return x; });
    const qbox = el("div", { class: "eb-side" }, right);
    let asked = false;
    function ask() {
      if (asked) return;
      asked = true;
      const lo = fitTable(Math.min(...bs) / 1000).best, hi = fitTable(Math.max(...bs) / 1000).best;
      question(qbox, `From b = ${Math.min(...bs)} to ${Math.max(...bs)} µm the best Σ goes from <b>${lo.s.toFixed(2)}</b> to <b>${hi.s.toFixed(2)}</b>, while χ² changes by only a few units for ${P.length} voxels. So what decides the Σ of your grain?`, [
        [`The blur measured on its own, on a sharp edge (${modRef(c, 4)}): the voxels of the grain alone can hardly tell b.`, true,
          "Once blurred, a small rich grain and a larger poorer one look almost alike: the fit slides along a valley of (d, Σ). Only an independent measure of b, on a feature whose shape is known (a sharp face), pins it. The error bar of b becomes part of the error bar of Σ: tell the referee."],
        ["Counting longer: with less noise the voxels would choose b by themselves.", false,
          "Less noise narrows the valley a little, but does not remove it: a small rich grain and a larger poorer one stay alike once blurred. The ambiguity is in the physics of the blur, not in the noise."],
        ["The smallest χ²: the b that fits the voxels best.", false,
          "The voxels lean a little toward one b, but weakly: a few units of χ² for thousands of voxels, and a model ball that is not the true shape of the grain shifts it as much. An edge measures b far better."],
      ], "q3", () => finish(2));
    }
    function draw() {
      btns.forEach((x, i) => x.classList.toggle("on", bs[i] === bSel));
      const ref = tb0.best.chi;
      const G = drawMap(map, fitTable(bSel / 1000), ref);
      for (const b of bs) {
        if (!(st.bseen.includes(b) || b === c.b)) continue;
        const bt = fitTable(b / 1000).best;
        sv("circle", { cx: G.X(bt.d), cy: G.Y(bt.s), r: b === bSel ? 6 : 4, fill: b === bSel ? "var(--w-hl)" : "none", stroke: "var(--w-hl)", "stroke-width": 2 }, map);
        sv("text", { x: G.X(bt.d) + 9, y: G.Y(bt.s) + 4, class: "cr-tk", fill: "#fff", text: `${b.toFixed(0)} µm` }, map);
      }
      const rows = bs.filter((b) => st.bseen.includes(b) || b === c.b).map((b) => { const bt = fitTable(b / 1000).best, dc = bt.chi - ref; return `<tr${b === bSel ? " style='font-weight:700'" : ""}><td>b = ${b.toFixed(0)} µm</td><td>d = ${bt.d.toFixed(3)} mm</td><td>Σ = ${bt.s.toFixed(2)} cm⁻¹</td><td>χ² ${dc >= 0 ? "+" : "−"}${Math.abs(dc).toFixed(1)}</td></tr>`; });
      tbl.innerHTML = `<table class="su-t">${rows.join("")}</table>The circles: the best (d, Σ) for each b; χ² compared with the best fit for your b, over ${P.length} voxels. The map is the one of the b in bold.`;
      if (st.bseen.filter((b) => b !== c.b).length >= 2) ask();
    }
    if (st.q3 != null) st.bseen = Array.from(new Set(st.bseen.concat(bs)));
    draw();
    next(right, 2);
  }

  // ======================================================================== 4. what the blur cannot change
  {
    const p = panes[3];
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    const gP = sv("svg", { viewBox: "0 0 520 250", class: "cr-svg" }, left);
    const gS = sv("svg", { viewBox: "0 0 520 270", class: "cr-svg bb-drag" }, left);
    el("div", { class: "eb-cap", html: "Top: the mean Σ at each distance from the center. Bottom: the sum of the excess of Σ over the matrix, ∫(Σ − Σ<sub>matrix</sub>) dV, over a ball of radius r around the grain; the shaded band is ± its noise. Dashed: without the blur added." }, left);
    const EX = Object.keys(c.sums).map(Number).sort((a, b) => a - b);
    let ex = st.eb || 0, rs = st.rs != null ? st.rs : null, dragS = false;
    todo(right, "First predict. Then blur the voxels more, on purpose, and choose where to read the sum.");
    const pre = el("div", { class: "eb-side" }, right);
    const ctl = el("div", { class: "eb-side", style: "display:none" }, right);
    const row = el("div", { class: "eb-drow", style: "flex-wrap:wrap" }, ctl);
    el("span", { class: "eb-gt", text: "blur added" }, row);
    const exB = EX.map((e) => { const x = el("button", { class: "bp-seg", type: "button", text: `+${e} µm` }, row); x.onclick = () => { ex = e; st.eb = e; save(); draw(); }; return x; });
    const fb = el("div", { class: "eb-fb" }, ctl);
    const amount = el("div", { class: "eb-side", style: "display:none" }, right);
    const noise = (r) => sd * Math.sqrt(4 / 3 * Math.PI * (r / c.pixel) ** 3) * c.pixel ** 3;
    function draw() {
      exB.forEach((x, i) => x.classList.toggle("on", EX[i] === ex));
      gP.innerHTML = "";
      const yM = Math.max(3, ...c.prof[0]) + 0.3;
      const A = axes(gP, { L: 56, R: 505, T: 12, B: 200, x0: 0, x1: 0.3, y0: 0, y1: yM, xt: ticks(0, 0.3, 0.05), yt: ticks(0, yM, 1), xl: "distance to the center (mm)", yl: "mean Σ (cm⁻¹)" });
      const line = (vals, col, w, dash) => sv("path", { d: c.shells.map((x, i) => `${i ? "L" : "M"}${A.X(x).toFixed(1)} ${A.Y(vals[i]).toFixed(1)}`).join(""), fill: "none", stroke: col, "stroke-width": w, "stroke-dasharray": dash || "" }, gP);
      if (ex) line(c.prof[0], "var(--w-muted)", 1.6, "4 3");
      line(c.prof[ex], "var(--w-blue)", 2.6);
      sv("text", { x: A.X(0.012), y: A.Y(c.prof[ex][0]) - 8, class: "bb-l", fill: "var(--w-blue2)", text: `center ${c.prof[ex][0].toFixed(2)}` + (ex ? ` (was ${c.prof[0][0].toFixed(2)})` : "") }, gP);
      gS.innerHTML = "";
      const sMax = Math.max(...c.sums[EX[EX.length - 1]], ...c.sums[0]) * 1.15 * 1000;
      const B = axes(gS, { L: 66, R: 505, T: 12, B: 220, x0: 0, x1: 0.3, y0: 0, y1: sMax, xt: ticks(0, 0.3, 0.05), yt: ticks(0, sMax, 1), yf: (v) => v.toFixed(0), xl: "radius r of the sum (mm)", yl: "excess summed (10⁻³ mm³·cm⁻¹)" });
      let up = "", dn = "";
      c.rgrid.forEach((r, i) => { up += (i ? "L" : "M") + B.X(r).toFixed(1) + " " + B.Y(1000 * (c.sums[ex][i] + noise(r))).toFixed(1); });
      for (let i = c.rgrid.length - 1; i >= 0; i--) dn += "L" + B.X(c.rgrid[i]).toFixed(1) + " " + B.Y(1000 * (c.sums[ex][i] - noise(c.rgrid[i]))).toFixed(1);
      sv("path", { d: up + dn + "Z", fill: "rgba(42,159,214,.18)" }, gS);
      const sl = (vals, col, w, dash) => sv("path", { d: c.rgrid.map((r, i) => `${i ? "L" : "M"}${B.X(r).toFixed(1)} ${B.Y(1000 * vals[i]).toFixed(1)}`).join(""), fill: "none", stroke: col, "stroke-width": w, "stroke-dasharray": dash || "" }, gS);
      if (ex) sl(c.sums[0], "var(--w-muted)", 1.6, "4 3");
      sl(c.sums[ex], "var(--w-blue)", 2.6);
      if (st.q4 == null) { fb.innerHTML = ""; return; }
      if (rs == null) {
        sv("text", { x: B.X(0.15), y: 30, "text-anchor": "middle", class: "bb-l", fill: "var(--w-hl)", text: "click or drag here: where would you read the sum?" }, gS);
        fb.className = "eb-fb"; fb.innerHTML = "Choose the radius r of the sum: click on the lower plot.";
        return;
      }
      const i = c.rgrid.findIndex((r) => r >= rs - 1e-9), S = c.sums[ex][i], n = noise(rs);
      sv("line", { x1: B.X(rs), x2: B.X(rs), y1: 12, y2: 220, stroke: "var(--w-hl)", "stroke-width": 2 }, gS);
      sv("circle", { cx: B.X(rs), cy: B.Y(1000 * S), r: 6, fill: "var(--w-hl)", stroke: "var(--w-on-acc)", "stroke-width": 1.5 }, gS);
      const msg = rs < 0.12 ? ["no", `Still climbing at r = ${rs.toFixed(2)} mm: part of the excess, spread by the blur, lies outside the ball.`]
        : rs > 0.22 ? ["no", `Climbing again at r = ${rs.toFixed(2)} mm: the ball now takes in the clast around the grain and other grains, and its noise (± ${(1000 * n).toFixed(2)}) grows as r<sup>3/2</sup>.`]
          : ["ok", `✓ On the flat part: the whole blurred grain, not yet its neighbors. S = <b>${(1000 * S).toFixed(2)} × 10⁻³</b> mm³·cm⁻¹ ± ${(1000 * n).toFixed(2)}.` + (ex ? ` With +${ex} µm of blur, the center fell from ${c.prof[0][0].toFixed(2)} to ${c.prof[ex][0].toFixed(2)}; the sum did not.` : " Now add blur: does it move?")];
      fb.className = "eb-fb " + msg[0]; fb.innerHTML = msg[1];
      if (msg[0] === "ok") {
        st.rs = rs; st.S = c.sums[0][i]; save();
        if (ex >= 60) { finish(3); amount.style.display = ""; drawAmount(); }
      }
    }
    question(pre, "If your tomography were blurred <b>twice as much</b>, the sum ∫(Σ − Σ<sub>matrix</sub>) dV over a ball of 0.2 mm around the grain would…", [
      ["stay about the same", true, "Blurring moves the excess of Σ around; it neither creates nor removes it, so the sum over a ball that holds the blurred grain stays. See it: add blur below."],
      ["fall, as the center of the grain falls", false, "The center falls, yes: but where does its excess go? Watch both curves as you add blur."],
      ["rise, as the grain looks larger", false, "It looks larger, but paler. Watch both curves as you add blur."],
    ], "q4", () => { ctl.style.display = ""; draw(); });
    const toS = (ev) => { const r = gS.getBoundingClientRect(), x = (ev.clientX - r.left) * 520 / r.width; return Math.max(0.02, Math.min(0.3, Math.round(100 * 0.3 * (x - 66) / (505 - 66)) / 100)); };
    gS.addEventListener("pointerdown", (ev) => { if (st.q4 == null) return; dragS = true; gS.setPointerCapture(ev.pointerId); rs = toS(ev); draw(); });
    gS.addEventListener("pointermove", (ev) => { if (dragS) { rs = toS(ev); draw(); } });
    gS.addEventListener("pointerup", () => { dragS = false; });

    // the amount is sure, the concentration is not
    el("div", { class: "eb-todo-h", text: "The amount, and the concentration" }, amount);
    el("div", { class: "eb-cap", html: "S counts the excess of the whole grain, whatever its size. Its Σ needs its volume, πd³/6, and d is what the blur hides (step 3). Move d." }, amount);
    const ar = el("div", { class: "eb-drow" }, amount);
    el("span", { class: "eb-gt", text: "d" }, ar);
    const dI = el("input", { type: "range", min: 0.10, max: 0.20, step: 0.005, value: st.fit ? st.fit.d : 0.15, class: "eb-range" }, ar);
    const dV = el("span", { class: "eb-dval" }, ar);
    const aOut = el("div", { class: "wm-eq" }, amount);
    const q5 = el("div", { class: "eb-side" }, amount);
    let q5made = false;
    function drawAmount() {
      const S = st.S, d = +dI.value, Vg = Math.PI / 6 * d ** 3;
      dV.textContent = `${d.toFixed(3)} mm`;
      const sig = bg + S / Vg, w = 100 * (sig - c.sigma_clast) / c.sigma_water / 3;
      const Vw = (S - (c.sigma_clast - bg) * Vg) / c.sigma_water;           // mm³ of water: 1 mg per mm³
      aOut.innerHTML = `Σ<sub>grain</sub> = Σ<sub>matrix</sub> + S / (πd³/6) = ${bg.toFixed(2)} + ${(1000 * S).toFixed(2)} / ${(1000 * Vg).toFixed(2)} = <b>${sig.toFixed(2)}</b> cm⁻¹ → water <b>${w.toFixed(1)} %</b> by mass<br>` +
        `water in the grain = (S − (Σ<sub>clast</sub> − Σ<sub>matrix</sub>) πd³/6) / Σ<sub>water</sub> = <b>${(1000 * Vw).toFixed(2)} µg</b>` +
        (st.fit ? `<br><span style="font-family:var(--w-font)">Your fit (step 2) gave Σ = ${st.fit.s.toFixed(2)} for d = ${st.fit.d.toFixed(3)} mm; the sum gives ${(bg + S / (Math.PI / 6 * st.fit.d ** 3)).toFixed(2)} for the same d. Two honest methods (a ball shape assumed, or the neighbors in the sum): their difference belongs in the error bar.</span>` : "");
      if (!q5made) {
        q5made = true;
        question(q5, "A grain 10 % larger than you think: what happens to its concentration of water, and to its amount? (Move d by 0.015 mm.)", [
          ["The concentration falls by about a quarter, the amount hardly moves.", true,
            "Σ − Σ<sub>matrix</sub> = S / (πd³/6): 10 % on d is 1.1³ ≈ 1.33 times the volume for the same excess. The amount of water is measured well; its concentration only as well as the size of the grain. Q2 takes the Σ of your fit (step 2); its error bar comes from b (step 3), not from the noise alone."],
          ["Both fall by about 10 %.", false, "Watch the amount (µg) while you move d: it hardly moves. And the volume goes as d³, not d."],
          ["Neither: S fixes everything.", false, "S fixes the amount. A concentration divides it by the volume πd³/6: move d and watch Σ."],
        ], "q5", () => {});
      }
    }
    dI.oninput = drawAmount;
    if (st.q4 != null) ctl.style.display = "";
    draw();
    next(right, 3);
  }

  // ======================================================================== 5. like with like
  {
    const p = panes[4];
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    const svR = sv("svg", { viewBox: "0 0 520 250", class: "cr-svg" }, left);
    const cap = el("div", { class: "eb-cap" }, left);
    recall(right, `Naver <i>et al.</i> measured this kind of grain at ICON, without blur: <b>1.9</b> against <b>0.45</b> cm⁻¹ for the matrix, a ratio of <b>${c.ratio_18.toFixed(2)}</b>, with neutrons of 25 meV, that is <b>λ = 1.8 Å</b>. ODIN's camera takes the whole pulse, mean wavelength ${c.lam_mean.toFixed(1)} Å. Your color test (${c.module_color}): Σ of hydrogen grows with λ faster than that of a dry rock.`);
    todo(right, "Predict, then see.");
    const qb = el("div", { class: "eb-side" }, right);
    function drawR(all) {
      svR.innerHTML = "";
      const lo = Math.floor(Math.min(...c.ratio, c.ratio_18) * 2) / 2 - 0.5, hi = Math.ceil(Math.max(...c.ratio, c.ratio_odin) * 2) / 2 + 0.25;
      const A = axes(svR, { L: 56, R: 505, T: 12, B: 200, x0: 1, x1: 8, y0: lo, y1: hi, xt: [1, 2, 3, 4, 5, 6, 7, 8], xf: (x) => String(x), yt: ticks(lo, hi, 0.5), xl: "wavelength λ (Å)", yl: "Σ grain / Σ matrix" });
      const xn = A.X(1.8), yn = A.Y(c.ratio_18);
      sv("polygon", { points: `${xn},${yn - 8} ${xn + 8},${yn} ${xn},${yn + 8} ${xn - 8},${yn}`, fill: "none", stroke: "var(--w-orange)", "stroke-width": 2.5 }, svR);
      sv("text", { x: xn + 10, y: yn + 18, class: "bb-l", fill: "var(--w-orange)", text: `Naver et al., 1.8 Å: ${c.ratio_18.toFixed(2)}` }, svR);
      if (!all) { cap.innerHTML = "The curve appears once you have predicted."; return; }
      sv("path", { d: c.lam.map((l, i) => `${i ? "L" : "M"}${A.X(l).toFixed(1)},${A.Y(c.ratio[i]).toFixed(1)}`).join(""), fill: "none", stroke: "var(--w-orange)", "stroke-width": 2.5 }, svR);
      sv("line", { x1: A.X(1), x2: A.X(8), y1: A.Y(c.ratio_odin), y2: A.Y(c.ratio_odin), stroke: "var(--w-blue)", "stroke-dasharray": "6 4" }, svR);
      sv("text", { x: A.X(7.95), y: A.Y(c.ratio_odin) - 6, "text-anchor": "end", class: "bb-l", fill: "var(--w-blue2)", text: `ODIN's whole pulse: ${c.ratio_odin.toFixed(2)}` }, svR);
      cap.innerHTML = "The curve: the ratio of this grain at each wavelength (NCrystal, the materials of the model). ODIN's whole pulse gives the ratio of neutrons of a few Å, not of 1.8 Å.";
    }
    question(qb, "In ODIN's whole pulse, the ratio Σ<sub>grain</sub> / Σ<sub>matrix</sub> of the same grain, without blur, is…", [
      [`higher than ${c.ratio_18.toFixed(2)}`, true, `${c.ratio_odin.toFixed(2)}: Σ of the hydrogen grain grows with λ faster than Σ of the matrix, and most of ODIN's pulse is longer than 1.8 Å. Correcting your grain with their ratio would make it ratio<sub>ICON</sub> / ratio<sub>ODIN</sub> − 1 = ${c.ratio_18.toFixed(2)} / ${c.ratio_odin.toFixed(2)} − 1 = <b>${(100 * (c.ratio_18 / c.ratio_odin - 1)).toFixed(0)} %</b> off: their numbers can check your color image at 1.8 Å, not correct your card.`],
      [`the same, ${c.ratio_18.toFixed(2)}: a ratio does not depend on the neutrons`, false, "A ratio changes much less than each Σ, but it still changes when the two materials do not grow at the same pace with λ. Your color test showed hydrogen growing faster."],
      [`lower than ${c.ratio_18.toFixed(2)}`, false, `Which grows faster with λ, hydrogen or the dry rock? Your color test of ${modRef(c, 4)}.`],
    ], "q6", () => { drawR(true); finish(4); });
    drawR(st.q6 != null);
  }

  // the tabs already done (the page opened again)
  if (st.q1 != null) finish(0);
  if (st.q3 != null) finish(2);
  if (st.rs != null && (st.eb || 0) >= 60) finish(3);
  show(0);
  steadyTabs(body, 5, show, () => { const k = cur; return () => show(k); });
}
export default { render };
