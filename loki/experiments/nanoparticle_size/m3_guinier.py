"""Module 3 of the nanoparticles: the Guinier analysis, Rg, the radius of a sphere. Texts from the former loki/gen_student_page.py (deleted 2026-12-04)
(part 3, Q1-Q3)."""

PY_GUINIER = r"""
import numpy as np
import loki_reduction as red, loki_analysis as la
FOLDER = "@FOLDER@"                 # the folder of your proposal
rows = [r for r in red.measurements(FOLDER) if r.get("collimation") == "3m" and r.get("detector_m") == 5.0]
last = lambda kind: FOLDER + "/" + [r for r in rows if r["kind"] == kind][-1]["file"]
sample, solvent, empty = last("sample"), last("solvent"), last("empty beam")
res = red.reduce(sample, background=solvent, empty_beam=empty, banks=[f"loki_detector_{i}" for i in range(9)])
groups = red.combine(res, float(red.lnx.read_twin(sample)["sample_thickness_m"]) * 100)
q, I, dI = (np.concatenate([g[k] for g in groups.values()]) for k in range(3))
o = np.argsort(q); q, I, dI = q[o], I[o], dI[o]
g = la.guinier(q, I, dI)            # straight line of ln I against Q², fitted where Q·Rg < 1.3 (found iteratively)
print(f"Rg = {g['rg']:.1f} ± {g['drg']:.1f} Å ({g['mask'].sum()} points); sphere: R = {g['rg'] / np.sqrt(0.6):.1f} Å")
"""


def make(P):
    P.md(r"""
## The Guinier law

At small $Q$, for particles of **any shape** (dilute, all alike), the scattering curve follows the law found by André
Guinier in 1939:

$$I(Q) \approx I(0)\, e^{-Q^2 R_g^2 / 3} \qquad\Longrightarrow\qquad \ln I = \ln I(0) - \frac{R_g^2}{3}\, Q^2$$

$R_g$, the **radius of gyration**, is the root-mean-square distance of the points of the particle from its center (as
for the moment of inertia in mechanics). Plotted as $\ln I$ against $Q^2$ (a **Guinier plot**), the first points fall
on a straight line whose slope is $-R_g^2/3$. The law holds only while $Q R_g$ is small: the fit keeps the points with
$Q R_g < 1.3$ (the fit finds $R_g$, then the range, then $R_g$ again, until they agree).

For a full sphere of radius $R$, $R_g = \sqrt{3/5}\,R$, so $R = \sqrt{5/3}\,R_g \approx 1.29\,R_g$.
""")
    P.code(r"""
q.choice("In a Guinier plot (ln I against Q²), the first points fall on a straight line. What does its **slope** give?",
         ["−Rg²/3: the steeper the line, the larger the particles.", "ln I(0), the height of the curve at Q = 0.",
          "The volume fraction of the particles.", "−Rg: the slope is the radius of gyration itself."],
         answer=0, why={1: "ln I(0) is where the line crosses the axis Q² = 0, not its slope.",
                        2: "The amount of particles sets the height, I(0), not the slope.",
                        3: "The exponent is −Q²Rg²/3: the slope is −Rg²/3, so Rg = √(−3 × slope)."},
         explanation="ln I = ln I(0) − (Rg²/3) Q²: a straight line in Q², of slope −Rg²/3. So Rg = √(−3 × slope).",
         hints=["Take the logarithm of I(0)·exp(−Q²Rg²/3): what multiplies Q²?"], title="Q1. The Guinier plot")
""")
    P.code(r"""
btn_g = w.Button(description="Guinier fit", button_style="success", icon="chart-line", layout=w.Layout(width="auto"))
img_g, txt_g = live_view.FigureImage(), w.HTML()
G = {}
def fit_g(_=None):
    try:
        q_, I_, dI_, _, _ = M.kit.iq(M, say=lambda s: setattr(txt_g, "value", s))
        g = M.kit.guinier(M)
    except Exception as e:
        txt_g.value = f"Not possible yet: {e}"
        return
    if not g:
        txt_g.value = "Not enough points at small Q."
        return
    G.update(g)
    m = g["mask"]; show = (q_ < 2.5 * g["q_max"]) & (I_ > 0)
    with img_g:
        fig, ax = plt.subplots(figsize=(7, 4.4))
        ax.errorbar(q_[show] ** 2, np.log(I_[show]), dI_[show] / I_[show], fmt="o", ms=3, color="0.6", lw=0.8,
                    label="measured")
        ax.errorbar(q_[m] ** 2, np.log(I_[m]), dI_[m] / I_[m], fmt="o", ms=3, color="tab:blue", lw=0.8,
                    label="used: Q·Rg < 1.3")
        x2 = np.linspace(0, (q_[show] ** 2).max(), 50)
        ax.plot(x2, g["a"] + g["b"] * x2, "r-", label=f"fit: Rg = {g['rg']:.1f} Å")
        ax.set(xlabel="Q² (Å⁻²)", ylabel="ln I", title="Guinier plot"); ax.legend(); ax.grid(alpha=0.3)
        plt.tight_layout()
    txt_g.value = (f"<b>Rg = {g['rg']:.1f} ± {g['drg']:.1f} Å</b> ({m.sum()} points, Q < {g['q_max']:.4f} Å⁻¹) → "
                   f"sphere radius R = √(5/3)·Rg = <b>{g['rg'] / np.sqrt(0.6):.1f} Å</b>")
btn_g.on_click(fit_g)
display(w.VBox([btn_g, txt_g, img_g]))
fit_g()
""")
    P.python("the Guinier fit", PY_GUINIER)
    P.md(r"""
**Reading the Guinier plot.** Gray: the measured points at small $Q$; blue: those used, where the law holds; red: the
straight line fitted. Beyond the blue points the gray ones bend away from the line: there $Q R_g$ is too large, the
law no longer holds. The steeper the line, the larger the particles.
""")
    P.own(r"""
The radius of gyration of your fit is `Rg` (in Å, set by the cell below). Compute the radius `R` (in Å) of a full
sphere with that radius of gyration. Then run the test.
""", "Rg = G.get('rg')\nprint('Rg =', Rg)\nR = None",
          "M.check('R', R, Rg / np.sqrt(0.6), 0.005, unit='Å', rel=True)", "R = Rg * np.sqrt(5 / 3)")
    P.code(r"""
t = M.truth
rg_true = t["rg"]
rg_lo, rg_hi = M.kit.accept(M, "rg")       # every value a correct Guinier fit of these data can give
q.number("Your Guinier analysis gives the **radius of gyration** $R_g$ of the particles. Which value do you find (Å)?",
         calc=False, value=rg_true, accept=(rg_lo, rg_hi), unit="Å",
         mistakes=[(t["radius"], "the radius R of the sphere, not its radius of gyration"),
                   (rg_true / 10, "in nm; the answer is asked in Å (1 nm = 10 Å)")],
         hints=["Read the result of the Guinier fit (the straight line of ln I against Q²).",
                "Take Rg, not the radius R of the sphere, and give it in Å."],
         explanation=f"The exact value for these particles is {rg_true:.1f} Å. A correct fit lands a little off it: the "
                     "counting noise of the lowest Q, and the resolution of the instrument (spread of wavelengths, size "
                     "of the beam), which smears the curve and makes the particles look slightly larger.",
         title="Q2. Your radius of gyration")
q.number("For a full sphere $R_g = \sqrt{3/5}\,R$. Which radius $R$ (in Å) do you deduce from your $R_g$?",
         value=rg_true / np.sqrt(0.6), accept=(rg_lo / np.sqrt(0.6), rg_hi / np.sqrt(0.6)), unit="Å",
         mistakes=[(rg_true * np.sqrt(0.6), "you multiplied by √(3/5); R = √(5/3)·Rg"),
                   (rg_true / np.sqrt(0.6) / 10, "in nm; the answer is asked in Å"),
                   (rg_true, "this is Rg; R = √(5/3)·Rg = 1.29·Rg")],
         hints=["Solve Rg = √(3/5)·R for R.", "Divide your Rg by √(3/5)."],
         explanation=f"R = 1.29 × Rg. With the exact Rg it gives {t['radius']:.0f} Å, the true radius of the batch.",
         title="Q3. From Rg to the radius")
q.choice("Which analysis needs an assumption on the **shape** of the particles: the Guinier fit, or turning Rg into a "
         "radius?", ["Turning Rg into a radius (R = √(5/3)·Rg holds for full spheres only)",
                     "The Guinier fit (the straight line of ln I versus Q² holds for spheres only)",
                     "Both (the Guinier law and R = √(5/3)·Rg are both laws of spheres)",
                     "Neither (Rg and R are both sizes that hold for any shape)"],
         answer=0, why={1: "The Guinier law holds at small Q for particles of any shape: it gives Rg whatever the shape.",
                        2: "The Guinier fit does not assume a shape.",
                        3: "R = √(5/3)·Rg is the relation of a full sphere; a rod or a shell has another."},
         explanation="Rg is a size for any shape; a radius needs a model of the shape. Module 4 fits the whole curve "
                     "with that model.", hints=["Would the formula R = √(5/3)·Rg hold for rods?"],
         title="Q4. Which one assumes a shape?")
""")
    P.further("Find the Guinier range yourself, with the model builder (no code to write; it was part 5 of the former "
              "MSc notebook). The fit above chose the range of Q for you. In the builder below: (1) choose the plot "
              "that turns the Guinier law into a straight line; (2) choose the range of Q and press **Fit**: the builder "
              "gives Q_max·Rg after each fit. Above 1.3, lower the upper limit and fit again, until Rg no longer "
              "changes.", r"""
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
         explanation="Take the logarithm: ln I = ln I(0) − (Rg²/3)·Q². Against Q² it is a straight line; its slope gives "
                     "Rg = √(−3 × slope), its intercept I(0).",
         hints=["Take the logarithm of both sides of the law: what is ln I a linear function of?"],
         title="X1. The straight line")
""")
