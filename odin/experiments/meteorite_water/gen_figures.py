"""The figures of "What is hidden inside a Martian meteorite?" (twin/figures/):

    python odin/experiments/meteorite_water/gen_figures.py

meteorite_question.png   The question of the Mars team (top of the page, her request of 2026-12-04): is the water spread
                         in the whole rock, or held in a few clasts? A drawing, not data: the clasts are placed at random.
meteorite_backproj.png   Back-projection (module 3 part 3, her remark of 2026-12-10: "Smear the shadows back" was not
                         understood): the shadow of the drawn slice at 1, 2, 3 and 30 angles, each sent back across the
                         slice along the beam and added: the bands cross at the grain.
meteorite_magnification.png  X-ray micro-CT magnifies, ODIN does not (module 4, X2): the geometry, not to scale.
meteorite_colors.png     The color test (module 4): Σ(λ) of an H-rich grain and of a dry grain of salt (NCrystal),
                         and the shape of their contrast against the matrix: hydrogen bends, salt rises in a straight line.
meteorite_sinogram.png   How a sinogram is made (module 3, her request of 2026-12-10): one slice seen from above at 0°,
                         45° and 90°, the shadow of a grain on the camera at x' = x cos θ + z sin θ, and the profiles
                         stacked, one line per angle: the grain draws a sine curve. Computed (projections of a drawn
                         slice), not data.
meteorite_selector.png   A velocity selector (module 4, part 3, the bubble on "velocity selector", her request of
                         2026-12-14): the drum unrolled, seen from the turning blades (only one speed runs along the
                         channels), and the cold spectrum of ICON (Giller et al. 2008, as kit.icon_spectrum) with the band a
                         selector of Δλ/λ = 15 % passes at 4 Å: about 5 % of the neutrons.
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


def backproj():
    from matplotlib.patches import Rectangle, Circle, FancyArrowPatch
    n = 241
    g = np.linspace(-4, 4, n)
    X, Z = np.meshgrid(g, g)                       # rows: z, columns: x
    xp = np.linspace(-5.5, 5.5, 441)
    sets = [(0,), (0, 60), (0, 60, 120)]      # (not all 30: what their sum looks like is Q3 of the page)
    titles = ["(a) one shadow, θ = 0°", "(b) + the shadow at 60°", "(c) + the shadow at 120°"]
    notes = ["the bump of the grain becomes a band\nalong the beam: the grain is\nsomewhere on it",
             "two bands cross:\nthe grain is where they meet",
             "three bands, one crossing point:\nthe grain"]
    fig, axs = plt.subplots(1, 3, figsize=(11.5, 5.3))
    for ax, angs, tt, nt in zip(axs, sets, titles, notes):
        B = np.zeros_like(X)
        for a in angs:
            th = np.radians(a)
            P = -np.log(_profile(th, xp))
            B += np.interp(X * np.cos(th) + Z * np.sin(th), xp, P)
        ax.imshow(B, origin="lower", extent=(-4, 4, -4, 4), cmap="magma")
        ax.add_patch(Rectangle((-HW, -HD), 2 * HW, 2 * HD, fill=False, ec="white", lw=0.8, ls="--"))
        ax.add_patch(Circle((GX, GZ), 0.45, fill=False, ec="#4FD1C5", lw=1.4))
        if len(angs) <= 3:                          # the direction of the beam of the last shadow
            th = np.radians(angs[-1])
            d = np.array([-np.sin(th), np.cos(th)])
            c0 = np.array([-2.6, -2.7])               # the arrow of the beam, always in the same corner
            ax.add_patch(FancyArrowPatch(tuple(c0 - 0.7 * d), tuple(c0 + 0.7 * d), arrowstyle="-|>",
                                         mutation_scale=13, color="#F2C230", lw=2))
            ax.text(-3.8, -3.75, "beam", color="#F2C230", fontsize=9.5, fontweight="bold")
        ax.set(title=tt, xlabel="x (mm)", xticks=[-4, -2, 0, 2, 4], yticks=[-4, -2, 0, 2, 4])
        ax.text(0, -6.0, nt, ha="center", va="top", fontsize=9.5, color=INK, transform=ax.transData, clip_on=False)
    axs[0].set_ylabel("depth z (mm)")
    fig.text(0.5, 0.01, "The same drawn slice as the sinogram above (a drawing, not data): the dashed outline is the piece, the "
             "cyan circle the grain.\n"
             "Each shadow is sent back across the slice along the path of the neutrons, and "
             "the shadows are added.", ha="center", fontsize=9.5, color="#566057")
    fig.subplots_adjust(left=0.06, right=0.99, top=0.93, bottom=0.30, wspace=0.25)
    fig.savefig(os.path.join(FIG, "meteorite_backproj.png"), dpi=130)
    plt.close(fig)


def _filtered(P, dx, kind):
    """A shadow through the filter of the reconstruction: none, ramp |k|, or ramp × Hamming window."""
    if kind == "none":
        return P
    k = np.fft.fftfreq(P.size, dx)
    H = np.abs(k)
    if kind == "window":
        H = H * (0.54 + 0.46 * np.cos(np.pi * k / np.abs(k).max()))
    return np.real(np.fft.ifft(np.fft.fft(P) * H))


def filters():
    """One shadow before and after the ramp filter (not the slices: what the filters do to the slice is Q4 of the
    page)."""
    xp = np.linspace(-5.5, 5.5, 441)
    dx = xp[1] - xp[0]
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    P0 = -np.log(_profile(0.0, xp))
    F0 = _filtered(P0, dx, "ramp")
    ax.plot(xp, P0 / P0.max(), color=INK, lw=1.4, label="the shadow at 0° (−ln T)")
    ax.plot(xp, F0 / F0.max(), color="#C2410C", lw=1.2, label="the same shadow, through the ramp filter")
    ax.axhline(0, color="#999", lw=0.8)
    ax.annotate("negative dips beside" + chr(10) + "each edge and the grain", (GX - 0.25, -0.55), (-2.5, -0.75),
                fontsize=9.5, color="#C2410C", arrowprops=dict(arrowstyle="->", color="#C2410C"))
    ax.set(xlim=(-4.5, 4.5), ylim=(-1.0, 1.55), xlabel="x′ on the camera (mm)", yticks=[0],
           title="What the ramp filter does to one shadow")
    ax.legend(loc="upper left", fontsize=9, frameon=False)
    fig.text(0.5, 0.01, "The drawn slice of the sinogram above (a drawing, not data), at 0°, without noise.",
             ha="center", fontsize=9, color="#566057")
    fig.subplots_adjust(left=0.06, right=0.98, top=0.92, bottom=0.18)
    fig.savefig(os.path.join(FIG, "meteorite_filters.png"), dpi=130)
    plt.close(fig)


def colors():
    """The color test explained (module 4, her requests of 2026-12-11): Σ(λ) of an H-rich grain and of a dry grain of
    salt (halite, the suspect that absorbs), with NCrystal, split into total and absorption; then what the test
    compares: their contrast against the matrix, Σ − Σ(matrix), scaled to the same value at 7 Å (the thickness is
    unknown): hydrogen bends, salt rises in a straight line."""
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    import NCrystal as NC
    import sample_library as sl
    mats = sl.material_cfgs(sl.load("odin")["meteorite_nwa7034"])
    lam = np.linspace(1.0, 8.0, 141)

    def parts(cfg):
        m = NC.load(cfg)
        n = m.info.getNumberDensity()
        return (np.array([m.scatter.xsect(wl=float(L)) * n for L in lam]),
                np.array([m.absorption.xsect(wl=float(L)) * n for L in lam]))

    sm, am = parts(mats["matrix"])
    sh, ah = parts(mats["H-rich region 1"])
    ss, as_ = parts("NaCl_sg225_SodiumChloride.ncmat")
    H_, SA, MX = "#C2410C", "#3A3A3A", "#9C8F80"
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.3))
    for s_, a_, col, lab in ((sh, ah, H_, "grain with hydrogen"), (ss, as_, SA, "grain of salt (dry)")):
        a.plot(lam, a_ + s_, color=col, lw=2.4, label=lab + ": total")
        a.plot(lam, a_, color=col, lw=1.6, ls=":", label=lab + ": absorption only")
    a.plot(lam, sm + am, color=MX, lw=1.6, ls="--", label="matrix: total")
    a.text(5.6, 4.3, "scattering by hydrogen\n(the gap), large from 1 Å on", fontsize=9.5, color=H_, ha="center")
    a.text(6.6, 1.55, "absorption by chlorine,\nin a straight line", fontsize=9.5, color=SA, ha="center")
    a.set(xlabel="wavelength λ (Å)", ylabel="Σ (cm⁻¹)", xlim=(1, 8), ylim=(0, 5.0))
    a.set_title("(a) How strongly each stops the neutrons", fontsize=11.5, fontweight="bold", color=INK)
    a.legend(frameon=False, fontsize=8.5, loc="upper left")
    k7 = int(np.argmin(abs(lam - 7.0)))
    dh, ds = (sh + ah) - (sm + am), (ss + as_) - (sm + am)
    b.plot(lam, dh / dh[k7], color=H_, lw=2.4, label="grain with hydrogen")
    b.plot(lam, ds / ds[k7], color=SA, lw=2.4, label="grain of salt")
    b.plot([7], [1], "o", color="#F2C230", ms=8, zorder=5)
    b.annotate("both scaled to 1 here", (7, 1), (5.0, 1.12), fontsize=9.5, color="#8A6D00",
               arrowprops=dict(arrowstyle="->", color="#8A6D00"))
    k15 = int(np.argmin(abs(lam - 1.5)))
    for d, col, x_, dy in ((dh, H_, 1.05, 0.2), (ds, SA, 1.6, -0.09)):
        b.text(x_, d[k15] / d[k7] + dy, f"{100 * d[k15] / d[k7]:.0f} % at 1.5 Å", color=col, fontsize=10)
    b.text(5.6, 0.62, "steps: the Bragg edges\nof the salt crystal", fontsize=9, color=SA, ha="center")
    b.set(xlabel="wavelength λ (Å)", ylabel="contrast against the matrix, scaled", xlim=(1, 8), ylim=(0, 1.25))
    b.set_title("(b) What the color test compares: the shape", fontsize=11.5, fontweight="bold", color=INK)
    b.legend(frameon=False, fontsize=9, loc="lower right")
    for ax in (a, b):
        ax.grid(alpha=0.3)
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "meteorite_colors.png"), dpi=130)
    plt.close(fig)
    print(f"H at 1.5 A: {dh[k15] / dh[k7]:.2f}, salt {ds[k15] / ds[k7]:.2f}")



def magnification():
    """X-ray micro-CT magnifies, ODIN does not (module 4, question X2, her request of 2026-12-11: a sketch before the
    question). The geometry only, drawn to make the point, not to scale; the blur, which is the answer, is not drawn."""
    from matplotlib.patches import Rectangle, Circle
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw=dict(width_ratios=[1, 1]))
    # (a) lab X-ray micro-CT: a point source, the sample close to it, the detector far: the cone magnifies
    ys, h, xs, xd = 0.0, 0.5, 1.0, 8.0
    m = xd / xs
    a.add_patch(Polygon([(0, 0), (xd, m * h), (xd, -m * h)], closed=True, color="#F2C230", alpha=0.18, lw=0))
    for y in (h, -h):
        a.plot([0, xd], [0, m * y], color="#C99A06", lw=1)
    a.plot(0, 0, marker="*", ms=16, color="#E8590C", zorder=5)
    a.text(0, -0.55, "X-ray source:\na spot of a few µm", ha="center", va="top", fontsize=9.5, color=INK)
    a.add_patch(Rectangle((xs - 0.12, -h), 0.24, 2 * h, color=ROCK, zorder=4))
    a.add_patch(Circle((xs, 0.18), 0.07, color=WATER, zorder=5))
    a.text(xs, h + 0.25, "sample", ha="center", fontsize=9.5, color=INK)
    a.plot([0, xd], [m * 0.18 * 0 + 0, m * 0.18], color=WATER, lw=0.8, ls=":")
    a.add_patch(Rectangle((xd, -m * h - 0.6), 0.25, 2 * m * h + 1.2, color="#5B6770", zorder=3))
    a.add_patch(Rectangle((xd - 0.02, -m * h), 0.29, 2 * m * h, color=ROCK, zorder=4))
    a.add_patch(Rectangle((xd - 0.02, m * 0.18 - m * 0.07), 0.29, 2 * m * 0.07, color=WATER, zorder=5))
    a.text(xd + 0.45, 0, f"detector:\nthe shadow,\n{m:.0f} times larger", ha="left", va="center", fontsize=9.5, color=INK)
    a.annotate("", xy=(xs, -m * h - 0.35), xytext=(0, -m * h - 0.35), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.8))
    a.text(xs / 2, -m * h - 0.55, "short", ha="center", va="top", fontsize=9, color=INK)
    a.annotate("", xy=(xd, -m * h - 0.35), xytext=(xs, -m * h - 0.35), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.8))
    a.text((xs + xd) / 2, -m * h - 0.55, "long", ha="center", va="top", fontsize=9, color=INK)
    a.set_title("(a) A laboratory X-ray micro-CT: the shadow is magnified", fontsize=11, loc="left")
    a.set_xlim(-0.8, 11.2); a.set_ylim(-m * h - 1.3, m * h + 0.9)
    # (b) ODIN: a pinhole of tens of mm, 10.5 m upstream; the camera a few mm behind the sample: the shadow keeps its size
    D, xp, xs2 = 1.2, 0.0, 8.6
    b.add_patch(Rectangle((xp - 0.1, D / 2), 0.2, 2.6, color="#5B6770"))
    b.add_patch(Rectangle((xp - 0.1, -D / 2 - 2.6), 0.2, 2.6, color="#5B6770"))
    b.text(xp, D / 2 + 2.75, "pinhole, D = 10 to 40 mm", ha="center", fontsize=9.5, color=INK)
    b.add_patch(Polygon([(xp, D / 2), (xs2, h + 0.15), (xs2, -h - 0.15), (xp, -D / 2)], closed=True, color="#4FA3E0",
                        alpha=0.16, lw=0))
    for y in (-0.3, 0.0, 0.3):
        b.annotate("", xy=(xs2 - 0.3, y), xytext=(xp + 0.4, y * 1.6), arrowprops=dict(arrowstyle="->", color="#2E7BC4", lw=0.9))
    for x in (3.9, 4.2):                                  # the axis is broken: 10.5 m
        b.plot([x - 0.12, x + 0.12], [-2.75, -2.45], color=INK, lw=1.2)
    b.annotate("", xy=(xs2, -2.6), xytext=(xp, -2.6), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.8))
    b.text((xp + xs2) / 2, -2.8, "L = 10.5 m (or 14 m)", ha="center", va="top", fontsize=9, color=INK)
    b.add_patch(Rectangle((xs2 - 0.12, -h), 0.24, 2 * h, color=ROCK, zorder=4))
    b.add_patch(Circle((xs2, 0.18), 0.07, color=WATER, zorder=5))
    b.text(xs2 - 0.3, h + 0.25, "sample", ha="right", fontsize=9.5, color=INK)
    b.add_patch(Rectangle((xs2 + 0.2, -1.4), 0.25, 2.8, color="#5B6770", zorder=3))
    b.add_patch(Rectangle((xs2 + 0.18, -h), 0.29, 2 * h, color=ROCK, zorder=4))
    b.add_patch(Rectangle((xs2 + 0.18, 0.11), 0.29, 0.14, color=WATER, zorder=5))
    b.text(xs2 + 0.6, -1.25, "camera, a few mm\nbehind the sample:\nthe shadow keeps\nthe size of the sample",
           ha="left", va="center", fontsize=9.5, color=INK)
    b.set_title("(b) ODIN: the shadow keeps the size of the sample", fontsize=11, loc="left")
    b.set_xlim(-1.0, 13.8); b.set_ylim(-3.6, 4.0)
    for ax in (a, b):
        ax.set_aspect("equal"); ax.axis("off")
    fig.text(0.5, 0.01, "Sketches, not to scale.", ha="center", fontsize=9, color="#566057")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.92, bottom=0.05, wspace=0.08)
    fig.savefig(os.path.join(FIG, "meteorite_magnification.png"), dpi=130)
    plt.close(fig)

def selector():
    """A velocity selector: the unrolled drum in the frame of the blades, and the band it keeps from ICON's spectrum."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.6, 3.5), gridspec_kw=dict(width_ratios=[1.05, 1]))
    # (a) the drum unrolled: x along the beam, y around the drum; in the frame of the turning blades a neutron of
    # speed v moves on a straight line of slope u/v (u: the speed of the blades); the blades are tilted for one speed
    L, Hh, slope, gap = 4.0, 3.0, 0.45, 0.6
    box = plt.Rectangle((0, 0), L, Hh, fc="#F4F1EC", ec=INK, lw=1.2)
    a.add_patch(box)
    for y0 in np.arange(-2.4, 3.01, gap):                       # the blades, clipped to the drum
        ln, = a.plot([0, L], [y0, y0 + slope * L], color="#6B7280", lw=3, solid_capstyle="butt")
        ln.set_clip_path(box)
    a.set_xlim(-1.4, L + 1.5); a.set_ylim(-0.4, Hh + 0.5)
    # one neutron per channel, each entering at the middle of its channel (channel centers: blades + gap / 2)
    for v, col, yc in ((slope, "#16A34A", 0.3), (0.25, "#2563EB", 0.9), (0.95, "#DC2626", 1.5)):
        xe = L if v == slope else min(L, (gap / 2) / abs(v - slope))
        a.annotate("", xy=(xe, yc + v * xe), xytext=(-1.1, yc - v * 1.1), arrowprops=dict(arrowstyle="-|>", color=col, lw=2.4))
        if v == slope:
            a.annotate("", xy=(L + 1.2, yc + v * (L + 1.2)), xytext=(L, yc + v * L),
                       arrowprops=dict(arrowstyle="-|>", color=col, lw=2.4))
        else:
            a.plot(xe, yc + v * xe, "x", color=col, ms=12, mew=3, zorder=5)
    a.text(-1.25, Hh + 0.35, "Inside the selector, opened flat: neutrons go left to right", fontsize=9.5, color=INK, weight="bold")
    from matplotlib.lines import Line2D
    a.legend(handles=[Line2D([], [], color=c, lw=2.2, label=t) for c, t in (("#16A34A", "right speed: through"),
             ("#DC2626", "too slow: absorbed"), ("#2563EB", "too fast: absorbed"))], loc="upper center",
             bbox_to_anchor=(0.5, 0.0), ncol=3, fontsize=8, frameon=False, handlelength=1.4, columnspacing=1.0)
    a.axis("off")
    # (b) the spectrum of ICON and the band kept
    import importlib.util
    spec = importlib.util.spec_from_file_location("k", os.path.join(os.path.dirname(os.path.abspath(__file__)), "kit.py"))
    k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)
    lam = np.linspace(0.5, 12, 1200)
    f = k.icon_spectrum(lam)
    l0 = 4.0
    tri = np.clip(1 - np.abs(lam - l0) / (0.15 * l0), 0, None)
    lam2 = np.linspace(0.3, 30, 30000)
    f2 = k.icon_spectrum(lam2)
    kept = np.trapezoid(f2 * np.clip(1 - np.abs(lam2 - l0) / (0.15 * l0), 0, None), lam2) / np.trapezoid(f2, lam2)
    b.fill_between(lam, f / f.max(), color="#CBD5E1", label="what the cold source gives")
    b.fill_between(lam, f * tri / f.max(), color="#16A34A", label=f"what a selector at {l0:g} Å lets through")
    b.set(xlabel="wavelength λ (Å)", ylabel="neutrons (relative)", xlim=(0.5, 12), ylim=(0, 1.08))
    b.set_title(f"ICON: one color at a time, about {100 * kept:.0f} % of the neutrons", fontsize=10)
    b.legend(frameon=False, fontsize=8.5)
    for sp in ("top", "right"):
        b.spines[sp].set_visible(False)
    plt.tight_layout()
    fig.savefig(os.path.join(FIG, "meteorite_selector.png"), dpi=120)
    plt.close(fig)
    return kept


if __name__ == "__main__":
    magnification()
    colors()
    filters()
    backproj()
    question()
    sinogram()
    selector()
    print("figures/meteorite_question.png, figures/meteorite_sinogram.png")
