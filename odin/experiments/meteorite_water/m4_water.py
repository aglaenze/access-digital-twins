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

[[m3: Your cards (module 3) hold the bright spots of your tomography || Maja's cards hold three bright spots of her
tomography of this piece, then, for comparison, a faintly bright grain and a dark one]]: where they are, their $\Sigma$ and their **ratio** to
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
          "Magnetite: it is the densest mineral of the rock, so it stops the most neutrons.",
          "Feldspar (plagioclase).",
          "Any mineral, if the grain is large enough: a large grain stops more neutrons."],
         answer=0, why={1: "Magnetite sits at 1.8 times the matrix on the ruler, not 3 or 4.",
                        2: "Plagioclase attenuates less than the matrix (0.6 times).",
                        3: "Σ does not depend on the size of the grain: it is a property of the material."},
         explanation="The argument of Naver et al.: the measured attenuation of the H-rich regions exceeds what their "
                     "minerals give without hydrogen; only hydrogen, which scatters neutrons more than any other "
                     "element, can explain the difference.", hints=["Look at the green part of the ruler."],
         title="Q1. Which element?")
q.choice("A card shows a grain at **1.8 times** the matrix. Do you tell the Mars team to drill it?",
         ["Not yet: 1.8 times the matrix is what magnetite or ilmenite give, without any hydrogen.",
          "Yes: it is clearly brighter than the matrix, so it must hold some water.",
          "Yes: any grain brighter than the matrix is a clast, and the clasts hold the water.",
          "No: water makes a grain darker."],
         answer=0, why={1: "Iron oxides are brighter than the matrix too: look at the ruler.",
                        2: "Clasts without hydrogen are only 1.3 times the matrix; oxides 1.6 to 1.8 times.",
                        3: "Hydrogen removes neutrons: an H-rich region has a larger Σ, so it is brighter."},
         explanation="Bright is not enough: on the ruler only hydrogen reaches 3 to 4 times the matrix (part 3 tests a dry "
                     "suspect that is not on it). A grain at 1.8 is an iron oxide, and "
                     "drilling it would bring back a dry grain. But a small H-rich grain can also look fainter than it "
                     "is: part 2.", title="Q2. Bright is not enough")
""")
    P.md(r"""
## 2. Why does a small grain look fainter?

Every image is a little blurred, and your tomography too: the blur $b$ of [[m1: your setup (module 1) || the setup]], plus the voxels and
the filter (module 3). **How is it measured?** As on every instrument: on a sharp **edge**. The three steps below say how, with something to do in each.
**Your mission**: fit the slope of the face of the piece to find your $b$ (step 2), then see what it does to a grain
(step 3).
""")
    P.code("M.kit.maja(\"Before you trust the ratios on your cards, measure how blurred your tomography is. Go through the three steps: find the face; see its slope and fit it to get your b (step 2); then, in step 3, give the grain the size the question asks for and read what its center keeps.\")")
    P.code("B_FIT = M.kit.edge_lab(M)")
    P.code(r"""
b_fit = 1000 * M.kit.edge_blur(M)[2]
kept = lambda b: 100 * (1 - 2 ** (-(120 / max(b, 1.0)) ** 2))       # % kept at the center of a grain of 0.12 mm
q.numbers("**Your blur, and what it costs.** Which blur b fits the edge (µm)? The largest H-rich grain is only about "
          "**0.12 mm** across in its thinnest direction (Naver et al.): with your b, which **percentage** of its excess "
          "of Σ does its center keep? (In step 3, first set the slider to **d = 0.12 mm**: it starts at "
          "another size.)",
          [dict(label="b", value=b_fit, tol=0.3 * b_fit, unit="µm", sig=2,
                hint="Drag a yellow handle until the blue curve has the slope of your points, not only their two levels."),
           dict(label="kept", value=kept(b_fit), f=lambda xs: kept(xs[0]), tol=5, unit="%", sig=2,
                hint="Is the grain of step 3 at d = 0.12 mm, and b at the value of your fit? Set the two sliders, "
                     "then read the %.")],
          calc=False,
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
          "An upper bound: the blur adds the brightness of the bright neighbors around it.",
          "Exact: the blur averages out over the whole grain, so its mean stays right."],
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

A ratio of 3 to 4 says *hydrogen*, but a referee could still say: *a dry grain that absorbs neutrons, a grain of salt
for instance* (the tomography has already ruled out two grains one behind the other). The objection is serious: salt
(halite, NaCl) has been found inside Martian meteorites, and its chlorine absorbs neutrons so strongly that, in the
beam of your camera, a grain of salt is **3.4 times** as dark as the matrix, without a single atom of hydrogen.
""")
    P.code("M.kit.color_intro(M)")
    P.code("M.kit.maja(\"Salt could fake hydrogen. Go through the three steps in order: in the second one, you will see "
           "why a single image can be fooled.\")")
    P.code("M.kit.suspects_explain(M)")
    P.code(r"""
k18 = M.kit.suspects_kept(M, 1.8)
q.numbers("**Why it works.** In step 3, press *scaled to 7 Å* and put the wavelength at **1.8 Å**. Which percentage "
          "of its darkness at 7 Å does each grain keep there?",
          [dict(label="hydrogen", value=k18["hydrogen"], tol=3, unit="%", sig=2,
                hint="Step 3, wavelength 1.8 Å: the text under the plot gives what each grain keeps."),
           dict(label="salt", value=k18["salt"], tol=3, unit="%", sig=2,
                hint="Step 3, wavelength 1.8 Å: the blue dot, or the text under the plot.")],
          calc=False,
          explanation=f"Hydrogen keeps about {k18['hydrogen']:.0f} %, salt only {k18['salt']:.0f} %. The salt fades "
                      "faster toward short wavelengths because nearly all it removes is absorption by its chlorine, "
                      "which falls in proportion to λ; hydrogen scatters, and its scattering is already large at short "
                      "wavelengths. These percentages do not depend on the thickness of the grain: they are a property "
                      "of the material, its <b>color</b>. The reference, 7 Å, is an arbitrary choice: with another one "
                      "(4 Å, or 1.8 Å), the percentages change but the salt still fades much faster than hydrogen.",
          title="Q5. Why it works")
""")
    P.md(r"""
**Now your own grain.** Your tomography cannot do it: its camera (a scintillator seen by a sensor) counts every neutron
without the time it arrived, so each of its images is one gray picture, all the colors mixed. To see the colors you need
the **Timepix3 camera in histogram mode**, which times every neutron and sorts it by wavelength; and to tell the
suspects apart, about **1 h per image**. A whole tomography in colors, 90 angles of 1 h, would take almost four days of
beam: here you take a **radiograph** instead, two images (the rock, then the open beam). **No dark image** this time:
the dark of your camera of module 1 measured the signal its sensor gives with no neutron, to subtract it. The Timepix3
counts the neutrons one by one and gives almost none (shutter closed: about 4 counts per pixel and band of wavelength in
1 h, against 10 000 to 300 000 in the open beam), so there is nothing to subtract.

**The catch of a radiograph:** it adds everything the beam crosses. Another grain in front of or behind yours would mix
its own color in. So **you choose the angle of the rock**: your tomography shows what lies on the line of the beam
through your grain, for every angle; take one where your grain is alone. The room below then measures your grain
against the matrix around it in five bands of wavelength, and lays beside your points the curves of the two suspects (computed with **NCrystal**, a library used at
the neutron facilities that gives the cross sections of a material from its atoms and their arrangement). As in step
2, the thickness of your grain is unknown: each curve is **scaled** to fit your points at best, and only its shape
counts.
""")
    P.code("M.kit.color_lab(M)")
    P.code(r"""
q.choice("**The verdict of the colors.** Which curve does your grain follow?",
         ["The one of hydrogen: it passes through the points at every wavelength.",
          "The one of the dry grain of salt: it rises in a straight line, as the points do.",
          "Neither: it is flat, the grain is as dark at every wavelength."],
         answer=0, why={1: "Compare the misfits under panel C, and look at the point at 1.5 Å.",
                        2: "Look at the points between 1 and 8 Å: they rise."},
         explanation="The curve of hydrogen fits, the one of the salt does not: its straight line is too pale at short "
                     "wavelengths and misses the points. The grain holds hydrogen. With one "
                     "radiograph per color, ODIN turns a suspicion (a large Σ) into an identification (the way Σ changes "
                     "with λ).", hints=["Take the two color images first; look at the misfit of each curve."],
         title="Q6. The verdict of the colors")
""")
    P.code(r"""
M.kit.maja("Water, then, or at least hydrogen. The Mars team will now ask <i>how much</i>, and a referee will ask "
           "<i>how sure</i>. That is module 5.")
""")
    P.further("Two more questions: the catch of long wavelengths, and why ODIN does not magnify.", r"""
q.choice("In your color images, the longer the wavelength, the darker the grain against the matrix: the gap "
         "Σ(grain) − Σ(matrix) grows from about 1 cm⁻¹ at 1 Å to about 3.2 cm⁻¹ at 8 Å. A colleague: \"Then let's "
         "image at **8 Å** only, where the grain stands out most!\" What is the catch?",
         ["Far fewer neutrons: the pulse holds few at 8 Å, so the count would be many times longer.",
          "Neutrons of 8 Å do not cross the meteorite: the 2 mm piece stops nearly all of them.",
          "The camera cannot detect neutrons of 8 Å: they are too slow for its scintillator.",
          "At 8 Å the neutrons are reflected by the surface of the meteorite."],
         answer=0, why={1: "Σ(matrix, 8 Å) ≈ 0.73 cm⁻¹: most of them cross the 2 mm piece.",
                        2: "It detects them even better (the efficiency grows with the wavelength).",
                        3: "Reflection only happens at grazing angles on very flat surfaces."},
         explanation="The pulse holds far fewer neutrons at 8 Å than at a few Å, and a thin slice of wavelengths keeps "
                     "only a small part of the beam: for the same noise the count would be many times longer, for a "
                     "contrast barely higher. What counts is the contrast compared with the noise, and the noise falls as 1/√N: the best choice "
                     "balances both, as kV and flux with X-rays.", title="X1. The catch")
""" + "M.md(" + repr(__import__("nbfig").figure_cell(
        "meteorite_magnification.png", "(a) A laboratory X-ray micro-CT: the rays leave a point-like spot, the sample "
        "sits close to it and the detector far: the shadow is magnified. (b) ODIN: the neutrons come through a pinhole "
        "10.5 m upstream, and the camera stands a few millimeters behind the sample: the shadow keeps the size of the "
        "sample. Sketches, not to scale.").source) + ")\n" + r"""
q.choice("In a laboratory **X-ray micro-CT**, the X-rays leave from a tiny spot, a few µm wide. The sample sits close to "
         "this spot and the detector far behind it: the rays spread out in a cone, so the shadow on the detector is "
         "much larger than the sample, **magnified** (like your hand close to a lamp casts a large shadow on the wall). "
         "ODIN does the opposite: its camera stays **a few millimeters** behind the sample, and the shadow keeps the size "
         "of the sample. Why not magnify on ODIN too?",
         ["The neutrons come through a pinhole 10 to 40 mm wide, not a tiny spot: far away, the shadow would blur.",
          "Neutrons have no charge, so no lens can bend them toward the camera to magnify the shadow.",
          "There is no room behind the sample on ODIN.",
          "The camera pixels are small enough: magnification would not help, the image is already sharp."],
         answer=0, why={1: "X-ray micro-CT does not use lenses either: its magnification comes only from the cone of rays.",
                        2: "Room is not the reason: the blur is (blur = l · D / L).",
                        3: "With the camera 1 m away a 30 mm pinhole would blur by about 3 mm."},
         explanation="Each point of the sample casts a blurred shadow, and the blur grows with the distance to the "
                     "camera: far away, the shadow would be larger but much more blurred; close, it stays sharp. "
                     "Blur = l · D / L: the size of the source D, seen from the sample at L, projected over the distance l "
                     "to the camera. A large lamp casts fuzzy shadows, a point-like one sharp shadows. The X-ray spot is a "
                     "few µm, so the detector can be far (large l) and the shadow magnified while staying sharp. ODIN's "
                     "pinhole is tens of millimeters wide at L = 10.5 m: with D = 30 mm, every millimeter of l adds about 3 µm of "
                     "blur, and 1 m would add 3 mm. So the camera stays close, the beam is almost parallel, and the "
                     "resolution is set by L/D and by the camera.",
         title="X2. No magnification")
""")
