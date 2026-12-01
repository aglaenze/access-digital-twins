"""Module 1 of the meteorite: mount the sample, take a first radiograph (dark, open beam, sample), read T.
Texts from odin/exercises/meteorite_imaging/gen_page.py (parts 0, 1, 3) and page_texts.py."""
from page_texts import BEAM_NATURAL, measurement_table, transmission_md

PY_RADIOGRAPH = r"""
import numpy as np, matplotlib.pyplot as plt
import odin_reduction as red, odin_radiography as tomo
FOLDER = "@FOLDER@"                 # the folder of your proposal
rows = [r for r in red.measurements(FOLDER) if r.get("detector") == "camera" and r["pixels"] == 128
        and not r["title"].startswith("tomography")]
last = lambda kind: FOLDER + "/" + [r for r in rows if r["kind"] == kind][-1]["file"]
T = tomo.transmission(last("sample"), last("open beam"), last("dark"))     # (S - D) / (O - D), per proton charge
n = T.shape[0]
c, h = n // 2, int(round(1.0 / tomo.pixel_mm(n)))                          # the 2 x 2 mm square at the center
print("mean T at the center:", round(float(np.nanmean(T[c - h:c + h, c - h:c + h])), 3))
plt.imshow(T, origin="lower", extent=tomo.extent(), cmap="gray", vmin=0.8, vmax=1.0)
plt.colorbar(label="transmission T"); plt.xlabel("x (mm)"); plt.ylabel("y (mm)"); plt.show()
"""


def make(P):
    P.md(r"""
## Why neutrons?

The Mars team studies the **water of early Mars**. Mars once had rivers and lakes; part of that water was taken into
the rocks of the crust, bound in their minerals, and a rock keeps it for billions of years. NWA 7034 ("Black Beauty"),
found in the Sahara in 2011, is a piece of that crust, 4.4 billion years old, and the Martian meteorite richest in
water: about 6 000 ppm (parts per million by mass). The team's question: is this water spread evenly in the whole
rock, or held in some of the rock fragments (**clasts**) that make it up? And where are the richest clasts, to cut out
a tiny grain of them for a chemical analysis?

**X-rays** are stopped by heavy atoms (iron, titanium) and hardly see hydrogen. **Neutrons** do the opposite:
**hydrogen** scatters them more than any other element, while silicon, oxygen, aluminum or iron let them through. In a
neutron image, the hydrogen of the water stands out.

**The sample is real.** A piece of NWA 7034 of 12 × 8 × 2 mm³ was imaged with neutrons at the ICON instrument (PSI)
by E. B. Naver, K. W. Nikolajsen *et al.*, *Direct detection of hydrogen reveals a new macroscopic crustal water
reservoir on early Mars*, arXiv:2601.08390 (2026). The twin uses a model of that piece built from their numbers: its
size, its kinds of material, their sizes and amounts, and the neutron attenuations they measured.

## What a radiograph measures

A beam goes through the sample; the fraction that comes out is the **transmission**

$$T = \frac{I}{I_0} = e^{-\Sigma L}$$

with $I_0$ the neutrons arriving, $I$ those that come out, $L$ the thickness crossed and $\Sigma$ the **attenuation
coefficient** of the material (in cm⁻¹: the $\mu$ of X-ray imaging). The camera records $T$ in each pixel: a
**radiograph**, the neutron "shadow" of the sample.
""")
    P.md(r"""
## Operate ODIN: the standard setup

ODIN is set for imaging in the **natural mode**, with the camera that integrates the light of a scintillator screen
(a screen that turns each neutron into a flash of light).
""" + BEAM_NATURAL + r"""
A first look uses the **standard setup**: a camera of 128 × 128 pixels of 110 µm and a pinhole of 3 cm (the opening
the beam comes through, 10.5 m before the sample: the larger it is, the more neutrons, and the more blur).
""" + transmission_md("sample out: stage at 500 mm") + r"""
**The measurements to take** (each a numbered file in the folder of your proposal):

""" + measurement_table([
        ("A1", "dark", "closed", "0 (in)", "20"),
        ("A2", "open beam", "open", "500 (out)", "20"),
        ("A3", "meteorite at 0°", "open", "0 (in)", "20"),
    ], ("Step", "Image", "Shutter", "Stage x (mm)", "Exposure (s)")))
    P.code(r"""
pw = M.instrument.power_mw
display(Markdown(f"At the power of the source now ({pw:g} MW), the open beam of the standard setup gives about "
                 f"**{M.truth['rate_std_per_mw'] * pw:.0f} neutrons per pixel and second** (computed by the twin): "
                 f"in 20 s, about {M.truth['rate_std_per_mw'] * pw * 20:.0f} per pixel, enough for a first look."))
""")
    P.measure(r"""
### Your measurements, with the panel

In the panel below: card **Beam**: *Choppers* **natural (band-pass + T0)**, *Pinhole* **0.03**; card **Each
measurement**: *Time* **20** s and a title (e.g. "dark"); card **Detector B · Camera**: *Resolution* **standard (128 px)**. Then for
each line of the table: set the *Shutter* and the *Stage x*, and click **Camera image**. Your sample is already
chosen in the card **Sample**.
""", r"""
### Your measurements, in NICOS

In NICOS, tab **Experiment**: **Find my proposal**, choose your proposal, then **Apply**. Then tab **Instrument
interaction**, one command at a time (`radiograph(t, title, pixels)` takes one image with the camera; 128 pixels: the
standard setup):

```
move(sample_holder, '@SAMPLE@')
move(choppers, 'natural', pinhole, 0.03, diffuser, 'in')
move(shutter, 'closed', stage_x, 0, stage_rot, 0)
radiograph(20, 'dark', 128)
move(shutter, 'open', stage_x, 500)
radiograph(20, 'open beam', 128)
move(stage_x, 0)
radiograph(20, 'meteorite 0 deg', 128)
```

Your files appear below (click *Refresh my files*).
""".replace("@SAMPLE@", P.opt["samples"][0] if P.opt["samples"] else P.exp["samples"]["default"]))
    P.md(r"""
## The radiograph

*Show the transmission* computes $T = (S - D)/(O - D)$ for each pixel from your last three images of the standard
setup, each image divided by the proton charge it received (the number of protons on the target, which sets the number
of neutrons: written in each file). The left panel is the radiograph: white is $T$ = 1 (nothing stopped), darker is
more attenuation. The orange line is the line of pixels whose profile is drawn on the right; the cyan square (2 × 2 mm)
is where the mean transmission is computed.
""")
    P.code("R1 = {}\nM.kit.radiograph_box(M, 'standard', 0.0, R1)")
    P.python("the radiograph and its mean transmission", PY_RADIOGRAPH)
    P.md(r"""
**Reading the radiograph.** Outside the piece $T$ = 1. Through the 2 mm of rock, about nine neutrons in ten come out:
rocks are almost transparent to neutrons (a piece of iron of the same thickness would stop about 20 %). The piece looks
uniform: with this setup a clast of 0.1 to 0.4 mm is as small as a pixel (0.11 mm) and as the blur, and its contrast,
a few %, is hidden in the noise of 20 s. The profile on the right shows that noise: the pixels scatter by one or
two % around the mean, because a pixel counts a few thousand neutrons and $N$ counted neutrons fluctuate by
$\sqrt{N}$.
""")
    P.code(r"""
t = M.truth
q.number("**The transmission of the rock.** Read the mean transmission T of the piece in the cyan square "
         "(*Show the transmission*). Give it with two decimals.",
         value=t["t_matrix"], tol=0.02,
         mistakes=[(1 - t["t_matrix"], "that is the fraction stopped, 1 − T; T is the fraction that comes out")],
         hints=["Click *Show the transmission* above: the value is printed under the button.",
                "T is a fraction, not a percentage: copy it as printed."],
         explanation=f"T ≈ {t['t_matrix']:.2f}: the twin computes {t['t_matrix']:.3f} for 2 mm of the matrix of NWA "
                     f"7034 (Σ = {t['sigma_matrix']:.2f} cm⁻¹ in ODIN's beam: e^(−{t['sigma_matrix']:.2f} × 0.2)). "
                     "Your value differs a little: the noise, and the clasts on the lines of sight.",
         title="Q1. The transmission")
q.choice("What is the **dark** image (shutter closed) for?",
         ["The camera gives a small signal even without neutrons (offset, noise): the dark is subtracted from the "
          "sample image and from the open beam.",
          "It measures the neutrons stopped by the sample.",
          "It checks that the shutter works.",
          "It is the background of neutrons scattered by the room."],
         answer=0, why={1: "With the shutter closed no neutron reaches the sample: the dark holds no neutron at all.",
                        2: "It does, but that is not why each radiograph needs one.",
                        3: "With the shutter closed no neutron arrives, from the room or elsewhere."},
         explanation="T = (S − D)/(O − D): without D, the offset of the camera would count as transmitted neutrons in "
                     "both images, and T would be pulled toward 1.",
         hints=["What does the camera record when no neutron arrives?"], title="Q2. The dark")
q.choice("With the **standard** setup, can the radiograph show the clasts of 0.1 to 0.4 mm?",
         ["Hardly: they are as small as the blur and the pixels (0.11 mm), and their contrast of a few % is lost in "
          "the noise.",
          "Yes, clearly: neutrons see hydrogen very well.",
          "No: neutrons do not see rocks.",
          "Yes, but only at 90°."],
         answer=0, why={1: "Hydrogen gives contrast, but the clasts are tiny and the 2 mm of rock around them is added "
                           "on each line of sight.",
                        2: "The rock stops about one neutron in ten: it is seen, as a uniform gray.",
                        3: "At 90° the beam crosses 8 mm of rock: even less contrast for a small clast."},
         explanation="To see a 0.2 mm clast, the blur and the pixels must be well below 0.2 mm, and enough neutrons "
                     "must be counted to see a contrast of a few %: the high-resolution setup (module 2).",
         hints=["Compare the size of the clasts with the size of a pixel of the standard setup."], title="Q3. The standard setup")
""")
    P.further("Two questions for those who know X-ray imaging.", r"""
t = M.truth
q.number(f"1 mm of water in ODIN's beam (natural mode): its attenuation coefficient is Σ = {t['sigma_water']:.1f} cm⁻¹ "
         "(hydrogen); with X-rays of 60 keV, μ = 0.21 cm⁻¹. Which fraction of the **neutrons** does it remove, "
         "1 − T (%)?",
         value=100 * (1 - np.exp(-t["sigma_water"] * 0.1)), tol=1.5, unit="%",
         mistakes=[(100 * (1 - np.exp(-0.021)), "that is the X-ray value (μ = 0.21 cm⁻¹); the question is about neutrons"),
                   (100 * t["sigma_water"] * 0.1, "Σ d is −ln T, not 1 − T: T = e^(−Σ d)")],
         hints=["T = exp(−Σ d), with d in cm; the fraction stopped is 1 − T."],
         explanation=f"1 − e^(−{t['sigma_water'] * 0.1:.3f}) = {100 * (1 - np.exp(-t['sigma_water'] * 0.1)):.0f} % "
                     f"with neutrons, 1 − e^(−0.021) = {100 * (1 - np.exp(-0.021)):.1f} % with X-rays: X-rays see the "
                     "heavy elements, neutrons the hydrogen.", title="X1. Water, for neutrons and X-rays")
q.number("By mistake, the open beam was taken at 2 MW and the radiograph of the rock at 5 MW, with the same exposure. "
         f"The rock lets {t['t_matrix']:.2f} through. If you divide each image by its proton charge, as the reduction "
         "does, which transmission do you find?",
         value=t["t_matrix"] * 5 / 2, tol=0.05,
         mistakes=[(t["t_matrix"] * 2 / 5, "the other way round: the sample image got 2.5 times more neutrons"),
                   (t["t_matrix"], "that is the true value, but the proton charge does not see the power: at 2 and at "
                                   "5 MW each pulse carries the same protons (179 µC)")],
         hints=["At 2 and at 5 MW each pulse carries the same number of protons, so the proton charge is the same; what "
                "changes is the energy of the protons, and the number of neutrons grows with the power."],
         explanation=f"{t['t_matrix']:.2f} × 2.5 = {t['t_matrix'] * 2.5:.2f}: a transmission above 1, impossible. Dividing "
                     "by the proton charge corrects the pulse-to-pulse changes and the beam stops, not a change of power: "
                     "the charge per pulse is the same, the energy of the protons is not. Measure the open beam at the "
                     "same power as the sample.", title="X2. Per proton, at which power?")
""")
