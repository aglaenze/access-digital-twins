"""The figures of "What is hidden inside a Martian meteorite?" (twin/figures/):

    python odin/experiments/meteorite_water/gen_figures.py

meteorite_question.png   The question of the Mars team (top of the page, her request of 2026-12-04): is the water spread
                         in the whole rock, or held in a few clasts? A drawing, not data: the clasts are placed at random.
"""
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                      # noqa: E402
from matplotlib.patches import Ellipse, Polygon     # noqa: E402

FIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "figures")
INK, ROCK, CLAST, WATER = "#1B1F24", "#9C8F80", "#C9BBA8", "#2E7BC4"


def _rock(ax, wet_matrix, wet_clasts, title, sub):
    rng = np.random.default_rng(3)                  # the same clasts in both drawings
    dots = np.random.default_rng(5)
    outline = np.array([(0.6, 0.2), (8.4, 0.3), (8.8, 4.6), (7.9, 5.8), (1.2, 5.7), (0.2, 3.1)])
    ax.add_patch(Polygon(outline, closed=True, fc=ROCK if not wet_matrix else "#8FA3B8", ec=INK, lw=1.5))
    if wet_matrix:                                   # water spread everywhere: fine dots in the matrix
        pts = dots.uniform((0.8, 0.5), (8.3, 5.4), (420, 2))
        ax.plot(pts[:, 0], pts[:, 1], ".", color=WATER, ms=2.2, alpha=0.8)
    k = 0
    for _ in range(60):
        x, y = rng.uniform(1.2, 7.8), rng.uniform(0.9, 5.0)
        a, b = rng.uniform(0.25, 0.75), rng.uniform(0.2, 0.5)
        wet = k in wet_clasts
        ax.add_patch(Ellipse((x, y), a, b, angle=rng.uniform(0, 180), fc=WATER if wet else CLAST, ec=INK, lw=0.6,
                             alpha=0.95))
        k += 1
    ax.set(xlim=(-0.2, 9.2), ylim=(-0.9, 6.9), aspect="equal")
    ax.axis("off")
    ax.text(4.5, 6.5, title, ha="center", va="center", fontsize=13, fontweight="bold", color=INK)
    ax.text(4.5, -0.45, sub, ha="center", va="center", fontsize=10.5, color=INK)


def question():
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.2))
    _rock(axs[0], True, (), "Water everywhere?", "water soaked the whole rock after it formed")
    _rock(axs[1], False, (3, 11, 12, 29), "Or water in a few clasts?",
          "some clasts brought their own water: a reservoir of their own")
    fig.text(0.5, 0.005, "A breccia: broken clasts (light) cemented in a fine matrix. Blue: water. A drawing, "
             "not to scale.", ha="center", fontsize=9, color="#566057")
    plt.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(FIG, "meteorite_question.png"), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    question()
    print("figures/meteorite_question.png")
