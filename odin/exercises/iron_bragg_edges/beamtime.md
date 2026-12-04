# Beamtime on ODIN: the atomic spacing of iron

**Your role**: lead scientist of the Neutron Solutions Team of ESS, and author of this proposal. Fyr Energy Island
receives steel plates for the foundations of its wind turbines, sold as ferritic steel; before its components are
measured, you must show that ODIN measures the plane spacing of steel reliably.

## Your proposal (accepted)

**Proposal 1234**: *"Lattice spacing of a ferritic steel component by Bragg-edge imaging"*

It has the usual sections of a beamtime proposal. The committee accepted it with the beam time below; **section 5 is
yours to complete** before you measure.

### 0. Facility and instrument
ESS, **ODIN** (imaging). ODIN measures the wavelength of each neutron by its time of flight from the pulsed source, so
one exposure gives the transmission of every pixel at every wavelength, and its choppers set the wavelength
resolution. This is what Bragg-edge imaging needs.

### 1. Scientific background
Steel parts are made of iron crystals. The distance *d* between their atomic planes changes slightly when the part is
strained, or when the steel changes phase. In transmission, neutrons longer than 2*d* can no longer be diffracted by
these planes: the transmission jumps up at λ = 2*d*, a **Bragg edge**. Its position gives *d*.

### 2. Proposed experiment
Before measuring Fyr's components, show that ODIN measures *d* reliably on a reference: the (110) edge of a **5 mm
iron plate**, *d*₁₁₀, and the lattice parameter *a*, compared with the reference value 2.8665 Å. Neutrons cross
millimeters of steel; X-rays of a laboratory source do not.

### 3. Preliminary results
None on this plate. The method is established at pulsed sources (Santisteban *et al.* 2001; at V20, the ESS test
beamline, Woracek *et al.* 2016).

### 4. Sample
- `iron_plate`: a plate of iron 5 mm thick (ferritic, body-centered cubic), at room temperature.
- Mounting: on the sample changer (`sample_holder`), in front of the camera. No sample environment.

### 5. Experimental plan and beam time (yours to complete)
Awarded: **15 minutes of beam**. Before you start, write down: the chopper mode and pinhole, where the sample must be,
the measurements a transmission needs (and how long each one), and how you share the 15 minutes.

### 6. Additional information
- Safety: a passive solid plate; as for every sample, the instrument team checks its activation before it leaves
  ODIN.
- Discussions with the instrument scientist: Maja Holm (ODIN).

### 7. References
- J. R. Santisteban *et al.*, J. Appl. Cryst. **34**, 289 (2001).
- R. Woracek *et al.*, Nucl. Instrum. Methods A **839**, 102 (2016).

## What the committee expects from you

1. the wavelength of the (110) Bragg edge, and *d*₁₁₀, with their uncertainties;
2. the lattice parameter *a* of iron, compared with the reference value 2.8665 Å;
3. a short logbook: which measurements you made, why, and with which settings.

**How your report is judged** (as a beamtime committee reads): the result answers the question, with its
uncertainty; every choice is justified (why neutrons, why these settings); the time used matches your plan; figures are
readable with their captions; others' data and values are cited. Be brief and clear.

## Your beamtime

- Instrument: **ODIN** (the digital twin). Budget: **15 minutes of beam** (counting time with the shutter open).
  Decide how to share it between your measurements before you start.
- Nobody tells you the settings. Choose them, and justify each choice in your logbook: chopper mode, pinhole,
  where the sample must be, counting times, which reference measurements a transmission needs.
- Mistakes are allowed, as at a real instrument. Check your data as you go.

## How to

1. Click **Open NICOS** (at the top of your starter notebook): the NICOS window of ODIN opens, ready.
2. Tab *Experiment*: **Find my proposal**, choose proposal **1234**, then **Apply**. As at ESS, its number, title, users and
   sample are filled in; nothing is mounted yet: mount the sample first, `move(sample_holder, 'iron_plate')`. Without a proposal NICOS
   does not record data, as at ESS.
3. Record data with `nexusfile_open`, e.g. `with nexusfile_open('my title'): count(t=60)`.
   Your files go to `data/odin/1234/raw`.
4. Analyze them with the **starter notebook** (button *Starter notebook* of the catalogue). The tools are there; the
   decisions are yours.

**Samples**: the sample changer (`sample_holder`) holds the iron plate and other samples of the library (`sample_info()`
describes the one mounted). For your own questions you can also design a sample with the **sample builder**
(button *Sample builder* at the top of your starter notebook): it is saved with your proposal and appears on the sample changer.

The NICOS commands of the twin are listed in `nicos/README.md`; the physics of Bragg edges is explained in the guided
notebook `odin/ODIN_analysis.ipynb`, if you need it.
