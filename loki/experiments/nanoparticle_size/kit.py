"""What the module pages of "How big are these nanoparticles?" share at run time (module_page.Module.kit): the
virtual LoKI writing in the student's proposal folder, the files (rows, triple), the reduction to I(Q) (cached next
to the data), the analyses (Guinier, sphere model), the catch-up measurements, the true values of the batch mounted,
the measuring step and the "So far" figures."""
import hashlib
import os

import numpy as np

TRUTH_VERSION = 1
CONFIG = dict(collimation="3m", pulse_skipping="off", detector_distance=5.0)      # Tomas's settings
TIMES = {"empty beam": 60, "solvent": 300, "sample": 300}
# the second configuration (module 5): the 8 m collimation, the rear bank at 10 m (band 3-10 A, no frame overlap):
# lower Q, fewer neutrons, so the solvent and the sample are counted 600 s (as on the former BSc page)
CONFIG_8M = dict(collimation="8m", pulse_skipping="off", detector_distance=10.0)
TIMES_8M = {"empty beam": 60, "solvent": 600, "sample": 600}
CFG = {"sans_3m": (CONFIG, TIMES, "3m"), "sans_8m": (CONFIG_8M, TIMES_8M, "8m 10m")}
SPEC_NM = (4.5, 5.5)            # Fyr's specification of the radius (nm)
COLORS = {"rear": "tab:blue", "middle": "tab:green", "front": "tab:red"}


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
def iq(M, say=print, cfg=None):
    """(q, I, dI, groups, files) of the batch: the three files of one configuration (Tomas's by default; cfg: a
    (collimation, pulse_skipping, detector_distance) key) reduced by esssans, the solvent subtracted, in cm⁻¹ sr⁻¹;
    kept in <proposal>/.twin (the reduction takes about a minute)."""
    import loki_reduction as red
    f = triple(M, cfg)
    if not all(f.values()):
        raise ValueError("measure first the empty beam, the solvent and your batch" +
                         (M.renumber(" (module 1)") if cfg is None else f" with the collimation {cfg[0]} and the detector at "
                                                            f"{cfg[2]:g} m"))
    key = hashlib.md5("|".join(f[k] for k in ("sample", "solvent", "empty beam")).encode()).hexdigest()[:10]
    cache = os.path.join(os.path.dirname(M.folder), ".twin", f"iq_{key}.npz")
    if os.path.isfile(cache):
        d = np.load(cache, allow_pickle=True)
        groups = d["groups"].item()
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


def guinier(M):
    import loki_analysis as la
    q, I, dI, _, _ = iq(M)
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
    ax.set(xscale="log", yscale="log", xlabel="Q (Å⁻¹)", ylabel="I (cm⁻¹ sr⁻¹)",
           ylim=(max(I[I > 0].min() / 3, 1e-4), I.max() * 3), title="Scattering curve of the particles")
    ax.legend()
    ax.grid(alpha=0.3, which="both")


# --------------------------------------------------------------------------- accepted range of a measured value
def accept(M, key, k=2.5, floor=0.02):
    """(lo, hi): every value that a correct analysis of the student's own data can give (her decision of 2026-12-02),
    for key "rg" (Guinier), "radius" or "phi" (sphere model). It spans the true value and the result of the page's fit
    of these data, widened by k standard errors of that fit (a shorter count gives a wider range), and at least
    +-floor (relative) around the true value. Without data: the true value +-10 %."""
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


def accept_own(M):
    """(lo, hi) for a radius fitted by the student's own code (code level 3, module 4): the range of accept(M,
    "radius"), widened to +-5 % of the true radius, since a model written by hand ignores the resolution of LoKI."""
    lo, hi = accept(M, "radius")
    R = truth(M)["radius"]
    return min(lo, 0.95 * R), max(hi, 1.05 * R)


def accept_bank(M, banks, k=3.0):
    """(lo, hi) for the radius fitted to one group of banks alone (code level 3, module 5): the true radius and the
    page's fit of that group (bank_fits), widened by k of its standard errors and at least accept(M, "radius")."""
    lo, hi = accept(M, "radius")
    f = next((x for x in bank_fits(M) if x["banks"] == banks), None)
    if f is None:
        return lo, hi
    return min(lo, f["radius"] - k * f["dradius"]), max(hi, f["radius"] + k * f["dradius"])


# code level 3: the free block "My own analysis" at the end of the page (module_page.Experiment.free_analysis)
FREE_GIVEN = r"""
import os, glob
import numpy as np, matplotlib.pyplot as plt
import loki_analysis as la
files = sorted(glob.glob(os.path.join(M.folder, "*.nxs")))
print(len(files), "files in the folder of your proposal:")
for path in files:
    print("  ", os.path.basename(path), M.kit.rate(M, path) or "", "n/s")
"""
FREE_HELP = r"""
Already loaded: `files` (your NeXus files), `np`, `plt`, `la` (the analysis functions of the twin). Useful:

| Call | Gives |
|---|---|
| `M.kit.triple(M)` | `{"sample", "solvent", "empty beam"}`: the paths of your three files with Tomas's settings |
| `cfg8 = M.kit.cfg_key(M.kit.CFG["sans_8m"][0])`, then `M.kit.triple(M, cfg8)` | the files of the 8 m collimation, detector at 10 m (module 5) |
| `M.kit.iq(M)` / `M.kit.iq(M, cfg=cfg8)` | `(q, I, dI, groups, files)`: your reduced curve (esssans, solvent subtracted, cm⁻¹ sr⁻¹) |
| `la.guinier(q, I, dI)` | `dict(rg, drg, q_max, mask, ...)`: the Guinier fit (Q·Rg < 1.3) |
| `la.sphere_fit(q, I, dI, radius0=50)` | `dict(radius, dradius, phi, dphi, background, chi2)`: the sphere model, resolution included |
| `M.kit.rate(M, path)` | neutrons detected per second in the count of a file |
"""


# --------------------------------------------------------------------------- truth
def truth(M):
    """The true values of the batch mounted (the right answers; never written in the pages)."""
    spec = M.spec
    R = float(spec["parameters"]["radius"])
    lo, hi = SPEC_NM
    return dict(sample=M.sample, radius=R, radius_nm=R / 10, rg=R * np.sqrt(0.6),
                phi=float(spec["volume_fraction"]), q_min1=4.493 / R,
                released=bool(lo <= R / 10 <= hi), spec_lo=lo, spec_hi=hi)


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


# --------------------------------------------------------------------------- module 5: two configurations, the banks
def rate(M, path):
    """Neutrons detected per second in the measurement of a file (the logbook of the virtual LoKI: n_counts / t), or
    None when the logbook does not have it."""
    import json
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


def compare_configs(M, say=print):
    """The figure and the table of module 5: the curve of the batch with Tomas's settings and with the 8 m collimation
    (detector at 10 m): (a) I(Q), (b) the Guinier plot of both. Returns the rows of the table."""
    import matplotlib.pyplot as plt
    import loki_analysis as la
    out = []
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    for key, color, label in (("sans_3m", "tab:blue", "3 m collimation, detector 5 m"),
                              ("sans_8m", "tab:purple", "8 m collimation, detector 10 m")):
        cfg = cfg_key(CFG[key][0])
        q, I, dI, groups, f = iq(M, say, cfg=cfg)
        g = la.guinier(q, I, dI)
        ax[0].errorbar(q, I, dI, fmt="o", ms=2.5, lw=0.6, color=color, alpha=0.8, label=label)
        if g:
            show = (q < 2.5 * g["q_max"]) & (I > 0)
            ax[1].errorbar(q[show] ** 2, np.log(I[show]), dI[show] / I[show], fmt="o", ms=2.5, lw=0.6, color=color,
                           alpha=0.8, label=f"{label}: Rg = {g['rg']:.1f} ± {g['drg']:.1f} Å")
            x2 = np.linspace(0, (q[show] ** 2).max(), 50)
            ax[1].plot(x2, g["a"] + g["b"] * x2, "-", color=color, lw=1.2)
        r = rate(M, f["sample"])
        out.append(dict(config=label, q_first=float(q.min()), rate=r, rg=g["rg"] if g else None,
                        drg=g["drg"] if g else None, n_guinier=int(g["mask"].sum()) if g else 0))
    ax[0].axvline(1.3 / 155, color="0.3", ls=":", lw=1.2)
    ax[0].set(xscale="log", yscale="log", xlabel="Q (Å⁻¹)", ylabel="I (cm⁻¹ sr⁻¹)",
              title="(a) The same batch, two configurations")
    ax[0].annotate("end of the Guinier range\nof particles 4× larger", xy=(1.3 / 155, 0.02), xytext=(0.012, 0.004),
                   fontsize=8, arrowprops=dict(arrowstyle="->", color="0.3"))
    ax[0].legend(fontsize=8)
    ax[0].grid(alpha=0.3, which="both")
    ax[1].set(xlabel="Q² (Å⁻²)", ylabel="ln I", title="(b) Guinier plot (Q·Rg < 1.3 fitted)")
    ax[1].legend(fontsize=8)
    ax[1].grid(alpha=0.3)
    plt.tight_layout()
    plt.show()
    return out


def bank_fits(M):
    """The sphere model fitted to each group of banks alone (rear, middle, front) and to all of them, on the data of
    Tomas's settings: [{banks, n, q_lo, q_hi, radius, dradius, phi, dphi, chi2}]."""
    import loki_analysis as la
    q, I, dI, groups, _ = iq(M)
    out = []
    for name, (qb, Ib, dIb) in list(groups.items()) + [("all banks", (q, I, dI))]:
        try:
            f = la.sphere_fit(qb, Ib, dIb, radius0=50.0)
        except Exception:                                # noqa: BLE001 (too few points)
            continue
        out.append(dict(banks=name, n=len(qb), q_lo=float(qb.min()), q_hi=float(qb.max()), radius=f["radius"],
                        dradius=f["dradius"], phi=f["phi"], dphi=f["dphi"], chi2=f["chi2"]))
    return out
