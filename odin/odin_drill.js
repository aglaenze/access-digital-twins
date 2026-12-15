// The drilling table (kit.drill_table, the game of the meteorite, part 3; her request of 2026-12-11). Left: the face
// of the second piece as the beam sees it (x across, y up), with the student's cards where they were kept, colored by
// their ratio: clusters show at once. Right: the card chosen, its ratio on the ruler of module 4, the five
// slices (Σ in the two slices above and below: a clast is in several, a speck of noise in one; Python measures it on
// request), its bright neighbors within 1 mm, and "Send this target": Python checks it on the piece and answers
// (result); the drill comes down on the map.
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
const colOf = (r) => r >= 3 ? "var(--w-blue)" : r >= 2 ? "var(--w-orange)" : "var(--w-matrix-l)";

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp", "cr", "dt");
  const top = el("div", { class: "cr-top" }, root);
  el("div", { class: "bp-h", text: "The drilling table: choose the target among your cards" }, top);
  const grid = el("div", { class: "dt-grid" }, root);
  const pM = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "A · Your cards on the face of the piece" }, pM);
  const svM = sv("svg", { viewBox: "0 0 300 400", class: "cr-svg dt-map" }, pM);
  el("div", { class: "st-note", html: "The piece seen from the beam (x across, y up; depth z not shown). Each dot is one of your cards, colored by its ratio: <b style='color:var(--w-blue)'>3 and more</b>, <b style='color:var(--w-orange)'>2 to 3</b>, <b style='color:var(--w-matrix-l)'>below 2</b>. Click a dot to choose it." }, pM);
  const pC = el("div", { class: "bp-p" }, grid);
  el("div", { class: "bp-h", text: "B · The card chosen" }, pC);
  const det = el("div", { class: "dt-det" }, pC);
  const res = el("div", { class: "dt-res" }, root);

  const W = c.w_mm, H = c.h_mm, X = (x) => 20 + 260 * (x + W / 2) / W, Y = (y) => 20 + 360 * (H / 2 - y) / H;
  function drawMap() {
    svM.innerHTML = "";
    const cs = model.get("cards") || [], s = model.get("sel"), r = model.get("result") || {};
    sv("rect", { x: X(-W / 2), y: Y(H / 2), width: X(W / 2) - X(-W / 2), height: Y(-H / 2) - Y(H / 2), rx: 10, fill: "#2A2320", stroke: "#6B5A4E", "stroke-width": 2 }, svM);
    for (let v = -6; v <= 6; v += 2) sv("text", { x: 12, y: Y(v) + 3, "text-anchor": "end", class: "cr-tk cr-sm", text: v }, svM);
    for (let v = -4; v <= 4; v += 2) sv("text", { x: X(v), y: 395, "text-anchor": "middle", class: "cr-tk cr-sm", text: v }, svM);
    // 1 mm circles around the selected card: the size of a cluster
    if (s != null && cs[s]) sv("circle", { cx: X(cs[s].x), cy: Y(cs[s].y), r: 260 / W, fill: "none", stroke: "var(--w-hl)", "stroke-dasharray": "4 3", opacity: 0.8 }, svM);
    cs.forEach((k, i) => {
      const rr = k.sigma / k.matrix;
      const g = sv("g", { class: "dt-dot" }, svM);
      sv("circle", { cx: X(k.x), cy: Y(k.y), r: i === s ? 9 : 7, fill: colOf(rr), stroke: i === s ? "var(--w-hl)" : "var(--w-on-acc)", "stroke-width": i === s ? 3 : 1.5 }, g);
      sv("text", { x: X(k.x), y: Y(k.y) + 3.5, "text-anchor": "middle", class: "dt-n", text: i + 1 }, g);
      g.onclick = () => { model.set("sel", i); model.save_changes(); };
    });
    if (!cs.length) sv("text", { x: 150, y: 200, "text-anchor": "middle", class: "bb-l", fill: "var(--w-text)", text: "Keep cards in the slices above" }, svM);
    if (r.x != null) {                            // the drill, come down on the target sent
      const g = sv("g", { class: "dt-drill" + (r.fresh ? " dt-anim" : "") }, svM);
      sv("rect", { x: X(r.x) - 4, y: Y(r.y) - 60, width: 8, height: 50, fill: "var(--w-text)", rx: 2 }, g);
      sv("path", { d: `M ${X(r.x) - 4} ${Y(r.y) - 10} L ${X(r.x)} ${Y(r.y)} L ${X(r.x) + 4} ${Y(r.y) - 10} Z`, fill: "var(--w-text)" }, g);
      sv("circle", { cx: X(r.x), cy: Y(r.y), r: 12, fill: "none", stroke: r.hit ? "var(--w-green)" : "var(--w-red)", "stroke-width": 3, class: "dt-ring" }, svM);
    }
  }

  function bar(svg, x, v, vmax, col, label) {
    const B = 120, T = 14, h = (B - T) * Math.min(1, v / vmax);
    sv("rect", { x: x - 18, y: B - h, width: 36, height: h, fill: col, rx: 3 }, svg);
    sv("text", { x, y: B - h - 4, "text-anchor": "middle", class: "bb-l", fill: col, text: v.toFixed(1) }, svg);
    sv("text", { x, y: B + 15, "text-anchor": "middle", class: "cr-tk", text: label }, svg);
  }
  function drawDetail() {
    det.innerHTML = "";
    const cs = model.get("cards") || [], s = model.get("sel");
    if (s == null || !cs[s]) { el("div", { class: "st-note", html: "Choose a card on the map." }, det); return; }
    const k = cs[s], rr = k.sigma / k.matrix;
    const head = el("div", { class: "dt-head" }, det);
    if (k.png) el("img", { src: "data:image/png;base64," + k.png, class: "dt-img" }, head);
    el("div", { html: `<b>Card ${s + 1}</b><br>x ${k.x.toFixed(2)} · y ${k.y.toFixed(2)} · z ${k.z.toFixed(2)} mm<br>Σ ${k.sigma.toFixed(2)} · matrix ${k.matrix.toFixed(2)} cm⁻¹<br>ratio <b style="color:${colOf(rr)};font-size:18px">${rr.toFixed(2)}</b>` }, head);
    // the ruler of module 4
    const svR = sv("svg", { viewBox: "0 0 420 52", class: "cr-svg dt-rule" }, det);
    const L = 14, R = 406, Xr = (v) => L + (R - L) * (Math.min(6, Math.max(0, v))) / 6;
    sv("rect", { x: Xr(0), y: 12, width: Xr(1.8) - Xr(0), height: 12, fill: "rgba(123,216,143,.25)" }, svR);
    sv("rect", { x: Xr(3), y: 12, width: Xr(6) - Xr(3), height: 12, fill: "rgba(79,163,224,.25)" }, svR);
    sv("text", { x: Xr(0.9), y: 21, "text-anchor": "middle", class: "cr-tk cr-sm", text: "no hydrogen: up to 1.8" }, svR);
    sv("text", { x: Xr(4.5), y: 21, "text-anchor": "middle", class: "cr-tk cr-sm", text: "hydrogen: 3 and more" }, svR);
    for (let v = 0; v <= 6; v++) sv("text", { x: Xr(v), y: 46, "text-anchor": "middle", class: "cr-tk cr-sm", text: v }, svR);
    sv("path", { d: `M ${Xr(rr)} 28 l -6 9 h 12 z`, fill: colOf(rr) }, svR);
    // the five slices
    const t3 = el("div", { class: "dt-three" }, det);
    el("div", { class: "bp-h", text: "Five slices: the card, and two above and below" }, t3);
    const chk = k.check;
    if (!chk) {
      const b = el("button", { class: "nt-b on", text: `Measure Σ also in the slices above and below (steps of ${Math.round(c.dy_mm * 1000)} µm)` }, t3);
      b.onclick = () => { model.set("request", { kind: "check", i: s, n: Date.now() }); model.save_changes(); b.disabled = true; b.textContent = "Measuring..."; };
      el("div", { class: "st-note", text: "An H-rich region (55 µm or more) is still bright one slice up and one slice down; a speck of noise falls back to the matrix on at least one side." }, t3);
    } else {
      const s3 = sv("svg", { viewBox: "0 0 400 140", class: "cr-svg dt-s3" }, t3);
      const vmax = Math.max(6, ...chk.map((v) => v / k.matrix)) * 1.05;
      sv("line", { x1: 20, x2: 390, y1: 120 - 106 * 3 / vmax, y2: 120 - 106 * 3 / vmax, stroke: "var(--w-blue)", "stroke-dasharray": "4 3" }, s3);
      sv("text", { x: 392, y: 116 - 106 * 3 / vmax, "text-anchor": "end", class: "cr-tk cr-sm", fill: "var(--w-blue)", text: "3" }, s3);
      const labs = chk.length === 5 ? ["−2", "−1", "card", "+1", "+2"] : ["below", "card", "above"];
      chk.forEach((v, j) => bar(s3, 50 + 75 * j, v / k.matrix, vmax, colOf(v / k.matrix), labs[j]));
      el("div", { class: "st-note", text: "Slices below (−) and above (+) the card, ratio to its matrix." }, t3);
    }
    // the neighbors
    const nb = cs.map((q, i) => [i, Math.hypot(q.x - k.x, q.y - k.y, q.z - k.z), q.sigma / q.matrix]).filter(([i, d, r]) => i !== s && d <= 1.0 && r >= 2);
    el("div", { class: "st-note", html: nb.length ? `Bright neighbors within 1 mm (yellow circle): ${nb.map(([i, d, r]) => `card ${i + 1} (ratio ${r.toFixed(1)}, ${d.toFixed(2)} mm)`).join(", ")}.` : "No bright card within 1 mm (yellow circle) yet." }, det);
    const send = el("button", { class: "nt-go", text: "⛏ Send this target to the Mars team" }, det);
    send.onclick = () => { model.set("request", { kind: "send", i: s, n: Date.now() }); model.save_changes(); send.disabled = true; send.textContent = "The Mars team checks..."; };
  }
  function drawResult() {
    const r = model.get("result") || {};
    res.innerHTML = r.html || "";
    res.className = "dt-res" + (r.html ? (r.hit ? " twq-fb twq-ok" : " twq-fb twq-no") : "");
  }
  model.on("change:cards", () => { drawMap(); drawDetail(); });
  model.on("change:sel", () => { drawMap(); drawDetail(); });
  model.on("change:result", () => { drawMap(); drawDetail(); drawResult(); });
  drawMap(); drawDetail(); drawResult();
}
export default { render };
