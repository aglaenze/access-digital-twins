// The catalogue view, shared by the app (app/shell, Electron) and the online class page (tree-lab.html, Voila):
// the hall of the target with its beamlines, the beam status row and screen, the clients and their story, the message
// of the instrument scientist, the introduction bar, the table of the requests. One code, one look: the two pages
// differ only by their data (the full catalogue of an account / the cards of a class) and their buttons.
//
// THE SOURCE OF THIS FILE is container/app_data/voila/templates/twin/static/catalogue_view.js (served by Voila to
// the class page). The app cannot load scripts from the server (its Content-Security-Policy: scripts from 'self'
// only, and it must draw its opening screen before the server runs), so it ships an identical copy in app/shell/
// (packaged with the installers). After a change here:   cp <static>/catalogue_view.js <static>/catalogue.css
// <static>/tour.js app/shell/   (the self-test of the app fails while the copies differ). Same for catalogue.css and
// tour.js.
//
// API (window.CatalogueView):
//   mount(el)                 the markup of the catalogue (two columns) into el; the dialogs (client, beam) into <body>
//   hall(el, {items, selected, beamText, onPick, title})
//                             items: [{key, name, kind, sub, live}] (live: a button; otherwise a gray "later" label)
//   splash(el)                the beamlines of the opening screen of the app (ODIN and LoKI, the others gray)
//   beamRow(el, power, {note, onClick})            beamScreen.open(state) / .render(state)
//   clients(el, threads, onMeet)    teamOf(card)  teamsOf(cards)  openTeam(key, {name, counts})
//   mentor(el, scientist, message)  introBar({...})  row({...})  vig(thread, small)  esc(text)
(function () {
  "use strict";
  var esc = function (s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  };

  // ---------------------------------------------------------------- the world of the story (twin/STORY.md)
  var TEAMS = {
    energy: { name: "Fyr Energy Island", kind: "Energy consortium", prefix: "E",
      icon: "M12 12v9 M12 12 7 4.5 M12 12l8.5 1.5 M12 12 4.5 16 M10 21h4",
      life: "Fyr is an artificial island in the Kattegat. Around it turn the turbines of an offshore wind farm; on the island, part of the power becomes hydrogen, part is stored in batteries, and the old blades and towers are taken apart for recycling. Four departments run it, Structures, Hydrogen plant, Storage and Circularity, and each has a problem it cannot see into: steel that must last decades at sea, electrodes that age inside a closed cell, resins full of nanoparticles.",
      help: "Neutrons cross centimeters of steel and see light elements such as lithium and hydrogen. ODIN maps the strain inside a loaded steel part and follows the lithium inside a working battery; LoKI measures the nanoparticles of the blade resin." },
    planets: { name: "The Mars team", kind: "Planetary scientists", prefix: "M",
      icon: "M12 5a7 7 0 1 0 0 14 7 7 0 0 0 0-14z M3 14c3 2 15 0 18-4",
      life: "A small group of planetary scientists and paleomagnetists who keep a collection of Martian meteorites. They want to know what early Mars was like: was there water, where did it go, and did the planet have a magnetic field? Their pieces are rare and precious: they cannot be cut, ground or dissolved to find out.",
      help: "Neutrons see hydrogen, so water, through a rock without harming it, and a tomography shows where it is held inside. Polarized neutrons see the magnetic field inside a sample." },
    instrument: { name: "Your own team", kind: "Inside ESS", prefix: "I",
      icon: "M14.5 6.5a3.5 3.5 0 0 0-4.6 4.4L4 16.8 7.2 20l5.9-5.9a3.5 3.5 0 0 0 4.4-4.6l-2.2 2.2-2.4-.6-.6-2.4z",
      life: "Maja Holm runs ODIN and Tomas Berg runs LoKI: they are instrument scientists, and your mentors. With them works the workshop, which builds sample holders, load frames and coils. Before each user arrives the instruments must be ready, tested and understood.",
      help: "Their requests are the everyday work of an instrument scientist: check a new coil before it goes on ODIN, find a fault in the data before the next user comes." },
  };
  var SCIENTIST = {
    // her portrait: the same in the catalogue and in the pages of the modules (her request of 2026-12-10); a copy of
    // app/shell/maja.svg, which the pages read (odin/experiments/meteorite_water/kit.py)
    odin: { name: "Maja Holm", initials: "MH", role: "instrument scientist, ODIN", face: '<svg viewBox="0 0 64 64"><circle cx="32" cy="32" r="32" fill="#F2C230"/><path d="M16 33c-2-14 6-23 16-23s18 9 16 23c-1 8 1 13 2 16H14c1-3 3-8 2-16z" fill="#8A4B2A"/><path d="M9 64c2-12 11-18 23-18s21 6 23 18z" fill="#1B5E9A"/><path d="M26 46l6 6 6-6" fill="#fff" opacity=".9"/><rect x="27" y="38" width="10" height="9" rx="4" fill="#E9B48E"/><ellipse cx="32" cy="30" rx="11" ry="12.5" fill="#F4C9A4"/><path d="M20.5 28c2-9 8-12 12-12s10 3 11.5 11c-4-5-9-6.5-13-6.5-3 2.5-6 5-10.5 7.5z" fill="#8A4B2A"/><circle cx="27.5" cy="30" r="1.5" fill="#2B2B2B"/><circle cx="36.5" cy="30" r="1.5" fill="#2B2B2B"/><path d="M25.5 26.5q2-1.3 4 0M34.5 26.5q2-1.3 4 0" stroke="#6B3A20" stroke-width="1" fill="none" stroke-linecap="round"/><circle cx="25" cy="34" r="2.2" fill="#F08A7A" opacity=".45"/><circle cx="39" cy="34" r="2.2" fill="#F08A7A" opacity=".45"/><path d="M28 35.5c2.3 2.2 5.7 2.2 8 0" stroke="#B5634B" stroke-width="1.6" fill="none" stroke-linecap="round"/><circle cx="20.8" cy="33.5" r="1.2" fill="#FFE58A"/><circle cx="43.2" cy="33.5" r="1.2" fill="#FFE58A"/><rect x="39" y="53" width="8" height="5" rx="1" fill="#fff" opacity=".9"/></svg>' },
    loki: { name: "Tomas Berg", initials: "TB", role: "instrument scientist, LoKI" },
  };
  // the parts of each instrument along its introduction bar (% of the bar)
  var PARTS = {
    odin: [["source", 0], ["choppers", 24], ["pinhole", 56], ["sample", 82], ["camera", 100]],
    loki: [["source", 0], ["choppers", 20], ["collimation", 50], ["sample", 76], ["detectors", 100]],
  };
  // The beamlines, top view (Andersen et al., NIM A 957 (2020) 163402, fig. 5): the protons come from the linac on
  // the right (east) and hit the target; the angle of a beamport is measured from the axis pointing back to the linac
  // (to the right), counter-clockwise. North sector N1..N10 = +30..+84 degrees, East E1..E10 = -30..-84, West
  // W1..W11 = 150..90 (the long instruments), South S1..S11 = -150..-90. Lengths: from the moderator to the sample,
  // in meters; drawn compressed (schematic), in the order of the real ones.
  var PORTS = {
    odin: { port: "S2", angle: -144.7, length: 60 },
    dream: { port: "S3", angle: -138, length: 76.5 },
    loki: { port: "N7", angle: 66, length: 23.5 },
    bifrost: { port: "W4", angle: 132.7, length: 162 },
  };
  // what the names stand for (her request of 2026-12-18): ess.eu for LoKI ("Low-K Instrument": a small wave-vector
  // transfer k, so small scattering angles; also a nod to the Norse god), PSI and the ODIN proposal for ODIN; BIFROST is a name, not an acronym
  var ACRONYM = {
    odin: "Optical and Diffraction Imaging with Neutrons",
    loki: "Low-K Instrument",
    dream: "Diffraction Resolved by Energy and Angle Measurements",
  };
  // other beamports, thin gray lines (instruments not in the twin): their angle, their length relative to the longest
  var DECOR = [[36, 0.55], [84, 0.72], [102, 0.9], [150, 0.62], [-42, 0.6], [-72, 0.8], [-102, 0.7]];
  var L_MIN = 23.5, L_MAX = 162;
  function rel(len) { return 0.42 + 0.58 * (len - L_MIN) / (L_MAX - L_MIN); }   // 0.42 (LoKI) .. 1 (BIFROST)

  var LOGO = '<svg viewBox="0 0 64 64" aria-hidden="true"><rect width="64" height="64" rx="14" fill="#1B1F24" stroke="#3A423B" stroke-width="2"/><g stroke="#4ADE80" stroke-width="3.5" stroke-linecap="round"><path d="M38 34 L55 17"/><path d="M38 34 L58 36"/><path d="M38 34 L53 52"/><path d="M38 34 L34 57"/><path d="M38 34 L40 9"/><path d="M38 34 L19 53"/></g><path d="M7 34 H26" stroke="#F2C230" stroke-width="7" stroke-linecap="round"/><circle cx="36" cy="34" r="9" fill="#F7F8F4"/></svg>';

  function vig(t, small) {
    var k = TEAMS[t] ? t : "instrument";
    return '<span class="vig ' + (small ? "s " : "") + k + '-bg"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="' +
      TEAMS[k].icon + '"/></svg></span>';
  }
  function $(sel, root) { return (root || document).querySelector(sel); }

  // ---------------------------------------------------------------- the markup of the catalogue (both pages)
  var MARKUP =
    '<main class="cat">' +
    '<section class="c-col c-left">' +
    '<div class="kick" id="hall-kick">Choose an instrument</div>' +
    '<div id="hall" class="hall"></div>' +
    '<button id="beamrow" class="beamrow" type="button" title="The beam status screen"></button>' +
    '<div class="c-teams" id="c-teams"><div class="kick" id="teams-kick">Our clients</div><div id="teams" class="teams"></div></div>' +
    '</section>' +
    '<section class="c-col c-right">' +
    '<div class="c-head"><div id="inst-head" class="inst-head"></div></div>' +
    '<div id="mentor" class="mentor"></div>' +
    '<div id="intro"></div>' +
    '<div class="reqbox" id="reqbox">' +
    '<div class="req-top"><span id="req-title" class="kick"></span><span id="req-filter" class="req-filter"></span><span id="req-count" class="kick"></span></div>' +
    '<div id="requests" class="requests"></div>' +
    '</div>' +
    '<div id="free" class="freebox hidden"></div>' +
    '</section></main>';
  var DIALOGS =
    '<dialog id="team" class="team-dlg"><div id="team-band" class="team-band"></div><div class="team-body">' +
    '<p id="team-life"></p><div class="team-help"><span class="kick">How ESS helps them</span><p id="team-help"></p></div>' +
    '<div id="team-counts" class="team-counts"></div></div>' +
    '<form method="dialog" class="dlg-acts"><button class="primary">Close</button></form></dialog>' +
    '<dialog id="beam" class="beam" aria-label="Beam status"><div class="beam-screen">' +
    '<div class="beam-top"><span class="beam-logo">' + LOGO + '</span><span class="beam-title">ESS · BEAM STATUS</span><span id="beam-clock" class="beam-clock"></span>' +
    '<button type="button" class="beam-x" id="beam-close" aria-label="Close">✕</button></div>' +
    '<div class="beam-state"><i class="src-dot"></i> BEAM ON TARGET</div>' +
    '<div class="beam-big"><div><b id="beam-power">–</b><span>MW beam power</span></div>' +
    '<div><b id="beam-current">–</b><span>mA average proton current</span></div>' +
    '<div><b id="beam-pulses">–</b><span>pulses on target today</span></div></div>' +
    '<div class="beam-grid">' +
    '<div><span>Proton energy</span><b id="beam-energy">–</b></div><div><span>Repetition rate</span><b>14 Hz</b></div>' +
    '<div><span>Pulse length</span><b>2.86 ms</b></div><div><span>Protons per pulse</span><b id="beam-charge">–</b></div>' +
    '<div><span>Peak current in the pulse</span><b id="beam-peak">–</b></div><div><span>Target</span><b>tungsten wheel, 23.3 rpm</b></div>' +
    '</div>' +
    '<svg id="beam-pulse" class="beam-pulse" viewBox="0 0 600 70" aria-label="Time structure of the beam"></svg>' +
    '<div class="beam-set"><b>Power of the source</b><div id="beam-opts" class="beam-opts"></div><p id="beam-note" class="beam-note"></p></div>' +
    '<p class="beam-foot">The neutrons, and so the counts of every measurement, are proportional to the power; each file ' +
    'records the proton charge it received, and the reductions divide by it. It is not a setting of a measurement: the ' +
    'source delivers it to all the instruments. The linac always sends the same pulses, 62.5 mA for 2.86 ms, so the ' +
    'same protons per pulse at every power: the power sets their energy (0.8 GeV at 2 MW, 2.0 GeV at 5 MW; 1.2 GeV at ' +
    '3 MW is computed the same way). Dividing by the proton charge corrects the pulse-to-pulse changes and the beam ' +
    'stops, not a change of power: measure the open beam at the same power as the sample. The wheel turns one sector ' +
    'of 36 per pulse.</p>' +
    '</div></dialog>';
  function mount(el) {
    el.innerHTML = MARKUP;
    if (!document.getElementById("team")) {
      var d = document.createElement("div");
      d.innerHTML = DIALOGS;
      while (d.firstChild) document.body.appendChild(d.firstChild);
      $("#beam-close").onclick = function () { $("#beam").close(); };
      $("#beam").addEventListener("click", function (e) { if (e.target === $("#beam")) $("#beam").close(); });
      $("#beam").addEventListener("close", function () { clearInterval(beamTimer); beamTimer = null; });
    }
    $("#hall").title = "Top view of the target and its beamlines: the directions are those of ESS, the lengths are " +
      "compressed (schematic). The neutrons start at the target and go down the beamlines to the instruments; in gray, " +
      "instruments that are not in the twin.";
  }

  // ---------------------------------------------------------------- the hall
  // The positions are computed in pixels from the size of the box (any aspect, any window): the target where the
  // beamlines are longest while every hut stays inside the box, off the target, off the other huts and off the
  // other beamlines. Drawn again when the box changes size (ResizeObserver) or the fonts arrive.
  var MARGIN = 8;
  function segRect(a, b, r) {           // does the segment a-b cross the rectangle r (Liang-Barsky)?
    var dx = b[0] - a[0], dy = b[1] - a[1], t0 = 0, t1 = 1;
    var p = [-dx, dx, -dy, dy], q = [a[0] - r.x0, r.x1 - a[0], a[1] - r.y0, r.y1 - a[1]];
    for (var i = 0; i < 4; i++) {
      if (p[i] === 0) { if (q[i] < 0) return false; continue; }
      var t = q[i] / p[i];
      if (p[i] < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; }
    }
    return t0 <= t1;
  }
  function circleRect(c, R, r) {
    var x = Math.max(r.x0, Math.min(c[0], r.x1)), y = Math.max(r.y0, Math.min(c[1], r.y1));
    return (x - c[0]) * (x - c[0]) + (y - c[1]) * (y - c[1]) < R * R;
  }
  function overlap(a, b, gap) { return a.x0 < b.x1 + gap && b.x0 < a.x1 + gap && a.y0 < b.y1 + gap && b.y0 < a.y1 + gap; }
  function unit(angle) { var a = angle * Math.PI / 180; return [Math.cos(a), -Math.sin(a)]; }
  var ANCHORS = [[-1, -1], [0, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [0, 1], [1, 1]];

  // places every item for a target T and a scale s (px for the longest beamline); null if it does not fit
  function place(W, H, T, s, R, items) {
    var ends = items.map(function (it) {
      var u = unit(it.angle), r = s * rel(it.length);
      return { u: u, E: [T[0] + u[0] * r, T[1] + u[1] * r] };
    });
    var lines = ends.map(function (e) { return [T, e.E]; });
    lines.push([[W, T[1]], [T[0], T[1]]]);                       // the proton beam, from the right
    var rects = [];
    for (var i = 0; i < items.length; i++) {
      var it = items[i], e = ends[i], E = e.E, w = it.w, h = it.h;
      if (E[0] < MARGIN || E[0] > W - MARGIN || E[1] < MARGIN || E[1] > H - MARGIN) return null;
      var cands = ANCHORS.map(function (p) {
        var C = [E[0] - p[0] * w / 2, E[1] - p[1] * h / 2];
        return { C: C, d: (C[0] - E[0]) * e.u[0] + (C[1] - E[1]) * e.u[1] };
      }).filter(function (c) { return c.d > 0; }).sort(function (a, b) { return b.d - a.d; });
      var ok = null;
      for (var k = 0; k < cands.length && !ok; k++) {
        var C = cands[k].C, r = { x0: C[0] - w / 2, x1: C[0] + w / 2, y0: C[1] - h / 2, y1: C[1] + h / 2 };
        if (r.x0 < MARGIN || r.y0 < MARGIN || r.x1 > W - MARGIN || r.y1 > H - MARGIN) continue;
        if (circleRect(T, R + 6, r)) continue;
        var bad = false;
        for (var j = 0; j < rects.length && !bad; j++) if (overlap(r, rects[j], 8)) bad = true;
        var inner = { x0: r.x0 - 3, x1: r.x1 + 3, y0: r.y0 - 3, y1: r.y1 + 3 };
        for (var l = 0; l < lines.length && !bad; l++) {
          if (l === i) {           // its own beamline ends on its border: it must not run under the hut
            var back = [E[0] - e.u[0] * 6, E[1] - e.u[1] * 6];
            if (back[0] > r.x0 && back[0] < r.x1 && back[1] > r.y0 && back[1] < r.y1) bad = true;
          } else if (segRect(lines[l][0], lines[l][1], inner)) bad = true;
        }
        if (!bad) ok = r;
      }
      if (!ok) return null;
      rects.push(ok);
    }
    return { T: T, s: s, ends: ends, rects: rects };
  }
  function solve(W, H, R, items, fallback) {
    var best = null, gmin = Math.min.apply(null, items.map(function (it) { return rel(it.length); }));
    var sMin = (R + 14) / gmin, sMax = Math.hypot(W, H);
    for (var ix = 0; ix <= 12; ix++) {
      for (var iy = 0; iy <= 10; iy++) {
        var T = [W * (0.3 + 0.5 * ix / 12), H * (0.22 + 0.56 * iy / 10)];
        if (T[0] - R < MARGIN || T[0] + R > W - MARGIN || T[1] - R < MARGIN || T[1] + R > H - MARGIN) continue;
        for (var s = sMax; s >= sMin; s *= 0.965) {
          if (best && s < best.s * 0.98) break;
          var p = place(W, H, T, s, R, items);
          if (!p) continue;
          var dc = Math.hypot(T[0] / W - 0.55, T[1] / H - 0.5);
          p.score = s * (1 - 0.15 * dc);
          if (!best || p.score > best.score) best = p;
          break;
        }
      }
    }
    if (best) return best;
    if (!fallback) return null;
    // too small a box: the target in the middle, the shortest lines, the huts kept inside the box
    var T0 = [W * 0.55, H * 0.5], ends = items.map(function (it) {
      var u = unit(it.angle), r = sMin * rel(it.length); return { u: u, E: [T0[0] + u[0] * r, T0[1] + u[1] * r] };
    });
    return { T: T0, s: sMin, ends: ends, rects: items.map(function (it, i) {
      var C = [ends[i].E[0] + ends[i].u[0] * it.w / 2, ends[i].E[1] + ends[i].u[1] * it.h / 2];
      C[0] = Math.max(MARGIN + it.w / 2, Math.min(W - MARGIN - it.w / 2, C[0]));
      C[1] = Math.max(MARGIN + it.h / 2, Math.min(H - MARGIN - it.h / 2, C[1]));
      return { x0: C[0] - it.w / 2, x1: C[0] + it.w / 2, y0: C[1] - it.h / 2, y1: C[1] + it.h / 2 };
    }) };
  }
  function rayLength(T, u, W, H, rects, want) {    // a gray line: up to its length, the box, or a hut
    var r = want;
    if (u[0] > 0) r = Math.min(r, (W - 4 - T[0]) / u[0]); if (u[0] < 0) r = Math.min(r, (4 - T[0]) / u[0]);
    if (u[1] > 0) r = Math.min(r, (H - 4 - T[1]) / u[1]); if (u[1] < 0) r = Math.min(r, (4 - T[1]) / u[1]);
    for (var d = 0; d < r; d += 4) {
      var x = T[0] + u[0] * d, y = T[1] + u[1] * d;
      for (var i = 0; i < rects.length; i++) {
        var q = rects[i];
        if (x > q.x0 - 10 && x < q.x1 + 10 && y > q.y0 - 10 && y < q.y1 + 10) return d - 4;
      }
    }
    return r;
  }

  function hall(el, opts) {
    el._hall = opts;
    var items = opts.items.filter(function (it) { return PORTS[it.key]; });
    el.innerHTML = '<svg class="hall-svg" aria-hidden="true"></svg><div class="monolith"></div>' +
      '<div class="target"><b>TARGET</b><span id="hall-beam">' + esc(opts.beamText || "") + '</span></div>' +
      '<span class="protons">‹ PROTONS</span>' +
      items.map(function (it) {
        var P = PORTS[it.key], tip = it.name + (ACRONYM[it.key] ? " (" + ACRONYM[it.key] + ")" : "") + " · beamport " + P.port + " · about " + P.length + " m from the moderator to the sample";
        return it.live
          ? '<button type="button" class="hut' + (it.key === opts.selected ? " on" : "") + '" data-k="' + it.key + '" data-hk="' + it.key +
            '" aria-pressed="' + (it.key === opts.selected) + '" title="' + esc(tip) + '"><b>' + esc(it.name) + "</b>" + (ACRONYM[it.key] ? '<small class="acr" data-no-i18n>' + esc(ACRONYM[it.key]) + "</small>" : "") + "<span>" +
            esc(it.kind || "") + "</span>" + (it.sub ? "<span>" + esc(it.sub) + "</span>" : "") + "</button>"
          : '<span class="later" data-hk="' + it.key + '" title="' + esc(tip) + '">' + esc(it.name) + " · " + esc(it.sub || "later") + "</span>";
      }).join("");
    Array.prototype.forEach.call(el.querySelectorAll(".hut"), function (b) {
      b.onclick = function () { if (opts.onPick) opts.onPick(b.dataset.k); };
    });
    layoutHall(el);
    if (!el._ro && window.ResizeObserver) {
      var last = "";
      el._ro = new ResizeObserver(function () {
        var k = el.clientWidth + "x" + el.clientHeight;
        if (k !== last) { last = k; layoutHall(el); }
      });
      el._ro.observe(el);
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { layoutHall(el); });
    }
  }
  function layoutHall(el) {
    var opts = el._hall, W = el.clientWidth, H = el.clientHeight;
    if (!opts || !W || !H) return;
    var measure = function () {
      var items = opts.items.filter(function (it) { return PORTS[it.key]; }).map(function (it) {
        var n = el.querySelector('[data-hk="' + it.key + '"]');
        return { key: it.key, live: it.live, angle: PORTS[it.key].angle, length: PORTS[it.key].length,
                 w: n ? n.offsetWidth : 100, h: n ? n.offsetHeight : 20, node: n };
      });
      // the huts first (they need room), then the gray labels
      return items.sort(function (a, b) { return (b.live - a.live) || (b.w * b.h - a.w * a.h); });
    };
    var R = Math.max(50, Math.min(76, Math.min(W, H) * 0.16));
    // a small box (a phone): smaller huts (the name only), then the smallest target, before giving up on the rules
    el.classList.remove("compact");
    var items = measure(), sol = solve(W, H, R, items, false);
    if (!sol) { el.classList.add("compact"); items = measure(); sol = solve(W, H, R, items, false); }
    if (!sol) { R = 44; sol = solve(W, H, R, items, true); }
    var T = sol.T;
    var mono = el.querySelector(".monolith"), tgt = el.querySelector(".target"), pro = el.querySelector(".protons");
    mono.style.width = mono.style.height = 2 * R + "px";
    var tr = Math.round(Math.max(38, Math.min(44, R * 0.58)));
    tgt.style.width = tgt.style.height = 2 * tr + "px";
    tgt.classList.toggle("small", tr < 42);
    [mono, tgt].forEach(function (n) { n.style.left = T[0] + "px"; n.style.top = T[1] + "px"; });
    pro.style.left = (T[0] + R + 8) + "px"; pro.style.top = (T[1] - 20) + "px";
    pro.classList.toggle("hidden", W - T[0] - R < 90);
    var line = function (a, b, cls) {
      return '<path class="' + cls + '" d="M' + a[0].toFixed(1) + " " + a[1].toFixed(1) + " L" + b[0].toFixed(1) + " " + b[1].toFixed(1) + '"/>';
    };
    var svg = "";
    DECOR.forEach(function (d) {
      var u = unit(d[0]), r = rayLength(T, u, W, H, sol.rects, sol.s * d[1]);
      if (r > R + 12) svg += line(T, [T[0] + u[0] * r, T[1] + u[1] * r], "dl");
    });
    svg += line([W + 4, T[1]], [T[0] + tr, T[1]], "pl");
    items.forEach(function (it, i) { if (!it.live) svg += line(T, sol.ends[i].E, "gl"); });
    items.forEach(function (it, i) { if (it.live) svg += line(T, sol.ends[i].E, "il"); });
    items.forEach(function (it, i) { if (it.live && it.key === opts.selected) svg += line(T, sol.ends[i].E, "fl"); });
    var s = el.querySelector(".hall-svg");
    s.setAttribute("viewBox", "0 0 " + W + " " + H);
    s.innerHTML = svg;
    items.forEach(function (it, i) {
      if (!it.node) return;
      var r = sol.rects[i];
      it.node.style.left = ((r.x0 + r.x1) / 2) + "px";
      it.node.style.top = ((r.y0 + r.y1) / 2) + "px";
    });
    el.classList.add("laid");
  }

  // the opening screen of the app: the same directions, in a square (ODIN and LoKI light up as they start)
  function splash(el) {
    var T = [62, 47], S = 58, svg = "", names = "";
    var ln = function (a, b, cls, wd) {
      return '<path class="' + cls + '" d="M' + a[0].toFixed(1) + " " + a[1].toFixed(1) + " L" + b[0].toFixed(1) + " " + b[1].toFixed(1) +
        '" stroke-width="' + wd + '" stroke-linecap="round" vector-effect="non-scaling-stroke"/>';
    };
    DECOR.forEach(function (d) {
      var u = unit(d[0]), r = rayLength(T, u, 100, 100, [], S * d[1] * 0.9);
      svg += ln(T, [T[0] + u[0] * r, T[1] + u[1] * r], "sp-decor", 3);
    });
    svg += ln([100, T[1]], T, "sp-protons", 5);
    Object.keys(PORTS).forEach(function (k) {
      var u = unit(PORTS[k].angle), r = S * rel(PORTS[k].length), E = [T[0] + u[0] * r, T[1] + u[1] * r];
      svg += ln(T, E, "sp-base", 7);
      if (k === "odin" || k === "loki") {
        svg += ln(T, E, "sp-line " + k, 9);
        var lx = E[0] + u[0] * 4, ly = E[1] + u[1] * 4;
        names += '<span class="sp-name ' + k + '" style="left:' + lx.toFixed(1) + "%;top:" + ly.toFixed(1) + "%;transform:translate(" +
          (u[0] < 0 ? "-100%" : "0") + "," + (u[1] < 0 ? "-100%" : "0") + ')">' + (k === "odin" ? "ODIN" : "LoKI") + "</span>";
      }
    });
    var tgt = el.querySelector(".sp-target");
    el.querySelectorAll("svg, .sp-name").forEach(function (n) { n.remove(); });
    el.insertAdjacentHTML("afterbegin", '<svg viewBox="0 0 100 100" aria-hidden="true">' +
      '<circle cx="' + T[0] + '" cy="' + T[1] + '" r="17" fill="#11161D" stroke="#283240" stroke-width="1.5" stroke-dasharray="3 4" vector-effect="non-scaling-stroke"></circle>' +
      svg + "</svg>");
    el.insertAdjacentHTML("beforeend", names);
    if (tgt) { tgt.style.left = T[0] + "%"; tgt.style.top = T[1] + "%"; }
  }

  // ---------------------------------------------------------------- the beam
  // ESS linac: 62.5 mA peak in pulses of 2.86 ms at 14 Hz (4 %) at every power; the power sets the proton energy
  // (P = E x 62.5 mA x 0.04: 0.8 GeV at 2 MW, 2.0 GeV at 5 MW), as source_power.py
  var HZ = 14, PEAK_MA = 62.5, PULSE_MS = 1000 * 0.04 / HZ, Q = PEAK_MA * PULSE_MS;   // 178.6 µC per pulse
  function energyGeV(p) { return p / (PEAK_MA * 0.04); }
  function pulsesToday() {
    var now = new Date(), midnight = new Date(now); midnight.setHours(0, 0, 0, 0);
    return Math.floor((now - midnight) / 1000 * HZ).toLocaleString("en-US");
  }
  function beamRow(el, power, o) {
    o = o || {};
    var p = Number(power) || 2;
    el.innerHTML = '<span class="on"><i></i>BEAM ON TARGET</span>' +
      '<span class="v"><b>' + p.toFixed(1) + "</b><span>MW" + (o.note ? " · " + esc(o.note) : "") + "</span></span>" +
      '<span class="v"><b>' + energyGeV(p).toFixed(1) + "</b><span>GeV</span></span>" +
      '<span class="v"><b>' + (Q * HZ / 1000).toFixed(1) + "</b><span>mA</span></span>" +
      '<span class="v"><b class="br-pulses">' + pulsesToday() + "</b><span>pulses today</span></span>" +
      '<span class="clock"><span class="br-clock">' + new Date().toLocaleTimeString("en-GB") + "</span> ›</span>";
    el.onclick = o.onClick || null;
    if (!el._tick) {
      el._tick = setInterval(function () {
        if (!el.isConnected || !el.offsetParent) return;
        var a = el.querySelector(".br-pulses"), c = el.querySelector(".br-clock");
        if (a) a.textContent = pulsesToday();
        if (c) c.textContent = new Date().toLocaleTimeString("en-GB");
      }, 1000);
    }
  }
  var beamTimer = null, beamState = null;
  function pulseSvg(e) {      // two periods of the time structure: 2.86 ms pulses every 71.4 ms (to scale)
    var W = 600, x0 = 20, per = 260, w = Math.max(per * PULSE_MS / (1000 / HZ), 3), h = 40;
    var s = '<line x1="' + x0 + '" y1="52" x2="' + (W - 10) + '" y2="52" stroke="#2C3644"/>';
    for (var k = 0; k < 3; k++) {
      var x = x0 + k * per;
      if (x + w > W - 10) break;
      s += '<rect x="' + x + '" y="' + (52 - h) + '" width="' + w + '" height="' + h + '" fill="#4ADE80"/>';
    }
    s += '<text x="' + (x0 + per / 2) + '" y="66" fill="#97A2B3" font-size="11" font-family="IBM Plex Mono, monospace" text-anchor="middle">71.4 ms between pulses (14 Hz)</text>';
    s += '<text x="' + (x0 + w + 6) + '" y="' + (52 - h + 10) + '" fill="#97A2B3" font-size="11" font-family="IBM Plex Mono, monospace">2.86 ms at ' + PEAK_MA + " mA, " + e.toFixed(1) + " GeV protons</text>";
    return s;
  }
  function beamTick() {
    var now = new Date();
    $("#beam-pulses").textContent = pulsesToday();
    $("#beam-clock").textContent = now.toLocaleTimeString("en-GB");
  }
  // state: {power_mw, choices: [[label, value]], fixed_by (text: locked), note, onSet(value)}
  function beamRender(st) {
    if (st) beamState = st;
    st = beamState;
    if (!st || !$("#beam")) return;
    var p = Number(st.power_mw) || 2, e = energyGeV(p);
    $("#beam-power").textContent = p.toFixed(1);
    $("#beam-current").textContent = (Q * HZ / 1000).toFixed(2);
    $("#beam-energy").textContent = e.toFixed(1) + " GeV";
    $("#beam-charge").textContent = Q.toFixed(1) + " µC";
    $("#beam-peak").textContent = PEAK_MA.toFixed(1) + " mA";
    $("#beam-pulse").innerHTML = pulseSvg(e);
    $("#beam-opts").innerHTML = (st.choices || [[p + " MW", p]]).map(function (c) {
      var on = c[1] === p;
      return '<label class="' + (on ? "on" : "") + '"><input type="radio" name="beam-p" value="' + c[1] + '"' + (on ? " checked" : "") +
        (st.fixed_by || !st.onSet ? " disabled" : "") + "> <span>" + esc(c[0]) + "</span></label>";
    }).join("");
    $("#beam-note").textContent = st.note || "";
    Array.prototype.forEach.call(document.querySelectorAll('input[name="beam-p"]'), function (r) {
      r.onchange = function () { if (st.onSet) st.onSet(Number(r.value)); };
    });
  }
  function beamOpen(st) {
    beamRender(st); beamTick();
    clearInterval(beamTimer); beamTimer = setInterval(beamTick, 250);
    if (!$("#beam").open) $("#beam").showModal();
  }

  // ---------------------------------------------------------------- the clients, the scientist, the introduction
  // threads: [{key, name}]; every card on one row
  function clients(el, threads, onMeet) {
    // one column per client: one client takes the whole width (as the beam row above), two share it, three as the
    // app (her remark of 2026-11-30)
    el.style.gridTemplateColumns = "repeat(" + Math.max(1, threads.length) + ", minmax(0, 1fr))";
    el.classList.toggle("one", threads.length === 1);
    el.innerHTML = threads.map(function (t) {
      return '<button type="button" class="team" data-t="' + t.key + '"><span class="t-top">' + vig(t.key) + "<b>" +
        esc(t.name || (TEAMS[t.key] || {}).name) + '</b></span><span class="t-go">Meet them ›</span></button>';
    }).join("");
    Array.prototype.forEach.call(el.querySelectorAll(".team"), function (b) { b.onclick = function () { onMeet(b.dataset.t); }; });
  }
  // the client (thread) of a request: an introduction or a free beamtime is the work of our own team (the instrument
  // thread); a thread that is not in TEAMS too. teamsOf(cards): the clients of these requests only, in the order of TEAMS
  // (the class page shows the clients of its requests, not the three: her remark of 2026-11-30)
  function teamOf(c) {
    return c.introduction || c.level === "all" || c.level === "free" || !TEAMS[c.thread] ? "instrument" : c.thread;
  }
  function teamsOf(cards) {
    var used = {};
    cards.forEach(function (c) { used[teamOf(c)] = true; });
    return Object.keys(TEAMS).filter(function (k) { return used[k]; });
  }
  // o: {name (of the client), counts: ["2 requests on ODIN", ...]}
  function openTeam(k, o) {
    o = o || {};
    var T = TEAMS[k] || TEAMS.instrument;
    $("#team-band").className = "team-band " + (TEAMS[k] ? k : "instrument") + "-bg";
    $("#team-band").innerHTML = vig(k) + "<div><small>" + esc(T.kind.toUpperCase()) + "</small><b>" + esc(o.name || T.name) + "</b></div>";
    $("#team-life").textContent = T.life;
    $("#team-help").textContent = T.help;
    $("#team-counts").innerHTML = (o.counts || []).map(function (c) { return "<span>" + esc(c) + "</span>"; }).join("");
    $("#team").showModal();
  }
  // a class whose teacher renamed the instrument scientists (classes._scientist): their name, initials and icon
  function setScientists(sc) {
    Object.keys(sc || {}).forEach(function (k) {
      var S = SCIENTIST[k], o = sc[k] || {};
      if (!S) return;
      if (!S.orig) S.orig = { name: S.name, initials: S.initials, face: S.face };
      if (o.name) {
        S.name = o.name;
        var ws = o.name.split(/\s+/).filter(function (w) { return !/^(dr|prof|professor|mr|ms|mrs)\.?$/i.test(w); });
        if (!ws.length) ws = [o.name];
        S.initials = (ws[0].charAt(0) + (ws.length > 1 ? ws[ws.length - 1].charAt(0) : "")).toUpperCase();   // Dr Anne Smith: AS
      }
      S.face = o.icon === "initials" ? "" : o.icon && o.icon !== "portrait" ? '<span class="emo">' + esc(o.icon) + "</span>"
        : o.name ? "" : S.orig.face;     // (the drawn portrait is Maja's: with another name, the initials)
    });
  }
  function mentor(el, S, msg) {
    if (!S) { el.innerHTML = ""; return; }
    el.innerHTML = '<div class="av' + (S.face ? ' face' : '') + '">' + (S.face || esc(S.initials)) +
      '<i aria-label="new message"></i></div><div class="m-txt">' +
      '<div class="who"><b>' + esc(S.name) + "</b> <span>" + esc(S.role) + ' · message</span></div><div class="bub">' + esc(msg) + "</div></div>";
  }
  // o: {instrument, data (attributes of the buttons), duration, state ("started · 40 %"), badge: ["start"|"cont", text],
  //     again (show START AGAIN), againData (extra attributes of START AGAIN)}
  function introBar(o) {
    var parts = (PARTS[o.instrument] || []).map(function (x) {
      return '<span class="part" style="left:' + x[1] + '%"></span><span class="lab" style="left:' + x[1] + '%">' + x[0] + "</span>";
    }).join("");
    return '<div class="ib-main"><button type="button" class="ib-open" data-act="open" ' + (o.data || "") + ">" +
      '<span class="ib-txt"><b>Introduction' + (o.duration ? " · " + esc(o.duration) : "") + "</b><span>how the instrument works" +
      (o.state ? " <em>· " + esc(o.state) + "</em>" : "") + "</span></span>" +
      '<span class="ib-lw"><span class="ib-line" aria-hidden="true"><span class="rail"></span>' + parts + '<span class="dot"></span></span></span></button>' +
      '<span class="ib-acts"><button type="button" class="ib-badge ' + o.badge[0] + '" data-act="open" ' + (o.data || "") + ">" + esc(o.badge[1]) + "</button>" +
      (o.again ? '<button type="button" class="ib-badge again2" data-act="reset" ' + (o.data || "") + " " + (o.againData || "") +
        ' title="Your answers and the state of this introduction are put aside: you start from the beginning.">START AGAIN</button>' : "") +
      "</span></div>";
  }

  // ---------------------------------------------------------------- the table of the requests
  // head(["REF", "FROM", "REQUEST", "STATUS"]); row({key, thread, num, client, title, sub, status: [cls, label] or
  // html (last column), open, done, dim, detail (html), froms}); froms: [{thread, client}] when one request comes from
  // several clients (one experiment, a sample for each: the beamtime of exercise 7), shown together on one row
  function head(cols) { return '<div class="r-head">' + cols.map(function (c) { return "<span>" + esc(c) + "</span>"; }).join("") + "</div>"; }
  function ref(thread, num) {
    var t = TEAMS[thread] ? thread : "instrument";
    return TEAMS[t].prefix + "-" + ("0" + num).slice(-2);
  }
  function row(o) {
    var t = TEAMS[o.thread] ? o.thread : "instrument";
    var last = o.statusHtml != null ? o.statusHtml : '<span class="r-st ' + o.status[0] + '">' + esc(o.status[1]) + "</span>";
    return '<button type="button" class="r-row' + (o.done ? " done" : "") + (o.dim ? " dim" : "") + (o.open ? " open" : "") +
      '" data-key="' + esc(o.key) + '" aria-expanded="' + !!o.open + '">' +
      '<span class="r-ref ' + t + '-fg">' + ref(t, o.num) + (o.refSub ? "<small>" + esc(o.refSub) + "</small>" : "") + "</span>" +
      (o.froms && o.froms.length > 1
        ? '<span class="r-from multi" title="' + esc(o.froms.map(function (f) { return f.client; }).join(" and ")) + '">' +
          o.froms.map(function (f) { return vig(f.thread, true); }).join("") +
          "<span>" + o.froms.map(function (f) { return esc(f.client); }).join("<br>") + "</span></span>"
        : '<span class="r-from">' + vig(t, true) + "<span>" + esc(o.client || TEAMS[t].name) + "</span></span>") +
      '<span class="r-title">' + esc(o.title) + (o.sub ? "<small>" + esc(o.sub) + "</small>" : "") + "</span>" +
      last + "</button>" +
      (o.open ? '<div class="r-detail" data-key="' + esc(o.key) + '">' + (o.detail || "") + "</div>" : "");
  }

  // ---------------------------------------------------------------- the loading screen of a page
  // Shown while a page or notebook opens (the server starts its kernel first), in the app and on the class page: the
  // steps of its preparation (in their usual order: the server cannot tell them apart, so they follow the time and the
  // last one waits for the page), the instrument drawn with a neutron running along it, a fact about ESS (her request
  // of 2026-11-27; the same in the app and on the class page, 2026-11-30).
  //   var stop = CatalogueView.loadingCover(div, { title: "ODIN · Martian meteorite", instrument: "odin" });
  //   ... stop() when the page has arrived (then remove the div). div gets the class "cover" (catalogue.css).
  var FACTS = [
    "ESS sends 14 pulses of protons per second onto its tungsten target: each pulse makes the neutrons of all the instruments at once.",
    "A neutron that reaches the camera of ODIN has flown about 60 m from the target; its time of flight tells its wavelength.",
    "Neutrons go through centimeters of steel but are stopped by a few millimeters of water: they see what X-rays miss.",
    "The target wheel of ESS turns one sector of 36 for each pulse, so that the heat of the protons is shared out.",
    "LoKI sees objects from 1 to 100 nanometers: the size of proteins, micelles and nanoparticles.",
    "Every instrument of the twin is simulated with McStas, from the official model of ESS: the same source, guides and choppers.",
    "Your files have the format of the real instrument (NeXus) and are reduced with the software of ESS.",
  ];
  var INSTR_NAMES = { odin: "ODIN", loki: "LoKI" };
  function loadingCover(cover, o) {
    o = o || {};
    var k = o.instrument || "", name = INSTR_NAMES[k] || "the instrument";
    var steps = ["The server starts a session for you", "The twin of " + name + " is loaded (the official ESS model)",
                 "The sample and the beam are prepared", "The page draws its first pictures"];
    var parts = PARTS[k] || [];
    cover.classList.add("cover");
    cover.setAttribute("role", "status");
    cover.innerHTML = '<div class="box"><div><div class="cv-k">Preparing</div><h2 class="cv-title">' + esc(o.title || "") + "</h2></div>" +
      '<div class="cv-line" aria-hidden="true"><span class="rail"></span>' + parts.map(function (x) {
        return '<span class="part" style="left:' + x[1] + '%"></span><span class="lab" style="left:' + x[1] + '%">' + esc(x[0]) + "</span>";
      }).join("") + '<span class="dot"></span></div>' +
      '<ol class="cv-steps">' + steps.map(function (t) { return "<li><i></i>" + esc(t) + "</li>"; }).join("") + "</ol>" +
      '<div class="cv-row"><span>A few seconds; up to a minute when many open at once.</span><span class="cv-t">0 s</span></div>' +
      '<div class="cv-fact"><span>DID YOU KNOW</span><p></p></div></div>';
    var li = cover.querySelectorAll(".cv-steps li"), pt = cover.querySelectorAll(".cv-line .part");
    var t0 = Date.now(), at = [0, 3, 8, 14], f = Math.floor(Math.random() * FACTS.length);
    function fact() { cover.querySelector(".cv-fact p").textContent = FACTS[f++ % FACTS.length]; }
    function tick() {
      var s = (Date.now() - t0) / 1000, now = 0;
      for (var i = 0; i < at.length; i++) if (s >= at[i]) now = i;
      Array.prototype.forEach.call(li, function (e, i) { e.classList.toggle("done", i < now); e.classList.toggle("now", i === now); });
      Array.prototype.forEach.call(pt, function (e, i) { e.classList.toggle("lit", i <= Math.round(now * (pt.length - 1) / (li.length - 1))); });
      cover.querySelector(".cv-t").textContent = Math.round(s) + " s";
    }
    fact(); tick();
    var h1 = setInterval(tick, 500), h2 = setInterval(fact, 7000);
    return function () { clearInterval(h1); clearInterval(h2); };
  }

  window.CatalogueView = {
    TEAMS: TEAMS, SCIENTIST: SCIENTIST, setScientists: setScientists, PARTS: PARTS, PORTS: PORTS, LOGO: LOGO, Q: Q, PEAK_MA: PEAK_MA, energyGeV: energyGeV,
    esc: esc, vig: vig, mount: mount, hall: hall, layoutHall: layoutHall, splash: splash,
    beamRow: beamRow, pulsesToday: pulsesToday, beamScreen: { open: beamOpen, render: beamRender },
    clients: clients, teamOf: teamOf, teamsOf: teamsOf, openTeam: openTeam, mentor: mentor, introBar: introBar, head: head, row: row, ref: ref,
    loadingCover: loadingCover,
  };
})();
