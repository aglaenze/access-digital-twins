"""Generates the starter notebooks of the free beamtime (no exercise: your own question, your own samples), one per
instrument, from the beamtime starter of an exercise of that instrument (one source: the tools stay the same):

    odin/exercises/free_beamtime/ODIN_free_beamtime.ipynb   (from odin/exercises/iron_bragg_edges/ODIN_iron_beamtime.ipynb)
    loki/exercises/free_beamtime/LoKI_free_beamtime.ipynb   (from loki/exercises/free_beamtime/LoKI_starter_source.ipynb,
                                                            gen_starter_source.py there)

Before the measurements in NICOS, a section "Plan your beamtime: the proposal coach" (proposal_coach.py): how long
the student's measurements would take at ESS, and what to measure first.

The proposal cell starts with short instructions ending with ":" (the same as the class page, free_beamtime_page.PROMPTS:
the sections of a real beamtime proposal), the student writes after each one. The axes of the twin come first (a small
drawing, nb_tools.axes_png, attached to the cell). Each step has a small "?" (nb_tools.help_tip: what is done there, and
how). "Look into your files" (measure_panel.file_browser): the metadata of each file, and its raw image (a tomography:
its images, a sinogram and one reconstructed slice).

The folder free_beamtime has no exercise.yml: the catalogue shows it as the card "Free beamtime" of the instrument.

    python gen_free_beamtime.py        (after the gen_notebooks.py of the exercises)
"""
import os
import sys

import nbformat as nbf

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import free_beamtime_page as fbp          # noqa: E402  (the instructions of the proposal: one source)
import nb_tools                           # noqa: E402
SOURCES = {"odin": ("ODIN", "odin/exercises/iron_bragg_edges/ODIN_iron_beamtime.ipynb", "1234"),
           "loki": ("LoKI", "loki/exercises/free_beamtime/LoKI_starter_source.ipynb", "3001")}

INTRO = r"""# Free beamtime on {name}: starter notebook

No exercise here: **your own question**. Write it down first (below), as in a beamtime proposal at ESS: what do you
want to learn, on which sample, and why neutrons and {name} can answer it. Then plan your measurements (which
references does your analysis need? how long? in which configuration?), measure in NICOS (button *Open NICOS*), and
analyze your files here. Your own samples can be designed with the *Sample builder*: they appear on the sample changer
of NICOS.

**Your proposal**: each free beamtime is a new proposal of the user office of the twin, made by the app (button *New
free beamtime*, or *Import a proposal* for a real one): its number is in `PROPOSAL` below. In NICOS, tab *Experiment*:
**Find my proposal**, choose it, **Apply**. No sample is imposed: mount any sample of the library, or your own. Your files are in
`data/{instr}/<proposal>/raw`.

"""


FREE_SAMPLE = ("## 1. Your sample\n\nThe sample changer of {NAME} holds the samples of the library (in NICOS, "
               "`sample_info()` describes the one mounted). For your own question, design a sample with the sample "
               "builder; start from an example, a model saved by someone, or a sample of the library. It is saved "
               "with your free beamtime and appears on the sample changer of NICOS: `move(sample_holder, 'its_name')`.")


COACH = """## Plan your beamtime: the proposal coach

Before measuring, plan as a future ESS user does in a proposal: **what to measure first**, and **how much beam
time** do you need? Two tools, with numbers computed by the twin of {name} (never typed in):

* **What should I measure first?** {strategy}
* **How long would this take at ESS?** Choose your sample, the precision you need ({precision}), the setting
  ({setting}), radiographs or a tomography (projections over 180°), the open beam (images per set, repeated) and
  the number of samples, and the power of the source (2 MW now, 5 MW later). The coach takes the real neutron flux of
  that setting from the twin, {flux}, and Poisson statistics give the counting time. Overheads (start, sample
  changes, alignment, readout, rotation steps, open beams and darks, beam interruptions) are added: these are
  assumptions, written in the plan, to check with the instrument scientists. *Add to my plan* each kind of
  measurement; the total comes in 8-hour shifts, drawn shift by shift, with a text for section 5 of your proposal
  (the plan and the beam time). *Save in my proposal folder* keeps it (markdown).

Then measure in NICOS (below): you will see whether the twin agrees with the coach.
"""
COACH_TEXT = {
    "odin": dict(precision="noise of the image per pixel or region, or the position of a Bragg edge",
                 setting="chopper mode and pinhole",
                 flux="with the transmission of your sample (NCrystal)",
                 strategy="Instrument scientists work like a funnel: a few seconds of camera images in "
                          "natural mode (the most neutrons, all wavelengths added) to see where the contrast is, a minute in natural mode for the "
                          "spectrum of one region (are there Bragg edges, where?), and only then the slow, precise WFM "
                          "mode where it matters. The twin measures the three steps on your sample, and the same beam "
                          "time spent in WFM mode from the start."),
    "loki": dict(precision="uncertainty of I(Q) in a Q range",
                 setting="collimation and detector distance",
                 flux="with the scattering of your sample (a McStas simulation of it)",
                 strategy="A short survey with the 3 m collimation (the most neutrons) shows the shape of I(Q); "
                          "the long collimation and far detector (fewer neutrons, lower Q) only if your question "
                          "needs them. The twin compares both for your sample."),
}


def proposal_cell(instr, name):
    """The proposal of the student: the instructions of each part, one per line, to complete after the ":"."""
    def items(key):
        return "\n".join(f"- {line}" for line in fbp.template(key, instr).splitlines())
    secs = "\n\n".join(f"**{t}**\n\n{items(k)}" for k, t, _, _ in fbp.SECTIONS)
    return (f"## My proposal\n\nAs in a real proposal at ESS, in its sections 0 to 7. Double-click this cell and write "
            f"after each instruction (after its \":\"); a line left as it is counts as empty.\n\n**Title:** \n\n"
            f"{secs}\n\n" + nb_tools.help_tip(HELP["proposal"].format(instr=instr)))


HELP = {
    "proposal": ("This cell is your proposal, kept in this notebook (and sent with it when you submit). The number of "
                 "your free beamtime (<code>PROPOSAL</code> below) was given by the user office of the twin when the "
                 "app made it; at ESS a review panel first ranks all the proposals, months before the beamtime. Every "
                 "file you measure goes to its folder, <code>data/{instr}/&lt;number&gt;/raw</code>."),
    "axes": ("The axes of McStas, the simulation behind the twin: z follows the beam, y points up, x completes them "
             "(horizontal). NICOS, the panel and the sample builder use the same ones."),
    "sample": ("Each sample of the library is a model: its shape, its sizes and its materials, with their neutron "
               "cross sections (from the NCrystal library). The sample builder makes a new model and saves it with "
               "your free beamtime; NICOS mounts it by its short name. The twin then simulates, with McStas, how the "
               "neutrons cross it."),
    "coach": ("The coach asks the twin for the number of neutrons per second of each setting, through your sample. "
              "Counting statistics then give the time a precision needs: N neutrons have a relative noise of 1/√N "
              "(Poisson statistics). The overheads (start, sample changes, alignment, readout, rotation steps, open beams and darks, beam interruptions) are assumptions, written "
              "in the plan it makes."),
    "nicos": ("NICOS, the control software of ESS, moves the devices of the twin. At each count the twin simulates "
              "with McStas the neutrons of the source through the instrument and your sample (once per setting, then "
              "kept), draws at random those of your counting time and of the power of the source (Poisson "
              "statistics, as on a real detector), and the file writer writes them in a NeXus file, in the folder of "
              "your proposal."),
    "files": ("<b>Look inside</b> opens the file with h5py (a reader of HDF5 files, the format of NeXus) and lists its "
              "groups and datasets: their names, sizes, units and first values. <b>See the image</b> counts, pixel by "
              "pixel, the neutrons the file holds ({image}). A tomography (images titled <code>... rot=angle</code>) "
              "is one entry of the list: one of its images, a sinogram, and one slice of the sample rebuilt by "
              "filtered back-projection. Your own code reads the same files below, with the tools listed at the top."),
    "answer": ("Your answer stays in this notebook; your teacher receives it with your measurements when you submit."),
    "submit": ("The file for your teacher holds this notebook (saved) and the list of your measurements; your files "
               "stay in the folder of your proposal."),
}
IMAGE = {"odin": "the camera image, or the Timepix3 events summed over their time of flight",
         "loki": "the events of the rear detector, summed over their time of flight"}
REFS = {"odin": "open beam and dark", "loki": "empty beam, and solvent or empty cell"}
FILES = ("## Look into your files\n\nHere you **investigate the metadata**: what a NeXus file contains. The settings of "
         "the instrument and of the sample during the measurement, its start and its duration, the proton charge of "
         "the source, and where the counts are kept. The data are **not used here as they are**: raw counts mean "
         "little alone. Your analysis (the *reduction*, below) combines them with the references ({refs}) and "
         "normalizes them. *See the image* shows the raw counts of a file, before any reduction: a check that each "
         "measurement is what you meant. *Refresh the list* after new measurements in NICOS.\n\n")


def _tip(cell, key, **fmt):
    cell.source = cell.source.rstrip() + "\n\n" + nb_tools.help_tip(HELP[key].format(**fmt))


def main():
    for instr, (name, src, number) in SOURCES.items():
        nb = nbf.read(os.path.join(ROOT, src), as_version=4)
        cells = nb.cells
        k = next((i for i, c in enumerate(cells) if c.cell_type == "markdown"
                  and c.source.startswith("## Check your results")), len(cells))
        cells = nb.cells = cells[:k]                                   # no check: there is no true answer here
        first = cells[0].source
        tools = first[first.index("**Tools**"):]                     # the list of tools of the starter
        cells[0] = nbf.v4.new_markdown_cell(INTRO.format(name=name, instr=instr) + tools)
        # the drawing at the size of the class page (nb_tools.axes: 520 px, its sentence beside it); a markdown image
        # took the whole width of the notebook, its labels much larger than the text (her remark, 2026-12-01)
        axes = nbf.v4.new_markdown_cell("## Before you start: the axes\n\n" + nb_tools.axes(instr, show=False)
                                        + "\n\n" + nb_tools.help_tip(HELP["axes"]))
        axes.metadata["editable"] = False
        axes.metadata["deletable"] = False
        cells.insert(1, axes)
        cells.insert(2, nbf.v4.new_markdown_cell(proposal_cell(instr, name)))
        # no proposal sheet here: the question is the student's own; the proposal number "1000" is replaced by the
        # number of the free beamtime in the student's copy (container/twin_app.py, Open with a proposal)
        cells = nb.cells = [c for c in cells if not (c.cell_type == "markdown" and c.source.startswith("**Your proposal**"))]
        for c in cells:
            if c.cell_type == "code" and "nb_tools.proposal(" in c.source:
                c.source = c.source.split("nb_tools.proposal(")[0].rstrip()
                c.metadata["jupyter"] = {"source_hidden": True}
            if c.cell_type == "markdown" and c.source.startswith("## 1. Your sample"):
                c.source = FREE_SAMPLE.format(instr=instr, NAME=name)
                _tip(c, "sample")
            if c.cell_type == "code" and "nb_tools.proposal_sample(" in c.source:
                c.source = (f'nb_tools.sample_builder("{instr}", "1000")\n'
                            f'nb_tools.imported_samples("{instr}", "1000")   # a real proposal: its samples to build')
            if c.cell_type == "markdown" and c.source.startswith("## 2. Your measurements, in NICOS"):
                c.source = c.source.replace("choose your proposal", "choose your free beamtime (its number is "
                                            "PROPOSAL below)").replace(" your budget is in your proposal.", " no budget.").replace(" (e.g. `iron_plate`)", "").replace(" (e.g. `silica_spheres`, `d2o`, `empty_beam`)", "").replace(
                                            "(e.g. `iron_plate`)", "(`sample_info()`)")
                _tip(c, "nicos")
            if c.cell_type == "code" and "FOLDER = " in c.source and f"/{number}/raw" in c.source:
                c.source = (f"from {instr}_paths import TWIN_RUN_ROOT\nimport datetime\n"
                            f"PROPOSAL = \"1000\"          # the number of this free beamtime (set by the app)\n"
                            f"FOLDER = f\"{{TWIN_RUN_ROOT}}/data/{instr}/{{PROPOSAL}}/raw\"")
            if c.cell_type == "markdown" and c.source.startswith("## Results for the committee"):
                c.source = ("## My answer\n\nDouble-click this cell and write after each instruction.\n\n"
                            + "\n".join(f"- {line}" for line in fbp.template("answer", instr).splitlines()))
                _tip(c, "answer")
        k = next(i for i, c in enumerate(cells) if c.cell_type == "markdown"
                 and c.source.startswith("## 2. Your measurements, in NICOS"))
        coach_md = nbf.v4.new_markdown_cell(COACH.format(name=name, **COACH_TEXT[instr]))
        _tip(coach_md, "coach")
        coach_code = nbf.v4.new_code_cell(f'import proposal_coach' + chr(10) + f'_ = proposal_coach.coach("{instr}", "1000")')
        coach_code.metadata["jupyter"] = {"source_hidden": True}
        for c in (coach_md, coach_code):
            c.metadata["editable"] = False
            c.metadata["deletable"] = False
        cells[k:k] = [coach_md, coach_code]
        # "Look into your files": the metadata and the raw images, before the student's own analysis
        k = next(i for i, c in enumerate(cells) if c.cell_type == "markdown" and c.source.startswith("## Your analysis"))
        files_md = nbf.v4.new_markdown_cell(FILES.format(refs=REFS[instr]) +
                                            nb_tools.help_tip(HELP["files"].format(image=IMAGE[instr])))
        files_code = nbf.v4.new_code_cell(f'import measure_panel\n'
                                          f'measure_panel.file_browser(FOLDER, "{instr}", refresh_after_each=False)')
        files_code.metadata["jupyter"] = {"source_hidden": True}
        for c in (files_md, files_code):
            c.metadata["editable"] = False
            c.metadata["deletable"] = False
        cells[k:k] = [files_md, files_code]
        cells.append(nbf.v4.new_markdown_cell("## Submit your work" + chr(10) + chr(10) + "When you are done: save this "
                     "notebook (*Save*), then submit. The file for your teacher is made from your measurements and "
                     "your notebook."))
        _tip(cells[-1], "submit")
        cells.append(nbf.v4.new_code_cell(f"import submit" + chr(10) + f"_ = submit.Submit(\"{instr}/exercises/free_beamtime\", "
                                          f"\"free\", title=\"Free beamtime on {name}\")"))
        cells[-1].metadata["jupyter"] = {"source_hidden": True}
        for c in (cells[0], cells[-2], cells[-1]):        # the cells made here are locked too (they still run)
            c.metadata["editable"] = False
            c.metadata["deletable"] = False
        out = os.path.join(ROOT, instr, "exercises", "free_beamtime")
        os.makedirs(out, exist_ok=True)
        f = os.path.join(out, f"{name}_free_beamtime.ipynb")
        nbf.write(nb, f)
        print("written", os.path.relpath(f, ROOT))


if __name__ == "__main__":
    main()
