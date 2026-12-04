# Beamtime on ODIN: magnetic fields inside matter

**Your role**: lead scientist of the Neutron Solutions Team of ESS, and author of this proposal.

**One experiment, two clients.** Two requests need to see a magnetic field where no probe can go, and one method
answers both: polarized neutron imaging. Each client brings its own sample:

- **our own team (the workshop)**: the new coil of ODIN's polarized setup, the field inside its windings;
- **the Mars team**: a fragment of their meteorite NWA 7034, magnetized on purpose, the field inside the rock.

**At the start of your starter notebook, you choose the request you take**, and so the sample you mount.

## Your proposal (accepted)

**Proposal 1270**: *"Magnetic fields inside matter by polarized neutron imaging"*

It has the usual sections of a beamtime proposal. The committee accepted it with the beam time below; **section 5 is
yours to complete** before you measure.

### 0. Facility and instrument
ESS, **ODIN** (imaging), with its polarized setup: a polarizer, spin flippers before and after the sample, and the
Timepix3 camera, which sorts the neutrons by wavelength.

### 1. Scientific background
A magnetic field inside an object is hard to measure: a probe (a Hall sensor) must be put there, and in a closed coil
or a rock it cannot go. **The coil**: before it goes on ODIN, the workshop's coil must be shown to make the field it
was designed for. **The meteorite**: the magnetization a rock carries tells where its field sits; the Mars team wants
to know whether neutrons can show it inside the fragment.

### 2. Proposed experiment
Measure the polarization matrix of the neutrons behind the sample and deduce, pixel by pixel, the direction and the
strength of the field. **Why neutrons**: a neutron has a spin that turns in a magnetic field (Larmor precession), by an
angle proportional to the field integrated along its path, ∫B dl; neutrons cross the windings and the rock.

### 3. Preliminary results
Both samples were measured with polarized neutrons at RADEN (J-PARC): the coil by Sales *et al.* (2018), who mapped its
field in three dimensions; the fragment by Qvistgaard, Naver *et al.* (2026).

### 4. Samples (one per client)
- `magnet_solenoid`: 13.5 windings of aluminum wire, 15.5 mm long, 11 mm in diameter, its axis along x (tilted by
  about 9°); environment: a current supply, 0.6 A.
- `nwa7034_fragment`: a fragment of the Martian meteorite NWA 7034, 2 × 10 × 13 mm³, magnetized with a whiteboard
  magnet; no environment.
- Mounting: on the sample changer (`sample_holder`); you mount the one of the request you chose.

### 5. Experimental plan and beam time (yours to complete)
Awarded: **6 hours of beam**. Before you start, write down: the chopper mode and pinhole, the references, the
measurements of the polarization matrix (which spin settings, how long each), and how this fits in 6 hours.

### 6. Additional information
- Safety: a low current in the coil (0.6 A); the fragment is a unique sample, handled by the instrument team. As for
  every sample, activation is checked before it leaves ODIN.
- Discussions with the instrument scientist: Maja Holm (ODIN).

### 7. References
- M. Sales *et al.*, Sci. Rep. **8**, 2214 (2018).
- C. H. Qvistgaard, E. B. Naver *et al.*, Geochem. Geophys. Geosyst. **27**, e2025GC012641 (2026); data DTU Data,
  doi:10.11583/DTU.30775208.

## What the committee expects from you

1. for your sample, a map of ∫B dl along the beam and of the direction of the field, with uncertainties;
2. the coil: the field inside it, compared with the formula of a long solenoid and with a calculation of your
   choice; the fragment: where the field is, how strong (in mT), and what one view cannot tell;
3. the limits of your method: the noise floor, the largest ∫B dl it can measure, the resolution;
4. a short logbook: which measurements, why, with which settings.

**How your report is judged** (as a beamtime committee reads): the result answers the question, with its
uncertainty; every choice is justified (why neutrons, why these settings); the time used matches your plan; figures are
readable with their captions; others' data and values are cited. Be brief and clear.

## Your beamtime

- Instrument: **ODIN** (the digital twin). Budget: **6 hours of beam** (counting time with the shutter open).
- Polarized imaging: devices `polarizer`, `spin_in`, `spin_out`; commands `polarimetry(t, title)` and
  `polarization_matrix(t, title)` (18 images). The Timepix3 camera sorts the neutrons by wavelength.
- Nobody tells you the settings: chopper mode, pinhole, exposures, angles, references. Justify each.

## How to

1. In your starter notebook, **choose your request** (and so your sample).
2. Click **Open NICOS**. Tab *Experiment*: **Find my proposal**, **1270**, **Apply**. Nothing is mounted yet: your
   first command mounts the sample of your request, given in the notebook, e.g. `move(sample_holder, 'magnet_solenoid')`.
3. Measure; your files go to `data/odin/1270/raw`.
4. Analyze them with the **starter notebook**. The tools are there; the decisions are yours.
