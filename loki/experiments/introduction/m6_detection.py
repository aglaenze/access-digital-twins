"""Module 6 of the introduction to LoKI: detecting the neutrons, with pictures (her remark of 2026-12-03: "La section 6
manque d'images": loki_detection.png, explained panel by panel)."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loki_intro_texts as texts  # noqa: E402


def make(P):
    P.md("## Detecting the neutrons")
    P.figure("loki_detection.png", "(a) A tube of 7 straws coated with boron-10: a neutron absorbed in the coating. "
             "(b) The position along the straw, from the share of the charge at its two ends. (c) One event turned into "
             "an angle, a wavelength and Q.")
    P.md(texts.DETECTION)
    P.code(r"""
q.choice("Figure (b): a neutron hits a straw of 1 m, and end A receives 80 % of the charge. Where did it hit?",
         ["20 cm from end A: the end closer to the neutron receives more of the charge.",
          "80 cm from end A: the share of the charge at A is the distance traveled from A.",
          "In the middle: the charge always splits evenly.",
          "Nowhere precise: only the straw is known, not where along it."],
         answer=0, why={1: "80 cm from A is 20 cm from B: then B, the closer end, would receive more of the charge.",
                        2: "It splits evenly only when the neutron hits the middle.",
                        3: "The share of the charge gives the position along the straw: the second coordinate."},
         hints=["Which end receives more charge: the one closer to the neutron, or the farther one?",
                "Position from A = (share at B) × length."],
         explanation="Share at B = 20 %, so the neutron hit 0.20 × 1 m = 20 cm from A, close to A: A, the closer end, "
                     "gets most of the charge.", title="Q1. Where along the straw?")
q.choice("Why does the rear bank have a beam stop in front of it?",
         ["The direct beam is far too intense for the detector and carries no information on the sample's structure.",
          "To stop the neutrons scattered at large angles, which would blur the small-angle signal on the rear bank.",
          "To measure the wavelength of the neutrons, from how many of them the beam stop absorbs.",
          "To protect the sample from the neutrons."],
         answer=0, why={1: "Those reach the front and middle banks; the beam stop only covers the beam axis.",
                        2: "The wavelength comes from the arrival time (module 5).",
                        3: "It is behind the sample, 5 or 10 m away."},
         explanation="Almost all neutrons go straight through the sample. Counted directly they would saturate the "
                     "straws around the axis; the monitor m3 measures them instead, for the transmission.",
         hints=["Where does the direct beam land?"], title="Q2. The beam stop")
""")
