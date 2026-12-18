"""Module 2 of the magnetic field: "Polarizer, field, analyzer". The polarimeter bench (kit.pol_bench,
odin_magnet_pol.js): the counts N+ and N− behind an analyzer, P0 without a field, the nine elements of the
polarization matrix predicted for a field along x, then a mystery field found from a few elements. Questions: P0,
which element stays at one, the angle from the trace."""


def make(P):
    P.md(r"""
## 1. Counts that tell a direction

On ODIN nobody watches a spin: the camera only **counts neutrons**. Two devices turn a direction into counts. Before
the sample, a **polarizer** lets through only neutrons whose spin points along a chosen axis $i$ ($x$, $y$ or $z$),
in the $+$ or the $-$ sense. After it, an **analyzer** lets through only the neutrons whose spin points along $+j$.
A spin that arrives at the analyzer at an angle passes with a probability: the closer to $+j$, the more likely.
""")
    P.code(r"""
M.kit.defs([
    ("N₊, N₋", "", "the neutrons counted behind the analyzer j, with the spin in along +i (N₊), then −i (N₋)",
     "neutrons", "22 000 and 1 000"),
    ("P_ij", "P_ij = (N₊ − N₋) / (N₊ + N₋)", "the polarization: the component j of the spin out, for the spin in along i",
     "none, between −1 and 1", "(22 000 − 1 000) / 23 000 = 0.913"),
    ("R", "R = N₊ / N₋ without a field", "the flipping ratio: right spins per wrong spin let through", "none", "22"),
    ("P₀", "P₀ = (R − 1) / (R + 1)", "the polarization without any field: what the setup gives at best", "none",
     "21 / 23 = 0.913"),
])
""")
    P.code("M.kit.maja(\"Do the tasks of B in order. Each measurement in A takes two images: the spin in along +i, then "
           "along −i, the analyzer unchanged.\")")
    P.code("M.kit.pol_bench(M)")
    P.code(r"""
_t = M.truth
q.number("Task 1 of B: without a field, what polarization P₀ does the setup give? (from the counts N₊ and N₋ of A)",
         value=_t["P0"], tol=0.004, sig=3,
         mistakes=[(1.0, "without a field the spin keeps its direction, but the polarizer is not perfect: look at N₋"),
                   (22.0, "that is the ratio N₊ / N₋: P = (N₊ − N₋) / (N₊ + N₋)"),
                   (1 / 23, "that is the share of wrong spins: P = (N₊ − N₋) / (N₊ + N₋)")],
         hints=["P = (N₊ − N₋) / (N₊ + N₋), with the two numbers written in A under the plot."],
         explanation="P₀ = (N₊ − N₋) / (N₊ + N₋) = (22 000 − 1 000) / 23 000 = 21 / 23 = 0.913. With the flipping "
                     "ratio R = N₊ / N₋ = 22: P₀ = (R − 1) / (R + 1). Every polarization measured with a sample is "
                     "divided by P₀: what is left is the turn of the field alone.",
         title="Q1. P₀")
""")
    P.md(r"""
## 2. Nine numbers

With a spin in along $x$, $y$ or $z$ and an analyzer along $x$, $y$ or $z$, there are nine measurements: the
**polarization matrix** $P_{ij}$. Task 2 of B asks you to predict it for a field along $x$, before measuring. Task 3
hides the field: find it.
""")
    P.code(r"""
M.kit.defs([
    ("φ", "φ = c λ ∫B dl", "the angle by which the field has turned the spin (module 1)", "rad", "60° = 1.05 rad"),
    ("trace", "P_xx + P_yy + P_zz", "the sum of the three diagonal elements of the matrix", "none",
     "1 + 2 cos 60° = 2"),
])
""")
    P.code(r"""
_t = M.truth
q.choice("In task 2, the field is along x. Which element of the matrix stays at 1 (divided by P₀), whatever the angle "
         "φ, and why?",
         ["P_xx: a spin along the field does not turn about it.",
          "P_yy: the spin in along y is perpendicular to the field, so it is not affected.",
          "P_zz: the beam goes along z.",
          "None: all the elements change with φ."],
         answer=0,
         why={1: "A spin perpendicular to the field is the one that turns the most: watch the sphere of A with the spin in along y.",
              2: "The direction of the beam does not matter here, only the direction of the field.",
              3: "Set the field along x and the spin in along x in A: the red arrow does not move when φ changes."},
         explanation="The spin turns about the field. A spin that points along the field is on the axis of the turn: "
                     "it stays where it is, P_xx = 1. The diagonal element that stays at 1 tells the direction of "
                     "the field. The two others, P_yy and P_zz, are cos φ.",
         hints=["In A, set the field along x and change φ with the spin in along x, then along y."],
         title="Q2. The element that stays at one")
def _phi():
    m = (M._state().get("pol_bench") or {}).get("mys")
    return float("nan") if not m else float(m["phi"])
def _tr():
    g = (M._state().get("pol_bench") or {}).get("got") or {}
    return [g.get(k) for k in ("00", "11", "22")]
def _phi_expl():
    import math
    d = _tr()
    if None in d:
        return (f"Your mystery turns the spin by φ = {_phi():.2f} rad. Measure P_xx, P_yy and P_zz in task 3: their sum "
                "is 1 + 2 cos φ.")
    s = sum(d)
    return (f"cos φ = (P_xx + P_yy + P_zz − 1) / 2 = ({d[0]:.2f} + {d[1]:.2f} + {d[2]:.2f} − 1) / 2 = {(s - 1) / 2:.3f}, so "
            f"φ = arccos({(s - 1) / 2:.3f}) = {math.acos(max(-1, min(1, (s - 1) / 2))):.2f} rad. The mystery turned by "
            f"{_phi():.2f} rad ({math.degrees(_phi()):.0f}°): the measured elements carry a little noise.")
def _phi_mist():
    import math
    p = _phi()
    return [(math.degrees(p), "that is in degrees: give radians"),
            (math.acos(max(-1, min(1, math.cos(p) * 2 + 1))) if abs(math.cos(p) * 2 + 1) <= 1 else -99,
             "the trace is 1 + 2 cos φ: subtract 1, then divide by 2")]
q.number("Task 3: from the **diagonal** of your mystery matrix, by how much does the mystery field turn the spin? "
         "In radians.",
         value=_phi, tol=0.06, sig=2, unit="rad", mistakes=_phi_mist,
         hints=["The sum of the diagonal of a rotation: P_xx + P_yy + P_zz = 1 + 2 cos φ (1 for the axis, cos φ twice)."],
         explanation=_phi_expl, title="Q3. The angle from the trace")
""")
