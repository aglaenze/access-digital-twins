"""The data of the interactive pictures of the introductions (intro_widgets.py) that need tools or files the pages do
not have (NCrystal, the official LoKI geometry, the recorded beams of the twin): computed once, kept in small JSON files.

    python gen_intro_widget_data.py      (conda env mcstas)

odin/intro_data.json   transmission of 1 cm of α-iron against λ (NCrystal), and the d-spacings of its first families
loki/intro_data.json   the nine banks seen from the sample (angles of the corners), what each bank covers, and the
                       direct beam of the three collimations on the rear bank at 5 and 10 m (recorded beams)
"""
import json
import os

import numpy as np

import gen_intro_figures as G

HERE = os.path.dirname(os.path.abspath(__file__))


def odin():
    import NCrystal as NC
    cfg = "stdlib::Fe_sg229_Iron-alpha.ncmat"
    info, sc, ab = NC.createInfo(cfg), NC.createScatter(cfg), NC.createAbsorption(cfg)
    lam = np.linspace(1.0, 6.0, 600)
    e = NC.wl2ekin(lam)
    T = np.exp(-info.numberdensity * (sc.xsect(ekin=e) + ab.xsect(ekin=e)) * 1.0)
    fams = []
    for h in info.hklObjects():
        if len(fams) == 4:
            break
        fams.append(dict(hkl="".join(str(abs(int(np.ravel(v)[0]))) for v in (h.h, h.k, h.l)), d=round(float(h.d), 4)))
    out = dict(iron=dict(lam=[round(float(x), 4) for x in lam], T=[round(float(x), 5) for x in T], families=fams))
    with open(os.path.join(HERE, "odin", "intro_data.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)
    print("odin", fams)


def loki():
    lm, D = G._loki_detector(5.0)
    _, D10 = G._loki_detector(10.0)

    def ang(P):
        return (np.degrees(np.arctan2(P[:, 0], P[:, 2])), np.degrees(np.arctan2(P[:, 1], P[:, 2])))

    panels = []
    for det, tag in ((D, 5), (D10, 10)):
        for p in sorted(det.panels, key=lambda p: -np.linalg.norm(p.center)):
            if tag == 10 and p.bank != "rear":
                continue
            x, y = ang(G._corners(p))
            panels.append(dict(name=p.name, bank=p.bank, rear=tag, x=[round(-float(v), 3) for v in x],
                               y=[round(float(v), 3) for v in y]))
    cover = [dict(name=n, bank=b, a0=round(a0, 4), a1=round(a1, 3)) for n, b, a0, a1, _, _ in G.loki_bank_coverage()]
    beams = {}
    for name, cfg, _ in G.LOKI_CFGS:
        x, y, tx, ty, wt = G._loki_beam(cfg)
        for L in (5.0, 10.0):
            H, _, _ = np.histogram2d((x + tx * L) * 1e3, (y + ty * L) * 1e3, bins=64, range=[[-80, 80], [-80, 80]],
                                     weights=wt)
            beams[f"{name}|{L:g}"] = [[round(float(v), 3) for v in r] for r in (H.T / H.max())]
    out = dict(panels=panels, cover=cover, beamstop_m=float(lm.BEAMSTOP), beams=beams, beam_extent_mm=80)
    with open(os.path.join(HERE, "loki", "intro_data.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)
    print("loki", len(panels), cover)


if __name__ == "__main__":
    odin()
    loki()
