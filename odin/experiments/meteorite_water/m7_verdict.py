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
q.number("And at which **depth z** (mm)? (one decimal; z = −1 mm is the face the beam enters at 0°, +1 mm the "
         "back face)", value=t["z1"], tol=0.15, unit="mm",
         hints=["On the horizontal slice, z is the vertical axis; the vertical slice is at the depth of its slider."],
         explanation=f"z = {t['z1']:.2f} mm: the clast is {1 - abs(t['z1']):.2f} mm under the "
                     f"{'back' if t['z1'] > 0 else 'front'} face.", title="Q3. In depth")
d_face = 1 - abs(t["z1"])
q.number("**Master level: the drilling plan.** The team drills from the face nearest to the clast. How deep (mm) must "
         "the drill go to reach the **center** of the clast? (two decimals)", value=d_face, tol=0.1, unit="mm",
         mistakes=[(1 + abs(t["z1"]), "that is from the far face: drill from the nearest one")],
         hints=["The piece is 2 mm thick: its faces are at z = −1 and z = +1 mm.", "Depth = 1 − |z|."],
         explanation=f"1 − |{t['z1']:.2f}| = {d_face:.2f} mm, from the {'back' if t['z1'] > 0 else 'front'} face. The "
                     "tomogram places the clast to about ±0.05 mm (the blur of the setup, two pixels): the drill can "
                     "aim at a region of 0.3 mm.", title="Q4. How deep")
q.choice("**Master level.** Your position comes from slices of 27.5 µm voxels, with a blur of 0.05 mm. How precisely "
         "is the center of a clast of 0.3 mm known?",
         ["Better than the blur: the center of a blurred spot is found from all its voxels, to a fraction of the blur "
          "(a few tens of µm), as long as the spot stands well above the noise.",
          "Only to the size of the clast, 0.3 mm.",
          "Only to the blur of the standard setup, 0.17 mm.",
          "Exactly: a tomogram has no error."],
         answer=0, why={1: "The size of the clast limits what is drilled, not how well its center is known.",
                        2: "The tomography was taken with the high-resolution setup.",
                        3: "The blur, the pixels and the noise all count."},
         explanation="A centroid averages over the many voxels of the spot: its error is about the blur divided by the "
                     "square root of the signal-to-noise. The blur limits the smallest clast that can be seen and the "
                     "value of Σ in it (module 6), much less the position of a large one.",
         hints=["What is the center of a blurred spot computed from?"], title="Q5. How precise")
q.choice("**Your report to the Mars team.**",
         ["The water is concentrated in small clasts (0.1–0.4 mm) grouped in clusters; their attenuation can only be "
          f"explained by hydrogen, at least about {100 * t['water_mass_formula']:.0f} % water by mass (a lower bound: the "
          "blur lowers it); the tomography gives their positions and depths for drilling.",
          "The water is spread evenly in the meteorite.",
          "There is no water: the bright spots are magnetite.",
          "Neutrons cannot answer: X-rays are needed."],
         answer=0, why={1: "The bright spots are local.", 2: "Magnetite reaches 1.8 times the matrix, not 4.",
                        3: "Neutrons are the right probe for hydrogen; X-rays see the Fe-Ti oxides."},
         explanation="Your conclusion is that of Naver et al. (2026): a new macroscopic crustal water reservoir on early "
                     "Mars, found without cutting the meteorite.", hints=["Modules 5 and 6 together."],
         title="Q6. The report")
""")
    P.md(r"""
**Limits of the twin.** The piece is a model: its size, the amounts, sizes and attenuations of its H-rich clasts (each
of the three largest with its own measured $\Sigma$) are those published by Naver *et al.*; their tomograms are not
public yet, so where the clusters and clasts are is drawn at random (fixed), as are the lumpy shapes of the grains. The
hydrogen is represented by an equivalent amount of water (NCrystal). The minerals are mixed at the scale of each region
(no crystal, no Bragg edge). The camera is modeled by its mean signal, its noise and its blur.
""")
