"""Module 3 of the meteorite: "The tomography" (her plan of 2026-12-09), the former parts 3 to 6 of module 2, with
the setup of the series (the student's of module 1, her decision of 2026-12-09: the same parameters in every module).
The student takes the tomography, follows a grain in the sinogram, rebuilds a slice projection by projection, and
looks inside to collect the bright spots of the piece as cards (her remark of 2026-12-11: the cards, not the
coordinates of one grain; the ratio of the brightest card, formerly Q1 of module 4, asked here). No code at any level. The tools are in kit.py."""


def make(P):
    P.code(r"""
M.kit.maja("One radiograph adds up the whole rock along the beam: it cannot say where a grain sits. Today you turn "
           "the rock, take a radiograph at every angle, and rebuild what is inside. At the end, the Mars team wants "
           "the <b>candidates</b>: the bright spots of the piece, where they are and how bright. They will drill one only "
           "if the next tests show that it holds water.")
""")
    P.md(r"""
## 1. Your tomography

The setup is [[m1: the one you chose in module 1 || Maja's, the one of the first radiograph]] (the same camera, pinhole, distance and exposure through the whole
series: the images of one experiment must be comparable). Maja's advice: **90 angles over 180°** (one every 2°). The
twin computes them in a few minutes, and shows each image as it comes, beside the rock seen from above as it turns
in the beam: watch the pink grain, and where its shadow falls on the scintillator. Try another number of angles if you
want: the rest of the page uses your last tomography (at least 10 images).
""")
    P.code("M.kit.tomography_room(M)")
    P.code(r"""
ts = M.kit.the_setup(M)["t"]
na = len(M.kit.ANGLES)
q.number(f"**The price.** {na} images of {ts:g} s: how many **hours** of beam on ODIN, not counting the time the "
         "stage takes to turn between the images?",
         value=na * ts / 3600, tol=0.05, rel=True, unit="h",
         mistakes=[(na * ts / 60, "that is in minutes; divide by 60 again")],
         hints=["Images × seconds per image, then 3600 s in an hour."],
         explanation=f"$t = N \\times t_\\text{{image}} = {na} \\times {ts:g}\\ \\text{{s}} = {na * ts:g}\\ \\text{{s}}$ = {na * ts / 3600:.2g} h of the {M.exp['proposal'].get('hours', 24)} h of your proposal. Naver et "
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
    P.code("M.kit.maja(\"Your turn: choose a height, then hunt for a bright sine curve. When your point lies on it, you know where the grain sits in the slice, depth included, which no single radiograph could tell you.\")")
    P.code("ST = M.kit.sino_tracer(M)")
    P.code(r"""
t = M.truth
q.numbers(f"**Your grain.** At the height **y = {t['y1']:.2f} mm** (the dashed line on the radiograph), follow the "
          "brightest thin trace of the sinogram, from 0° to 180°. Where is its grain in the slice: across the piece (x) "
          "and in depth (z: front −, back +)?",
          [dict(label="x", value=t["x1"], tol=0.2, unit="mm"), dict(label="z", value=t["z1"], tol=0.2, unit="mm")],
          calc=False, hints=["Move *Point x* until the curve starts on the trace at θ = 0°: there x′ = x.",
                 "At θ = 90°, x′ = z: move *Point z* until the curve meets the trace there."],
          explanation=f"x ≈ {t['x1']:.2f} mm: at θ = 0° the curve starts at x′ = x. z ≈ {t['z1']:.2f} mm: at 90° the "
                      "beam runs along x and the camera sees the depth. This is what one radiograph could never tell.",
          title="Q2. Your grain")
""")
    P.md(r"""
## 3. Rebuild the slice yourself

The Mars team wants a **map** of the slice, Σ at every point, not shadows. Turning the shadows into a map is the
**reconstruction**: here you do it for every point at once, as tomography software does.

**The idea.** A bump in a shadow says only "something stops neutrons along this line of the beam", not how deep. So
the value of the shadow is copied along the whole line the neutrons followed, across the slice: one shadow becomes a
**band** across the slice. This is **spreading the shadow back**, or **back-projection**. Do it for the shadows of
every angle and add the bands: they cross where the grain is. Spread back as they are, they leave a glow, a **halo**,
around every point; a **filter** applied to each shadow before it is spread back removes it. The three tabs, in
order:

1. **From shadows to a slice**: one small grain; spread its shadows back one by one, find where the bands cross, and
   measure the halo around it with a probe; then do it again with the filter, and watch the halo go;
2. **The filters, on a slice**: a test slice rebuilt with each filter, its grain and the noise of its rock measured
   (what the ramp and the window do); and what an open beam with one bad pixel does to the slice;
3. **Your slice**: rebuild the slice of your own tomography (fewer angles, filters, click on your grain).
""")
    P.code("M.kit.maja(\"This is the step the software usually hides. Go through the tabs in order: the first two show why the shadows must be filtered, the last one is your own slice. Questions Q3 to Q6 follow the tabs.\")")
    P.code("M.kit.reconstruction_tabs(M)")
    P.code(r"""
q.choice("**Without a filter**, with all the shadows spread back: what does the slice look like?",
         ["A blurred glow: each point spreads into a star, and the values are not Σ.",
          "Sharp, with Σ in cm⁻¹: each shadow goes back exactly where it came from.",
          "Empty: the shadows spread back from opposite sides cancel each other."],
         answer=0, why={1: "Choose *none* and compare with *ramp*: edges and values.",
                        2: "The piece is there, but blurred."},
         explanation="Each point becomes a star fading away from it. Back-projection puts each value along a whole line: a point gets the right sum, but so do its "
                     "neighbors, less and less with the distance (as 1/r).", title="Q3. Plain back-projection")
q.choice("What do the **ramp** and the **window** do?",
         ["The ramp removes the blur but raises the noise; the window lowers the noise for a little sharpness.",
          "The ramp lowers the noise but blurs the edges; the window then sharpens the edges again.",
          "Both only change the colors of the slice: the values of Σ stay the same."],
         answer=0, why={1: "The other way round: compare the noise printed for *ramp* and for the window.",
                        2: "Compare the values of Σ printed."},
         explanation="With the ramp the edges are sharp and the values are Σ in cm⁻¹. The ramp |k| gives back to the fine details the weight back-projection takes from them; the "
                     "finest details are mostly noise, which the window rolls off.", title="Q4. The filters")
q.choice("With **1 in 9** (10 angles over 180°), what happens?",
         ["Streaks cross the slice: too few directions to cancel each other.",
          "Nothing changes: 10 directions are enough to rebuild the slice.",
          "The slice gets sharper: fewer images add up fewer blurs."],
         answer=0, why={1: "Look at the straight lines across the slice.",
                        2: "Sharpness comes from the pixels and the pinhole, not from the angles."},
         explanation="Each projection leaves a line across the slice; with few angles, the lines show, and the small "
                     "grains drown in them. Fewer angles "
                     "save beam time but add artifacts.", title="Q5. Too few angles")
q.choice("Arcs of circles centered on the rotation axis appear in your slices. Where do they come from? (Tab 2, *Open "
         "beam*.)",
         ["From the open beam: a pixel a little off, in every image.",
          "From the grains: they are round, and leave round marks around them.",
          "From the stage: it wobbles a little as it turns, so each image is shifted.",
          "From the counting noise of each image."],
         answer=0, why={1: "The arcs are centered on the rotation axis, wherever the grains are.",
                        2: "A wobble would blur the slice, not draw arcs.",
                        3: "The counting noise is new in every image: it averages out and speckles the slice (tab 2, "
                           "*Counting noise*), it draws no arc."},
         explanation="Every image of the tomography is divided by the same open beam. A pixel of the open beam a little "
                     "off makes one column of the camera a little off at every angle; spread back from all the angles, "
                     "that column draws an arc around the axis. An error that is the same in every image does not "
                     "average out: hence a long open beam, so that its own noise is small (Maja counts it at least as "
                     "long as one image of the tomography).",
         title="Q6. The rings")
""")
    P.md(r"""
## 4. Look inside: the bright spots

Your whole tomography, filtered, slice by slice. A slice is made of **voxels** (volume pixels): small cubes, here
as wide as your pixels, each holding one value of $\Sigma$. You see a horizontal slice at the height you choose (seen
from above), and a vertical slice at the depth you choose. The coordinates of the cross are under the slices ($x$
across, 0 on the rotation axis; $y$ the height, 0 at the middle of the field; $z$ the depth along the beam at 0°, from
−1 mm, the face the beam enters, to +1 mm, the back face).

**Your mission**: the Mars team wants the **candidates**, the bright spots of the piece, each with its position and
how bright it is (bright is not yet water: that is the next module). Collect them as **cards**: drag the cross onto a
spot (drag it up and down on the vertical slice, right, to find the height where it is brightest) and press
**＋ Keep as a card**. A card measures the mean $\Sigma$ in a small ball (0.06 mm radius) around the cross, and
$\Sigma$ of the matrix around it (0.4 to 0.6 mm away, the median: the other grains do not count). Their **ratio**
compares the spot with the matrix, almost independently of the spectrum of the beam (module 2). Keep 4 to 6 cards:
start with the grain you followed in part 2 (the dashed pink ring, where the cross starts), then other bright spots, a
faintly bright one, a dark one. A click on a card brings the cross back to it.
""")
    P.code("M.kit.maja(\"We need the <b>candidates</b>: every bright spot of the piece, where it is and how bright. Keep each one as a card; whether it is water, we will ask you next.\", \"The Mars team\")")
    P.code("M.kit.explorer_when_ready(M, measure=True, mark=\"grain\", cards=True)")
    P.code(r"""
t = M.truth
q.choice("**Alone or not?** Move through the slices around your grain. The bright grains of the piece are:",
         ["Grouped in clusters: several small grains close together, and large regions with none.",
          "Spread evenly through the whole piece: a few grains in every part of it.",
          "Only one: your grain.",
          "Along the edges of the piece: where the rock was in contact with the air."],
         answer=0, why={1: "Drag the cross up and down on the vertical slice: are there bright grains everywhere?",
                        2: "Look around it: there are others, close by.",
                        3: "Look at the middle of the slices too."},
         explanation="The bright grains come in clusters, as Naver et al. found in the real meteorite: whatever makes "
                     "them bright is concentrated in a few places. Which of them hold hydrogen is the next step.",
         title="Q7. Alone or not?")
lo, hi = 2.5, 1.05 * t["ratio_true"]
q.number("**The ratio** Σ(grain) / Σ(matrix) of your brightest card (one decimal):",
         calc=False, value=t["ratio_true"], accept=(lo, hi),
         hints=["Put the cross on the brightest voxels of the largest grain (the cross starts at its height), then "
                "keep it as a card: the card prints the ratio."],
         explanation=f"Between about {lo:.1f} and {t['ratio_true']:.1f}: the true ratio of the largest H-rich region is "
                     f"Σ_grain / Σ_matrix = {t['sigma_h1']:.2f} / {t['sigma_matrix']:.2f} = {t['ratio_true']:.1f} in "
                     f"ODIN's beam ({t['icon_h1']:.1f} / {t['icon_matrix']:.2f} = {t['ratio_icon']:.1f} at ICON); you measure less, "
                     "and module 4 tells why.", title="Q8. The ratio")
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
         ["The long wavelengths are removed more: the mean wavelength goes down.",
          "Nothing: neutrons are not absorbed, so the spectrum stays the same.",
          "The short wavelengths are removed more, as for X-rays: the beam hardens."],
         answer=0, why={1: "Hydrogen and many nuclei remove neutrons strongly: that is the contrast of this experiment.",
                        2: "For neutrons the cross-sections grow with the wavelength."},
         explanation="The mean wavelength goes down: the neutron analog of beam hardening. A Σ measured with the camera is an average over the spectrum, which changes with the thickness "
                     "crossed. ODIN can avoid it by selecting the wavelength (time of flight).",
         title="X2. Beam hardening, for neutrons")
M.md(f"**Before X3.** Your slices are made of voxels {1000 * px_mm:.1f} µm wide: a grain of 0.3 mm spans about "
     f"{0.3 / px_mm:.0f} of them across. The blur (about 0.05 mm) softens its edges over a few voxels. The position of "
     "the grain is not read from one voxel: its **center** is computed from all the voxels of the spot, each counted "
     "as much as it is bright, like a center of mass. Each voxel also carries some noise.")
q.choice(f"Your position comes from slices of {1000 * px_mm:.1f} µm voxels, with a blur of about 0.05 mm. How "
         "precisely is the center of a grain of 0.3 mm known?",
         ["Better than the blur: to a few hundredths of a millimeter, from all the voxels of the spot.",
          "Only to the size of the grain, 0.3 mm: its center can be anywhere inside it.",
          "Only to the blur of the first quick image of module 1, 0.17 mm, the coarsest setup.",
          "Exactly: a tomogram has no error."],
         answer=0, why={1: "The size of the grain limits what is drilled, not how well its center is known.",
                        2: "Your tomography was taken with your sharp setup of module 1.",
                        3: "Every measurement has an error: noise and blur."},
         explanation="The center of a blurred spot is found from all its voxels, to a fraction of the blur, as long as "
                     "the spot stands well above the noise. A centroid averages over the many voxels of the spot: its error is about the blur divided by the "
                     "square root of the signal-to-noise. The blur limits the smallest grain that can be seen and the "
                     "value of Σ in it, much less the position of a large one.",
         hints=["What is the center of a blurred spot computed from?"], title="X3. How precise")
""")
