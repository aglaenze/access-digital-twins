"""Module 7 of the introduction to ODIN: what ODIN is used for (Bragg edges, tomography), and everything that sets
the instrument.
The texts are in odin_intro_texts.py."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import odin_intro_texts as texts  # noqa: E402


def make(P):
    texts.emit_module(P, "m7_uses")
