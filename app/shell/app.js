// The shell of the app: sign in, the catalogue (GET /twin/catalogue), the open exercises as tabs (<webview>).
const T = window.twins;
const $ = (s) => document.querySelector(s);
if (T && T.platform === "darwin") document.documentElement.classList.add("mac");   // room for its window buttons
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// the catalogue and the opening screen: the view shared with the online class page (catalogue_view.js, catalogue.css)
const CV = window.CatalogueView;
CV.mount($("#pane-cat"));
CV.splash($("#sp-hall"));
let server = null;          // {base, token}
let user = null;
let catalogue = null;
// no instrument chosen when the app opens (her choice, 2026-11-26): the right column asks to choose one; the choice
// then lasts while the app runs
let instr = null;
const tabs = new Map();     // key -> {btn, pane, view, kind, path}
let activeKey = "cat";

// the launch of NICOS on this computer, step by step (nicos/start_nicos.py writes the step; GET /twin/nicos reads it)
async function followNicosLaunch(name) {
  const t0 = Date.now();
  toast(`Starting NICOS of ${name}…`, 600000);
  for (let i = 0; i < 240; i++) {
    await new Promise((r) => setTimeout(r, 1500));
    const st = await T.api("GET", "/twin/nicos").catch(() => null);
    const s = Math.round((Date.now() - t0) / 1000);
    if (!st || !st.time || st.time * 1000 < t0 - 2000) {          // (a step of an earlier launch)
      toast(`Starting NICOS of ${name}… (${s} s)`, 600000);
      continue;
    }
    if (st.state === "ready") { toast(`NICOS of ${name} is ready: its window appears on your desktop in a few seconds, logged in. Close it to stop NICOS.`, 12000); return; }
    if (st.state === "error" || st.state === "closed") { toast(st.step || "NICOS stopped.", 15000); return; }
    toast(`NICOS of ${name}: ${st.step}… (${s} s)`, 600000);
  }
  toast(`NICOS of ${name} takes long to start: see its logs in McStas_runs/twin/nicos.`, 15000);
}

function toast(text, ms = 5000) {
  const t = $("#toast");
  t.textContent = text;
  t.classList.add("on");
  clearTimeout(t._h);
  t._h = setTimeout(() => t.classList.remove("on"), ms);
}

// ------------------------------------------------------------------ sign in
let creating = false, resetting = false;
const GO = () => (resetting ? "Set my new password" : creating ? "Create my account" : "Sign in");
function setMode(c, reset = false) {
  creating = c && !reset;
  resetting = reset;
  $("#auth").classList.toggle("new", creating);
  $("#auth").classList.toggle("reset", resetting);
  $("#tab-in").classList.toggle("on", !creating);
  $("#tab-new").classList.toggle("on", creating);
  $("#go").textContent = GO();
  $("#f-pw-label").textContent = resetting ? "New password" : "Password";
  $("#f-pw").autocomplete = creating || resetting ? "new-password" : "off";
  $("#auth-error").textContent = "";
}
// an eye in each password field shows what was typed (and hides it again)
const EYE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
const EYE_OFF = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3l18 18M10.6 5.1A9.9 9.9 0 0 1 12 5c6.4 0 10 7 10 7a17.6 17.6 0 0 1-3.2 4.1M6.6 6.6C3.9 8.3 2 12 2 12s3.6 7 10 7a9.6 9.6 0 0 0 4.4-1.1M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';
function hidePasswords() { document.querySelectorAll(".pw input").forEach((i) => { i.type = "password"; const b = i.parentElement.querySelector(".eye"); b.innerHTML = EYE; b.setAttribute("aria-label", "Show the password"); }); }
document.querySelectorAll('.field input[type="password"]').forEach((inp) => {
  const w = document.createElement("div"); w.className = "pw"; inp.replaceWith(w); w.append(inp);
  const b = document.createElement("button"); b.type = "button"; b.className = "eye"; b.innerHTML = EYE;
  b.setAttribute("aria-label", "Show the password"); b.title = "Show or hide what you typed";
  b.onclick = () => { const show = inp.type === "password"; inp.type = show ? "text" : "password";
    b.innerHTML = show ? EYE_OFF : EYE; b.setAttribute("aria-label", show ? "Hide the password" : "Show the password"); inp.focus(); };
  w.append(b);
});
$("#tab-in").onclick = () => setMode(false);
$("#tab-new").onclick = () => setMode(true);
// the card keeps the height of its taller tab, Create an account (her remark of 2026-12-15: a frame whose tabs change
// height jumps at each change of tab); measured in the same frame, before anything is painted
function steadyAuth() {
  const f = $("#auth");
  if (!f.offsetWidth) return;
  const was = f.className;
  f.style.minHeight = "";
  let h = 0;
  for (const c of [false, true]) { f.classList.toggle("new", c); f.classList.remove("reset"); h = Math.max(h, f.offsetHeight); }
  f.className = was;
  f.style.minHeight = `${h}px`;
}
steadyAuth();
window.addEventListener("resize", steadyAuth);
$("#forgot").onclick = (e) => { e.preventDefault(); setMode(false, true); };
$("#back-in").onclick = (e) => { e.preventDefault(); setMode(false); };

// The opening screen (#splash): the steps of the start of the instruments (app/backend.js), the target whose beamlines
// light up, a fact about ESS; it fades out when the instruments are ready (or the student skips it after an error)
const FACTS = [
  "ESS sends 14 pulses of protons per second onto its tungsten target: each pulse makes the neutrons of all the instruments at once.",
  "A neutron that reaches ODIN\u2019s camera has flown about 60 m from the target; its time of flight tells its wavelength.",
  "Neutrons go through centimeters of steel but are stopped by a few millimeters of water: they see what X-rays miss.",
  "The target wheel of ESS turns one sector of 36 for each pulse, so that the heat of the protons is shared out.",
];
const splash = { t0: Date.now(), gone: false, fact: 0 };
if (T.titlebar) T.titlebar("splash");
function splashFact() { $("#sp-fact").textContent = FACTS[splash.fact++ % FACTS.length]; }
splashFact();
const factTimer = setInterval(() => { if (splash.gone) clearInterval(factTimer); else splashFact(); }, 7000);
setTimeout(() => { if (!splash.gone) $("#sp-skip").classList.remove("hidden"); }, 25000);
function hideSplash() {
  if (splash.gone) return;
  splash.gone = true;
  if (T.titlebar && $("#app").classList.contains("hidden")) T.titlebar("light");
  $("#splash").classList.add("out");
  setTimeout(() => $("#splash").classList.add("hidden"), 500);
}
$("#sp-skip").onclick = hideSplash;
// the instruments are ready: the end of the opening screen is played (the beamline of ODIN lights up, then that of
// LoKI, the steps are ticked, "The beam is on"), then it fades out; the same when the app opens at once (a student
// still signed in). Both instruments start together on one server: the order is only shown.
function finishSplash() {
  if (splash.gone || splash.finishing) return;
  splash.finishing = true;
  const sp = $("#splash"), li = sp.querySelectorAll(".sp-steps li");
  const mark = (k, done, now) => { li[k].classList.toggle("done", done); li[k].classList.toggle("now", now); };
  sp.classList.remove("err");
  sp.dataset.step = 2; mark(0, true, false); mark(1, false, true); mark(2, false, false);
  $("#sp-beam").textContent = "beam on"; $("#sp-bar").style.width = "80%"; $("#sp-pct").textContent = "";
  $("#sp-text").textContent = "ODIN is ready…";
  setTimeout(() => {
    sp.dataset.step = 3; mark(1, true, false); mark(2, true, false);
    $("#sp-bar").style.width = "100%"; $("#sp-text").textContent = "ODIN and LoKI are ready";
    $("#sp-title").textContent = "The beam is on. Welcome!";
    setTimeout(hideSplash, 1100);
  }, 700);
}
function splashStatus(s) {
  if (splash.gone || splash.finishing) return;
  const f = s.fraction || 0;
  if (f >= 1 && !s.error) { finishSplash(); return; }
  const step = f >= 0.2 ? 1 : 0;
  const sp = $("#splash");
  sp.dataset.step = step;
  sp.classList.toggle("err", !!s.error);
  sp.querySelectorAll(".sp-steps li").forEach((li) => {
    const k = +li.dataset.step;                   // 0 engine, 1 instruments, 2 ready
    const done = k === 0 ? step >= 1 : k === 1 ? step >= 3 : step >= 3;
    const now = !s.error && !done && (k === 0 ? step === 0 : k === 1 ? step === 1 || step === 2 : false);
    li.classList.toggle("done", done); li.classList.toggle("now", now);
  });
  $("#sp-beam").textContent = step >= 1 ? "beam on" : "waiting";
  $("#sp-text").textContent = s.text || "";
  $("#sp-pct").textContent = s.error ? "" : Math.round(f * 100) + " %";
  $("#sp-bar").style.width = (s.error ? 100 : Math.round(f * 100)) + "%";
  $("#sp-link").classList.toggle("hidden", !s.url);
  $("#sp-link").onclick = (e) => { e.preventDefault(); T.openExternal(s.url); };
  if (s.error) $("#sp-skip").classList.remove("hidden");
}

function showStatus(s) {
  splashStatus(s);
  const pct = Math.round((s.fraction || 0) * 100);
  $("#boot-text").textContent = s.error ? s.text : s.text;
  $("#boot-pct").textContent = s.error ? "" : (pct >= 100 ? "Ready" : pct + " %");
  $("#boot-bar").style.width = (s.error ? 100 : pct) + "%";
  $(".boot").classList.toggle("err", !!s.error);
  $("#boot-link").classList.toggle("hidden", !s.url);
  $("#boot-link").onclick = (e) => { e.preventDefault(); T.openExternal(s.url); };
}
T.on("status", showStatus);
T.status().then(showStatus);

// The student who did not sign out is signed in again at once; otherwise an empty form (no remembered email)
(async () => {
  const s = await T.session();
  if (!s) { if (!(await T.hasAccounts())) setMode(true); return; }
  $("#auth").classList.add("hidden");
  $("#boot-text").textContent = `Welcome back, ${s.name}: starting the instruments…`;
  try {
    const r = await T.resume();
    if (r && r.user) { server = { base: r.base, token: r.token }; user = r.user; enterApp(); return; }
  } catch { /* the form below */ }
  $("#auth").classList.remove("hidden");
})();

$("#auth").onsubmit = async (e) => {
  e.preventDefault();
  const form = { name: $("#f-name").value, email: $("#f-email").value, password: $("#f-pw").value,
                 code: $("#f-code").value };
  $("#go").disabled = true;
  $("#go").textContent = "Starting the instruments…";
  try {
    const r = resetting ? await T.resetPassword(form) : creating ? await T.createAccount(form) : await T.signIn(form);
    if (r.error) { $("#auth-error").textContent = r.error; return; }
    if (r.recovery) {                     // a new account: its recovery code, shown once
      $("#recovery-code").textContent = r.recovery;
      $("#recovery").showModal();
      await new Promise((ok) => $("#recovery").addEventListener("close", ok, { once: true }));
    }
    server = { base: r.base, token: r.token };
    user = r.user;
    $("#f-pw").value = "";
    $("#f-code").value = "";
    setMode(false);
    enterApp();
  } catch (err) {
    $("#auth-error").textContent = "The instruments did not start: " + (err.message || err);
  } finally {
    $("#go").disabled = false;
    $("#go").textContent = GO();
  }
};

// ------------------------------------------------------------------ the app
function enterApp() {
  // straight into the app (no fade: its timers and animation frames could hold the sign-in screen, 2026-11-10)
  $("#login").classList.add("hidden");
  $("#app").classList.remove("hidden");
  const initials = user.name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");
  $("#avatar").textContent = initials;
  $("#menu-name").textContent = user.name;
  $("#menu-email").textContent = user.email;
  applyTheme(pref("theme"));
  applyLang(lang());
  finishSplash();
  teacherMenu();
  renderMenu();
  activate("cat");
  loadCatalogue();
  if (Source) Source.load();
}

// ------------------------------------------------------------------ the beam status of the source (source_power.py)
// A chip of the top bar ("Beam 2 MW") opens the beam status screen, as the screens in the halls of ESS: the power and
// what follows from it (proton energy, current, protons per pulse, pulses), for every user. The power can be changed there outside a
// class; while a class is open on this computer, its power (always fixed by the teacher) is shown, locked.
var Source = (() => {
  let st = null;
  // the screen itself (and its time structure, its clock) is drawn by catalogue_view.js, shared with the class page
  const state = () => st && {
    power_mw: st.power_mw, choices: st.choices, fixed_by: st.fixed_by, onSet: set,
    note: st.fixed_by ? `Fixed by the class "${st.fixed_by}", open on this computer: it can be changed again when the class is closed.`
      : "Applies to the next measurements of every page and of NICOS on this computer; the open pages show it within a few seconds.",
  };
  function render() {
    if (!st) return;
    $("#src-txt").textContent = `Beam ${st.power_mw} MW`;
    CV.beamScreen.render(state());
  }
  async function load() {
    try { st = await T.api("GET", "/twin/source_power"); render(); } catch (err) { /* older server */ }
    if (typeof renderBeamRow === "function" && catalogue) { renderBeamRow(); const hb = $("#hall-beam"); if (hb) hb.textContent = beamText(); }
  }
  function open() { load(); CV.beamScreen.open(state() || { power_mw: 2, choices: [["2 MW", 2]] }); }
  async function set(mw) {
    try {
      const r = await T.api("POST", "/twin/source_power", { power_mw: mw });
      if (r && r.error) throw new Error(r.error);
      toast(`Beam power: ${mw} MW for the next measurements.`);
    } catch (err) { toast(err.message || String(err)); }
    load();
  }
  $("#src").onclick = open;
  return { load, open, get: () => st };
})();
if (!$("#app").classList.contains("hidden")) Source.load();     // (app entered before this script part ran)

$("#me").onclick = (e) => { e.stopPropagation(); $("#menu").classList.toggle("hidden"); };
$("#menu").onclick = (e) => { if (!e.target.closest("#teach, #handin, #signout")) e.stopPropagation(); };
document.addEventListener("click", () => $("#menu").classList.add("hidden"));
// the teacher view: entered with the teacher code (menu of the account), left from the same menu
$("#teach").onclick = async () => {
  if (user.teacher) {
    const r = await T.teacher("", false);
    if (r.user) { user = r.user; if (pref("level") === "all") pref("level", "bsc"); }
    teacherMenu(); renderMenu(); renderCatalogue(); toast("You see the catalogue as a student again.");
    return;
  }
  $("#t-code").value = ""; $("#t-error").textContent = ""; hidePasswords();
  $("#teacher").showModal();
};
$("#t-cancel").onclick = () => $("#teacher").close();
$("#t-form").onsubmit = async (ev) => {
  ev.preventDefault();
  const r = await T.teacher($("#t-code").value, true);
  if (r.error) { $("#t-error").textContent = r.error; return; }
  user = r.user;
  pref("level", "all");
  $("#teacher").close();
  teacherMenu(); renderMenu(); renderCatalogue();
  toast("Teacher view: every exercise at every level. Choose another grade in this menu to see the catalogue as a student does.", 8000);
};
// the expected durations: for the teacher only (class of 2026-11-23: a duration on the page puts the students under
// pressure, and they rarely match; the teacher needs them to plan)
function durOf(m, fallback = "") { return user && user.teacher ? (m.duration || fallback) : ""; }
function durSpan(m) { const d = durOf(m); return d ? `<span><i>Duration</i>${esc(d)}</span>` : ""; }
function teacherMenu() {
  $("#teach").textContent = user && user.teacher ? "Leave the teacher view" : "Teacher view…";
  // the classes are part of the teacher view
  $("#tab-classes").classList.toggle("hidden", !(user && user.teacher));
  if (!(user && user.teacher) && activeKey === "classes") activate("cat");
}
$("#signout").onclick = async () => {
  saveAll();
  for (const key of [...tabs.keys()]) closeTab(key);
  await T.signOut();
  if (window.TwinTour) TwinTour.stop();
  loadCatalogue.offered = false;
  user = null;
  $("#app").classList.add("hidden");
  $("#login").classList.remove("hidden");
  applyTheme("light");
  if (T.titlebar) T.titlebar("light");
  $("#auth").reset();
  $("#auth").classList.remove("hidden");
  steadyAuth();
  setMode(false);
};
$("#handin").onclick = async () => {
  saveAll();
  await new Promise((r) => setTimeout(r, 800));
  const r = await T.handIn();
  if (r.file) toast(`Saved: ${r.file}. To hand in one exercise, use Submit at the end of the exercise.`, 9000);
  else if (r.error) toast(r.error);
};

// ------------------------------------------------------------------ catalogue
const LEVEL = { bsc: "BSc", msc: "MSc", beamtime: "Beamtime", all: "All levels" };

// the self-test only (main.js): the requests without modules again, for its checks of the former pages
function showAllRequests() { showAllRequests.on = true; if (catalogue) catalogue.exercises = catalogue.allExercises; renderCatalogue(); }
async function loadCatalogue() {
  try {
    catalogue = await T.api("GET", "/twin/catalogue");
    // only the requests already made of modules, and the introductions; the others come back once redone in modules
    // (her request of 2026-12-08)
    catalogue.allExercises = catalogue.exercises;
    if (!showAllRequests.on) catalogue.exercises = catalogue.exercises.filter((e) => e.kind === "introduction" || e.modular);
  } catch (e) {
    $("#requests").innerHTML = `<p class="error" style="padding:16px">The catalogue could not be read: ${esc(e.message)}</p>`;
    return;
  }
  renderCatalogue();
  if (!loadCatalogue.offered) { loadCatalogue.offered = true; setTimeout(offerTour, 600); }
}

// order of the catalogue: the introduction, then by number (0, 0 bis, 1, 2...), the planned ones in their place
function byPlace(a, b) {
  const n = (e) => e.number === undefined ? 1e3 : parseFloat(e.number) + (/bis/.test(e.number) ? 0.5 : 0);
  return ((b.kind === "introduction") - (a.kind === "introduction")) || (n(a) - n(b)) ||
         ((a.status === "planned") - (b.status === "planned"));
}

// The level of the student = their grade in the team of the story (STORY.md), chosen in the menu of the account and kept
// (per account, on this computer). A teacher (teacher code) also has "All levels": every exercise at every level.
const ROLES = {
  bsc: { grade: "Trainee", chip: "BSc", text: "The instrument is set up for you: measure, then answer the client. Guided pages, no code." },
  msc: { grade: "Method scientist", chip: "MSc", text: "The client needs a method they can trust: you choose and justify each step." },
  beamtime: { grade: "Lead scientist", chip: "On your own", text: "Your proposal was accepted: plan and run the beamtime in NICOS, then analyze your files." },
  all: { grade: "All levels", chip: "Teacher", text: "Every exercise at every level, on one page." },
};
function pref(k, v) {               // a choice of this student, kept on this computer
  const key = `${k}:${user ? user.id : ""}`;
  try {
    if (v === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, v);
  } catch { /* no storage: the choice lasts until the page is closed */ }
  return v;
}
function currentLevel() {
  const l = pref("level");
  if (l === "all" && !(user && user.teacher)) return null;
  // a teacher is never asked for a grade: every level at once (her remark of 2026-12-16)
  if (!ROLES[l] && user && user.teacher) return "all";
  return ROLES[l] ? l : null;
}

// ---- the menu of the account: the grade (the only place it is chosen; MSc: notebooks with or without code), light or dark
// the theme of the app, also given to the sample builder (its tabs: at opening, and when it changes)
const themeJs = () => `document.documentElement.dataset.theme = ${JSON.stringify(document.documentElement.dataset.theme || "light")}`;
// ---- the language of the app and of the pages (i18n.py, i18n.js, her request of 2026-12-18): a choice of this
// student, kept on this computer; the pages get it in their address (?lang=), the app is translated in place
const LANGS = [["en", "English"], ["fr", "Français"], ["da", "Dansk"], ["it", "Italiano"]];
function lang() { const v = pref("lang"); return LANGS.some(([c]) => c === v) ? v : "en"; }
async function applyLang(code) {
  if (!window.TwinI18n) return;
  if (code === "en") { window.TwinI18n.stop(); return; }
  try {
    const r = await T.api("GET", "/twin/i18n?lang=" + code);
    window.TwinI18n.start(code, (r && r.catalog) || {});
  } catch { /* no server yet: the app stays in English */ }
}
function withLang(url) {
  const l = lang();
  return l === "en" || /[?&]lang=/.test(url) ? url : url + (url.includes("?") ? "&" : "?") + "lang=" + l;
}

function applyTheme(th) {
  document.documentElement.dataset.theme = th === "dark" ? "dark" : "light";
  // every tab follows: the builder, and the Voila pages since 2026-12-11 (twin.css: html[data-theme="dark"])
  for (const [, t] of tabs) if (t.view) t.view.executeJavaScript(themeJs()).catch(() => {});
  if (T.titlebar && !$("#app").classList.contains("hidden")) T.titlebar(th === "dark" ? "night" : "dark");
}
function renderMenu() {
  const lvl = currentLevel();
  const keys = ["bsc", "msc", "beamtime"].concat(user && user.teacher ? ["all"] : []);
  $("#menu-grades").innerHTML = keys.map((k) => `<button type="button" data-level="${k}" class="${k === lvl ? "on" : ""}"
    title="${esc(ROLES[k].text)}">${esc(ROLES[k].grade)}</button>`).join("");
  const view = pref("mscview") === "clean" ? "clean" : "code";
  $("#menu-mscview").classList.toggle("hidden", lvl !== "msc");
  $("#menu-mscview").innerHTML = [["code", "Notebooks with code"], ["clean", "Without code"]].map(([v, l]) =>
    `<button type="button" data-view="${v}" class="${v === view ? "on" : ""}">${l}</button>`).join("");
  const th = pref("theme") === "dark" ? "dark" : "light";
  $("#menu-theme").innerHTML = [["light", "Light", "#ECEEE8"], ["dark", "Dark", "#11161D"]].map(([v, l, c]) =>
    `<button type="button" data-theme="${v}" class="${v === th ? "on" : ""}"><i style="background:${c}"></i>${l}</button>`).join("");
  $("#menu-grades").querySelectorAll("button").forEach((b) => b.onclick = () => { pref("level", b.dataset.level); renderMenu(); renderCatalogue(); });
  $("#menu-mscview").querySelectorAll("button").forEach((b) => b.onclick = () => { pref("mscview", b.dataset.view); renderMenu(); renderCatalogue(); });
  $("#menu-theme").querySelectorAll("button").forEach((b) => b.onclick = () => { pref("theme", b.dataset.theme); applyTheme(b.dataset.theme); renderMenu(); });
  const lg = lang();
  $("#menu-lang").innerHTML = LANGS.map(([v, l]) => `<button type="button" data-lang="${v}" class="${v === lg ? "on" : ""}">${l}</button>`).join("");
  $("#menu-lang").querySelectorAll("button").forEach((b) => b.onclick = () => {
    if (b.dataset.lang === lang()) return;
    pref("lang", b.dataset.lang);
    applyLang(b.dataset.lang);   // the app at once; the pages opened from now on in it too
    renderMenu();
  });
  $("#me-name").textContent = user ? user.name + (lvl ? " · " + ROLES[lvl].grade : "") : "";
}

// ---- the world of the story (STORY.md): the clients, the scientists, the hall (catalogue_view.js: shared with the
// online class page)
const PREFIX = { energy: "E", planets: "M", instrument: "I" };
const vig = CV.vig;
function beamPower() { const st = Source.get(); return st ? st.power_mw : 2; }
function beamText() { return `${beamPower()} MW · 14 Hz`; }

function chapterProgress(s, m) {
  return (s.variant !== undefined && m.variants ? (m.variants[s.variant] || {}).progress : m.progress) ||
         { status: "new", text: "Not started", pct: 0 };
}

// the clients of a request, once each ([{thread, client}]): one experiment can come from several (exercise 7, its
// beamtime: the coil of our own team and the fragment of the Mars team, one sample chosen at the start)
function fromsOf(stories) {
  const out = [];
  for (const x of stories) {
    const t = (x && x.thread) || "instrument";
    if (!out.some((f) => f.thread === t))
      out.push({ thread: t, client: ((catalogue && catalogue.threads[t]) || {}).client || String((x && x.client) || "").split(" · ")[0] });
  }
  return out;
}

// the requests of one instrument at one level: one per exercise, or one per sample when the level has a version per
// sample (variants) chosen on the card; an exercise with one_request (exercise 7: one experiment, two clients) is one
// request at every level, from all the clients of its samples, the sample chosen at the start of its page (her remarks
// of 2026-11-27 and 2026-12-02); numbered along their (first) thread; the next one marked
function requestCards(ex, lvl) {
  const cards = [];
  for (const e of ex) {
    const m = (e.modes || {})[lvl];
    let st = Array.isArray(e.story) ? e.story : e.story ? [e.story] : [];
    if (!(m && m.variants) || e.one_request) {     // one_request: the sample is chosen at the start of the page
      const froms = fromsOf(st);
      st = st.filter((x, n) => x.variant === undefined || n === 0)
        .map((x) => x.variant === undefined ? x : { thread: x.thread, client: x.client });
      if (st.length === 1 && froms.length > 1) st = [{ ...st[0], froms }];
    }
    if (!st.length) st = [{ thread: "instrument", client: "" }];
    for (const s of st) {
      const key = e.dir ? e.dir + (s.variant !== undefined ? "#" + s.variant : "") : "planned:" + e.title;
      const live = !!m && e.status !== "planned";
      cards.push({ e, s, m, key, live, p: live ? chapterProgress(s, m) : null });
    }
  }
  for (const t of Object.keys(PREFIX)) cards.filter((x) => (x.s.thread || "instrument") === t).forEach((x, i) => { x.num = i + 1; });
  const playable = cards.filter((x) => x.live);
  const open = (x) => !(x.p.submitted || x.p.status === "done");
  const last = playable.find((x) => x.key === pref(`last:${instr}:${lvl}`));
  const next = (last && open(last) ? last : null) || playable.find((x) => x.p.status === "started") ||
               playable.find((x) => x.p.status === "new");
  if (next) next.next = true;
  return cards;
}

let cards = [];          // the requests of the table now shown
function renderCatalogue() {
  if (!catalogue) return;
  const c = catalogue;
  const lvl = currentLevel();
  const count = (k) => c.exercises.filter((e) => e.instrument === k && e.status !== "planned" && e.kind !== "introduction").length;
  if (instr && !count(instr)) instr = null;
  $("#pane-cat").classList.toggle("noinst", !instr);
  $("#req-filter").innerHTML = "";
  // (no "Full width" any more: the details of a request open in a window, her request of 2026-12-16)
  const catMain = $("#pane-cat").querySelector("main.cat");
  if (catMain) catMain.classList.remove("wide");
  if ($("#req-wide")) $("#req-wide").remove();
  if (!instr) {            // nothing chosen yet: the hall, the beam and the clients; on the right, how to choose
    cards = [];
    renderHall(count, lvl);
    renderBeamRow();
    renderTeams();
    $("#inst-head").innerHTML = "";
    $("#mentor").innerHTML = ""; $("#intro").innerHTML = ""; $("#free").innerHTML = ""; $("#free").classList.add("hidden");
    $("#req-title").textContent = ""; $("#req-count").textContent = "";
    const avail = Object.keys(c.instruments).filter((k) => CV.PORTS[k] && count(k));
    $("#requests").innerHTML = `<div class="req-empty pick-inst"><h3>Choose an instrument</h3>
      <p>Click an instrument at the end of its beamline, on the hall of the target (left), to see its scientist, its
        introduction and the requests of our clients on it.</p>
      <p>Not sure which one answers your question? <button type="button" class="fd-btn">Which instrument for my sample?</button></p>
      <div class="grade-pick">${avail.map((k) => `<button type="button" data-k="${k}"><b>${esc(c.instruments[k].name)}</b>
        <span>${esc(c.instruments[k].kind)}</span></button>`).join("")}</div></div>`;
    $("#requests").querySelectorAll("[data-k]").forEach((b) => b.onclick = () => { instr = b.dataset.k; renderCatalogue(); });
    return;
  }
  const I = c.instruments[instr];
  const ex = c.exercises.filter((e) => e.instrument === instr).sort(byPlace);
  const intro = ex.find((e) => e.kind === "introduction");
  const rest = ex.filter((e) => e.kind !== "introduction");
  cards = lvl && lvl !== "all" ? requestCards(rest, lvl) : [];
  renderHall(count, lvl);
  renderBeamRow();
  renderTeams();
  $("#inst-head").innerHTML = `<h1 title="${esc(I.text)}">${esc(I.name)}</h1>`;
  renderMentor(intro, lvl);
  $("#intro").innerHTML = intro ? introBar(intro) : "";
  const live = cards.filter((x) => x.live);
  $("#req-title").textContent = lvl === "all" ? "" : `Requests for ${I.name}`;     // (teacher: no title, no filter; 2026-12-16)
  $("#req-count").textContent = lvl && lvl !== "all" ? `${live.filter((x) => x.p.submitted || x.p.status === "done").length} / ${live.length} answered` : "";
  if (!lvl) gradePicker();
  else if (lvl === "all") renderTeacher(rest);
  else renderTable(lvl);
  renderFree(lvl);
  // the introduction in modules: a click anywhere on its bar opens its window (its modules, their details); her
  // request of 2026-12-16: the window, not the page at once
  $("#intro").onclick = null;
  if (intro && intro.modular) $("#intro").onclick = (ev) => { ev.preventDefault(); const k = intro.instrument;
    openWindow(() => introHtml(catalogue.exercises.find((x) => x.instrument === k && x.kind === "introduction") || intro)); };
  else $("#intro").querySelectorAll("[data-act]").forEach((b) => b.onclick = () => act(b.dataset));
}

// the hall: the target, the beamlines in their real directions; the instruments of the twin are buttons at the end
// of theirs (catalogue_view.js places them in the box)
function renderHall(count, lvl) {
  const c = catalogue;
  const progress = (k) => {
    if (!lvl || lvl === "all") return `${count(k)} request${count(k) > 1 ? "s" : ""}`;
    const ex = c.exercises.filter((e) => e.instrument === k && e.kind !== "introduction");
    const saved = instr; instr = k;                      // (the next request is found per instrument)
    const live = requestCards(ex, lvl).filter((x) => x.live);
    instr = saved;
    return `${live.filter((x) => x.p.submitted || x.p.status === "done").length} of ${live.length} answered`;
  };
  CV.hall($("#hall"), {
    items: Object.keys(c.instruments).filter((k) => CV.PORTS[k]).map((k) => ({ key: k, name: c.instruments[k].name,
      kind: c.instruments[k].kind.toLowerCase(), live: !!count(k), sub: count(k) ? progress(k) : "later" })),
    selected: instr, beamText: beamText(),
    onPick: (k) => { instr = k; renderCatalogue(); },
  });
}

// the beam status under the hall (the beam status screen when clicked)
function renderBeamRow() { CV.beamRow($("#beamrow"), beamPower(), { onClick: () => Source.open() }); }

// the clients of the story: a card each, their story in a dialog
function renderTeams() {
  const c = catalogue;
  CV.clients($("#teams"), Object.entries(c.threads || {}).map(([k, t]) => ({ key: k, name: t.client })), openTeam);
}
function openTeam(k) {
  const c = catalogue, t = c.threads[k] || {};
  const n = (i) => c.exercises.filter((e) => e.instrument === i && e.kind !== "introduction" && e.status !== "planned" &&
    (Array.isArray(e.story) ? e.story : e.story ? [e.story] : []).some((x) => x.thread === k)).length;
  CV.openTeam(k, { name: t.client, counts: Object.entries(c.instruments).filter(([i]) => n(i)).map(([i, I]) =>
    `${n(i)} request${n(i) > 1 ? "s" : ""} on ${I.name}`) });
}

// the scientist of the instrument writes to the student: what to do now
function renderMentor(intro, lvl) {
  const S = CV.SCIENTIST[instr];
  if (!S) { $("#mentor").innerHTML = ""; return; }
  const I = catalogue.instruments[instr];
  // the progress of the introduction: of its modules (given in modules since 2026-12-04), else of its page
  const ip = !intro ? { status: "done" } : intro.modular
    ? (intro.modular.modules.some((x) => (x.progress || {}).status && x.progress.status !== "new") ? { status: "started" } : { status: "new" })
    : (((intro.modes || {}).all || {}).progress || { status: "new" });
  const next = cards.find((x) => x.next), live = cards.filter((x) => x.live);
  let msg;
  if (lvl === "all") msg = `Teacher view: every request on ${I.name}, at every level. Click a request, or the introduction, to open everything about it: its modules, its options, its other ways in.`;
  else if (ip.status === "new") msg = `Welcome on ${I.name}! Start with the introduction just below: it shows how the instrument works. Then the requests are yours.`;
  else if (!lvl) msg = "Choose your grade in the team: the requests, and the way you work on them, follow from it.";
  else if (next) msg = `${next.s.client || "A client"} is waiting for your answer: “${next.e.title}” ` +
    (lvl === "bsc" ? "I have set up the instrument for you." : lvl === "msc" ? "They need a method they can trust and repeat." :
     "Your proposal was accepted: the beamtime is yours.");
  else if (live.length) msg = `Every request on ${I.name} is answered at this grade. Well done!`;
  else msg = `No request on ${I.name} at this grade yet.`;
  CV.mentor($("#mentor"), S, msg);
}

// the introduction of the instrument: a bar, its parts drawn as a line that a neutron runs along
function introBar(e) {
  const m = (e.modes || {}).all || {};
  const label = `${catalogue.instruments[e.instrument].name} · Introduction`;
  const X = e.modular;
  if (X) {       // the introduction in modules (loki/experiments/introduction): the bar opens every module, the list
    // below it (all ticked) lets the student choose (her decision of 2026-12-02)
    const ps = X.modules.map((x) => x.progress || { status: "new" });
    const done = ps.every((x) => x.status === "done" || x.submitted), started = ps.some((x) => x.status !== "new");
    const pct = Math.round(ps.reduce((a, x) => a + (x.status === "done" || x.submitted ? 100 : x.pct || 0), 0) / ps.length);
    const total = X.modules.reduce((a, x) => a + modMin(x, modOptions(X, "intro").options), 0);
    const data = `data-exp="${esc(X.id)}" data-mods="${esc(X.modules.map((x) => x.id).join(","))}" data-opts="{}" data-label="${esc(label)}"`;
    return CV.introBar({
      instrument: e.instrument, duration: fmtMinutes(total), data,
      badge: !started ? ["start", "START HERE ›"] : ["cont", done ? "OPEN AGAIN ›" : "CONTINUE ›"], again: false,
      state: done ? "done ✓" : started ? `started · ${pct} %` : "",
    }).replace(/data-act="open"/g, 'data-act="module"');
  }
  const p = m.progress || { status: "new", text: "Not started", pct: 0 };
  return CV.introBar({
    instrument: e.instrument, duration: durOf(m),
    data: `data-dir="${esc(e.dir)}" data-mode="all" data-label="${esc(label)}"`,
    againData: `data-file="${esc(m.file || "")}" data-page="${m.open === "voila" ? 1 : 0}"`,
    badge: p.status === "new" ? ["start", "START HERE ›"] : ["cont", p.status === "done" ? "OPEN AGAIN ›" : "CONTINUE ›"],
    again: p.status !== "new",
    state: p.status === "done" ? "done ✓" : p.status === "started" ? `started · ${p.pct || 0} %` : "",
  });
}

// no grade yet: choose it (then it is in the menu of the account)
function gradePicker() {
  $("#requests").innerHTML = `<div class="req-empty"><h3>Choose your grade in the team</h3>
    <p>The requests, and the way you work on them, follow from it. You can change it at any time in the menu of your
      account (top right): your work at each grade is kept.</p>
    <div class="grade-pick">${["bsc", "msc", "beamtime"].map((k) => `<button type="button" data-level="${k}"><b>${esc(ROLES[k].grade)}</b>
      <span>${esc(ROLES[k].text)}</span></button>`).join("")}</div></div>`;
  $("#requests").querySelectorAll("[data-level]").forEach((b) => b.onclick = () => { pref("level", b.dataset.level); renderMenu(); renderCatalogue(); });
}

// the table of the requests (REF, FROM, REQUEST, STATUS); a click opens the briefing under the row. All are closed
// when the app opens: the one opened stays open while the app runs (not kept on this computer)
const openReq = {};
function renderTable(lvl) {
  const c = catalogue;
  const sel = openReq[`${instr}:${lvl}`];
  const openKey = cards.some((x) => x.key === sel) ? sel : null;
  const row = (x) => {
    const { e, s, p } = x;
    const t = s.thread || "instrument";
    const st = !x.live ? (e.status === "planned" ? "planned" : "off") : (p.submitted || p.status === "done") ? "done" : x.next ? "next" : p.status;
    const label = { planned: e.later ? "LATER" : "IN PREPARATION", off: "OTHER LEVEL", done: "ANSWERED", next: "NEXT",
                    started: `STARTED · ${p ? p.pct || 0 : 0} %` }[st] || "NEW";
    const vl = s.variant !== undefined && x.m && x.m.variants ? (x.m.variants[s.variant] || {}).label : "";
    const open = x.key === openKey;
    return CV.row({ key: x.key, thread: t, num: x.num, title: e.title, sub: vl, froms: s.froms,
      client: (c.threads[t] || {}).client || String(s.client || "").split(" · ")[0],
      status: [st, label], open, done: st === "done", dim: st === "planned", detail: open ? detail(x, lvl) : "" });
  };
  const prev = $("#r-scroll") ? $("#r-scroll").scrollTop : 0;
  $("#requests").className = "requests";
  $("#requests").innerHTML = CV.head(["REF", "FROM", "REQUEST", "STATUS"]) +
    `<div class="r-scroll" id="r-scroll">${cards.map(row).join("") || `<div class="req-empty"><p>No request on this instrument at this grade yet.</p></div>`}</div>`;
  $("#r-scroll").scrollTop = prev;
  $("#requests").querySelectorAll(".r-row").forEach((b) => b.onclick = () => {
    openReq[`${instr}:${lvl}`] = b.dataset.key === openKey ? null : b.dataset.key;
    renderTable(lvl);
  });
  const box = $("#requests").querySelector(".r-detail");
  if (box) box.querySelectorAll("[data-act]").forEach((b) => b.onclick = () => {
    // a request opened or started again: it stays open in the table, and becomes the next one (until submitted)
    if (b.dataset.act === "open" || b.dataset.act === "reset") { openReq[`${instr}:${lvl}`] = box.dataset.key; pref(`last:${instr}:${lvl}`, box.dataset.key); }
    act(b.dataset);
  });
}

// the briefing of one request: its mission, where the student is, the buttons
function detail(x, lvl) {
  const { e, s, m } = x;
  const mission = (m && m.mission) || s.mission || e.mission || e.question;
  if (e.status === "planned") return `<p class="b-mission">${esc(e.question)}</p>
    <div class="b-intel"><span><i>Technique</i>${esc(e.technique || "")}</span><span><i>Status</i>${e.later ? "Later" : "In preparation"}</span></div>`;
  if (!m) {          // no version at this level (a game: a guided page only)
    const other = Object.keys(e.modes || {})[0];
    const om = (e.modes || {})[other] || {};
    const label = `${catalogue.instruments[e.instrument].name} · ${short(e.title)} · ${LEVEL[other] || other}`;
    return `<div class="b-row"><div class="b-text"><p class="b-mission">${esc(mission)}</p>
      <div class="b-intel"><span><i>Format</i>${esc(om.label || "Guided page")}</span>${durSpan(om)}
        <span><i>Level</i>Only as a ${esc(LEVEL[other] || other)} page</span></div></div>
      <div class="b-acts"><button class="btn go" data-act="open" data-dir="${esc(e.dir)}" data-mode="${other}" data-label="${esc(label)}">Open ›</button></div></div>`;
  }
  const p = x.p;
  if (m.modular) {   // a request offered in modules only (modules_only in exercise.yml, twin_app.py): its modules
    const where = p.submitted ? `Submitted on ${esc(p.submitted)}` : p.status === "new" ? "" :
      esc(String(p.text || "").replace(/^Started /, "Started on "));
    const sheet = m.sheet ? `<button class="btn" data-act="sheet" data-dir="${esc(e.dir)}" data-k="${lvl}">Your proposal</button>` : "";
    return `<div class="b-row"><div class="b-text"><p class="b-mission">${esc(mission)}</p>${durSpan(m) ? `<div class="b-intel">${durSpan(m)}</div>` : ""}
      ${where ? `<span class="b-where">${where}</span>` : ""}</div>${sheet ? `<div class="b-acts">${sheet}</div>` : ""}</div>${modularBlock(e, lvl)}`;
  }
  const vlabel = s.variant !== undefined && m.variants ? (m.variants[s.variant] || {}).label : "";
  const short2 = vlabel ? " · " + vlabel.split(" (")[0].replace(/^The /, "") : "";
  const label = `${catalogue.instruments[e.instrument].name} · ${short(e.title)}${short2} · ${LEVEL[lvl] || lvl}`;
  const d = `data-dir="${esc(e.dir)}" data-mode="${lvl}" data-label="${esc(label)}"` +
            (s.variant !== undefined && m.variants ? ` data-variant="${s.variant}"` : "");
  const go = p.status === "new" ? "Start" : (p.status === "done" ? "Open again" : "Continue");
  let acts;
  if (lvl === "bsc") acts = `<button class="btn go" data-act="open" ${d}>${go} ›</button>`;
  else if (lvl === "msc") {
    const view = pref("mscview") === "clean" ? "clean" : "code";
    acts = `<button class="btn go" data-act="open" data-view="${view}" ${d}>${go} ›</button>`;
  } else acts = `<button class="btn go" data-act="open" data-what="analysis" ${d}>Starter notebook ›</button>
      <button class="btn" data-act="sheet" data-dir="${esc(e.dir)}" data-k="${lvl}">Your proposal</button>`;
  const again = p.status === "new" ? "" :
    `<button class="btn" data-act="reset" ${d} data-file="${esc(lvl === "beamtime" ? m.analysis || "" : m.file || "")}"
       data-page="${m.open === "voila" ? 1 : 0}" title="Your notebook, your answers and the state of this exercise are put aside: you start from the beginning. Your measurements stay.">Start again</button>`;
  const where = p.submitted ? `Submitted on ${esc(p.submitted)}` : p.status === "new" ? "" :
    esc(String(p.text || "").replace(/^Started /, "Started on "));
  return `<div class="b-row"><div class="b-text"><p class="b-mission">${esc(mission)}</p>${durSpan(m) ? `<div class="b-intel">${durSpan(m)}</div>` : ""}
    ${where ? `<span class="b-where">${where}</span>` : ""}</div>
    <div class="b-acts">${acts}${again}</div></div>${modularBlock(e, lvl)}`;
}

// ---- the modular version of a request (modules.py, experiments/README.md; "New: modules"): the experiment cut into
// modules of 15-30 min. The modules ticked (all by default) open in ONE page, each module a section of it (her request
// of 2026-12-01). A student gets the modules and options of their grade (grades: of experiment.yml); the teacher view
// shows every module and chooses the options (code level 1-3, measuring with the panel or NICOS, "Going further", the
// sample), kept on this computer. Every level is a Voila page (level 3: the student writes code in an editor of the
// page, code_editor.py, since 2026-12-02).
const fmtMinutes = (m) => m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? " " + String(m % 60).padStart(2, "0") : ""}`;
// the minutes of a module for the audience of the page and its Going further (modules.py: minutes_by, her request of
// 2026-12-08: a Master student is faster than a high-school one, Going further takes longer)
const modMin = (m, opt) => { const b = (m.minutes_by || {})[(opt && opt.audience) || "bsc"]; return b ? b[opt && opt.further ? 1 : 0] : m.minutes; };
function modOptions(X, lvl) {          // the options of the pages: the grade's, or those chosen in the teacher view
  const g = ((X.grades || {})[lvl] || {});
  if (lvl !== "all") return { modules: g.modules || X.modules.map((m) => m.id),
    options: Object.assign({ audience: ["bsc", "msc", "beamtime"].includes(lvl) ? lvl : "bsc" }, g.options || {}) };
  let o = {};
  try { o = JSON.parse(pref(`mod:${X.id}`) || "{}"); } catch (err) { /* */ }
  const options = { code: 1, measure: o.measure === "nicos" ? "nicos" : "panel", further: !!o.further,
    audience: ["hs", "bsc", "msc", "beamtime"].includes(o.audience) ? o.audience : "bsc" };
  // several samples: the student chooses among them (as outside the teacher view), unless one is given
  if (o.sample && X.samples.some((s) => s.id === o.sample)) options.samples = [o.sample];
  else if (X.samples.length > 1) options.samples = X.samples.map((s) => s.id);
  return { modules: X.modules.map((m) => m.id), options };
}
function modularBlock(e, lvl) {
  const X = e.modular;
  if (!X || !lvl) return "";
  if (lvl === "all" || lvl === "intro") return moduleTiles(e, lvl);
  const teacher = lvl === "all", sel = modOptions(X, lvl), mods = X.modules.filter((m) => sel.modules.includes(m.id));
  const total = mods.reduce((a, m) => a + modMin(m, sel.options), 0);
  const off = modOff[X.id] || new Set();             // the modules unticked (all ticked by default)
  const base = `${catalogue.instruments[X.instrument].name} · ${short(X.title)}`;
  const d = (m) => `data-exp="${esc(X.id)}" data-mod="${esc(m.id)}" data-label="${esc(`${base} · M${X.modules.indexOf(m) + 1}`)}"`;
  const lines = mods.map((m, k) => {
    const p = m.progress || { status: "new", text: "Not started" };
    const prog = p.submitted ? `Submitted on ${p.submitted}` : p.status === "new" ? "" : p.text || "";
    return `<div class="t-line mod-line${p.submitted || p.status === "done" ? " done" : ""}" data-k="module">
      <label class="mod-tick" title="Open this module in the page"><input type="checkbox" data-tick="${esc(m.id)}" data-n="${X.modules.indexOf(m) + 1}" data-min="${modMin(m, sel.options)}"${off.has(m.id) ? "" : " checked"}>
      <span class="lv-chip mod${p.status === "started" ? " started" : ""}${p.submitted || p.status === "done" ? " done" : ""}" title="${esc(m.level_name || "")}, about ${modMin(m, sel.options)} min">M${X.modules.indexOf(m) + 1}${user && user.teacher ? " " + modMin(m, sel.options) + "MIN" : ""}</span></label>
      <span class="t-what"><b>${esc(m.title)}</b><small title="${esc(goalOf(m))}">${esc(m.level_name)}${teacher ? "" : ` · module ${k + 1} of ${mods.length}`} · ${esc(goalOf(m))}</small>
        ${prog ? `<small class="t-prog">${esc(prog)}</small>` : ""}</span>
      <span class="t-acts">${p.status === "new" ? "" :
        `<button class="btn" data-act="modreset" ${d(m)} title="Your answers to this module and its state are put aside (kept, not deleted), and the sample is taken off: you mount it again. You choose whether your measurements stay.">Start again</button>`}</span></div>`;
  }).join("");
  const started = mods.some((m) => (m.progress || {}).status && m.progress.status !== "new");
  const goBtn = `<div class="mod-go"><button class="btn go" data-act="module" data-exp="${esc(X.id)}" data-base="${esc(base)}"
      data-opts="${esc(JSON.stringify(sel.options))}" data-all="${mods.length}" data-verb="${started ? "Continue" : teacher ? "Open" : "Start"}"></button>
    <span class="mod-sum"></span>${started ? `<button class="btn" data-act="modresetall" data-exp="${esc(X.id)}" data-label="${esc(base)}"
      title="Every module of this experiment from the beginning: your answers and their state are put aside (kept, not deleted), the sample is taken off. Your measurements stay.">Start all again</button>` : ""}</div>`;
  let opts = "";
  if (teacher) {
    const o = sel.options;
    opts = `<div class="mod-opts" data-exp="${esc(X.id)}">

      <label>Measure <select data-o="measure"><option value="panel"${o.measure === "panel" ? " selected" : ""}>panel of the page</option>
        <option value="nicos"${o.measure === "nicos" ? " selected" : ""}>NICOS</option></select></label>
      <label>Pace <select data-o="audience">${[["hs", "high school"], ["bsc", "Bachelor"], ["msc", "Master"], ["beamtime", "PhD, users"]].map(([v, t]) => `<option value="${v}"${o.audience === v ? " selected" : ""}>${t}</option>`).join("")}</select></label>
      <label><input type="checkbox" data-o="further"${o.further ? " checked" : ""}> Going further</label>
      ${X.samples.length > 1 ? `<label>Sample <select data-o="sample"><option value=""${o.samples && o.samples.length > 1 ? " selected" : ""}>The student chooses (${X.samples.length})</option>${X.samples.map((s) => `<option value="${esc(s.id)}"${o.samples && o.samples.length === 1 && o.samples[0] === s.id ? " selected" : ""}>${esc(s.label)}</option>`).join("")}</select></label>` : ""}</div>`;
  }
  const head = teacher ? `${X.modules.length} modules, ${fmtMinutes(total)} in all. Tick the ones to open (all by default): they open in one page, a section per module. A module can be done without the ones before it (a <b>So far</b> box recalls them, their data are measured for you if missing). The options below apply to the page you open here; a class sets its own (tab Classes).`
    : `The same request, cut into ${mods.length} modules${user && user.teacher ? ` (${fmtMinutes(total)})` : ""}. Tick the ones you want (all by default): they open in one page, a section per module; you may start at any of them.`;
  // folded by default, so that the briefing stays short and the other requests in view (her remark, 2026-11-27); it
  // stays open while the app runs once opened
  const open = modOpen.has(X.id);
  return `<details class="mod-block" data-exp="${esc(X.id)}"${open ? " open" : ""}><summary class="mod-head"><span class="new-tag">New: modules</span>
    <span><b>${mods.length} modules${user && user.teacher ? ` · ${fmtMinutes(total)}` : ""}</b> <span class="mod-more">${open ? "hide" : "show"} ›</span></span></summary>
    <p class="mod-note">${head}</p>${opts}<label class="mod-all" title="Tick or untick every module at once"><input type="checkbox" data-tickall${off.size ? "" : " checked"}> All modules</label><div class="t-lines">${lines}</div>${goBtn}</details>${beamtimeBlock(X, lvl)}`;
}
// the beamtime of an experiment made of modules (her request of 2026-12-08): the page of the free beamtime, on the
// proposal of the experiment, accepted and read-only, its sample mounted, no proposal coach (modules.beamtime_of,
// free_beamtime_page.accepted_proposal); for the Beamtime grade and the teacher
function beamtimeBlock(X, lvl) {
  const B = X.beamtime;
  if (!B || !(lvl === "beamtime" || lvl === "all")) return "";
  const label = `${catalogue.instruments[X.instrument].name} · ${B.proposal} · beamtime`;
  return `<div class="bt-block"><span class="new-tag">New: beamtime</span><span class="bt-txt"><b>Beamtime, proposal ${esc(B.proposal)}</b>
      <small>As a free beamtime, on the accepted proposal of this request: read it, the sample is mounted, the rest is yours.</small></span>
    <button class="btn go" data-act="file" data-file="${esc(B.page)}" data-kind="page" data-proposal="${esc(B.proposal)}"
      data-label="${esc(label)}">Open ›</button></div>`;
}
// the goal of a module, its texts "[[m3: if module 3 is in the page || if not]]" (module_page.py) read as when every
// module is in the page, the default (they showed raw in the catalogue, her screenshot of 2026-12-16)
const goalOf = (m) => String(m.goal || "").replace(/\[\[m\d+: ?([\s\S]*?) ?\|\| ?([\s\S]*?)\]\]/g, "$1");
const modOpen = new Set();
// experiment -> the modules unticked, kept on this computer (her request of 2026-12-16: the app remembers the last
// modules ticked and keeps the same selection; all ticked the first time)
const modOff = new Proxy({}, { get: (_, exp) => { try { const v = JSON.parse(pref(`ticks:${String(exp)}`) || "null"); return Array.isArray(v) ? new Set(v) : undefined; } catch { return undefined; } },
                               set: (_, exp, v) => { pref(`ticks:${String(exp)}`, JSON.stringify([...v])); return true; } });
// the Open button of a modular request follows the modules ticked: their list, the label of the tab, the minutes
function modSync(block) {
  const b = block.querySelector('.mod-go [data-act="module"]');
  if (!b) return;
  const ticks = [...block.querySelectorAll("input[data-tick]")], on = ticks.filter((i) => i.checked);
  const all = block.querySelector("input[data-tickall]");      // (her request of 2026-12-08: tick or untick all)
  if (all) { all.checked = on.length === ticks.length; all.indeterminate = on.length > 0 && on.length < ticks.length; }
  modOff[block.dataset.exp] = new Set(ticks.filter((i) => !i.checked).map((i) => i.dataset.tick));
  // a tile unticked is grayed at once, not only when the window is drawn again (her question of 2026-12-16: tiles
  // unticked earlier turned gray on "Start again")
  ticks.forEach((i) => { const t = i.closest(".mw-tile"); if (t) t.classList.toggle("off", !i.checked); });
  b.dataset.mods = on.map((i) => i.dataset.tick).join(",");
  b.dataset.label = `${b.dataset.base} · ${on.length === ticks.length ? (ticks.length > 1 ? "all modules" : "M" + on[0].dataset.n) : on.map((i) => "M" + i.dataset.n).join(" ")}`;
  b.disabled = !on.length;
  b.textContent = `${b.dataset.verb} ${on.length === ticks.length && on.length > 1 ? `the ${on.length} modules` : `${on.length} module${on.length > 1 ? "s" : ""}`} ›`;
  const sum = block.querySelector(".mod-sum");
  if (sum) sum.textContent = on.length ? `in one page, about ${fmtMinutes(on.reduce((a, i) => a + Number(i.dataset.min), 0))}` : "tick at least one module";
}
document.addEventListener("change", (e) => {
  const i = e.target;
  if (i.matches && i.matches("input[data-tickall]")) {
    const b = i.closest(".mod-block");
    b.querySelectorAll("input[data-tick]").forEach((t) => { t.checked = i.checked; });
    modSync(b);
  } else if (i.matches && i.matches("input[data-tick]")) modSync(i.closest(".mod-block"));
});
// (a block drawn again: its button follows its ticks at once)
new MutationObserver(() => document.querySelectorAll(".mod-block").forEach((b) => {
  const g = b.querySelector('.mod-go [data-act="module"]');
  if (g && !g.dataset.mods && !g.dataset.synced) { g.dataset.synced = "1"; modSync(b); }
})).observe(document.body, { childList: true, subtree: true });
document.addEventListener("toggle", (e) => {           // (toggle does not bubble: caught on its way down)
  const d = e.target;
  if (!(d.matches && d.matches("details.mod-block"))) return;
  if (d.open) modOpen.add(d.dataset.exp); else modOpen.delete(d.dataset.exp);
  const m = d.querySelector(".mod-more"); if (m) m.textContent = d.open ? "hide ›" : "show ›";
}, true);

// ---- the teacher view ("All levels", mockup C of 2026-11-26): the students' table, each request with the chips of
// its levels (and their durations); a click opens one line per level with its ways in. Above the table, the levels
// shown (chips and lines): all, BSc, MSc or beamtime.
const CHIP = { bsc: "BSC", msc: "MSC", beamtime: "BT" };
const GRADE_OF = { bsc: "Trainee", msc: "Method scientist", beamtime: "Lead scientist" };
function durShort(d) {            // "2 hours" -> "2H", "1 day" -> "1D", "about 45 min" -> "45MIN"
  const m = /(\d+(?:[.,]\d+)?)\s*(hour|hr|h|day|d|min)/i.exec(d || "");
  return m ? m[1] + ({ hour: "H", hr: "H", h: "H", day: "D", d: "D", min: "MIN" })[m[2].toLowerCase()] : "";
}
function renderTeacher(rest) {
  const c = catalogue;
  const shown = (k) => k !== "all";       // every level (no filter of the levels: her remark of 2026-12-16)
  $("#req-filter").innerHTML = "";
  // one row per exercise, numbered along the thread of its first client (as the students' table)
  const rows = rest.map((e) => {
    const all = Array.isArray(e.story) ? e.story : e.story ? [e.story] : [];
    const st = all[0];
    return { e, t: (st && st.thread) || "instrument", client: st && st.client, froms: fromsOf(all), key: e.dir || "planned:" + e.title };
  });
  for (const t of Object.keys(PREFIX)) rows.filter((r) => r.t === t).forEach((r, i) => { r.num = i + 1; });
  const chip = (k, m) => {
    const p = m.progress || {};
    const done = p.submitted || p.status === "done";
    return `<span class="lv-chip ${k}${p.status === "started" ? " started" : ""}${done ? " done" : ""}" title="${esc(GRADE_OF[k] || k)}${m.duration ? ", " + esc(m.duration) : ""}${p.text ? " · " + esc(p.text) : ""}">${CHIP[k] || esc(k)}${durShort(m.duration) ? " " + durShort(m.duration) : ""}${done ? " ✓" : ""}</span>`;
  };
  const html = rows.map((r) => {
    const { e } = r, planned = e.status === "planned";
    const modes = Object.entries(e.modes || {}).filter(([k, m]) => shown(k) && !m.modular);   // (modules only: the chip below)
    const X = e.modular;          // the modular version (modules.py): one chip, its modules
    const modChip = X ? (() => {
      const ps = X.modules.map((m) => m.progress || {}), done = ps.filter((p) => p.submitted || p.status === "done").length;
      const mins = X.modules.reduce((a, m) => a + modMin(m, modOptions(X, "all").options), 0);
      return `<span class="lv-chip mod${ps.some((p) => p.status !== "new") ? " started" : ""}${done === ps.length ? " done" : ""}" title="New: the experiment in ${X.modules.length} modules (${fmtMinutes(mins)}), ${done} done">NEW · ${X.modules.length} MODULES</span>`;
    })() : "";
    const last = planned ? `<span class="r-st">${e.later ? "LATER" : "IN PREPARATION"}</span>`
      : `<span class="lv-chips">${modes.map(([k, m]) => chip(k, m)).join("") + modChip || '<span class="lv-none">not at this level</span>'}</span>`;
    return CV.row({ key: r.key, thread: r.t, num: r.num, refSub: e.number !== undefined ? `Ex. ${e.number}` : "", froms: r.froms,
      client: (c.threads[r.t] || {}).client || String(r.client || "").split(" · ")[0], title: e.title, sub: e.technique,
      statusHtml: last, open: false, dim: planned || (!modes.length && !X), detail: "" });
  }).join("");
  const prev = $("#r-scroll") ? $("#r-scroll").scrollTop : 0;
  $("#requests").className = "requests teacher";
  $("#requests").innerHTML = CV.head(["REF", "FROM", "REQUEST", "LEVELS"]) + `<div class="r-scroll" id="r-scroll">${html}</div>`;
  $("#r-scroll").scrollTop = prev;
  // a click on a request opens its window: everything about it (her request of 2026-12-16)
  $("#requests").querySelectorAll(".r-row").forEach((b) => b.onclick = () => {
    const r = rows.find((x) => x.key === b.dataset.key);
    // (built again from the catalogue of the moment: a module started again, the window shows it)
    if (r) openWindow(() => requestHtml({ ...r, e: catalogue.exercises.find((x) => (x.dir || "planned:" + x.title) === r.key) || r.e }, shown));
  });
}

// ---- the window of a request, or of the introduction (her request of 2026-12-16): everything about it over the
// catalogue, its modules as tiles, the options of their page, its other ways in
function requestHtml(r, shown) {
  const e = r.e, c = catalogue, t = PREFIX[r.t] ? r.t : "instrument";
  const modes = Object.entries(e.modes || {}).filter(([k, m]) => shown(k) && !m.modular);
  const client = (c.threads[r.t] || {}).client || String(r.client || "").split(" · ")[0];
  return `<div class="mw-who">${vig(t, true)}<b>${esc(client)}</b><span class="mw-ref ${t}-fg">${PREFIX[t]}-${String(r.num).padStart(2, "0")}</span>${e.number !== undefined ? `<span>Ex. ${e.number}</span>` : ""}</div>
    <h2 class="mw-title">${esc(e.title)}</h2><div class="mw-tech">${esc(e.technique || "")}</div>
    <div class="mw-body">${teacherDetail(e, modes, !!e.modular)}</div>`;
}
function introHtml(e) {
  return `<div class="mw-who"><b>${esc(catalogue.instruments[e.instrument].name)}</b><span>Introduction</span></div>
    <h2 class="mw-title">${esc(e.title || "How the instrument works")}</h2>
    <div class="mw-body">${modularBlock(e, "intro")}</div>`;
}
let mwDlg = null, mwDraw = null;
function openWindow(build) {
  if (!mwDlg) {
    mwDlg = document.createElement("dialog");
    mwDlg.className = "mw-dlg";
    document.body.append(mwDlg);
    mwDlg.addEventListener("click", (ev) => { if (ev.target === mwDlg) mwDlg.close(); });     // a click beside it
    mwDlg.addEventListener("close", () => { mwDraw = null; });
  }
  mwDraw = () => {
    const top = mwDlg.scrollTop;
    mwDlg.innerHTML = `<button type="button" class="mw-x" aria-label="Close">✕</button><div class="mw-dc">${build()}</div>`;
    mwDlg.scrollTop = top;
    mwDlg.querySelector(".mw-x").onclick = () => mwDlg.close();
    mwDlg.querySelectorAll("[data-act]").forEach((b) => b.onclick = () => {
      const pick = b.closest(".t-line") && b.closest(".t-line").querySelector(".variant-pick");
      const stay = /reset|sheet/.test(b.dataset.act);
      if (!stay) mwDlg.close();
      Promise.resolve(act(pick ? { ...b.dataset, variant: pick.value } : b.dataset)).then(() => { if (stay && mwDraw && mwDlg.open) mwDraw(); });
    });
    // the options of the page of the modules: kept on this computer, the window follows them
    mwDlg.querySelectorAll(".mod-opts [data-o]").forEach((i) => i.onchange = () => {
      const box = i.closest(".mod-opts"), o = {};
      box.querySelectorAll("[data-o]").forEach((x) => {
        if (x.type === "radio" && !x.checked) return;
        o[x.dataset.o] = x.type === "checkbox" ? x.checked : x.dataset.o === "further" ? x.value === "on" : x.value;
      });
      pref(`mod:${box.dataset.exp}`, JSON.stringify(o));
      mwDraw();
      renderCatalogue();
    });
  };
  mwDraw();
  if (!mwDlg.open) { mwDlg.showModal(); mwDlg.scrollTop = 0; }
}
// the modules of an experiment in its window: a tile each (number, title, difficulty and minutes, state, goal, "in
// the page", Open/Continue), the options of the page above them (teacher), the button of the page under them, then
// its other way in (the beamtime), under a separator
function moduleTiles(e, lvl) {
  const X = e.modular;
  const teacher = lvl === "all", sel = modOptions(X, lvl), mods = X.modules.filter((m) => sel.modules.includes(m.id));
  const total = mods.reduce((a, m) => a + modMin(m, sel.options), 0);
  const off = modOff[X.id] || new Set();
  const base = `${catalogue.instruments[X.instrument].name} · ${short(X.title)}`;
  const opts = esc(JSON.stringify(sel.options));
  const tiles = mods.map((m) => {
    const n = X.modules.indexOf(m) + 1, p = m.progress || { status: "new" };
    const done = p.submitted || p.status === "done", started = p.status && p.status !== "new";
    const pct = done ? 100 : p.pct || 0;
    const state = done ? `<span class="mw-state dn">Done ✓</span>` : started ? `<span class="mw-state st">Started${pct ? " · " + pct + " %" : ""}</span>` : "";
    const d = `data-exp="${esc(X.id)}" data-mod="${esc(m.id)}" data-label="${esc(`${base} · M${n}`)}"`;
    return `<div class="mw-tile${off.has(m.id) ? " off" : ""}">
      <div class="mw-th"><span class="mw-n">${n}</span><div><div class="mw-tt">${esc(m.title)}</div>
        <div class="mw-meta">${esc(m.level_name || "")} · ${modMin(m, sel.options)} min ${state}</div></div></div>
      <div class="mw-goal">${esc(goalOf(m))}</div>${started ? `<div class="mw-bar"><i style="width:${pct}%"></i></div>` : ""}
      <div class="mw-foot"><label class="mw-pick" title="Open this module with the others ticked, in one page"><input type="checkbox" data-tick="${esc(m.id)}" data-n="${n}" data-min="${modMin(m, sel.options)}"${off.has(m.id) ? "" : " checked"}> in the page</label>
        <span style="margin-left:auto"></span>${started ? `<button class="btn sm" data-act="modreset" ${d} title="Your answers to this module and its state are put aside (kept, not deleted), and the sample is taken off: you mount it again. You choose whether your measurements stay.">Start again</button>` : ""}
        <button class="btn go sm" data-act="module" ${d} data-mods="${esc(m.id)}" data-opts="${opts}">${started ? "Continue" : "Open"} ›</button></div></div>`;
  }).join("");
  const started = mods.some((m) => (m.progress || {}).status && m.progress.status !== "new");
  const goBtn = `<div class="mod-go mw-go"><button class="btn go" data-act="module" data-exp="${esc(X.id)}" data-base="${esc(base)}"
      data-opts="${opts}" data-all="${mods.length}" data-verb="${started ? "Continue" : teacher ? "Open" : "Start"}"></button>
    <span class="mod-sum"></span>${started ? `<button class="btn" style="margin-left:auto" data-act="modresetall" data-exp="${esc(X.id)}" data-label="${esc(base)}"
      title="Every module of this experiment from the beginning: your answers and their state are put aside (kept, not deleted), the sample is taken off. Your measurements stay.">Start all again</button>` : ""}</div>`;
  let optsHtml = "";
  if (teacher) {
    const o = sel.options;
    // every choice a row of equal buttons, every card the same width (her remarks of 2026-12-16)
    const seg = (key, items, cur) => `<div class="mw-seg">${items.map(([v, t]) => `<label><input type="radio" name="${esc(X.id)}-${key}" data-o="${key}" value="${v}"${cur === v ? " checked" : ""}><span>${t}</span></label>`).join("")}</div>`;
    const one = o.samples && o.samples.length === 1 ? o.samples[0] : "";
    optsHtml = `<div class="mod-opts mw-opts" data-exp="${esc(X.id)}">
      <div class="mw-oh"><b>Options for this page</b><span>A class sets its own, in the tab Classes.</span></div>
      <div class="mw-ocards">
        <div class="mw-oc"><div class="mw-ot">Students measure with</div>${seg("measure", [["panel", "The panel of the page"], ["nicos", "NICOS"]], o.measure)}
          <div class="mw-oi">The panel in each module, or the control software of ESS.</div></div>
        <div class="mw-oc"><div class="mw-ot">Durations for</div>${seg("audience", [["hs", "High school"], ["bsc", "Bachelor"], ["msc", "Master"], ["beamtime", "PhD"]], o.audience)}
          <div class="mw-oi">Only the times shown change; the content stays the same.</div></div>
        <div class="mw-oc"><div class="mw-ot">Going further</div><label class="mw-sw"><input type="checkbox" data-o="further"${o.further ? " checked" : ""}><span class="mw-swk"></span><span>${o.further ? "On" : "Off"}</span></label>
          <div class="mw-oi">Extra questions at the end of each module, 5 min each.</div></div>
        ${X.samples.length > 1 ? `<div class="mw-oc"><div class="mw-ot">Sample</div>${seg("sample", [["", "The student chooses"]].concat(X.samples.map((x) => [x.id, x.label])), one)}
          <div class="mw-oi">One for everyone, or chosen at the start of the page.</div></div>` : ""}
      </div></div>`;
  }
  const bt = beamtimeBlock(X, lvl);
  // a class with the beamtime and no module (her remark of 2026-12-17): the beamtime alone, not "another way in"
  if (!mods.length && bt) return `<div class="mw-other mw-only"><div class="mw-sec"><b>The beamtime</b></div>${bt}</div>`;
  return `<div class="mod-block mw-mods" data-exp="${esc(X.id)}">
    <div class="mw-sec"><b>${mods.length} modules · ${fmtMinutes(total)}</b><span class="mw-note">one page, a section per module; each can be done alone: a <b>So far</b> box recalls the ones before it</span></div>
    ${optsHtml}<div class="mw-tiles">${tiles}</div>${goBtn}</div>
    ${bt ? `<div class="mw-other"><div class="mw-sec"><b>Other way in</b></div>${bt}</div>` : ""}`;
}
// the lines of one request in the teacher view: one per level shown, its format, progress, sample and buttons
function teacherDetail(e, modes, withModules) {
  if (e.status === "planned") return `<p class="b-mission">${esc(e.question)}</p>
    <div class="b-intel">${e.sample ? `<span><i>Sample</i>${esc(e.sample)}</span>` : ""}<span><i>Technique</i>${esc(e.technique || "")}</span>
      <span><i>Status</i>${e.later ? "Later" : "In preparation"}</span></div>`;
  const lines = modes.map(([k, m]) => {
    const p = m.progress || { status: "new", text: "Not started", pct: 0 };
    const label = `${catalogue.instruments[e.instrument].name} · ${short(e.title)} · ${LEVEL[k] || k}`;
    const d = `data-dir="${esc(e.dir)}" data-mode="${k}" data-label="${esc(label)}"`;
    let acts;
    if (k === "bsc") acts = `<button class="btn go" data-act="open" ${d}>Open ›</button>`;
    else if (k === "msc") acts = `<button class="btn go" data-act="open" data-view="code" ${d} title="The code of each step is shown (and locked)">With code</button>
      <button class="btn go" data-act="open" data-view="clean" ${d} title="As a page of the BSc level: text, widgets and plots, no code">Without code</button>`;
    else acts = `<button class="btn" data-act="sheet" data-dir="${esc(e.dir)}" data-k="${k}">Proposal</button>
      <button class="btn go" data-act="open" data-what="analysis" ${d}>Notebook ›</button>`;
    const again = p.status === "new" ? "" :
      `<button class="btn" data-act="reset" ${d} data-file="${esc(k === "beamtime" ? m.analysis || "" : m.file || "")}"
         data-page="${m.open === "voila" ? 1 : 0}" title="Put aside the notebook, the answers and the state of this exercise at this level">Start again</button>`;
    // (one_request: the student chooses at the start of the page, as the teacher may; or one sample at once)
    const variants = m.variants && k !== "beamtime" ? `<label class="variant">Sample <select class="variant-pick">${
      (e.one_request ? `<option value="">Chosen at the start of the page</option>` : "") +
      m.variants.map((v, n) => `<option value="${n}">${esc(v.label)}</option>`).join("")}</select></label>` : "";
    return `<div class="t-line" data-k="${k}">
      <span class="lv-chip ${k}">${CHIP[k] || esc(k)}${durShort(m.duration) ? " " + durShort(m.duration) : ""}</span>
      <span class="t-what"><b>${esc(GRADE_OF[k] || k)}</b> · ${esc(m.label || "")}<small title="${esc(m.what || "")}">${esc(m.what || "")}</small>
        ${p.status !== "new" ? `<small class="t-prog">${esc(p.submitted ? "Submitted on " + p.submitted : p.text || "")}</small>` : ""}</span>
      <span class="t-acts">${variants}${acts}${again}</span></div>`;
  }).join("");
  return `${e.mission ? `<p class="b-mission">${esc(e.mission)}</p>` : ""}${lines ? `<div class="t-lines">${lines}</div>` : ""}` +
    (withModules ? modularBlock(e, "all") : "");
}

function renderFree(lvl) {
  const c = catalogue;
  const I = c.instruments[instr];
  const free = (lvl === "beamtime" || lvl === "all") ? c.free[instr] : null;
  // each free beamtime is a new proposal of the twin's user office (user_office.py); a real proposal can be imported
  const mine = (c.proposals || {})[instr] || [];
  // the free beamtime opens as a page without code (Voila, ?proposal=<number>); the starter notebook stays, with code
  const page = free ? (c.free_page || {})[instr] : null;
  const rows = mine.map((p) => `<li><span class="pid">${esc(p.id)}</span><span class="pt">${esc(p.title)}</span>
      <span class="pk">${p.kind === "imported" ? "imported" : "free"} · ${esc((p.created || "").slice(0, 10))}</span>
      <button class="ib-badge cont" data-act="file" data-file="${esc(page || free)}" data-kind="${page ? "page" : "notebook"}" data-proposal="${esc(p.id)}"
        data-label="${esc(I.name)} · ${esc(p.id)}">CONTINUE ›</button>
      <button class="ib-badge again2 del" data-act="delprop" data-proposal="${esc(p.id)}" data-title="${esc(p.title)}"
        title="Delete this proposal">DELETE</button></li>`).join("");
  $("#free").classList.toggle("hidden", !free);
  $("#free").innerHTML = free ? `<div class="fb-head"><span class="ib-txt"><b>Free beamtime</b>
        <span>your own question and samples, as in a real beamtime at ESS</span></span>
      <span class="ib-acts"><button class="ib-badge cont" data-act="newfree" title="A new proposal of the twin's user office: its own number and data folder, found in NICOS with Find my proposal">NEW FREE BEAMTIME ›</button>
        <button class="ib-badge again2" data-act="import" title="Your real proposal (e.g. at ESS), to try it on the twin: same number, same data folder">IMPORT A PROPOSAL</button></span></div>
    ${rows ? `<ul class="props">${rows}</ul>` : ""}` : "";
  $("#free").querySelectorAll("[data-act]").forEach((b) => b.onclick = () => act(b.dataset));
  fitFree();
}
// the free beamtime gives way to the requests when the column is full (style.css), but never below its head and about
// three proposals (or its whole content, when shorter)
function fitFree() {
  const box = $("#free"), head = box.querySelector(".fb-head"), list = box.querySelector(".props");
  box.style.minHeight = "";
  if (!head || box.classList.contains("hidden")) return;
  const pad = box.offsetHeight - box.clientHeight + parseFloat(getComputedStyle(box).paddingTop) + parseFloat(getComputedStyle(box).paddingBottom);
  const rows = list ? Math.min(list.scrollHeight, 100) + 8 : 0;
  box.style.minHeight = Math.ceil(head.offsetHeight + rows + pad) + "px";
}
window.addEventListener("resize", () => fitFree());

// the title of a request, short enough for a tab; FULL keeps the whole title for the loading screen (fullLabel)
const FULL = new Map();
function short(title) {
  const t = title.replace(/\?$/, "").replace(/^How (far apart are|big are) /, "").replace(/ \(game\)$/, "").replace(/^Introduction to .*/, "Introduction");
  const s = t.length > 28 ? t.slice(0, 27) + "…" : t;
  if (s !== title) FULL.set(s, title);
  return s;
}
function fullLabel(label) { return label.split(" · ").map((p) => FULL.get(p) || p).join(" · "); }

async function act(d) {
  try {
    if (d.act === "open") {
      const r = await T.api("POST", "/twin/open", { dir: d.dir, mode: d.mode, what: d.what || "file",
                                                     variant: d.variant ?? "" });
      const clean = d.mode === "msc" && (d.what || "file") === "file" && d.view === "clean";
      openTab(r.url, r.kind, d.what === "analysis" ? d.label.replace(/Beamtime$/, "Beamtime notebook") : d.label, { clean });
    } else if (d.act === "module") {        // a module of a modular experiment (modules.py): its page (Voila)
      const options = JSON.parse(d.opts || "{}");
      // the loading screen at once, while the server builds the page of this choice (modules, sample, options): no
      // blank wait between the click and the tab (her request of 2026-12-02); the tab's own cover takes over
      const pre = document.createElement("div");
      pre.style.zIndex = "50";
      const stopPre = window.CatalogueView.loadingCover(pre, { title: fullLabel(d.label), instrument: /^loki\//.test(d.exp) ? "loki" : "odin" });
      $("#stage").append(pre);
      try {
        const r = await T.api("POST", "/twin/open", { experiment: d.exp, module: d.mod, modules: (d.mods || "").split(",").filter(Boolean), options });
        openTab(r.url, r.kind, d.label);
      } finally { stopPre(); pre.remove(); }
    } else if (d.act === "modresetall") {   // every module at once (her request of 2026-12-07)
      if (!confirm(`Start every module of "${d.label}" again?

Your answers to all its modules are put aside (kept in a folder, ` +
                   "not deleted) and you start the whole page from the beginning.")) return;
      const files = askFiles();
      for (const k of [...tabs.keys()]) if (k.includes(`/${d.exp}/`) || k.includes(`_${d.exp.split("/").pop()}/`)) closeTab(k, { save: false });
      await new Promise((r) => setTimeout(r, 800));
      const r = await T.api("POST", "/twin/reset", { experiment: d.exp, all: true, measurements: files });
      toast((r.put_aside && r.put_aside.length ? `Started again from the beginning. Your previous answers are kept in ${r.folder}.` : "Started again from the beginning.") + filesSaid(r), 9000);
      loadCatalogue();
    } else if (d.act === "modreset") {
      if (!confirm(`Start "${d.label}" again?\n\nYour answers to this module are put aside (kept in a folder, not deleted) and ` +
                   "you start it from the beginning. The sample mounted stays.")) return;
      const files = askFiles();
      for (const k of [...tabs.keys()]) if (k.includes(`/${d.mod}.ipynb`) && (k.includes(d.exp) || k.includes(`_${d.exp.split("/").pop()}/`))) closeTab(k, { save: false });
      await new Promise((r) => setTimeout(r, 800));
      const r = await T.api("POST", "/twin/reset", { experiment: d.exp, module: d.mod, measurements: files });
      toast((r.put_aside && r.put_aside.length ? `Started again. Your previous answers are kept in ${r.folder}.` : "Started again.") + filesSaid(r), 9000);
      loadCatalogue();
    } else if (d.act === "file") {
      const r = await T.api("POST", "/twin/open", { file: d.file, kind: d.kind, proposal: d.proposal || "" });
      openTab(r.url, r.kind, d.label);
    } else if (d.act === "newfree" || d.act === "import") {
      const p = await askProposal(d.act === "import");
      if (!p) return;
      const I = catalogue.instruments[instr];
      toast(`Proposal ${p.id} is in the user office: in NICOS, tab Experiment, Find my proposal, choose it, Apply.`, 9000);
      const page = (catalogue.free_page || {})[instr];
      const r = await T.api("POST", "/twin/open", { file: page || catalogue.free[instr], kind: page ? "page" : "notebook",
                                                     proposal: p.id, sample: d.sample || "" });
      openTab(r.url, r.kind, `${I.name} · ${p.id}`);
      loadCatalogue();
    } else if (d.act === "delprop") {
      if (!confirm(`Delete proposal ${d.proposal}, "${d.title}"?

NICOS will no longer list it. Its notebook is put ` +
                   `aside (kept in a folder, not deleted) and your measured files stay.`)) return;
      // its tab is closed first, without saving (otherwise the notebook would be written again)
      const f = catalogue.free[instr];
      const url = `/notebooks/work/${user.id}/${instr}_free_beamtime_${d.proposal}/${f.split("/").pop()}`;
      if (tabs.has(url)) closeTab(url, { save: false });
      const pg = (catalogue.free_page || {})[instr];
      if (pg) for (const k of [...tabs.keys()]) if (k === `/voila/render/${pg}?proposal=${d.proposal}`) closeTab(k, { save: false });
      await new Promise((r) => setTimeout(r, 800));
      await T.api("DELETE", `/twin/proposal?id=${encodeURIComponent(d.proposal)}`);
      toast(`Proposal ${d.proposal} deleted.`, 6000);
      loadCatalogue();
    } else if (d.act === "nicos") {
      const r = await T.api("POST", "/twin/nicos", { instrument: d.instr });
      const name = catalogue.instruments[d.instr].name;
      if (r.where === "remote") openTab(r.url, "desktop", `NICOS · ${name}`);
      else if (r.already) toast(`NICOS is already open: its window is on your desktop (one instrument at a time).`, 8000);
      else followNicosLaunch(name);
    } else if (d.act === "reset") {
      const what = d.page === "1" ? "your answers to the questions" : "your notebook and your answers";
      if (!confirm(`Start "${d.label}" again?\n\n${what[0].toUpperCase() + what.slice(1)} are put aside (kept in a ` +
                   `folder, not deleted) and you start from the beginning. Your measurements stay.`)) return;
      // its tab is closed first, without saving (otherwise the old notebook would be written again)
      const url = d.page === "1" ? `/voila/render/${d.file}`
        : `/notebooks/work/${user.id}/${d.dir.split("/")[0]}_${d.dir.split("/").pop()}/${d.file.split("/").pop()}`;
      if (tabs.has(url)) closeTab(url, { save: false });
      await new Promise((r) => setTimeout(r, 800));
      const r = await T.api("POST", "/twin/reset", { dir: d.dir, mode: d.mode });
      toast(r.put_aside && r.put_aside.length ? `Started again. Your previous work is kept in ${r.folder}.` : "Started again.", 8000);
      loadCatalogue();
    } else if (d.act === "sheet") {
      const e = catalogue.exercises.find((x) => x.dir === d.dir);
      $("#sheet .sheet-body").innerHTML = e.modes[d.k].sheet || "";
      $("#sheet").showModal();
    }
  } catch (e) {
    toast("Could not open: " + (e.message || e), 8000);
  }
}

// a new free beamtime (its question) or an imported proposal (number, title, samples): the twin's user office
function askProposal(imported) {
  const dlg = $("#proposal");
  dlg.querySelector("h2").textContent = imported ? "Import a proposal" : "New free beamtime";
  dlg.querySelectorAll(".only-import").forEach((e) => e.classList.toggle("hidden", !imported));
  $("#p-title-label").textContent = imported ? "Title of the proposal" : "Your question";
  $("#p-title").value = ""; $("#p-id").value = ""; $("#p-samples").value = ""; $("#p-error").textContent = "";
  if (!imported) {        // a free beamtime: the first free number, which the student may change
    T.api("GET", "/twin/proposal").then((r) => { if (!$("#p-id").value) $("#p-id").value = r.next; }).catch(() => {});
  }
  dlg.showModal();
  return new Promise((resolve) => {
    $("#p-cancel").onclick = () => { dlg.close(); resolve(null); };
    $("#p-form").onsubmit = async (ev) => {
      ev.preventDefault();
      const samples = $("#p-samples").value.split("\n").map((l) => l.trim()).filter(Boolean)
        .map((l) => { const [name, formula] = l.split(";"); return { name: name.trim(), formula: (formula || "").trim() }; });
      try {
        const p = await T.api("POST", "/twin/proposal", { instrument: instr, kind: imported ? "imported" : "free",
          title: $("#p-title").value, proposal: $("#p-id").value, samples });
        dlg.close(); resolve(p);
      } catch (e) {
        const m = /"error": "([^"]*)"/.exec(String(e.message || e));
        $("#p-error").textContent = m ? m[1] : String(e.message || e);
      }
    };
  });
}

// ------------------------------------------------------------------ tabs
function activate(key) {
  activeKey = key;
  $("#tab-cat").classList.toggle("on", key === "cat");
  $("#pane-cat").classList.toggle("on", key === "cat");
  $("#tab-classes").classList.toggle("on", key === "classes");
  $("#pane-classes").classList.toggle("on", key === "classes");
  if (window.Classes) { if (key === "classes") window.Classes.show(); else window.Classes.hide(); }
  for (const [k, t] of tabs) {
    t.btn.classList.toggle("on", k === key);
    t.pane.classList.toggle("on", k === key);
  }
  const t = tabs.get(key);
  if (t) t.btn.scrollIntoView({ block: "nearest", inline: "nearest" });     // (many tabs: the active one stays in view)
  document.body.classList.toggle("tt-away", key !== "cat");   // (the invitation of the tour waits while another tab is shown)
  $("#tour-btn").classList.toggle("hidden", key !== "cat");     // the Tour button: on the catalogue only (her remark, 2026-11-27)
  $("#save").classList.toggle("hidden", !(t && t.kind === "notebook"));
  $("#saved").textContent = !t ? "" : t.kind === "notebook" ? (t.savedAt ? `Saved ${t.savedAt}` : "") :
    t.kind === "page" ? "Your answers are saved as you go" : "";
  if (key === "cat" && user) loadCatalogue();
}
$("#tab-cat").onclick = () => activate("cat");
$("#tab-classes").onclick = () => activate("classes");

// MSc "Without code": the notebook shown as a page of the BSc level (clean_view.js: no header, menus or
// toolbar, outputs only, cells not selectable, a button "Update the analysis with my new files"); the choice can change while the tab is open
async function applyView(t) {
  if (t.kind !== "notebook" || (!t.clean && !t.cleanApplied)) return;     // with code: nothing to change
  t.cleanApplied = true;
  const cleanViewJs = "window.__twinCleanView = " + window.__twinCleanView.toString();   // (clean_view.js, loaded here)
  // the app of the notebook is ready only after a while: try again for up to a minute
  for (let k = 0; k < 60; k++) {
    const r = await t.view.executeJavaScript(`${cleanViewJs}; window.__twinCleanView(${!!t.clean})`).catch(() => "error");
    if (r !== "no app" && r !== "error") return;
    await new Promise((res) => setTimeout(res, 1000));
  }
}

function openTab(url, kind, label, { clean = false } = {}) {
  // (NICOS: one tab per instrument; a free beamtime page: one tab per proposal)
  const key = url.split("?")[0] + (url.includes("instrument=") ? "?" + url.split("?")[1]
    : url.includes("proposal=") ? "?proposal=" + new URLSearchParams(url.split("?")[1]).get("proposal") : "");
  if (tabs.has(key)) {
    const t = tabs.get(key);
    if (t.kind === "notebook" && t.clean !== clean) { t.clean = clean; applyView(t); }
    activate(key);
    return;
  }
  const btn = document.createElement("button");
  btn.className = "tab";
  btn.title = fullLabel(label);
  btn.innerHTML = `<span class="dot loading"></span><span class="lbl">${esc(label)}</span><span class="x" role="button" aria-label="Close ${esc(label)}">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"></path></svg></span>`;
  const pane = document.createElement("section");
  pane.className = "pane";
  const view = document.createElement("webview");
  view.setAttribute("partition", "persist:twins");
  view.setAttribute("allowpopups", "");
  view.src = server.base + withLang(url) + (url.includes("?") || lang() !== "en" ? "&" : "?") + "token=" + server.token;
  // the loading screen, the same as on the class page (CatalogueView.loadingCover, catalogue_view.js)
  const cover = document.createElement("div");
  const instrument = (/\bloki\b|LoKI/i.exec(url + " " + label) ? "loki" : /odin/i.test(url + " " + label) ? "odin" : "");
  const stopCover = window.CatalogueView.loadingCover(cover, { title: fullLabel(label), instrument });
  pane.append(view, cover);
  // "Submit my work" (submit.py): its download link is clicked at once, so the window to save the file opens by itself
  view.addEventListener("dom-ready", () => {
    view.executeJavaScript(themeJs()).catch(() => {});         // the light or dark view of the app (twin.css)
    view.executeJavaScript(`(() => {
      if (window.__twinAutoDownload) return;
      window.__twinAutoDownload = true;
      new MutationObserver(() => {
        document.querySelectorAll("a[data-twin-autodownload]:not([data-twin-done])").forEach((a) => {
          a.setAttribute("data-twin-done", "1");
          a.click();
        });
      }).observe(document.documentElement, { childList: true, subtree: true });
    })()`).catch(() => {});
  });
  $("#stage").append(pane);
  $("#tabs").append(btn);
  let ready = null;          // (a notebook: the check of its first run)
  const done = () => { stopCover(); clearInterval(ready); cover.remove(); btn.querySelector(".dot").classList.remove("loading"); };
  // a page (Voila) comes whole from the server: shown when loaded. A notebook is built in the browser and its first
  // cells run after: it stays covered until they have run and it is back at its top (no cells appearing one by one)
  // A page that asks for it (window.__twinHoldCover: the sample builder, builder/ready.js) stays covered until it says
  // it is ready (window.__twinReady: its pictures have arrived), 60 s at most
  if (kind !== "notebook") view.addEventListener("did-stop-loading", () => {
    view.executeJavaScript("!!window.__twinHoldCover").then((hold) => {
      if (!hold) { done(); return; }
      const t0 = Date.now();
      ready = setInterval(() => {
        if (Date.now() - t0 > 60000) { done(); return; }
        view.executeJavaScript("!!window.__twinReady").then((ok) => { if (ok) done(); }).catch(() => {});
      }, 300);
    }).catch(done);
  }, { once: true });
  else setTimeout(done, 240000);          // (never covered for good, whatever happens)
  view.addEventListener("did-fail-load", (e) => { if (e.errorCode !== -3) { done(); toast("The page did not load: " + e.errorDescription); } });
  const path = kind === "notebook" ? decodeURIComponent(key.replace(/^\/notebooks\//, "")) : null;
  const t = { btn, pane, view, kind, path, label, clean };
  if (kind === "notebook") {
    // a notebook opens already run: all its cells are executed once the kernel is ready (Notebook 7 exposes its
    // commands: exposeAppInBrowser in container/app_config/labconfig/page_config.json)
    view.addEventListener("did-stop-loading", () => {
      // the look of the app on the notebooks too (the questions, Submit, the buttons): the stylesheet of the pages
      view.executeJavaScript(`(() => { if (document.getElementById("twin-css")) return;
        const l = document.createElement("link"); l.id = "twin-css"; l.rel = "stylesheet";
        l.href = "${server.base}/voila/templates/twin/static/twin.css?v=" + Date.now();      // (never an old copy)
        document.head.append(l); })()`).catch(() => {});
      applyView(t);
      // a locked text cell stays rendered: no raw markdown on a double click or on Enter (it could not be changed anyway)
      view.executeJavaScript(`(() => { if (window.__twinKeepRendered) return; window.__twinKeepRendered = true;
        const nb = () => { const w = window.jupyterapp && window.jupyterapp.shell.currentWidget; return w && w.content; };
        const locked = (c) => c && c.model.type === "markdown" && c.readOnly;
        window.addEventListener("dblclick", (e) => { const n = nb(); if (!n) return;
          const c = n.widgets.find((x) => x.node.contains(e.target));
          if (locked(c)) { e.stopPropagation(); e.preventDefault(); } }, true);
        window.addEventListener("keydown", (e) => { const n = nb(); if (!n || e.key !== "Enter" || n.mode !== "command") return;
          if (locked(n.activeCell)) { e.stopPropagation(); e.preventDefault(); } }, true); })()`).catch(() => {});
      // locked code cells look locked: gray, no blinking cursor, a "locked" mark (they cannot be changed anyway)
      // the fonts and the ink of the app (the catalogue); the theme of JupyterLab otherwise
      view.insertCSS(`@import url("https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans+Condensed:wght@500;600;700&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap");
        :root, body { --jp-ui-font-family: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif;
          --jp-content-font-family: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif;
          --jp-code-font-family: "IBM Plex Mono", Consolas, monospace; --jp-content-font-color1: #1B1F24;
          --jp-brand-color1: #1B1F24; --jp-brand-color0: #000; --jp-brand-color2: #566057; }
        .jp-RenderedHTMLCommon h1, .jp-RenderedHTMLCommon h2, .jp-RenderedHTMLCommon h3 {
          font-family: "IBM Plex Sans Condensed", "Segoe UI", system-ui, sans-serif; font-weight: 700; }
        /* the scroll box of the notebook has its own gray (#EEE): under the end of the notebook it showed as a gray
           rectangle with a shadow, another gray than the page (2026-11-27): the page's paper instead */
        .jp-WindowedPanel-outer { background: transparent !important; }
        .jp-WindowedPanel-inner { box-shadow: 0 1px 3px rgba(27, 31, 36, .08) !important; border-radius: 4px; }`).catch(() => {});
      view.insertCSS(`.jp-InputArea-editor.jp-mod-readOnly { background: #E6E9E2 !important; position: relative; }
        .jp-InputArea-editor.jp-mod-readOnly .cm-content { caret-color: transparent; cursor: default; }
        .jp-Cell-inputWrapper:has(.jp-InputPlaceholder) { display: none !important; }   /* hidden code (questions, buttons): not even its folded bar */
        .jp-InputArea-editor.jp-mod-readOnly::after { content: "\\1F512  locked"; position: absolute; top: 3px; right: 8px;
          font-size: 11px; color: #566057; pointer-events: none; }`).catch(() => {});
      t.running = true;
      if (tabs.get(activeKey) === t) $("#saved").textContent = "Running the notebook…";
      // the last step of the loading screen (CatalogueView.loadingCover) says what happens now
      const lastStep = cover.querySelector(".cv-steps li:last-child");
      if (lastStep && lastStep.lastChild) lastStep.lastChild.textContent = "Its first cells are running";
      ready = setInterval(() => {
        view.executeJavaScript("!!window.__twinReady").then((r) => { if (r) done(); }).catch(() => {});
      }, 400);
      view.executeJavaScript(`(async () => {
        for (let i = 0; i < 240; i++) {
          const a = window.jupyterapp, w = a && a.shell && a.shell.currentWidget;
          if (w && w.sessionContext && w.content && w.content.widgets && w.content.widgets.length) {
            await w.sessionContext.ready;
            // only the cells before the measurements run at opening: they stop at the cell marked
            // {"twin": {"run_at_open": "stop"}} (the generators of the MSc notebooks); without a mark, all of them
            const cells = w.content.widgets;
            const stop = cells.findIndex((c) => {
              const m = c.model.getMetadata ? c.model.getMetadata("twin") : (c.model.metadata || {}).twin;
              return m && m.run_at_open === "stop";
            });
            // the widgets saved with the notebook (buttons, panels, pictures in an output area) cannot be drawn
            // again without the kernel that made them: they would show "Loading widget..." forever. Their outputs
            // are cleared; the cells run again (at opening, or with "Update the analysis with my new files") draw them anew.
            for (const c of cells) {
              if (c.model.type !== "code" || !c.model.outputs) continue;
              const outs = c.model.outputs.toJSON();
              if (outs.some((o) => o.data && o.data["application/vnd.jupyter.widget-view+json"])) c.model.outputs.clear();
            }
            if (stop > 0) {
              w.content.activeCellIndex = stop;
              await a.commands.execute("notebook:run-all-above");
              // the questions after the mark need no measurement ({"twin": {"run_at_open": "always"}}): they run too,
              // so the student sees each question, never a cell to run
              for (let i = stop + 1; i < cells.length; i++) {
                const m = cells[i].model.getMetadata ? cells[i].model.getMetadata("twin") : (cells[i].model.metadata || {}).twin;
                if (m && m.run_at_open === "always") {
                  w.content.activeCellIndex = i;
                  await a.commands.execute("notebook:run-cell");
                }
              }
            } else {
              await a.commands.execute("notebook:run-all-cells");
            }
            // always back to the top of the notebook, and kept there while the outputs finish rendering (widgets
            // grow, JupyterLab scrolls to the cells it ran), unless the student scrolls or clicks first
            let touched = false;
            const stopIt = () => { touched = true; };
            for (const ev of ["wheel", "mousedown", "keydown", "touchstart"]) window.addEventListener(ev, stopIt, { once: true, capture: true });
            const top = async () => {
              try {
                w.content.activeCellIndex = 0;
                await w.content.scrollToCell(cells[0], "start");
              } catch (e) { /* older API */ }
              for (const n of [w.content.node, w.content.node.querySelector(".jp-WindowedPanel-outer"),
                               document.querySelector("#main-panel"), document.scrollingElement]) {
                try { if (n) n.scrollTop = 0; } catch (e) { /* */ }
              }
              window.dispatchEvent(new Event("resize"));      // the cells in view drawn again (as on showing the tab)
            };
            // the first outputs drawn at the top: the notebook is shown (the cover of the app is removed)
            await top();
            await new Promise((r) => setTimeout(r, 800));
            window.__twinReady = true;
            for (let k = 0; k < 16 && !touched; k++) {
              await top();
              await new Promise((r) => setTimeout(r, 500));
            }
            return "done";
          }
          await new Promise((r) => setTimeout(r, 500));
        }
        return "no notebook";
      })()`).catch(() => "error").then(() => {
        done();
        t.running = false;
        if (tabs.get(activeKey) === t) $("#saved").textContent = t.savedAt ? `Saved ${t.savedAt}` : "Ready";
      });
    }, { once: true });
  }
  tabs.set(key, t);
  btn.onclick = (e) => { if (e.target.closest(".x")) closeTab(key); else activate(key); };
  activate(key);
}

function save(t) {
  if (t.kind !== "notebook") return;
  try {
    t.view.focus();
    t.view.sendInputEvent({ type: "keyDown", keyCode: "S", modifiers: ["control"] });
    t.view.sendInputEvent({ type: "keyUp", keyCode: "S", modifiers: ["control"] });
    t.savedAt = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    if (tabs.get(activeKey) === t) $("#saved").textContent = `Saved ${t.savedAt}`;
  } catch { /* not loaded yet */ }
}
function saveAll() { for (const t of tabs.values()) save(t); }
$("#save").onclick = () => { const t = tabs.get(activeKey); if (t) save(t); };
setInterval(saveAll, 120000);
T.on("before-quit", saveAll);

function closeTab(key, { save: doSave = true } = {}) {
  const t = tabs.get(key);
  if (!t) return;
  if (doSave) save(t);
  // hidden at once (it stays a moment, out of sight, for its last save): the catalogue shows without it on top
  t.pane.classList.remove("on");
  t.pane.style.visibility = "hidden";
  setTimeout(() => {
    t.pane.remove();
    if (t.path) T.closeNotebook(t.path);
  }, t.kind === "notebook" ? 700 : 0);
  t.btn.remove();
  tabs.delete(key);
  if (activeKey === key) activate("cat");
}

// links of the pages that open a new window: a new tab
T.on("open-url", (url) => {
  if (!server) return;
  const u = new URL(url);
  const p = u.pathname + (u.search ? u.search.replace(/([?&])token=[^&]*&?/, "$1").replace(/[?&]$/, "") : "");
  const instr = u.searchParams.get("instrument");
  const file = decodeURIComponent(u.pathname.split("/").pop() || "Page").replace(/\.ipynb$/, "");
  // the button Open NICOS of a notebook: the same as the button of the catalogue. On this computer (local app) NICOS
  // opens as its own window: a short message, no tab. In the container: the tab of the control room.
  if (file === "open_nicos" && instr) {
    act({ act: "nicos", instr });
    return;
  }
  const name = file === "open_nicos" ? `NICOS · ${({ odin: "ODIN", loki: "LoKI" })[instr] || ""}`
    : u.pathname.endsWith("/twin/builder") ? "Sample builder" : file;
  openTab(p, u.pathname.startsWith("/notebooks/") ? "notebook" : "page", name);
});

// ------------------------------------------------------------------ the guided tour (tour.js), told by Lena Dahl of the
// user office: offered once per account when the catalogue first shows; afterwards the Tour button of the top bar
// (it glows until the tour is done or declined)
const tourStore = { get: (k) => pref(k), set: (k, v) => pref(k, v) };
function tourSteps() {
  const onCat = () => { if (activeKey !== "cat") activate("cat"); $("#menu").classList.add("hidden"); };
  const name = () => (catalogue && instr ? catalogue.instruments[instr].name : "the instrument");
  return [
    { title: "Welcome to ESS!", placement: "center", before: onCat,
      text: "I'm Lena Dahl and I run the user office: every user of ESS passes by my desk. You have just joined the Neutron Solutions Team. Let me show you where things are." },
    { sel: "#app > header", before: onCat, title: "The top bar",
      text: "Your tabs live here: the Catalogue, and every exercise you open stays open in its own tab until you close it. On the right: the beam status and your employee card." },
    { sel: "#hall", before: onCat, title: "The experimental hall",
      text: "Seen from above: the protons come from the linac on the right and hit the target. The neutrons fly down the beamlines, in their real directions, to the instruments. In gray, the ones that are not in the twin yet." },
    { sel: "#beamrow", title: "Beam status",
      text: "Is the beam on? With what power? Click this row for the full beam status screen, as on the screens in the halls of ESS." },
    { sel: "#hall", title: "Choose an instrument",
      text: () => instr ? `You are in the control room of ${name()}. Click another instrument at any time to change.`
        : "Click one of the instruments on the hall to step into its control room.",
      waitFor: () => !!instr },
    { sel: "#c-teams", title: "Our clients",
      text: "Companies and scientists bring us their questions. Click a card to meet them: their story, and how neutrons help them." },
    { sel: "#mentor", title: "Your instrument scientist",
      text: "Maja Holm runs ODIN and Tomas Berg runs LoKI. They guide each request, and their message tells you what to do next." },
    { sel: "#intro", title: "The introduction",
      text: () => `How ${name()} works, from the source to the detector, with pictures and questions. Start here: about 40 minutes.` },
    { sel: "#reqbox", title: "The requests",
      text: "The requests of our clients for this instrument. Click a row for its briefing, then Start. Your progress is kept: come back any time." },
    { sel: "#menu", before: () => { onCat(); $("#menu").classList.remove("hidden"); }, placement: "left", title: "Your employee card",
      text: "Click your name for your card: your grade in the team (it sets the requests and how you work on them), light or dark appearance, and the export of all your work." },
    { sel: "#tour-btn", before: onCat, title: "That's it!",
      text: "Enjoy your stay at ESS. The tour is here in the top bar if you need it again." },
  ];
}
function startTour() { TwinTour.start(tourSteps(), { button: "#tour-btn", store: tourStore, key: "tour:app" }); }
$("#tour-btn").onclick = (e) => { e.stopPropagation(); startTour(); };
function offerTour() {
  if (!user || !window.TwinTour) return;
  TwinTour.offer("tour:app", tourSteps(), { button: "#tour-btn", store: tourStore,
    inviteText: `Hi ${user.name.split(/\s+/)[0]}, I'm Lena: I run the user office. Shall I show you around? It takes a minute.` });
}

// the teacher's classes: classes.js (loaded after this file)

// Start again: the measurements too? (her request of 2026-12-10: the .nxs files counted before stayed). The files of a
// proposal are shared by all the modules of the request: the question says so.
function askFiles() {
  return confirm("Also take off your measurements?\n\nOK: the files you counted for this request (.nxs, every module of " +
                 "it) leave your proposal folder (kept aside with your answers, not deleted): you count again from " +
                 "nothing.\nCancel: they stay, and the pages go on using them.");
}
function filesSaid(r) {
  return r && r.files ? ` ${r.files} measurement file${r.files > 1 ? "s" : ""} taken off your proposal.` : "";
}
