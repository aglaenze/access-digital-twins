"""The dark of ODIN's imaging camera (scintillator + cooled sCMOS camera): what the camera gives with no neutron.

Her request of 2026-12-14 ("make it more realistic"): the dark of a real cooled sCMOS camera is
  * mostly an OFFSET (bias) added by the electronics to every pixel, the same for an exposure of 10 s or of 1 h, with
    a small fixed pattern (each pixel its own level, the same in every image);
  * plus a small DARK CURRENT (thermal electrons) that grows with the exposure, larger in some pixels than others;
  * plus a READ NOISE, a few counts, new in every image.
Before (2026-12-10 to 12-14) the twin's dark grew with the exposure (32 counts per s and pixel of 128 x 128): about 7 %
of the open beam whatever the exposure, which no cooled camera does. Now, measured on the twin with the meteorite
(pinhole 30 mm): 1.4 % of the open beam at 512 px and 600 s, 2.4 % at 128 px and 20 s, but 43 % at 512 px and 10 s:
why images are taken long, and why the dark is taken with the same exposure as the images. Left out of
(S − D) / (O − D), it raises T of the rock from 0.9012 to 0.9026 (512 px, 600 s).

Counts are in the twin's unit (one count per detected neutron in the open beam); the numbers are chosen so that the
dark is in the range of real cooled sCMOS cameras of neutron imaging (a few hundred counts of offset against
open beams of 10⁴ to 5 · 10⁴ counts, a dark current of a small fraction of a count per second and native pixel).
"""
import numpy as np

OFFSET = 200.0              # counts per pixel: the bias of the electronics, whatever the exposure and the binning
OFFSET_SPREAD = 0.03        # its fixed pattern: each pixel ±3 %
DARK_CURRENT_128 = 0.5      # counts per second in a pixel of 128 x 128 (a pixel of n x n: (128/n)² of it)
DARK_CURRENT_SPREAD = 0.3   # its fixed pattern: each pixel ±30 % (some pixels warmer than others)
READ_NOISE = 2.0            # counts rms per pixel and image


def _pattern(bins, spread, seed):
    g = np.random.default_rng(seed).normal(1.0, spread, (bins, bins))
    return np.clip(g, 0.2, None)


def bias(bins):
    """The offset of each pixel (counts): the image the camera gives for an exposure of 0 s, the same every time. The
    reduction knows it (a bias frame measured once), to scale only the dark current to another exposure."""
    return OFFSET * _pattern(bins, OFFSET_SPREAD, 20261214)


def dark_current(bins):
    """The dark current of each pixel (counts per second)."""
    return DARK_CURRENT_128 * (128 / bins) ** 2 * _pattern(bins, DARK_CURRENT_SPREAD, 20261210)


def dark_mean(bins, t):
    """The mean dark of an exposure of t s (counts per pixel): offset + dark current × t."""
    return bias(bins) + dark_current(bins) * t


def dark_variance(bins, t):
    """The variance of the dark of one pixel in an exposure of t s (the offset itself is not noise): read noise² +
    the Poisson noise of the dark current."""
    return READ_NOISE ** 2 + DARK_CURRENT_128 * (128 / bins) ** 2 * t


def dark_frame(bins, t, rng):
    """One dark image of t s, as the camera gives it (shutter closed), also added to every image with neutrons."""
    img = bias(bins) + rng.poisson(dark_current(bins) * t) + rng.normal(0.0, READ_NOISE, (bins, bins))
    return np.clip(np.rint(img), 0, None).astype(np.int64)


def scaled_dark(dark, t_dark, t):
    """The dark of an exposure t from a dark taken with t_dark: the offset stays, only the dark current scales (exact,
    except its noise, when t = t_dark)."""
    if abs(t - t_dark) < 1e-9:
        return dark
    b = bias(dark.shape[0]) if dark.shape[0] == dark.shape[1] else 0.0
    return b + (dark - b) * (t / t_dark)


def ctx():
    """The numbers the gauges of the control room need (odin_console.js)."""
    return dict(read=READ_NOISE, cur128=DARK_CURRENT_128)
