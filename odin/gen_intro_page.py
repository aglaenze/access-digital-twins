"""Generates twin/odin/ODIN_intro.ipynb: the introduction to ODIN (all levels), shown by Voila as the first card of
ODIN in the catalogue of the app (odin/exercises/introduction/exercise.yml).

    python gen_intro_page.py

How the instrument works (source, guide, pinhole, time of flight, choppers) and what it is used for, with pictures to
try and questions all along. No code to read or write, no measurement: about 40 minutes. The figures come from
gen_intro_figures.py (twin/figures/), the interactive pictures from intro_widgets.py.
Numbers: distances of the official McStas model (odin_mcstas.py); λ[Å] = 3956 / v[m/s]; 14 pulses per second of
2.86 ms; flux of the WFM mode (δ = 0.30 m) = 7 % of the natural mode (measured on the model, odin/README § 9.6).
"""
import os
import sys

import nbformat as nbf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from nbfig import figure_cell  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "experiments", "introduction"))
import odin_intro_texts as T  # noqa: E402  (texts shared with the page in modules, 2026-12-04)

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))
fig = lambda name, caption: cells.append(figure_cell(name, caption))

md(r"""
# Introduction to ODIN

**Welcome to the Neutron Solutions Team of ESS.** This is your first day. Requests will soon arrive from Fyr Energy
Island, from the Mars team and from the team itself; before that, Maja, the instrument scientist of ODIN, shows you
the instrument.

ODIN is the **neutron imaging** instrument of the European Spallation Source (ESS). It takes pictures *through*
objects, as an X-ray machine does, but with neutrons. This page explains how it works and what it is used for, before
you measure with it. There is nothing to compute by hand and no code: read, try the pictures, answer the questions.

**What you will know at the end**
1. what a neutron picture shows that an X-ray picture does not;
2. the parts of ODIN, from the source to the camera, and how large the beam is on the sample;
3. how the size of a hole sets the sharpness of the picture;
4. how ODIN knows the wavelength of each neutron: the time of flight;
5. what the choppers are for;
6. how the neutrons are detected: the lens and the field of view, the two cameras, the sharpness;
7. which exercises of the catalogue use which capability;
8. everything that sets the instrument, in one table: what you choose, what is fixed.
""")

code(r"""
import sys, os, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.abspath(".."))
import intro_widgets as iw
import web_user
web_user.sign_in()            # the online version: the anonymous student of the start page (nothing to do in the app)
import quiz
q = quiz.Quiz("odin_intro")
""")

T.emit_page(md, fig, code)       # parts 1 to 8: texts shared with the page in modules (odin_intro_texts.py)

code(r"""
q.report()
""")

code(r"""
import submit
_ = submit.Submit("odin/exercises/introduction", "bsc", quiz=q)
""")

md(r"""
**Next.** Click **Catalogue** at the top left of this page, then open your exercise (the first chapter of your
thread).
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out_nb = os.path.join(HERE, "ODIN_intro.ipynb")
nbf.write(nb, out_nb)
print("written:", out_nb, len(cells), "cells")
