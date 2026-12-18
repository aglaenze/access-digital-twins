// The camera room of the battery modules (experiments/battery_operando, module 2, kit.film_room). ODIN in the natural
// mode with the diffuser; the student sets the camera (pixels, pinhole, exposure), the shutter, the cell (in the beam
// or moved out for the open beam) and the time of the cycle, then takes one image, or films the whole cycle every Δt.
// Python computes the images (a thread) and answers in "result": have (dark, ob, times), setup of the series, files,
// last (the last image, cropped, 0-255), busy, progress, msg, error. Model "state": the controls.
const NS = "http://www.w3.org/2000/svg";
function el(tag, a = {}, p = null) { const e = document.createElement(tag); for (const [k, v] of Object.entries(a)) { if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v); } if (p) p.appendChild(e); return e; }
function sv(tag, a, p) { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(a || {})) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); } if (p) p.appendChild(e); return e; }

function render({ model, el: root }) {
  const c = model.get("ctx");
  const st = Object.assign({ pixels: c.maja.pixels, pinhole: c.maja.pinhole, t: c.maja.t, shutter: "closed", cell: "in", time: 0, dt: c.step }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "The camera room · ODIN in the natural mode, Fyr's cell on its cycler" }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const pL = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · The controls" }, pL);
  const seg = (parent, label, opts, key, fmt) => {
    const r = el("div", { class: "stl-row" }, parent); el("span", { class: "stl-l", text: label }, r);
    const bs = opts.map((v) => { const b = el("button", { class: "stl-seg", text: fmt(v) }, r); b.onclick = () => { st[key] = v; save(); draw(); }; return [v, b]; });
    return () => bs.forEach(([v, b]) => { b.classList.toggle("on", st[key] === v); b.disabled = busy(); });
  };
  el("div", { class: "stl-cap", html: "<b>The camera</b> (set it as you chose in the camera bench above)" }, pL);
  const u = [seg(pL, "camera", [128, 512], "pixels", (v) => `${v} px`),
    seg(pL, "pinhole D", [0.01, 0.03], "pinhole", (v) => `${v * 1000} mm`),
    seg(pL, "exposure", [60, 120, 300, 600], "t", (v) => v < 120 ? `${v} s` : `${v / 60} min`)];
  el("div", { class: "stl-cap", html: "<b>One image</b>" }, pL);
  u.push(seg(pL, "shutter", ["closed", "open"], "shutter", (v) => v));
  u.push(seg(pL, "cell", ["in", "out"], "cell", (v) => v === "in" ? "in the beam" : "out (stage x = 500 mm)"));
  const rT = el("div", { class: "stl-row" }, pL); el("span", { class: "stl-l", text: "time of the cycle" }, rT);
  const tS = el("input", { type: "range", min: "0", max: String(c.t_end), step: "0.5", value: String(st.time), class: "stl-range" }, rT);
  const tV = el("b", { class: "stl-v" }, rT);
  const b1 = el("button", { class: "stl-go", text: "Take an image" }, el("div", { class: "stl-row" }, pL));
  el("div", { class: "stl-cap", html: "<b>The film</b>: the cell in the beam, shutter open, one image every Δt from 0 h to " + c.t_end + " h" }, pL);
  u.push(seg(pL, "every Δt", [5, 2.5, 1], "dt", (v) => `${v} h`));
  const b2 = el("button", { class: "stl-go", text: "Film the cycle" }, el("div", { class: "stl-row" }, pL));
  const prog = el("div", { class: "bat-prog" }, pL); const bar = el("div", {}, prog);
  const msg = el("div", { class: "stl-fb" }, pL);

  const pR = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · The last image, and your film" }, pR);
  const title = el("div", { class: "stl-read" }, pR);
  const holder = el("div", { style: "position:relative" }, pR);
  const cv = el("canvas", { class: "bat-canvas" }, holder);
  const ax = sv("svg", { viewBox: "0 0 520 40", class: "stl-svg" }, pR);
  const chk = el("div", {}, pR);

  const busy = () => !!(model.get("result") || {}).busy;
  function draw() {
    const r = model.get("result") || {};
    u.forEach((f) => f());
    tV.textContent = `${(+st.time).toFixed(1)} h`;
    tS.disabled = busy();
    b1.disabled = b2.disabled = busy();
    const p = r.progress || [0, 1];
    bar.style.width = `${(100 * p[0] / p[1]).toFixed(0)}%`;
    msg.className = "stl-fb " + (r.error ? "no" : "");
    msg.innerHTML = r.error ? `Error: ${r.error}` : (r.busy ? (r.msg || "Working...") : "");
    title.innerHTML = r.last_title ? `<b>${r.last_title}</b>` : "No image yet.";
    if (r.last) {
      const img = r.last.img, h = img.length, w = img[0].length;
      cv.width = w; cv.height = h;
      const ctx = cv.getContext("2d"), d = ctx.createImageData(w, h);
      for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) { const v = img[h - 1 - i][j], q = 4 * (i * w + j); d.data[q] = d.data[q + 1] = d.data[q + 2] = v; d.data[q + 3] = 255; }
      ctx.putImageData(d, 0, 0);
      cv.style.aspectRatio = "14.1 / 8.8";
      ax.innerHTML = "";
      sv("text", { x: 260, y: 14, "text-anchor": "middle", class: "stl-tk", text: "x, across the beam: −7 mm ... +7 mm (the cell is wider than the camera)" }, ax);
      sv("text", { x: 260, y: 32, "text-anchor": "middle", class: "stl-tk", text: "y, up the cell: −2.6 to 1.8 mm, drawn 2 × taller so that the thin layers show; dark = few neutrons" }, ax);
    }
    const hv = r.have || { times: [] };
    const s = r.setup || c.maja;
    const chip = (ok, t) => `<span class="bat-chip ${ok ? "ok" : "no"}">${ok ? "✓" : "·"} ${t}</span>`;
    chk.innerHTML = `<div class="bat-cap">Your series (setup of your image at 0 h: ${s.pixels} px, pinhole ${Math.round(s.pinhole * 1000)} mm, ${s.t} s)</div>` +
      chip(hv.dark, "dark") + chip(hv.ob, "open beam") + chip(hv.times.includes(0), "pristine cell, 0 h") +
      chip(hv.times.length >= 8 && Math.max(0, ...hv.times) >= 50, `film: ${hv.times.length} times`) +
      (hv.times.length ? `<div class="bat-cap">times filmed: ${hv.times.map((t) => t + " h").join(", ")}</div>` : "");
  }
  const send = (o) => model.send(Object.assign({ pixels: st.pixels, pinhole: st.pinhole, t: st.t }, o));
  b1.onclick = () => send({ do: "image", shutter: st.shutter, cell: st.cell, time: +st.time });
  b2.onclick = () => send({ do: "film", dt: st.dt });
  tS.oninput = () => { st.time = +tS.value; draw(); };
  tS.onchange = save;
  model.on("change:result", draw);
  draw();
}
export default { render };
