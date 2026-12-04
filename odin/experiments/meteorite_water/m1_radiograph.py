"""Module 1 of the meteorite: mount the sample, take a first radiograph (dark, open beam, sample), read T.
Texts from odin/exercises/meteorite_imaging/gen_page.py, deleted on 2026-12-04 (parts 0, 1, 3) and page_texts.py."""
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


# code level 3: "Write your own analysis"
OWN_T_GIVEN = r"""
import numpy as np, matplotlib.pyplot as plt
import odin_radiography as tomo
S, O, D = M.kit.images(M, "standard")                # your sample, open beam and dark images (paths)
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
## Why neutrons?

The water of the meteorite is bound in its minerals: its molecules, or OH groups, are part of the crystals. Each
carries **hydrogen**. To find the water, find the hydrogen, inside a rock of 2 mm without cutting it: a beam must go
through the rock and be stopped by hydrogen more than by anything else around it.
""")
    P.figure("contrast_xray_neutron.png", "The attenuation coefficient Σ of a few materials (log scale): X-rays of "
             "100 keV (gray, NIST) and neutrons of 1.8 Å (green, NCrystal: absorption plus scattering).")
    P.md(r"""
**Reading the figure.** Each material has two bars: gray for X-rays, green for neutrons; the longer the bar, the
more the material stops the beam (the numbers say how much 1 cm lets through). For **X-rays** the bars grow with the
number of electrons of the atoms: lead stops everything, iron and copper much, water almost nothing (84 % of the
X-rays cross 1 cm of it). For **neutrons** it is the other way: they interact with the nuclei, not with the
electrons, and the hydrogen nucleus (a single proton) scatters them more than any other: 1 cm of water lets only 3 %
through, while 1 cm of iron lets 30 % through and 1 cm of silicon or aluminum about 90 %. A rock is made mostly of
silicon, oxygen, aluminum and iron: almost transparent to neutrons, and its hydrogen stands out.
""")
    P.code(r"""
q.choice("A clast that holds water sits inside a rock rich in iron oxides. With which beam does it stand out against "
         "the rock around it?",
         ["Neutrons: hydrogen stops them more than any other element, while iron, silicon and oxygen let most of them "
          "through.",
          "X-rays: iron stops them strongly, so everything shows.",
          "Both equally: a denser region stops any beam more.",
          "Neither: water is a liquid, it does not show in a rock."],
         answer=0, why={1: "X-rays would show the iron oxides, not the water: water is almost transparent to them "
                           "(84 % of the X-rays cross 1 cm).",
                        2: "The two beams see different things: X-rays the electrons (heavy atoms), neutrons the "
                           "nuclei (hydrogen first). Read the two bars of water and of iron.",
                        3: "The water is bound in the minerals, and its hydrogen attenuates neutrons whatever its form."},
         explanation="Neutrons: 1 cm of water lets 3 % of them through, 1 cm of iron 30 %. With X-rays the iron oxides "
                     "would hide the water. This is why the Mars team comes to a neutron source.",
         hints=["Compare the gray and the green bars of water, then of iron."], title="Q1. Which beam?")
""")
    P.md(r"""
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
""" + BEAM_NATURAL)
    P.figure("odin_beamline_line.png", "ODIN from the source to the camera, 60 m long (distances of the official McStas "
             "model of ODIN).")
    P.md(r"""
**Reading the figure.** From left to right, the path of a neutron. It leaves the **source** (the moderator next to the
target of ESS, at 0 m), runs in the **neutron guide**, a tube of mirrors 49 m long that carries the beam without
losing it, and crosses the **choppers** (blue, 7 to 33 m): spinning disks with windows, which let through only the
neutrons that arrive at the right time, so only some wavelengths. Today two of them turn: the band-pass and T0
choppers (the natural mode). At 50 m the beam goes through the **pinhole** of diameter $D$ (1 to 4 cm), the only
opening the sample "sees": the beam then flies freely over $L$ = 10.5 m to the **sample** (60.5 m), and the camera
sits 5 cm behind it. The ratio $L/D$ sets how sharp the images are (module 2).
""")
    P.figure("odin_tof.png", "Distance from the source against time for neutrons of one pulse of ESS (ODIN: camera "
             "60.55 m from the source). Each line is one wavelength.")
    P.md(r"""
**Reading the figure.** All the neutrons of pulse 1 leave the source at the same time (bottom left), then fly at their
own speed: the steeper the line, the faster the neutron. A neutron of 1 Å reaches the camera after 15 ms, one of 8 Å
after 122 ms: the speed is inversely proportional to the wavelength, $\lambda\,[\text{Å}] = 3956 / v\,[\text{m/s}]$.
The next pulse leaves 71.4 ms later (dashed line): its fast neutrons would catch up with the slow ones of pulse 1
(frame overlap). In the natural mode the band-pass choppers let one pulse in two through, which gives the slow
neutrons 143 ms to arrive. For the radiographs of this experiment the camera adds up all the neutrons, whatever
their time: the wavelength is not used, but it sets $\Sigma$ (module 3).
""")
    P.code(r"""
q.number("A neutron reaches the camera, 60.5 m from the source, **61.2 ms** after its pulse. Which wavelength does it "
         "have (Å)? (λ [Å] = 3956 / v [m/s])", value=4.0, tol=0.1, unit="Å",
         mistakes=[(989, "that is its speed in m/s; then λ = 3956 / v"),
                   (64.6, "3956 divided by the time: first compute the speed, v = distance / time (in m/s)")],
         hints=["First the speed: v = distance / time, in m/s.", "Then λ = 3956 / v, with v in m/s."],
         explanation="v = 60.5 / 0.0612 = 989 m/s, λ = 3956 / 989 = 4.0 Å: the green line of the figure. The arrival "
                     "time is proportional to λ: this is how ODIN knows the wavelength of every neutron.",
         title="Q2. From the time of flight to the wavelength")
""")
    P.md(r"""
A first look uses the **standard setup**: a camera of 128 × 128 pixels of 110 µm and a pinhole of 3 cm (the opening
the beam comes through, 10.5 m before the sample: the larger it is, the more neutrons, and the more blur).

**How the camera sees neutrons.** A camera chip does not detect neutrons. The trick is the same as in many X-ray
setups: an **indirect detector**.
""")
    P.figure("odin_detector.png", "Side view of the detection: the scintillator glows where a neutron is absorbed; a "
             "mirror sends the light to the camera, out of the beam.")
    P.md(r"""
**Reading the figure.** The beam comes from the left through the sample and hits, 5 cm behind it, a thin
**scintillator** screen holding lithium-6. A neutron absorbed by a ⁶Li nucleus breaks it into a triton and an alpha
particle (1), which make the screen glow at that spot. The light (2) goes on to a **mirror** at 45°, which sends it up
(3) to the camera; the neutrons go through the thin mirror and stop in the beam stop. The **lens** (4) forms a picture
of the screen on the chip: it sets the field of view. The camera stays out of the beam, where the neutrons cannot
damage it, and it adds up the light of all the neutrons during the exposure: one image, without the time of each
neutron (module 3 shows the other detector of ODIN, which keeps it).
""" + transmission_md("sample out: stage at 500 mm") + r"""
**The measurements to take** (each a numbered file in the folder of your proposal):

""" + measurement_table([
        ("A1", "dark", "closed", "0 (in)", "20"),
        ("A2", "open beam", "open", "500 (out)", "20"),
        ("A3", "meteorite at 0°", "open", "0 (in)", "20"),
    ], ("Step", "Image", "Shutter", "Stage x (mm)", "Exposure (s)")))
    P.code(r"""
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
         hints=["What does the camera record when no neutron arrives?"], title="Q3. The dark")
""")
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
    P.own(r"""
Compute the transmission yourself from your three images: the image of the beam alone (dark subtracted, per proton
charge) of the sample, divided by that of the open beam, pixel by pixel. Put in `T_center` its mean in a 2 mm × 2 mm
square at the center of the image (mostly matrix), and show the image. Then run the test.
""", OWN_T_GIVEN, "M.check('T_center', T_center, M.kit.central_t(tomo.transmission(S, O, D)), 0.002)",
          OWN_T_SOLUTION, name="transmission")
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
         title="Q4. The transmission")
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
         hints=["Compare the size of the clasts with the size of a pixel of the standard setup."], title="Q5. The standard setup")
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
