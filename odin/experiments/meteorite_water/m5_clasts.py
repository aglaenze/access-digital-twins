"""Module 5 of the meteorite: explore the tomogram, Σ of a bright spot and of the matrix around it, the minerals of
the meteorite, the argument for hydrogen. Texts from gen_page.py (parts 4, 5, Q4-Q7, X3) and gen_notebooks.py (6, 7)."""

PY_SPOT = r"""
import numpy as np
import odin_reduction as red, odin_radiography as tomo
FOLDER = "@FOLDER@"                 # the folder of your proposal
rows = [r for r in red.measurements(FOLDER) if r.get("detector") == "camera" and r["pixels"] == 512]
path = lambda r: FOLDER + "/" + r["file"]
single = [r for r in rows if not r["title"].startswith("tomography")]
OPEN = path([r for r in single if r["kind"] == "open beam"][-1])
DARK = path([r for r in single if r["kind"] == "dark"][-1])
TOMO = []
for r in rows:
    if r["title"].startswith("tomography") and r["kind"] == "sample":
        TOMO = [] if r["stage_rot_deg"] == 0 else TOMO
        TOMO.append(path(r))
rec = tomo.Reconstruction(TOMO, OPEN, DARK)          # ramp + Hamming, slices on demand
x, y, z = @x1@, @y1@, @z1@                           # mm: the cross (here: the middle of the largest H-rich region)
spot = rec.value(x, y, z, 0.06)                      # mean Σ in a ball of 0.06 mm radius
ring = [rec.value(x + d * np.cos(a), y, float(np.clip(z + d * np.sin(a), -0.85, 0.85)), 0.04)
        for d in (0.4, 0.6) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
matrix = float(np.median(ring))                      # the matrix around: 0.4-0.6 mm away, the median
print(f"spot {spot:.2f} cm⁻¹, matrix {matrix:.2f} cm⁻¹, ratio {spot / matrix:.1f}")
"""


# code level 3: "Write your own analysis"
OWN_SPOT_GIVEN = r"""
import numpy as np
rec = M.kit.reconstruction(M)                        # rec.value(x, y, z, r): mean Σ (cm⁻¹) in a ball of radius r (mm)
s = M.kit.spot(M) or {}                              # the cross you placed with *Measure Σ*
x, y, z = s.get("x"), s.get("y"), s.get("z")
if x is None:
    print("Place your measuring point on a clast in module 3 first (the cross on a bright spot, then *Measure Σ*), then run again.")
else:
    print("your spot (mm):", x, y, z)
ratio = None
"""
OWN_SPOT_SOLUTION = r"""
if x is None:
    print("Place your measuring point on a clast in module 3 first (the cross on a bright spot, then *Measure Σ*), then run again.")
else:
    spot = rec.value(x, y, z, 0.06)
    ring = [rec.value(x + d * np.cos(a), y, float(np.clip(z + d * np.sin(a), -0.85, 0.85)), 0.04)
            for d in (0.4, 0.6) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
    matrix = float(np.median(ring))                  # the matrix 0.4 to 0.6 mm around: the median ignores other grains
    ratio = spot / matrix
    print(f"spot {spot:.2f} cm⁻¹, matrix {matrix:.2f} cm⁻¹, ratio {ratio:.2f}")
"""


def make(P):
    P.md(r"""
## Look for the bright spots

Bright means a large $\Sigma$: a region that removes many neutrons. Move the three sliders to put the cross (+) on a
bright spot (the height $y$ moves the horizontal slice, the depth $z$ the vertical one, $x$ the cross along both), then
click **Measure Σ**. It gives the mean $\Sigma$ in a small ball (0.06 mm radius) around the cross, and $\Sigma$ of the
matrix around it (0.4 to 0.6 mm away, the median: the clasts nearby do not count). Their **ratio** compares the spot
with the matrix, almost independently of the spectrum of the beam (module 2). The sliders start at the height of the
largest clasts of this piece; there are others.
""")
    P.code("XYZ = M.kit.explorer(M, measure=True)")
    P.python("Σ at a point and in the matrix around it", PY_SPOT)
    P.own(r"""
Measure your spot yourself in the tomogram: the mean $\Sigma$ in a ball of 0.06 mm radius around the cross you
placed, and the $\Sigma$ of the matrix around it (balls 0.4 to 0.6 mm away, in the same slice; take the median, which
ignores the other grains). Put the ratio spot / matrix in `ratio`. Then run the test.
""", OWN_SPOT_GIVEN, "M.check('ratio', ratio, M.truth['ratio_true'], accept=(2.5, 1.05 * M.truth['ratio_true']))",
          OWN_SPOT_SOLUTION, name="spot", timeout=120)
    P.md(r"""
**Reading the slices.** The matrix is a uniform orange-brown ($\Sigma$ of module 2). Darker grains have a smaller
$\Sigma$: plagioclase (a feldspar), the pores and the crack (empty). A few small grains are a little brighter: the
iron-titanium oxides. And some regions of 0.1 to 0.4 mm are much brighter, in groups: these are the ones the Mars team
is after.

""")
    P.code(r"""
t = M.truth
q.number("**Σ of the matrix** in the slices (cm⁻¹, in ODIN's beam), two decimals:", value=t["sigma_matrix"],
         accept=(0.85 * t["sigma_matrix"], 1.15 * t["sigma_matrix"]), unit="cm⁻¹",
         hints=["*Measure Σ* prints it around the cross; or read the color of the slices far from the bright spots."],
         explanation=f"About {t['sigma_matrix']:.2f} cm⁻¹, as from the radiograph (module 2); Naver et al. measured "
                     f"{t['icon_matrix']:.2f} cm⁻¹ at ICON, whose neutrons are faster.", title="Q1. The matrix")
q.choice("Where is the hydrogen?",
         ["In small bright regions (0.1–0.4 mm) grouped in clusters, not spread evenly.",
          "Evenly in the whole piece.", "Only at the surface.", "In the large dark regions."],
         answer=0, why={1: "The matrix is uniform, but look at the bright spots.",
                        2: "The bright spots are inside, at all depths.",
                        3: "Dark means a small Σ: little attenuation (feldspar, pores)."},
         explanation="Naver et al. found the H-rich phases in localized macroscopic clusters, 0.4 % of the volume: a "
                     "reservoir of water held in a few clasts.", hints=["Move the height slider through the piece."],
         title="Q2. Where?")
""")
    P.md(r"""
## What can be that bright?

Naver *et al.* computed $\Sigma$ of the minerals of NWA 7034 from their composition (their Table S1, for neutrons of 25 meV,
that is 1.8 Å) and give the matrix measured at ICON (0.45 cm⁻¹, at the same 25 meV):

| Material (Naver *et al.*, Table S1) | Σ at 25 meV (cm⁻¹) | ratio to the matrix |
|---|---|---|
| plagioclase (albite, anorthite) | 0.27 – 0.28 | 0.6 |
| pyroxenes (enstatite, diopside, Ca-Fe-Al clinopyroxene) | 0.34 – 0.38 | 0.8 |
| chlorapatite | 0.34 | 0.8 |
| ilmenite | 0.70 | 1.6 |
| magnetite, maghemite | 0.80 – 0.82 | 1.8 |
| *for comparison:* the H-rich regions of the clasts (measured at ICON by Naver *et al.*) | 1.7 – 2.0 | 3.8 – 4.4 |
| *for comparison:* liquid water (H₂O, NCrystal) | 3.6 | 8 |

No mineral of the rock without hydrogen attenuates more than **1.8 times** the matrix. The ratios hardly depend on the
spectrum: compare yours with the last column.

**Why a small spot looks fainter than it is.** The tomography blurs a spot of 0.1 to 0.3 mm with its surroundings (the
blur of the setup, about 0.05 mm, and the pixels, 0.0275 mm): the value in the middle of a small spot is lower than its
true value, and the smaller the spot, the lower.
""")
    P.code(r"""
t = M.truth
lo, hi = 2.5, 1.05 * t["ratio_true"]
q.number("**The ratio** Σ(spot) / Σ(matrix) of the brightest spot you found (one decimal):",
         value=t["ratio_true"], accept=(lo, hi),
         hints=["Put the cross on the brightest pixels of the largest clast (the sliders start at its height), then "
                "*Measure Σ*.", "Then divide the Σ of the spot by the Σ of the matrix (Q1)."],
         explanation=f"Between about {lo:.1f} and {t['ratio_true']:.1f}: the true ratio of the largest H-rich region is "
                     f"{t['sigma_h1']:.2f} / {t['sigma_matrix']:.2f} = {t['ratio_true']:.1f} in ODIN's beam "
                     f"({t['icon_h1']:.1f} / {t['icon_matrix']:.2f} = {t['ratio_icon']:.1f} at ICON), but the region is "
                     "only about 0.12 mm thin in one direction and the blur mixes it with its surroundings.",
         title="Q3. The ratio")
q.choice("Which material can attenuate **3 to 4 times** more than the matrix?",
         ["Only a hydrogen-bearing one: no mineral of the table, without hydrogen, reaches twice the matrix.",
          "Magnetite: it is the densest.", "Feldspar.", "Any mineral, if the grain is large enough."],
         answer=0, why={1: "Magnetite is at 1.8 times the matrix, not 3 or 4.",
                        2: "Feldspar attenuates less than the matrix (0.6 times).",
                        3: "Σ does not depend on the size of the grain: it is a property of the material."},
         explanation="The argument of Naver et al.: the measured attenuation of the H-rich regions exceeds what their "
                     "minerals give without hydrogen; only hydrogen, which scatters neutrons more than any other "
                     "element, can explain the difference.", hints=["Compare your ratio with the last column."],
         title="Q4. Which element?")
""")
    P.further("For those who know X-ray imaging.", r"""
q.choice("A laboratory micro-CT magnifies the sample by bringing it close to a small focal spot (a cone beam). Why does "
         "ODIN put the camera **5 cm** behind the sample instead, without magnification?",
         ["The neutron source seen by the sample is the pinhole, 1 to 4 cm wide: a magnifying geometry would multiply its "
          "blur. ODIN keeps the camera close and the beam almost parallel; the resolution is set by L/D and the detector.",
          "Neutrons have no charge, so they cannot be magnified.",
          "There is no room behind the sample on ODIN.",
          "The camera pixels are small enough: magnification would not help."],
         answer=0, why={1: "X-ray micro-CT does not use lenses either: its magnification is geometric (cone beam).",
                        2: "Room is not the reason: the blur is (blur = l · D / L).",
                        3: "With the camera 1 m away the 1 cm pinhole would blur by about 1 mm."},
         explanation="Geometric blur = l · D / L. With a focal spot of a few µm, X-rays can afford a large l (and "
                     "magnify); with a pinhole of 1 cm at 10.5 m, every cm of l adds about 10 µm of blur: the camera "
                     "stays close, and the parallel-beam reconstruction (180°) applies.", title="X1. No magnification")
""")
