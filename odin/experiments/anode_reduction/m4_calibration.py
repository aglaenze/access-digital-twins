"""Module 4 of the anode: "Calibrate on the standards". Why standards; the heights of the edges read on the student's
four standards, the line dragged then the best line, the reference bar read on the plot (kit.cal_bench); the
reduction degree of the reference bar computed by the student, edge by edge, then the mean."""


def make(P):
    P.md(r"""
## 1. From a height to a reduction degree

Module 1 showed that the height of an edge grows (Ni) or shrinks (NiO) in proportion to $r$. To turn a height into a
reduction degree, we need the line that links them for **these** bars on **this** instrument: the standards, weighed
at 0, 11, 52 and 92 %, give it.

> **The symbols of this module**
>
> | Symbol | What it is | Formula | Unit | Example |
> |---|---|---|---|---|
> | $h$ | height of an edge: how much $\Sigma$ drops across it | $h = \overline{\Sigma}_\text{below} - \overline{\Sigma}_\text{above}$: the mean of $\Sigma$ in a band just below the edge (blue in A) minus the mean in a band just above (orange) | cm⁻¹ | NiO(220) of the 0 % standard: about 0.17 cm⁻¹ |
> | $r$ | reduction degree, here as a fraction | | (none) | 0.52 for 52 % |
> | $a$, $b$ | the calibration line of an edge: its height at $r = 0$, and how much it changes from $r = 0$ to $r = 1$ | $h = a + b\,r$ | cm⁻¹ | |
> | $r$ of a bar | the reduction degree read with one edge | $r = (h - a) / b$ | (none) | |
""")
    P.code(r"""
q.choice("The heights of the edges could be computed from the crystal structures of NiO and Ni (module 1). Why measure "
         "standards of known reduction instead?",
         ["The real heights also depend on the porosity, the texture, the size of the grains and the resolution of the "
          "instrument: standards made and measured the same way include all of that.",
          "The crystal structures of NiO and Ni are not known well enough.",
          "To save beam time.",
          "The standards are needed to find where the edges are."],
         answer=0,
         why={1: "NiO and Ni are among the best-known crystals.",
              2: "Standards cost beam: two holders of an hour each in module 3.",
              3: "The positions are 2d of each crystal (module 1): known."},
         explanation="A computed height assumes a perfect powder of known density. The bars are porous, their grains may "
                     "share an orientation (texture), and the edge is blurred by the resolution of WFM. Standards that "
                     "are made like the bars and measured with the same setup carry all of this into the line: Makowska "
                     "et al. weighed theirs before and after reduction.",
         hints=["Besides the amount of a crystal, what else changes the height of a jump, in a real bar on a real instrument?"],
         title="Q1. Why standards")
""")
    P.md(r"""
## 2. Your calibration

Press **Read my series**: the bench reads your files (a minute the first time). In **A**, choose an edge: the bands
where its height is read are shaded. In **B**, drag the line through your four standards, compare it with the best
line, then read the reference bar on the plot. Do **NiO(220)** and **Ni(200)**, the two edges of the method; then the
other two if you like.
""")
    P.code("M.kit.read_step(M, M.kit.cal_bench)")
    P.code(r"""
def _abh(edge):
    a = M._state().get("analysis") or M.kit.analysis(M) or {}
    if not a:
        raise ValueError("Your series is not complete: module 3.")
    return a["cal"][edge][0], a["cal"][edge][1], a["heights"]["ref"][edge]
def _r(edge):
    a, b, h = _abh(edge)
    return 100 * (h - a) / b
def _r_expl(edge):
    def f():
        a, b, h = _abh(edge)
        return (f"r = (h − a) / b = ({h:.4f} − ({a:.4f})) / ({b:.4f}) = {(h - a) / b:.3f} = {100 * (h - a) / b:.1f} %. "
                "On the plot of B, it is where the dashed line of the reference bar meets the green line.")
    return f
def _r_mist(edge):
    def f():
        a, b, h = _abh(edge)
        return [((h + a) / b * 100, "the line is h = a + b r: subtract a, r = (h − a) / b"),
                (100 * (h - a) * b, "divide by b, do not multiply"), ((h - a) / b, "that is a fraction: × 100 for %")]
    return f
for _k, _n in (("NiO(220)", "Q2"), ("Ni(200)", "Q3")):
    q.number(f"With the best line of **{_k}** (B: a and b under the plot) and the height h of the reference bar on this "
             "edge, what is the reduction degree of the reference bar? In %.",
             value=(lambda k=_k: _r(k)), tol=0.3, unit="%", sig=3, mistakes=_r_mist(_k),
             hints=["From h = a + b r: r = (h − a) / b. Mind the signs of a and b."],
             explanation=_r_expl(_k), title=f"{_n}. The reference bar, by {_k}")
def _mean():
    return 0.5 * (_r("NiO(220)") + _r("Ni(200)"))
q.number("The method of Makowska et al. takes the mean of the two edges. What is the reduction degree of the reference "
         "bar, in %? (Use your answers to Q2 and Q3.)",
         value=_mean, tol=0.3, unit="%", sig=3,
         hints=["The mean of the two values: (r₁ + r₂) / 2."],
         explanation=lambda: (f"r = ({_r('NiO(220)'):.1f} + {_r('Ni(200)'):.1f}) / 2 = {_mean():.1f} %. Makowska et al. "
                              "found 27 % for this bar, reduced 5 minutes at 700 °C without load. One edge shrinks and "
                              "the other grows with r: their errors are independent, and the mean is better than either."),
         title="Q4. The method")
""")
