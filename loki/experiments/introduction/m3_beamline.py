"""Module 3 of the introduction to LoKI: from the source to the nine detector banks (her remark of 2026-12-03: "on ne
voit pas les 9 banks": figure loki_banks.png, explained panel by panel), the size of the beam on the sample."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loki_intro_texts as texts  # noqa: E402


def make(P):
    P.md(r"""
## LoKI, from the source to the detectors

ESS makes neutrons in **pulses**: 14 times per second, for 2.86 ms. On LoKI the sample is 23.5 m from the source.
""")
    P.figure("loki_beamline.png", "LoKI (distances of its official McStas model). Left: from the source to the sample. "
             "Right: from the sample to the three groups of detector banks.")
    P.md(r"""
**Read the figure.** **Left**, from the source (red) to the sample: the neutrons travel in a guide (orange); two pairs
of **choppers** (blue, at 6.5 and 15.2 m) choose the band of wavelengths (module 5); the **collimation** (black
apertures) makes the beam thin and parallel. **Right**, behind the sample: the three groups of detector banks, front
(blue), middle (orange) and rear (green), and the beam stop on the axis.

- the **collimation** has two apertures: one 3, 5 or 8 m before the sample (module 4), and one of **1 cm × 1 cm** just
  before the sample. The beam on the sample is therefore **1 cm × 1 cm** (module 4 shows it);
- the **sample** is a liquid in a flat cell 1 mm thick, or a solid sheet; in the twin it is 2 cm × 2 cm, larger than
  the beam;
- the scattered neutrons fly on to the detector banks, in vacuum.

### LoKI in 3D

The same instrument in 3D, built from its official McStas model: the two benders, the guides, the chopper discs with
their openings, the apertures and the nine detector panels with their tubes. **Turn it** with the mouse, zoom with the
wheel, **click a part** to read what it does; the buttons fly to a part, and *Seen from the sample* shows the banks as
the sample sees them (figure (a) below). The colored dots are neutrons of each pulse, flying at the true speed of their
wavelength, slowed down: the choppers keep 3 to 11.5 Å; behind the sample most go straight on to the beam stop, and a
few are scattered to the banks, which light up where they land. The dots show the timing and the paths; how many are
scattered, and where, is drawn for illustration (the real pattern depends on the sample: modules 1 and 2).
""")
    P.code("import intro_widgets as iw; iw.beamline_3d('loki')")
    P.md(texts.BANKS)
    P.figure("loki_banks.png", "The nine detector banks of LoKI (official McStas model). (a) Seen from the sample, in "
             "angles. (b) The center, zoomed. (c) Side view, to scale. (d) The angles and Q each bank covers.")
    P.md(r"""
Why three groups? To cover a wide range of $Q$, hence of sizes, in **one** measurement: the front banks the small
objects, the rear bank the large ones.
""")
    P.md("**Try it.** Choose a bank: it lights up as the sample sees it (the closer banks hide part of the farther "
         "ones), with the Q it covers. Then change the wavelength.")
    P.code("import intro_widgets as iw; iw.loki_banks_q()")
    P.code(r"""
q.choice("Objects of 2 nm scatter around Q = 2π / 20 Å = 0.31 Å⁻¹. With figure (d): which banks measure Q = 0.31 Å⁻¹? "
         "(Tick all that do.)",
         ["The front banks.", "The middle banks.", "The rear bank at 5 m.", "The rear bank at 10 m."],
         answer={0, 1}, why={2: "At 5 m the rear bank reaches 0.28 Å⁻¹ at most (its largest angle with 3 Å).",
                             3: "At 10 m the rear bank sees even smaller angles: up to 0.20 Å⁻¹."},
         hints=["Read the Q range written next to each bar of figure (d).",
                "Q = 0.31 Å⁻¹ must lie between the two numbers of the bank."],
         explanation="Front banks: 0.097 to 1.7 Å⁻¹; middle banks: 0.034 to 0.62 Å⁻¹; both contain 0.31 Å⁻¹. The ranges "
                     "overlap on purpose: the same Q is measured by two banks, with different wavelengths, and the "
                     "curves must agree (a check of the measurement).", title="Q1. Which banks?")
q.choice("The beam on the sample is 1 cm × 1 cm. A colleague brings a precious sample only 5 mm wide and mounts it as "
         "it is. What goes wrong?",
         ["Part of the beam passes beside the sample and is counted as if it had crossed it: the transmission and "
          "the absolute intensity are wrong.",
          "Nothing: only the neutrons that hit the sample are scattered, so the curve is simply weaker and keeps its "
          "true height.",
          "The sample is too small to scatter: below the size of the beam, nothing reaches the detector and nothing "
          "is measured.",
          "The beam stop no longer works."],
         answer=0, why={1: "True for the scattering, but the beam beside the sample reaches the monitor behind it and "
                           "the normalization: the instrument believes all of the beam crossed the sample.",
                        2: "A 5 mm sample still scatters: the problem is the neutrons that miss it.",
                        3: "The beam stop takes the direct beam, sample or not."},
         hints=["Where do the neutrons that miss the sample go? Which measurement counts them?"],
         explanation="The intensity is divided by the number of neutrons that crossed the sample, and the transmission "
                     "is measured on the direct beam. If half of the beam (1 cm wide) passes beside a sample 5 mm wide, both are "
                     "wrong. The beam must be smaller than the sample: a smaller aperture before the sample, at the "
                     "price of fewer neutrons.", title="Q2. A sample smaller than the beam")
""")
