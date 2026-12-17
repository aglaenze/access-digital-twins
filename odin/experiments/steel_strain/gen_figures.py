"""The figures of the steel strain experiment (twin/figures/):

    python odin/experiments/steel_strain/gen_figures.py

steel_turbines.png   Why the request matters (top of the page, her request of 2026-12-17: "more immersion"): the
                     turbines of the Fyr Energy Island, the stainless steel part that holds one, pulled by the wind,
                     with a strain gauge on its surface and the neutrons crossing it, and the lattice of its atoms
                     stretched by the load. A drawing, not to scale.
"""
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                          # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle, FancyBboxPatch  # noqa: E402

FIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "figures")
INK, SEA, SKY, SAND, STEEL, HOT, BEAM, GAUGE = ("#1B1F24", "#3F7FB0", "#EAF3FA", "#D9C9A3", "#A9B4BE", "#D1495B",
                                              "#E08A1E", "#2E8B57")


def _turbine(ax, x, y, h, ang):
    ax.add_patch(Polygon([(x - 0.06 * h, y), (x + 0.06 * h, y), (x + 0.025 * h, y + h), (x - 0.025 * h, y + h)],
                         fc="#F4F6F8", ec=INK, lw=0.8, zorder=3))
    ax.add_patch(Rectangle((x - 0.07 * h, y + h - 0.02 * h), 0.16 * h, 0.06 * h, fc="#F4F6F8", ec=INK, lw=0.8, zorder=4))
    hub = (x - 0.07 * h, y + h + 0.01 * h)
    for k in range(3):
        a = np.radians(ang + 120 * k)
        tip = (hub[0] + 0.55 * h * np.cos(a), hub[1] + 0.55 * h * np.sin(a))
        n = np.array([-np.sin(a), np.cos(a)]) * 0.05 * h
        ax.add_patch(Polygon([hub, (hub[0] + n[0] + 0.15 * h * np.cos(a), hub[1] + n[1] + 0.15 * h * np.sin(a)), tip],
                             fc="#F4F6F8", ec=INK, lw=1.0, zorder=5))
    ax.add_patch(Circle(hub, 0.025 * h, fc=INK, zorder=6))


def island(ax):
    ax.add_patch(Rectangle((0, 0), 10, 10, fc=SKY, zorder=0))
    xs = np.linspace(0, 10, 200)
    ax.fill_between(xs, 0, 2.6 + 0.08 * np.sin(6 * xs), color=SEA, zorder=1)
    ax.add_patch(Polygon([(3.2, 2.6), (3.6, 3.15), (6.6, 3.15), (7.0, 2.6)], fc=SAND, ec=INK, lw=0.8, zorder=2))
    ax.text(5.1, 2.85, "energy island", ha="center", va="center", fontsize=8.5, color=INK, zorder=3)
    for x, h, a in [(1.6, 3.0, 20), (3.0, 2.4, 75), (8.2, 3.0, 40), (9.3, 2.2, 100)]:
        _turbine(ax, x, 2.55, h, a)
    # the steel part at the foot of one turbine, ringed: it is drawn in the next panel
    ax.add_patch(Rectangle((8.03, 2.45), 0.34, 0.32, fc=STEEL, ec=INK, lw=0.8, zorder=4))
    ax.add_patch(Circle((8.2, 2.6), 0.5, fc="none", ec=HOT, lw=2, zorder=6))
    ax.annotate("", xy=(6.6, 8.3), xytext=(4.0, 8.3), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.8))
    ax.text(5.3, 8.7, "wind", ha="center", fontsize=10, color=INK)
    ax.set(xlim=(0, 10), ylim=(0, 10), aspect="equal"); ax.axis("off")
    ax.set_title("1. The turbines of the Fyr Energy Island", fontsize=11.5, fontweight="bold", color=INK)
    ax.text(5, -0.3, "each turbine stands on stainless steel parts\nthat carry tens of tonnes",
            ha="center", va="top", fontsize=9.5, color=INK)


def part(ax):
    # a steel plate with a bolt hole, pulled at both ends; the hot spot lies inside, beside the hole
    ax.add_patch(Polygon([(0.6, 3.4), (3.0, 3.4), (3.6, 4.0), (6.4, 4.0), (7.0, 3.4), (9.4, 3.4), (9.4, 6.6), (7.0, 6.6),
                          (6.4, 6.0), (3.6, 6.0), (3.0, 6.6), (0.6, 6.6)], fc=STEEL, ec=INK, lw=1.3, zorder=2))
    yy, xx = np.mgrid[4.0:6.0:60j, 3.6:6.4:80j]
    r = np.hypot(xx - 5.0, yy - 5.0)
    heat = np.exp(-((r - 0.55) / 0.25) ** 2) * (np.abs(np.cos(np.arctan2(yy - 5, xx - 5))) < 0.5)
    ax.imshow(np.ma.masked_less(heat, 0.08), extent=(3.6, 6.4, 4.0, 6.0), origin="lower", cmap="Reds", vmin=0, vmax=1.1,
              alpha=0.9, zorder=3)
    ax.add_patch(Circle((5.0, 5.0), 0.38, fc="white", ec=INK, lw=1.1, zorder=4))
    for x0, d in [(0.5, -1), (9.5, 1)]:
        ax.annotate("", xy=(x0 + d * 0.9, 5.0), xytext=(x0, 5.0), arrowprops=dict(arrowstyle="-|>", color=INK, lw=2.2))
    ax.text(-0.3, 5.45, "F", fontsize=12, fontweight="bold", color=INK, ha="center")
    ax.text(10.3, 5.45, "F", fontsize=12, fontweight="bold", color=INK, ha="center")
    # the strain gauge, glued on the surface, far from the hole
    ax.add_patch(Rectangle((1.4, 4.4), 1.1, 0.7, fc="#E8F5EC", ec=GAUGE, lw=1.2, zorder=4))
    zx = np.linspace(1.55, 2.35, 9)
    ax.plot(zx, 4.6 + 0.3 * (np.arange(9) % 2), color=GAUGE, lw=1.1, zorder=5)
    ax.text(1.95, 3.0, "strain gauge:\nonly the surface", ha="center", va="top", fontsize=9, color=GAUGE)
    # the neutrons, crossing the part through the hot spot
    # the beam comes through the thickness of the plate, toward you: a ring on the hot spot
    ax.add_patch(Circle((5.0, 5.68), 0.3, fc="none", ec=BEAM, lw=2.5, zorder=6))
    ax.plot(5.0, 5.68, "o", color=BEAM, ms=4, zorder=6)
    ax.annotate("neutrons cross its whole\nthickness here (toward you)", xy=(5.25, 5.9), xytext=(5.9, 7.2), fontsize=9,
                color=BEAM, ha="left", va="bottom", arrowprops=dict(arrowstyle="-", color=BEAM, lw=1))
    ax.text(4.3, 6.9, "pulled hardest:\nbeside the hole", ha="right", va="bottom", fontsize=9, color=HOT)
    ax.set(xlim=(-1.0, 11.0), ylim=(1.2, 9.4), aspect="equal"); ax.axis("off")
    ax.set_title("2. A steel part, pulled", fontsize=11.5, fontweight="bold", color=INK)


def lattice(ax):
    for x0, sx, lab in [(0.6, 1.0, "no load: spacing d₀"), (5.4, 1.25, "pulled: spacing d > d₀")]:
        for i in range(4):
            for j in range(4):
                ax.add_patch(Circle((x0 + i * sx, 3.2 + j * 1.0), 0.22, fc="#6E7B87", ec=INK, lw=0.6, zorder=3))
        ax.annotate("", xy=(x0 + sx, 2.55), xytext=(x0, 2.55), arrowprops=dict(arrowstyle="<->", color=INK, lw=1))
        ax.text(x0 + sx / 2, 2.1, "d₀" if sx == 1.0 else "d", ha="center", va="top", fontsize=10.5, color=INK)
        ax.text(x0 + 1.5 * sx, 7.4, lab, ha="center", fontsize=9.5, color=INK)
    for x0, d in [(5.0, -1), (9.6, 1)]:                       # the load pulls the right lattice apart
        ax.annotate("", xy=(x0 + d * 0.55, 4.7), xytext=(x0, 4.7), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6))
    ax.text(5, 0.9, "strain ε = (d − d₀) / d₀, read by the neutrons", ha="center", fontsize=10, color=INK)
    ax.set(xlim=(0, 10.4), ylim=(0.3, 8.6), aspect="equal"); ax.axis("off")
    ax.set_title("3. A ruler made of atoms", fontsize=11.5, fontweight="bold", color=INK)


def turbines():
    fig, axs = plt.subplots(1, 3, figsize=(14, 4.6), gridspec_kw=dict(width_ratios=[1, 1.05, 1]))
    island(axs[0]); part(axs[1]); lattice(axs[2])
    fig.text(0.5, 0.01, "A drawing, not to scale. Red: where the steel is pulled hardest. The atoms are a few "
             "ångströms apart; a load stretches their spacing by about a thousandth.", ha="center", fontsize=9,
             color="#566057")
    plt.tight_layout(rect=(0, 0.07, 1, 0.97))
    fig.savefig(os.path.join(FIG, "steel_turbines.png"), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    turbines()
    print("figures/steel_turbines.png")
