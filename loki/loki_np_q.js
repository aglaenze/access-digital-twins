// The Q bench of the nanoparticle modules (module 2, kit.q_bench): the student's own neutrons, detected by the rear
// bank in their file of the batch. A · the bank (the counts of the file) and forty of its neutrons to pick from;
// B · the neutron picked: its time of flight gives λ, its place the angle 2θ (the student computes both, checked
// here; its Q is the first question below the bench); then all its 1200 neutrons colored by λ, then by Q; C · test spheres of
// 8 nm seen at three wavelengths, against the angle, then against Q. Model "state": pick, lam (typed), tt (typed),
// lam_ok, tt_ok, color ("lam" | "q"), seen_q, axis ("angle" | "q").
function render({ model, el: root }) {
  const c = model.get("ctx"), nt = c.nt, H = c.h;
  const st = Object.assign({ pick: null, lam: null, tt: null, lam_ok: false, tt_ok: false, color: null, seen_q: false, axis: "angle" }, model.get("state") || {});
  const save = () => { model.set("state", Object.assign({}, st)); model.save_changes(); };
  root.classList.add("stl");
  el("div", { class: "stl-k", text: "Q, neutron by neutron · from your own file of the batch" }, root);
  const setStep = steps(root, ["pick a neutron", "its wavelength", "its angle", "its Q (the first question below)", "all your neutrons", "the same Q, other angles"]);
  const todo = el("div", { class: "stl-todo" }, root);
  const grid = el("div", { class: "stl-two" }, root);
  const pA = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "A · Your rear bank: the neutrons of your batch (5 m from the sample)" }, pA);
  const img = nt.img, Wd = 0.02 * img.nx, Hd = 0.02 * img.ny;
  const HH = 480, AL = 58, AT = 12, AB = HH - 46, AR = AL + Math.round((AB - AT) * Wd / Hd), WW = AR + 16;
  const svA = sv("svg", { viewBox: `0 0 ${WW} ${HH}`, class: "stl-svg np-click", style: `max-width:${WW}px` }, pA);
  const legA = el("div", { class: "np-legend" }, pA);
  const rowC = el("div", { class: "stl-row" }, pA);
  const pB = el("div", { class: "stl-p" }, grid);
  el("div", { class: "stl-h", text: "B · Your neutron" }, pB);
  const card = el("div", {}, pB);
  const pC = el("div", { class: "stl-p", style: "margin-top:12px" }, root);
  el("div", { class: "stl-h", text: "C · Test spheres of 8 nm (not your batch), seen at three wavelengths" }, pC);
  const svC = sv("svg", { viewBox: "0 0 820 300", class: "stl-svg" }, pC);
  const rowX = el("div", { class: "stl-row" }, pC);

  const X = (x) => AL + (AR - AL) * (x - img.x0) / Wd, Y = (y) => AB - (AB - AT) * (y - img.y0) / Hd;
  const r_ = (i) => Math.hypot(nt.x[i], nt.y[i]);
  const tt_ = (i) => Math.atan(r_(i) / nt.L2[i]);                      // 2θ (rad)
  const q_ = (i) => 4 * Math.PI * Math.sin(tt_(i) / 2) / nt.lam[i];
  const tof = (i) => 1e3 * nt.lam[i] * nt.L[i] / H;                    // ms
  const cand = []; for (let i = 0; i < nt.x.length && cand.length < 40; i++) if (r_(i) > 0.06 && r_(i) < 0.6) cand.push(i);
  // the image of the bank, gray levels of log(counts)
  const cv = document.createElement("canvas"); cv.width = img.nx; cv.height = img.ny;
  (() => {
    const ctx = cv.getContext("2d"), id = ctx.createImageData(img.nx, img.ny);
    let mx = 1; img.c.forEach((row) => row.forEach((v) => { if (v > mx) mx = v; }));
    for (let j = 0; j < img.ny; j++) for (let i = 0; i < img.nx; i++) {
      const v = img.c[img.ny - 1 - j][i], t = v > 0 ? Math.log10(v) / Math.log10(mx) : 0, g = Math.round(235 - 190 * t);
      const k = 4 * (j * img.nx + i); id.data[k] = g; id.data[k + 1] = g + 4; id.data[k + 2] = g + 10; id.data[k + 3] = 255;
    }
    ctx.putImageData(id, 0, 0);
  })();
  const url = cv.toDataURL();
  const hue = (t) => `hsl(${Math.round(260 - 250 * Math.max(0, Math.min(1, t)))} 80% 45%)`;
  function drawA() {
    svA.innerHTML = "";
    const im = sv("image", { x: AL, y: AT, width: AR - AL, height: AB - AT, preserveAspectRatio: "none", href: url }, svA);
    im.style.imageRendering = "pixelated";
    sv("rect", { x: AL, y: AT, width: AR - AL, height: AB - AT, fill: "none", stroke: "var(--w-line2)" }, svA);
    [-0.5, -0.25, 0, 0.25, 0.5].forEach((v) => { sv("line", { x1: X(v), x2: X(v), y1: AB, y2: AB + 5, stroke: "var(--w-muted)" }, svA); sv("text", { x: X(v), y: AB + 17, "text-anchor": "middle", class: "stl-tk", text: v }, svA); });
    [-0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75].forEach((v) => { sv("line", { x1: AL - 5, x2: AL, y1: Y(v), y2: Y(v), stroke: "var(--w-muted)" }, svA); sv("text", { x: AL - 8, y: Y(v) + 4, "text-anchor": "end", class: "stl-tk", text: v }, svA); });
    sv("text", { x: (AL + AR) / 2, y: HH - 8, "text-anchor": "middle", class: "stl-ax", text: "x, across the beam (m)" }, svA);
    sv("text", { x: 13, y: (AT + AB) / 2, "text-anchor": "middle", class: "stl-ax", transform: `rotate(-90 13 ${(AT + AB) / 2})`, text: "y, across the beam, up (m)" }, svA);
    legA.innerHTML = "";
    if (st.color) {
      const qs = nt.x.map((_, i) => q_(i)), lq0 = Math.log10(0.004), lq1 = Math.log10(0.3);
      for (let i = 0; i < nt.x.length; i++) {
        const t = st.color === "lam" ? (nt.lam[i] - 3) / 8.5 : (Math.log10(qs[i]) - lq0) / (lq1 - lq0);
        sv("circle", { cx: X(nt.x[i]), cy: Y(nt.y[i]), r: 2.2, fill: hue(t), opacity: 0.85 }, svA);
      }
      legA.innerHTML = st.color === "lam"
        ? `<span><i style="background:${hue(0)}"></i>λ = 3 Å</span><span><i style="background:${hue(0.5)}"></i>7 Å</span><span><i style="background:${hue(1)}"></i>11.5 Å</span>`
        : `<span><i style="background:${hue(0)}"></i>Q = 0.004 Å⁻¹</span><span><i style="background:${hue(0.5)}"></i>0.035</span><span><i style="background:${hue(1)}"></i>0.3 Å⁻¹</span>`;
    } else {
      cand.forEach((i) => {
        const on = st.pick === i;
        const d = sv("circle", { cx: X(nt.x[i]), cy: Y(nt.y[i]), r: on ? 7 : 4.5, fill: on ? "var(--w-hl)" : "#fff", stroke: on ? "var(--w-text)" : "var(--w-red)", "stroke-width": 1.6 }, svA);
        d.style.cursor = "pointer";
        d.addEventListener("click", () => { if (st.pick === i) return; st.pick = i; st.lam = st.tt = null; st.lam_ok = st.tt_ok = false; draw(); save(); });
      });
      legA.innerHTML = `<span><i style="background:#fff;border:1.5px solid var(--w-red)"></i>a neutron you can pick</span><span>gray: all the neutrons of your file (darker = more)</span>`;
    }
    if (st.pick != null) {
      const i = st.pick;
      sv("line", { x1: X(0), y1: Y(0), x2: X(nt.x[i]), y2: Y(nt.y[i]), stroke: "var(--w-hl)", "stroke-width": 2, "stroke-dasharray": "4 3" }, svA);
      sv("circle", { cx: X(0), cy: Y(0), r: 3, fill: "var(--w-text)" }, svA);
      sv("text", { x: (X(0) + X(nt.x[i])) / 2 + 6, y: (Y(0) + Y(nt.y[i])) / 2 - 6, class: "stl-t", text: `r = ${(100 * r_(i)).toFixed(1)} cm` }, svA);
    }
  }
  function drawB() {
    card.innerHTML = "";
    if (st.pick == null) { el("div", { class: "stl-cap", text: "Click one of the white neutrons on the bank." }, card); return; }
    const i = st.pick;
    el("div", { class: "np-eq", html: `Detected <b>${tof(i).toFixed(2)} ms</b> after the pulse left the source · flight path, source to its pixel: <b>L = ${nt.L[i].toFixed(2)} m</b><br>`
      + `Its pixel: x = ${(100 * nt.x[i]).toFixed(1)} cm, y = ${(100 * nt.y[i]).toFixed(1)} cm, so <b>r = ${(100 * r_(i)).toFixed(1)} cm</b> from the beam · sample to pixel: <b>L₂ = ${nt.L2[i].toFixed(3)} m</b>` }, card);
    // step 1: λ
    const r1 = el("div", { class: "stl-row" }, card);
    el("span", { class: "stl-l", html: "<b>1.</b> its wavelength λ" }, r1);
    const i1 = el("input", { class: "np-in", type: "text", value: st.lam ?? "" }, r1);
    el("span", { class: "stl-tk", text: "Å" }, r1);
    const b1 = el("button", { class: "stl-seg", text: "Check" }, r1);
    const f1 = el("div", { class: "stl-fb" }, card);
    el("div", { class: "stl-cap", html: "A neutron of wavelength λ (Å) has the speed v = 3956 / λ (m/s): it takes t = L / v to fly L meters, so <b>λ = 3956 t / L</b>, t in seconds." }, card);
    const lamT = nt.lam[i];
    const show1 = () => {
      if (st.lam == null) return;
      const v = +st.lam;
      if (Math.abs(v - lamT) / lamT < 0.015) { st.lam_ok = true; f1.className = "stl-fb ok"; f1.innerHTML = `λ = 3956 × t / L = 3956 × ${(tof(i) / 1e3).toFixed(5)} s / ${nt.L[i].toFixed(2)} m = <b>${lamT.toFixed(2)} Å</b>.`; }
      else { f1.className = "stl-fb no"; f1.innerHTML = Math.abs(v - lamT * 1e3) / (lamT * 1e3) < 0.02 ? "Convert t to seconds first: ms × 10⁻³." : Math.abs(v - 1 / lamT) < 0.02 * (1 / lamT) ? "Upside down: λ = 3956 t / L." : `Not ${v} Å. λ = 3956 × t / L, with t in seconds and L in meters.`; }
    };
    b1.onclick = () => { st.lam = i1.value.replace(",", "."); show1(); draw(); save(); };
    show1();
    if (!st.lam_ok) return;
    // step 2: 2θ
    const r2 = el("div", { class: "stl-row" }, card);
    el("span", { class: "stl-l", html: "<b>2.</b> its angle 2θ" }, r2);
    const i2 = el("input", { class: "np-in", type: "text", value: st.tt ?? "" }, r2);
    el("span", { class: "stl-tk", text: "degrees" }, r2);
    const b2 = el("button", { class: "stl-seg", text: "Check" }, r2);
    const f2 = el("div", { class: "stl-fb" }, card);
    el("div", { class: "stl-cap", html: "The neutron left the sample at the angle 2θ to the beam and flew L₂ to reach r: <b>tan 2θ = r / L₂</b>." }, card);
    const ttT = tt_(i) * 180 / Math.PI;
    const show2 = () => {
      if (st.tt == null) return;
      const v = +st.tt;
      if (Math.abs(v - ttT) / ttT < 0.02) { st.tt_ok = true; f2.className = "stl-fb ok"; f2.innerHTML = `2θ = arctan(r / L₂) = arctan(${r_(i).toFixed(4)} / ${nt.L2[i].toFixed(3)}) = <b>${ttT.toFixed(3)}°</b>: a small angle indeed.`; }
      else { f2.className = "stl-fb no"; f2.innerHTML = Math.abs(v - tt_(i)) / tt_(i) < 0.02 ? "That is in radians: the box asks degrees (× 180 / π)." : Math.abs(v - ttT / 2) / ttT < 0.02 ? "That is θ: the box asks the whole angle 2θ." : `Not ${v}°. 2θ = arctan(r / L₂), r and L₂ in meters.`; }
    };
    b2.onclick = () => { st.tt = i2.value.replace(",", "."); show2(); draw(); save(); };
    show2();
    if (!st.tt_ok) return;
    el("div", { class: "np-eq", html: `<b>3.</b> Its scattering vector Q = 4π sin θ / λ (θ: half of your 2θ) is <b>the first question</b> below this bench.` }, card);
  }
  function drawC() {
    svC.innerHTML = ""; rowX.innerHTML = "";
    if (!st.seen_q) { sv("text", { x: 410, y: 150, "text-anchor": "middle", class: "stl-t", text: "(after step 5)" }, svC); return; }
    const byQ = st.axis === "q", lams = [4, 7, 10], cols = ["var(--w-blue)", "var(--w-green)", "var(--w-red)"];
    const f = frame(svC, { W: 820, H: 300, x: byQ ? [0, 0.12] : [0, 6], y: [1e-4, 1.5], logy: true, xticks: byQ ? [0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.12] : [0, 1, 2, 3, 4, 5, 6], xt: byQ ? "scattering vector Q (Å⁻¹)" : "scattering angle 2θ (degrees)", yt: "neutrons, relative to Q = 0" });
    lams.forEach((l, k) => {
      const xs = [], ys = [];
      for (let a = 0.01; a <= 6; a += 0.01) { const q = 4 * Math.PI * Math.sin(a * Math.PI / 360) / l; xs.push(byQ ? q : a); ys.push(Psphere(q * c.demo_R)); }
      curve(f, xs, ys, { color: cols[k], w: byQ ? 2.6 - 0.6 * k : 2 });
      sv("text", { x: f.R - 8, y: f.T + 16 + 16 * k, "text-anchor": "end", class: "stl-t", fill: cols[k], text: `λ = ${l} Å` }, f.g).style.fill = cols[k];
    });
    const b1 = el("button", { class: "stl-seg" + (!byQ ? " on" : ""), text: "against the angle 2θ" }, rowX);
    const b2 = el("button", { class: "stl-seg" + (byQ ? " on" : ""), text: "against Q" }, rowX);
    b1.onclick = () => { st.axis = "angle"; drawC(); save(); };
    b2.onclick = () => { st.axis = "q"; drawC(); save(); words(); };
    el("span", { class: "stl-cap", text: "Compare the three curves in both views, then answer below the bench." }, rowX);
  }
  function words() {
    rowC.innerHTML = "";
    if (st.pick == null) { setStep(0); todo.innerHTML = "Each dot of the bank is a neutron of <b>your</b> file. <b>Click one</b> of the white ones: what does LoKI know about it?"; return; }
    if (!st.lam_ok) { setStep(1); todo.innerHTML = "LoKI knows <b>when</b> your neutron arrived and <b>where</b>. First its wavelength, from its time of flight (B)."; return; }
    if (!st.tt_ok) { setStep(2); todo.innerHTML = "Now the angle by which the sample deflected it, from its place on the bank (B)."; return; }
    setStep(st.seen_q ? (st.axis === "q" ? 6 : 5) : 3);
    todo.innerHTML = st.seen_q ? "In C, the same test particles at three wavelengths: <b>switch between the angle and Q</b>." : "Answer <b>Q2</b> below with your neutron. Then color <b>all</b> your neutrons: first by wavelength, then by Q.";
    const b1 = el("button", { class: "stl-seg" + (st.color === "lam" ? " on" : ""), text: "color all by λ" }, rowC);
    const b2 = el("button", { class: "stl-seg" + (st.color === "q" ? " on" : ""), text: "color all by Q" }, rowC);
    const b0 = el("button", { class: "stl-seg" + (!st.color ? " on" : ""), text: "pick a neutron" }, rowC);
    b1.onclick = () => { st.color = "lam"; draw(); save(); };
    b2.onclick = () => { st.color = "q"; st.seen_q = true; draw(); save(); };
    b0.onclick = () => { st.color = null; draw(); save(); };
    if (st.color) el("span", { class: "stl-cap", text: st.color === "lam" ? "Each dot: one of your neutrons, colored by its wavelength λ." : "Each dot: one of your neutrons, colored by its Q = 4π sin θ / λ." }, rowC);
  }
  function draw() { drawA(); drawB(); drawC(); words(); }
  draw();
}

export default { render };
