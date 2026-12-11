"""Module 6 of the nanoparticles: the game, "The night shift" (loki/loki_games.py): three vials X, Y, Z of Fyr's three
lines, one night of beam time, a verdict and a radius for each vial, a score. Like the game version of the first ODIN
exercise (odin_games.py: unknown metals within a beamtime budget)."""
BUDGET_S = 900          # = loki_games.BUDGET_S (the beam time of the night)


def make(P):
    P.md(rf"""
## The night shift

Late in the evening, Fyr calls again: its **three production lines** have each sent one vial of nanoparticles in D₂O,
and the labels only say **X, Y and Z**. Each vial must be released or rejected by tomorrow morning (radius between 4.5
and 5.5 nm), and Tomas has gone home. You have LoKI for the night, with his settings (3 m collimation, rear bank at
5 m), and **{BUDGET_S} s of beam time**: every count uses it, the empty beam and the D₂O too.

**The score**: 100 points for each right verdict; 50 more when the radius you give for a vial is one that a correct
analysis of your data can give; and **1 point for every 10 s of beam time left** (only with at least one right
verdict: no points for answering at random). The first report of a night is the one scored; a new night draws the
vials again.

Before you start, plan your night.
""")
    P.code(r"""
q.choice("Which plan for the night?",
         ["One empty beam and one D₂O, then each vial: the references serve the three vials, as they were measured in "
          "the same configuration.",
          "An empty beam and a D₂O before each vial: three of each, so that each vial has its own fresh references.",
          "Only the three vials: the references are not needed tonight.",
          "Only one vial, for as long as possible: the three lines make the same particles, so one radius serves all."],
         answer=0, why={1: "The empty beam and the solvent do not change between the vials: measuring them three times "
                           "wastes beam time.",
                        2: "Without them, no transmission and no subtraction of the solvent: no I(Q) in absolute units, "
                           "no reliable radius.",
                        3: "Nothing says that the three lines make the same particles: that is what Fyr asks."},
         explanation="Same configuration, same solvent, same cells: one empty beam and one D₂O serve all the vials. The "
                     "beam time saved goes to the vials, or to the bonus.",
         hints=["Does the solvent change between the vials?"], title="Q1. The plan")
q.choice("Module 1 counted the batch for 300 s and found its radius with an uncertainty well below 1 Å. Tonight you "
         "count a vial for 75 s. How large do you expect the uncertainty of its radius?",
         ["About twice as large: 4 times fewer neutrons, and the uncertainty goes as 1/√N.",
          "4 times larger: 4 times fewer neutrons, and the uncertainty goes as 1/N.", "The same.",
          "Too large to decide anything: the radius is lost in the noise after only 75 s."],
         answer=0, why={1: "The uncertainty goes as 1/√N, not 1/N: √4 = 2.",
                        2: "Fewer neutrons always mean a larger statistical uncertainty.",
                        3: "Twice a fraction of an Å is still far smaller than the distance to the limits of the window, "
                           "for a vial in the middle or far outside."},
         explanation="√(300/75) = 2: still a small fraction of the window. Counting less is fine as long as the radius "
                     "stays far from the limits compared with its uncertainty; a vial close to a limit would need more. (That is the "
                     "real LoKI. In this twin the uncertainty barely changes between 75 and 300 s: beyond a few seconds, "
                     "its precision is limited by the simulation itself (a finite number of neutron paths, about 0.7 % "
                     "of noise per Q bin), as a real experiment ends up limited by calibration and background.)",
         hints=["Counting statistics: uncertainty ∝ 1/√N."], title="Q2. How long per vial?")
""")
    P.md(r"""
### Your night

Measure, analyze each vial (the page reduces it with the last D₂O and empty beam you measured, and fits the sphere
model), then send your report. Read the uncertainty of each radius before you decide.
""")
    P.code("import loki_games\nloki_games.page(M, q)")
