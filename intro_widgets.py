"""Interactive pictures of the introductions to the instruments (odin/experiments/introduction, loki/experiments/introduction): sliders and buttons that
redraw a small figure, to let the student try the relations instead of reading them.

    import intro_widgets as iw
    iw.odin_time_of_flight()      # wavelength -> speed, arrival time at the camera, next pulse
    iw.odin_pinhole()             # pinhole size, sample-camera distance -> blur and noise of a test pattern
    iw.odin_resolution()          # camera, pinhole, counting time -> the three blurs, combined, and the test pattern
    iw.loki_q()                   # position on the detector, wavelength, distance -> angle, Q, size
    iw.loki_collimation()         # collimation length -> neutrons per second and divergence (recorded beams of the twin)

The figures are drawn with matplotlib into an image widget (PNG bytes), not into an Output widget: on the Voila pages
this needs no output capture (see page_output.py) and redraws without flicker.
"""
import datetime
import io

import ipywidgets as w
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from IPython.display import display
from matplotlib.patches import Rectangle

import plot_style  # noqa: E402
plot_style.use()                     # the font and palette of the app
INK, GREEN, ORANGE, GREY, RED, BLUE = "#1B1F24", "#1E7B4E", "#C7711A", "#8A938A", "#B4562B", "#2F5FB3"
H_OVER_M = 3956.034            # m·Å/s
PERIOD_MS = 1000 / 14          # ms between two ESS pulses
ODIN_L = 60.55                 # m, source to camera (sample at 60.5 m, camera 5 cm behind)
ODIN_L_PINHOLE = 10.5          # m, pinhole to sample
# neutrons through the pinhole, relative to the 30 mm one: measured on the twin (natural mode, diffuser in, open beam
# in the 14 mm field, 2 MW, 2026-11-30; the white beam of 2026-11-24 gave 0.17, 0.59, 1, 1.25). Not the area D²: the
# guide focuses the beam to a spot of a few cm on the pinhole, brightest at its center, so the outer ring of a wide
# hole is weakly lit (10 mm: 74, 20 mm: 260, 30 mm: 431, 40 mm: 532 counts per 110 µm pixel and second)
PINHOLE_FLUX = {0.01: 0.17, 0.02: 0.60, 0.03: 1.0, 0.04: 1.23}
STYLE = {"description_width": "230px"}
LAYOUT = w.Layout(width="560px")
# LoKI: neutrons per second on the sample and rms divergence (horizontal) of the recorded beams of the twin
# (official McStas model, measured on loki/front/*/beam_at_sample, 2026-11-11)
LOKI_BEAMS = {"3 m": (9.4e8, 0.170), "5 m": (1.9e8, 0.073), "8 m": (7.8e7, 0.046)}
# how much each interactive picture was used on this page: {picture: {"changes": n, "first": time}} (submit.py sends it
# with the statistics of the class: did the students try the pictures?)
USAGE = {}


def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=220)          # twice the resolution shown (780 px wide): sharp on all screens
    plt.close(fig)
    return buf.getvalue()


def _show(controls, draw, text=None, min_lines=0):
    """controls: widgets; draw(): returns (figure, html text). Redrawn at every change. min_lines: room kept for the
    text (lines of 15 px x 1.6), so that what follows on the page does not move when the text gets shorter."""
    img = w.Image(format="png", layout=w.Layout(width="780px"))
    info = w.HTML(layout=w.Layout(min_height=f"{round(min_lines * 15 * 1.6) + 4}px") if min_lines else w.Layout())

    def update(_=None):
        fig, html = draw()
        img.value = _png(fig)
        info.value = f"<div style='line-height:1.6;color:{INK}'>{html}</div>"      # (the size of the text: twin.css)

    import live_view                 # (the figure follows the sliders while they move)
    name = draw.__qualname__.split(".")[0]          # the picture (odin_pinhole...): for the statistics of the class
    def used(_):
        u = USAGE.setdefault(name, {"changes": 0, "first": datetime.datetime.now().isoformat(timespec="seconds")})
        u["changes"] += 1
    for c in controls:
        c.observe(live_view.throttled(update), names="value")
        c.observe(used, names="value")
    update()
    display(w.VBox([_panel(controls), img, info]))


def _panel(controls):
    """The controls of a picture, tidy: one row each, the label in a column of fixed width on the left, then the
    control (the buttons of one row all of the same width, the sliders all of the same length): everything aligned."""
    rows = []
    for c in controls:
        label = c.description
        c.description = ""
        c.style.description_width = "0px"
        if isinstance(c, w.ToggleButtons):
            longest = max(len(str(o)) for o in c._options_labels)
            c.style.button_width = f"{max(90, 9 * longest + 28)}px"
        else:
            c.layout = w.Layout(width="440px")
        lab = w.HTML(f"<b>{label}</b>", layout=w.Layout(width="250px", min_width="250px"))
        row = w.HBox([lab, c], layout=w.Layout(align_items="center")).add_class("tw-ctl-row")
        c._tw_row = row                  # (so that a picture can hide the row of a control that does not apply)
        rows.append(row)
    return w.VBox(rows).add_class("tw-controls")


# --------------------------------------------------------------------------------------------- ODIN
def odin_time_of_flight():
    lam = w.FloatSlider(value=4.0, min=1.0, max=9.0, step=0.1, description="wavelength λ (Å)", readout_format=".1f",
                        continuous_update=True, style=STYLE, layout=LAYOUT)

    def draw():
        l = lam.value
        v = H_OVER_M / l
        t = ODIN_L / v * 1e3
        fig, ax = plt.subplots(figsize=(8.2, 3.3))
        for k in range(3):
            ax.add_patch(Rectangle((k * PERIOD_MS, -2.5), 2.86, 2.5, color=RED if k == 0 else "#D9A7A0"))
            ax.axvline(k * PERIOD_MS, color="#D9A7A0", lw=0.8, ls=":")
            ax.text(k * PERIOD_MS + 1.4, -5, f"pulse {k + 1}", ha="center", va="top", fontsize=9, color=INK)
        ax.plot([0, t], [0, ODIN_L], color=GREEN, lw=2.5)
        ax.plot(t, ODIN_L, "o", color=GREEN, ms=8)
        ax.axhline(ODIN_L, color=INK, lw=1)
        ax.text(158, ODIN_L - 2, "camera", ha="right", va="top", fontsize=9.5, color=INK)
        ax.set_xlim(-3, 160); ax.set_ylim(-13, 70)
        ax.set_xlabel("time after pulse 1 (ms)"); ax.set_ylabel("distance (m)")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        fig.tight_layout()
        late = int(t // PERIOD_MS)
        when = ("before pulse 2 leaves the source" if late == 0 else
                f"after pulse {late + 1} has left the source: it travels together with faster neutrons of a later pulse")
        return fig, (f"A neutron of <b>{l:.1f} Å</b> travels at <b>{v:.0f} m/s</b> and reaches the camera "
                     f"(60.55 m) after <b>{t:.1f} ms</b>, {when}.")

    _show([lam], draw)


ODIN_BAND = (1.0, 9.0)          # Å, band let through by the band-pass choppers (one pulse in two)
ODIN_FIRST_BAND_CHOPPER = 8.4   # m
ODIN_WFM_Z = 7.0                # m, middle of the two WFM discs


def odin_band_choppers():
    """Distance against time for the neutrons of three pulses; a camera time picked with the slider: which
    wavelengths (of which pulses) can arrive then? Band-pass choppers stopped: two or more; turning: one."""
    on = w.ToggleButtons(options=[("stopped", False), ("turning: one pulse in two", True)], value=False,
                         description="band-pass choppers", style={"button_width": "190px", "description_width": "230px"})
    t_cam = w.FloatSlider(value=95.0, min=5.0, max=210.0, step=0.5, description="arrival time at the camera (ms)",
                          readout_format=".1f", continuous_update=True, style=STYLE, layout=LAYOUT)
    lam_all = (0.8, 14.0)          # Å: what the moderator sends (the slow tail goes on)
    # the same rays in both positions of the toggle (her remark of 2026-12-08: turning the choppers on must only cut
    # rays, not move the others): 1 to 9 Å every 1 Å (the band kept), and the slow tail beyond
    lam_rays = np.r_[np.arange(1.0, 9.01, 1.0), 10.5, 12.0, 14.0]

    def draw():
        fig, ax = plt.subplots(figsize=(8.2, 3.6))
        cols = [RED, ORANGE, BLUE, "#7C4DA8"]
        for k in range(4):
            t0 = k * PERIOD_MS
            ax.add_patch(Rectangle((t0, -2.5), 2.86, 2.5, color=cols[k], alpha=0.9))
            ax.text(t0 + 1.4, -5, f"pulse {k + 1}", ha="center", va="top", fontsize=9, color=INK)
            blocked = on.value and k % 2 == 1
            for l in lam_rays:
                v = H_OVER_M / l
                cut = blocked or (on.value and not ODIN_BAND[0] <= l <= ODIN_BAND[1])
                z_end = ODIN_FIRST_BAND_CHOPPER if cut else ODIN_L
                ax.plot([t0, t0 + z_end / v * 1e3], [0, z_end], color=cols[k], lw=1.0, alpha=0.35 if cut else 0.75)
            if blocked and t0 + 9 < 190:
                ax.text(t0 + 9, ODIN_FIRST_BAND_CHOPPER + 3, "stopped", fontsize=8.5, color=cols[k])
        if on.value:
            ax.axhline(ODIN_FIRST_BAND_CHOPPER, color=BLUE, lw=1.2, ls="--")
            ax.text(212, ODIN_FIRST_BAND_CHOPPER + 1, "band-pass chopper BP 1", ha="right", va="bottom", fontsize=8.5, color=BLUE)
        ax.axhline(ODIN_L, color=INK, lw=1)
        ax.text(212, ODIN_L + 1.5, "camera", ha="right", va="bottom", fontsize=9.5, color=INK)
        ax.axvline(t_cam.value, color=GREEN, lw=2)
        # which wavelengths can reach the camera at that time
        found = []
        for k in range(4):
            dt = t_cam.value - k * PERIOD_MS
            if dt <= 0 or (on.value and k % 2 == 1):
                continue
            l = H_OVER_M * dt * 1e-3 / ODIN_L
            lo, hi = ODIN_BAND if on.value else lam_all
            if lo <= l <= hi:
                found.append((k, l))
                ax.plot(t_cam.value, ODIN_L, "o", ms=9, color=cols[k], mec="white", zorder=5)
        ax.set_xlim(-3, 215); ax.set_ylim(-13, 72)
        ax.set_xlabel("time after pulse 1 (ms)"); ax.set_ylabel("distance (m)")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        fig.tight_layout()
        if not found:
            txt = "No neutron of the beam arrives at that time."
        elif len(found) == 1:
            k, l = found[0]
            txt = (f"At <b>{t_cam.value:.1f} ms</b> the camera can only see a neutron of <b>{l:.2f} Å</b> from pulse "
                   f"{k + 1}: the arrival time gives the wavelength without doubt.")
        else:
            txt = (f"At <b>{t_cam.value:.1f} ms</b> the camera may see " + ", or ".join(
                f"<b>{l:.2f} Å</b> from pulse {k + 1}" for k, l in found) +
                   ": <b>frame overlap</b>, the wavelength cannot be told.")
        if on.value:
            txt += (" The band-pass choppers stop one pulse in two (143 ms between the pulses that pass) and keep 1 to 9 Å: "
                    "the band of each pulse reaches the camera before the next one.")
        return fig, txt

    _show([on, t_cam], draw, min_lines=4)


def odin_wfm():
    """The long ESS pulse cut by the WFM choppers: the neutrons of one wavelength leave during 2.86 ms, so they reach
    the camera spread over 2.86 ms (read as a spread of wavelength); two discs δ apart at 7 m let through only those
    that left in a short time τ = δ / v: the spread shrinks to τ, Δλ/λ = δ / (L − 7 m)."""
    delta = w.ToggleButtons(options=[("stopped", 0.0), ("δ = 0.10 m", 0.10), ("δ = 0.20 m", 0.20), ("δ = 0.30 m", 0.30)],
                            value=0.0, description="WFM choppers", style={"button_width": "100px", "description_width": "230px"})
    lam = w.FloatSlider(value=4.0, min=1.5, max=9.0, step=0.1, description="wavelength λ (Å)", readout_format=".1f",
                        continuous_update=True, style=STYLE, layout=LAYOUT)

    def draw():
        l, d = lam.value, delta.value
        v = H_OVER_M / l
        tau_pulse = 2.86                                     # ms
        tau = d / v * 1e3 if d else tau_pulse                # ms: the neutrons of this λ that pass
        t_mid = tau_pulse / 2
        fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 3.6), gridspec_kw=dict(width_ratios=[1.5, 1]))
        t_wfm = ODIN_WFM_Z / v * 1e3
        a.add_patch(Rectangle((0, -0.5), tau_pulse, 0.5, color=RED))
        a.text(tau_pulse / 2, -0.8, "the long pulse (2.86 ms)", ha="center", va="top", fontsize=9, color=INK)
        for t0 in np.linspace(0, tau_pulse, 15):
            passes = (not d) or abs(t0 - t_mid) <= tau / 2
            z_end = 10.0 if passes else ODIN_WFM_Z - d / 2
            a.plot([t0, t0 + z_end / v * 1e3], [0, z_end], color=GREEN if passes else GREY, lw=1.6 if passes else 1.0,
                   alpha=1 if passes else 0.6)
        # fixed axes for every λ: wide enough for the slowest neutrons of the slider
        t_max = 10.0 / (H_OVER_M / lam.max) * 1e3 + tau_pulse          # ms: the slowest reach 10 m
        if d:
            for z in (ODIN_WFM_Z - d / 2, ODIN_WFM_Z + d / 2):
                a.axhline(z, color=GREEN, lw=1.2, ls="--")
            a.text(t_max + 0.6, ODIN_WFM_Z - 1.6, "two WFM discs\n(dashed): open only\nfor the neutrons\nin green",
                   va="top", fontsize=8.5, color=GREEN)
        a.set_xlim(-0.5, t_max + 7.5); a.set_ylim(-2.2, 10.5)
        a.set_xlabel("time (ms)"); a.set_ylabel("distance from the source (m)")
        a.set_title(f"Neutrons of {l:.1f} Å leaving during the pulse", fontsize=10.5)
        # at the camera: arrival times of these neutrons, and the wavelength they are read as
        # (relative to the mean arrival time, so that the axis stays the same for every λ)
        t_cam = ODIN_L / v * 1e3 + t_mid                     # mean arrival time (they leave during the pulse)
        b.add_patch(Rectangle((-tau_pulse / 2, 0.55), tau_pulse, 0.3, color=GREY, alpha=0.6))
        b.text(0, 0.92, "without WFM: 2.86 ms", ha="center", va="bottom", fontsize=9, color=INK)
        if d:
            b.add_patch(Rectangle((-tau / 2, 0.15), tau, 0.3, color=GREEN))
            b.text(0, 0.08, f"with WFM: {tau:.2f} ms", ha="center", va="top", fontsize=9, color=GREEN)
        # what the spread means for this wavelength (her remark on LoKI of 2026-12-03, applied here: a slider must
        # change the picture, not only the text): the spread of arrival times read as a spread of wavelength
        dl_nat = H_OVER_M * tau_pulse * 1e-3 / ODIN_L
        b.text(1.55, 0.70, f"read as\nΔλ/λ = {100 * dl_nat / l:.1f} %", ha="left", va="center", fontsize=9, color=INK)
        if d:
            dl_wfm = H_OVER_M * tau * 1e-3 / (ODIN_L - ODIN_WFM_Z)
            b.text(1.55, 0.30, f"read as\nΔλ/λ = {100 * dl_wfm / l:.2f} %", ha="left", va="center", fontsize=9,
                   color=GREEN)
        b.set_xlim(-3, 3.6); b.set_ylim(-0.15, 1.15); b.set_yticks([])
        b.set_xlabel(f"arrival time − {t_cam:.1f} ms (ms)")
        b.set_title(f"When they reach the camera (around {t_cam:.1f} ms)", fontsize=10.5)
        for ax_ in (a, b):
            for s in ("top", "right"):
                ax_.spines[s].set_visible(False)
        fig.subplots_adjust(left=0.07, right=0.98, bottom=0.15, top=0.9, wspace=0.12)   # fixed: the panels do not move
        if d:      # the WFM discs are the new start of the clock: the flight path is L − 7 m
            path = ODIN_L - ODIN_WFM_Z
            dl = H_OVER_M * tau * 1e-3 / path
            txt = (f"Neutrons of <b>{l:.1f} Å</b> fly at {v:.0f} m/s. The WFM discs, {d:.2f} m apart, let through only "
                   f"those that left within τ = δ / v = <b>{tau:.2f} ms</b> (<b>{100 * tau / tau_pulse:.0f} %</b> of them), "
                   f"and the clock now starts at the discs, {path:.2f} m from the camera: Δλ = 3956 × "
                   f"{tau * 1e-3:.5f} / {path:.2f} = <b>{dl:.4f} Å</b>, Δλ/λ = δ / (L − 7 m) = <b>{100 * dl / l:.2f} %</b>, "
                   f"the same at every wavelength. Over the whole band (six short pulses, the gaps between them) "
                   f"about 7 % of the neutrons of the natural mode are left.")
        else:
            dl = H_OVER_M * tau * 1e-3 / ODIN_L
            txt = (f"Neutrons of <b>{l:.1f} Å</b> fly at {v:.0f} m/s. They arrive spread over <b>{tau:.2f} ms</b>, which "
                   f"the clock reads as a spread of wavelength Δλ = 3956 × {tau * 1e-3:.5f} / 60.55 = <b>{dl:.3f} Å</b>, "
                   f"Δλ/λ = <b>{100 * dl / l:.1f} %</b>. Choose a WFM setting to sharpen it.")
        return fig, txt

    _show([delta, lam], draw, min_lines=5)


def _pattern(blur_um, rel_flux, rng):
    """A test pattern of bars (400, 200, 100 and 50 µm wide) seen with a blur and a counting noise."""
    px = 10.0                                                  # µm per pixel
    row = np.ones(0)
    for width in (400, 200, 100, 50):
        n = int(width / px)
        row = np.r_[row, np.ones(3 * n), np.tile(np.r_[np.full(n, 0.35), np.ones(n)], 4)]
    row = np.r_[row, np.ones(30)]
    k = max(int(round(blur_um / px)), 1)
    row = np.convolve(np.pad(row, k, mode="edge"), np.ones(k) / k, mode="same")[k:-k]
    img = np.tile(row, (70, 1))
    counts = 400 * rel_flux                                     # counts per pixel in the open beam
    return rng.poisson(img * counts) / counts


def odin_pinhole():
    d = w.ToggleButtons(options=[("10 mm", 0.01), ("20 mm", 0.02), ("30 mm", 0.03), ("40 mm", 0.04)], value=0.03,
                        description="pinhole D", style={"button_width": "70px", "description_width": "230px"})
    l = w.FloatSlider(value=5.0, min=1.0, max=20.0, step=1.0, description="sample to camera distance l (cm)",
                      readout_format=".0f", continuous_update=True, style=STYLE, layout=LAYOUT)

    def draw():
        ratio = ODIN_L_PINHOLE / d.value
        blur = l.value * 1e-2 * d.value / ODIN_L_PINHOLE * 1e6          # µm
        flux = PINHOLE_FLUX[d.value]
        img = _pattern(blur, flux, np.random.default_rng(1))
        fig, ax = plt.subplots(figsize=(8.2, 2.4))
        ax.imshow(img, cmap="gray", vmin=0.1, vmax=1.25, aspect="auto", extent=(0, img.shape[1] * 0.01, 0, 1))
        ax.set_yticks([]); ax.set_xlabel("position on the camera (mm): bars 400, 200, 100 and 50 µm wide")
        fig.tight_layout()
        return fig, (f"L/D = 10 500 mm / {d.value * 1000:.0f} mm = <b>{ratio:.0f}</b>. Blur = l × D / L = "
                     f"<b>{blur:.0f} µm</b>. Neutrons through the pinhole: <b>{flux:.2f} ×</b> those of the 30 mm "
                     f"pinhole (measured on the twin), so the image is {'noisier' if flux < 1 else 'smoother' if flux > 1 else 'the reference'}"
                     f"{'' if flux == 1 else ' for the same counting time'}.")

    _show([d, l], draw)


ODIN_CAMERAS = {"standard": (110.0, 100.0), "high resolution": (27.5, 20.0)}   # pixel, scintillator blur (µm)
ODIN_TIMEPIX = (110.0, 100.0)    # pictures of 128 x 128 pixels of 110 µm; light spread in its scintillator 0.1 mm


def odin_resolution():
    """The three blurs of a picture (pinhole l·D/L, scintillator, pixel) and their combination √(a² + b² + c²), with
    the test pattern seen through them: blurred by the pinhole and the screen, cut into pixels, with the counting
    noise of the neutrons per pixel (PINHOLE_FLUX, ∝ pixel area, ∝ counting time). The camera first (Timepix3 or integrating),
    then, for the integrating camera only, its setup (standard or high resolution)."""
    kind = w.ToggleButtons(options=["Timepix3 (event mode)", "integrating"], value="integrating", description="camera",
                           style={"button_width": "130px", "description_width": "230px"})
    cam = w.ToggleButtons(options=list(ODIN_CAMERAS), value="standard", description="integrating camera setup",
                          style={"button_width": "130px", "description_width": "230px"})
    d = w.ToggleButtons(options=[("10 mm", 0.01), ("20 mm", 0.02), ("30 mm", 0.03), ("40 mm", 0.04)], value=0.03,
                        description="pinhole D", style={"button_width": "70px", "description_width": "230px"})
    t = w.ToggleButtons(options=[("1 ×", 1), ("10 ×", 10), ("100 ×", 100)], value=1,
                        description="counting time", style={"button_width": "70px", "description_width": "230px"})

    def draw():
        timepix = kind.value != "integrating"
        if hasattr(cam, "_tw_row"):                     # the setup row only for the integrating camera
            cam._tw_row.layout.display = "none" if timepix else ""
        pix, scint = ODIN_TIMEPIX if timepix else ODIN_CAMERAS[cam.value]
        pin = 0.05 * d.value / ODIN_L_PINHOLE * 1e6                      # µm, camera 5 cm behind the sample
        total = float(np.sqrt(pin ** 2 + scint ** 2 + pix ** 2))
        # the pattern at 2.5 µm per point: blurred by pinhole and screen, then averaged over each pixel
        step = 2.5
        row = np.ones(0)
        for width in (400, 200, 100, 50):
            n = int(width / step)
            row = np.r_[row, np.ones(3 * n), np.tile(np.r_[np.full(n, 0.35), np.ones(n)], 4)]
        row = np.r_[row, np.ones(120)]
        k = max(int(round(np.hypot(pin, scint) / step)), 1)
        row = np.convolve(np.pad(row, k, mode="edge"), np.ones(k) / k, mode="same")[k:-k]
        m = max(int(round(pix / step)), 1)
        nb = len(row) // m
        pixels = row[:nb * m].reshape(nb, m).mean(axis=1)
        counts = 400 * PINHOLE_FLUX[d.value] * (pix / 110.0) ** 2 * t.value    # per pixel, open beam
        rows = max(int(round(700 / pix)), 2)                                  # 0.7 mm high
        rng = np.random.default_rng(1)
        img = rng.poisson(np.tile(pixels, (rows, 1)) * counts) / counts
        fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 2.8), gridspec_kw=dict(width_ratios=[1, 2.1]))
        names = ["pinhole", "scintillator", "pixel", "combined"]
        vals = [pin, scint, pix, total]
        bars = a.barh(names[::-1], vals[::-1], color=[RED, ORANGE, BLUE, INK])
        for bar, v in zip(bars, vals[::-1]):
            a.text(v + 4, bar.get_y() + bar.get_height() / 2, f"{v:.3g} µm", va="center", fontsize=9, color=INK)
        a.axvline(100, color=GREY, lw=1, ls=":")
        a.text(100, 3.55, "100 µm", ha="center", va="bottom", fontsize=8.5, color=GREY)
        a.set_xlim(0, 330); a.set_xlabel("blur (µm)")
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
        b.imshow(img, cmap="gray", vmin=0.0, vmax=1.35, aspect="auto", interpolation="nearest",
                 extent=(0, nb * pix / 1000, 0, rows * pix / 1000))
        b.set_yticks([]); b.set_xlabel("position on the camera (mm): bars 400, 200, 100 and 50 µm wide")
        fig.tight_layout()
        txt = (f"Pinhole: 50 mm × {d.value * 1000:.0f} mm / 10 500 mm = <b>{pin:.0f} µm</b>; scintillator "
               f"<b>{scint:.0f} µm</b>; pixel <b>{pix:g} µm</b>. They combine as √(a² + b² + c²) = "
               f"<b>{total:.0f} µm</b>: the largest dominates. Neutrons per pixel: <b>{counts:.0f}</b> in the "
               f"open beam (the noise is about 1/√{counts:.0f} = {100 / np.sqrt(counts):.0f} %).")
        if timepix:
            txt += (" The Timepix3 camera notes each position to 3.4 µm, but the light of each neutron spreads by "
                    "0.1 mm in its screen: the pictures are made of 110 µm pixels, as for the standard integrating "
                    "camera. What it adds is the time of each neutron, hence its wavelength (part 4).")
        return fig, txt

    _show([kind, cam, d, t], draw, min_lines=4)


# --------------------------------------------------------------------------------------------- LoKI
def loki_q():
    r = w.FloatSlider(value=10.0, min=2.0, max=75.0, step=1.0, description="distance r from the beam axis (cm)",
                      readout_format=".0f", continuous_update=True, style=STYLE, layout=LAYOUT)
    lam = w.FloatSlider(value=6.0, min=3.0, max=11.5, step=0.5, description="wavelength λ (Å)", readout_format=".1f",
                        continuous_update=True, style=STYLE, layout=LAYOUT)
    dist = w.ToggleButtons(options=[("5 m", 5.0), ("10 m", 10.0)], value=5.0, description="sample to rear detector",
                           style={"button_width": "70px", "description_width": "230px"})

    def draw():
        two_theta = np.arctan(r.value / 100 / dist.value)
        q = 4 * np.pi * np.sin(two_theta / 2) / lam.value
        size = 2 * np.pi / q
        # left: the geometry (where the neutron lands: the angle); right: the Q this pixel sees for each wavelength
        # of the band (her remark of 2026-12-03: moving λ must show in the picture)
        fig, (ax, ax2) = plt.subplots(1, 2, figsize=(8.2, 3.0), gridspec_kw=dict(width_ratios=[1.55, 1]))
        lams = np.linspace(3.0, 11.5, 200)
        ax2.plot(lams, 4 * np.pi * np.sin(two_theta / 2) / lams, color=INK, lw=1.8)
        ax2.plot(lam.value, q, "o", color=ORANGE, ms=8, zorder=3)
        ax2.annotate(f"Q = {q:.3f} Å⁻¹", (lam.value, q), (8, 8), textcoords="offset points", fontsize=9, color=ORANGE)
        ax2.set_xlabel("wavelength λ (Å)"); ax2.set_ylabel("Q seen by this pixel (Å⁻¹)")
        ax2.set_xlim(3, 11.5); ax2.set_ylim(0, 4 * np.pi * np.sin(two_theta / 2) / 3.0 * 1.25)
        ax2.set_title("same pixel, every λ of the band", fontsize=9.5, color=INK)
        for s in ("top", "right"):
            ax2.spines[s].set_visible(False)
        z = dist.value
        ax.plot([-1.5, 0], [0, 0], color=GREEN, lw=4, solid_capstyle="butt")
        ax.add_patch(Rectangle((-0.08, -0.07), 0.16, 0.14, color=GREY, ec=INK))
        ax.plot([0, 10.3], [0, 0], color=GREEN, lw=1, ls=":")
        ax.plot([z, z], [-0.8, 0.8], color=INK, lw=4)
        ax.plot([0, z], [0, r.value / 100], color=ORANGE, lw=2)
        ax.plot(z, r.value / 100, "o", color=ORANGE, ms=8)
        ax.text(z, 0.86, "rear detector", ha="center", fontsize=9.5, color=INK)
        ax.text(0, -0.16, "sample", ha="center", va="top", fontsize=9.5, color=INK)
        ax.set_xlim(-1.6, 10.6); ax.set_ylim(-0.95, 1.0)
        ax.set_xlabel("distance from the sample (m)"); ax.set_ylabel("height (m)")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        fig.tight_layout()
        return fig, (f"Angle 2θ = <b>{np.degrees(two_theta):.2f}°</b> (left: it depends only on where the neutron "
                     f"lands). With λ = {lam.value:.1f} Å: Q = 4π sin θ / λ = <b>{q:.4f} Å⁻¹</b>, size seen d = 2π / Q "
                     f"= <b>{size:.0f} Å = {size / 10:.1f} nm</b>. Right: the same pixel sees Q from "
                     f"{4 * np.pi * np.sin(two_theta / 2) / 11.5:.4f} Å⁻¹ (11.5 Å) to "
                     f"{4 * np.pi * np.sin(two_theta / 2) / 3.0:.4f} Å⁻¹ (3 Å): a long wavelength gives a small Q.")

    _show([r, lam, dist], draw, min_lines=3)


def loki_collimation():
    col = w.ToggleButtons(options=list(LOKI_BEAMS), value="3 m", description="collimation length",
                          style={"button_width": "70px", "description_width": "230px"})

    def draw():
        fig, axs = plt.subplots(1, 2, figsize=(8.2, 2.6))
        names = list(LOKI_BEAMS)
        for ax, k, title, unit in ((axs[0], 0, "neutrons per second on the sample", "×10⁸ n/s"),
                                   (axs[1], 1, "divergence of the beam (rms)", "degrees")):
            vals = [LOKI_BEAMS[n][k] / (1e8 if k == 0 else 1) for n in names]
            bars = ax.bar(names, vals, color=[GREEN if n == col.value else "#D5D9D1" for n in names])
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.2g}", ha="center", va="bottom", fontsize=9.5, color=INK)
            ax.set_title(title, fontsize=10.5, color=INK); ax.set_ylabel(unit)
            ax.set_ylim(0, max(vals) * 1.2)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
        fig.tight_layout()
        flux, div = LOKI_BEAMS[col.value]
        f3, d3 = LOKI_BEAMS["3 m"]
        return fig, (f"Collimation <b>{col.value}</b>: {flux:.1e} neutrons per second on the sample "
                     f"(<b>{f3 / flux:.0f} times fewer</b> than with 3 m), divergence {div:.3f}° "
                     f"(<b>{d3 / div:.1f} times more parallel</b>)." if col.value != "3 m" else
                     f"Collimation <b>3 m</b>: {flux:.1e} neutrons per second on the sample, divergence {div:.3f}°: "
                     "the most neutrons, the least parallel beam.")

    _show([col], draw)


# --------------------------------------------------------------------------------------------- LoKI: the game
# The settings of the game: (label, smallest Q of the measured curve [Å⁻¹], neutrons per second on the sample).
# Smallest Q: where the I(Q) of the rear bank starts in the twin, reduced by esssans (0.0057 at 5 m, 0.0032 Å⁻¹ at 10 m:
# the silica module 5 and loki/README.md, 2026-12-04); neutrons:
# the recorded beams of the twin (LOKI_BEAMS). The time of one sample (sample + solvent + empty beam, with the same
# noise) is 30 min with the 3 m collimation, longer in proportion to the neutrons lost.
LOKI_GAME_SETTINGS = {
    "A": ("3 m collimation, rear bank at 5 m", 0.0057, LOKI_BEAMS["3 m"][0]),
    "B": ("5 m collimation, rear bank at 5 m", 0.0057, LOKI_BEAMS["5 m"][0]),
    "C": ("8 m collimation, rear bank at 10 m", 0.0032, LOKI_BEAMS["8 m"][0]),
}
LOKI_GAME_HOURS = {k: 0.5 * LOKI_BEAMS["3 m"][0] / v[2] for k, v in LOKI_GAME_SETTINGS.items()}
# The samples of the queue: (client, sample, Rg [Å]); a size is measured by Guinier: Q·Rg < 1.3 below the smallest Q.
LOKI_GAME_QUEUE = (
    ("Fyr · Structures", "silica nanoparticles for the blade resin", 39),
    ("a hospital lab", "an enzyme in solution, to check it is not clumping", 25),
    ("a cosmetics company", "vesicles of a skin cream", 300),
    ("a polymer group", "polymer chains in a solvent", 60),
    ("a battery maker", "the pores of a carbon electrode", 260),
    ("a dairy", "whey protein aggregates of a yogurt", 150),
)
LOKI_GAME_BUDGET = 16.0        # hours: two shifts of 8 h


def loki_game_plan():
    """The best plan (for the checks of the page): the fastest setting that reaches the Q of each sample."""
    best = []
    for _, _, rg in LOKI_GAME_QUEUE:
        ok = [k for k, v in LOKI_GAME_SETTINGS.items() if v[1] <= 1.3 / rg]
        best.append(min(ok, key=lambda k: LOKI_GAME_HOURS[k]))
    return best, sum(LOKI_GAME_HOURS[k] for k in best)


def loki_game(q=None):
    """The game at the end of the introduction to LoKI: two shifts of beam time (16 h), six samples in the queue.
    For each, the student chooses the setting; a sample counts (100 points) when the setting reaches the Q its size
    needs (Guinier: Q·Rg < 1.3), and its time is taken from the budget; with no time left, the next samples are not
    measured. +10 points per full hour left. The score goes to the questions of the page (q)."""
    state = dict(k=0, left=LOKI_GAME_BUDGET, score=0, log=[])
    item = q._new("game", "Game: two shifts on LoKI, six samples (score)") if q is not None else None
    card = w.HTML()
    btns = [w.Button(description=f"{k}: {v[0]}", layout=w.Layout(width="330px")) for k, v in LOKI_GAME_SETTINGS.items()]
    again = w.Button(description="Play again", icon="refresh", layout=w.Layout(width="auto", display="none"))
    out = w.HTML()

    def bar():
        used = LOKI_GAME_BUDGET - state["left"]
        pct = max(0, min(100, 100 * state["left"] / LOKI_GAME_BUDGET))
        return (f"<div style='margin:6px 0'><b>Beam time left: {state['left']:.1f} h</b> of {LOKI_GAME_BUDGET:g} h "
                f"(used {used:.1f} h) · <b>score {state['score']}</b>"
                f"<div style='height:10px;background:#E6E9E2;border-radius:5px;margin-top:4px'>"
                f"<div style='height:10px;width:{pct:.0f}%;background:#2FB862;border-radius:5px'></div></div></div>")

    def show():
        k = state["k"]
        if k >= len(LOKI_GAME_QUEUE):
            return finish()
        who, what, rg = LOKI_GAME_QUEUE[k]
        card.value = (bar() + f"<div class='twq-q'>Sample {k + 1} of {len(LOKI_GAME_QUEUE)}</div>"
                      f"<p><b>{who}</b> sends {what}. Tomas's note: <i>radius of gyration about {rg} Å</i>. "
                      f"Which setting do you use?</p><p style='color:#566057'>Time per sample (sample, solvent, "
                      f"empty beam): " + " · ".join(f"{k_}: {LOKI_GAME_HOURS[k_]:.1f} h" for k_ in LOKI_GAME_SETTINGS)
                      + ".</p>")

    def choose(key):
        k = state["k"]
        who, what, rg = LOKI_GAME_QUEUE[k]
        label, qmin, _ = LOKI_GAME_SETTINGS[key]
        need = 1.3 / rg
        hours = LOKI_GAME_HOURS[key]
        best = min((k_ for k_, v in LOKI_GAME_SETTINGS.items() if v[1] <= need), key=lambda k_: LOKI_GAME_HOURS[k_])
        if hours > state["left"] + 1e-9:
            msg = (f"<b>Not enough beam time</b> for {hours:.1f} h ({state['left']:.1f} h left): {what} is not "
                   f"measured. Next time, keep the long setting for the samples that need it.")
            pts = 0
        else:
            state["left"] -= hours
            if qmin <= need:
                pts = 100
                msg = (f"<b>+100</b>: the Guinier range of these objects goes up to Q = 1.3 / {rg} Å = {need:.4f} Å⁻¹, "
                       f"and setting {key} starts at {qmin:.4f} Å⁻¹: the size is measured ({hours:.1f} h).")
                if key != best:
                    msg += (f" But setting {best} also reaches it, in {LOKI_GAME_HOURS[best]:.1f} h: a more parallel "
                            "beam is not needed here, and it costs neutrons.")
            else:
                pts = 0
                msg = (f"<b>0 points</b>: the Guinier range goes up to Q = 1.3 / {rg} Å = {need:.4f} Å⁻¹ only, and "
                       f"setting {key} starts at {qmin:.4f} Å⁻¹: no point of the curve is small enough. The time is "
                       f"spent ({hours:.1f} h) and the size is not measured. Large objects need the smallest Q: "
                       f"setting {best}.")
        state["score"] += pts
        state["log"].append(f"{k + 1}{key}")
        out.value = f"<div class='twq-fb twq-{'ok' if pts else 'no'}'>{msg}</div>"
        state["k"] += 1
        show()

    def finish():
        bonus = 10 * int(state["left"] + 1e-9)
        state["score"] += bonus
        best, hours = loki_game_plan()
        top = 100 * len(LOKI_GAME_QUEUE) + 10 * int(LOKI_GAME_BUDGET - hours + 1e-9)
        card.value = (bar() + f"<div class='twq-q'>End of the beam time</div><p><b>Your score: {state['score']}</b> "
                      f"(of {top} at best), including {bonus} points for the {int(state['left'] + 1e-9)} full hours "
                      f"left. The best plan: setting C for the two largest objects (vesicles and pores: their Q is "
                      f"below 0.0057 Å⁻¹), setting A for the four others ({hours:.1f} h in all). Setting B is never "
                      f"needed here: it is more parallel than A, but it reaches no smaller Q at 5 m, and 5 times "
                      f"fewer neutrons make it 5 times slower.</p>")
        for b in btns:
            b.disabled = True
        again.layout.display = ""
        if item is not None:
            q._record(item, f"{state['score']} ({' '.join(state['log'])})", state["score"] >= top - 20)

    def restart(_):
        state.update(k=0, left=LOKI_GAME_BUDGET, score=0, log=[])
        for b in btns:
            b.disabled = False
        again.layout.display = "none"
        out.value = ""
        show()

    for b, key in zip(btns, LOKI_GAME_SETTINGS):
        b.on_click(lambda _, key=key: choose(key))
    again.on_click(restart)
    show()
    display(w.VBox([card, w.VBox(btns), out, again]).add_class("twq"))


# --------------------------------------------------------------------------------------------- ODIN: the game
# The game at the end of the introduction to ODIN (her rule of 2026-12-02: every page in modules ends with a game).
# Blur of the standard camera (or the Timepix3 camera: same screen and pixels) with each pinhole, camera 5 cm behind
# the sample: sqrt(pinhole² + screen² + pixel²) with pinhole = 5 cm × D / 10.5 m, screen 100 µm, pixel 110 µm.
ODIN_GAME_PINHOLES = (0.01, 0.02, 0.03, 0.04)
ODIN_GAME_BLUR = {D: float(np.sqrt((0.05 * D / ODIN_L_PINHOLE * 1e6) ** 2 + 100.0 ** 2 + 110.0 ** 2))
                  for D in ODIN_GAME_PINHOLES}                     # µm: 156, 177, 206, 242
ODIN_GAME_BASE_H = 0.5         # hours for one sample with the 30 mm pinhole in natural mode (the noise each client needs)
ODIN_WFM_SHARE = 0.07          # neutrons of the WFM mode / natural mode (odin/README § 9.6)
ODIN_GAME_BUDGET = 16.0        # hours: two shifts of 8 h
# The queue: (client, sample, size of the details to see [µm], what the wavelength must do: None, "edges", "strain")
ODIN_GAME_QUEUE = (
    ("Fyr Energy Island", "a running fuel cell: where does the water sit in its 0.5 mm channels?", 500, None),
    ("the Mars team", "a piece of meteorite: where are its hydrogen-rich clasts, about 0.3 mm across?", 300, None),
    ("a battery maker", "a graphite electrode: where is the lithium front, a layer 0.2 mm thin?", 200, None),
    ("Fyr Energy Island", "a fuel-cell anode: where has the nickel oxide become nickel? (its Bragg edges, in regions "
                          "of 1 mm)", 1000, "edges"),
    ("a wind-turbine maker", "a bolt under load: how much is the steel stretched? (a 0.1 % shift of a Bragg edge, in "
                             "regions of 2 mm)", 2000, "strain"),
    ("an aircraft repair shop", "a glued joint of a blade: is there a crack, 0.16 mm wide, in the glue?", 160, None),
)


def odin_game_hours(D, mode):
    """Hours of beam time for one sample: 0.5 h with the 30 mm pinhole in natural mode, longer in proportion to the
    neutrons lost (PINHOLE_FLUX, measured on the twin; WFM: 7 % of the natural mode)."""
    return ODIN_GAME_BASE_H / PINHOLE_FLUX[D] / (ODIN_WFM_SHARE if mode == "wfm" else 1.0)


def _odin_game_ok(D, mode, detail, need):
    return ODIN_GAME_BLUR[D] <= detail and (need != "strain" or mode == "wfm")


def odin_game_plan():
    """The best plan: for each sample, the fastest setting that answers."""
    best = []
    for _, _, detail, need in ODIN_GAME_QUEUE:
        ok = [(D, m) for D in ODIN_GAME_PINHOLES for m in ("natural", "wfm") if _odin_game_ok(D, m, detail, need)]
        best.append(min(ok, key=lambda s: odin_game_hours(*s)))
    return best, sum(odin_game_hours(*s) for s in best)


def odin_game(q=None):
    """The game at the end of the introduction to ODIN: two shifts of beam time (16 h), six samples in the queue. For
    each, the student chooses the pinhole and the chopper mode; a sample counts (100 points) when the blur is not
    larger than the details to see and the chopper mode knows the wavelength well enough (strain: WFM only). Its time
    is taken from the budget; with no time left, the next samples are not measured. +10 points per full hour left.
    The score goes to the questions of the page (q)."""
    state = dict(k=0, left=ODIN_GAME_BUDGET, score=0, log=[])
    item = q._new("game", "Game: two shifts on ODIN, six samples (score)") if q is not None else None
    card = w.HTML()
    pin = w.ToggleButtons(options=[(f"{D * 1000:.0f} mm", D) for D in ODIN_GAME_PINHOLES], value=0.03,
                          style={"button_width": "80px"})
    mode = w.ToggleButtons(options=[("natural", "natural"), ("WFM", "wfm")], value="natural",
                           style={"button_width": "110px"})
    cost = w.HTML()
    go = w.Button(description="Measure this sample", icon="play", button_style="primary", layout=w.Layout(width="auto"))
    again = w.Button(description="Play again", icon="refresh", layout=w.Layout(width="auto", display="none"))
    out = w.HTML()
    cell = "padding:2px 10px;border-top:1px solid #E6E9E2"
    table = (f"<table style='border-collapse:collapse;margin:4px 0'><tr><th style='{cell};text-align:left'>pinhole</th>"
             + "".join(f"<td style='{cell}'>{D * 1000:.0f} mm</td>" for D in ODIN_GAME_PINHOLES)
             + f"</tr><tr><th style='{cell};text-align:left'>blur of the picture</th>"
             + "".join(f"<td style='{cell}'>{ODIN_GAME_BLUR[D]:.0f} µm</td>" for D in ODIN_GAME_PINHOLES)
             + "</tr></table>")

    def bar():
        pct = max(0, min(100, 100 * state["left"] / ODIN_GAME_BUDGET))
        return (f"<div style='margin:6px 0'><b>Beam time left: {state['left']:.1f} h</b> of {ODIN_GAME_BUDGET:g} h · "
                f"<b>score {state['score']}</b><div style='height:10px;background:#E6E9E2;border-radius:5px;"
                f"margin-top:4px'><div style='height:10px;width:{pct:.0f}%;background:#2FB862;border-radius:5px'>"
                f"</div></div></div>")

    def show_cost(_=None):
        cost.value = f"This setting takes <b>{odin_game_hours(pin.value, mode.value):.2f} h</b> for this sample."

    def show():
        k = state["k"]
        if k >= len(ODIN_GAME_QUEUE):
            return finish()
        who, what, _, _ = ODIN_GAME_QUEUE[k]
        card.value = (bar() + f"<div class='twq-q'>Sample {k + 1} of {len(ODIN_GAME_QUEUE)}</div>"
                      f"<p><b>{who}</b> asks: {what}</p>{table}")
        show_cost()

    def label(D, m):
        return f"{D * 1000:.0f} mm pinhole in {'WFM' if m == 'wfm' else 'natural'} mode"

    def choose(_):
        k = state["k"]
        who, what, detail, need = ODIN_GAME_QUEUE[k]
        D, m = pin.value, mode.value
        hours = odin_game_hours(D, m)
        bestD, bestm = odin_game_plan()[0][k]
        blur = ODIN_GAME_BLUR[D]
        if hours > state["left"] + 1e-9:
            pts, msg = 0, (f"<b>Not enough beam time</b> for {hours:.1f} h ({state['left']:.1f} h left): this sample "
                           f"is not measured. Keep the slow settings for the samples that need them.")
        else:
            state["left"] -= hours
            if _odin_game_ok(D, m, detail, need):
                pts = 100
                msg = (f"<b>+100</b> ({hours:.2f} h): blur {blur:.0f} µm, not larger than the {detail / 1000:g} mm "
                       f"details" + (", and the WFM mode knows the wavelength to 0.2-0.8 %: the 0.1 % shift of the "
                                     "edge is measured" if need == "strain" else
                                     ", and the Timepix3 camera sorts the neutrons by wavelength: the edges are seen"
                                     if need == "edges" else "") + ".")
                if (D, m) != (bestD, bestm):
                    msg += (f" But the {label(bestD, bestm)} also answers, in {odin_game_hours(bestD, bestm):.2f} h: a "
                            f"sharper picture or a finer wavelength than needed only costs neutrons.")
            else:
                pts = 0
                why = (f"the picture is blurred over {blur:.0f} µm, more than the {detail / 1000:g} mm details: they "
                       f"melt together" if blur > detail else
                       "the natural mode knows the wavelength to about 5 %: fifty times too coarse for a 0.1 % shift")
                msg = (f"<b>0 points</b>: {why}. The time is spent all the same ({hours:.2f} h). The setting that "
                       f"answers fastest: the {label(bestD, bestm)}.")
        state["score"] += pts
        state["log"].append(f"{k + 1}:{D * 1000:.0f}{m[0]}")
        out.value = f"<div class='twq-fb twq-{'ok' if pts else 'no'}'>{msg}</div>"
        state["k"] += 1
        show()

    def finish():
        bonus = 10 * int(state["left"] + 1e-9)
        state["score"] += bonus
        plan, hours = odin_game_plan()
        top = 100 * len(ODIN_GAME_QUEUE) + 10 * int(ODIN_GAME_BUDGET - hours + 1e-9)
        card.value = (bar() + f"<div class='twq-q'>End of the beam time</div><p><b>Your score: {state['score']}</b> "
                      f"(of {top} at best), including {bonus} points for the {int(state['left'] + 1e-9)} full hours "
                      f"left. The best plan ({hours:.1f} h): the 40 mm pinhole in natural mode wherever the details are "
                      f"0.25 mm or more (fuel cell, meteorite, anode), 20 mm for the 0.2 mm lithium layer, 10 mm for the "
                      f"0.16 mm crack, and the WFM mode only for the strain of the bolt, with the 40 mm pinhole (WFM is "
                      f"slow enough already). Every step toward a sharper picture or a finer wavelength costs neutrons: "
                      f"take the fastest setting that answers the question.</p>")
        go.disabled = True
        again.layout.display = ""
        if item is not None:
            q._record(item, f"{state['score']} ({' '.join(state['log'])})", state["score"] >= top - 20)

    def restart(_):
        state.update(k=0, left=ODIN_GAME_BUDGET, score=0, log=[])
        go.disabled = False
        again.layout.display = "none"
        out.value = ""
        show()

    pin.observe(show_cost, names="value")
    mode.observe(show_cost, names="value")
    go.on_click(choose)
    again.on_click(restart)
    show()
    rows = [w.HBox([w.HTML("<b>pinhole D</b>", layout=w.Layout(width="140px")), pin]),
            w.HBox([w.HTML("<b>chopper mode</b>", layout=w.Layout(width="140px")), mode])]
    display(w.VBox([card, *rows, cost, go, out, again]).add_class("twq"))


# ------------------------------------------------------------------------------------------------- the instrument in 3D
def beamline_3d(instrument, view=None):
    """The instrument in 3D, to turn with the mouse (beamline3d.js, her request of 2026-12-11): the geometry of the
    official McStas model (gen_beamline3d.py -> <instrument>/beamline3d.json), the neutrons of each pulse flying at the
    speed of their wavelength, every part explained when clicked. view: the view to start from (a name of
    beamline3d.js VIEWS, e.g. "Choppers", "Detector tank")."""
    import json
    import pathlib
    import anywidget
    import traitlets
    here = pathlib.Path(__file__).resolve().parent

    class Beamline3D(anywidget.AnyWidget):
        _esm = here / "beamline3d.js"
        ctx = traitlets.Dict().tag(sync=True)

    geo = json.loads((here / instrument / "beamline3d.json").read_text())
    display(Beamline3D(ctx=dict(geo=geo, view=view or "Whole instrument")))


# --------------------------------------------------------------------------------------------- the figures made live
# (her request of 2026-12-11: the figures of the introductions that teach a relation become pictures to try). The data
# that needs NCrystal, the LoKI geometry or the recorded beams: gen_intro_widget_data.py -> <instrument>/intro_data.json
_DATA = {}


def _data(instrument):
    if instrument not in _DATA:
        import json
        import os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), instrument, "intro_data.json"),
                  encoding="utf-8") as f:
            _DATA[instrument] = json.load(f)
    return _DATA[instrument]


def _clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# the materials of contrast_xray_neutron.png: (name, Σ X-rays 100 keV, Σ neutrons 1.8 Å) [cm⁻¹]
CONTRAST = (("water", 0.171, 3.62), ("aluminum", 0.460, 0.101), ("silicon", 0.428, 0.111),
            ("iron", 2.93, 1.20), ("copper", 4.11, 0.93), ("lead", 63.0, 0.354))


def odin_contrast():
    """A material and a thickness: the X-ray picture and the neutron picture of the slab, and T = exp(−Σ x)."""
    mat = w.ToggleButtons(options=[c[0] for c in CONTRAST], value="water", description="material")
    x = w.FloatSlider(value=1.0, min=0.1, max=5.0, step=0.1, description="thickness x (cm)", readout_format=".1f",
                      continuous_update=True)

    def draw():
        _, sx, sn = next(c for c in CONTRAST if c[0] == mat.value)
        Tx, Tn = np.exp(-sx * x.value), np.exp(-sn * x.value)
        fig = plt.figure(figsize=(8.2, 3.1))
        for k, (T, title, col) in enumerate(((Tx, "X-ray picture (100 keV)", "#566057"),
                                             (Tn, "neutron picture (1.8 Å)", GREEN))):
            ax = fig.add_axes([0.01 + 0.215 * k, 0.12, 0.2, 0.72])
            img = np.ones((60, 60))
            img[15:45, 15:45] = T
            ax.imshow(img, cmap="gray", vmin=0, vmax=1)
            ax.text(30, 30, f"T = {100 * T:.0f} %" if T >= 0.01 else "T < 1 %", ha="center", va="center",
                    fontsize=10.5, fontweight="bold", color="white" if T < 0.5 else INK)
            ax.set_title(title, fontsize=10, color=col)
            ax.set_xticks([]); ax.set_yticks([])
        ax = fig.add_axes([0.52, 0.17, 0.45, 0.7])
        xs = np.linspace(0, 5, 200)
        ax.plot(xs, np.exp(-sx * xs), color=GREY, lw=2, label=f"X-rays: Σ = {sx:g} cm⁻¹")
        ax.plot(xs, np.exp(-sn * xs), color=GREEN, lw=2, label=f"neutrons: Σ = {sn:g} cm⁻¹")
        ax.plot([x.value] * 2, [Tx, Tn], "o", color=ORANGE, ms=7, zorder=4)
        ax.axvline(x.value, color=ORANGE, lw=0.8, ls=":")
        ax.set(xlabel="thickness x (cm)", ylabel="transmission T = e^(−Σx)", xlim=(0, 5), ylim=(0, 1.05))
        ax.legend(frameon=False, fontsize=8.5, loc="upper right")
        ax.set_title(mat.value, fontsize=10.5, color=INK)
        _clean(ax)
        better = "neutrons" if Tn > Tx else "X-rays"
        return fig, (f"<b>{x.value:.1f} cm of {mat.value}</b>: X-rays T = e<sup>−{sx:g}×{x.value:.1f}</sup> = "
                     f"<b>{100 * Tx:.3g} %</b>, neutrons T = e<sup>−{sn:g}×{x.value:.1f}</sup> = <b>{100 * Tn:.3g} %</b>. "
                     f"The {better} go through it better. Doubling the thickness squares T (e<sup>−2Σx</sup> = "
                     "(e<sup>−Σx</sup>)²).")

    _show([mat, x], draw, min_lines=2)


def odin_screen():
    """The thickness of the scintillator screen and the wavelength: the share of neutrons stopped, the blur of the
    light, and a test pattern seen through the screen. Model of the twin's standard screen (200 µm: ε = 1 − e^(−λ/8 Å),
    blur 0.1 mm), scaled with the thickness t: ε = 1 − e^(−(λ/8 Å)(t/200 µm)), blur ≈ t/2."""
    from scipy.ndimage import gaussian_filter
    t = w.FloatSlider(value=200, min=10, max=300, step=10, description="screen thickness t (µm)", readout_format=".0f",
                      continuous_update=True)
    lam = w.FloatSlider(value=4.0, min=1.0, max=10.0, step=0.5, description="wavelength λ (Å)", readout_format=".1f",
                        continuous_update=True)
    n, size = 140, 1.4                                    # the test pattern: 1.4 mm, 10 µm pixels
    xs = (np.arange(n) + 0.5) * size / n
    pat = np.zeros((n, n))
    x0 = 0.05
    for wd in (0.15, 0.1, 0.05, 0.03):                    # bars of 150, 100, 50, 30 µm, two of each
        for _ in range(2):
            pat[:, (xs >= x0) & (xs < x0 + wd)] = 1
            x0 += 2 * wd
    pat[:int(n * 0.18)] = 0

    def draw():
        eps = 1 - np.exp(-(lam.value / 8) * (t.value / 200))
        blur = t.value / 2 / 1000                            # mm (FWHM)
        rng = np.random.default_rng(4)
        fig = plt.figure(figsize=(8.2, 3.2))
        ax = fig.add_axes([0.02, 0.08, 0.42, 0.8])
        th = t.value / 300 * 1.2                             # the screen drawn (300 µm: 1.2 units)
        ax.add_patch(Rectangle((0, -1.5), th, 3.0, color="#BFE5D1", ec=GREEN))
        mu = (lam.value / 8) / 200 * 300 / 1.2               # absorptions per unit drawn
        for y in np.linspace(-1.2, 1.2, 7):
            d = rng.exponential(1 / mu)
            if d < th:
                ax.annotate("", (d, y), (-0.8, y), arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=1.1))
                ax.plot(d, y, "*", color="#F2B544", mec=ORANGE, ms=10, zorder=5)
                sp = (th - d) * 0.45 + 0.02
                ax.fill([d, th, th], [y, y - sp, y + sp], color="#F2B544", alpha=0.45, lw=0)
                ax.plot([th, th], [y - sp, y + sp], color=ORANGE, lw=3)
            else:
                ax.annotate("", (th + 0.9, y), (-0.8, y), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1, ls="--"))
        ax.text(-0.8, 1.75, "neutrons", color=GREEN, fontsize=9.5)
        ax.text(th + 0.1, -1.75, "gray: crossed the screen, not counted", color=GREY, fontsize=8.5, va="top")
        ax.set_xlim(-0.9, 2.3); ax.set_ylim(-2.1, 2.1); ax.axis("off")
        ax.set_title(f"Screen of {t.value:.0f} µm, seen from the side", fontsize=10, color=INK)
        b = fig.add_axes([0.52, 0.08, 0.44, 0.8])
        img = gaussian_filter(pat, blur / 2.355 / (size / n))
        counts = 60 * eps / (1 - np.exp(-0.5))             # neutrons per pixel: 60 for the standard screen at 4 Å
        img = rng.poisson(np.maximum(img, 0.05) * counts) / counts
        b.imshow(img, cmap="gray", vmin=0, vmax=1.2, extent=(0, size, 0, size), origin="lower")
        b.set_title("A test pattern (bars of 150, 100, 50, 30 µm)", fontsize=10, color=INK)
        b.set_xlabel("mm"); b.set_yticks([])
        sharp = [wd for wd in (0.15, 0.1, 0.05, 0.03) if wd * 1000 > 1.2 * blur * 1000]
        return fig, (f"Screen of <b>{t.value:.0f} µm</b>, neutrons of <b>{lam.value:.1f} Å</b>: it stops "
                     f"<b>{100 * eps:.0f} %</b> of them, and its light spreads over about <b>{blur * 1000:.0f} µm</b>. "
                     + (f"Bars of {', '.join(f'{1000 * x:.0f}' for x in sharp)} µm stay apart; " if sharp else
                        "No bar stays sharp; ")
                     + "the fewer neutrons stopped, the noisier the picture. <i>A simple model, scaled on the "
                     "standard screen of the twin (200 µm: blur 0.1 mm, ε = 1 − e<sup>−λ/8 Å</sup>).</i>")

    _show([t, lam], draw, min_lines=3)


_FIELDS = {}


def odin_lens_field():
    """The two lenses on the made-up rock of odin_fields.png: the full field (10 cm, 0.78 mm pixels) or the zoom
    (14 mm, 0.11 mm pixels), whose square the stage moves over the rock."""
    import gen_intro_figures as G
    from scipy.ndimage import gaussian_filter
    lens = w.ToggleButtons(options=[("full field (10 cm)", "full"), ("zoom (14 mm)", "zoom")], value="zoom",
                           description="lens")
    zx = w.FloatSlider(value=3.0, min=-50.0, max=35.9, step=1.0, description="zoom square: x (mm)",
                       readout_format=".0f", continuous_update=False)
    zy = w.FloatSlider(value=-1.0, min=-50.0, max=35.9, step=1.0, description="zoom square: y (mm)",
                       readout_format=".0f", continuous_update=False)
    zs = 14.1

    def picture(x0, y0, size, sub, counts, seed):
        n = 128 * sub
        T = G._rock(x0, y0, size, n)
        T = gaussian_filter(T, 0.2 / 2.355 / (size / n)).reshape(128, sub, 128, sub).mean(axis=(1, 3))
        return np.random.default_rng(seed).poisson(T * counts) / counts

    if "truth" not in _FIELDS:
        _FIELDS["truth"] = G._rock(-50, -50, 100, 700)
        _FIELDS["full"] = picture(-50, -50, 100, 16, 400 * (100 / zs) ** 2, 5)

    def draw():
        full = lens.value == "full"
        for c in (zx, zy):
            c._tw_row.layout.display = "none" if full else ""
        fig = plt.figure(figsize=(8.2, 3.5))
        a = fig.add_axes([0.01, 0.04, 0.46, 0.84])
        a.imshow(_FIELDS["truth"], cmap="gray", vmin=0.1, vmax=1.1, origin="lower", extent=(-50, 50, -50, 50))
        a.add_patch(Rectangle((-50, -50), 100, 100, fill=False, ec=BLUE, lw=3 if full else 1))
        if not full:
            a.add_patch(Rectangle((zx.value, zy.value), zs, zs, fill=False, ec=ORANGE, lw=2.5))
        a.set_title("The rock in the beam", fontsize=10, color=INK)
        b = fig.add_axes([0.52, 0.04, 0.46, 0.84])
        if full:
            b.imshow(_FIELDS["full"], cmap="gray", vmin=0.1, vmax=1.1, origin="lower", extent=(-50, 50, -50, 50),
                     interpolation="nearest")
            b.set_title("Full field: 128 pixels of 0.78 mm", fontsize=10, color=BLUE)
        else:
            key = (zx.value, zy.value)
            if key not in _FIELDS:
                _FIELDS[key] = picture(zx.value, zy.value, zs, 8, 400, 6)
            b.imshow(_FIELDS[key], cmap="gray", vmin=0.1, vmax=1.1, origin="lower", extent=(0, zs, 0, zs),
                     interpolation="nearest")
            b.set_title("Zoom: 128 pixels of 0.11 mm", fontsize=10, color=ORANGE)
        for ax in (a, b):
            ax.set_xticks([]); ax.set_yticks([])
        sc = 10.0 if full else 2.0
        x1, y1 = b.get_xlim()[1], b.get_ylim()[0]
        m = 100 if full else zs
        b.plot([x1 - 0.05 * m - sc, x1 - 0.05 * m], [y1 + 0.05 * m] * 2, color="white", lw=3)
        b.text(x1 - 0.05 * m - sc / 2, y1 + 0.08 * m, f"{sc:g} mm", color="white", ha="center", fontsize=9,
               fontweight="bold")
        if full:
            return fig, ("<b>Full field</b>: the whole rock in one picture, with its large inclusions; the grains "
                         "(0.2–0.7 mm) and the crack (0.1 mm) are smaller than a pixel (0.78 mm): they melt into the gray.")
        return fig, (f"<b>Zoom</b> on the square at x = {zx.value:.0f} mm, y = {zy.value:.0f} mm (orange): pixels 7 times "
                     "finer, the grains and, near the center of the rock, the crack. Move the square: the stage moves "
                     "the rock under the camera. Covering the whole rock takes 6 × 4 pictures.")

    _show([lens, zx, zy], draw, min_lines=2)


def odin_bragg_edge():
    """A wavelength and a family of planes of α-iron: Bragg's law λ = 2d sin θ (the angle, or no reflection beyond 2d),
    and the transmission of 1 cm of iron (NCrystal) with the edges at 2d."""
    D = _data("odin")["iron"]
    L, T, fams = np.array(D["lam"]), np.array(D["T"]), D["families"][:3]
    lam = w.FloatSlider(value=3.0, min=1.0, max=6.0, step=0.05, description="wavelength λ (Å)", readout_format=".2f",
                        continuous_update=True)
    fam = w.ToggleButtons(options=[(f"({f['hkl']}) d = {f['d']:.2f} Å", k) for k, f in enumerate(fams)], value=0,
                          description="family of planes")
    cols = (RED, BLUE, ORANGE)

    def draw():
        f = fams[fam.value]
        d, l = f["d"], lam.value
        fig, (ax, b) = plt.subplots(1, 2, figsize=(8.2, 3.3), gridspec_kw=dict(width_ratios=[1, 1.3]))
        sp = 0.45 * d / 2.03 + 0.25
        for y in (0, -sp, -2 * sp):
            ax.plot([-2, 2], [y, y], color=GREY, lw=1.5)
            ax.plot(np.linspace(-1.8, 1.8, 7), np.full(7, y), "o", color=INK, ms=4)
        ax.annotate("", (2.15, -sp), (2.15, 0), arrowprops=dict(arrowstyle="<->", color=INK))
        ax.text(2.25, -sp / 2, "d", fontsize=12, fontweight="bold", va="center", color=INK)
        if l <= 2 * d:
            th = np.arcsin(l / (2 * d))
            x0, y0 = -1.7 * np.cos(th), 1.7 * np.sin(th)
            ax.annotate("", (0, 0.02), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=2))
            ax.annotate("", (-x0 if th < 1.5 else 0.1, y0), (0, 0.02),
                        arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=2, ls="--"))
            ax.text(0, 1.95, f"θ = {np.degrees(th):.0f}°: reflected", ha="center", fontsize=10, color=GREEN)
        else:
            ax.annotate("", (1.1, -2 * sp - 0.6), (-1.1, 1.6), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=2))
            ax.text(0, 1.95, "λ > 2d: no angle works,\nthe neutron goes on", ha="center", fontsize=10, color=RED)
        ax.set_xlim(-2.2, 2.6); ax.set_ylim(-2 * sp - 0.8, 2.5); ax.axis("off")
        ax.set_title(f"planes ({f['hkl']}), λ = {l:.2f} Å", fontsize=10, color=INK)
        b.plot(L, T, color=GREEN, lw=1.8)
        for k, g in enumerate(fams):
            b.axvline(2 * g["d"], color=cols[k], lw=2 if k == fam.value else 0.8, ls="--",
                      alpha=1 if k == fam.value else 0.5)
            b.text(2 * g["d"], 0.83, f"({g['hkl']})", color=cols[k], ha="center", fontsize=8.5)
        Tl = float(np.interp(l, L, T))
        b.plot(l, Tl, "o", color=ORANGE, ms=8, zorder=4)
        b.set(xlabel="wavelength λ (Å)", ylabel="transmission of 1 cm of iron", xlim=(1, 6), ylim=(0, 0.9))
        b.set_title("edges at λ = 2d (NCrystal)", fontsize=10, color=INK)
        _clean(b)
        fig.tight_layout()
        still = [g["hkl"] for g in D["families"] if 2 * g["d"] >= l]
        return fig, (f"λ = <b>{l:.2f} Å</b>, planes ({f['hkl']}), 2d = <b>{2 * d:.2f} Å</b>: "
                     + (f"reflected at θ = arcsin(λ / 2d) = <b>{np.degrees(np.arcsin(l / (2 * d))):.1f}°</b>. "
                        if l <= 2 * d else "<b>no reflection</b> (sin θ would be above 1). ")
                     + f"Transmission of 1 cm of iron: <b>{100 * Tl:.0f} %</b>. "
                     + (f"Families that can still reflect at this λ: {', '.join('(' + h + ')' for h in still)}."
                        if still else "No family can reflect any more: beyond the last edge, the iron is clear."))

    _show([lam, fam], draw, min_lines=3)


# --------------------------------------------------------------------------------------------- LoKI
LOKI_BANK_COL = {"front": BLUE, "middle": ORANGE, "rear": GREEN}
LOKI_BANK_FILL = {"front": "#A9BCE3", "middle": "#EFC28F", "rear": "#9CCDB3"}


def loki_banks_q():
    """A bank and a wavelength: the bank lit in the view from the sample (official geometry), and the Q it sees."""
    D = _data("loki")
    bank = w.ToggleButtons(options=[("front", 0), ("middle", 1), ("rear at 5 m", 2), ("rear at 10 m", 3)], value=2,
                           description="bank")
    lam = w.FloatSlider(value=6.0, min=3.0, max=11.5, step=0.5, description="wavelength λ (Å)", readout_format=".1f",
                        continuous_update=True)

    def draw():
        c = D["cover"][bank.value]
        rear = 10 if bank.value == 3 else 5
        fig, (ax, b) = plt.subplots(1, 2, figsize=(8.2, 3.6), gridspec_kw=dict(width_ratios=[1, 1.15]))
        for p in D["panels"]:
            if p["bank"] == "rear" and p["rear"] != rear:
                continue
            on = p["bank"] == c["bank"]
            # (far first: a closer bank hides what is behind it, as from the sample)
            ax.fill(p["x"], p["y"], color=LOKI_BANK_FILL[p["bank"]] if on else "#E4E7E1", ec=INK if on else "#B9BEB5",
                    lw=0.8)
        bs = np.degrees(np.arctan(D["beamstop_m"] / 2 / rear))
        ax.add_patch(Rectangle((-bs, -bs), 2 * bs, 2 * bs, color="k", zorder=4))
        lim = min(52, 1.15 * c["a1"])
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect("equal")
        ax.set_xlabel("angle left/right (degrees)"); ax.set_ylabel("angle down/up (degrees)")
        ax.set_title(f"seen from the sample: {c['name']}", fontsize=10, color=INK)
        k = 4 * np.pi / lam.value
        for i, r in enumerate(D["cover"]):
            q0, q1 = k * np.sin(np.radians(r["a0"]) / 2), k * np.sin(np.radians(r["a1"]) / 2)
            on = i == bank.value
            b.barh(i, q1 - q0, left=q0, height=0.55, color=LOKI_BANK_COL[r["bank"]], alpha=0.9 if on else 0.25)
            if on:
                b.text(q1 * 1.15, i, f"{q0:.4f} to\n{q1:.3f} Å⁻¹", va="center", fontsize=8.5, color=INK)
        b.set_yticks(range(4)); b.set_yticklabels(["front", "middle", "rear 5 m", "rear 10 m"])
        b.set_xscale("log"); b.set_xlim(1e-3, 30)
        b.set_xlabel(f"Q seen at λ = {lam.value:.1f} Å (Å⁻¹, log)")
        b.set_title("the Q each bank sees", fontsize=10, color=INK)
        _clean(b)
        fig.tight_layout()
        q0, q1 = k * np.sin(np.radians(c["a0"]) / 2), k * np.sin(np.radians(c["a1"]) / 2)
        return fig, (f"The <b>{c['name']}</b> sees the angles 2θ = {c['a0']:.2f}° to {c['a1']:.1f}° (the parts not "
                     f"hidden by a closer bank or the beam stop). At λ = {lam.value:.1f} Å: Q = 4π sin θ / λ = "
                     f"<b>{q0:.4f} to {q1:.3f} Å⁻¹</b>, sizes d = 2π / Q from <b>{2 * np.pi / q1 / 10:.1f} to "
                     f"{2 * np.pi / q0 / 10:.0f} nm</b>. A longer λ moves every bank to smaller Q.")

    _show([bank, lam], draw, min_lines=3)


LOKI_SAMPLE_Z = 23.52          # m, source to sample
LOKI_TAU_MS = 2.86


def loki_tof_band():
    """Distance against time on LoKI: the rear bank at 5 or 10 m and the longest wavelength of the band (from 3 Å):
    does the slowest neutron of a pulse arrive before the fastest of the next one?"""
    det = w.ToggleButtons(options=[("5 m", 5.0), ("10 m", 10.0)], value=5.0, description="rear bank")
    lmax = w.FloatSlider(value=11.5, min=6.0, max=15.0, step=0.5, description="longest wavelength (Å)",
                         readout_format=".1f", continuous_update=True)

    def draw():
        L = LOKI_SAMPLE_Z + det.value
        fig, ax = plt.subplots(figsize=(8.2, 3.3))
        for k in range(2):
            ax.add_patch(Rectangle((k * PERIOD_MS, -1.2), LOKI_TAU_MS, 1.2, color=RED if k == 0 else "#D9A7A0"))
            ax.text(k * PERIOD_MS + 1.4, -2.3, f"pulse {k + 1}", ha="center", va="top", fontsize=9, color=INK)
        ts = [l * L / H_OVER_M * 1e3 for l in (3.0, lmax.value)]
        for l, t, c in ((3.0, ts[0], "#7A3FB0"), (lmax.value, ts[1], RED)):
            ax.plot([0, t], [0, L], color=c, lw=2)
            ax.text(t, L + 0.8, f"{l:g} Å\n{t:.0f} ms", ha="center", va="bottom", fontsize=9, color=c)
        t2 = PERIOD_MS + ts[0]
        ax.plot([PERIOD_MS, t2], [0, L], color="#7A3FB0", lw=1.6, ls="--")
        ax.text(t2 + 1.5, L - 1.5, f"3 Å of pulse 2: {t2:.0f} ms", ha="left", va="top", fontsize=9, color="#7A3FB0")
        ok = ts[1] < t2
        ax.fill_between(ts, L - 0.5, L + 0.5, color=GREEN if ok else RED, alpha=0.35, lw=0)
        ax.axhline(L, color=INK, lw=1)
        ax.text(198, L + 0.4, "rear bank", fontsize=9, color=INK, va="bottom", ha="right")
        ax.set(xlim=(-3, 200), ylim=(-6, 42), xlabel="time (ms)", ylabel="distance from the source (m)")
        _clean(ax)
        fig.tight_layout()
        best = 3.0 + PERIOD_MS / 1e3 * H_OVER_M / L
        return fig, (f"Rear bank at {det.value:g} m: {L:.1f} m from the source. The band 3–{lmax.value:.1f} Å arrives "
                     f"from {ts[0]:.0f} to {ts[1]:.0f} ms; the fastest neutrons of pulse 2 at {t2:.0f} ms: "
                     + ("<b>all of pulse 1 arrives first</b>." if ok else "<b>they mix</b>: a time no longer says one λ.")
                     + f" The longest wavelength that fits: 3 Å + 71.4 ms × 3956 / {L:.1f} m = <b>{best:.1f} Å</b>.")

    _show([det, lmax], draw, min_lines=3)


def loki_beam_stop():
    """The direct beam on the rear bank (recorded beams of the twin) for a collimation and a distance, and the 7 cm
    beam stop that must hide it."""
    D = _data("loki")
    col = w.ToggleButtons(options=["3 m", "5 m", "8 m"], value="3 m", description="collimation")
    det = w.ToggleButtons(options=[("5 m", 5.0), ("10 m", 10.0)], value=5.0, description="rear bank")
    E, half = D["beam_extent_mm"], D["beamstop_m"] * 500

    def draw():
        H = np.array(D["beams"][f"{col.value}|{det.value:g}"])
        n = H.shape[0]
        c = (np.arange(n) + 0.5) / n * 2 * E - E
        inside = (np.abs(c)[None, :] <= half) & (np.abs(c)[:, None] <= half)
        out = 100 * H[~inside].sum() / H.sum()
        fig, (ax, b) = plt.subplots(1, 2, figsize=(8.2, 3.3), gridspec_kw=dict(width_ratios=[1, 1.25]))
        ax.imshow(H, origin="lower", extent=(-E, E, -E, E), cmap="Greens", vmin=0, vmax=1.1)
        ax.add_patch(Rectangle((-half, -half), 2 * half, 2 * half, fill=False, ec=INK, lw=1.5, ls="--"))
        ax.text(0, half + 3, "beam stop", ha="center", va="bottom", fontsize=9, color=INK)
        ax.set(xlabel="horizontal (mm)", ylabel="vertical (mm)")
        ax.set_title(f"direct beam on the rear bank at {det.value:g} m", fontsize=10, color=INK)
        prof = H.sum(axis=0)
        b.plot(c, prof / prof.max(), color=GREEN, lw=2)
        b.axvspan(-half, half, color="k", alpha=0.12, lw=0)
        b.set(xlim=(-E, E), ylim=(0, 1.15), xlabel="horizontal position (mm)", ylabel="direct beam (scaled to 1)")
        b.set_title(f"collimation {col.value}: the profile", fontsize=10, color=INK)
        _clean(b)
        fig.tight_layout()
        return fig, (f"Collimation <b>{col.value}</b>, rear bank at <b>{det.value:g} m</b>: the direct beam is "
                     + ("<b>all behind the 7 cm beam stop</b>" if out < 0.5 else f"<b>{out:.1f} %</b> outside the beam stop")
                     + ". A shorter collimation lets through a more divergent beam, which spreads more on its way to "
                     "a farther bank: that is why the 10 m position goes with the 8 m collimation.")

    _show([col, det], draw, min_lines=3)
