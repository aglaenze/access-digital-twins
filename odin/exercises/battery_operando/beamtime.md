# Beamtime on ODIN: lithium in a thick battery electrode

**Your role**: lead scientist of the Neutron Solutions Team of ESS, and author of this proposal. Fyr Energy Island
stores the power of its wind farm in batteries and tests ultra-thick electrodes: do they fill up across their whole
thickness, and how much lithium is lost in the first cycle?

## Your proposal (accepted)

**Proposal 1260**: *"Operando imaging of lithium in an ultra-thick graphite electrode"*

It has the usual sections of a beamtime proposal. The committee accepted it with the beam time below; **section 5 is
yours to complete** before you measure.

### 0. Facility and instrument
ESS, **ODIN** (imaging): radiographs of a working cell, repeated during its cycle, with an integrating camera or the
Timepix3 camera (wavelength by time of flight).

### 1. Scientific background
A thicker electrode stores more energy per cell, but lithium must travel across its whole thickness: if it only fills
the side near the separator, the extra thickness is wasted. And part of the lithium is lost in the first cycle, when
the electrode is formed.

### 2. Proposed experiment
Image the cell edge-on while it charges (**operando**) and follow the lithium content across the depth of the
electrode. **Why neutrons**: lithium (its isotope ⁶Li above all) absorbs neutrons strongly, and neutrons cross the
aluminum casing; X-rays hardly see lithium.

### 3. Preliminary results
This cell was imaged operando with neutrons by Strobl, Baur, Theil Kuhn *et al.* (2025); the same cell is described by
Lăcătuşu *et al.*

### 4. Sample
- `battery_graphite`: a lithium half-cell: a 0.4 mm graphite electrode, a glass-fiber separator (0.26 mm) and lithium
  metal (0.75 mm), disks of 16 mm in an aluminum casing, seen edge-on.
- Environment: its cycler, charging at C/35; the device `cycle_time` (h) is the time since the start of the cycle.

### 5. Experimental plan and beam time (yours to complete)
Awarded: **2 hours of beam**. Before you start, write down: the camera and pixel size, chopper mode and pinhole, the
references, at which times of the cycle you image and for how long, and how this fits in 2 hours.

### 6. Additional information
- Safety: a sealed cell with lithium metal; it stays closed and connected to its cycler. As for every sample,
  activation is checked before it leaves ODIN.
- Discussions with the instrument scientist: Maja Holm (ODIN).

### 7. References
- M. Strobl, M. E. Baur, L. Theil Kuhn *et al.*, Adv. Energy Mater. (2025), 2405238.
- M.-E. Lăcătuşu *et al.*, arXiv:2104.03564.

## What the committee expects from you

1. the lithium content x (LixC6) across the depth of the electrode during the cycle, with its uncertainty;
2. where the lithium enters first, whether the electrode fills up across its thickness, and what is left after the
   cycle (in mAh/g);
3. how you converted the images into lithium, and the biases of the conversion;
4. a short logbook: which measurements, why, with which settings.

**How your report is judged** (as a beamtime committee reads): the result answers the question, with its
uncertainty; every choice is justified (why neutrons, why these settings); the time used matches your plan; figures are
readable with their captions; others' data and values are cited. Be brief and clear.

## Your beamtime

- Instrument: **ODIN** (the digital twin). Budget: **2 hours of beam** (counting time with the shutter open).
- The cameras: `radiograph(t, title, pixels)` (the integrating camera, natural mode: pixels 128 or 512) and the Timepix3 for time of flight
  (`count(t=...)` in a `nexusfile_open` block).
- Nobody tells you the settings: chopper mode, pinhole, camera, exposures, the times of the cycle. Justify each.

## How to

1. Click **Open NICOS** (in your starter notebook). Tab *Experiment*: **Find my proposal**, **1260**, **Apply**. Nothing is mounted yet: your first command mounts a sample of the proposal, e.g. `move(sample_holder, 'battery_graphite')`.
2. Measure; your files go to `data/odin/1260/raw`.
3. Analyze them with the **starter notebook**. The tools are there; the decisions are yours.
