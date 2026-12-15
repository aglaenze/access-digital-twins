"""Module 3 of the steel: "Sharp enough to see it move?". The wavelength from the time of flight and the blur of
the long pulse of ESS; the resolution bench (kit.res_bench): a bet between the natural pulse and WFM, then both
counted for several times, from the twin's own spectra; how long to count for 10⁻⁴; four times the beam."""


def make(P):
    P.md(r"""
## 1. A wavelength from a time

ODIN does not choose the wavelength of its neutrons: ESS sends a pulse of neutrons of all wavelengths, and the
detector times each neutron. A neutron of wavelength $\lambda$ flies at $v = h / (m \lambda)$ (de Broglie), so it
arrives after $t = L / v$; turned around,

$$\lambda = \frac{h\,t}{m\,L}, \qquad \lambda\ [\text{Å}] = 3956 \; \frac{t\ [\text{s}]}{L\ [\text{m}]}.$$

But the pulse of ESS is long: the protons hit the target for **2.86 ms**, and a neutron may leave at any moment of it.
Two neutrons of the same wavelength can arrive 2.86 ms apart; read back, they seem to have different wavelengths.
""")
    P.code(r"""
_t = M.truth
q.number("Over ODIN's flight path of $L$ = 60.5 m, what spread of wavelength $\\Delta\\lambda$ do the 2.86 ms of the "
         "pulse make? In Å.",
         value=_t["dlam_natural"], tol=0.03, rel=True, sig=2, unit="Å",
         mistakes=[(1000 * _t["dlam_natural"], "the time must be in seconds: 2.86 ms = 0.00286 s"),
                   (_t["dlam_natural"] * 60.5 ** 2, "divide by L, do not multiply")],
         hints=["Δλ = 3956 Δt / L, Δt in seconds, L in meters."],
         explanation=f"Δλ = 3956 × Δt / L = 3956 × 0.00286 s / 60.5 m = {_t['dlam_natural']:.3f} Å: about fifty "
                     f"times the shift of {_t['shift_abs']:.4f} Å that we want to see. With the natural pulse, the "
                     "edge is smeared over this width.",
         title="Q1. The width of the pulse")
""")
    P.md(r"""
## 2. Natural pulse or WFM?

**Wavelength frame multiplication** (WFM) is the answer that ODIN was built with: two fast choppers near the source
cut the long pulse into six short sub-pulses, each for a band of wavelengths, so that the time of flight fixes
$\lambda$ again to a fraction of a percent. The price: the choppers throw away most of the neutrons.

The bench draws, from the spectra that the twin counted on this very specimen, the edge without load (gray) and with
the load of module 1 (red), for the counting time you choose. **Bet first**, then try both modes and several times.
B gives what a fit of the points would give: the error $\sigma_\lambda$ of the position of each edge, and how many of
these errors the shift is. A shift is taken as seen from **3 errors** on (below, chance can fake it).
""")
    P.code("M.kit.res_bench(M)")
    P.code(r"""
q.choice("What do you tell Maja after the bench?",
         ["WFM: in the same time its sharp edge fixes the position as well as or better than the natural pulse, with "
          "about ten times fewer neutrons, and the natural pulse would flood the detector.",
          "The natural pulse: ten times more neutrons always means a better measurement.",
          "Either: the shift is far larger than the width of either edge.",
          "Neither: no counting time shows the shift."],
         answer=0,
         why={1: "Compare σ_λ of both modes for the same time: more neutrons on a wider edge do not help as much.",
              2: "The shift is a few mÅ; the natural edge is smeared over about 0.2 Å.",
              3: "Lengthen the counting time with WFM and watch the last gauge."},
         explanation="The fits of the twin say how the error of an edge behaves: it grows as the square root of the "
                     "width of the edge, and falls as 1/√N with the neutrons counted. The natural edge is about eight "
                     "times wider and a little lower: it needs more than ten times the neutrons for the same error, "
                     "and it gets about ten times more. In the same time WFM comes out slightly better; per neutron, "
                     "far better. And its rate, about half a million neutrons per second, is one a Timepix3 counts; "
                     "the natural pulse sends several million per second through the 30 mm pinhole, more than the "
                     "detector counts without losses (the twin does not model them).",
         hints=["Set the same time in both modes and compare the gauge σ_λ, and the gauge of the detector."],
         title="Q2. Why WFM")
""")
    P.md(r"""
## 3. How long?

The error of a counted quantity falls as $1/\sqrt{t}$: the more neutrons, the better, but slowly. The strain is the
difference of two edges, so both errors add: $\sigma_\varepsilon = \sqrt{\sigma_\lambda^2 + \sigma_{\lambda_0}^2} /
\lambda_0$, that is $\sqrt{2}\,\sigma_\lambda / \lambda_0$ when both are counted as long.
""")
    P.code(r"""
_t = M.truth
_s = _t["de_1min"]
q.number("Fyr's engineers would like the strain to ±1 × 10⁻⁴. With WFM, **1 min** per count gives the error "
         "σ_ε of the bench (gauge, in the middle). How long must each count be (with load and without) for "
         "σ_ε = 1 × 10⁻⁴? In minutes.",
         value=_t["t_1e4_min"], tol=0.12, rel=True, sig=2, unit="min",
         mistakes=[(_s / 1e-4, "the error falls as 1/√t, not 1/t: square the ratio"),
                   (_t["t_1e4_min"] / 2, "this is the time of one edge without the √2 of the difference: read σ_ε, not σ_λ")],
         hints=["Read σ_ε at 1 min on the bench.", "σ_ε(t) = σ_ε(1 min) / √(t / 1 min): solve for t."],
         explanation=f"σ_ε(t) = σ_ε(1 min) / √t, so t = 1 min × (σ_ε(1 min) / 10⁻⁴)². With σ_ε(1 min) = "
                     f"√2 × {_t['s1_wfm']:.4f} Å / {_t['edge111']:.3f} Å = {_s * 1e4:.1f} × 10⁻⁴: "
                     f"t = ({_s * 1e4:.1f})² min = {_t['t_1e4_min']:.0f} min for each count. The V20 measurement of "
                     "this specimen took 25 and 48 hours for about ±3 × 10⁻⁴: ESS's beam on ODIN is far stronger.",
         title="Q3. How long to count")
q.choice("Your error is twice too large. What does it cost to halve it?",
         ["Four times the beam.", "Twice the beam.", "√2 times the beam.", "Nothing: fit the data more carefully."],
         answer=0,
         why={1: "Twice the beam lowers the error by √2 only.", 2: "That lowers it by 2^(1/4).",
              3: "The fit already uses all the points with their error bars: the noise is in the data."},
         explanation="σ ∝ 1/√t: σ/2 needs √t × 2, that is t × 4. This is why every beam time is a compromise between "
                     "the error you want and the beam you have.",
         hints=["σ ∝ 1/√t."], title="Q4. Four times the beam")
""")
    P.code("M.kit.maja(\"So: WFM, the pinhole of 30 mm, and four counts of one minute for each measurement in the next module. "
           "The error will not be ±1 × 10⁻⁴, but the shift will stand out. Let's see what the real specimen says.\")")
