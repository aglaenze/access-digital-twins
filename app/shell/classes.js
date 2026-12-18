// The Classes tab of the teacher view (split from app.js on 2026-11-26): prepare a class, open it, follow it live,
// download its results. Uses the globals of app.js ($, T, toast, Source, activate…), loaded before this file.
// ------------------------------------------------------------------ the teacher's classes (classes.py, /twin/classes)
// Prepare a class (its pages, anonymous or named, the power of the source), open it (web_class.py on this computer:
// the students get one link, also as a QR code), follow it live (where each student is, read every 5 s).
window.Classes = (() => {
  let data = { classes: [], offer: [], open: null }, selected = null, timer = null, liveRows = [];
  let rules = { stuck_tries: 3, stuck_min: 8, idle_min: 10 };     // classes.py STUCK_TRIES, STUCK_MIN, IDLE_MIN
  // the explanations of the "?" of the Live card (what the columns mean, when a student is stuck or gave up): shown by
  // default; the "?" folds them (kept folded while the app runs)
  let liveHelpOpen = true;
  const esc = (x) => String(x == null ? "" : x).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const ago = (iso) => {
    if (!iso) return "";
    const m = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
    return m < 1 ? "now" : m < 60 ? `${m} min ago` : `${Math.floor(m / 60)} h ${m % 60} min ago`;
  };
  async function api(method, path, body) {
    const r = await T.api(method, path, body);
    if (r && r.error) { const e = new Error(r.error); e.data = r; throw e; }
    return r;
  }
  // Open a class: its server runs in a container (classes.open_class, class_container.py). No container engine on this
  // computer: the class is not opened; its card says why, how to install Podman, and offers to open it without the
  // container (less safe), on an explicit confirmation (needsContainer)
  let needsContainer = null;               // {code, message, url}
  async function openClass(code, tunnel, container) {
    try {
      data.open = await api("POST", "/twin/classes/open", { code, tunnel, ...(container === false ? { container: false } : {}) });
      needsContainer = null;
      return true;
    } catch (err) {
      if (err.data && err.data.needs_container) {
        needsContainer = { code, message: err.data.error, url: err.data.url, tunnel };
        selected = code; renderList(); renderDetail();
        return false;
      }
      throw err;
    }
  }
  async function load() {
    Source.load();
    try { data = await api("GET", "/twin/classes"); } catch (err) { toast("Classes: " + (err.message || err)); return; }
    if (!selected && data.classes.length) selected = (data.open && data.open.code) || data.classes[0].code;
    renderList(); renderDetail(); poll();
  }
  function renderList() {
    const box = $("#cls-list"); box.innerHTML = "";
    if (!data.classes.length) box.innerHTML = '<p class="hint">No class yet.</p>';
    for (const c of data.classes) {
      const b = document.createElement("button");
      b.className = "cls-item" + (c.code === selected ? " on" : "");
      const isOpen = data.open && data.open.code === c.code;
      b.innerHTML = `<b>${isOpen ? '<i class="live-dot"></i>' : ""}${esc(c.title)}</b>` +
        `<span>${esc(c.created.slice(0, 10))} · ${c.pages.length} page(s) · ${c.identity === "named" ? "named" : "anonymous"}${isOpen ? " · open" : ""}</span>`;
      b.onclick = () => { selected = c.code; liveRows = []; for (const k in liveFilter) delete liveFilter[k]; liveSort = null; renderList(); renderDetail(); poll(); };
      box.appendChild(b);
    }
  }
  function qr(link) {
    try { const q = qrcode(0, "M"); q.addData(link); q.make(); return q.createDataURL(6, 2); } catch (err) { return ""; }
  }
  function renderDetail() {
    const box = $("#cls-detail");
    const c = data.classes.find((x) => x.code === selected);
    if (!c) { box.innerHTML = '<p class="hint">Choose a class, or make a new one.</p>'; return; }
    const byId = Object.fromEntries(data.offer.map((p) => [p.id, p]));
    const open = data.open && data.open.code === c.code ? data.open : null;
    const power = c.settings && c.settings.power_mw ? `${c.settings.power_mw} MW` : "not fixed (older class)";
    let openHtml;
    if (!open && needsContainer && needsContainer.code === c.code) {
      openHtml = `<p><b>The class was not opened.</b> ${esc(needsContainer.message)}</p>
        <div class="cls-acts"><button class="primary" id="cls-podman">Get Podman Desktop</button>
          <button class="btn" id="cls-open">Try again</button>
          <label><input type="checkbox" id="cls-tunnel" ${needsContainer.tunnel === false ? "" : "checked"}> through the tunnel (students outside this network)</label></div>
        <div class="cls-acts"><button class="btn danger" id="cls-open-unsafe">Open without the container (less safe)</button>
          <span class="hint">The pages of the students then run with the Python of this computer, which can read your files: a student who finds a flaw of the server could reach them. Only with students you trust.</span></div>`;
    } else if (!open) {
      openHtml = `<div class="cls-acts"><button class="primary" id="cls-open">Open the class</button>
        <label><input type="checkbox" id="cls-tunnel" checked> through the tunnel (students outside this network)</label></div>
        <p class="hint">Opening starts the pages on this computer: the link works after a few seconds (up to half a minute through the tunnel); the beams are prepared meanwhile.
        ${data.open ? `It closes the class open now (<b>${esc(data.open.title)}</b>).` : ""}</p>`;
    } else if (!open.link) {
      openHtml = `<p>Starting… the link appears here in a few seconds.</p><div class="cls-acts"><button class="btn" id="cls-close">Close the class</button></div>`;
    } else {
      openHtml = `<div class="cls-open"><div class="qr"><img alt="QR code of the link" src="${qr(open.link)}"></div>
        <div style="flex:1;min-width:260px;display:flex;flex-direction:column;gap:10px">
          <b>Link for the students</b><div class="cls-link">${esc(open.link)}</div>
          <div class="cls-acts"><button class="btn" id="cls-copy">Copy the link</button>
            <button class="btn" id="cls-try">Open it here (as a student)</button>
            <button class="btn danger" id="cls-close">Close the class</button></div>
          <p class="hint">Open since ${esc(open.started.slice(11, 16))}. ${open.tunnel ? "The tunnel's address changes at each opening." : "Local only: this computer and its network."}
          ${open.isolated ? "Its server runs in a container: it sees none of your files." : "<b>Not in a container</b>: the server of the class runs with the Python and the files of this computer."}
          Keep this computer on and awake.</p></div></div>`;
    }
    box.innerHTML = `<h1>${esc(c.title)}</h1>
      <div class="cls-meta"><span class="chip ${c.identity === "named" ? "named" : ""}">${c.identity === "named" ? "Named students" : "Anonymous students"}</span>
        <span class="chip">Power of the source: ${esc(power)}</span><span class="chip">Language: ${esc(({ en: "English", fr: "Français", da: "Dansk", it: "Italiano" })[(c.settings || {}).language] || "each student chooses")}</span><span class="chip">Code ${esc(c.code)}</span></div>
      <div class="cls-card"><h3>${open ? "Open now" : "Closed"}</h3>${openHtml}</div>
      <div class="cls-card"><h3>Pages of the class</h3><ol>${c.pages.map((id) => {
        const p = byId[id];
        return p ? `<li>${esc(p.title)} <span>· ${esc(p.level_name)} · ${esc(p.instrument.toUpperCase())}</span></li>`
                 : `<li>${esc(id)} <span>(no longer offered)</span></li>`;
      }).join("")}</ol>${Object.entries(c.experiments || {}).map(([id, e]) => `<p class="hint">Modules of <b>${esc((experimentOf(id) || {}).title || id)}</b>: ${esc(optionsText(e.options || {}, experimentOf(id)))}</p>`).join("")}</div>
      <div class="cls-card"><h3>Questions and comments <span class="hint">anonymous: you never see who asks</span></h3>
        <div id="cls-asks"><p class="hint">Reading…</p></div></div>
      <div class="cls-card"><h3>Live <button type="button" class="cls-help-btn" id="cls-live-help" title="What the columns mean" aria-expanded="${liveHelpOpen}">?</button></h3>
        <div id="cls-live-helpbox" class="cls-help${liveHelpOpen ? "" : " hidden"}">${liveHelp()}</div><div id="cls-live"><p class="hint">Reading…</p></div></div>
      <div class="cls-acts"><button class="btn" id="cls-edit">${c.n_students ? "Add pages" : "Edit this class"}</button>
        <span class="hint">${c.n_students ? `${c.n_students} student(s) already worked in it: you can add pages, not change the rest.`
                                          : "No student has opened it yet: everything can be changed."}</span></div>
      <div class="cls-acts"><button class="btn" id="cls-xlsx">Download the results (Excel)</button>
        <span class="hint">One file: what each student submitted (answers, tries, time, comment) and where each one is.</span></div>
      <div class="cls-acts"><button class="btn danger" id="cls-delete">Delete this class</button>
        <span class="hint">Deleting removes the class only: the work of its students stays on this computer (${esc(data.where || "the folder of the twin")}), but the class can no longer be followed here.</span></div>`;
    const on = (id, f) => { const e = document.getElementById(id); if (e) e.onclick = f; };
    on("cls-open", async () => {
      try { if (!(await openClass(c.code, $("#cls-tunnel").checked))) return; }
      catch (err) { toast("The class did not open: " + (err.message || err)); return; }
      renderList(); renderDetail(); poll();
    });
    on("cls-podman", () => T.openExternal((needsContainer && needsContainer.url) || "https://podman-desktop.io"));
    on("cls-open-unsafe", async () => {
      if (!confirm("Open the class WITHOUT the container?\n\nThe server of the class will run with the Python of this computer and can read your files. A student who finds a flaw of the server could reach them. Do this only with students you trust.")) return;
      try { await openClass(c.code, $("#cls-tunnel").checked, false); }
      catch (err) { toast("The class did not open: " + (err.message || err)); return; }
      renderList(); renderDetail(); poll();
    });
    on("cls-close", async () => {
      if (!confirm("Close the class? The students can no longer open its pages (their work is kept).")) return;
      await api("POST", "/twin/classes/close", {}); data.open = null; renderList(); renderDetail();
    });
    on("cls-copy", () => { navigator.clipboard.writeText(open.link); toast("Link copied."); });
    on("cls-try", () => T.openExternal(open.link));
    on("cls-edit", () => form(c));
    on("cls-live-help", (ev) => {
      const h = $("#cls-live-helpbox"); h.innerHTML = liveHelp(); h.classList.toggle("hidden");
      liveHelpOpen = !h.classList.contains("hidden");
      ev.currentTarget.setAttribute("aria-expanded", String(liveHelpOpen));
    });
    const xlsx = async () => {
      try { const r = await T.classResults(c.code, c.title); if (r && r.file) { toast(`Saved: ${r.file}`, 9000); return true; } return false; }
      catch (err) { toast("The results could not be written: " + (err.message || err), 9000); return false; }
    };
    on("cls-xlsx", xlsx);
    on("cls-delete", async () => {
      // first the results, as an Excel file (her remark of 2026-11-26)
      if (c.n_students && confirm(`Download the results of "${c.title}" (Excel) before deleting it?

OK: choose where to save them. Cancel: delete without downloading.`)) {
        if (!(await xlsx())) return;
      }
      if (!confirm(`Delete the class "${c.title}"? The work of its students stays on this computer.`)) return;
      try { await api("DELETE", "/twin/classes?code=" + c.code); } catch (err) { toast(err.message || err); return; }
      selected = null; load();
    });
    renderLive();
  }
  // the live table: one row per student and page; every column can be filtered (a text, or a choice for the page and
  // the state), sorted by a click on its title; the filters stay while the table is read again every 5 s
  const LIVE_COLS = [
    ["student", "Student", (r) => r.name || "anonymous " + r.student.slice(5, 9)],
    ["page", "Page", (r) => r.title],
    ["answered", "Answered", (r) => r.answered],
    ["at", "At", (r) => r.last_question || "–"],
    ["right", "Right", (r) => r.right],
    ["first", "1st try", (r) => r.first_try],
    ["stuck", "Stuck on", (r) => r.stuck.join(", ")],
    ["gave", "Gave up", (r) => (r.gave_up || []).join(", ")],
    ["meas", "Measurements", (r) => r.measurements],
    ["last", "Last activity", (r) => r.idle_min == null ? 1e9 : r.idle_min],
    ["state", "State", (r) => r.state || (r.submitted ? "submitted" : r.idle_min != null && r.idle_min > rules.idle_min ? "idle" : r.stuck.length ? "stuck" : "working")],
  ];
  const liveFilter = {}; let liveSort = null;
  // the "?" of the Live card: what each column says, and when a student counts as stuck, gave up, idle
  function liveHelp() {
    return `<p>One row per student and page of the class, read every 5 s from what the pages write as the students work.</p>
      <dl>
        <dt>Answered</dt><dd>questions of the page tried at least once, out of all its questions.</dd>
        <dt>At</dt><dd>the last question the student touched.</dd>
        <dt>Right · 1st try</dt><dd>questions answered right (in the end), and right at the first try.</dd>
        <dt>Stuck on</dt><dd>questions not right yet, answer not shown, with <b>${rules.stuck_tries} wrong tries or more</b>,
          or the last question touched for <b>more than ${rules.stuck_min} min</b> (since its first try) while the student
          is still active. Go and see them. A student who stopped in the middle of a question is <b>idle</b>: the question
          is in the column <i>At</i> (and here too after ${rules.stuck_tries} wrong tries).</dd>
        <dt>Gave up</dt><dd>questions whose answer the student showed (<i>Show the answer</i>) without having found it.
          Not stuck any more, but worth a word later.</dd>
        <dt>Measurements</dt><dd>counts, images, scans… taken on the instruments.</dd>
        <dt>Last activity</dt><dd>the last answer, measurement or page opened.</dd>
        <dt>Call for help</dt><dd>(named classes only) the student clicked "Call for help" at the bottom right of their page: shown on top, with a sound and a
          note on the tab Classes; <i>Seen</i> clears it (or the student cancels it).</dd>
        <dt>(start page)</dt><dd>the student is on the start page of the class, no page opened yet (a named class: as soon
          as the name is typed).</dd>
        <dt>State</dt><dd><b>needs help</b> (the hand), else <b>submitted</b> (the page is handed in), else <b>idle</b> (nothing
          for more than ${rules.idle_min} min: no answer, measurement or page opened), else <b>stuck</b> (above), else
          <b>gave up</b> (on some question), else <b>working</b>.</dd>
      </dl>`;
  }
  function renderLive() {
    const box = document.getElementById("cls-live");
    if (!box) return;
    const rows = liveRows;
    if (!rows.length) { box.innerHTML = '<p class="hint">No student yet. Their progress appears here as they work (every 5 s).</p>'; return; }
    const students = new Set(rows.map((r) => r.student));
    const active = new Set(rows.filter((r) => r.idle_min != null && r.idle_min < 5).map((r) => r.student));
    const done = rows.filter((r) => r.submitted).length;
    // the question most students are stuck on, and the one most gave up on (a question: its number and its page)
    const most = (key) => {
      const n = {}, several = new Set(rows.map((r) => r.title)).size > 1;
      for (const r of rows) for (const q of r[key] || []) { const k = several ? `${q} · ${r.title}` : q; n[k] = (n[k] || 0) + 1; }
      return Object.entries(n).sort((a, b) => b[1] - a[1])[0];
    };
    const worst = most("stuck"), gave = most("gave_up");
    if (!box.querySelector("table.live")) {
      const choice = (k) => k === "page" || k === "state";
      box.innerHTML = `<div class="help-calls"></div><div class="cls-summary"></div><div class="live-wrap"><table class="live"><thead><tr>${LIVE_COLS.map(([k, l]) =>
          `<th data-sort="${k}" title="Sort by this column">${l}</th>`).join("")}</tr>
        <tr class="filters">${LIVE_COLS.map(([k]) => `<th>${choice(k) ? `<select data-f="${k}"><option value="">all</option></select>`
          : `<input data-f="${k}" placeholder="filter" spellcheck="false">`}</th>`).join("")}</tr></thead><tbody></tbody></table></div>
        <p class="hint live-n"></p>`;
      box.querySelectorAll("[data-f]").forEach((e) => { e.value = liveFilter[e.dataset.f] || ""; e.oninput = () => { liveFilter[e.dataset.f] = e.value; renderLive(); }; });
      box.querySelectorAll("[data-sort]").forEach((th) => th.onclick = () => {
        liveSort = liveSort && liveSort.k === th.dataset.sort ? { k: th.dataset.sort, dir: -liveSort.dir } : { k: th.dataset.sort, dir: 1 }; renderLive(); });
    }
    // "Call for help" (the hand of the class page): one line per student who calls, the oldest first; "Seen" clears it
    const calls = [...new Map(rows.filter((r) => r.help).map((r) => [r.student, r])).values()]
      .sort((a, b) => String(a.help.since).localeCompare(String(b.help.since)));
    box.querySelector(".help-calls").innerHTML = calls.map((r) => `<div class="help-call"><span class="hc-hand" aria-hidden="true">✋</span>
        <b>${esc(r.name || "anonymous " + r.student.slice(5, 9))}</b> needs help${r.help.title ? ` · on <i>${esc(r.help.title)}</i>` : ""}
        <span class="hc-ago">${esc(ago(r.help.since))}</span>${r.stuck.length ? `<span class="hc-q">stuck on ${esc(r.stuck.join(", "))}</span>` : ""}
        <button class="btn" data-seen="${esc(r.student)}" title="You have gone to see them: the call is cleared (their hand goes off within half a minute)">Seen ✓</button></div>`).join("");
    box.querySelectorAll("[data-seen]").forEach((b) => b.onclick = async () => {
      b.disabled = true;
      try { await api("POST", "/twin/classes/help", { code: selected, student: b.dataset.seen }); } catch (err) { toast(err.message || String(err)); }
      poll();
    });
    box.querySelector(".cls-summary").innerHTML = `
        <div><b>${students.size}</b><span>students</span></div>
        <div><b>${active.size}</b><span>active (last 5 min)</span></div>
        <div><b>${done}</b><span>submitted</span></div>
        <div><b>${worst ? esc(worst[0]) : "–"}</b><span>${worst ? `${worst[1]} stuck on it now` : "nobody stuck"}</span></div>
        <div><b>${gave ? esc(gave[0]) : "–"}</b><span>${gave ? `${gave[1]} gave up on it` : "nobody gave up"}</span></div>`;
    // the choices of the page and state filters: the values present now
    for (const k of ["page", "state"]) {
      const sel = box.querySelector(`select[data-f="${k}"]`), f = LIVE_COLS.find((c) => c[0] === k)[2];
      const vals = k === "state" ? ["needs help", "start page", "working", "idle", "stuck", "gave up", "submitted"] : [...new Set(rows.map(f))].sort();
      const want = ["", ...vals].join("|");
      if (sel.dataset.vals !== want) {
        sel.dataset.vals = want;
        sel.innerHTML = `<option value="">all</option>${vals.map((v) => `<option value="${esc(v)}">${esc(v)}</option>`).join("")}`;
        sel.value = vals.includes(liveFilter[k]) ? liveFilter[k] : "";
      }
    }
    let shown = rows.filter((r) => LIVE_COLS.every(([k, , f]) => {
      const q = (liveFilter[k] || "").trim().toLowerCase();
      if (!q) return true;
      const v = String(f(r)).toLowerCase();
      if (k === "page" || k === "state") return v === q;
      const m = /^([<>]=?)\s*(-?[\d.]+)$/.exec(q);          // numbers: "<3", ">=5"
      if (m && typeof f(r) === "number") { const x = f(r), y = +m[2]; return { "<": x < y, "<=": x <= y, ">": x > y, ">=": x >= y }[m[1]]; }
      return v.includes(q);
    }));
    if (liveSort) {
      const f = LIVE_COLS.find((c) => c[0] === liveSort.k)[2];
      shown = shown.slice().sort((a, b) => { const x = f(a), y = f(b); return liveSort.dir * (typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y))); });
    }
    box.querySelectorAll("[data-sort]").forEach((th) => th.classList.toggle("sorted", !!liveSort && th.dataset.sort === liveSort.k));
    box.querySelector("tbody").innerHTML = shown.map((r) => {
      const pct = r.questions ? Math.round(100 * r.answered / r.questions) : 0;
      const cls = (r.idle_min != null && r.idle_min > rules.idle_min ? "idle " : "") + (r.stuck.length ? "stuck " : "") + (r.help ? "help" : "");
      return `<tr class="${cls}"><td>${esc(r.name || "anonymous " + r.student.slice(5, 9))}</td><td>${esc(r.title)}</td>
        <td><span class="meter"><i style="width:${pct}%"></i></span>${r.answered}/${r.questions || "?"}</td>
        <td>${esc(r.last_question || "–")}</td><td>${r.right}</td>
        <td>${r.first_try}</td><td class="tag-stuck">${esc(r.stuck.join(", "))}</td><td class="tag-gave">${esc((r.gave_up || []).join(", "))}</td><td>${r.measurements}</td>
        <td>${esc(ago(r.last_activity))}</td><td>${r.submitted ? '<span class="tag-ok">✓ submitted</span>' : `<span class="state-${esc((r.state || "").replace(" ", "-"))}">${esc(LIVE_COLS.at(-1)[2](r))}</span>`}</td></tr>`;
    }).join("") || `<tr><td colspan="${LIVE_COLS.length}" class="hint">No row matches the filters.</td></tr>`;
    box.querySelector(".live-n").textContent = shown.length < rows.length ? `${shown.length} of ${rows.length} rows shown (filters). Numbers: type <3 or >=5.` : "Filters: a text, or <3 / >=5 for numbers. Click a column title to sort.";
  }
  const heard = new Set();
  function chime() {
    try {
      const a = new (window.AudioContext || window.webkitAudioContext)(), o = a.createOscillator(), g = a.createGain();
      o.connect(g); g.connect(a.destination); o.type = "sine";
      o.frequency.setValueAtTime(880, a.currentTime); o.frequency.setValueAtTime(1320, a.currentTime + 0.15);
      g.gain.setValueAtTime(0.0001, a.currentTime); g.gain.exponentialRampToValueAtTime(0.25, a.currentTime + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, a.currentTime + 0.5);
      o.start(); o.stop(a.currentTime + 0.55);
    } catch (err) { /* no sound */ }
  }
  // "Ask your teacher" (the bubble of the class page, class_ping.py, her request of 2026-12-18): the questions and the
  // comments of the students, ANONYMOUS (no name, even in a named class), the newest first; an answer box under each.
  // Drawn again only when the list changes, so that an answer being typed is not lost.
  let liveMsgs = [], asksSig = "";
  const asksDraft = {};
  function renderAsks(force) {
    const box = document.getElementById("cls-asks");
    if (!box) return;
    const sig = liveMsgs.map((m) => `${m.student}|${m.id}|${m.answered || ""}`).join(",");
    if (!force && sig === asksSig && box.dataset.drawn) return;
    asksSig = sig; box.dataset.drawn = "1";
    box.querySelectorAll("textarea[data-k]").forEach((t) => { asksDraft[t.dataset.k] = t.value; });
    if (!liveMsgs.length) {
      box.innerHTML = '<p class="hint">No question yet. The students ask with the button "Ask your teacher" at the bottom right of their pages; they are told there are no silly questions, and that they may ask as many as they like.</p>';
      return;
    }
    const open = liveMsgs.filter((m) => !m.answer).length;
    box.innerHTML = `<p class="hint">${liveMsgs.length} message(s), ${open} waiting for an answer. Your answer goes back to the student who asked, on their page.</p>` +
      liveMsgs.map((m) => {
        const k = `${m.student}|${m.id}`;
        return `<div class="ask-item${m.answer ? " done" : ""}"><div class="ai-head"><span class="ai-kind">${m.kind === "comment" ? "Not clear" : "Question"}</span>
          ${m.title ? `<span class="ai-page">${esc(m.title)}</span>` : ""}<span class="hc-ago">${esc(ago(m.at))}</span></div>
          ${m.quote ? `<blockquote>${esc(m.quote)}</blockquote>` : ""}<p class="ai-text">${esc(m.text)}</p>
          ${m.answer ? `<p class="ai-ans"><b>Your answer</b> ${esc(m.answer)}</p>` : ""}
          <div class="ai-form"><textarea data-k="${esc(k)}" rows="2" placeholder="${m.answer ? "Answer again (replaces your answer)" : "Your answer"}">${esc(asksDraft[k] || "")}</textarea>
          <button class="btn" data-ans="${esc(k)}">Send</button></div></div>`;
      }).join("");
    box.querySelectorAll("[data-ans]").forEach((b) => b.onclick = async () => {
      const k = b.dataset.ans, t = box.querySelector(`textarea[data-k="${k}"]`), [student, id] = k.split("|");
      if (!t.value.trim()) { t.focus(); return; }
      b.disabled = true;
      try {
        await api("POST", "/twin/classes/answer", { code: selected, student, id: Number(id), text: t.value });
        delete asksDraft[k]; t.value = "";
      } catch (err) { toast(err.message || String(err)); }
      b.disabled = false;
      poll();
    });
  }
  const heardAsk = new Set();
  let asksPrimed = false;          // (the messages already there when the app starts: no chime for them)
  function notifyAsks(msgs, first) {
    for (const m of msgs) {
      const k = `${m.student}|${m.id}`;
      if (heardAsk.has(k)) continue;
      heardAsk.add(k);
      if (!first && !m.answer) { chime(); toast(`💬 A new ${m.kind === "comment" ? "comment" : "question"} from a student${m.title ? " (" + m.title + ")" : ""}: see the tab Classes.`, 12000); }
    }
  }
  function notifyHelp(rows) {
    const now = rows.filter((r) => r.help);
    const tab = $("#tab-classes");
    if (tab) tab.classList.toggle("calling", now.length > 0);
    for (const r of now) {
      const k = r.student + "|" + r.help.since;
      if (heard.has(k)) continue;
      heard.add(k);
      chime();
      toast(`✋ ${r.name || "anonymous " + r.student.slice(5, 9)} needs help${r.help.title ? " (" + r.help.title + ")" : ""}: see the tab Classes, Live.`, 12000);
    }
  }
  setInterval(async () => {
    if (!(user && user.teacher)) return;
    try {
      const st = await api("GET", "/twin/classes");
      const code = st.open && st.open.code;
      if (!code) { const tab = $("#tab-classes"); if (tab) tab.classList.remove("calling"); return; }
      if (code === selected && timer) return;            // (the Live view polls it already)
      const r = await api("GET", "/twin/classes/live?code=" + code);
      notifyHelp(r.rows || []);
      notifyAsks(r.messages || [], !heardAsk.size && !asksPrimed); asksPrimed = true;
    } catch (err) { /* next time */ }
  }, 5000);          // the open class is watched every 5 s on every tab, as the Live view (her request, 2026-11-30)
  async function poll() {
    if (!selected) return;
    try {
      const r = await api("GET", "/twin/classes/live?code=" + selected);
      liveRows = r.rows || [];
      liveMsgs = r.messages || [];
      if (data.open && data.open.code === selected) { notifyHelp(liveRows); notifyAsks(liveMsgs, !asksPrimed); asksPrimed = true; }
      if (r.rules) rules = r.rules;
      const was = data.open && data.open.link;
      data.open = r.open;
      if ((data.open && data.open.link) !== was) { renderList(); renderDetail(); renderAsks(true); } else { renderLive(); renderAsks(); }
    } catch (err) { /* the next poll tries again */ }
  }
  // ---------------------------------------------------------------- "Prepare a class": a guide in five steps
  // 1 audience and time, 2 the requests (a table per instrument: requests as rows, levels as columns, a checkbox per
  // page with its format and duration), 3 settings, 4 try it as a student (a preview on port 7872, classes.preview),
  // 5 create and open. A class being changed (c) opens on its requests; once students worked in it, only pages can be
  // added (classes.update): the pages given stay ticked and locked, steps 1 and 3 are read only.
  let editing = null, step = 1, tryTimer = null, ticked = new Set();     // ticked: the pages ticked now
  const fmtMin = (m) => !m ? "–" : m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? " " + String(m % 60).padStart(2, "0") : ""}`;
  const offerIndex = () => Object.fromEntries(data.offer.map((p, k) => [p.id, k]));
  function cellsHtml(cells, locked) {
    cells = cells || [];
    if (!cells.length) return '<span class="nc-none">–</span>';
    return cells.map((x) => {
      const has = ticked.has(x.id);
      const sub = [x.label, x.duration].filter(Boolean).map(esc).join(" · ");
      if (!x.offered) return `<div class="nc-cell off" title="${esc(x.why || "not in a class yet")}">
          <input type="checkbox" disabled><span>${x.variant ? `<b>${esc(x.variant)}</b>` : ""}<small>${sub}</small><em>not in a class yet</em></span></div>`;
      return `<label class="nc-cell" title="${esc(x.what || "")}"><input type="checkbox" value="${esc(x.id)}" data-min="${x.minutes || 0}"
          ${has ? " checked" : ""}${has && locked && editing.pages.includes(x.id) ? " disabled" : ""}><span>${x.variant ? `<b>${esc(x.variant)}</b>` : ""}<small>${sub}</small></span></label>`;
    }).join("");
  }
  // a request given in modules (classes.grid: row.experiment, modules.py): a row under it, folded, with a checkbox per
  // module (any subset) and the ready-made selections (presets of experiment.yml)
  const unfolded = new Set();
  function modulesRow(r, ncols, locked, head) {
    const X = r.experiment;
    const n = X.modules.filter((m) => ticked.has(m.id)).length, all = X.modules.reduce((a, m) => a + minOf(m, X), 0);
    const open = n > 0 || unfolded.has(X.id);
    const mods = X.modules.map((m) => {
      const has = ticked.has(m.id), fixed = has && locked && editing.pages.includes(m.id);
      return `<label class="nc-cell nc-mod" title="${esc(m.goal)}"><input type="checkbox" value="${esc(m.id)}" data-min="${minOf(m, X)}"${has ? " checked" : ""}${fixed ? " disabled" : ""}>
        <span><b>M${m.number} · ${esc(m.title)}</b><small>${esc(m.level_name)} · ${minOf(m, X)} min${m.needs.length ? " · its data measured for the students if missing" : ""}</small></span></label>`;
    }).join("");
    const presets = X.presets.map((p) => `<button type="button" class="btn nc-preset" data-exp="${esc(X.id)}" data-ids="${esc(p.ids.join(","))}" title="${esc(p.ids.length + " modules")}">${esc(p.label)}</button>`).join("");
    return `<tr class="nc-mods${head && !r.modules_only ? " nc-intro" : ""}"><th>${head || '<span class="new-tag">New: modules</span>'}<small>${X.modules.length} modules, ${fmtMin(all)} in all: any of them${head ? "" : ", a page each"}</small></th>
      <td colspan="${ncols}"><details data-exp="${esc(X.id)}"${open ? " open" : ""}><summary>${n ? `<b>${n} module(s) ticked</b> · ${fmtMin(X.modules.filter((m) => ticked.has(m.id)).reduce((a, m) => a + minOf(m, X), 0))}` : "Open the modules"}
        <span class="hint">· a <b>So far</b> box on each page recalls the earlier modules; their data are measured for the students if missing</span></summary>
        <div class="nc-presets"><span>Ready-made:</span>${presets}${locked ? "" : `<button type="button" class="btn nc-preset" data-exp="${esc(X.id)}" data-ids="">None</button>`}</div>
        <label class="nc-all"><input type="checkbox" data-allexp="${esc(X.id)}"${n === X.modules.length ? " checked" : ""}> All modules</label>
        <div class="nc-modlist">${mods}</div></details></td></tr>`;
  }
  function renderGrid(locked) {
    const box = $("#nc-pages"), aud = (document.querySelector('input[name="nc-aud"]:checked') || {}).value;
    box.innerHTML = (data.grid || []).map((g) => {
      const cols = g.columns;
      // the introduction in modules (classes.grid: intro_experiment) is THE introduction row (its one-page version was
      // deleted on 2026-12-04)
      const intro = g.intro_experiment ? modulesRow({ experiment: g.intro_experiment }, cols.length, locked, "Introduction")
        : g.intros.length ? `<tr class="nc-intro"><th>Introduction<small>before the requests</small></th>
          <td colspan="${cols.length}">${g.intros.map((x) => cellsHtml([Object.assign({}, x, { variant: x.title })], locked)).join("")}</td></tr>` : "";
      // a request in modules only (classes.grid: modules_only): its modules row alone, under its title
      const rows = g.rows.map((r) => r.modules_only && r.experiment && !Object.values(r.cells).flat().length
        ? modulesRow(r, cols.length, locked, `${esc(r.title)}<small>${esc(r.client || "")}</small>`) : `<tr${r.free ? ' class="nc-free"' : ""}><th>${esc(r.title)}<small>${esc(r.client || "")}</small></th>
          ${cols.map((c) => `<td class="${c.key === aud ? "nc-sugg" : ""}">${cellsHtml(r.cells[c.key], locked)}</td>`).join("")}</tr>` +
          (r.experiment ? modulesRow(r, cols.length, locked) : "")).join("");
      return `<h4>${esc(g.instrument === "loki" ? "LoKI" : g.instrument.toUpperCase())}</h4>
        <div class="nc-scroll"><table class="nc-grid"><thead><tr><th>Request</th>${cols.map((c) =>
          `<th class="${c.key === aud ? "nc-sugg" : ""}" title="${esc(c.help)}">${esc(c.name)}${c.key === aud ? "<small>suggested for your audience</small>" : ""}</th>`).join("")}</tr></thead>
        <tbody>${intro}${rows}</tbody></table></div>`;
    }).join("") || '<p class="hint">No page can be given yet.</p>';
    box.querySelectorAll("input[type=checkbox]").forEach((i) => i.onchange = () => {
      if (i.dataset.allexp) {                       // All modules: tick or untick every module (her request of 2026-12-08)
        const X = experimentOf(i.dataset.allexp);
        for (const m of X.modules) if (!(locked && editing.pages.includes(m.id))) i.checked ? ticked.add(m.id) : ticked.delete(m.id);
        unfolded.add(X.id);
      } else i.checked ? ticked.add(i.value) : ticked.delete(i.value);
      if (i.closest(".nc-mods")) { const keep = box.scrollTop; renderGrid(locked); box.scrollTop = keep; } else total();
    });
    box.querySelectorAll(".nc-mods details").forEach((d) => d.ontoggle = () => { d.open ? unfolded.add(d.dataset.exp) : unfolded.delete(d.dataset.exp); });
    box.querySelectorAll(".nc-preset").forEach((b) => b.onclick = () => {
      const X = experimentOf(b.dataset.exp), ids = b.dataset.ids ? b.dataset.ids.split(",") : [];
      for (const m of X.modules) if (!(locked && editing.pages.includes(m.id))) ticked.delete(m.id);
      for (const id of ids) ticked.add(id);
      unfolded.add(X.id);
      renderGrid(locked);
    });
    total();
  }
  // the modular experiments of the grid (classes.grid: row.experiment), and those with modules ticked now
  const experimentsAll = () => (data.grid || []).flatMap((g) => g.rows.filter((r) => r.experiment).map((r) => r.experiment)
    .concat(g.intro_experiment ? [g.intro_experiment] : []));
  const experimentOf = (id) => experimentsAll().find((X) => X.id === id);
  const experimentsTicked = () => experimentsAll().filter((X) => X.modules.some((m) => ticked.has(m.id)));
  // step 3: the settings of each experiment given in modules (classes.class_options: in a class, the panel and code 1-2, or 3 in the container)
  let modSet = {};              // {experiment: {further, code, samples: [..], choice: bool}}
  // the minutes of a module for the audience of the class (step 1) and its Going further (step 3): modules.py,
  // minutes_by (her request of 2026-12-08)
  function minOf(m, X) {
    const aud = (document.querySelector('input[name="nc-aud"]:checked') || {}).value || "bsc";
    const b = (m.minutes_by || {})[aud];
    return b ? b[X && setOf(X).further ? 1 : 0] : m.minutes;
  }
  function setOf(X) {
    // several samples: the students choose by default, as outside a class (grades of experiment.yml; her remark of
    // 2026-12-07); the teacher may give one sample to everybody
    if (!modSet[X.id]) modSet[X.id] = X.samples.length > 1
      ? { further: false, code: 1, samples: X.samples.map((x) => x.id), choice: true }
      : { further: false, code: 1, samples: [X.default_sample], choice: false };
    return modSet[X.id];
  }
  function renderModSet() {
    const box = $("#nc-modset"), xs = experimentsTicked();
    if (!xs.length) {
      box.innerHTML = `<p class="hint">The requests marked <b>New: modules</b> have more settings here (how the students measure, "Going further", code, samples): tick some of their modules in step 2.</p>`;
      return;
    }
    const frozen = (X) => !!(editing && editing.n_students && editing.experiments && editing.experiments[X.id]);
    box.innerHTML = xs.map((X) => {
      const s = setOf(X), n = X.modules.filter((m) => ticked.has(m.id)).length, lock = frozen(X) ? " disabled" : "";
      const nf = X.modules.filter((m) => ticked.has(m.id)).reduce((a, m) => a + (m.further || []).length, 0);
      const smp = X.samples.length > 1 ? `<fieldset class="nc-sub"><legend>Samples</legend>
          <label><input type="radio" name="nc-sc-${esc(X.id)}" data-k="choice" value="0"${s.choice ? "" : " checked"}${lock}> <span>one for everybody:</span>
            <select data-k="sample"${lock}>${X.samples.map((x) => `<option value="${esc(x.id)}"${s.samples[0] === x.id ? " selected" : ""}>${esc(x.label)}</option>`).join("")}</select></label>
          <label><input type="radio" name="nc-sc-${esc(X.id)}" data-k="choice" value="1"${s.choice ? " checked" : ""}${lock}> each student chooses among:</label>
          <div class="nc-smp">${X.samples.map((x) => `<label><input type="checkbox" data-k="pick" value="${esc(x.id)}"${s.choice && s.samples.includes(x.id) ? " checked" : ""}${s.choice ? "" : " disabled"}${lock}> ${esc(x.label)}</label>`).join("")}</div>
          <p class="hint">The student mounts the sample at the top of the first page opened (<i>Sample mounting</i>); the right answers follow the sample mounted.</p></fieldset>`
        : `<fieldset class="nc-sub"><legend>Sample</legend><p>${esc(X.samples[0].label)}</p><p class="hint">The only sample of this experiment so far.</p></fieldset>`;
      return `<fieldset class="nc-box nc-exp" data-exp="${esc(X.id)}"><legend><span class="new-tag">Modules</span> ${esc(X.title)} <small>· ${n} module(s)</small></legend>
        ${lock ? '<p class="hint">Students already worked on these pages: their settings stay.</p>' : ""}
        <div class="nc-row">
        <fieldset class="nc-sub"><legend>Measure with</legend>
          <label><input type="radio" checked disabled> the panel of the page</label>
          <label class="off" title="Only in the app"><input type="radio" disabled> NICOS, as at ESS</label>
          <p class="hint">NICOS runs in the app, on the student's computer (one NICOS per student); a class sends web pages to browsers, so its students measure with the panel. Students who have the app can choose NICOS there.</p></fieldset>
        <fieldset class="nc-sub"><legend>Questions</legend>
          <label><input type="checkbox" data-k="further"${s.further ? " checked" : ""}${lock}> "Going further" questions (a higher level)</label>
          <p class="hint">${nf ? `${nf} more question(s) on the modules ticked, at the end of each page.` : "No extra question on the modules ticked."}</p></fieldset>
        ${smp}</div></fieldset>`;
    }).join("");
    box.querySelectorAll(".nc-exp").forEach((f) => {
      const X = experimentOf(f.dataset.exp), s = setOf(X);
      f.querySelectorAll("[data-k]").forEach((i) => i.onchange = () => {
        const k = i.dataset.k;
        if (k === "further") s.further = i.checked;
        else if (k === "code") s.code = Number(i.value);
        else if (k === "sample") s.samples = [i.value];
        else if (k === "choice") {
          s.choice = i.value === "1";
          s.samples = s.choice ? X.samples.map((x) => x.id) : [f.querySelector('[data-k="sample"]').value];
          renderModSet(); return;
        } else if (k === "pick") {
          s.samples = [...f.querySelectorAll('[data-k="pick"]:checked')].map((x) => x.value);
        }
      });
    });
  }
  // what the server needs (classes.new: experiments [{experiment, options}])
  function experimentsValue() {
    return experimentsTicked().map((X) => {
      const s = setOf(X);
      const samples = s.choice ? (s.samples.length ? s.samples : [X.default_sample]) : [s.samples[0] || X.default_sample];
      return { experiment: X.id, options: { measure: "panel", further: !!s.further, code: 1, audience: (document.querySelector('input[name="nc-aud"]:checked') || {}).value || "bsc",
        samples: samples.length === 1 && samples[0] === X.default_sample ? null : samples } };
    });
  }
  function optionsText(o, X) {
    const smp = o.samples && o.samples.length ? o.samples.map((id) => ((X && X.samples.find((x) => x.id === id)) || { label: id }).label) : null;
    return [o.further ? "Going further" : "", "panel",
      smp ? (smp.length > 1 ? `samples to choose: ${smp.join(", ")}` : `sample: ${smp[0]}`) : ""].filter(Boolean).join(" · ");
  }
  function chosen() {
    const ids = [...ticked];
    const k = offerIndex();
    const fresh = ids.filter((id) => !(editing && editing.pages.includes(id))).sort((a, b) => k[a] - k[b]);
    // the order of the class: the pages already given first (their order stays), then the new ones in catalogue order
    return editing ? [...editing.pages.filter((id) => ids.includes(id)), ...fresh] : fresh;
  }
  function total() {
    let m = 0;
    document.querySelectorAll("#nc-pages input:checked").forEach((i) => { m += Number(i.dataset.min) || 0; });
    const have = Number($("#nc-time").value), n = chosen().length;
    $("#nc-total").innerHTML = `<b>${n} page(s) ticked: ${fmtMin(m)}</b> of ${fmtMin(have)} available
      <span class="nc-bar"><i style="width:${Math.min(100, have ? 100 * m / have : 0)}%" class="${m > have ? "over" : ""}"></i></span>
      ${m > have ? '<span class="nc-over">More than the time available: the students will not finish everything (fine for pages to go on at home).</span>' : ""}`;
  }
  function go(k) {
    step = Math.max(1, Math.min(5, k));
    document.querySelectorAll("#newclass .nc-step").forEach((s) => s.classList.toggle("hidden", Number(s.dataset.step) !== step));
    document.querySelectorAll("#nc-steps button").forEach((b) => {
      b.classList.toggle("on", Number(b.dataset.step) === step);
      b.classList.toggle("done", Number(b.dataset.step) < step);
    });
    $("#nc-back").classList.toggle("hidden", step === 1);
    $("#nc-next").classList.toggle("hidden", step === 5);
    $("#nc-submit").classList.toggle("hidden", step !== 5);
    $("#nc-error").textContent = "";
    if (step === 2) renderGrid(!!(editing && editing.n_students));
    if (step === 3) renderModSet();
    if (step === 5) summary();
  }
  // the instrument scientists renamed for the class (her request of 2026-12-18; classes._scientist)
  function scientistValue() {
    const out = {};
    document.querySelectorAll("[data-sci]").forEach((r) => {
      const f = (k) => r.querySelector(`[data-f="${k}"]`).value.trim();
      if (f("name") || f("icon") !== "portrait") out[r.dataset.sci] = { name: f("name"), short: f("short"), icon: f("icon") };
    });
    return out;
  }
  function values() {
    return { code: editing ? editing.code : undefined, title: $("#nc-title").value.trim(), pages: chosen(),
      identity: document.querySelector('input[name="nc-id"]:checked').value, power_mw: Number($("#nc-power").value),
      finder: $("#nc-finder").checked, language: $("#nc-lang").value, scientist: scientistValue(),
      audience: (document.querySelector('input[name="nc-aud"]:checked') || {}).value, minutes: Number($("#nc-time").value),
      experiments: experimentsValue() };
  }
  function summary() {
    const v = values(), byId = Object.fromEntries(data.offer.map((p) => [p.id, p]));
    let m = 0;
    const cellsAll = (data.grid || []).flatMap((x) => [...x.intros, ...x.rows.flatMap((r) => Object.values(r.cells).flat()),
      ...experimentsAll().flatMap((X) => X.modules)]);
    for (const id of v.pages) {
      const X = experimentsAll().find((e) => e.modules.some((x) => x.id === id));
      const g = cellsAll.find((x) => x.id === id);
      m += X ? minOf(g, X) : (g && g.minutes) || 0;
    }
    $("#nc-summary").innerHTML = `<dl>
      <dt>Title</dt><dd>${esc(v.title || "(none yet: step 1)")}</dd>
      <dt>Students</dt><dd>${v.identity === "named" ? "named" : "anonymous"} · source at ${v.power_mw} MW</dd>
      <dt>Language</dt><dd>${esc(({ "": "each student chooses", en: "English", fr: "Français", da: "Dansk", it: "Italiano" })[v.language || ""])}</dd>
      <dt>Instrument scientists</dt><dd>${esc(["odin", "loki"].map((k) => { const o = (v.scientist || {})[k]; return o ? `${k === "odin" ? "ODIN" : "LoKI"}: ${o.name || (k === "odin" ? "Maja Holm" : "Tomas Berg")}${o.icon !== "portrait" ? " " + o.icon : ""}` : ""; }).filter(Boolean).join(" · ") || "Maja Holm (ODIN) and Tomas Berg (LoKI), as in the story")}</dd>
      <dt>Tools</dt><dd>${v.finder ? '"Which instrument for my sample?" on the start page' : "none"}</dd>
      <dt>Pages</dt><dd>${v.pages.length ? `<ol>${v.pages.map((id) => `<li>${esc(byId[id] ? byId[id].title : id)} <span>· ${esc(byId[id] ? byId[id].level_name : "")}</span></li>`).join("")}</ol>
        <span class="hint">${fmtMin(m)} of ${fmtMin(v.minutes)} available</span>` : "none yet (step 2)"}</dd>
      ${v.experiments.map((e) => `<dt>Modules</dt><dd>${esc((experimentOf(e.experiment) || {}).title || e.experiment)}: ${esc(optionsText(e.options, experimentOf(e.experiment)))}</dd>`).join("")}</dl>`;
    const other = data.open && (!editing || data.open.code !== editing.code);
    $("#nc-open-now").classList.toggle("hidden", !!(editing && data.open && data.open.code === editing.code));
    $("#nc-open-note").innerHTML = other ? `Opening it closes the class open now (<b>${esc(data.open.title)}</b>): its students can no longer open their pages.` : "";
    if (other) $("#nc-open").checked = false;
  }
  function check(v, upTo) {
    if (upTo >= 1 && !v.title) { go(1); return "Give the class a title (the students see it)."; }
    if (upTo >= 2 && !v.pages.length) { go(2); return "Tick at least one page."; }
    const none = experimentsTicked().find((X) => setOf(X).choice && !setOf(X).samples.length);
    if (upTo >= 3 && none) { go(3); return `Tick the samples the students may choose (${none.title}), or give one sample to everybody.`; }
    return "";
  }
  function form(c, startAt) {
    editing = c;
    const locked = !!(c && c.n_students), s = (c && c.settings) || {};
    $("#nc-title").value = c ? c.title : "";
    $("#nc-power").value = s.power_mw ? String(s.power_mw) : "2";
    $("#nc-lang").value = s.language || "";            // (may change too: no result refers to it)
    $("#nc-finder").checked = !!s.finder;
    document.querySelectorAll("[data-sci]").forEach((r) => {        // (may change too: no result refers to them)
      const o = (s.scientist || {})[r.dataset.sci] || {};
      r.querySelector('[data-f="name"]').value = o.name || "";
      r.querySelector('[data-f="short"]').value = o.name && o.short !== o.name.split(" ")[0] ? o.short || "" : "";
      r.querySelector('[data-f="icon"]').value = o.icon || "portrait";
    });             // (may change even once students have worked in the class)
    $("#nc-time").value = String(s.minutes || 120);
    if (!$("#nc-time").value) $("#nc-time").value = "120";
    const aud = document.querySelector(`input[name="nc-aud"][value="${s.audience || "bsc"}"]`);
    if (aud) aud.checked = true;
    document.querySelector(`input[name="nc-id"][value="${c ? c.identity : "anonymous"}"]`).checked = true;
    for (const e of [$("#nc-title"), $("#nc-power"), $("#nc-time"), ...document.querySelectorAll('input[name="nc-id"], input[name="nc-aud"]')]) e.disabled = locked;
    $("#nc-head").textContent = !c ? "Prepare a class" : locked ? `Add pages to "${c.title}"` : `Edit "${c.title}"`;
    $("#nc-submit").textContent = !c ? "Create the class" : "Save";
    $("#nc-locked").textContent = locked ? `${c.n_students} student(s) already worked in this class: you can add pages; ` +
      "the title, the students, the power and the pages already given stay (the results refer to them)." : "";
    $("#nc-locked").classList.toggle("hidden", !locked);
    $("#nc-open").checked = false;
    tryStatus();
    ticked = new Set(c ? c.pages : []);
    // the settings of its modular experiments (classes.py: c.experiments)
    modSet = {}; unfolded.clear();
    for (const [id, e] of Object.entries((c && c.experiments) || {})) {
      const X = experimentOf(id), o = e.options || {};
      const smp = o.samples && o.samples.length ? o.samples : [X ? X.default_sample : ""];
      modSet[id] = { further: !!o.further, code: Number(o.code) || 1, samples: smp, choice: smp.length > 1 };
    }
    renderGrid(locked);
    go(startAt || (c ? 2 : 1));
    $("#newclass").showModal();
  }
  // step 4: the class as the students will see it (a copy served on port 7872, local only; the open class untouched)
  async function tryStatus() {
    clearTimeout(tryTimer);
    let st = null;
    try { st = (await api("GET", "/twin/classes/preview")).preview; } catch (err) { /* */ }
    $("#nc-try-stop").classList.toggle("hidden", !st);
    if (!st) { if (!$("#nc-try-status").dataset.keep) $("#nc-try-status").textContent = ""; return null; }
    $("#nc-try-status").innerHTML = st.ready ? `Running: <a href="#" id="nc-try-link">${esc(st.url)}</a> (this computer only). Its visits are not counted as students of your class.`
                                             : "Starting the trial… the start page opens in your browser in a few seconds.";
    const a = document.getElementById("nc-try-link");
    if (a) a.onclick = (ev) => { ev.preventDefault(); T.openExternal(st.url); };
    return st;
  }
  $("#nc-try").onclick = async () => {
    const v = values(), err = check(v, 3);
    if (err) { $("#nc-error").textContent = err; return; }
    $("#nc-try").disabled = true;
    $("#nc-try-status").textContent = "Starting the trial…";
    try {
      await api("POST", "/twin/classes/preview", v);
      for (let k = 0; k < 90; k++) {            // the server of the trial answers after some seconds
        const st = await tryStatus();
        if (st && st.ready) { T.openExternal(st.url); break; }
        if (!st) throw new Error("the trial stopped: see web_class_preview.log in the folder of the twin");
        await new Promise((r) => setTimeout(r, 1000));
      }
    } catch (err) { $("#nc-try-status").textContent = "The trial did not start: " + (err.message || err); }
    $("#nc-try").disabled = false;
  };
  $("#nc-try-stop").onclick = async () => { await api("POST", "/twin/classes/preview_close", {}); tryStatus(); };
  document.querySelectorAll("#nc-steps button").forEach((b) => b.onclick = () => go(Number(b.dataset.step)));
  document.querySelectorAll('input[name="nc-aud"]').forEach((i) => i.onchange = () => renderGrid(!!(editing && editing.n_students)));
  $("#nc-time").onchange = total;
  $("#nc-back").onclick = () => go(step - 1);
  $("#nc-next").onclick = () => { if (step === 1 && !$("#nc-title").value.trim()) { $("#nc-error").textContent = "Give the class a title (the students see it)."; return; } go(step + 1); };
  $("#cls-new").onclick = () => form(null);
  $("#nc-cancel").onclick = () => $("#newclass").close();
  $("#newclass").addEventListener("close", () => { api("POST", "/twin/classes/preview_close", {}).catch(() => {}); });
  $("#nc-form").onsubmit = async (ev) => {
    ev.preventDefault();
    if (step !== 5) { go(step + 1); return; }
    const v = values(), err = check(v, 3);
    if (err) { $("#nc-error").textContent = err; return; }
    try {
      const c = await api("POST", "/twin/classes", v);
      selected = c.code; $("#newclass").close();
      if ($("#nc-open").checked && !$("#nc-open-now").classList.contains("hidden")) {
        if (await openClass(c.code, $("#nc-open-tunnel").checked)) toast("Class created and opening: the link and its QR code appear in a few seconds.");
        else toast("Class created, but not opened: no container engine on this computer (see the class).", 9000);
      } else {
        toast(editing ? "Class saved." + (data.open && data.open.code === c.code ? " The students see the new pages when they reload the start page." : "")
                      : "Class created. Open it when the students are ready.");
      }
      load();
    } catch (err) { $("#nc-error").textContent = err.message || String(err); }
  };
  // ---------------------------------------------------------------- the tour of this tab (tour.js, told by Lena Dahl)
  // A "Tour" button next to "+ New class"; offered once (per account) the first time the tab shows; the Tour button of
  // the top bar shows this tour too while the tab is shown (the tour of the app otherwise).
  let shown = false;
  const tourOpts = () => ({ button: "#cls-tour", store: typeof tourStore !== "undefined" ? tourStore : undefined, key: "tour:classes" });
  function tourSteps() {
    const some = data.classes.length > 0;
    const steps = [
      { title: "Your classes", placement: "center",
        text: "Lena again! This tab is for teachers: prepare a class, open it for your students, follow them live and keep their results. Let me show you." },
      { sel: "#cls-new", title: "Prepare a class",
        text: "A guide in five steps: who comes and for how long, the requests you give them (with the time they take; the new ones in modules of 15–30 min, any of them), the settings, a trial as a student, then create and open." },
      { sel: "#cls-list", title: "The list", text: "Your classes, newest first. A green dot: the class open now (one at a time on this computer)." },
    ];
    if (!some) {
      steps.push({ title: "Then", placement: "center", text: "Once you have a class, choose it here to open it, follow it live and download its results. Ask me again then (the Tour button)." });
      return steps;
    }
    steps.push(
      { sel: () => document.querySelector("#cls-detail .cls-card"), title: "Open it",
        text: "Open starts the pages on this computer: your students get one link, also as a QR code to scan. Keep this computer on and awake during the class." },
      { sel: () => document.getElementById("cls-live") && document.getElementById("cls-live").closest(".cls-card"), title: "Follow it live",
        text: "One row per student and page, read every 5 s: answers, measurements, last activity. Filter any column, click a title to sort." },
      { sel: "#cls-live-help", title: "Stuck, or gave up?",
        text: `Idle: nothing done for ${rules.idle_min} minutes (shown first). Stuck: ${rules.stuck_tries} wrong tries on a question, or more than ${rules.stuck_min} minutes on it while still working, without the answer. Gave up: the answer shown without having found it. This "?" explains every column.` },
      { sel: "#cls-edit", title: "Add pages",
        text: "Before any student came, everything can be changed. Afterwards you can still add pages: the rest stays, as the results refer to it." },
      { sel: "#cls-xlsx", title: "The results",
        text: "One Excel file: what each student submitted (answers, tries, time, comment) and where each one is. Download it before you delete a class." });
    return steps.map((s) => typeof s.sel === "function" ? Object.assign({}, s, { sel: s.sel() || undefined }) : s)
      .filter((s) => !s.sel || typeof s.sel !== "string" || document.querySelector(s.sel));
  }
  function startTour() { if (window.TwinTour) TwinTour.start(tourSteps(), tourOpts()); }
  function addTourButton() {
    if (document.getElementById("cls-tour") || !window.TwinTour) return;
    const b = document.createElement("button");
    b.id = "cls-tour"; b.type = "button"; b.className = "btn cls-tour"; b.textContent = "Tour";
    b.title = "A short tour of this tab with Lena Dahl, of the user office";
    b.onclick = startTour;
    $("#cls-new").insertAdjacentElement("beforebegin", b);
  }
  // the Tour button of the top bar: this tour while the tab is shown (capture: before the tour of the app)
  document.addEventListener("click", (e) => {
    if (shown && e.target.closest && e.target.closest("#tour-btn")) { e.stopImmediatePropagation(); e.preventDefault(); startTour(); }
  }, true);
  return {
    show() {
      shown = true; addTourButton();
      load().then(() => { if (shown && window.TwinTour && !TwinTour.active()) TwinTour.offer("tour:classes", tourSteps(), Object.assign(tourOpts(), {
        inviteTitle: "Your classes", inviteText: "I'm Lena, of the user office. Shall I show you how to prepare a class, open it and follow your students? It takes a minute." })); });
      clearInterval(timer); timer = setInterval(poll, 5000);
    },
    hide() { shown = false; clearInterval(timer); timer = null; },
  };
})();
