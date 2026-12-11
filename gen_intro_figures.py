"""Explanatory figures of the introductions to the instruments (twin/figures/), embedded in the
introductions in modules (odin/experiments/introduction, loki/experiments/introduction).

    python gen_intro_figures.py

odin_beam_size.png  The beam on the sample at positions 1 and 2 (recorded runs of the twin), with the fields of the camera.
odin_beamline.png   ODIN from the source to the camera: moderator, choppers, guide, pinhole, sample, detector
                    (distances of the official McStas model and of the ODIN NeXus file).
odin_beamline_line.png  ODIN on one line (natural mode, the camera 5 cm behind the sample, as in the twin).
contrast_xray_neutron.png  Attenuation coefficients of a few materials, X-rays (100 keV) and neutrons (1.8 Å).
odin_tof.png        Time of flight: distance against time for neutrons of several wavelengths leaving in one ESS
                    pulse; the arrival time at the detector gives the wavelength; the next pulse and frame overlap.
odin_pinhole.png    The pinhole camera: collimation ratio L/D and the blur l·D/L of a point of the sample.
odin_pinhole_shape.png  The opening seen along the beam: two blade sets, one turned by 45° (octagon, real ODIN),
                    and the square of the twin.
loki_beamline.png   LoKI from the source to the detectors: choppers, collimation, sample, the three groups of banks.
loki_q.png          The scattering angle 2θ, the scattering vector Q = 4π sin θ / λ and the sizes it corresponds to.
loki_tof.png        Time of flight on LoKI: the band 3-11.5 Å fits between two pulses with the rear bank at 5 m,
                    not at 10 m.
loki_banks.png      The nine detector banks of LoKI: seen from the sample (angles), side view to scale, and the angles
                    and Q each bank covers (official McStas model, loki_mcstas.PANELS_OFFICIAL).
loki_beam_size.png  The beam on the sample (1 cm x 1 cm) and the direct beam on the rear bank at 5 and 10 m for the
                    three collimations, against the beam stop (recorded beams of the twin: TWIN_RUN_ROOT/loki/front).
loki_detection.png  The straw tubes: a neutron absorbed in the boron-10 of a straw, the position along the straw from
                    the charge at its two ends, and one event turned into 2θ, λ and Q (worked example).
odin_choppers.png   The band choppers (one pulse in two) and the blur of the long pulse.
odin_detector.png   Side view of the detection: scintillator (lithium-6), mirror at 45°, camera out of the beam.
odin_scintillator.png  Thick and thin screens (light spread), and the detection efficiency ε(λ) of the twin.
odin_cameras.png    The two cameras: events (x, y, t) sorted into pictures per wavelength, or one summed picture.
odin_lens.png       The lens: zoom (14 mm of the screen on the chip) or full field (the whole 10 cm), same pixels.
odin_fields.png     A made-up rock seen with the full field (whole, 0.78 mm pixels) and the zoom (14 mm, 0.11 mm).

All numbers are computed here from the constants below (the same as odin/odin_mcstas.py and loki/loki_mcstas.py).
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "figures")
INK, GREEN, ORANGE, GREY, RED, BLUE = "#1B1F24", "#1E7B4E", "#C7711A", "#8A938A", "#B4562B", "#2F5FB3"
import plot_style  # noqa: E402
plot_style.use()                     # the font and palette of the app

H_OVER_M = 3956.034        # m·Å/s: λ[Å] = 3956 / v[m/s]
PERIOD = 1 / 14            # s between two ESS pulses
TAU = 2.86e-3              # s, length of an ESS pulse
# ODIN (odin_mcstas.py; chopper positions: the ODIN NeXus file, distances from the moderator)
ODIN_PINHOLE, ODIN_SAMPLE, ODIN_DET = 50.0, 60.5, 60.55
ODIN_SAMPLE_2 = 64.0       # second measuring position of the real ODIN (L = 14 m, 20 cm x 20 cm field)
ODIN_GUIDE_END = 49.01
ODIN_WFM = (6.85, 7.15)    # the two WFM discs, δ = 0.30 m apart around 7 m
ODIN_CHOPPERS = (8.4, 12.2, 13.6, 17.0, 23.69, 33.0)     # frame-overlap, band-pass and T0 choppers
# Every chopper of the official model (ODIN_instr: guide.py for the positions, choppers.py for the speeds):
# (name, distance from the moderator [m], turns per second, family)
ODIN_CHOPPER_LIST = (("WFM 1–2", 7.0, 56, "wfm"), ("FO 1", 8.392, 42, "fo"), ("BP 1", 8.442, 7, "bp"),
                     ("FO 2", 12.2, 42, "fo"), ("BP 2", 12.25, 7, "bp"), ("T0", 13.603, 28, "t0"),
                     ("FO 3", 16.987, 28, "fo"), ("FO 4", 23.686, 14, "fo"), ("FO 5", 33.005, 14, "fo"))
# LoKI (loki_mcstas.py, virtual_loki.py)
LOKI_SAMPLE = 23.52
LOKI_CHOPPERS = (6.5, 15.21)
LOKI_BANKS = (("front banks", 1.5, 0.75), ("middle banks", 3.1, 0.42), ("rear bank", 5.0, 0.8))   # distance, half-size



def _save(fig, name):
    """The figure as PNG (dpi 150) and as SVG (vectors: what the pages show, sharp at every size; nbfig.figure_cell)."""
    fig.savefig(os.path.join(OUT, name), dpi=150)
    fig.savefig(os.path.join(OUT, os.path.splitext(name)[0] + ".svg"))

def _clean(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_yticks([])


CHOPPER_COLORS = {"wfm": GREEN, "fo": BLUE, "bp": "#7A3FB0", "t0": INK}


def odin_beamline():
    """Top: the whole beamline, with the two measuring positions. Bottom: the chopper section, every chopper named."""
    fig, (ax, az) = plt.subplots(2, 1, figsize=(13, 7.4), gridspec_kw=dict(height_ratios=[1.05, 1]))
    # ---- top: source to camera
    ax.plot([0, ODIN_GUIDE_END], [0, 0], color="#E8C9A0", lw=12, solid_capstyle="butt", zorder=1)
    ax.plot([ODIN_PINHOLE, ODIN_SAMPLE_2 + 0.6], [0, 0], color="#F3E2C6", lw=12, solid_capstyle="butt", zorder=1)
    ax.add_patch(Rectangle((-1.2, -0.55), 1.2, 1.1, color=RED, zorder=3))
    ax.text(-0.6, 1.02, "source\n(moderator)", ha="center", va="bottom", fontsize=10.5, color=INK)
    for _, z, _, fam in ODIN_CHOPPER_LIST:
        ax.add_patch(Rectangle((z - 0.12, -0.55), 0.24, 1.1, color=CHOPPER_COLORS[fam], zorder=3))
    ax.annotate("", (34, 0.95), (6.5, 0.95), arrowprops=dict(arrowstyle="-", color=INK, lw=1))
    ax.text(20.2, 1.02, "choppers, 7 to 33 m (enlarged below)", ha="center", va="bottom", fontsize=10.5, color=INK)
    ax.text(30, -0.62, "neutron guide: mirrors that carry the beam", ha="center", va="top", fontsize=10.5, color=ORANGE)
    ax.add_patch(Rectangle((ODIN_PINHOLE - 0.12, -0.9), 0.24, 0.72, color=INK, zorder=3))
    ax.add_patch(Rectangle((ODIN_PINHOLE - 0.12, 0.18), 0.24, 0.72, color=INK, zorder=3))
    ax.text(ODIN_PINHOLE - 1, 1.02, "pinhole\n(50 m)", ha="center", va="bottom", fontsize=10.5, color=INK)
    for k, (zs, txt, xt) in enumerate(((ODIN_SAMPLE, "position 1: 60.5 m\nfield 10 × 10 cm²", 57.5),
                                       (ODIN_SAMPLE_2, "position 2: 64 m\nfield 20 × 20 cm²", 69.0))):
        ax.add_patch(Rectangle((zs - 0.35, -0.4), 0.3, 0.8, color=GREY, ec=INK, zorder=3))
        ax.add_patch(Rectangle((zs + 0.1, -0.7), 0.25, 1.4, color=GREEN, zorder=3))
        ax.annotate(txt, (zs, 0.75), (xt, 1.35), ha="center", va="bottom", fontsize=10, color=GREEN,
                    arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=1.1, shrinkA=2, shrinkB=2))
    for zs, L, y in ((ODIN_SAMPLE, 10.5, -1.2), (ODIN_SAMPLE_2, 14.0, -1.9)):
        ax.annotate("", (zs - 0.2, y), (ODIN_PINHOLE, y), arrowprops=dict(arrowstyle="<->", color=INK))
        ax.text(ODIN_PINHOLE - 0.5, y, f"L = {L:g} m", ha="right", va="center", fontsize=10.5, color=INK)
    ax.text(66, -0.95, "at each position: the sample\n(gray), the camera (green)\njust behind it", ha="left",
            va="center", fontsize=9.5, color=INK)
    ax.set_xlim(-3, 75); ax.set_ylim(-2.4, 2.6)
    ax.set_xlabel("distance from the source (m)")
    _clean(ax)
    # ---- bottom: the chopper section. Choppers 5 cm apart (FO 1 and BP 1, FO 2 and BP 2) drawn side by side.
    az.plot([5.3, 35], [0, 0], color="#E8C9A0", lw=10, solid_capstyle="butt", zorder=1)
    shift = {"FO 1": -0.17, "BP 1": 0.17, "FO 2": -0.17, "BP 2": 0.17}
    # label tier (y of the text) for each chopper, chosen so that no two labels overlap
    tier = {"WFM 1–2": 1.0, "FO 1": 2.35, "BP 1": -1.0, "FO 2": 1.0, "BP 2": -1.0, "T0": 2.35, "FO 3": 1.0,
            "FO 4": 1.0, "FO 5": 1.0}
    for name, z, nu, fam in ODIN_CHOPPER_LIST:
        c = CHOPPER_COLORS[fam]
        zz = z + shift.get(name, 0.0)
        if fam == "wfm":
            for zw in ODIN_WFM:
                az.add_patch(Rectangle((zw - 0.07, -0.6), 0.14, 1.2, color=c, zorder=3))
        else:
            w = 0.3 if fam == "t0" else 0.16                 # T0: a heavy 20 cm block
            az.add_patch(Rectangle((zz - w / 2, -0.6), w, 1.2, color=c, zorder=3))
        y = tier[name]
        va = "bottom" if y > 0 else "top"
        az.plot([zz, zz], [0.62 if y > 0 else -0.62, y - 0.08 if y > 0 else y + 0.08], color=c, lw=0.8)
        az.text(zz, y, f"{name}\n{z:.1f} m, {nu} Hz", ha="center", va=va, fontsize=9.5, color=c)
    legend = [("WFM: cut the long pulse into six short ones (WFM mode)", "wfm"),
              ("FO (frame overlap): keep the six short pulses apart (WFM mode)", "fo"),
              ("BP (band-pass): one pulse in two, 1 to 9 Å (natural and WFM modes)", "bp"),
              ("T0: closed at the proton impact: stops the flash of fast neutrons and γ (natural and WFM)", "t0")]
    for k, (txt, fam) in enumerate(legend):
        az.add_patch(Rectangle((18.2, -1.55 - 0.62 * k - 0.17), 0.45, 0.34, color=CHOPPER_COLORS[fam]))
        az.text(18.9, -1.55 - 0.62 * k, txt, ha="left", va="center", fontsize=9.5, color=INK)
    az.set_xlim(5, 36); az.set_ylim(-4.2, 3.6)
    az.set_xlabel("distance from the source (m)   (FO 1 / BP 1 and FO 2 / BP 2 are 5 cm apart: drawn side by side)")
    _clean(az)
    fig.tight_layout()
    _save(fig, "odin_beamline.png")
    plt.close(fig)


def odin_tof():
    """Distance against time: neutrons of several wavelengths leaving in one pulse; arrival at the camera."""
    L = ODIN_DET
    fig, ax = plt.subplots(figsize=(12, 5.2))
    lams = [(1.0, "#7A3FB0"), (2.0, BLUE), (4.0, GREEN), (6.0, ORANGE), (8.0, RED)]
    tmax = 150.0
    for k in range(3):                                        # three source pulses
        t0 = k * PERIOD * 1e3
        ax.add_patch(Rectangle((t0, -1.5), TAU * 1e3, 1.5, color=RED if k == 0 else "#D9A7A0", zorder=3))
        ax.text(t0 + 1.4, -3.9, f"pulse {k + 1}", ha="center", va="top", fontsize=10, color=INK)
    for lam, c in lams:                                        # pulse 1: one line per wavelength
        t = lam * L / H_OVER_M * 1e3                           # ms to reach the camera
        ax.plot([0, t], [0, L], color=c, lw=2)
        if t < tmax - 4:
            ax.plot(t, L, "o", color=c, ms=6, zorder=4)
            ax.text(t, L + 1.6, f"{lam:g} Å\n{t:.0f} ms", ha="center", va="bottom", fontsize=10, color=c)
    t2 = PERIOD * 1e3                                          # pulse 2: its fastest neutrons (1 Å), dashed
    ta = 1.0 * L / H_OVER_M * 1e3
    ax.plot([t2, t2 + ta], [0, L], color="#7A3FB0", lw=1.6, ls="--")
    ax.plot(t2 + ta, L, "o", color="#7A3FB0", ms=6, mfc="white", zorder=4)
    ax.annotate("the 1 Å neutrons of pulse 2\narrive before the 6 Å neutrons\nof pulse 1: frame overlap",
                (t2 + ta, L), (98, 22), fontsize=10, color="#7A3FB0", ha="left", va="center",
                arrowprops=dict(arrowstyle="->", color="#7A3FB0"))
    ax.axhline(L, color=INK, lw=1.2)
    ax.text(tmax - 1, L - 1.5, "camera, 60.55 m", ha="right", va="top", fontsize=10.5, color=INK)
    ax.annotate("", (PERIOD * 1e3, -8.5), (0, -8.5), arrowprops=dict(arrowstyle="<->", color=INK))
    ax.text(PERIOD * 1e3 / 2, -9.3, "71.4 ms between two pulses (14 per second)", ha="center", va="top", fontsize=10,
            color=INK)
    ax.set_xlim(-3, tmax); ax.set_ylim(-14, 74)
    ax.set_xlabel("time (ms)"); ax.set_ylabel("distance from the source (m)")
    ax.set_yticks([0, 20, 40, 60])
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.text(98, 5, "slow neutrons = long wavelength\n= flatter line", fontsize=10.5, color=INK, va="center")
    fig.tight_layout()
    _save(fig, "odin_tof.png")
    plt.close(fig)


def odin_choppers():
    """Left: one pulse in two (band choppers), a band of 1-9 Å without overlap. Right: the long pulse blurs the
    wavelength; a short opening (WFM) sharpens it."""
    L = ODIN_DET
    fig = plt.figure(figsize=(13, 5.0))
    ax = fig.add_axes([0.06, 0.16, 0.5, 0.72])
    per = PERIOD * 1e3
    for k in range(3):
        kept = k != 1
        ax.add_patch(Rectangle((k * per, -1.5), TAU * 1e3, 1.5, color=RED if kept else "#D5D9D1"))
        ax.text(k * per + 1.4, -4.2, f"pulse {k + 1}" + ("" if kept else "\n(stopped)"), ha="center", va="top",
                fontsize=9.5, color=INK if kept else GREY)
    for k in (0, 2):                                           # the band 1-9 Å of the pulses kept
        t0 = k * per
        for lam, c in ((1.0, "#7A3FB0"), (9.0, RED)):
            t = t0 + lam * L / H_OVER_M * 1e3
            ax.plot([t0, t], [0, L], color=c, lw=2)
        ax.fill_between([t0 + 1.0 * L / H_OVER_M * 1e3, t0 + 9.0 * L / H_OVER_M * 1e3], L - 1.2, L + 1.2,
                        color=GREEN, alpha=0.35, lw=0)
    ax.plot([per, per + 1.0 * L / H_OVER_M * 1e3], [0, 8.4], color=GREY, lw=1.5, ls=":")
    ax.plot([0, 180], [8.4, 8.4], color=BLUE, lw=1, ls="--")
    ax.text(178, 9.5, "band chopper (7 turns/s)", ha="right", va="bottom", fontsize=9.5, color=BLUE)
    ax.axhline(L, color=INK, lw=1)
    ax.text(178, L + 2, "camera: 1 Å to 9 Å of pulse 1 arrive before those of pulse 3", ha="right", va="bottom",
            fontsize=9.5, color=GREEN)
    ax.set_xlim(-3, 180); ax.set_ylim(-11, 70)
    ax.set_xlabel("time (ms)"); ax.set_ylabel("distance from the source (m)")
    ax.set_title("Problem 1: one pulse in two, so the pulses never mix", color=INK, fontsize=12, fontweight="bold")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax2 = fig.add_axes([0.64, 0.22, 0.34, 0.66])               # the long pulse: two 4 Å neutrons, zoom on the arrival
    t4 = 4.0 * L / H_OVER_M * 1e3
    for t0, ls, lab in ((0.0, "-", "left at the start of the pulse"), (TAU * 1e3, "--", "left at its end (2.86 ms later)")):
        ax2.plot([t0, t0 + t4], [0, L], color=GREEN, lw=2.2, ls=ls, label=lab)
    ax2.axhline(L, color=INK, lw=1)
    ax2.text(t4 - 4.6, L + 0.5, "camera", ha="left", va="bottom", fontsize=9.5, color=INK)
    ax2.annotate("", (t4 + TAU * 1e3, L - 4), (t4, L - 4), arrowprops=dict(arrowstyle="<->", color=RED))
    ax2.text(t4 + 1.43, L - 5, "2.86 ms", ha="center", va="top", fontsize=10, color=RED)
    ax2.text(t4 + 4.2, L - 1.2, "read as\n4.19 Å", ha="left", va="top", fontsize=10, color=RED)
    ax2.text(t4 - 4.6, L - 1.2, "read as\n4.00 Å", ha="left", va="top", fontsize=10, color=GREEN)
    ax2.set_xlim(t4 - 5, t4 + 7.5); ax2.set_ylim(L - 14, L + 3)
    ax2.set_xlabel("time (ms), zoom on the arrival at the camera"); ax2.set_ylabel("distance (m)")
    ax2.legend(loc="lower right", fontsize=9, frameon=False, title="two neutrons of 4 Å", title_fontsize=9.5)
    ax2.set_title("Problem 2: the long pulse blurs λ", color=INK, fontsize=12, fontweight="bold")
    for s_ in ("top", "right"):
        ax2.spines[s_].set_visible(False)
    fig.text(0.64, 0.015, "WFM choppers: six short openings instead of one long pulse,\nso λ is known to 0.2 to 0.8 %",
             fontsize=9.5, color=GREEN, va="bottom")
    _save(fig, "odin_choppers.png")
    plt.close(fig)


def odin_pinhole():
    fig, ax = plt.subplots(figsize=(12, 3.9))
    D, zs, zd = 1.8, 6.5, 10.5                                # drawing units (not to scale: the blur is exaggerated)
    ax.add_patch(Rectangle((-0.12, D / 2), 0.24, 0.8, color=INK)); ax.add_patch(Rectangle((-0.12, -D / 2 - 0.8), 0.24, 0.8, color=INK))
    ax.annotate("", (-0.5, D / 2), (-0.5, -D / 2), arrowprops=dict(arrowstyle="<->", color=RED))
    ax.text(-0.7, 0, "D", color=RED, fontsize=13, ha="right", va="center", fontweight="bold")
    ax.text(0, 2.05, "pinhole", ha="center", fontsize=10.5, color=INK)
    y = 0.0                                                    # a point of the sample
    for y0 in (D / 2, -D / 2):                                 # rays from the two edges of the pinhole through the point
        slope = (y - y0) / zs
        ax.plot([0, zd], [y0, y0 + slope * zd], color=ORANGE, lw=1.4)
    ax.add_patch(Rectangle((zs - 0.08, -1.4), 0.16, 2.8, color=GREY, alpha=0.55))
    ax.plot(zs, y, "o", color=INK, ms=6, zorder=4)
    ax.text(zs, 2.05, "sample", ha="center", fontsize=10.5, color=INK)
    ax.text(zs - 0.3, y + 0.75, "one point\nof the sample", ha="right", va="bottom", fontsize=10, color=INK)
    ax.text(5.25, -3.0, "(not to scale: the blur is exaggerated)", ha="center", va="top", fontsize=9.5, color=GREY)
    ax.plot([zd, zd], [-1.7, 1.7], color=GREEN, lw=5)
    ax.text(zd, 2.05, "camera", ha="center", fontsize=10.5, color=GREEN)
    ya = D / 2 + (y - D / 2) / zs * zd
    yb = -D / 2 + (y + D / 2) / zs * zd
    ax.annotate("", (zd + 0.35, max(ya, yb)), (zd + 0.35, min(ya, yb)), arrowprops=dict(arrowstyle="<->", color=RED))
    ax.text(zd + 0.5, (ya + yb) / 2, "blur\n= l × D / L", color=RED, fontsize=11, ha="left", va="center")
    ax.annotate("", (zs, -2.25), (0, -2.25), arrowprops=dict(arrowstyle="<->", color=INK))
    ax.text(zs / 2, -2.35, "L = 10.5 m (pinhole to sample)", ha="center", va="top", fontsize=10.5, color=INK)
    ax.annotate("", (zd, -2.25), (zs, -2.25), arrowprops=dict(arrowstyle="<->", color=INK))
    ax.text((zs + zd) / 2, -2.35, "l", ha="center", va="top", fontsize=11, color=INK)
    ax.set_xlim(-1.6, 13.2); ax.set_ylim(-3.6, 2.6); ax.axis("off")
    fig.tight_layout()
    _save(fig, "odin_pinhole.png")
    plt.close(fig)


def odin_pinhole_shape():
    """The opening of the pinhole seen along the beam. Real ODIN: two sets of four blades at the same place (devices
    pinhole_1 and pinhole_2 of the ODIN NeXus file, 'bladed', both 10.5 m before the sample), the second one turned
    by 45° (ESS-00100656, preliminary system design of ODIN, 2017); each leaves a square of side D, their overlap is a
    regular octagon of width D. The twin (official McStas model): one Slit, a square of side D."""
    from matplotlib.patches import Polygon
    from matplotlib.transforms import Affine2D
    fig, axs = plt.subplots(1, 4, figsize=(13, 4.1))
    h, R = 0.5, 1.25                                  # half-width of the opening (D = 1), outer half-size of the blades
    blades = [((-R, -R), R - h, 2 * R), ((h, -R), R - h, 2 * R), ((-h, h), 2 * h, R - h), ((-h, -R), 2 * h, R - h)]
    octagon = np.array([(h, h * (np.sqrt(2) - 1)), (h * (np.sqrt(2) - 1), h), (-h * (np.sqrt(2) - 1), h),
                        (-h, h * (np.sqrt(2) - 1)), (-h, -h * (np.sqrt(2) - 1)), (-h * (np.sqrt(2) - 1), -h),
                        (h * (np.sqrt(2) - 1), -h), (h, -h * (np.sqrt(2) - 1))])
    square = np.array([(h, h), (-h, h), (-h, -h), (h, -h)])

    def blade_set(ax, angle, color, alpha):
        from matplotlib.patches import Circle
        clip = Circle((0, 0), 1.15, transform=ax.transData)          # the drawing shows the blades within a disc
        for xy, w_, h_ in blades:
            p = ax.add_patch(Rectangle(xy, w_, h_, fc=color, alpha=alpha, ec=color, lw=0.6,
                                       transform=Affine2D().rotate_deg(angle) + ax.transData))
            p.set_clip_path(clip)

    def width_arrow(ax, y=-0.75):
        ax.annotate("", (h, y), (-h, y), arrowprops=dict(arrowstyle="<->", color=RED, lw=1.4))
        ax.plot([-h, -h], [y - 0.06, -h], color=RED, lw=0.8, ls=":"); ax.plot([h, h], [y - 0.06, -h], color=RED, lw=0.8, ls=":")
        ax.text(0, y - 0.1, "D", color=RED, fontsize=13, ha="center", va="top", fontweight="bold")

    a = axs[0]
    blade_set(a, 0, GREY, 1.0)
    width_arrow(a)
    a.set_title("set 1: four blades\n(a square opening of side D)", fontsize=10.5)
    a = axs[1]
    blade_set(a, 45, "#8FA8D6", 1.0)
    a.set_title("set 2, turned by 45°\n(the same square, on its corner)", fontsize=10.5)
    a = axs[2]
    blade_set(a, 45, "#8FA8D6", 1.0); blade_set(a, 0, GREY, 1.0)
    a.add_patch(Polygon(octagon, closed=True, fc="#F3E2C6", ec=ORANGE, lw=1.6))
    width_arrow(a)
    a.set_title("real ODIN: both sets together\n→ a regular octagon of width D", fontsize=10.5)
    a.text(0, -1.62, "area 0.83 D²  ·  blur (rms) 0.26 × l·D/L\nalmost a circle of diameter D", ha="center", va="top",
           fontsize=10, color=INK)
    a = axs[3]
    blade_set(a, 0, GREY, 1.0)
    a.add_patch(Polygon(square, closed=True, fc="#F3E2C6", ec=ORANGE, lw=1.6))
    width_arrow(a)
    a.plot([-h, h], [-h, h], color=INK, lw=0.9, ls="--")
    a.text(0.08, 0.02, "1.41 D", rotation=45, ha="center", va="bottom", fontsize=9.5, color=INK)
    a.set_title("the twin: one square of side D\n(Slit of the official McStas model)", fontsize=10.5)
    a.text(0, -1.62, "area 1.00 D²  ·  blur (rms) 0.29 × l·D/L\n1.41 D wide along its diagonals", ha="center",
           va="top", fontsize=10, color=INK)
    for a in axs:
        a.set_xlim(-1.3, 1.3); a.set_ylim(-2.2, 1.3); a.set_aspect("equal"); a.axis("off")
    fig.text(0.5, 0.015, "seen along the beam, D = 10 to 40 mm (the blades are the colored parts; neutrons pass through the "
             "light opening)", ha="center", va="bottom", fontsize=9.5, color=GREY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    _save(fig, "odin_pinhole_shape.png")
    plt.close(fig)


def odin_beamline_line():
    """ODIN on one line (meteorite, module 1): source, choppers (natural mode: band-pass and T0 turning), guide, pinhole,
    the sample and the camera 5 cm behind it (the twin's default, as in the examples of the official model)."""
    fig, ax = plt.subplots(figsize=(13, 3.3))
    ax.plot([0, ODIN_GUIDE_END], [0, 0], color="#E8C9A0", lw=12, solid_capstyle="butt", zorder=1)
    ax.plot([ODIN_PINHOLE, ODIN_SAMPLE + 0.4], [0, 0], color="#F3E2C6", lw=12, solid_capstyle="butt", zorder=1)
    ax.add_patch(Rectangle((-1.2, -0.55), 1.2, 1.1, color=RED, zorder=3))
    ax.text(-0.6, 0.75, "source\n(moderator)\n0 m", ha="center", va="bottom", fontsize=10.5, color=INK)
    for _, z, _, fam in ODIN_CHOPPER_LIST:
        ax.add_patch(Rectangle((z - 0.12, -0.55), 0.24, 1.1, color=BLUE, zorder=3))
    ax.annotate("", (34, 0.75), (6.5, 0.75), arrowprops=dict(arrowstyle="-", color=BLUE, lw=1))
    ax.text(20.2, 0.85, "choppers, 7 to 33 m: they select wavelengths\n(today: band-pass and T0, the natural mode)", ha="center",
            va="bottom", fontsize=10.5, color=BLUE)
    ax.text(25, -0.62, "neutron guide (0 to 49 m): mirrors that carry the beam", ha="center", va="top", fontsize=10.5,
            color=ORANGE)
    ax.add_patch(Rectangle((ODIN_PINHOLE - 0.15, -0.95), 0.3, 0.75, color=INK, zorder=3))
    ax.add_patch(Rectangle((ODIN_PINHOLE - 0.15, 0.2), 0.3, 0.75, color=INK, zorder=3))
    ax.text(ODIN_PINHOLE, 1.05, "pinhole D\n50 m", ha="center", va="bottom", fontsize=10.5, color=INK)
    ax.add_patch(Rectangle((ODIN_SAMPLE - 0.45, -0.35), 0.35, 0.7, color=GREY, ec=INK, zorder=3))
    ax.add_patch(Rectangle((ODIN_SAMPLE + 0.05, -0.7), 0.25, 1.4, color=GREEN, zorder=3))
    ax.text(ODIN_SAMPLE + 0.9, 0.0, "sample (60.5 m)\nand the camera,\n5 cm behind it", ha="left", va="center",
            fontsize=10.5, color=GREEN)
    ax.annotate("", (ODIN_SAMPLE - 0.3, -1.25), (ODIN_PINHOLE, -1.25), arrowprops=dict(arrowstyle="<->", color=INK))
    ax.text((ODIN_PINHOLE + ODIN_SAMPLE) / 2, -1.35, "L = 10.5 m", ha="center", va="top", fontsize=10.5, color=INK)
    ax.set_xlim(-3, 70); ax.set_ylim(-1.9, 1.9)
    ax.set_xlabel("distance from the source (m)")
    _clean(ax)
    fig.tight_layout()
    _save(fig, "odin_beamline_line.png")
    plt.close(fig)


# Attenuation coefficients for the contrast figure. Neutrons: NCrystal at 1.8 Å (water: LiquidWaterH2O_T293.6K, metals:
# their ncmat crystals), absorption + scattering. X-rays: 100 keV, NIST XCOM mass attenuation coefficients (with
# coherent scattering) times the density.
CONTRAST = (("water (H₂O)", 0.171, 3.62), ("aluminum", 0.460, 0.101), ("silicon", 0.428, 0.111),
            ("iron", 2.93, 1.20), ("copper", 4.11, 0.93), ("lead", 63.0, 0.354))


def contrast_xray_neutron():
    """The attenuation coefficient of a few materials for X-rays (100 keV) and neutrons (1.8 Å): bars on a log scale,\n    and what 1 cm of each lets through."""
    fig, ax = plt.subplots(figsize=(12, 4.2))
    y = np.arange(len(CONTRAST))[::-1]
    for k, (name, mx, mn) in enumerate(CONTRAST):
        ax.barh(y[k] + 0.19, mx, height=0.36, color=GREY, left=0.0)
        ax.barh(y[k] - 0.19, mn, height=0.36, color=GREEN)
        ax.text(mx * 1.12, y[k] + 0.19, f"{mx:g} cm⁻¹: 1 cm lets {100 * np.exp(-mx):.0f} % through"
                if np.exp(-mx) > 0.005 else f"{mx:g} cm⁻¹: 1 cm stops everything", va="center", fontsize=9.5,
                color="#566057")
        ax.text(mn * 1.12, y[k] - 0.19, f"{mn:g} cm⁻¹: 1 cm lets {100 * np.exp(-mn):.0f} % through", va="center",
                fontsize=9.5, color=GREEN)
    ax.set_xscale("log"); ax.set_xlim(0.05, 400)
    ax.set_xticks([0.1, 1, 10, 100]); ax.set_xticklabels(["0.1", "1", "10", "100"])
    ax.set_yticks(y); ax.set_yticklabels([c[0] for c in CONTRAST], fontsize=11)
    ax.set_xlabel("attenuation coefficient Σ (cm⁻¹, log scale)")
    from matplotlib.patches import Patch
    ax.legend([Patch(color=GREY), Patch(color=GREEN)],
              ["X-rays, 100 keV: grows with the number of electrons (heavy elements)",
               "neutrons, 1.8 Å: hydrogen first; the metals let most of them through"],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=10, frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    _save(fig, "contrast_xray_neutron.png")
    plt.close(fig)


def odin_detector(gap="5 cm", name="odin_detector.png"):
    """Side view of the detection: the neutron is absorbed in the scintillator (lithium-6), which glows; a mirror at\n    45° sends the light up to the camera, out of the beam; the neutrons go on through the mirror."""
    fig, ax = plt.subplots(figsize=(13, 4.6))
    ax.plot([-0.4, 1.0], [0, 0], color=GREEN, lw=6, solid_capstyle="butt")
    ax.text(0.25, 0.22, "neutrons", ha="center", va="bottom", fontsize=10.5, color=GREEN)
    ax.add_patch(Rectangle((1.0, -0.45), 0.35, 0.9, color=GREY, ec=INK))
    ax.text(1.175, -0.6, "sample", ha="center", va="top", fontsize=10.5, color=INK)
    ax.plot([1.35, 2.5], [0, 0], color=GREEN, lw=4, solid_capstyle="butt", alpha=0.8)
    ax.add_patch(Rectangle((2.5, -0.8), 0.1, 1.6, color="#7BC8A4", ec=GREEN))     # the scintillator screen
    ax.text(2.55, 0.95, "scintillator\n(lithium-6)", ha="center", va="bottom", fontsize=10.5, color=GREEN)
    ax.annotate("", (2.5, -1.05), (1.35, -1.05), arrowprops=dict(arrowstyle="<->", color=INK))
    ax.text(1.92, -1.13, gap, ha="center", va="top", fontsize=10, color=INK)
    ax.plot(2.55, 0.12, "*", color="#F2B544", ms=17, mec=ORANGE, zorder=5)       # one flash
    for dy in (-0.25, 0.0, 0.25):                                                # its light toward the mirror
        ax.annotate("", (4.0 - 0.05, dy * 0.6), (2.62, 0.12 + dy * 0.2),
                    arrowprops=dict(arrowstyle="-|>", color="#E0A030", lw=1.3))
    ax.plot([3.6, 4.4], [-0.6, 0.6], color=INK, lw=3)                             # mirror at 45°
    ax.text(4.55, -0.55, "mirror at 45°\n(neutrons go\nthrough it)", ha="left", va="top", fontsize=10, color=INK)
    ax.annotate("", (4.0, 1.75), (4.0, 0.05), arrowprops=dict(arrowstyle="-|>", color="#E0A030", lw=2))
    ax.add_patch(Rectangle((3.75, 1.75), 0.5, 0.18, color=BLUE))                  # lens
    ax.add_patch(Rectangle((3.6, 1.95), 0.8, 0.45, color=INK))                    # camera body
    ax.text(3.68, 1.84, "lens", ha="right", va="center", fontsize=10.5, color=BLUE)
    ax.text(4.5, 2.15, "camera, out of the beam: films the screen", ha="left", va="center", fontsize=10.5, color=INK)
    ax.plot([2.6, 6.2], [0, 0], color=GREEN, lw=3, alpha=0.5, ls="--", zorder=0)   # the neutrons not absorbed
    ax.add_patch(Rectangle((6.2, -0.5), 0.3, 1.0, color="#566057"))
    ax.text(6.35, -0.62, "beam stop", ha="center", va="top", fontsize=10, color=INK)
    ax.text(2.75, 0.32, "1", fontsize=12, fontweight="bold", color=ORANGE)
    ax.text(3.2, -0.42, "2", fontsize=12, fontweight="bold", color=ORANGE)
    ax.text(4.12, 1.0, "3", fontsize=12, fontweight="bold", color=ORANGE)
    steps = ("1  The neutron is absorbed by a lithium-6 nucleus of the screen:\n"
             "    n + ⁶Li → ³H + ⁴He. The two fast particles make the screen glow:\n"
             "    a flash of light, at the place where the neutron arrived.\n"
             "2  The light of the flash leaves the screen…\n"
             "3  …and the mirror sends it up to the camera. The camera stays out of\n"
             "    the beam, where the neutrons cannot damage it.\n"
             "4  The lens forms a picture of the screen on the chip of the camera:\n"
             "    it sets how much of the screen is filmed: the field of view.")
    ax.text(4.32, 1.8, "4", fontsize=12, fontweight="bold", color=ORANGE, ha="left", va="center")
    ax.text(7.0, 1.95, steps, ha="left", va="top", fontsize=10.5, color=INK, linespacing=1.45)
    ax.set_xlim(-0.5, 12.4); ax.set_ylim(-1.5, 2.6); ax.axis("off")
    fig.tight_layout()
    _save(fig, name)
    plt.close(fig)


def odin_scintillator():
    """Left: a thick and a thin screen; the light of a flash spreads on its way out of the screen. Right: the share of
    the neutrons detected in the twin, ε(λ) = 1 − exp(−λ / 8 Å)."""
    fig = plt.figure(figsize=(13, 4.4))
    rng = np.random.default_rng(3)
    for k, (x0, thick, title, note) in enumerate((
            (0.04, 0.6, "Thick screen", "more neutrons stopped (bright)\nlight spreads: blur 0.1 mm"),
            (0.27, 0.15, "Thin screen", "fewer neutrons stopped\nlittle spread: blur 0.02 mm"))):
        ax = fig.add_axes([x0, 0.12, 0.2, 0.74])
        ax.add_patch(Rectangle((0, -1.6), thick, 3.2, color="#BFE5D1", ec=GREEN))
        for y in np.linspace(-1.1, 1.1, 5):
            depth = rng.uniform(0.15, 0.85) * thick
            ax.annotate("", (depth, y), (-0.9, y), arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=1.2))
            ax.plot(depth, y, "*", color="#F2B544", mec=ORANGE, ms=11, zorder=5)
            spread = (thick - depth) * 0.45 + 0.03            # half-width of the light spot at the exit face
            ax.fill([depth, thick, thick], [y, y - spread, y + spread], color="#F2B544", alpha=0.45, lw=0)
            ax.plot([thick, thick], [y - spread, y + spread], color=ORANGE, lw=3)
        ax.text(thick + 0.08, 1.75, "light spot\nseen by the camera", ha="left", va="bottom", fontsize=9, color=ORANGE)
        ax.set_title(title, fontsize=12, fontweight="bold", color=INK)
        ax.text(0.0, -1.85, note, ha="left", va="top", fontsize=9.5, color=INK)
        ax.set_xlim(-1.0, 1.6); ax.set_ylim(-2.7, 2.5); ax.axis("off")
    ax = fig.add_axes([0.6, 0.17, 0.37, 0.7])
    lam = np.linspace(0.5, 12, 200)
    ax.plot(lam, 100 * (1 - np.exp(-lam / 8)), color=GREEN, lw=2.2)
    for l in (2, 4, 8):
        e = 100 * (1 - np.exp(-l / 8))
        ax.plot(l, e, "o", color=ORANGE, ms=7, zorder=4)
        ax.text(l + 0.25, e - 2, f"{l} Å: {e:.0f} %", ha="left", va="top", fontsize=10, color=ORANGE)
    ax.set_xlabel("wavelength λ (Å)"); ax.set_ylabel("neutrons detected (%)")
    ax.set_ylim(0, 85); ax.set_xlim(0, 12)
    ax.set_title("Slow neutrons are caught more easily", fontsize=12, fontweight="bold", color=INK)
    ax.text(11.8, 6, "ε(λ) = 1 − exp(−λ / 8 Å)\n(the twin)", ha="right", va="bottom", fontsize=10, color=INK)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    _save(fig, "odin_scintillator.png")
    plt.close(fig)


def odin_lens():
    """What the lens does: it forms the picture of the scintillator screen on the chip of the camera. The zoom lens
    films 14 mm x 14 mm of the screen, the full-field lens the whole 10 cm x 10 cm; the chip and its number of pixels
    stay the same, so a pixel sees 14 mm / N or 100 mm / N of the screen. The beam and the sample do not change."""
    from matplotlib.patches import Ellipse
    fig, ax = plt.subplots(figsize=(13, 5.9))
    rows = ((3.75, 14.1, "Zoom lens: it films 14 mm × 14 mm of the screen",
             ["the chip of the camera", "each pixel sees 14 mm / N of the screen:",
              "fine pixels, but a small field"]),
            (-0.3, 100.0, "Full-field lens: it films the whole 10 cm × 10 cm",
             ["the same chip, the same N pixels", "each pixel sees 100 mm / N of the screen:",
              "7 times larger pixels, but the whole field"]))
    for yc, field, title, notes in rows:
        side = 3.0                                                  # the screen, 100 mm
        ax.add_patch(Rectangle((0.4, yc - side / 2), side, side, color="#BFE5D1", ec=GREEN, lw=1.5))
        ax.text(0.4, yc + side / 2 + 0.12, title, ha="left", va="bottom", fontsize=12, fontweight="bold",
                color=INK)
        ax.text(1.9, yc - side / 2 - 0.1, "screen: 10 cm × 10 cm, all lit by the beam", ha="center", va="top",
                fontsize=9.5, color=GREEN)
        h = side * field / 100 / 2                                  # half-side of the filmed square
        xc = 1.9
        ax.add_patch(Rectangle((xc - h, yc - h), 2 * h, 2 * h, fill=False, ec=ORANGE, lw=2.5, zorder=4))
        if field < 50:
            ax.annotate("filmed: 14 mm", (xc + h, yc + h), (xc + 0.55, yc + 0.95), fontsize=10, color=ORANGE,
                        arrowprops=dict(arrowstyle="-", color=ORANGE, lw=1))
        # the light from the filmed square, through the lens, onto the chip (the picture is upside down)
        xl, xs, cs = 6.2, 8.6, 0.6
        for y_from, y_lens, y_chip in ((yc + h, yc + 0.75, yc - cs), (yc - h, yc - 0.75, yc + cs)):
            ax.plot([xc + h, xl], [y_from, y_lens], color="#E0A030", lw=1.3)
            ax.plot([xl, xs], [y_lens, y_chip], color="#E0A030", lw=1.3)
        ax.add_patch(Ellipse((xl, yc), 0.35, 1.9, color="#9DB7E3", ec=BLUE, lw=1.5, zorder=3))
        ax.text(xl, yc - 1.1, "lens", ha="center", va="top", fontsize=10.5, color=BLUE)
        ax.add_patch(Rectangle((xs, yc - cs), 2 * cs, 2 * cs, color="#2B3445", ec=INK, zorder=3))
        for k in range(1, 8):                                       # 8 x 8 pixels drawn
            ax.plot([xs + k * 2 * cs / 8] * 2, [yc - cs, yc + cs], color="#8A938A", lw=0.6, zorder=4)
            ax.plot([xs, xs + 2 * cs], [yc - cs + k * 2 * cs / 8] * 2, color="#8A938A", lw=0.6, zorder=4)
        for k, line in enumerate(notes):
            ax.text(xs + 2 * cs + 0.3, yc + 0.45 - k * 0.42, line, ha="left", va="center", fontsize=10.5,
                    color=INK, fontweight="bold" if k == 2 else "normal")
    ax.text(0.4, -2.55, "The lens changes neither the beam nor the sample: the whole screen is still lit. It only "
            "chooses how much of the screen the chip sees.\nN = the number of pixels across the chip (8 drawn here; "
            "the pictures of the twin have 128).", ha="left", va="top", fontsize=10.5, color=INK, linespacing=1.4)
    ax.set_xlim(0.2, 13.4); ax.set_ylim(-3.3, 5.75); ax.set_aspect("equal"); ax.axis("off")
    fig.tight_layout()
    _save(fig, "odin_lens.png")
    plt.close(fig)


def _rock(x0, y0, size, n):
    """Transmission of a made-up slice of rock, 7 cm x 5 cm, on an n x n grid covering [x0, x0+size] x [y0, y0+size]
    (mm): a matrix that lets 50 % through, large inclusions (1-4 mm) and many small grains (0.1-0.35 mm) of a dense
    mineral, and a thin crack (0.1 mm). Same object whatever the grid, so the two fields show the same rock."""
    step = size / n
    c = x0 + step * (np.arange(n) + 0.5)
    r = y0 + step * (np.arange(n) + 0.5)
    X, Y = np.meshgrid(c, r)
    u, v = X / 34.0, Y / 24.0
    th = np.arctan2(v, u)
    edge = 1 + 0.08 * np.cos(2 * th + 0.3) + 0.05 * np.cos(3 * th + 1.0) + 0.03 * np.cos(5 * th + 2.0)
    inside = np.hypot(u, v) < edge
    T = np.where(inside, 0.5, 1.0)
    rng = np.random.default_rng(11)
    big = [(rng.uniform(-28, 28), rng.uniform(-18, 18), rng.uniform(1.0, 4.0), rng.choice([0.45, 1.5]))
           for _ in range(16)]
    small = [(rng.uniform(-32, 32), rng.uniform(-22, 22), rng.uniform(0.1, 0.35), 0.35) for _ in range(2500)]
    for cx, cy, rad, f in big + small:
        i0, i1 = np.searchsorted(r, [cy - rad, cy + rad])
        j0, j1 = np.searchsorted(c, [cx - rad, cx + rad])
        if i1 <= i0 or j1 <= j0:
            continue
        sub = (X[i0:i1, j0:j1] - cx) ** 2 + (Y[i0:i1, j0:j1] - cy) ** 2 < rad ** 2
        sub &= inside[i0:i1, j0:j1]
        T[i0:i1, j0:j1] = np.where(sub, np.clip(T[i0:i1, j0:j1] * f, 0, 0.95), T[i0:i1, j0:j1])
    crack = [(2.0, 9.0), (6.0, 6.5), (9.5, 5.2), (13.0, 2.0), (17.0, 0.5)]         # a crack through the zoomed part
    for (ax_, ay), (bx, by) in zip(crack[:-1], crack[1:]):
        dx, dy = bx - ax_, by - ay
        t = np.clip(((X - ax_) * dx + (Y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(X - ax_ - t * dx, Y - ay - t * dy)
        T = np.where((d < 0.05) & inside, 0.85, T)
    return T


def odin_fields():
    """The same rock seen with the full-field lens (10 cm, pixels of 0.78 mm: the whole rock, the large inclusions)
    and with the zoom lens (14 mm, pixels of 0.11 mm: a small part only, but its grains and its crack). Both pictures
    128 x 128 pixels, blurred by 0.2 mm (pinhole and screen), with the counting noise of the neutrons per pixel (50
    times more per pixel in the full field: each pixel is 50 times larger)."""
    from scipy.ndimage import gaussian_filter
    rng = np.random.default_rng(5)
    zx, zy, zs = 3.0, -1.0, 14.1                       # lower-left corner and side of the zoomed field (mm)

    def picture(x0, y0, size, sub, counts):
        n = 128 * sub
        T = _rock(x0, y0, size, n)
        T = gaussian_filter(T, 0.2 / 2.355 / (size / n))
        T = T.reshape(128, sub, 128, sub).mean(axis=(1, 3))
        return rng.poisson(T * counts) / counts

    fig = plt.figure(figsize=(13, 5.0))
    axs = [fig.add_axes([0.02 + k * 0.33, 0.24, 0.3, 0.64]) for k in range(3)]
    a, b, c = axs
    truth = _rock(-50, -50, 100, 1000)
    a.imshow(truth, cmap="gray", vmin=0.1, vmax=1.1, origin="lower", extent=(-50, 50, -50, 50))
    a.add_patch(Rectangle((-50, -50), 100, 100, fill=False, ec=BLUE, lw=3))
    a.add_patch(Rectangle((zx, zy), zs, zs, fill=False, ec=ORANGE, lw=2.5))
    for k in range(-3, 3):                              # the tiles needed with the zoom lens
        for m in range(-2, 2):
            a.add_patch(Rectangle((k * zs + zx, m * zs + zy), zs, zs, fill=False, ec=ORANGE,
                                  lw=0.6, ls=":", alpha=0.8))
    a.set_title("The rock in the beam (position 1)", fontsize=12, fontweight="bold", color=INK)
    full = picture(-50, -50, 100, 16, 400 * (100 / zs) ** 2)
    b.imshow(full, cmap="gray", vmin=0.1, vmax=1.1, origin="lower", extent=(-50, 50, -50, 50),
             interpolation="nearest")
    b.add_patch(Rectangle((zx, zy), zs, zs, fill=False, ec=ORANGE, lw=1.5))
    b.set_title("Full-field lens: 10 cm, pixels of 0.78 mm", fontsize=12, fontweight="bold", color=BLUE)
    zoom = picture(zx, zy, zs, 10, 400)
    c.imshow(zoom, cmap="gray", vmin=0.1, vmax=1.1, origin="lower", extent=(0, zs, 0, zs), interpolation="nearest")
    c.set_title("Zoom lens: 14 mm, pixels of 0.11 mm", fontsize=12, fontweight="bold", color=ORANGE)
    for ax in axs:
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
    for ax, mm, col in ((a, 100, INK), (b, 100, INK), (c, zs, "white")):       # scale bars
        x1, y1 = ax.get_xlim()[1], ax.get_ylim()[0]
        L = 10.0 if mm > 50 else 2.0
        ax.plot([x1 - 0.05 * mm - L, x1 - 0.05 * mm], [y1 + 0.05 * mm] * 2, color=col, lw=3)
        ax.text(x1 - 0.05 * mm - L / 2, y1 + 0.08 * mm, f"{L:g} mm", color=col, ha="center", va="bottom",
                fontsize=9.5, fontweight="bold")
    caps = (["blue: the full field (10 cm); orange: the zoom field", "(14 mm). To cover the rock with the zoom,",
             "the stage moves it under the camera: 6 × 4 pictures."],
            ["the whole rock in one picture, with its large", "inclusions; the grains of 0.2–0.7 mm and the crack",
             "are smaller than a pixel: they melt into the gray."],
            ["only the orange square, but with its grains and its", "crack (0.1 mm wide). Same 128 × 128 pixels: each",
             "sees 50 times less area, so 50 times fewer neutrons."])
    for k, lines in enumerate(caps):
        for i, line in enumerate(lines):
            fig.text(0.02 + k * 0.33, 0.19 - i * 0.055, line, fontsize=10.5, color=INK, va="top")
    _save(fig, "odin_fields.png")
    plt.close(fig)


def odin_cameras():
    """The same neutrons through an iron disc seen by the two cameras: the Timepix3 camera notes each neutron (x, y, t),
    so the time gives λ and the neutrons can be sorted into pictures per wavelength (the iron lets more through above
    its Bragg edge at 4.05 Å); the integrating camera adds up the light: one picture, all wavelengths mixed."""
    fig = plt.figure(figsize=(13, 3.6))
    rng = np.random.default_rng(7)
    n = 64
    yy, xx = np.mgrid[:n, :n]
    disc = (xx - n / 2) ** 2 + (yy - n / 2) ** 2 < (n * 0.3) ** 2

    def picture(trans, counts):
        img = np.where(disc, trans, 1.0)
        return rng.poisson(img * counts) / counts

    # one grid for everything: four pictures of the same size on one line, the titles, the table and the captions
    # on common lines (fig coordinates; the figure is 13 x 3.6 in, so a square picture is w wide and h high)
    side = 1.75                                         # in
    w, h = side / 13, side / 3.6
    y0, top = 0.25, 0.25 + side / 3.6                   # bottom and top of the pictures
    y_head, y_cap = 0.95, 0.19                          # headings and captions
    x_tab, x_lam, gap, x_sep, x_int = 0.03, 0.315, 0.012, 0.775, 0.80

    fig.text(x_tab, y_head, "Timepix3 camera (event mode): one line per neutron", fontsize=12, fontweight="bold",
             color=INK, va="top")
    fig.text(x_int, y_head, "Integrating camera", fontsize=12, fontweight="bold", color=INK, va="top")
    fig.add_artist(plt.Line2D([x_sep, x_sep], [0.04, 0.95], color="#D5D9D1", lw=1.5))

    # the list of events, from the top to the bottom of the pictures
    rows = [("x (mm)", "y (mm)", "t (ms)", "→ λ (Å)")]
    for x, y, t in ((3.21, 9.80, 45.9), (7.04, 6.62, 68.9), (11.56, 2.37, 91.8), (5.48, 12.90, 52.1)):
        rows.append((f"{x:.2f}", f"{y:.2f}", f"{t:.1f}", f"{H_OVER_M * t * 1e-3 / ODIN_DET:.2f}"))
    step = (h - 0.04) / len(rows)
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            fig.text(x_tab + j * 0.055, top - 0.02 - i * step, c, fontsize=10.5, va="center",
                     color=ORANGE if j == 3 else INK, fontweight="bold" if i == 0 else "normal", family="DejaVu Sans Mono")
    fig.text(x_tab, top - 0.02 - len(rows) * step, "… millions of lines", fontsize=10, color=GREY, va="center")

    # the pictures: same size, same line, titles at the same height
    for k, (lam, tr) in enumerate(((3.0, 0.45), (4.5, 0.75), (6.0, 0.78))):
        ax = fig.add_axes([x_lam + k * (w + gap), y0, w, h])
        ax.imshow(picture(tr, 150), cmap="gray", vmin=0.2, vmax=1.2)
        ax.set_xticks([]); ax.set_yticks([])
        ax.set_title(f"{lam:g} Å", fontsize=11, color=ORANGE)
    ax = fig.add_axes([x_int, y0, w, h])
    ax.imshow(picture(0.62, 450), cmap="gray", vmin=0.2, vmax=1.2)
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title("all wavelengths added", fontsize=11, color=INK)

    # the captions under the pictures: each line drawn on its own, on baselines common to the three columns
    captions = {x_tab: ["λ = 3956 × t / 60.55 m: the time gives", "the wavelength (part 4), so the neutrons",
                        "can be sorted into pictures per wavelength"],
                x_lam: ["an iron disc: it lets more neutrons through above 4.05 Å",
                        "(its Bragg edge): seen only in the pictures per wavelength"],
                x_int: ["no time, no λ: one picture,", "smoother (all the neutrons in it),", "but no Bragg edge"]}
    for x, lines in captions.items():
        for k, line in enumerate(lines):
            fig.text(x, y_cap - 0.02 - k * 0.06, line, fontsize=10.5, color=INK, va="baseline")
    _save(fig, "odin_cameras.png")
    plt.close(fig)


def loki_beamline():
    fig = plt.figure(figsize=(13, 4.0))
    ax = fig.add_axes([0.04, 0.2, 0.52, 0.72])                 # source -> sample
    L = LOKI_SAMPLE
    ax.plot([0, L - 8], [0, 0], color="#E8C9A0", lw=12, solid_capstyle="butt")
    ax.add_patch(Rectangle((-0.9, -0.55), 0.9, 1.1, color=RED))
    ax.text(-0.45, 1.0, "source", ha="center", va="bottom", fontsize=10.5, color=INK)
    for z in LOKI_CHOPPERS:
        for dz in (-0.14, 0.14):
            ax.add_patch(Rectangle((z + dz - 0.07, -0.55), 0.14, 1.1, color=BLUE))
    ax.text(LOKI_CHOPPERS[0], 1.0, "choppers\n(6.5 m)", ha="center", va="bottom", fontsize=10.5, color=BLUE)
    ax.text(LOKI_CHOPPERS[1], 1.0, "choppers\n(15.2 m)", ha="center", va="bottom", fontsize=10.5, color=BLUE)
    ax.text(10.8, -0.62, "guide", ha="center", va="top", fontsize=10.5, color=ORANGE)
    for z, name in ((L - 8, "8 m"), (L - 5, "5 m"), (L - 3, "3 m")):       # source aperture positions
        ax.add_patch(Rectangle((z - 0.07, 0.2), 0.14, 0.55, color=INK)); ax.add_patch(Rectangle((z - 0.07, -0.75), 0.14, 0.55, color=INK))
        ax.text(z, -0.88, name, ha="center", va="top", fontsize=9.5, color=INK)
    ax.text(L - 5.3, -1.38, "collimation: an aperture 3, 5 or 8 m before the sample", ha="center", va="top", fontsize=10,
            color=INK)
    ax.plot([L - 8, L], [0, 0], color=GREEN, lw=3)
    ax.add_patch(Rectangle((L - 0.07, 0.1), 0.14, 0.45, color=INK)); ax.add_patch(Rectangle((L - 0.07, -0.55), 0.14, 0.45, color=INK))
    ax.add_patch(Rectangle((L + 0.15, -0.35), 0.3, 0.7, color=GREY, ec=INK))
    ax.text(L + 0.2, 1.0, "sample\n(23.5 m)", ha="center", va="bottom", fontsize=10.5, color=INK)
    ax.set_xlim(-2, L + 1.6); ax.set_ylim(-2.0, 2.1)
    ax.set_xlabel("distance from the source (m)")
    _clean(ax)
    ax2 = fig.add_axes([0.62, 0.2, 0.36, 0.72])                # sample -> detectors
    ax2.add_patch(Rectangle((-0.12, -0.12), 0.24, 0.24, color=GREY, ec=INK))
    ax2.text(0, -0.2, "sample", ha="center", va="top", fontsize=10, color=INK)
    cols = (BLUE, ORANGE, GREEN)
    for (name, z, half), c in zip(LOKI_BANKS, cols):
        inner = {"front banks": 0.36, "middle banks": 0.2, "rear bank": 0.035}[name]
        for sgn in (1, -1):
            ax2.plot([z, z], [sgn * inner, sgn * half], color=c, lw=5, solid_capstyle="butt")
            ax2.plot([0, z], [0, sgn * (inner + half) / 2], color=c, lw=0.9, ls="--")
        ax2.text(z, half + 0.07, f"{name}\n{'1 to 2' if name.startswith('front') else '3' if name.startswith('mid') else '5 or 10'} m",
                 ha="center", va="bottom", fontsize=10, color=c)
    ax2.plot([0, 5.0], [0, 0], color=GREEN, lw=1.2)
    ax2.add_patch(Rectangle((4.9, -0.035), 0.08, 0.07, color="k"))
    ax2.text(5.12, 0, "beam\nstop", ha="left", va="center", fontsize=9.5, color=INK)
    ax2.set_xlim(-0.4, 5.9); ax2.set_ylim(-1.0, 1.3)
    ax2.set_xlabel("distance from the sample (m)")
    _clean(ax2)
    _save(fig, "loki_beamline.png")
    plt.close(fig)


def loki_q():
    fig = plt.figure(figsize=(13, 4.2))
    ax = fig.add_axes([0.02, 0.06, 0.5, 0.86])
    ax.plot([0, 3.0], [0, 0], color=GREEN, lw=4, solid_capstyle="butt")
    ax.add_patch(Rectangle((3.0, -0.45), 0.3, 0.9, color=GREY, ec=INK))
    ax.plot([3.15, 9.4], [0, 0], color=GREEN, lw=1.2, ls=":")
    ang = 0.2
    ax.plot([3.15, 9.4], [0, (9.4 - 3.15) * np.tan(ang)], color=ORANGE, lw=2)
    ax.plot([9.5, 9.5], [-1.6, 1.9], color=INK, lw=4)
    th = np.linspace(0, ang, 30)
    ax.plot(3.15 + 2.2 * np.cos(th), 2.2 * np.sin(th), color=INK, lw=1)
    ax.text(5.55, 0.2, "2θ", fontsize=12, color=INK)
    r = (9.4 - 3.15) * np.tan(ang)
    ax.annotate("", (9.85, r), (9.85, 0), arrowprops=dict(arrowstyle="<->", color=RED))
    ax.text(10.0, r / 2, "r", color=RED, fontsize=13, va="center", fontweight="bold")
    ax.annotate("", (9.4, -1.95), (3.15, -1.95), arrowprops=dict(arrowstyle="<->", color=INK))
    ax.text(6.3, -2.05, "distance sample to detector", ha="center", va="top", fontsize=10.5, color=INK)
    ax.text(1.5, 0.28, "neutrons, wavelength λ", ha="center", fontsize=10.5, color=GREEN)
    ax.text(3.15, -0.62, "sample", ha="center", va="top", fontsize=10.5, color=INK)
    ax.text(9.5, 2.05, "detector", ha="center", fontsize=10.5, color=INK)
    ax.text(6.9, 1.35, "scattered\nneutron", ha="right", fontsize=10.5, color=ORANGE)
    ax.set_xlim(-0.3, 10.6); ax.set_ylim(-2.7, 2.5); ax.axis("off")
    ax.set_title("The pixel gives the angle 2θ, the arrival time gives λ", color=INK, fontsize=12.5, fontweight="bold")
    ax2 = fig.add_axes([0.6, 0.2, 0.37, 0.66])
    q = np.logspace(-2.3, -0.2, 200)
    ax2.loglog(q, 2 * np.pi / q / 10, color=INK, lw=2)
    for d_nm, name, c in ((50, "50 nm", RED), (10, "10 nm", ORANGE), (2, "2 nm", GREEN)):
        qq = 2 * np.pi / (d_nm * 10)
        ax2.plot(qq, d_nm, "o", color=c, ms=8, zorder=4)
        left = qq > 0.2                                        # the last label on the left of its point
        ax2.text(qq / 1.18 if left else qq * 1.18, d_nm / 1.15 if left else d_nm * 1.12, f"{name}: Q = {qq:.3f} Å⁻¹",
                 color=c, fontsize=10, va="top" if left else "bottom", ha="right" if left else "left")
    ax2.set_xlabel("Q = 4π sin θ / λ  (Å⁻¹)"); ax2.set_ylabel("size d = 2π / Q  (nm)")
    ax2.set_title("Small Q = large objects", color=INK, fontsize=12.5, fontweight="bold")
    ax2.grid(alpha=0.3, which="both")
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    _save(fig, "loki_q.png")
    plt.close(fig)


def loki_tof():
    """Distance against time on LoKI: the band 3-11.5 Å of one pulse, to the rear bank at 5 m and at 10 m; the
    fastest neutrons of the next pulse."""
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
    per = PERIOD * 1e3
    for ax, det, band, title in ((axs[0], 5.0, (3.0, 11.5), "Rear bank at 5 m: the band fits"),
                                 (axs[1], 10.0, (3.0, 11.5), "Rear bank at 10 m: the same band would not fit")):
        L = LOKI_SAMPLE + det
        for k in range(2):
            ax.add_patch(Rectangle((k * per, -1.0), TAU * 1e3, 1.0, color=RED if k == 0 else "#D9A7A0"))
            ax.text(k * per + 1.4, -2.0, f"pulse {k + 1}", ha="center", va="top", fontsize=9.5, color=INK)
        times = []
        for lam, c in ((band[0], "#7A3FB0"), (band[1], RED)):
            t = lam * L / H_OVER_M * 1e3
            times.append(t)
            ax.plot([0, t], [0, L], color=c, lw=2)
            ax.text(t, L + 0.8, f"{lam:g} Å\n{t:.0f} ms", ha="center", va="bottom", fontsize=9.5, color=c)
        t2 = per + band[0] * L / H_OVER_M * 1e3
        ax.plot([per, t2], [0, L], color="#7A3FB0", lw=1.6, ls="--")
        ax.text(t2 + 1, L - 1.2, f"3 Å of pulse 2\n{t2:.0f} ms", ha="left", va="top", fontsize=9.5, color="#7A3FB0")
        ax.fill_between(times, L - 0.5, L + 0.5, color=GREEN, alpha=0.35, lw=0)
        ok = times[1] < t2
        ax.text(124, 3, f"pulse 1 arrives over {times[1] - times[0]:.0f} ms:\n"
                + ("all of it before pulse 2" if ok else f"its slowest neutrons arrive after\nthe fastest of pulse 2: they mix"),
                fontsize=10, color=GREEN if ok else RED, va="bottom", ha="right",
                bbox=dict(facecolor="white", edgecolor="none", alpha=0.9))
        ax.axhline(L, color=INK, lw=1)
        ax.set_xlim(-3, 125); ax.set_ylim(-5, 40)
        ax.set_xlabel("time (ms)")
        ax.set_title(title, color=INK, fontsize=12, fontweight="bold")
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
    axs[0].set_ylabel("distance from the source (m)")
    fig.tight_layout()
    _save(fig, "loki_tof.png")
    plt.close(fig)


# ----------------------------------------------------------------------------------------- LoKI: banks, beam, detection
def _loki_detector(reardet=5.0):
    """The 9 panels of the official model (loki/loki_mcstas.py: PANELS_OFFICIAL, positions SI-7615-463)."""
    import sys
    sys.path.insert(0, os.path.join(HERE, "loki"))
    import loki_mcstas as lm
    return lm, lm.Detector(reardet)


BANK_COLORS = {"front": BLUE, "middle": ORANGE, "rear": GREEN}
BANK_FILL = {"front": "#A9BCE3", "middle": "#EFC28F", "rear": "#9CCDB3"}    # (opaque: a closer bank hides what is behind)


def _corners(p):
    return np.array([p.center + sx * p.w / 2 * p.R[0] + sy * p.h / 2 * p.R[1]
                     for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def loki_bank_coverage():
    """[(name, bank, 2θ min, 2θ max [deg], Q min (longest λ: 11.5 Å, 10 Å at 10 m), Q max (3 Å))]: the visible pixels
    of each bank (not hidden by a closer bank or by the beam stop)."""
    lm, D = _loki_detector(5.0)
    _, D10 = _loki_detector(10.0)
    rows = []
    for det, label in ((D, "rear bank at 5 m"), (D10, "rear bank at 10 m")):
        for b in (("rear",) if det is D10 else lm.BANKS):
            t = np.concatenate([p.geometry()["tth"][p.geometry()["visible"]] for p in det.panels if p.bank == b])
            name = {"front": "front banks", "middle": "middle banks", "rear": label}[b]
            lmax = 10.0 if det is D10 else 11.5          # (the rear bank at 10 m goes with the 8 m collimation: 3-10 Å)
            rows.append((name, b, np.degrees(t.min()), np.degrees(t.max()),
                         4 * np.pi * np.sin(t.min() / 2) / lmax, 4 * np.pi * np.sin(t.max() / 2) / 3.0))
    return rows


def loki_banks():
    """The nine detector banks of LoKI (official McStas model): (a) seen from the sample, looking downstream, in angles;
    (b) the same, zoomed on the middle and rear banks; (c) side view to scale; (d) the angles and Q each bank covers."""
    lm, D = _loki_detector(5.0)
    _, D10 = _loki_detector(10.0)
    fig = plt.figure(figsize=(13, 9.2))

    def ang(P):                  # horizontal and vertical angle seen from the sample [degrees]
        return np.degrees(np.arctan2(P[:, 0], P[:, 2])), np.degrees(np.arctan2(P[:, 1], P[:, 2]))

    order = sorted(D.panels, key=lambda p: -np.linalg.norm(p.center))      # far first: the close ones drawn over them
    short = {"front_top": "front top", "front_bottom": "front bottom", "front_left": "front\nleft",
             "front_right": "front\nright", "mid_top": "middle top", "mid_bottom": "middle bottom",
             "mid_left": "mid.\nleft", "mid_right": "mid.\nright", "rear": "rear"}
    for k, (ax, lim, title) in enumerate(((fig.add_axes([0.06, 0.50, 0.38, 0.44]), 52, "(a) Seen from the sample: the nine banks"),
                                          (fig.add_axes([0.56, 0.50, 0.38, 0.44]), 14, "(b) Zoom on the center"))):
        for p in order:
            x, y = ang(_corners(p))
            c = BANK_COLORS[p.bank]
            # looking downstream from the sample, the left of the beam (+x in McStas) is on the left of the picture
            ax.fill(-x, y, color=BANK_FILL[p.bank], ec=INK, lw=0.8)
            cx, cy = ang(p.center[None, :])
            if (k == 0 and p.bank == "front") or (k == 1 and p.bank == "middle"):
                ax.text(-cx[0], cy[0], short[p.name], ha="center", va="center", fontsize=9.5, color=INK,
                        fontweight="bold")
        if k == 1:
            ax.text(0, 2.8, "rear bank\n(behind)", ha="center", va="center", fontsize=9, color=INK, fontweight="bold")
        b = np.degrees(np.arctan(lm.BEAMSTOP / 2 / 5.0))
        ax.add_patch(Rectangle((-b, -b), 2 * b, 2 * b, color="k"))
        if k == 1:
            ax.annotate("beam stop (7 cm)", (b, -b), (2.5, -12.2), fontsize=9, color=INK,
                        arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect("equal")
        ax.set_xlabel("angle left (−) or right (+) of the beam axis (degrees)")
        ax.set_ylabel("angle below (−) or above (+) the beam (degrees)")
        ax.axhline(0, color=GREY, lw=0.5, ls=":"); ax.axvline(0, color=GREY, lw=0.5, ls=":")
        ax.set_title(title, color=INK, fontsize=12, fontweight="bold")
        if k == 0:
            ax.add_patch(Rectangle((-14, -14), 28, 28, fill=False, ec=RED, lw=1.2, ls="--"))
            ax.text(14.5, 14.5, "zoom (b)", color=RED, fontsize=9.5, ha="left", va="bottom",
                    bbox=dict(facecolor="white", edgecolor="none", pad=1))
    # (c) side view, to scale
    ax = fig.add_axes([0.06, 0.07, 0.50, 0.33])
    for p in order:
        P = _corners(p)
        c = BANK_COLORS[p.bank]
        if p.name.endswith(("top", "bottom")) or p.bank == "rear":
            ax.plot(P[[0, 2], 2], P[[0, 2], 1], color=c, lw=5, solid_capstyle="butt")
        else:                                       # left and right panels: beside the beam, seen face-on from the side
            ax.fill(P[:, 2], P[:, 1], color=c, alpha=0.15, ec=c, lw=0.8, ls="--")
    r10 = _corners(D10.panels[-1])
    ax.plot(r10[[0, 2], 2], r10[[0, 2], 1], color=GREEN, lw=5, alpha=0.35, solid_capstyle="butt")
    ax.text(10.0, 0.88, "rear bank\nat 10 m", ha="center", va="bottom", fontsize=9.5, color=GREEN)
    ax.text(5.0, 0.88, "rear bank\nat 5 m", ha="center", va="bottom", fontsize=9.5, color=GREEN)
    ax.plot([-0.6, 10.4], [0, 0], color=GREEN, lw=1, ls=":")
    ax.add_patch(Rectangle((4.93, -0.035), 0.05, 0.07, color="k"))
    ax.add_patch(Rectangle((-0.06, -0.06), 0.12, 0.12, color=GREY, ec=INK))
    ax.text(0, -0.15, "sample", ha="center", va="top", fontsize=9.5, color=INK)
    ax.text(1.2, 1.12, "front banks", ha="center", va="bottom", fontsize=9.5, color=BLUE)
    ax.text(3.0, 0.78, "middle\nbanks", ha="center", va="bottom", fontsize=9.5, color=ORANGE)
    ax.text(2.4, -1.12, "dashed: the left and right panels,\nbeside the beam (seen from the side)", ha="center",
            va="top", fontsize=9, color=INK)
    ax.set_xlim(-0.6, 10.6); ax.set_ylim(-1.6, 1.45); ax.set_aspect("equal")
    ax.set_xlabel("distance from the sample along the beam (m)"); ax.set_ylabel("height (m)")
    ax.set_title("(c) Side view, to scale", color=INK, fontsize=12, fontweight="bold")
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    # (d) angles and Q covered
    ax = fig.add_axes([0.70, 0.08, 0.28, 0.31])
    rows = loki_bank_coverage()
    rows = [rows[3], rows[2], rows[1], rows[0]]          # 10 m, 5 m, middle, front: from the smallest angles up
    for k, (name, b, a0, a1, q0, q1) in enumerate(rows):
        ax.barh(k, a1 - a0, left=a0, height=0.55, color=BANK_COLORS[b], alpha=0.45 if "10" in name else 0.8)
        ax.text(a1 * 1.12, k, f"Q {q0:.4f}\nto {q1:.2f} Å⁻¹", va="center", fontsize=9, color=INK)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows])
    ax.set_xscale("log"); ax.set_xlim(0.15, 600)
    ax.set_xlabel("angle 2θ the bank sees (degrees, log scale)")
    ax.set_title("(d) What each bank covers", color=INK, fontsize=12, fontweight="bold")
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    _save(fig, "loki_banks.png")
    plt.close(fig)
    return rows


def _loki_beam(cfg):
    """x, y [m], slopes, weight of the neutrons at the sample (recorded beam of the twin, beam_at_sample)."""
    import mcpl
    root = os.environ.get("TWIN_RUN_ROOT", "C:/Users/agrgl/McStas_runs/twin")
    f = mcpl.MCPLFile(f"{root}/loki/front/{cfg}/beam_at_sample.mcpl.gz")
    B = [(b.x, b.y, b.ux, b.uy, b.uz, b.weight) for b in f.particle_blocks]
    x, y, ux, uy, uz, w = [np.concatenate(c) for c in zip(*B)]
    return x / 100, y / 100, ux / uz, uy / uz, w        # (MCPL positions in cm)


LOKI_CFGS = (("3 m", "col3m_src30mm_sam10mm_lam3-11.5_skip0_N1e+09", BLUE),
             ("5 m", "col5m_src20mm_sam10mm_lam3-11.5_skip0_N1e+09", ORANGE),
             ("8 m", "col8m_src20mm_sam10mm_lam3-10_skip0_N1e+09", GREEN))


def loki_beam_size():
    """The beam at the sample (1 cm × 1 cm, set by the sample aperture) and the direct beam on the rear bank, which
    the beam stop (7 cm × 7 cm) must cover: recorded beams of the twin (official McStas model)."""
    fig = plt.figure(figsize=(13, 4.4))
    ax = fig.add_axes([0.05, 0.14, 0.25, 0.72])
    x, y, tx, ty, w = _loki_beam(LOKI_CFGS[0][1])
    H, xe, ye = np.histogram2d(x * 1e3, y * 1e3, bins=96, range=[[-12, 12], [-12, 12]], weights=w)
    ax.imshow(H.T / H.max(), origin="lower", extent=[-12, 12, -12, 12], cmap="Greens", vmin=0, vmax=1.3)
    ax.add_patch(Rectangle((-10, -10), 20, 20, fill=False, ec=INK, lw=1.5, ls="--"))
    ax.text(0, -10.6, "sample of the twin: 2 cm × 2 cm", ha="center", va="top", fontsize=9.5, color=INK)
    ax.text(0, 0, "beam\n1 cm × 1 cm", ha="center", va="center", fontsize=10, color=INK, fontweight="bold")
    ax.set_xlabel("horizontal (mm)"); ax.set_ylabel("vertical (mm)")
    ax.set_title("(a) The beam on the sample", color=INK, fontsize=12, fontweight="bold")
    out = {}
    for k, L in enumerate((5.0, 10.0)):
        ax = fig.add_axes([0.38 + 0.32 * k, 0.14, 0.28, 0.72])
        for name, cfg, c in LOKI_CFGS:
            x, y, tx, ty, w = _loki_beam(cfg)
            X = (x + tx * L) * 1e3
            h, e = np.histogram(X, bins=160, range=(-80, 80), weights=w)
            ax.plot(0.5 * (e[1:] + e[:-1]), h / h.max(), color=c, lw=2, label=f"collimation {name}")
            o = np.argsort(X); cw = np.cumsum(w[o]); cw /= cw[-1]
            out[(name, L)] = np.round(np.interp([0.005, 0.995], cw, X[o]), 1)
        ax.axvspan(-35, 35, color="k", alpha=0.12, lw=0)
        ax.text(0, 1.14, "beam stop (7 cm)", ha="center", fontsize=9.5, color=INK)
        ax.set_xlim(-80, 80); ax.set_ylim(0, 1.25)
        ax.set_xlabel(f"horizontal position on the rear bank at {L:g} m (mm)")
        if k == 0:
            ax.set_ylabel("direct beam (each curve scaled to 1)")
            ax.legend(frameon=False, fontsize=8.5, loc="center left", bbox_to_anchor=(-0.04, 0.6), handlelength=1.2)
        ax.set_title(f"({'b' if k == 0 else 'c'}) The direct beam at {L:g} m", color=INK, fontsize=12,
                     fontweight="bold")
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
    _save(fig, "loki_beam_size.png")
    plt.close(fig)
    return out


def loki_event_example():
    """The worked example of an event (rear bank at 5 m, 30 cm from the axis, 50 ms): 2θ [deg], path [m], λ [Å], Q."""
    r, L2, t = 0.30, 5.0, 0.050
    tth = np.arctan(r / L2)
    Ltot = LOKI_SAMPLE + np.hypot(r, L2)
    lam = H_OVER_M * t / Ltot
    return dict(tth=np.degrees(tth), L=Ltot, v=Ltot / t, lam=lam, q=4 * np.pi * np.sin(tth / 2) / lam)


def loki_detection():
    """How a straw tube detects a neutron: (a) a tube of 7 straws, the boron-10 layer, the two charged particles;
    (b) the position along the straw from the charge at its two ends; (c) one event: pixel and time give 2θ, λ, Q."""
    from matplotlib.patches import Circle
    fig = plt.figure(figsize=(13, 4.8))
    ax = fig.add_axes([0.0, 0.04, 0.31, 0.86])
    ax.add_patch(Circle((0, 0), 12.7, fc="#F4F5F1", ec=INK, lw=1.5))
    rs = 3.75
    centers = [(0, 0)] + [(2 * rs * np.cos(a), 2 * rs * np.sin(a)) for a in np.radians(np.arange(30, 390, 60))]
    for cx, cy in centers:
        ax.add_patch(Circle((cx, cy), rs, fc="white", ec="#7A3FB0", lw=2.4))
        ax.plot(cx, cy, "o", color=INK, ms=2.5)
    cx, cy = centers[3]                          # the straw on the left
    a = np.radians(200)
    hit = np.array([cx + rs * np.cos(a), cy + rs * np.sin(a)])
    ax.annotate("", hit, (hit[0] - 7, hit[1] - 6.5), arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=1.8))
    ax.text(hit[0] - 7.3, hit[1] - 6.8, "neutron", color=GREEN, fontsize=10, ha="center", va="top")
    d = np.array([np.cos(np.radians(15)), np.sin(np.radians(15))])
    ax.annotate("", hit + 3.9 * d, hit, arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.6))
    for k, s_ in enumerate(np.linspace(0.6, 3.4, 7)):
        ax.plot(*(hit + s_ * d + np.array([0, 0.35]) * (-1) ** k), ".", color=ORANGE, ms=5)
    ax.annotate("", hit - 1.8 * d, hit, arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=1.6))
    ax.annotate("the other particle\ngoes into the wall", hit - 1.8 * d, (-24, 9.5), color=BLUE, fontsize=8.5,
                ha="left", va="bottom", arrowprops=dict(arrowstyle="->", color=BLUE, lw=0.8))
    ax.annotate("α or ⁷Li: ionizes\nthe gas (orange)", hit + 2.5 * d, (6, 13.6), color=RED, fontsize=9,
                ha="left", va="bottom", arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
    ax.text(-24, -9.5, "n + ¹⁰B → ⁷Li + α:\ntwo charged particles\nfly apart", color=INK, fontsize=8.5,
            ha="left", va="top")
    ax.text(0, -13.6, "a tube (2.54 cm): 7 straws coated inside\nwith boron-10 (purple), a wire at the center of each",
            ha="center", va="top", fontsize=9.5, color=INK)
    ax.set_xlim(-24.5, 19); ax.set_ylim(-19.5, 17.5); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("(a) A neutron absorbed in a straw", color=INK, fontsize=12, fontweight="bold")
    # (b) charge division
    ax = fig.add_axes([0.34, 0.12, 0.31, 0.72])
    Ls, xh = 1.0, 0.70
    ax.add_patch(Rectangle((0, -0.06), Ls, 0.12, fc="white", ec="#7A3FB0", lw=2))
    ax.plot([0, Ls], [0, 0], color=INK, lw=1)
    ax.plot(xh, 0, "*", color=RED, ms=15)
    ax.text(xh, 0.1, "the charge lands\non the wire here", ha="center", va="bottom", fontsize=9.5, color=RED)
    ax.annotate("", (0.0, -0.2), (xh, -0.2), arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.3))
    ax.annotate("", (Ls, -0.2), (xh, -0.2), arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=3.0))
    ax.text(0.0, 0.1, "end A", ha="center", va="bottom", fontsize=10, color=INK, fontweight="bold")
    ax.text(Ls, 0.1, "end B", ha="center", va="bottom", fontsize=10, color=INK, fontweight="bold")
    ax.text(xh / 2, -0.25, f"{1 - xh:.0%} of the charge to A\n(farther: more resistance)", ha="center", va="top",
            fontsize=9, color=INK)
    ax.text((xh + Ls) / 2, -0.25, f"{xh:.0%} to B", ha="center", va="top", fontsize=9, color=INK)
    ax.text(Ls / 2, -0.5, f"position = (share at B) × length = {xh:.2f} × 1 m = {xh * 100:.0f} cm from A",
            ha="center", va="top", fontsize=10, color=INK)
    ax.set_xlim(-0.06, 1.06); ax.set_ylim(-0.62, 0.32); ax.axis("off")
    ax.set_title("(b) Where along the straw", color=INK, fontsize=12, fontweight="bold")
    # (c) one event -> Q (worked example, rear bank at 5 m)
    ax = fig.add_axes([0.68, 0.04, 0.31, 0.86]); ax.axis("off")
    e = loki_event_example()
    steps = [("one event", "pixel: rear bank (5 m), 30 cm above the beam axis\ntime: 50.0 ms after the pulse"),
             ("the pixel gives 2θ", f"tan 2θ = 0.30 m / 5 m   →   2θ = {e['tth']:.2f}°"),
             ("the time gives λ", f"path {e['L']:.2f} m in 50.0 ms → v = {e['v']:.0f} m/s\nλ = 3956 / v = {e['lam']:.2f} Å"),
             ("both give Q", f"Q = 4π sin θ / λ = {e['q']:.4f} Å⁻¹\n(objects of about 2π/Q ≈ {2 * np.pi / e['q'] / 10:.0f} nm)")]
    for k, (h, txt) in enumerate(steps):
        y0 = 0.97 - k * 0.25
        ax.add_patch(Rectangle((0.0, y0 - 0.2), 1.0, 0.2, fc="#F4F5F1", ec="#D5D9D1", transform=ax.transAxes))
        ax.text(0.03, y0 - 0.025, h, transform=ax.transAxes, fontsize=10, fontweight="bold", color=INK, va="top")
        ax.text(0.03, y0 - 0.085, txt, transform=ax.transAxes, fontsize=9.3, color=INK, va="top")
        if k < 3:
            ax.annotate("", (0.5, y0 - 0.25), (0.5, y0 - 0.2), xycoords="axes fraction", textcoords="axes fraction",
                        arrowprops=dict(arrowstyle="-|>", color=GREY))
    ax.set_title("(c) From one event to Q", color=INK, fontsize=12, fontweight="bold")
    _save(fig, "loki_detection.png")
    plt.close(fig)
    return e


def _odin_beam_psd(pos):
    """The beam 1 cm before the sample (monitor beam_psd, 30 cm x 30 cm, 150 x 150 bins) of a recorded run of the twin:
    natural mode, 30 mm pinhole, diffuser in, measuring position pos (1 or 2)."""
    root = os.environ.get("TWIN_RUN_ROOT", "C:/Users/agrgl/McStas_runs/twin")
    f = (f"{root}/odin/mcstas/iron_plate_focus_natural_N2e+08_c4_P{pos}full/D0.030_x+0.5000_rot+0.00_diff1/"
         "beam_psd.dat")
    a = np.loadtxt(f, comments="#")[:150]
    e = np.linspace(-15, 15, 151)
    return a, 0.5 * (e[1:] + e[:-1])


def odin_beam_size():
    """The size of ODIN's beam on the sample (her question of 2026-12-03, asked for LoKI and applied to ODIN): the
    map of the beam at position 1 with the camera fields drawn on it, and the profiles at positions 1 and 2.
    Recorded runs of the twin (official McStas model), monitor 1 cm before the sample."""
    fig = plt.figure(figsize=(13, 4.8))
    a1, xc = _odin_beam_psd(1)
    band = np.abs(xc) <= 1.5
    c1 = a1[np.ix_(band, band)].mean()
    ax = fig.add_axes([0.04, 0.12, 0.30, 0.74])
    from scipy.ndimage import gaussian_filter
    ax.imshow(gaussian_filter(a1, 2) / c1, origin="lower", extent=[-15, 15, -15, 15], cmap="Greens", vmin=0, vmax=1.25)
    ax.add_patch(Rectangle((-5, -5), 10, 10, fill=False, ec=INK, lw=1.6, ls="--"))
    ax.text(0, 5.4, "full field of the camera: 10 cm", ha="center", va="bottom", fontsize=9.5, color=INK)
    ax.add_patch(Rectangle((-0.7, -0.7), 1.4, 1.4, fill=False, ec=RED, lw=1.6))
    ax.annotate("zoom field: 14 mm\n(the exercises)", (0.7, -0.7), (4.5, -11), fontsize=9.5, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=1))
    ax.set_xlabel("horizontal (cm)"); ax.set_ylabel("vertical (cm)")
    ax.set_title("(a) The beam on the sample, position 1", color=INK, fontsize=12, fontweight="bold")
    out = {}
    for k, (name, axis) in enumerate((("horizontal", 0), ("vertical", 1))):
        ax = fig.add_axes([0.42 + 0.30 * k, 0.12, 0.26, 0.74])
        for pos, col, lab in ((1, GREEN, "position 1 (L = 10.5 m)"), (2, ORANGE, "position 2 (L = 14 m)")):
            a, _ = _odin_beam_psd(pos)
            c = a[np.ix_(band, band)].mean()
            p = (a[band].mean(0) if axis == 0 else a[:, band].mean(1)) / c
            p = np.convolve(p, np.ones(5) / 5, mode="same")
            ax.plot(xc[2:-2], p[2:-2], color=col, lw=2, label=lab)
            inside = xc[2:-2][p[2:-2] >= 0.5]
            out[(pos, name)] = (round(inside.min(), 1), round(inside.max(), 1))
        ax.axvspan(-5, 5, color=INK, alpha=0.06, lw=0)
        ax.axvspan(-0.7, 0.7, color=RED, alpha=0.25, lw=0)
        ax.text(-4.6, 1.22, "full field", ha="left", fontsize=9, color=INK)
        ax.text(0.9, 1.10, "zoom", ha="left", fontsize=9, color=RED)
        ax.axhline(0.5, color=GREY, lw=0.8, ls=":")
        ax.set_xlim(-15, 15); ax.set_ylim(0, 1.3)
        ax.set_xlabel(f"{name} position on the sample (cm)")
        if k == 0:
            ax.set_ylabel("neutrons per cm² (1 = center)")
            ax.legend(frameon=False, fontsize=8.5, loc="lower center")
        ax.set_title(f"({'b' if k == 0 else 'c'}) Across the beam, {name}", color=INK, fontsize=12, fontweight="bold")
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
    _save(fig, "odin_beam_size.png")
    plt.close(fig)
    return out


def odin_diffuser():
    """The diffuser of ODIN (her question of 2026-12-08): the open beam on the camera with and without it, recorded
    runs of the twin (official McStas model, its Graphite_Diffuser just after the pinhole; natural mode, 30 mm pinhole,
    128 x 128 pixels of 110 µm, 100 s at the power of the twin). Returns the numbers the text quotes."""
    sys.path.insert(0, os.path.join(HERE, "odin"))
    from odin_virtual import VirtualOdin
    o = VirtualOdin(session="intro_diffuser")
    imgs = {}
    for d in ("out", "in"):
        o.move(choppers="natural", pinhole=0.03, diffuser=d, shutter="open", stage_x=0.5, sample="none")
        o.camera(100.0, write=False, pixels=128)
        imgs[d] = (o.last_image.astype(float) - __import__('odin_hybrid').DARK_PER_S_128 * 100.0) / 100.0          # minus the dark of the camera, per s
    c_in = imgs["in"][16:112, 16:112].mean()
    fig = plt.figure(figsize=(13.5, 4.6))
    ext = [-7.05, 7.05, -7.05, 7.05]
    out = {}
    for k, d in enumerate(("out", "in")):
        ax = fig.add_axes([0.05 + 0.24 * k, 0.13, 0.20, 0.72])
        c0 = imgs[d][16:112, 16:112].mean()                    # each image to its own mean: how even it is
        im = ax.imshow(imgs[d] / c0, origin="lower", extent=ext, cmap="RdBu_r", vmin=0.85, vmax=1.15)
        ax.set_title(f"({'a' if k == 0 else 'b'}) Diffuser {d}", color=INK, fontsize=12, fontweight="bold")
        ax.set_xlabel("x on the camera (mm)")
        if k == 0:
            ax.set_ylabel("y (mm)")
        c = imgs[d][16:112, 16:112]
        out[d] = dict(mean=round(float(c.mean()), 1), std_pct=round(100 * float(c.std() / c.mean()), 1),
                      edge_to_edge_pct=round(100 * float(np.ptp(c.mean(0)) / c.mean()), 1))
    cb = fig.add_axes([0.505, 0.13, 0.01, 0.72])
    fig.colorbar(im, cax=cb, label="neutrons / their mean on the image")
    ax = fig.add_axes([0.63, 0.14, 0.35, 0.70])
    xs = np.linspace(-7.05, 7.05, 128)
    for d, col in (("out", ORANGE), ("in", GREEN)):
        ax.plot(xs, imgs[d][40:88].mean(0) / c_in, color=col, lw=1.8, label=f"diffuser {d}")
    ax.set(xlim=(-7.05, 7.05), ylim=(0, 2.2), xlabel="x on the camera (mm)", ylabel="neutrons per pixel (1 = diffuser in)")
    ax.legend(frameon=False, fontsize=9.5)
    ax.set_title("(c) Across the middle of the camera", color=INK, fontsize=12, fontweight="bold")
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    _save(fig, "odin_diffuser.png")
    plt.close(fig)
    out["lost_pct"] = round(100 * (1 - out["in"]["mean"] / out["out"]["mean"]), 0)
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    import sys
    if sys.argv[1:] == ["odin_diffuser"]:
        print(odin_diffuser())
        raise SystemExit
    if sys.argv[1:] == ["odin_beam_size"]:
        print(odin_beam_size())
        raise SystemExit
    import sys
    if sys.argv[1:] == ["loki"]:                  # only the figures of LoKI
        loki_beamline(); loki_q(); loki_tof()
        print(loki_banks()); print(loki_beam_size()); print(loki_detection())
        raise SystemExit
    for lam in (1, 2, 4, 6, 8):
        print(f"ODIN: {lam} Å reaches the camera ({ODIN_DET} m) after {lam * ODIN_DET / H_OVER_M * 1e3:.1f} ms")
    print(f"ODIN: band between two pulses {H_OVER_M * PERIOD / ODIN_DET:.2f} Å; with one pulse in two "
          f"{2 * H_OVER_M * PERIOD / ODIN_DET:.2f} Å; natural resolution {H_OVER_M * TAU / ODIN_DET:.3f} Å")
    odin_beamline(); odin_beamline_line(); contrast_xray_neutron()
    odin_tof(); odin_choppers(); odin_pinhole(); odin_pinhole_shape(); odin_detector(); odin_scintillator(); odin_lens(); odin_fields(); odin_cameras(); odin_beam_size()
    loki_beamline(); loki_q(); loki_tof(); loki_banks(); loki_beam_size(); loki_detection()
    print("written", OUT)
