"""Module 2 of the nanoparticles: the reduction of the three files into I(Q) (esssans), Q, reading the curve. Texts from
the former loki/gen_student_page.py (part 3, Q7) and the MSc notebook."""

PY_REDUCE = r"""
import numpy as np, matplotlib.pyplot as plt
import loki_reduction as red
FOLDER = "@FOLDER@"                 # the folder of your proposal
rows = [r for r in red.measurements(FOLDER) if r.get("collimation") == "3m" and r.get("detector_m") == 5.0]
last = lambda kind: FOLDER + "/" + [r for r in rows if r["kind"] == kind][-1]["file"]
sample, solvent, empty = last("sample"), last("solvent"), last("empty beam")
res = red.reduce(sample, background=solvent, empty_beam=empty, banks=[f"loki_detector_{i}" for i in range(9)])
thickness_cm = float(red.lnx.read_twin(sample)["sample_thickness_m"]) * 100
groups = red.combine(res, thickness_cm)              # {bank group: (Q, I, dI)}, I in cm⁻¹ sr⁻¹
for g, (q, I, dI) in groups.items():
    plt.errorbar(q, I, dI, fmt="o", ms=3, label=g)
plt.xscale("log"); plt.yscale("log"); plt.xlabel("Q (Å⁻¹)"); plt.ylabel("I (cm⁻¹ sr⁻¹)"); plt.legend(); plt.show()
"""


# code level 3: "Write your own analysis"
OWN_RANGE_GIVEN = r"""
import numpy as np, matplotlib.pyplot as plt
q, I, dI, groups, files = M.kit.iq(M)                # your reduced curve; groups: {"rear": (Q, I, dI), ...}
for name, (qb, Ib, dIb) in groups.items():
    print(name, len(qb), "points")
span = None
"""
OWN_RANGE_SOLUTION = r"""
fig, ax = plt.subplots(figsize=(7, 4.5))
for name, (qb, Ib, dIb) in groups.items():
    print(f"{name}: Q from {qb.min():.4f} to {qb.max():.3f} 1/Å")
    ax.errorbar(qb, Ib, dIb, fmt="o", ms=3, label=name)
ax.set(xscale="log", yscale="log", xlabel="Q (1/Å)", ylabel="I (1/cm/sr)")
ax.legend()
plt.show()
span = q.max() / q.min()
print(f"one count covers a factor {span:.0f} in Q, so in length scale 2π/Q")
"""


def make(P):
    P.md(r"""
## The scattering vector Q

A neutron of wavelength $\lambda$ deflected by an angle $2\theta$ has changed its momentum by an amount measured by the
**scattering vector**

$$Q = \frac{4\pi \sin\theta}{\lambda}$$

(in Å⁻¹). $Q$ combines the angle and the wavelength: a slow neutron deflected by a small angle can have the same $Q$ as
a fast one deflected more, and sees the same structure. A structure of size $D$ scatters mostly around
$Q \approx 2\pi/D$: small $Q$ = large objects. LoKI records each neutron with its pixel (the angle) and its arrival
time (the time of flight, so the wavelength), and so measures many $Q$ at once.
""")
    P.code(r"""
D = 100.0
q.number("A structure of size D = 10 nm (100 Å) scatters mostly around Q ≈ 2π/D. Which Q (Å⁻¹)?",
         value=2 * np.pi / D, tol=0.003, unit="Å⁻¹",
         mistakes=[(2 * np.pi / 10, "D must be in Å here: 10 nm = 100 Å"), (1 / D, "Q ≈ 2π/D, not 1/D")],
         hints=["Q is in Å⁻¹, so D must be in Å."],
         explanation=f"2π / 100 Å = {2 * np.pi / D:.3f} Å⁻¹: in the middle of the range of your curve. Particles twice "
                     "as large would scatter at half that Q.", title="Q1. Size and Q")
""")
    P.md(r"""

## The reduction

*Reduce* gives your three files to the official ESS software (`esssans`), which, for each neutron, computes its
wavelength from its arrival time and its $Q$ from its pixel; then, $Q$ bin by $Q$ bin:
- normalizes by the **incident monitor** (the neutrons that arrived on the sample: a longer count, or a higher power,
  gives the same curve);
- corrects for the **transmission** of the sample and of the solvent (from the monitor behind the sample, and the
  empty beam);
- corrects for the **solid angle** of each pixel and the efficiency of the detector;
- **subtracts the solvent**, and divides by the thickness of the sample (1 mm).

The result is the **scattering curve** $I(Q)$ of the particles in **absolute units** (cm⁻¹ sr⁻¹: the fraction of the
neutrons scattered per cm of sample and per unit solid angle), one set of points per detector bank. About a minute the
first time.
""")
    P.code(r"""
q.choice("What does the **subtraction of the solvent** remove?",
         ["The scattering of the heavy water and of the quartz cell, which are in both measurements.",
          "The particles: what is left is the scattering of the heavy water and of the cell.",
          "The direct beam: the neutrons that crossed the sample without being scattered.",
          "The noise of the detector."],
         answer=0, why={1: "The particles are only in the sample: they remain.",
                        2: "The direct beam is hidden by the beam stop.",
                        3: "Noise does not subtract away: it adds (the error bars grow)."},
         explanation="Each run, corrected for its own transmission, is subtracted: what is left is due to the "
                     "particles alone.", hints=["What is in both runs?"], title="Q2. The subtraction")
""")
    P.code(r"""
btn_r = w.Button(description="Reduce", button_style="success", icon="calculator", layout=w.Layout(width="auto"))
img_r, txt_r = live_view.FigureImage(), w.HTML()
def reduce_(_=None):
    try:
        q_, I_, dI_, groups, f = M.kit.iq(M, say=lambda s: setattr(txt_r, "value", s))
    except Exception as e:
        txt_r.value = f"Not possible yet: {e}"
        return
    with img_r:
        fig, ax = plt.subplots(figsize=(7, 4.8))
        M.kit.plot_iq(ax, M)
        plt.tight_layout()
    txt_r.value = (f"Reduced: sample {os.path.basename(f['sample'])} − solvent {os.path.basename(f['solvent'])} "
                   f"(empty beam {os.path.basename(f['empty beam'])}); Q from {q_.min():.4f} to {q_.max():.3f} Å⁻¹.")
btn_r.on_click(reduce_)
display(w.VBox([btn_r, txt_r, img_r]))
reduce_()
""")
    P.python("the reduction with esssans", PY_REDUCE)
    P.own(r"""
Your reduced curve is loaded below, bank group by bank group (`groups`: rear, middle, front). Plot each group on
log-log axes and print the range of $Q$ it covers. Then compute `span`, the largest $Q$ of the whole curve divided by
the smallest: the factor in length scale ($2\pi/Q$) that one count of LoKI covers. Then run the test.
""", OWN_RANGE_GIVEN, "M.check('span', span, q.max() / q.min(), 0.01, rel=True)", OWN_RANGE_SOLUTION,
          name="range", timeout=120)
    P.md(r"""
**Reading the curve.** Both axes are logarithmic: each step is a factor of 10. The three colors are the three detector
banks: the rear bank (far, small angles) gives the lowest $Q$, the front banks (close, large angles) the highest; they
overlap where they meet, which checks the reduction. At low $Q$ the curve is flat: there the waves from the whole
particle are in step. Then it falls steeply, with wiggles: the particles are no longer seen as points, and their shape
shows: dips where the waves from the whole particle cancel (module 4). At the highest $Q$ the points scatter, with
large error bars: very few neutrons are scattered there, and the scattering of the solvent, subtracted, was larger than
that of the particles.
""")
    P.code(r"""
q.choice("On your curve, where are the **largest structures** of the sample seen?",
         ["At the smallest Q, measured by the rear bank.", "At the largest Q, measured by the front banks.",
          "Everywhere the same.", "Nowhere: I(Q) gives only the amount of particles."],
         answer=0, why={1: "Large Q = small distances: details of a few Å.",
                        2: "Each Q corresponds to a size, about 2π/Q.",
                        3: "The amount sets the height of the curve, the size sets where it bends."},
         explanation="A size D scatters around Q ≈ 2π/D: the whole particles (about 10 nm across) show at the lowest Q, "
                     "where the curve is flat and then starts to fall.", hints=["Q ≈ 2π / size."],
         title="Q3. Reading I(Q)")
q.choice("Why does it matter that I(Q) is in **absolute units** (cm⁻¹ sr⁻¹)?",
         ["The height of the curve then depends on the amount of particles and their contrast: a fit gives the volume "
          "fraction.",
          "It makes the curve look nicer.",
          "It is required to read the radius: the radius comes from the height of the curve at the smallest Q.",
          "It removes the background: the scattering of the solvent cancels once the curve is in cm⁻¹ sr⁻¹."],
         answer=0, why={1: "It changes the meaning of the numbers, not the look.",
                        2: "The radius comes from the shape of the curve (where it falls), not its height.",
                        3: "The background is removed by the subtraction."},
         explanation="Normalized by the incident neutrons, the transmission and the thickness, I(Q) no longer depends on "
                     "the instrument or the counting time: module 4 reads the volume fraction from its height, and two "
                     "instruments can be compared.",
         hints=["What does the height of the curve tell, once in absolute units?"], title="Q4. Absolute units")
""")
    P.md(r"""
**Under the hood**: what your files contain, and the steps of the ESS software.
""")
    P.code('import analysis_chain\nanalysis_chain.section("loki", M.instrument)')
    P.code(r"""
q.choice("What does a LoKI detector record for **each neutron** (open *Under the hood* above)?",
         ["Which pixel it hit and when it arrived after the source pulse: the pixel gives the angle, the time gives λ.",
          "Its scattering vector Q, measured directly by the detector from the straw it hit and its energy.",
          "The size of the particle that scattered it, from the angle at which the neutron was deflected.",
          "Nothing: only the total number of neutrons."],
         answer=0, why={1: "Q is computed afterwards, from the angle and the wavelength.",
                        2: "The size comes at the very end, from a model fitted to I(Q).",
                        3: "Each neutron is recorded as an event, with its pixel and its time."},
         explanation="Two numbers per neutron: the pixel (event_id) and the arrival time (event_time_offset). The "
                     "reduction turns them into λ and the angle, then Q, then I(Q).",
         hints=["Which two numbers give the angle and the wavelength of a neutron?"], title="Q5. What is in a file?")
""")
    P.further("Why Tomas did not put the detector at 10 m with this collimation.", r"""
dt = 33.5 * (11.5 - 3) / 3956 * 1e3
q.number("The twin refuses the 3 m collimation (band 3-11.5 Å) with the detector at 10 m. The far detector is 33.5 m "
         "from the source. How much later than a 3 Å neutron does an 11.5 Å neutron arrive? (time t = L·λ/3956 s, "
         "L in m, λ in Å)", value=dt, tol=1.5, unit="ms",
         mistakes=[(33.5 * 11.5 / 3956 * 1e3, "the flight time of the 11.5 Å neutron alone; subtract that of the 3 Å one"),
                   (dt / 1e3, "in seconds; the answer is asked in ms")],
         hints=["Compute t = L·λ/3956 for each of the two wavelengths and subtract; t comes in seconds, the answer in ms."],
         explanation=f"Δt = L (λ_slow − λ_fast) / 3956 = 33.5 × (11.5 − 3) / 3956 = {dt:.1f} ms, more than the 71.4 ms between two ESS pulses: the slowest neutrons "
                     "of one pulse would arrive with the fastest of the next one, and get a wrong wavelength (frame "
                     f"overlap). At 5 m (28.5 m from the source) the spread is {28.5 * 8.5 / 3956 * 1e3:.0f} ms: no overlap.",
         title="X1. Frame overlap")
""")
