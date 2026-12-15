"""Module 5 of the steel: "Where is it strained?". The map bench (kit.map_bench): the three regions of the student's
own fits, the ends predicted before they are opened; strain against stress, a line through zero turned by hand,
then fitted: Poisson's ratio and its error; how much longer for a better ratio; why through zero."""


def make(P):
    P.md(r"""
## 1. The map

Every pixel of the detector counted its own neutrons with their wavelengths: the same files give an edge in any region
of the image. The fits of module 4 were made in three regions: the **middle** and the two **ends**, each within a
part of the specimen of nearly constant width.
""")
    P.code(r"""
_t = M.truth
q.number("The ends are 9.8 mm wide and 2.8 mm thick. What is the stress there under 10.75 kN, in MPa?",
         value=_t["sigma_left"], tol=0.02, rel=True, sig=3, unit="MPa",
         mistakes=[(_t["sigma_narrow"], "that is the stress of the narrow middle"),
                   (_t["sigma_left"] / 1000, "put F in newtons: 10 750 N")],
         hints=["σ = F / A, A = width × thickness."],
         explanation=f"σ = F / A = 10 750 N / (9.8 mm × 2.8 mm) = 10 750 / {_t['A_left']:.2f} = {_t['sigma_left']:.0f} MPa, "
                     f"{100 * (1 - _t['sigma_left'] / _t['sigma_middle']):.0f} % less than in the middle region "
                     f"({_t['sigma_middle']:.0f} MPa over its mean width of 6.46 mm).",
         title="Q1. The stress of the ends")
q.number("What strain along the beam do Hooke and Poisson predict at the ends (E = 195 GPa, ν = 0.29)? In units of "
         "10⁻³, with its sign. Put it on the bench (slider under B) before you open an end.",
         value=1e3 * _t["ebeam_left"], tol=0.03, unit="× 10⁻³", sig=2,
         mistakes=[(-1e3 * _t["ebeam_left"], "check the sign: across the force the bar gets thinner"),
                   (1e3 * _t["eload_left"], "that is the strain along the force: along the beam, −ν times it")],
         hints=["ε⊥ = −ν σ / E, with σ of the ends (Q1)."],
         explanation=f"ε⊥ = −ν σ / E = −0.29 × {_t['sigma_left']:.0f} MPa / 195 000 MPa = "
                     f"{1e3 * _t['ebeam_left']:.2f} × 10⁻³, against {1e3 * _t['ebeam_middle']:.2f} × 10⁻³ in the middle: "
                     "the same force, a wider section, a third less strain.",
         title="Q2. The ends predicted")
""")
    P.md(r"""
Open the regions in **A**: the middle, your prediction for the ends, then the ends. Then turn to **B**: Hooke and
Poisson together say that the strain along the beam is proportional to the stress, $\varepsilon_\perp = -(\nu/E)\,
\sigma$, a line **through zero** of slope $-\nu/E$. Turn your line through the points by hand, read $\nu$, then
fit it.
""")
    P.code("M.kit.map_bench(M)")
    P.code(r"""
def _nu():
    r = M.kit.poisson_fit(M)
    return r["nu"] if r else float("nan")
def _nu_expl():
    r = M.kit.poisson_fit(M)
    return (f"The weighted line through zero: slope a = Σ w σ ε / Σ w σ² = {r['a'] * 1e6:.2f} × 10⁻⁶ per MPa "
            f"(w = 1 / σ_ε²), so ν = −a E = {-r['a'] * 1e6:.3f} × 10⁻⁶ × 195 000 = {r['nu']:.2f}, with the error "
            f"σ_ν = E σ_a = {r['dnu']:.2f}. The handbook gives 0.29 for this steel: your value is "
            f"{abs(r['nu'] - 0.29) / r['dnu']:.1f} errors from it.")
q.number("What is Poisson's ratio ν from the **fitted** line (B of the bench)?",
         value=_nu, tol=0.01, sig=2, unit="",
         mistakes=lambda: [(-_nu(), "ν = −slope × E: the slope is negative, ν positive")],
         hints=["ν = −E × slope, E = 195 000 MPa, the slope in per MPa.", "Fit the line on the bench first."],
         explanation=_nu_expl, title="Q3. Poisson's ratio")
def _f():
    r = M.kit.poisson_fit(M)
    return (r["dnu"] / 0.03) ** 2 if r else float("nan")
def _f_expl():
    r = M.kit.poisson_fit(M)
    return (f"The error falls as 1/√t: to go from ±{r['dnu']:.2f} to ±0.03, count (σ_ν / 0.03)² = "
            f"({r['dnu']:.2f} / 0.03)² = {(r['dnu'] / 0.03) ** 2:.0f} times longer: "
            f"{4 * (r['dnu'] / 0.03) ** 2:.0f} min per measurement instead of 4.")
q.number("Your ν carries an error σ_ν (the fit). How many times longer must every count be to bring it to ±0.03?",
         value=_f, tol=0.1, rel=True, sig=2, unit="times",
         mistakes=lambda: [(_f() ** 0.5, "the error falls as 1/√t: square the ratio")],
         hints=["σ ∝ 1/√t, as in module 3."], explanation=_f_expl, title="Q4. A better ratio")
q.choice("Why must the line pass through zero, instead of fitting a line with any intercept?",
         ["Without load there is no stress, and the strain is measured against the specimen without load: zero by "
          "definition.",
          "Because a line through zero has a smaller error, whatever the data.",
          "Because the steel always breaks at zero.",
          "It need not: a free intercept would be just as right."],
         answer=0,
         why={1: "A smaller error is not a reason: a constraint must be true to be used.",
              2: "Zero stress is the specimen at rest, not broken.",
              3: "An intercept would say that the specimen without load is strained against itself."},
         explanation="ε = (λ − λ₀) / λ₀ with λ₀ the specimen without load: at σ = 0, ε = 0 exactly. Forcing the "
                     "line through zero uses this knowledge; with three points, a free intercept would spend one of them "
                     "on the intercept and leave the slope far less certain.",
         hints=["What is ε of the specimen without load, by definition?"], title="Q5. Through zero")
""")
