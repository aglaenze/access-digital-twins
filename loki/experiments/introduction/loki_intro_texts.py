"""Texts of the introduction to LoKI used by its module page (m*.py) (the former one-page version,
loki/gen_intro_page.py, was deleted on 2026-12-04): one place for each explanation.

Numbers (checked 2026-12-03):
  * sphere curve P(QR) = [3 (sin x − x cos x) / x³]²: 0.82 at QR = 1, 0.43 at QR = 2, first zero at QR = 4.493; minima
    of R = 30 / 70 Å at 0.150 / 0.064 Å⁻¹; between QR = 2 and 20 it falls by 4.8 decades (on average as Q⁻⁴);
  * the nine banks (loki_mcstas.PANELS_OFFICIAL, visible pixels, gen_intro_figures.loki_bank_coverage): front 10.1-48.8°,
    middle 3.6-16.9°, rear at 5 m 0.44-7.7°, rear at 10 m 0.22-5.3°;
  * the beam (recorded beams of the twin, beam_at_sample): 99 % within ±4.9 mm on the sample (aperture 1 cm, 5 mm
    before it); direct beam on the rear bank (99 %) at 5 m: ±34 / ±18 / ±13 mm (collimation 3 / 5 / 8 m), at 10 m:
    ±63 / ±32 / ±21 mm; 30 % of the 3 m beam outside the beam stop (±35 mm) at 10 m;
  * time of flight: (11.5 − 3) Å × 28.52 m / 3956 = 61 ms (rear bank at 5 m), × 33.52 m = 72 ms (10 m);
    (10 − 3) × 33.52 / 3956 = 59 ms;
  * event example (gen_intro_figures.loki_event_example): 30 cm off axis at 5 m, 50.0 ms: 2θ = 3.43°, path 28.53 m,
    v = 571 m/s, λ = 6.93 Å, Q = 0.0543 Å⁻¹; at 75 ms: λ = 10.40 Å.
"""

SIZE_CURVE = r"""
**Read the figure.** **Left**: the sample, billions of silica spheres in heavy water. **Middle**: the neutrons that
go straight on, and a few deflected by a small angle $2\theta$ toward the detector. **Right**: what LoKI measures, the
scattered intensity $I(Q)$ of spheres of radius 3 nm (green) and 7 nm (orange), on logarithmic scales. ($Q$ is the
angle of deflection corrected for the wavelength: part 2. For now, read it as "the angle".)

**Why the curve has this shape.** Every small piece of a sphere sends out a scattered wave. At a detector point the
waves of all the pieces add up, and their sum depends on how much they are out of step:
- **at the smallest $Q$** (the far left), the waves from the two sides of a sphere are still in step: they add up
  fully. The curve is flat, at its highest value;
- **as $Q$ grows**, the waves from different parts of the sphere get out of step and partly cancel: the curve falls.
  It has lost more than half of its height when $Q \times R \approx 2$;
- **at $Q \times R = 4.49$** the waves from the whole sphere cancel exactly: the deep dip (dotted line). Past it they
  cancel again and again, a little less each time: smaller dips;
- **overall the curve falls steeply**, about as $1/Q^4$: ten times larger $Q$, ten thousand times less intensity.

**Why the orange curve is on the left.** All these steps happen at the same value of $Q \times R$. Spheres 7/3 = 2.3
times larger do everything at a $Q$ 2.3 times smaller: dip at 4.49 / 70 Å = 0.064 Å⁻¹ instead of
4.49 / 30 Å = 0.150 Å⁻¹. The **position** of the curve tells the size. (Both curves are scaled to 1 at the left, to
compare their shapes; in a real measurement larger spheres scatter more.)
"""

BANKS = r"""
**Nine detector banks** catch the scattered neutrons. They are arranged as a **funnel** around the beam: the banks
close to the sample leave a hole in the middle, and through it the neutrons deflected by smaller angles fly on to the
banks behind (figure below, from the official McStas model of LoKI).
- **(a) Seen from the sample**, looking along the beam: the angle of each bank to the left or right of the beam
  (horizontal axis) and above or below it (vertical axis). The **four front banks** (blue: top, bottom, left, right)
  are 1.3 to 1.75 m from the sample and tilted to face it: they cover the large angles, 10° to 49°.
- **(b) The center, zoomed**: in the hole of the front banks, the **four middle banks** (orange) at 3 m cover 3.6° to
  17°. In their hole, the **rear bank** (green), 1 m × 1.6 m, on a carriage 5 or 10 m behind the sample, covers the
  smallest angles: 0.4° to 7.7° at 5 m. Where a closer bank is in front of it, it hides the rear bank. The black square
  is the **beam stop**, a 7 cm absorber in front of the rear bank: it takes the neutrons that went straight on.
- **(c) Seen from the side, to scale**: the top and bottom banks of each group are the thick strokes; the left and
  right ones (dashed) are beside the beam. The rear bank moves from 5 m (dark green) to 10 m (light green).
- **(d) What each bank covers**: the range of angles (bars) and of $Q$ (numbers, with the shortest and longest
  wavelengths of part 5). The ranges overlap: one measurement covers $Q$ from 0.004 to 1.7 Å⁻¹, a factor 400 in
  size. These are the limits of the geometry: in a measured curve the first useful points of the rear bank come a
  little higher (0.0057 Å⁻¹ at 5 m, 0.0032 Å⁻¹ at 10 m in the twin), because few neutrons of the longest wavelengths
  reach the edge of the beam stop.
"""

BEAM_SIZE = r"""
**How big is the beam on the sample?** **1 cm × 1 cm.** The last aperture of the collimation, a square opening of
1 cm just 5 mm before the sample, cuts the beam to that size. Figure (a) shows the beam recorded by the twin at the
sample: 99 % of the neutrons are within ±4.9 mm of the center. In the twin the sample is 2 cm × 2 cm, larger than the
beam: every neutron of the beam crosses the sample. (A real cell is a few cm wide; a sample smaller than the beam
would let neutrons pass beside it, and the transmission and the absolute intensity would be wrong.)

**The beam widens on its way to the detector**, because its neutrons are not exactly parallel (the divergence, above).
Figure (b): the direct beam on the rear bank at 5 m. 99 % of it is within ±34 mm with the 3 m collimation (blue),
±18 mm with 5 m (orange), ±13 mm with 8 m (green): the more parallel the beam, the narrower the spot. The beam stop,
7 cm wide (±35 mm, gray), covers all three. Figure (c): at 10 m the beam of the 3 m collimation is ±63 mm wide, and
30 % of it would hit the detector beside the beam stop. The 8 m collimation (±21 mm) fits: one more reason why the
rear bank at 10 m goes with the 8 m collimation (part 5 gives the other).

**The size of the beam also blurs the angle.** A pixel of the rear bank at 5 m receives neutrons scattered from
points of the sample up to 1 cm apart: their angles differ by up to 1 cm / 5 m = 0.11° (0.03° rms). This is smaller
than the divergence of the beam (0.05° to 0.17° rms): the divergence sets the sharpness of LoKI. A smaller aperture
would sharpen it a little more, with fewer neutrons.
"""

DETECTION = r"""
A neutron has no electric charge: it is detected by what it does when it is absorbed. LoKI's detectors are **straw
tubes** (figure below).
- **(a) A tube** (2.54 cm across) holds **7 straws**: thin tubes coated inside with **boron-10** (purple), filled with
  gas, with a wire along their axis (black dot). A neutron absorbed by a boron-10 nucleus breaks it into two charged
  particles, an alpha particle and a lithium-7 nucleus, that fly apart in opposite directions. One goes into the
  wall; the other crosses the gas and tears electrons from its atoms (orange). These electrons drift to the wire: an
  electric pulse. **Which straw** gave the pulse is one coordinate of the neutron.
- **(b) Where along the straw**: the pulse flows to both ends of the wire. The wire resists the current, so the end
  closer to the neutron receives more of the charge. In the example, end B receives 70 % of it: the neutron hit the
  straw 70 cm from end A, on a straw of 1 m. This is the second coordinate.
- **(c) One event**, worked out: a neutron lands on the rear bank (5 m), 30 cm above the beam axis, 50.0 ms after the
  pulse. The pixel gives the angle: tan 2θ = 0.30 / 5, so 2θ = 3.43°. The time gives the speed, hence the wavelength:
  v = L / t = 28.53 m / 50.0 ms = 571 m/s, so λ = 3956 / v = 3956 / 571 = 6.93 Å (part 5). Both give Q = 4π sin θ / λ = 0.0543 Å⁻¹:
  objects of about 12 nm.

In the twin a **pixel** is about **4 mm × 4 mm** (4.1 mm across the straws, 4 mm along them), and each bank has 4
layers of tubes, offset from one another. Each detected neutron is an **event**: its pixel and its arrival time.

Two more pieces complete the detection:
- the **beam stop**, 7 cm × 7 cm, just in front of the rear bank, takes the direct beam (part 4, figure (b)): far too
  intense for the detector, and it carries no scattering. Its edge sets the smallest angle measured;
- two **beam monitors** count a small share (1 in 1000) of the beam: **m1**, 8.4 m before the sample, the neutrons
  sent; **m3**, 0.2 m after the sample, in the direct beam, those that went through: the **transmission**. They give
  $I(Q)$ in absolute units.

The pixel size is set by the detectors as built: you do not choose it. What you choose is **where** the rear bank is:
the same 4 mm seen from 10 m is half the angle it is from 5 m, so a finer step in $Q$ and smaller $Q$ reached.
*Limits of the twin*: every neutron that reaches a straw is counted (the real straws do not detect all of them); the
position along a straw is simply cut in 4 mm pixels; a file keeps a random share of the events (written in the file),
the same for the detectors and the monitors, so that it stays small: $I(Q)$ is unchanged, only its noise.
"""

Q6 = r"""
q.choice("With the rear bank at 5 m (28.5 m from the source), the band 3 to 11.5 Å of one pulse arrives over 61 ms, "
         "less than the 71.4 ms between two pulses. Tomas moves the rear bank from 5 m to 10 m behind the sample and "
         "keeps the same band. What happens?",
         ["The spread of the arrival times grows to about 72 ms, more than the 71.4 ms between pulses: the band must "
          "be made narrower.",
          "The spread doubles, to about 122 ms, because the detector is twice as far: the band must be cut to half "
          "its width.",
          "Nothing changes: the choppers fix the arrival times.",
          "The neutrons slow down on the longer path, so the whole band moves to longer wavelengths and arrives "
          "later."],
         answer=0,
         why={1: "Twice as far from the sample, yes, but the flight starts at the source: 28.5 m becomes 33.5 m, only "
                 "18 % longer.",
              2: "The choppers choose which wavelengths pass. How long each one takes to arrive still grows with the "
                 "distance.",
              3: "A neutron keeps its speed in flight: its wavelength does not change between the source and the "
                 "detector."},
         hints=["The time of flight is counted from the source, not from the sample.",
                "Arrival time = distance × λ / 3956. How does the difference between 3 Å and 11.5 Å change when the "
                "distance goes from 28.5 m to 33.5 m?"],
         explanation="The flight from the source grows from 28.5 to 33.5 m, so the spread of the arrival times grows "
                     "in the same proportion: Δt = (λ_max − λ_min) × L / 3956 = (11.5 − 3) Å × 33.5 m / 3956 = 72 ms, more than the 71.4 ms between pulses (and the pulse itself "
                     "lasts 2.86 ms more). A neutron arriving 80 ms after a pulse could then be a slow one of that "
                     "pulse or a fast one of the next: LoKI would give it the wrong wavelength, hence the wrong Q. "
                     "This is why the twin, like LoKI, uses the narrower band 3 to 10 Å (8 m collimation) with the "
                     "rear bank at 10 m: Δt = (10 − 3) × 33.5 / 3956 = 59 ms. The figure below shows both cases.",
         title="Q6. Moving the rear bank to 10 m")
"""
