# ODIN digital twin: complete guide

*Created 2026-11-03.* Part of the ACCESS digital twins (`../README.md`). NICOS: `../nicos/README.md`.
**The McStas model of ODIN is the official one of ESS**: https://git.esss.dk/dmsc-instrumentmodels/odin (packages
`ODIN_instr` and `odin_support`; commit `ea4fc94e` in the container), not written here.
This folder contains a virtual ODIN that is operated like the real instrument, writes NeXus files in the ESS format,
and whose data go through the official ESS reduction code (`essimaging`). It is a teaching tool: everything is
explained, and every approximation is stated and checked.

![Twin chain](figures/twin_chain.png)

*(`fig_chain.py`)*

## Contents
1. [What is in this folder](#1-what-is-in-this-folder)
2. [Requirements and installation](#2-requirements-and-installation)
3. [Getting started, step by step](#3-getting-started-step-by-step)
4. [How it works](#4-how-it-works)
5. [Devices](#5-devices)
6. [Chopper modes](#6-chopper-modes)
7. [Choices, limits and open questions](#7-choices-limits-and-open-questions)
8. [Troubleshooting](#8-troubleshooting)
9. [Validation](#9-validation)
10. [NICOS](#10-nicos)
11. [Games and visualizations](#11-games-and-visualizations)

## 1. What is in this folder

| File | Role |
|---|---|
| `odin_virtual.py` | the virtual instrument: devices (`move`), counting (`count`), `scan`, numbered files, log |
| `odin_hybrid.py` | downstream part in "hybrid" mode (default): open beam + attenuation by the sample |
| `components/Graphite_Diffuser_focus.comp` | McStas graphite diffuser with importance sampling ("mcstas" mode and construction of the hybrid model) |
| `odin_nexus.py` | measured counts (detector, source) and writing of the NeXus file in ESS format; chopper settings |
| `odin_reduction.py` | reduction: `essimaging` + dark run, proton charge, open beam → transmission (image and spectrum) |
| `odin_tomo.py` | tomography: sinogram from a rotation scan, filtered back-projection |
| `odin_paths.py` | paths (ODIN notebook series, results, build folder); imported first by every module |
| `../twin_server.py` | the instrument in its own process, driven over the (local) network (`--instrument odin`) |
| `../twin_console.py` | control station with NICOS commands |
| `../nicos/` | NICOS setup package (`nicos_twin.odin`, built on `nicos_ess.odin`) and launcher (`start_nicos.py`) |
| `example_session.py` | example session script for the console |
| `gen_student_page.py` → `ODIN_virtual.ipynb` | student page (Voilà): operate, live replay, chopper diagram, logbook review, reduce, questions |
| `gen_mission_page.py` → `ODIN_mission.ipynb` | game page (Voilà): mission "unknown metals" with beamtime budget and score, mission "something is wrong" |
| `gen_analysis_notebook.py` → `ODIN_analysis.ipynb` | analysis notebook (JupyterLab, code visible): logbook, inside a NeXus file, raw counts, reduction, fit of the Bragg edges of iron → plane spacings; on any session or proposal folder |
| `odin_games.py` | missions (`MetalMission`, `Troubleshooting`) and automatic logbook review (`review_log`, badges) |
| `odin_viz.py` | live detector replay, chopper time–distance diagram, progressive tomography, players for the pages |
| `show_3d.py` | 3D view of the neutrons flying through ODIN (McStas `mcdisplay`, WebGL, in the browser) |
| `fig_*.py` → `figures/` | figures of this README |
| `odin_mcstas.py` | McStas engine: upstream and downstream parts of the official ODIN model, `Runner` (compile, MPI, cache), MCPL reading, chopper table (English copy of the engine of the French ODIN notebook series, same physics) |
| `odin_paths.py` | paths (results folder `TWIN_RUN_ROOT`, build folder) |
| `build/` | McStas instruments of the twin, compiled on first use |

Results are outside the repository (and outside OneDrive): `<TWIN_RUN_ROOT>/odin/`, with `TWIN_RUN_ROOT` an
environment variable, default `~/McStas_runs/twin` (`C:/Users/<user>/McStas_runs/twin` on Windows). The path must not
contain spaces (McStas command line). Folders, relative to `<TWIN_RUN_ROOT>/odin/`:

| Folder | Content | Size |
|---|---|---|
| `front/<mode>_delta<δ>_N<n>/` | McStas upstream parts (MCPL at the guide exit) | 0.005–0.7 GB each |
| `choppers/` | chopper tables of the model (JSON, for the `tof` package) | small |
| `mcstas/<variant>/<config>/` | cached downstream McStas simulations (open beam of each configuration) | 0.05–1.3 GB each |
| `hybrid/<upstream>/` | spectrum S of the neutrons passing the pinhole + hybrid-model fits | 0.01–0.4 GB |
| `template/` | recompressed NeXus template | 35 MB |
| `display/<mode>/view/` | 3D views (`show_3d.py`) | ~17 MB each |
| `validation/` | reduced data behind the figures of this README | small |
| `<session>/` | `odin_NNNNNN.nxs` files of a session and `log.jsonl` | ~70 MB per 10 s of beam |

## 2. Requirements and installation

**Environment**: conda `mcstas`: McStas 3.10.3, McStasScript 0.0.97, NCrystal 4.4.6, MCPL, a C compiler (MSVC on
Windows) + MPI (MS-MPI on Windows), the `ODIN_instr` and `odin_support` packages of the official ODIN repository
(https://git.esss.dk/dmsc-instrumentmodels/odin, `pip install -e`), scipp, scippneutron, tof, plopp, mcstastox. In addition for the twin
(installed 2026-11-03):

```
python -m pip install essimaging voila      # essimaging 26.10.1 (+ essreduce, sciline), voila 0.5.13
```
On first use, `essimaging` downloads the real ODIN file used as template (into `%LOCALAPPDATA%\ess\odin\`).
`h5repack` (HDF5 tool, in `envs\mcstas\Library\bin`) recompresses it once; without it the twin still works, with
files about 3 times larger.

**McStas upstream parts** (source → guides → choppers; computed once per machine, in `twin/odin/`):

```python
import odin_mcstas as tw
tw.front("wfm", 1e10, wfm_delta=0.30)       # ~40 min on 12 cores, 0.7 GB: default mode, best statistics
tw.front("wfm", 2e8, wfm_delta=0.10)        # a few minutes each
tw.front("wfm", 2e8, wfm_delta=0.20)
tw.front("natural", 2e8)
```
The table `FRONTS` in `odin_virtual.py` says which upstream part is used for which mode. (`tw.front("white", 1e8)`,
the white beam, is no longer used since 2026-11-30: its upstream part may stay on disk and in the release.) (On the development computer
they were computed by the French notebook series, with French mode names, and hard-linked under the English names.)

**Paths**: the OneDrive path contains spaces, which McStas does not accept on its command line; all results therefore
go to `McStas_runs` (no space). The McStas instruments of the twin are compiled in `twin/odin/build/`.

## 3. Getting started, step by step

### a) In Python (notebook or script), from `twin/odin/`
```python
from odin_virtual import VirtualOdin
import odin_reduction as red
odin = VirtualOdin(session="test")                       # hybrid mode (default)
f_dark = odin.count(10, title="dark")                    # 1. dark run: the shutter is closed at start-up
odin.move(shutter="open", stage_x=0.5)                   # 2. open beam: sample moved out of the beam
f_ob = odin.count(10, title="open beam")
odin.move(stage_x=0.0)                                   # 3. sample in the beam
f_s = odin.count(10, title="iron plate")
r = red.reduce(f_s, f_ob, f_dark, roi=(-3, 3, -3, 3))    # r["image"], r["spectrum"]: transmission with uncertainties
```
**First count with a new configuration** (chopper mode, pinhole, diffuser): the twin runs a McStas simulation of the
open beam (1–2 min), then fits the hybrid model (5–90 s). This is done once and cached. Subsequent counts take ~6 s
per 10 s of measurement; moving or rotating the sample needs no new simulation.

Chopper mode: `odin.move(choppers="wfm", wfm_delta=0.10)`, `odin.move(choppers="natural")`.

Tomography:
```python
import numpy as np, odin_tomo as to
angles = np.arange(0, 180, 3.0)
files = odin.scan("stage_rot", angles, 10)                                # 60 projections of 10 s
xb = np.linspace(-7, 7, 57); xs = 0.5 * (xb[1:] + xb[:-1])
sino, var = to.sinogram(files, f_ob, f_dark, [(4.15, 5.0)], xb, (-3, 3))  # λ bands, columns, y slice
slice_mu = to.fbp(sino[0], angles, xs)                                    # μ(x, z) in cm⁻¹
```

### b) With NICOS (as at ESS)
```
python ../nicos/start_nicos.py --instrument odin  # twin server + NICOS + the ESS GUI of ODIN; login student / student
```
Then in the NICOS GUI: a proposal number (Experiment tab, or `NewExperiment(1234, 'title')`),
`move(shutter, 'open', stage_x, 500)` (stage in mm in NICOS), `with nexusfile_open('open beam'): count(t=10)`,
`scan(stage_rot, 0, 3, 60, t=10)`. Files: `<TWIN_RUN_ROOT>/data/odin/<proposal>/raw/`. Details, accounts,
devices: `../nicos/README.md`.

### c) With the console (no NICOS needed)
```
python ../twin_server.py --instrument odin --session test   # terminal 1: the instrument
python -i ../twin_console.py                                # terminal 2: the control station
>>> status()
>>> move(choppers, "wfm", wfm_delta, 0.30)
>>> move(shutter, "open", stage_x, 0.5)
>>> count(10, title="open beam")
>>> scan(stage_rot, 0, 3, 60, t=10)
>>> log()
```
or `python ../twin_console.py example_session.py` to run a script. Files arrive in
`McStas_runs/twin/odin/<session>/`; reduce them in a notebook or in the student page.

### d) Student page (browser)
```
python gen_student_page.py                        # (re)generates ODIN_virtual.ipynb
voila ODIN_virtual.ipynb                          # opens the page (code hidden); session: variable ODIN_SESSION
```

## 4. How it works

### 4.1 The simulation split in two
A full McStas simulation of ODIN takes 10 to 40 min. It is cut at the guide exit (49 m):
- **upstream part** (ESS source, extraction, guides, choppers): computed once per chopper mode; the neutrons leaving
  the guide are stored in an MCPL file (position, direction, time, λ, weight);
- **downstream part** (pinhole, diffuser, sample, detector): read back from the MCPL file.

### 4.2 "Hybrid" mode (default) and "mcstas" mode
The real ODIN counts ~10⁵ neutrons/s in 6 × 6 mm. No simulation can provide that many distinct neutrons: if each count
were drawn from a simulated neutron ("mcstas" mode), the same neutron would be counted several times after a few tenths
of a second, and the error bars would be wrong (§ 9.3). Hybrid mode separates what McStas must compute from what can
be computed exactly:
- **open beam**: I_O(x, y, t, λ) = S(t, λ) · a(λ) · f(x, y). S = **all** upstream neutrons passing the pinhole
  (2·10⁷ for the 1e10 upstream file), with their arrival time at the detector (free flight from the guide exit; the
  diffuser is elastic and deflects by a few degrees at most: path lengthening < 10⁻³, neglected); a(λ) = fraction
  reaching the field of view (diffuser, divergence), smoothed by a spline on the ratio "full McStas simulation of the
  open beam / S"; f(x, y) = profile in the field of view (degree-2 polynomial);
- **sample**: each count is kept with probability T = exp(−Σᵢ Σ_tot,ᵢ(λ) Lᵢ(x, y)) (Beer-Lambert law), Σ_tot,ᵢ =
  total macroscopic cross-section of material i from NCrystal (same files as in McStas), Lᵢ = path length through
  volume i (stage translation and rotation included);
- **L/D geometric blur**: each neutron starts from a point of the pinhole and flies 5 cm further to the detector.
The Monte Carlo noise of S is the same for the sample and the open beam: it cancels in E/O.
What hybrid mode neglects: neutrons **scattered** by the sample that reach the detector (< 0.3 % for the iron plate,
§ 9.4) and the variation of the spectrum with position in the field of view.

**Shape of the pinhole.** The real ODIN pinhole is two 4-blade variable slits at the same place, the second one
offset by 45° (ESS-00100656, *ODIN Preliminary System Design* rev. 2.0, 2017: "two 4-blades variable slit systems
(one of which will be offset by 45 degrees) will precisely define the geometry of the beam"; the ODIN NeXus file of
2026-10-22 used as template has `pinhole_1` and `pinhole_2`, both NXaperture `shape = bladed` with left/right/top/
bottom blades, both 10.5 m before the sample). With both gaps at D the opening is a regular octagon of width D: area
2(√2 − 1) D² = 0.83 D² (a circle of diameter 1.03 D), rms width 0.257 D in every direction. The twin, like the
official McStas model (`ODIN_instr/make.py`: `pinhole_2 = Slit`, 30 × 30 mm), uses one square slit of side D: area D²,
rms width 0.289 D (√12), 1.41 D wide along its diagonals; `odin_hybrid` draws the start point uniformly over D × D
(event mode) or blurs by D·l/L/√12 (images). Consequences for the same D: blur about 12 % too large; neutrons through
the pinhole (white-beam upstream file, rays propagated to 50 m, square / octagon) +17 % (10 mm), +11 % (20 mm), +7 %
(30 mm), +2 % (40 mm), small because the corners sit where the focused beam is weakest. L/D is the same number (D is
the width in both). Not corrected (the twin follows the official model); said in the introduction (part 3, figure
`odin_pinhole_shape.png`).

**What Σ_tot contains** (checked 2026-11-27). `sigma_tot` (here, `odin_mcstas.sigma_tot` and
`samplecraft.materials.sigma`) is `(scatter.xsect + absorption.xsect) × number density` of NCrystal with no process
switched off: coherent elastic (Bragg edges), **incoherent elastic**, inelastic (coherent and incoherent, through the
material's phonon density of states or, for liquid water, its scattering kernel) and absorption (1/v). Incoherent
scattering therefore attenuates the beam in every mode. Per atom, NCrystal 4.4.6 (`comp=` breakdown):
vanadium (`V_sg229`) at 1.8 / 4 Å: coh. elastic 0.014 / 0.020 b, incoh. elastic 4.31 / 4.91 b, inelastic 0.62 /
0.29 b, absorption 5.09 / 11.3 b, so T(1 cm) = 0.48 / 0.30, against 0.69 / 0.44 with absorption alone; liquid
H₂O: scattering 35.9 / 56.2 b per atom (108 / 169 b per molecule, the incoherent scattering of H, in the kernel),
absorption 0.22 / 0.49 b, T(1 mm) = 0.70 / 0.57; α-iron: Bragg 10.3 / 14.1 b, incoh. elastic 0.36 / 0.39 b,
inelastic 0.85 / 0.46 b, absorption 2.56 / 5.70 b; beyond the last edge (6 Å) 0.91 b of scattering is left, all
incoherent or inelastic. `solid::` materials (formula, minerals) are treated the same way (incoherent elastic and
inelastic from a Debye model, no Bragg edge). McStas mode (`Union_NCrystal_material`, same configurations) has the
same processes and also follows the scattered neutrons. **Not included**: in hybrid mode, neutrons scattered by the
sample (coherently or not) that still reach the detector (they are removed as if absorbed: the transmission is
slightly underestimated for strongly scattering, hydrogen-rich samples close to the camera; < 0.3 % for the iron
plate, § 9.4); in both modes, small-angle scattering (no SANS process in the materials), texture and extinction
(NCrystal's polycrystals are ideal fine-grained powders), and multiple scattering in hybrid mode.

"mcstas" mode (`VirtualOdin(mode="mcstas")`) simulates everything with McStas, sample included (scattering included),
but only for short counts; it is used to validate hybrid mode. It uses a "focused" diffuser
(`components/Graphite_Diffuser_focus.comp`): same physics as the diffuser of the official model, but neutrons are sent
preferentially toward the field of view and their weight is corrected (mixture of the physical law and of a uniform
aiming law, weight × p/q, unbiased); ~50 times more useful events.

### 4.3 From simulated neutron to measured count (virtual detector)
A simulated neutron i carries an intensity wᵢ (neutrons/s). During t seconds it produces on average
mᵢ = wᵢ · t · ε(λᵢ) counts, with ε(λ) = 1 − exp(−λ/8 Å) (absorption in the scintillator). The number of counts follows
a Poisson law; their position is blurred (0.1 mm, light spread in the scintillator); a uniform background is added
(0.05 count/s/mm²: gamma rays, fast neutrons). The detector is the Timepix3 of the template: 4096 × 4096 pixels of
3.4 µm, 14 mm field of view (the "zoom" lens).

### 4.3b Measuring positions and lenses (devices `position`, `lens`; added 2026-11-20)
ODIN has two measuring positions (sample stages `spst1`, `spst2` and camera boxes `camera1`, `camera2` in the ODIN
file): the sample at 60.5 m (position 1, L = 10.5 m after the pinhole) or 64 m (position 2, L = 14 m; ODIN
requirement: 20 cm × 20 cm illuminated at L = 14 m). The camera has the high-magnification lens of the template
(`zoom`, 14.1 mm field) or its full field (`full`: 10 cm at position 1, 20 cm at position 2).
- **Real ODIN (ESS detector report, TG5/SAR, 2025-12-17)**: CMOS camera (Hamamatsu ORCA-Flash v3, optional gated
  intensifier, 5 ms gates) with fields of view from 20 × 20 mm² to 300 × 300 mm²; LumaCam (Timepix3, image
  intensifier) from 20 × 20 mm² to 260 × 260 mm²; screens ⁶LiF/ZnS:Ag and ⁶LiF/ZnO:Zn (100–300 µm), Gd₂O₂S:Tb
  (10–40 µm). The twin's zoom (14.1 mm, from the ESS file template) is thus a little smaller than ODIN's smallest
  field; the gated CMOS mode is not modeled. Said in the introduction (part 6).
- **Default = position 1, zoom**: every exercise; its instruments, simulations, hybrid models and caches keep their
  names (`config_tag` = ''), so nothing is recomputed.
- **Another setting** is another McStas back end (`ODIN_twin_<sample>_focus_P2full`: sample at `z_sample`, detector
  window and focused diffuser sized to the field), its own open-beam simulation and hybrid model (pinhole spectrum S
  with the arrival times at the new detector distance; L of the blurs = z_sample − 50 m). Computed once per chopper
  mode, pinhole and diffuser, then cached.
- **Thickness maps** (`odin_hybrid.map_grid`): 20 µm steps over the 14 mm field; a full field a grid of 2000 steps
  (51 µm at 10 cm, 102 µm at 20 cm), below the pixels.
- **Files**: the full field keeps the 4096 × 4096 pixel numbers, with pixels 7.1 (10 cm) or 14.2 (20 cm) times
  larger (`x/y_pixel_offset`, `x/y_pixel_size`); at position 2 every component upstream of the sample (source,
  moderator, choppers, pinholes, slits) is written 3.5 m farther upstream (`odin_nexus.shift_upstream`: the sample is
  the origin of the file), and the stage motors go to `spst2_*`. The reduction then reads the right flight path.
- **Histogram mode** (`tof_image`): the wavelength resolution of position 1 scaled by the flight paths (WFM: from the
  discs at 7 m; natural: from the source).
- **Limits**: the full field is read with the same Timepix3 event mode as the zoom: in the natural mode with a large
  pinhole the count rate is far above what a real Timepix3 stands (the twin warns; MAX_COUNTS stops long counts).
  The live views of the ESS chain (esslivedata) use their own ODIN geometry (14 mm, 60.5 m): with another setting their
  wavelengths and image scale are those of position 1 / zoom; the files are right. The file-writer template of the ESS
  chain (`filewriter/`) is that of position 1, zoom.

### 4.4 The source and time in the NeXus file
- **Proton charge**: each source pulse carries 178.6 µC at every power (62.5 mA for 2.86 ms, 14 Hz, as the ESS linac);
  the power sets the proton energy (0.8 GeV at 2 MW, 1.2 GeV at 3 MW, 2.0 GeV at 5 MW; `source_power.py`, changed on
  2026-11-30: before, the twin kept 2 GeV and scaled the charge). 1 % pulse-to-pulse fluctuation, optional beam
  outages (`outages_per_hour`). Counts follow the power (the McStas models are normalized at 2 MW) and the charge of
  the pulse that produced them. The logs `entry/instrument/source/pulse_charge` (each pulse), `energy` (keV) and
  `flat_top_current` (mA) are written. Dividing by the charge does not correct a change of power: open beam and sample
  must be measured at the same power.
- **Time**: at ESS, each count is stamped with the time of the previous pulse (`event_time_zero`, 14 Hz) and the time
  elapsed since (`event_time_offset`, < 71.4 ms). A neutron emitted by pulse k arrives at k/14 s + t. With the
  band-pass choppers (7 Hz), only one pulse in two goes through (frame of 2 pulses), in both modes of the twin.

### 4.5 The NeXus file
We start from a **real ODIN file** written by the ESS data acquisition system (shipped with `essimaging`, "CODA"
profile), as the scipp team does (`essimaging/tools/mcstas_to_nexus.ipynb`). Only these are replaced: the Timepix3
events, the sample–detector distance (5 cm), the device state (shutter, pinhole, diffuser, stages, choppers), the
proton charge, the title, the sample name, the times. Everything else (geometry, source, ~4700 device logs) is that of
the real instrument: source at −60.5 m, sample at the origin.

### 4.6 The reduction (`odin_reduction.py`)
1. `essimaging` (`OdinBraggEdgeWorkflow`, official code, unmodified) reads the choppers and distances in the file,
   computes for each count its λ from its arrival time (time → λ lookup table, built with the "simulation" option:
   realistic ESS pulse; § 7) and groups the counts by pixel. At the
   boundaries between WFM sub-frames, λ is ambiguous: the count gets NaN and is not used.
2. Transmission: T = [(E − N·t_E/t_N)/Q_E] / [(O − N·t_O/t_N)/Q_O], with E, O, N the counts of the sample, open-beam
   and dark runs, t the durations, Q the proton charges (normalization by duration if the log is empty).
   Uncertainties: Poisson noise of the three measurements, propagated by scipp.

### 4.7 Tomography (`odin_tomo.py`)
For each angle: counts per (λ band, column x) in a horizontal slice → T → projection p = −ln T → sinogram → filtered
back-projection with the **Ram-Lak filter written in real space** (Kak & Slaney). The |f| filter sampled in frequency
space (used so far in the French notebooks ICON 02, ODIN 09 and ODIN 13) underestimates μ by ~4 % (§ 9.5).
Convention: the stage rotates by +θ about the vertical axis; a point (x, z) of the object projects onto x·cos θ + z·sin θ.

### 4.8 Statistics: the quality factor
For a sum of counts, the true variance is Σmᵢ (Poisson, as on the real instrument) + Σmᵢ² (Monte Carlo noise: the
same simulated neutron counted several times, unequal weights), bounded for the copies of one upstream neutron:
`mc_factor = sqrt(1 + copies · Σm²/Σm)` = factor by which the Poisson error bars are underestimated. It is 1 in hybrid
mode; in "mcstas" mode it is computed for each count, written to the log, and shown on the page above 1.2.

## 5. Devices

| Device | Values | Name in the NeXus file | Role |
|---|---|---|---|
| `choppers` | `wfm`, `natural` (`white` removed on 2026-11-30) | speeds of the 10 choppers (`wfm1`…`foc5`, `bpc1/2`, `t0`) | chopper mode (§ 6) |
| `wfm_delta` | 0.10, 0.20, 0.30 m (0.45 m removed on 2026-11-30) | `wfmc_translation` (+ transformations of `wfm1`, `wfm2`) | separation of the WFM discs |
| `shutter` | `open`, `closed` | `experiment_shutter/status` (3 / 0) | experiment shutter |
| `pinhole` | 0.01 to 0.04 m | `pinhole_2/horizontal_gap`, `vertical_gap` (mm) | width D of the pinhole at 50 m (L/D = 10.5/D); a square in the twin, an octagon on ODIN (§ 4.2) |
| `diffuser` | `in`, `out` | `pinhole_diffuser/status` (3 / 0, assumed) | graphite diffuser after the pinhole |
| `stage_x` | −0.5 to 0.5 m | `spst1_lin_x` (mm) | sample translation (0.5 = out of the beam) |
| `stage_rot` | −180 to 180° | `spst1_rot_y` | rotation about the vertical axis |
| `sample` | `iron_plate`, `steel_steps`, `iron_copper` (+ `sample_A/B/C` in a mission, + the student's own samples) | `entry/sample/name` | samples of the library (`odin/samples/*.yml`): α-iron plate 10 × 10 × 5 mm; steel steps 2-4-6 mm; iron and copper side by side; mission plates: same size, hidden metal |

Options of `VirtualOdin` for teaching: `budget_s` (beamtime budget: counts with the shutter open are refused beyond it,
dark runs are free), `faults` (hidden faults, `FAULTS`: `hot_pixels`, `dead_region`, `stage_offset`, `beam_outages`),
`outages_per_hour`, `mode` ("hybrid" / "mcstas").

An impossible setting (value outside the choices or limits) is refused, as on the instrument.

**Read-only values** (`VirtualOdin.readings()`, shown by NICOS as devices and by `status()` in the console): what the
chopper mode implies, with the chopper names of the real ODIN file. `<chopper>_speed` [Hz] and `<chopper>_delay` [ms]
for `wfm1`, `wfm2`, `foc1`…`foc5`, `bpc1`, `bpc2`, `t0` (values of the real ODIN file used as NeXus template, e.g.
WFM choppers 56 Hz, band-pass choppers 7 Hz; 0 when the mode stops the chopper), `pulse_skipping` (one pulse in two
with the band-pass choppers at 7 Hz) and `wfmc_separation` [m]. They cannot be moved: the twin
has a single chopper phasing, the one of the official model (Airbus acceptance report). Other wavelength bands or
14 Hz operation would need chopper phases from the ODIN team, not invented here.

Adding a sample: one YAML file in `odin/samples/` (blocks: NCrystal file, center, size in mm; see
`../sample_library.py`), or with the sample builder (`../builder/`, saved with the proposal); the same
volumes are used by McStas (Union) and by the hybrid mode. A sample changed under the same name is simulated again
(fingerprint of its geometry in the name of the McStas instrument). Only boxes for now; cylinders, spheres and holes
will come with the exercises that need them (tomography, real components).

## 6. Chopper modes

| Mode | Choppers turning | λ band | Upstream part | What it shows |
|---|---|---|---|---|
| `wfm`, δ = 0.30 m | all (WFM, FOC, BP, T0) | 1–9 Å | 1e10 | reference setting: good λ resolution |
| `wfm`, δ = 0.10 m | all | 1–9 Å | 2e8 | better resolution, less flux |
| `wfm`, δ = 0.20 m | all | 1–9 Å | 2e8 | between the two (added 2026-11-30, in place of δ = 0.45 m): about 2 times the flux of δ = 0.10 m, 2/3 of δ = 0.30 m |
| `natural` | BP + T0 | 1–9 Å | 2e8 | "natural" resolution (long ESS pulse, 2.86 ms), much more flux (about 15 times WFM δ = 0.30); the mode of the integrating camera (radiography, tomography) |

**The white beam was removed on 2026-11-30** (teacher's decision): running ODIN with every chopper stopped would most
likely not be allowed at ESS (no T0 against the prompt flash, frame overlap). Every exercise that used it (camera
images of the meteorite and of the battery, the survey of the proposal coach) now uses the natural mode: about half the
neutrons of the white beam on the camera (one pulse in two; measured on the twin: 431 instead of 894 counts per 110 µm
pixel and second, 30 mm pinhole, 2 MW), so the exposures were doubled to keep the same noise; the effective Σ seen by
the camera hardly changes (matrix of NWA 7034: 0.534 instead of 0.533 cm⁻¹; water 4.98 instead of 4.94 cm⁻¹, 1 cm
pinhole), and the wavelength is still known coarsely with the Timepix3. The white upstream part (`white_delta0.30_N1e+08`)
and the reading of older white-beam files (`odin_reduction`, `odin_nexus.ACTIVE_CHOPPERS`) are kept.

In the McStas model, δ changes the **position** of the two WFM discs (6.85/7.15 m for δ = 0.30), not their phases. In
the NeXus file we write: zero speed for stopped choppers (the reduction treats them as open, as in the McStas model
where they are removed), and the position of the WFM discs through the `wfmc_translation` stage.
Validation: § 9.6.

### 6.1 Chopper settings of the McStas model
The settings McStas actually uses for each disc, read back from the model by `odin_mcstas.chopper_table(mode,
wfm_delta)` (one short run with `save_comp_pars`, then `odin_support.analysis.read_comp_pars`; cached as JSON in
`<RUN_ROOT>/choppers/`, in the format of the ESS `tof` package: `frequency` [Hz], `phase` [deg], `open` / `close`
[deg] of each window, `distance` [m] from the moderator). WFM mode, δ = 0.30 m:

| Disc | f [Hz] | phase [deg] | distance [m] | windows | in `natural` mode |
|---|---|---|---|---|---|
| `wfmc_1` | 56 | 91.93 | 6.85 | 6 | stopped |
| `wfmc_2` | 56 | 97.67 | 7.15 | 6 | stopped |
| `fo_chopper_1` | 42 | 81.12 | 8.392 | 6 | stopped |
| `bp1_chopper` | 7 | 30.73 | 8.442 | 1 | same |
| `fo_chopper_2` | 42 | 106.57 | 12.2 | 6 | stopped |
| `bp_chopper2` | 7 | 43.4 | 12.25 | 1 | same |
| `t0_chopper_alpha` / `beta` | 28 | 179.34 | 13.503 / 13.703 | 1 | same |
| `fo_chopper_3` | 28 | 92.47 | 16.987 | 6 | stopped |
| `fo_chopper_4` | 14 | 61.17 | 23.686 | 6 | stopped |
| `fo_chopper_5` | 14 | 81.94 | 33.005 | 6 | stopped |

δ moves the two WFM discs symmetrically around 7.0 m; the phases stay the same. All phase offsets and jitters of the
model are 0. These are the McStas settings; the chopper delays written in the NeXus file are those of the real ODIN
file used as template (§ 5, § 7), validated against the McStas events (§ 9.1, § 9.6).

### 6.2 The upstream MCPL files
`<RUN_ROOT>/front/<mode>_delta<δ>_N<n>/guide_exit.mcpl.gz`: every neutron reaching the guide exit. The full McStas
instrument file is embedded in each file (`mcpltool -bmccode_instr_file guide_exit.mcpl.gz > front.instr`).

- **Units** (standard MCPL): x, y, z in cm (x horizontal, y vertical, frame of the model's optical axis; z = 4901 for
  all neutrons), time in ms from the start of the first simulated pulse, kinetic energy in MeV
  (λ [Å] = √(81.8042 / (E [MeV] · 10⁹))).
- **Weights**: divide by the stat-sum `initial_ray_count` (= number of rays simulated) to get neutrons per second, as
  `read_mcpl` does. Check: the result over 6 × 6 cm reproduces the PSD monitor of the same run (2.96·10¹⁰ n/s white,
  1.40·10¹⁰ natural, 1.20·10⁹ WFM δ = 0.30).
- **Pulses**: in natural and WFM modes two pulses are simulated (t = 0 and 71.43 ms); the band-pass choppers at 7 Hz
  let only the first one through (arrival times 12–116 ms). White mode (no longer used): one pulse (6–195 ms).
- **Stray neutrons**: some neutrons are recorded far outside the guide aperture (|x| up to 2.9 m), probably neutrons
  that missed the guides without being absorbed. Outside |x|, |y| < 3 cm: 27 % of the neutrons and 9 % of the
  intensity (white), 2.3 % / 1.6 % (natural), 0.2 % / 0.3 % (WFM δ = 0.30). The pinhole of the downstream part stops
  them, so the twin is not affected; anyone reusing the files for another purpose should cut them.

## 7. Choices, limits and open questions
- **Sample** deliberately simple (iron plate): the aim is to test the twin, not a case study.
- **Scattered neutrons** neglected in hybrid mode: to be checked again with "mcstas" mode for any strongly scattering
  sample (water, hydrogen).
- **Time → λ table: "simulation", not the `essimaging` default "analytical"** (`odin_reduction.WAVELENGTH_FROM`).
  The "analytical" table models the ESS pulse as a uniform emission between 0 and 5 ms (mean 2.5 ms). The McStas source
  emits on average at 1.70–1.81 ms (intensity-weighted, all λ bands). Without choppers cutting the pulse (natural and
  white modes), "analytical" therefore assumes an emission ~0.8 ms too late and gives λ **0.049 Å too small** (−0.76 ms);
  "simulation" (realistic ESS pulse of the package `tof`) gives −0.0006 Å. In WFM mode both agree (+0.0002 vs
  +0.0001 Å): the WFM choppers define the time. **Worth reporting to the ESS scipp team**: with real natural-mode ODIN
  data, the default table would give the same ~1 % bias if the real pulse resembles the McStas / `tof` models.
  Comparing both tables is a good Master exercise (`reduce(..., wavelength_from="analytical")`).
- **`wfmc_translation`**: the field description in the ESS file is ambiguous ("the readback is the change in WFM disc
  separation; each disc moves by only half of it, but the wfm1 and wfm2 transformations apply the full value"). We
  write half of it in the transformations (correct geometry, checked) and the change in separation in the device.
  **To be confirmed with the ODIN team.**
- **Diffuser**: convention `status` 3 = in the beam, assumed. **To be confirmed.**
- **Chopper phases**: those of the template (real ODIN settings), not those of the McStas model; validated event by
  event (§ 9.1, § 9.6).
- **Statistics of the 2e8 upstream parts** (WFM δ = 0.10 and 0.45, the latter no longer offered since 2026-11-30): 1.4·10⁵ and 5.8·10⁵ neutrons in S; the Monte
  Carlo noise of S is visible in the raw open-beam spectrum (a few %) but cancels in the transmission. Compute 1e10
  upstream parts if these modes become important.
- **MPI**: `MCPL_input` repeats the file ceil(repeat/mpi) times in each process; hence 4 processes × 4 copies.
- **File size**: ~70 MB per 10 s of open beam; a tomography of 60 × 10 s is ~4 GB: delete the NeXus files once reduced.
- **Memory / count limit**: at most 5·10⁷ counts per file (`MAX_COUNTS`); a count that would exceed it is refused
  with the longest allowed time (natural mode: ~6 s; WFM δ = 0.30: ~90 s, with D = 30 mm). A real Timepix3
  camera would saturate at such rates; saturation is not modeled. Do not run several sessions at the same time.

## 8. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `upstream part missing: .../front/...` | upstream part of this mode not computed | `tw.front(...)` (§ 2) |
| `simulation ... failed` | McStas: path with spaces, compiler missing | run in the `mcstas` environment; results in `McStas_runs` |
| `instrument busy` (console) | a measurement is running | wait; `status()` still works |
| `no answer from the instrument` (console) | server not running, or other port | start `../twin_server.py`; variable `TWIN_URL` |
| huge NeXus files | `h5repack` not found | check `envs\mcstas\Library\bin\h5repack.exe` |

## 9. Validation
(2026-11-03, iron plate 10 × 10 × 5 mm, D = 30 mm, diffuser in, WFM δ = 0.30 m unless stated.)

**9.1 NeXus → official reduction.** λ reconstructed by `essimaging` compared **event by event** with the true McStas λ:
median relative bias < 10⁻⁴ from 2 to 9 Å, standard deviation 0.007 Å (WFM resolution); 1.2 % of the counts without λ,
all at the boundaries between WFM sub-frames (≈ 2.4, 3.8, 5.1, 6.4, 7.6 Å).

**9.2 Focused diffuser vs original component** (same upstream part, open beam, 14 mm field): total intensity +1.6 %,
per 1 Å band between −2.2 % and +4.3 % (|z| ≤ 2.5), profiles flat within ±2 %; 1.07·10⁷ events in the field of view
instead of 2.3·10⁵.

**9.3 "mcstas" mode: the statistical limit.** 10 s session: χ²/n of the transmission = 47 (1–3 Å), 5.9 (3–5 Å),
1.3 (5–7 Å), 1.1 (7–9 Å), consistent with `mc_factor` (6.1–6.6). Factor for 60 s in 6 × 6 mm (1e10 upstream): 59
(1–2 Å) to 1.4 (8–9 Å); at short λ the number of distinct upstream neutrons is the limit.

**9.4 Hybrid mode.** Fits: a(λ) χ²/n = 1.00, profile flat within 6 % (χ²/n = 1.35). Hybrid / full McStas open beam:
0.997–1.001 per 1 Å band (|z| < 1). Reconstructed − true λ: +0.0002 ± 0.0073 Å. Transmission over 60 s, away from
the Bragg edges: **χ²/n = 0.76; 1.38; 1.04; 0.72**; T − NCrystal ≤ 0.002. Scattered neutrons: full McStas without
sampling vs Beer-Lambert, |z| < 2 everywhere, mean deviation +0.0001 above 5 Å (< ~0.3 %). Dark run: 89 to 110 counts
in 10 s (expected 99.5); charge: 10 001 µC in 10 s (expected 9 996).
Figure: `figures/first_session.png` (top: "mcstas" mode 10 s; bottom: hybrid 60 s).

![First session](figures/first_session.png)

**9.5 Tomography** (60 projections of 10 s, 0–177°): plate reconstructed as 10.00 × 5.00 mm; μ = 1.594 cm⁻¹
(3.6–4.0 Å, expected 1.602), 0.617 cm⁻¹ (4.15–5.0 Å, expected 0.620), 1.007 cm⁻¹ in the white band (expected
1.01–1.03: beam hardening, μ_eff = −ln⟨e^(−Σd)⟩/d weighted by the counted spectrum); background ≤ 0.006 cm⁻¹. With the
|f| filter in frequency space: μ 4 % too low. Rotation at 30°, full McStas vs hybrid: same geometry (|z| ≤ 2.5).

![Tomography](figures/tomography.png)

**9.6 Chopper modes** (open beam; λ test on 2 s counts):

| Mode | Neutrons in S | Hybrid / McStas, per 1 Å band | λ_essimaging − λ_true | Comment |
|---|---|---|---|---|
| WFM δ = 0.30 | 2.0·10⁷ | 0.997–1.001 | +0.0002 ± 0.0073 Å | reference |
| WFM δ = 0.10 | 1.4·10⁵ | 0.87–1.03 (\|z\| ≤ 2.1) | +0.0002 ± **0.0035** Å | better resolution |
| WFM δ = 0.45 (removed 2026-11-30) | 5.8·10⁵ | 0.97–1.00 (\|z\| ≤ 1) | +0.0004 ± **0.0102** Å | poorer resolution |
| natural | 8.6·10⁶ | 0.996–1.001 | −0.0006 ± 0.057 Å ("simulation" table; −0.049 Å with "analytical", § 7) | natural resolution |
| white (removed 2026-11-30) | 1.0·10⁷ | 0.994–1.001 | wrong at all λ | frame overlap (expected): neutrons slower than 4.7 Å arrive after the next pulse and mix with faster ones |

Flux in the field of view: 0.55·10⁶ (δ = 0.10), 1.1·10⁶ (δ = 0.20: 0.67 times δ = 0.30, the ratio of the hybrid model computed on 2026-11-30), 1.67·10⁶ (δ = 0.30), 2.37·10⁶ (δ = 0.45, removed), 2.46·10⁷ (natural),
5.4·10⁷ n/s (white, removed). The reduction reads back the right active choppers (all / BP + T0 / none) and the right WFM disc
positions (6.85/7.15 m, 6.95/7.05 m).

**9.7 Control station and NICOS** (`example_session.py`; NICOS: `../nicos/README.md` § 8): status, dark, open beam, impossible setting refused, sample, scan,
log; a command sent during a measurement is refused ("instrument busy"), status remains available.

**9.8 Spheres and cylinders** (2026-11-06; samples of the sample builder: any number of blocks, spheres and vertical
cylinders, `../sample_library.py`). Checks: the path length integrated over the beam equals the volume (sphere
65.449 mm³ for 65.450; cylinder within 0.2 %, discretization of the edge); at the center of a sphere T = exp(−Σ·d)
exactly; the overlap of two volumes is tested on the shapes, not on their bounding boxes. Then the same sample (a
copper sphere, d = 6 mm, and an α-iron cylinder, d = 3 mm, h = 10 mm; WFM δ = 0.30, 10 s per count) measured in the
**mcstas** mode (McStas `Union_sphere`, `Union_cylinder`) and in the **hybrid** mode, reduced, compared with the exact
transmission (Beer–Lambert, NCrystal cross-sections, mean over the region), 2.5–5.5 Å:

| Region | mcstas / exact | hybrid / exact |
|---|---|---|
| center of the sphere (2 × 2 mm) | 0.993 | 1.004 |
| cylinder (0.8 × 4 mm) | 1.028 | 1.010 |

The Bragg edges are where they must be (copper (111) 4.17 Å, α-iron (110) 4.05 Å). The mcstas points scatter a little
more than their error bars: the statistics of the simulated neutrons over 10 s (the twin warns, `mc_factor`).

**9.9 Natural samples: lumpy grains and sawn pieces** (2026-11-17; `../rock_shapes.py`; since 2026-11-20 the samples are `samplecraft` scenes, § 9.10). A rock
is thousands of volumes (the meteorite NWA 7034, `samples/gen_nwa7034.py`: 9 660): grains and clasts are "blobs"
(ellipsoids turned in 3D, their surface ρ = 1 + w·f(u), f six plane waves on the sphere), the piece a "slab" (wavy
sides, rounded edges, a corner broken off). Path lengths: without lumps the exact chord of the ellipsoid; with lumps the
entry and exit points by damped fixed-point iteration on ρ(t) = k(u(t)); against a dense sampling (4 000 points per
ray, 50 grains): median of the largest error 1.6 µm, volume within 0.3 % (a few rays through a hollow of the surface:
up to 35 µm on that ray). All the blobs at once (one vectorized call): 2.7 s per angle for the meteorite, its
thickness maps (20 µm grid) kept on disk per sample and angle (`MAP_CACHE`, 1.4 MB): 0.5 s when read again (a class
measures the same angles). Placing: each object held as an oriented ellipsoid, put where it touches nothing of the
same host and stays 40 µm inside it, largest first; the overlap check of `sample_library.validate` (grid of the common
bounding box, hosts of hosts excepted) finds none in the meteorite. Sample files are parsed once (C parser, cache):
a 300 s image of the meteorite went from about 40 s to 4 s. The tomography of the exercise (60 angles, 300 s,
high resolution): 4.5 min; Σ of the matrix 0.51–0.55 cm⁻¹ in ODIN's beam, the brightest spot of the largest clast 3.4
times the matrix (1.9 / 0.45 = 4.2 in the model, lowered by the blur on a region 0.12 mm thin).

**9.10 Samples as `samplecraft` scenes** (2026-11-20; `../samplecraft/README.md`). The hybrid model takes a sample as a
tree of bodies (exact shapes, CSG, meshes, voxels of a tomogram, generated grains and pores) and computes the path
length in each material exactly. Same transmission as the former list of volumes to 1e-13 (library samples, 3 angles,
a stage offset); against McStas Union (`python -m samplecraft.union_check`): machined part, λ = 3 Å, 2·10⁷ neutrons,
McStas/samplecraft = 0.9998 ± 0.0003, χ²/pixel 1.00; duplex steel (400 grains and a holder), 3.5·10⁶ neutrons,
1.0008 ± 0.0008, χ²/pixel 1.01 (1.5 % and 0.74 % of the neutrons scattered behind the sample, which the path-length
model neglects). The fragment of NWA 7034 of the polarized exercise (`samples/gen_polarized.py`) is a voxel body
segmented from the attenuation tomogram of Qvistgaard et al. (2026) (80³ voxels of 0.186 mm, the grid of their field
map): one piece, 9.5 × 11.9 mm, median thickness 2.05 mm (the paper: 2 mm). Its matrix is that of the meteorite
(0.45 cm⁻¹ at 1.8 Å, 0.53 at 3 Å after Naver et al.); the authors' tomogram gives 0.34 cm⁻¹ inside, averaged over
RADEN's spectrum, against 0.52 cm⁻¹ for the matrix over the same spectrum. Its absolute scale is not documented, so
the polarized model keeps its shape and variations and multiplies it by 1.54 (`odin_polarized.mu_scale_nwa7034`): one
attenuation in the polarized and the ordinary images (question sent to the authors).

## 10. NICOS
NICOS drives the twin since 2026-11-03 (Windows, and Linux in the container), organized as at ESS since 2026-11-04:
the setup package `nicos_twin.odin` is built on `nicos_ess.odin` (the NICOS of the real ODIN), with the same GUI,
the ESS experiment (proposal number) and the ESS recording commands (`nexusfile_open`); details in
`../nicos/README.md`. NICOS requires numpy < 2 while the twin uses numpy 2, so NICOS runs in its own conda environment
(`nicos`) and its devices send their orders to `../twin_server.py`, exactly like the console. The McStas device of
NICOS (`nicos/devices/mcstas.py`, Linux only) is not used.

## 11. Games and visualizations

The twin is a teaching tool: it should make students *want* to measure. All of this is in English and works in the
browser (Voilà pages) as well as in notebooks.

**Pages**
- `ODIN_virtual.ipynb` (`gen_student_page.py`): guided Bragg-edge measurement (Bachelor level); after each count, a
  replay of the detector; "chopper diagram" button; "review my logbook" button.
- `ODIN_analysis.ipynb` (`gen_analysis_notebook.py`): step-by-step analysis of a session or proposal folder, code
  visible (JupyterLab): logbook → NeXus content → reduction → Bragg-edge fits (demonstration session, 10 s per run:
  (110) edge at 4.059 ± 0.001 Å for 4.054 Å expected, a 0.13 % systematic offset discussed in the notebook).
- `ODIN_mission.ipynb` (`gen_mission_page.py`): `voila ODIN_mission.ipynb` (session: variable `TWIN_SESSION`, one per
  student or group).
  - **Mission 1, "Unknown metals"**: three plates (sample_A, B, C) of metals drawn among Fe, V, Nb (bcc) and Cu, Ni,
    Al (fcc); beamtime budget 300 s (dark runs free); a cursor on the transmission spectrum reads the edge and gives a;
    score = 100 per correct metal, +50 if a within 0.5 %, + 1 point per 5 s of beamtime left (only with at least one
    correct metal). Why it is a real puzzle (edges 2d from the NCrystal structures): Fe 4.055 / Ni 4.069 Å and Nb 4.667 /
    Al 4.676 Å have almost the same first edge but different second edges (2.868 / 3.524 Å; 3.300 / 4.050 Å); V has
    almost no Bragg edge (incoherent scatterer) and an attenuation growing with λ; Al is very transparent (T ≈ 0.94 for
    5 mm), its edges are ~3 % high and need statistics: beamtime choices matter.
  - **Mission 2, "Something is wrong"**: a hidden fault (`FAULTS`), to be found from the live replay and the data.
  - Secrets in `McStas_runs/twin/odin/<session>/mission.json` (base64, not to be read by accident);
    `MetalMission(session).reveal()` for the teacher; every submission is recorded with its score.
- Logbook review (`odin_games.review_log`): dark run measured; open beam in the same configuration as each sample run;
  open beam long enough; shutter state consistent with the titles; titles given. Badges: "Careful experimenter",
  "Logbook keeper", "Efficient", "Explorer".

**Visualizations** (`odin_viz.py`, figures from `fig_games.py`)
- Live detector replay (`live_frames`, `show_live`): the image and the raw arrival-time spectrum build up pulse after
  pulse, read from the NeXus file (event_time_zero, event_time_offset, pixel id), as on the live display of a real
  instrument. ![live](figures/live_replay.png)
- Chopper time–distance diagram (`chopper_diagram`, package `tof` of ESS) for each chopper mode.
  ![choppers](figures/chopper_diagrams.png)
- Progressive tomography (`tomo_frames`): sequential angles give a limited-angle reconstruction that fills in;
  interleaved angles (0°, 90°, 45°, 135°, …) give a complete but coarse image at once (μ = 0.58 cm⁻¹ with 3 projections,
  0.617 with 60; streaks outside the object 0.34 → 0.05 cm⁻¹). Weights: 180°/n per projection in sequential order,
  180°/k in interleaved order. ![tomo](figures/tomo_progress.png)
- 3D neutron trajectories (`show_3d.py`): the official McStas model of ODIN from the source to the guide exit (60 m),
  1500 neutrons, shown with McStas's WebGL viewer (served locally, opened in the browser).
- Mission spectra (teacher view, 60 s per plate): ![mission](figures/mission_spectra.png)

**Validation of the games** (2026-11-03): a full mission played by script (dark, open beam, three plates, 60 s each:
300 s = budget exactly; a further count refused); transmission spectra of the three plates vs NCrystal, away from the
edges: χ²/n = 1.05 (Al), 1.01 (V), 1.28 (Ni); submission and score recorded; logbook review and badges; troubleshooting
session with a hidden fault and a recorded guess; both pages executed with simulated button clicks (all actions
work; the output widgets themselves need a browser).

**Bug found by the mission and fixed**: with the "simulation" time → λ table, each reduced file got its own Monte
Carlo table, whose noise did not cancel between sample and open beam (spectra scattered far more than their error
bars). `odin_reduction.lookup_table` now computes **one table per chopper configuration** (read from the file) and
reuses it for every run, as a real reduction does.

## 12. Proposal coach (beam time estimator and strategy advisor)
*2026-11-27.* `../proposal_coach.py`, in the free beamtime starter notebook (section "Plan your beamtime", generated
by `../gen_free_beamtime.py`; `proposal_coach.coach("odin", proposal)` in any notebook). No code for the student.
- **How long would this take at ESS?** Sample (library or the student's own), a square region (center, side from
  55 µm to 5 mm, drawn on the transmission map of the natural mode), the goal (noise of the transmission per pixel or region,
  or the position of a Bragg edge to ± x %), chopper mode, pinhole, **radiographs** (images per sample) or a
  **tomography** (projections over 180°, one image per angle, all divided by the same open beam; 10 to 20 000, the
  page shows N ≈ (π/2) × width / pixel for the sample and pixel chosen), samples, the **open beam** (sets of M images
  of the same exposure as the sample images, averaged; repeated before and after each tomography or block and every
  2/4/8 h: repeating corrects drifts, the noise depends on M only), power (2 or 5 MW). The twin caps nothing:
  `VirtualOdin.tomography` takes any angles (checked against the limits of `stage_rot` before the first image);
  a real rotation stage steps by ~0.001–0.01° (to check with the ODIN team), so the beam time is the limit. Flux: the hybrid model of the open beam (all McStas neutrons through the pinhole, acceptance, profile,
  detector efficiency; × power / 2); transmission: NCrystal and the exact path lengths (`odin_hybrid`). Image noise:
  (σ_T/T)² = (e + b)/(t e²) + (o + b)/(M t o²) (sample, open beam of M images, detector background b). Edge: Cramér-Rao bound
  of a fit with free edge position, level, slope and width, on the twin's spectrum and T(λ) blurred by the resolution
  of the mode (`odin_resolution`). Spatial resolution l·D/L and warnings (Timepix3 rate, pixel below the blur, files
  above `MAX_COUNTS`, projections below half the N needed). A foldable **How this is computed** gives the formulas
  with the numbers of the case substituted: flux of the twin and share of the region, T, e, o, b, the counting time,
  then every row of the block with its formula. Blocks are added to a plan: table (each row with its formula), hours,
  8-hour shifts, a sentence for the proposal, saved as `<TWIN_RUN_ROOT>/data/odin/<proposal>/proposal_plan.md`.
- **Time model** (audit of 2026-11-27; every value an **assumption**, shown and editable in the page, to check with
  the ODIN team; `ODIN_OVERHEADS`): start of the beamtime 2 h (handover, safety, camera focus and resolution check);
  sample change 15 min (hutch access, search); alignment 15 min per sample, + 30 min per tomography (rotation axis);
  chopper mode change 20 min; per image 2 s (camera readout, file, control system) and per projection 2 s (rotation
  step and settling); per open-beam set M × (t + 2 s) + 2 min (stage out to 500 mm and back); two dark sets of M
  images per camera block (one background set with the Timepix3); beam availability 90 % (the ESS accelerator
  requirement is > 95 % of the scheduled time; lower in the first years), added as a row "beam interruptions" =
  sum / 0.9 − sum. Orders of magnitude of real tomographies: ICON (PSI) 1125 projections × 4 min of NWA 7034 (Naver
  et al., 75 h), 2700 × 10 s in a dark-field tomography (PMC6976693, 7.5 h of exposure alone), 720 × 30 s for rocks
  (Solid Earth 7, 1281, 2016). Examples (2 MW, white beam, before its removal on 2026-11-30: about twice longer in the natural mode; 1000 projections, 2 % per pixel, M = 10, every 4 h, all
  overheads): iron plate, pinhole 30 mm, 110 µm: 5.1 s per projection, 6.3 h (before the audit: 5.0 h, with an open
  beam of one image per image); 55 µm: 20.5 s, 11.3 h; meteorite NWA 7034, pinhole 10 mm, 55 µm: 82 s, 32.9 h (before:
  42.8 h: an open beam as long as one image doubles the noise²); same at 1 %: 330 s, 135 h. Before the audit a
  1000-projection tomography had no rotation, alignment of the axis, availability or repeated references; the open
  beam was "c × one image" (a field from 0.1 in steps of 0.5: 0.6, 1.1… unclear), now a number of images per set.
- **What should I measure first?** The funnel measured by the twin on the student's sample (hybrid mode, no files):
  survey with the integrating camera in natural mode, natural-mode spectrum of a 1 mm region, WFM fit of the
  strongest edge; and WFM from the start for the beam time of steps 1 + 2. The chopper mode of the estimator includes
  "Natural, integrating camera" (`detector="camera"` in the configuration: `proposal_coach.odin_detector`), in place of
  the white beam (removed 2026-11-30). Rates of the twin (2 MW, pinhole 30 mm, iron plate): per 110 µm pixel the camera
  in natural mode gives 12 times the useful neutrons of WFM δ = 0.30 (the white beam gave 26), the natural mode 10
  times WFM in 3–5 Å.
- **Validation** (`python ../test_proposal_coach.py validate`, iron plate, 2 MW, pinhole 30 mm; counting time given by
  the coach for 3 % per 110 µm pixel; noise measured over 2916 pixels of the middle of the plate): WFM histogram
  mode 88 s: predicted 3.00 %, measured 2.95 ± 0.04 %; natural 7 s: 3.00 / 3.07 ± 0.04 %; white beam, camera 3 s:
  3.19 / 3.17 ± 0.04 % (before 2026-11-30); natural mode, camera 7 s: predicted 3.01 %, measured 3.07 ± 0.04 % (2026-11-30); event mode (NeXus path of NICOS) WFM 60 s: 3.64 / 3.61 ± 0.05 %. Edge (110) of α-iron in a
  0.99 mm region, 30 repeated counts each fitted: WFM 600 s: σ predicted 1.90·10⁻⁴, measured (1.68 ± 0.22)·10⁻⁴
  (mean offset +1.2·10⁻⁴: the fit's template is sampled at the bin centers, the twin integrates the bins; it cancels
  in a strain, which is a difference of edges); natural mode 60 s: predicted 7.1·10⁻⁴, measured (6.0 ± 0.8)·10⁻⁴ (mean offset +7·10⁻⁴, about one σ: same remark). The coach is thus right, or 10–15 % pessimistic, for the edges. Cross-check: the open beam of the coach in the
  white beam, 890 counts/s per 110 µm pixel at 2 MW, as measured on the pages (894); natural mode, camera: 430
  counts/s (pages: 431).
