"""Module 8 of the introduction to ODIN: the game (her rule of 2026-12-02: every page in modules ends with a game).
Two shifts of beam time, six samples: the student chooses the pinhole and the chopper mode of each
(intro_widgets.odin_game); the score goes to the questions of the module."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import odin_intro_texts as texts  # noqa: E402


def make(P):
    P.md(texts.GAME)
    P.code(texts.GAME_CODE)
    P.md(texts.NEXT)
