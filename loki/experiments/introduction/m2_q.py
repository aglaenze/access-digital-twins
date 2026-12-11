"""Module 2 of the introduction to LoKI: the scattering vector Q (the picture now follows λ: her remark of
2026-12-03, "dans la partie 2 changer lambda ne change rien à la figure")."""


def make(P):
    P.md(r"""
## The scattering vector Q

The angle alone is not enough: a neutron of long wavelength $\lambda$ is deflected more than one of short wavelength
by the same object. Angle and wavelength are combined in one number, the **scattering vector**
$$Q = \frac{4\pi \sin\theta}{\lambda},$$
in Å⁻¹ (1 Å = 0.1 nm), where $2\theta$ is the angle of deflection. An object of size $d$ scatters mostly around
$$Q \approx \frac{2\pi}{d}.$$
All LoKI results are curves of the scattered intensity against $Q$, written $I(Q)$: **small $Q$ = large objects**.
""")
    P.figure("loki_q.png", "Left: the pixel hit by the neutron gives the angle 2θ. Right: the size that corresponds to "
             "each Q.")
    P.md(r"""
**Read the figure.** **Left**: the neutron leaves the sample at the angle $2\theta$ and lands at the distance $r$
from the beam axis; the pixel hit gives $r$, hence the angle. **Right**: for each $Q$ (horizontal), the size it
corresponds to, $d = 2\pi/Q$ (vertical): 50 nm objects at 0.013 Å⁻¹, 2 nm objects at 0.31 Å⁻¹.

**Try it** below: move the place where the neutron lands, its wavelength, and the distance of the detector. **Left
picture**: the path of the neutron, which depends only on where it lands. **Right picture**: the $Q$ that this same
pixel measures for every wavelength of LoKI's band (3 to 11.5 Å), the dot being the wavelength chosen. A long
wavelength gives a small $Q$: one pixel measures a whole range of $Q$ at once, one per wavelength (module 5 tells how
LoKI knows the wavelength of each neutron).
""")
    P.code(r"""
import intro_widgets as iw
iw.loki_q()
""")
    P.code(r"""
q.number("Around which Q do objects of 10 nm (100 Å) scatter? Use Q ≈ 2π / d.", value=0.063, tol=0.004, unit="Å⁻¹",
         mistakes=[(0.628, "you used d = 10 (nm): Q is in Å⁻¹, so d must be in Å (100 Å)"),
                   (0.01, "1/d; do not forget the factor 2π")],
         hints=["Q is in Å⁻¹: d must be in Å.", "Then divide 2π by d."],
         explanation="2π / 100 Å = 0.063 Å⁻¹. In one setting LoKI measures from about 0.006 to 1 Å⁻¹ (module 3): sizes "
                     "from about 110 nm down to below 1 nm.", title="Q1. From a size to Q")
q.choice("With the picture above: the neutron lands 10 cm from the axis on the detector at 5 m. You then move the "
         "detector to 10 m and look at the neutrons landing at the same 10 cm. What happens to Q?",
         ["Q is halved: the same place is seen under half the angle, so larger objects are measured.",
          "Q doubles: the neutron flew twice as far, so the same place now stands for smaller objects.",
          "Q does not change: it depends only on the sample.",
          "Q is divided by 4: the same place is seen under half the angle, and Q goes as the angle squared."],
         answer=0, why={1: "A detector twice as far sees the same 10 cm under half the angle: Q decreases.",
                        2: "Q of a pixel depends on where the pixel is: it changes with the distance.",
                        3: "For small angles Q is proportional to the angle, which is halved, not divided by 4."},
         explanation="For small angles 2θ ≈ r / distance: twice the distance, half the angle, half the Q. Moving the "
                     "detector away is how a SANS instrument reaches smaller Q, that is larger objects.",
         hints=["Try it with the buttons 5 m and 10 m."], title="Q2. Moving the detector")
""")
