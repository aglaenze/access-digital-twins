"""Module 5 of the meteorite (MSc): "How much water, and how sure?" (her plan of 2026-12-09, the former modules 6
and 7). A skeptical referee raises objections; each is settled by an experiment of the student: the mixer (from Σ to
water), the blur (corrected with the student's own edge; Naver et al. compared like with like, at 1.8 Å), the noise (his own points of matrix, the radius of the ball), the
whole stone; then the report assembled from his own numbers, and the box opened (the truth of the twin). No code."""


def make(P):
    P.code(r"""
M.kit.maja("Your grains hold hydrogen. We want to put a number in our paper: how much water, and with which error "
           "bar? Our referee will read every line.", "The Mars team")
M.kit.maja("I have read the abstract. Before I believe a number, I want to know how it was obtained, what lowers or "
           "raises it, and how large its error is. I will have objections.", "The referee")
""")
    P.md(r"""
## 1. From Σ to water

The Mars team wants a number: how much water is in your best grain. You have its $\Sigma$, written on one of your
cards; what links $\Sigma$ to water is a **mixture**. Picture the grain as a dry clast whose pores are filled with water
(the hydrogen of its oxyhydroxides counted as the water it would make). Each part removes neutrons in proportion to its
share of the volume, so

$$\Sigma_\text{grain} = \Sigma_\text{clast} + f \times \Sigma_\text{water},$$

where $f$ is the fraction of the volume filled with water. The two values this formula needs, $\Sigma_\text{clast}$ and
$\Sigma_\text{water}$, are those in ODIN's beam: the dry clast is 1.27 times the matrix, as measured on clasts without hydrogen (Naver *et al.*); water is computed with **NCrystal**,
a library used at the neutron facilities that gives the cross sections of a material from its composition and its
arrangement of atoms, here averaged over the spectrum of ODIN's camera.

**Your mission**: pick the card of the grain you will put in the paper, type its $\Sigma$, then fill the clast with
water until its $\Sigma$ meets yours. The mass is up to you.
""")
    P.code("M.kit.water_lab(M)")
    P.code(r"""
t = M.truth
def q1(c):
    w = M.kit.water_pct(M, c["sigma"])
    q.number(f"**How much water?** The water by **mass** in the grain of your card (Σ = {c['sigma']:.2f} cm⁻¹), in %:",
             value=w, tol=max(0.15, 0.05 * abs(w)), unit="%",
             mistakes=[(3 * w, "that is f, the share of the volume; by mass, weigh the water against the whole"),
                       (100 * (c["sigma"] - t["sigma_matrix"]) / t["sigma_water"] / 3,
                        "you started from the matrix; the grain is a clast, 1.27 times the matrix when dry")],
             hints=["The mixer gives f when the gauge meets your Σ.",
                    "In 1 mm³: f mm³ of water weigh f × ρ_water; the whole weighs about ρ_matrix × 1 mm³. Water by mass = "
                    "f × ρ_water / ρ_matrix, with ρ_water = 1.0 g/cm³ and ρ_matrix = 3.0 g/cm³ (the grain weighs about as much as the matrix around it)."],
             explanation=f"f = (Σ − Σ_clast) / Σ_water = ({c['sigma']:.2f} − {t['sigma_clast']:.2f}) / "
                         f"{t['sigma_water']:.2f} = {3 * w / 100:.3f}; by mass, f × ρ_water / ρ_matrix = {3 * w / 100:.3f} × 1.0 / 3.0 = "
                         f"**{w:.1f} %**. "
                         f"The largest H-rich region of the model holds {100 * t['water_mass_formula']:.1f} %: yours is "
                         "lower, because the blur of the tomography lowers the Σ of a small grain (part 2 corrects it).",
             title="Q1. How much water?")
M.kit.after_pick(M, "q1", q1, "Q1 reads the card you chose in the mixer: pick one above, and it appears here.")
""")
    P.code(r"""
M.kit.maja("Objection 1. <i>Your grain is small and your tomography blurred. Isn't your number too low?</i>",
           "The referee")
""")
    P.md(r"""
## 2. Objection 1: the blur

Your card was measured in a blurred tomography. In a grain barely larger than the blur, the excess of $\Sigma$ over the
matrix spreads into the surroundings, so the card reads **too low**. By how much? The referee wants a number, and how
sure you are of it.

**Your mission**: answer the referee with your own voxels, on the five steps of the bench below. Its box *Where you
are* asks one question per step, and writes the answer once you have shown it: what your card really averages; the
true $\Sigma$ from a fit, and how much it depends on $b$; the one number the blur cannot change; what that number gives
you, and what it leaves open; and whether the numbers of Naver *et al.* can correct yours (Q3).
""")
    P.code("M.kit.blur_bench(M)")
    P.code(r"""
t = M.truth
s_corr = M.kit.corrected_sigma(M)
w_corr = M.kit.water_pct(M, s_corr)
b_um = M.kit.blur_k(M)[1]
sc, sw = t["sigma_clast"], t["sigma_water"]
f_corr = (s_corr - sc) / sw
# three boxes, each checked with the values typed before it (her remark of 2026-12-14: Q2 was hard to answer, guide a
# little more): the true Σ of panel A, then the mixer, then the mass
q.numbers("**Corrected for the blur.** From your fit (step 2 of the bench, with your b): the true Σ of your grain, "
          "the fraction f of its volume filled with water (in %), and its water by mass (in %).",
          [dict(label="Σ true", value=s_corr, tol=0.1, unit="cm⁻¹", sig=3,
                hint="Tab 2: the Σ of the curve that runs through your voxels (Δχ² < 2.3), with your b."),
           # f asked in % (her remark of 2026-12-17: a fraction and a percentage side by side were confused)
           dict(label="f", value=100 * f_corr, f=lambda xs: 100 * (xs[0] - sc) / sw, tol=1.0, unit="% of the volume",
                sig=2, hint=f"f = (Σ true − {sc:.2f}) / {sw:.2f}: the excess of your grain over a dry clast, divided by "
                     "what pure water would add; × 100 for a percentage."),
           dict(label="water by mass", value=100 * f_corr / 3, f=lambda xs: xs[1] / 3, tol=0.3, unit="% of the mass",
                sig=2, hint="Water by mass = f × ρ_water / ρ_matrix, with ρ_water = 1.0 g/cm³ and ρ_matrix = 3.0 g/cm³ (the grain weighs about as much as the matrix around it).")],
          hints=["Each box is checked with the numbers you typed before it: a mistake in Σ does not count twice."],
          explanation=f"The ball that fits your voxels, blurred by your b = {b_um:.0f} µm, has Σ_true ≈ "
                      f"{s_corr:.2f} cm⁻¹ (your card: {(M.kit.best_card(M) or {}).get('sigma', float('nan')):.2f}); f = (Σ_true − Σ_clast) / Σ_water = ({s_corr:.2f} − {sc:.2f}) / {sw:.2f} = "
                      f"{f_corr:.3f} = **{100 * f_corr:.1f} %** of the volume; by mass, f × ρ_water / ρ_matrix = {100 * f_corr:.1f} % × 1.0 / 3.0 = "
                      f"**{100 * f_corr / 3:.1f} %**. Its error bar comes mostly from b and from the size of the grain (steps 2 "
                      "and 4 of the bench: the sum S fixes the amount of water, not its concentration): more than from the noise.",
          title="Q2. Corrected for the blur")
q.choice("**Like with like.** Naver *et al.* measured this grain without blur at ICON: 1.9 against 0.45 cm⁻¹ for the "
         "matrix, at 1.8 Å. Why not simply multiply that ratio by Σ of the matrix in ODIN's beam to correct your grain?",
         ["Because the ratio depends on the wavelength: their 1.8 Å is not ODIN's mixture of wavelengths.",
          "Because their voxels of 6 µm blur the grain more than yours, so their ratio is far too low.",
          "Because their piece was another sample of NWA 7034, with grains of a different composition.",
          "Because a ratio of two Σ cannot be used: only the Σ themselves are physical quantities."],
         answer=0, why={1: "Smaller voxels blur less: 6 µm is far below the size of the grain.",
                        2: "It is the same sawn piece: Maja glued it on the stage as Naver et al. did.",
                        3: "A ratio of two Σ measured in the same beam is fine; mixing two beams is the problem."},
         explanation="Σ of every material grows with λ, but not at the same pace: from 1.8 Å to ODIN's mixture of "
                     "wavelengths, Σ of the hydrogen grain grows by about a third, that of the matrix by a fifth (the "
                     "color test of module 4). So the ratio grain / matrix is 4.22 at 1.8 Å "
                     "but about 4.8 in ODIN's beam: corrected with their ratio, your grain would come out about 11 % "
                     "too low, more than the blur itself. Compare only what is taken at the same wavelength: the "
                     "matrix at 1.8 Å in your color images agrees with their 0.45 (panel B).",
         title="Q3. Like with like")
""")
    P.code(r"""
M.kit.maja("Objection 2. <i>What is your error bar? A number without one is not a measurement.</i>", "The referee")
""")
    P.md(r"""
## 3. Objection 2: the error bar

The noise of the tomogram makes $\Sigma$ change from voxel to voxel. **Measure it yourself**: put the cross on plain
matrix, away from any grain, and press *＋ Add this point of matrix* five times, at five places. Each point becomes a
card (× removes it) and a dot on the graph under the slices; their scatter $\sigma$ is the noise of one voxel.
*Measure Σ* averages the $N$ voxels of a ball, which divides the noise by $\sqrt{N}$. Then **choose the radius of the
ball**: drag the rim of the yellow ball on the slice of your grain (or click on the curve beside it). A small ball is
noisy, a large one spills over the matrix around the grain. Find the best compromise.
""")
    P.code("M.kit.noise_lab(M)")
    P.code(r"""
import odin_radiography as tomo
t = M.truth
s = M.kit.best_card(M) or {"y": t["y1"]}
rec = M.kit.reconstruction(M)
sl_ = rec.horizontal(s["y"])
n_ = sl_.shape[1]
noise = float(np.nanstd(sl_[sl_.shape[0] // 2 - 15:sl_.shape[0] // 2 + 15, n_ // 2 - 60:n_ // 2 + 60]))
nvox = 4 / 3 * np.pi * (0.06 / tomo.pixel_mm(n_)) ** 3
sig_w = 100 * noise / np.sqrt(nvox) / t["sigma_water"] / 3.0
def _sd():
    v = M._state().get("noise_sigma")
    if not v:
        raise ValueError("Add at least 2 points of matrix above first: Q4 starts from your σ.")
    return float(v)


# (her remarks of 2026-12-17: the question and its answer were not understood; then "as realistic as possible while
# teaching": two boxes, the textbook σ/√N, then the real one. The factor 2 is measured on her own slices: the mean of a
# ball of matrix scatters 2.0 times σ/√N (median over 31 slices, 1.75 to 2.34), the filter and the blur linking
# neighboring voxels)
def _ideal(xs=None):
    return 100 * _sd() / np.sqrt(nvox) / t["sigma_water"] / 3.0
q.numbers(f"**The noise.** Your Σ is a **mean** over the N voxels of the ball of *Measure Σ*. Each voxel is noisy: its "
          "scatter σ is what you measured on your points of matrix. If the voxels were independent, a mean of N of "
          "them would scatter √N times less: **δΣ = σ / √N**.<br>"
          f"Set the ball of the bench above to **r = 0.06 mm** (N ≈ {nvox:.0f} voxels of {1000 * tomo.pixel_mm(n_):.1f} µm): "
          "the line under the bench gives Σ ± δΣ.<br>"
          "**1.** How much does this δΣ move the water by mass of your grain? Give the ± in percentage points (for "
          "11.7 % ± 0.2 %, answer 0.2).<br>"
          "**2.** But the voxels are *not* independent: the filter and the blur of the reconstruction link each voxel "
          "to its neighbors, so they go up and down together. Measured on the matrix of your own slices (many balls "
          "of r = 0.06 mm, each one's mean), the means scatter **2.0 times** more than σ/√N. What is the real ± on "
          "your water?",
          [dict(label="1. voxels independent: ±", value=sig_w, f=_ideal, tol=max(0.01, 0.1 * sig_w), unit="%", sig=2,
                hint="Water by mass w = (Σ − Σ_clast) / Σ_water × ρ_water / ρ_matrix × 100: an error δΣ on Σ gives "
                     "δw = δΣ / Σ_water × ρ_water / ρ_matrix × 100, with "
                     f"Σ_water = {t['sigma_water']:.2f} cm⁻¹, ρ_water = 1.0 g/cm³, ρ_matrix = 3.0 g/cm³."),
           dict(label="2. real: ±", value=2 * sig_w, f=lambda xs: 2 * xs[0], tol=max(0.02, 0.2 * sig_w), unit="%",
                sig=2, hint="The real scatter is 2.0 times the one of the independent voxels: δw_real = 2.0 × δw.")],
          hints=["Read δΣ = σ / √N on the line under the bench, with the ball at r = 0.060 mm (in cm⁻¹)."],
          explanation=lambda: (f"**1. Voxels independent.** δΣ = σ / √N = {_sd():.2f} / √{nvox:.0f} = "
                               f"{_sd() / np.sqrt(nvox):.3f} cm⁻¹ (σ: the scatter of your points of matrix; N: the "
                               "voxels in the ball). Onto the water: δw = δΣ / Σ_water × ρ_water / ρ_matrix × 100 = "
                               f"{_sd() / np.sqrt(nvox):.3f} / {t['sigma_water']:.2f} × 1.0 / 3.0 × 100 ≈ "
                               f"**{_ideal():.2f} percentage points**.<br>"
                               "**2. The real noise.** δw_real = 2.0 × δw = 2.0 × "
                               f"{_ideal():.2f} ≈ **{2 * _ideal():.2f} points**: the textbook √N promises more than "
                               "the voxels give, because neighbors move together; that is why the scatter is measured "
                               "on many balls of matrix, not computed.<br>"
                               "One more caution: five points give σ only to about ±30 % (the matrix of the whole "
                               f"slice gives σ ≈ {noise:.2f} cm⁻¹)."),
          title="Q4. The noise")
M.kit.limits_compare(M)
q.choice("**What limits you?** On the bench above, measure your grain again and again, count longer, correct the "
         "blur: watch what moves the dots, and how. Which one limits your result?",
         ["The blur: it moves the value more than the noise scatters it, and always downward; counting longer would "
          "not change it.",
          "The noise: it scatters every voxel, and a longer count would fix everything.",
          "Neither: both are far below one point of water, so the number can be taken as exact."],
         answer=0, why={1: "Count longer on the bench: the dots gather, but they stay far from the corrected value.",
                        2: "Both are there, and they matter for a number of a few % of water: see how far the dots fall "
                           "from the corrected value, and how wide they scatter."},
         explanation="The blur dominates and always lowers the value, while the noise moves it up or down: smaller "
                     "pixels, a smaller pinhole or a shorter distance would help more than longer counts. That is what "
                     "the referee wanted to read.",
         title="Q5. What limits you?")
""")
    P.code(r"""
M.kit.maja("Objection 3. <i>A few grains in a piece of 2 mm: what does it mean for the whole meteorite?</i>",
           "The referee")
""")
    P.md(r"""
## 4. Objection 3: the whole stone

Naver *et al.* report that the H-rich regions fill about **0.4 %** of the volume of the meteorite. Can you check it
on your own tomography? **Count the voxels**: 24 slices spread through the piece, each voxel as its ratio to the
matrix. A voxel of an H-rich region reads high; but so does a voxel of plain matrix that the noise pushed up. The
noise is symmetric (as many voxels pushed down as up), the H-rich regions only add on the high side: fold the low side
of the peak over the high side, and what stands above it is the regions.

Two things spoil a simple count. The **noise** (one voxel scatters by almost the matrix itself): smoothing the
slices, each voxel averaged with its neighbors, narrows the peak. And the **blur**: it fades the small regions below
their true ratio (part 2), and smoothing fades them a little more.

**Your mission**: drag the threshold, try the three smoothings, and find a count you would defend before the referee.
""")
    P.code("M.kit.phase_lab(M)")
    P.code(r"""
# (her remark of 2026-12-17: not clear, and "more than 10 %" where her slices gave 3.98 %: the student's own numbers,
# the question asks where the difference between "above" and "excess" comes from)
_pn = M.kit.phase_numbers("0", 1.5)
if _pn:
    _q6 = (f"Set panel A to **no smoothing** and the threshold to **1.5** (one and a half times the Σ of the "
           f"matrix). The line under the slices reads: **{_pn['above']:.1f} %** of the voxels are above the threshold, "
           f"but the excess is only **{_pn['excess']:.1f} %**. Where do the other **{_pn['noise']:.1f} %** come from?")
    _ex6 = (f"They are the **false alarms of the noise**. One voxel of matrix scatters by σ ≈ {_pn['sd']:.2f} (in units "
            f"of the matrix, read on the low side of the peak). The threshold is 1.5 − 1 = 0.5 above the matrix, that "
            f"is 0.5 / σ = 0.5 / {_pn['sd']:.2f} ≈ {0.5 / _pn['sd']:.1f} σ: the noise alone pushes {_pn['noise']:.1f} % "
            "of the voxels above it, with no H-rich region there. They cannot be picked one by one, but the noise goes "
            "down as often as up: their number is the low side of the peak folded to the right (the red part of A). "
            f"Excess = above − false alarms = {_pn['above']:.1f} − {_pn['noise']:.1f} = {_pn['excess']:.1f} %. "
            "Smoothing (each voxel averaged with its neighbors) narrows the peak: fewer false alarms.")
else:
    _q6 = ("Set panel A to **no smoothing** and the threshold to **1.5**. The line under the slices gives the voxels "
           "above the threshold, then the excess, much smaller. Where does the difference come from?")
    _ex6 = ("They are the false alarms of the noise: voxels of plain matrix that the noise pushes above the threshold. "
            "Their number is the low side of the peak folded to the right (the red part of A); excess = above − false "
            "alarms.")
q.choice("**Noise or regions?** " + _q6,
         ["From plain matrix voxels that the noise pushes above 1.5, with no H-rich region there: the red part of A.",
          "From H-rich regions too: every voxel above the threshold is H-rich, so the excess undercounts them.",
          "From the threshold: it is too high and misses H-rich voxels.",
          "From the smoothing, which adds voxels."],
         answer=0, why={1: "Drag the threshold down to 1.1 in A: the count above climbs fast, far more than any "
                           "H-rich region could fill. Those voxels sit on the side of the matrix peak.",
                        2: "A threshold that misses H-rich voxels lowers the count above; here the question is why "
                           "the count above is larger than the excess.",
                        3: "There is no smoothing here (none is set)."},
         explanation=_ex6,
         hints=["Compare the red and the blue parts of A above the threshold: which one is the excess?"],
         title="Q6. Noise or regions?")
# (her remark of 2026-12-17: the numbers were those of Maja's test tomography, and the false alarms are gone well
# before 2.5: the student's own curve, the question asks why the excess still falls once the noise is gone)
_pf, _p1 = M.kit.phase_fall("2"), M.kit.phase_numbers("1", 2.0)
_p13 = M.kit.phase_numbers("1", 3.0)
if _pf and _pf["t0"] < 2.5:
    _q7 = (f"Set the smoothing to **2 voxels** and drag the threshold up. Above **{_pf['t0']:.2f}**, the false alarms "
           f"are gone (no red part above the threshold), yet the excess keeps falling: **{_pf['ex0']:.2f} %** at "
           f"{_pf['t0']:.2f}, **{_pf['ex25']:.2f} %** at 2.5, **{_pf['ex3']:.2f} %** at 3. There is no noise left to "
           "remove: why does it still fall?")
    _gone = f"above {_pf['t0']:.2f}"
    _ex7 = (f"Part 2: the blur lowers the Σ of a small grain, and the smoothing averages it with the matrix around: most "
            "H-rich voxels read far less than their true ratio, and a higher threshold catches fewer and fewer of them. "
            "So the count is a compromise, like the radius of the ball in part 3: too low a threshold and the false "
            "alarms dominate, too high and the faded regions are missed. The count to defend is just where the false "
            f"alarms are gone, threshold ≈ {_pf['t0']:.2f}: about **{_pf['ex0']:.2f} %** of the volume, a lower bound "
            "since some regions are already missed (Naver et al. find about 0.4 %)."
            + (f" With 1 voxel of smoothing the count moves more ({_p1['excess']:.2f} % at 2, {_p13['excess']:.2f} % at "
               "3): that spread is the honest error bar of such a count." if _p1 and _p13 else ""))
else:
    _q7 = ("Set the smoothing to **2 voxels** and drag the threshold up: once the false alarms are gone (no red part "
           "above the threshold), the excess still falls. With no noise left to remove, why does it fall?")
    _gone = "once the red part is gone"
    _ex7 = ("Part 2: the blur lowers the Σ of a small grain, and the smoothing averages it with the matrix around: most "
            "H-rich voxels read far less than their true ratio, and a higher threshold catches fewer of them. The count "
            "is a compromise: too low a threshold and the false alarms dominate, too high and the faded regions are "
            "missed.")
q.choice("**Too high a threshold.** " + _q7,
         ["The blur and the smoothing have spread the H-rich regions over the matrix: few of their voxels read a high "
          "ratio, and a higher threshold misses more of them.",
          "There is no H-rich region at all: the excess was only noise.",
          "The fold removes real voxels at high ratios.",
          "The dry minerals are above the threshold."],
         answer=0, why={1: f"There is no noise left {_gone}, and the excess is still there: something real stands "
                           "above the matrix.",
                        2: f"The fold removes the false alarms only, and there are none {_gone} (no red part).",
                        3: "Dry minerals read 1.8 at most, before any blur, and they would make the excess rise, not fall."},
         explanation=_ex7,
         hints=["Part 2: what did the blur do to the Σ of a small grain?"], title="Q7. Too high a threshold")
""")
    P.md(r"""
Now what such grains bring to the whole stone: your count (part 4) and your corrected water (part 2) are enough.
""")
    P.code(r"""
# (her remark of 2026-12-17: the bench gave the number; the student computes it first, from his own count and water)
_w8 = M.kit.water_pct(M, M.kit.corrected_sigma(M))
def _ex8():
    ph = M._state().get("phase") or {}
    if ph.get("excess") is None:
        raise ValueError("First count the H-rich voxels in part 4.")
    return float(ph["excess"])
q.number("**A reservoir in the whole stone.** Your H-rich grains fill the share of the volume you counted in part 4 "
         "(the blue **excess** under the slices), and hold the water by mass you corrected in part 2 "
         f"(**{_w8:.1f} %**), with about the density of the rock. How much water do they bring to the whole stone, "
         "in **ppm** by mass (1 ppm = one millionth)?",
         value=lambda: M.kit.stone_ppm(M), tol=0.05, rel=True, unit="ppm",
         mistakes=lambda: [(M.kit.stone_ppm(M) / 1e4, "that is in %; 1 % = 10 000 ppm"),
                           (1e4 * _w8, "that is the water of the grains themselves; only a small share of the "
                                       "stone is grains"),
                           (100 * M.kit.stone_ppm(M), "the two shares are in %: each one / 100 before multiplying")],
         hints=["Water of the stone = share of the volume × water by mass in the grains (both as fractions, not %), "
                "then × 10⁶ for ppm."],
         explanation=lambda: (f"Water of the stone = share of the volume × water by mass in the grains = "
                              f"{_ex8():.2f} % × {_w8:.1f} % = {_ex8() / 100:.4f} × {_w8 / 100:.3f} = "
                              f"{M.kit.stone_ppm(M) / 1e6:.6f}, × 10⁶ = **{M.kit.stone_ppm(M):.0f} ppm**. The bar below "
                              "sets it against Naver et al. (635 ppm in these regions, with the smaller H-bearing "
                              "grains counted too)."),
         title="Q8. A reservoir")
M.kit.whole_stone(M, q, q.items[-1]["id"])
q.number("Naver et al. estimate that these regions hold 635 ppm of water, of the about 6000 ppm of the whole "
         "meteorite. What share is that (%)?", value=100 * 635 / 6000, tol=1.0, unit="%",
         hints=["Share = part / whole, × 100 for %."],
         explanation=f"Share = their water / the water of the whole stone = 635 ppm / 6000 ppm = {100 * 635 / 6000:.1f} %: a macroscopic reservoir, while most of the water is spread "
                     "in the fine matrix.", title="Q9. Their share")
# (her question of 2026-12-17: why are our ppm and those of the article not compared? Checked on her tomography:
# of her 0.76 % counted, 0.37 % are H-rich voxels, 0.37 % the halo of the blur around them, the true share 0.48 %)
try:
    _ppm10, _ex10 = M.kit.stone_ppm(M), _ex8()
    _q10 = (f"Your H-rich grains bring **{_ppm10:.0f} ppm** to the stone; Naver et al. find **635 ppm**. Water of the "
            f"stone = share of the volume × water by mass: your water by mass ({_w8:.1f} %) is corrected for the blur "
            f"and still rather a lower bound (Q2). So look at the other factor, your count ({_ex10:.2f} % of the "
            "volume). What can make it too large?")
except ValueError:
    _q10 = ("Your H-rich grains bring some ppm to the stone; Naver et al. find 635 ppm. Water of the stone = share of "
            "the volume × water by mass: your water by mass is corrected for the blur and still rather a lower bound "
            "(Q2). So look at the other factor, your count. What can make it too large?")
q.choice("**Your number and theirs.** " + _q10,
         ["The blur spreads each H-rich region over its neighbors: the voxels just around it read above the threshold "
          "too, and the regions look larger than they are.",
          "The false alarms of the noise.",
          "The rings around the axis of rotation.",
          "The water by mass is too high."],
         answer=0, why={1: "At your threshold the red part is about 0: the fold removed them (Q6, Q7).",
                        2: "They are few: without the middle of the slices, your excess hardly changes (5 % less).",
                        3: "It was corrected upward for the blur, and it is still rather low (Q2)."},
         explanation=f"The blur that lowered the Σ of your grain (part 2) also spreads its brightness onto the voxels "
                     "around it: with a threshold below halfway between the matrix and the region, these neighbors are "
                     "counted too. The same blur pushes your two factors apart: the water down, the volume up. Open the "
                     "box below to see by how much each one moved.",
         hints=["Part 2: the blur spreads a small bright grain. What does that do to the number of voxels above a "
                "threshold around it?"], title="Q10. Your number and theirs")
""")
    P.md(r"""
## 5. The report, and open the box

Assemble your report to the Mars team from your own numbers: each piece has one right choice. Then **open the box**: a
twin knows the truth, which a real experiment never does. Was your error bar honest?
""")
    P.code("M.kit.maja(\"We are waiting for your report. Build it from your own numbers: we will read every line, and so will the referee.\", \"The Mars team\")")
    P.code("M.kit.report_builder(M)")
    P.code("M.kit.open_box(M)")
    P.md(r"""
**Limits of the twin.** The piece is a model: its size, the amounts, sizes and attenuations of its H-rich regions (each
of the three largest with its own measured $\Sigma$) are those published by Naver *et al.*; their tomograms are not
public yet, so where the clusters and grains are is drawn at random (fixed), as are the lumpy shapes of the grains. The
hydrogen is represented by an equivalent amount of water (NCrystal). The minerals are mixed at the scale of each region
(no crystal, no Bragg edge). The camera is modeled by its mean signal, its noise and its blur.
""")
