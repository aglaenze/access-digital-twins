"""Module 1 of the nanoparticles: why small angles (kit.scatter_bench: the student moves the radius and the wavelength
and finds the largest particles this setting sees), what each position of the sample changer puts in the beam
(kit.changer_bench), then the three measurements with Tomas's settings (panel or NICOS), the beam stop, the counting
time, the limits of the twin. Rebuilt on 2026-12-17 with benches (her request: the student does as much as possible
by themself); the texts and questions of the former module are kept where they fit."""
from page_texts import measurement_table


def make(P):
    P.md(r"""
## 1. Why small angles?

LoKI measures **small-angle neutron scattering** (SANS): neutrons deflected by a few degrees at most by objects of 1 to
100 nm in the sample. A neutron is also a wave. The waves scattered by all the points of one particle add up: straight
ahead they are all in step; a little off the beam the waves from the two sides of the particle get out of step and
cancel. Where they cancel, the bank sees a **dark ring**.
""")
    P.figure("sans_particles.png", "What you will measure: the particles in the liquid scatter at small angles.")
    P.code(r"""
q.choice("Batch 1 has particles of 5 nm, batch 2 of 20 nm. Which batch scatters its neutrons at the **smaller** angles? "
         "Guess first: the bench below lets you check.",
         ["Batch 2, the larger particles.", "Batch 1, the smaller particles.", "Both at the same angles.",
          "Neither: particles this small do not deflect neutrons."],
         answer=0, why={1: "The other way round: the waves from the two sides of a large particle get out of step sooner, "
                           "at a smaller angle. Move the radius in the bench and watch the first dark ring.",
                        2: "Move the radius in the bench: does the first dark ring stay in place?",
                        3: "Objects of 1 to 100 nm are exactly what SANS sees."},
         explanation="Large objects scatter at small angles: the waves from points far apart get out of step after a "
                     "small change of direction. In the bench, the first dark ring comes closer to the beam as R grows.",
         hints=["Two points far apart in a particle: does it take a small or a large change of direction for their "
                "waves to get out of step?"], title="Q1. Size and angle")
""")
    P.code(r"""
M.kit.symbols([
    ("R", "", "the radius of the particles (spheres), set in the bench", "nm (1 nm = 10 Å)", "Fyr's window: 4.5 to 5.5 nm"),
    ("λ", "λ = h / (m v)", "the wavelength of the neutron: h Planck's constant, m its mass, v its speed", "Å (10⁻¹⁰ m)",
     "6 Å: a neutron at 660 m/s"),
    ("L₂", "", "the distance from the sample to the rear bank", "m", "5 m with Tomas's settings"),
    ("r", "r = √(x² + y²)", "the distance on the bank from the axis of the beam to where the neutron lands; x and y: its "
     "place across the beam", "cm", "r = 20 cm"),
    ("2θ", "tan 2θ = r / L₂", "the scattering angle: the angle between the neutron's new direction and the beam", "degrees",
     "r = 20 cm at L₂ = 5 m: 2θ = 2.3°"),
])
M.kit.tomas("This is the rear bank as the sample sees it. First move the radius, then find the largest particles "
            "whose first dark ring this setting still shows, at <b>6 Å</b>.")
M.kit.scatter_bench(M)
""")
    P.code(r"""
import math
_big = 4.493 / (4 * math.pi * math.sin(math.atan(0.035 / 5.0) / 2) / 6.0) / 10
q.number("In the bench, at λ = 6 Å: what is the **largest radius** whose first dark ring still lies outside the beam "
         "stop (3.5 cm from the beam)? Read it on the slider, in nm.",
         value=_big, accept=(0.9 * _big, 1.07 * _big), unit="nm", calc=False,
         mistakes=[(_big * 10, "in Å: the slider is in nm"), (_big / 2, "go further: the ring is still outside the stop")],
         hints=["Move R up until the dashed ring in A touches the black square of the beam stop."],
         explanation=f"About {_big:.0f} nm. Larger particles put their first dark ring behind the beam stop: at this "
                     "wavelength and 5 m, the rear bank cannot see their shape any more. For larger objects LoKI moves "
                     "its bank farther (smaller angles) or uses longer wavelengths (module 5).",
         title="Q2. The largest particles at 6 Å")
q.choice("Press **all of LoKI's** wavelengths in the bench. What happens to the rings, and why?",
         ["They wash out: each wavelength puts its rings at another distance. To sort them back, LoKI must know the "
          "wavelength of each neutron.",
          "They stay sharp: the rings depend only on the size of the particles, not on the wavelength.",
          "They wash out because the neutrons of long wavelength are absorbed by the D₂O.",
          "They get sharper: more neutrons, better rings."],
         answer=0,
         why={1: "Move λ with one wavelength: does the first dark ring stay in place?",
              2: "The bench has no absorption: only the rings of each wavelength, added.",
              3: "More neutrons, yes, but each wavelength puts its rings elsewhere."},
         explanation="The angle of the first dark ring grows with λ (it is where Q·R = 4.49, and Q depends on the angle "
                     "and on λ, module 2). All the wavelengths at once blur the rings. LoKI records the time of flight "
                     "of each neutron, which gives its wavelength: module 2 sorts them back.",
         hints=["With one wavelength, move λ from 3 to 11 Å and watch the dashed ring."], title="Q3. All the wavelengths")
""")
    P.md(r"""
## 2. Three measurements

The **choppers** of LoKI select a band of wavelengths; the **collimation** (3, 5 or 8 m long) makes the beam parallel;
the **sample changer** puts one cell at a time in the beam; the **detector banks** record where each neutron lands
and when. Every SANS experiment measures three positions of the changer, **in the same configuration**.
""")
    P.code(r"""
M.kit.changer_bench(M)
q.choice("Why measure the **solvent** alone (D₂O in the same kind of cell)?",
         ["The liquid and the cell scatter too: their scattering is subtracted from the sample's, leaving that of the "
          "particles.", "To check that the solvent is clean.",
          "To calibrate the wavelength: the D₂O run tells how fast the neutrons cross the cell of the sample.",
          "It is not needed: D₂O does not scatter, since heavy water is transparent to neutrons of these wavelengths."],
         answer=0, why={1: "That is a side benefit; the reason is the subtraction (step 2 of the bench).",
                        2: "The wavelength comes from the time of flight, not from the solvent.",
                        3: "Every liquid scatters a little (incoherently, mostly the hydrogen and deuterium), and the cell too."},
         explanation="Sample = particles + solvent + cell; solvent run = solvent + cell. The difference is the "
                     "particles (after each run is corrected for its own transmission).",
         hints=["What does the sample contain besides the particles? Look at the chips of position 3."],
         title="Q4. The solvent")
""")
    P.md(r"""
Tomas chose the **3 m collimation** with the detector at **5 m** (the most neutrons, a range of angles that suits
particles of a few nm), no pulse skipping, and both shutters open. The **power of the source** (2 or 5 MW, at the top
of the app) is not yours to set, as at ESS: the counts are proportional to it, and so are those of the monitors, so the
reduced curve is the same, as for a longer count.

""" + measurement_table([
        ("1", "empty beam", "60"), ("2", "D2O (the solvent)", "300"), ("3", "your batch", "300")],
        ("Measurement", "Sample", "Time (s)")) + r"""
""")
    P.code(r"""
q.choice("Why is the empty beam counted for only 60 s, but the solvent and the sample for 300 s each?",
         ["The empty beam only measures the full beam on the monitor; the scattering of the solvent and of the sample "
          "is weak.",
          "The empty beam could damage the detector: the full beam hits it directly, so it is exposed as little as "
          "possible.",
          "The empty beam is not used in the analysis.",
          "To save beam time for the sample: the empty beam would need as long, but its error bars matter less."],
         answer=0, why={1: "The beam stop protects the detector; the reason is statistics.",
                        2: "It is: it gives the transmission of the sample and of the solvent.",
                        3: "It does not: a monitor in the full beam counts many neutrons in a few seconds."},
         explanation="Few neutrons are scattered at small angles: small error bars on I(Q) need long counts of the "
                     "sample and of the solvent (whose noise ends up in the result after the subtraction). The empty "
                     "beam only measures the transmission, with the full beam.",
         hints=["Which measurement has many neutrons, which has few?"], title="Q5. Counting times")
""")
    P.md(r"""
The first count of a new sample starts a McStas simulation (a few minutes; then cached); the following ones take
about a minute (writing the events).
""")
    P.measure(r"""
### Your measurements, with the panel

In the panel: both shutters **open**, *Collimation* **3m**, *Pulse skipping* **off**, *Detector* **5.0** m. Then, for
each line of the table, choose the *Sample* (empty_beam, d2o, your batch), the *Time*, a title, and click **Count**.
""", r"""
### Your measurements, in NICOS

Tab **Experiment**: **Find my proposal**, choose your proposal (3001), **Apply**. Then, tab **Instrument interaction**,
one command at a time:

```
move(heavy_shutter, 'open', shutter, 'open', collimation, '3m', pulse_skipping, 'off', detector_distance, 5)
move(sample_holder, 'empty_beam')
with nexusfile_open('empty beam 3m'): count(t=60)
move(sample_holder, 'd2o')
with nexusfile_open('D2O 3m'): count(t=300)
move(sample_holder, '<your batch, as mounted above>')
with nexusfile_open('batch 3m'): count(t=300)
```

`nexusfile_open` is the ESS command that records everything measured inside it in one NeXus file, in the folder of
your proposal. Your files appear below (click *Refresh my files*).
""")
    P.md(r"""
**Your detector image** (shown by the panel after each count): the direct beam is stopped by the **beam stop** (the
dark square in the middle). Around it, the scattered neutrons: the closer to the beam stop, the smaller the angle.
With the detector at 5 m, the sides of the rear bank are hidden by the middle banks, closer to the sample.
""")
    P.code(r"""
q.choice("Why is there a **beam stop** in the middle of the detector?",
         ["The direct beam, much more intense than the scattered neutrons, would blind (and wear out) the detector "
          "there.", "To stop the neutrons scattered at large angles, which would otherwise hide the signal at small angles.",
          "To hold the sample.",
          "To measure the transmission: it counts the neutrons that went straight through the sample."],
         answer=0, why={1: "Those arrive far from the center, on the front banks.",
                        2: "The sample is 5 m upstream.",
                        3: "The transmission is measured by the monitor, not the beam stop."},
         explanation="Most neutrons go straight through: the scattered ones are a small fraction. The beam stop hides "
                     "the direct beam so that the detector counts the scattered neutrons around it.",
         hints=["Most neutrons cross the sample without being deflected."], title="Q6. The beam stop")
q.choice("You measure the sample for 30 s, then for 300 s, in the same configuration. What happens on the real LoKI?",
         ["The error bars are about 3 times smaller, and the radius more precise.",
          "The error bars are 10 times smaller.",
          "The error bars do not change, only the curve gets smoother.",
          "The radius changes: longer counts give larger particles."],
         answer=0, why={1: "10 times more neutrons, but the error on N counts is √N: errors 1/√10 ≈ 1/3.2 as large.",
                        2: "A smoother curve is precisely smaller error bars.",
                        3: "The particles are the same; only the precision improves."},
         explanation="Counting statistics: N counts have an uncertainty √N, so a relative error √N / N = 1/√N; 10 times "
                     "longer gives errors √10 ≈ 3.2 times smaller. (In this twin the error bars stop shrinking after "
                     "a few seconds of counting: see its limits below.)",
         hints=["N counts have an uncertainty √N: what is the relative error √N / N when N is multiplied by 10?"],
         title="Q7. Counting time")
""")
    P.md(r"""
**How the twin produces your measurements (and its limits).** The beamline up to the sample is the official McStas
model of LoKI, simulated once per configuration. The sample scatters with the exact cross-section of identical silica
spheres. Each detected neutron is written, with its pixel of the real LoKI and its arrival time, in a NeXus file of
the real instrument's format, then reduced by the ESS software (module 2). Simplifications: the files hold a random
sample of the neutrons (LoKI detects about 6 million neutrons per second from this sample: a 300 s file keeps 1 in
450), the empty cell is not measured separately (the solvent run includes the cell), and the transmission monitor
always sees the beam. **Precision:** the simulation follows about 13 million neutron paths, so its own noise is about
0.7 % per Q bin (up to 1.3 % at the smallest Q). The real LoKI counts more neutrons than that in a few seconds: beyond
that, the error bars of the twin no longer shrink with the counting time, as they would on the real instrument.
""")
