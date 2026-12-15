"""Module 2 of the meteorite: "Read a radiograph" (her plan of 2026-12-09: understand a radiograph and take
information out of it, to prepare the tomography). The student finds the law of attenuation from slabs of the same rock,
then Σ of the matrix of his own piece and why it differs from the paper; measures the dark grains of his radiograph
(from module 1) and finds that one radiograph cannot tell what they are nor where they sit (the shadow game). No code
at any level. The tools are in kit.py."""


def make(P):
    P.code(r"""
M.kit.maja("You heard the Mars team: <i>is it the water, and how deep?</i> Before we answer, you must learn to read a "
           "radiograph: what the rock is made of, what one image tells, and what it cannot tell.")
""")
    P.md(r"""
## 1. What the rock is made of

The Mars team sent offcuts of the same meteorite, sawn into slabs of different thickness, several of each. **Click
slabs on the rack to stack them in the holder, then MEASURE T** of the stack: one slab or many (up to 40 mm of rock),
several times if you want. A click on a slab of the holder takes it out. Your points go on the plot, in $T$ or in
$\ln T$; in $\ln T$, drag the handle of the line to lay it on your points.
""")
    P.code("M.kit.slab_lab(M)")
    P.code(r"""
t1, t2 = M.kit.slab_t(M, 1.0), M.kit.slab_t(M, 2.0)
q.number("**One millimeter.** Which fraction of the neutrons crosses the 1 mm slab? (Measure it: two decimals.)",
         calc=False, value=t1, tol=0.01,
         mistakes=[(1 - t1, "that is the fraction stopped; T is the fraction that comes through")],
         hints=["Put the 1 mm slab in the beam and click *measure*."],
         explanation=f"T ≈ {t1:.3f}: 1 mm of this rock lets about {100 * t1:.0f} % of the neutrons through.",
         title="Q1. One millimeter")
q.choice(f"**Two millimeters.** The 1 mm slab lets {t1:.3f} through. What does the 2 mm slab let through? Measure "
         "it, then choose the rule that fits.",
         [f"{t1:.3f} × {t1:.3f} = {t1 * t1:.3f}: the second millimeter lets through the same fraction of what the "
          "first one left.",
          f"1 − 2 × {1 - t1:.3f} = {1 - 2 * (1 - t1):.3f}: each millimeter stops the same number of neutrons.",
          f"{t1:.3f} / 2 = {t1 / 2:.3f}: twice as thick, half as many."],
         answer=0,
         why={1: f"Close for thin slabs, but try a stack of 20 mm: T(20 mm) = 1 − 20 × (1 − T(1 mm)) = 1 − 20 × "
                 f"{1 - t1:.3f} = {1 - 20 * (1 - t1):.2f}, "
                 "far below what you measure.",
              2: "Look at your measurement of the 2 mm slab: nowhere near half."},
         explanation="Each millimeter removes the same <b>fraction</b> of the neutrons that reach it: T(2 mm) = T(1 mm)², "
                     "T(L) = T(1 mm)^L. That is an exponential: T = e^(−Σ L).",
         hints=["Measure the 2 mm slab, or two 1 mm slabs stacked, and compare.",
                "Stack slabs up to 20 or 40 mm and look at the shape of your points: which rule still holds?"],
         title="Q2. The rule of the slabs")
q.number("**The slope.** Plot your points in ln T: they fall on a straight line through 0, ln T = −Σ L. Read its "
         "slope: Σ of the rock, in cm⁻¹ (L in cm: 1 mm = 0.1 cm).",
         calc=False, value=M.truth["sigma_matrix"], tol=0.08, rel=True, unit="cm⁻¹",
         mistakes=[(M.truth["sigma_matrix"] / 10, "that is per mm; Σ is given per cm (× 10)"),
                   (-M.truth["sigma_matrix"], "Σ is positive: ln T = −Σ L")],
         hints=["Switch the plot to ln T and drag the handle until the line lies on your points: the bench prints Σ.",
                "Or take one stack: Σ = −ln T / L, with L in cm (20 mm = 2 cm)."],
         explanation=f"Σ ≈ {M.truth['sigma_matrix']:.2f} cm⁻¹: the <b>attenuation coefficient</b> of the rock. It belongs "
                     "to the material (what each kind of atom removes, times how many atoms per cm³): measuring Σ "
                     "tells what a region is made of.", title="Q3. Σ of the rock")
""")
    P.md(r"""
**Your own piece.** Now the piece of the Mars team itself, 2 mm thick along the beam: [[m1: the transmission you made in
module 1, from your own images (if you did not find it there, Maja's, with the setup that meets her limits). || the
transmission of Maja's first radiograph, made with her setup (the one that meets her limits).]] Check that
its matrix has the same $\Sigma$ as the slabs.
""")
    P.code("R2 = {}\nM.kit.radiograph_box(M, 'own', 0.0, R2)")
    P.code(r"""
t = M.truth
q.number("**Σ of the matrix of the piece.** From the mean T in the cyan square of your radiograph (L = 0.2 cm), which "
         "Σ (cm⁻¹)?", value=t["sigma_matrix"], accept=(0.9 * t["sigma_matrix"], 1.12 * t["sigma_matrix"]),
         unit="cm⁻¹",
         mistakes=[(t["icon_matrix"], "that is the value of Naver et al. at 25 meV; give yours, measured on ODIN")],
         hints=["Σ = −ln T / L, with L = 0.2 cm."],
         explanation=f"About {t['sigma_matrix']:.2f} cm⁻¹, as the slabs. The square also holds a few grains on its "
                     "lines of sight, and noise.", title="Q4. The piece")
""")
    P.md(r"""
### Σ depends on the neutrons

Naver *et al.* give $\Sigma$ for this matrix, but for neutrons of one energy, 25 meV (a wavelength of 1.8 Å).
An instrument of imaging does not use one wavelength: its beam holds a whole **spectrum**, and the camera adds all
the neutrons up. Compare the neutrons of ODIN and of ICON (where Naver *et al.* measured), and see how $\Sigma$ of the
rock changes with the wavelength. Move the slider.
""")
    P.code("M.kit.sigma_lambda_lab(M)")
    P.code(r"""
t = M.truth
q.choice(f"**Two values.** Naver et al. give Σ = {t['icon_matrix']:.2f} cm⁻¹ for this matrix, for neutrons of "
         f"25 meV (1.8 Å). You measured about {t['sigma_matrix']:.2f} cm⁻¹ on ODIN. Why is yours larger?",
         ["ODIN's camera counts neutrons of many wavelengths, mostly longer than 1.8 Å, and the rock stops slow "
          "neutrons more.",
          "The piece is thicker on ODIN: the beam crosses more rock, so the rock stops more of its neutrons.",
          "ODIN's camera is less efficient: it records fewer of the neutrons, so the rock looks darker.",
          "The matrix has changed since it was measured."],
         answer=0, why={1: "It is the same piece: 2 mm along the beam at 0°, and Σ is per cm anyway.",
                        2: "The efficiency of the camera divides out in T: the open beam has it too.",
                        3: "A rock 4.4 billion years old does not change in a few years."},
         explanation=f"Σ measured on ODIN is the average of Σ(λ) over its spectrum. "
                     f"Look at the two plots above: ODIN's camera sees neutrons of mean wavelength {t['lam_mean']:.1f} Å, "
                     "and Σ of the matrix grows with λ (slower neutrons stay longer near each nucleus: absorption grows "
                     "as λ, and hydrogen scatters slow neutrons more). Averaged over ODIN's spectrum, Σ is larger than "
                     "at 1.8 Å. A value of Σ always goes with its neutrons: compare values of the same beam. "
                     "<b>Ratios</b> between two materials change much less: the next modules compare a spot with the "
                     "matrix around it.",
         hints=["Move the slider of λ above: where is 1.8 Å, and where are most of ODIN's neutrons?"],
         title="Q5. Two values")
""")
    P.md(r"""
### The dark grains of your radiograph

[[m1: Your radiograph of module 1 || The first radiograph of the piece]] shows clusters of dark grains. Measure them: drag the orange box onto a cluster, then
click a dark grain in the zoom.
""")
    P.code("R3 = {}\nM.kit.reduction_view(M, R3)")
    P.code(r"""
q.number("**The dark grains.** Put the probe on one of the darkest grains of the zoom. How much darker is it than the "
         "rock around it, in %?", calc=False, value=2.5, tol=1.0,
         unit="%", hints=["Drag the orange box onto a cluster, then click a dark grain in the zoom: the darker "
                          "the grain, the larger the %."],
         explanation="The darkest grains are 2 to 3 % darker than the rock around them: what Maja expected from her "
                     "quick image. With a noise over a grain of 0.2 %, each is measured to about ±0.2 %: why Maja wanted "
                     "it ten times smaller than the contrast.", title="Q6. The dark grains")
q.choice("**What are they?** Can you tell from this image that the dark grains hold water?",
         ["No. They stop more neutrons than the rock, as hydrogen would, but so would a grain of iron oxide.",
          "Yes: only hydrogen can make a grain this much darker than the rock, so each one holds water.",
          "No: they are noise, specks left by counting too few neutrons in each pixel."],
         answer=0,
         why={1: "Iron stops neutrons too[[m1:  (look at the chart of module 1) || ]], and so does a grain that is simply thicker "
                 "along the beam.",
              2: "Noise changes from one image to the next; the grains stay at the same place in every image."},
         explanation="One image cannot tell what a dark grain is, nor how deep it sits in the rock: each pixel adds up "
                     "the whole 2 mm along the beam. A grain of iron oxide, or two grains one behind the other, would "
                     "look the same. Part 2 shows why.", title="Q7. Water?")
""")
    P.md(r"""
## 2. Where are the grains?

The camera adds up everything along the beam. Here is one slice of a piece (8 mm wide, 2 mm thick, seen from above)
with grains hidden in it, and what the camera measures through it. **Build a model of the slice**: click in the rock
to put a grain (choose first its kind: with water or without), drag it to move it, and size it with the mouse wheel
or the *Size* slider, until your model (blue line) follows what the camera measured (gray dots). Then **turn the
rock** (*Turn*, or the slider) and look again: does your model still fit at every angle?
""")
    P.code("M.kit.maja(\"Now play the camera backward. Put grains in the slice until your blue line follows the gray dots, then <b>turn the rock</b>: a model that fits at one angle only is not the right one.\")")
    P.code("M.kit.shadow_lab(M)")
    P.code(r"""
q.choice("**At θ = 0°.** You moved a grain toward the front or the back of the slice (its depth z). What happened to "
         "the profile your model gives at 0°?",
         ["Nothing: at 0° the camera adds up everything along the beam, whatever the depth.",
          "The peak moved on the camera: it shifted sideways as the grain went deeper.",
          "The peak got higher when the grain came closer to the camera: its shadow spread less.",
          "The peak got wider."],
         answer=0, why={1: "Move z at θ = 0° and watch: the peak stays where it is.",
                        2: "The beam is parallel: the distance to the camera does not change the shadow.",
                        3: "The width comes from the size of the grain, not from its depth."},
         explanation="One radiograph is a projection: it tells where a grain is across the beam, never where it is "
                     "along it.", hints=["At θ = 0°, move the slider z of one of your grains."],
         title="Q8. The depth is lost")
q.number("**One peak, how many grains?** At θ = 0°, how many grains are hidden behind the peak at x ≈ −1.2 mm? "
         "Turn the rock to find out.", calc=False, value=2, tol=0,
         mistakes=[(1, "at 0° one grain fits; turn the rock: around 60° to 90° the peak splits")],
         hints=["Turn to θ = 90°: how many peaks come from that part of the slice?"],
         explanation="Two grains, one behind the other at 0°: one peak at 0°, two peaks once the rock is turned. "
                     "A radiograph cannot tell one grain from two in a row.", title="Q9. One peak")
t = M.truth
dS = t["sigma_h1"] - t["sigma_matrix"]
q.number(f"**A faint contrast.** An H-rich grain has Σ = {t['sigma_h1']:.2f} cm⁻¹, the matrix {t['sigma_matrix']:.2f} "
         "cm⁻¹. By how much does a grain 0.3 mm across lower the transmission of a line that crosses it, compared with "
         "the matrix next to it (%)?",
         value=100 * (1 - np.exp(-dS * 0.03)), tol=0.05, rel=True, unit="%",
         mistakes=[(100 * (1 - np.exp(-dS * 0.3)), "0.3 mm is 0.03 cm, not 0.3 cm"),
                   (100 * (1 - np.exp(-t["sigma_h1"] * 0.03)), "only the difference of Σ counts: the matrix it "
                                                                "replaces attenuated too")],
         hints=["1 − exp(−(Σ_grain − Σ_matrix) × d), d in cm."],
         explanation=f"Shadow = 1 − e^(−(Σ_grain − Σ_matrix) d) = 1 − e^(−{dS:.2f} cm⁻¹ × 0.03 cm) = "
                     f"{100 * (1 - np.exp(-dS * 0.03)):.1f} %: a few %, about the noise of a "
                     "pixel. A grain that holds hydrogen is strong, but small: in a radiograph it is a faint shadow "
                     "among 2 mm of rock.", title="Q10. A faint shadow")
q.choice("Turn the rock from 0° to 180° and compare the profiles at 0° and at 180°. Why does a tomography with ODIN's "
         "parallel beam stop at 180°?",
         ["At 180° the camera sees the same lines through the rock, crossed the other way.",
          "To save time: 360° would give a better slice, but it takes twice as long.",
          "The stage cannot turn further: its cables stop it just past 180°."],
         answer=0, why={1: "The second half would hold no new line: only more neutrons, as longer images would.",
                        2: "It can: it turns all the way round."},
         explanation="The profile at 180° is the profile of 0°, mirrored. With parallel rays, p(θ + 180°, x′) = p(θ, −x′). An X-ray tube makes a cone: it needs 360°.",
         hints=["Set θ = 0, then θ = 180, and look at the measured profile."], title="Q11. Why 180°")
""")

