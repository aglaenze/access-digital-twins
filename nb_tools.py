"""Buttons and checks for the notebooks of the exercises (MSc, beamtime, free beamtime).

    import nb_tools
    nb_tools.nicos("odin")                         # the button Open NICOS (MSc: part 0, measure yourself)
    nb_tools.proposal("odin/exercises/iron_bragg_edges/beamtime.md")   # the proposal sheet, folded
    nb_tools.sample_builder("odin", "1234")           # the sample builder of this instrument and proposal
    nb_tools.proposal_sample("odin/exercises/meteorite_imaging")   # the sample of the proposal, drawn; change it
    nb_tools.choose_request("odin/exercises/magnet_imaging")   # a beamtime for two clients: the student picks one
    nb_tools.request_chooser("odin/exercises/magnet_imaging", "bsc")   # the same for a page (BSc) or notebook (MSc)
    nb_tools.request_banner("odin/exercises/magnet_imaging", "bsc", "magnet_solenoid")   # top of the page of one
    nb_tools.imported_samples("odin", "2025123")    # an imported proposal: a button per sample still to build
    nb_tools.need_measurements(FOLDER, "odin")     # stops the notebook, clearly, while there is nothing to analyze
    nb_tools.help_tip("What happens here, and how")  # a small "?" that opens a short explanation (HTML string)
    nb_tools.loading("Building the list of samples")  # a spinner with what is happening (HTML string)
    nb_tools.axes("odin")                            # the axes of the twin (x, y, z), a small drawing

The buttons are links: in the app they open a tab (NICOS: on the desktop of this computer, or the control room of the
container; the sample builder: its page); in a browser, a new tab.
"""
import glob
import html
import os

from IPython.display import HTML, Markdown, display

ROOT = os.path.dirname(os.path.abspath(__file__))
try:                     # the conda environment on the PATH, even in a kernel started without activating it (NCrystal)
    import sys as _sys
    if ROOT not in _sys.path:
        _sys.path.insert(0, ROOT)
    import mcstas_env as _env
    _env.setup(compiler=False)
except Exception:
    pass
NAMES = {"odin": "ODIN", "loki": "LoKI"}
STYLE = ("display:inline-block; padding:9px 16px; margin:4px 8px 4px 0; border-radius:6px; font-weight:600; "
         "font-size:14px; text-decoration:none; font-family:'IBM Plex Sans', 'Segoe UI', sans-serif;")
MAIN = STYLE + "background:#1B1F24; color:#fff; border:1px solid #1B1F24;"
SECOND = STYLE + "background:#fff; color:#1B1F24; border:1px solid #BFC5BC;"


# Text boxes written by the user grow with their text (never a scroll bar inside): CSS field-sizing (Chromium: the
# app, Chrome, Edge), and the number of rows recomputed from the text for the other browsers.
AUTOGROW_CSS = ("<style>.tw-autogrow textarea {field-sizing: content; height: auto !important; min-height: 3.2em; "
                "overflow-y: auto; resize: vertical}</style>")


def autogrow(box, chars=95, min_rows=2):
    """Makes an ipywidgets Textarea grow with its text (add AUTOGROW_CSS once to the page)."""
    box.add_class("tw-autogrow")
    box.layout.height = None

    def fit(_=None):
        lines = (box.value or box.placeholder or "").split("\n")
        box.rows = max(min_rows, sum(max(1, -(-len(x) // chars)) for x in lines) + 1)

    box.observe(fit, "value")
    fit()
    return box


def _button(label, href, main=False):
    return f'<a href="{href}" target="_blank" style="{MAIN if main else SECOND}">{html.escape(label)}</a>'


def _centered(button, note):
    display(HTML(f'<div style="text-align:center; margin:28px 0 30px">{button}'
                 f'<div style="color:#566057; font-size:13px; margin-top:6px">{html.escape(note)}</div></div>'))


def nicos(instr):
    """The button Open NICOS of an instrument (centered)."""
    _centered(_button(f"Open NICOS ({NAMES.get(instr, instr)})",
                      f"/voila/render/container/open_nicos.ipynb?instrument={instr}", main=True),
              "NICOS opens in about a minute, logged in.")


def builder_url(instr):
    """The sample builder of an instrument: the page of the app (builder/, served by container/twin_app.py; ODIN:
    builder/index.html, LoKI: builder/loki.html, chosen by ?instrument=)."""
    return "/twin/builder"


def sample_builder(instr, proposal=""):
    """The button Sample builder (centered), for this instrument and proposal: nothing to choose on the page."""
    _centered(_button("Sample builder", f"{builder_url(instr)}?instrument={instr}&proposal={proposal}",
                      main=True),
              "Design your sample (a piece of any shape, objects in it, grains placed at random; or kinds of particles), "
              "start from an example or a model, then save it "
              "with your proposal: it appears on the sample changer of NICOS.")


def sample_picture(instr, spec, hidden=()):
    """(error, picture) of a sample: the drawing of sample_library.draw as an IPython Image (twice the resolution,
    shown at its normal size, as sample_library.show), or the error as text (its type, message and the place in the
    code where it happened). The figure is always closed: an empty figure is never left to the page."""
    import sys
    import contextlib
    import io
    import struct
    import traceback
    import warnings
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import sample_library as sl
    import matplotlib.pyplot as plt
    from IPython.display import Image
    fig = plt.figure(figsize=(10, 3.8))
    try:
        # the messages of the libraries (e.g. "NCrystal WARNING: Discarding 52 edges...") are not for the students
        with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()),                 contextlib.redirect_stderr(io.StringIO()):
            warnings.simplefilter("ignore")
            sl.draw(instr, spec, hidden=hidden, fig=fig)
            buf = io.BytesIO()
            fig.savefig(buf, format="png", dpi=2 * fig.dpi, bbox_inches="tight")
        data = buf.getvalue()
        return None, Image(data=data, width=struct.unpack(">I", data[16:20])[0] // 2)
    except Exception as e:
        where = traceback.extract_tb(e.__traceback__)[-1]
        return f"{type(e).__name__}: {e} ({os.path.basename(where.filename)}, line {where.lineno})", None
    finally:
        plt.close(fig)


def draw_error(instr, spec, hidden=(), show=True):
    """Draws a sample and shows it (show=True); returns None, or the error as text (sample_picture)."""
    err, img = sample_picture(instr, spec, hidden)
    if img is not None and show:
        display(img)
    return err


def _mime(obj):
    """An output of an ipywidgets Output (the format of its .outputs) from a display object."""
    from IPython.core.interactiveshell import InteractiveShell
    data, metadata = InteractiveShell.instance().display_formatter.format(obj)
    return dict(output_type="display_data", data=data, metadata=metadata)


_WATCHERS = {}                  # {exercise: threading.Event}: the watcher of the samples of each notebook section


def _exercise(exercise):
    import yaml
    with open(os.path.join(ROOT, exercise, "exercise.yml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def _requests(ex):
    """The requests of a beamtime made for several clients (exercise.yml, story: entries with a sample), else []."""
    st = ex.get("story") or []
    st = [x for x in (st if isinstance(st, list) else [st]) if x.get("sample")]
    return st if len(st) > 1 else []


def _choice_file(ex):
    import sys
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import user_office
    prop = str(((ex.get("modes") or {}).get("beamtime") or {}).get("proposal", {}).get("id", ""))
    return os.path.join(user_office.proposal_folder(ex["instrument"], prop), "chosen_request.json") if prop else None


def chosen_request(exercise):
    """The request the student took in a beamtime made for several clients (its story entry), or None."""
    import json
    ex = _exercise(exercise)
    reqs, f = _requests(ex), _choice_file(ex)
    if not reqs or not f:
        return None
    try:
        with open(f, encoding="utf-8") as fh:
            sample = json.load(fh).get("sample")
    except (OSError, ValueError, AttributeError):
        return None
    return next((x for x in reqs if x["sample"] == sample), None)


def choose_request(exercise):
    """Top of the starter notebook of a beamtime made for several clients (one experiment, one sample per client:
    exercise 7): a card per request (the client, its context, its sample) and a button to take it. The choice is kept
    with the proposal (chosen_request.json): the sample section below (proposal_sample) then shows that sample only,
    and the context of the mission is the one of that client. It can be changed later."""
    import json
    import sys
    import ipywidgets as w
    ex = _exercise(exercise)
    reqs, f = _requests(ex), _choice_file(ex)
    if not reqs or not f:
        return
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import sample_library as sl
    lib = sl.load(ex["instrument"])
    box = w.Output()

    def card(x, chosen=False):
        sample = lib.get(x["sample"], {}).get("name", x["sample"])
        return (f'<div style="border:{"3px solid #1B1F24" if chosen else "1px solid #BFC5BC"}; border-radius:12px; '
                f'padding:14px 18px; background:{"#FFF8E6" if chosen else "#fff"}; color:#1B1F24">'
                f'<div style="font-size:13px; color:#566057; text-transform:uppercase; letter-spacing:.04em">'
                f'From: {html.escape(x.get("client", ""))}</div>'
                f'<div style="font-size:19px; font-weight:700; margin:4px 0 8px">{html.escape(x.get("short", ""))}</div>'
                f'<div style="line-height:1.5">{html.escape(x.get("context") or x.get("mission", ""))}</div>'
                f'<div style="margin-top:10px; font-size:14px"><b>Sample</b>: {html.escape(sample)} · '
                f'<code>{html.escape(x["sample"])}</code></div></div>')

    def show():
        x = chosen_request(exercise)
        box.clear_output()
        with box:
            if x is None:
                display(HTML('<div style="font-size:16px; margin:6px 0 10px"><b>Two clients wait for this beamtime.</b> '
                             'Choose the request you take: its sample is the one you will mount and measure.</div>'))
                cols = []
                for r in reqs:
                    b = w.Button(description=f"I take this request: {r.get('short', '')}", button_style="primary",
                                 layout=w.Layout(width="auto", margin="10px 0 0"))
                    b.on_click(lambda _b, r=r: take(r))
                    cols.append(w.VBox([w.HTML(card(r)), b],
                                       layout=w.Layout(flex="1 1 320px", margin="0 12px 12px 0")))
                display(w.HBox(cols, layout=w.Layout(flex_flow="row wrap", align_items="stretch")))
            else:
                display(HTML('<div style="font-size:16px; margin:6px 0 10px"><b>Your request</b> (the sample section '
                             'below and the command for NICOS follow it):</div>' + card(x, chosen=True)))
                ch = w.Button(description="Take the other request instead", icon="exchange",
                              layout=w.Layout(width="auto", margin="10px 0 0"))
                ch.on_click(lambda _b: take(None))
                display(ch)

    def take(r):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        if r is None:
            if os.path.exists(f):
                os.remove(f)
        else:
            with open(f, "w", encoding="utf-8") as fh:
                json.dump({"sample": r["sample"], "client": r.get("client", ""), "thread": r.get("thread", "")}, fh)
        show()

    display(box)
    show()


def _request_card(x, sample, chosen=False, foot=""):
    """The card of one request of an experiment for several clients: the client, the request, its context, the sample."""
    return (f'<div style="border:{"3px solid #1B1F24" if chosen else "1px solid #BFC5BC"}; border-radius:12px; '
            f'padding:14px 18px; background:{"#FFF8E6" if chosen else "#fff"}; color:#1B1F24; height:100%; '
            f'box-sizing:border-box">'
            f'<div style="font-size:13px; color:#566057; text-transform:uppercase; letter-spacing:.04em">'
            f'From: {html.escape(x.get("client", ""))}</div>'
            f'<div style="font-size:19px; font-weight:700; margin:4px 0 8px">{html.escape(x.get("short", ""))}</div>'
            f'<div style="line-height:1.5">{html.escape(x.get("context") or x.get("mission", ""))}</div>'
            f'<div style="margin-top:10px; font-size:14px"><b>Sample</b>: {html.escape(sample)}</div>{foot}</div>')


def _requests_of_level(exercise, level):
    """[(story entry, file of its page at this level)] of an experiment for several clients (one sample each)."""
    ex = _exercise(exercise)
    files = [v.get("file", "") for v in (((ex.get("modes") or {}).get(level) or {}).get("variants") or [])]
    out = []
    for x in _requests(ex):
        k = x.get("variant")
        if isinstance(k, int) and k < len(files):
            out.append((x, files[k]))
    return out


def _requests_log(exercise, level, sample=None):
    """The request taken last at this level (progress/<user>/requests.json), and with sample: write it."""
    import json
    try:
        import quiz
        f = os.path.join(quiz.progress_dir(), "requests.json")
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            d = {}
        if sample is None:
            return d.get(f"{exercise}:{level}")
        d[f"{exercise}:{level}"] = sample
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "w", encoding="utf-8") as fh:
            json.dump(d, fh)
    except Exception:                                    # noqa: BLE001  (no account: nothing kept)
        return None
    return sample


def _copy_beside(exercise, rel):
    """In the student's copy of a notebook (work/<user>/...: MSc), the page of the other request is copied beside it
    on first need, its relative paths made absolute as the app does (twin_app.Open.personal_copy), so that a relative
    link opens it. Nothing to do next to the original (a Voila page, BSc)."""
    src = os.path.join(ROOT, rel)
    dst = os.path.join(os.getcwd(), os.path.basename(rel))
    if os.path.normcase(os.path.abspath(os.getcwd())) == os.path.normcase(os.path.dirname(os.path.abspath(src))) \
            or os.path.isfile(dst):
        return
    import nbformat
    nb = nbformat.read(src, as_version=4)
    root = 'os.environ.get("TWIN_ROOT", os.path.abspath("../../.."))'
    instr = exercise.split("/")[0]
    yml = f"{exercise}/exercise.yml"
    for c in nb.cells:
        c.source = (c.source.replace('os.path.abspath("../../..")', root)
                    .replace('os.path.abspath("../..")', f'os.path.join({root}, "{instr}")')
                    .replace('"exercise.yml"', f'os.path.join({root}, "{yml}")'))
    nbformat.write(nb, dst)


def request_chooser(exercise, level):
    """The first page of an experiment made for several clients (one sample each: exercise 7) at the BSc (Voila) or
    MSc (notebook) level: a card per request (the client, the context, the sample) and a button that opens the page
    of that request in the same tab; the request worked on last is marked. Her request of 2026-12-02: one request in
    the catalogue, the choice at the start of the page."""
    import sys
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import sample_library as sl
    ex = _exercise(exercise)
    lib = sl.load(ex["instrument"])
    last = _requests_log(exercise, level)
    cards = []
    for x, rel in _requests_of_level(exercise, level):
        try:
            _copy_beside(exercise, rel)
        except Exception:                                # noqa: BLE001  (the link then says what is missing)
            pass
        mine = x["sample"] == last
        label = (("Continue this request ›" if mine else "Take this request ›") if last
                 else "I take this request ›")
        button = (f'<a href="{html.escape(os.path.basename(rel))}" target="_self" '
                  f'onclick="this.textContent=\'Opening the page…\'" style="display:inline-block; margin-top:14px; '
                  f'padding:9px 18px; border-radius:8px; background:{"#F2C230" if mine or not last else "#1B1F24"}; '
                  f'color:{"#1B1F24" if mine or not last else "#fff"}; font-weight:700; text-decoration:none">'
                  f'{html.escape(label)}</a>')
        note = ('<div style="margin-top:8px; font-size:13px; color:#566057">Your last request: your answers and '
                'files are kept.</div>' if mine else "")
        sample = lib.get(x["sample"], {}).get("name", x["sample"])
        cards.append(f'<div style="flex:1 1 320px; min-width:0">{_request_card(x, sample, mine, button + note)}</div>')
    import ipywidgets as w
    # a widget, not an HTML output: its links are plain links (JupyterLab would open them in another tab)
    display(w.HTML('<div style="font-size:17px; margin:6px 0 12px"><b>Two clients wait for this measurement.</b> Choose '
                 'the request you take: its sample is the one you measure, and the page that opens tells its story. '
                 'You can come back here and take the other one later: each keeps its own answers.</div>'
                 f'<div style="display:flex; flex-wrap:wrap; gap:14px; align-items:stretch">{"".join(cards)}</div>'))


def request_banner(exercise, level, sample):
    """Top of the page of one request of an experiment for several clients: which client, and a link back to the
    choice (not in a class, where the teacher chose the page). Notes the request taken (request_chooser marks it)."""
    x = next((r for r, _ in _requests_of_level(exercise, level) if r["sample"] == sample), None)
    if x is None:
        return
    _requests_log(exercise, level, sample)
    chooser = (((_exercise(exercise).get("modes") or {}).get(level) or {}).get("file") or "")
    back = ""
    if os.environ.get("TWIN_WEB") != "1" and chooser:
        back = (f' · <a href="{html.escape(os.path.basename(chooser))}" target="_self" style="color:#1B1F24; '
                f'font-weight:600">⇄ take the other request instead</a>')
    import ipywidgets as w
    display(w.HTML('<div style="display:flex; flex-wrap:wrap; align-items:center; gap:6px; padding:8px 14px; '
                 'margin:0 0 6px; border-radius:10px; background:#F4F5F1; border-left:4px solid #F2C230; '
                 'font-size:14px; color:#3A423B">'
                 f'<span>Your request, from <b>{html.escape(x.get("client", ""))}</b>: '
                 f'{html.escape(x.get("short", ""))}. One experiment, two clients{back}</span></div>'))


def proposal_sample(exercise, watch=True):
    """Top of a beamtime notebook (expert level): the sample(s) of the proposal of the exercise (exercise.yml:
    samples, modes.beamtime.proposal), drawn and described as NICOS will mount them (hidden properties not shown);
    the samples the student made for this proposal too; then the button *Change the sample*, which opens the sample
    builder starting from it (the new sample is saved with the proposal and appears on the sample changer).
    watch=True: the section follows the folder of the student's samples (<proposal>/samples, checked every 2 s): a
    sample saved or changed in the sample builder is drawn at once, marked "just saved", without running the cell
    again."""
    import sys
    import datetime
    import threading
    from urllib.parse import quote
    import yaml
    import ipywidgets as w
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import sample_library as sl
    import user_office
    with open(os.path.join(ROOT, exercise, "exercise.yml"), encoding="utf-8") as f:
        ex = yaml.safe_load(f)
    instr = ex["instrument"]
    prop = str(((ex.get("modes") or {}).get("beamtime") or {}).get("proposal", {}).get("id", ""))
    folder = user_office.raw_folder(instr, prop)
    mine_dir = sl.user_folder(folder) if prop else None
    given = list(ex.get("samples") or {})
    reqs = _requests(ex)                       # a beamtime for several clients: the sample of the request taken
    choice = _choice_file(ex) if reqs else None

    def state():
        """The student's sample files and their dates (and the request taken): what the section shows depends on
        nothing else."""
        taken = (("chosen_request.json", os.path.getmtime(choice)),) if choice and os.path.exists(choice) else ()
        if not mine_dir or not os.path.isdir(mine_dir):
            return taken
        return taken + tuple(sorted((n, os.path.getmtime(os.path.join(mine_dir, n)))
                                    for n in os.listdir(mine_dir) if n.endswith(".yml")))

    def items(new=()):
        """What the section shows, as display objects (made in full before the section is changed): the sample that
        is the student's choice now (the last one they saved; before that, the sample(s) of the proposal), a line with
        the others still on the sample changer, and the button Change the sample, which starts from the one shown."""
        lib = sl.load(instr, folder if prop else None)
        own = [n for n, s in lib.items() if s.get("source") == "student"]
        own.sort(key=lambda n: os.path.getmtime(lib[n]["file"]) if lib[n].get("file") and os.path.exists(lib[n]["file"]) else 0)
        # one sample shown, the one measured first (her remark of 2026-11-26): the others of the proposal on one line
        current = [own[-1]] if own else [n for n in given if n in lib][:1]
        others = [n for n in given + own if n in lib and n not in current]
        if reqs:                 # several clients: only the sample of the request taken (her remark of 2026-11-27)
            taken = chosen_request(exercise)
            if taken is None:
                return [HTML('<div style="background:#FFF4D6; border-radius:10px; padding:12px 16px; margin:14px 0">'
                             '<b>Choose your request first</b> (at the top of this notebook): your sample, and the '
                             'command that mounts it in NICOS, appear here then.</div>')]
            current = [own[-1]] if own else [taken["sample"]]
            others = [n for n in own if n not in current]
        out = []
        for n in current:
            spec = lib[n]
            hidden = (ex.get("samples") or {}).get(n, {}).get("hidden") or spec.get("hidden") or []
            who = (("the sample of your request" if reqs else "the sample of your proposal") if n in given
                   else "the sample you made for this proposal")
            mark = " · **just saved**" if n in new else ""
            out.append(Markdown(f"**{spec.get('name', n)}** (`{n}`, {who}){mark}"))
            err, img = sample_picture(instr, spec, hidden)
            out.append(img if img is not None else Markdown(
                f"*(The drawing of this sample could not be made: {html.escape(err)}. Please tell your teacher.)*"))
            if spec.get("description"):
                out.append(Markdown(spec["description"]))
        if current:                  # the first command in NICOS: nothing is mounted until the student mounts it
            cmds = "".join(f'<div style="font-family:&quot;IBM Plex Mono&quot;,Consolas,monospace; font-size:15px; background:#fff; '
                           f'border:1px solid #BFC5BC; border-radius:6px; padding:6px 10px; margin:6px 0; '
                           f'user-select:all">move(sample_holder, \'{html.escape(n)}\')</div>' for n in current)
            several = len(current) > 1
            out.append(HTML(
                '<div style="background:#FFF4D6; border-radius:10px; padding:12px 16px; margin:14px 0">'
                f'<b>First step in NICOS: mount your sample{"s, one at a time" if several else ""}.</b> Nothing is '
                f'on the sample stage until you do it: type{" the command of the sample you want to measure" if several else ""}'
                f' in the command line of NICOS:{cmds}'
                '<span style="color:#566057; font-size:13px">If you change the sample in the sample builder, this '
                'command changes here too: mount the new one the same way. <code>sample_info()</code> tells you which '
                'sample is mounted.</span></div>'))
        if others:
            out.append(Markdown("Also on the sample changer of NICOS: " + ", ".join(
                f"*{lib[n].get('name', n)}* (`{n}`{', the sample of your proposal' if n in given else ''})"
                for n in others) + "."))
        start = current[0] if current else ""
        out.append(HTML(f'<div style="text-align:center; margin:28px 0 30px">'
                        f'{_button("Change the sample", f"{builder_url(instr)}?instrument={instr}&proposal={prop}&start={quote(start)}")}'
                        f'<div style="color:#566057; font-size:13px; margin-top:6px">Your question needs another sample, '
                        f'or this one changed? The sample builder starts from it; what you save there goes with your '
                        f'proposal, on the sample changer of NICOS, and is shown here as soon as it is saved.</div></div>'))
        return out

    box = w.Output()
    box.outputs = tuple(_mime(x) for x in items())
    display(box)
    if not (watch and mine_dir):
        return
    old = _WATCHERS.pop(exercise, None)               # the cell run again: one watcher only
    if old:
        old.set()
    stop = _WATCHERS[exercise] = threading.Event()

    def follow(last):
        while not stop.wait(2.0):
            try:
                now = state()
                if now == last:
                    continue
                before = dict(last)
                new = {n[:-4] for n, t in now if before.get(n) != t}
                shown = items(new)                      # drawn first, then swapped: the section never flickers empty
                box.outputs = tuple(_mime(x) for x in shown)
                last = now
            except Exception:                           # noqa: BLE001  (a sample being written: next time)
                pass

    threading.Thread(target=follow, args=(state(),), daemon=True).start()


def imported_samples(instr, proposal):
    """An imported proposal (a real one, typed in the app): its samples, each with a button that opens the sample
    builder with its short name and title filled in, until it is built. Nothing for the other proposals."""
    import sys
    from urllib.parse import quote
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import user_office
    import sample_library
    p = user_office.get(proposal)
    if not p or p.get("kind") != "imported" or not p.get("samples"):
        return
    import datetime
    folder = user_office.raw_folder(instr, proposal)
    built = sample_library.load(instr, folder)
    rows = []
    for s in p["samples"]:
        label = html.escape(f"{s.get('title') or s['name']}" + (f" ({s['formula']})" if s.get("formula") else ""))
        if s["name"] in built:
            rows.append(f"<li>{label}: built, <code>move(sample_holder, '{s['name']}')</code></li>")
        else:
            href = (f"{builder_url(instr)}?instrument={instr}&proposal={proposal}"
                    f"&name={quote(s['name'])}&title={quote(s.get('title') or '')}")
            rows.append(f"<li>{label}: {_button('Build it', href)}</li>")
    display(HTML(f'<div style="margin:0 0 24px"><b>The samples of your proposal {html.escape(str(proposal))}</b> '
                 f'(the twin needs a model of each one: what it is made of, its shape):<ul>{"".join(rows)}</ul>'
                 f'<span style="color:#566057; font-size:13px">Save each one under the short name given: NICOS then '
                 f'mounts the first one when you apply the proposal. Run this cell again to see what is built.</span>'
                 f'</div>'))


def proposal(path):
    """The proposal sheet (beamtime.md of the exercise), folded."""
    if path:
        try:
            import mistune
            with open(os.path.join(ROOT, path), encoding="utf-8") as f:
                sheet = mistune.html(f.read())
            display(HTML('<details style="margin-top:8px; border:1px solid #D5D9D1; border-radius:6px; padding:8px 14px">'
                         '<summary style="cursor:pointer; font-weight:600">Your proposal (click to open)</summary>'
                         f'{sheet}</details>'))
        except OSError:
            pass


class MeasureFirst(Exception):
    """No data yet: shown as a short message, not as a traceback."""

    def _render_traceback_(self):
        return ["\x1b[1;33m" + str(self) + "\x1b[0m"]


def need_measurements(folder, instr):
    files = sorted(glob.glob(os.path.join(folder, f"{instr}_*.nxs")) + glob.glob(os.path.join(folder, f"{instr}_job_*.hdf")))
    if not files:
        raise MeasureFirst(
            f"No measurement yet in {folder}.\n"
            f"Measure in NICOS first (button Open NICOS of this notebook), with the proposal of PROPOSAL applied in the "
            f"Experiment tab; then run this notebook again: "
            f"menu Run > Run All Cells.")
    return files


# ---------------------------------------------------------------------------------------------- shared look of the steps
# One "?" and one loading visual for the pages and notebooks (the free beamtime first): plain HTML with inline styles,
# so that the same string works in a Markdown cell (JupyterLab, Voila) and in a widget.

def help_tip(body, label="how it works"):
    """A small round "?" followed by a word; a click opens the explanation under it (a second click folds it); the
    mouse over it says what it does. body: HTML, short: what is done at this step and how, without code."""
    return ('<details style="margin:4px 0 10px">'
            '<summary title="Click: what is done at this step, and how" style="display:inline-flex; '
            'align-items:center; gap:6px; cursor:pointer; color:#566057; font-size:13px; user-select:none">'
            '<span style="display:inline-flex; align-items:center; justify-content:center; width:20px; height:20px; '
            'border-radius:50%; background:#1B1F24; color:#fff; font-weight:700; font-size:13px; line-height:1">?</span>'
            f'{html.escape(label)}</summary>'
            '<div style="margin:6px 0 0; padding:8px 12px; background:#F4F5F1; border-left:4px solid #F2C230; '
            f'border-radius:8px; color:#3A423B; font-size:14px; line-height:1.5">{body}</div></details>')


_SPIN_CSS = ("<style>@keyframes tw-spin {to {transform: rotate(360deg)}}"
             "@keyframes tw-slide {0% {left: -35%} 100% {left: 100%}}</style>")


def loading(what, detail=""):
    """A loading visual (HTML string): a turning circle, what is happening in bold, a line of detail, and a bar that
    runs (no percentage: the time is not known in advance)."""
    return (_SPIN_CSS +
            '<div class="tw-loading-box" style="display:flex; align-items:center; gap:14px; padding:14px 16px; '
            'margin:6px 0; background:#FFF8E6; border:1px solid #F2C230; border-radius:12px">'
            '<div style="flex:0 0 auto; width:28px; height:28px; box-sizing:border-box; border-radius:50%; '
            'border:4px solid #F2E3B0; border-top-color:#1B1F24; animation:tw-spin .9s linear infinite"></div>'
            '<div style="flex:1 1 auto; min-width:0">'
            f'<div style="font-weight:700; color:#1B1F24">{html.escape(what)}…</div>'
            + (f'<div style="color:#566057; font-size:13px; margin-top:2px">{html.escape(detail)}</div>' if detail else "")
            + '<div style="position:relative; height:4px; margin-top:8px; background:#F2E3B0; border-radius:2px; '
              'overflow:hidden"><div style="position:absolute; top:0; width:35%; height:100%; background:#F2C230; '
              'border-radius:2px; animation:tw-slide 1.4s ease-in-out infinite"></div></div></div></div>')


AXES_TEXT = {
    "odin": ("<b>The axes of the twin</b> (the same in NICOS and in the sample builder): <b>z</b> along the beam, "
             "from the source to the camera; <b>y</b> vertical, up; <b>x</b> horizontal, across the beam. The "
             "rotation stage of a tomography turns the sample about <b>y</b>; <i>Stage x</i> slides it along <b>x</b> "
             "(out of the beam at 500 mm, for the open beam). The images are seen from the camera, looking back at "
             "the source: x to the right, y up."),
    "loki": ("<b>The axes of the twin</b> (the same in NICOS and in the sample builder): <b>z</b> along the beam, "
             "from the source to the detectors; <b>y</b> vertical, up; <b>x</b> horizontal, across the beam. The "
             "detector distance is measured along <b>z</b>; a neutron scattered by an angle 2θ away from <b>z</b> "
             "lands away from the center of the detector. The detector images are seen from behind the detector, "
             "looking back at the sample: x to the right, y up."),
}


def axes_png(instr):
    """The drawing of the axes (PNG bytes): the beam along z from the source to the detector, the sample on its stage,
    the arrows x, y, z at the sample. Cheap (matplotlib, a fraction of a second)."""
    import io
    import matplotlib
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon, Rectangle
    ink, mute, beam, accent = "#1B1F24", "#566057", "#2F7FC1", "#C8102E"
    with matplotlib.rc_context({"font.family": "sans-serif", "font.size": 11}):
        fig, ax = plt.subplots(figsize=(7.4, 2.8))
        ax.set_xlim(-0.2, 10.6)
        ax.set_ylim(-0.35, 3.75)
        ax.set_aspect("equal")
        ax.axis("off")
        dx, dy = 0.55, 0.42                    # the direction "into the page" in this oblique drawing (x)
        ax.add_patch(Rectangle((0.0, 0.7), 0.6, 1.2, fc="#E8EAE4", ec=mute))
        ax.text(0.3, 0.55, "source", ha="center", va="top", color=mute, fontsize=10)
        ax.add_patch(FancyArrowPatch((0.7, 1.3), (8.3, 1.3), arrowstyle="-|>", mutation_scale=16, color=beam, lw=2.2))
        ax.text(1.0, 1.45, "neutron beam", color=beam, fontsize=10)
        ax.add_patch(Rectangle((4.7, 0.95), 0.6, 0.75, fc="#D9C7A3", ec=ink, zorder=3))      # the sample
        ax.add_patch(Ellipse((5.0, 1.7), 0.6, 0.18, fc="#E5D6B6", ec=ink, zorder=3))
        ax.add_patch(Rectangle((4.8, 0.3), 0.4, 0.65, fc="#E8EAE4", ec=mute, zorder=2))      # the stage
        ax.text(5.0, 0.18, "sample on its stage", ha="center", va="top", color=mute, fontsize=10)
        x0 = 8.5
        ax.add_patch(Polygon([(x0, 0.4), (x0 + dx, 0.4 + dy), (x0 + dx, 2.6 + dy), (x0, 2.6)], closed=True,
                             fc="#E8EAE4", ec=ink, zorder=1))
        ax.text(x0 + 0.3, 0.3, "camera" if instr == "odin" else "detector", ha="center", va="top", color=mute,
                fontsize=10)
        o = (5.0, 2.45)                        # the arrows of the axes, above the sample

        def arrow(v, name, off):
            end = (o[0] + v[0], o[1] + v[1])
            ax.add_patch(FancyArrowPatch(o, end, arrowstyle="-|>", mutation_scale=14, color=accent, lw=1.9, zorder=5))
            ax.text(end[0] + off[0], end[1] + off[1], name, color=accent, fontsize=13, fontweight="bold",
                    ha="center", va="center")
        arrow((1.5, 0), "z", (0.22, 0))
        arrow((0, 0.85), "y", (0, 0.22))
        arrow((dx * 1.3, dy * 1.3), "x", (0.17, 0.17))
        ax.text(o[0] + 0.75, o[1] - 0.12, "along the beam", color=ink, fontsize=9.5, va="top", ha="center")
        ax.text(o[0] - 0.15, o[1] + 0.6, "vertical, up", color=ink, fontsize=9.5, ha="right")
        ax.text(o[0] + 1.05, o[1] + 0.78, "horizontal, across the beam", color=ink, fontsize=9.5, ha="left")
        if instr == "odin":
            ax.add_patch(FancyArrowPatch((4.55, 0.55), (5.45, 0.55), connectionstyle="arc3,rad=0.5",
                                         arrowstyle="-|>", mutation_scale=10, color=mute, lw=1.2, zorder=4))
            ax.text(5.6, 0.5, "rotation about y", color=mute, fontsize=9.5, va="center")
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)
    return buf.getvalue()


def axes(instr, show=True):
    """The axes of the twin: the drawing and its sentence (displayed with show=True); returns the HTML."""
    import base64
    img = base64.b64encode(axes_png(instr)).decode()
    out = ('<div style="display:flex; flex-wrap:wrap; gap:14px; align-items:center; margin:6px 0 10px">'
           f'<img src="data:image/png;base64,{img}" style="width:520px; max-width:100%" alt="the axes x, y, z">'
           f'<div style="flex:1 1 260px; color:#3A423B; line-height:1.5">{AXES_TEXT[instr]}</div></div>')
    if show:
        display(HTML(out))
    return out
