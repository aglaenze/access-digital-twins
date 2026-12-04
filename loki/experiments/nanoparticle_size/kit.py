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
                              "(60 s), the solvent D₂O (300 s) and your batch (300 s)")}


def have(M, key):
    return all(triple(M).values())


def make(M, key, say):
    loki = M.instrument
    loki.reset_cancel()
    loki.move(heavy_shutter="open", shutter="open", **CONFIG)
    for kind, smp in (("empty beam", "empty_beam"), ("solvent", "d2o"), ("sample", M.sample)):
        if triple(M)[kind]:
            continue
        say(f"Tomas: {kind}, {TIMES[kind]} s (the first count of a sample runs McStas: a few minutes)")
        loki.move(sample=smp)
        loki.count(TIMES[kind], title=f"{kind if kind != 'sample' else smp} 3m (Tomas)")


# --------------------------------------------------------------------------- reduction and analyses
def iq(M, say=print):
    """(q, I, dI, groups, files) of the batch: the three files of Tomas's configuration reduced by esssans, the
    solvent subtracted, in cm⁻¹ sr⁻¹; kept in <proposal>/.twin (the reduction takes about a minute)."""
    import loki_reduction as red
    f = triple(M)
    if not all(f.values()):
        raise ValueError("measure first the empty beam, the solvent and your batch (module 1)")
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
