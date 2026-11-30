"""Module 4 of the nanoparticles: the whole curve fitted with the sphere model of sasmodels. Texts from
loki/gen_student_page.py (part 3) and the MSc notebook (part 6)."""

PY_SPHERE = r"""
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
fit = la.sphere_fit(q, I, dI, radius0=50.0)          # sasmodels "sphere": scale = volume fraction, radius, background
print(f"R = {fit['radius']:.1f} ± {fit['dradius']:.1f} Å, φ = {100 * fit['phi']:.2f} %, reduced χ² = {fit['chi2']:.1f}")
"""


def make(P):
    P.md(r"""
## The scattering of a sphere

For identical full spheres of radius $R$, the waves scattered by all the points of one sphere add up into the **form
factor**

$$P(Q) = \left[\frac{3\,(\sin QR - QR\cos QR)}{(QR)^3}\right]^2$$

which is 1 at $Q = 0$ and has its zeros (minima) where $\tan QR = QR$: $QR$ = 4.49, 7.73, 10.9... The measured curve
is $I(Q) = \phi\, V\, \Delta\rho^2\, P(Q) + B$: $\phi$ the **volume fraction** of the particles, $V$ the volume of one,
$\Delta\rho$ the **contrast** (the difference of scattering length density between silica and D₂O, known), $B$ a flat
background. The **sphere model** of SasView (the program `sasmodels`) fits the whole curve: it finds the $R$, $\phi$
and $B$ that bring the model closest to your points, weighted by their error bars. The quality of the fit is the
**reduced χ²**: about 1 when the model passes through the points within their error bars.
""")
    P.code(r"""
btn_f = w.Button(description="Fit the sphere model", button_style="success", icon="circle", layout=w.Layout(width="auto"))
img_f, txt_f = live_view.FigureImage(), w.HTML()
FIT = {}
def fit_s(_=None):
    try:
        M.kit.iq(M, say=lambda s: setattr(txt_f, "value", s))
        fit = M.kit.sphere(M)
    except Exception as e:
        txt_f.value = f"Not possible yet: {e}"
        return
    FIT.update(fit)
    with img_f:
        fig, ax = plt.subplots(figsize=(7, 4.8))
        M.kit.plot_iq(ax, M, fit)
        for k, x in enumerate((4.493, 7.725)):
            ax.axvline(x / fit["radius"], color="0.5", ls=":", lw=1)
            ax.text(x / fit["radius"], ax.get_ylim()[1] / (2 if k == 0 else 12), f" QR = {x}", fontsize=8, color="0.4")
        plt.tight_layout()
    txt_f.value = (f"Sphere model: <b>R = {fit['radius']:.1f} ± {fit['dradius']:.1f} Å</b>, volume fraction "
                   f"<b>φ = {100 * fit['phi']:.2f} %</b>, reduced χ² = {fit['chi2']:.1f}")
btn_f.on_click(fit_s)
display(w.VBox([btn_f, txt_f, img_f]))
fit_s()
""")
    P.python("the fit of the sphere model", PY_SPHERE)
    P.md(r"""
**Reading the fit.** The black line is the model with the fitted values; the dotted lines mark where its first two
minima are ($QR$ = 4.49 and 7.73). The measured minima are shallower than those of a perfect sphere: the instrument
mixes neighboring $Q$ (the spread of the wavelengths and of the directions of the beam, the **resolution**), which
fills them in a little; real particles, never all of the same size, would fill them more. The fit and Guinier should
give nearly the same radius: if they did not, the particles would not be full spheres.
""")
    P.code(r"""
t = M.truth
q.number("Your sphere fit gives the radius **R** of the particles. Which value (Å)?", value=t["radius"], tol=0.03,
         rel=True, unit="Å", mistakes=[(t["radius"] / 10, "in nm; the answer is asked in Å")],
         hints=["Read it under *Fit the sphere model*."],
         explanation=f"About {t['radius']:.0f} Å (the true radius of this batch: {t['radius']:.0f} Å), within a few % of "
                     "the Guinier estimate.", title="Q1. The radius")
q.number("Where is the **first minimum** of the scattering of spheres of this radius (Å⁻¹)? Use your R and QR = 4.49.",
         value=t["q_min1"], tol=0.05, rel=True, unit="Å⁻¹",
         mistakes=[(7.725 / t["radius"], "that is the second minimum (QR = 7.73)")],
         hints=["Solve the condition of the question for Q, with your R in Å."],
         explanation=f"4.49 / {t['radius']:.0f} Å = {t['q_min1']:.3f} Å⁻¹: the first dip of the curve (dotted line). "
                     "Larger particles would have it at smaller Q.", title="Q2. The first minimum")
q.number("The fit also gives the **volume fraction** φ of the particles (%):", value=100 * t["phi"], tol=0.15,
         rel=True, unit="%",
         hints=["Read φ under the fit; it comes from the height of the curve (absolute units, module 2)."],
         explanation=f"About {100 * t['phi']:.1f} % (Fyr prepared the dispersion at {100 * t['phi']:.0f} % by volume). "
                     "It needs I(Q) in absolute units and the contrast of silica in D₂O.", title="Q3. How many particles")
""")
    P.further("Particles that are not all alike.", r"""
q.choice("Real batches are **polydisperse**: the particles do not all have the same radius. What would that do to the "
         "curve?",
         ["The minima, at a different Q for each size, would be smeared out: shallower, or gone for a wide spread.",
          "The curve would move to higher Q.", "Nothing: only the mean radius counts.",
          "The curve would get a second Guinier region."],
         answer=0, why={1: "The mean size sets where the curve falls; the spread smears the details.",
                        2: "The minima of each size are at 4.49/R: a spread of R spreads them.",
                        3: "That would need two very different populations of sizes."},
         explanation="A polydisperse sphere model (a distribution of radii, e.g. Schulz or log-normal) fits the depth of "
                     "the minima: SANS gives both the mean radius and the width of the distribution.",
         title="X1. Polydispersity")
""")
