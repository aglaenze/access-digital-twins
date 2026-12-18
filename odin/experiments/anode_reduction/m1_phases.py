"""Module 1 of the anode: "Two crystals in one bar". The four Bragg edges of an anode support, predicted then seen as
the NiO turns into Ni (kit.phase_bench, A); where an edge sits (Ni(111) from the lattice of Ni); the balance of the
weighed standards (B); why neutrons."""

SYMBOLS = r"""
> **The symbols of this module**
>
> | Symbol | What it is | Formula | Unit | Example |
> |---|---|---|---|---|
> | $T$ | transmission: the fraction of the neutrons that cross the bar | $T = N_\text{through} / N_\text{in}$ | (none) | 0.92 through 0.9 mm of support |
> | $\Sigma$ | attenuation coefficient: how strongly 1 cm of the material removes neutrons | $\Sigma = -\ln T \,/\, \text{thickness}$ | cm⁻¹ | $-\ln 0.92 / 0.09\ \text{cm} = 0.93$ cm⁻¹ |
> | $r$ | reduction degree: the share of the NiO turned into Ni | $r = n_\text{NiO reduced} / n_\text{NiO at start}$ | % | 0 % as sintered, 100 % all nickel |
> | $d$ | spacing between two neighboring planes of atoms of a crystal | cubic crystal of side $a$: $d_{hkl} = a / \sqrt{h^2 + k^2 + l^2}$ | Å (10⁻¹⁰ m) | Ni, $a$ = 3.524 Å: $d_{200}$ = 1.762 Å |
> | $\lambda$ | wavelength of the neutron | (measured by its time of flight, module 2) | Å | 2.7 to 4.5 Å here |
"""


def make(P):
    P.md(r"""
## 1. Four edges, two crystals

An anode support is a porous ceramic of three crystals: **NiO** (nickel oxide, cubic, side $a$ = 4.177 Å), **Ni**
(nickel, cubic, $a$ = 3.524 Å) and **YSZ** (zirconia, which does not change). A family of planes of spacing $d$
reflects neutrons only up to $\lambda = 2d$ (Bragg's law, $\lambda = 2d\sin\theta$, with $\sin\theta \le 1$): above that
wavelength these planes let every neutron through, and the transmission **jumps up**. That jump is a **Bragg edge**. It
sits at $2d$ of one family of planes of **one** crystal.
""" + SYMBOLS + r"""
In **A**, say first how each edge will change as hydrogen turns the NiO into Ni; then move $r$.
""")
    P.code("M.kit.maja(\"Don't look at the whole curve: look at each jump, one at a time. Which crystal made it?\")")
    P.code("M.kit.phase_bench(M)")
    P.code(r"""
q.choice("As the reduction goes on (r from 0 to 100 %), what do the four edges do?",
         ["The NiO edges shrink and the Ni edges grow: each edge follows the amount of the crystal that makes it.",
          "All the edges grow together: the bar gets denser as it loses its oxygen.",
          "All the edges move to longer wavelengths: the lattice swells as the oxygen leaves.",
          "Nothing changes: the zirconia dominates the attenuation."],
         answer=0,
         why={1: "Move r in A and watch NiO(220): its jump gets smaller.",
              2: "In A, the dotted lines of the edges never move: an edge sits at 2d of its crystal.",
              3: "The gray curve of the zirconia is small next to the others, and it does not move with r."},
         explanation="Σ(λ) = (1 − r) Σ_NiO(λ) + r Σ_Ni(λ) + Σ_YSZ(λ): the part of the NiO falls as (1 − r), the part of the "
                     "Ni grows as r. So NiO(220) and NiO(200) shrink, Ni(200) and Ni(111) grow, each in proportion to r: "
                     "the height of an edge measures the amount of its crystal.",
         hints=["Each edge belongs to one crystal. What happens to the amount of NiO, and of Ni, as r grows?"],
         title="Q1. The edges")
_t = M.truth
q.number("Ni is a face-centered cubic crystal of side a = 3.524 Å. At which wavelength is the edge of its (111) planes? In Å.",
         value=_t["edge_ni111"], tol=0.005, unit="Å", sig=4,
         mistakes=[(_t["d_ni111"], "that is d₁₁₁: the edge is at λ = 2d"),
                   (2 * 3.524 / 3, "the square root: d₁₁₁ = a / √(1² + 1² + 1²) = a / √3"),
                   (2 * 3.524, "that would be d = a: the (111) planes are a / √3 apart")],
         hints=["d₁₁₁ = a / √(1² + 1² + 1²); the edge sits at λ = 2d (sin θ = 1 in Bragg's law)."],
         explanation=f"d₁₁₁ = a / √3 = 3.524 / 1.732 = {_t['d_ni111']:.4f} Å; the edge at λ = 2 d₁₁₁ = {_t['edge_ni111']:.4f} Å. "
                     f"The edge NiO(200) is at 2 × 4.177 / √4 = {_t['edge_nio200']:.3f} Å: only {_t['gap']:.3f} Å further "
                     "(module 2).", title="Q2. Where an edge sits")
""")
    P.md(r"""
## 2. The balance

The edges tell **how much** NiO and Ni a bar holds only once someone has said what height means what $r$: that needs
bars whose $r$ is known another way. The lab weighed four bars before ($m_0$) and after ($m$) their reduction: each NiO
reduced loses its oxygen atom, NiO + H₂ → Ni + H₂O, and the bar gets lighter.

> **The mass after a reduction $r$**: $m = m_0\,(1 - k\,r)$, with $k = w_\text{NiO}\,M_\text{O} / M_\text{NiO}$:
> $w_\text{NiO}$ = 0.56 is the mass fraction of NiO in the bar as made, $M_\text{O}$ = 16.00 g/mol and
> $M_\text{NiO}$ = 74.69 g/mol the molar masses of oxygen and of NiO. So $k$ = 0.56 × 16.00 / 74.69 = 0.120: a bar
> fully reduced loses 12 % of its mass.

In **B**, balance each of the four bars: the reduction degrees you find are those of the **standards** of module 4.
""")
    P.code(r"""
_t = M.truth
q.number(f"Without the balance: bar 1 weighed m₀ = {1000 * _t['m0_1']:.1f} mg before and m = {1000 * _t['m_1']:.1f} mg "
         "after. What is its reduction degree r, in %?",
         value=100 * _t["r_1"], tol=1.0, unit="%", sig=3,
         mistakes=[(100 * _t["dm_1"] / _t["m0_1"], "that is the mass lost Δm / m₀: divide by k too"),
                   (100 * _t["dm_1"] / _t["m0_1"] / 0.56, "k also contains M_O / M_NiO: only the oxygen leaves"),
                   (100 * (1 - _t["r_1"]), "that is the NiO left, 1 − r")],
         hints=["From m = m₀ (1 − k r): r = (m₀ − m) / (k m₀), with k = 0.120."],
         explanation=f"r = (m₀ − m) / (k m₀) = ({1000 * _t['m0_1']:.1f} − {1000 * _t['m_1']:.1f}) mg / (0.120 × "
                     f"{1000 * _t['m0_1']:.1f} mg) = {1000 * _t['dm_1']:.1f} / {120 * _t['m0_1']:.1f} = "
                     f"{100 * _t['dm_1'] / (_t['k_mass'] * _t['m0_1']):.0f} %. This is how Makowska et al. knew the reduction "
                     "degrees of their standards.", title="Q3. The balance")
q.choice("Fyr cannot weigh a support inside a stack, and cannot cut it. Why do neutrons see the NiO and the Ni through "
         "a ceramic bar, when X-rays of a lab hardly would?",
         ["Neutrons cross millimeters of nickel and zirconia easily, and their Bragg edges tell the two crystals apart in "
          "every pixel.",
          "Neutrons are absorbed by oxygen only, so they see where the oxygen is.",
          "Neutrons are magnetic, and nickel is magnetic while NiO is not.",
          "Neutrons heat the bar and the NiO glows."],
         answer=0,
         why={1: "Oxygen hardly absorbs neutrons: the edges of A come from scattering by the crystals.",
              2: "The edges of A are crystal planes, not magnetism: ODIN's polarized setup is another exercise.",
              3: "A beam of neutrons deposits a negligible energy."},
         explanation="X-rays are stopped by heavy atoms like nickel and zirconium within a fraction of a millimeter; "
                     "neutrons cross the 0.9 mm bar with T ≈ 0.9 (A: Σ about 1 cm⁻¹). And because their wavelength is "
                     "close to the spacings of the planes, their transmission shows the Bragg edges of each crystal.",
         hints=["Look at the transmission of the bar in A: Σ of about 1 cm⁻¹ over 0.09 cm. And what makes each jump?"],
         title="Q4. Why neutrons")
""")
