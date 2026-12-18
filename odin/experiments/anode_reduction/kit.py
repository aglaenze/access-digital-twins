"""What the module pages of "Where has the fuel-cell anode been reduced?" share at run time (module_page.Module.kit).

  * instrument(M): the virtual ODIN, writing in the student's proposal folder; the sample changer holds the three holders
    (standards 0 and 52 %, standards 11 and 92 %, the bars reduced at 700 °C: loaded and reference);
  * the files of the proposal: series(M) sorts them into dark, open beam and the three holders (histogram mode of the
    Timepix3, WFM δ = 0.30 m, pinhole 30 mm: the setup of module 2);
  * the catch-up (NEEDS, have, make): the series of module 3, counted by Maja if missing;
  * analysis(M): Σ(λ) of every bar and area, the edge heights and their errors, the calibration on the standards, the
    reduction degrees, the whole-spectrum method and the maps, all from the student's own files (odin_phases);
  * truth(M): the right answers (the weighing, the edges, the resolution, the reduction degrees of the sample);
  * the benches (anywidget: odin_anode_*.js, odin_anode.css with the classes of odin_steel.css): phase_bench,
    res_bench, room (the holder room), cal_bench, map_bench, method_bench, game_bench;
  * panel(M), nicos_box(M), files_box(M), so_far_figure(M, module), the characters (maja).

The calibration of the benches (calib.json) comes from the twin itself (gen_calib.py): NCrystal for the curves of
modules 1 and 2; counts of the twin for the noise of the time planner and of the game.
"""
import html
import json
import os
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ODIN = HERE.parent.parent
TRUTH_VERSION = 1
SAMPLE = "anode_loaded_700C"
HOLDERS = {"anode_standards_a": "standards 0 % and 52 %", "anode_standards_b": "standards 11 % and 92 %",
           "anode_loaded_700C": "reduced at 700 °C: loaded and reference"}
SETTINGS = dict(choppers="wfm", wfm_delta=0.30, pinhole=0.03, diffuser="in")
T_NEED = 3600.0                   # s: the series needs one hour of the open beam and of each holder (any split)
T_DARK = 60.0
STANDARDS = {"std0": ("anode_standards_a", "top", 0.0), "std11": ("anode_standards_b", "top", 0.11),
             "std52": ("anode_standards_a", "bottom", 0.52), "std92": ("anode_standards_b", "bottom", 0.92)}
AREAS = {"A": (-6.75, 2.75, 0.75, 6.25), "B": (3.25, 6.75, 0.75, 6.25), "ref": (-6.75, 6.75, -6.25, -0.75),
         "A_top": (-6.75, 2.75, 4.75, 6.25), "A_mid": (-6.75, 2.75, 2.75, 4.25), "A_bot": (-6.75, 2.75, 0.75, 2.25)}
AREA_NAMES = {"A": "A: bent part (x from −7 to 3 mm)", "B": "B: beyond the load point (x > 3 mm)",
              "ref": "reference bar (no load)", "A_top": "A, top slice (stretched)", "A_mid": "A, middle slice",
              "A_bot": "A, bottom slice (compressed)"}
USE = ("NiO(220)", "Ni(200)")     # the two edges of the method (Makowska et al.)
H_C, L_DET, PULSE_MS = 3956.03, 60.5, 2.86
# the bars (odin/samples/gen_anode.py) and the weighing
LENGTH, HEIGHT, THICK = 20.0, 6.0, 0.9
W_NIO, P0, RHO_NIO, RHO_YSZ = 0.56, 0.15, 6.807, 6.112
M_O, M_NIO = 16.00, 74.69
GAME_BUDGET_MIN = 180.0
GAME_POINTS = ((0.03, 50), (0.06, 25))          # |r sent − r true| ≤ … → points, for each of the two areas


def calib():
    with open(HERE / "calib.json", encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------------------------------- the instrument and the files
def instrument(M):
    from odin_virtual import VirtualOdin
    odin = VirtualOdin(session=os.environ.get("ODIN_SESSION", "student"))
    odin.use_folder(M.folder)
    if M.sample:
        odin.move(sample=M.sample)
    return odin


def rows(M, folder=None):
    """The histogram files of the Timepix3 in the folder, oldest first."""
    import odin_reduction as red
    return [r for r in red.measurements(folder or M.folder) if r.get("detector") == "tof histogram"]


def setup_ok(r):
    return (r.get("choppers") == "wfm" and abs((r.get("wfm_delta_m") or 0) - SETTINGS["wfm_delta"]) < 1e-3
            and abs((r.get("pinhole_m") or 0) - SETTINGS["pinhole"]) < 1e-4)


_NAMES = {}


def holder_of(r):
    """The holder of a row: the files keep the name of the sample, not its key."""
    if not _NAMES:
        import sample_library as sl
        lib = sl.load("odin")
        _NAMES.update({lib[k]["name"]: k for k in HOLDERS if k in lib})
    s = r.get("sample")
    return s if s in HOLDERS else _NAMES.get(s)


def classify(rs):
    """{dark, open beam, <holder>...: [rows]} (the setup of the series only; the dark whatever the setup)."""
    out = {"dark": [], "open beam": [], **{h: [] for h in HOLDERS}}
    for r in rs:
        if r["kind"] == "dark":
            out["dark"].append(r)
        elif not setup_ok(r):
            continue
        elif r["kind"] == "open beam":
            out["open beam"].append(r)
        elif r["kind"] == "sample" and holder_of(r):
            out[holder_of(r)].append(r)
    return out


def seconds(rs):
    return float(sum(r.get("t_s") or 0 for r in rs))


def series(M, folder=None):
    """The paths of the series: {kind: [paths]} (all the files of each kind: they add up; the latest dark)."""
    folder = folder or M.folder
    c = classify(rows(M, folder))
    return {k: [os.path.join(folder, r["file"]) for r in (v[-1:] if k == "dark" else v)] for k, v in c.items()}


NEEDS = {"series": dict(text="the series of module 3 (WFM, δ = 0.30 m, pinhole 30 mm, histogram mode): a dark of 60 s, "
                             "then one hour each of the open beam and of the three holders")}


def complete(M):
    c = classify(rows(M))
    return bool(c["dark"]) and all(seconds(c[k]) >= T_NEED - 1 for k in ("open beam", *HOLDERS))


def have(M, key):
    if key == "series":
        return complete(M)
    raise KeyError(key)


def _count(odin, holder, shutter, out, t, title):
    odin.move(sample=holder, shutter=shutter, stage_x=0.5 if out else 0.0, **SETTINGS)
    return odin.tof_image(t, title=title)


def make(M, key, say):
    """Counts what is missing of the series, as module 3 does (titles marked "(Maja)")."""
    if key != "series":
        raise KeyError(key)
    odin = M.instrument
    c = classify(rows(M))
    try:
        if not c["dark"]:
            say("Maja: the dark, 60 s")
            _count(odin, SAMPLE, "closed", False, T_DARK, "dark (Maja)")
        for k in ("open beam", *HOLDERS):
            left = T_NEED - seconds(c[k])
            if left > 1:
                say(f"Maja: {k if k == 'open beam' else HOLDERS[k]}, {left / 60:.0f} min")
                _count(odin, SAMPLE if k == "open beam" else k, "open", k == "open beam", left,
                       f"{'open beam' if k == 'open beam' else HOLDERS[k]} (Maja)")
    finally:
        odin.move(sample=SAMPLE, shutter="closed", stage_x=0.0)


# --------------------------------------------------------------------------- the analysis of the student's files
def heights_err(lam, s, ds):
    """Edge heights and their errors from Σ(λ) ± dΣ (the band means of odin_phases.SIDES)."""
    import odin_phases as ph
    h, e = {}, {}
    for k, (lo, hi) in ph.SIDES.items():
        a = (lam >= lo[0]) & (lam <= lo[1])
        b = (lam >= hi[0]) & (lam <= hi[1])
        h[k] = float(np.nanmean(s[a]) - np.nanmean(s[b]))
        e[k] = float(np.sqrt(np.nansum(ds[a] ** 2) / a.sum() ** 2 + np.nansum(ds[b] ** 2) / b.sum() ** 2))
    return h, e


def r_from(h, e, cal, use=USE):
    """r and its error (counting) from edge heights: each edge r = (h − a) / b, the mean of the edges used."""
    rs = [(h[k] - cal[k][0]) / cal[k][1] for k in use]
    es = [e[k] / abs(cal[k][1]) for k in use]
    return float(np.mean(rs)), float(np.sqrt(np.sum(np.square(es))) / len(use))


def _key(s):
    return "|".join(os.path.basename(p) for k in ("dark", "open beam", *HOLDERS) for p in s[k])


def _r(a, n=4):
    return [None if not np.isfinite(v) else round(float(v), n) for v in np.asarray(a, float)]


def analysis(M, say=None):
    """Everything the benches show from the student's own series (kept in the state of the proposal: reading the
    files takes a minute). None when the series is not complete."""
    import odin_phases as ph
    if not complete(M):
        return None
    s = series(M)
    key = _key(s)
    st = M._state().get("analysis") or {}
    if st.get("key") == key:
        return st
    cubes = {}
    for h in HOLDERS:
        if say:
            say(f"reading the holder '{HOLDERS[h]}'")
        cubes[h] = ph.Cube(s[h], s["open beam"], s["dark"][0])
    lam = cubes[SAMPLE].lam
    spec, H, E = {}, {}, {}
    for k, (holder, bar, r) in STANDARDS.items():
        sg, dsg = cubes[holder].region_sigma(ph.BARS[bar])
        spec[k] = dict(s=_r(sg), ds=_r(dsg, 5), r=r)
        H[k], E[k] = heights_err(lam, sg, dsg)
    for k, rect in AREAS.items():
        sg, dsg = cubes[SAMPLE].region_sigma(rect)
        spec[k] = dict(s=_r(sg), ds=_r(dsg, 5))
        H[k], E[k] = heights_err(lam, sg, dsg)
    std = list(STANDARDS)
    cal = ph.calibrate([STANDARDS[k][2] for k in std], [H[k] for k in std])
    cal = {k: [float(v[0]), float(v[1])] for k, v in cal.items()}
    r = {k: r_from(H[k], E[k], cal) for k in AREAS}
    # the whole spectrum (unmixing between the standards 0 % and 92 %), with its counting error
    s0, s1 = np.asarray(spec["std0"]["s"], float), np.asarray(spec["std92"]["s"], float)
    win = (lam >= 2.8) & (lam <= 4.4)
    d = ((s1 - s0) / 0.92)[win]
    um = {}
    for k in AREAS:
        y = np.asarray(spec[k]["s"], float)[win] - s0[win]
        dy = np.asarray(spec[k]["ds"], float)[win]
        ok = np.isfinite(y) & np.isfinite(dy)
        sdd = np.sum(d[ok] ** 2)
        um[k] = [float(np.sum(d[ok] * y[ok]) / sdd), float(np.sqrt(np.sum(d[ok] ** 2 * dy[ok] ** 2)) / sdd)]
    # the maps: r in cells of b × 0.5 mm, b = 1 to 5
    maps = {}
    c = cubes[SAMPLE]
    for b in (1, 2, 3, 4, 5):
        sb = c.sigma(block=b)
        rb, _ = ph.reduction(ph.edge_heights(lam, sb), {k: tuple(v) for k, v in cal.items()})
        maps[str(b)] = [_r(row, 3) for row in rb]
    out = dict(key=key, lam=_r(lam), spec=spec, heights=H, herr=E, cal=cal, r=r, unmix=um, maps=maps,
               t={k: seconds(v) for k, v in classify(rows(M)).items()}, field=ph.FIELD, cell=ph.CELL)
    M._save_state(analysis=out)
    return out


def mine(M, area="ref", what="r"):
    """A value of the student's own analysis (nan before it): r / dr of an area, um / dum (whole spectrum)."""
    a = M._state().get("analysis") or {}
    if not a:
        return float("nan")
    if what == "r":
        return float(a["r"][area][0])
    if what == "dr":
        return float(a["r"][area][1])
    if what == "um":
        return float(a["unmix"][area][0])
    if what == "dum":
        return float(a["unmix"][area][1])
    raise KeyError(what)


def slices_state(M):
    """What the student read on the map (map_bench state): {area: r}."""
    return (M._state().get("map_bench") or {}).get("read") or {}


# --------------------------------------------------------------------------- the true values
def bar_mass_g():
    rho = 1 / (W_NIO / RHO_NIO + (1 - W_NIO) / RHO_YSZ)
    return LENGTH * HEIGHT * THICK * 1e-3 * (1 - P0) * rho


def weighed():
    """The four standards as the lab weighed them: m0 before, m after the reduction (g), the true r."""
    m0 = bar_mass_g()
    k = W_NIO * M_O / M_NIO                     # the mass lost per unit of r, as a fraction of m0
    rng = np.random.default_rng(1280)
    out = []
    for name, r in (("bar 1", 0.52), ("bar 2", 0.0), ("bar 3", 0.92), ("bar 4", 0.11)):
        m0_ = m0 * (1 + 0.01 * rng.normal())    # the bars differ a little
        out.append(dict(name=name, r=r, m0=round(m0_, 4), m=round(m0_ * (1 - k * r), 4)))
    return out, k


def truth(M):
    """The right answers (never written in the pages)."""
    import sys
    sys.path.insert(0, str(ODIN / "samples"))
    import gen_anode as ga
    c = calib()
    w, k = weighed()
    a_nio, a_ni = 4.177, 3.524
    out = dict(a_nio=a_nio, a_ni=a_ni, d_ni111=a_ni / np.sqrt(3), edge_ni111=2 * a_ni / np.sqrt(3),
               d_ni200=a_ni / 2, edge_ni200=a_ni, d_nio220=a_nio / np.sqrt(8), edge_nio220=2 * a_nio / np.sqrt(8),
               edge_nio200=a_nio, gap=a_nio - 2 * a_ni / np.sqrt(3), k_mass=k, m0_1=w[0]["m0"], m_1=w[0]["m"],
               r_1=w[0]["r"], dm_1=w[0]["m0"] - w[0]["m"],
               dlam_nat=H_C * PULSE_MS * 1e-3 / L_DET)
    out["res_need"] = out["gap"] / (0.5 * (out["edge_nio200"] + out["edge_ni111"]))
    out["res_nat"] = out["dlam_nat"] / 4.12
    xs, ys, R = ga.bent_map()
    for key, (x0, x1, y0, y1) in AREAS.items():
        if key == "ref":
            out["r_ref"] = 0.27
            out["r_ref_pc"] = 27.0
            continue
        m = (xs[:, None] >= x0) & (xs[:, None] <= x1) & (ys[None, :] + ga.Y_TOP >= y0) & (ys[None, :] + ga.Y_TOP <= y1)
        out[f"r_{key}"] = float(R[m].mean())
    n = c["noise"]
    out["noise_cell_1h"] = n["r_cell_1h"]
    cells = lambda a: round((a[1] - a[0]) / 0.5) * round((a[3] - a[2]) / 0.5)
    for key in ("A", "B", "ref"):
        out[f"cells_{key}"] = cells(AREAS[key])
        out[f"sig1h_{key}"] = n["r_cell_1h"] / np.sqrt(cells(AREAS[key]))
    out["t_B_3pc_min"] = 60 * (out["sig1h_B"] / 0.03) ** 2
    return {k: (float(v) if isinstance(v, (np.floating, float, int)) else v) for k, v in out.items()}


# --------------------------------------------------------------------------- the benches (anywidget)
_WIDGETS = {}
BENCHES = {"PhaseBench": "odin_anode_phase.js", "ResBench": "odin_anode_res.js", "HolderRoom": "odin_anode_room.js",
           "CalBench": "odin_anode_cal.js", "MapBench": "odin_anode_map.js", "MethodBench": "odin_anode_method.js",
           "GameBench": "odin_anode_game.js"}


def css():
    return "\n".join((ODIN / f).read_text(encoding="utf-8") for f in ("odin_console.css", "odin_steel.css",
                                                                      "odin_anode.css"))


def widget(name):
    if not _WIDGETS:
        import anywidget
        import traitlets
        c = css()
        for n, js in BENCHES.items():
            _WIDGETS[n] = type(n, (anywidget.AnyWidget,), dict(
                __doc__=f"A bench of the anode modules ({js}).", _esm=ODIN / js, _css=c,
                ctx=traitlets.Dict().tag(sync=True), state=traitlets.Dict().tag(sync=True),
                result=traitlets.Dict().tag(sync=True)))
    return _WIDGETS[name]


def _bench(M, name, ctx, key, result=None):
    from IPython.display import display
    wd = widget(name)(ctx=ctx, state=dict(M._state().get(key) or {}), result=result or {})
    wd.observe(lambda ch: M._save_state(**{key: dict(ch["new"])}), "state")
    display(wd)
    return wd


def _edges(t):
    return [dict(k="NiO(220)", lam=t["edge_nio220"], ph="NiO"), dict(k="Ni(200)", lam=t["edge_ni200"], ph="Ni"),
            dict(k="Ni(111)", lam=t["edge_ni111"], ph="Ni"), dict(k="NiO(200)", lam=t["edge_nio200"], ph="NiO")]


def phase_bench(M):
    """Module 1: Σ(λ) of a support reduced to r, phase by phase (NCrystal), and the balance of the weighing."""
    t = M.truth
    th = calib()["theory"]
    w, k = weighed()
    return _bench(M, "PhaseBench", dict(th=th, edges=_edges(t), bars=[dict(name=b["name"], m0=b["m0"], m=b["m"])
                                                                       for b in w], k=k, w_nio=W_NIO), "phase_bench")


def res_bench(M):
    """Module 2: the two edges near 4.1 Å seen with a resolution chosen by the student; the pulse of ESS."""
    t = M.truth
    th = calib()["theory"]
    return _bench(M, "ResBench", dict(th=th, edges=_edges(t), L=L_DET, pulse=PULSE_MS, wfm=0.0019 * 2.355,
                                      nat=0.02 * 2.355), "res_bench")


def cal_bench(M):
    """Module 4: the student's own standards: heights read on each edge, the calibration line, the reference bar."""
    import ipywidgets as w
    from IPython.display import display
    a = analysis(M)
    if not a:
        display(w.HTML("<i>Your series is not complete yet: count it in module 3 (or let Maja do it), then press "
                       "<b>Read my series</b> again.</i>"))
        return None
    import odin_phases as ph
    return _bench(M, "CalBench", dict(lam=a["lam"], spec={k: a["spec"][k] for k in (*STANDARDS, "ref")},
                                      r={k: v[2] for k, v in STANDARDS.items()}, H=a["heights"], E=a["herr"],
                                      cal=a["cal"], sides={k: [list(v[0]), list(v[1])] for k, v in ph.SIDES.items()},
                                      use=list(USE), edges=_edges(M.truth)), "cal_bench")


def map_bench(M):
    """Module 5: the map of the reduction degree of the loaded holder, the areas and the slices."""
    import ipywidgets as w
    from IPython.display import display
    a = analysis(M)
    if not a:
        display(w.HTML("<i>No series yet: count it in module 3 (or let Maja do it) and read it in module 4.</i>"))
        return None
    return _bench(M, "MapBench", dict(maps=a["maps"], field=a["field"], cell=a["cell"], areas=AREAS, names=AREA_NAMES,
                                      r=a["r"], clamp=-7.0, load=3.0), "map_bench")


def method_bench(M):
    """Module 6: which edges, edge heights or the whole spectrum, the size of the cells."""
    import ipywidgets as w
    from IPython.display import display
    a = analysis(M)
    if not a:
        display(w.HTML("<i>No series yet: count it in module 3 (or let Maja do it).</i>"))
        return None
    noise = calib()["noise"]
    return _bench(M, "MethodBench", dict(H=a["heights"], E=a["herr"], cal=a["cal"], r_std={k: v[2] for k, v in
                                                                                             STANDARDS.items()},
                                         unmix=a["unmix"], names=AREA_NAMES, maps=a["maps"], field=a["field"],
                                         cell=a["cell"], ref=AREAS["ref"], edges=_edges(M.truth),
                                         blk_twin=noise["r_block_1h"], t_h=a["t"].get(SAMPLE, 3600) / 3600),
                  "method_bench")


def read_step(M, then):
    """"Read my series": reads the files (a minute the first time), then the bench `then`."""
    import threading
    import ipywidgets as w
    from IPython.display import display
    out = w.Output()
    btn = w.Button(description="Read my series", icon="line-chart", button_style="primary",
                   layout=w.Layout(width="auto"))
    msg = w.HTML()

    def show():
        from page_output import into
        with into(out):
            then(M)

    def go(_=None):
        if not complete(M):
            c = classify(rows(M))
            miss = [("the dark" if k == "dark" else ("the open beam" if k == "open beam" else HOLDERS[k]))
                    + ("" if k == "dark" else f" ({seconds(c[k]) / 60:.0f} of 60 min)")
                    for k in ("dark", "open beam", *HOLDERS)
                    if (not c[k] if k == "dark" else seconds(c[k]) < T_NEED - 1)]
            msg.value = "Not yet: missing " + "; ".join(miss) + " (module 3, the holder room)."
            return
        btn.disabled = True
        msg.value = "Reading your files: a minute the first time..."

        def work():
            try:
                analysis(M, say=lambda s_: setattr(msg, "value", f"Reading your files: {html.escape(s_)}..."))
                msg.value = ""
                show()
            except Exception as e:                       # noqa: BLE001
                msg.value = f"The analysis failed: {html.escape(str(e))}"
            finally:
                btn.disabled = False
        threading.Thread(target=work, daemon=True).start()

    btn.on_click(go)
    display(w.VBox([w.HBox([btn]), msg, out]))
    st = M._state().get("analysis") or {}
    if complete(M) and st.get("key") == _key(series(M)):
        show()


# --------------------------------------------------------------------------- the holder room (module 3)
def _room_result(M, **kw):
    c = classify(rows(M))
    return dict(t={k: seconds(v) for k, v in c.items()}, n={k: len(v) for k, v in c.items()},
                files=[[r["file"], f"{r['title'][:38]:38s} {r['kind']:9s} {r['t_s'] / 60:5.1f} min"] for r in rows(M)],
                **kw)


def _thumb(odin):
    """The last image, 64 × 64, scaled to 0-255 (y upward: row 0 at the bottom)."""
    im = np.asarray(odin.last_image, float)
    n = im.shape[0] // 64
    im = im[:64 * n, :64 * n].reshape(64, n, 64, n).sum(axis=(1, 3))
    lo, hi = np.percentile(im, 0.5), np.percentile(im, 99.5)     # stretched: the bars take a few % of the beam
    return [[int(v) for v in row] for row in np.clip(255 * (im - lo) / max(hi - lo, 1e-9), 0, 255)]


def room(M):
    """Module 3: the holder room (odin_anode_room.js): ODIN set as module 2 chose (SETTINGS, fixed); the student
    chooses the holder, the shutter, in or out of the beam, the time, and counts (histogram mode, in a thread)."""
    import threading
    from IPython.display import display
    t = M.truth
    ctx = dict(holders=[dict(key=k, label=v) for k, v in HOLDERS.items()], need=T_NEED, dark=T_DARK,
               times=[60, 600, 1800, 3600], sig1h={"whole bar": t["sig1h_ref"], "area A": t["sig1h_A"],
                                                   "area B": t["sig1h_B"], "a cell of 1.5 mm": t["noise_cell_1h"] / 3})
    wd = widget("HolderRoom")(ctx=ctx, state=dict(M._state().get("room") or {}), result=_room_result(M))
    wd.observe(lambda ch: M._save_state(room=dict(ch["new"])), "state")

    def work(content):
        try:
            odin = M.instrument
            odin.reset_cancel()
            shut, out_, holder = content["shutter"], bool(content.get("out")), content["holder"]
            tt = float(T_DARK if shut == "closed" else content["t"])
            title = "dark" if shut == "closed" else ("open beam" if out_ else HOLDERS.get(holder, holder))
            _count(odin, holder, shut, out_, tt, title)
            wd.result = _room_result(M, busy=False, image=_thumb(odin), last=title, n_last=int(odin.last_n_counts))
        except Exception as e:                           # noqa: BLE001
            wd.result = _room_result(M, busy=False, error=html.escape(str(e)))

    def on_msg(_w, content, _b):
        if content.get("do") != "count" or (wd.result or {}).get("busy"):
            return
        wd.result = dict(wd.result, busy=True, msg="Counting (a few seconds to compute)...", error="")
        threading.Thread(target=work, args=(content,), daemon=True).start()
    wd.on_msg(on_msg)
    display(wd)
    return wd


# --------------------------------------------------------------------------- the game (fast twin)
def game_truth(M):
    """The bar of Fyr's stack test: r in its bent part and beyond its load point (random, per student)."""
    g = M._state().get("game") or {}
    if "rA" not in g:
        rng = np.random.default_rng(abs(hash(M.folder)) % 2 ** 32)
        rB = float(rng.uniform(0.30, 0.42))
        g = dict(g, rB=rB, rA=float(rB + rng.uniform(0.06, 0.14)))
        M._save_state(game=g)
    return g["rA"], g["rB"]


def game_measure(M, plan, seed=None):
    """The fast twin: edge heights of the standards and of the two areas, with the noise of the twin's counts
    (calib.json: a 0.5 mm cell, 1 h, scales as 1/√(cells × t)), half of it from the sample and half from the open
    beam, independent from region to region (different pixels). plan: {t_ob, t_std, t_bar (min), reuse: bool}."""
    c = calib()
    cal = {k: tuple(v) for k, v in c["measured"]["cal"].items()}
    hc = c["noise"]["h_cell_1h"]
    rng = np.random.default_rng(seed)
    rA, rB = game_truth(M)
    t_ob, t_std, t_bar = (max(1e-3, float(plan[k])) for k in ("t_ob", "t_std", "t_bar"))
    reuse = bool(plan.get("reuse"))
    if reuse:
        t_std = 60.0
    n_std = 27 * 11
    # the noise of a height: the counts of the region in the sample and in its open beam (the pixels of different
    # regions are independent); the standards reused from module 3 were divided by its open beam of 1 h
    t_ob_std = 60.0 if reuse else t_ob

    def h(r, cells, t, tob):
        return {e: cal[e][0] + cal[e][1] * r
                + rng.normal(0, hc[e] * np.sqrt((0.5 * 60 / t + 0.5 * 60 / tob) / cells)) for e in USE}
    stds = [(r, h(r, n_std, t_std, t_ob_std)) for r in (0.0, 0.11, 0.52, 0.92)]
    fit = {e: np.polyfit([s[0] for s in stds], [s[1][e] for s in stds], 1) for e in USE}       # (b, a)
    out = {}
    for name, r, cells in (("A", rA, 19 * 11), ("B", rB, 7 * 11)):
        hh = h(r, cells, t_bar, t_ob)
        rr = [(hh[e] - fit[e][1]) / fit[e][0] for e in USE]
        out[name] = dict(r=float(np.mean(rr)), dr=float(plan_error(c, cells, t_ob, t_std, t_bar, reuse)))
    beam = (0 if reuse else 2 * t_std) + t_ob + t_bar
    return dict(areas=out, beam=beam, std=[[s[0], {e: s[1][e] for e in USE}] for s in stds],
                fit={e: [float(fit[e][1]), float(fit[e][0])] for e in USE})


def plan_error(c, cells, t_ob, t_std, t_bar, reuse=False):
    """The error of r in an area of `cells` cells for a plan (the same formula as odin_anode_game.js): the counts of
    the area in the bar and in the open beam, and the calibration line (4 standards of 27 × 11 cells, each divided by
    the open beam; a line of 4 points at r = 0, 0.11, 0.52, 0.92 is known at r ≈ 0.45 with 0.27 of the variance of one
    point). s1: the error of r in one cell of 0.5 mm, sample and open beam 1 h each (half from each)."""
    s1 = c["noise"]["r_cell_1h"]
    t_ob_std = 60.0 if reuse else t_ob
    var = 0.5 * s1 ** 2 * (60 / t_bar + 60 / t_ob) / cells + 0.27 * 0.5 * s1 ** 2 * (60 / t_std + 60 / t_ob_std) / (27 * 11)
    return float(np.sqrt(var))


def game_score(M, rA_sent, rB_sent):
    g = M._state().get("game") or {}
    rA, rB = game_truth(M)
    pts = 0
    errs = (abs(rA_sent - rA), abs(rB_sent - rB))
    for e in errs:
        pts += next((p for tol, p in GAME_POINTS if e <= tol), 0)
    left = max(0.0, GAME_BUDGET_MIN - float(g.get("beam", GAME_BUDGET_MIN)))
    bonus = int(left // 3) if all(e <= 0.06 for e in errs) else 0
    return dict(errA=errs[0], errB=errs[1], points=pts, bonus=bonus, score=pts + bonus, left=left)


_ON_SEND = []


def game_bench(M):
    c = calib()
    game_truth(M)
    g = M._state().get("game") or {}
    wd = widget("GameBench")(ctx=dict(budget=GAME_BUDGET_MIN, s1=c["noise"]["r_cell_1h"], cellsA=19 * 11,
                                      cellsB=7 * 11, nstd=27 * 11, points=[list(p) for p in GAME_POINTS],
                                      have_std=complete(M)),
                             state=dict(g.get("bench") or {}), result=dict(g.get("result") or {}))
    wd.observe(lambda ch: M._save_state(game=dict(M._state().get("game") or {}, bench=dict(ch["new"]))), "state")

    def on_msg(_w, content, _b):
        g = M._state().get("game") or {}
        if content.get("do") == "measure":
            if g.get("result"):
                return
            plan = dict(content["plan"])
            r = game_measure(M, plan)
            r["plan"] = plan
            M._save_state(game=dict(g, result=r, beam=r["beam"]))
            wd.result = r
        elif content.get("do") == "again":
            M._save_state(game=dict(g, result={}, beam=GAME_BUDGET_MIN, sent=None, score=None))
            wd.result = {}
        elif content.get("do") == "send":
            s = game_score(M, float(content["rA"]), float(content["rB"]))
            M._save_state(game=dict(g, sent=[float(content["rA"]), float(content["rB"])], score=s))
            wd.result = dict(g.get("result") or {}, sent=[float(content["rA"]), float(content["rB"])], score=s)
        for f in list(_ON_SEND):
            f()
    wd.on_msg(on_msg)
    from IPython.display import display
    display(wd)
    return wd


def game_epilogue(M):
    import ipywidgets as w
    from IPython.display import display
    box = w.HTML()

    def draw():
        g = M._state().get("game") or {}
        s = g.get("score")
        if not g.get("sent") or not s:
            box.value = "<div class='tw-note'>Send your two reduction degrees from the bench above: Fyr answers here.</div>"
            return
        rA, rB = game_truth(M)
        sA, sB = g["sent"]
        truth_ = (f"The supplier cut a twin bar of the same test and weighed its pieces: <b>{100 * rA:.0f} %</b> in the "
                  f"bent part, <b>{100 * rB:.0f} %</b> beyond the load point; you said {100 * sA:.0f} % and "
                  f"{100 * sB:.0f} %.")
        if s["points"] >= 100:
            fyr = truth_ + (" Both within 3 %: we can plan the start of the stacks from your numbers, and our supplier "
                            "will send every new batch to ODIN before it goes into a stack. Thank you.")
            maja = ("Mission accomplished. You came with a bar that cannot be cut and a question about hydrogen; you "
                    "leave with a map of where the nickel is, made from the heights of four Bragg edges, calibrated "
                    "on weighed standards, with an error bar you can defend. That is how we work at ODIN. "
                    f"<b>Your score: {s['score']} points</b> ({s['points']} for the reduction degrees, {s['bonus']} for "
                    f"the {s['left']:.0f} min of beam left).")
        elif s["points"]:
            fyr = truth_ + " In the right range, but we need ±3 % to plan the start of a stack. Could you do better?"
            maja = ("Not bad. Look at your two error bars before sending: were they below 3 %? Area B is small: it needs "
                    "more beam than A for the same error. Did the standards need beam at all? "
                    f"<b>Your score now: {s['score']} points.</b> Start again with another plan if you like.")
        else:
            fyr = truth_ + " We cannot use these numbers. Can you measure again?"
            maja = ("It happens. Compare each value with its error bar, and check the units: a reduction degree in %, "
                    f"between 0 and 100. <b>Your score now: 0 points.</b> Start again with another plan.")
        box.value = maja_html(fyr, "Fyr") + maja_html(maja, "Maja")
    _ON_SEND[:] = [draw]
    draw()
    display(box)


# --------------------------------------------------------------------------- the measuring step, the logbook
def panel(M):
    room(M)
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
    c = classify(rows(M))
    out = "<table class='stl-tbl'><tr><th>measurement</th><th>how</th><th>counted</th></tr>"
    lines = [("dark", "shutter closed", f"{len(c['dark'])} of 1", bool(c["dark"])),
             ("open beam", "holder out of the beam (stage x = 500 mm)",
              f"{seconds(c['open beam']) / 60:.0f} of 60 min", seconds(c["open beam"]) >= T_NEED - 1)]
    lines += [(v, "in the beam (stage x = 0)", f"{seconds(c[k]) / 60:.0f} of 60 min", seconds(c[k]) >= T_NEED - 1)
              for k, v in HOLDERS.items()]
    for a, b, n, ok in lines:
        out += f"<tr><td><b>{a}</b></td><td>{b}</td><td class='{'stl-ok' if ok else 'stl-no'}'>{n}{' ✓' if ok else ''}</td></tr>"
    out += "</table>"
    odd = [r for r in rows(M) if r["kind"] != "dark" and not setup_ok(r)]
    if odd:
        out += (f"<p style='font-size:12.5px'>{len(odd)} file(s) counted with another setup (not WFM δ = 0.30 m and "
                "pinhole 30 mm) are left out of the series.</p>")
    return out


def files_box(M):
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    css_ = "<style>" + (ODIN / "odin_steel.css").read_text(encoding="utf-8") + "</style>"
    check = w.HTML()
    out = w.Output()
    btn = w.Button(description="Refresh my files", icon="refresh", layout=w.Layout(width="auto"))
    pick = w.Dropdown(description="File", layout=w.Layout(width="420px"), style={"description_width": "40px"})
    dele = w.Button(description="Delete this file", icon="trash", layout=w.Layout(width="auto"))
    msg = w.HTML()
    armed = {}

    def show(_=None):
        check.value = css_ + "<div class='stl' style='padding:8px 12px'><b>The series</b>" + checklist_html(M) + "</div>"
        with into(out):
            rs = rows(M)
            if not rs:
                print("No measurement yet in the folder of proposal", M.proposal)
            for r in rs:
                print(f"{r['file']}  {r['title'][:36]:36s} {r['kind']:9s} t = {r['t_s'] / 60:5.1f} min  {r['choppers']:7s} "
                      f"δ = {r.get('wfm_delta_m') or 0:.2f} m  pinhole {1000 * (r.get('pinhole_m') or 0):.0f} mm")
        pick.options = [("(choose a file)", "")] + [(f"{r['file']}: {r['title'][:40]}", r["file"]) for r in reversed(rows(M))]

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
    dele.on_click(on_del)
    show()
    display(w.VBox([check, w.HTML("<b>Your files</b> (the folder of your proposal, read from the files):"), out,
                    w.HBox([btn]), w.HBox([pick, dele]), msg]))


# --------------------------------------------------------------------------- figures
def so_far_figure(M, module):
    """The figure of the "Before this module" box, from the student's own files where there are some."""
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    if module in ("m1_phases", "m7_game"):
        return
    view = live_view.FigureImage()
    th = calib()["theory"]
    with view:
        if module in ("m2_resolution", "m3_measure"):
            lam = np.asarray(th["lam"])
            s0, s1 = np.asarray(th["s0"]), np.asarray(th["s1"])
            fig, ax = plt.subplots(figsize=(8.4, 3.0))
            for r, col in ((0.0, "tab:blue"), (0.5, "0.45"), (1.0, "tab:orange")):
                ax.plot(lam, s0 + r * (s1 - s0), color=col, lw=1.6, label=f"r = {100 * r:.0f} %")
            for e in _edges(M.truth):
                ax.axvline(e["lam"], color="tab:blue" if e["ph"] == "NiO" else "tab:orange", ls=":", lw=1)
            ax.set(xlabel="wavelength λ (Å)", ylabel="attenuation Σ (cm⁻¹)", xlim=(2.7, 4.5),
                   title="Module 1: Σ(λ) of the support, a straight line in r at every wavelength (NCrystal)")
            ax.legend(fontsize=9, loc="upper left")
            ax.grid(alpha=0.3)
        else:
            a = analysis(M)
            if not a:
                plt.close("all")
                return
            fig, ax = plt.subplots(figsize=(8.4, 3.2))
            lam = np.asarray(a["lam"], float)
            for k, col in (("std0", "#2166AC"), ("std11", "#67A9CF"), ("std52", "#EF8A62"), ("std92", "#B2182B")):
                ax.plot(lam, np.asarray(a["spec"][k]["s"], float), color=col, lw=1.2,
                        label=f"standard {100 * STANDARDS[k][2]:.0f} %")
            ax.plot(lam, np.asarray(a["spec"]["ref"]["s"], float), color="k", lw=1.6, label="reference bar")
            ax.set(xlabel="wavelength λ (Å)", ylabel="attenuation Σ (cm⁻¹)", xlim=(2.7, 4.5),
                   title=f"Your series: the reference bar at r = {100 * a['r']['ref'][0]:.1f} ± {100 * a['r']['ref'][1]:.1f} %")
            ax.legend(fontsize=8, ncol=3, loc="upper left")
            ax.grid(alpha=0.3)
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
        '<rect x="17" y="20" width="30" height="26" rx="3" fill="none" stroke="#E8EEF2" stroke-width="2.2"/>'
        '<path d="M17 28h30M17 36h30" stroke="#E8EEF2" stroke-width="1.6"/>'
        '<circle cx="24" cy="14" r="3" fill="#4FA3E0"/><circle cx="31" cy="11" r="2.2" fill="#4FA3E0"/>'
        '<circle cx="38" cy="14" r="2.6" fill="#4FA3E0"/>'
        '<path d="M12 52 q10 -5 20 0 t20 0" stroke="#F2C230" stroke-width="2.4" fill="none"/></svg>')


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
    "Fyr": dict(name="Fyr · Hydrogen plant", role="the electrolysis plant of the Fyr Energy Island, your client",
                face=_FYR, color="#0F6B7A"),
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


# the free block "My own analysis" (module_page.Experiment.free_analysis)
FREE_GIVEN = r"""
import os
import numpy as np, matplotlib.pyplot as plt
import odin_phases as ph
s = M.kit.series(M)                   # your series: {"dark", "open beam", "anode_standards_a", ...: [paths]}
for k, v in s.items():
    print(f"{k:18s}", len(v), "files")
"""
FREE_HELP = r"""
Already loaded: `s` (the paths of your series), `np`, `plt`, `ph`. Useful:

| Call | Gives |
|---|---|
| `c = ph.Cube(s["anode_loaded_700C"], s["open beam"], s["dark"][0])` | Σ(λ) of the loaded holder on cells of 0.5 mm |
| `c.region_sigma((x0, x1, y0, y1))` | Σ(λ) and its error in a rectangle (mm) |
| `ph.edge_heights(c.lam, sigma)` | the heights of the four edges |
| `ph.calibrate(r_known, heights)`, `ph.reduction(heights, cal)` | the calibration lines, and r from heights |
| `ph.BARS` | the two bars of a holder (x0, x1, y0, y1 in mm) |
"""
