"""Module 1 of the magnetic field: "A compass in every neutron". The spin bench (kit.spin_bench, odin_magnet_spin.js):
a neutron crosses a field and its spin turns; the student predicts what a slower neutron does, makes the spin leave
upside down, then reads the hidden field of the sample from the angles of a few neutrons. Questions: the angle, slower
or faster, the hidden field."""


def make(P):
    P.code(r"""
M.kit.client(M,
    "Our new coil has 13.5 windings of aluminum wire and carries 0.6 A. It should make about half a millitesla "
    "inside, along its axis. A Hall probe cannot get inside the windings without touching them. Can your neutrons "
    "tell us the field in there?",
    "A rock remembers the field it formed in, in its magnetic grains. Our magnetometer only gives the total of the "
    "whole fragment. Can your neutrons show <i>where</i> in the rock the field is, and how strong?")
""")
    P.md(r"""
## 1. The spin turns

A neutron is a small magnet: its **spin** points in one direction, like the needle of a compass. In a magnetic field
the needle of a compass swings to the field; the spin of a neutron does not: it **turns about the field**, like a
spinning top about gravity. This is the **Larmor precession**.
""")
    P.code(r"""
M.kit.defs([
    ("λ", "λ = h / (m v)", "the wavelength of the neutron: long λ, slow neutron", "Å (10⁻¹⁰ m)", "4 Å: 990 m/s"),
    ("B", "", "the magnetic field the neutron crosses", "mT (millitesla)", "a fridge magnet: about 5 mT"),
    ("L", "", "the length of the path in the field", "mm", "the 11 mm of the coil"),
    ("φ", "φ = c λ B L", "the angle by which the spin has turned at the exit", "rad (π rad = 180°)", "1 rad = 57°"),
    ("c", "c = |γ| m / h", "a constant of the neutron: its magnetic moment over its mass", "rad per (Å · T · m)",
     "46 320"),
])
""")
    P.md(r"""
In **A**, the neutron flies from left to right through the field (the crossed circles: the field points into the
screen, along x, across the beam). Press **Fire**, change λ, B and L, and watch the angle at the exit. First, a guess in **B**.
""")
    P.code("M.kit.spin_bench(M)")
    P.code(r"""
_t = M.truth
q.number("A neutron of λ = 4 Å crosses 11 mm of a field of 0.5 mT. By how much has its spin turned at the exit? "
         "In radians (use c = 46 320 rad per Å, T and m; write the field in T and the length in m).",
         value=_t["phi_ex"], tol=0.02, unit="rad", sig=3,
         mistakes=[(_t["phi_ex"] * 1e3, "one unit is not converted: the field in tesla (0.5 mT = 0.5 × 10⁻³ T) "
                                        "and the length in meters (11 mm = 0.011 m)"),
                   (_t["phi_ex"] * 1e6, "convert the field to tesla and the length to meters"),
                   (_t["phi_ex"] * 57.296, "that is in degrees: the question asks radians")],
         hints=["φ = c λ B L, with λ in Å, B in T and L in m: φ = 46 320 × 4 × 0.0005 × 0.011."],
         explanation=f"φ = c λ B L = 46 320 × 4 Å × 0.5 × 10⁻³ T × 0.011 m = {_t['phi_ex']:.3f} rad = "
                     f"{_t['phi_ex'] * 57.296:.0f}°. Try it in A: λ = 4 Å, B = 0.50 mT, L = 11 mm.",
         title="Q1. The angle")
q.choice("A neutron of λ = 8 Å crosses the same field as one of 4 Å. Its spin turns:",
         ["twice as far: it is twice as slow, so it stays twice as long in the field;",
          "half as far: it is less energetic;",
          "as far: the angle depends only on the field;",
          "four times as far: the angle grows as λ²."],
         answer=0,
         why={1: "The energy does not enter: the spin turns at a fixed rate in a given field, for as long as the neutron is in it.",
              2: "In A, keep B and L and change λ: the angle changes.",
              3: "v = h / (m λ): the time in the field, L / v, grows as λ, not λ²."},
         explanation="The spin turns at a fixed rate in a given field, ω = γ B (the Larmor frequency), for the time "
                     "the neutron spends in it, L / v. Since v = h / (m λ), the time is L m λ / h, and "
                     "φ = γ B L m λ / h = c λ B L: proportional to λ.",
         hints=["The speed of a neutron is v = h / (m λ): how does the time it spends in the field, L / v, change with λ?"],
         title="Q2. Slower or faster")
""")
    P.md(r"""
## 2. A hidden field

On ODIN, nobody tells you the field: it is what you look for. Part **C** of the bench sends neutrons through your
sample, where the field is hidden, and shows only the angle at the exit. When the field changes along the path, $B\,L$
becomes $\int B\,\mathrm{d}l$, **the field added up along the line**, and

$$\varphi = c\,\lambda \int B\,\mathrm{d}l .$$

Fire neutrons of at least **three wavelengths**: each angle is a point of the plot. Then drag the line through zero
until it passes through your points: its slope is $c \int B\,\mathrm{d}l$.
""")
    P.code(r"""
M.kit.defs([("∫B dl", "∫B dl = B̄ × L", "the field added up along the path of the neutron (B̄: the mean field over it)",
             "µT·m (10⁻⁶ T × m)", "0.5 mT over 11 mm: 5.5 µT·m")])
""")
    P.code(r"""
_t = M.truth
def _slope():
    v = (M._state().get("spin_bench") or {}).get("slope")
    return float("nan") if v is None else float(v)
q.numbers("From your line in C, compute the field. Write the slope of your line (written under the plot), then "
          "∫B dl = slope / c, then the mean field B̄ = ∫B dl / L, with L = " +
          M.kit.pick(M, "11 mm (the beam crosses the coil across its center)",
                     "2 mm (the thickness of the fragment, where its field is strongest)") + ".",
          [dict(label="slope", value=_t["c"] * 1e-6 * _t["J_point"], f=lambda xs: _slope(), tol=0.01, unit="rad per Å",
                sig=3, hint="the slope is written under the plot of C, once your line passes through your points"),
           dict(label="∫B dl", value=_t["J_point"], f=lambda xs: xs[0] / _t["c"] * 1e6, tol=0.15, unit="µT·m", sig=3,
                hint="∫B dl = slope / c, with c = 46 320 rad per (Å · T · m): the result is in T·m; × 10⁶ for µT·m"),
           dict(label="B̄", value=_t["B_mean"], f=lambda xs: xs[1] / _t["L_mm"], tol=0.03 * _t["B_mean"] + 0.005,
                unit="mT", sig=2, hint="B̄ = ∫B dl / L: µT·m divided by mm gives mT")],
          hints=["φ = c λ ∫B dl: the slope of φ against λ is c ∫B dl."],
          explanation=lambda: (f"∫B dl = slope / c = {_slope():.3f} / 46 320 = {_slope() / _t['c'] * 1e6:.2f} µT·m; "
                               f"B̄ = ∫B dl / L = {_slope() / _t['c'] * 1e6:.2f} / {_t['L_mm']:g} = "
                               f"{_slope() / _t['c'] * 1e6 / _t['L_mm']:.2f} mT. The true value of the twin along this line: "
                               f"{_t['B_mean']:.2f} mT. " + M.kit.pick(M,
                               "Half a millitesla, as the workshop designed it: but this is one line through the middle. "
                               "Module 4 measures it on ODIN, pixel by pixel.",
                               "Thousands of times the field of the Earth (0.05 mT), in a few millimeters of rock. "
                               "Module 4 finds where, pixel by pixel.")),
          title="Q3. The hidden field")
""")
