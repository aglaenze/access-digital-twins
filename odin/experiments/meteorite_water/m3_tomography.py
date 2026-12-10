"""Module 3 of the meteorite: "The tomography" (her plan of 2026-12-09), the former parts 3 to 6 of module 2, with
the setup of the series (the student's of module 1, her decision of 2026-12-09: the same parameters in every module).
The student takes the tomography, follows a grain in the sinogram, rebuilds a slice projection by projection, and
looks inside to give the Mars team a drilling plan. No code at any level. The tools are in kit.py."""


def make(P):
    P.code(r"""
M.kit.maja("One radiograph adds up the whole rock along the beam: it cannot say where a grain sits. Today you turn "
           "the rock, take a radiograph at every angle, and rebuild what is inside. At the end, the Mars team wants "
           "a <b>drilling plan</b>: where to drill to reach the grain, without wasting the meteorite.")
""")
    P.md(r"""
## 1. Your tomography

The setup is the one you chose in module 1 (the same camera, pinhole, distance and exposure through the whole
series: the images of one experiment must be comparable). Maja's advice: **30 angles over 180°** (one every 6°). The
twin computes them in a few minutes, and shows each image as it comes. Try another number of angles if you want: the
rest of the page uses your last tomography (at least 10 images).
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

**One slice at a time.** Your camera has rows of pixels, one above the other. Each row sees one horizontal **slice** of
the rock, always the same while the rock turns about its vertical axis. So you can work slice by slice: choose one row
of the camera, at one height $y$, and forget the others.

**What one row records at one angle.** Look at the drawing below, the slice seen from above. The neutrons cross the
slice from the source (below) to the camera (above). Along each line, the rock stops some of them: the row of the
camera gives a **profile**, how much is stopped at each place $x'$ on the camera ($-\ln T$, high where many neutrons are
stopped). A grain that stops more than the rock makes a small bump in the profile, right above the grain (a).

**Turn the rock, and the bump moves.** At another angle the grain is somewhere else in front of the camera: in (b), at
45°, its bump has moved; in (c), at 90°, the beam runs along $x$ and the bump tells the **depth** $z$ of the grain. A
point of the slice at $(x, z)$ casts its shadow at

$$x' = x\cos\theta + z\sin\theta .$$

**Stack the profiles, one line per angle: that is the sinogram** (d). Across: the place $x'$ on the camera; up: the
angle $\theta$. The rock fills a wide band; each grain draws a thin bright **sine curve** (hence the name). Where the
curve starts at 0° tells $x$; where it is at 90° tells $z$.
""")
    P.figure("meteorite_sinogram.png", "How a sinogram is made: one slice seen from above at 0°, 45° and 90° (a–c), "
             "and the profiles of the camera stacked, one line per angle (d).")
    P.md(r"""
**Now with your tomography.** Below, the sinogram of your own images at the height of your choice. Take the point on
the right with the mouse and move it in the slice (or use the sliders *Point x* and *Point z*): its sine curve is
drawn dashed on the sinogram. **When the curve lies on a bright trace, you have found a grain, and where it sits in
depth.** *Small details only* removes the slow change of the thick piece, so that the thin traces of the grains stand
out.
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
          title="Q2. Your grain")
""")
    P.md(r"""
## 3. Rebuild the slice yourself

**The goal.** Your tomography is a pile of shadows, one per angle. The Mars team wants a **map**: Σ at every point
of a slice of the piece, seen from above, to see where the grains are. Turning shadows into a map is the
**reconstruction**. In module 2 you did it by hand, guessing grains until the shadows fitted; in part 2, for one grain,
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
         ["The open beam: its noise is the same in every projection, and a pixel always a little off, back-projected "
          "from every angle, draws a circle around the axis.",
          "The grains, which are round.", "The stage, which wobbles."],
         answer=0, why={1: "They are centered on the axis whatever the sample.",
                        2: "A wobble would blur, not draw circles."},
         explanation="Hence a long open beam: its noise divides every image of the tomography (Maja counts it at least as long as one projection).",
         title="Q6. The rings")
""")
    P.md(r"""
## 4. Look inside: a plan for the Mars team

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
                      "of 0.3 mm.", title="Q7. The drilling plan")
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
         title="Q8. Alone or not?")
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
