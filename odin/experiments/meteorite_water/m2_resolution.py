"""Module 2 of the meteorite: the high-resolution setup (blur l·D/L, pixels, neutrons per pixel), its dark, open beam
and radiograph. Texts from odin/exercises/meteorite_imaging/gen_page.py, deleted on 2026-12-04 (parts 1, 3, Going further X7)."""
from page_texts import measurement_table

PY_BLUR = r"""
l, D, L = 0.05, 0.01, 10.5          # m: sample to camera, side of the pinhole, pinhole to sample
print(f"geometric blur l·D/L = {l * D / L * 1e6:.0f} µm")
"""

PY_RADIOGRAPH = r"""
import numpy as np, matplotlib.pyplot as plt
import odin_reduction as red, odin_radiography as tomo
FOLDER = "@FOLDER@"                 # the folder of your proposal
rows = [r for r in red.measurements(FOLDER) if r.get("detector") == "camera" and r["pixels"] == 512
        and not r["title"].startswith("tomography")]
last = lambda kind: FOLDER + "/" + [r for r in rows if r["kind"] == kind][-1]["file"]
T = tomo.transmission(last("sample"), last("open beam"), last("dark"))
plt.imshow(T, origin="lower", extent=tomo.extent(), cmap="gray", vmin=0.8, vmax=1.0)
plt.colorbar(label="transmission T"); plt.xlabel("x (mm)"); plt.ylabel("y (mm)"); plt.show()
"""


# code level 3: "Write your own analysis"
OWN_NOISE_GIVEN = r"""
import numpy as np
import odin_radiography as tomo
T_std = tomo.transmission(*M.kit.images(M, "standard"))           # the transmission of module 1 (128 x 128 pixels)
T_hr = tomo.transmission(*M.kit.images(M, "high resolution"))     # the high-resolution one (512 x 512 pixels)
noise_ratio = None
"""
OWN_NOISE_SOLUTION = r"""
def noise(T, half_mm=1.0):                            # the spread of T in a 2 mm square of matrix at the center
    n = T.shape[0]
    c, h = n // 2, max(1, int(round(half_mm / tomo.pixel_mm(n))))
    return float(np.nanstd(T[c - h:c + h, c - h:c + h]))

noise_ratio = noise(T_hr) / noise(T_std)
print(f"noise: standard {noise(T_std):.4f}, high resolution {noise(T_hr):.4f}, ratio {noise_ratio:.2f}")
"""


def make(P):
    P.md(r"""
## Two setups, one trade-off

The clasts the Mars team is after are 0.1 to 0.4 mm. To see them, two things must be well below that size:

- the **pixels** of the camera, as projected on the sample;
- the **blur**. A pinhole camera makes a sharp image only if the source is a point. ODIN's beam comes through a
  pinhole of side $D$, at $L$ = 10.5 m before the sample; seen from the camera, at a distance $l$ = 5 cm behind the
  sample, each point of the sample is lit from the whole pinhole and makes a spot of size

$$\text{blur} = \frac{l \cdot D}{L}$$

  (part 3 of the introduction to ODIN). The scintillator adds its own blur (0.1 mm for the thick bright one, 0.02 mm
  for the thin one).

A smaller pinhole and a thinner scintillator with smaller pixels give a sharper image, but fewer neutrons reach each
pixel: a smaller pinhole lets fewer through, a smaller pixel collects fewer of them, and a thin scintillator stops
fewer of them. The exposures must then be longer.
""")
    P.figure("odin_pinhole.png", "The pinhole camera, seen from the side (not to scale: the blur is exaggerated).")
    P.md(r"""
**Reading the figure.** Follow the two orange lines: they leave the two edges of the pinhole (left, opening $D$),
cross at one point of the sample (middle) and go on to the camera (right). Neutrons from every part of the pinhole
pass through that point, so on the camera the point becomes a spot, the **blur**, between the two lines. The two
triangles have the same angles: the spot is to $l$ what $D$ is to $L$, hence $\text{blur} = l \cdot D / L$. A smaller
pinhole or a camera closer to the sample makes the spot smaller; a longer $L$ too, but ODIN's is fixed.
""")
    P.python("the blur", PY_BLUR)
    P.code(r"""
q.number("The blur of the high-resolution setup: $l \\cdot D / L$ with $l$ = 5 cm (sample to camera), D = 1 cm, "
         "L = 10.5 m. How many micrometers?", value=0.05 * 0.01 / 10.5 * 1e6, tol=3, unit="µm",
         mistakes=[(0.05 * 0.03 / 10.5 * 1e6, "this is the blur with the 3 cm pinhole"),
                   (0.05 * 0.01 / 10.5 * 1e3, "right, but in mm; the answer is asked in µm")],
         hints=["Put everything in meters, then convert the blur into µm."],
         explanation=f"0.05 m × 0.01 m / 10.5 m = {0.05 * 0.01 / 10.5 * 1e6:.0f} µm: three times sharper than with the "
                     "3 cm pinhole (143 µm), and below the size of the clasts.", title="Q1. The blur")
""")
    P.code(r"""
pw = M.instrument.power_mw
t = M.truth
NL = chr(10)
rows_ = [f"| Setup | Camera | Pinhole D | Blur | Neutrons per pixel and second (open beam, {pw:g} MW) |",
         "|---|---|---|---|---|",
         f"| **standard** | 128 × 128 pixels of 110 µm, thick bright scintillator | 3 cm | about 0.17 mm | "
         f"{t['rate_std_per_mw'] * pw:.0f} |",
         f"| **high resolution** | 512 × 512 pixels of 27.5 µm, thin scintillator | 1 cm | about 0.05 mm | "
         f"{t['rate_hr_per_mw'] * pw:.1f} |"]
display(Markdown(NL.join(rows_) + NL + NL +
                 f"The neutrons per pixel are computed by the twin at the power of the source now ({pw:g} MW); at the "
                 f"design power of ESS, 5 MW, they would be {5 / pw:.1f} times more."))
""")
    P.code(r"""
t = M.truth
ratio = t["rate_std_per_mw"] / t["rate_hr_per_mw"]
q.number("Read the table above: how many times **fewer neutrons per pixel and second** does the high-resolution "
         "setup give, compared with the standard one?", value=ratio, tol=0.1, rel=True,
         mistakes=[(16, "16 is the ratio of the areas of the pixels alone (110 µm against 27.5 µm); the pinhole and "
                        "the scintillator count too")],
         hints=["Divide the two numbers of the last column."],
         explanation=f"{ratio:.0f} times fewer: the pixels are 16 times smaller in area, the 1 cm pinhole lets fewer "
                     "neutrons through than the 3 cm one, and the thin scintillator stops fewer of them. Hence 600 s "
                     "instead of 20 s for the radiograph.", title="Q2. The price of sharpness")
""")
    P.md(r"""
**The measurements to take**, with the high-resolution setup:

""" + measurement_table([
        ("B1", "dark", "closed", "0 (in)", "600"),
        ("B2", "open beam", "open", "500 (out)", "3000"),
        ("B3", "meteorite at 0°", "open", "0 (in)", "600"),
    ], ("Step", "Image", "Shutter", "Stage x (mm)", "Exposure (s)")) + r"""

The open beam B2 is **five times longer** than the radiograph on purpose: it divides every image, so its own noise
is printed on all of them; the longer it is, the less noise it adds.
""")
    P.code(r"""
q.choice("Why must the **open beam** be measured much longer than the radiograph?",
         ["Every image is divided by the same open beam: its noise is printed identically on all of them, so it must "
          "be small.",
          "Because the open beam is brighter.",
          "To use more beam time.",
          "It does not matter."],
         answer=0, why={1: "It is brighter, which helps, but the point is that it is the same in every image.",
                        2: "Beam time is precious: here it is well spent.",
                        3: "In a tomography (module 4) the same open beam divides 60 images: its noise draws rings."},
         explanation="A noise that changes from image to image averages out when many images are combined; a noise "
                     "that is the same in all of them (the open beam's) does not. Long open beams (or several) are the "
                     "standard remedy.", hints=["What do all the images have in common?"], title="Q3. A long open beam")
""")
    P.measure(r"""
### Your measurements, with the panel

Card **Beam**: *Choppers* **natural (band-pass + T0)**, *Pinhole* **0.01**; card **Detector B · Camera**:
*Resolution* **high resolution (512 px, 27.5 µm)**. For each line of the table: set the *Shutter*, the *Stage x* and
the *Time*, give a title, and click **Camera image**. The twin computes the images at once (on the instrument the
three would take 70 minutes).
""", r"""
### Your measurements, in NICOS

`radiograph(t, title, pixels)` with `pixels=512`: the high-resolution camera.

```
move(choppers, 'natural', pinhole, 0.01, diffuser, 'in')
move(shutter, 'closed', stage_x, 0, stage_rot, 0)
radiograph(600, 'dark', 512)
move(shutter, 'open', stage_x, 500)
radiograph(3000, 'open beam', 512)
move(stage_x, 0)
radiograph(600, 'meteorite 0 deg', 512)
```

Your files appear below (click *Refresh my files*).
""")
    P.md(r"""
## The high-resolution radiograph

The same computation as in module 1, $T = (S - D)/(O - D)$, with your images of the high-resolution setup. The line of
the profile starts at the height where the largest clasts of this piece are (the slider moves it).
""")
    P.code("R2 = {}\nM.kit.radiograph_box(M, 'high resolution', round(M.truth['y1'] / 0.05) * 0.05, R2)")
    P.python("the high-resolution radiograph", PY_RADIOGRAPH)
    P.own(r"""
Both transmissions are loaded below. The **noise** of an image is the spread of $T$ over a uniform region: compute
the standard deviation of $T$ in a 2 mm × 2 mm square of matrix at the center, for each setup, and put in
`noise_ratio` the noise of the high-resolution image divided by that of the standard one. Is the sharper image also
noisier? Then run the test.
""", OWN_NOISE_GIVEN, "M.check('noise_ratio', noise_ratio, M.kit.noise_ratio(T_std, T_hr), 0.02, rel=True)",
          OWN_NOISE_SOLUTION, name="noise", timeout=120)
    P.md(r"""
**Reading the radiograph.** The mean transmission is the same as with the standard setup (the same rock), but small
darker and brighter specks appear, a few pixels wide: denser or lighter grains, and perhaps the clasts with hydrogen.
The image is also noisier: each pixel gets about a hundred times fewer neutrons per second, so even with an exposure
30 times longer it counts about three times fewer than in module 1. And a radiograph adds up the whole
2 mm along the beam: a speck can be one grain or several, near the front or the back. Module 4 will separate them in
depth.
""")
    P.code(r"""
t = M.truth
pw = M.instrument.power_mw
n1, n2 = t["rate_std_per_mw"] * pw * 20, t["rate_hr_per_mw"] * pw * 600
k = (n1 / n2) ** 0.5
q.number(f"**The noise of a pixel.** In module 1 an open-beam pixel counted about {n1:.0f} neutrons in 20 s; here it "
         f"counts about {n2:.0f} in 600 s. N counted neutrons fluctuate by √N. How many times larger is the relative "
         "noise of a pixel here than in module 1?", value=k, tol=0.08, rel=True,
         mistakes=[(n1 / n2, "that is the ratio of the counts; the relative noise goes as 1/√N"),
                   (1 / k, "the other way round: fewer neutrons, more relative noise")],
         hints=["The relative noise of N counts is √N / N = 1/√N.",
                "Divide 1/√N₂ by 1/√N₁, that is √(N₁/N₂)."],
         explanation=f"√({n1:.0f} / {n2:.0f}) = {k:.1f}: the image is sharper but {k:.1f} times noisier per pixel. A clast "
                     "covers many small pixels, and module 4 combines many angles: that brings the noise down again.",
         title="Q4. Sharper, but noisier")
""")
    P.further("The noise of one pixel, computed.", r"""
t = M.truth
pw = M.instrument.power_mw
r = t["rate_hr_per_mw"] * pw
NS, NO = t["t_matrix"] * r * 600, r * 3000
noise = 100 * np.sqrt(1 / NS + 1 / NO)
q.number(f"**Noise.** In the high-resolution open beam, a pixel collects about {r:.1f} neutrons per second "
         f"({pw:g} MW); the rock lets {t['t_matrix']:.2f} of them through. The radiograph lasts 600 s and the open beam "
         "3000 s. N counted neutrons fluctuate by √N. What is the relative noise of T = S / O in one pixel (%)? "
         "(Neglect the dark.)",
         value=noise, tol=0.03, rel=True, unit="%",
         mistakes=[(100 / np.sqrt(NS), "that is the noise of the radiograph alone; the open beam is counted too, and "
                                        "its noise adds"),
                   (100 / np.sqrt(NO), "that is the open beam alone")],
         hints=["The relative noise of N counts is 1/√N; for a ratio, the relative noises add in quadrature.",
                "√(1/N_S + 1/N_O): each N is the counts per second of a pixel times the counting time; the radiograph also "
                "gets only the fraction the rock lets through."],
         explanation=f"N_S = {NS:.0f}, N_O = {NO:.0f}: √(1/N_S + 1/N_O) = {noise:.2f} %. A clast of 0.3 mm lowers T by a "
                     "few %: about as much as the noise of one pixel. Combining many pixels and many angles (the "
                     "tomography) lowers the noise.", title="X1. The noise of one pixel")
""")
