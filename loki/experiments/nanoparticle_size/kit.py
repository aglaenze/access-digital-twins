"""What the module pages of "How big are these nanoparticles?" share at run time (module_page.Module.kit).

  * instrument(M): the virtual LoKI, writing in the student's proposal folder; rows(M), triple(M): the files;
  * the catch-up measurements (NEEDS, have, make): the three measurements of module 1 (and of the 8 m collimation);
  * iq(M): the three files reduced by esssans into I(Q) (cached next to the data); guinier(M), sphere(M): the analyses
    of the page, which set the range of values a correct analysis of the student's own data can give (accept);
  * truth(M): the true values of the batch mounted (the right answers, never written in the pages);
  * the benches (anywidget, loki_np_*.js with odin_console.css, odin_steel.css and loki_np.css; her request of
    2026-12-17: the student does as much as possible by themself): scatter_bench (module 1: why small angles),
    changer_bench (module 1: what each measurement holds), q_bench (module 2: the Q of the student's own neutrons),
    reduce_bench (module 2: the subtraction, from the student's sample and solvent reduced apart), guinier_bench
    (module 3), sphere_bench (module 4), verdict_bench, config_bench, bank_bench (module 5);
  * the characters (tomas), panel(M), nicos_box(M), files_box(M), so_far_figure(M, module).
"""
import hashlib
import json
import os
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
LOKI = HERE.parent.parent                         # twin/loki (the benches)
TWIN = LOKI.parent
TRUTH_VERSION = 2
CONFIG = dict(collimation="3m", pulse_skipping="off", detector_distance=5.0)      # Tomas's settings
TIMES = {"empty beam": 60, "solvent": 300, "sample": 300}
# the second configuration (module 5): the 8 m collimation, the rear bank at 10 m (band 3-10 A, no frame overlap):
# lower Q, fewer neutrons, so the solvent and the sample are counted 600 s
CONFIG_8M = dict(collimation="8m", pulse_skipping="off", detector_distance=10.0)
TIMES_8M = {"empty beam": 60, "solvent": 600, "sample": 600}
CFG = {"sans_3m": (CONFIG, TIMES, "3m"), "sans_8m": (CONFIG_8M, TIMES_8M, "8m 10m")}
SPEC_NM = (4.5, 5.5)            # Fyr's specification of the radius (nm)
SLD_SILICA, SLD_D2O = 3.47e-6, 6.36e-6           # Å⁻² (loki_samples.SLD)
L1_3M = 23.5                    # m: source to sample (the rear bank at 5 m: 28.5 m from the source, loki_nexus)
COLORS = {"rear": "tab:blue", "middle": "tab:green", "front": "tab:red"}
R_LARGE = 200.0                 # Å: Fyr's next particles (module 5), Rg = √(3/5)·200 = 155 Å


def instrument(M):
    from virtual_loki import VirtualLoki
    loki = VirtualLoki(session=os.environ.get("LOKI_SESSION", "student"))
    loki.use_folder(M.folder)
    return loki


# --------------------------------------------------------------------------- files
def rows(M):
    import loki_reduction as red
    return red.measurements(M.folder)


def _cfg(r):
    return (r.get("collimation"), r.get("pulse_skipping"), r.get("detector_m"))


def triple(M, cfg=None):
    """The last sample (the batch mounted), solvent and empty beam measured in one configuration (Tomas's by
    default): {kind: path or None}."""
    want = cfg or (CONFIG["collimation"], CONFIG["pulse_skipping"], CONFIG["detector_distance"])
    out = {"sample": None, "solvent": None, "empty beam": None}
    for r in rows(M):
        if _cfg(r) != want or r["kind"] not in out:
            continue
        if r["kind"] == "sample" and r.get("sample") != M.sample:
            continue
        out[r["kind"]] = os.path.join(M.folder, r["file"]).replace(os.sep, "/")
    return out


NEEDS = {"sans_3m": dict(text="the three measurements of module 1 (3 m collimation, detector at 5 m): the empty beam "
                              "(60 s), the solvent D₂O (300 s) and your batch (300 s)"),
         "sans_8m": dict(text="the three measurements of module 5 with the 8 m collimation and the detector at 10 m: "
                              "the empty beam (60 s), the solvent D₂O (600 s) and your batch (600 s)")}


def cfg_key(config):
    return config["collimation"], config["pulse_skipping"], config["detector_distance"]


CFG8 = cfg_key(CONFIG_8M)


def have(M, key):
    return all(triple(M, cfg_key(CFG[key][0])).values())


def make(M, key, say):
    config, times, tag = CFG[key]
    loki = M.instrument
    loki.reset_cancel()
    loki.move(heavy_shutter="open", shutter="open")
    if (loki.state["collimation"], float(loki.state["detector_distance"])) != (config["collimation"],
                                                                              config["detector_distance"]):
        loki.move(detector_distance=5.0)                 # (the detector at 10 m only with the 8 m collimation)
        loki.move(collimation=config["collimation"], pulse_skipping=config["pulse_skipping"])
        loki.move(detector_distance=config["detector_distance"])
    for kind, smp in (("empty beam", "empty_beam"), ("solvent", "d2o"), ("sample", M.sample)):
        if triple(M, cfg_key(config))[kind]:
            continue
        say(f"Tomas: {kind}, {times[kind]} s, {tag} (the first count of a sample runs McStas: a few minutes, up to "
            f"15 for a configuration never used on this computer)")
        loki.move(sample=smp)
        loki.count(times[kind], title=f"{kind if kind != 'sample' else smp} {tag} (Tomas)")


# --------------------------------------------------------------------------- reduction and analyses
def _cache(M, *paths, tag="iq"):
    key = hashlib.md5("|".join(paths).encode()).hexdigest()[:10]
    return os.path.join(os.path.dirname(M.folder), ".twin", f"{tag}_{key}.npz")


def iq(M, say=print, cfg=None):
    """(q, I, dI, groups, files) of the batch: the three files of one configuration (Tomas's by default; cfg: a
    (collimation, pulse_skipping, detector_distance) key) reduced by esssans, the solvent subtracted, in cm⁻¹ sr⁻¹;
    kept in <proposal>/.twin (the reduction takes about a minute)."""
    import loki_reduction as red
    f = triple(M, cfg)
    if not all(f.values()):
        raise ValueError("measure first the empty beam, the solvent and your batch" +
                         (M.renumber(" (module 1)") if cfg is None else f" with the collimation {cfg[0]} and the "
                                                                          f"detector at {cfg[2]:g} m"))
    cache = _cache(M, f["sample"], f["solvent"], f["empty beam"])
    if os.path.isfile(cache):
        groups = np.load(cache, allow_pickle=True)["groups"].item()
    else:
        say("Reducing the three files with esssans (about a minute)...")
        res = red.reduce(f["sample"], background=f["solvent"], empty_beam=f["empty beam"],
                         banks=[f"loki_detector_{i}" for i in range(9)])
        thickness_cm = float(red.lnx.read_twin(f["sample"])["sample_thickness_m"]) * 100
        groups = red.combine(res, thickness_cm)
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        np.savez(cache, groups=np.array(groups, dtype=object))
    q = np.concatenate([v[0] for v in groups.values()])
    I = np.concatenate([v[1] for v in groups.values()])
    dI = np.concatenate([v[2] for v in groups.values()])
    o = np.argsort(q)
    return q[o], I[o], dI[o], groups, f


def parts(M, say=print):
    """{"sample": groups, "solvent": groups}: the sample and the solvent each reduced ALONE (no subtraction; each with
    its own transmission, from the same empty beam), in cm⁻¹ sr⁻¹ per cm of sample (module 2: the student subtracts)."""
    import loki_reduction as red
    f = triple(M)
    if not all(f.values()):
        raise ValueError("measure first the empty beam, the solvent and your batch" + M.renumber(" (module 1)"))
    cache = _cache(M, f["sample"], f["solvent"], f["empty beam"], tag="parts")
    if os.path.isfile(cache):
        return np.load(cache, allow_pickle=True)["parts"].item()
    out = {}
    thickness_cm = float(red.lnx.read_twin(f["sample"])["sample_thickness_m"]) * 100
    for kind in ("sample", "solvent"):
        say(f"Reducing your {kind} alone with esssans (about a minute)...")
        res = red.reduce(f[kind], empty_beam=f["empty beam"], banks=[f"loki_detector_{i}" for i in range(9)])
        out[kind] = red.combine(res, thickness_cm)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    np.savez(cache, parts=np.array(out, dtype=object))
    return out


def guinier(M, cfg=None):
    import loki_analysis as la
    q, I, dI, _, _ = iq(M, cfg=cfg)
    return la.guinier(q, I, dI)


def sphere(M):
    import loki_analysis as la
    q, I, dI, _, _ = iq(M)
    g = la.guinier(q, I, dI)
    return la.sphere_fit(q, I, dI, radius0=g["rg"] / np.sqrt(0.6) if g else 50.0)


def plot_iq(ax, M, fit=None):
    import loki_analysis as la
    q, I, dI, groups, _ = iq(M)
    for gname, (qb, Ib, dIb) in groups.items():
        ax.errorbar(qb, Ib, dIb, fmt="o", ms=3, lw=0.8, color=COLORS[gname], label=f"{gname} bank(s)")
    if fit:
        qq = np.logspace(np.log10(q.min()), np.log10(q.max()), 500)
        ax.plot(qq, la.sphere_intensity(fit["model"], qq, *fit["p"]), "k-", lw=1.2,
                label=f"spheres, R = {fit['radius']:.1f} Å")
    ax.set(xscale="log", yscale="log", xlabel="scattering vector Q (Å⁻¹)", ylabel="intensity I (cm⁻¹ sr⁻¹)",
           ylim=(max(I[I > 0].min() / 3, 1e-4), I.max() * 3), title="Scattering curve of the particles")
    ax.legend()
    ax.grid(alpha=0.3, which="both")


# --------------------------------------------------------------------------- accepted range of a measured value
def accept(M, key, k=2.5, floor=0.02):
    """(lo, hi): every value that a correct analysis of the student's own data can give (her decision of 2026-12-02),
    for key "rg" (Guinier), "radius" or "phi" (sphere model). It spans the true value and the result of the page's fit
    of these data, widened by k standard errors of that fit, and at least +-floor (relative) around the true value.
    Without data: the true value +-10 %."""
    t = truth(M)
    true = {"rg": t["rg"], "radius": t["radius"], "phi": t["phi"]}[key]
    try:
        if key == "rg":
            g = guinier(M)
            val, err = float(g["rg"]), float(g["drg"])
        else:
            f = sphere(M)
            val, err = (float(f["radius"]), float(f["dradius"])) if key == "radius" else (float(f["phi"]),
                                                                                            float(f["dphi"]))
    except Exception:                                    # noqa: BLE001 (no data yet)
        return true * 0.9, true * 1.1
    lo = min(true * (1 - floor), min(true, val) - k * err)
    hi = max(true * (1 + floor), max(true, val) + k * err)
    return lo, hi


def widen(lo, hi, v):
    """The accepted range, widened to include the student's own value v of a bench when v is near it (a value they
    found on their own data with a gesture of the bench: never refused for the noise of their own gesture)."""
    if v is None or not np.isfinite(v):
        return lo, hi
    span = hi - lo
    if lo - span <= v <= hi + span:
        return min(lo, v), max(hi, v)
    return lo, hi


# code level 3 (not offered in modules since 2026-12-08): the free block of module_page.Experiment.free_analysis
FREE_GIVEN = r"""
import os, glob
import numpy as np, matplotlib.pyplot as plt
import loki_analysis as la
files = sorted(glob.glob(os.path.join(M.folder, "*.nxs")))
print(len(files), "files in the folder of your proposal")
"""
FREE_HELP = r"""
Already loaded: `files` (your NeXus files), `np`, `plt`, `la` (the analysis functions of the twin).
`M.kit.iq(M)` gives `(q, I, dI, groups, files)`: your reduced curve.
"""


# --------------------------------------------------------------------------- truth
def truth(M):
    """The true values of the batch mounted (the right answers; never written in the pages)."""
    spec = M.spec
    R = float(spec["parameters"]["radius"])
    lo, hi = SPEC_NM
    drho = SLD_SILICA - SLD_D2O
    V = 4 / 3 * np.pi * R ** 3
    phi = float(spec["volume_fraction"])
    return dict(sample=M.sample, radius=R, radius_nm=R / 10, rg=R * np.sqrt(0.6), phi=phi, q_min1=4.493 / R,
                q_min2=7.725 / R, released=bool(lo <= R / 10 <= hi), spec_lo=lo, spec_hi=hi,
                i0=phi * V * drho ** 2 * 1e8, drho=drho, rg_large=R_LARGE * np.sqrt(0.6),
                q_guinier_large=1.3 / (R_LARGE * np.sqrt(0.6)), q_guinier=1.3 / (R * np.sqrt(0.6)))


# --------------------------------------------------------------------------- the benches (anywidget)
_WIDGETS = {}
BENCHES = {"ScatterBench": "loki_np_scatter.js", "ChangerBench": "loki_np_changer.js", "QBench": "loki_np_q.js",
           "ReduceBench": "loki_np_reduce.js", "GuinierBench": "loki_np_guinier.js",
           "SphereBench": "loki_np_sphere.js", "VerdictBench": "loki_np_verdict.js",
           "ConfigBench": "loki_np_config.js", "BankBench": "loki_np_banks.js"}


def widget(name):
    """The anywidget class of a bench (the colors and the common classes: odin_console.css and odin_steel.css, the
    benches of the steel; then loki_np.css)."""
    if not _WIDGETS:
        import anywidget
        import traitlets
        css = "\n".join((p.read_text(encoding="utf-8")) for p in (TWIN / "odin" / "odin_console.css",
                                                                    TWIN / "odin" / "odin_steel.css",
                                                                    LOKI / "loki_np.css"))
        common = (LOKI / "loki_np_common.js").read_text(encoding="utf-8")
        for n, js in BENCHES.items():
            _WIDGETS[n] = type(n, (anywidget.AnyWidget,), dict(
                __doc__=f"A bench of the nanoparticle modules ({js}).",
                _esm=common + "\n" + (LOKI / js).read_text(encoding="utf-8"), _css=css,
                ctx=traitlets.Dict().tag(sync=True), state=traitlets.Dict().tag(sync=True),
                result=traitlets.Dict().tag(sync=True)))
    return _WIDGETS[name]


def _bench(M, name, ctx, key):
    from IPython.display import display
    wd = widget(name)(ctx=ctx, state=dict(M._state().get(key) or {}))
    wd.observe(lambda ch: M._save_state(**{key: dict(ch["new"])}), "state")
    display(wd)
    return wd


def bench_state(M, key):
    return M._state().get(key) or {}


def _not_yet(text):
    import ipywidgets as w
    from IPython.display import display
    display(w.HTML(f"<i>{text}</i>"))


def _r(a, n=5):
    return [float(f"{v:.{n}g}") for v in np.asarray(a, float)]


def _groups_json(groups):
    return {g: [_r(v[0]), _r(v[1]), _r(v[2])] for g, v in groups.items()}


def scatter_bench(M):
    """Module 1: the rings of spheres on the rear bank of LoKI, for a radius and a wavelength the student sets."""
    return _bench(M, "ScatterBench", dict(L2=5.0, half_x=0.5, half_y=0.78, stop=0.035, lam_band=[3.0, 11.5]),
                  "scatter_bench")


def changer_bench(M):
    """Module 1: the three positions of the sample changer, and what each puts in the beam."""
    return _bench(M, "ChangerBench", dict(), "changer_bench")


def neutrons(M, n=1200):
    """A random sample of the neutrons detected by the rear bank in the student's file of the batch (3 m, 5 m):
    x, y (m, from the axis of the beam), L2 (m, sample to pixel), L (m, source to pixel), λ (Å, from the time of
    flight); and the image of the rear bank (counts in cells of 2 × 2 cm). Kept in the state of the proposal."""
    f = triple(M)["sample"]
    if not f:
        return None
    st = M._state().get("neutrons") or {}
    if st.get("file") == os.path.basename(f):
        return st
    import loki_reduction as red
    from ess.sans.types import Filename, SampleRun, WavelengthDetector
    wf = red.workflow(f, "loki_detector_0")
    wf[Filename[SampleRun]] = f
    d = wf.compute(WavelengthDetector[SampleRun]).flatten(to="pixel")
    pos = d.coords["position"].values                         # (pixel, 3) m
    Ltot = d.coords["Ltotal"].values
    sizes = d.bins.size().values.astype(float)
    begin = d.bins.constituents["begin"].values
    lam = d.bins.constituents["data"].coords["wavelength"].values
    rng = np.random.default_rng(int(hashlib.md5(os.path.basename(f).encode()).hexdigest()[:8], 16))
    pix = rng.choice(len(sizes), size=n, p=sizes / sizes.sum())
    ev = begin[pix] + (rng.random(n) * sizes[pix]).astype(int)
    x, y, z = pos[pix, 0], pos[pix, 1], pos[pix, 2]
    ex, ey = np.arange(-0.52, 0.5201, 0.02), np.arange(-0.80, 0.8001, 0.02)
    H, _, _ = np.histogram2d(pos[:, 0], pos[:, 1], bins=[ex, ey], weights=sizes)
    out = dict(file=os.path.basename(f), x=_r(x, 4), y=_r(y, 4), L2=_r(z, 5), L=_r(Ltot[pix], 5), lam=_r(lam[ev], 4),
               img=dict(x0=-0.52, y0=-0.80, d=0.02, nx=len(ex) - 1, ny=len(ey) - 1,
                        c=[[int(v) for v in row] for row in H.T]))
    M._save_state(neutrons=out)
    return out


def q_bench(M):
    """Module 2: the student's own neutrons on the rear bank: pick one, compute its λ, angle and Q."""
    nt = neutrons(M)
    if not nt:
        return _not_yet("Your batch is not measured yet: measure it in module 1 first (or let Tomas do it).")
    return _bench(M, "QBench", dict(nt=nt, h=3956.03, demo_R=80.0, drho=SLD_SILICA - SLD_D2O), "q_bench")


def picked(M, what):
    """A value of the neutron the student picked in the Q bench (nan before): lam, tof_ms, two_theta_deg, q."""
    st = bench_state(M, "q_bench")
    nt = M._state().get("neutrons") or {}
    i = st.get("pick")
    if i is None or not nt:
        return float("nan")
    x, y, L2, L, lam = (nt[k][i] for k in ("x", "y", "L2", "L", "lam"))
    tt = np.arctan(np.hypot(x, y) / L2)
    v = dict(lam=lam, tof_ms=1e3 * lam * L / 3956.03, two_theta_deg=np.degrees(tt), r_cm=100 * np.hypot(x, y),
             L=L, L2=L2, q=4 * np.pi * np.sin(tt / 2) / lam)
    return float(v[what])


def reduce_bench(M):
    """Module 2: the sample and the solvent reduced apart; the student subtracts (a factor f of the solvent)."""
    try:
        p = parts(M)
    except ValueError as e:
        return _not_yet(f"Not yet: {e}.")
    return _bench(M, "ReduceBench", dict(sample=_groups_json(p["sample"]), solvent=_groups_json(p["solvent"])),
                  "reduce_bench")


def guinier_bench(M):
    """Module 3: the Guinier plot of the student's curve, the window dragged by the student."""
    try:
        q, I, dI, _, _ = iq(M)
    except ValueError as e:
        return _not_yet(f"Not yet: {e}.")
    g = guinier(M)
    m = (q < 0.06) & (I > 0)
    return _bench(M, "GuinierBench", dict(q=_r(q[m]), I=_r(I[m]), dI=_r(dI[m]),
                                          ref=dict(rg=float(g["rg"]), q_max=float(g["q_max"])) if g else None),
                  "guinier_bench")


def guinier_mine(M):
    """The Rg of the student's last Guinier window (bench of module 3), or nan."""
    st = bench_state(M, "guinier_bench")
    return float(st.get("rg") or "nan")


def sphere_bench(M):
    """Module 4: the sphere model on the student's whole curve: the first dip, then R, φ, background, the spread of
    radii and the smearing (resolution) moved or fitted by the student."""
    try:
        q, I, dI, groups, _ = iq(M)
    except ValueError as e:
        return _not_yet(f"Not yet: {e}.")
    g = guinier(M)
    return _bench(M, "SphereBench", dict(groups=_groups_json(groups), drho=SLD_SILICA - SLD_D2O,
                                         rg=float(g["rg"]) if g else None), "sphere_bench")


def sphere_mine(M, what="R"):
    """A value of the student's last fit in the sphere bench (R in Å, phi as a fraction, chi2), or nan."""
    st = bench_state(M, "sphere_bench")
    f = st.get("fit") or {}
    return float(f.get(what, "nan"))


def verdict_bench(M):
    """Module 5: the student places their radius and its error bar in Fyr's window, then adds what the error bar does
    not include (the difference of the two analyses)."""
    try:
        g, f = guinier(M), sphere(M)
    except ValueError as e:
        return _not_yet(f"Not yet: {e}.")
    R_mine = sphere_mine(M, "R")
    return _bench(M, "VerdictBench", dict(R_fit=float(f["radius"]), dR_fit=float(f["dradius"]),
                                          R_g=float(g["rg"] / np.sqrt(0.6)) if g else None,
                                          R_mine=None if not np.isfinite(R_mine) else R_mine,
                                          lo=SPEC_NM[0] * 10, hi=SPEC_NM[1] * 10), "verdict_bench")


def config_bench(M):
    """Module 5: the student's curves with Tomas's settings and with the 8 m collimation (once measured), the end of
    the Guinier range of Fyr's next particles placed by the student, and the neutrons per second of each."""
    try:
        q, I, dI, _, f3 = iq(M)
    except ValueError as e:
        return _not_yet(f"Not yet: {e}.")
    ctx = dict(c3=[_r(q), _r(I), _r(dI)], rate3=rate(M, f3["sample"]), rg_large=R_LARGE * np.sqrt(0.6), c8=None,
               rate8=None)
    if have(M, "sans_8m"):
        q8, I8, dI8, _, f8 = iq(M, cfg=CFG8)
        ctx.update(c8=[_r(q8), _r(I8), _r(dI8)], rate8=rate(M, f8["sample"]))
    return _bench(M, "ConfigBench", ctx, "config_bench")


def config_numbers(M):
    """{q3, q8, rate3, rate8, ratio, n3, n8}: the first Q of each configuration, the neutrons per second from the
    sample, their ratio, the points below the end of the Guinier range of the 20 nm particles; None if not measured."""
    if not have(M, "sans_8m"):
        return None
    q3, _, _, _, f3 = iq(M)
    q8, _, _, _, f8 = iq(M, cfg=CFG8)
    qg = 1.3 / (R_LARGE * np.sqrt(0.6))
    r3, r8 = rate(M, f3["sample"]), rate(M, f8["sample"])
    return dict(q3=float(q3.min()), q8=float(q8.min()), rate3=r3, rate8=r8, ratio=(r3 / r8) if r3 and r8 else None,
                n3=int((q3 < qg).sum()), n8=int((q8 < qg).sum()))


def bank_combos(M):
    """The sphere model fitted to every set of bank groups (rear, middle, front: 7 sets), on the curve of Tomas's
    settings: {"rear+middle": {R, dR, phi, dphi, chi2, n, q_lo, q_hi}}; kept in the state of the proposal."""
    import itertools
    import loki_analysis as la
    q, I, dI, groups, f = iq(M)
    key = os.path.basename(f["sample"])
    st = M._state().get("bank_combos") or {}
    if st.get("key") == key:
        return st["fits"]
    names = [g for g in ("rear", "middle", "front") if g in groups]
    out = {}
    for k in range(1, len(names) + 1):
        for combo in itertools.combinations(names, k):
            qb = np.concatenate([groups[g][0] for g in combo])
            Ib = np.concatenate([groups[g][1] for g in combo])
            dIb = np.concatenate([groups[g][2] for g in combo])
            try:
                r = la.sphere_fit(qb, Ib, dIb, radius0=50.0)
            except Exception:                            # noqa: BLE001 (too few points)
                continue
            out["+".join(combo)] = dict(R=float(r["radius"]), dR=float(r["dradius"]), phi=float(r["phi"]),
                                        dphi=float(r["dphi"]), chi2=float(r["chi2"]), n=int(len(qb)),
                                        q_lo=float(qb.min()), q_hi=float(qb.max()))
    M._save_state(bank_combos=dict(key=key, fits=out))
    return out


def bank_bench(M):
    """Module 5: the banks switched on and off by the student; the radius and the volume fraction of each set."""
    try:
        q, I, dI, groups, _ = iq(M)
    except ValueError as e:
        return _not_yet(f"Not yet: {e}.")
    return _bench(M, "BankBench", dict(groups=_groups_json(groups), fits=bank_combos(M)), "bank_bench")


# --------------------------------------------------------------------------- the characters
_FACE = ('<svg viewBox="0 0 64 64" width="58" height="58"><circle cx="32" cy="32" r="32" fill="{bg}"/>'
         '<path d="M10 60c3-13 12-18 22-18s19 5 22 18" fill="{shirt}"/><circle cx="32" cy="29" r="12" fill="#F1C7A5"/>'
         '<path d="M20 27c0-9 5-14 12-14s12 5 12 14c-3-5-7-7-12-7s-9 2-12 7z" fill="{hair}"/>'
         '<circle cx="28" cy="29" r="1.4" fill="#2B2B2B"/><circle cx="36" cy="29" r="1.4" fill="#2B2B2B"/>'
         '<path d="M26 36c3 2 9 2 12 0" stroke="#7A4A2A" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
         '</svg>')
_FYR = ('<svg viewBox="0 0 64 64" width="58" height="58"><circle cx="32" cy="32" r="32" fill="#0F3B4A"/>'
        '<path d="M32 14 L32 50" stroke="#E8EEF2" stroke-width="2.4"/><circle cx="32" cy="22" r="2.6" fill="#E8EEF2"/>'
        '<path d="M32 22 L32 9 M32 22 L43 29 M32 22 L21 29" stroke="#F2C230" stroke-width="3" stroke-linecap="round"/>'
        '<path d="M12 52 q10 -5 20 0 t20 0" stroke="#4FA3E0" stroke-width="2.4" fill="none"/></svg>')
CHARACTERS = {
    "Tomas": dict(name="Tomas Berg", role="instrument scientist of LoKI, your mentor",
                  face=_FACE.format(bg="#E3EFE6", shirt="#2E6B4F", hair="#C9A25E"), color="#2E6B4F"),
    "Fyr": dict(name="Fyr · Structures (blades)", role="the blade engineers of the Fyr Energy Island, your client",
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


def tomas_html(text, who="Tomas"):
    c = CHARACTERS.get(who) or dict(name=who, role="", face=_FACE.format(bg="#EEE", shirt="#888", hair="#555"),
                                    color="#555")
    face = c["face"]
    if who == "Tomas":                       # the icon the teacher of a class chose for him, if any (i18n.face)
        import i18n
        face = i18n.face("loki", face)
    return (CHAR_CSS + f"<div class='ch'><div class='ch-av'>{face}</div><div class='ch-b'>"
            f"<div class='ch-n' style='color:{c['color']}'>{c['name']}<span>{c['role']}</span></div>"
            f"<div>{text}</div></div></div>")


def tomas(text, who="Tomas"):
    import ipywidgets as w
    from IPython.display import display
    display(w.HTML(tomas_html(text, who)))


def maja(text, who="Tomas"):
    """The line of the next character at the end of a module (modules.py calls M.kit.maja(text, who))."""
    return tomas(text, who)


def symbols(rows_, title="The symbols of this part"):
    """A box that defines every symbol before its first use (her rule of 2026-12-17): [(symbol, formula, what it is,
    unit, example)]."""
    import ipywidgets as w
    from IPython.display import display
    td = "padding:4px 8px;border-bottom:1px solid #DDE2DA;vertical-align:top"
    body = "".join(f"<tr><td style='{td};font-weight:700;white-space:nowrap'>{s_}</td><td style='{td};white-space:nowrap'>"
                   f"{f}</td><td style='{td}'>{d}</td><td style='{td};white-space:nowrap;color:#6C7A86'>{u}</td>"
                   f"<td style='{td};color:#4A5560'>{e}</td></tr>" for s_, f, d, u, e in rows_)
    th = "padding:4px 8px;text-align:left;color:#6C7A86;font-weight:600;border-bottom:1px solid #C9D0C6"
    display(w.HTML(f"<div style='border:1px solid #C9D0C6;border-left:4px solid #2E6B4F;border-radius:8px;padding:8px 10px;"
                   f"margin:8px 0;background:#FAFBF8;color:#1B1F24'><div style='font-weight:700;margin-bottom:4px'>"
                   f"{title}</div><table style='border-collapse:collapse;font-size:13px;width:100%'><tr>"
                   f"<th style='{th}'>symbol</th><th style='{th}'>formula</th><th style='{th}'>what it is</th>"
                   f"<th style='{th}'>unit</th><th style='{th}'>example</th></tr>{body}</table></div>"))


# --------------------------------------------------------------------------- measuring step, files, figures
def panel(M):
    import measure_panel
    measure_panel.Panel("loki", M.proposal, samples=[M.sample, "d2o"], folder=M.folder, how="panel",
                        device=M.instrument)
    files_box(M)


def nicos_box(M):
    import ipywidgets as w
    from IPython.display import display
    try:
        import nb_tools
        nb_tools.nicos("loki")
    except Exception:                                    # noqa: BLE001
        display(w.HTML("<i>Open NICOS from the app (tab Instrument).</i>"))
    files_box(M)


def files_box(M):
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    out = w.Output()
    btn = w.Button(description="Refresh my files", icon="refresh", layout=w.Layout(width="auto"))

    def show(_=None):
        with into(out):
            rs = rows(M)
            if not rs:
                print("No measurement yet in the folder of proposal", M.proposal)
            for r in rs:
                print(f"{r['file']}  {r['kind']:14s} {r['title'][:30]:30s} t = {r.get('t_s', 0):5g} s  "
                      f"{r.get('collimation')}  detector {r.get('detector_m')} m")

    btn.on_click(show)
    show()
    display(w.VBox([w.HTML("<b>Your files</b> (the folder of your proposal, read from the files):"), out, btn]))


def so_far_figure(M, module):
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    view = live_view.FigureImage()
    with view:
        if module in ("m2_reduction", "m6_game"):
            import sample_library as sl
            sl.draw("loki", M.spec, hidden=M.exp["samples"]["hidden"].get(M.sample, []),
                    fig=plt.figure(figsize=(10, 3.2)))
        else:
            fig, ax = plt.subplots(figsize=(6.5, 4.3))
            plot_iq(ax, M, sphere(M) if module == "m5_verdict" else None)
            plt.tight_layout()
    display(view)


def rate(M, path):
    """Neutrons detected per second in the measurement of a file (the logbook of the virtual LoKI: n_counts / t), or
    None when the logbook does not have it."""
    log = os.path.join(M.folder, "log.jsonl")
    name = os.path.basename(path or "")
    try:
        with open(log, encoding="utf-8") as f:
            for line in f:
                e = json.loads(line)
                d = e.get("details") or {}
                if e.get("action") == "count" and os.path.basename(str(d.get("file", ""))) == name and d.get("t"):
                    return float(d.get("n_counts") or 0) / float(d["t"])
    except (OSError, ValueError):
        pass
    return None
