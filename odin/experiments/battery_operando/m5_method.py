"""Module 5 of the battery (MSc): "A method Fyr can trust". The two biases of the conversion (kit.method_bench): the
beam hardened by the cell (A) and the chord of the disk across the band averaged along the layers (B); the student
computes x with the open-beam conversion, the noise of a mean, the chord, and the error of x. Going further: thermal or
cold neutrons for batteries."""


def make(P):
    P.md(r"""
## 1. The hardened beam

ODIN's natural mode gives a white beam: every wavelength from about 1 to 9 Å at once, and the camera adds them all.
Lithium absorbs slow neutrons more than fast ones: its absorption cross-section grows in proportion to the wavelength.
""")
    P.code(r"""
M.kit.symbols([
    ("λ", "λ = h / (m v)", "the wavelength of a neutron (v its speed): slow neutrons have long wavelengths", "Å",
     "a neutron at 2 000 m/s has λ = 1.98 Å"),
    ("Δμ₁", "Δμ for x = 1", "the change of attenuation of the electrode filled with lithium (LiC₆), for a given beam", "cm⁻¹",
     "with the open beam of ODIN: Δμ₁ = 1.43 cm⁻¹"),
    ("x_open", "x_open = Δμ̄ / Δμ₁(open beam)", "x as if the beam crossing the electrode were the open beam (Δμ proportional "
     "to x)", "no unit", "Δμ̄ = 0.50 cm⁻¹: x_open = 0.50 / 1.43 = 0.35"),
])
""")
    P.code("M.kit.method_bench(M)")
    P.code(r"""
q.choice("In A, the beam behind 16 mm of cell has a shorter mean wavelength than the open beam. Why?",
         ["The cell removes the slow neutrons more than the fast ones (absorption grows with λ): the beam that reaches the "
          "electrode is 'harder'.",
          "The cell speeds the neutrons up.",
          "The camera counts fast neutrons better.",
          "The diffuser removes the slow neutrons."],
         answer=0,
         why={1: "A sample does not speed the neutrons up: it removes some of them.", 2: "The same camera counts both curves.",
              3: "The diffuser is the same for both curves."},
         explanation="Absorption ∝ 1/v ∝ λ: the slow neutrons go first. The beam that crosses the electrode carries fewer of "
                     "the neutrons lithium absorbs most, so Δμ per unit of x is smaller than the open beam says: this is "
                     "beam hardening, the classic bias of a white beam.",
         hints=["Move the slider of A from 0 to 32 mm: which side of the spectrum goes first?"], title="Q1. Beam hardening")
_k = M.kit
_tl = _k.lith_time(M)
_d = _k.mine(M, "dmu", _tl)
_lin = _k.calib()["dmu_x"]["lin"]
q.numbers(f"Your mean Δμ̄ at {_tl:g} h is {_d:.3f} cm⁻¹. With the open-beam spectrum, Δμ₁ = {_lin:.3f} cm⁻¹. Compute "
          "x_open, and its difference with what the cycler passed, x_c = t / 35 h.",
          [dict(label="x_open", value=_d / _lin, tol=0.01, sig=2, hint="x_open = Δμ̄ / Δμ₁(open beam)."),
           dict(label="x_open − x_c", value=_d / _lin - _tl / 35, f=lambda xs: xs[0] - _tl / 35, tol=0.02, sig=2,
                hint="x_c = t / 35 h, with t the time of your image.")],
          explanation=f"x_open = {_d:.3f} / {_lin:.3f} = {_d / _lin:.2f}; x_c = {_tl:g} / 35 = {_tl / 35:.2f}: the open beam "
                      f"misses {abs(_d / _lin - _tl / 35):.2f}. The spectrum behind the cell (the curve of module 4) gives "
                      f"{_k.mine(M, 'x', _tl):.2f}. In A, keep the conversion you trust.",
          title="Q2. Which conversion")
""")
    P.md(r"""
## 2. The band along the layers

The profiles average each row of pixels over a band of the image along the layers, from −a to +a around the center
of the disk. A wider band averages more pixels: less noise. But the beam crosses a disk: away from its center, the
path through the electrode is shorter than 16 mm, and the pages divide by L = 1.6 cm everywhere.
""")
    P.code(r"""
_c = M.kit.calib()["camera"]["512_10"]
M.kit.symbols([
    ("a", "—", "the half-width of the band along the layers", "mm", "a = 2.75 mm: the band of the pages"),
    ("σ₁", "measured on two images of the same state", "the noise of Δμ in one pixel, for images of 120 s",
     "cm⁻¹", f"σ₁ = {_c['sig_pix_120']:.3f} cm⁻¹ (512 pixels, pinhole 10 mm)"),
    ("N", "N = (2a / pixel) × (0.34 mm / pixel)", "the number of pixels averaged in Δμ̄: columns of the band times rows of "
     "the electrode", "no unit", "pixel 0.0275 mm, a = 1 mm: N = 72.6 × 12.3 = 895"),
    ("σ", "σ = σ₁ / √N", "the noise of the mean of N pixels", "cm⁻¹", "σ₁ = 0.1, N = 400: σ = 0.005 cm⁻¹"),
    ("R", "—", "the radius of the disks of the electrode", "mm", "R = 8 mm"),
    ("L(a)", "L(a) = 2 √(R² − a²)", "the length of disk the beam crosses at the distance a from the center", "mm",
     "a = 4 mm: L = 2 √(64 − 16) = 13.9 mm"),
])
""")
    P.code(r"""
import math
_c = M.kit.calib()["camera"]["512_10"]
_p = _c["pix_mm"]
_N = (2 * 2.75 / _p) * (0.34 / _p)
q.numbers(f"The band of the pages, a = 2.75 mm, on the 512-pixel camera (pixel {_p:.4f} mm): how many pixels are "
          "averaged, and what is the noise of Δμ̄ for images of 120 s?",
          [dict(label="N", value=_N, tol=0.03 * _N, sig=3, hint="N = (2a / pixel) × (0.34 mm / pixel)."),
           dict(label="σ", value=_c["sig_pix_120"] / math.sqrt(_N), f=lambda xs: _c["sig_pix_120"] / math.sqrt(xs[0]),
                tol=0.0002, unit="cm⁻¹", sig=2, hint="σ = σ₁ / √N, σ₁ in the box above.")],
          explanation=f"N = {2 * 2.75 / _p:.0f} × {0.34 / _p:.1f} = {_N:.0f}; σ = {_c['sig_pix_120']:.4f} / √{_N:.0f} = "
                      f"{_c['sig_pix_120'] / math.sqrt(_N):.4f} cm⁻¹: tiny against Δμ̄ ≈ 0.9 cm⁻¹.",
          title="Q3. The noise")
q.numbers("At the edge of that band, a = 2.75 mm, how long is the path through the disk (R = 8 mm), and by how many "
          "percent is it shorter than the 16 mm assumed?",
          [dict(label="L(a)", value=2 * math.sqrt(64 - 2.75 ** 2), tol=0.05, unit="mm", sig=3, hint="L(a) = 2 √(R² − a²)."),
           dict(label="shortfall", value=100 * (1 - math.sqrt(64 - 2.75 ** 2) / 8), f=lambda xs: 100 * (16 - xs[0]) / 16,
                tol=0.2, unit="%", sig=2, hint="(16 mm − L(a)) / 16 mm × 100.")],
          explanation=f"L = 2 √(64 − 7.56) = {2 * math.sqrt(64 - 2.75 ** 2):.2f} mm, {100 * (1 - math.sqrt(64 - 2.75 ** 2) / 8):.1f} % "
                      "short; averaged over the band the path is about 2 % short, so Δμ̄ / 1.6 cm, and x, come out about 2 % low.",
          title="Q4. The chord")
""")
    P.code(r"""
import math
import numpy as np
_x = M.kit.mine(M, "x", M.kit.lith_time(M))
_cal = M.kit.calib()
_c = _cal["camera"]["512_10"]
_N = (2 * 2.75 / _c["pix_mm"]) * (0.34 / _c["pix_mm"])
_u = (np.arange(400) + 0.5) * 2.75 / 400
_bias = _x * (1 - np.mean(2 * np.sqrt(64 - _u ** 2)) / 16)                     # x too low by the mean chord
_sl = (np.interp(_x + 0.05, _cal["dmu_x"]["x"], _cal["dmu_x"]["hard"]) - np.interp(_x - 0.05, _cal["dmu_x"]["x"], _cal["dmu_x"]["hard"])) / 0.1
_sx = _c["sig_pix_120"] / math.sqrt(_N) / _sl                                  # the noise of Q3, on x
q.number(f"For the band of the pages, the noise of x is σ = {_sx:.4f} and the bias of the chord b = {_bias:.4f} (both on "
         "x). Independent errors add in quadrature: what is the error of x?",
         value=math.hypot(_sx, _bias), tol=0.0005, sig=2,
         mistakes=[(_sx + _bias, "errors add in quadrature: √(σ² + b²), not σ + b")],
         hints=["Error = √(σ² + b²)."],
         explanation=f"√({_sx:.4f}² + {_bias:.4f}²) = {math.hypot(_sx, _bias):.4f}: the bias dominates. B shows the "
                     "cure: a narrower band, or each column divided by its own chord L(a); then a wide band only gains.",
         title="Q5. The error of x")
""")
    P.further(r"""
The group of DTU Energy that built this cell also images batteries with **thermal** neutrons, at NEUTRA (PSI), whose
beam is centered near 1.2 Å, against about 3.3 Å for the mean of ODIN's open beam.
""", r"""
_s = M.kit.calib()["spectrum"]
import numpy as np
_a, _b = float(np.interp(1.2, _s["lam"], _s["dS"])), float(np.interp(3.3, _s["lam"], _s["dS"]))
q.choice(f"The twin gives Δμ per unit of x of {_a:.2f} cm⁻¹ at 1.2 Å and {_b:.2f} cm⁻¹ at 3.3 Å. What does a thermal "
         "beam change for this cell?",
         [f"The lithium contrast is {_b / _a:.1f} times weaker (absorption ∝ λ), but the beam crosses thick, hydrogen-rich "
          "cells more easily: a trade-off between contrast and transmission.",
          "The contrast is stronger: fast neutrons are absorbed more.",
          "Nothing: the contrast of lithium does not depend on the wavelength.",
          "Thermal neutrons cannot cross aluminum."],
         answer=0,
         why={1: "Compare the two numbers: which is larger?", 2: "The two numbers differ by a factor of about 3.",
              3: "Aluminum is almost transparent to neutrons of every wavelength."},
         explanation=f"{_b:.2f} / {_a:.2f} = {_b / _a:.1f} ≈ 3.3 / 1.2: the absorption of lithium follows λ. Thick commercial "
                     "cells, with much hydrogen in their electrolyte, favor thermal beams; thin cells and small changes "
                     "of lithium favor cold ones.",
         hints=["Divide the two numbers, and compare with 3.3 / 1.2."], title="Thermal or cold")
""")
