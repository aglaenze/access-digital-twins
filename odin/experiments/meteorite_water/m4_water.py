"""Module 4 of the meteorite (MSc): "Is it water?" (her plan of 2026-12-09, the former modules 5 and 6 in part). The
student lays the cards of his grains (module 3) on a ruler of the suspects (the minerals
of NWA 7034, Naver et al. Table S1), measures the blur of his tomography on an edge of the piece (as resolution is
measured in practice; Naver et al. used no phantom) to see why a small grain looks fainter, and proves the hydrogen
with the colors of the neutrons (wavelength-resolved images, ODIN's specialty). No code. The tools are in kit.py."""


def make(P):
    P.code(r"""
M.kit.maja("Your tomography shows bright grains. Bright means they stop many neutrons. Is it water, or just a heavy "
           "mineral? We drill only once: we must be sure before we do.", "The Mars team")
M.kit.maja("Three steps. Lay your cards on what the rock could hold. Understand why a small "
           "grain looks fainter than it is. Then the proof only ODIN can give: the color of the neutrons.")
""")
    P.md(r"""
## 1. Your cards and the suspects

[[m3: Your cards (module 3) hold the bright spots of your tomography || Maja's cards hold the bright spots of her
tomography of this piece]]: where they are, their $\Sigma$ and their **ratio** to
the matrix around them.

Naver *et al.* computed $\Sigma$ of every mineral of NWA 7034 from its composition (their Table S1). On the ruler, each
mineral is a **suspect**, placed at its ratio to the matrix; for comparison, the H-rich regions they measured at ICON,
and liquid water. **Lay your cards on the ruler**: which suspects do they fall on?
""")
    P.code("M.kit.grain_cards(M)")
    P.code("M.kit.suspects_ruler(M)")
    P.code(r"""
q.choice("Which material can attenuate **3 to 4 times** more than the matrix?",
         ["Only a hydrogen-bearing one: no mineral of the rock without hydrogen reaches twice the matrix.",
          "Magnetite: it is the densest.", "Feldspar (plagioclase).", "Any mineral, if the grain is large enough."],
         answer=0, why={1: "Magnetite sits at 1.8 times the matrix on the ruler, not 3 or 4.",
                        2: "Plagioclase attenuates less than the matrix (0.6 times).",
                        3: "Σ does not depend on the size of the grain: it is a property of the material."},
         explanation="The argument of Naver et al.: the measured attenuation of the H-rich regions exceeds what their "
                     "minerals give without hydrogen; only hydrogen, which scatters neutrons more than any other "
                     "element, can explain the difference.", hints=["Look at the green part of the ruler."],
         title="Q1. Which element?")
q.choice("A card shows a grain at **1.8 times** the matrix. Do you tell the Mars team to drill it?",
         ["Not yet: 1.8 times the matrix is what magnetite or ilmenite give, without any hydrogen; an H-rich grain gives "
          "3 to 4 times.",
          "Yes: it is brighter than the matrix, so it holds water.",
          "Yes: any grain brighter than the matrix is a clast.",
          "No: water makes a grain darker."],
         answer=0, why={1: "Iron oxides are brighter than the matrix too: look at the ruler.",
                        2: "Clasts without hydrogen are only 1.3 times the matrix; oxides 1.6 to 1.8 times.",
                        3: "Hydrogen removes neutrons: an H-rich region has a larger Σ, so it is brighter."},
         explanation="Bright is not enough: only hydrogen reaches 3 to 4 times. A grain at 1.8 is an iron oxide, and "
                     "drilling it would bring back a dry grain. But a small H-rich grain can also look fainter than it "
                     "is: part 2.", title="Q2. Bright is not enough")
""")
    P.md(r"""
## 2. Why does a small grain look fainter?

Every image is a little blurred, and your tomography too: the blur $b$ of [[m1: your setup (module 1) || the setup]], plus the voxels and
the filter (module 3). **How is it measured?** As on every instrument: on a sharp **edge**. The four pictures below say how.
**Your mission**: fit the slope of the face of the piece to find your $b$ (panel 2), then see what it does to a grain
(panel 3).
""")
    P.code("B_FIT = M.kit.edge_lab(M)")
    P.code(r"""
b_fit = 1000 * M.kit.edge_blur(M)[2]
kept = lambda b: 100 * (1 - 2 ** (-(120 / max(b, 1.0)) ** 2))       # % kept at the center of a grain of 0.12 mm
q.numbers("**Your blur, and what it costs.** Which blur b fits the edge (µm)? The largest H-rich grain is only about "
          "**0.12 mm** across in its thinnest direction (Naver et al.): with your b, which **percentage** of its excess "
          "of Σ does its center keep?",
          [dict(label="b", value=b_fit, tol=0.3 * b_fit, unit="µm", sig=2),
           dict(label="kept", value=kept(b_fit), f=lambda xs: kept(xs[0]), tol=5, unit="%", sig=2)],
          hints=["Drag a yellow handle until the blue curve has the slope of your points, not only their two levels.",
                 "Then, with this b, drag the edge of the grain (panel 3) to d = 0.12 mm and read the % of the gauge."],
          explanation=f"The fit of the edge gives b ≈ {b_fit:.0f} µm: the blur of the setup (geometry and scintillator), "
                      f"widened by the voxels and the window of the filter. With it, a grain of 0.12 mm keeps "
                      f"{kept(b_fit):.0f} % of its contrast at its very center (the % kept is checked with the b you "
                      "gave), and much less if the ball of <i>Measure Σ</i> (0.06 mm) also takes its edges. This is why "
                      "your ratio is below the true one.", title="Q3. Your blur")
M.md("**Two grains, one material.** Below, a small and a large grain of the same hydrogen-rich material, so with the "
     "same true ratio to the matrix, measured in your tomography exactly as a card is.")
M.kit.size_compare(M)
q.choice("Compare the two grains. So the ratio you measured for a small grain is:",
         ["A lower bound: the blur mixes it with the matrix, and the true ratio is higher.",
          "An upper bound: the blur adds the brightness of the neighbors.",
          "Exact: the blur averages out."],
         answer=0, why={1: "The neighbors of an H-rich grain are matrix, which is darker: mixing lowers it.",
                        2: "Averaging with the matrix pulls the value toward the matrix."},
         explanation="Every value measured in a grain smaller than a few blurs is pulled toward the matrix. A grain "
                     "measured at 3 times the matrix may truly be at 4 or more: the case for hydrogen only gets "
                     "stronger. Module 5 corrects the number.", title="Q4. A lower bound")
""")
    P.code(r"""
M.kit.maja("You may wonder: <i>do people calibrate this with a test grain of known Σ?</i> Not in this study: "
           "Naver et al. used no such phantom. Their voxels were 6 µm, much smaller than their grains, and "
           "they compared each region in neutrons and in X-rays (and X-ray diffraction) to name its minerals. The "
           "resolution of an instrument is measured as you just did: on a sharp edge.")
""")
    P.md(r"""
## 3. The color test

A ratio of 3 to 4 says *hydrogen*, but a referee could still say: *a dry mineral that is not on your ruler, an iron
oxide richer in iron than those of the table for instance* (the tomography has already ruled out two grains one behind
the other). ODIN can do what a reactor instrument like ICON does only by throwing most of its neutrons away (with a velocity
selector): it knows the **wavelength** of every neutron, from its time of flight since the pulse of the source. Hydrogen scatters slow neutrons much more than fast ones, so a
grain with hydrogen gets darker and darker toward long wavelengths, already from 1 Å on; a dry iron oxide changes
little below 2.5 Å, then darkens slowly as its iron absorbs more of the slower neutrons.
""")
    P.figure("meteorite_colors.png", "The two suspects in the colors of the neutrons (NCrystal, the materials of the piece). "
             "(a) Σ against the wavelength: total (solid) and absorption alone (dotted). (b) Their ratio to the matrix.")
    P.md(r"""
**Read the figure.** **(a)** For each material, the solid line is everything that removes neutrons from the beam, the
dotted line the absorption alone; the gap between them is the scattering. For the grain with hydrogen the gap is
large and grows with $\lambda$: hydrogen scatters slow neutrons more than fast ones. For the dry oxide the gap hardly
changes; what grows is its absorption by iron, slowly, in proportion to $\lambda$ (slower neutrons spend more time near
each nucleus). **(b)** What the test measures: the grain against the matrix around it. The matrix also absorbs more at
long wavelengths, so the slow rise of the oxide cancels: it stays at **1.7 times** the matrix at every wavelength. The
grain with hydrogen goes from **3.4 times at 1 Å to 5.4 times at 8 Å**. A ratio that rises with the wavelength is the
mark of hydrogen.

Take two wavelength-resolved images, the rock and the open beam (the Timepix3 camera in histogram mode: 128 pixels of
110 µm; the rock at 0°, where your grain is at $x$ and $y$ of your measure). The page measures your grain against the
matrix around it in each slice of wavelength, and lays beside it the curves of the two suspects (computed with NCrystal
for their compositions, each scaled to fit your points at best).
""")
    P.code("M.kit.color_lab(M)")
    P.code(r"""
rd = (M._state().get("color") or {}).get("read")
if rd:
    h18, h5 = rd["hydrogen"]
    o18, o5 = rd["oxide"]
    q.numbers("**Why it works.** Put the yellow cursor of panel C at **1.8 Å**, then at **5 Å** (the scales at their best). "
              "How dark would your grain be at each wavelength if it holds hydrogen (%)? And how many times darker at "
              "5 Å than at 1.8 Å?",
              [dict(label="at 1.8 Å", value=h18, tol=max(0.05, 0.04 * abs(h18)), unit="%", sig=2),
               dict(label="at 5 Å", value=h5, tol=max(0.05, 0.04 * abs(h5)), unit="%", sig=2),
               dict(label="5 Å / 1.8 Å", value=h5 / h18, f=lambda xs: xs[1] / xs[0], tol=0.08, unit="×", sig=2)],
              hints=["Click on the plot at λ = 1.8 Å: the readout under it gives the value of each curve there.",
                     "The ratio is your second value divided by your first."],
              explanation=f"For hydrogen {h18:.2f} % at 1.8 Å and {h5:.2f} % at 5 Å: **{h5 / h18:.2f} times** darker, "
                          f"because the scattering by hydrogen grows with the wavelength. Read the oxide the same way: "
                          f"{o18:.2f} % and {o5:.2f} %, **{o5 / o18:.2f} times**: it darkens too, but less (only its "
                          "absorption grows). The ratio does not depend on the scale, that is on the thickness of the "
                          "grain: it is a property of the material, its color.", title="Q5. Why it works")
else:
    M.md("*Q5 and Q6 read your two color images: take them above first.*")
q.choice("**The verdict of the colors.** Which curve does your grain follow?",
         ["The one of hydrogen: it passes through all the points; the oxide, nearly flat below 2.5 Å, misses the "
          "short wavelengths.",
          "The one of the dry Fe-Ti oxide.",
          "Neither: it is flat."],
         answer=0, why={1: "Compare the misfits printed in the legend, and look at the point at 1.5 Å.",
                        2: "Look at the points between 1 and 8 Å: they rise."},
         explanation="The curve of hydrogen fits, the one of the oxide does not: the grain holds hydrogen. With one "
                     "radiograph per color, ODIN turns a suspicion (a large Σ) into an identification (the way Σ changes "
                     "with λ).", hints=["Take the two color images first; look at the misfit of each curve."],
         title="Q6. The verdict of the colors")
""")
    P.code(r"""
M.kit.maja("Water, then, or at least hydrogen. The Mars team will now ask <i>how much</i>, and a referee will ask "
           "<i>how sure</i>. That is module 5.")
""")
    P.further("Two more questions: the catch of long wavelengths, and why ODIN does not magnify.", r"""
q.choice("A colleague: \"Then let's image at **8 Å** only!\" What is the catch?",
         ["The pulse holds far fewer neutrons at 8 Å than at a few Å, and a thin slice of wavelengths keeps only a small "
          "part of the beam: for the same noise the count would be many times longer, for a contrast barely higher.",
          "Neutrons of 8 Å do not cross the meteorite.", "The camera cannot detect neutrons of 8 Å.",
          "At 8 Å the neutrons are reflected by the surface of the meteorite."],
         answer=0, why={1: "Σ(matrix, 8 Å) ≈ 0.73 cm⁻¹: most of them cross the 2 mm piece.",
                        2: "It detects them even better (the efficiency grows with the wavelength).",
                        3: "Reflection only happens at grazing angles on very flat surfaces."},
         explanation="What counts is the contrast compared with the noise, and the noise falls as 1/√N: the best choice "
                     "balances both, as kV and flux with X-rays.", title="X1. The catch")
q.choice("In a laboratory **X-ray micro-CT**, the X-rays leave from a tiny spot, a few µm wide. The sample sits close to "
         "this spot and the detector far behind it: the rays spread out in a cone, so the shadow on the detector is "
         "much larger than the sample, **magnified** (like your hand close to a lamp casts a large shadow on the wall). "
         "ODIN does the opposite: its camera stays **a few millimeters** behind the sample, and the shadow keeps the size "
         "of the sample. Why not magnify on ODIN too?",
         ["On ODIN the neutrons do not leave from a tiny spot but through a pinhole 1 to 4 cm wide. Each point of the "
          "sample then casts a blurred shadow, and the blur grows with the distance to the camera (blur = l · D / L): "
          "far away, the shadow would be larger but much more blurred. Close, it stays sharp.",
          "Neutrons have no charge, so they cannot be magnified.",
          "There is no room behind the sample on ODIN.",
          "The camera pixels are small enough: magnification would not help."],
         answer=0, why={1: "X-ray micro-CT does not use lenses either: its magnification comes only from the cone of rays.",
                        2: "Room is not the reason: the blur is (blur = l · D / L).",
                        3: "With the camera 1 m away a 3 cm pinhole would blur by about 3 mm."},
         explanation="Blur = l · D / L: the size of the source D, seen from the sample at L, projected over the distance l "
                     "to the camera. A large lamp casts fuzzy shadows, a point-like one sharp shadows. The X-ray spot is a "
                     "few µm, so the detector can be far (large l) and the shadow magnified while staying sharp. ODIN's "
                     "pinhole is centimeters wide at L = 10.5 m: with D = 3 cm, every millimeter of l adds about 3 µm of "
                     "blur, and 1 m would add 3 mm. So the camera stays close, the beam is almost parallel, and the "
                     "resolution is set by L/D and by the camera.",
         title="X2. No magnification")
""")
