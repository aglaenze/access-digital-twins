"""The game of the anode: "Fyr's bar, one night of beam". A bar of Fyr's stack test, reduced under a bending load;
3 hours of beam shared between the open beam, the standards (or those of module 3, reused) and the bar; the plan shows
its expected errors (the noise of the twin's counts, calib.json); the student measures (the fast twin, kit.game_measure)
and sends the reduction degree of the bent part and of the free part. Score: how close, and the beam left."""


def make(P):
    P.md(r"""
## Fyr's bar

Fyr's stack supplier ran a start-up test: a support bar, clamped and loaded like the one of module 5, reduced in a
real stack at another temperature and for longer. They need its reduction degree **in the bent part (A)** and **beyond
the load point (B)**, to plan the start of the stacks of the island. The bar cannot be cut.

**Your role.** You are the scientist on the night shift. Maja gives you **3 hours of beam**. You plan, measure, and
send Fyr the two reduction degrees.

**The score**, checked by the supplier on a twin bar of the same test, cut and weighed:

- for each area, **50 points** if your value is within **3 %** of the true one, **25** within 6 %;
- if both are within 6 %, **1 point for every 3 minutes of beam you did not use**.

> **The symbols of this game**
>
> | Symbol | What it is | Formula | Unit |
> |---|---|---|---|
> | $t_\text{bar}$, $t_\text{ob}$, $t_\text{std}$ | counting times: the bar, the open beam, each holder of standards | | min |
> | $n$ | the cells of 0.5 mm of an area | A: 19 × 11 = 209; B: 7 × 11 = 77 | |
> | $\sigma_1$ | the error of $r$ in one cell of 0.5 mm, bar and open beam 1 h each (module 3) | (the twin's counts) | % |
> | $\sigma_r$ | the expected error of an area | $\sigma_r^2 = \tfrac12\sigma_1^2\,(60/t_\text{bar} + 60/t_\text{ob})/n$ + (the line of the standards) | % |
""")
    P.code("M.kit.maja(\"We need both within 3 %. And the beam you leave goes to the next user: spend it where it counts.\", \"Fyr\")")
    P.md(r"""
### 1. Plan, then measure

In **A**, share the beam and read the expected errors before spending anything. Answer Q1 to Q3 with the plan, then
**Measure**.
""")
    P.code("M.kit.game_bench(M)")
    P.code(r"""
q.choice("In A, shorten the open beam from 60 to 10 minutes, the rest unchanged. What happens to the expected errors, "
         "and why?",
         ["They grow: every transmission is divided by the open beam, so its noise counts as much as the bar's.",
          "Nothing: the open beam is the same for all the areas, its noise cancels.",
          "They fall: less beam, less noise.",
          "The measurement becomes impossible."],
         answer=0,
         why={1: "Try it in A. The pixels of area A and of the standards are different pixels: their open-beam noise is "
                 "independent.",
              2: "Fewer neutrons never lower the noise.",
              3: "A short open beam still gives a transmission, only noisier."},
         explanation="T = (S − D) / (O − D): the open beam O is in every transmission, and its counts in the pixels of an "
                     "area are as random as those of the bar. With the same time for both, each brings half the "
                     "variance: the ½ (60/t_bar + 60/t_ob) of the formula.",
         hints=["Look at the formula of σ_r in the box: where does t_ob appear?"], title="Q1. The open beam")
q.choice("With the same plan, area B always has a larger expected error than area A. Why, and what follows?",
         ["B has 77 cells against 209: fewer neutrons, σ ∝ 1/√n; B decides how long the bar must be counted.",
          "B is less reduced, so its edges are smaller.",
          "B is farther from the clamp.",
          "B is beyond the load point, so its stress adds noise."],
         answer=0,
         why={1: "The error of an area depends on its neutrons, not on its r (module 3).",
              2: "The distance changes the reduction, not the counting.",
              3: "Stress changes r, not the counting noise."},
         explanation="σ_r ∝ 1/√n: √(209/77) = 1.65 times the error of A. To bring B within 3 %, the bar must be counted "
                     "long enough for B; A then comes better for free.",
         hints=["Count the cells: n in the box."], title="Q2. The small area")
q.choice("You counted the standards in module 3, with the same setup. Can you reuse them tonight?",
         ["Yes: standards measured with the same setup are still standards; reusing them saves their beam for the bar "
          "and the open beam.",
          "No: standards must be measured the same night as the sample, or they do not count.",
          "No: the standards change with each measurement.",
          "Yes, but then the open beam is not needed."],
         answer=0,
         why={1: "The calibration line depends on the bars and the setup, not on the night.",
              2: "The standards were frozen after their reduction: they do not change.",
              3: "The bar of tonight still needs its own open beam: T = (S − D) / (O − D)."},
         explanation="The line h = a + b r belongs to the standards and the setup (WFM, pinhole, camera). With the same "
                     "setup, the standards of module 3 still give it, with their own error. Tick the box in A: the hours "
                     "of the standards go to the bar and the open beam. A real beamtime checks it with a short count of "
                     "one standard.",
         hints=["What does the calibration line depend on?"], title="Q3. Reuse")
""")
