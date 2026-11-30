# How the twins use the ESS software

*Written 2026-11-30, after questions from DMSC (ESS) on how the twins fit with the existing ESS software.*

**In one sentence:** the twin replaces only the **hardware** (neutron source, choppers, sample, detectors, motors). From
the detector readout and the EPICS process variables (PVs) onward, the data go through the **ESS software itself**,
built from its public sources and run as at ESS. Only one line of one program is changed, to fix a bug we reported.

Each layer has its own README with the details, the problems met and how they were solved:

| Layer | README |
|---|---|
| Instrument control (NICOS) | [nicos/README.md](nicos/README.md) |
| Kafka broker, detector stream, device values | [kafka/README.md](kafka/README.md) |
| Event Formation Unit (EFU) | [efu/README.md](efu/README.md) |
| EPICS soft IOC and ESS forwarder | [epics/README.md](epics/README.md) |
| ESS file-writer (kafka-to-nexus) | [filewriter/README.md](filewriter/README.md) |
| Live data reduction (esslivedata) | [livedata/README.md](livedata/README.md) |
| ODIN twin (physics, NeXus files, reduction with essimaging) | [odin/README.md](odin/README.md) |
| LoKI twin (physics, NeXus files, reduction with esssans) | [loki/README.md](loki/README.md) |
| Container image (where everything is installed and tested) | [container/README.md](container/README.md) |

## 1. The ESS software, as used

| ESS software | Version used | Modified? | What the twin adds around it |
|---|---|---|---|
| **NICOS**, the ESS fork ([`ess-dmsc/nicos`](https://github.com/ess-dmsc/nicos), mirror of the ESS GitLab; since 2026-11-30, before: the NICOS of MLZ) | commit `dc46376` (3.11.6.rc1) | **no** | the package `nicos_twin`, one folder per instrument, built like `nicos_ess/<instrument>`: the GUI configuration of ESS copied unchanged, `EssExperiment`, the commands `nexusfile_open`..., ODIN's setup `livedata`. Its devices send their orders to the twin over HTTP (except the EPICS motors, below). `nicos_twin/gui.py` subclasses the ESS window (kept within small screens; a test mode). `TwinSample` reads samples saved by the older twin. `TwinJustBinItDetector` subclasses the ESS just-bin-it device with an explicit time window |
| **Event Formation Unit** (`ess-dmsc/event-formation-unit`, programs `timepix3` and `loki`) | `master`, commit written in the image (`/opt/efu/EFU_VERSION`) | **yes: one line**, a bug fix ([issue #852](https://github.com/ess-dmsc/event-formation-unit/issues/852)); `EFU_PATCH=0` builds it unchanged | the raw readout of the detectors over UDP (Timepix3 pixel and TDC words, EVR packets; CAEN readouts of the LoKI tubes), coded from the EFU's sources. Our own configuration files: the ones used at ESS are not public |
| **EPICS forwarder** (`ess-dmsc/forwarder`) | release 2.2.1, run from its source tree as at ESS | no | a soft IOC (p4p, pvAccess) that serves the twin's devices under the real PV names |
| **File-writer** (`ess-dmsc/kafka-to-nexus`) | commit `b6722d0d`, built from its sources with the Conan configuration of ECDC | no | its template and start command made from a real ESS file of the instrument; the start/stop commands sent as NICOS does |
| **just-bin-it** (`ess-dmsc/just-bin-it`) | commit `fe32c7e` | no | nothing: NICOS's ESS devices drive it |
| **esslivedata** (`scipp/esslivedata`) | release 26.11.0, own environment | no | its backend services and dashboard run on the production topic names |
| **essimaging, esssans, essreduce** (scipp) | essimaging 26.10.1, esssans 26.10.0, essreduce 26.10.1 | no | the workflows are used through their public API. Where a file of the file-writer holds several values of a setting during one job, we replace one *provider* by one that takes the last value (choppers: `odin_reduction._settled_choppers`; LoKI detector carriage: `loki_reduction.settled_transform`) |
| **Streaming schemas** (`ess-streaming-data-types`) | from PyPI | no | ev44 (neutrons), f144 (device values), pl72/6s4t (file-writer start/stop) |
| **McStas instrument models** (DMSC: ODIN `ea4fc94`, LoKI `00fc29c`) | official repositories | no (the sample and detector parts are added by the twin, outside the model) | the upstream part (source, guides, choppers) is simulated once per chopper mode and kept as MCPL files |

**Note on NICOS (2026-11-30).** ESS does not run the NICOS of MLZ but its fork, "NICOS (ESS fork)"
([github.com/ess-dmsc/nicos](https://github.com/ess-dmsc/nicos), a mirror of the ESS GitLab), with a separate history,
and the twin now runs it too. What changed for the twin:

* the GUI is the one of the fork (dashboard, tabs Samples, Live Data Panel, Choppers...), from its `guiconfig.py`;
* the data go to `<instrument>/<proposal>/raw`, without the year folder of the MLZ version (older folders are moved
  once, `user_office.migrate_year_folders`);
* ODIN reads esslivedata as at ESS: its setup `livedata` (`LiveDataCollector` and the channel `timepix3_image`)
  replaces just-bin-it when the live reduction runs; LoKI keeps just-bin-it, as at ESS;
* the requirements of the fork name the internal package index of ESS (not reachable from outside): the same pinned
  versions are installed from PyPI (on Windows the pinned Qt build is not on PyPI: the installed PyQt5 is kept);
* still to adopt: the fuller ODIN setups of the fork (chopper systems, beam monitors, Orca camera, Timepix, shutter)
  where the twin has the device.

All versions are fixed in [container/Containerfile](container/Containerfile) and
[container/environment-mcstas.yml](container/environment-mcstas.yml).

## 2. The data chain

```mermaid
flowchart LR
  subgraph twin["The twin (replaces the hardware)"]
    phys["McStas upstream part (once)<br/>+ sample and detector<br/>(hybrid model or McStas)"]
    ioc["soft IOC<br/>(real PV names)"]
    rd["detector readout<br/>(Timepix3 words, CAEN readouts)"]
  end
  subgraph ess["ESS software (unchanged)"]
    nicos["NICOS<br/>(nicos_ess + nicos_twin)"]
    efu["EFU"]
    fwd["forwarder"]
    k[("Kafka")]
    fw["file-writer<br/>(kafka-to-nexus)"]
    jbi["just-bin-it"]
    ld["esslivedata"]
    red["essimaging / esssans"]
  end
  nicos -- "move, count (HTTP)" --> phys
  nicos -- "EpicsMotor (pvAccess)" --> ioc
  phys --> rd -- UDP --> efu -- ev44 --> k
  ioc --> fwd -- f144 --> k
  nicos -- "pl72 / 6s4t" --> k
  k --> fw --> nxs[("NeXus file<br/>proposal/raw")] --> red
  k --> jbi --> nicos
  k --> ld
```

* `python nicos/start_nicos.py --instrument odin --ess` starts the whole ESS chain (Kafka, EPICS and the forwarder,
  the EFU, the file-writer, and the live display of the instrument: esslivedata read by NICOS for ODIN, just-bin-it
  for LoKI, as at ESS). Each layer can also be started alone (`--live`, `--livedata`, `--filewriter`, `--epics`,
  `--efu`). The control room of the app runs with `--ess`.
* The file-writer and the EFU are Linux x86-64 programs: they run in the container image, never on a student's Windows
  or Apple computer. Where they are missing, the twin writes the NeXus file itself, in the same format, and publishes
  its neutrons to Kafka without the EFU.
* The twin also keeps its own file of each count (`<proposal>/.twin`), and NICOS prints the comparison with the
  file-writer's file ("same data"). The truths about the samples are never in a data file.

## 3. Live data: one computation per count, replayed in real time

There are not several McStas runs during a count, and nothing is shown before the neutrons exist: the twin first
makes the list of every neutron of the measurement, then plays it back. For `count(t=10)` (ODIN, hybrid model, the
default):

1. **Once for all** (per chopper mode, long before any count): the upstream part of the instrument (source, guides,
   choppers, up to the pinhole) is simulated with the official McStas model and kept as MCPL files (10⁸ to 10¹⁰
   neutrons), with the wavelength and arrival time of each.
2. **At each count, before any neutron is sent** (NICOS "prepare", a few seconds): the twin draws **the individual
   neutrons of the 10 s**. Their spectrum and times come from the McStas neutrons of step 1; what happens between the
   pinhole and the camera is computed with formulas instead of a second McStas run (`odin/odin_hybrid.py`): the
   fraction that reaches the field of view and its shape (both fitted once on a full McStas simulation), and the
   transmission of the sample, exp(−Σ·L), with the cross sections of NCrystal and the path through each part of the
   sample. The number of neutrons follows Poisson statistics; each neutron gets a pixel, an arrival time and its
   source pulse. This list is written at once to the twin's own NeXus file. (In `--mode mcstas`, the part after the
   pinhole is a real McStas run instead, cached per configuration.)
3. **Then, from NICOS "start"**: the same neutrons are sent pulse by pulse, **14 pulses per second, in real time**,
   as ev44 messages (or as raw readout to the EFU). just-bin-it, esslivedata and the ESS file-writer all read this
   stream: NICOS shows the image filling up during the 10 s, and the file-writer writes the official file from it.
   The twin's own file and the file-writer's file therefore hold the same neutrons, and NICOS checks it ("same data").

So the "live" data are the real-time replay of a measurement already computed: the physics cannot change during a
count. After each count the twin keeps sending 1.5 to 2 s of empty pulses, as a real detector streams all the time:
just-bin-it and esslivedata close a time window only when a later pulse arrives.

### When a setting changes in NICOS

(A question from DMSC, 2026-11-30: "if a user then adjusts something in NICOS, does it know a new MCPL file needs to
be done?") Yes. The replay is per count, not per session: each `count()` is computed with the settings in force when
it starts, and what must be simulated again is found from those settings (`odin/odin_virtual.py`). There are three
levels:

| What changes | What the twin does | Time |
|---|---|---|
| Chopper mode or WFM disc separation | Each mode has its own upstream MCPL file (table `FRONTS`), computed once in advance: switching mode switches file. A mode without a precomputed file is refused by the twin, with the list of the available ones. Upstream files are never computed during a session | 10–40 min each, in advance |
| Pinhole, diffuser, measuring position, camera lens (and the sample itself in `--mode mcstas`) | A new configuration: the part after the pinhole is simulated with McStas from the upstream MCPL file (the open beam, from which the hybrid model is fitted; in `--mode mcstas`, the full measurement). Done once and cached on disk under a name built from the settings, so coming back to a setting costs nothing | 1–2 min the first time |
| Sample, its position and rotation, load of the frame, battery cycle time, counting time, source power | Computed at each count, in the hybrid model (transmission along each path through the sample, NCrystal cross sections, Poisson statistics) | a few seconds |

A setting cannot change during a count: as on the instrument, NICOS moves the devices between counts. The interface
between NICOS and the physics is small (HTTP orders to `twin_server.py`: move, count, status), so how the McStas side
works can improve without changing NICOS: for example simulating on demand on a cluster, or a machine-learned source
model in place of the upstream MCPL files, as the DMSC tools improve.

## 4. ev44 and frame wrapping

An **ev44** message carries one source pulse: `reference_time` (time of the pulse, ns), and for each neutron
`time_of_flight` (ns after that pulse, whole nanoseconds, int32) and `pixel_id`. In the NeXus file these become
`event_time_zero` and `event_time_offset`.

**Wrapping.** A detector cannot know which pulse emitted a neutron: it stamps each neutron with the **last pulse
before its arrival**, so `event_time_offset` always lies between 0 and 71.4 ms (1/14 s). On ODIN (60.5 m from the
source to the sample) a neutron slower than 4.7 Å arrives after the next pulse: it is recorded with that pulse and a
"wrapped" time. With the band-pass choppers at 7 Hz (one pulse in two), a frame spans two pulses. The reduction must
**unwrap**: find the pulse that emitted each neutron, then its wavelength. This needs the chopper settings and knowing
which of the two pulses is the useful one.

**What the twin does** (`odin/odin_nexus.py`, `write_nexus`):

* McStas gives the time since the emitting pulse. The twin adds the time of that pulse, then **wraps the time itself**,
  as a real detector: each neutron gets the last pulse before its arrival. The files and the ev44 messages hold
  wrapped data, like real ones.
* The unwrapping is done by the ESS software, unchanged: `ess.reduce.unwrap` in essimaging and esssans, with a time →
  wavelength lookup table computed from a simulation of the source pulse and the choppers (package `tof`). The same
  table is used for the sample and the open beam, so its Monte Carlo noise cancels in the ratio.
* Times are written in whole nanoseconds, as in ev44. Before, the twin wrote decimals, and the file-writer's files then
  differed by up to 0.5 ns (up to 7·10⁻⁸ Å in wavelength).

**Found on the way:**

* **EFU** ([issue #852](https://github.com/ess-dmsc/event-formation-unit/issues/852)): at each new pulse, the timepix3
  module changed the `reference_time` of the ev44 message being filled without first sending the neutrons already in
  it. The last neutrons of a pulse then left with the time of the next pulse: in the test, 4007 neutrons of pulse 0
  and 2462 of pulse 1. Fixed in our build by calling `EV44Serializer::checkAndSetReferenceTime()`.
* **essimaging**: its default ("analytical") time → wavelength table assumes neutrons emitted uniformly over the 5 ms
  of the source pulse (mean 2.5 ms). The McStas source emits on average at 1.7 to 1.8 ms, so without wavelength frame
  multiplication (WFM) the wavelengths come out 0.049 Å too small. The table from a simulation of the pulse gives
  −0.0006 Å; with WFM both agree. The twin uses the simulation table. The same bias should appear on real data: to
  report to the scipp team.

LoKI: the same, with a period of 2/14 s in pulse-skipping mode ([loki/README.md](loki/README.md)).

## 5. The EPICS layer

At ESS every device is an EPICS PV, served by an IOC. With `--epics` ([epics/README.md](epics/README.md)):

* A **soft IOC** (`epics/ioc.py`, p4p, pvAccess only, on 127.0.0.1) serves **every device written in the real ESS
  NeXus file** of the instrument, under its **real PV name**: 365 PVs for ODIN. Their values are the twin's settings,
  read every 0.5 s.
* The **ESS forwarder** relays them to Kafka (f144), on the topics of the real file; the file-writer writes them.
* The **sample-stage motors** are real EPICS motor records (`.VAL`, `.RBV`, `.DMOV`, `.HLM`, `.EGU`...). NICOS drives
  them with the ESS class `nicos_ess.devices.epics.pva.motor.EpicsMotor`: `move(stage_x, 500)` writes 500 to
  `ODIN-SpSt1:MC-LinY-01:Mtr.VAL`, the IOC moves the twin, `DMOV` goes 1 → 0 → 1.

**The names are not invented.** They are the `source` attributes of the stream groups of the real file, which follow
the ESS naming convention `Section-Subsection:Discipline-Device-Index:Property`. Examples:

* `ODIN-ChpSy1:Chop-WFMC-101:Spd_S`: ODIN, chopper system 1, WFM chopper 101, speed setpoint (`_S`; `_R` is the
  readback);
* `ODIN-SpSt1:MC-LinY-01:Mtr`: ODIN, sample stage 1, motion control, linear axis.

**Limits:**

* Only the sample-stage motors are driven through EPICS. The choppers, shutter, pinhole and diffuser stay HTTP devices
  of `nicos_twin`.
* Devices of the twin that are not in the real file (pinhole, diffuser) have no PV.
* The motors are ideal: always enabled, no limit switch, no error.
* LoKI's devices stay on HTTP.

## 6. How it is tested

Everything that needs Linux runs on GitHub Actions: the container test (`container/smoke_test.py`) in the image the
students get, at every push to `main`; the EFU and file-writer end-to-end tests when their folders change
(`.github/workflows/efu.yml`, `filewriter.yml`):

* **EFU**: ODIN end to end, the neutrons of the real ODIN file sent as Timepix3 readout. 99.999 % come back with the
  same pixel and time of flight; the rest are predicted pile-up. LoKI: 100 % in its 9 banks.
* **File-writer**: ODIN and LoKI jobs started from NICOS. Its files must hold the same data as the twin's, and
  essimaging and esssans must give the same results on both.
* **EPICS**: NICOS moves the stage through its motor record. The position must come back in the file-writer's file.
* **esslivedata**: the workflow of the Timepix3 image, started as from the dashboard. Its total count must equal the
  neutrons of the file, and NICOS (setup `livedata` of the ESS fork) must read the same total.
* **just-bin-it**: its histograms must hold every streamed neutron.

## 7. Open questions for ESS

* What PV names will the pinhole and the diffuser of ODIN have, and the chopper devices of NICOS?
* The EFU configuration and calibration used at ESS for ODIN and LoKI: they are not public, so ours are written from
  the EFU's sources (LoKI: null calibration).
* Which kafka-to-nexus version to use, and is there a ready-made image?
* The scipp team: chopper settings that change during a long file-writer job; the bias of the "analytical" wavelength
  table (section 4).
* esslivedata after 26.11.0 renames the ODIN monitors (`beam_monitor_<n>`) while the `livedata` setup of the fork
  (`dc46376`) still uses `monitor1`/`monitor2`: which releases go together?
