"""Module 1 of the introduction to ODIN: a picture made with neutrons (contrast of neutrons and X-rays).
The texts are in odin_intro_texts.py, shared with the one-page version odin/ODIN_intro.ipynb."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import odin_intro_texts as texts  # noqa: E402


def make(P):
    texts.emit_module(P, "m1_contrast")
