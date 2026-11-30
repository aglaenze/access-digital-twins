"""Module 6 of the meteorite: from the excess of Σ of a bright spot to an amount of water. Texts from gen_page.py
(part 6, Q8, Q9, X5, X6) and gen_notebooks.py (part 7)."""

PY_WATER = r"""
sigma_spot = @spot_sigma@         # cm⁻¹: Σ measured at your spot (module 5)
sigma_clast = @sigma_clast@       # cm⁻¹: the clast without hydrogen, in ODIN's beam
sigma_water = @sigma_water@       # cm⁻¹: liquid water, in ODIN's beam (NCrystal)
f = (sigma_spot - sigma_clast) / sigma_water        # fraction of the volume that water would fill
print(f"f = {f:.2f}, water by mass = {100 * f * 1.0 / 3.0:.1f} %")     # water 1.0 g/cm³, region 3.0 g/cm³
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

Your spot of module 5 is below (or, if you start here, put the cross on a bright spot and click *Measure Σ*).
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
    P.md(r"""
**Limits of the estimate.** It assumes that all the excess is hydrogen, and that the rest of the region is the clast
without hydrogen. And the blur lowers $\Sigma$ in the middle of a small region (module 5): the estimate is lower than
the water really there. The twin's model of this piece puts in its largest H-rich region the amount of water that
reproduces the $\Sigma$ measured by Naver *et al.* at ICON.
""")
    P.code(r"""
t = M.truth
hi = 100 * t["water_mass_formula"] * 1.1
q.number("**How much water?** The water by mass in the brightest spot you measured (%, one decimal):",
         value=(1.0 + hi) / 2, tol=(hi - 1.0) / 2, unit="%",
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
                     "(or longer counts) would get closer.", hints=["Module 5: why a small spot looks fainter."],
         title="Q2. A lower bound")
q.number("Naver et al. estimate that these clasts hold 635 ppm of water, of the 6000 ppm of the whole meteorite. What "
         "share is that (%)?", value=100 * 635 / 6000, tol=1.0, unit="%", hints=["Share = part / whole, × 100 for %."],
         explanation=f"635 / 6000 = {100 * 635 / 6000:.1f} %: a macroscopic reservoir, while most of the water is spread "
                     "in the fine matrix.", title="Q3. Their share")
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
