"""Module 3 of the anode: "Measure the three holders". What a transmission per wavelength needs; the noise of one hour
(the twin's counts) and the counting time for an error, computed by the student; the holder room (kit.room) or NICOS:
a dark, then one hour of the open beam and of each holder (histogram mode)."""


def make(P):
    P.md(r"""
## 1. What the map needs

Module 2 chose the setup: WFM with δ = 0.30 m, the pinhole of 30 mm. The Timepix3 camera times every neutron; here it
is used in its **histogram mode**: it adds up, in every pixel, the neutrons of each wavelength bin of 0.01 Å from 2.7 to
4.5 Å, instead of keeping them one by one (the twin then computes an hour of beam in seconds).

> **The symbols of this module**
>
> | Symbol | What it is | Formula | Unit | Example |
> |---|---|---|---|---|
> | $S$, $O$, $D$ | counts of a pixel in a wavelength bin: with the holder (sample), with the holder out (open beam), shutter closed (dark) | (counted) | neutrons | |
> | $T$ | transmission of a pixel at a wavelength | $T = (S - D) / (O - D)$ | (none) | 0.92 |
> | $\Sigma$ | attenuation coefficient | $\Sigma = -\ln T / d$, $d$ = 0.09 cm | cm⁻¹ | 0.93 cm⁻¹ |
> | $\sigma_r$ | error of a reduction degree read in an area: the scatter of $r$ if the count were repeated | $\sigma_r = \sigma_{1h}\sqrt{60\ \text{min} / t}$ | % | |
> | $\sigma_{1h}$ | that error after one hour (holder and open beam 1 h each), measured on the twin for each area | (B of the room) | % | |
> | $t$ | counting time of the holder, and of the open beam | | min | 60 min |

Why $\sqrt{60/t}$: the counts are random (Poisson); $N$ neutrons scatter by $\sqrt N$, so a relative error falls as
$1/\sqrt N$, and $N$ grows in proportion to $t$.
""")
    P.code(r"""
q.choice("The dark is counted for 60 s only, while the holders get an hour. Why is that enough?",
         ["Without neutrons the camera counts almost nothing: a short dark is already far quieter than the open beam "
          "it is subtracted from.",
          "The dark does not change with the wavelength, so it needs no statistics.",
          "The dark is not needed with WFM.",
          "60 s is the longest exposure of the histogram mode."],
         answer=0,
         why={1: "It is counted bin by bin like the rest; what matters is how small it is.",
              2: "Every transmission subtracts it: T = (S − D) / (O − D).",
              3: "The histogram mode counts up to 4 hours."},
         explanation="Shutter closed, the Timepix3 counts only rare noise events, about a thousandth of a count per bin "
                     "and second, against tens of neutrons per bin and second in the open beam: even known roughly, D "
                     "changes T by much less than the noise of S and O.",
         hints=["Count a dark in A and look at the image: how many neutrons?"], title="Q1. The dark")
""")
    P.measure(r"""
## 2. Plan, then measure

This is the holder room: ODIN is set as module 2 chose; you choose the **holder** on the sample changer, **in the
beam** or **out of it** (the open beam), the **shutter**, and the **time**, then count. **B** gives the error after one
hour, $\sigma_{1h}$, measured on the twin for areas of several sizes: answer Q2 and Q3 with it before you spend the
beam. Then fill the series: **a dark, then one hour each** of the open beam and of the three holders (counts of the
same kind add up).
""", r"""
## 2. Plan, then measure in NICOS

You measure in **NICOS**. Set ODIN as module 2 chose: `move(choppers, 'wfm')`, `move(wfm_delta, 0.3)`,
`move(pinhole, 0.03)`, `move(diffuser, 'in')`. The camera in histogram mode:
`tof_histogram(t, title)`. Fill the series: **a dark** (`move(shutter, 'closed')`, then `tof_histogram(60, 'dark')`),
then **one hour each** of the open beam (`move(shutter, 'open')`, `move(stage_x, 500)`,
`tof_histogram(3600, 'open beam')`) and of the three holders (`move(stage_x, 0, sample_holder, 'anode_standards_a')`,
then `'anode_standards_b'` and `'anode_loaded_700C'`, each followed by `tof_histogram(3600, '...')`). The list below follows your files.
""")
    P.code(r"""
_t = M.truth
def _tB():
    return _t["t_B_3pc_min"]
q.number("Area B, the free end of the loaded bar, is small. With its σ₁ₕ (B of the room), how long must the holder "
         "and the open beam each be counted so that σ_r = 3 %? In minutes.",
         value=_tB, tol=0.12, rel=True, unit="min", sig=2,
         mistakes=[(60 * _t["sig1h_B"] / 0.03, "σ_r falls as the square root of t: square the ratio"),
                   (60 * (0.03 / _t["sig1h_B"]) ** 2, "the ratio upside down: t = 60 min × (σ₁ₕ / σ_r)²")],
         hints=["From σ_r = σ₁ₕ √(60 min / t): t = 60 min × (σ₁ₕ / σ_r)²."],
         explanation=f"t = 60 min × (σ₁ₕ / σ_r)² = 60 × ({100 * _t['sig1h_B']:.2f} / 3)² = {_t['t_B_3pc_min']:.0f} min. "
                     "One hour each (the series below) gives area B a little better than 3 %, and the larger areas much "
                     "better.", title="Q2. How long")
q.choice("In B, a cell of 1.5 mm has about 9 times fewer cells of 0.5 mm than area B. How does its error after one hour "
         "compare?",
         ["About 3 times larger: the error falls as 1/√N, and 9 times fewer neutrons give √9 = 3 times the error.",
          "9 times larger: the error is proportional to the number of neutrons.",
          "The same: each cell is divided by its own open beam, so the size cancels.",
          "Smaller: a small cell is more uniform."],
         answer=0,
         why={1: "Compare the two σ₁ₕ in B: the ratio is near 3, not 9.",
              2: "The open beam divides the mean, not the noise: compare the numbers in B.",
              3: "Uniformity does not lower the counting noise."},
         explanation="σ ∝ 1/√N and N ∝ area: 9 times less area, 3 times the error. A map of cells of 1.5 mm will be "
                     "about three times noisier than the averages of whole areas: the map shows where, the areas say "
                     "how much.", hints=["How does the error depend on the number N of neutrons?"], title="Q3. A smaller area")
""")
    P.code("M.kit.maja(\"Counts of the same kind add up: four counts of 15 minutes are one of an hour. And don't forget to "
           "take the holder <b>out</b> of the beam for the open beam.\")")
