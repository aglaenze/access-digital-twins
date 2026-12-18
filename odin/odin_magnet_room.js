// The polarized room of the magnet modules (experiments/magnet_field, module 3, kit.pol_room). ODIN is set for the
// series (natural pulse, pinhole 20 mm, polarizer and analyzer in); the student chooses the rotation of the sample and
// the exposure, and measures P0 without the sample (2 images) or the polarization matrix (18 images). Python counts in
// a thread and pushes the progress in "result": busy, k, of, have {p0, m0, m90}, P0, files, error. The 18 images are
// drawn as a grid (6 spins in × 3 analyzers) that fills as they come.
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}
const SPINS = ["+x", "−x", "+y", "−y", "+z", "−z"];

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ rot: 0, t: c.t, what: null, used: 0 }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl", "mg");
  el("div", { class: "stl-k", text: "The polarized room · ODIN with its polarizer and analyzer" }, root);
  const grid = el("div", { class: "stl-two mg-wideleft" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Settings and measurements" }, pA);
  el("div", { class: "stl-cap", html: "Set by Maja for the whole series: natural pulse, pinhole 20 mm, the Timepix3 camera (16 wavelengths from 1.6 to 5.9 Å in every image), polarizer and analyzer in." }, pA);
  const rowR = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "sample turned by" }, rowR);
  const rb = [[0, "0° (front view)"], [90, "90° (side view, for module 5)"]].map(([v, t]) => { const b = el("button", { class: "stl-seg", text: t }, rowR); b.onclick = () => { st.rot = v; save(); draw(); }; b._v = v; return b; });
  const rowT = el("div", { class: "stl-row" }, pA);
  el("span", { class: "stl-l", text: "each image" }, rowT);
  const tb = [[30, "30 s (a quick look)"], [150, "150 s (as at RADEN)"]].map(([v, t]) => { const b = el("button", { class: "stl-seg", text: t }, rowT); b.onclick = () => { st.t = v; save(); draw(); }; b._v = v; return b; });
  const rowB = el("div", { class: "stl-row" }, pA);
  const b0 = el("button", { class: "stl-go", text: "▶ Without the sample: P0 (2 images)" }, rowB);
  const b1 = el("button", { class: "stl-go", text: "▶ The polarization matrix (18 images)" }, rowB);
  const prog = el("div", { class: "mg-prog" }, pA);
  const bar = el("div", { class: "mg-bar" }, prog);
  const fb = el("div", { class: "stl-fb" }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The 18 images of the matrix" }, pB);
  const tbl = el("table", { class: "mg-mat mg-18" }, pB);
  const cap = el("div", { class: "stl-cap" }, pB);
  const chk = el("div", { class: "stl-read" }, pB);

  function draw() {
    const r = model.get("result") || {};
    rb.forEach((b) => b.classList.toggle("on", b._v === st.rot));
    tb.forEach((b) => b.classList.toggle("on", b._v === st.t));
    [b0, b1].forEach((b) => { b.disabled = !!r.busy; });
    rb.concat(tb).forEach((b) => { b.disabled = !!r.busy; });
    const k = r.busy ? (r.k || 0) : 0, of = r.of || 18;
    prog.style.display = r.busy ? "" : "none";
    bar.style.width = `${100 * k / of}%`;
    if (r.busy) fb.innerHTML = `Measuring: image ${Math.min(k + 1, of)} of ${of}, ${st.t} s each (a second or two to compute each)...`;
    else if (r.error) { fb.className = "stl-fb no"; fb.innerHTML = r.error; }
    else { fb.className = "stl-fb"; fb.innerHTML = `Beam used in this room: <b>${(st.used / 60).toFixed(1)} min</b>.` + (r.P0 != null ? ` P0 from your two images without the sample: <b>${r.P0.toFixed(3)} ± ${r.dP0.toFixed(3)}</b>.` : ""); }
    // the grid of the 18 images: (spin in, analyzer); lit when measured (the series in progress)
    tbl.innerHTML = "";
    const hr = el("tr", {}, tbl);
    el("th", { html: "analyzer ↓ · spin in →" }, hr);
    SPINS.forEach((s) => el("th", { text: s }, hr));
    ["x", "y", "z"].forEach((a, j) => {
      const row = el("tr", {}, tbl);
      el("th", { text: a }, row);
      SPINS.forEach((s, i) => {
        const n = 6 * j + i;
        const done = r.busy && st.what === "m" ? n < k : (r.have && r.have[`m${st.rot}`]);
        el("td", { class: "mg-cell" + (done ? " got" : "") + (r.busy && st.what === "m" && n === k ? " now" : ""), text: done ? "✓" : "" }, row);
      });
    });
    cap.innerHTML = "Each element P<sub>ij</sub> takes two images: the spin in along +i and along −i, the analyzer along j. 18 images of 150 s: <b>45 min of beam</b>.";
    const h = r.have || {};
    chk.innerHTML = `P0 without the sample ${h.p0 ? "✓" : "—"} · matrix at 0° ${h.m0 ? "✓" : "—"} · matrix at 90° ${h.m90 ? "✓" : "— (module 5)"}`;
  }
  const measure = (what) => {
    st.what = what === "p0" ? "p" : "m";
    st.used += (what === "p0" ? 2 : 18) * st.t;
    save();
    model.send({ do: "measure", what, rot: st.rot, t: st.t });
  };
  b0.onclick = () => measure("p0");
  b1.onclick = () => measure("m");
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
