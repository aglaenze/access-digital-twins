"""Module 1 of the battery: "Why neutrons see lithium". The cell seen edge-on with X-rays and neutrons, layer by
layer (kit.contrast_bench, part A: a guess of the darkest layer first); the electrode filled with lithium (part B); the
student reads the transmissions and computes the change of attenuation and the relative changes himself."""


def make(P):
    P.md(r"""
## 1. Two beams, one cell

Fyr's cell stands edge-on in the beam: its layers are horizontal disks, and the beam crosses each of them along a
diameter, 16 mm. Behind the cell, the camera counts what comes through. A thick or strongly absorbing layer lets few
particles through and looks **dark**.
""")
    P.code(r"""
M.kit.symbols([
    ("L", "—", "the length of material the beam crosses", "cm", "the disks: L = 16 mm = 1.6 cm"),
    ("T", "T = I / I₀", "the transmission: the fraction of the beam that comes through (I behind, I₀ in front)",
     "no unit, 0 to 1", "T = 0.18: 18 % of the neutrons come through"),
    ("μ", "T = e^(−μ L), so μ = −ln(T) / L", "the attenuation coefficient: how strongly a material removes the beam, per cm",
     "cm⁻¹", "μ = 1.07 cm⁻¹ and L = 1.6 cm give T = e^(−1.07 × 1.6) = 0.18"),
])
M.kit.maja("Look at the cell with both beams. But first: with neutrons, which layer will be the darkest? Click it, then compare.")
""")
    P.code("M.kit.contrast_bench(M)")
    P.code(r"""
_t = M.truth
q.choice("In A, the **lithium metal** is the darkest layer with neutrons, and the most transparent with X-rays. Why?",
         ["X-rays interact with the electrons, and lithium has only three; neutrons interact with the nuclei, and a "
          "nucleus of lithium (above all ⁶Li) absorbs neutrons strongly.",
          "The lithium metal layer is the thickest of the cell, so it removes the most neutrons.",
          "Neutrons are slowed down by light atoms and stop in the lithium.",
          "X-rays pass through metals, neutrons do not."],
         answer=0,
         why={1: "It is 0.75 mm thick, thinner than the steel collectors (1 mm); and the beam crosses 16 mm of every layer.",
              2: "The neutrons of ODIN are already slow; lithium removes them by absorption, not by slowing them.",
              3: "Neutrons cross the steel and the aluminum of the casing easily: look at their T in A."},
         explanation=f"μ for neutrons: lithium metal {_t['n_li']:.1f} cm⁻¹ against {_t['n_g0']:.2f} for the graphite; for "
                     f"X-rays at 100 keV: lithium {_t['x_li']:.3f} cm⁻¹, the least of all the layers. X-rays see electrons: "
                     "heavy elements stand out, light ones vanish. Neutrons see nuclei: some light ones, hydrogen, "
                     "lithium, boron, stand out.",
         hints=["What does each beam interact with in an atom? How many electrons has lithium?"],
         title="Q1. The darkest layer")
""")
    P.md(r"""
## 2. Lithium in the graphite

While the cell charges, lithium enters the graphite. Its amount is written $\text{Li}_x\text{C}_6$.
""")
    P.code(r"""
M.kit.symbols([
    ("x", "x = (lithium atoms) / (6 carbon atoms)", "how full the graphite is: 0 empty, 1 full (LiC₆)", "no unit, 0 to 1",
     "x = 0.5: one lithium atom for twelve carbons"),
    ("T₀", "T at x = 0", "the transmission of the electrode before any lithium", "no unit", "read in B at x = 0"),
    ("Δμ", "Δμ = −ln(T / T₀) / L", "the change of attenuation that the lithium adds", "cm⁻¹",
     "T = 0.09, T₀ = 0.18, L = 1.6 cm: Δμ = −ln(0.5) / 1.6 = 0.43 cm⁻¹"),
])
""", )
    P.code(r"""
import math
_t = M.truth
_T0 = math.exp(-_t["n_g0"] * 1.6)
_T1 = math.exp(-(_t["n_g0"] + _t["dmu1"]) * 1.6)
q.numbers("Move x in B. With **neutrons**, read the transmission of the 16 mm of electrode at x = 0 (T₀) and at x = 1 "
          "(T), then compute the change of attenuation Δμ that the lithium adds.",
          [dict(label="T₀ (x = 0)", value=_T0, tol=0.002, sig=3, hint="B: the line under the plot, neutrons, at x = 0."),
           dict(label="T (x = 1)", value=_T1, tol=0.002, sig=3, hint="B: the same line, slider at x = 1."),
           dict(label="Δμ", value=_t["dmu1"], f=lambda xs: -math.log(xs[1] / xs[0]) / 1.6, tol=0.02, unit="cm⁻¹", sig=3,
                hint="Δμ = −ln(T / T₀) / L, with L in cm.")],
          hints=["Each box is checked with the numbers you typed before it."],
          explanation=lambda: f"Δμ = −ln(T / T₀) / L = −ln({_T1:.4f} / {_T0:.4f}) / 1.6 cm = {_t['dmu1']:.2f} cm⁻¹.",
          title="Q2. The change of attenuation")
q.numbers("Now compare the two beams: by how many **percent** does the transmission of the electrode fall when it "
          "fills from x = 0 to x = 1? Read T₀ and T for X-rays in B, and use your neutron values of Q2.",
          [dict(label="X-rays", value=_t["xray_change_pct"], tol=0.3, unit="%", sig=2,
                hint="Relative fall = (T₀ − T) / T₀ × 100, with the X-ray values of B."),
           dict(label="neutrons", value=_t["neutron_change_pct"], tol=1.0, unit="%", sig=2,
                hint="The same formula with your neutron values of Q2.")],
          explanation=f"(T₀ − T) / T₀ × 100: X-rays {_t['xray_change_pct']:.1f} %, neutrons {_t['neutron_change_pct']:.0f} %.",
          title="Q3. X-rays or neutrons")
""")
    P.code(r"""
_t = M.truth
q.choice("Which sentence will you write in your notes for Fyr?",
         [f"Filling the electrode with lithium lowers the neutron transmission by about {_t['neutron_change_pct']:.0f} % "
          f"and the X-ray one by about {_t['xray_change_pct']:.0f} %: neutrons can follow the lithium in a closed cell.",
          f"Filling the electrode with lithium lowers the X-ray transmission by about {_t['neutron_change_pct']:.0f} % and "
          f"the neutron one by about {_t['xray_change_pct']:.0f} %: X-rays are the better probe.",
          "Both beams see the lithium equally: the choice of neutrons is only about the casing.",
          "Neither beam sees the lithium: only the lithium metal layer is visible."],
         answer=0,
         why={1: "Swap them back: compare with your numbers of Q3.", 2: "Compare your two percentages of Q3.",
              3: "Q2: Δμ is far from zero for neutrons."},
         explanation="Your two percentages of Q3. That is why the cell is filmed with neutrons, as Strobl et al. did.",
         hints=["Your numbers of Q3, side by side."], title="Q4. For Fyr")
""")
