"""Module 2 of the introduction to ODIN: the beamline, the time between two pulses, and the size of the beam on
the sample (her question on LoKI of 2026-12-03, applied to ODIN).
The texts are in odin_intro_texts.py, shared with the one-page version odin/ODIN_intro.ipynb."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import odin_intro_texts as texts  # noqa: E402


def make(P):
    texts.emit_module(P, "m2_beamline")
