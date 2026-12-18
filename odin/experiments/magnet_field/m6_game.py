"""The game of the magnetic field: "The current of the coil". The display of the power supply of the workshop's coil
broke; 20 minutes of beam shared between elements of the matrix and exposures (the fast twin, calibrated on the
twin's counts: gen_calib.py); the student matches the model to the points, computes the current and sends it. Score:
how close, and the beam left. Questions: which elements, the current, past π."""


def make(P):
    P.md(r"""
## The current of the coil

The coil goes on ODIN tonight. Last night the display of its power supply broke: the knob was turned, and nobody knows
the current any more. The workshop cannot open the supply before the coil is installed. A Hall probe would not fit
inside. But the field of a coil is proportional to its current, and your neutrons read the field.

**Your role.** You are the scientist on shift. Maja gives you **20 minutes of beam**. You choose which elements of the
matrix to measure at the center of the coil, and for how long; you find the field, and send the workshop the current.

**The score**, checked on the supply once it is opened:

- **100 points** if your current is within **0.01 A** of the true one, **60** within 0.03 A, **30** within 0.06 A;
- with a current within 0.06 A, **1 point for every minute of beam you did not use**.
""")
    P.code("M.kit.maja(\"We wind our coils for 0.2 to 1.5 A. We need the current to ±0.01 A to set the guide fields of the "
           "polarized setup. And keep some beam for the users: they start at midnight.\", \"Workshop\")")
    P.code(r"""
M.kit.defs([
    ("I", "I = 0.6 A × ∫B dl / ∫B dl₀.₆", "the current in the coil; ∫B dl₀.₆ the field integral at 0.6 A (bench, C)",
     "A", "∫B dl twice as large: 1.2 A"),
    ("P_yy, P_zz", "cos φ (field along x)", "the diagonal elements that turn", "none", "φ = 1 rad: 0.54"),
    ("P_yz, P_zy", "−sin φ, +sin φ", "the elements that tell the sense of the turn", "none", "φ = 1 rad: −0.84, +0.84"),
])
""")
    P.md(r"""
### 1. Plan, measure, match

In **B**, choose an element and an exposure, and measure: the points appear in **A**. Move **∫B dl** of the model
(under A) until its curves pass through all your points. A few seconds per image already give points: try short exposures first.
""")
    P.code("M.kit.game_bench(M)")
    P.code(r"""
q.choice("Suppose you measured only P_yy, and the model with ∫B dl = 4 µT·m and the one with a field far larger both pass near "
         "your points at the long wavelengths. Which element lifts the doubt best?",
         ["P_yz: it is −sin φ, whose sign and slope tell φ from 2π − φ, where cos φ is the same.",
          "P_zz: it is the same as P_yy, so it doubles the counts.",
          "P_yy again, for longer: more counts always settle it.",
          "None: the matrix cannot tell two fields apart."],
         answer=0,
         why={1: "P_zz is cos φ too (almost: the axis is tilted by 9°): it has the same doubt.",
              2: "cos φ = cos(2π − φ) exactly: no count, however long, tells them apart at one wavelength.",
              3: "Try P_yz in the bench: the two models no longer agree."},
         explanation="P_yy = cos φ is even: φ and 2π − φ, or φ and −φ, give the same value. P_yz = −sin φ changes "
                     "sign at φ = π: past it, a model with the wrong field goes the wrong way. Over the whole range of "
                     "wavelengths the curve of P_yy alone also settles it, if the points are good enough.",
         hints=["Write cos φ and sin φ for φ = 2 and for φ = 2π − 2."],
         title="Q1. Which element")
def _J():
    v = ((M._state().get("game") or {}).get("bench") or {}).get("J")
    return float("nan") if v is None else float(v)
_J06 = M.kit.calib()["J_center_vec"]
import math
_fb = M._state().get("field_bench") or {}
_J06 = float(_fb["J"]) if (M.kit.coil(M) and _fb.get("near") and _fb.get("J")) else math.sqrt(sum(v * v for v in _J06))
q.numbers(f"When your model passes through your points: write its ∫B dl, then the current I = 0.6 A × ∫B dl / "
          f"{_J06:.2f} µT·m (the field integral at the center at 0.6 A). Then type I in C and send it.",
          [dict(label="∫B dl", value=5.6, f=lambda xs: _J(), tol=0.02, unit="µT·m", sig=3,
                hint="the value of the slider under A"),
           dict(label="I", value=0.6, f=lambda xs: 0.6 * xs[0] / _J06, tol=0.002, unit="A", sig=3,
                hint=f"I = 0.6 A × ∫B dl / {_J06:.2f} µT·m")],
          hints=["The field of a coil is proportional to its current: ∫B dl / ∫B dl₀.₆ = I / 0.6 A."],
          explanation=lambda: f"I = 0.6 A × {_J():.2f} / {_J06:.2f} = {0.6 * _J() / _J06:.3f} A.",
          title="Q2. The current")
q.choice("A strong current turns the spins past π at the long wavelengths. What does P_yy do there?",
         ["It goes down to −1 at φ = π, then climbs back: a smaller field would fit the long wavelengths as well, so the "
          "short ones and P_yz must settle it.",
          "It stays at −1.",
          "It oscillates too fast to be measured.",
          "It goes back to +1 at once: the spin is reset."],
         answer=0,
         why={1: "cos φ passes −1 at π and rises again.",
              2: "φ grows by c λ ∫B dl per Å: a few radians over the range, not hundreds.",
              3: "The spin keeps turning: cos φ rises smoothly toward +1 at 2π."},
         explanation="P_yy = cos φ falls to −1 at φ = π, then rises: the curve has a minimum, and past it two fields "
                     "fit the same points. The whole curve, from the short wavelengths, and P_yz lift the doubt.",
         hints=["Plot cos φ for φ from 0 to 2π in your head: where is its minimum?"],
         title="Q3. Past π")
""")
