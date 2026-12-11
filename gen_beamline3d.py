"""The geometry of the 3D views of ODIN and LoKI (beamline3d.js, shown by intro_widgets.beamline_3d): read from the
official McStas models, as McStas's own 3D viewer (mcdisplay, WebGL) draws them, and written to
odin/beamline3d.json and loki/beamline3d.json (committed: the pages do not need McStas).

    python gen_beamline3d.py            # both (needs the two mcdisplay views below)

ODIN: McStas_runs/twin/odin/display/wfm/view/instrument.json (odin/show_3d.py --mode wfm): every guide element with
its real (elliptic) profile, every chopper disc with its slits. Downstream of the guide (pinhole, sample, camera) the
model of the twin (odin_mcstas.py) has no drawing: beamline3d.js places them from their distances
(gen_intro_figures.py).
LoKI: McStas_runs/twin/loki/display/view/instrument.json (mcdisplay of LOKI_main.instr, default parameters: 3 m
collimation, rear bank at 5 m; run in a copy of LOKI/instr):
    python <mcstas>/share/mcstas/tools/Python/mcdisplay/webgl/mcdisplay.py LOKI_main.instr --nobrowse --default
           -n 30 --dirname view --timeout 1
benders, guides, choppers, apertures; the nine detector panels from loki/loki_mcstas.py (PANELS_OFFICIAL, the
positions of LOKI_main.instr).
"""
import ast
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = "C:/Users/agrgl/McStas_runs/twin"
FRAME = None      # (R, s, z0): the frame of the drawing, p' = R^T (p - s) + (0, 0, z0); None: McStas global frame


def _load(path):
    d = json.load(open(path))
    out = []
    for c in d["components"]:
        m4 = c["m4"] if isinstance(c["m4"], list) else ast.literal_eval(c["m4"])
        dc = c["drawcalls"] if isinstance(c["drawcalls"], list) else ast.literal_eval(c["drawcalls"])
        out.append((c["name"], np.array(m4, float).reshape(4, 4), dc))
    return out


def _points(dc):
    """All the points of the multilines and polyhedra of a component, local frame (n, 3)."""
    p = [a for c in dc if c["key"] == "multiline" for a in zip(c["args"][0::3], c["args"][1::3], c["args"][2::3])]
    for c in dc:
        if c["key"] == "polyhedron":
            p += [tuple(v) for v in json.loads(c["args"][0])["vertices"]]
    return np.array(p, float).reshape(-1, 3)


def _glob(m4, p):
    g = np.asarray(p, float) @ m4[:3, :3].T + m4[:3, 3]
    if FRAME is not None:
        R, s, z0 = FRAME
        g = (g - s) @ R + np.array([0.0, 0.0, z0])
    return g


def _profile(m4, dc, x0=0.0, n=6):
    """A guide element drawn with multilines (ODIN) as stations [z, x center, y center, half width, half height]."""
    g = _glob(m4, _points(dc))
    zs = np.unique(np.round(g[:, 2], 4))
    pick = zs[np.unique(np.linspace(0, len(zs) - 1, n).round().astype(int))]
    st = []
    for z in pick:
        s = g[np.abs(g[:, 2] - z) < 6e-5]
        st.append([round(float(z), 4), round(float((s[:, 0].max() + s[:, 0].min()) / 2 - x0), 4),
                   round(float((s[:, 1].max() + s[:, 1].min()) / 2), 4),
                   round(float((s[:, 0].max() - s[:, 0].min()) / 2), 4),
                   round(float((s[:, 1].max() - s[:, 1].min()) / 2), 4)])
    return st


def _disc(m4, dc):
    """A DiskChopper drawing: the disc (center, radius) and its slit [angle from, angle to, r in, r out] (angles
    around the disc center, in the plane x-y, radians)."""
    circ = [c["args"] for c in dc if c["key"] == "circle"]
    if circ:                                # ('xy', x, y, z, r)
        cen, r = _glob(m4, np.array([circ[0][1:4]], float))[0], float(circ[0][4])
    else:                                   # McStas 3.10 DiskChopper: a "disc" (x, y, z, r, normal)
        dsc = [c["args"] for c in dc if c["key"] == "disc"][0]
        cen, r = _glob(m4, np.array([dsc[0:3]], float))[0], float(dsc[3])
    p = _glob(m4, _points(dc))
    if not len(p):
        return cen, r, None
    a = np.arctan2(p[:, 1] - cen[1], p[:, 0] - cen[0])
    mid = math.atan2(np.sin(a).mean(), np.cos(a).mean())
    da = (a - mid + np.pi) % (2 * np.pi) - np.pi
    rr = np.hypot(p[:, 0] - cen[0], p[:, 1] - cen[1])
    return cen, r, [round(float(mid + da.min()), 4), round(float(mid + da.max()), 4),
                    round(float(max(rr.min(), 0.0)), 4), round(float(min(rr.max(), r)), 4)]


def _xy(cen, x0=0.0):
    return [round(float(cen[0] - x0), 4), round(float(cen[1]), 4)]


# ------------------------------------------------------------------------------------------------------------ ODIN
ODIN_CHOPPERS = (   # (id, label, component prefixes, turns per second, family): gen_intro_figures.ODIN_CHOPPER_LIST
    ("wfm1", "WFM 1", ("wfmc_1",), 56, "wfm"), ("wfm2", "WFM 2", ("wfmc_2",), 56, "wfm"),
    ("fo1", "FO 1", ("fo_chopper_1",), 42, "fo"), ("bp1", "BP 1", ("bp1_chopper",), 7, "bp"),
    ("fo2", "FO 2", ("fo_chopper_2",), 42, "fo"), ("bp2", "BP 2", ("bp_chopper2",), 7, "bp"),
    ("t0a", "T0 (disc 1)", ("t0_chopper_alpha",), 28, "t0"), ("t0b", "T0 (disc 2)", ("t0_chopper_beta",), 28, "t0"),
    ("fo3", "FO 3", ("fo_chopper_3",), 28, "fo"), ("fo4", "FO 4", ("fo_chopper_4",), 14, "fo"),
    ("fo5", "FO 5", ("fo_chopper_5",), 14, "fo"))


def odin():
    global FRAME
    FRAME = None
    comps = _load(f"{RUNS}/odin/display/wfm/view/instrument.json")
    x0 = 0.026                      # the optical axis of ODIN is 2.6 cm off the source axis: the beam axis is x = 0
    guides = []
    for name, m4, dc in comps:
        if name.startswith(("bi", "NBOA_drawing", "g1", "g2", "g3", "g4", "g5", "g6")) and len(_points(dc)) > 100:
            guides.append({"name": name, "st": _profile(m4, dc, x0)})
    choppers = []
    for cid, label, prefixes, nu, fam in ODIN_CHOPPERS:
        slits, cen, r = [], None, None
        for name, m4, dc in comps:
            if name.startswith(prefixes) and any(c["key"] == "circle" for c in dc):
                cen, r, s = _disc(m4, dc)
                if s:
                    slits.append(s)
        choppers.append({"id": cid, "label": label, "family": fam, "nu": nu, "z": round(float(cen[2]), 4),
                         "c": _xy(cen, x0), "r": r, "slits": slits})
    return {"instrument": "odin", "guides": guides, "choppers": choppers}


# ------------------------------------------------------------------------------------------------------------ LoKI
LOKI_CHOPPERS = (("c1a", "Chopper 1A", "Chopper1A"), ("c1b", "Chopper 1B", "Chopper1B"),
                 ("c2a", "Chopper 2A", "Chopper2A"), ("c2b", "Chopper 2B", "Chopper2B"))


def loki():
    """Drawn in the frame of the collimation (z along the beam that reaches the sample, y up), z = 0 at the source
    plane and the sample at z = L1 = 23.52 m (loki_mcstas.L1): the benders lower the beam by 0.55 m."""
    global FRAME
    FRAME = None
    comps = _load(f"{RUNS}/loki/display/view/instrument.json")
    by = {n: (m4, dc) for n, m4, dc in comps}
    sm4 = by["Sample"][0]
    FRAME = (sm4[:3, :3], sm4[:3, 3], 23.52)
    source = [round(float(v), 4) for v in _glob(by["Source"][0], np.zeros((1, 3)))[0]]
    guides, slits = [], []
    for k, (name, m4, dc) in enumerate(comps):
        if name.startswith(("bender", "guide", "colGuide", "flighttube")) and len(_points(dc)) > 8:
            # (drawn face by face: the center line is the component's own axis, local z from 0 to its length; a
            # Vertical_Bender follows its arc, y = +-(R - sqrt(R^2 - z^2)), R = 61.25 m, with the sign that ends on
            # the next component. The section is the one of the model: guidewidth x guideheight = 3 cm x 2.5 cm,
            # the flight tubes 10 cm x 10 cm.)
            L = float(_points(dc)[:, 2].max())
            z = np.linspace(0.0, L, 13 if name.startswith("bender") else 2)
            nxt = _glob(comps[k + 1][1], np.zeros((1, 3)))[0]
            best = None
            for sgn in ((1.0, -1.0) if name.startswith("bender") else (0.0,)):
                y = sgn * (61.25 - np.sqrt(61.25 ** 2 - z ** 2))
                g = _glob(m4, np.c_[np.zeros_like(z), y, z])
                d = np.linalg.norm(g[-1] - nxt)
                if best is None or d < best[0]:
                    best = (d, g)
            hw, hh = (0.05, 0.05) if name.startswith("flighttube") else (0.015, 0.0125)
            guides.append({"name": name, "st": [[round(float(p[2]), 4), round(float(p[0]), 4),
                                                 round(float(p[1]), 4), hw, hh] for p in best[1]]})
        if name.startswith(("fourjawslit", "sampleaperture")):
            p = _glob(m4, _points(dc))
            slits.append({"name": name, "z": round(float(p[:, 2].mean()), 4),
                          "hw": round(float(np.abs(p[:, 0]).min()), 4), "hh": round(float(np.abs(p[:, 1]).min()), 4)})
    choppers = []
    for cid, label, comp in LOKI_CHOPPERS:
        m4, dc = by[comp]
        cen, r, s = _disc(m4, dc)
        choppers.append({"id": cid, "label": label, "family": "loki", "nu": 14, "z": round(float(cen[2]), 4),
                         "c": _xy(cen), "r": r, "slits": [s] if s else []})
    sys.path.insert(0, os.path.join(HERE, "loki"))
    import loki_mcstas as lm
    panels = []
    for reardet in (5.0, 10.0):
        for p in lm.Detector(reardet).panels:
            if reardet == 10.0 and p.bank != "rear":
                continue
            P = [p.center + sx * p.w / 2 * p.R[0] + sy * p.h / 2 * p.R[1] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            panels.append({"name": p.name if reardet == 5.0 else "rear_10m", "bank": p.bank, "tubes": p.tubes,
                           "w": p.w, "h": p.h, "corners": [[round(float(c[0]), 4), round(float(c[1]), 4),
                                                            round(float(c[2] + 23.52), 4)] for c in P]})
    FRAME = None
    return {"instrument": "loki", "source": source, "guides": guides, "choppers": choppers, "apertures": slits, "panels": panels,
            "beamstop": lm.BEAMSTOP}


if __name__ == "__main__":
    for f, path in ((odin, "odin/beamline3d.json"), (loki, "loki/beamline3d.json")):
        d = f()
        with open(os.path.join(HERE, path), "w") as fh:
            json.dump(d, fh, separators=(",", ":"))
        print(path, os.path.getsize(os.path.join(HERE, path)), "bytes")
