// Objection 1 of the referee, the blur (kit.blur_bench, module "How much water, and how sure?" of the meteorite,
// part 2). Her request of 2026-12-15: the old bench was only obvious moves (type b again, drag to a target), nothing
// to think about; recall what earlier modules found instead of asking it again; a bench for a Master student, where
// every interaction makes the student predict, then see. Four tabs (2 and 3 merged on 2026-12-16), each with something
// to do, its recall and to do across the top:
//   1. what your card reads: the voxels of the grain against the distance to its center; why is the card lower than
//      the central voxels?
//   2. fit your grain: a ball of diameter d and Σ, blurred by your b, against all the voxels; the χ² map; then, and if
//      your b were off? the same fit with other b, on the same plot and map: Σ moves a lot, χ² hardly (a small rich
//      grain and a larger poorer one look alike once blurred): the edge of module 4 decides;
//   3. what the blur cannot change: blur the voxels more on purpose; the center falls, the sum of the excess
//      ∫(Σ − Σ_matrix) dV over a ball large enough stays; the radius of that sum is a compromise; then the amount of
//      water is sure, its concentration goes as 1/d³;
//   4. like with like: Naver et al. measured at 1.8 Å; predict how the ratio grain / matrix changes in ODIN's beam.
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
function steadyTabs(root, n, show, keep) {
  // no fixed height any more: each tab takes its own height (her decision of 2026-12-16, "c'est moche"; the equal
  // height of 2026-12-15 is dropped)
  root.style.minHeight = "";
  return () => {};
}
// the axes of a plot; returns its X and Y
function axes(g, o) {
  const { L, R, T, B } = o;
  const X = (x) => L + (R - L) * (x - o.x0) / (o.x1 - o.x0), Y = (v) => B - (B - T) * (v - o.y0) / (o.y1 - o.y0);
  for (const v of o.yt) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, g); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: o.yf ? o.yf(v) : v.toFixed(1) }, g); }
  for (const x of o.xt) sv("text", { x: X(x), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: o.xf ? o.xf(x) : x.toFixed(2) }, g);
  sv("line", { x1: L, x2: R, y1: B, y2: B, stroke: "var(--w-muted)" }, g);
  // the vertical axis too, with ticks on both (her remark of 2026-12-17: the two axes met oddly without it)
  sv("line", { x1: L, x2: L, y1: T, y2: B, stroke: "var(--w-muted)" }, g);
  for (const v of o.yt) sv("line", { x1: L - 4, x2: L, y1: Y(v), y2: Y(v), stroke: "var(--w-muted)" }, g);
  for (const x of o.xt) sv("line", { x1: X(x), x2: X(x), y1: B, y2: B + 4, stroke: "var(--w-muted)" }, g);
  sv("text", { x: (L + R) / 2, y: B + 36, "text-anchor": "middle", class: "cr-ax", text: o.xl }, g);
  sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: o.yl }, g);
  return { X, Y };
}
const ticks = (a, b, s) => { const out = []; for (let v = Math.ceil(a / s - 1e-9) * s; v <= b + 1e-9; v += s) out.push(+v.toFixed(6)); return out; };

// "module N" with the numbers of the page (her remark of 2026-12-15: a page without the first modules numbers them
// again; Python sends ctx.mods = {N: [its number in the page or "", its title]}, kit.mod_refs)
const modRef = (c, n) => { const m = (c.mods || {})[n]; return !m ? `module ${n}` : m[0] ? `module ${m[0]}` : "a module before this page"; };   // (not "an earlier step": a page may start later, her remark of 2026-12-17)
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
  const titles = [
    "What your <b>card</b> reads",
    "<b>Fit</b> your grain, and if your <b>b</b> were off?",
    "What the blur <b>cannot change</b>",
    "The <b>amount</b> is sure, the <b>concentration</b> is not",
    "<b>Like with like</b>: Naver et al.",
  ];
  // the thread of the objection (her remark of 2026-12-17: "from this step I am lost, what must I show?"): one
  // question per tab, its answer written once the tab is done; the tab open is ringed
  const THREAD = [
    ["Is your card too low?", "Yes: its ball mixes the center of the grain with its blurred rim."],
    ["What is the true Σ of your grain?", "A fit with your b gives it, but another b gives another Σ: the voxels alone cannot choose."],
    ["Is there a number the blur cannot change?", "Yes: S, the excess added up over a ball large enough. The blur spreads it; it does not change it."],
    ["What does S give you, and what not?", "The amount of water is sure. Its concentration needs the size of the grain, which the blur hides: it carries the error bar."],
    ["Can the numbers of Naver et al. correct yours?", "No: their ratio is for neutrons of 1.8 Å, yours for ODIN's whole pulse."],
  ];
  const thread = el("div", { class: "bb-thread" }, root);
  el("div", { class: "bb-thread-h", text: "Where you are: what this bench shows, step by step" }, thread);
  const threadRows = THREAD.map(([q], k) => {
    const r = el("div", { class: "bb-thread-r" }, thread);
    el("span", { class: "bb-thread-n", text: String(k + 1) }, r);
    const t = el("span", { html: `<b>${q}</b> <i class="bb-thread-a">…</i>` }, r);
    r.onclick = () => show(k);
    return { r, t };
  });
  const drawThread = () => threadRows.forEach(({ r, t }, k) => {
    const done = tabs[k] && tabs[k].classList.contains("done");
    r.classList.toggle("on", k === cur); r.classList.toggle("done", !!done);
    t.innerHTML = `<b>${THREAD[k][0]}</b> ` + (done ? `<span class="bb-thread-a">${THREAD[k][1]}</span>` : k === cur ? `<i class="bb-thread-a">this step</i>` : "");
  });
  const body = el("div", { class: "eb-body" }, root);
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
    drawThread();
    if (onShow[k]) onShow[k]();
  }
  const onShow = {};
  const finish = (k) => { tabs[k].classList.add("done"); drawThread(); };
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
  // what a tab starts from (her remark of 2026-12-17: "Recall" was not understood, and a page may start at this
  // module: then it is a discovery, not a reminder). src(): who measured it, said for both cases.
  const recall = (pane, html, head = "Where your numbers come from.") => el("div", { class: "su-why", html: `<b>${head}</b> ` + html }, pane);
  const src = (n) => { const m = (c.mods || {})[n]; return m && !m[0] ? `measured for you by Maja before this page (it is the subject of the module <i>${m[1]}</i>)` : `you measured it in ${modT(c, n)}`; };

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
    recall(p, `<b>Your card</b> gives the Σ of your grain: the mean Σ of the voxels (the small cubes of your tomography) less than <b>0.06 mm</b> from the point clicked on the grain; ${src(3)}. <b>Your blur b = ${c.b.toFixed(0)} µm</b> is how much your tomography smears the details: a sharp face of the piece shows in it as a slope ${c.b.toFixed(0)} µm wide; ${src(4)}.`);
    todo(p, "Compare your card with the voxels at the very center, then answer.");
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    const g = sv("svg", { viewBox: "0 0 520 290", class: "cr-svg" }, left);
    const A = scatter(g);
    sv("rect", { x: A.X(0), y: 14, width: A.X(0.06) - A.X(0), height: 222, fill: "rgba(242,194,48,.16)" }, g);
    sv("text", { x: A.X(0.03), y: 30, "text-anchor": "middle", class: "bb-l", fill: "var(--w-hl)", text: "your ball" }, g);
    sv("line", { x1: A.X(0), x2: A.X(0.06), y1: A.Y(c.card), y2: A.Y(c.card), stroke: "var(--w-hl)", "stroke-width": 3 }, g);
    sv("text", { x: A.X(0.065), y: A.Y(c.card) + 4, class: "bb-l", fill: "var(--w-hl)", text: `your card ${c.card.toFixed(2)}` }, g);
    el("div", { class: "eb-cap", html: "Each blue dot is one voxel within 0.25 mm of your grain, placed by its distance to the center: in its slice, above, below, all at once. Black dots: the mean of the voxels at each distance." }, left);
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

  // ======================================================================== 2. fit your grain, and if your b were off?
  // (steps 2 and 3 merged, her request of 2026-12-16: one plot of the voxels, one χ² map; first the fit with her b,
  // then the same fit for other b, on the same map and the same plot)
  const tb0 = fitTable(b0);
  let fd = st.fit ? st.fit.d : 0.10, fs = st.fit ? st.fit.s : Math.round(10 * c.card) / 10;
  {
    const p = panes[1];
    // (her remark of 2026-12-17: too much text; try things): b on a slider, and the best Σ of every b tried piles
    // up on a small plot, Σ against b, instead of a table and paragraphs
    const bY = Math.round(c.b), bMin = Math.max(30, bY - 20), bMax = bY + 20;
    st.bseen = st.bseen || [];
    let bSel = bY;
    recall(p, `<b>Your blur b = ${c.b.toFixed(0)} µm</b>, ${src(4)}: measured on a sharp face, so it has its own error of a few µm.`);
    const td = todo(p, "");
    const tdTxt = td.lastChild;
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    const g = sv("svg", { viewBox: "0 0 520 290", class: "cr-svg" }, left);
    const A = scatter(g);
    const capL = el("div", { class: "eb-cap" }, left);
    const sb = sv("svg", { viewBox: "0 0 520 200", class: "cr-svg", style: "display:none" }, left);
    const mk = (lab, min, max, stepv, val, box = right) => {
      const r = el("div", { class: "eb-drow" }, box);
      el("span", { class: "eb-gt", html: lab }, r);
      const i = el("input", { type: "range", min, max, step: stepv, value: val, class: "eb-range" }, r);
      const v = el("span", { class: "eb-dval" }, r);
      return { i, v, r };
    };
    const sD = mk("d", 0.05, 0.25, 0.005, fd), sS = mk("Σ", S0, S1, 0.01, fs);
    const map = sv("svg", { viewBox: "0 0 300 200", class: "cr-svg eb-click" }, right);
    const capM = el("div", { class: "eb-cap" }, right);
    const out = el("div", { class: "eb-fb" }, right);
    const sB = mk("blur b", bMin, bMax, 2, bY);
    sB.r.style.display = "none";
    const readB = el("div", { class: "eb-cap" }, right);
    const qbox = el("div", { class: "eb-side" }, right);
    let fitDone = !!st.fit, asked = false;
    const best = (b) => fitTable(b / 1000).best;
    function ask() {
      if (asked) return;
      asked = true;
      const lo = best(bMin), hi = best(bMax);
      question(qbox, `From b = ${bMin} to ${bMax} µm the best Σ goes from <b>${lo.s.toFixed(2)}</b> to <b>${hi.s.toFixed(2)}</b>, and every one fits almost as well. So what decides the Σ of your grain?`, [
        [`The blur measured on its own, on a sharp edge (${modRef(c, 4)}): the voxels of the grain alone can hardly tell b.`, true,
          "Once blurred, a small rich grain and a larger poorer one look almost alike: the fit slides along a valley of (d, Σ). Only b measured on a feature of known shape (a sharp face) pins it, and its error goes into the error of Σ."],
        ["Counting longer: with less noise the voxels would choose b by themselves.", false,
          "Less noise narrows the valley a little, but does not remove it: the ambiguity is in the physics of the blur, not in the noise."],
        ["The smallest χ²: the b that fits the voxels best.", false,
          `The voxels lean only weakly toward one b: a few tens of χ² for ${P.length} voxels, and a model ball that is not the true shape of the grain shifts it as much. An edge measures b far better.`],
      ], "q3", () => finish(1));
    }
    // Σ against b: a dot for every b tried, yours in yellow, the one on the slider ringed
    function drawSB() {
      sb.innerHTML = "";
      const all = [bMin, bMax].map(best).map((x) => x.s).concat(st.bseen.map((b) => best(b).s));
      const y0 = Math.floor(Math.min(...all) * 5) / 5 - 0.2, y1 = Math.ceil(Math.max(...all) * 5) / 5 + 0.2;
      const G = axes(sb, { L: 56, R: 505, T: 12, B: 150, x0: bMin - 2, x1: bMax + 2, y0, y1, xt: ticks(bMin, bMax, 10),
        yt: ticks(y0, y1, y1 - y0 > 1.2 ? 0.5 : 0.2), xf: (x) => x.toFixed(0), xl: "blur b used in the fit (µm)", yl: "best Σ (cm⁻¹)" });
      sv("line", { x1: G.X(bY), x2: G.X(bY), y1: 12, y2: 150, stroke: "var(--w-hl)", "stroke-dasharray": "4 4" }, sb);
      sv("text", { x: G.X(bY) + 4, y: 24, class: "cr-tk", fill: "var(--w-hl)", text: "your b" }, sb);
      for (const b of st.bseen) sv("circle", { cx: G.X(b), cy: G.Y(best(b).s), r: 4.5, fill: b === bY ? "var(--w-hl)" : "var(--w-orange)" }, sb);
      sv("circle", { cx: G.X(bSel), cy: G.Y(best(bSel).s), r: 8, fill: "none", stroke: "var(--w-text)", "stroke-width": 1.5 }, sb);
    }
    function draw() {
      const phase2 = fitDone;
      sB.r.style.display = sb.style.display = phase2 ? "" : "none";
      tdTxt.innerHTML = !phase2
        ? "<b>1.</b> Move <b>d</b> and <b>Σ</b> until the yellow curve runs through the black dots. Or click on the map."
        : "<b>1.</b> ✓ Fit done. <b>2.</b> And if your b were off? Move <b>blur b</b> across its whole range and watch the best Σ.";
      sD.v.textContent = `${fd.toFixed(3)} mm`; sS.v.textContent = `${fs.toFixed(2)} cm⁻¹`; sB.v.textContent = `${bSel} µm`;
      g.querySelectorAll(".bb-fit").forEach((n) => n.remove());
      const curve = (dd, ss, bb, attrs) => { let d = ""; for (let i = 0; i <= 100; i++) { const r = 0.25 * i / 100; d += (i ? "L" : "M") + A.X(r).toFixed(1) + " " + A.Y(bg + (ss - bg) * ball(r, dd, bb)).toFixed(1); } sv("path", { d, fill: "none", class: "bb-fit", ...attrs }, g); };
      curve(fd, fs, b0, { stroke: "var(--w-hl)", "stroke-width": 3 });
      const other = phase2 && bSel !== bY ? best(bSel) : null;
      if (other) curve(other.d, other.s, bSel / 1000, { stroke: "var(--w-orange)", "stroke-width": 2.5, "stroke-dasharray": "6 4" });
      capL.innerHTML = `<span style="color:var(--w-hl)">Yellow</span>: your ball (d, Σ), blurred by b = ${c.b.toFixed(0)} µm.` +
        (other ? ` <span style="color:var(--w-orange)">Dashed orange</span>: the best ball for b = ${bSel} µm.` : "");
      const tb = phase2 ? fitTable(bSel / 1000) : tb0;
      const G = drawMap(map, tb, tb0.best.chi);
      sv("line", { x1: G.X(fd) - 7, x2: G.X(fd) + 7, y1: G.Y(fs), y2: G.Y(fs), stroke: "#fff", "stroke-width": 2.5 }, map);
      sv("line", { x1: G.X(fd), x2: G.X(fd), y1: G.Y(fs) - 7, y2: G.Y(fs) + 7, stroke: "#fff", "stroke-width": 2.5 }, map);
      if (other) sv("circle", { cx: G.X(other.d), cy: G.Y(other.s), r: 6, fill: "var(--w-orange)", stroke: "#fff", "stroke-width": 1.5 }, map);
      capM.innerHTML = `χ² of each (d, Σ)${phase2 ? ` for b = ${bSel} µm` : ""}: blue fits, red does not. Cross: your curve.` + (other ? " Orange: its best." : "");
      const dchi = chiOf(tb0, fd, fs) - tb0.best.chi;
      const ok = dchi < 2.3;
      out.className = "eb-fb " + (ok ? "ok" : "no");
      out.innerHTML = ok
        ? `✓ Your curve fits (Δχ² = ${dchi.toFixed(1)} < 2.3): <b>d ≈ ${fd.toFixed(3)} mm</b>, <b>Σ ≈ ${fs.toFixed(2)} cm⁻¹</b>.`
        : `Not yet: Δχ² = <b>${dchi < 1e4 ? dchi.toFixed(1) : "≫ 1000"}</b> above the best; it fits when Δχ² < 2.3.`;
      if (ok) { st.fit = { d: fd, s: fs }; save(); if (!fitDone) { fitDone = true; draw(); return; } }
      if (phase2) {
        const o = best(bSel), dc = o.chi - tb0.best.chi;
        readB.innerHTML = `b = <b>${bSel} µm</b>: best Σ = <b>${o.s.toFixed(2)} cm⁻¹</b> (d = ${o.d.toFixed(3)} mm), fits ${Math.abs(dc) < 2.3 ? "as well as" : dc < 0 ? "a little better than" : "a little worse than"} your b (Δχ² = ${dc >= 0 ? "+" : "−"}${Math.abs(dc).toFixed(0)} for ${P.length} voxels).`;
        drawSB();
        if (Math.min(...st.bseen) <= bY - 10 && Math.max(...st.bseen) >= bY + 10) ask();
      }
    }
    sD.i.oninput = () => { fd = +sD.i.value; draw(); };
    sS.i.oninput = () => { fs = +sS.i.value; draw(); };
    sB.i.oninput = () => { bSel = +sB.i.value; if (!st.bseen.includes(bSel)) { st.bseen.push(bSel); save(); } draw(); };
    if (!st.bseen.includes(bY)) st.bseen.push(bY);
    map.addEventListener("pointerdown", (ev) => {
      const r = map.getBoundingClientRect(), G = map._g;
      const x = (ev.clientX - r.left) * 300 / r.width, y = (ev.clientY - r.top) * 200 / r.height;
      if (x < G.L || x > G.R || y < G.T || y > G.B) return;
      fd = Math.round((0.05 + 0.2 * (x - G.L) / (G.R - G.L)) / 0.005) * 0.005;
      fs = Math.round(100 * (S0 + (S1 - S0) * (G.B - y) / (G.B - G.T))) / 100;
      sD.i.value = fd; sS.i.value = fs; draw();
    });
    if (st.q3 != null) for (let b = bMin; b <= bMax; b += 10) if (!st.bseen.includes(b)) st.bseen.push(b);
    draw();
    next(right, 1);
  }

  // ======================================================================== 3. what the blur cannot change
  {
    const p = panes[2];
    // (her request of 2026-12-17: more to do, less to read: the sum built shell by shell, the blur on a slider, one
    // sentence per step, the explanations only after a wrong answer)
    // (her remark of 2026-12-17: lost from this step) the question first, then three actions ticked as they are done
    const td3 = todo(p, "");
    const td3T = td3.lastChild;
    // S defined by its formula before anything is asked about it (her remark of 2026-12-17: "S is still not defined")
    const vox = c.pixel ** 3;
    el("div", { class: "bb-def", html:
      `<div class="bb-def-h">What is S?</div>` +
      `<div class="wm-eq">S(r) = sum over the voxels i closer than r to the center of [ (Σ<sub>i</sub> − Σ<sub>matrix</sub>) × V<sub>voxel</sub> ]</div>` +
      `<div>For each voxel inside a ball of radius r around the grain: what it has <b>above the rock around</b> (Σ<sub>i</sub> − Σ<sub>matrix</sub>, in cm⁻¹), ` +
      `times its volume (V<sub>voxel</sub> = ${(1000 * c.pixel).toFixed(0)} µm × ${(1000 * c.pixel).toFixed(0)} µm × ${(1000 * c.pixel).toFixed(0)} µm = ${(1e5 * vox).toFixed(1)} × 10⁻⁵ mm³); then all added up. Unit: mm³·cm⁻¹.</div>` +
      `<div>Example: a ball of diameter d and of uniform Σ<sub>grain</sub>, with r large enough to hold all of it: ` +
      `<span class="wm-eq" style="display:inline">S = (Σ<sub>grain</sub> − Σ<sub>matrix</sub>) × πd³/6</span>, what the grain adds × its volume.</div>` }, p);
    const tick3 = (s1, s2, s3) => {
      const li = (ok, t) => `<div>${ok ? "✓" : "○"} ${t}</div>`;
      td3T.innerHTML = `Step 2: the true Σ depends on b. <b>Is there a number the blur cannot change?</b> Test S, defined just below.` +
        li(s1, "<b>1. Build S:</b> press <b>＋ add the next shell</b> until the <span style='color:#E8590C'>orange curve</span> stops climbing.") +
        li(s2, "<b>2. Predict</b> (on the right): with twice the blur, what does S do?") +
        li(s3, "<b>3. Test:</b> move <b>blur added</b>; drag the yellow bar to where the orange curve is flat, and read S.");
    };
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    // one plot, two vertical axes (her request of 2026-12-16): the mean Σ at the distance r (blue, left) and the excess
    // summed over the ball of radius r (orange, right), against the same r
    // (her remarks of 2026-12-17: the right axis title was cut, taller plot; a vertical bar to move at any time, and a
    // small picture of the grain beside it with the shell at r (blue) and the ball of radius r (orange))
    const VW = 580, PL = 62, PR = 496, PT = 14, PB = 262, SC = "#E8590C";
    const pr = el("div", { class: "bb-prow" }, left);
    const gS = sv("svg", { viewBox: `0 0 ${VW} 320`, class: "cr-svg bb-drag" }, pr);
    // what each curve measures, on the grain cut through its center (her remark of 2026-12-17: the picture must explain
    // the two quantities of the plot): left, the shell at r (blue curve); right, the ball of radius r (orange curve)
    const sch = el("div", { class: "bb-sch" }, pr);
    const schA = el("div", { class: "bb-schf" }, sch), schB = el("div", { class: "bb-schf" }, sch);
    const tA = el("div", { class: "bb-scht", html: "<b style='color:var(--w-blue)'>Blue curve</b>: the mean Σ of the voxels <b>on</b> the thin shell at the distance r from the center" }, schA);
    const gA = sv("svg", { viewBox: "0 0 212 216", class: "cr-svg" }, schA);
    const tB = el("div", { class: "bb-scht", html: `<b style='color:#E8590C'>Orange curve, S(r)</b>: for <b>every voxel inside the ball</b> of radius r, (its Σ − Σ<sub>matrix</sub>) × its volume, all added up` }, schB);
    const gB = sv("svg", { viewBox: "0 0 212 216", class: "cr-svg" }, schB);
    const capP = el("div", { class: "bb-schc" }, sch);
    const bld = el("div", { class: "bb-build" }, sch);
    const bNext = el("button", { class: "bp-seg", type: "button", text: "＋ add the next shell" }, bld);
    const bAll = el("button", { class: "bp-seg", type: "button", text: "the whole ball, to 0.30 mm" }, bld);
    const bZero = el("button", { class: "bp-seg", type: "button", text: "empty it" }, bld);
    el("div", { class: "eb-cap", html: `<b>Σ<sub>matrix</sub> = ${bg.toFixed(2)} cm⁻¹</b> (dashed blue line): the rock around, read on the <span style="color:#2A7D6F"><b>teal</b></span> voxels (more than 0.3 mm from the center). Dashed curves: without blur added. Shaded: ± the noise of S.` }, left);
    const EX = Object.keys(c.sums).map(Number).sort((a, b) => a - b);
    let ex = st.eb || 0, rs = st.rs != null ? st.rs : null, dragS = false, PX = null, ready = false;
    let cur = rs != null ? rs : 0.02;                 // the bar: moved at any time; after the question, it is the answer
    // the sum built so far: its last shell (index in c.rgrid); the orange curve shows only that far
    let built = rs != null || st.built != null ? (st.built != null ? st.built : c.rgrid.length - 1) : 0;
    const nearest = (r) => c.rgrid.reduce((b, x, k) => Math.abs(x - r) < Math.abs(c.rgrid[b] - r) ? k : b, 0);
    const grow = (j) => { built = Math.max(built, Math.min(c.rgrid.length - 1, j)); st.built = built; };
    bNext.onclick = () => { const j = Math.min(c.rgrid.length - 1, Math.max(nearest(cur), built) + 1); grow(j); cur = c.rgrid[j]; if (st.q4 != null) rs = cur; save(); draw(); };
    bAll.onclick = () => { grow(c.rgrid.length - 1); save(); draw(); };
    bZero.onclick = () => { built = 0; st.built = 0; cur = c.rgrid[0]; save(); draw(); };   // ready: the whole pane built (a saved answer redraws early)
    // where the sum stops climbing, for each blur (her question of 2026-12-16: at +120 µm, r = 0.15 mm was still on the
    // rise, yet the page said "flat"; the old fixed range 0.12-0.22 mm did not follow the blur added): flat at r when
    // the sum gains less than twice its noise over the next 0.03 mm; the neighbors come in beyond 0.22 mm, or just after the
    // start of the flat part if the blur pushes it that far
    const flatAt = (e, j) => { const k = Math.min(c.rgrid.length - 1, j + 3); return c.sums[e][k] - c.sums[e][j] < 2 * noise(c.rgrid[j]); };
    const rStart = (e) => { for (let j = 0; j < c.rgrid.length; j++) if (c.rgrid[j] >= 0.08 && flatAt(e, j)) return c.rgrid[j]; return 0.3; };
    const rEnd = (e) => Math.max(0.22, rStart(e) + 0.03);
    const pre = el("div", { class: "eb-side" }, right);
    const ctl = el("div", { class: "eb-side", style: "display:none" }, right);
    const row = el("div", { class: "eb-drow", style: "flex-wrap:wrap" }, ctl);
    el("span", { class: "eb-gt", text: "blur added" }, row);
    const exI = el("input", { type: "range", min: 0, max: String(EX.length - 1), step: 1, value: String(Math.max(0, EX.indexOf(ex))), class: "eb-range" }, row);
    const exV = el("span", { class: "eb-dval" }, row);
    exI.oninput = () => { ex = EX[+exI.value]; st.eb = ex; save(); draw(); };
    const fb = el("div", { class: "eb-fb" }, ctl);
    const noise = (r) => sd * Math.sqrt(4 / 3 * Math.PI * (r / c.pixel) ** 3) * c.pixel ** 3;
    function draw() {
      if (!ready) return;
      tick3(built >= nearest(rStart(0)), st.q4 != null, tabs[2].classList.contains("done"));
      exV.textContent = `+${ex} µm`;
      gS.innerHTML = "";
      const yM = Math.max(3, ...c.prof[0]) + 0.3;
      const sMax = Math.max(...c.sums[EX[EX.length - 1]], ...c.sums[0]) * 1.15 * 1000;
      const X = (x) => PL + (PR - PL) * x / 0.3, YL = (v) => PB - (PB - PT) * v / yM, YR = (v) => PB - (PB - PT) * v / sMax;
      for (const v of ticks(0, yM, 1)) {
        sv("line", { x1: PL, x2: PR, y1: YL(v), y2: YL(v), stroke: "var(--w-grid)" }, gS);
        sv("text", { x: PL - 6, y: YL(v) + 4, "text-anchor": "end", class: "cr-tk", fill: "var(--w-blue)", text: v.toFixed(1) }, gS);
      }
      for (const v of ticks(0, sMax, 1)) {
        sv("line", { x1: PR, x2: PR + 4, y1: YR(v), y2: YR(v), stroke: SC }, gS);
        sv("text", { x: PR + 7, y: YR(v) + 4, class: "cr-tk", fill: SC, text: v.toFixed(0) }, gS);
      }
      for (const x of ticks(0, 0.3, 0.05)) sv("text", { x: X(x), y: PB + 16, "text-anchor": "middle", class: "cr-tk", text: x.toFixed(2) }, gS);
      sv("line", { x1: PL, x2: PR, y1: PB, y2: PB, stroke: "var(--w-muted)" }, gS);
      sv("line", { x1: PL, x2: PL, y1: PT, y2: PB, stroke: "var(--w-blue)" }, gS);
      sv("line", { x1: PR, x2: PR, y1: PT, y2: PB, stroke: SC }, gS);
      sv("text", { x: (PL + PR) / 2, y: PB + 36, "text-anchor": "middle", class: "cr-ax", text: "distance r from the center of the grain (mm)" }, gS);
      sv("text", { x: 14, y: (PT + PB) / 2, "text-anchor": "middle", class: "cr-ax", fill: "var(--w-blue)", transform: `rotate(-90 14 ${(PT + PB) / 2})`, text: "mean Σ at the distance r (cm⁻¹)" }, gS);
      sv("text", { x: VW - 22, y: (PT + PB) / 2, "text-anchor": "middle", class: "cr-ax", fill: SC, transform: `rotate(90 ${VW - 22} ${(PT + PB) / 2})`, text: "S(r) (10⁻³ mm³·cm⁻¹)" }, gS);
      // the bar at r, and the value of each curve there
      {
        const ip = c.shells.reduce((b, x, k) => Math.abs(x - cur) < Math.abs(c.shells[b] - cur) ? k : b, 0);
        const is = c.rgrid.reduce((b, x, k) => Math.abs(x - cur) < Math.abs(c.rgrid[b] - cur) ? k : b, 0);
        sv("line", { x1: X(cur), x2: X(cur), y1: PT, y2: PB, stroke: "var(--w-hl)", "stroke-width": 2, "stroke-dasharray": rs != null && st.q4 != null ? "" : "5 4" }, gS);
        sv("circle", { cx: X(cur), cy: YL(c.prof[ex][ip]), r: 5, fill: "var(--w-blue)", stroke: "var(--w-on-acc)", "stroke-width": 1.2 }, gS);
        if (is <= built) sv("circle", { cx: X(cur), cy: YR(1000 * c.sums[ex][is]), r: 5, fill: SC, stroke: "var(--w-on-acc)", "stroke-width": 1.2 }, gS);
        sv("rect", { x: X(cur) - 9, y: PB - 9, width: 18, height: 18, rx: 4, fill: "var(--w-hl)", style: "cursor:ew-resize" }, gS);
        sv("text", { x: X(cur), y: PB + 4, "text-anchor": "middle", class: "eb-knob", fill: "var(--w-on-acc)", text: "↔" }, gS);
        drawSch(ip, is);
      }
      // Σ_matrix on the plot: the level the blue curve reaches far from the grain (her request of 2026-12-17)
      sv("line", { x1: PL, x2: PR, y1: YL(bg), y2: YL(bg), stroke: "var(--w-blue)", "stroke-width": 1.3, "stroke-dasharray": "6 4", opacity: 0.8 }, gS);
      { const t = sv("text", { x: PR - 4, y: YL(bg) - 6, "text-anchor": "end", class: "bb-l", fill: "var(--w-blue2)" }, gS);
        t.innerHTML = `Σ<tspan dy="3" font-size="75%">matrix</tspan><tspan dy="-3"> = ${bg.toFixed(2)}</tspan>`; }
      const line = (vals, col, w, dash) => sv("path", { d: c.shells.map((x, i) => `${i ? "L" : "M"}${X(x).toFixed(1)} ${YL(vals[i]).toFixed(1)}`).join(""), fill: "none", stroke: col, "stroke-width": w, "stroke-dasharray": dash || "" }, gS);
      if (ex) line(c.prof[0], "var(--w-blue)", 1.4, "4 3");
      line(c.prof[ex], "var(--w-blue)", 2.6);
      sv("text", { x: X(0.012), y: YL(c.prof[ex][0]) - 8, class: "bb-l", fill: "var(--w-blue2)", text: `center ${c.prof[ex][0].toFixed(2)}` + (ex ? ` (was ${c.prof[0][0].toFixed(2)})` : "") }, gS);
      let up = "", dn = "";
      c.rgrid.forEach((r, i) => { if (i <= built) up += (i ? "L" : "M") + X(r).toFixed(1) + " " + YR(1000 * (c.sums[ex][i] + noise(r))).toFixed(1); });
      for (let i = built; i >= 0; i--) dn += "L" + X(c.rgrid[i]).toFixed(1) + " " + YR(1000 * (c.sums[ex][i] - noise(c.rgrid[i]))).toFixed(1);
      sv("path", { d: up + dn + "Z", fill: "rgba(232,89,12,.16)" }, gS);
      const sl = (vals, col, w, dash) => sv("path", { d: c.rgrid.slice(0, built + 1).map((r, i) => `${i ? "L" : "M"}${X(r).toFixed(1)} ${YR(1000 * vals[i]).toFixed(1)}`).join(""), fill: "none", stroke: col, "stroke-width": w, "stroke-dasharray": dash || "" }, gS);
      c.rgrid.slice(0, built + 1).forEach((r) => sv("circle", { cx: X(r), cy: YR(1000 * c.sums[ex][c.rgrid.indexOf(r)]), r: 1.8, fill: SC }, gS));
      if (ex) sl(c.sums[0], SC, 1.4, "4 3");
      sl(c.sums[ex], SC, 2.6);
      const B = { X, Y: YR }; PX = X;
      if (st.q4 == null) { fb.innerHTML = ""; return; }
      if (rs == null) {
        fb.className = "eb-fb"; fb.innerHTML = "Drag the bar to where you would read the sum.";
        return;
      }
      const i = c.rgrid.findIndex((r) => r >= rs - 1e-9), S = c.sums[ex][i], n = noise(rs);
      sv("text", { x: B.X(rs) + (rs > 0.15 ? -5 : 5), y: PT + 12, "text-anchor": rs > 0.15 ? "end" : "start", class: "bb-l", fill: "var(--w-hl)", text: `the ball of the sum: r = ${rs.toFixed(2)} mm` }, gS);
      const r0 = rStart(ex), r1 = rEnd(ex), S0x = c.sums[0][i], fall = 100 * (1 - c.prof[ex][0] / c.prof[0][0]), sfall = 100 * (1 - S / S0x);
      const msg = rs < r0 - 1e-9 ? ["no", `Still climbing at r = ${rs.toFixed(2)} mm: some of the blurred grain is still outside the ball.`]
        : rs > r1 + 1e-9 ? ["no", `Climbing again: the ball now takes in the neighbors, and its noise (± ${(1000 * n).toFixed(2)}) grows.`]
          : ["ok", `✓ S = <b>${(1000 * S).toFixed(2)} × 10⁻³</b> mm³·cm⁻¹ ± ${(1000 * n).toFixed(2)}.` + (ex ? ` Center: ${fall.toFixed(0)} % lower; sum: ${Math.abs(sfall).toFixed(0)} % ${sfall >= 0 ? "lower" : "higher"}.` : " Now add blur.")];
      fb.className = "eb-fb " + msg[0]; fb.innerHTML = msg[1];
      if (msg[0] === "ok") {
        st.rs = rs; st.S = c.sums[0][i]; save();
        if (ex >= 60) { finish(2); tick3(true, true, true); }
      }
    }
    question(pre, "If your tomography were blurred <b>twice as much</b>, S(0.2 mm), the excess summed over a ball of 0.2 mm around the grain, would…", [
      ["stay about the same", true, "Check it: add blur."],
      ["fall, as the center of the grain falls", false, "The center falls, yes: but where does its excess go? Watch both curves as you add blur."],
      ["rise, as the grain looks larger", false, "It looks larger, but paler. Watch both curves as you add blur."],
    ], "q4", () => { ctl.style.display = ""; draw(); });
    // the picture: the grain as your tomography shows it (each ring gray as the mean Σ at its distance, blur added
    // included), the shell at r (blue) and the ball of radius r (orange, the volume of the sum)
    function drawSch(ip, is) {
      // gray from the matrix (dark) to the sharp center (white), the same for every blur
      const vlo = Math.min(...c.prof[0].slice(-5)), vhi = c.prof[0][0];
      const gray = (v) => { const q = Math.round(40 + 205 * Math.max(0, Math.min(1, (v - vlo) / (vhi - vlo || 1)))); return `rgb(${q},${q},${q})`; };
      const P = c.prof[ex], R = c.shells, dr = R.length > 1 ? R[1] - R[0] : 0.01;
      const one = (gP, id, which) => {
        gP.innerHTML = "";
        const L0 = 48, T0 = 12, W0 = 150, cx = L0 + W0 / 2, cy = T0 + W0 / 2, k = (W0 / 2) / 0.36;   // (to 0.36 mm: the voxels of Σ_matrix show)
        const cl = sv("clipPath", { id }, sv("defs", {}, gP)); sv("rect", { x: L0, y: T0, width: W0, height: W0 }, cl);
        const g = sv("g", { "clip-path": `url(#${id})` }, gP);
        // the grain as your tomography shows it: each ring gray as the mean Σ at its distance (blur added included)
        sv("rect", { x: L0, y: T0, width: W0, height: W0, fill: gray(P[P.length - 1]) }, g);
        for (let j = R.length - 1; j >= 0; j--) {
          const rr = j < R.length - 1 ? (R[j] + R[j + 1]) / 2 : R[j] + dr / 2;
          sv("circle", { cx, cy, r: k * rr, fill: gray(P[j]) }, g);
        }
        // everything that does not count veiled; what counts outlined
        if (which === "shell") {
          const ro = k * (cur + dr / 2), ri = k * Math.max(0, cur - dr / 2);
          sv("path", { d: `M${L0},${T0}h${W0}v${W0}h${-W0}Z M${cx - ro},${cy} a${ro},${ro} 0 1,0 ${2 * ro},0 a${ro},${ro} 0 1,0 ${-2 * ro},0 Z M${cx - ri},${cy} a${ri},${ri} 0 1,1 ${2 * ri},0 a${ri},${ri} 0 1,1 ${-2 * ri},0 Z`, "fill-rule": "evenodd", fill: "rgba(255,255,255,.62)" }, g);
          for (const rr of [ri, ro]) sv("circle", { cx, cy, r: rr, fill: "none", stroke: "var(--w-blue)", "stroke-width": 1.8 }, g);
        } else {
          const ro = k * cur;
          sv("path", { d: `M${L0},${T0}h${W0}v${W0}h${-W0}Z M${cx - ro},${cy} a${ro},${ro} 0 1,0 ${2 * ro},0 a${ro},${ro} 0 1,0 ${-2 * ro},0 Z`, "fill-rule": "evenodd", fill: "rgba(255,255,255,.62)" }, g);
          sv("circle", { cx, cy, r: ro, fill: "none", stroke: SC, "stroke-width": 2.4 }, g);
          // the part of the ball already added up: orange; beyond the built sum, only its outline
          const rb = k * Math.min(cur, c.rgrid[built]);
          if (built > 0 || cur <= c.rgrid[0]) sv("circle", { cx, cy, r: rb, fill: "rgba(232,89,12,.30)" }, g);
        }
        sv("line", { x1: cx, x2: cx + k * cur, y1: cy, y2: cy, stroke: "var(--w-hl)", "stroke-width": 1.6 }, g);
        sv("circle", { cx, cy, r: 2.2, fill: "var(--w-hl)" }, g);
        sv("text", { x: cx + k * cur / 2, y: cy - 5, "text-anchor": "middle", class: "bb-l", fill: "var(--w-hl)", stroke: "var(--w-on-acc)", "stroke-width": 3, "paint-order": "stroke", text: "r" }, g);
        // the voxels that give Σ_matrix (her request of 2026-12-17): beyond 0.3 mm from the center, in teal
        const rm = k * 0.3;
        sv("path", { d: `M${L0},${T0}h${W0}v${W0}h${-W0}Z M${cx - rm},${cy} a${rm},${rm} 0 1,0 ${2 * rm},0 a${rm},${rm} 0 1,0 ${-2 * rm},0 Z`, "fill-rule": "evenodd", fill: "rgba(42,125,111,.55)" }, g);
        sv("circle", { cx, cy, r: rm, fill: "none", stroke: "#2A7D6F", "stroke-width": 1.2, "stroke-dasharray": "4 3" }, g);
        sv("rect", { x: L0, y: T0, width: W0, height: W0, fill: "none", stroke: "var(--w-line2)" }, gP);
        for (const v of [-0.3, 0, 0.3]) {
          const xx = cx + k * v, yy = cy - k * v;
          sv("line", { x1: xx, x2: xx, y1: T0 + W0, y2: T0 + W0 + 4, stroke: "var(--w-muted)" }, gP);
          sv("text", { x: xx, y: T0 + W0 + 15, "text-anchor": "middle", class: "cr-tk", text: v.toFixed(1) }, gP);
          sv("line", { x1: L0 - 4, x2: L0, y1: yy, y2: yy, stroke: "var(--w-muted)" }, gP);
          sv("text", { x: L0 - 6, y: yy + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, gP);
        }
        sv("text", { x: cx, y: T0 + W0 + 32, "text-anchor": "middle", class: "cr-ax", text: "x (mm)" }, gP);
        sv("text", { x: 10, y: cy, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 10 ${cy})`, text: "z (mm)" }, gP);
      };
      one(gA, "bb-schA", "shell"); one(gB, "bb-schB", "ball");
      const dS = is > 0 && is <= built ? 1000 * (c.sums[ex][is] - c.sums[ex][is - 1]) : null;
      capP.innerHTML = `r = <b>${cur.toFixed(2)} mm</b> · <b style="color:var(--w-blue)">${P[ip].toFixed(2)}</b> cm⁻¹ · ` +
        (is <= built ? `<b style="color:${SC}">${(1000 * c.sums[ex][is]).toFixed(2)}</b> × 10⁻³ mm³·cm⁻¹` + (dS != null ? ` (this shell: ${dS >= 0 ? "+" : "−"}${Math.abs(dS).toFixed(2)})` : "") : `<span style="color:${SC}">not added up yet</span>`);
    }
    const toS = (ev) => { const r = gS.getBoundingClientRect(), x = (ev.clientX - r.left) * VW / r.width; return Math.max(0.02, Math.min(0.3, Math.round(100 * 0.3 * (x - PL) / (PR - PL)) / 100)); };
    // the bar moves at any time; once the question is answered, where it stops is the radius of the sum
    const setR = (ev) => { cur = toS(ev); if (st.q4 != null) rs = cur; draw(); };
    gS.addEventListener("pointerdown", (ev) => { dragS = true; gS.setPointerCapture(ev.pointerId); setR(ev); });
    gS.addEventListener("pointermove", (ev) => { if (dragS) setR(ev); });
    gS.addEventListener("pointerup", () => { dragS = false; });

    if (st.q4 != null) ctl.style.display = "";
    ready = true;
    draw();
    next(right, 2);
  }

  // ======================================================================== 4. from S to water: the amount is sure, the concentration is not
  // (her remarks of 2026-12-17: "the best fit of what?"; "let the student do the calculation rather than hand him his
  // answer to the referee"): the formulas with symbols only; the student computes for the d of his fit, then for a
  // grain 20 % larger, compares, then computes the concentration at the two ends of his b ± 10 µm and chooses what to
  // write to the referee. Each box is checked; the page never shows a result he has not typed.
  {
    const p = panes[3];
    const RW = 1.0, RM = 3.0;                                  // g/cm³: ρ_water, ρ_matrix (as module 5)
    const bY = Math.round(c.b), dFit = (b) => fitTable(b / 1000).best.d;
    const calc = (S, d) => {
      const V = Math.PI / 6 * d ** 3, sig = bg + S / V, f = (sig - c.sigma_clast) / c.sigma_water;
      return { V, sig, f, w: 100 * f * RW / RM, ug: 1000 * f * V * RW };      // f V: mm³ of water, 1 mg each
    };
    st.n4 = st.n4 || {};
    const td = todo(p, "");
    const def = el("div", { class: "bb-def" }, p);
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    const gG = sv("svg", { viewBox: "0 0 420 200", class: "cr-svg" }, left);
    el("div", { class: "eb-cap", html: "The same S in two grains: the one of your fit, and one 20 % larger. Each turns blue once you have computed its concentration: the bluer, the more water per gram." }, left);
    const mine = el("div", { class: "sb-tbl" }, left);
    const boxes = el("div", { class: "eb-side" }, right);
    let S = null, dA = null, dB = null, built = false, q5made = false, q7made = false;
    // a box for a number: checked against the value computed from what is on the page (3 % for the rounding)
    function numBox(parent, key, label, unit, want, hint, then) {
      const r = el("div", { class: "bb-num" }, parent);
      el("span", { class: "bb-num-l", html: label }, r);
      const i = el("input", { type: "text", inputmode: "decimal", value: st.n4[key] != null ? String(st.n4[key]) : "" }, r);
      el("span", { class: "bb-num-u", html: unit }, r);
      const b = el("button", { class: "bp-seg", type: "button", text: "Check" }, r);
      const fb = el("div", { class: "eb-fb" }, parent);
      const ok = () => st.n4[key + "_ok"];
      const check = (silent) => {
        const v = parseFloat(String(i.value).replace(",", "."));
        if (!isFinite(v)) { if (!silent) { fb.className = "eb-fb no"; fb.innerHTML = "Type a number."; } return; }
        st.n4[key] = v;
        if (Math.abs(v - want()) <= 0.03 * Math.abs(want()) + 1e-9) {
          st.n4[key + "_ok"] = true; fb.className = "eb-fb ok"; fb.innerHTML = "✓"; i.disabled = true; b.style.display = "none";
          save(); if (then) then();
        } else if (!silent) { st.n4[key + "_ok"] = false; save(); fb.className = "eb-fb no"; fb.innerHTML = "Not yet. " + hint(); }
      };
      b.onclick = () => check(false);
      i.onkeydown = (ev) => { if (ev.key === "Enter") check(false); };
      if (ok()) check(true);
      return r;
    }
    const sec = (head) => { const s_ = el("div", { class: "eb-side bb-sec" }, boxes); el("div", { class: "bb-sec-h", html: head }, s_); return s_; };
    function drawGrains() {
      gG.innerHTML = "";
      const k = 60 / 0.11, ref = calc(S, dA);
      [[dA, "A", "a"], [dB, "B", "b"]].forEach(([d, name, kk], j) => {
        const cx = 105 + 210 * j, cy = 88, done = st.n4["w" + kk + "_ok"];
        sv("rect", { x: cx - 100, y: 6, width: 200, height: 188, fill: "#5A534C", rx: 4 }, gG);
        const a = calc(S, d), t = done ? Math.max(0.08, Math.min(1, a.w / (1.6 * ref.w))) : 0;
        sv("circle", { cx, cy, r: k * d / 2, fill: done ? `rgba(70,140,230,${t.toFixed(2)})` : "#8A847C", stroke: "#fff", "stroke-width": 1.5 }, gG);
        sv("text", { x: cx, y: cy + 5, "text-anchor": "middle", style: "fill:#fff;font-size:14px;font-weight:600", text: name }, gG);
        sv("line", { x1: cx - k * d / 2, x2: cx + k * d / 2, y1: 166, y2: 166, stroke: "#fff" }, gG);
        for (const x of [cx - k * d / 2, cx + k * d / 2]) sv("line", { x1: x, x2: x, y1: 161, y2: 171, stroke: "#fff" }, gG);
        sv("text", { x: cx, y: 186, "text-anchor": "middle", style: "fill:#fff;font-size:12px", text: `d = ${d.toFixed(3)} mm` }, gG);
      });
    }
    function drawMine() {
      const v = (k) => st.n4[k + "_ok"] ? `<b>${st.n4[k]}</b>` : "…";
      mine.innerHTML = `<table><tr><th>grain</th><th>d (mm)</th><th>V (10⁻³ mm³)</th><th>Σ<sub>grain</sub> (cm⁻¹)</th><th>water, % by mass</th><th>water, mass (µg)</th></tr>` +
        `<tr><td>A</td><td>${dA.toFixed(3)}</td><td>${v("Va")}</td><td>${v("sa")}</td><td style="color:#E8590C">${v("wa")}</td><td style="color:var(--w-blue2)">${v("ma")}</td></tr>` +
        `<tr><td>B</td><td>${dB.toFixed(3)}</td><td>${v("Vb")}</td><td>${v("sb")}</td><td style="color:#E8590C">${v("wb")}</td><td style="color:var(--w-blue2)">${v("mb")}</td></tr></table>` +
        `<div class="st-note">Your numbers: only what you computed is written here.</div>`;
    }
    const refresh = () => { drawGrains(); drawMine(); drawTodo(); };
    function drawTodo() {
      const a = ["Va", "sa", "wa", "ma"].every((k) => st.n4[k + "_ok"]), b = ["Vb", "sb", "wb", "mb"].every((k) => st.n4[k + "_ok"]);
      const e = st.n4.wlo_ok && st.n4.whi_ok;
      td.lastChild.innerHTML = `Step 3: you measured <b>S = ${(1000 * S).toFixed(2)} × 10⁻³ mm³·cm⁻¹</b>, and the blur does not change it. <b>Turn it into water</b>: the <b>mass of water</b> in the grain, and its <b>concentration</b> (% of the mass). Both need the size d of the grain, which the blur hides. Compute with the formulas below (the <b>Calculator</b> tab on the edge of the page helps).` +
        `<div>${a ? "✓" : "○"} <b>1. Grain A</b>, the d of your fit in step 2: compute V, Σ<sub>grain</sub>, the % by mass and the mass of water.</div>` +
        `<div>${b ? "✓" : "○"} <b>2. Grain B</b>, 20 % larger: the same four numbers.</div>` +
        `<div>${st.q5 != null ? "✓" : "○"} <b>3. Compare</b> A and B in your table, and answer.</div>` +
        `<div>${e && st.q7 != null ? "✓" : "○"} <b>4. Your error bar:</b> your b is known to ± 10 µm; compute the concentration at both ends, then choose what to write to the referee.</div>`;
    }
    function build() {
      S = Math.round(1e5 * st.S) / 1e5;                            // the S shown, to the digit shown
      dA = dFit(bY); dB = Math.round(1.2 * dA / 0.005) * 0.005;
      def.innerHTML = `<div class="bb-def-h">From S to water: the formulas</div>` +
        `<div><b>Volume</b> of a ball of diameter d: <span class="wm-eq" style="display:inline">V = πd³/6</span>.</div>` +
        `<div><b>Σ of the grain.</b> S is what the grain adds above the rock, times its volume: S = (Σ<sub>grain</sub> − Σ<sub>matrix</sub>) × V, so <span class="wm-eq" style="display:inline">Σ<sub>grain</sub> = Σ<sub>matrix</sub> + S / V</span>.</div>` +
        `<div><b>Concentration</b> (module 5): the share of water in its volume <span class="wm-eq" style="display:inline">f = (Σ<sub>grain</sub> − Σ<sub>clast</sub>) / Σ<sub>water</sub></span>; by mass <span class="wm-eq" style="display:inline">f × ρ<sub>water</sub> / ρ<sub>matrix</sub></span>, × 100 for a %.</div>` +
        `<div><b>Mass of water:</b> its volume f × V, times ρ<sub>water</sub> = 1 mg per mm³: <span class="wm-eq" style="display:inline">m = f × V × ρ<sub>water</sub></span>.</div>` +
        `<div class="su-why">Your numbers: S = ${(1000 * S).toFixed(2)} × 10⁻³ mm³·cm⁻¹ (step 3) · Σ<sub>matrix</sub> = ${bg.toFixed(2)} cm⁻¹ (the rock around, step 3) · Σ<sub>clast</sub> = ${c.sigma_clast.toFixed(2)} cm⁻¹ (a dry grain) · Σ<sub>water</sub> = ${c.sigma_water.toFixed(2)} cm⁻¹ · ρ<sub>water</sub> = ${RW.toFixed(1)} g/cm³, ρ<sub>matrix</sub> = ${RM.toFixed(1)} g/cm³ (module 5).</div>`;
      const four = (kk, d, s_) => {
        const a = () => calc(S, d);
        numBox(s_, "V" + kk, "V = πd³/6 =", "× 10⁻³ mm³", () => 1000 * a().V, () => `V = π × ${d.toFixed(3)}³ / 6, in mm³; then × 1000 to write it in 10⁻³ mm³.`, refresh);
        numBox(s_, "s" + kk, "Σ<sub>grain</sub> =", "cm⁻¹", () => a().sig, () => `Σ<sub>grain</sub> = Σ<sub>matrix</sub> + S / V: both S and V in units of 10⁻³, so they divide directly.`, refresh);
        numBox(s_, "w" + kk, "water by mass =", "%", () => a().w, () => `First f = (Σ<sub>grain</sub> − Σ<sub>clast</sub>) / Σ<sub>water</sub>, then × ρ<sub>water</sub> / ρ<sub>matrix</sub>, then × 100.`, refresh);
        numBox(s_, "m" + kk, "mass of water m =", "µg", () => a().ug, () => `m = f × V × ρ<sub>water</sub>: f (not in %), V in mm³ (not 10⁻³ mm³), 1 mg per mm³; then 1 mg = 1000 µg.`, () => { refresh(); ask5(); });
      };
      four("a", dA, sec(`1. Grain A: d = ${dA.toFixed(3)} mm, the d your fit of step 2 found with your b = ${bY} µm`));
      four("b", dB, sec(`2. Grain B: d = ${dB.toFixed(3)} mm, 20 % larger`));
      const q5 = sec("3. Compare");
      const e4 = sec(`4. Your error bar`);
      e4.style.display = st.q5 != null ? "" : "none";
      ask5 = () => {
        if (q5made || !["ma", "mb"].every((k) => st.n4[k + "_ok"])) return;
        q5made = true;
        question(q5, "Grain B is 20 % larger than A. In your table, which number hardly changed?", [
          ["The mass of water: the same water, spread in a larger grain. The concentration fell.", true,
            "The same water diluted in more rock. In the formulas: m = f × V = (S − (Σ<sub>clast</sub> − Σ<sub>matrix</sub>) × V) / Σ<sub>water</sub> × ρ<sub>water</sub>: S does almost all of it. The concentration divides by V, which goes as d³: 1.2³ ≈ 1.7."],
          ["The concentration.", false, "Read the % column of your table, A then B: by how much did it change?"],
          ["Both changed by about 20 %, like d.", false, "Read the µg column of your table, A then B: by how much did it change?"],
        ], "q5", () => { e4.style.display = ""; drawTodo(); });
      };
      // 4: b ± 10 µm gives d through the fit of step 2; the student computes the concentration at both ends
      const lo = dFit(bY - 10), hi = dFit(bY + 10);
      el("div", { class: "eb-cap", html: `Your b = ${bY} µm (module 4) is known to about ± 10 µm. The fit of step 2, redone with each end, finds:<br>` +
        `b = ${bY - 10} µm → <b>d = ${lo.toFixed(3)} mm</b> · b = ${bY + 10} µm → <b>d = ${hi.toFixed(3)} mm</b>.` }, e4);
      numBox(e4, "wlo", `water by mass for d = ${lo.toFixed(3)} mm:`, "%", () => calc(S, lo).w, () => "The same chain as for grain A, with this d: V, Σ<sub>grain</sub>, f, then × ρ<sub>water</sub> / ρ<sub>matrix</sub> × 100.", () => { drawTodo(); ask7(); });
      numBox(e4, "whi", `water by mass for d = ${hi.toFixed(3)} mm:`, "%", () => calc(S, hi).w, () => "The same chain as for grain A, with this d: V, Σ<sub>grain</sub>, f, then × ρ<sub>water</sub> / ρ<sub>matrix</sub> × 100.", () => { drawTodo(); ask7(); });
      const q7 = el("div", { class: "eb-side" }, e4);
      ask7 = () => {
        if (q7made || !st.n4.wlo_ok || !st.n4.whi_ok || !st.n4.ma_ok) return;
        q7made = true;
        const w1 = Math.min(st.n4.wlo, st.n4.whi), w2 = Math.max(st.n4.wlo, st.n4.whi);
        question(q7, "What do you write to the referee?", [
          [`"The grain holds ${st.n4.ma} µg of water, whatever the blur. Its concentration is ${st.n4.wa} %, between ${w1} and ${w2} % with the error on b."`, true,
            "The amount rests on S alone, which the blur does not change; the concentration needs d, so it carries the error of b. That is your answer to the objection."],
          [`"Its concentration is ${st.n4.wa} %, exact: S does not depend on the blur."`, false, "S does not, but the concentration divides S by V: which d did you use, and how sure is it?"],
          [`"Nothing can be said: the blur hides the size of the grain."`, false, "Look at the mass column of your table: does it need d?"],
        ], "q7", () => { finish(3); drawTodo(); });
      };
      built = true;
    }
    let ask5 = () => {}, ask7 = () => {};
    function show4() {
      if (st.S == null) { td.lastChild.innerHTML = "Read S in step 3 first: this step starts from it."; def.style.display = two.style.display = "none"; return; }
      def.style.display = two.style.display = "";
      if (!built) build();
      refresh(); ask5(); ask7();
    }
    onShow[3] = show4;
    if (st.q7 != null) finish(3);
    next(right, 3);
  }

  // ======================================================================== 5. like with like
  {
    const p = panes[4];
    recall(p, `Naver <i>et al.</i> measured this kind of grain at ICON, without blur: <b>1.9</b> against <b>0.45</b> cm⁻¹ for the matrix, a ratio of <b>${c.ratio_18.toFixed(2)}</b>, with neutrons of 25 meV, that is <b>λ = 1.8 Å</b>. ODIN's camera takes the whole pulse, mean wavelength ${c.lam_mean.toFixed(1)} Å. Your color test (${c.module_color}): Σ of hydrogen grows with λ faster than that of a dry rock.`, "What is known.");
    todo(p, "Predict, then see.");
    const two = el("div", { class: "eb-two" }, p);
    const left = el("div", {}, two), right = el("div", { class: "eb-side" }, two);
    const svR = sv("svg", { viewBox: "0 0 520 250", class: "cr-svg" }, left);
    const cap = el("div", { class: "eb-cap" }, left);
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
  if (st.q3 != null) finish(1);
  if (st.rs != null && (st.eb || 0) >= 60) finish(2);
  if (st.q6 != null) finish(4);
  show(0);
  steadyTabs(body, 5, show, () => { const k = cur; return () => show(k); });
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
