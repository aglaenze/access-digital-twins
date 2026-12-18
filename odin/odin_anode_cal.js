// The calibration bench of the anode modules (experiments/anode_reduction, module 4, kit.cal_bench): the student's own
// standards. A · Σ(λ) of the four standard bars (and the reference bar, dashed); for the edge chosen, the two bands
// where its height is read (Σ just below the edge minus Σ just above it). B · the four heights against the reduction
// degree weighed: the student drags a line through them (two handles), compares it with the least-squares line, then
// reads the reduction degree of the reference bar where its height meets the line. Model state: per edge {a, b (the
// student's line), fit (shown), rref (read)}.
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
  if (attrs && attrs.class && attrs.fill) e.style.fill = attrs.fill;      // (a class sets fill: the color given wins)
  if (parent) parent.appendChild(e);
  return e;
}
const STD = ["std0", "std11", "std52", "std92"];
const SC = { std0: "#2166AC", std11: "#4BA3C7", std52: "#E08356", std92: "#B2182B" };

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ edge: c.use[0], lines: {} }, model.get("state") || {});
  const save = () => { model.set("state", JSON.parse(JSON.stringify(st))); model.save_changes(); };
  root.classList.add("stl", "an");
  el("div", { class: "stl-k", text: "Calibrate on your standards · then read the reference bar" }, root);
  const tabs = el("div", { class: "stl-tab" }, root);
  const tb = c.edges.map((e) => { const b = el("button", { class: "stl-seg", text: `${e.k}${c.use.includes(e.k) ? "" : " (not used by the method)"}` }, tabs); b.onclick = () => { st.edge = e.k; save(); draw(); }; b._k = e.k; return b; });
  const grid = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your standards, and where the height of the edge is read" }, pA);
  const gA = sv("svg", { viewBox: "0 0 470 304", class: "stl-svg" }, pA);
  const readA = el("div", { class: "stl-read" }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Height against the reduction degree weighed" }, pB);
  const todo = el("div", { class: "stl-todo" }, pB);
  const gB = sv("svg", { viewBox: "0 0 470 300", class: "stl-svg an-drag" }, pB);
  const rowB = el("div", { class: "stl-row" }, pB);
  const bFit = el("button", { class: "stl-go", text: "Compare with the best line" }, rowB);
  const fb = el("div", { class: "stl-fb" }, pB);
  const sum = el("div", { class: "stl-read" }, root);

  const lam = c.lam;
  const lsq = (k) => { const xs = STD.map((s) => c.r[s]), ys = STD.map((s) => c.H[s][k]); const n = 4, mx = xs.reduce((a, b) => a + b) / n, my = ys.reduce((a, b) => a + b) / n; let sxy = 0, sxx = 0; xs.forEach((x, i) => { sxy += (x - mx) * (ys[i] - my); sxx += (x - mx) ** 2; }); const b = sxy / sxx; return { a: my - b * mx, b }; };
  const line = (k) => st.lines[k] || (st.lines[k] = { a: null, b: null, fit: false, rref: null });

  function drawA() {
    gA.innerHTML = "";
    const k = st.edge, sd = c.sides[k], e = c.edges.find((x) => x.k === k);
    const L = 52, R = 456, T = 26, B = 236, x0 = 2.7, x1 = 4.5;
    const all = STD.concat(["ref"]).flatMap((s) => c.spec[s].s.filter((v) => v != null));
    const y0 = Math.min(...all) - 0.02, y1 = Math.max(...all) + 0.02;
    const X = (l) => L + (R - L) * (l - x0) / (x1 - x0), Y = (v) => B - (B - T) * (v - y0) / (y1 - y0);
    [[sd[0], "var(--w-blue)"], [sd[1], "var(--w-orange)"]].forEach(([b, col]) => sv("rect", { x: X(b[0]), y: T, width: X(b[1]) - X(b[0]), height: B - T, fill: col, opacity: 0.16 }, gA));
    sv("line", { x1: X(e.lam), x2: X(e.lam), y1: T, y2: B, stroke: "var(--w-text2)", "stroke-dasharray": "3 3" }, gA);
    sv("text", { x: X(e.lam), y: T - 8, "text-anchor": "middle", class: "stl-t", text: k }, gA);
    for (let l = 2.8; l <= 4.41; l += 0.2) sv("text", { x: X(l), y: B + 16, "text-anchor": "middle", class: "stl-tk", text: l.toFixed(1) }, gA);
    const stp = 0.1;
    for (let v = Math.ceil(y0 / stp) * stp; v <= y1; v += stp) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, gA); sv("text", { x: L - 4, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: v.toFixed(1) }, gA); }
    sv("line", { x1: L, x2: R, y1: B, y2: B, stroke: "var(--w-muted)" }, gA);
    sv("line", { x1: L, x2: L, y1: T, y2: B, stroke: "var(--w-muted)" }, gA);
    sv("text", { x: (L + R) / 2, y: B + 34, "text-anchor": "middle", class: "stl-ax", text: "wavelength λ (Å)" }, gA);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: "attenuation Σ (cm⁻¹)" }, gA);
    STD.concat(["ref"]).forEach((s) => {
      const d = lam.map((l, i) => (c.spec[s].s[i] == null ? "" : (i ? "L" : "M") + X(l).toFixed(1) + " " + Y(c.spec[s].s[i]).toFixed(1))).join(" ").replace(/^ L/, "M");
      sv("path", { d, fill: "none", stroke: s === "ref" ? "var(--w-text)" : SC[s], "stroke-width": s === "ref" ? 1.8 : 1.2, "stroke-dasharray": s === "ref" ? "5 3" : "none" }, gA);
    });
    const lg = STD.map((s) => [`${Math.round(100 * c.r[s])} %`, SC[s]]).concat([["reference bar", "var(--w-text)"]]);
    lg.forEach(([t, col], i) => { sv("line", { x1: L + i * 76, x2: L + 18 + i * 76, y1: B + 56, y2: B + 56, stroke: col, "stroke-width": 2 }, gA); sv("text", { x: L + 22 + i * 76, y: B + 60, class: "stl-t", text: t }, gA); });
    readA.innerHTML = `Height of ${k}: h = (mean Σ in the blue band, ${sd[0][0]} to ${sd[0][1]} Å) − (mean Σ in the orange band, ${sd[1][0]} to ${sd[1][1]} Å). ` +
      STD.map((s) => `<span style="color:${SC[s]}">●</span> ${Math.round(100 * c.r[s])} %: <b>${c.H[s][k].toFixed(3)}</b>`).join(" · ") + ` cm⁻¹ · reference bar: <b>${c.H.ref[k].toFixed(3)}</b> cm⁻¹`;
  }

  // B: the plot of h against r
  const L = 62, R = 452, T = 14, B = 236;
  let geo = null;
  function drawB() {
    gB.innerHTML = "";
    const k = st.edge, ln = line(k), best = lsq(k);
    const hs = STD.map((s) => c.H[s][k]).concat([c.H.ref[k]]);
    let y0 = Math.min(...hs, best.a, best.a + best.b), y1 = Math.max(...hs, best.a, best.a + best.b);
    const pad = 0.15 * (y1 - y0 + 0.02); y0 -= pad; y1 += pad;
    const X = (r) => L + (R - L) * r, Y = (h) => B - (B - T) * (h - y0) / (y1 - y0), Hof = (py) => y0 + (B - py) * (y1 - y0) / (B - T), Rof = (px) => (px - L) / (R - L);
    geo = { X, Y, Hof, Rof };
    if (ln.a == null) { ln.a = (y0 + y1) / 2; ln.b = 0; }
    for (let r = 0; r <= 1.001; r += 0.2) { sv("line", { x1: X(r), x2: X(r), y1: T, y2: B, stroke: "var(--w-grid)" }, gB); sv("text", { x: X(r), y: B + 16, "text-anchor": "middle", class: "stl-tk", text: Math.round(100 * r) }, gB); }
    const span = y1 - y0, stp = span > 0.3 ? 0.1 : (span > 0.12 ? 0.05 : 0.02);
    for (let v = Math.ceil(y0 / stp) * stp; v <= y1; v += stp) { sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-grid)" }, gB); sv("text", { x: L - 4, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: v.toFixed(2) }, gB); }
    sv("line", { x1: L, x2: R, y1: B, y2: B, stroke: "var(--w-muted)" }, gB);
    sv("line", { x1: L, x2: L, y1: T, y2: B, stroke: "var(--w-muted)" }, gB);
    sv("text", { x: (L + R) / 2, y: B + 34, "text-anchor": "middle", class: "stl-ax", text: "reduction degree r, from the weighing (%)" }, gB);
    sv("text", { x: 14, y: (T + B) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 14 ${(T + B) / 2})`, text: `height of ${k}, h (cm⁻¹)` }, gB);
    STD.forEach((s) => {
      const x = X(c.r[s]), y = Y(c.H[s][k]), e = c.E[s][k] * (B - T) / (y1 - y0);
      sv("line", { x1: x, x2: x, y1: y - e, y2: y + e, stroke: SC[s], "stroke-width": 1.5 }, gB);
      sv("circle", { cx: x, cy: y, r: 5, fill: SC[s] }, gB);
    });
    if (ln.fit) sv("line", { x1: X(0), x2: X(1), y1: Y(best.a), y2: Y(best.a + best.b), stroke: "var(--w-green)", "stroke-width": 2 }, gB);
    sv("line", { x1: X(0), x2: X(1), y1: Y(ln.a), y2: Y(ln.a + ln.b), stroke: "var(--w-red)", "stroke-width": 2, "stroke-dasharray": ln.fit ? "6 4" : "none" }, gB);
    [[0, ln.a], [1, ln.a + ln.b]].forEach(([r, h], i) => sv("circle", { cx: X(r), cy: Y(h), r: 8, fill: "var(--w-red)", opacity: 0.85, class: "an-h", "data-h": i }, gB));
    if (ln.fit) {
      const hr = c.H.ref[k];
      sv("line", { x1: L, x2: R, y1: Y(hr), y2: Y(hr), stroke: "var(--w-text)", "stroke-dasharray": "5 3" }, gB);
      sv("text", { x: R - 2, y: Y(hr) - 4, "text-anchor": "end", class: "stl-t", text: `reference bar: h = ${hr.toFixed(3)} cm⁻¹` }, gB);
      if (ln.rref != null) {
        sv("line", { x1: X(ln.rref), x2: X(ln.rref), y1: T, y2: B, stroke: "var(--w-hl)", "stroke-width": 2 }, gB);
        sv("text", { x: X(ln.rref) + 4, y: B - 6, class: "stl-t", fill: "var(--w-hl)", text: `r = ${(100 * ln.rref).toFixed(1)} %` }, gB);
      }
    }
    // feedback and next step
    const ssq = (a, b) => 1e4 * STD.reduce((t, s) => t + (c.H[s][k] - a - b * c.r[s]) ** 2, 0);
    if (!ln.fit) {
      todo.innerHTML = "<b>Drag the two red handles</b> (at r = 0 and r = 100 %) until the line passes through your four standards. Then compare.";
      fb.innerHTML = "";
    } else if (ln.rref == null) {
      todo.innerHTML = "Now the reference bar: its height is the dashed line. <b>Click on the plot</b> at the reduction degree where it meets the green line.";
    } else {
      const rt = (c.H.ref[k] - best.a) / best.b, ok = Math.abs(ln.rref - rt) < 0.02;
      todo.innerHTML = c.use.every((u) => line(u).rref != null) ? "Both edges of the method are read: their mean is below. Try the two other edges too." : "Now do the same with the other edge of the method (tabs above).";
      fb.className = "stl-fb " + (ok ? "ok" : "no");
      fb.innerHTML = ok ? `Read on the plot: r ≈ <b>${(100 * ln.rref).toFixed(0)} %</b>. The same with the numbers: r = (h − a) / b, with h, a and b of this edge (below the plot).`
        : `Not where the dashed line meets the green line: look again where they cross, and click there.`;
    }
    if (ln.fit && ln.rref == null) {
      const mine = ssq(ln.a, ln.b), bst = ssq(best.a, best.b);
      fb.className = "stl-fb " + (mine < 2 * bst + 0.5 ? "ok" : "no");
      fb.innerHTML = `Green: the best line. Of all the lines, it makes the sum over the four standards of (h − a − b r)², the squared vertical distances, the smallest (least squares): <b>${bst.toFixed(2)}</b> × 10⁻⁴ cm⁻² (your red line: ${mine.toFixed(2)}).`;
    }
    bFit.disabled = ln.fit;
    sum.innerHTML = `<b>What you read for the reference bar</b> · ` + c.edges.map((e) => `${e.k}: ${line(e.k).rref != null ? "≈ " + (100 * line(e.k).rref).toFixed(0) + " %" : "?"}`).join(" · ") +
      (ln.fit ? `<br>The best line of ${k}: <b>a = ${best.a.toFixed(4)}</b> cm⁻¹, <b>b = ${best.b.toFixed(4)}</b> cm⁻¹ (h = a + b r, r as a fraction); the reference bar: <b>h = ${c.H.ref[k].toFixed(4)}</b> cm⁻¹.` : "");
  }
  let drag = null;
  const pt = (ev) => { const b = gB.getBoundingClientRect(); return [(ev.clientX - b.left) * 470 / b.width, (ev.clientY - b.top) * 300 / b.height]; };
  gB.addEventListener("pointerdown", (ev) => {
    const t = ev.target;
    if (t.classList && t.classList.contains("an-h") && !line(st.edge).fit) { drag = +t.getAttribute("data-h"); gB.setPointerCapture(ev.pointerId); return; }
    const ln = line(st.edge);
    if (ln.fit && ln.rref == null || (ln.fit && ln.rref != null)) {
      const [px] = pt(ev); const r = geo.Rof(px);
      if (r >= 0 && r <= 1) { ln.rref = r; save(); drawB(); }
    }
  });
  gB.addEventListener("pointermove", (ev) => {
    if (drag == null) return;
    const ln = line(st.edge), [, py] = pt(ev), h = geo.Hof(py);
    if (drag === 0) { const h1 = ln.a + ln.b; ln.a = h; ln.b = h1 - h; } else ln.b = h - ln.a;
    drawB();
  });
  gB.addEventListener("pointerup", () => { if (drag != null) { drag = null; save(); } });
  bFit.onclick = () => { line(st.edge).fit = true; save(); drawB(); };
  function draw() { tb.forEach((b) => b.classList.toggle("on", b._k === st.edge)); drawA(); drawB(); }
  draw();
}
if (typeof window !== "undefined" && !window.__twinSvgCap) {
  window.__twinSvgCap = true;
  const capSvg = (s) => {
    if (s.dataset.capped || s.getAttribute("preserveAspectRatio") === "none" || s.getAttribute("width")) return;
    const w = parseFloat((s.getAttribute("viewBox") || "").split(/[ ,]+/)[2]);
    const cs = getComputedStyle(s);
    if (!w || cs.maxWidth !== "none" || cs.position === "absolute") return;
    s.dataset.capped = "1";
    s.style.maxWidth = Math.round(1.0 * w) + "px";
    s.style.marginLeft = s.style.marginRight = "auto";
  };
  const scan = (n) => { if (n.nodeType !== 1) return; if (n.matches("svg[viewBox]")) capSvg(n); n.querySelectorAll("svg[viewBox]").forEach(capSvg); };
  const start = () => { scan(document.body); new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true }); };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
}

export default { render };
