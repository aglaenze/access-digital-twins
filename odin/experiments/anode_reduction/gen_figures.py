"""The figures of the anode experiment (twin/figures/):

    python odin/experiments/anode_reduction/gen_figures.py

anode_stack.png   Why the request matters: a stack of solid-oxide cells clamped by its load, one cell with its anode
                  support, NiO turned into Ni by hydrogen, and the bars of the experiment in their holder, crossed by the
                  neutrons. A drawing, not to scale.
anode_edges.png   The four Bragg edges of the support, as sintered (r = 0) and fully reduced (r = 1), from NCrystal
                  (calib.json, gen_calib.py).
"""
import json
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                          # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle, Polygon  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "..", "..", "figures")
INK, NIO, NI, YSZ, H2, BEAM, HOT = "#1B1F24", "#5B8C5A", "#9AA4AE", "#E9E4D4", "#3F7FB0", "#E08A1E", "#D1495B"


def arrow(ax, a, b, col=INK, lw=2.0, ms=16):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=ms, color=col, lw=lw, zorder=6))


def stack():
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.9), gridspec_kw=dict(width_ratios=[1, 1.15, 1.35]))
    # ------------------------------------------------------------------ a. the stack, clamped
    ax = axs[0]
    for k in range(7):
        y = 1 + 0.9 * k
        ax.add_patch(Rectangle((1, y), 6, 0.55, fc="#C9D3DC", ec=INK, lw=0.8))           # interconnect
        ax.add_patch(Rectangle((1.3, y + 0.55), 5.4, 0.12, fc=NIO, ec="none"))            # anode support
        ax.add_patch(Rectangle((1.3, y + 0.67), 5.4, 0.06, fc="#F2EAD3", ec="none"))       # electrolyte
        ax.add_patch(Rectangle((1.3, y + 0.73), 5.4, 0.08, fc="#8E6C8A", ec="none"))       # cathode
    ax.add_patch(Rectangle((0.6, 7.4), 6.8, 0.5, fc="#6C7A86", ec=INK))
    ax.add_patch(Rectangle((0.6, 0.4), 6.8, 0.5, fc="#6C7A86", ec=INK))
    for x in (2, 6):
        arrow(ax, (x, 9.4), (x, 8.0), HOT, 3)
    ax.text(4, 9.6, "the clamping load", ha="center", color=HOT, fontsize=11)
    arrow(ax, (8.6, 2.2), (7.1, 2.2), H2, 2.5)
    ax.text(8.0, 2.55, "H₂", color=H2, fontsize=13, ha="center")
    ax.text(4, -0.4, "a · a stack of solid-oxide cells, at 700 to 800 °C", ha="center", fontsize=11)
    ax.set(xlim=(0, 9.5), ylim=(-0.8, 10.2), aspect="equal")
    ax.axis("off")
    # ------------------------------------------------------------------ b. the reduction, grain by grain
    ax = axs[1]
    rng = np.random.default_rng(3)
    ax.add_patch(Rectangle((0, 0), 10, 6, fc="#F7F5EE", ec=INK, lw=1))
    for _ in range(140):
        x, y = rng.uniform(0.3, 9.7), rng.uniform(0.3, 5.7)
        kind = rng.random()
        if kind < 0.45:
            ax.add_patch(Circle((x, y), 0.28, fc=YSZ, ec="#A39C86", lw=0.6))
        else:
            reduced = x < 4.0 + 1.2 * np.sin(y)
            ax.add_patch(Circle((x, y), 0.3 if not reduced else 0.24, fc=NI if reduced else NIO, ec=INK, lw=0.5))
    for y in (1.2, 3.0, 4.8):
        arrow(ax, (-1.4, y), (0.2, y), H2, 2)
    ax.text(-1.6, 5.7, "H₂ in", color=H2, fontsize=11)
    arrow(ax, (10.0, 0.8), (11.3, 0.2), "#4FA3E0", 1.6, 12)
    ax.text(10.4, -0.4, "H₂O out", color="#4FA3E0", fontsize=11)
    for col, t, yy in ((NIO, "NiO: oxide, as made", 7.4), (NI, "Ni: metal, after reduction", 6.85), (YSZ, "zirconia (YSZ): unchanged", 6.3)):
        ax.add_patch(Circle((0.5, yy), 0.22, fc=col, ec=INK, lw=0.5))
        ax.text(0.9, yy - 0.12, t, fontsize=10.5)
    ax.text(5, 8.3, "NiO + H₂ → Ni + H₂O", fontsize=13, fontweight="bold", ha="center")
    ax.text(5, -1.1, "b · inside an anode support: the front of the reduction", ha="center", fontsize=11)
    ax.set(xlim=(-2, 12), ylim=(-1.5, 9.0), aspect="equal")
    ax.axis("off")
    # ------------------------------------------------------------------ c. the bars of the experiment, on ODIN
    ax = axs[2]
    ax.add_patch(Rectangle((1.0, 3.2), 6, 1.8, fc=NIO, ec=INK))
    ax.add_patch(Rectangle((1.0, 0.8), 6, 1.8, fc=NIO, ec=INK))
    ax.add_patch(Rectangle((0.4, 3.0), 1.0, 2.2, fc="#6C7A86", ec=INK))
    ax.text(0.9, 5.5, "clamp", ha="center", fontsize=10)
    ax.add_patch(Rectangle((4.85, 5.0), 0.3, 1.2, fc="#D8D2C2", ec=INK))
    arrow(ax, (5.0, 7.1), (5.0, 6.25), HOT, 2.5)
    ax.text(5.25, 6.8, "load", color=HOT, fontsize=10.5)
    ax.text(4.0, 4.0, "loaded bar", ha="center", color="white", fontsize=10.5)
    ax.text(4.0, 1.6, "reference bar", ha="center", color="white", fontsize=10.5)
    ax.text(4.0, 0.25, "20 × 6 × 0.9 mm³ each, reduced together", ha="center", fontsize=10)
    # the neutrons, coming toward the reader (the beam crosses the 0.9 mm): a side view on the right
    ax.add_patch(Rectangle((9.6, 0.8), 0.35, 4.2, fc=NIO, ec=INK))
    ax.add_patch(Rectangle((12.2, 0.4), 0.4, 5.0, fc="#2E3A46", ec=INK))
    for y in np.linspace(1.2, 4.6, 6):
        arrow(ax, (8.0, y), (9.55, y), BEAM, 1.6, 10)
        arrow(ax, (10.0, y), (12.15, y), BEAM, 1.2, 10)
    ax.text(8.2, 5.4, "neutrons", color=BEAM, fontsize=10.5)
    ax.text(12.4, 5.7, "camera", ha="center", fontsize=10)
    ax.text(9.8, 0.3, "0.9 mm", ha="center", fontsize=9.5)
    ax.text(6.8, -0.9, "c · the bars of Makowska et al. in their holder, and seen from the side", ha="center", fontsize=11)
    ax.set(xlim=(0, 13.4), ylim=(-1.3, 7.6), aspect="equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "anode_stack.png"), dpi=130)
    plt.close(fig)


def edges():
    th = json.load(open(os.path.join(HERE, "calib.json"), encoding="utf-8"))["theory"]
    lam, s0, s1 = (np.asarray(th[k]) for k in ("lam", "s0", "s1"))
    fig, ax = plt.subplots(figsize=(10, 3.9))
    ax.plot(lam, s0, color=NIO, lw=2, label="as sintered: all NiO (r = 0)")
    ax.plot(lam, s1, color="#59636D", lw=2, label="fully reduced: all Ni (r = 1)")
    for k, l, c in (("NiO(220)", 2 * 4.177 / np.sqrt(8), NIO), ("Ni(200)", 3.524, "#59636D"),
                    ("Ni(111)", 2 * 3.524 / np.sqrt(3), "#59636D"), ("NiO(200)", 4.177, NIO)):
        ax.axvline(l, color=c, ls=":", lw=1.2)
        ax.text(l + (-0.015 if k == "Ni(111)" else 0.015), 1.0, k, rotation=90, va="top",
                ha="right" if k == "Ni(111)" else "left", color=c, fontsize=10)
    ax.set(xlabel="wavelength λ (Å)", ylabel="attenuation Σ (cm⁻¹)", xlim=(2.7, 4.5), ylim=(0.4, 1.02),
           title="The Bragg edges of an anode support (NCrystal): each crystal its own edges")
    ax.legend(loc="lower left", fontsize=10)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "anode_edges.png"), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    stack()
    edges()
