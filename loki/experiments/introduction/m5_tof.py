"""Module 5 of the introduction to LoKI: time of flight. The question on the band at 10 m replaces the subtraction
83 − 22 (her remark of 2026-12-03: "La Q6 est vraiment nulle, triviale"); it is asked before the figure that shows
the answer."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loki_intro_texts as texts  # noqa: E402


def make(P):
    P.md(r"""
## Time of flight: a whole band of wavelengths at once

A neutron is also a wave, and its **wavelength** depends only on its speed: $\lambda\,[\text{Å}] = 3956 / v\,[\text{m/s}]$.
Slow neutrons have a long wavelength. LoKI uses neutrons from **3 to 11.5 Å** at the same time. This is a great
advantage: one pixel of the detector sees one angle but many wavelengths, hence many values of $Q$ at once
(module 2, right picture).

But $Q$ needs the wavelength of each neutron. LoKI gets it from the **arrival time**: all neutrons of a pulse leave
together, and the slow ones arrive later. The time of flight is the distance **from the source** divided by the speed:
$t = L\,\lambda / 3956$. To the rear bank at 5 m (28.5 m from the source), a 3 Å neutron needs
$t$ = 28.5 × 3 / 3956 = 22 ms and an 11.5 Å neutron 83 ms: the band arrives over 61 ms.

The pulses come every 71.4 ms (14 per second). The slowest neutrons of one pulse must arrive before the fastest of
the next: otherwise a neutron arriving at a given time could belong to either pulse, and its wavelength would be
wrong. This is the job of the **choppers**: they let through only the chosen band.
""")
    P.code(texts.Q6.replace('title="Q6.', 'title="Q1.'))
    P.figure("loki_tof.png", "Distance from the source against time on LoKI. Left: with the rear bank at 5 m, the band 3 "
             "to 11.5 Å of a pulse arrives before the fastest neutrons of the next pulse. Right: at 10 m the flight is "
             "longer and the same band would mix with the next pulse.")
    P.md(r"""
**Read the figure.** Time runs to the right, the distance from the source upward. Each pulse leaves the source at
the bottom (red block). A neutron is a straight line: the slower it is, the less steep. **Left**, rear bank at 5 m:
the 3 Å neutrons of pulse 1 (purple) arrive at 22 ms, the 11.5 Å ones (red) at 83 ms; the 3 Å neutrons of pulse 2
(dashed) only at 93 ms: the green band of arrivals of pulse 1 ends before. **Right**, rear bank at 10 m: the band
of pulse 1 now spreads over 72 ms, and its slowest neutrons arrive after the fastest of pulse 2: they mix.
""")
    P.md("**Try it.** Choose the distance of the rear bank and the longest wavelength of the band: when do the two "
         "pulses mix?")
    P.code("import intro_widgets as iw; iw.loki_tof_band()")
    P.code(r"""
q.number("An event on the rear bank at 5 m, 30 cm from the axis: the neutron flew 28.53 m from the source in 75.0 ms. "
         "What is its wavelength? (λ = 3956 / v)", value=10.40, tol=0.15, unit="Å",
         mistakes=[(59.3, "you used 5 m: the flight starts at the source, 28.53 m"),
                   (3956 * 0.075 / 23.52, "23.52 m is the distance to the sample; the neutron flew on to the detector"),
                   (0.0104, "75 ms is 0.075 s, not 75 s")],
         hints=["First the speed: v = distance / time, with the time in seconds.", "Then λ = 3956 / v."],
         explanation="v = L / t = 28.53 m / 0.0750 s = 380 m/s, so λ = 3956 / v = 3956 / 380 = 10.4 Å: a slow neutron, near the end of "
                     "the band.", title="Q2. The wavelength of an event")
""")
