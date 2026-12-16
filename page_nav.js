// The bar of a page of several modules (module_page.Experiment, her request of 2026-12-15: "a side bar with the
// introduction then the modules, to move around more easily; changing module keeps the position in the page, for each
// module"). Fixed on the left of the window: the introduction, the modules (number, title, difficulty, minutes,
// progress), the results and Submit. One part of the page is shown at a time: the bar hides the cells of the others
// (the cells of the page, in order: the introduction until the first module, one module per section, then the
// results, from the first text cell after the modules). The place of the window in each part is kept (model "pos",
// saved by Python in the state of the proposal) and found again when the student comes back to it.
// Python opens a module when it is chosen (model "current"); the button at the end of a module ("Next") and the
// links #sec-<module> of the page go through the bar (the event "mp-nav-go").

function cellsOf() {
  const box = document.querySelector("#rendered_cells") || document.querySelector(".jp-Notebook") || document.body;
  return [...box.querySelectorAll(".jp-Cell")].filter((c) => !c.parentElement.closest(".jp-Cell"));
}

// the part of each cell: "intro", a module id, or "end"
function partsOf(cells) {
  const out = [];
  let cur = "intro", seenSec = false;
  for (const c of cells) {
    const h = c.querySelector(".mp-sec-h[id^='sec-']");
    if (h) { cur = h.id.slice(4); seenSec = true; }
    else if (seenSec && c.classList.contains("jp-MarkdownCell")) cur = "end";
    out.push(cur);
  }
  return out;
}

function render({ model, el }) {
  el.style.cssText = "width:0;height:0;overflow:hidden";
  document.getElementById("mp-nav")?.remove();
  document.getElementById("mp-nav-open")?.remove();
  const nav = document.createElement("nav");
  nav.id = "mp-nav";
  document.body.appendChild(nav);
  document.body.classList.add("mp-has-nav");
  // the bar can be hidden (her request of 2026-12-15): « Hide at its top, a tab at the left edge brings it back; the
  // choice is kept in the browser for every page
  const opener = document.createElement("button");
  opener.id = "mp-nav-open";
  opener.type = "button";
  opener.title = "Show the list of the parts of this page";
  opener.innerHTML = "<span>»</span><span class='l'>Parts</span>";
  document.body.appendChild(opener);
  const KEY = "twin-nav-hidden";
  function hide(h) {
    document.body.classList.add("mp-anim");                 // slide (page_nav.css), only after a click
    document.body.classList.toggle("mp-nav-hidden", h);
    try { localStorage.setItem(KEY, h ? "1" : "0"); } catch (e) { /* private mode */ }
  }
  opener.onclick = () => hide(false);
  let hidden = false;
  try { hidden = localStorage.getItem(KEY) === "1"; } catch (e) { /* private mode */ }
  document.body.classList.toggle("mp-nav-hidden", hidden);

  const pos = Object.assign({}, model.get("pos") || {});
  let current = model.get("current") || "intro";
  let restoring = null;                    // the place being found again (the part may still be drawing itself)

  function draw() {
    nav.innerHTML = "";
    const head = document.createElement("div");
    head.className = "mp-nav-top";
    head.innerHTML = `<div class="k">This page<button type="button" class="mp-nav-hide" title="Hide this bar">« Hide</button></div><div class="t"></div>`;
    head.querySelector(".t").textContent = model.get("title") || "";
    head.querySelector(".mp-nav-hide").onclick = () => hide(true);
    nav.appendChild(head);
    for (const it of model.get("items") || []) {
      const b = document.createElement("button");
      b.className = "mp-nav-it" + (it.id === current ? " on" : "") + (it.st ? " " + it.st : "");
      b.title = it.title;
      const num = it.n ? `<span class="n">${it.n}</span>` : `<span class="n ic">${it.id === "intro" ? "i" : "✓"}</span>`;
      const meta = it.n ? `<span class="m">${it.stars || ""}${it.min ? ` · ${it.min} min` : ""}</span><span class="s">${it.st_text || ""}</span>` : "";
      b.innerHTML = `${num}<span class="mp-tx"><span class="ti"></span>${meta}</span>`;
      b.querySelector(".ti").textContent = it.title;
      b.onclick = () => go(it.id);
      nav.appendChild(b);
    }
  }

  function show() {
    const cells = cellsOf(), parts = partsOf(cells);
    cells.forEach((c, i) => { const want = parts[i] === current ? "" : "none"; if (c.style.display !== want) c.style.display = want; });
    opening();
  }

  // her remark of 2026-12-16 (a module chosen in the bar showed its title only): Python unfolds a module, and waits
  // first for what the page is still computing (the module before, a catch-up). Meanwhile the module says so, at
  // once; the note goes when its body is there.
  function opening() {
    const head = document.getElementById("sec-" + current), sec = head && head.closest(".mp-sec");
    document.querySelectorAll(".mp-opening").forEach((n) => { if (n.closest(".mp-sec") !== sec) n.remove(); });
    if (!sec) return;
    const body = sec.children[1], note = sec.querySelector(".mp-opening");
    const waiting = !body || body.style.display === "none" || !body.textContent.trim();
    if (waiting && !note) {
      const n = document.createElement("div");
      n.className = "mp-opening";
      n.innerHTML = "<span class='mp-spin'></span><span><b>Opening this module…</b> The page is still finishing what it was computing (the module you were in, or the data Maja took); this module appears as soon as it is done, in a few seconds.</span>";
      sec.appendChild(n);
      const tick = setInterval(() => { if (!n.isConnected) clearInterval(tick); else opening(); }, 300);   // unfolded: no new cell
    } else if (!waiting && note) note.remove();
  }

  function keep() { pos[current] = Math.round(window.scrollY); }

  function restore() {
    const target = pos[current] || 0;
    const t0 = Date.now();
    clearInterval(restoring);
    window.scrollTo(0, target);
    if (!target) return;
    // the part may grow while its cells draw (a module opened for the first time): try again for a few seconds
    restoring = setInterval(() => {
      if (Math.abs(window.scrollY - target) < 4 || Date.now() - t0 > 8000) { clearInterval(restoring); restoring = null; return; }
      window.scrollTo(0, target);
    }, 200);
  }
  const stopRestoring = () => { if (restoring) { clearInterval(restoring); restoring = null; } };
  window.addEventListener("wheel", stopRestoring, { passive: true });
  window.addEventListener("touchstart", stopRestoring, { passive: true });
  window.addEventListener("keydown", stopRestoring);

  function go(id) {
    if (id === current) { window.scrollTo({ top: 0, behavior: "smooth" }); return; }
    keep();
    current = id;
    show();
    draw();
    restore();
    model.set("current", id);
    model.set("pos", Object.assign({}, pos));
    model.save_changes();
  }

  // the place in the part, saved a moment after the student stops scrolling
  let tm = null;
  window.addEventListener("scroll", () => {
    if (restoring) return;
    clearTimeout(tm);
    tm = setTimeout(() => { keep(); model.set("pos", Object.assign({}, pos)); model.save_changes(); }, 700);
  }, { passive: true });

  // the links of the page to a module (#sec-<id>) and the button Next at the end of a module
  document.addEventListener("click", (e) => {
    const a = e.target.closest && e.target.closest("a[href^='#sec-']");
    if (!a) return;
    e.preventDefault();
    go(a.getAttribute("href").slice(5));
  }, true);
  window.addEventListener("mp-nav-go", (e) => go(e.detail));

  // the cells arrive one by one while the page runs: each new one is shown or hidden at once
  const box = document.querySelector("#rendered_cells") || document.querySelector(".jp-Notebook") || document.body;
  let queued = false;
  new MutationObserver(() => { if (queued) return; queued = true; requestAnimationFrame(() => { queued = false; show(); }); })
    .observe(box, { childList: true, subtree: true });

  model.on("change:items", draw);
  model.on("change:current", () => { const id = model.get("current"); if (id !== current) go(id); });
  draw();
  show();
  requestAnimationFrame(restore);
}
export default { render };
