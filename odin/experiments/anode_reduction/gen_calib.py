"""The calibration of the benches of "Where has the fuel-cell anode been reduced?" (calib.json), from the twin itself:

    python gen_calib.py            # counts if needed (C:/Users/agrgl/McStas_runs/twin/test_anode/calib), then calib.json

  * theory: Σ(λ) of an anode support reduced to r = 0 and r = 1, and the part of each phase (NiO, Ni, zirconia),
    from NCrystal (the materials of odin/samples/gen_anode.py): module 1 (Σ is a straight line in r) and module 2
    (the same, blurred by the resolution of each chopper mode);
  * measured: what the twin gives with the setup of the series (WFM δ = 0.30 m, pinhole 30 mm, Timepix3 in histogram
    mode): a dark of 60 s, the open beam and each of the three holders for 1 h. Σ(λ) of each bar and area, the edge
    heights, the calibration lines, the reduction degrees found (the "truth" of the measured answers, and of the game);
  * noise: the scatter of the edge heights between the 0.5 mm cells of a uniform bar (the reference bar), for 1 h: the
    error of a height in any area and for any time scales as 1 / √(cells × t) (the counts are Poisson), used by the
    time planner of module 3 and by the game.
"""
import json
import os
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ODIN = HERE.parent.parent
sys.path[:0] = [str(ODIN.parent), str(ODIN), str(ODIN / "samples")]
import odin_mcstas as tw  # noqa: E402
import odin_phases as ph  # noqa: E402
import gen_anode as ga  # noqa: E402

FOLDER = "C:/Users/agrgl/McStas_runs/twin/test_anode/calib"
SET = dict(choppers="wfm", wfm_delta=0.30, pinhole=0.03, diffuser="in")
T_H = 3600.0
AREAS = {"A": (-6.75, 2.75, 0.75, 6.25), "B": (3.25, 6.75, 0.75, 6.25), "ref": ph.BARS["bottom"],
         "A_top": (-6.75, 2.75, 4.75, 6.25), "A_mid": (-6.75, 2.75, 2.75, 4.25), "A_bot": (-6.75, 2.75, 0.75, 2.25)}
STANDARDS = {"std0": ("anode_standards_a", "top", 0.0), "std52": ("anode_standards_a", "bottom", 0.52),
             "std11": ("anode_standards_b", "top", 0.11), "std92": ("anode_standards_b", "bottom", 0.92)}


def counts():
    from odin_virtual import VirtualOdin
    os.makedirs(FOLDER, exist_ok=True)
    files = {}
    names = {"dark": ("anode_standards_a", "closed", 0.0, 60.0), "open": ("anode_standards_a", "open", 0.5, T_H),
             "anode_standards_a": ("anode_standards_a", "open", 0.0, T_H),
             "anode_standards_b": ("anode_standards_b", "open", 0.0, T_H),
             "anode_loaded_700C": ("anode_loaded_700C", "open", 0.0, T_H)}
    have = {p.stem.split("__")[0]: str(p) for p in pathlib.Path(FOLDER).glob("*__*.nxs")}
    odin = None
    for k, (smp, sh, x, t) in names.items():
        if k in have:
            files[k] = have[k]
            continue
        if odin is None:
            odin = VirtualOdin(session="anodecal")
            odin.use_folder(FOLDER)
        odin.move(sample=smp, shutter=sh, stage_x=x, **SET)
        f = odin.tof_image(t, title=k)
        dst = os.path.join(FOLDER, f"{k}__.nxs")
        os.replace(f, dst)
        files[k] = dst
        print("counted", k)
    return files


def r3(a, n=4):
    return [round(float(v), n) for v in np.asarray(a)]


def main():
    out = {}
    # ------------------------------------------------------------------ theory (NCrystal)
    lam = np.round(np.arange(2.70, 4.5001, 0.005), 4)
    s0 = tw.sigma_tot(ga.material(0.0), lam)
    s1 = tw.sigma_tot(ga.material(1.0), lam)
    solid = 1 - ga.P0
    phases = {"NiO": ("NiO_sg225.ncmat", solid * ga.V_NIO), "Ni": ("Ni_sg225.ncmat", solid * ga.V_NIO * ga.NI_PER_NIO),
              "YSZ": ("ZrO2_sg137_Zirconia.ncmat", solid * (1 - ga.V_NIO))}
    parts = {k: tw.sigma_tot(c, lam) * f for k, (c, f) in phases.items()}   # Σ of each phase, at its full amount
    out["theory"] = dict(lam=r3(lam), s0=r3(s0), s1=r3(s1), nio=r3(parts["NiO"]), ni=r3(parts["Ni"]),
                         ysz=r3(parts["YSZ"]), check=float(np.max(np.abs(parts["NiO"] + parts["YSZ"] - s0))))
    # ------------------------------------------------------------------ the twin's counts
    f = counts()
    cubes = {k: ph.Cube(f[k], f["open"], f["dark"]) for k in ("anode_standards_a", "anode_standards_b",
                                                               "anode_loaded_700C")}
    spec, heights = {}, {}
    for key, (holder, bar, r) in STANDARDS.items():
        s, ds = cubes[holder].region_sigma(ph.BARS[bar])
        spec[key] = dict(s=r3(s), ds=r3(ds, 5), r=r)
        heights[key] = {e: float(v) for e, v in ph.edge_heights(cubes[holder].lam, s).items()}
    c = cubes["anode_loaded_700C"]
    for key, rect in AREAS.items():
        s, ds = c.region_sigma(rect)
        spec[key] = dict(s=r3(s), ds=r3(ds, 5))
        heights[key] = {e: float(v) for e, v in ph.edge_heights(c.lam, s).items()}
    std = list(STANDARDS)
    cal = ph.calibrate([STANDARDS[k][2] for k in std], [heights[k] for k in std])
    rs = {k: float(ph.reduction(heights[k], cal)[0]) for k in AREAS}
    out["measured"] = dict(lam=r3(c.lam), spec=spec, heights=heights, cal={k: list(v) for k, v in cal.items()},
                           r=rs, t_s=T_H)
    # ------------------------------------------------------------------ noise: cells of the reference bar
    sig = c.sigma(block=1)
    x0, x1, y0, y1 = ph.BARS["bottom"]
    ctr = c.centers
    ix = (ctr >= x0) & (ctr <= x1)
    iy = (ctr >= y0) & (ctr <= y1)
    cells = sig[:, iy][:, :, ix]
    h = ph.edge_heights(c.lam, cells)
    noise = {e: float(np.nanstd(v)) for e, v in h.items()}            # one 0.5 mm cell, 1 h
    r_cells, _ = ph.reduction(h, cal)
    out["noise"] = dict(h_cell_1h=noise, r_cell_1h=float(np.nanstd(r_cells)), cell_mm=ph.CELL,
                        n_cells_ref=int(ix.sum() * iy.sum()))
    # scatter of r between cells of the reference for blocks of 1 to 7 cells (0.5 to 3.5 mm)
    blk = {}
    for b in (1, 2, 3, 4, 5, 7):
        sb = c.sigma(block=b)
        n = sb.shape[-1]
        cb = -ph.FIELD + ph.CELL * b * (np.arange(n) + 0.5)
        jx = (cb - ph.CELL * b / 2 >= x0 - 1e-6) & (cb + ph.CELL * b / 2 <= x1 + 1e-6)
        jy = (cb - ph.CELL * b / 2 >= y0 - 1e-6) & (cb + ph.CELL * b / 2 <= y1 + 1e-6)
        rb, _ = ph.reduction(ph.edge_heights(c.lam, sb[:, jy][:, :, jx]), cal)
        blk[b] = float(np.nanstd(rb))
    out["noise"]["r_block_1h"] = blk
    # whole-bar standards: the error of r from the calibration (fit of 4 points)
    out["true"] = dict(A=0.39, B=0.28, ref=0.27)
    with open(HERE / "calib.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"))
    print("theory check (NiO + YSZ - s0):", out["theory"]["check"])
    print("cal", {k: [round(v, 4) for v in cal[k]] for k in cal})
    print("r", {k: round(v, 3) for k, v in rs.items()})
    print("noise", out["noise"])


if __name__ == "__main__":
    main()
