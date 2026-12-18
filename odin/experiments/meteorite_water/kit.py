"""What the module pages of "What is hidden inside a Martian meteorite?" share at run time (module_page.Module.kit).

  * instrument(M): the virtual ODIN, writing in the student's proposal folder, the sample of the proposal mounted;
  * the files of the proposal: images(M, setup), tomography(M), reconstruction(M);
  * the catch-up measurements (NEEDS, have, make): what an earlier module measures, taken by Maja if missing;
  * truth(M): the true values of the sample mounted, from its description (the right answers of the questions);
  * panel(M), nicos_box(M), files_box(M): the measuring step and the logbook;
  * so_far_figure(M, module): the figure of the "So far" box of a module.
"""
import base64
import time
import json
import os
import re

import numpy as np

TRUTH_VERSION = 6                   # 6: the open beam of every pinhole (module 1, "Build your camera", 2026-12-08)
SETUPS = {"standard": (128, 0.03), "high resolution": (512, 0.01)}     # camera pixels, pinhole side (m)
DET_DIST_M = 0.05                   # m: sample to scintillator of the fixed setups (the camera lab of module 1 moves it)
CHOPPERS = "natural"                # the chopper mode of the camera images (band-pass + T0: the most neutrons)
T_STD = 20.0                        # s: each image of the standard setup (module 1)
T_HR = {"dark": 600.0, "open beam": 3000.0, "sample": 600.0}          # s: the high-resolution images (module 2)
# Naver et al. (2026), Table S2, quoted at 25 meV (1.8 Å; ICON's own beam is cold, mean about 2.6 Å): the matrix, the clasts without and with hydrogen (cm⁻¹)
ICON = dict(matrix=0.45, clast_no_h=0.57, h_rich=1.9)
RHO_REGION = 3.0                    # g/cm³, the density of an H-rich region taken by the page (part "How much water")
WATER = "stdlib::LiquidWaterH2O_T293.6K.ncmat"
# the tomography: 90 images, one every 2°, each with the exposure of the setup of the series (her decision of
# 2026-12-16: 30 angles were too few, the rule (π/2)·N asks for hundreds; streaks and rings around the grains). The
# twin computes one image in about 1.6 s (512 pixels): 90 images in a few minutes.
ANGLES = np.arange(0, 180, 2.0)
TOMOGRAPHY_MODULES = ("m3_tomography",)   # the modules whose panel offers the tomography
# ONE setup through the whole series (her decision of 2026-12-09: "the same parameters in every module, those found in
# module 1"): the setup with which the student found the transmission in module 1 (saved then), else Maja's, which
# meets her limits (blur 26 µm, pixel 27.5 µm, noise over a grain 0.17 % in 600 s)
MAJA_SETUP = dict(px=512, D=0.03, l_mm=6.0, t=600.0)
N_TOMO = len(ANGLES)


# --------------------------------------------------------------------------- the instrument
def instrument(M):
    from odin_virtual import VirtualOdin
    odin = VirtualOdin(session=os.environ.get("ODIN_SESSION", "student"))
    odin.use_folder(M.folder)
    if M.sample:
        odin.move(sample=M.sample)          # the sample of the proposal is on the rotation stage
    return odin


# --------------------------------------------------------------------------- the files of the proposal
def rows(M):
    import odin_reduction as red
    return [r for r in red.measurements(M.folder) if r.get("detector") == "camera"]


def _setup_of(r):
    for name, (px, d) in SETUPS.items():
        if (r.get("pixels") == px and abs(r.get("pinhole_m", 0) - d) < 1e-6 and r.get("choppers") == CHOPPERS
                and abs(r.get("detector_distance_m", DET_DIST_M) - DET_DIST_M) < 1e-6):
            return name
    return "other"


def images(M, setup):
    """(sample, open beam, dark) of a setup: the paths of the last ones (None when missing); the images of the
    tomography are not counted."""
    out = {"sample": None, "open beam": None, "dark": None}
    for r in rows(M):
        if _setup_of(r) == setup and not r["title"].startswith("tomography") and r["kind"] in out:
            if r["kind"] == "sample" and r.get("stage_rot_deg", 0) != 0:
                continue
            out[r["kind"]] = os.path.join(M.folder, r["file"])
    return out["sample"], out["open beam"], out["dark"]


def the_setup(M):
    """The setup of the series: dict(px, D, l_mm, t), the student's of module 1, else Maja's."""
    st = M._state().get("setup")
    return dict(st) if st else dict(MAJA_SETUP)


def setup_key(s):
    return (int(s["px"]), round(float(s["D"]), 3), round(float(s["l_mm"]), 1))


def row_key(r):
    return (int(r["pixels"]), round(float(r.get("pinhole_m") or 0), 3),
            round(1000 * float(r.get("detector_distance_m") or 0), 1))


def setup_text(s):
    return f"{s['px']} pixels, pinhole {1000 * s['D']:.0f} mm, l = {s['l_mm']:g} mm, {_fmt_t(s['t'])} per image"


def images_of(M, key):
    """(sample, open beam, dark) of a setup key (pixels, pinhole, distance): the last ones, the student's own first
    (Maja's only when he has none); the tomography and turned images are not counted."""
    out = {}
    for own in (True, False):
        for r in rows(M):
            if row_key(r) != key or r["title"].startswith("tomography") or r["kind"] not in ("sample", "open beam", "dark"):
                continue
            if (("Maja" not in r["title"]) != own) or (r["kind"] == "sample" and (r.get("stage_rot_deg") or 0) != 0):
                continue
            out.setdefault(own, {})[r["kind"]] = os.path.join(M.folder, r["file"])
    a, b = out.get(True, {}), out.get(False, {})
    pick = lambda k: a.get(k) or b.get(k)
    return pick("sample"), pick("open beam"), pick("dark")


def tomography(M):
    """The images of the last tomography (from its image at 0° on), sorted by angle."""
    files = []
    for r in rows(M):
        if r["title"].startswith("tomography") and r["kind"] == "sample":
            if r["stage_rot_deg"] == 0:
                files = []
            files.append(os.path.join(M.folder, r["file"]))
    return files


def tomography_key(M):
    """The setup key of the last tomography (None without one)."""
    files = set(os.path.basename(f) for f in tomography(M))
    for r in rows(M):
        if r["file"] in files:
            return row_key(r)
    return None


_REC = {}


def reconstruction(M):
    """The filtered back-projection of the last tomography (kept while the page is open)."""
    import odin_radiography as tomo
    files = tomography(M)
    _, O, D = images_of(M, tomography_key(M)) if files else (None, None, None)
    if len(files) < 10 or O is None:
        raise ValueError("no tomography in your proposal folder yet")
    key = (tuple(files), O, D)
    if key not in _REC:
        _REC.clear()
        # the slices kept on disk, out of the proposal folder: a page opened again reads them back (her question of
        # 2026-12-16: reopening a started module took ages, each slice back-projected anew)
        import tempfile
        _REC[key] = tomo.Reconstruction(files, O, D, cache_dir=os.path.join(tempfile.gettempdir(), "odin_twin_slices"))
    return _REC[key]


# --------------------------------------------------------------------------- catch-up
NEEDS = {
    "radio_standard": dict(text=f"the first look (module 1): a dark, an open beam and a radiograph of {T_STD:g} s "
                                f"each, standard setup"),
    "radio_hr": dict(text=f"the high-resolution images (Maja's setup): a dark of {T_HR['dark']:g} s, an open beam of "
                          f"{T_HR['open beam']:g} s and a radiograph of {T_HR['sample']:g} s"),
    "radio": dict(text="the images of module 1 with the setup of the series: a dark, an open beam and a radiograph of "
                       "the rock"),
    "tomography": dict(text=f"the tomography (module 3): {len(ANGLES)} images over 180°, one every "
                            f"{180 / len(ANGLES):g}°, with the setup of the series (a dark and an open beam first, if "
                            f"missing)"),
}


def have(M, key):
    if key == "radio_standard":
        return all(images(M, "standard")[:2])
    if key == "radio_hr":
        return all(images(M, "high resolution")[:2])
    if key == "radio":
        return all(images_of(M, setup_key(the_setup(M)))[:2])
    if key == "tomography":
        k = tomography_key(M)
        return len(tomography(M)) >= 10 and k is not None and all(images_of(M, k)[1:2])
    raise KeyError(key)


_SHOWN = {}             # the scale of the open beam just shown (the dark and the projections use it)


def _show(say, odin, kind, caption):
    """The image just taken by Maja, on the catch-up box (module_page: say.image), if the page can show it (her
    request of 2026-12-15). Same gray scale for all the images of a series: the one of the open beam (the dark is
    then black, the piece darker than the beam)."""
    fn = getattr(say, "image", None)
    if fn is None:
        return
    try:
        img = odin.last_image.astype(float)
        step = max(1, img.shape[0] // 128)
        img = img[::step, ::step]
        if kind == "open beam" or "hi" not in _SHOWN:
            _SHOWN["hi"] = float(np.percentile(img, 99.5)) or 1.0
        fn(base64.b64encode(_png(img, "gray", 0.0, _SHOWN["hi"])).decode(), caption)
    except Exception:                                    # noqa: BLE001 (an image not shown never stops the catch-up)
        pass
    if kind in ("dark", "open beam"):
        # the dark takes no computing time: its line and image were replaced at once by those of the open beam (her
        # remark of 2026-12-16: "the message of Maja taking the dark never appears"); each stays 2 s on screen
        time.sleep(2.0)


_KIND_SAID = {"dark": "the dark: shutter closed, only the noise of the camera",
              "open beam": "the open beam: the piece moved out, the beam alone",
              "sample": "the radiograph of the piece, at 0°"}
# the line above the image says what Maja is measuring now, the image what she has just taken (her remark of
# 2026-12-16: "Maja: open beam" above an image of the dark looked contradictory)
_KIND_NOW = {"dark": "the dark", "open beam": "the open beam", "sample": "the radiograph of the piece"}


def _starting(say, kind, where):
    """A measurement of Maja starts: the line and the image box both say which one (module_page: say.measuring)."""
    say(f"Maja is measuring {_KIND_NOW[kind]}, {where}...")
    fn = getattr(say, "measuring", None)
    if fn is not None:
        fn(f"{_KIND_SAID[kind]} ({where})")


def _shoot(odin, setup, kind, t, title, say=None):
    px, d = SETUPS[setup]
    odin.move(choppers=CHOPPERS, pinhole=d, diffuser="in", shutter="closed" if kind == "dark" else "open",
              stage_x=0.5 if kind == "open beam" else 0.0, stage_rot=0.0, detector_distance=DET_DIST_M)
    f = odin.camera(t, title=title, pixels=px)
    if say is not None:
        _show(say, odin, kind, f"{_KIND_SAID[kind]} ({setup}, {t:g} s)")
    return f


# What waits for the tomography (her remark of 2026-12-11: Maja took it, and the cells below still said "no
# tomography yet"): each cell that needs it registers here, and runs as soon as a tomography is in the folder, taken
# by the student (tomography_room) or by Maja (make). Keyed by the cell, so a cell run again replaces its entry.
_AFTER_TOMO = {}


def when_tomography(key, fn):
    """Run fn once a tomography is in the folder (now if it already is)."""
    _AFTER_TOMO[key] = fn


def _wait_tomography(M, key, fn, text):
    """Show text, then fn(M) in its place as soon as a tomography is in the folder."""
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    note = w.HTML(f"<div class='tw-note'>{text}</div>")
    out = w.Output()
    display(w.VBox([note, out]))

    def later():
        if len(tomography(M)) >= 10:
            note.value = ""
            _AFTER_TOMO.pop(key, None)
            with into(out):
                fn(M)
    when_tomography(key, later)


def tomography_ready():
    """Called when a tomography has just been taken: runs what waits for it."""
    for key, fn in list(_AFTER_TOMO.items()):
        try:
            fn()
        except Exception as e:                       # noqa: BLE001
            print(f"{key}: {e}")


def make(M, key, say):
    """Takes the measurements of `key` as an earlier module would (titles marked "(Maja)")."""
    odin = M.instrument
    odin.reset_cancel()
    odin.move(sample=M.sample)
    if key == "radio_standard":
        for kind, t in (("dark", T_STD), ("open beam", T_STD), ("sample", T_STD)):
            _starting(say, kind, f"standard, {t:g} s")
            _shoot(odin, "standard", kind, t, f"{'meteorite 0 deg' if kind == 'sample' else kind} (standard, Maja)",
                   say)
    elif key == "radio_hr":
        for kind, t in T_HR.items():
            _starting(say, kind, f"high resolution, {t:g} s")
            _shoot(odin, "high resolution", kind, t,
                   f"{'meteorite 0 deg' if kind == 'sample' else kind} (high resolution, Maja)", say)
    elif key == "radio":
        s = the_setup(M)
        for kind in ("dark", "open beam", "sample"):
            _starting(say, kind, setup_text(s))
            odin.move(choppers=CHOPPERS, pinhole=s["D"], diffuser="in", shutter="closed" if kind == "dark" else "open",
                      stage_x=0.5 if kind == "open beam" else 0.0, stage_rot=0.0, detector_distance=s["l_mm"] / 1000)
            odin.camera(s["t"], title=f"{'meteorite' if kind == 'sample' else kind} (Maja)", pixels=s["px"])
            _show(say, odin, kind, f"{_KIND_SAID[kind]} ({setup_text(s)})")
    elif key == "tomography":
        s = the_setup(M)
        # the dark and the open beam of the setup, those missing only (her remarks of 2026-12-16: a tomography with
        # an open beam but no dark was reconstructed without it; and no radiograph of the meteorite: the projection
        # at 0° of the tomography is that image)
        _, have_o, have_d = images_of(M, setup_key(s))
        for kind, have in (("dark", have_d), ("open beam", have_o)):
            if have:
                # said, not skipped in silence (her question of 2026-12-16: "does Maja not take the dark?")
                say(f"Maja already has {_KIND_NOW[kind]} of this setup in your folder: she reuses it.")
                time.sleep(2.0)
                continue
            _starting(say, kind, setup_text(s))
            odin.move(choppers=CHOPPERS, pinhole=s["D"], diffuser="in", shutter="closed" if kind == "dark" else "open",
                      stage_x=0.5, stage_rot=0.0, detector_distance=s["l_mm"] / 1000)
            odin.camera(s["t"], title=f"{kind} (Maja)", pixels=s["px"])
            _show(say, odin, kind, f"{_KIND_SAID[kind]} ({setup_text(s)})")
        odin.move(choppers=CHOPPERS, pinhole=s["D"], diffuser="in", shutter="open", stage_x=0.0,
                  detector_distance=s["l_mm"] / 1000)
        say(f"Maja is measuring the tomography: 0 of {len(ANGLES)} projections done...")
        if getattr(say, "measuring", None) is not None:
            say.measuring(f"projection 1 of {len(ANGLES)}, the piece turned to {ANGLES[0]:.0f}°")
        try:
            def prog(k, n, f):
                say(f"Maja is measuring the tomography: {k} of {n} projections done...")
                _show(say, odin, "sample", f"projection {k} of {n}, the piece turned to {ANGLES[k - 1]:.0f}°")
            odin.tomography(ANGLES, s["t"], title="tomography (Maja)", pixels=s["px"], progress=prog)
        finally:
            odin.move(stage_rot=0.0)
        tomography_ready()
    else:
        raise KeyError(key)


# --------------------------------------------------------------------------- the true values of the sample
def _water_mass_fraction(cfg):
    """Water by mass of an NCrystal "phases<f1*solid::...&f2*water>" configuration (volume fractions)."""
    parts = re.findall(r"([0-9.]+)\*([^&>]+)", cfg)
    mass = {}
    for f, mat in parts:
        rho = 1.0 if "Water" in mat else float(re.search(r"/([0-9.]+)gcm3", mat).group(1))
        mass["water" if "Water" in mat else "solid"] = float(f) * rho
    return mass.get("water", 0.0) / sum(mass.values())


def truth(M):
    """The true values of the sample mounted (piece of NWA 7034): what the questions check, never written in the
    pages. Σ in ODIN's beam (natural mode: the spectrum seen by the camera, 10 mm pinhole)."""
    import odin_radiography as tomo
    import sample_library as sl
    from odin_virtual import VirtualOdin
    spec = M.spec
    mats = sl.material_cfgs(spec)
    import odin_camera
    probe = VirtualOdin(session="spectrum")
    probe.move(choppers=CHOPPERS, pinhole=0.01, diffuser="in", shutter="open")
    spectrum = probe.camera_spectrum()
    lam_mean = float(np.sum(spectrum[0] * spectrum[1]) / np.sum(spectrum[1]))
    calib = {n: (m.get("calibrate") or {}) for n, m in spec["scene"]["materials"].items()}
    icon_matrix = float(calib["matrix"].get("sigma_cm", ICON["matrix"]))
    icon_h1 = float(calib["H-rich region 1"].get("sigma_cm", ICON["h_rich"]))
    s_matrix = tomo.effective_sigma(mats["matrix"], spectrum)
    s_h1 = tomo.effective_sigma(mats["H-rich region 1"], spectrum)
    s_water = tomo.effective_sigma(WATER, spectrum)
    s_clast = s_matrix * ICON["clast_no_h"] / icon_matrix          # the clast without hydrogen, as the page takes it
    x1, y1, z1 = sl.body_center(spec, "H-rich region 1")
    thick_mm = float(spec["scene"]["bodies"][0]["shape"]["size"][2])
    # neutrons per pixel and second of the open beam, per MW of the source (the power is applied in the pages)
    rates = {}
    for setup, (px, d) in SETUPS.items():
        probe.move(pinhole=d, stage_x=0.5, sample=M.sample)
        probe.power_mw = 1.0
        probe.camera(100.0, write=False, pixels=px)
        img = probe.last_image.astype(float)
        c = px // 2
        rates[setup] = float(img[c - px // 8:c + px // 8, c - px // 8:c + px // 8].mean() / 100.0)
    # module 1 (the camera lab): the open beam of each pinhole, per pixel of 128 x 128 (110 µm), per second and MW
    # (a pixel of n x n gets (128/n)² of it: the same scintillator efficiency in the twin, odin_hybrid.image)
    rate_pinhole = {}
    for d in PINHOLES:
        probe.move(pinhole=d, stage_x=0.5, sample=M.sample)
        probe.power_mw = 1.0
        probe.camera(100.0, write=False, pixels=128)
        img = probe.last_image.astype(float) - odin_camera.dark_mean(128, 100.0)   # minus the mean dark of the camera
        rate_pinhole[f"{d:.2f}"] = float(img[48:80, 48:80].mean() / 100.0)
    f_formula = (s_h1 - s_clast) / s_water
    return dict(
        sample=M.sample, lam_mean=lam_mean, thickness_mm=thick_mm,
        sigma_matrix=s_matrix, sigma_h1=s_h1, sigma_water=s_water, sigma_clast=s_clast,
        icon_matrix=icon_matrix, icon_h1=icon_h1, icon_clast=ICON["clast_no_h"],
        t_matrix=float(np.exp(-s_matrix * thick_mm / 10)), t_matrix_pct=100 * float(np.exp(-s_matrix * thick_mm / 10)),
        ratio_true=s_h1 / s_matrix, ratio_icon=icon_h1 / icon_matrix,
        x1=x1, y1=y1, z1=z1,
        water_mass_true=_water_mass_fraction(mats["H-rich region 1"]),
        water_mass_formula=f_formula / RHO_REGION,
        rate_std_per_mw=rates["standard"], rate_hr_per_mw=rates["high resolution"],
        rate_pinhole_per_mw=rate_pinhole,
    )


# --------------------------------------------------------------------------- the measuring step, the logbook
def panel(M, detectors=("camera",)):
    """The panel of the instrument (measure_panel.py), writing in the student's proposal folder: the camera only (the
    images of this experiment are camera images; module 3 asks for the Timepix3 alone, detectors=("timepix",), for its
    counts neutron by neutron), and its tomography only in the module of the tomography (her remark of 2026-11-27:
    "Run the tomography" in module 1 confuses a student)."""
    import measure_panel
    measure_panel.Panel("odin", M.proposal, samples=[M.sample], folder=M.folder, how="panel", device=M.instrument,
                        detectors=tuple(detectors), tomography=M.mod["id"] in TOMOGRAPHY_MODULES)
    files_box(M)


def nicos_box(M):
    """NICOS: the button that opens it (in the app), and the logbook of the proposal folder."""
    import ipywidgets as w
    from IPython.display import display
    try:
        import nb_tools
        nb_tools.nicos("odin")
    except Exception:                                    # noqa: BLE001 (outside the app: no button)
        display(w.HTML("<i>Open NICOS from the app (tab Instrument).</i>"))
    files_box(M)


def files_box(M):
    """The logbook of the proposal folder (read from the files themselves), with a Refresh button."""
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    out = w.Output()
    btn = w.Button(description="Refresh my files", icon="refresh", layout=w.Layout(width="auto"))

    def show(_=None):
        with into(out):
            rs = rows(M)
            if not rs:
                print("No image yet in the folder of proposal", M.proposal)
            n_tomo = 0
            for r in rs:
                if r["title"].startswith("tomography"):
                    n_tomo += 1
                    continue
                print(f"{r['file']}  {r['title'][:38]:38s} {r['kind']:10s} t = {r['t_s']:6g} s  {_setup_of(r)}")
            if n_tomo:
                print(f"... and {n_tomo} images of tomography")

    # renaming: the title written in the file (entry/title), as in the logbook (her request, repeated: 2026-12-04)
    pick = w.Dropdown(description="Rename", layout=w.Layout(width="420px"), style={"description_width": "60px"})
    new = w.Text(placeholder="new title", layout=w.Layout(width="260px"))
    ren = w.Button(description="Rename", icon="pencil", layout=w.Layout(width="auto"))
    ren_msg = w.HTML()

    def fill_pick():
        rs = [r for r in rows(M) if not r["title"].startswith("tomography")]
        pick.options = [("(choose a file)", "")] + [(f"{r['file']}: {r['title'][:40]}", r["file"]) for r in reversed(rs)]

    def on_ren(_):
        if not pick.value or not new.value.strip():
            ren_msg.value = "Choose a file and type its new title."
            return
        try:
            rename(M, pick.value, new.value.strip())
            ren_msg.value = f"{pick.value} is now <b>{new.value.strip()}</b>."
            new.value = ""
        except Exception as e:                       # noqa: BLE001
            ren_msg.value = f"Not renamed: {e}"
        show()
        fill_pick()

    def refresh(_=None):
        show()
        fill_pick()

    # deleting: the chosen file, or every file of the exercise (her request of 2026-12-08); a second click confirms
    dele = w.Button(description="Delete this file", icon="trash", layout=w.Layout(width="auto"))
    dele_all = w.Button(description="Delete all my files", icon="trash", button_style="danger",
                        layout=w.Layout(width="auto"))
    armed = {}

    def ask(btn_, what, label):
        if armed.get(what):
            return True
        armed.clear()
        armed[what] = True
        ren_msg.value = f"Click <b>{label}</b> again to confirm: it cannot be undone."
        return False

    def on_dele(_):
        if not pick.value:
            ren_msg.value = "Choose a file in the list first."
            return
        if not ask(dele, pick.value, "Delete this file"):
            return
        armed.clear()
        ren_msg.value = f"{pick.value} deleted." if delete_files(M, [pick.value]) else "Nothing deleted."
        refresh()

    def on_dele_all(_):
        if not ask(dele_all, "*", "Delete all my files"):
            return
        armed.clear()
        n = delete_files(M, [r["file"] for r in rows(M)])
        ren_msg.value = f"{n} files deleted: the folder of your proposal is empty."
        refresh()

    btn.on_click(refresh)
    ren.on_click(on_ren)
    dele.on_click(on_dele)
    dele_all.on_click(on_dele_all)
    show()
    fill_pick()
    display(w.VBox([w.HTML("<b>Your files</b> (the folder of your proposal, read from the files):"), out,
                    w.HBox([btn]), w.HBox([pick, new, ren, dele]), w.HBox([dele_all]), ren_msg]))


def delete_files(M, files):
    """Deletes files of the proposal folder (only there); forgets the files chosen in the transmission lab. Returns
    how many were deleted."""
    n = 0
    for f in files:
        path = os.path.join(M.folder, os.path.basename(f))
        if os.path.isfile(path):
            os.remove(path)
            n += 1
    if n:
        M._save_state(transmission={})
    return n


def rename(M, file, title):
    """Gives a file of the proposal a new title (entry/title of the NeXus file: what the logbook shows)."""
    import h5py
    path = os.path.join(M.folder, os.path.basename(file))
    times = os.stat(path)
    with h5py.File(path, "r+") as f:
        if "entry/title" in f:
            del f["entry/title"]
        f["entry/title"] = str(title)[:80]
    os.utime(path, (times.st_atime, times.st_mtime))      # the logbook keeps the order in which the files were taken


# --------------------------------------------------------------------------- figures
def _radiograph(ax, M, setup, title):
    import odin_radiography as tomo
    S, O, D = (own_images(M) or images_of(M, setup_key(the_setup(M)))) if setup == "own" else images(M, setup)
    if not (S and O):
        ax.text(0.5, 0.5, f"no {setup} radiograph", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        return None
    T = tomo.transmission(S, O, D)
    im = ax.imshow(T, origin="lower", extent=tomo.extent(), cmap="gray", vmin=0.8, vmax=1.0)
    ax.set(xlabel="x (mm)", ylabel="y (mm)", title=title)
    return im, T


def so_far_figure(M, module):
    """The figure of the "So far" box: what the earlier modules produced, from the student's own files."""
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    if module == "m8_game":                    # the game is on the other piece: nothing of the first one to recall
        return
    view = live_view.FigureImage()
    t = M.truth
    with view:
        if module in ("m2_radiograph", "m3_tomography"):
            fig, ax = plt.subplots(figsize=(5.6, 4.4))
            own, ref = bool(M._state().get("setup")), M.module_ref(1)
            r = _radiograph(ax, M, "own", f"Your radiograph of {ref}" if own and ref else
                            "Your first radiograph" if own else "The first radiograph (Maja's setup)")
            if r:
                fig.colorbar(r[0], ax=ax, label="T")
        else:                                              # after the tomography: a slice through the largest clast
            rec = reconstruction(M)
            y = round(t["y1"] / 0.0275) * 0.0275
            fig, ax = plt.subplots(figsize=(9, 3.6))
            im = ax.imshow(rec.horizontal(y), origin="lower", extent=_ext(), cmap="magma", vmin=0, vmax=2.0)
            ax.set(xlim=(-4.6, 4.6), ylim=(-1.6, 1.6), xlabel="x (mm)", ylabel="depth z (mm)",
                   title=f"A horizontal slice of the tomography, at y = {y:.2f} mm")
            spot = M._state().get("spot")
            if spot:
                ax.plot(spot["x"], spot["z"], "c+", ms=14, mew=1.5)
            fig.colorbar(im, ax=ax, label="Σ (cm⁻¹)")
        plt.tight_layout()
    display(view)


def _ext():
    import odin_radiography as tomo
    return tomo.extent()


def save_spot(M, **kw):
    """The spot measured in module 5 (kept with the proposal: module 6 starts from it)."""
    M._save_state(spot={k: round(float(v), 4) for k, v in kw.items()})


def spot(M):
    return M._state().get("spot")


def describe_truth(t):
    return json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in t.items()}, indent=1)


# --------------------------------------------------------------------------- the analysis widgets of the pages
def central_t(T, half_mm=1.0):
    """Mean transmission in a square of 2 half_mm around the center of the image (mostly matrix)."""
    import odin_radiography as tomo
    n = T.shape[0]
    h = max(1, int(round(half_mm / tomo.pixel_mm(n))))
    c = n // 2
    return float(np.nanmean(T[c - h:c + h, c - h:c + h]))


# code level 3: the free block "My own analysis" at the end of the page (module_page.Experiment.free_analysis)
FREE_GIVEN = r"""
import os
import numpy as np, matplotlib.pyplot as plt
import odin_reduction as red, odin_radiography as tomo
rows = red.measurements(M.folder)                    # every file of your proposal, with what it is
print(len(rows), "files in the folder of your proposal:")
for r in rows:
    print("  ", r["file"], r.get("detector"), r.get("pixels"), r["kind"], r["title"])
"""
FREE_HELP = r"""
Already loaded: `rows` (your files: `file`, `kind`, `title`, `detector`, `pixels`...), `np`, `plt`, `red`, `tomo`.
Useful:

| Call | Gives |
|---|---|
| `M.kit.images(M, "standard")` / `M.kit.images(M, "high resolution")` | the paths of your last sample, open beam and dark images of a setup |
| `tomo.transmission(S, O, D)` | the transmission T, pixel by pixel (dark subtracted, per proton charge) |
| `tomo.beam_image(path, dark)` | the image of the beam alone; `tomo.pixel_mm(n)`: the size of a pixel (mm) |
| `M.kit.tomography(M)` | the images of your last tomography, sorted by angle |
| `tomo.sinogram(files, O, D)` | `(angles, P)`, P[angle, row, x'] = −ln T |
| `rec = M.kit.reconstruction(M)` | your tomogram: `rec.horizontal(y_mm)`, `rec.vertical(z_mm)` (slices of Σ, cm⁻¹), `rec.value(x, y, z, r)` (mean Σ in a ball) |
| `M.kit.event_files(M)` | the Timepix3 event files of module 3 |
| `M.truth["sigma_water"]`, `M.truth["sigma_clast"]` | Σ of liquid water and of the dry clast in ODIN's beam (cm⁻¹) |
"""


def noise_ratio(T_std, T_hr, half_mm=1.0):
    """The noise of the high-resolution transmission divided by that of the standard one: the spread (standard
    deviation) of T in a square of 2 half_mm of matrix at the center (code level 3 of module 2)."""
    import odin_radiography as tomo

    def noise(T):
        n = T.shape[0]
        c, h = n // 2, max(1, int(round(half_mm / tomo.pixel_mm(n))))
        return float(np.nanstd(T[c - h:c + h, c - h:c + h]))
    return noise(T_hr) / noise(T_std)


def radiograph_box(M, setup, y0=0.0, result=None):
    """Button "Show the transmission": T = (S − D)/(O − D) of the last images of a setup, its profile along a line
    (slider), and the mean T in the 2 × 2 mm at the center (kept in result["T"] if a dict is given)."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    import odin_radiography as tomo
    from IPython.display import display
    height = w.FloatSlider(value=y0, min=-6.5, max=6.5, step=0.05, description="Line y (mm)", continuous_update=True,
                           layout=w.Layout(width="420px"))
    btn = w.Button(description="Show the transmission", button_style="success", icon="image",
                   layout=w.Layout(width="auto"))
    img = live_view.FigureImage()
    txt = w.HTML()

    def show(_=None):
        own = own_images(M) if setup == "own" else None
        S, O, D = own or (images_of(M, setup_key(the_setup(M))) if setup == "own" else images(M, setup))
        if not (S and O):
            txt.value = (f"Not possible yet: take first an open beam and a radiograph with the {setup} setup "
                         f"(the measurements above), then click again.")
            return
        T = tomo.transmission(S, O, D)
        n = T.shape[0]
        tc = central_t(T)
        if result is not None:
            result["T"] = tc
        with img:
            fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.4), gridspec_kw=dict(width_ratios=[1, 1.25]))
            im = a.imshow(T, origin="lower", extent=tomo.extent(), cmap="gray", vmin=0.8, vmax=1.0)
            fig.colorbar(im, ax=a, label="transmission T")
            a.axhline(height.value, color="tab:orange", lw=1)
            a.add_patch(plt.Rectangle((-1, -1), 2, 2, fill=False, ec="tab:cyan", lw=1))
            a.set(xlabel="x (mm)", ylabel="y (mm)",
                  title=f"T, {M.renumber('your images of module 1') if own else ('Maja' + chr(39) + 's images' if setup == 'own' else setup)} ({n} px)")
            row = int(np.clip(round(height.value / tomo.pixel_mm(n) + (n - 1) / 2), 0, n - 1))
            b.plot(np.linspace(tomo.extent()[0], tomo.extent()[1], n), T[row], color="tab:orange", lw=0.8)
            b.set(xlabel="x (mm)", ylabel="transmission T", title=f"Profile at y = {height.value:.2f} mm",
                  ylim=(0.75, 1.05), xlim=(-5, 5))
            b.grid(alpha=0.3)
            plt.tight_layout()
        txt.value = (("" if own or setup != "own" else
                      f"<i>You have not found the transmission in {M.renumber('module 1')}: these are Maja's images "
                      f"({setup_text(the_setup(M))}).</i><br>")
                     + f"Files: radiograph {os.path.basename(S)}, open beam {os.path.basename(O)}, dark "
                     f"{os.path.basename(D) if D else '(none: not subtracted)'}. Mean transmission in the cyan "
                     f"square (2 × 2 mm at the center): <b>T = {tc:.3f}</b>.")

    btn.on_click(show)
    height.observe(live_view.throttled(lambda: show() if img.value else None), "value")
    display(w.VBox([w.HBox([btn]), height, txt, img]))      # the slider under the button (her remark of 2026-11-27)
    show()


T_TPX = 4.0                         # s: each count of the Timepix3 in module 3 (dark, open beam, sample)
PINHOLE_TPX = 0.01                  # m: the pinhole of those counts (as the course page of 2026-11-23)


def event_files(M):
    """(sample, open beam, dark): the last event files of the Timepix3 (module 3) in the proposal folder, natural
    mode, pinhole 10 mm (None when missing)."""
    import odin_reduction as red
    rs = [r for r in red.measurements(M.folder) if "detector" not in r and r.get("kind") in ("dark", "open beam", "sample")
          and r.get("choppers") == CHOPPERS and abs(r.get("pinhole_m", 0) - PINHOLE_TPX) < 1e-6
          and abs(r.get("stage_rot_deg", 0)) < 0.01]
    last = lambda kind: next((os.path.join(M.folder, r["file"]) for r in reversed(rs) if r["kind"] == kind), None)
    return last("sample"), last("open beam"), last("dark")


def reduce_box(M, result=None):
    """Button "Reduce": the three event files of the Timepix3 through the reduction of ESS (odin_reduction: scippnexus,
    essreduce/essimaging, proton charge, dark, open beam), the transmission image and the proton charges; the mean T in
    the 2 × 2 mm at the center goes in result["T"]. Runs in a thread (measure_control: Stop, the page stays usable)."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    import measure_control as mc
    import odin_radiography as tomo
    from IPython.display import display
    btn = w.Button(description="Reduce", button_style="success", icon="cogs", layout=w.Layout(width="auto"))
    img = live_view.FigureImage()
    txt = w.HTML()

    def run(_):
        S, O, D = event_files(M)
        if not (S and O):
            print("Take first the three counts of the Timepix3 (the table above): " + ", ".join(
                k for k, f in (("dark", D), ("open beam", O), ("sample", S)) if not f) + " missing.")
            return
        import odin_reduction as red
        print("Reducing the three files with the workflow of ESS (about a minute: millions of neutrons, one by one)...")
        r = red.reduce(S, O, D, n_pixels=128)
        T = np.asarray(r["image"].values, dtype=float)
        tc = central_t(T)
        if result is not None:
            result["T"] = tc
        with img:
            fig, ax = plt.subplots(figsize=(6, 4.6))
            im = ax.imshow(T, origin="lower", extent=tomo.extent(), cmap="gray", vmin=0.75, vmax=1.05)
            fig.colorbar(im, ax=ax, label="transmission T")
            ax.add_patch(plt.Rectangle((-1, -1), 2, 2, fill=False, ec="tab:cyan", lw=1))
            ax.set(xlabel="x (mm)", ylabel="y (mm)", xlim=(-5, 5),
                   title="Transmission from the events (128 × 128 pixels, all λ)")
            plt.tight_layout()
        nm = r["normalization"]
        mc_ = lambda k: nm[k]["charge_uC"] / 1000 if k in nm else float("nan")
        txt.value = (f"Files: sample {os.path.basename(S)}, open beam {os.path.basename(O)}, dark "
                     f"{os.path.basename(D) if D else '(none)'}. Proton charge of each run: sample {mc_('E'):.1f} mC, "
                     f"open beam {mc_('O'):.1f} mC, dark {mc_('N'):.1f} mC. Mean transmission in the cyan square: "
                     f"<b>T = {tc:.3f}</b>, so Σ = −ln T / 0.2 cm = <b>{-np.log(tc) / 0.2:.2f} cm⁻¹</b>.")
        ctl.clear()

    ctl = mc.Control(M.instrument, btn, stopped=None)
    ctl.on_click(run)
    display(w.VBox([w.HBox([btn, ctl.stop]), ctl.status, txt, img]))


class _Val:
    """x, y or z of the explorer, read as a slider was (.value), for the pages that use them."""
    def __init__(self, wd, name):
        self._wd, self._n = wd, name

    @property
    def value(self):
        return float(getattr(self._wd, self._n))

    @value.setter
    def value(self, v):
        setattr(self._wd, self._n, float(v))


EXPLORER_BOX = dict(x0=-4.6, x1=4.6, z0=-1.6, z1=1.6, y0=-6.6, y1=6.6)      # what the slices show (mm)


def your_grain(M):
    """(x, y, z) of the grain the student followed in the sinogram (module 3 part 2): x and z of her answer to "Your
    grain" (or of the point of the tracer), y the height of the tracer; None before."""
    sino = M._state().get("sino") or {}
    xz = _grain_answer(M) or ([sino["x"], sino["z"]] if "x" in sino else None)
    if xz is None or "y" not in sino:
        return None
    return dict(x=float(xz[0]), y=float(sino["y"]), z=float(xz[1]))


def explorer(M, measure=True, start=None, rec=None, keep=True, extra=(), mark=None, cards=False, on_cards=None):
    """The slices of the tomography with a cross dragged on them (odin_console.VolumeExplorer, her requests of
    2026-12-10: the sliders were slow; drag the cross on the image): the horizontal slice at the height y and the
    vertical slice at the depth z; the cross moves at once, the slice that changed is computed when it is let go (only
    the box of EXPLORER_BOX). "Measure Σ": Σ in a ball of 0.06 mm around the cross and the matrix around it (0.4-0.6
    mm away, the median); the spot is kept with the proposal (save_spot, unless keep=False). rec: another
    reconstruction (the game); extra: widgets put under it. Returns x, y, z (objects with .value) and the last measure
    (dict, filled by Measure Σ)."""
    import ipywidgets as w
    import odin_console
    from IPython.display import display
    if mark == "grain":                       # the grain of part 2, marked, and the cross starts on it
        mark = your_grain(M)
        if mark and not start:
            start = mark
    st = start or spot(M) or {}
    rec = rec or reconstruction(M)
    B = EXPLORER_BOX
    vmax = 2.0
    step = float(rec.pixel)
    hd = float(M.spec["scene"]["bodies"][0]["shape"]["size"][2]) / 2 if getattr(M, "spec", None) else 1.0
    y0 = st["y"] if "y" in st else round(M.truth["y1"] / step) * step
    mm = rec.mm
    kx = np.where((mm >= B["x0"]) & (mm <= B["x1"]))[0]
    kz = np.where((mm >= B["z0"]) & (mm <= B["z1"]))[0]
    ky = np.where((mm >= B["y0"]) & (mm <= B["y1"]))[0]
    box = dict(x0=float(mm[kx[0]] - step / 2), x1=float(mm[kx[-1]] + step / 2), z0=float(mm[kz[0]] - step / 2),
               z1=float(mm[kz[-1]] + step / 2), y0=float(mm[ky[0]] - step / 2), y1=float(mm[ky[-1]] + step / 2))
    wd = odin_console.VolumeExplorer(ctx=dict(box=box, vmax=vmax, step=step, measure=bool(measure),
                                              zlim=[-hd, hd], zoom=6, r_spot=max(0.06, float(rec.pixel)),
                                              mark=mark or None,
                                              cards="noise" if cards == "noise" else bool(cards)),
                                     x=float(st.get("x", 0.0)), y=float(y0), z=float(st.get("z", 0.0)))
    last = {}

    def pack(a):
        v = np.clip(255 * np.asarray(a, float) / vmax, 0, 255).astype(np.uint8)
        return dict(nx=int(a.shape[1]), ny=int(a.shape[0]), data=base64.b64encode(v.tobytes()).decode())

    def hslice(_=None):
        wd.hbusy = True
        X, Z = np.meshgrid(mm[kx], mm[kz])
        h = rec._bp([rec._row(wd.y)], X.ravel(), Z.ravel()).reshape(len(kz), len(kx))
        wd.hslice = pack(h)
        wd.hbusy = False

    def vslice(_=None):
        wd.vbusy = True
        v = rec._bp(list(ky), mm[kx], np.full(len(kx), wd.z))
        wd.vslice = pack(v)
        wd.vbusy = False

    def measure_(_=None):
        x, y, z = wd.x, wd.y, wd.z
        r0 = max(0.06, rec.pixel)                 # a ball that holds voxels also with 110 µm pixels (the game)
        s_spot = rec.value(x, y, z, r0)
        ang = np.linspace(0, 2 * np.pi, 12, endpoint=False)
        ring = [rec.value(x + d * np.cos(a), y, float(np.clip(z + d * np.sin(a), -0.85, 0.85)), max(0.04, rec.pixel))
                for d in (0.4, 0.6) for a in ang]
        mat = float(np.median(ring))
        last.update(x=x, y=y, z=z, sigma=s_spot, matrix=mat)
        if keep:
            save_spot(M, x=x, y=y, z=z, sigma=s_spot, matrix=mat)
        wd.result = (f"At x = {x:.2f}, y = {y:.2f}, z = {z:.2f} mm: <b>Σ = {s_spot:.2f} cm⁻¹</b>; the matrix around "
                     f"it: <b>Σ = {mat:.2f} cm⁻¹</b>; ratio spot / matrix = <b>{s_spot / mat:.1f}</b>.")

    wd.observe(hslice, "y")
    wd.observe(vslice, "z")
    wd.observe(measure_, "request")

    key = {"noise": "noise_cards", "game": "game_cards"}.get(cards, "cards")   # the game keeps its own cards
    stored = lambda: list(M._state().get(key) or [])

    def keep_noise(lst):
        # the points of matrix of module 5 (her request of 2026-12-11: cards that can be removed, as before): one voxel
        # each; their scatter is the noise of a voxel
        vals = [k["sigma"] for k in lst]
        M._save_state(**{key: lst, "noise_pts": vals,
                         "noise_sigma": float(np.std(vals, ddof=1)) if len(vals) > 1 else None})

    def act(change):
        # the cards (module 4): keep = measure here and keep it, with a thumbnail of the slice around it
        a = change["new"] or {}
        # never the same place twice (her request of 2026-12-17; the page says which card it is)
        same = lambda k, x, y, z: abs(k["x"] - x) <= 0.005 and abs(k["y"] - y) <= 0.005 and abs(k["z"] - z) <= 0.005
        if a.get("kind") == "keep" and any(same(k, wd.x, wd.y, wd.z) for k in stored()):
            return
        if a.get("kind") == "keep" and cards == "noise":
            h = rec.horizontal(wd.y)
            ext = _ext()
            jx = int((wd.x - ext[0]) / (ext[1] - ext[0]) * h.shape[1])
            jz = int((wd.z - ext[2]) / (ext[3] - ext[2]) * h.shape[0])
            r = 0.25
            sel_x = np.where(np.abs(mm - wd.x) <= r)[0]
            sel_z = np.where(np.abs(mm - wd.z) <= r)[0]
            Xc, Zc = np.meshgrid(mm[sel_x], mm[sel_z])
            crop = rec._bp([rec._row(wd.y)], Xc.ravel(), Zc.ravel()).reshape(len(sel_z), len(sel_x))
            png = base64.b64encode(_png(crop, "magma", 0, vmax)).decode()
            keep_noise((stored() + [dict(x=round(wd.x, 4), y=round(wd.y, 4), z=round(wd.z, 4),
                                         sigma=round(float(h[jz, jx]), 4), png=png)])[-10:])
        elif a.get("kind") == "drop" and cards == "noise":
            lst = stored()
            i = int(a.get("i", -1))
            if 0 <= i < len(lst):
                lst.pop(i)
            keep_noise(lst)
        elif a.get("kind") == "clear" and cards == "noise":
            keep_noise([])
        elif a.get("kind") == "keep":
            measure_()
            r = 0.4
            sel_x = np.where(np.abs(mm - last["x"]) <= r)[0]
            sel_z = np.where(np.abs(mm - last["z"]) <= r)[0]
            Xc, Zc = np.meshgrid(mm[sel_x], mm[sel_z])
            crop = rec._bp([rec._row(last["y"])], Xc.ravel(), Zc.ravel()).reshape(len(sel_z), len(sel_x))
            png = base64.b64encode(_png(crop, "magma", 0, vmax)).decode()
            cs = stored() + [dict({k: round(float(v), 4) for k, v in last.items()}, png=png)]
            M._save_state(**{key: cs[-(12 if cards == "game" else 8):]})
        elif a.get("kind") == "drop":
            cs = stored()
            i = int(a.get("i", -1))
            if 0 <= i < len(cs):
                cs.pop(i)
            M._save_state(**{key: cs})
        elif a.get("kind") == "clear":
            M._save_state(**{key: []})
        else:
            return
        wd.cards = stored()
        if on_cards:
            on_cards()

    if cards:
        wd.cards = stored()
        wd.observe(act, "action")
    hslice()
    vslice()
    display(w.VBox([wd] + list(extra)))
    return _Val(wd, "x"), _Val(wd, "y"), _Val(wd, "z"), last


def explorer_when_ready(M, **kw):
    """The slices (explorer) once a tomography is in the folder; before, a button that looks again (module 4: the
    student takes the tomography in the same page)."""
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    out = w.Output()
    btn = w.Button(description="Look inside (once the tomography is taken)", icon="cube", button_style="success",
                   layout=w.Layout(width="auto"))
    msg = w.HTML()

    def go(_=None):
        if len(tomography(M)) < 30:
            msg.value = "No tomography in your folder yet: the slices appear as soon as it is taken above."
            when_tomography("explorer", go)
            return
        _AFTER_TOMO.pop("explorer", None)
        msg.value = "Filtering the projections (a few seconds)..."
        with into(out):
            explorer(M, **kw)
        msg.value = ""
        btn.layout.display = "none"

    btn.on_click(go)
    display(w.VBox([btn, msg, out]))
    go()


# --------------------------------------------------------------------------- the game (the last module)
GAME_BUDGET_S = 4 * 3600            # the beam the Mars team could get for the second piece: one night shift of 4 hours
GAME_OTHER = {"meteorite_nwa7034": "meteorite_nwa7034_b", "meteorite_nwa7034_b": "meteorite_nwa7034"}


def game_piece(M):
    """The piece of the game: the other piece of the stone (piece B if A is mounted, A if B is)."""
    return GAME_OTHER.get(M.sample, "meteorite_nwa7034_b")


def game_folder(M):
    """The files of the game: a folder of their own, next to the data of the proposal (they never mix with them)."""
    return os.path.join(os.path.dirname(M.folder), "game", "raw").replace(os.sep, "/")


def game_beam(n, t, t_open):
    """Beam time (s) of a plan: a dark and n projections of t s, an open beam of t_open s."""
    return t + t_open + n * t


def game_hit(piece, x, y, z, r=0.06):
    """What the cross is on: 'large' (one of the three large H-rich regions, those of Naver et al.), 'small' (another
    H-rich region) or None; tested on 7 points of a ball of radius r around the cross (as Measure Σ)."""
    import sample_library as sl
    spec = sl.load("odin")[piece]
    scene = sl.SceneSample(spec).scene
    pts = [(x, y, z)] + [(x + dx, y + dy, z + dz) for dx, dy, dz in
                         ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r))]
    mats = [m or "" for m in scene.material_at(np.array(pts))]
    if any(m in ("H-rich region 1", "H-rich region 2", "H-rich region 3") for m in mats):
        return "large"
    if any(m.startswith("H-rich") for m in mats):
        return "small"
    return None


GAME_POINTS = {"large": 100, "small": 60}
GAME_VERDICT = {
    "large": "the drill hits <b>one of the three large H-rich clasts</b>: the grain the Mars team needs for its ion "
             "probe.",
    "small": "the drill hits <b>a small H-rich clast</b>: there is water, but there was a larger one to find.",
    None: "<b>no H-rich clast</b> there: the grain would be dry rock. Look for the brightest spots again, and their "
          "ratio to the matrix (hydrogen gives 3 to 4).",
}


# The game redone (her request of 2026-12-11: "dans l'esprit de tout ce qu'on a fait pour les modules"): the student
# plans the night on a planner that shows what each setting gives (odin_night.js), runs it and watches the projections
# come, hunts in the slices with cards of its own (explorer, cards="game"), then chooses the target on the drilling
# table (odin_drill.js): the cards on the face of the piece, the five slices, the neighbors, the drill.
GAME_T_OPEN = 1200.0                # s: the open beam of the night, fixed by Maja (in the budget)
GAME_L_MM = 6.0                     # mm: rock to scintillator, fixed (the piece must turn: radius 4.1 mm + 1 mm)
GAME_ANGLES = (10, 15, 20, 30, 45, 60, 90)
GAME_EXPOSURES = (30, 60, 120, 180, 300, 450, 600, 900)
# s to compute one image, for the estimate shown: an angle never computed before needs its map of the thickness of
# every grain (6 s), computed ahead by 4 processes (VirtualOdin.tomography): measured 2026-12-18 on piece B, 45 new
# angles at 512 px: 1.5 to 2.5 s per image, 95 s in all (0.8 s per image when the maps are already on disk); and
# the first images of a piece (its scene, the dark, the open beam, the start of the processes: about 65 s)
WALL_S = {128: 1.6, 256: 1.8, 512: 2.1}
WALL_SETUP_S = 65.0
GAME_FIELD_MM = 14.08
# the noise of the slices, measured on the twin (2026-12-11, work/sttest/noise_run3.py: tomographies of piece B with
# l = 6 mm and an open beam of 20 min; the scatter of the matrix, median absolute deviation, in three slices, and of
# Measure Σ on 40 balls of plain matrix). For n·t s of projections and the 30 mm pinhole:
#   one voxel:     σ² = (a·(px/128)²)² / (n·t) + s²     (a = 1.6, s: the texture of the matrix itself)
#   Measure Σ:     σ_ball² = b² / (n·t) + f²            (b, f measured for each camera: neighbor voxels share the blur,
#                                                        so the ball averages fewer than its voxels)
# both with the noise part × √(flux of the 30 mm pinhole / flux of the pinhole). Checked: 128 px 30 × 60 s 0.051 (rule
# 0.051), 30 × 300 s 0.038 (0.038); 256 px 30 × 120 s 0.119 (0.120), 30 × 400 s 0.081 (0.081); 512 px 30 × 300 s
# 0.257 (0.272), 40 mm 20 × 300 s 0.286 (0.299)
GAME_NOISE = {128: dict(s=0.034, b=0.89, f=0.020), 256: dict(s=0.058, b=4.9, f=0.030),
              512: dict(s=0.060, b=7.3, f=0.030)}
GAME_NOISE_A = 1.6
# the ratio Measure Σ reads on the three large H-rich regions of piece B (same runs, best of 27 points around their
# centers): 128 px 1.1-1.2, 256 px 2.1-2.6, 512 px 2.3-3.2. The planner takes an H-rich region of GAME_D_H across
# (the model: 54 to 84 µm on their thin side) with the rule of module 4, keep = 1 - 2^-(d/b)²: 1.2, 2.0, 3.4
GAME_D_H = 0.075         # mm: the thin side of an H-rich region (see above)
GAME_D_DRY = 0.25        # mm: a clast without hydrogen (the H-Fe-ox clasts, 0.12 to 0.38 mm)
GAME_K_GHOST = 3.5       # the brightest of the independent balls of a slice: about 3.5 σ above the matrix
GAME_DY_MM = 0.03        # the five slices: Σ at the card and 1 and 2 steps of this (or of a voxel) above and below.
# Checked on a night of 20 × 60 s (2026-12-11, work/sttest/three.py): the three large H-rich regions stay above
# 1.4 one step up and down; a speck of noise (no mineral there) fell from 1.7 to 1.05 one step down
_AFTER_NIGHT = []        # what shows itself once the night is run (the hunt, in the next cell)
_ON_RESET = []           # what hides itself when the night is discarded (Start again)
_ON_TARGET = []          # what answers when a target is sent or discarded (the end of the game, game_epilogue)


class _Aborted(Exception):
    """The student aborted the night (her request of 2026-12-15)."""


def mod_refs(M):
    """The modules of experiment.yml as this page numbers them, for the texts of the benches (her remark of 2026-12-15:
    'the ruler of module 1' in a page that starts at 'Is it water?'): {N: [its number in the page or "", its title]}."""
    try:
        ids = [m["id"] for m in M.exp["modules"]]
        parent = getattr(M, "parent", None)
        chosen = list(getattr(parent, "chosen", None) or [M.mod["id"]])         # as module_page.Module.renumber
        return {str(i + 1): [str(chosen.index(m) + 1) if m in chosen else "", M.exp["modules"][i]["title"]]
                for i, m in enumerate(ids)}
    except Exception:                                    # noqa: BLE001
        return {}


def night_ctx(M):
    """What the planner needs (odin_night.js): the cameras, the pinholes and their flux, the noise rule, Σ of the
    matrix, of an H-rich region and of a dry clast, the budget."""
    t = M.truth
    cams = {px: dict(pix=GAME_FIELD_MM / px, scint=CAMERAS[px][0], label=CAMERAS[px][1]) for px in (128, 256, 512)}
    pins = [dict(D=d, flux=float(t["rate_pinhole_per_mw"][f"{d:.2f}"])) for d in PINHOLES]
    return dict(budget=GAME_BUDGET_S, t_open=GAME_T_OPEN, l_mm=GAME_L_MM, L_mm=L_PINHOLE_MM, field_mm=GAME_FIELD_MM,
                cams=cams, pinholes=pins, angles=list(GAME_ANGLES), exposures=list(GAME_EXPOSURES),
                A=GAME_NOISE_A, noise={k: dict(v) for k, v in GAME_NOISE.items()},
                flux_ref=float(t["rate_pinhole_per_mw"]["0.03"]),
                sm=float(t["sigma_matrix"]), sh=float(t["sigma_h1"]), sdry=float(t["sigma_clast"]),
                d_h=GAME_D_H, d_dry=GAME_D_DRY, r_ball=0.06, k_ghost=GAME_K_GHOST, width_mm=8.0,
                wall={k: v for k, v in WALL_S.items()}, wall0=WALL_SETUP_S, mods=mod_refs(M))


def night_numbers(M, px, D, n, t):
    """The numbers of a plan, as the planner shows them (the same rules as odin_night.js numbers())."""
    c = night_ctx(M)
    cam = c["cams"][px]
    flux = {p["D"]: p["flux"] for p in c["pinholes"]}[D]
    geo = c["l_mm"] * D * 1000 / c["L_mm"]
    b = float(np.sqrt(geo ** 2 + cam["scint"] ** 2 + (2 * cam["pix"]) ** 2))
    keep = lambda d: 1 - 2 ** (-(d / b) ** 2)
    r_h = 1 + (c["sh"] / c["sm"] - 1) * keep(c["d_h"])
    r_dry = 1 + (c["sdry"] / c["sm"] - 1) * keep(c["d_dry"])
    g = c["noise"][px]
    w = c["flux_ref"] / flux / (n * t)
    s_vox = np.sqrt((c["A"] * (px / 128) ** 2) ** 2 * w + g["s"] ** 2)
    s_meas = np.sqrt(g["b"] ** 2 * w + g["f"] ** 2)
    beam = game_beam(n, t, c["t_open"])
    return dict(blur=b, r_h=r_h, r_dry=r_dry, s_vox=float(s_vox), s_meas=float(s_meas),
                r_ghost=1 + c["k_ghost"] * s_meas / c["sm"], beam=beam, left=c["budget"] - beam)


def night_planner(M):
    """Part 1 of the game: plan the night on the planner, run it, watch the projections. Abort stops a night that
    runs (nothing kept); Start again discards a night done (its files, slices, cards and target): the last night counts
    (her request of 2026-12-15)."""
    import threading
    import odin_console
    from IPython.display import display
    piece = game_piece(M)
    st = dict(M._state().get("game") or {})
    plan = st.get("plan") or dict(px=512, D=0.03, n=30, t=600)
    wd = odin_console.NightPlanner(ctx=night_ctx(M), plan=plan, locked=bool(st.get("files")),
                                   phase="done" if st.get("files") else "plan")
    if st.get("files"):
        wd.status = (f"Your night is run ({_fmt_t(st['beam'])} of beam): search the slices below for bright spots.")
    stop = dict(abort=False)

    def keep_plan(_=None):
        if not wd.locked:
            M._save_state(game=dict(M._state().get("game") or {}, plan=dict(wd.plan)))

    def run():
        from odin_virtual import VirtualOdin
        p = dict(wd.plan)
        px, D, nn, tt = int(p["px"]), float(p["D"]), int(p["n"]), float(p["t"])
        beam = game_beam(nn, tt, GAME_T_OPEN)
        try:
            gf = game_folder(M)
            os.makedirs(gf, exist_ok=True)
            odin = VirtualOdin(session=os.environ.get("ODIN_SESSION", "student"))
            odin.use_folder(gf)
            odin.power_mw = M.instrument.power_mw
            wd.status = "Maja mounts the second piece; the dark, then the open beam..."
            wd.progress = dict(k=0, n=nn)

            def check():
                if stop["abort"]:
                    raise _Aborted()

            def show_last(caption, k=0):
                img = odin.last_image.astype(float)
                step = max(1, img.shape[0] // 128)
                img = img[::step, ::step]
                lo, hi = np.percentile(img, [1, 99])
                wd.progress = dict(k=k, n=nn, caption=caption,
                                   png=base64.b64encode(_png(img, "gray", lo, max(hi, lo + 1e-9))).decode())
            odin.move(sample=piece, choppers=CHOPPERS, pinhole=D, diffuser="in", shutter="closed", stage_x=0.0,
                      stage_rot=0.0, detector_distance=GAME_L_MM / 1000)
            Dk = odin.camera(tt, title="game dark", pixels=px)
            # the dark and the open beam shown as they come, as the projections (her remark of 2026-12-17)
            show_last("The dark: the shutter closed, the camera's own signal")
            check()
            odin.move(shutter="open", stage_x=0.5)
            wd.status = "The open beam: the piece moved out of the beam..."
            O = odin.camera(GAME_T_OPEN, title="game open beam", pixels=px)
            show_last("The open beam: the piece out, the beam alone")
            check()
            odin.move(stage_x=0.0)
            angles = [k * 180.0 / nn for k in range(nn)]

            def prog(k, nmax, f):
                check()
                img = odin.last_image.astype(float)
                step = max(1, img.shape[0] // 128)
                img = img[::step, ::step]
                lo, hi = np.percentile(img, [1, 99])
                wd.progress = dict(k=k, n=nmax, caption=f"Projection {k} of {nmax}, at {angles[k - 1]:.0f}°",
                                   png=base64.b64encode(_png(img, "gray", lo, hi)).decode())
                wd.status = f"Projection {k} of {nmax}."

            files = odin.tomography(angles, tt, title="game tomography", pixels=px, progress=prog)
            odin.move(stage_rot=0.0)
            M._save_state(game=dict(plan=dict(px=px, D=D, n=nn, t=tt), beam=beam,
                                    files=[os.path.basename(f) for f in files], open=os.path.basename(O),
                                    dark=os.path.basename(Dk)))
            wd.status = "<b>Done.</b> Your slices are below: search them for bright spots."
            wd.phase = "done"
            for f in list(_AFTER_NIGHT):
                f()
        except _Aborted:
            wd.progress = {}
            wd.status = "Night aborted: nothing of it is kept. Change your plan and run it again."
            wd.phase, wd.locked = "plan", False
        except Exception as e:                           # noqa: BLE001
            wd.status = f"Not possible: {e}"
            wd.phase, wd.locked = "plan", False

    def reset():
        g = dict(M._state().get("game") or {})
        M._save_state(game=dict(plan=g.get("plan") or dict(wd.plan)), game_cards=[])
        for f in list(_ON_RESET):
            f()
        wd.progress = {}
        wd.status = "Your night is discarded, with its slices and your cards. Plan a new one and run it."
        for f in list(_ON_TARGET):
            f()
        wd.phase, wd.locked = "plan", False

    def on_req(change):
        kind = (change["new"] or {}).get("kind")
        if kind == "run" and not wd.locked:
            stop["abort"] = False
            wd.locked, wd.phase = True, "running"
            threading.Thread(target=run, daemon=True).start()
        elif kind == "abort" and wd.phase == "running":
            stop["abort"] = True
            wd.status = "Aborting after the image being computed..."
        elif kind == "reset" and wd.phase == "done":
            reset()

    wd.observe(keep_plan, "plan")
    wd.observe(on_req, "request")
    display(wd)


def game_epilogue(M):
    """The end of the game and of the mission (her request of 2026-12-15: a conclusion like the other modules, and an
    answer of the Mars team and of Maja saying the mission is done): what the Mars team answers to the target sent
    (a large H-rich clast, a small one, or dry rock), then Maja's last word. Before a target is sent, a note; it
    answers as soon as one is (_ON_TARGET)."""
    import ipywidgets as w
    from IPython.display import display
    box = w.HTML()

    def draw():
        g = M._state().get("game") or {}
        if not g.get("target"):
            box.value = ("<div class='tw-note'>Send your target from the drilling table: the Mars team answers here."
                         "</div>")
            return
        x, y, z = g["target"]
        hit, score = g.get("hit"), int(g.get("score", 0))
        left = max(0.0, GAME_BUDGET_S - float(g.get("beam", GAME_BUDGET_S)))
        where = f"x = {x:.2f}, y = {y:.2f}, z = {z:.2f} mm"
        if hit == "large":
            mars = (f"We drilled at {where}, and the core holds <b>a grain of one of the large H-rich clasts</b>: bright "
                    "under our microscope too, exactly where you said. It goes into the ion probe the day after "
                    "tomorrow: the ratio of deuterium to hydrogen of its water will tell whether it came from the "
                    "interior of Mars or was exchanged with its atmosphere, which is rich in deuterium. You found it "
                    f"in one night, with {left / 60:.0f} min of beam to spare, and without cutting the stone. "
                    "Thank you: your images and your number go into our paper.")
            maja = ("Mission accomplished. When this stone arrived, it was a black box; now the Mars team knows where its "
                    "water is, how much there is, how sure we are of it, and where to drill. You did it the way we "
                    "work at ODIN: build the setup for the question, test it on what you know, measure, doubt your "
                    "own number until it holds, and spend the beam where it matters. "
                    f"<b>Your score: {score} points.</b> Come back for a beam time of your own whenever you like.")
        elif hit == "small":
            mars = (f"We looked at {where} before drilling: <b>a small H-rich clast</b> there. There is water, so your "
                    "test was right, but the grain is thin for the ion probe: its deuterium would come with a large "
                    "error bar. We would rather drill one of the large clasts: if you see a better card, send it "
                    "before tomorrow; if not, we drill this one.")
            maja = ("Close: you found hydrogen, which was the hard part. The large clasts come in a cluster: look "
                    "again around your bluest cards (the yellow circle of the drilling table), and check each one in "
                    f"its five slices. <b>Your score now: {score} points.</b> Only the last target counts.")
        else:
            mars = (f"We looked at {where} before drilling: <b>dry rock</b> there, no water. We cannot waste our one "
                    "core. Can you send us another position before tomorrow?")
            maja = ("It happens: a spot can be bright without hydrogen, or bright by noise. Before sending, ask the "
                    "two questions of the drilling table: does it reach 3 times the matrix, and is it still bright one "
                    "slice up and one slice down? <b>Your score now: 0 points.</b> Choose another card and send "
                    "again: the last target counts.")
        box.value = maja_html(mars, "The Mars team") + maja_html(maja, "Maja")

    _ON_TARGET[:] = [draw]
    draw()
    display(box)


def game_reconstruction(M):
    """The reconstruction of the night (None before it is run)."""
    import odin_radiography as tomo
    st = M._state().get("game") or {}
    if not st.get("files"):
        return None
    gf = game_folder(M)
    return tomo.Reconstruction([os.path.join(gf, f) for f in st["files"]], os.path.join(gf, st["open"]),
                               os.path.join(gf, st["dark"]))


def game_score(M, x, y, z):
    """What a target scores: (hit, score, bonus, left)."""
    st = M._state().get("game") or {}
    hit = game_hit(game_piece(M), x, y, z)
    left = max(0.0, GAME_BUDGET_S - float(st.get("beam", GAME_BUDGET_S)))
    bonus = int(left // 120) if hit else 0
    return hit, GAME_POINTS.get(hit, 0) + bonus, bonus, left


def game_hunt(M):
    """Parts 2 and 3 of the game: the slices of the night with cards of the game, and the drilling table under them.
    Before the night is run, a note; it shows itself when the night ends (_AFTER_NIGHT)."""
    import ipywidgets as w
    import odin_console
    from IPython.display import display
    from page_output import into
    out = w.Output()
    note = w.HTML("<div class='tw-note'>Your slices appear here once your night is run (part 1).</div>")
    display(w.VBox([note, out]))

    def show():
        rec = game_reconstruction(M)
        if rec is None:
            return
        note.value = ""
        tb = odin_console.DrillTable(ctx=dict(w_mm=8.0, h_mm=12.0, dy_mm=GAME_DY_MM, mods=mod_refs(M)),
                                     cards=list(M._state().get("game_cards") or []))
        last = (M._state().get("game") or {}).get("result")
        if last:
            tb.result = dict(last, fresh=False)

        def refresh():
            tb.cards = list(M._state().get("game_cards") or [])
            if tb.sel is not None and tb.sel >= len(tb.cards):
                tb.sel = None

        def on_req(change):
            a = change["new"] or {}
            cs = list(M._state().get("game_cards") or [])
            i = int(a.get("i", -1))
            if not 0 <= i < len(cs):
                return
            k = cs[i]
            if a.get("kind") == "check":
                dy = max(GAME_DY_MM, float(rec.pixel))
                r0 = max(0.06, float(rec.pixel))
                k["check"] = [round(float(rec.value(k["x"], k["y"] + j * dy, k["z"], r0)), 4) for j in (-2, -1, 0, 1, 2)]
                k["check_dy"] = round(dy, 4)
                # the five slices themselves, around the card (her request of 2026-12-17: the student walks through
                # them), one color scale for the five
                half = 0.25
                sx = np.where(np.abs(rec.mm - k["x"]) <= half)[0]
                sz = np.where(np.abs(rec.mm - k["z"]) <= half)[0]
                Xc, Zc = np.meshgrid(rec.mm[sx], rec.mm[sz])
                crops = [rec._bp([rec._row(k["y"] + j * dy)], Xc.ravel(), Zc.ravel()).reshape(len(sz), len(sx))
                         for j in (-2, -1, 0, 1, 2)]
                vm = float(np.ceil(2 * max(2.0, max(float(np.percentile(cr, 99.5)) for cr in crops))) / 2)
                k["check_png"] = [base64.b64encode(_png(cr, "magma", 0, vm)).decode() for cr in crops]
                k["check_half"], k["check_vmax"] = half, vm
                cs[i] = k
                M._save_state(game_cards=cs)
                refresh()
            elif a.get("kind") == "send":
                hit, score, bonus, left = game_score(M, k["x"], k["y"], k["z"])
                item = M.q._new("number", "The game: the target sent to the Mars team (score)")
                M.q._record(item, f"x={k['x']:.2f} y={k['y']:.2f} z={k['z']:.2f}: {hit or 'miss'}, {score} points",
                            bool(hit))
                html = (f"<b>Card {i + 1}</b>, at x = {k['x']:.2f}, y = {k['y']:.2f}, z = {k['z']:.2f} mm: "
                        f"{GAME_VERDICT[hit]} <b>Score: {score} points</b>"
                        + (f" ({GAME_POINTS[hit]} for the target, {bonus} for the {left / 60:.0f} min of beam left)."
                           if hit else ".")
                        + " You may choose another card and send again: the last target counts.")
                res = dict(x=k["x"], y=k["y"], z=k["z"], hit=hit, score=score, html=html)
                M._save_state(game=dict(M._state().get("game") or {}, target=[k["x"], k["y"], k["z"]], hit=hit,
                                        score=score, result=res))
                tb.result = dict(res, fresh=True)
                for f in list(_ON_TARGET):
                    f()

        tb.observe(on_req, "request")
        with into(out):
            explorer(M, measure=True, start=dict(x=0.0, y=0.0, z=0.0), rec=rec, keep=False, cards="game",
                     on_cards=refresh)
            display(tb)

    def hide():
        out.outputs = ()
        note.value = "<div class='tw-note'>Your slices appear here once your night is run (part 1).</div>"

    _AFTER_NIGHT[:] = [show]
    _ON_RESET[:] = [hide]
    show()


# --------------------------------------------------------------------------- module 1: build your camera (2026-12-08)
# The student chooses the setup (pinhole, distance to the scintillator, camera, exposures), sees at once what it gives
# (gauges: blur, pixel, noise over a grain, beam time), takes test shots computed by the twin, then records the three
# images and makes the transmission from the files the student chooses. Her decisions of 2026-12-08: free setting from
# the start, help only when the student goes wrong; stars for the beam time.
# The target, measured on the twin (2026-12-08): a single H-rich clast changes T by less than 1 % in a radiograph (it
# is 2 mm of rock deep), but the clusters of small dark grains are seen with a sharp setup: about 3 % darker than the
# rock (1.6 % with the former standard setup, whose blur washes them out).
PINHOLES = (0.01, 0.02, 0.03, 0.04)          # m: the pinholes of ODIN (odin_virtual: device "pinhole")
L_PINHOLE_MM = 10500.0                       # mm: pinhole to sample (position 1)
FIELD_MM = 14.1                              # mm: the field of the camera (zoom lens)
CAMERAS = {128: (0.100, "128 × 128 pixels of 110 µm, thick bright scintillator"),
           256: (0.020, "256 × 256 pixels of 55 µm, thin scintillator"),
           512: (0.020, "512 × 512 pixels of 27.5 µm, thin scintillator")}     # pixels: (blur of the scintillator, mm)
DISTANCES_MM = (4, 6, 10, 20, 30, 50, 70, 100)
EXPOSURES_S = (10, 20, 30, 60, 90, 120, 180, 300, 600, 900, 1200, 1800, 2400, 3600)
GRAIN_MM = 0.15        # the grains to see: the dark grains of the clusters (the smallest clasts of Naver et al.: 0.1 mm)
GRAIN_C = 0.03         # their contrast in a radiograph: about 3 % darker than the rock (measured on the twin)
ROSE = 5               # Rose criterion: an object is seen when its contrast is at least 5 times the noise
# Maja's limits for the camera (her remark of 2026-12-09: the former ones, half a grain of blur, two pixels across a
# grain and the Rose criterion, gave an image where the grains hardly show): a third of a grain of blur, three pixels
# across a grain, and a noise 15 times smaller than the contrast, so that how much darker each grain is can be
# measured, not only guessed
BLUR_MAX_MM = 0.05
PIX_MAX_MM = 0.05
NOISE_MAX = 0.002
ZOOM = (-1.7, 0.9, 1.8, 4.0)                 # mm (x0, x1, y0, y1): the cluster of the largest H-rich clasts
CALM = (1.0, 2.0, -1.5, -0.5)                # mm: a region of plain matrix, for the noise
ZOOM_SMOOTH_MM = 0.035                       # mm: the averaging of the zoom (a Gaussian; about 70 µm across)


def turn_radius_mm(M):
    """The radius of the circle the piece sweeps when it turns (half the diagonal of its width and thickness)."""
    w, _h, th = M.spec["scene"]["bodies"][0]["shape"]["size"]
    return float(np.hypot(w / 2, th / 2))


def _ctx(M):
    """What the rules of the gauges need, read once: the rates of the pinholes at the power now, T of the rock, the
    room the piece needs to turn."""
    pw = M.instrument.power_mw
    return dict(rate={d: M.truth["rate_pinhole_per_mw"][f"{d:.2f}"] * pw for d in PINHOLES},
                T=M.truth["t_matrix"], radius=turn_radius_mm(M))


def plan(ctx, D, l_mm, px, t, t_open):
    """What a setup gives, from the rules the gauges show (no image): the blur, the pixel, the noise of the
    transmission in one pixel and over a grain of GRAIN_MM, the beam time, and whether the grains can be seen."""
    rate = ctx["rate"][D] * (128 / px) ** 2           # neutrons per pixel and second, open beam
    geo = l_mm * D * 1000 / L_PINHOLE_MM
    scint = CAMERAS[px][0]
    blur = float(np.hypot(geo, scint))
    pix = FIELD_MM / px
    # the dark of the camera (taken with the same exposure, subtracted) adds its noise twice: in the image and in the
    # dark subtracted; its offset is not noise, only the read noise and the dark current (odin_camera, 2026-12-14)
    import odin_camera
    nS, nO = rate * ctx["T"] * t, rate * t_open
    vS, vO = (2 * float(odin_camera.dark_variance(px, tt)) for tt in (t, t_open))
    noise_px = float(np.sqrt((nS + vS) / nS ** 2 + (nO + vO) / nO ** 2))
    n_grain = max(1.0, np.pi / 4 * (GRAIN_MM / pix) ** 2)
    noise_grain = noise_px / np.sqrt(n_grain)
    ok = dict(blur=blur <= BLUR_MAX_MM + 1e-9, pixel=pix <= PIX_MAX_MM + 1e-9, noise=noise_grain <= NOISE_MAX,
              room=l_mm >= ctx["radius"] + 1.0)
    return dict(D=D, l_mm=l_mm, px=px, t=t, t_open=t_open, rate=rate, n_sample=rate * ctx["T"] * t,
                n_open=rate * t_open, T_rock=ctx["T"], geo=geo, scint=scint, blur=blur, pix=pix, noise_px=noise_px, n_grain=n_grain,
                noise_grain=noise_grain, beam_s=2 * t + t_open, ok=ok, room=l_mm - ctx["radius"],
                radius=ctx["radius"], seen=all(ok.values()))


def _fmt_t(s):
    if s < 120:
        return f"{s:.0f} s"
    m, r = divmod(int(round(s)), 60)
    return f"{m} min {r} s" if r else f"{m} min"


LAB_CSS = """<style>
.cl-g {display:flex; flex-wrap:wrap; gap:8px; margin:6px 0}
.cl-c {border:1px solid #D5D9D1; border-radius:10px; padding:6px 10px; min-width:150px; background:#fff}
.cl-c .k {font-size:13.5px; color:#566057} .cl-c .v {font-size:19px; font-weight:700}
.cl-c .r {font-size:13px; color:#566057}
.cl-ok {border-left:5px solid #2FB862} .cl-no {border-left:5px solid #C0392B} .cl-na {border-left:5px solid #BFC5BC}
.cl-blink {animation: clb 1s ease-in-out 3}
@keyframes clb {50% {background:#FDE2DE}}
.cl-tip {cursor:help; color:#1B5E9A}
.cl-say {background:#F4F5F1; border-left:5px solid #2FB862; border-radius:10px; padding:8px 12px; margin:6px 0;
  line-height:1.5}
.cl-maja {background:#FFF4D6; border-left:5px solid #F2C230; border-radius:10px; padding:8px 12px; margin:6px 0;
  line-height:1.5}
.cl-stars {font-size:22px; color:#F2B01E; letter-spacing:2px}
</style>"""


_HOVER_CSS = """<style>
/* her remark of 2026-12-15: the bubble opened inside the output of its cell, cut to a short window that scrolled, and a
   click made the text jump (the focus). Now a tooltip on hover only, over the page: the cell and its output let it out
   (overflow visible), and the cell under the pointer comes above the next ones. */
.jp-Cell:has(.tw-hvp), .jp-Cell:has(.tw-hvp) .jp-Cell-outputWrapper, .jp-Cell:has(.tw-hvp) .jp-OutputArea,
.jp-Cell:has(.tw-hvp) .jp-OutputArea-child, .jp-Cell:has(.tw-hvp) .jp-OutputArea-output {overflow: visible !important}
.jp-Cell:has(.tw-hv:hover) {position: relative; z-index: 50}
.tw-hvp {position: relative}
.tw-hv {border-bottom: 2px dotted #2E7BC4; color: #1B5E9A; cursor: help; font-weight: 600}
.tw-hv .tw-hvb {visibility: hidden; opacity: 0; transition: opacity .12s; position: absolute; z-index: 1000; left: 0;
  top: calc(100% + 6px); width: min(720px, 100%); box-sizing: border-box; background: #fff; color: #1B1F24;
  font-weight: 400; border: 1px solid #C9D3DD; border-radius: 12px; padding: 14px 16px; box-shadow: 0 10px 30px rgba(0,0,0,.25);
  line-height: 1.55; font-size: 14px; pointer-events: none}
.tw-hv .tw-hvb img {display: block; width: 100%; margin-top: 10px; border-radius: 6px}
.tw-hv:hover .tw-hvb {visibility: visible; opacity: 1}
html[data-theme="dark"] .tw-hv {color: #7CB8F0; border-color: #7CB8F0}
html[data-theme="dark"] .tw-hv .tw-hvb {background: #1A212B; color: #E3E8EF; border-color: #3A4656}
</style>"""


def hover(term, text, figure=None):
    """A term with an info bubble that opens on hover (a tooltip over the page), with a figure of twin/figures (her request of 2026-12-14: the
    "velocity selector" explained and shown when the pointer rests on it). Returns HTML; put it in an element of class
    tw-hvp, under which the bubble opens."""
    img = ""
    if figure:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "figures", figure)
        with open(path, "rb") as f:
            img = "<img src='data:image/png;base64," + base64.b64encode(f.read()).decode() + "'>"
    return f"<span class='tw-hv'>{term}<span class='tw-hvb'>{text}{img}</span></span>"


def color_intro(M=None):
    """Module 4, part 3: how ODIN knows the color of a neutron, with the bubble on the velocity selector."""
    from IPython.display import HTML, display
    sel = hover("velocity selector",
                "<b>A velocity selector</b> is a drum of tilted blades, coated with a neutron absorber, turning fast in "
                "the beam (thousands of turns per minute). While the drum turns, only the neutrons of <b>one speed</b>, "
                "so of one wavelength, run along the channels between the blades and come out; slower or faster ones "
                "hit a blade and are absorbed (left, the drum opened flat). Changing its speed of rotation changes the "
                "wavelength kept. At ICON it lets through a band about 15 % wide around the wavelength chosen: at "
                "4 Å, about <b>5 % of the cold neutrons</b> (right). ODIN keeps them all and sorts them afterwards by "
                "their time of flight.", "meteorite_selector.png")
    display(HTML(_HOVER_CSS + "<div class='tw-hvp' style='line-height:1.6;font-size:15px'>ODIN can tell them apart: it knows the "
                 "<b>wavelength</b> of every neutron (its \"color\"), from its time of flight since the pulse of the "
                 f"source; a reactor instrument like ICON can only do it by throwing most of its neutrons away (with a "
                 f"{sel}). <b>How does the color unmask the salt?</b> Find out in three steps, one after the other.</div>"))


def tip(text):
    """An info bubble: the text shows when the pointer rests on the ⓘ."""
    import html as _h
    return f"<span class='cl-tip' title='{_h.escape(text, quote=True)}'>ⓘ</span>"


def _card(key, value, rule, ok, tip_text="", blink=False):
    cls = "cl-na" if ok is None else ("cl-ok" if ok else "cl-no")
    return (f"<div class='cl-c {cls}{' cl-blink' if blink else ''}'><div class='k'>{key} "
            f"{tip(tip_text) if tip_text else ''}</div><div class='v'>{value}</div><div class='r'>{rule}</div></div>")


def _thousands(x):
    return f"{x:,.0f}".replace(",", " ")


def _setup_title(p):
    return f"{p['px']} px, pinhole {1000 * p['D']:.0f} mm, l {p['l_mm']:g} mm"


def _region(T, box):
    import odin_radiography as tomo
    n = T.shape[0]
    e = tomo.extent()
    xs = np.linspace(e[0], e[1], n + 1)
    xs = 0.5 * (xs[1:] + xs[:-1])
    ix = (xs >= box[0]) & (xs <= box[1])
    iy = (xs >= box[2]) & (xs <= box[3])
    return T[np.ix_(iy, ix)]


def draw_t(T, title):
    """The transmission and a zoom on a cluster of grains (with a bar of the size of a grain)."""
    import matplotlib.pyplot as plt
    import odin_radiography as tomo
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw=dict(width_ratios=[1, 1.15]))
    im = a.imshow(T, origin="lower", extent=tomo.extent(), cmap="gray", vmin=0.8, vmax=1.0)
    a.add_patch(plt.Rectangle((ZOOM[0], ZOOM[2]), ZOOM[1] - ZOOM[0], ZOOM[3] - ZOOM[2], fill=False, ec="tab:orange",
                              lw=1.2))
    a.set(xlabel="x (mm)", ylabel="y (mm)", title=title)
    fig.colorbar(im, ax=a, label="transmission T", fraction=0.046)
    # the zoom averaged over about half a grain (a Gaussian of 35 µm), as the eye does from a little further away: one
    # pixel of a sharp setup holds a few % of noise, and the grains (3 % darker) appear once their pixels are averaged
    # together (the Rose criterion counts the noise over a whole grain); the same averaging for every setup
    from scipy.ndimage import gaussian_filter
    Tz = gaussian_filter(np.nan_to_num(T, nan=1.0), ZOOM_SMOOTH_MM / tomo.pixel_mm(T.shape[0]))
    im2 = b.imshow(Tz, origin="lower", extent=tomo.extent(), cmap="gray", vmin=0.84, vmax=0.94, interpolation="nearest")
    b.set(xlim=ZOOM[:2], ylim=ZOOM[2:], xlabel="x (mm)",
          title=f"Zoom (orange box), averaged over {2000 * ZOOM_SMOOTH_MM:.0f} µm")
    b.plot([ZOOM[0] + 0.15, ZOOM[0] + 0.15 + GRAIN_MM], [ZOOM[2] + 0.15] * 2, color="tab:cyan", lw=3)
    b.text(ZOOM[0] + 0.15, ZOOM[2] + 0.22, f"{1000 * GRAIN_MM:.0f} µm", color="tab:cyan", fontsize=9)
    fig.colorbar(im2, ax=b, label="T", fraction=0.046)
    plt.tight_layout()


def blur_drawing(M, formula=True):
    """Why does the pinhole blur? Two sliders (D, l) and the cone of a point of the rock lit from the whole pinhole.
    formula=False (module 1, her plan of 2026-12-08: the student finds the rule): no formula, the size of the spot
    only, and a table of the settings tried."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    st = _room_state(M)
    tried = []
    D = w.ToggleButtons(options=[(f"{1000 * d:.0f} mm", d) for d in PINHOLES], value=st.get("D", 0.03),
                        description="Pinhole D", style={"button_width": "70px"})
    l = w.SelectionSlider(options=[(f"{x:g} mm", x) for x in DISTANCES_MM], value=st.get("l_mm", 50),
                          description="Distance l", layout=w.Layout(width="460px"))
    view = live_view.FigureImage()
    txt = w.HTMLMath()

    def draw(_=None):
        d_mm, l_mm = D.value * 1000, l.value
        b = l_mm * d_mm / L_PINHOLE_MM
        with view:
            fig, ax = plt.subplots(figsize=(10, 3.0))
            xp, xs = 0.0, 7.0                                       # not to scale: pinhole, rock
            xd = xs + 0.4 + 2.6 * l_mm / 100                         # scintillator
            hp = 0.15 + d_mm / 40 * 0.75                             # half the pinhole, drawn
            ax.add_patch(plt.Rectangle((xp - 0.08, hp), 0.16, 1.6 - hp, color="#566057"))
            ax.add_patch(plt.Rectangle((xp - 0.08, -1.6), 0.16, 1.6 - hp, color="#566057"))
            ax.annotate("", (xp - 0.3, hp), (xp - 0.3, -hp), arrowprops=dict(arrowstyle="<->", color="#1B5E9A"))
            ax.text(xp - 0.45, 0, f"D = {d_mm:.0f} mm", color="#1B5E9A", ha="right", va="center", fontsize=11)
            ax.plot([xs, xs], [-1.3, 1.3], color="#8B5A2B", lw=7, alpha=0.45)
            ax.text(xs - 0.15, -1.45, "rock", ha="right", va="center", color="#8B5A2B")
            ax.plot([xd, xd], [-1.4, 1.4], color="#2FB862", lw=4)
            ax.text(xd, 1.55, "scintillator", ha="center", color="#1E8A4A")
            ys = 0.3
            for y0 in (hp, -hp):
                yd = ys + (ys - y0) * (xd - xs) / (xs - xp)
                ax.plot([xp, xs, xd], [y0, ys, yd], color="#F2B01E", lw=1.3)
            ax.plot(xs, ys, "o", color="#C0392B", ms=6, zorder=5)
            spread = 2 * hp * (xd - xs) / (xs - xp)
            ax.plot([xd + 0.12] * 2, [ys - spread / 2, ys + spread / 2], color="#C0392B", lw=4)
            ax.text(xd + 0.3, ys, f"spot: {1000 * b:.1f} µm", color="#C0392B", va="center", fontsize=11)
            ax.annotate("", (xs, -1.55), (xd, -1.55), arrowprops=dict(arrowstyle="<->"))
            ax.text((xs + xd) / 2, -1.7, f"l = {l_mm:g} mm", ha="center", va="top")
            ax.text(3.5, -1.7, "L = 10.5 m", ha="center", va="top")
            ax.text(11.6, -2.15, "(not to scale)", ha="right", va="bottom", fontsize=8, color="#566057")
            ax.set(xlim=(-2.2, 11.8), ylim=(-2.2, 1.85))
            ax.axis("off")
            plt.tight_layout()
        if not formula:
            if (d_mm, l_mm) not in [(a, b_) for a, b_, _ in tried]:
                tried.append((d_mm, l_mm, b))
            del tried[:-8]
            txt.value = ("Each point of the rock (red) is lit from the whole pinhole: on the scintillator it becomes a "
                         "spot. Change D and l, and watch the size of the spot. <table style='margin-top:6px;"
                         "border-collapse:collapse;font-size:13.5px'><tr><th style='padding:2px 12px'>D</th>"
                         "<th style='padding:2px 12px'>l</th><th style='padding:2px 12px'>spot</th></tr>"
                         + "".join(f"<tr><td style='padding:2px 12px'>{a:.0f} mm</td><td style='padding:2px 12px'>"
                                   f"{b_:g} mm</td><td style='padding:2px 12px'><b>{1000 * c:.1f} µm</b></td></tr>"
                                   for a, b_, c in tried) + "</table>")
            return
        txt.value = (f"Each point of the rock (red) is lit from the whole pinhole: on the scintillator it becomes a "
                     f"spot of size $l \\cdot D / L$ = {l_mm:g} mm × {d_mm:.0f} mm / 10 500 mm = <b>{1000 * b:.0f} µm"
                     "</b>. A smaller pinhole is sharper, but lets fewer neutrons through. A scintillator closer to the "
                     "rock is sharper for free, as long as the rock still has room to turn.")

    for c in (D, l):
        c.observe(live_view.throttled(draw), "value")
    draw()
    display(w.VBox([D, l, view, txt]))


def _row_label(r):
    return (f"{r['file']}: {r['title'][:50]} ({r['kind']}, {r['pixels']} px, pinhole {1000 * r.get('pinhole_m', 0):.0f} mm, "
            f"l {1000 * r.get('detector_distance_m', DET_DIST_M):g} mm, {r['t_s']:g} s)")


def own_images(M):
    """(sample, open beam, dark): the student's own images with which he found the transmission in module 1 (their
    files still in the proposal), or None."""
    f = (M._state().get("transmission") or {}).get("files") or {}
    if not (M._state().get("calc_found") and f.get("sample") and f.get("open beam")):
        return None
    paths = [os.path.join(M.folder, f[k]) if f.get(k) else None for k in ("sample", "open beam", "dark")]
    return tuple(paths) if all(p is None or os.path.isfile(p) for p in paths) else None


def chosen_images(M):
    """(sample, open beam, dark): the paths the student chose in the transmission lab (None: not chosen)."""
    c = dict((M._state().get("transmission") or {}).get("files") or {})
    if not (c.get("sample") and c.get("open beam")):  # not chosen yet: the last three images recorded
        c = {r["kind"]: r["file"] for r in rows(M)          # (rows: oldest first, so the last of each kind wins)
             if not r["title"].startswith("tomography") and r["kind"] in ("sample", "open beam", "dark")}
    path = lambda k: os.path.join(M.folder, os.path.basename(c[k])) if c.get(k) else None
    S, O, D = path("sample"), path("open beam"), path("dark")
    if not (S and O):
        raise ValueError("Record your three images first (Record your three images, above), then choose them in "
                         "Make the transmission.")
    return S, O, D


def blur_of_setup(M):
    """The geometric blur l·D/L (µm) of the setup of the camera lab (the question of module 1)."""
    c = _room_state(M)
    return c["l_mm"] * c["D"] * 1000 / L_PINHOLE_MM * 1000


# --------------------------------------------------------------------------- module 1: her plan of 2026-12-08
# Why neutrons (beams_guess), the criteria Maja gives and the student turns into numbers (page questions), the blur
# found from a drawing (blur_drawing, formula=False), the control room where the student sets everything and counts
# each image himself, watching it fill (control_room), the image calculator where he finds T = (S − D) / (O − D) by
# trying operations on his images (image_calculator), then the same transmission from the reduction, with a probe
# to measure the rock and its grains (reduction_view).

ELEMENTS = ("H", "O", "Si", "Fe")
Z_OF = {"H": 1, "O": 8, "Si": 14, "Fe": 26}          # atomic numbers, written beside the symbols
# removed from a beam by one atom (barn). Neutrons at 1.8 Å: scattering (bound atom) + absorption, V. F. Sears,
# Neutron News 3, 26 (1992). X-rays of 50 keV: mass attenuation coefficients of NIST XCOM (cm²/g) × A / N_A.
PER_ATOM = {"neutrons": (82.02 + 0.33, 4.23, 2.17 + 0.17, 11.62 + 2.56),
            "X-rays": (0.3355 * 1.008 / 0.6022, 0.2132 * 15.999 / 0.6022, 0.4385 * 28.086 / 0.6022,
                       1.958 * 55.845 / 0.6022)}
_AFTER_COUNT = []                       # what refreshes itself after each count of the control room (the calculator)


def beams_guess(M):
    """Why neutrons and not X-rays: for each beam, the student says which atom of the rock stops it the most, then
    sees the numbers (one atom of H, O, Si, Fe)."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    pick = {b: w.ToggleButtons(options=[(f"{e} (Z = {Z_OF[e]})", e) for e in ELEMENTS], value=None,
                               style={"button_width": "110px"}) for b in PER_ATOM}
    see = w.Button(description="Show the numbers", icon="eye", button_style="primary", layout=w.Layout(width="auto"))
    view = live_view.FigureImage()
    txt = w.HTML()

    def show(_=None):
        if None in [p.value for p in pick.values()]:
            txt.value = "<i>Make your two guesses first.</i>"
            return
        with view:
            fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.2), sharey=True)
            for ax, b, col in ((axs[0], "X-rays", "#1B5E9A"), (axs[1], "neutrons", "#2FB862")):
                v = PER_ATOM[b]
                top = ELEMENTS[int(np.argmax(v))]
                ax.bar([f"{e}\nZ = {Z_OF[e]}" for e in ELEMENTS], v,
                       color=["#C0392B" if e == top else col for e in ELEMENTS])
                ax.set_yscale("log")
                ax.set_title({"X-rays": "X-rays (50 keV)", "neutrons": "neutrons (1.8 Å)"}[b] +
                             f": your guess {pick[b].value}")
                for k, x in enumerate(v):
                    ax.text(k, x * 1.2, f"{x:.2g}" if x < 100 else f"{x:.0f}", ha="center", fontsize=9)
                for s in ("top", "right"):
                    ax.spines[s].set_visible(False)
            axs[0].set_ylabel("removed from the beam by one atom (barn)")
            axs[0].set_ylim(0.2, 800)
            plt.tight_layout()
        ok = {b: pick[b].value == ELEMENTS[int(np.argmax(PER_ATOM[b]))] for b in PER_ATOM}
        txt.value = (LAB_CSS + "<div class='cl-say'>"
                     + ("<b>Both right.</b> " if all(ok.values()) else "<b>Look at the red bars.</b> ")
                     + "X-rays are stopped by the <b>electrons</b>: iron, with 26 of them, stands out, and hydrogen, with "
                     "one, is almost invisible. Neutrons are stopped by the <b>nuclei</b>: one atom of hydrogen removes "
                     "six times more neutrons than one of iron, and twenty times more than one of oxygen. And unlike X-rays, "
                     "this does <b>not grow with the atomic number Z</b>: it jumps around from one element to the next "
                     "(silicon, Z = 14, stops fewer neutrons than oxygen, Z = 8), and even between isotopes of one "
                     "element (hydrogen 82 barn, its heavy isotope deuterium 7.6 barn), because it depends on the "
                     "forces inside each nucleus.</div>")

    see.on_click(show)
    display(w.VBox([w.HTML("<b>With X-rays, which atom of the rock stops the beam the most?</b>"), pick["X-rays"],
                    w.HTML("<b>With neutrons?</b>"), pick["neutrons"], w.HBox([see]), view, txt]))


CRIT_BANDS = dict(blur=(35, 65), pix=(35, 65), noise=(0.15, 0.30))   # what "Check" accepts around Maja's limits (µm, %)


def criteria_lab(M, title="Your limits"):
    """Maja's criteria found by the student: grains of GRAIN_MM, GRAIN_C darker than the rock, seen through a camera
    of the blur, pixel and noise (over a grain) the student sets; "Check" (her decision of 2026-12-09, in place of a
    multiple choice) says for each slider whether it is at the loosest value that still shows the grains clearly
    (CRIT_BANDS), too loose or stricter than needed; then Maja gives her limits, those of the gauges of the control
    room. Recorded as a question of the module."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    import quiz
    from IPython.display import display
    from scipy.ndimage import gaussian_filter
    step = 0.005                                                  # mm: the fine grid of the true rock
    size = 1.2                                                    # mm: the piece of rock shown
    n = int(round(size / step))
    x = (np.arange(n) + 0.5) * step
    X, Y = np.meshgrid(x, x)
    grains = [(0.30, 0.35), (0.62, 0.80), (0.90, 0.40), (0.35, 0.92), (0.78, 0.15)]
    truth_ = np.ones((n, n))
    for gx, gy in grains:
        truth_[np.hypot(X - gx, Y - gy) <= GRAIN_MM / 2] = 1 - GRAIN_C
    style = {"description_width": "190px"}
    lay = w.Layout(width="470px")
    blur = w.IntSlider(value=200, min=10, max=300, step=5, description="Blur (µm)", style=style, layout=lay)
    pix = w.IntSlider(value=200, min=10, max=300, step=5, description="Pixel (µm)", style=style, layout=lay)
    noise = w.FloatSlider(value=2.0, min=0.05, max=3.0, step=0.05, description="Noise over a grain (%)", style=style,
                          layout=lay, readout_format=".2f")
    view = live_view.FigureImage()
    hint = {k: w.HTML(layout=w.Layout(width="470px")) for k in ("blur", "pix", "noise")}
    d_um = 1000 * GRAIN_MM

    def hints(_=None):
        kept = 100 * (1 - 2 ** (-(d_um / blur.value) ** 2))
        ok_b = kept >= 97
        hint["blur"].value = (f"<span style='color:{'#2FB862' if ok_b else '#C0392B'}'>{'✔' if ok_b else '✘'}</span> "
                              f"the center of a grain keeps <b>{kept:.1f} %</b> of its darkness")
        p_max = d_um / (2 * np.sqrt(2))                              # 53 µm: one pixel always wholly inside
        fits = pix.value <= 1.25 * p_max
        word = "always" if pix.value <= p_max else ("nearly always" if fits else "not always")
        hint["pix"].value = (f"<span style='color:{'#2FB862' if fits else '#C0392B'}'>{'✔' if fits else '✘'}</span> "
                             f"{d_um / pix.value:.1f} pixels across a grain; one pixel wholly inside it: <b>{word}</b>")
        err = 100 * noise.value / (100 * GRAIN_C)
        col = "#2FB862" if 5 <= err <= 10 else ("#C0392B" if err > 10 else "#E08A00")
        hint["noise"].value = (f"<span style='color:{col}'>{'✔' if 5 <= err <= 10 else '✘' if err > 10 else '…'}"
                               f"</span> the 3 % of a grain measured to <b>±{err:.0f} %</b>"
                               + (" (more precise than needed: costly)" if err < 5 else ""))
    q = M.q
    item = q._new("numbers", "Maja's limits: the loosest blur, pixel and noise over a grain that still show the "
                             "grains clearly")
    quiz._css()
    head = w.HTMLMath(f'<div class="twq-q">Q{item["id"][1:]}. {title}</div>'
                      "Set each slider to the <b>loosest</b> value at which the grains are still <b>clear dark "
                      "spots</b>, clear enough to measure how much darker each one is. Looser, and we lose the "
                      "grains; stricter, and we pay for it in beam time. Then press <b>Check</b>.<br>"
                      "<b>What Maja needs</b>, in numbers: the <b>center of a grain keeps almost all its darkness</b> "
                      "(well above 95 %); <b>one pixel can always lie wholly inside a grain</b>, wherever the grain "
                      "falls; and the <b>3 % of a grain is measured to about ±5 to 10 %</b> (not better: the blur and "
                      "the pixels already leave an error of that size). The line beside each slider tells you where "
                      "you are.")
    check = w.Button(description="Check", button_style="primary", icon="check")
    reveal = w.Button(description="Show Maja's limits", icon="eye", layout=w.Layout(display="none"))
    fb = w.HTMLMath()
    rng = np.random.default_rng(3)
    lim = (f"<b>blur at most {1000 * BLUR_MAX_MM:.0f} µm</b>, <b>pixels at most {1000 * PIX_MAX_MM:.0f} µm</b>, and a "
           f"<b>noise over a grain at most {100 * NOISE_MAX:.1f} %</b>")
    # the physics of the limits (computed 2026-12-09, a grain of d = 0.15 mm): a pixel always lies wholly inside the
    # grain, wherever the grain falls on the grid, if p ≤ d/(2√2) = 53 µm; a Gaussian blur of full width b keeps at
    # the center of the grain 1 − 2^(−(d/b)²) of its contrast (99.8 % for b = d/3); both at 50 µm, the darkest pixel
    # of a grain keeps 93 to 97 % of the contrast (62 to 75 % at 75 µm and 75 µm); 0.2 % of noise over a grain: the
    # contrast of 3 % measured to ±7 % (one σ), as large as that bias
    explain = (f"Maja: my limits are {lim}. They are not a matter of taste. We do not only want to "
               "see the grains, we want to <b>measure how much darker</b> each one is, because Σ and the water will "
               "be computed from it. So the darkest pixel of a grain must hold the whole darkness of the grain:"
               "<ul><li><b>Pixel</b>: wherever a grain of 150 µm falls on the pixels, one pixel lies wholly inside it "
               "if the pixels are at most 150 / (2√2) ≈ 53 µm. Larger, and every pixel may straddle the edge and mix "
               "grain and rock.</li>"
               "<li><b>Blur</b>: a blur b spreads the darkness of the grain over the rock around; at its center the "
               "grain keeps 1 − 2^−(d/b)² of its contrast (d the size of the grain): 99.8 % for a blur of a third of the grain (50 µm), 94 % "
               "for half (75 µm).</li>"
               "<li>Both together at 50 µm, the darkest pixel keeps 93 to 97 % of the contrast. At 75 µm and 75 µm "
               "only 62 to 75 %: a grain 3 % darker would look 2 % darker, and everything computed from it later "
               "a third too low.</li>"
               "<li><b>Noise</b>: 0.2 % over a grain measures its 3 % to about ±7 %, the same size as what the blur "
               "and the pixels may still take: no use paying beam time for less noise than that. (To only "
               "<i>detect</i> a grain, five times less noise than its contrast is enough: 0.6 %, the Rose criterion.)"
               "</li></ul>These are the limits of the gauges in the control room.")

    def draw(_=None):
        b, p, s = blur.value / 1000, pix.value / 1000, noise.value / 100
        img = gaussian_filter(truth_, b / 2.355 / step)            # blur: its full width at half maximum
        k = max(1, int(round(p / step)))
        m = n // k
        img = img[:m * k, :m * k].reshape(m, k, m, k).mean(axis=(1, 3))
        n_grain = max(1.0, np.pi / 4 * (GRAIN_MM / p) ** 2)        # pixels on a grain
        img = img + np.random.default_rng(3).normal(0, s * np.sqrt(n_grain), img.shape)   # the noise of one pixel
        with view:
            fig, (a0, a1, a2) = plt.subplots(1, 3, figsize=(12.5, 4.0), gridspec_kw=dict(width_ratios=[1, 1, 1.25]))
            kw = dict(origin="lower", cmap="gray", vmin=1 - 1.6 * GRAIN_C, vmax=1 + 0.6 * GRAIN_C,
                      extent=(0, size, 0, size), interpolation="nearest")
            a0.imshow(truth_, **kw)
            a0.set_title(f"The rock: grains of {1000 * GRAIN_MM:.0f} µm, {100 * GRAIN_C:.0f} % darker")
            a1.imshow(img, **kw)
            a1.set_title(f"What your camera sees ({blur.value} µm, {pix.value} µm, {noise.value:.2f} %)", fontsize=10.5)
            row = int(np.argmin(np.abs((np.arange(m) + 0.5) * k * step - grains[0][1])))
            xs = (np.arange(m) + 0.5) * k * step
            # every axis titled, and the line of the profile drawn on both images (her remarks of 2026-12-18); on
            # the camera, the row of pixels that holds the line is the one read
            import matplotlib.patheffects as pe
            yl = grains[0][1]
            a1.axhspan(row * k * step, (row + 1) * k * step, color="#F2C200", alpha=0.22, lw=0)
            for a in (a0, a1):
                a.set_xlabel("x, across the beam (mm)")
                a.set_ylabel("y, up (mm)")
                a.axhline(yl, color="#F2C200", lw=1.8, ls="--")
                a.text(0.6, yl + 0.03, "line of the profile" if a is a0 else "the row of pixels on the line",
                       color="#F2C200", fontsize=8.5, ha="center", va="bottom", fontweight="bold",
                       path_effects=[pe.withStroke(linewidth=2.2, foreground="#333")])
            a2.plot(x, truth_[int(grains[0][1] / step)], color="#8A97A3", lw=1.5, label="the rock")
            a2.step(xs, img[row], where="mid", color="#C0392B", lw=1.5, label="your camera")
            a2.set(ylim=(1 - 3 * GRAIN_C, 1 + 2 * GRAIN_C), xlabel="x, across the beam (mm)",
                   ylabel="transmission\n(1 = the rock around)", title="Along the yellow dashed line")
            a2.legend(frameon=False, fontsize=9, loc="lower right")
            for sp in ("top", "right"):
                a2.spines[sp].set_visible(False)
            plt.tight_layout()

    LOOSE = dict(blur="too loose: the blur spreads the darkness of a grain into the rock, its center is no longer as "
                      "dark as the grain",
                 pix="too loose: a pixel may straddle the edge of a grain, mixing grain and rock",
                 noise="too loose: you see the grains, but how much darker they are is not measured to 10 %")
    STRICT = dict(blur="stricter than needed (a smaller pinhole lets fewer neutrons through; a shorter distance leaves the "
                       "rock less room to turn)",
                  pix="stricter than needed (smaller pixels collect fewer neutrons each)",
                  noise="stricter than needed: it would cost much more beam time")
    NAME = dict(blur="Blur", pix="Pixel", noise="Noise")

    def on_check(_):
        vals = dict(blur=blur.value, pix=pix.value, noise=noise.value)
        res = {k: ("ok" if lo <= vals[k] <= hi else ("loose" if vals[k] > hi else "strict"))
               for k, (lo, hi) in CRIT_BANDS.items()}
        right = all(r == "ok" for r in res.values())
        q._record(item, [blur.value, pix.value, noise.value], right)
        if right:
            fb.value = quiz._box("ok", "**Right**: close enough to Maja's. " + explain)
            reveal.layout.display = "none"
            return
        lines = "; ".join(f"{NAME[k]}: " + ("right" if r == "ok" else LOOSE[k] if r == "loose" else STRICT[k])
                          for k, r in res.items())
        fb.value = quiz._box("no", f"**Not yet.** {lines}.")
        reveal.layout.display = "" if quiz._can_reveal(item) or quiz.teacher_view() else "none"

    def on_reveal(_):
        if not quiz.teacher_view():
            q._revealed(item)
        blur.value, pix.value, noise.value = int(1000 * BLUR_MAX_MM), int(1000 * PIX_MAX_MM), 100 * NOISE_MAX
        fb.value = quiz._box("ans", explain)
        reveal.layout.display = "none"

    check.on_click(on_check)
    reveal.on_click(on_reveal)
    b0 = q.before.get(item["id"])
    if item["state"] == "right" and b0 and isinstance(b0.get("answer"), list) and len(b0["answer"]) == 3:
        blur.value, pix.value, noise.value = int(b0["answer"][0]), int(b0["answer"][1]), float(b0["answer"][2])
        fb.value = quiz._box("ok", "**Right** (answered earlier). " + explain)
    elif item["state"] == "revealed":
        on_reveal(None)
    elif quiz.teacher_view():
        reveal.description = "Show Maja's limits (teacher)"
        reveal.layout.display = ""
    elif b0 and b0["tries"] >= quiz.REVEAL_AFTER:
        reveal.layout.display = ""
    for c in (blur, pix, noise):
        c.observe(live_view.throttled(draw), "value")
        c.observe(hints, "value")
    draw()
    hints()
    rows = [w.HBox([c, hint[k]], layout=w.Layout(align_items="center"))
            for c, k in ((blur, "blur"), (pix, "pix"), (noise, "noise"))]
    display(w.VBox([head, *rows, view, w.HBox([check, reveal]), fb]).add_class("twq"))


def _room_state(M):
    st = dict(D=0.03, l_mm=50, px=128, t=60, shutter="open", place="in", rot=0)
    st.update(M._state().get("room") or {})
    return st


def own_rows(M):
    """The images the student counted in the control room (the titles it writes, in the panel or by the commands it
    gives for NICOS), never those Maja makes for a later module: what the calculator offers and the beam time used
    counts (her remark of 2026-12-09: "85 min used" for one image of 60 s, Maja's images counted)."""
    mine = lambda r: r["title"].startswith(("dark, ", "open beam, ", "meteorite, ")) and "Maja" not in r["title"]
    return [r for r in rows(M) if mine(r)]


def control_room(M, nicos=False, rotation=True):
    """The control room (odin_console: an animated beamline, the controls, dial gauges, the screen of the camera
    filling during the count; her request of 2026-12-09). The title of each file is set from the settings."""
    import odin_console
    from IPython.display import display
    ctx = _ctx(M)
    size = M.spec["scene"]["bodies"][0]["shape"]["size"]
    c = dict(rate={f"{d:.2f}": r for d, r in ctx["rate"].items()}, T=ctx["T"], radius_mm=ctx["radius"],
             rock_mm=[float(size[0]), float(size[2])], L_mm=L_PINHOLE_MM, field_mm=FIELD_MM,
             scint={str(px): v[0] for px, v in CAMERAS.items()}, grain_mm=GRAIN_MM, dark=__import__("odin_camera").ctx(), contrast=GRAIN_C, rose=ROSE,
             limits=dict(blur_mm=BLUR_MAX_MM, pix_mm=PIX_MAX_MM, noise=NOISE_MAX),
             pinholes=list(PINHOLES), distances=list(DISTANCES_MM), exposures=list(EXPOSURES_S),
             rotation=rotation)
    state = _room_state(M)
    if not rotation:                         # module 1: the rock stays at 0° (the turn comes with the tomography)
        state["rot"] = 0
    display(odin_console.console(
        M.instrument, M.sample, c, state=state, save=lambda st: M._save_state(room=st),
        after_count=[lambda: [f() for f in list(_AFTER_COUNT)]],
        rows=lambda: own_rows(M), nicos=nicos,
        home_distance=DET_DIST_M, choppers=CHOPPERS))


def _allowed(tok):
    return tok in ("+", "−", "×", "÷", "(", ")") or (len(tok) == 1 and tok.isalpha())


def _evaluate(tokens, values):
    """The value of the expression of the calculator (tokens: letters, + − × ÷ and brackets), the letters replaced by
    values (images or numbers). Raises ValueError for an expression that cannot be computed."""
    if not tokens:
        raise ValueError("the expression is empty")
    py = {"+": "+", "−": "-", "×": "*", "÷": "/", "(": "(", ")": ")"}
    src = " ".join(py.get(k, f"v_{k}") for k in tokens)
    try:
        with np.errstate(divide="ignore", invalid="ignore"):
            return eval(src, {"__builtins__": {}}, {f"v_{k}": v for k, v in values.items()})   # noqa: S307
    except ZeroDivisionError:
        return float("nan")
    except Exception as e:                           # noqa: BLE001
        raise ValueError("this expression is not complete (a sign or a bracket is missing)") from e


def formula_kind(tokens, kinds):
    """What the expression computes, with each image replaced by its model: a radiograph T·f + d, an open beam f + d,
    a dark d (per proton charge, with f the neutrons and d the camera's own signal). "T": the transmission whatever f,
    d and T; "T without dark": only when d = 0; "other"."""
    rng = np.random.default_rng(7)

    def ok(with_dark):
        for _ in range(4):
            f, d, T = rng.uniform(50, 500), (rng.uniform(1, 40) if with_dark else 0.0), rng.uniform(0.2, 0.95)
            val = {k: {"sample": T * f + d, "open beam": f + d, "dark": d}[kinds[k]] for k in set(tokens) if k in kinds}
            try:
                r = float(_evaluate(tokens, val))
            except (ValueError, TypeError, ZeroDivisionError):
                return False
            if not np.isfinite(r) or abs(r - T) > 1e-6 * max(1.0, abs(T)):
                return False
        return True

    return "T" if ok(True) else ("T without dark" if ok(False) else "other")


def _three_images_note(M, files):
    """Said once the transmission is found: one transmission is three images, so three exposures and the changes of
    setup between them (her remark of 2026-12-09)."""
    info = {r["file"]: r for r in rows(M)}
    D, O, S = (info[f] for f in files)
    import odin_console
    expo, dead, total = odin_console.time_account([D, O, S])
    return ("<br><br><b>Three images for one transmission, so three times the beam time.</b> Yours: dark "
            f"{_fmt_t(D['t_s'])} + open beam {_fmt_t(O['t_s'])} + radiograph {_fmt_t(S['t_s'])} = {_fmt_t(expo)} of "
            "exposures, plus the time to change the setup between them (close or open the shutter, move the rock out "
            f"of the beam and back) and to write each file: {_fmt_t(dead)} here, so {_fmt_t(total)} in all at best. This "
            "dead time counts too: it is beam time in which nothing is measured. And the noise of the transmission is "
            "that of the radiograph and of the open beam together: an open beam at least as long as the radiograph "
            "keeps it low, and the same open beam and dark serve every radiograph of the same setup.")


def image_calculator(M, result=None):
    """The images of the student (per proton charge, as the reduction of ESS gives them), named A, B, C...; a keypad
    to combine any of them with + − × ÷ and brackets; the result as an image and along a line across the rock, and
    Maja's help until he finds the transmission."""
    import html as _h
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    import odin_radiography as tomo
    from IPython.display import display
    st = {"tokens": list((M._state().get("calc") or {}).get("tokens") or []), "letters": {}, "fails": 0}
    st["pos"] = len(st["tokens"])          # the cursor: where the next key goes (her request of 2026-12-10: edit the
                                           # expression without clearing it all; 2026-12-14: placed by a click too)
    import odin_console
    shelf = live_view.FigureImage()
    shelf_txt = w.HTML()
    expr = odin_console.ExprLine(tokens=list(st["tokens"]), pos=st["pos"])
    keys = w.HBox(layout=w.Layout(flex_flow="row wrap"))
    ops = [w.Button(description=o, layout=w.Layout(width="48px")) for o in ("+", "−", "×", "÷", "(", ")")]
    back = w.Button(description="⌫", tooltip="remove the key before the cursor", layout=w.Layout(width="48px"))
    left = w.Button(description="◀", tooltip="move the cursor left", layout=w.Layout(width="48px"))
    right = w.Button(description="▶", tooltip="move the cursor right", layout=w.Layout(width="48px"))
    clear = w.Button(description="Clear", layout=w.Layout(width="auto"))
    go = w.Button(description="Compute", icon="calculator", button_style="success", layout=w.Layout(width="auto"))
    view = live_view.FigureImage()
    say = w.HTML()

    def files():
        # only the images the student counted himself (her remark of 2026-12-09), see own_rows
        return own_rows(M)[-12:]

    def show_expr():
        st["pos"] = max(0, min(st["pos"], len(st["tokens"])))
        toks, pos = list(st["tokens"]), st["pos"]
        st["sync"] = True
        try:
            with expr.hold_sync():
                expr.tokens, expr.pos = toks, pos
        finally:
            st["sync"] = False

    def from_line(_=None):
        # a click, an arrow key or Backspace in the expression line itself
        if st.get("sync"):
            return
        st["tokens"] = list(expr.tokens)
        st["pos"] = max(0, min(expr.pos, len(st["tokens"])))

    expr.observe(from_line, ["tokens", "pos"])

    def press(k):
        st["tokens"].insert(st["pos"], k)
        st["pos"] += 1
        show_expr()

    def fill(_=None):
        rs = files()
        st["letters"] = {chr(65 + i): r for i, r in enumerate(rs)}
        st["tokens"] = [k for k in st["tokens"] if k in st["letters"] or not k.isalpha()]
        if not rs:
            shelf_txt.value = "<i>No image yet: count your first images in the control room above.</i>"
            keys.children = []
            show_expr()
            return
        n = len(rs)
        cols = min(n, 6)
        with shelf:
            fig, axs = plt.subplots((n + cols - 1) // cols, cols, figsize=(1.75 * cols, 1.95 * ((n + cols - 1) // cols)),
                                    squeeze=False)
            for ax in axs.ravel():
                ax.axis("off")
            for (k, r), ax in zip(st["letters"].items(), axs.ravel()):
                img = tomo.beam_image(os.path.join(M.folder, r["file"]))
                ax.imshow(img, origin="lower", cmap="gray", vmin=0, vmax=max(1e-9, float(np.percentile(img, 99.5))))
                ax.set_title(f"{k}: {r['kind']}", fontsize=10, fontweight="bold")
            plt.tight_layout()
        shelf_txt.value = ("<table style='font-size:13px;border-collapse:collapse'>"
                           + "".join(f"<tr><td style='padding:1px 8px'><b>{k}</b></td><td>{_h.escape(r['title'])}</td>"
                                     f"<td style='padding:1px 8px;color:#566057'>{r['file']}, {_fmt_t(r['t_s'])}</td></tr>"
                                     for k, r in st["letters"].items()) + "</table>")
        bts = []
        for k in st["letters"]:
            b = w.Button(description=k, layout=w.Layout(width="48px"), button_style="info")
            b.on_click(lambda _b, k=k: press(k))
            bts.append(b)
        keys.children = bts
        show_expr()

    def on_back(_):
        if st["tokens"] and st["pos"] > 0:
            st["tokens"].pop(st["pos"] - 1)
            st["pos"] -= 1
        show_expr()

    def on_clear(_):
        st["tokens"].clear()
        st["pos"] = 0
        show_expr()

    def move(d):
        st["pos"] += d
        show_expr()

    def tell(msg, maja=True):
        say.value = LAB_CSS + (maja_html(msg) if maja else f"<div class='cl-say'>{msg}</div>")

    def on_go(_):
        toks = list(st["tokens"])
        M._save_state(calc=dict(tokens=toks))
        used = [k for k in dict.fromkeys(toks) if k.isalpha()]
        if not used:
            tell("press the key of at least one of your images.")
            return
        rs = {k: st["letters"][k] for k in used}
        if len({r["pixels"] for r in rs.values()}) > 1:
            tell("these images do not have the same number of pixels: they cannot be combined pixel by pixel. Take "
                 "images of the same camera.")
            return
        vals = {k: tomo.beam_image(os.path.join(M.folder, r["file"])) for k, r in rs.items()}
        try:
            R = np.asarray(_evaluate(toks, vals), dtype=float)
        except ValueError as e:
            tell(f"{e}.")
            return
        if R.ndim != 2:
            tell("the result is a number, not an image: use at least one image.")
            return
        Rc = np.where(np.isfinite(R), R, np.nan)
        out = float(np.nanmean(_region(Rc, (-6.5, -5.0, -3.0, 3.0))))
        rock = float(np.nanmean(_region(Rc, (-1.0, 1.0, -1.0, 1.0))))
        with view:
            fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw=dict(width_ratios=[1, 1.25]))
            lo, hi = np.nanpercentile(Rc, [1, 99]) if np.isfinite(Rc).any() else (0, 1)
            im = a.imshow(Rc, origin="lower", extent=tomo.extent(), cmap="gray", vmin=lo, vmax=hi)
            a.axhline(0, color="tab:orange", lw=1)
            a.set(title=" ".join(toks), xlabel="x (mm)", ylabel="y (mm)")
            fig.colorbar(im, ax=a, fraction=0.046)
            n = R.shape[0]
            xs = np.linspace(*tomo.extent()[:2], n)
            b.plot(xs, np.nanmean(Rc[n // 2 - 2:n // 2 + 3], axis=0), color="tab:orange")
            b.axvspan(-rock_half, rock_half, color="#B07A4A", alpha=0.15, label="the rock")
            b.axhline(1, color="#2FB862", ls="--", lw=1, label="1")
            b.set(xlabel="x (mm)", title="Along the orange line")
            b.legend(frameon=False, fontsize=9)
            plt.tight_layout()
        kinds = {k: r["kind"] for k, r in rs.items()}
        fk = formula_kind(toks, kinds)
        same = len({(r["pinhole_m"], r.get("detector_distance_m"), r["pixels"]) for r in rs.values()}) == 1
        # the dark is mostly an offset that does not grow with the exposure (odin_camera, 2026-12-14): one dark for
        # images of another exposure does not cancel
        same_t = len({round(float(r["t_s"]), 3) for r in rs.values()}) == 1
        # four decimals (her remark of 2026-12-09: "1 is close to 1" said nothing): the dark changes T by a few
        # ten-thousandths to thousandths
        num = lambda x: f"{x:.4f}" if 0.01 <= abs(x) < 100 else f"{x:.4g}"
        head = f"Beside the rock your result is <b>{num(out)}</b>; in the middle of the rock <b>{num(rock)}</b>. "
        if fk == "T" and same and same_t:
            S = next(r for r in rs.values() if r["kind"] == "sample")
            O = next(r for r in rs.values() if r["kind"] == "open beam")
            D = next(r for r in rs.values() if r["kind"] == "dark")
            M._save_state(transmission=dict(T=rock, files={"sample": S["file"], "open beam": O["file"],
                                                          "dark": D["file"]}, clean=True), calc_found=True,
                          setup=dict(px=int(S["pixels"]), D=round(float(S["pinhole_m"]), 3),
                                     l_mm=round(1000 * float(S["detector_distance_m"]), 1), t=float(S["t_s"])))
            if result is not None:
                result["T"] = rock
            tell(head + "<b>You found it.</b> Beside the rock, 1: all the neutrons that arrive come through. In the "
                 "rock, the fraction that crosses it. Your operation is the <b>transmission</b>, "
                 "T = (S − D) / (O − D): the radiograph S and the open beam O, each minus the dark D (the camera's own "
                 "signal, there even without neutrons), one divided by the other, pixel by pixel."
                 + _three_images_note(M, [D["file"], O["file"], S["file"]]), maja=False)
            return
        st["fails"] += 1
        have = {r["kind"] for r in st["letters"].values()}
        if fk == "T" and same and not same_t:
            msg = ("The right operations! But your images do not all have the same exposure. The dark of the camera "
                   "is mostly an offset that its electronics add to every pixel, the same for 10 s or for 10 min: "
                   "it does not grow with the exposure, so a dark of one exposure does not cancel in an image of "
                   "another. Take the three images with the same exposure.")
        elif fk == "T":
            msg = ("The right operations! But your images were not all taken with the same pinhole, distance and "
                   "camera: the beam is not the same in each, and beside the rock the result is not 1. Use images of "
                   "one setup.")
        elif fk == "T without dark":
            darks = [r for r in st["letters"].values() if r["kind"] == "dark" and r["pixels"] == rs[used[0]]["pixels"]]
            S_ = next(r for r in rs.values() if r["kind"] == "sample")
            O_ = next(r for r in rs.values() if r["kind"] == "open beam")
            off = ""
            if darks:
                Td = tomo.transmission(os.path.join(M.folder, S_["file"]), os.path.join(M.folder, O_["file"]),
                                       os.path.join(M.folder, darks[-1]["file"]))
                d = rock - float(np.nanmean(_region(Td, (-1.0, 1.0, -1.0, 1.0))))
                off = f" (by {abs(d):.4f}, about {100 * abs(d) / rock:.2f} %)"
            msg = ("Nearly! Beside the rock you get 1: right, nothing stops the neutrons there. But in the rock your "
                   f"value is a little too {'high' if not darks or d > 0 else 'low'}{off}: the camera gives a small "
                   "signal even when no neutron arrives, and it sits in every image. "
                   + ("You have an image with the shutter closed: what does it hold, and where else is it hidden?"
                      if "dark" in have else "Close the shutter, count, and look at what the camera gives."))
        elif "open beam" not in kinds.values():
            msg = ("Beside the rock nothing stops the neutrons: what should the transmission be there? Your result "
                   "is not a fraction yet. Which image would tell how many neutrons arrive when there is no rock? "
                   + ("" if "open beam" in have else "Move the rock out of the beam in the control room, and count."))
        elif rock > 1.02 * out:
            msg = "Your rock lets more neutrons through than arrive... Look at which image you divide by which."
        else:
            msg = "Beside the rock, where nothing stops the neutrons, the transmission must be 1. Try again."
        if st["fails"] >= 4 and fk != "T":
            msg += (" <br><b>A help:</b> divide what crosses the rock by what arrives without it, and remove the "
                    "camera's own signal from both.")
        tell(head + msg)

    rock_half = float(M.spec["scene"]["bodies"][0]["shape"]["size"][0]) / 2
    for b in ops:
        b.on_click(lambda _b: press(_b.description))
    back.on_click(on_back)
    clear.on_click(on_clear)
    left.on_click(lambda _: move(-1))
    right.on_click(lambda _: move(1))
    go.on_click(on_go)
    refresh = w.Button(description="Refresh my images", icon="refresh", layout=w.Layout(width="auto"))
    refresh.on_click(fill)
    _AFTER_COUNT[:] = [f for f in _AFTER_COUNT if getattr(f, "__name__", "") != "fill"] + [fill]
    fill()
    display(w.VBox([w.HBox([refresh]), shelf, shelf_txt, w.HTML("<b>Your images</b>"), keys,
                    w.HTML("<b>Signs</b>"), w.HBox(ops + [left, right, back, clear]), expr, w.HBox([go]), say, view]))


def module1_summary(M):
    """The end of module 1 (her design of 2026-12-10): what the student built, the transmission of her images beside
    the card of her setup (what is known and not yet, and the handover: experiment.yml, conclusion)."""
    import odin_radiography as tomo
    from IPython.display import display, HTML
    s = the_setup(M)
    p = plan(_ctx(M), float(s["D"]), float(s["l_mm"]), int(s["px"]), float(s["t"]), float(s["t"]))
    try:
        S, O, D = chosen_images(M)
        T = tomo.transmission(S, O, D) if M._state().get("calc_found") else None
    except ValueError:
        T = None
    if T is not None:
        import base64
        img = ("<div style='font-size:13px;color:#566057'>Your transmission of the rock</div><img style='width:300px;"
               "image-rendering:pixelated;border-radius:6px' src='data:image/png;base64,"
               + base64.b64encode(_png(T, vmin=0.8, vmax=1.05)).decode() + "'>")
    else:
        img = "<i>(your transmission appears here once you have found it above)</i>"
    gauge = lambda lab, v, lim, ok: (f"<tr><td>{lab}</td><td><b>{v}</b></td><td style='color:#566057'>Maja: {lim}</td>"
                                     f"<td>{'✔' if ok else '✘'}</td></tr>")
    card = ("<table style='font-size:13.5px;border-collapse:collapse' cellpadding='3'>"
            f"<tr><td colspan=4><b>Your setup</b>: {setup_text(s)}</td></tr>"
            + gauge("Blur", f"{1000 * p['blur']:.0f} µm", f"≤ {1000 * BLUR_MAX_MM:.0f} µm", p["ok"]["blur"])
            + gauge("Pixel", f"{1000 * p['pix']:.0f} µm", f"≤ {1000 * PIX_MAX_MM:.0f} µm", p["ok"]["pixel"])
            + "</table>")
    display(HTML(f"<div style='display:flex;gap:18px;align-items:center;flex-wrap:wrap'><div>{img}</div>"
                 f"<div>{card}</div></div>"))


def reduction_view(M, result=None, zoom=True):
    """The transmission of the files the student found it with, from the reduction (dark subtracted,
    per proton charge, divided by the open beam), in the explorer of odin_console (her remark of 2026-12-09: the
    sliders of the probe did not work; drag the orange box itself): the whole image with the box to drag, its zoom,
    and a probe of one grain put on the zoom, giving T inside it and how much darker than around it.
    zoom=False (module 1, her remark of 2026-12-10: the zoom serves in module 2, not here): the image of T alone, with
    the square at the center where its mean is taken."""
    import ipywidgets as w
    import odin_console
    import odin_radiography as tomo
    from IPython.display import display
    go = w.Button(description="Run the reduction", icon="cogs", button_style="primary", layout=w.Layout(width="auto"))
    say = w.HTML()
    box = w.VBox()

    def run(_=None):
        try:
            S, O, D = chosen_images(M)
        except ValueError as e:
            say.value = f"<i>{e}</i>"
            return
        if not M._state().get("calc_found"):
            say.value = "<i>Find the transmission with your image calculator first.</i>"
            return
        T = tomo.transmission(S, O, D)
        tc = central_t(T)
        if result is not None:
            result["T"] = tc
        say.value = (LAB_CSS + f"<div class='cl-say'>The reduction used your files {os.path.basename(S)} (radiograph), "
                     f"{os.path.basename(O)} (open beam) and {os.path.basename(D) if D else 'no dark'} (dark). Mean "
                     f"transmission in the 2 × 2 mm square at the center: <b>T = {tc:.4f}</b>."
                     + (" Drag the orange box onto a cluster of dark grains, then put the probe on one of them."
                        if zoom else "") + "</div>")
        if not zoom:
            import matplotlib.pyplot as plt
            import live_view
            fig_box = live_view.FigureImage()
            with fig_box:
                fig, ax = plt.subplots(figsize=(5.4, 4.4))
                im = ax.imshow(T, origin="lower", extent=tomo.extent(), cmap="gray", vmin=0.8, vmax=1.05)
                ax.add_patch(plt.Rectangle((-1, -1), 2, 2, fill=False, color="tab:orange", lw=1.5))
                ax.set(xlabel="x (mm)", ylabel="y (mm)", title="Transmission T (orange: the 2 × 2 mm square)")
                fig.colorbar(im, ax=ax, fraction=0.046, label="T")
                plt.tight_layout()
            box.children = [fig_box]
            return
        box.children = [odin_console.t_explorer(T, tomo.extent()[1], GRAIN_MM, ZOOM_SMOOTH_MM,
                                                probe=M._state().get("probe"),
                                                save=lambda p: M._save_state(probe=p))]

    go.on_click(run)
    display(w.VBox([w.HBox([go]), say, box]))


# --------------------------------------------------------------------------- module 2: inside the rock (2026-12-08)
# The merged module "Inside the rock" (the former modules Σ and tomography, her request of 2026-12-08: the student in
# a role, as visual as possible, free to try many things; no Timepix3). Its tools: slab_lab (the law of attenuation
# found from slabs of the same rock), shadow_lab (where are the grains? a model slice the student fills, seen from
# every angle), sino_tracer (the sine curve of a point laid on the sinogram), backprojection_lab (the slice rebuilt
# angle by angle, with or without the filter).

SLABS_MM = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)      # the offcuts of the same rock sent by the Mars team
SLAB_NOISE = 0.002                                   # the noise of T measured on a slab (a long exposure, a large area)


# the characters who speak in the pages (her remark of 2026-12-09: Maja must appear as a person who really talks to
# the student, to enter the role play): a portrait, a name, a role, and a speech bubble
_FACE = ('<svg viewBox="0 0 64 64" width="58" height="58"><circle cx="32" cy="32" r="32" fill="{bg}"/>'
         '<path d="M10 64c2-13 11-19 22-19s20 6 22 19z" fill="{shirt}"/>'
         '<rect x="27" y="38" width="10" height="9" rx="3" fill="#E9B48E"/>'
         '<path d="M17 30c0-12 7-19 15-19s15 7 15 19c0 9-2 14-2 14l-3-12H22l-3 12s-2-5-2-14z" fill="{hair}"/>'
         '<ellipse cx="32" cy="29" rx="10.5" ry="12" fill="#F2C6A0"/>'
         '<path d="M21 26c3-7 8-10 11-10s9 3 11 9c-5-2-12-3-22 1z" fill="{hair}"/>'
         '<circle cx="28" cy="29" r="1.4" fill="#2B2B2B"/><circle cx="36" cy="29" r="1.4" fill="#2B2B2B"/>'
         '<path d="M28.5 35c2 1.6 5 1.6 7 0" stroke="#B5634B" stroke-width="1.5" fill="none" stroke-linecap="round"/>'
         '<rect x="38" y="51" width="8" height="5" rx="1" fill="#fff" opacity=".85"/></svg>')
_MARS = ('<svg viewBox="0 0 64 64" width="58" height="58"><circle cx="32" cy="32" r="32" fill="#2A1712"/>'
         '<circle cx="32" cy="32" r="18" fill="#C1440E"/><circle cx="26" cy="27" r="4" fill="#9E3A12"/>'
         '<circle cx="38" cy="38" r="3" fill="#E0703A"/><circle cx="36" cy="24" r="2" fill="#E0703A"/>'
         '<ellipse cx="32" cy="32" rx="27" ry="7" fill="none" stroke="#F2C230" stroke-width="1.5" opacity=".6"/></svg>')
CHARACTERS = {
    # Maja: the same portrait as in the catalogue of the app (her request of 2026-12-10), app/shell/maja.svg
    "Maja": dict(name="Maja Holm", role="instrument scientist of ODIN, your mentor",
                 face=__import__("i18n").face("odin", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "app", "shell",
                                        "maja.svg"), encoding="utf-8").read().strip()
                 .replace("<svg ", '<svg width="58" height="58" ', 1)), color="#1B5E9A"),
    "The Mars team": dict(name="The Mars team", role="planetary scientists, your client", face=_MARS, color="#C1440E"),
    "The referee": dict(name="The referee", role="anonymous reviewer of the paper of the Mars team",
                        face=_FACE.format(bg="#EDE7F6", shirt="#5B4B8A", hair="#4A4A4A"), color="#5B4B8A"),
}
CHAR_CSS = """<style>
.ch {display:flex; gap:12px; align-items:flex-start; margin:10px 0}   /* no width cap: the whole page on a large screen (2026-12-16) */
.ch-av {flex:0 0 58px; filter:drop-shadow(0 2px 4px rgba(0,0,0,.18))}
.ch-b {position:relative; background:#fff; border:1px solid #D5D9D1; border-radius:14px; padding:9px 14px;
  line-height:1.55; box-shadow:0 2px 8px rgba(0,0,0,.06)}
.ch-b:before {content:""; position:absolute; left:-8px; top:18px; width:14px; height:14px; background:#fff;
  border-left:1px solid #D5D9D1; border-bottom:1px solid #D5D9D1; transform:rotate(45deg)}
.ch-n {font-weight:700; font-size:13px} .ch-n span {font-weight:400; color:#6C7A86; margin-left:6px; font-size:12px}
/* the dark view (twin.css): the bubble stays a light card, so it keeps its dark ink (the light ink of the page made
   its text vanish on the white bubble, 2026-12-14) */
html[data-theme="dark"] .ch-b, html[data-theme="dark"] .ch-b b, html[data-theme="dark"] .ch-b strong {color:#1B1F24}
</style>"""


def maja_html(text, who="Maja"):
    """The speech bubble of a character, with its portrait, name and role."""
    c = CHARACTERS.get(who) or dict(name=who, role="", face=_FACE.format(bg="#EEE", shirt="#888", hair="#555"),
                                    color="#555")
    return (CHAR_CSS + f"<div class='ch'><div class='ch-av'>{c['face']}</div><div class='ch-b'>"
            f"<div class='ch-n' style='color:{c['color']}'>{c['name']}<span>{c['role']}</span></div>"
            f"<div>{text}</div></div></div>")


def maja(text, who="Maja"):
    """A message of a character (Maja, the Mars team, the referee...): a portrait and a speech bubble."""
    import ipywidgets as w
    from IPython.display import display
    display(w.HTML(maja_html(text, who)))


def slab_lab(M):
    """The bench of the slabs (odin_console.SlabBench, her remark of 2026-12-09: as sophisticated as the control
    room): slabs of the same rock, of the thicknesses SLABS_MM; the student measures T of the ones he wants, as often
    as he wants (T = exp(−Σ L) with Σ of the matrix in ODIN's beam, plus the noise of the measurement, computed here:
    Σ never reaches the page); the points go on a plot in T or ln T with a line through 0 he turns by hand.
    The slabs are stacked in the holder (her choice of 2026-12-14): T of the stack, up to 40 mm (ΣL up to 2: the curve
    of the exponential shows; with one slab of 6 mm at most, ΣL ≤ 0.3 and the points lay 0.005 from a line)."""
    import odin_console
    from IPython.display import display
    st = M._state().get("slabs") or {}
    sig = M.truth["sigma_matrix"]
    stack = st.get("stack")
    if stack is None:                                   # a state of before 2026-12-14: one slab, "selected"
        stack = [float(st.get("selected", 1.0))]
    w = odin_console.SlabBench(slabs=list(SLABS_MM), points=[list(p) for p in st.get("points", [])],
                               scale=st.get("scale", "lin"), slope=float(st.get("slope", 0.0)),
                               stack=[float(x) for x in stack])
    rng = np.random.default_rng(len(w.points) + 7)

    def save(_=None):
        M._save_state(slabs=dict(points=w.points, scale=w.scale, slope=w.slope, stack=list(w.stack)))

    def measure(_=None):
        L = round(float(sum(w.stack)), 2)
        if L <= 0:
            return
        t = float(np.exp(-sig * L / 10) + rng.normal(0, SLAB_NOISE))
        w.points = list(w.points) + [[L, round(t, 4)]]
        save()

    w.observe(measure, "request")
    w.observe(save, ["scale", "slope", "stack", "points"])
    display(w)


def slab_t(M, L):
    """The transmission the twin gives a slab of L mm (no noise): for the questions."""
    return float(np.exp(-M.truth["sigma_matrix"] * L / 10))


# where are the grains? a horizontal slice of a piece 8 mm wide and 2 mm thick (x across, z the depth along the beam at
# 0°), with hidden grains: two H-rich grains one behind the other at 0°, a small H-rich one, a large clast without
# hydrogen. The camera sees, at the angle θ, the profile p(x') = ∫ Σ along the beam, x' = x cos θ + z sin θ.
SHADOW_W, SHADOW_T = 8.0, 2.0                        # mm
# ICON's cold source, the model of Giller et al. (2008) used in the ICON series of the twins (ICON_formation): three
# Maxwellians (temperature K, intensity)
ICON_SOURCE = ((103.972, 4.035e12), (25.56, 2.503e12), (151.888, 1.399e13))


def icon_spectrum(lam):
    a = 949.0 / np.array([T for T, _ in ICON_SOURCE])[:, None]
    I = np.array([i for _, i in ICON_SOURCE])[:, None]
    return np.sum(I * 2 * a ** 2 / lam ** 5 * np.exp(-a / lam ** 2), axis=0)


def sigma_lambda_lab(M):
    """Σ depends on the wavelength (her remark of 2026-12-09: the question "why is yours larger?" came out of the
    blue): the spectra of ODIN (what its camera sees) and of ICON (its cold source), Σ(λ) of the matrix (NCrystal)
    with the value of Naver et al. at 25 meV and the average ODIN's camera measures; a slider of λ gives Σ, the speed
    and the energy of the neutrons of that wavelength."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    import NCrystal as NC
    import sample_library as sl
    from IPython.display import display
    from odin_virtual import VirtualOdin
    probe = VirtualOdin(session="spectrum")
    probe.move(choppers=CHOPPERS, pinhole=0.01, diffuser="in", shutter="open")
    lo, wo = probe.camera_spectrum()
    lam = np.linspace(0.5, 10.0, 400)
    wi = icon_spectrum(lam)
    m = NC.load(sl.material_cfgs(M.spec)["matrix"])
    sig = lambda L: (m.scatter.xsect(wl=L) + m.absorption.xsect(wl=L)) * m.info.getNumberDensity()
    s_lam = sig(lam)
    s_odin = float(np.sum(wo * sig(lo)) / np.sum(wo))
    mean_o = float(np.sum(lo * wo) / np.sum(wo))
    mean_i = float(np.sum(lam * wi) / np.sum(wi))
    pick = w.FloatSlider(value=1.8, min=0.5, max=9.0, step=0.1, description="Wavelength λ (Å)",
                         style={"description_width": "140px"}, layout=w.Layout(width="520px"), readout_format=".1f")
    view = live_view.FigureImage()
    txt = w.HTML()

    def draw(_=None):
        L = pick.value
        sL = float(sig(np.array([L]))[0])
        with view:
            fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.2))
            a.fill_between(lo, wo / wo.max(), color="#2FB862", alpha=0.35, lw=0)
            a.plot(lo, wo / wo.max(), color="#1E8A4A", lw=2, label=f"ODIN, what its camera sees (mean {mean_o:.1f} Å)")
            a.plot(lam, wi / wi.max(), color="#1B5E9A", lw=2, ls="--",
                   label=f"ICON, its cold source (mean {mean_i:.1f} Å)")
            a.axvline(L, color="#C0392B", lw=1.5)
            a.set(xlabel="wavelength λ (Å)", ylabel="neutrons (highest = 1)", xlim=(0.5, 10), ylim=(0, 1.08),
                  title="Which neutrons each instrument uses")
            a.legend(frameon=False, fontsize=9, loc="center right")
            b.plot(lam, s_lam, color="#8B5A2B", lw=2.2, label="Σ of the matrix, for neutrons of one λ")
            b.plot([1.8], [M.truth["icon_matrix"]], "o", color="#1B5E9A", ms=8,
                   label=f"Naver et al.: {M.truth['icon_matrix']:.2f} cm⁻¹ at 25 meV (1.8 Å)")
            b.axhline(s_odin, color="#1E8A4A", ls="--", lw=1.5,
                      label=f"averaged over ODIN's spectrum: {s_odin:.2f} cm⁻¹")
            b.plot([L], [sL], "o", color="#C0392B", ms=7)
            b.axvline(L, color="#C0392B", lw=1.5)
            b.set(xlabel="wavelength λ (Å)", ylabel="Σ (cm⁻¹)", xlim=(0.5, 10),
                  title="How much the rock attenuates, by wavelength")
            b.legend(frameon=False, fontsize=9, loc="lower right")
            for ax in (a, b):
                for sp in ("top", "right"):
                    ax.spines[sp].set_visible(False)
            plt.tight_layout()
        txt.value = (LAB_CSS + f"<div class='cl-say'>Neutrons of <b>{L:.1f} Å</b>: speed "
                     + f"{3956 / L:,.0f}".replace(",", " ") + f" m/s, energy {81.81 / L ** 2:.1f} meV; the matrix "
                     f"attenuates them with <b>Σ = {sL:.3f} cm⁻¹</b>.</div>")

    pick.observe(live_view.throttled(draw), "value")
    draw()
    display(w.VBox([view, pick, txt]))


SHADOW_HIDDEN = (("H", -1.2, -0.5, 0.16), ("H", -1.2, 0.45, 0.13), ("H", 0.7, -0.15, 0.11), ("dry", 2.1, 0.25, 0.38))
SHADOW_STEP = 0.02                                   # mm: the grid of the slice
SHADOW_NOISE = 0.004                                 # the noise of −ln T on one pixel of the profile
SHADOW_ANGLES = np.arange(0, 181, 15)


def _shadow_sigmas(M):
    t = M.truth
    return {"H": t["sigma_h1"] - t["sigma_matrix"], "dry": t["sigma_clast"] - t["sigma_matrix"]}


def _shadow_map(M, grains, with_matrix=True):
    """Σ (cm⁻¹) on the grid of the slice: the matrix and the grains (kind, x, z, r)."""
    xs = np.arange(-SHADOW_W / 2, SHADOW_W / 2, SHADOW_STEP) + SHADOW_STEP / 2
    zs = np.arange(-SHADOW_T / 2, SHADOW_T / 2, SHADOW_STEP) + SHADOW_STEP / 2
    X, Z = np.meshgrid(xs, zs)
    s = np.full(X.shape, M.truth["sigma_matrix"] if with_matrix else 0.0)
    ds = _shadow_sigmas(M)
    for kind, x, z, r in grains:
        s[(X - x) ** 2 + (Z - z) ** 2 <= r ** 2] += ds[kind]
    return X, Z, s


SHADOW_BINS = np.arange(-5.0, 5.0 + 1e-9, 0.05)       # mm: the pixels of the profile on the camera


def _shadow_profile(M, grains, theta_deg):
    """−ln T on the camera at the angle θ: Σ × the length crossed, summed along each line of the beam."""
    X, Z, s = _shadow_map(M, grains)
    th = np.radians(theta_deg)
    xp = X * np.cos(th) + Z * np.sin(th)
    h, _ = np.histogram(xp.ravel(), bins=SHADOW_BINS, weights=s.ravel())
    return h * SHADOW_STEP ** 2 / np.diff(SHADOW_BINS) / 10          # Σ (cm⁻¹) × mm² / mm -> mm, / 10 -> cm


def _shadow_measured(M, theta_deg):
    rng = np.random.default_rng(int(theta_deg) + 11)
    return _shadow_profile(M, SHADOW_HIDDEN, theta_deg) + rng.normal(0, SHADOW_NOISE, len(SHADOW_BINS) - 1)


def shadow_misfit(M, grains, angles=SHADOW_ANGLES):
    """How far the student's model is from what the camera sees: the r.m.s. of the difference of the profiles over the
    angles given, in units of the noise (about 1: the model explains everything the camera can see)."""
    d = [np.sqrt(np.mean((_shadow_profile(M, grains, a) - _shadow_measured(M, a)) ** 2)) / SHADOW_NOISE for a in angles]
    return float(np.mean(d))


def shadow_lab(M):
    """Where are the grains? (odin_console.ShadowGame; her remarks of 2026-12-09: the grains could not be placed, and
    she wants them put and moved in the picture itself): the student clicks in the slice to put a grain, drags it,
    sizes it with the wheel or the slider, turns the rock (slider or play), and compares the profile of his model with
    the one the camera measured at each angle. The true slice is shown when he asks for it."""
    import odin_console
    from IPython.display import display
    st = M._state().get("shadow") or {}
    ds = _shadow_sigmas(M)
    ctx = dict(W=SHADOW_W, T=SHADOW_T, step=SHADOW_STEP, sigma_matrix=M.truth["sigma_matrix"], ds=ds,
               bins=[float(b) for b in SHADOW_BINS], noise=SHADOW_NOISE, angles=[int(a) for a in SHADOW_ANGLES],
               measured={str(int(a)): [float(v) for v in _shadow_measured(M, a)] for a in SHADOW_ANGLES})
    hidden = lambda: [list(g) for g in SHADOW_HIDDEN]
    g = odin_console.ShadowGame(ctx=ctx, grains=[list(x) for x in st.get("grains", [])], theta=int(st.get("theta", 0)),
                                revealed=bool(st.get("revealed")), hidden=hidden() if st.get("revealed") else [])

    def save(_=None):
        grains = [tuple(x) for x in g.grains]
        best = st.get("best")
        if grains:
            m = shadow_misfit(M, grains)
            best = m if best is None else min(best, m)
            st["best"] = best
        M._save_state(shadow=dict(grains=[list(x) for x in grains], theta=g.theta, revealed=g.revealed, best=best))
        if g.revealed and not g.hidden:
            g.hidden = hidden()

    g.observe(save, ["grains", "theta", "revealed"])
    display(g)


def sino_tracer(M):
    """The sinogram of the student's tomography at the height she chooses, with the sine curve x' = x cos θ + z sin θ
    of a point (x, z) she drags in the slice: when it follows a bright trace, the point is a grain of the slice. One
    widget (odin_console.SinoTrace, her request of 2026-12-10: the sliders were slow and badly laid out): the radiograph
    at 0° with the height to drag, the sinogram, the slice; only a new height asks for the sinogram of its row."""
    import ipywidgets as w
    import odin_console
    import odin_radiography as tomo
    from IPython.display import display
    from scipy.ndimage import gaussian_filter, gaussian_filter1d
    files = tomography(M)
    _, O, D = images_of(M, tomography_key(M)) if files else (None, None, None)
    if len(files) < 10 or O is None:
        from page_output import into
        note = w.HTML("<i>No tomography in your folder yet: this part fills itself as soon as it is taken above.</i>")
        out = w.Output()
        display(w.VBox([note, out]))

        def later():
            if len(tomography(M)) >= 10:
                note.value = ""
                _AFTER_TOMO.pop("sino", None)
                with into(out):
                    sino_tracer(M)
        when_tomography("sino", later)
        return None
    _AFTER_TOMO.pop("sino", None)
    a, P = tomo.sinogram(files, O, D)
    n = P.shape[2]
    half = float(tomo.extent()[1])
    pix = 2 * half / n
    size = M.spec["scene"]["bodies"][0]["shape"]["size"]

    def b64(arr, hi):
        v = np.clip(255 * np.asarray(arr, float) / max(hi, 1e-9), 0, 255).astype(np.uint8)
        return base64.b64encode(np.ascontiguousarray(v).tobytes()).decode()

    k = max(1, n // 128)
    r0 = P[0, :k * (n // k), :k * (n // k)].reshape(n // k, k, n // k, k).mean(axis=(1, 3))
    radio = dict(n=n // k, data=b64(r0, float(np.percentile(r0, 99.5))))
    y0 = round(M.truth["y1"] / pix) * pix

    # every height at once, lighter (her remark of 2026-12-11: the sinogram should follow the line while it is
    # dragged): rows binned by ky, columns by kx, each height scaled to its own 99.5 %; the exact row follows on release
    ky, kx = max(1, -(-n // 100)), max(1, -(-n // 128))
    ny, nx = n // ky, n // kx
    Q = P[:, :ny * ky, :nx * kx].reshape(len(a), ny, ky, nx, kx).mean(axis=(2, 4)).transpose(1, 0, 2)

    def stack(arr):
        hi = np.maximum(np.percentile(arr, 99.5, axis=(1, 2), keepdims=True), 1e-9)
        v = np.clip(255 * arr / hi, 0, 255).astype(np.uint8)
        return base64.b64encode(np.ascontiguousarray(v).tobytes()).decode()

    Qf = Q - gaussian_filter1d(Q, 8 / kx, axis=2)
    Qf = gaussian_filter(Qf, (0, 0, max(0.6, 1.2 / kx)))
    preview = dict(ny=ny, nx=nx, ky=ky, raw=stack(Q), fine=stack(Qf))
    wd = odin_console.SinoTrace(ctx=dict(angles=[float(x) for x in a], half=half, pixel_mm=pix, radio=radio,
                                         piece_hw=float(size[0]) / 2, piece_hd=float(size[2]) / 2, fine=True,
                                         preview=preview, y_task=float(y0)),
                                x=1.5, z=0.5, y=float(y0))

    def send(_=None):
        wd.busy = True
        row = int(np.clip(round(wd.y / pix + (n - 1) / 2), 0, n - 1))
        sino = P[:, row, :]
        fine = gaussian_filter(sino - gaussian_filter1d(sino, 8, axis=1), (0, 1.2))
        wd.row = dict(n=n, y=float(wd.y), raw=b64(sino, float(np.percentile(sino, 99.5))),
                      fine=b64(fine, float(np.percentile(fine, 99.5))))
        wd.busy = False

    wd.observe(send, "y")
    # kept for part 4 (her remark of 2026-12-10: in Q7 "your grain" was lost among the bright points)
    wd.observe(lambda _=None: M._save_state(sino=dict(x=float(wd.x), z=float(wd.z), y=float(wd.y))), ["x", "z", "y"])
    send()
    display(wd)
    return wd


def _grain_answer(M):
    """(x, z) the student gave for the grain of the sinogram (the question "Your grain"), or None."""
    q = getattr(M, "q", None)
    for it in (q.items if q else []):
        if it["kind"] == "numbers" and "Your grain" in str(it["text"]):
            a = it["answers"][-1] if it["answers"] else (q.before.get(it["id"]) or {}).get("answer")
            if it["state"] == "right" and isinstance(a, list) and len(a) == 2:
                return [float(a[0]), float(a[1])]
            if it["state"] == "revealed":
                return [float(M.truth["x1"]), float(M.truth["z1"])]
    return None


def reconstruction_tabs(M):
    """Part 3 of the tomography in four tabs (her request of 2026-12-11: the filters were better explained in the ICON
    notebook 02, with more sophisticated visuals, in tabs so that the part does not look too long): 1. one point sent
    back, with and without the ramp (ICON 02 §1.2), 2. why the ramp (the spokes of the wheel, ICON 02 §1.1), 3. the
    filters on one shadow, 4. the lab of the student's own slice (backprojection_lab)."""
    import ipywidgets as w
    import odin_console
    from IPython.display import display
    from page_output import into
    lab = w.Output()
    with into(lab):
        backprojection_lab(M)
    # her remarks of 2026-12-14: tabs 1 (one point) and 2 (why a halo) merged, in her order: the halo first, then the
    # filter that removes it
    tabs = w.Tab(children=[odin_console.FbpExplain(ctx=dict(mode=m)) for m in ("point", "filters")] + [lab])
    for k, t in enumerate(("1 · From shadows to a slice", "2 · The filters, on a slice", "3 · Your slice")):
        tabs.set_title(k, t)
    display(tabs.add_class("twin-coach-tabs"))


def backprojection_lab(M):
    """Rebuild the slice yourself (odin_console.BackProjection, her decision of 2026-12-09: the goal said first, one
    thing at a time): 1. the shadows smeared back one by one (the shadow, it smeared, the sum), 2. the filters, 3. fewer
    angles and the beam time, 4. the grain clicked in the slice, compared with the one found from its sine curve.
    Python filters the projections of the slice at the height of the grain; the back-projection is done in the page."""
    import base64
    import ipywidgets as w
    import odin_console
    import odin_radiography as tomo
    from IPython.display import display
    from page_output import into
    out = w.Output()
    btn = w.Button(description="Rebuild the slice (once the tomography is taken)", icon="cube", button_style="success",
                   layout=w.Layout(width="auto"))
    msg = w.HTML()
    st = M._state().get("backprojection") or {}

    def go(_=None):
        files = tomography(M)
        _, O, D = images_of(M, tomography_key(M)) if files else (None, None, None)
        if len(files) < 10 or O is None:
            msg.value = "No tomography in your folder yet: this part fills itself as soon as it is taken above."
            when_tomography("backprojection", go)
            return
        _AFTER_TOMO.pop("backprojection", None)
        msg.value = "Reading the shadows of your tomography (a few seconds)..."
        n = tomo.image(files[0])["data"].shape[0]
        y0 = round(M.truth["y1"] / tomo.pixel_mm(n)) * tomo.pixel_mm(n)
        row = int(round(y0 / tomo.pixel_mm(n) + (n - 1) / 2))
        a, p = tomo.sinogram(files, O, D)
        p = p[:, row, :]
        k = np.fft.fftfreq(2 * n)
        filt = {}
        for f in tomo.FILTERS:                     # as tomo.fbp: each shadow filtered before it is smeared back
            if f == "none":
                q = p
            else:
                ramp = np.abs(k) * ((0.54 + 0.46 * np.cos(2 * np.pi * k)) if "Hamming" in f else 1.0)
                q = np.real(np.fft.ifft(np.fft.fft(p, 2 * n, axis=1) * ramp, axis=1))[:, :n]
            filt[f] = base64.b64encode(np.ascontiguousarray(q, dtype=np.float32).tobytes()).decode()
        ctx = dict(n=int(n), px=float(tomo.pixel_mm(n)), angles=[float(x) for x in a], filt=filt, t_image=float(the_setup(M)["t"]),
                   y=float(y0), vmax=2.0, sigma_part1=float(M.truth["sigma_matrix"]), grain=_grain_answer(M))
        g = odin_console.BackProjection(ctx=ctx, step=int(st.get("step", 0)), mark=st.get("mark"))
        g.observe(lambda _=None: M._save_state(backprojection=dict(step=g.step, mark=g.mark)), ["step", "mark"])
        with into(out):
            display(g)
        msg.value = ""
        btn.layout.display = "none"

    btn.on_click(go)
    display(w.VBox([btn, msg, out]))
    go()


# --------------------------------------------------------------------------- module 3: the tomography room
def _png(arr, cmap="gray", vmin=None, vmax=None):
    import io
    import matplotlib.pyplot as plt
    buf = io.BytesIO()
    plt.imsave(buf, np.asarray(arr, float), cmap=cmap, vmin=vmin, vmax=vmax, origin="lower", format="png")
    return buf.getvalue()


def _tomo_scheme(theta, taken, angles, hw, hd, grain, others=(), image_b64=None):
    """The tomography seen from above, at the angle theta (degrees; her request of 2026-12-11: the rock turning in
    the beam beside each image of the tomography). Left to right: the beam (from the pinhole), the rock on the
    rotation stage (its outline, its bright grains, the grain followed in pink), the scintillator with the shadow of
    the rock and of the grain at x' = x cos θ + z sin θ (module 3, part 2), and a dial of the angles taken. Not to scale
    along the beam (the pinhole is 10.5 m away). SVG, 640 x 300."""
    import math
    W, H = 640, 300
    cx, cy = 250, 150                         # center of the stage (px)
    s = min(26.0, 100.0 / math.hypot(hw, hd))  # px per mm: the piece fills the stage
    xd = 450                                  # the scintillator (px)
    th = math.radians(theta)
    c, sn = math.cos(th), math.sin(th)

    def proj(x, z):                           # (x', z') of a point of the rock, turned by theta
        return x * c + z * sn, -x * sn + z * c

    def px(x, z):                             # x' up the picture, z' along the beam (left to right)
        xp, zp = proj(x, z)
        return cx + zp * s, cy - xp * s

    o = [f"<svg viewBox='0 0 {W} {H}' width='100%' style='max-width:{W}px;font:12px system-ui,sans-serif'>",
         "<defs><linearGradient id='ts-beam' x1='0' x2='1'><stop offset='0' stop-color='#58C98A' stop-opacity='0'/>"
         "<stop offset='.35' stop-color='#58C98A' stop-opacity='.28'/><stop offset='1' stop-color='#58C98A' "
         "stop-opacity='.12'/></linearGradient>"
         "<radialGradient id='ts-stage'><stop offset='0' stop-color='#E9EDF1'/><stop offset='1' stop-color='#BCC4CC'/>"
         "</radialGradient>"
         "<linearGradient id='ts-rock' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#8A7E70'/>"
         "<stop offset='1' stop-color='#5E554B'/></linearGradient>"
         "<marker id='ts-arr' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto'>"
         "<path d='M0,0 L10,5 L0,10 z' fill='#1E7B4E'/></marker></defs>"]
    # the beam, wide enough to light the whole rock
    o.append(f"<rect x='10' y='{cy - 120}' width='{xd - 10}' height='240' fill='url(#ts-beam)'/>")
    for k in range(5):
        y = cy - 96 + 48 * k
        o.append(f"<line x1='18' y1='{y}' x2='92' y2='{y}' stroke='#1E7B4E' stroke-width='1.6' marker-end='url(#ts-arr)'/>")
    o.append("<text x='14' y='22' fill='#1E7B4E'>neutrons from the pinhole</text>")
    # the stage and the rock
    r_st = s * math.hypot(hw, hd) + 10
    o.append(f"<circle cx='{cx}' cy='{cy}' r='{r_st:.1f}' fill='url(#ts-stage)' stroke='#9AA3AC'/>")
    for k in range(12):                      # the graduations of the stage turn with it
        a = th + k * math.pi / 6
        o.append(f"<line x1='{cx + (r_st - 6) * math.sin(a):.1f}' y1='{cy - (r_st - 6) * math.cos(a):.1f}' "
                 f"x2='{cx + r_st * math.sin(a):.1f}' y2='{cy - r_st * math.cos(a):.1f}' stroke='#7B848D'/>")
    pts = [px(x, z) for x, z in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
    o.append("<polygon points='" + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
             + "' fill='url(#ts-rock)' stroke='#3E3832' stroke-width='1.2' stroke-linejoin='round'/>")
    for x, z in others:
        a, b = px(x, z)
        o.append(f"<circle cx='{a:.1f}' cy='{b:.1f}' r='2.6' fill='#E8D9B0' opacity='.9'/>")
    gx, gz = grain
    a, b = px(gx, gz)
    o.append(f"<circle cx='{a:.1f}' cy='{b:.1f}' r='4.2' fill='#E0559A' stroke='#fff' stroke-width='1.2'/>")
    # the rays through the edges of the rock and through the grain, to the scintillator
    xs = [proj(x, z)[0] for x, z in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
    lo, hi = min(xs), max(xs)
    zback = max(proj(x, z)[1] for x, z in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)))   # the back of the rock
    o.append(f"<rect x='{cx + zback * s:.1f}' y='{cy - hi * s:.1f}' width='{xd - cx - zback * s:.1f}' "
             f"height='{(hi - lo) * s:.1f}' fill='#3E3832' opacity='.10'/>")
    gxp = proj(gx, gz)[0]
    o.append(f"<line x1='{a:.1f}' y1='{b:.1f}' x2='{xd}' y2='{cy - gxp * s:.1f}' stroke='#E0559A' stroke-width='1.3' "
             "stroke-dasharray='4 3'/>")
    # the scintillator and the camera box
    o.append(f"<rect x='{xd}' y='{cy - 118}' width='7' height='236' rx='2' fill='#58C98A'/>")
    o.append(f"<rect x='{xd + 7}' y='{cy - 118}' width='30' height='236' rx='3' fill='#2F343A'/>")
    o.append(f"<text x='{xd + 22}' y='{cy + 4}' fill='#fff' transform='rotate(-90 {xd + 22} {cy})' "
             "text-anchor='middle'>scintillator · camera</text>")
    o.append(f"<rect x='{xd - 3}' y='{cy - hi * s:.1f}' width='4' height='{(hi - lo) * s:.1f}' fill='#3E3832'/>")
    o.append(f"<circle cx='{xd + 1}' cy='{cy - gxp * s:.1f}' r='4' fill='#E0559A' stroke='#fff'/>")
    o.append(f"<text x='{xd - 8}' y='{cy - gxp * s - 8:.1f}' text-anchor='end' fill='#B0336F'>x′ = {gxp:+.2f} mm</text>")
    # the angle, and the dial of the angles taken
    o.append(f"<text x='{cx + 30}' y='{H - 12}' text-anchor='middle' fill='#1B1F24'>rock seen from above · θ = "
             f"<tspan font-weight='bold'>{theta:.0f}°</tspan></text>")
    dx, dy, R = 580, 70, 42
    o.append(f"<path d='M{dx - R},{dy} A{R},{R} 0 0 1 {dx + R},{dy}' fill='none' stroke='#D9DED9' stroke-width='9'/>")
    for t_ in angles:
        a_ = math.radians(180 - t_)
        col = "#1E7B4E" if t_ in taken else "#C9CFD6"
        o.append(f"<line x1='{dx + (R - 5) * math.cos(a_):.1f}' y1='{dy - (R - 5) * math.sin(a_):.1f}' "
                 f"x2='{dx + (R + 5) * math.cos(a_):.1f}' y2='{dy - (R + 5) * math.sin(a_):.1f}' stroke='{col}' "
                 "stroke-width='2'/>")
    a_ = math.radians(180 - theta)
    o.append(f"<line x1='{dx}' y1='{dy}' x2='{dx + (R + 9) * math.cos(a_):.1f}' y2='{dy - (R + 9) * math.sin(a_):.1f}' "
             "stroke='#E0559A' stroke-width='2.2'/>")
    o.append(f"<text x='{dx}' y='{dy + 18}' text-anchor='middle' fill='#1B1F24'>{len(taken)} of {len(angles)} "
             "angles</text><text x='{0}' y='{1}' text-anchor='middle' fill='#6B746B' font-size='11'>0° to 180°</text>"
             .format(dx, dy + 33))
    o.append("<circle cx='18' cy='270' r='4.2' fill='#E0559A' stroke='#fff'/><text x='28' y='274' fill='#1B1F24' "
             "font-size='11'>the grain you follow</text><circle cx='18' cy='288' r='2.6' fill='#E8D9B0'/>"
             "<text x='28' y='292' fill='#1B1F24' font-size='11'>other bright grains</text>")
    o.append(f"<text x='{W - 8}' y='{H - 12}' text-anchor='end' fill='#6B746B' font-size='11'>not to scale along "
             "the beam</text>")
    o.append("</svg>")
    svg = "".join(o)
    img = (f"<img src='data:image/png;base64,{image_b64}' style='width:100%;border-radius:8px;display:block;"
           "image-rendering:pixelated'>"
           if image_b64 else "<div style='aspect-ratio:1;border-radius:8px;background:#EEF1F4;display:flex;"
           "align-items:center;justify-content:center;color:#6B746B'>the image of each angle<br>appears here</div>")
    return ("<div style='display:flex;gap:14px;align-items:center;flex-wrap:wrap;border:1px solid #D9DED9;"
            "border-radius:10px;padding:10px;background:#FBFCFD'>"
            f"<div style='flex:1 1 380px;min-width:320px'>{svg}</div>"
            f"<div style='flex:1 1 300px;max-width:400px'><div style='font-size:12px;color:#6B746B;margin-bottom:4px'>"
            f"the camera at θ = {theta:.0f}°</div>{img}</div></div>")



def _tomo_scene(M):
    """For _tomo_scheme: the half width and half depth of the piece (mm), the grain followed (x1, z1: the largest
    H-rich region) and the other H-rich regions (x, z), seen from above."""
    import sample_library as sl
    size = M.spec["scene"]["bodies"][0]["shape"]["size"]
    others = []
    try:
        for b, _, _ in sl.SceneSample(M.spec).scene.walk():
            if str(getattr(b, "material", "")).startswith("H-rich") and b.material != "H-rich region 1":
                c = b.shape.bounding_sphere()[0]
                others.append((float(c[0]), float(c[2])))
    except Exception:                                    # noqa: BLE001 (the drawing does without them)
        pass
    return float(size[0]) / 2, float(size[2]) / 2, (float(M.truth["x1"]), float(M.truth["z1"])), others[:14]


def tomography_room(M):
    """The tomography, with the setup of the series locked (her decision of 2026-12-09: the same parameters in every
    module, those found in module 1): the student chooses how many angles and runs
    it; each image appears as it comes."""
    import base64
    import ipywidgets as w
    from IPython.display import display
    s = the_setup(M)
    own = bool(M._state().get("setup"))
    head = w.HTML(LAB_CSS + "<div class='cl-g'>" + "".join(
        f"<div class='cl-c cl-ok'><div class='k'>{k}</div><div class='v'>{v}</div><div class='r'>{r}</div></div>"
        for k, v, r in (("Camera", f"{s['px']} px", f"pixel {14.08 / s['px'] * 1000:.1f} µm"),
                        ("Pinhole D", f"{1000 * s['D']:.0f} mm", "L = 10.5 m"),
                        ("Distance l", f"{s['l_mm']:g} mm", "rock to scintillator"),
                        ("Each image", _fmt_t(s["t"]), M.renumber("as in module 1")))) + "</div>"
        + M.renumber("<small>Your setup of module 1, locked: the whole series uses it.</small>" if own else
                     "<small>You have not found the transmission in module 1: Maja's setup, which meets her limits."
                     "</small>"))
    n = w.ToggleButtons(options=[("10", 10), ("30", 30), ("45", 45), ("90", 90)], value=len(ANGLES),
                        description="Angles", style={"button_width": "60px"})
    cost = w.HTML()
    go = w.Button(description="Run the tomography", button_style="success", icon="play", layout=w.Layout(width="auto"))
    bar = w.IntProgress(min=0, max=len(ANGLES), layout=w.Layout(width="320px"))
    line = w.HTML()
    hw, hd, grain, others = _tomo_scene(M)
    # the rock turning in the beam beside each image (her request of 2026-12-11)
    pic = w.HTML(_tomo_scheme(0, [], list(ANGLES), hw, hd, grain, others))

    def show_cost(_=None):
        bar.max = n.value          # (no cost written here: Q1 asks it, her remark of 2026-12-10)
        if not go.disabled:
            pic.value = _tomo_scheme(0, [], list(np.arange(0, 180, 180 / n.value)), hw, hd, grain, others)

    def run(_=None):
        go.disabled = True
        odin = M.instrument
        try:
            odin.reset_cancel()
            odin.move(sample=M.sample, choppers=CHOPPERS, pinhole=s["D"], diffuser="in", shutter="open", stage_x=0.0,
                      detector_distance=s["l_mm"] / 1000)
            angles = np.arange(0, 180, 180 / n.value)

            def prog(k, nn, f):
                bar.value = k
                line.value = f"Image {k} of {nn}, at {angles[k - 1]:.0f}°: <b>{os.path.basename(f)}</b>"
                img = odin.last_image.astype(float)
                lo, hi = np.percentile(img, [1, 99])
                pic.value = _tomo_scheme(float(angles[k - 1]), [float(a) for a in angles[:k]], [float(a) for a in angles],
                                         hw, hd, grain, others,
                                         base64.b64encode(_png(img, 'gray', lo, hi)).decode())
            odin.tomography(angles, s["t"], title="tomography", pixels=s["px"], progress=prog)
            line.value += " &nbsp; <b>Done</b>: the rest of the page uses this tomography."
            tomography_ready()
        except Exception as e:                       # noqa: BLE001
            line.value = f"Not taken: {e}"
        finally:
            odin.move(stage_rot=0.0, detector_distance=DET_DIST_M)
            go.disabled = False

    n.observe(show_cost, "value")
    go.on_click(run)
    show_cost()
    k = len(tomography(M))
    display(w.VBox([head, n, cost, w.HBox([go, bar]), line, pic]
                   + ([w.HTML(f"<i>Your folder already holds a tomography of {k} images: the page uses it until you "
                              "take another.</i>")] if k >= 10 else [])))


# --------------------------------------------------------------------------- module 4: is it water?
# the minerals of NWA 7034 as suspects: Σ / Σ(matrix) at 25 meV (Naver et al., Table S1, matrix 0.45 cm⁻¹ at ICON);
# the ratios change little with the spectrum (module 2)
SUSPECTS = [("plagioclase", 0.6, "var(--w-muted)"), ("pyroxenes", 0.8, "#6C8A5C"), ("chlorapatite", 0.8, "#A3A35A"),
            ("ilmenite", 1.6, "#9C7A5A"), ("magnetite, maghemite", 1.8, "var(--w-salt)"),
            ("H-rich regions (ICON)", 4.1, "var(--w-blue2)"), ("liquid water", 8.0, "var(--w-blue)")]


def _cards(M):
    return list(M._state().get("cards") or [])


# what module 3 asks of the student, done by Maja (her remark of 2026-12-15: her cards must follow that instruction):
# the brightest spots only (her remark of 2026-12-17: 6 among the brightest, not 3 bright ones and 3 for comparison)
MAJA_N = 6
MAJA_LABELS = [f"bright spot {i + 1}" for i in range(MAJA_N)]
MAJA_COMPARE = ()


def _maja_current(cs):
    """False for Maja's cards saved before 2026-12-15 (a speck and plain matrix): they are made again."""
    return not cs or not all(c.get("who") == "Maja" for c in cs) or \
        [c.get("label") for c in cs] == MAJA_LABELS


def maja_cards(M, blur_mm=0.15):
    """Maja's cards (module 4 without module 3, her remark of 2026-12-10): spots of the piece mounted, Σ in ODIN's
    beam (natural mode) from the model, the contrast of each grain reduced by the blur of a tomography as module 4,
    part 3 explains it (keep = 1 - 2^-(d/b)^2), a little noise. No thumbnail: they are not the student's images."""
    import odin_radiography as tomo
    import sample_library as sl
    from odin_virtual import VirtualOdin
    probe = VirtualOdin(session="spectrum")
    probe.move(choppers=CHOPPERS, pinhole=0.01, diffuser="in", shutter="open")
    spectrum = probe.camera_spectrum()
    mats = sl.material_cfgs(M.spec)
    s_m = tomo.effective_sigma(mats["matrix"], spectrum)
    # every H-rich body, as bright as the blur leaves it; Maja keeps the brightest (MAJA_N)
    eff = {}
    spots = []
    for b, _, _ in sl.SceneSample(M.spec).scene.walk():
        n = getattr(b, "material", None)
        if not (n or "").startswith("H-rich") or n not in mats:
            continue
        c, r = b.shape.bounding_sphere()
        if n not in eff:
            eff[n] = tomo.effective_sigma(mats[n], spectrum)
        d = _grain_size(b.shape)
        keep = 1 - 2 ** (-(d / blur_mm) ** 2)
        spots.append(([float(x) for x in c], s_m + (eff[n] - s_m) * keep, d))
    # the brightest first; as bright (within 0.05 cm⁻¹), the largest first: the three large clasts of Naver et al.
    spots.sort(key=lambda p: (-round(p[1] / 0.05), -p[2]))
    rng = np.random.default_rng(20261210)
    out = []
    for k, (pos, s, _) in enumerate(spots[:MAJA_N]):
        mx = s_m * (1 + rng.normal(0, 0.03))
        out.append(dict(x=round(pos[0], 2), y=round(pos[1], 2), z=round(pos[2], 2), sigma=round(s * (1 + rng.normal(0, 0.03)), 3),
                        matrix=round(mx, 3), who="Maja", label=MAJA_LABELS[k]))
    return out


def grain_cards(M):
    """Module 4, part 1: the cards. Since 2026-12-10 (her remark: find the spots in module 3, test them in module 4)
    they are collected in module 3, part 4; here they are recalled. When module 3 is not in the page, the slices with
    the cards are here (explorer_when_ready, cards=True)."""
    import html as H
    from IPython.display import HTML, display
    chosen = getattr(getattr(M, "X", None), "chosen", None) or []
    cs = _cards(M)
    if cs and not _maja_current(cs):
        cs = []
    if not cs and "m3_tomography" not in chosen:
        # module 3 not done: Maja's cards (her remark of 2026-12-10), measured on her own tomography
        cs = maja_cards(M)
        M._save_state(cards=cs)
    if cs and all(c.get("who") == "Maja" for c in cs):
        maja(M.renumber("You have not collected cards in module 3: here are mine, from my tomography of this piece. "
                        f"The {MAJA_N} brightest spots I found. A ball of 0.06 mm "
                        "radius on each spot, the matrix 0.4 to 0.6 mm around it."))
    if not cs:
        display(HTML(M.renumber("<div style='padding:10px 14px;border-radius:10px;background:#FFF6DB;border:1px solid #E8C766'>"
                     "<b>No card yet.</b> Collect them in module 3, part 4 (<i>＋ Keep as a card</i> under the slices), "
                     "then come back.</div>")))
        return
    def card(k, c):
        ref = c.get("who") == "Maja" and c.get("label") in MAJA_COMPARE   # Maja's cards for comparison, said on them
        top = (f"<img src='data:image/png;base64,{H.escape(c['png'])}' style='width:100%;border-radius:6px;"
               "image-rendering:pixelated;margin:4px 0'>" if c.get("png") else
               f"<div style='color:var(--w-muted);margin:3px 0'>{H.escape(c.get('label', ''))}"
               + ("<br><span style='font-size:11.5px;letter-spacing:.06em;color:var(--w-text2)'>FOR COMPARISON</span>"
                  if ref else "") + "</div>")
        return ("<div style='width:200px;background:var(--w-bg);border:1px solid var(--w-line);border-radius:10px;"
                f"padding:6px 8px;color:var(--w-text);font-size:14px'><b>Card {k + 1}</b>{top}"
                f"<div style='color:var(--w-text2)'>ratio <b style='color:var(--w-hl);font-size:16px'>"
                f"{c['sigma'] / c['matrix']:.2f}</b></div><div style='color:var(--w-muted);font-size:12px;line-height:1.45;"
                f"font-family:Consolas,monospace'>Σ {c['sigma']:.2f} · matrix {c['matrix']:.2f} cm⁻¹<br>"
                f"x {c['x']:.2f} · y {c['y']:.2f} · z {c['z']:.2f} mm</div></div>")
    theirs = cs[0].get("who") != "Maja"
    cards = "".join(card(k, c) for k, c in enumerate(cs))
    display(HTML(M.renumber("<div style='background:var(--w-card);border-radius:12px;padding:10px'><div style='color:var(--w-muted);"
                 f"font-size:12.5px;letter-spacing:.08em;margin-bottom:6px'>{M.renumber('your cards from module 3').upper() if theirs else 'MAJA' + chr(39) + 'S CARDS'} · {len(cs)}</div>"
                 f"<div style='display:flex;gap:10px;flex-wrap:wrap'>{cards}</div></div>"
                 + ("<div style='color:var(--w-muted);font-size:14px;margin-top:4px'>To add or remove cards, go back to "
                    "module 3, part 4.</div>" if theirs else ""))))


def suspects_ruler(M):
    """The ruler of the ratios Σ / Σ(matrix): the suspects of Naver et al. above it, the student's cards below it."""
    from IPython.display import display

    # the cards come on the ruler only when the student lays them (her remark of 2026-12-15: Maja's cards were
    # already there when the page opened at module 4); once laid, they stay laid (state "ruler_laid")
    def draw(laid=False):
        # across the whole width (her request of 2026-12-16): the positions in % of the width, the texts at their own
        # size (no viewBox: nothing is scaled); what sits beside a point is in a small svg placed at that point
        X = lambda r: f"{3 + r / 9.0 * 94:.3f}%"
        at = lambda r, inner: f"<svg x='{X(r)}' y='0' overflow='visible'>{inner}</svg>"
        svg = ["<svg width='100%' height='250' style='display:block;background:var(--w-bg);border:1px solid var(--w-line);border-radius:14px'>",
               "<rect x='3%' y='118' width='94%' height='10' rx='5' fill='var(--w-grid)'/>",
               f"<rect x='3%' y='118' width='{1.85 / 9.0 * 94:.3f}%' height='10' rx='5' fill='#5C6E5C'/>",
               f"<text x='{X(0.95)}' y='150' fill='var(--w-text2)' font-size='12' text-anchor='middle'>no hydrogen: up to 1.8"
               "</text>"]
        for v in range(10):
            svg.append(f"<line x1='{X(v)}' x2='{X(v)}' y1='112' y2='134' stroke='var(--w-faint)'/>"
                       f"<text x='{X(v)}' y='170' fill='var(--w-muted)' font-size='11' text-anchor='middle'>{v}</text>")
        for k, (name, r, col) in enumerate(SUSPECTS):
            yy = 22 + (k % 4) * 22
            svg.append(at(r, f"<line x1='0' x2='0' y1='{yy + 6}' y2='116' stroke='{col}' stroke-dasharray='3 3'/>"
                             f"<circle cx='0' cy='{yy}' r='6' fill='{col}' stroke='var(--w-plot)'/>"
                             f"<text x='10' y='{yy + 4}' fill='var(--w-text)' font-size='12'>{name} {r:g}</text>"))
        for k, c in enumerate(_cards(M) if laid else []):
            r = c["sigma"] / c["matrix"]
            yy = 192 + (k % 3) * 18
            svg.append(at(r, f"<line x1='0' x2='0' y1='130' y2='{yy - 6}' stroke='var(--w-hl)'/>"
                             f"<rect x='-9' y='{yy - 7}' width='18' height='14' rx='3' fill='var(--w-acc)'/>"
                             f"<text x='0' y='{yy + 4}' font-size='10' font-weight='700' text-anchor='middle' fill='var(--w-on-acc)'>{k + 1}</text>"
                             f"<text x='13' y='{yy + 4}' fill='var(--w-hl)' font-size='11'>{r:.2f}</text>"))
        svg.append("<text x='50%' y='246' fill='var(--w-text2)' font-size='12' text-anchor='middle'>Σ / Σ(matrix): above, the "
                   "suspects (Naver et al., Table S1); below, your cards</text></svg>")
        return "".join(svg) + ("" if _cards(M) else "<br><i>Keep cards above first.</i>")

    # the click is handled in the browser (her remark of 2026-12-16: a long wait after the click): the ruler with the
    # cards is drawn in advance and shown at once; Python saves the state afterwards, when the page has finished its
    # work (a Python button waited behind the parts of the page still computing, as "Fold this module" did)
    wd = _ruler_widget()(off=draw(False), on=draw(True), laid=bool(M._state().get("ruler_laid")) and bool(_cards(M)))

    def laid(ch):
        if ch["new"] and _cards(M):
            M._save_state(ruler_laid=True)
            wd.on = draw(True)                       # the cards kept since the page opened

    wd.observe(laid, "laid")
    display(wd)


_RULER = None


def _ruler_widget():
    """The button "Lay my cards on the ruler" and the ruler, the click handled in the browser."""
    global _RULER
    if _RULER is None:
        import anywidget
        import traitlets as t

        class Ruler(anywidget.AnyWidget):
            _esm = """
            function render({ model, el }) {
              const b = document.createElement("button");
              b.className = "jupyter-widgets jupyter-button widget-button mod-primary";
              b.style.cssText = "width:100%;margin:0 0 8px 0";
              b.innerHTML = "<i class='fa fa-arrows-h'></i> Lay my cards on the ruler";
              const out = document.createElement("div");
              const draw = () => { out.innerHTML = model.get(model.get("laid") ? "on" : "off"); };
              b.onclick = () => { model.set("laid", true); model.save_changes(); draw(); };
              model.on("change:on", draw); model.on("change:laid", draw);
              el.append(b, out); draw();
            }
            export default { render };"""
            off = t.Unicode("").tag(sync=True)
            on = t.Unicode("").tag(sync=True)
            laid = t.Bool(False).tag(sync=True)
        _RULER = Ruler
    return _RULER


def _grain_size(shape, n=20000):
    """The diameter of the ball of the same volume as a grain (mm): its volume if the shape knows it, else counted
    with random points in its box. (Until 2026-12-15 the pages used twice the radius of its bounding sphere, the half
    diagonal of its box: about 1.7 times too large, so a grain of 0.07 mm was called 0.12 mm, her question.)"""
    v = shape.volume() if hasattr(shape, "volume") else None
    if not v:
        lo, hi = (np.asarray(x, float) for x in shape.bounds())
        p = np.random.default_rng(0).uniform(lo, hi, (n, 3))
        v = float(np.prod(hi - lo)) * float(np.mean(shape.inside(p)))
    return float((6 * v / np.pi) ** (1 / 3))


def _two_grains(M):
    """Two regions of the same hydrogen-rich material ("H-rich region" of the model), a small one (about 0.12 mm) and
    a large one (the largest), inside the field and away from the faces: [(label, diameter mm, (x, y, z))]."""
    import sample_library as sl
    found = []
    for body, _, _ in sl.SceneSample(M.spec).scene.walk():
        if getattr(body, "material", None) != "H-rich region":
            continue
        c, r = body.shape.bounding_sphere()
        c = [float(v) for v in c]
        if abs(c[0]) < 3.5 and abs(c[1]) < 5.5 and abs(c[2]) < 0.6:
            found.append((_grain_size(body.shape), c))
    big = max(found)
    small = min(found, key=lambda f: abs(f[0] - 0.12))
    return [("a small grain", small[0], small[1]), ("a large grain", big[0], big[1])]


def size_compare(M):
    """A small and a large grain of the same hydrogen-rich material, measured in the student's tomogram as a card is
    (Σ in a ball of 0.06 mm, the matrix: the median of 24 points on two rings 0.4 and 0.6 mm around): same true ratio,
    measured ratios far apart (her remark of 2026-12-11: "A lower bound" could not be answered from one grain).
    Redone on 2026-12-16 (her remarks: the two grains looked exactly as white, as the gray scale saturated at 1.8 times
    the matrix; the 24 points were not shown; the profiles added nothing, an axis without title; too much text): one
    color scale for both, not saturated, with its bar; the 24 points drawn; the cause drawn (the blur spot against
    the grain); a few lines."""
    import base64
    import io
    import html as H
    import matplotlib.pyplot as plt
    import odin_radiography as tomo
    import sample_library as sl
    from IPython.display import HTML, display
    from odin_virtual import VirtualOdin
    try:
        rec = reconstruction(M)
    except ValueError:
        _wait_tomography(M, "size", size_compare, M.renumber("No tomography yet: this part fills itself as soon "
                                                                      "as it is taken (module 3)."))
        return
    probe = VirtualOdin(session="spectrum")
    probe.move(choppers=CHOPPERS, pinhole=0.01, diffuser="in", shutter="open")
    spectrum = probe.camera_spectrum()
    mats = sl.material_cfgs(M.spec)
    true = tomo.effective_sigma(mats["H-rich region"], spectrum) / tomo.effective_sigma(mats["matrix"], spectrum)
    ext = _ext()
    ang = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    F = 0.72                                           # mm: the half width of the pictures
    grains = []
    for label, d, (x, y, z) in _two_grains(M):
        r0 = max(0.06, rec.pixel)
        r1 = max(0.04, rec.pixel)
        pts = [(x + e * np.cos(a), float(np.clip(z + e * np.sin(a), -0.85, 0.85))) for e in (0.4, 0.6) for a in ang]
        mat = float(np.median([rec.value(xa, y, za, r1) for xa, za in pts]))
        ratio = rec.value(x, y, z, r0) / mat
        h = rec.horizontal(y)
        nz, nx = h.shape
        xc, zc = np.linspace(ext[0], ext[1], nx), np.linspace(ext[2], ext[3], nz)
        cx, cz = np.abs(xc - x) <= F, np.abs(zc - z) <= F
        grains.append(dict(label=label, d=d, x=x, z=z, r0=r0, pts=pts, ratio=ratio, kept=(ratio - 1) / (true - 1),
                           img=h[np.ix_(cz, cx)] / mat, ext=(xc[cx][0] - x, xc[cx][-1] - x, zc[cz][0] - z, zc[cz][-1] - z)))
    # the blur spot drawn in the sketch: the width b that gives both grains what they kept (center of a disk blurred
    # by a Gaussian of FWHM b keeps 1 - 2^-(d/b)^2, as the edge bench says)
    bs = np.linspace(0.03, 0.4, 371)
    err = [sum((np.clip(g["kept"], 0, 1) - (1 - 2 ** (-(g["d"] / bb) ** 2))) ** 2 for g in grains) for bb in bs]
    b_spot = float(bs[int(np.argmin(err))])

    vmax = np.ceil(true + 0.5)
    from scipy.ndimage import gaussian_filter
    # one row, across the whole page (her request of 2026-12-16): each grain in the tomography, then beside it the
    # true grain above the same grain blurred; the color bar at the end
    fig = plt.figure(figsize=(13.5, 4.9))
    gs = fig.add_gridspec(2, 7, width_ratios=[2.3, 1, 0.42, 2.3, 1, 0.16, 0.1], wspace=0.25, hspace=0.45)
    top = [fig.add_subplot(gs[:, 0]), fig.add_subplot(gs[:, 3])]
    for k, g in enumerate(grains):
        ax = top[k]
        im = ax.imshow(g["img"], origin="lower", cmap="gray", vmin=0, vmax=vmax, extent=g["ext"], interpolation="nearest")
        for e in (0.4, 0.6):
            ax.add_patch(plt.Circle((0, 0), e, fill=False, ec="#FB923C", lw=0.9, ls=(0, (1, 2))))
        ax.plot([p[0] - g["x"] for p in g["pts"]], [p[1] - g["z"] for p in g["pts"]], "o", ms=4, mfc="#FB923C",
                mec="#1B1F24", mew=0.6)
        ax.add_patch(plt.Circle((0, 0), g["r0"], fill=False, ec="#22D3EE", lw=1.0))
        ax.set_xlim(-F, F); ax.set_ylim(-F, F)
        ax.set_title(f"{g['label'][0].upper() + g['label'][1:]}, {g['d']:.2f} mm\nthe card reads {g['ratio']:.1f}",
                     fontsize=10.5)
        ax.set_xlabel("x from the grain center (mm)", fontsize=9)
        ax.set_ylabel("z from the grain center (mm)", fontsize=9)
        ax.tick_params(labelsize=8)
        # the cause, drawn: the true grain, and the same grain blurred by the blur of your tomography (same gray)
        step, half = 0.004, 0.25
        u = np.arange(-half, half + 1e-9, step)
        X, Z = np.meshgrid(u, u)
        sharp = np.where(np.hypot(X, Z) <= g["d"] / 2, true, 1.0)
        blurred = gaussian_filter(sharp, b_spot / 2.3548 / step, mode="nearest")
        for j, (arr, t) in enumerate(((sharp, f"the true grain\n{true:.1f}"),
                                      (blurred, f"blurred: its center\n{blurred[len(u) // 2, len(u) // 2]:.1f}"))):
            sk = fig.add_subplot(gs[j, 3 * k + 1])
            sk.imshow(arr, origin="lower", cmap="gray", vmin=0, vmax=vmax, extent=(-half, half, -half, half))
            sk.plot([-0.05, 0.05], [-0.215, -0.215], color="#FB923C", lw=2)
            sk.text(0, -0.2, "0.1 mm", ha="center", va="bottom", fontsize=7.5, color="#FB923C")
            sk.set_title(t, fontsize=9)
            sk.axis("off")
    cax = fig.add_subplot(gs[:, 6])
    fig.colorbar(im, cax=cax).set_label("Σ / Σ(matrix)", fontsize=9.5)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=115, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    png = base64.b64encode(buf.getvalue()).decode()
    leg = lambda col, text, dash="solid": (f"<span style='display:inline-flex;gap:6px;align-items:center;margin-right:16px'>"
                                           f"<i style='display:inline-block;width:18px;border-top:2.5px {dash} {col}'></i>{text}</span>")
    display(HTML("<div style='background:var(--w-bg);border:1px solid var(--w-line);border-radius:14px;padding:12px;color:var(--w-text)'>"
                 "<div style='color:var(--w-muted);font-size:12px;letter-spacing:.08em;margin-bottom:4px'>ONE MATERIAL, TWO SIZES</div>"
                 f"<div style='font-size:14px;line-height:1.5;margin-bottom:8px'>Two grains of the same hydrogen-rich material: "
                 f"on the real piece both are <b>{true:.1f} times</b> the matrix. In your tomography, on the same color "
                 "scale, the small one is <b>fainter</b>.</div>"
                 f"<img src='data:image/png;base64,{png}' style='width:100%;max-width:1400px;border-radius:8px;display:block;margin:0 auto'>"
                 "<div style='font-size:13px;line-height:1.7;margin-top:6px;color:var(--w-text2)'>"
                 + leg("#22D3EE", "where the card reads Σ of the grain (a ball of 0.06 mm)")
                 + leg("#FB923C", "the 24 points where it reads the matrix: 12 on each ring (0.4 and 0.6 mm), one every 30°; "
                                  "the matrix is their median, so a point that falls on another grain does not count", "dotted")
                 + "</div><div style='font-size:14px;line-height:1.55;margin-top:6px'><b>Why</b> (the small pictures): your "
                 "tomography mixes each point with its neighbors over about b. The large grain keeps a bright center; the "
                 "small one is spread into the matrix around it, and its center sinks. "
                 f"{M.renumber('Module 5')} corrects a grain with your b and its size.</div></div>"))
    return [(g["label"], g["d"], g["ratio"], g["kept"]) for g in grains]


def _vslice_png(M, sp, half=0.5):
    """The vertical slice of the tomography through a spot, at its depth z (±half mm in x and in the height y), seen
    from the front: y against x (her request of 2026-12-16: beside the view from above, z against x). '' without a
    tomography."""
    import base64
    try:
        rec = reconstruction(M)
    except ValueError:
        return ""
    try:                                   # (a picture missing never stops the bench)
        v = rec.vertical(float(sp.get("z", 0.0)))                   # rows: y (bottom to top), columns: x
        cx = np.abs(rec.mm - float(sp["x"])) <= half
        cy = np.abs(rec.mm - float(sp["y"])) <= half
        crop = v[np.ix_(cy, cx)]
        lo, hi = np.percentile(crop, [2, 99.5])
        return base64.b64encode(_png(crop, "gray", float(lo), float(hi))).decode()
    except Exception:                      # noqa: BLE001
        return ""


def _slice_png(M, sp, half=0.5):
    """The slice of the tomography around a spot (±half mm), as a card shows it (Maja's cards have no picture): ''
    when there is no tomography."""
    import base64
    try:
        rec = reconstruction(M)
    except ValueError:
        return ""
    h = rec.horizontal(float(sp["y"]))
    ext = _ext()
    nz, nx = h.shape
    xc, zc = np.linspace(ext[0], ext[1], nx), np.linspace(ext[2], ext[3], nz)
    cx, cz = np.abs(xc - sp["x"]) <= half, np.abs(zc - sp.get("z", 0.0)) <= half
    crop = h[np.ix_(cz, cx)]
    lo, hi = np.percentile(crop, [2, 99.5])
    return base64.b64encode(_png(crop, "gray", float(lo), float(hi))).decode()


def _edge_profile(M, y=None):
    """Σ across the side face of the piece (x from 3.3 to 4.7 mm), the median over the depths |z| < 0.7 mm of 15
    slices around height y: the edge spread of the tomography, as the resolution is measured in practice (on an
    edge). (The faces at z = ±1 mm carry the overshoot of the filter, as the beam grazes them at 90°: not used.)"""
    rec = reconstruction(M)
    yy = y if y is not None else (spot(M) or {}).get("y", M.truth["y1"])
    key = ("edge", round(float(yy), 3), id(rec))
    if key not in _EDGE:
        h = np.mean([rec.horizontal(v) for v in yy + np.linspace(-0.4, 0.4, 15)], axis=0)
        ext = _ext()
        nz, nx = h.shape
        zc = np.linspace(ext[2], ext[3], nz + 1)
        zc = 0.5 * (zc[1:] + zc[:-1])
        xc = np.linspace(ext[0], ext[1], nx + 1)
        xc = 0.5 * (xc[1:] + xc[:-1])
        cols = (xc > 3.3) & (xc < 4.7)
        _EDGE.clear()
        _EDGE[key] = (xc[cols], np.median(h[np.ix_(np.abs(zc) < 0.7, cols)], axis=0))
    return _EDGE[key]


_EDGE = {}


def _edge_fit(z, p):
    """(step a, face z0, blur FWHM, level c outside the piece): p = c + a/2 erfc((z − z0) / (√2 σ)). The level outside
    is fitted too (her remark of 2026-12-11: the curve sat above every point outside the piece): a filtered slice is a
    little below zero next to an object (the negative dips of the ramp, and a small offset of the whole field)."""
    from scipy.optimize import curve_fit
    from scipy.special import erfc
    f = lambda z, a, z0, s, c: c + a / 2 * erfc((z - z0) / (np.sqrt(2) * s))
    c0 = float(np.median(p[-5:]))
    (a, z0, s, c), _ = curve_fit(f, z, p, p0=(float(np.median(p[:5])) - c0, 4.0, 0.03, c0), maxfev=5000)
    return float(a), float(z0), abs(float(s)) * 2.3548, float(c)


def edge_blur(M):
    """(Σ of the matrix, face position, blur FWHM in mm) fitted on the edge: the blur of the student's tomography."""
    a, z0, b, c = _edge_fit(*_edge_profile(M))
    return a + c, z0, b


def edge_lab(M):
    """The blur of the tomography measured on the side face of the piece (her question of 2026-12-09: in practice the
    resolution is measured on an edge, not with a phantom), as a bench drawn in the page (odin_edge.js, her request of
    2026-12-10: more sophisticated, more visual): the face in the slice, the measured profile with a model edge
    blurred by b (two handles to drag), a grain of size d sharp and blurred, and what its center keeps
    (1 − 2^−(d/b)², module 1). Returns the fitted b (mm), never shown."""
    import base64
    from IPython.display import display
    from odin_console import EdgeBench
    st = M._state().get("edge") or {}
    z, p = _edge_profile(M)
    a, z0, b_fit, c0 = _edge_fit(z, p)
    rec = reconstruction(M)
    yy = (spot(M) or {}).get("y", M.truth["y1"])
    h = rec.horizontal(yy)
    ext = _ext()
    nz, nx = h.shape
    xc = np.linspace(ext[0], ext[1], nx)
    zc = np.linspace(ext[2], ext[3], nz)
    cx = (xc > 2.9) & (xc < 4.9)
    cz = np.abs(zc) < 1.25
    crop = h[np.ix_(cz, cx)]
    vmax = 1.6 * (a + c0)
    img = dict(nx=int(cx.sum()), nz=int(cz.sum()), x0=float(xc[cx][0]), x1=float(xc[cx][-1]), z0=float(zc[cz][0]),
               z1=float(zc[cz][-1]),
               data=base64.b64encode((np.clip(crop / vmax, 0, 1) * 255).astype(np.uint8).tobytes()).decode())
    # the whole slice, small, with the frame of the crop (her remark of 2026-12-14: say that panel 1 is the END of the
    # piece); and the noise of the air right of the face (Σ = 0 there: what shows is the noise of the reconstruction)
    k = max(1, nx // 160)
    hs = h[:nz // k * k, :nx // k * k].reshape(nz // k, k, nx // k, k).mean(axis=(1, 3))
    whole = dict(nx=int(hs.shape[1]), nz=int(hs.shape[0]), x0=float(ext[0]), x1=float(ext[1]), z0=float(ext[2]),
                 z1=float(ext[3]),
                 data=base64.b64encode((np.clip(hs / vmax, 0, 1) * 255).astype(np.uint8).tobytes()).decode())
    air = h[np.ix_(np.abs(zc) < 0.9, (xc > z0 + 0.25) & (xc < 4.85))]
    # step 2 of the bench: Σ of this slice in the band of the profile, row by row (the student takes the median over
    # more and more depths, her request of 2026-12-15: a step to do in each tab)
    bz, bx = np.abs(zc) <= 0.7, (xc >= 3.3) & (xc <= 4.7)
    rows = h[np.ix_(bz, bx)]
    order = np.argsort(np.abs(zc[bz]), kind="stable")          # the rows from the middle of the piece outward
    # and the same band in the 15 slices around this height (as _edge_profile: y ± 0.4 mm), the nearest first: the
    # slider takes more depths and more heights at each stop (her request of 2026-12-16: progressive, said at each step)
    offs = sorted(np.linspace(-0.4, 0.4, 15), key=lambda v: (abs(v), v))
    stack = []
    for dy in offs:
        hh = h if abs(dy) < 1e-9 else rec.horizontal(yy + dy)
        stack.append([[round(float(v), 3) for v in r] for r in hh[np.ix_(bz, bx)][order]])
    band_rows = dict(x=[round(float(v), 4) for v in xc[bx]], z=[round(float(v), 4) for v in zc[bz][order]],
                     rows=[[round(float(v), 3) for v in r] for r in rows[order]], stack=stack,
                     dy=[round(float(v), 3) for v in offs], y=round(float(yy), 3))
    wd = EdgeBench(ctx=dict(mods=mod_refs(M), z=[float(v) for v in z], p=[float(v) for v in p], a=float(a), c=float(c0), z0=float(z0), img=img,
                            band=[3.3, 4.7, -0.7, 0.7], whole=whole, air_sd=float(np.std(air)), band_rows=band_rows,
                            half_width=float(M.spec["scene"]["bodies"][0]["shape"]["size"][0]) / 2),
                   b=float(st.get("b", 200.0)), d=float(st.get("d", 0.3)))

    def keep(_=None):
        M._save_state(edge=dict(b=wd.b, d=wd.d, keep=1 - 2 ** (-(wd.d / (wd.b / 1000)) ** 2)))

    wd.observe(keep, ["b", "d"])
    display(wd)
    return b_fit


def hardening_data(M):
    """The data of "Beam hardening, for neutrons" (module 3, X2; her remark of 2026-12-10: hard to answer without a
    graph): the spectrum the camera sees (natural mode) and Σ(λ) of the matrix and of the H-rich grain (NCrystal). Not
    the transmitted spectrum: that is the answer."""
    import matplotlib.pyplot as plt
    from odin_virtual import VirtualOdin
    probe = VirtualOdin(session="spectrum")
    probe.move(choppers=CHOPPERS, pinhole=0.01, diffuser="in", shutter="open")
    lam, w = probe.camera_spectrum()
    lam, w = np.asarray(lam, float), np.asarray(w, float)
    k = (lam >= 0.8) & (lam <= 9.5)
    lams = np.linspace(1, 9, 33)
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 3.6))
    a.plot(lam[k], w[k] / w[k].max(), color="#2E7BC4")
    a.set(xlabel="wavelength λ (Å)", ylabel="neutrons seen by the camera (relative)", title="The beam of ODIN, before the rock")
    b.plot(lams, _sigma_of(M, "matrix", lams), color="#8C6A4A", label="the matrix")
    b.plot(lams, _sigma_of(M, "H-rich region 1", lams), color="#C2410C", label="an H-rich grain")
    b.set(xlabel="wavelength λ (Å)", ylabel="Σ (cm⁻¹)", title="How much the rock removes, at each wavelength", ylim=(0, None))
    b.legend(frameon=False)
    plt.tight_layout()
    # shown now, not at the end of the cell (her remark of 2026-12-14: with plt.show() the inline backend put the
    # figure after X3, at the very end of module 3)
    from IPython.display import display
    display(fig)
    plt.close(fig)


# the dry suspect of the color test (her decision of 2026-12-11): a grain of salt, halite. Salt has been found inside
# Martian meteorites (the nakhlites); its chlorine absorbs neutrons (33.5 b at 1.8 Å), in proportion to λ: in the
# spectrum of the camera a grain of salt is 3.4 times as dark as the matrix (an H-rich grain 4.8), without hydrogen
SALT = "NaCl_sg225_SodiumChloride.ncmat"


def _sigma_of(M, name, lams):
    import NCrystal as NC
    import sample_library as sl
    cfg = WATER if name == "water" else SALT if name == "salt" else sl.material_cfgs(M.spec)[name]
    m = NC.load(cfg)
    n = m.info.getNumberDensity()
    return np.array([(m.scatter.xsect(wl=float(L)) + m.absorption.xsect(wl=float(L))) * n for L in lams])


SUSPECT_D_H = 0.12      # mm: the grain of hydrogen of the explanation (the thinnest size of the largest H-rich grain)


def suspects_ctx(M):
    """Σ(λ) of the matrix, an H-rich grain and a grain of salt, scattering and absorption apart (NCrystal), every
    0.1 Å from 1 to 8 Å: the data of odin_console.SuspectsExplain."""
    import NCrystal as NC
    import sample_library as sl
    cf = sl.material_cfgs(M.spec)
    lam = np.round(np.arange(1.0, 8.001, 0.1), 2)
    ctx = dict(lam=[float(v) for v in lam], dH=SUSPECT_D_H)
    for k, cfg in (("matrix", cf["matrix"]), ("hydrogen", cf["H-rich region 1"]), ("salt", SALT)):
        m = NC.load(cfg)
        n = m.info.getNumberDensity()
        ctx[k] = dict(s=[round(m.scatter.xsect(wl=float(L)) * n, 4) for L in lam],
                      a=[round(m.absorption.xsect(wl=float(L)) * n, 4) for L in lam])
    return ctx


def suspects_kept(M, lam):
    """% of its darkness at 7 Å that each suspect keeps at lam (hydrogen of SUSPECT_D_H; salt as dark at 7 Å), as
    step 3 of the explanation shows it: {"hydrogen": %, "salt": %}."""
    c = suspects_ctx(M)
    L = np.array(c["lam"])
    S = {k: np.interp([lam, 7.0], L, np.add(c[k]["s"], c[k]["a"])) for k in ("matrix", "hydrogen", "salt")}
    d = {k: S[k] - S["matrix"] for k in ("hydrogen", "salt")}
    dH = SUSPECT_D_H
    dS = dH * d["hydrogen"][1] / d["salt"][1]
    dark = lambda k, i, t: 1 - np.exp(-d[k][i] * t / 10)
    return {"hydrogen": 100 * dark("hydrogen", 0, dH) / dark("hydrogen", 1, dH),
            "salt": 100 * dark("salt", 0, dS) / dark("salt", 1, dS)}


def suspects_explain(M):
    """The two suspects of the color test, step by step (her remark of 2026-12-11 on part 3 of module 4: too much
    text, unclear why one goes from one figure to the other and why the rescaling): odin_console.SuspectsExplain."""
    import odin_console
    from IPython.display import display
    display(odin_console.SuspectsExplain(ctx=suspects_ctx(M)))


COLOR_EDGES = np.arange(1.0, 8.01, 0.5)
COLOR_BANDS = [(0, 2), (2, 4), (4, 7), (7, 10), (10, 14)]      # the slices of 0.5 Å grouped: 1-2, 2-3, 3-4.5, 4.5-6, 6-8 Å


def color_lab(M):
    """The color test (her request of 2026-12-11: a room like the control room, Maja saying which settings to choose,
    the images filling up, then the analysis shown explicitly): odin_console.ColorRoom. Python takes the two
    wavelength-resolved images (Timepix3 in histogram mode, the rock and the open beam) and analyses them: the grain
    (the pixels of a box around the measure darker than the rock around) against a ring of rock around it, in five
    bands of wavelength, beside what a grain of each suspect would give (NCrystal ΔΣ(λ), scaled to fit at best)."""
    import base64
    import h5py
    from IPython.display import display
    from odin_console import ColorRoom
    st = M._state().get("color") or {}
    lc = 0.5 * (COLOR_EDGES[1:] + COLOR_EDGES[:-1])
    lb = np.array([lc[a:b].mean() for a, b in COLOR_BANDS])
    lf = np.linspace(1.0, 8.0, 71)
    sm_b, sm_f = _sigma_of(M, "matrix", lb), _sigma_of(M, "matrix", lf)
    SUS = (("hydrogen", "if it holds hydrogen", "H-rich region 1", "#4FA3E0"),
           ("salt", "if it is a dry grain of salt", "salt", "#C9C9C9"))
    shapes = {k: (_sigma_of(M, mat, lb) - sm_b, _sigma_of(M, mat, lf) - sm_f) for k, _, mat, _ in SUS}

    def analyse(files):
        cube = []
        for f in files:
            with h5py.File(os.path.join(M.folder, f)) as h:
                cube.append(h["entry/instrument/camera/data"][()].astype(float))
        S, O = cube
        n = S.shape[2]
        px = 14.08 / n
        sp = where()
        # the grain on the camera, the rock turned by `angle` (her request of 2026-12-16: the angle chosen so that
        # nothing lies in front of or behind the grain): u = x cos(a) + z sin(a), as the reconstruction projects
        a = np.radians(float(st.get("angle", 0.0)))
        u = sp["x"] * np.cos(a) + sp.get("z", 0.0) * np.sin(a)
        ix = int(round(u / px + n / 2 - 0.5))
        iy = int(round(sp["y"] / px + S.shape[1] / 2 - 0.5))
        hb, hr = max(1, round(0.33 / px)), max(3, round(0.8 / px))        # the box (±0.33 mm), the ring (±0.8 mm)
        Sg = np.array([S[a:b].sum(0) for a, b in COLOR_BANDS])
        Og = np.array([O[a:b].sum(0) for a, b in COLOR_BANDS])
        # round regions, as the cards of the tomography (her request of 2026-12-15): the grain is looked for in a disk
        # of 0.4 mm around the spot (a card can sit a pixel or two off its grain: 0.33 mm lost it), the rock of
        # reference is a ring from 0.45 to 0.85 mm (distances between the centers of the pixels)
        R_GRAIN, R_IN, R_OUT = 0.4, 0.45, 0.85
        yy, xx = np.mgrid[0:S.shape[1], 0:n]
        dist = np.hypot(xx - ix, yy - iy) * px
        disk = dist <= R_GRAIN
        Tall = S.sum(0) / np.maximum(O.sum(0), 1)
        rmask = (dist >= R_IN) & (dist <= R_OUT)
        ref = float(np.median(Tall[rmask]))
        mask = disk & (Tall < 0.985 * ref)
        if mask.sum() < 3:
            vals = np.sort(Tall[disk].ravel())
            mask = disk & (Tall <= vals[2])
        Tg = Sg[:, mask].sum(1) / Og[:, mask].sum(1)
        Tr = Sg[:, rmask].sum(1) / Og[:, rmask].sum(1)
        c = 100 * (1 - Tg / Tr)
        err = 100 * np.sqrt(1 / Sg[:, mask].sum(1) + 1 / Og[:, mask].sum(1))
        fits = {}
        for key, label, mat, col in SUS:
            d_b, d_f = shapes[key]
            k = float(np.sum(c * d_b / err ** 2) / np.sum(d_b ** 2 / err ** 2))
            fits[key] = dict(label=label, color=col, k=k, d_b=[float(v) for v in d_b], d_f=[float(v) for v in d_f],
                             chi=float(np.mean(((c - k * d_b) / err) ** 2)))
        # what the cursor of panel C reads on each curve at 1.8 and 5 Å (Q5 "Why it works", her request of 2026-12-11:
        # to answer by measuring on the figure)
        two = np.array([1.8, 5.0])
        read = {key: [round(fits[key]["k"] * float(v), 3) for v in _sigma_of(M, mat, two) - _sigma_of(M, "matrix", two)]
                for key, _, mat, _ in SUS}
        st.update(files=files, read=read)
        M._save_state(color=dict(st, files=files, read=read,
                                 misfit={SUS[0][1]: round(fits["hydrogen"]["chi"], 2),
                                         SUS[1][1]: round(fits["salt"]["chi"], 2)}))
        f32 = lambda a: base64.b64encode(np.asarray(a, "<f4").tobytes()).decode()
        Tb = Sg / np.maximum(Og, 1)
        Tb /= np.array([np.median(Tb[k][rmask]) for k in range(len(COLOR_BANDS))])[:, None, None]
        return dict(n=n, px=px, bands=[[float(COLOR_EDGES[a]), float(COLOR_EDGES[b])] for a, b in COLOR_BANDS],
                    T=f32(Tb), sumS=f32(S.sum(0)), sumO=f32(O.sum(0)), spec_S=[float(v) for v in S.sum((1, 2))],
                    spec_O=[float(v) for v in O.sum((1, 2))], edges=[float(v) for v in COLOR_EDGES],
                    ix=ix, iy=iy, hb=hb, hr=hr, rg=R_GRAIN / px, r1=R_IN / px, r2=R_OUT / px, mask=[int(v) for v in np.flatnonzero(mask)],
                    lb=[float(v) for v in lb], c=[float(v) for v in c], err=[float(v) for v in err],
                    lf=[float(v) for v in lf], fits=fits, grain=dict(x=float(sp["x"]), y=float(sp["y"])),
                    # the card tested (its slice of the tomography, its Σ) and the thickness crossed by the beam: the
                    # page says why a bright spot of the tomography is a faint shadow here (her question of 2026-12-16)
                    card=dict(png=sp.get("png", "") or _slice_png(M, sp), label=sp.get("label", ""),
                              sigma=float(sp.get("sigma", 0.0)), matrix=float(sp.get("matrix", 0.0))),
                    thick_mm=float(los["angles"][_angle_index(los, st.get("angle", 0.0))]["path"]) if los else
                    float(M.truth["thickness_mm"]), angle=float(st.get("angle", 0.0)))

    # the grain to test: one of the cards (her request of 2026-12-11: choose the spot with the largest ratio), else
    # the grain of Q2 of the tomography
    cards = _cards(M)

    # by default the card of the largest ratio, the clearest grain (her decision of 2026-12-14)
    if st.get("pick") is None and cards:
        st["pick"] = int(np.argmax([c["sigma"] / c["matrix"] for c in cards]))

    def where():
        k = st.get("pick")
        if k is not None and 0 <= k < len(cards):
            return cards[k]
        return spot(M) or dict(x=M.truth["x1"], y=M.truth["y1"])

    s = the_setup(M)
    char = CHARACTERS.get("Maja") or {}
    los = _line_of_sight(M, where())
    try:
        rate = _color_rate(M, s)
    except Exception:                              # noqa: BLE001 (Maja then gives no number)
        rate = None
    wd = ColorRoom(ctx=dict(maja=dict(face=char.get("face", ""), color=char.get("color", "#C97A3A")), los=los, los_angles=LOS_ANGLES,
                            angle=float(st.get("angle", 0.0)),
                            px_setup=int(s["px"]), grain_mm=0.3, rate=rate,
                            cards=[dict(x=c["x"], y=c["y"], z=c.get("z", 0), ratio=round(c["sigma"] / c["matrix"], 2),
                                        png=c.get("png", ""), label=c.get("label", ""), who=c.get("who", ""),
                                        slice=c.get("png", "") or _slice_png(M, c),    # shown beside the cards
                                        half=0.4 if c.get("png") else 0.5,             # its half width (mm)
                                        vslice=_vslice_png(M, c, 0.4 if c.get("png") else 0.5))   # seen from the front
                                   for c in cards],
                            pick=st.get("pick")))
    files = st.get("files")
    if files and all(os.path.isfile(os.path.join(M.folder, f)) for f in files):
        try:
            wd.data = dict(analyse(files), replay=False)
        except Exception as e:                     # noqa: BLE001
            wd.status = f"Your earlier images could not be read: {e}"

    def on_request(change):
        nonlocal los
        r = change["new"] or {}
        if r.get("kind") == "pick":
            st["pick"] = int(r["i"])
            M._save_state(color=dict(st))
            los = _line_of_sight(M, where())                           # the line of sight of the new grain
            wd.ctx = dict(wd.ctx, los=los)
            fs = st.get("files")
            if fs and all(os.path.isfile(os.path.join(M.folder, f)) for f in fs):
                wd.data = dict(analyse(fs), replay=False)
            return
        if r.get("kind") != "take" or wd.busy:
            return
        wd.busy = True
        odin = M.instrument
        got = []
        try:
            ang = float(r.get("angle", 0.0))
            for kind, sx in (("meteorite", 0.0), ("open beam", 0.5)):
                wd.status = f"Counting the {kind}..."
                odin.move(sample=M.sample, choppers=CHOPPERS, pinhole=s["D"], diffuser="in", shutter="open",
                          stage_x=sx, stage_rot=ang if kind == "meteorite" else 0.0, detector_distance=s["l_mm"] / 1000)
                f = odin.tof_image(float(r["t"]), title=f"color {kind}", pixels=int(r["px"]),
                                   lam_range=(float(COLOR_EDGES[0]), float(COLOR_EDGES[-1])), lam_bin=0.5)
                got.append(os.path.basename(f))
            wd.status = ""
            st["angle"] = ang
            wd.data = dict(analyse(got), replay=True, t=float(r["t"]))
        except Exception as e:                     # noqa: BLE001
            wd.status = f"Not taken: {e}"
        finally:
            odin.move(detector_distance=DET_DIST_M, stage_rot=0.0)
            wd.busy = False

    wd.observe(on_request, "request")
    display(wd)


_RATE = {}


def _color_rate(M, s):
    """Counts of the open beam per pixel (128 pixels) and second in each band of COLOR_BANDS, at the power of the
    source now (her request of 2026-12-16: Maja's error was computed with 420 neutrons per pixel and hour, 150 times
    too few). Counted by a probe of 60 s, no file written, kept while the page is open."""
    from odin_virtual import VirtualOdin
    p = float(M.instrument.power_mw)
    key = (round(p, 3), round(float(s["D"]), 3), round(float(s["l_mm"]), 1))
    if key not in _RATE:
        probe = VirtualOdin(session="color rate")
        probe.power_mw = p
        probe.move(sample=M.sample, choppers=CHOPPERS, pinhole=s["D"], diffuser="in", shutter="open", stage_x=0.5,
                   stage_rot=0.0, detector_distance=s["l_mm"] / 1000)
        probe.tof_image(60.0, write=False, pixels=128, lam_range=(float(COLOR_EDGES[0]), float(COLOR_EDGES[-1])),
                        lam_bin=0.5)
        cube = probe.last_cube.astype(float)
        c = cube.shape[1] // 2
        mid = cube[:, c - 16:c + 16, c - 16:c + 16].mean(axis=(1, 2)) / 60.0
        _RATE[key] = [float(mid[a:b].sum()) for a, b in COLOR_BANDS]
    return _RATE[key]


LOS_ANGLES = [int(a) for a in ANGLES]      # every angle of the tomography (her request of 2026-12-16), not every 15°


def _angle_index(los, angle):
    return int(np.argmin([abs(e["a"] - float(angle)) for e in los["angles"]]))


def _line_of_sight(M, sp):
    """What the beam crosses on its way through the grain, for each angle of the rock (her request of 2026-12-16: a
    radiograph adds everything on the line; with the tomography, choose an angle where the grain is alone). From the
    student's tomography: the slice at the height of the grain, and for each angle the line through the grain, the
    other grains on it (Σ of the slice, averaged over 3 rows and smoothed over 2 voxels, more than 1.3 or less than 0.4
    times the matrix over at least 0.08 mm, beyond 0.15 mm of the grain) and the length of rock crossed. None without
    a tomography. Tuned against the true grains of the piece on a tomography of 90 angles (2026-12-16, 5 cards x 12
    angles): the right verdict 46 times in 60, 6 hydrogen-bearing grains missed (smaller than the pixel), 8 false
    alarms, every card alone at some angle."""
    import base64
    from scipy.ndimage import gaussian_filter, map_coordinates
    try:
        rec = reconstruction(M)
    except ValueError:
        return None
    x, y, z = float(sp["x"]), float(sp["y"]), float(sp.get("z", 0.0))
    h = rec.horizontal(y)
    hs = gaussian_filter(np.mean([h] + [rec.horizontal(y + dy) for dy in (-rec.pixel, rec.pixel)], axis=0), 2.0)
    ext = _ext()
    nz, nx = h.shape
    w, _, th = (float(v) for v in M.spec["scene"]["bodies"][0]["shape"]["size"])
    inside = lambda px_, pz_: (np.abs(px_) <= w / 2) & (np.abs(pz_) <= th / 2)
    mat = float(np.median(h[np.ix_(np.abs(np.linspace(ext[2], ext[3], nz)) < th / 2 - 0.2,
                                   np.abs(np.linspace(ext[0], ext[1], nx)) < w / 2 - 0.2)]))
    step = rec.pixel / 2
    t = np.arange(-w, w + step, step)
    out = []
    for a_deg in LOS_ANGLES:
        a = np.radians(a_deg)
        lx, lz = x - t * np.sin(a), z + t * np.cos(a)        # the beam: u = x cos a + z sin a stays the same
        ok = inside(lx, lz)
        ci = (lx - ext[0]) / (ext[1] - ext[0]) * (nx - 1)
        cj = (lz - ext[2]) / (ext[3] - ext[2]) * (nz - 1)
        v = map_coordinates(hs, [cj, ci], order=1, mode="nearest") / mat
        odd = ok & (np.abs(t) > 0.15) & ((v > 1.3) | (v < 0.4))
        segs, k = [], 0
        while k < len(t):
            if odd[k]:
                j = k
                while j + 1 < len(t) and odd[j + 1]:
                    j += 1
                if (j - k + 1) * step >= 0.08:                 # a grain, not one noisy voxel
                    segs.append([round(float(lx[k]), 3), round(float(lz[k]), 3), round(float(lx[j]), 3), round(float(lz[j]), 3),
                                 "bright" if v[k:j + 1].mean() > 1 else "dark"])
                k = j + 1
            else:
                k += 1
        enter = t[ok]
        out.append(dict(a=a_deg, path=round(float((enter.max() - enter.min()) if ok.any() else 0.0), 2), segs=segs,
                        line=[round(float(lx[ok][0]), 3), round(float(lz[ok][0]), 3), round(float(lx[ok][-1]), 3),
                              round(float(lz[ok][-1]), 3)] if ok.any() else None))
    # the slice, the whole piece, Σ / matrix from 0 to 3 in 8 bits
    k = max(1, nx // 220)
    hsub = h[:nz // k * k, :nx // k * k].reshape(nz // k, k, nx // k, k).mean(axis=(1, 3))
    img = dict(nx=int(hsub.shape[1]), nz=int(hsub.shape[0]), x0=float(ext[0]), x1=float(ext[1]), z0=float(ext[2]),
               z1=float(ext[3]), data=base64.b64encode((np.clip(hsub / mat / 3, 0, 1) * 255).astype(np.uint8).tobytes()).decode())
    return dict(img=img, x=x, z=z, w=w, th=th, angles=out)


def color_contrast(M, lam, d_mm=0.3, name="H-rich region 1"):
    """% by which a grain of d_mm of `name` lowers T against the matrix at wavelength lam (NCrystal)."""
    ds = _sigma_of(M, name, [lam])[0] - _sigma_of(M, "matrix", [lam])[0]
    return 100 * (1 - np.exp(-ds * d_mm / 10))


# --------------------------------------------------------------------------- module 5: how much water, and how sure?
def best_card(M):
    """The card chosen in the mixer of module 5 (her request of 2026-12-11), else the brightest card, else the spot."""
    c = water_pick(M)
    if c:
        return c
    cs = _cards(M)
    if cs:
        return max(cs, key=lambda c: c["sigma"] / c["matrix"])
    return spot(M)


def water_pct(M, sigma):
    t = M.truth
    return 100 * (sigma - t["sigma_clast"]) / t["sigma_water"] / 3


def mixer(M):
    """The mixer: the dry clast plus a fraction f of its volume filled with water; the bar of Σ grows with f, beside
    the Σ of the student's grain; he finds the f that matches."""
    import ipywidgets as w
    from IPython.display import display
    t = M.truth
    c = best_card(M)
    f = w.FloatSlider(value=float(M._state().get("mixer") or 0.0), min=0, max=0.6, step=0.005, description="f (water)",
                      readout_format=".3f", continuous_update=True, layout=w.Layout(width="520px"))
    out = w.HTML()

    def draw(_=None):
        M._save_state(mixer=f.value)
        s_mix = t["sigma_clast"] + f.value * t["sigma_water"]
        tgt = c["sigma"] if c else None
        X = lambda v: 30 + v / 3.5 * 820
        svg = ["<svg viewBox='0 0 900 150' style='width:100%;max-width:900px;background:var(--w-bg);border:1px solid var(--w-line);border-radius:14px'>"]
        for v in np.arange(0, 3.6, 0.5):
            svg.append(f"<line x1='{X(v)}' x2='{X(v)}' y1='40' y2='100' stroke='var(--w-grid)'/><text x='{X(v)}' y='118' "
                       f"fill='var(--w-muted)' font-size='11' text-anchor='middle'>{v:g}</text>")
        svg.append(f"<rect x='{X(0)}' y='50' width='{X(t['sigma_clast']) - X(0)}' height='34' fill='#9C7A5A'/>"
                   f"<rect x='{X(t['sigma_clast'])}' y='50' width='{X(s_mix) - X(t['sigma_clast'])}' height='34' "
                   "fill='var(--w-blue)'/>"
                   f"<text x='{X(0) + 4}' y='42' fill='var(--w-matrix)' font-size='12'>dry clast, 1.27 × the matrix: "
                   f"{t['sigma_clast']:.2f}</text>"
                   f"<text x='{X(t['sigma_clast']) + 4}' y='100' fill='var(--w-blue2)' font-size='12'>+ water filling "
                   f"{100 * f.value:.1f} % of the volume</text>")
        if tgt:
            svg.append(f"<line x1='{X(tgt)}' x2='{X(tgt)}' y1='26' y2='104' stroke='var(--w-hl)' stroke-width='3'/>"
                       f"<text x='{X(tgt)}' y='20' fill='var(--w-hl)' font-size='12' text-anchor='middle'>your grain "
                       f"{tgt:.2f}</text>")
        svg.append(f"<text x='450' y='142' fill='var(--w-text2)' font-size='12' text-anchor='middle'>Σ (cm⁻¹) in ODIN's beam: "
                   f"the mixture gives {s_mix:.2f}</text></svg>")
        ok = tgt is not None and abs(s_mix - tgt) < 0.03
        out.value = LAB_CSS + "".join(svg) + (
            f"<div class='cl-say' style='margin-top:6px'>Matched: Σ = Σ_clast + f × Σ_water = {t['sigma_clast']:.2f} + {f.value:.3f} × "
            f"{t['sigma_water']:.2f} = {s_mix:.2f} cm⁻¹. The parts of a mixture add up, each weighted by its share of "
            "the volume: <b>f = (Σ_grain − Σ_clast) / Σ_water</b>. By mass: <b>f × ρ_water / ρ_matrix</b> = "
            f"{100 * f.value:.1f} % × 1.0 / 3.0 = <b>{100 * f.value / 3:.1f} %</b> (ρ_water = 1.0 g/cm³, ρ_matrix = 3.0 g/cm³).</div>" if ok else "")

    f.observe(draw, "value")
    display(w.VBox([f, out]))
    draw()


def water_cards(M):
    """The cards for module 5: the student's, else Maja's (saved), else Maja's made now. Returns (cards, Maja's?)."""
    cs = _cards(M)
    if not cs or not _maja_current(cs):
        cs = maja_cards(M)
        M._save_state(cards=cs)
    return cs, all(c.get("who") == "Maja" for c in cs)


def water_lab(M):
    """From Σ to water, by hand (her request of 2026-12-11): odin_console.WaterMixer. The student picks a card, types
    its Σ, fills a block of the dry clast with water until its Σ meets it; the mass is left to him (Q1)."""
    from IPython.display import display
    from odin_console import WaterMixer
    t = M.truth
    cs, theirs = water_cards(M)
    char = CHARACTERS.get("Maja") or {}
    wd = WaterMixer(ctx=dict(maja=dict(face=char.get("face", ""), color=char.get("color", "#C97A3A")),
                             cards=[dict(x=c["x"], y=c["y"], z=c.get("z", 0.0), sigma=float(c["sigma"]),
                                         matrix=float(c["matrix"]), png=c.get("png", ""), label=c.get("label", ""))
                                    for c in cs],
                             maja_cards=theirs, sigma_clast=float(t["sigma_clast"]), sigma_water=float(t["sigma_water"]),
                             sigma_matrix=float(t["sigma_matrix"])),
                    state=dict(M._state().get("water") or {}))
    def saved(ch):
        old = (ch["old"] or {}).get("pick")
        M._save_state(water=dict(ch["new"]))
        if (ch["new"] or {}).get("pick") != old:
            for fn in list(_ON_PICK.values()):
                fn()
    wd.observe(saved, "state")
    display(wd)


# What waits for the card of the mixer (her remark of 2026-12-14: Q1 of module 5 "disappeared": its cell ran before a
# card was picked, said "pick one above first", and never came back when one was). Keyed by the cell.
_ON_PICK = {}


def after_pick(M, key, fn, text):
    """Show text until a card is picked in the mixer, then fn(card) in its place; again when the card changes."""
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    out = w.Output()
    display(out)

    def show():
        c = water_pick(M)
        # no out.clear_output(): into() replaces the outputs, and clear_output fails while the cell itself is
        # captured (the first run, in the cell: "no attribute 'set_parent'", her page of 2026-12-15)
        with into(out):
            if c is None:
                display(w.HTML(f"<div class='tw-note'><i>{text}</i></div>"))
            else:
                fn(c)
    _ON_PICK[key] = show
    show()


def water_pick(M):
    """The card chosen in the mixer, or None."""
    st = M._state().get("water") or {}
    cs = _cards(M)
    k = st.get("pick")
    return cs[k] if k is not None and 0 <= k < len(cs) else None


def limits_compare(M):
    """Before Q5 of module 5: what limits the result (her question of 2026-12-14; her request of 2026-12-17: a bench
    where the student does things, in place of a Compare button, with the final error computed). odin_limits.js gets
    the water by mass of the card (Q1) and corrected for the blur (Q2), and the noise of one measurement in points of
    water (Q4, σ/√N, and × 2 for the voxels linked by the filter and the blur); it draws new measurements itself."""
    from IPython.display import display
    import odin_console as oc
    import odin_radiography as tomo
    t = M.truth

    def ctx():
        c = best_card(M)
        sd = M._state().get("noise_sigma")
        if not c or not sd:
            return dict(ok=False, why="First your card (part 1) and at least 2 points of matrix on the bench above "
                                      "(Q4): the bench starts from your numbers.")
        nvox = 4 / 3 * np.pi * (0.06 / tomo.pixel_mm(rec_n(M))) ** 3
        nz = 100 * float(sd) / np.sqrt(nvox) / t["sigma_water"] / 3.0
        return dict(ok=True, w_card=float(water_pct(M, c["sigma"])), w_corr=float(water_pct(M, corrected_sigma(M))),
                    nz=float(nz), nz_real=float(2 * nz))

    lb = oc.LimitsBench(ctx=ctx())

    def on_req(_ch):
        lb.ctx = ctx()
    lb.observe(on_req, "request")
    display(lb)


def rec_n(M):
    """The number of pixels across a slice of the student's reconstruction."""
    rec = reconstruction(M)
    s = best_card(M) or {"y": M.truth["y1"]}
    return rec.horizontal(s["y"]).shape[1]


def noise_lab(M):
    """The error bar (her requests of 2026-12-11): the student adds points of matrix as cards he can remove (one voxel
    each, explorer cards="noise"); their scatter σ is the noise of a voxel. Then the radius of the ball of Measure Σ,
    dragged on the slice (odin_console.RadiusBench): σ/√N falls, but the ball spills over the matrix."""
    import ipywidgets as w
    from IPython.display import display
    from odin_console import RadiusBench
    rec = reconstruction(M)
    sd_now = lambda: (M._state().get("noise_sigma") or 0.0)
    c = best_card(M) or dict(x=M.truth["x1"], y=M.truth["y1"], z=M.truth["z1"])
    radii = np.array([0.02, 0.03, 0.04, 0.06, 0.08, 0.1, 0.13, 0.16, 0.2])
    vals = np.array([rec.value(c["x"], c["y"], c["z"], r) for r in radii])
    ang = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    mat = float(np.median([rec.value(c["x"] + d * np.cos(a), c["y"], float(np.clip(c["z"] + d * np.sin(a), -0.85, 0.85)),
                                     max(0.04, rec.pixel)) for d in (0.4, 0.6) for a in ang]))
    half = 0.3
    mm = rec.mm
    sx = np.where(np.abs(mm - c["x"]) <= half)[0]
    sz = np.where(np.abs(mm - c["z"]) <= half)[0]
    Xc, Zc = np.meshgrid(mm[sx], mm[sz])
    crop = rec._bp([rec._row(c["y"])], Xc.ravel(), Zc.ravel()).reshape(len(sz), len(sx))
    # the color scale up to the brightest voxels (her remark of 2026-12-17: at 2.0 the whole grain was saturated, every
    # pixel of it looked the same Σ); sent with the picture for its color bar and its axes
    vmax = float(np.ceil(2 * max(2.0, float(np.percentile(crop, 99.8)))) / 2)
    png = base64.b64encode(_png(crop, "magma", 0, vmax)).decode()
    rb = RadiusBench(ctx=dict(png=png, half=half, vmin=0.0, vmax=vmax, x0=float(c["x"]), z0=float(c.get("z", 0.0)),
                              pixel=float(rec.pixel), radii=[float(v) for v in radii],
                              vals=[float(v) for v in vals], matrix=mat),
                     r=float(M._state().get("radius") or 0.06), sd=sd_now() or None,
                     pts=[float(k["sigma"]) for k in (M._state().get("noise_cards") or [])])
    rb.observe(lambda ch: M._save_state(radius=float(ch["new"])), "r")

    def refresh():
        rb.sd = sd_now() or None
        rb.pts = [float(k["sigma"]) for k in (M._state().get("noise_cards") or [])]
    explorer(M, measure=False, keep=False, cards="noise", on_cards=refresh)
    display(rb)


def report_builder(M):
    """The report to the Mars team, assembled from pieces with the student's own numbers; checked piece by piece."""
    import ipywidgets as w
    from IPython.display import display
    t = M.truth
    c = best_card(M) or dict(x=t["x1"], y=t["y1"], z=t["z1"], sigma=t["sigma_h1"] * 0.8, matrix=t["sigma_matrix"])
    raw = water_pct(M, c["sigma"])
    corr = water_pct(M, corrected_sigma(M))
    # the student's own count (part 4), as Q8 (her remark of 2026-12-17: the report said 0.4 % and another ppm)
    ex = (M._state().get("phase") or {}).get("excess")
    ex = float(ex) if ex is not None else 0.4
    ppm = 1e4 * ex * corr / 100
    far = "front" if c["z"] > 0 else "back"
    slots = [
        ("Our brightest grain holds", [(f"at least {raw:.1f} %", True), (f"{3 * raw:.1f} %", False),
                                       (f"{raw / 3:.1f} %", False)], "of water by mass,"),
        ("a lower bound because", [("the blur of the tomography lowers Σ in a small grain", True),
                                   ("the noise lowers Σ", False), ("water evaporated in the beam", False)], ";"),
        ("corrected for the blur measured on the face of the piece, about", [(f"{corr:.0f} %", True),
                                                                              (f"{raw:.0f} %", False),
                                                                              (f"{3 * corr:.0f} %", False)], "."),
        ("The noise adds", [("much less than the blur: a fraction of a point", True),
                            ("more than the blur", False)], "."),
        (f"These grains fill {ex:.2f} % of the stone (your count), which gives it", [(f"{ppm:.0f} ppm", True), (f"{ppm / 100:.1f} ppm", False),
                                                                  (f"{100 * ppm:.0f} ppm", False)], "of water."),
        ("Drill at", [(f"x = {c['x']:.2f}, y = {c['y']:.2f} mm, {1 - abs(c['z']):.2f} mm under the "
                       f"{'back' if c['z'] > 0 else 'front'} face", True),
                      (f"x = {c['x']:.2f}, y = {c['y']:.2f} mm, {1 - abs(c['z']):.2f} mm under the {far} face", False),
                      (f"x = {c['z']:.2f}, y = {c['y']:.2f} mm, {1 - abs(c['x']):.2f} mm under the front face", False)],
         "."),
    ]
    rng = np.random.default_rng(3)
    dds = []
    for head, opts, tail in slots:
        o = list(opts)
        rng.shuffle(o)
        dds.append((head, w.Dropdown(options=[("choose...", None)] + [(a, a) for a, _ in o], value=None,
                                     layout=w.Layout(width="auto")), tail, {a for a, r in opts if r}))
    item = M.q._new("numbers", "The report to the Mars team: assemble it from your own numbers")
    check = w.Button(description="Send the report", button_style="success", icon="paper-plane",
                     layout=w.Layout(width="auto"))
    out = w.HTML()

    def on_check(_):
        marks = [d.value in good for _, d, _, good in dds]
        M.q._record(item, [d.value for _, d, _, _ in dds], all(marks))
        out.value = (maja_html("Accepted. A referee cannot shoot that down: a value, the direction of its error, its "
                               "size, and where to drill.", "The Mars team") if all(marks) else
                     maja_html(f"{sum(marks)} of {len(marks)} pieces hold. Look again at: "
                               + "; ".join(f"<i>{h}</i>" for (h, _, _, _), m in zip(dds, marks) if not m) + ".",
                               "The referee"))

    check.on_click(on_check)
    display(w.VBox([w.HBox([w.HTML(f"<b>{h}</b>&nbsp;"), d, w.HTML(f"&nbsp;{tl}")],
                           layout=w.Layout(flex_flow="row wrap", align_items="center"))
                    for h, d, tl, _ in dds] + [check, out]))


def open_box(M):
    """Open the box: the twin knows the truth. The student's values on one line of water (% by mass): measured with
    its error bar from the noise (part 3), corrected, the formula on the true Σ, the water put in the model; then
    what each step moved (her request of 2026-12-11: a visual, not a table)."""
    import ipywidgets as w
    from IPython.display import display
    t = M.truth
    btn = w.Button(description="Open the box", icon="unlock", button_style="warning",
                    layout=w.Layout(width="auto", align_self="flex-start"))
    out = w.HTML(layout=w.Layout(width="100%"))     # the whole width (her remark of 2026-12-14)

    def show(_=None):
        c = best_card(M)
        raw = water_pct(M, c["sigma"]) if c else None
        corr = water_pct(M, corrected_sigma(M))
        sd = M._state().get("noise_sigma")
        rec = reconstruction(M)
        nvox = 4 / 3 * np.pi * (0.06 / float(rec.pixel)) ** 3
        err = 100 * sd / np.sqrt(nvox) / t["sigma_water"] / 3 if sd else None
        form = 100 * t["water_mass_formula"]
        true = 100 * t["water_mass_true"]
        pts = [("your grain, measured", raw, err, "var(--w-matrix-l)", "a lower bound: the blur"),
               ("corrected for the blur", corr, None, "var(--w-blue)", "your best estimate (your edge)"),
               ("the formula on the true Σ", form, None, "var(--w-green)", "no blur, no noise: the mixture rule alone"),
               ("the water in the model", true, None, "var(--w-hl)", "what the twin holds")]
        vals = [v for _, v, _, _, _ in pts if v is not None]
        hi = max(vals) * 1.15 + 0.5
        X = lambda v: 40 + 800 * v / hi
        svg = ["<svg viewBox='0 0 880 250' style='width:100%;display:block;background:var(--w-bg);border:1px solid var(--w-line);border-radius:12px;"
               "font-family:system-ui'>"]
        for k in range(0, int(hi) + 1, max(1, int(hi // 8) or 1)):
            svg.append(f"<line x1='{X(k)}' x2='{X(k)}' y1='20' y2='205' stroke='var(--w-grid)'/>"
                       f"<text x='{X(k)}' y='222' fill='var(--w-text2)' font-size='12' text-anchor='middle'>{k}</text>")
        svg.append("<text x='440' y='243' fill='var(--w-muted)' font-size='13' text-anchor='middle'>water in the grain "
                   "(% by mass)</text>")
        for r, (lab, v, e, col, note) in enumerate(pts):
            y = 40 + 45 * r
            if v is None:
                svg.append(f"<text x='{X(0)}' y='{y + 4}' fill='var(--w-muted)' font-size='12'>{lab}: no card yet</text>")
                continue
            if e:
                svg.append(f"<rect x='{X(v - e)}' y='{y - 7}' width='{max(2, X(v + e) - X(v - e))}' height='14' "
                           f"fill='{col}' opacity='.3' rx='3'/>")
            # the labels on the side with room, so that none is cut at the right edge
            right = X(v) < 480
            tx, anc = (X(v) + 14, "start") if right else (X(v) - 14, "end")
            svg.append(f"<circle cx='{X(v)}' cy='{y}' r='8' fill='{col}' stroke='var(--w-plot)' stroke-width='2'/>"
                       f"<text x='{tx}' y='{y - 2}' text-anchor='{anc}' fill='{col}' font-size='13' font-weight='600'>"
                       f"{lab}: {v:.1f} %" + (f" ± {e:.1f}" if e else "") + f"</text><text x='{tx}' y='{y + 13}' "
                       f"text-anchor='{anc}' fill='var(--w-muted)' font-size='11'>{note}</text>")
        svg.append("</svg>")
        gap = (f"The blur moved your value by <b>{corr - raw:+.1f}</b> points; the noise, ± {err:.1f}. "
               if raw is not None and err else "")
        out.value = ("".join(svg) + f"<div style='margin-top:6px'>{gap}The mixture rule itself (a dry clast plus "
                     f"water) gives {form:.1f} % on the true Σ, against {true:.1f} % put in the model: the rest is the "
                     "rule (the clast is not exactly 1.27 times the matrix, the hydrogen is not exactly water).</div>"
                     + stone_box(M, corr, true))
        M._save_state(box_opened=True)

    btn.on_click(show)
    display(w.VBox([btn, out], layout=w.Layout(width="100%", align_items="stretch")))
    if M._state().get("box_opened"):
        show()


def stone_box(M, corr, true):
    """Open the box, the water of the stone (her question of 2026-12-17: why our ppm and Naver's differ): water of the
    stone = share of the volume × water by mass, the student's two factors against the twin's; what the voxels counted
    truly are (H-rich, the halo of the blur around them, elsewhere). The truth of a count is kept in the state."""
    ph = M._state().get("phase") or {}
    if ph.get("excess") is None:
        return ""
    k, thr, ex = str(ph.get("smooth", "0")), float(ph.get("thr", 1.5)), float(ph["excess"])
    key = f"{k}:{thr:.2f}"
    tr = (M._state().get("phase_truth") or {}).get(key)
    if not tr:
        try:
            tr = phase_truth(M, k, thr)
        except Exception:                        # noqa: BLE001 (no scene: the box keeps its first part)
            return ""
        M._save_state(phase_truth={key: tr})
    mine, theirs = 1e4 * ex * corr / 100, 1e4 * tr["true"] * true / 100
    row = lambda lab, a, b, u: (f"<tr><td style='padding:3px 14px 3px 0'>{lab}</td><td style='padding:3px 14px'><b>{a}</b>"
                                f"</td><td style='padding:3px 14px'>{b}</td><td style='padding:3px 0;color:var(--w-muted)'>{u}</td></tr>")
    tab = ("<table style='border-collapse:collapse;margin:6px 0;font-size:14px'><tr style='color:var(--w-muted)'><td></td>"
           "<td style='padding:3px 14px'>you</td><td style='padding:3px 14px'>the twin</td><td></td></tr>"
           + row("share of the volume (your count)", f"{ex:.2f} %", f"{tr['true']:.2f} %", f"× {ex / tr['true']:.2f}")
           + row("water by mass in the regions", f"{corr:.1f} %", f"{true:.1f} %", f"× {corr / true:.2f}")
           + row("water of the stone = share × water", f"{mine:.0f} ppm", f"{theirs:.0f} ppm", f"× {mine / theirs:.2f}")
           + "</table>")
    return ("<div style='margin-top:14px'><b>The water of the stone.</b> Naver et al. find 635 ppm in these regions; the "
            f"twin, built from their measurements, holds {theirs:.0f} ppm in the part of the piece you counted." + tab +
            f"Of the {ex:.2f} % you counted (above {thr:.2f}, smoothing {PHASE_SMOOTH[k][1]}): <b>{tr['hit']:.2f} %</b> "
            f"are truly H-rich voxels; <b>{tr['halo']:.2f} %</b> are voxels just around a region (within 2 voxels), lit "
            f"by the blur; {tr['other']:.2f} % elsewhere (false alarms, rings); and {100 - tr['found']:.0f} % of the "
            "H-rich voxels were missed, too faded. The same blur pushes your two factors apart: it lowers the water of "
            "a region (part 2) and makes the region look larger than it is (its halo is counted).</div>")


def blur_k(M):
    """(k, b in µm, where b comes from): what the center of a grain of 0.12 mm keeps of its excess with the blur b of
    the student's tomography (measured on the face of the piece in module 4, else fitted here)."""
    e = M._state().get("edge") or {}
    if e.get("b"):
        b_um, src = float(e["b"]), M.renumber("measured on the face of the piece in module 4")
    else:
        b_um, src = 1000 * edge_blur(M)[2], "the face of the piece in your tomography"
    return 1 - 2 ** (-(120 / b_um) ** 2), b_um, src


# --------------------------------------------------------------------------- module 5, part 2: objection 1, the blur
# Her request of 2026-12-15 (the old bench was only obvious moves): the student fits the voxels of his own grain
# with a ball of diameter d and excess ΔΣ, blurred by his b. Checked on her tomography (512 px, the card at
# (0.30, -4.98, -0.50), an H-rich region of 0.15 mm, true Σ 2.735 cm⁻¹ in ODIN's beam; scratchpad obj1c.py,
# 2026-12-15): the card (ball of 0.06 mm) reads 1.87, the central voxels about 2.4; the fit gives d = 0.155 mm,
# Σ = 2.36 with b = 60 µm, but 2.01 / 2.13 / 2.65 / 3.21 with b = 40 / 50 / 70 / 80 µm for a χ² that hardly changes
# (the voxels alone cannot tell a small rich grain from a larger poorer one: the blur measured on an edge decides);
# the sum of the excess ∫(Σ − Σ_matrix) dV over a ball of 0.15-0.20 mm is 0.0039-0.0043 mm³·cm⁻¹ (true: 0.0039) and
# stays so when the voxels are blurred 60 or 120 µm more (the center falls from 2.4 to 1.25): the blur moves the
# excess, it does not remove it.
GV_HALF, GV_FIT = 0.36, 0.25            # mm: half the block read around the grain; the radius of the voxels fitted
GV_EXTRA = (0, 30, 60, 90, 120)         # µm of blur added on purpose (the step "what the blur cannot change")
GV_R = np.round(np.arange(0.0, 0.3001, 0.01), 3)       # mm: radii of the sums of the excess
_GV = {}


def ball_blurred(r, d, b):
    """A ball of diameter d (mm), excess 1, blurred by an isotropic gaussian of FWHM b (mm), at the distance r (mm)
    from its center (exact: the convolution of a ball with a 3D gaussian)."""
    from scipy.special import erf
    s, R = b / 2.3548, d / 2
    r = np.maximum(np.asarray(r, float), 1e-6)
    return (0.5 * (erf((R - r) / (np.sqrt(2) * s)) + erf((R + r) / (np.sqrt(2) * s)))
            - s / r / np.sqrt(2 * np.pi) * (np.exp(-(r - R) ** 2 / (2 * s * s)) - np.exp(-(r + R) ** 2 / (2 * s * s))))


def grain_voxels(M):
    """The voxels around the student's grain (best_card): dict(pts=[(r mm, Σ)] within GV_FIT of its center, bg (the
    matrix around, median beyond 0.3 mm), sd (the noise of one voxel there), sums={µm added: [∫(Σ − bg) dV over
    a ball of radius GV_R, mm³·cm⁻¹]}, prof={µm added: [mean Σ in shells of 0.015 mm]}, center, pixel); None
    without a tomography or a card."""
    from scipy.ndimage import gaussian_filter
    c = best_card(M)
    try:
        rec = reconstruction(M)
    except ValueError:
        return None
    if not c:
        return None
    key = (id(rec), round(c["x"], 4), round(c["y"], 4), round(c["z"], 4))
    if key in _GV:
        return _GV[key]
    p = float(rec.pixel)
    ax = np.arange(-GV_HALF, GV_HALF + 1e-9, p)
    ny = int(np.ceil(GV_HALF / p))
    X, Z = np.meshgrid(c["x"] + ax, c["z"] + ax)
    row = rec._row(c["y"])
    V = np.array([rec._bp([min(rec.n - 1, max(0, row + k))], X.ravel(), Z.ravel()).reshape(X.shape)
                  for k in range(-ny, ny + 1)])
    I = np.stack(np.indices(V.shape), -1).astype(float)
    # the center: the brightest (smoothed) point within 0.1 mm of the card, then the centroid of its excess
    Vs = gaussian_filter(V, 1.0)
    c0 = (np.array(V.shape) - 1) / 2
    near = ((I - c0) ** 2).sum(-1) < (0.1 / p) ** 2
    j = np.array(np.unravel_index(np.where(near, Vs, -9).argmax(), V.shape), float)
    wgt = np.clip(Vs - (Vs[tuple(j.astype(int))] + np.median(V)) / 2, 0, None) * (((I - j) ** 2).sum(-1) < (0.1 / p) ** 2)
    cen = (I * wgt[..., None]).sum((0, 1, 2)) / max(wgt.sum(), 1e-9)
    R = p * np.sqrt(((I - cen) ** 2).sum(-1))
    far = R > 0.3
    bg, sd = float(np.median(V[far])), float(np.std(V[far]))
    m = R < GV_FIT
    out = dict(pts=[[round(float(a), 4), round(float(v), 3)] for a, v in zip(R[m], V[m])], bg=bg, sd=sd, pixel=p,
               sums={}, prof={}, shells=[round(float(x), 4) for x in np.arange(0.0075, 0.3, 0.015)])
    for eb in GV_EXTRA:
        W = gaussian_filter(V, eb / 1000 / 2.3548 / p) if eb else V
        out["sums"][eb] = [round(float((W[R < rr] - bg).sum() * p ** 3), 6) for rr in GV_R]
        out["prof"][eb] = [round(float(W[(R >= a - 0.0075) & (R < a + 0.0075)].mean()), 3) for a in out["shells"]]
    _GV.clear()
    _GV[key] = out
    return out


def grain_fit(gv, b_um):
    """The best ball (d mm, Σ cm⁻¹, χ²) for the voxels of grain_voxels, blurred by b (µm): ΔΣ is linear, so for each
    d the best amplitude is exact; d on a grid of 0.005 mm."""
    r = np.array([q[0] for q in gv["pts"]])
    y = np.array([q[1] for q in gv["pts"]]) - gv["bg"]
    best = None
    for d in np.arange(0.05, 0.2501, 0.005):
        f = ball_blurred(r, d, b_um / 1000)
        a = float((f * y).sum() / (f * f).sum())
        chi = float(((y - a * f) ** 2).sum() / gv["sd"] ** 2)
        if best is None or chi < best[2]:
            best = (float(d), gv["bg"] + a, chi)
    return best


def corrected_sigma(M):
    """Σ of the student's best grain corrected for the blur: the ball that fits the voxels of his grain, blurred by
    the b he measured on the edge (module 4); her request of 2026-12-15, in place of matrix + excess / k with a grain
    of 0.12 mm assumed. Without the voxels (no tomography), the old way."""
    t = M.truth
    c = best_card(M) or dict(sigma=t["sigma_h1"] * 0.8, matrix=t["sigma_matrix"])
    gv = grain_voxels(M) if best_card(M) else None
    if gv:
        return grain_fit(gv, blur_k(M)[1])[1]
    k = blur_k(M)[0]
    return c["matrix"] + (c["sigma"] - c["matrix"]) / k


def matrix_by_color(M):
    """Σ of the matrix in each slice of wavelength of the student's color images (module 4), or None: the rock pixels
    whose whole-band transmission is near the median (plain matrix, no clast, no edge), crossed over the thickness of
    the piece at 0°. Checked on her images (2026-12-11): 0.448 cm⁻¹ at 1.75 Å, 0.537 at 3.25 Å."""
    import h5py
    st = M._state().get("color") or {}
    files = st.get("files")
    if not files or not all(os.path.isfile(os.path.join(M.folder, f)) for f in files):
        return None
    cube = []
    for f in files:
        with h5py.File(os.path.join(M.folder, f)) as h:
            cube.append(h["entry/instrument/camera/data"][()].astype(float))
    S, O = cube
    Tall = S.sum(0) / np.maximum(O.sum(0), 1)
    rock = Tall < 0.97
    if rock.sum() < 50:
        return None
    m = rock & (np.abs(Tall - np.median(Tall[rock])) < 0.01)
    L = M.truth["thickness_mm"] / 10
    lam = 0.5 * (COLOR_EDGES[1:] + COLOR_EDGES[:-1])
    return [(float(l), float(-np.log(S[k][m].sum() / O[k][m].sum()) / L)) for k, l in enumerate(lam)]


def blur_bench(M):
    """Objection 1, the blur, and the comparison with the published values: odin_console.BlurBench, four tabs (her
    request of 2026-12-15, see odin_blur.js): the voxels of the grain (grain_voxels), its fit with a blurred ball and the
    same fit for other b, the sum of the excess that the blur cannot change, and Naver et al. like with like (their
    Σ are at 25 meV, 1.8 Å; the ratio grain / matrix of ODIN's whole pulse is another number)."""
    import ipywidgets as w
    from IPython.display import display
    from odin_console import BlurBench
    t = M.truth
    c = best_card(M)
    if not c:
        display(w.HTML(M.renumber("<i>Pick a card in the mixer of part 1 first.</i>")))
        return
    k, b_um, src = blur_k(M)
    lf = np.round(np.arange(1.0, 8.001, 0.1), 2)
    sm = _sigma_of(M, "matrix", lf)
    sh = _sigma_of(M, "H-rich region 1", lf)
    sm18, sh18 = (float(v[0]) for v in (_sigma_of(M, "matrix", [1.8]), _sigma_of(M, "H-rich region 1", [1.8])))
    meas = matrix_by_color(M)
    gv = grain_voxels(M) or {}
    vox = dict(pts=gv["pts"], bg=gv["bg"], sd=gv["sd"], pixel=gv["pixel"], shells=gv["shells"],
               prof={str(e): v for e, v in gv["prof"].items()}, sums={str(e): v for e, v in gv["sums"].items()},
               rgrid=[float(r) for r in GV_R], card=float(c["sigma"])) if gv else {}
    wd = BlurBench(ctx=dict(**vox, mods=mod_refs(M), sigma=float(c["sigma"]), matrix=float(c["matrix"]), k=k, b=b_um, d=0.12, b_src=src,
                            icon_h1=float(t["icon_h1"]), icon_matrix=float(t["icon_matrix"]),
                            sigma_matrix=float(t["sigma_matrix"]), lam_mean=float(t["lam_mean"]),
                            lam=[float(v) for v in lf], sig_matrix=[float(v) for v in sm],
                            ratio_18=sh18 / sm18, ratio_odin=float(t["ratio_true"]),
                            ratio=[float(a / b_) for a, b_ in zip(sh, sm)],
                            sigma_clast=float(t["sigma_clast"]), sigma_water=float(t["sigma_water"]),
                            module_edge=M.renumber("module 4"),
                            measured=meas, module_color=M.renumber("module 4")),
                   state=dict(M._state().get("blur") or {}))
    wd.observe(lambda ch: M._save_state(blur=dict(ch["new"])), "state")
    display(wd)


def whole_stone(M, q=None, qid=None):
    """Objection 3: the water the H-rich grains bring to the whole stone, set against Naver et al. (635 ppm in these
    regions, about 6000 ppm in the whole meteorite). Her remark of 2026-12-17 ("the student must compute it"): shown
    after the question qid of q, the grains' bar and number only once it is answered; the slider then lets the student
    try other counts."""
    import ipywidgets as w
    from IPython.display import display
    wc = water_pct(M, corrected_sigma(M)) / 100
    ph = M._state().get("phase") or {}
    f = w.FloatSlider(value=round(float(ph.get("excess", 0.4)), 2), min=0.0, max=2.0, step=0.01,
                      description="Volume (%)", readout_format=".2f", continuous_update=True,
                      layout=w.Layout(width="460px"))
    use = w.Button(description="Take my count", icon="arrow-down", layout=w.Layout(width="auto"))
    out = w.HTML()
    done = [q is None]

    def draw(_=None):
        ph = M._state().get("phase") or {}
        ppm = 1e6 * f.value / 100 * wc
        X = lambda v: 20 + v / 8000 * 840
        mine = ph.get("excess")
        f.disabled = use.disabled = not done[0]
        out.value = (f"<svg viewBox='0 0 880 110' style='width:100%;max-width:880px;background:var(--w-bg);border:1px solid var(--w-line);border-radius:12px'>"
                     f"<rect x='{X(0)}' y='34' width='{X(6000) - X(0)}' height='26' fill='var(--w-grid)'/>"
                     + (f"<rect x='{X(0)}' y='34' width='{X(ppm) - X(0)}' height='26' fill='var(--w-blue)'/>" if done[0] else "")
                     + f"<line x1='{X(635)}' x2='{X(635)}' y1='26' y2='68' stroke='var(--w-hl)' stroke-width='2'/>"
                     f"<text x='{X(635) + 4}' y='22' fill='var(--w-hl)' font-size='12'>Naver et al.: 635 ppm in these "
                     f"regions</text>"
                     f"<text x='{X(6000)}' y='84' fill='var(--w-text2)' font-size='12' text-anchor='end'>the whole meteorite: "
                     f"about 6000 ppm</text><text x='{X(0)}' y='84' fill='var(--w-blue2)' font-size='13'>"
                     + (f"your grains: <tspan font-weight='700'>{ppm:.0f} ppm</tspan>" if done[0] else
                        "your grains: answer the question above first")
                     + "</text>"
                     + (f"<text x='{X(0)}' y='102' fill='var(--w-muted)' font-size='11.5'>your count: "
                        f"{mine:.2f} % of the volume</text>" if mine is not None and done[0] else "")
                     + "</svg>"
                     + (f"<br>Water of the stone = share of the volume × water by mass in the grains = {f.value:.2f} % × "
                        f"{100 * wc:.1f} % = <b>{ppm:.0f} ppm</b> (the grains taken as dense as the rock). Move the "
                        "slider: what count would reach Naver et al.?" if done[0] else ""))

    def take(_=None):
        ph = M._state().get("phase") or {}
        if ph.get("excess") is not None:
            f.value = round(float(ph["excess"]), 2)
        draw()

    def reveal():
        done[0] = True
        take()

    f.observe(draw, "value")
    use.on_click(take)
    _AFTER_PHASE[:] = [draw]
    display(w.VBox([w.HBox([f, use]), out]))
    draw()
    if q is not None:
        q.when_done(qid, reveal)


def stone_ppm(M):
    """Q8 of module 5: the water the student's count brings to the whole stone (ppm by mass), from the excess counted in
    part 4 and the corrected water by mass (part 2)."""
    ph = M._state().get("phase") or {}
    if ph.get("excess") is None:
        raise ValueError("First count the H-rich voxels in part 4 (the threshold of the histogram): Q8 starts from "
                         "your count.")
    return 1e4 * float(ph["excess"]) * water_pct(M, corrected_sigma(M)) / 100


# --------------------------------------------------------------------------- module 5, part 4: how much is H-rich
# Her request of 2026-12-11 (module 5 lacked visuals where the student measures): the student measures the volume
# fraction of H-rich regions in his own tomography, by counting the voxels above a threshold and removing what the
# noise alone gives (the left side of the matrix peak folded to the right: noise is symmetric, the regions only add
# on the right). Checked on her tomography (512 px, 30 × 600 s, 2026-12-11, work/sttest/mkphase.py), for 0.475 %
# of H-rich regions truly in these voxels: no smoothing, 0.1 % whatever the threshold (noise 0.8 of the matrix per
# voxel); 1 voxel, 2.5 % at 1.5 down to 0.15 % at 3 (0.83 % at 2); 2 voxels, flat 0.56-0.58 % from 1.5 to 1.8, then
# 0.07 % at 2.5. The rings of the reconstruction around the axis are counted too.
PHASE_YS = np.linspace(-5.5, 5.5, 24)        # mm: the heights of the slices counted
PHASE_BOX = (3.5, 0.8)                       # mm: |x| and |z| of the voxels counted (inside the piece)
PHASE_BINS = np.round(np.arange(-2.0, 5.0001, 0.05), 3)
PHASE_SMOOTH = {"0": (0.0, "none"), "1": (1.0, "1 voxel"), "2": (2.0, "2 voxels")}
PHASE_SHOW = (1, 5, 9, 14, 18, 22)           # the slices shown (indices in PHASE_YS)


_PHASE_V = {}


def _phase_volumes(M):
    """The voxels of the slices counted, as ratios to the matrix (the median of all), for each smoothing (kept for the
    reconstruction: the box opened below reads them again)."""
    rec = reconstruction(M)
    if id(rec) not in _PHASE_V:
        _PHASE_V.clear()
        _PHASE_V[id(rec)] = _phase_volumes_make(rec)
    return _PHASE_V[id(rec)]


def phase_truth(M, k, thr):
    """What the twin knows of the student's count (open the box; her question of 2026-12-17: why our ppm and theirs
    differ): % of the voxels counted that are H-rich (true), around an H-rich region (within 2 voxels: the halo of the
    blur), elsewhere; the true H-rich share of these voxels; the share of the H-rich voxels found."""
    import sample_library as sl
    from scipy.ndimage import distance_transform_edt
    rec = reconstruction(M)
    mm = rec.mm
    kx = np.where(np.abs(mm) <= PHASE_BOX[0])[0]
    kz = np.where(np.abs(mm) <= PHASE_BOX[1])[0]
    X, Z = np.meshgrid(mm[kx], mm[kz])
    scene = sl.SceneSample(M.spec).scene if getattr(M, "spec", None) else sl.SceneSample(sl.load("odin")[M.sample]).scene
    P = np.array([(x, y, z) for y in PHASE_YS for z, x in zip(Z.ravel(), X.ravel())])
    isH = np.array([str(m or "").startswith("H-rich") for m in scene.material_at(P)]).reshape(len(PHASE_YS), *X.shape)
    V = _phase_volumes(M)[k]
    above = V > thr
    near = np.array([distance_transform_edt(~h) <= 2 for h in isH])
    n = V.size
    return dict(true=100 * isH.mean(), hit=100 * (above & isH).sum() / n, halo=100 * (above & ~isH & near).sum() / n,
                other=100 * (above & ~isH & ~near).sum() / n, found=100 * (above & isH).sum() / max(1, isH.sum()))


def _phase_volumes_make(rec):
    from scipy.ndimage import gaussian_filter
    mm = rec.mm
    kx = np.where(np.abs(mm) <= PHASE_BOX[0])[0]
    kz = np.where(np.abs(mm) <= PHASE_BOX[1])[0]
    X, Z = np.meshgrid(mm[kx], mm[kz])
    V = np.array([rec._bp([rec._row(y)], X.ravel(), Z.ravel()).reshape(len(kz), len(kx)) for y in PHASE_YS])
    out = {}
    for k, (s, _) in PHASE_SMOOTH.items():
        W = np.array([gaussian_filter(v, s) for v in V]) if s else V
        out[k] = W / np.median(W)
    return out


def phase_stats(h, thr):
    """above, noise alone, excess (% of the voxels) for a histogram on PHASE_BINS (as odin_phase.js)."""
    c = (PHASE_BINS[:-1] + PHASE_BINS[1:]) / 2
    d = PHASE_BINS[1] - PHASE_BINS[0]
    mode = c[int(np.argmax(h))]
    j = np.round((2 * mode - c - PHASE_BINS[0]) / d - 0.5).astype(int)
    mirror = np.where((j >= 0) & (j < len(h)), np.asarray(h)[np.clip(j, 0, len(h) - 1)], 0)
    sel = c > thr
    n = float(np.sum(h))
    a = float(np.sum(np.asarray(h)[sel]))
    m = float(np.sum(np.minimum(mirror, h)[sel]))
    return 100 * a / n, 100 * m / n, 100 * (a - m) / n


def phase_lab(M):
    """Part 4 of module 5: count the H-rich voxels of the student's slices (odin_phase.js); kept: threshold, smoothing,
    the excess (state "phase")."""
    import odin_console
    from IPython.display import HTML, display
    if len(tomography(M)) < 10:
        _wait_tomography(M, "phase", phase_lab, M.renumber("No tomography in your folder yet: this part fills itself as "
                                                             "soon as it is taken (module 3)."))
        return
    vols = _phase_volumes(M)
    vmax = 5.0
    smooth = {}
    hists = {}
    for k, W in vols.items():
        h, _ = np.histogram(W.ravel(), bins=PHASE_BINS)
        hists[k] = h
        sl_ = []
        for i in PHASE_SHOW:
            q = np.clip(255 * np.clip(W[i], 0, vmax) / vmax, 0, 255).astype(np.uint8)[::-1]
            sl_.append(dict(nx=int(q.shape[1]), ny=int(q.shape[0]), y=float(PHASE_YS[i]),
                            data=base64.b64encode(q.tobytes()).decode()))
        smooth[k] = dict(h=[int(x) for x in h], n=int(h.sum()), label=PHASE_SMOOTH[k][1], slices=sl_)
    _PHASE_H.clear()
    _PHASE_H.update(hists)
    st = dict(M._state().get("phase") or {})
    wd = odin_console.PhaseCounter(ctx=dict(bins=[float(b) for b in PHASE_BINS], smooth=smooth, vmax=vmax),
                                   thr=float(st.get("thr", 1.5)), smooth=str(st.get("smooth", "0")))

    def keep(_=None):
        a, m, ex = phase_stats(hists[wd.smooth], wd.thr)
        M._save_state(phase=dict(thr=wd.thr, smooth=wd.smooth, above=a, noise=m, excess=ex))
        for f in list(_AFTER_PHASE):
            f()

    wd.observe(keep, "thr")
    wd.observe(keep, "smooth")
    display(wd)


_AFTER_PHASE = []         # what follows the threshold (the whole stone, below)
_PHASE_H = {}             # the histograms of the last phase_lab, per smoothing


def phase_numbers(k="0", thr=1.5):
    """The student's own numbers for Q6 of module 5 (her remark of 2026-12-17: the question said "more than 10 %" where
    her slices gave 3.98 %): above, false alarms, excess (% of the voxels) at this threshold and smoothing, and the
    scatter of one voxel of matrix (the low side of the peak, in units of the matrix). None before phase_lab."""
    h = _PHASE_H.get(k)
    if h is None:
        return None
    a, m, ex = phase_stats(h, thr)
    c = (PHASE_BINS[:-1] + PHASE_BINS[1:]) / 2
    mode = c[int(np.argmax(h))]
    lo = c < mode
    sd = float(np.sqrt(np.sum(h[lo] * (c[lo] - mode) ** 2) / max(1, np.sum(h[lo]))))
    return dict(above=a, noise=m, excess=ex, sd=sd, mode=float(mode))


def phase_fall(k="2"):
    """For Q7 of module 5 (her remark of 2026-12-17: the numbers were Maja's, and the false alarms are gone well before
    2.5): on the student's histogram with this smoothing, the threshold t0 above which the false alarms are gone
    (< 0.01 % of the voxels), the excess there, at 2.5 and at 3. None before phase_lab or if never gone."""
    h = _PHASE_H.get(k)
    if h is None:
        return None
    for t in np.arange(1.1, 4.0, 0.05):
        if phase_stats(h, t)[1] < 0.01:
            t0 = float(np.round(t, 2))
            return dict(t0=t0, ex0=phase_stats(h, t0)[2], ex25=phase_stats(h, 2.5)[2], ex3=phase_stats(h, 3.0)[2])
    return None
