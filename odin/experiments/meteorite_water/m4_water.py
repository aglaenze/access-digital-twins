"""Module 4 of the meteorite (MSc): "Is it water?" (her plan of 2026-12-09, the former modules 5 and 6 in part). The
student measures his grains in the tomogram and keeps them as cards, lays them on a ruler of the suspects (the minerals
of NWA 7034, Naver et al. Table S1), measures the blur of his tomography on an edge of the piece (as resolution is
measured in practice; Naver et al. used no phantom) to see why a small grain looks fainter, and proves the hydrogen
with the colors of the neutrons (wavelength-resolved images, ODIN's specialty). No code. The tools are in kit.py."""


def make(P):
    P.code(r"""
M.kit.maja("Your tomography shows bright grains. Bright means they stop many neutrons. Is it water, or just a heavy "
           "mineral? We drill only once: we must be sure before we do.", "The Mars team")
M.kit.maja("Three steps. Measure your grains and compare them with what the rock could hold. Understand why a small "
           "grain looks fainter than it is. Then the proof only ODIN can give: the color of the neutrons.")
""")
    P.md(r"""
## 1. Measure your grains

A tomogram is a 3D image made of **voxels** (volume pixels): small cubes, each holding one value of $\Sigma$.
Drag the cross onto a bright grain, on either slice, then press **＋ Keep as a card**: it measures the mean $\Sigma$ in
a small ball (0.06 mm radius) around the cross, and $\Sigma$ of the matrix around it (0.4 to 0.6 mm away, the median:
the other grains do not count), and keeps them as a card. Their **ratio** compares the grain with the matrix, almost
independently of the spectrum of the beam (module 2). Collect 4 to 6 cards: your grain of module 3, other bright
grains, a faintly bright one, a dark one. A click on a card brings the cross back to it.
""")
    P.code("M.kit.grain_cards(M)")
    P.code(r"""
t = M.truth
lo, hi = 2.5, 1.05 * t["ratio_true"]
q.number("**The ratio** Σ(grain) / Σ(matrix) of your brightest card (one decimal):",
         value=t["ratio_true"], accept=(lo, hi),
         hints=["Put the cross on the brightest voxels of the largest grain (the cross starts at its height), then "
                "*Measure Σ*: the card prints the ratio."],
         explanation=f"Between about {lo:.1f} and {t['ratio_true']:.1f}: the true ratio of the largest H-rich region is "
                     f"{t['sigma_h1']:.2f} / {t['sigma_matrix']:.2f} = {t['ratio_true']:.1f} in ODIN's beam "
                     f"({t['icon_h1']:.1f} / {t['icon_matrix']:.2f} = {t['ratio_icon']:.1f} at ICON); you measure less, "
                     "and part 3 tells why.", title="Q1. The ratio")
""")
    P.md(r"""
## 2. The suspects

Naver *et al.* computed $\Sigma$ of every mineral of NWA 7034 from its composition (their Table S1). On the ruler, each
mineral is a **suspect**, placed at its ratio to the matrix; for comparison, the H-rich regions they measured at ICON,
and liquid water. **Lay your cards on the ruler**: which suspects do they fall on?
""")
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
         title="Q2. Which element?")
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
                     "is: part 3.", title="Q3. Bright is not enough")
""")
    P.md(r"""
## 3. Why does a small grain look fainter?

In module 1 you saw that a blur $b$ mixes a grain with the rock around it: the center of a grain of size $d$ keeps only
$1 - 2^{-(d/b)^2}$ of its contrast. The tomography has its own blur: the one of your setup, plus the voxels and the
filter of the reconstruction. **How do you measure it?** As on every instrument: on an **edge**. A face of the piece is
a perfectly sharp step from rock to air; in your slices it comes out as a smooth slope, and the width of the slope is
the blur. Below, the side face of the piece in your slices (the median along the face, to beat the noise). **Move b
until the blue curve lies on your points**; then set $d$ to the size of a grain and read what its center keeps.
""")
    P.code("B_FIT = M.kit.edge_lab(M)")
    P.code(r"""
b_fit = 1000 * M.kit.edge_blur(M)[2]
keep = 1 - 2 ** (-(0.12 / (b_fit / 1000)) ** 2)
q.numbers("**Your blur, and what it costs.** Which blur b fits the edge (µm)? The largest H-rich grain is only about "
          "**0.12 mm** across in its thinnest direction (Naver et al.): which fraction of its excess of Σ does its "
          "center keep?",
          [dict(label="b", value=b_fit, tol=0.3 * b_fit, unit="µm", sig=2),
           dict(label="kept", value=keep, tol=0.1, unit="", sig=2)],
          hints=["Move b until the blue curve has the slope of your points, not only their two levels.",
                 "Then set d = 0.12 mm and read the %; give it as a fraction (0.8 for 80 %)."],
          explanation=f"The edge gives b ≈ {b_fit:.0f} µm: the blur of the setup (geometry and scintillator), widened by "
                      f"the voxels and the window of the filter. A grain of 0.12 mm keeps {keep:.2f} of its contrast at "
                      "its very center, and much less if the ball of <i>Measure Σ</i> (0.06 mm) also takes its edges. "
                      "This is why your ratio is below the true one.", title="Q4. Your blur")
q.choice("So the ratio you measured for a small grain is:",
         ["A lower bound: the blur mixes it with the matrix, and the true ratio is higher.",
          "An upper bound: the blur adds the brightness of the neighbors.",
          "Exact: the blur averages out."],
         answer=0, why={1: "The neighbors of an H-rich grain are matrix, which is darker: mixing lowers it.",
                        2: "Averaging with the matrix pulls the value toward the matrix."},
         explanation="Every value measured in a grain smaller than a few blurs is pulled toward the matrix. A grain "
                     "measured at 3 times the matrix may truly be at 4 or more: the case for hydrogen only gets "
                     "stronger. Module 5 corrects the number.", title="Q5. A lower bound")
""")
    P.code(r"""
M.kit.maja("You may wonder: <i>do people calibrate this with a test grain of known Σ?</i> Not in this study: "
           "Naver et al. used no such phantom. Their voxels were 6 µm, much smaller than their grains, and "
           "they compared each region in neutrons and in X-rays (and X-ray diffraction) to name its minerals. The "
           "resolution of an instrument is measured as you just did: on a sharp edge.")
""")
    P.md(r"""
## 4. The color test

A ratio of 3 to 4 says *hydrogen*, but a referee could still say: *a strange heavy mineral, or two grains one behind
the other*. ODIN can do what a reactor instrument like ICON does only by throwing most of its neutrons away (with a velocity
selector): it knows the **wavelength** of every neutron, from its time of flight since the pulse of the source. Hydrogen scatters slow neutrons much more than fast ones, so a
grain with hydrogen gets darker and darker toward long wavelengths, already from 1 Å on; a dry iron oxide changes
little below 2.5 Å, then darkens slowly as its iron absorbs more of the slower neutrons.

Take two wavelength-resolved images, the rock and the open beam (the Timepix3 camera in histogram mode: 128 pixels of
110 µm; the rock at 0°, where your grain is at $x$ and $y$ of your measure). The page measures your grain against the
matrix around it in each slice of wavelength, and lays beside it the curves of the two suspects (computed with NCrystal
for their compositions, each scaled to fit your points at best).
""")
    P.code("M.kit.color_lab(M)")
    P.code(r"""
c18, c5 = M.kit.color_contrast(M, 1.8), M.kit.color_contrast(M, 5.0)
q.number(f"**Why it works.** In ODIN's beam a 0.3 mm H-rich grain lowers the transmission by {c18:.1f} % at 1.8 Å, "
         "against the matrix around it. With Σ(grain) − Σ(matrix) = "
         f"{M.kit._sigma_of(M, 'H-rich region 1', [5.0])[0] - M.kit._sigma_of(M, 'matrix', [5.0])[0]:.2f} cm⁻¹ at 5 Å "
         "(NCrystal), by how much at **5 Å** (%)?", value=c5, tol=0.05, rel=True, unit="%",
         mistakes=[(c18, "that is 1.8 Å"), (100 * (1 - np.exp(-(M.kit._sigma_of(M, 'H-rich region 1', [5.0])[0]
                                                               - M.kit._sigma_of(M, 'matrix', [5.0])[0]) * 0.3)),
                                          "0.3 mm is 0.03 cm")],
         hints=["1 − exp(−ΔΣ × d), d in cm."],
         explanation=f"{c5:.1f} % at 5 Å against {c18:.1f} % at 1.8 Å: the grain darkens with the wavelength, because "
                     "the scattering by hydrogen grows fast with it. A dry Fe-Ti oxide grows much less (its iron absorbs "
                     "more slowly with λ).", title="Q6. Why it works")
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
         title="Q7. The verdict of the colors")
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
q.choice("A laboratory micro-CT magnifies the sample by bringing it close to a small focal spot (a cone beam). Why does "
         "ODIN keep the camera a few millimeters behind the sample instead, without magnification?",
         ["The neutron source seen by the sample is the pinhole, 1 to 4 cm wide: a magnifying geometry would multiply its "
          "blur. ODIN keeps the camera close and the beam almost parallel; the resolution is set by L/D and the detector.",
          "Neutrons have no charge, so they cannot be magnified.",
          "There is no room behind the sample on ODIN.",
          "The camera pixels are small enough: magnification would not help."],
         answer=0, why={1: "X-ray micro-CT does not use lenses either: its magnification is geometric (cone beam).",
                        2: "Room is not the reason: the blur is (blur = l · D / L).",
                        3: "With the camera 1 m away a 3 cm pinhole would blur by about 3 mm."},
         explanation="Geometric blur = l · D / L. With a focal spot of a few µm, X-rays can afford a large l (and "
                     "magnify); with a pinhole of centimeters at 10.5 m, every millimeter of l adds micrometers of blur: "
                     "the camera stays close, and the parallel-beam reconstruction (180°) applies.",
         title="X2. No magnification")
""")
