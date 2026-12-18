// The browser side of the languages (i18n.py, her request of 2026-12-18). Every text node, button, label, tooltip,
// placeholder and canvas text of the page that is still in English is looked up in the catalog of the language and
// replaced, now and whenever the page changes (MutationObserver): the benches, the ipywidgets, the app. A text with
// no translation stays as it is.
//
// Keys as in i18n.py: the English text stripped, its numbers as ⟦0⟧, ⟦1⟧...; keys with ⟦a⟧, ⟦b⟧... are patterns
// (something filled in by the code). Never touched: what the student types (input, textarea, contenteditable),
// code, formulas (MathJax), and anything inside [data-no-i18n].
//
// Two uses: as the anywidget of a page (export default {render}: model lang, catalog), and in the app and the class
// page as a plain script (window.TwinI18n.start(lang, catalog)).
(function (root) {
  "use strict";
  var NUM = /([-−]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)(?![\d⟧])/g;
  var TOK = /⟦(img\d+|\d+|[a-z])⟧/g;
  var SKIP = { SCRIPT: 1, STYLE: 1, TEXTAREA: 1, INPUT: 1, CODE: 1, PRE: 1, "MJX-CONTAINER": 1, MATH: 1, KBD: 1 };
  var S = { lang: "en", plain: {}, pats: [], first: {}, done: new WeakMap(), obs: null, cache: new Map(), undo: [], names: [] };
  // the instrument scientists renamed by the teacher of a class (classes.py settings "scientist", her request of
  // 2026-12-18): [[from, to], ...], e.g. ["Maja Holm", "Anne Smith"], ["Maja", "Anne"]; applied in every language,
  // English too, after the translation
  function active() { return S.lang !== "en" || S.names.length > 0; }
  function persona(s) {
    for (var i = 0; i < S.names.length; i++) s = s.replace(S.names[i][0], S.names[i][1]);
    return s;
  }
  function tr(text) {
    if (!text) return null;
    var r = S.lang === "en" ? null : tr0(text);
    if (!S.names.length) return r;
    var p = persona(r === null ? text : r);
    return p === text ? null : p;
  }

  function keyOf(s) {
    var nums = [];
    var k = s.replace(NUM, function (m, n, off, all) {
      var b = off > 0 ? all.charAt(off - 1) : "";
      if (/[A-Za-z_\\⟦\d.]/.test(b)) return m;
      nums.push(n);
      return "⟦" + (nums.length - 1) + "⟧";
    });
    return { k: k, nums: nums };
  }
  function fill(tr, nums, wild) {
    return tr.replace(TOK, function (m, k, one, many) {
      if (/^\d+$/.test(k)) return nums[+k] !== undefined ? nums[+k] : m;
      if (one !== undefined) return wild && wild[k] ? many : one;    // ⟦b:singular|plural⟧
      return wild && wild[k] !== undefined ? wild[k] : m;
    });
  }
  function esc(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

  function load(lang, cat) {
    S.lang = lang || "en"; S.plain = {}; S.pats = []; S.cache = new Map();
    Object.keys(cat || {}).forEach(function (k) {
      var v = cat[k];
      if (!v) return;
      if (/⟦[a-z]⟧/.test(k)) {
        var names = [], rx = "";
        k.split(/(⟦[a-z\d]+⟧)/).forEach(function (p) {
          if (!p) return;
          if (/^⟦[a-z]⟧$/.test(p)) { names.push(p.charAt(1)); rx += "(.*?)"; }
          else if (/^⟦\d+⟧$/.test(p)) { names.push("#"); rx += "([-−]?\\d+(?:[.,]\\d+)?(?:[eE][-+]?\\d+)?)"; }
          else rx += esc(p);
        });
        try { S.pats.push({ rx: new RegExp("^" + rx + "$"), names: names, v: v }); } catch (e) { /* skip */ }
      } else S.plain[k] = v;
    });
  }

  function tr0(text) {
    if (S.lang === "en" || !text) return null;
    var s = text.trim();
    if (!s || !/[A-Za-z]{2}/.test(s)) return null;
    if (S.cache.has(s)) { var c = S.cache.get(s); return c === null ? null : wrap(text, c); }
    var o = keyOf(s), out = null;
    if (Object.prototype.hasOwnProperty.call(S.plain, o.k)) out = fill(S.plain[o.k], o.nums);
    else {
      for (var i = 0; i < S.pats.length; i++) {
        var p = S.pats[i], m = p.rx.exec(s);
        if (!m) continue;
        var wild = {}, nums = [];
        p.names.forEach(function (n, j) {
          if (n === "#") nums.push(m[j + 1]);
          else { var x = m[j + 1], y = tr(x); wild[n] = y === null ? x : y.trim(); }
        });
        out = fill(p.v, nums, wild);
        break;
      }
    }
    if (S.cache.size > 20000) S.cache.clear();
    S.cache.set(s, out);
    return out === null ? null : wrap(text, out);
  }
  function wrap(text, out) {
    var lead = text.match(/^\s*/)[0], tail = text.match(/\s*$/)[0];
    return lead + out + tail;
  }

  function skipped(node) {
    for (var e = node.nodeType === 1 ? node : node.parentNode; e && e.nodeType === 1; e = e.parentNode) {
      if (SKIP[e.tagName.toUpperCase()] || e.isContentEditable) return true;
      if (e.hasAttribute && e.hasAttribute("data-no-i18n")) return true;
      if (e.classList && (e.classList.contains("MathJax") || e.classList.contains("cm-editor") ||
                          e.classList.contains("CodeMirror") || e.classList.contains("jp-InputArea"))) return true;
    }
    return false;
  }
  function textNode(n) {
    var v = n.nodeValue;
    if (S.done.get(n) === v) return;
    var r = tr(v);
    if (r !== null && r !== v) { S.done.set(n, r); S.undo.push([n, null, v]); n.nodeValue = r; } else S.done.set(n, v);
  }
  var ATTRS = ["title", "placeholder", "aria-label", "alt", "data-tip"];
  function element(e) {
    for (var i = 0; i < ATTRS.length; i++) {
      var a = e.getAttribute && e.getAttribute(ATTRS[i]);
      if (a) { var r = tr(a); if (r !== null && r !== a) { S.undo.push([e, ATTRS[i], a]); e.setAttribute(ATTRS[i], r); } }
    }
    if (e.tagName === "INPUT" && (e.type === "button" || e.type === "submit") && e.value) {
      var r2 = tr(e.value); if (r2 !== null) e.value = r2;
    }
  }
  function walk(rootNode) {
    if (!rootNode || !active()) return;
    if (rootNode.nodeType === 3) { if (!skipped(rootNode)) textNode(rootNode); return; }
    if (rootNode.nodeType !== 1 && rootNode.nodeType !== 11) return;
    if (rootNode.nodeType === 1) { if (skipped(rootNode)) return; element(rootNode); }
    var w = document.createTreeWalker(rootNode, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        if (n.nodeType === 1) {
          var t = n.tagName.toUpperCase();
          if (SKIP[t] || n.isContentEditable || (n.hasAttribute && n.hasAttribute("data-no-i18n")) ||
              (n.classList && (n.classList.contains("MathJax") || n.classList.contains("jp-InputArea"))))
            return NodeFilter.FILTER_REJECT;
          return NodeFilter.FILTER_ACCEPT;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var n;
    while ((n = w.nextNode())) { if (n.nodeType === 3) textNode(n); else { element(n); if (n.shadowRoot) walk(n.shadowRoot); } }
  }

  var pending = new Set(), timer = 0;
  function flush() {
    timer = 0;
    var list = Array.from(pending); pending.clear();
    list.forEach(function (n) { if (n.isConnected !== false) walk(n); });
  }
  function observe(target) {
    var o = new MutationObserver(function (muts) {
      muts.forEach(function (m) {
        if (m.type === "characterData") pending.add(m.target);
        else if (m.type === "attributes") pending.add(m.target);
        else m.addedNodes.forEach(function (n) { pending.add(n); });
      });
      if (!timer) timer = (root.requestAnimationFrame || setTimeout)(flush);
    });
    o.observe(target, { childList: true, subtree: true, characterData: true, attributes: true,
                        attributeFilter: ATTRS.concat(["value"]) });
    return o;
  }

  function patchCanvas() {
    var C = root.CanvasRenderingContext2D;
    if (!C || C.prototype.__twinI18n) return;
    ["fillText", "strokeText"].forEach(function (f) {
      var orig = C.prototype[f];
      C.prototype[f] = function (text) {
        var a = Array.prototype.slice.call(arguments);
        if (typeof text === "string") { var r = tr(text); if (r !== null) a[0] = r; }
        return orig.apply(this, a);
      };
    });
    C.prototype.__twinI18n = true;
  }

  function stop() {               // back to English (the app: a change of language without reloading)
    if (S.obs) { S.obs.disconnect(); S.obs = null; }
    for (var i = S.undo.length - 1; i >= 0; i--) {
      var u = S.undo[i];
      try { if (u[1]) u[0].setAttribute(u[1], u[2]); else u[0].nodeValue = u[2]; } catch (e) { /* gone */ }
    }
    S.undo = []; S.done = new WeakMap(); load("en", {}); S.names = [];
    root.TwinI18n.lang = "en";
  }

  function start(lang, cat, names) {
    if (active()) stop();
    load(lang, cat);
    S.names = (names || []).filter(function (n) { return n && n[0] && n[1] && n[0] !== n[1]; }).map(function (n) {
      return [new RegExp("\\b" + esc(n[0]) + "\\b", "g"), n[1]];
    });
    S.cache.clear();
    root.TwinI18n.lang = S.lang;
    if (!active()) return;
    try { document.documentElement.lang = S.lang; } catch (e) { /* */ }
    patchCanvas();
    walk(document.body);
    if (!S.obs) S.obs = observe(document.body);
  }

  root.TwinI18n = { start: start, stop: stop, t: function (s) { var r = tr(s); return r === null ? s : r; }, lang: "en",
                    walk: walk, key: function (s) { return keyOf(s.trim()).k; } };
})(typeof window !== "undefined" ? window : this);

// as the anywidget of a page (i18n.py: browser_widget)
function render({ model, el }) {
  el.style.display = "none";
  const go = () => window.TwinI18n.start(model.get("lang"), model.get("catalog"), model.get("names") || []);
  go();
  model.on("change:catalog", go);
}
export default { render };
