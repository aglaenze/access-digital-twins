"""Instrument-control brick of the ODIN digital twin (works without NICOS).

It mimics the way NICOS works: **devices** that are moved (`move`), then a **count** (`count`) that produces a
numbered data file, and `scan`. NICOS will later drive the same object through the server (odin_server.py).

What count(t) does:
  1. translates the device state into McStas parameters (chopper mode -> precomputed upstream file, pinhole D,
     sample position and rotation, diffuser);
  2. runs McStas if needed (each configuration is simulated once, then cached);
  3. draws the counts measured during t seconds (Poisson noise, efficiency, blur, background), in one of two modes:
     * "hybrid" (default): open beam built from all upstream neutrons + exact attenuation by the sample
       (odin_hybrid.py); true Poisson noise whatever the counting time;
     * "mcstas": each count is drawn from an event of the full McStas simulation (sample included); exact, sample
       scattering included, but limited to short counts (mc_factor);
  4. writes a NeXus file in ESS format (odin_nexus.write_nexus) with the state of the devices and choppers;
  5. records the action in a log (log.jsonl), as a server recording the sessions would.

Chopper modes (devices "choppers" and "wfm_delta"): WFM (δ = 0.10, 0.20 or 0.30 m; 0.45 m removed on 2026-11-30), "natural" (band-pass choppers
and T0 only). Each mode reads its own precomputed McStas upstream part (FRONTS). The white beam (no chopper turning)
was removed on 2026-11-30: it would most likely not be allowed at ESS; its upstream part may stay on disk, unused.

Measuring positions and lenses (devices "position" and "lens"): the sample and the camera at position 1 (60.5 m from
the moderator, L = 10.5 m after the pinhole) or position 2 (64 m, L = 14 m), as the two sample stages and camera boxes
of ODIN; the camera with its high-magnification lens ("zoom": the 14.1 mm field of the Timepix3 of the ODIN file) or
its full field ("full": 10 cm at position 1, 20 cm at position 2). Position 1 with the zoom lens is the default, and
the setting of every exercise; each other setting has its own McStas simulations and hybrid models (computed once).

Limits (told to students): "mcstas" mode: finite number of distinct simulated neutrons, a long count reuses them
(warning); "hybrid" mode: neutrons scattered by the sample are neglected.
"""
import datetime as _dt
import glob
import hashlib
import json
import os
import shutil
import sys
import time

import numpy as np

import odin_paths as paths                      # noqa: E402  (sets sys.path)
import odin_mcstas as tw                        # noqa: E402
import odin_nexus as nx                         # noqa: E402
import odin_hybrid as hy                        # noqa: E402
sys.path.insert(0, os.path.dirname(paths.HERE))
import sample_library as sl                     # noqa: E402  (twin/sample_library.py: the samples, one file each)

RUN_ROOT = paths.RUN_ROOT
BUILD = paths.BUILD
COMPONENTS = paths.COMPONENTS
FIELD = (-0.00705, 0.00705, -0.00705, 0.00705)  # [m] Timepix3 field of view of the template
TOA_BINS = 150                                   # spectrum of arrival times shown while counting (odin_viz.LiveCount)
FOV = 0.016                      # [m] McStas detector window, slightly larger than the Timepix3 (14 mm)
# Largest number of counts per file (memory: ~40 bytes per count while writing). The open beam gives ~1·10⁶ counts/s
# in WFM mode but ~8·10⁶ counts/s in natural mode (pinhole 30 mm). (A real Timepix3 camera would saturate at such rates; not modeled.)
MAX_COUNTS = 5e7
# Count rate above which a real Timepix3 camera loses neutrons (approximate): the chip reads about 80 million pixel
# hits per second (40 Mhits/s/cm², 2 cm²) and each neutron lights a cluster of about ten pixels through the
# scintillator and the intensifier: a few million neutrons per second at most. The losses are not modeled: the twin
# warns instead.
TPX_MAX_RATE = 5e6               # [neutrons/s in the field of view]
MAX_LOAD = 50.0            # [kN] capacity of the load frame; each sample has its own limit (load: max_kN)
# Precomputed upstream parts (odin_mcstas.front): (mode, δ) -> (δ in the folder name, neutrons).
# δ only matters in WFM mode (the other modes were computed with δ = 0.30, which has no effect without WFM choppers).
FRONTS = {("wfm", 0.30): (0.30, 1e10), ("wfm", 0.10): (0.10, 2e8), ("wfm", 0.20): (0.20, 2e8),
          ("natural", None): (0.30, 2e8)}
# Wavelength range simulated at the source for each mode [Å]
LAM_RANGE = tw.FRONT_LAM
# Focused diffuser (components/Graphite_Diffuser_focus.comp): aims at a 20 mm square in the detector plane
# (Z_SAMPLE + DET_DIST), from the diffuser entrance (Z_PINHOLE + 1 mm, as in odin_mcstas.build_back).
FOCUS = dict(focus_xw=0.020, focus_yh=0.020, focus_z=tw.Z_SAMPLE + tw.DET_DIST - (tw.Z_PINHOLE + 1e-3), f_phys=0.1)


def is_default(state):
    """Position 1 with the zoom lens: the setting of the exercises (and the only one before 2026-11-20); its
    simulations, models and caches keep their names."""
    return int(state.get("position", 1)) == 1 and state.get("lens", "zoom") == "zoom"


def config_tag(state):
    """'' for the default setting, else e.g. '_P2full': added to the names of the instruments and simulations."""
    return "" if is_default(state) else f"_P{int(state.get('position', 1))}{state.get('lens', 'zoom')}"


def field_of(state):
    """(x0, x1, y0, y1) [m]: the field of view of the camera for the position and lens of the state."""
    if state.get("lens", "zoom") == "zoom":
        return FIELD
    h = tw.field_width(state.get("position", 1), "full") / 2
    return (-h, h, -h, h)


def warm_scene_map(name, stage_x, stage_rot, fh):
    """The thickness maps of the built-in sample `name` at one position, computed and written to the cache (a worker
    process of VirtualOdin.tomography, below). Returns the angle."""
    smp = SAMPLES.get(name)
    vols = _operando_volumes(smp, 0.0) if smp else None
    if vols is not None and hasattr(vols, "scene") and not str(getattr(vols, "key", "")).startswith("mem:"):
        hy.scene_transmission(vols, stage_x, stage_rot, field_half=fh, warm=True)
    return stage_rot


MAP_WORKERS = 4         # processes computing the maps of the next angles of a tomography (2026-12-18)


def field_half(state):
    """Half-width of the field [m] for the thickness maps (None: the 14 mm field, the default grid)."""
    return None if state.get("lens", "zoom") == "zoom" else tw.field_width(state.get("position", 1), "full") / 2


def z_sample_of(state):
    return tw.POSITIONS[int(state.get("position", 1))]


def focus_of(state):
    """Focused diffuser for a setting: aims at a square a little larger than the field, in the detector plane."""
    if is_default(state):
        return FOCUS
    w = tw.field_width(state.get("position", 1), state.get("lens", "zoom"))
    side = 0.020 if state.get("lens", "zoom") == "zoom" else w + 0.02
    return dict(focus_xw=side, focus_yh=side, focus_z=z_sample_of(state) + tw.DET_DIST - (tw.Z_PINHOLE + 1e-3),
                f_phys=0.1)


def window_of(state):
    """Side of the McStas detector window [m]: slightly larger than the field."""
    return FOV if state.get("lens", "zoom") == "zoom" else 1.08 * tw.field_width(state.get("position", 1), "full")


# --------------------------------------------------------------------------- samples
def _union_boxes(volumes):
    """McStas sample (Union) made of volumes [(NCrystal cfg, center (m), dims (m)[, shape]), ...], placed relative to
    the stage axis: boxes (no shape), spheres (diameter dims[0]) and cylinders (vertical, diameter dims[0], height
    dims[1]). The same volumes are used by the hybrid mode (odin_hybrid.volumes_transmission)."""
    def f(instr):
        mats = {}
        for v in volumes:
            if v[0] not in mats:
                mats[v[0]] = f"mat_{len(mats)}"
                instr.add_component(mats[v[0]], "Union_NCrystal_material", AT=0, RELATIVE="origin").set_parameters(
                    cfg=f'"{v[0]}"')
        for i, v in enumerate(volumes):
            cfg, center, dims = v[:3]
            shape = v[3] if len(v) > 3 else "box"
            common = dict(material_string=f'"{mats[cfg]}"', priority=10 + i)
            if shape == "sphere":
                instr.add_component(f"sphere_{i}", "Union_sphere", AT=list(center), RELATIVE="sample_arm"
                                    ).set_parameters(radius=dims[0] / 2, **common)
            elif shape == "cylinder":                         # Union_cylinder: axis along y (vertical)
                instr.add_component(f"cylinder_{i}", "Union_cylinder", AT=list(center), RELATIVE="sample_arm"
                                    ).set_parameters(radius=dims[0] / 2, yheight=dims[1], **common)
            else:
                instr.add_component(f"box_{i}", "Union_box", AT=list(center), RELATIVE="sample_arm").set_parameters(
                    xwidth=dims[0], yheight=dims[1], zdepth=dims[2], **common)
        instr.add_component("union_master", "Union_master", AT=0, RELATIVE="origin").set_parameters(
            enable_refraction=0, enable_reflection=0)
    return f

def _quiet_ncrystal():
    """The message "NCrystal WARNING: Discarding N edges ... missing S values" dropped (sample_library.quiet_ncrystal)."""
    sl.quiet_ncrystal()


_quiet_ncrystal()


# real time of a count shown live in the pages (_in_slices): at most this long, a longer count is played faster
# (the counts are those of the full time). TWIN_MAX_WALL_S=0: no limit (real time, as on the instrument)
MAX_WALL_S = float(os.environ.get("TWIN_MAX_WALL_S", "20")) or float("inf")

class Cancelled(Exception):
    """A measurement stopped by the user (VirtualOdin.cancel): nothing was written, nothing logged."""


def _slot(waiting):
    """A slot for a heavy operation on a server for a class (twin_slots.py, in twin/); no limit without it."""
    import contextlib
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.append(root)
    try:
        import twin_slots
    except ImportError:
        return contextlib.nullcontext()
    return twin_slots.heavy(waiting)



def _with_rotation(build_sample):
    """Adds the rotation stage (vertical axis, parameter sample_rot in degrees) under the sample: the sample
    components placed RELATIVE "sample_arm" are attached to "sample_rot_arm"."""
    def f(instr):
        instr.add_parameter("double", "sample_rot", value=0.0, comment="[deg] sample rotation about the vertical axis")
        instr.add_component("sample_rot_arm", "Arm", AT=[0, 0, 0], RELATIVE="sample_arm", ROTATED=[0, "sample_rot", 0])
        n0 = len(instr.component_list)
        build_sample(instr)
        for c in instr.component_list[n0:]:
            if c.AT_reference == "sample_arm":
                c.set_AT(c.AT_data, RELATIVE="sample_rot_arm")
            if getattr(c, "ROTATED_reference", None) == "sample_arm":
                c.set_ROTATED(c.ROTATED_data, RELATIVE="sample_rot_arm")
    return f


def _focused_diffuser(instr, focus=None):
    """Graphite diffuser with importance sampling toward the field of view (same dimensions as build_back)."""
    g = instr.add_component("graph", "Graphite_Diffuser_focus", AT=tw.Z_PINHOLE + 1e-3, RELATIVE="optical_axis")
    g.set_parameters(xwidth=0.1, ywidth=0.1, thick=0.2, **(focus or FOCUS))
    g.set_WHEN("use_diffuser == 1")


# Hidden faults for troubleshooting exercises (VirtualOdin(faults=...)): what the student may observe
FAULTS = {
    "hot_pixels": "a few pixels count all the time (bright spots, flat time spectrum)",
    "dead_region": "a corner of the detector records nothing",
    "stage_offset": "the sample stage is 3 mm off its reported position",
    "beam_outages": "frequent beam outages (proton charge drops to zero)",
}
REFERENCE_SAMPLE = "iron_plate"    # McStas instrument used for the open-beam simulations of the hybrid model
# Nothing on the sample stage: the state of the instrument at its start, and after a new proposal is applied in NICOS
# (mounting the sample is the student's first step). A measurement then sees the beam alone: the same physics as a
# sample moved out of the beam (the open beam of the reference sample).
EMPTY = "none"
EMPTY_NAME = "No sample (empty sample holder)"

def _odin_sample(spec):
    out = dict(volumes=sl.odin_volumes(spec), name=spec.get("name", spec["id"]), formula=spec.get("formula", ""))
    if spec.get("load"):               # a sample in a load frame: lattice strain along the beam per kN, per volume
        out.update(strain_per_kN=sl.odin_strain_per_kN(spec), max_kN=float(spec["load"]["max_kN"]))
    if spec.get("field"):              # a magnetic sample: its field map for polarized imaging (odin_polarized)
        out["field"] = spec["field"]
    if spec.get("operando"):           # a sample that changes in time (a battery on its cycler): materials per state
        op, named = spec["operando"], spec.get("materials") or {}
        out["operando"] = dict(slices=[int(k) for k in op["slices"]],
                               states={float(t): [named.get(m, m) for m in ms] for t, ms in op["states"].items()})
    return out


def _operando_volumes(smp, t):
    """The volumes of an operando sample at the time t of its cycle (the last state written at or before t)."""
    op = smp.get("operando")
    if not op:
        return smp["volumes"]
    times = sorted(op["states"])
    key = max([x for x in times if x <= t + 1e-9] or [times[0]])
    vols = list(smp["volumes"])
    for k, mat in zip(op["slices"], op["states"][key]):
        vols[k] = (mat,) + tuple(vols[k][1:])
    return vols


# Built-in samples: odin/samples/*.yml (sample_library). The games add their mystery plates here; the students' own
# samples (sample builder) are read from the samples folder next to their data (VirtualOdin.samples()).
SAMPLES = {n: _odin_sample(s) for n, s in sl.load("odin").items()}
_STUDENT_SAMPLES = {}        # {file of a student's sample: ((mtime, size), its ODIN sample, or None if invalid)}


# --------------------------------------------------------------------------- devices
class Device:
    """A settable device with its limits (like a NICOS motor) and its name in the NeXus file."""

    def __init__(self, name, value, unit="", limits=None, choices=None, nexus=None, to_nexus=None, help=""):
        self.name, self.value, self.unit = name, value, unit
        self.limits, self.choices, self.nexus, self.to_nexus, self.help = limits, choices, nexus, to_nexus, help

    def check(self, v):
        if self.choices is not None and v not in self.choices:
            raise ValueError(f"{self.name}: value {v!r} not allowed; choices: {list(self.choices)}")
        if self.limits is not None:
            lo, hi = self.limits
            if not lo <= v <= hi:
                raise ValueError(f"{self.name}: {v} {self.unit} outside the limits [{lo}, {hi}] {self.unit}")

    def __repr__(self):
        return f"{self.name} = {self.value} {self.unit}".strip()


class VirtualOdin:
    """Virtual ODIN: devices + counting -> numbered NeXus files in RUN_ROOT/<session>/."""

    def __init__(self, session="test", mpi=4, repeat=4, focus=True, seed=None, fluctuation=0.01,
                 outages_per_hour=0.0, mode="hybrid", budget_s=None, faults=()):
        """repeat: reuses of each upstream MCPL neutron in McStas (upstream part: table FRONTS);
        focus: focused diffuser toward the field of view (otherwise the original component, much less efficient);
        fluctuation: relative pulse-to-pulse variation of the proton charge;
        outages_per_hour: random beam outages (5 to 60 s), as on a real source;
        mode: "hybrid" (any counting time) or "mcstas" (everything in McStas, short counts);
        budget_s: beamtime budget [s of counting with the shutter open], None = unlimited (games, odin_games.py);
        faults: hidden instrument faults (FAULTS), e.g. ("hot_pixels",) for troubleshooting exercises."""
        unknown = set(faults) - set(FAULTS)
        if unknown:
            raise ValueError(f"unknown faults {unknown}; available: {list(FAULTS)}")
        self.budget_s, self.faults = budget_s, tuple(faults)
        if "beam_outages" in self.faults:
            outages_per_hour = max(outages_per_hour, 240.0)
        if mode not in ("hybrid", "mcstas"):
            raise ValueError("mode: 'hybrid' or 'mcstas'")
        self.fluctuation, self.outages_per_hour, self.mode = fluctuation, outages_per_hour, mode
        # power of the source (MW): 2 at the start of ESS, 5 by design; sets the protons per pulse. Not set by the
        # student: the teacher or the setting of this computer (source_power.py), read at each measurement
        self._power_mw = None
        self.folder = f"{RUN_ROOT}/{session}"
        os.makedirs(self.folder, exist_ok=True)
        self.mpi, self.repeat, self.focus = mpi, repeat, focus
        # Under MPI, MCPL_input repeats the file ceil(repeat / mpi) times in EACH process:
        # actual number of copies of each upstream neutron (cf. MCPL_input.comp)
        self.copies = -(-repeat // mpi) * mpi
        self.rng = np.random.default_rng(seed)
        import threading
        self._stop = threading.Event()          # cancel(): the measurement under way stops, nothing is recorded
        self.log_file = os.path.join(self.folder, "log.jsonl")
        # Devices. The NeXus names are those of the real ODIN file (template).
        self.devices = {d.name: d for d in [
            Device("choppers", "wfm", choices=("wfm", "natural"),
                   help="chopper mode: wfm (wavelength frame multiplication), natural (band-pass + T0)"),
            Device("wfm_delta", 0.30, "m", choices=(0.10, 0.20, 0.30),
                   help="separation of the two WFM discs (wfm mode): smaller = better resolution, less flux"),
            Device("shutter", "closed", choices=("open", "closed"), nexus="experiment_shutter/status",
                   to_nexus=lambda v: 3 if v == "open" else 0,             # 3 = "Opened", 0 = "Closed"
                   help="experiment shutter, just upstream of the sample"),
            Device("pinhole", 0.03, "m", choices=(0.01, 0.02, 0.03, 0.04),
                   nexus=("pinhole_2/horizontal_gap", "pinhole_2/vertical_gap"), to_nexus=lambda v: v * 1e3,
                   help="side D of the square pinhole at 50 m (L = 10.5 m to the sample at position 1, 14 m at "
                        "position 2: L/D)"),
            Device("diffuser", "in", choices=("in", "out"), nexus="pinhole_diffuser/status",
                   to_nexus=lambda v: 3 if v == "in" else 0,               # assumed convention, to be checked
                   help="graphite diffuser after the pinhole (homogenises the beam)"),
            Device("detector_distance", tw.DET_DIST, "m", limits=(0.005, 0.10),
                   help="distance from the sample (rotation axis) to the scintillator of the cameras: closer = less "
                        "geometric blur (l·D/L); leave room for the sample to turn"),
            Device("position", 1, choices=(1, 2),
                   help="measuring position: the sample stage and the camera at 60.5 m from the source (1: L = 10.5 m "
                        "after the pinhole) or at 64 m (2: L = 14 m, sharper, larger beam, fewer neutrons per cm²)"),
            Device("lens", "zoom", choices=tw.LENSES,
                   help="lens of the camera: zoom (high magnification, a 14 mm field, fine pixels) or full (the whole "
                        "field of the camera box: 10 cm at position 1, 20 cm at position 2)"),
            Device("stage_x", 0.0, "m", limits=(-0.5, 0.5), nexus="spst1_lin_x", to_nexus=lambda v: v * 1e3,
                   help="horizontal sample translation; out of the field of view when |x| is more than half the field "
                        "plus half the sample (500 mm: out of the beam at any position and lens)"),
            Device("stage_rot", 0.0, "deg", limits=(-180, 180), nexus="spst1_rot_y",
                   help="sample rotation about the vertical axis"),
            Device("sample", EMPTY, choices=(EMPTY,) + tuple(SAMPLES),
                   help="sample mounted on the stage ('none': nothing mounted)"),
            Device("load", 0.0, "kN", limits=(0.0, MAX_LOAD),
                   help="tensile force of the load frame on the sample (samples that can be loaded only)"),
            Device("cycle_time", 0.0, "h", limits=(0.0, 55.0),
                   help="time since the start of the charge cycle of a battery on the cycler (operando samples)"),
            Device("polarizer", "out", choices=("out", "in"),
                   help="polarized imaging: polarizer before the sample and analyzer after it, in or out of the beam"),
            Device("spin_in", "+x", choices=("+x", "-x", "+y", "-y", "+z", "-z"),
                   help="direction of the spin of the neutrons arriving at the sample (spin rotator after the "
                        "polarizer); x horizontal, y vertical, z along the beam"),
            Device("spin_out", "x", choices=("x", "y", "z"),
                   help="the analyzer lets through the neutrons whose spin is along +spin_out after the sample"),
        ]}
        self._back = {}
        self._models = {}
        self._field = FIELD                     # field of view of the measurement under way (field_of(state))
        self.last_image = np.zeros((128, 128), dtype=np.uint32)
        self.number = self._last_number()

    # ------------------------------------------------------------------ NICOS-like commands
    def samples(self):
        """{name: sample} available: built-in (and games), then the student's own (samples folder next to the data)."""
        # only the student's folder is read (the built-in ones are in SAMPLES), and each file once until it changes:
        # reading all the samples at each call (a rock of thousands of volumes: a copy of 4 MB of description, and the
        # check of a scene) took 3 s, two or three times per camera image (2026-12-03: 6 of the 8 s of an image of a
        # tomography of the meteorite)
        out = dict(SAMPLES)
        uf = sl.user_folder(self.folder)
        for f in (sorted(glob.glob(os.path.join(uf, "*.yml"))) if uf else []):
            n = os.path.splitext(os.path.basename(f))[0]
            if n in out:
                continue                              # a student's sample never replaces a built-in one
            st = os.stat(f)
            key = (st.st_mtime_ns, st.st_size)
            hit = _STUDENT_SAMPLES.get(f)
            if hit is None or hit[0] != key:
                spec = sl._read_yml(f)
                spec.update(id=n, source="student", file=f.replace(os.sep, "/"))
                hit = _STUDENT_SAMPLES[f] = (key, None if sl.validate("odin", spec) else _odin_sample(spec))
            if hit[1] is not None:
                out[n] = hit[1]
        self.devices["sample"].choices = (EMPTY,) + tuple(out)
        return out

    def _physical(self, state):
        """The state as the physics sees it: with no sample mounted, the reference sample out of the beam (the beam
        alone). The files still tell that no sample was mounted (_sample_name, _stage_x)."""
        if state["sample"] != EMPTY:
            return state
        return dict(state, sample=REFERENCE_SAMPLE, stage_x=0.5, _empty=True, _stage_x=state["stage_x"])

    def _sample_name(self, state):
        return EMPTY_NAME if state.get("_empty") else self.samples()[state["sample"]]["name"]

    def sample_spec(self, name=None):
        """The description of a sample (sample_library format), for display."""
        name = name or self.devices["sample"].value
        if name == EMPTY:
            return dict(id=EMPTY, name=EMPTY_NAME, volumes=[],
                        description="Nothing is mounted on the sample stage: mount a sample first "
                                    "(NICOS: move(sample_holder, '<name>'))")
        lib = sl.load("odin", self.folder)
        if name in lib:
            return lib[name]
        s = self.samples()[name]           # a mystery plate of a game: its material is not told
        return dict(id=name, name=s["name"], hidden=["material"], volumes=[
            dict(material=v[0], center_mm=[c * 1e3 for c in v[1]], size_mm=[d * 1e3 for d in v[2]],
                 **({"shape": v[3]} if len(v) > 3 else {})) for v in s["volumes"]])

    def move(self, **settings):
        """Sets one or several devices: odin.move(stage_x=0.5, shutter="open")."""
        if "sample" in settings:
            self.samples()                 # a sample made since the start is available at once
        for name, v in settings.items():
            if name not in self.devices:
                if name in self.readings():
                    raise KeyError(f"{name} is read-only: it follows from the chopper mode (devices choppers, wfm_delta)")
                raise KeyError(f"unknown device: {name}; devices: {list(self.devices)}")
            self.devices[name].check(v)
        # the load frame: only on a sample that can be loaded, up to its own limit; a new sample is mounted unloaded
        if "sample" in settings and "load" not in settings and self.devices["load"].value:
            settings = dict(settings, load=0.0)
        if settings.get("load"):
            if settings.get("sample", self.devices["sample"].value) == EMPTY:
                raise ValueError("load: no sample is mounted (mount one first)")
            smp = self.samples()[settings.get("sample", self.devices["sample"].value)]
            if not smp.get("strain_per_kN"):
                raise ValueError(f"load: the sample {smp['name']!r} is not in a load frame (it cannot be loaded)")
            if settings["load"] > smp["max_kN"]:
                raise ValueError(f"load: {settings['load']} kN is above the limit of this sample ({smp['max_kN']:g} kN: "
                                 f"beyond it the steel would deform for good)")
        for name, v in settings.items():
            self.devices[name].value = v
        self._log("move", settings)

    def status(self):
        return {n: d.value for n, d in self.devices.items()}

    def strains(self, state=None):
        """Lattice strain along the beam of each volume of the sample at the present load (zeros without load);
        None: the sample is not in a load frame."""
        state = self._physical(state or self.status())
        if state.get("_empty"):
            return None
        smp = self.samples()[state["sample"]]
        if not smp.get("strain_per_kN"):
            return None
        return [k * (state.get("load") or 0.0) for k in smp["strain_per_kN"]]

    def readings(self):
        """Read-only values that follow from the settings (shown by NICOS as at ESS): chopper speeds and delays."""
        return nx.chopper_readings(self.devices["choppers"].value, self.devices["wfm_delta"].value)

    @staticmethod
    def stream_pulses(nexus_file, block=32):
        """The neutrons of a NeXus file, pulse by pulse, for the live stream (kafka/streamer.py): list of (time of the
        pulse after the first one [ns], arrival times [ns], pixel ids). The Timepix3 pixels (4096 × 4096) are grouped
        in blocks of block × block, numbered 1 + ix + n iy (n = 4096 / block: 128 × 128 for 32), so that the live
        histograms stay small; the file keeps the full pixel ids."""
        import h5py
        with h5py.File(nexus_file, "r") as f:
            d = f["entry/instrument/timepix3/data"]
            tz, idx = d["event_time_zero"][()], d["event_index"][()]
            tof, pid = d["event_time_offset"][()], d["event_id"][()]
        n = 4096 // block
        p = pid.astype(np.int64) - 1
        sp = (1 + (p % 4096) // block + n * ((p // 4096) // block)).astype(np.int32)
        bounds = list(idx) + [len(pid)]
        return [(int(tz[k] - tz[0]), tof[bounds[k]:bounds[k + 1]].astype(np.int32), sp[bounds[k]:bounds[k + 1]])
                for k in range(len(tz))]

    @staticmethod
    def readings_help(name):
        """(unit, description) of a read-only value."""
        key = name.rsplit("_", 1)[-1] if name.endswith(("_speed", "_delay")) else name
        return nx.READINGS_HELP[key]

    def use_folder(self, folder):
        """Writes the next files (and the logbook) in `folder`, e.g. the proposal folder chosen in NICOS."""
        folder = folder.replace(os.sep, "/")
        if folder != self.folder:
            os.makedirs(folder, exist_ok=True)
            self.folder = folder
            self.log_file = os.path.join(folder, "log.jsonl")
            self.number = self._last_number()
            self.samples()

    # ------------------------------------------------------------------ stopping a measurement
    def cancel(self):
        """Stops the measurement under way (called from another thread, e.g. the Stop button of a page): it ends at
        its next step (a slice of a count, an image of a series) with Cancelled; nothing is written or logged for it
        (the images of a series already taken stay)."""
        self._stop.set()

    def reset_cancel(self):
        """Before a new measurement (measure_control.py does it)."""
        self._stop.clear()

    def _check(self):
        if self._stop.is_set():
            raise Cancelled("measurement stopped: nothing was recorded")

    @property
    def power_mw(self):
        """Power of the source (MW): source_power.current(), read at each use (the teacher's for the class, else the
        setting of this computer, else 2 MW), unless a script set it (instrument.power_mw = 5)."""
        if self._power_mw is not None:
            return self._power_mw
        try:
            import source_power
            return source_power.current()
        except ImportError:
            return 2.0

    @power_mw.setter
    def power_mw(self, v):
        self._power_mw = None if v is None else float(v)

    def charge_per_pulse(self):
        """Protons per pulse (µC): 178.6 µC at every power (62.5 mA for 2.86 ms); the power sets their energy
        (source_power.proton_energy_gev). The reduction divides each run by its own proton charge, written in the file."""
        return nx.Q_NOMINAL

    def beam_factor(self, charge, ppf):
        """Neutrons relative to the McStas model (2 MW, every pulse at its nominal charge): the power of the source / 2 MW,
        times the mean charge of the useful pulses (one in ppf) / nominal (pulse fluctuations, beam outages)."""
        return charge[0::ppf].mean() / nx.Q_NOMINAL * self.power_mw / 2.0

    def rename(self, file, title):
        """Changes the title of a measurement already taken (a wrong name typed): in the logbook and in the NeXus file
        (entry/title). Only the title: the settings and the data of a measurement cannot be changed."""
        import twin_files
        twin_files.rename(self.folder, self.log_file, file, title)

    def count(self, t, title="", write=True, progress=None):
        """Measures for t seconds; returns the path of the NeXus file written (see _count). On a server for a class
        (TWIN_HEAVY_SLOTS), waits for a free slot first: a count takes about a gigabyte of memory."""
        with _slot(lambda: print("Waiting for the instrument: other students are counting (a few seconds)...")):
            return self._count(t, title=title, write=write, progress=progress)

    def _count(self, t, title="", write=True, progress=None):
        """Measures for t seconds; returns the path of the NeXus file written.
        write=False: the detector image only (live display), no file, as a count outside a file-writing job at ESS;
        returns None.
        progress(image, toa, t_done, t_total, step): called while counting, as the detector image of the instrument
        fills up: the neutrons are drawn in slices of the counting time, and after each slice progress gets the image
        so far (128 x 128, as last_image), the spectrum of arrival times so far (TOA_BINS bins over one pulse period),
        the counting time done; step: "preparing" (before the first neutron), "counting", then "writing" (the
        file). The result is the same as in one go: the slices are independent Poisson draws, added."""
        if not 0 < t <= 3600:
            raise ValueError("counting time between 0 and 3600 s")
        if t < 2 / nx.PULSE_HZ:
            raise ValueError(f"counting time at least {2 / nx.PULSE_HZ:.2f} s (one frame: two source pulses)")
        t0 = time.time()
        state = self._physical(self.status())
        self._field = field = field_of(state)
        if self.budget_s is not None and state["shutter"] == "open" and self.beam_used() + t > self.budget_s + 1e-9:
            raise ValueError(f"beamtime exhausted: {self.budget_s - self.beam_used():.0f} s left of {self.budget_s:.0f} s")
        if "stage_offset" in self.faults:          # the stage is not where it says it is (hidden from the files)
            state = dict(state, stage_x=state["stage_x"] + 0.003)
        # Source: proton charge of each pulse (and possible beam outages)
        n_out = self.rng.poisson(self.outages_per_hour * t / 3600)
        outages = [(self.rng.uniform(0, t), self.rng.uniform(5, 60)) for _ in range(n_out)]
        charge = nx.pulse_charges(t, self.rng, nominal=self.charge_per_pulse(), fluctuation=self.fluctuation, outages=outages)
        ppf = nx.PULSES_PER_FRAME[state["choppers"]]
        beam_factor = self.beam_factor(charge, ppf)                 # useful pulses (one in two with the band-pass choppers)
        if progress is not None:
            progress(np.zeros((128, 128)), np.zeros(TOA_BINS), 0.0, t, "preparing")
        if state["shutter"] == "closed":                              # background only
            draw = lambda dt: nx.sample_counts({k: np.zeros(0) for k in ("x", "y", "t", "lam", "w")}, dt,
                                               field=field, rng=self.rng)
            counts = self._in_slices(draw, t, progress)
        elif self.mode == "hybrid":
            model = self.model(state)
            expected = model.rate() * t * beam_factor
            if expected > MAX_COUNTS:
                t_max = t * MAX_COUNTS / expected
                if t_max < 2 / nx.PULSE_HZ:      # not even one frame: this beam is far too strong for the event mode
                    raise ValueError(
                        f"about {expected / t:.2g} neutrons per second reach the camera: far too many for the Timepix3 "
                        f"in event mode (a real one stands a few million per second). Use a smaller pinhole, the WFM "
                        f"mode or the zoom lens, or measure with the histogram image or the integrating camera")
                raise ValueError(f"about {expected:.2g} counts expected, above the twin's limit of {MAX_COUNTS:.0e} "
                                 f"counts per file: count for at most {t_max:.1f} s here "
                                 f"(or use a smaller pinhole / another chopper mode)")
            smp = self.samples()[state["sample"]]
            T = hy.volumes_transmission(_operando_volumes(smp, state["cycle_time"]), state["stage_x"], state["stage_rot"],
                                        strains=self.strains(state), field_half=field_half(state))
            draw = lambda dt: model.counts(dt, transmission=T, rng=self.rng, beam_factor=beam_factor)
            counts = self._in_slices(draw, t, progress)
        else:
            if abs(state.get("detector_distance", tw.DET_DIST) - tw.DET_DIST) > 1e-6:
                raise ValueError(f"the full McStas mode has its detector at {tw.DET_DIST * 1e3:.0f} mm from the sample: "
                                 f"move(detector_distance={tw.DET_DIST}) or use the hybrid mode")
            counts = nx.counts_from_mcpl(self.simulate(state), t, field=field, rng=self.rng,
                                         beam_factor=beam_factor, copies=self.copies)
        self._check()                               # stopped while counting: no file, no log
        counts = self._apply_faults(counts, t)
        if counts["mc_factor"] > 1.2:
            print(f"Warning: counting time too long for the statistics of the simulation; the Poisson error bars are "
                  f"underestimated by a factor {counts['mc_factor']:.2f}.")
        rate = len(counts["x"]) / max(t, 1e-9)
        if rate > TPX_MAX_RATE:
            print(f"Warning: about {rate / 1e6:.0f} million neutrons per second reach the camera. A real Timepix3 "
                  f"camera loses neutrons above a few million per second (each neutron lights a cluster of pixels, "
                  f"the chip reads about 80 million pixel hits per second); the twin does not model this loss. "
                  f"Close the pinhole or use the choppers (natural or WFM mode) for a realistic rate.")
        # Detector image of this measurement (128 × 128 pixels: 110 µm with the zoom lens), for live displays
        self.last_image = np.histogram2d(counts["y"], counts["x"], bins=128,
                                         range=[field[2:], field[:2]])[0].astype(np.uint32)
        if not write:
            self.last_n_counts = int(self.last_image.sum())
            self._log("count", dict(t=t, title=title, file=None, n_counts=self.last_n_counts, mode=self.mode,
                                    charge_uC=round(float(charge.sum()), 1), state=self.status(),
                                    compute_time=round(time.time() - t0, 1)))
            return None
        if progress is not None:
            progress(self.last_image, self._toa(counts), t, t, "writing")
        self.number += 1
        out_file = f"{self.folder}/odin_{self.number:06d}.nxs"
        r = nx.write_nexus(counts, out_file, t, title=title or f"run {self.number}",
                           sample_name=self._sample_name(state), det_dist=float(state.get("detector_distance", tw.DET_DIST)), charge=charge,
                           pulses_per_frame=ppf,
                           settings=self._nexus_settings() | nx.chopper_settings(state["choppers"], state["wfm_delta"]),
                           field_scale=(field[1] - field[0]) / (FIELD[1] - FIELD[0]),
                           l1_shift=z_sample_of(state) - tw.Z_SAMPLE)
        self.last_n_counts = r["n_counts"]
        if self.strains(state) is not None:          # a sample in the load frame: its force, in the file (kN)
            import h5py
            with h5py.File(out_file, "r+") as f:
                d = f["entry/sample"].create_dataset("applied_force", data=float(state["load"]))
                d.attrs["units"] = "kN"
        self._log("count", dict(t=t, title=title, file=os.path.basename(out_file), n_counts=r["n_counts"],
                                mode=self.mode, mc_factor=round(counts["mc_factor"], 3),
                                charge_uC=round(float(charge.sum()), 1),
                                outages=[(round(a, 1), round(b, 1)) for a, b in outages],
                                state=self.status(), compute_time=round(time.time() - t0, 1)))
        return out_file

    def camera(self, t, title="", write=True, pixels=128, progress=None):
        """Image with the integrating camera (scintillator + sCMOS: radiography and tomography, natural mode) for t
        seconds: one image, no time of flight, no neutron recorded one by one (hybrid model: HybridModel.image).
        Returns the path of the file written (NeXus, entry/instrument/camera/data: counts per pixel, 128 x 128 over
        the field of the Timepix3 camera), or None with write=False (the image is in last_image).
        pixels: 128 (110 µm pixels, a thick bright scintillator) or 512 (27.5 µm, the high-resolution setup: a thin
        scintillator, 20 µm of blur: 16 times fewer neutrons per pixel, so longer exposures).
        progress(image, t_done, t_total, step): the image building up during the exposure, as the live view of the
        camera of the instrument (the sum of its short frames): step "counting", then "writing" (_fill)."""
        self._check()
        if pixels not in (128, 256, 512):
            raise ValueError("camera pixels: 128, 256 or 512")
        if not 0 < t <= 3600:
            raise ValueError("camera exposure between 0 and 3600 s")
        t0 = time.time()
        state = self._physical(self.status())
        self._field = FIELD_ = field_of(state)  # noqa: N806
        if self.budget_s is not None and state["shutter"] == "open" and self.beam_used() + t > self.budget_s + 1e-9:
            raise ValueError(f"beamtime exhausted: {self.budget_s - self.beam_used():.0f} s left of {self.budget_s:.0f} s")
        ppf = nx.PULSES_PER_FRAME[state["choppers"]]
        charge = nx.pulse_charges(t, self.rng, nominal=self.charge_per_pulse(), fluctuation=self.fluctuation, outages=[])
        beam_factor = self.beam_factor(charge, ppf)
        if state["shutter"] == "closed":
            img = hy.odin_camera.dark_frame(pixels, t, self.rng)   # the camera's own signal (odin_camera)
        else:
            if self.mode != "hybrid":
                raise ValueError("the camera is modeled in the hybrid mode only")
            smp = self.samples()[state["sample"]]
            T = hy.volumes_transmission(_operando_volumes(smp, state["cycle_time"]), state["stage_x"], state["stage_rot"],
                                        strains=self.strains(state), field_half=field_half(state))
            img = self.model(state).image(t, transmission=T, beam_factor=beam_factor, rng=self.rng, bins=pixels)
        if progress is not None:
            self._fill(img, t, progress)
        self.last_image = img.astype(np.uint32)
        self.last_n_counts = int(img.sum())
        out_file = None
        if write:
            import h5py
            self.number += 1
            out_file = f"{self.folder}/odin_{self.number:06d}.nxs"
            with h5py.File(out_file, "w") as f:
                e = f.create_group("entry")
                e.attrs["NX_class"] = "NXentry"
                e["title"] = title or f"run {self.number}"
                e["start_time"] = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
                e["duration"] = float(t)
                e["sample/name"] = self._sample_name(state)
                e["sample/rotation_angle"] = float(state["stage_rot"])
                e["sample/x_translation"] = float(state.get("_stage_x", state["stage_x"]))
                cam = e.create_group("instrument/camera")
                cam.attrs["NX_class"] = "NXdetector"
                for k in ("shutter", "choppers", "diffuser", "position", "lens"):   # the state during the image
                    cam.attrs[k] = str(state[k])
                cam.attrs["pinhole_m"] = float(state["pinhole"])
                cam.attrs["detector_distance_m"] = float(state.get("detector_distance", tw.DET_DIST))
                cam.attrs["wfm_delta_m"] = float(state["wfm_delta"])
                if self.samples()[state["sample"]].get("operando"):
                    cam.attrs["cycle_time_h"] = float(state["cycle_time"])
                d = cam.create_dataset("data", data=self.last_image, compression="gzip")
                d.attrs["units"] = "counts"
                cam["x_pixel_offset"] = np.linspace(FIELD_[0], FIELD_[1], pixels + 1)[:-1] + (FIELD_[1] - FIELD_[0]) / (2 * pixels)
                cam["y_pixel_offset"] = np.linspace(FIELD_[2], FIELD_[3], pixels + 1)[:-1] + (FIELD_[3] - FIELD_[2]) / (2 * pixels)
                cam["distance_from_source"] = float(z_sample_of(state) + state.get("detector_distance", tw.DET_DIST))
                cam["distance_from_source"].attrs["units"] = "m"
                e["instrument/source/proton_charge"] = float(charge.sum())
        self._log("camera", dict(t=t, title=title, file=os.path.basename(out_file) if out_file else None,
                                 pixels=pixels, n_counts=self.last_n_counts, mode=self.mode, charge_uC=round(float(charge.sum()), 1),
                                 state=self.status(), compute_time=round(time.time() - t0, 1)))
        return out_file

    def polarimetry(self, t, title="", write=True, pixels=128, n_lam=16):
        """Polarized imaging (polarizer "in"): t seconds with the Timepix3 camera, the neutrons sorted by wavelength
        (n_lam bins from 1.5 to 6 Å); the spin enters along spin_in, the analyzer passes the spin along spin_out
        (odin_polarized.measurement). Returns the file (NeXus, entry/instrument/camera/data: counts (n_lam, y, x),
        with entry/instrument/camera/wavelength [Å]), or None with write=False (counts in last_cube)."""
        import odin_polarized as pol
        self._check()
        if pixels not in (64, 128):
            raise ValueError("polarimetry pixels: 64 or 128")
        if not 0 < t <= 3600 * 4:
            raise ValueError("exposure between 0 and 4 hours")
        t0 = time.time()
        state = self._physical(self.status())
        self._field = FIELD_ = field_of(state)  # noqa: N806
        if self.budget_s is not None and state["shutter"] == "open" and self.beam_used() + t > self.budget_s + 1e-9:
            raise ValueError(f"beamtime exhausted: {self.budget_s - self.beam_used():.0f} s left of {self.budget_s:.0f} s")
        if self.mode != "hybrid":
            raise ValueError("polarized imaging is modeled in the hybrid mode only")
        ppf = nx.PULSES_PER_FRAME[state["choppers"]]
        charge = nx.pulse_charges(t, self.rng, nominal=self.charge_per_pulse(), fluctuation=self.fluctuation, outages=[])
        beam_factor = self.beam_factor(charge, ppf)
        smp = self.samples()[state["sample"]]
        lams = np.linspace(1.5, 6.0, n_lam + 1)
        lam = 0.5 * (lams[1:] + lams[:-1])
        if state["shutter"] == "closed":
            cube = self.rng.poisson(0.02 * t / n_lam, (n_lam, pixels, pixels))
        elif not smp.get("field") or abs(state["stage_x"]) > 0.02:
            # no magnetic sample in the beam: the spin keeps its direction (P = identity), attenuation only
            if not smp.get("field") and state["polarizer"] == "in" and abs(state["stage_x"]) <= 0.02:
                print(f"note: {smp['name']} has no field map; its attenuation is not included in this image")
            cube, lam = pol.measurement(self.model(state), "empty", 0, state["polarizer"], state["spin_in"],
                                        state["spin_out"], t, beam_factor, self.rng, pixels, n_lam)
        else:
            cube, lam = pol.measurement(self.model(state), smp["field"], state["stage_rot"], state["polarizer"],
                                        state["spin_in"], state["spin_out"], t, beam_factor, self.rng, pixels, n_lam)
        self.last_cube = cube.astype(np.uint32)
        self.last_image = self.last_cube.sum(axis=0)
        self.last_n_counts = int(cube.sum())
        out_file = None
        if write:
            import h5py
            self.number += 1
            out_file = f"{self.folder}/odin_{self.number:06d}.nxs"
            with h5py.File(out_file, "w") as f:
                e = f.create_group("entry")
                e.attrs["NX_class"] = "NXentry"
                e["title"] = title or f"run {self.number}"
                e["start_time"] = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
                e["duration"] = float(t)
                e["sample/name"] = smp["name"]
                e["sample/rotation_angle"] = float(state["stage_rot"])
                e["sample/x_translation"] = float(state.get("_stage_x", state["stage_x"]))
                cam = e.create_group("instrument/camera")
                cam.attrs["NX_class"] = "NXdetector"
                for k in ("shutter", "choppers", "diffuser", "polarizer", "spin_in", "spin_out", "position", "lens"):
                    cam.attrs[k] = str(state[k])
                cam.attrs["pinhole_m"] = float(state["pinhole"])
                cam.attrs["detector_distance_m"] = float(state.get("detector_distance", tw.DET_DIST))
                d = cam.create_dataset("data", data=self.last_cube, compression="gzip")
                d.attrs["units"] = "counts"
                d.attrs["axes"] = "wavelength, y, x"
                cam["wavelength"] = lam
                cam["wavelength"].attrs["units"] = "angstrom"
                cam["x_pixel_offset"] = np.linspace(FIELD_[0], FIELD_[1], pixels + 1)[:-1] + (FIELD_[1] - FIELD_[0]) / (2 * pixels)
                cam["y_pixel_offset"] = np.linspace(FIELD_[2], FIELD_[3], pixels + 1)[:-1] + (FIELD_[3] - FIELD_[2]) / (2 * pixels)
                e["instrument/source/proton_charge"] = float(charge.sum())
        self._log("polarimetry", dict(t=t, title=title, file=os.path.basename(out_file) if out_file else None,
                                      pixels=pixels, n_lam=n_lam, n_counts=self.last_n_counts,
                                      charge_uC=round(float(charge.sum()), 1), state=self.status(),
                                      compute_time=round(time.time() - t0, 1)))
        return out_file

    def tof_image(self, t, title="", write=True, pixels=128, lam_range=(2.7, 4.5), lam_bin=0.01):
        """The Timepix3 camera in histogram mode: counts per pixel and wavelength bin (lam_range, bins of lam_bin Å)
        for t seconds, computed without drawing the neutrons one by one (HybridModel.tof_image), so that long
        exposures stay fast. The wavelength resolution is that of the chopper mode (WFM: about 0.2 % for discs 0.30 m
        apart; natural: about 2 %). Returns the file (NeXus, entry/instrument/camera/data: counts (wavelength, y, x),
        entry/instrument/camera/wavelength: the bin edges [Å])."""
        self._check()
        if pixels not in (64, 128):
            raise ValueError("histogram mode pixels: 64 or 128")
        if not 0 < t <= 4 * 3600:
            raise ValueError("exposure between 0 and 4 hours")
        t0 = time.time()
        state = self._physical(self.status())
        self._field = FIELD_ = field_of(state)  # noqa: N806
        if state["choppers"] not in ("wfm", "natural"):
            raise ValueError("histogram mode: choppers 'wfm' or 'natural'")
        if self.budget_s is not None and state["shutter"] == "open" and self.beam_used() + t > self.budget_s + 1e-9:
            raise ValueError(f"beamtime exhausted: {self.budget_s - self.beam_used():.0f} s left of {self.budget_s:.0f} s")
        rel = 0.0019 * state["wfm_delta"] / 0.30 if state["choppers"] == "wfm" else 0.02
        # the resolutions above are those of position 1; a longer flight path (position 2) divides the same time
        # spread by a longer time of flight: from the WFM discs (7 m) in WFM mode, from the source otherwise
        z_det, z_det1 = z_sample_of(state) + tw.DET_DIST, tw.Z_SAMPLE + tw.DET_DIST
        rel *= (z_det1 - 7.0) / (z_det - 7.0) if state["choppers"] == "wfm" else z_det1 / z_det
        edges = np.arange(lam_range[0], lam_range[1] + lam_bin / 2, lam_bin)
        ppf = nx.PULSES_PER_FRAME[state["choppers"]]
        charge = nx.pulse_charges(t, self.rng, nominal=self.charge_per_pulse(), fluctuation=self.fluctuation, outages=[])
        beam_factor = self.beam_factor(charge, ppf)
        smp = self.samples()[state["sample"]]
        if state["shutter"] == "closed":
            cube = self.rng.poisson(1e-3 * t, (edges.size - 1, pixels, pixels))
        else:
            if self.mode != "hybrid":
                raise ValueError("the histogram mode is modeled in the hybrid mode only")
            T = hy.volumes_transmission(_operando_volumes(smp, state["cycle_time"]), state["stage_x"],
                                        state["stage_rot"], strains=self.strains(state), field_half=field_half(state))
            cube = self.model(state).tof_image(t, transmission=T, lam_edges=edges, bins=pixels, rel_sigma=rel,
                                               beam_factor=beam_factor, rng=self.rng)
        self.last_cube = cube.astype(np.uint32)
        self.last_image = self.last_cube.sum(axis=0)
        self.last_n_counts = int(cube.sum())
        out_file = None
        if write:
            import h5py
            self.number += 1
            out_file = f"{self.folder}/odin_{self.number:06d}.nxs"
            with h5py.File(out_file, "w") as f:
                e = f.create_group("entry")
                e.attrs["NX_class"] = "NXentry"
                e["title"] = title or f"run {self.number}"
                e["start_time"] = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
                e["duration"] = float(t)
                e["sample/name"] = smp["name"]
                e["sample/rotation_angle"] = float(state["stage_rot"])
                e["sample/x_translation"] = float(state.get("_stage_x", state["stage_x"]))
                cam = e.create_group("instrument/camera")
                cam.attrs["NX_class"] = "NXdetector"
                cam.attrs["mode"] = "tof histogram"
                for k in ("shutter", "choppers", "diffuser", "position", "lens"):
                    cam.attrs[k] = str(state[k])
                cam.attrs["pinhole_m"] = float(state["pinhole"])
                cam.attrs["detector_distance_m"] = float(state.get("detector_distance", tw.DET_DIST))
                cam.attrs["wfm_delta_m"] = float(state["wfm_delta"])
                d = cam.create_dataset("data", data=self.last_cube, compression="gzip")
                d.attrs["units"] = "counts"
                d.attrs["axes"] = "wavelength, y, x"
                cam["wavelength"] = edges
                cam["wavelength"].attrs["units"] = "angstrom"
                cam["x_pixel_offset"] = np.linspace(FIELD_[0], FIELD_[1], pixels + 1)[:-1] + (FIELD_[1] - FIELD_[0]) / (2 * pixels)
                cam["y_pixel_offset"] = np.linspace(FIELD_[2], FIELD_[3], pixels + 1)[:-1] + (FIELD_[3] - FIELD_[2]) / (2 * pixels)
                e["instrument/source/proton_charge"] = float(charge.sum())
        self._log("tof_image", dict(t=t, title=title, file=os.path.basename(out_file) if out_file else None,
                                    pixels=pixels, n_counts=self.last_n_counts, charge_uC=round(float(charge.sum()), 1),
                                    state=self.status(), compute_time=round(time.time() - t0, 1)))
        return out_file

    def polarization_matrix(self, t, title="", pixels=128, n_lam=16, progress=None):
        """The 18 measurements of the full polarization matrix: spin in along ±x, ±y, ±z, analyzer along x, y, z, t
        seconds each (polarizer in). Returns {(spin_in, spin_out): file}. progress(k, 18, file) after each one."""
        files, k = {}, 0
        self.move(polarizer="in", shutter="open")
        for j in "xyz":
            for i in ("+x", "-x", "+y", "-y", "+z", "-z"):
                self.move(spin_in=i, spin_out=j)
                files[(i, j)] = self.polarimetry(t, title=f"{title} {i} {j}".strip(), pixels=pixels, n_lam=n_lam)
                k += 1
                if progress:
                    progress(k, 18, files[(i, j)])
        return files

    def camera_spectrum(self, n=80):
        """(λ [Å], weights) of the neutrons the camera sees in the current beam (chopper mode, pinhole): the spectrum
        an image of the integrating camera averages over (odin_radiography.effective_sigma)."""
        from odin_nexus import efficiency
        model = self.model(dict(self.status(), shutter="open"))
        lamS = model.S["lam"].astype(float)
        edges = np.linspace(lamS.min(), lamS.max() + 1e-9, n + 1)
        w = np.histogram(lamS, edges, weights=model.r * efficiency(lamS, 8.0))[0]
        return 0.5 * (edges[1:] + edges[:-1]), w

    def tomography(self, angles, t, title="tomography", progress=None, pixels=128):
        """Camera images at each stage_rot of `angles` (degrees), t seconds each; returns the files.
        progress(k, n, file): after each image.
        Any number of angles and any step: the twin sets no cap on the projections (real tomographies use a few
        hundred to a few thousand over 180°); a real rotation stage turns in steps of about 0.001-0.01° (to check
        with the ODIN team). All the angles are checked against the limits of stage_rot before the first image."""
        angles = [float(a) for a in angles]
        if not angles:
            raise ValueError("tomography: no angle given")
        for a in (min(angles), max(angles)):
            self.devices["stage_rot"].check(a)
        files = []
        # the maps of a large scene (the meteorite: thousands of grains, 6 s per new angle; her night of 45 projections
        # took 9 min, 2026-12-18) are computed ahead, in MAP_WORKERS processes: each image waits only for its own map
        pool, futs = self._warm_maps(angles)
        try:
            for k, a in enumerate(angles):
                if k in futs:
                    try:
                        futs[k].result()
                    except Exception:                    # noqa: BLE001  (the image computes its map itself)
                        pass
                self.move(stage_rot=float(a))
                files.append(self.camera(t, title=f"{title} rot={float(a):g}", pixels=pixels))
                if progress is not None:
                    progress(k + 1, len(angles), files[-1])
        finally:
            if pool is not None:
                pool.shutdown(wait=False, cancel_futures=True)
        return files

    def _warm_maps(self, angles):
        """(pool, {index: future}) computing the maps of the angles not yet on disk, for a built-in scene sample;
        (None, {}) otherwise (few bodies, a student's own sample, one angle)."""
        state = self._physical(self.status())
        name = state.get("sample")
        smp = SAMPLES.get(name)
        if MAP_WORKERS < 1 or len(angles) < 3 or not smp or state.get("shutter") != "open":
            return None, {}
        vols = _operando_volumes(smp, state.get("cycle_time", 0.0))
        if not hasattr(vols, "scene") or sum(1 for _ in vols.scene.walk()) <= hy.MAP_CACHE_MIN:
            return None, {}
        import concurrent.futures as cf
        try:
            pool = cf.ProcessPoolExecutor(max_workers=min(MAP_WORKERS, max(1, (os.cpu_count() or 2) - 2)))
            futs = {k: pool.submit(warm_scene_map, name, state["stage_x"], float(a), field_half(state))
                    for k, a in enumerate(angles)}
        except Exception:                                # noqa: BLE001  (no processes: as before)
            return None, {}
        return pool, futs

    def _image(self, counts):
        f = self._field
        return np.histogram2d(counts["y"], counts["x"], bins=128, range=[f[2:], f[:2]])[0]

    @staticmethod
    def _toa(counts):
        """Spectrum of arrival times after the last pulse (as event_time_offset in the file: the time since the
        emitting pulse, modulo the pulse period; the frames start on a pulse)."""
        return np.histogram(np.mod(np.asarray(counts["t"], float) * 1e3, 1e3 / nx.PULSE_HZ), bins=TOA_BINS,
                            range=(0, 1e3 / nx.PULSE_HZ))[0]

    def _fill(self, img, t, progress):
        """The image of an exposure of t seconds shown while it builds up (the camera of the panel): the counts of each
        pixel shared among 4 to 15 steps (binomial draws: the same as independent Poisson images of the steps, added,
        and the same image in the end), each step shown at its time (real time, at most MAX_WALL_S: as _in_slices);
        Stop (cancel) ends it at once, and nothing is written."""
        n = int(min(15, max(4, round(t / 2))))
        wall = min(t, MAX_WALL_S)
        rest = np.asarray(img, dtype=np.int64)
        cum = np.zeros_like(rest)
        t0 = time.time()
        for k in range(n):
            self._check()
            part = rest if k == n - 1 else self.rng.binomial(rest, 1.0 / (n - k))
            rest = rest - part
            cum = cum + part
            self._stop.wait(max(0.0, t0 + wall * (k + 1) / n - time.time()))
            self._check()
            progress(cum, t * (k + 1) / n, t, "counting")
        progress(cum, t, t, "writing")

    def _in_slices(self, draw, t, progress):
        """draw(dt) -> counts of dt seconds. Without progress: one draw. With progress: the counting time in slices
        (about 2 s, 4 to 15 slices), the image and the spectrum shown after each, never ahead of the clock (the count
        lasts t, as on the instrument, but at most MAX_WALL_S of real time: a long count is played faster, so that a
        student never waits 25 minutes before a page (her remark of 2026-11-26); longer if drawing the neutrons is
        slower), then the slices put together."""
        if progress is None:
            return draw(t)
        n = int(min(15, max(4, round(t / 2))))
        wall = min(t, MAX_WALL_S)
        parts, image, toa = [], np.zeros((128, 128)), np.zeros(TOA_BINS)
        t0 = time.time()
        for k in range(n):
            self._check()
            c = draw(t / n)
            # in real time, as on the instrument; a Stop (cancel) ends the wait at once
            self._stop.wait(max(0.0, t0 + wall * (k + 1) / n - time.time()))
            self._check()
            parts.append(c)
            image += self._image(c)
            toa += self._toa(c)
            progress(image, toa, t * (k + 1) / n, t, "counting")
        out = {key: (np.concatenate([p[key] for p in parts]) if isinstance(parts[0][key], np.ndarray) else parts[0][key])
               for key in parts[0]}
        return out

    def beam_used(self):
        """Counting time with the shutter open spent so far in this session [s] (from the log)."""
        used = 0.0
        if os.path.isfile(self.log_file):
            for line in open(self.log_file, encoding="utf-8"):
                e = json.loads(line)
                if e["action"] in ("count", "camera") and e["details"]["state"]["shutter"] == "open":
                    used += e["details"]["t"]
        return used

    def _apply_faults(self, counts, t):
        """Hidden detector faults (troubleshooting exercises)."""
        if "hot_pixels" in self.faults:            # a few noisy pixels: many counts, random times, no λ
            rng = np.random.default_rng(7)         # always the same pixels
            hot = rng.uniform(self._field[0], self._field[1], (6, 2))
            n = int(2000 * t)
            k = self.rng.integers(0, len(hot), n)
            counts = dict(counts, x=np.r_[counts["x"], hot[k, 0].astype(np.float32)],
                          y=np.r_[counts["y"], hot[k, 1].astype(np.float32)],
                          t=np.r_[counts["t"], self.rng.uniform(0, 1 / nx.PULSE_HZ, n)],
                          lam=np.r_[counts["lam"], np.full(n, np.nan, dtype=np.float32)])
        if "dead_region" in self.faults:           # a dead corner of the detector (e.g. a damaged chip)
            c = 0.003 * self._field[1] / FIELD[1]          # the same corner of the detector, whatever the lens
            keep = ~((counts["x"] > c) & (counts["y"] > c))
            counts = dict(counts, **{k: counts[k][keep] for k in ("x", "y", "t", "lam")})
        return counts

    def scan(self, device, values, t, title=""):
        """Like NICOS scan(): for each value, moves the device then counts t seconds. Returns the list of files.
        Example: odin.scan("stage_rot", np.arange(0, 180, 3), 10)."""
        self.devices[device].check(values[0])
        files = []
        for v in values:
            if isinstance(v, (int, float, np.floating, np.integer)) and not isinstance(v, bool):
                v = float(v)
            self.move(**{device: v})
            label = f"{device}={v:g}" if isinstance(v, float) else f"{device}={v}"
            files.append(self.count(t, title=f"{title} {label}".strip()))
        return files

    # ------------------------------------------------------------------ engine (also called, later, by NICOS)
    def simulate(self, state):
        """McStas event file (weights in n/s) for a device state; None if the shutter is closed (only the detector
        background remains). Each configuration is simulated once (disk cache)."""
        if state["shutter"] == "closed":
            return None
        back = self._instrument(state["sample"], state)
        tag, mcpl = self._upstream(state)
        runner = tw.Runner(back, f"{RUN_ROOT}/mcstas/{state['sample']}_{'focus' if self.focus else 'phys'}_"
                                 f"{tag}_c{self.copies}{config_tag(state)}", mpi=self.mpi)
        name = (f"D{state['pinhole']:.3f}_x{state['stage_x']:+.4f}_rot{state['stage_rot']:+.2f}_"
                f"diff{int(state['diffuser'] == 'in')}")
        if not runner.complete(runner.folder(name)):
            print(f"McStas simulation of configuration {tag} {name} (once, then cached)...")
        folder = runner.run(name, 1, mcpl_file=mcpl, repeat=self.repeat, D=state["pinhole"],
                            sample_x=state["stage_x"], sample_rot=state["stage_rot"],
                            use_diffuser=int(state["diffuser"] == "in"))
        return tw.mcpl_path(folder, "events")

    def model(self, state):
        """Hybrid open-beam model for (chopper mode, D, diffuser): built from the full McStas simulation of the open
        beam (sample out, stage_x = 0.5 m), once, then cached."""
        tag, mcpl = self._upstream(state)
        key = (tag, state["pinhole"], state["diffuser"], config_tag(state))
        if key not in self._models:
            # Open beam: the sample is out of the beam, so the reference sample instrument is used for every sample
            events_ob = self.simulate(dict(state, stage_x=0.5, stage_rot=0.0, sample=REFERENCE_SAMPLE))
            self._models[key] = hy.HybridModel(mcpl, state["pinhole"], events_ob, field=field_of(state),
                                               cache_dir=f"{RUN_ROOT}/hybrid/{tag}",
                                               lam=LAM_RANGE[state["choppers"]], z_sample=z_sample_of(state),
                                               tag=config_tag(state))
        m = self._models[key]
        m.det_dist = float(state.get("detector_distance", tw.DET_DIST))
        return m

    def _instrument(self, sample, state=None):
        """The McStas instrument of a sample, for the measuring position and lens of the state (default: position 1,
        zoom lens; another setting is another instrument: its name ends with config_tag)."""
        state = state or {}
        vols = self.samples()[sample]["volumes"]
        key = (sample, repr(vols), config_tag(state))
        if key not in self._back:
            os.makedirs(BUILD, exist_ok=True)
            shutil.copy(os.path.join(COMPONENTS, "Graphite_Diffuser_focus.comp"), BUILD)   # McStas searches BUILD
            # the name carries a fingerprint of the geometry: a sample changed under the same name is simulated again
            tag = sample if sample in SAMPLES else f"{sample}_{hashlib.md5(repr(vols).encode()).hexdigest()[:6]}"
            focus = focus_of(state)
            self._back[key] = tw.build_back(
                f"ODIN_twin_{tag}_{'focus' if self.focus else 'phys'}{config_tag(state)}", BUILD,
                sample=_with_rotation(_union_boxes(vols)), det_size=window_of(state),
                diffuser=not self.focus,
                before_sample=(lambda instr: _focused_diffuser(instr, focus)) if self.focus else None,
                sample_monitors=True,   # monitors needed: Runner.complete() checks their data
                z_sample=z_sample_of(state))
        return self._back[key]

    def _upstream(self, state):
        """(short tag, MCPL file) of the precomputed upstream part for the chopper mode of the state."""
        mode = state["choppers"]
        delta = round(float(state["wfm_delta"]), 2) if mode == "wfm" else None
        if (mode, delta) not in FRONTS:
            raise ValueError(f"no precomputed upstream part for {mode} δ={delta}; available: {list(FRONTS)}")
        tw_delta, n = FRONTS[(mode, delta)]
        folder = tw.front_folder(mode, n, tw_delta)
        if not tw.Runner.complete(folder):
            raise RuntimeError(f"upstream part missing: {folder} (compute it with "
                               f"odin_mcstas.front({mode!r}, {n:.0e}, wfm_delta={tw_delta}))")
        tag = f"wfm{delta:.2f}_N{n:.0e}" if mode == "wfm" else f"{mode}_N{n:.0e}"
        return tag, tw.mcpl_path(folder, "guide_exit")

    # ------------------------------------------------------------------ files, log
    @staticmethod
    def nexus_template():
        """The real ODIN file the twin's files are made from (also the template of the ESS file-writer, filewriter/)."""
        return nx.template_file()

    @staticmethod
    def nexus_static(f):
        """The static changes the twin makes to the real file in each of its files (f: h5py file open for writing);
        used for the template of the ESS file-writer (filewriter/twin_filewriter.make_template)."""
        nx._replace(f[f"{nx.DET}/transformations"], "translation", np.float64(tw.DET_DIST))
        nx._replace(f["entry"], "experiment_description", b"ACCESS digital twin (McStas simulation)")

    def nexus_logs(self, state=None):
        """{path of the device in the file: value} of the settings, as count() writes them in each file: the values the
        twin publishes at the start of a job of the ESS file-writer (as the EPICS forwarder)."""
        st = state or self.status()
        settings = self._nexus_settings() | nx.chopper_settings(st["choppers"], st["wfm_delta"])
        return {f"entry/instrument/{k}": v for k, v in settings.items()}

    def _nexus_settings(self):
        """{device path in the file: value}. At position 2 the sample sits on the second sample stage of ODIN: its
        motors are written to spst2_* instead of spst1_*."""
        out = {}
        stage2 = int(self.devices["position"].value) == 2
        for d in self.devices.values():
            if d.nexus is None:
                continue
            v = d.to_nexus(d.value) if d.to_nexus else d.value
            for path in (d.nexus if isinstance(d.nexus, tuple) else (d.nexus,)):
                out[path.replace("spst1_", "spst2_") if stage2 else path] = v
        # the proton beam, in the logs of the accelerator of the real file (energy in keV, flat-top current in mA)
        import source_power
        out["source/energy"] = int(round(source_power.proton_energy_gev(self.power_mw) * 1e6))
        out["source/flat_top_current"] = source_power.PEAK_MA
        return out

    def _last_number(self):
        import twin_files                      # (the numbers of deleted files are not given again)
        return twin_files.last_number(self.folder, "odin_")

    def _log(self, action, details):
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(time=_dt.datetime.now().isoformat(timespec="seconds"), action=action,
                                    details=details), ensure_ascii=False) + "\n")
