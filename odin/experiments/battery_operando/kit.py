"""What the module pages of "How does lithium enter a battery electrode?" share at run time (module_page.Module.kit).

  * instrument(M): the virtual ODIN, writing in the student's proposal folder, the cell on its cycler mounted;
  * the files of the proposal: series(M) sorts the camera images into dark, open beam and the cell at each time of
    its cycle (the setup of the pristine image: its pixels, pinhole and exposure);
  * the catch-up (NEEDS, have, make): the film of module 2, taken by Maja if missing;
  * profiles(M): the student's own images turned into Δμ(y, t) (and μ with the open beam as reference), kept in the
    state of the proposal; x_of_dmu(): Δμ → x in LixC6 with the calibration of the twin (calib.json);
  * truth(M): the true values (the right answers): the cell, the charge of the cycler, the model of the cycle;
  * the benches (anywidget: odin_battery_*.js, with the styles of odin_console.css, odin_steel.css and
    odin_battery.css): contrast_bench, camera_bench, film_room, movie_bench, amount_bench, method_bench, game_bench;
  * panel(M), nicos_box(M), files_box(M): the measuring step and the files; so_far_figure(M, module).

The calibration (calib.json, gen_calib.py) comes from the twin itself: the cross-sections of its materials (NCrystal),
the spectrum of its camera, and pairs of its images for the noise.
"""
import html
import json
import os
import pathlib
import threading

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ODIN = HERE.parent.parent                      # twin/odin
TRUTH_VERSION = 1
SAMPLE = "battery_graphite"
MAJA_SETUP = dict(pixels=512, pinhole=0.01, t=120.0)   # the setup Maja chose (and the catch-up)
CHORD_CM = 1.6                                 # cm: the beam crosses the 16 mm disks along a diameter
R_DISK = 8.0                                   # mm: radius of the electrode disks
ELECTRODE = (0.0, 0.40)                        # mm: y of the graphite electrode (0: the separator)
INNER = (0.03, 0.37)                           # mm: the rows used for the mean of the electrode (away from its faces)
NEAR, FAR = (0.03, 0.12), (0.28, 0.37)         # mm: the separator side and the collector side of the electrode
SEPARATOR = (-0.26, 0.0)
LITHIUM = (-1.01, -0.26)
BAND = 2.75                                    # mm: the half-width of the band averaged along x (the profiles)
Y_CROP = (-1.3, 0.75)                          # mm: the rows of the images shown in the benches
CAP = 372.0                                    # mAh/g: graphite for x = 1 (LiC6)
CURRENT_MA = 1.37                              # mA: the cycler, C/35
C_HOURS = 35.0                                 # h: the time to fill the electrode at this current
T_LITH, T_END = 30.0, 55.0                     # h: end of the lithiation, end of the record
FARADAY = 96485.0                              # C/mol
GAME_SLOTS = 8                                 # images of 10 min in the game
GAME_EXPOSURE = 600.0                          # s


def calib():
    with open(HERE / "calib.json", encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------------------------------- the cycler
def x_charge(t):
    """x in LixC6 the charge passed by the cycler would give if all of it stayed in the graphite (the cycler stops
    the delithiation when the cell is empty of reversible lithium)."""
    c = calib()["cycle"]
    t = np.asarray(t, float)
    end = c["t_lith"] + c["t_delith"]
    return np.where(t <= c["t_lith"], t / C_HOURS,
                    np.where(t <= end, (c["t_lith"] - (t - c["t_lith"])) / C_HOURS, c["x_irr"]))


def current(t):
    c = calib()["cycle"]
    return CURRENT_MA if t < c["t_lith"] else (-CURRENT_MA if t < c["t_lith"] + c["t_delith"] else 0.0)


def x_of_dmu(dmu, kind="hard"):
    """x in LixC6 from Δμ [cm⁻¹], with the conversion of the twin: "hard" (the spectrum behind the cell) or "lin"
    (the open-beam spectrum, proportional)."""
    d = calib()["dmu_x"]
    if kind == "lin":
        return np.asarray(dmu, float) / d["lin"]
    return np.interp(dmu, d["hard"], d["x"])


# --------------------------------------------------------------------------- the instrument and the files
def instrument(M):
    from odin_virtual import VirtualOdin
    odin = VirtualOdin(session=os.environ.get("ODIN_SESSION", "student"))
    odin.use_folder(M.folder)
    if M.sample:
        odin.move(sample=M.sample)
    return odin


def rows(M, folder=None):
    """The camera images of the folder (of this cell), oldest first."""
    import odin_reduction as red
    return [r for r in red.measurements(folder or M.folder) if r.get("detector") == "camera"
            and (r["kind"] == "dark" or "cycle_time_h" in r)]


def _same(r, setup):
    return r["pixels"] == setup["pixels"] and abs((r.get("pinhole_m") or 0) - setup["pinhole"]) < 1e-4


def setup_of(M, rs=None):
    """The setup of the series: that of the latest image of the pristine cell (0 h), else Maja's."""
    rs = rows(M) if rs is None else rs
    p = [r for r in rs if r["kind"] == "sample" and abs(r.get("cycle_time_h", -1)) < 1e-6]
    if not p:
        return dict(MAJA_SETUP)
    return dict(pixels=p[-1]["pixels"], pinhole=round(p[-1]["pinhole_m"], 4), t=p[-1]["t_s"])


def series(M, folder=None):
    """{dark: path|None, open beam: path|None, cell: {time h: path}, setup}: the newest image of each kind with the
    setup of the series (the dark: same pixels)."""
    folder = folder or M.folder
    rs = rows(M, folder)
    s = setup_of(M, rs)
    dk = [r for r in rs if r["kind"] == "dark" and r["pixels"] == s["pixels"]]
    ob = [r for r in rs if r["kind"] == "open beam" and _same(r, s)]
    cell = {}
    for r in rs:
        if r["kind"] == "sample" and _same(r, s):
            cell[round(float(r["cycle_time_h"]), 2)] = os.path.join(folder, r["file"])
    return {"dark": os.path.join(folder, dk[-1]["file"]) if dk else None,
            "open beam": os.path.join(folder, ob[-1]["file"]) if ob else None,
            "cell": dict(sorted(cell.items())), "setup": s}


FILM_STEP = 2.5
NEEDS = {
    "film": dict(text="the film of module 2: a dark, an open beam, and the cell every 2.5 h of its cycle, from the "
                      "pristine cell (0 h) to the end (55 h), 512 pixels, pinhole 10 mm, 120 s each"),
}


def have(M, key):
    if key == "film":
        s = series(M)
        t = list(s["cell"])
        return bool(s["dark"] and s["open beam"] and 0.0 in s["cell"] and len(t) >= 8 and max(t) >= 50
                    and any(25 <= v <= 32 for v in t))
    raise KeyError(key)


def _settings(odin, setup, **kw):
    odin.move(sample=SAMPLE, choppers="natural", diffuser="in", pinhole=setup["pinhole"], **kw)


def make(M, key, say):
    """Takes what is missing of the film, as module 2 does (titles marked "(Maja)"), with Maja's setup when the
    student has no pristine image yet, else with the student's."""
    if key != "film":
        raise KeyError(key)
    odin = M.instrument
    odin.reset_cancel()
    s = series(M)
    st = s["setup"]
    if not s["dark"]:
        say("Maja: the dark")
        _settings(odin, st, shutter="closed", stage_x=0.0)
        odin.camera(st["t"], title="dark (Maja)", pixels=st["pixels"])
    if not s["open beam"]:
        say("Maja: the open beam")
        _settings(odin, st, shutter="open", stage_x=0.5)
        odin.camera(st["t"], title="open beam (Maja)", pixels=st["pixels"])
    times = [float(t) for t in np.round(np.arange(0, T_END + 1e-9, FILM_STEP), 2) if float(t) not in s["cell"]]
    _settings(odin, st, shutter="open", stage_x=0.0)
    for k, t in enumerate(times):
        say(f"Maja: the cell at {t:g} h ({k + 1} of {len(times)})")
        odin.move(cycle_time=t)
        odin.camera(st["t"], title=f"cell {t:g} h (Maja)", pixels=st["pixels"])
    odin.move(cycle_time=0.0)


# --------------------------------------------------------------------------- the student's profiles
def _key(s):
    return "v2|" + "|".join(os.path.basename(p or "") for p in [s["dark"], s["open beam"]] + list(s["cell"].values()))


def profiles(M, force=False):
    """The student's images as profiles across the depth (rows y, band x within ±BAND mm) and maps (cropped, every
    4th column), kept in the state of the proposal. None without dark, open beam and the pristine cell."""
    import odin_radiography as tomo
    s = series(M)
    if not (s["dark"] and s["open beam"] and 0.0 in s["cell"]):
        return None
    key = _key(s)
    st = M._state().get("profiles") or {}
    if st.get("key") == key and not force:
        return st
    dk = s["dark"]
    O = tomo.beam_image(s["open beam"], dk)
    n = O.shape[0]
    h = 14.1 / n
    y = np.linspace(-7.05, 7.05, n + 1)[:-1] + h / 2
    x = y.copy()
    c = np.abs(x) <= BAND
    rows_ = (y >= Y_CROP[0]) & (y <= Y_CROP[1])
    step = max(1, n // 128)
    mrows = (y >= -0.3) & (y <= 0.7)                # the maps: the electrode and its neighbors, columns averaged by step
    T0 = None
    out = dict(key=key, setup=s["setup"], y=[round(float(v), 4) for v in y[rows_]],
               x=[round(float(v), 3) for v in x[::step]], map_y=[round(float(y[mrows][0]), 3), round(float(y[mrows][-1]), 3)],
               times=[], dmu=[], mu=[], maps=[], noise=[])
    for t, p in s["cell"].items():
        I = tomo.beam_image(p, dk)
        T = np.clip(I / np.where(O > 0, O, np.nan), 1e-4, None)
        if T0 is None:
            T0 = T
        prof_T = np.nanmean(T[:, c], axis=1)
        dmu_img = -np.log(T / T0) / CHORD_CM
        dmu = -np.log(prof_T / np.nanmean(T0[:, c], axis=1)) / CHORD_CM
        mu = -np.log(prof_T) / CHORD_CM
        e = (y > INNER[0]) & (y < INNER[1])
        noise = float(np.nanmean(np.nanstd(dmu_img[e][:, c], axis=1)) / np.sqrt(c.sum()))
        out["times"].append(float(t))
        out["dmu"].append([round(float(v), 4) for v in dmu[rows_]])
        out["mu"].append([round(float(v), 3) for v in mu[rows_]])
        mp = np.nan_to_num(dmu_img[mrows])
        mp = mp[:, :mp.shape[1] // step * step].reshape(mp.shape[0], -1, step).mean(axis=2)
        out["maps"].append([[round(float(v), 2) for v in r] for r in mp])
        out["noise"].append(round(noise, 5))
    T_ob = np.clip(np.nanmean((tomo.beam_image(s["cell"][0.0], dk) / O)[:, c], axis=1), 1e-4, None)
    out["T0"] = [round(float(v), 4) for v in T_ob[rows_]]
    M._save_state(profiles=out)
    return out


def mean_in(P, k, zone=INNER):
    y = np.asarray(P["y"])
    m = (y > zone[0]) & (y < zone[1])
    return float(np.mean(np.asarray(P["dmu"][k])[m]))


def series_x(M):
    """{t: [...], dmu: mean Δμ of the electrode, x: from the images (hard), x_lin, x_charge} of the student's film."""
    P = M._state().get("profiles") or profiles(M)
    if not P:
        return None
    d = [mean_in(P, k) for k in range(len(P["times"]))]
    t = np.asarray(P["times"])
    return dict(t=list(P["times"]), dmu=d, x=[float(v) for v in x_of_dmu(d)], x_lin=[float(v) for v in x_of_dmu(d, "lin")],
                x_charge=[float(v) for v in x_charge(t)])


def mine(M, what, t=None):
    """A value of the student's own film (nan before it): dmu/x/x_lin at the time t nearest (h), near/far Δμ."""
    S = series_x(M)
    if not S:
        return float("nan")
    k = int(np.argmin(np.abs(np.asarray(S["t"]) - (t if t is not None else S["t"][-1]))))
    if what in ("dmu", "x", "x_lin", "x_charge"):
        return float(S[what][k])
    P = M._state().get("profiles")
    if what == "near":
        return mean_in(P, k, NEAR)
    if what == "far":
        return mean_in(P, k, FAR)
    if what == "t":
        return float(S["t"][k])
    raise KeyError(what)


def x_left(M):
    """The mean x of the student's images at rest (after the delithiation, t ≥ 51 h), else of the last image."""
    S = series_x(M)
    if not S:
        return float("nan")
    c = calib()["cycle"]
    t = np.asarray(S["t"])
    rest = t >= c["t_lith"] + c["t_delith"] + 0.5
    return float(np.mean(np.asarray(S["x"])[rest])) if rest.any() else float(S["x"][-1])


def end_time(M):
    """The last time of the student's film at rest (≥ 51 h), else the last."""
    S = series_x(M)
    if not S:
        return float("nan")
    return float(S["t"][-1])


def lith_time(M):
    """The time of the student's film nearest the end of the lithiation (30 h)."""
    S = series_x(M)
    if not S:
        return float("nan")
    t = np.asarray(S["t"])
    return float(t[int(np.argmin(np.abs(t - T_LITH)))])


# --------------------------------------------------------------------------- the true values
def truth(M):
    """The right answers (never written in the pages)."""
    c = calib()
    cyc = c["cycle"]
    lay = {l["name"]: l for l in c["layers"]}
    q30 = CURRENT_MA * T_LITH                                          # mAh
    mass = CURRENT_MA * C_HOURS / CAP                                  # g of graphite (the cycler's C/35)
    out = dict(
        dmu1=float(np.interp(1.0, c["dmu_x"]["x"], c["dmu_x"]["hard"])), dmu1_lin=c["dmu_x"]["lin"],
        dmu1_18=c["dmu_x"]["at18"],
        n_li=lay["lithium metal"]["n"], x_li=lay["lithium metal"]["x"],
        n_g0=lay["graphite, x = 0"]["n"], n_g1=lay["graphite, x = 1"]["n"],
        x_g0=lay["graphite, x = 0"]["x"], x_g1=lay["graphite, x = 1"]["x"],
        x_irr=cyc["x_irr"], x_lith=T_LITH / C_HOURS, q30_mAh=q30, q30_C=q30 * 3.6, n30_mmol=q30 * 3.6 / FARADAY * 1e3,
        mass_g=mass, loss_mAh_g=cyc["x_irr"] * CAP, t_delith=cyc["t_delith"],
        dx_120s=120.0 / 3600.0 / C_HOURS,
    )
    out["Tx_g0"] = float(np.exp(-out["x_g0"] * CHORD_CM))
    out["Tx_g1"] = float(np.exp(-out["x_g1"] * CHORD_CM))
    out["xray_change_pct"] = 100 * (1 - out["Tx_g1"] / out["Tx_g0"])
    out["neutron_change_pct"] = 100 * (1 - np.exp(-out["dmu1"] * CHORD_CM))
    out["mass_geo_g"] = np.pi * 0.8 ** 2 * 0.04 * 2.26 * 0.65
    return {k: float(v) for k, v in out.items()}


# --------------------------------------------------------------------------- the benches (anywidget)
_WIDGETS = {}
BENCHES = {"ContrastBench": "odin_battery_contrast.js", "CameraBench": "odin_battery_camera.js",
           "FilmRoom": "odin_battery_room.js", "MovieBench": "odin_battery_movie.js",
           "AmountBench": "odin_battery_amount.js", "MethodBench": "odin_battery_method.js",
           "GameBench": "odin_battery_game.js"}


def css():
    return "\n".join((ODIN / f).read_text(encoding="utf-8") for f in ("odin_console.css", "odin_steel.css",
                                                                       "odin_battery.css"))


def widget(name):
    """The anywidget class of a bench (declared here: the battery benches are their own)."""
    if not _WIDGETS:
        import anywidget
        import traitlets
        style = css()
        for n, js in BENCHES.items():
            _WIDGETS[n] = type(n, (anywidget.AnyWidget,), dict(
                __doc__=f"A bench of the battery modules ({js}).", _esm=ODIN / js, _css=style,
                ctx=traitlets.Dict().tag(sync=True), state=traitlets.Dict().tag(sync=True),
                result=traitlets.Dict().tag(sync=True)))
    return _WIDGETS[name]


def _bench(M, name, ctx, key, result=None):
    from IPython.display import display
    wd = widget(name)(ctx=ctx, state=dict(M._state().get(key) or {}), result=result or {})
    wd.observe(lambda ch: M._save_state(**{key: dict(ch["new"])}), "state")
    display(wd)
    return wd


def contrast_bench(M):
    """Module 1: the cell seen by X-rays and by neutrons, layer by layer; the electrode filled with lithium."""
    c = calib()
    return _bench(M, "ContrastBench", dict(layers=c["layers"], chord=CHORD_CM,
                                           dmu=dict(x=c["dmu_x"]["x"], hard=c["dmu_x"]["hard"]),
                                           xli=M.truth["x_g1"] - M.truth["x_g0"], casing=dict(al=0.4, ptfe=0.2),
                                           note=c["xray_note"]), "contrast_bench")


def _true_profile(t, ymm):
    """Δμ(y) [cm⁻¹] of the twin's model at time t (h), noise-free, before the blur: slices of the electrode."""
    c = calib()
    cyc = c["cycle"]
    k = int(np.argmin(np.abs(np.asarray(cyc["t"]) - t)))
    xs = np.asarray(cyc["x"][k])
    dz = cyc["thick_mm"] / cyc["slices"]
    out = np.zeros_like(ymm)
    inside = (ymm >= 0) & (ymm < cyc["thick_mm"])
    out[inside] = np.interp(xs[(ymm[inside] / dz).astype(int)], c["dmu_x"]["x"], c["dmu_x"]["hard"])
    return out


def camera_bench(M):
    """Module 2: which camera and pinhole show the lithium across 0.4 mm (odin_battery_camera.js): the true profile at
    10 h of the twin's model, blurred and binned, with the noise of the twin's images."""
    c = calib()
    y = np.round(np.arange(-0.6, 1.0001, 0.005), 4)
    prof = {str(t): [round(float(v), 4) for v in _true_profile(t, y)] for t in (5.0, 10.0, 20.0)}
    return _bench(M, "CameraBench", dict(y=list(y), prof=prof, cams=c["camera"], band=BAND, crate=C_HOURS,
                                         electrode=list(ELECTRODE)), "camera_bench")


def _room_result(M, **kw):
    s = series(M)
    rs = rows(M)
    files = [[r["file"], f"{r['title'][:30]:30s} {r['kind']:9s} {r['pixels']} px, pinhole "
                         f"{1000 * (r.get('pinhole_m') or 0):.0f} mm, {r['t_s']:g} s"
              + (f", {r['cycle_time_h']:g} h" if r['kind'] == 'sample' else '')] for r in rs]
    return dict(have=dict(dark=bool(s["dark"]), ob=bool(s["open beam"]), times=list(s["cell"])), setup=s["setup"],
                files=files, **kw)


def _crop(img):
    n = img.shape[0]
    y = np.linspace(-7.05, 7.05, n + 1)[:-1] + 7.05 / n
    r = (y >= -2.6) & (y <= 1.8)
    step = max(1, n // 128)
    a = img[r][:, ::step].astype(float)
    hi = float(np.percentile(a, 99.5)) or 1.0
    return dict(img=[[int(min(255, 255 * v / hi)) for v in row] for row in a], y=[-2.6, 1.8])


def film_room(M):
    """Module 2: the camera room (odin_battery_room.js): the student sets the shutter, the cell (in the beam or out),
    the camera (pixels, pinhole, exposure) and the time of the cycle, takes images or films the cycle (in a thread)."""
    cam = (M._state().get("camera_bench") or {}).get("chosen") or {}
    wd = widget("FilmRoom")(ctx=dict(maja=MAJA_SETUP, chosen=cam, step=FILM_STEP, t_end=T_END),
                            state=dict(M._state().get("film_room") or {}), result=_room_result(M))
    wd.observe(lambda ch: M._save_state(film_room=dict(ch["new"])), "state")

    def work(content):
        try:
            odin = M.instrument
            odin.reset_cancel()
            setup = dict(pixels=int(content["pixels"]), pinhole=float(content["pinhole"]), t=float(content["t"]))
            if content["do"] == "image":
                _settings(odin, setup, shutter=content["shutter"], stage_x=0.5 if content["cell"] == "out" else 0.0,
                          cycle_time=float(content["time"]))
                kind = ("dark" if content["shutter"] == "closed" else
                        "open beam" if content["cell"] == "out" else f"cell {float(content['time']):g} h")
                odin.camera(setup["t"], title=kind, pixels=setup["pixels"])
                wd.result = _room_result(M, busy=False, last=_crop(odin.last_image), last_title=kind)
            else:
                times = np.round(np.arange(0, T_END + 1e-9, float(content["dt"])), 2)
                _settings(odin, setup, shutter="open", stage_x=0.0)
                for k, t in enumerate(times):
                    odin.move(cycle_time=float(t))
                    odin.camera(setup["t"], title=f"cell {t:g} h", pixels=setup["pixels"])
                    wd.result = _room_result(M, busy=True, progress=[k + 1, len(times)], last=_crop(odin.last_image),
                                             last_title=f"cell {t:g} h", msg=f"Filming: {k + 1} of {len(times)}")
                odin.move(cycle_time=0.0)
                wd.result = _room_result(M, busy=False, last=_crop(odin.last_image), last_title=f"cell {times[-1]:g} h")
        except Exception as e:                           # noqa: BLE001
            wd.result = _room_result(M, busy=False, error=html.escape(str(e)))

    def on_msg(_w, content, _b):
        if content.get("do") not in ("image", "film") or (wd.result or {}).get("busy"):
            return
        wd.result = dict(wd.result, busy=True, error="", msg="The twin computes the image (a few seconds)...")
        threading.Thread(target=work, args=(content,), daemon=True).start()
    wd.on_msg(on_msg)
    from IPython.display import display
    display(wd)
    return wd


def _need_film(what="the film of module 2"):
    import ipywidgets as w
    from IPython.display import display
    display(w.HTML(f"<i>No film yet: {what} is needed (dark, open beam, and the cell from 0 h). Take it in module 2, "
                   "then open this part again.</i>"))


def movie_bench(M):
    """Module 3: the student's film (odin_battery_movie.js): the reference, the movie of Δμ with the cycler, the
    profile probes, the whole cycle at once."""
    P = profiles(M)
    if not P:
        return _need_film()
    cyc = calib()["cycle"]
    return _bench(M, "MovieBench", dict(P=P, electrode=list(ELECTRODE), separator=list(SEPARATOR), lithium=list(LITHIUM),
                                        near=list(NEAR), far=list(FAR), current=CURRENT_MA, t_lith=cyc["t_lith"],
                                        t_delith=cyc["t_delith"], chord=CHORD_CM, band=BAND), "movie_bench")


def amount_bench(M):
    """Module 4: Δμ → x with the calibration curve, x against the charge of the cycler, the lithium left."""
    S = series_x(M)
    if not S:
        return _need_film()
    c = calib()
    cyc = c["cycle"]
    return _bench(M, "AmountBench", dict(S=S, dmu=dict(x=c["dmu_x"]["x"], hard=c["dmu_x"]["hard"]), crate=C_HOURS,
                                         current=CURRENT_MA, t_lith=cyc["t_lith"], t_delith=cyc["t_delith"], cap=CAP),
                  "amount_bench")


def method_bench(M):
    """Module 5: beam hardening (the spectrum behind the cell) and the width of the band (noise against the chord)."""
    c = calib()
    S = series_x(M)
    P = M._state().get("profiles") or {}
    cam = c["camera"]["512_10"]
    return _bench(M, "MethodBench", dict(spec=c["spectrum"], dmu=c["dmu_x"], S=S or {}, chord=CHORD_CM, R=R_DISK,
                                         sig_pix=cam["sig_pix_120"], pix=cam["pix_mm"], t_img=(P.get("setup") or MAJA_SETUP)["t"],
                                         x_lith=T_LITH / C_HOURS), "method_bench")


# --------------------------------------------------------------------------- the game: another supplier's cell
GAME_CELL = dict(t_lith=8.7, crate=10.0, x_irr=0.18, g0=1.4, keep=0.55)    # hidden: supplier B, charged at C/10
GAME_END = 24.0                                # h: the record of the game


def game_lithium(t, cell=GAME_CELL, n=20):
    """x of each slice (separator → collector) of supplier B's cell at t [h]: the model of gen_battery.lithium with
    a stronger gradient that does not fully fade (an assumption of the twin, not a measurement)."""
    z = (np.arange(n) + 0.5) / n
    x_irr_all = cell["x_irr"]
    x_rev = cell["t_lith"] / cell["crate"] - x_irr_all
    t_delith = x_rev * cell["crate"]
    w_irr = (1.6 - 1.2 * z) / np.mean(1.6 - 1.2 * z)
    if t <= cell["t_lith"]:
        x_irr = x_irr_all * min(1.0, t / (8.0 * cell["t_lith"] / 30.0))     # formed early, as in gen_battery
        mean_rev = max(0.0, (x_irr_all + x_rev) * t / cell["t_lith"] - x_irr)
        g = cell["g0"] * (1 - (1 - cell["keep"]) * mean_rev / x_rev)
        shape = np.clip(1 + g * (1 - 2 * z), 0.05, None)
        rev = mean_rev * shape / shape.mean()
    else:
        x_irr = x_irr_all
        mean_rev = x_rev * max(0.0, 1 - (t - cell["t_lith"]) / t_delith)
        g = 0.8 * (1 - mean_rev / x_rev)
        rev = np.clip(mean_rev * (1 - g * (1 - 2 * z)), 0, None)
    x = rev + x_irr * w_irr
    for k in range(n - 1):                         # a slice holds at most LiC6 (x = 1): the excess goes one slice further
        if x[k] > 1.0:
            x[k + 1] += x[k] - 1.0
            x[k] = 1.0
    return x


def game_truth():
    c = GAME_CELL
    x30 = game_lithium(c["t_lith"])
    near, far = x30[:5].mean(), x30[-5:].mean()
    return dict(x_lith=float(x30.mean()), loss=float(c["x_irr"] * CAP), far_ratio=float(far / near),
                fills=bool(far / near > 0.8), t_lith=c["t_lith"], t_delith=(c["t_lith"] / c["crate"] - c["x_irr"]) * c["crate"])


def game_measure(times, seed=None):
    """The fast twin: profiles of Δμ at the times chosen (10 min each, 512 px, pinhole 10 mm), noise of the twin."""
    c = calib()
    rng = np.random.default_rng(seed)
    cam = c["camera"]["512_10"]
    ncol = int(2 * BAND / cam["pix_mm"])
    sig = cam["sig_pix_120"] * np.sqrt(120.0 / GAME_EXPOSURE) / np.sqrt(ncol)
    y = np.round(np.arange(-0.4, 0.6, cam["pix_mm"]), 4)
    blur = cam["blur_um"] / 1e3
    fine = np.arange(-0.6, 0.8, 0.005)
    ker = np.exp(-0.5 * ((fine - fine.mean()) / blur) ** 2)
    ker /= ker.sum()
    out = []
    for t in times:
        xs = game_lithium(float(t))
        dz = 0.4 / len(xs)
        prof = np.zeros_like(fine)
        m = (fine >= 0) & (fine < 0.4)
        prof[m] = np.interp(xs[(fine[m] / dz).astype(int)], c["dmu_x"]["x"], c["dmu_x"]["hard"])
        prof = np.convolve(prof, ker, mode="same")
        p = np.interp(y, fine, prof) + rng.normal(0, sig, y.size)
        out.append([round(float(v), 4) for v in p])
    return dict(y=list(y), times=[float(t) for t in times], dmu=out, sigma=float(sig))


GAME_POINTS = dict(x=(0.04, 0.08), loss=(10.0, 25.0), slot=5)


def game_score(sent, used):
    t = game_truth()
    pts = 0
    lines = []
    ex = abs(float(sent.get("x", 99)) - t["x_lith"])
    p = 40 if ex <= GAME_POINTS["x"][0] else (20 if ex <= GAME_POINTS["x"][1] else 0)
    pts += p
    lines.append(["x at the end of the charge", f"{float(sent.get('x', 0)):.2f}", f"{t['x_lith']:.2f}", p])
    el = abs(float(sent.get("loss", 999)) - t["loss"])
    p = 40 if el <= GAME_POINTS["loss"][0] else (20 if el <= GAME_POINTS["loss"][1] else 0)
    pts += p
    lines.append(["lithium lost (mAh/g)", f"{float(sent.get('loss', 0)):.0f}", f"{t['loss']:.0f}", p])
    p = 20 if bool(sent.get("fills")) == t["fills"] else 0
    pts += p
    lines.append(["the far side filled at the end of the charge", "yes" if sent.get("fills") else "no",
                  "yes" if t["fills"] else f"no (far side {100 * t['far_ratio']:.0f} % of the near side)", p])
    left = GAME_SLOTS - used
    pts += GAME_POINTS["slot"] * left
    lines.append(["images left for the other user", str(left), "", GAME_POINTS["slot"] * left])
    return dict(points=pts, lines=lines)


def game_bench(M):
    """The game (odin_battery_game.js): place the images on the cycle of supplier B's cell, measure (fast twin), read,
    send to Fyr."""
    c = calib()
    g = M._state().get("game") or {}
    t = game_truth()
    wd = widget("GameBench")(ctx=dict(slots=GAME_SLOTS, exposure=GAME_EXPOSURE, t_lith=t["t_lith"], t_delith=t["t_delith"],
                                      t_end=GAME_END, current=CURRENT_MA * C_HOURS / GAME_CELL["crate"], cap=CAP,
                                      crate=GAME_CELL["crate"], dmu=dict(x=c["dmu_x"]["x"], hard=c["dmu_x"]["hard"]),
                                      points=GAME_POINTS),
                             state=dict(g.get("bench") or {}), result=dict(g.get("result") or {}))

    def on_state(ch):
        M._save_state(game=dict(M._state().get("game") or {}, bench=dict(ch["new"])))
    wd.observe(on_state, "state")

    def on_msg(_w, content, _b):
        g = M._state().get("game") or {}
        if content.get("do") == "measure":
            if (g.get("result") or {}).get("dmu"):
                return
            times = sorted(float(v) for v in content["times"])[:GAME_SLOTS]
            r = game_measure(times) if any(t < 0.5 for t in times) else dict(no_ref=True, times=times)
            M._save_state(game=dict(g, result=r))
            wd.result = r
        elif content.get("do") == "again":
            M._save_state(game=dict(g, result={}, sent=None, score=None))
            wd.result = {}
        elif content.get("do") == "send":
            r = dict(g.get("result") or {})
            s = game_score(content, len(r.get("times") or []))
            M._save_state(game=dict(g, sent=dict(content), score=s))
            wd.result = dict(r, score=s, truth=game_truth())
    wd.on_msg(on_msg)
    from IPython.display import display
    display(wd)
    return wd


def game_epilogue(M):
    import ipywidgets as w
    from IPython.display import display
    g = M._state().get("game") or {}
    s = g.get("score")
    if not s:
        display(w.HTML("<i>Send your answer to Fyr in the game above: its score shows here.</i>"))
        return
    t = game_truth()
    display(w.HTML(maja_html(
        f"Your score: <b>{s['points']}</b> points. Supplier B's electrode was charged at C/{GAME_CELL['crate']:g}: its "
        f"far side held only {100 * t['far_ratio']:.0f} % of the lithium of the near side at the end of the charge, and "
        f"{t['loss']:.0f} mAh/g stayed in the electrode. A faster charge leaves a gradient that a slow one smooths out: "
        "that is what Fyr must weigh against the extra thickness.", "Fyr")))


# --------------------------------------------------------------------------- the measuring step, the files
def panel(M):
    film_room(M)
    files_box(M)


def nicos_box(M):
    import ipywidgets as w
    from IPython.display import display
    try:
        import nb_tools
        nb_tools.nicos("odin")
    except Exception:                                    # noqa: BLE001
        display(w.HTML("<i>Open NICOS from the app (tab Instrument).</i>"))
    files_box(M)


def checklist_html(M):
    s = series(M)
    t = list(s["cell"])
    st = s["setup"]
    items = [("dark", "shutter closed", bool(s["dark"])),
             ("open beam", "cell out of the beam (stage x = 500 mm)", bool(s["open beam"])),
             ("pristine cell", "the cell at 0 h of its cycle: the reference", 0.0 in s["cell"]),
             ("the film", "the cell every few hours, through the lithiation (to 30 h) and to the end (55 h)",
              len(t) >= 8 and max(t or [0]) >= 50)]
    out = (f"<div style='font-size:12.5px;margin:2px 0 4px'>Setup of the series: {st['pixels']} pixels, pinhole "
           f"{1000 * st['pinhole']:.0f} mm, {st['t']:g} s per image.</div><table class='stl-tbl'><tr><th>image</th>"
           "<th>how</th><th>taken</th></tr>")
    for name, how, ok in items:
        got = (f"{len(t)} times: " + ", ".join(f"{v:g}" for v in t[:14]) + (" ..." if len(t) > 14 else "")) \
            if name == "the film" else ("yes" if ok else "not yet")
        out += f"<tr><td><b>{name}</b></td><td>{how}</td><td class='{'stl-ok' if ok else 'stl-no'}'>{got}</td></tr>"
    return out + "</table>"


def files_box(M):
    """The checklist of the film and the files of the proposal folder, with Refresh, Rename and Delete."""
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    style = "<style>" + css() + "</style>"
    check = w.HTML()
    out = w.Output()
    btn = w.Button(description="Refresh my files", icon="refresh", layout=w.Layout(width="auto"))
    pick = w.Dropdown(description="File", layout=w.Layout(width="420px"), style={"description_width": "40px"})
    new = w.Text(placeholder="new title", layout=w.Layout(width="240px"))
    ren = w.Button(description="Rename", icon="pencil", layout=w.Layout(width="auto"))
    dele = w.Button(description="Delete this file", icon="trash", layout=w.Layout(width="auto"))
    msg = w.HTML()
    armed = {}

    def show(_=None):
        check.value = style + "<div class='stl' style='padding:8px 12px'><b>The film</b>" + checklist_html(M) + "</div>"
        with into(out):
            rs = rows(M)
            if not rs:
                print("No image yet in the folder of proposal", M.proposal)
            for r in rs:
                tt = f"{r['cycle_time_h']:5g} h" if r["kind"] == "sample" else "       "
                print(f"{r['file']}  {r['title'][:28]:28s} {r['kind']:9s} {r['pixels']} px  pinhole "
                      f"{1000 * (r.get('pinhole_m') or 0):.0f} mm  {r['t_s']:5g} s  {tt}")
        pick.options = [("(choose a file)", "")] + [(f"{r['file']}: {r['title'][:40]}", r["file"]) for r in reversed(rows(M))]

    def on_ren(_):
        if not pick.value or not new.value.strip():
            msg.value = "Choose a file and type its new title."
            return
        import h5py
        path = os.path.join(M.folder, os.path.basename(pick.value))
        times = os.stat(path)
        with h5py.File(path, "r+") as f:
            if "entry/title" in f:
                del f["entry/title"]
            f["entry/title"] = new.value.strip()[:80]
        os.utime(path, (times.st_atime, times.st_mtime))
        msg.value = f"{pick.value} is now <b>{html.escape(new.value.strip())}</b>."
        new.value = ""
        show()

    def on_del(_):
        if not pick.value:
            msg.value = "Choose a file in the list first."
            return
        if not armed.get(pick.value):
            armed.clear()
            armed[pick.value] = True
            msg.value = "Click <b>Delete this file</b> again to confirm: it cannot be undone."
            return
        armed.clear()
        path = os.path.join(M.folder, os.path.basename(pick.value))
        if os.path.isfile(path):
            os.remove(path)
        msg.value = f"{pick.value} deleted."
        show()

    btn.on_click(show)
    ren.on_click(on_ren)
    dele.on_click(on_del)
    show()
    display(w.VBox([check, w.HTML("<b>Your files</b> (the folder of your proposal, read from the files):"), out,
                    w.HBox([btn]), w.HBox([pick, new, ren, dele]), msg]))


# --------------------------------------------------------------------------- figures
def so_far_figure(M, module):
    """The figure of the "Before this module" box, from the student's own film where there is one."""
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    if module in ("m1_contrast", "m2_film", "m6_game"):
        return
    P = M._state().get("profiles")
    if not P:
        return
    view = live_view.FigureImage()
    with view:
        fig, ax = plt.subplots(figsize=(8.4, 3.2))
        t = np.asarray(P["times"])
        y = np.asarray(P["y"])
        im = ax.pcolormesh(t, y, np.asarray(P["dmu"]).T, cmap="viridis", vmin=0, vmax=1.2, shading="nearest")
        for v in ELECTRODE:
            ax.axhline(v, color="w", lw=0.8)
        fig.colorbar(im, ax=ax, label="Δμ (cm⁻¹)")
        ax.set(ylim=(-0.4, 0.6), xlabel="time of the cycle (h)", ylabel="y, depth from the separator (mm)",
               title="Your film: the change of attenuation since 0 h, across the electrode (between the white lines)")
        plt.tight_layout()
    display(view)


# --------------------------------------------------------------------------- the characters
_FACE = ('<svg viewBox="0 0 64 64" width="58" height="58"><circle cx="32" cy="32" r="32" fill="{bg}"/>'
         '<path d="M10 60c3-13 12-18 22-18s19 5 22 18" fill="{shirt}"/><circle cx="32" cy="29" r="12" fill="#F1C7A5"/>'
         '<path d="M20 27c0-9 5-14 12-14s12 5 12 14c-3-5-7-7-12-7s-9 2-12 7z" fill="{hair}"/>'
         '<circle cx="28" cy="29" r="1.4" fill="#2B2B2B"/><circle cx="36" cy="29" r="1.4" fill="#2B2B2B"/>'
         '<path d="M28.5 35c2 1.6 5 1.6 7 0" stroke="#B5634B" stroke-width="1.5" fill="none" stroke-linecap="round"/>'
         '</svg>')
_FYR = ('<svg viewBox="0 0 64 64" width="58" height="58"><circle cx="32" cy="32" r="32" fill="#0F3B4A"/>'
        '<rect x="21" y="18" width="22" height="34" rx="3" fill="none" stroke="#E8EEF2" stroke-width="2.4"/>'
        '<rect x="27" y="13" width="10" height="5" rx="1" fill="#E8EEF2"/>'
        '<path d="M34 24 L27 36 L32 36 L29 46 L37 32 L32 32 Z" fill="#F2C230"/></svg>')


def _maja_face():
    import i18n                                   # (the icon the teacher of a class chose, if any)
    return i18n.face("odin", _maja_portrait())


def _maja_portrait():
    p = ODIN.parent / "app" / "shell" / "maja.svg"
    try:
        return p.read_text(encoding="utf-8").strip().replace("<svg ", '<svg width="58" height="58" ', 1)
    except OSError:
        return _FACE.format(bg="#DDEBF7", shirt="#1B5E9A", hair="#8A5A2B")


CHARACTERS = {
    "Maja": dict(name="Maja Holm", role="instrument scientist of ODIN, your mentor", face=None, color="#1B5E9A"),
    "Fyr": dict(name="Fyr · Storage", role="the battery department of the Fyr Energy Island, your client", face=_FYR,
                color="#0F6B7A"),
}
CHAR_CSS = """<style>
.ch {display:flex; gap:12px; align-items:flex-start; margin:10px 0}
.ch-av {flex:0 0 58px; filter:drop-shadow(0 2px 4px rgba(0,0,0,.18))}
.ch-b {position:relative; background:#fff; border:1px solid #D5D9D1; border-radius:14px; padding:9px 14px;
  line-height:1.55; box-shadow:0 2px 8px rgba(0,0,0,.06)}
.ch-b:before {content:""; position:absolute; left:-8px; top:18px; width:14px; height:14px; background:#fff;
  border-left:1px solid #D5D9D1; border-bottom:1px solid #D5D9D1; transform:rotate(45deg)}
.ch-n {font-weight:700; font-size:13px} .ch-n span {font-weight:400; color:#6C7A86; margin-left:6px; font-size:12px}
html[data-theme="dark"] .ch-b, html[data-theme="dark"] .ch-b b, html[data-theme="dark"] .ch-b strong {color:#1B1F24}
</style>"""


def maja_html(text, who="Maja"):
    c = CHARACTERS.get(who) or dict(name=who, role="", face=None, color="#555")
    face = c["face"] or (_maja_face() if who == "Maja" else _FACE.format(bg="#EEE", shirt="#888", hair="#555"))
    return (CHAR_CSS + f"<div class='ch'><div class='ch-av'>{face}</div><div class='ch-b'>"
            f"<div class='ch-n' style='color:{c['color']}'>{c['name']}<span>{c['role']}</span></div>"
            f"<div>{text}</div></div></div>")


def maja(text, who="Maja"):
    import ipywidgets as w
    from IPython.display import display
    display(w.HTML(maja_html(text, who)))


def symbols(rows_, title="The symbols of this part"):
    """A box that defines every symbol before its first use (her rules of 2026-12-17): [(symbol, formula, words, unit,
    example)], the example with numbers of this cell."""
    import ipywidgets as w
    from IPython.display import display
    body = "".join(f"<tr><td style='font-weight:700;white-space:nowrap'>{s}</td><td style='white-space:nowrap'>{f}</td>"
                   f"<td>{d}</td><td style='white-space:nowrap'>{u}</td><td>{e}</td></tr>" for s, f, d, u, e in rows_)
    display(w.HTML("<style>" + css() + "</style><div class='stl bat-sym'><div class='stl-h'>" + title + "</div>"
                   "<table class='stl-tbl'><tr><th>symbol</th><th>formula</th><th>what it is</th><th>unit</th>"
                   "<th>example</th></tr>" + body + "</table></div>"))


# the free block "My own analysis" (module_page.Experiment.free_analysis)
FREE_GIVEN = r"""
import os
import numpy as np, matplotlib.pyplot as plt
s = M.kit.series(M)                   # your film: {"dark", "open beam": path, "cell": {time h: path}, "setup"}
P = M.kit.profiles(M)                 # your profiles: y (mm), times (h), dmu [time][y] (cm⁻¹)
print(len(s["cell"]), "images of the cell")
"""
FREE_HELP = r"""
Already loaded: `s` (the paths of your film), `P` (your profiles), `np`, `plt`. Useful:

| Call | Gives |
|---|---|
| `M.kit.x_of_dmu(dmu)` | x in LixC6 from Δμ (cm⁻¹), with the spectrum behind the cell |
| `M.kit.x_charge(t)` | x the charge of the cycler would give at the time t (h) |
| `M.kit.series_x(M)` | the mean Δμ and x of the electrode at each time of your film |
"""
