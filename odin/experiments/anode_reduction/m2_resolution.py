"""Module 2 of the anode: "Two edges, 0.11 Å apart". The two edges near 4.1 Å blurred by a resolution the student
chooses after a guess (kit.res_bench, A); the time of flight and the pulse of ESS (B); the resolution needed, the
blur of the natural pulse, WFM."""


def make(P):
    P.md(r"""
## 1. How sharp must ODIN be?

Ni(111) and NiO(200), the two edges near 4.1 Å, are only 0.11 Å apart. A measurement never puts one exact wavelength
in a bin: it mixes wavelengths over a small spread. If that spread is wider than the gap, the two jumps melt into one
step, and their heights can no longer be read apart.

> **The symbols of this module**
>
> | Symbol | What it is | Formula | Unit | Example |
> |---|---|---|---|---|
> | $\Delta\lambda$ | the gap between two edges | $\Delta\lambda = \lambda_2 - \lambda_1$ | Å | 4.177 − 4.069 = 0.108 Å |
> | $\delta\lambda / \lambda$ | the resolution: the spread of wavelengths in one bin (full width at half height) divided by $\lambda$ | $\delta\lambda / \lambda$ | % | 1 %: at 4 Å, a spread of 0.04 Å |
> | $t$ | time of flight: from the start of the pulse to the camera | $t = \lambda\,L / 3956$ | s | 4.07 Å over 60.5 m: 62 ms |
> | $L$ | flight path, source to camera | (ODIN, position 1) | m | 60.5 m |
> | $\Delta t$ | length of the pulse of neutrons leaving the source | (ESS: 2.86 ms) | ms | 2.86 ms |
> | $\delta\lambda$ | spread of wavelength that a pulse of length $\Delta t$ leaves | $\delta\lambda = 3956\,\Delta t / L$ ($\Delta t$ in s, $L$ in m) | Å | |

In **A**, guess first, then blur. In **B**, change the length of the pulse.
""")
    P.code("M.kit.res_bench(M)")
    P.code(r"""
_t = M.truth
q.number("What resolution δλ/λ does it take, at the least, to separate Ni(111) at 4.069 Å from NiO(200) at 4.177 Å? "
         "Compute it with the gap Δλ and their mean wavelength, in %.",
         value=100 * _t["res_need"], tol=0.15, unit="%", sig=2,
         mistakes=[(100 * _t["gap"], "that is Δλ in hundredths of Å: divide by λ"),
                   (_t["res_need"], "that is a fraction: × 100 for %")],
         hints=["δλ/λ < Δλ / λ, with Δλ = 4.177 − 4.069 Å and λ the mean of the two."],
         explanation=f"Δλ / λ = (4.177 − 4.069) / 4.123 = {_t['gap']:.3f} / 4.123 = {100 * _t['res_need']:.1f} %. In A the "
                     "two dips of the slope merge near that resolution.", title="Q1. The resolution needed")
q.number("With the natural pulse of ESS alone (Δt = 2.86 ms) over L = 60.5 m, what spread of wavelength δλ does the "
         "pulse leave? In Å.",
         value=_t["dlam_nat"], tol=0.006, unit="Å", sig=3,
         mistakes=[(_t["dlam_nat"] * 1000, "Δt in seconds: 2.86 ms = 0.00286 s"),
                   (3956 * 2.86 / 60.5 / 1e6, "Δt = 2.86 × 10⁻³ s, not 10⁻⁶")],
         hints=["δλ = 3956 × Δt / L, with Δt in seconds and L in meters."],
         explanation=f"δλ = 3956 × Δt / L = 3956 × 0.00286 / 60.5 = {_t['dlam_nat']:.3f} Å: {100 * _t['res_nat']:.1f} % of "
                     f"4.12 Å, more than the {100 * _t['res_need']:.1f} % needed, and more than the gap of 0.108 Å itself. "
                     "In B the two arrivals overlap.", title="Q2. The pulse of ESS")
q.choice("So which setting of ODIN for this request?",
         ["WFM: its choppers cut the long pulse into short ones, the edges are separated; it costs neutrons.",
          "The natural pulse: more neutrons, and the two edges can be separated by a fit afterward.",
          "A smaller pinhole: a sharper image gives a sharper wavelength.",
          "No choppers at all: all the neutrons, the white beam."],
         answer=0,
         why={1: "With the natural pulse, A shows one blurred step: a fit cannot find two heights that the data mix.",
              2: "The pinhole sharpens the image in space, not in wavelength.",
              3: "Without choppers there is no time of flight to read: no wavelength at all."},
         explanation="WFM (wavelength frame multiplication) lets through only short slices of the pulse: δλ/λ of about "
                     "0.5 %, well below 2.6 %. The price: the neutrons outside the slices are lost, so each count must "
                     "last longer. Makowska et al. had the same choice at J-PARC.",
         hints=["Compare in A the two buttons with the resolution of Q1."], title="Q3. Which setting")
""")
