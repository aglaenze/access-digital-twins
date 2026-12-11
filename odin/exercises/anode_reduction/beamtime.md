# Beamtime on ODIN: the reduction of SOC anode supports under load

**Your role**: lead scientist of the Neutron Solutions Team of ESS, and author of this proposal. The hydrogen plant of
Fyr Energy Island runs stacks of solid-oxide cells. Before a stack runs, hydrogen turns the NiO of the anode supports
into Ni, inside the stack, under load. Fyr wants to know whether the load makes the reduction uneven.

## Your proposal (accepted)

**Proposal 1280**: *"Reduction of NiO-YSZ anode supports under load by Bragg-edge imaging"*

It has the usual sections of a beamtime proposal. The committee accepted it with the beam time below; **section 5 is
yours to complete** before you measure.

### 0. Facility and instrument
ESS, **ODIN** (imaging) with the Timepix3 camera: the wavelength of each neutron by its time of flight, so the Bragg
edges of each phase in every pixel.

### 1. Scientific background
The anode support of a solid-oxide cell is made as NiO and yttria-stabilized zirconia (YSZ). Before the stack runs,
hydrogen reduces the NiO to metallic nickel, inside the stack, where the cells are clamped and loaded. Does the load
speed up or slow down the reduction, so that some parts of a cell are reduced and others not?

### 2. Proposed experiment
Map the **reduction degree** (the fraction of NiO turned into Ni) in a bar reduced under load, and in a bar reduced
without load, by the Bragg edges of NiO and Ni, calibrated on bars of known reduction degree. **Why neutrons**: they
cross the 0.9 mm bars and tell the two crystal phases apart through their Bragg edges, at every point of the bar.

### 3. Preliminary results
Makowska *et al.* (2015, 2016) reduced such bars under load and studied them by Bragg-edge imaging with neutrons; the
calibration bars were weighed after reduction.

### 4. Samples
Three holders on the sample changer (`sample_holder`), each with two bars of anode support (NiO-YSZ, 20 × 6 × 0.9 mm³,
0.9 mm along the beam):
- `anode_standards_a`: bars reduced to 0 % (top) and 52 % (bottom), weighed;
- `anode_standards_b`: 11 % (top) and 92 % (bottom);
- `anode_loaded_700C`: two bars reduced together 5 min at 700 °C: the top one clamped at x < −7 mm and loaded at
  x = +3 mm (bent), the bottom one without load.

The reduction was done before the beamtime: no furnace and no hydrogen at the instrument.

### 5. Experimental plan and beam time (yours to complete)
Awarded: **3 hours of beam**. Before you start, write down: the chopper mode and pinhole, the references, which holders
you measure and how long each, and how this fits in 3 hours.

### 6. Additional information
- Safety: solid ceramic and metal bars, no gas and no heating at the instrument. As for every sample, activation is
  checked before it leaves ODIN.
- Discussions with the instrument scientist: Maja Holm (ODIN).

### 7. References
- M. G. Makowska *et al.*, ECS Trans. **68**, 1103 (2015).
- M. G. Makowska *et al.*, J. Appl. Cryst. **49**, 1674 (2016).

## What the committee expects from you

1. the reduction degree of the loaded bar in its bent part and beyond the load point, and of the reference bar, with
   uncertainties;
2. a map of the reduction degree, and what it says about tension and compression;
3. how you calibrated (which edges, which method) and how you know it works;
4. a short logbook: which measurements, why, with which settings.

**How your report is judged** (as a beamtime committee reads): the result answers the question, with its
uncertainty; every choice is justified (why neutrons, why these settings); the time used matches your plan; figures are
readable with their captions; others' data and values are cited. Be brief and clear.

## Your beamtime

- Instrument: **ODIN** (the digital twin). Budget: **3 hours of beam** (counting time with the shutter open).
- The Timepix3 camera (time of flight): `count(t=...)` in a `nexusfile_open` block; at most about 90 s per file in
  WFM with the 30 mm pinhole (repeat the counts, the analysis adds them up).
- Nobody tells you the settings: chopper mode, pinhole, exposures, references. Justify each.

## How to

1. Click **Open NICOS** (in your starter notebook). Tab *Experiment*: **Find my proposal**, **1280**, **Apply**. Nothing is mounted yet: your first command mounts a sample of the proposal, e.g. `move(sample_holder, 'anode_standards_a')`.
2. Measure; your files go to `data/odin/1280/raw`.
3. Analyze them with the **starter notebook**. The tools are there; the decisions are yours.
