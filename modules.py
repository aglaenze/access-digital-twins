"""The modular experiments: builds the pages of the modules chosen for a class, and says what a class can offer.

    python modules.py offer                                         # the experiments, their modules and options
    python modules.py build odin/experiments/meteorite_water        # the default configuration (all modules)
    python modules.py build odin/experiments/meteorite_water --modules m3_tomography,m4_water --measure nicos \
                            --further --code 2
    python modules.py build loki/experiments/nanoparticle_size --samples batch_a,batch_b,batch_c

An experiment is a folder <instrument>/experiments/<name>/ with
  * experiment.yml: the experiment (client, mission, proposal, samples, catch-up) and its modules (id, title,
    learning goal, level, minutes, questions, "Going further" questions, data needs, generator);
  * kit.py: what the pages of the experiment share at run time (the instrument, the files of the proposal, the
    catch-up measurements, the true values of a sample, the "So far" figures);
  * one generator per module (m*.py, a function make(P) that adds the cells of the page to P);
  * samples/: samples of the experiment that are not in the library of the instrument (variants offered to choose).
Format: experiments/README.md.

build() writes ONE page for the modules chosen, <experiment>/pages/<configuration>/experiment.ipynb, the
configuration being a short name of the modules and options (the same choice gives the same folder: the page is made
once, then reused). The page has the sample mounting and the list of the modules at the top, then one section per
module (module_page.Experiment, Section): folded but the one to work on, run when opened (her request of 2026-12-01:
the modules of an exercise in one page). It is always a Voila page: at code level 3 the student writes the analysis
in an editor of the page (code_editor.py; until 2026-12-02 it was a notebook for JupyterLab).
"""
import argparse
import glob
import hashlib
import importlib.util
import json
import os
import sys

import re

import nbformat as nbf

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import module_page  # noqa: E402

# the difficulty of a module, in stars out of 3 (her request of 2026-12-11: no "level" shown in the modules)
LEVELS = {"HS": "Difficulty ★☆☆", "BSc": "Difficulty ★★☆", "MSc": "Difficulty ★★★"}
OPTIONS = dict(measure="panel", further=False, code=1, samples=None, audience="bsc")

SPEED, module_minutes = module_page.SPEED, module_page.module_minutes     # (the durations: module_page.py)
PAGE = "experiment.ipynb"      # the page of a configuration (all its modules)


# --------------------------------------------------------------------------- the pages, cell by cell
class Page:
    """What a module generator writes into (make(P)): text, deferred code, Python boxes, measuring step..."""

    def __init__(self, exp, mod, opt):
        self.exp, self.mod, self.opt = exp, mod, opt
        self.notebook = False        # (code level 3 was a notebook for JupyterLab until 2026-12-02: now in the page)
        self.cells = []
        self.section = False         # True: the cells of a module go into its section (M.md, M.run)
        self.chosen = None           # while a generator writes (build): the modules of the page, for _renum

    def _renum(self, s):
        """The module numbers of a text of a generator, read with those of the page (module_page.renumber_text)."""
        if not self.chosen:
            return s
        ids = [m["id"] for m in self.exp["modules"]]
        return module_page.renumber_text(s, ids, self.chosen, ids.index(self.mod["id"]) + 1)

    # plain pieces
    def md(self, s):
        s = self._renum(s.strip())
        if self.section:
            s = re.sub(r"(?m)^(#{1,5}) ", r"#\1 ", s)      # its headings one level below the title of the section
            if not self.notebook:                          # a Voila page: into the section, folded with it
                self.raw(f"M.md({s!r})")
                return
        self.cells.append(nbf.v4.new_markdown_cell(s))

    def raw(self, s):
        self.cells.append(nbf.v4.new_code_cell(s.strip()))

    def code(self, s):
        """A cell of the page: deferred until the page is ready (Voila); in a notebook, plain code after M.need()."""
        s = self._renum(s.strip())
        if self.notebook:
            self.raw("M.need()\n" + s)
        else:
            if "'''" in s:
                raise ValueError("a cell of a module page cannot contain ''' (it is wrapped in M.run)")
            self.raw("M.run(r'''\n" + s + "\n''')")

    def python(self, title, snippet):
        """Code level 2: the code that makes the figure or number above, folded (nothing at level 1)."""
        if int(self.opt["code"]) < 2:
            return
        if '"""' in snippet:
            raise ValueError('a Python box cannot contain """')
        self.code(f'M.python({title!r}, r"""\n{snippet.strip()}\n""")')

    def figure(self, name, caption="", max_width=1060):
        from nbfig import figure_cell
        c = figure_cell(name, self._renum(caption), max_width)
        if self.section and not self.notebook:
            self.raw(f"M.md({c.source!r})")
        else:
            self.cells.append(c)

    def further(self, intro, questions_code):
        """The "Going further" questions of the module: only when the teacher has switched them on."""
        if not self.opt["further"]:
            return
        self.md("### Going further\n\n" + intro)
        # numbered apart (X1, X2...: quiz.Quiz._new), so that the base questions keep their numbers either way
        body = "\n".join("    " + line for line in questions_code.strip("\n").splitlines())
        self.code("q.prefix = 'X'\ntry:\n" + body + "\nfinally:\n    q.prefix = 'Q'")

    def measure(self, panel_md, nicos_md):
        """The measuring step: the panel of the instrument in the page, or the steps in NICOS (the app only)."""
        if self.opt["measure"] == "nicos":
            self.md(nicos_md)
            self.code("M.kit.nicos_box(M)")
        else:
            self.md(panel_md)
            self.code("M.kit.panel(M)")

    def own(self, task_md, given, check, solution, name=None, title="Write your own analysis", timeout=None):
        """Code level 3: the task, then the editor of the page where the student writes the analysis (M.own,
        code_editor.py: the given lines already run, Run, the test of the result, the solution folded); below level 3,
        nothing. name: required when a module has more than one block (each keeps its own code)."""
        if int(self.opt["code"]) < 3:
            return
        self.md(f"### {title}\n\n" + task_md)
        self.code(f"M.own({given.strip()!r}, {check.strip()!r}, {solution.strip()!r}, name={name!r}, timeout={timeout!r})")


def _load_generator(exp, mod):
    path = os.path.join(exp["dir"], mod["generator"])
    spec = importlib.util.spec_from_file_location(f"gen_{exp['id']}_{mod['id']}", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _page_head(P, chosen):
    """The top of the page of several modules: title, role, mission, then the cell that makes its context (the sample
    mounting and the list of the modules)."""
    exp = P.exp
    mods = [m for m in exp["modules"] if m["id"] in chosen]
    total = sum(module_minutes(m, P.opt.get("audience", "bsc"), P.opt["further"]) for m in mods)
    P.md(f"""
# {exp['title']}

*{len(mods)} module{'s' if len(mods) > 1 else ''}, about {total} minutes in all.*

**Your role.** {' '.join(str(exp['role']).split())}
""")
    if exp.get("proposal"):
        # the proposal of the beamtime, once in the introduction before the modules (her remark of 2026-12-09: it was
        # in module 1 of the meteorite)
        pr = exp["proposal"]
        P.md(f"**Your beamtime.** Proposal {pr['id']}, accepted: *{pr['title']}*. All your measurements go to its "
             f"folder (`data/{exp['instrument']}/{pr['id']}/raw`), as at ESS.")
    if exp.get("context"):
        # the scientific context of the request and its references (experiment.yml: context, references), once at the
        # top of the page, whatever the modules chosen (her rule of 2026-12-02)
        refs = "".join(f"\n{k + 1}. {r}" for k, r in enumerate(exp.get("references") or []))
        # a figure inside the context: a paragraph {{figure name.png}} (her remark of 2026-12-17: the context of the
        # steel had no figure)
        from nbfig import figure_cell
        context = re.sub(r"\{\{figure ([\w.\-]+)\}\}", lambda m: figure_cell(m[1], "", 820).source,
                         str(exp["context"]).strip())
        if exp.get("summary"):
            # (2026-12-08, her remark "far too much reading"): a few lines and a figure, the full context folded
            P.md("## Why this request matters\n\n" + " ".join(str(exp["summary"]).split()))
            if exp.get("context_figure"):
                # a little smaller than the column (her remark of 2026-12-15: the figure of the question was very big)
                P.figure(exp["context_figure"], max_width=880)
            P.md("<details><summary><b>Read more: the science behind the request, and the references</b></summary>"
                 "\n\n" + context + (f"\n\n**References**\n{refs}" if refs else "")
                 + "\n\n</details>")
        else:
            P.md("## Why this request matters\n\n" + context
                 + (f"\n\n**References**\n{refs}" if refs else ""))
    quizzes = {m["id"]: quiz_of(exp, m["id"]) for m in mods}
    opts = dict(measure=P.opt["measure"], further=bool(P.opt["further"]), code=int(P.opt["code"]),
                samples=P.opt["samples"] or ([exp["samples"]["default"]] if exp.get("samples") else []),
                notebook=P.notebook)
    opts["sample_choice"] = len(opts["samples"]) > 1
    P.raw(f"""
import os, sys, warnings
warnings.filterwarnings("ignore")
_r = os.path.abspath(".")
while not os.path.isfile(os.path.join(_r, "module_page.py")):      # the root of the twins (twin/)
    _r = os.path.dirname(_r)
sys.path[:0] = [_r, os.path.join(_r, "{exp['instrument']}")]
import numpy as np
import matplotlib.pyplot as plt
import ipywidgets as w
from IPython.display import display, Markdown, clear_output
import live_view
from page_output import into, collapsed
import module_page
import quiz
X = module_page.Experiment("{exp['rel']}", {chosen!r}, {quizzes!r}, {opts!r})
X.start()
""")
    sheet = (exp.get("proposal") or {}).get("sheet")
    if sheet and P.opt["measure"] == "nicos":
        # a beamtime (measured in NICOS): the proposal accepted, in the format of the NNSP school (sections 0-7), folded,
        # as the beamtime of the former pages showed it (experiment.yml: proposal.sheet)
        P.raw(f"import nb_tools; nb_tools.proposal({sheet!r})")


def _section_head(P, k, chosen):
    """The top of the section of a module: (notebook) its title, then its goal, what it teaches, and the So far box
    when the module just before it in the experiment is not in the page."""
    exp, mod = P.exp, P.mod
    pos = chosen.index(mod["id"]) + 1
    if P.notebook:
        P.cells.append(nbf.v4.new_markdown_cell(
            f"## Module {pos} of {len(chosen)}: {mod['title']}\n\n*About {mod['minutes']} minutes. "
            f"{LEVELS.get(mod['level'], mod['level'])}.*"))
    P.raw(f'M = X.section("{mod["id"]}")\nq = M.q')
    P.section = True
    ren = lambda t: module_page.renumber_text(t, [m["id"] for m in exp["modules"]], chosen, k + 1)
    learn = "".join(f"\n- {ren(x)}" for x in mod.get("learn", []))
    # the inquiry cycle (her request of 2026-12-18, ILOs and IBSE): the question of the module first, then what it
    # does, then its intended learning outcomes, written as what the student can do (learn: verbs; assess: the
    # questions that check each one, tools/check_alignment.py), then the first guess (inquiry.py)
    head = "By the end of this module, you can:" if mod.get("assess") else "What you will learn:"  # introductions: not ILOs
    quest = f"**Your question.** {ren(' '.join(str(mod['question']).split()))}\n\n" if mod.get("question") else ""
    P.md(f"""
*{LEVELS.get(mod['level'], mod['level'])}.*

{quest}**This module.** {ren(' '.join(str(mod['goal']).split()))}

**{head}**{learn}
""")
    h = mod.get("hypothesis")
    if h:
        P.code(f"import inquiry; inquiry.hypothesis(M, {' '.join(str(h['prompt']).split())!r}, {list(h['options'])!r})")
    ids = [m["id"] for m in exp["modules"]]
    if k > 0 and ids[k - 1] not in chosen:
        # what was done before: 3-4 lines and a figure, from the earlier modules of the experiment (a code cell: its
        # numbers are those of the sample mounted, M.truth)
        P.code(f'M.so_far({" ".join(str(mod["so_far"]).split())!r})')


def _section_end(P, k, chosen):
    """The end of a module (her request of 2026-12-10: mark the step): what the student has so far and what is still
    open (experiment.yml: modules[].conclusion: show (a code cell, optional), known, open), then the handover to the
    next module (conclusion.next: who, text) only when the module right after it in the experiment is in the page."""
    end = P.mod.get("conclusion")
    if not end:
        return
    pos = chosen.index(P.mod["id"]) + 1
    P.md(f"### End of module {pos}: what you have so far")
    h = P.mod.get("hypothesis")
    if h:                                          # the first guess judged against the results (inquiry.py)
        P.code(f"import inquiry; inquiry.reflect(M, {list(h.get('evidence') or [])!r})")
    if end.get("show"):
        P.code(end["show"])
    ren = lambda t: module_page.renumber_text(t, [m["id"] for m in P.exp["modules"]], chosen, k + 1)
    li = lambda xs: "".join(f"<li>{ren(x)}</li>" for x in xs or [])
    P.md("<div style='display:flex;gap:14px;flex-wrap:wrap;font-size:14px'>"
         "<div style='flex:1 1 260px;background:#E9F6EE;border-radius:8px;padding:8px 14px'><b>What you know</b>"
         f"<ul style='margin:4px 0'>{li(end.get('known'))}</ul></div>"
         "<div style='flex:1 1 260px;background:#FDF3DC;border-radius:8px;padding:8px 14px'><b>What you do not know "
         f"yet</b><ul style='margin:4px 0'>{li(end.get('open'))}</ul></div></div>")
    ids = [m["id"] for m in P.exp["modules"]]
    nxt = end.get("next")
    if nxt and k + 1 < len(ids) and ids[k + 1] in chosen:
        text, who = ren(" ".join(str(nxt["text"]).split())), nxt.get("who", "Maja")
        P.code(f"(M.kit.maja if hasattr(M.kit, 'maja') else (lambda t, w: M.md(f'**{{w}}:** {{t}}')))({text!r}, {who!r})")


def quiz_of(exp, module_id):
    """The name of the questions of a module (quiz.Quiz(name): the files of its answers), e.g. odin_meteorite_water_m3."""
    return f"{exp['instrument']}_{exp['id']}_{module_id.split('_')[0]}"


def grade_choice(exp, grade):
    """What a student of a grade (bsc, msc, beamtime) gets in the catalogue of the app outside a class: (modules,
    options), from grades: of experiment.yml (default: all the modules, the default options)."""
    g = dict((exp.get("grades") or {}).get(grade) or {})
    preset = g.pop("preset", None)
    ids = [m["id"] for m in exp["modules"]]
    mods = (exp.get("presets") or {}).get(preset, {}).get("modules") if preset else None
    return [m for m in ids if m in (mods or ids)], {k: v for k, v in g.items() if k in OPTIONS}


def _tail(P):
    """The end of the page, once for all its modules (her request of 2026-11-27): the results of every module, then one
    Submit (module_page.Experiment.results / .submit; each module keeps its own record for the catalogue and the
    classes)."""
    P.mod, P.section = None, False
    P.md("## Your results\n\nYour score on the questions of each module of this page, and a report to download.")
    P.raw("X.results()")
    # (no free block "My own analysis" here: her remark of 2026-12-08, it belongs to the beamtime pages)
    P.md("## Submit\n\nWhen you are done, tell what you thought of these modules and submit your work: one file for "
         "the whole page.")
    P.raw("X.submit();")


def normalize(exp, modules=None, options=None):
    opt = dict(OPTIONS, **(options or {}))
    ids = [m["id"] for m in exp["modules"]]
    chosen = [m for m in ids if m in (modules or ids)]
    if opt["measure"] not in ("panel", "nicos"):
        raise ValueError("measure: panel or nicos")
    if int(opt["code"]) not in (1, 2, 3):
        raise ValueError("code: 1, 2 or 3")
    smp = exp.get("samples") or {}             # (none: a presentation, the introduction of an instrument)
    allowed = set(smp.get("library", {})) | ({smp["default"]} if smp else set())
    if opt["samples"]:
        bad = [s for s in opt["samples"] if s not in allowed]
        if bad:
            raise ValueError(f"samples not offered by this experiment: {bad}; offered: {sorted(allowed)}")
    opt["further"] = bool(opt["further"])
    if opt.get("audience") not in SPEED:
        opt["audience"] = "bsc"
    # no code in the modules (her decision of 2026-12-08: the levels 2 "Show this in Python" and 3 "Write your own
    # analysis" are dropped): every page is built at level 1, whatever an older class or link asked for
    opt["code"] = 1
    return chosen, opt


def config_id(exp, chosen, opt):
    key = json.dumps(dict(modules=chosen, **opt), sort_keys=True)
    ids = [m["id"] for m in exp["modules"]]
    if chosen == ids and opt == normalize(exp)[1]:
        return "default"
    return hashlib.sha1(key.encode()).hexdigest()[:10]


def _sources(exp, chosen):
    files = [os.path.join(exp["dir"], "experiment.yml"), os.path.join(exp["dir"], "kit.py"), __file__,
             module_page.__file__]
    files += [os.path.join(exp["dir"], m["generator"]) for m in exp["modules"] if m["id"] in chosen]
    return max(os.path.getmtime(f) for f in files)


def build(exp_dir, modules=None, options=None, force=False):
    """Writes (or reuses) the page of the modules chosen, with the options; returns [its path] (relative to the
    repository, as classes.py and Voila want it). A module of it is "<path>#<module id>" for the classes (module_path)."""
    exp = module_page.load_experiment(exp_dir)
    chosen, opt = normalize(exp, modules, options)
    cid = config_id(exp, chosen, opt)
    out_dir = os.path.join(exp["dir"], "pages", cid)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, PAGE)
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    if force or not os.path.isfile(path) or os.path.getmtime(path) < _sources(exp, chosen):
        P = Page(exp, None, opt)
        _page_head(P, chosen)
        for k, mod in enumerate(exp["modules"]):
            if mod["id"] not in chosen:
                continue
            P.mod, P.section = mod, False
            _section_head(P, k, chosen)
            P.chosen = chosen                 # (only what the generator writes is renumbered)
            try:
                _load_generator(exp, mod).make(P)
            finally:
                P.chosen = None
            _section_end(P, k, chosen)
        _tail(P)
        nb = nbf.v4.new_notebook()
        for c in P.cells:
            if c.cell_type == "code":
                c.metadata["jupyter"] = {"source_hidden": not P.notebook or c.source.startswith(
                    ("M.run", "import os", "M = X.section", "M.md("))}
                if P.notebook and "# your code here" not in c.source:
                    c.metadata["editable"] = False
                    c.metadata["deletable"] = False
        if not P.notebook:
            # the languages (i18n.py, 2026-12-18): a markdown cell is shown by the kernel, translated; the first cell
            # finds the twins and starts the translation (before the title)
            boot = ("import os, sys\n_r = os.path.abspath('.')\n"
                    "while not os.path.isfile(os.path.join(_r, 'i18n.py')):\n    _r = os.path.dirname(_r)\n"
                    "sys.path.insert(0, _r)\nimport i18n\ni18n.install()")
            cells = [nbf.v4.new_code_cell(boot)]
            for c in P.cells:
                if c.cell_type == "markdown":
                    c = nbf.v4.new_code_cell(f"i18n.md({c.source!r})")
                    c.metadata["jupyter"] = {"source_hidden": True}
                cells.append(c)
            cells[0].metadata["jupyter"] = {"source_hidden": True}
            P.cells = cells
        nb["cells"] = P.cells
        nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        nb["metadata"]["twin"] = dict(experiment=exp["rel"], modules=chosen, options=opt,
                                      open="lab" if P.notebook else "voila")
        nbf.write(nb, path)
    with open(os.path.join(out_dir, "configuration.json"), "w", encoding="utf-8") as f:
        json.dump(dict(experiment=exp["rel"], modules=chosen, options=opt, pages=[rel],
                       minutes=sum(module_minutes(m, opt.get("audience", "bsc"), opt["further"])
                                   for m in exp["modules"] if m["id"] in chosen)), f, indent=1)
    return [rel]


def module_path(page, module_id):
    """The address of one module in a page of several: "<page>#<module id>" (the classes follow each module)."""
    return f"{page}#{module_id}"


# --------------------------------------------------------------------------- what a class can offer
def experiments():
    return [module_page.load_experiment(os.path.dirname(f))
            for f in sorted(glob.glob(os.path.join(ROOT, "*", "experiments", "*", "experiment.yml")))]


def _code3_in_class():
    """Whether a class may give code level 3 (the students' code runs on the server of the class: only when the
    classes run in the container, classes.code3_in_class)."""
    try:
        import classes
        return bool(classes.code3_in_class())
    except Exception:                               # noqa: BLE001
        return False


def beamtime_of(e):
    """The beamtime of an experiment (the app's "Beamtime", 2026-12-08): the page of the free beamtime of its
    instrument in its beamtime form (gen_free_beamtime_class.py: <NAME>_beamtime_class.ipynb), on the proposal of the
    experiment, accepted and read-only (proposal.md next to experiment.yml: free_beamtime_page.accepted_proposal).
    None without a proposal.md."""
    p = e.get("proposal") or {}
    if not p.get("id") or not os.path.isfile(os.path.join(ROOT, e["rel"], "proposal.md")):
        return None
    name = {"odin": "ODIN", "loki": "LoKI"}.get(e["instrument"])
    page = f"{e['instrument']}/exercises/free_beamtime/{name}_beamtime_class.ipynb"
    return dict(proposal=str(p["id"]), title=p.get("title", ""), page=page) if name else None


def offer_modules():
    """What a class can be given, per experiment (for the class wizard): its modules (with level, minutes, questions,
    "Going further", data needs), the samples a teacher may offer, the presets, and the options."""
    out = []
    for e in experiments():
        smp = e.get("samples") or {}           # (none: a presentation, the introduction of an instrument)
        lib = smp.get("library", {})
        out.append(dict(
            id=e["rel"], instrument=e["instrument"], title=e["title"], short=e.get("short", ""),
            exercise=e.get("exercise"), mission=" ".join(str(e["mission"]).split()), story=e.get("story") or {},
            modules=[dict(id=m["id"], title=m["title"], goal=" ".join(str(m["goal"]).split()), level=m["level"],
                          level_name=LEVELS.get(m["level"], m["level"]), minutes=m["minutes"], quiz=quiz_of(e, m["id"]),
                          minutes_by={a: [module_minutes(m, a), module_minutes(m, a, True)] for a in SPEED},
                          questions=m.get("questions", []), further=m.get("further", []),
                          needs=m.get("needs", []), measures=bool(m.get("measures"))) for m in e["modules"]],
            grades={g: dict(zip(("modules", "options"), grade_choice(e, g))) for g in ("bsc", "msc", "beamtime")},
            samples=[dict(id=n, label=v.get("label", n)) for n, v in lib.items()] or
                    ([dict(id=smp["default"], label=smp["default"])] if smp else []),
            default_sample=smp.get("default"), kind=e.get("kind", "experiment"), beamtime=beamtime_of(e),
            presets=e.get("presets", {}),
            options=dict(measure=["panel", "nicos"], nicos_needs_app=True, code=[1, 2, 3], code3_in_class=_code3_in_class(),
                         further=[False, True])))
    return out


def _main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("offer")
    b = sub.add_parser("build")
    b.add_argument("experiment")
    b.add_argument("--modules", default="")
    b.add_argument("--preset", default="")
    b.add_argument("--measure", default="panel")
    b.add_argument("--further", action="store_true")
    b.add_argument("--code", type=int, default=1)
    b.add_argument("--samples", default="")
    b.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "offer":
        for e in offer_modules():
            print(f"{e['id']}: {e['title']}  ({sum(m['minutes'] for m in e['modules'])} min in all)")
            for m in e["modules"]:
                print(f"   {m['id']:22s} {m['level']:4s} {m['minutes']:3d} min  {m['title']}"
                      + (f"   needs {', '.join(m['needs'])}" if m["needs"] else ""))
            print("   samples:", ", ".join(s["id"] for s in e["samples"]), "| presets:", ", ".join(e["presets"]))
        return
    exp = module_page.load_experiment(a.experiment)
    mods = a.modules.split(",") if a.modules else None
    if a.preset:
        mods = exp["presets"][a.preset]["modules"]
    opts = dict(measure=a.measure, further=a.further, code=a.code, samples=a.samples.split(",") if a.samples else None)
    for p in build(a.experiment, mods, opts, force=a.force):
        print(p)


if __name__ == "__main__":
    _main(sys.argv[1:])
