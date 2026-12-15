"""The game of the steel: "The force in Fyr's rig". A specimen of the same steel in a rig whose load cell has drifted;
3 hours of beam shared between the open beam, a spare specimen without load and the specimen in the rig, the regions
chosen; the plan shows its error before measuring (the fast twin, calibrated on the twin's counts: gen_calib.py);
the student computes the force of the middle, then sends a force. Score: how close, and the beam left."""


def make(P):
    P.md(r"""
## The force in Fyr's rig

Fyr tests its parts in a **rig** that holds them under a constant force for weeks. The load cell of one rig has
drifted: nobody knows any more what force it puts on the specimen inside, a bar of the same steel and shape as yours.
The rig cannot be opened without releasing the force. Fyr sends it to ODIN, with a **spare specimen** of the same
batch, never loaded.

**Your role.** You are the scientist on shift. Maja gives you **3 hours of beam** for it. You plan the counts, measure,
and send Fyr the force of the rig.

**The score**, checked on Fyr's spare load cell:

- **100 points** if your force is within **1 kN** of the true one, **60** within 2 kN, **30** within 3 kN;
- with a force within 3 kN, **1 point for every 3 minutes of beam you did not use**.
""")
    P.code("M.kit.maja(\"We would like the force to ±1 kN, to recalibrate the rig. And we need the beam for our welded parts "
           "next week: the less you use, the better.\", \"Fyr\")")
    P.md(r"""
### 1. Plan, then measure

In **A**, share the beam between the three counts, and choose the regions where the edges will be fitted. **B** gives
what your plan will reach, before you spend anything: the error of the strain of each region, and the error of the
force. Try plans, and read B. Answer Q1 and Q2 with the bench, then **Measure**.
""")
    P.code("M.kit.game_bench(M)")
    P.code(r"""
q.choice("In B, shorten the **open beam** from 60 to 10 min, the other counts unchanged. What happens to the error of "
         "the force, and why?",
         ["It hardly changes: the same open beam divides both spectra, so its noise moves both edges alike and mostly "
          "cancels in the shift.",
          "It grows a lot: the open beam is a third of the measurement.",
          "It falls: less beam, less noise.",
          "The measurement becomes impossible without a long open beam."],
         answer=0,
         why={1: "Try it on B: compare the error of F before and after.",
              2: "Fewer neutrons never lower the noise.",
              3: "A short open beam still gives the transmission, only with more noise."},
         explanation="The strain is a difference: λ − λ₀. The open beam divides the spectrum of the spare specimen and "
                     "that of the rig alike, so a fluctuation of the open beam bends both transmissions the same way "
                     "and moves both edges together: it cancels in λ − λ₀. On the twin, its part of the variance of the "
                     "shift is about a twentieth of that of the two specimens counted as long. The beam goes to the "
                     "specimens.",
         hints=["Move the slider of the open beam and watch the error of the force in B."], title="Q1. The open beam")
q.choice("The ends are strained a third less than the middle. Why can adding them to the middle lower the error of the "
         "force?",
         ["Each region has its own neutrons: three independent measurements of the same force combine, "
          "1/σ² = Σ 1/σᵢ², and the ends, wider, collect more neutrons.",
          "It cannot: a smaller strain only adds noise.",
          "The ends carry a larger force.",
          "The ends are closer to the grips, so the force is known better there."],
         answer=0,
         why={1: "Look at B: the error of the force with the middle alone, then with the ends added.",
              2: "The same force crosses every section (module 1).",
              3: "The grips are outside the field of view; it is the measurement that matters."},
         explanation="Each region gives the force on its own: F = −ε E A / ν with its own section A. A smaller strain "
                     "is measured on a wider region (more neutrons) and multiplied by a larger A: the error of the "
                     "force from an end is only about a third larger than that of the middle. Independent measurements combine as "
                     "1/σ² = Σ 1/σᵢ²: three of them beat one.",
         hints=["Click the ends in A, and read the error of the force of each region in B."], title="Q2. The ends too")
""")
    P.md(r"""
### 2. The force

When the measurement is done, **C** gives the strain of each region. Compute the force of the **middle** yourself:
along the beam, $\varepsilon = -\nu\,\sigma / E$ with $\sigma = F / A$, so

$$F = -\frac{\varepsilon\,E\,A}{\nu}.$$

Then the bench computes the other regions and combines them; you send the force you trust.
""")
    P.code(r"""
q.choice("Fyr's spare specimen comes from **another batch** of steel, whose lattice parameter is 2 × 10⁻⁴ larger. "
         "What does it do to your force?",
         ["It shifts every strain by −2 × 10⁻⁴, so the force by a few kN, and the error bar does not show it.",
          "Nothing: the error bar includes it.",
          "It doubles the error bar.",
          "Nothing: the strain is a ratio, so the lattice parameter cancels."],
         answer=0,
         why={1: "The error bar comes from the counted neutrons only.",
              2: "Counting noise is not changed by the reference being another steel.",
              3: "It cancels only if both measurements are of the same steel."},
         explanation="ε = (λ − λ₀) / λ₀ assumes λ₀ is the edge of the same steel without load. With λ₀ 2 × 10⁻⁴ "
                     "too long, every ε comes out 2 × 10⁻⁴ too negative, and F = −ε E A / ν "
                     f"{2e-4 * 195e9 * 18.1e-6 / 0.29 / 1e3:.1f} kN too large in the middle: a **systematic** error, "
                     "invisible in the error bar. This is the d₀ problem of every strain measurement: the reference "
                     "must be the same material, measured the same way.",
         hints=["What does λ₀ stand for in ε = (λ − λ₀) / λ₀?"], title="Q3. Another steel")
""")
