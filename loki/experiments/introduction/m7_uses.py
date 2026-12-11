"""Module 7 of the introduction to LoKI: a measurement, the uses of LoKI, and everything that sets the instrument."""


def make(P):
    P.md(r"""
## A measurement on LoKI, and what it is used for

A SANS result needs **three measurements** in the same setting: the **sample** (the objects in their liquid), the
**solvent** alone (its own scattering is subtracted), and the **empty beam** (how many neutrons arrive, to know which
fraction crosses the sample). The ESS software then gives $I(Q)$ in absolute units, and a model fitted to the curve
gives sizes and amounts. The catalogue of the app has, or will have, a request for each use:

| What you look at | What it tells | Typical question | In the catalogue |
|---|---|---|---|
| $I(Q)$ of particles in a liquid | their size, shape and amount | Is this batch of nanoparticles the right size? | **How big are these nanoparticles?** |
| The same with other mixtures of water and heavy water (**contrast variation**) | which part of a composite object is where | Where is the polymer shell around this particle? | *Small structures in a membrane* (planned) |
| A peak in $I(Q)$ | a distance that repeats | How far apart are the water channels of a fuel-cell membrane? | planned |
| The slope of $I(Q)$ at large $Q$ | the surface of the pores | How porous is this electrode? | planned |
| A sample that changes (temperature, time) | how a structure forms or ages | How does this gel form? | planned |
""")
    P.code(r"""
q.choice("Why does a SANS measurement of particles in a liquid also need a measurement of the liquid alone?",
         ["The liquid and the cell scatter neutrons too: this is subtracted to keep the scattering of the particles.",
          "To clean the instrument between two samples, so that no trace of the last sample stays in the beam.",
          "To measure the wavelength of the neutrons.",
          "It is not needed if the count is long enough: the scattering of the liquid averages out to zero."],
         answer=0, why={1: "Nothing is cleaned: it is a measurement, analyzed with the others.",
                        2: "The wavelength comes from the arrival time of each neutron (module 5).",
                        3: "Counting longer reduces the noise, not the scattering of the liquid: the curve would stay "
                           "wrong by the same amount."},
         explanation="I(Q) of the particles = sample − solvent, each divided by the number of neutrons sent. The empty "
                     "beam gives the fraction of neutrons that crosses each of them.",
         hints=["What else than the particles is in the beam?"], title="Q1. Why the solvent?")
""")
    P.md(r"""
**Which setting for which size?** In a measured curve the rear bank starts at $Q$ = 0.0057 Å⁻¹ with the rear bank at
5 m, and at 0.0032 Å⁻¹ with the rear bank at 10 m and the 8 m collimation (measurements of the twin). An object of
size $d$ needs points around $Q = 2\pi/d$, and a little below.
""")
    P.code(r"""
q.choice("You want to measure the large pores (150 nm) of an electrode. Which setting do you choose?",
         ["Rear bank at 10 m with the 8 m collimation: the smallest Q, and you count longer.",
          "Rear bank at 5 m with the 3 m collimation: the most neutrons.",
          "Only the front banks: they are the closest to the sample, so they collect the most scattered neutrons.",
          "Any: all settings cover all sizes."],
         answer=0, why={1: "The most neutrons, but its smallest Q (0.0057 Å⁻¹) is too large for 150 nm objects.",
                        2: "The front banks cover large angles: small objects.",
                        3: "Each setting has a smallest Q, set by the distance of the rear bank."},
         explanation="150 nm = 1500 Å scatters around Q = 2π/1500 = 0.0042 Å⁻¹. With the rear bank at 5 m the curve starts "
                     "at 0.0057 Å⁻¹; at 10 m it starts at 0.0032 Å⁻¹. The beam has 12 times fewer neutrons: a longer "
                     "count.", hints=["Large objects: which Q? (module 2)", "What did moving the detector do? (module 2)"],
         title="Q2. Which setting?")
""")
    P.md(r"""
## Summary: everything that sets the instrument

What sets a measurement on the twin's LoKI, and who decides: **you** (a setting of NICOS or of the panel), **follows**
(it follows from another setting), or **fixed** (the instrument as built).

| Part | Setting | Values in the twin | Who | What it changes |
|---|---|---|---|---|
| Source | pulses | 14 per second, 2.86 ms long | fixed | the time-of-flight clock |
| | distance source → sample | 23.5 m | fixed | arrival time of each wavelength |
| Choppers | wavelength band | 3 to 11.5 Å; 3 to 10 Å with the 8 m collimation | follows (collimation) | the range of Q in one measurement |
| | pulse skipping | off; on (3 m collimation only): choppers at 7 Hz, band 3 to 21.4 Å | you | wider band, half of the pulses |
| | speeds and delays of the discs | read in NICOS | follows (band, pulse skipping) | which neutrons pass |
| Beam | heavy shutter, fast shutter | open, closed | you | closed: no beam |
| | collimation length | 3, 5, 8 m | you | parallel beam against flux (module 4) |
| | apertures | 3 cm (3 m) or 2 cm (5 and 8 m) at the start of the collimation; 1 cm before the sample | follows (collimation) | divergence; beam on the sample 1 cm × 1 cm |
| Sample | sample in the beam | the samples of your proposal; empty beam; empty cell | you | — |
| | cell | fused quartz, windows 1.25 mm; 1 mm of liquid (your own samples: the thickness you set in the sample builder) | fixed (thickness: sample builder) | signal and transmission |
| Detection | rear bank distance | 5 or 10 m (10 m: with the 8 m collimation) | you | the smallest Q, the step in Q (module 2) |
| | middle and front banks | 4 banks at about 3 m, 4 at 1.3 to 1.75 m | fixed | the large Q (module 3) |
| | pixel | about 4 mm × 4 mm (straw tubes) | fixed | the step in angle |
| | beam stop | 7 cm × 7 cm, in front of the rear bank | fixed | the smallest angle |
| | monitors m1, m3 | 8.4 m before, 0.2 m after the sample | fixed | normalization, transmission |
| | counting time | up to 24 h | you | statistics |
""")
