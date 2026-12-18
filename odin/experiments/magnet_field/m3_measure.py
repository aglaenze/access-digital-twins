"""Module 3 of the magnetic field: "Measure the polarization matrix". What the measurement needs and its beam time;
the polarized room (kit.pol_room, or NICOS): P0 without the sample, the 18 images at 0°; the matrix bench (kit.
matrix_bench): the nine maps at each wavelength, the nine curves at a point. Questions: the flipping ratio from the
student's P0, the direction from the diagonal, the wavelength."""


def make(P):
    P.md(r"""
## 1. What the measurement needs

Module 2 used one point and nine elements. On ODIN every pixel of the camera is a point, and the Timepix3 camera
times every neutron: each image holds the counts of **16 wavelengths** from 1.6 to 5.9 Å at once. The series:

1. **without the sample** (moved out of the beam): the spin in along $+y$, then $-y$, the analyzer along $y$: two
   images that give $P_0$;
2. **the polarization matrix** of the sample: the spin in along $\pm x$, $\pm y$, $\pm z$, the analyzer along $x$,
   $y$, $z$: **18 images**.
""")
    P.code(r"""
M.kit.defs([
    ("P_ij(x, y, λ)", "P_ij = (N₊ − N₋) / (N₊ + N₋), then divided by P₀",
     "the polarization matrix at each pixel (x, y) and wavelength λ: the 18 images give its 9 elements",
     "none, between −1 and 1", "P_xx = 1 where the field is along x"),
    ("P₀", "P₀ = (R − 1) / (R + 1)", "the polarization without the sample (module 2)", "none", "0.913 for R = 22"),
    ("R", "R = (1 + P₀) / (1 − P₀)", "the flipping ratio: right spins per wrong spin let through", "none", "22"),
])
""")
    P.measure(r"""
## 2. Measure

This is the polarized room: ODIN is set by Maja (natural pulse, pinhole 20 mm, polarizer and analyzer in). Measure
**P0 without the sample** first, then **the polarization matrix at 0°**, 150 s per image as at RADEN (30 s is a quick
look: four times fewer neutrons). The matrix at 90° is for module 5. B shows the 18 images as they come.
""", r"""
## 2. Measure in NICOS

You measure in **NICOS**. Set ODIN: `move(choppers, 'natural')`, `move(pinhole, 0.02)`, `move(polarizer, 'in')`.
Without the sample (`move(stage_x, 500)`), take the two images of P0: `move(spin_in, '+y', spin_out, 'y')`, then
`polarimetry(150, 'no sample +y y')`, and the same with `'-y'`. Then the sample in the beam (`move(stage_x, 0)`,
`move(stage_rot, 0)`) and the 18 images: `polarization_matrix(150, 'my sample 0 deg')`. The list below follows your
files.
""")
    P.code("M.kit.maja(\"P0 first: it is in every image, and we divide by it. And keep your hands off the guide field "
           "while the series runs: it holds the spins between the polarizer and the sample.\")")
    P.code(r"""
def _P0():
    return M.kit.mine(M, "P0")
def _R():
    p = _P0()
    return (1 + p) / (1 - p)
q.numbers("Your P₀ is written in the room (A), from your two images without the sample. What flipping ratio R does "
          "it give? Write your P₀, then compute R = (1 + P₀) / (1 − P₀).",
          [dict(label="P₀", value=0.913, f=lambda xs: _P0(), tol=0.003, sig=3,
                hint="P₀ is written in A, under the buttons, once the two images without the sample are measured"),
           dict(label="R", value=22.0, f=lambda xs: (1 + xs[0]) / (1 - xs[0]), tol=0.8, sig=3,
                hint="R = (1 + P₀) / (1 − P₀), with your P₀")],
          hints=["R = N₊ / N₋ without a sample; with P₀ = (R − 1) / (R + 1), solve for R."],
          explanation=lambda: (f"R = (1 + P₀) / (1 − P₀) = (1 + {_P0():.3f}) / (1 − {_P0():.3f}) = {_R():.1f}: the "
                               "flipping ratio of the polarizer and analyzer of RADEN, 22, given to the twin. Of 23 "
                               "neutrons let through, 22 have the right spin. A small error on P₀ makes a large one on R: "
                               "R is a poor way to quote a polarizer close to perfect."),
          title="Q1. Your P₀")
""")
    P.md(r"""
## 3. The nine maps

Press the button: the bench reads your 18 images, adds the pixels four by four (0.44 mm), and shows the nine maps of
$P_{ij}$, divided by your $P_0$, at the wavelength of the slider. Blue is $-1$, white $0$, red $+1$. **Move the
wavelength** from the shortest to the longest: watch which maps change. Then **click inside the sample**, where the
maps are most colored: B draws the elements at that point against the wavelength.
""")
    P.code("M.kit.matrix_bench(M)")
    P.code(r"""
if M.kit.coil(M):
    q.choice("Inside the coil, one diagonal element stays close to 1 at every wavelength. Which one, and what does it "
             "tell?",
             ["P_xx: the field inside the coil is along x, the axis of the coil, across the beam.",
              "P_zz: the field is along the beam.",
              "P_yy: the field is vertical, along the leads.",
              "None of them: the field turns every spin."],
             answer=0,
             why={1: "Click at the center of the coil and look at the three solid curves of B: which one stays flat?",
                  2: "A field along y would leave P_yy at 1: click inside and read P_yy at 5 Å.",
                  3: "One of the three solid curves of B stays near 1 inside the coil."},
             explanation="The spin along the field does not turn: P_xx stays at 1, so the field is along x, the axis "
                         "of the coil. P_yy and P_zz fall as cos φ, and P_yz, P_zy rise as ∓sin φ: the spin turns in "
                         "the yz plane, about x.",
             hints=["Module 2: the diagonal element of the field's direction stays at 1. Read the three solid curves of B."],
             title="Q2. The direction of the field")
else:
    q.choice("Click where the maps of the fragment are most colored. Which diagonal element stays closest to 1 there, "
             "and what does it tell?",
             ["P_zz: there the field is mostly along the beam (z), through the thickness of the fragment.",
              "P_xx: the field is across the beam, horizontal.",
              "P_yy: the field is vertical.",
              "All three fall: there is no direction."],
             answer=0,
             why={1: "Read P_xx in B at your point: does it stay at 1 at 5 Å?",
                  2: "Read P_yy in B at your point: does it stay at 1 at 5 Å?",
                  3: "Click on the part of the fragment where P_xy and P_yx are strongest: one diagonal element stays high there."},
             explanation="Where the field is strongest, P_zz stays near 1 while P_xx and P_yy fall: the spin turns about "
                         "z, the beam. P_xy and P_yx, large and of opposite signs, say the same: the spin passes from x "
                         "to y, a turn about z. Elsewhere in the fragment the direction changes: the magnet left a field "
                         "that is not uniform.",
             hints=["Module 2: the diagonal element of the field's direction stays at 1. Read the three solid curves of B."],
             title="Q2. The direction of the field")
q.choice("At your point, when the wavelength grows, the two diagonal elements that are not 1:",
         ["fall: they are cos φ, and φ = c λ ∫B dl grows with λ;",
          "rise toward 1: slow neutrons are less affected;",
          "do not change: the field is the same for all neutrons;",
          "oscillate quickly between −1 and 1."],
         answer=0,
         why={1: "Module 1: a slower neutron turns more, not less.",
              2: "The field is the same, but the time spent in it is not.",
              3: "Look at B: the solid curves are smooth over 1.6 to 5.9 Å."},
         explanation="φ = c λ ∫B dl grows with λ: the two elements go as cos φ and fall from 1. If φ passed π they would "
                     "climb back: module 5 shows when.",
         hints=["Module 1: φ = c λ ∫B dl. And module 2: the two other diagonal elements are cos φ."],
         title="Q3. The wavelength")
""")
