"""Module 4 of the magnetic field: "From the turn to the field". The field bench (kit.field_bench, odin_magnet_
field.js) on the student's own matrix: a point, the angle from the trace computed by the student at 4.2 Å, then the 16
angles, the line through zero dragged then fitted, ∫B dl and the mean field computed by the student, the map of ∫B dl
with the direction; a comparison with a calculation (the coil) or with the Earth (the fragment); the answer to the
client, a choice among sentences built from the student's own numbers (created once Q2 is answered)."""


def make(P):
    P.code(r"""
M.kit.defs([
    ("trace", "P_xx + P_yy + P_zz = 1 + 2 cos φ", "the sum of the diagonal of the matrix at one pixel and wavelength",
     "none", "1 + 2 cos 60° = 2"),
    ("φ", "cos φ = (trace − 1) / 2", "the angle by which the spins turned", "rad", "trace 2: φ = 1.05 rad"),
    ("a", "φ = a λ", "the slope of the line through zero of φ against λ", "rad per Å", "0.26 rad per Å"),
    ("σ_a", "", "the error of the fitted slope, from the error bars of the points", "rad per Å", "0.004"),
    ("∫B dl", "∫B dl = a / c", "the field added up along the line of sight; c = 46 320 rad per (Å · T · m)", "µT·m",
     "0.26 / 46 320 = 5.6 × 10⁻⁶ T·m"),
    ("B̄", "B̄ = ∫B dl / L", "the mean field along the path of length L inside the sample", "mT", "5.6 µT·m / 11 mm = 0.51 mT"),
])
""")
    P.md(r"""
## 1. The angle at one point

Press the button: the bench reads your matrix. In **A**, the map shows how far the spins turned at each pixel.
Choose your point: the bench writes the three diagonal elements there, at about 4.2 Å. **You** turn them into the angle.
""")
    P.code("M.kit.field_bench(M)")
    P.code(r"""
def _d():
    r = M.kit.diag_at(M)
    if r is None:
        raise ValueError("Choose a point on the map of A first: the bench then writes P_xx, P_yy and P_zz there.")
    return r[1]
import math
q.numbers("At your point, from the three diagonal elements written in B (at 4.17 Å): the trace, then cos φ, then φ.",
          [dict(label="trace", value=2.0, f=lambda xs: sum(_d()), tol=0.03, sig=3,
                hint="the trace is P_xx + P_yy + P_zz, the three numbers written in B"),
           dict(label="cos φ", value=0.5, f=lambda xs: (xs[0] - 1) / 2, tol=0.015, sig=3,
                hint="cos φ = (trace − 1) / 2"),
           dict(label="φ", value=1.05, f=lambda xs: math.acos(max(-1.0, min(1.0, xs[1]))), tol=0.03, unit="rad", sig=3,
                hint="φ = arccos(cos φ), in radians")],
          hints=["Module 2: the trace of a rotation is 1 + 2 cos φ."],
          explanation=lambda: (lambda d: f"trace = {d[0]:.2f} + {d[1]:.2f} + {d[2]:.2f} = {sum(d):.2f}; cos φ = (trace − 1) / 2 = "
                               f"{(sum(d) - 1) / 2:.3f}; φ = arccos({(sum(d) - 1) / 2:.3f}) = "
                               f"{math.acos(max(-1, min(1, (sum(d) - 1) / 2))):.2f} rad. The bench now does the same at "
                               "the 16 wavelengths: press Show the angle at the 16 wavelengths.")(_d()),
          title="Q1. The angle from the trace")
""")
    P.md(r"""
## 2. The line through zero

Module 1: $\varphi = c\,\lambda \int B\,\mathrm{d}l$, a line through zero whose slope is $a = c \int B\,\mathrm{d}l$.
In **B**, show the 16 angles, then **drag** the line until it passes through the red points (between 2 and 5 Å, where
the angles are best known). Then **fit**: the fit turns the line until it passes closest to all the points, each
weighted by its error bar, and gives the slope $a$ with its error $\sigma_a$.
""")
    P.code(r"""
_t = M.truth
def _a():
    return M.kit.fit_of(M)[0]
def _da():
    return M.kit.fit_of(M)[1]
q.numbers("From the fitted slope written in B: write a and σ_a, then compute ∫B dl = a / c and its error σ = σ_a / c "
          "(c = 46 320 rad per (Å · T · m); give them in µT·m), and the mean field B̄ = ∫B dl / L with L = "
          + M.kit.pick(M, "11 mm (across the middle of the coil).", "2 mm (the thickness of the fragment)."),
          [dict(label="a", value=_t["c"] * _t["J_point"] * 1e-6, f=lambda xs: _a(), tol=0.0006, unit="rad per Å", sig=3,
                hint="the slope of the fit is written in B after Fit the line"),
           dict(label="σ_a", value=0.002, f=lambda xs: _da(), tol=0.0003, unit="rad per Å", sig=2,
                hint="the ± after the slope of the fit, in B"),
           dict(label="∫B dl", value=_t["J_point"], f=lambda xs: xs[0] / _t["c"] * 1e6, tol=0.05, unit="µT·m", sig=3,
                hint="∫B dl = a / c gives T·m; × 10⁶ for µT·m"),
           dict(label="σ", value=0.05, f=lambda xs: xs[1] / _t["c"] * 1e6, tol=0.01, unit="µT·m", sig=2,
                hint="σ = σ_a / c, × 10⁶ for µT·m"),
           dict(label="B̄", value=_t["B_mean"], f=lambda xs: xs[2] / _t["L_mm"], tol=0.01, unit="mT", sig=3,
                hint="B̄ = ∫B dl / L: µT·m divided by mm gives mT")],
          hints=["φ = c λ ∫B dl: the slope is a = c ∫B dl."],
          explanation=lambda: (f"∫B dl = a / c = {_a():.4f} / 46 320 = {_a() / _t['c'] * 1e6:.2f} ± "
                               f"{_da() / _t['c'] * 1e6:.2f} µT·m; B̄ = ∫B dl / L = {_a() / _t['c'] * 1e6:.2f} / "
                               f"{_t['L_mm']:g} = {_a() / _t['c'] * 1e6 / _t['L_mm']:.3f} mT."),
          title="Q2. The field along your line")
""")
    P.md(r"""
## 3. The map

Once your line is fitted, **C** shows the same fit made at every pixel: the map of $\int B\,\mathrm{d}l$. The cyan lines
give the direction of the field across the beam (the axis of the turn, from the antisymmetric part of the matrix);
a circle means the field points mostly along the beam. Move the mouse over the map to read it.
""")
    P.code(r"""
_t = M.truth
if M.kit.coil(M):
    M.kit.defs([("B_long", "B_long = μ₀ N I / ℓ", "the field inside a long solenoid (much longer than wide): μ₀ = 4π × 10⁻⁷ T·m/A, "
                 "N windings, current I, length ℓ", "mT", "N = 13.5, I = 0.6 A, ℓ = 15.5 mm")])
    q.number("Compute the field of a long solenoid with the numbers of the workshop's coil: N = 13.5, I = 0.6 A, ℓ = "
             "15.5 mm. In mT.",
             value=_t["B_long"], tol=0.01, unit="mT", sig=3,
             mistakes=[(_t["B_long"] * 1e3, "ℓ in meters: 15.5 mm = 0.0155 m"),
                       (_t["B_long"] / 1e3, "the result of μ₀ N I / ℓ is in T: × 1000 for mT")],
             hints=["B_long = μ₀ N I / ℓ with μ₀ = 4π × 10⁻⁷ T·m/A and ℓ in meters."],
             explanation=f"B_long = μ₀ N I / ℓ = 4π × 10⁻⁷ × 13.5 × 0.6 / 0.0155 = {_t['B_long'] * 1e-3:.2e} T = "
                         f"{_t['B_long']:.3f} mT.", title="Q3. A long solenoid")
    q.choice("Your mean field B̄ across the middle of the coil (Q2) is smaller than B_long. Why?",
             ["The coil is short (15.5 mm for 11 mm across): its field spreads out of its ends, and is weaker than in a "
              "long solenoid, at its center and more so near the wire.",
              "The aluminum wire absorbs part of the field.",
              "The neutrons are too fast to feel the whole field.",
              "The measurement is wrong: a coil always makes μ₀ N I / ℓ."],
             answer=0,
             why={1: "A metal that is not magnetic, like aluminum, does not absorb a static field.",
                  2: "The speed enters φ, and the slope against λ takes it out: ∫B dl does not depend on the neutrons.",
                  3: "μ₀ N I / ℓ holds only for a solenoid much longer than wide. Look at the map of C: the field spills "
                     "out of the ends of the coil."},
             explanation=f"μ₀ N I / ℓ = {_t['B_long']:.2f} mT holds for a solenoid much longer than its diameter. At the "
                         "center of a coil of length ℓ and radius R the field is μ₀ N I / ℓ × (ℓ/2) / √((ℓ/2)² + R²) = "
                         f"{_t['B_finite']:.2f} mT, and the neutrons that cross its middle also pass near the wire, where "
                         "it is weaker: the twin's field (Biot-Savart, from the path of the wire) gives "
                         f"{_t['B_mean']:.2f} mT along that line. The map of C shows it spreading out of the ends.",
             hints=["Look at the map of C: is the field confined between the ends of the coil?"],
             title="Q4. A short coil")
else:
    def _Bme():
        a = M.kit.fit_of(M)[0]
        return _t["B_mean"] if a != a else a / _t["c"] * 1e6 / _t["L_mm"]      # the student's B̄ of Q2
    q.choice("Look at the map of C. Is the fragment magnetized uniformly?",
             ["No: the field sits in a part of the fragment; elsewhere ∫B dl is much smaller, and its direction changes.",
              "Yes: ∫B dl is the same over the whole fragment.",
              "Yes, but only in its upper half.",
              "No field can be seen: the rock absorbs the neutrons."],
             answer=0,
             why={1: "Move the mouse over the fragment in C: compare ∫B dl from one end to the other.",
                  2: "Is the rest of the fragment at zero, or only weaker? And the direction, the same everywhere?",
                  3: "The map of C shows a field: the transmission of 2 mm of the rock is over 80 %."},
             explanation="The map shows a field strong in a part of the fragment and weaker elsewhere, its direction "
                         "changing: the small magnet magnetized the grains closest to it most, and the iron oxides are "
                         "not spread evenly in a breccia. A magnetometer would give one number for the whole fragment.",
             hints=["Move the mouse over the fragment in C and read ∫B dl at several places."],
             title="Q3. A uniform magnet?")
    q.number("The field of the Earth at its surface is about 0.05 mT. How many times stronger is your mean field B̄ of Q2?",
             value=lambda: _Bme() / 0.05, tol=0.03 * _t["B_mean"] / 0.05, sig=2,
             mistakes=lambda: [(0.05 / _Bme(), "B̄ / 0.05, not the reverse")],
             hints=["The ratio B̄ / B_Earth, both in mT."],
             explanation=lambda: f"B̄ / B_Earth = {_Bme():.2f} mT / 0.05 mT ≈ {_Bme() / 0.05:.0f}: the whiteboard magnet "
                         "left a field far stronger than any planet's. A rock magnetized by the field of early Mars "
                         "would carry a few thousand times less: that is the limit Module 5 explores.",
             title="Q4. Against the Earth")
""")
    P.md(r"""
## 4. Your answer

Once Q2 is right, the question below writes four answers to your client with **your** numbers. Choose the one you
would send.
""")
    P.code(r"""
_out_rep = w.Output()
display(_out_rep)
def _report():
    import math
    _t = M.truth
    a, da = M.kit.fit_of(M)
    J = a / _t["c"] * 1e6
    B = J / _t["L_mm"]
    with into(_out_rep):
        if M.kit.coil(M):
            q.choice("**Your answer to the workshop.**",
                     [f"Across its middle the coil makes B̄ = {B:.2f} mT along its axis (x): about half a millitesla, as "
                      f"designed, a little less than a long solenoid ({_t['B_long']:.2f} mT) because it is short. It can go "
                      "on ODIN.",
                      f"The coil makes {10 * B:.1f} mT: ten times its design. Rewind it with fewer windings.",
                      f"The coil makes {B:.2f} mT, but along the beam (z): it is mounted the wrong way.",
                      "No field could be measured: the aluminum wire blocks the neutrons."],
                     answer=0,
                     why={1: "∫B dl in µT·m over L in mm gives mT directly: check the units of your Q2.",
                          2: "Which diagonal element stayed at 1 in module 3?",
                          3: "Aluminum is almost transparent to neutrons: your map shows the field."},
                     explanation="Your number, its direction and its comparison with a calculation: what the workshop "
                                 "needs. The map of C adds what a Hall probe could never give: the field inside the "
                                 "windings, everywhere at once.",
                     hints=["Q2 for the number, module 3 for the direction, Q4 for the comparison."],
                     title="Q5. The answer")
        else:
            q.choice("**Your answer to the Mars team.**",
                     [f"Neutrons see the field inside the fragment: up to ∫B dl = {J:.1f} µT·m, a mean of {B:.1f} mT "
                      "across its 2 mm there, in a part of the rock only. One view adds the field along the beam: where "
                      "it sits in depth needs a tomography.",
                      f"The fragment is magnetized uniformly, at {B:.1f} mT everywhere.",
                      f"The field is {B / 1000:.4f} mT, as weak as the field of the Earth.",
                      "Neutrons cannot see a field inside a rock: it absorbs them."],
                     answer=0,
                     why={1: "Your Q3: is the map of C uniform?",
                          2: "∫B dl in µT·m over L in mm gives mT directly: check the units of your Q2.",
                          3: "Your map shows a field: 2 mm of this rock lets most neutrons through."},
                     explanation="Where, how strong, and what one view cannot tell: what the Mars team needs to decide "
                                 "whether a polarized tomography of their fragments is worth the beam (module 5).",
                     hints=["Q2 for the number, Q3 for where."],
                     title="Q5. The answer")
q.when_done(next(i["id"] for i in q.items if str((i.get("log") or {}).get("title", "")).startswith("Q2.")), _report)
""")
