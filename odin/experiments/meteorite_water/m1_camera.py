"""Module 1 of the meteorite: "Build your camera", her plan of 2026-12-08 (REPONSES §21.1):
1. why neutrons and not X-rays (the choice of ODIN is made: what would each beam show?);
2. the setup: Maja says what to control (blur, pixel, noise, room to turn) and where its limits come from (the size
   and contrast of the grains, from the paper and a first quick image); the student turns them into numbers, finds
   how the pinhole blurs from a drawing (no formula given), then reaches them in the control room;
3. the images: he counts each one himself (control room: shutter, rock in or out, angle, pinhole, distance, camera,
   exposure) and watches it fill; the files are per proton charge in the reduction (said why);
4. the transmission: from one image alone? then he combines his images in the image calculator until he finds
   T = (S − D) / (O − D), Maja guiding him; then the same from the reduction, with a probe;
5. conclusion: T of the rock, of the dark grains, can we tell what they are, and how to know (he finds that turning
   the rock is needed: the tomography of module 2), and Going further.
The sample is mounted at the top of the page (module_page: Sample mounting), before every module.
The tools are in kit.py ("module 1: her plan of 2026-12-08")."""


def make(P):
    P.md(r"""
## 1. Why neutrons?

You are at ESS, on ODIN, with a piece of the Martian meteorite NWA 7034. The Mars team wants to know where its
**water** is: hydrogen bound in some of its grains. They could have put the rock in the X-ray scanner of their own
lab, for free, tomorrow. They asked for neutrons instead. **Why?** Guess first, then look at the numbers.
""")
    P.code("M.kit.beams_guess(M)")
    P.code(r"""
q.choice("**So, why ODIN?** What would the X-ray scanner of the lab show of this rock, and what does ODIN show?",
         ["X-rays would show mostly the iron-rich grains, and hardly the hydrogen; neutrons show where the hydrogen "
          "is, so where the water is.",
          "X-rays cannot cross a rock; neutrons can.",
          "Neutrons give sharper images than X-rays.",
          "Both show the same: neutrons are only a matter of habit."],
         answer=0,
         why={1: "X-rays cross a 2 mm rock easily (that is how medical scans and lab scanners work).",
              2: "Not at all: lab X-ray scanners reach a few micrometers, ODIN tens of micrometers. Neutrons are chosen "
                 "for what they see, not for sharpness.",
              3: "Look at the two charts: the atom that stops each beam the most is not the same."},
         explanation="X-rays see the electrons, so the heavy atoms (iron); neutrons see the nuclei, and hydrogen "
                     "stops them more than any other atom of the rock. The water of a rock is what neutrons are best "
                     "at finding.",
         title="Q1. Why ODIN?")
""")
    P.md(r"""
## 2. Prepare the setup

### What to control
""")
    P.code(r"""
M.kit.maja("Let's agree on what the image must do. In the paper of Naver <i>et al.</i>, the grains that hold water are "
           "0.1 to 0.4 mm across: we aim at <b>grains of 0.15 mm</b>. On my quick image of last night they are only "
           "<b>3 % darker</b> than the rock. Three things decide if we see them: the <b>blur</b>, the <b>pixel</b> and "
           "the <b>noise</b>. Move the sliders: how bad can each one get before the grains vanish?")
M.kit.criteria_lab(M)
""")
    P.code(r"""
q.choice("**Your limits.** What camera do we need to see grains of 150 µm, 3 % darker than the rock?",
         ["Blur at most 75 µm, pixels at most 75 µm, noise over a grain at most 0.6 %.",
          "Blur at most 150 µm, pixels at most 150 µm, noise over a grain at most 3 %.",
          "Blur at most 75 µm, pixels at most 150 µm, noise over a grain at most 3 %.",
          "Blur at most 300 µm, pixels at most 75 µm, noise over a grain at most 15 %."],
         answer=0,
         why={1: "Set these values in the sliders: is a grain still a clear dark spot? A grain must cover at least two "
                 "pixels, the blur must not spread it beyond half its size, and a 3 % contrast drowns in a 3 % noise.",
              2: "One pixel per grain, and a noise as large as the contrast: try it with the sliders.",
              3: "Try it with the sliders: the grains are gone."},
         explanation="Half a grain of blur (75 µm), two pixels across a grain (75 µm each), and a noise five times "
                     "smaller than the contrast (3 % ÷ 5 = 0.6 %, the Rose criterion of imaging). In a real "
                     "experiment the limits come from what is known before the beamtime: the size of the objects to "
                     "see (here the paper), their contrast (a first quick image, or the attenuation of their "
                     "materials) and these rules of thumb of imaging. A fourth limit: the rock must keep room to turn "
                     "without touching the scintillator.",
         hints=["Put each slider at the value of an answer and look at the grains."], title="Q2. Your limits")
""")
    P.md(r"""
### How does the pinhole blur?

The beam comes through a hole of size $D$ (the **pinhole**), $L$ = 10.5 m before the rock; the scintillator, which
turns neutrons into light for the camera, is at a distance $l$ behind the rock. Play with the drawing and find out
how the size of the spot depends on $D$ and $l$.
""")
    P.code("M.kit.blur_drawing(M, formula=False)")
    P.code(r"""
q.choice("**The rule.** Which formula gives the size of the spot made by the pinhole?",
         ["l · D / L", "D · L / l", "l / D", "D, whatever l"],
         answer=0,
         why={1: "Try it on your table: when l doubles, does the spot double or halve?",
              2: "Try it on your table: when D doubles, does the spot double or halve?",
              3: "Your table: with the same D, does the spot change with l?"},
         explanation="Similar triangles: the cone of neutrons that reaches a point of the rock opens over D across "
                     "L, so at a distance l behind the rock it is l · D / L wide. A smaller pinhole and a scintillator "
                     "closer to the rock make it sharper.", hints=["Double D, then double l, and compare the spots."],
         title="Q3. The rule of the pinhole")
""")
    P.md(r"""
## 3. The control room

This is your instrument. **Beam time is precious**: neutron instruments receive two to three times more proposals
than they can accept, and the Mars team has a few days of beam for all its measurements (the tomography of the next
module alone takes 10 hours). So the
goal is not only to meet the criteria, but to meet them **with the shortest beam time possible**: every minute you
save is a minute for another measurement. Set the **pinhole**, the **distance** $l$ and the **camera**, watch the
beamline and the gauges, until the gauges are green, and keep an eye on the gauge *Beam time*. Then take your images: choose what is in the beam (shutter, rock in or out),
the exposure, and press **Count**. The scintillator also blurs a little by itself (the thick one of the 128-pixel
camera 100 µm, the thin one 20 µm): the blur gauge adds it. Rest the pointer on ⓘ to learn what a gauge means.
""")
    if P.opt["measure"] == "nicos":
        P.md("You measure in **NICOS**: the control room gives you the commands of each image; type them in NICOS.")
    P.code(f"M.kit.control_room(M, nicos={P.opt['measure'] == 'nicos'})")
    P.code(r"""
def _blur_expl():
    c = M.kit._room_state(M)
    b = M.kit.blur_of_setup(M)
    return (f"l · D / L = {c['l_mm']:g} mm × {1000 * c['D']:.0f} mm / 10 500 mm = {b / 1000:.4f} mm = {b:.1f} µm "
            "(all lengths in the same unit, then mm to µm: × 1000).")
def _blur_mistakes():
    b = M.kit.blur_of_setup(M)
    return [(b / 1000, "that is the blur in mm; the question asks µm (× 1000)"),
            (b * 1000, "too large by 1000: put l, D and L in the same unit first"),
            (b / 100, "check the units: L = 10.5 m = 10 500 mm")]
q.number("**The blur of your pinhole.** The *Blur* gauge of the control room shows the total blur: the pinhole and "
         "the scintillator together. Leave the scintillator aside: for the pinhole D and the distance l now set in the "
         "control room, what is the blur made by the **pinhole alone**, in µm?",
         value=lambda: M.kit.blur_of_setup(M), tol=0.05, rel=True, sig=2, unit="µm", mistakes=_blur_mistakes,
         hints=["The rule you found above.", "Put l, D and L in mm, then convert the result to µm."],
         explanation=lambda: _blur_expl() + " The gauge combines it with the blur of the scintillator "
                     f"({1000 * M.kit.CAMERAS[M.kit._room_state(M)['px']][0]:.0f} µm for your camera): two blurs "
                     "add as √(a² + b²), so the larger one dominates.", title="Q4. The blur of your pinhole")
q.choice("**Less noise.** Which change **halves** the noise over a grain?",
         ["Counting four times longer.",
          "Counting twice as long.",
          "Pixels twice as small.",
          "A pinhole twice as small."],
         answer=0,
         why={1: "N counted neutrons fluctuate by √N: twice the neutrons lower the relative noise by √2 = 1.4 only.",
              2: "Each smaller pixel counts four times fewer neutrons, but four times more pixels cover the grain: the "
                 "noise over the grain stays the same (look at the gauge while you change the camera).",
              3: "A smaller pinhole lets fewer neutrons through: more noise (and a sharper image)."},
         explanation="The relative noise of N counted neutrons is √N / N = 1 / √N. To halve it, count four times more "
                     "neutrons: four times longer, or a larger pinhole that lets four times more through.",
         hints=["Try it in the control room: watch the gauge *Noise over a grain*."], title="Q5. Less noise")
""")
    P.md(r"""
### Your first image of the rock

Count an image of the rock (shutter open, rock in the beam). What you see is **counts**: how many neutrons each
pixel recorded. Each file also holds the **proton charge**, the number of protons that hit the target of ESS during
the exposure. The neutrons made are proportional to it, and it is never quite constant (the power of the source
changes, the beam sometimes stops for a few seconds): so the reduction of ESS divides each image by its proton
charge, and images taken at different times compare. Below, your images are always shown that way.
""")
    P.code(r"""
q.choice("**One image enough?** From your image of the rock alone, can you tell which fraction of the neutrons "
         "crosses the rock?",
         ["No: I also need to know how many neutrons arrive where the rock is, without the rock.",
          "Yes: the darker a pixel, the more the rock stops; the value of a pixel is the transmission."],
         answer=0,
         why={1: "Then look at your image beside the rock, where nothing stops the neutrons: the transmission should "
                 "be 1 there. What does your image give, and is it the same everywhere beside the rock?"},
         explanation="Beside the rock your image gives thousands of counts, not 1, and not exactly the same from "
                     "place to place: the beam itself is not perfectly even. To get a fraction, you must compare with "
                     "what arrives without the rock, pixel by pixel.", title="Q6. One image enough?")
""")
    P.md(r"""
## 4. Find the transmission

The **transmission** $T$ is the fraction of the neutrons that cross the rock: 1 where nothing stops them, 0 where
nothing comes through. Find how to make it from your images. Count any image you need in the control room (it
appears here), combine your images with the signs, press **Compute**, and look at the result: beside the rock it
should be 1. Try as many things as you like.
""")
    P.code("R1 = {}\nM.kit.image_calculator(M, R1)")
    P.md(r"""
### The same, from the reduction

At ESS you do not compute it by hand: the **reduction** does it for every image (each image per proton charge, the
dark scaled to the exposure and subtracted, the radiograph divided by the open beam). Run it on the files you found
the transmission with, and measure the rock and its grains with the probe.
""")
    P.code("M.kit.reduction_view(M, R1)")
    P.md("## 5. What do we know now?")
    P.code(r"""
t = M.truth
q.number("**The transmission of the rock.** Which fraction of the neutrons crosses the 2 mm of rock? Give the mean T "
         "at the center from the reduction (two decimals).",
         value=t["t_matrix"], tol=0.02,
         mistakes=[(1 - t["t_matrix"], "that is the fraction stopped, 1 − T; T is the fraction that comes through")],
         hints=["*Run the reduction* prints it.", "T is a fraction, not a percentage."],
         explanation=f"T ≈ {t['t_matrix']:.2f}: about nine neutrons in ten cross 2 mm of this rock (the twin computes "
                     f"{t['t_matrix']:.3f} for its matrix). Rocks are almost transparent to neutrons: what stands out is "
                     "what holds hydrogen.", title="Q7. Through the rock")
q.number("**The dark grains.** Put the probe on one of the darkest grains of the zoom. How much darker is it than the "
         "rock around it, in %?", value=2.5, tol=1.0,
         unit="%", hints=["Move the probe with its two sliders until the red circle sits on a dark grain: the darker "
                          "the grain, the larger the %."],
         explanation="The darkest grains are 2 to 3 % darker than the rock around them: what Maja expected from her "
                     "quick image, and why the noise over a grain had to stay below 0.6 %.", title="Q8. The dark grains")
q.choice("**What are they?** Can you tell from this image that the dark grains hold water?",
         ["No. They stop more neutrons than the rock, as hydrogen would. But one image adds up all the rock along the "
          "beam: a grain of iron oxide, or two grains one behind the other, would look the same.",
          "Yes: only hydrogen can make a grain darker.",
          "No: they are noise."],
         answer=0,
         why={1: "Iron stops neutrons too (look at the chart of section 1), and so does a grain that is simply thicker "
                 "along the beam.",
              2: "Noise changes from one image to the next; the grains stay at the same place in every image."},
         explanation="One image cannot tell what a dark grain is, nor how deep it sits in the rock: each pixel adds up "
                     "the whole 2 mm along the beam.", title="Q9. Water?")
q.choice("**How to know?** What would let you find where a dark grain sits inside the rock, and how much it stops "
         "by itself?",
         ["Images of the rock turned to many angles: a grain that sits deep moves differently from one at the front.",
          "A longer exposure.",
          "A smaller pinhole.",
          "A second image at the same angle, to average."],
         answer=0,
         why={1: "Less noise, but each pixel still adds up the whole rock along the beam.",
              2: "Sharper, but each pixel still adds up the whole rock along the beam.",
              3: "Less noise, but the same view: the depth stays hidden."},
         explanation="Turn the rock in the control room and look: the grains move across the image, each by an amount "
                     "set by its depth. From images at many angles a computer rebuilds the rock slice by slice: that "
                     "is a <b>tomography</b>, the next module.",
         hints=["Try the rotation of the control room: count the rock at 0° and at 90°."], title="Q10. How to know?")
""")
    P.further("One more question, on the normalization of the images.", r"""
t = M.truth
q.number("Your open beam lasted 300 s and your radiograph 600 s. Suppose you divided the counts of the two images "
         "without dividing each of them by its proton charge. Which transmission would you find for the rock (its "
         f"true T is {t['t_matrix']:.2f})?",
         value=t["t_matrix"] * 2, tol=0.05,
         mistakes=[(t["t_matrix"] / 2, "the other way round: the radiograph lasted longer, so it got more neutrons"),
                   (t["t_matrix"], "that is the true value, found only when each image is divided by its charge")],
         hints=["The radiograph lasted twice as long: how many more neutrons did it get, for the same beam?"],
         explanation=f"The radiograph got twice the beam: {t['t_matrix']:.2f} × 600 / 300 = {2 * t['t_matrix']:.2f}, a "
                     "transmission above 1, impossible. Each image must be divided by what it received: its proton "
                     "charge (or its exposure, if the source never changed). The reduction does it for you.",
         title="X1. Per proton charge")
""")
