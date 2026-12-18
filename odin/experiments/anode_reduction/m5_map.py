"""Module 5 of the anode: "Where did the load act?". A prediction on the bent bar, the map of the student's loaded
holder, the areas and slices averaged, the profile across the height (kit.map_bench); the excess of the bent part over
the reference and its error, computed by the student; tension and compression; the clamp; the report, a choice among
sentences made of the student's own numbers."""


def make(P):
    P.md(r"""
## 1. The map

The holder "reduced at 700 °C" holds two bars reduced **together**, 5 minutes in hydrogen: the top one clamped at its
left end and pushed down at $x$ = +3 mm, the bottom one free, the **reference**. Whatever differs between them is the
work of the load. The calibration of module 4 (NiO(220) and Ni(200)) turns every cell of the image into a reduction
degree.

> **The symbols of this module**
>
> | Symbol | What it is | Formula | Unit | Example |
> |---|---|---|---|---|
> | A, B | the areas of the loaded bar: **A** between the clamp and the load point ($x$ from −7 to 3 mm), **B** beyond the load point ($x$ > 3 mm) | | | |
> | $r_A$, $r_B$, $r_\text{ref}$ | the reduction degree of area A, of area B, of the reference bar: all the neutrons of the area together, read with the calibration | $r = (h - a) / b$, mean of the two edges | % | |
> | $\sigma_A$, $\sigma_\text{ref}$ | their errors (the counting) | | % | |
> | $\Delta r$ | the excess of the bent part over the reference | $\Delta r = r_A - r_\text{ref}$ | points of % | 30 % − 27 % = 3 points |
> | $\sigma_\Delta$ | its error, two independent errors | $\sigma_\Delta = \sqrt{\sigma_A^2 + \sigma_\text{ref}^2}$ | points of % | |
> | $M(x)$ | the bending moment of the bar at $x$: how hard it is bent there | $M(x) \propto (x_\text{load} - x)$ between the clamp and the load, 0 beyond | | |
""")
    P.code("M.kit.maja(\"Predict before you look: once you have seen a map, it always looks obvious.\")")
    P.code("M.kit.read_step(M, M.kit.map_bench)")
    P.code(r"""
def _a():
    a = M._state().get("analysis") or M.kit.analysis(M) or {}
    if not a:
        raise ValueError("Your series is not complete: module 3.")
    return a["r"]
def _d():
    r = _a()
    return 100 * (r["A"][0] - r["ref"][0])
def _sd():
    r = _a()
    return 100 * (r["A"][1] ** 2 + r["ref"][1] ** 2) ** 0.5
q.number("Average area A and the reference bar in the bench (right). By how much has the bent part been reduced more "
         "than the reference, Δr = r_A − r_ref, in points of %?",
         value=_d, tol=0.15, unit="points", sig=2,
         mistakes=lambda: [(-_d(), "the order: r_A − r_ref"),
                           (100 * (_a()["A"][0] - _a()["B"][0]), "that is A − B: the question compares with the reference bar")],
         hints=["Δr = r_A − r_ref, the two values of the table on the right of the bench."],
         explanation=lambda: f"Δr = r_A − r_ref = {100 * _a()['A'][0]:.1f} − {100 * _a()['ref'][0]:.1f} = {_d():.1f} points.",
         title="Q1. The bent part")
q.number("And its error σ_Δ, from the errors of r_A and r_ref? In points of %.",
         value=_sd, tol=0.1, unit="points", sig=2,
         mistakes=lambda: [(100 * (_a()["A"][1] + _a()["ref"][1]), "independent errors add in quadrature: √(σ_A² + σ_ref²)")],
         hints=["σ_Δ = √(σ_A² + σ_ref²), the two errors of the table."],
         explanation=lambda: (f"σ_Δ = √({100 * _a()['A'][1]:.1f}² + {100 * _a()['ref'][1]:.1f}²) = {_sd():.1f} points: your "
                              f"excess is {_d() / max(_sd(), 1e-9):.1f} times its error."),
         title="Q2. Its error")
q.choice("Average the three slices of A (top, middle, bottom). Across the height of the bent part, where did the "
         "reduction go fastest?",
         ["At the top and at the bottom edges: stretched and compressed both reduced faster; the middle line, where the "
          "bar is neither, follows the reference.",
          "Only at the top, stretched: tension opens the pores, compression closes them.",
          "Only at the bottom, compressed.",
          "Evenly across the height: the hydrogen surrounds the bar."],
         answer=0,
         why={1: "Compare the bottom slice with the middle one in your table, and the profile of part 3.",
              2: "Compare the top slice with the middle one.",
              3: "The profile of part 3 is not flat: it dips in the middle."},
         explanation="The profile across the height of A has the shape of a U: high at both edges, low in the middle, where "
                     "a bent bar is neither stretched nor compressed. Makowska et al. saw the same (their figure 8): both "
                     "sides reduced faster than the center; the twin, built on that, does the same. (On the twin the "
                     "bottom edge reads a few % lower than the top: compare it with its error.)",
         hints=["Look at the profile of part 3: where is it above the reference line, where on it?"],
         title="Q3. Tension and compression")
q.choice("On the map, the reduction is strongest near the clamp and fades toward the load point. Why there?",
         ["The bending moment, so the stress, is largest at the clamp and falls to zero at the load point.",
          "The metal jaws of the clamp carry heat from the furnace into the bar.",
          "The hydrogen reaches the clamp first.",
          "It is noise."],
         answer=0,
         why={1: "The whole bar was at 700 °C.", 2: "The hydrogen surrounds the whole bar.",
              3: "It is seen in many cells together, well above the noise of a single cell."},
         explanation="For a bar clamped at one end and pushed at x_load, M(x) ∝ (x_load − x): largest at the clamp, zero at "
                     "the load point, and nothing beyond. The extra reduction follows the stress.",
         hints=["Where does a cantilever bend most? Look at the sketch of part 1."], title="Q4. Near the clamp")
""")
    P.md(r"""
## 2. Your answer to Fyr
""")
    P.code(r"""
def _rep():
    r = _a()
    A, B, R = (100 * r[k][0] for k in ("A", "B", "ref"))
    d, s = A - R, 100 * (r["A"][1] ** 2 + r["ref"][1] ** 2) ** 0.5
    return [f"The bent part reduced to {A:.0f} %, against {R:.0f} % for the reference and {B:.0f} % beyond the load "
            f"point: {d:.1f} ± {s:.1f} points more where the bar was stressed, in tension and in compression. A stack "
            "under load will reduce unevenly: plan its start for it.",
            f"The bent part reduced to {A:.0f} % and the reference to {R:.0f} %: the difference is within the "
            "uncertainty, the load has no effect.",
            f"The bent part reduced to {A:.0f} % and the reference to {R:.0f} %: the load slows the reduction down.",
            f"The free end B ({B:.0f} %) reduced more than the bent part A ({A:.0f} %): the load protects the bar."]
try:
    _opts = _rep()
except ValueError:
    _opts = ["(read your series in the bench above first, then open this module again)"] * 4
q.choice("**Your report to Fyr.** Which sentence do your own numbers support?", _opts, answer=0,
         why={1: "Compare Δr with its error σ_Δ (Q1 and Q2): how many errors is it?",
              2: "Which is larger, r_A or r_ref?",
              3: "Which is larger, r_A or r_B?"},
         explanation="Makowska et al. found 39 % in the bent part, 28 % beyond the load point and 27 % for the reference: "
                     "the stress speeds up the reduction of NiO-YSZ supports, so the reduction of a stack under load must "
                     "be planned for (load, temperature, time).",
         hints=["Your Q1 and Q2: is Δr several times σ_Δ? And is B like the reference?"], title="Q5. The report")
""")
