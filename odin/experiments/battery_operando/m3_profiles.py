"""Module 3 of the battery: "Where does the lithium go?". On the student's film (kit.movie_bench): the reference (open
beam or pristine cell), a guess, the film with the cycler and two probes, the whole cycle at once. The student reads
the probes at the times of his own film and computes the ratio far / near himself."""


def make(P):
    P.md(r"""
## 1. The reference, and your guess

Each image of your film is a transmission $T(y, t)$ for every row $y$ of the camera, averaged over the middle of the
cell along the layers. To see the lithium, it is divided by a reference.
""")
    P.code(r"""
M.kit.symbols([
    ("y", "—", "the depth in the cell, counted from the separator, upward", "mm",
     "y = 0: the face of the electrode on the separator; y = 0.40 mm: its face on the steel collector"),
    ("T(y, t)", "T = (S − D) / (O − D)", "the transmission of the row y at the time t of the cycle (S: the image of the "
     "cell, O: the open beam, D: the dark)", "no unit", "T = 0.18 in the electrode at 0 h"),
    ("Δμ(y, t)", "Δμ = −ln( T(y, t) / T(y, 0) ) / L", "the change of attenuation of the row y since 0 h: the lithium that "
     "came in (L = 1.6 cm)", "cm⁻¹", "T(y, t) = 0.09, T(y, 0) = 0.18: Δμ = −ln(0.5) / 1.6 = 0.43 cm⁻¹"),
    ("t", "—", "the time since the start of the cycle", "h", "t = 30 h: the end of the lithiation"),
])
M.kit.maja("Your film, at last. Choose the reference first, then tell me where you think the lithium goes in first.")
""")
    P.code("M.kit.movie_bench(M)")
    P.code(r"""
q.choice("With the **open beam** as reference, the profile of the pristine cell (0 h) is already high in the electrode "
         "(about 1 cm⁻¹), before any lithium came in. What does it hold?",
         ["Everything on the path of the beam: the graphite, the electrolyte in its pores, the PTFE and the aluminum of "
          "the casing. The pristine cell divides all of it out.",
          "The lithium already in the graphite when the cell was built.",
          "The noise of the camera.",
          "The dark of the camera, which the open beam does not remove."],
         answer=0,
         why={1: "The graphite starts empty: x = 0 at 0 h.", 2: "The noise is a few thousandths of cm⁻¹ (the line under the film).",
              3: "The dark is subtracted from every image, open beam included."},
         explanation="μ = −ln(T)/L counts everything the beam crosses; dividing by the pristine cell, −ln(T(t)/T(0))/L, keeps "
                     "only what changed since 0 h.",
         hints=["Which materials does the beam cross in the electrode rows, besides lithium?"], title="Q1. The reference")
""")
    P.md(r"""
## 2. Play the film

Below the image, the cycler: the current it drives (positive while it pushes lithium into the graphite, negative while
it pulls it back) and the charge that went in. The two probes average the Δμ of the rows near the separator
(0.03 to 0.12 mm) and near the steel collector (0.28 to 0.37 mm).
""")
    P.code(r"""
import math
_k = M.kit
_te = min(_k.series_x(M)["t"], key=lambda t: abs(t - 7.5))         # an image of your film early in the lithiation
_nr, _fr = _k.mine(M, "near", _te), _k.mine(M, "far", _te)
q.numbers(f"Early in the lithiation: in your film at **{_te:g} h**, read Δμ in the two probes (the line under the film), "
          "then compute how much the far side holds compared with the near side.",
          [dict(label="Δμ near the separator", value=_nr, tol=0.01, unit="cm⁻¹", sig=3, hint="The line under the film, at this time."),
           dict(label="Δμ near the collector", value=_fr, tol=0.01, unit="cm⁻¹", sig=3, hint="The same line."),
           dict(label="far / near", value=_fr / _nr, f=lambda xs: xs[1] / xs[0], tol=0.03, sig=2,
                hint="The ratio of your two values: Δμ near the collector divided by Δμ near the separator.")],
          explanation=f"At {_te:g} h: near {_nr:.3f}, far {_fr:.3f} cm⁻¹, far / near = {_fr / _nr:.2f}: the lithium enters "
                      "from the separator side, where the ions arrive.",
          title="Q2. Where first")
""")
    P.code(r"""
_k = M.kit
_tl = _k.lith_time(M)
_nr, _fr = _k.mine(M, "near", _tl), _k.mine(M, "far", _tl)
q.numbers(f"At the end of the lithiation: in your film at **{_tl:g} h**, the same two probes and their ratio.",
          [dict(label="Δμ near the separator", value=_nr, tol=0.01, unit="cm⁻¹", sig=3, hint="The line under the film, at this time."),
           dict(label="Δμ near the collector", value=_fr, tol=0.01, unit="cm⁻¹", sig=3, hint="The same line."),
           dict(label="far / near", value=_fr / _nr, f=lambda xs: xs[1] / xs[0], tol=0.03, sig=2,
                hint="Δμ near the collector divided by Δμ near the separator.")],
          explanation=f"At {_tl:g} h: near {_nr:.3f}, far {_fr:.3f} cm⁻¹, far / near = {_fr / _nr:.2f}.",
          title="Q3. The end of the lithiation")
""")
    P.code(r"""
_k = M.kit
_te = min(_k.series_x(M)["t"], key=lambda t: abs(t - 7.5))
_tl = _k.lith_time(M)
_r1 = _k.mine(M, "far", _te) / _k.mine(M, "near", _te)
_r2 = _k.mine(M, "far", _tl) / _k.mine(M, "near", _tl)
q.choice("Which sentence describes **your** film for Fyr?",
         [f"The lithium enters from the separator side (far / near = {_r1:.2f} at {_te:g} h), and at this slow rate it "
          f"reaches the far side: far / near = {_r2:.2f} at {_tl:g} h.",
          f"The lithium enters from the collector side (far / near = {1 / _r1:.2f} at {_te:g} h), and fills the "
          f"separator side last.",
          f"The lithium stays near the separator to the end: far / near = {_r1:.2f} at {_tl:g} h.",
          f"The lithium spreads evenly from the start: far / near = 1.00 at {_te:g} h."],
         answer=0,
         why={1: "Your Q2: which side is higher early on?", 2: "Check the time: your Q3 is at the end of the lithiation.",
              3: "Your Q2 ratio is not 1."},
         explanation="Your Q2 and Q3. Strobl et al. saw the same: a gradient from the separator that fades at C/35.",
         hints=["Put your ratios of Q2 and Q3 side by side."], title="Q4. Where it goes")
q.choice("In the whole cycle at once (4), after the delithiation, where does the lithium that stays sit?",
         ["Mostly near the separator: where the lithium entered first and where the protective film (SEI) grew most.",
          "Evenly through the depth.",
          "Near the steel collector: the lithium that arrived last is trapped there.",
          "Nowhere: the electrode is back to its pristine state."],
         answer=0,
         why={1: "Compare the colors of the last columns near y = 0 and near y = 0.4 mm.",
              2: "Look at the last columns: which side is lighter?", 3: "The last columns are not dark."},
         explanation="The losses are larger at the separator side, as Strobl et al. found: more SEI where the lithium "
                     "came in first.",
         hints=["The last columns of the map of 4: compare the bottom and the top of the electrode."],
         title="Q5. Where it stays")
""")
