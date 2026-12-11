"""Module 1 of the introduction to LoKI: small angles, large objects; why the scattering curve of spheres has its
shape (her remark of 2026-12-03: "tu n'expliques pas pourquoi la figure du 1 à droite a cette forme")."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loki_intro_texts as texts  # noqa: E402


def make(P):
    P.md(r"""
## Small angles, large objects

Send a thin beam of neutrons through a liquid that holds nanoparticles. Most neutrons go straight on. A few are
deflected by a small angle, written $2\theta$, and land on the detector a little away from the beam axis. The key
fact, true for every wave: **the larger the object, the smaller the angle** by which it deflects. Objects of a few
nanometers deflect neutrons by a few degrees; objects of 100 nm by a few tenths of a degree only. Measuring *how many*
neutrons go to *which* angle therefore tells the size of the objects.
""")
    P.figure("sans_particles.png", "Left: nanoparticles in a liquid. Middle: they deflect a few neutrons by small "
             "angles. Right: the scattered intensity I(Q) of spheres of two sizes.")
    P.md(texts.SIZE_CURVE)
    P.code(r"""
q.choice("Two samples hold spheres of 3 nm and of 30 nm. Which one sends its neutrons closest to the beam axis?",
         ["The 30 nm spheres: larger objects deflect by smaller angles.",
          "The 3 nm spheres: smaller objects deflect less.",
          "Both the same: the angle depends only on the neutrons.",
          "Neither deflects neutrons: only crystals do."],
         answer=0, why={1: "The other way round: a small object deflects by a large angle.",
                        2: "The angle depends on the size of the object (and on the wavelength, module 2).",
                        3: "Any object that differs from its surroundings deflects waves; crystals give sharp peaks at "
                           "larger angles."},
         explanation="Size and angle go opposite ways. This is why an instrument for large objects (1 to 100 nm) must "
                     "measure very small angles, and is long.", hints=["Look at the right panel of the figure."],
         title="Q1. Which sample?")
q.choice("On the right of the figure, why is each curve **flat** at the smallest Q, before it falls?",
         ["There, the waves scattered by all the parts of a sphere are still in step: they add up fully, whatever Q.",
          "The detector is saturated at small angles, so it cannot count more neutrons there and the curve stops rising.",
          "No neutron is scattered at small angles: the flat part is only the background noise of the detector.",
          "The spheres are too small to be seen there."],
         answer=0, why={1: "The beam stop protects the detector from the direct beam; the flat part is real scattering.",
                        2: "It is the highest part of the curve: the most scattered neutrons per unit of angle.",
                        3: "At small Q the whole sphere scatters in step: it is where it scatters most."},
         hints=["What happens to the waves from the two sides of a sphere when Q is very small?"],
         explanation="When Q × R is much smaller than 1, the waves from the two sides of the sphere are still in step: "
                     "they add up fully. The curve starts to fall when Q × R approaches 1, which is why its bend tells "
                     "the size.", title="Q2. The flat start")
""")
