"""Module 4 of the nanoparticles (MSc): the model of spheres on the whole curve (kit.sphere_bench: the student puts the
marker on the first dip and computes R, moves R and φ, fits, then sees what fills the dips: a spread of radii or the
smearing of Q by the resolution), the shape tested with the model builder (sasmodels), R, the first minimum, φ.
Rebuilt on 2026-12-17 with a bench; the questions of the former module are kept."""


def make(P):
    P.md(r"""
## 1. The scattering of a sphere

For identical full spheres of radius $R$, the waves scattered by all the points of one sphere add up into the **form
factor** $P(QR)$, which is 1 at $Q = 0$ and is zero where $\tan QR = QR$: $QR$ = 4.49, 7.73, 10.9... The measured
curve, in absolute units (module 2), is

$$I(Q) = \phi\,\Delta\rho^2\,V\,P(QR) \times 10^{8} + B$$
""")
    P.code(r"""
M.kit.symbols([
    ("P(x)", "P(x) = [3 (sin x − x cos x) / x³]², x = QR", "the form factor of a full sphere", "(no unit)",
     "P = 1 at Q = 0; P = 0 at QR = 4.49"),
    ("φ", "", "the volume fraction: the volume of the particles divided by the volume of the batch", "%",
     "1 %: 1 cm³ of silica in 100 cm³"),
    ("Δρ", "Δρ = ρ_silica − ρ_D₂O", "the contrast: the difference of scattering length density (how strongly a "
     "volume scatters neutrons) between particle and solvent", "Å⁻²", "3.47 − 6.36 = −2.89 × 10⁻⁶ Å⁻²"),
    ("V", "V = 4π R³ / 3", "the volume of one particle", "Å³", "R = 50 Å: V = 5.24 × 10⁵ Å³"),
    ("10⁸", "", "turns Å⁻¹ into cm⁻¹ (10⁸ Å in a cm)", "", ""),
    ("B", "", "a flat background left after the subtraction", "cm⁻¹ sr⁻¹", "0.2 × 10⁻³ cm⁻¹ sr⁻¹"),
    ("reduced χ²", "χ² = sum over the N points of [(I − I_model) / σ]², divided by (N − number of parameters)",
     "how far the model is from the points, in error bars σ: about 1 when the model passes through the error bars",
     "(no unit)", "0.6: the model within the error bars"),
    ("spread of R", "", "the width of a Gaussian distribution of the radii, relative to R", "%", "5 %: R ± 2.5 Å"),
    ("smearing of Q", "", "each point is an average over Q ± this fraction of Q (a Gaussian): the resolution", "%",
     "5 % at Q = 0.09 Å⁻¹: ± 0.0045 Å⁻¹"),
])
q.choice("The data of a batch have their first dip at Q = 0.090 Å⁻¹. If the particles are full spheres, what is their "
         "radius?",
         ["About 50 Å: the first zero is at QR = 4.49, so R = 4.49 / 0.090 Å⁻¹.",
          "About 70 Å: R = 2π / Q, the size that scatters at this Q.",
          "About 11 Å: R = 1 / Q, since Q is the inverse of a length.",
          "About 86 Å: the second zero, QR = 7.73."],
         answer=0, why={1: "2π/Q is a rough size of what scatters at Q, not the radius of a sphere.",
                        2: "The zeros of a sphere are at QR = 4.49, 7.73...: R = 4.49 / Q for the first one.",
                        3: "The first dip of the curve is the first zero, QR = 4.49."},
         explanation="R = 4.49 / Q_dip = 4.49 / 0.090 Å⁻¹ = 50 Å. The dips measure the radius directly: the whole "
                     "curve pins R down better than the lowest Q alone (Guinier).",
         hints=["Use the condition of the first zero, QR = 4.49."], title="Q1. A dip gives the radius")
""")
    P.md(r"""
## 2. Your turn, on your curve
""")
    P.code("M.kit.sphere_bench(M)")
    P.code(r"""
t = M.truth
r_lo, r_hi = M.kit.accept(M, "radius")
p_lo, p_hi = M.kit.accept(M, "phi")
r_lo, r_hi = M.kit.widen(r_lo, r_hi, M.kit.sphere_mine(M, "R"))
q.number("Your fit (step 3 of the bench) gives the radius **R** of the particles. Which value (Å)?", calc=False,
         value=t["radius"], accept=(r_lo, r_hi), unit="Å", mistakes=[(t["radius"] / 10, "in nm; the answer is asked in Å")],
         hints=["Read it under the bench, after Fit R, φ and B."],
         explanation=f"A correct fit of your data gives between {r_lo:.1f} and {r_hi:.1f} Å (the true radius of this "
                     f"batch is {t['radius']:.0f} Å). It should also agree with your Guinier radius (module 3) within a "
                     "few %.", title="Q2. The radius")
q.number("Where is the **first minimum** of the scattering of spheres of your radius (Å⁻¹)? Use QR = 4.49.",
         value=t["q_min1"], accept=(4.493 / r_hi, 4.493 / r_lo), unit="Å⁻¹",
         mistakes=[(7.725 / t["radius"], "that is the second minimum (QR = 7.73)")],
         hints=["Solve QR = 4.49 for Q, with your R in Å."],
         explanation=f"Q = 4.49 / R: with R = {t['radius']:.0f} Å, Q = {t['q_min1']:.3f} Å⁻¹, the first dip of the curve. "
                     "Larger particles would have it at smaller Q.", title="Q3. The first minimum")
q.number("The fit also gives the **volume fraction** φ of the particles (%):", calc=False, value=100 * t["phi"],
         accept=(100 * p_lo, 100 * p_hi), unit="%",
         hints=["Read φ under the bench, after the fit."],
         explanation=f"Fyr prepared the dispersion at {100 * t['phi']:.0f} % by volume. φ comes from the height of the "
                     "curve: it needs I(Q) in absolute units (module 2) and the contrast Δρ.",
         title="Q4. How many particles")
q.choice("Step 4 of the bench: the model of identical spheres without smearing dips deeper than your points. What did "
         "you see when you moved the spread of R and the smearing of Q?",
         ["Both fill the dips: a spread of radii and the resolution of the instrument smear them alike, so the dips "
          "alone tell them apart badly.",
          "Only the spread fills the dips: the resolution changes nothing on the curve.",
          "Only the smearing fills the dips: a spread of radii moves the whole curve to larger Q.",
          "Neither: the dips are filled by the background B."],
         answer=0,
         why={1: "Move the smearing of Q from 0 to 10 %: do the dips change?",
              2: "Move the spread of R from 0 to 10 %: do the dips change?",
              3: "B lifts the far end of the curve, at large Q; look at the first dip."},
         explanation="Each point is an average over a small range of Q (the wavelengths of a time bin, the directions "
                     "the collimation allows): an average over a dip fills it. Particles of different sizes put their "
                     "dips at different Q: added, they fill them too. Here the particles of the twin are all alike: "
                     "the dips are filled by the resolution alone, and a fit with the smearing lowers χ². "
                     "On a real batch, the resolution of LoKI is known from the instrument, and "
                     "what is left is the spread.",
         hints=["Move one slider at a time, the other at 0, and look at the first dip."], title="Q5. What fills the dips")
""")
    P.md(r"""
## 3. Is it a sphere?

A method scientist does not take the shape for granted. The **model builder** below fits a shape of `sasmodels` (the
engine of SasView) to your curve: a sphere, a rod (cylinder) or an ellipsoid of revolution. Fit the three and compare
their reduced χ² and their residuals in *Your fits so far*.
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
                     "say), the simplest model that describes the data within their error bars is kept: the sphere.",
         hints=["How different are the two radii of the ellipsoid?",
                "A model with one more parameter always fits at least as well: is the gain worth it?"],
         title="Q6. Which shape?")
""")
    P.further("The solvent forgotten.", r"""
q.choice("You forget to subtract the solvent. Which result of the sphere fit suffers most, if no flat background is "
         "fitted?",
         ["The volume fraction and the radius at once: the flat scattering of D₂O lifts the high-Q part of the "
          "curve.", "Nothing: the solvent does not scatter.",
          "Only the χ²: the radius stays exact, since a flat level does not move the dips of the curve.",
          "Only the lowest Q, where the scattering of the solvent is strongest compared with the particles."],
         answer=0, why={1: "D₂O scatters, mostly incoherently: a flat level under the whole curve (module 2, f = 0).",
                        2: "A flat level added to a curve that falls as Q⁻⁴ changes its shape at high Q, which the "
                           "radius follows.",
                        3: "The level is flat: it matters most where the particles scatter little, at high Q."},
         explanation="Without a fitted background, the model can only follow that lift by changing R and φ. Fitting "
                     "a flat background absorbs most of it, but the incoherent scattering of the solvent also adds "
                     "noise: subtracting a measured solvent is the clean way.", title="X1. The solvent")
""")
