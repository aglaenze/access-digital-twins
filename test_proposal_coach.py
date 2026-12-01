"""Tests and validation of the proposal coach (proposal_coach.py).

    python test_proposal_coach.py            # quick tests (a few seconds once the hybrid models are cached)
    python test_proposal_coach.py validate   # the predictions against real counts of the twin (a few minutes)

Validation: for a counting time chosen by the coach, the twin really counts (hybrid mode) and the noise measured
in the images, or the scatter of the fitted edge positions over repeated counts, is compared with the prediction.
They must agree within the statistics of the check itself.
"""
import os
import sys
import time

import numpy as np

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import proposal_coach as pc  # noqa: E402

WFM = dict(choppers="wfm", wfm_delta=0.30, pinhole=0.03)
NAT = dict(choppers="natural", pinhole=0.03)
CAM = dict(choppers="natural", pinhole=0.03, detector="camera")   # the integrating camera (natural mode)


def test_noise_formula():
    r = dict(e=100.0, o=200.0, b=0.0)
    t = pc.OdinPlanner.time_from_rates(r, 0.01, ob_ratio=2.0)
    assert abs(pc.OdinPlanner.noise(r, t, 2.0) - 0.01) < 1e-12
    # 1 % with 100 counts/s sample and 200/s open beam (twice as long): 1/(100 t) + 1/(400 t) = 1e-4
    assert abs(t - (1 / 100 + 1 / 400) / 1e-4) < 1e-9


def test_shifts():
    assert pc.shifts(8 * 3600) == 1 and pc.shifts(8 * 3600 + 1) == 2 and pc.shifts(1) == 1


def test_odin_numbers():
    p = pc.OdinPlanner()
    t1, r1 = p.time_for_noise("iron_plate", WFM, 0.01, side_mm=0.11, power_mw=2)
    t5, r5 = p.time_for_noise("iron_plate", WFM, 0.01, side_mm=0.11, power_mw=5)
    assert abs(t1 / t5 - 2.5) < 0.01                      # 5 MW: 2.5 times more neutrons
    t2, _ = p.time_for_noise("iron_plate", WFM, 0.02, side_mm=0.11, power_mw=2)
    assert abs(t1 / t2 - 4) < 1e-6                        # half the noise: four times the time
    tn, _ = p.time_for_noise("iron_plate", NAT, 0.01, side_mm=0.11, power_mw=2)
    assert tn < t1 / 5                                    # natural mode: much more flux than WFM
    assert 0.3 < r1["T"] < 0.8                            # 5 mm of iron
    e = p.edges("iron_plate")
    assert abs(e[0][0] - 4.054) < 0.01                    # α-iron (110): 2 d = 4.054 Å
    s = p.edge_precision("iron_plate", WFM, e[0][0], 100, side_mm=1.0, power_mw=2)
    s4 = p.edge_precision("iron_plate", WFM, e[0][0], 400, side_mm=1.0, power_mw=2)
    assert abs(s / s4 - 2) < 1e-6


def test_time_model():
    """The block of a tomography: every step present, the counting and the overheads as stated, availability."""
    p = pc.OdinPlanner.__new__(pc.OdinPlanner)             # block() needs no twin
    ov = pc._overheads(pc.ODIN_OVERHEADS)
    rows = p.block("B", 10.0, 1000, 1, CAM, first_block=True, tomography=True,
                   ob_images=10, ob_every_h=4.0)
    d = {s.split(": ", 1)[1].split(" ")[0].rstrip(":"): t for s, t, _ in rows}
    assert d["Counting"] == 1000 * 10.0
    assert d["Rotation"] == 1000 * ov["rotate_s"]
    # 1000 x (10 + 2 + 2) s = 3.9 h: a set before, one at 4 h (none: 3.9 h < 4 h), one after -> 2 sets
    assert pc.OdinPlanner.open_beam_sets(1, 1000 * 14.0, 4.0) == 2
    assert pc.OdinPlanner.open_beam_sets(1, 9 * 3600.0, 4.0) == 4          # before, 4 h, 8 h, after
    assert pc.OdinPlanner.open_beam_sets(3, 3600.0, 0.0) == 6              # only before and after each
    ob = next(t for s, t, _ in rows if "Open beam" in s)
    assert abs(ob - 2 * (10 * (10.0 + ov["image_s"]) + ov["ob_move_min"] * 60)) < 1e-9
    tot = sum(t for _, t, _ in rows)
    full = pc.with_availability(rows, 90.0)
    assert abs(sum(t for _, t, _ in full) - tot / 0.9) < 1e-6
    assert pc.OdinPlanner.projections_needed(8.0, 0.0275) == 457             # (π/2) x 8 mm / 27.5 µm


def test_markdown():
    rows = [("a", 3600.0, "assumption"), ("b", 7200.0, "computed")]
    md = pc.plan_markdown("odin", "900001", rows, ["x"], "We ask for 1 shift.", ["y"])
    assert "| **Total** | **3.0 h** | **3.0** | **1 shift of 8 h** |" in md


# --------------------------------------------------------------------------- validation against the twin
def _region_pixels(n=128, half_mm=3.0):
    """Indices of the 128 x 128 image within ±half_mm of the center (inside the iron plate, away from its edges)."""
    c = (np.arange(n) + 0.5) * pc.ODIN_FIELD_MM / n - pc.ODIN_FIELD_MM / 2
    return np.abs(c) < half_mm


def validate_noise(p, cfg, kind, t, report):
    """Counts the iron plate and the open beam for t seconds each, then compares the scatter of T = E / O over the
    110 µm pixels of the middle of the plate with the coach's prediction."""
    o = p.instrument()
    o.power_mw = 2.0
    st = p.state(cfg)
    o.move(choppers=st["choppers"], wfm_delta=st["wfm_delta"], pinhole=st["pinhole"], diffuser="in",
           shutter="open", sample="iron_plate", stage_rot=0.0)
    imgs = {}
    for name, x in (("E", 0.0), ("O", 0.5)):
        o.move(stage_x=x)
        if kind == "camera":
            o.camera(t, write=False)
            imgs[name] = o.last_image.astype(float) - 2.0 * t          # the dark signal (expected) subtracted
        elif kind == "tof":
            o.tof_image(t, write=False, pixels=128, lam_range=(1.0, 9.0), lam_bin=0.05)
            imgs[name] = o.last_image.astype(float)
        else:
            o.count(t, write=False)
            imgs[name] = o.last_image.astype(float)
    k = _region_pixels()
    T = (imgs["E"] / imgs["O"])[np.ix_(k, k)]
    measured = float(T.std() / T.mean())
    n = T.size
    pred = pc.OdinPlanner.noise(p.counts("iron_plate", cfg, pc.ODIN_FIELD_MM / 128, power_mw=2.0), t)
    line = (f"{cfg['choppers']:8s} {kind:7s} t = {t:6.0f} s: noise per 110 µm pixel predicted {pred * 100:.2f} %, "
            f"measured {measured * 100:.2f} % ± {measured / np.sqrt(2 * (n - 1)) * 100:.2f} % ({n} pixels)")
    print(line)
    report.append(line)
    return pred, measured


def fit_edge(lam, M, T, var):
    from scipy.optimize import least_squares
    w = 1 / np.sqrt(var)
    r = least_squares(lambda th: (M(th) - T) * w, x0=[0.0, 0.0, 0.0, 0.0], x_scale=[1e-4, 1e-2, 1e-2, 1e-1])
    return r.x[0]


def validate_edge(p, cfg, t, repeats, report, side_px=9):
    """Repeated counts of the iron plate (histogram mode of the Timepix3, t seconds each, sample and open beam),
    each fitted with the edge model of the coach; the scatter of the fitted positions against the predicted σ."""
    o = p.instrument()
    o.power_mw = 2.0
    st = p.state(cfg)
    lam0 = p.edges("iron_plate")[0][0]
    side = side_px * pc.ODIN_FIELD_MM / 128
    step = 0.004
    lam, M = p.edge_model("iron_plate", cfg, lam0, side_mm=side, step=step)
    edges = np.r_[lam - step / 2, lam[-1] + step / 2]
    o.move(choppers=st["choppers"], wfm_delta=st["wfm_delta"], pinhole=st["pinhole"], diffuser="in",
           shutter="open", sample="iron_plate", stage_rot=0.0)
    a = 64 - side_px // 2
    sl = slice(a, a + side_px)
    eps = []
    for i in range(repeats):
        spec = {}
        for name, x in (("E", 0.0), ("O", 0.5)):
            o.move(stage_x=x)
            o.tof_image(t, write=False, pixels=128, lam_range=(edges[0], edges[-1] + 1e-9), lam_bin=step)
            cube = o.last_cube.astype(float)
            spec[name] = cube[:len(lam), sl, sl].sum(axis=(1, 2))
        T = spec["E"] / spec["O"]
        var = T ** 2 * (1 / np.maximum(spec["E"], 1) + 1 / np.maximum(spec["O"], 1))
        eps.append(fit_edge(lam, M, T, var))
    eps = np.array(eps)
    pred = p.edge_precision("iron_plate", cfg, lam0, t, side_mm=side, power_mw=2.0, step=step)
    meas = float(eps.std(ddof=1))
    line = (f"{cfg['choppers']:8s} edge {lam0:.3f} Å, region {side:.2f} mm, t = {t:.0f} s: σ(edge)/edge predicted "
            f"{pred:.2e}, measured {meas:.2e} ± {meas / np.sqrt(2 * (repeats - 1)):.1e} ({repeats} counts; mean "
            f"shift {eps.mean():+.1e})")
    print(line)
    report.append(line)
    return pred, meas


def validate():
    p = pc.OdinPlanner()
    report = []
    t0 = time.time()
    only_edges = "edges" in sys.argv
    # noise per pixel: the counting time the coach gives for 3 % per 110 µm pixel
    for cfg, kind in ((WFM, "tof"), (NAT, "tof"), (CAM, "camera")):
        t, _ = p.time_for_noise("iron_plate", cfg, 0.03, side_mm=pc.ODIN_FIELD_MM / 128, power_mw=2.0)
        if not only_edges:
            validate_noise(p, cfg, kind, round(t), report)
    # the event mode (NeXus path of NICOS), a count short enough for the twin's limit per file
    if not only_edges:
        validate_noise(p, WFM, "events", 60, report)
    # the edge position: 1 mm region, WFM and natural
    validate_edge(p, WFM, 600, 30, report)
    validate_edge(p, NAT, 60, 30, report)
    report.append(f"({time.time() - t0:.0f} s)")
    out = os.path.join(pc.proposal_folder("odin", "validation").rsplit("/data/", 1)[0], "proposal_coach",
                       "validation_odin" + ("_edges" if only_edges else "") + ".txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print("written", out)


def validate_loki(t=1.0):
    """Short counts of the silica spheres, the D2O and the empty beam (t seconds: every neutron is written in the file,
    no event sampling), reduced with esssans (9 banks, merged in rear / middle / front); the relative uncertainty of
    the background-subtracted I(Q) per Q bin against the coach's prediction for the same time."""
    import loki_reduction as red
    from virtual_loki import VirtualLoki
    p = pc.LokiPlanner()
    cfg = ("3m", "off", 5.0)
    o = VirtualLoki(session=f"proposal_coach_validation_{t:g}s", seed=3)
    o.power_mw = 2.0
    o.move(collimation="3m", detector_distance=5.0, heavy_shutter="open", shutter="open")
    files, samp = {}, {}
    for s, tt in (("empty_beam", 2 * t), ("d2o", t), ("silica_spheres", t)):
        o.move(sample=s)
        files[s] = o.count(tt, title=s)
        samp[s] = float(red.lnx.read_twin(files[s]).get("event_sampling", 1.0))
        print(s, samp[s], flush=True)
    iq = red.reduce(files["silica_spheres"], background=files["d2o"], empty_beam=files["empty_beam"],
                    banks=[f"loki_detector_{i}" for i in range(9)])
    data = red.combine(iq, 0.1)
    rs, rb = p.rates("silica_spheres", cfg), p.rates("d2o", cfg)
    report = []
    qc = np.sqrt(pc.LOKI_Q_EDGES[1:] * pc.LOKI_Q_EDGES[:-1])
    for g in ("rear", "middle", "front"):
        q, I, dI = data[g]
        ns, ds = rs[g]
        nb, db = rb[g]
        ok = (ds > 0) & (db > 0) & (ns > 0)
        Ip = np.where(ok, ns / np.where(ok, ds, 1) - nb / np.where(ok, db, 1), np.nan)
        # the file keeps a fraction `sampling` of the neutrons (loki_nexus): its counts are Poisson with that mean
        ts, tb = t * samp["silica_spheres"], t * samp["d2o"]
        sp = np.where(ok, np.sqrt(ns / ts / np.where(ok, ds, 1) ** 2 + nb / tb / np.where(ok, db, 1) ** 2), np.nan)
        j = np.searchsorted(qc, q * (1 - 1e-6))
        j = np.clip(j, 0, len(qc) - 1)
        m = np.isfinite(Ip[j]) & (Ip[j] > 0) & (I > 0) & (I / dI > 3)
        ratio = (dI[m] / I[m]) / (sp[j][m] / Ip[j][m])
        line = (f"LoKI {g:6s} 3 m / 5 m, {t:g} s: relative uncertainty of I(Q), esssans / coach: median "
                f"{np.median(ratio):.2f} (16-84 %: {np.percentile(ratio, 16):.2f}-{np.percentile(ratio, 84):.2f}, "
                f"{m.sum()} Q bins); I(Q) esssans / twin model: median {np.median(I[m] / Ip[j][m]):.3f}")
        print(line, flush=True)
        report.append(line)
    out = os.path.join(pc.proposal_folder("loki", "validation").rsplit("/data/", 1)[0], "proposal_coach",
                       f"validation_loki_{t:g}s.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(chr(10).join(report) + chr(10))
    print("written", out)


if __name__ == "__main__":
    if sys.argv[1:2] == ["validate"]:
        validate()
    elif sys.argv[1:2] == ["validate_loki"]:
        validate_loki(float(sys.argv[2]) if len(sys.argv) > 2 else 1.0)
    else:
        for name, f in list(globals().items()):
            if name.startswith("test_") and callable(f):
                f()
                print("ok", name)
