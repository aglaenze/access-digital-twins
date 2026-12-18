"""Module 4 of the battery: "How much lithium, and how much is lost?". On the student's film (kit.amount_bench): x read
on the calibration curve, the charge of the cycler turned into lithium atoms by the student, the images against the
cycler, the lithium left after the cycle in mAh/g; the report to Fyr chosen among sentences of the student's numbers."""


def make(P):
    P.md(r"""
## 1. From Δμ to lithium

Module 1 showed that Δμ grows with x. The twin computes the whole curve Δμ(x) from the cross-sections of lithium and
carbon and from the neutrons that really cross the electrode. Read it backward: your Δμ gives x.
""")
    P.code(r"""
M.kit.symbols([
    ("Δμ̄", "the mean of Δμ over the rows of the electrode (0.03 to 0.37 mm)", "the change of attenuation of the whole "
     "electrode", "cm⁻¹", "Δμ̄ = 0.90 cm⁻¹ at the end of the lithiation"),
    ("x", "read where Δμ̄ meets the curve Δμ(x)", "the mean lithium content of the electrode, LiₓC₆", "no unit",
     "Δμ̄ = 0.50 cm⁻¹ meets the curve near x = 0.45"),
])
M.kit.maja("Fyr will ask for numbers they can check against their cycler. Start with one image: the end of the lithiation.")
""")
    P.code("M.kit.amount_bench(M)")
    P.code(r"""
_k = M.kit
_tl = _k.lith_time(M)
q.number(f"In A: the mean x of the electrode in your image at **{_tl:g} h**, the end of the lithiation.",
         value=_k.mine(M, "x", _tl), tol=0.02, sig=2,
         mistakes=[(_k.mine(M, "dmu", _tl), "that is Δμ̄ itself: read x on the horizontal axis, where your line meets the curve")],
         hints=["Drag the yellow line in A until its dot sits on your red line, and read x."],
         explanation=f"Your Δμ̄ = {_k.mine(M, 'dmu', _tl):.3f} cm⁻¹ meets the curve at x = {_k.mine(M, 'x', _tl):.2f}.",
         title="Q1. x at the end of the lithiation")
""")
    P.md(r"""
## 2. What the cycler counted

The cycler drives a constant current through the cell and counts the charge. Every lithium ion that enters the
graphite carries one elementary charge: the charge counts the lithium atoms.
""")
    P.code(r"""
M.kit.symbols([
    ("I", "—", "the current of the cycler", "mA", "I = 1.37 mA during the lithiation"),
    ("Q", "Q = I × t", "the charge passed during the time t", "mAh (1 mAh = 3.6 C)", "1.37 mA × 10 h = 13.7 mAh = 49.3 C"),
    ("F", "F = 96 485 C/mol", "the Faraday constant: the charge of one mole of lithium ions", "C/mol", "1 mol of Li⁺ carries 96 485 C"),
    ("n", "n = Q / F, Q in C", "the number of moles of lithium that the charge carried", "mol",
     "49.3 C / 96 485 C/mol = 0.51 × 10⁻³ mol = 0.51 mmol"),
    ("x_c", "x_c = t / 35 h", "the x the cycler predicts if every lithium ion stayed in the graphite (C/35: x = 1 in 35 h)",
     "no unit", "t = 10 h: x_c = 0.29"),
])
""")
    P.code(r"""
_t = M.truth
q.numbers("At **30 h**, the end of the lithiation, what did the cycler pass, and how much lithium is that? I = 1.37 mA.",
          [dict(label="Q", value=_t["q30_mAh"], tol=0.2, unit="mAh", sig=3, hint="Q = I × t, I in mA and t in h gives mAh."),
           dict(label="Q", value=_t["q30_C"], f=lambda xs: xs[0] * 3.6, tol=0.7, unit="C", sig=3, hint="1 mAh = 3.6 C."),
           dict(label="n", value=_t["n30_mmol"], f=lambda xs: xs[1] / 96485 * 1e3, tol=0.02, unit="mmol", sig=3,
                hint="n = Q / F with Q in C, F = 96 485 C/mol; × 1000 for mmol.")],
          explanation=f"Q = I t = 1.37 mA × 30 h = {_t['q30_mAh']:.1f} mAh = {_t['q30_C']:.0f} C; n = Q / F = "
                      f"{_t['q30_C']:.0f} / 96 485 = {_t['n30_mmol']:.2f} mmol of lithium, about 10²¹ atoms.",
          title="Q2. The charge")
_k = M.kit
_tl = _k.lith_time(M)
q.numbers(f"Compare at **{_tl:g} h**: the x the cycler predicts, and the difference with your x of Q1.",
          [dict(label="x_c", value=_tl / 35, tol=0.01, sig=2, hint="x_c = t / 35 h."),
           dict(label="your x − x_c", value=_k.mine(M, "x", _tl) - _tl / 35, f=lambda xs: _k.mine(M, "x", _tl) - xs[0],
                tol=0.02, sig=1, hint="Your x of Q1 minus the x_c you just computed.")],
          explanation=f"x_c = {_tl:g} / 35 = {_tl / 35:.2f}; yours {_k.mine(M, 'x', _tl):.2f}: images and cycler agree "
                              f"to {abs(_k.mine(M, 'x', _tl) - _tl / 35):.2f}. In B the two follow each other all through the lithiation.",
          title="Q3. Images and cycler")
""")
    P.md(r"""
## 3. What stays

When the current reverses, the lithium leaves the graphite. Then the cycle rests: whatever lithium is still in the
electrode will not come back. It was spent on the protective film (SEI) and trapped in the graphite: capacity lost for
good, the **irreversible capacity** of the first cycle.
""")
    P.code(r"""
M.kit.symbols([
    ("x_left", "read in B on your images at rest", "the lithium left in the electrode after the cycle", "no unit", "x_left = 0.10"),
    ("C_irr", "C_irr = x_left × 372 mAh/g", "the irreversible capacity: the charge lost per gram of graphite (372 mAh/g is "
     "the charge of LiC₆, x = 1)", "mAh/g", "x_left = 0.10: C_irr = 37 mAh/g"),
])
""")
    P.code(r"""
_k = M.kit
_xl = _k.x_left(M)
q.numbers("In B, after the delithiation: the lithium left in your images at rest, and what it costs.",
          [dict(label="x_left", value=_xl, tol=0.03, sig=2, hint="Drag the yellow line of B onto your last images and read it."),
           dict(label="C_irr", value=_xl * 372, f=lambda xs: xs[0] * 372, tol=3, unit="mAh/g", sig=2,
                hint="C_irr = x_left × 372 mAh/g.")],
          explanation=f"x_left = {_xl:.2f}; C_irr = {_xl:.2f} × 372 = {_xl * 372:.0f} mAh/g. Strobl et al. found about "
                      "100 mAh/g for this cell, of which about 40 mAh/g ascribed to the SEI.",
          title="Q4. The lithium left")
""")
    P.code(r"""
_k = M.kit
_tl = _k.lith_time(M)
_x, _xl = _k.mine(M, "x", _tl), _k.x_left(M)
q.choice("**Your report to Fyr.** Which sentence do you send?",
         [f"At C/35 the 0.4 mm electrode fills to x = {_x:.2f} at {_tl:g} h, as the cycler's charge says; after the first "
          f"cycle x = {_xl:.2f} stays in it: {_xl * 372:.0f} mAh/g lost for good.",
          f"The electrode fills to only x = {_x / 2:.2f} at {_tl:g} h: half the charge of the cycler is lost.",
          f"At C/35 the electrode fills to x = {_x:.2f}, and all the lithium comes back: no capacity is lost.",
          f"After the first cycle x = {_xl:.2f} stays: {_xl * 3.6:.1f} mAh/g lost."],
         answer=0,
         why={1: "Your Q1 and Q3: images and cycler agree.", 2: "Your Q4: x_left is not zero.",
              3: "C_irr = x_left × 372, not × 3.6."},
         explanation="Your Q1, Q3 and Q4 together.", hints=["Your answers of Q1, Q3 and Q4."], title="Q5. The report")
""")
