"""The figures of the battery experiment (twin/figures/):

    python odin/experiments/battery_operando/gen_figures.py

battery_cell.png   Why the request matters (top of the page): (a) thin and thick electrodes in the same box: more
                   graphite, fewer collectors and separators; (b) Fyr's half-cell seen edge-on, the neutrons crossing its
                   disks to the camera; (c) lithium sliding in between the carbon layers of graphite (LiC6). Drawings,
                   (b) with the true thicknesses of the layers (odin/samples/gen_battery.py).
"""
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                          # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle       # noqa: E402

FIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "figures")
INK, CU, GR, SEP, LI, STEEL, AL, BEAM, POS = ("#1B1F24", "#C77B4A", "#3A3F45", "#E8E2C8", "#9FC5E8", "#A9B4BE", "#D5DADF",
                                              "#E08A1E", "#7FA35B")


def stack(ax, x0, w, layers, title):
    y = 0
    for name, h, col in layers:
        ax.add_patch(Rectangle((x0, y), w, h, fc=col, ec=INK, lw=0.5))
        y += h
    ax.text(x0 + w / 2, y + 0.25, title, ha="center", va="bottom", fontsize=10.5, color=INK)
    return y


def main():
    fig, axs = plt.subplots(1, 3, figsize=(14.5, 4.6), gridspec_kw=dict(width_ratios=[1.0, 1.35, 1.0]))
    # (a) thin and thick electrodes in the same height
    ax = axs[0]
    thin = []
    for _ in range(4):
        thin += [("collector", 0.15, CU), ("graphite", 0.45, GR), ("separator", 0.2, SEP), ("positive", 0.45, POS),
                 ("collector", 0.15, STEEL)]
    thick = []
    for _ in range(2):
        thick += [("collector", 0.15, CU), ("graphite", 1.15, GR), ("separator", 0.2, SEP), ("positive", 1.15, POS),
                  ("collector", 0.15, STEEL)]
    stack(ax, 0.3, 1.4, thin, "thin electrodes")
    stack(ax, 2.4, 1.4, thick, "thick electrodes")
    for c, lab, yy in ((GR, "graphite (negative)", -0.75), (POS, "positive electrode", -1.15), (SEP, "separator", -1.55),
                       (CU, "current collectors", -1.95)):
        ax.add_patch(Rectangle((0.3, yy), 0.3, 0.25, fc=c, ec=INK, lw=0.5))
        ax.text(0.7, yy + 0.12, lab, va="center", fontsize=9)
    ax.text(2.0, -2.9, "same box: the thick stack holds more graphite\nand fewer layers that store nothing",
            ha="center", fontsize=9.5, color=INK)
    ax.set(xlim=(0, 4.1), ylim=(-3.3, 6.6))
    ax.axis("off")
    ax.set_title("(a) Why thicker electrodes", fontsize=12, loc="left", pad=4)
    # (b) the half-cell edge-on, true thicknesses (mm), the beam crossing the disks
    ax = axs[1]
    layers = [("steel collector", 1.0, STEEL), ("lithium metal", 0.75, LI), ("separator", 0.26, SEP),
              ("graphite electrode, 0.40 mm", 0.40, GR), ("steel collector", 1.0, STEEL)]
    y = -2.01
    for name, h, col in layers:
        ax.add_patch(Rectangle((-8, y), 16, h, fc=col, ec=INK, lw=0.6))
        dy = {"separator": -0.12, "graphite electrode, 0.40 mm": 0.12}.get(name, 0)
        ax.text(8.6, y + h / 2 + dy, name, va="center", fontsize=9)
        y += h
    ax.add_patch(Rectangle((-11, -3.0), 22, 6.4, fc="none", ec="#7D8790", lw=2.2))
    ax.text(-10.6, 3.0, "aluminum casing, PTFE lining", fontsize=8.5, color="#5F6B75")
    for yy in np.linspace(-1.6, 1.0, 6):
        ax.add_patch(FancyArrowPatch((-19, yy), (-11.5, yy), arrowstyle="-|>", mutation_scale=10, color=BEAM, lw=1.4))
    ax.text(-19, 1.6, "neutrons", color=BEAM, fontsize=10, fontweight="bold")
    ax.annotate("", xy=(-8, -3.5), xytext=(8, -3.5), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.8))
    ax.text(0, -4.1, "16 mm crossed: the disks along a diameter", ha="center", fontsize=9)
    ax.annotate("y = 0: separator | graphite", xy=(-8, 0.0), xytext=(-18.5, -2.6), fontsize=8.5, arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.set(xlim=(-20, 27), ylim=(-5, 4.2))
    ax.set_xlabel("along the beam (mm)")
    ax.set_ylabel("y, up the cell (mm)")
    ax.set_title("(b) Fyr's half-cell, seen edge-on by ODIN", fontsize=12, loc="left")
    # (c) intercalation: Li between the carbon layers
    ax = axs[2]
    for k in range(5):
        yy = k * 1.0
        xs = np.linspace(0, 6, 13)
        ax.plot(xs, yy + 0.08 * np.sin(xs * 3), color=GR, lw=2.2)
        for x in xs[::2]:
            ax.add_patch(Circle((x, yy), 0.09, fc=GR, ec=GR))
    rng = np.random.default_rng(3)
    for k in range(4):
        n = 5 - k
        for x in np.sort(rng.uniform(0.3, 2.2 + 0.4 * n, n)):
            ax.add_patch(Circle((x, k + 0.5), 0.17, fc=LI, ec="#3E7CB1", lw=1))
    ax.add_patch(FancyArrowPatch((-1.4, 2.0), (-0.1, 2.0), arrowstyle="-|>", mutation_scale=14, color="#3E7CB1", lw=2))
    ax.text(-1.5, 2.35, "Li⁺ from the\nseparator", fontsize=9, color="#3E7CB1")
    ax.text(3.0, -0.75, "carbon layers of graphite; lithium slides in between,\nup to one Li for six C: LiC₆",
            ha="center", fontsize=9)
    ax.set(xlim=(-1.8, 6.4), ylim=(-1.3, 4.6), aspect="equal")
    ax.axis("off")
    ax.set_title("(c) Lithium entering graphite", fontsize=12, loc="left")
    fig.tight_layout()
    out = os.path.join(FIG, "battery_cell.png")
    fig.savefig(out, dpi=150)
    print("written", os.path.abspath(out))


if __name__ == "__main__":
    main()
