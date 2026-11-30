"""Module 5 of the nanoparticles: the verdict for Fyr (answers from the true radius of the batch mounted). Texts from
loki/gen_student_page.py (Q4, Q6, Q8)."""


def make(P):
    P.md(r"""
## Released or not?

Fyr's specification: the particles must have a **radius between 4.5 and 5.5 nm** (45 to 55 Å): the size decides how
well they spread in the resin and how much they toughen it. Your two analyses gave a radius with an uncertainty;
compare it with the window. Remember: 1 nm = 10 Å.
""")
    P.code(r"""
try:
    g, fit = M.kit.guinier(M), M.kit.sphere(M)
    display(Markdown(f"Your results: Guinier **R = {g['rg'] / np.sqrt(0.6):.1f} Å** (from Rg = {g['rg']:.1f} ± "
                     f"{g['drg']:.1f} Å); sphere model **R = {fit['radius']:.1f} ± {fit['dradius']:.1f} Å**, that is "
                     f"**{fit['radius'] / 10:.2f} nm**. Fyr's window: 4.5-5.5 nm."))
except Exception as e:
    print("Your analysis is not there yet:", e)
""")
    P.code(r"""
t = M.truth
R_nm = t["radius_nm"]
ok = t["released"]
verdicts = ["Released: the radius is within the specification.",
            "Rejected: the radius is outside 4.5-5.5 nm.",
            "We cannot say without an electron microscope."]
q.number("The radius of the particles of your batch, **in nm** (one decimal):", value=R_nm, tol=0.15, unit="nm",
         mistakes=[(R_nm * 10, "in Å; 1 nm = 10 Å"), (R_nm * np.sqrt(0.6), "that is Rg, not the radius")],
         hints=["Convert the radius of the sphere fit from Å to nm: how many Å are there in one nm?"],
         explanation=f"{t['radius']:.0f} Å = {R_nm:.1f} nm (the true radius of this batch).", title="Q1. In nm")
q.choice("**Your verdict.** The batch must have a radius between 4.5 and 5.5 nm. What do you write?",
         verdicts, answer=0 if ok else 1,
         why={1 if ok else 0: f"Compare {R_nm:.1f} nm with 4.5 and 5.5 nm.",
              2: "SANS gives the average size over the whole batch, in the liquid: exactly what the specification is about."},
         explanation=(f"{R_nm:.1f} nm is in the window: the batch can be released." if ok else
                      f"{R_nm:.1f} nm is {'below 4.5' if R_nm < 4.5 else 'above 5.5'} nm: the batch must be rejected; the "
                      "uncertainty of your fit (a fraction of an Å) is far smaller than the gap."),
         hints=["Convert your radius to nm and compare."], title="Q2. The verdict")
q.choice("Why does Fyr ask for SANS rather than an electron microscope?",
         ["SANS averages over the billions of particles of the batch, in the liquid; a microscope sees a few hundred, "
          "dried on a grid.", "The microscope cannot see silica.", "SANS is cheaper.", "SANS gives an image of each particle."],
         answer=0, why={1: "It can; but it sees few particles, out of their liquid.",
                        2: "Beam time at ESS is not cheap; the reason is what it measures.",
                        3: "SANS gives no image: a curve, averaged over all the particles."},
         explanation="A microscope gives the shape of a few particles; SANS the statistics of the whole batch, in the "
                     "state where it is used. The two complement each other.", hints=["How many particles are in the beam?"],
         title="Q3. Why neutrons")
""")
    P.further("Other settings of LoKI.", r"""
q.choice("With the 3 m collimation (detector at 5 m) the rear bank reaches Q = 0.0115 Å⁻¹; with the 8 m collimation "
         "(detector at 10 m), 0.0082 Å⁻¹. Which is true?",
         ["The lower Q reaches larger particles (the Guinier range Q·Rg < 1.3 allows Rg up to about 160 Å instead of "
          "113 Å), but the longer collimation lets fewer neutrons through.",
          "The lower Q gives smaller particles.", "The lower Q is free: same number of neutrons.",
          "The collimation only changes the wavelengths."],
         answer=0, why={1: "Large objects scatter at small angles, so small Q.",
                        2: "A longer collimation makes the beam more parallel by cutting the divergent neutrons.",
                        3: "The collimation sets the divergence of the beam."},
         explanation=f"1.3/0.0082 = {1.3 / 0.0082:.0f} Å against 1.3/0.0115 = {1.3 / 0.0115:.0f} Å for the largest Rg "
                     "in the Guinier range. The price is the flux.", title="X1. Collimation")
q.choice("With pulse skipping the choppers let one ESS pulse in two through. Why does each bank then see a wider Q range?",
         ["The pulses used are 143 ms apart instead of 71 ms, so the wavelength band can be twice as wide (3-21.4 Å), and "
          "each pixel sees Q = 4π sin θ / λ over more wavelengths.",
          "The detector moves closer.", "There are twice as many neutrons.", "The particles look larger."],
         answer=0, why={1: "Nothing moves: the gain comes from the wavelengths.",
                        2: "The other way round: half of the pulses are lost.",
                        3: "Only the range of Q measured at once changes."},
         explanation="A wider band of wavelengths at a fixed angle means a wider range of Q in one setting; the price is "
                     "half of the source pulses.", title="X2. Pulse skipping")
""")
