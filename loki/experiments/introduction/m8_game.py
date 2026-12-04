"""Module 8 of the introduction to LoKI: the game (her rule of 2026-12-02: every experiment in modules ends with a
game, as the game version of the iron exercise). Two shifts of beam time, six samples: the student chooses the
setting of each (intro_widgets.loki_game); the score goes to the questions of the module."""


def make(P):
    P.md(r"""
## Game: two shifts on LoKI

Tomas trusts you with the next two shifts of LoKI: **16 hours of beam time**, and **six samples** waiting in the
queue. For each sample, choose the setting:
- **A**: 3 m collimation, rear bank at 5 m: the most neutrons; the curve starts at Q = 0.0057 Å⁻¹;
- **B**: 5 m collimation, rear bank at 5 m: a beam twice as parallel, 5 times fewer neutrons; it also starts at
  0.0057 Å⁻¹;
- **C**: 8 m collimation, rear bank at 10 m: 12 times fewer neutrons; the curve starts at 0.0032 Å⁻¹.

Each client wants the size of its objects by the Guinier method (the first request of LoKI does it): it needs
points of the curve where $Q \times R_g < 1.3$, $R_g$ being the radius of gyration of the objects, given by Tomas.
So the smallest $Q$ of the setting must be below $1.3 / R_g$.

**Scoring**: 100 points per sample whose size is measured; 0 if the setting does not reach its $Q$ (the time is spent
all the same); a sample that does not fit in the time left is not measured. At the end, 10 points per full hour of
beam time left. A setting that answers in less time leaves time for the others.
""")
    P.code(r"""
import intro_widgets as iw
iw.loki_game(q)
""")
    P.md(r"""
**Next.** Click **Catalogue** at the top left of this page, then open *How big are these nanoparticles?*: you will
choose the collimation and the detector distance, measure silica spheres in heavy water, and read their radius from
$I(Q)$.
""")
