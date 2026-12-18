"""Module 5 of the nanoparticles (MSc): the verdict for Fyr (kit.verdict_bench: the student converts their radius and
its uncertainty to nm and computes the gap between their two analyses, drawn on Fyr's window; the verdict is a choice
among sentences built from their numbers), the configuration for larger particles (kit.config_bench: the student
computes where their Guinier range ends; then measures with the 8 m collimation), and the banks (kit.bank_bench).
Rebuilt on 2026-12-17 with benches; the questions of the former module are kept."""


def make(P):
    P.md(r"""
## 1. Released or not?

Fyr's specification: a **radius between 4.5 and 5.5 nm** (45 to 55 Å). A verdict is more than a number inside a
window: the window must hold the radius **with its uncertainty**, and with what the uncertainty does not include.
""")
    P.code(r"""
M.kit.symbols([
    ("R", "", "your radius from the sphere fit (module 4)", "Å, then nm (1 nm = 10 Å)", "49.6 Å = 4.96 nm"),
    ("σ_R", "", "its statistical uncertainty: what counting alone leaves uncertain (from the fit)", "Å, then nm",
     "0.08 Å"),
    ("R_G", "R_G = √(5/3) · Rg", "the radius from your Guinier analysis (module 3), assuming full spheres", "Å",
     "Rg = 38.9 Å: R_G = 50.2 Å"),
    ("|R − R_G|", "", "the gap between your two analyses: a check of the model, outside σ_R", "nm", "0.06 nm"),
])
M.kit.verdict_bench(M)
""")
    P.code(r"""
t = M.truth
try:
    _f, _g = M.kit.sphere(M), M.kit.guinier(M)
    _R, _gap = _f["radius"] / 10, abs(_f["radius"] - _g["rg"] / 0.6 ** 0.5) / 10
except Exception:
    _R, _gap = t["radius_nm"], 0.05
_far = min(_R - 4.5, 5.5 - _R)
_ok = 4.5 <= _R <= 5.5
verdicts = [f"Released: R = {_R:.2f} nm lies inside 4.5-5.5 nm, {abs(_far):.2f} nm from the nearest limit, far more than "
            f"σ_R and than the gap of {_gap:.2f} nm between my two analyses.",
            f"Rejected: R = {_R:.2f} nm lies outside 4.5-5.5 nm, by {abs(_far):.2f} nm, far more than σ_R and than the gap "
            f"of {_gap:.2f} nm between my two analyses.",
            "We cannot decide: the uncertainty of R overlaps a limit of the window.",
            "We cannot say without an electron microscope."]
q.choice("**Your verdict.** Which sentence do you send to Fyr?", verdicts, answer=0 if _ok else 1,
         why={1 if _ok else 0: "Place your R on the ruler of the bench: inside or outside the green window?",
              2: "On the ruler, how wide are your black bar and your orange band, compared with the distance to the "
                 "nearest limit?",
              3: "SANS gives the average size over the whole batch, in the liquid: exactly what the specification is "
                 "about."},
         explanation=f"R = {_R:.2f} nm, {abs(_far):.2f} nm from the nearest limit of the window; σ_R and the gap between "
                     f"the analyses ({_gap:.2f} nm) are far smaller. The batch {'can be released' if _ok else 'must be rejected'}.",
         hints=["Compare, on the ruler, the distance from your R to the nearest limit with the width of your bars."],
         title="Q1. The verdict")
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
                     "their agreement is a check. A systematic error (wrong shape, spread of sizes, resolution, contrast) "
                     "does not shrink with counting.",
         hints=["Does the fit tell you whether the particles are really spheres?"], title="Q2. Beyond the error bar")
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
         title="Q3. Why neutrons")
""")
    P.md(r"""
## 2. The method for the next batches

Fyr announces a new product: particles **four times larger**, R = 200 Å. With Tomas's settings (3 m collimation, rear
bank at 5 m) your curve starts at about 0.006 Å⁻¹. With the 8 m collimation and the rear bank at 10 m, LoKI sees
smaller angles. Where must the curve start for the new particles?
""")
    P.code("M.kit.config_bench(M)")
    P.md(r"""
### Check it on LoKI: the 8 m collimation

Measure **your batch again with the 8 m collimation and the detector at 10 m**. A configuration needs its own empty
beam and solvent, counted longer because the beam has fewer neutrons:

| Measurement | Sample | Collimation | Detector | Time (s) |
|---|---|---|---|---|
| 4. empty beam | empty_beam | **8m** | **10 m** | 60 |
| 5. solvent | d2o | **8m** | **10 m** | 600 |
| 6. sample | your batch | **8m** | **10 m** | 600 |

Set the collimation first, then the detector (10 m only with the 8 m collimation). The first count of a new
configuration starts a McStas simulation (a few minutes; up to 15 if never used on this computer).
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
            print("Reducing the three files of the 8 m collimation with esssans (about a minute the first time)...")
            M.kit.iq(M, say=lambda s_: None, cfg=M.kit.CFG8)
            cmp_out.clear_output()
            M.kit.config_bench(M)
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
if M.kit.have(M, "sans_8m"):
    _compare()
""")
    P.code(r"""
def _ratio():
    n = M.kit.config_numbers(M)
    return n["ratio"] if n and n["ratio"] else float("nan")
q.number("From the neutrons per second of the two counts of your batch (B of the bench, after the comparison): how many "
         "times fewer does the 8 m collimation send to the detector than Tomas's settings?",
         value=_ratio, tol=0.03, rel=True, sig=2,
         mistakes=lambda: [(1 / _ratio(), "the other way round: divide the rate of Tomas's settings by that of the 8 m "
                                          "collimation"), (2.0, "that is the ratio of the counting times")],
         hints=["Divide the neutrons per second of the 3 m collimation by those of the 8 m collimation."],
         explanation=lambda: f"{_ratio():.1f} times fewer: the 8 m collimation keeps only the most parallel neutrons "
                             "(smaller apertures, farther apart), and the rear bank at 10 m sees a smaller solid angle. "
                             "For the same error bars, the 8 m measurement needs as many times longer: the price of the "
                             "low Q.", title="Q4. The price of the low Q")
q.choice("Which configuration do you choose for Fyr's **new**, larger particles (A of the bench, your dashed line)?",
         ["8 m collimation, rear bank at 10 m, counted longer: it has many points left of the line, with a more "
          "parallel beam.",
          "3 m collimation, rear bank at 5 m: the most neutrons.",
          "The same as for the 5 nm particles: its curve starts left of the line, that is enough.",
          "Pulse skipping with the rear bank at 5 m: the longest wavelengths reach the lowest Q."],
         answer=0, why={1: "Count the large dots of Tomas's settings left of your line: a Guinier fit needs a range of Q.",
                        2: "Its few points left of the line are the first ones, at the edge of the beam stop: the noisiest "
                           "and the most smeared by the divergent beam.",
                        3: "Few neutrons have the longest wavelengths, and the beam is as divergent as with Tomas's "
                           "settings."},
         explanation="The Guinier range of the new particles ends at 1.3 / 155 Å = 0.0084 Å⁻¹. The 8 m collimation with "
                     "the rear bank at 10 m starts at about 0.003 Å⁻¹: many points below the end of the range, with a "
                     "more parallel beam. The price: fewer neutrons per second (Q4), so longer counts.",
         hints=["Compare, in A, the large dots of each configuration left of your line."], title="Q5. Larger particles")
q.choice("For **your 5 nm batch**, which configuration is the right one?",
         ["Tomas's settings: the Guinier range of this batch ends near Q = 1.3 / 39 Å ≈ 0.033 Å⁻¹, far above where they "
          "start, with many more neutrons.",
          "The 8 m collimation: its curve starts lower, so the radius is better.",
          "The 8 m collimation: its beam is more parallel, so the radius is more precise.",
          "Either: they give the same number of neutrons."],
         answer=0, why={1: "Where does the Guinier range of your batch end? Do both curves start below it?",
                        2: "Fewer neutrons do not give a more precise result.",
                        3: "Look at the neutrons per second of each (Q4)."},
         explanation="Choose the configuration from the size you expect: Q·Rg < 1.3 must be covered with points to "
                     "spare. For 5 nm particles the 3 m collimation does it, with many more neutrons; the 8 m "
                     "collimation is for larger particles.",
         hints=["Q·Rg < 1.3 with Rg ≈ 39 Å: up to which Q? Where do the two curves start?"],
         title="Q6. Which configuration for this batch?")
""")
    P.md(r"""
## 3. Which banks carry the result?

LoKI has nine detector banks, grouped here as the rear bank, the four middle banks and the four front banks. Which
of them pin down the radius, and which the volume fraction? (The error bars of the twin carry at least about 0.7 % of
the noise of the simulation itself, module 1: this tells which range of Q matters, not exactly how many neutrons each
bank of the real LoKI would count.)
""")
    P.code("M.kit.bank_bench(M)")
    P.code(r"""
q.choice("What does your list show (B of the bench)?",
         ["The rear bank alone gives R and φ almost as precisely as all the banks; the front banks alone, far less "
          "precisely.",
          "The front banks give the most precise radius: they see the largest angles, where the details of the shape are.",
          "Every bank gives the same precision: they all count neutrons from the same sample, only at other angles.",
          "The middle banks decide everything."],
         answer=0, why={1: "Read the σ of R in your list: which set has by far the largest?",
                        2: "Compare the σ of R and φ line by line.",
                        3: "Note the middle banks alone too: are they close to all the banks?"},
         explanation="With the detector at 5 m the rear bank covers about 0.006-0.26 Å⁻¹: the Guinier range (which fixes "
                     "the intensity at Q = 0, so φ) and the first minimum at Q = 4.49/R ≈ 0.09 Å⁻¹ (which fixes R). The "
                     "front banks see Q above 0.1 Å⁻¹, where the intensity has fallen a hundred times and more: few "
                     "neutrons, large relative errors.",
         hints=["Where are the Guinier range and the first minimum (Q = 4.49/R) of your batch? Which bank covers them?"],
         title="Q7. Which banks?")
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
                     "as micelles, proteins or pores of 1-2 nm. For Fyr's 5 nm spheres the rear bank carries the "
                     "result, but LoKI is built for all sizes at once: its banks cover Q from about 0.003 to 0.5 Å⁻¹ in "
                     "one count, sizes from about 100 nm down to 1 nm.",
         hints=["Q ≈ 2π/size: which sizes does Q = 0.3 Å⁻¹ see?"], title="Q8. Nine banks")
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
                     "angle means a wider range of Q in one setting; the price is half of the source pulses.",
         title="X1. Pulse skipping")
""")
