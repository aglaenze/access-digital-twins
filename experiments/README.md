# Modular experiments

*Created 2026-11-27 (prototype).* An **experiment** (what the catalogue calls an exercise: a client, a mission, a
sample) is cut into **modules** of 15-30 minutes, each with one learning goal and one page. A teacher chooses which
modules a class does, and how (measuring step, "Going further" questions, code, samples); the pages are generated for
that choice and cached. A student can start at any module: a **So far** box recalls what came before, and the data of
the earlier modules are measured for them if missing (**catch-up**: "Maja measured them last night").

Two experiments are converted so far:

| Experiment | Folder | Modules (minutes) |
|---|---|---|
| ODIN · What is hidden inside a Martian meteorite? | `odin/experiments/meteorite_water/` | 1 radiograph (25) · 2 high resolution (25) · 3 Σ from a radiograph (20) · 4 tomography (30) · 5 the clasts (25) · 6 how much water (20) · 7 verdict (15) |
| LoKI · How big are these nanoparticles? | `loki/experiments/nanoparticle_size/` | 1 three measurements (25) · 2 reduction to I(Q) (25) · 3 Guinier (20) · 4 sphere model (25) · 5 verdict (15) |

They come from the exercises `odin/exercises/meteorite_imaging` and `loki/exercises/silica_spheres` (same texts where
they fit), which are unchanged.

## Files

```
twin/modules.py                       the builder: build(experiment, modules, options) -> pages; offer_modules(); CLI
twin/module_page.py                   the runtime of the pages: Module (mounting, catch-up, deferred cells, truth, code boxes)
<instrument>/experiments/<name>/
    experiment.yml                    the experiment and its modules
    kit.py                            what its pages share at run time (instrument, files, catch-up, truth, figures)
    m1_....py, m2_....py ...          one generator per module: make(P) adds the cells of the page
    samples/*.yml                     samples of the experiment not in the instrument's library (variants to choose)
    pages/<configuration>/*.ipynb     the generated pages (pages/default/: all modules, default options)
```

## experiment.yml

```yaml
id, instrument, instrument_title, exercise (the catalogue exercise it comes from), title, short, story
role:      the student's role and the client's request (top of every page)
mission:   one paragraph (catalogue, class wizard)
proposal:  {id, title}            the data go to the folder of this proposal, as with NICOS
samples:
  default: <sample>
  library: {<sample>: {label, story}}       what a teacher may offer (built-in, or samples/<sample>.yml)
  hidden:  {<sample>: [properties]}         what the student must find (not drawn, "?")
mounting:  {fixed: text, choice: text}      the step "Sample mounting"
catch_up:  {who: Maja}                      who measured the missing data "last night"
presets:   {<id>: {label, modules: [...]}}  ready-made selections (the former BSc/MSc versions become presets)
modules:   - id, title, level (HS/BSc/MSc), minutes, generator, measures (true: a measuring step), goal, learn: [...],
             so_far (text of the box; {name} = a true value of the sample, e.g. {sigma_matrix:.2f}),
             questions: [...], further: [...] (titles, for the wizard), needs: [catch-up keys], makes: [keys]
```

## Options of a configuration

| Option | Values | Effect on the pages |
|---|---|---|
| modules | any subset, in order | one page each; "Module k of n" |
| `measure` | `panel` (default) / `nicos` | the panel of the instrument (`measure_panel.py`) in the page, or the NICOS commands and an *Open NICOS* button (app only) + the logbook |
| `further` | off (default) / on | the "Going further" questions of each module (higher level) |
| `code` | 1 (default) / 2 / 3 | 1: no code (Voila). 2: **Show this in Python** under figures and numbers: the code that makes them, folded, read-only, with *Copy* (it runs as it is: the student's folder is in it). 3: a notebook for JupyterLab with **Write your own analysis** cells (task, data loaded, a test `M.check`, a folded solution); one per experiment so far (meteorite module 3: Σ from T; LoKI module 3: R from Rg), the other modules unchanged |
| `samples` | one sample (fixed) or a list (the student chooses) | the step **Sample mounting** at the top of the first page opened; the choice is kept with the proposal |

`python modules.py build <experiment> [--modules ...|--preset ...] [--measure nicos] [--further] [--code 2]
[--samples a,b]` writes `pages/<configuration>/` (`default`, or a hash of the options) and `configuration.json`
(modules, options, pages, total minutes). Pages are rebuilt only when a source (experiment.yml, kit, generator,
modules.py, module_page.py) is newer.

## How a page works

The first cell makes `M = module_page.Module(experiment, module, options)` and calls `M.start()`:
1. **Sample mounting** if no sample of the teacher's list is mounted for this proposal: the samples offered, their
   drawing (hidden properties not drawn), *Mount this sample*. A sample of `samples/` is copied to
   `<proposal>/samples/`, where the instrument and NICOS find the samples of a proposal.
2. **Catch-up**: the module's `needs` not in the folder are measured by `kit.make` (titles marked "(Maja)" /
   "(Tomas)"), in a thread, with a progress bar and a box that says so.
3. Every other code cell is `M.run(r'''...''')`: it runs once the page is ready, its output in place. The questions
   are created in the order of the cells (their numbers Q1, Q2... never change), and their answers are computed from
   `M.truth`, the true values of the sample mounted (`kit.truth`, cached in `<proposal>/.twin/truth_<sample>.json`),
   never written in the page. Questions on a value the student measures accept the range a correct measurement gives
   (e.g. the ratio of a clast: from 2.5 to the true ratio, the blur lowers it).

Data folder: as NICOS, `TWIN_RUN_ROOT/data/<instrument>/<year>/<proposal>/raw`; in the online version (one server,
anonymous students) one per student, `TWIN_RUN_ROOT/<instrument>/<session>/<proposal>/raw`. The state of the
experiment (sample mounted, catch-up done, the spot measured in the meteorite's module 5) is in
`<proposal>/.twin/experiment_<id>.json`.

Checks of the pages (not for students): `TWIN_MODULES_FOLDER` (a data folder of their own),
`TWIN_MODULES_AUTOMOUNT=<sample>`, `TWIN_MODULES_SYNC=1` (catch-up before the next cell, as nbclient needs).

## Writing a module

```python
def make(P):
    P.md("## Text ...")                       # markdown
    P.code("M.kit.radiograph_box(M, 'standard')")    # a deferred cell (no ''' inside)
    P.python("title", SNIPPET)                # code level 2 only; @FOLDER@ and @<truth name>@ are replaced
    P.measure(panel_md, nicos_md)             # the measuring step, panel or NICOS
    P.own(task_md, given, check, solution)    # code level 3 only
    P.code("q.number(..., value=M.truth['...'], ...)")    # questions: answers from M.truth
    P.further(intro, "q.choice(...)")         # Going further: only when switched on
```

The builder adds the head (title, "Module k of n", duration, level, role, goal, what you will learn, the start cell,
the So far box from the second module of the experiment on) and the tail (score, report, Submit).

## Where the users see them (integrated 2026-11-27)

- **Catalogue of the app** (`container/twin_app.py`: `GET /twin/catalogue` attaches `modular` to the exercise of
  `exercise:`; `shell/app.js`, `modularBlock`): the briefing of the request shows **New: modules**, its modules as the
  ways in. A student gets the modules and options of their grade (`grades:` of experiment.yml, `modules.grade_choice`);
  the teacher view ("All levels", and the filter **Modules**) has a chip *NEW · n MODULES*, every module, and the
  options of the pages it opens (code 1-3, panel or NICOS, Going further, sample; kept on this computer).
  `POST /twin/open {experiment, module, modules, options}` builds the pages (`modules.build`, cached) and opens one
  in Voila, or (code 3) the student's own copy in JupyterLab (`work/<user>/<instr>_<experiment>/<module>.ipynb`);
  `POST /twin/reset {experiment, module}` starts a module again (answers, notebook and the state of the experiment put
  aside: the sample is taken off and mounted again, as in a class; the measurements stay). Progress per module: quiz `modules.quiz_of`, keys `<experiment>:<module>`.
  The BSc/MSc/beamtime ways in of the two exercises are still there (to retire when decided).
- **Classes** (`classes.py`): `offer()` lists every module as a page `<experiment>/<module>` (level `module`);
  `grid()` puts them under the row of their exercise (`row.experiment`: modules, presets, samples); `new()` /
  `update()` / `preview()` take `experiments=[{experiment, options}]` and keep in the class `experiments: {exp:
  {modules, options, pages: {module: path}}}`, the pages built for the class (`class_options`: in a class, the panel
  and code 1-2 only, since a class serves web pages). Once students worked in a class its options stay and the pages
  given keep their files; new modules are built next to them. `class_pages()`, `student_view()`, `live()` and
  `results_xlsx()` use the class's pages; `live()` counts the measurements of the module folders, not the catch-up
  ones.
- **Class wizard** (`app/shell/classes.js`): step 2, a request in modules unfolds into a checkbox per module and the
  ready-made selections (presets); step 3, per experiment: measure (panel; NICOS disabled, why), Going further, code
  (1, 2; 3 disabled, why), samples (one for everybody, or a list the student chooses from).
- **Submit** per module: `submit.Submit(exp, <module id>, module=True, notebook=..., log=M.folder + "/log.jsonl")`.
- **Start again** online (`web_user._start_again`): also the state of the experiment (`<proposal>/.twin/
  experiment_<id>.json`, put aside): the student mounts a sample again.
- **Measuring panel**: `measure_panel.Panel(instr, proposal, samples, folder=M.folder, how="panel",
  device=M.instrument)` (public; `how="nicos"`: the button only; `show=False` + `.widget()`).
- Only `pages/default/` is in git (`.gitignore`); other configurations are built again when needed.

## Not done yet

- The meteorite has one piece only (the choice of sample is shown on LoKI: batches A, B, C). A second piece (another
  seed of `odin/samples/gen_nwa7034.py`) would give students different clasts to find.
- In the app, the data of a module go to the shared proposal folder of the computer (as NICOS): two accounts on one
  computer share the sample mounted and the files.
