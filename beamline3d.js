// The instrument in 3D (her request of 2026-12-11: "a 3D view one can turn"), for the introductions to ODIN and LoKI
// (intro_widgets.beamline_3d). The geometry is that of the official McStas models (gen_beamline3d.py ->
// odin/beamline3d.json, loki/beamline3d.json): every guide element with its real profile, every chopper disc with its
// slits, LoKI's benders, apertures and nine detector panels. What the models do not draw (the target wheel, the
// stages, the camera box, the sample) is drawn schematically and says so when clicked.
// The neutrons are drawn, not simulated: each dot flies at the true speed of its wavelength (slowed down), from pulses
// 1/14 s apart, and stops where a chopper, a slit or a detector stops it (ODIN: natural mode, band-pass choppers;
// LoKI: 3-11.5 Å, 3 m collimation; the scattering at LoKI's sample is for illustration).
// three.js is served by Voila with the app's template (voila/templates/twin/static/vendor, MIT license).

const STATIC = "voila/templates/twin/static/";
function staticBase() {
  const e = document.querySelector(`link[href*="${STATIC}"], script[src*="${STATIC}"]`);
  const u = e ? (e.href || e.src) : null;
  return u ? u.slice(0, u.indexOf(STATIC) + STATIC.length) : new URL(STATIC, location.origin + "/").href;
}
let THREE_P = null;
const loadThree = () => (THREE_P = THREE_P || import(staticBase() + "vendor/three.module.min.js"));

const H_OVER_M = 3956.034, PERIOD = 1 / 14, TAU = 2.86e-3;
const INK = "#1B1F24", GREEN = "#1E7B4E", ORANGE = "#C7711A", BLUE = "#2F5FB3", PURPLE = "#7A3FB0", RED = "#B4562B";
const FAMILY = { wfm: GREEN, fo: BLUE, bp: PURPLE, t0: "#3C4148", loki: BLUE };
const BANK = { front: BLUE, middle: ORANGE, rear: GREEN };

const CSS = `
.b3{font:14px/1.4 var(--jp-ui-font-family,system-ui,sans-serif);color:${INK};border:1px solid #D9DED9;border-radius:10px;
  overflow:hidden;background:#fff;margin:6px 0 14px}
.b3:fullscreen{border-radius:0;display:flex;flex-direction:column}
.b3 .b3-top{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:8px 10px;border-bottom:1px solid #E6EAE6;background:#F7F9F7}
.b3 .b3-title{font-weight:600;margin-right:8px}
.b3 button{font:inherit;font-size:13px;border:1px solid #CBD3CB;background:#fff;border-radius:6px;padding:3px 9px;cursor:pointer;color:${INK}}
.b3 button:hover{border-color:${GREEN}}
.b3 button.on{background:${GREEN};border-color:${GREEN};color:#fff}
.b3 .b3-stage{position:relative;height:540px;background:linear-gradient(#EEF2F6,#FBFCFD 70%);touch-action:none}
.b3:fullscreen .b3-stage{flex:1;height:auto}
.b3 canvas{display:block;width:100%;height:100%;cursor:grab}
.b3 canvas.drag{cursor:grabbing}
.b3 canvas.hot{cursor:pointer}
.b3 .b3-labels{position:absolute;inset:0;pointer-events:none;overflow:hidden}
.b3 .b3-lab{position:absolute;transform:translate(-50%,-100%);white-space:nowrap;font-size:12px;padding:1px 6px;border-radius:4px;
  background:rgba(255,255,255,.88);border:1px solid rgba(0,0,0,.12);box-shadow:0 1px 2px rgba(0,0,0,.08)}
.b3 .b3-lab.tick{background:none;border:none;box-shadow:none;color:#6B746B;font-size:11px;transform:translate(-50%,0)}
.b3 .b3-info{position:absolute;right:10px;top:10px;width:300px;max-height:calc(100% - 20px);overflow:auto;background:rgba(255,255,255,.96);
  border:1px solid #D9DED9;border-radius:8px;padding:10px 12px;box-shadow:0 2px 10px rgba(0,0,0,.08);display:none}
.b3 .b3-info h4{margin:0 0 4px;font-size:14px}
.b3 .b3-info .x{position:absolute;right:6px;top:4px;border:none;background:none;font-size:16px;padding:0 4px}
.b3 .b3-info .note{color:#6B746B;font-size:12px;margin-top:6px}
.b3 .b3-clock{position:absolute;left:10px;top:10px;background:rgba(255,255,255,.88);border-radius:6px;padding:3px 8px;font-size:12px;
  font-variant-numeric:tabular-nums}
.b3 .b3-legend{position:absolute;left:10px;bottom:10px;background:rgba(255,255,255,.9);border-radius:6px;padding:5px 8px;font-size:12px}
.b3 .b3-legend .bar{width:190px;height:9px;border-radius:3px;margin:3px 0 1px}
.b3 .b3-legend .ends{display:flex;justify-content:space-between;color:#6B746B;font-size:11px}
.b3 .b3-hint{position:absolute;right:10px;bottom:10px;color:#6B746B;font-size:12px;background:rgba(255,255,255,.8);border-radius:6px;padding:2px 8px}
.b3 .b3-bar{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;padding:8px 10px;border-top:1px solid #E6EAE6;background:#F7F9F7;font-size:13px}
.b3 .grp{display:flex;gap:4px;align-items:center}
.b3 .msg{padding:30px;color:#6B746B}
`;

function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "text") e.textContent = v; else if (k === "html") e.innerHTML = v; else e.setAttribute(k, v);
  }
  if (parent) parent.appendChild(e);
  return e;
}

// color of a wavelength: violet (short) -> red (long), 1 to 12 Å
function lamColor(T, lam) {
  const f = Math.min(1, Math.max(0, (lam - 1) / 11));
  return new T.Color().setHSL(0.75 * (1 - f), 0.85, 0.5);
}
// a cold spectrum: f(λ) ∝ λ^-5 exp(-a/λ²), peak near 2.4 Å (illustration), drawn between lo and hi
function drawLam(lo, hi) {
  const a = 2.4 * 2.4 * 2.5, fmax = Math.pow(2.4, -5) * Math.exp(-a / 5.76);
  for (;;) {
    const l = lo + Math.random() * (hi - lo);
    if (Math.random() * fmax <= Math.pow(l, -5) * Math.exp(-a / (l * l))) return l;
  }
}
const rnd = (a = -1, b = 1) => a + Math.random() * (b - a);

// =================================================================================================== the scene
function makeScene(T, ctx) {
  const geo = ctx.geo, odin = geo.instrument === "odin";
  const root = new T.Group();
  const parts = [];          // {name, info, note, objs, anchor (local Vector3), near (m), labelled}
  const spin = [];           // {obj, nu, on}
  const mat = {
    metal: (c, o = {}) => new T.MeshStandardMaterial(Object.assign({ color: c, metalness: 0.45, roughness: 0.45 }, o)),
    glass: (c, op) => new T.MeshStandardMaterial({ color: c, transparent: true, opacity: op, depthWrite: false,
                                                   side: T.DoubleSide, metalness: 0.2, roughness: 0.3 }),
    line: (c, op = 1) => new T.LineBasicMaterial({ color: c, transparent: op < 1, opacity: op }),
  };
  function part(name, info, objs, anchor, near = 1e9, note = "", label = name) {
    const p = { name, info, note, objs: [].concat(objs), anchor, near, label };
    for (const o of p.objs) { o.traverse((m) => { if (m.isMesh) m.userData.part = p; }); root.add(o); }
    parts.push(p);
    return p;
  }
  function box(w, h, d, material, x, y, z) {
    const m = new T.Mesh(new T.BoxGeometry(w, h, d), material);
    m.position.set(x, y, z);
    return m;
  }
  function cyl(r, len, material, x, y, z, axis = "z", seg = 40) {
    const m = new T.Mesh(new T.CylinderGeometry(r, r, len, seg), material);
    if (axis === "z") m.rotation.x = Math.PI / 2;
    if (axis === "x") m.rotation.z = Math.PI / 2;
    m.position.set(x, y, z);
    return m;
  }

  // ---- guides: tapered boxes through the stations [z, xc, yc, hw, hh], with their edges as lines
  function guideMesh(list, color, op) {
    const pos = [], edges = [];
    for (const g of list) {
      const st = g.st;
      for (let i = 0; i + 1 < st.length; i++) {
        const c = (s) => [[s[1] - s[3], s[2] - s[4], s[0]], [s[1] + s[3], s[2] - s[4], s[0]],
                          [s[1] + s[3], s[2] + s[4], s[0]], [s[1] - s[3], s[2] + s[4], s[0]]];
        const A = c(st[i]), B = c(st[i + 1]);
        for (let k = 0; k < 4; k++) {
          const a0 = A[k], a1 = A[(k + 1) % 4], b0 = B[k], b1 = B[(k + 1) % 4];
          pos.push(...a0, ...a1, ...b1, ...a0, ...b1, ...b0);
          edges.push(...a0, ...b0);
        }
        if (i === 0 || i + 2 === st.length) {            // the rims of each element
          const R = i === 0 ? A : B;
          for (let k = 0; k < 4; k++) edges.push(...R[k], ...R[(k + 1) % 4]);
        }
      }
    }
    const g1 = new T.BufferGeometry();
    g1.setAttribute("position", new T.Float32BufferAttribute(pos, 3));
    g1.computeVertexNormals();
    const g2 = new T.BufferGeometry();
    g2.setAttribute("position", new T.Float32BufferAttribute(edges, 3));
    return [new T.Mesh(g1, mat.glass(color, op)), new T.LineSegments(g2, mat.line("#9C7A45", 0.9))];
  }

  // ---- a chopper disc with its slits (notches cut in the rim), a hub and a motor behind it
  function disc(c, thick = 0.02) {
    const sl = c.slits.map((s) => [s[0], s[1], s[2]]);
    const inSlit = (a) => {
      for (const [a0, a1, r0] of sl) {
        let d = a - a0; d -= 2 * Math.PI * Math.floor(d / (2 * Math.PI));
        let w = a1 - a0; w -= 2 * Math.PI * Math.floor(w / (2 * Math.PI));
        if (d <= w) return r0;
      }
      return null;
    };
    const angles = [];
    for (let k = 0; k < 360; k++) angles.push((k / 360) * 2 * Math.PI - Math.PI);
    for (const [a0, a1] of sl) for (const a of [a0, a1]) for (const e of [-1e-4, 1e-4]) angles.push(a + e);
    angles.sort((x, y) => x - y);
    const shape = new T.Shape();
    angles.forEach((a, k) => {
      const r = inSlit(a) ?? c.r;
      const x = r * Math.cos(a), y = r * Math.sin(a);
      if (k === 0) shape.moveTo(x, y); else shape.lineTo(x, y);
    });
    const g = new T.ExtrudeGeometry(shape, { depth: thick, bevelEnabled: false, curveSegments: 1 });
    g.translate(0, 0, -thick / 2);
    const col = FAMILY[c.family] || BLUE;
    const rot = new T.Group();
    rot.add(new T.Mesh(g, mat.metal(col, { metalness: 0.35, roughness: 0.5 })));
    rot.add(cyl(0.07, thick * 2.2, mat.metal("#B9C0C8"), 0, 0, 0));
    const grp = new T.Group();
    grp.position.set(c.c[0], c.c[1], c.z);
    grp.add(rot);
    grp.add(cyl(0.11, 0.26, mat.metal("#6E7781"), 0, 0, 0.16));          // the motor (schematic)
    return { grp, rot };
  }

  // ---- floor, distance ticks
  const zmax = odin ? 66 : 35, floorY = odin ? -1.25 : -1.6;
  const floor = new T.Mesh(new T.PlaneGeometry(14, zmax + 10), new T.MeshStandardMaterial({ color: "#E9ECEF", roughness: 1 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, floorY, zmax / 2 - 2);
  root.add(floor);
  const grid = [];
  for (let z = 0; z <= zmax; z += 1) grid.push(-7, floorY + 0.002, z, 7, floorY + 0.002, z);
  for (let x = -7; x <= 7; x += 1) grid.push(x, floorY + 0.002, -5, x, floorY + 0.002, zmax + 3);
  const gg = new T.BufferGeometry();
  gg.setAttribute("position", new T.Float32BufferAttribute(grid, 3));
  root.add(new T.LineSegments(gg, mat.line("#C9CFD6", 0.7)));
  const ticks = [];
  for (let z = 0; z <= zmax; z += (odin ? 10 : 5)) ticks.push({ text: `${z} m`, pos: new T.Vector3(-1.6, floorY, z) });
  const beamAxis = new T.BufferGeometry();

  // ---- the source (both instruments sit at the same ESS source)
  const src = odin ? [0, 0, 0] : geo.source;
  const moder = box(0.2, 0.03, 0.12, new T.MeshStandardMaterial({ color: "#5BA3D9", emissive: "#2E6FA8", emissiveIntensity: 0.3 }),
                    src[0], src[1], src[2]);
  const wheel = new T.Group();
  wheel.add(cyl(1.25, 0.1, mat.metal("#8D9399", { transparent: true, opacity: 0.55 }), 0, 0, 0, "y", 64));
  for (let k = 0; k < 36; k++) {                                         // its tungsten sectors (schematic)
    const s = box(0.5, 0.11, 0.03, mat.metal("#6F757B"), 0, 0, 0);
    s.position.set(0.95 * Math.cos(k * Math.PI / 18), 0, 0.95 * Math.sin(k * Math.PI / 18));
    s.rotation.y = -k * Math.PI / 18;
    wheel.add(s);
  }
  wheel.position.set(src[0] + 0.9, src[1] - 0.14, src[2] - 0.85);
  const flash = new T.PointLight("#ffb070", 0, 4);
  flash.position.set(src[0], src[1] - 0.1, src[2]);
  root.add(flash);
  spin.push({ obj: wheel, axis: "y", nu: 23 / 60, on: true });          // the wheel turns at 23 turns per minute
  const pSource = part("Source: moderator and target", `
    Protons from the ESS accelerator hit a rotating <b>tungsten wheel</b> <b>14 times per second</b>, for 2.86 ms each
    time. Each hit knocks neutrons out of the nuclei. They are far too fast; the <b>moderator</b> (blue, 3 cm high:
    cold hydrogen at −253 °C next to water) slows them down to a few km/s before they leave toward the instruments.
    The moderator is the source that ${odin ? "ODIN" : "LoKI"} sees.`,
    [moder, wheel], new T.Vector3(src[0], src[1] + 0.05, src[2]), 1e9,
    "Drawn: the moderator's size is that of the McStas source; the wheel and its place are schematic.");

  // ---- guides and choppers (from the McStas drawing)
  const gm = guideMesh(geo.guides, "#D9B97E", odin ? 0.45 : 0.5);
  const firstG = geo.guides[0].st[0], lastG = geo.guides[geo.guides.length - 1].st.slice(-1)[0];
  const choppers = [];
  for (const c of geo.choppers) {
    const d = disc(c);
    choppers.push(Object.assign({ data: c }, d));
    spin.push({ obj: d.rot, axis: "z", nu: c.nu, on: !odin || c.family === "bp" || c.family === "t0", family: c.family });
  }

  if (odin) {
    part("Neutron guide", `
      A tube of <b>supermirrors</b> (glass coated with many thin layers of nickel and titanium) that reflect neutrons
      hitting them at small angles: it carries the beam from 2 m to <b>49 m</b> with little loss. Its section, drawn here
      as in the McStas model, changes along the way: <b>elliptic</b> parts open up to about 8 cm × 7 cm and close again,
      to carry the beam far and to focus it toward the pinhole.`,
      gm, new T.Vector3(0, 0.12, 40), 1e9, "Geometry: every element of the official McStas model of ODIN.");
    const fam = {
      wfm: ["WFM chopper", "Two discs 30 cm apart (56 turns per second, six slits each) that cut the 2.86 ms pulse into six short ones: "
            + "the <b>wavelength-frame-multiplication</b> (WFM) mode, for a finer wavelength resolution. Not used in the natural mode: here they stand still."],
      fo: ["Frame-overlap chopper", "Keeps the six short pulses of the WFM mode apart, so that they do not overlap at the camera. "
           + "Not used in the natural mode: here it stands still."],
      bp: ["Band-pass chopper", "Turns at 7 turns per second, half the pulse rate: it lets through <b>one pulse in two</b>, "
           + "and only <b>1 to 9 Å</b> of it. So the slow neutrons of a pulse reach the camera before the fast ones of the next: "
           + "the arrival time gives the wavelength without doubt (module 5). In the natural and WFM modes."],
      t0: ["T0 chopper", "A heavy rotor closed at the moment of the proton impact: it stops the flash of very fast neutrons and "
           + "gamma rays that come straight from the target. In the natural and WFM modes."],
    };
    part("Choppers · 7 to 33 m", `Ten choppers between 7 and 33 m (the T0 has two discs), of four kinds (click one): <b>WFM</b> (green),
      <b>frame overlap</b> (blue), <b>band-pass</b> (purple) and <b>T0</b> (dark). In the natural mode only the band-pass
      choppers and the T0 turn.`, [], new T.Vector3(0, 1.75, 20), 1e9, "", "Choppers · 7 to 33 m");
    for (const c of choppers) {
      const [title, text] = fam[c.data.family];
      part(`${c.data.label} · ${c.data.z.toFixed(2)} m`, `<b>${title}</b>, ${c.data.z.toFixed(2)} m from the source, `
           + `${c.data.nu} turns per second, a disc of ${(2 * c.data.r).toFixed(1)} m. ${text}`, c.grp,
           new T.Vector3(c.data.c[0], c.data.c[1] + c.data.r + 0.05, c.data.z), 9,
           "Disc, slits and position: the official McStas model of ODIN.", c.data.label);
    }
    // ---- downstream of the guide (not drawn by the model: from its distances)
    const PIN = 50.0, D = 0.03;
    const steel = mat.metal("#4A5058");
    const blades = [box(0.3, 0.12, 0.05, steel, 0, D / 2 + 0.06, PIN), box(0.3, 0.12, 0.05, steel, 0, -D / 2 - 0.06, PIN),
                    box(0.12, D, 0.05, steel, D / 2 + 0.06, 0, PIN), box(0.12, D, 0.05, steel, -D / 2 - 0.06, 0, PIN)];
    part("Pinhole · 50 m", `An opening of <b>10 to 40 mm</b> made by movable blades (30 mm drawn). Seen from the sample it is
      the source of the beam: the smaller it is, the sharper the picture and the fewer the neutrons (module 3). With
      L = 10.5 m to position 1, the 30 mm pinhole gives L/D = 350.`, blades, new T.Vector3(0, 0.14, PIN), 1e9,
      "Drawn from the distances of the twin; the blades are schematic.");
    // the beam after the pinhole: 27 cm × 22 cm at position 1 (recorded beam of the twin, module 2)
    const cone = (zEnd) => {
      const f = (zEnd - PIN) / 10.5, hw = D / 2 + (0.135 - D / 2) * f, hh = D / 2 + (0.111 - D / 2) * f;
      const a = [[-D / 2, -D / 2, PIN], [D / 2, -D / 2, PIN], [D / 2, D / 2, PIN], [-D / 2, D / 2, PIN]];
      const b = [[-hw, -hh, zEnd], [hw, -hh, zEnd], [hw, hh, zEnd], [-hw, hh, zEnd]];
      const p = [];
      for (let k = 0; k < 4; k++) p.push(...a[k], ...a[(k + 1) % 4], ...b[(k + 1) % 4], ...a[k], ...b[(k + 1) % 4], ...b[k]);
      const g = new T.BufferGeometry();
      g.setAttribute("position", new T.Float32BufferAttribute(p, 3));
      g.computeVertexNormals();
      return new T.Mesh(g, new T.MeshBasicMaterial({ color: "#7CC49A", transparent: true, opacity: 0.13, depthWrite: false, side: T.DoubleSide }));
    };
    const beams = [cone(60.5), cone(64.0)];
    root.add(beams[0]); root.add(beams[1]);
    // the sample stage and the camera box (schematic), at position 1 or 2
    const station = new T.Group();
    const stage = new T.Group();
    stage.add(cyl(0.28, 0.06, mat.metal("#7B848D"), 0, floorY + 0.03, 0, "y"));
    stage.add(box(0.22, -floorY - 0.17, 0.22, mat.metal("#9AA3AC"), 0, (floorY - 0.14) / 2, 0));
    stage.add(cyl(0.12, 0.05, mat.metal("#C3CAD1"), 0, -0.115, 0, "y"));
    const sample = cyl(0.01, 0.04, mat.metal("#3A3F44", { metalness: 0.2 }), 0, -0.07, 0, "y", 24);
    sample.scale.set(1, 1, 1);
    stage.add(cyl(0.004, 0.06, mat.metal("#C3CAD1"), 0, -0.06, 0, "y", 12));
    const holder = new T.Group(); holder.add(sample); holder.position.y = 0.07;
    stage.add(holder);
    spin.push({ obj: stage, axis: "y", nu: 0.25, on: true, slowIndependent: true });   // a tomography turns the sample
    const cam = new T.Group();
    const scint = box(0.1, 0.1, 0.004, new T.MeshStandardMaterial({ color: "#58C98A", emissive: "#1E7B4E", emissiveIntensity: 0.25 }), 0, 0, 0.05);
    cam.add(scint);
    cam.add(box(0.34, 0.34, 0.012, mat.metal("#2F343A"), 0, 0, 0.044).translateY(0));
    const housing = box(0.34, 0.34, 0.36, mat.metal("#2F343A", { transparent: true, opacity: 0.35 }), 0, 0, 0.23);
    cam.add(housing);
    const mirror = box(0.3, 0.42, 0.006, new T.MeshStandardMaterial({ color: "#DDE6EE", metalness: 0.9, roughness: 0.05 }), 0, 0, 0.23);
    mirror.rotation.x = -Math.PI / 4;
    cam.add(mirror);
    cam.add(cyl(0.06, 0.26, mat.metal("#15181B"), 0, 0.3, 0.23, "y"));           // the lens, looking at the mirror
    cam.add(box(0.16, 0.14, 0.18, mat.metal("#22262B"), 0, 0.5, 0.23));           // the camera
    station.add(stage); station.add(cam);
    root.add(station);
    const pStation = part("Sample and camera", `The <b>sample</b> stands on a stage that moves it and turns it (for a
      tomography). Just behind it (5 cm) the <b>scintillator</b> (green) turns each neutron into a flash of light; a
      <b>mirror</b> sends the light up to the <b>camera</b>, out of the beam. The lens sets the field of view: 2 cm
      to about 30 cm (module 6). Two measuring positions: <b>60.5 m</b> (L = 10.5 m) and <b>64 m</b> (L = 14 m).`,
      [], new T.Vector3(0, 0.62, 60.5), 1e9, "Schematic: the twin does not draw the stage and the camera box.");
    station.traverse((m) => { if (m.isMesh) m.userData.part = pStation; });
    return { root, parts, spin, ticks, flash, choppers, floorY, odin, station, beams, pStation, scint, PIN, D, lastG, firstG,
             setPosition(k) {
               const z = k === 2 ? 64.0 : 60.5;
               station.position.z = z;
               beams[0].visible = k !== 2; beams[1].visible = k === 2;
               pStation.anchor.set(0, 0.62, z);
               return z;
             } };
  }

  // ------------------------------------------------------------------------------------------------- LoKI
  part("Benders and guides", `<b>Two vertical benders</b> (curved guides, radius 61 m) and straight guides of
    supermirrors, 3 cm × 2.5 cm, carry the beam from 1.9 m to the collimation. The benders turn it slightly, so that
    the sample does not see the source in a straight line: fast neutrons and gamma rays go straight on into the
    shielding. The sample stands <b>55 cm lower</b> than the moderator.`, gm, new T.Vector3(0, 0.6, 8.5), 1e9,
    "Geometry: every element of LOKI_main.instr (official McStas model of LoKI).");
  part("Choppers", `Two pairs of discs (6.4 m and 15.2 m) that choose the wavelengths of each pulse (click one).`, [],
       new T.Vector3(0, 0.75, 10.8), 1e9, "", "Choppers · 6.4 and 15.2 m");
  for (const c of choppers) {
    const pair = c.data.id.startsWith("c1") ? 1 : 2;
    const open = pair === 1 ? 120 : 190;
    part(`${c.data.label} · ${c.data.z.toFixed(1)} m`, `<b>${c.data.label}</b>, ${c.data.z.toFixed(2)} m from the
      source: one of two discs 2.5 cm apart turning at <b>14 turns per second</b> (one turn per pulse), with one opening
      of ${open}°. The two pairs (6.4 m and 15.2 m) open only for the neutrons of one pulse that have the chosen
      wavelengths (<b>3 to 11.5 Å</b> by default): the slow ones of a pulse cannot mix with the fast ones of the next.`,
      c.grp, new T.Vector3(c.data.c[0], c.data.c[1] + c.data.r + 0.05, c.data.z), 7,
      "Disc, opening and position: LOKI_main.instr.", c.data.label);
  }
  const ap = geo.apertures, steel = mat.metal("#4A5058");
  const apObjs = [];
  for (const a of ap) {
    const big = 0.11, th = 0.03;
    apObjs.push(box(big * 2, big - a.hh, th, steel, 0, (big + a.hh) / 2, a.z), box(big * 2, big - a.hh, th, steel, 0, -(big + a.hh) / 2, a.z),
                box(big - a.hw, 2 * a.hh, th, steel, (big + a.hw) / 2, 0, a.z), box(big - a.hw, 2 * a.hh, th, steel, -(big + a.hw) / 2, 0, a.z));
  }
  part("Collimation", `The beam is shaped by <b>two apertures</b>: a source aperture (3 cm × 2.5 cm) <b>3, 5 or 8 m</b>
    before the sample, and the sample aperture (1 cm) just in front of it. The longer the distance, the more parallel
    the beam and the fewer the neutrons (module 4). Drawn: the 3 m setting of the model, with the flight tubes up to
    the sample.`, apObjs, new T.Vector3(0, 0.16, 20.5), 9, "Positions and openings: LOKI_main.instr (collen = 3 m).");
  const S = 23.52;
  const cuv = new T.Group();
  cuv.add(box(0.012, 0.04, 0.002, mat.glass("#9CC9E8", 0.55), 0, 0, S));
  cuv.add(box(0.5, 0.3, 0.18, mat.metal("#AEB6BE", { transparent: true, opacity: 0.6 }), 0, -0.2, S));
  cuv.add(box(0.12, -floorY - 0.35, 0.12, mat.metal("#8C959E"), 0, (floorY - 0.35) / 2, S));
  part("Sample · 23.5 m", `The sample: a liquid in a thin quartz <b>cuvette</b> (1 to 2 mm thick), on a sample changer
    that holds several of them. Most neutrons go straight through; a few are scattered by small angles, by the
    particles in the liquid: that is what LoKI measures.`, cuv, new T.Vector3(0, 0.09, S), 1e9,
    "Schematic: the model has the sample, not the changer.");
  // the nine panels, with their tubes
  const panels = [];
  for (const p of geo.panels) {
    const c = p.corners.map((v) => new T.Vector3(...v));
    const g = new T.BufferGeometry().setFromPoints([c[0], c[1], c[2], c[0], c[2], c[3]]);
    g.computeVertexNormals();
    const col = BANK[p.bank];
    const m = new T.Mesh(g, new T.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 0.05, side: T.DoubleSide,
                                                         transparent: true, opacity: 0.85, metalness: 0.1, roughness: 0.6 }));
    const lines = [];
    const u = c[1].clone().sub(c[0]), v = c[3].clone().sub(c[0]);       // u along w, v along h
    const along = p.tubes === "h" ? u : v, across = p.tubes === "h" ? v : u;
    const n = Math.round(across.length() / 0.0284);
    for (let k = 0; k <= n; k++) {
      const a = c[0].clone().addScaledVector(across, k / n);
      lines.push(a, a.clone().add(along));
    }
    const lg = new T.BufferGeometry().setFromPoints(lines);
    const ls = new T.LineSegments(lg, mat.line("#ffffff", 0.35));
    const grp = new T.Group(); grp.add(m); grp.add(ls);
    const cen = c[0].clone().add(c[2]).multiplyScalar(0.5);
    const nrm = u.clone().cross(v).normalize();
    panels.push({ p, grp, m, c, u, v, nrm, cen, glow: 0 });
  }
  const bankInfo = {
    front: ["Front banks", "Four panels 1.3 to 1.75 m from the sample, around the beam, tilted toward it: they catch the "
            + "neutrons scattered by large angles (about 10° to 45°): the largest Q, the smallest details."],
    middle: ["Middle banks", "Four panels about 3 m from the sample, closer to the beam: medium angles (about 3° to 12°)."],
    rear: ["Rear bank", "One panel of 1 m × 1.6 m behind everything, <b>5 or 10 m</b> from the sample, with the "
           + "<b>beam stop</b> (7 cm) in front of its center: the smallest angles, the largest structures."],
  };
  for (const b of ["front", "middle", "rear"]) {
    const ps = panels.filter((q) => q.p.bank === b && q.p.name !== "rear_10m");
    const cen = ps.reduce((a, q) => a.add(q.cen), new T.Vector3()).multiplyScalar(1 / ps.length);
    const top = Math.max(...ps.map((q) => Math.max(...q.c.map((v) => v.y))));
    part(bankInfo[b][0], `<b>${bankInfo[b][0]}</b>. ${bankInfo[b][1]} Each panel is made of <b>tubes</b> (white lines, 2.84 cm
      apart) of boron-coated straws: a neutron is absorbed in a straw, and the tube gives where along it.`,
      ps.map((q) => q.grp), new T.Vector3(cen.x, top + 0.08, cen.z), 1e9, "Positions and sizes: LOKI_main.instr (SI-7615-463).");
  }
  const r10 = panels.find((q) => q.p.name === "rear_10m");
  root.add(r10.grp);
  r10.grp.traverse((m) => { if (m.isMesh) m.userData.part = parts.find((q) => q.name === "Rear bank"); });
  const stop = (zr) => box(geo.beamstop, geo.beamstop, 0.01, mat.metal("#111"), 0, 0, zr - 0.006);
  const stops = [stop(S + 5), stop(S + 10)];
  root.add(stops[0]); root.add(stops[1]);
  return { root, parts, spin, ticks, flash, choppers, floorY, odin, panels, S, ap, firstG, lastG,
           setRear(k) {
             const ten = k === 10;
             panels.find((q) => q.p.name === "rear").grp.visible = !ten;
             r10.grp.visible = ten; stops[0].visible = !ten; stops[1].visible = ten;
             return ten;
           } };
}

// =================================================================================================== the neutrons
function makeNeutrons(T, sc, geo, N = 2400) {
  const pos = new Float32Array(N * 3).fill(1e6), col = new Float32Array(N * 3);
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.BufferAttribute(pos, 3));
  g.setAttribute("color", new T.BufferAttribute(col, 3));
  const dot = document.createElement("canvas"); dot.width = dot.height = 32;
  const c2 = dot.getContext("2d"), gr = c2.createRadialGradient(16, 16, 0, 16, 16, 16);
  gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.45, "rgba(255,255,255,.9)"); gr.addColorStop(1, "rgba(255,255,255,0)");
  c2.fillStyle = gr; c2.fillRect(0, 0, 32, 32);
  const pts = new T.Points(g, new T.PointsMaterial({ size: 7, sizeAttenuation: false, vertexColors: true, map: new T.CanvasTexture(dot),
                                                     transparent: true, depthWrite: false }));
  pts.frustumCulled = false;
  sc.root.add(pts);
  const list = [];        // {t0, v, lam, kill (z), end, path}
  // the guide envelope at z: center and half sizes (stations of every element, in order)
  const st = geo.guides.flatMap((x) => x.st).sort((a, b) => a[0] - b[0]);
  function env(z) {
    if (z <= st[0][0]) return st[0];
    for (let i = 0; i + 1 < st.length; i++) {
      if (z <= st[i + 1][0]) {
        const a = st[i], b = st[i + 1], f = b[0] > a[0] ? (z - a[0]) / (b[0] - a[0]) : 0;
        return a.map((v, k) => v + f * (b[k] - v));
      }
    }
    return st[st.length - 1];
  }
  const src = sc.odin ? [0, 0, 0] : geo.source;
  let pulse = -1;
  const opts = { position: 1, rear: 5 };

  function spawn(k, t0) {
    const odin = sc.odin, n = odin ? 220 : 420;      // (LoKI keeps only 3-11.5 Å: more drawn)
    for (let i = 0; i < n; i++) {
      const lam = odin ? drawLam(0.6, 13) : drawLam(1.5, 14);
      const nn = { k, t0: t0 + Math.random() * TAU, lam, v: H_OVER_M / lam, ux: rnd(), uy: rnd(), color: lamColor(T, lam) };
      if (odin) {
        const zDet = opts.position === 2 ? 64.05 : 60.55;
        nn.kill = (k % 2 === 1 || lam < 1 || lam > 9) ? 8.442 : null;            // BP 1: one pulse in two, 1-9 Å
        const e = env(49.01);
        if (!nn.kill && Math.abs(nn.ux * e[3]) > sc.D / 2) nn.kill = sc.PIN;       // stopped by the pinhole blades
        nn.tx = rnd() * 0.0115; nn.ty = rnd() * 0.0095;
        nn.end = nn.kill ?? zDet;
      } else {
        nn.kill = (lam < 3 || lam > 11.5) ? 6.36 : null;                           // the chopper pairs: 3-11.5 Å
        const a1 = sc.ap[2], a2 = sc.ap[3];                                         // source aperture (3 m), sample aperture
        nn.a = [rnd() * a1.hw, rnd() * a1.hh, a1.z];
        nn.b = [rnd() * a2.hw, rnd() * a2.hh, a2.z];
        const S = sc.S, rear = S + opts.rear;
        if (!nn.kill) {
          if (Math.random() < 0.6) { nn.dir = null; nn.end = rear - 0.007; }        // straight on: the beam stop
          else {
            const tt = Math.exp(Math.log(0.4) + Math.random() * Math.log(50 / 0.4)) * Math.PI / 180, ph = rnd(0, 2 * Math.PI);
            const d = new T.Vector3(Math.sin(tt) * Math.cos(ph), Math.sin(tt) * Math.sin(ph), Math.cos(tt));
            let best = null;
            for (const P of sc.panels) {
              if (!P.grp.visible) continue;
              const den = P.nrm.dot(d);
              if (Math.abs(den) < 1e-6) continue;
              const s0 = new T.Vector3(nn.b[0], nn.b[1], S);
              const t = P.nrm.dot(P.c[0].clone().sub(s0)) / den;
              if (t <= 0 || (best && t >= best.t)) continue;
              const q = s0.clone().addScaledVector(d, t).sub(P.c[0]);
              const a = q.dot(P.u) / P.u.lengthSq(), b = q.dot(P.v) / P.v.lengthSq();
              if (a >= 0 && a <= 1 && b >= 0 && b <= 1) best = { t, P };
            }
            nn.dir = d; nn.hit = best ? best.P : null; nn.flight = best ? best.t : 3.0;
            nn.end = S + nn.flight;          // a path length after the sample, compared with z - S below
          }
        } else nn.end = nn.kill;
      }
      list.push(nn);
    }
  }

  // position at distance s along the path (s = v (t - t0)); null when it is beyond its end
  function where(nn, s) {
    if (sc.odin) {
      if (s > nn.end) return null;
      if (s < 2.03) { const f = s / 2.03, e = env(2.03); return [nn.ux * (0.06 + f * (e[3] - 0.06)), nn.uy * (0.015 + f * (e[4] - 0.015)), s]; }
      if (s <= 49.01) { const e = env(s); return [e[1] + nn.ux * e[3], e[2] + nn.uy * e[4], s]; }
      const e = env(49.01), x0 = nn.ux * e[3], y0 = nn.uy * e[4];
      if (s <= sc.PIN) return [x0, y0, s];
      return [x0 + nn.tx * (s - sc.PIN), y0 + nn.ty * (s - sc.PIN), s];
    }
    const z0 = sc.firstG[0], zg = sc.lastG[0];
    if (nn.kill) { if (s > nn.kill) return null; }
    if (s < z0) { const f = s / z0, e = env(z0); return [src[0] + f * (e[1] - src[0]) + nn.ux * 0.02 * (1 - f) + nn.ux * e[3] * f, src[1] + f * (e[2] - src[1]) + nn.uy * e[4], s]; }
    if (s <= Math.min(zg, nn.a[2])) { const e = env(s); return [e[1] + nn.ux * e[3], e[2] + nn.uy * e[4], s]; }
    if (s <= nn.a[2]) return [nn.a[0], nn.a[1], s];
    if (s <= sc.S) { const f = (s - nn.a[2]) / (sc.S - nn.a[2]); return [nn.a[0] + f * (nn.b[0] - nn.a[0]), nn.a[1] + f * (nn.b[1] - nn.a[1]), s]; }
    if (!nn.dir) return s > nn.end ? null : [nn.b[0], nn.b[1], s];
    const r = s - sc.S;
    if (r > nn.flight) return null;
    return [nn.b[0] + nn.dir.x * r, nn.b[1] + nn.dir.y * r, sc.S + nn.dir.z * r];
  }

  function update(t, realDt) {
    const k = Math.floor(t / PERIOD);
    if (k !== pulse) {
      if (pulse >= 0 || k >= 0) for (let j = Math.max(pulse + 1, k); j <= k; j++) spawn(j, j * PERIOD);
      pulse = k;
      sc.flash.intensity = 6;
    }
    sc.flash.intensity *= Math.exp(-realDt / 0.25);
    let m = 0;
    for (let i = list.length - 1; i >= 0; i--) {
      const nn = list[i], s = nn.v * (t - nn.t0);
      if (s < 0) continue;
      let p = where(nn, s);
      if (!p) {
        // arrived: it stays a moment where it stopped (on the camera, a panel, a chopper, the beam stop)
        const tArr = nn.t0 + nn.end / nn.v;              // (path length nn.end: where it stops)
        if (!nn.flashed && !sc.odin && nn.hit) { nn.flashed = true; nn.hit.glow = Math.min(1, nn.hit.glow + 0.12); }
        if (t - tArr > 0.004) { list.splice(i, 1); continue; }
        p = where(nn, nn.end - 1e-6);
        if (!p) { list.splice(i, 1); continue; }
      }
      if (m >= N) break;
      pos[3 * m] = p[0]; pos[3 * m + 1] = p[1]; pos[3 * m + 2] = p[2];
      col[3 * m] = nn.color.r; col[3 * m + 1] = nn.color.g; col[3 * m + 2] = nn.color.b;
      m++;
    }
    for (let j = m; j < N; j++) pos[3 * j + 2] = -1e6;
    g.attributes.position.needsUpdate = true; g.attributes.color.needsUpdate = true;
    g.setDrawRange(0, m);
    return { pulse: k, since: (t - k * PERIOD) * 1e3, alive: m };
  }
  function reset() { list.length = 0; pulse = -1; }
  return { pts, update, reset, opts };
}

// =================================================================================================== the widget
const VIEWS = {
  odin: [
    { name: "Whole instrument", pos: [-44, 22, 22], target: [0, -0.8, 31] },
    { name: "Source", pos: [-2.6, 1.6, -2.2], target: [0.3, -0.1, 1.2] },
    { name: "Choppers", pos: [-3.2, 1.6, 4.5], target: [0, 0.3, 11] },
    { name: "Pinhole", pos: [-0.9, 0.45, 48.6], target: [0, 0, 50.2] },
    { name: "Sample and camera", pos: [-2.2, 0.75, 58.4], target: [0, -0.1, 60.7] },
  ],
  loki: [
    { name: "Whole instrument", pos: [-22, 11, 10], target: [0, -0.5, 15.5] },
    { name: "Source and bender", pos: [-2.4, 1.4, 0.2], target: [0, 0.4, 4] },
    { name: "Choppers", pos: [-1.6, 0.8, 3.6], target: [0, 0.3, 7.5] },
    { name: "Collimation", pos: [-1.8, 0.9, 16.5], target: [0, 0, 21.5] },
    { name: "Detector tank", pos: [-4.2, 1.8, 21.2], target: [0, -0.2, 26] },
    { name: "Seen from the sample", pos: [0, 0.03, 23.62], target: [0, 0, 28] },
  ],
};

async function render({ model, el: host }) {
  if (!document.getElementById("b3-css")) el("style", { id: "b3-css", text: CSS }, document.head);
  const ctx = model.get("ctx"), geo = ctx.geo, inst = geo.instrument;
  const rootEl = el("div", { class: "b3" }, host);
  const top = el("div", { class: "b3-top" }, rootEl);
  el("span", { class: "b3-title", text: (inst === "odin" ? "ODIN" : "LoKI") + " in 3D" }, top);
  const stage = el("div", { class: "b3-stage" }, rootEl);
  let T;
  try { T = await loadThree(); } catch (e) {
    el("div", { class: "msg", text: "The 3D view could not load (three.js not found: " + e + ")." }, stage);
    return;
  }
  const renderer = new T.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  stage.appendChild(renderer.domElement);
  const labels = el("div", { class: "b3-labels" }, stage);
  const clock = el("div", { class: "b3-clock" }, stage);
  const legend = el("div", { class: "b3-legend", html: `color = wavelength<div class="bar"></div><div class="ends"><span>1 Å</span><span>6 Å</span><span>12 Å</span></div>` }, stage);
  legend.querySelector(".bar").style.background = "linear-gradient(90deg," + [1, 3, 5, 7, 9, 11, 12].map((l) => "#" + lamColor(T, l).getHexString()).join(",") + ")";
  el("div", { class: "b3-hint", text: "drag: turn · right-drag or shift: move · wheel: zoom · click a part" }, stage);
  const info = el("div", { class: "b3-info" }, stage);

  const scene = new T.Scene();
  scene.add(new T.HemisphereLight("#ffffff", "#B8BEC6", 1.6));
  const sun = new T.DirectionalLight("#ffffff", 1.4); sun.position.set(-8, 14, -6); scene.add(sun);
  const sun2 = new T.DirectionalLight("#ffffff", 0.5); sun2.position.set(6, 5, 20); scene.add(sun2);
  const sc = makeScene(T, ctx);
  scene.add(sc.root);
  const nt = makeNeutrons(T, sc, geo);
  const camera = new T.PerspectiveCamera(45, 1, 0.01, 400);

  // ---- orbit: the camera turns around a target point
  const target = new T.Vector3(), sph = { r: 10, th: 0, ph: 1 };
  function fromView(v) {
    const p = new T.Vector3(...v.pos), t = new T.Vector3(...v.target);
    const s = sc.root.scale.z;
    p.z *= s; t.z *= s;
    return { p, t };
  }
  function setCam(p, t) {
    target.copy(t);
    const d = p.clone().sub(t);
    sph.r = d.length(); sph.th = Math.atan2(d.x, d.z); sph.ph = Math.acos(Math.min(1, Math.max(-1, d.y / sph.r)));
    applyCam();
  }
  function applyCam() {
    sph.ph = Math.min(Math.PI - 0.05, Math.max(0.05, sph.ph));
    sph.r = Math.min(160, Math.max(0.15, sph.r));
    camera.position.set(target.x + sph.r * Math.sin(sph.ph) * Math.sin(sph.th), target.y + sph.r * Math.cos(sph.ph),
                        target.z + sph.r * Math.sin(sph.ph) * Math.cos(sph.th));
    camera.lookAt(target);
    camera.near = Math.max(0.005, sph.r / 400);
    camera.updateProjectionMatrix();
    dirty = true;
  }
  let fly = null, dirty = true, current = 0;
  function goView(k) {
    current = k;
    const { p, t } = fromView(VIEWS[inst][k]);
    fly = { p0: camera.position.clone(), t0: target.clone(), p, t, s: 0 };
    viewBtns.forEach((b, j) => b.classList.toggle("on", j === k));
  }
  const viewBtns = VIEWS[inst].map((v, k) => {
    const b = el("button", { text: v.name }, top);
    b.onclick = () => goView(k);
    return b;
  });

  const cv = renderer.domElement;
  let drag = null;
  cv.addEventListener("contextmenu", (e) => e.preventDefault());
  cv.addEventListener("pointerdown", (e) => {
    cv.setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY, pan: e.button === 2 || e.shiftKey, moved: 0 };
    fly = null;
  });
  const pointers = new Map();
  cv.addEventListener("pointermove", (e) => {
    if (e.pointerType === "touch") pointers.set(e.pointerId, [e.clientX, e.clientY]);
    if (!drag) { hover(e); return; }
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    drag.x = e.clientX; drag.y = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy);
    cv.classList.add("drag");
    if (pointers.size >= 2) return;
    if (drag.pan) {
      const s = sph.r * 0.0016;
      const right = new T.Vector3().setFromMatrixColumn(camera.matrix, 0), up = new T.Vector3().setFromMatrixColumn(camera.matrix, 1);
      target.addScaledVector(right, -dx * s).addScaledVector(up, dy * s);
    } else { sph.th -= dx * 0.006; sph.ph -= dy * 0.006; }
    applyCam();
  });
  let pinch = null;
  cv.addEventListener("pointerup", (e) => {
    pointers.delete(e.pointerId); pinch = null;
    cv.classList.remove("drag");
    if (drag && drag.moved < 4) pick(e);
    drag = null;
  });
  cv.addEventListener("touchmove", (e) => {
    if (e.touches.length !== 2) return;
    const d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    if (pinch) { sph.r *= pinch / d; applyCam(); }
    pinch = d;
  }, { passive: true });
  cv.addEventListener("wheel", (e) => {
    e.preventDefault(); fly = null;
    sph.r *= Math.exp(e.deltaY * 0.0012);
    applyCam();
  }, { passive: false });

  const ray = new T.Raycaster(), mouse = new T.Vector2();
  function hit(e) {
    const r = cv.getBoundingClientRect();
    mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(mouse, camera);
    const h = ray.intersectObjects(sc.root.children, true).find((x) => x.object.isMesh && x.object.userData.part && x.object.visible);
    return h ? h.object.userData.part : null;
  }
  function hover(e) { cv.classList.toggle("hot", !!hit(e)); }
  function pick(e) {
    const p = hit(e);
    if (!p) { info.style.display = "none"; return; }
    info.innerHTML = `<button class="x" title="close">×</button><h4>${p.name}</h4><div>${p.info}</div>` + (p.note ? `<div class="note">${p.note}</div>` : "");
    info.querySelector(".x").onclick = () => { info.style.display = "none"; };
    info.style.display = "block";
  }

  // ---- the bar: neutrons, slow motion, length, position / rear bank, full screen
  const bar = el("div", { class: "b3-bar" }, rootEl);
  let playing = true, slow = 100, tSim = ctx.t_start || 0;   // (t_start: to test a later moment)
  const g1 = el("div", { class: "grp" }, bar);
  const play = el("button", { text: "❚❚ Pause the neutrons" }, g1);
  play.onclick = () => { playing = !playing; play.textContent = playing ? "❚❚ Pause the neutrons" : "▶ Send neutrons"; };
  const g2 = el("div", { class: "grp" }, bar);
  el("span", { text: "slowed down" }, g2);
  const slowBtns = [30, 100, 300, 1000].map((f) => {
    const b = el("button", { text: `${f}×` }, g2);
    b.onclick = () => { slow = f; slowBtns.forEach((x) => x.classList.toggle("on", x === b)); };
    if (f === slow) b.classList.add("on");
    return b;
  });
  const g3 = el("div", { class: "grp" }, bar);
  el("span", { text: "length" }, g3);
  const lenBtns = [["true", 1], ["shortened ÷4", 0.25]].map(([txt, s]) => {
    const b = el("button", { text: txt }, g3);
    b.onclick = () => {
      const old = sc.root.scale.z;
      sc.root.scale.z = s;
      target.z *= s / old;
      setCam(new T.Vector3(camera.position.x, camera.position.y, camera.position.z * s / old), target.clone());
      lenBtns.forEach((x) => x.classList.toggle("on", x === b));
    };
    if (s === 1) b.classList.add("on");
    return b;
  });
  const g4 = el("div", { class: "grp" }, bar);
  if (sc.odin) {
    el("span", { text: "measuring position" }, g4);
    const pb = [1, 2].map((k) => {
      const b = el("button", { text: k === 1 ? "1 · 60.5 m" : "2 · 64 m" }, g4);
      b.onclick = () => { sc.setPosition(k); nt.opts.position = k; pb.forEach((x) => x.classList.toggle("on", x === b)); dirty = true; };
      return b;
    });
    pb[0].classList.add("on"); sc.setPosition(1);
  } else {
    el("span", { text: "rear bank" }, g4);
    const rb = [5, 10].map((k) => {
      const b = el("button", { text: `${k} m` }, g4);
      b.onclick = () => { sc.setRear(k); nt.opts.rear = k; rb.forEach((x) => x.classList.toggle("on", x === b)); dirty = true; };
      return b;
    });
    rb[0].classList.add("on"); sc.setRear(5);
  }
  const fs = el("button", { text: "⛶ Full screen" }, bar);
  fs.onclick = () => (document.fullscreenElement ? document.exitFullscreen() : rootEl.requestFullscreen());

  // ---- labels (HTML, kept apart from each other) and the distance ticks
  const labEls = sc.parts.map((p) => el("div", { class: "b3-lab", text: p.label }, labels));
  const tickEls = sc.ticks.map((t) => el("div", { class: "b3-lab tick", text: t.text }, labels));
  const v3 = new T.Vector3();
  function place() {
    const w = stage.clientWidth, h = stage.clientHeight, taken = [];
    const order = sc.parts.map((p, k) => [p, k, camera.position.distanceTo(sc.root.localToWorld(v3.copy(p.anchor)))]).sort((a, b) => a[2] - b[2]);
    for (const [p, k, d] of order) {
      const e = labEls[k];
      sc.root.localToWorld(v3.copy(p.anchor));
      v3.project(camera);
      const x = (v3.x + 1) / 2 * w, y = (1 - v3.y) / 2 * h;
      let ok = v3.z < 1 && v3.z > -1 && x > 0 && x < w && y > 10 && y < h && d < p.near * Math.max(1, 1 / sc.root.scale.z * 0.5)
               && p.objs.every((o) => o.visible !== false);
      const bw = e.offsetWidth || 80, bh = 20;
      if (ok) for (const r of taken) if (Math.abs(r[0] - x) < (r[2] + bw) / 2 + 4 && Math.abs(r[1] - y) < bh) { ok = false; break; }
      e.style.display = ok ? "block" : "none";
      if (ok) { e.style.left = x + "px"; e.style.top = y + "px"; taken.push([x, y, bw]); }
    }
    sc.ticks.forEach((t, k) => {
      sc.root.localToWorld(v3.copy(t.pos)); v3.project(camera);
      const ok = v3.z < 1 && v3.z > -1 && Math.abs(v3.x) < 1 && Math.abs(v3.y) < 1;
      tickEls[k].style.display = ok ? "block" : "none";
      if (ok) { tickEls[k].style.left = (v3.x + 1) / 2 * w + "px"; tickEls[k].style.top = (1 - v3.y) / 2 * h + "px"; }
    });
  }

  // ---- the loop (stopped when the view is out of sight)
  let visible = true, raf = 0, last = performance.now();
  const io = new IntersectionObserver((es) => { visible = es[0].isIntersecting; if (visible) loop(); });
  io.observe(stage);
  function resize() {
    const w = stage.clientWidth, h = stage.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix(); dirty = true;
  }
  const ro = new ResizeObserver(resize); ro.observe(stage);
  function loop() {
    cancelAnimationFrame(raf);
    if (!visible) return;
    raf = requestAnimationFrame(loop);
    const now = performance.now(), dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    if (fly) {
      fly.s = Math.min(1, fly.s + dt / 1.1);
      const e = fly.s < 0.5 ? 2 * fly.s * fly.s : 1 - Math.pow(-2 * fly.s + 2, 2) / 2;
      setCam(fly.p0.clone().lerp(fly.p, e), fly.t0.clone().lerp(fly.t, e));
      if (fly.s >= 1) fly = null;
    }
    if (playing) {
      tSim += dt / slow;
      for (const s of sc.spin) {
        if (!s.on) continue;
        const a = 2 * Math.PI * s.nu * (s.slowIndependent ? dt : dt / slow);
        if (s.axis === "z") s.obj.rotation.z += a; else s.obj.rotation.y += a;
      }
      const r = nt.update(tSim, dt);
      clock.textContent = `pulse ${r.pulse + 1} · ${r.since.toFixed(1).padStart(5)} ms after it · next pulse every 71.4 ms`;
      if (sc.panels) for (const P of sc.panels) { P.glow *= Math.exp(-dt / 0.6); P.m.material.emissiveIntensity = 0.05 + 0.9 * P.glow; }
      dirty = true;
    }
    if (dirty) { renderer.render(scene, camera); place(); dirty = false; }
  }
  resize();
  const v0 = Math.max(0, VIEWS[inst].findIndex((v) => v.name === ctx.view));
  const { p, t } = fromView(VIEWS[inst][v0]);
  setCam(p, t); viewBtns[v0].classList.add("on"); current = v0;
  loop();
  return () => { cancelAnimationFrame(raf); io.disconnect(); ro.disconnect(); renderer.dispose(); };
}

export default { render };
export { makeScene, makeNeutrons };
