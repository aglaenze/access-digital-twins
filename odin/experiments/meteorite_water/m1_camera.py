"""Module 1 of the meteorite: "Build your camera" (2026-12-08). It replaces the former modules 1 (a first radiograph
with the standard setup) and 2 (the high-resolution setup), her proposal: rather than take data that serve nothing,
the student chooses the setup that sees the grains, by trying (PROPOSITION_meteorite_2026-12-08.md, outside the
repository). The tools are in kit.py ("module 1: build your camera"): neutrons_or_xrays, camera_lab, blur_drawing,
record_box / nicos_commands, transmission_lab.

Rules of the redesign: one challenge in one sentence; at most three lines of text between two actions, the rest in
info bubbles; predict before seeing; the student's own numbers in every question; help only when the student goes
wrong."""

# code level 3: "Write your own analysis"
OWN_T_GIVEN = r"""
import numpy as np, matplotlib.pyplot as plt
import odin_radiography as tomo
S, O, D = M.kit.chosen_images(M)       # the radiograph, open beam and dark you chose above (paths)
# tomo.beam_image(path, dark): the image of the beam alone (dark subtracted, per proton charge)
# tomo.pixel_mm(n): the size of a pixel (mm) of an image of n x n pixels
T_center = None
"""
OWN_T_SOLUTION = r"""
T = tomo.beam_image(S, D) / tomo.beam_image(O, D)   # the transmission, pixel by pixel
n = T.shape[0]
c, h = n // 2, int(round(1.0 / tomo.pixel_mm(n)))     # a 2 mm x 2 mm square at the center
T_center = float(np.nanmean(T[c - h:c + h, c - h:c + h]))
print(f"T at the center: {T_center:.3f}")
plt.imshow(T, origin="lower", cmap="gray", vmin=0.8, vmax=1.0)
plt.colorbar(label="T")
plt.show()
"""


def make(P):
    P.md(r"""
## Your challenge

The water hides in grains of 0.1 to 0.4 mm. **Set up ODIN's camera so that you can see such grains in the rock**,
with as little beam time as you can: the Mars team has only a few days of beam.
""")
    P.code("M.kit.beamtime_note(M)")
    P.md("### First, a guess")
    P.code("M.kit.neutrons_or_xrays()")
    P.md(r"""
### The camera lab

Choose a setup, look at the gauges, take a test shot, and look for the grains in the zoom. Change and try again
until the gauges are green. Rest the pointer on ⓘ to learn what each gauge means.
""")
    P.code("M.kit.camera_lab(M)")
    P.code("with collapsed('Why does the pinhole blur?'):\n    M.kit.blur_drawing(M)")
    P.code(r"""
def _blur_expl():
    c = M._state().get("camera") or {}
    b = M.kit.blur_of_setup(M)
    return (f"l · D / L = {c['l_mm']:g} mm × {1000 * c['D']:.0f} mm / 10 500 mm = {b / 1000:.4f} mm = {b:.0f} µm "
            "(all lengths in the same unit, then mm to µm: × 1000). The scintillator adds its own blur "
            f"({1000 * M.kit.CAMERAS[c['px']][0]:.0f} µm for your camera): the gauge shows both together.")
def _blur_mistakes():
    b = M.kit.blur_of_setup(M)
    return [(b / 1000, "that is the blur in mm; the question asks µm (× 1000)"),
            (b * 1000, "too large by 1000: put l, D and L in the same unit first"),
            (b / 100, "check the units: L = 10.5 m = 10 500 mm")]
q.number("**Your blur.** For the pinhole D and the distance l of your setup now in the camera lab, what is the blur "
         "made by the pinhole, $l \\cdot D / L$, in µm? ($L$ = 10.5 m from the pinhole to the rock.)",
         value=lambda: M.kit.blur_of_setup(M), tol=0.05, rel=True, sig=2, unit="µm", mistakes=_blur_mistakes,
         hints=["Open *Why does the pinhole blur?* above.", "Put l, D and L in mm, then convert the result to µm."],
         explanation=_blur_expl, title="Q1. Your blur")
q.choice("**Less noise.** The grains are 3 % darker than the rock. Which change **halves** the noise over a grain?",
         ["Counting four times longer (the radiograph and the open beam).",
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
         hints=["Try it in the camera lab: watch the gauge *Noise over a grain*."], title="Q2. Less noise")
""")
    if P.opt["measure"] == "nicos":
        P.md(r"""
### Record your three images, in NICOS

Once your setup suits you, take its three images in NICOS: the **dark** (shutter closed), the **open beam** (the
rock moved out of the beam) and the **radiograph**. The commands of your setup are below.
""")
        P.code("M.kit.nicos_commands(M)")
    else:
        P.md(r"""
### Record your three images

Once your setup suits you, record its three images: the **dark** (shutter closed), the **open beam** (the rock
moved out of the beam) and the **radiograph**. You can rename your files below.
""")
        P.code("M.kit.record_box(M)")
    P.md(r"""
### Make the transmission

$T = I / I_0$: the neutrons that cross the rock, divided by those that arrive. **Choose your three files**, then
*Show the transmission*. Try leaving one out, or mixing setups: see what goes wrong.
""")
    P.code("R1 = {}\nM.kit.transmission_lab(M, R1)")
    if int(P.opt["code"]) >= 2:
        P.code(r'''
try:
    S_, O_, D_ = M.kit.chosen_images(M)
except ValueError as e:
    S_ = O_ = None
    print(e)
if S_ and O_:
    M.python("your transmission", f"""
import numpy as np, matplotlib.pyplot as plt
import odin_radiography as tomo
S = "{S_}"          # your radiograph
O = "{O_}"          # your open beam
D = {repr(D_)}          # your dark
T = tomo.transmission(S, O, D)     # (S - D) / (O - D), pixel by pixel, each image per proton charge
n = T.shape[0]
c, h = n // 2, int(round(1.0 / tomo.pixel_mm(n)))      # the 2 x 2 mm square at the center
print("mean T at the center:", round(float(np.nanmean(T[c - h:c + h, c - h:c + h])), 3))
plt.imshow(T, origin="lower", extent=tomo.extent(), cmap="gray", vmin=0.8, vmax=1.0)
plt.colorbar(label="transmission T"); plt.xlabel("x (mm)"); plt.ylabel("y (mm)"); plt.show()
""")
''')
    P.own(r"""
Compute the transmission yourself from the three files you chose: the image of the beam alone (dark subtracted,
per proton charge) of the radiograph, divided by that of the open beam, pixel by pixel. Put its mean in a 2 mm × 2 mm
square at the center in `T_center`, and show the image. Then run the test.
""", OWN_T_GIVEN, "M.check('T_center', T_center, M.kit.central_t(tomo.transmission(S, O, D)), 0.002)",
          OWN_T_SOLUTION, name="transmission")
    P.code(r"""
t = M.truth
q.number("**The transmission of the rock.** Which fraction of the neutrons crosses the 2 mm of rock? Give the mean T "
         "at the center of your transmission (two decimals).",
         value=t["t_matrix"], tol=0.02,
         mistakes=[(1 - t["t_matrix"], "that is the fraction stopped, 1 − T; T is the fraction that comes through")],
         hints=["*Show the transmission* prints it, once you chose the radiograph, its open beam and its dark.",
                "T is a fraction, not a percentage."],
         explanation=f"T ≈ {t['t_matrix']:.2f}: about nine neutrons in ten cross 2 mm of this rock (the twin computes "
                     f"{t['t_matrix']:.3f} for its matrix). Rocks are almost transparent to neutrons: what stands out is "
                     "what holds hydrogen.", title="Q3. Through the rock")
q.choice("**The dark grains.** In the zoom, a cluster of small grains is darker than the rock. Are they the water?",
         ["Maybe. They stop more neutrons than the rock, as hydrogen would. But a radiograph adds up all the rock along "
          "the beam: a grain of a dense iron oxide, or two grains one behind the other, would look the same.",
          "Yes: only hydrogen can make a grain darker.",
          "No: neutrons do not see water.",
          "No: they are noise."],
         answer=0,
         why={1: "Iron stops neutrons too (14 barn per atom, the chart above), and so does a grain that is simply "
                 "thicker along the beam.",
              2: "Look at the chart at the top: hydrogen stops neutrons more than any other element of the rock.",
              3: "Noise changes from one shot to the next; the grains stay at the same place in every test shot."},
         explanation="One radiograph cannot tell what a dark grain is, nor how deep it sits: the rock is crossed along "
                     "the beam. To know, measure the attenuation of the grain itself: that is what the next modules do "
                     "(a tomography).", title="Q4. Water?")
""")
    P.further("One more question, on the normalization of the images.", r"""
t = M.truth
q.number("Your open beam lasted 300 s and your radiograph 600 s. Suppose you divided the counts of the two images "
         "without dividing each of them by its exposure (or by its proton charge). Which transmission would you find "
         f"for the rock (its true T is {t['t_matrix']:.2f})?",
         value=t["t_matrix"] * 2, tol=0.05,
         mistakes=[(t["t_matrix"] / 2, "the other way round: the radiograph lasted longer, so it got more neutrons"),
                   (t["t_matrix"], "that is the true value, found only when each image is divided by its exposure")],
         hints=["The radiograph lasted twice as long: how many more neutrons did it get, for the same beam?"],
         explanation=f"The radiograph got twice the beam: {t['t_matrix']:.2f} × 600 / 300 = {2 * t['t_matrix']:.2f}, a "
                     "transmission above 1, impossible. Each image must be divided by what it received: its exposure "
                     "or, better, its proton charge (the protons on the target during the exposure, written in each "
                     "file: it also follows the beam stops). The reduction of ODIN does this for you.",
         title="X1. Per second")
""")
