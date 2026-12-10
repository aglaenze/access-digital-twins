"""The figures of "What is hidden inside a Martian meteorite?" (twin/figures/):

    python odin/experiments/meteorite_water/gen_figures.py

meteorite_question.png   The question of the Mars team (top of the page, her request of 2026-12-04): is the water spread
                         in the whole rock, or held in a few clasts? A drawing, not data: the clasts are placed at random.
meteorite_sinogram.png   How a sinogram is made (module 3, her request of 2026-12-10): one slice seen from above at 0°,
                         45° and 90°, the shadow of a grain on the camera at x' = x cos θ + z sin θ, and the profiles
                         stacked, one line per angle: the grain draws a sine curve. Computed (projections of a drawn
                         slice), not data.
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


GX, GZ, GR = 1.5, 0.5, 0.25            # the grain in the slice (mm), and its radius
HW, HD = 3.0, 1.0                      # half width and half depth of the slice (mm)


def _mu(x, z):
    """The attenuation of the drawn slice: the rock, and a grain darker than it."""
    return (0.6 * ((np.abs(x) < HW) & (np.abs(z) < HD)) + 2.5 * ((x - GX) ** 2 + (z - GZ) ** 2 < GR ** 2))


def _profile(th, xp):
    zp = np.linspace(-4, 4, 801)
    X = xp[:, None] * np.cos(th) - zp[None, :] * np.sin(th)
    Z = xp[:, None] * np.sin(th) + zp[None, :] * np.cos(th)
    return np.exp(-_mu(X, Z).sum(axis=1) * (zp[1] - zp[0]) / 10)


def sinogram():
    from matplotlib.patches import FancyArrowPatch, Circle
    xp = np.linspace(-4, 4, 321)
    angles = (0, 45, 90)
    P_MAX = max(float((-np.log(_profile(np.radians(a), xp))).max()) for a in range(0, 181, 5))
    fig = plt.figure(figsize=(13.5, 5.0))
    gs = fig.add_gridspec(1, 4, width_ratios=(1, 1, 1, 1.35), wspace=0.28)
    for k, a in enumerate(angles):
        ax = fig.add_subplot(gs[k])
        th = np.radians(a)
        # the slice turned by θ (seen from above): its corners, and the grain
        c, s_ = np.cos(th), np.sin(th)
        rot = lambda x, z: (x * c + z * s_, -x * s_ + z * c)
        corners = [rot(x, z) for x, z in ((-HW, -HD), (HW, -HD), (HW, HD), (-HW, HD))]
        ax.add_patch(Polygon(corners, closed=True, fc=ROCK, ec=INK, lw=1))
        gx, gz = rot(GX, GZ)
        ax.add_patch(Circle((gx, gz), GR, fc="#3B2A1E", ec="none"))
        # the beam, from below, and the camera at the top
        for x0 in np.linspace(-3.6, 3.6, 7):
            ax.add_patch(FancyArrowPatch((x0, -4.6), (x0, -3.4), arrowstyle="-|>", mutation_scale=9, color="#E0A020"))
        ax.plot([-4, 4], [4.0, 4.0], color="#2FB862", lw=4)
        ax.plot([gx, gx], [gz, 3.9], color="#3B2A1E", ls=":", lw=1.2)
        P = -np.log(_profile(th, xp))                  # what the rock stops along each line: −ln T
        ax.plot(xp, 4.25 + 2.4 * P / P_MAX, color=INK, lw=1.3)
        ax.text(-4.2, 6.9, "−ln T", fontsize=9, color=INK)
        ax.annotate(f"x′ = {gx:.2f} mm", (gx, 4.25 + 2.4 * P[np.argmin(abs(xp - gx))] / P_MAX), (gx + 1.2, 7.6),
                    ha="center", fontsize=9.5,
                    arrowprops=dict(arrowstyle="->", color="#3B2A1E"))
        ax.text(0, -5.3, "neutrons", ha="center", fontsize=9, color="#B07A10")
        ax.text(4.0, 3.55, "camera", ha="right", fontsize=9, color="#1E8A48")
        ax.set(xlim=(-4.3, 4.3), ylim=(-5.7, 8.2), aspect="equal", title=f"({'abc'[k]}) the rock turned by θ = {a}°")
        ax.set_xticks([-3, 0, 3]); ax.set_yticks([]); ax.set_xlabel("x′ on the camera (mm)")
        for sp in ("left", "right", "top"):
            ax.spines[sp].set_visible(False)
    ax = fig.add_subplot(gs[3])
    th_all = np.radians(np.arange(0, 180.5, 1.0))
    S = -np.log(np.array([_profile(t, xp) for t in th_all]))
    ax.imshow(S, origin="lower", extent=(xp[0], xp[-1], 0, 180), aspect="auto", cmap="gray", vmin=0, vmax=P_MAX)
    ax.plot(GX * np.cos(th_all) + GZ * np.sin(th_all), np.degrees(th_all), color="tab:orange", ls="--", lw=1.4,
            label="the grain: x′ = x cos θ + z sin θ")
    for a in angles:
        ax.axhline(a, color="#2E7BC4", lw=1.2)
        ax.text(-3.9, a + 3, f"θ = {a}°: profile ({'abc'[angles.index(a)]})", fontsize=8.5, color="#7FB8F0")
    ax.set(xlabel="x′ on the camera (mm)", ylabel="angle θ (°)", title="(d) the sinogram: one line per angle")
    ax.legend(loc="upper right", fontsize=8.5, framealpha=0.9)
    fig.text(0.5, 0.01, f"One slice of the rock seen from above (a drawing, not to scale): the grain sits at x = {GX} mm, "
             f"z = {GZ} mm.\n"
             "Each angle gives one row of the camera (−ln T: high where the neutrons are stopped); stacked, they make the sinogram.",
             ha="center", fontsize=9.5, color="#566057")
    fig.subplots_adjust(left=0.03, right=0.98, top=0.92, bottom=0.17)
    fig.savefig(os.path.join(FIG, "meteorite_sinogram.png"), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    question()
    sinogram()
    print("figures/meteorite_question.png, figures/meteorite_sinogram.png")
