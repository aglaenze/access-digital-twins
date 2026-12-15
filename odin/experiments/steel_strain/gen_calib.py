"""Writes calib.json: what the benches of the steel modules need from the twin itself (kit.py).

    python gen_calib.py <folder>

<folder>: where the series is counted (or already is): a dark, N_REP counts of 60 s of the open beam, of the specimen
without load and with F_LOAD, in WFM (δ = 0.30 m, pinhole 30 mm), and an open beam and the specimen with the natural
pulse (7 s each: the twin's limit of counts per file, eight times more neutrons than WFM). From them:
  * lam: the wavelength bins of the fit (odin_strain.WINDOW, BIN);
  * wfm[region], natural["middle"]: o_rate (open beam minus dark, counts per bin and second), p (the edge fitted on the
    specimen without load: odin_strain.edge_model), w (its width), s1 (the error of the position of the edge for one
    count of 60 s, mean of the single counts), s4 (all counts together);
  * wfm[region]["mc"]: the error of a shift of the edge from spectra drawn from these rates (kit.fast_counts, the fast
    twin of the game), var(Δλ) = ks (1/t_ref + 1/t_load) + ko / t_ob, t in minutes; and the check of the fast twin
    against the twin (sd of one edge of 60 s, drawn, against s1);
  * bragg: the transmission of 2.8 mm of the steel from 1 to 6 Å (NCrystal), for the Bragg bench of module 2.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TWIN = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [TWIN, os.path.join(TWIN, "odin"), HERE]
import kit  # noqa: E402
import odin_strain as strain  # noqa: E402
import odin_reduction as red  # noqa: E402

T_NAT = 7.0


class _M:
    folder = None
    sample = kit.SAMPLE


def count_missing(folder):
    from odin_virtual import VirtualOdin
    o = VirtualOdin(session="steelcalib")
    o.use_folder(folder)
    o.power_mw = 2.0
    M = _M()
    M.folder = folder
    s = kit.series(M, folder)
    for kind in ("dark", "open beam", "reference", "loaded"):
        for _ in range((1 if kind == "dark" else kit.N_REP) - len(s[kind])):
            o.move(sample=kit.SAMPLE, **kit.SETTINGS, **kit._MOVES[kind])
            print(kind, os.path.basename(o.count(kit.T_COUNT, title=kit._TITLES[kind])), flush=True)
    nat = [r for r in red.measurements(folder) if r.get("choppers") == "natural" and r["kind"] != "dark"]
    for kind in ("open beam", "reference"):
        if not any(r["kind"] == ("open beam" if kind == "open beam" else "sample") for r in nat):
            o.move(sample=kit.SAMPLE, choppers="natural", pinhole=0.03, diffuser="in", **kit._MOVES[kind])
            print("natural", kind, os.path.basename(o.count(T_NAT, title=f"natural {kind}")), flush=True)


def rate(files, dark, region):
    C = strain.counts(files)
    N = strain.counts(dark)
    v = C[region] - C["duration"] / N["duration"] * N[region]
    return (np.maximum(v, 0) / C["duration"]).tolist()


def mc(region, c, n=1000, seed=1):
    rng = np.random.default_rng(seed)
    lam = np.asarray(c["lam"])

    def one(tr, tl, tob):
        out = []
        for _ in range(n):
            O = kit.fast_open(region, tob * 60, rng) if tob else np.asarray(c["wfm"][region]["o_rate"]) * 1e9
            t_o = tob * 60 if tob else 1e9
            _, Er = kit.fast_counts(region, tr * 60, 0.0, rng)
            _, El = kit.fast_counts(region, tl * 60, 0.0, rng)
            try:
                a = kit.fit_spectrum(lam, *kit.fast_T(Er, tr * 60, O, t_o))[0]
                b = kit.fit_spectrum(lam, *kit.fast_T(El, tl * 60, O, t_o))[0]
            except Exception:                            # noqa: BLE001
                continue
            out.append((a, b))
        return np.array(out)

    d0 = one(1, 1, 0)                         # the open beam without noise
    d1 = one(4, 4, 0.1)                       # a short open beam dividing both: its part dominates
    ks = float(np.var(d0[:, 1] - d0[:, 0]) / 2)
    ko = float(max(np.var(d1[:, 1] - d1[:, 0]) - ks * (1 / 4 + 1 / 4), 0.0) * 0.1)
    single = float(np.std(one(1, 1, 1)[:, 0]))   # one edge of 60 s, open beam of 60 s: against s1 of the twin
    d2 = one(1, 4, 0.25)                      # a check of the rule
    rule = np.sqrt(ks * (1 + 1 / 4) + ko / 0.25)
    return dict(ks=ks, ko=ko, single_sd=single, check=dict(plan=[1, 4, 0.25], sd=float(np.std(d2[:, 1] - d2[:, 0])),
                                                            rule=float(rule)))


def main(folder):
    os.makedirs(folder, exist_ok=True)
    count_missing(folder)
    M = _M()
    M.folder = folder
    s = kit.series(M, folder)
    dark = s["dark"][0]
    out = dict(lam=[round(float(v), 5) for v in strain.counts(s["open beam"][0])["lam"]], wfm={}, natural={})
    for reg in kit.REGIONS:
        e = strain.edge(s["reference"], s["open beam"], dark, reg)
        singles = [strain.edge([r], [o], dark, reg)["dlam_edge"] for r, o in zip(s["reference"], s["open beam"])]
        out["wfm"][reg] = dict(o_rate=rate(s["open beam"], dark, reg), p=[float(v) for v in e["p"]], w=e["width"],
                               s1=float(np.mean(singles)), s4=e["dlam_edge"], chi2=e["chi2"])
        print(reg, "s1", out["wfm"][reg]["s1"], "s4", e["dlam_edge"], "w", e["width"], flush=True)
    rs = red.measurements(folder)
    nob = [os.path.join(folder, r["file"]) for r in rs if r.get("choppers") == "natural" and r["kind"] == "open beam"]
    nsa = [os.path.join(folder, r["file"]) for r in rs if r.get("choppers") == "natural" and r["kind"] == "sample"]
    e = strain.edge(nsa[-1:], nob[-1:], dark, "middle")
    t_n = strain.counts(nsa[-1])["duration"]
    out["natural"]["middle"] = dict(o_rate=rate(nob[-1:], dark, "middle"), p=[float(v) for v in e["p"]], w=e["width"],
                                    s1=float(e["dlam_edge"] * np.sqrt(t_n / 60.0)), t_s=t_n, chi2=e["chi2"])
    print("natural", out["natural"]["middle"]["s1"], "w", e["width"], "chi2", e["chi2"], flush=True)
    # the neutrons per second on the whole detector, open beam (the rate a Timepix3 must count), in both modes
    out["rate"] = {m: float(np.mean([r["counts"] / r["t_s"] for r in rs if r["kind"] == "open beam" and r.get("choppers") == m
                                     and (m == "natural" or kit.setup_ok(r))])) for m in ("wfm", "natural")}
    print("rates", out["rate"], flush=True)
    # the fast twin needs the calibration written first
    with open(os.path.join(HERE, "calib.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)
    for reg in kit.REGIONS:
        out["wfm"][reg]["mc"] = mc(reg, out)
        print(reg, "mc", out["wfm"][reg]["mc"], flush=True)
    # the transmission of 2.8 mm of the steel (NCrystal), module 2
    import NCrystal as NC
    import sample_library as sl
    cfg = sl.material_cfgs(sl.load("odin")[kit.SAMPLE])["steel"]
    info, sc, ab = NC.createInfo(cfg), NC.createScatter(cfg), NC.createAbsorption(cfg)
    lam = np.round(np.arange(1.0, 6.0001, 0.01), 3)
    ek = NC.wl2ekin(lam)
    sig = (sc.crossSectionIsotropic(ek) + ab.crossSectionIsotropic(ek)) * info.factor_macroscopic_xs
    out["bragg"] = dict(lam=lam.tolist(), T=np.round(np.exp(-sig * kit.THICK / 10), 4).tolist())
    with open(os.path.join(HERE, "calib.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)
    print("written calib.json")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.environ.get("TWIN_RUN_ROOT") or os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"), "odin", "steel_calib"))
