"""The figures of the magnetic field experiment (twin/figures/):

    python odin/experiments/magnet_field/gen_figures.py

magnet_request.png      Why the request matters: the two samples as the beam sees them (the coil's wire and the
                        fragment's rock, projected along the beam from the twin's own maps), the question of each client.
                        The field is not drawn: it is what the student finds.
magnet_polarimetry.png  The principle: polarizer, sample, analyzer, camera; the spin set, turned by the field inside the
                        sample, selected by the analyzer. A drawing, not to scale.
"""
import os
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                          # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", ".."), os.path.join(HERE, "..", "..")]
FIG = os.path.join(HERE, "..", "..", "..", "figures")
INK, BEAM, SPIN, FIELD, POL = "#1B1F24", "#E08A1E", "#D1495B", "#3F7FB0", "#2E8B57"


def request():
    import odin_polarized as pol
    fig, ax = plt.subplots(1, 2, figsize=(11.0, 4.6))
    B, wire, vox = pol.solenoid_field()
    n = wire.shape[0]
    ext = n * vox * 1e3 / 2
    ax[0].imshow(wire.sum(axis=2).T, origin="lower", extent=(-ext, ext, -ext, ext), cmap="Greys", vmin=0,
                 vmax=wire.sum(axis=2).max() * 1.3)
    ax[0].set(xlabel="x, across the beam (mm)", ylabel="y, vertical (mm)",
              title="The workshop's coil: 13.5 windings, 0.6 A\n(its aluminum wire, as the beam sees it)")
    ax[0].text(0, 0, "B = ?", ha="center", va="center", fontsize=20, color=FIELD, fontweight="bold")
    _, mu, v2 = pol.nwa7034_field()
    m = mu.sum(axis=2).T
    e2 = mu.shape[0] * v2 * 1e3 / 2
    from scipy.ndimage import gaussian_filter
    m = gaussian_filter(m, 0.8)
    ax[1].imshow(np.where(m > 0.3 * m.max(), m, np.nan), origin="lower", extent=(-e2, e2, -e2, e2), cmap="copper_r")
    ax[1].set(xlabel="x, across the beam (mm)", ylabel="y, vertical (mm)",
              title="The Mars team's fragment of NWA 7034\n(2 mm of rock, as the beam sees it)")
    ax[1].text(0, 0, "B = ?\nwhere?", ha="center", va="center", fontsize=17, color=FIELD, fontweight="bold")
    for a in ax:
        a.set_xlim(-7.05, 7.05)
        a.set_ylim(-7.05, 7.05)
        a.set_aspect("equal")
    fig.suptitle("Two requests, one question: the magnetic field inside, where no probe can go", fontsize=13)
    plt.tight_layout()
    fig.savefig(os.path.join(FIG, "magnet_request.png"), dpi=130)
    plt.close(fig)


def _spin(ax, x, y, a, col=SPIN, L=0.45):
    ax.add_patch(FancyArrowPatch((x, y), (x - L * np.sin(a), y + L * np.cos(a)), arrowstyle="-|>", mutation_scale=14,
                                 color=col, lw=2.2, zorder=6))


def polarimetry():
    fig, ax = plt.subplots(figsize=(11.5, 3.6))
    ax.plot([0.2, 10.6], [0, 0], color=BEAM, lw=3, zorder=1)
    ax.annotate("", xy=(10.9, 0), xytext=(10.5, 0), arrowprops=dict(arrowstyle="-|>", color=BEAM, lw=3))
    ax.text(0.2, 0.25, "neutrons\n(spins every way)", fontsize=10, va="bottom")
    for x, a in ((0.6, 0.4), (1.0, 2.2), (1.4, 4.0)):
        _spin(ax, x, -0.7, a, "#888", 0.35)
    boxes = [(2.4, "polarizer\nsets the spin\nalong +i or −i", POL), (8.0, "analyzer\npasses the spin\nalong j", POL)]
    for x, t, c in boxes:
        ax.add_patch(FancyBboxPatch((x - 0.55, -0.75), 1.1, 1.5, boxstyle="round,pad=0.05", fc=c, alpha=0.18, ec=c, lw=1.5))
        ax.text(x, -1.05, t, ha="center", va="top", fontsize=10)
    ax.add_patch(Rectangle((4.0, -0.9), 2.6, 1.8, fc=FIELD, alpha=0.12, ec=FIELD, lw=1.5))
    for xx in np.arange(4.2, 6.5, 0.45):
        for yy in (-0.6, 0.6):
            ax.plot(xx, yy, marker="x", color=FIELD, ms=6, mew=1.4)
    ax.text(5.3, -1.05, "the sample: a field B inside\n(×: into the page) turns the spin\nby φ = c λ ∫B dl",
            ha="center", va="top", fontsize=10)
    for x, a in ((3.4, 0.0), (4.3, 0.25), (4.9, 0.6), (5.5, 0.95), (6.1, 1.3), (7.0, 1.3)):
        _spin(ax, x, 0, a)
    ax.add_patch(Rectangle((9.4, -0.9), 0.5, 1.8, fc="#555", alpha=0.8))
    ax.text(9.65, -1.05, "Timepix3 camera\ncounts N, and times\neach neutron: λ", ha="center", va="top", fontsize=10)
    ax.text(5.3, 1.25, "the spin turns more for slower neutrons (longer λ) and for a stronger field", ha="center",
            fontsize=10.5, color=SPIN)
    ax.set(xlim=(0, 11), ylim=(-2.3, 1.6))
    ax.axis("off")
    plt.tight_layout()
    fig.savefig(os.path.join(FIG, "magnet_polarimetry.png"), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    request()
    polarimetry()
