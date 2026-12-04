"""Games of the LoKI digital twin (the game module of a modular experiment, like odin_games.py for ODIN).

* "The night shift" (experiment loki/experiments/nanoparticle_size, last module): Fyr's three production lines have each
  sent one vial of silica nanoparticles in D₂O, labeled only X, Y and Z. In one night of beam time (a budget of counting
  seconds) the student measures what is needed, analyzes each vial and gives Fyr a verdict (released or rejected, window
  of radius 4.5-5.5 nm) and the radius of each vial. Score: 100 points per right verdict, +50 when the radius given is
  one a correct analysis can give, + 1 point per 10 s of beam time left (only with at least one right verdict).
  What it teaches: plan the beam time (the empty beam and the solvent are measured once and serve the three vials; how
  short can a count be and still decide?), and the decision with its uncertainty.
  The vials are the three batches of the experiment (A: R = 50 Å, released; B: 42 Å and C: 60 Å, rejected), in an order
  drawn for each night: their McStas simulations are shared with the modules (cached), so a new night costs nothing.

The secret (which batch is in which vial) is kept in the proposal folder, base64-encoded so that it is not read by
accident.
"""
import base64
import datetime
import io
import json
import os
import threading

import numpy as np

BATCHES = ("silica_spheres", "silica_batch_b", "silica_batch_c")       # the three batches of the experiment
VIALS = ("X", "Y", "Z")
CONFIG = dict(collimation="3m", pulse_skipping="off", detector_distance=5.0)    # Tomas's settings, fixed for the night
WINDOW_NM = (4.5, 5.5)
BUDGET_S = 900


def _encode(obj):
    return base64.b64encode(json.dumps(obj).encode()).decode()


def _decode(txt):
    return json.loads(base64.b64decode(txt.encode()).decode())


class NightShift:
    """One night of "The night shift" for one proposal folder (one student)."""

    def __init__(self, M, budget_s=BUDGET_S, seed=None):
        self.M = M
        self.file = os.path.join(os.path.dirname(M.folder), ".twin", "game_night_shift.json")
        self.budget_s = budget_s
        self.seed = seed
        self.data = None
        if os.path.isfile(self.file):
            with open(self.file, encoding="utf-8") as f:
                self.data = json.load(f)
        if not self.data:
            self.new_night()
        for b in BATCHES:                      # the batches of the experiment, on the sample changer of the proposal
            try:
                M._install(b)
            except OSError:
                pass

    # ------------------------------------------------------------------ state
    def new_night(self):
        rng = np.random.default_rng(self.seed)
        order = [BATCHES[k] for k in rng.permutation(len(BATCHES))]
        self.data = dict(secret=_encode(dict(zip(VIALS, order))), budget_s=self.budget_s, counts=[], analyses={},
                         submitted=None, started=datetime.datetime.now().isoformat(timespec="seconds"))
        self._save()

    def _save(self):
        os.makedirs(os.path.dirname(self.file), exist_ok=True)
        with open(self.file, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=1)

    def secret(self):
        return _decode(self.data["secret"])

    def used(self):
        return float(sum(c["t"] for c in self.data["counts"]))

    def left(self):
        return max(self.data["budget_s"] - self.used(), 0.0)

    def last(self, what):
        """The last file of 'empty beam', 'D2O' or a vial counted this night, or None."""
        for c in reversed(self.data["counts"]):
            if c["what"] == what and os.path.isfile(c["file"]):
                return c["file"]
        return None

    # ------------------------------------------------------------------ measuring
    def count(self, what, t):
        """what: 'empty beam', 'D2O' or a vial (X, Y, Z); t in s. Returns the file written."""
        t = float(t)
        if t <= 0:
            raise ValueError("give a counting time")
        if t > self.left() + 1e-9:
            raise ValueError(f"only {self.left():.0f} s of beam time are left tonight")
        sample = {"empty beam": "empty_beam", "D2O": "d2o"}.get(what) or self.secret()[what]
        loki = self.M.instrument
        loki.reset_cancel()
        loki.move(heavy_shutter="open", shutter="open", sample=sample, **CONFIG)
        path = loki.count(t, title=f"night shift: {what if what in ('empty beam', 'D2O') else 'vial ' + what}")
        self.data["counts"].append(dict(what=what, t=t, file=path.replace(os.sep, "/"),
                                        time=datetime.datetime.now().isoformat(timespec="seconds")))
        self._save()
        return path

    # ------------------------------------------------------------------ analysis
    def analyze(self, vial):
        """Reduces the last file of the vial with the last D2O and empty beam of the night, fits Guinier and the sphere
        model. Returns dict(q, I, dI, groups, rg, drg, radius, dradius, phi, chi2, fit, files)."""
        import loki_analysis as la
        import loki_reduction as red
        files = dict(sample=self.last(vial), solvent=self.last("D2O"), empty=self.last("empty beam"))
        missing = [k for k, v in (("vial " + vial, files["sample"]), ("D2O", files["solvent"]),
                                  ("empty beam", files["empty"])) if not v]
        if missing:
            raise ValueError("measure first: " + ", ".join(missing))
        res = red.reduce(files["sample"], background=files["solvent"], empty_beam=files["empty"],
                         banks=[f"loki_detector_{i}" for i in range(9)])
        groups = red.combine(res, float(red.lnx.read_twin(files["sample"])["sample_thickness_m"]) * 100)
        q, I, dI = (np.concatenate([g[k] for g in groups.values()]) for k in range(3))
        o = np.argsort(q)
        q, I, dI = q[o], I[o], dI[o]
        g = la.guinier(q, I, dI)
        fit = la.sphere_fit(q, I, dI, radius0=g["rg"] / np.sqrt(0.6) if g else 50.0)
        out = dict(q=q, I=I, dI=dI, groups=groups, rg=g["rg"] if g else None, drg=g["drg"] if g else None,
                   radius=float(fit["radius"]), dradius=float(fit["dradius"]), phi=float(fit["phi"]),
                   chi2=float(fit["chi2"]), fit=fit, files=files)
        self.data["analyses"][vial] = dict(radius=out["radius"], dradius=out["dradius"], file=files["sample"])
        self._save()
        return out

    # ------------------------------------------------------------------ the report
    def accepted(self, vial):
        """(lo, hi) in nm: every radius a correct analysis of this night's data of the vial can give (the true one and
        the fit, widened by 2.5 standard errors; at least +-3 %)."""
        R = self.true_radius(vial)
        lo, hi = 0.97 * R, 1.03 * R
        a = self.data["analyses"].get(vial)
        if a:
            lo = min(lo, min(R, a["radius"]) - 2.5 * a["dradius"])
            hi = max(hi, max(R, a["radius"]) + 2.5 * a["dradius"])
        return lo / 10, hi / 10

    def true_radius(self, vial):
        import sample_library as sl
        spec = sl.load("loki", self.M.folder).get(self.secret()[vial])
        return float(spec["parameters"]["radius"])

    def submit(self, answers):
        """answers: {vial: (verdict 'released'/'rejected', radius in nm or None)}. Returns (score, rows, bonus); the
        first submission of a night is the one scored."""
        rows, score = [], 0
        for v in VIALS:
            verdict, r_nm = answers.get(v, (None, None))
            R_nm = self.true_radius(v) / 10
            right_verdict = "released" if WINDOW_NM[0] <= R_nm <= WINDOW_NM[1] else "rejected"
            ok = verdict == right_verdict
            lo, hi = self.accepted(v)
            close = r_nm is not None and lo <= r_nm <= hi
            pts = (100 if ok else 0) + (50 if close else 0)
            score += pts
            rows.append(dict(vial=v, verdict=verdict, right_verdict=right_verdict, radius=r_nm, true_radius=R_nm,
                             accepted=(round(lo, 2), round(hi, 2)), verdict_ok=ok, radius_ok=close, points=pts))
        bonus = int(self.left() // 10) if any(r["verdict_ok"] for r in rows) else 0
        score += bonus
        if self.data.get("submitted") is None:
            self.data["submitted"] = dict(rows=rows, bonus=bonus, score=score, used_s=self.used(),
                                          time=datetime.datetime.now().isoformat(timespec="seconds"))
            self._save()
        return score, rows, bonus


# --------------------------------------------------------------------------- the page
def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
    return buf.getvalue()


def _iq_figure(a, vial):
    from matplotlib.figure import Figure
    import loki_analysis as la
    fig = Figure(figsize=(6.6, 4.2))
    ax = fig.add_subplot()
    colors = {"rear": "tab:blue", "middle": "tab:green", "front": "tab:red"}
    for gname, (qb, Ib, dIb) in a["groups"].items():
        ax.errorbar(qb, Ib, dIb, fmt="o", ms=3, lw=0.8, color=colors.get(gname, "0.4"), label=f"{gname} bank(s)")
    qq = np.logspace(np.log10(a["q"].min()), np.log10(a["q"].max()), 400)
    ax.plot(qq, la.sphere_intensity(a["fit"]["model"], qq, *a["fit"]["p"]), "k-", lw=1.2,
            label=f"spheres, R = {a['radius']:.1f} ± {a['dradius']:.1f} Å")
    I = a["I"]
    ax.set(xscale="log", yscale="log", xlabel="Q (Å⁻¹)", ylabel="I (cm⁻¹ sr⁻¹)",
           ylim=(max(I[I > 0].min() / 3, 1e-4), I.max() * 3), title=f"Vial {vial}")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    return _png(fig)


CSS = """<style>
.ns-box{border:1px solid #E6E9E2;border-radius:10px;padding:10px 14px;margin:6px 0;background:#FAFBF8}
.ns-h{font-weight:600;font-size:15px;margin-bottom:4px}
.ns-bar{height:14px;border-radius:7px;background:#E6E9E2;overflow:hidden;margin:4px 0 2px}
.ns-bar>div{height:100%;background:#2FB862}
.ns-tab td,.ns-tab th{padding:3px 10px;border-top:1px solid #E6E9E2;text-align:left}
</style>"""


def page(M, q=None, budget_s=BUDGET_S):
    """The game in a section of a module page: brief, beam-time bar, measuring, analysis, report and score. q: the
    questions of the module (quiz.Quiz): the scored report is recorded there (Your results, Submit)."""
    import ipywidgets as w
    from IPython.display import display
    game = NightShift(M, budget_s=budget_s)
    lock = threading.Lock()

    bar = w.HTML()
    status = w.HTML()

    def show_bar():
        used, total = game.used(), game.data["budget_s"]
        pct = min(100.0, 100.0 * used / total)
        rows = "".join(f"<tr><td>{c['what'] if c['what'] in ('empty beam', 'D2O') else 'vial ' + c['what']}</td>"
                       f"<td>{c['t']:g} s</td></tr>" for c in game.data["counts"])
        bar.value = (CSS + f"<div class='ns-box'><div class='ns-h'>Beam time tonight: {game.left():.0f} s left of "
                     f"{total:.0f} s</div><div class='ns-bar'><div style='width:{100 - pct:.1f}%'></div></div>"
                     + (f"<table class='ns-tab'><tr><th>measured</th><th>time</th></tr>{rows}</table>" if rows else
                        "<i>Nothing measured yet tonight.</i>") + "</div>")

    # measuring
    what = w.Dropdown(options=["empty beam", "D2O"] + [f"vial {v}" for v in VIALS], value="empty beam",
                      description="In the beam", layout=w.Layout(width="260px"))
    t_box = w.BoundedIntText(value=60, min=5, max=budget_s, step=5, description="Time (s)",
                             layout=w.Layout(width="200px"))
    go = w.Button(description="Count", icon="play", button_style="primary", layout=w.Layout(width="auto"))

    def do_count(_):
        if not lock.acquire(blocking=False):
            return
        go.disabled = True
        sel = what.value.replace("vial ", "")
        status.value = (f"Counting {what.value} for {t_box.value} s... (the first count of a sample runs McStas: a few "
                        "minutes; then about a minute)")

        def work():
            try:
                game.count(sel, t_box.value)
                status.value = f"Done: {what.value}, {t_box.value} s."
            except Exception as e:                     # noqa: BLE001
                status.value = f"Not possible: {e}"
            finally:
                show_bar()
                go.disabled = False
                lock.release()
        threading.Thread(target=work, daemon=True).start()

    go.on_click(do_count)

    # analysis
    vial_a = w.ToggleButtons(options=list(VIALS), description="Vial", style={"button_width": "60px"})
    an = w.Button(description="Reduce and fit", icon="calculator", button_style="success", layout=w.Layout(width="auto"))
    img = w.Image(format="png", layout=w.Layout(max_width="640px"))
    res = w.HTML()

    def do_analyze(_):
        if not lock.acquire(blocking=False):
            return
        an.disabled = True
        v = vial_a.value
        res.value = f"Reducing vial {v} with the last D2O and empty beam of the night (about a minute)..."

        def work():
            try:
                a = game.analyze(v)
                img.value = _iq_figure(a, v)
                rg = f"Guinier: Rg = {a['rg']:.1f} ± {a['drg']:.1f} Å; " if a["rg"] else ""
                res.value = (f"<b>Vial {v}</b>: {rg}sphere model <b>R = {a['radius']:.1f} ± {a['dradius']:.1f} Å</b> "
                             f"({a['radius'] / 10:.2f} ± {a['dradius'] / 10:.2f} nm), φ = {100 * a['phi']:.2f} %, "
                             f"reduced χ² = {a['chi2']:.1f}.")
            except Exception as e:                     # noqa: BLE001
                res.value = f"Not possible yet: {e}"
            finally:
                an.disabled = False
                lock.release()
        threading.Thread(target=work, daemon=True).start()

    an.on_click(do_analyze)

    # report
    verdict = {v: w.Dropdown(options=[("(choose)", None), ("released", "released"), ("rejected", "rejected")],
                             value=None, layout=w.Layout(width="150px")) for v in VIALS}
    radius = {v: w.FloatText(value=0.0, description="R (nm)", layout=w.Layout(width="170px")) for v in VIALS}
    send = w.Button(description="Send the report to Fyr", icon="paper-plane", button_style="warning",
                    layout=w.Layout(width="auto"))
    score_box = w.HTML()
    new = w.Button(description="A new night (new vials, full budget)", icon="refresh", layout=w.Layout(width="auto"))

    def show_score(score, rows, bonus, first):
        def rad(r):
            return "-" if r["radius"] is None else f"{r['radius']:.2f} nm"
        tab = "".join(
            f"<tr><td>{r['vial']}</td><td>{r['verdict'] or '-'} {'✔' if r['verdict_ok'] else '✘'}</td>"
            f"<td>{rad(r)} {'✔' if r['radius_ok'] else '✘'}</td>"
            f"<td>{r['true_radius']:.1f} nm ({r['right_verdict']})</td><td>{r['points']}</td></tr>" for r in rows)
        note = "" if first else " (not scored again: the first report of a night counts; start a new night to play again)"
        score_box.value = (CSS + f"<div class='ns-box'><div class='ns-h'>Your score: {score} points{note}</div>"
                           f"<table class='ns-tab'><tr><th>vial</th><th>your verdict</th><th>your radius</th>"
                           f"<th>truth</th><th>points</th></tr>{tab}</table>"
                           f"<p>Beam time left: {game.left():.0f} s → bonus {bonus} points. The best nights measure "
                           "the empty beam and the D₂O once for the three vials, and count each vial just long enough "
                           "for its radius to be far from the limits of the window compared with its uncertainty.</p>"
                           "</div>")

    def do_send(_):
        answers = {v: (verdict[v].value, radius[v].value if radius[v].value > 0 else None) for v in VIALS}
        first = game.data.get("submitted") is None
        score, rows, bonus = game.submit(answers)
        show_score(score, rows, bonus, first)
        if first and q is not None:                    # recorded with the questions of the module
            try:
                item = q._new("game", "The night shift: verdicts and radii of vials X, Y, Z")
                q._record(item, f"{score} points", all(r["verdict_ok"] for r in rows))
            except Exception:                          # noqa: BLE001
                pass

    def do_new(_):
        game.new_night()
        score_box.value = ""
        for v in VIALS:
            verdict[v].value, radius[v].value = None, 0.0
        img.value, res.value, status.value = b"", "", "A new night: three new vials, the full budget."
        show_bar()

    send.on_click(do_send)
    new.on_click(do_new)
    show_bar()
    if game.data.get("submitted"):
        s = game.data["submitted"]
        show_score(s["score"], s["rows"], s["bonus"], False)
    report = w.VBox([w.HBox([w.HTML(f"<b>Vial {v}</b>", layout=w.Layout(width="60px")), verdict[v], radius[v]])
                     for v in VIALS] + [w.HBox([send, new]), score_box])
    display(w.VBox([bar,
                    w.HTML("<b>1 · Measure</b> (Tomas's settings: 3 m collimation, rear bank at 5 m; every count uses "
                           "beam time, the empty beam too)"),
                    w.HBox([what, t_box, go]), status,
                    w.HTML("<b>2 · Analyze</b> a vial (with the last D₂O and empty beam you measured tonight)"),
                    w.HBox([vial_a, an]), res, img,
                    w.HTML("<b>3 · Your report to Fyr</b> (one verdict and one radius per vial)"), report]))
    return game
