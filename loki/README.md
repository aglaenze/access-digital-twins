# Digital twin of LoKI (small-angle neutron scattering, ESS)

*Started 2026-11-03.* LoKI measures small-angle neutron scattering (SANS) by time of flight: the size, shape and
arrangement of objects from ~1 to ~100 nm (particles, pores, polymers, membranes). This folder is the start of its
digital twin, built like the ODIN twin (`../odin/`), from the official McStas model of LoKI and from the French LoKI
notebook series of this project, where every step of the simulation and of the reduction is explained and validated.
**The McStas model of LoKI is the official one of ESS**: https://git.esss.dk/dmsc-instrumentmodels/LOKI
(`instr/LOKI_main.instr`; commit `00fc29c7` in the container), not written here.

**Status (2026-11-05): NeXus event files in the format of the real LoKI, reduced with the ESS software (`esssans`),
analyzed with `sasmodels` (the engine of SasView).** Three collimations, two detector distances, pulse skipping
(below); three samples: `silica_spheres` (in D₂O), `d2o` (the solvent, background) and `empty_beam` (transmission
reference). Driven from Python, from the console (`twin_server.py --instrument loki` + `twin_console.py`) or from
NICOS (`../nicos/start_nicos.py --instrument loki`, ESS GUI and device names `heavy_shutter`, `fast_shutter`,
`sample_holder`); data analyzed in `LoKI_analysis.ipynb`; exercise of the catalogue in `exercises/silica_spheres/`, given in modules
(`experiments/nanoparticle_size/`, since 2026-12-04 the only version).
Not yet: empty cell measured separately, dark, a movable transmission monitor, the resolution function for the fits.

## NeXus files and the ESS reduction (2026-11-05)

**The file** (`loki_nexus.py`): the template is a real file written by the ESS file writer at LoKI (April 2026, five
pulses), distributed by ESS with esssans (`ess.loki.data.loki_coda_file()`, downloaded once). Its whole structure is
kept (9 detector banks with their real geometry, 2.8 million pixels in 4 layers of tubes of 7 straws, 5 monitors,
choppers, motors, logs); the twin replaces the events and the settings, removes the users of the template, and adds
`entry/twin` (the true sample, the fraction of neutrons written). Each neutron scattered by the sample (McStas) flies
in a straight line to the first bank it meets (beam stop: absorbed); in that bank it is detected in one of the
overlapping sub-detectors (a layer and a straw position, drawn at random), in the pixel closest to its point of
impact, so that each pixel receives neutrons in proportion to its solid angle, as the ESS reduction assumes.
`event_time_offset` = arrival time after its pulse, `event_time_zero` = pulse times (14 Hz). Monitors: m1 (incident,
8.4 m before the sample) and m3 (transmission, 0.2 m after it), efficiency 10⁻³, from the McStas beam at the sample.
**Volume**: LoKI counts millions of neutrons per second (4·10⁹ in 10 min for the silica spheres): a file holds at most
10⁷ detector events and 2·10⁶ per monitor, a random sample at the same rate for detectors and monitors
(`entry/twin/event_sampling`, 0.1 % for the easy case), so that absolute intensities and transmissions are unchanged.
**Precision floor (measured 2026-12-04)**: the error bars of the twin do not shrink with counts longer than a few
seconds. Two reasons: (1) the file holds a fixed number of events (silica, 3 m: 5·10⁶ events whatever the time; the
monitor cap of 2·10⁶ sets the sampling, 1/450 at 300 s), so the noise of the file is that of a ~1 s count; (2) more
fundamentally, the McStas simulation follows 1.3·10⁷ neutron paths with uneven weights: about 2·10⁴ effective paths
per Q bin, i.e. a fixed noise of 0.7 % per Q bin (1.3 % at Q = 0.003 Å⁻¹), while the real LoKI detects 700 to
1.4·10⁵ neutrons per second in each of these bins. A better event sampling alone (Poisson counts per path, stratified
draw, variances scaled by the sampling) would make the bars ∝ 1/√t but far smaller than the scatter of the points
(the 0.7 % of the simulation): not done. Removing the floor at 300 s would need 50 to 500 times more McStas paths.
Consequence: sphere fits give σR ≈ 0.08 Å at 40, 75 and 300 s alike; the pages say so (nanoparticle_size m1, m6).
About 140 MB and 1 min per measurement.

**The reduction** (`loki_reduction.py`): `ess.loki.LokiWorkflow`, unmodified, with the parameters of the ESS notebook
"loki-reduction-ess", on each bank. What the twin provides, as the instrument team does at ESS:
- the time → λ **lookup table** of each configuration, built by essreduce (`make_wavelength_lut_from_simulation`)
  from the McStas beam at the sample (`<run root>/loki/lookup_tables/`);
- the **masks** (pixel ids): pixels behind the beam stop or a closer bank, seen from the center and the corners of
  the beam, plus a margin of 0.6 tube pitch around them and along the bank edges (a pixel collects a band one tube
  pitch wide);
- the **direct-beam function** D(λ) of each bank: the calibration that makes I(Q) absolute, measured as at ESS with a
  standard of known cross-section: the twin measures its D₂O (flat, 0.05 cm⁻¹ sr⁻¹) and an empty beam for one hour
  in the configuration, once (`<run root>/loki/calibration/`). It corrects what the geometry alone does not know: the
  layers and straws overlap as seen from the sample, so the solid angle summed over the pixels is about ten times the
  true one (D ≈ 0.08–0.1 times the plain monitor ratio).
- the **flat field** of the pixels (`flat_field`, 2026-11-05): their efficiency relative to their bank, from the same
  D₂O calibration run (a flat scatterer, as at a real SANS instrument: counts / solid angle), in cells of one tube ×
  32 pixels along it (layers and straws together, a few thousand counts each), normalized to the median cell. It
  enters esssans by replacing its solid-angle provider (`SolidAngle` × efficiency; the ESS code is unchanged). It
  removes the deviations at the edges of the middle and front banks (pixels that receive more or fewer neutrons than
  their solid angle says, overlapping layers and straws). D(λ) is calibrated after it.
Then `red.reduce(sample, background=solvent, empty_beam=empty)` gives I(Q) per bank, background subtracted;
`red.combine` merges the banks into rear / middle / front and divides by the thickness (cm⁻¹ sr⁻¹).

**Validation** (3 m / 5 m, 10 min each, 2026-11-05, with the flat field; the D₂O tested is a measurement
independent of the calibration): D₂O reduced alone flat within ±3 % on all banks except their first and last Q bin
(−16 to +10 %), and −20 to −35 % at the lowest Q of the rear bank (< 0.011 Å⁻¹, next to the beam-stop mask); without
the flat field the middle and front banks deviated by up to +20 % / −12 % at their edges. Silica spheres minus D₂O,
all banks: **Rg = 38.6 ± 1.2 Å (exact 38.7), I(0) = 4.20 ± 0.08 cm⁻¹ (exact 4.37), sasmodels sphere:
R = 49.1 ± 0.1 Å (50), φ = 1.00 % (1 %), χ²/n = 0.6** (rerun 2026-11-12, after the fix below). With the quartz cell (2026-11-16: the liquid between two windows of fused quartz, 1.25 mm each, as the same removal spread over the liquid, transmission 0.94; sample_library.CELL_WINDOWS_MM): Rg = 38.1 ± 1.2 Å, I(0) = 4.18 ± 0.07 cm⁻¹, R = 49.2 ± 0.1 Å, φ = 1.006 %, χ²/n = 0.6: unchanged within the errors (the cell is in the sample and in the solvent measurements, and the transmission divides it out). A sample `empty_cell` (the cell alone) is available. Two pitfalls met on the way (2026-11-05): a too small coverage tolerance let neutrons through the middle
banks (+25 % at the edges of the rear bank), and looking the pixels up along the direction from the sample center smeared the counts by the beam size next to the beam stop.
A third, found 2026-11-12 with the LoKI notebook series (kinetics at 8 m / 10 m): the sample component drew the
scattering angle from 0.05° up, so the neutrons scattered below 0.05° were missing; with the rear detector at 10 m the
beam divergence brings them onto the pixels around the beam stop, where I(Q) of a sample that scatters strongly at
small Q came out 10–20 % too low. The smallest angle is now 0.005° (`tth_min` of `loki_mcstas.back`); all cached
sample runs were deleted and recomputed.

## Easy test case: dilute silica spheres

```
python easy_case.py
```
Silica spheres of radius R = 50 Å, 1 % in volume in D₂O, 1 mm thick; 3 m collimation (rear detector at 5 m);
10 min of measurement. Their scattering is known exactly (`loki_samples.silica_spheres`):
dΣ/dΩ = φ V Δρ² P(Q) + background, I(0) = 4.37 cm⁻¹, minima of P(Q) at 0.090 and 0.155 Å⁻¹.

![Easy case](figures/easy_case.png)

Since 2026-11-05 the easy case measures, as a real SANS experiment, an empty beam (60 s), the solvent and the sample
(10 min each), writes NeXus event files and reduces them with esssans (§ NeXus files); results above. The first run
takes ~10 min (McStas simulations of the two samples, calibration of the configuration, then cached), the next ones
~4 min. Before (2026-11-04, the twin's own reduction to I(Q)): Rg = 39.4 ± 0.2 Å, I(0) = 4.31 cm⁻¹.

## Configurations

What can be changed, as on the instrument (devices of `VirtualLoki`, same names in NICOS):

| Device | Values | Effect |
|---|---|---|
| `collimation` | `3m`, `5m`, `8m` | upstream part of the official model; longer: smaller divergence (lower Q, better resolution), less flux. Source / sample apertures 30/10 mm (3 m), 20/10 mm (5 m, 8 m); band 3–11.5 Å (3 m, 5 m), 3–10 Å (8 m) |
| `pulse_skipping` | `off`, `on` | `on`: choppers at 7 Hz, one source pulse in two, band 3–21.4 Å (3 m collimation only) |
| `detector_distance` | 5, 10 m | rear detector bank (the middle and front banks do not move); farther: lower Q |

The configurations are those of the LoKI notebook series (notebooks 01–03), where the upstream parts were computed and
checked; the pulse-skipping upstream part was computed for the twin (10⁹ neutrons). Each is a precomputed upstream
part (release asset, `../container/fetch_fronts.py --instrument loki`); a combination that does not exist is refused
with the list of the available ones.

**Read-only values** (`VirtualLoki.readings()`, NICOS devices of the setup `choppers`): speed of the two chopper pairs
of the model, bandwidth chopper `ch1` (6.5 m from the source) and frame-overlap chopper `ch2` (15.21 m), 14 Hz or 7 Hz,
and the opening delay of each disc (`ch1a_delay`, `ch1b_delay`, ...), computed from the wavelength band with the
formulas of the model (`includes/loki_functions.c`; checked against the values printed by the compiled model, to the
μs, for 3 m / 3–11.5 Å, 8 m / 3–10 Å and pulse skipping / 3–21.4 Å); `wavelength_band`.

**Pulse skipping in the twin**: the arrival times are unwrapped with a period of 2/14 s, and the count rates are
halved (McStas simulates one pulse, which the choppers let through, with weights in neutrons per second as if every
pulse came; I(Q) is a ratio and does not change, but the counting noise of a t-second measurement does).

**Validation of the configurations** (2026-11-04, with the twin's own reduction, before the NeXus files; silica
spheres of the easy case, 10 min, Guinier fit Q Rg < 1.3 on all banks; exact Rg = 38.7 Å, I(0) = 4.373 cm⁻¹):

| Collimation / detector | Rear bank Q range [Å⁻¹] | Rg [Å] | I(0) [cm⁻¹] | Level / exact (Guinier region) |
|---|---|---|---|---|
| 3 m / 5 m | 0.0115–0.258 | 39.4 ± 0.2 | 4.311 | 0.984 |
| 3 m / 10 m (now refused: frame overlap) | 0.0078–0.184 | 39.2 ± 0.2 | 4.178 | 0.956 |
| 5 m / 5 m | 0.0115–0.258 | 40.1 ± 0.2 | 4.396 | 0.994 |
| 5 m / 10 m (now refused: frame overlap) | 0.0078–0.184 | 39.3 ± 0.2 | 4.222 | 0.965 |
| 8 m / 10 m | 0.0082–0.184 | 39.9 ± 0.2 | 4.374 | 0.992 |
| 8 m / 5 m | 0.0120–0.258 | 39.8 ± 0.2 | 4.380 | 0.993 |
| 3 m, pulse skipping / 5 m | 0.0106–0.258 | 39.9 ± 0.2 | 4.357 | 0.987 |
| 3 m, pulse skipping / 10 m (now refused: frame overlap) | 0.0075–0.176 | 39.1 ± 0.2 | 4.285 | 0.981 |

All within 5 % of the exact values. (Since the files are reduced by esssans, the curves start lower, at the first
bins next to the beam stop, with large error bars: 0.0057 Å⁻¹ with 3 m / 5 m and 0.0032 Å⁻¹ with 8 m / 10 m, silica
batch A, 2026-12-04; the 8 m beam has 12.5 times fewer neutrons from the sample.) Pulse skipping, checked neutron by neutron: the wavelength rebuilt from the
arrival time (period 2/14 s) differs from the true one by +3 % (median), as without pulse skipping (+4 %: the long
ESS pulse, the reduction assumes the mean emission time), with no frame error; the incident flux is halved
(7.8·10⁸ → 4.0·10⁸ n/s on the sample, 3 m). The longest wavelengths are few, so the rear bank gains little at low Q
(0.0106 instead of 0.0115 Å⁻¹ at 5 m); the gain is a wider Q range in one setting (front bank from 0.136 Å⁻¹). Rg comes out 1–4 % too large in every configuration (resolution, not corrected).
**Frame overlap** (explained 2026-11-04): with the band 3–11.5 Å and the rear detector at 10 m, the neutrons of one
pulse reach the detector over 82 ms (fastest 3 Å to slowest 11.5 Å, pulse length included), more than the 71.4 ms
between two pulses: the slowest neutrons of a pulse arrive with the fastest of the next one, and get a wrong wavelength
(checked neutron by neutron: 1.9 % of the rear-bank neutrons with an error above 30 %), hence the 4 % low level. With
pulse skipping (3–21.4 Å, 142.9 ms between pulses used) the same happens at 10 m (166 ms; 0.3 %). This is why the 8 m
configuration uses 3–10 Å (69 ms at 10 m). On the instrument the band is chosen with the detector distance; the twin
now refuses a setting with frame overlap (`VirtualLoki.move`, computed from the band, the distance and the period),
with the explanation. Allowed: 3 m / 5 m, 5 m / 5 m, 8 m / 5 m, 8 m / 10 m, 3 m pulse skipping / 5 m. Computing time: < 30 s for a
configuration already simulated, ~1 min for a new one; peak memory 4.4–5.6 GB (8 MPI processes).

## How it works

| Step | Where | What |
|---|---|---|
| Upstream part | `loki_mcstas.front` | official `LOKI_main.instr` cut just before the sample, MCPL file of the neutrons at the sample (computed once per configuration: ~15 min for 10⁹ neutrons on 8 cores, ~1.4 GB RAM per process) |
| Sample | `loki_mcstas.back`, `components/SANS_Iq_table.comp` | McStas downstream part: the sample scatters with a tabulated dΣ/dΩ(Q) in absolute units; scattered neutrons to an MCPL file, transmitted beam to wavelength monitors |
| Detector | `loki_mcstas.Detector` (live image), `loki_nexus.RealDetector` (files) | the 9 banks: panels of the official model for the live image; real pixels of LoKI for the NeXus files; straight lines from the sample, beam stop |
| Time of flight | `loki_mcstas.events` | arrival time modulo the source period (2/14 s with pulse skipping), frames unwrapped, λ = h t / (m L), Q = 4π sin θ / λ |
| File | `loki_nexus` | NeXus event file of the real LoKI's format (events of the 9 banks and of the monitors m1, m3, settings) |
| Reduction | `loki_reduction` (esssans) | I(Q) in absolute units per bank, solvent subtracted; lookup table, masks, direct-beam calibration provided by the twin |
| Analysis | `loki_analysis` | Guinier fit, sphere model of sasmodels (scale = volume fraction) |
| Instrument | `virtual_loki.VirtualLoki` | devices (`heavy_shutter`, `shutter`, `collimation`, `pulse_skipping`, `detector_distance`, `sample`), `move`, `count(t)` → NeXus file, live image of the rear panel, logbook `log.jsonl`; same interface as `VirtualOdin`, so the twin server and NICOS drive it |
| Source power | `VirtualLoki.power_mw`, `source_power.py` | 2 MW by default (the McStas weights are for 2 MW: rates × power/2), or 5 MW: read-only for the student, as at ESS (set by the teacher for a class, else on the beam status screen of the app; read at each measurement): detector and monitor rates scale together (`power_factor()`), so I(Q) is unchanged; written in `entry/twin/source_power_mw`. Like a longer count: the file still holds at most MAX_EVENTS events (a smaller `event_sampling`). In NICOS: `source_power`, read-only |

## Files

| File | Role |
|---|---|
| `loki_paths.py` | paths: official model `LOKI_REPO` (default `~/McStas_runs/LOKI`), results `<TWIN_RUN_ROOT>/loki/` |
| `loki_mcstas.py` | McStas engine (English copy of the engine of the LoKI notebook series, same physics) |
| `loki_samples.py` | samples (dΣ/dΩ in cm⁻¹ sr⁻¹): `silica_spheres`, `d2o`, `empty_beam` |
| `virtual_loki.py` | the virtual instrument (`VirtualLoki`) |
| `loki_nexus.py` | NeXus event files from the real LoKI template; real pixel geometry, masks |
| `loki_reduction.py` | reduction with esssans: lookup tables, masks, direct-beam calibration, `reduce`, `combine` |
| `loki_analysis.py` | Guinier, sasmodels sphere fit (used by the web page) |
| `loki_exercises.py` | automatic checks of a result against the true sample (`check_guinier`, `check_sphere`) |
| `exercises/silica_spheres/` | exercise of the catalogue: `exercise.yml` (modules only) and the beamtime sheet (`beamtime.md`, the NNSP proposal) |
| `experiments/nanoparticle_size/` | the exercise in modules (`../experiments/README.md`): measure, reduce, Guinier, sphere model and the builders, verdict with the 8 m configuration and the banks, the game |
| `exercises/free_beamtime/` | the free beamtime: page (Voila) and starter notebook (`../../gen_free_beamtime.py`, from `LoKI_starter_source.ipynb`, `gen_starter_source.py`) |
| `easy_case.py` | the test case above and its figure |
| `gen_analysis_notebook.py` → `LoKI_analysis.ipynb` | analysis notebook (JupyterLab): logbook (kind of each file), inside a NeXus file, reduction with esssans (9 banks, solvent subtracted, transmission), Guinier fit, sasmodels sphere fit (R, φ); on any session or proposal folder |
| `components/SANS_Iq_table.comp` | McStas sample component (isotropic SANS from a table, absolute units) |

## Installation

Same environment as the ODIN twin, plus the official LoKI model:
```
git clone https://git.esss.dk/dmsc-instrumentmodels/LOKI.git ~/McStas_runs/LOKI
```
The upstream part of the 3 m configuration (`front/col3m_src30mm_sam10mm_lam3-11.5_skip0_N1e+09/`, 54 MB) is
downloaded from the release of this repository (`python ../container/fetch_fronts.py --instrument loki`, asset
`loki_front_...tar`); otherwise it is computed by `loki_mcstas.front()` on first use (~15 min on 8 cores). With the
upstream part present, the official model is not needed to measure.

**Container**: the image contains the official model (fixed commit, `LOKI_REPO=~/loki_model`) and downloads the
upstream part at start. Checked on 2026-11-04 from an empty results folder, without the official model, 4 MPI
processes: the easy case takes 2 min (compilation + downstream part), Rg = 39.3 ± 0.2 Å, I(0) = 4.33 cm⁻¹, peak memory
5.6 GB. The smoke test of the container runs it at every push. Number of McStas processes: variable `TWIN_MPI`
(default 8).

## Next steps
1. Done on 2026-11-05: event files in the ESS NeXus format of LoKI, reduced with `esssans`; solvent and empty beam.
2. A complete SANS session: empty cell measured separately, dark, a movable transmission monitor, flat field per
   pixel (removes the bank-edge deviations), the resolution for the fits (sasmodels `dq`); the samples of the
   notebook series (Nafion membrane, catalyst layer, porous electrode).
3. Done on 2026-11-04: collimations 5 m and 8 m, rear detector at 5 or 10 m, pulse skipping (§ Configurations).
   The 4 % low level with a short collimation and the detector at 10 m was frame overlap: refused since.
4. Done on 2026-11-04: twin server, console and NICOS (`../nicos/nicos_twin/loki/`, ESS GUI of LoKI), analysis
   notebook, container image, live data with Kafka and just-bin-it (rear panel, sample of the neutrons;
   `../nicos/README.md`, "Live data"), web page (since 2026-12-04: the modules of `experiments/nanoparticle_size/`).

## Proposal coach (beam time estimator and strategy advisor)
*2026-11-27.* `../proposal_coach.py` (`LokiPlanner`, `LokiEstimator`, `LokiStrategy`), in the free beamtime starter
notebook (section "Plan your beamtime", `../gen_free_beamtime.py`). **How long would this take at ESS?**: sample and
background (library or the student's), setting (the five allowed by the twin), Q range, Q bins per decade, the
uncertainty wanted in the median or in every Q bin, samples, backgrounds and their time, power. The rates are those of
the McStas simulation of the sample in the twin (`VirtualLoki.simulate`, then `loki_mcstas.reduce`: neutrons per
second in each Q bin and bank, masks included, normalized as the twin's reduction does), cached in
`<TWIN_RUN_ROOT>/loki/proposal_coach/`; Poisson statistics, background subtracted, banks merged by inverse variance.
Overheads (`LOKI_OVERHEADS`, including a shortest practical measurement of 60 s and, since 2026-11-27, a beam
availability of 90 %: a row "beam interruptions" = sum / 0.9 − sum, the ESS accelerator requirement being > 95 %)
are assumptions, editable in the page. Same plan, shifts, proposal sentence and saved `proposal_plan.md` as for ODIN. **What should I measure
first?**: 3 m / 5 m survey against 8 m / 10 m for the same time (and then for its own time), from the same rates,
the noise drawn from Poisson statistics. **Validation** (`python ../test_proposal_coach.py validate_loki 60`,
silica spheres and D₂O, 3 m / 5 m, 2 MW, 60 s, files reduced with esssans, banks merged): the rear-bank count rate of
the coach (1.13·10⁶ n/s, visible pixels) and of the NeXus file (1.18·10⁶ n/s, all pixels, event sampling divided out)
agree; I(Q) esssans / coach model 1.04 (rear), 1.30 (middle), 2.3 (front, one bin). The **error bars of esssans** are
larger than the counting statistics of the scattered neutrons (the coach), event sampling of the file accounted for:
median ratio 4.7 (rear), 2.6 (middle); the same at 1 s (no sampling of the detector: 5.7, 2.9). They carry the noise of
the normalization (monitors with 10⁻³ efficiency, direct beam), broadcast with `UncertaintyBroadcastMode.upper_bound`
(a safe upper bound). The coach gives the usual proposal estimate (counting statistics) and says so in the page;
a student who needs the esssans error bars must count ~10–20 times longer. To look into: which normalization term
dominates (a longer empty beam? the monitor efficiency of the twin?).
