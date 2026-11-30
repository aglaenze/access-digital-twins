"""Module 7 of the meteorite: where to drill, and the report to the Mars team. Texts from gen_page.py (Q5, Q10,
limits of the twin)."""


def make(P):
    P.md(r"""
## Where should the Mars team drill?

The team wants to cut out a grain of the richest clast, without wasting the rest of the meteorite. They need its
position on the piece, in millimeters: $x$ across (0 on the rotation axis, positive to the right as seen by the
camera at 0°), $y$ the height (0 at the middle of the field), $z$ the depth along the beam at 0°.

Find the brightest region with the cross, check it with *Measure Σ*, and read its coordinates on the sliders.
""")
    P.code("XYZ = M.kit.explorer(M, measure=True)")
    P.code(r"""
t = M.truth
q.number("At which **height y** (mm) is the richest clast? (one decimal)", value=t["y1"], tol=0.3, unit="mm",
         hints=["The sliders start at its height; move x and z to find its brightest point."],
         explanation=f"Its H-rich region is centered at y = {t['y1']:.2f} mm (and x = {t['x1']:.2f}, z = {t['z1']:.2f} mm) "
                     "in the twin's model of the piece.", title="Q1. The height")
q.number("And at which **x** (mm)? (one decimal)", value=t["x1"], tol=0.3, unit="mm",
         hints=["On the horizontal slice, the cross moves along x with the third slider."],
         explanation=f"x = {t['x1']:.2f} mm in the twin's model of the piece.", title="Q2. Across")
q.choice("**Your report to the Mars team.**",
         ["The water is concentrated in small clasts (0.1–0.4 mm) grouped in clusters; their attenuation can only be "
          f"explained by hydrogen, up to about {100 * t['water_mass_formula']:.0f} % water by mass; the tomography gives "
          "their positions for sampling.",
          "The water is spread evenly in the meteorite.",
          "There is no water: the bright spots are magnetite.",
          "Neutrons cannot answer: X-rays are needed."],
         answer=0, why={1: "The bright spots are local.", 2: "Magnetite reaches 1.8 times the matrix, not 4.",
                        3: "Neutrons are the right probe for hydrogen; X-rays see the Fe-Ti oxides."},
         explanation="Your conclusion is that of Naver et al. (2026): a new macroscopic crustal water reservoir on early "
                     "Mars, found without cutting the meteorite.", hints=["Modules 5 and 6 together."],
         title="Q3. The report")
""")
    P.md(r"""
**Limits of the twin.** The piece is a model: its size, the amounts, sizes and attenuations of its H-rich clasts (each
of the three largest with its own measured $\Sigma$) are those published by Naver *et al.*; their tomograms are not
public yet, so where the clusters and clasts are is drawn at random (fixed), as are the lumpy shapes of the grains. The
hydrogen is represented by an equivalent amount of water (NCrystal). The minerals are mixed at the scale of each region
(no crystal, no Bragg edge). The camera is modeled by its mean signal, its noise and its blur.
""")
