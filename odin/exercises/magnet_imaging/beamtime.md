# Beamtime on ODIN: magnetic fields inside matter

**Your role**: lead scientist of the Neutron Solutions Team of ESS, and author of this proposal.

**One experiment, two clients.** Two requests need to see a magnetic field where no probe can go, and one method
answers both: polarized neutron imaging. Each client brings its own sample:

- **our own team (the workshop)**: the new coil of ODIN's polarized setup, the field inside its windings;
- **the Mars team**: a fragment of their meteorite NWA 7034, magnetized on purpose, the field inside the rock.

**At the start of your starter notebook, you choose the request you take**, and so the sample you mount.

## Your proposal (accepted)

**Proposal 1270**: *"Magnetic fields inside matter by polarized neutron imaging"*

One sample per client on the sample changer (`sample_holder`); you mount the one of the request you chose:

- `magnet_solenoid`: the coil of M. Sales *et al.*, Sci. Rep. **8**, 2214 (2018): 13.5 windings of aluminum wire,
  15.5 mm long, 11 mm in diameter, 0.6 A, its axis along x (tilted by about 9°);
- `nwa7034_fragment`: the fragment of the Martian meteorite NWA 7034 of C. H. Qvistgaard, E. B. Naver *et al.*,
  Geochem. Geophys. Geosyst. **27**, e2025GC012641 (2026), 2 × 10 × 13 mm³, magnetized with a whiteboard magnet.

The committee asks for:

1. for your sample, a map of ∫B dl along the beam and of the direction of the field, with uncertainties;
2. the coil: the field inside it, compared with the formula of a long solenoid and with a calculation of your
   choice; the fragment: where the field is, how strong (in mT), and what one view cannot tell;
3. the limits of your method: the noise floor, the largest ∫B dl it can measure, the resolution;
4. a short logbook: which measurements, why, with which settings.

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
