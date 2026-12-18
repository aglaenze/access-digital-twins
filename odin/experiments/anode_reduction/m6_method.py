"""Module 6 of the anode (MSc): "A method Fyr can trust". With the student's own files (kit.method_bench): the four
calibration lines and the overlapping edges; edge heights against a fit of the whole spectrum, and the beam it saves
(computed by the student); the scatter of the cells against their size, predicted by the student for 1.5 mm."""


def make(P):
    P.md(r"""
## 1. Three choices of a method

Fyr's supplier will send many more supports. A method must say which edges it reads, how it turns them into $r$, and
how small a region it can trust. Your own data decide.

> **The symbols of this module**
>
> | Symbol | What it is | Formula | Unit | Example |
> |---|---|---|---|---|
> | rms off the line | how far the four standards sit from their calibration line, in units of $r$ | $\sqrt{\tfrac12 \text{(sum over the 4 standards of } ((h - a - b\,r)/b)^2)}$ (2 = 4 points − 2 parameters) | % of $r$ | |
> | whole spectrum | $r$ fitted on every bin from 2.8 to 4.4 Å | $\Sigma(\lambda) = \Sigma_0(\lambda) + r\,(\Sigma_{92}(\lambda) - \Sigma_0(\lambda)) / 0.92$, $\Sigma_0$ and $\Sigma_{92}$ your standards 0 and 92 % | % | |
> | $\sigma_e$, $\sigma_w$ | the error of $r$ by the edge heights, by the whole spectrum | (B of the bench) | % | |
> | $s$ | the side of a square cell of the map | | mm | 0.5 to 2.5 mm |
> | scatter | how much the cells of the reference bar differ from each other: their standard deviation (the bar is uniform: it is noise) | $\sqrt{\text{(sum over the } n \text{ cells of } (r_i - \bar r)^2) / (n - 1)}$ | % | |
""")
    P.code("M.kit.read_step(M, M.kit.method_bench)")
    P.code(r"""
q.choice("In A, the edges Ni(111) and NiO(200) sit farthest from their lines, and their reduction degrees disagree "
         "most. Why?",
         ["They are only 0.11 Å apart: the band read above Ni(111) is the band read below NiO(200), so each height picks "
          "up the other edge.",
          "Ni(111) is a weak edge of nickel.",
          "Neutrons of 4 Å are absorbed by nickel.",
          "The resolution of WFM is worse at 4 Å."],
         answer=0,
         why={1: "In module 1 it is one of the strongest jumps of Ni.",
              2: "Absorption is smooth in λ: it makes no edge.",
              3: "The relative resolution of WFM is about the same over the band (module 2)."},
         explanation="The two heights are read on bands that touch (module 4, A): what one edge gains, the other loses. "
                     "Overlapping edges must be separated by a model of both, or used as a pair; the method keeps "
                     "NiO(220) and Ni(200), alone in their bands.",
         hints=["Choose Ni(111) in the calibration bench of module 4 and look where its two bands sit."],
         title="Q1. Overlapping edges")
def _u():
    a = M._state().get("analysis") or M.kit.analysis(M)
    import numpy as np
    return a
def _gain():
    a = _u()
    use = ("NiO(220)", "Ni(200)")
    e = (sum((a["herr"]["ref"][k] / abs(a["cal"][k][1])) ** 2 for k in use)) ** 0.5 / 2
    return (e / a["unmix"]["ref"][1]) ** 2
q.number("In B, take the reference bar: σ_e by the edge heights, σ_w by the whole spectrum. To reach σ_w with the edge "
         "heights, how many times longer would you have to count?",
         value=_gain, tol=0.1, rel=True, unit="times", sig=2,
         mistakes=lambda: [(_gain() ** 0.5, "the error falls as the square root of the time: square the ratio"),
                           (1 / _gain(), "the ratio upside down: (σ_e / σ_w)²")],
         hints=["σ ∝ 1/√t: to divide σ by k, count k² times longer; here k = σ_e / σ_w."],
         explanation=lambda: (f"(σ_e / σ_w)² = {_gain():.1f}: the whole spectrum uses every bin of 2.8 to 4.4 Å, the edge "
                              "heights only four bands. It saves that much beam, as long as the bar and the standards are "
                              "made alike (porosity, texture): it assumes that Σ(λ) changes with r exactly as between "
                              "the standards. Compare the values of A, B and the reference by the two methods in B."),
         title="Q2. The method")
def _sc05():
    import numpy as np
    a = _u()
    m = np.array([[np.nan if v is None else v for v in row] for row in a["maps"]["1"]], float)
    x0, x1, y0, y1 = M.kit.AREAS["ref"]
    F, w = a["field"], a["cell"]
    xs = -F + w * np.arange(m.shape[1])
    ys = -F + w * np.arange(m.shape[0])
    sel = m[(ys >= y0 - 1e-6) & (ys + w <= y1 + 1e-6)][:, (xs >= x0 - 1e-6) & (xs + w <= x1 + 1e-6)]
    return 100 * float(np.nanstd(sel, ddof=1))
q.number("In C, measure the scatter of the cells of 0.5 mm. Before clicking 1.5 mm: what scatter do you expect for "
         "cells of 1.5 mm? In %.",
         value=lambda: _sc05() / 3, tol=0.12, rel=True, unit="%", sig=2,
         mistakes=lambda: [(_sc05() / 9, "9 times the neutrons, but the noise falls as the square root: 1/√9"),
                           (_sc05() / 3 ** 0.5, "the cell is 3 times wider and 3 times higher: 9 times the area")],
         hints=["noise ∝ 1/√N, and N ∝ the area of the cell, s²: so noise ∝ 1/s."],
         explanation=lambda: (f"scatter(1.5 mm) = scatter(0.5 mm) × 0.5 / 1.5 = {_sc05():.1f} % / 3 = {_sc05() / 3:.1f} %. "
                              "Click 1.5 mm in C to check. Across the 6 mm height, the bent bar goes from tension to "
                              "compression: cells of 1.5 mm still show the U of module 5 with four cells; for the "
                              "numbers, average whole areas."),
         title="Q3. The cells")
""")
