"""Module 1 of the nanoparticles: what SANS measures, the three measurements (empty beam, solvent, sample) with Tomas's
settings. Texts from loki/gen_student_page.py (introduction, part 1) and the MSc notebook (before you measure)."""
from page_texts import measurement_table


def make(P):
    P.md(r"""
## What LoKI measures

LoKI measures **small-angle neutron scattering** (SANS): neutrons deflected by a few degrees at most by objects of 1 to
100 nm dispersed in the sample. Why do small objects deflect neutrons at small angles? A neutron is also a wave; the
waves scattered by the different points of one particle add up. At small angles they are all in step and add up fully;
farther out, the waves from the two sides of the particle get out of step and cancel. The larger the particle, the
sooner they cancel: **large objects scatter at small angles, small objects at larger ones**. The way the scattered
intensity falls with the angle tells their **size and shape**.

An electron microscope would show a few hundred particles, dried on a grid; Fyr needs the **average over the billions
of particles of the batch**, as they are in the liquid. A SANS measurement sees all the particles in the beam at once.

**The instrument, from the source to the detector**: the **choppers** select a band of wavelengths; the
**collimation** (3, 5 or 8 m long) makes the beam parallel; the **sample** scatters a small fraction of the neutrons;
three **detector banks** (front, middle, rear) record where each neutron arrives and when, which gives its scattering
angle and its wavelength.
""")
    P.figure("sans_particles.png", "What you measure: the particles in the liquid scatter at small angles, and their "
             "size sets the shape of the curve I(Q).")
    P.md(r"""
## Three measurements

Every SANS experiment measures, **in the same configuration**:

- the **sample**: the particles in heavy water (D₂O), in a quartz cell;
- the **solvent** alone, in the same kind of cell: it scatters too (the liquid, the cell), and its scattering is
  subtracted from the sample's, leaving the particles;
- the **empty beam** (nothing in the beam): most neutrons cross the sample without being scattered or absorbed, and
  the monitor behind the sample counts them. Compared with the same count without anything in the beam, this gives
  the **transmission** of the sample and of the solvent, which the reduction needs (module 2). The empty beam needs
  only the monitors: it can be short.

Tomas chose the **3 m collimation** with the detector at **5 m** (the most neutrons, a $Q$ range that suits particles
of a few nm), no pulse skipping, and both shutters open (the main shutter far upstream, the fast shutter just before
the sample):

""" + measurement_table([
        ("1", "empty beam", "60"), ("2", "D2O (the solvent)", "300"), ("3", "your batch", "300")],
        ("Measurement", "Sample", "Time (s)")) + r"""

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

Your files appear below (click *Refresh my files*).
""")
    P.md(r"""
**Reading the detector image** (shown by the panel after each count): the direct beam is stopped by the **beam stop**
(the dark rectangle in the middle): it would blind the detector. Around it, the scattered neutrons: the closer to the
beam stop, the smaller the angle. With the detector at 5 m, the sides of the rear panel are hidden by the middle bank,
which sits closer to the sample.
""")
    P.code(r"""
q.choice("Why measure the **solvent** alone (D₂O in the same cell)?",
         ["The liquid and the cell scatter too: their scattering is subtracted from the sample's, leaving that of the "
          "particles.", "To check that the solvent is clean.", "To calibrate the wavelength.",
          "It is not needed: D₂O does not scatter."],
         answer=0, why={1: "That is a side benefit; the reason is the subtraction.",
                        2: "The wavelength comes from the time of flight, not from the solvent.",
                        3: "Every liquid scatters a little (incoherently, mostly the hydrogen and deuterium), and the cell too."},
         explanation="Sample = particles + solvent + cell; solvent run = solvent + cell. The difference is the "
                     "particles (after each run is corrected for its own transmission).",
         hints=["What does the sample contain besides the particles?"], title="Q1. The solvent")
q.choice("Why is there a **beam stop** in the middle of the detector?",
         ["The direct beam, much more intense than the scattered neutrons, would blind (and wear out) the detector "
          "there.", "To stop the neutrons scattered at large angles.",
          "To hold the sample.", "To measure the transmission."],
         answer=0, why={1: "Those arrive far from the center, on the front banks.",
                        2: "The sample is 5 m upstream.",
                        3: "The transmission is measured by the monitor, not the beam stop."},
         explanation="Most neutrons go straight through: the scattered ones are a small fraction. The beam stop hides "
                     "the direct beam so that the detector counts the scattered neutrons around it.",
         hints=["Most neutrons cross the sample without being deflected."], title="Q2. The beam stop")
q.choice("You measure the sample for 30 s, then for 300 s, in the same configuration. What happens?",
         ["The error bars are about 3 times smaller, and the radius more precise.",
          "The error bars are 10 times smaller.",
          "The error bars do not change, only the curve gets smoother.",
          "The radius changes: longer counts give larger particles."],
         answer=0, why={1: "10 times more neutrons, but the error on N counts is √N: errors 1/√10 ≈ 1/3.2 as large.",
                        2: "A smoother curve is precisely smaller error bars.",
                        3: "The particles are the same; only the precision improves."},
         explanation="Counting statistics: relative errors go as 1/√N, so 10 times longer gives errors √10 ≈ 3.2 times "
                     "smaller.", hints=["N counts have an uncertainty √N."], title="Q3. Counting time")
""")
