"""Module 3 of the nanoparticles: the Guinier law (kit.guinier_bench: the student drags the window of the fit on their
own Guinier plot, computes Rg and Q_max·Rg of each fit kept, sees where Rg stops depending on the window, chooses
their Rg), then the radius of a sphere and which step assumes a shape. Rebuilt on 2026-12-17 with a bench; the
questions of the former module are kept."""


def make(P):
    P.md(r"""
## 1. The Guinier law

At small $Q$, for dilute particles of **any shape**, all alike, the scattering curve follows the law found by André
Guinier in 1939:

$$I(Q) \approx I(0)\, e^{-Q^2 R_g^2 / 3} \qquad\Longrightarrow\qquad \ln I = \ln I(0) - \frac{R_g^2}{3}\, Q^2$$

The law holds only while $Q\,R_g$ stays small: in practice $Q\,R_g < 1.3$.
""")
    P.code(r"""
M.kit.symbols([
    ("Rg", "Rg² = (1/V) × (integral over the particle of d² dV)", "the radius of gyration: the root-mean-square "
     "distance d of the points of the particle from its center (as for a moment of inertia)", "Å",
     "a full sphere of R = 50 Å: Rg = 38.7 Å"),
    ("I(0)", "", "the intensity extrapolated to Q = 0", "cm⁻¹ sr⁻¹", "about 4 cm⁻¹ sr⁻¹"),
    ("b", "ln I = a + b Q²", "the slope of the straight line fitted to ln I against Q²; so b = −Rg² / 3 and "
     "Rg = √(−3 b)", "Å²", "b = −500 Å²: Rg = √1500 = 38.7 Å"),
    ("Qₘₐₓ", "", "the end of the window of the fit: the largest Q of the points used", "Å⁻¹", "0.030 Å⁻¹"),
    ("Qₘₐₓ · Rg", "", "how far the window goes, in units of the size: the law holds while it stays below 1.3",
     "(no unit)", "0.030 × 38.7 = 1.16"),
])
q.choice("In a Guinier plot (ln I against Q²), the first points fall on a straight line. What does its **slope** give?",
         ["−Rg²/3: the steeper the line, the larger the particles.", "ln I(0), the height of the curve at Q = 0.",
          "The volume fraction of the particles.", "−Rg: the slope is the radius of gyration itself."],
         answer=0, why={1: "ln I(0) is where the line crosses the axis Q² = 0, not its slope.",
                        2: "The amount of particles sets the height, I(0), not the slope.",
                        3: "The exponent is −Q²Rg²/3: the slope is −Rg²/3, so Rg = √(−3 × slope)."},
         explanation="ln I = ln I(0) − (Rg²/3) Q²: a straight line in Q², of slope b = −Rg²/3. So Rg = √(−3 b).",
         hints=["Take the logarithm of I(0)·exp(−Q²Rg²/3): what multiplies Q²?"], title="Q1. The Guinier plot")
""")
    P.md(r"""
## 2. Find the window yourself

Your own curve, as $\ln I$ against $Q^2$. The bench fits a straight line on the points inside the window (each
weighted by its error bar) and gives its slope $b$; you compute $R_g$ and $Q_{max} R_g$ for every fit you keep.
""")
    P.code("M.kit.guinier_bench(M)")
    P.code(r"""
_rg_lo, _rg_hi = M.kit.accept(M, "rg")
def _rg():
    v = M.kit.guinier_mine(M)                  # the student's choice when a correct fit of their data can give it
    return v if (v == v and _rg_lo <= v <= _rg_hi) else float(M.kit.guinier(M)["rg"])
def _rg_expl():
    v = M.kit.guinier_mine(M)
    if v != v:
        return "Choose your fit in B of the bench first (click a point): its Rg is your answer."
    ok = _rg_lo <= v <= _rg_hi
    return (f"You chose Rg = {v:.1f} Å. " + ("A correct Guinier fit of your data gives between "
            f"{_rg_lo:.1f} and {_rg_hi:.1f} Å: yours is one of them." if ok else
            f"A correct Guinier fit of your data gives between {_rg_lo:.1f} and {_rg_hi:.1f} Å: choose a window that ends "
            "below Qₘₐₓ · Rg = 1.3, with enough points."))
q.number("Which **radius of gyration** $R_g$ did you choose in B (Å)?",
         value=_rg, tol=0.01, rel=True, sig=3, unit="Å", calc=False,
         mistakes=lambda: [(M.kit.guinier_mine(M) / 0.7746, "that is R, not Rg"),
                           (M.kit.guinier_mine(M) / 10, "in nm; the answer is asked in Å")],
         hints=["The highlighted point of B: the fit you clicked."], explanation=_rg_expl, title="Q2. Your radius of gyration")
def _R():
    v = M.kit.guinier_mine(M)
    return (v if v == v else _rg()) / 0.6 ** 0.5
q.number("For a full sphere $R_g = \sqrt{3/5}\,R$. Which radius $R$ (Å) does your $R_g$ give?",
         value=_R, tol=0.015, rel=True, sig=3, unit="Å",
         mistakes=lambda: [(_rg() * 0.6 ** 0.5, "you multiplied by √(3/5); R = √(5/3)·Rg"), (_R() / 10, "in nm; the answer is asked in Å"),
                           (_rg(), "this is Rg; R = √(5/3)·Rg")],
         hints=["Solve Rg = √(3/5)·R for R: divide your Rg by √(3/5) = 0.775."],
         explanation=lambda: f"R = Rg / √(3/5) = {_R() * 0.6 ** 0.5:.1f} / 0.775 = {_R():.1f} Å.", title="Q3. From Rg to the radius")
q.choice("Which step needs an assumption on the **shape** of the particles: the Guinier fit, or turning Rg into a "
         "radius? (C of the bench)",
         ["Turning Rg into a radius (R = √(5/3)·Rg holds for full spheres only)",
          "The Guinier fit (the straight line of ln I versus Q² holds for spheres only)",
          "Both (the Guinier law and R = √(5/3)·Rg are both laws of spheres)",
          "Neither (Rg and R are both sizes that hold for any shape)"],
         answer=0, why={1: "The Guinier law holds at small Q for particles of any shape: it gives Rg whatever the shape.",
                        2: "The Guinier fit does not assume a shape.",
                        3: "Look at C: the same Rg makes a sphere, a shell and a rod of very different sizes."},
         explanation="Rg is a size for any shape; a radius needs a model of the shape. Module 4 tests the shape on the "
                     "whole curve.", hints=["In C, is R the same for the sphere and the shell of the same Rg?"],
         title="Q4. Which one assumes a shape?")
""")
    P.further("Find the Guinier range again, with the model builder (no code to write). In the builder below: choose "
              "the plot that turns the Guinier law into a straight line, then the range of Q, and press **Fit**.", r"""
import model_builder as mb
q_b, I_b, dI_b = M.kit.iq(M)[:3]
guinier_b = mb.GuinierBuilder(q_b, I_b, dI_b)
q.choice("Which plot turns the Guinier law I = I(0)·exp(−Q²Rg²/3) into a straight line, and what gives Rg?",
         ["ln I against Q²: a straight line of slope −Rg²/3.",
          "I against Q: a straight line of slope −Rg.",
          "log I against log Q: a straight line of slope −4.",
          "ln I against Q: a straight line of slope −Rg/3."],
         answer=0, why={1: "I falls as an exponential of Q², not as a line in Q.",
                        2: "A slope of −4 in log-log is Porod's law, at large Q, not the Guinier law.",
                        3: "The exponent contains Q², not Q."},
         explanation="ln I = ln I(0) − (Rg²/3)·Q²: against Q² a straight line; its slope gives Rg = √(−3 × slope).",
         hints=["Take the logarithm of both sides of the law: what is ln I a linear function of?"],
         title="X1. The straight line")
""")
