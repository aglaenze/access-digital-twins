"""Module 2 of the meteorite: "Inside the rock" (2026-12-08), the former modules 3 (Σ from a radiograph) and 4 (the
tomography) merged, without the Timepix3 (her request of 2026-12-08: the student in a role, as visual as possible, free
to try many things; no code at any level). The student finds the law of attenuation from slabs of the same rock, then
Σ of the matrix; finds that one radiograph cannot place the grains (a model slice he fills, turned at every angle),
takes the tomography, follows a grain in the sinogram, rebuilds a slice projection by projection, and looks inside.
The tools are in kit.py ("module 2: inside the rock")."""


def make(P):
    P.code(r"""
M.kit.maja("Your radiograph shows clusters of dark grains, and the Mars team called this morning: <i>are they the "
           "water, and where exactly are they? We drill only once.</i> One image cannot answer them. Today you find "
           "out what the rock is made of, then you look <b>inside</b> it without cutting it.")
""")
    P.md(r"""
## 1. What the rock is made of

The Mars team sent offcuts of the same meteorite, sawn into slabs of different thickness. **Put slabs in the beam and
measure their transmission**: as many as you want, several times if you want. Then look at your points, in $T$ and in
$\ln T$.
""")
    P.code("M.kit.slab_lab(M)")
    P.code(r"""
t1, t2 = M.kit.slab_t(M, 1.0), M.kit.slab_t(M, 2.0)
q.number("**One millimeter.** Which fraction of the neutrons crosses the 1 mm slab? (Measure it: two decimals.)",
         value=t1, tol=0.01,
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
         why={1: "Close for thin slabs, but try the 6 mm slab: 1 − 6 × the loss of one mm is below what you measure.",
              2: "Look at your measurement of the 2 mm slab: nowhere near half."},
         explanation="Each millimeter removes the same <b>fraction</b> of the neutrons that reach it: T(2 mm) = T(1 mm)², "
                     "T(L) = T(1 mm)^L. That is an exponential: T = e^(−Σ L).",
         hints=["Measure the 2 mm slab and compare.", "Try the 6 mm slab too: which rule still holds?"],
         title="Q2. The rule of the slabs")
q.number("**The slope.** Plot your points in ln T: they fall on a straight line through 0, ln T = −Σ L. Read its "
         "slope: Σ of the rock, in cm⁻¹ (L in cm: 1 mm = 0.1 cm).",
         value=M.truth["sigma_matrix"], tol=0.08, rel=True, unit="cm⁻¹",
         mistakes=[(M.truth["sigma_matrix"] / 10, "that is per mm; Σ is given per cm (× 10)"),
                   (-M.truth["sigma_matrix"], "Σ is positive: ln T = −Σ L")],
         hints=["Take one slab: Σ = −ln T / L.", "With the 6 mm slab: L = 0.6 cm."],
         explanation=f"Σ ≈ {M.truth['sigma_matrix']:.2f} cm⁻¹: the <b>attenuation coefficient</b> of the rock. It belongs "
                     "to the material (what each kind of atom removes, times how many atoms per cm³): measuring Σ "
                     "tells what a region is made of.", title="Q3. Σ of the rock")
""")
    P.md(r"""
**Your own piece.** Now the piece of the Mars team itself, 2 mm thick along the beam: the transmission you made in
module 1, from your own images (if you did not do module 1, Maja's: 512 pixels, pinhole 1 cm). Check that its matrix
has the same $\Sigma$ as the slabs.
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
         ["ODIN's camera counts neutrons of many wavelengths, mostly longer than 1.8 Å, and the rock attenuates "
          "slower neutrons more: Σ measured on ODIN is the average of Σ(λ) over its spectrum.",
          "The piece is thicker on ODIN.",
          "ODIN's camera is less efficient.",
          "The matrix has changed since it was measured."],
         answer=0, why={1: "It is the same piece: 2 mm along the beam at 0°, and Σ is per cm anyway.",
                        2: "The efficiency of the camera divides out in T: the open beam has it too.",
                        3: "A rock 4.4 billion years old does not change in a few years."},
         explanation=f"Look at the two plots above: ODIN's camera sees neutrons of mean wavelength {t['lam_mean']:.1f} Å, "
                     "and Σ of the matrix grows with λ (slower neutrons stay longer near each nucleus: absorption grows "
                     "as λ, and hydrogen scatters slow neutrons more). Averaged over ODIN's spectrum, Σ is larger than "
                     "at 1.8 Å. A value of Σ always goes with its neutrons: compare values of the same beam. "
                     "<b>Ratios</b> between two materials change much less: the next modules compare a spot with the "
                     "matrix around it.",
         hints=["Move the slider of λ above: where is 1.8 Å, and where are most of ODIN's neutrons?"],
         title="Q5. Two values")
""")
    P.md(r"""
## 2. Where are the grains?

The camera adds up everything along the beam. Here is one slice of a piece (8 mm wide, 2 mm thick, seen from above)
with grains hidden in it, and what the camera measures through it. **Build a model of the slice**: click in the rock
to put a grain (choose first its kind: with water or without), drag it to move it, and size it with the mouse wheel
or the *Size* slider, until your model (blue line) follows what the camera measured (gray dots). Then **turn the
rock** (*Turn*, or the slider) and look again: does your model still fit at every angle?
""")
    P.code("M.kit.shadow_lab(M)")
    P.code(r"""
q.choice("**At θ = 0°.** You moved a grain toward the front or the back of the slice (its depth z). What happened to "
         "the profile your model gives at 0°?",
         ["Nothing: at 0° the beam crosses the whole depth, and the camera adds up everything along it.",
          "The peak moved on the camera.",
          "The peak got higher when the grain came closer to the camera.",
          "The peak got wider."],
         answer=0, why={1: "Move z at θ = 0° and watch: the peak stays where it is.",
                        2: "The beam is parallel: the distance to the camera does not change the shadow.",
                        3: "The width comes from the size of the grain, not from its depth."},
         explanation="One radiograph is a projection: it tells where a grain is across the beam, never where it is "
                     "along it.", hints=["At θ = 0°, move the slider z of one of your grains."],
         title="Q6. The depth is lost")
q.number("**One peak, how many grains?** At θ = 0°, how many grains are hidden behind the peak at x ≈ −1.2 mm? "
         "Turn the rock to find out.", value=2, tol=0,
         mistakes=[(1, "at 0° one grain fits; turn the rock: around 60° to 90° the peak splits")],
         hints=["Turn to θ = 90°: how many peaks come from that part of the slice?"],
         explanation="Two grains, one behind the other at 0°: one peak at 0°, two peaks once the rock is turned. "
                     "A radiograph cannot tell one grain from two in a row.", title="Q7. One peak")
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
         explanation=f"1 − e^(−{dS:.2f} × 0.03) = {100 * (1 - np.exp(-dS * 0.03)):.1f} %: a few %, about the noise of a "
                     "pixel. A grain that holds hydrogen is strong, but small: in a radiograph it is a faint shadow "
                     "among 2 mm of rock.", title="Q8. A faint shadow")
q.choice("Turn the rock from 0° to 180° and compare the profiles at 0° and at 180°. Why does a tomography with ODIN's "
         "parallel beam stop at 180°?",
         ["At 180° the camera sees the same lines through the rock, crossed the other way: the profile of 0°, mirrored.",
          "To save time: 360° would be better.",
          "The stage cannot turn further."],
         answer=0, why={1: "The second half would hold no new line: only more neutrons, as longer images would.",
                        2: "It can."},
         explanation="With parallel rays, p(θ + 180°, x′) = p(θ, −x′). An X-ray tube makes a cone: it needs 360°.",
         hints=["Set θ = 0, then θ = 180, and look at the measured profile."], title="Q9. Why 180°")
""")
    P.code(r"""
M.kit.maja("You just did what a <b>tomography</b> does (from the Greek <i>tomos</i>, a slice): turn the sample, take a "
           "radiograph at each angle, and find back what sits where. With hundreds of thousands of pixels the "
           "computer does it for you. Let's take one of the real piece.")
""")
    P.md(r"""
## 3. Your tomography

Maja's advice: the high-resolution setup, **30 images over 180°** (one every 6°) of **1200 s** each. The twin computes
them in a few minutes; the panel shows each image as it comes. Try another number of angles if you want: the rest of
the page uses your last tomography (at least 10 images).
""")
    P.measure(r"""
Card **Beam**: *Choppers* **natural (band-pass + T0)**, *Pinhole* **0.01**, *Shutter* **open**; card **Sample**:
*Stage x* **0**; card **Each measurement**: *Time* **1200** s, title "tomography"; card **Detector B · Camera**:
*Resolution* **high resolution (512 px, 27.5 µm)**, *Projections* **30**, then **Run the tomography**.
""", r"""
`tomography(t, step, title, pixels)`: one image of t seconds every `step` degrees from 0 to 180° (excluded).

```
move(choppers, 'natural', pinhole, 0.01, diffuser, 'in', shutter, 'open', stage_x, 0)
tomography(1200, 6, 'tomography', 512)
```
""")
    P.code(r"""
q.number(f"**The price.** {M.kit.N_TOMO} images of {M.kit.T_TOMO:g} s: how many **hours** of beam on ODIN (the turns "
         "of the stage take no beam)?",
         value=M.kit.N_TOMO * M.kit.T_TOMO / 3600, tol=0.05, rel=True, unit="h",
         mistakes=[(M.kit.N_TOMO * M.kit.T_TOMO / 60, "that is in minutes; divide by 60 again")],
         hints=["Images × seconds per image, then 3600 s in an hour."],
         explanation=f"{M.kit.N_TOMO * M.kit.T_TOMO / 3600:g} h of the {M.exp['proposal'].get('hours', 16)} h of your "
                     "proposal. Naver et al. took 1125 images of 4 min at ICON: 75 hours.", title="Q10. The price")
""")
    P.md(r"""
## 4. Follow a grain in the sinogram

Stack the profiles of one row of pixels, one line per angle: the **sinogram** of that height. A point of the slice at
$(x, z)$ is seen at $x' = x\cos\theta + z\sin\theta$: it draws a sine curve. **Move your point until its curve lies
on a bright trace**: you have found a grain, and where it sits in depth. *Small details only* removes the slow change
of the thick piece, so that the thin traces of the grains stand out.
""")
    P.code("SX, SZ, SY = M.kit.sino_tracer(M)")
    P.code(r"""
t = M.truth
q.numbers("**Your grain.** Follow the brightest thin trace at this height, from 0° to 180°. Where is its grain in the "
          "slice: across the piece (x) and in depth (z: front −, back +)?",
          [dict(label="x", value=t["x1"], tol=0.2, unit="mm"), dict(label="z", value=t["z1"], tol=0.2, unit="mm")],
          hints=["Move *Point x* until the curve starts on the trace at θ = 0°: there x′ = x.",
                 "At θ = 90°, x′ = z: move *Point z* until the curve meets the trace there."],
          explanation=f"x ≈ {t['x1']:.2f} mm: at θ = 0° the curve starts at x′ = x. z ≈ {t['z1']:.2f} mm: at 90° the "
                      "beam runs along x and the camera sees the depth. This is what one radiograph could never tell.",
          title="Q11. Your grain")
""")
    P.md(r"""
## 5. Rebuild the slice yourself

**The goal.** Your tomography is a pile of 30 shadows, one per angle. The Mars team wants a **map**: Σ at every point
of a slice of the piece, seen from above, to see where the grains are. Turning shadows into a map is the
**reconstruction**. In part 2 you did it by hand, guessing grains until the shadows fitted; in part 4, for one grain,
from its sine curve. Here you do it for every point at once, as tomography software does, in four steps:

1. **Smear the shadows back**: each shadow is sent back across the slice along the path of the neutrons, and they are
   added. Where the lines of all the angles cross, there is a grain.
2. **Sharpen**: the filter that turns the blurred sum into Σ.
3. **Fewer angles**: what you would lose by saving beam time.
4. **Find your grain**: click on it, and compare with what its sine curve told you.

Move the mouse over the slice to read x, z and Σ.
""")
    P.code("M.kit.backprojection_lab(M)")
    P.code(r"""
q.choice("**Without a filter**, with all the projections smeared back: what does the slice look like?",
         ["A blurred glow: each point becomes a star fading away from it, and the values are not Σ.",
          "Sharp, with Σ in cm⁻¹.", "Empty."],
         answer=0, why={1: "Choose *none* and compare with *ramp*: edges and values.",
                        2: "The piece is there, but blurred."},
         explanation="Back-projection puts each value along a whole line: a point gets the right sum, but so do its "
                     "neighbors, less and less with the distance (as 1/r).", title="Q12. Plain back-projection")
q.choice("What do the **ramp** and the **window** do?",
         ["The ramp removes the blur (sharp edges, Σ in cm⁻¹) but raises the noise; the window lowers the noise for a "
          "little sharpness.",
          "The ramp lowers the noise; the window sharpens.", "Both only change the colors."],
         answer=0, why={1: "The other way round: compare the noise printed for *ramp* and for the window.",
                        2: "Compare the values of Σ printed."},
         explanation="The ramp |k| gives back to the fine details the weight back-projection takes from them; the "
                     "finest details are mostly noise, which the window rolls off.", title="Q13. The filters")
q.choice("With **1 in 4** (about 8 angles over 180°), what happens?",
         ["Streaks cross the slice: too few directions to cancel each other; the small grains drown in them.",
          "Nothing changes.", "The slice gets sharper."],
         answer=0, why={1: "Look at the straight lines across the slice.",
                        2: "Sharpness comes from the pixels and the pinhole, not from the angles."},
         explanation="Each projection leaves a line across the slice; with few angles, the lines show. Fewer angles "
                     "save beam time but add artifacts.", title="Q14. Too few angles")
q.choice("Circles centered on the rotation axis appear in the slices. Where do they come from?",
         ["The open beam: its noise is the same in every projection, and a pixel always a little off, back-projected "
          "from every angle, draws a circle around the axis.",
          "The grains, which are round.", "The stage, which wobbles."],
         answer=0, why={1: "They are centered on the axis whatever the sample.",
                        2: "A wobble would blur, not draw circles."},
         explanation="Hence a long open beam (3000 s): its noise divides every image of the tomography.",
         title="Q15. The rings")
""")
    P.md(r"""
## 6. Look inside: a plan for the Mars team

Your whole tomography, filtered, slice by slice: a horizontal slice at the height you choose (seen from above), and a
vertical slice at the depth you choose. **Your mission**: the Mars team wants to cut out the grain you followed, without
wasting the rest of the meteorite. They need its position on the piece, in millimeters ($x$ across, 0 on the rotation
axis; $y$ the height, 0 at the middle of the field; $z$ the depth along the beam at 0°, from −1 mm, the face the beam
enters, to +1 mm, the back face), and how deep to drill. Find it with the cross, check it with *Measure Σ*, and read
its coordinates on the sliders.
""")
    P.code("M.kit.explorer_when_ready(M, measure=True)")
    P.code(r"""
t = M.truth
d_face = 1 - abs(t["z1"])
q.numbers("**The drilling plan.** Your grain: at which **height y** is it, and how deep (mm) must the drill go, from the "
          "face nearest to it, to reach its **center**? (each to one decimal)",
          [dict(label="y", value=t["y1"], tol=0.3, unit="mm", sig=2),
           dict(label="depth", value=d_face, tol=0.1, unit="mm", sig=2)],
          hints=["The horizontal slice is at the height of its slider: move it until the grain is brightest.",
                 "The piece is 2 mm thick, its faces at z = −1 and +1 mm: from the nearest face, depth = 1 − |z|."],
          explanation=f"y = {t['y1']:.2f} mm; z = {t['z1']:.2f} mm, so {d_face:.2f} mm under the "
                      f"{'back' if t['z1'] > 0 else 'front'} face (from the other one it would be {1 + abs(t['z1']):.2f} "
                      "mm). The tomogram places it to a few hundredths of a millimeter: the drill can aim at a region "
                      "of 0.3 mm.", title="Q16. The drilling plan")
q.choice("**Alone or not?** Move through the slices around your grain. The bright grains of the piece are:",
         ["Grouped in clusters: several small grains close together, and large regions with none.",
          "Spread evenly through the whole piece.",
          "Only one: your grain.",
          "Along the edges of the piece."],
         answer=0, why={1: "Move the height slider: are there bright grains everywhere?",
                        2: "Look around it: there are others, close by.",
                        3: "Look at the middle of the slices too."},
         explanation="The bright grains come in clusters, as Naver et al. found in the real meteorite: whatever makes "
                     "them bright is concentrated in a few places. Which of them hold hydrogen is the next step.",
         title="Q17. Alone or not?")
""")
    P.further("Three more questions: how many angles, the beam hardening of neutrons, and how precisely your grain is "
              "placed.", r"""
N = 8 / 0.0275
q.number("A rule of thumb: a tomography needs about (π/2) × N projections over 180°, N the number of pixels across the "
         "object. The piece is 8 mm wide and the pixels 27.5 µm. How many projections?",
         value=np.pi / 2 * N, tol=15,
         mistakes=[(N, "that is N; multiply by π/2"), (np.pi * N, "π × N: the rule is (π/2) × N")],
         hints=["N = width / pixel, both in mm."],
         explanation=f"N = {N:.0f}, × π/2 = {np.pi / 2 * N:.0f}. With 30 the middle of the slices is good, the edges "
                     "streaked: the trade between beam time and quality.", title="X1. How many angles?")
q.choice("For X-rays in a white beam, a thick sample hardens the beam (the soft photons are absorbed first). What "
         "happens to ODIN's neutrons (all the wavelengths from 1 to 9 Å, added by the camera) crossing the hydrated "
         "rock?",
         ["The long wavelengths are removed more: the mean wavelength goes down, the neutron analog of beam hardening.",
          "Nothing: neutrons are not absorbed.", "The short wavelengths are removed more, as for X-rays."],
         answer=0, why={1: "Hydrogen and many nuclei remove neutrons strongly: that is the contrast of this experiment.",
                        2: "For neutrons the cross-sections grow with the wavelength."},
         explanation="A Σ measured with the camera is an average over the spectrum, which changes with the thickness "
                     "crossed. ODIN can avoid it by selecting the wavelength (time of flight).",
         title="X2. Beam hardening, for neutrons")
q.choice("Your position comes from slices of 27.5 µm voxels, with a blur of 0.05 mm. How precisely is the center of a "
         "grain of 0.3 mm known?",
         ["Better than the blur: the center of a blurred spot is found from all its voxels, to a fraction of the blur "
          "(a few hundredths of a millimeter), as long as the spot stands well above the noise.",
          "Only to the size of the grain, 0.3 mm.",
          "Only to the blur of the standard setup, 0.17 mm.",
          "Exactly: a tomogram has no error."],
         answer=0, why={1: "The size of the grain limits what is drilled, not how well its center is known.",
                        2: "Your tomography was taken with the sharp setup.",
                        3: "Every measurement has an error: noise and blur."},
         explanation="A centroid averages over the many voxels of the spot: its error is about the blur divided by the "
                     "square root of the signal-to-noise. The blur limits the smallest grain that can be seen and the "
                     "value of Σ in it, much less the position of a large one.",
         hints=["What is the center of a blurred spot computed from?"], title="X3. How precise")
""")
