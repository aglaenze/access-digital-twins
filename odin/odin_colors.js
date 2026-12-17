// The color test (kit.color_lab, module "Is it water?" of the meteorite; her request of 2026-12-11: a room like the
// control room, Maja saying which settings to choose, the images filling up as they are counted, then the analysis
// shown explicitly). Three steps:
//   1. the settings: pixels and exposure to choose, camera, choppers and band fixed with their reason; Maja answers
//      each choice;
//   2. the counting: the rock, then the open beam, fill up (binomial thinning of the final counts: the noise of a
//      shorter count at each moment), with the spectrum below;
//   3. the analysis: the image in colors (one band of wavelength per color), the grain and the ring of rock around
//      it; the grain in each band; its contrast against λ beside the two suspects (NCrystal), scaled to fit (the
//      scale can be dragged; "best" puts the fit back).
// Python takes the images and computes the analysis (model "data"); everything is drawn here.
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
// an image with its axes: the bounds and the middle in mm, a title on each axis (her request of 2026-12-16: see what
// we look at, and where in the meteorite). xb, yb: [left, right], [bottom, top]
function axedImg(src, size, xb, yb, xt, yt) {
  const L = 46, B = 34, T = 6, R = 14, W = L + size + R, H = T + size + B, f = (v) => v.toFixed(2);
  let s = `<svg width="${W}" height="${H}" style="display:block;overflow:visible;flex:none">`
    + `<image href="${src}" x="${L}" y="${T}" width="${size}" height="${size}" preserveAspectRatio="none" style="image-rendering:pixelated"/>`
    + `<rect x="${L}" y="${T}" width="${size}" height="${size}" fill="none" stroke="var(--w-line2)"/>`;
  [0, 0.5, 1].forEach((q) => {
    const x = L + size * q, y = T + size * (1 - q);
    s += `<line x1="${x}" x2="${x}" y1="${T + size}" y2="${T + size + 4}" stroke="var(--w-muted)"/>`
      + `<text x="${x}" y="${T + size + 15}" text-anchor="middle" font-size="10" fill="var(--w-muted)">${f(xb[0] + q * (xb[1] - xb[0]))}</text>`
      + `<line x1="${L - 4}" x2="${L}" y1="${y}" y2="${y}" stroke="var(--w-muted)"/>`
      + `<text x="${L - 6}" y="${y + 3}" text-anchor="end" font-size="10" fill="var(--w-muted)">${f(yb[0] + q * (yb[1] - yb[0]))}</text>`;
  });
  s += `<text x="${L + size / 2}" y="${H - 2}" text-anchor="middle" font-size="10.5" fill="var(--w-text2)">${xt}</text>`
    + `<text transform="translate(10 ${T + size / 2}) rotate(-90)" text-anchor="middle" font-size="10.5" fill="var(--w-text2)">${yt}</text></svg>`;
  return s;
}

function f32(b64) {
  const s = atob(b64), b = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i);
  return new Float32Array(b.buffer);
}
const BAND_COL = [[90, 120, 255], [60, 200, 230], [90, 220, 120], [250, 200, 60], [250, 90, 70]];   // short λ → long λ
let seed = 12345;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-12)) * Math.cos(2 * Math.PI * rnd());
function thin(N, f) { if (f >= 1) return N; const m = N * f, v = N * f * (1 - f); return Math.max(0, Math.round(m + Math.sqrt(v) * gauss())); }

function render({ model, el: root }) {
  const c = model.get("ctx");
  root.classList.add("bp", "cr");
  const head = el("div", { class: "cr-top" }, root);
  el("div", { class: "bp-h", text: "The color test · Timepix3 in histogram mode" }, head);
  const steps = el("div", { class: "cr-steps" }, head);
  const stepEls = ["1 · Settings", "2 · Counting", "3 · The analysis"].map((t) => el("span", { text: t }, steps));
  const setStep = (k) => stepEls.forEach((s, i) => { s.classList.toggle("on", i === k); s.classList.toggle("done", i < k); });

  // ------------------------------------------------------------------------------------------- Maja
  const mj = el("div", { class: "cr-maja" }, root);
  el("div", { class: "cr-face", html: c.maja.face || "" }, mj);
  const mjb = el("div", { class: "cr-bub" }, mj);
  el("div", { class: "cr-who", text: "Maja", style: `color:${c.maja.color}` }, mjb);
  const mjt = el("div", {}, mjb);
  const say = (h) => { mjt.innerHTML = h; };

  // ------------------------------------------------------------------------------------------- the grain: a card
  const pickRow = el("div", { class: "cr-pick" }, root);
  let pick = c.pick;
  function drawCards() {
    pickRow.innerHTML = "";
    const cs = c.cards || [];
    el("div", { class: "cr-k", html: cs.length ? `Your grain<br><small>${pick == null ? "none chosen: the grain of Q2 of the tomography. Click a card." : "click a card to change"}</small>` : "Your grain" }, pickRow);
    if (!cs.length) { el("div", { class: "cr-why", text: "the grain of Q2 of the tomography (no card collected)" }, pickRow); return; }
    const box = el("div", { class: "cr-pickb" }, pickRow);
    const wrap = el("div", { class: "cr-cards" }, box);
    cs.forEach((cd, i) => {
      const b = el("button", { class: "cr-card" + (pick === i ? " on" : "") }, wrap);
      el("div", { class: "cr-cn", text: `Card ${i + 1}` }, b);
      if (cd.png) el("img", { src: "data:image/png;base64," + cd.png }, b);
      else el("div", { class: "cr-cl", text: cd.label || "" }, b);
      el("div", { class: "cr-cr", html: `ratio <b>${cd.ratio.toFixed(2)}</b>` }, b);
      el("div", { class: "cr-cxy", text: `x ${cd.x.toFixed(2)} · y ${cd.y.toFixed(2)} mm` }, b);
      b.onclick = () => { pick = i; drawCards(); model.set("request", { kind: "pick", i, at: Date.now() }); model.save_changes(); };
    });
    // the grain chosen, in its slice of the tomography (her request of 2026-12-16: beside the cards, or below)
    const cd = cs[pick == null ? 0 : pick];
    if (cd && cd.slice) {
      const pv = el("div", { class: "cr-pv" }, box), h = cd.half || 0.5;
      // seen from above (z against x) and, her request of 2026-12-16, seen from the front (y against x), the same point
      const two = el("div", { class: "cr-pv2" }, pv);
      const fig = (src, yb, yt, t) => { const f = el("div", { class: "cr-pvf" }, two); el("div", { class: "cr-pvt", text: t }, f); f.insertAdjacentHTML("beforeend", axedImg("data:image/png;base64," + src, 120, [cd.x - h, cd.x + h], yb, "x (mm)", yt)); };
      fig(cd.slice, [(cd.z || 0) - h, (cd.z || 0) + h], "z, depth (mm)", `from above, at y = ${cd.y.toFixed(2)} mm`);
      if (cd.vslice) fig(cd.vslice, [cd.y - h, cd.y + h], "y, height (mm)", `from the front, at z = ${(cd.z || 0).toFixed(2)} mm`);
      el("div", { class: "cr-pvc", html: `<b>Card ${(pick == null ? 0 : pick) + 1}</b> in two slices of the tomography through the same point: seen <b>from above</b> (a horizontal slice, z against x) and <b>from the front</b> (a vertical slice, y against x, as the beam sees it at 0°). Your grain is the bright spot in the middle of both. The images are Σ, what each point <b>stops</b>: your grain stops more, so it is <b>bright</b>.` }, pv);
    }
  }
  drawCards();

  // ------------------------------------------------------------------------------------------- 1. settings
  const set = el("div", { class: "cr-set" }, root);
  const row = (k, v, why, fixed) => {
    const r = el("div", { class: "cr-row" + (fixed ? " fixed" : "") }, set);
    el("div", { class: "cr-k", text: k }, r);
    const vv = el("div", { class: "cr-v" }, r);
    if (typeof v === "string") vv.textContent = v; else vv.appendChild(v);
    el("div", { class: "cr-why", html: why }, r);
    return r;
  };
  row("Camera", "Timepix3, histogram mode", "it times every neutron: its wavelength from its time of flight", true);
  row("Choppers", "natural mode", "broad colors are enough here: all the neutrons, 2 % resolution", true);
  row("Wavelengths", "1 to 8 Å, 14 slices of 0.5 Å", "grouped into 5 colors for the statistics", true);
  const segs = (opts, val, on) => {
    const g = el("div", { class: "cr-seg" });
    const bs = opts.map(([v, t]) => { const b = el("button", { class: "bp-seg", text: t }, g); b.onclick = () => { pick(v); on(v); }; return [v, b]; });
    const pick = (v) => bs.forEach(([x, b]) => b.classList.toggle("on", x === v));
    pick(val);
    return g;
  };
  let px = 128, t = 3600;
  row("Pixels", segs([[128, "128 (110 µm)"], [64, "64 (220 µm)"]], px, (v) => { px = v; advise(); }), "", false);
  // the exposure: a slider in whole minutes, 10 min to 2 h (her request of 2026-12-16)
  const fmtMin = (sec) => { const m = Math.round(sec / 60); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? " " + String(m % 60).padStart(2, "0") : ""}`; };
  const tBox = el("div", { class: "cr-seg cr-ang" });
  const tIn = el("input", { type: "range", min: "10", max: "120", step: "1", value: String(t / 60) }, tBox);
  const tOut = el("b", { class: "cr-angv", text: fmtMin(t) }, tBox);
  tIn.addEventListener("input", () => { t = 60 * +tIn.value; tOut.textContent = fmtMin(t); advise(); });
  row("Exposure", tBox, "for the rock, and as long for the open beam (two images: the transmission is their ratio; no dark: the Timepix3 counts neutrons one by one and adds no signal of its own)", false);
  // the angle of the rock (her request of 2026-12-16: a radiograph adds everything on the line of the beam; the
  // student chooses, with the tomography, an angle where the grain is alone)
  let ang = c.angle || 0;
  const aBox = el("div", { class: "cr-seg cr-ang" });
  // the angles of the tomography (her request of 2026-12-16: any of the 90, not every 15°)
  const AS = ((model.get("ctx") || {}).los_angles) || [0, 15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165];
  const aIn = el("input", { type: "range", min: String(AS[0]), max: String(AS[AS.length - 1]), step: String(AS[1] - AS[0]), value: String(ang) }, aBox);
  const aOut = el("b", { class: "cr-angv" }, aBox);
  row("Angle of the rock", aBox, "choose it below, with your tomography", false);
  const losP = el("div", { class: "cr-los" }, set);
  el("div", { class: "bp-h", text: "What the beam crosses through your grain: your tomography, seen from above" }, losP);
  const losW = el("div", { class: "cr-losw" }, losP), losCv = el("canvas", {}, losW);
  const losOv = sv("svg", { class: "cr-ovs", viewBox: "0 0 100 100", preserveAspectRatio: "none" }, losW);
  const losTxt = el("div", { class: "cr-lost" }, losP);
  let losPainted = null;
  function drawLos() {
    aOut.textContent = `${ang}°`;
    const L = (model.get("ctx") || {}).los;
    if (!L) { losP.style.display = "none"; return; }
    losP.style.display = "";
    const im = L.img;
    if (losPainted !== im.data) {                 // the slice at the height of the grain, Σ / matrix 0 to 3
      const d = atob(im.data), g = losCv.getContext("2d");
      losCv.width = im.nx; losCv.height = im.nz;
      const id = g.createImageData(im.nx, im.nz);
      for (let j = 0; j < im.nz; j++) for (let i = 0; i < im.nx; i++) {
        const v = d.charCodeAt(j * im.nx + i), q = 4 * ((im.nz - 1 - j) * im.nx + i);
        id.data[q] = v; id.data[q + 1] = v; id.data[q + 2] = v; id.data[q + 3] = 255;
      }
      g.putImageData(id, 0, 0);
      losPainted = im.data;
    }
    // the view: the piece and a margin, x across, z (the depth) up
    const mx = L.w / 2 + 0.4, mz = Math.max(L.th / 2 + 0.4, L.w / 2 * 0.28);
    const X = (x) => 100 * (x + mx) / (2 * mx), Z = (z) => 100 * (1 - (z + mz) / (2 * mz));
    losW.style.aspectRatio = String(mx / mz);
    losCv.style.width = `${100 * (im.x1 - im.x0) / (2 * mx)}%`; losCv.style.height = `${100 * (im.z1 - im.z0) / (2 * mz)}%`;
    losCv.style.left = `${X(im.x0)}%`; losCv.style.top = `${Z(im.z1)}%`;
    losOv.innerHTML = "";
    const e = L.angles.reduce((b, a) => Math.abs(a.a - ang) < Math.abs(b.a - ang) ? a : b, L.angles[0]);
    const r = ang * Math.PI / 180, dx = -Math.sin(r), dz = Math.cos(r), far = 2 * mx;
    // the beam: from the source side to the camera, through the grain
    sv("line", { x1: X(L.x - far * dx), y1: Z(L.z - far * dz), x2: X(L.x + far * dx), y2: Z(L.z + far * dz), stroke: "#22D3EE", "stroke-width": 1.4, "stroke-dasharray": "4 3", "vector-effect": "non-scaling-stroke" }, losOv);
    if (e.line) sv("line", { x1: X(e.line[0]), y1: Z(e.line[1]), x2: X(e.line[2]), y2: Z(e.line[3]), stroke: "#22D3EE", "stroke-width": 3, "vector-effect": "non-scaling-stroke" }, losOv);
    for (const sg of e.segs) sv("line", { x1: X(sg[0]), y1: Z(sg[1]), x2: X(sg[2]), y2: Z(sg[3]), stroke: sg[4] === "bright" ? "#EF4444" : "#3B82F6", "stroke-width": 7, "stroke-linecap": "round", "vector-effect": "non-scaling-stroke" }, losOv);
    // the grain: a circle of 0.15 mm (the view stretches x and z differently: two radii)
    sv("ellipse", { cx: X(L.x), cy: Z(L.z), rx: 100 * 0.15 / (2 * mx), ry: 100 * 0.15 / (2 * mz), fill: "none", stroke: "var(--w-hl)", "stroke-width": 2.2, "vector-effect": "non-scaling-stroke" }, losOv);
    // where the beam comes from and goes: where its line leaves the view, on each side
    losW.querySelectorAll(".cr-losl").forEach((n) => n.remove());
    const exitAt = (sg) => {
      const tx = Math.abs(dx) > 1e-6 ? ((sg * dx > 0 ? mx : -mx) - L.x) / (sg * dx) : Infinity;
      const tz = Math.abs(dz) > 1e-6 ? ((sg * dz > 0 ? mz : -mz) - L.z) / (sg * dz) : Infinity;
      const tt = Math.min(tx, tz) * 0.9;
      return [X(L.x + sg * tt * dx), Z(L.z + sg * tt * dz)];
    };
    [[-1, "from the source"], [1, "to the camera"]].forEach(([sg, txt]) => {
      const [px, py] = exitAt(sg);
      el("span", { class: "cr-losl", text: txt, style: `left:${Math.min(88, Math.max(12, px))}%;top:${Math.min(90, Math.max(10, py))}%` }, losW);
    });
    const nB = e.segs.filter((s) => s[4] === "bright").length, nD = e.segs.length - nB;
    const clean = !e.segs.length;
    const others = [nB ? `${nB} bright grain${nB > 1 ? "s" : ""} (red)` : "", nD ? `${nD} dark one${nD > 1 ? "s" : ""} (blue)` : ""].filter(Boolean).join(" and ");
    losTxt.innerHTML = `<span style="color:var(--w-hl)">◯</span> your grain · <span style="color:#0EA5C6">━</span> the beam at ${ang}°, ${e.path.toFixed(1)} mm of rock to cross. `
      + (clean ? `<b style="color:var(--w-green, #1E8A4A)">Your grain is alone on the line</b>: its shadow is its own.`
               : `<b style="color:var(--w-orange, #C2410C)">${others} on the line</b>: their colors would mix with your grain's. Turn the rock.`)
      + `<div class="cr-losn">Grains smaller than about 0.1 mm stay invisible in your tomography (its pixels are 110 µm): a line that looks clear may still hide one.</div>`;
  }
  aIn.addEventListener("input", () => { ang = +aIn.value; drawLos(); });
  model.on("change:ctx", drawLos);
  drawLos();
  const goRow = el("div", { class: "cr-go" }, set);
  const go = el("button", { class: "cr-btn", text: "▶ Take the rock, then the open beam" }, goRow);
  const stat = el("span", { class: "cr-stat" }, goRow);
  function advise() {
    const pmm = 14.08 / px, across = 0.3 / pmm;
    // the error on one point: the counts in the pixels of the grain (a disk of 0.3 mm), rock and open beam, in the
    // band with the fewest neutrons (the red one); the rate of the open beam measured by Python (counts per pixel
    // and second, 128 pixels), the rock letting through about 88 %
    const R = c.rate, area = Math.max(1, Math.PI / 4 * across * across);
    const errOf = (tt) => R ? 100 * Math.sqrt((1 / 0.88 + 1) / (Math.min(...R) * (px === 64 ? 4 : 1) * area * tt)) : null;
    const e = errOf(t);
    const said = e == null ? "" : ` about <b>± ${e.toFixed(1)} %</b> on each point (in the red, where the beam has the fewest neutrons), against a grain only a few % darker than the rock.`;
    say((px === 128 ?
      `<b>128 pixels</b> of 110 µm: your grain of 0.3 mm covers about <b>${across.toFixed(1)} pixels</b> across, and the rock around it many more. Good.` :
      `<b>64 pixels</b> of 220 µm: four times more neutrons per pixel, but your grain of 0.3 mm is only <b>${across.toFixed(1)} pixel</b> across: mixed with the rock, its contrast melts. I would keep 128.`) +
      ` <b>${fmtMin(t)}</b> each:${said}` + (e == null ? "" : e < 0.3 ? " The suspects are told apart with room to spare." : e < 0.5 ? " Enough for a clear grain; a faint one would drown." : " Short: the points will scatter, and a faint grain would drown.") +
      ` Beam: ${fmtMin(2 * t)} for the two images.` +
      ` The open beam is counted as long as the rock: its noise counts as much.` +
      ((c.cards || []).length ? " And test the card with the <b>largest ratio</b>: if any grain holds hydrogen, it is that one, and its colors are the clearest." : ""));
  }
  advise();
  go.onclick = () => { if (model.get("busy")) return; model.set("request", { kind: "take", px, t, angle: ang, at: Date.now() }); model.save_changes(); };

  // ------------------------------------------------------------------------------------------- 2. counting
  const cnt = el("div", { class: "cr-cnt" }, root);
  const cell = (title) => { const d = el("div", { class: "bp-p" }, cnt); el("div", { class: "bp-h", text: title }, d); const w = el("div", { class: "cr-img" }, d); const cv = el("canvas", {}, w); const ov = el("div", { class: "cr-ov" }, w); return { d, cv, ov }; };
  const cS = cell("The rock (all colors)"), cO = cell("The open beam");
  const pSp = el("div", { class: "bp-p cr-spec" }, cnt);
  el("div", { class: "bp-h", text: "The spectrum counted" }, pSp);
  const svSp = sv("svg", { viewBox: "0 0 300 170", class: "cr-svg" }, pSp);
  const clock = el("div", { class: "cr-clock" }, pSp);

  // ------------------------------------------------------------------------------------------- 3. analysis
  const ana = el("div", { class: "cr-ana" }, root);
  // her question of 2026-12-16 ("the cards were bright spots; here pixels barely darker: what are we looking at?"):
  // a card is a spot of a slice of the TOMOGRAPHY (Σ, what each point stops: the grain bright); the color test takes
  // RADIOGRAPHS (what passes through the whole thickness: the same grain a shadow, and a faint one)
  const why = el("div", { class: "bp-p cr-whyp" }, ana); el("div", { class: "bp-h", text: "What you are looking at: your card, seen in a radiograph" }, why);
  const whyBody = el("div", {}, why);
  const a1 = el("div", { class: "bp-p cr-apanel" }, ana); el("div", { class: "bp-h", text: "A · Your rock in colors" }, a1);
  // the image of the grain with its axes in mm (where in the piece); the cut through it is in panel B (her request of
  // 2026-12-16: the image and the cut one above the other made the image far too large; back to two panels)
  const cvC = document.createElement("canvas");
  const svA = sv("svg", { viewBox: "0 0 440 420", class: "cr-svg cr-asvg" }, a1);
  el("div", { class: "st-note", html: "Each color is one band of wavelength (blue: 1–2 Å … red: 6–8 Å), scaled to the rock. A grain that stops the slow neutrons more turns <b>blue</b>. <b style='color:var(--w-hl)'>Yellow</b>: the pixels of your grain (the darkest ones inside the small white circle); the two yellow dashed lines frame the grain, here and in every figure of panel B. <b style='color:var(--w-cyan)'>Cyan band</b>: the rock around it, the reference the grain is compared with. <b>Dotted row</b>: the pixels of the cut in panel B." }, a1);
  const a2 = el("div", { class: "bp-p cr-bpanel" }, ana); el("div", { class: "bp-h", text: "B · Your grain, color by color" }, a2);
  // her request of 2026-12-14 (the images per color were not clear: the grain covers 3 pixels, 1-3 % darker, and each
  // pixel is noisy by 1-1.5 %): the images averaged over the size of the grain, as the measurement does, by default;
  // the raw pixels one click away; and a cut through the grain, one curve per color
  let avg = true, redrawStrip = () => {};
  const mrow = el("div", { class: "cr-mrow" }, a2);
  const mb = [["avg", "Averaged over 3 × 3 pixels, as the measurement"], ["raw", "Raw pixels"]].map(([k, t]) => {
    const b = el("button", { class: "bp-seg", text: t }, mrow);
    b.onclick = () => { avg = k === "avg"; mb.forEach(([kk, bb]) => bb.classList.toggle("on", kk === k)); redrawStrip(); };
    return [k, b];
  });
  mb[0][1].classList.add("on");
  const strip = el("div", { class: "cr-strip" }, a2);
  const svP = sv("svg", { viewBox: "0 0 600 230", class: "cr-svg cr-prof" }, a2);
  const noteB = el("div", { class: "st-note" }, a2);
  const a3 = el("div", { class: "bp-p cr-fitp" }, ana); el("div", { class: "bp-h", text: "C · The contrast against the wavelength, and the two suspects" }, a3);
  // the plot on the left, the cursor and the two scales in a column on its right (her remark of 2026-12-16: too wide)
  const fitG = el("div", { class: "cr-fitg" }, a3);
  const svF = sv("svg", { viewBox: "0 0 640 330", class: "cr-svg" }, fitG);   // (narrower, her remark of 2026-12-16)
  const fitSide = el("div", { class: "cr-fitside" }, fitG);
  const curTxt = el("div", { class: "cr-cur" }, fitSide);
  const fitCtl = el("div", { class: "cr-fitctl" }, fitSide);
  let curL = 5.0;                                   // the cursor: drag it on the plot to read the curves at any λ
  const fromX = (ev) => { const r = svF.getBoundingClientRect(); return Math.max(1, Math.min(8, Math.round(20 * (1 + 7 * ((ev.clientX - r.left) * 640 / r.width - 70) / 555)) / 20)); };
  let dragging = false;
  svF.addEventListener("pointerdown", (ev) => { dragging = true; svF.setPointerCapture(ev.pointerId); curL = fromX(ev); drawFit(); });
  svF.addEventListener("pointermove", (ev) => { if (dragging) { curL = fromX(ev); drawFit(); } });
  svF.addEventListener("pointerup", () => { dragging = false; });
  const fitTxt = el("div", { class: "fx-txt" }, root);

  let D = null, anim = null;
  const show = (k) => { set.style.display = k === 0 ? "" : "none"; cnt.style.display = k === 1 ? "" : "none"; ana.style.display = k === 2 ? "" : "none"; fitTxt.style.display = k === 2 ? "" : "none"; setStep(k); };

  function grayImage(cv, arr, n, scale) {        // counts → gray, y up
    cv.width = n; cv.height = n;
    const g = cv.getContext("2d"), im = g.createImageData(n, n);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const v = Math.max(0, Math.min(255, 255 * (arr[(n - 1 - y) * n + x] / scale - 0.6) / 0.45)), i = 4 * (y * n + x);
      im.data[i] = v; im.data[i + 1] = v; im.data[i + 2] = v; im.data[i + 3] = 255;
    }
    g.putImageData(im, 0, 0);
  }
  function drawSpec(fr) {
    svSp.innerHTML = "";
    const e = D.edges, nb = e.length - 1, mx = Math.max(...D.spec_O) * Math.max(fr.s, fr.o, 1e-3);
    const X = (l) => 30 + 260 * (l - e[0]) / (e[nb] - e[0]), Y = (v) => 140 - 120 * v / mx;
    for (let k = 0; k < nb; k++) {
      const band = D.bands.findIndex(([a, b]) => e[k] >= a - 1e-6 && e[k + 1] <= b + 1e-6), col = BAND_COL[Math.max(0, band)];
      sv("rect", { x: X(e[k]) + 1, width: X(e[k + 1]) - X(e[k]) - 2, y: Y(D.spec_O[k] * fr.o), height: 140 - Y(D.spec_O[k] * fr.o), fill: `rgba(${col.join(",")},.35)` }, svSp);
      sv("rect", { x: X(e[k]) + 3, width: X(e[k + 1]) - X(e[k]) - 6, y: Y(D.spec_S[k] * fr.s), height: 140 - Y(D.spec_S[k] * fr.s), fill: `rgb(${col.join(",")})` }, svSp);
    }
    for (const l of [1, 2, 4, 6, 8]) sv("text", { x: X(l), y: 156, "text-anchor": "middle", class: "cr-tk cr-sm", text: `${l} Å` }, svSp);
    sv("text", { x: 290, y: 14, "text-anchor": "end", class: "cr-tk cr-sm", text: "pale: open beam · bright: rock" }, svSp);
  }
  function counting(done) {
    show(1);
    const n = D.n, N = n * n, sumS = f32(D.sumS), sumO = f32(D.sumO);
    let top = 0; for (let i = 0; i < N; i++) top = Math.max(top, sumO[i]); top *= 1.05;
    const T = 7000, t0 = performance.now();
    const tot = D.t || 3600;
    const frame = (now) => {
      const u = Math.min(1, (now - t0) / T), fs = Math.min(1, 2 * u), fo = Math.max(0, Math.min(1, 2 * u - 1));
      const a = new Float64Array(N), b = new Float64Array(N);
      for (let i = 0; i < N; i++) { a[i] = thin(sumS[i], fs); b[i] = thin(sumO[i], fo); }
      grayImage(cS.cv, a, n, top * Math.max(fs, 1e-3)); grayImage(cO.cv, b, n, top * Math.max(fo, 1e-3));
      cS.ov.textContent = fs < 1 ? `counting… ${Math.round(100 * fs)} %` : "done";
      cO.ov.textContent = fo <= 0 ? "waiting" : fo < 1 ? `counting… ${Math.round(100 * fo)} %` : "done";
      drawSpec({ s: fs, o: fo });
      const el_ = Math.round(tot * (fs + fo));
      clock.innerHTML = `beam time <b>${Math.floor(el_ / 3600)} h ${String(Math.floor(el_ % 3600 / 60)).padStart(2, "0")} min</b> of ${(2 * tot / 3600).toFixed(1)} h`;
      if (u < 1) anim = requestAnimationFrame(frame); else { anim = null; setTimeout(done, 700); }
    };
    anim = requestAnimationFrame(frame);
  }

  // the fit: the suspects scaled (k, draggable) against the points
  const kk = {};
  function drawWhy() {
    const c = D.card || {}, L = D.thick_mm || 2, sm = c.matrix || 0, sg = c.sigma || 0, d = 0.1;
    const dc = Math.max(0, 100 * (sg - sm) * d / 10);
    const cv = document.createElement("canvas");             // the radiograph near the grain (all colors together)
    const n = D.n, zr = D.hr + 4, sumS = f32(D.sumS), sumO = f32(D.sumO);
    cv.width = 2 * zr + 1; cv.height = 2 * zr + 1;
    const g = cv.getContext("2d"), im = g.createImageData(cv.width, cv.height), Tv = [];
    for (let y = 0; y < cv.height; y++) for (let x = 0; x < cv.width; x++) {
      const X = D.ix - zr + x, Y = D.iy + zr - y, i = Y * n + X;
      let s = 0, o = 0;                                       // 3 x 3 pixels, as panel B (one pixel is too noisy)
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const XX = X + dx, YY = Y + dy;
        if (XX >= 0 && XX < n && YY >= 0 && YY < n) { s += sumS[YY * n + XX]; o += sumO[YY * n + XX]; }
      }
      Tv.push(X >= 0 && X < n && Y >= 0 && Y < n && o > 0 ? s / o : NaN);
    }
    const ok = Tv.filter(isFinite).sort((a, b) => a - b), lo = ok[Math.floor(0.02 * ok.length)], hi = ok[Math.floor(0.98 * ok.length)];
    Tv.forEach((v, k) => { const q = isFinite(v) ? Math.max(0, Math.min(255, 255 * (v - lo) / (hi - lo || 1))) : 0; im.data.set([q, q, q, 255], 4 * k); });
    g.putImageData(im, 0, 0);
    const W = 360, H = 150, x0 = 70, x1 = 290, sy = 30, sh = 90, gx = 180, gw = Math.max(5, 220 * d / L);
    const ang = Math.round(D.angle || 0), at = ` (at ${ang}°)`;
    // the radiograph crop in mm: across the beam (the camera's x) and the height y, pixel centers to edges
    const px = D.px, u0 = (D.ix - zr - (n - 1) / 2 - 0.5) * px, u1 = (D.ix + zr - (n - 1) / 2 + 0.5) * px;
    const y0 = (D.iy - zr - (n - 1) / 2 - 0.5) * px, y1 = (D.iy + zr - (n - 1) / 2 + 0.5) * px;
    whyBody.innerHTML = `
      <div class="cr-whyrow2">
        <svg viewBox="0 0 ${W} ${H}" style="width:340px;max-width:100%;flex:none">
          <rect x="${x0}" y="${sy}" width="${x1 - x0}" height="${sh}" fill="var(--w-grid)" stroke="var(--w-line2)"/>
          <rect x="${gx - gw / 2}" y="${sy + sh / 2 - 9}" width="${gw}" height="18" rx="3" fill="var(--w-hl)"/>
          <text x="${gx}" y="${sy + sh / 2 - 14}" text-anchor="middle" font-size="11" fill="var(--w-hl)">your grain, ≈ ${d} mm</text>
          <text x="${(x0 + x1) / 2}" y="${sy + sh + 16}" text-anchor="middle" font-size="11" fill="var(--w-muted)">the rock along the beam: ${L} mm${at}</text>
          ${[sy + 14, sy + sh / 2, sy + sh - 14].map((y) => `<line x1="8" x2="${W - 40}" y1="${y}" y2="${y}" stroke="var(--w-blue, #2E7BC4)" stroke-width="1.6" marker-end="url(#cr-ar)"/>`).join("")}
          <defs><marker id="cr-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0L10,5L0,10z" fill="var(--w-blue, #2E7BC4)"/></marker></defs>
          <text x="8" y="${sy - 8}" font-size="11" fill="var(--w-blue, #2E7BC4)">neutrons</text>
          <rect x="${W - 30}" y="${sy - 6}" width="8" height="${sh + 12}" fill="var(--w-text2)"/>
          <text x="${W - 26}" y="${sy - 12}" text-anchor="middle" font-size="11" fill="var(--w-text2)">camera</text>
        </svg>
        <div class="cr-whyimg">${axedImg(cv.toDataURL(), 150, [u0, u1], [y0, y1], "x, across the beam (mm)", "height y (mm)")}<div class="cap"><b>Here</b>: a <b>radiograph</b> at ${ang}°, all colors together (3 × 3 pixels), your grain in the middle. The image is what <b>passes through</b> the whole piece: the same grain is a <b>shadow</b>, darker, and a faint one.</div></div>
      </div>
      <div style="margin-top:10px;font-size:14px;line-height:1.55;color:var(--w-text)">The tomography separates the points of the piece; a radiograph adds them along the beam. The neutrons through your grain cross ${L} mm of rock${at}, of which only about ${d} mm of grain, so they are only a little fewer:
      T<sub>grain</sub> / T<sub>rock</sub> = e<sup>−(Σ<sub>grain</sub> − Σ<sub>matrix</sub>) d</sup> ≈ 1 − (Σ<sub>grain</sub> − Σ<sub>matrix</sub>) d${sg > sm ? ` = 1 − (${sg.toFixed(2)} − ${sm.toFixed(2)}) cm⁻¹ × ${(d / 10).toFixed(2)} cm ≈ 1 − ${dc.toFixed(1)} %` : ""}.
      So your grain is only <b>1 to 3 % darker</b> than the rock: a faint shadow in the middle of the radiograph. Then <b>the colors</b>: how this small shadow changes with the wavelength tells hydrogen from a dry mineral.</div>
      <!-- why the radiograph is not the front slice in negative (her question of 2026-12-16) -->
      <div class="cr-whynot"><b>Why this radiograph is not the slice "from the front" of your card in negative</b>:
        <ul>
          <li><b>A slice against a sum.</b> The slice shows Σ in one plane of the piece only, one pixel thick: your grain alone is bright there. The radiograph adds up everything the beam crosses, ${L} mm of rock: every grain in front of yours and behind it casts its shadow too. <b>The darkest spots of the radiograph are mostly other grains on the same line</b>, not yours.</li>
          ${ang ? `<li><b>Not the same direction.</b> The slice is seen at 0°; the radiograph is taken at ${ang}°. Its x across the beam is x′ = x cos ${ang}° + z sin ${ang}°: a mix of x and of the depth z, not the x of the slice.</li>` : ""}
          <li><b>Not the same frame.</b> The slice shows ±0.5 mm around the grain, the radiograph a wider field, with its pixels averaged 3 × 3: a detail has neither the same size nor the same place in both.</li>
          <li><b>Not the same gray scale.</b> Each image is stretched between its own darkest and brightest values: the white of one is not the black of the other.</li>
        </ul>
        The tomography separates the points of the piece; the radiograph adds them along the beam.</div>`;
  }
  function analysis() {
    show(2);
    drawWhy();
    const n = D.n, nb = D.bands.length, N = n * n, TT = f32(D.T);
    // the transmission in each band, divided by that of the rock around the grain (Python)
    const Tb = [], ref = [];
    for (let b = 0; b < nb; b++) { Tb.push(TT.subarray(b * N, (b + 1) * N)); ref.push(1); }
    // how much one pixel differs from its neighbor in the rock around the grain (blue band, red band): for the text
    const scat = [0, nb - 1].map((b) => {
      let s2 = 0, m = 0;
      for (let y = 0; y < n; y++) for (let x = 0; x < n - 1; x++) {
        const r = Math.hypot(x - D.ix, y - D.iy);
        if (r < D.r1 || r > D.r2) continue;
        const dv = (Tb[b][y * n + x + 1] - Tb[b][y * n + x]) / Math.SQRT2; s2 += dv * dv; m++;
      }
      return m ? 100 * Math.sqrt(s2 / m) : 0;
    });
    cvC.width = n; cvC.height = n;
    const g = cvC.getContext("2d"), im = g.createImageData(n, n), gain = 18;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const i = (n - 1 - y) * n + x, k = 4 * (y * n + x);
      let R = 0, G = 0, B = 0, W = 0;
      for (let b = 0; b < nb; b++) { const v = Math.max(0, Math.min(1, 0.55 + gain * (Tb[b][i] / ref[b] - 1))); R += v * BAND_COL[b][0]; G += v * BAND_COL[b][1]; B += v * BAND_COL[b][2]; W += 1; }
      im.data[k] = R / W * 1.25; im.data[k + 1] = G / W * 1.25; im.data[k + 2] = B / W * 1.25; im.data[k + 3] = 255;
    }
    g.putImageData(im, 0, 0);
    // zoom on the grain: the view shows ±(hr+4) pixels around it, in the svg of panel A: pixel size q (svg units),
    // the box from AL to AR; positions in mm in the piece: across the beam u (the camera's x) and the height y
    const zr = D.hr + 4, x0 = D.ix - zr, y0 = D.iy - zr, span = 2 * zr + 1;
    const AL = 70, AR = 425, AT = 10, q = (AR - AL) / span, AB = AT + span * q;
    const uOf = (col) => (col - (n - 1) / 2) * D.px, colX = (col) => AL + (col - x0 + 0.5) * q;   // pixel center
    const rowY = (row) => AT + (D.iy + zr - row + 0.5) * q;
    svA.innerHTML = "";
    const cl = sv("clipPath", { id: "cr-aclip" }, sv("defs", {}, svA)); sv("rect", { x: AL, y: AT, width: AR - AL, height: AB - AT }, cl);
    const gI = sv("g", { "clip-path": "url(#cr-aclip)" }, svA);
    sv("image", { href: cvC.toDataURL(), x: AL - x0 * q, y: AT - (n - 1 - (D.iy + zr)) * q, width: n * q, height: n * q, preserveAspectRatio: "none", style: "image-rendering:pixelated" }, gI);
    for (const i of D.mask) { const c0 = i % n, r0 = Math.floor(i / n); sv("rect", { x: colX(c0) - q / 2, y: rowY(r0) - q / 2, width: q, height: q, fill: "none", stroke: "var(--w-hl)", "stroke-width": 1.4 }, gI); }
    {
      const cx = colX(D.ix), cy = rowY(D.iy);
      const ring = (r) => `M${cx - r},${cy} a${r},${r} 0 1,0 ${2 * r},0 a${r},${r} 0 1,0 ${-2 * r},0 Z`;
      const r1 = (D.r1 || D.hb + 0.5) * q, r2 = (D.r2 || D.hr + 0.5) * q, rg = (D.rg || D.hb + 0.5) * q;
      sv("path", { d: ring(r2) + " " + ring(r1), "fill-rule": "evenodd", fill: "rgba(79,209,197,.22)", stroke: "var(--w-cyan)", "stroke-width": 1.6 }, gI);
      sv("circle", { cx, cy, r: rg, fill: "none", stroke: "#fff", "stroke-width": 1, "stroke-dasharray": "4 4" }, gI);
      // the row of the cut drawn below: a dashed line through the center
      sv("line", { x1: AL, x2: AR, y1: cy, y2: cy, stroke: "#fff", "stroke-width": 1, "stroke-dasharray": "2 5", opacity: 0.8 }, gI);
      // where the grain is: two yellow dashed lines at its edges, on every figure of A and B (her request of 2026-12-16)
      for (const xe of [cx - rg, cx + rg]) sv("line", { x1: xe, x2: xe, y1: AT, y2: AB, stroke: "var(--w-hl)", "stroke-width": 1.6, "stroke-dasharray": "5 4" }, gI);
    }
    sv("rect", { x: AL, y: AT, width: AR - AL, height: AB - AT, fill: "none", stroke: "var(--w-line2)" }, svA);
    // axes of the image: the height y on the left, x across the beam below (bounds and middle)
    for (const r of [D.iy - zr, D.iy, D.iy + zr]) {
      const yy = rowY(r);
      sv("line", { x1: AL - 5, x2: AL, y1: yy, y2: yy, stroke: "var(--w-muted)" }, svA);
      sv("text", { x: AL - 8, y: yy + 4, "text-anchor": "end", class: "cr-tk", text: uOf(r).toFixed(2) }, svA);
    }
    for (const c0 of [x0, D.ix, x0 + span - 1]) {
      const xx = colX(c0);
      sv("line", { x1: xx, x2: xx, y1: AB, y2: AB + 5, stroke: "var(--w-muted)" }, svA);
      sv("text", { x: xx, y: AB + 19, "text-anchor": "middle", class: "cr-tk", text: uOf(c0).toFixed(2) }, svA);
    }
    sv("text", { x: (AL + AR) / 2, y: AB + 42, "text-anchor": "middle", class: "cr-ax", text: "x, across the beam (mm)" }, svA);
    sv("text", { x: 16, y: (AT + AB) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 16 ${(AT + AB) / 2})`, text: "height y (mm)" }, svA);
    svA.setAttribute("viewBox", `0 0 440 ${AB + 52}`);
    const gP = svP;
    // B: the grain in each band, gray, the same scale; averaged over 3 x 3 pixels (the measurement) or raw
    const at = (b, x, y) => {
      if (!avg) return Tb[b][y * n + x];
      let s = 0, m = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const xx = x + dx, yy = y + dy;
        if (xx >= 0 && yy >= 0 && xx < n && yy < n) { s += Tb[b][yy * n + xx]; m++; }
      }
      return s / m;
    };
    redrawStrip = () => {
      strip.innerHTML = "";
      for (let b = 0; b < nb; b++) {
        const cardb = el("div", { class: "cr-th" }, strip);
        el("div", { class: "cr-thh", text: `${D.bands[b][0]}–${D.bands[b][1]} Å`, style: `color:rgb(${BAND_COL[b].join(",")})` }, cardb);
        const cw = el("div", { class: "cr-thw" }, cardb);
        const cv = el("canvas", {}, cw); cv.width = span; cv.height = span;
        {   // the edges of the grain, yellow dashed (as in panel A)
          const ov = sv("svg", { viewBox: `0 0 ${span} ${span}`, preserveAspectRatio: "none", class: "cr-thov" }, cw), rgp = D.rg || D.hb + 0.5, xc = D.ix - x0 + 0.5;
          for (const xe of [xc - rgp, xc + rgp]) sv("line", { x1: xe, x2: xe, y1: 0, y2: span, stroke: "var(--w-hl)", "stroke-width": 1.6, "stroke-dasharray": "5 4", "vector-effect": "non-scaling-stroke" }, ov);
        }
        const gg = cv.getContext("2d"), ii = gg.createImageData(span, span);
        for (let yy = 0; yy < span; yy++) for (let xx = 0; xx < span; xx++) {
          const x = x0 + xx, y = D.iy + zr - yy, k = 4 * (yy * span + xx);
          const v = x >= 0 && y >= 0 && x < n && y < n ? Math.max(0, Math.min(255, 140 + 3500 * (at(b, x, y) - 1))) : 0;
          ii.data[k] = v; ii.data[k + 1] = v; ii.data[k + 2] = v; ii.data[k + 3] = 255;
        }
        gg.putImageData(ii, 0, 0);
        el("div", { class: "cr-thv", html: `<b>${D.c[b].toFixed(1)} %</b> ± ${D.err[b].toFixed(1)}` }, cardb);
      }
      // the cut through the grain: the row of its center (the dotted row of panel A), one curve per color
      gP.innerHTML = "";
      const T = 12, B = 176, L = 70, R = 585, cols = [], qp = (R - L) / span;
      const colP = (col) => L + (col - x0 + 0.5) * qp;
      for (let xx = 0; xx < span; xx++) cols.push(x0 + xx);
      const ys = [];
      for (let b = 0; b < nb; b++) ys.push(cols.map((x) => x >= 0 && x < n ? 100 * (at(b, x, D.iy) - 1) : NaN));
      const all = ys.flat().filter((v) => isFinite(v));
      const lo = Math.min(-4, Math.floor(Math.min(...all))), hi = Math.max(2, Math.ceil(Math.max(...all)));
      const Y = (v) => T + (B - T) * (hi - v) / (hi - lo);
      const g0 = D.rg ? D.rg * qp : (D.hb + 0.5) * qp, cx = colP(D.ix);
      sv("rect", { x: cx - g0, y: T, width: 2 * g0, height: B - T, fill: "rgba(242,194,48,.10)" }, gP);
      sv("text", { x: cx, y: T + 13, "text-anchor": "middle", class: "bb-l", fill: "var(--w-hl)", text: "your grain" }, gP);
      for (const xe of [cx - g0, cx + g0]) sv("line", { x1: xe, x2: xe, y1: T, y2: B, stroke: "var(--w-hl)", "stroke-width": 1.6, "stroke-dasharray": "5 4" }, gP);
      for (let v = Math.ceil(lo); v <= hi; v++) {
        sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: v === 0 ? "var(--w-muted)" : "var(--w-line2)", "stroke-width": v === 0 ? 1.2 : 1 }, gP);
        if (v % (hi - lo > 8 ? 2 : 1) === 0) sv("text", { x: L - 8, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: `${v > 0 ? "+" : ""}${v}` }, gP);
      }
      // x across the beam: ticks at the bounds and the middle (the grain's column), as under the image of panel A
      for (const c0 of [x0, D.ix, x0 + span - 1]) {
        const xx = colP(c0);
        sv("line", { x1: xx, x2: xx, y1: B, y2: B + 5, stroke: "var(--w-muted)" }, gP);
        sv("text", { x: xx, y: B + 18, "text-anchor": "middle", class: "cr-tk", text: uOf(c0).toFixed(2) }, gP);
      }
      sv("text", { x: (L + R) / 2, y: B + 38, "text-anchor": "middle", class: "cr-ax", text: `x, across the beam (mm), along the dotted row of panel A, at y = ${uOf(D.iy).toFixed(2)} mm` }, gP);
      sv("text", { x: 16, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 16 ${(T + B) / 2})`, text: "T / T of the rock − 1 (%)" }, gP);
      for (let b = 0; b < nb; b++) {
        const d = ys[b].map((v, i) => isFinite(v) ? `${i && isFinite(ys[b][i - 1]) ? "L" : "M"}${colP(cols[i]).toFixed(1)},${Y(Math.max(lo, Math.min(hi, v))).toFixed(1)}` : "").join("");
        sv("path", { d, fill: "none", stroke: `rgb(${BAND_COL[b].join(",")})`, "stroke-width": 2, "stroke-linejoin": "round" }, gP);
      }
      noteB.innerHTML = avg
        ? "Each image is your grain and the rock around it in one band of wavelength (same gray scale for all), each pixel <b>averaged with its 8 neighbors</b>: a patch of the size of your grain, as the measurement does. Under each image: how much darker the grain is than the rock around it. Below, the row through the center of the grain (the dotted row of panel A), one curve per color: the dip is your grain. <b>Follow it from blue to red</b>: it deepens with the wavelength."
        : `The <b>raw pixels</b>: each one counted alone, with its own noise (± ${scat[0].toFixed(1)} % from one pixel to the next in the blue, ± ${scat[1].toFixed(1)} % in the red, where the beam has fewer neutrons; part of it is the rock itself, its tiny grains). The grain is barely darker than that: this is why the measurement never reads one pixel, but adds all the pixels of the grain.`;
    };
    redrawStrip();
    // C: the fit
    for (const key of Object.keys(D.fits)) kk[key] = D.fits[key].k;
    fitCtl.innerHTML = "";
    for (const [key, f] of Object.entries(D.fits)) {
      const r = el("div", { class: "cr-krow" }, fitCtl);
      el("span", { class: "cr-kl", html: `<i style="background:${f.color}"></i>${f.label}: scale` }, r);
      const sl = el("input", { type: "range", min: 0, max: (3 * Math.abs(f.k) + 1e-6).toFixed(4), step: (Math.abs(f.k) / 100 + 1e-7).toFixed(6), value: f.k }, r);
      const v = el("span", { class: "cr-kv" }, r);
      const best = el("button", { class: "bp-seg", text: "best" }, r);
      sl.oninput = () => { kk[key] = +sl.value; drawFit(); };
      best.onclick = () => { kk[key] = f.k; sl.value = f.k; drawFit(); };
      f._v = v;
    }
    drawFit();
  }
  function drawFit() {
    svF.innerHTML = "";
    const L = 70, R = 625, T = 16, B = 280, lo = 1, hi = 8;
    const all = D.c.map((v, i) => v + D.err[i]).concat(...Object.values(D.fits).map((f) => f.d_f.map((d) => d * kk[Object.keys(D.fits).find((k) => D.fits[k] === f)])));
    const ymax = Math.max(1, ...all) * 1.15, ymin = Math.min(0, ...D.c.map((v, i) => v - D.err[i])) * 1.1;
    const X = (l) => L + (R - L) * (l - lo) / (hi - lo), Y = (v) => B - (B - T) * (v - ymin) / (ymax - ymin);
    for (let k = 0; k <= 4; k++) { const v = ymin + (ymax - ymin) * k / 4; sv("line", { x1: L, x2: R, y1: Y(v), y2: Y(v), stroke: "var(--w-line)" }, svF); sv("text", { x: L - 6, y: Y(v) + 4, "text-anchor": "end", class: "cr-tk", text: v.toFixed(1) }, svF); }
    for (let l = 1; l <= 8; l++) sv("text", { x: X(l), y: B + 16, "text-anchor": "middle", class: "cr-tk", text: l }, svF);
    sv("text", { x: (L + R) / 2, y: 322, "text-anchor": "middle", class: "cr-ax", text: "wavelength λ (Å)" }, svF);
    sv("text", { x: 16, y: (T + B) / 2, "text-anchor": "middle", class: "cr-ax", transform: `rotate(-90 16 ${(T + B) / 2})`, text: "contrast of the grain (%)" }, svF);
    D.bands.forEach(([a, b], i) => sv("rect", { x: X(a), width: X(b) - X(a), y: T, height: B - T, fill: `rgba(${BAND_COL[i].join(",")},.06)` }, svF));
    const txt = [];
    for (const [key, f] of Object.entries(D.fits)) {
      const k = kk[key];
      // the raw shape (the scale of the best fit: thin dashed), and the curve scaled as chosen
      let d = "", d0 = "";
      D.lf.forEach((l, i) => { d += (i ? "L" : "M") + X(l).toFixed(1) + " " + Y(k * f.d_f[i]).toFixed(1); });
      sv("path", { d, fill: "none", stroke: f.color, "stroke-width": 2.4 }, svF);
      let chi = 0; D.lb.forEach((l, i) => { chi += ((D.c[i] - k * f.d_b[i]) / D.err[i]) ** 2; }); chi /= D.lb.length;
      f._v.innerHTML = `× ${(k / (f.k || 1)).toFixed(2)} of the best · misfit <b>${chi.toFixed(1)}</b>`;
      txt.push([f.label, chi]);
    }
    D.lb.forEach((l, i) => {
      sv("line", { x1: X(l), x2: X(l), y1: Y(D.c[i] - D.err[i]), y2: Y(D.c[i] + D.err[i]), stroke: "var(--w-red)", "stroke-width": 2 }, svF);
      sv("circle", { cx: X(l), cy: Y(D.c[i]), r: 5.5, fill: "var(--w-red)", stroke: "var(--w-on-acc)", "stroke-width": 1.2 }, svF);
    });
    sv("line", { x1: L, x2: R, y1: Y(0), y2: Y(0), stroke: "var(--w-muted)" }, svF);
    // the cursor
    const at = (f, k) => { const i = Math.min(D.lf.length - 2, Math.max(0, Math.floor((curL - D.lf[0]) / (D.lf[1] - D.lf[0])))), u = (curL - D.lf[i]) / (D.lf[1] - D.lf[0]); return k * (f.d_f[i] + u * (f.d_f[i + 1] - f.d_f[i])); };
    sv("line", { x1: X(curL), x2: X(curL), y1: T, y2: B, stroke: "var(--w-hl)", "stroke-width": 1.5, "stroke-dasharray": "5 4" }, svF);
    sv("rect", { x: X(curL) - 7, y: T - 2, width: 14, height: 10, rx: 3, fill: "var(--w-hl)" }, svF);
    const parts = [];
    for (const [key, f] of Object.entries(D.fits)) {
      const v = at(f, kk[key]);
      sv("circle", { cx: X(curL), cy: Y(v), r: 5, fill: f.color, stroke: "var(--w-on-acc)", "stroke-width": 1.5 }, svF);
      parts.push(`<span><i style="background:${f.color}"></i>${f.label}: <b>${v.toFixed(2)} %</b></span>`);
    }
    const bi = D.bands.findIndex(([a, b]) => curL >= a && curL <= b);
    if (bi >= 0) parts.push(`<span><i style="background:var(--w-red);border-radius:50%"></i>your point (${D.bands[bi][0]}–${D.bands[bi][1]} Å): <b>${D.c[bi].toFixed(1)} %</b> ± ${D.err[bi].toFixed(1)}</span>`);
    curTxt.innerHTML = `<span class="cr-curl">cursor λ = <b>${curL.toFixed(2)} Å</b></span>` + parts.join("") + `<span class="cr-hint">drag on the plot to move it</span>`;
    const [h, o] = txt;
    const best = Object.values(D.fits).map((f) => f.chi), both = Math.max(...best) < 2, none = Math.min(...best) > 2;
    say(both ? "Both curves pass through your points, each with its own scale: these colors alone do not tell the two suspects apart." :
      none ? "Neither curve passes through your points. Look at panel A: are the yellow pixels on your grain?" :
      `Only one curve passes through your points: <b>${D.fits[Object.keys(D.fits).find((k) => D.fits[k].chi === Math.min(...best))].label}</b>.`);
    fitTxt.innerHTML = `<b>How the page reads your images.</b> In each band of wavelength it adds the neutrons of the pixels of your grain (yellow, panel A) and of the rock around it (the cyan band), divides by the open beam, and compares the two: the <b>contrast</b> of the grain (panel B, then the points of panel C, with the error of the counting). Beside them, what each suspect would give: its Σ minus that of the matrix, computed by NCrystal for its composition, and multiplied by one <b>scale</b> (the thickness of the grain, unknown) chosen to pass as close as possible to your points. The <b>misfit</b> says how close: near 1, the curve passes through your points within their error bars; much larger, it cannot, whatever the scale. Here: ${h[0]} ${h[1].toFixed(1)}, ${o[0]} ${o[1].toFixed(1)}. Move a scale to see that no other value does better.`;
  }

  function fromData() {
    D = model.get("data");
    if (!D || !D.T) { show(0); return; }
    if (anim) cancelAnimationFrame(anim);
    if (D.replay) counting(analysis); else analysis();
  }
  const redo = el("button", { class: "bp-seg cr-redo", text: "↺ New settings" }, head);
  redo.onclick = () => show(0);
  model.on("change:data", fromData);
  model.on("change:busy", () => { go.disabled = model.get("busy"); stat.textContent = model.get("busy") ? "Counting on the instrument…" : ""; });
  model.on("change:status", () => { stat.textContent = model.get("status") || ""; });
  fromData();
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
