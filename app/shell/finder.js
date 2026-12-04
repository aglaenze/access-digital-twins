// "Which instrument for my sample?" (her decision of 2026-12-03): a button above the hall of the catalogue, in the app
// and (since 2026-12-04, when the teacher ticks it) on the start page of a class. The student describes a
// sample (a piece of a material, or particles in a liquid) or takes one of the sample library, says what they want to
// know; the server (instrument_finder.py, GET|POST /twin/finder) computes what ODIN and LoKI would see and ranks the
// instruments; a click opens the free beamtime of the instrument chosen, with the sample when the library has it
// (act({act: "newfree", sample}) of app.js).
// The page that loads this file may set window.FinderHost before it: {api(method, path, body), enabled(),
// canOpen(instrument), open(instrument, sample)}; the class page does (tree-lab.html: /twin-class/finder, the button
// only when the teacher ticked it, "Free beamtime on ..." only for an instrument whose free beamtime the class has).
// Without it: the app (twins.api, /twin/finder, act newfree of app.js).
(function () {
  "use strict";
  var CV = window.CatalogueView;
  var H = window.FinderHost || {
    api: function (m, p, b) { return window.twins.api(m, p, b); },
    path: "/twin/finder",
    enabled: function () { return true; },
    canOpen: function () { return true; },
    open: appOpen
  };
  var esc = CV.esc;
  var opts = null, loading = false, kind = "solid", question = "";

  var CSS =
    "#hall-kick{display:flex;align-items:center;justify-content:space-between;gap:10px}" +
    ".fd-btn{font:600 12px var(--mono);letter-spacing:.04em;text-transform:none;padding:5px 11px;border-radius:999px;" +
    "border:1.5px solid var(--strong);background:var(--card);color:var(--text);cursor:pointer;white-space:nowrap}" +
    ".fd-btn:hover{background:var(--teal-l)}" +
    ".pick-inst .fd-btn{margin-top:4px;font-size:13px;padding:7px 14px}" +
    "dialog.fd{width:min(1040px,94vw);max-height:92vh;padding:0;border:1.5px solid var(--strong);border-radius:10px;" +
    "background:var(--card);color:var(--text);box-shadow:6px 6px 0 var(--strong)}" +
    "dialog.fd::backdrop{background:rgba(11,15,20,.45)}" +
    ".fd-top{display:flex;align-items:center;gap:12px;padding:14px 22px;background:var(--ink);color:var(--on-ink)}" +
    ".fd-top h2{margin:0;font:600 20px var(--head);flex:1}.fd-top button{background:none;border:0;color:var(--on-ink);font-size:18px;cursor:pointer}" +
    ".fd-body{padding:16px 22px 22px;overflow:auto;max-height:calc(92vh - 60px)}" +
    ".fd-step{margin:0 0 16px}.fd-step>.kick{display:block;margin-bottom:8px}" +
    ".fd-tabs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}" +
    ".fd-tabs button,.fd-q button{border:1.5px solid var(--line2);background:var(--panel);color:var(--text);border-radius:8px;" +
    "padding:8px 12px;cursor:pointer;font:inherit;text-align:left}" +
    ".fd-tabs button.on,.fd-q button.on{border-color:var(--teal);background:var(--teal-l);box-shadow:0 0 0 1px var(--teal)}" +
    ".fd-q{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:8px}" +
    ".fd-q b{display:block;font-size:14px}.fd-q span{display:block;font-size:12px;color:var(--muted);margin-top:2px}" +
    ".fd-form{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:flex-end}" +
    ".fd-form label{display:flex;flex-direction:column;gap:3px;font-size:12px;color:var(--muted)}" +
    ".fd-form select,.fd-form input,.fd-own{font:inherit;font-size:14px;padding:6px 8px;border:1.5px solid var(--line2);" +
    "border-radius:6px;background:var(--card);color:var(--text)}" +
    ".fd-form input[type=number]{width:90px}.fd-own{width:100%;box-sizing:border-box;margin-top:8px;min-height:38px}" +
    ".fd-go{display:flex;align-items:center;gap:14px}.fd-go .primary{height:42px;padding:0 20px;border-radius:6px;border:0;" +
    "background:var(--go);color:var(--go-ink);font:700 14px inherit;cursor:pointer}.fd-go .primary:disabled{opacity:.6;cursor:progress}" +
    ".fd-msg{font-size:13px;color:var(--muted)}.fd-err{color:var(--red)}" +
    ".fd-res h3{font:600 17px var(--head);margin:18px 0 8px}" +
    ".fd-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}" +
    ".fd-card{border:1.5px solid var(--line2);border-radius:8px;padding:10px 12px;background:var(--panel);display:flex;flex-direction:column;gap:6px}" +
    ".fd-card.best{border-color:var(--teal);box-shadow:3px 3px 0 var(--teal)}.fd-card.no{opacity:.75}" +
    ".fd-card .fd-h{display:flex;align-items:center;gap:8px}.fd-card .fd-h b{font:600 17px var(--head);flex:1}" +
    ".fd-chip{font:600 10px var(--mono);letter-spacing:.06em;text-transform:uppercase;padding:2px 7px;border-radius:999px;border:1px solid currentColor}" +
    ".fd-chip.best{color:var(--teal)}.fd-chip.possible{color:var(--msc)}.fd-chip.no{color:var(--muted)}" +
    ".fd-card p{margin:0;font-size:13px;line-height:1.45}.fd-card button{align-self:flex-start;margin-top:auto;font:600 12px var(--mono);" +
    "padding:6px 10px;border-radius:6px;border:1.5px solid var(--strong);background:var(--card);color:var(--text);cursor:pointer}" +
    ".fd-card button:hover{background:var(--teal-l)}" +
    ".fd-fig{margin:6px 0 14px}.fd-fig img{max-width:100%;background:#fff;border:1px solid var(--line);border-radius:6px}" +
    ".fd-fig p{font-size:13px;line-height:1.5;margin:6px 0 0;max-width:880px}" +
    ".fd-own-echo{font-style:italic;color:var(--muted);font-size:13px}";

  var DIALOG =
    '<dialog id="fd" class="fd" aria-label="Which instrument for my sample?"><div class="fd-top"><h2>Which instrument for my sample?</h2>' +
    '<button type="button" id="fd-x" aria-label="Close">✕</button></div><div class="fd-body">' +
    '<p class="fd-msg" style="margin-top:0">Each instrument answers its own kind of question. Describe your sample, say what you want to know, ' +
    'and the twin shows what each instrument would see, computed with the same physics as the instruments of the twin.</p>' +
    '<div class="fd-step"><span class="kick">1 · Your sample</span><div class="fd-tabs" id="fd-kinds">' +
    '<button type="button" data-k="solid"><b>A piece of a material</b></button>' +
    '<button type="button" data-k="particles"><b>Particles in a liquid</b></button>' +
    '<button type="button" data-k="library"><b>A sample of the library</b></button></div><div id="fd-form" class="fd-form"></div></div>' +
    '<div class="fd-step"><span class="kick">2 · What do you want to know?</span><div class="fd-q" id="fd-q"></div>' +
    '<textarea id="fd-own" class="fd-own" rows="1" placeholder="Your question in your own words (optional)"></textarea></div>' +
    '<div class="fd-go"><button type="button" class="primary" id="fd-go">What would each instrument see?</button><span id="fd-msg" class="fd-msg"></span></div>' +
    '<div id="fd-res" class="fd-res"></div></div></dialog>';

  function num(id, label, val, step, min, max) {
    return '<label>' + esc(label) + '<input type="number" id="' + id + '" value="' + val + '" step="' + step + '" min="' + min + '" max="' + max + '"></label>';
  }
  function form() {
    var f = document.getElementById("fd-form");
    if (kind === "solid") {
      var groups = {};
      opts.solids.forEach(function (s) { (groups[s.group] = groups[s.group] || []).push(s.label); });
      f.innerHTML = '<label>Material<select id="fd-mat">' + Object.keys(groups).map(function (g) {
        return '<optgroup label="' + esc(g) + '">' + groups[g].map(function (l) { return "<option>" + esc(l) + "</option>"; }).join("") + "</optgroup>";
      }).join("") + "</select></label>" + num("fd-t", "Thickness along the beam [mm]", 5, 0.5, 0.01, 500) +
        num("fd-w", "Width [mm]", 10, 1, 0.1, 500);
    } else if (kind === "particles") {
      f.innerHTML = '<label>Particles of<select id="fd-part">' + opts.particles.map(function (p) { return "<option>" + esc(p) + "</option>"; }).join("") +
        "</select></label>" + num("fd-r", "Radius [nm]", 5, 0.5, 0.2, 5000) + num("fd-phi", "Volume fraction [%]", 1, 0.5, 0.001, 30) +
        '<label>Liquid<select id="fd-d2o"><option value="1">heavy water D₂O</option><option value="0">water H₂O</option>' +
        '<option value="0.5">half and half</option></select></label>' + num("fd-gap", "Cell thickness [mm]", 1, 0.5, 0.1, 10);
    } else {
      f.innerHTML = '<label>Sample<select id="fd-lib">' + ["odin", "loki"].map(function (i) {
        return '<optgroup label="' + (i === "odin" ? "ODIN library (pieces)" : "LoKI library (liquids)") + '">' + opts.library.filter(function (s) {
          return s.instrument === i; }).map(function (s) { return '<option value="' + i + ":" + esc(s.name) + '">' + esc(s.title) + "</option>"; }).join("") + "</optgroup>";
      }).join("") + "</select></label>";
    }
    Array.prototype.forEach.call(document.querySelectorAll("#fd-kinds button"), function (b) { b.classList.toggle("on", b.dataset.k === kind); });
  }
  function val(id) { return document.getElementById(id).value; }
  function sample() {
    if (kind === "solid") return { source: "solid", material: val("fd-mat"), thickness_mm: +val("fd-t"), width_mm: +val("fd-w") };
    if (kind === "particles") return { source: "particles", particle: val("fd-part"), radius_nm: +val("fd-r"), fraction_pct: +val("fd-phi"),
                                       d2o: +val("fd-d2o"), thickness_mm: +val("fd-gap") };
    var v = val("fd-lib").split(":");
    return { source: "library", instrument: v[0], name: v[1] };
  }

  var CAPTION = {
    scales: "Each bar is the range of sizes an instrument sees. The dashed red line is your sample (or its particles): " +
      "an instrument sees it when the line crosses its bar. The scale jumps by 10 at each step: a nanometer is a million " +
      "times smaller than a millimeter, so no single instrument covers both.",
    odin: "Left: what the camera of ODIN would record at 3 Å, without the noise of a real measurement: dark where the sample " +
      "removes neutrons from the beam. Right: the fraction T of the beam that goes through, wavelength by wavelength (ODIN " +
      "sorts all of them at once by their time of flight). A sudden jump up is a Bragg edge: a crystal reflects neutrons " +
      "away only when the wavelength is shorter than twice the distance between its planes of atoms, so beyond that " +
      "wavelength more of them go through. Its place tells the crystal; a small shift of it, the strain.",
    loki: "The black curve is how strongly the sample scatters at each Q (Q grows with the angle; a size of about π/Q " +
      "goes with each Q). The flat plateau at small Q, then the drop, give the size of the particles: the larger they " +
      "are, the smaller the Q where it drops. The dotted line is the solvent alone: below it the particles are lost. The " +
      "orange band is what the detectors of LoKI cover."
  };

  function result(r) {
    var own = val("fd-own").trim();
    var cards = r.verdict.map(function (v) {
      var label = { best: "best match", possible: "possible", no: "not for this question" }[v.rank];
      var btn = v.can_open && v.rank !== "no" && H.canOpen(v.instrument) ? '<button type="button" data-open="' + v.instrument + '" data-sample="' + esc(v.open) + '">' +
        (v.open ? "Free beamtime on " + esc(v.name) + " with this sample ›" : "Free beamtime on " + esc(v.name) + " ›") + "</button>" : "";
      return '<div class="fd-card ' + v.rank + '"><div class="fd-h"><b>' + esc(v.name) + '</b><span class="fd-chip ' + v.rank + '">' +
        label + "</span></div><p>" + esc(v.text) + "</p>" + btn + "</div>";
    }).join("");
    var fig = function (k, title) {
      return r.figures[k] ? '<div class="fd-fig"><h3>' + title + '</h3><img alt="' + esc(title) + '" src="data:image/png;base64,' +
        r.figures[k] + '"><p>' + CAPTION[k] + "</p></div>" : "";
    };
    var loki = r.figures.loki ? fig("loki", "What LoKI would see") : '<div class="fd-fig"><h3>What LoKI would see</h3><p>LoKI measures ' +
      "how a sample scatters at small angles; the twin has its model for particles in a liquid only, so no curve here. " +
      "Read its card above.</p></div>";
    document.getElementById("fd-res").innerHTML = '<h3>' + esc(r.title) + "</h3>" +
      (own ? '<p class="fd-own-echo">Your question: ' + esc(own) + "</p>" : "") + '<div class="fd-cards">' + cards + "</div>" +
      fig("scales", "Which instrument sees which size") + fig("odin", "What ODIN would see") + loki;
    Array.prototype.forEach.call(document.querySelectorAll("#fd-res [data-open]"), function (b) {
      b.onclick = function () { openFree(b.dataset.open, b.dataset.sample); };
    });
  }

  function openFree(k, smp) {
    document.getElementById("fd").close();
    H.open(k, smp);
  }
  function appOpen(k, smp) {
    // the catalogue of app.js (classic scripts share their top-level bindings): the instrument chosen, then a new
    // free beamtime of the user office (askProposal), its page opened with the sample on the sample changer
    try {
      instr = k;                                           // eslint-disable-line no-undef
      renderCatalogue();                                   // eslint-disable-line no-undef
      if (!smp) toast("Your sample is not in the library: build it in the sample builder of the free beamtime " +
                      "(button Sample builder), then mount it.", 9000);      // eslint-disable-line no-undef
      act({ act: "newfree", sample: smp || "" });          // eslint-disable-line no-undef
    } catch (e) { console.warn("finder: open", e); }
  }

  async function go() {
    if (!question) { msg("Choose what you want to know (step 2).", true); return; }
    var b = document.getElementById("fd-go");
    b.disabled = true;
    msg(kind === "library" ? "The twin builds the sample and computes… (a rock of the library: up to 20 s the first time)" : "The twin computes…");
    try {
      var r = await H.api("POST", H.path, { sample: sample(), question: question });
      if (r.error) { msg(r.error, true); return; }
      msg("");
      result(r);
      document.getElementById("fd-res").scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (e) { msg(String(e.message || e), true); } finally { b.disabled = false; }
  }
  function msg(t, err) { var m = document.getElementById("fd-msg"); m.textContent = t; m.classList.toggle("fd-err", !!err); }

  async function open() {
    var d = document.getElementById("fd");
    if (!d.open) d.showModal();                // at once: the list of samples may take some seconds the first time
    if (!opts && !loading) {
      loading = true;
      var b = document.getElementById("fd-go");
      b.disabled = true;
      msg("Loading the samples of the twin… (some seconds the first time)");
      try { opts = await H.api("GET", H.path); } catch (e) { console.warn("finder", e); msg(String(e.message || e), true); return; }
      finally { b.disabled = false; loading = false; }
      if (opts.error) { var err = opts.error; opts = null; msg(err, true); return; }
      msg("");
      document.getElementById("fd-q").innerHTML = opts.questions.map(function (q) {
        return '<button type="button" data-q="' + q.id + '"><b>' + esc(q.label) + "</b><span>" + esc(q.hint) + "</span></button>";
      }).join("");
      Array.prototype.forEach.call(document.querySelectorAll("#fd-q button"), function (b) {
        b.onclick = function () {
          question = b.dataset.q;
          Array.prototype.forEach.call(document.querySelectorAll("#fd-q button"), function (x) { x.classList.toggle("on", x === b); });
        };
      });
      form();
    }
  }

  function addButton() {               // above the hall, next to "Choose an instrument" (redrawn by the catalogue)
    var k = document.getElementById("hall-kick");
    if (!k || k.querySelector(".fd-btn") || !H.enabled()) return;
    var b = document.createElement("button");
    b.type = "button";
    b.className = "fd-btn";
    b.textContent = "Which instrument for my sample?";
    b.title = "Describe your sample and your question: the twin shows what each instrument would see";
    k.append(b);
  }

  document.head.insertAdjacentHTML("beforeend", "<style>" + CSS + "</style>");
  document.body.insertAdjacentHTML("beforeend", DIALOG);
  document.getElementById("fd-x").onclick = function () { document.getElementById("fd").close(); };
  document.getElementById("fd").addEventListener("click", function (e) { if (e.target.id === "fd") e.target.close(); });
  Array.prototype.forEach.call(document.querySelectorAll("#fd-kinds button"), function (b) {
    b.onclick = function () { kind = b.dataset.k; form(); };
  });
  document.getElementById("fd-go").onclick = go;
  document.addEventListener("click", function (e) {
    if (e.target.closest && e.target.closest(".fd-btn")) open();
  });
  addButton();
  new MutationObserver(addButton).observe(document.getElementById("pane-cat") || document.body, { childList: true, subtree: true });
  window.InstrumentFinder = { open: open, refresh: addButton };
})();
