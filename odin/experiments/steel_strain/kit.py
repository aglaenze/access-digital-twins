"""What the module pages of "Where is a loaded steel part strained?" share at run time (module_page.Module.kit).

  * instrument(M): the virtual ODIN, writing in the student's proposal folder, the tensile specimen mounted;
  * the files of the proposal: series(M) sorts them into dark, open beam, reference (no load) and loaded;
  * the catch-up measurements (NEEDS, have, make): the series of module 4, counted by Maja if missing;
  * fits(M): the (111) edge of each region, without and with load, fitted on the student's own files (odin_strain);
  * truth(M): the true values (the right answers): Hooke and Poisson in each region, the edge, the resolution;
  * the benches (anywidget, declared here: odin_steel_*.js, odin_steel.css): load_bench, bragg_bench, res_bench,
    fit_bench, map_bench, game_bench;
  * panel(M), nicos_box(M), files_box(M): the measuring step and the logbook; so_far_figure(M, module).

The calibration of the benches (calib.json) comes from counts of the twin itself (gen_calib.py): the spectra of the
open beam and of the specimen in each region, in both chopper modes, and the precision of the edge they give.
"""
import html
import json
import os
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ODIN = HERE.parent.parent                      # twin/odin (the benches, odin_strain)
TRUTH_VERSION = 1
SAMPLE = "steel_tensile"
SETTINGS = dict(choppers="wfm", wfm_delta=0.30, pinhole=0.03, diffuser="in")   # the setup of the whole series
F_LOAD = 10.75                                 # kN: 600 MPa in the narrowest section (the V20 measurement)
T_COUNT = 60.0                                 # s: each count of the series
N_REP = 4                                      # counts of each kind (the dark: one)
E_GPA, NU = 195.0, 0.29                        # the steel of the twin (odin/samples/steel_tensile.yml)
WIDE, NARROW, THICK, HALF = 9.8, 6.4, 2.8, 4.0 # mm: the specimen (odin/samples/gen_steel_v20.py)
H_C = 3956.03                                  # λ [Å] = H_C · t [s] / L [m] (h / m_n)
L_DET = 60.5                                   # m: source to sample and detector (measuring position 1)
PULSE_MS = 2.86                                # ms: the proton pulse of ESS
SPAN = 1.6                                     # ms... (unused)
GAME_BUDGET_MIN = 180.0                        # min of beam in the game
GAME_POINTS = ((1.0, 100), (2.0, 60), (3.0, 30))   # |F sent − F true| ≤ kN → points
REGIONS = ("middle", "left end", "right end")


def calib():
    with open(HERE / "calib.json", encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------------------------------- the specimen
def width(x):
    """The width of the specimen (y) at x [mm] (gen_steel_v20.height)."""
    d = (WIDE - NARROW) / 2
    r = (HALF ** 2 + d ** 2) / (2 * d)
    return NARROW + 2 * (r - np.sqrt(r ** 2 - x ** 2)) if abs(x) < HALF else WIDE


def section(region):
    import odin_strain as strain
    return float(strain.SECTION_MM2[region])


def stress(F_kN, region):
    return F_kN * 1e3 / section(region)


# --------------------------------------------------------------------------- the instrument and the files
def instrument(M):
    from odin_virtual import VirtualOdin
    odin = VirtualOdin(session=os.environ.get("ODIN_SESSION", "student"))
    odin.use_folder(M.folder)
    if M.sample:
        odin.move(sample=M.sample)
    return odin


def rows(M, folder=None):
    """The event files (Timepix3) of the folder, oldest first."""
    import odin_reduction as red
    return [r for r in red.measurements(folder or M.folder) if r.get("detector") is None and r.get("kind") != "?"]


def setup_ok(r):
    """A file counted with the setup of the series (WFM δ = 0.30 m, pinhole 30 mm)."""
    return (r.get("choppers") == "wfm" and abs((r.get("wfm_delta_m") or 0) - SETTINGS["wfm_delta"]) < 1e-3
            and abs((r.get("pinhole_m") or 0) - SETTINGS["pinhole"]) < 1e-4)


def classify(rs):
    """{dark, open beam, reference, loaded: [rows]} of the series (the setup of the series only; the dark whatever
    the choppers: the shutter is closed)."""
    out = {"dark": [], "open beam": [], "reference": [], "loaded": []}
    for r in rs:
        if r["kind"] == "dark":
            out["dark"].append(r)
        elif not setup_ok(r):
            continue
        elif r["kind"] == "open beam":
            out["open beam"].append(r)
        elif r["kind"] == "sample":
            f = float(r.get("load_kN") or 0.0)
            if f < 0.05:
                out["reference"].append(r)
            elif abs(f - F_LOAD) < 0.06:
                out["loaded"].append(r)
    return out


def series(M, folder=None):
    """The paths of the series: {kind: [paths]} (at most N_REP of each, the latest; one dark)."""
    folder = folder or M.folder
    c = classify(rows(M, folder))
    keep = {k: v[-1:] if k == "dark" else v[-N_REP:] for k, v in c.items()}
    return {k: [os.path.join(folder, r["file"]) for r in v] for k, v in keep.items()}


NEEDS = {
    "series": dict(text=f"the series of module 4 (WFM, δ = 0.30 m, pinhole 30 mm): a dark of {T_COUNT:g} s, then "
                        f"{N_REP} counts of {T_COUNT:g} s each of the open beam, of the specimen without load and of the "
                        f"specimen pulled with {F_LOAD} kN"),
}


def have(M, key):
    if key == "series":
        s = series(M)
        return all(s[k] for k in s)
    raise KeyError(key)


_MOVES = {"dark": dict(shutter="closed", stage_x=0.0, load=0.0),
          "open beam": dict(shutter="open", stage_x=0.5, load=0.0),
          "reference": dict(shutter="open", stage_x=0.0, load=0.0),
          "loaded": dict(shutter="open", stage_x=0.0, load=F_LOAD)}
_TITLES = {"dark": "dark", "open beam": "open beam", "reference": "steel 0 kN", "loaded": f"steel {F_LOAD} kN"}


def make(M, key, say):
    """Counts what is missing of the series, as module 4 does (titles marked "(Maja)")."""
    if key != "series":
        raise KeyError(key)
    odin = M.instrument
    odin.reset_cancel()
    have_ = series(M)
    try:
        for kind in ("dark", "open beam", "reference", "loaded"):
            need = (1 if kind == "dark" else N_REP) - len(have_[kind])
            for k in range(max(0, need)):
                say(f"Maja: {kind}, count {k + 1} of {need}, {T_COUNT:g} s")
                odin.move(sample=M.sample, **SETTINGS, **_MOVES[kind])
                odin.count(T_COUNT, title=f"{_TITLES[kind]} (Maja)")
    finally:
        odin.move(load=0.0)


# --------------------------------------------------------------------------- the fits of the edges
def _fit_key(s):
    return "|".join(os.path.basename(p) for k in ("dark", "open beam", "reference", "loaded") for p in s[k])


def fits(M, say=None):
    """The (111) edge of each region, without and with load, from the student's series; kept in the state of the
    proposal (computed once: reading the files takes a few minutes). None when the series is not complete."""
    import odin_strain as strain
    s = series(M)
    if not all(s.values()):
        return None
    key = _fit_key(s)
    st = M._state().get("fits") or {}
    if st.get("key") == key:
        return st
    out = dict(key=key, n={k: len(v) for k, v in s.items()}, regions={})
    for reg in REGIONS:
        if say:
            say(f"fitting the edge in the {reg}")
        a = strain.edge(s["loaded"], s["open beam"], s["dark"][0], reg)
        b = strain.edge(s["reference"], s["open beam"], s["dark"][0], reg)
        e, de = strain.strain(a, b)
        r = dict(e=float(e), de=float(de), sigma=stress(F_LOAD, reg))
        for name, f in (("ref", b), ("load", a)):
            r[name] = dict(lam_edge=f["lam_edge"], dlam=f["dlam_edge"], width=f["width"],
                           p=[float(v) for v in f["p"]],
                           lam=[round(float(v), 4) for v in f["lam"]], T=[round(float(v), 4) for v in f["T"]],
                           dT=[round(float(v), 4) for v in f["dT"]])
        out["regions"][reg] = r
    img = strain.transmission_image(s["reference"], s["open beam"])
    out["image"] = dict(x=[round(float(v), 3) for v in img.coords["x"].values],
                        y=[round(float(v), 3) for v in img.coords["y"].values],
                        T=[[round(float(v), 3) for v in row] for row in np.nan_to_num(img.values)])
    M._save_state(fits=out)
    return out


def poisson_fit(M):
    """ν from the student's three regions: the line through zero ε = a σ, ν = −a E. (nu, dnu, a, da)."""
    import odin_strain as strain
    f = fits(M)
    if not f:
        return None
    x = [f["regions"][r]["sigma"] for r in REGIONS]
    y = [f["regions"][r]["e"] for r in REGIONS]
    dy = [f["regions"][r]["de"] for r in REGIONS]
    a, da = strain.line_through_zero(x, y, dy)
    E = E_GPA * 1e3                                       # MPa
    return dict(nu=-a * E, dnu=da * E, a=a, da=da)


# --------------------------------------------------------------------------- the true values
def truth(M):
    """The right answers (never written in the pages)."""
    import odin_strain as strain
    c = calib()
    a = strain.A_STEEL
    d111, d200 = a / np.sqrt(3), a / 2
    lam0 = 2 * d111
    out = dict(a=a, d111=d111, d200=d200, edge111=lam0, edge200=2 * d200, E=E_GPA, nu=NU, F=F_LOAD, thick=THICK,
               dlam_natural=H_C * PULSE_MS * 1e-3 / L_DET)
    for reg in REGIONS:
        k = reg.split()[0]
        A = section(reg)
        sg = F_LOAD * 1e3 / A
        out.update({f"A_{k}": A, f"sigma_{k}": sg, f"eload_{k}": sg / (E_GPA * 1e3),
                    f"ebeam_{k}": -NU * sg / (E_GPA * 1e3)})
    out["shift_middle"] = out["ebeam_middle"] * lam0
    out.update(shift_abs=abs(out["shift_middle"]), ebeam_middle_e4=1e4 * out["ebeam_middle"],
               ebeam_abs_e4=abs(1e4 * out["ebeam_middle"]))
    out["sigma_narrow"] = F_LOAD * 1e3 / (NARROW * THICK)             # 600 MPa at the narrowest section
    w = c["wfm"]["middle"]
    out.update(s1_wfm=w["s1"], width_wfm=w["w"], s1_nat=c["natural"]["middle"]["s1"],
               width_nat=c["natural"]["middle"]["w"])
    # the precision of a strain in the middle, both measurements (reference and loaded) of t each, open beam t
    out["lam0_twin"] = w["p"][0]                     # the edge measured on the twin (WFM, middle, no load)
    out["de_1min"] = np.sqrt(2) * w["s1"] / lam0
    out["t_1e4_min"] = (out["de_1min"] / 1e-4) ** 2
    return {k: (float(v) if isinstance(v, (np.floating, float, int)) else v) for k, v in out.items()}


# --------------------------------------------------------------------------- the benches (anywidget)
_WIDGETS = {}
BENCHES = {"LoadBench": "odin_steel_load.js", "BraggBench": "odin_steel_bragg.js", "ResBench": "odin_steel_res.js",
           "FitBench": "odin_steel_fit.js", "MapBench": "odin_steel_map.js", "GameBench": "odin_steel_game.js",
           "LoadRoom": "odin_steel_room.js"}


def widget(name):
    """The anywidget class of a bench (declared here, not in odin_console.py: the steel benches are their own)."""
    if not _WIDGETS:
        import anywidget
        import traitlets
        css = ((ODIN / "odin_console.css").read_text(encoding="utf-8") + "\n"
               + (ODIN / "odin_steel.css").read_text(encoding="utf-8"))
        for n, js in BENCHES.items():
            _WIDGETS[n] = type(n, (anywidget.AnyWidget,), dict(
                __doc__=f"A bench of the steel modules ({js}).", _esm=ODIN / js, _css=css,
                ctx=traitlets.Dict().tag(sync=True), state=traitlets.Dict().tag(sync=True),
                result=traitlets.Dict().tag(sync=True)))
    return _WIDGETS[name]


def _bench(M, name, ctx, key):
    from IPython.display import display
    wd = widget(name)(ctx=ctx, state=dict(M._state().get(key) or {}))
    wd.observe(lambda ch: M._save_state(**{key: dict(ch["new"])}), "state")
    display(wd)
    return wd


def load_bench(M):
    """Module 1: the specimen in the load frame (odin_steel_load.js)."""
    return _bench(M, "LoadBench", dict(wide=WIDE, narrow=NARROW, half=HALF, thick=THICK, fmax=10.97, E=E_GPA, nu=NU,
                                       mag=100), "load_bench")


def bragg_bench(M):
    """Module 2: Bragg's law on one grain, then the transmission of many (odin_steel_bragg.js); the transmission of
    2.8 mm of the steel from NCrystal (calib.json, gen_calib.py)."""
    t = M.truth
    c = calib()["bragg"]
    return _bench(M, "BraggBench", dict(planes=[dict(hkl="(111)", d=t["d111"]), dict(hkl="(200)", d=t["d200"])],
                                        lam=c["lam"], T=c["T"]), "bragg_bench")


def res_bench(M):
    """Module 3: the edge seen with the natural pulse and with WFM, counted for a time (odin_steel_res.js). The
    spectra of the twin's counts (calib.json): the open beam per wavelength bin and second in the middle region, the
    edge fitted on the specimen; the precision of the position of the edge for 60 s, measured by the fits."""
    c = calib()
    t = M.truth
    modes = {}
    for m in ("natural", "wfm"):
        r = c[m]["middle"]
        modes[m] = dict(o=r["o_rate"], p=r["p"], s1=r["s1"], w=r["w"], rate=c["rate"][m])
    ratio = float(np.sum(c["natural"]["middle"]["o_rate"]) / np.sum(c["wfm"]["middle"]["o_rate"]))
    return _bench(M, "ResBench", dict(lam=c["lam"], modes=modes, shift=t["shift_middle"], lam0=t["edge111"],
                                      dlam_nat=t["dlam_natural"], ratio=ratio, rate_max=3e6), "res_bench")


def fit_bench(M):
    """Module 4: the student's own edges in the middle, found by eye, then fitted (odin_steel_fit.js)."""
    import ipywidgets as w
    from IPython.display import display
    f = fits(M)
    if not f:
        display(w.HTML("<i>Your series is not complete yet: count the four kinds of measurements above, then open "
                       "this part again (or reload the page).</i>"))
        return None
    r = f["regions"]["middle"]
    return _bench(M, "FitBench", dict(ref=r["ref"], load=r["load"], e=r["e"], de=r["de"], F=F_LOAD, n=f["n"]),
                  "fit_bench")


def map_bench(M):
    """Module 5: the map of the three regions, and strain against stress (odin_steel_map.js)."""
    import ipywidgets as w
    from IPython.display import display
    import odin_strain as strain
    f = fits(M)
    if not f:
        display(w.HTML("<i>No series yet: open module 4 first.</i>"))
        return None
    regs = {r: dict(box=list(strain.REGIONS[r]), A=section(r), **{k: f["regions"][r][k] for k in ("e", "de", "sigma")},
                    lam=f["regions"][r]["load"]["lam_edge"], lam0=f["regions"][r]["ref"]["lam_edge"])
            for r in REGIONS}
    return _bench(M, "MapBench", dict(image=f["image"], regions=regs, F=F_LOAD, E=E_GPA, wide=WIDE, narrow=NARROW,
                                      half=HALF, thick=THICK), "map_bench")


def _room_result(M, **kw):
    c = classify(rows(M))
    return dict(counts={k: len(v) for k, v in c.items()},
                files=[[r["file"], f"{r['title'][:34]:34s} {r['kind']:9s}"
                                   + (f" {r['load_kN']:.2f} kN" if "load_kN" in r else "")] for r in rows(M)], **kw)


def load_room(M):
    """Module 4: the load room (odin_steel_room.js). ODIN set as module 3 chose (SETTINGS, fixed); the student sets
    the shutter, the place of the specimen and the force, and counts T_COUNT s each time (in a thread)."""
    import threading
    from IPython.display import display
    wd = widget("LoadRoom")(ctx=dict(F=F_LOAD, fmax=10.97, t=T_COUNT,
                                     need={"dark": 1, "open beam": N_REP, "reference": N_REP, "loaded": N_REP}),
                            state=dict(M._state().get("load_room") or {}), result=_room_result(M))
    wd.observe(lambda ch: M._save_state(load_room=dict(ch["new"])), "state")

    def work(content):
        try:
            odin = M.instrument
            odin.reset_cancel()
            load = round(float(content.get("load") or 0.0), 2)
            odin.move(sample=M.sample, **SETTINGS, shutter=content["shutter"],
                      stage_x=0.5 if content["stage"] == "out" else 0.0, load=load)
            kind = content.get("kind")
            title = _TITLES.get(kind) or f"steel {load:g} kN, stage {content['stage']}, shutter {content['shutter']}"
            odin.count(T_COUNT, title=title)
            wd.result = _room_result(M, busy=False)
        except Exception as e:                           # noqa: BLE001
            wd.result = _room_result(M, busy=False, error=html.escape(str(e)))

    def on_msg(_w, content, _b):
        if content.get("do") != "count" or (wd.result or {}).get("busy"):
            return
        wd.result = dict(wd.result, busy=True, msg=f"Counting {T_COUNT:g} s (about a minute to compute)...", error="")
        threading.Thread(target=work, args=(content,), daemon=True).start()
    wd.on_msg(on_msg)
    display(wd)
    return wd


def fit_step(M):
    """Module 4: "Fit my series": reads the files (a few minutes the first time), then the fit bench."""
    import threading
    import ipywidgets as w
    from IPython.display import display
    out = w.Output()
    btn = w.Button(description="Read and fit my series", icon="line-chart", button_style="primary",
                   layout=w.Layout(width="auto"))
    msg = w.HTML()

    def show():
        from page_output import into
        with into(out):
            fit_bench(M)

    def go(_=None):
        if not have(M, "series"):
            c = classify(rows(M))
            miss = [k for k in ("dark", "open beam", "reference", "loaded") if not c[k]]
            msg.value = "Not yet: your series has no " + ", no ".join(miss) + " (B of the load room)."
            return
        btn.disabled = True
        msg.value = "Reading your files and fitting the edges of the three regions: a few minutes the first time..."

        def work():
            try:
                fits(M, say=lambda s_: setattr(msg, "value", f"Reading your files: {html.escape(s_)}..."))
                msg.value = ""
                show()
            except Exception as e:                       # noqa: BLE001
                msg.value = f"The fit failed: {html.escape(str(e))}"
            finally:
                btn.disabled = False
        threading.Thread(target=work, daemon=True).start()

    btn.on_click(go)
    display(w.VBox([w.HBox([btn]), msg, out]))
    st = M._state().get("fits") or {}
    if have(M, "series") and st.get("key") == _fit_key(series(M)):
        show()


def mine(M, region="middle", what="e"):
    """A value of the student's own fits (nan before them): e, de, or ref/load lam_edge, dlam."""
    f = M._state().get("fits") or {}
    r = (f.get("regions") or {}).get(region)
    if not r:
        return float("nan")
    if "." in what:
        a, b = what.split(".")
        return float(r[a][b])
    return float(r[what])


# --------------------------------------------------------------------------- the fast twin (the game)
def edge_model(lam, lam_edge, width_, base, slope, jump):
    from scipy.special import erfc
    return base + slope * (lam - lam_edge) + 0.5 * jump * erfc(-(lam - lam_edge) / (np.sqrt(2) * width_))


def fit_spectrum(lam, T, dT):
    """The fit of odin_strain.edge on a spectrum (λ, T, dT): (λ_edge, dλ_edge, params)."""
    from scipy.optimize import curve_fit
    import odin_strain as strain
    m = np.isfinite(T) & np.isfinite(dT) & (dT > 0)
    lo, hi = np.median(T[m][:15]), np.median(T[m][-15:])
    p, cov = curve_fit(edge_model, lam[m], T[m], sigma=dT[m], absolute_sigma=True,
                       p0=[strain.EDGE, 0.008, lo, 0.0, hi - lo],
                       bounds=([strain.WINDOW[0] + 0.1, 0.004, 0, -5, 0], [strain.WINDOW[1] - 0.1, 0.05, 2, 5, 2]))
    return float(p[0]), float(np.sqrt(cov[0, 0])), p


def fast_counts(region, t_s, eps, rng, mode="wfm", ob=None):
    """A spectrum of the specimen counted t_s seconds, its lattice strained by eps along the beam, drawn from the
    twin's own spectra (calib.json): the open beam counted per bin and second in the region, times the edge fitted
    on the specimen, its position moved by (1 + eps). ob: the counts of an open beam (O, t_ob) to divide by; returns
    (lam, E counts)."""
    c = calib()
    r = c[mode][region]
    lam = np.asarray(c["lam"])
    p = list(r["p"])
    p[0] = p[0] * (1 + eps)
    mu = np.asarray(r["o_rate"]) * edge_model(lam, *p) * t_s
    return lam, rng.poisson(np.maximum(mu, 0)).astype(float)


def fast_open(region, t_s, rng, mode="wfm"):
    c = calib()
    return rng.poisson(np.asarray(c[mode][region]["o_rate"]) * t_s).astype(float)


def fast_T(E, t, O, t_ob):
    with np.errstate(divide="ignore", invalid="ignore"):
        T = (E / t) / (O / t_ob)
        dT = np.abs(T) * np.sqrt(1 / E + 1 / O)
    return T, dT


def game_force(M):
    """The force of Fyr's rig in the game (hidden; drawn once per proposal)."""
    g = M._state().get("game") or {}
    if "F" not in g:
        import hashlib
        rng = np.random.default_rng(int(hashlib.sha1(f"{M.proposal} steel game".encode()).hexdigest()[:8], 16))
        g = dict(g, F=round(float(rng.uniform(5.5, 10.5)), 2))
        M._save_state(game=g)
    return float(g["F"])


def game_measure(M, plan, seed=None):
    """The measurement of the game: plan {t_ob, t_ref, t_load (min), regions [...]}. The spare specimen (same steel,
    no load) for the reference, the specimen of the rig for the loaded one; the same open beam divides both. Returns
    {regions: {r: dict(e, de, F, dF, lam, lam0, ...)}, F, dF, beam}."""
    F = game_force(M)
    rng = np.random.default_rng(seed)
    t_ob, t_ref, t_load = (60.0 * float(plan[k]) for k in ("t_ob", "t_ref", "t_load"))
    out = {}
    E_pa = E_GPA * 1e9
    for reg in plan["regions"]:
        A = section(reg)
        eps = -NU * F * 1e3 / (A * 1e-6 * E_pa)
        O = fast_open(reg, t_ob, rng)
        lam, Er = fast_counts(reg, t_ref, 0.0, rng)
        _, El = fast_counts(reg, t_load, eps, rng)
        Tr, dTr = fast_T(Er, t_ref, O, t_ob)
        Tl, dTl = fast_T(El, t_load, O, t_ob)
        l0, dl0, p0 = fit_spectrum(lam, Tr, dTr)
        l1, dl1, p1 = fit_spectrum(lam, Tl, dTl)
        e = (l1 - l0) / l0
        # the error of the shift: the rule calibrated on the twin (gen_calib.mc), not √(dl0² + dl1²): the noise of the
        # open beam that divides both spectra is in both errors of the fits, and cancels in the difference
        mc = calib()["wfm"][reg]["mc"]
        de = float(np.sqrt(mc["ks"] * (60 / t_ref + 60 / t_load) + mc["ko"] * 60 / t_ob) / l0)
        k = E_pa * A * 1e-6 / NU / 1e3                   # kN per unit of −ε
        sel = (lam > 4.0) & (lam < 4.33)
        out[reg] = dict(e=e, de=de, F=-e * k, dF=de * k, lam0=l0, lam=l1, dl0=dl0, dl=dl1,
                        curve=dict(lam=[round(float(v), 4) for v in lam[sel]],
                                   Tr=[round(float(v), 4) for v in Tr[sel]], Tl=[round(float(v), 4) for v in Tl[sel]],
                                   p0=[float(v) for v in p0], p1=[float(v) for v in p1]))
    w_ = np.array([1 / out[r]["dF"] ** 2 for r in out])
    Fm = float(np.sum(w_ * np.array([out[r]["F"] for r in out])) / np.sum(w_))
    return dict(regions=out, F=Fm, dF=float(1 / np.sqrt(np.sum(w_))), beam=(t_ob + t_ref + t_load) / 60)


def game_score(M, F_sent):
    g = M._state().get("game") or {}
    F = game_force(M)
    err = abs(float(F_sent) - F)
    pts = next((p for tol, p in GAME_POINTS if err <= tol), 0)
    left = max(0.0, GAME_BUDGET_MIN - float(g.get("beam", GAME_BUDGET_MIN)))
    bonus = int(left // 3) if pts else 0
    return dict(err=err, points=pts, bonus=bonus, score=pts + bonus, left=left)


_ON_SEND = []


def game_bench(M):
    """The game (odin_steel_game.js): plan the beam, measure (fast twin), read the force, send it."""
    c = calib()
    game_force(M)
    regs = {r: dict(A=section(r), mc=c["wfm"][r]["mc"]) for r in REGIONS}
    g = M._state().get("game") or {}
    wd = widget("GameBench")(ctx=dict(budget=GAME_BUDGET_MIN, regions=regs, E=E_GPA, nu=NU, lam0=M.truth["edge111"],
                                      points=[list(p) for p in GAME_POINTS]),
                             state=dict(g.get("bench") or {}),
                             result=dict(g.get("result") or {}))

    def on_state(ch):
        M._save_state(game=dict(M._state().get("game") or {}, bench=dict(ch["new"])))
    wd.observe(on_state, "state")

    def on_msg(_w, content, _buffers):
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
            M._save_state(game=dict(g, result={}, beam=GAME_BUDGET_MIN, sent=None))
            wd.result = {}
            for f in list(_ON_SEND):
                f()
        elif content.get("do") == "send":
            s = game_score(M, content["F"])
            M._save_state(game=dict(g, sent=float(content["F"]), score=s))
            wd.result = dict(g.get("result") or {}, sent=float(content["F"]), score=s)
            for f in list(_ON_SEND):
                f()
    wd.on_msg(on_msg)
    from IPython.display import display
    display(wd)
    return wd


def game_epilogue(M):
    """The end of the game and of the mission: what Fyr answers to the force sent, then Maja's last word."""
    import ipywidgets as w
    from IPython.display import display
    box = w.HTML()

    def draw():
        g = M._state().get("game") or {}
        s = g.get("score")
        if not g.get("sent") or not s:
            box.value = "<div class='tw-note'>Send your force from the bench above: Fyr answers here.</div>"
            return
        F, sent = game_force(M), float(g["sent"])
        if s["points"] >= 100:
            fyr = (f"Our spare load cell arrived this morning: the rig was carrying <b>{F:.2f} kN</b>, and you said "
                   f"{sent:.2f} kN. That is close enough to recalibrate the rig from your number, and to trust the "
                   "neutrons for the parts no load cell can reach. Thank you: the tie rods of the island will be "
                   "checked this way.")
            maja = ("Mission accomplished. You came with a steel part and a question no strain gauge could answer; you "
                    "leave knowing how hard its atoms are pulled, inside the steel, from the shift of an edge of a few "
                    "thousandths of an ångström. You did it the way we work at ODIN: predict, measure, doubt the error "
                    f"bar, and spend the beam where it counts. <b>Your score: {s['score']} points</b> "
                    f"({s['points']} for the force, {s['bonus']} for the {s['left']:.0f} min of beam left).")
        elif s["points"]:
            fyr = (f"Our spare load cell arrived: the rig was carrying <b>{F:.2f} kN</b>; you said {sent:.2f} kN. "
                   "In the right range, but we need ±1 kN to recalibrate the rig. Could you do better?")
            maja = ("Not bad: your strain was real. Look at your error bar: is it smaller than 1 kN? If not, the beam "
                    "went to the wrong place. Where does each minute lower the error most, and which regions carry "
                    f"information? <b>Your score now: {s['score']} points.</b> Start again with another plan if you like.")
        else:
            fyr = (f"Our spare load cell arrived: the rig was carrying <b>{F:.2f} kN</b>, and you said {sent:.2f} kN. "
                   "We cannot use that number. Can you measure again?")
            maja = ("It happens. Before sending, compare your force with its error bar: an edge shifted by less than "
                    "twice its error tells little. And check the sign: a pulled rod is thinner along the beam. "
                    f"<b>Your score now: 0 points.</b> Start again with another plan.")
        box.value = maja_html(fyr, "Fyr") + maja_html(maja, "Maja")

    _ON_SEND[:] = [draw]
    draw()
    display(box)


# --------------------------------------------------------------------------- the measuring step, the logbook
def panel(M):
    """The measuring step in the page: the load room (ODIN set as module 3 chose; the student sets the shutter, the
    specimen and the force, and counts), then the logbook of the folder."""
    load_room(M)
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
    need = {"dark": 1, "open beam": N_REP, "reference": N_REP, "loaded": N_REP}
    what = {"dark": "shutter closed", "open beam": "specimen out of the beam (stage x = 500 mm), no load",
            "reference": "specimen in the beam (stage x = 0), load 0 kN",
            "loaded": f"specimen in the beam (stage x = 0), load {F_LOAD} kN"}
    out = "<table class='stl-tbl'><tr><th>measurement</th><th>how</th><th>counted</th></tr>"
    for k, n in need.items():
        got = min(len(c[k]), n)
        ok = got >= n
        out += (f"<tr><td><b>{k}</b></td><td>{what[k]}</td><td class='{'stl-ok' if ok else 'stl-no'}'>{got} of {n}"
                f"{' ✓' if ok else ''}</td></tr>")
    odd = [r for r in rows(M) if r["kind"] != "dark" and not setup_ok(r)]
    out += "</table>"
    if odd:
        out += (f"<p style='font-size:12.5px'>{len(odd)} file(s) counted with another setup (not WFM δ = 0.30 m and "
                "pinhole 30 mm) are left out of the series.</p>")
    return out


def files_box(M):
    """The checklist of the series and the logbook of the proposal folder, with Refresh, Rename and Delete."""
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    css = "<style>" + (ODIN / "odin_steel.css").read_text(encoding="utf-8") + "</style>"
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
        check.value = css + "<div class='stl' style='padding:8px 12px'><b>The series</b>" + checklist_html(M) + "</div>"
        with into(out):
            rs = rows(M)
            if not rs:
                print("No measurement yet in the folder of proposal", M.proposal)
            for r in rs:
                load = f"{r.get('load_kN', 0):5.2f} kN" if "load_kN" in r else "        "
                print(f"{r['file']}  {r['title'][:30]:30s} {r['kind']:9s} t = {r['t_s']:5g} s  {r['choppers']:7s} "
                      f"δ = {r.get('wfm_delta_m') or 0:.2f} m  pinhole {1000 * (r.get('pinhole_m') or 0):.0f} mm  {load}")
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
    """The figure of the "Before this module" box, from the student's own files where there are some."""
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    if module == "m6_game":
        return
    view = live_view.FigureImage()
    with view:
        if module in ("m2_edge", "m3_resolution", "m4_measure"):
            fig, ax = plt.subplots(figsize=(8.4, 3.0))
            xs = np.linspace(-12, 12, 241)
            hs = np.array([width(x) for x in xs])
            sg = F_LOAD * 1e3 / (hs * THICK)
            for x, h_, s in zip(xs, hs, sg):
                ax.add_patch(plt.Rectangle((x - 0.05, -h_ / 2), 0.1, h_, color=plt.cm.Reds(0.15 + 0.8 * s / sg.max()),
                                           lw=0))
            ax.plot(xs, hs / 2, "k", lw=1)
            ax.plot(xs, -hs / 2, "k", lw=1)
            ax.set(xlim=(-12.5, 12.5), ylim=(-6, 6), aspect="equal", xlabel="x (mm)", ylabel="y (mm)",
                   title=f"Module 1: pulled with {F_LOAD} kN, the narrow middle carries {sg.max():.0f} MPa, "
                         f"the ends {sg.min():.0f} MPa")
        else:                                                  # m5: the student's edges in the middle
            import odin_strain as strain
            f = fits(M)
            if not f:
                plt.close("all")
                return
            fig, ax = plt.subplots(figsize=(7.4, 3.6))
            r = f["regions"]["middle"]
            for d, col, lab in ((r["ref"], "0.45", "0 kN"), (r["load"], "tab:red", f"{F_LOAD} kN")):
                lam = np.asarray(d["lam"])
                ax.errorbar(lam, d["T"], yerr=d["dT"], fmt=".", ms=3, lw=0.5, color=col, alpha=0.7)
                x = np.linspace(lam[0], lam[-1], 600)
                ax.plot(x, strain.edge_model(x, *d["p"]), color=col, lw=1.5,
                        label=f"{lab}: {d['lam_edge']:.4f} ± {d['dlam']:.4f} Å")
            ax.set(xlim=(strain.EDGE - 0.12, strain.EDGE + 0.12), xlabel="λ (Å)", ylabel="T",
                   title=f"Module 4: your edges in the middle, ε = ({r['e'] * 1e3:+.2f} ± {r['de'] * 1e3:.2f}) × 10⁻³")
            ax.legend(fontsize=9, loc="upper left")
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
        '<path d="M32 14 L32 50" stroke="#E8EEF2" stroke-width="2.4"/><circle cx="32" cy="22" r="2.6" fill="#E8EEF2"/>'
        '<path d="M32 22 L32 9 M32 22 L43 29 M32 22 L21 29" stroke="#F2C230" stroke-width="3" stroke-linecap="round"/>'
        '<path d="M12 52 q10 -5 20 0 t20 0" stroke="#4FA3E0" stroke-width="2.4" fill="none"/></svg>')


def _maja_face():
    p = ODIN.parent / "app" / "shell" / "maja.svg"
    try:
        return p.read_text(encoding="utf-8").strip().replace("<svg ", '<svg width="58" height="58" ', 1)
    except OSError:
        return _FACE.format(bg="#DDEBF7", shirt="#1B5E9A", hair="#8A5A2B")


CHARACTERS = {
    "Maja": dict(name="Maja Holm", role="instrument scientist of ODIN, your mentor", face=None, color="#1B5E9A"),
    "Fyr": dict(name="Fyr · Structures", role="the steel engineers of the Fyr Energy Island, your client", face=_FYR,
                color="#0F6B7A"),
}
CHAR_CSS = """<style>
.ch {display:flex; gap:12px; align-items:flex-start; margin:10px 0}   /* no width cap: the whole page on a large screen (2026-12-16) */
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


def mod_refs(M):
    try:
        ids = [m["id"] for m in M.exp["modules"]]
        parent = getattr(M, "parent", None)
        chosen = list(getattr(parent, "chosen", None) or [M.mod["id"]])
        return {str(i + 1): [str(chosen.index(m) + 1) if m in chosen else "", M.exp["modules"][i]["title"]]
                for i, m in enumerate(ids)}
    except Exception:                                    # noqa: BLE001
        return {}


# the free block "My own analysis" (module_page.Experiment.free_analysis)
FREE_GIVEN = r"""
import os
import numpy as np, matplotlib.pyplot as plt
import odin_strain as strain
s = M.kit.series(M)                   # your series: {"dark", "open beam", "reference", "loaded": [paths]}
for k, v in s.items():
    print(f"{k:10s}", len(v), "files")
"""
FREE_HELP = r"""
Already loaded: `s` (the paths of your series), `np`, `plt`, `strain`. Useful:

| Call | Gives |
|---|---|
| `strain.edge(s["loaded"], s["open beam"], s["dark"][0], "middle")` | the (111) edge fitted in a region: `lam_edge`, `dlam_edge`, `width` |
| `strain.strain(a, b)` | (ε, dε) from two edges (loaded, reference) |
| `strain.stress_MPa(10.75, "left end")` | the stress in a region (MPa) |
| `strain.REGIONS` | the three regions (x0, x1, y0, y1 in mm) |
"""
