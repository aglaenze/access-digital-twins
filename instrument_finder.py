"""Which instrument for my sample? (the button of the hall of the catalogue, app only; her decision of 2026-12-02/03)

The student describes a sample (a solid piece of a material, or particles in a liquid) or takes one of the sample
library, and says what they want to know. For each instrument of the twin the tool shows what it would see, computed
with the twin's own physics (no McStas run, a few seconds, cached):

    ODIN  the beam's eye view at 3 Å and the transmission T(λ) of the sample (NCrystal cross sections, Bragg edges;
          for a library sample the radiograph of the sample builder, builder_api)
    LoKI  the scattering dΣ/dΩ(Q) of the particles (sample_library.loki_cross_section, as the LoKI twin) with the Q
          range of LoKI; a solid piece: no small-angle model in the twin (said in words)
    DREAM, BIFROST: one sentence each (no model of them in the twin)

and ranks the instruments for the question, with the reason in words (length scale, contrast, transmission).

    options()                       what the form offers (questions, materials, particles, library samples)
    analyze(sample, question)       {title, notes, figures {scales, odin, loki} (PNG base64), verdict [...]}

sample: {"source": "library", "instrument": "odin"|"loki", "name": ...}
        {"source": "solid", "material": <label of the material catalogue of the sample builder>, "thickness_mm",
         "width_mm"}
        {"source": "particles", "particle": <SLD name>, "radius_nm", "d2o": 0..1, "fraction_pct", "thickness_mm"}
Served by container/twin_app.py (GET /twin/finder: options; POST /twin/finder: analyze). Not offered in a class: a
class gives the teacher's pages, and its students have no free beamtime of their own (FreeBeamtime.from_address is
ignored there).
"""
import base64
import io
import json
import os
import sys
import threading

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, "loki"), os.path.join(HERE, "odin")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

LAM_ODIN = np.linspace(1.0, 8.0, 281)        # Å: the band of ODIN (the T(λ) curve)
LAM_IMAGE = 3.0                              # Å: the beam's eye view
Q_LOKI = (3e-3, 0.6)                         # Å⁻¹: what LoKI measures (builder_loki.Q_RANGE)
LAM_LOKI = 6.0                               # Å: a typical LoKI wavelength (transmission of a solid)
# length scales [m] each instrument resolves (the figure "which scale")
SCALES = [("dream", "DREAM", 5e-11, 2e-9, "distances between atoms (powder diffraction)"),
          ("loki", "LoKI", 5e-10, 1e-7, "particles, pores, molecules (π/Q, Q from 0.003 to 0.6 Å⁻¹)"),
          ("odin", "ODIN", 5e-5, 0.2, "an image: from a pixel (55 µm) to the largest field (20 cm)")]
NAMES = dict(odin="ODIN", loki="LoKI", dream="DREAM", bifrost="BIFROST")
QUESTIONS = [
    dict(id="inside", label="Where is something inside it?", hint="an image of the inside: a crack, a hidden part, "
         "water, a lithium front"),
    dict(id="phases", label="Which crystals, strain or texture, and where?", hint="phases, strain or grains, mapped "
         "over a piece"),
    dict(id="nano", label="How big are particles or pores of 1 to 100 nm?", hint="nanoparticles, proteins, micelles, "
         "pores"),
    dict(id="atoms", label="How are the atoms arranged in the crystal?", hint="the crystal structure, a magnetic "
         "order"),
    dict(id="motion", label="How do the atoms or the spins move?", hint="vibrations, diffusion, magnetic "
         "excitations"),
]
_LOCK = threading.Lock()
_CACHE = {}


def _png(fig):
    import matplotlib.pyplot as plt
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


# --------------------------------------------------------------------------- what the form offers
def options():
    import builder_api as B
    import sample_library as sl
    solids = [dict(group=g, label=it["label"]) for g, items in B.material_catalogue().items() for it in items
              if "void" not in it["label"]]
    parts = [k for k in sl.SLD if k not in ("D2O", "H2O")]
    lib = [dict(instrument=i, name=n, title=s.get("name") or n) for i in ("odin", "loki")
           for n, s in sl.load(i).items() if n not in ("empty_beam", "empty_cell", "d2o")]
    return dict(questions=QUESTIONS, solids=solids, particles=parts, library=lib)


# --------------------------------------------------------------------------- the sample, in the twin's terms
def _material_spec(label):
    import builder_api as B
    for items in B.material_catalogue().values():
        for it in items:
            if it["label"] == label:
                return it["spec"]
    raise ValueError(f"unknown material {label!r}")


def _sigma(spec, lams):
    """Σ(λ) [1/cm] of a material spec of the sample builder (NCrystal: Bragg edges, incoherent, absorption)."""
    import samplecraft as sc
    cfg, _ = sc.resolve_materials({"m": spec})
    return np.asarray(sc.sigma(cfg["m"], list(lams)), float)


def _odin_library(name):
    """(image at 3 Å, extent [mm], T(λ) mean over the sample's pixels, size [mm]) of an ODIN library sample, from the
    scene of the sample builder (cached: a rock takes ~20 s)."""
    import builder_api as B
    import odin_hybrid as oh
    d = B.load("odin", "sample", name)
    scene, _, _, _, k = B.built(d["recipe"], d["holder"], view=True)
    T = oh.scene_transmission(B._Mem(scene, k), 0.0, 0.0)
    lo, hi = B._sample_bounds(B.compose(d["recipe"], d["holder"], view=True))
    size = float(max(hi[0] - lo[0], hi[1] - lo[1]))
    half = max(7.05, 0.6 * size)
    g = np.linspace(-half, half, 161) * 1e-3
    X, Y = np.meshgrid(g, g)
    img = T(X.ravel(), Y.ravel(), np.full(X.size, LAM_IMAGE)).reshape(X.shape)
    sel = np.flatnonzero(img.ravel() < 0.999)
    if sel.size > 300:
        sel = sel[np.linspace(0, sel.size - 1, 300).astype(int)]
    if sel.size:
        xs, ys = X.ravel()[sel], Y.ravel()[sel]
        t_lam = np.array([np.mean(T(xs, ys, np.full(xs.size, lam))) for lam in LAM_ODIN])
    else:
        t_lam = np.ones_like(LAM_ODIN)
    return img, half, t_lam, size


def _normalize(sample):
    """The sample as the figures need it: {kind solid|particles, title, ...}."""
    import sample_library as sl
    src = sample.get("source")
    if src == "library":
        ins, name = sample.get("instrument"), sample.get("name")
        lib = sl.load(ins)
        if name not in lib:
            raise ValueError(f"no sample {name!r} in the library of {ins}")
        s = lib[name]
        if ins == "odin":
            key = ("odin", name, os.path.getmtime(s["file"]))
            with _LOCK:
                if key not in _CACHE:
                    _CACHE[key] = _odin_library(name)
            img, half, t_lam, size = _CACHE[key]
            return dict(kind="solid", title=s.get("name") or name, library=("odin", name), image=img, half=half,
                        t_lam=t_lam, size_mm=size, sigma=None, thickness_mm=None)
        return dict(kind="particles", title=s.get("name") or name, library=("loki", name), spec=s, radius=None)
    if src == "solid":
        t, w = float(sample.get("thickness_mm", 5)), float(sample.get("width_mm", 10))
        if not (0.01 <= t <= 500 and 0.1 <= w <= 500):
            raise ValueError("thickness 0.01 to 500 mm, width 0.1 to 500 mm")
        sig = _sigma(_material_spec(sample["material"]), LAM_ODIN)
        return dict(kind="solid", title=f"{sample['material']}, {t:g} mm thick, {w:g} mm wide", library=None,
                    t_lam=np.exp(-sig * t / 10), size_mm=w, thickness_mm=t, sigma=sig, image=None)
    if src == "particles":
        r_nm, x = float(sample.get("radius_nm", 5)), float(sample.get("d2o", 1.0))
        phi, gap = float(sample.get("fraction_pct", 1.0)) / 100, float(sample.get("thickness_mm", 1.0))
        if not (0.2 <= r_nm <= 5000 and 0 <= x <= 1 and 1e-5 <= phi <= 0.3 and 0.1 <= gap <= 10):
            raise ValueError("radius 0.2 nm to 5 µm, D₂O fraction 0 to 1, volume fraction 0.001 % to 30 %, "
                             "cell 0.1 to 10 mm")
        if sample.get("particle") not in sl.SLD:
            raise ValueError(f"unknown particle material {sample.get('particle')!r}")
        spec = dict(model="sphere", particle=sample["particle"], parameters=dict(radius=r_nm * 10),
                    volume_fraction=phi, solvent=dict(d2o_fraction=x), thickness_mm=gap)
        solvent = "D₂O" if x == 1 else "H₂O" if x == 0 else f"{x * 100:.0f} % D₂O"
        return dict(kind="particles", title=f"{sample['particle']} spheres of {r_nm:g} nm radius, {phi * 100:g} % in "
                    f"{solvent}", library=None, spec=spec, radius=r_nm * 10)
    raise ValueError("choose a sample")


def _liquid_t(spec, lams):
    """T(λ) of a liquid sample in its quartz cell (the removal and absorption of the LoKI twin)."""
    _, _, thick, mu_abs, mu_rem = __import__("sample_library").loki_sample(spec)
    return np.exp(-thick * (mu_abs * np.asarray(lams) / 1.798 + mu_rem))


# --------------------------------------------------------------------------- the figures
def _fig_scales(s):
    import matplotlib.pyplot as plt
    import plot_style as ps
    ps.use()
    fig, ax = plt.subplots(figsize=(8.4, 2.6))
    colors = dict(dream=ps.BLUE, loki=ps.ORANGE, odin=ps.GREEN)
    for k, (key, name, lo, hi, what) in enumerate(SCALES):
        ax.barh(k, np.log10(hi) - np.log10(lo), left=np.log10(lo), height=0.55, color=colors[key], alpha=0.85)
        ax.text(np.log10(hi) + 0.15, k, f"{name}: {what}", va="center", fontsize=8.5, color=ps.INK, zorder=5,
                bbox=dict(fc="white", ec="none", pad=1.5))
    marks = []
    if s["kind"] == "particles" and s.get("radius"):
        marks.append((2 * s["radius"] * 1e-10, "your particles (diameter)"))
    if s["kind"] == "particles":
        marks.append((1e-3, "your cell (1 mm)") if s.get("radius") else (1e-3, "the cell (1 mm)"))
    if s["kind"] == "solid" and s.get("size_mm"):
        marks.append((s["size_mm"] * 1e-3, "your sample"))
    for v, lab in marks:
        ax.axvline(np.log10(v), color=ps.RED, lw=1.6, ls="--")
        ax.text(np.log10(v), 2.55, lab, color=ps.RED, fontsize=8.5, ha="center", va="bottom")
    ticks = [(-10, "1 Å"), (-9, "1 nm"), (-8, "10 nm"), (-7, "100 nm"), (-6, "1 µm"), (-5, "10 µm"),
             (-4, "0.1 mm"), (-3, "1 mm"), (-2, "1 cm"), (-1, "10 cm"), (0, "1 m")]
    ax.set_xticks([t for t, _ in ticks], [l for _, l in ticks], fontsize=8)
    ax.set_xlim(-10.6, 2.4)
    ax.set_ylim(-0.6, 3.0)
    ax.set_yticks([])
    ax.set_xlabel("size (each step is 10 times larger)")
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    return _png(fig)


def _fig_odin(s):
    import matplotlib.pyplot as plt
    import plot_style as ps
    ps.use()
    fig, (a, b) = plt.subplots(1, 2, figsize=(8.2, 3.3), gridspec_kw=dict(width_ratios=[1, 1.35]))
    stretch = s["kind"] == "solid" and s.get("image") is not None
    if stretch:
        img, half = s["image"], s["half"]
    else:                                          # a uniform block, or the liquid cell, centered in the field
        half = max(7.05, 0.6 * (s.get("size_mm") or 10))
        g = np.linspace(-half, half, 161)
        X, Y = np.meshgrid(g, g)
        w = (s.get("size_mm") or 10) / 2
        t3 = float(np.interp(LAM_IMAGE, LAM_ODIN, s["t_lam"]))
        img = np.where((abs(X) <= w) & (abs(Y) <= w), t3, 1.0)
    # a library sample: the gray scale from its darkest pixels, as the sample builder (small contrasts seen); a uniform
    # block: from 0 (black: nothing goes through) to 1, so that its gray is its transmission
    low = float(np.percentile(img[img < 0.9999], 1)) if stretch and (img < 0.9999).any() else 0.02
    a.imshow(img, origin="lower", extent=(-half, half, -half, half), cmap="gray", vmin=max(0, low - 0.02), vmax=1)
    a.set(xlabel="x [mm]", ylabel="y [mm]")
    a.set_title(f"The camera at {LAM_IMAGE:g} Å (no noise" + (", contrast stretched)" if stretch else ")"),
                fontsize=9.5)
    b.plot(LAM_ODIN, s["t_lam"], color=ps.GREEN, lw=1.8)
    b.set(xlabel="wavelength λ [Å]", ylabel="transmission T", xlim=(LAM_ODIN[0], LAM_ODIN[-1]))
    top = float(np.max(s["t_lam"]))
    b.set_ylim(0, min(1.02, max(0.1, top * 1.25)))
    b.set_title("How much of the beam goes through, per wavelength", fontsize=9.5)
    b.grid(alpha=0.3)
    fig.tight_layout()
    return _png(fig)


def _fig_loki(s):
    import matplotlib.pyplot as plt
    import plot_style as ps
    import sample_library as sl
    ps.use()
    q = np.logspace(-3.6, 0.2, 400)
    _, i, truth = sl.loki_cross_section(s["spec"], q)
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.axvspan(*Q_LOKI, color=ps.ORANGE, alpha=0.12, lw=0)
    ax.text(np.sqrt(Q_LOKI[0] * Q_LOKI[1]), 0.04, "what LoKI measures", transform=ax.get_xaxis_transform(),
            ha="center", fontsize=8.5, color=ps.ORANGE)
    ax.loglog(q, i, color=ps.INK, lw=1.8, label="the particles + the solvent")
    ax.axhline(truth["background"], color=ps.GREY, ls=":", lw=1.2, label="the solvent alone (flat background)")
    ax.set(xlabel="Q [Å⁻¹]  (small Q: large distances)", ylabel="dΣ/dΩ [cm⁻¹ sr⁻¹]")
    ax.set_ylim(max(1e-4, truth["background"] / 5), max(i.max() * 3, truth["background"] * 10))
    ax.set_title("What LoKI would see: the scattering of the sample, per angle", fontsize=9.5)
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    return _png(fig)


# --------------------------------------------------------------------------- the verdict
def _verdict(s, question):
    """[{instrument, name, rank 'best'|'possible'|'no', text, open: sample name or ''}], best first."""
    import sample_library as sl
    out = {}
    lib = s.get("library") or ("", "")

    def put(k, rank, text):
        out[k] = dict(instrument=k, name=NAMES[k], rank=rank, text=text,
                      open=lib[1] if lib[0] == k else "", can_open=k in ("odin", "loki"))

    # ODIN
    if s["kind"] == "particles":
        t = float(_liquid_t(s["spec"], [LAM_IMAGE])[0])
        put("odin", "no", f"The particles are far smaller than a pixel of the camera (55 µm): ODIN sees the cell and "
            f"the liquid as a uniform gray (T = {t:.2f} at 3 Å), not the particles. Imaging answers questions about "
            f"where things are, at the scale of 0.05 mm and more.")
    else:
        t3 = float(np.interp(LAM_IMAGE, LAM_ODIN, s["t_lam"]))
        edge = s.get("sigma") is not None and np.max(np.abs(np.diff(s["sigma"]))) > 0.05 * np.max(s["sigma"])
        if s.get("sigma") is None:
            edge = np.max(np.abs(np.diff(s["t_lam"]))) > 0.01
        if t3 < 0.02:
            why = (f"Almost nothing goes through (T = {t3:.3f} at 3 Å): the image would be black. Use a thinner piece, "
                   f"or a material with fewer hydrogen or absorbing atoms.")
            rank = "possible"
        elif t3 > 0.97:
            why = (f"Almost everything goes through (T = {t3:.3f} at 3 Å): the sample would hardly darken the "
                   f"image; only a long exposure shows it.")
            rank = "possible"
        else:
            why = f"A good transmission (T = {t3:.2f} at 3 Å): the image has contrast."
            rank = None
        if question == "inside":
            put("odin", rank or "best", "ODIN takes an image of the neutrons that go through the sample, from 0.05 mm "
                "to 20 cm: it shows where things are inside, and hydrogen (water, plastic) or lithium stand out, "
                "which X-rays miss. " + why)
        elif question == "phases":
            put("odin", rank or "best", ("The transmission drops in steps at some wavelengths (Bragg edges): their "
                "place tells the crystal and its strain, pixel by pixel. " if edge else "No clear Bragg edge here: "
                "this material is not crystalline enough to map phases. ") + why)
            if not edge and rank is None:
                out["odin"]["rank"] = "possible"
        else:
            put("odin", "no", "ODIN answers where things are inside, at the scale of a pixel (0.05 mm) and more, "
                "not this question. " + why)
    # LoKI
    if s["kind"] == "particles":
        spec = s["spec"]
        _, i, truth = sl.loki_cross_section(spec, np.array(Q_LOKI))
        ratio = float(i[0] / truth["background"])
        t6 = float(_liquid_t(spec, [LAM_LOKI])[0])
        notes = []
        if s.get("radius"):
            R = s["radius"]
            if R > 1.3 / (Q_LOKI[0] * np.sqrt(3 / 5)):
                notes.append(f"particles of {R / 10:g} nm are too large: their size shows below the smallest Q of "
                             "LoKI (use ODIN's dark-field, or light scattering)")
            elif 4.493 / R > Q_LOKI[1]:
                notes.append(f"particles of {R / 10:g} nm are very small: their curve stays flat over most of LoKI's "
                             "range, only the size is measured, not the shape")
        if ratio < 2:
            notes.append(f"weak contrast: at the smallest Q the particles give only {ratio:.1f} times the solvent; "
                         "change the solvent (H₂O/D₂O mixture) to raise the difference of scattering length density")
        if t6 < 0.3:
            notes.append(f"the liquid lets only {t6 * 100:.0f} % through at 6 Å (hydrogen scatters): use a thinner "
                         "cell or D₂O")
        good = question == "nano" and not notes
        rank = "best" if good else "possible" if question == "nano" else "no"
        put("loki", rank, "LoKI measures how the sample scatters at small angles: sizes of 1 to 100 nm, averaged over "
            "the billions of particles in the beam. " + (("Here: " + "; ".join(notes) + ".") if notes else
            f"Here the particles stand out well above the solvent ({ratio:.0f} times at the smallest Q)."))
    else:
        tl = float(np.interp(LAM_LOKI, LAM_ODIN, s["t_lam"]))
        put("loki", "possible" if question == "nano" else "no",
            "LoKI sees structures of 1 to 100 nm (pores, precipitates) inside a solid, averaged over the beam, not "
            f"where they are. The twin has no small-angle model of a solid piece, and the piece lets {tl * 100:.0f} % "
            "of the neutrons through at 6 Å" + (": too thick for LoKI." if tl < 0.1 else "."))
    # the instruments without a model in the twin: one sentence each
    put("dream", "best" if question == "atoms" else "possible" if question == "phases" else "no",
        "DREAM measures the diffraction of a powder or a small crystal: the distances between atoms, the crystal "
        "structure and the magnetic order, for the whole sample at once (no image). Not in the twin yet.")
    put("bifrost", "best" if question == "motion" else "no",
        "BIFROST measures the energy that neutrons give to the sample or take from it: how atoms vibrate and how spins "
        "move (excitations of a few meV), mostly in crystals. Not in the twin yet.")
    for k in ("dream", "bifrost"):
        out[k]["can_open"] = False
    order = dict(best=0, possible=1, no=2)
    return sorted(out.values(), key=lambda v: (order[v["rank"]], list(NAMES).index(v["instrument"])))


def analyze(sample, question):
    if question not in {q["id"] for q in QUESTIONS}:
        raise ValueError("choose what you want to know")
    key = json.dumps([sample, question], sort_keys=True)
    with _LOCK:
        if key in _CACHE:
            return _CACHE[key]
    s = _normalize(sample)
    if s["kind"] == "particles":
        s["t_lam"] = _liquid_t(s["spec"], LAM_ODIN)
        s["size_mm"] = 10.0                         # the window of the cell
    figs = dict(scales=_fig_scales(s), odin=_fig_odin(s), loki=_fig_loki(s) if s["kind"] == "particles" else None)
    out = dict(title=s["title"], kind=s["kind"], figures=figs, verdict=_verdict(s, question))
    with _LOCK:
        if len(_CACHE) > 40:
            for k in [k for k in _CACHE if isinstance(k, str)][:20]:
                _CACHE.pop(k)
        _CACHE[key] = out
    return out


if __name__ == "__main__":                   # python instrument_finder.py: a quick check of the three kinds
    import time
    for smp, qq in [(dict(source="solid", material="α-iron (ferrite, steel)", thickness_mm=5, width_mm=10), "phases"),
                    (dict(source="particles", particle="silica", radius_nm=5, d2o=1.0, fraction_pct=1), "nano"),
                    (dict(source="library", instrument="loki", name="silica_spheres"), "nano"),
                    (dict(source="library", instrument="odin", name="iron_plate"), "inside")]:
        t0 = time.time()
        r = analyze(smp, qq)
        print(r["title"], f"{time.time() - t0:.1f} s", [(v["name"], v["rank"]) for v in r["verdict"]])
        for v in r["verdict"]:
            print("   ", v["name"], v["rank"], v["text"][:160])
