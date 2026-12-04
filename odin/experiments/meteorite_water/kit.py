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

TRUTH_VERSION = 5                   # 5: the natural mode (the white beam was removed on 2026-11-30)
SETUPS = {"standard": (128, 0.03), "high resolution": (512, 0.01)}     # camera pixels, pinhole side (m)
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
TOMOGRAPHY_MODULES = ("m4_tomography",)     # the modules whose panel offers the tomography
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
        if r.get("pixels") == px and abs(r.get("pinhole_m", 0) - d) < 1e-6 and r.get("choppers") == CHOPPERS:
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
    "radio_hr": dict(text=f"the high-resolution images (module 2): a dark of {T_HR['dark']:g} s, an open beam of "
                          f"{T_HR['open beam']:g} s and a radiograph of {T_HR['sample']:g} s"),
    "tomography": dict(text=f"the tomography (module 4): {len(ANGLES)} high-resolution images of {T_TOMO:g} s, one every "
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
              stage_x=0.5 if kind == "open beam" else 0.0, stage_rot=0.0)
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
        odin.move(choppers=CHOPPERS, pinhole=d, diffuser="in", shutter="open", stage_x=0.0)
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

    btn.on_click(show)
    show()
    display(w.VBox([w.HTML("<b>Your files</b> (the folder of your proposal, read from the files):"), out, btn]))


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
        if module in ("m2_resolution",):
            fig, ax = plt.subplots(figsize=(5.2, 4.2))
            r = _radiograph(ax, M, "standard", "Module 1: the first radiograph (standard)")
            if r:
                fig.colorbar(r[0], ax=ax, label="transmission T")
        elif module in ("m3_sigma", "m4_tomography"):
            fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.2))
            r1 = _radiograph(axs[0], M, "standard", "Module 1: standard setup")
            r2 = _radiograph(axs[1], M, "high resolution", "Module 2: high resolution")
            for r, a in ((r1, axs[0]), (r2, axs[1])):
                if r:
                    fig.colorbar(r[0], ax=a, label="T")
        else:                                              # after the tomography: a slice through the largest clast
            rec = reconstruction(M)
            y = round(t["y1"] / 0.0275) * 0.0275
            fig, ax = plt.subplots(figsize=(9, 3.6))
            im = ax.imshow(rec.horizontal(y), origin="lower", extent=_ext(), cmap="magma", vmin=0, vmax=2.0)
            ax.set(xlim=(-4.6, 4.6), ylim=(-1.6, 1.6), xlabel="x (mm)", ylabel="depth z (mm)",
                   title=f"Module 4: a horizontal slice of your tomography, at y = {y:.2f} mm")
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
