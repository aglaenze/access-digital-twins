"""Module 5 of the nanoparticles (MSc): the verdict for Fyr, with its uncertainty, and the method for the next batches
(the configuration of LoKI for larger particles). Answers from the true radius of the batch mounted and the fit of the
student's data. Texts from the former loki/gen_student_page.py (deleted 2026-12-04) (Q4, Q6-Q8) and the MSc notebook (verdict, part 7)."""


# code level 3: "Write your own analysis"
OWN_BANKS_GIVEN = r"""
import numpy as np
import loki_analysis as la
groups = M.kit.iq(M)[3]                              # {"rear": (Q, I, dI), "middle": ..., "front": ...}
# la.sphere_fit(q, I, dI, radius0=50.0) -> dict(radius, dradius, phi, dphi, background, chi2)
R_rear = R_middle = None
"""
OWN_BANKS_SOLUTION = r"""
fits = {name: la.sphere_fit(*groups[name], radius0=50.0) for name in ("rear", "middle")}
for name, f in fits.items():
    print(f"{name}: R = {f['radius']:.2f} ± {f['dradius']:.2f} Å, reduced chi2 = {f['chi2']:.2f}")
R_rear, R_middle = fits["rear"]["radius"], fits["middle"]["radius"]
"""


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
         ["The model: the radius assumes full, identical spheres; Guinier agreeing with the sphere fit within a few % "
          "is the check.",
          "Nothing: the statistical uncertainty is the whole uncertainty, so a fraction of an Å is the true precision.",
          "The counting time: count ten times longer and the radius becomes exact, whatever the shape of the particles.",
          "The color of the particles."],
         answer=0, why={1: "The statistical uncertainty only says how well the model is pinned down by the data, not "
                           "whether the model is right.",
                        2: "A longer count reduces the statistical uncertainty, not an error of the model.",
                        3: "Neutrons do not see colors: only the scattering length density."},
         explanation="The sphere fit also assumes a known contrast; the Guinier fit assumes no shape, which is why "
                     "their agreement is a check. A systematic error (wrong shape, polydispersity, resolution, contrast) "
                     "does not shrink with counting. Two independent analyses that agree (Guinier, sphere fit) and a model that leaves only "
                     "noise in the residuals are the usual checks.",
         hints=["Does the fit tell you whether the particles are really spheres?"], title="Q3. Beyond the error bar")
q.choice("Why does Fyr ask for SANS rather than an electron microscope?",
         ["SANS averages over the billions of particles of the batch, in the liquid; a microscope sees a few hundred, "
          "dried on a grid.",
          "The microscope cannot see silica: its electrons go straight through the glass without being deflected.",
          "SANS is cheaper.",
          "SANS gives an image of each particle, sharper than a microscope since neutrons have a shorter wavelength."],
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
Tomas's settings (3 m collimation, rear bank at 5 m) the curve of the twin starts at about **0.006 Å⁻¹**: its first
points sit at the edge of the beam stop, with the largest error bars, and the 3 m collimation gives the most divergent
beam, which smears them most. With the 8 m collimation and the rear bank at 10 m it starts at about **0.003 Å⁻¹**,
with a more parallel beam.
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
         ["8 m collimation, rear bank at 10 m (from about 0.003 Å⁻¹), and count longer: the beam is more parallel.",
          "3 m collimation, rear bank at 5 m: the most neutrons.",
          "The same as for the 5 nm particles: the curve starts at 0.006 Å⁻¹, below the 0.0084 Å⁻¹ needed.",
          "Pulse skipping with the rear bank at 5 m: the longest wavelengths reach the lowest Q."],
         answer=0, why={1: "Below 0.0084 Å⁻¹ it has only its first few points, from 0.006 Å⁻¹: the noisiest ones, at the "
                           "edge of the beam stop, smeared by the most divergent beam. Too little for a Guinier fit.",
                        2: "Between 0.006 and 0.0084 Å⁻¹ there are only the first few points of the curve, at the edge of "
                           "the beam stop, the noisiest and the most smeared: a Guinier fit needs a range of Q.",
                        3: "Few neutrons have the longest wavelengths, and the beam is as divergent as with Tomas's "
                           "settings: the gain at low Q is small; the gain is a wider Q range in one setting."},
         explanation="The Guinier range of the new particles ends at 0.0084 Å⁻¹. The 8 m collimation with the rear bank "
                     "at 10 m starts at about 0.003 Å⁻¹: a range of Q almost three times wide below 0.0084 Å⁻¹, with a "
                     "more parallel beam (less smearing). Its beam is more parallel because the collimation cuts the "
                     "divergent neutrons: fewer neutrons per second, so longer counts for the same error bars.",
         hints=["Compare the first Q of each configuration with the end of the Guinier range, and think about how good "
                "those first points are."],
         title="Q6. Larger particles")
""")
    P.md(r"""
## Check it on LoKI: the 8 m collimation

Before answering Fyr, Tomas wants to see it on the instrument: measure **your batch again with the 8 m collimation and
the detector at 10 m**, and compare with his settings. The three measurements again (a configuration needs its own
empty beam and solvent), counted longer because the beam has fewer neutrons:

| Measurement | Sample | Collimation | Detector | Time (s) |
|---|---|---|---|---|
| 4. empty beam | empty_beam | **8m** | **10 m** | 60 |
| 5. solvent | d2o | **8m** | **10 m** | 600 |
| 6. sample | your batch | **8m** | **10 m** | 600 |

The detector goes to 10 m only with the 8 m collimation (its band of 3-10 Å avoids the frame overlap): set the
collimation first, then the detector. The first count of a new configuration starts a McStas simulation (a few
minutes; up to 15 if it was never used on this computer).
""")
    P.measure(r"""
### Your measurements, with the panel

In the panel: both shutters **open**, *Collimation* **8m**, then *Detector* **10.0** m, *Pulse skipping* **off**.
Then the three lines of the table: *Sample*, *Time*, a title, **Count**.
""", r"""
### Your measurements, in NICOS

```
move(collimation, '8m')
move(detector_distance, 10)
move(sample_holder, 'empty_beam')
with nexusfile_open('empty beam 8m 10m'): count(t=60)
move(sample_holder, 'd2o')
with nexusfile_open('D2O 8m 10m'): count(t=600)
move(sample_holder, '<your batch>')
with nexusfile_open('batch 8m 10m'): count(t=600)
```
""")
    P.md(r"""
Then click **Compare the two configurations**: the page reduces the three new files with the ESS software, as in
module 2, and draws both curves. (No time? **Tomas measures them for me** makes the three measurements.)
""")
    P.code(r"""
import ipywidgets as w
from page_output import into
cmp_out = w.Output()
cmp_btn = w.Button(description="Compare the two configurations", icon="balance-scale", button_style="success",
                   layout=w.Layout(width="auto"))
tomas_btn = w.Button(description="Tomas measures them for me", icon="user", layout=w.Layout(width="auto"))

def _compare(_=None):
    cmp_btn.disabled = True
    with into(cmp_out):
        try:
            if not M.kit.have(M, "sans_8m"):
                print("Missing with the 8 m collimation and the detector at 10 m: measure the empty beam, the solvent "
                      "and your batch (table above), or click 'Tomas measures them for me'.")
                return
            rows_ = M.kit.compare_configs(M)
            lines = ["| Configuration | First Q (Å⁻¹) | Neutrons per second from the sample | Rg (Å) | Points with Q·Rg < 1.3 |",
                     "|---|---|---|---|---|"]
            for r in rows_:
                rate_ = f"{r['rate'] / 1e6:.2f} million" if r["rate"] else "(not in the logbook)"
                rg_ = f"{r['rg']:.1f} ± {r['drg']:.1f}" if r["rg"] else "-"
                lines.append(f"| {r['config']} | {r['q_first']:.4f} | {rate_} | {rg_} | {r['n_guinier']} |")
            display(Markdown("\n".join(lines)))
        except Exception as e:
            print("Not possible yet:", e)
        finally:
            cmp_btn.disabled = False

def _tomas(_=None):
    tomas_btn.disabled = True
    with into(cmp_out):
        try:
            M.kit.make(M, "sans_8m", print)
            print("Done: click 'Compare the two configurations'.")
        except Exception as e:
            print("Tomas could not measure:", e)
        finally:
            tomas_btn.disabled = False

cmp_btn.on_click(_compare)
tomas_btn.on_click(_tomas)
display(w.VBox([w.HBox([cmp_btn, tomas_btn]), cmp_out]))
""")
    P.md(r"""
**Reading the figure.** (a) The two curves of the same batch, in absolute units: where both are measured they lie on
top of each other, as they must (the particles did not change, only the instrument). The 8 m curve (purple) goes on to
lower $Q$, about half the first $Q$ of Tomas's settings: the rear bank is twice as far, so the same pixel sees half the
angle, and the more parallel beam lets the scattered neutrons be told from the direct beam closer to the beam stop. Its
rear bank stops earlier at high $Q$ (0.19 instead of 0.26 Å⁻¹: at 10 m it sees smaller angles), and the middle and
front banks, which do not move, take over up to 0.5 Å⁻¹. The dotted line is
the end of the Guinier range of Fyr's new particles, 0.0084 Å⁻¹. (b) The Guinier plots: for your 5 nm batch, both
give a straight line and the same $R_g$ within the uncertainties; the 8 m data simply have more points at small $Q$.
""")
    P.code(r"""
q.number("From the table: how many times fewer neutrons per second does the sample send to the detector with the 8 m "
         "collimation than with Tomas's settings?", value=12.5, accept=(10, 15),
         mistakes=[(2.0, "that is the ratio of the counting times, not of the neutrons per second"),
                   (1 / 12.5, "the other way round: divide the rate of Tomas's settings by that of the 8 m collimation")],
         hints=["Divide the neutrons per second of the first line by those of the second."],
         explanation="About 12 times fewer: the 8 m collimation keeps only the most parallel neutrons (smaller "
                     "apertures, farther apart), and the rear bank at 10 m sees a smaller solid angle of the scattering. "
                     "Doubling the counting time does not make up for it: for the same error bars the 8 m measurement "
                     "would need about 12 times longer. That is the price of the low Q.",
         title="Q7. The price of the low Q")
q.choice("For **your 5 nm batch**, what did the 8 m configuration change?",
         ["Nothing that matters: the same Rg within the uncertainties; Tomas's settings already covered its Guinier "
          "range.",
          "The radius: with Tomas's settings it was wrong, since the 3 m collimation smears the curve too much.",
          "The precision of the radius: 12 times better with the 8 m collimation, whose beam is more parallel.",
          "The 8 m collimation was needed to reach the Guinier range of 5 nm particles."],
         answer=0, why={1: "Compare the two values of Rg in the table with their uncertainties.",
                        2: "Fewer neutrons do not give a more precise result.",
                        3: "Q·Rg < 1.3 means Q < 1.3/39 ≈ 0.033 Å⁻¹ for this batch: both curves start far below."},
         explanation="Choose the configuration from the size you expect: Q·Rg < 1.3 must be covered with points to "
                     "spare. For 5 nm particles (Q < 0.033 Å⁻¹) the 3 m collimation does it, with 12 times more "
                     "neutrons than the 8 m collimation, which is for larger particles; for "
                     "particles 4 times larger (Q < 0.0084 Å⁻¹) only the 8 m collimation does.",
         hints=["Where does the Guinier range of your batch end? Do both curves start below it?"],
         title="Q8. Which configuration for this batch?")
""")
    P.md(r"""
## Statistics: which banks carry the result?

LoKI has nine detector banks. Which ones decide the radius, and which the volume fraction? Below, the sphere model is
fitted to each group of banks **alone**, on the data of Tomas's settings, then to all of them. The builder under the
table lets you fit the rear bank alone yourself (shape, range of Q, start values; nothing to type).

A word on the error bars of the twin: each point of its curve carries at least about 0.7 % of uncertainty, the noise
of the simulation itself (module 1, *its limits*). The comparison below therefore tells which range of $Q$ pins down
$R$ and $\phi$, not exactly how many neutrons each bank would count on the real LoKI.
""")
    P.code(r"""
fits = M.kit.bank_fits(M)
lines = ["| Banks | Points | Q range (Å⁻¹) | R (Å) | φ (%) | reduced χ² |", "|---|---|---|---|---|---|"]
for f in fits:
    lines.append(f"| {f['banks']} | {f['n']} | {f['q_lo']:.4f}-{f['q_hi']:.3f} | {f['radius']:.2f} ± {f['dradius']:.2f} | "
                 f"{100 * f['phi']:.3f} ± {100 * f['dphi']:.3f} | {f['chi2']:.2f} |")
display(Markdown("\n".join(lines)))
import model_builder as mb
q_rear, I_rear, dI_rear = M.kit.iq(M)[3]["rear"]
shape_rear = mb.ShapeBuilder(q_rear, I_rear, dI_rear, start_radius=50)
""")
    P.own(r"""
Fit the sphere model to the **rear** bank alone and to the **middle** bank alone (`la.sphere_fit`, the function the
page uses, resolution included), and put the radii in `R_rear` and `R_middle` (Å). Print their uncertainties too:
which range of $Q$ pins down the size? Then run the test.
""", OWN_BANKS_GIVEN, "all([M.check('R_rear', R_rear, M.truth['radius'], unit='Å', accept=M.kit.accept_bank(M, 'rear')), "
                      "M.check('R_middle', R_middle, M.truth['radius'], unit='Å', "
                      "accept=M.kit.accept_bank(M, 'middle'))])", OWN_BANKS_SOLUTION, name="banks", timeout=120)
    P.code(r"""
q.choice("What does the table show?",
         ["The rear bank alone gives R and φ almost as precisely as all the banks; the front banks alone, far less "
          "precisely.",
          "The front banks give the most precise radius: they see the largest angles, where the details of the shape are.",
          "Every bank gives the same precision: they all count neutrons from the same sample, only at other angles.",
          "The middle banks decide everything."],
         answer=0, why={1: "Read the uncertainties of R in the table: the front banks have by far the largest.",
                        2: "Compare the ± of R and φ line by line.",
                        3: "The middle banks help, but the rear bank alone is already close to all the banks."},
         explanation="The front banks alone give R and φ fifteen times less precisely or worse. With the detector at "
                     "5 m the rear bank covers 0.006-0.26 Å⁻¹: the Guinier range (which fixes the "
                     "intensity at Q = 0, so φ) and the first minimum at Q = 4.49/R ≈ 0.09 Å⁻¹ (which fixes R). The front "
                     "banks see Q above 0.1 Å⁻¹, where the intensity has fallen a hundred times and more (roughly as "
                     "1/Q⁴): few neutrons, large relative errors.",
         hints=["Where are the Guinier range and the first minimum (Q = 4.49/R) of your batch? Which bank covers them?"],
         title="Q9. Which banks?")
q.choice("Then why does LoKI have front and middle banks at all?",
         ["To measure larger Q in the same count: smaller objects, the flat background, and samples whose structure "
          "lies there.",
          "To catch the direct beam, which spreads out after the sample and would otherwise miss the rear bank.",
          "Only to measure the transmission: they count the neutrons that cross the sample without being scattered.",
          "They are spares in case the rear bank fails."],
         answer=0, why={1: "The direct beam goes to the beam stop, in the middle of the rear bank.",
                        2: "The transmission is measured by the monitors.",
                        3: "They see other angles, so other Q: they measure at the same time, not instead."},
         explanation="Larger Q shows the shape of the particles at short distances, and the structure of samples such "
                     "as micelles, proteins or pores of 1-2 nm. For Fyr's 5 nm spheres the rear bank carries the result, but LoKI is built for all sizes at once: "
                     "the nine banks cover Q from about 0.003 to 0.5 Å⁻¹ in one count, from about 100 nm down to 1 nm.",
         hints=["Q ≈ 2π/size: which sizes does Q = 0.3 Å⁻¹ see?"], title="Q10. Nine banks")
""")
    P.further("Another setting of LoKI.", r"""
q.choice("With pulse skipping the choppers let one ESS pulse in two through. Why does each bank then see a wider Q range?",
         ["The pulses used are 143 ms apart instead of 71 ms, so the wavelength band can be twice as wide (3-21.4 Å).",
          "The detector moves closer to the sample, so each bank covers a wider range of scattering angles.",
          "There are twice as many neutrons, so the weak signal at the edges of each bank becomes measurable.",
          "The particles look larger."],
         answer=0, why={1: "Nothing moves: the gain comes from the wavelengths.",
                        2: "The other way round: half of the pulses are lost.",
                        3: "Only the range of Q measured at once changes."},
         explanation="Each pixel sees Q = 4π sin θ / λ over more wavelengths: a wider band of wavelengths at a fixed "
                     "angle means a wider range of Q in one setting; the price is "
                     "half of the source pulses.", title="X1. Pulse skipping")
""")
