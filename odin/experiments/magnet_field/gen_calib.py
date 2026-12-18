"""Calibrates the fast twin of the game (kit.game_measure) on counts of the twin itself, and checks it.

    python gen_calib.py            # writes calib.json (a minute: P0 and the matrix of the coil at 0°, 150 s each)

From the twin (VirtualOdin, hybrid mode, the setup of the series: natural pulse, pinhole 20 mm), in a folder of its
own (McStas_runs/twin/calib_magnet):
  * P0 from the two images without the sample (spin ±y, analyzer y), 2 to 5 Å;
  * the rate of the central 8 × 8 pixels (0.9 mm) per wavelength bin with the coil in the beam: (N+ + N−) / t of the
    spin ±y, analyzer y (the polarizer and analyzer included, both spins: what game_measure shares into N±);
  * ∫B dl at the center of the coil, as a vector, from the field map (Biot-Savart): the axis and angle of the game;
and it compares P_yy, P_zz, P_yz, P_zy of the game's model with the matrix the twin measured at the center.
"""
import json
import os
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent.parent.parent), str(HERE.parent.parent), str(HERE)]
import odin_polarized as pol  # noqa: E402
from odin_virtual import VirtualOdin  # noqa: E402
import kit  # noqa: E402

FOLDER = os.path.join(os.path.expanduser("~"), "McStas_runs", "twin", "calib_magnet", "raw")


def main():
    os.makedirs(FOLDER, exist_ok=True)
    o = VirtualOdin(session="calib_magnet")
    o.use_folder(FOLDER)
    o.move(sample="magnet_solenoid", **kit.SETTINGS, shutter="open", stage_x=0.5, stage_rot=0.0, polarizer="in")
    e = {}
    for s in ("+y", "-y"):
        o.move(spin_in=s, spin_out="y")
        e[s] = pol.read(o.polarimetry(kit.T_IMG, title=f"calib no sample {s}"))[0]
    o.move(stage_x=0.0)
    files = o.polarization_matrix(kit.T_IMG, title="calib coil 0 deg")
    lam = pol.read(files[("+y", "y")])[1]
    k = (lam >= 2) & (lam <= 5)
    a, b = e["+y"][k].sum(0), e["-y"][k].sum(0)
    P0 = float(np.nanmean(pol.polarization(a, b)[0]))
    c = slice(60, 68)
    cy = {s: pol.read(files[(s, "y")])[0][:, c, c].sum(axis=(1, 2)) for s in ("+y", "-y")}
    rate = (cy["+y"] + cy["-y"]) / kit.T_IMG
    B, mu, vox = pol.sample_maps("solenoid")
    m = B.shape[0] // 2
    Jv = (B[m - 2:m + 2, m - 2:m + 2].sum(axis=2) * vox).mean(axis=(0, 1)) * 1e6     # µT·m, the central 0.8 mm
    out = dict(lam=[round(float(v), 4) for v in lam], P0=round(P0, 4), rate=[round(float(v), 2) for v in rate],
               J_center_vec=[round(float(v), 4) for v in Jv], u_center=[round(float(v), 4) for v in Jv / np.linalg.norm(Jv)],
               t=kit.T_IMG, pixels="8 x 8 central pixels (0.88 mm)")
    with open(HERE / "calib.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    # the check: the game's model against the twin's own matrix at the center
    raw = {kk: pol.read(p)[0][:, c, c].sum(axis=(1, 2)) for kk, p in files.items()}
    Pg = kit.game_P(lam, Jv)
    print(f"P0 = {P0:.4f} (true {pol.P0:.4f}); |J| = {np.linalg.norm(Jv):.3f} µT·m; rate 2-5 Å: {rate[k].sum():.0f} /s")
    for comp in kit.GAME_COMPONENTS:
        i, j = "xyz".index(comp[0]), "xyz".index(comp[1])
        Pm = pol.polarization(raw[(f"+{comp[0]}", comp[1])], raw[(f"-{comp[0]}", comp[1])])[0] / P0
        print(f"P{comp}: twin " + " ".join(f"{v:+.2f}" for v in Pm[::3]) + " | game " + " ".join(f"{v:+.2f}" for v in Pg[::3, i, j]))


if __name__ == "__main__":
    main()
