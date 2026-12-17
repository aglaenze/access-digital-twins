"""Jupyter server extension of the app "ESS digital twins" (twin/app, Electron): what the app asks the server.

Loaded by the server of the app (container/start.sh in the container, twin/app/main.js on a computer without the
container):  jupyter server --ServerApp.jpserver_extensions="{'twin_app': True}"  with container/ in PYTHONPATH.
All requests need the token of the server (header "Authorization: token ...").

    GET  /twin/catalogue           instruments, exercises (exercise.yml), free beamtimes, the progress of the student
    POST /twin/user {id,name,email,teacher} the student who signs in: the kernels started from now on work for them
                                   (teacher: the teacher view, pages opened from now on show everything)
                                   (TWIN_USER, sessions of the pages, logbooks of the questions); open kernels stop
    POST /twin/open {dir,mode,what} the address to show for one way into an exercise (a page, or the student's own
                                   copy of a notebook, made on first opening) and records that it was opened
                                   ({file, proposal}: the starter notebook of a free beamtime, one copy per proposal)
    POST /twin/proposal {instrument, kind, title, proposal, samples}
    DELETE /twin/proposal?id=N       removes one's own free beamtime or imported proposal (its notebook put aside in
                                   progress/<user>/_old, its measured files kept)
                                   the user office of the twin (user_office.py): a new free beamtime (kind "free", a
                                   new number each time) or an imported proposal (kind "imported": its number, title,
                                   samples [{name, formula}]); NICOS finds it in Find my proposal within a minute
    POST /twin/open {experiment, modules, options}   the modules chosen of a modular experiment (modules.py): their page
                                   built for this selection and options (cached), opened by Voila (code level 3 too: the
                                   student writes code in an editor of the page, code_editor.py)
    POST /twin/reset {experiment, module}   starts a module again (its answers, state and notebook put aside;
                                   measurements: true, the files of the proposal put aside too)
    POST /twin/reset {dir,mode}    starts one way into an exercise again: the student's copy of its notebook, the
                                   answers to its questions and its state (started, submitted) are put aside (folder
                                   _old/ of the student, nothing is deleted); the measurements stay
    POST /twin/nicos {instrument}  opens NICOS of this instrument: windows of this computer (local app), or the control
                                   room of the container (returns the address of the remote screen)
    GET  /twin/classes             the classes of the teacher (classes.py), the pages that can be given, the open one
    POST /twin/classes {title, pages, identity, power_mw, finder, experiments}   a new class (experiments: the options of its
                                   modular experiments, [{experiment, options}], classes.new)
    POST /twin/classes {code, title, pages, identity, power_mw}   changes a class (classes.update: everything before
                                   any student opened it, then only new pages)
    DELETE /twin/classes?code=C    removes a class (the work of its students stays)
    POST /twin/classes/open {code, tunnel[, container: false]}   opens a class: web_class.py --class (Voila, and the
                                   tunnel), its server in a container (class_container.py); {error, needs_container}
                                   when no engine runs (container: false = without it, the teacher's explicit choice)
    POST /twin/classes/close       closes the open class
    GET  /twin/classes/live?code=C where each student of the class is (classes.live)
    GET  /twin/classes/results?code=C   the results of the class as an Excel file (classes.results_xlsx)
    POST /twin/classes/help {code, student}   a call for help seen by the teacher: cleared (classes.clear_help)
    POST /twin/classes/preview {title, pages, identity, power_mw}   tries the class as a student (classes.preview,
                                   port 7872, local only, the open class untouched); GET /twin/classes/preview: ready?
    POST /twin/classes/preview_close   stops it
    GET|POST /twin/source_power {power_mw}   the power of the source of the twin on this computer (beam status screen,
                                   chip of the top bar, any user), locked while a class is open (source_power.py)
    GET  /twin/handin              the work of the student as a zip file (logbooks, notebooks, measurements logbook)
    GET  /twin/finder               "Which instrument for my sample?" (instrument_finder.py): what the form offers
    POST /twin/finder {sample, question}   what each instrument would see (figures as PNG base64) and the verdict
    GET  /twin/builder?instrument=odin|loki&proposal=N[&start=<sample>&name=..&title=..]   the sample builder (a page
                                   of the app: builder/index.html for ODIN, builder/loki.html for LoKI, their files
                                   under /twin/builder/static/)
    GET|POST /twin/builder/api/<what>   what the page asks. ODIN (builder_api.py): info, load, preview, radiograph,
                                   check, sigmas, catalogue_sigmas, thumb (PNG), yaml, parse, save, save_model
                                   (radiograph and check: "field_mm", the field of view chosen on the page, 14.1, 100
                                   or 200; the zoom lens's 14.1 if absent);
                                   the fit to the measurements (step 4): fit_files, fit_params, fit_run, fit_image.
                                   LoKI ("instrument": "loki", builder_loki.py): info, load (also kind "file": a sample
                                   file downloaded before), view, check, thumb, save, save_model, download, fit_files,
                                   fit_params, fit_run

The student's things: notebooks in work/<user>/, logbooks in TWIN_RUN_ROOT/progress/<user>/, measurements of the
pages in the sessions TWIN_RUN_ROOT/<instrument>/<user>/. Accounts and passwords stay in the app (twin/app/accounts.js).
"""
import asyncio
import datetime
import glob
import io
import json
import os
import re
import socket
import subprocess
import sys
import zipfile

from jupyter_server.base.handlers import APIHandler, JupyterHandler
from jupyter_server.utils import url_path_join
from tornado import web

INSTRUMENTS = {
    "odin": dict(name="ODIN", kind="Imaging", text="Radiography and tomography with neutrons, wavelength by wavelength"),
    "loki": dict(name="LoKI", kind="Small-angle scattering", text="Sizes and shapes of nanostructures, 1 to 100 nm"),
    "dream": dict(name="DREAM", kind="Powder diffraction", text="Not available yet: no official McStas model"),
    "bifrost": dict(name="BIFROST", kind="Spectroscopy", text="Not available yet: no official McStas model"),
}
# the threads of the story of the exercises (STORY.md): the columns of the catalogue of a student
THREADS = {
    "energy": dict(name="Energy", client="Fyr Energy Island",
                   text="Wind power, hydrogen, batteries and recycling: the requests of an energy island"),
    "planets": dict(name="Planets", client="The Mars team",
                    text="What Martian rocks tell about the water and the magnetic field of early Mars"),
    "instrument": dict(name="The instrument", client="Your own team",
                       text="What an instrument scientist does every day: new equipment, faults to find"),
}
QUIZ = {  # the quiz (quiz.Quiz name) of each way into an exercise, for the progress shown in the catalogue
    ("odin/exercises/iron_bragg_edges", "bsc"): "odin_iron_bsc",
    ("odin/exercises/iron_bragg_edges", "msc"): "odin_iron_msc",
    ("odin/exercises/steel_strain", "bsc"): "odin_steel_bsc",
    ("odin/exercises/steel_strain", "msc"): "odin_steel_msc",
    # an exercise with a choice of samples (variants on its card): one quiz per sample, the furthest one is shown
    ("odin/exercises/battery_operando", "bsc"): "odin_battery_bsc",
    ("odin/exercises/battery_operando", "msc"): "odin_battery_msc",
    ("odin/exercises/anode_reduction", "bsc"): "odin_anode_bsc",
    ("odin/exercises/anode_reduction", "msc"): "odin_anode_msc",
    ("odin/exercises/magnet_imaging", "bsc"): ("odin_magnet_bsc_solenoid", "odin_magnet_bsc_meteorite"),
    ("odin/exercises/magnet_imaging", "msc"): ("odin_magnet_msc_solenoid", "odin_magnet_msc_meteorite"),
}
SESSION_VARS = ("ODIN_SESSION", "LOKI_SESSION")


def run_root():
    return os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))


def user():
    return os.environ.get("TWIN_USER", "")


def safe_id(s):
    return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_")[:60]


class Base(APIHandler):
    @property
    def root(self):
        return os.path.abspath(os.path.expanduser(self.settings["server_root_dir"]))   # (it may start with "~")

    def body(self):
        try:
            return json.loads(self.request.body or b"{}")
        except ValueError:
            raise web.HTTPError(400, "JSON expected")

    def progress(self):
        return os.path.join(run_root(), "progress", user()) if user() else None

    def opened(self):
        p = self.progress()
        try:
            with open(os.path.join(p, "opened.json"), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError, TypeError):
            return {}


class Catalogue(Base):
    @web.authenticated
    def get(self):
        import yaml
        ex = []
        for f in sorted(glob.glob(os.path.join(self.root, "*", "exercises", "*", "exercise.yml"))):
            with open(f, encoding="utf-8") as fh:
                e = yaml.safe_load(fh)
            if e.get("hidden"):              # an exercise kept in the repository but no longer offered (hidden: true)
                continue
            e["dir"] = os.path.relpath(os.path.dirname(f), self.root).replace(os.sep, "/")
            for key, m in (e.get("modes") or {}).items():
                if m.get("file", "").endswith(".md"):            # the proposal sheet of a beamtime, as HTML
                    try:
                        import mistune
                        with open(os.path.join(self.root, m["file"]), encoding="utf-8") as fh:
                            m["sheet"] = mistune.html(fh.read())
                    except Exception:
                        m["sheet"] = ""
                m["progress"] = self.mode_progress(e["dir"], key)
                if m.get("variants"):                  # each sample of the choice: its own progress
                    for n, v in enumerate(m["variants"]):
                        v["progress"] = self.mode_progress(e["dir"], key, variant=n)
            ex.append(e)
        # the modular experiments (modules.py): attached to the exercise they come from ("New: modules" in the
        # catalogue), each module with its progress; an experiment without its exercise gets an entry of its own
        for m in self.modular():
            host = next((e for e in ex if e["dir"] == m["exercise"]), None)
            if host is None:
                host = dict(dir=m["id"], instrument=m["instrument"], title=m["title"], mission=m["mission"],
                            story=m.get("story"), modes={})
                ex.append(host)
            host["modular"] = m
            if host.get("modules_only"):          # the former pages removed: each grade gets its modules
                host["modes"] = self.modular_modes(host, m)
        planned = os.path.join(self.root, "catalogue_planned.yml")
        if os.path.isfile(planned):
            with open(planned, encoding="utf-8") as fh:
                ex += [dict(e, status="planned") for e in yaml.safe_load(fh) or []]
        free = {k: f"{k}/exercises/free_beamtime/{v['name']}_free_beamtime.ipynb" for k, v in INSTRUMENTS.items()}
        free = {k: f for k, f in free.items() if os.path.isfile(os.path.join(self.root, f))}
        # the free beamtime opens as a page without code (Voila, free_beamtime_page.py: ?proposal=<number>), the same
        # page as in a class (her decision of 2026-12-02); the starter notebook (free) stays, for code
        free_page = {k: f"{k}/exercises/free_beamtime/{v['name']}_free_beamtime_class.ipynb" for k, v in INSTRUMENTS.items()}
        free_page = {k: f for k, f in free_page.items() if os.path.isfile(os.path.join(self.root, f))}
        mine = {}                                  # the student's free beamtimes and imported proposals
        if user():
            import user_office
            for p in user_office.proposals(owner=user()):
                if p["kind"] != "exercise":
                    mine.setdefault(p["instrument"], []).append(p)
        self.finish(json.dumps(dict(instruments=INSTRUMENTS, threads=THREADS, exercises=ex, free=free, free_page=free_page, proposals=mine, user=user(),
                                    local=bool(os.environ.get("TWIN_APP_LOCAL")))))

    def modular_modes(self, e, X):
        """The levels of an exercise offered in modules only (modules_only: true in its exercise.yml, since 2026-12-04:
        its former pages are removed): one mode per grade (bsc, msc, beamtime) with the modules of that grade
        (experiment.yml grades:), its minutes and the progress of those modules; the proposal sheet (proposal_sheet:
        of exercise.yml, the NNSP proposal of the beamtime) for the beamtime grade. app.js shows its modules."""
        out = {}
        for g in ("bsc", "msc", "beamtime"):
            ids = (X.get("grades", {}).get(g) or {}).get("modules") or []
            mods = [m for m in X["modules"] if m["id"] in ids]
            if not mods:
                continue
            mins = sum(m["minutes"] for m in mods)
            ps = [m.get("progress") or {} for m in mods]
            n_done = sum(1 for p in ps if p.get("submitted") or p.get("status") == "done")
            subs = [p["submitted"] for p in ps if p.get("submitted")]
            started = any(p.get("status") not in (None, "new") for p in ps)
            prog = dict(status="done" if n_done == len(ps) else "started" if started else "new",
                        pct=round(sum(100 if (p.get("submitted") or p.get("status") == "done") else p.get("pct", 0)
                                      for p in ps) / len(ps)),
                        text=f"{n_done} of {len(ps)} modules done" if started else "Not started")
            if subs and n_done == len(ps):
                prog["submitted"] = max(subs)
            mode = dict(label=f"{len(mods)} modules", modular=True, progress=prog,
                        duration=f"{mins // 60} h {mins % 60:02d} min" if mins >= 60 else f"{mins} min",
                        what=", ".join(m["title"] for m in mods))
            if g == "beamtime" and e.get("proposal_sheet"):
                try:
                    import mistune
                    with open(os.path.join(self.root, e["proposal_sheet"]), encoding="utf-8") as fh:
                        mode["sheet"] = mistune.html(fh.read())
                except Exception:                  # noqa: BLE001
                    mode["sheet"] = ""
            out[g] = mode
        return out

    def modular(self):
        """The modular experiments (modules.offer_modules), each module with the progress of the student."""
        try:
            import modules
            exps = modules.offer_modules()
        except Exception:                      # noqa: BLE001 (a broken experiment must not break the catalogue)
            return []
        for e in exps:
            for m in e["modules"]:
                m["progress"] = self.mode_progress(e["id"], m["id"], quizzes=(m["quiz"],))
        return exps

    def mode_progress(self, d, mode, variant=None, quizzes=None):
        """{"status": "new" | "started" | "done", "text": ..., "pct": 0-100, "total", "right", "first", "revealed",
        "submitted"}: the questions answered (right at the first try, answers shown) and the submission.
        variant: one sample of an exercise with a choice of samples (its own quiz); None: the furthest one."""
        out = dict(status="new", text="Not started", pct=0)
        when = self.opened().get(f"{d}:{mode}")
        if when:
            out.update(status="started", text=f"Started {when[:10]}", pct=5)
        qs, p = quizzes or QUIZ.get((d, mode)), self.progress()
        qs = (qs,) if isinstance(qs, str) else (qs or ())
        if variant is not None:
            qs = qs[variant:variant + 1]
        sub = {}
        try:
            with open(os.path.join(p, "submitted.json"), encoding="utf-8") as f:
                sub = json.load(f)
        except (OSError, ValueError, TypeError):
            pass
        for q in qs:
            if not (p and os.path.isfile(os.path.join(p, q + ".meta.json"))):
                continue
            try:
                with open(os.path.join(p, q + ".meta.json"), encoding="utf-8") as f:
                    total = json.load(f).get("questions", 0)
                import quiz
                log = quiz._previous(os.path.join(p, q + ".jsonl")).values()
                done = sum(1 for s in log if s["right"] or s["revealed"])
                if total and round(100 * done / total) >= out["pct"]:
                    pct = round(100 * done / total)
                    out.update(status="done" if done >= total else "started", pct=pct,
                               text=f"Questions: {done} of {total}", total=total,
                               right=sum(1 for s in log if s["right"]),
                               first=sum(1 for s in log if s["right"] and s["tries"] == 1),
                               revealed=sum(1 for s in log if s["revealed"] and not s["right"]))
            except (OSError, ValueError, ImportError):
                pass
        if sub.get(f"{d}:{mode}"):
            out.update(status="done", pct=100, text=f"Submitted {sub[f'{d}:{mode}'][:10]}",
                       submitted=sub[f"{d}:{mode}"][:10])
        return out


class User(Base):
    @web.authenticated
    async def post(self):
        b = self.body()
        uid = safe_id(b.get("id"))
        if not uid:
            raise web.HTTPError(400, "id needed")
        changed = uid != user()
        os.environ.update(TWIN_USER=uid, TWIN_USER_NAME=b.get("name", ""), TWIN_USER_EMAIL=b.get("email", ""),
                          TWIN_TEACHER="1" if b.get("teacher") else "")   # teacher view: quiz.teacher_view()
        for v in SESSION_VARS:                       # the pages measure in the session of the student
            os.environ[v] = uid
        os.makedirs(os.path.join(run_root(), "progress", uid), exist_ok=True)
        import user_office
        user_office.set_signed_in(uid)               # NICOS lists the proposals of this student (start_nicos.py)
        with open(os.path.join(run_root(), "progress", uid, "account.json"), "w", encoding="utf-8") as f:
            json.dump(dict(id=uid, name=b.get("name", ""), email=b.get("email", "")), f)
        if changed:                                  # kernels of the previous student (not the kept ones of
            km = self.kernel_manager                 # twin_kernels.py: they get the student's environment when given)
            kept = set(km.kept()) if hasattr(km, "kept") else set()
            for kid in list(km.list_kernel_ids()):
                if kid not in kept:
                    await km.shutdown_kernel(kid)
            if hasattr(km, "fill"):
                asyncio.ensure_future(km.fill())
        self.finish(json.dumps(dict(user=uid)))


# what stays in the state of an experiment when a module starts again with its measurements: what was found in them
# (the cards of the tomography, the points of matrix, the night of the game and its cards)
KEEP_WITH_MEASUREMENTS = ("cards", "noise_cards", "noise_pts", "noise_sigma", "game", "game_cards")


class Reset(Base):
    @web.authenticated
    def post(self):
        import shutil
        import yaml
        b = self.body()
        if b.get("experiment"):
            return self.module(b)
        d, mode = b.get("dir", ""), b.get("mode", "")
        who = user()
        if not who or not d or ".." in d.split("/"):
            raise web.HTTPError(400, "sign in, and give dir and mode")
        with open(os.path.join(self.root, d, "exercise.yml"), encoding="utf-8") as fh:
            m = yaml.safe_load(fh)["modes"][mode]
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        old = os.path.join(run_root(), "progress", who, "_old", f"{os.path.basename(d)}_{mode}_{stamp}")
        moved = []

        def put_aside(path):
            if os.path.exists(path):
                os.makedirs(old, exist_ok=True)
                shutil.move(path, os.path.join(old, os.path.basename(path)))
                moved.append(os.path.basename(path))

        # the student's copy of the notebook of this way in (made again, clean, at the next opening)
        instr, ex = d.split("/")[0], os.path.basename(d)
        rel = m.get("analysis") if mode == "beamtime" else m.get("file")
        rels = [rel] + ([v.get("file") for v in m.get("variants") or []] if mode != "beamtime" else [])
        for r in dict.fromkeys(x for x in rels if x):   # (and the notebook of each sample: one_request, exercise 7)
            if r.endswith(".ipynb") and m.get("open") != "voila":
                put_aside(os.path.join(self.root, "work", who, f"{instr}_{ex}", os.path.basename(r)))
        # the answers to its questions
        qs = QUIZ.get((d, mode))
        for q in ((qs,) if isinstance(qs, str) else (qs or ())):
            for ext in (".jsonl", ".meta.json"):
                put_aside(os.path.join(run_root(), "progress", who, q + ext))
        # its state in the catalogue (started, submitted)
        for name in ("opened.json", "submitted.json"):
            f = os.path.join(run_root(), "progress", who, name)
            try:
                with open(f, encoding="utf-8") as fh:
                    state = json.load(fh)
            except (OSError, ValueError):
                continue
            if state.pop(f"{d}:{mode}", None) is not None:
                with open(f, "w", encoding="utf-8") as fh:
                    json.dump(state, fh)
        self.finish(json.dumps(dict(reset=True, put_aside=moved, folder=old if moved else None)))


    def module(self, b):
        """Starts a module again: its answers, its state in the catalogue and the student's notebook of it (code level
        3) are put aside, and the sample is taken off (the state of the experiment in the proposal, .twin/experiment_<id>
        .json, put aside too: the student mounts it again, as in a class; her choice of 2026-11-27); the measurements
        stay."""
        import shutil
        import modules
        import module_page
        who, exp_id, mod = user(), b.get("experiment", ""), b.get("module", "")
        if not who or ".." in exp_id.split("/"):
            raise web.HTTPError(400, "sign in, and give experiment and module")
        exp = module_page.load_experiment(exp_id)
        # all: every module of the experiment started again at once (her request of 2026-12-07: take up the whole
        # page again, not "Start again" module by module)
        mods = [m["id"] for m in exp["modules"]] if b.get("all") else [mod]
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        old = os.path.join(run_root(), "progress", who, "_old", f"{exp['id']}_{'all' if b.get('all') else mod}_{stamp}")
        moved = []
        paths = []
        for mod in mods:
            paths += [os.path.join(run_root(), "progress", who, modules.quiz_of(exp, mod) + ext)
                      for ext in (".jsonl", ".meta.json")]
            paths.append(os.path.join(self.root, "work", who, f"{exp['instrument']}_{exp['id']}", mod + ".ipynb"))
        state_file, kept = None, {}
        if exp.get("proposal"):              # (a presentation has no proposal: its state is with the answers)
            folder = module_page.data_folder(exp["instrument"], str(exp["proposal"]["id"]))
            state_file = os.path.join(os.path.dirname(folder), ".twin", f"experiment_{exp['id']}.json")
            paths.append(state_file)
            # the cards belong to the tomography (her request of 2026-12-17: "Start again" on module 4 took her cards
            # of module 3 away, while the tomography stayed): when the measurements stay, the cards stay with them
            if not b.get("measurements"):
                try:
                    with open(state_file, encoding="utf-8") as fh:
                        st = json.load(fh)
                    kept = {k: st[k] for k in KEEP_WITH_MEASUREMENTS if k in st}
                except (OSError, ValueError):
                    kept = {}
        for path in paths:
            if os.path.exists(path):
                os.makedirs(old, exist_ok=True)
                shutil.move(path, os.path.join(old, os.path.basename(path)))
                moved.append(os.path.basename(path))
        if kept and state_file:              # the sample is taken off; the cards of the tomography stay
            with open(state_file, "w", encoding="utf-8") as fh:
                json.dump(kept, fh)
        # measurements: the files of the proposal taken off too (her request of 2026-12-10: Start again kept the .nxs
        # files counted before): every file of the proposal folder (all its modules share it), put aside with the
        # answers rather than deleted, so that nothing is lost by mistake
        n_files = 0
        if b.get("measurements") and exp.get("proposal"):
            folder = module_page.data_folder(exp["instrument"], str(exp["proposal"]["id"]))
            if os.path.isdir(folder):
                for f in sorted(os.listdir(folder)):
                    src = os.path.join(folder, f)
                    if os.path.isfile(src):
                        os.makedirs(os.path.join(old, "raw"), exist_ok=True)
                        shutil.move(src, os.path.join(old, "raw", f))
                        n_files += f.endswith(".nxs")
                if n_files:
                    moved.append("raw")
        for name in ("opened.json", "submitted.json"):
            f = os.path.join(run_root(), "progress", who, name)
            try:
                with open(f, encoding="utf-8") as fh:
                    state = json.load(fh)
            except (OSError, ValueError):
                continue
            if sum(state.pop(f"{exp_id}:{m}", None) is not None for m in mods):
                with open(f, "w", encoding="utf-8") as fh:
                    json.dump(state, fh)
        self.finish(json.dumps(dict(reset=True, put_aside=moved, folder=old if moved else None, files=n_files)))


class Open(Base):
    @web.authenticated
    def post(self):
        b = self.body()
        if b.get("experiment"):
            return self.module(b)
        d, mode, what = b.get("dir", ""), b.get("mode", ""), b.get("what", "file")
        rel = b.get("file")
        if not rel:
            import yaml
            with open(os.path.join(self.root, d, "exercise.yml"), encoding="utf-8") as fh:
                m = yaml.safe_load(fh)["modes"][mode]
            rel = m["analysis"] if what == "analysis" else m["file"]
            if what == "file" and m.get("variants") and b.get("variant") not in (None, ""):
                rel = m["variants"][int(b["variant"])]["file"]          # the sample chosen on the card
            kind = "page" if (m.get("open") == "voila" and what == "file") else "notebook"
        else:
            kind = b.get("kind", "notebook")
        if not os.path.isfile(os.path.join(self.root, rel)) or ".." in rel.split("/"):
            raise web.HTTPError(404, rel)
        proposal = str(b.get("proposal") or "")
        if proposal and not proposal.isdigit():
            raise web.HTTPError(400, "proposal: digits")
        if kind == "page":
            url = "/voila/render/" + rel
            if proposal:                   # a free beamtime (free_beamtime_page.from_address): its proposal, a sample
                sample = re.sub(r"[^A-Za-z0-9_.-]", "", str(b.get("sample") or ""))
                url += f"?proposal={proposal}" + (f"&sample={sample}" if sample else "")
        else:
            url = "/notebooks/" + self.personal_copy(rel, proposal)
        if d and mode and self.progress():
            o = self.opened()
            o.setdefault(f"{d}:{mode}", datetime.datetime.now().isoformat(timespec="minutes"))
            os.makedirs(self.progress(), exist_ok=True)
            with open(os.path.join(self.progress(), "opened.json"), "w", encoding="utf-8") as f:
                json.dump(o, f)
        self.finish(json.dumps(dict(url=url, kind=kind)))

    def module(self, b):
        """The modules chosen of a modular experiment, in one page built for them and the options (modules.build,
        cached; her request of 2026-12-01), opened by Voila, at every code level (level 3: an editor in the page,
        code_editor.py, since 2026-12-02). module (optional): the section open first.
        The progress of each module (opened.json) is written by the page when its section is first opened."""
        import modules
        import module_page
        exp_id, mod = b.get("experiment", ""), b.get("module", "")
        if ".." in exp_id.split("/"):
            raise web.HTTPError(400, exp_id)
        exp = module_page.load_experiment(exp_id)
        chosen = [m for m in (b.get("modules") or []) if isinstance(m, str)] or None     # (none: all the modules)
        try:
            rel = modules.build(exp_id, chosen, b.get("options") or {})[0]
        except ValueError as e:
            raise web.HTTPError(400, str(e))
        url, kind = "/voila/render/" + rel + (f"?module={mod}" if mod else ""), "page"
        self.finish(json.dumps(dict(url=url, kind=kind, page=rel)))

    def personal_copy(self, rel, proposal=""):
        """The student's own copy of a notebook (made once, then kept), its relative paths made absolute. With a
        proposal (free beamtime, imported proposal): one copy per proposal, its number in place of "1000"."""
        import nbformat
        src = os.path.join(self.root, rel)
        ex_dir = os.path.dirname(src)
        instr_dir = os.path.dirname(os.path.dirname(ex_dir))
        who = user() or "guest"
        folder = f"{os.path.basename(instr_dir)}_{os.path.basename(ex_dir)}" + (f"_{proposal}" if proposal else "")
        dst_rel = f"work/{who}/{folder}/{os.path.basename(rel)}"
        dst = os.path.join(self.root, dst_rel)
        if not os.path.isfile(dst):
            nb = nbformat.read(src, as_version=4)
            # the copy is elsewhere (work/<user>/...): its paths go through TWIN_ROOT (set by this server for the
            # kernels), never through the folders of one computer
            root = 'os.environ.get("TWIN_ROOT", os.path.abspath("../../.."))'
            instr = os.path.basename(instr_dir)
            yml = os.path.relpath(os.path.join(ex_dir, "exercise.yml"), self.root).replace(os.sep, "/")
            for c in nb.cells:
                c.source = (c.source.replace('os.path.abspath("../../..")', root)
                            .replace('os.path.abspath("../..")', f'os.path.join({root}, "{instr}")')
                            .replace('"exercise.yml"', f'os.path.join({root}, "{yml}")'))
                if proposal and c.cell_type == "code":
                    c.source = c.source.replace('"1000"', f'"{proposal}"')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            nbformat.write(nb, dst)
        return dst_rel


class Proposal(Base):
    @web.authenticated
    def get(self):
        """The number a new free beamtime gets by default (shown, and editable, in the dialog of the app)."""
        import user_office
        self.finish(json.dumps(dict(next=user_office.next_free())))

    @web.authenticated
    def post(self):
        import user_office
        who = user()
        if not who:
            raise web.HTTPError(400, "sign in first")
        b = self.body()
        name = ""
        try:
            with open(os.path.join(run_root(), "progress", who, "account.json"), encoding="utf-8") as f:
                name = json.load(f).get("name", "")
        except (OSError, ValueError):
            pass
        try:
            p = user_office.create(b.get("instrument", ""), b.get("title", ""), who, kind=b.get("kind", "free"),
                                   proposal_id=b.get("proposal"), samples=b.get("samples") or [], owner_name=name)
        except ValueError as e:
            self.set_status(400)
            self.finish(json.dumps(dict(error=str(e))))
            return
        self.nicos_cache(p["instrument"], who)
        self.finish(json.dumps(p))

    @web.authenticated
    def delete(self):
        import shutil
        import user_office
        who = user()
        if not who:
            raise web.HTTPError(400, "sign in first")
        pid = self.get_argument("id", "")
        try:
            p = user_office.delete(pid, who)
        except ValueError as e:
            self.set_status(400)
            self.finish(json.dumps(dict(error=str(e))))
            return
        # its notebook (one copy per proposal, see Open.personal_copy) is put aside, not deleted
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        folder = os.path.join(self.root, "work", who, f"{p['instrument']}_free_beamtime_{p['id']}")
        put_aside = ""
        if os.path.isdir(folder):
            put_aside = os.path.join(run_root(), "progress", who, "_old", f"proposal_{p['id']}_{stamp}")
            os.makedirs(os.path.dirname(put_aside), exist_ok=True)
            shutil.move(folder, put_aside)
        self.nicos_cache(p["instrument"], who)
        self.finish(json.dumps(dict(deleted=p["id"], put_aside=put_aside)))

    @staticmethod
    def nicos_cache(instrument, who):
        import user_office
        try:                                       # NICOS (if open) reads its proposal cache again within a minute
            user_office.write_cache(instrument, os.path.join(run_root(), "nicos", f"cached_proposals_{instrument}.json"),
                                    who)
        except Exception:                          # noqa: BLE001 (written again when NICOS starts)
            pass


class Nicos(Base):
    @web.authenticated
    def get(self):
        """The step of the launch of NICOS on this computer (written by nicos/start_nicos.py), shown by the app."""
        try:
            with open(os.path.join(run_root(), "nicos", "launch_status.json"), encoding="utf-8") as f:
                st = json.load(f)
        except (OSError, ValueError):
            st = {"step": "", "state": "unknown", "time": 0}
        self.finish(json.dumps(st))

    @web.authenticated
    def post(self):
        instr = self.body().get("instrument", "")
        if instr not in ("odin", "loki"):
            raise web.HTTPError(400, "instrument: odin or loki")
        if os.environ.get("TWIN_APP_LOCAL"):          # windows of this computer
            try:                                       # already open (its daemon answers): nothing to start
                socket.create_connection(("localhost", 1301), timeout=1).close()
                self.finish(json.dumps(dict(where="desktop", already=True)))
                return
            except OSError:
                pass
            flags = 0
            if os.name == "nt":
                flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_BREAKAWAY_FROM_JOB
            cmd = [sys.executable, os.path.join(self.root, "container", "control_room_local.py"), "--instrument", instr]
            try:
                subprocess.Popen(cmd, cwd=self.root, creationflags=flags, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                subprocess.Popen(cmd, cwd=self.root, creationflags=flags & ~0x01000000, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            self.finish(json.dumps(dict(where="desktop")))
        else:                                          # the control room of the container (remote screen)
            with open(os.path.expanduser("~/.control_room_request"), "w") as f:
                f.write(instr)
            self.finish(json.dumps(dict(where="remote", url="/desktop/")))


class Handin(Base):
    @web.authenticated
    def get(self):
        who = user()
        if not who:
            raise web.HTTPError(400, "nobody signed in")
        buf = io.BytesIO()
        rr = run_root()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for f in glob.glob(os.path.join(rr, "progress", who, "*")):
                z.write(f, f"{who}/progress/{os.path.basename(f)}")
            for f in glob.glob(os.path.join(self.root, "work", who, "**", "*.ipynb"), recursive=True):
                if ".ipynb_checkpoints" not in f:
                    z.write(f, f"{who}/notebooks/" + os.path.relpath(f, os.path.join(self.root, "work", who)).replace(os.sep, "/"))
            for instr in ("odin", "loki"):
                f = os.path.join(rr, instr, who, "log.jsonl")
                if os.path.isfile(f):
                    z.write(f, f"{who}/measurements_{instr}.jsonl")
        name = f"{who}_{datetime.date.today().isoformat()}.zip"
        self.set_header("Content-Type", "application/zip")
        self.set_header("Content-Disposition", f'attachment; filename="{name}"')
        self.finish(buf.getvalue())


class BuilderPage(JupyterHandler):
    @web.authenticated
    def get(self):
        """The sample builder page: ODIN (index.html: a samplecraft scene) or LoKI (loki.html: particles in a solvent)."""
        page = "loki.html" if self.get_argument("instrument", "odin").lower() == "loki" else "index.html"
        root = os.path.abspath(os.path.expanduser(self.settings["server_root_dir"]))
        with open(os.path.join(root, "builder", page), encoding="utf-8") as f:
            self.set_header("Content-Type", "text/html; charset=utf-8")
            self.set_header("Cache-Control", "no-store")
            self.finish(f.read())


class BuilderStatic(web.StaticFileHandler):
    """The files of the page (its script, style, three.js): no secret in them."""
    def set_extra_headers(self, path):
        self.set_header("Cache-Control", "no-cache")


class BuilderApi(Base):
    """What the builder page asks: one function of builder_api.py per name, run in a thread (builds take seconds)."""
    POST = ("info", "load", "preview", "radiograph", "check", "sigmas", "catalogue_sigmas", "yaml", "parse", "save",
            "save_model", "fit_files", "fit_params", "fit_run", "fit_image")

    async def _run(self, f, *a, **k):
        import functools
        return await asyncio.get_event_loop().run_in_executor(None, functools.partial(f, *a, **k))

    @web.authenticated
    async def get(self, what):
        import builder_api as B
        if what != "thumb":
            raise web.HTTPError(404)
        a = lambda k, d="": self.get_argument(k, d)
        try:
            await self._run(B.warm)                    # the heavy modules once, before the threads compute
            if a("instrument", "odin") == "loki":
                import builder_loki as L
                png = await self._run(L.thumb, a("kind"), a("ref"), a("proposal"))
            else:
                png = await self._run(B.thumb, a("instrument", "odin"), a("kind"), a("ref"), a("proposal"))
        except Exception as e:                         # noqa: BLE001 (a picture: never an error page)
            self.log.warning("builder thumb %s: %s", a("ref"), e)
            raise web.HTTPError(404)
        self.set_header("Content-Type", "image/png")
        self.set_header("Cache-Control", "max-age=600")
        self.finish(png)

    @web.authenticated
    async def post(self, what):
        import builder_api as B
        d = self.body()
        ins, prop = d.get("instrument", "odin"), str(d.get("proposal", "") or "")
        await self._run(B.warm)                        # the heavy modules once, before the threads compute
        if ins == "loki":
            await self._loki(what, d, prop)
            return
        if what not in self.POST:
            raise web.HTTPError(404)
        rec, hol = d.get("recipe"), d.get("holder")
        try:
            if what == "info":
                out = await self._run(B.info, ins, prop, d.get("start", ""))
            elif what == "load":
                out = await self._run(B.load, ins, d.get("kind", "scratch"), d.get("ref", ""), prop)
            elif what == "preview":
                out = await self._run(B.preview, rec, hol, int(d.get("n", 56)), bool(d.get("grains", True)))
            elif what == "radiograph":
                out = await self._run(B.radiograph, rec, hol, float(d.get("lam", 3.0)), d.get("field_mm"))
            elif what == "check":
                out = dict(items=await self._run(B.check, rec, hol, d.get("field_mm")))
            elif what == "sigmas":
                out = dict(rows=await self._run(B.sigmas, rec, hol, tuple(d.get("lams", (1.8, 3.0)))))
            elif what == "catalogue_sigmas":
                out = dict(sigma=await self._run(B.catalogue_sigmas, float(d.get("lam", 3.0))))
            elif what == "yaml":
                out = dict(text=B.to_yaml(d.get("obj")))
            elif what == "parse":
                out = dict(obj=B.from_yaml(d.get("text", "")))
            elif what == "save":
                out = await self._run(B.save, ins, prop, d.get("name", ""), d.get("title", ""), d.get("description", ""),
                                      rec, hol)
            elif what == "fit_files":
                out = await self._run(B.fit_files, ins, prop)
            elif what == "fit_image":
                out = await self._run(B.fit_image, ins, prop, rec, hol, d.get("sample"), d.get("open_beam"), d.get("dark"))
            elif what == "fit_params":
                out = dict(params=B.fit_params(rec))
            elif what == "fit_run":
                out = await self._run(B.fit_run, ins, prop, rec, hol, d.get("sample"), d.get("open_beam"), d.get("dark"),
                                      d.get("roi", (-2, 2, -2, 2)), d.get("params", []))
            else:
                out = await self._run(B.save_model, ins, prop, d.get("model", ""), d.get("title", ""),
                                      d.get("description", ""), rec, hol)
        except (ValueError, KeyError, TypeError, OSError) as e:
            self.finish(json.dumps(dict(error=str(e))))
            return
        except Exception as e:                         # noqa: BLE001 (a recipe that samplecraft cannot build)
            self.log.exception("builder %s", what)
            self.finish(json.dumps(dict(error=f"{type(e).__name__}: {e}")))
            return
        self.finish(json.dumps(out))

    LOKI = ("info", "load", "view", "check", "save", "save_model", "download", "fit_files", "fit_params", "fit_run")

    async def _loki(self, what, d, prop):
        """The LoKI page (builder/loki.html): builder_loki.py, the state of the page in d["state"]."""
        import builder_loki as L
        if what not in self.LOKI:
            raise web.HTTPError(404)
        st = d.get("state")
        try:
            if what == "info":
                out = await self._run(L.info, prop, d.get("start", ""))
            elif what == "load":
                out = await self._run(L.load, d.get("kind", "scratch"), d.get("ref", ""), prop, d.get("text", ""))
            elif what == "view":
                out = await self._run(L.view, st)
            elif what == "check":
                out = dict(items=await self._run(L.check, st))
            elif what == "save":
                out = await self._run(L.save, prop, d.get("name", ""), d.get("title", ""), d.get("description", ""), st)
            elif what == "save_model":
                out = await self._run(L.save_model, prop, d.get("model", ""), d.get("title", ""),
                                      d.get("description", ""), st)
            elif what == "fit_files":
                out = await self._run(L.fit_files, prop)
            elif what == "fit_params":
                out = dict(params=L.fit_params(st))
            elif what == "fit_run":
                out = await self._run(L.fit_run, prop, st, d.get("sample"), d.get("solvent"), d.get("empty_beam"),
                                      d.get("params", []))
            else:
                out = dict(text=await self._run(L.download, d.get("title", ""), d.get("description", ""), st))
        except (ValueError, KeyError, TypeError, OSError) as e:
            self.finish(json.dumps(dict(error=str(e))))
            return
        except Exception as e:                         # noqa: BLE001
            self.log.exception("builder loki %s", what)
            self.finish(json.dumps(dict(error=f"{type(e).__name__}: {e}")))
            return
        self.finish(json.dumps(out))


class Finder(Base):
    """Which instrument for my sample? (the button of the hall): instrument_finder.py, run in a thread (a sample of
    the library is built once, up to ~20 s for a rock; then cached)."""
    async def _run(self, f, *a):
        return await asyncio.get_event_loop().run_in_executor(None, f, *a)

    @web.authenticated
    async def get(self):
        import instrument_finder as F
        self.finish(json.dumps(await self._run(F.options)))

    @web.authenticated
    async def post(self):
        import instrument_finder as F
        d = self.body()
        try:
            out = await self._run(F.analyze, d.get("sample") or {}, d.get("question", ""))
        except (ValueError, KeyError, TypeError) as e:
            out = dict(error=str(e))
        except Exception as e:                         # noqa: BLE001 (a sample the twin cannot build)
            self.log.exception("finder")
            out = dict(error=f"{type(e).__name__}: {e}")
        self.finish(json.dumps(out))


class Classes(Base):
    """The classes of the teacher (classes.py): the app shows them in the teacher view."""
    @staticmethod
    def classes():
        import classes
        return classes

    @web.authenticated
    def get(self, what=""):
        C = self.classes()
        if what == "live":
            self.finish(json.dumps(dict(rows=C.live(self.get_argument("code")), open=C.open_status(),
                                        rules=dict(stuck_tries=C.STUCK_TRIES, stuck_min=C.STUCK_MIN, idle_min=C.IDLE_MIN))))
            return
        if what == "preview":                      # the class tried as a student (classes.preview): ready yet?
            self.finish(json.dumps(dict(preview=C.preview_status())))
            return
        if what == "results":                      # the results of the class as an Excel file (classes.results_xlsx)
            self.set_header("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            self.finish(C.results_xlsx(self.get_argument("code")))
            return
        cls = C.classes()
        for c in cls:                              # students already in it: then only pages can be added
            c["n_students"] = len(C.students(c["code"]))
        # where the work of the students is kept (in the container: the Podman volume twin-data, not a folder of Windows)
        rr = C.run_root()
        where = (f"{rr}/progress and web_results" if not rr.startswith("/data") else
                 "the Podman volume twin-data: download the results to have them as a file")
        self.finish(json.dumps(dict(classes=cls, offer=C.offer(), grid=C.grid(), open=C.open_status(), where=where)))

    @web.authenticated
    def post(self, what=""):
        C, d = self.classes(), self.body()
        try:
            if what == "open":
                # in a container by default (class_container.py); "container": false only after the teacher has
                # confirmed opening without it (no engine on this computer)
                try:
                    out = C.open_class(d["code"], tunnel=bool(d.get("tunnel", True)),
                                       container=False if d.get("container") is False else None)
                except C.NeedsContainer as e:
                    out = dict(error=str(e), needs_container=True, url="https://podman-desktop.io")
            elif what == "close":
                out = dict(closed=C.close_class())
            elif what == "help":                   # the teacher has seen a call for help: cleared (class_ping.py)
                out = dict(cleared=C.clear_help(d.get("code", ""), d.get("student", "")))
            elif what == "preview":                # try the class being prepared as a student (port 7872, local)
                out = C.preview(d.get("title", ""), d.get("pages", []), identity=d.get("identity", "anonymous"),
                                settings=dict(power_mw=d.get("power_mw"), finder=bool(d.get("finder"))),
                                experiments=d.get("experiments"))
            elif what == "preview_close":
                out = dict(closed=C.close_preview())
            else:
                power = d.get("power_mw")
                make = (lambda *a, **k: C.update(d["code"], *a, **k)) if d.get("code") else C.new
                # the audience and the time of the class (the "Prepare a class" guide): kept with its settings
                out = make(d.get("title", ""), d.get("pages", []), identity=d.get("identity", "anonymous"),
                           settings=dict(power_mw=power, finder=bool(d.get("finder")),
                                         **{k: d[k] for k in ("audience", "minutes") if d.get(k)}),
                           note=d.get("note", ""), experiments=d.get("experiments"))
        except (ValueError, KeyError, OSError) as e:
            self.set_status(400)
            out = dict(error=str(e))
        self.finish(json.dumps(out))

    @web.authenticated
    def delete(self, what=""):
        try:
            self.classes().delete(self.get_argument("code"))
            self.finish(json.dumps(dict(deleted=True)))
        except (ValueError, OSError) as e:
            self.set_status(400)
            self.finish(json.dumps(dict(error=str(e))))


class SourcePower(Base):
    """The power of the source of the twin on this computer (chip "Source" of the top bar): every page and NICOS read
    it at each measurement, unless the class open on this computer fixes another one."""
    @web.authenticated
    def get(self):
        import source_power as sp
        self.finish(json.dumps(dict(power_mw=sp.current(), fixed_by=sp.fixed_by(), choices=sp.CHOICES)))

    @web.authenticated
    def post(self):
        import source_power as sp
        try:
            if sp.fixed_by():
                raise ValueError(f"the class \"{sp.fixed_by()}\" fixes the power ({sp.fixed_here():g} MW) while it is open")
            self.finish(json.dumps(dict(power_mw=sp.set_machine(self.body().get("power_mw")))))
        except (ValueError, TypeError, OSError) as e:
            self.set_status(400)
            self.finish(json.dumps(dict(error=str(e))))


def _jupyter_server_extension_points():
    return [{"module": "twin_app"}]


def _load_jupyter_server_extension(serverapp):
    base = serverapp.web_app.settings["base_url"]
    serverapp.web_app.add_handlers(".*$", [(url_path_join(base, "twin", p), h) for p, h in [
        ("catalogue", Catalogue), ("user", User), ("open", Open), ("reset", Reset), ("proposal", Proposal),
        ("nicos", Nicos), ("handin", Handin), ("classes", Classes), (r"classes/(\w+)", Classes), ("source_power", SourcePower), ("finder", Finder), ("builder", BuilderPage), (r"builder/api/(\w+)", BuilderApi)]])
    serverapp.web_app.add_handlers(".*$", [(url_path_join(base, "twin", "builder", "static", "(.*)"), BuilderStatic,
                                            {"path": os.path.join(os.path.abspath(os.path.expanduser(serverapp.root_dir)),
                                                                  "builder")})])
    # the twin root on the path of the server (quiz.py: the progress shown in the catalogue)
    root = os.path.abspath(os.path.expanduser(serverapp.root_dir))
    os.environ["TWIN_ROOT"] = root            # the kernels find the twin from the students' copies (work/<user>/...)
    if root not in sys.path:
        sys.path.insert(0, root)
    km = serverapp.kernel_manager
    if hasattr(km, "fill"):                    # kernels kept ready (twin_kernels.py): start filling now
        serverapp.io_loop.call_later(1.0, lambda: asyncio.ensure_future(km.fill()))
    serverapp.log.info("twin_app: /twin/ API of the app loaded")
