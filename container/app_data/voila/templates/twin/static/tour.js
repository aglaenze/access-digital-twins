// A guided tour of a page, told by Lena Dahl of the user office of ESS: everything is darkened but the element
// shown (outlined in yellow), a bubble with her avatar, a short text, Back / Next / Skip and dots for the steps. It
// follows its element when the page scrolls or changes size. Used by the app (catalogue, classes) and the online
// class page. SOURCE: container/app_data/voila/templates/twin/static/tour.js; the app ships a copy in app/shell/
// (see the head of catalogue_view.js). No dependency; its own style sheet (the colors of catalogue.css when present).
//
//   TwinTour.start(steps, opts)       runs the tour now; a Promise of "done" (to its end) or "skipped"
//   TwinTour.offer(key, steps, opts)  once per key: Lena offers the tour beside the Tour button, which glows until
//                                     the tour is done or declined ("Show me around" / "Not now"); the answer is kept
//                                     (opts.store, default localStorage "twin-tour:<key>"). Returns the state:
//                                     "offered", "done" or "declined".
//   TwinTour.glow(button, on)         the Tour button glows (or not)
//   TwinTour.stop()                   ends a tour or an offer now (no answer kept)
//   TwinTour.active()                 true while a tour or an offer is shown
//
//   a step:  { sel: "#css" | () => Element,   the element shown (none: the bubble in the middle, all darkened)
//              title, text: string | () => string,
//              before: () => void | Promise,  run first (open a tab, a menu...)
//              waitFor: () => boolean,        the student must act (e.g. click an instrument): no Next button, the
//                                             element can be clicked, the tour goes on by itself when it is true
//                                             (when already true at the step: a normal step)
//              placement: "bottom" | "top" | "right" | "left" | "center" }   (default: where there is room)
//   opts:    { button (Element or selector: the Tour button), speaker: {name, role, initials},
//              store: {get(key), set(key, value)}, onEnd(result), key (for start: kept as "done"/"declined") }
(function () {
  "use strict";
  var LENA = { name: "Lena Dahl", role: "User office, ESS", initials: "LD" };
  var CSS =
    ".tt-root{position:fixed;inset:0;z-index:2147483000;pointer-events:none;font-family:'IBM Plex Sans','Segoe UI',system-ui,sans-serif}" +
    ".tt-shade{position:fixed;background:rgba(8,10,14,.62);pointer-events:auto;transition:all .18s ease}" +
    ".tt-hole{position:fixed;border-radius:8px;outline:3px solid #F2C230;outline-offset:0;box-shadow:0 0 0 6px rgba(242,194,48,.25);pointer-events:none;transition:all .18s ease}" +
    ".tt-hole.wait{animation:tt-ring 1.4s ease-in-out infinite}" +
    "@keyframes tt-ring{50%{box-shadow:0 0 0 12px rgba(242,194,48,.12)}}" +
    ".tt-block{position:fixed;pointer-events:auto;background:transparent}" +
    "body.tt-away .tt-offer{display:none}" +          /* (the invitation waits while a page tab is shown) */
    ".tt-bub{position:fixed;width:min(360px,calc(100vw - 24px));pointer-events:auto;background:var(--card,#fff);color:var(--text,#1B1F24);" +
    "border:1.5px solid var(--strong,#1B1F24);border-radius:10px;box-shadow:0 18px 48px rgba(0,0,0,.35);padding:14px 16px 12px;" +
    "display:flex;flex-direction:column;gap:8px;transition:left .18s ease,top .18s ease;animation:tt-in .2s ease-out}" +
    "@keyframes tt-in{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}" +
    ".tt-head{display:flex;align-items:center;gap:10px}" +
    ".tt-av{flex:none;width:38px;height:38px;border-radius:50%;background:#1E7B4E;color:#fff;display:flex;align-items:center;justify-content:center;" +
    "font-weight:700;font-size:13px;letter-spacing:.02em;box-shadow:0 0 0 2px var(--card,#fff),0 0 0 3.5px #1E7B4E}" +
    ".tt-who{flex:1;min-width:0;display:flex;flex-direction:column;line-height:1.2}" +
    ".tt-who b{font-size:14px}.tt-who small{font-family:'IBM Plex Mono',Consolas,monospace;font-size:11px;color:var(--muted,#566057)}" +
    ".tt-x{border:0;background:transparent;color:var(--muted,#566057);font:inherit;font-size:12.5px;cursor:pointer;padding:4px 6px;border-radius:4px}" +
    ".tt-x:hover{color:var(--text,#1B1F24);background:var(--soft,#E6E9E2)}" +
    ".tt-bub h4{margin:2px 0 0;font-family:'IBM Plex Sans Condensed','Segoe UI',system-ui,sans-serif;font-weight:700;font-size:19px;line-height:1.15}" +
    ".tt-bub p{margin:0;font-size:14px;line-height:1.5}" +
    ".tt-foot{display:flex;align-items:center;gap:8px;margin-top:4px}" +
    ".tt-dots{flex:1;display:flex;gap:5px;flex-wrap:wrap}" +
    ".tt-dots i{width:7px;height:7px;border-radius:50%;background:var(--line2,#BFC5BC)}.tt-dots i.on{background:#F2C230;width:16px;border-radius:4px}" +
    ".tt-dots i.past{background:var(--muted,#566057)}" +
    ".tt-b{font-family:'IBM Plex Mono',Consolas,monospace;font-weight:600;font-size:12px;letter-spacing:.06em;text-transform:uppercase;padding:7px 12px;" +
    "border-radius:4px;border:1px solid var(--strong,#1B1F24);background:transparent;color:var(--text,#1B1F24);cursor:pointer;white-space:nowrap}" +
    ".tt-b.go{background:var(--go,#1B1F24);color:var(--go-ink,#fff);border-color:var(--go,#1B1F24)}.tt-b:hover{filter:brightness(1.12)}" +
    ".tt-wait{font-family:'IBM Plex Mono',Consolas,monospace;font-size:11.5px;color:var(--muted,#566057);display:flex;align-items:center;gap:6px}" +
    ".tt-wait i{width:8px;height:8px;border-radius:50%;background:#F2C230;animation:tt-blink 1s infinite}" +
    "@keyframes tt-blink{50%{opacity:.3}}" +
    ".tt-arrow{position:absolute;width:12px;height:12px;background:var(--card,#fff);border:1.5px solid var(--strong,#1B1F24);transform:rotate(45deg)}" +
    ".tt-glow{position:relative;border-color:#F2C230!important;color:#F2C230!important;animation:tt-glow 1.6s ease-in-out infinite}" +
    "@keyframes tt-glow{0%,100%{box-shadow:0 0 0 0 rgba(242,194,48,.6)}50%{box-shadow:0 0 0 7px rgba(242,194,48,0)}}" +
    ".tt-offer .tt-acts{display:flex;gap:8px;justify-content:flex-end;margin-top:4px}" +
    "@media (prefers-reduced-motion: reduce){.tt-glow,.tt-hole.wait,.tt-bub,.tt-wait i{animation:none}}";

  var cur = null;        // the tour or offer shown: {root, stop}
  function css() {
    if (document.getElementById("tt-css")) return;
    var s = document.createElement("style"); s.id = "tt-css"; s.textContent = CSS; document.head.appendChild(s);
  }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function div(cls, parent) { var d = document.createElement("div"); d.className = cls; if (parent) parent.appendChild(d); return d; }
  function node(x) { if (!x) return null; if (typeof x === "function") { try { return x(); } catch (e) { return null; } } return document.querySelector(x); }
  function visible(n) { if (!n || !n.isConnected) return false; var r = n.getBoundingClientRect(); return r.width > 0 && r.height > 0; }
  function defaultStore() {
    return { get: function (k) { try { return localStorage.getItem("twin-tour:" + k); } catch (e) { return null; } },
             set: function (k, v) { try { localStorage.setItem("twin-tour:" + k, v); } catch (e) { /* private window */ } } };
  }
  function head(sp) {
    return '<div class="tt-head"><span class="tt-av">' + esc(sp.initials) + '</span><span class="tt-who"><b>' + esc(sp.name) +
      "</b><small>" + esc(sp.role) + '</small></span><button type="button" class="tt-x" data-tt="skip">Skip</button></div>';
  }
  function glow(btn, on) { var b = node(btn); if (on) css(); if (b) b.classList.toggle("tt-glow", !!on); }

  // places the bubble beside the rectangle r (or in the middle), inside the window
  function placeBubble(bub, r, pref) {
    var vw = window.innerWidth, vh = window.innerHeight, bw = bub.offsetWidth, bh = bub.offsetHeight, g = 14, x, y;
    if (!r || pref === "center") { x = (vw - bw) / 2; y = (vh - bh) / 2; }
    else {
      var fits = {
        bottom: r.bottom + g + bh < vh - 8, top: r.top - g - bh > 8,
        right: r.right + g + bw < vw - 8, left: r.left - g - bw > 8,
      };
      var order = [pref, "bottom", "top", "right", "left"].filter(function (p) { return p && fits[p]; });
      var side = order[0];
      if (side === "bottom" || side === "top") {
        x = Math.min(Math.max(r.left + r.width / 2 - bw / 2, 12), vw - bw - 12);
        y = side === "bottom" ? r.bottom + g : r.top - g - bh;
      } else if (side === "right" || side === "left") {
        x = side === "right" ? r.right + g : r.left - g - bw;
        y = Math.min(Math.max(r.top + r.height / 2 - bh / 2, 12), vh - bh - 12);
      } else {                  // a large element: the bubble over its lower right corner
        x = Math.min(r.right, vw) - bw - 18; y = Math.min(r.bottom, vh) - bh - 18;
        x = Math.max(12, x); y = Math.max(12, y);
      }
    }
    bub.style.left = Math.round(x) + "px"; bub.style.top = Math.round(y) + "px";
  }

  function stop() { if (cur) { var c = cur; cur = null; c.stop(); } }

  function start(steps, opts) {
    opts = opts || {};
    stop(); css();
    var sp = opts.speaker || LENA, store = opts.store || defaultStore();
    var root = div("tt-root"); document.body.appendChild(root);
    var shades = [div("tt-shade", root), div("tt-shade", root), div("tt-shade", root), div("tt-shade", root)];
    var hole = div("tt-hole", root), block = div("tt-block", root), bub = div("tt-bub", root);
    bub.setAttribute("role", "dialog"); bub.setAttribute("aria-live", "polite");
    var i = -1, target = null, waiting = false, poll = null, raf = 0, lastKey = "", resolve, ended = false;
    var done = new Promise(function (r) { resolve = r; });
    var step = function () { return steps[i] || {}; };
    function layout() {
      var vw = window.innerWidth, vh = window.innerHeight, r = null;
      if (target && visible(target)) {
        var b = target.getBoundingClientRect(), p = 6;
        r = { left: Math.max(b.left - p, 2), top: Math.max(b.top - p, 2), right: Math.min(b.right + p, vw - 2), bottom: Math.min(b.bottom + p, vh - 2) };
        r.width = r.right - r.left; r.height = r.bottom - r.top;
      }
      var key = r ? [r.left, r.top, r.width, r.height].map(Math.round).join(",") : "none";
      key += "|" + vw + "x" + vh + "|" + bub.offsetHeight + "|" + i;
      if (key === lastKey) return;
      lastKey = key;
      var set = function (n, x, y, w, h) { n.style.left = x + "px"; n.style.top = y + "px"; n.style.width = Math.max(0, w) + "px"; n.style.height = Math.max(0, h) + "px"; };
      if (!r) {
        set(shades[0], 0, 0, vw, vh); [1, 2, 3].forEach(function (k) { set(shades[k], 0, 0, 0, 0); });
        hole.style.display = "none"; block.style.display = "none";
      } else {
        set(shades[0], 0, 0, vw, r.top); set(shades[1], 0, r.bottom, vw, vh - r.bottom);
        set(shades[2], 0, r.top, r.left, r.height); set(shades[3], r.right, r.top, vw - r.right, r.height);
        hole.style.display = ""; set(hole, r.left, r.top, r.width, r.height);
        block.style.display = waiting ? "none" : ""; set(block, r.left, r.top, r.width, r.height);
      }
      hole.classList.toggle("wait", waiting);
      placeBubble(bub, r, step().placement);
    }
    function loop() { layout(); raf = requestAnimationFrame(loop); }
    var onScroll = function () { lastKey = ""; };
    window.addEventListener("scroll", onScroll, true);
    window.addEventListener("resize", onScroll);
    var ro = window.ResizeObserver ? new ResizeObserver(onScroll) : null;
    function render() {
      var s = step(), last = i === steps.length - 1;
      var text = typeof s.text === "function" ? s.text() : s.text;
      bub.innerHTML = head(sp) + (s.title ? "<h4>" + esc(s.title) + "</h4>" : "") + "<p>" + esc(text || "") + "</p>" +
        '<div class="tt-foot"><span class="tt-dots">' + steps.map(function (x, k) { return '<i class="' + (k === i ? "on" : k < i ? "past" : "") + '"></i>'; }).join("") +
        "</span>" + (i > 0 ? '<button type="button" class="tt-b" data-tt="back">Back</button>' : "") +
        (waiting ? '<span class="tt-wait"><i></i>Your turn</span>'
                 : '<button type="button" class="tt-b go" data-tt="next">' + (last ? "Done" : "Next ›") + "</button>") + "</div>";
      lastKey = "";
      var nb = bub.querySelector('[data-tt="next"]');
      if (nb) setTimeout(function () { try { nb.focus({ preventScroll: true }); } catch (e) { /* */ } }, 30);
    }
    async function go(k) {
      if (ended) return;
      clearInterval(poll); poll = null;
      if (k < 0) k = 0;
      if (k >= steps.length) { end("done"); return; }
      i = k;
      var s = step();
      if (s.before) { try { await s.before(); } catch (e) { /* the step is shown anyway */ } }
      if (ended || i !== k) return;
      target = null;
      for (var t = 0; t < 20 && !target; t++) {     // (an element drawn a moment after "before")
        var n = node(s.sel);
        if (visible(n)) target = n; else if (s.sel) await new Promise(function (r) { setTimeout(r, 75); });
        else break;
      }
      if (ended || i !== k) return;
      if (target) {
        var b = target.getBoundingClientRect();
        if (b.top < 0 || b.bottom > window.innerHeight) target.scrollIntoView({ block: b.height > window.innerHeight * 0.8 ? "start" : "center", behavior: "smooth" });
        if (ro) { ro.disconnect(); ro.observe(target); }
      }
      waiting = !!(s.waitFor && !s.waitFor());
      render();
      if (waiting) poll = setInterval(function () { if (s.waitFor()) { clearInterval(poll); poll = null; waiting = false; go(k + 1); } }, 250);
    }
    function end(how) {
      if (ended) return;
      ended = true; clearInterval(poll); cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll, true); window.removeEventListener("resize", onScroll);
      document.removeEventListener("keydown", onKey, true);
      if (ro) ro.disconnect();
      root.remove();
      if (cur && cur.root === root) cur = null;
      if (opts.key && how !== "stopped") store.set(opts.key, how === "done" ? "done" : "declined");
      if (opts.button && how !== "stopped") glow(opts.button, false);
      if (opts.onEnd) { try { opts.onEnd(how); } catch (e) { /* */ } }
      resolve(how);
    }
    function onKey(e) {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); end("skipped"); }
      else if (e.key === "ArrowRight" && !waiting) { e.preventDefault(); go(i + 1); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); go(i - 1); }
    }
    document.addEventListener("keydown", onKey, true);
    bub.addEventListener("click", function (e) {
      e.stopPropagation();          // (a click in the bubble is not a click on the page: menus stay as they are)
      var b = e.target.closest("[data-tt]");
      if (!b) return;
      var a = b.dataset.tt;
      if (a === "skip") end("skipped"); else if (a === "back") go(i - 1); else if (a === "next") go(i + 1);
    });
    [block].concat(shades).forEach(function (n) { n.addEventListener("click", function (e) { e.stopPropagation(); }); });
    cur = { root: root, stop: function () { end("stopped"); } };
    loop();
    go(0);
    return done;
  }

  // Lena offers the tour, once per key; the Tour button glows until it is done or declined
  function offer(key, steps, opts) {
    opts = opts || {};
    var store = opts.store || defaultStore(), state = store.get(key);
    if (state === "done" || state === "declined") { glow(opts.button, false); return state; }
    css(); glow(opts.button, true);
    if (cur) return "offered";               // (a tour already shown: the button glows, nothing more)
    var sp = opts.speaker || LENA, btn = node(opts.button);
    var root = div("tt-root tt-offer"); document.body.appendChild(root);
    var bub = div("tt-bub", root);
    bub.innerHTML = head(sp).replace('data-tt="skip">Skip', 'data-tt="no" aria-label="Not now">✕') +
      "<h4>" + esc(opts.inviteTitle || "Welcome to ESS!") + "</h4><p>" +
      esc(opts.inviteText || "I'm Lena, I run the user office. Shall I show you around? It takes a minute.") + "</p>" +
      '<div class="tt-acts"><button type="button" class="tt-b" data-tt="no">Not now</button>' +
      '<button type="button" class="tt-b go" data-tt="yes">Show me around</button></div>';
    var raf = 0, ended = false;
    function where() {
      var b = btn && visible(btn) ? btn.getBoundingClientRect() : null, vw = window.innerWidth;
      var x = b ? Math.min(Math.max(b.left + b.width / 2 - bub.offsetWidth / 2, 12), vw - bub.offsetWidth - 12) : vw - bub.offsetWidth - 24;
      bub.style.left = x + "px"; bub.style.top = (b ? b.bottom + 12 : 76) + "px";
      raf = requestAnimationFrame(where);
    }
    function close(how) {
      if (ended) return;
      ended = true; cancelAnimationFrame(raf); root.remove();
      if (cur && cur.root === root) cur = null;
      if (how === "no") { store.set(key, "declined"); glow(opts.button, false); }
    }
    bub.addEventListener("click", function (e) {
      e.stopPropagation();
      var b = e.target.closest("[data-tt]");
      if (!b) return;
      if (b.dataset.tt === "yes") { close("yes"); start(steps, Object.assign({}, opts, { key: key })); }
      else close("no");
    });
    cur = { root: root, stop: function () { close("stopped"); } };
    where();
    return "offered";
  }

  window.TwinTour = { start: start, offer: offer, glow: glow, stop: stop, active: function () { return !!cur; }, LENA: LENA };
})();
