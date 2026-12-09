"""What the module pages of "What is hidden inside a Martian meteorite?" share at run time (module_page.Module.kit).

  * instrument(M): the virtual ODIN, writing in the student's proposal folder, the sample of the proposal mounted;
  * the files of the proposal: images(M, setup), tomography(M), reconstruction(M);
  * the catch-up measurements (NEEDS, have, make): what an earlier module measures, taken by Maja if missing;
  * truth(M): the true values of the sample mounted, from its description (the right answers of the questions);
  * panel(M), nicos_box(M), files_box(M): the measuring step and the logbook;
  * so_far_figure(M, module): the figure of the "So far" box of a module.
"""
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
# Naver et al. (2026), Table S2, at ICON (1.8 Å): the matrix, the clasts without and with hydrogen (cm⁻¹)
ICON = dict(matrix=0.45, clast_no_h=0.57, h_rich=1.9)
RHO_REGION = 3.0                    # g/cm³, the density of an H-rich region taken by the page (part "How much water")
WATER = "stdlib::LiquidWaterH2O_T293.6K.ncmat"
# the tomography: 30 images, one every 6°, of 1200 s (2026-12-03: 60 images of 600 s before). The same beam (10 h),
# so the same noise in the slices (it depends on the neutrons counted in all: measured 0.33 against 0.32 cm⁻¹ in the
# matrix), the same ratio of the largest H-rich region (3.56 against 3.52), and half the images to compute: the
# students waited 5 min. Fewer angles only add streaks near the edges of the slices (rule (π/2)·N).
ANGLES = np.arange(0, 180, 6.0)
T_TOMO = 1200.0                     # s per image of the tomography
TOMOGRAPHY_MODULES = ("m2_inside",)     # the modules whose panel offers the tomography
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


def tomography(M):
    """The images of the last high-resolution tomography (from its image at 0° on), sorted by angle."""
    files = []
    for r in rows(M):
        if _setup_of(r) == "high resolution" and r["title"].startswith("tomography") and r["kind"] == "sample":
            if r["stage_rot_deg"] == 0:
                files = []
            files.append(os.path.join(M.folder, r["file"]))
    return files


_REC = {}


def reconstruction(M):
    """The filtered back-projection of the last tomography (kept while the page is open)."""
    import odin_radiography as tomo
    files = tomography(M)
    _, O, D = images(M, "high resolution")
    if len(files) < 10 or O is None:
        raise ValueError("no tomography in your proposal folder yet")
    key = (tuple(files), O, D)
    if key not in _REC:
        _REC.clear()
        _REC[key] = tomo.Reconstruction(files, O, D)
    return _REC[key]


# --------------------------------------------------------------------------- catch-up
NEEDS = {
    "radio_standard": dict(text=f"the first look (module 1): a dark, an open beam and a radiograph of {T_STD:g} s "
                                f"each, standard setup"),
    "radio_hr": dict(text=f"the high-resolution images (Maja's setup): a dark of {T_HR['dark']:g} s, an open beam of "
                          f"{T_HR['open beam']:g} s and a radiograph of {T_HR['sample']:g} s"),
    "tomography": dict(text=f"the tomography (module 2): {len(ANGLES)} high-resolution images of {T_TOMO:g} s, one every "
                            f"{180 / len(ANGLES):g}° over "
                            f"180°"),
}


def have(M, key):
    if key == "radio_standard":
        return all(images(M, "standard")[:2])
    if key == "radio_hr":
        return all(images(M, "high resolution")[:2])
    if key == "tomography":
        return len(tomography(M)) >= 30 and have(M, "radio_hr")
    raise KeyError(key)


def _shoot(odin, setup, kind, t, title):
    px, d = SETUPS[setup]
    odin.move(choppers=CHOPPERS, pinhole=d, diffuser="in", shutter="closed" if kind == "dark" else "open",
              stage_x=0.5 if kind == "open beam" else 0.0, stage_rot=0.0, detector_distance=DET_DIST_M)
    return odin.camera(t, title=title, pixels=px)


def make(M, key, say):
    """Takes the measurements of `key` as an earlier module would (titles marked "(Maja)")."""
    odin = M.instrument
    odin.reset_cancel()
    odin.move(sample=M.sample)
    if key == "radio_standard":
        for kind, t in (("dark", T_STD), ("open beam", T_STD), ("sample", T_STD)):
            say(f"Maja: {kind}, standard setup, {t} s")
            _shoot(odin, "standard", kind, t, f"{'meteorite 0 deg' if kind == 'sample' else kind} (standard, Maja)")
    elif key == "radio_hr":
        for kind, t in T_HR.items():
            say(f"Maja: {kind}, high resolution, {t} s")
            _shoot(odin, "high resolution", kind, t,
                   f"{'meteorite 0 deg' if kind == 'sample' else kind} (high resolution, Maja)")
    elif key == "tomography":
        if not have(M, "radio_hr"):
            make(M, "radio_hr", say)
        px, d = SETUPS["high resolution"]
        odin.move(choppers=CHOPPERS, pinhole=d, diffuser="in", shutter="open", stage_x=0.0, detector_distance=DET_DIST_M)
        try:
            odin.tomography(ANGLES, T_TOMO, title="tomography", pixels=px,
                            progress=lambda k, n, f: say(f"Maja: tomography, image {k} of {n}"))
        finally:
            odin.move(stage_rot=0.0)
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
    pages. Σ in ODIN's beam (natural mode: the spectrum seen by the camera, 1 cm pinhole)."""
    import odin_radiography as tomo
    import sample_library as sl
    from odin_virtual import VirtualOdin
    spec = M.spec
    mats = sl.material_cfgs(spec)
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
        img = probe.last_image.astype(float) - 2.0 * 100.0          # minus the mean dark of the camera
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
    S, O, D = images(M, setup)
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
        if module == "m2_inside":
            fig, ax = plt.subplots(figsize=(5.6, 4.4))
            r = _radiograph(ax, M, "high resolution", "The high-resolution radiograph")
            if r:
                fig.colorbar(r[0], ax=ax, label="T")
        else:                                              # after the tomography: a slice through the largest clast
            rec = reconstruction(M)
            y = round(t["y1"] / 0.0275) * 0.0275
            fig, ax = plt.subplots(figsize=(9, 3.6))
            im = ax.imshow(rec.horizontal(y), origin="lower", extent=_ext(), cmap="magma", vmin=0, vmax=2.0)
            ax.set(xlim=(-4.6, 4.6), ylim=(-1.6, 1.6), xlabel="x (mm)", ylabel="depth z (mm)",
                   title=f"Module 2: a horizontal slice of your tomography, at y = {y:.2f} mm")
            spot = M._state().get("spot")
            if spot and module != "m5_clasts":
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
        S, O, D = images(M, setup)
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
            a.set(xlabel="x (mm)", ylabel="y (mm)", title=f"T, {setup} ({n} px)")
            row = int(np.clip(round(height.value / tomo.pixel_mm(n) + (n - 1) / 2), 0, n - 1))
            b.plot(np.linspace(tomo.extent()[0], tomo.extent()[1], n), T[row], color="tab:orange", lw=0.8)
            b.set(xlabel="x (mm)", ylabel="transmission T", title=f"Profile at y = {height.value:.2f} mm",
                  ylim=(0.75, 1.05), xlim=(-5, 5))
            b.grid(alpha=0.3)
            plt.tight_layout()
        txt.value = (f"Files: radiograph {os.path.basename(S)}, open beam {os.path.basename(O)}, dark "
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
    mode, pinhole 1 cm (None when missing)."""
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


def explorer(M, measure=True, start=None, rec=None, keep=True, extra=()):
    """The slices of the tomography with a cross (+) moved by three sliders, and the button "Measure Σ": Σ in a ball of
    0.06 mm around the cross and the matrix around it (0.4-0.6 mm away, the median); the spot is kept with the
    proposal (save_spot, unless keep=False). rec: another reconstruction (the game); extra: widgets put under the
    measure. Returns the sliders (x, y, z) and the last measure (dict, filled by Measure Σ)."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    st = start or spot(M) or {}
    y0 = st["y"] if "y" in st else round(M.truth["y1"] / 0.0275) * 0.0275
    ys = w.FloatSlider(value=y0, min=-6.0, max=6.0, step=0.0275, description="Height y (mm)",
                       continuous_update=True, readout_format=".2f", layout=w.Layout(width="460px"))
    zs = w.FloatSlider(value=st.get("z", 0.0), min=-1.0, max=1.0, step=0.0275, description="Depth z (mm)",
                       continuous_update=True, readout_format=".2f", layout=w.Layout(width="460px"))
    xs = w.FloatSlider(value=st.get("x", 0.0), min=-4.0, max=4.0, step=0.0275, description="Point x (mm)",
                       continuous_update=True, readout_format=".2f", layout=w.Layout(width="460px"))
    view = live_view.FigureImage()
    rec = rec or reconstruction(M)
    last = {}

    def draw(_=None):
        h, v = rec.horizontal(ys.value), rec.vertical(zs.value)
        with view:
            fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw=dict(width_ratios=[1.6, 1]))
            kw = dict(origin="lower", extent=_ext(), cmap="magma", vmin=0, vmax=2.0)
            im = a.imshow(h, **kw)
            a.set(xlim=(-4.6, 4.6), ylim=(-1.6, 1.6), xlabel="x (mm)", ylabel="depth z (mm)",
                  title=f"Horizontal slice at y = {ys.value:.2f} mm")
            a.axhline(zs.value, color="w", lw=0.6, ls="--")
            a.plot(xs.value, zs.value, "c+", ms=14, mew=1.5)
            b.imshow(v, **kw)
            b.set(xlim=(-4.6, 4.6), ylim=(-6.6, 6.6), xlabel="x (mm)", ylabel="y (mm)",
                  title=f"Vertical slice at depth z = {zs.value:.2f} mm")
            b.axhline(ys.value, color="w", lw=0.6, ls="--")
            b.plot(xs.value, ys.value, "c+", ms=10, mew=1.5)
            fig.colorbar(im, ax=[a, b], label="Σ (cm⁻¹)", shrink=0.8)

    for s_ in (ys, zs, xs):
        s_.observe(live_view.throttled(draw), "value")
    parts = [ys, zs, xs, view]
    if measure:
        btn = w.Button(description="Measure Σ", button_style="success", icon="crosshairs",
                       layout=w.Layout(width="auto"))
        res = w.HTML()

        def measure_(_=None):
            r0 = max(0.06, rec.pixel)                 # a ball that holds voxels also with 110 µm pixels (the game)
            s_spot = rec.value(xs.value, ys.value, zs.value, r0)
            ang = np.linspace(0, 2 * np.pi, 12, endpoint=False)
            ring = [rec.value(xs.value + d * np.cos(a), ys.value, float(np.clip(zs.value + d * np.sin(a), -0.85, 0.85)),
                              max(0.04, rec.pixel)) for d in (0.4, 0.6) for a in ang]
            mat = float(np.median(ring))
            last.update(x=xs.value, y=ys.value, z=zs.value, sigma=s_spot, matrix=mat)
            if keep:
                save_spot(M, x=xs.value, y=ys.value, z=zs.value, sigma=s_spot, matrix=mat)
            res.value = (f"At x = {xs.value:.2f}, y = {ys.value:.2f}, z = {zs.value:.2f} mm: <b>Σ = {s_spot:.2f} "
                         f"cm⁻¹</b>; the matrix around it: <b>Σ = {mat:.2f} cm⁻¹</b>; ratio spot / matrix = "
                         f"<b>{s_spot / mat:.1f}</b>.")

        btn.on_click(measure_)
        parts += [btn, res]
    parts += list(extra)
    display(w.VBox(parts))
    draw()
    return xs, ys, zs, last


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
            msg.value = "No tomography in your folder yet: take it above, then click again."
            return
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
WALL_S = {128: 1.5, 512: 5.0}       # s to compute one image (measured 2026-12-03), for the estimate shown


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


def game(M):
    """The game: plan a tomography of the second piece within the budget, run it, put the cross on the richest clast
    you can find and send it to the Mars team. Score: 100 points on one of the three large H-rich regions, 60 on a
    smaller one; with a hit, 1 point per 2 minutes of beam left. Recorded with the questions of the module."""
    import threading
    import ipywidgets as w
    import odin_radiography as tomo
    from IPython.display import display
    from page_output import into
    piece = game_piece(M)
    st = dict(M._state().get("game") or {})
    setup = w.ToggleButtons(options=[("standard (128 px, 3 cm pinhole)", "standard"),
                                     ("high resolution (512 px, 1 cm pinhole)", "high resolution")],
                            value=st.get("setup", "high resolution"), description="Setup")
    n = w.IntSlider(value=st.get("n", 30), min=10, max=90, step=5, description="Projections",
                    layout=w.Layout(width="420px"))
    t = w.SelectionSlider(options=[60, 120, 180, 300, 450, 600, 900, 1200], value=int(st.get("t", 300)),
                          description="Each (s)", layout=w.Layout(width="420px"))
    t_open = w.SelectionSlider(options=[300, 600, 1200, 1800, 3000], value=int(st.get("t_open", 1200)),
                               description="Open beam (s)", layout=w.Layout(width="420px"))
    plan = w.HTML()
    go = w.Button(description="Run my tomography", icon="sync", button_style="primary", layout=w.Layout(width="auto"))
    bar = w.IntProgress(value=0, min=0, max=1, layout=w.Layout(width="300px", display="none"))
    msg = w.HTML()
    out = w.Output()
    controls = (setup, n, t, t_open)

    def show_plan(*_):
        beam = game_beam(n.value, t.value, t_open.value)
        px = SETUPS[setup.value][0]
        left = GAME_BUDGET_S - beam
        plan.value = (f"<div class='tw-note'>Your plan: a dark of {t.value} s, an open beam of {t_open.value} s, "
                      f"{n.value} projections of {t.value} s (one every {180 / n.value:.3g}°): <b>{beam / 3600:.2f} h "
                      f"of beam</b> of the {GAME_BUDGET_S / 3600:g} h. "
                      + (f"<b style='color:#C0392B'>{-left / 60:.0f} min over the budget: the Mars team cannot get "
                         f"that.</b>" if left < 0 else f"Left: {left / 60:.0f} min.")
                      + f" The twin will compute it in about {2 + round((n.value + 2) * WALL_S[px] / 60)} min (the first "
                      "image of a new piece takes about two)."
                      "</div>")
        go.disabled = left < 0

    for c in controls:
        c.observe(show_plan, "value")
    show_plan()

    def explore(files, O, D, beam):
        rec = tomo.Reconstruction(files, O, D)
        res = w.HTML()
        send = w.Button(description="Send this target to the Mars team", icon="paper-plane", button_style="warning",
                        layout=w.Layout(width="auto"))
        with into(out):
            xs, ys, zs, last = explorer(M, measure=True, start=dict(x=0.0, y=0.0, z=0.0), rec=rec, keep=False,
                                        extra=[send, res])

        def on_send(_):
            send.disabled = True
            res.value = "Checking your target on the piece..."
            try:
                hit = game_hit(piece, xs.value, ys.value, zs.value)
                left = max(0.0, GAME_BUDGET_S - beam)
                bonus = int(left // 120) if hit else 0
                score = GAME_POINTS.get(hit, 0) + bonus
                item = M.q._new("number", "The game: the target sent to the Mars team (score)")
                M.q._record(item, f"x={xs.value:.2f} y={ys.value:.2f} z={zs.value:.2f}: {hit or 'miss'}, "
                                  f"{score} points", bool(hit))
                M._save_state(game=dict(M._state().get("game") or {}, target=[xs.value, ys.value, zs.value],
                                        hit=hit, score=score))
                res.value = (f"<div class='twq-fb {'twq-ok' if hit else 'twq-no'}'>At x = {xs.value:.2f}, y = "
                             f"{ys.value:.2f}, z = {zs.value:.2f} mm, {GAME_VERDICT[hit]} <b>Score: {score} points</b>"
                             + (f" ({GAME_POINTS[hit]} for the target, {bonus} for the {left / 60:.0f} min of beam "
                                f"left)." if hit else ".")
                             + " You may move the cross and send again: the last target counts.</div>")
            except Exception as e:                   # noqa: BLE001
                res.value = f"Not possible: {e}"
            finally:
                send.disabled = False

        send.on_click(on_send)

    def run():
        from odin_virtual import VirtualOdin
        try:
            px, d = SETUPS[setup.value]
            nn, tt, to = n.value, float(t.value), float(t_open.value)
            beam = game_beam(nn, tt, to)
            gf = game_folder(M)
            os.makedirs(gf, exist_ok=True)
            odin = VirtualOdin(session=os.environ.get("ODIN_SESSION", "student"))
            odin.use_folder(gf)
            odin.power_mw = M.instrument.power_mw
            msg.value = "Mounting the second piece, then the dark and the open beam..."
            odin.move(sample=piece, choppers=CHOPPERS, pinhole=d, diffuser="in", shutter="closed", stage_x=0.0,
                      stage_rot=0.0)
            D = odin.camera(tt, title="game dark", pixels=px)
            odin.move(shutter="open", stage_x=0.5)
            O = odin.camera(to, title="game open beam", pixels=px)
            odin.move(stage_x=0.0)
            bar.max, bar.value, bar.layout.display = nn, 0, ""

            def prog(k, nmax, f):
                bar.value = k
                msg.value = f"Image {k} of {nmax}. Meanwhile, answer the questions below."

            files = odin.tomography([k * 180.0 / nn for k in range(nn)], tt, title="game tomography", pixels=px,
                                    progress=prog)
            odin.move(stage_rot=0.0)
            M._save_state(game=dict(setup=setup.value, n=nn, t=tt, t_open=to, beam=beam,
                                    files=[os.path.basename(f) for f in files], open=os.path.basename(O),
                                    dark=os.path.basename(D)))
            msg.value = ("Done. Move the cross onto the brightest spot you can find, <i>Measure Σ</i>, and send it.")
            explore(files, O, D, beam)
        except Exception as e:                           # noqa: BLE001
            msg.value = f"Not possible: {e}"
            for c in controls:
                c.disabled = False
            go.disabled = False
        finally:
            bar.layout.display = "none"

    def on_go(_):
        go.disabled = True
        for c in controls:
            c.disabled = True
        threading.Thread(target=run, daemon=True).start()

    go.on_click(on_go)
    display(w.VBox([setup, n, t, t_open, plan, w.HBox([go, bar]), msg, out]))
    if st.get("files"):                                  # the tomography of the game already taken: one per student
        gf = game_folder(M)
        for c in controls:
            c.disabled = True
        go.disabled = True
        msg.value = "Your tomography of the second piece is taken (one per student): find the target and send it."
        explore([os.path.join(gf, f) for f in st["files"]], os.path.join(gf, st["open"]),
                os.path.join(gf, st["dark"]), st["beam"])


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
    noise_px = float(np.sqrt(1 / (rate * ctx["T"] * t) + 1 / (rate * t_open)))
    n_grain = max(1.0, np.pi / 4 * (GRAIN_MM / pix) ** 2)
    noise_grain = noise_px / np.sqrt(n_grain)
    ok = dict(blur=blur <= GRAIN_MM / 2, pixel=pix <= GRAIN_MM / 2, noise=noise_grain <= GRAIN_C / ROSE,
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
.cl-c .k {font-size:12px; color:#566057} .cl-c .v {font-size:17px; font-weight:700}
.cl-c .r {font-size:11.5px; color:#566057}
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
    return f"{p['px']} px, pinhole {100 * p['D']:.0f} cm, l {p['l_mm']:g} mm"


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
    D = w.ToggleButtons(options=[(f"{100 * d:.0f} cm", d) for d in PINHOLES], value=st.get("D", 0.03),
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
    return (f"{r['file']}: {r['title'][:50]} ({r['kind']}, {r['pixels']} px, pinhole {100 * r.get('pinhole_m', 0):.0f} cm, "
            f"l {1000 * r.get('detector_distance_m', DET_DIST_M):g} mm, {r['t_s']:g} s)")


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
    pick = {b: w.ToggleButtons(options=ELEMENTS, value=None, style={"button_width": "60px"}) for b in PER_ATOM}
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
                ax.bar(ELEMENTS, v, color=["#C0392B" if e == top else col for e in ELEMENTS])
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


DEAD_S = 60.0          # s: changing the setup between two images (close the shutter, move the rock out...): about a
                       # minute on the twin (an assumption of the order of the motor moves, not a measured value)


def image_gauges_html(p, blink=()):
    """The gauges of the control room, for the ONE image being set (her remark of 2026-12-09: the student finds later
    that a transmission needs three images; the time of the set of three is told then, with the dead times)."""
    n1 = p["rate"] * p["T_rock"] * p["t"]                          # neutrons per pixel behind the rock
    noise_px = 1 / np.sqrt(n1)
    noise_grain = noise_px / np.sqrt(p["n_grain"])
    return LAB_CSS + "<div class='cl-g'>" + "".join([
        _card("Blur", f"{1000 * p['blur']:.1f} µm",
              f"pinhole {1000 * p['geo']:.1f} µm and scintillator {1000 * p['scint']:.0f} µm, together "
              f"√(a² + b²); Maja: at most {1000 * GRAIN_MM / 2:.0f} µm", p["ok"]["blur"],
              "How much a point of the rock is spread on the camera: by the pinhole (its size D and the distance l "
              "from the rock to the scintillator) and by the scintillator itself (0.1 mm for the thick one, 0.02 mm "
              "for the thin one).", "blur" in blink),
        _card("Pixel", f"{1000 * p['pix']:.1f} µm",
              f"{FIELD_MM:g} mm ÷ {p['px']} pixels; Maja: at most {1000 * GRAIN_MM / 2:.0f} µm", p["ok"]["pixel"],
              "The size of a pixel of the camera on the rock.", "pixel" in blink),
        _card("Noise over a grain", f"{100 * noise_grain:.2f} %",
              f"one pixel {100 * noise_px:.1f} % (1/√{_thousands(n1)}) ÷ √{p['n_grain']:.1f} pixels on a grain; "
              f"Maja: at most {100 * GRAIN_C / ROSE:.2f} %", noise_grain <= GRAIN_C / ROSE,
              "N counted neutrons fluctuate by √N, so the relative noise of a pixel is 1/√N: more neutrons (a longer "
              "exposure, a larger pinhole) mean less noise, and more pixels on a grain average it.", "noise" in blink),
        _card("Neutrons per pixel", _thousands(n1), f"behind the rock, {p['rate'] * p['T_rock']:.1f} per s", None,
              "Counted by one pixel behind the rock during the exposure."),
        _card("Exposure of this image", _fmt_t(p["t"]), "the time the camera counts", None,
              "The time of this image alone. Every second of it is taken from the beam time of the Mars team."),
        _card("Room to turn", f"{p['room']:.2f} mm",
              f"l {p['l_mm']:g} mm − radius {p['radius']:.2f} mm; at least 1 mm", p["ok"]["room"],
              f"The piece will turn for the tomography: it sweeps a circle of {p['radius']:.1f} mm radius around the "
              "axis. The scintillator must stay clear of it.", "room" in blink),
    ]) + "</div>"


def time_account(M, files=None):
    """The instrument time of the images (all of them, or the files given, in the order taken): their exposures, and
    a dead time DEAD_S each time the setup changed between two images. (exposures s, changes, total s)."""
    rs = [r for r in rows(M) if not r["title"].startswith("tomography")]
    if files is not None:
        rs = [r for r in rs if r["file"] in files]
    key = lambda r: (r["kind"], r["pixels"], r.get("pinhole_m"), r.get("detector_distance_m"), r.get("stage_rot_deg"))
    expo = sum(r["t_s"] for r in rs)
    changes = sum(1 for a, b in zip(rs, rs[1:]) if key(a) != key(b))
    return expo, changes, expo + changes * DEAD_S


def criteria_lab(M):
    """Maja's criteria made visible: grains of GRAIN_MM, GRAIN_C darker than the rock, seen through a camera of the
    blur, pixel and noise (over a grain) the student sets; the three rules of Maja light green or red."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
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
    lay = w.Layout(width="560px")
    blur = w.IntSlider(value=200, min=10, max=300, step=5, description="Blur (µm)", style=style, layout=lay)
    pix = w.IntSlider(value=200, min=10, max=300, step=5, description="Pixel (µm)", style=style, layout=lay)
    noise = w.FloatSlider(value=2.0, min=0.1, max=3.0, step=0.1, description="Noise over a grain (%)", style=style,
                          layout=lay, readout_format=".1f")
    view = live_view.FigureImage()
    cards = w.HTML()
    rng = np.random.default_rng(3)

    def draw(_=None):
        b, p, s = blur.value / 1000, pix.value / 1000, noise.value / 100
        img = gaussian_filter(truth_, b / 2.355 / step)            # blur: its full width at half maximum
        k = max(1, int(round(p / step)))
        m = n // k
        img = img[:m * k, :m * k].reshape(m, k, m, k).mean(axis=(1, 3))
        n_grain = max(1.0, np.pi / 4 * (GRAIN_MM / p) ** 2)        # pixels on a grain
        img = img + rng.normal(0, s * np.sqrt(n_grain), img.shape)  # the noise of one pixel
        with view:
            fig, (a0, a1, a2) = plt.subplots(1, 3, figsize=(12.5, 4.0), gridspec_kw=dict(width_ratios=[1, 1, 1.25]))
            kw = dict(origin="lower", cmap="gray", vmin=1 - 1.6 * GRAIN_C, vmax=1 + 0.6 * GRAIN_C,
                      extent=(0, size, 0, size), interpolation="nearest")
            a0.imshow(truth_, **kw)
            a0.set_title(f"The rock: grains of {1000 * GRAIN_MM:.0f} µm, {100 * GRAIN_C:.0f} % darker")
            a1.imshow(img, **kw)
            a1.set_title("What your camera sees")
            for a in (a0, a1):
                a.set(xticks=[], yticks=[])
                a.plot([0.05, 0.05 + GRAIN_MM], [0.05, 0.05], color="tab:cyan", lw=3)
            a0.text(0.05, 0.08, f"{1000 * GRAIN_MM:.0f} µm", color="tab:cyan", fontsize=9)
            row = int(np.argmin(np.abs((np.arange(m) + 0.5) * k * step - grains[0][1])))
            xs = (np.arange(m) + 0.5) * k * step
            a2.plot(x, truth_[int(grains[0][1] / step)], color="#8A97A3", lw=1.5, label="the rock")
            a2.step(xs, img[row], where="mid", color="#C0392B", lw=1.5, label="your camera")
            a2.set(ylim=(1 - 3 * GRAIN_C, 1 + 2 * GRAIN_C), xlabel="mm", title="Along a line through a grain")
            a2.legend(frameon=False, fontsize=9, loc="lower right")
            for sp in ("top", "right"):
                a2.spines[sp].set_visible(False)
            plt.tight_layout()
        ok = dict(blur=b <= GRAIN_MM / 2, pix=p <= GRAIN_MM / 2, noise=s <= GRAIN_C / ROSE)
        cards.value = LAB_CSS + "<div class='cl-g'>" + "".join([
            _card("Blur", f"{blur.value} µm", "Maja: at most half a grain", ok["blur"]),
            _card("Pixel", f"{pix.value} µm", "Maja: at least two pixels across a grain", ok["pix"]),
            _card("Noise over a grain", f"{noise.value:.1f} %", "Maja: the contrast at least 5 times the noise",
                  ok["noise"])]) + "</div>"

    for c in (blur, pix, noise):
        c.observe(live_view.throttled(draw), "value")
    draw()
    display(w.VBox([blur, pix, noise, cards, view]))


def _room_state(M):
    st = dict(D=0.03, l_mm=50, px=128, t=60, shutter="open", place="in", rot=0)
    st.update(M._state().get("room") or {})
    return st


def _room_drawing(st, radius_mm, rock_mm):
    """The beamline seen from above, as on the screen of the control room (not to scale, except around the rock)."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Polygon, Rectangle
    bg, ink, beam = "#14202B", "#DCE6EE", "#F2C230"
    fig, ax = plt.subplots(figsize=(10.5, 3.0))
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    k = 1.25 / 7.05                                   # drawing units per mm around the rock (the field is 14.1 mm)
    xp, xsh, xs = 0.6, 2.0, 6.0                       # pinhole, shutter, rotation axis
    # l: to scale up to 20 mm (the rock and its circle of rotation too), then shortened (logarithmic) up to 100 mm,
    # so that every distance looks different (her remark of 2026-12-09: beyond 50 mm the drawing did not change)
    l_draw = k * min(st["l_mm"], 20) + (2.6 * np.log(st["l_mm"] / 20) / np.log(5) if st["l_mm"] > 20 else 0)
    xd = xs + l_draw
    hp = 0.12 + st["D"] * 1000 / 40 * 0.35            # half the pinhole, drawn
    opened = st["shutter"] == "open"
    ax.annotate("", (xp - 0.15, 0), (-0.6, 0), arrowprops=dict(arrowstyle="-|>", color=beam, lw=2))
    ax.text(-0.6, 0.25, "from the\nsource", color=ink, fontsize=8, va="bottom")
    for s in (1, -1):
        ax.add_patch(Rectangle((xp - 0.06, s * hp), 0.12, s * (1.5 - hp), color="#8A97A3"))
    ax.text(xp, -1.75, f"pinhole\nD = {100 * st['D']:.0f} cm", color=ink, ha="center", va="top", fontsize=8.5)
    end = xd if opened else xsh - 0.12
    ax.add_patch(Polygon([(xp, hp), (end, 1.25 if opened else hp + 0.1), (end, -1.25 if opened else -hp - 0.1),
                          (xp, -hp)], closed=True, color=beam, alpha=0.22, lw=0))
    ax.add_patch(Rectangle((xsh - 0.12, -1.4 if not opened else 1.05), 0.24, 2.8 if not opened else 0.5,
                           color="#C0392B" if not opened else "#566573"))
    ax.text(xsh, -1.75, "shutter\n" + st["shutter"], color="#FF8A7A" if not opened else ink, ha="center", va="top",
            fontsize=8.5)
    ax.plot([xsh + 0.6, xs - 1.6], [0, 0], color=ink, lw=0.6, ls=(0, (2, 3)))
    ax.text((xsh + xs - 1.0) / 2, 0.12, "L = 10.5 m", color=ink, ha="center", fontsize=8)
    yc = 0.0 if st["place"] == "in" else 2.1                # the stage moves the rock out of the beam
    w_, th = rock_mm[0] * k, rock_mm[1] * k
    a = np.radians(st["rot"])
    c, s_ = np.cos(a), np.sin(a)
    pts = [(-th / 2, -w_ / 2), (th / 2, -w_ / 2), (th / 2, w_ / 2), (-th / 2, w_ / 2)]
    ax.add_patch(Polygon([(xs + x * c - y * s_, yc + x * s_ + y * c) for x, y in pts], closed=True, color="#B07A4A",
                         ec="#E9C9A0", lw=1, zorder=4))
    hit = st["l_mm"] < radius_mm + 1.0
    ax.add_patch(Circle((xs, yc), radius_mm * k, fill=False, ec="#FF5A4A" if hit else "#6C7A86", ls="--", lw=1))
    ax.text(xs, yc - radius_mm * k - 0.12, f"rock, {st['rot']:.0f}°" + (" (out of the beam)" if st["place"] != "in"
                                                                       else ""),
            color=ink, ha="center", va="top", fontsize=8.5)
    ax.plot([xd, xd], [-1.35, 1.35], color="#2FB862", lw=4)
    ax.add_patch(Rectangle((xd + 0.35, -0.55), 1.1, 1.1, color="#2B3A47", ec="#8A97A3"))
    ax.text(xd + 0.9, 0, f"camera\n{st['px']} px", color=ink, ha="center", va="center", fontsize=8)
    ax.text(xd, 1.45, "scintillator", color="#7FE0A3", ha="center", fontsize=8.5)
    ax.annotate("", (xs, -1.55), (xd, -1.55), arrowprops=dict(arrowstyle="<->", color=ink))
    ax.text((xs + xd) / 2, -1.65, f"l = {st['l_mm']:g} mm" + (" (drawn shorter)" if st["l_mm"] > 20 else ""),
            color=ink, ha="center", va="top", fontsize=8.5)
    if hit:
        ax.text(xd + 0.2, 1.75, "the rock would hit the scintillator when it turns!", color="#FF8A7A", fontsize=9,
                ha="center")
    ax.set(xlim=(-0.8, 13.8), ylim=(-2.45, 3.4 if st["place"] != "in" else 2.0), aspect="equal")
    ax.axis("off")
    plt.tight_layout()


def _kind_of(st):
    return "dark" if st["shutter"] == "closed" else ("open beam" if st["place"] != "in" else "sample")


def control_room(M, nicos=False):
    """The control room: the student sets the shutter, the place and angle of the rock, the pinhole, the distance, the
    camera and the exposure, sees the beamline and the gauges of his setup, then counts each image himself and watches
    it fill (NICOS: the command of each image instead of Count)."""
    import html as _h
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    ctx = _ctx(M)
    st = _room_state(M)
    size = M.spec["scene"]["bodies"][0]["shape"]["size"]
    rock_mm = (float(size[0]), float(size[2]))
    style = {"description_width": "150px"}
    lay = w.Layout(width="520px")
    shutter = w.ToggleButtons(options=["open", "closed"], value=st["shutter"], description="Shutter", style=style)
    place = w.ToggleButtons(options=[("in the beam", "in"), ("out of the beam", "out")], value=st["place"],
                            description="Rock", style=style)
    rot = w.IntSlider(value=st["rot"], min=0, max=180, step=15, description="Rotation (°)", style=style, layout=lay)
    pin = w.ToggleButtons(options=[(f"{100 * d:.0f} cm", d) for d in PINHOLES], value=st["D"],
                          description="Pinhole D", style=style)
    dist = w.SelectionSlider(options=[(f"{l:g} mm", l) for l in DISTANCES_MM], value=st["l_mm"],
                             description="Distance l", style=style, layout=lay)
    cam = w.ToggleButtons(options=[(f"{px} px", px) for px in CAMERAS], value=st["px"], description="Camera",
                          style=style)
    t = w.SelectionSlider(options=[(_fmt_t(x), x) for x in EXPOSURES_S], value=st["t"], description="Exposure",
                          style=style, layout=lay)
    title = w.Text(description="Title of the file", style=style, layout=lay)
    count = w.Button(description="Count", icon="play", button_style="success", layout=w.Layout(width="auto"))
    cam_txt = w.HTML()
    scheme = live_view.FigureImage()
    gauges = w.HTML()
    screen = live_view.FigureImage()
    say = w.HTML()
    used = w.HTML()
    auto = {"title": ""}

    def cur():
        return dict(D=pin.value, l_mm=dist.value, px=cam.value, t=t.value, shutter=shutter.value, place=place.value,
                    rot=rot.value)

    def setup_txt(s):
        return f"{s['px']} px, pinhole {100 * s['D']:.0f} cm, l {s['l_mm']:g} mm"

    def beam_used():
        expo, changes, total = time_account(M)
        used.value = (LAB_CSS + f"<div class='cl-say'>Beam time used so far: <b>{_fmt_t(total)}</b> (the exposures of "
                      f"your images {_fmt_t(expo)}, and {changes} change{'s' if changes != 1 else ''} of the setup "
                      f"between two images, about {DEAD_S / 60:g} min each).</div>")

    def draw(_=None):
        s = cur()
        M._save_state(room=s)
        name = {"dark": "dark", "open beam": "open beam", "sample": "meteorite"}[_kind_of(s)]
        suggestion = f"{name}, {setup_txt(s)}" + (f", {s['rot']}°" if s["rot"] and name == "meteorite" else "")
        if title.value in ("", auto["title"]):          # the title follows the settings until the student writes one
            title.value = suggestion
        auto["title"] = suggestion
        cam_txt.value = f"<span style='color:#566057;line-height:2.4'>{CAMERAS[s['px']][1]}</span>"
        with scheme:
            _room_drawing(s, ctx["radius"], rock_mm)
        gauges.value = image_gauges_html(plan(ctx, s["D"], s["l_mm"], s["px"], s["t"], s["t"]))
        if nicos:
            cmd = (f"move(sample_holder, '{M.sample}', choppers, 'natural', pinhole, {s['D']:g}, diffuser, 'in')\n"
                   f"move(detector_distance, {s['l_mm']:g}, shutter, '{s['shutter']}', "
                   f"stage_x, {500 if s['place'] != 'in' else 0}, stage_rot, {s['rot']})\n"
                   f"radiograph({s['t']:g}, '{title.value}', {s['px']})")
            say.value = ("In NICOS (tab <b>Instrument interaction</b>, your proposal chosen in the tab <b>Experiment</b>), "
                         "the commands of this image:<pre style='background:#F7F8F5;border:1px solid #D5D9D1;"
                         f"border-radius:8px;padding:10px'>{_h.escape(cmd)}</pre>")

    def on_count(_):
        s = cur()
        if s["l_mm"] < ctx["radius"] + 1.0:
            say.value = (LAB_CSS + "<div class='cl-maja'><b>Maja:</b> stop! At this distance the rock hits the "
                         f"scintillator when it turns: it sweeps {ctx['radius']:.1f} mm around the axis. Keep at least "
                         "1 mm of room.</div>")
            return
        count.disabled = True
        odin = M.instrument
        try:
            odin.move(sample=M.sample, choppers=CHOPPERS, pinhole=s["D"], diffuser="in",
                      detector_distance=s["l_mm"] / 1000, shutter=s["shutter"],
                      stage_x=0.5 if s["place"] != "in" else 0.0, stage_rot=float(s["rot"]))
            say.value = "Counting..."

            def live(img, t_done, t_total, step):
                with screen:
                    fig, ax = plt.subplots(figsize=(5.6, 4.6))
                    fig.patch.set_facecolor("#14202B")
                    im = ax.imshow(img, origin="lower", cmap="gray", extent=(-7.05, 7.05, -7.05, 7.05),
                                   vmin=0, vmax=max(1.0, float(np.percentile(img, 99.5))))
                    cb = fig.colorbar(im, ax=ax, fraction=0.046)
                    cb.set_label("counts per pixel", color="#DCE6EE")
                    cb.ax.tick_params(colors="#DCE6EE")
                    ax.tick_params(colors="#DCE6EE")
                    ax.set_xlabel("x (mm)", color="#DCE6EE")
                    ax.set_ylabel("y (mm)", color="#DCE6EE")
                    ax.set_title(f"{'Counting' if step == 'counting' else 'Writing the file'}: "
                                 f"{_fmt_t(t_done)} of {_fmt_t(t_total)}", color="#DCE6EE")
                    plt.tight_layout()
                say.value = (f"Counting: {_fmt_t(t_done)} of {_fmt_t(t_total)} (the twin plays a long exposure "
                             "faster than the real one).")

            f = odin.camera(float(s["t"]), title=title.value or auto["title"], write=True, pixels=s["px"],
                            progress=live)
            q = odin.last_n_counts
            say.value = (LAB_CSS + f"<div class='cl-say'>File <b>{os.path.basename(f)}</b> written: "
                         f"<i>{_h.escape(title.value)}</i>, {_thousands(q)} counts in all. It holds the counts of each "
                         "pixel, the settings of the instrument, and the <b>proton charge</b> the target received during "
                         "the exposure.</div>")
            for fn in list(_AFTER_COUNT):
                try:
                    fn()
                except Exception:                    # noqa: BLE001
                    pass
            beam_used()
        except Exception as e:                       # noqa: BLE001
            say.value = f"Not counted: {_h.escape(str(e))}"
        finally:
            odin.move(detector_distance=DET_DIST_M)
            count.disabled = False

    for c in (shutter, place, rot, pin, dist, cam, t):
        c.observe(live_view.throttled(draw), "value")
    if nicos:
        title.observe(lambda ch: draw(), "value")
    count.on_click(on_count)
    draw()
    beam_used()
    panel = w.VBox([shutter, place, rot, pin, dist, w.HBox([cam, cam_txt]), t, title]
                   + ([] if nicos else [w.HBox([count])]),
                   layout=w.Layout(border="1px solid #D5D9D1", padding="10px", border_radius="10px"))
    display(w.VBox([scheme, panel, gauges, say, screen, used]))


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
    expo = D["t_s"] + O["t_s"] + S["t_s"]
    return ("<br><br><b>Three images for one transmission, so three times the beam time.</b> Yours: dark "
            f"{_fmt_t(D['t_s'])} + open beam {_fmt_t(O['t_s'])} + radiograph {_fmt_t(S['t_s'])} = {_fmt_t(expo)} of "
            "exposures, plus the time to change the setup between them (close or open the shutter, move the rock out "
            f"of the beam and back): about {DEAD_S / 60:g} min each, {_fmt_t(expo + 2 * DEAD_S)} in all at best. This "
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
    shelf = live_view.FigureImage()
    shelf_txt = w.HTML()
    expr = w.HTML()
    keys = w.HBox(layout=w.Layout(flex_flow="row wrap"))
    ops = [w.Button(description=o, layout=w.Layout(width="48px")) for o in ("+", "−", "×", "÷", "(", ")")]
    back = w.Button(description="⌫", tooltip="remove the last key", layout=w.Layout(width="48px"))
    clear = w.Button(description="Clear", layout=w.Layout(width="auto"))
    go = w.Button(description="Compute", icon="calculator", button_style="success", layout=w.Layout(width="auto"))
    view = live_view.FigureImage()
    say = w.HTML()

    def files():
        return [r for r in rows(M) if not r["title"].startswith("tomography")][-12:]

    def show_expr():
        txt = " ".join(st["tokens"]) or "<span style='color:#8A97A3'>(press the keys of your images and signs)</span>"
        expr.value = ("<div style='font:600 22px/1.4 monospace;background:#14202B;color:#7FE0A3;border-radius:8px;"
                      f"padding:10px 14px;min-height:34px'>{txt}</div>")

    def press(k):
        st["tokens"].append(k)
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
        if st["tokens"]:
            st["tokens"].pop()
        show_expr()

    def on_clear(_):
        st["tokens"].clear()
        show_expr()

    def tell(msg, maja=True):
        say.value = LAB_CSS + (f"<div class='cl-maja'><b>Maja:</b> {msg}</div>" if maja else
                               f"<div class='cl-say'>{msg}</div>")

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
        head = f"Beside the rock your result is <b>{out:.3g}</b>; in the middle of the rock <b>{rock:.3g}</b>. "
        if fk == "T" and same:
            S = next(r for r in rs.values() if r["kind"] == "sample")
            O = next(r for r in rs.values() if r["kind"] == "open beam")
            D = next(r for r in rs.values() if r["kind"] == "dark")
            M._save_state(transmission=dict(T=rock, files={"sample": S["file"], "open beam": O["file"],
                                                          "dark": D["file"]}, clean=True), calc_found=True)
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
        if fk == "T":
            msg = ("the right operations! But your images were not all taken with the same pinhole, distance and "
                   "camera: the beam is not the same in each, and beside the rock the result is not 1. Use images of "
                   "one setup.")
        elif fk == "T without dark":
            msg = ("nearly! Beside the rock you are close to 1. But the camera gives a small signal even when no "
                   "neutron arrives, and it sits in every image. "
                   + ("You have an image with the shutter closed: what does it hold, and where else is it hidden?"
                      if "dark" in have else "Close the shutter, count, and look at what the camera gives."))
        elif "open beam" not in kinds.values():
            msg = ("beside the rock nothing stops the neutrons: what should the transmission be there? Your result "
                   "is not a fraction yet. Which image would tell how many neutrons arrive when there is no rock? "
                   + ("" if "open beam" in have else "Move the rock out of the beam in the control room, and count."))
        elif rock > 1.02 * out:
            msg = "your rock lets more neutrons through than arrive... Look at which image you divide by which."
        else:
            msg = "beside the rock, where nothing stops the neutrons, the transmission must be 1. Try again."
        if st["fails"] >= 4 and fk != "T":
            msg += (" <br><b>A help:</b> divide what crosses the rock by what arrives without it, and remove the "
                    "camera's own signal from both.")
        tell(head + msg)

    rock_half = float(M.spec["scene"]["bodies"][0]["shape"]["size"][0]) / 2
    for b in ops:
        b.on_click(lambda _b: press(_b.description))
    back.on_click(on_back)
    clear.on_click(on_clear)
    go.on_click(on_go)
    refresh = w.Button(description="Refresh my images", icon="refresh", layout=w.Layout(width="auto"))
    refresh.on_click(fill)
    _AFTER_COUNT[:] = [f for f in _AFTER_COUNT if getattr(f, "__name__", "") != "fill"] + [fill]
    fill()
    display(w.VBox([w.HBox([refresh]), shelf, shelf_txt, w.HTML("<b>Your images</b>"), keys,
                    w.HTML("<b>Signs</b>"), w.HBox(ops + [back, clear]), expr, w.HBox([go]), say, view]))


def reduction_view(M, result=None):
    """The transmission of the files the student found it with, from the reduction (dark scaled to the exposure,
    per proton charge, divided by the open beam), with a probe: two sliders put a circle of one grain on the zoom and
    give T inside it, and how much darker than the rock around it is."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    import odin_radiography as tomo
    from IPython.display import display
    go = w.Button(description="Run the reduction", icon="cogs", button_style="primary", layout=w.Layout(width="auto"))
    say = w.HTML()
    view = live_view.FigureImage()
    px = w.FloatSlider(value=-0.75, min=ZOOM[0], max=ZOOM[1], step=0.02, description="Probe x (mm)",
                       layout=w.Layout(width="460px"), style={"description_width": "110px"})
    py = w.FloatSlider(value=2.85, min=ZOOM[2], max=ZOOM[3], step=0.02, description="Probe y (mm)",
                       layout=w.Layout(width="460px"), style={"description_width": "110px"})
    probe = w.HTML()
    data = {}

    def draw(_=None):
        T = data["T"]
        n = T.shape[0]
        xs = np.linspace(*tomo.extent()[:2], n + 1)
        xs = 0.5 * (xs[1:] + xs[:-1])
        X, Y = np.meshgrid(xs, xs)
        r = np.hypot(X - px.value, Y - py.value)
        inside = float(np.nanmean(T[r <= GRAIN_MM / 2]))
        ring = float(np.nanmean(T[(r > GRAIN_MM) & (r <= 2.5 * GRAIN_MM)]))
        with view:
            draw_t(T, data["title"])
            fig = plt.gcf()
            b = fig.axes[1]
            b.add_patch(plt.Circle((px.value, py.value), GRAIN_MM / 2, fill=False, ec="tab:red", lw=1.5))
            b.add_patch(plt.Circle((px.value, py.value), 2.5 * GRAIN_MM, fill=False, ec="tab:red", lw=0.8, ls="--"))
        probe.value = (LAB_CSS + f"<div class='cl-say'>Inside the red circle (one grain, {1000 * GRAIN_MM:.0f} µm): "
                       f"<b>T = {inside:.3f}</b>; around it (dashed ring): {ring:.3f}; so <b>"
                       f"{100 * (1 - inside / ring):.1f} %</b> darker than around it.</div>")
        M._save_state(probe=dict(x=px.value, y=py.value, dark_pct=100 * (1 - inside / ring)))

    def run(_=None):
        try:
            S, O, D = chosen_images(M)
        except ValueError as e:
            say.value = f"<i>{e}</i>"
            return
        if not (M._state().get("calc_found")):
            say.value = "<i>Find the transmission with your image calculator first.</i>"
            return
        T = tomo.transmission(S, O, D)
        data.update(T=T, title=f"Transmission from the reduction ({T.shape[0]} px)")
        tc = central_t(T)
        if result is not None:
            result["T"] = tc
        say.value = (LAB_CSS + f"<div class='cl-say'>The reduction used your files {os.path.basename(S)} (radiograph), "
                     f"{os.path.basename(O)} (open beam) and {os.path.basename(D) if D else 'no dark'} (dark). Mean "
                     f"transmission in the 2 × 2 mm square at the center: <b>T = {tc:.3f}</b>. Move the probe onto a "
                     "dark grain of the zoom.</div>")
        draw()

    for s in (px, py):
        s.observe(live_view.throttled(lambda ch: draw() if "T" in data else None), "value")
    go.on_click(run)
    display(w.VBox([w.HBox([go]), say, view, px, py, probe]))


# --------------------------------------------------------------------------- module 2: inside the rock (2026-12-08)
# The merged module "Inside the rock" (the former modules Σ and tomography, her request of 2026-12-08: the student in
# a role, as visual as possible, free to try many things; no Timepix3). Its tools: slab_lab (the law of attenuation
# found from slabs of the same rock), shadow_lab (where are the grains? a model slice the student fills, seen from
# every angle), sino_tracer (the sine curve of a point laid on the sinogram), backprojection_lab (the slice rebuilt
# angle by angle, with or without the filter).

SLABS_MM = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)      # the offcuts of the same rock sent by the Mars team
SLAB_NOISE = 0.002                                   # the noise of T measured on a slab (a long exposure, a large area)


def maja(text, who="Maja"):
    """A message of a character (Maja, the Mars team...), in the yellow box of the pages."""
    import ipywidgets as w
    from IPython.display import display
    display(w.HTML(LAB_CSS + f"<div class='cl-maja'><b>{who}:</b> {text}</div>"))


def slab_lab(M):
    """Slabs of the same rock, of the thicknesses SLABS_MM: the student measures T of the ones he wants, as often as he
    wants; the points go on a plot whose vertical axis can be linear or logarithmic. T = exp(−Σ L) with Σ of the
    matrix in ODIN's beam (truth), plus the noise of the measurement."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    st = M._state().get("slabs") or {}
    pts = [tuple(p) for p in st.get("points", [])]
    rng = np.random.default_rng(len(pts) + 7)
    pick = w.ToggleButtons(options=[(f"{x:g} mm", x) for x in SLABS_MM], value=1.0, description="Slab",
                           style={"button_width": "64px"})
    go = w.Button(description="Put it in the beam and measure T", icon="play", button_style="success",
                  layout=w.Layout(width="auto"))
    scale = w.ToggleButtons(options=[("T", "lin"), ("ln T", "log")], value=st.get("scale", "lin"),
                            description="Plot", style={"button_width": "70px"})
    clear = w.Button(description="Clear my points", icon="eraser", layout=w.Layout(width="auto"))
    view = live_view.FigureImage()
    txt = w.HTML()
    sig = M.truth["sigma_matrix"]

    def draw():
        with view:
            fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.0), gridspec_kw=dict(width_ratios=[1, 1.35]))
            # the bench: the beam from the left, the slab in the holder, the camera
            L = pick.value
            a.add_patch(plt.Rectangle((0, -1), 1.2, 2, color="#F2C230", alpha=0.25))
            for yy in np.linspace(-0.8, 0.8, 5):
                a.annotate("", xy=(3.0, yy), xytext=(0.2, yy), arrowprops=dict(arrowstyle="->", color="#C9A227", lw=1.2))
            a.add_patch(plt.Rectangle((3.0, -1.1), 0.25 * L, 2.2, color="#8C6A4A"))
            last = [p for p in pts if p[0] == L]
            tl = last[-1][1] if last else None
            for yy in np.linspace(-0.8, 0.8, 5):
                a.annotate("", xy=(6.2, yy), xytext=(3.05 + 0.25 * L, yy),
                           arrowprops=dict(arrowstyle="->", color="#C9A227", lw=1.2, alpha=tl if tl else 0.25))
            a.add_patch(plt.Rectangle((6.3, -1.3), 0.35, 2.6, color="#2F3A44"))
            a.text(0.6, 1.25, "neutrons", ha="center", fontsize=9, color="#8A6D00")
            a.text(3.0 + 0.125 * L, -1.45, f"slab {L:g} mm", ha="center", fontsize=9)
            a.text(6.47, 1.45, "camera", ha="center", fontsize=9)
            if tl:
                a.text(4.7, 0, f"T = {tl:.3f}", ha="center", va="center", fontsize=13, fontweight="bold",
                       bbox=dict(fc="white", ec="#BFC5BC"))
            a.set(xlim=(-0.2, 7.2), ylim=(-1.7, 1.7))
            a.axis("off")
            if pts:
                x = np.array([p[0] for p in pts])
                y = np.array([p[1] for p in pts])
                if scale.value == "log":
                    b.plot(x, np.log(y), "o", color="#8C6A4A")
                    b.set(ylabel="ln T", ylim=(min(-0.4, float(np.log(y).min()) - 0.05), 0.05))
                else:
                    b.plot(x, y, "o", color="#8C6A4A")
                    b.set(ylabel="transmission T", ylim=(0.6, 1.02))
            else:
                b.text(0.5, 0.5, "Your measurements will appear here", transform=b.transAxes, ha="center",
                       color="#777")
                b.set(ylabel="transmission T" if scale.value == "lin" else "ln T")
            b.axhline(0 if scale.value == "log" else 1, color="#999", lw=0.6)
            b.set(xlim=(0, 6.5), xlabel="thickness of the slab L (mm)",
                  title="Your slabs" + (" (logarithmic: ln T)" if scale.value == "log" else ""))
            b.grid(alpha=0.3)
            plt.tight_layout()
        rows_ = "".join(f"<tr><td>{p[0]:g} mm</td><td>{p[1]:.3f}</td></tr>" for p in sorted(pts))
        txt.value = (f"<table style='border-collapse:collapse'><tr><th style='padding-right:18px'>slab</th>"
                     f"<th>T</th></tr>{rows_}</table>" if pts else "")

    def measure(_=None):
        L = pick.value
        t = float(np.exp(-sig * L / 10) + rng.normal(0, SLAB_NOISE))
        pts.append((L, round(t, 4)))
        M._save_state(slabs=dict(points=pts, scale=scale.value))
        draw()

    def wipe(_=None):
        pts.clear()
        M._save_state(slabs=dict(points=[], scale=scale.value))
        draw()

    go.on_click(measure)
    clear.on_click(wipe)
    pick.observe(lambda _: draw(), "value")
    scale.observe(lambda _: (M._save_state(slabs=dict(points=pts, scale=scale.value)), draw()), "value")
    display(w.VBox([pick, w.HBox([go, clear]), view, scale, txt]))
    draw()


def slab_t(M, L):
    """The transmission the twin gives a slab of L mm (no noise): for the questions."""
    return float(np.exp(-M.truth["sigma_matrix"] * L / 10))


# where are the grains? a horizontal slice of a piece 8 mm wide and 2 mm thick (x across, z the depth along the beam at
# 0°), with hidden grains: two H-rich grains one behind the other at 0°, a small H-rich one, a large clast without
# hydrogen. The camera sees, at the angle θ, the profile p(x') = ∫ Σ along the beam, x' = x cos θ + z sin θ.
SHADOW_W, SHADOW_T = 8.0, 2.0                        # mm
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
    """Where are the grains? The student builds a model of the slice (grains: kind, x, z, size), compares its profile
    with the one the camera measures, then turns the rock. The hidden slice is shown when he asks for it."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    st = M._state().get("shadow") or {}
    grains = [tuple(g) for g in st.get("grains", [])]
    sel = {"i": len(grains) - 1}
    lay = w.Layout(width="430px")
    kind = w.ToggleButtons(options=[("H-rich grain", "H"), ("Clast without H", "dry")], value="H",
                           description="Kind", style={"button_width": "130px"})
    gx = w.FloatSlider(value=0.0, min=-3.9, max=3.9, step=0.05, description="Across x (mm)", layout=lay,
                       readout_format=".2f", style={"description_width": "110px"})
    gz = w.FloatSlider(value=0.0, min=-0.9, max=0.9, step=0.05, description="Depth z (mm)", layout=lay,
                       readout_format=".2f", style={"description_width": "110px"})
    gr = w.FloatSlider(value=0.15, min=0.05, max=0.5, step=0.01, description="Radius (mm)", layout=lay,
                       readout_format=".2f", style={"description_width": "110px"})
    add = w.Button(description="Add a grain", icon="plus", button_style="success", layout=w.Layout(width="auto"))
    rem = w.Button(description="Remove this grain", icon="trash", layout=w.Layout(width="auto"))
    which = w.Dropdown(description="Grain", layout=w.Layout(width="230px"), style={"description_width": "50px"})
    theta = w.IntSlider(value=int(st.get("theta", 0)), min=0, max=180, step=5, description="Turn the rock θ (°)",
                        layout=w.Layout(width="520px"), style={"description_width": "140px"})
    reveal = w.Button(description="Show the true slice", icon="eye", layout=w.Layout(width="auto"))
    view = live_view.FigureImage()
    say = w.HTML()
    shown = {"truth": bool(st.get("revealed"))}

    def save():
        M._save_state(shadow=dict(grains=grains, theta=theta.value, revealed=shown["truth"],
                                  best=min(st.get("best", 99.0), shadow_misfit(M, grains)) if grains else st.get("best")))

    def fill_which():
        which.unobserve(on_which, "value")
        which.options = [(f"{k + 1}: {'H-rich' if g[0] == 'H' else 'no H'}, x {g[1]:.2f}", k) for k, g in
                         enumerate(grains)] or [("(none yet)", -1)]
        which.value = sel["i"] if grains else -1
        which.observe(on_which, "value")

    def draw():
        th = theta.value
        with view:
            fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 5.4), gridspec_kw=dict(width_ratios=[1, 1.1]))
            # the slice seen from above, turned by θ on the stage; the beam stays put (from the bottom, the camera at
            # the top): a point (x, z) of the rock is seen at x' = x cos θ + z sin θ, at the height
            # −x sin θ + z cos θ along the beam; the shadow of each grain goes up to the camera
            ang = np.radians(th)
            rot = lambda x, z: (x * np.cos(ang) + z * np.sin(ang), -x * np.sin(ang) + z * np.cos(ang))
            corners = [rot(x, z) for x, z in ((-4, -1), (4, -1), (4, 1), (-4, 1))]
            a.add_patch(plt.Polygon(corners, closed=True, fc="#D9B48F", ec="#8C6A4A", lw=1.5))
            for xx in np.linspace(-4.6, 4.6, 12):
                a.annotate("", xy=(xx, -4.3), xytext=(xx, -5.3), arrowprops=dict(arrowstyle="->", color="#C9A227", lw=1))
            a.text(-4.9, -5.0, "neutrons", fontsize=8.5, color="#8A6D00", ha="left", va="center",
                   bbox=dict(fc="white", ec="none", alpha=0.8))
            a.add_patch(plt.Rectangle((-5.0, 4.6), 10.0, 0.45, color="#2F3A44"))
            a.text(0, 5.3, "camera", ha="center", fontsize=9)
            for k, (kd, x, z, r) in enumerate(grains):
                cx, cz = rot(x, z)
                col = "#1B9AAA" if kd == "H" else "#E07A1F"
                a.add_patch(plt.Rectangle((cx - r, cz), 2 * r, 4.6 - cz, color=col, alpha=0.12, lw=0))
                a.add_patch(plt.Circle((cx, cz), r, fc=col, ec="black" if k == sel["i"] else col,
                                       lw=2.0 if k == sel["i"] else 0.8, alpha=0.9))
            if shown["truth"]:
                for kd, x, z, r in SHADOW_HIDDEN:
                    a.add_patch(plt.Circle(rot(x, z), r, fill=False, ec="#222", ls="--", lw=1.4))
            a.plot(*rot(-4, 0), "k^", ms=5)                     # the edge x = −4 mm marked, to follow the turn
            a.set(xlim=(-5.1, 5.1), ylim=(-5.6, 5.6), aspect="equal", xlabel="x′ (mm), as on the camera")
            a.set_yticks([])
            a.set_title(f"The rock turned by θ = {th}° (seen from above)" + ("; dashed: the true grains"
                                                                            if shown["truth"] else ""), fontsize=10.5)
            xc = 0.5 * (SHADOW_BINS[1:] + SHADOW_BINS[:-1])
            b.plot(xc, _shadow_measured(M, th), ".", ms=3.5, color="#555", label="measured by the camera")
            if grains:
                b.plot(xc, _shadow_profile(M, grains, th), color="#1B9AAA", lw=1.8, label="your model")
            else:
                b.plot(xc, _shadow_profile(M, [], th), color="#1B9AAA", lw=1.2, ls=":", label="the rock without grains")
            b.set(xlim=(-5, 5), xlabel="x′ on the camera (mm)", ylabel="−ln T  (Σ × length crossed)",
                  title=f"What the camera sees at θ = {th}°")
            b.legend(loc="upper right", fontsize=8)
            b.grid(alpha=0.3)
            plt.tight_layout()
        m_here = shadow_misfit(M, grains, [th])
        m_all = shadow_misfit(M, grains)
        bar = lambda v: max(0, min(100, int(100 * (1.0 / max(v, 1.0)))))
        say.value = (LAB_CSS + "<div class='cl-g'>"
                     + _card(f"Match at θ = {th}°", f"{bar(m_here)} %", "100 %: as good as the noise allows",
                             m_here < 1.3)
                     + _card("Match at every angle", f"{bar(m_all)} %", "0°, 15°, 30° ... 180°", m_all < 1.3)
                     + "</div>")

    def from_sliders(_=None):
        if 0 <= sel["i"] < len(grains):
            grains[sel["i"]] = (kind.value, round(gx.value, 2), round(gz.value, 2), round(gr.value, 2))
            fill_which()
            save()
        draw()

    def on_which(_=None):
        if which.value is None or which.value < 0:
            return
        sel["i"] = which.value
        g = grains[sel["i"]]
        for c_ in (kind, gx, gz, gr):
            c_.unobserve(slid, "value")
        kind.value, gx.value, gz.value, gr.value = g
        for c_ in (kind, gx, gz, gr):
            c_.observe(slid, "value")
        draw()

    slid = live_view.throttled(from_sliders)

    def on_add(_):
        grains.append((kind.value, round(gx.value, 2), round(gz.value, 2), round(gr.value, 2)))
        sel["i"] = len(grains) - 1
        fill_which()
        save()
        draw()

    def on_rem(_):
        if 0 <= sel["i"] < len(grains):
            grains.pop(sel["i"])
            sel["i"] = len(grains) - 1
            fill_which()
            save()
            draw()

    def on_reveal(_):
        shown["truth"] = True
        save()
        draw()

    for c_ in (kind, gx, gz, gr):
        c_.observe(slid, "value")
    which.observe(on_which, "value")
    theta.observe(live_view.throttled(lambda _=None: (save(), draw())), "value")
    add.on_click(on_add)
    rem.on_click(on_rem)
    reveal.on_click(on_reveal)
    fill_which()
    if grains:
        on_which()
    display(w.VBox([theta, view, say,
                    w.HTML("<b>Your model</b>: add grains, choose one in the list to move it."),
                    w.HBox([add, which, rem]), kind, gx, gz, gr, w.HBox([reveal])]))
    draw()


def sino_tracer(M):
    """The sinogram of the student's tomography at the height he chooses, with the sine curve x' = x cos θ + z sin θ
    of a point (x, z) he moves: when it follows a bright trace, the point is a grain of the slice."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    import odin_radiography as tomo
    from IPython.display import display
    lay = w.Layout(width="460px")
    y0 = round(M.truth["y1"] / 0.0275) * 0.0275
    ys = w.FloatSlider(value=y0, min=-6.0, max=6.0, step=0.0275, description="Height y (mm)", readout_format=".2f",
                       layout=lay)
    px = w.FloatSlider(value=1.5, min=-4.0, max=4.0, step=0.025, description="Point x (mm)", readout_format=".2f",
                       layout=lay)
    pz = w.FloatSlider(value=0.5, min=-1.0, max=1.0, step=0.025, description="Point z (mm)", readout_format=".2f",
                       layout=lay)
    show = w.Checkbox(value=True, description="Draw the curve of my point", indent=False)
    fine = w.Checkbox(value=True, description="Small details only (the slow change across the piece removed)",
                      indent=False, layout=w.Layout(width="auto"))
    view = live_view.FigureImage()
    txt = w.HTML()
    data = {}

    def load():
        files = tomography(M)
        _, O, D = images(M, "high resolution")
        if len(files) < 10 or O is None:
            return False
        if data.get("files") != files:
            txt.value = "Reading the images of your tomography..."
            a, p = tomo.sinogram(files, O, D)
            data.update(files=files, angles=a, P=p)
        return True

    def draw(_=None):
        if not load():
            txt.value = "No tomography in your folder yet: take it above, then move a slider."
            return
        a, p = data["angles"], data["P"]
        n = p.shape[2]
        row = int(np.clip(round(ys.value / tomo.pixel_mm(n) + (n - 1) / 2), 0, n - 1))
        step = float(np.median(np.diff(a))) if len(a) > 1 else 6.0
        with view:
            fig, (s_, sl_) = plt.subplots(1, 2, figsize=(12.5, 4.4), gridspec_kw=dict(width_ratios=[1.2, 1]))
            sino = p[:, row, :]
            if fine.value:                             # the thick piece removed: the traces of the small grains stand out
                from scipy.ndimage import gaussian_filter, gaussian_filter1d
                sino = gaussian_filter(sino - gaussian_filter1d(sino, 8, axis=1), (0, 1.2))
            im = s_.imshow(sino, aspect="auto", origin="lower", cmap="magma",
                           extent=(*tomo.extent()[:2], a[0] - step / 2, a[-1] + step / 2),
                           **(dict(vmin=0, vmax=float(np.percentile(sino, 99.5))) if fine.value else {}))
            fig.colorbar(im, ax=s_, label="−ln T" + (", small details" if fine.value else ""))
            if show.value:
                th = np.linspace(a[0], a[-1], 200)
                s_.plot(px.value * np.cos(np.radians(th)) + pz.value * np.sin(np.radians(th)), th, color="#4FD1C5",
                        lw=1.0, ls="--", alpha=0.9)
            s_.set(xlim=(-5, 5), xlabel="x′ on the camera (mm)", ylabel="angle θ (°)",
                   title=f"Sinogram of your tomography at y = {ys.value:.2f} mm")
            # the point in the slice (the outline of the piece, the point)
            sl_.add_patch(plt.Rectangle((-4, -1), 8, 2, fill=False, ec="#8C6A4A", lw=1.5))
            sl_.plot(px.value, pz.value, "o", color="#4FD1C5", ms=9)
            sl_.set(xlim=(-4.6, 4.6), ylim=(-1.6, 1.6), aspect="equal", xlabel="x (mm)", ylabel="depth z (mm)",
                    title="Your point in the slice (seen from above)")
            plt.tight_layout()
        txt.value = f"{len(a)} angles from {a[0]:g}° to {a[-1]:g}°, one every {step:g}°."

    for c_ in (ys, px, pz, show, fine):
        c_.observe(live_view.throttled(draw), "value")
    display(w.VBox([ys, view, txt, w.HBox([show, fine]), px, pz]))
    draw()
    return px, pz, ys


def backprojection_lab(M):
    """The slice rebuilt by the student: the projections smeared back one after the other (up to the angle he
    chooses), with no filter, the ramp, or the ramp and the window, all the angles or one in two or four. Σ of the
    matrix at the center and its noise printed under it."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    import live_view
    import odin_radiography as tomo
    from IPython.display import display
    y0 = round(M.truth["y1"] / 0.0275) * 0.0275
    upto = w.IntSlider(value=1, min=1, max=60, description="Projections smeared back", layout=w.Layout(width="560px"),
                       style={"description_width": "180px"})
    flt = w.ToggleButtons(options=list(tomo.FILTERS), value="none", description="Filter")
    every = w.ToggleButtons(options=[("all angles", 1), ("1 in 2", 2), ("1 in 4", 4)], value=1, description="Angles")
    view = live_view.FigureImage()
    txt = w.HTML()
    data = {}

    def draw(_=None):
        files = tomography(M)
        _, O, D = images(M, "high resolution")
        if len(files) < 10 or O is None:
            txt.value = "No tomography in your folder yet: take it above, then move a slider."
            return
        if data.get("files") != files:
            txt.value = "Reading the images of your tomography..."
            n = tomo.image(files[0])["data"].shape[0]
            row = int(round(y0 / tomo.pixel_mm(n) + (n - 1) / 2))
            a, p = tomo.sinogram(files, O, D)
            data.update(files=files, angles=a, sino=p[:, row, :], n=n)
        a, p, n = data["angles"][::every.value], data["sino"][::every.value], data["n"]
        upto.max = len(a)
        k = min(upto.value, len(a))
        if k == 1:                                     # (fbp needs two angles for its step: the second one empty)
            sl = tomo.fbp(a[:2], np.vstack([p[:1], np.zeros_like(p[:1])]), pixel_mm=tomo.pixel_mm(n), filter=flt.value)
        else:
            sl = tomo.fbp(a[:k], p[:k], pixel_mm=tomo.pixel_mm(n), filter=flt.value)
        if flt.value == "none":
            sl = sl * len(a) / k                       # (the same scale whatever the number smeared back)
        with view:
            fig, (s_, b) = plt.subplots(1, 2, figsize=(12.5, 4.0), gridspec_kw=dict(width_ratios=[0.8, 1.5]))
            s_.plot(np.linspace(*tomo.extent()[:2], p.shape[1]), p[k - 1], color="#C9A227", lw=0.9)
            s_.set(xlim=(-5, 5), xlabel="x′ (mm)", ylabel="−ln T", title=f"The last projection added: θ = {a[k - 1]:g}°")
            s_.grid(alpha=0.3)
            im = b.imshow(sl, origin="lower", extent=tomo.extent(), cmap="magma",
                          **({} if flt.value == "none" else dict(vmin=0, vmax=2.0)))
            th = np.radians(a[k - 1])
            b.annotate("", xy=(-4.3 - 0.5 * np.sin(th), -1.35 + 0.5 * np.cos(th)), xytext=(-4.3, -1.35),
                       arrowprops=dict(arrowstyle="->", color="#C9A227", lw=1.5))
            fig.colorbar(im, ax=b, label="Σ (cm⁻¹)" if flt.value != "none" else "(not yet Σ)")
            b.set(xlim=(-4.6, 4.6), ylim=(-1.6, 1.6), xlabel="x (mm)", ylabel="depth z (mm)",
                  title=f"Your slice: {k} of {len(a)} projections, {flt.value}")
            plt.tight_layout()
        m = sl[n // 2 - 15:n // 2 + 15, n // 2 - 60:n // 2 + 60]
        txt.value = ((f"Matrix at the center: Σ = <b>{m.mean():.3f}</b> cm⁻¹, noise (std) <b>{m.std():.3f}</b>"
                      if flt.value != "none" else "No filter: the values are not Σ yet (a blurred sum).")
                     + f" &nbsp; Height y = {y0:.2f} mm.")

    for c_ in (upto, flt, every):
        c_.observe(live_view.throttled(draw), "value")
    display(w.VBox([upto, flt, every, view, txt]))
    draw()
