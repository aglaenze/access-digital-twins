"""Module 2 of the nanoparticles: Q, neutron by neutron (kit.q_bench: the student picks one of their own neutrons and
computes its wavelength, angle and Q), the reduction (kit.reduce_bench: the student subtracts the solvent from the
batch, both reduced apart by esssans), reading the curve, what is in a file. Rebuilt on 2026-12-17 with benches; the
questions of the former module are kept."""


def make(P):
    P.md(r"""
## 1. Q, neutron by neutron

Module 1 showed it: the rings of a particle move with the wavelength. What the particles set is not the angle alone
but a combination of the angle and the wavelength, the **scattering vector** $Q$. LoKI records two numbers for each
neutron: **where** it lands (its pixel) and **when** (its time after the pulse left the source).
""")
    P.code(r"""
M.kit.symbols([
    ("t", "", "the time of flight: from the pulse at the source to the detection", "ms (10⁻³ s)", "35 ms"),
    ("L", "", "the flight path: from the source to the pixel", "m", "28.6 m (rear bank at 5 m)"),
    ("λ", "λ = 3956 · t / L", "the wavelength: 3956 m·Å/s is h / m of the neutron; t in s, L in m", "Å",
     "t = 0.035 s, L = 28.6 m: λ = 4.84 Å"),
    ("L₂, r", "r = √(x² + y²)", "sample to pixel; the distance of the pixel from the axis of the beam", "m, cm",
     "L₂ = 5.08 m, r = 17 cm"),
    ("2θ", "tan 2θ = r / L₂", "the scattering angle; θ is half of it", "degrees", "r = 17 cm: 2θ = 1.92°, θ = 0.96°"),
    ("Q", "Q = 4π sin θ / λ", "the scattering vector: what the particles set, whatever the wavelength", "Å⁻¹",
     "θ = 0.96°, λ = 4.84 Å: Q = 0.0434 Å⁻¹"),
])
M.kit.q_bench(M)
""")
    P.code(r"""
def _q():
    return M.kit.picked(M, "q")
def _q_expl():
    l, tt = M.kit.picked(M, "lam"), M.kit.picked(M, "two_theta_deg")
    return (f"Q = 4π sin θ / λ, with θ = 2θ / 2 = {tt / 2:.3f}° and λ = {l:.2f} Å: Q = 4π × sin {tt / 2:.3f}° / {l:.2f} = "
            f"{_q():.4f} Å⁻¹.")
def _q_mist():
    l, tt = M.kit.picked(M, "lam"), M.kit.picked(M, "two_theta_deg")
    import math
    return [(4 * math.pi * math.sin(math.radians(tt)) / l, "that uses 2θ: Q = 4π sin θ / λ with θ, half the angle"),
            (4 * math.pi * math.sin(math.radians(tt / 2)) * l, "divide by λ, do not multiply"),
            (4 * math.pi * tt / 2 / l, "take the sine of θ (in degrees here), not θ itself")]
q.number("**Your neutron** (B of the bench, steps 1 and 2 done): what is its scattering vector $Q$, in Å⁻¹?",
         value=_q, tol=0.02, rel=True, unit="Å⁻¹", sig=3, mistakes=_q_mist,
         hints=["Q = 4π sin θ / λ, θ being half of your 2θ.", "Pick a neutron and do steps 1 and 2 of the bench first."],
         explanation=_q_expl, title="Q1. The Q of your neutron")
q.choice("In C of the bench, the same test particles at three wavelengths. What do the two views show?",
         ["Against the angle, three different curves; against Q, one curve: Q, not the angle, is what the particles set.",
          "Against Q, three curves: each wavelength sees other particles.",
          "The curves are the same in both views: the wavelength changes nothing.",
          "Against the angle, one curve: the angle is what the particles set."],
         answer=0,
         why={1: "Switch C to Q: how many curves can you tell apart?",
              2: "Switch C to the angle: are the three curves on top of each other?",
              3: "Switch C to the angle: do the dips sit at the same angle for the three wavelengths?"},
         explanation="A neutron of short wavelength deflected by a small angle has the same Q as a long one deflected "
                     "more, and sees the same structure. So LoKI turns every neutron into its own Q, then counts the "
                     "neutrons per bin of Q, whatever their wavelength: one curve, I(Q).",
         hints=["Count the curves you can tell apart in each view."], title="Q2. One curve")
q.number("A structure of size D scatters mostly around Q ≈ 2π / D. Around which Q do structures of D = 10 nm (100 Å) "
         "scatter (Å⁻¹)?", value=0.0628, tol=0.003, unit="Å⁻¹",
         mistakes=[(0.628, "D must be in Å here: 10 nm = 100 Å"), (0.01, "Q ≈ 2π/D, not 1/D")],
         hints=["Q is in Å⁻¹, so D must be in Å."],
         explanation="Q ≈ 2π / D = 2π / 100 Å = 0.063 Å⁻¹: in the middle of the range of your curve. Particles twice as "
                     "large would scatter at half that Q.", title="Q3. Size and Q")
""")
    P.md(r"""
## 2. The reduction: from neutrons to I(Q)

The official ESS software (`esssans`) turns your files into a **scattering curve**. For each neutron it computes λ
and Q as you just did; then, bin of Q by bin of Q, it normalizes by the **incident monitor** (the neutrons that
reached the sample), corrects for the **transmission** of the cell (from the empty beam), for the **solid angle** of
each pixel and the efficiency of the detector, and divides by the thickness of the sample (1 mm). Below, your batch
and your solvent, each reduced **alone** this way (about two minutes the first time). The last step is yours: the
subtraction.
""")
    P.code(r"""
M.kit.symbols([
    ("I(Q)", "I = (neutrons scattered per second into a small solid angle ΔΩ around Q) / (neutrons per second on "
     "the sample × ΔΩ × thickness)", "the scattering curve in absolute units: the fraction of the neutrons scattered "
     "per cm of sample and per steradian", "cm⁻¹ sr⁻¹", "about 4 cm⁻¹ sr⁻¹ at the smallest Q of a batch"),
    ("f", "I_particles = I_batch − f × I_solvent", "the part of the solvent subtracted, at every Q", "(no unit)",
     "f = 0: nothing subtracted"),
])
M.kit.tomas("Move f slowly and watch the <b>largest Q</b>, on the right: there silica spheres of a few nm scatter "
            "almost nothing.")
M.kit.reduce_bench(M)
""")
    P.code(r"""
q.choice("What does the **subtraction of the solvent** remove?",
         ["The scattering of the heavy water and of the quartz cell, which are in both measurements.",
          "The particles: what is left is the scattering of the heavy water and of the cell.",
          "The direct beam: the neutrons that crossed the sample without being scattered.",
          "The noise of the detector."],
         answer=0, why={1: "The particles are only in the batch: they remain (the red points).",
                        2: "The direct beam is hidden by the beam stop.",
                        3: "Noise does not subtract away: it adds (the error bars grow)."},
         explanation="Each run, corrected for its own transmission, is subtracted: what is left is due to the "
                     "particles alone.", hints=["What is in both runs? Module 1, the sample changer."],
         title="Q4. The subtraction")
q.choice("Which f did you keep in the bench, and why does that value make sense?",
         ["About 1: each count is already corrected for its cell, so the whole solvent is subtracted; the same cell and "
          "D₂O cancel.",
          "About 0.5: half the batch is solvent.",
          "About 0.01: the particles take 1 % of the volume.",
          "Any f: it only moves the curve up or down."],
         answer=0,
         why={1: "Try f = 0.5 in the bench: what is left at large Q?",
              2: "With f = 0.01 almost all the D₂O stays in: look at the large Q.",
              3: "Look at the large Q: too little f leaves a flat level, too much goes below zero (▼)."},
         explanation="The batch is 99 % D₂O by volume (1 % particles), in the same cell: once each count is divided by "
                     "what its cell lets through, the solvent is subtracted whole, f = 1. Strictly 0.99, since the "
                     "particles take 1 % of the volume; that moves the level at large Q by about 0.5 × 10⁻³ cm⁻¹ sr⁻¹, "
                     "the size of its noise. The reduction of ESS subtracts f = 1.",
         hints=["Compare, in the bench, the large Q for f a little below and a little above the value you kept."],
         title="Q5. The whole solvent")
""")
    P.md(r"""
## 3. Reading the curve

Both axes are logarithmic: each step is a factor of 10. At low $Q$ the curve is flat: the waves from the whole
particle are in step. Then it falls steeply, with dips: the shape of the particles shows (module 4). At the highest
$Q$ the points scatter, with large error bars: few neutrons are scattered there by the particles, and the solvent
subtracted scattered more than they did.
""")
    P.code(r"""
q.choice("On your curve, where are the **largest structures** of the sample seen?",
         ["At the smallest Q, measured by the rear bank.", "At the largest Q, measured by the front banks.",
          "Everywhere the same.", "Nowhere: I(Q) gives only the amount of particles."],
         answer=0, why={1: "Large Q = small distances: details of a few Å.",
                        2: "Each Q corresponds to a size, about 2π/Q.",
                        3: "The amount sets the height of the curve, the size sets where it bends."},
         explanation="A size D scatters around Q ≈ 2π/D: the whole particles (about 10 nm across) show at the lowest Q, "
                     "where the curve is flat and then starts to fall.", hints=["Q ≈ 2π / size (Q3)."],
         title="Q6. Reading I(Q)")
q.choice("Why does it matter that I(Q) is in **absolute units** (cm⁻¹ sr⁻¹)?",
         ["The height of the curve then depends on the amount of particles and their contrast: a fit gives the volume "
          "fraction.",
          "It makes the curve look nicer.",
          "It is required to read the radius: the radius comes from the height of the curve at the smallest Q.",
          "It removes the background: the scattering of the solvent cancels once the curve is in cm⁻¹ sr⁻¹."],
         answer=0, why={1: "It changes the meaning of the numbers, not the look.",
                        2: "The radius comes from the shape of the curve (where it falls), not its height.",
                        3: "The background is removed by the subtraction."},
         explanation="Normalized by the incident neutrons, the transmission and the thickness, I(Q) no longer depends on "
                     "the instrument or the counting time: module 4 reads the volume fraction from its height, and two "
                     "instruments can be compared.",
         hints=["What does the height of the curve tell, once in absolute units?"], title="Q7. Absolute units")
""")
    P.md(r"""
**Under the hood**: what your files contain, and the steps of the ESS software.
""")
    P.code('import analysis_chain\nanalysis_chain.section("loki", M.instrument)')
    P.code(r"""
q.choice("What does a LoKI detector record for **each neutron** (open *Under the hood* above)?",
         ["Which pixel it hit and when it arrived after the source pulse: the pixel gives the angle, the time gives λ.",
          "Its scattering vector Q, measured directly by the detector from the straw it hit and its energy.",
          "The size of the particle that scattered it, from the angle at which the neutron was deflected.",
          "Nothing: only the total number of neutrons."],
         answer=0, why={1: "Q is computed afterwards, from the angle and the wavelength (your neutron, Q1).",
                        2: "The size comes at the very end, from a model fitted to I(Q).",
                        3: "Each neutron is recorded as an event, with its pixel and its time."},
         explanation="Two numbers per neutron: the pixel (event_id) and the arrival time (event_time_offset). The "
                     "reduction turns them into λ and the angle, then Q, then I(Q).",
         hints=["Which two numbers did the bench give you for your neutron?"], title="Q8. What is in a file?")
""")
    P.further("Why Tomas did not put the detector at 10 m with this collimation.", r"""
dt = 33.5 * (11.5 - 3) / 3956 * 1e3
q.number("The twin refuses the 3 m collimation (band 3-11.5 Å) with the detector at 10 m. The far detector is 33.5 m "
         "from the source. How much later than a 3 Å neutron does an 11.5 Å neutron arrive? (t = L·λ/3956 s, "
         "L in m, λ in Å)", value=dt, tol=1.5, unit="ms",
         mistakes=[(33.5 * 11.5 / 3956 * 1e3, "the flight time of the 11.5 Å neutron alone; subtract that of the 3 Å one"),
                   (dt / 1e3, "in seconds; the answer is asked in ms")],
         hints=["Compute t = L·λ/3956 for each of the two wavelengths and subtract; t comes in seconds, the answer in ms."],
         explanation=f"Δt = L (λ_slow − λ_fast) / 3956 = 33.5 × (11.5 − 3) / 3956 = {dt:.1f} ms, more than the 71.4 ms "
                     "between two ESS pulses: the slowest neutrons of one pulse would arrive with the fastest of the next "
                     f"one, and get a wrong wavelength (frame overlap). At 5 m (28.5 m from the source) the spread is "
                     f"{28.5 * 8.5 / 3956 * 1e3:.0f} ms: no overlap.",
         title="X1. Frame overlap")
""")
