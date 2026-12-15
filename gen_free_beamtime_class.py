"""Generates the free beamtime of a class: a web page (Voila, no code, no NICOS) per instrument,

    odin/exercises/free_beamtime/ODIN_free_beamtime_class.ipynb
    loki/exercises/free_beamtime/LoKI_free_beamtime_class.ipynb

offered to the classes by classes.offer() as "Free beamtime" (the teacher ticks it in the table of the pages). The
logic is in free_beamtime_page.py; this page only gives the steps their texts, each with a small "?" (nb_tools.help_tip:
what is done at this step, and how). It follows the starter notebook of the free beamtime of the app
(gen_free_beamtime.py: the axes, the proposal first, then the samples, the measurements, the files, the answer), with
the measurement panel of the MSc notebooks (measure_panel.py) instead of NICOS.

    python gen_free_beamtime_class.py
"""
import os
import sys

import nbformat as nbf

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from nb_tools import help_tip            # noqa: E402

NAMES = {"odin": "ODIN", "loki": "LoKI"}
WHAT = {
    "odin": "the imaging instrument of ESS: radiographs and tomographies (the camera, natural mode), and images "
            "in wavelength (Bragg edges, strain: the Timepix3 camera and the choppers)",
    "loki": "the small-angle scattering instrument (SANS) of ESS: the size and the shape of objects from 1 to 100 nm "
            "(particles, pores, molecules) in a liquid or a solid",
}

INTRO = """# Free beamtime on {NAME}

No exercise here: **your own question**. You are a user of ESS with a beamtime on **{NAME}**, {what}. As at ESS, the
beamtime starts with a **proposal**: what you want to learn, on which sample, why neutrons and {NAME} can answer it,
and how you will measure. The user office of the twin gives your proposal its number (or the app gave it, when you made
this free beamtime); your files then go to its own folder.

1. **Your proposal**: its sections, as in a real proposal (nothing is measured without it).
2. **Your samples**: those you put on the sample changer (from the library, or your own).
3. **Measure**: the panel of the instrument, as in NICOS (set the devices, then count).
4. **Look into your files**: what each file contains (its metadata), and its raw image.
5. **Analyze**: your images made into numbers (ODIN: transmission, edges, tomography, wavelength).
6. **Your answer**, then submit it to your teacher.

Everything happens in this page: no code to write. Your texts are kept: you can come back to the page (same browser)
and go on. Each step has a small **?**: a click tells what the twin does at that step, and how.
"""

ANALYZE_LINE = "5. **Analyze**: your images made into numbers (ODIN: transmission, edges, tomography, wavelength).\n"

HELP = {
    "axes": ("The same three axes everywhere in the twin: in the panel (<i>Stage x</i>, the rotation), in the sample "
             "builder (the sizes x, y, z of a sample) and in NICOS. They are the axes of McStas, the simulation behind "
             "the twin: z follows the beam, y points up, and x completes them (horizontal)."),
    "proposal": ("Your texts are saved on the server, in your own folder, each time you click the button. <b>Submit "
                 "my proposal</b> sends them to the user office of the twin, which gives your proposal a number at "
                 "once (at ESS, a review panel first ranks all the proposals, months before the beamtime). The "
                 "number names the folder where every file you measure is written: "
                 "<code>data/{instr}/&lt;number&gt;/raw</code>. Write after each instruction (after "
                 "its \":\"): a field that still holds only its instructions counts as empty."),
    "samples": ("Each sample of the library is a model: its shape, its sizes and its materials, with their neutron "
                "cross sections (from the NCrystal library). The twin uses this model to simulate, with McStas, how "
                "the neutrons cross the sample. Ticking a sample puts it on the sample changer of the panel (step 3): "
                "nothing is measured yet."),
    "coach": ("The coach asks the twin for the number of neutrons per second of each setting, through your sample. "
              "Counting statistics then give the time a precision needs: N neutrons have a relative noise of 1/√N "
              "(Poisson statistics). The overheads (start, sample changes, alignment, readout, rotation steps, open beams and darks, beam interruptions) are assumptions, written "
              "in the plan it makes."),
    "measure_odin": ("The panel moves the devices of the twin (the same names as in NICOS). <b>Count</b>, <b>Camera "
                     "image</b> or <b>Run the tomography</b>: the twin simulates with McStas the neutrons of the "
                     "source through the instrument and your sample (once per setting, then kept), draws at random "
                     "those of your counting time and of the power of the source (Poisson statistics, as on a real "
                     "detector), and writes them in a NeXus file, as the file writer of ESS. The picture under the "
                     "buttons is the raw data of that file."),
    "measure_loki": ("The panel moves the devices of the twin (the same names as in NICOS). <b>Count</b>: the twin "
                     "simulates with McStas the neutrons of the source through the collimation and your sample (once "
                     "per setting, then kept: the first count of a setting takes up to a few minutes), draws at "
                     "random those of your counting time (Poisson statistics, as on a real detector), and writes "
                     "them in a NeXus file, as the file writer of ESS. The picture under the button is the raw data "
                     "of that file: the rear detector."),
    "files": ("<b>Look inside</b> opens the file with h5py (a reader of HDF5 files, the format of NeXus) and lists "
              "its groups and datasets: their names, sizes, units and first values. <b>See the image</b> counts, "
              "pixel by pixel, the neutrons the file holds ({image}). A tomography is one entry of the list: one of "
              "its images, a sinogram, and one slice of the sample rebuilt by filtered back-projection."),
    "analyze_odin": ("Everything is computed from your files, as the reduction of ESS would: the transmission T = (I − "
                     "dark) / (open beam − dark) with each image divided by its exposure; the error of a mean is the "
                     "scatter of its pixels divided by √N; an edge is fitted with an error function (a sharp step "
                     "blurred by a Gaussian), whose full width at half maximum is the blur b; a tomography is rebuilt "
                     "by filtered back-projection (a ramp filter with a Hamming window), slice by slice; in the "
                     "wavelength tab, T(λ) = (counts of the image / its exposure) / (counts of the open beam / its "
                     "exposure), bin by bin, with the counting error √(1/N + 1/N₀) on ln T."),
    "answer": ("Your answer is saved with your proposal (button <b>Save my answer</b>); your teacher receives it with "
               "your proposal and the list of your files when you submit. Write after each instruction: a field "
               "that still holds only its instructions counts as empty."),
    "submit": ("Sent to your teacher: your proposal (its sections, also as proposal.md), your samples, your answer, and the "
               "list of your measurements with their titles. Your files stay in the folder of your proposal."),
}
IMAGE = {"odin": "the camera image, or the Timepix3 events summed over their time of flight",
         "loki": "the events of the rear detector, summed over their time of flight"}

FILES = ("## 4. Look into your files\n\nHere you **investigate the metadata**: what a NeXus file contains. The settings "
         "of the instrument and of the sample during the measurement, its start and its duration, the proton charge "
         "of the source, and where the counts are kept. The data are **not used here as they are**: raw counts mean "
         "little alone. The analysis (the *reduction*) combines them with the references ({refs}) and normalizes "
         "them. *See the image* shows the raw counts, before any reduction: a check that each measurement is what "
         "you meant.")
REFS = {"odin": "open beam and dark", "loki": "empty beam, and solvent or empty cell"}

STEPS = [
    ("## Before you start: the axes", "axes", "page.axes()"),
    ("## 1. Your proposal\n\nAs in a real proposal at ESS, in its sections 0 to 7: the instrument and why, the "
     "background, the **proposed experiment** (a precise question that a measurement can answer: not \"what is this "
     "rock?\" but \"is there water in this rock, and where?\"; why neutrons, why {NAME}), earlier results, the "
     "samples, the **plan and the beam time** (the measurements in order, with the **references** your analysis "
     "needs: without them a measurement cannot be normalized), the safety, and the references. Each section starts "
     "with short instructions: write after each \":\". Sections 2 and 5 are needed; the proposal coach (below) can "
     "write section 5 from your plan. Click **Submit my proposal**: the user office gives it a number at once.",
     "proposal", "page.question()"),
    ("## 2. Your samples\n\nOpen **Choose samples**: the samples of the library of {NAME}, and yours, each with its "
     "picture and its **Details** (what is to be found in an exercise sample stays \"?\"). **Select** the ones you "
     "want, then **Put them on the sample changer**.", "samples", "page.samples()"),
    ("### Optional: plan your beamtime with the proposal coach\n\nBefore measuring, plan as a future ESS user does "
     "in a proposal: **what to measure first**, and **how much beam time** do you need? The coach takes the real "
     "neutron flux of each setting from the twin of {NAME}, with your sample, and counting statistics give the time "
     "for the precision you want; overheads (start, sample changes, alignment, readout, rotation steps, open beams "
     "and darks, beam interruptions) are added, written as assumptions. The total comes in 8-hour shifts, drawn shift "
     "by shift, and the coach can write section 5 of your proposal (the plan and the beam time) for you. Then measure "
     "(step 3): you will see whether the twin agrees with the coach. You may skip this part.", "coach",
     "page.coach()"),
    ("## 3. Measure\n\nSet the devices, then measure. One file per measurement, in the folder of your proposal: give "
     "each one a title (\"open beam\", \"sample 30 s\"…), you will need it to find your files. Right after each "
     "measurement, its raw image appears under the buttons. Follow your plan, and change it when a measurement tells "
     "you something new.", "measure_{instr}", "page.measure()"),
    (FILES, "files", "page.files()"),
    ("## 5. Analyze\n\nYour files made into numbers, without code. **Images**: the transmission of a camera image, "
     "a box (mean, scatter, error of the mean, −ln T, Σ for a thickness), a line (a profile; an edge fitted: the blur). "
     "**Tomography**: your projections rebuilt, two slices, Σ in a ball (the matrix around, their ratio, the excess "
     "summed), kept as cards; a line across an edge of a slice gives the blur of the tomography. **Wavelength**: a "
     "histogram image of the Timepix3 and its open beam: Σ(λ) in two boxes, and their ratio. Click **＋ Keep** on what "
     "your answer needs: it is listed in *What you kept*.", "analyze_{instr}", "page.analyze()"),
    ("## 6. Your answer\n\nThe answer to your question, from what you measured: which measurement shows it, how sure "
     "you are, what limits it, what you would measure next. Write after each \":\".", "answer", "page.answer()"),
    ("## Submit your work\n\nYour proposal, your answer and the list of your measurements are sent to your teacher.",
     "submit", "_ = page.submit()"),
]

# The beamtime of an experiment made of modules (the app's "Beamtime", 2026-12-08): the same page, the same steps
# and texts, but the proposal is the experiment's, already written and accepted (read-only: free_beamtime_page.
# accepted_proposal), its samples already on the sample changer, and no proposal coach. Any change to the free
# beamtime above is made here too: the two pages stay the same format.
BEAMTIME_INTRO = """# Beamtime on {NAME}

You are a user of ESS with a beamtime on **{NAME}**, {what}. Your **proposal** was accepted by the review committee:
it is below, it cannot be changed any more, and your sample is already on the sample changer. The rest is yours: plan,
measure, look into your files and answer the question of your proposal. Your files go to the folder of your proposal.

1. **Your proposal**: accepted, read it first (what you promised to measure, and the beam time you have).
2. **Your samples**: on the sample changer, mounted by the instrument team.
3. **Measure**: the panel of the instrument, as in NICOS (set the devices, then count).
4. **Look into your files**: what each file contains (its metadata), and its raw image.
5. **Analyze**: your images made into numbers (ODIN: transmission, edges, tomography, wavelength).
6. **Your answer**, then submit it to your teacher.
"""
BEAMTIME_TEXTS = {
    "proposal": "## 1. Your proposal\n\nAccepted by the review committee, as in a real beamtime at ESS: its sections 0 to "
                "7, read-only. Read the **proposed experiment** (section 2) and the **plan and the beam time** (section "
                "5): they are what you measure now.",
    "samples": "## 2. Your samples\n\nThe samples of your proposal (section 4), already on the sample changer.",
}


SETUP = """import sys, os, warnings
warnings.filterwarnings("ignore")
sys.path[:0] = [os.path.abspath("../../.."), os.path.abspath("../..")]     # twin/ and twin/{instr}/
import web_user
web_user.sign_in()            # the online version: the anonymous student of the start page
import free_beamtime_page as fb
page = fb.FreeBeamtime.from_address("{instr}")   # the app: ?proposal=<number>[&sample=<name>]; a class: none"""


def main():
    for (instr, name), beamtime in [(x, b) for b in (False, True) for x in NAMES.items()]:
        intro = (BEAMTIME_INTRO if beamtime else INTRO).format(NAME=name, what=WHAT[instr])
        if instr != "odin":              # (LoKI: no analysis bench yet: no step 5, the answer is step 5)
            intro = intro.replace(ANALYZE_LINE, "").replace("6. **Your answer**", "5. **Your answer**")
        cells = [nbf.v4.new_markdown_cell(intro),
                 nbf.v4.new_code_cell(SETUP.format(instr=instr))]
        for text, key, code in STEPS:
            if beamtime and key == "coach":
                continue
            if key.startswith("analyze") and instr != "odin":
                continue
            text = BEAMTIME_TEXTS.get(key, text) if beamtime else text
            if instr != "odin":
                text = text.replace("## 6. Your answer", "## 5. Your answer")
            tip = help_tip(HELP[key.format(instr=instr)].format(instr=instr, image=IMAGE[instr]))
            cells += [nbf.v4.new_markdown_cell(text.format(NAME=name, refs=REFS[instr]) + "\n\n" + tip),
                      nbf.v4.new_code_cell(code)]
        for c in cells:
            c.metadata["editable"] = False
            c.metadata["deletable"] = False
            if c.cell_type == "code":
                c.metadata["jupyter"] = {"source_hidden": True}
        nb = nbf.v4.new_notebook()
        nb["cells"] = cells
        nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        page = f"{name}_beamtime_class.ipynb" if beamtime else f"{name}_free_beamtime_class.ipynb"
        out = os.path.join(ROOT, instr, "exercises", "free_beamtime", page)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        nbf.write(nb, out)
        print("written", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
