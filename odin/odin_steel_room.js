// The load room of the steel modules (experiments/steel_strain, module 4, kit.load_room): ODIN set as module 3
// chose (WFM, δ = 0.30 m, pinhole 30 mm, fixed), the student sets the shutter, the place of the specimen and the force
// of the load frame, and counts 60 s; Python counts with the twin (kit.load_room: on_msg "count") and sends back the
// checklist of the series and the files. ctx: F (the design load), fmax, need {kind: n}, t. result: busy, msg,
// counts {kind: n}, files [[file, title, kind, load]], error.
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
const KINDS = ["dark", "open beam", "reference", "loaded"];
const HOW = { "dark": "shutter closed", "open beam": "shutter open, specimen out, 0 kN", "reference": "shutter open, specimen in, 0 kN", "loaded": "shutter open, specimen in, pulled" };

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ shutter: "open", stage: "in", load: 0 }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The load room · ODIN in WFM, δ = 0.30 m, pinhole 30 mm" }, root);
  const grid = el("div", { class: "stl-two stl-wideleft" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The instrument" }, pA);
  const g = sv("svg", { viewBox: "0 0 560 170", class: "stl-svg", style: "max-width:560px" }, pA);
  const r1 = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "shutter" }, r1);
  const sh = { open: el("button", { class: "stl-seg", text: "open" }, r1), closed: el("button", { class: "stl-seg", text: "closed" }, r1) };
  const r2 = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "specimen" }, r2);
  const sg = { in: el("button", { class: "stl-seg", text: "in the beam (x = 0)" }, r2), out: el("button", { class: "stl-seg", text: "out of the beam (x = 500 mm)" }, r2) };
  const r3 = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "load frame" }, r3);
  const ld = el("input", { type: "range", min: "0", max: String(c.fmax), step: "0.05", value: String(st.load), class: "stl-range" }, r3);
  const ln = el("input", { class: "stl-num", type: "number", min: "0", max: String(c.fmax), step: "0.01", value: String(st.load) }, r3);
  el("span", { text: "kN" }, r3);
  const r4 = el("div", { class: "stl-row" }, pA);
  const go = el("button", { class: "stl-go", text: `Count ${c.t} s` }, r4);
  const stat = el("span", { class: "stl-cap" }, r4);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Your series" }, pB);
  const list = el("div", {}, pB);
  const files = el("div", { class: "stl-cap", style: "margin-top:8px;max-height:180px;overflow:auto;font-family:var(--w-mono)" }, pB);

  function drawG() {
    g.innerHTML = "";
    const open = st.shutter === "open", inb = st.stage === "in";
    sv("rect", { x: 10, y: 60, width: 70, height: 50, rx: 6, fill: "var(--w-field)", stroke: "var(--w-line2)" }, g);
    sv("text", { x: 45, y: 90, "text-anchor": "middle", class: "stl-tk", text: "choppers" }, g);
    sv("rect", { x: 120, y: 58, width: 14, height: 54, fill: open ? "var(--w-field)" : "var(--w-text2)", stroke: "var(--w-line2)" }, g);
    sv("text", { x: 127, y: 50, "text-anchor": "middle", class: "stl-tk", text: "shutter" }, g);
    if (open) sv("line", { x1: 80, x2: inb ? 330 : 470, y1: 85, y2: 85, stroke: "var(--w-beam)", "stroke-width": 5, opacity: 0.85 }, g);
    else sv("line", { x1: 80, x2: 120, y1: 85, y2: 85, stroke: "var(--w-beam)", "stroke-width": 5, opacity: 0.85 }, g);
    // the frame on the stage
    const fx = inb ? 330 : 330, fy = inb ? 85 : 30;
    sv("rect", { x: fx - 34, y: fy - 22, width: 68, height: 44, rx: 4, fill: "none", stroke: "var(--w-muted)", "stroke-width": 2 }, g);
    sv("rect", { x: fx - 4, y: fy - 18, width: 8, height: 36, fill: "var(--w-salt)" }, g);
    if (st.load > 0) {
      sv("path", { d: `M${fx - 30} ${fy} l8 -5 l0 10 Z M${fx + 30} ${fy} l-8 -5 l0 10 Z`, fill: "var(--w-orange)" }, g);
    }
    sv("text", { x: fx, y: fy + 38, "text-anchor": "middle", class: "stl-tk", text: `${(+st.load).toFixed(2)} kN` }, g);
    if (open && inb) sv("line", { x1: 334, x2: 470, y1: 85, y2: 85, stroke: "var(--w-beam)", "stroke-width": 4, opacity: 0.6 }, g);
    sv("rect", { x: 470, y: 52, width: 22, height: 66, fill: "var(--w-screen)" }, g);
    sv("text", { x: 481, y: 140, "text-anchor": "middle", class: "stl-tk", text: "Timepix3" }, g);
    sv("text", { x: 330, y: 160, "text-anchor": "middle", class: "stl-tk", text: "sample stage" }, g);
  }
  function kindNow() {
    if (st.shutter === "closed") return "dark";
    if (st.stage === "out") return st.load > 0.05 ? null : "open beam";
    if (st.load < 0.05) return "reference";
    return Math.abs(st.load - c.F) < 0.06 ? "loaded" : null;
  }
  function draw() {
    const r = model.get("result") || {};
    drawG();
    for (const k in sh) sh[k].classList.toggle("on", st.shutter === k);
    for (const k in sg) sg[k].classList.toggle("on", st.stage === k);
    ld.value = String(st.load); if (document.activeElement !== ln) ln.value = (+st.load).toFixed(2);
    const counts = r.counts || {};
    let h = "<table class='stl-tbl'><tr><th>measurement</th><th>how</th><th>counted</th></tr>";
    for (const k of KINDS) {
      const n = Math.min(counts[k] || 0, c.need[k]), ok = n >= c.need[k];
      h += `<tr><td><b>${k}</b></td><td>${k === "loaded" ? `shutter open, specimen in, ${c.F} kN` : HOW[k]}</td><td class="${ok ? "stl-ok" : "stl-no"}">${n} of ${c.need[k]}${ok ? " ✓" : ""}</td></tr>`;
    }
    list.innerHTML = h + "</table>";
    files.innerHTML = (r.files || []).map((f) => `${f[0]}  ${f[1]}`).join("<br>") || "No file yet.";
    const k = kindNow();
    go.disabled = !!r.busy;
    stat.innerHTML = r.busy ? `<b>${r.msg || "counting..."}</b>` : r.error ? `<span class="stl-no">${r.error}</span>`
      : k ? `This count will be: <b>${k}</b>.` : "This count fits none of the four kinds (it will be kept, but left out of the series).";
  }
  sh.open.onclick = () => { st.shutter = "open"; save(); draw(); };
  sh.closed.onclick = () => { st.shutter = "closed"; save(); draw(); };
  sg.in.onclick = () => { st.stage = "in"; save(); draw(); };
  sg.out.onclick = () => { st.stage = "out"; save(); draw(); };
  ld.oninput = () => { st.load = +ld.value; draw(); };
  ld.onchange = save;
  ln.onchange = () => { st.load = Math.max(0, Math.min(c.fmax, +ln.value || 0)); save(); draw(); };
  go.onclick = () => {
    const k = kindNow();
    model.send({ do: "count", shutter: st.shutter, stage: st.stage, load: +st.load, kind: k });
  };
  model.on("change:result", draw);
  draw();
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
