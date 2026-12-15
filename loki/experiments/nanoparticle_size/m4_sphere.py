"""Module 4 of the nanoparticles (MSc): the shape of the particles tested with a model builder (sasmodels, no code), the
sphere fit, its minima and the resolution. Texts from the former loki/gen_student_page.py (deleted 2026-12-04) (part 3) and the MSc notebook (part 6)."""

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



# code level 3: "Write your own analysis"
OWN_FIT_GIVEN = r"""
import numpy as np, matplotlib.pyplot as plt
from scipy.optimize import curve_fit
q, I, dI = M.kit.iq(M)[:3]                           # your reduced curve
use = (q < 0.15) & (dI > 0) & np.isfinite(I)         # the range of Q where the particles dominate
R = None
"""
OWN_FIT_SOLUTION = r"""
def model(q, A, R, B):
    x = q * R
    return A * (3 * (np.sin(x) - x * np.cos(x)) / x ** 3) ** 2 + B

p, cov = curve_fit(model, q[use], I[use], p0=[I[use][:5].mean(), 50.0, 0.0], sigma=dI[use], absolute_sigma=True)
A, R, B = p
print(f"R = {R:.2f} ± {np.sqrt(cov[1, 1]):.2f} Å, background B = {B:.4f} 1/cm/sr")
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.errorbar(q[use], I[use], dI[use], fmt="o", ms=3, label="your data")
ax.plot(q[use], model(q[use], *p), "-", label=f"sphere, R = {R:.1f} Å")
ax.set(xscale="log", yscale="log", xlabel="Q (1/Å)", ylabel="I (1/cm/sr)")
ax.legend()
plt.show()
"""


def make(P):
    P.md(r"""
## The scattering of a sphere

For identical full spheres of radius $R$, the waves scattered by all the points of one sphere add up into the **form
factor**

$$P(Q) = \left[\frac{3\,(\sin QR - QR\cos QR)}{(QR)^3}\right]^2$$

which is 1 at $Q = 0$ and has its zeros (minima) where $\tan QR = QR$: $QR$ = 4.49, 7.73, 10.9... The measured curve
is $I(Q) = \phi\, V\, \Delta\rho^2\, P(Q) + B$: $\phi$ the **volume fraction** of the particles, $V$ the volume of one,
$\Delta\rho$ the **contrast** (the difference of scattering length density between silica and D₂O, 3.47 and
6.36 × 10⁻⁶ Å⁻², known), $B$ a flat background. `sasmodels`, the computing engine of SasView, computes this curve for
many shapes; a fit finds the sizes, $\phi$ and $B$ that bring the model closest to your points, weighted by their error
bars. The quality of the fit is the **reduced χ²**: about 1 when the model passes through the points within their error
bars.
""")
    P.code(r"""
q.choice("The data of a batch have their first dip at Q = 0.090 Å⁻¹. If the particles are full spheres, what is their "
         "radius?",
         ["About 50 Å: the first zero is at QR = 4.49, so R = 4.49 / 0.090 Å⁻¹.",
          "About 70 Å: R = 2π / Q, the size that scatters at this Q.",
          "About 11 Å: R = 1 / Q, since Q is the inverse of a length.",
          "About 86 Å: the second zero, QR = 7.73."],
         answer=0, why={1: "2π/Q is a rough size of what scatters at Q, not the radius of a sphere.",
                        2: "The zeros of a sphere are at QR = 4.49, 7.73...: R = 4.49 / Q for the first one.",
                        3: "The first dip of the curve is the first zero, QR = 4.49."},
         explanation="R = 4.49 / Q_dip = 4.49 / 0.090 Å⁻¹ = 50 Å. The position of the dips measures the radius very directly, which is why the "
                     "whole curve gives a more precise radius than the lowest Q alone (Guinier).",
         hints=["Use the condition of the first zero, QR = 4.49."], title="Q1. A dip gives the radius")
""")
    P.md(r"""
## Your turn: build the model of the particles (no code to write)

As a method scientist, you do not take the shape for granted: you test it. The **model builder** below fits a shape
from `sasmodels` to your scattering curve:

1. **Choose the shape**: a sphere, a rod (cylinder) or an ellipsoid of revolution.
2. **Choose the range of Q** (the whole curve, at first).
3. **Start values**: start from your Guinier result (for a sphere, $R = \sqrt{5/3}\,R_g$; the sliders start there),
   move them until the dashed curve is close to the data, then press **Fit**.

**Fit the three shapes** and compare them in the table *Your fits so far*: the sizes, $\phi$, the reduced χ², and the
**residuals** (below the curve: the distance between data and model in error bars; a model that describes the data
leaves only noise there, between −2 and 2, without a pattern). End with the sphere: the questions below read its
result. Under *See the code*: the Python lines your choices wrote.
""")
    P.code(r"""
import model_builder as mb
try:
    q_s, I_s, dI_s, _, _ = M.kit.iq(M)
    g_s = M.kit.guinier(M)
    shape = mb.ShapeBuilder(q_s, I_s, dI_s, start_radius=(g_s["rg"] / np.sqrt(0.6)) if g_s else 50.0)
except Exception as e:
    print("Your scattering curve is not there yet:", e)
""")
    P.python("the fit of the sphere model", PY_SPHERE)
    P.own(r"""
Fit the sphere model yourself, with `curve_fit` of scipy. Write the model
$I(Q) = A\,\left[3\,\frac{\sin(QR) - QR\cos(QR)}{(QR)^3}\right]^2 + B$ (the form factor of a full sphere, scaled by $A$,
plus a flat background $B$), fit it to the points `use` with their error bars `dI` as `sigma`, and put the radius in
`R` (in Å). Start from the radius your Guinier analysis gave. Your model ignores the resolution of LoKI: it may land a
little away from the fit of the page (the test accepts what a correct fit of your data can give). Plot the fit over
the data.
""", OWN_FIT_GIVEN, "M.check('R', R, M.truth['radius'], unit='Å', accept=M.kit.accept_own(M))", OWN_FIT_SOLUTION,
          name="sphere", timeout=120)
    P.code(r"""
q.choice("The ellipsoid gives a slightly lower χ² than the sphere, with two radii close to each other. What do you "
         "conclude?",
         ["The data do not tell them apart: the extra parameter only absorbs small details. The simplest model, the "
          "sphere, is kept.",
          "The particles are ellipsoids: the lowest χ² wins, so the model with two radii describes them best.",
          "The particles are rods: the cylinder has two sizes as well, so it fits as well as the ellipsoid.",
          "All the fits are wrong, since none has χ² = 1 exactly."],
         answer=0, why={1: "A model with more parameters always fits at least as well. A small gain in χ² is no proof, "
                           "and two nearly equal radii make a sphere.",
                        2: "Compare the χ² and the residuals of the cylinder: its dips are not where the data have them.",
                        3: "χ² scatters around 1 for a good model, and the error bars of the reduction are approximate: "
                           "compare the models with each other."},
         explanation="An ellipsoid with nearly equal radii is a sphere: its extra parameter only absorbs details such "
                     "as the smoothing of the minima by the resolution. Without other information (a microscope image, "
                     "say), the simplest model that describes the data within their error bars is kept: here the "
                     "sphere.",
         hints=["How different are the two radii of the ellipsoid?",
                "A model with one more parameter always fits at least as well: is the gain worth it?"],
         title="Q2. Which shape?")
""")
    P.md(r"""
**Tomas's check.** The figure below is the sphere model fitted to your whole curve by the analysis of LoKI (all the
points, a flat background), with its first two minima marked ($QR$ = 4.49 and 7.73): your sphere fit should agree with
it.
""")
    P.code(r"""
img_f, txt_f = live_view.FigureImage(), w.HTML()
FIT = {}
try:
    fit = M.kit.sphere(M)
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
except Exception as e:
    txt_f.value = f"Not possible yet: {e}"
display(w.VBox([txt_f, img_f]))
""")
    P.code(r"""
t = M.truth
r_lo, r_hi = M.kit.accept(M, "radius")
p_lo, p_hi = M.kit.accept(M, "phi")
q.number("Your sphere fit gives the radius **R** of the particles. Which value (Å)?", calc=False, value=t["radius"],
         accept=(r_lo, r_hi), unit="Å", mistakes=[(t["radius"] / 10, "in nm; the answer is asked in Å")],
         hints=["Read it in the result of your fit with the shape *sphere* (or in Tomas's check)."],
         explanation=f"The true radius of this batch is {t['radius']:.0f} Å. Your fit is right if it is within its "
                     "uncertainty of it; it should also agree with the Guinier estimate within a few %.",
         title="Q3. The radius")
q.number("Where is the **first minimum** of the scattering of spheres of your radius (Å⁻¹)? Use QR = 4.49.",
         value=t["q_min1"], accept=(4.493 / r_hi, 4.493 / r_lo), unit="Å⁻¹",
         mistakes=[(7.725 / t["radius"], "that is the second minimum (QR = 7.73)")],
         hints=["Solve QR = 4.49 for Q, with your R in Å."],
         explanation=f"4.49 / {t['radius']:.0f} Å = {t['q_min1']:.3f} Å⁻¹: the first dip of the curve (dotted line). "
                     "Larger particles would have it at smaller Q.", title="Q4. The first minimum")
q.number("The fit also gives the **volume fraction** φ of the particles (%):", calc=False, value=100 * t["phi"],
         accept=(100 * p_lo, 100 * p_hi), unit="%",
         hints=["Read φ in your sphere fit (the fit gives a fraction: multiply by 100 for %)."],
         explanation=f"Fyr prepared the dispersion at {100 * t['phi']:.0f} % by volume. φ comes from the height of the "
                     "curve: it needs I(Q) in absolute units (module 2) and the contrast of silica in D₂O.",
         title="Q5. How many particles")
""")
    P.md(r"""
## What the model leaves out: the resolution of the instrument

Look at the dips of your curve: they are shallower than those of the perfect sphere. LoKI does not measure each $Q$
exactly: the wavelengths of a time bin are spread by the length of the source pulse and of the bin, and the neutrons
reach a pixel from all the directions allowed by the collimation and the size of the beam on the sample. Each point is
an average over a small range of $Q$ around its value, the **resolution** $\sigma_Q$, and an average over a dip fills
it in. Real particles, never all of the same size, fill them in more (*Going further*).
""")
    P.code(r"""
q.choice("You fit the sphere model **without** the resolution. Where should the residuals show it?",
         ["Around the minima: the model has deep dips, the data shallow ones, so the residuals show a pattern there.",
          "At the lowest Q only, next to the beam stop, where the angles are smallest and hardest to measure.",
          "Everywhere the same: the resolution scales the whole curve up or down by a constant factor.",
          "Nowhere: the resolution only changes the error bars."],
         answer=0, why={1: "At low Q the curve is flat and smooth: averaging over a small range changes little.",
                        2: "Averaging a smooth curve changes little; it is the sharp features that are smeared.",
                        3: "It changes the measured values themselves, around the sharp features."},
         explanation="Averaging over a small range of Q changes a curve where it bends sharply: at the dips. A fit "
                     "without the resolution compensates a little (a slightly different R or a lower χ² with an extra "
                     "parameter): to include it, the model is averaged over σQ at each point, as SasView does when the "
                     "resolution is given with the data.",
         hints=["Averaging over a small range changes a straight line? A sharp dip?"], title="Q6. The resolution")
""")
    P.further("Particles that are not all alike.", r"""
q.choice("Real batches are **polydisperse**: the particles do not all have the same radius. What would that do to the "
         "curve?",
         ["The minima, at a different Q for each size, would be smeared out: shallower, or gone for a wide spread.",
          "The whole curve would move to higher Q: the smallest particles of the batch set where it falls.",
          "Nothing: only the mean radius counts, so the curve stays that of identical spheres of that radius.",
          "The curve would get a second Guinier region."],
         answer=0, why={1: "The mean size sets where the curve falls; the spread smears the details.",
                        2: "The minima of each size are at 4.49/R: a spread of R spreads them.",
                        3: "That would need two very different populations of sizes."},
         explanation="A polydisperse sphere model (a distribution of radii, e.g. Schulz or log-normal) fits the depth of "
                     "the minima: SANS gives both the mean radius and the width of the distribution. Here the dips are "
                     "only filled by the resolution: these particles are all of the same size.",
         title="X1. Polydispersity")
q.choice("You forget to subtract the solvent. Which result of the sphere fit suffers most, if no flat background is "
         "fitted?",
         ["The volume fraction and the radius at once: the flat scattering of D₂O lifts the high-Q part of the "
          "curve.", "Nothing: the solvent does not scatter.",
          "Only the χ²: the radius stays exact, since a flat level does not move the dips of the curve.",
          "Only the lowest Q, where the scattering of the solvent is strongest compared with the particles."],
         answer=0, why={1: "D₂O scatters, mostly incoherently: a flat level under the whole curve.",
                        2: "A flat level added to a curve that falls as Q⁻⁴ changes its shape at high Q, which the "
                           "radius follows.",
                        3: "The level is flat: it matters most where the particles scatter little, at high Q."},
         explanation="Without a fitted background, the model can only follow that lift by changing R and φ. Fitting "
                     "a flat background absorbs most of it, but the incoherent scattering of the solvent "
                     "also adds noise: subtracting a measured solvent is the clean way.", title="X2. The solvent")
""")
