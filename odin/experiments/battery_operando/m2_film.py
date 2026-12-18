"""Module 2 of the battery: "Film the cycle". The camera bench (kit.camera_bench): pixels, pinhole and exposure on a
profile of the twin's model at a few hours; the student computes the pixels across the electrode, the pinhole blur and
how far the cell moves during an image. Then the camera room (kit.panel, or NICOS): dark, open beam, the pristine
cell and the film of the cycle."""


def make(P):
    P.md(r"""
## 1. Which camera?

The electrode is only 0.40 mm thick, and the lithium may not spread evenly through it: Fyr's question is precisely
whether its far side fills. To see that, the image must hold **several pixels across the 0.40 mm**, and be sharp at
that scale. ODIN has two cameras behind the scintillator (the screen that turns neutrons into light): 128 × 128
pixels of 110 µm, bright, or 512 × 512 pixels of 27.5 µm, sharp, 16 times fewer neutrons per pixel.
""")
    P.code(r"""
M.kit.symbols([
    ("D", "—", "the opening of the pinhole, the hole the beam starts from", "mm", "D = 10 mm or 30 mm"),
    ("L_p", "—", "the distance from the pinhole to the cell", "m", "L_p = 10.5 m on ODIN"),
    ("l", "—", "the distance from the cell to the camera", "m", "l = 0.05 m (5 cm)"),
    ("b", "b = l × D / L_p", "the blur of the pinhole: how wide a sharp edge of the cell spreads on the camera", "mm",
     "D = 20 mm: b = 0.05 × 20 / 10.5 = 0.095 mm"),
    ("t", "—", "the exposure: how long one image counts", "s", "t = 120 s"),
    ("Δx", "Δx = t / (35 h), t in hours", "how much x grows during one image, at the rate C/35 (x = 1 in 35 h)", "no unit",
     "t = 0.5 h: Δx = 0.5 / 35 = 0.014"),
], title="The symbols of the camera")
M.kit.maja("Try the bright camera first, with the big pinhole: it is what most users take. Does it show what Fyr asks?")
""")
    P.code("M.kit.camera_bench(M)")
    P.code(r"""
q.number("With the 128-pixel camera (pixels of 0.110 mm), how many pixels lie across the 0.40 mm of the electrode?",
         value=0.40 / 0.110, tol=0.15, sig=2,
         mistakes=[(0.110 / 0.40, "the other way round: the thickness divided by the size of a pixel"),
                   (0.40 / 0.0275, "that is the 512-pixel camera, pixels of 0.0275 mm")],
         hints=["Number of pixels = thickness of the electrode / size of one pixel, both in mm."],
         explanation="0.40 mm / 0.110 mm = 3.6 pixels: a gradient inside the electrode falls into three or four points, "
                     "each mixing the separator side with the middle. With 27.5 µm: 0.40 / 0.0275 = 14.5 pixels.",
         title="Q1. The pixels")
q.number("The blur of the pinhole b = l × D / L_p with the **30 mm** pinhole: l = 0.05 m, L_p = 10.5 m. In mm.",
         value=0.05 * 30 / 10.5, tol=0.005, unit="mm", sig=2,
         mistakes=[(0.05 * 10 / 10.5, "that is the 10 mm pinhole"), (0.05 * 0.03 / 10.5, "keep D in mm to get b in mm"),
                   (10.5 * 30 / 0.05, "l and L_p swapped")],
         hints=["b = l × D / L_p: l and L_p in the same unit (m), D in mm gives b in mm."],
         explanation="b = 0.05 m × 30 mm / 10.5 m = 0.14 mm: a third of the electrode. With 10 mm: 0.048 mm. The "
                     "scintillator adds its own blur (0.02 mm for the sharp camera, 0.1 mm for the bright one).",
         title="Q2. The blur")
q.number("The cell charges at C/35: x grows from 0 to 1 in 35 hours. By how much does x grow during one image of "
         "**120 s**?", value=120 / 3600 / 35, tol=0.0001, sig=1, rel=False,
         mistakes=[(120 / 35, "convert the exposure to hours first"), (120 / 60 / 35, "120 s is 2 minutes, but 1/30 of an hour")],
         hints=["Δx = t / 35 h, with t in hours (1 h = 3600 s)."],
         explanation="Δx = (120 / 3600) h / 35 h = 0.00095: the cell does not move during an image. Even 15 minutes "
                     "(Strobl et al. at SENJU) give Δx = 0.007.",
         title="Q3. A frozen cell")
""")
    P.measure(r"""
## 2. Film the cycle

This is the camera room. Set the camera you kept above, then take, in this order: a **dark** (shutter closed: what
the camera gives without neutrons), an **open beam** (cell out of the beam, stage x = 500 mm), the **pristine cell**
(in the beam, time 0 h), then **film the cycle**: one image every Δt from 0 to 55 h. The twin computes each image in a
second or two; the real cycle lasts 55 hours.
""", r"""
## 2. Film the cycle in NICOS

You measure in **NICOS**. Set ODIN: `move(choppers, 'natural')`, `move(pinhole, 0.01)`, `move(diffuser, 'in')`. Then,
each image with the integrating camera, `radiograph(120, 'dark', 512)` (exposure in s, title, pixels): a **dark**
(`move(shutter, 'closed')`), an **open beam** (`move(shutter, 'open')`, `move(stage_x, 500)`), the **pristine cell**
(`move(stage_x, 0)`, `move(cycle_time, 0)`), then the film: `move(cycle_time, t)` and an image, every 2.5 h up to 55 h.
The list below follows your files.
""")
    P.code(r"""
q.choice("Why is the image of the **pristine cell** (0 h) needed, when the open beam is already there?",
         ["It holds everything that does not change during the cycle (casing, steel, electrolyte, graphite): dividing "
          "the later images by it leaves only what the lithium changed.",
          "It checks that the cell is still mounted after the open beam.",
          "It replaces the dark: the camera offset is measured on it.",
          "It is not needed: the open beam gives the same information."],
         answer=0,
         why={1: "The stage moves back to 0: nothing to check there.", 2: "The dark is taken with the shutter closed.",
              3: "The open beam divides out the beam, not the cell: module 3 shows the difference."},
         explanation="T(y, t) / T(y, 0): what is there from the start cancels, the lithium that moved remains. Strobl et "
                     "al. did the same.",
         hints=["What changes between 0 h and 30 h, and what does not?"], title="Q4. The pristine cell")
""")
