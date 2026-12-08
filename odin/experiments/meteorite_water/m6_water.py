"""Module 6 of the meteorite: from the excess of Σ of a bright spot to an amount of water. Texts from gen_page.py
(part 6, Q8, Q9, X5, X6) and gen_notebooks.py (part 7)."""

PY_WATER = r"""
sigma_spot = @spot_sigma@         # cm⁻¹: Σ measured at your spot (module 3)
sigma_clast = @sigma_clast@       # cm⁻¹: the clast without hydrogen, in ODIN's beam
sigma_water = @sigma_water@       # cm⁻¹: liquid water, in ODIN's beam (NCrystal)
f = (sigma_spot - sigma_clast) / sigma_water        # fraction of the volume that water would fill
print(f"f = {f:.2f}, water by mass = {100 * f * 1.0 / 3.0:.1f} %")     # water 1.0 g/cm³, region 3.0 g/cm³
"""


# code level 3: "Write your own analysis"
OWN_WATER_GIVEN = r"""
t = M.truth
sigma_spot = (M.kit.spot(M) or {}).get("sigma")      # cm⁻¹: Σ at your spot (module 3)
sigma_clast, sigma_water = t["sigma_clast"], t["sigma_water"]   # cm⁻¹ in ODIN's beam: the dry clast, liquid water
if sigma_spot is None:
    print("Place your measuring point on a clast in module 3 first (the cross on a bright spot, then *Measure Σ*), then run again.")
else:
    print(f"spot {sigma_spot:.2f}, dry clast {sigma_clast:.2f}, water {sigma_water:.2f} cm⁻¹")
water_pct = None
"""
OWN_WATER_SOLUTION = r"""
if sigma_spot is None:
    print("Place your measuring point on a clast in module 3 first (the cross on a bright spot, then *Measure Σ*), then run again.")
else:
    f = (sigma_spot - sigma_clast) / sigma_water     # the fraction of the volume that water would fill
    water_pct = 100 * f * 1.0 / 3.0                  # by mass: water 1.0 g/cm³ in a region of 3.0 g/cm³
    print(f"volume fraction {f:.3f}, water {water_pct:.1f} % by mass")
"""


def make(P):
    P.md(r"""
## From Σ to water

Naver *et al.* "assume that all excess measured neutron attenuation results from the presence of hydrogen". Two
reference values are needed, both in ODIN's beam:

- $\Sigma_\text{clast}$: the clasts **without** their hydrogen. At ICON the parts of the clasts without H show 0.57 cm⁻¹,
  1.27 times the matrix; the page takes 1.27 times the matrix of ODIN (value below);
- $\Sigma_\text{water}$: liquid water, computed by NCrystal for the spectrum of ODIN's camera.

If water filled a fraction $f$ of the volume of the spot, its $\Sigma$ would be $\Sigma_\text{clast} + f\,\Sigma_\text{water}$
(the attenuations of the parts of a mixture add up, each weighted by its share of the volume). So

$$f = \frac{\Sigma_\text{spot} - \Sigma_\text{clast}}{\Sigma_\text{water}}$$

and, with the density of water (1.0 g/cm³) and of the region (about 3.0 g/cm³), the water **by mass** is
$f \times 1.0 / 3.0$.

Your spot of module 3 is below (or, if you start here, put the cross on a bright spot and click *Measure Σ*).
""")
    P.code(r"""
t = M.truth
display(Markdown(f"In ODIN's beam: **Σ_clast = {t['sigma_clast']:.2f} cm⁻¹** (1.27 × {t['sigma_matrix']:.2f}), "
                 f"**Σ_water = {t['sigma_water']:.2f} cm⁻¹**."))
XYZ = M.kit.explorer(M, measure=True)
btn_w = w.Button(description="Water in the spot", button_style="success", icon="tint", layout=w.Layout(width="auto"))
res_w = w.HTML()
def water(_=None):
    s = M.kit.spot(M)
    if not s:
        res_w.value = "Measure Σ at a bright spot first (*Measure Σ* above)."
        return
    f = (s["sigma"] - t["sigma_clast"]) / t["sigma_water"]
    res_w.value = (f"Your spot: Σ = {s['sigma']:.2f} cm⁻¹. f = ({s['sigma']:.2f} − {t['sigma_clast']:.2f}) / "
                   f"{t['sigma_water']:.2f} = <b>{f:.2f}</b> → water by mass = <b>{100 * f / 3.0:.1f} %</b>"
                   + ("<br>No excess attenuation here: is the cross on a bright spot?" if f <= 0 else ""))
btn_w.on_click(water)
display(w.VBox([btn_w, res_w]))
water()
""")
    P.code(r"""
s = M.kit.spot(M)
if s:
    M.truth["spot_sigma"] = s["sigma"]
    M.python("the water in your spot", PY_WATER)
""" if int(P.opt["code"]) >= 2 else "pass")
    P.own(r"""
From the $\Sigma$ of your spot, compute how much water it holds: the excess attenuation over the dry clast, divided
by that of liquid water, is the fraction $f$ of the volume that water would fill; by mass, water (1.0 g/cm³) in a
region of 3.0 g/cm³ is $f/3$. Put the percentage by mass in `water_pct`. Then run the test.
""", OWN_WATER_GIVEN, "M.check('water_pct', water_pct, 100 * (sigma_spot - sigma_clast) / sigma_water / 3.0 "
                      "if sigma_spot is not None else 0.0, 0.01, rel=True)", OWN_WATER_SOLUTION, name="water")
    P.md(r"""
**Limits of the estimate.** It assumes that all the excess is hydrogen, and that the rest of the region is the clast
without hydrogen. And the blur lowers $\Sigma$ in the middle of a small region (module 3): the estimate is lower than
the water really there. The twin's model of this piece puts in its largest H-rich region the amount of water that
reproduces the $\Sigma$ measured by Naver *et al.* at ICON.
""")
    P.code(r"""
t = M.truth
hi = 100 * t["water_mass_formula"] * 1.1
q.number("**How much water?** The water by mass in the brightest spot you measured (%, one decimal):",
         value=100 * t["water_mass_formula"], accept=(1.0, hi), unit="%",
         hints=["Click *Water in the spot* once you have measured Σ at a bright spot."],
         explanation=f"The formula applied to the true Σ of the largest H-rich region ({t['sigma_h1']:.2f} cm⁻¹) gives "
                     f"{100 * t['water_mass_formula']:.1f} % (the model holds {100 * t['water_mass_true']:.1f} % by mass; "
                     "Naver et al.: up to 15 wt% OH). Your spot gives less: the blur lowers Σ in a small region.",
         title="Q1. How much water?")
q.choice("Your estimate is **lower** than the water the region really holds. Why?",
         ["The blur of the tomography mixes the small region with the matrix around it: Σ in its middle is too low.",
          "Water evaporates during the measurement.",
          "Neutrons do not see all the hydrogen.",
          "The formula counts the water twice."],
         answer=0, why={1: "The water is bound in the minerals (oxyhydroxides): it stays for billions of years.",
                        2: "Hydrogen scatters neutrons strongly: all of it counts in Σ.",
                        3: "It counts the excess over the clast without hydrogen once."},
         explanation="A region of 0.12 mm in its thinnest direction is only a few blur widths (0.05 mm) and pixels "
                     "(0.0275 mm) across: its middle is averaged with the matrix. Smaller pixels and a smaller pinhole "
                     "(or longer counts) would get closer.", hints=["Module 3: why a small spot looks fainter."],
         title="Q2. A lower bound")
q.number("Naver et al. estimate that these clasts hold 635 ppm of water, of the 6000 ppm of the whole meteorite. What "
         "share is that (%)?", value=100 * 635 / 6000, tol=1.0, unit="%", hints=["Share = part / whole, × 100 for %."],
         explanation=f"635 / 6000 = {100 * 635 / 6000:.1f} %: a macroscopic reservoir, while most of the water is spread "
                     "in the fine matrix.", title="Q3. Their share")
""")
    P.md(r"""
## Master level: how good is the number?

A value without its uncertainty and its bias cannot go in a report. Three questions take your estimate apart: what the
blur costs, what the noise costs, and what it means for the whole stone.

**The blur, corrected with a ratio.** Module 2 showed that Σ changes with the spectrum, but the **ratio** of two
materials hardly does. At ICON, where the neutrons are faster and the pixels 6 µm (almost no blur), Naver *et al.*
measured the large H-rich region at 1.9 cm⁻¹ against 0.45 cm⁻¹ for the matrix. Taking that ratio times Σ of the matrix
in ODIN's beam estimates what Σ of the region would be **without the blur** of ODIN.
""")
    P.code(r"""
t = M.truth
s_est = t["ratio_icon"] * t["sigma_matrix"]
w_icon = 100 * (s_est - t["sigma_clast"]) / t["sigma_water"] / 3.0
q.number(f"With the ICON ratio ({t['icon_h1']:.1f} / {t['icon_matrix']:.2f}) and Σ of the matrix in ODIN's beam "
         f"({t['sigma_matrix']:.2f} cm⁻¹), estimate Σ of the region without blur, then its water **by mass** (%) with "
         f"Σ_clast = {t['sigma_clast']:.2f} and Σ_water = {t['sigma_water']:.2f} cm⁻¹ (one decimal):",
         value=w_icon, tol=0.06, rel=True, unit="%",
         mistakes=[(100 * (s_est - t["sigma_clast"]) / t["sigma_water"], "that is f, the fraction of the volume; by mass "
                                                                          "divide by 3 (1.0 against 3.0 g/cm³)"),
                   (100 * (t["icon_h1"] - t["icon_clast"]) / t["sigma_water"] / 3.0,
                    "you mixed ICON's Σ with ODIN's Σ of water: all the values must be in the same beam")],
         hints=["Σ_region ≈ (1.9 / 0.45) × Σ_matrix(ODIN).", "Then f = (Σ_region − Σ_clast) / Σ_water, and by mass f / 3."],
         explanation=f"Σ_region ≈ {t['ratio_icon']:.2f} × {t['sigma_matrix']:.2f} = {s_est:.2f} cm⁻¹, f = {3 * w_icon / 100:.2f}, "
                     f"water ≈ {w_icon:.1f} % by mass, against {100 * t['water_mass_formula']:.1f} % from the true Σ "
                     f"of the region in ODIN's beam ({t['sigma_h1']:.2f} cm⁻¹; the ratio there is {t['ratio_true']:.2f}, "
                     f"not {t['ratio_icon']:.2f}: the ratio is only nearly the same in both beams). Your own spot gave "
                     "less: the blur is the largest error of the measurement, and it always lowers the estimate.",
         title="Q4. Correcting for the blur")
""")
    P.code(r"""
import odin_radiography as tomo
t = M.truth
s = M.kit.spot(M) or {"y": t["y1"]}
rec = M.kit.reconstruction(M)
sl_ = rec.horizontal(s["y"])
n_ = sl_.shape[1]
noise = float(np.nanstd(sl_[sl_.shape[0] // 2 - 15:sl_.shape[0] // 2 + 15, n_ // 2 - 60:n_ // 2 + 60]))
nvox = 4 / 3 * np.pi * (0.06 / tomo.pixel_mm(n_)) ** 3
sig_w = 100 * noise / np.sqrt(nvox) / t["sigma_water"] / 3.0
display(Markdown(f"**The noise of your tomogram.** In the matrix at the center of the slice through your spot, Σ "
                 f"scatters from voxel to voxel by **σ = {noise:.2f} cm⁻¹** (standard deviation). *Measure Σ* averages "
                 f"a ball of 0.06 mm radius: about **{nvox:.0f} voxels** of {1000 * tomo.pixel_mm(n_):.1f} µm."))
q.number("Assume the voxels independent: the noise of the mean of N voxels is σ/√N. What is then the uncertainty of "
         "the water by mass of your spot, in **percentage points** (one standard deviation)? (water by mass = "
         "(Σ_spot − Σ_clast) / Σ_water / 3)",
         value=sig_w, tol=0.1, rel=True, unit="%",
         mistakes=[(100 * noise / t["sigma_water"] / 3.0, "that is the noise of one voxel; the ball averages many"),
                   (100 * noise / np.sqrt(nvox) / t["sigma_water"], "that is the uncertainty of f (by volume); by mass "
                                                                     "divide by 3")],
         hints=["σ_mean = σ / √N with the numbers above.", "Then divide by Σ_water, and by 3 for the mass."],
         explanation=f"{noise:.2f} / √{nvox:.0f} = {noise / np.sqrt(nvox):.3f} cm⁻¹, / {t['sigma_water']:.2f} / 3 = "
                     f"{sig_w:.2f} percentage points. In fact neighboring voxels are not independent (the filter and the "
                     "blur correlate them): the true uncertainty is larger, about twice. Still much smaller than the "
                     "bias of the blur (question 4): here the blur, not the noise, limits the answer.",
         title="Q5. The noise")
""")
    P.code(r"""
t = M.truth
ppm = 1e6 * 0.004 * t["water_mass_true"]
q.number(f"**The whole stone.** The H-rich regions fill 0.4 % of the volume of the piece (Naver et al.), and hold "
         f"{100 * t['water_mass_true']:.1f} % of water by mass in the model of the twin. Taking the same density for "
         "these regions and for the rock, how much water do they bring to the whole piece, in **ppm** by mass?",
         value=ppm, tol=0.05, rel=True, unit="ppm",
         mistakes=[(ppm / 1e6 * 100, "that is in %; 1 % = 10 000 ppm"), (1e6 * t["water_mass_true"], "times 0.4 % of "
                                                                                                     "the volume")],
         hints=["Water of the piece = volume fraction of the regions × water by mass in them (same density).",
                "Then × 10⁶ for ppm."],
         explanation=f"0.004 × {t['water_mass_true']:.3f} = {ppm:.0f} ppm, of the about 6 000 ppm of the meteorite: a "
                     "reservoir of its own, small but concentrated. Naver et al. estimate 635 ppm, with the smaller "
                     "H-bearing grains counted too.", title="Q6. A reservoir in the whole stone")
""")
    P.further("Tune the color of your neutrons (NCrystal values at single wavelengths).", r"""
sm = {1.0: 0.40, 1.8: 0.45, 5.0: 0.62}; sc = {1.0: 1.37, 1.8: 1.90, 5.0: 3.16}     # cm⁻¹ (NCrystal)
c = {l: 100 * (1 - np.exp(-(sc[l] - sm[l]) * 0.03)) for l in sm}
q.number("**Message from the Mars team:** \"Your clasts are faint. Can you make them stand out more, without a longer "
         "count?\" ODIN can keep only one slice of wavelengths (time of flight). Σ (cm⁻¹): matrix 0.40 at 1 Å, 0.45 at "
         "1.8 Å, 0.62 at 5 Å; H-rich clast 1.37, 1.90, 3.16. At **5 Å**, by how much does a 0.3 mm clast lower the "
         f"transmission compared with the matrix around (%)? (At 1.8 Å: {c[1.8]:.1f} %.)",
         value=c[5.0], tol=0.4, unit="%",
         mistakes=[(c[1.8], "that is 1.8 Å; take the values at 5 Å"), (c[1.0], "that is 1 Å")],
         hints=["1 − exp(−ΔΣ × d), with ΔΣ = Σ(clast) − Σ(matrix) at the wavelength asked and d in cm."],
         explanation=f"1 − e^(−{sc[5.0] - sm[5.0]:.2f} × 0.03) = {c[5.0]:.1f} %: almost twice the {c[1.8]:.1f} % at 1.8 Å. "
                     "The scattering by hydrogen grows fast toward long wavelengths, the matrix changes little.",
         title="X1. Tune the color of your neutrons")
q.choice("A colleague: \"Then let's image at **8 Å** only!\" What is the catch?",
         ["The pulse holds far fewer neutrons at 8 Å than at a few Å, and a thin slice of wavelengths keeps only a small "
          "part of the beam: for the same noise the count would be many times longer, for a contrast barely higher.",
          "Neutrons of 8 Å do not cross the meteorite.", "The camera cannot detect neutrons of 8 Å.",
          "At 8 Å the neutrons are reflected by the surface of the meteorite."],
         answer=0, why={1: "Σ(matrix, 8 Å) ≈ 0.73 cm⁻¹: most of them cross the 2 mm piece.",
                        2: "It detects them even better (the efficiency grows with the wavelength).",
                        3: "Reflection only happens at grazing angles on very flat surfaces."},
         explanation="What counts is the contrast compared with the noise, and the noise falls as 1/√N: the best choice "
                     "balances both, as kV and flux with X-rays.", title="X2. The catch")
""")
