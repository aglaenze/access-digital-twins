# Beamtime on ODIN: lattice strain of a steel specimen under load

**Your role**: lead scientist of the Neutron Solutions Team of ESS, and author of this proposal. The structures
department of Fyr Energy Island designs the steel parts of its wind turbines: it needs to know how the crystal
lattice of its steel is strained under load, inside the part, and how well ODIN can measure it.

## Your proposal (accepted)

**Proposal 1240**: *"Lattice strain of a stainless steel specimen under load by Bragg-edge imaging"*

It has the usual sections of a beamtime proposal. The committee accepted it with the beam time below; **section 5 is
yours to complete** before you measure.

### 0. Facility and instrument
ESS, **ODIN** (imaging): the wavelength of each neutron by its time of flight, so the position of a Bragg edge in every
pixel, with a wavelength resolution set by the choppers.

### 1. Scientific background
Under load, the atomic planes of a steel part move apart or closer: the **lattice strain**, ε = Δd/d. It tells the
stress inside the part, where no gauge can go. Pulled along x, the steel stretches along x and narrows across it, by
Poisson's ratio.

### 2. Proposed experiment
Measure the shift of a Bragg edge of the specimen with and without load: the strain along the beam (across the
specimen) in its narrow middle and its wide ends, and from it Poisson's ratio. **Why neutrons**: they cross millimeters
of steel, and the edge position gives *d* at every point of the image.

### 3. Preliminary results
This specimen was measured at V20 (the ESS test beamline at HZB) in 2018 (Woracek *et al.*): across the specimen at
600 MPa, −7.6 ± 3.0 × 10⁻⁴, in 25 + 48 hours. ODIN must do better or faster.

### 4. Sample
- `steel_tensile`: a tensile specimen of austenitic stainless steel, 2.8 mm thick, 9.8 mm wide, narrowed to 6.4 mm in
  its middle by two circular arcs.
- Environment: a load frame on the sample stage of ODIN that pulls it along x (device `load`, in kN; 10.75 kN =
  600 MPa in the narrowest section, the load of the V20 measurement). Young's modulus E = 195 GPa.

### 5. Experimental plan and beam time (yours to complete)
Awarded: **15 minutes of beam**. Before you start, write down: the chopper mode and pinhole, the references a strain
needs, the loads, how long each measurement, and how this fits in 15 minutes.

### 6. Additional information
- Safety: the steel must stay elastic: never above 10.75 kN. As for every sample, activation is checked before it
  leaves ODIN.
- Discussions with the instrument scientist: Maja Holm (ODIN).

### 7. References
- R. Woracek *et al.*, Nucl. Instrum. Methods A **839**, 102 (2016); data: scipp/ess-notebooks-data.

## What the committee expects from you

1. the strain of the lattice along the beam in the middle and in the wide ends, with their
   uncertainties;
2. Poisson's ratio of the steel (Young's modulus E = 195 GPa), with its uncertainty, compared with V20
   (−7.6 ± 3.0 × 10⁻⁴ across the specimen at 600 MPa, in 25 + 48 hours);
3. the size of the systematic errors you found, and how you dealt with them;
4. a short logbook: which measurements you made, why, and with which settings.

**How your report is judged** (as a beamtime committee reads): the result answers the question, with its
uncertainty; every choice is justified (why neutrons, why these settings); the time used matches your plan; figures are
readable with their captions; others' data and values are cited. Be brief and clear.

## Your beamtime

- Instrument: **ODIN** (the digital twin). Budget: **15 minutes of beam** (counting time with the shutter open).
- Nobody tells you the settings: chopper mode, pinhole, counting times, which references a strain needs. Justify each
  choice in your logbook. The steel must stay elastic: never above 10.75 kN.
- Mistakes are allowed, as at a real instrument. Check your data as you go.

## How to

1. Click **Open NICOS** (in your starter notebook): the NICOS window of ODIN opens, ready.
2. Tab *Experiment*: **Find my proposal**, choose **1240**, then **Apply**; nothing is mounted yet: mount the specimen in its load frame first, `move(sample_holder, 'steel_tensile')`.
3. Record data with `nexusfile_open`, e.g. `move(load, 10.75)` then `with nexusfile_open('steel 10.75 kN'): count(t=60)`.
   Your files go to `data/odin/1240/raw`; each file holds the force of the frame.
4. Analyze them with the **starter notebook**. The tools are there; the decisions are yours.
