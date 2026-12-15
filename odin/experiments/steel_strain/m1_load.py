"""Module 1 of the steel: "Pull the steel". Fyr's question; the load bench (kit.load_bench): where the specimen is
pulled hardest (a guess first), the cross-section under the pointer, the atoms magnified; then the stress (σ = F/A),
Hooke along the force, Poisson across it, along the beam; what a strain gauge sees."""


def make(P):
    P.md(r"""
## 1. Fyr's question

The turbines of the Fyr Energy Island are held by stainless steel parts. Fyr Structures, the team that designs them,
has sent a test specimen of their steel to ODIN: a flat bar, 2.8 mm thick, 9.8 mm wide and narrowed to 6.4 mm in its
middle, clamped in a **load frame** that pulls its two ends apart.
""")
    P.code("M.kit.maja(\"We compute every part before we build it, and we glue strain gauges on the prototypes to check. "
           "But a gauge only feels the surface it is glued on. We want to know how hard the steel is pulled "
           "<b>inside</b>, and whether it does what our design says.\", \"Fyr\")")
    P.md(r"""
**Your role.** You are the trainee who prepares the measurement. Before any neutron, Maja wants you to know what to
expect: where the specimen is pulled hardest, and by how much its atoms should move apart.

## 2. Pull it

In the bench below, **A** shows the specimen as the beam sees it, between the two grips of the frame. Make your guess
first, then pull with the force $F$ and move the pointer along the specimen. **B** shows the atoms under the pointer,
their displacements magnified a hundred times.
""")
    P.code("M.kit.load_bench(M)")
    P.code(r"""
q.choice("The frame pulls both grips with the same force $F$. Why is the steel pulled hardest in the narrow middle?",
         ["The whole force crosses every slice of the bar, and the middle has the smallest cross-section to share it.",
          "The force is largest in the middle, halfway between the grips.",
          "The grips hold the ends, so the ends carry no force.",
          "The middle is thinner along the beam."],
         answer=0,
         why={1: "Cut the bar anywhere: the piece on the left must be held by the same F, or it would accelerate.",
              2: "The ends carry the whole force too: it is how it reaches the middle.",
              3: "The thickness is 2.8 mm everywhere; only the width changes (read A in the bench)."},
         explanation="A bar at rest pulled by F at both ends carries F through every section. What matters for the "
                     "steel is the force per unit of section, the **stress** σ = F / A: the same F over a smaller A "
                     "pulls each square millimeter harder.",
         hints=["Move the pointer from an end to the middle: what changes in the reading under A, and what stays?"],
         title="Q1. Why the middle")
""")
    P.code(r"""
_t = M.truth
q.number("Fyr's design load is $F$ = **10.75 kN**. What is the stress $\\sigma$ in the **narrowest** section of the "
         "specimen, 6.4 mm × 2.8 mm, in MPa? (1 MPa = 1 N/mm².)",
         value=_t["sigma_narrow"], tol=0.02, rel=True, sig=3, unit="MPa",
         mistakes=[(_t["sigma_narrow"] / 1000, "you divided kN by mm²: that gives GPa. Put F in newtons (10.75 kN = 10 750 N)"),
                   (10750 / (9.8 * 2.8), "that is the stress of the wide ends (9.8 mm); the question asks the narrowest section"),
                   (10750 / 6.4, "the section is the width times the thickness: A = 6.4 mm × 2.8 mm")],
         hints=["The stress is the force per unit of cross-section; the bench gives A under the pointer.",
                "σ = F / A with F in N and A in mm² gives N/mm², that is MPa."],
         explanation=f"σ = F / A, with A = w × t (width × thickness): A = 6.4 mm × 2.8 mm = 17.92 mm², "
                     f"σ = 10 750 N / 17.92 mm² = {_t['sigma_narrow']:.0f} N/mm² = {_t['sigma_narrow']:.0f} MPa. The "
                     f"V20 measurement chose 10.75 kN for exactly 600 MPa. At the wide ends, 9.8 mm: "
                     f"10 750 / 27.44 = {10750 / 27.44:.0f} MPa.",
         title="Q2. The stress")
""")
    P.md(r"""
## 3. What the atoms do

Look at **B** while you pull. A metal in its elastic range follows **Hooke's law**: the fraction by which it stretches
along the force, the **strain** $\varepsilon$, is proportional to the stress, $\varepsilon = \sigma / E$. $E$, the
**Young's modulus**, says how stiff the material is: 195 GPa for this steel. Across the force, the bar gets thinner
(the **Poisson effect**): $\varepsilon_\perp = -\nu\,\sigma / E$, where $\nu$, **Poisson's ratio**, is about 0.29 for
this steel. Below, B shows both: seen by the beam, and seen from above, where the beam crosses the thickness.
""")
    P.code(r"""
_t = M.truth
q.number("With $E$ = 195 GPa, what is the strain **along the force** in the narrowest section, pulled with 10.75 kN? "
         "Give it in units of 10⁻³ (so 0.002 is 2).",
         value=1e3 * _t["sigma_narrow"] / (_t["E"] * 1e3), tol=0.03, rel=True, sig=3, unit="× 10⁻³",
         mistakes=[(_t["sigma_narrow"] / (_t["E"] * 1e3), "that is ε itself: give it in units of 10⁻³ (× 1000)"),
                   (1e3 * _t["sigma_narrow"] / _t["E"], "E is in GPa and σ in MPa: 195 GPa = 195 000 MPa"),
                   (1e6 * _t["sigma_narrow"] / (_t["E"] * 1e3), "that is in 10⁻⁶: the question asks 10⁻³")],
         hints=["Hooke's law: ε = σ / E, both in the same unit.", "195 GPa = 195 000 MPa."],
         explanation=f"ε = σ / E = {_t['sigma_narrow']:.0f} MPa / 195 000 MPa = "
                     f"{_t['sigma_narrow'] / 195e3:.2e} = {1e3 * _t['sigma_narrow'] / 195e3:.2f} × 10⁻³: each "
                     f"millimeter of the middle becomes {1 + _t['sigma_narrow'] / 195e3:.5f} mm. Small: this is why B "
                     "magnifies a hundred times.",
         title="Q3. The strain along the force")
q.number("The beam crosses the **thickness** of the specimen, across the force. What is the strain **along the beam** "
         "in the narrowest section, with ν = 0.29? In units of 10⁻³, with its sign.",
         value=-0.29 * 1e3 * _t["sigma_narrow"] / (_t["E"] * 1e3), tol=0.03, rel=True, sig=2, unit="× 10⁻³",
         mistakes=[(0.29 * 1e3 * _t["sigma_narrow"] / (_t["E"] * 1e3), "check the sign: across the force the bar gets thinner"),
                   (-1e3 * _t["sigma_narrow"] / (_t["E"] * 1e3), "that is the strain along the force: across it, multiply by ν"),
                   (-0.29, "that is ν alone: multiply it by the strain along the force")],
         hints=["Look at the lower drawing of B: along the beam, do the atoms come closer or move apart?",
                "Poisson: ε⊥ = −ν σ / E."],
         explanation=f"ε⊥ = −ν σ / E = −0.29 × {_t['sigma_narrow']:.0f} MPa / 195 000 MPa = "
                     f"{-0.29 * 1e3 * _t['sigma_narrow'] / 195e3:.2f} × 10⁻³. Negative: pulled along x, the steel gets "
                     "thinner across, along the beam too. This is the strain a neutron beam crossing the thickness "
                     "will see.",
         title="Q4. The strain along the beam")
""")
    P.md(r"""
## 4. A gauge or neutrons?
""")
    P.code(r"""
q.choice("Fyr already glues strain gauges on its prototypes. What can neutrons crossing the specimen tell that a gauge "
         "cannot?",
         ["The strain of the lattice inside the steel, averaged through the whole thickness the beam crosses, at every "
          "point of the image.",
          "The same as a gauge, only more precisely: neutrons measure the surface better.",
          "The force of the frame: neutrons measure forces, gauges measure lengths.",
          "Nothing: the strain is the same everywhere in a part, so the surface tells everything."],
         answer=0,
         why={1: "Neutrons cross millimeters to centimeters of steel: they see what is under the surface.",
              2: "Neither measures a force: both measure a strain, from which a force can be computed.",
              3: "Welds, holes, heat treatment and changes of section make the strain change inside a part."},
         explanation="A gauge is glued on one spot of the surface and measures how that spot stretches. Neutrons cross "
                     "the steel; the spacing of its atoms, read from the transmission, gives the strain of the lattice "
                     "through the thickness, in every pixel: inside, where welds and stresses hide.",
         hints=["Where is a gauge, and where does the beam go?"], title="Q5. A gauge or neutrons")
""")
