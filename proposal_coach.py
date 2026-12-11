"""Proposal coach: helps a future ESS user plan a beamtime proposal, with numbers computed by the twin.

Two tools, in the free beamtime starter notebooks (gen_free_beamtime.py) and usable in any beamtime notebook:

  B. "How long would this take at ESS?" (beam time estimator). The student chooses a sample (library or their own),
     the precision they want, the region or Q range, the configuration, radiographs (images per sample) or a
     tomography (projections over 180°, one image per angle), the open beam (sets of M images, repeated) and the
     number of samples. The twin
     gives the real flux of that configuration (ODIN: the hybrid model of the open beam, i.e. all the McStas neutrons
     of the official model passing the pinhole, with the detector efficiency; LoKI: the McStas neutrons scattered by
     the sample model, per Q bin, with the masks of the detector), and the sample's transmission (ODIN: NCrystal cross
     sections and the exact path lengths of the hybrid model). Poisson statistics then give the counting time per
     image; overheads (start, sample changes, alignment, chopper changes, readout of each image, rotation steps, open
     beams and darks, beam interruptions through the availability of the source) are added: they are assumptions,
     written in the page and in the saved plan, to be checked with the instrument scientists. Output: a table per
     step, the total in hours and in 8-hour shifts, a sentence for the "beam time request" section of a proposal,
     saved as markdown in the proposal folder (<TWIN_RUN_ROOT>/data/<instr>/<proposal>/proposal_plan.md).
  A. "What should I measure first?" (strategy advisor, ODIN). The funnel used by instrument scientists: (1) a short
     survey with the integrating camera in natural mode (the most neutrons, all the wavelengths added) to find where
     the contrast is, (2) a spectrum
     in natural mode on one region (are there Bragg edges, where?), (3) the fine measurement (WFM) only around the
     edge that matters. Each step is simulated by the twin on the student's sample (hybrid mode, short counts) and
     compared with "WFM from the start" for the same beam time.

Rules: every number comes from the twin (never typed in), every assumption is written next to the result.

    import proposal_coach
    proposal_coach.coach("odin", "900001")          # widgets: the estimator, then the strategy advisor
    p = proposal_coach.OdinPlanner()                 # the computations alone (tests, validation)
    p.time_for_noise("iron_plate", dict(choppers="wfm", wfm_delta=0.30, pinhole=0.03), 0.01, side_mm=0.11)
"""
import datetime
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, "odin"), os.path.join(HERE, "loki")):
    if _p not in sys.path:
        sys.path.append(_p)

SHIFT_H = 8.0                     # ESS allocates beam time in shifts of 8 hours

# --------------------------------------------------------------------------- overheads (assumptions)
# Fixed times that are not counting. They are NOT computed by the twin: they are typical values of neutron imaging
# and SANS beamlines (sample change through the hutch door with its search and interlock, a few quick images to
# align, chopper spin-up and phasing), to be checked with the instrument scientists of ESS before a real proposal.
# Each: (key, label, value, unit, why). The student can change them in the page.
# Audit of 2026-11-27 (the totals looked too short): every step of a real imaging beamtime that is not counting is
# listed, with a value that is an ASSUMPTION to check with the ODIN team. Orders of magnitude from neutron imaging
# beamlines: a tomography at ICON (PSI) of 2700 projections x 10 s = 7.5 h of exposure alone (dark-field tomography,
# PMC6976693), the NWA 7034 meteorite at ICON 1125 projections x 4 min = 75 h (Naver et al.), rocks 720 projections
# x 30 s = 6 h (Solid Earth 7, 1281, 2016); per projection the rotation stage moves and settles, the camera reads
# out and the file is written (a few seconds, no published ODIN value). ESS accelerator requirement: beam available
# more than 95 % of the scheduled time (ESS requirements 2012, RAMI studies); 90 % assumed for the first years.
ODIN_OVERHEADS = [
    ("setup_h", "Start of the experiment (handover, safety briefing at the instrument, camera focus and resolution "
     "check with a test pattern, first test images)", 2.0, "h", "once per beamtime"),
    ("change_min", "Sample change (open the hutch, mount, search of the hutch, close)", 15.0, "min", "per sample"),
    ("align_min", "Alignment of each sample (quick images, move it into the field of view)", 15.0, "min",
     "per sample"),
    ("tomo_align_min", "Alignment for a tomography (rotation axis centered on the camera, sample inside the field "
     "at 0, 90 and 180°)", 30.0, "min", "per tomography"),
    ("chopper_min", "Change of chopper mode (spin up or down, phasing)", 20.0, "min",
     "per block of measurements in another chopper mode"),
    ("image_s", "Each image: camera readout, file written, control system (no beam counted meanwhile)", 2.0, "s",
     "per image (sample, open beam and dark)"),
    ("rotate_s", "Each projection of a tomography: rotation step of the stage and settling", 2.0, "s",
     "per projection"),
    ("ob_move_min", "Each open-beam set: sample moved out of the beam (stage at 500 mm) and back", 2.0, "min",
     "per open-beam set"),
    ("availability_pct", "Beam availability: share of the scheduled time with beam (ESS requirement > 95 %; "
     "lower in the first years)", 90.0, "%", "the whole beamtime"),
]
LOKI_OVERHEADS = [
    ("setup_h", "Start of the experiment (handover, safety, check of the configuration)", 1.0, "h",
     "once per beamtime"),
    ("load_min", "Loading the cells into the sample changer (hutch access)", 15.0, "min", "per block"),
    ("change_min", "Change of sample (the sample changer moves)", 1.0, "min", "per measurement"),
    ("config_min", "Change of configuration (collimation, detector carriage)", 20.0, "min", "per block"),
    ("trans_min", "Transmission measurement of each sample and solvent", 2.0, "min", "per sample and solvent"),
    ("empty_min", "Empty beam (direct beam, transmission reference)", 5.0, "min", "per block"),
    ("dark_min", "Blocked beam (background of the detector and the hall)", 10.0, "min", "per block"),
    ("min_count_s", "Shortest useful measurement (a shorter count is not practical, and the transmission and "
     "background need their own statistics)", 60.0, "s", "per sample and solvent"),
    ("availability_pct", "Beam availability: share of the scheduled time with beam (ESS requirement > 95 %; "
     "lower in the first years)", 90.0, "%", "the whole beamtime"),
]


def with_availability(rows, pct):
    """The rows plus the time lost to beam interruptions: the beam is there pct % of the scheduled time, so the
    beamtime to ask for is (sum of the rows) / (pct / 100)."""
    if not rows or pct >= 100:
        return list(rows)
    s = sum(t for _, t, _ in rows)
    lost = s * (100.0 / pct - 1.0)
    return list(rows) + [(f"Beam interruptions (beam {pct:g} % of the time)", lost,
                          f"assumption: {hours(s):.2f} h / {pct / 100:g} − {hours(s):.2f} h")]
NAMES = {"odin": "ODIN", "loki": "LoKI"}


def _overheads(table, changes=None):
    d = {k: v for k, _, v, _, _ in table}
    d.update(changes or {})
    return d


def hours(seconds):
    return seconds / 3600.0


def shifts(seconds):
    """Number of 8-hour shifts to ask for (rounded up)."""
    return int(np.ceil(seconds / 3600.0 / SHIFT_H - 1e-9))


def shifts_text(seconds, long=False):
    n = shifts(seconds)
    return f"{n} shift{'s' if n > 1 else ''} of 8 {'hours' if long else 'h'}"


def fmt_time(s):
    """A time for people: 45 s, 12 min, 3.4 h."""
    if s < 10:
        return f"{s:.2g} s"
    if s < 90:
        return f"{s:.0f} s"
    if s < 5400:
        return f"{s / 60:.0f} min"
    return f"{s / 3600:.1f} h"


def power_now():
    try:
        import source_power
        return float(source_power.current())
    except Exception:            # noqa: BLE001
        return 2.0


def proposal_folder(instr, proposal, year=None):
    """<TWIN_RUN_ROOT>/data/<instr>/<proposal>: the folder of a proposal (its raw/ data are inside), as the ESS fork of
    NICOS (no year folder; year: ignored, kept for older callers)."""
    import user_office
    return user_office.proposal_folder(instr, proposal)


# =========================================================================== ODIN
ODIN_FIELD_MM = 14.1           # the field of view of the zoom lens (Timepix3 of the ESS file template)
ODIN_PIXELS_MM = {"55 µm (fine pixel, Timepix3 x 16)": 0.055, "110 µm (the 128 x 128 image of the twin)": 0.110,
                  "0.25 mm": 0.25, "0.5 mm": 0.5, "1 mm (a small region)": 1.0, "2 mm (a region)": 2.0,
                  "5 mm (a large region)": 5.0}
# detector background: event mode (Timepix3: gamma rays and fast neutrons, odin_nexus._background) and integrating
# camera (dark signal of the sCMOS: 2 counts per second per 110 µm pixel, HybridModel.image)
TPX_BACKGROUND = 0.05          # counts / s / mm²
CAMERA_DARK = 2.0 / 0.110 ** 2  # counts / s / mm²


def odin_resolution(choppers, wfm_delta=0.30):
    """Relative wavelength resolution (standard deviation / λ) of a chopper mode at position 1: the values of the
    twin (VirtualOdin.tof_image, checked event by event against essimaging, odin/README § 9.6)."""
    if choppers == "wfm":
        return 0.0019 * float(wfm_delta) / 0.30
    if choppers == "natural":
        return 0.02
    return None                # another mode: no wavelength from the time of flight


def odin_detector(cfg):
    """The detector of a configuration: "camera" when cfg asks for it (detector="camera": the integrating camera,
    radiography and tomography, all the wavelengths added, no time of flight, no rate limit), else "timepix" (the
    Timepix3, time of flight). Since 2026-11-30 the camera is planned in the natural mode (the white beam, every
    chopper stopped, was removed from the twin: it would most likely not be allowed at ESS)."""
    return cfg.get("detector", "timepix")


class OdinPlanner:
    """The numbers of the ODIN estimator, from the hybrid model of the twin (no widgets)."""

    def __init__(self, proposal=None, year=None):
        import odin_virtual as ov
        self.ov = ov
        self.proposal = proposal
        self._o = None
        self._spectra = {}
        self.raw = f"{proposal_folder('odin', proposal, year)}/raw" if proposal else None

    # -- the twin
    def instrument(self):
        """A VirtualOdin that knows the student's samples (of the proposal) and never writes in their logbook."""
        if self._o is None:
            ov = self.ov
            raw = self.raw
            sl = ov.sl

            class _CoachOdin(ov.VirtualOdin):
                def samples(self):
                    out = dict(ov.SAMPLES)
                    if raw:
                        for n, spec in sl.load("odin", raw).items():
                            if spec["source"] == "student" and n not in out and not sl.validate("odin", spec):
                                out[n] = ov._odin_sample(spec)
                    self.devices["sample"].choices = (ov.EMPTY,) + tuple(out)
                    return out

                def _log(self, action, details):        # the coach's previews are not measurements
                    pass

                def _last_number(self):
                    return 0

            self._o = _CoachOdin(session="proposal_coach")
        return self._o

    def samples(self):
        return self.instrument().samples()

    def state(self, cfg):
        """A full device state from a partial configuration (choppers, wfm_delta, pinhole, diffuser)."""
        o = self.instrument()
        st = dict(o.status(), shutter="open", diffuser="in", position=1, lens="zoom", stage_x=0.0, stage_rot=0.0)
        st.update({k: v for k, v in cfg.items() if k != "detector"})
        if st["choppers"] != "wfm":
            st["wfm_delta"] = 0.30
        return st

    def configurations(self):
        """[(label, cfg, ready)]: the settings of the twin; ready = its open-beam model is computed already (else the
        first use runs McStas once, about 2 min)."""
        out = []
        for (mode, delta) in self.ov.FRONTS:
            for D in (0.01, 0.02, 0.03, 0.04):
                ready = os.path.isfile(f"{self.ov.RUN_ROOT}/hybrid/{self._tag(mode, delta)}/"
                                       f"model_D{D:.3f}_D{D:.3f}_x+0.5000_rot+0.00_diff1.npz")
                cfg = dict(choppers=mode, wfm_delta=delta if delta else 0.30, pinhole=D)
                lab = (f"WFM, discs {delta:.2f} m apart" if mode == "wfm" else mode) + f", pinhole {D * 1000:.0f} mm"
                out.append((lab, cfg, ready))
        return out

    def _tag(self, mode, delta):
        st = self.state(dict(choppers=mode, wfm_delta=delta or 0.30))
        return self.instrument()._upstream(st)[0]

    def model(self, cfg):
        return self.instrument().model(self.state(cfg))

    # -- the beam
    def spectrum(self, cfg, lam_edges=None, power_mw=None):
        """Open beam counted in the whole field of view: (λ edges [Å], counts / s per bin), detector efficiency and
        source power included (the McStas weights are for 2 MW)."""
        key = (cfg["choppers"], round(float(cfg.get("wfm_delta", 0.30)), 2), round(float(cfg["pinhole"]), 3))
        if key not in self._spectra:
            from odin_nexus import efficiency
            m = self.model(cfg)
            lam = m.S["lam"].astype(float)
            fine = np.arange(0.3, 20.0001, 0.001)
            c = np.histogram(lam, fine, weights=m.r * efficiency(lam))[0]
            k = np.nonzero(c)[0]
            self._spectra[key] = (fine, np.r_[0.0, np.cumsum(c)], fine[k[0]], fine[k[-1] + 1])
        fine, cum, lo, hi = self._spectra[key]
        if lam_edges is None:
            lam_edges = np.arange(np.floor(lo * 100) / 100, hi + 0.01, 0.01)
        c = np.diff(np.interp(lam_edges, fine, cum))
        return np.asarray(lam_edges, float), c * (power_now() if power_mw is None else power_mw) / 2.0

    def region_share(self, cfg, center_mm=(0.0, 0.0), side_mm=1.0, n=21):
        """Share of the open beam of the field of view that falls in a square region (the beam profile of the
        hybrid model, f(x, y), integrated)."""
        import odin_hybrid as hy
        m = self.model(cfg)
        x0, x1, y0, y1 = m.field
        g = np.linspace(x0, x1, 141)
        X, Y = np.meshgrid(g, g)
        tot = np.clip(hy.profile(m.c_f, X.ravel(), Y.ravel()), 0, None).mean() * (x1 - x0) * (y1 - y0)
        h = side_mm * 1e-3 / 2
        gx = center_mm[0] * 1e-3 + np.linspace(-h, h, n)
        gy = center_mm[1] * 1e-3 + np.linspace(-h, h, n)
        X, Y = np.meshgrid(gx, gy)
        reg = np.clip(hy.profile(m.c_f, X.ravel(), Y.ravel()), 0, None).mean() * (2 * h) ** 2
        return float(reg / tot)

    def transmission(self, sample, lam, center_mm=(0.0, 0.0), side_mm=1.0, n=7, stage_rot=0.0):
        """Mean transmission of the sample over a square region, for each wavelength of lam (Beer-Lambert with the
        NCrystal cross-sections and the exact path lengths: the hybrid model of the twin)."""
        import odin_hybrid as hy
        lam = np.asarray(lam, float)
        if sample in (None, "", self.ov.EMPTY):
            return np.ones_like(lam)
        smp = self.samples()[sample]
        T = hy.volumes_transmission(self.ov._operando_volumes(smp, 0.0), 0.0, stage_rot)
        h = side_mm / 2
        g = np.linspace(-h, h, n) if n > 1 else np.zeros(1)
        X, Y = np.meshgrid(center_mm[0] + g, center_mm[1] + g)
        X, Y = X.ravel() * 1e-3, Y.ravel() * 1e-3
        out = np.zeros(lam.size)
        for j in range(0, lam.size, 400):
            lj = lam[j:j + 400]
            v = T(np.repeat(X, lj.size), np.repeat(Y, lj.size), np.tile(lj, X.size)).reshape(X.size, lj.size)
            out[j:j + 400] = v.mean(axis=0)
        return out

    def transmission_map(self, sample, cfg, n=64, power_mw=None):
        """Transmission averaged over the counted spectrum (the contrast of a camera image), on n x n points of
        the field: what the survey shows (with no noise)."""
        import odin_hybrid as hy
        e, c = self.spectrum(cfg, np.arange(0.5, 15.0, 0.25), power_mw)
        lc = 0.5 * (e[1:] + e[:-1])
        k = c > 0
        smp = self.samples()[sample]
        T = hy.volumes_transmission(self.ov._operando_volumes(smp, 0.0), 0.0, 0.0)
        h = ODIN_FIELD_MM / 2 * 1e-3
        g = np.linspace(-h, h, n)
        X, Y = (a.ravel() for a in np.meshgrid(g, g))
        img = sum(w * T(X, Y, np.full(X.size, l)) for l, w in zip(lc[k], c[k])) / c[k].sum()
        return img.reshape(n, n)

    # -- statistics
    def counts(self, sample, cfg, side_mm, center_mm=(0.0, 0.0), band=None, power_mw=None):
        """Count rates in a square region [counts / s]: e (sample in), o (open beam), b (detector background)."""
        edges, c = self.spectrum(cfg, power_mw=power_mw)
        lc = 0.5 * (edges[1:] + edges[:-1])
        if band:
            k = (lc >= band[0]) & (lc < band[1])
            lc, c = lc[k], c[k]
        k = c > 0
        lc, c = lc[k], c[k]
        share = self.region_share(cfg, center_mm, side_mm)
        T = self.transmission(sample, lc, center_mm, side_mm)
        o = float(c.sum() * share)
        e = float((c * T).sum() * share)
        bg = (CAMERA_DARK if odin_detector(cfg) == "camera" else TPX_BACKGROUND) * side_mm ** 2
        return dict(e=e, o=o, b=bg, T=e / o if o > 0 else np.nan, share=share)

    @staticmethod
    def noise(r, t, ob_ratio=1.0):
        """Relative noise of the transmission T = E / O for a count of t seconds with the sample and ob_ratio · t of
        open beam (the dark is subtracted; measured long, its own noise is neglected)."""
        e, o, b = r["e"], r["o"], r["b"]
        return float(np.sqrt((e + b) / (t * e ** 2) + (o + b) / (ob_ratio * t * o ** 2)))

    @staticmethod
    def time_from_rates(r, p, ob_ratio=1.0):
        """Counting time with the sample [s] for a relative noise p of the transmission (inverse of noise())."""
        e, o, b = r["e"], r["o"], r["b"]
        return float(((e + b) / e ** 2 + (o + b) / (ob_ratio * o ** 2)) / p ** 2)

    def time_for_noise(self, sample, cfg, p, side_mm=0.11, center_mm=(0.0, 0.0), band=None, ob_ratio=1.0,
                       power_mw=None):
        r = self.counts(sample, cfg, side_mm, center_mm, band, power_mw)
        return self.time_from_rates(r, p, ob_ratio), r

    def sample_width_mm(self, sample):
        """Width of the sample seen by the camera at any rotation angle: the diameter of the circle swept by its
        volumes about the vertical axis (x, z plane), at most the field of view."""
        try:
            r = 0.0
            for v in self.samples()[sample]["volumes"]:
                (cx, _, cz), (sx, _, sz) = v[1], v[2]
                r = max(r, np.hypot(abs(cx) + sx / 2, abs(cz) + sz / 2))
            return float(min(2 * r * 1e3, ODIN_FIELD_MM)) if r > 0 else ODIN_FIELD_MM
        except Exception:                          # noqa: BLE001
            return ODIN_FIELD_MM

    @staticmethod
    def projections_needed(width_mm, pixel_mm):
        """Projections over 180° for a reconstruction without angular undersampling (streaks): the outer pixels of
        the slice must move by at most one pixel between two angles, N = (π/2) x (width / pixel) (the usual rule
        of parallel-beam tomography, Kak and Slaney, ch. 5)."""
        return int(np.ceil(np.pi / 2 * width_mm / pixel_mm))

    def blur_mm(self, cfg, detector_distance=0.05, scintillator_mm=0.1):
        """Smallest detail (FWHM of the blur, mm): geometric blur l·D/L of the pinhole (a uniform spot of width
        l·D/L, standard deviation l·D/L/√12) and the light spread in the scintillator, as in the hybrid model."""
        L = self.ov.tw.POSITIONS[1] - self.ov.tw.Z_PINHOLE
        geo = detector_distance * cfg["pinhole"] / L
        return dict(L=L, L_over_D=L / cfg["pinhole"], geometric_mm=geo * 1e3,
                    fwhm_mm=2.355 * np.hypot(geo / np.sqrt(12), scintillator_mm * 1e-3) * 1e3)

    # -- Bragg edges
    def edges(self, sample, center_mm=(0.0, 0.0), side_mm=1.0, lam_range=(1.0, 9.0), min_jump=0.01):
        """Bragg edges seen in the transmission of the region: [(λ [Å], relative jump of T)], strongest first (an edge
        is where T jumps up with λ: past λ = 2 d, the planes d stop reflecting)."""
        lam = np.arange(lam_range[0], lam_range[1], 0.002)
        T = self.transmission(sample, lam, center_mm, side_mm, n=5)
        lnT = np.log(np.clip(T, 1e-12, None))
        d = lnT[3:] - lnT[:-3]                                   # rise over 6 mÅ
        out = []
        for i in np.argsort(-d):
            if d[i] < min_jump:
                break
            l0 = lam[i + 2]
            if all(abs(l0 - l) > 0.08 for l, _ in out):
                out.append((float(l0), float(np.exp(d[i]) - 1)))
            if len(out) >= 8:
                break
        return out

    def edge_model(self, sample, cfg, lam0, center_mm=(0.0, 0.0), side_mm=1.0, half_window=None, step=0.004):
        """What a fit of an edge sees: the transmission of the region around λ0, smoothed by the resolution of the
        chopper mode. Returns (λ grid, function M(θ) of the parameters θ = (ε, ln A, slope, width factor)) where ε
        moves the edge to λ0 (1 + ε) (a strain), A and the slope a smooth change of the level, the width factor the
        resolution."""
        from scipy.ndimage import gaussian_filter1d
        rel = odin_resolution(cfg["choppers"], cfg.get("wfm_delta", 0.30))
        if rel is None:
            raise ValueError("this chopper mode has no wavelength resolution: choose the natural or WFM mode")
        sig = rel * lam0
        hw = half_window or max(0.15, 6 * sig)
        lam = np.arange(lam0 - hw, lam0 + hw + step / 2, step)
        fine_step = min(step, sig / 4) / 2
        fine = np.arange(lam0 - hw - 8 * sig - 0.02, lam0 + hw + 8 * sig + 0.02, fine_step)
        Tf = self.transmission(sample, fine, center_mm, side_mm, n=5)

        def M(theta):
            eps, lnA, a1, w = theta
            Ts = np.interp(fine / (1 + eps), fine, Tf)            # the edge moved to λ0 (1 + ε)
            Ts = gaussian_filter1d(Ts, sig * (1 + w) / fine_step, mode="nearest")
            return np.exp(lnA + a1 * (lam - lam0)) * np.interp(lam, fine, Ts)
        return lam, M

    def edge_precision(self, sample, cfg, lam0, t, side_mm=1.0, center_mm=(0.0, 0.0), ob_ratio=1.0, power_mw=None,
                       step=0.004):
        """Standard deviation of the edge position (relative, ε) for t seconds with the sample (and ob_ratio · t of
        open beam): Cramér-Rao bound of a fit of the edge with free level, slope and width (Fisher information of
        the Poisson counts in each wavelength bin, computed from the twin's spectrum and the sample's T(λ))."""
        lam, M = self.edge_model(sample, cfg, lam0, center_mm, side_mm, step=step)
        edges = np.r_[lam - step / 2, lam[-1] + step / 2]
        _, c = self.spectrum(cfg, edges, power_mw)
        o = c * self.region_share(cfg, center_mm, side_mm)        # open beam counts / s per bin
        th0 = np.array([0.0, 0.0, 0.0, 0.0])
        T0 = M(th0)
        bg = (TPX_BACKGROUND * side_mm ** 2) * step / 8.0         # background spread over ~8 Å of time of flight
        ok = o > 0
        var1 = np.where(ok, (T0 ** 2) * ((o * T0 + bg) / np.where(ok, (o * T0) ** 2, 1)
                                         + (o + bg) / (ob_ratio * np.where(ok, o ** 2, 1))), np.inf)
        h = np.array([1e-5, 1e-4, 1e-3, 1e-3])
        J = np.array([(M(th0 + h[i] * np.eye(4)[i]) - M(th0 - h[i] * np.eye(4)[i])) / (2 * h[i]) for i in range(4)])
        F = (J / var1) @ J.T                                     # information per second of counting
        cov = np.linalg.inv(F)
        return float(np.sqrt(cov[0, 0] / t))

    def time_for_edge(self, sample, cfg, lam0, p, **kw):
        """Counting time [s] for an edge position known to ±p (relative standard deviation)."""
        s1 = self.edge_precision(sample, cfg, lam0, 1.0, **kw)
        return (s1 / p) ** 2

    # -- the plan
    @staticmethod
    def open_beam_sets(n_units, unit_s, every_h):
        """Number of open-beam sets: before each unit of measurement (one tomography, or the whole block of
        radiographs), then one every every_h hours of it, the last one after it. Each image is normalized by the
        nearest set (the beam drifts slowly: repeating the reference corrects the drift, it does not lower the
        noise, which is set by the images of one set)."""
        per = 1 + max(1, int(np.ceil(unit_s / (every_h * 3600.0) - 1e-9))) if every_h else 2
        return n_units * per

    def block(self, label, t_image, n_images, n_samples, cfg, overheads=None, first_block=False,
              new_chopper_mode=True, tomography=False, ob_images=10, ob_every_h=4.0):
        """Rows (step, time [s], how it was obtained, with the numbers) of one block of measurements in one
        configuration. n_images: images per sample (a tomography: projections over 180°, one image per angle).
        Open beam: sets of ob_images images of the same exposure as the sample images, the sample out of the beam
        (averaged into one reference, ob_images x t_image of open beam: the noise of the coach includes it); a set
        before and after each tomography (or block of radiographs) and every ob_every_h hours; two dark sets
        (shutter closed, the camera's own signal: start and end of the block) with the camera, one background set with
        the Timepix3."""
        ov = _overheads(ODIN_OVERHEADS, overheads)
        n_s, n_i, t, M = int(n_samples), int(n_images), float(t_image), int(ob_images)
        per_img = t + ov["image_s"] + (ov["rotate_s"] if tomography else 0.0)
        what = "projections" if tomography else "images"
        rows = []
        if first_block:
            rows.append(("Start of the experiment", ov["setup_h"] * 3600, f"assumption: {ov['setup_h']:g} h"))
        if new_chopper_mode and not first_block:
            rows.append((f"Change to {cfg['choppers']} mode", ov["chopper_min"] * 60,
                         f"assumption: {ov['chopper_min']:g} min"))
        rows.append(("Sample changes", n_s * ov["change_min"] * 60,
                     f"assumption: {n_s} × {ov['change_min']:g} min"))
        al = ov["align_min"] + (ov["tomo_align_min"] if tomography else 0.0)
        rows.append(("Alignment" + (" (with the rotation axis)" if tomography else ""), n_s * al * 60,
                     f"assumption: {n_s} × {al:g} min"))
        rows.append((f"Counting: {n_s} × {n_i} {what} of {fmt_time(t)}", n_s * n_i * t,
                     f"computed by the twin (Poisson): {n_s} × {n_i} × {t:.3g} s"))
        rows.append((f"Readout and writing of the {what}", n_s * n_i * ov["image_s"],
                     f"assumption: {n_s} × {n_i} × {ov['image_s']:g} s"))
        if tomography:
            rows.append(("Rotation steps", n_s * n_i * ov["rotate_s"],
                         f"assumption: {n_s} × {n_i} × {ov['rotate_s']:g} s (step {180 / max(n_i, 1):.3g}°)"))
        units, unit_s = (n_s, n_i * per_img) if tomography else (1, n_s * n_i * per_img)
        n_ob = self.open_beam_sets(units, unit_s, ob_every_h)
        one_set = M * (t + ov["image_s"])
        when = (f"before and after each tomography" if tomography else "before and after the block") + (
            f", and every {ob_every_h:g} h" if ob_every_h else "")
        rows.append((f"Open beam: {n_ob} set(s) of {M} images ({when})", n_ob * (one_set + ov["ob_move_min"] * 60),
                     f"{n_ob} × ({M} × ({t:.3g} s + {ov['image_s']:g} s) + {ov['ob_move_min']:g} min to move the "
                     f"sample out and back)"))
        # the camera's dark signal is stable: a dark set at the start and at the end of the block (assumption); the
        # Timepix3 counts events above a threshold (no dark signal): one background set
        n_dark = 2 if odin_detector(cfg) == "camera" else 1
        rows.append((f"Dark: {n_dark} set(s) of {M} images (shutter closed)", n_dark * one_set,
                     f"{n_dark} × {M} × ({t:.3g} s + {ov['image_s']:g} s)"))
        return [(f"{label}: {s}", tt, how) for s, tt, how in rows]


def plan_markdown(instr, proposal, rows, assumptions, sentence, details):
    """The saved plan (markdown)."""
    total = sum(t for _, t, _ in rows)
    lines = [f"# Beam time plan, {NAMES.get(instr, instr)}, proposal {proposal}", "",
             f"*Made by the proposal coach of the ESS digital twins on {datetime.datetime.now():%Y-%m-%d %H:%M}.*", "",
             "| Step | Time | Hours | Source of the number |", "|---|---|---|---|"]
    lines += [f"| {s} | {fmt_time(t)} | {hours(t):.2f} | {how} |" for s, t, how in rows]
    lines += [f"| **Total** | **{fmt_time(total)}** | **{hours(total):.1f}** | **{shifts_text(total)}** |",
              "", "## For the proposal (beam time request, technical feasibility)", "", sentence, "",
              "## How the counting times were computed", ""] + [f"- {d}" for d in details] + [
              "", "## Assumptions (to check with the instrument scientists)", ""] + [f"- {a}" for a in assumptions]
    return "\n".join(lines) + "\n"


def save_plan(instr, proposal, text, name="proposal_plan.md"):
    folder = proposal_folder(instr, proposal)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name).replace(os.sep, "/")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


# =========================================================================== the pages (widgets)
def _ui():
    import ipywidgets as w
    import intro_widgets as iw          # the tidy rows of controls and the PNG figures of the app
    return w, iw


CSS = """<style>
.pc-box {border:1px solid #D5D9D1; border-radius:10px; padding:10px 14px; margin:6px 0; background:#FAFBF8;
         line-height:1.6; color:#1B1F24}
.pc-box summary {cursor:pointer}
.pc-box table {border-collapse:collapse; margin:6px 0}
.pc-box td, .pc-box th {border-bottom:1px solid #D5D9D1; padding:3px 10px; text-align:left; vertical-align:top}
.pc-warn {color:#B4562B}
.pc-num {font-weight:600; color:#1E7B4E}
.pc-steps {border:1px solid #D5D9D1; border-radius:14px; padding:12px 16px 14px; background:#fff; gap:8px;
           box-shadow:0 1px 3px rgba(11,22,38,.05)}
.pc-chips {flex-wrap:wrap; gap:6px}
.pc-chip.jupyter-button {border-radius:999px; height:30px; padding:0 14px; font-size:13px; font-weight:600;
                         background:#F4F5F1; color:#566057; border:1px solid #D5D9D1}
.pc-chip.jupyter-button.pc-done {background:#E9F6EE; color:#1E7B4E; border-color:#9FD8B4}
.pc-chip.jupyter-button.pc-on {background:#1B1F24; color:#fff; border-color:#1B1F24}
.pc-q-head {font-size:18px; font-weight:600; color:#1B1F24; margin:8px 0 4px; line-height:1.35}
.pc-step-n {display:block; font-size:12px; font-weight:600; letter-spacing:.04em; text-transform:uppercase;
            color:#9A6B00; margin-bottom:2px}
.pc-lead {font-size:14.5px; color:#3A423B; line-height:1.55; margin:0 0 8px}
.pc-sum {display:flex; flex-wrap:wrap; gap:6px; margin:2px 0}
.pc-sum span {background:#FFF4D6; border-radius:999px; padding:2px 10px; font-size:12.5px; color:#1B1F24}
.pc-nav {justify-content:space-between; margin-top:6px}
.pc-cards {display:flex; flex-wrap:wrap; gap:10px; margin:6px 0}
.pc-card {flex:1 1 180px; border:1px solid #D5D9D1; border-radius:12px; padding:10px 14px; background:#fff}
.pc-card .k {font-size:12px; font-weight:600; letter-spacing:.03em; text-transform:uppercase; color:#566057}
.pc-card .v {font-size:24px; font-weight:700; color:#1B1F24; line-height:1.3}
.pc-card .s {font-size:13px; color:#566057}
.pc-cap {font-size:14px; color:#3A423B; margin:8px 0 0}
.pc-plan-h {font-size:18px; margin:18px 0 4px}
.pc-term {position:relative; border-bottom:1px dotted #9A6B00; cursor:help; white-space:nowrap}
.pc-q {display:inline-flex; align-items:center; justify-content:center; width:15px; height:15px; margin-left:3px;
       border-radius:50%; background:#1B1F24; color:#fff; font-size:10px; font-weight:700; vertical-align:2px}
.pc-tip {display:none; position:absolute; left:0; top:1.6em; z-index:20; width:300px; white-space:normal;
         background:#1B1F24; color:#fff; font-size:13px; font-weight:400; line-height:1.45; padding:8px 10px;
         border-radius:8px; box-shadow:0 4px 14px rgba(0,0,0,.2)}
.pc-term:hover .pc-tip, .pc-term:focus .pc-tip {display:block}
.widget-html-content:has(.pc-term) {overflow:visible}
</style>"""


def _card(key, value, sub):
    return f"<div class='pc-card'><div class='k'>{key}</div><div class='v'>{value}</div><div class='s'>{sub}</div></div>"


def _table(rows, total=True):
    h = "<table><tr><th>Step</th><th>Time</th><th>Hours</th><th>Where the number comes from</th></tr>"
    for s, t, how in rows:
        h += f"<tr><td>{s}</td><td>{fmt_time(t)}</td><td>{hours(t):.2f}</td><td>{how}</td></tr>"
    if total:
        tot = sum(t for _, t, _ in rows)
        h += (f"<tr><td><b>Total</b></td><td><b>{fmt_time(tot)}</b></td><td><b>{hours(tot):.1f}</b></td>"
              f"<td><b>{shifts_text(tot)}</b></td></tr>")
    return h + "</table>"


# --------------------------------------------------------------------------- the time line of a plan
# Each row of a plan falls in one kind of time; the kinds keep a fixed color (the categorical order of the charts of
# the app: blue, orange, aqua, yellow, magenta; validated for color vision deficiencies) and the beam interruptions
# are hatched gray (no beam: lost time).
TIMELINE_KINDS = [
    ("count", "Counting (the neutrons you need)", "#257de0"),
    ("sample", "Sample changes and alignment", "#f47230"),
    ("ref", "Open beam and dark (references)", "#00b894"),
    ("readout", "Readout, rotation steps", "#f2a600"),
    ("setup", "Start of the experiment, chopper changes", "#ee7fac"),
    ("lost", "Beam interruptions (no beam)", "#9aa0a6"),
]


def _kind(label):
    """The kind of time of a row of a plan (its label)."""
    s = label.split(": ", 1)[-1].lower()
    if "interruption" in s:
        return "lost"
    if "open beam" in s or s.startswith("dark") or "background" in s or "empty" in s or "solvent" in s \
            or "transmission" in s or "blocked" in s:
        return "ref"
    if s.startswith("counting"):
        return "count"
    if "readout" in s or "rotation" in s:
        return "readout"
    if "sample change" in s or "alignment" in s or "loading" in s or "change of sample" in s:
        return "sample"
    return "setup"


def timeline_png(rows, width_in=9.0):
    """The rows of a plan (label, seconds, how) as a time line: one bar per 8-hour shift (ESS allocates shifts), each
    row a segment colored by its kind, in the order of the plan (a picture of where the time goes, not a schedule:
    the open beams are really spread over the beamtime). Returns PNG bytes."""
    import matplotlib
    from matplotlib.figure import Figure
    total = sum(t for _, t, _ in rows)
    n = max(1, shifts(total))
    shift_s = SHIFT_H * 3600.0
    per_row = 1 if n <= 12 else int(np.ceil(n / 12))          # a long beamtime: several shifts per bar
    bars = int(np.ceil(n / per_row))
    span = shift_s * per_row
    colors = {k: c for k, _, c in TIMELINE_KINDS}
    fig = Figure(figsize=(width_in, 0.9 + 0.42 * bars + 0.5))
    ax = fig.add_axes([0.13, 0.62 / (0.9 + 0.42 * bars + 0.5) + 0.03, 0.84,
                       (0.42 * bars) / (0.9 + 0.42 * bars + 0.5)])
    t0 = 0.0
    used = set()
    for lab, t, _ in rows:
        k = _kind(lab)
        used.add(k)
        a, b = t0, t0 + t
        while a < b - 1e-6:
            i = int(a // span)
            e = min(b, (i + 1) * span)
            ax.barh(bars - 1 - i, (e - a) / 3600.0, left=(a - i * span) / 3600.0, height=0.62,
                    color=colors[k], edgecolor="white", linewidth=1.2,
                    hatch="////" if k == "lost" else None)
            a = e
        t0 = b
    for i in range(bars):              # the frame of each shift (the time asked for, used or not)
        ax.barh(bars - 1 - i, span / 3600.0, left=0, height=0.62, fill=False, edgecolor="#BFC5BC", linewidth=1.0)
    ax.set_yticks(range(bars))
    lab = (lambda i: f"shift {i + 1}") if per_row == 1 else \
        (lambda i: f"shifts {i * per_row + 1}–{min(n, (i + 1) * per_row)}")
    ax.set_yticklabels([lab(i) for i in range(bars)][::-1], fontsize=10, color="#3A423B")
    ax.set_xlim(0, span / 3600.0)
    ax.set_xticks(np.arange(0, span / 3600.0 + 0.01, 2 if per_row == 1 else 8 * max(1, per_row // 4)))
    ax.set_xlabel("hours into the shift" if per_row == 1 else "hours", fontsize=10, color="#3A423B")
    ax.tick_params(colors="#566057", labelsize=9, length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    handles = [matplotlib.patches.Patch(facecolor=c, edgecolor="white", hatch="////" if k == "lost" else None,
                                        label=lab_)
               for k, lab_, c in TIMELINE_KINDS if k in used]
    fig.legend(handles=handles, loc="lower left", ncol=3, fontsize=9, frameon=False,
               bbox_to_anchor=(0.12, 0.0))
    import io
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, facecolor="white")
    return buf.getvalue()


def _term(word, tip):
    """A technical word with a small "?": the mouse over it (or a tap) shows what it means (CSS of CSS below)."""
    import html as _h
    return (f'<span class="pc-term" tabindex="0">{word}<span class="pc-q">?</span>'
            f'<span class="pc-tip">{_h.escape(tip)}</span></span>')


TERMS = {
    "transmission": "The share of the neutrons that cross the sample without being stopped or deviated: T = 1 when "
                    "all pass, 0 when none.",
    "pixel": "The smallest square of the camera that gives one value of the image: 55 µm for the Timepix3 used at "
             "its finest, 110 µm for the images of the twin.",
    "square": "The square where you want this precision: one pixel of the camera, or a larger region (its pixels "
              "added together: less noise, but you no longer see details inside it).",
    "noise": "Counting neutrons is random: N neutrons fluctuate by about √N. 1 % of noise needs about 10 000 "
             "neutrons in the square.",
    "edge": "A Bragg edge: at the wavelength λ = 2d, the crystal planes of spacing d stop diffracting the neutrons, "
            "and the transmission jumps up. Its position gives d.",
    "strain": "A relative change of the spacing d: 1 microstrain = 0.0001 %.",
    "chopper": "Spinning disks that open the beam for a short time: they choose which neutrons pass and so how well "
               "their wavelength is known (the resolution). Natural mode: the full pulse of the source; WFM: shorter "
               "openings, a much better resolution, fewer neutrons.",
    "pinhole": "The hole at the start of the beam, of width D. The image is blurred by about l·D/L (l: sample to "
               "camera, L: pinhole to sample): a small pinhole gives sharp images, but fewer neutrons.",
    "power": "The power of the proton beam on the target of ESS: the number of neutrons grows with it.",
    "projection": "One image of the sample at one angle of the rotation stage. A tomography takes hundreds of them "
                  "over 180° and rebuilds the inside of the sample in 3D.",
    "openbeam": "Images of the beam without the sample (moved out): each sample image is divided by it, to keep only "
                "what the sample does.",
    "dark": "Images with the shutter closed: the signal of the camera itself, subtracted from every image.",
    "shift": "ESS gives beam time in shifts of 8 hours: the time you ask for is rounded up to whole shifts.",
}


class _Steps:
    """One question per screen: numbered chips on top (a click goes to a step), the current step, Back and Next. The
    summary of the choices so far is shown under the chips (summary(): HTML), the result builds as one goes."""

    def __init__(self, steps, summary, on_enter=None):
        import ipywidgets as w
        self.steps, self.summary_fn, self.on_enter = steps, summary, on_enter or {}
        self.i = 0
        self.chips = []
        for k, (title, _, _) in enumerate(steps):
            b = w.Button(description=f"{k + 1}. {title}", layout=w.Layout(width="auto"))
            b.add_class("pc-chip")
            b.on_click(lambda _, k=k: self.go(k))
            self.chips.append(b)
        self.summary = w.HTML()
        self.body = w.VBox()
        self.back = w.Button(description="Back", icon="arrow-left", layout=w.Layout(width="auto"))
        self.next = w.Button(description="Next", icon="arrow-right", button_style="primary",
                             layout=w.Layout(width="auto"))
        self.back.on_click(lambda _: self.go(self.i - 1))
        self.next.on_click(lambda _: self.go(self.i + 1))
        nav = w.HBox([self.back, self.next]).add_class("pc-nav")
        self.widget = w.VBox([w.HBox(self.chips).add_class("pc-chips"), self.summary, self.body, nav])
        self.widget.add_class("pc-steps")
        self.go(0)

    def refresh_summary(self):
        self.summary.value = self.summary_fn()

    def go(self, k):
        import ipywidgets as w
        k = max(0, min(len(self.steps) - 1, k))
        self.i = k
        title, question, content = self.steps[k]
        for j, b in enumerate(self.chips):
            for c in ("pc-on", "pc-done", "pc-todo"):
                b.remove_class(c)
            b.add_class("pc-on" if j == k else "pc-done" if j < k else "pc-todo")
        self.body.children = [w.HTML(f'<div class="pc-q-head"><span class="pc-step-n">Step {k + 1} of '
                                     f'{len(self.steps)}</span>{question}</div>'), content]
        self.back.disabled = k == 0
        self.next.layout.visibility = "hidden" if k == len(self.steps) - 1 else "visible"
        self.refresh_summary()
        if k in self.on_enter:
            self.on_enter[k]()


class _Plan:
    """The blocks of measurements added by the student, the overheads, the total and the saved markdown."""

    def __init__(self, instr, proposal, overhead_table):
        w, iw = _ui()
        self.instr, self.proposal, self.table = instr, proposal, overhead_table
        self.blocks = []                 # dicts: rows(overheads, first), sentence, details, power
        self.fields = {k: w.FloatText(value=v, layout=w.Layout(width="110px")) for k, _, v, _, _ in overhead_table}
        field_rows = [w.HBox([w.HTML(f"{lab} <b>[{unit}]</b>, <i>{when}</i>",
                                     layout=w.Layout(width="620px", min_width="620px")), self.fields[k]],
                             layout=w.Layout(align_items="center"))
                      for k, lab, _, unit, when in overhead_table]
        self.out = w.HTML()
        import nb_tools
        self.sentence = nb_tools.autogrow(w.Textarea(layout=w.Layout(width="100%")))
        self.saved = w.HTML()
        clear = w.Button(description="Clear my plan", icon="trash")
        save = w.Button(description="Save in my proposal folder", icon="save", button_style="primary")
        clear.on_click(lambda _: (self.blocks.clear(), self.refresh()))
        save.on_click(lambda _: self.save())
        for f in self.fields.values():
            f.observe(lambda _: self.refresh(), names="value")
        acc = w.Accordion(children=[w.VBox([w.HTML(
            "<div class='pc-box'>These times are <b>not</b> computed by the twin: they are typical values of neutron "
            "beamlines (opening the hutch, its search and interlock, a few quick images to align, chopper phasing, "
            "the readout of each image, the rotation between projections), <b>assumptions to check with the "
            "instrument scientists of ESS</b> before a real proposal. The beam availability adds the time lost to "
            "beam interruptions: the ESS accelerator is required to deliver beam more than 95 % of the scheduled "
            "time; 90 % is assumed for the first years. Change them here: the plan follows.</div>")]
            + field_rows)])
        acc.set_title(0, "Overheads (assumptions: change them if you know better)")
        acc.selected_index = None
        self.line = w.Image(format="png", layout=w.Layout(width="100%", max_width="900px", display="none"))
        self.widget = w.VBox([w.HTML("<h4 class='pc-plan-h'>My beam time plan</h4>"), self.out, self.line, acc,
                              w.HTML("<b>For your proposal</b> (section <i>beam time request / technical "
                                     "feasibility</i>): copy it, adapt it, and keep saying where the numbers come "
                                     "from."),
                              w.HTML(nb_tools.AUTOGROW_CSS), self.sentence, w.HBox([save, clear]), self.saved])
        self.refresh()

    def overheads(self):
        return {k: f.value for k, f in self.fields.items()}

    def add(self, block):
        self.blocks.append(block)
        self.refresh()

    def rows(self):
        rows = []
        for i, b in enumerate(self.blocks):
            rows += b["rows"](self.overheads(), i == 0)
        return with_availability(rows, self.overheads().get("availability_pct", 100.0))

    def text(self):
        rows = self.rows()
        if not rows:
            return ""
        tot = sum(t for _, t, _ in rows)
        power = self.blocks[-1]["power"]
        s = (f"We request {shifts_text(tot, long=True)} ({hours(tot):.1f} h) on {NAMES[self.instr]} at a source "
             f"power of {power:g} MW. ")
        s += " ".join(b["sentence"] for b in self.blocks)
        s += (" The counting times follow from Poisson statistics with the neutron flux of the instrument computed "
              "by the ESS digital twin of " + NAMES[self.instr] + " (official McStas model of the instrument); "
              "sample changes, alignment, references, readout and beam interruptions are included with assumed "
              "overheads (listed in the plan), to be confirmed with the instrument team.")
        return s

    def refresh(self):
        rows = self.rows()
        if not rows:
            self.out.value = ("<div class='pc-box'>Nothing yet: compute a counting time above, then "
                              "<b>Add to my plan</b>. Add one block per kind of measurement (for example a quick "
                              "survey, then the fine measurement).</div>")
            self.line.layout.display = "none"
            self.sentence.value = ""
            return
        tot = sum(t for _, t, _ in rows)
        count = sum(t for s, t, _ in rows if _kind(s) == "count")
        self.out.value = (
            f"<div class='pc-cards'>{_card('Beam time to ask for', shifts_text(tot), f'{hours(tot):.1f} h in all')}"
            f"{_card('Counting', f'{hours(count):.1f} h', f'{count / tot * 100:.0f} % of the beamtime')}"
            f"{_card('Blocks', str(len(self.blocks)), 'kinds of measurement')}</div>"
            f"<p class='pc-cap'>Where the time goes, shift by shift ({_term('shifts', TERMS['shift'])} of 8 h; the "
            f"blocks in the order you added them):</p>")
        self.line.value = timeline_png(rows)
        self.line.layout.display = None
        self.out.value += (f"<details class='pc-box'><summary><b>The plan step by step, and how the total is "
                           f"computed</b></summary>{_table(rows)}<ul><li>Each row: its formula in the last column, "
                           f"with the numbers of your plan; <i>computed</i> = from the twin's flux and Poisson "
                           f"statistics, <i>assumption</i> = the overheads below (change them).</li><li>Total = the "
                           f"sum of the rows = {hours(tot):.2f} h; the beam interruptions row makes the sum of the "
                           f"others divided by the availability.</li><li>Shifts: ESS allocates 8-hour shifts, so "
                           f"⌈{hours(tot):.2f} h / 8 h⌉ = {shifts(tot)}.</li></ul></details>")
        self.sentence.value = self.text()

    def markdown(self):
        ov = self.overheads()
        assumptions = [f"{lab}: {ov[k]:g} {unit} ({when})" for k, lab, _, unit, when in self.table]
        assumptions.append("Beam interruptions are included through the availability above; no other contingency "
                           "(problems with the sample or the setup): add some if the instrument team advises it.")
        details = [d for b in self.blocks for d in b["details"]]
        return plan_markdown(self.instr, self.proposal, self.rows(), assumptions, self.text(), details)

    def save(self):
        if not self.rows():
            self.saved.value = "<span class='pc-warn'>Nothing to save: add a block first.</span>"
            return
        if not self.proposal or str(self.proposal) == "1000":
            self.saved.value = ("<span class='pc-warn'>This notebook has no proposal yet (open it from the app, "
                                "with your free beamtime): nothing saved. The text above can still be copied.</span>")
            return
        path = save_plan(self.instr, self.proposal, self.markdown())
        self.saved.value = f"Saved: <code>{path}</code> (markdown: open it, copy it into your proposal)."


ODIN_MODES = {"Natural, integrating camera (images, tomography: all the wavelengths added)":
                  dict(choppers="natural", detector="camera"),
              "Natural, Timepix3 (band-pass choppers: 2 % wavelength resolution)": dict(choppers="natural"),
                            "WFM, discs 0.30 m apart (0.2 % resolution)": dict(choppers="wfm", wfm_delta=0.30),
              "WFM, discs 0.20 m apart (0.13 % resolution)": dict(choppers="wfm", wfm_delta=0.20),
              "WFM, discs 0.10 m apart (0.06 % resolution)": dict(choppers="wfm", wfm_delta=0.10)}


class OdinEstimator:
    """B. "How long would this take at ESS?" for ODIN (widgets)."""

    def __init__(self, proposal=None, planner=None):
        w, iw = _ui()
        self.w, self.iw = w, iw
        self.p = planner or OdinPlanner(proposal)
        self.proposal = proposal
        names = list(self.p.samples())
        self.sample = w.Dropdown(options=names, value="iron_plate" if "iron_plate" in names else names[0],
                                 description="Sample")
        self.cx = w.FloatSlider(value=0.0, min=-7.0, max=7.0, step=0.1, description="Region center x [mm]")
        self.cy = w.FloatSlider(value=0.0, min=-7.0, max=7.0, step=0.1, description="Region center y [mm]")
        self.size = w.Dropdown(options=list(ODIN_PIXELS_MM.items()), value=0.25, description="Pixel or region size")
        self.goal = w.ToggleButtons(options=["Image noise", "Bragg edge position"], description="What I need")
        self.noise = w.Dropdown(options=[(f"{v:g} %", v / 100) for v in (0.2, 0.5, 1, 2, 3, 5, 10)], value=0.02,
                                description="Noise of the transmission")
        self.edge = w.Dropdown(options=[("none", None)], description="Bragg edge")
        self.edge_p = w.Dropdown(options=[(f"± {v:g} % ({v * 1e4:.0f} microstrain)", v / 100)
                                          for v in (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5)], value=0.0005,
                                 description="Edge position known to")
        self.mode = w.Dropdown(options=list(ODIN_MODES), value=list(ODIN_MODES)[3], description="Chopper mode")
        self.pinhole = w.ToggleButtons(options=[("10 mm", 0.01), ("20 mm", 0.02), ("30 mm", 0.03), ("40 mm", 0.04)],
                                       value=0.03, description="Pinhole D")
        self.kind = w.ToggleButtons(options=["Radiographs", "Tomography"], value="Radiographs",
                                    description="Measurement")
        self.n_img = w.BoundedIntText(value=1, min=1, max=100000, description="Images per sample")
        # no cap of the twin on the projections (odin_virtual.tomography takes any angles); the real limits are the
        # rotation stage's smallest step (~0.001-0.01°: 18 000 projections and more) and the beam time
        self.n_proj = w.BoundedIntText(value=900, min=10, max=20000, description="Projections over 180°")
        self.n_smp = w.BoundedIntText(value=1, min=1, max=200, description="Number of samples")
        self.ob = w.BoundedIntText(value=10, min=1, max=200, description="Open beam: images per set")
        self.ob_every = w.Dropdown(options=[("every 2 hours", 2.0), ("every 4 hours", 4.0), ("every 8 hours", 8.0),
                                            ("only before and after", 0.0)], value=4.0,
                                   description="Open beam repeated")
        self.help = w.HTML()
        p0 = power_now()
        self.power = w.ToggleButtons(options=[("2 MW (now)", 2.0), ("3 MW", 3.0), ("5 MW (design)", 5.0)],
                                     value=min((2.0, 3.0, 5.0), key=lambda v: abs(v - p0)), description="Source power")
        self.go = w.Button(description="Compute the counting time", button_style="primary", icon="calculator",
                           layout=w.Layout(width="260px"))
        self.add = w.Button(description="Add to my plan", icon="plus", disabled=True, layout=w.Layout(width="200px"))
        self.map = w.Image(format="png", layout=w.Layout(width="100%", max_width="900px"))
        self.map2 = self.map             # (the same picture in steps 1 and 2: one step is shown at a time)
        self.block_line = w.Image(format="png", layout=w.Layout(width="100%", max_width="900px", display="none"))
        self.result_top = w.HTML()
        self.result = w.HTML()
        self.plan = _Plan("odin", proposal, ODIN_OVERHEADS)
        self._last = None
        self.go.on_click(lambda _: self.compute())
        self.add.on_click(lambda _: self._add())
        for c in (self.sample, self.cx, self.cy, self.size):
            c.observe(lambda _: self.draw_map(), names="value")
        for c in (self.sample, self.cx, self.cy):
            c.observe(lambda _: self.find_edges(), names="value")
        ctl = [self.sample, self.cx, self.cy, self.size, self.goal, self.noise, self.edge, self.edge_p, self.mode,
               self.pinhole, self.kind, self.n_img, self.n_proj, self.n_smp, self.ob, self.ob_every, self.power]
        for c in ctl:
            c.observe(lambda _: self._stale(), names="value")
        for c in (self.sample, self.size, self.kind, self.n_proj, self.ob, self.ob_every):
            c.observe(lambda _: self._explain(), names="value")
        # the labels of the controls, with a "?" on each technical word (_term; the labels are HTML: iw._panel)
        T = TERMS
        self.sample.description = "Sample"
        self.cx.description, self.cy.description = "Center of your square, x [mm]", "Center of your square, y [mm]"
        self.size.description = "Size of your " + _term("square", T["square"])
        self.goal.description = "What you need"
        self.noise.description = _term("Noise", T["noise"]) + " of the transmission"
        self.edge.description = "Which " + _term("Bragg edge", T["edge"])
        self.edge_p.description = "Its position known to (" + _term("strain", T["strain"]) + ")"
        self.mode.description = _term("Chopper", T["chopper"]) + " mode and detector"
        self.pinhole.description = _term("Pinhole", T["pinhole"]) + " D"
        self.power.description = "Source " + _term("power", T["power"])
        self.kind.description = "Measurement"
        self.n_img.description = "Images per sample"
        self.n_proj.description = _term("Projections", T["projection"]) + " over 180°"
        self.n_smp.description = "Number of samples"
        self.ob.description = _term("Open beam", T["openbeam"]) + ": images per set"
        self.ob_every.description = "Open beam repeated"
        lead = lambda s: w.HTML(f"<p class='pc-lead'>{s}</p>")          # noqa: E731
        s1 = w.VBox([lead(f"The coach takes your sample from the library (or yours, made with the sample builder). "
                          f"The picture is the {_term('transmission', T['transmission'])} the camera would see, at "
                          f"scale: place the orange square where your question is."),
                     iw._panel([self.sample, self.cx, self.cy]), self.map])
        s2 = w.VBox([lead(f"A picture where you need a given noise per square (shapes, contrast, water), or the "
                          f"position of a {_term('Bragg edge', T['edge'])} (crystal structure, strain)? The smaller "
                          f"the square and the noise, the longer the counting: half the noise costs four times the "
                          f"time."), iw._panel([self.goal, self.noise, self.edge, self.edge_p, self.size]),
                     self.map2])
        s3 = w.VBox([lead(f"The natural mode with the integrating camera gives the most neutrons (a picture, all the "
                          f"wavelengths added). The Timepix3 sorts each neutron by its wavelength; the WFM "
                          f"{_term('choppers', T['chopper'])} sharpen the wavelength, with far fewer neutrons. The "
                          f"{_term('pinhole', T['pinhole'])}: sharpness against neutrons."),
                     iw._panel([self.mode, self.pinhole, self.power])])
        s4 = w.VBox([lead(f"Radiographs (images at one angle) or a tomography (one "
                          f"{_term('projection', T['projection'])} per angle over 180°: the inside in 3D), how many "
                          f"samples, and the references every image needs ({_term('open beam', T['openbeam'])}, "
                          f"{_term('dark', T['dark'])})."),
                     iw._panel([self.kind, self.n_img, self.n_proj, self.n_smp, self.ob, self.ob_every]), self.help])
        s5 = w.VBox([self.result_top, self.block_line, self.result, w.HBox([self.go, self.add])])
        self.steps = _Steps([
            ("Sample", "Which sample, and where on it?", s1),
            ("Precision", "What must the measurement show, and how precisely?", s2),
            ("Instrument", "How is the instrument set?", s3),
            ("Images", "How many images?", s4),
            ("Time", "How long would this take at ESS?", s5)],
            self._summary, on_enter={4: self.compute})
        for c in ctl:
            c.observe(lambda _: self.steps.refresh_summary(), names="value")
        self.goal.observe(lambda _: self._show_rows(), names="value")
        self.kind.observe(lambda _: self._show_rows(), names="value")
        self.widget = w.VBox([w.HTML(CSS), self.steps.widget, self.plan.widget])
        self.find_edges()
        self.draw_map()
        self._show_rows()
        self._explain()
        self.steps.refresh_summary()

    def _summary(self):
        """The choices so far, as chips (under the steps): the result builds as one goes."""
        import html as _h
        side = self.size.value
        sq = f"{side * 1e3:.0f} µm" if side < 1 else f"{side:g} mm"
        need = (f"noise {self.noise.value * 100:g} % per {sq} square" if self.goal.value == "Image noise" else
                f"edge {self.edge.value or '?'} Å to ± {self.edge_p.value * 100:g} % in {sq}")
        mode = self.mode.value.split(" (")[0]
        n = (f"{self.n_proj.value} projections" if self.kind.value == "Tomography" else
             f"{self.n_img.value} image(s)")
        chips = [f"Sample: {self.sample.value}", need, f"{mode}, pinhole {self.pinhole.value * 1000:.0f} mm, "
                 f"{self.power.value:g} MW", f"{n} × {self.n_smp.value} sample(s), open beam {self.ob.value} images"]
        return "<div class='pc-sum'>" + "".join(f"<span>{_h.escape(c)}</span>" for c in chips) + "</div>"

    def _show_rows(self):
        img = self.goal.value == "Image noise"
        self.noise._tw_row.layout.display = None if img else "none"
        for c in (self.edge, self.edge_p):
            c._tw_row.layout.display = "none" if img else None
        tomo = self.kind.value == "Tomography"
        self.n_img._tw_row.layout.display = "none" if tomo else None
        self.n_proj._tw_row.layout.display = None if tomo else "none"

    def _explain(self):
        """What the numbers of images mean, for the current choices (under the controls)."""
        M = self.ob.value
        ob_noise = np.sqrt(1 + 1 / M) - 1          # extra noise of T from the open beam, for a transparent sample
        every = self.ob_every.value
        if self.kind.value == "Tomography":
            n = self.n_proj.value
            wmm = self.p.sample_width_mm(self.sample.value)
            need = self.p.projections_needed(wmm, self.size.value)
            what = (f"<li><b>Tomography</b>: the sample turns over 180° (the beam is parallel: 180° to 360° give "
                    f"the same projections, mirrored) and the camera takes <b>one image per angle</b>, a "
                    f"<b>projection</b>: {n} projections = a step of {180 / n:.3g}°. Each projection is divided by "
                    f"the open beam (below); it does not need its own. How many? The outer points of the slice must "
                    f"not move by more than one pixel between two angles: N ≈ (π/2) × width / pixel = (π/2) × "
                    f"{wmm:.1f} mm / {self.size.value * 1e3:.0f} µm ≈ <b>{need}</b> for this sample and pixel. "
                    f"Fewer: streaks in the slices; real tomographies at imaging beamlines use a few hundred to a "
                    f"few thousand (ICON, PSI: 1125 projections of the meteorite NWA 7034, 2700 in a dark-field "
                    f"study). The twin sets no limit; a real rotation stage turns in steps of about 0.001 to 0.01° "
                    f"(to check with ODIN), so the limit is the beam time.</li>")
        else:
            what = (f"<li><b>Radiographs</b>: images of the sample at a fixed angle, e.g. several positions, heights "
                    f"or moments of a process; each image is divided by the open beam.</li>")
        self.help.value = (
            f"<div class='pc-box'><b>What the numbers mean</b><ul>{what}"
            f"<li><b>Open beam</b>: the beam without the sample (moved out), measured as a <b>set of {M} images</b> of "
            f"the same exposure as the sample images, averaged into one reference (a median also removes the white "
            f"spots of gamma rays). Its noise adds to that of each image: with {M} images it adds "
            f"{ob_noise * 100:.0f} % to the noise for a transparent sample (√(1 + 1/{M}) − 1), less behind an "
            f"absorbing one, and the coach counts it. 10 or more: the open beam's noise is negligible.</li>"
            f"<li><b>Repeated</b> before and after each tomography (or block of radiographs)"
            f"{', and every ' + format(every, 'g') + ' hours in between' if every else ' only'}, as at "
            f"imaging beamlines (morning, afternoon, evening, and at every change of setting): the beam and the "
            f"camera drift slowly, each image is divided by the nearest open beam. Repeating it corrects the drift; it "
            f"does not lower the noise. <b>Dark</b>: {M} images with the shutter closed (the camera's own signal, stable: a set at the start "
            f"and at the end of the block; none with the Timepix3, which has no dark signal, only one background set)."
            f"</li></ul></div>")

    def _stale(self):
        self.add.disabled = True

    def cfg(self):
        return dict(ODIN_MODES[self.mode.value], pinhole=self.pinhole.value)

    def find_edges(self):
        e = self.p.edges(self.sample.value, (self.cx.value, self.cy.value), 1.0)
        self.edge.options = [(f"{l:.3f} Å (T jumps by {j * 100:.0f} %)", l) for l, j in sorted(e)] or [("none", None)]
        if e:
            self.edge.value = e[0][0]

    def draw_map(self):
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle
        try:
            img = self.p.transmission_map(self.sample.value, dict(choppers="natural", pinhole=0.03), n=64)
        except Exception as ex:                                     # noqa: BLE001
            self.result.value = f"<span class='pc-warn'>{ex}</span>"
            return
        fig, (ax, az) = plt.subplots(1, 2, figsize=(11.5, 5.2), gridspec_kw=dict(width_ratios=(1.18, 1)))
        h = ODIN_FIELD_MM / 2
        side = self.size.value
        sq = f"{side * 1e3:.0f} µm" if side < 1 else f"{side:g} mm"
        im = ax.imshow(img, origin="lower", extent=(-h, h, -h, h), cmap="gray", vmin=0, vmax=1)
        s = max(side, 0.15)
        cx, cy = self.cx.value, self.cy.value
        ax.add_patch(Rectangle((cx - s / 2, cy - s / 2), s, s, fill=False, ec="#E8892B", lw=2.2))
        sx = -1 if cx > 0 else 1
        sy = -1 if cy > 0 else 1
        ax.annotate(f"your square ({sq})", (cx + sx * s / 2, cy + sy * s / 2), xytext=(sx * 30, sy * 30),
                    textcoords="offset points", ha="left" if sx > 0 else "right", va="bottom" if sy > 0 else "top",
                    color="#C0661A", fontsize=12, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85),
                    arrowprops=dict(arrowstyle="-", color="#E8892B", lw=1.2))
        ax.set_xlabel("x [mm]", fontsize=12)
        ax.set_ylabel("y [mm]", fontsize=12)
        ax.tick_params(labelsize=11)
        ax.set_title(f"The camera's field ({ODIN_FIELD_MM:g} mm): {self.sample.value}", fontsize=12.5)
        cb = fig.colorbar(im, ax=ax, fraction=0.046)
        cb.set_label("transmission T (1 = all neutrons pass)", fontsize=11)
        cb.ax.tick_params(labelsize=10)
        # the zoom, at scale: the square, and the pixels of the camera (55 µm: the Timepix3 at its finest)
        px = 0.055
        win = max(4 * side, 0.6)
        az.imshow(img, origin="lower", extent=(-h, h, -h, h), cmap="gray", vmin=0, vmax=1, interpolation="nearest")
        az.set_xlim(cx - win / 2, cx + win / 2)
        az.set_ylim(cy - win / 2, cy + win / 2)
        if win / px <= 60:                     # the pixel grid, where it can be seen
            g0x = np.floor((cx - win / 2) / px) * px
            g0y = np.floor((cy - win / 2) / px) * px
            for x in np.arange(g0x, cx + win / 2 + px, px):
                az.axvline(x, color="#F2C230", lw=0.5, alpha=0.55)
            for y in np.arange(g0y, cy + win / 2 + px, px):
                az.axhline(y, color="#F2C230", lw=0.5, alpha=0.55)
        az.add_patch(Rectangle((cx - side / 2, cy - side / 2), side, side, fill=False, ec="#E8892B", lw=2.6))
        n_px = side / px
        az.set_title(f"Zoom: your square is {sq} = {n_px:.0f} × {n_px:.0f} pixels" if n_px >= 1.5 else
                     f"Zoom: your square is one pixel of {sq}", fontsize=12.5)
        bar = round(win / 4, 2) if win < 4 else round(win / 4)
        az.plot([cx - win / 2 + win * 0.06, cx - win / 2 + win * 0.06 + bar], [cy - win / 2 + win * 0.07] * 2,
                color="white", lw=4, solid_capstyle="butt")
        az.text(cx - win / 2 + win * 0.06 + bar / 2, cy - win / 2 + win * 0.1,
                f"{bar * 1e3:.0f} µm" if bar < 1 else f"{bar:g} mm", color="white", ha="center", va="bottom",
                fontsize=11, fontweight="bold")
        az.set_xlabel("x [mm]", fontsize=12)
        az.tick_params(labelsize=10)
        if win / px <= 60:
            az.text(0.98, 0.02, "yellow grid: pixels of 55 µm", transform=az.transAxes, ha="right", va="bottom",
                    fontsize=10, color="#1B1F24", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none",
                                                             alpha=0.85))
        fig.tight_layout()
        self.map.value = self.iw._png(fig)

    def compute(self):
        import nb_tools
        self.result_top.value = ""
        self.block_line.layout.display = "none"
        try:
            self.result.value = nb_tools.loading("Computing your beam time", "the flux of this setting through your "
                                                 "sample, from the twin (a setting never used: a McStas simulation "
                                                 "of about 2 minutes, once)")
            self.result.value = self._compute()
            self.add.disabled = False
        except Exception as ex:                                      # noqa: BLE001
            self.result_top.value = ""
            self.block_line.layout.display = "none"
            self.result.value = f"<div class='pc-box pc-warn'>Not computed: {type(ex).__name__}: {ex}</div>"

    def _compute(self):
        p, cfg, power = self.p, self.cfg(), self.power.value
        smp, side, ctr = self.sample.value, self.size.value, (self.cx.value, self.cy.value)
        mode = cfg["choppers"]
        cam = odin_detector(cfg) == "camera"
        blur = p.blur_mm(cfg, scintillator_mm=0.1)
        r = p.counts(smp, cfg, side, ctr, power_mw=power)
        rate_field = p.spectrum(cfg, power_mw=power)[1].sum()
        warn = []
        if not cam and rate_field > p.ov.TPX_MAX_RATE:
            warn.append(f"About {rate_field:.2g} neutrons per second reach the Timepix3 camera: a real one loses "
                        f"neutrons above ~{p.ov.TPX_MAX_RATE:.0g} per second. Take a smaller pinhole, or plan the "
                        f"integrating camera (no wavelengths).")
        if side < blur["fwhm_mm"]:
            warn.append(f"Your pixel ({side * 1e3:.0f} µm) is smaller than the blur of this setting "
                        f"({blur['fwhm_mm'] * 1e3:.0f} µm): neighboring pixels are not independent details. A smaller "
                        f"pinhole sharpens the image (and costs neutrons).")
        if r["T"] < 0.05:
            warn.append(f"Only {r['T'] * 100:.1f} % of the neutrons cross the sample here: the counting time explodes "
                        f"(and scattered neutrons, not in the twin's hybrid mode, may matter). A thinner sample?")
        det = "integrating camera" if cam else "Timepix3 camera (time of flight)"
        common = (f"<li>The twin's open beam in this setting: <span class='pc-num'>{rate_field:.3g}</span> counts per "
                  f"second in the 14 mm field at {power:g} MW ({det}; detector efficiency included), "
                  f"<span class='pc-num'>{r['o']:.3g}</span> per second in your {side * 1e3:.0f} µm region.</li>"
                  f"<li>Your sample lets through <span class='pc-num'>{r['T'] * 100:.1f} %</span> of them there "
                  f"(NCrystal cross-sections and the exact thickness: the hybrid model of the twin), so "
                  f"<span class='pc-num'>{r['e']:.3g}</span> counts per second.</li>"
                  f"<li>Spatial resolution: L/D = {blur['L_over_D']:.0f}, the pinhole blurs by l·D/L = "
                  f"{blur['geometric_mm'] * 1e3:.0f} µm (camera 5 cm behind the sample); with the scintillator, "
                  f"details of about {blur['fwhm_mm'] * 1e3:.0f} µm (FWHM).</li>")
        M, every = self.ob.value, self.ob_every.value
        tomo = self.kind.value == "Tomography"
        n_i = self.n_proj.value if tomo else self.n_img.value
        n_s = self.n_smp.value
        b_txt = f"{r['b']:.3g}"
        if self.goal.value == "Image noise":
            pnoise = self.noise.value
            t = p.time_from_rates(r, pnoise, M)
            a_s, a_o = (r["e"] + r["b"]) / r["e"] ** 2, (r["o"] + r["b"]) / (M * r["o"] ** 2)
            ob_share = a_o / (a_s + a_o)
            how = (f"<li>Counting N neutrons has a noise of √N (Poisson): 1 % needs 10 000 neutrons. The "
                   f"transmission divides each sample image by the open beam, so both noises add. For "
                   f"{pnoise * 100:g} % per {side * 1e3:.0f} µm pixel: <span class='pc-num'>{fmt_time(t)}</span> per "
                   f"{'projection' if tomo else 'image'} ({r['e'] * t:.3g} neutrons in your region), its open beam a "
                   f"set of {M} images ({ob_share * 100:.0f} % of the noise² comes from the open beam). Half the noise "
                   f"costs four times the time.</li>")
            maths = (f"<li><b>Noise of the transmission</b> T = E/O of one image of t seconds, its open beam M "
                     f"images of t seconds (Poisson; the dark subtracted, measured long enough to neglect its "
                     f"noise):<br>(σ<sub>T</sub>/T)² = (e + b)/(e² t) + (o + b)/(M o² t)</li>"
                     f"<li>so the counting time per image is <b>t = [(e + b)/e² + (o + b)/(M o²)] / p²</b><br>"
                     f"= [({r['e']:.4g} + {b_txt})/{r['e']:.4g}² + ({r['o']:.4g} + {b_txt})/({M} × "
                     f"{r['o']:.4g}²)] / {pnoise:g}²<br>= ({a_s:.3e} + {a_o:.3e}) s / {pnoise ** 2:.3g} = "
                     f"<span class='pc-num'>{t:.4g} s</span></li>")
            goal = f"a statistical noise of {pnoise * 100:g} % per {side * 1e3:.0f} µm pixel on the transmission"
            detail = (f"{smp}: {pnoise * 100:g} % noise per {side * 1e3:.0f} µm region, {mode} mode, pinhole "
                      f"{cfg['pinhole'] * 1000:.0f} mm, {power:g} MW: open beam {r['o']:.3g} counts/s in the region, "
                      f"sample transmission {r['T']:.3f} (twin), {fmt_time(t)} per image (Poisson, open beam of "
                      f"{M} images).")
        else:
            if cam:
                raise ValueError("the integrating camera adds all the wavelengths: an edge needs the Timepix3 (natural "
                                 "or WFM mode)")
            lam0, pe = self.edge.value, self.edge_p.value
            if lam0 is None:
                raise ValueError("no Bragg edge in this region of the sample (is it crystalline? is the region on it?)")
            s1 = p.edge_precision(smp, cfg, lam0, 1.0, side_mm=side, center_mm=ctr, ob_ratio=M, power_mw=power)
            t = (s1 / pe) ** 2
            how = (f"<li>An edge is found by fitting the transmission around it, wavelength bin by wavelength bin; "
                   f"each bin has its Poisson noise. The coach computes how well such a fit (edge position, level, "
                   f"slope and width all free) can place the edge with these counts (the Cramér-Rao bound of the "
                   f"fit, from the twin's spectrum and the sample's T(λ), blurred by the "
                   f"{odin_resolution(mode, cfg.get('wfm_delta', 0.3)) * 100:.2g} % resolution of the mode).</li>"
                   f"<li>For the edge at {lam0:.3f} Å known to ± {pe * 100:g} % (± {pe * lam0 * 1e3:.2f} mÅ): "
                   f"<span class='pc-num'>{fmt_time(t)}</span> per image, its open beam a set of {M} images. Twice "
                   f"the precision costs four times the time.</li>")
            maths = (f"<li><b>Edge position</b>: in each wavelength bin i, the variance of T<sub>i</sub> is "
                     f"T<sub>i</sub>² [(e<sub>i</sub> + b<sub>i</sub>)/e<sub>i</sub>² + (o<sub>i</sub> + "
                     f"b<sub>i</sub>)/(M o<sub>i</sub>²)] / t; the Fisher information of the fit, F = Σ<sub>i</sub> "
                     f"∇M<sub>i</sub> ∇M<sub>i</sub><sup>T</sup> / var<sub>i</sub>, gives the smallest possible "
                     f"standard deviation of the edge, σ<sub>ε</sub> = √[(F⁻¹)<sub>εε</sub>] ∝ 1/√t.</li>"
                     f"<li>For 1 s: σ<sub>ε</sub>(1 s) = {s1:.3e}; so <b>t = (σ<sub>ε</sub>(1 s) / p)²</b> = "
                     f"({s1:.3e} / {pe:g})² = <span class='pc-num'>{t:.4g} s</span></li>")
            goal = (f"the position of the Bragg edge at {lam0:.2f} Å to ± {pe * 100:g} % "
                    f"({pe * 1e6:.0f} microstrain) in a {side:.2g} mm region")
            detail = (f"{smp}: Bragg edge at {lam0:.3f} Å to ± {pe * 100:g} %, {side:.2g} mm region, {mode} mode, "
                      f"pinhole {cfg['pinhole'] * 1000:.0f} mm, {power:g} MW: {fmt_time(t)} per image (Cramér-Rao "
                      f"bound of an edge fit with free level, slope and width; twin spectrum, NCrystal "
                      f"transmission; open beam of {M} images).")
        if not cam and t * rate_field > p.ov.MAX_COUNTS:
            warn.append(f"In the twin, one file holds at most {p.ov.MAX_COUNTS:.0e} neutrons: in NICOS, count this "
                        f"image in pieces of at most {p.ov.MAX_COUNTS / rate_field:.0f} s, or use the histogram "
                        f"mode (the real ODIN has no such limit).")
        if tomo and not cam:
            warn.append("A tomography with the time of flight: every projection is a full spectrum, counted with "
                        "the Timepix3" + (" (about 15 times less flux than the natural mode)" if mode == "wfm" else "")
                        + ". Possible, but check the total (the integrating camera is the usual choice).")
        if tomo:
            need = p.projections_needed(p.sample_width_mm(smp), side)
            if n_i < 0.5 * need:
                warn.append(f"{n_i} projections for about {need} needed by this sample at this pixel: the slices "
                            f"will show streaks (angular undersampling). Fine for a quick look.")
        desc = {"natural": "natural mode with the " + ("integrating camera" if cam else "Timepix3 (time of flight)"),
                "wfm": f"WFM mode, discs {cfg.get('wfm_delta', 0.3):.2f} m apart,"}[mode]
        what = (f"a tomography of {n_i} projections over 180° (step {180 / n_i:.3g}°), {fmt_time(t)} each,"
                if tomo else f"{n_i} image(s) of {fmt_time(t)} each")
        sentence = (f"For {n_s} sample(s) we will record {what} in {desc} with a pinhole of "
                    f"{cfg['pinhole'] * 1000:.0f} mm (L/D = {blur['L_over_D']:.0f}, spatial resolution about "
                    f"{blur['fwhm_mm']:.2f} mm), to reach {goal} (sample transmission {r['T']:.2f}), with open-beam "
                    f"and dark references of {M} images each, repeated "
                    f"{'every ' + format(every, 'g') + ' h and ' if every else ''}before and after each "
                    f"{'tomography' if tomo else 'series'}.")
        label = f"Block {len(self.plan.blocks) + 1} ({mode}{', camera' if cam else ''}{', tomography' if tomo else ''})"
        new_mode = not self.plan.blocks or self.plan.blocks[-1]["mode"] != mode
        args = (label, t, n_i, n_s, cfg)
        kw = dict(tomography=tomo, ob_images=M, ob_every_h=every)
        self._last = dict(mode=mode, power=power, sentence=sentence, details=[detail],
                          rows=lambda ov, first, a=args, nm=new_mode, k=kw: self.p.block(*a, ov, first, nm, **k))
        ov = self.plan.overheads()
        block = self.p.block(*args, ov, not self.plan.blocks, new_mode, **kw)
        block = with_availability(block, ov.get("availability_pct", 100.0))
        tot = sum(x[1] for x in block)
        bg_src = "dark signal of the sCMOS camera" if cam else "gamma rays and fast neutrons on the Timepix3"
        flux = (f"<li><b>The flux</b> (from the twin, not typed in): the official McStas model of ODIN (ESS source, "
                f"guides, choppers in {mode} mode, pinhole {cfg['pinhole'] * 1000:.0f} mm) gives the open beam at the "
                f"sample position; its hybrid model (spectrum S(λ) × acceptance × profile f(x, y)) times the "
                f"detector efficiency ε(λ) gives <b>{rate_field:.4g} counts/s</b> in the 14 mm field at {power:g} MW "
                f"(the McStas weights are for 2 MW, scaled by {power:g}/2). Your {side * 1e3:.0f} µm region gets the "
                f"share {r['share']:.3e} of it: <b>o = {r['o']:.4g} counts/s</b>.</li>"
                f"<li><b>The sample</b>: T(λ) = exp(−Σ<sub>i</sub> μ<sub>i</sub>(λ) d<sub>i</sub>) with the NCrystal "
                f"cross-sections and the path lengths d through each volume, averaged over the spectrum: "
                f"T = {r['T']:.4f}, so <b>e = o T = {r['e']:.4g} counts/s</b>. Detector background "
                f"<b>b = {b_txt} counts/s</b> ({bg_src}).</li>")
        rows_html = "".join(f"<li>{s.split(': ', 1)[-1]}: {h_} = <b>{fmt_time(tt)}</b></li>" for s, tt, h_ in block)
        details = (f"<details><summary><b>How this is computed</b> (the formulas, with the numbers of this case)"
                   f"</summary><ol>{flux}{maths}<li><b>The time of the block</b>: each step, its formula and its "
                   f"value (overheads: assumptions, listed under the plan, where you can change them)."
                   f"<ul>{rows_html}</ul>Sum: <b>{hours(tot):.2f} h</b> = {shifts_text(tot)} if this block were "
                   f"the whole beamtime.</li></ol></details>")
        w_html = "".join(f"<p class='pc-warn'>⚠ {x}</p>" for x in warn)
        unit = "projection" if tomo else "image"
        self.block_line.value = timeline_png(block)
        self.block_line.layout.display = None
        n_tot = n_i * n_s
        got = f"{r['e'] * t:.3g} neutrons in your square"
        cards = (f"<div class='pc-cards'>{_card(f'Counting per {unit}', fmt_time(t), got)}"
                 f"{_card('This block', f'{hours(tot):.1f} h', shifts_text(tot) + ' if it were the whole beamtime')}"
                 f"{_card('Images', str(n_tot), f'{n_i} × {n_s} sample(s), and their references')}</div>")
        self.result_top.value = (f"{CSS}{cards}{w_html}<p class='pc-cap'>Where the time of this block goes "
                                 f"({_term('shifts', TERMS['shift'])} of 8 h):</p>")
        return (f"<details class='pc-box'><summary><b>Why this time</b> (the flux of the twin, your sample, "
                f"Poisson statistics)</summary><ul>{common}{how}</ul>{details}<b>This block</b> (counting computed, "
                f"overheads assumed):{_table(block)}</details>"
                f"<p class='pc-lead'><b>Add to my plan</b> keeps this block; then go back to any step for another "
                f"kind of measurement (a quick survey first, then the fine one): the plan below adds them up.</p>")

    def _add(self):
        if self._last:
            self.plan.add(self._last)
            self._last = None
            self.add.disabled = True


# =========================================================================== LoKI
LOKI_Q_EDGES = np.geomspace(3e-3, 0.5, 101)     # the Q bins of the reduction of the twin (loki_reduction.Q_BINS)
# the settings the twin allows (virtual_loki: frame overlap refused): (collimation, pulse skipping, rear detector [m])
LOKI_CONFIGS = {"3 m collimation, detector at 5 m (most flux)": ("3m", "off", 5.0),
                "5 m collimation, detector at 5 m": ("5m", "off", 5.0),
                "8 m collimation, detector at 5 m": ("8m", "off", 5.0),
                "8 m collimation, detector at 10 m (lowest Q, best resolution)": ("8m", "off", 10.0),
                "3 m collimation, pulse skipping, detector at 5 m (widest Q range)": ("3m", "on", 5.0)}


class LokiPlanner:
    """The numbers of the LoKI estimator, from the McStas simulation of the sample in the twin (no widgets): the
    neutrons scattered by the sample model, each followed to its detector pixel (masks included), in Q bins; the
    normalization of the twin's own reduction (incident spectrum × transmission × thickness × solid angle)."""

    def __init__(self, proposal=None, year=None):
        import virtual_loki as vl
        self.vl = vl
        self.proposal = proposal
        self.raw = f"{proposal_folder('loki', proposal, year)}/raw" if proposal else None
        self._o = None
        self._rates = {}

    def instrument(self):
        if self._o is None:
            vl, raw = self.vl, self.raw

            class _CoachLoki(vl.VirtualLoki):
                def samples(self):
                    out = {}
                    for n, spec in vl.sl.load("loki", raw).items():
                        if spec["source"] == "built-in" or not vl.sl.validate("loki", spec):
                            out[n] = vl.sl.loki_sample(spec)
                    self.devices["sample"].choices = tuple(out)
                    self.choices["sample"] = tuple(out)
                    return out

                def _log(self, action, details):
                    pass

            self._o = _CoachLoki(session="proposal_coach")
        return self._o

    def samples(self):
        return self.instrument().samples()

    def scatterers(self):
        """The samples that scatter (the empty beam does not)."""
        return [n for n, s in self.samples().items() if s[0] is not None]

    def _key(self, sample, config):
        import hashlib
        fn, kw, thick, mu_abs, mu_rem = self.samples()[sample]
        q, dsdo, _ = fn(**kw)
        h = hashlib.md5(np.ascontiguousarray(np.r_[q, dsdo, thick, mu_abs, mu_rem]).tobytes()).hexdigest()[:8]
        col, skip, det = config
        return f"{sample}_{h}_col{col}{'_skip' if skip == 'on' else ''}_det{det:g}"

    def rates(self, sample, config):
        """{bank: (num, den)} on LOKI_Q_EDGES at 2 MW: num = scattered neutrons counted per second in each Q bin,
        den = what a sample of 1 cm⁻¹ sr⁻¹ would give (so I = num / den). Cached on disk (a new sample or setting:
        a McStas simulation of the sample, about a minute, once)."""
        import loki_paths
        key = self._key(sample, config)
        if key in self._rates:
            return self._rates[key]
        folder = os.path.join(loki_paths.RUN_ROOT, "proposal_coach")
        path = os.path.join(folder, key + ".npz")
        if os.path.isfile(path):
            z = np.load(path)
            out = {b: (z[b + "_num"], z[b + "_den"]) for b in ("rear", "middle", "front") if b + "_num" in z.files}
        else:
            import loki_mcstas as lm
            o = self.instrument()
            col, skip, det = config
            o.move(heavy_shutter="open", shutter="open")
            if o.state["detector_distance"] != det and det == 10.0:
                o.move(collimation=col, pulse_skipping=skip)
                o.move(detector_distance=det)
            else:
                o.move(detector_distance=det)
                o.move(collimation=col, pulse_skipping=skip)
            o.move(sample=sample)
            ev, d, phi, tr, lam, thick_cm = o.simulate()
            res = lm.reduce(ev, d, phi, tr, lam, thick_cm, LOKI_Q_EDGES)
            out = {b: (np.nan_to_num(I) * den, den) for b, (_, I, _, den) in res.items()}
            os.makedirs(folder, exist_ok=True)
            np.savez(path, **{f"{b}_{k}": v for b, (n, dd) in out.items() for k, v in (("num", n), ("den", dd))})
        self._rates[key] = out
        return out

    @staticmethod
    def rebin(arr, per_decade):
        """Sums groups of the 100 reduction bins (45 per decade) to about per_decade bins per decade."""
        k = max(1, int(round((len(LOKI_Q_EDGES) - 1) / np.log10(LOKI_Q_EDGES[-1] / LOKI_Q_EDGES[0]) / per_decade)))
        n = (len(arr) // k) * k
        return arr[:n].reshape(-1, k).sum(axis=1), k

    def prediction(self, sample, config, background=None, per_decade=10, power_mw=None, bg_ratio=1.0):
        """Per Q bin, all banks merged (inverse-variance mean, as loki_reduction.combine): Q, the net I(Q) of the
        sample (minus the background), and V such that the standard deviation of I after t seconds of the sample
        (and bg_ratio · t of background) is sqrt(V / t)."""
        pf = (power_now() if power_mw is None else power_mw) / 2.0
        rs = self.rates(sample, config)
        rb = self.rates(background, config) if background else None
        acc_w = acc_wi = None
        for b in ("rear", "middle", "front"):
            ns, k = self.rebin(rs[b][0], per_decade)
            ds, _ = self.rebin(rs[b][1], per_decade)
            ok = ds > 0
            I = np.where(ok, ns / np.where(ok, ds, 1), 0.0)
            V = np.where(ok, ns / pf / np.where(ok, ds, 1) ** 2, np.inf)
            if rb is not None:
                nb, _ = self.rebin(rb[b][0], per_decade)
                db, _ = self.rebin(rb[b][1], per_decade)
                okb = db > 0
                ok &= okb
                I = I - np.where(okb, nb / np.where(okb, db, 1), 0.0)
                V = V + np.where(okb, nb / (pf * bg_ratio) / np.where(okb, db, 1) ** 2, np.inf)
            wgt = np.where(ok & (ns > 0), 1 / V, 0.0)
            acc_w = wgt if acc_w is None else acc_w + wgt
            acc_wi = wgt * I if acc_wi is None else acc_wi + wgt * I
        edges = LOKI_Q_EDGES[::k][:len(acc_w) + 1]
        q = np.sqrt(edges[1:] * edges[:-1])
        ok = acc_w > 0
        I = np.where(ok, acc_wi / np.where(ok, acc_w, 1), np.nan)
        V = np.where(ok, 1 / np.where(ok, acc_w, 1), np.inf)
        return dict(q=q, edges=edges, I=I, V=V, covered=ok)

    @staticmethod
    def time_for(pred, qmin, qmax, p, criterion="median"):
        """Counting time with the sample [s] for a relative uncertainty p of the net I(Q) in [qmin, qmax]: in every
        Q bin ("every") or in the median bin ("median": the deep minima of I(Q) excepted)."""
        k = pred["covered"] & (pred["q"] >= qmin) & (pred["q"] <= qmax) & (pred["I"] > 0)
        if not k.any():
            raise ValueError("this setting does not cover that Q range (or the sample does not scatter there)")
        tq = pred["V"][k] / (p * pred["I"][k]) ** 2
        return float(tq.max() if criterion == "every" else np.median(tq)), tq, k

    def block(self, label, t, n_samples, n_backgrounds, bg_ratio, overheads=None, first_block=False,
              new_config=True):
        ov = _overheads(LOKI_OVERHEADS, overheads)
        t = max(t, ov["min_count_s"])                 # the shortest practical measurement (assumption)
        rows = []
        if first_block:
            rows.append(("Start of the experiment", ov["setup_h"] * 3600, "assumption"))
        if new_config and not first_block:
            rows.append(("Change of configuration", ov["config_min"] * 60, "assumption"))
        rows.append(("Loading the sample changer", ov["load_min"] * 60, "assumption"))
        rows.append((f"Counting: {n_samples} sample(s) of {fmt_time(t)}", n_samples * t,
                     "computed by the twin (Poisson statistics)"))
        rows.append((f"Counting: {n_backgrounds} solvent(s) or background(s) of {fmt_time(bg_ratio * t)}",
                     n_backgrounds * bg_ratio * t, "computed (the uncertainty above includes it)"))
        rows.append(("Sample changes", (n_samples + n_backgrounds) * ov["change_min"] * 60, "assumption"))
        rows.append(("Transmission measurements", (n_samples + n_backgrounds) * ov["trans_min"] * 60, "assumption"))
        rows.append(("Empty beam", ov["empty_min"] * 60, "assumption"))
        rows.append(("Blocked beam", ov["dark_min"] * 60, "assumption"))
        return [(f"{label}: {s}", tt, how) for s, tt, how in rows]


class LokiEstimator:
    """B. "How long would this take at ESS?" for LoKI (widgets)."""

    def __init__(self, proposal=None, planner=None):
        w, iw = _ui()
        self.w, self.iw = w, iw
        self.p = planner or LokiPlanner(proposal)
        names = self.p.scatterers()
        self.sample = w.Dropdown(options=names, value="silica_spheres" if "silica_spheres" in names else names[0],
                                 description="Sample")
        self.bg = w.Dropdown(options=[("none", None)] + [(n, n) for n in names],
                             value="d2o" if "d2o" in names else None, description="Solvent or background")
        self.config = w.Dropdown(options=list(LOKI_CONFIGS), value=list(LOKI_CONFIGS)[0], description="Setting")
        self.qrange = w.FloatLogSlider(value=0.01, base=10, min=-2.5, max=-0.3, step=0.05, description="Q from [Å⁻¹]")
        self.qmax = w.FloatLogSlider(value=0.1, base=10, min=-2.5, max=-0.3, step=0.05, description="Q to [Å⁻¹]")
        self.per_dec = w.Dropdown(options=[("10 per decade (coarse)", 10), ("20 per decade", 20),
                                           ("45 per decade (the twin's reduction)", 45)], value=20,
                                  description="Q bins")
        self.unc = w.Dropdown(options=[(f"{v:g} %", v / 100) for v in (1, 2, 3, 5, 10, 20)], value=0.05,
                              description="Uncertainty of I(Q) per bin")
        self.crit = w.ToggleButtons(options=[("median bin", "median"), ("every bin", "every")], value="median",
                                    description="Reached in")
        self.n_smp = w.BoundedIntText(value=1, min=1, max=200, description="Number of samples")
        self.n_bg = w.BoundedIntText(value=1, min=0, max=50, description="Number of solvents or backgrounds")
        self.bg_ratio = w.BoundedFloatText(value=1.0, min=0.1, max=20, step=0.5,
                                           description="Background time (x sample time)")
        p0 = power_now()
        self.power = w.ToggleButtons(options=[("2 MW (now)", 2.0), ("3 MW", 3.0), ("5 MW (design)", 5.0)],
                                     value=min((2.0, 3.0, 5.0), key=lambda v: abs(v - p0)), description="Source power")
        self.go = w.Button(description="Compute the counting time", button_style="primary", icon="calculator",
                           layout=w.Layout(width="260px"))
        self.add = w.Button(description="Add to my plan", icon="plus", disabled=True, layout=w.Layout(width="200px"))
        self.fig = w.Image(format="png", layout=w.Layout(width="560px"))
        self.result = w.HTML()
        self.plan = _Plan("loki", proposal, LOKI_OVERHEADS)
        self._last = None
        self.go.on_click(lambda _: self.compute())
        self.add.on_click(lambda _: self._add())
        ctl = [self.sample, self.bg, self.config, self.qrange, self.qmax, self.per_dec, self.unc, self.crit,
               self.n_smp, self.n_bg, self.bg_ratio, self.power]
        for c in ctl:
            c.observe(lambda _: setattr(self.add, "disabled", True), names="value")
        self.widget = w.VBox([w.HTML(CSS), iw._panel(ctl), w.HBox([self.go, self.add]), self.result, self.fig,
                              self.plan.widget])

    def compute(self):
        try:
            self.result.value = ("<div class='pc-box'>Computing (a sample or setting never simulated: a McStas "
                                 "simulation of about a minute, once)...</div>")
            self.result.value = self._compute()
            self.add.disabled = False
        except Exception as ex:                                      # noqa: BLE001
            self.result.value = f"<div class='pc-box pc-warn'>Not computed: {type(ex).__name__}: {ex}</div>"

    def _compute(self):
        import matplotlib.pyplot as plt
        p = self.p
        cfg = LOKI_CONFIGS[self.config.value]
        smp, bg, power, pu = self.sample.value, self.bg.value, self.power.value, self.unc.value
        qmin, qmax = sorted((self.qrange.value, self.qmax.value))
        pred = p.prediction(smp, cfg, bg, self.per_dec.value, power, self.bg_ratio.value)
        t_need, tq, k = p.time_for(pred, qmin, qmax, pu, self.crit.value)
        t = max(t_need, self.plan.overheads()["min_count_s"])
        cov = pred["q"][pred["covered"] & (pred["I"] > 0)]
        warn = []
        if cov.size and (qmin < cov.min() * 0.999 or qmax > cov.max() * 1.001):
            warn.append(f"This setting measures Q from {cov.min():.3g} to {cov.max():.3g} Å⁻¹ only: the coach used "
                        f"the part of your range inside it. Another setting (or two) for the rest.")
        if self.crit.value == "every" and tq.max() > 20 * np.median(tq):
            warn.append("A few Q bins (the minima of I(Q)) need far more time than the others: is the precision "
                        "needed there? (choose 'median bin')")
        if bg is None:
            warn.append("No background: the solvent and the cell scatter too, and must be measured and subtracted "
                        "in a real experiment.")
        sig = np.sqrt(pred["V"] / t)
        fig, ax = plt.subplots(figsize=(5.6, 3.6))
        ok = pred["covered"] & (pred["I"] > 0)
        ax.errorbar(pred["q"][ok], pred["I"][ok], yerr=np.minimum(sig[ok], 0.99 * pred["I"][ok]), fmt="o", ms=3,
                    color="#1E7B4E", ecolor="#1E7B4E", label=f"predicted, {fmt_time(t)} per sample")
        ax.axvspan(qmin, qmax, color="#C7711A", alpha=0.12, label="your Q range")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Q [Å⁻¹]")
        ax.set_ylabel("dΣ/dΩ [cm⁻¹ sr⁻¹]" + (" (background subtracted)" if bg else ""))
        ax.legend(fontsize=8)
        ax.set_title(f"{smp}: I(Q) and its uncertainty after the counting time", fontsize=10)
        fig.tight_layout()
        self.fig.value = self.iw._png(fig)
        rs = p.rates(smp, cfg)
        tot = sum(n.sum() for n, _ in rs.values()) * power / 2
        how = (f"<li>The twin simulates the sample in this setting (McStas, official LoKI model): "
               f"<span class='pc-num'>{tot:.3g}</span> scattered neutrons per second reach the detector pixels "
               f"at {power:g} MW (beam stop and hidden pixels excluded).</li>"
               f"<li>Each Q bin counts its neutrons: N counts have a noise √N. The background "
               f"({bg or 'none'}) is counted too and subtracted, and its noise adds. The banks that see the same Q "
               f"are merged.</li>"
               f"<li>For ± {pu * 100:g} % in the {self.crit.value} Q bin between {qmin:.3g} and {qmax:.3g} Å⁻¹ "
               f"({self.per_dec.value} bins per decade): <span class='pc-num'>{fmt_time(t_need)}</span> per sample, "
               f"the background {self.bg_ratio.value:g} times as long. Coarser bins (fewer per decade) collect more "
               f"neutrons each: shorter.</li>"
               f"<li>This is the counting statistics of the scattered neutrons, the usual estimate of a proposal. "
               f"The error bars of the ESS reduction (esssans) also carry the noise of the normalization (beam "
               f"monitors, direct beam), counted in the safe way (upper bound): in the twin they come out "
               f"about 2.5 to 5 times larger (rear bank 4.7, middle banks 2.6, test of 2026-11-27 with the silica spheres)"
               f". Count longer if your result depends on those error bars.</li>")
        col, skip, det = cfg
        if t_need < t:
            how += (f"<li class='pc-warn'>{fmt_time(t_need)} is shorter than the shortest practical measurement "
                    f"({fmt_time(t)}, an assumption you can change in the overheads): the plan counts "
                    f"{fmt_time(t)}, which gives ± {pu * 100 * np.sqrt(t_need / t):.2g} % instead.</li>")
        sentence = (f"For {self.n_smp.value} sample(s) we will measure {fmt_time(t)} each with the {col} "
                    f"collimation{' and pulse skipping' if skip == 'on' else ''} and the rear detector at {det:g} m, "
                    f"to reach ± {pu * 100:g} % on the {'background-subtracted ' if bg else ''}I(Q) "
                    f"({self.crit.value} bin, {self.per_dec.value} bins per decade) between {qmin:.3g} and "
                    f"{qmax:.3g} Å⁻¹, with {self.n_bg.value} solvent/background measurement(s) of "
                    f"{fmt_time(self.bg_ratio.value * t)}, transmissions and an empty beam.")
        detail = (f"{smp} (background {bg or 'none'}), {col} collimation, pulse skipping {skip}, detector {det:g} m, "
                  f"{power:g} MW: {tot:.3g} scattered neutrons/s on the detector (McStas, masks included); ± "
                  f"{pu * 100:g} % in the {self.crit.value} bin of {qmin:.3g}-{qmax:.3g} Å⁻¹: {fmt_time(t)} "
                  f"(Poisson).")
        label = f"Block {len(self.plan.blocks) + 1} ({col}{', skip' if skip == 'on' else ''}, {det:g} m)"
        new = not self.plan.blocks or self.plan.blocks[-1]["mode"] != cfg
        args = (label, t, self.n_smp.value, self.n_bg.value, self.bg_ratio.value)
        self._last = dict(mode=cfg, power=power, sentence=sentence, details=[detail],
                          rows=lambda ov, first, a=args, nw=new: self.p.block(*a, ov, first, nw))
        block = with_availability(self.p.block(*args, self.plan.overheads(), not self.plan.blocks, new),
                                  self.plan.overheads().get("availability_pct", 100.0))
        w_html = "".join(f"<p class='pc-warn'>⚠ {x}</p>" for x in warn)
        return (f"<div class='pc-box'><b>Counting time per sample: <span class='pc-num'>{fmt_time(t)}</span></b> "
                f"({t:.0f} s){w_html}<ul>{how}</ul><b>This block</b> (counting computed, overheads assumed):"
                f"{_table(block)}</div>")

    def _add(self):
        if self._last:
            self.plan.add(self._last)
            self._last = None
            self.add.disabled = True


# =========================================================================== A. strategy (ODIN)
def fit_edge(lam, M, T, var):
    """Least-squares fit of the edge model of OdinPlanner.edge_model (θ = ε, ln A, slope, width factor) to a measured
    transmission; returns (θ, standard deviation of ε)."""
    from scipy.optimize import least_squares
    wgt = 1 / np.sqrt(var)
    r = least_squares(lambda th: (M(th) - T) * wgt, x0=[0.0, 0.0, 0.0, 0.0], x_scale=[1e-4, 1e-2, 1e-2, 1e-1])
    try:
        cov = np.linalg.inv(r.jac.T @ r.jac)
        s = float(np.sqrt(cov[0, 0]))
    except np.linalg.LinAlgError:
        s = np.nan
    return r.x, s


class OdinStrategy:
    """A. "What should I measure first?" for ODIN: the funnel of the instrument scientists, simulated on the
    student's sample (hybrid mode, short counts), against the WFM mode from the start for the same beam time."""

    def __init__(self, estimator):
        w, iw = _ui()
        self.w, self.iw, self.e, self.p = w, iw, estimator, estimator.p
        self.t1 = w.BoundedIntText(value=10, min=1, max=600, description="1. Survey, camera [s]")
        self.t2 = w.BoundedIntText(value=60, min=5, max=3600, description="2. Spectrum, natural mode [s]")
        self.t3 = w.BoundedIntText(value=600, min=10, max=14400, description="3. Edge, WFM mode [s]")
        self.go = w.Button(description="Simulate the three steps", button_style="primary", icon="play",
                           layout=w.Layout(width="260px"))
        self.fig = w.Image(format="png", layout=w.Layout(width="900px"))
        self.out = w.HTML()
        self.go.on_click(lambda _: self.run())
        self.widget = w.VBox([w.HTML(CSS + (
            "<div class='pc-box'>Your sample and square are those of the other tab (<i>How long would this take at ESS?</i>, steps 1 and 2). The twin measures each step "
            "(hybrid mode: the same physics as in NICOS, without writing files), each with its open beam of the same "
            "length. Below, the same beam time as steps 1 and 2 spent in the WFM mode from the start.</div>")),
            iw._panel([self.t1, self.t2, self.t3]), self.go, self.out, self.fig])

    def run(self):
        try:
            self.out.value = "<div class='pc-box'>Measuring with the twin (about a minute)...</div>"
            self.out.value = self._run()
        except Exception as ex:                                     # noqa: BLE001
            self.out.value = f"<div class='pc-box pc-warn'>Not simulated: {type(ex).__name__}: {ex}</div>"

    def _pair(self, kind, cfg, t, **kw):
        """(sample, open beam) measured by the twin: images (camera) or cubes (histogram mode)."""
        o = self.p.instrument()
        o.power_mw = self.e.power.value
        st = self.p.state(cfg)
        o.move(choppers=st["choppers"], wfm_delta=st["wfm_delta"], pinhole=st["pinhole"], diffuser="in",
               shutter="open", sample=self.e.sample.value, stage_rot=0.0)
        out = []
        for x in (0.0, 0.5):
            o.move(stage_x=x)
            if kind == "camera":
                o.camera(t, write=False)
                out.append(o.last_image.astype(float) - 2.0 * t)          # the camera's dark (expected) subtracted
            else:
                o.tof_image(t, write=False, **kw)
                out.append(o.last_cube.astype(float))
        return out

    def _region(self, n):
        """Pixel slices of the region (1 mm around the chosen center) in an n x n image of the field."""
        px = ODIN_FIELD_MM / n
        sl = []
        for c in (self.e.cx.value, self.e.cy.value):
            i0 = int(np.clip(np.floor((c - 0.5 + ODIN_FIELD_MM / 2) / px), 0, n - 1))
            i1 = int(np.clip(np.ceil((c + 0.5 + ODIN_FIELD_MM / 2) / px), i0 + 1, n))
            sl.append(slice(i0, i1))
        return sl[1], sl[0]                    # rows (y), columns (x)

    def _run(self):
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle
        p, smp = self.p, self.e.sample.value
        t1, t2, t3 = self.t1.value, self.t2.value, self.t3.value
        D = 0.03
        cam, nat = dict(choppers="natural", pinhole=D, detector="camera"), dict(choppers="natural", pinhole=D)
        wfm = dict(choppers="wfm", wfm_delta=0.30, pinhole=D)
        h = ODIN_FIELD_MM / 2
        # 1. survey
        E, O = self._pair("camera", cam, t1)
        T1 = E / np.where(O > 0, O, np.nan)
        ry, rx = self._region(128)
        n1 = float(np.nanstd(T1[ry, rx]) / np.nanmean(T1[ry, rx]))
        # 2. spectrum, natural, on the region
        le = np.arange(1.0, 8.8001, 0.02)
        Ec, Oc = self._pair("tof", nat, t2, pixels=64, lam_range=(le[0], le[-1] + 1e-9), lam_bin=0.02)
        ry64, rx64 = self._region(64)
        lc = 0.5 * (le[1:] + le[:-1])
        e2, o2 = Ec[:len(lc), ry64, rx64].sum(axis=(1, 2)), Oc[:len(lc), ry64, rx64].sum(axis=(1, 2))
        T2 = e2 / np.maximum(o2, 1)
        s2 = T2 * np.sqrt(1 / np.maximum(e2, 1) + 1 / np.maximum(o2, 1))
        edges = p.edges(smp, (self.e.cx.value, self.e.cy.value), 1.0)
        # 3. the strongest edge, WFM, region of 1 mm
        res3 = None
        if edges:
            lam0 = edges[0][0]
            side = (rx.stop - rx.start) * ODIN_FIELD_MM / 128
            lam, M = p.edge_model(smp, wfm, lam0, (self.e.cx.value, self.e.cy.value), side, step=0.004)
            Ec3, Oc3 = self._pair("tof", wfm, t3, pixels=128, lam_range=(lam[0] - 0.002, lam[-1] + 0.002 + 1e-9),
                                  lam_bin=0.004)
            e3, o3 = Ec3[:len(lam), ry, rx].sum(axis=(1, 2)), Oc3[:len(lam), ry, rx].sum(axis=(1, 2))
            T3 = e3 / np.maximum(o3, 1)
            v3 = T3 ** 2 * (1 / np.maximum(e3, 1) + 1 / np.maximum(o3, 1))
            th, s3 = fit_edge(lam, M, T3, v3)
            res3 = dict(lam=lam, T=T3, s=np.sqrt(v3), fit=M(th), lam0=lam0 * (1 + th[0]), sl=s3 * lam0, rel=s3)
        # WFM from the start, with the beam time of steps 1 + 2
        tw_ = t1 + t2
        Ew, Ow = self._pair("tof", wfm, tw_, pixels=128, lam_range=(le[0], le[-1] + 1e-9), lam_bin=0.02)
        Tw_img = Ew.sum(axis=0) / np.maximum(Ow.sum(axis=0), 1)
        nw = float(Tw_img[ry, rx].std() / Tw_img[ry, rx].mean())
        ew, ow = Ew[:len(lc), ry, rx].sum(axis=(1, 2)), Ow[:len(lc), ry, rx].sum(axis=(1, 2))
        Tw = ew / np.maximum(ow, 1)
        sw = Tw * np.sqrt(1 / np.maximum(ew, 1) + 1 / np.maximum(ow, 1))
        # times WFM would need to match steps 1 and 2 (the estimator: same noise, rates of the twin)
        power = self.e.power.value
        rW = p.counts(smp, cam, ODIN_FIELD_MM / 128, (self.e.cx.value, self.e.cy.value), power_mw=power)
        rF = p.counts(smp, wfm, ODIN_FIELD_MM / 128, (self.e.cx.value, self.e.cy.value), power_mw=power)
        k_img = p.time_from_rates(rF, 0.02) / p.time_from_rates(rW, 0.02)
        rN = p.counts(smp, nat, 1.0, (self.e.cx.value, self.e.cy.value), band=(3.0, 5.0), power_mw=power)
        rF2 = p.counts(smp, wfm, 1.0, (self.e.cx.value, self.e.cy.value), band=(3.0, 5.0), power_mw=power)
        k_spec = p.time_from_rates(rF2, 0.02) / p.time_from_rates(rN, 0.02)

        fig, axs = plt.subplots(2, 3, figsize=(13.5, 7.6))
        vmax = 1.1
        for ax, img, title in ((axs[0, 0], T1, f"1. Survey, camera, natural mode, {t1} s"),
                               (axs[1, 0], Tw_img, f"WFM from the start, {tw_} s (all wavelengths summed)")):
            im = ax.imshow(img, origin="lower", extent=(-h, h, -h, h), cmap="gray", vmin=0, vmax=vmax)
            ax.add_patch(Rectangle((rx.start * ODIN_FIELD_MM / 128 - h, ry.start * ODIN_FIELD_MM / 128 - h),
                                   (rx.stop - rx.start) * ODIN_FIELD_MM / 128, (ry.stop - ry.start) * ODIN_FIELD_MM / 128,
                                   fill=False, ec="#C7711A", lw=1.5))
            ax.set_title(title, fontsize=10)
            ax.set_xlabel("x [mm]")
            ax.set_ylabel("y [mm]")
            fig.colorbar(im, ax=ax, fraction=0.046, label="T")
        for ax, T, s, title in ((axs[0, 1], T2, s2, f"2. Natural mode, {t2} s: T(λ) in the region"),
                                (axs[1, 1], Tw, sw, f"WFM from the start, {tw_} s: T(λ) in the region")):
            ax.errorbar(lc[:len(T)], T, yerr=s, fmt=".", ms=2, color="#1E7B4E", ecolor="#8A938A", elinewidth=0.6)
            for l0, _ in edges[:3]:
                ax.axvline(l0, color="#C7711A", lw=0.8, ls="--")
            ax.set_xlabel("wavelength λ [Å]")
            ax.set_ylabel("transmission T")
            ax.set_title(title, fontsize=10)
            ax.set_ylim(0, max(1.1, float(np.nanpercentile(T, 99)) * 1.1))
        ax = axs[0, 2]
        if res3:
            ax.errorbar(res3["lam"], res3["T"], yerr=res3["s"], fmt=".", ms=2, color="#1E7B4E", ecolor="#8A938A",
                        elinewidth=0.6, label="measured")
            ax.plot(res3["lam"], res3["fit"], color="#B4562B", lw=1.4, label="fit of the edge")
            ax.axvline(res3["lam0"], color="#C7711A", lw=0.8, ls="--")
            ax.set_title(f"3. WFM, {t3} s: edge at {res3['lam0']:.4f} ± {res3['sl']:.4f} Å", fontsize=10)
            ax.legend(fontsize=8)
            ax.set_xlabel("wavelength λ [Å]")
            ax.set_ylabel("transmission T")
        else:
            ax.text(0.5, 0.5, "No Bragg edge in this region:\nno step 3 (an amorphous or empty region?)",
                    ha="center", va="center", transform=ax.transAxes)
            ax.set_axis_off()
        axs[1, 2].set_axis_off()
        axs[1, 2].text(0.0, 0.95, "Same beam time, two strategies:\n\n"
                       f"Funnel, steps 1 + 2 ({tw_} s): an image\nwith {n1 * 100:.1f} % noise per 110 µm pixel, and\n"
                       f"the spectrum of the region: where the\nedges are.\n\n"
                       f"WFM from the start ({tw_} s): the image has\n{nw * 100:.1f} % noise per 110 µm pixel, the "
                       f"spectrum\nis {np.nanmedian(sw / np.maximum(Tw, 1e-9)) / np.nanmedian(s2 / np.maximum(T2, 1e-9)):.1f}"
                       f" times noisier.\n\nTo see as much, WFM would need\n{k_img:.0f} times the survey's time "
                       f"(image) and\n{k_spec:.0f} times the natural mode's time\n(spectrum, 3–5 Å).",
                       va="top", fontsize=10, transform=axs[1, 2].transAxes)
        fig.tight_layout()
        self.fig.value = self.iw._png(fig)
        cost = 2 * (t1 + t2 + t3)
        rows = [("1. Survey, camera, natural mode", 2 * t1, f"where the sample is and where its contrast is: {n1 * 100:.1f} % "
                 f"noise per 110 µm pixel; no wavelengths"),
                ("2. Spectrum, natural mode, 1 mm region", 2 * t2,
                 "the Bragg edges of the region (2 % resolution): " + (", ".join(f"{l:.2f} Å" for l, _ in
                                                                                  sorted(edges[:3])) or "none")),
                ("3. Edge, WFM mode, 1 mm region", 2 * t3, (f"the edge at {res3['lam0']:.4f} ± {res3['sl']:.4f} Å "
                 f"(± {res3['rel'] * 100:.3f} %)" if res3 else "no edge: not needed"))]
        h_rows = "".join(f"<tr><td>{a}</td><td>{fmt_time(b)}</td><td>{c}</td></tr>" for a, b, c in rows)
        return (f"<div class='pc-box'><table><tr><th>Step</th><th>Beam time (with its open beam)</th>"
                f"<th>What it shows</th></tr>{h_rows}<tr><td><b>Total</b></td><td><b>{fmt_time(cost)}</b></td>"
                f"<td></td></tr></table>"
                f"<p>Why the funnel: the camera in natural mode has <span class='pc-num'>{k_img:.0f}</span> times "
                f"more useful neutrons per pixel than WFM, the natural mode <span class='pc-num'>{k_spec:.0f}</span> "
                f"times more than WFM in the 3–5 Å band (rates of the twin, {power:g} MW). A few seconds of camera "
                f"images tell where to look, a minute of natural mode whether there are edges and where; the slow, precise WFM mode is "
                f"then spent only on the region and the edge that answer your question. Starting with WFM costs the "
                f"same beam time for a much noisier overview. (Pinhole 30 mm for every step; the open beams are "
                f"counted as long as each step.)</p>"
                f"<p>Each step is a block of your plan: use the estimator above for each, with the precision you "
                f"need.</p></div>")


def proposal_texts(instr, est):
    """Texts for the proposal of a free beamtime (free_beamtime_page: the sections of a real proposal, NNSP), from the
    coach: s5 (the plan and the beam time, from the blocks added to the plan), s0 and s2 (suggestions: why this
    instrument, why this technique, from the setting chosen in the coach). why_not: why there is nothing yet."""
    if est is None:
        return dict(why_not="Open the proposal coach first.")
    out = {}
    plan = est.plan
    rows = plan.rows()
    if rows:
        tot = sum(t for _, t, _ in rows)
        lines = [plan.text(), ""]
        lines += [f"- {d}" for b in plan.blocks for d in b["details"]]
        lines += ["", f"Beam time, set-up included: {hours(tot):.1f} h, {shifts_text(tot, long=True)} (the "
                      f"overheads are assumptions, to check with the instrument team; the plan is saved as "
                      f"proposal_plan.md)."]
        out["s5"] = "\n".join(lines)
    if instr == "odin":
        mode = est.mode.value
        cam = "integrating camera" in mode
        tomo = est.kind.value == "Tomography"
        edge = est.goal.value != "Image noise"
        if edge:
            tech = ("Bragg-edge imaging: ODIN measures the wavelength of each neutron by its time of flight from the "
                    "pulsed source, so one exposure gives the transmission of every pixel at every wavelength; the "
                    "position of a Bragg edge gives the spacing of the crystal planes, pixel by pixel.")
            why_n = ("Neutrons cross millimeters to centimeters of metal, and their wavelength matches the spacing of "
                     "crystal planes: a map of the structure inside a part, which X-rays of a laboratory source cannot "
                     "cross.")
        else:
            tech = (("Neutron tomography" if tomo else "Neutron radiography") + " with the integrating camera in the "
                    "natural mode (the most neutrons, all the wavelengths added)" if cam else
                    ("Neutron tomography" if tomo else "Neutron radiography") + " with the Timepix3 camera, every "
                    "neutron sorted by its wavelength (time of flight)") + "."
            why_n = ("Neutrons are stopped strongly by hydrogen (water, polymers, organic matter) and some light "
                     "elements, and cross heavy metals and rocks easily: the opposite contrast of X-rays.")
        out["s0"] = (f"ODIN, the imaging instrument of ESS: {tech} Its pinhole sets the sharpness against the flux "
                     f"(L/D), and its choppers the wavelength resolution, from the natural mode to WFM.")
        out["s2"] = f"Why neutrons: {why_n} Why ODIN and this technique: {tech}"
    elif instr == "loki":
        out["s0"] = ("LoKI, the small-angle neutron scattering (SANS) instrument of ESS: sizes and shapes from about 1 "
                     "to 100 nm, in a single setting over a wide Q range thanks to the time of flight and its "
                     "nine detector banks (rear, middle and front, at three distances from the sample).")
        out["s2"] = ("Why neutrons: the contrast can be tuned by mixing H2O and D2O (or by deuterating a part), and "
                     "neutrons cross cells and sample environments. Why LoKI and SANS: the size, the shape and the "
                     "interactions of the objects, averaged over the whole sample.")
    if "s5" not in out:
        out["why_not"] = ("Your plan is empty: in the coach, compute a counting time (step 5) and click Add to my "
                          "plan, then come back here.")
    return out


def coach(instr, proposal=None):
    """The proposal coach of a beamtime notebook: the estimator (B), then for ODIN the strategy advisor (A)."""
    from IPython.display import display
    w, _ = _ui()
    proposal = None if str(proposal) in ("", "None") else str(proposal)
    if instr == "odin":
        est = OdinEstimator(proposal)
        strat = OdinStrategy(est)
        tabs = w.Tab(children=[strat.widget, est.widget])
        tabs.set_title(0, "What should I measure first?")
        tabs.set_title(1, "How long would this take at ESS?")
    elif instr == "loki":
        est = LokiEstimator(proposal)
        strat = LokiStrategy(est)
        tabs = w.Tab(children=[strat.widget, est.widget])
        tabs.set_title(0, "What should I measure first?")
        tabs.set_title(1, "How long would this take at ESS?")
    else:
        raise ValueError(f"no proposal coach for {instr}")
    # A first (what to measure first), then B (how long): the order of a proposal (her remark, 2026-12-01); the
    # titles whole and in the font of the pages (twin.css: .twin-coach-tabs)
    display(tabs.add_class("twin-coach-tabs"))
    return est


class LokiStrategy:
    """A. "What should I measure first?" for LoKI: a short survey with the short collimation (the most flux, the
    coarsest Q resolution and the highest smallest Q) to see the shape of I(Q), then the long collimation and far
    detector only if the low Q matters. Each setting from the McStas simulation of the sample in the twin; the
    noise of a count of the chosen time drawn from Poisson statistics (the counts of each Q bin)."""

    SURVEY = ("3m", "off", 5.0)
    FINE = ("8m", "off", 10.0)

    def __init__(self, estimator):
        w, iw = _ui()
        self.w, self.iw, self.e, self.p = w, iw, estimator, estimator.p
        self.t1 = w.BoundedIntText(value=120, min=1, max=36000, description="1. Survey, 3 m / 5 m [s]")
        self.t2 = w.BoundedIntText(value=1200, min=1, max=36000, description="2. Low Q, 8 m / 10 m [s]")
        self.go = w.Button(description="Simulate the two steps", button_style="primary", icon="play",
                           layout=w.Layout(width="260px"))
        self.fig = w.Image(format="png", layout=w.Layout(width="900px"))
        self.out = w.HTML()
        self.go.on_click(lambda _: self.run())
        self.widget = w.VBox([w.HTML(CSS + (
            "<div class='pc-box'>Your sample and background are those of the other tab (<i>How long would this take at ESS?</i>). A setting never simulated for "
            "this sample runs McStas once (about a minute). The noise of each count is drawn from the counts the "
            "twin gives in each Q bin (Poisson).</div>")), iw._panel([self.t1, self.t2]), self.go, self.out,
            self.fig])

    def run(self):
        try:
            self.out.value = "<div class='pc-box'>Simulating with the twin...</div>"
            self.out.value = self._run()
        except Exception as ex:                                     # noqa: BLE001
            self.out.value = f"<div class='pc-box pc-warn'>Not simulated: {type(ex).__name__}: {ex}</div>"

    def _run(self):
        import matplotlib.pyplot as plt
        smp, bg, power = self.e.sample.value, self.e.bg.value, self.e.power.value
        rng = np.random.default_rng()
        t1, t2 = self.t1.value, self.t2.value
        a = self.p.prediction(smp, self.SURVEY, bg, 20, power)
        b = self.p.prediction(smp, self.FINE, bg, 20, power)
        fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
        info = []
        for ax, (pred, t, title) in zip(axs, ((a, t1, f"1. Survey: 3 m collimation, detector 5 m, {fmt_time(t1)}"),
                                             (b, t1, f"8 m / 10 m from the start, same {fmt_time(t1)}"))):
            ok = pred["covered"] & (pred["I"] > 0)
            s = np.sqrt(pred["V"][ok] / t)
            y = pred["I"][ok] + rng.normal(0, s)
            good = y > 0
            ax.errorbar(pred["q"][ok][good], y[good], yerr=np.minimum(s[good], 0.99 * y[good]), fmt="o", ms=3,
                        color="#1E7B4E", ecolor="#8A938A")
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xlabel("Q [Å⁻¹]")
            ax.set_title(title, fontsize=10)
            info.append((pred["q"][ok].min(), pred["q"][ok].max(), float(np.median(s / pred["I"][ok]))))
        axs[0].set_ylabel("dΣ/dΩ [cm⁻¹ sr⁻¹]" + (" (background subtracted)" if bg else ""))
        # step 2 with its own time, overlaid on the survey
        ok = b["covered"] & (b["I"] > 0)
        s2 = np.sqrt(b["V"][ok] / t2)
        y2 = b["I"][ok] + rng.normal(0, s2)
        g2 = y2 > 0
        axs[0].errorbar(b["q"][ok][g2], y2[g2], yerr=np.minimum(s2[g2], 0.99 * y2[g2]), fmt="s", ms=3,
                        color="#C7711A", ecolor="#C7711A", alpha=0.8, label=f"2. then 8 m / 10 m, {fmt_time(t2)}")
        axs[0].legend(fontsize=8)
        fig.tight_layout()
        self.fig.value = self.iw._png(fig)
        ratio = info[1][2] ** 2 / info[0][2] ** 2
        return (f"<div class='pc-box'><ul>"
                f"<li>Survey (3 m / 5 m, {fmt_time(t1)}): Q from {info[0][0]:.3g} to {info[0][1]:.3g} Å⁻¹, median "
                f"uncertainty <span class='pc-num'>{info[0][2] * 100:.1f} %</span> per bin (20 per decade). Enough to "
                f"see the shape: a plateau (Guinier region), oscillations (monodisperse particles), a power law "
                f"(surfaces, fractals).</li>"
                f"<li>8 m / 10 m for the same time: Q from {info[1][0]:.3g} to {info[1][1]:.3g} Å⁻¹, median "
                f"uncertainty <span class='pc-num'>{info[1][2] * 100:.1f} %</span>: the long collimation has far "
                f"fewer neutrons; to reach the survey's precision it needs about {ratio:.0f} times its time.</li>"
                f"<li>So: survey first; spend the long collimation only if your question needs the low Q (large "
                f"objects, a Guinier region below the survey's smallest Q) or the better resolution. Put both blocks "
                f"in your plan with the estimator.</li></ul></div>")
