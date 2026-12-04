# Beamtime on LoKI: how big are these nanoparticles?

**Your role**: lead scientist of the Neutron Solutions Team of ESS, and author of this proposal. Fyr Energy Island
toughens the epoxy of its turbine blades with silica nanoparticles; each batch must have the right size.

## Your proposal (accepted)

**Proposal 3001**: *"Size of silica nanoparticles for toughened turbine-blade epoxy"*

It has the usual sections of a beamtime proposal. The committee accepted it with the beam time below; **section 5 is
yours to complete** before you measure.

### 0. Facility and instrument
ESS, **LoKI** (small-angle neutron scattering, SANS): a wide range of scattering vectors Q at once, from its detector
banks and the wavelength of each neutron by time of flight.

### 1. Scientific background
Silica nanoparticles make the epoxy of the blades tougher, if they have the right size: the batch should have a radius
between 4.5 and 5.5 nm. Objects of a few nanometers scatter neutrons at small angles; the shape of the scattered
intensity I(Q) gives their size.

### 2. Proposed experiment
Measure I(Q) of the particles dispersed in heavy water, subtract the solvent, and fit it: the radius of gyration
(Guinier analysis) and the radius of the spheres (sphere model). **Why neutrons**: SANS sees particles of 1–100 nm in a
liquid, and heavy water (D₂O) gives a strong contrast with silica.

### 3. Preliminary results
None on this batch: this is its first measurement. The Guinier law and the sphere model are standard (Guinier and
Fournet).

### 4. Samples
- `silica_spheres`: silica nanoparticles in D₂O, 1 % by volume, in a cell;
- `d2o`: the solvent in the same cell; `empty_beam`: nothing in the beam.
- Mounting: on the sample changer (`sample_holder`), at room temperature. No other sample environment.

### 5. Experimental plan and beam time (yours to complete)
Awarded: **1 hour of beam**. Before you start, write down: the collimation and detector distance (which Q range do
particles of a few nanometers need?), the reference measurements the reduction needs, how long each one, and how this
fits in 1 hour.

### 6. Additional information
- Safety: heavy water and silica in a closed cell; no special hazard.
- Discussions with the instrument scientist (LoKI).

### 7. References
- A. Guinier, G. Fournet, *Small-Angle Scattering of X-rays*, Wiley (1955).

## What the committee expects from you

1. the reduced curve I(Q) in absolute units (cm⁻¹), with the solvent subtracted;
2. the radius of gyration Rg (Guinier analysis) and the radius of the spheres (sphere model), with uncertainties;
3. a short logbook: which measurements you made, why, and with which settings.

**How your report is judged** (as a beamtime committee reads): the result answers the question, with its
uncertainty; every choice is justified (why neutrons, why these settings); the time used matches your plan; figures are
readable with their captions; others' data and values are cited. Be brief and clear.

## Your beamtime

- Instrument: **LoKI** (the digital twin). Budget: **1 hour of beam** (counting time with both shutters open).
- Samples available in the sample changer: `silica_spheres`, `d2o` (the solvent in the same cell), `empty_beam`
  (nothing in the beam).
- Nobody tells you the settings. Choose them and justify each choice: collimation, detector distance (which Q range
  do you need for particles of a few nanometers?), counting times, which reference measurements the reduction needs.
- Mistakes are allowed, as at a real instrument. Some combinations are refused by the instrument: find out why.

**Samples**: `sample_info()` describes the sample mounted. To go further (another particle size, a contrast with
H₂O/D₂O), design your own sample with the **sample builder** (the *Sample builder* of the app): it is saved with
your proposal and appears on the sample changer.

## How to

1. Open the modules of this request and click **Open NICOS** in a measuring step: the NICOS window of LoKI opens, ready.
2. Tab *Experiment*: **Find my proposal**, choose proposal **3001**, then **Apply**. As at ESS, its number, title, users and
   samples are filled in; nothing is in the beam yet: mount each sample in turn, `move(sample_holder, 'silica_spheres')`.
3. Record data with `nexusfile_open`, e.g. `with nexusfile_open('silica 3m'): count(t=600)`.
   Your files go to `data/loki/3001/raw`.
4. Analyze them in the modules (reduction, Guinier, sphere model, verdict): they read the files of your proposal.
