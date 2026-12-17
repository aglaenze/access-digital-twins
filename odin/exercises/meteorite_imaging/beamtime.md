# Beamtime on ODIN: water in a Martian meteorite

**Your role**: lead scientist of the Neutron Solutions Team of ESS, and author of this proposal, for the Mars team
(planetary scientists). The Martian meteorite NWA 7034 holds water from early Mars (about 6000 ppm), bound in its
minerals. The Mars team wants to know where it is and how much of it the richest regions hold, without cutting the
meteorite.

## Your proposal (accepted)

**Proposal 1250**: *"Water in a Martian meteorite by neutron tomography"*

It has the usual sections of a beamtime proposal. The committee accepted it with the beam time below; **section 5 is
yours to complete** before you measure.

### 0. Facility and instrument
ESS, **ODIN** (imaging): radiography and tomography with a choice of cameras (pixels down to 27.5 µm), and the
wavelength of each neutron from its time of flight.

### 1. Scientific background
Early Mars had rivers and lakes; part of that water was bound in the minerals of its crust, and a rock keeps it for
billions of years. NWA 7034 ("Black Beauty"), a 4.4-billion-year-old piece of that crust, is the Martian meteorite
richest in water. The open question: is the water spread through the whole rock, or held in some of its fragments
(clasts)? And which clasts are richest, to cut a tiny grain of them for chemical analysis?

### 2. Proposed experiment
A neutron tomography of the piece: the attenuation at every point inside, to find the clasts rich in hydrogen, their
positions and sizes; a wavelength-resolved image, to test that their extra attenuation is hydrogen (water) and not
another absorber; and the water content of the richest one. **Why neutrons**: hydrogen attenuates neutrons
strongly, while X-rays hardly see it and are stopped by the heavy atoms (iron, titanium) instead.

### 3. Preliminary results
This piece was imaged with neutrons at ICON (PSI) by Naver *et al.* (2026): they found regions rich in hydrogen. ODIN
should confirm them, with its own resolution and statistics.

### 4. Sample
- `meteorite_nwa7034`: a sawn piece of 12 × 8 × 2 mm³; its minerals are listed in Table S1 of Naver *et al.*;
  density of the rock about 3.0 g/cm³ (ρ_matrix), its H-rich regions about as dense; water 1.0 g/cm³ (ρ_water).
- Mounting: glued on an aluminum pin on the rotation stage of ODIN, its 2 mm thickness along the beam at 0°.
  No sample environment.

### 5. Experimental plan and beam time (yours to complete)
Awarded: **24 hours of beam**. Before you start, write down: the camera and pixel size, chopper mode and pinhole, the
references (dark, open beam), the exposure per image, the number of projections and the angular step, and how this
fits in 24 hours.

### 6. Additional information
- Safety: a unique and valuable sample, handled only by the instrument team; it is not cut. As for every sample, its
  activation is checked before it leaves ODIN.
- Discussions with the instrument scientist: Maja Holm (ODIN).

### 7. References
- E. B. Naver, K. W. Nikolajsen *et al.*, *Direct detection of hydrogen reveals a new macroscopic crustal water
  reservoir on early Mars*, Geophys. Res. Lett. (2026), doi:10.1029/2026GL121841 (arXiv:2601.08390).

## What the committee expects from you

1. the regions rich in hydrogen: where they are (in mm, in the frame of the sample stage), their sizes, how they are
   distributed;
2. the proof that their attenuation is due to hydrogen: their Σ against the minerals of NWA 7034 (Table S1 of the
   paper, measured at 1.8 Å: compare like with like, at the wavelengths of your own beam), and the shape of their
   Σ(λ), measured with the Timepix3;
3. the resolution of your tomography, measured on an edge of the piece: how much it blurs a grain of the size of
   the regions;
4. the water content (% by mass, from your Σ, ρ_water and ρ_matrix) of the richest region: the value measured, the
   value corrected for the blur of point 3, and its error bar from the noise of your slices (say how you measured
   that noise);
5. the share of the volume the H-rich regions fill, and the water they bring to the whole stone (ppm by mass),
   compared with Naver et al. (635 ppm in these regions, about 6000 ppm in the meteorite): explain the difference;
6. a short logbook: which measurements, why, with which settings, and how you compare with the paper (ICON, PSI).

**How your report is judged** (as a beamtime committee reads): the result answers the question, with its
uncertainty; every choice is justified (why neutrons, why these settings); the time used matches your plan; figures are
readable with their captions; others' data and values are cited. Be brief and clear.

## Your beamtime

- Instrument: **ODIN** (the digital twin). Budget: **24 hours of beam** (counting time with the shutter open).
- Two cameras: the standard one (`radiograph(t, title)`: 128 pixels of 110 µm) and the high-resolution one
  (`radiograph(t, title, 512)`: 512 pixels of 27.5 µm); `tomography(t, step, title, pixels)`; and the event camera
  Timepix3 for time of flight (`count(t=...)` in a `nexusfile_open` block).
- Nobody tells you the settings: chopper mode, pinhole, camera, exposures, angular step, references. Justify each.

## How to

1. Click **Open NICOS** (in your starter notebook). Tab *Experiment*: **Find my proposal**, **1250**, **Apply**. Nothing is mounted yet: your first command mounts a sample of the proposal, e.g. `move(sample_holder, 'meteorite_nwa7034')`.
2. Measure; your files go to `data/odin/1250/raw`.
3. Analyze them with the **starter notebook**. The tools are there; the decisions are yours.
