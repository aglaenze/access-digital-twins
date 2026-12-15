"""Module 4 of the steel: "Measure under load". What the series needs and why a reference; the load room (or NICOS):
the student counts the dark, the open beam, the specimen without load and pulled; the edges of the middle by eye,
then fitted (kit.fit_step, fit_bench); the strain and its error from the student's own fits; why negative."""


def make(P):
    P.md(r"""
## 1. What the measurement needs

Module 3 chose the setup: WFM with δ = 0.30 m, the pinhole of 30 mm, the Timepix3 detector that times every neutron.
A strain is the difference between two edges: the same specimen **without load** (the reference, $\lambda_0$) and
**pulled** ($\lambda$). Each edge is read from a transmission, $T = (S - D) / (O - D)$ at every wavelength: the
specimen $S$, the **open beam** $O$ (the beam without the specimen) and the **dark** $D$ (the shutter closed: what
the detector counts without neutrons).
""")
    P.code(r"""
_t = M.truth
q.choice("The lattice parameter of this steel is known (a = 3.606 Å), so the edge without load should be at "
         f"2a/√3 = {_t['edge111']:.4f} Å. Why still spend beam on the specimen without load?",
         ["Because the edge measured on ODIN is not exactly at the computed place: the composition of this very steel "
          "and the timing of the instrument move it, by a good part of the strain itself.",
          "Because the specimen might be broken.",
          "To check that the shutter works.",
          "It is not needed: the computed value is more precise than any measurement."],
         answer=0,
         why={1: "A broken specimen would not hold the load at all.",
              2: "The dark checks the shutter, not the reference.",
              3: "A computed value is only as good as a and the calibration of the instrument."},
         explanation=f"On the twin, this specimen without load shows its edge at {_t['lam0_twin']:.4f} Å, not "
                     f"{_t['edge111']:.4f} Å: {1e3 * (_t['lam0_twin'] - _t['edge111']):+.1f} mÅ, that is "
                     f"{1e4 * (_t['lam0_twin'] - _t['edge111']) / _t['edge111']:+.1f} × 10⁻⁴, "
                     f"{100 * abs(_t['lam0_twin'] - _t['edge111']) / _t['edge111'] / abs(_t['ebeam_middle']):.0f} % of the "
                     "strain to measure. Where exactly the edge appears depends on the instrument (its flight path, the time "
                     "origin of its pulses) and on the steel itself (its composition, its history). Measured on the "
                     "same specimen with the same setup, all of this cancels in λ − λ₀.",
         hints=["Compare: how large is the strain to measure, as a fraction? And how well is the place of an edge known "
                "without measuring it?"], title="Q1. Why a reference")
""")
    P.measure(r"""
## 2. Measure

This is the load room: ODIN is set as module 3 chose; you set the **shutter**, the place of the **specimen** (in the
beam, or moved out of it for the open beam) and the **force** of the load frame, then count 60 s. Fill the series of
B: **one dark, then four counts of each**: open beam, specimen without load, specimen pulled with **10.75 kN**. Each
count takes the twin about a minute to compute: about a quarter of an hour in all. Start with the dark and the open
beam while you read on.
""", r"""
## 2. Measure in NICOS

You measure in **NICOS**. Set ODIN as module 3 chose: `move(choppers, 'wfm')`, `move(wfm_delta, 0.3)`,
`move(pinhole, 0.03)`, `move(diffuser, 'in')`. Then fill the series below, each count recorded in a file, e.g.
`with nexusfile_open('dark'): count(t=60)`: **one dark** (`move(shutter, 'closed')`), then **four counts of 60 s
of each**: the open beam (`move(shutter, 'open')`, specimen out: `move(stage_x, 500)`, `move(load, 0)`), the specimen
without load (`move(stage_x, 0)`), the specimen pulled (`move(load, 10.75)`). The list below follows your files.
""")
    P.code("M.kit.maja(\"One more thing: the frame is set to 0 kN before the open beam and the reference, and to exactly "
           "<b>10.75 kN</b> for the loaded counts. And don't move the specimen in between: the reference and the loaded "
           "counts must see the same steel.\")")
    P.md(r"""
## 3. Where are the edges?

Once B is full, press **Read and fit my series**. The bench shows the transmission of the **middle** of the
specimen around the (111) edge, without load (gray) and pulled (red). Place each edge **by eye** first: drag the
markers onto the middle of each jump. Then **fit**: a smoothed step (the model of an edge, the step blurred by the
resolution of WFM) is moved until it passes closest to all the points, each weighted by its error bar. The fit gives
each position with its **error**.
""")
    P.code("M.kit.fit_step(M)")
    P.code(r"""
def _e():
    return 1e3 * M.kit.mine(M, "middle", "e")
def _e_expl():
    l, l0 = M.kit.mine(M, "middle", "load.lam_edge"), M.kit.mine(M, "middle", "ref.lam_edge")
    return (f"ε = (λ − λ₀) / λ₀ = ({l:.4f} − {l0:.4f}) / {l0:.4f} = {(l - l0) / l0:.2e} = {1e3 * (l - l0) / l0:.2f} × 10⁻³. "
            f"Module 1 predicted −ν σ / E = {1e3 * M.truth['ebeam_middle']:.2f} × 10⁻³ for the middle.")
def _e_mist():
    l, l0 = M.kit.mine(M, "middle", "load.lam_edge"), M.kit.mine(M, "middle", "ref.lam_edge")
    return [(-1e3 * (l - l0) / l0, "check the order: λ − λ₀, loaded minus reference"),
            ((l - l0) / l0, "that is ε itself: give it in units of 10⁻³ (× 1000)"),
            (1e3 * (l - l0), "that is λ − λ₀ in mÅ: divide by λ₀")]
q.number("From your **fitted** edges (B of the bench), what is the strain $\\varepsilon$ of the middle along the beam? "
         "In units of 10⁻³, with its sign.",
         value=_e, tol=0.03, unit="× 10⁻³", sig=2, mistakes=_e_mist,
         hints=["ε = (λ − λ₀) / λ₀, λ the loaded edge, λ₀ the edge without load.",
                "Press Read and fit my series first, then fit in the bench."],
         explanation=_e_expl, title="Q2. The strain")
def _de():
    return 1e3 * M.kit.mine(M, "middle", "de")
def _de_expl():
    a, b = M.kit.mine(M, "middle", "load.dlam"), M.kit.mine(M, "middle", "ref.dlam")
    l0 = M.kit.mine(M, "middle", "ref.lam_edge")
    return (f"σ_ε = √(σ_λ² + σ_λ₀²) / λ₀ = √({a:.4f}² + {b:.4f}²) / {l0:.4f} = {1e3 * (a * a + b * b) ** 0.5 / l0:.2f} × 10⁻³. "
            f"Your strain is {abs(_e()) / max(_de(), 1e-9):.1f} errors from zero.")
def _de_mist():
    a, b = M.kit.mine(M, "middle", "load.dlam"), M.kit.mine(M, "middle", "ref.dlam")
    l0 = M.kit.mine(M, "middle", "ref.lam_edge")
    return [(1e3 * (a + b) / l0, "errors of independent measurements add in quadrature: √(a² + b²), not a + b"),
            (1e3 * (a * a + b * b) ** 0.5, "divide by λ₀")]
q.number("And its error $\\sigma_\\varepsilon$, from the errors of the two fitted positions? In units of 10⁻³.",
         value=_de, tol=0.02, unit="× 10⁻³", sig=2, mistakes=_de_mist,
         hints=["Two independent errors add in quadrature."], explanation=_de_expl, title="Q3. Its error")
q.choice("The frame **pulls** the specimen, yet the edge moved to a **shorter** wavelength. Why?",
         ["The beam crosses the thickness: the edge measures the spacing along the beam, and a pulled bar gets thinner "
          "across the force (Poisson).",
          "The load compresses the steel.",
          "The fit is wrong: a pulled steel must give a positive strain.",
          "The neutrons lose energy in the loaded steel."],
         answer=0,
         why={1: "The frame pulls: along x the lattice stretches.",
              2: "The sign is physics, as module 1 predicted for the strain along the beam.",
              3: "The edge is a matter of the planes reflecting, not of the energy of the neutrons."},
         explanation="The edge measures d of the planes facing the beam (module 2), so the strain along the beam: "
                     "ε⊥ = −ν σ / E, negative. Along the force the lattice stretches by σ / E, about three times "
                     "more; to see it, the beam would have to cross the specimen along x (or a diffractometer measure "
                     "at 90°).",
         hints=["Which planes make the edge, and which way does the pulled bar shrink?"], title="Q4. Why negative")
""")
    P.code("M.kit.maja(\"Measured at V20 in 2018, this very specimen gave −0.76 ± 0.30 × 10⁻³ in its middle, after 25 "
           "and 48 hours of beam. Compare with yours, and with the time you spent.\")")
