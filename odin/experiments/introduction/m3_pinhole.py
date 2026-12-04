"""Module 3 of the introduction to ODIN: the pinhole, sharp or bright; the collimation ratio L/D.
The texts are in odin_intro_texts.py, shared with the one-page version odin/ODIN_intro.ipynb."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import odin_intro_texts as texts  # noqa: E402


def make(P):
    texts.emit_module(P, "m3_pinhole")
