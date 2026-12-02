// The builder is "ready" when the pictures the user sees at first have arrived: the thumbnails of the gallery (made by
// the server, builder_api.thumb), the 3D view of the sample, the radiograph, every other <img> on screen. Until then
// the page that opened it (a tab of the app, app/shell/app.js; a tab of the class page, tree-lab.html) keeps its
// loading screen, and the tour does not start (help.js): her request of 2026-12-02. The page says it wants this with window.__twinHoldCover (set in the
// <head> of index.html and loki.html); it says it is ready with window.__twinReady = true and the event "twin-ready".
// Never held for good: ready after MAX_MS whatever happens (a picture that never comes, a server that does not answer).

const MAX_MS = 45000;

function onScreen(img) {
  if (!img.getAttribute("src")) return false;
  if (img.closest("details:not([open])") || img.closest(".hidden")) return false;
  const r = img.getBoundingClientRect();
  return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth;
}

function arrived(img) {
  if (img.complete) return Promise.resolve();
  return new Promise((ok) => { img.addEventListener("load", ok, { once: true }); img.addEventListener("error", ok, { once: true }); });
}

let done = false;
export function markReady() {
  if (done) return;
  done = true;
  window.__twinReady = true;
  window.dispatchEvent(new Event("twin-ready"));
}

// called once the page has drawn its parts (the end of main(), whatever its outcome); working(): true while the page
// still builds something it shows (the 3D view of the ODIN builder, asked to the server)
export async function picturesReady(working = () => false) {
  const late = setTimeout(markReady, MAX_MS);
  await new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok)));    // (the layout of the new parts)
  while (working() && !done) await new Promise((ok) => setTimeout(ok, 200));
  // the images shown now; a picture put on screen while they arrive (a radiograph after the 3D view) is awaited too
  for (let round = 0; round < 3 && !done; round++) {
    const imgs = [...document.querySelectorAll("img")].filter(onScreen).filter((i) => !i.complete);
    if (!imgs.length) break;
    await Promise.all(imgs.map(arrived));
    await new Promise((ok) => setTimeout(ok, 150));
  }
  clearTimeout(late);
  markReady();
}
