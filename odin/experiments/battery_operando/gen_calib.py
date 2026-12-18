"""Writes calib.json: the numbers the benches of "How does lithium enter a battery electrode?" use, all from the twin.

    python gen_calib.py          (about a minute: a few dozen images of the fast twin)

  * neutrons: Σ of every material of the cell (odin/samples/battery_graphite.yml) at 1.8 Å and weighted by the
    spectrum the camera sees (NCrystal, odin_mcstas.sigma_tot); the spectrum of the open beam and the one transmitted
    by the cell (beam hardening); Δμ against x (LixC6) for both;
  * X-rays: 100 keV, NIST XCOM mass attenuation coefficients (with coherent scattering) times the densities of the
    twin's materials (the same source as the contrast figure of the introduction, gen_intro_figures.CONTRAST);
  * the camera: for 128 and 512 pixels and the pinholes of 10 and 30 mm, the counts per pixel per second of the open
    beam and through the pristine electrode, and the noise of Δμ of one pixel in a pair of images of 120 s (measured
    on pairs of twin images of the same state), the blur of the twin (odin_hybrid: l·D/L and the scintillator);
  * the cycle: the lithium of the twin's model (gen_battery.lithium), slice by slice, for the game and the checks.
"""
import json
import os
import tempfile
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
TWIN = HERE.parents[2]
sys.path[:0] = [str(TWIN), str(TWIN / "odin"), str(TWIN / "odin" / "samples")]
import odin_mcstas as tw                      # noqa: E402
import odin_radiography as tomo               # noqa: E402
import sample_library as sl                   # noqa: E402
from odin_virtual import VirtualOdin          # noqa: E402
import gen_battery as gb                      # noqa: E402

SAMPLE = "battery_graphite"
CHORD_CM = 1.6
# X-rays, 100 keV: mass attenuation coefficients μ/ρ [cm²/g] (NIST XCOM, with coherent scattering)
MU_RHO_X = dict(H=0.2944, Li=0.1289, C=0.1514, O=0.1551, F=0.1448, Si=0.1835, P=0.1800, Al=0.1704, Fe=0.3717,
                Cr=0.3437, Ni=0.4443, Mo=1.03, Mn=0.3480)
AW = dict(H=1.008, Li=6.94, C=12.011, O=15.999, F=18.998, Si=28.086, P=30.974, Al=26.982, Fe=55.845, Cr=51.996,
          Ni=58.693, Mo=95.95, Mn=54.938)


def mu_x(formula, rho):
    """μ of X-rays at 100 keV [cm⁻¹] of a compound {element: atoms} of density rho [g/cm³]."""
    m = {e: n * AW[e] for e, n in formula.items()}
    tot = sum(m.values())
    return rho * sum(m[e] / tot * MU_RHO_X[e] for e in m)


def main():
    out = {}
    mats = sl.load("odin")[SAMPLE]["materials"]
    kmax = max(float(n.split("=")[1]) for n in mats if n.startswith("graphite x="))
    odin = VirtualOdin(session="battery_calib")
    folder = os.environ.get("TWIN_CALIB_FOLDER", os.path.join(tempfile.gettempdir(), "twin_battery_calib"))  # no spaces
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        os.remove(os.path.join(folder, f))
    odin.use_folder(folder)
    odin.move(sample=SAMPLE, choppers="natural", pinhole=0.01, diffuser="in", shutter="open")
    lam, wgt = odin.camera_spectrum()
    lam = np.asarray(lam, float)
    wgt = np.asarray(wgt, float)
    S = {k: tw.sigma_tot(mats[k], lam) for k in ("lithium", "separator", "PTFE", "aluminum", "stainless steel",
                                                   "graphite x=0.00", f"graphite x={kmax:.2f}")}
    S0 = S["graphite x=0.00"]
    dS = (S[f"graphite x={kmax:.2f}"] - S0) / kmax                    # Σ added per unit of x
    wT = wgt * np.exp(-S0 * CHORD_CM - S["PTFE"] * 0.2 - S["aluminum"] * 0.4)     # the beam behind the cell
    xs = np.linspace(0, 1.3, 131)
    lin = float(np.sum(wgt * dS) / np.sum(wgt))
    hard = [float(-np.log(np.sum(wT * np.exp(-CHORD_CM * x * dS)) / np.sum(wT)) / CHORD_CM) for x in xs]
    at18 = {k: float(np.interp(1.8, lam, v)) for k, v in S.items()}
    out["spectrum"] = dict(lam=[round(float(v), 3) for v in lam], open=[float(v) for v in wgt / wgt.max()],
                           behind=[float(v) for v in wT / wT.max()], dS=[round(float(v), 4) for v in dS],
                           S0=[round(float(v), 4) for v in S0])
    out["dmu_x"] = dict(x=[round(float(v), 3) for v in xs], hard=[round(v, 4) for v in hard], lin=lin,
                        at18=at18[f"graphite x={kmax:.2f}"] - at18["graphite x=0.00"])
    out["dmu_x"]["at18"] /= kmax
    # the layers, neutrons (camera-weighted, open beam) and X-rays (100 keV)
    def wmean(s):
        return float(np.sum(wgt * s) / np.sum(wgt))
    el_x = 0.65 * mu_x(dict(C=6), 2.26) + 0.35 * mu_x(dict(C=40, H=66, O=40, Li=1, P=1, F=6), 1.29)
    li_in_c6 = 0.65 * 2.26 * AW["Li"] / (6 * AW["C"])                # g/cm³ of Li in the electrode for x = 1
    layers = [
        dict(name="aluminum casing", n=wmean(S["aluminum"]), x=mu_x(dict(Al=1), 2.70)),
        dict(name="PTFE lining", n=wmean(S["PTFE"]), x=mu_x(dict(C=2, F=4), 2.20)),
        dict(name="steel collector", n=wmean(S["stainless steel"]),
             x=mu_x(dict(Fe=65, Cr=18, Ni=12, Mo=2, Mn=2, Si=1), 8.00)),
        dict(name="lithium metal", n=wmean(S["lithium"]), x=mu_x(dict(Li=1), 0.534)),
        dict(name="separator", n=wmean(S["separator"]),
             x=0.1 * mu_x(dict(Si=1, O=2), 2.20) + 0.9 * mu_x(dict(C=40, H=66, O=40, Li=1, P=1, F=6), 1.29)),
        dict(name="graphite, x = 0", n=wmean(S0), x=el_x),
        dict(name="graphite, x = 1", n=wmean(S0) + lin, x=el_x + li_in_c6 * MU_RHO_X["Li"]),
    ]
    out["layers"] = layers
    out["xray_note"] = "100 keV, NIST XCOM"
    # the camera: counts and noise per pixel, pairs of images of the pristine cell
    y = None
    cams = {}
    for pix in (128, 512):
        for D in (0.01, 0.03):
            odin.move(pinhole=D, cycle_time=0.0, shutter="closed", stage_x=0.0)
            dk = odin.camera(120.0, "dark", pixels=pix)
            odin.move(shutter="open", stage_x=0.5)
            ob = odin.camera(120.0, "ob", pixels=pix)
            odin.move(stage_x=0.0)
            a, b = odin.camera(120.0, "a", pixels=pix), odin.camera(120.0, "b", pixels=pix)
            O = tomo.beam_image(ob, dk)
            n = O.shape[0]
            yy = np.linspace(-7.05, 7.05, n + 1)[:-1] + 7.05 / n
            c = slice(int(n * 0.305), int(n * 0.695))
            e = (yy > 0.02) & (yy < 0.38)
            Ta, Tb = tomo.beam_image(a, dk) / O, tomo.beam_image(b, dk) / O
            d = -np.log(np.clip(Ta[e][:, c], 1e-4, None) / np.clip(Tb[e][:, c], 1e-4, None)) / CHORD_CM
            raw_o = tomo.image(ob)["data"] - tomo.image(dk)["data"]
            raw_a = tomo.image(a)["data"] - tomo.image(dk)["data"]
            cams[f"{pix}_{int(D * 1000)}"] = dict(
                pixels=pix, D_mm=D * 1e3, pix_mm=14.1 / pix,
                ob_rate=float(raw_o[:, c].mean() / 120), cell_rate=float(raw_a[e][:, c].mean() / 120),
                T_el=float(np.nanmean(Ta[e][:, c])), sig_pix_120=float(np.nanstd(d)),
                blur_um=float(1e3 * np.hypot(0.05 * D / 10.5 / np.sqrt(12), 0.1e-3 if pix <= 128 else 0.02e-3) * 1e3))
            print(pix, D, cams[f"{pix}_{int(D * 1000)}"])
    out["camera"] = cams
    # the cycle of the twin (gen_battery): the lithium of each slice, every 0.5 h
    times = [float(t) for t in gb.TIMES]
    out["cycle"] = dict(t=times, x=[[round(float(v), 4) for v in gb.lithium(t)] for t in times],
                        t_lith=gb.T_LITH, x_irr=gb.X_IRR, x_rev=gb.X_REV, t_delith=gb.T_DELITH, crate=35.0,
                        current_mA=1.37, slices=gb.N_SLICES, thick_mm=gb.T_GR)
    with open(HERE / "calib.json", "w", encoding="utf-8") as f:
        json.dump(out, f)
    print("Δμ per x: linear (open beam)", round(lin, 3), "hardened at x = 1", round(np.interp(1, xs, hard), 3),
          "at 1.8 Å", round(out["dmu_x"]["at18"], 3))
    for l in layers:
        print(f"{l['name']:18s} neutrons {l['n']:.3f}  X-rays {l['x']:.3f} cm-1")


if __name__ == "__main__":
    main()
