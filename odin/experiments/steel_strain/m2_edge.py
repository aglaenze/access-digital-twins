"""Module 2 of the steel: "A ruler made of atoms". Bragg's law on one grain (turned by the student), then the
transmission of many grains swept in wavelength after a guess of where it jumps (kit.bragg_bench); the spacing of the
(111) planes, the last edge at 2d, which planes it measures, the shift under load, why the last edge."""


def make(P):
    P.md(r"""
## 1. One grain

Steel is made of small crystals, the **grains**, each a lattice of atoms in regular planes. In this austenitic steel
the atoms sit on a face-centered cubic lattice (fcc) of side $a$ = 3.606 Å (measured on this very specimen at V20).
Its planes come in families: the (111) planes are $d_{111} = a / \sqrt{3}$ apart, the (200) planes $d_{200} = a / 2$.

A neutron is also a wave, of wavelength $\lambda$. A family of planes reflects it only if the waves reflected by
successive planes add up: **Bragg's law**, $\lambda = 2 d \sin\theta$, where $\theta$ is the angle between the beam
and the planes. In **A**, choose a wavelength and turn the grain until it reflects.
""")
    P.code("M.kit.maja(\"Try a long wavelength too, above 4.2 Å, on the (111) planes. Can you find an angle?\")")
    P.code("M.kit.bragg_bench(M)")
    P.code(r"""
_t = M.truth
q.number("What is the spacing $d_{111}$ of the (111) planes of this steel, in Å?",
         value=_t["d111"], tol=0.002, unit="Å", sig=4,
         mistakes=[(_t["d200"], "that is a / 2, the spacing of the (200) planes"),
                   (_t["a"] * 3 ** 0.5, "divide by √3, do not multiply"),
                   (_t["a"] / 3, "the square root of 3: a / √3")],
         hints=["d₁₁₁ = a / √3, with a = 3.606 Å."],
         explanation=f"d₁₁₁ = a / √3 = {_t['a']:.4f} Å / 1.732 = {_t['d111']:.4f} Å.", title="Q1. The spacing of the planes")
""")
    P.md(r"""
## 2. Many grains

The specimen holds millions of grains, turned every way. For any wavelength shorter than $2d$, some grains sit at the
right angle and reflect it out of the beam: fewer neutrons cross. In **B**, make your guess, then sweep the wavelength
with the slider of A and watch the transmission of 2.8 mm of this steel appear.
""")
    P.code(r"""
_t = M.truth
q.number("Above which wavelength can **no** grain reflect the (111) planes any more? This is the last jump of the "
         "transmission, the (111) **Bragg edge**. In Å.",
         value=_t["edge111"], tol=0.004, unit="Å", sig=4,
         mistakes=[(_t["d111"], "that is d: Bragg's law allows λ up to 2 d sin 90°"),
                   (_t["edge200"], "that is the edge of the (200) planes, the jump before the last one")],
         hints=["What is the largest value sin θ can take? Put it in Bragg's law."],
         explanation=f"λ = 2 d sin θ is largest for sin θ = 1, θ = 90°: λ_max = 2 d₁₁₁ = 2 × {_t['d111']:.4f} = "
                     f"{_t['edge111']:.4f} Å. Above it no grain can reflect these planes, the transmission jumps up "
                     f"and stays up: the (111) edge. The (200) edge sits at 2 d₂₀₀ = {_t['edge200']:.3f} Å.",
         title="Q2. The last edge")
q.choice("The neutrons just below the (111) edge are reflected at θ close to 90°. Which grains reflect them?",
         ["Those whose (111) planes face the beam, perpendicular to it: the neutron is sent straight back.",
          "Those whose planes lie along the beam, parallel to it.",
          "All the grains equally, whatever their orientation.",
          "Only the grains at the surface of the specimen."],
         answer=0,
         why={1: "θ is the angle between the beam and the planes: θ = 90° is perpendicular.",
              2: "Bragg's law holds for one angle only: each grain reflects at its own λ.",
              3: "Neutrons cross the whole thickness: every grain on the path takes part."},
         explanation="At θ = 90° the planes are perpendicular to the beam and the neutron goes straight back "
                     "(back-scattering). So the position of the edge measures the spacing of the planes that face the "
                     "beam: the spacing **along the beam**, through the thickness. That is why module 1 computed the "
                     "strain along the beam.",
         hints=["Turn the grain in A to 90° and look at the reflected beam."], title="Q3. Which planes")
""")
    P.md(r"""
## 3. How far does it move?

Under load, the planes that face the beam come closer together by the strain along the beam: $d$ becomes
$d\,(1 + \varepsilon)$, and the edge moves with it, from $\lambda_0 = 2d$ to $\lambda_0 (1 + \varepsilon)$.
""")
    P.code(r"""
_t = M.truth
q.number("In the middle of the specimen pulled with 10.75 kN, module 1 found ε = −0.89 × 10⁻³ along the beam. By how "
         "much does the (111) edge move? Give Δλ in **thousandths of an ångström** (mÅ), with its sign.",
         value=1e3 * _t["shift_middle"], tol=0.15, unit="mÅ", sig=2,
         mistakes=[(-1e3 * _t["shift_middle"], "check the sign: the planes come closer, d gets smaller"),
                   (-1e3 * _t["eload_middle"] * _t["edge111"],
                    "that uses the strain along the force: the edge measures the strain along the beam"),
                   (_t["shift_middle"], "that is in Å: the question asks thousandths of an Å (× 1000)")],
         hints=["Δλ = ε λ₀, with λ₀ the position of the edge without load."],
         explanation=f"Δλ = ε λ₀ = −0.89 × 10⁻³ × {_t['edge111']:.3f} Å = {_t['shift_middle']:.4f} Å = "
                     f"{1e3 * _t['shift_middle']:.1f} mÅ: the edge moves to a **shorter** wavelength by less than four "
                     "thousandths of an ångström.",
         title="Q4. The shift")
q.choice("Why measure the shift on the (111) edge rather than on the (200) edge?",
         ["For the same strain the shift Δλ = ε λ₀ grows with λ₀: the (111) edge, the last, moves the most, and nothing "
          "lies beyond it.",
          "The (200) planes do not change under load.",
          "The (111) edge is the only one that the load moves to shorter wavelengths.",
          "The (200) edge is outside the wavelengths of ODIN."],
         answer=0,
         why={1: "Every family of planes follows the lattice: all edges move by the same fraction ε.",
              2: "All edges move the same way, by the same fraction.",
              3: "ODIN covers about 1 to 10 Å: the (200) edge, 3.6 Å, is well inside."},
         explanation="All the edges move by the same fraction ε of their position, so in Å the last edge, at the "
                     "longest wavelength, moves the most: 4.164 Å against 3.606 Å for (200), 15 % more. Beyond the "
                     "last edge the transmission is flat: its step stands alone, easy to fit.",
         hints=["Δλ = ε λ₀: which edge has the largest λ₀?"], title="Q5. Why the last edge")
""")
