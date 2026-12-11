"""Module 1 of the nanoparticles: what SANS measures, the three measurements (empty beam, solvent, sample) with Tomas's
settings. Texts from the former loki/gen_student_page.py (deleted 2026-12-04) (introduction, parts 1-2) and the MSc notebook (before you measure,
part 0); the questions come right after what they are about (her rule of 2026-12-02)."""
from page_texts import measurement_table


# code level 3: "Write your own analysis" (the given lines, then a solution)
OWN_RATES_GIVEN = r"""
import os
f = M.kit.triple(M)                                  # the files of your batch, the solvent and the empty beam
rate = lambda path: M.kit.rate(M, path)              # neutrons detected per second in the count of a file
for kind, path in f.items():
    print(kind, os.path.basename(path) if path else None, rate(path) if path else "")
ratio = None
"""
OWN_RATES_SOLUTION = r"""
ratio = rate(f['sample']) / rate(f['solvent'])
print(f"{ratio:.3f}: your batch scatters {100 * (ratio - 1):.0f} % more neutrons than the solvent alone")
"""


def make(P):
    P.md(r"""
## What LoKI measures

LoKI measures **small-angle neutron scattering** (SANS): neutrons deflected by a few degrees at most by objects of 1 to
100 nm dispersed in the sample. Why do small objects deflect neutrons at small angles? A neutron is also a wave; the
waves scattered by the different points of one particle add up. At small angles they are all in step and add up fully;
farther out, the waves from the two sides of the particle get out of step and cancel. The larger the particle, the
sooner they cancel: **large objects scatter at small angles, small objects at larger ones**. The way the scattered
intensity falls with the angle tells their **size and shape**.
""")
    P.figure("sans_particles.png", "What you measure: the particles in the liquid scatter at small angles, and their "
             "size sets the shape of the curve I(Q).")
    P.code(r"""
q.choice("Batch 1 has particles of 5 nm, batch 2 of 20 nm. Which batch scatters its neutrons at the **smaller** angles?",
         ["Batch 2, the larger particles.", "Batch 1, the smaller particles.", "Both at the same angles.",
          "Neither: particles this small do not deflect neutrons."],
         answer=0, why={1: "The other way round: the waves from the two sides of a large particle get out of step sooner, "
                           "at a smaller angle.",
                        2: "The angle at which the waves start to cancel depends on the size.",
                        3: "Objects of 1 to 100 nm are exactly what SANS sees."},
         explanation="Large objects scatter at small angles: the waves from points far apart get out of step after a "
                     "small change of direction. This is why the curve of a batch tells the size of its particles.",
         hints=["Two points far apart in a particle: does it take a small or a large change of direction for their "
                "waves to get out of step?"], title="Q1. Size and angle")
""")
    P.md(r"""
**The instrument, from the source to the detector**: the **choppers** select a band of wavelengths; the
**collimation** (3, 5 or 8 m long) makes the beam parallel; the **sample** scatters a small fraction of the neutrons;
the **detector banks** around the beam (the rear bank behind, the middle and front banks closer to the sample and
off-axis) record where each neutron arrives and when, which gives its scattering angle and its wavelength.

## Three measurements

Every SANS experiment measures, **in the same configuration**:

- the **sample**: the particles in heavy water (D₂O), in a quartz cell;
- the **solvent** alone, in the same kind of cell: it scatters too (the liquid, the cell), and its scattering is
  subtracted from the sample's, leaving the particles;
- the **empty beam** (nothing in the beam): most neutrons cross the sample without being scattered or absorbed, and
  the monitor behind the sample counts them. Compared with the same count without anything in the beam, this gives
  the **transmission** of the sample and of the solvent, which the reduction needs (module 2).
""")
    P.code(r"""
q.choice("Why measure the **solvent** alone (D₂O in the same cell)?",
         ["The liquid and the cell scatter too: their scattering is subtracted from the sample's, leaving that of the "
          "particles.", "To check that the solvent is clean.",
          "To calibrate the wavelength: the D₂O run tells how fast the neutrons cross the cell of the sample.",
          "It is not needed: D₂O does not scatter, since heavy water is transparent to neutrons of these wavelengths."],
         answer=0, why={1: "That is a side benefit; the reason is the subtraction.",
                        2: "The wavelength comes from the time of flight, not from the solvent.",
                        3: "Every liquid scatters a little (incoherently, mostly the hydrogen and deuterium), and the cell too."},
         explanation="Sample = particles + solvent + cell; solvent run = solvent + cell. The difference is the "
                     "particles (after each run is corrected for its own transmission).",
         hints=["What does the sample contain besides the particles?"], title="Q2. The solvent")
""")
    P.md(r"""
Tomas chose the **3 m collimation** with the detector at **5 m** (the most neutrons, a $Q$ range that suits particles
of a few nm), no pulse skipping, and both shutters open (the main shutter far upstream, the fast shutter just before
the sample). The **power of the source** (2 or 5 MW, at the top of the app) is not yours to set, as at ESS: your
teacher or the app sets it. The neutrons made, and so the counts, are proportional to it (5 MW for 60 s gives the
neutrons of 2 MW for 150 s); the monitors count more too, so the reduced curve is the same, as for a longer count.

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
         hints=["Which measurement has many neutrons, which has few?"], title="Q3. Counting times")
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
    P.own(r"""
Your three files are in the cell below: the **count rate** of a file (neutrons detected per second, from the logbook of
the instrument) is `rate(path)`. Compute `ratio`, the count rate of your batch divided by that of the solvent: how
much do the particles add to what the D₂O alone scatters? Then run the test.
""", OWN_RATES_GIVEN, "M.check('ratio', ratio, rate(f['sample']) / rate(f['solvent']), 0.01, rel=True)",
          OWN_RATES_SOLUTION, name="rates")
    P.md(r"""
**Reading the detector image** (shown by the panel after each count): the direct beam is stopped by the **beam stop**
(the dark rectangle in the middle): it would blind the detector. Around it, the scattered neutrons: the closer to the
beam stop, the smaller the angle. With the detector at 5 m, the sides of the rear panel are hidden by the middle bank,
which sits closer to the sample.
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
         hints=["Most neutrons cross the sample without being deflected."], title="Q4. The beam stop")
q.choice("You measure the sample for 30 s, then for 300 s, in the same configuration. What happens?",
         ["The error bars are about 3 times smaller, and the radius more precise.",
          "The error bars are 10 times smaller.",
          "The error bars do not change, only the curve gets smoother.",
          "The radius changes: longer counts give larger particles."],
         answer=0, why={1: "10 times more neutrons, but the error on N counts is √N: errors 1/√10 ≈ 1/3.2 as large.",
                        2: "A smoother curve is precisely smaller error bars.",
                        3: "The particles are the same; only the precision improves."},
         explanation="Counting statistics: relative errors go as 1/√N, so 10 times longer gives errors √10 ≈ 3.2 times "
                     "smaller. You will need this in the last module, where beam time is counted. (On the real LoKI. In this twin "
                     "the error bars stop shrinking after a few seconds of counting: see the limits of the twin below.)",
         hints=["N counts have an uncertainty √N.", "√N/N = 1/√N: what happens when N is multiplied by 10?"],
         title="Q5. Counting time")
""")
    P.md(r"""
**How the twin produces your measurements (and its limits).** The beamline up to the sample is the official McStas
model of LoKI, simulated once per configuration. The sample scatters with the exact cross-section of identical silica
spheres. Each detected neutron is written, with its pixel of the real LoKI and its arrival time, in a NeXus file of
the real instrument's format, then reduced by the ESS software (module 2). Simplifications: the files hold a random
sample of the neutrons (LoKI detects about 6 million neutrons per second from this sample: a 300 s file keeps 1 in
450), the empty cell is not measured separately (the solvent run includes the cell), and the transmission monitor
always sees the beam. **Precision:** the simulation follows about 13 million neutron paths, so its own noise is about
0.7 % per Q bin (up to 1.3 % at the smallest Q). The real LoKI counts more neutrons than that in a few seconds (half a
minute at the smallest Q): beyond that, the error bars of the twin no longer shrink with the counting time, as they
would on the real instrument. A real experiment meets a similar floor: its precision ends up limited by the
calibration and the background subtraction rather than by counting.
""")
