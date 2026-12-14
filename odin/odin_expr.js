// The expression line of the image calculator (kit.image_calculator, module 1 of the meteorite; her request of
// 2026-12-14: the student must be able to place the cursor himself, ◀ ▶ alone were not enough). The keys of the
// expression ("A", "−", "(", ...) with the yellow cursor between them: a click places the cursor in the gap nearest
// to it; once clicked, ← → Home End move it, Backspace and Delete remove a key. Model: tokens (list of str), pos
// (the cursor: how many keys before it), shared with Python, which inserts the keys of the keypad at pos.
function el(tag, attrs = {}, parent = null) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === "text") e.textContent = v; else e.setAttribute(k, v); }
  if (parent) parent.appendChild(e);
  return e;
}

function render({ model, el: root }) {
  const box = el("div", { class: "ex-line", tabindex: "0", title: "click between two keys to place the cursor there" }, root);
  el("small", { class: "ex-help", text: "Click in the expression to place the cursor (yellow), or use ◀ ▶ (or the arrow keys "
    + "of the keyboard): a key goes in there, ⌫ removes the key before it." }, root);
  let spans = [];

  function draw() {
    const toks = model.get("tokens") || [];
    const pos = Math.max(0, Math.min(model.get("pos"), toks.length));
    box.innerHTML = "";
    spans = [];
    toks.forEach((t, i) => {
      if (i === pos) el("span", { class: "ex-caret" }, box);
      spans.push(el("span", { class: "ex-tok", text: t }, box));
    });
    if (pos === toks.length) el("span", { class: "ex-caret" }, box);
    if (!toks.length) el("span", { class: "ex-empty", text: "(press the keys of your images and signs)" }, box);
  }

  function set(tokens, pos) {
    model.set("tokens", tokens);
    model.set("pos", Math.max(0, Math.min(pos, tokens.length)));
    model.save_changes();
    draw();
  }

  // the gap nearest to the click: the keys of the earlier lines, then those of the same line left of the click
  box.addEventListener("pointerdown", (ev) => {
    const toks = model.get("tokens") || [];
    let n = 0;
    for (const s of spans) {
      const r = s.getBoundingClientRect();
      if (r.bottom < ev.clientY || (ev.clientY >= r.top && ev.clientY <= r.bottom && (r.left + r.right) / 2 < ev.clientX)) n++;
    }
    set(toks, n);
    box.focus();
  });
  box.addEventListener("keydown", (ev) => {
    const toks = [...(model.get("tokens") || [])], p = model.get("pos");
    if (ev.key === "ArrowLeft") set(toks, p - 1);
    else if (ev.key === "ArrowRight") set(toks, p + 1);
    else if (ev.key === "Home") set(toks, 0);
    else if (ev.key === "End") set(toks, toks.length);
    else if (ev.key === "Backspace" && p > 0) { toks.splice(p - 1, 1); set(toks, p - 1); }
    else if (ev.key === "Delete" && p < toks.length) { toks.splice(p, 1); set(toks, p); }
    else return;
    ev.preventDefault();
  });
  model.on("change:tokens", draw);
  model.on("change:pos", draw);
  draw();
}
export default { render };
