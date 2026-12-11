"""Module 3 of the meteorite: "The tomography" (her plan of 2026-12-09), the former parts 3 to 6 of module 2, with
the setup of the series (the student's of module 1, her decision of 2026-12-09: the same parameters in every module).
The student takes the tomography, follows a grain in the sinogram, rebuilds a slice projection by projection, and
looks inside to give the Mars team a target (drilled only if it proves to hold water). No code at any level. The tools are in kit.py."""


def make(P):
    P.code(r"""
M.kit.maja("One radiograph adds up the whole rock along the beam: it cannot say where a grain sits. Today you turn "
           "the rock, take a radiograph at every angle, and rebuild what is inside. At the end, the Mars team wants "
           "the exact position of your grain: a <b>target</b>. They will drill there only if the next tests show that "
           "it holds water.")
""")
    P.md(r"""
## 1. Your tomography

The setup is [[m1: the one you chose in module 1 || Maja's, the one of the first radiograph]] (the same camera, pinhole, distance and exposure through the whole
series: the images of one experiment must be comparable). Maja's advice: **30 angles over 180°** (one every 6°). The
twin computes them in a few minutes, and shows each image as it comes, beside the rock seen from above as it turns
in the beam: watch the pink grain, and where its shadow falls on the scintillator. Try another number of angles if you
want: the rest of the page uses your last tomography (at least 10 images).
""")
    P.code("M.kit.tomography_room(M)")
    P.code(r"""
ts = M.kit.the_setup(M)["t"]
q.number(f"**The price.** 30 images of {ts:g} s: how many **hours** of beam on ODIN, not counting the time the "
         "stage takes to turn between the images?",
         value=30 * ts / 3600, tol=0.05, rel=True, unit="h",
         mistakes=[(30 * ts / 60, "that is in minutes; divide by 60 again")],
         hints=["Images × seconds per image, then 3600 s in an hour."],
         explanation=f"{30 * ts / 3600:.2g} h of the {M.exp['proposal'].get('hours', 16)} h of your proposal. Naver et "
                     "al. took 1125 images of 4 min at ICON: 75 hours.", title="Q1. The price")
""")
    P.md(r"""
## 2. Follow a grain in the sinogram

Each row of the camera always sees the same horizontal **slice** of the rock while it turns: work one slice at a time.
At each angle the row gives a **profile** of what the rock stops ($-\ln T$); a grain makes a small bump (a). Turn the
rock and the bump moves (b, c): a point at $(x, z)$ casts its shadow at $x' = x\cos\theta + z\sin\theta$. Stack the
profiles, one line per angle: that is the **sinogram** (d), where each grain draws a sine curve.
""")
    P.figure("meteorite_sinogram.png", "How a sinogram is made: one slice seen from above at 0°, 45° and 90° (a–c), "
             "and the profiles of the camera stacked, one line per angle (d).")
    P.md(r"""
**Your sinogram.** Drag the yellow line to choose a height: the sinogram follows. Then drag the point in the slice:
its sine curve is drawn on the sinogram. The rock has many grains, at many heights: Q2 asks about one of them, at the
height of the dashed line (*↺ Height of Q2* brings you back to it).
**When it lies on a bright trace, you have found a grain, and its depth.** *Small details only* removes the slow
change across the piece.
""")
    P.code("ST = M.kit.sino_tracer(M)")
    P.code(r"""
t = M.truth
q.numbers(f"**Your grain.** At the height **y = {t['y1']:.2f} mm** (the dashed line on the radiograph), follow the "
          "brightest thin trace of the sinogram, from 0° to 180°. Where is its grain in the slice: across the piece (x) "
          "and in depth (z: front −, back +)?",
          [dict(label="x", value=t["x1"], tol=0.2, unit="mm"), dict(label="z", value=t["z1"], tol=0.2, unit="mm")],
          hints=["Move *Point x* until the curve starts on the trace at θ = 0°: there x′ = x.",
                 "At θ = 90°, x′ = z: move *Point z* until the curve meets the trace there."],
          explanation=f"x ≈ {t['x1']:.2f} mm: at θ = 0° the curve starts at x′ = x. z ≈ {t['z1']:.2f} mm: at 90° the "
                      "beam runs along x and the camera sees the depth. This is what one radiograph could never tell.",
          title="Q2. Your grain")
""")
    P.md(r"""
## 3. Rebuild the slice yourself

The Mars team wants a **map** of the slice, Σ at every point, not shadows. Turning the shadows into a map is the
**reconstruction**: here you do it for every point at once, as tomography software does.

**Step 1 · Send the shadows back.** A bump in a shadow says only "something along this line of the beam". So each
shadow is sent back across the slice along the path of the neutrons, and the shadows are added: the bands cross where
the grain is.
""")
    P.figure("meteorite_backproj.png", "Sending the shadows back: one band per shadow; where they cross, the grain.")
    P.md(r"""
**Step 2 · Sharpen.** Before it is sent back, each shadow can go through a **filter**: the *ramp* adds negative dips
beside every edge (below); the *window* softens the ramp at the finest scale. In the lab, try them and watch the
slice.
""")
    P.figure("meteorite_filters.png", "One shadow, before and after the ramp filter.")
    P.md(r"""
**Step 3 · Fewer angles**: what you lose by saving beam time. **Step 4 · Find your grain**: click on it.
Move the mouse over the slice to read x, z and Σ.
""")
    P.code("M.kit.backprojection_lab(M)")
    P.code(r"""
q.choice("**Without a filter**, with all the shadows sent back: what does the slice look like?",
         ["A blurred glow: each point becomes a star fading away from it, and the values are not Σ.",
          "Sharp, with Σ in cm⁻¹.", "Empty."],
         answer=0, why={1: "Choose *none* and compare with *ramp*: edges and values.",
                        2: "The piece is there, but blurred."},
         explanation="Back-projection puts each value along a whole line: a point gets the right sum, but so do its "
                     "neighbors, less and less with the distance (as 1/r).", title="Q3. Plain back-projection")
q.choice("What do the **ramp** and the **window** do?",
         ["The ramp removes the blur (sharp edges, Σ in cm⁻¹) but raises the noise; the window lowers the noise for a "
          "little sharpness.",
          "The ramp lowers the noise; the window sharpens.", "Both only change the colors."],
         answer=0, why={1: "The other way round: compare the noise printed for *ramp* and for the window.",
                        2: "Compare the values of Σ printed."},
         explanation="The ramp |k| gives back to the fine details the weight back-projection takes from them; the "
                     "finest details are mostly noise, which the window rolls off.", title="Q4. The filters")
q.choice("With **1 in 4** (about 8 angles over 180°), what happens?",
         ["Streaks cross the slice: too few directions to cancel each other; the small grains drown in them.",
          "Nothing changes.", "The slice gets sharper."],
         answer=0, why={1: "Look at the straight lines across the slice.",
                        2: "Sharpness comes from the pixels and the pinhole, not from the angles."},
         explanation="Each projection leaves a line across the slice; with few angles, the lines show. Fewer angles "
                     "save beam time but add artifacts.", title="Q5. Too few angles")
q.choice("Circles centered on the rotation axis appear in the slices. Where do they come from?",
         ["From the open beam. Each of its pixels has its own small counting error, and every image of the tomography "
          "is divided by this same open beam: one column of the camera is then a little too bright (or too dark) at "
          "every angle. Sent back from all the angles, that column draws a circle around the axis.",
          "From the grains, which are round.",
          "From the stage, which wobbles as it turns."],
         answer=0, why={1: "The circles are centered on the rotation axis, wherever the grains are.",
                        2: "A wobble would blur the slice, not draw circles."},
         explanation="An error that is the same in every image does not average out: it comes back at every angle. "
                     "Hence a long open beam, so that its own noise is small: Maja counts it at least as long as one "
                     "image of the tomography.",
         title="Q6. The rings")
""")
    P.md(r"""
## 4. Look inside: a target for the Mars team

Your whole tomography, filtered, slice by slice. A slice is made of **voxels** (volume pixels): small cubes, here
as wide as your pixels, each holding one value of $\Sigma$. You see a horizontal slice at the height you choose (seen from above), and a
vertical slice at the depth you choose. **Your mission**: the Mars team wants the exact position of **the grain you
followed in part 2**, ready for the drill if it proves to hold water (bright is not yet water: that is the next
module). The dashed pink ring marks it, where your sine curve put it, and
the cross starts there. Many points are bright: stay on yours. Drag the cross up and down on the vertical slice
(right) to find the height where it is brightest, check it with *Measure Σ*, and read its coordinates under the
slices ($x$ across, 0 on the rotation axis; $y$ the height, 0 at the middle of the field; $z$ the depth along the beam
at 0°, from −1 mm, the face the beam enters, to +1 mm, the back face).
""")
    P.code("M.kit.explorer_when_ready(M, measure=True, mark=\"grain\", cards=True)")
    P.code(r"""
t = M.truth
d_face = 1 - abs(t["z1"])
q.numbers("**The target.** Where exactly is your grain in the piece? Give the three coordinates of its "
          "**center** (mm, each to one decimal).",
          [dict(label="x", value=t["x1"], tol=0.15, unit="mm", sig=2),
           dict(label="y", value=t["y1"], tol=0.3, unit="mm", sig=2),
           dict(label="z", value=t["z1"], tol=0.15, unit="mm", sig=2)],
          hints=["Stay on the pink ring: drag the cross up and down on the vertical slice until the grain is brightest.",
                 "Read x, y and z in the cards under the slices."],
          explanation=f"x = {t['x1']:.2f}, y = {t['y1']:.2f}, z = {t['z1']:.2f} mm. The piece is 2 mm thick, its faces at "
                      f"z = −1 and +1 mm: if it is water, the drill enters the {'back' if t['z1'] > 0 else 'front'} face, the nearest, "
                      f"and goes {d_face:.2f} mm deep (1 − |z|). The tomogram places the grain to a few hundredths of a "
                      "millimeter: the drill can aim at a region of 0.3 mm.", title="Q7. The target")
q.choice("**Alone or not?** Move through the slices around your grain. The bright grains of the piece are:",
         ["Grouped in clusters: several small grains close together, and large regions with none.",
          "Spread evenly through the whole piece.",
          "Only one: your grain.",
          "Along the edges of the piece."],
         answer=0, why={1: "Drag the cross up and down on the vertical slice: are there bright grains everywhere?",
                        2: "Look around it: there are others, close by.",
                        3: "Look at the middle of the slices too."},
         explanation="The bright grains come in clusters, as Naver et al. found in the real meteorite: whatever makes "
                     "them bright is concentrated in a few places. Which of them hold hydrogen is the next step.",
         title="Q8. Alone or not?")
""")
    P.md(r"""
### Your other bright spots

Your grain is not alone: many points of the slices are bright. Collect them as **cards**, in the panel above: drag the
cross onto a spot and press **＋ Keep as a card**. It measures the mean $\Sigma$ in a small ball (0.06 mm radius) around
the cross, and $\Sigma$ of the matrix around it (0.4 to 0.6 mm away, the median: the other grains do not count). Their
**ratio** compares the spot with the matrix, almost independently of the spectrum of the beam (module 2). Keep 4 to 6
cards: your grain, other bright spots, a faintly bright one, a dark one. A click on a card brings the cross back to
it. Which of them hold water is the next question.
""")


    P.further("Three more questions: how many angles, the beam hardening of neutrons, and how precisely your grain is "
              "placed.", r"""
px_mm = 14.08 / M.kit.the_setup(M)["px"]
N = 8 / px_mm
q.number("A rule of thumb: a tomography needs about (π/2) × N projections over 180°, N the number of pixels across the "
         f"object. The piece is 8 mm wide and your pixels {1000 * px_mm:.1f} µm. How many projections?",
         value=np.pi / 2 * N, tol=15,
         mistakes=[(N, "that is N; multiply by π/2"), (np.pi * N, "π × N: the rule is (π/2) × N")],
         hints=["N = width / pixel, both in mm."],
         explanation=f"N = {N:.0f}, × π/2 = {np.pi / 2 * N:.0f}. With 30 the middle of the slices is good, the edges "
                     "streaked: the trade between beam time and quality.", title="X1. How many angles?")
M.kit.hardening_data(M)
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
M.md(f"**Before X3.** Your slices are made of voxels {1000 * px_mm:.1f} µm wide: a grain of 0.3 mm spans about "
     f"{0.3 / px_mm:.0f} of them across. The blur (about 0.05 mm) softens its edges over a few voxels. The position of "
     "the grain is not read from one voxel: its **center** is computed from all the voxels of the spot, each counted "
     "as much as it is bright, like a center of mass. Each voxel also carries some noise.")
q.choice(f"Your position comes from slices of {1000 * px_mm:.1f} µm voxels, with a blur of about 0.05 mm. How "
         "precisely is the center of a grain of 0.3 mm known?",
         ["Better than the blur: the center of a blurred spot is found from all its voxels, to a fraction of the blur "
          "(a few hundredths of a millimeter), as long as the spot stands well above the noise.",
          "Only to the size of the grain, 0.3 mm.",
          "Only to the blur of the first quick image of module 1, 0.17 mm.",
          "Exactly: a tomogram has no error."],
         answer=0, why={1: "The size of the grain limits what is drilled, not how well its center is known.",
                        2: "Your tomography was taken with your sharp setup of module 1.",
                        3: "Every measurement has an error: noise and blur."},
         explanation="A centroid averages over the many voxels of the spot: its error is about the blur divided by the "
                     "square root of the signal-to-noise. The blur limits the smallest grain that can be seen and the "
                     "value of Σ in it, much less the position of a large one.",
         hints=["What is the center of a blurred spot computed from?"], title="X3. How precise")
""")
