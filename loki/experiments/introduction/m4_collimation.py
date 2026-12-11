"""Module 4 of the introduction to LoKI: the collimation, and the beam it gives on the sample and on the detector (her
question of 2026-12-03 on the size of the beam at the sample: loki_beam_size.png)."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loki_intro_texts as texts  # noqa: E402


def make(P):
    P.md(r"""
## Collimation: parallel or bright?

To measure a deflection of a fraction of a degree, the neutrons must all arrive from almost the same direction: the
beam must be **parallel**. The collimation does this with two apertures: the farther apart they are, the fewer
directions pass both. But fewer directions also means **fewer neutrons**. The values below were measured on the
beams of the twin (official McStas model of LoKI). **Left**: the neutrons per second on the sample; **right**: the
spread of their directions (the divergence, rms), for the three lengths. Click a length to compare it with 3 m.
""")
    P.code(r"""
import intro_widgets as iw
iw.loki_collimation()
""")
    P.md(r"""
A more parallel beam gives a sharper measurement of the angle, hence of $Q$: fine details of the curve $I(Q)$ are
kept. A less parallel beam smooths them, but the measurement is faster. As on a camera (sharp or bright), there is no
best setting: it depends on the sample.
""")
    P.code(r"""
q.number("From the picture above: how many times fewer neutrons per second reach the sample with the 8 m collimation "
         "than with the 3 m one?", value=12, tol=1.5, unit="times",
         mistakes=[(3.7, "that is how much more parallel the beam is; look at the left panel"),
                   (2.7, "the ratio of the lengths (8 / 3); look at the measured values")],
         hints=["Click 8 m and read the sentence under the picture.",
                "Divide the flux with the 3 m collimation by the flux with the 8 m one, in the same unit."],
         explanation="9.4·10⁸ / 7.8·10⁷ ≈ 12 times fewer neutrons, for a beam 3.7 times more parallel. For the same "
                     "noise you would count 12 times longer.", title="Q1. The price of a parallel beam")
""")
    P.md("## The beam, on the sample and on the detector\n\n" + texts.BEAM_SIZE)
    P.figure("loki_beam_size.png", "Recorded beams of the twin. (a) The beam on the sample (3 m collimation): 1 cm × 1 cm, "
             "inside the 2 cm × 2 cm sample (dashed). (b, c) The direct beam across the rear bank at 5 m and 10 m, for "
             "the three collimations; gray: the beam stop.")
    P.md("**Try it.** Choose a collimation and the distance of the rear bank: the direct beam on the bank, and the "
         "7 cm beam stop that must hide it.")
    P.code("import intro_widgets as iw; iw.loki_beam_stop()")
    P.code(r"""
q.choice("Figure (c): the 5 m collimation with the rear bank at 10 m. Is its direct beam covered by the beam stop?",
         ["Yes, just: 99 % of it is within about ±32 mm, inside the ±35 mm of the beam stop.",
          "No: like the 3 m collimation, a large part lands beside the beam stop.",
          "Yes, easily: it is as narrow as at 5 m.",
          "The question does not arise: the beam stop moves with the collimation."],
         answer=0, why={1: "Compare the orange curve with the gray band: it ends at its edge, unlike the blue one.",
                        2: "At 10 m every beam is wider than at 5 m: the neutrons diverge over a longer distance.",
                        3: "The beam stop has one size (7 cm) and stays in front of the rear bank."},
         hints=["Find the orange curve in figure (c), and where it reaches zero.",
                "The gray band is ±35 mm wide."],
         explanation="±32 mm against ±35 mm: covered, with little margin. Yet the twin, like LoKI, does not allow the 5 m "
                     "collimation with the rear bank at 10 m either: the reason is time of flight, module 5.",
         title="Q2. The beam stop at 10 m")
""")
