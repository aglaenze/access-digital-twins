"""The control room of ODIN's imaging station (her request of 2026-12-09: "much more sophisticated"): an animated
beamline seen from above, the controls, dial gauges of the image being set, and the screen of the camera where the
image fills during the count. The front end is odin_console.js (anywidget); the gauges are computed there at once,
with the rules of plan() below; Python counts the images and sends the frames.

    import odin_console
    odin_console.console(odin, sample, ctx, state=..., save=..., after_count=..., nicos=False)

The title of each file is set by the instrument from the settings (titleOf in the JS, title_of here), never typed.
The dead times between two images come from dead_times.yml (dead_time_s): estimates, to be replaced by real data.
"""
import base64
import os
import pathlib

import numpy as np

try:
    import anywidget
    import traitlets
except ImportError:                  # (the environments of the twins have it: container/environment-*.yml)
    anywidget = None

HERE = pathlib.Path(__file__).parent


def _fmt_t(s):
    if s < 120:
        return f"{s:.0f} s"
    m, r = divmod(int(round(s)), 60)
    return f"{m} min {r} s" if r else f"{m} min"


def kind_of(s):
    return "dark" if s["shutter"] == "closed" else ("open beam" if s["place"] != "in" else "meteorite")


def title_of(s):
    """The title the instrument writes in the file (the same as titleOf of odin_console.js)."""
    k = kind_of(s)
    return (f"{k}, {s['px']} px, pinhole {round(1000 * s['D'])} mm, l {s['l_mm']:g} mm, {_fmt_t(s['t'])}"
            + (f", {s['rot']}°" if k == "meteorite" else ""))


# ------------------------------------------------------------------ dead times (dead_times.yml)
def dead_times():
    import yaml
    with open(HERE / "dead_times.yml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def dead_time_s(a, b, p=None):
    """The time between two images of settings a and b (dicts: shutter, place, rot, D, l_mm, px), from the moves
    needed and the speeds of dead_times.yml; a None: the first image (its overhead only)."""
    p = p or dead_times()
    if a is None:
        return float(p["overhead_s"])
    moves = []
    if a["shutter"] != b["shutter"]:
        moves.append(p["shutter_s"])
    if a["place"] != b["place"]:
        moves.append(p["stage_x_out_mm"] / p["stage_x_mm_per_s"])
    if a["rot"] != b["rot"]:
        moves.append(abs(a["rot"] - b["rot"]) / p["rotation_deg_per_s"])
    if abs(a["D"] - b["D"]) > 1e-9:
        moves.append(p["pinhole_s"])
    if a["l_mm"] != b["l_mm"]:
        moves.append(abs(a["l_mm"] - b["l_mm"]) / p["detector_mm_per_s"])
    if a["px"] != b["px"]:
        moves.append(p["camera_s"])
    move = (max(moves) if p.get("parallel", True) else sum(moves)) if moves else 0.0
    return float(p["overhead_s"] + move)


def settings_of_row(r):
    """The settings of a recorded image (a row of odin_reduction.measurements)."""
    return dict(shutter="closed" if r["kind"] == "dark" else "open", place="out" if r["kind"] == "open beam" else "in",
                rot=int(round(r.get("stage_rot_deg") or 0)), D=float(r.get("pinhole_m") or 0),
                l_mm=round(1000 * float(r.get("detector_distance_m") or 0), 3), px=int(r["pixels"]))


def time_account(rows):
    """(exposures s, dead s, total s) of images taken in this order."""
    p = dead_times()
    expo = sum(r["t_s"] for r in rows)
    dead, prev = 0.0, None
    for r in rows:
        s = settings_of_row(r)
        dead += dead_time_s(prev, s, p)
        prev = s
    return expo, dead, expo + dead


# ------------------------------------------------------------------ the widget
if anywidget is not None:
    class Console(anywidget.AnyWidget):
        _esm = HERE / "odin_console.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        settings = traitlets.Dict().tag(sync=True)
        nicos = traitlets.Bool(False).tag(sync=True)
        count_request = traitlets.Int(0).tag(sync=True)
        busy = traitlets.Bool(False).tag(sync=True)
        progress = traitlets.Float(0.0).tag(sync=True)
        frame = traitlets.Dict().tag(sync=True)
        status = traitlets.Unicode("").tag(sync=True)
        used = traitlets.Unicode("").tag(sync=True)


    class TExplorer(anywidget.AnyWidget):
        """The transmission with a draggable zoom box and a probe (odin_texplorer.js)."""
        _esm = HERE / "odin_texplorer.js"
        _css = HERE / "odin_console.css"
        data = traitlets.Dict().tag(sync=True)
        probe = traitlets.Dict().tag(sync=True)
        grain_mm = traitlets.Float(0.15).tag(sync=True)
        smooth_mm = traitlets.Float(0.035).tag(sync=True)


    class ShadowGame(anywidget.AnyWidget):
        """Where are the grains? (odin_shadow.js)."""
        _esm = HERE / "odin_shadow.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        grains = traitlets.List().tag(sync=True)
        theta = traitlets.Int(0).tag(sync=True)
        revealed = traitlets.Bool(False).tag(sync=True)
        hidden = traitlets.List().tag(sync=True)


    class BackProjection(anywidget.AnyWidget):
        """Rebuild the slice yourself (odin_backproj.js)."""
        _esm = HERE / "odin_backproj.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        step = traitlets.Int(0).tag(sync=True)
        mark = traitlets.List(allow_none=True, default_value=None).tag(sync=True)


    class SinoTrace(anywidget.AnyWidget):
        """Follow a grain in the sinogram (odin_sinotrace.js): ctx (angles, half field, radiograph at 0°, piece),
        row (the sinogram of the height y: raw and small details, uint8), the point (x, z) and the height y."""
        _esm = HERE / "odin_sinotrace.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        row = traitlets.Dict().tag(sync=True)
        x = traitlets.Float(0.0).tag(sync=True)
        z = traitlets.Float(0.0).tag(sync=True)
        y = traitlets.Float(0.0).tag(sync=True)
        fine = traitlets.Bool(True).tag(sync=True)
        busy = traitlets.Bool(False).tag(sync=True)


    class FbpExplain(anywidget.AnyWidget):
        """How a slice is rebuilt from its shadows (odin_fbp_explain.js): ctx.mode = point, fourier or filters."""
        _esm = HERE / "odin_fbp_explain.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)

    class SuspectsExplain(anywidget.AnyWidget):
        """The two suspects of the color test, in three steps (odin_suspects.js)."""
        _esm = HERE / "odin_suspects.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)

    class ColorRoom(anywidget.AnyWidget):
        """The color test (odin_colors.js): the settings with Maja, the two images filling up, then the analysis laid
        out (the grain and the rock around it, each slice of wavelength, the suspects scaled to fit). request: what the
        page asks of Python (take); data: the images and the analysis."""
        _esm = HERE / "odin_colors.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        data = traitlets.Dict().tag(sync=True)
        request = traitlets.Dict().tag(sync=True)
        busy = traitlets.Bool(False).tag(sync=True)
        status = traitlets.Unicode("").tag(sync=True)

    class WaterMixer(anywidget.AnyWidget):
        """From Σ to water (odin_water.js): the card, its Σ typed, the clast filled with water. state: pick, sigma, f."""
        _esm = HERE / "odin_water.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        state = traitlets.Dict().tag(sync=True)

    class BlurBench(anywidget.AnyWidget):
        """The blur corrected twice (odin_blur.js): the face of the piece, the published ratio. state: edge, icon."""
        _esm = HERE / "odin_blur.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        state = traitlets.Dict().tag(sync=True)

    class RadiusBench(anywidget.AnyWidget):
        """The radius of the ball of Measure Σ (odin_radius.js): the ball on the slice, Σ(r) with ± σ/√N."""
        _esm = HERE / "odin_radius.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        r = traitlets.Float(0.06).tag(sync=True)
        sd = traitlets.Float(0.0, allow_none=True).tag(sync=True)
        pts = traitlets.List().tag(sync=True)

    class LimitsBench(anywidget.AnyWidget):
        """What limits the water of the grain (odin_limits.js): measure again, count longer, correct the blur; the
        final result with its error bar (her request of 2026-12-17, in place of a Compare button)."""
        _esm = HERE / "odin_limits.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        request = traitlets.Dict().tag(sync=True)

    class PhaseCounter(anywidget.AnyWidget):
        """How much of the stone is H-rich (odin_phase.js): histogram of the voxels, threshold, noise folded."""
        _esm = HERE / "odin_phase.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        thr = traitlets.Float(2.0).tag(sync=True)
        smooth = traitlets.Unicode("1").tag(sync=True)

    class NightPlanner(anywidget.AnyWidget):
        """The night of beam of the game (odin_night.js): settings, timeline, ruler, gauges, sketch of a slice."""
        _esm = HERE / "odin_night.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        plan = traitlets.Dict().tag(sync=True)
        request = traitlets.Dict().tag(sync=True)
        progress = traitlets.Dict().tag(sync=True)
        status = traitlets.Unicode("").tag(sync=True)
        locked = traitlets.Bool(False).tag(sync=True)
        phase = traitlets.Unicode("plan").tag(sync=True)         # plan, running (Abort), done (Start again)

    class DrillTable(anywidget.AnyWidget):
        """The drilling table of the game (odin_drill.js): the cards on the face, the three slices, send."""
        _esm = HERE / "odin_drill.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        cards = traitlets.List().tag(sync=True)
        sel = traitlets.Int(None, allow_none=True).tag(sync=True)
        request = traitlets.Dict().tag(sync=True)
        result = traitlets.Dict().tag(sync=True)

    class EdgeBench(anywidget.AnyWidget):
        """The blur of a tomography measured on an edge, and what it does to a grain (odin_edge.js)."""
        _esm = HERE / "odin_edge.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        b = traitlets.Float(200.0).tag(sync=True)
        d = traitlets.Float(0.3).tag(sync=True)


    class VolumeExplorer(anywidget.AnyWidget):
        """The slices of a tomography with a cross dragged on them (odin_volume.js)."""
        _esm = HERE / "odin_volume.js"
        _css = HERE / "odin_console.css"
        ctx = traitlets.Dict().tag(sync=True)
        hslice = traitlets.Dict().tag(sync=True)
        vslice = traitlets.Dict().tag(sync=True)
        x = traitlets.Float(0.0).tag(sync=True)
        y = traitlets.Float(0.0).tag(sync=True)
        z = traitlets.Float(0.0).tag(sync=True)
        hbusy = traitlets.Bool(False).tag(sync=True)
        vbusy = traitlets.Bool(False).tag(sync=True)
        request = traitlets.Int(0).tag(sync=True)
        result = traitlets.Unicode("").tag(sync=True)
        cards = traitlets.List().tag(sync=True)
        action = traitlets.Dict().tag(sync=True)


    class SlabBench(anywidget.AnyWidget):
        """The bench of the slabs (odin_slabs.js)."""
        _esm = HERE / "odin_slabs.js"
        _css = HERE / "odin_console.css"
        slabs = traitlets.List().tag(sync=True)
        selected = traitlets.Float(1.0).tag(sync=True)       # (before 2026-12-14: one slab at a time)
        stack = traitlets.List().tag(sync=True)              # the slabs stacked in the holder (mm)
        points = traitlets.List().tag(sync=True)
        scale = traitlets.Unicode("lin").tag(sync=True)
        slope = traitlets.Float(0.0).tag(sync=True)
        request = traitlets.Int(0).tag(sync=True)

    class ExprLine(anywidget.AnyWidget):
        """The expression line of the image calculator (odin_expr.js): the keys and the cursor, placed by a click."""
        _esm = HERE / "odin_expr.js"
        _css = """
.ex-line {font: 600 22px/1.4 monospace; background: #14202B; color: #7FE0A3; border-radius: 8px; padding: 10px 14px;
          min-height: 34px; cursor: text; outline: none; user-select: none}
.ex-line:focus {box-shadow: 0 0 0 2px #F2C230}
.ex-tok {padding: 0 4px}
.ex-caret {display: inline-block; width: 3px; height: 1.1em; background: #F2C230; vertical-align: -3px;
           animation: exblink 1s steps(1) infinite}
.ex-empty {color: #8A97A3; font-weight: 400; padding-left: 6px}
.ex-help {color: #566057}
@keyframes exblink {50% {opacity: 0}}
"""
        tokens = traitlets.List().tag(sync=True)
        pos = traitlets.Int(0).tag(sync=True)


def t_explorer(T, half_mm, grain_mm=0.15, smooth_mm=0.035, probe=None, save=None):
    """The explorer of a transmission image T (rows y from the bottom), of half-width half_mm; save(probe) keeps the
    place of the box and the probe and the % darker read there."""
    if anywidget is None:
        raise RuntimeError("the explorer needs the package anywidget")
    a = np.nan_to_num(np.asarray(T, dtype=np.float32), nan=1.0)
    w = TExplorer(data=dict(n=int(a.shape[0]), half_mm=float(half_mm), b64=base64.b64encode(a.tobytes()).decode()),
                  probe=dict(probe or {}), grain_mm=grain_mm, smooth_mm=smooth_mm)
    if save:
        w.observe(lambda ch: save(dict(ch["new"])), "probe")
    return w


def _frame(img, t_done, t_total, n=128):
    """The image as the screen shows it: 128 x 128 (blocks averaged), on the scale of the FINAL image (the counts so
    far scaled up by t_total / t_done give its estimate): the screen starts dark and grainy and fills up (her remark
    of 2026-12-09: with a scale set again at each step, nothing seemed to change)."""
    a = np.asarray(img, dtype=float)
    k = max(1, a.shape[0] // n)
    a = a[:k * n, :k * n].reshape(n, k, n, k).mean(axis=(1, 3))
    final = float(np.percentile(a, 99.5)) * t_total / max(t_done, 1e-9)
    v = np.clip(255 * a / max(final, 1e-9), 0, 255).astype(np.uint8)
    # vmax: the counts per pixel of the camera at the top of the scale (white), for the scale beside the screen
    return dict(n=n, data=base64.b64encode(v.tobytes()).decode(), vmax=final)     # (row 0: the bottom, y lowest)


def console(odin, sample, ctx, state, save, after_count=(), rows=None, nicos=False, home_distance=0.05,
            choppers="natural", on_written=None):
    """The control room. ctx: what the gauges need (rate per pinhole, T of the rock, radius, rock size, lists of
    settings...); state: the settings to start from; save(settings): keeps them; after_count: functions called after
    each count; rows(): the images recorded (for the beam time used); on_written(file): each file written."""
    if anywidget is None:
        raise RuntimeError("the control room needs the package anywidget")
    w = Console(ctx=dict(ctx, sample=sample), settings=dict(state), nicos=nicos)

    def show_used():
        if rows is None:
            return
        rs = rows()
        expo, dead, total = time_account(rs)
        # her remark of 2026-12-10: "6 images" when she had just taken one: the count is that of the whole proposal,
        # images of earlier days included; said so, with the last image apart
        last = ""
        if rs:
            r = rs[-1]
            last = f"This image: <b>{_fmt_t(float(r.get('t_s') or 0))}</b> of exposure. "
        w.used = (last + f"Your proposal so far: <b>{_fmt_t(total)}</b> of beam time<br><small>all your "
                  f"{len(rs)} image{'s' if len(rs) != 1 else ''} since the start, earlier days included: exposures "
                  f"{_fmt_t(expo)}, changes of setup and file writing {_fmt_t(dead)}</small>")

    def on_settings(ch):
        save(dict(ch["new"]))

    def on_count(_):
        if w.busy:
            return
        s = dict(w.settings)
        if s["l_mm"] < ctx["radius_mm"] + 1.0:
            w.status = ("<span class='oc-maja'>Maja: stop! At this distance the rock hits the scintillator when it "
                        f"turns: it sweeps {ctx['radius_mm']:.1f} mm around the axis. Keep at least 1 mm of room."
                        "</span>")
            return
        w.busy, w.progress = True, 0.0
        w.status = "Counting…"
        try:
            odin.move(sample=sample, choppers=choppers, pinhole=s["D"], diffuser="in",
                      detector_distance=s["l_mm"] / 1000, shutter=s["shutter"],
                      stage_x=0.5 if s["place"] != "in" else 0.0, stage_rot=float(s["rot"]))

            def live(img, t_done, t_total, step):
                w.frame = _frame(img, t_done, t_total)
                w.progress = min(1.0, t_done / t_total)
                w.status = (f"Counting: {_fmt_t(t_done)} of {_fmt_t(t_total)}" if step == "counting"
                            else "Writing the file…")

            f = odin.camera(float(s["t"]), title=title_of(s), write=True, pixels=s["px"], progress=live)
            n = odin.last_n_counts
            if on_written:
                on_written(os.path.basename(f))
            w.status = (f"<b>{os.path.basename(f)}</b> written: <i>{title_of(s)}</i><br><small>"
                        f"{n:,} counts in all. ".replace(",", " ") + "The file holds the counts of each pixel, the "
                        "settings, and the proton charge the target received during the exposure.</small>")
            for fn in after_count:
                try:
                    fn()
                except Exception:                    # noqa: BLE001
                    pass
            show_used()
        except Exception as e:                       # noqa: BLE001
            w.status = f"Not counted: {e}"
        finally:
            odin.move(detector_distance=home_distance)
            w.busy = False

    w.observe(on_settings, "settings")
    w.observe(on_count, "count_request")
    show_used()
    return w
