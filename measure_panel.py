"""How the student measures in an MSc notebook: in NICOS (as at ESS) or with a panel in the notebook (as on the BSc
pages), chosen inside the exercise and changed at any time.

    import measure_panel
    measure_panel.Panel("odin", proposal="1234", samples=["iron_plate"])      # the student chooses NICOS or the panel
    measure_panel.Panel("odin", "1250", samples=["meteorite_nwa7034"], folder=M.folder, how="panel", device=M.instrument)
                                                                               # one way only, fixed by the page

how: None (the student chooses, the choice kept with the progress), "panel" (the panel only) or "nicos" (the button
that opens NICOS only). folder: where the files go (default: the folder of the proposal, as NICOS); device: an
instrument already made by the page (odin_virtual.VirtualOdin, virtual_loki.VirtualLoki), else one is made.
Panel(..., show=False).widget() gives the panel as a widget, to put it in a box of one's own.
ODIN: detectors ("timepix", "camera", or both: the default) are the detectors offered; with both, the student chooses
one (detector: the one chosen first), and only its card is shown (her remark of 2026-11-27: never the two side
by side). tomography=False: no
tomography on the camera card (a page whose subject is not the tomography). Every measurement is shown while it
builds up, and can be replayed after (Play and the slider under the image).

Either way the files go to the folder of the proposal (data/<instrument>/<proposal>/raw), read by the rest of
the notebook: NICOS writes odin_job_NNNNNN.hdf (the file writer), the panel odin_NNNNNN.nxs (the twin itself, as NICOS
where the file writer is not running); odin_reduction.data_files reads both.

The steps of NICOS are text cells of the notebook marked with <span class="twin-nicos"></span>: with the panel chosen,
a style sheet hides them (the question cells stay). The choice is kept with the student's progress.
"""
import datetime
import json
import os
import re
import sys
import time

import ipywidgets as w
from IPython.display import clear_output, display

ROOT = os.path.dirname(os.path.abspath(__file__))
HIDE_NICOS = "<style>.jp-Cell:has(.twin-nicos), .jp-Notebook-cell:has(.twin-nicos) { display: none !important; }</style>"

# the look of the panel: cards of settings, the detectors with their buttons, the colors of the app
PANEL_CSS = """<style>
.tw-panel {gap: 14px; margin-top: 6px}
.tw-intro {color: #3A423B; line-height: 1.5}
.tw-grid {display: grid !important; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; width: 100%;
  overflow: visible !important}
.tw-card {background: #fff; border: 1px solid #D5D9D1; border-radius: 12px; padding: 12px 14px 14px; gap: 6px;
  box-shadow: 0 1px 3px rgba(11, 22, 38, .05); min-width: 0; overflow: visible !important}
.tw-card .widget-inline-hbox {width: auto !important; max-width: 100%; min-width: 0}
.tw-card .widget-inline-hbox input, .tw-card .widget-inline-hbox select {min-width: 0}
.tw-card .widget-toggle-buttons {display: flex !important; flex-direction: row !important; flex-wrap: nowrap !important;
  align-items: center}
.tw-card .widget-toggle-buttons > .widget-label {display: block !important; text-align: right; flex: 0 0 auto;
  width: var(--tw-label, 110px); margin-right: 8px}
.tw-card .widget-toggle-buttons > div {display: flex; flex: 1 1 auto; flex-wrap: nowrap; min-width: 0}
.tw-card .widget-toggle-buttons .widget-toggle-button {width: auto; min-width: 72px; padding: 0 12px}
.tw-card.tw-act {border-top: 3px solid #F2C230}
.tw-h {font-weight: 700; font-size: 14px; letter-spacing: .6px; text-transform: uppercase; color: #1B1F24}
.tw-note {font-size: 15px; color: #566057; line-height: 1.45; margin-top: 2px}
.tw-panel .widget-label {color: #3A423B}
.tw-panel input, .tw-panel select {border: 1px solid #BFC5BC !important; border-radius: 8px !important; background: #fff}
.tw-panel .widget-toggle-buttons .widget-toggle-button {border: 1px solid #BFC5BC; background: #fff; color: #566057;
  font-weight: 600; border-radius: 8px; box-shadow: none; margin-right: 6px}
.tw-panel .widget-toggle-buttons .widget-toggle-button.mod-active {background: #FFF4D6; border-color: #1B1F24;
  color: #1B1F24; box-shadow: inset 0 -2px 0 #F2C230}
.tw-panel .jupyter-button:not(.widget-toggle-button) {height: 40px; border-radius: 10px; font-weight: 600; padding: 0 16px;
  border: 1px solid #BFC5BC; background: #fff; color: #1B1F24; box-shadow: none}
.tw-panel .jupyter-button.mod-primary {background: #1B1F24; border-color: #1B1F24; color: #fff}
.tw-panel .jupyter-button:disabled {opacity: .55}
.tw-panel .progress-bar {background-color: #2FB862 !important}
.tw-row {gap: 10px; align-items: center; flex-wrap: wrap}
.tw-out {background: #F4F5F1; border-left: 4px solid #F2C230; border-radius: 8px; padding: 2px 12px}
.tw-loading {padding: 18px; text-align: center; color: #566057; font-weight: 600}
</style>"""


def _card(title, *children, note="", action=False):
    """A card of the panel: its title, an optional short text, its widgets."""
    head = [w.HTML(f'<div class="tw-h">{title}</div>' + (f'<div class="tw-note">{note}</div>' if note else ""))]
    box = w.VBox(head + list(children))
    box.add_class("tw-card")
    if action:
        box.add_class("tw-act")
    return box


def _fit(*widgets, label=110):
    """Widgets of a card: as wide as the card, their labels aligned."""
    for x in widgets:
        x.style.description_width = f"{label}px"
    return list(widgets)


def _row(*widgets):
    r = w.HBox(list(widgets))
    r.add_class("tw-row")
    return r


def _grid(*cards):
    g = w.Box(list(cards))
    g.add_class("tw-grid")
    return g


def _layout(intro, *parts):
    v = w.VBox([w.HTML(PANEL_CSS + f'<div class="tw-intro">{intro}</div>'), *parts])
    v.add_class("tw-panel")
    return v


def _run_root():
    return os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))


def sample_label(lib, n):
    """The readable name of a sample for the menus (its title, e.g. "Iron plate, 5 mm"), not its short id; a sample
    without a title: its id made readable (my_wedge_v2: My wedge v2)."""
    spec = lib.get(n) or {}
    name = str(spec.get("name") or "").strip()
    if name and name != n:
        return name
    t = str(n).replace("_", " ").strip()
    return t[:1].upper() + t[1:]


def proposal_folder(instrument, proposal):
    import user_office
    return user_office.raw_folder(instrument, proposal)


def _spin(what, detail=""):
    """The loading visual of the app (nb_tools.loading) as a widget."""
    import nb_tools
    return w.HTML(nb_tools.loading(what, detail))


# ---------------------------------------------------------------------------------------- the raw images of the files
# What a file recorded, drawn as it is (before any reduction: no open beam, no normalization, no wavelength): the camera
# image, or the events of the detector summed over the time of flight, pixel by pixel.

_TOMO = re.compile(r"^(.*) rot=(-?[\d.]+)$")          # the images of a tomography: "<title> rot=<angle>"


def _text(v):
    v = v[()] if hasattr(v, "shape") else v
    return v.decode("utf-8", "replace") if isinstance(v, bytes) else str(v)


def _file_info(path):
    """(title, kind) of a data file: kind "camera", "cube" (Timepix3 image per wavelength), "events" or "?"."""
    import h5py
    try:
        with h5py.File(path, "r") as f:
            title = _text(f["entry/title"]) if "entry/title" in f else ""
            cam = f.get("entry/instrument/camera/data")
            if cam is not None:
                return title, ("cube" if cam.ndim == 3 else "camera")
            return title, "events"
    except (OSError, KeyError):
        return "", "?"


def raw_image(path):
    """dict(image, extent (mm or m), xlabel, ylabel, what, note, log) of a data file of ODIN or LoKI: the raw counts
    per pixel, summed over the exposure (and over the time of flight for the event files)."""
    import h5py
    import numpy as np
    with h5py.File(path, "r") as f:
        e = f["entry"]
        title = _text(e["title"]) if "title" in e else ""
        cam = e.get("instrument/camera/data")
        if cam is not None:                                    # ODIN: camera image, or Timepix3 cube (λ, y, x)
            g = e["instrument/camera"]
            data = cam[()].astype(float)
            n_lam = data.shape[0] if data.ndim == 3 else 0
            img = data.sum(axis=0) if n_lam else data
            xo = g["x_pixel_offset"][()] * 1e3 if "x_pixel_offset" in g else np.array([-7.05, 7.05])
            yo = g["y_pixel_offset"][()] * 1e3 if "y_pixel_offset" in g else np.array([-7.05, 7.05])
            if np.ptp(xo) < 1e-6 or np.ptp(xo) > 1e3:             # offsets in m already or missing: the 14.1 mm field
                xo = yo = np.array([-7.05, 7.05])
            angle = float(e["sample/rotation_angle"][()]) if "sample/rotation_angle" in e else 0.0
            shutter = _text(g.attrs.get("shutter", ""))
            note = ("Timepix3 image: the counts of each pixel, summed over its " + str(n_lam) + " wavelength bins."
                    if n_lam else "Camera image: the counts of each pixel, summed over the exposure (all wavelengths "
                                  "together: the camera does not know them).")
            if shutter == "closed":
                note += " The shutter was closed: this is a dark image (the camera's own signal, no beam)."
            return dict(image=img, extent=(xo[0], xo[-1], yo[0], yo[-1]), xlabel="x (mm)", ylabel="y (mm)",
                        what=f"{os.path.basename(path)} · {title}", note=note, log=False, angle=angle,
                        counts=float(img.sum()))
        tpx = e.get("instrument/timepix3")
        if tpx is not None:                                    # ODIN: Timepix3 events, pixel ids of a 4096² grid
            ids = tpx["data/event_id"][()].astype(np.int64)
            xo, yo = tpx["x_pixel_offset"], tpx["y_pixel_offset"]
            n = xo.shape[0]
            ext = (xo[0] * 1e3, xo[-1] * 1e3, yo[0] * 1e3, yo[-1] * 1e3)
            first = int(tpx["detector_number"][0, 0])
            k = ids - first
            ix, iy = k % n, k // n                              # detector_number[ix, iy] = first + ix + n·iy
            b = max(1, n // 128)
            img = np.zeros((n // b, n // b))
            ok = (iy >= 0) & (iy < n)
            np.add.at(img, (iy[ok] // b, ix[ok] // b), 1)
            return dict(image=img, extent=ext, xlabel="x (mm)", ylabel="y (mm)",
                        what=f"{os.path.basename(path)} · {title}", log=False, angle=None, counts=float(len(ids)),
                        note=f"Timepix3 events: each of the {len(ids):,} neutrons put back in its pixel ({b} × {b} "
                             f"pixels of the chip together), whatever its time of flight. The time of flight (so the "
                             f"wavelength) is in the file too, but not used in this picture.")
        bank = e.get("instrument/loki_detector_0")
        if bank is not None:                                   # LoKI: the rear detector, events of its straws
            num = bank["detector_number"][()]
            x, y = bank["x_pixel_offset"][()], bank["y_pixel_offset"][()]
            ids = bank["detector_events/event_id"][()]
            c = np.bincount(np.clip(ids - num[0], 0, len(num) - 1), minlength=len(num)).astype(float)
            xc, yc = x - 0.5 * (x.min() + x.max()), y - 0.5 * (y.min() + y.max())
            img, ye, xe = np.histogram2d(yc, xc, bins=[160, 100], weights=c)
            npix = np.histogram2d(yc, xc, bins=[ye, xe])[0]
            img = np.where(npix > 0, img, np.nan)                 # no straw there: left blank
            others = 0
            for k in range(1, 9):
                g = e.get(f"instrument/loki_detector_{k}/detector_events/event_id")
                others += g.shape[0] if g is not None else 0
            samp = None
            if "twin/event_sampling" in e:
                samp = float(e["twin/event_sampling"][()])
            note = (f"Rear detector: the {len(ids):,} neutrons of this panel put back in their pixel (straw and "
                    f"position along it), whatever their time of flight; log scale (the center is much brighter "
                    f"than the edges). Dark around: the neutrons caught first by the panels in front of it; dark "
                    f"square at the center: the beam stop (the direct beam). The {others:,} neutrons of the 8 panels in front of it are in the file too.")
            if samp and samp < 0.999:
                note += (f" The file keeps about one neutron in {1 / samp:,.0f} of those counted (to stay small); "
                         f"the reduction scales them back.")
            return dict(image=img, extent=(xe[0], xe[-1], ye[0], ye[-1]), xlabel="x on the detector (m)",
                        ylabel="y on the detector (m)", what=f"{os.path.basename(path)} · {title}", note=note,
                        log=True, angle=None, counts=float(len(ids)))
    raise ValueError("no detector image in this file")


def raw_figure(info, ax=None):
    """The raw image of raw_image() drawn (a new figure when ax is None); info["vmax"]: the top of the color scale
    (default: the 99.7th percentile of the image)."""
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import LogNorm
    fig = None
    if ax is None:
        fig, ax = plt.subplots(figsize=(5.6, 4.6))
    img = info["image"]
    cmap = plt.get_cmap("inferno").copy()
    cmap.set_bad("#E8EAE4")                                       # no pixel there
    if info["log"]:
        im = ax.imshow(np.where(np.isnan(img), np.nan, np.maximum(img, 0.5)), origin="lower", extent=info["extent"],
                       cmap=cmap, aspect="equal", norm=LogNorm(vmin=1, vmax=max(float(np.nanmax(img)), 2.0)))
    else:
        im = ax.imshow(img, origin="lower", extent=info["extent"], cmap=cmap, aspect="equal", vmin=0,
                       vmax=info.get("vmax") or max(float(np.nanpercentile(img, 99.7)), 1.0))
    ax.set(xlabel=info["xlabel"], ylabel=info["ylabel"])
    ax.set_title(info["what"][:60], fontsize=10)
    plt.colorbar(im, ax=ax, label="counts per pixel", shrink=0.9)
    if fig is not None:
        fig.tight_layout()
    return fig


def _odin_path():
    for p in (ROOT, os.path.join(ROOT, "odin")):
        if p not in sys.path:
            sys.path.insert(0, p)


def data_files(folder):
    """The measurement files of a proposal folder, oldest first: [(file name, title, kind)] (the panel writes
    odin_/loki_NNNNNN.nxs, NICOS <instr>_job_NNNNNN.hdf)."""
    import glob
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "*.nxs")) + glob.glob(os.path.join(folder, "*.hdf")),
                    key=os.path.getmtime):
        title, kind = _file_info(p)
        out.append((os.path.basename(p), title, kind))
    return out


def _choices(files):
    """The entries of the list of files: one per file, a tomography (images titled "... rot=<angle>" in a row) as ONE
    entry. [(label, value)], newest first; value: a file name, or ("tomo", (files...))."""
    items, i = [], 0
    while i < len(files):
        name, title, kind = files[i]
        m = _TOMO.match(title or "")
        if m and kind == "camera":
            j = i
            while j + 1 < len(files) and files[j + 1][2] == "camera" and \
                    (_TOMO.match(files[j + 1][1] or "") or [None, None])[1] == m.group(1):
                j += 1
            if j > i:
                group = tuple(f[0] for f in files[i:j + 1])
                items.append((f"{group[0]} to {group[-1]}: tomography “{m.group(1)}” ({len(group)} images)",
                              ("tomo", group)))
                i = j + 1
                continue
        items.append((f"{name}: {title or '(no title)'}", name))
        i += 1
    return list(reversed(items))


class Tomography:
    """The images of a tomography, ready to be looked at: the projections (raw), and one slice reconstructed by
    filtered back-projection (odin_radiography.fbp), at the height chosen. The transmission needs an open beam (and a
    dark): the camera images of the folder with the same pixels, the shutter open and no sample in the beam (sample
    'none' or the stage moved out), and with the shutter closed; without an open beam, an estimate (the brightest
    counts of the projections) and a warning."""

    def __init__(self, folder, files):
        import numpy as np
        _odin_path()
        import odin_radiography as rad
        import h5py
        self.files = [os.path.join(folder, f) for f in files]
        first = rad.image(self.files[0])
        keep = 180 if first["data"].shape[1] <= 128 else 90      # a quick look: enough projections, little memory
        self.n_all = len(self.files)
        if len(self.files) > keep:
            idx = np.unique(np.linspace(0, len(self.files) - 1, keep).round().astype(int))
            self.files = [self.files[i] for i in idx]
        shape = first["data"].shape
        self.n = shape[1]
        open_beam = dark = None
        for name, title, kind in data_files(folder):
            p = os.path.join(folder, name)
            if kind != "camera" or p in self.files:
                continue
            try:
                with h5py.File(p, "r") as f:
                    if f["entry/instrument/camera/data"].shape != shape:
                        continue
                    shutter = _text(f["entry/instrument/camera"].attrs.get("shutter", ""))
                    sample = _text(f["entry/sample/name"]) if "entry/sample/name" in f else ""
                    out = abs(float(f["entry/sample/x_translation"][()])) > 0.0075 if "entry/sample/x_translation" in f \
                        else False
            except (OSError, KeyError):
                continue
            if shutter == "closed":
                dark = p                                         # the last ones of the folder win
            elif sample.lower() in ("none", "") or sample.lower().startswith("no sample") or out:
                open_beam = p
        self.open_beam, self.dark = open_beam, dark
        self.angles = np.array([rad.image(f)["angle"] for f in self.files])
        if open_beam:
            T = np.array([rad.transmission(f, open_beam, dark) for f in self.files])
        else:                                                    # an estimate: the brightest counts = no sample
            B = np.array([rad.beam_image(f, dark) for f in self.files])
            T = np.clip(B / max(float(np.percentile(B, 99.5)), 1e-30), 1e-3, 2.0)
        P = np.nan_to_num(-np.log(T))
        o = np.argsort(self.angles)
        self.angles, self.P = self.angles[o], P[o]
        self.pixel = rad.pixel_mm(self.n)
        self.raw = [rad.image(self.files[k])["data"] for k in o]

    def slice(self, row):
        _odin_path()
        import odin_radiography as rad
        return rad.fbp(self.angles, self.P[:, row, :], pixel_mm=self.pixel)

    def figure(self, row=None):
        import matplotlib.pyplot as plt
        import numpy as np
        row = self.n // 2 if row is None else int(row)
        h = self.n * self.pixel / 2
        y_mm = (row - (self.n - 1) / 2) * self.pixel
        fig, ax = plt.subplots(1, 3, figsize=(13.5, 4.3), gridspec_kw=dict(width_ratios=[1, 1.15, 1]))
        a0 = self.raw[0]
        im = ax[0].imshow(a0, origin="lower", extent=(-h, h, -h, h), cmap="gray", vmin=0,
                          vmax=max(float(np.percentile(a0, 99.7)), 1))
        ax[0].axhline(y_mm, color="#F2C230", ls="--", lw=1.2)
        ax[0].set(xlabel="x (mm)", ylabel="y (mm)", title=f"One projection (raw counts), at {self.angles[0]:g}°")
        fig.colorbar(im, ax=ax[0], shrink=0.85, label="counts per pixel")
        im = ax[1].imshow(self.P[:, row, :], origin="lower", aspect="auto", cmap="magma",
                          extent=(-h, h, self.angles[0], self.angles[-1]))
        ax[1].set(xlabel="x (mm)", ylabel="angle of the stage (°)",
                  title=f"Sinogram of the dashed row: −ln T, {len(self.angles)} angles"
                        + (f" (of {self.n_all})" if self.n_all > len(self.angles) else ""))
        fig.colorbar(im, ax=ax[1], shrink=0.85, label="−ln T")
        s = self.slice(row)
        im = ax[2].imshow(s, origin="lower", extent=(-h, h, -h, h), cmap="magma", vmin=0,
                          vmax=max(float(np.percentile(s, 99.5)), 1e-3))
        ax[2].set(xlabel="x (mm)", ylabel="z, along the beam at 0° (mm)",
                  title=f"Slice at y = {y_mm:+.2f} mm (reconstructed)")
        fig.colorbar(im, ax=ax[2], shrink=0.85, label="Σ (cm⁻¹)")
        fig.tight_layout()
        return fig


def file_browser(folder, instrument="odin", log_file=None, refresh_after_each=True):
    """The files of a proposal folder, one to choose (newest first; a tomography is one entry), and two buttons:
    *Look inside* (the metadata: the groups and datasets of the NeXus file, analysis_chain._tree) and *See the image*
    (the raw image, raw_image; a tomography: its projections, sinogram and one reconstructed slice). The list follows
    the measurements of the page (measure_control.after_each: the newest file chosen, and its image shown at once
    unless another view is open) and can be refreshed by hand (NICOS).
    The file chosen can be given a new title (*Rename*: the title only, as at ESS the run number stays) or deleted
    (*Delete*, after a confirmation; a tomography: all its images): twin_files.retitle / delete (her remark of
    2026-11-27)."""
    import html as _html
    import live_view
    import nb_tools
    pick = w.Dropdown(description="Your file", layout=w.Layout(width="min(560px, 100%)"),
                      style={"description_width": "80px"})
    meta = w.Button(description="Look inside (metadata)", icon="search", layout=w.Layout(width="auto"))
    see = w.Button(description="See the image (raw data)", icon="image", button_style="primary",
                   layout=w.Layout(width="auto"))
    refresh = w.Button(description="Refresh the list", icon="refresh", layout=w.Layout(width="auto"))
    new_title = w.Text(placeholder="a new title for this file", layout=w.Layout(width="min(300px, 100%)"))
    rename = w.Button(description="Rename", icon="pen", layout=w.Layout(width="auto"),
                      tooltip="Change the title of the file chosen (its number and its data stay)")
    delete = w.Button(description="Delete", icon="trash", layout=w.Layout(width="auto"),
                      tooltip="Delete the file chosen (a tomography: all its images)")
    sure = w.Button(description="Yes, delete it", icon="trash", button_style="danger", layout=w.Layout(width="auto"))
    cancel = w.Button(description="Cancel", layout=w.Layout(width="auto"))
    ask = w.HTML()
    confirm = w.HBox([ask, sure, cancel], layout=w.Layout(display="none", flex_flow="row wrap", gap="8px",
                                                          align_items="center"))
    msg = w.HTML()
    note = w.HTML()
    view = w.HTML()
    fig = live_view.FigureImage()
    row = w.IntSlider(description="Height of the slice", min=0, max=127, value=64, continuous_update=False,
                      style={"description_width": "130px"}, layout=w.Layout(width="min(520px, 100%)", display="none"))
    state = {"tomo": None, "mode": None}

    def update(_=None, newest=False):
        files = data_files(folder) if os.path.isdir(folder) else []
        opts = _choices(files)
        keep = pick.value
        pick.options = opts
        values = [v for _, v in opts]
        pick.value = (keep if keep in values and not newest else (values[0] if values else None))
        if not values:
            view.value = "<i>No file yet: take a measurement first.</i>"

    def show_meta(_=None):
        state["mode"] = "meta"
        row.layout.display, fig.layout.display, note.value = "none", "none", ""
        v = pick.value
        if not v:
            view.value = "<i>No file yet: take a measurement first.</i>"
            return
        name = v[1][0] if isinstance(v, tuple) else v
        try:
            import analysis_chain
            t = analysis_chain._tree(os.path.join(folder, name), max_lines=200)
            extra = (f"<div class='tw-note'>The first image of the tomography; the others hold the same, at another "
                     f"angle (<code>entry/sample/rotation_angle</code>).</div>" if isinstance(v, tuple) else "")
            view.value = (extra + "<pre style='max-height:420px; overflow:auto; background:#F4F5F1; border-radius:8px; "
                          f"padding:8px 12px; font-size:12.5px; line-height:1.35'>{_html.escape(t)}</pre>")
        except Exception as e:                                   # noqa: BLE001
            view.value = f"<i>Cannot read it: {_html.escape(str(e))}</i>"

    def draw_tomo():
        with fig:
            state["tomo"].figure(row.value)

    def show_image(_=None):
        state["mode"] = "image"
        v = pick.value
        if not v:
            view.value = "<i>No file yet: take a measurement first.</i>"
            return
        view.value = nb_tools.loading("Drawing the raw data", "reading the file")
        fig.layout.display = "none"
        try:
            if isinstance(v, tuple):
                view.value = nb_tools.loading("Reconstructing a slice of the tomography",
                                              f"{len(v[1])} images read, a sinogram, a filtered back-projection")
                t = Tomography(folder, v[1])
                state["tomo"] = t
                row.max, row.value = t.n - 1, t.n // 2
                row.layout.display = None
                draw_tomo()
                warn = ("" if t.open_beam else "<br><b>No open beam found in your files</b> (camera, same pixels, "
                        "shutter open, no sample in the beam): the transmission is an estimate (the brightest counts "
                        "taken as the beam). Measure an open beam for a true Σ.")
                note.value = ("<div class='tw-note'><b>Left</b>: one image as recorded. <b>Middle</b>: the row at the "
                              "dashed line, −ln T at every angle (a sinogram). <b>Right</b>: that slice of the sample "
                              "rebuilt by filtered back-projection: Σ, how strongly each point stops neutrons. Move "
                              "the slider to cut at another height. This is already an analysis (open beam "
                              f"{'used: ' + os.path.basename(t.open_beam) if t.open_beam else 'missing'}"
                              f"{', dark: ' + os.path.basename(t.dark) if t.dark else ''}).{warn}</div>")
            else:
                row.layout.display = "none"
                info = raw_image(os.path.join(folder, v))
                with fig:
                    raw_figure(info)
                note.value = (f"<div class='tw-note'>{_html.escape(info['note'])} This is the raw data: nothing "
                              f"normalized or divided yet (that is the reduction, in the analysis).</div>")
            view.value = ""
        except Exception as e:                                   # noqa: BLE001
            view.value = f"<i>Cannot draw it: {_html.escape(str(e))}</i>"

    def names(v):
        return list(v[1]) if isinstance(v, tuple) else [v]

    def what(v):
        return (f"the tomography {v[1][0]} to {v[1][-1]} ({len(v[1])} images)" if isinstance(v, tuple) else v)

    def do_rename(_=None):
        import twin_files
        v = pick.value
        try:
            if not v:
                raise ValueError("no file to rename yet")
            twin_files.retitle(folder, names(v), new_title.value)
            msg.value = (f"<span style='color:#1E7B4E'>Renamed: {_html.escape(what(v))} is now "
                         f"“{_html.escape(new_title.value.strip())}”.</span>")
            new_title.value = ""
            update()
        except Exception as e:                                   # noqa: BLE001
            msg.value = f"<span style='color:#B3261E'>{_html.escape(str(e))}</span>"

    def ask_delete(_=None):
        v = pick.value
        if not v:
            msg.value = "<i>No file to delete yet.</i>"
            return
        msg.value = ""
        ask.value = (f"Delete <b>{_html.escape(what(v))}</b>? It cannot be undone (the beam time it used stays in "
                     f"your logbook).")
        confirm.layout.display = "flex"

    def do_delete(_=None):
        import twin_files
        confirm.layout.display = "none"
        v = pick.value
        try:
            gone = twin_files.delete(folder, names(v))
            msg.value = f"<span style='color:#1E7B4E'>Deleted: {_html.escape(what(v))} ({len(gone)} file(s)).</span>"
            state["tomo"], state["mode"] = None, None
            view.value, note.value = "", ""
            fig.layout.display, row.layout.display = "none", "none"
            update()
        except Exception as e:                                   # noqa: BLE001
            msg.value = f"<span style='color:#B3261E'>{_html.escape(str(e))}</span>"

    pick.observe(lambda c: setattr(confirm.layout, "display", "none"), "value")   # (a question about another file)
    rename.on_click(do_rename)
    delete.on_click(ask_delete)
    sure.on_click(do_delete)
    cancel.on_click(lambda _: setattr(confirm.layout, "display", "none"))

    def after_measurement():
        """A new measurement: the newest file chosen, and its image shown (not a whole tomography: the panel shows
        its slice already, and the reconstruction takes time)."""
        update(newest=True)
        v = pick.value
        if v and not isinstance(v, tuple) and state["mode"] is None:
            show_image()

    row.observe(lambda c: draw_tomo() if state["tomo"] is not None and row.layout.display != "none" else None,
                "value")
    meta.on_click(show_meta)
    see.on_click(show_image)
    refresh.on_click(lambda _: update())
    pick.observe(lambda c: (show_meta() if state["mode"] == "meta" else show_image() if state["mode"] == "image"
                            else None), "value")
    update()
    if refresh_after_each:
        import measure_control
        measure_control.after_each(after_measurement)
    return w.VBox([w.HBox([pick, refresh], layout=w.Layout(flex_flow="row wrap", gap="8px")),
                   w.HBox([meta, see], layout=w.Layout(flex_flow="row wrap", gap="8px")),
                   w.HBox([new_title, rename, delete], layout=w.Layout(flex_flow="row wrap", gap="8px")),
                   confirm, msg, view, row, fig, note])


def _pref_file(instrument, proposal):
    user = os.environ.get("TWIN_USER", "")
    return os.path.join(_run_root(), "progress", *([user] if user else []), f"measure_{instrument}_{proposal}.json")


class Panel:
    def __init__(self, instrument, proposal, samples=None, folder=None, how=None, device=None, show=True,
                 detectors=None, tomography=True, detector=None):
        self.instrument, self.proposal = instrument, str(proposal)
        self.detectors = tuple(detectors or ("timepix", "camera"))
        if not set(self.detectors) <= {"timepix", "camera"}:
            raise ValueError("detectors: 'timepix' and/or 'camera'")
        self.tomography = bool(tomography)
        self.detector = detector if detector in self.detectors else self.detectors[0]     # chosen first
        self.samples = None if samples is None else list(samples)    # [] : nothing but the open beam (none)
        self.folder = (folder or proposal_folder(instrument, proposal)).replace(os.sep, "/")
        if how not in (None, "panel", "nicos"):
            raise ValueError("how: None (the student chooses), 'panel' or 'nicos'")
        self.fixed = how
        if device is not None:                    # the instrument of the page (it already writes in the folder)
            setattr(self, instrument, device)
        if how:                                   # one way only: no choice, no preference kept
            self.box = w.VBox([_spin("Loading the panel of the instrument", "the twin of the instrument and its "
                                     "devices: a few seconds") if how == "panel" else w.HTML("")])
            if show:
                display(self.box)
                self.box.children = [self.widget()]
            return
        self.style = w.HTML()
        self.how = w.ToggleButtons(options=[("In NICOS (as at ESS)", "nicos"), ("Here, with a panel", "panel")],
                                   value=self._pref(), style={"button_width": "260px", "font_weight": "600"})
        self.how.add_class("twin-how")
        self.box = w.VBox()
        self.how.observe(lambda c: self._show(), "value")
        # the two choices side by side, large, in the middle of the page (as the button that opens NICOS below them)
        css = ("<style>.twin-how .widget-toggle-buttons, .twin-how.widget-toggle-buttons {flex-wrap: nowrap}"
               ".twin-how button.widget-toggle-button {height: 46px; font-size: 15px; border-radius: 10px; margin: 0 6px}"
               "</style>")
        display(w.VBox([w.HTML(css + "<b>How do you measure?</b> Either way, your files go to the folder of proposal "
                               f"{self.proposal}, and the rest of the notebook reads them."),
                        w.HBox([self.how], layout=w.Layout(justify_content="center", margin="8px 0 4px 0")),
                        self.style, self.box]))
        self._show()

    def widget(self):
        """The panel of the instrument as a widget (how="nicos": the button that opens NICOS)."""
        if self.fixed == "nicos":
            out = w.Output()
            with out:
                import nb_tools
                nb_tools.nicos(self.instrument)
            return out
        build = {"odin": self._odin_panel, "loki": self._loki_panel}.get(self.instrument)
        return build() if build else w.HTML(f"No panel for {self.instrument}: measure in NICOS.")

    def _ipython_display_(self):
        # the panel shows itself when made: nothing more when it is the last line of a cell (no "<Panel at 0x...>")
        pass

    def _pref(self):
        try:
            with open(_pref_file(self.instrument, self.proposal), encoding="utf-8") as f:
                return json.load(f).get("how", "nicos")
        except (OSError, ValueError):
            return "nicos"

    def _save_pref(self):
        p = _pref_file(self.instrument, self.proposal)
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"how": self.how.value}, f)
        except OSError:
            pass

    def _show(self):
        self._save_pref()
        if self.how.value == "nicos":
            self.style.value = ""
            out = w.Output()
            with out:
                import nb_tools
                nb_tools.nicos(self.instrument)
            self.box.children = [w.HTML("Follow the steps below, in the window of NICOS."), out]
        else:
            # the button of NICOS gone at once, a word while the panel is built (the instrument takes a few seconds)
            self.style.value = HIDE_NICOS
            self.box.children = [_spin("Loading the panel of the instrument", "the twin of the instrument and its "
                                       "devices: a few seconds")]
            panel = {"odin": self._odin_panel, "loki": self._loki_panel}.get(self.instrument)
            self.box.children = [panel() if panel else w.HTML(f"No panel for {self.instrument}: measure in NICOS.")]

    # ------------------------------------------------------------------ ODIN
    def _odin_panel(self):
        for p in (ROOT, os.path.join(ROOT, "odin")):
            if p not in sys.path:
                sys.path.insert(0, p)
        from odin_virtual import VirtualOdin
        import odin_viz as viz
        if not hasattr(self, "odin"):
            self.odin = VirtualOdin(session=os.environ.get("ODIN_SESSION", "student"))
            self.odin.use_folder(self.folder)
        odin = self.odin
        st = odin.status()
        # nothing mounted for the student: mounting the sample is the first step (a sample of another exercise
        # still on the stage is taken off)
        samples = self.samples if self.samples is not None else [n for n in odin.samples() if n != "none"]
        if st["sample"] not in samples and st["sample"] != "none":
            odin.move(sample="none")
            st = odin.status()
        import sample_library as sl
        lib_all = sl.load("odin", self.folder)                # (the library and the student's own samples: their titles)
        sample = w.Dropdown(options=[("— none (nothing mounted) —", "none")] + [(sample_label(lib_all, n), n) for n in samples],
                            value=st["sample"], description="Sample")
        shutter = w.ToggleButtons(options=["closed", "open"], value=st["shutter"], description="Shutter")
        stage = w.BoundedFloatText(value=st["stage_x"] * 1000, min=-500, max=500, step=1, description="Stage x (mm)")
        choppers = w.Dropdown(options=[("WFM", "wfm"), ("natural (band-pass + T0)", "natural")],
                              value=st["choppers"], description="Choppers")
        delta = w.Dropdown(options=[0.10, 0.20, 0.30], value=st["wfm_delta"], description="WFM δ (m)")
        # δ (distance between the two WFM choppers) means something only in WFM mode: shown only then
        def _delta_shown(*_):
            delta.layout.display = "" if choppers.value == "wfm" else "none"
        choppers.observe(_delta_shown, "value")
        _delta_shown()
        pinhole = w.Dropdown(options=[("10 mm", 0.01), ("20 mm", 0.02), ("30 mm", 0.03), ("40 mm", 0.04)], value=st["pinhole"],
                             description="Pinhole D")
        import source_power                  # the power of the source: read-only (the teacher, or the app)
        power = source_power.control(odin, width="auto")
        import sample_library as sl
        lib = sl.load("odin")
        max_kN = max((float((lib.get(n) or {}).get("load", {}).get("max_kN", 0)) for n in samples), default=0)
        load = w.FloatSlider(value=float(st.get("load") or 0), min=0, max=max_kN or 1, step=1, readout_format=".0f",
                             description="Load (kN)", continuous_update=False)
        t = w.BoundedFloatText(value=30, min=1, max=3600, step=1, description="Time (s)")
        title = w.Text(placeholder="e.g. open beam", description="Title")
        go = w.Button(description="Count", button_style="primary", icon="play", layout=w.Layout(width="auto"))
        # every measurement runs through measure_control (a Stop button, the settings locked while it runs; it runs
        # in a thread: what it prints goes to `status`, the live image to a FigureImage, not to an Output)
        import live_view
        from odin_virtual import Cancelled
        status = w.HTML()
        live_lab = w.HTML()
        live_img = live_view.FigureImage()
        # the measurement just taken, frame by frame: Play and the slider replay it, as it built up
        frames = {"draw": None, "list": []}
        play = w.Play(min=0, max=1, step=1, interval=350, value=0)
        scrub = w.IntSlider(min=0, max=1, value=0, readout=False, layout=w.Layout(width="240px"))
        w.jslink((play, "value"), (scrub, "value"))
        replay = w.HBox([w.HTML("<b>Replay the measurement</b>"), play, scrub],
                        layout=w.Layout(display="none", gap="8px", align_items="center"))
        out = w.VBox([status, live_lab, replay, live_img]).add_class("tw-out")
        last_draw = [0.0]

        def replay_reset():
            replay.layout.display = "none"
            frames["list"] = []

        def replay_ready(draw):
            """After a measurement: the frames kept can be played again (the last one shown)."""
            fl = frames["list"]
            if len(fl) < 2:
                return
            frames["draw"] = draw
            n = len(fl) - 1
            scrub.unobserve_all("value")
            play.max = scrub.max = n
            play.value = scrub.value = n
            scrub.observe(lambda c: frames["draw"](*frames["list"][c["new"]]) if frames["list"] else None, "value")
            replay.layout.display = ""

        def draw_count(image, toa, t_done):
            import matplotlib.pyplot as plt
            import numpy as np
            with live_img:
                fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw=dict(width_ratios=[1, 1.4]))
                im = ax[0].imshow(image, origin="lower", extent=[-7.05, 7.05, -7.05, 7.05], cmap="inferno", vmin=0,
                                  vmax=max(float(np.max(image)), 1.0))
                ax[0].set(xlabel="x (mm)", ylabel="y (mm)",
                          title=f"Detector after {t_done:.1f} s ({float(np.sum(image)):,.0f} neutrons)")
                fig.colorbar(im, ax=ax[0], label="counts per pixel")
                edges = np.linspace(0, viz.PULSE_MS, len(toa) + 1)
                ax[1].step(0.5 * (edges[1:] + edges[:-1]), toa, where="mid", color="tab:blue")
                ax[1].set(xlabel="time since the last pulse (ms)", ylabel="counts",
                          ylim=(0, max(float(np.max(toa)), 1) * 1.05), title="Arrival times (raw data, before reduction)")
                ax[1].grid(alpha=0.3)
                plt.tight_layout()

        def draw_camera(image, t_done, t_total, vmax):
            import numpy as np
            f = [1e3 * v for v in getattr(odin, "_field", (-7.05e-3, 7.05e-3, -7.05e-3, 7.05e-3))]
            info = dict(image=image, extent=tuple(f), xlabel="x (mm)", ylabel="y (mm)", log=False, vmax=vmax,
                        what=f"Camera after {t_done:.0f} s of {t_total:.0f} s ({float(np.sum(image)):,.0f} counts)")
            with live_img:
                raw_figure(info)

        def live_update(image, toa, t_done, t_total, step):
            """The detector image and the arrival times filling up during a count (as odin_viz.LiveCount)."""
            import matplotlib.pyplot as plt
            import numpy as np
            import nb_tools
            if step == "preparing":
                live_lab.value = nb_tools.loading("Preparing the instrument", "the first count of a session: the "
                                                  "neutrons that cross your sample are simulated (a few seconds)")
            elif step == "writing":
                live_lab.value = nb_tools.loading(f"Counted {t_total:.0f} s: writing the file",
                                                  "every neutron, with its pixel and its time, into a NeXus file")
            else:
                import odin_virtual as _ov
                fast = t_total / _ov.MAX_WALL_S if t_total > _ov.MAX_WALL_S else 0
                live_lab.value = f"Counting... {t_done:.0f} s / {t_total:.0f} s" + (
                    f" (played {fast:.0f}× faster than on the instrument)" if fast >= 1.5 else "")
            if step == "counting":                      # kept for the replay (the arrays grow in place: copies)
                frames["list"].append((np.array(image, dtype=np.float32), np.array(toa, dtype=np.float32), t_done))
            if step == "counting" and t_done < t_total and time.time() - last_draw[0] < 0.8:
                return
            last_draw[0] = time.time()
            draw_count(image, toa, t_done)

        def camera_update(image, t_done, t_total, step):
            """The camera image building up during the exposure (odin_virtual.camera(progress=...))."""
            import numpy as np
            import nb_tools
            if step == "writing":
                live_lab.value = nb_tools.loading(f"Exposed {t_total:g} s: writing the file",
                                                  "the image, with the settings of the instrument, into a NeXus file")
                return
            import odin_virtual as _ov
            fast = t_total / _ov.MAX_WALL_S if t_total > _ov.MAX_WALL_S else 0
            live_lab.value = f"Exposing... {t_done:.0f} s / {t_total:.0f} s" + (
                f" (played {fast:.0f}× faster than on the instrument)" if fast >= 1.5 else "")
            # the color scale of the full exposure from the start: the image brightens as the neutrons arrive
            vmax = max(float(np.percentile(image, 99.7)) * t_total / max(t_done, 1e-9), 1.0)
            frames["list"].append((np.array(image, dtype=np.uint32), t_done, t_total, vmax))
            live_img.layout.display = ""
            draw_camera(image, t_done, t_total, vmax)

        def count(_):
            try:
                settings()
                import nb_tools
                live_lab.value = nb_tools.loading("Starting the count", "setting the devices")
                replay_reset()
                f = odin.count(float(t.value), title=title.value or "", progress=live_update)
                live_lab.value = (f"File written: <b>{os.path.basename(f)}</b>. Below: the raw data of this count "
                                  f"(each neutron in its pixel, and when it arrived after the pulse); "
                                  f"<i>Replay</i> shows it again as it built up.")
                replay_ready(draw_count)
                print(f"written in the folder of proposal {self.proposal}: {os.path.basename(f)}")
            except Cancelled:
                live_lab.value = ""
            except Exception as e:
                print("Error:", e)
        # the integrating camera (radiography, tomography): as radiograph() and tomography() in NICOS
        cam = w.Button(description="Camera image", icon="camera", button_style="primary", layout=w.Layout(width="auto"))
        cam_px = w.Dropdown(options=[("standard (128 px, 110 µm)", 128), ("high resolution (512 px, 27.5 µm)", 512)],
                            value=128, description="Resolution")
        # the number of projections over 180° is the student's choice (a real tomography: hundreds to thousands)
        step = w.BoundedIntText(value=180, min=10, max=2000, step=10, description="Projections",
                                layout=w.Layout(width="250px"))
        tomo = w.Button(description="Run the tomography", icon="sync", layout=w.Layout(width="auto"))
        bar = w.IntProgress(value=0, min=0, max=1, layout=w.Layout(width="160px", display="none"))
        tomo_time = w.HTML()

        def _tomo_time(*_):
            n, dt = int(step.value), float(t.value)
            beam = n * dt
            fmt = (f"{beam / 3600:.1f} h" if beam >= 3600 else f"{beam / 60:.0f} min" if beam >= 60 else f"{beam:.0f} s")
            tomo_time.value = (f'<div class="tw-note">{n} projections over 180° (one every {180 / n:.3g}°) of '
                               f'{dt:g} s each: <b>{fmt} of beam</b> on the instrument (plus the rotation steps). The '
                               f'twin does not count in real time: it computes each image, a few seconds each '
                               f'(about {max(1, round(n * 6 / 60))} min here; longer at high resolution).</div>')
        step.observe(_tomo_time, "value")
        t.observe(_tomo_time, "value")
        _tomo_time()

        def settings():
            odin.move(sample=sample.value, shutter=shutter.value, stage_x=stage.value / 1000, choppers=choppers.value,
                      wfm_delta=delta.value, pinhole=pinhole.value)
            if max_kN:
                odin.move(load=float(load.value))

        def show_raw(f, what):
            """The raw image of the file just written, under the buttons."""
            try:
                info = raw_image(f)
                with live_img:
                    raw_figure(info)
                live_img.layout.display = ""
                live_lab.value = (f"{what} written: <b>{os.path.basename(f)}</b>. The raw image, as recorded: "
                                  f"{info['note']}")
            except Exception as e:                       # noqa: BLE001  (the file is written: only the picture failed)
                live_lab.value = f"{what} written: {os.path.basename(f)} (no picture: {e})"

        def image(_):
            try:
                settings()
                import nb_tools
                replay_reset()
                live_lab.value = nb_tools.loading("Opening the shutter of the camera",
                                                  f"{float(t.value):g} s of exposure, {cam_px.value} × {cam_px.value} "
                                                  f"pixels: the image builds up below")
                f = odin.camera(float(t.value), title=title.value or "", pixels=cam_px.value, progress=camera_update)
                print(f"camera image written in the folder of proposal {self.proposal}: {os.path.basename(f)} "
                      f"({odin.last_n_counts:,} counts)")
                show_raw(f, "Camera image")
                replay_ready(draw_camera)
            except Cancelled:
                live_lab.value = ""
            except Exception as e:
                print("Error:", e)

        def tomography(_):
            n_proj = int(step.value)
            angles = [round(k * 180.0 / n_proj, 4) for k in range(n_proj)]
            last_shown = [0.0]
            done = []
            try:
                settings()
                replay_reset()
                bar.max, bar.value, bar.layout.display = len(angles), 0, ""
                bar.style.description_width = "initial"
                t_start = time.time()

                import nb_tools
                live_img.layout.display = "none"
                live_lab.value = nb_tools.loading(f"Tomography: image 1 of {len(angles)}",
                                                  f"one camera image of {float(t.value):g} s at each angle, 0° to "
                                                  f"{angles[-1]:g}°")

                def advance(k, n, f):
                    done.append(f)
                    bar.value = k
                    el = time.time() - t_start
                    fmt = lambda s: f"{int(s // 60)} min {int(s % 60):02d} s" if s >= 60 else f"{int(s)} s"
                    bar.description = f"{k}/{n}" + (f" · {fmt(el / k * (n - k))} left" if 0 < k < n else "")
                    if k < n:
                        live_lab.value = nb_tools.loading(f"Tomography: image {k + 1} of {n}",
                                                          f"below, the last image taken (at {angles[k - 1]:g}°)")
                    if time.time() - last_shown[0] > 1.5 or k == n:     # the projection just taken, raw (not
                        last_shown[0] = time.time()                       # every one of a long series)
                        try:
                            with live_img:
                                raw_figure(raw_image(f))
                        except Exception:                 # noqa: BLE001
                            pass
                try:
                    files = odin.tomography(angles, float(t.value), title=title.value or "tomography",
                                            progress=advance, pixels=cam_px.value)
                finally:
                    odin.move(stage_rot=0.0)
                print(f"{len(files)} images of {float(t.value):g} s written ({os.path.basename(files[0])} to "
                      f"{os.path.basename(files[-1])})")
                live_lab.value = nb_tools.loading("Reconstructing one slice", "a first look: the middle row of the "
                                                  "images, by filtered back-projection")
                try:
                    tomo_view = Tomography(self.folder, [os.path.basename(x) for x in files])
                    with live_img:
                        tomo_view.figure()
                    live_lab.value = (
                        f"Tomography written: <b>{len(files)} images</b>. Left: one projection as recorded; middle: "
                        f"the dashed row at every angle (a sinogram); right: that slice of the sample, rebuilt (Σ: "
                        f"how strongly each point stops neutrons). Other heights: <i>Look into your files</i>."
                        + ("" if tomo_view.open_beam else " <b>No open beam yet</b> (camera, shutter open, no sample "
                           "in the beam, same resolution): the slice uses an estimate of the beam."))
                except Exception as e:                    # noqa: BLE001
                    live_lab.value = f"Tomography written ({len(files)} images); no reconstruction: {e}"
            except Cancelled:
                print(f"Tomography stopped after {len(done)} of {len(angles)} images (those stay in the folder).")
                live_lab.value = ""
            except Exception as e:
                print("Error:", e)

        # the Timepix3 in histogram mode (long exposures: counts per wavelength bin), as tof_histogram() in NICOS
        hist = w.Button(description="Histogram image (Timepix3)", icon="th-large", layout=w.Layout(width="auto"))

        def histogram(_):
            try:
                settings()
                import nb_tools
                live_img.layout.display = "none"
                replay_reset()
                live_lab.value = nb_tools.loading("Taking the histogram image",
                                                  f"{float(t.value):g} s: the Timepix3 counts per pixel and "
                                                  f"wavelength bin")
                f = odin.tof_image(float(t.value), title=title.value or "")
                print(f"histogram image written in the folder of proposal {self.proposal}: {os.path.basename(f)} "
                      f"({odin.last_n_counts:,} counts)")
                show_raw(f, "Histogram image")
            except Cancelled:
                live_lab.value = ""
            except Exception as e:
                print("Error:", e)

        t.max = 4 * 3600
        actions = [(go, count), (hist, histogram), (cam, image), (tomo, tomography)]     # Control: further down
        locked = [sample, shutter, stage, choppers, delta, pinhole, *([load] if max_kN else []), t, title, cam_px, step,
                  *source_power.lockable(power)]
        # operando samples (a battery on its cycler): the time of the cycle, and a film of the cycle with the camera
        operando = [n for n in samples if (lib.get(n) or {}).get("operando")]
        op_box = []
        if operando:
            cyc = w.BoundedFloatText(value=float(st.get("cycle_time", 0.0)), min=0, max=55, step=0.5,
                                     description="Cycle time (h)")
            every = w.Dropdown(options=[("every 5 h", 5.0), ("every 2.5 h", 2.5), ("every hour", 1.0)], value=2.5,
                               description="Film", layout=w.Layout(width="250px"))
            film = w.Button(description="Film the cycle (camera)", icon="film", layout=w.Layout(width="auto"))
            fbar = w.IntProgress(value=0, min=0, max=1, layout=w.Layout(width="160px", display="none"))

            def film_cycle(_):
                try:
                    settings()
                    times = [round(k * every.value, 2) for k in range(int(55 / every.value + 1e-9) + 1)]
                    fbar.max, fbar.value, fbar.layout.display = len(times), 0, ""
                    for tc in times:
                        odin.move(cycle_time=float(tc))
                        odin.camera(float(t.value), title=f"{title.value or 'cell'} {tc:g} h", pixels=cam_px.value)
                        fbar.value += 1
                    cyc.value = times[-1]
                    print(f"{len(times)} camera images of {float(t.value):g} s, from 0 to {times[-1]:g} h of the cycle")
                except Cancelled:
                    print(f"Film stopped after {fbar.value} images (those stay in the folder).")
                except Exception as e:
                    print("Error:", e)

            actions.append((film, film_cycle))
            locked += [cyc, every]
            cyc.observe(lambda c: odin.move(cycle_time=float(c["new"])), "value")
            op_box = [_card("Battery cycler", *_fit(cyc), _row(every, film, fbar),
                            note="The time since the start of the cycle (the state of the cell), and a film of the "
                                 "cycle: one camera image of the time set above at each step.")]
        # polarized imaging (samples with a field map): as polarimetry() and polarization_matrix() in NICOS
        magnetic = [n for n in samples if (lib.get(n) or {}).get("field")]
        pol_box = []
        if magnetic:
            rot = w.BoundedFloatText(value=float(st["stage_rot"]), min=-180, max=180, step=1, description="Rotation (°)")
            polz = w.ToggleButtons(options=["out", "in"], value=st["polarizer"], description="Polarizer")
            s_in = w.Dropdown(options=["+x", "-x", "+y", "-y", "+z", "-z"], value=st["spin_in"], description="Spin in")
            s_out = w.Dropdown(options=["x", "y", "z"], value=st["spin_out"], description="Analyzer")
            one = w.Button(description="Polarized image", icon="compass", layout=w.Layout(width="auto"))
            full = w.Button(description="Polarization matrix (18 images)", icon="th", layout=w.Layout(width="auto"))
            pbar = w.IntProgress(value=0, min=0, max=18, layout=w.Layout(width="160px", display="none"))

            def pol_settings():
                settings()
                odin.move(stage_rot=float(rot.value), polarizer=polz.value, spin_in=s_in.value, spin_out=s_out.value)

            def pol_one(_):
                try:
                    pol_settings()
                    replay_reset()
                    f = odin.polarimetry(float(t.value), title=title.value or "")
                    print(f"polarized image written in the folder of proposal {self.proposal}: {os.path.basename(f)} "
                          f"(spin in {s_in.value}, analyzer {s_out.value}, {odin.last_n_counts:,} counts)")
                    show_raw(f, "Polarized image")
                except Cancelled:
                    pass
                except Exception as e:
                    print("Error:", e)

            def pol_full(_):
                try:
                    polz.value = "in"
                    pbar.value, pbar.layout.display = 0, ""
                    replay_reset()
                    pol_settings()
                    files = odin.polarization_matrix(float(t.value), title=title.value or "",
                                                     progress=lambda k, n, f: setattr(pbar, "value", k))
                    print(f"18 polarized images of {float(t.value):g} s written "
                          f"({os.path.basename(files[('+x', 'x')])} to {os.path.basename(files[('-z', 'z')])})")
                    show_raw(files[('-z', 'z')], "Polarization matrix (the last of the 18 images)")
                except Cancelled:
                    print(f"Matrix stopped after {pbar.value} of 18 images (those stay in the folder).")
                except Exception as e:
                    print("Error:", e)

            actions += [(one, pol_one), (full, pol_full)]
            locked += [rot, polz, s_in, s_out]
            one.button_style = "primary"
            pol_box = [_card("Polarized imaging", *_fit(rot, polz, s_in, s_out), _row(one, full, pbar), action=True,
                             note="Timepix3, counts per wavelength. <i>Polarization matrix</i> takes the 18 images "
                                  "(spin in ±x, ±y, ±z; analyzer x, y, z), each of the time set above.")]
        # Stop and locked settings: each button through measure_control (one status box for all, the Stop button of
        # the measurement under way next to the box)
        import measure_control as mc
        if not self.tomography:
            actions = [(b, fn) for b, fn in actions if b is not tomo]
        buttons = [b for b, _ in actions]
        stops = []
        for b, fn in actions:
            ctl = mc.Control(odin, b, lock=locked + [x for x in buttons if x is not b],
                             stopped=None if fn.__name__ in ("tomography", "film_cycle", "pol_full")   # (they say it)
                             else "Measurement stopped: nothing of it was recorded.")
            ctl.status = status
            ctl.on_click(fn)
            stops.append(ctl.stop)
        out.children = [w.HBox(stops), *out.children]
        settings_cards = _grid(
            _card("Sample", *_fit(sample, stage, *([load] if max_kN else []))),
            _card("Beam", *_fit(shutter, choppers, delta, pinhole, power)),
            _card("Each measurement", *_fit(t, title), note="One file per measurement, with its title."))
        tomo_row = [_row(step, tomo, bar), tomo_time] if self.tomography else []
        card_a = _grid(
            _card("Detector A · Timepix3 (time of flight)", _row(go, hist), action=True,
                  note="<b>Use it when you need the wavelength</b> (Bragg edges, strain, phases). "
                       "<i>Count</i>: every neutron with its time of flight. <i>Histogram image</i>: long exposures."),
            *pol_box)
        card_b = _grid(
            _card("Detector B · Camera (integrating)", *_fit(cam_px), _row(cam), *tomo_row, action=True,
                  note="<b>Use it for pictures</b>: all wavelengths together (radiography)"
                       + (", or a tomography (one image per angle over 180°)." if self.tomography else ".")),
            *op_box)
        # one detector at a time (her remark of 2026-11-27): the student chooses it, only its card is shown
        cards = {"timepix": card_a, "camera": card_b}
        pick_det = None
        if len(self.detectors) == 1:
            only = self.detectors[0]
            detector_box = cards[only]
            intro = ("The instrument, as in NICOS: set the devices, then measure with the "
                     + ("Timepix3 (detector A)" if only == "timepix" else "camera (detector B)")
                     + f"; one file per measurement, in the folder of proposal {self.proposal}.")
        else:
            labels = {"timepix": "A · Timepix3 (time of flight)", "camera": "B · Camera (integrating)"}
            pick_det = w.ToggleButtons(options=[(labels[d], d) for d in self.detectors], value=self.detector,
                                       description="Measure with", style={"button_width": "240px"})
            detector_box = w.VBox()

            def _det(*_):
                detector_box.children = [cards[pick_det.value]]
            pick_det.observe(_det, "value")
            _det()
            for b in buttons:                        # (no change of detector while a measurement runs)
                b.observe(lambda c: setattr(pick_det, "disabled", any(x.disabled for x in buttons)), "disabled")
            intro = ("The instrument, as in NICOS: set the devices, choose the <b>detector</b> your question needs, "
                     f"then measure; one file per measurement, in the folder of proposal {self.proposal}.")
        head = ([_card("Detector", pick_det, note="<b>A</b>: every neutron with its wavelength (Bragg edges, strain, "
                                                  "phases, polarization). <b>B</b>: pictures, all wavelengths together "
                                                  "(radiography, tomography).")] if pick_det else [])
        return _layout(intro, settings_cards, *head, detector_box, out)

    # ------------------------------------------------------------------ LoKI
    def _loki_panel(self):
        for p in (ROOT, os.path.join(ROOT, "loki")):
            if p not in sys.path:
                sys.path.insert(0, p)
        from virtual_loki import VirtualLoki
        if not hasattr(self, "loki"):
            self.loki = VirtualLoki(session=os.environ.get("LOKI_SESSION", "student"))
            self.loki.use_folder(self.folder)
        loki = self.loki
        st, ch = loki.state, loki.choices
        import sample_library as sl
        try:
            lib_all = sl.load("loki", self.folder)
        except Exception:                                # noqa: BLE001 (the ids, then)
            lib_all = {}
        samples = self.samples if self.samples is not None else list(ch["sample"])
        if "empty_beam" not in samples:            # nothing in the beam: the start, and the empty-beam measurement
            samples = ["empty_beam"] + samples
        if st["sample"] not in samples:
            loki.move(sample="empty_beam")
            st = loki.state
        widgets = {
            "sample": w.Dropdown(options=[(sample_label(lib_all, n), n) for n in samples], value=st["sample"],
                                 description="Sample"),
            "heavy_shutter": w.ToggleButtons(options=list(ch["heavy_shutter"]), value=st["heavy_shutter"],
                                             description="Heavy shutter"),
            "shutter": w.ToggleButtons(options=list(ch["shutter"]), value=st["shutter"], description="Fast shutter"),
            "collimation": w.Dropdown(options=list(ch["collimation"]), value=st["collimation"], description="Collimation"),
            "pulse_skipping": w.ToggleButtons(options=list(ch["pulse_skipping"]), value=st["pulse_skipping"],
                                              description="Pulse skipping"),
            "detector_distance": w.Dropdown(options=list(ch["detector_distance"]), value=st["detector_distance"],
                                            description="Detector (m)"),
        }
        _fit(*widgets.values(), label=120)
        import source_power                  # the power of the source: read-only (the teacher, or the app)
        power = source_power.control(loki, width="auto")
        t = w.BoundedFloatText(value=60, min=1, max=3600, step=1, description="Time (s)")
        title = w.Text(placeholder="e.g. empty cell", description="Title")
        go = w.Button(description="Count", button_style="primary", icon="play", layout=w.Layout(width="auto"))
        import measure_control as mc
        from virtual_loki import Cancelled
        # Stop and locked settings (measure_control): the count stops once its simulation is done, before writing
        ctl = mc.Control(loki, go, lock=[*widgets.values(), t, title, *source_power.lockable(power)])
        import live_view
        import nb_tools
        live_lab = w.HTML()
        live_img = live_view.FigureImage()
        out = w.VBox([ctl.stop, ctl.status, live_lab, live_img]).add_class("tw-out")

        def count(_):
            try:
                live_img.layout.display = "none"
                live_lab.value = nb_tools.loading(
                    f"Counting {float(t.value):g} s",
                    "the first count of a new setting (sample, collimation, detector) is simulated first: up to a few "
                    "minutes; the same setting again takes seconds")
                loki.move(**{k: x.value for k, x in widgets.items()})
                f = loki.count(float(t.value), title=title.value or "")
                print(f"written in the folder of proposal {self.proposal}: {os.path.basename(f)} "
                      f"({loki.last_n_counts:,} neutrons)")
                try:                                       # the raw image of the file just written
                    info = raw_image(f)
                    with live_img:
                        raw_figure(info)
                    live_lab.value = (f"File written: <b>{os.path.basename(f)}</b>. The raw image, as recorded: "
                                      f"{info['note']}")
                except Exception as e:                     # noqa: BLE001
                    live_lab.value = f"File written: {os.path.basename(f)} (no picture: {e})"
            except Cancelled:
                live_lab.value = ""
            except Exception as e:
                live_lab.value = ""
                print("Error:", e)

        ctl.on_click(count)
        k = list(widgets)
        return _layout(
            f"The instrument, as in NICOS: set the devices, then count. Your files go to the folder of proposal "
            f"{self.proposal}.",
            _grid(_card("Sample and beam", *[widgets[n] for n in k if n in ("sample", "heavy_shutter", "shutter")],
                        power),
                  _card("Collimation and detector", *[widgets[n] for n in k if n not in ("sample", "heavy_shutter",
                                                                                       "shutter")]),
                  _card("Each measurement", *_fit(t, title, label=120), _row(go), action=True,
                        note="One file per count, with its title.")),
            out)
