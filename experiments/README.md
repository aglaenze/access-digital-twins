# Modular experiments

*Created 2026-11-27 (prototype); one page for all the modules chosen since 2026-12-01.* An **experiment** (what the
catalogue calls an exercise: a client, a mission, a sample) is cut into **modules** of 15-30 minutes, each with one
learning goal. A teacher chooses which modules a class does, and how (measuring step, "Going further" questions, code,
samples); **one page** is generated for that choice and cached: the sample mounting and the list of the modules at the
top, then **one section per module**, folded but the one to work on. A student can start at any module: a **So far**
box recalls what came before (when the module just before it is not in the page), and the data of the earlier modules
can be measured for them (**catch-up**: "Maja takes them for me").

Every exercise of the catalogue is given in modules since 2026-12-18 (two of them are presentations); their former
pages are deleted:

| Experiment | Folder | Modules (minutes) |
|---|---|---|
| ODIN · What is hidden inside a Martian meteorite? | `odin/experiments/meteorite_water/` | 1 build your camera (30: the camera lab, test shots, the transmission from the files the student chooses; redesigned on 2026-12-08, it replaces the former modules 1 radiograph and 2 high resolution) · 3 Σ from a radiograph, then neutron by neutron with the Timepix3 and the reduction of ESS (35) · 4 tomography (30) · 5 the clasts (25) · 6 how much water, MSc (30) · 7 verdict and drilling plan, MSc (20) · 8 game: a second piece, 4 h of beam (30); one piece to measure (`meteorite_nwa7034`), the other (`meteorite_nwa7034_b`) for the game. Being redesigned (2026-12-08): learning by doing, little text, one module at a time |
| LoKI · How big are these nanoparticles? | `loki/experiments/nanoparticle_size/` | 1 three measurements (30) · 2 reduction to I(Q) (30) · 3 Guinier (25) · 4 shape, model builder (35, MSc) · 5 verdict and method, the 8 m configuration and the banks (45, MSc) · 6 game: the night shift (30, `loki/loki_games.py`) |
| LoKI · Introduction to LoKI (a **presentation**, 2026-12-03) | `loki/experiments/introduction/` | 1 small angles (8) · 2 Q (8) · 3 beamline and the nine banks (10) · 4 collimation and beam size (8) · 5 time of flight (8) · 6 detection (8) · 7 uses and summary (8) · 8 game: two shifts on LoKI (8) |
| ODIN · Introduction to ODIN (a **presentation**, 2026-12-04) | `odin/experiments/introduction/` | 1 neutrons against X-rays (7) · 2 beamline and beam size (10) · 3 pinhole (8) · 4 time of flight (7) · 5 choppers (10) · 6 detection (12) · 7 uses and summary (8) · 8 game: two shifts on ODIN (8) |
| ODIN · Where is a loaded steel part strained? | `odin/experiments/steel_strain/` | 1 pull the steel (30) · 2 a ruler made of atoms (35) · 3 sharp enough to see it move? (35) · 4 measure under load (50) · 5 where is it strained? (40, MSc) · 6 the game: the force in Fyr's rig (35) |
| ODIN · How does lithium enter a battery electrode? | `odin/experiments/battery_operando/` | 1 why neutrons see lithium (25) · 2 film the cycle (35) · 3 where does the lithium go? (30) · 4 how much lithium, and how much is lost? (30) · 5 a method Fyr can trust (35, MSc) · 6 the game: supplier B's cell (30) |
| ODIN · Where has the fuel-cell anode been reduced? | `odin/experiments/anode_reduction/` | 1 two crystals in one bar (30) · 2 two edges, 0.11 Å apart (25) · 3 measure the three holders (35) · 4 calibrate on the standards (35) · 5 where did the load act? (35) · 6 a method Fyr can trust (35, MSc) · 7 the game: Fyr's bar, one night of beam (30) |
| ODIN · Seeing a magnetic field with neutrons | `odin/experiments/magnet_field/` | 1 a compass in every neutron (25) · 2 polarizer, field, analyzer (30) · 3 measure the polarization matrix (35) · 4 from the turn to the field (35) · 5 how far can the method go? (35, MSc) · 6 the game: the current of the coil (30) |

They come from the exercises `odin/exercises/meteorite_imaging` and `loki/exercises/silica_spheres` (same texts where
they fit). The meteorite is given in modules only since 2026-12-04 (`modules_only: true` in its exercise.yml): every
part of its former pages is in the modules, and all of them are deleted (the guided page last, when no class used it
any more). The introductions too: their one-page versions were deleted on 2026-12-04.
The silica (LoKI) too, since the same day: every part of its former BSc page (`loki/LoKI_virtual.ipynb`), MSc
notebook and beamtime starter is in the modules (the second configuration, 8 m collimation and detector at 10 m, and
the fits bank by bank in module 5; the Guinier builder in the Going further of module 3), and those pages are deleted
(no class had been given them); its beamtime sheet stays, as the proposal of the beamtime grade (`proposal_sheet`).
The catalogue gives each grade its modules (`grades:` of experiment.yml; `container/twin_app.py`,
`Catalogue.modular_modes`).

## Files

```
twin/modules.py                       the builder: build(experiment, modules, options) -> pages; offer_modules(); CLI
twin/module_page.py                   the runtime of the pages: Module (mounting, catch-up, deferred cells, truth, code boxes)
<instrument>/experiments/<name>/
    experiment.yml                    the experiment and its modules
    kit.py                            what its pages share at run time (instrument, files, catch-up, truth, figures)
    m1_....py, m2_....py ...          one generator per module: make(P) adds the cells of the page
    samples/*.yml                     samples of the experiment not in the instrument's library (variants to choose)
    pages/<configuration>/experiment.ipynb   the generated page (pages/default/: all modules, default options)
                                      (the m*.ipynb next to it: pages of one module, before 2026-12-01; kept for the
                                      classes that were given them)
```

## experiment.yml

A **presentation** (the introduction of an instrument: `kind: presentation`) has no `proposal`, `samples`,
`mounting` or `catch_up`: no sample to mount, the page is ready at once (`module_page.Module.start`), its state is kept
with the answers of the account (`progress/<user>/experiments/<id>/`). The app opens it from the introduction bar of the
instrument (`app.js`, `introBar`: every module ticked, the list of modules below the bar).


```yaml
id, instrument, instrument_title, exercise (the catalogue exercise it comes from), title, short, story
role:      the student's role and the client's request (top of every page)
mission:   one paragraph (catalogue, class wizard)
proposal:  {id, title}            the data go to the folder of this proposal, as with NICOS
context:   markdown                 the scientific context of the request, at the top of the page (any modules)
references: [...]                  its references, numbered under the context
samples:
  default: <sample>
  library: {<sample>: {label, story, presentation, references}}   what a teacher may offer (built-in, or
                                            samples/<sample>.yml); presentation (HTML) and references: what the
                                            sample is, shown with the mounting and the sample mounted (it follows
                                            the sample chosen)
  hidden:  {<sample>: [properties]}         what the student must find (not drawn, "?")
mounting:  {fixed: text, choice: text}      the step "Sample mounting"
catch_up:  {who: Maja}                      who measured the missing data "last night"
presets:   {<id>: {label, modules: [...]}}  ready-made selections (the former BSc/MSc versions become presets)
modules:   - id, title, level (HS/BSc/MSc), minutes, generator, measures (true: a measuring step), goal, learn: [...],
             so_far (text of the box; {name} = a true value of the sample, e.g. {sigma_matrix:.2f}),
             questions: [...], further: [...] (titles, for the wizard), needs: [catch-up keys], makes: [keys],
             question (the question of the module), assess (the questions that check each outcome of learn),
             hypothesis: {prompt, options, evidence} (optional: the first guess; see Didactics)
```

## Options of a configuration

| Option | Values | Effect on the pages |
|---|---|---|
| modules | any subset, in order | one section each in the page; "Module k of n" |
| `measure` | `panel` (default) / `nicos` | the panel of the instrument (`measure_panel.py`) in the page, or the NICOS commands and an *Open NICOS* button (app only) + the logbook |
| `further` | off (default) / on | the "Going further" questions of each module (higher level) |
| `code` | 1 (default) / 2 / 3 | 1: no code (Voila). 2: **Show this in Python** under figures and numbers: the code that makes them, folded, read-only, with *Copy* (it runs as it is: the student's folder is in it). 3: **Write your own analysis** in the Voila page itself (`M.own`, `code_editor.py`, since 2026-12-02): the task, the lines that load the data (*Already done for you*, run again before each run), an editor (line numbers, colors, Tab, Ctrl+Enter), *Run* / *Stop* / *Start from scratch*, what the code prints and its figures, a test of the result (`M.check`) and the solution, folded until the first run; one per experiment so far (meteorite module 3: Σ from T; LoKI module 3: R from Rg), the other modules unchanged |
| `samples` | one sample (fixed) or a list (the student chooses) | the step **Sample mounting** at the top of the first page opened; the choice is kept with the proposal |

`python modules.py build <experiment> [--modules ...|--preset ...] [--measure nicos] [--further] [--code 2]
[--samples a,b]` writes `pages/<configuration>/experiment.ipynb` (`default`, or a hash of the modules and options) and
`configuration.json` (modules, options, pages, total minutes). The page is rebuilt only when a source
(experiment.yml, kit, generator, modules.py, module_page.py) is newer. A module of the page is
`<page>#<module id>` for the classes (`modules.module_path`).

## How a page works

The first cell makes `X = module_page.Experiment(experiment, modules, quizzes, options)` and calls `X.start()`:
1. **Sample mounting** if no sample of the teacher's list is mounted for this proposal: the samples offered, their
   drawing (hidden properties not drawn), *Mount this sample*. A sample of `samples/` is copied to
   `<proposal>/samples/`, where the instrument and NICOS find the samples of a proposal. From the click on *Mount
   this sample* until the module open below has drawn its first pictures, the **loading screen** of the app covers
   the page (`module_page.loading_cover`: the same look as `CatalogueView.loadingCover`, CSS only; her request of
   2026-12-02). Below it, **the list of the
   modules** of the page: number, title (a link to its section), minutes, progress (questions answered).
2. Each module starts with `M = X.section("<module id>")`, `q = M.q`: its **section**, a header (Module k of n, title,
   minutes, progress, *Open* / *Fold*) and a body. Open at load: the first module whose questions are not all done
   (or `?module=<id>` in the address); the others folded. A section does nothing until it is opened: then, the
   sample mounted, its `needs` are checked: there, its cells run; missing, a box lists them, links the module above
   that measures them, and offers **"Maja takes them for me"** (`kit.make`, in a thread, with a progress bar) or
   **Check again** (the student measured them above). The catch-up is not taken at once: the student may be about to
   measure them in the section above.
3. Its texts are `M.md(...)` (folded with it, headings one level down) and its code cells `M.run(r'''...''')`: they
   run once the section is ready, their output in place, **in a namespace of the module** (a copy of the page's, with
   its `M` and `q`): a module never sees the variables of another. The questions are created in the order of the cells
   (their numbers Q1, Q2... never change), and their answers are computed from `M.truth`, the true values of the sample
   mounted (`kit.truth`, cached in `<proposal>/.twin/truth_<sample>.json`), never written in the page. A question on
   a value the student **measures** accepts every value a correct measurement can give (decision of 2026-12-02):
   `q.number(..., value=<true value>, accept=(lo, hi))` (e.g. the ratio of a clast: from 2.5 to the true ratio, the
   blur lowers it). The question then says "every value that a correct measurement can give is accepted" (no ±),
   "too large / too small" refer to the range, and the answer shown is the range with the true value; `tol` (default:
   half the range) only recognizes the typical mistakes. The same for code level 3: `M.check(name, v, target,
   accept=(lo, hi))`. A value **computed** from given numbers keeps `tol` (or `rel`).
4. A section's first opening is written for the progress: `opened.json` of the account (`<experiment>:<module>`, the
   app) or `web.json` of the online student (`<page>#<module>`, the class).
5. **The end of the page, once for all its modules** (her request of 2026-11-27; until 2026-12-02 every section had
   its own): **Your results** (`X.results()`: the questions of each module, from their logbooks, also the modules not
   opened this time, and a report to download) and **Submit** (`X.submit()`, `submit.PageSubmit`): one comment, one
   button, one file (the questions of every module, the logbook of the measurements, and `code/<module>.py`: the code
   the student wrote at level 3, with the result of its test, `own_result` of the state). Each module keeps its own
   record: `submitted.json` of the account gets `<experiment>:<module>` for every module of the page, and online one
   "submitted" record per module (the Live view and the Excel file follow each module; the comment and the
   measurements go with the first one; the Excel file has the columns *own analysis test* / *own analysis code*).
   `progress_summary.py` reads such a file as one row per module.

Code level 3 (`code_editor.py`): the student's code runs in the kernel of the page, in a copy of the namespace of
the module (the variables of the page cannot be broken), in a thread of its own: the page stays alive, *Stop*
interrupts it, and it stops by itself after 20 s (`code_editor.TIMEOUT`). `print`, `display` and the matplotlib
figures go into the block. The code of each module is kept in the state of the proposal (`own_code`) and given back
when the page is opened again. The editor is an anywidget written in `code_editor.py` (no server extension, nothing
from the internet); without anywidget, a plain text box. Until 2026-12-02 level 3 was a notebook for JupyterLab (the
`notebook` branches of `module_page.py` remain for the pages built then).

Data folder: as NICOS, `TWIN_RUN_ROOT/data/<instrument>/<proposal>/raw`; in the online version (one server,
anonymous students) one per student, `TWIN_RUN_ROOT/<instrument>/<session>/<proposal>/raw`. The state of the
experiment (sample mounted, catch-up done, the spot measured in the meteorite's module 5) is in
`<proposal>/.twin/experiment_<id>.json`.

Checks of the pages (not for students): `TWIN_MODULES_FOLDER` (a data folder of their own),
`TWIN_MODULES_AUTOMOUNT=<sample>`, `TWIN_MODULES_SYNC=1` (every section open, the catch-up taken at once, before the
next cell, as nbclient needs).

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

The builder adds the head of the page (title, role, the start cell), the head of each section (`M = X.section`,
level, goal, what you will learn, the So far box when the module before it is not in the page) and, once at the end
of the page, Your results and Submit (`X.results()`, `X.submit()`). In a section, `P.md` and `P.figure` become `M.md(...)` cells (Voila), so that they fold with it.

## Where the users see them (integrated 2026-11-27)

- **Catalogue of the app** (`container/twin_app.py`: `GET /twin/catalogue` attaches `modular` to the exercise of
  `exercise:`; `shell/app.js`, `modularBlock`): the briefing of the request shows **New: modules**, its modules as the
  ways in. A student gets the modules and options of their grade (`grades:` of experiment.yml, `modules.grade_choice`);
  the teacher view ("All levels", and the filter **Modules**) has a chip *NEW · n MODULES*, every module, and the
  options of the pages it opens (code 1-3, panel or NICOS, Going further, sample; kept on this computer).
  Each module has a checkbox (all ticked by default) and the request one button, *Open the 7 modules* / *Open 3
  modules*: `POST /twin/open {experiment, modules, options[, module]}` builds the page of the modules ticked
  (`modules.build`, cached) and opens it in Voila, at every code level;
  `POST /twin/reset {experiment, module}` starts a module again (answers, notebook and the state of the experiment put
  aside: the sample is taken off and mounted again, as in a class; the measurements stay). Progress per module: quiz `modules.quiz_of`, keys `<experiment>:<module>`.
  The BSc/MSc/beamtime ways in of the two exercises are still there (to retire when decided).
- **Classes** (`classes.py`): `offer()` lists every module as a page `<experiment>/<module>` (level `module`; its
  page `<page>#<module>`): the teacher still ticks modules, the class gets one page for them;
  `grid()` puts them under the row of their exercise (`row.experiment`: modules, presets, samples); `new()` /
  `update()` / `preview()` take `experiments=[{experiment, options}]` and keep in the class `experiments: {exp:
  {modules, options, pages: {module: "<page>#<module>"}}}`, the page built for the class (`class_options`: in a
  class, the panel, and code 1-2, or 3 only when the class runs in the container: `classes.code3_in_class()`, true
  when `classes.CLASSES_IN_CONTAINER` is set or the server itself runs in a container, since the students' code runs on
  the server of the class). Once students worked in a class its options
  stay and the modules given keep their page; modules added later get a page of their own. `student_view()` gives the
  start page **one card per page** ("4 modules, about 95 min"); `class_pages()`, `live()` and `results_xlsx()` keep
  one entry per module (`live()`: a row per student and module opened, from `web.json`, `<page>#<module>`; it counts
  the measurements of the module folders, not the catch-up ones).
- **Class wizard** (`app/shell/classes.js`): step 2, a request in modules unfolds into a checkbox per module and the
  ready-made selections (presets); step 3, per experiment: measure (panel; NICOS disabled, why), Going further, code
  (1, 2; 3 only if `options.code3_in_class`, otherwise disabled, why), samples (one for everybody, or a list the student chooses from).
- **Submit**: once per page (`submit.PageSubmit`, see "How a page works"), a record per module.
- **Start again** online (`web_user._start_again`): the answers of every module of the page
  (`classes._quiz_names`), and the state of the experiment (`<proposal>/.twin/experiment_<id>.json`, put aside): the
  student mounts a sample again. In the app, *Start again* stays per module.
- **Measuring panel**: `measure_panel.Panel(instr, proposal, samples, folder=M.folder, how="panel",
  device=M.instrument)` (public; `how="nicos"`: the button only; `show=False` + `.widget()`).
- Only `pages/default/` is in git (`.gitignore`); other configurations are built again when needed.

## Didactics: intended learning outcomes and inquiry (2026-12-18)

Every module follows two frames from the literature, checked by `tools/check_alignment.py`:

- **Intended learning outcomes (ILOs) and constructive alignment** (Biggs 1996; Biggs & Tang, *Teaching for Quality
  Learning at University*): `learn:` lists what the student **can do** at the end of the module, each line starting
  with a verb that can be observed and assessed (compute, predict, explain, choose, decide...; never "understand" or
  "know"), as in the course base of DTU ("A student who has met the objectives will be able to..."). The page shows
  them under **By the end of this module, you can:**. `assess:` gives, for each outcome, the questions that check
  it (numbers of Q1, Q2...; `bench` for the gestures of a bench, `game` for the score). Every outcome is assessed,
  every question checks an outcome. The outcomes never state a result (her rule of 2026-12-11).
- **Inquiry-based science education (IBSE)**: the inquiry cycle of Pedaste *et al.* (Educ. Res. Rev. 14, 47, 2015):
  orientation (the context, Maja's bubble), conceptualization (`question:`, shown as **Your question.**, and a
  first guess), investigation (the benches: explore, measure, interpret), conclusion (the end of the module), and
  discussion (the guess judged against the results). Guided inquiry (level 3 of Banchi & Bell, Science and Children
  46, 26, 2008): the question and the method are given, the student finds the answer; the games and the beamtime
  grade open it further (the student plans). Guidance stays strong, as the meta-analysis of Lazonder & Harmsen (Rev.
  Educ. Res. 86, 681, 2016) recommends for novices.
- **The first guess** (`hypothesis: {prompt, options, evidence}`, `inquiry.py`): only in modules whose benches do not
  already start with a prediction. Not graded; it comes back at the end of the module, where the student judges it
  (confirmed, partly right, refuted) and names the result that decided it. Kept in the state of the experiment
  (`inquiry`). Not in the meteorite: her design, her call.

## Not done yet

- The meteorite has one piece to choose: the piece of Naver et al. A second piece (`meteorite_nwa7034_b`, another seed
  of `odin/samples/gen_nwa7034.py`) is used by the game only; offered to choose, it was the same exercise again
  (removed from the choice on 2026-12-07).
- In the app, the data of a module go to the shared proposal folder of the computer (as NICOS): two accounts on one
  computer share the sample mounted and the files.
