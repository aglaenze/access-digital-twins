"""Module 5 of the magnetic field (MSc): "How far can the method go?". The method bench (kit.method_bench,
odin_magnet_method.js): the student's map of ∫B dl with his choices (view, fit range, pixels added, P0) against the
true field of the twin. Questions: the false angle without P0, noise against resolution (from the student's own table),
the largest field read, the side view, why a tomography and its beam time."""


def make(P):
    P.md(r"""
## 1. Push the method

Module 4 made one choice for every step: $P_0$ divided, 4 × 4 pixels added, the line fitted from 2 to 5 Å, the
front view. A method scientist changes each choice and watches what it costs. The twin helps in a way no instrument
can: it **knows the true field** (Biot-Savart for the coil, the authors' reconstruction for the fragment), and the
bench compares your map with it.
""")
    P.code(r"""
M.kit.defs([
    ("rms difference", "√(mean over the pixels of (J_yours − J_true)²)",
     "how far your map of ∫B dl is from the true one, on average over the camera", "µT·m", "0.03 µT·m"),
    ("λ_max", "", "the longest wavelength of the line through zero (the right slider of A)", "Å", "5.0 Å"),
    ("φ₀", "cos φ₀ = (3 P₀ − 1) / 2", "the angle read without any field, if the images are not divided by P₀", "rad",
     "P₀ = 0.913"),
])
""")
    P.code("M.kit.maja(\"Change one choice at a time, compute, and compare. Your table (E) keeps every map you made.\")")
    P.code("M.kit.method_bench(M)")
    P.code(r"""
import math
_t = M.truth
q.numbers("Compute a map with **P0 not divided** (front view): it shows a field everywhere, even where there is none. "
          "Without a field, every element of the diagonal is P₀ instead of 1. Compute the trace, then the false angle φ₀, "
          "with P₀ = 0.913.",
          [dict(label="trace", value=3 * _t["P0"], tol=0.005, sig=3, hint="three diagonal elements of P₀ each"),
           dict(label="cos φ₀", value=(3 * _t["P0"] - 1) / 2, f=lambda xs: (xs[0] - 1) / 2, tol=0.003, sig=3,
                hint="cos φ = (trace − 1) / 2"),
           dict(label="φ₀", value=_t["phi_P0"], f=lambda xs: math.acos(max(-1, min(1, xs[1]))), tol=0.01, unit="rad", sig=3,
                hint="φ₀ = arccos(cos φ₀)")],
          hints=["The trace of a matrix whose diagonal is P₀, P₀, P₀."],
          explanation=f"trace = 3 P₀ = {3 * _t['P0']:.3f}; cos φ₀ = (3 P₀ − 1) / 2 = {(3 * _t['P0'] - 1) / 2:.3f}; φ₀ = "
                      f"{_t['phi_P0']:.2f} rad, the same at every wavelength. The line through zero turns it into a false "
                      "∫B dl over the whole camera: that is why every image is divided by P₀ first.",
          title="Q1. Without P₀")
def _err(rb):
    r = M.kit.method_log(M, rot=0, rebin=rb, divide=True)
    if not r:
        raise ValueError(f"Compute a map with {rb} × {rb} pixels added, P0 divided, front view: your table E gets its row.")
    return r[-1]["err"]
q.numbers("Noise against resolution. Compute the map (P0 divided, front view) with **1 × 1** pixels, then **4 × 4**, then "
          "**8 × 8**. From your table E, write the rms difference of each, then the ratio of the 1 × 1 to the 4 × 4.",
          [dict(label="1 × 1", value=0.08, f=lambda xs: _err(1), tol=0.002, unit="µT·m", sig=2,
                hint="the rms difference of your 1 × 1 row in E"),
           dict(label="4 × 4", value=0.03, f=lambda xs: _err(4), tol=0.002, unit="µT·m", sig=2,
                hint="the rms difference of your 4 × 4 row in E"),
           dict(label="8 × 8", value=0.04, f=lambda xs: _err(8), tol=0.002, unit="µT·m", sig=2,
                hint="the rms difference of your 8 × 8 row in E"),
           dict(label="ratio 1 × 1 / 4 × 4", value=2.8, f=lambda xs: xs[0] / xs[1], tol=0.15, sig=2,
                hint="your first value divided by your second")],
          hints=["Each row of E is one map you computed; add the rows that are missing."],
          explanation=lambda: (f"{_err(1):.3f} / {_err(4):.3f} = {_err(1) / _err(4):.1f}. Adding 4 × 4 pixels counts 16 times "
                               "more neutrons per pixel: the noise of a counted quantity falls as 1/√N, 4 times. But a "
                               "pixel of 0.44 mm also averages the field over its width, where the field changes: detail "
                               "is lost. "
                               + ("Your ratio is above 1 and below 4: noise still dominated at 1 × 1, and blur already "
                                  "counts at 4 × 4. " if _err(1) > _err(4) else
                                  "Your ratio is below 1: this field changes so quickly that the blur of 4 × 4 costs "
                                  "more than the noise it saves. ")
                               + f"At 8 × 8 ({_err(8):.3f}) the blur wins. The best pixel is where noise and blur are "
                               "equal: it depends on the sample."),
          title="Q2. Noise against resolution")
""")
    P.md(r"""
## 2. The largest field

The trace gives $\cos\varphi$, and $\arccos$ returns an angle between 0 and $\pi$ only. A spin turned by $\pi + 0.5$
reads as $\pi - 0.5$: past $\pi$ the angle **folds back**, and the line through zero breaks. Watch it in **D** with a
large field (the side view, if you measured it) and a fit range up to 5.9 Å.
""")
    P.code(r"""
import math
_t = M.truth
q.numbers("Up to which ∫B dl can a fit up to λ_max read the field, before φ = c λ_max ∫B dl passes π? Compute it for "
          "λ_max = 5.0 Å and for the longest wavelength of ODIN's images, 5.86 Å (c = 46 320 rad per (Å · T · m)).",
          [dict(label="λ_max = 5.0 Å", value=_t["J_limit"], tol=0.1, unit="µT·m", sig=3,
                hint="∫B dl = π / (c λ_max), in T·m; × 10⁶ for µT·m"),
           dict(label="λ_max = 5.86 Å", value=_t["J_limit6"], tol=0.1, unit="µT·m", sig=3,
                hint="the same with λ_max = 5.86 Å")],
          hints=["φ = c λ ∫B dl must stay below π at the longest wavelength of the fit."],
          explanation=f"∫B dl < π / (c λ_max) = 3.1416 / (46 320 × 5.0) = {_t['J_limit']:.1f} µT·m, and "
                      f"{_t['J_limit6']:.1f} µT·m up to 5.86 Å. Short wavelengths read larger fields, but turn less: "
                      "a weak field needs the long ones.",
          title="Q3. The largest field")
q.numbers("Show the true field of the twin for the **side view** (90°: measure it in module 3, or let Maja take it above). "
          "Write the largest true ∫B dl (under the map of B), then compute the longest λ_max a fit can use there.",
          [dict(label="largest ∫B dl at 90°", value=_t["J_max90"], tol=0.1 * _t["J_max90"], unit="µT·m", sig=3,
                hint="written under the true map of B, once the true field is shown, view 90°"),
           dict(label="λ_max", value=_t["lam_wrap90"], f=lambda xs: math.pi / (_t["c"] * xs[0] * 1e-6), tol=0.1, unit="Å",
                sig=3, hint="λ_max = π / (c ∫B dl), ∫B dl in T·m")],
          hints=["The same condition as Q3, solved for λ_max."],
          explanation=f"λ_max = π / (c ∫B dl) = 3.1416 / (46 320 × {_t['J_max90']:.1f} × 10⁻⁶) = {_t['lam_wrap90']:.2f} Å. "
                      + M.kit.pick(M, "Beyond the 5.9 Å of ODIN's images: along its axis the coil turns the spins more "
                                      "(the beam crosses its whole length), but never past π. The method holds.",
                                   "Far below 5.9 Å: across its 10 mm width the fragment turns the spins past π for most "
                                   "wavelengths. A fit up to 5.9 Å folds back and finds a field too small; only the "
                                   "shortest wavelengths, or an unwrapping of the angle along λ, read it."),
          title="Q4. The side view")
""")
    P.md(r"""
## 3. One view, many views

A map of $\int B\,\mathrm{d}l$ adds the field along each line of sight: a strong field in a thin layer and a weak one
through the whole thickness give the same pixel. Compare your front and side views in B.
""")
    P.code(r"""
_t = M.truth
q.choice("Why did Sales et al. (the coil) and Qvistgaard et al. (the fragment) measure their sample at many angles?",
         ["One view gives the field added up along the beam; where it sits along the beam, and its 3D direction, need "
          "views from many angles, combined in a tomography.",
          "To average the noise: more images, less noise.",
          "Because the polarizer works only at some angles.",
          "To find the angle where the field is largest, and report it."],
         answer=0,
         why={1: "More images do lower the noise, but the same view repeated would do that: why turn the sample?",
              2: "The polarizer and analyzer do not move: the sample turns.",
              3: "The field is the same whatever the angle: only how it adds up along the beam changes."},
         explanation="∫B dl is a sum along the line of sight, as the attenuation of an ordinary radiograph. A tomography "
                     "puts back the third dimension from many projections; for a field, a vector, it needs the full "
                     "matrix at every angle.",
         hints=["Compare the maps of your two views: is the field at a given (x, y) the same thing in both?"],
         title="Q5. Why a tomography")
q.numbers("At RADEN the fragment was measured at 33 angles, the full matrix (18 images) at each, 150 s per image. Count "
          "the images, then the beam time in hours.",
          [dict(label="images", value=33 * 18, tol=0.5, sig=3, hint="33 angles × 18 images"),
           dict(label="hours", value=_t["tomo_h"], f=lambda xs: xs[0] * 150 / 3600, tol=0.1, unit="h", sig=3,
                hint="images × 150 s, divided by 3600 s per hour")],
          hints=["18 images per angle, as in module 3."],
          explanation=f"33 × 18 = 594 images; 594 × 150 s = 89 100 s = {_t['tomo_h']:.2f} h: a day of beam for one fragment. "
                      "That is the price of the third dimension: a team asks it only for a sample worth it.",
          title="Q6. The beam of a tomography")
""")
