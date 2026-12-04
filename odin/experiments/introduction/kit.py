"""The kit of the introduction to ODIN (module_page.Module.kit): a presentation, with no sample, no measurement and no
catch-up, so almost nothing; the texts shared with the one-page version are in odin_intro_texts.py."""
import os
import sys

TRUTH_VERSION = 1
NEEDS = {}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))       # (odin_intro_texts.py)


def instrument(M):
    return None


def truth(M):
    return {}


def have(M, key):
    return True


def make(M, key, say):
    raise KeyError(key)


def so_far_figure(M, module_id):
    """No figure in the So far box of a presentation."""
    return None
