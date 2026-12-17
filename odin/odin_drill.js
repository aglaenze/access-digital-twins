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

// "module N" with the numbers of the page (her remark of 2026-12-15: a page without the first modules numbers them
// again; Python sends ctx.mods = {N: [its number in the page or "", its title]}, kit.mod_refs)
const modRef = (c, n) => { const m = (c.mods || {})[n]; return !m ? `module ${n}` : m[0] ? `module ${m[0]}` : "a module before this page"; };   // (not "an earlier step": a page may start later, her remark of 2026-12-17)
const modT = (c, n) => { const m = (c.mods || {})[n]; return m ? `${modRef(c, n)}, <i>${m[1]}</i>` : `module ${n}`; };

function render({ model, el: root }) {
  const c = model.get("ctx");
  const SEEN = {}, CUR = {}, VERDICT = {};      // per card: the slices opened, the one shown, the verdict given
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

  // her remark of 2026-12-15 on panel B: not clear, and the text was cut. The ruler and the five slices are drawn at
  // their own size (no scaling of the fonts), with their axes, their thresholds named and their colors said
  const TX = (extra) => Object.assign({ style: "font: 11.5px var(--w-font)", fill: "var(--w-text)" }, extra);
  function drawDetail() {
    det.innerHTML = "";
    const cs = model.get("cards") || [], s = model.get("sel");
    if (s == null || !cs[s]) { el("div", { class: "st-note", html: "Choose a card on the map." }, det); return; }
    const k = cs[s], rr = k.sigma / k.matrix;
    const head = el("div", { class: "dt-head" }, det);
    if (k.png) el("img", { src: "data:image/png;base64," + k.png, class: "dt-img" }, head);
    el("div", { html: `<b>Card ${s + 1}</b><br>x ${k.x.toFixed(2)} · y ${k.y.toFixed(2)} · z ${k.z.toFixed(2)} mm<br>Σ ${k.sigma.toFixed(2)} · matrix ${k.matrix.toFixed(2)} cm⁻¹<br>ratio Σ / Σ<sub>matrix</sub> <b style="color:${colOf(rr)};font-size:18px">${rr.toFixed(2)}</b>` }, head);
    // the ruler of module 4: where the ratio of the card falls
    el("div", { class: "bp-h dt-h2", html: `The ratio of the card on the ruler of ${modT(c, 4)}` }, det);
    const svR = sv("svg", { viewBox: "0 0 420 84", class: "cr-svg dt-fix" }, det);
    const L = 16, R = 404, Xr = (v) => L + (R - L) * (Math.min(6, Math.max(0, v))) / 6;
    sv("rect", { x: Xr(0), y: 22, width: Xr(1.8) - Xr(0), height: 14, fill: "rgba(123,216,143,.28)" }, svR);
    sv("rect", { x: Xr(1.8), y: 22, width: Xr(3) - Xr(1.8), height: 14, fill: "rgba(150,150,150,.18)" }, svR);
    sv("rect", { x: Xr(3), y: 22, width: Xr(6) - Xr(3), height: 14, fill: "rgba(79,163,224,.28)" }, svR);
    sv("text", TX({ x: Xr(0) + 2, y: 16, text: "dry: 1.8 or less" }), svR);
    sv("text", TX({ x: Xr(2.4), y: 16, "text-anchor": "middle", text: "unsure" }), svR);
    sv("text", TX({ x: Xr(3) + 2, y: 16, text: "hydrogen: 3 or more" }), svR);
    sv("line", { x1: L, x2: R, y1: 36, y2: 36, stroke: "var(--w-muted)" }, svR);
    for (let v = 0; v <= 6; v++) sv("text", TX({ x: Xr(v), y: 62, "text-anchor": "middle", fill: "var(--w-muted)", text: v }), svR);
    sv("text", TX({ x: (L + R) / 2, y: 78, "text-anchor": "middle", fill: "var(--w-muted)", text: "ratio Σ / Σ matrix" }), svR);
    sv("path", { d: `M ${Xr(rr)} 37 l -6 10 h 12 z`, fill: colOf(rr) }, svR);
    sv("text", TX({ x: Xr(rr) + (rr > 5 ? -9 : 9), y: 47, "text-anchor": rr > 5 ? "end" : "start", style: "font: 600 11.5px var(--w-font)", fill: colOf(rr), text: `card ${s + 1}: ${rr.toFixed(2)}` }), svR);
    // the five slices
    const t3 = el("div", { class: "dt-three" }, det);
    el("div", { class: "bp-h dt-h2", text: "Is it in the slices next to it? (a clast is, a speck of noise is not)" }, t3);
    const chk = k.check;
    const dy = k.check_dy || c.dy_mm;
    if (!chk || !k.check_png) {   // (a card checked before 2026-12-17 has no pictures: opened again)
      const b = el("button", { class: "nt-b on", text: `Open the slices above and below the card (every ${Math.round(dy * 1000)} µm)` }, t3);
      b.onclick = () => { model.set("request", { kind: "check", i: s, n: Date.now() }); model.save_changes(); b.disabled = true; b.textContent = "Rebuilding the slices..."; };
      el("div", { class: "st-note", text: "An H-rich region (55 µm or more) is still bright one slice up and one slice down; a speck of noise falls back to the matrix on at least one side. Walk through the slices and judge." }, t3);
    } else {
      // her request of 2026-12-17 (panel B not interactive enough): the student walks through the five slices himself,
      // each one he opens adds its bar, then he gives his verdict
      const rs = chk.map((v) => v / k.matrix), n = rs.length, mid = (n - 1) / 2;
      const seen = (SEEN[s] = SEEN[s] || new Set([mid]));
      const cur = (CUR[s] = CUR[s] != null ? CUR[s] : mid);
      const labs = n === 5 ? [["2 below", -2], ["1 below", -1], ["the card", 0], ["1 above", 1], ["2 above", 2]] : [["below", -1], ["the card", 0], ["above", 1]];
      const row = el("div", { class: "dt-walk" }, t3);
      // the slice open: its picture with axes, the ball of Measure Σ drawn
      const half = k.check_half || 0.25, vm = k.check_vmax || 2;
      const svI = sv("svg", { viewBox: "0 0 250 236", width: 250, height: 236, class: "dt-slice" }, row);
      const IL = 46, IT = 8, IS = 180;
      if (k.check_png) sv("image", { href: "data:image/png;base64," + k.check_png[cur], x: IL, y: IT, width: IS, height: IS, preserveAspectRatio: "none", style: "image-rendering:pixelated" }, svI);
      sv("rect", { x: IL, y: IT, width: IS, height: IS, fill: "none", stroke: "var(--w-line2)" }, svI);
      const rpx = IS * 0.06 / (2 * half);
      sv("circle", { cx: IL + IS / 2, cy: IT + IS / 2, r: rpx, fill: "none", stroke: "var(--w-hl)", "stroke-width": 1.6 }, svI);
      for (const d of [-half, 0, half]) {
        sv("text", TX({ x: IL + IS * (d + half) / (2 * half), y: IT + IS + 14, "text-anchor": "middle", fill: "var(--w-muted)", text: (k.x + d).toFixed(2) }), svI);
        sv("text", TX({ x: IL - 4, y: IT + IS * (half - d) / (2 * half) + 4, "text-anchor": "end", fill: "var(--w-muted)", text: (k.z + d).toFixed(2) }), svI);
      }
      sv("text", TX({ x: IL + IS / 2, y: IT + IS + 28, "text-anchor": "middle", text: "x (mm)" }), svI);
      sv("text", TX({ x: 10, y: IT + IS / 2, "text-anchor": "middle", transform: `rotate(-90 10 ${IT + IS / 2})`, text: "z, depth (mm)" }), svI);
      const side = el("div", { class: "dt-wside" }, row);
      const yNow = k.y + labs[cur][1] * dy;
      el("div", { html: `<b>${labs[cur][0]}</b>, y = ${yNow.toFixed(2)} mm` + (labs[cur][1] ? ` (${labs[cur][1] > 0 ? "+" : "−"}${Math.round(Math.abs(labs[cur][1]) * dy * 1000)} µm)` : "") + `<br><span style="color:var(--w-muted)">Σ in the yellow ball: </span><b style="color:${colOf(rs[cur])}">${chk[cur].toFixed(2)} cm⁻¹, ratio ${rs[cur].toFixed(1)}</b><br><span style="color:var(--w-muted);font-size:12px">colors 0 to ${vm.toFixed(1)} cm⁻¹ (black to white)</span>` }, side);
      const nav = el("div", { class: "dt-nav" }, side);
      const go = (dj) => { const j2 = Math.min(n - 1, Math.max(0, cur + dj)); CUR[s] = j2; seen.add(j2); drawDetail(); };
      const up = el("button", { class: "nt-b on", text: "▲ one slice up" }, nav); up.disabled = cur === n - 1; up.onclick = () => go(1);
      const dn = el("button", { class: "nt-b on", text: "▼ one slice down" }, nav); dn.disabled = cur === 0; dn.onclick = () => go(-1);
      // the bars: only the slices opened
      const s3 = sv("svg", { viewBox: "0 0 420 200", class: "cr-svg dt-fix" }, t3);
      const PL = 44, PR = 340, PT = 12, PB = 140, top = Math.max(4, Math.ceil(Math.max(...rs) + 0.4));
      const Ys = (v) => PB - (PB - PT) * Math.max(0, v) / top;
      for (let v = 0; v <= top; v++) {
        sv("line", { x1: PL, x2: PR, y1: Ys(v), y2: Ys(v), stroke: "var(--w-line2)", "stroke-width": v === 0 ? 1 : 0.5 }, s3);
        sv("text", TX({ x: PL - 6, y: Ys(v) + 4, "text-anchor": "end", fill: "var(--w-muted)", text: v }), s3);
      }
      sv("text", TX({ x: 12, y: (PT + PB) / 2, "text-anchor": "middle", transform: `rotate(-90 12 ${(PT + PB) / 2})`, fill: "var(--w-muted)", text: "Σ / Σ matrix" }), s3);
      const step = (PR - PL) / n;
      rs.forEach((v, jj) => {
        const x = PL + step * (jj + 0.5), col = colOf(v), on = seen.has(jj);
        const g = sv("g", { style: "cursor:pointer" }, s3);
        if (on) {
          sv("rect", { x: x - 17, y: Ys(v), width: 34, height: PB - Ys(v), fill: col, rx: 3, opacity: jj === cur ? 1 : 0.7, stroke: jj === cur ? "var(--w-hl)" : "none", "stroke-width": 2 }, g);
          sv("text", TX({ x, y: Ys(v) - 4, "text-anchor": "middle", style: "font: 600 11.5px var(--w-font)", fill: col, text: v.toFixed(1) }), g);
        } else {
          sv("rect", { x: x - 17, y: PT + 30, width: 34, height: PB - PT - 30, fill: "none", stroke: "var(--w-line2)", "stroke-dasharray": "4 3", rx: 3 }, g);
          sv("text", TX({ x, y: (PT + PB) / 2 + 18, "text-anchor": "middle", fill: "var(--w-muted)", text: "?" }), g);
        }
        sv("text", TX({ x, y: PB + 15, "text-anchor": "middle", style: jj === mid ? "font: 600 11.5px var(--w-font)" : "font: 11.5px var(--w-font)", text: labs[jj][0] }), g);
        if (labs[jj][1]) sv("text", TX({ x, y: PB + 29, "text-anchor": "middle", fill: "var(--w-muted)", text: `${labs[jj][1] > 0 ? "+" : "−"}${Math.round(Math.abs(labs[jj][1]) * dy * 1000)} µm` }), g);
        g.onclick = () => { CUR[s] = jj; seen.add(jj); drawDetail(); };
      });
      for (const [v, col, txt] of [[1, "var(--w-muted)", "the matrix: 1"], [3, "var(--w-blue)", "hydrogen: 3"]]) {
        sv("line", { x1: PL, x2: PR, y1: Ys(v), y2: Ys(v), stroke: col, "stroke-dasharray": "5 3", "stroke-width": 1.3 }, s3);
        sv("text", TX({ x: PR + 6, y: Ys(v) + 4, fill: col, text: txt }), s3);
      }
      sv("text", TX({ x: (PL + PR) / 2, y: 194, "text-anchor": "middle", fill: "var(--w-muted)", text: "the slice (height above or below the card)" }), s3);
      // the verdict, once the five are opened
      if (seen.size < n) {
        el("div", { class: "st-note", html: `Open the ${n - seen.size} slice${n - seen.size > 1 ? "s" : ""} still marked <b>?</b> (the arrows, or a click on a bar), then judge the card.` }, t3);
      } else {
        const clast = rs[mid - 1] >= 2 && rs[mid] >= 2 && rs[mid + 1] >= 2;
        const vbox = el("div", { class: "dt-verdict" }, t3);
        el("span", { html: `<b>Your verdict on card ${s + 1}:</b> ` }, vbox);
        const said = VERDICT[s];
        for (const [key, txt] of [["clast", "a clast: bright in the slices around it"], ["speck", "a speck of noise: it falls back on one side"]]) {
          const b = el("button", { class: "nt-b" + (said === key ? " on" : ""), text: txt }, vbox);
          b.onclick = () => { VERDICT[s] = key; drawDetail(); };
        }
        if (said) {
          const ok = (said === "clast") === clast;
          const why = clast ? `the slice of the card and the slices just above and below all read 2 or more (${rs[mid - 1].toFixed(1)}, ${rs[mid].toFixed(1)}, ${rs[mid + 1].toFixed(1)}): a grain at least ${Math.round(2 * dy * 1000)} µm high` : `at least one of the slices just above or below falls below 2 (${rs[mid - 1].toFixed(1)}, ${rs[mid].toFixed(1)}, ${rs[mid + 1].toFixed(1)}): what is bright in one slice only is noise, or a grain too small to drill`;
          el("div", { class: "twq-fb " + (ok ? "twq-ok" : "twq-no"), html: (ok ? "<b>Right:</b> " : "<b>Look again:</b> ") + why + "." + (ok && clast ? " A good target, if its neighbors agree." : "") }, t3);
        }
      }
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
