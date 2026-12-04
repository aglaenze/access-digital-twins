"""Module 5 of the nanoparticles (MSc): the verdict for Fyr, with its uncertainty, and the method for the next batches
(the configuration of LoKI for larger particles). Answers from the true radius of the batch mounted and the fit of the
student's data. Texts from loki/gen_student_page.py (Q4, Q6-Q8) and the MSc notebook (verdict, part 7)."""


def make(P):
    P.md(r"""
## Released or not?

Fyr's specification: the particles must have a **radius between 4.5 and 5.5 nm** (45 to 55 Å): the size decides how
well they spread in the resin and how much they toughen it. Your two analyses gave a radius with an uncertainty.
A verdict is more than a number inside a window: **the window must contain the radius with its uncertainty**, or the
report must say that the measurement cannot decide. Remember: 1 nm = 10 Å.
""")
    P.code(r"""
try:
    g, fit = M.kit.guinier(M), M.kit.sphere(M)
    display(Markdown(f"Your results: Guinier **R = {g['rg'] / np.sqrt(0.6):.1f} Å** (from Rg = {g['rg']:.1f} ± "
                     f"{g['drg']:.1f} Å); sphere model **R = {fit['radius']:.1f} ± {fit['dradius']:.1f} Å**, that is "
                     f"**{fit['radius'] / 10:.2f} ± {fit['dradius'] / 10:.2f} nm**. Fyr's window: 4.5-5.5 nm."))
except Exception as e:
    print("Your analysis is not there yet:", e)
""")
    P.code(r"""
t = M.truth
R_nm = t["radius_nm"]
ok = t["released"]
r_lo, r_hi = M.kit.accept(M, "radius")
verdicts = ["Released: the radius, with its uncertainty, is within 4.5-5.5 nm.",
            "Rejected: the radius is outside 4.5-5.5 nm, by much more than its uncertainty.",
            "We cannot decide: the uncertainty of the radius overlaps a limit of the window.",
            "We cannot say without an electron microscope."]
q.number("The radius of the particles of your batch, **in nm**:", value=R_nm, accept=(r_lo / 10, r_hi / 10), unit="nm",
         mistakes=[(R_nm * 10, "in Å; 1 nm = 10 Å"), (R_nm * np.sqrt(0.6), "that is Rg, not the radius")],
         hints=["Convert the radius of the sphere fit from Å to nm: how many Å are there in one nm?"],
         explanation=f"{t['radius']:.0f} Å = {R_nm:.1f} nm (the true radius of this batch).", title="Q1. In nm")
q.choice("**Your verdict.** What do you write in the report to Fyr?", verdicts, answer=0 if ok else 1,
         why={1 if ok else 0: f"Compare {R_nm:.1f} nm with 4.5 and 5.5 nm.",
              2: "Your uncertainty is a fraction of an Å: compare it with the distance from your radius to the nearest "
                 "limit of the window.",
              3: "SANS gives the average size over the whole batch, in the liquid: exactly what the specification is "
                 "about."},
         explanation=(f"{R_nm:.1f} nm is in the window, {min(R_nm - 4.5, 5.5 - R_nm) * 10:.0f} Å from the nearest limit, "
                      "far more than the uncertainty of the fit: the batch can be released." if ok else
                      f"{R_nm:.1f} nm is {'below 4.5' if R_nm < 4.5 else 'above 5.5'} nm by "
                      f"{(4.5 - R_nm if R_nm < 4.5 else R_nm - 5.5) * 10:.0f} Å, far more than the uncertainty of the "
                      "fit (a fraction of an Å): the batch must be rejected."),
         hints=["Convert your radius to nm, compare with the window, then compare the distance to the nearest limit "
                "with your uncertainty."], title="Q2. The verdict")
q.choice("The statistical uncertainty of your radius is a fraction of an Å. What else could make it wrong, and how would "
         "you check it?",
         ["The model: the radius assumes full, identical spheres and a known contrast; Guinier (no shape assumed) agreeing "
          "within a few % with the sphere fit is the check.",
          "Nothing: the statistical uncertainty is the whole uncertainty.",
          "The counting time: count ten times longer and the radius will be exact.",
          "The color of the particles."],
         answer=0, why={1: "The statistical uncertainty only says how well the model is pinned down by the data, not "
                           "whether the model is right.",
                        2: "A longer count reduces the statistical uncertainty, not an error of the model.",
                        3: "Neutrons do not see colors: only the scattering length density."},
         explanation="A systematic error (wrong shape, polydispersity, resolution, contrast) does not shrink with "
                     "counting. Two independent analyses that agree (Guinier, sphere fit) and a model that leaves only "
                     "noise in the residuals are the usual checks.",
         hints=["Does the fit tell you whether the particles are really spheres?"], title="Q3. Beyond the error bar")
q.choice("Why does Fyr ask for SANS rather than an electron microscope?",
         ["SANS averages over the billions of particles of the batch, in the liquid; a microscope sees a few hundred, "
          "dried on a grid.", "The microscope cannot see silica.", "SANS is cheaper.", "SANS gives an image of each particle."],
         answer=0, why={1: "It can; but it sees few particles, out of their liquid.",
                        2: "Beam time at ESS is not cheap; the reason is what it measures.",
                        3: "SANS gives no image: a curve, averaged over all the particles."},
         explanation="A microscope gives the shape of a few particles; SANS the statistics of the whole batch, in the "
                     "state where it is used. The two complement each other.", hints=["How many particles are in the beam?"],
         title="Q4. Why neutrons")
""")
    P.md(r"""
## The method for the next batches

Fyr is pleased, and announces a new product: particles **four times larger** (R = 200 Å, so $R_g$ = 155 Å). With
Tomas's settings (3 m collimation, rear bank at 5 m) the lowest $Q$ of LoKI is 0.0115 Å⁻¹; with pulse skipping at 5 m,
0.0106 Å⁻¹; with the 8 m collimation and the rear bank at 10 m, 0.0082 Å⁻¹.
""")
    P.code(r"""
q.number("The Guinier law holds while $Q R_g$ stays below about 1.3. Up to which $Q$ (Å⁻¹) is the Guinier range of the "
         "new particles ($R_g$ = 155 Å)?", value=1.3 / 155, tol=0.0003, unit="Å⁻¹",
         mistakes=[(1.3 / 200, "you used the radius R; the condition is on Rg"),
                   (155 / 1.3, "the other way round: Q = 1.3 / Rg")],
         hints=["Solve Q·Rg = 1.3 for Q."],
         explanation=f"1.3 / 155 Å = {1.3 / 155:.4f} Å⁻¹: the measured curve must start below it.",
         title="Q5. The Guinier range")
q.choice("Which configuration of LoKI do you choose for the new particles?",
         ["8 m collimation, rear bank at 10 m (from 0.0082 Å⁻¹), and count longer: the beam is more parallel, with "
          "fewer neutrons.",
          "3 m collimation, rear bank at 5 m: the most neutrons.",
          "The same as for the 5 nm particles.",
          "Pulse skipping with the rear bank at 5 m: it reaches the lowest Q."],
         answer=0, why={1: "It starts at 0.0115 Å⁻¹, above the 0.0084 Å⁻¹ needed: no Guinier range left.",
                        2: "The same configuration starts at 0.0115 Å⁻¹, above the 0.0084 Å⁻¹ needed.",
                        3: "Pulse skipping at 5 m starts at 0.0106 Å⁻¹: better, but still above 0.0084 Å⁻¹."},
         explanation="Only the 8 m collimation with the rear bank at 10 m reaches 0.0082 Å⁻¹, just below 0.0084 Å⁻¹. "
                     "Its beam is more parallel because the collimation cuts the divergent neutrons: fewer neutrons per "
                     "second, so longer counts for the same error bars.",
         hints=["Compare the lowest Q of each configuration with the end of the Guinier range."],
         title="Q6. Larger particles")
""")
    P.further("Another setting of LoKI.", r"""
q.choice("With pulse skipping the choppers let one ESS pulse in two through. Why does each bank then see a wider Q range?",
         ["The pulses used are 143 ms apart instead of 71 ms, so the wavelength band can be twice as wide (3-21.4 Å), and "
          "each pixel sees Q = 4π sin θ / λ over more wavelengths.",
          "The detector moves closer.", "There are twice as many neutrons.", "The particles look larger."],
         answer=0, why={1: "Nothing moves: the gain comes from the wavelengths.",
                        2: "The other way round: half of the pulses are lost.",
                        3: "Only the range of Q measured at once changes."},
         explanation="A wider band of wavelengths at a fixed angle means a wider range of Q in one setting; the price is "
                     "half of the source pulses.", title="X1. Pulse skipping")
""")
