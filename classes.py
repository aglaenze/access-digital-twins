"""The classes of a teacher: which pages the students may open, and how the class is followed.

A class is prepared by the teacher (the app, teacher view; or this module), then opened from the teacher's computer
(web_class.py --class <code>): the students get one link, which opens a start page with only the pages of the class.
No server yet: everything runs on the teacher's computer, reached by the students through a tunnel. The access is a
convenience, not a protection (the code of the class is in the link).

A class is one file, TWIN_RUN_ROOT/classes/<code>.json:

    code       8 characters, drawn at creation, in the link of the students
    title      shown on the start page of the students
    identity   "anonymous" (no name asked) or "named" (each student types a name before starting: a graded class)
    pages      the pages the students may open, each an id of offer(): "<instrument>/<exercise>/<level>", or a module
               of a modular experiment (modules.py): "<instrument>/experiments/<experiment>/<module>"
    experiments  the modular experiments of the class: {experiment: {modules, options, pages: {module: path}}}, the
               options set by the teacher per experiment (further, code 1-2, or 3 in the container, samples; measure: the panel, as a class
               serves web pages) and the pages built for them (modules.build: experiment/pages/<configuration>/)
    settings   what the teacher fixes for the whole class: power_mw (power of the source, MW, 2, 3 or 5: always fixed,
               so that all the students of the class measure with the same source; source_power.py); audience
               (class, bsc, msc, beamtime) and minutes (time available), from the guide "Prepare a class" of the app;
               finder: the button "Which instrument for my sample?" on the start page (instrument_finder.py; may be
               switched on or off even once students have worked in the class)
    created, note

Only the pages that a browser can show alone are offered (Voila: the guided pages, the introductions, the class
pages, the free beamtime of each instrument: free_beamtime_page.py); the notebooks (MSc) and the beamtimes (NICOS) need
a server per student: later (grid() already shows them, grayed). The teacher can try a class as a student before
giving it (preview(): port 7872, local only, the open class untouched).

    python classes.py offer                                 the pages that can be given to a class
    python classes.py new "<title>" <page id> ... [--named] [--power 2]
    python classes.py list
    python classes.py live <code>                           where each student is, now
"""
import datetime
import glob
import json
import os
import re
import secrets
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IDENTITIES = ("anonymous", "named")
LEVEL_NAMES = {"all": "Introduction", "bsc": "Trainee (guided page)", "class": "Class session",
               "free": "Free beamtime (web page)"}
# the free beamtime of a class (gen_free_beamtime_class.py, free_beamtime_page.py): one web page per instrument
FREE = {"odin": "odin/exercises/free_beamtime/ODIN_free_beamtime_class.ipynb",
        "loki": "loki/exercises/free_beamtime/LoKI_free_beamtime_class.ipynb"}
FREE_DURATION = "2 hours or more"
# the columns of the table of the pages (grid()): the levels of the catalogue, in the order of the app
COLUMNS = [("class", "Class session", "A short page for a lecture or a lab session"),
           ("bsc", "Trainee · BSc", "Guided web page: measure, then answer"),
           ("msc", "Method scientist · MSc", "Notebook with method choices"),
           ("beamtime", "Beamtime", "The student plans and measures (NICOS, or a free beamtime page)")]
NOT_YET = "not in a class yet"

# the live follow-up of a class (live()): when is a student "stuck" on a question, "idle"
STUCK_TRIES = 3          # stuck: at least this many wrong tries on the same question, still not right, answer not shown
STUCK_MIN = 8            # ... or more than this many minutes on the same question (since its first try, while it is
                         # the last question the student touched), still not right, answer not shown, while the student
                         # is still active (not idle): a student who left is idle, not stuck
IDLE_MIN = 10            # idle: nothing done (answer, measurement, page opened) for more than this many minutes
# The state of a row, in this order (2026-11-30): needs help, submitted, idle, stuck, gave up, working. Idle before
# stuck: a student who stopped in the middle of a question is shown idle (the question is in "At"; in "Stuck on" too
# after STUCK_TRIES wrong tries).


def run_root():
    return os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))


def folder():
    return os.path.join(run_root(), "classes")


def _yaml(path):
    import yaml
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _quiz_name(page):
    """The name of the questions of a page (quiz.Quiz("<name>") in its notebook): the file of its answers."""
    names = _quiz_names(page)
    return names[0] if names else None


def _quiz_names(page):
    """The names of the questions of a page: one, or one per module of a page of several modules (modules.build:
    the modules in its metadata)."""
    try:
        with open(os.path.join(HERE, page.split("#")[0]), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    try:
        tw = json.loads(text).get("metadata", {}).get("twin", {})
        if tw.get("experiment") and tw.get("modules"):
            import modules
            import module_page
            exp = module_page.load_experiment(tw["experiment"])
            # (a page of one module, built before 2026-12-01: "module" in its metadata)
            return [modules.quiz_of(exp, m) for m in ([tw["module"]] if tw.get("module") else tw["modules"])]
    except (ValueError, OSError, AttributeError):
        pass
    m = re.search(r'quiz\.Quiz\(\\?"([A-Za-z0-9_]+)\\?"', text)
    return [m.group(1)] if m else []


def offer():
    """The pages that can be given to a class, in the order of the catalogue: [{id, instrument, exercise, level,
    level_name, title, short, page, what, mission, duration, quiz}]. From the exercise.yml files: the modes opened by
    Voila (open: voila), and the class pages (class_page: in exercise.yml)."""
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, "*", "exercises", "*", "exercise.yml"))):
        d = _yaml(f)
        if d.get("status", "ready") != "ready":
            continue
        instr = d.get("instrument") or f.replace("\\", "/").split("/")[-4]
        ex = os.path.basename(os.path.dirname(f))
        modes = dict(d.get("modes") or {})
        if d.get("class_page"):
            modes["class"] = dict(d["class_page"], open="voila")
        for level, m in modes.items():
            if (m or {}).get("open") != "voila":
                continue
            # a page per sample when the exercise offers several (variants: the student chooses on the card of the
            # app; here the teacher chooses which ones the class gets)
            variants = m.get("variants") or [dict(label="", file=m.get("file", ""))]
            for k, v in enumerate(variants):
                if not os.path.isfile(os.path.join(HERE, v.get("file", ""))):
                    continue
                title = m.get("title") or d.get("title", ex)
                # its client in the story (STORY.md): the entry of this sample, else the first one
                st = d.get("story") or []
                st = st if isinstance(st, list) else [st]
                one = next((x for x in st if x.get("variant") == k), None) or next((x for x in st if "variant" not in x), None)                     or (st[0] if st else {})
                out.append(dict(id=f"{instr}/{ex}/{level}" + (f"-{k + 1}" if len(variants) > 1 else ""),
                                instrument=instr, exercise=ex, level=level, level_name=LEVEL_NAMES.get(level, level),
                                title=f"{title}: {v['label']}" if v.get("label") else title,
                                short=d.get("short", ""), page=v["file"], what=m.get("what", ""),
                                mission=" ".join(str(m.get("mission") or d.get("question", "")).split()),
                                duration=m.get("duration", ""), introduction=d.get("kind") == "introduction",
                                quiz=_quiz_name(v["file"]), thread=one.get("thread", ""), client=one.get("client", "")))
    # the free beamtime of each instrument (no exercise.yml: a page of its own, for the classes only)
    for instr, page in FREE.items():
        if os.path.isfile(os.path.join(HERE, page)):
            name = {"odin": "ODIN", "loki": "LoKI"}.get(instr, instr.upper())
            out.append(dict(id=f"{instr}/free_beamtime/free", instrument=instr, exercise="free_beamtime", level="free",
                            level_name=LEVEL_NAMES["free"], title=f"Free beamtime on {name}", short="Free beamtime",
                            page=page, what="Each student asks their own question, gets their own proposal, chooses "
                                            "samples of the library and measures with the panel of the instrument.",
                            mission="Your own question: write it and your plan, then measure and answer it.",
                            duration=FREE_DURATION, introduction=False, quiz=None, thread="instrument",
                            client="Your own team"))      # an own question: the client is our own team
    # the modules of the modular experiments (modules.py, experiments/README.md): one page each, "<experiment>/<module>";
    # the page given here is that of the default configuration, a class gets the pages built for its options (new())
    out += module_offer()
    # the introductions first, then the class pages, then the exercises (their modules after them), the free beamtime
    # last
    rank = lambda p: (p["instrument"], 0 if p["introduction"] else (1 if p["level"] == "class" else
                                                                     3 if p["level"] == "free" else 2), p["exercise"])
    return sorted(out, key=rank)


MODULE = "module"            # the level of the module pages in offer()
MODULE_NAME = "Module (new)"


def experiments():
    """The modular experiments (modules.offer_modules()), or [] if they cannot be read."""
    try:
        import modules
        return modules.offer_modules()
    except Exception:                       # noqa: BLE001 (a broken experiment must not break the classes)
        return []


def _experiment_files():
    """The experiment.yml of the modular experiments (as read by module_page.load_experiment)."""
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, "*", "experiments", "*", "experiment.yml"))):
        try:
            out.append(_yaml(f))
        except Exception:                   # noqa: BLE001
            pass
    return out


def module_offer():
    """The module pages that can be given to a class, as offer() entries (level "module"), with experiment, module,
    number (k of n in the whole experiment), module_level (HS, BSc, MSc), minutes."""
    out = []
    for e in experiments():
        ex = os.path.basename(e.get("exercise") or e["id"])
        st = e.get("story") or {}
        n = len(e["modules"])
        for k, m in enumerate(e["modules"]):
            page = f"{e['id']}/pages/default/experiment.ipynb#{m['id']}"      # (modules.module_path)
            out.append(dict(id=f"{e['id']}/{m['id']}", instrument=e["instrument"], exercise=ex, level=MODULE,
                            level_name=MODULE_NAME, title=f"{e['title']} · {m['title']}", short=e.get("short", ""),
                            page=page, what=m["goal"], mission=e["mission"], duration=f"{m['minutes']} min",
                            introduction=False, quiz=m["quiz"], thread=st.get("thread", ""), client=st.get("client", ""),
                            experiment=e["id"], experiment_title=e["title"], module=m["id"], module_title=m["title"],
                            number=k + 1, of=n, module_level=m["level"], minutes=m["minutes"]))
    return out


def minutes(duration):
    """A duration of exercise.yml in minutes ("40 min", "about 45 min", "2 hours", "1 day": 8 hours), or None."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*(min|hour|h\b|day)", str(duration or ""))
    if not m:
        return None
    return round(float(m.group(1)) * {"min": 1, "hour": 60, "h": 60, "day": 480}[m.group(2)])


def grid():
    """The table of the pages that the teacher ticks (the dialog of a class): per instrument, the introductions on top,
    then one row per request (exercise) with one column per level (COLUMNS), and the free beamtime last. Every cell
    gives its format and duration; the cells that a class cannot give yet (the MSc notebooks, the beamtimes with NICOS:
    they need a server per student) are there too, with offered False and why, so that the table has its final shape.

    [{instrument, columns: [{key, name, help}], intros: [cell], rows: [{exercise, title, short, number, client, thread,
      cells: {level: [cell, one per sample variant]}}]}], cell = {id (None if not offered), offered, label, variant,
      duration, minutes, what, why, title}"""
    offered = {(p["instrument"], p["exercise"], p["level"], p["page"]): p for p in offer()}
    by_instr = {}
    for f in sorted(glob.glob(os.path.join(HERE, "*", "exercises", "*", "exercise.yml"))):
        d = _yaml(f)
        if d.get("status", "ready") != "ready":
            continue
        instr = d.get("instrument") or f.replace("\\", "/").split("/")[-4]
        ex = os.path.basename(os.path.dirname(f))
        g = by_instr.setdefault(instr, dict(instrument=instr, intros=[], rows=[],
                                            columns=[dict(key=k, name=n, help=h) for k, n, h in COLUMNS]))
        modes = dict(d.get("modes") or {})
        if d.get("class_page"):
            modes["class"] = dict(d["class_page"], open="voila")
            modes["class"].setdefault("label", "Class page")
        st = d.get("story") or []
        st = st if isinstance(st, list) else [st]
        row = dict(exercise=ex, title=d.get("title", ex), short=d.get("short", ""), number=str(d.get("number", "")),
                   # one experiment for several clients (one_request: exercise 7): all of them, once each
                   client=(" + ".join(dict.fromkeys(x.get("client", "").split(" · ")[0] for x in st))
                           if d.get("one_request") else (st[0] if st else {}).get("client", "")),
                   thread=(st[0] if st else {}).get("thread", ""),
                   # a request given in modules only (modules_only: true, its former pages removed): its modules row
                   cells={}, modules_only=bool(d.get("modules_only")))
        for level, m in modes.items():
            m = m or {}
            variants = m.get("variants") or [dict(label="", file=m.get("file", ""))]
            cells = []
            for v in variants:
                p = offered.get((instr, ex, level, v.get("file", "")))
                why = "" if p else (NOT_YET + (": a notebook needs a server per student" if level == "msc" else
                                               ": NICOS needs a server per student" if level == "beamtime" else ""))
                cells.append(dict(id=p["id"] if p else None, offered=bool(p), label=m.get("label", ""),
                                  variant=v.get("label", ""), duration=m.get("duration", ""),
                                  minutes=minutes(m.get("duration")), what=m.get("what", ""), why=why,
                                  title=p["title"] if p else row["title"]))
            row["cells"][level] = cells
        if d.get("kind") == "introduction":
            g["intros"] += [dict(c, title=row["title"]) for c in row["cells"].get("all", [])]
            g.setdefault("intro_exercises", []).append(ex)
        else:
            g["rows"].append(row)
    for instr, page in FREE.items():
        p = offered.get((instr, "free_beamtime", "free", page))
        if instr in by_instr:
            by_instr[instr]["rows"].append(dict(
                exercise="free_beamtime", title="Free beamtime: their own question", short="Free beamtime", number="",
                client="Your own team", thread="instrument", free=True,
                cells={"beamtime": [dict(id=p["id"] if p else None, offered=bool(p), label="Free beamtime web page",
                                         variant="", duration=FREE_DURATION, minutes=minutes(FREE_DURATION),
                                         what=p["what"] if p else "", why="" if p else NOT_YET,
                                         title=p["title"] if p else "Free beamtime")]}))
    # the modular experiments: under the row of the exercise they come from (a row of their own otherwise), the modules
    # that the teacher ticks (any subset), the ready-made selections, the samples and options of the class wizard
    mods = {}
    for p in offer():
        if p["level"] == MODULE:
            mods.setdefault(p["experiment"], []).append(p)
    for e in experiments():
        pages = mods.get(e["id"], [])
        if not pages:
            continue
        ex = os.path.basename(e.get("exercise") or e["id"])
        g = by_instr.setdefault(e["instrument"], dict(instrument=e["instrument"], intros=[], rows=[],
                                                      columns=[dict(key=k, name=n, help=h) for k, n, h in COLUMNS]))
        intro = ex in g.get("intro_exercises", [])     # the introduction in modules: THE introduction row (2026-12-04)
        row = {} if intro else next((r for r in g["rows"] if r["exercise"] == ex), None)
        if row is None:
            st = e.get("story") or {}
            row = dict(exercise=ex, title=e["title"], short=e.get("short", ""), number="", client=st.get("client", ""),
                       thread=st.get("thread", ""), cells={})
            g["rows"].append(row)
        by_mod = {p["module"]: p for p in pages}
        row["experiment"] = dict(
            id=e["id"], title=e["title"], mission=e["mission"],
            modules=[dict(id=by_mod[m["id"]]["id"], module=m["id"], number=k + 1, title=m["title"], goal=m["goal"],
                          level=m["level"], level_name=m["level_name"], minutes=m["minutes"], needs=m["needs"],
                          further=m["further"], measures=m["measures"])
                     for k, m in enumerate(e["modules"]) if m["id"] in by_mod],
            presets=[dict(key=k, label=v.get("label", k), ids=[f"{e['id']}/{m}" for m in v.get("modules", [])],
                          minutes=sum(m["minutes"] for m in e["modules"] if m["id"] in v.get("modules", [])))
                     for k, v in (e.get("presets") or {}).items()],
            samples=e["samples"], default_sample=e["default_sample"], options=e["options"])
        if intro:
            g["intro_experiment"] = row["experiment"]
    num = lambda r: re.match(r"\s*(\d*)\s*(.*)", r["number"]).groups()          # "7", "0 bis": theme, then its suffix
    order = lambda r: (r.get("free", False), int(num(r)[0] or 99), num(r)[1], r["title"])
    out = []
    for instr in sorted(by_instr):
        by_instr[instr]["rows"].sort(key=order)
        out.append(by_instr[instr])
    return out


def _path(code):
    if not re.fullmatch(r"[a-z0-9]{8}", code or ""):
        raise ValueError(f"not a class code: {code!r}")
    return os.path.join(folder(), f"{code}.json")


def _power(settings):
    """settings with power_mw checked: a class always fixes the power of the source (2, 3 or 5 MW)."""
    import source_power
    settings = dict(settings or {})
    allowed = [v for _, v in source_power.CHOICES]
    try:
        settings["power_mw"] = float(settings.get("power_mw"))
    except (TypeError, ValueError):
        raise ValueError(f"a class fixes the power of the source: one of {allowed} MW") from None
    if settings["power_mw"] not in allowed:
        raise ValueError(f"power of the source: one of {allowed} MW")
    # the language of the pages (i18n.py, her request of 2026-12-18): None, each student chooses; or one fixed for all
    import i18n
    lang = settings.get("language") or None
    if lang is not None and lang not in i18n.LANGS:
        raise ValueError(f"language of the class: one of {list(i18n.LANGS)}, or none (each student chooses)")
    settings["language"] = lang
    settings["scientist"] = _scientist(settings.get("scientist"))
    return settings


# the instrument scientists of the story (Maja Holm on ODIN, Tomas Berg on LoKI), renamed for a class by its teacher
# (her request of 2026-12-18): {instrument: {name, short, icon}}; the pages show that name (i18n.names, i18n.js), the
# catalogue of the class that name and icon. icon: "portrait" (the drawn face), "initials", or one of a few emoji.
SCIENTIST_ICONS = ("portrait", "initials", "\U0001F469\u200D\U0001F52C", "\U0001F468\u200D\U0001F52C",
                   "\U0001F9D1\u200D\U0001F52C", "\U0001F9D1\u200D\U0001F3EB", "\U0001F989", "\u269B\uFE0F",
                   "\U0001F52D", "\U0001F680")


def _scientist(sc):
    out = {}
    for k, o in (sc or {}).items():
        if k not in ("odin", "loki") or not isinstance(o, dict):
            continue
        name = " ".join(str(o.get("name") or "").split())[:60]
        short = " ".join(str(o.get("short") or "").split())[:40]
        icon = o.get("icon") if o.get("icon") in SCIENTIST_ICONS else "portrait"
        if name or icon != "portrait":
            out[k] = dict(name=name, short=short or (name.split()[0] if name else ""), icon=icon)
    return out


# Code level 3 in a class (the student writes code in the page: code_editor.py) runs the students' code on the server of
# the class: allowed only when the class runs in the container (its server sees its data volume, not the teacher's
# files). "Open the class" starts the server in the container (open_class, class_container.py, since 2026-12-02); a class
# with code level 3 cannot be opened without it.
CLASSES_IN_CONTAINER = True


def code3_in_class():
    """Whether a class may give code level 3: its server runs in the container (CLASSES_IN_CONTAINER, or this server
    itself runs in a container: the installed app, UCloud)."""
    return bool(CLASSES_IN_CONTAINER) or inside_container()


def class_options(options):
    """The options of a modular experiment in a class (modules.OPTIONS), checked: a class serves web pages (Voila) to
    browsers, so the students measure with the panel of the page (NICOS needs the app on their computer); they write
    code (level 3) only if the class runs in the container (code3_in_class)."""
    import modules
    o = dict(modules.OPTIONS, **{k: v for k, v in (options or {}).items() if k in modules.OPTIONS})
    if o["measure"] != "panel":
        raise ValueError("in a class the students measure with the panel of the page: NICOS needs the app on each "
                         "student's computer (an online class serves web pages only)")
    if int(o["code"]) not in ((1, 2, 3) if code3_in_class() else (1, 2)):
        raise ValueError("code level in a class: 1 (no code) or 2 (Show this in Python); level 3 (write your own "
                         "analysis) runs the students' code on the server of the class: only when the class runs in "
                         "the container")
    o["code"], o["further"] = int(o["code"]), bool(o["further"])
    o["samples"] = list(o["samples"]) if o.get("samples") else None
    return o


def _experiments(pages, experiments=None, old=None, frozen=False):
    """The modular experiments of a class: {experiment: {modules, options, pages: {module: path}}}, their pages built
    (modules.build: once per configuration, then reused). pages: the ids of the class (the module ids "<experiment>/
    <module>" among them); experiments: [{experiment, options}] from the wizard (modules: optional, the module ids of
    pages count); old: those of the class before (frozen: students worked in it, its options stay and the pages
    already given keep their files)."""
    import modules
    import module_page
    by_id = {p["id"]: p for p in module_offer()}
    wanted = {}
    for pid in pages:
        if pid in by_id:
            wanted.setdefault(by_id[pid]["experiment"], []).append(by_id[pid]["module"])
    asked = {}
    for e in experiments or []:
        asked[e["experiment"]] = e
        for m in e.get("modules") or []:
            if m not in wanted.setdefault(e["experiment"], []):
                wanted[e["experiment"]].append(m)
    out = {}
    for exp, mods in wanted.items():
        prev = (old or {}).get(exp)
        if prev and frozen:
            opt = prev["options"]
        else:
            opt = class_options((asked.get(exp) or {}).get("options") or (prev or {}).get("options"))
        keep = prev["pages"] if (prev and frozen) else {}
        order = [m["id"] for m in module_page.load_experiment(exp)["modules"]]
        chosen = [m for m in order if m in mods]              # (in the order of the experiment)
        # one page for the modules of the class (modules.build, 2026-12-01), each module "<page>#<module>"; the
        # modules already given in a frozen class keep their page
        new = [m for m in chosen if m not in keep]
        page = modules.build(exp, new, opt)[0] if new else ""
        out[exp] = dict(modules=chosen, options=opt,
                        pages={m: keep.get(m) or modules.module_path(page, m) for m in chosen})
    return out


def _ordered(pages, exps):
    """The page ids of a class, every module of its experiments in it (a module asked only through experiments
    is added after the others of its experiment)."""
    pages = list(pages)
    for exp, e in exps.items():
        for m in e["modules"]:
            pid = f"{exp}/{m}"
            if pid not in pages:
                pages.append(pid)
    return pages


def new(title, pages, identity="anonymous", settings=None, note="", experiments=None):
    """Makes a class and returns it (its file is written). pages: ids of offer() (modules: "<experiment>/<module>");
    experiments: the options of the modular experiments, [{experiment, options: {further, code, samples}}] (the
    module pages are built for them: classes keep their paths)."""
    settings = _power(settings)
    known = {p["id"] for p in offer()}
    bad = [p for p in pages if p not in known]
    if bad:
        raise ValueError(f"pages not offered: {bad} (python classes.py offer)")
    if identity not in IDENTITIES:
        raise ValueError(f"identity: one of {IDENTITIES}")
    exps = _experiments(pages, experiments)
    pages = _ordered(pages, exps)
    if not pages:
        raise ValueError("a class needs at least one page")
    alphabet = "abcdefghijkmnpqrstuvwxyz23456789"          # no 0/o, 1/l: read aloud or copied by hand
    code = "".join(secrets.choice(alphabet) for _ in range(8))
    c = dict(code=code, title=title.strip() or "Class", identity=identity, pages=list(pages),
             settings=settings, note=note, experiments=exps,
             created=datetime.datetime.now().isoformat(timespec="seconds"))
    save(c)
    return c


def students(code):
    """The students who have opened the class (ids anon_...): once there is one, the class has data."""
    out = []
    for wj in glob.glob(os.path.join(run_root(), "progress", "anon_*", "web.json")):
        try:
            with open(wj, encoding="utf-8") as f:
                if json.load(f).get("class") == code:
                    out.append(os.path.basename(os.path.dirname(wj)))
        except (OSError, ValueError):
            pass
    return out


def update(code, title, pages, identity="anonymous", settings=None, note="", experiments=None):
    """Changes a class. Before any student opened it: everything (title, students, power, pages, the options of its
    experiments). Once students have worked in it: pages can only be added (their work, the results and the live
    follow-up refer to the rest); the options of its experiments stay."""
    c = load(code)
    known = {p["id"] for p in offer()}
    bad = [p for p in pages if p not in known and p not in c["pages"]]
    if bad:
        raise ValueError(f"pages not offered: {bad}")
    if identity not in IDENTITIES:
        raise ValueError(f"identity: one of {IDENTITIES}")
    frozen = bool(students(code))
    exps = _experiments(pages, experiments, old=c.get("experiments"), frozen=frozen)
    pages = _ordered(pages, exps)
    if not pages:
        raise ValueError("a class needs at least one page")
    if frozen:
        settings = {"power_mw": c["settings"].get("power_mw"), **{k: v for k, v in (settings or {}).items() if v is not None}}
        changed = [k for k, old, new in (("title", c["title"], title.strip() or "Class"), ("students", c["identity"], identity),
                                         ("power of the source", c["settings"].get("power_mw"), settings["power_mw"]))
                   if old != new and not (k == "power of the source" and old is None)]     # (older class: no power)
        removed = [p for p in c["pages"] if p not in pages]
        if changed or removed:
            raise ValueError("students have already worked in this class: you can only add pages "
                             f"(not change: {', '.join(changed + (['the pages already given'] if removed else []))})")
        c["pages"] = c["pages"] + [p for p in pages if p not in c["pages"]]
        if "finder" in settings:              # a tool of the start page: no result refers to it
            c["settings"]["finder"] = bool(settings["finder"])
        if "language" in settings:            # the language of the pages: no result refers to it either
            c["settings"]["language"] = _power(settings)["language"]
        if "scientist" in settings:           # the names of the instrument scientists: neither
            c["settings"]["scientist"] = _scientist(settings["scientist"])
    else:
        c.update(title=title.strip() or "Class", identity=identity, pages=list(pages), settings=_power(settings), note=note)
    c["experiments"] = exps
    c["modified"] = datetime.datetime.now().isoformat(timespec="seconds")
    save(c)
    st = open_status()
    if st and st.get("code") == code:            # the open class: its start page shows the new pages at once
        class_json = os.path.join(HERE, "container", "app_data", "voila", "templates", "twin", "static", "class.json")
        with open(class_json, "w", encoding="utf-8") as f:
            json.dump(student_view(c), f, indent=1, ensure_ascii=False)
    return c


def save(c):
    os.makedirs(folder(), exist_ok=True)
    with open(_path(c["code"]), "w", encoding="utf-8") as f:
        json.dump(c, f, indent=1, ensure_ascii=False)


def load(code):
    with open(_path(code), encoding="utf-8") as f:
        return json.load(f)


def classes():
    """All the classes of this computer, newest first."""
    out = []
    for f in glob.glob(os.path.join(folder(), "*.json")):
        if os.path.basename(f).startswith("_"):
            continue
        try:
            with open(f, encoding="utf-8") as fh:
                c = json.load(fh)
            if not c.get("preview"):               # (the copy made to try a class as a student: preview())
                out.append(c)
        except (OSError, ValueError):
            pass
    return sorted(out, key=lambda c: c.get("created", ""), reverse=True)


def class_pages(c):
    """The pages of a class as offer() entries, in its order; a module page with the file built for the class (its
    options: c["experiments"]), its position among the modules of the class (number, of) and a subtitle (sub)."""
    by_id = {p["id"]: p for p in offer()}
    exps = c.get("experiments") or {}
    out = []
    for pid in c["pages"]:
        p = by_id.get(pid)
        if not p:
            continue
        p = dict(p)
        if p["level"] == MODULE:
            e = exps.get(p["experiment"]) or {}
            if p["module"] in (e.get("pages") or {}):
                p["page"] = e["pages"][p["module"]]
                p["number"], p["of"] = e["modules"].index(p["module"]) + 1, len(e["modules"])
            p["sub"] = f"Module {p['number']} of {p['of']}: {p['module_title']}"
            p["title"] = p["experiment_title"]
            p["experiment_mission"] = p["mission"]
            p["mission"] = p["what"]          # the briefing of a module: its goal (the mission is on every page)
        out.append(p)
    return out


def student_view(c):
    """What the start page of the students needs (written next to it by web_class.py as class.json): no settings
    the students should not see, the pages in the order chosen by the teacher."""
    cards, together = [], {}
    for p in class_pages(c):
        card = {k: p.get(k, "") for k in ("id", "instrument", "level", "level_name", "title", "sub", "short", "page",
                                          "what", "mission", "introduction", "thread", "client")}
        if p["level"] == MODULE and "#" in p.get("page", ""):
            # the modules of a page of several (modules.build): one card for the page, its modules listed
            base = p["page"].split("#")[0]
            if base in together:
                g = together[base]
                g["n"] += 1
                g["minutes"] += int(p.get("minutes") or 0)
                g["card"]["sub"] = f"{g['n']} modules, about {g['minutes']} min"
                continue
            card.update(id=p["experiment"], page=base, mission=p.get("experiment_mission") or p["mission"],
                        what=p.get("experiment_mission") or p["what"], sub=f"1 module: {p['module_title']}")
            together[base] = dict(card=card, n=1, minutes=int(p.get("minutes") or 0))
        cards.append(card)
    return dict(code=c["code"], title=c["title"], identity=c["identity"], cards=cards,
                power_mw=(c.get("settings") or {}).get("power_mw"), finder=bool((c.get("settings") or {}).get("finder")),
                language=(c.get("settings") or {}).get("language"),
                scientist=(c.get("settings") or {}).get("scientist") or {})


def current():
    """The class of this server (web_class.py --class sets TWIN_CLASS), or None."""
    code = os.environ.get("TWIN_CLASS", "")
    try:
        return load(code) if code else None
    except (OSError, ValueError):
        return None


def setting(name, default=None):
    """A setting fixed by the teacher for the class of this server (None if the class leaves it free, or no class)."""
    c = current()
    v = (c or {}).get("settings", {}).get(name)
    return default if v is None else v


# --------------------------------------------------------------------------- following the class
def _read_jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def _t(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace(" ", "T"))
    except ValueError:
        return None


def live(code, now=None):
    """Where each student of the class is: [{student, name, page, opened, questions, answered, right, first_try,
    revealed, wrong_tries, stuck, gave_up, last_question, min_on_last, measurements, last_activity, idle_min, submitted,
    state}], one row per student and page of the class, the most recent activity first. stuck: the questions with at
    least STUCK_TRIES wrong tries, or the last question touched for more than STUCK_MIN minutes (student active), never right and the
    answer not shown; gave_up: the questions whose answer was shown before it was found; state: needs help, submitted,
    idle (nothing for IDLE_MIN minutes), stuck, gave up, or working. Read from the files the pages write as the students
    work (progress/, web_results/, the measurement logbooks): no server needed."""
    c = load(code)
    now = now or datetime.datetime.now()
    pages = {p["page"]: p for p in class_pages(c)}
    # a page of several modules: its own address (no #module) for the title of a call for help
    whole = {k.split("#")[0]: v for k, v in reversed(list(pages.items()))}
    # the measurements taken for the student by the catch-up of a module ("Maja measured them last night"): not theirs
    helpers = {str((e.get("catch_up") or {}).get("who", "")) for e in _experiment_files()} - {""}
    theirs = lambda e: not any(h in json.dumps(e.get("details") or {}, ensure_ascii=False) for h in helpers)
    rr = run_root()
    rows = []
    for wj in glob.glob(os.path.join(rr, "progress", "anon_*", "web.json")):
        uid = os.path.basename(os.path.dirname(wj))
        try:
            with open(wj, encoding="utf-8") as f:
                info = json.load(f)
        except (OSError, ValueError):
            continue
        if info.get("class") != code:
            continue
        # the free beamtimes of the student (free_beamtime_page.py): their texts, and their measurements, written in
        # the folder of their own proposal
        free = {}
        for instr in FREE:
            try:
                with open(os.path.join(rr, "progress", uid, f"free_beamtime_{instr}.json"), encoding="utf-8") as f:
                    free[instr] = json.load(f)
            except (OSError, ValueError):
                pass
        logs = [os.path.join(rr, "odin", uid, "log.jsonl"), os.path.join(rr, "loki", uid, "log.jsonl")] + \
               [os.path.join(_here(fb["folder"], rr), "log.jsonl") for fb in free.values() if fb.get("folder")]
        # the modules: the folder of the experiment's proposal (module_page.data_folder: <instr>/<student>/<proposal>/raw)
        logs += glob.glob(os.path.join(rr, "odin", uid, "*", "raw", "log.jsonl")) + \
            glob.glob(os.path.join(rr, "loki", uid, "*", "raw", "log.jsonl"))
        meas = [e for lf in dict.fromkeys(logs) for e in _read_jsonl(lf)
                if e.get("action") in ("count", "camera", "tomography", "scan", "tof_histogram", "polarimetry")
                and theirs(e)]
        # the catch-ups of the modules (module_page._catch_up: what Maja measured for them, and how long it took)
        cups = [dict(student=uid, name=info.get("name", ""), time=e.get("time"), **(e.get("details") or {}))
                for lf in dict.fromkeys(logs) for e in _read_jsonl(lf) if e.get("action") == "catch_up"]
        submitted, by_module = {}, {}
        for f in glob.glob(os.path.join(rr, "web_results", uid, "*_submitted.json")):
            try:
                with open(f, encoding="utf-8") as fh:
                    s = json.load(fh)
                if s.get("module"):                # a module: submitted on its own (submit.Submit(module=True))
                    by_module[(s.get("exercise", ""), s.get("mode", ""))] = os.path.basename(f)[:15]
                else:
                    submitted[s.get("exercise", "")] = os.path.basename(f)[:15]
            except (OSError, ValueError):
                pass
        # "Call for help" (the hand of the class page, container/class_ping.py): shown on every row of the student
        hlp = info.get("help") or None
        if hlp:
            t = _t(hlp.get("since"))
            hlp = dict(hlp, min=round((now - t).total_seconds() / 60, 1) if t else None,
                       title=(pages.get(hlp.get("page")) or whole.get(hlp.get("page")) or {}).get("title", ""))
        n_rows = len(rows)
        for page, opened in info.get("opened", {}).items():
            p = pages.get(page)
            if not p:
                continue
            q = p["quiz"]
            recs = _read_jsonl(os.path.join(rr, "progress", uid, f"{q}.jsonl")) if q else []
            try:
                with open(os.path.join(rr, "progress", uid, f"{q}.meta.json"), encoding="utf-8") as f:
                    n_q = json.load(f).get("questions", 0)
            except (OSError, ValueError, TypeError):
                n_q = 0
            by_q = {}
            for r in recs:
                by_q.setdefault(r["question"], []).append(r)
            right = [k for k, v in by_q.items() if any(x["right"] for x in v)]
            first = [k for k, v in by_q.items() if v[0]["answer"] != "revealed" and v[0]["right"]]
            revealed = [k for k, v in by_q.items() if any(x["answer"] == "revealed" for x in v)]
            wrong = {k: sum(1 for x in v if not x["right"] and x["answer"] != "revealed") for k, v in by_q.items()}
            # gave up: the answer shown without having found it before
            gave_up = [k for k, v in by_q.items() if k in revealed and not any(
                x["right"] for x in v[:next(i for i, x in enumerate(v) if x["answer"] == "revealed")])]
            last_q = recs[-1]["question"] if recs else None
            t0 = _t(by_q[last_q][0]["time"]) if last_q else None
            on_last = round((now - t0).total_seconds() / 60, 1) if t0 else None
            times = [_t(r["time"]) for r in recs] + [_t(e.get("time")) for e in meas] + [_t(opened)]
            last = max((t for t in times if t), default=None)
            active = last is not None and (now - last).total_seconds() / 60 <= IDLE_MIN
            # stuck: STUCK_TRIES wrong tries, or STUCK_MIN minutes on the last question while still active (the time
            # of a student who left is not time spent on the question), without a right answer and without the
            # answer shown
            stuck = sorted((k for k in by_q if k not in right and k not in revealed and
                            (wrong[k] >= STUCK_TRIES or
                             (k == last_q and active and on_last is not None and on_last > STUCK_MIN))),
                           key=lambda k: -wrong[k])
            if p["level"] == MODULE:
                sub = by_module.get((p["experiment"], p["module"]))
            else:
                sub = next((v for k, v in submitted.items() if k and (k in page or page.startswith(k))), None)
            if p["level"] == "free":             # no questions: where the student is in the steps of the page
                fb = free.get(p["instrument"], {})
                last_q = ("answer written" if fb.get("answer") else
                          "measuring" if fb.get("samples") and fb.get("proposal") else
                          "samples" if fb.get("proposal") else "question and plan")
                times.append(_t(fb.get("modified")))
                last = max((t for t in times if t), default=None)
            title = f"{p['short'] or p['title']} · {p['sub']}" if p.get("sub") else p["title"]   # (a module)
            rows.append(dict(student=uid, name=info.get("name", ""), page=page, title=title, opened=opened,
                             questions=n_q, answered=len(by_q), right=len(right), first_try=len(first),
                             revealed=len(revealed), wrong_tries=sum(wrong.values()), stuck=stuck, gave_up=gave_up,
                             last_question=last_q, min_on_last=on_last, measurements=len(meas),
                             catch_ups=len(cups), catch_up_min=round(sum(c.get("seconds", 0) for c in cups) / 60, 1),
                             catch_up_events=cups,
                             last_activity=last.isoformat(timespec="seconds") if last else None,
                             idle_min=round((now - last).total_seconds() / 60, 1) if last else None,
                             submitted=sub))
            r = rows[-1]
            if p["level"] == "free":
                r["proposal"] = free.get(p["instrument"], {}).get("proposal")      # its files: data/<instr>/<it>
            r["help"] = hlp
            r["state"] = ("needs help" if hlp else "submitted" if sub else
                          "idle" if r["idle_min"] is not None and r["idle_min"] > IDLE_MIN else
                          "stuck" if stuck else "gave up" if gave_up else "working")
        if len(rows) == n_rows and (info.get("name") or hlp or info.get("seen")):
            # on the start page, no page opened yet: shown as soon as the name is typed (her request, 2026-11-27)
            seen = _t(info.get("seen"))
            rows.append(dict(student=uid, name=info.get("name", ""), page="", title="(start page)", opened=None,
                             questions=0, answered=0, right=0, first_try=0, revealed=0, wrong_tries=0, stuck=[],
                             gave_up=[], last_question=None, min_on_last=None, measurements=0,
                             last_activity=seen.isoformat(timespec="seconds") if seen else None,
                             idle_min=round((now - seen).total_seconds() / 60, 1) if seen else None, submitted=None,
                             help=hlp, state="needs help" if hlp else "start page"))
    # the students who call for help first, then the most recent activity
    rows.sort(key=lambda r: r["last_activity"] or "", reverse=True)
    return sorted(rows, key=lambda r: 0 if r.get("help") else 1)


def _here(path, rr):
    """A folder written by a class server in a container (/data/twin/...: class_container.py copies the files out into
    TWIN_RUN_ROOT of this computer), as a folder of this computer."""
    if path.startswith("/data/twin/") and not os.path.isdir(path):
        return os.path.join(rr, *path[len("/data/twin/"):].split("/"))
    return path


def clear_help(code, student, here_only=False):
    """The teacher has seen the call for help of a student (the hand of the class page, container/class_ping.py): it is
    cleared; the page of the student hears it at its next ping (within a minute) and its hand goes off. A class open in
    a container: cleared there too (the page reads that file), unless here_only (what the container itself runs)."""
    if not re.fullmatch(r"anon_[a-z0-9]{6,16}", student or ""):
        raise ValueError("not a student of a class")
    st = None if here_only else open_status()
    if st and st.get("container") and st.get("code") == code:
        import class_container
        class_container.clear_help(st["container"], code, student)
    p = os.path.join(run_root(), "progress", student, "web.json")
    try:
        with open(p, encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):
        return False
    if info.get("class") != code or not info.pop("help", None):
        return False
    with open(p, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    return True


def messages(code):
    """"Ask your teacher" (the speech bubble of the class page, container/class_ping.py, her request of 2026-12-18): the
    questions and comments of the students of a class, the newest first. ANONYMOUS, even in a named class: no name,
    only the student's id (to send the answer back) and their page."""
    rr, out = run_root(), []
    try:
        pages = {p["page"]: p for p in class_pages(load(code))}
    except (OSError, ValueError):
        pages = {}
    for wj in glob.glob(os.path.join(rr, "progress", "anon_*", "web.json")):
        try:
            with open(wj, encoding="utf-8") as f:
                info = json.load(f)
        except (OSError, ValueError):
            continue
        if info.get("class") != code:
            continue
        uid = os.path.basename(os.path.dirname(wj))
        for m in info.get("messages") or []:
            pg = m.get("page") or ""
            title = (pages.get(pg) or pages.get(pg.split("#")[0]) or {}).get("title", "")
            out.append(dict(m, student=uid, title=title))
    return sorted(out, key=lambda m: str(m.get("at") or ""), reverse=True)


def answer_message(code, student, mid, text, here_only=False):
    """The teacher answers a question or a comment (the Live view): the student reads it on their page within 5 s.
    A class open in a container: written there too (the page reads that file), unless here_only."""
    if not re.fullmatch(r"anon_[a-z0-9]{6,16}", student or ""):
        raise ValueError("not a student of a class")
    text = str(text or "").strip()[:4000]
    if not text:
        raise ValueError("an empty answer")
    st = None if here_only else open_status()
    if st and st.get("container") and st.get("code") == code:
        import class_container
        class_container.answer_message(st["container"], code, student, int(mid), text)
    p = os.path.join(run_root(), "progress", student, "web.json")
    try:
        with open(p, encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):
        return False
    m = next((m for m in info.get("messages") or [] if m.get("id") == int(mid)), None)
    if info.get("class") != code or m is None:
        return False
    m["answer"], m["answered"] = text, datetime.datetime.now().isoformat(timespec="seconds")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    os.replace(tmp, p)
    return True


# --------------------------------------------------------------------------- opening a class from the app
# One class open at a time on this computer: web_class.py --class <code> (Voila, and the tunnel unless local only),
# started by the app (twin_app.py, /twin/classes/open). Its process id is kept in classes/_open.json, so that an app
# started again finds it and can close it.
def _open_file():
    return os.path.join(folder(), "_open.json")


def _link_file():
    return os.path.join(run_root(), "web_class_link.txt")


def open_status():
    """The class open on this computer: {code, title, pid, started, tunnel, local, link, running}, or None."""
    try:
        with open(_open_file(), encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        return None
    import psutil
    st["running"] = psutil.pid_exists(st.get("pid", -1))
    if not st["running"]:
        return None
    st["link"] = None
    try:
        with open(_link_file(), encoding="utf-8") as f:
            st["link"] = f.read().strip() or None
    except OSError:
        pass
    if not st.get("tunnel"):
        st["link"] = st["local"]                   # local only: the address on this computer / its network
    return st


class NeedsContainer(RuntimeError):
    """No container engine to run the class in (open_class): the app says why and how to install one, and offers to open
    the class without the container (less safe), on the teacher's explicit choice."""


def inside_container():
    """This process runs in a container (the image of the twins: the app in container mode, a class container, a pod)."""
    return bool(os.environ.get("TWIN_CLASS_CONTAINER") or os.environ.get("KUBERNETES_SERVICE_HOST")
                or os.path.exists("/.dockerenv") or os.path.exists("/run/.containerenv"))


def runs_in_container():
    """The class open on this computer (or this very process) runs in a container: the students reach a server that
    sees only its own volume, not the files of the computer. What runs code sent by a student needs it."""
    if inside_container():
        return True
    st = open_status()
    return bool(st and st.get("isolated"))


def open_class(code, tunnel=True, port=7860, container=None):
    """Starts the server of the class (closing another one first). Returns open_status() at once: the link of the
    tunnel arrives some seconds later (ask open_status() again).

    container: None (default) = in a container (class_container.py), unless this process already runs in one (the app
    in container mode: the class server is in it too); raises NeedsContainer when no engine runs. False = on this
    computer directly, its Python and its files (less safe: only on the teacher's explicit choice; refused for a class
    whose students write code)."""
    import subprocess
    c = load(code)
    engine = None
    if not inside_container():
        if container is False:
            if any(int((e.get("options") or {}).get("code", 1)) == 3 for e in (c.get("experiments") or {}).values()):
                raise ValueError("the students of this class write code (level 3): it opens only in the container")
        else:
            import class_container
            engine, why = class_container.find_engine()
            if not engine:
                raise NeedsContainer(why)
    close_class()
    try:
        os.remove(_link_file())                     # the link of an earlier class must not be shown
    except OSError:
        pass
    cmd = [sys.executable, os.path.join(HERE, "web_class.py"), "--class", c["code"], "--port", str(port)]
    if not tunnel:
        cmd.append("--no-tunnel")
    if engine:
        cmd += ["--container", engine]
    log = open(os.path.join(run_root(), "web_class_app.log"), "a", encoding="utf-8")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    p = subprocess.Popen(cmd, cwd=HERE, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         creationflags=flags, env=dict(os.environ, PYTHONUNBUFFERED="1"))
    st = dict(code=c["code"], title=c["title"], pid=p.pid, tunnel=bool(tunnel), port=port,
              local=f"http://localhost:{port}/?token={c['code']}", container=engine,
              isolated=bool(engine) or inside_container(),
              started=datetime.datetime.now().isoformat(timespec="seconds"))
    os.makedirs(folder(), exist_ok=True)
    with open(_open_file(), "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1)
    return dict(st, running=True, link=None if tunnel else st["local"])


def close_class():
    """Stops the server of the open class (web_class.py, Voila, the tunnel: the whole tree of processes)."""
    try:
        with open(_open_file(), encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        return False
    import psutil
    try:
        p = psutil.Process(st["pid"])
        procs = p.children(recursive=True) + [p]
        for q in procs:
            try:
                q.terminate()
            except psutil.Error:
                pass
        psutil.wait_procs(procs, timeout=10)
    except psutil.Error:
        pass
    if st.get("container"):                        # the containers of the class, after a last copy of the results
        import class_container
        class_container.stop(st["container"], st["code"])
    for f in (_open_file(), _link_file(),
              os.path.join(HERE, "container", "app_data", "voila", "templates", "twin", "static", "class.json")):
        try:
            os.remove(f)
        except OSError:
            pass
    return True


def results_xlsx(code):
    """The results of a class as an Excel file (bytes): sheet "submitted" (one row per student and page submitted, the
    table of web_results.py) and sheet "live" (where each student is, per page: classes.live). The teacher downloads it
    from the app before deleting the class (the files stay on this computer anyway: progress/ and web_results/)."""
    import io
    import web_results
    from openpyxl import Workbook
    from openpyxl.styles import Font
    c = load(code)
    wb = Workbook()
    wr = os.path.join(run_root(), "web_results")         # (no folder yet: nothing submitted on this computer)
    rows_live = live(code)
    sheets = [("submitted", web_results.table(web_results.load(wr), klass=code) if os.path.isdir(wr) else []),
              ("live", [{k: v for k, v in dict(r, stuck=", ".join(r["stuck"]), gave_up=", ".join(r["gave_up"])).items()
                        if k != "catch_up_events"} for r in rows_live])]
    # every catch-up of every student, one row each: how long the twin took to measure for them (her request of
    # 2026-12-17)
    seen, cups = set(), []
    for r in rows_live:
        for e in r.get("catch_up_events") or []:
            key = (e["student"], e.get("time"), e.get("module"))
            if key not in seen:
                seen.add(key)
                cups.append(dict(e, items=", ".join(e.get("items") or []), minutes=round(e.get("seconds", 0) / 60, 2)))
    sheets.append(("catch-up", cups))
    for k, (title, rows) in enumerate(sheets):
        ws = wb.active if k == 0 else wb.create_sheet()
        ws.title = title
        cols = []
        for r in rows:
            cols += [x for x in r if x not in cols]
        ws.append(cols or ["(no student yet)"])
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for r in rows:
            ws.append([v if isinstance(v, (int, float, str)) or v is None else json.dumps(v, ensure_ascii=False)
                       for v in (r.get(x) for x in cols)])
        ws.freeze_panes = "A2"
        if cols:
            ws.auto_filter.ref = ws.dimensions
    info = wb.create_sheet("class")
    for row in (("title", c.get("title", "")), ("code", code), ("created", c.get("created", "")),
                ("students", c.get("identity", "")), ("power (MW)", (c.get("settings") or {}).get("power_mw", "")),
                ("pages", ", ".join(c.get("pages", []))),
                *((f"experiment {k}", "modules: " + ", ".join(e["modules"]) + "; options: " +
                   json.dumps(e["options"], ensure_ascii=False)) for k, e in (c.get("experiments") or {}).items()),
                ("exported", datetime.datetime.now().isoformat(timespec="seconds"))):
        info.append(list(row))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# --------------------------------------------------------------------------- trying a class as a student
# The teacher tries the class being prepared, before it exists or while another one is open: a copy of it (a class file
# marked "preview", not listed by classes(), so its visits never count as students of the real class) served by a
# second web_class.py on PREVIEW_PORT, local only, with its own copy of the start page (--preview). One preview at a
# time; a new one replaces it.
PREVIEW_PORT = 7872


def _preview_file():
    return os.path.join(folder(), "_preview.json")


def preview_status():
    """{code, pid, url, port, ready} of the preview running, or None."""
    try:
        with open(_preview_file(), encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        return None
    import psutil
    if not psutil.pid_exists(st.get("pid", -1)):
        return None
    import socket
    with socket.socket() as sk:
        sk.settimeout(0.3)
        st["ready"] = sk.connect_ex(("127.0.0.1", st["port"])) == 0
    return st


def preview(title, pages, identity="anonymous", settings=None, port=PREVIEW_PORT, experiments=None):
    """Starts the preview of a class with these settings (as new() checks them); returns preview_status() at once (the
    page answers some seconds later: ready)."""
    import subprocess
    close_preview()
    c = new(title or "Class", pages, identity=identity, settings=settings, experiments=experiments)
    c["preview"] = True
    save(c)
    cmd = [sys.executable, os.path.join(HERE, "web_class.py"), "--class", c["code"], "--port", str(port), "--preview"]
    log = open(os.path.join(run_root(), "web_class_preview.log"), "a", encoding="utf-8")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    p = subprocess.Popen(cmd, cwd=HERE, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         creationflags=flags, env=dict(os.environ, PYTHONUNBUFFERED="1"))
    st = dict(code=c["code"], pid=p.pid, port=port, url=f"http://localhost:{port}/?token={c['code']}",
              started=datetime.datetime.now().isoformat(timespec="seconds"))
    with open(_preview_file(), "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1)
    return dict(st, ready=False)


def close_preview():
    """Stops the preview (its server and its copy of the class); the open class is not touched."""
    try:
        with open(_preview_file(), encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        return False
    import psutil
    try:
        p = psutil.Process(st["pid"])
        procs = p.children(recursive=True) + [p]
        for q in procs:
            try:
                q.terminate()
            except psutil.Error:
                pass
        psutil.wait_procs(procs, timeout=10)
    except psutil.Error:
        pass
    for f in (_preview_file(), _path(st["code"])):
        try:
            os.remove(f)
        except OSError:
            pass
    return True


def delete(code):
    """Removes a class (its file only: the work of its students stays in progress/ and web_results/)."""
    st = open_status()
    if st and st["code"] == code:
        close_class()
    os.remove(_path(code))


def _main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("offer")
    n = sub.add_parser("new")
    n.add_argument("title")
    n.add_argument("pages", nargs="+")
    n.add_argument("--named", action="store_true", help="each student types a name (otherwise anonymous)")
    n.add_argument("--power", type=float, default=2.0, help="power of the source fixed for the class (MW: 2, 3 or 5)")
    sub.add_parser("list")
    lv = sub.add_parser("live")
    lv.add_argument("code")
    a = ap.parse_args(argv)
    if a.cmd == "offer":
        for p in offer():
            print(f"{p['id']:40s} {p['level_name']:24s} {p['title']}")
    elif a.cmd == "new":
        c = new(a.title, a.pages, identity="named" if a.named else "anonymous", settings=dict(power_mw=a.power))
        print(f"class {c['code']}: {c['title']} ({c['identity']}, {len(c['pages'])} page(s))")
        print(f"open it:  python web_class.py --class {c['code']}")
    elif a.cmd == "list":
        for c in classes():
            print(f"{c['code']}  {c['created'][:16]}  {c['identity']:9s}  {len(c['pages'])} page(s)  {c['title']}")
    elif a.cmd == "live":
        for r in live(a.code):
            who = r["name"] or r["student"]
            print(f"{who:20s} {r['title'][:34]:34s} Q {r['right']}/{r['questions']} (1st try {r['first_try']}, "
                  f"shown {r['revealed']}) stuck {','.join(r['stuck']) or '-':8s} gave up {','.join(r['gave_up']) or '-':8s} meas {r['measurements']:3d}  "
                  f"idle {r['idle_min']} min  {'SUBMITTED' if r['submitted'] else ''}")


if __name__ == "__main__":
    _main(sys.argv[1:])
