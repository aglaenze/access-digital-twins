// ESS digital twins: the student app (Electron).
//   The window shows the shell (shell/index.html): sign in, the catalogue, and each open exercise in a tab (a
//   <webview> on the Jupyter server of backend.js: Voila pages and notebooks). The server starts with the app, while
//   the student signs in. Accounts: accounts.js (on this computer). The student's work: container/twin_app.py.
const { app, BrowserWindow, ipcMain, dialog, shell, session } = require("electron");
const fs = require("fs");
const path = require("path");
const { Accounts } = require("./accounts");
const { Backend } = require("./backend");

const TWIN_DIR = process.env.TWIN_DIR || path.resolve(__dirname, "..");   // (TWIN_DIR: a packaged app on the twin folder)
let win = null;
let backend = null;
let ready = null;          // promise of the server address
let status = { text: "Starting…", fraction: 0, error: null };
let current = null;        // the student signed in
const accounts = () => new Accounts(app.getPath("userData"));

function settings() {
  try { return JSON.parse(fs.readFileSync(path.join(app.getPath("userData"), "settings.json"), "utf-8")); } catch { return {}; }
}

function send(channel, ...a) {
  if (win && !win.isDestroyed()) win.webContents.send(channel, ...a);
}

function startBackend() {
  backend = new Backend({
    dataDir: app.getPath("userData"), twinDir: TWIN_DIR, settings: settings(),
    onStatus: (text, fraction) => { status = { text, fraction, error: null }; send("status", status); },
  });
  ready = backend.start().catch((e) => {
    status = { text: e.message, fraction: 0, error: true, url: e.url || null };
    send("status", status);
    throw e;
  });
  ready.catch(() => {});
}

// The title bar of the system is hidden: the header of the app is the title bar (it moves the window), and the
// buttons to minimize, maximize and close are drawn over it (Windows, Linux), in the colors of the screen shown: the
// sign-in screen (light) or the app (dark, as tall as its header). macOS: its three buttons on the left of the header.
// the buttons of the window drawn over the top of each screen, on its color: the opening screen, the sign-in screen,
// the header of the app in its light and its dark view
const OVERLAY = {
  splash: { color: "#0B0F14", symbolColor: "#97A2B3", height: 40 },
  light: { color: "#ECEEE8", symbolColor: "#1B1F24", height: 40 },
  dark: { color: "#1B1F24", symbolColor: "#ECEEE8", height: 60 },
  night: { color: "#0B0F14", symbolColor: "#E3E8EF", height: 60 },
};
const FRAME = process.platform === "darwin" ? { titleBarStyle: "hiddenInset" }
  : { titleBarStyle: "hidden", titleBarOverlay: OVERLAY.splash };

function createWindow() {
  win = new BrowserWindow({
    ...FRAME,
    width: 1400, height: 900, minWidth: 960, minHeight: 640, backgroundColor: "#0B1626", show: false,
    title: "ESS digital twins", icon: path.join(__dirname, "icon.png"), autoHideMenuBar: true,
    webPreferences: { preload: path.join(__dirname, "preload.js"), webviewTag: true, contextIsolation: true,
                      // the self-test window is out of the screen: no slowed timers there
                      backgroundThrottling: !process.env.TWIN_APP_SELFTEST },
  });
  win.removeMenu();
  if (process.platform === "win32") {   // "Pin to taskbar": the app with its icon, not the bare Electron program
    const ico = path.join(__dirname, "..", "container", "app_icon.ico");
    win.setAppDetails({
      appId: "dk.dtu.access.twins", relaunchDisplayName: "ESS digital twins",
      relaunchCommand: app.isPackaged ? `"${process.execPath}"` : `"${process.execPath}" "${__dirname}"`,
      appIconPath: fs.existsSync(ico) ? ico : process.execPath, appIconIndex: 0,
    });
  }
  win.once("ready-to-show", () => win.show());
  win.loadFile(path.join(__dirname, "shell", "index.html"));
  win.on("close", (e) => {           // the open notebooks are saved first
    if (win.__closing) return;
    e.preventDefault();
    win.__closing = true;
    send("before-quit");
    setTimeout(() => win.destroy(), 1500);
  });
}

// links that open a new window in a page (target=_blank): a new tab of the app, or the browser for other sites
app.on("web-contents-created", (_e, wc) => {
  wc.setWindowOpenHandler(({ url }) => {
    if (backend && backend.base && url.startsWith(backend.base)) send("open-url", url);
    else if (/^https?:/.test(url)) shell.openExternal(url);
    return { action: "deny" };
  });
});

ipcMain.handle("status", () => status);
// The open session: the student signed in and not signed out (session.json); the app reopens it at the next start
const sessionFile = () => path.join(app.getPath("userData"), "session.json");
function openSession() {
  try {
    const id = JSON.parse(fs.readFileSync(sessionFile(), "utf-8")).id;
    return accounts().get(id);
  } catch { return null; }
}
ipcMain.handle("session", () => { const u = openSession(); return u ? { name: u.name } : null; });
ipcMain.handle("has-accounts", () => accounts().recent(1).length > 0);
ipcMain.handle("resume", async () => { const u = openSession(); return u ? signedIn(u) : null; });
ipcMain.handle("open-external", (_e, url) => shell.openExternal(url));

async function signedIn(user) {
  await ready;
  await backend.request("POST", "/twin/user", user);
  current = user;
  fs.writeFileSync(sessionFile(), JSON.stringify({ id: user.id }));
  return { user, base: backend.base, token: backend.token };
}

ipcMain.handle("create-account", async (_e, form) => {
  const r = accounts().create(form);
  return r.error ? r : { ...(await signedIn(r.user)), recovery: r.recovery };
});
ipcMain.handle("reset-password", async (_e, form) => {
  const r = accounts().reset(form);
  return r.error ? r : signedIn(r.user);
});
ipcMain.handle("sign-in", async (_e, form) => {
  const r = accounts().signIn(form);
  return r.error ? r : signedIn(r.user);
});
ipcMain.handle("titlebar", (_e, theme) => {
  if (process.platform !== "darwin" && win && OVERLAY[theme]) win.setTitleBarOverlay(OVERLAY[theme]);
});
ipcMain.handle("teacher", async (_e, code, on) => {
  if (!current) return { error: "Sign in first." };
  const r = accounts().setTeacher(current.id, code, on);
  if (!r.error) {
    current = r.user;
    // the pages opened from now on know it (twin_app.py: TWIN_TEACHER; no gates, the answers shown)
    try { await backend.request("POST", "/twin/user", current); } catch { /* the next sign-in sends it */ }
  }
  return r;
});
ipcMain.handle("sign-out", async () => { current = null; fs.rmSync(sessionFile(), { force: true }); return true; });

ipcMain.handle("api", async (_e, method, p, body) => {
  await ready;
  return backend.request(method, p, body, { timeout: 120000 });
});

// a notebook tab closed: its kernel stops (a Voila page stops its own)
ipcMain.handle("close-notebook", async (_e, nbPath) => {
  try {
    const ss = await backend.request("GET", "/api/sessions");
    for (const s of ss) if (s.path === nbPath) await backend.request("DELETE", "/api/sessions/" + s.id);
  } catch { /* nothing to stop */ }
});

ipcMain.handle("hand-in", async () => {
  if (!current) return { error: "Sign in first." };
  const { buf } = await backend.request("GET", "/twin/handin", undefined, { raw: true, timeout: 120000 });
  const name = `${current.id}_${new Date().toISOString().slice(0, 10)}.zip`;
  const r = await dialog.showSaveDialog(win, {
    title: "Export all my work", defaultPath: path.join(app.getPath("documents"), name),
    filters: [{ name: "Zip file", extensions: ["zip"] }],
    message: "Save the file, then send it to your teacher (email, or the course page).",
  });
  if (r.canceled || !r.filePath) return { canceled: true };
  fs.writeFileSync(r.filePath, buf);
  shell.showItemInFolder(r.filePath);
  return { file: r.filePath, size: buf.length };
});

// the results of a class (teacher view): an Excel file, saved where the teacher chooses
ipcMain.handle("class-results", async (_e, code, title) => {
  const { buf } = await backend.request("GET", "/twin/classes/results?code=" + encodeURIComponent(code), undefined, { raw: true, timeout: 120000 });
  const safe = String(title || code).replace(/[^\w\- ]+/g, "").trim().slice(0, 60) || code;
  const name = `${safe} - results ${new Date().toISOString().slice(0, 10)}.xlsx`;
  const r = await dialog.showSaveDialog(win, {
    title: "Download the results of the class", defaultPath: path.join(app.getPath("documents"), name),
    filters: [{ name: "Excel file", extensions: ["xlsx"] }],
  });
  if (r.canceled || !r.filePath) return { canceled: true };
  fs.writeFileSync(r.filePath, buf);
  shell.showItemInFolder(r.filePath);
  return { file: r.filePath, size: buf.length };
});

// Self-test without showing anything (TWIN_APP_SELFTEST=<folder for the screenshots>, TWIN_APP_DATA=<data folder>):
// creates an account, shows the catalogue, opens the first BSc page, saves screenshots, quits.
if (process.env.TWIN_APP_DATA) app.setPath("userData", process.env.TWIN_APP_DATA);

async function selftest(out) {
  const wc = win.webContents;
  const shot = async (name) => fs.writeFileSync(path.join(out, name + ".png"),
    (await wc.capturePage()).toPNG());
  const js = (code) => wc.executeJavaScript(code);
  const wait = async (cond, s) => { for (let i = 0; i < s * 2; i++) { if (await js(cond)) return true; await new Promise((r) => setTimeout(r, 500)); } return false; };
  const log = (m) => fs.appendFileSync(path.join(out, "selftest.log"), new Date().toISOString().slice(11, 19) + " " + m + "\n");
  let failed = false;
  const check = (what, ok, t) => { log(`${what}: ${ok} (${(Date.now() - t) / 1000} s)`); if (!ok) failed = true; };
  // Guard: the self-test creates accounts, proposals and a class. It never runs on the real data folders
  // (~/McStas_runs/twin and the app's own data), only on folders given for it (in container mode, as in the CI, the
  // run folder is inside the container).
  const realRun = path.resolve(require("os").homedir(), "McStas_runs", "twin");
  const local = process.env.TWIN_BACKEND !== "container";
  if (!process.env.TWIN_APP_DATA ||
      (local && (!process.env.TWIN_RUN_ROOT || path.resolve(process.env.TWIN_RUN_ROOT) === realRun))) {
    log("SELFTEST REFUSED: set TWIN_RUN_ROOT and TWIN_APP_DATA to empty test folders (app/README.md)");
    process.exitCode = 2; win.__closing = true; win.destroy(); return;
  }
  // The notebooks of the test account are copied into the twin folder (work/<account>/, served by Jupyter):
  // removed at the end.
  const testWork = path.join(TWIN_DIR, "work", "sam_selftest_example_org");
  const removeTestWork = () => fs.rmSync(testWork, { recursive: true, force: true, maxRetries: 10, retryDelay: 1000 });
  try { removeTestWork(); } catch (e) { }          // (left by a test whose files were still held by Jupyter)

  // The measurement panel of an MSc notebook, typed into as a student does (real mouse and keys sent to the webview):
  // "Here, with a panel", then a title in the "Title" field. Its value must be what was typed, with no "read-only"
  // message (the clean view and the locked cells once took the keys, 2026-11-26). Then the page scrolled to its end:
  // nothing of JupyterLab left over the outputs (screenshots).
  async function panelTyping(tag) {
    const inView = (code) => js(`document.querySelector(".pane.on webview").executeJavaScript(${JSON.stringify(code)})`);
    const t = Date.now();
    let pos = null;
    for (let i = 0; i < 90 && !pos; i++) {
      pos = await inView(`(() => {
        const b = [...document.querySelectorAll(".widget-toggle-button")].find((x) => /with a panel/.test(x.textContent));
        if (!b) {           // (the notebook draws only the cells near the screen: to the cell of the panel first)
          const nb = window.jupyterapp.shell.currentWidget.content;
          const c = nb.widgets.find((x) => x.model.sharedModel.source.includes("measure_panel.Panel"));
          if (c) nb.scrollToCell(c, "center");
          return null;
        }
        if (!b.classList.contains("mod-active")) { b.click(); return null; }
        const inp = document.querySelector('input[placeholder="e.g. open beam"]');
        if (!inp || !inp.offsetParent) return null;
        if (inp.value) { inp.value = ""; inp.dispatchEvent(new Event("input", { bubbles: true })); }
        inp.scrollIntoView({ block: "center" });
        const r = inp.getBoundingClientRect();
        return { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) };
      })()`).catch(() => null);
      if (!pos) await new Promise((r) => setTimeout(r, 1000));
    }
    check(`${tag}: the measurement panel shown, its Title field found`, !!pos, t);
    if (!pos) return;
    await new Promise((r) => setTimeout(r, 800));
    // (the clean view may still bring the notebook back to its top just after opening: the field put in view again
    // until it stays there, under the pointer)
    for (let i = 0; i < 15; i++) {
      const there = await inView(`(() => { const f = document.querySelector('input[placeholder="e.g. open beam"]'), r = f.getBoundingClientRect();
        if (r.top > 0 && r.bottom < window.innerHeight && document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) === f) return true;
        f.scrollIntoView({ block: "center" }); return false; })()`).catch(() => false);
      if (there) break;
      await new Promise((r) => setTimeout(r, 700));
    }
    pos = await inView(`(() => { const r = document.querySelector('input[placeholder="e.g. open beam"]').getBoundingClientRect();
      const x = Math.round(r.left + r.width / 2), y = Math.round(r.top + r.height / 2), e = document.elementFromPoint(x, y);
      const o = document.querySelector(".jp-WindowedPanel-outer");
      return { x, y, under: e ? e.tagName + "." + String(e.className).split(" ").slice(0, 3).join(".") : "", scroll: o ? Math.round(o.scrollTop) : -1 }; })()`);
    log(`${tag}: the Title field at ${pos.x},${pos.y}, under the pointer ${pos.under}, scroll ${pos.scroll}`);
    const probe = `(() => { const o = document.querySelector(".jp-WindowedPanel-outer"), a = document.activeElement, nb = window.jupyterapp.shell.currentWidget.content;
      return "scroll " + (o ? Math.round(o.scrollTop) : -1) + " active cell " + nb.activeCellIndex + " focus " + (a ? a.tagName + "." + String(a.className).split(" ").slice(0, 2).join(".") : ""); })()`;
    log(`${tag}: before the click: ${await inView(probe).catch(() => "?")}`);
    await js(`(() => { const v = document.querySelector(".pane.on webview"); v.focus();
      v.sendInputEvent({ type: "mouseDown", x: ${pos.x}, y: ${pos.y}, button: "left", clickCount: 1 }); return true; })()`);
    await new Promise((r) => setTimeout(r, 150));
    log(`${tag}: after mouse down: ${await inView(probe).catch(() => "?")}`);
    await js(`(() => { const v = document.querySelector(".pane.on webview");
      v.sendInputEvent({ type: "mouseUp", x: ${pos.x}, y: ${pos.y}, button: "left", clickCount: 1 }); return true; })()`);
    await new Promise((r) => setTimeout(r, 150));
    log(`${tag}: after mouse up: ${await inView(probe).catch(() => "?")}`);
    await new Promise((r) => setTimeout(r, 400));
    await js(`(() => { const v = document.querySelector(".pane.on webview");
      for (const ch of "Open beam 1") { const k = ch === " " ? "Space" : ch;
        v.sendInputEvent({ type: "keyDown", keyCode: k }); v.sendInputEvent({ type: "char", keyCode: ch }); v.sendInputEvent({ type: "keyUp", keyCode: k }); }
      return true; })()`);
    await new Promise((r) => setTimeout(r, 1000));
    const st = await inView(`(() => { const inp = document.querySelector('input[placeholder="e.g. open beam"]');
      const msg = [...document.querySelectorAll(".jp-toast-container, .Toastify, .jp-Notification, [role=alert], .cm-tooltip, .cm-readonly-tooltip")]
        .map((e) => e.innerText).join(" ").trim();
      const ro = /read[- ]?only/i.test(document.body.innerText);
      const nb = window.jupyterapp.shell.currentWidget.content;
      const o = document.querySelector(".jp-WindowedPanel-outer"), a = document.activeElement;
      return JSON.stringify({ value: inp.value, focus: a === inp, active: a ? a.tagName + "." + String(a.className).split(" ").slice(0, 3).join(".") : "",
        scroll: o ? Math.round(o.scrollTop) : -1, msg, readonly: ro, mode: nb.mode,
        cells: nb.widgets.filter((c) => c.model.type === "code").map((c) => c.model.sharedModel.source).join("").length }); })()`).catch((e) => "{}");
    log(`${tag}: after typing ${st}`);
    const r = JSON.parse(st || "{}");
    await shot(`${tag}_title_typed`);
    check(`${tag}: a title typed in the panel is taken, no read-only message (${r.value === undefined ? "?" : JSON.stringify(r.value)}${r.readonly ? ", read-only shown" : ""}${r.msg ? ", message: " + r.msg : ""})`,
      r.value === "Open beam 1" && !r.readonly && !r.msg, t);
    // the page scrolled down, in steps: nothing of JupyterLab (a box, a bar) over the outputs (looked at in the screenshots)
    for (const k of [1, 2, 3]) {
      await inView(`(() => { const o = document.querySelector(".jp-WindowedPanel-outer") || document.scrollingElement; o.scrollTop += o.clientHeight * 0.9; return true; })()`).catch(() => {});
      await new Promise((r) => setTimeout(r, 900));
      await shot(`${tag}_scroll${k}`);
    }
    const stray = await inView(`(() => { const out = [];
      for (const e of document.querySelectorAll("body *")) {
        const cs = getComputedStyle(e); if (cs.position !== "fixed" && cs.position !== "sticky") continue;
        const r = e.getBoundingClientRect(); if (r.width < 20 || r.height < 20 || cs.display === "none" || cs.visibility === "hidden") continue;
        out.push((e.id ? "#" + e.id : "") + "." + String(e.className).split(" ").slice(0, 2).join(".") + " " + Math.round(r.width) + "x" + Math.round(r.height)); }
      const at = (x, y) => { let e = document.elementFromPoint(x, y), p = [];
        for (let k = 0; e && k < 4; k++, e = e.parentElement) { const r = e.getBoundingClientRect();
          p.push((e.id ? "#" + e.id : e.tagName) + "." + String(e.className).split(" ").slice(0, 2).join(".") + "@" + Math.round(r.top) + "-" + Math.round(r.bottom)); }
        return p.join(" < "); };
      out.push("bottom: " + at(innerWidth / 2, innerHeight - 20), "left: " + at(20, innerHeight / 2));
      return out.join(" | "); })()`).catch(() => "?");
    log(`${tag}: fixed or sticky boxes on the page: ${stray}`);
    await inView(`(() => { const o = document.querySelector(".jp-WindowedPanel-outer") || document.scrollingElement; o.scrollTop = o.scrollHeight; return true; })()`).catch(() => {});
    await new Promise((r) => setTimeout(r, 1500));
    await shot(`${tag}_end`);
    log(`${tag}: the boxes of the page: ` + await inView(`(() => [".jp-MainAreaWidget", ".jp-WindowedPanel-outer", ".jp-WindowedPanel-inner", ".jp-WindowedPanel-viewport", ".jp-Notebook", ".jp-Notebook-footer"].map((q) => {
      const e = document.querySelector(q); if (!e) return q + " none"; const c = getComputedStyle(e), r = e.getBoundingClientRect();
      return q + " " + Math.round(r.left) + "," + Math.round(r.top) + " " + Math.round(r.width) + "x" + Math.round(r.height) + " bg " + c.backgroundColor + " pad " + c.padding + " " + c.display; }).join(" | "))()`).catch(() => "?"));
    await inView(`(() => { const o = document.querySelector(".jp-WindowedPanel-outer") || document.scrollingElement; o.scrollTop = 0; return true; })()`).catch(() => {});
  }
  // an MSc notebook (the iron's: the meteorite is given in modules only since 2026-12-04) opened from the catalogue
  // in one view ("clean": without code, or "code")
  // the briefing of a request that still has a page of this level (the first request, the meteorite, is given in
  // modules only since 2026-12-04: no page button), opened if the one open has none
  async function pagedRequest(lvl) {
    await js(`(() => { if (document.querySelector('.r-detail [data-act="open"][data-mode="${lvl}"]')) return true;
      const ok = (x) => x.instrument === instr && x.status !== "planned" && x.modes && x.modes["${lvl}"] && !x.modes["${lvl}"].modular;
      const e = catalogue.exercises.find((x) => ok(x) && x.dir === "odin/exercises/iron_bragg_edges") || catalogue.exercises.find(ok);
      const r = e && document.querySelector('#requests .r-row[data-key="' + e.dir + '"]'); if (r) r.click(); return !!r; })()`);
    await wait(`!!document.querySelector('.r-detail [data-act="open"][data-mode="${lvl}"]')`, 20);
  }
  async function openMsc(view) {
    const t = Date.now();
    await js(`act({ act: "open", dir: "odin/exercises/iron_bragg_edges", mode: "msc", view: ${JSON.stringify(view)}, label: "ODIN · Iron · MSc" }); true`);
    check(`MSc notebook (${view}) loaded and run`, await wait(`document.querySelectorAll(".pane.on .cover").length === 0 && !!document.querySelector(".pane.on webview")`, 300)
      && await (async () => { for (let i = 0; i < 300; i++) { if (await js(`document.querySelector(".pane.on webview").executeJavaScript("!!window.__twinReady")`).catch(() => false)) return true; await new Promise((r) => setTimeout(r, 1000)); } return false; })(), t);
    await new Promise((r) => setTimeout(r, 9000));     // (the loop that keeps the notebook at its top)
  }
  fs.mkdirSync(out, { recursive: true });
  try {
    await new Promise((r) => setTimeout(r, 1500));
    await shot("1_login");
    if (await js(`document.querySelector("#auth").classList.contains("hidden")`)) {   // a session was open
      const t = Date.now();
      check("resumed without signing in", await wait(`!document.querySelector("#app").classList.contains("hidden")`, 1200), t);
      await new Promise((r) => setTimeout(r, 1500));
      await shot("1b_resumed");
      await js(`document.querySelector("#signout").click(); true`);
      await new Promise((r) => setTimeout(r, 1500));
      check("signed out, empty form", await js(`!document.querySelector("#login").classList.contains("hidden") &&
        document.querySelector("#f-email").value === "" && !document.querySelector("#auth").classList.contains("hidden")`), t);
      throw { stack: "end of the resume test (not an error)", resume: true };
    }
    await js(`document.querySelector("#tab-new").click(); document.querySelector("#f-name").value = "Sam Selftest";
      document.querySelector("#f-email").value = "sam.selftest@example.org"; document.querySelector("#f-pw").value = "selftest-123";
      document.querySelector("#auth").requestSubmit(); true`);
    await wait(`document.querySelector("#recovery").open || document.querySelector("#auth-error").textContent !== ""`, 1200);
    const code = await js(`document.querySelector("#recovery").open ? document.querySelector("#recovery-code").textContent : ""`);
    check("recovery code shown (" + code + ")", /^[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$/.test(code), Date.now());
    await shot("1c_recovery");
    await js(`document.querySelector("#recovery form button").click(); true`);
    const t0 = Date.now();
    await wait(`(!document.querySelector("#app").classList.contains("hidden") && document.querySelectorAll("#hall .hut").length > 0)
      || document.querySelector("#auth-error").textContent !== ""`, 3000);   // (container: the first start downloads GB)
    const err = await js(`document.querySelector("#auth-error").textContent`);
    if (err) log("error shown: " + err);
    check("signed in", await js(`!document.querySelector("#app").classList.contains("hidden")`), t0);
    await new Promise((r) => setTimeout(r, 1500));
    if (process.env.TWIN_APP_SELFTEST_ONLY === "msc") {      // the MSc notebook in both views only
      await js(`TwinTour.stop(); pref("level", "msc"); instr = "odin"; renderMenu(); renderCatalogue(); true`);
      await openMsc("clean");
      await shot("5c_clean_opened");
      await panelTyping("5c_clean");
      await openMsc("code");
      await panelTyping("5d_code");
      throw { stack: "TWIN_APP_SELFTEST_ONLY=msc: the MSc notebook only", resume: true };
    }
    // the shared files of the catalogue (catalogue_view.js, catalogue.css, tour.js, finder.js): the copies in shell/ are those of
    // the online class page (container/app_data/voila/templates/twin/static/)
    const staticDir = path.join(__dirname, "..", "container", "app_data", "voila", "templates", "twin", "static");
    if (fs.existsSync(staticDir)) {
      const differ = ["catalogue_view.js", "catalogue.css", "tour.js", "finder.js"].filter((f) =>
        !fs.existsSync(path.join(staticDir, f)) || fs.readFileSync(path.join(staticDir, f), "utf-8") !== fs.readFileSync(path.join(__dirname, "shell", f), "utf-8"));
      check(`shared files of the catalogue identical in shell/ and in the class page (${differ.join(", ") || "all four"}${differ.length ? " differ: copy them from container/app_data/voila/templates/twin/static" : ""})`, !differ.length, Date.now());
    }
    // the guided tour is offered once (Lena Dahl, beside the Tour button, which glows); it never blocks the app
    check("the tour is offered (the Tour button glows)", await wait(`!!document.querySelector(".tt-offer") && document.querySelector("#tour-btn").classList.contains("tt-glow")`, 10), Date.now());
    await shot("2_catalogue");
    await js(`document.querySelector('.tt-offer [data-tt="no"]').click(); true`);
    check("the tour declined: remembered, the button no longer glows", await js(`!document.querySelector(".tt-offer") &&
      !document.querySelector("#tour-btn").classList.contains("tt-glow") && pref("tour:app") === "declined"`), Date.now());
    check("no instrument chosen at opening: the right column asks to choose one",
      await js(`!document.querySelector("#hall .hut.on") && !!document.querySelector(".pick-inst")`), Date.now());
    // the hall: every hut and label inside its box, none over another or over the target, at several sizes
    const hallOk = `(() => { const h = document.querySelector("#hall").getBoundingClientRect();
      const n = [...document.querySelectorAll("#hall .hut, #hall .later, #hall .target")].map((e) => e.getBoundingClientRect());
      if (!n.length) return "nothing";
      for (const r of n) if (r.left < h.left || r.right > h.right || r.top < h.top || r.bottom > h.bottom) return "out of the box";
      for (let i = 0; i < n.length; i++) for (let j = i + 1; j < n.length; j++) { const a = n[i], b = n[j];
        if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom) return "overlap"; }
      return "ok " + Math.round(h.width) + "x" + Math.round(h.height); })()`;
    const sizes = [];
    for (const [w, h] of [[1400, 900], [960, 640], [1920, 1080], [1180, 700]]) {
      win.setSize(w, h); await new Promise((r) => setTimeout(r, 700));
      sizes.push(await js(hallOk));
      if (w === 960) await shot("2_hall_960x640");
    }
    win.setSize(1400, 900); await new Promise((r) => setTimeout(r, 700));
    check(`the hall: the huts inside the box, none over another (${sizes.join(" | ")})`, sizes.every((x) => x.startsWith("ok")), Date.now());
    // the tour, to its end: Lena's welcome first, then the top bar; at "choose an instrument" it waits for a click on the hall
    await js(`document.querySelector("#tour-btn").click(); true`);
    await wait(`!!document.querySelector(".tt-root .tt-bub h4")`, 10);
    await new Promise((r) => setTimeout(r, 600));
    await shot("2t1_tour_topbar");
    const tourTitles = [];
    for (let k = 0; k < 14; k++) {
      const t = await js(`(document.querySelector(".tt-root .tt-bub h4") || {}).textContent || ""`);
      if (!t) break;
      tourTitles.push(t);
      if (t === "The experimental hall") await shot("2t3_tour_hall");
      if (t === "Your employee card") { await new Promise((r) => setTimeout(r, 400)); await shot("2t10_tour_card"); }
      if (await js(`!!document.querySelector(".tt-root .tt-wait")`)) {
        await shot("2t5_tour_wait");
        await js(`document.querySelector('#hall .hut[data-k="odin"]').click(); true`);
        await wait(`(document.querySelector(".tt-root .tt-bub h4") || {}).textContent !== ${JSON.stringify(t)}`, 5);
        continue;
      }
      await js(`document.querySelector('.tt-root [data-tt="next"]').click(); true`);
      await wait(`!document.querySelector(".tt-root") || (document.querySelector(".tt-root .tt-bub h4") || {}).textContent !== ${JSON.stringify(t)}`, 5);
      await new Promise((r) => setTimeout(r, 300));
    }
    check(`the tour, to its end (${tourTitles.length} steps: ${tourTitles.join(" > ")})`, tourTitles.length === 11 && tourTitles[0] === "Welcome to ESS!" && tourTitles[1] === "The top bar"
      && !(await js(`!!document.querySelector(".tt-root")`)) && (await js(`pref("tour:app")`)) === "done", Date.now());
    await js(`document.querySelector("#menu").classList.add("hidden"); (document.querySelector('#hall .hut[data-k="odin"]') || document.querySelector("#hall .hut")).click(); true`);
    await new Promise((r) => setTimeout(r, 500));
    check("the catalogue: the instruments on the hall, the introduction of the chosen one above its requests",
      await js(`document.querySelectorAll("#hall .hut").length > 0 && !!document.querySelector('#intro .ib-open[data-act="open"][data-mode="all"], #intro .ib-open[data-act="module"]')`), Date.now());
    // a new student chooses a grade first (the level): no request before
    check("no request before a grade is chosen", await js(`!document.querySelector('[data-act="open"][data-mode="bsc"]') && !!document.querySelector(".grade-pick")`), Date.now());
    await js(`document.querySelector('.grade-pick [data-level="bsc"]').click(); true`);
    check("the trainee (BSc) grade shows the table of requests, all closed", await wait(`document.querySelectorAll("#requests .r-row").length > 0 && !document.querySelector(".r-detail")`, 20), Date.now());
    await js(`if (!document.querySelector(".r-detail")) { const n = document.querySelector("#requests .r-st.next"); const r = n ? n.closest(".r-row") : document.querySelector("#requests .r-row:not(.dim)"); if (r) r.click(); } true`);
    check("a click on a request opens its briefing", await wait(`!!document.querySelector(".r-detail [data-act]") && !document.querySelector('[data-mode="msc"]')`, 20), Date.now());
    await js(`document.querySelector("#me").click(); true`);
    await new Promise((r) => setTimeout(r, 500));
    await shot("2a_menu");
    await js(`document.querySelector('#menu-theme [data-theme="dark"]').click(); true`);
    await new Promise((r) => setTimeout(r, 800));
    check("the dark view, chosen in the menu", await js(`document.documentElement.dataset.theme === "dark"`), Date.now());
    await shot("2c_catalogue_dark");
    await js(`document.querySelector('#menu-theme [data-theme="light"]').click(); document.body.click(); true`);
    await js(`document.querySelector(".team").click(); true`);
    await new Promise((r) => setTimeout(r, 600));
    check("a client of the story, its card opened", await js(`document.querySelector("#team").open && document.querySelector("#team-life").textContent.length > 40`), Date.now());
    await shot("2d_team");
    await js(`document.querySelector("#team").close(); true`);
    if (process.env.TWIN_TEACHER_CODE) {        // the teacher view, light and dark (only when a teacher code is given)
      const tv = await js(`T.teacher(${JSON.stringify(process.env.TWIN_TEACHER_CODE)}, true).then((r) => { if (!r.user) return false;
        user = r.user; pref("level", "all"); teacherMenu(); renderMenu(); renderCatalogue(); return true; })`);
      check("teacher view opened", tv === true, Date.now());
      await new Promise((r) => setTimeout(r, 1200));
      // the students' table with the chips of the levels; a row opens one line per level; the filter above
      // (the requests without modules are hidden since 2026-12-08: the table may have no request with level chips)
      const withLevels = await js(`[...document.querySelectorAll("#requests .r-row")].some((r) => r.querySelector(".lv-chip.msc"))`);
      if (!withLevels) log("teacher view: no request with level chips shown (requests without modules hidden): the table checks are skipped");
      else {
        const tt = await js(`[document.querySelectorAll("#requests.teacher .r-row").length, document.querySelectorAll("#requests .lv-chips .lv-chip").length, !!document.querySelector("#req-filter .tf")].join(" ")`);
        check(`teacher view: the table of the requests, each with the chips of its levels (rows, chips, filter: ${tt})`,
          /^[1-9]\d* ([2-9]|\d\d+) true$/.test(tt), Date.now());
        await js(`[...document.querySelectorAll("#requests .r-row")].find((r) => r.querySelector(".lv-chip.msc")).click(); true`);
        await new Promise((r) => setTimeout(r, 600));
        const lines = await js(`[...document.querySelectorAll(".r-detail .t-line")].map((l) => l.dataset.k).join(",")`);
        check(`teacher view: a row opens one line per level (${lines})`, /bsc/.test(lines) && /msc/.test(lines), Date.now());
        await shot("2e_teacher_light");
        await js(`document.querySelector('#req-filter [data-tf="msc"]').click(); true`);
        await new Promise((r) => setTimeout(r, 600));
        const only = await js(`[...new Set([...document.querySelectorAll("#requests .lv-chip, .r-detail .t-line")].map((c) => c.classList.contains("t-line") ? c.dataset.k : [...c.classList].find((k) => k !== "lv-chip" && k !== "started" && k !== "done")))].join(",")`);
        check(`teacher view: the filter MSc shows only the MSc chips and lines (${only})`, only === "msc", Date.now());
        await shot("2e2_teacher_msc");
        await js(`document.querySelector('#req-filter [data-tf="all"]').click(); true`);
        await new Promise((r) => setTimeout(r, 400));
      }
      await js(`pref("theme", "dark"); applyTheme("dark"); renderMenu(); true`);
      await new Promise((r) => setTimeout(r, 800));
      await shot("2f_teacher_dark");
      await js(`pref("theme", "light"); applyTheme("light"); renderMenu(); true`);
      // the modular experiments (modules.py): a chip "NEW · n MODULES", its modules as the ways in, opened by Voila
      await js(`instr = "odin"; openReq["odin:all"] = null; renderCatalogue(); true`);
      await new Promise((r) => setTimeout(r, 500));
      const tm = Date.now();
      await js(`(() => { const r = [...document.querySelectorAll("#requests .r-row")].find((x) => x.querySelector(".lv-chip.mod")); if (r) r.click(); return !!r; })()`);
      await new Promise((r) => setTimeout(r, 600));
      const nmod = await js(`document.querySelectorAll(".r-detail .mod-line").length + " lines, options " + !!document.querySelector(".r-detail .mod-opts")`);
      check(`teacher view: the modules of the meteorite as its ways in (${nmod})`, /^6 lines, options true/.test(nmod), tm);
      check("teacher view: the beamtime of the meteorite offered under its modules (Open the beamtime, proposal 1250)",
        await js(`(() => { const b = document.querySelector('.r-detail .bt-block [data-act="file"]'); return !!b && b.dataset.proposal === "1250"; })()`), Date.now());
      // the list unfolded, and its All modules box: unticks, then ticks every module (her request of 2026-12-08)
      await js(`document.querySelector(".r-detail .mod-block").open = true; true`);
      const tickAll = await js(`(() => { const a = document.querySelector(".r-detail .mod-block input[data-tickall]"); if (!a) return "no box";
        const n = () => document.querySelectorAll(".r-detail .mod-block input[data-tick]:checked").length;
        a.click(); const off = n(); a.click(); return off + " then " + n(); })()`);
      check(`teacher view: the box All modules unticks, then ticks every module (${tickAll})`, tickAll === "0 then 6", Date.now());
      await js(`document.querySelector(".r-detail .mod-block").scrollIntoView({ block: "start" }); true`);
      await new Promise((r) => setTimeout(r, 400));
      await shot("2g_teacher_modules");
      // Full width: the page scrolls, the bar of the requests and the head of the table stay at the top
      await js(`document.querySelector("#req-wide").click(); true`);
      await new Promise((r) => setTimeout(r, 400));
      await js(`$("#pane-cat").scrollTop = 700; true`);
      await new Promise((r) => setTimeout(r, 400));
      const stick = await js(`(() => { const p = $("#pane-cat").getBoundingClientRect().top, t = document.querySelector(".req-top").getBoundingClientRect(), h = document.querySelector(".r-head").getBoundingClientRect();
        return Math.round(t.top - p) + " " + Math.round(h.top - t.bottom) + " scrolled " + $("#pane-cat").scrollTop; })()`);
      check(`Full width: the bar of the requests and the head of the table stay at the top while the page scrolls (${stick})`, /^-?[0-2] -?[0-2] scrolled [1-9]/.test(stick), Date.now());
      await shot("2g2_wide_scrolled");
      await js(`$("#pane-cat").scrollTop = 0; document.querySelector("#req-wide").click(); true`);
      await new Promise((r) => setTimeout(r, 400));
      await js(`document.querySelector('.r-detail .mod-go [data-act="module"]').click(); true`);
      const pageOk = await wait(`document.querySelectorAll(".pane .cover").length === 0 && !!document.querySelector(".pane.on webview")`, 300)
        && await (async () => { for (let i = 0; i < 240; i++) { if (await js(`document.querySelector(".pane.on webview").executeJavaScript("/module 1 of 6/i.test(document.body.innerText) && document.body.innerText.includes('Mount this sample')")`).catch(() => false)) return true; await new Promise((r) => setTimeout(r, 1000)); } return false; })();
      check("teacher view: the 6 modules opened in one Voila page (Module 1 of 6, the step Sample mounting)", pageOk, tm);
      if (!pageOk) log("  page text: " + JSON.stringify(await js(`document.querySelector(".pane.on webview") ? document.querySelector(".pane.on webview").executeJavaScript("document.body.innerText.slice(0, 3000)") : "no webview"`).catch((e) => String(e))));
      await new Promise((r) => setTimeout(r, 1500));
      await shot("2h_module_page");
      await js(`for (const k of [...tabs.keys()]) closeTab(k, { save: false }); activate("cat"); true`);
      // the class wizard: the request in modules unfolds into its modules (a ready-made selection), step 3 its settings
      const tw = Date.now();
      await js(`activate("classes"); true`);
      await new Promise((r) => setTimeout(r, 2500));
      await js(`(() => { const b = [...document.querySelectorAll("button")].find((x) => /not now/i.test(x.textContent) && x.offsetParent); if (b) b.click(); return true; })()`);
      await js(`document.querySelector("#cls-new").click(); true`);
      await new Promise((r) => setTimeout(r, 500));
      await js(`document.querySelector("#nc-title").value = "Self-test modules"; document.querySelector("#nc-next").click(); true`);
      await new Promise((r) => setTimeout(r, 600));
      const rowsM = await js(`document.querySelectorAll("#nc-pages tr.nc-mods").length`);
      await js(`(() => { const b = [...document.querySelectorAll("#nc-pages .nc-preset")].find((x) => /High school/.test(x.textContent)); if (b) b.click(); return !!b; })()`);
      await new Promise((r) => setTimeout(r, 500));
      const tickedM = await js(`document.querySelectorAll("#nc-pages tr.nc-mods input:checked").length + " ticked; " + document.querySelector("#nc-total").innerText.split("\\n")[0]`);
      check(`class wizard: the requests in modules (${rowsM} rows), a ready-made selection ticks its modules (${tickedM})`, rowsM === 4 && /^3 ticked/.test(tickedM), tw);
      const allBox = await js(`(() => { const r = [...document.querySelectorAll("#nc-pages tr.nc-mods")].find((t) => t.querySelector("details[open]"));
        const a = r && r.querySelector("input[data-allexp]"); if (!a) return "no box"; a.click();
        const on = document.querySelectorAll("#nc-pages tr.nc-mods details[open] .nc-modlist input:checked").length;
        const all = document.querySelectorAll("#nc-pages tr.nc-mods details[open] .nc-modlist input").length;
        document.querySelector("#nc-pages tr.nc-mods details[open] input[data-allexp]").click();
        return on + " of " + all + " then " + document.querySelectorAll("#nc-pages tr.nc-mods details[open] .nc-modlist input:checked").length; })()`);
      check(`class wizard: the box All modules ticks every module of the request, then none (${allBox})`, /^(\d+) of \1 then 0$/.test(allBox), Date.now());
      await js(`(() => { const b = [...document.querySelectorAll("#nc-pages .nc-preset")].find((x) => /High school/.test(x.textContent)); if (b) b.click(); return true; })()`);
      await new Promise((r) => setTimeout(r, 300));
      await js(`document.querySelector("#nc-pages tr.nc-mods details[open]").scrollIntoView({ block: "center" }); true`);
      await new Promise((r) => setTimeout(r, 300));
      await shot("2i_wizard_modules");
      await js(`document.querySelector("#nc-next").click(); true`);
      await new Promise((r) => setTimeout(r, 500));
      await js(`(() => { const f = document.querySelector(".nc-exp"); f.querySelector('[data-k="further"]').click(); return true; })()`);
      const set3 = await js(`(() => { const f = document.querySelector(".nc-exp"); return JSON.stringify({ n: document.querySelectorAll(".nc-exp").length,
        nicosOff: [...f.querySelectorAll("label")].some((l) => /NICOS/.test(l.textContent) && l.querySelector("input").disabled),
        code: !!f.querySelector('[data-k="code"]') }); })()`);
      // no code in the modules (her decision of 2026-12-08: no level 2 or 3)
      check(`class wizard step 3: the settings of the experiment, NICOS disabled, no code level offered (${set3})`, /"n":1,"nicosOff":true,"code":false/.test(set3), tw);
      await shot("2j_wizard_settings");
      await js(`document.querySelector("#nc-next").click(); document.querySelector("#nc-next").click(); true`);
      await new Promise((r) => setTimeout(r, 400));
      await shot("2k_wizard_summary");
      await js(`document.querySelector("#nc-submit").click(); true`);
      const made = await (async () => { for (let i = 0; i < 60; i++) {
        const r = await js(`T.api("GET", "/twin/classes").then((d) => { const c = d.classes.find((x) => x.title === "Self-test modules"); return c ? JSON.stringify(c.experiments) : ""; })`).catch(() => "");
        if (r) return r; await new Promise((res) => setTimeout(res, 1000)); } return ""; })();
      log("class with modules: " + made);
      check("class wizard: the class is created with its modules, built for its options (further, no code)",
        /meteorite_water/.test(made) && /"code":1/.test(made) && /"further":true/.test(made) && /experiment.ipynb#m3_tomography/.test(made), tw);
      await new Promise((r) => setTimeout(r, 1000));
      await shot("2l_class_detail");
      await js(`activate("cat"); true`);
      await js(`T.teacher("", false).then((r) => { if (r.user) user = r.user;
        pref("level", "bsc"); teacherMenu(); renderMenu(); renderCatalogue(); return true; })`);
      await new Promise((r) => setTimeout(r, 800));
    }
    await shot("2b_catalogue_bsc");
    {   // a student (grade Trainee): the briefing of the meteorite offers the modules of the grade (bsc: up to the clasts, and the game)
      const ts = Date.now();
      const before = await js(`JSON.stringify(openReq["odin:bsc"] || null)`);     // (the briefing open before: kept)
      await js(`instr = "odin"; renderCatalogue(); true`);
      let nst = 0;
      for (let k = 0; k < 10 && !nst; k++) {
        await new Promise((r) => setTimeout(r, 700));
        const info = await js(`(() => { if (!document.querySelector('.r-detail[data-key="odin/exercises/meteorite_imaging"]')) {
          const r = document.querySelector('#requests .r-row[data-key="odin/exercises/meteorite_imaging"]'); if (r) r.click(); }
          return currentLevel() + " " + document.querySelectorAll("#requests .r-row").length + " rows, open " + JSON.stringify(openReq) + ", modular " + !!(catalogue.exercises.find((e) => e.dir === "odin/exercises/meteorite_imaging") || {}).modular; })()`);
        nst = await js(`document.querySelectorAll(".r-detail .mod-line").length`);
        if (k === 0 || nst) log("student modules: " + info + " -> " + nst);
      }
      check(`student (Trainee): the briefing of the meteorite offers its modules of the grade (${nst})`, nst === 4, ts);
      await js(`(document.querySelector(".r-detail .mod-block") || document.body).scrollIntoView({ block: "center" }); true`);
      await new Promise((r) => setTimeout(r, 400));
      await shot("2bm_student_modules");
      await js(`openReq["odin:bsc"] = ${before}; openReq["odin:all"] = null; renderCatalogue(); true`);
      await new Promise((r) => setTimeout(r, 400));
    }
    {   // one screen, no scrolling of the page: the table of the requests in view at laptop sizes (her remark, 2026-11-27)
      const ts = Date.now(), res = [];
      const keep = await js(`JSON.stringify(openReq["odin:bsc"] || null)`);        // (the briefing open: put back after)
      await js(`openReq["odin:bsc"] = null; instr = "odin"; renderCatalogue(); true`);
      for (const [w, h] of [[1280, 720], [1366, 768], [1536, 864]]) {
        win.setSize(w, h); await new Promise((r) => setTimeout(r, 800));
        res.push(`${w}x${h}: ` + await js(`(() => { const p = document.querySelector("#pane-cat"), r = document.querySelector("#requests");
          const rr = r.getBoundingClientRect(), row = r.querySelector(".r-row");
          const scroll = p.scrollHeight > p.clientHeight + 2 || document.scrollingElement.scrollHeight > innerHeight + 2;
          return (scroll ? "PAGE SCROLLS" : "ok") + (row && row.getBoundingClientRect().bottom <= innerHeight ? "" : " FIRST ROW HIDDEN") +
            " (table " + Math.round(rr.top) + "-" + Math.round(rr.bottom) + " of " + innerHeight + ")"; })()`));
        await shot(`2s_catalogue_${w}x${h}`);
      }
      win.setSize(1400, 900); await new Promise((r) => setTimeout(r, 600));
      await js(`openReq["odin:bsc"] = ${keep}; renderCatalogue(); true`); await new Promise((r) => setTimeout(r, 400));
      check(`the catalogue fits the window, the requests in view (${res.join(" | ")})`, res.every((x) => /: ok \(/.test(x)), ts);
    }
    if (process.env.TWIN_APP_SELFTEST_ONLY === "catalogue") throw { stack: "TWIN_APP_SELFTEST_ONLY=catalogue: the catalogue only", resume: true };
    await js(`showAllRequests(); true`);       // (the former pages, hidden in the catalogue since 2026-12-08)
    const t1 = Date.now();
    await pagedRequest("bsc");
    await js(`document.querySelector('[data-act="open"][data-mode="bsc"]').click(); true`);
    check("page loaded", await wait(`document.querySelectorAll(".pane .cover").length === 0 && document.querySelectorAll(".pane webview").length === 1`, 300), t1);
    await new Promise((r) => setTimeout(r, 4000));
    await shot("3_exercise");
    await js(`document.querySelector(".pane.on webview").executeJavaScript(
      "var q = document.querySelectorAll('.twq')[1]; if (q) { q.scrollIntoView(); var i = q.querySelector('input');" +
      " i.value = '4.05'; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true}));" +
      " setTimeout(function () { q.querySelector('button').click(); }, 500); } !!q")`);
    await new Promise((r) => setTimeout(r, 3500));
    await shot("3b_question");
    await js(`document.querySelector(".pane.on webview").executeJavaScript(
      "var i = document.querySelector('img[alt]'); if (i) i.scrollIntoView(); !!(i && i.naturalWidth)").then(String)`)
      .then((r) => log("figure shown: " + r));
    await new Promise((r) => setTimeout(r, 1000));
    await shot("3c_figure");
    for (let i = 0; i < 180; i++) {          // (the widgets of the page come after its loading; slow on a busy computer)
      if (await js(`document.querySelector(".pane.on webview").executeJavaScript("[...document.querySelectorAll('button')].some(x => x.textContent.includes('Submit my work'))")`).catch(() => false)) break;
      await new Promise((r) => setTimeout(r, 1000));
    }
    await js(`document.querySelector(".pane.on webview").executeJavaScript(
      "var b = [...document.querySelectorAll('button')].find(x => x.textContent.includes('Submit my work'));" +
      " if (b) { b.scrollIntoView(); b.click(); } b ? true : [...document.querySelectorAll('button')].slice(-3).map(x => x.textContent).join(' | ')")`)
      .then((r) => log("submit button: " + r));
    await new Promise((r) => setTimeout(r, 3000));
    await shot("3d_submitted");
    let zips = [];
    for (let i = 0; i < 20 && !zips.length; i++) {      // (the file is made by the kernel, then downloaded)
      zips = fs.readdirSync(out).filter((f) => f.startsWith("download_") && f.endsWith(".zip"));
      if (!zips.length) await new Promise((r) => setTimeout(r, 1000));
    }
    check(`Submit my work: the file to save is offered at once (${zips.join(", ") || "nothing downloaded"})`, zips.length > 0, Date.now());
    await js(`document.querySelector("#tab-cat").click(); true`);
    await new Promise((r) => setTimeout(r, 1500));
    await js(`document.querySelector('#menu-grades [data-level="msc"]').click(); true`);
    await wait(`document.querySelectorAll("#requests .r-row").length > 0`, 20);
    await js(`if (!document.querySelector(".r-detail")) { const n = document.querySelector("#requests .r-st.next"); const r = n ? n.closest(".r-row") : document.querySelector("#requests .r-row:not(.dim)"); if (r) r.click(); } true`);
    await pagedRequest("msc");
    await wait(`!!document.querySelector('[data-act="open"][data-mode="msc"]')`, 20);
    const t2 = Date.now();
    await js(`document.querySelector('[data-act="open"][data-mode="msc"]').click(); true`);
    check("notebook loaded", await wait(`document.querySelectorAll(".pane .cover").length === 0 && document.querySelectorAll(".pane webview").length === 2`, 300), t2);
    const t3 = Date.now();
    // at opening: the cells before the measurements run (up to the cell marked run_at_open: stop), none after;
    // every code cell read-only (MSc: nothing to write); the notebook shown from its top
    const nbState = `document.querySelectorAll(".pane.on webview")[0].executeJavaScript("(() => { const w = window.jupyterapp && window.jupyterapp.shell.currentWidget; if (!w || !w.content) return 'none'; const all = w.content.widgets; const k = all.findIndex(c => { const m = c.model.getMetadata ? c.model.getMetadata('twin') : null; return m && m.run_at_open === 'stop'; }); const stop = k < 0 ? all.length : k; const code = (a) => a.filter(c => c.model.type === 'code' && c.model.sharedModel.source.trim()); const before = code(all.slice(0, stop)), after = code(all.slice(stop)).filter(c => { const t = c.model.getMetadata ? c.model.getMetadata('twin') : null; return !(t && t.run_at_open === 'always'); }); const done = before.filter(c => c.model.executionCount).length; const late = after.filter(c => c.model.executionCount).length; const errs = before.filter(c => c.model.outputs.toJSON().some(o => o.output_type === 'error')).length; const ro = code(all).filter(c => c.readOnly).length; return done + '/' + before.length + ' errors ' + errs + ' after ' + late + ' readonly ' + ro + '/' + code(all).length + ' active ' + w.content.activeCellIndex; })()")`;
    let st = "";
    for (let i = 0; i < 300; i++) {
      st = await js(nbState).catch(() => "?");
      const m = /^(\d+)\/(\d+)/.exec(st);
      if (m && +m[1] === +m[2] && +m[2] > 0) break;
      await new Promise((r) => setTimeout(r, 1000));
    }
    await new Promise((r) => setTimeout(r, 2000));
    st = await js(nbState).catch(() => "?");
    const m = /^(\d+)\/(\d+) errors (\d+) after (\d+) readonly (\d+)\/(\d+) active (\d+)/.exec(st);
    check(`notebook at opening: the cells before the measurements run, none after (${st})`,
      !!m && m[1] === m[2] && m[3] === "0" && m[4] === "0", t3);
    check(`MSc notebook: every code cell locked (${m ? m[5] + "/" + m[6] : "?"})`, !!m && m[5] === m[6], t3);
    check(`notebook shown from its top (active cell ${m ? m[7] : "?"})`, !!m && m[7] === "0", t3);
    // the first cells are drawn at once, without leaving the tab and coming back (they stayed blank, 2026-11-12)
    await new Promise((r) => setTimeout(r, 6000));       // (the loop keeping the notebook at its top: 8 s)
    await shot("5a_notebook_opened");
    const drawn = await js(`document.querySelectorAll(".pane.on webview")[0].executeJavaScript("(() => { const c = window.jupyterapp.shell.currentWidget.content.widgets.slice(0, 2); return c.filter(x => { const r = x.node.getBoundingClientRect(); return x.node.isConnected && r.height > 10 && r.top < innerHeight && r.bottom > 0 && x.node.innerText.trim().length > 0; }).length; })()")`).catch(() => "?");
    check(`notebook at opening: its first cells drawn and in view (${drawn}/2)`, drawn === 2, t3);
    // a double click on a locked text cell leaves it rendered (no raw markdown)
    await js(`(() => { const v = document.querySelectorAll(".pane.on webview")[0]; return v.executeJavaScript("(() => { const n = window.jupyterapp.shell.currentWidget.content; const c = n.widgets.find(x => x.model.type === 'markdown' && x.readOnly); c.node.querySelector('.jp-MarkdownOutput').dispatchEvent(new MouseEvent('dblclick', { bubbles: true })); return true; })()"); })()`).catch(() => {});
    await new Promise((r) => setTimeout(r, 500));
    const raw = await js(`document.querySelectorAll(".pane.on webview")[0].executeJavaScript("window.jupyterapp.shell.currentWidget.content.widgets.filter(c => c.model.type === 'markdown' && !c.rendered).length")`).catch(() => "?");
    check(`MSc notebook: a locked text cell stays rendered on a double click (${raw} shown raw)`, raw === 0, t3);
    // the hidden code of the questions and buttons is not shown at all (not even its folded bar)
    const folded = await js(`document.querySelectorAll(".pane.on webview")[0].executeJavaScript("[...document.querySelectorAll('.jp-InputPlaceholder')].filter(e => e.offsetParent !== null).length + '/' + document.querySelectorAll('.jp-InputPlaceholder').length")`).catch(() => "?");
    check(`MSc notebook: no folded code bar shown (${folded} visible)`, /^0\/[1-9]/.test(folded), t3);
    // typed as a student would: click into a code cell, type; its code must not change
    const cellSrc = `document.querySelectorAll(".pane.on webview")[0].executeJavaScript("(() => { const w = window.jupyterapp.shell.currentWidget; const c = w.content.widgets.find(c => c.model.type === 'code' && c.model.sharedModel.source.trim()); return c.model.sharedModel.source; })()")`;
    const srcBefore = await js(cellSrc).catch(() => "?");
    await js(`document.querySelectorAll(".pane.on webview")[0].executeJavaScript("(() => { const w = window.jupyterapp.shell.currentWidget; const i = w.content.widgets.findIndex(c => c.model.type === 'code' && c.model.sharedModel.source.trim()); w.content.activeCellIndex = i; w.content.mode = 'edit'; w.content.widgets[i].editor.focus(); return i; })()")`);
    await new Promise((r) => setTimeout(r, 500));
    await js(`document.querySelectorAll(".pane.on webview")[0].focus(); true`);
    const inEditor = await js(`document.querySelectorAll(".pane.on webview")[0].executeJavaScript("!!(document.activeElement && document.activeElement.closest('.cm-content'))")`).catch(() => false);
    await js(`(() => { const v = document.querySelectorAll(".pane.on webview")[0];
      for (const ch of "TYPED") { v.sendInputEvent({ type: "keyDown", keyCode: ch }); v.sendInputEvent({ type: "char", keyCode: ch }); v.sendInputEvent({ type: "keyUp", keyCode: ch }); }
      v.sendInputEvent({ type: "keyDown", keyCode: "Backspace" }); v.sendInputEvent({ type: "keyUp", keyCode: "Backspace" });
      v.insertText("PASTED"); return true; })()`);
    await new Promise((r) => setTimeout(r, 1500));
    const srcAfter = await js(cellSrc).catch(() => "?");
    check(`MSc notebook: keys typed in a code cell change nothing (cursor in the cell: ${inEditor}; ${srcAfter === srcBefore ? "unchanged" : "the cell was changed"})`,
      inEditor === true && srcBefore !== "?" && srcAfter === srcBefore, t3);
    await js(`document.querySelectorAll(".pane.on webview")[0].executeJavaScript("(() => { const w = window.jupyterapp.shell.currentWidget; w.content.mode = 'command'; w.content.activeCellIndex = 0; w.content.widgets.forEach(c => { if (c.model.type === 'markdown') c.rendered = true; }); w.content.scrollToCell(w.content.widgets[0]); return true; })()")`);
    await new Promise((r) => setTimeout(r, 2000));
    await shot("5_notebook");
    await js(`document.querySelectorAll(".pane.on webview")[0].executeJavaScript("(() => { const w = window.jupyterapp.shell.currentWidget; const c = w.content.widgets; w.content.scrollToCell(c[c.length - 1], 'end'); return true; })()")`).catch(() => {});
    await new Promise((r) => setTimeout(r, 2000));
    await shot("5b_notebook_end");
    await panelTyping("5d_code");
    await openMsc("clean");
    await panelTyping("5c_clean");

    await js(`document.querySelectorAll(".pane.on webview")[0].executeJavaScript("(() => { const w = window.jupyterapp.shell.currentWidget; w.content.scrollToCell(w.content.widgets[0], 'start'); return true; })()")`).catch(() => {});
    // the sample builder (/twin/builder), opened for ODIN and a proposal (as from a beamtime notebook): start from the
    // first example of the gallery, its 3D view, then step 3 (checks); then the LoKI page and its first sample
    const t4 = Date.now();
    await js(`openTab("/twin/builder?instrument=odin&proposal=1234", "page", "Sample builder"); true`);
    check("sample builder loaded", await wait(`document.querySelectorAll(".pane .cover").length === 0`, 180), t4);
    const sb = (code) => js(`document.querySelector(".pane.on webview").executeJavaScript(${JSON.stringify(code)})`);
    const until = async (code, s) => { for (let i = 0; i < s; i++) { if (await sb(code).catch(() => false)) return true; await new Promise((r) => setTimeout(r, 1000)); } return false; };
    check("builder: gallery filled", await until(`document.querySelectorAll('#gallery .card').length > 1`, 60), t4);
    await sb(`(() => { const c = [...document.querySelectorAll('#gallery .card')].find(x => !x.querySelector('.ph')); if (c) c.click(); return !!c; })()`);
    // the 3D view, or its note when there is no WebGL (the GitHub runners have no GPU)
    check("builder: a sample loaded, 3D view drawn (or the no-WebGL note)", await until(`document.querySelectorAll('#tree li').length > 0 && !!document.querySelector('#viewer canvas, #viewer .nogl')`, 120), t4);
    await sb(`document.querySelector('#steps [data-step="3"]').click(); true`);
    check("builder: checks computed", await until(`document.querySelectorAll('#checks li').length > 0 && !document.querySelector('#checks li.wait')`, 180), t4);
    await new Promise((r) => setTimeout(r, 2000));
    await shot("6_sample_builder");
    // step 4 (fit to my data) is hidden for now (FEUILLE_DE_ROUTE.md): three steps only
    check("builder: three steps (fit to my data hidden)", await sb(`[...document.querySelectorAll('#steps [data-step]')].filter(b => b.offsetParent).length === 3`), t4);
    const tLoki = Date.now();
    await js(`openTab("/twin/builder?instrument=loki&proposal=3001", "page", "Sample builder"); true`);
    check("LoKI builder: gallery filled", await until(`document.querySelectorAll('#gallery .card').length > 1`, 90), tLoki);
    await new Promise((r) => setTimeout(r, 1500));
    await shot("6b_sample_builder_loki");
    await js(`document.querySelector("#tab-cat").click(); true`);
    await new Promise((r) => setTimeout(r, 2500));
    await shot("4_catalogue_again");
    log("progress: " + await js(`[...document.querySelectorAll(".r-st")].slice(0, 3).map(s => s.textContent).join(" | ")`));
    // Start again: the MSc (a notebook copy) and the BSc (submitted), each in its role: back to "Not started"
    // (the briefing shows the chapter opened last at that level)
    await js(`window.confirm = () => true; true`);
    const states = [];
    for (const mode of ["msc", "bsc"]) {
      await js(`document.querySelector('#menu-grades [data-level="${mode}"]').click(); true`);
      await wait(`document.querySelectorAll("#requests .r-row").length > 0`, 20);
      await js(`if (!document.querySelector(".r-detail")) { const n = document.querySelector("#requests .r-st.next"); const r = n ? n.closest(".r-row") : document.querySelector("#requests .r-row:not(.dim)"); if (r) r.click(); } true`);
      await wait(`!!document.querySelector(".r-detail [data-act]")`, 20);
      await pagedRequest(mode);
      const ok = await js(`(() => { const b = document.querySelector('.r-detail [data-act="reset"][data-mode="${mode}"]'); if (b) b.click(); return !!b; })()`);
      await new Promise((r) => setTimeout(r, 4000));
      log(`start again ${mode}: button ${ok}`);
      states.push(await js(`document.querySelector(".r-detail") && !document.querySelector(".r-detail .b-where") ? "Not started" : (document.querySelector(".r-detail .b-where") || {}).textContent || "?"`));
    }
    const after = states.join(" | ");
    check("started again (" + after + ")", after === "Not started | Not started", Date.now());
    await shot("7_started_again");
    // the free beamtime: a new proposal each time (user office of the twin), then an imported proposal (the lead
    // scientist's grade: the free beamtime is shown at the end of the list of requests)
    await js(`document.querySelector('#menu-grades [data-level="beamtime"]').click(); true`);
    await wait(`!!document.querySelector('#free [data-act="newfree"]')`, 20);
    const t5 = Date.now();
    const newProposal = async (act, title, id, samples) => {
      await js(`document.querySelector('#free [data-act="${act}"]').click(); true`);
      await new Promise((r) => setTimeout(r, 800));
      await js(`document.querySelector("#p-title").value = ${JSON.stringify(title)};
        document.querySelector("#p-id").value = ${JSON.stringify(id)};
        document.querySelector("#p-samples").value = ${JSON.stringify(samples)};
        document.querySelector("#p-form").requestSubmit(); true`);
      return wait(`!document.querySelector("#proposal").open || document.querySelector("#p-error").textContent !== ""`, 60);
    };
    await newProposal("newfree", "Does a weld change the texture of steel?", "", "");
    await wait(`[...document.querySelectorAll(".tab span:nth-child(2)")].some(s => /ODIN · 9/.test(s.textContent))`, 20);   // (the tab comes just after the dialog closes)
    const tabsAfter = await js(`[...document.querySelectorAll(".tab span:nth-child(2)")].map(s => s.textContent).join(" | ")`);
    check("free beamtime: a new proposal, its notebook opened (" + tabsAfter + ")", /ODIN · 9\d{5}/.test(tabsAfter), t5);
    await wait(`document.querySelectorAll(".pane .cover").length === 0`, 300);
    await new Promise((r) => setTimeout(r, 4000));
    // the page without code of the free beamtime (Voila, since 2026-12-03): shown from its top, with the number of
    // its proposal (in its address, and written in the page once it has run)
    let freeInfo = "?";
    for (let i = 0; i < 120; i++) {
      freeInfo = await js(`document.querySelector(".pane.on webview").executeJavaScript("(() => { const m = location.search.match(/proposal=(\\\\d+)/); return (m ? m[1] : 'none') + '|' + window.scrollY + '|' + (m && document.body.innerText.includes(m[1]) ? 'shown' : 'not shown'); })()")`).catch(() => "?");
      if (/\|shown$/.test(freeInfo)) break;
      await new Promise((r) => setTimeout(r, 1000));
    }
    const [freeNum, freeScroll, freeShown] = freeInfo.split("|");
    check(`beamtime page shown from its top (scroll ${freeScroll})`, freeScroll === "0", t5);
    check(`free beamtime: the page has its number (${freeNum}, ${freeShown})`, /^9\d{5}$/.test(freeNum || "") && freeShown === "shown", t5);
    await shot("8_free_beamtime");
    await js(`document.querySelector("#tab-cat").click(); true`);
    await new Promise((r) => setTimeout(r, 2000));
    await newProposal("newfree", "A second free beamtime", "", "");
    await js(`document.querySelector("#tab-cat").click(); true`);
    await new Promise((r) => setTimeout(r, 2000));
    const ids = await js(`[...document.querySelectorAll("#free .props .pid")].map(s => s.textContent).join(" ")`);
    check("free beamtime: each one is a new proposal, listed (" + ids + ")", ids.split(" ").filter(Boolean).length === 2
          && new Set(ids.split(" ")).size === 2, t5);
    await newProposal("import", "Residual strain in a turbine blade", "2025123", "Turbine blade, nickel alloy; Ni");
    await js(`document.querySelector("#tab-cat").click(); true`);
    await new Promise((r) => setTimeout(r, 2000));
    const listed = await js(`[...document.querySelectorAll("#free .props li")].map(li => [...li.querySelectorAll("span")].map(x => x.textContent.trim()).join(" ")).join(" / ")`);
    check("imported proposal listed (" + listed + ")", /2025123 Residual strain in a turbine blade imported/.test(listed), t5);
    await newProposal("import", "Again", "1234", "");
    const refused = await js(`document.querySelector("#p-error").textContent`);
    check("the number of an exercise cannot be imported (" + refused + ")", /proposal of an exercise/.test(refused), t5);
    await new Promise((r) => setTimeout(r, 500));
    await shot("9b_import_refused");
    await js(`document.querySelector("#p-cancel").click(); true`);
    await new Promise((r) => setTimeout(r, 500));
    await js(`document.querySelector("#free").scrollIntoView({ block: "center" }); true`);
    await new Promise((r) => setTimeout(r, 7000));      // (after the toasts)
    await shot("9_proposals");
  } catch (e) {
    if (e && e.resume) log(e.stack);
    else { log("ERROR " + e.stack); failed = true; }
  }
  try { removeTestWork(); } catch (e) { log("could not remove " + testWork + " (still in use): removed by the next self-test"); }
  log(failed ? "SELFTEST FAILED" : "SELFTEST PASSED");
  process.exitCode = failed ? 1 : 0;
  win.__closing = true;
  win.destroy();
}

app.setAppUserModelId("dk.dtu.access.twins");   // its own icon and group in the Windows taskbar
app.whenReady().then(() => {
  session.fromPartition("persist:twins").on("will-download", (_e, item) => {
    if (process.env.TWIN_APP_SELFTEST) {     // self-test: no window, the file goes to the folder of the screenshots
      item.setSavePath(path.join(process.env.TWIN_APP_SELFTEST, "download_" + item.getFilename()));
      return;
    }
    item.setSaveDialogOptions({ title: "Save the file for your teacher",
                                defaultPath: path.join(app.getPath("documents"), item.getFilename()) });
  });
  startBackend();
  createWindow();
  if (process.env.TWIN_APP_SELFTEST) {   // painted, but out of the screen and out of the taskbar
    win.setSkipTaskbar(true);
    win.setPosition(-20000, 0);
    const show = win.showInactive.bind(win);
    win.show = () => show();
    win.once("ready-to-show", () => selftest(process.env.TWIN_APP_SELFTEST));
  }
});

app.on("window-all-closed", async () => {
  if (backend) await backend.stop();
  app.exit(process.exitCode || 0);
});

if (!app.requestSingleInstanceLock()) app.quit();
else app.on("second-instance", () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
