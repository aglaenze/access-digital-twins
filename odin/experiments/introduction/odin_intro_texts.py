"""Texts of the introduction to ODIN used by its module page (m*.py) (the former one-page version,
odin/gen_intro_page.py, was deleted on 2026-12-04): one place for each explanation (2026-12-04, as
loki_intro_texts.py for LoKI).

SECTIONS: one per part of the page, (module id, number, heading, blocks); a block is ("md", text), ("fig", file,
caption) or ("code", source). In the titles of the questions "Q#" is numbered when the page is written (from 1 in each
module). In a module page, "part N" reads "module N" (part N is module N).

Numbers (checked 2026-12-04):
  * contrast (gen_intro_figures.CONTRAST): 1 cm of iron lets through 5.3 % of 100 keV X-rays and 30 % of 1.8 Å
    neutrons; 1 cm of water 84 % and 2.7 %;
  * 60.55 m / (3956 / 6 m/s) = 91.8 ms; 1000 ms / 14 = 71.4 ms;
  * the beam on the sample (recorded runs of the twin, natural mode, 30 mm pinhole, diffuser in, monitor beam_psd 1 cm
    before the sample; gen_intro_figures.odin_beam_size): at position 1 half of its central brightness at −14.1 /
    +12.9 cm horizontally and ±11.1 cm vertically; 0.91-0.98 of it at ±5 cm, 0.88 in the corners of the 10 cm field;
    at position 2 more than half everywhere within ±14.5 cm (the edge of the monitor); the 10 mm and 30 mm pinholes give
    beams of the same width;
  * L/D: 10 500 mm / 30 mm = 14 000 mm / 40 mm = 350;
  * natural mode Δλ = 3956 × 0.00286 / 60.55 = 0.187 Å: 9.3 % at 2 Å, 4.7 % at 4 Å, 2.3 % at 8 Å.
"""
import re

SECTIONS = []


def section(mid, number, heading, *blocks):
    SECTIONS.append((mid, number, heading, list(blocks)))


IW = "import intro_widgets as iw\n"

# ------------------------------------------------------------------------------------------------------------- 1
section("m1_contrast", 1, "A picture made with neutrons", ("md", r"""
In a **radiograph**, a beam crosses an object and a camera behind it records what comes through: the parts that stop
more of the beam look darker. X-rays are stopped by electrons, so heavy elements (metals) stop them most. Neutrons
are stopped by atomic nuclei, and the rule is different: **hydrogen and lithium stop neutrons strongly, while many
metals (aluminum, iron, lead) let most of them through**. A neutron picture therefore shows water inside a metal pipe,
the lithium moving in a battery, or the glue in a turbine blade.

The fraction of the beam that comes through is the **transmission** $T$, between 0 (everything stopped) and 1
(nothing stopped). For a material of thickness $x$ it is $T = e^{-\Sigma x}$, where $\Sigma$, the **attenuation
coefficient**, says how strongly the material stops the beam.
"""), ("fig", "contrast_xray_neutron.png", "How strongly six materials stop X-rays (100 keV, gray) and neutrons "
       "(1.8 Å, green): the attenuation coefficient Σ, and what 1 cm of each lets through."), ("md", r"""
**Read the figure.** Each material has two bars: gray for X-rays, green for neutrons. The longer the bar, the more
the material stops the beam; the scale is logarithmic (each tick ten times more). The text at the end of each bar
gives what 1 cm of the material lets through, $e^{-\Sigma \times 1\,\text{cm}}$.
- **Gray bars**: they grow from top to bottom, with the number of electrons of the atoms: water and aluminum are
  almost transparent, 1 cm of iron lets 5 % through, lead stops everything.
- **Green bars**: no such order. **Water stops neutrons more than any of the metals** (because of its hydrogen),
  and lead, the best shield against X-rays, is the most transparent of all to neutrons.
- So the two pictures of the same object are almost opposite: what is dark for one is often bright for the other.
"""), ("md", r"""
**Try it.** Choose a material and a thickness: the two pictures of the slab, and where they sit on $T = e^{-\Sigma x}$.
"""), ("code", IW + "iw.odin_contrast()"), ("code", r"""
q.choice("You want to see where the water is inside a running fuel cell with steel plates. Which beam do you choose, "
         "and why?",
         ["Neutrons: they cross the steel and are stopped by the hydrogen of the water.",
          "X-rays: they are stopped by the hydrogen of the water.",
          "Either: both give the same picture.",
          "Neutrons: they are stopped by the steel, which outlines the cell."],
         answer=0, why={1: "X-rays are stopped by electrons: the steel stops them far more than the water, which stays "
                           "invisible behind it.",
                        2: "The two beams are stopped by different things (electrons for X-rays, nuclei for neutrons): "
                           "the pictures differ.",
                        3: "Steel lets most neutrons through; it is the hydrogen that stops them."},
         explanation="Neutrons see light elements such as hydrogen through centimeters of metal: the classic use of "
                     "neutron imaging.", hints=["Which element stops neutrons strongly?"], title="Q#. Neutrons or X-rays?")
q.choice("With the figure: a layer of water 1 cm thick sits behind 1 cm of iron. How much does the water change what "
         "reaches the camera, with each beam?",
         ["X-rays: the water removes 16 % of a beam already cut to 5 %. Neutrons: it removes 97 % of what the iron "
          "lets through.",
          "X-rays: the water stands out more, because it is much lighter than the iron around it and contrasts with it.",
          "Both the same: the water is 1 cm thick in both cases, so it removes the same share of each beam.",
          "Neither: 1 cm of iron stops both beams completely."],
         answer=0, why={1: "Light means few electrons: water hardly stops X-rays (84 % of them cross 1 cm).",
                        2: "The thickness is the same, but the attenuation coefficients are not: read the two bars of water.",
                        3: "Read the bars of iron: 1 cm lets 5 % of the X-rays through, and 30 % of the neutrons."},
         explanation="The transmissions multiply. X-rays: 5 % (iron) × 84 % (water) = 4.5 % instead of 5 %, a change "
                     "hidden in the noise. Neutrons: 30 % × 2.7 % = 0.8 % instead of 30 %: the water is black behind a "
                     "gray iron. That is why ODIN is built: to see hydrogen, lithium or water inside metal.",
         hints=["Read, on the figure, what 1 cm of iron and 1 cm of water let through, for each beam.",
                "Behind both, the transmissions multiply: compare with the iron alone."],
         title="Q#. Water behind iron")
"""))

# ------------------------------------------------------------------------------------------------------------- 2
section("m2_beamline", 2, "ODIN, from the source to the camera", ("md", r"""
ESS makes neutrons in **pulses**: 14 times per second, for 2.86 ms, protons hit a tungsten target, and a
**moderator** (cold hydrogen and water) slows the neutrons down. ODIN is about 65 m long:
"""), ("fig", "odin_beamline.png", "Top: ODIN from the source to the camera, with its two measuring positions. Bottom: "
       "the chopper section enlarged, every chopper with its distance from the source and its speed (turns per "
       "second). Distances and speeds of the official McStas model of ODIN."), ("md", r"""
**Read the figure.** **Top**, the whole instrument along the beam, from the left: the source (brown), the guide
(beige band) with the choppers on it, the pinhole at 50 m (black blades), then the two places where the sample (gray)
and the camera (green) can stand, 10.5 m and 14 m after the pinhole. **Bottom**, the 7 to 33 m stretch enlarged: each
colored bar is a chopper disc, with its distance and its speed; the colors say what it is for (legend).

- the **choppers** (rotating discs with openings, between 7 and 33 m) let neutrons pass only at chosen times. There
  are four kinds, explained in part 5: two **WFM** choppers, five **frame-overlap** choppers (FO), two **band-pass**
  choppers (BP) and one **T0** chopper;
- the **neutron guide** (a tube of mirrors) carries the beam over 49 m without losing it;
- the **pinhole**, at 50 m, is an opening of 10 to 40 mm made by movable blades: seen from the sample, it is the
  source of the beam (part 3);
- the **sample** sits on a stage that moves and turns it, at one of **two measuring positions**: 60.5 m (position 1)
  or 64 m (position 2), that is $L$ = 10.5 m or 14 m after the pinhole (part 3);
- the **camera** just behind the sample records each neutron: where it arrived (which pixel) and when (part 4). Its
  lens sets the field of view, from **2 cm × 2 cm** (fine pixels) to about **30 cm × 30 cm** (part 6).

### ODIN in 3D

The same instrument in 3D, built from its official McStas model: every guide element with its real shape (elliptic
in places), every chopper disc with its slits. **Turn it** with the mouse, zoom with the wheel, **click a part** to read
what it does; the buttons fly to a part, *shortened ÷4* squeezes the 65 m to see it all at once. The colored dots are
neutrons of each pulse, flying at the true speed of their wavelength, slowed down 100 times: watch the fast ones
(violet) leave the slow ones (red) behind, and one pulse in two stopped at 8.4 m by the band-pass chopper (part 5).
The dots show the timing and the paths; they are drawn, not simulated (the twin's simulation is what the exercises use).
"""), ("code", IW + "iw.beamline_3d('odin')"), ("code", r"""
q.choice("ESS sends 14 pulses per second. A slow neutron of 6 Å needs 92 ms to fly from the source to the camera. "
         "When it arrives, where is the next pulse?",
         ["It left 20 ms earlier: pulses leave every 71.4 ms, so the fast neutrons of the next pulse may arrive with "
          "this one.",
          "It has not left yet: the next pulse leaves only when the last neutron of this one has reached the camera.",
          "It leaves exactly when this neutron arrives: the pulses are timed on the camera, not on the source.",
          "There is no next pulse: ESS sends one pulse per measurement."],
         answer=0, why={1: "The source does not wait: the protons hit the target 14 times per second, whatever the neutrons "
                           "in flight do.",
                        2: "The timing is set by the accelerator (14 per second), not by the camera.",
                        3: "ESS sends 14 pulses per second, all the time: a measurement of a minute uses 840 of them."},
         explanation="Between two pulses there are 1000 ms / 14 = 71.4 ms. A neutron slower than about 5 Å is still "
                     "flying when the next pulse leaves: at the camera, slow neutrons of one pulse and fast neutrons of "
                     "the next could arrive at the same time. Keep the 71.4 ms in mind: part 5 shows how ODIN avoids "
                     "this mix.", hints=["How much time is there between two pulses?",
                                         "Compare it with the 92 ms of the flight."],
         title="Q#. The next pulse")
"""), ("md", r"""
### How large is the beam on the sample?

The pinhole is only 10 to 40 mm wide, but the beam that reaches the sample is much larger: the neutrons come out of the
guide in directions spread over about a degree (the mirrors reflect them at small angles), and over the 10.5 m from
the pinhole to the sample they spread apart. The figure shows the beam on the sample in the twin, measured 1 cm before
it (natural mode, 30 mm pinhole).
"""), ("fig", "odin_beam_size.png", "The beam on the sample, in the twin (official McStas model; natural mode, 30 mm "
       "pinhole, diffuser in). (a) Seen along the beam at position 1, with the two fields of the camera. (b), (c) "
       "Across the beam, horizontally and vertically, at the two positions; 1 = the center."), ("md", r"""
**Read the figure.** **(a)**: the beam seen along its axis at position 1, darker green = more neutrons per cm². It
fills almost the whole 30 cm × 30 cm square, brightest in the middle. The dashed square is the full field of the
camera (10 cm), the small red square the 14 mm field of the zoom lens used in the exercises. **(b)** and **(c)**: the
number of neutrons per cm² along a line through the center, horizontally and vertically, 1 being the center: green at
position 1, orange at position 2. The gray band is the full field, the red band the zoom field; the dotted line marks
half of the center.

- **The beam is about 27 cm wide and 22 cm high** at position 1 (where it has half of its central brightness). At
  position 2, 3.5 m further, it has spread more: still more than half of the center at the edge of the picture (±15 cm).
- **Across the 10 cm full field it is even to about 10 %** (12 % in the corners); across the 14 mm zoom field it is
  flat. Whatever is left is removed when the picture of the sample is divided by the **open beam** (the same picture
  without the sample).
- **The pinhole sets the sharpness, not the size of the beam**: the 10 mm pinhole gives a beam just as wide (fainter).
- **What this means for a measurement**: every sample of the exercises (at most 2 cm) is lit whole and evenly; what
  limits what you see at once is the **field of the camera** (part 6), not the beam. The beam also lights the sample
  holder and whatever stands next to the sample: it all becomes slightly radioactive, and the safety staff checks the
  sample before you take it home.
"""), ("code", r"""
q.choice("A client brings a steel plate 6 cm wide and wants one picture of all of it, with the full-field lens "
         "(10 cm) at position 1. Is the plate evenly lit?",
         ["Nearly: the beam is about 27 cm wide and varies by 10 % at most across the 10 cm field.",
          "No: the beam is only as wide as the pinhole, 30 mm, so the plate is lit in its middle only.",
          "No: only the 14 mm zoom field is lit.",
          "Yes, perfectly: a pinhole always gives a perfectly even beam, whatever the field."],
         answer=0, why={1: "The pinhole is 10.5 m upstream: the neutrons that pass it spread apart, and the beam is about "
                           "27 cm wide on the sample (figure (a)).",
                        2: "The zoom lens chooses what the camera films; the beam lights much more (figure (a)).",
                        3: "Look at the green curves of (b) and (c): the beam is brightest in the middle."},
         explanation="Within ±5 cm of the center the beam keeps 88 to 98 % of its central brightness. The rest of the "
                     "unevenness is the same in the picture of the sample and in the open beam, so dividing by the "
                     "open beam removes it in the transmission.", hints=["Read the green curves of (b) and (c) between −5 and +5 cm."],
         title="Q#. A large plate")
"""))

# ------------------------------------------------------------------------------------------------------------- 3
section("m3_pinhole", 3, "The pinhole: sharp or bright?", ("md", r"""
ODIN works like a **pinhole camera**. Each point of the sample is lit by the whole opening of the pinhole, of width
$D$, at a distance $L$ (10.5 m at position 1). Behind the sample, the rays from the two edges of the hole spread apart
again: on a camera at a distance $l$ behind the sample, a point becomes a spot of width
$$\text{blur} = l \times \frac{D}{L}.$$
"""), ("fig", "odin_pinhole.png", "Why a point of the sample becomes a spot on the camera: the rays from the two edges of "
       "the pinhole cross at the point and spread apart behind it."), ("md", r"""
**What the pinhole looks like.** ODIN's pinhole is not a drilled hole but two sets of four movable blades (left,
right, top, bottom) at the same place, the second set turned by 45°. Each set leaves a square opening of side $D$;
together they leave only their overlap, a **regular octagon** of width $D$. An octagon is almost a circle: same area
as a circle of diameter 1.03 $D$, so $D$ is the "diameter" of the pinhole, and $L/D$ means the same as on a pinhole
with a round hole. The blades move continuously, so any $D$ can be set; the twin offers 10, 20, 30 and 40 mm.

The twin uses **one square** of side $D$, as the official McStas model of ODIN does. Its four corners let more
neutrons through (+17 % for 10 mm, +7 % for 30 mm, +2 % for 40 mm: the beam is weakest at the edge, where the corners
are), and its blur is about 12 % larger (it is 1.41 $D$ wide along its diagonals). The twin's pictures are thus very
slightly brighter and less sharp than ODIN's for the same $D$; the formulas below hold for both.
"""), ("fig", "odin_pinhole_shape.png", "The pinhole seen along the beam: two sets of blades, the second turned by 45°, "
       "leave an octagon (real ODIN); the twin uses a single square of the same width D. Blur (rms): the spread of the "
       "spot, as a fraction of l·D/L."), ("md", r"""
The ratio $L/D$ is the **collimation ratio**: the larger, the sharper the picture. But the neutrons that reach the
sample are those that pass the hole. If the beam were equally bright over the whole hole, their number would go
with its **area**, $D^2$: three times wider, nine times more neutrons. On ODIN the beam is not uniform: the guide
focuses it onto the pinhole, so it is brightest at the center of the hole and fainter toward the edge. Opening the hole
adds an outer ring where the beam is weak, which brings fewer neutrons than its area suggests. In the twin, the 10 mm
pinhole lets through 6 times fewer neutrons than the 30 mm one (9 times by area), and the 40 mm one only 1.26 times more
(1.8 by area). Either way, a small pinhole gives a sharp but dark, hence noisy, picture. Try it: the picture below is
a test pattern of bars of four widths; move the camera away from the sample, and change the pinhole.

**The two measuring positions.** Moving the sample and the camera from position 1 ($L$ = 10.5 m) to position 2
($L$ = 14 m) is the other way to change $L/D$. The beam leaving the pinhole spreads over a larger area (part 2): the
field of view grows from 10 cm × 10 cm to 20 cm × 20 cm, the blur shrinks by 10.5/14 = 0.75 for the same pinhole, but
the neutrons per cm² drop to about $(10.5/14)^2$ = 0.56 of those at position 1. Position 1 for small samples and
short exposures; position 2 for large objects, or when sharpness matters more than counting time.
"""), ("code", IW + "iw.odin_pinhole()"), ("code", r"""
q.choice("Maja offers two settings: the 30 mm pinhole at position 1 (L = 10.5 m), or the 40 mm pinhole at position 2 "
         "(L = 14 m), the camera 5 cm behind the sample in both. Which one gives the sharper picture?",
         ["Both the same: L/D = 10 500 mm / 30 mm = 14 000 mm / 40 mm = 350, so the blur is 5 cm / 350 = 0.14 mm in both.",
          "Position 2: the sample is further from the pinhole, so the picture is sharper whatever the pinhole.",
          "Position 1 with 30 mm: the smaller pinhole is always the sharper.",
          "Position 2 with 40 mm: a wider pinhole lets more neutrons through, so the picture is sharper."],
         answer=0, why={1: "A larger L helps, but the wider pinhole undoes it exactly: what counts is the ratio L/D.",
                        2: "A smaller D helps, but the shorter L undoes it exactly: what counts is the ratio L/D.",
                        3: "More neutrons make a less noisy picture, not a sharper one: the blur is l × D / L."},
         explanation="The blur depends only on l and on the ratio L/D: 10 500 mm / 30 mm = 14 000 mm / 40 mm = 350 for both. The "
                     "difference is elsewhere: position 2 spreads the neutrons over a larger area (a larger field, "
                     "fewer neutrons per cm²).",
         hints=["The blur is l × D / L: compute L/D for both settings, in the same unit."],
         title="Q#. Collimation ratio")
q.choice("You change the pinhole from 30 mm to 10 mm, and count for the same time. What happens to the picture?",
         ["3 times sharper, with about 6 times fewer neutrons: noisier.",
          "3 times sharper, with 3 times fewer neutrons.",
          "9 times sharper, with 3 times fewer neutrons.",
          "Sharper and brighter: a smaller hole concentrates the beam."],
         answer=0, why={1: "The blur goes with D (3 times), but the neutrons go with the area of the hole lit by the beam: "
                           "about 6 times on ODIN (9 for an evenly lit hole).",
                        2: "The other way round: the blur goes with D, the number of neutrons with the area of the hole "
                           "(less on ODIN, where the beam is brightest at its center).",
                        3: "A hole only lets through what falls on it: a smaller hole means fewer neutrons."},
         explanation="Blur = l·D/L: 3 times smaller. Neutrons through the hole: 9 times fewer for an evenly lit hole (its "
                     "area), 5.9 times fewer on the twin of ODIN: the guide focuses the beam onto the pinhole, brightest "
                     "at its center, so the outer part of the 30 mm hole is weakly lit. To keep the same noise you would "
                     "have to count about 6 times longer.",
         hints=["How does the blur depend on D?", "How does the area of a hole depend on its width D?"],
         title="Q#. Sharp or bright?")
"""), ("md", r"""
**The diffuser.** Just behind the pinhole, ODIN can put a plate of graphite in the beam: the **diffuser**. Graphite
scatters each neutron by a small random angle. The guide that brings the neutrons is made of mirrors: the beam that
comes out of it is not even, brighter on one side, and can carry sharp images of the mirrors. The diffuser washes
these out. As it sits right at the pinhole, the neutrons still come from the opening of the pinhole: the blur
$l \cdot D / L$ stays the same. The price: neutrons scattered away from the camera.
"""), ("fig", "odin_diffuser.png", "The open beam on the camera, in the twin (official McStas model with its graphite "
       "diffuser; natural mode, 30 mm pinhole, 100 s). (a), (b) Each image divided by its own mean: red = more "
       "neutrons, blue = fewer. (c) The neutrons per pixel across the middle of the camera, 1 = with the diffuser."), ("md", r"""
**Read the figure.** **(a)**: without the diffuser, the beam is brighter on the left: about 9 % more from one edge of
the camera to the other (red to blue). **(b)**: with the diffuser, it is even to about 2 %. **(c)**: but without the
diffuser the camera gets 1.6 times more neutrons: the diffuser costs about 40 % of them. An open beam divides out an
uneven beam as long as it stays the same in every image; an even beam is safer, and the same everywhere on the sample.
"""), ("code", r"""
q.choice("You need the sharpest image of a large sample, the same quality everywhere on it, and you have time. "
         "Diffuser in or out?",
         ["In: the beam is even over the whole camera and the blur does not change; the 40 % of neutrons it costs is "
          "paid with time.",
          "Out: the diffuser scatters the neutrons, so they no longer fly straight and the image gets blurred.",
          "Out: an even beam does not matter, since the open beam divides everything out in every image."],
         answer=0, why={1: "It scatters the neutrons right at the pinhole: they still come from the opening of width D, "
                           "so the blur l·D/L is the same.",
                        2: "The open beam divides out what stays the same from one image to the next; an even beam "
                           "also gives the same noise everywhere on the sample."},
         explanation="With the diffuser, the beam is even to about 2 % instead of 9 %, for about 40 % fewer neutrons "
                     "(the twin), paid with a longer exposure; the diffuser sits at the pinhole, so the blur is unchanged. Without it, more neutrons: useful when time is short and the sample small.",
         hints=["Look at panels (a) and (b), then at (c)."], title="Q#. The diffuser")
"""))

# ------------------------------------------------------------------------------------------------------------- 4
section("m4_tof", 4, "Time of flight: the clock that measures the wavelength", ("md", r"""
A neutron is also a wave. Its **wavelength** $\lambda$ depends only on its speed $v$: slow neutrons have a long
wavelength,
$$\lambda\,[\text{Å}] = \frac{3956}{v\,[\text{m/s}]}$$
(1 Å = 0.1 nm, about the distance between two atoms). The wavelength matters because it decides how a material stops
the neutron: the transmission of a crystal changes abruptly at certain wavelengths (the Bragg edges of the exercise
on iron).

All the neutrons of a pulse leave the source at almost the same time, but the slow ones arrive later. So the
**arrival time** at the camera, 60.55 m away, tells the speed, hence the wavelength. This is the **time of flight**:
"""), ("fig", "odin_tof.png", "Distance against time. Each line is a neutron of pulse 1: the slower it is (the longer "
       "its wavelength), the flatter its line and the later it reaches the camera."), ("md", r"""
**Read the figure.** Time runs to the right, the distance from the source upward; the black line at 60.55 m is the
camera. Each colored line is one neutron of pulse 1 (bottom left): its slope is its speed. The fast 1 Å neutron
(steep, purple) reaches the camera after 15 ms; the slow 8 Å one (flat, brown) after 122 ms: **the arrival time is
proportional to the wavelength**. The dashed purple line is a fast neutron of **pulse 2**, which leaves 71.4 ms later:
it reaches the camera before the 6 Å neutron of pulse 1. The camera cannot tell them apart; part 5 explains how ODIN
avoids it.

Try it: choose a wavelength and see when the neutron arrives.
"""), ("code", IW + "iw.odin_time_of_flight()"), ("code", r"""
q.number("A neutron of 4 Å travels at v = 3956 / λ = 3956 / 4 = 989 m/s. How long does it take to reach the camera, 60.55 m away?",
         value=61.2, tol=1.0, unit="ms",
         mistakes=[(0.0612, "right, but in seconds: give it in milliseconds"), (16.3, "you divided the speed by the "
                   "distance; time = distance / speed")],
         hints=["time = distance / speed.", "Divide the distance by the speed, then convert seconds into milliseconds."],
         explanation="t = L / v = 60.55 m / 989 m/s = 0.0612 s = 61.2 ms. Twice the wavelength is half the speed, hence twice the time: "
                     "the arrival time is proportional to λ.", title="Q#. Arrival time")
q.choice("The camera records a neutron 30.6 ms after the pulse. Which wavelength does it have?",
         ["2 Å", "4 Å", "1 Å", "8 Å"], answer=0,
         why={1: "A 4 Å neutron needs 61.2 ms (the question above). This one arrived in half that time.",
              2: "A 1 Å neutron is 4 times faster than a 4 Å one: 15.3 ms.",
              3: "An 8 Å neutron is the slowest of the four: 122 ms."},
         explanation="The arrival time is proportional to λ: half the time of a 4 Å neutron means half the wavelength, "
                     "2 Å. This is exactly what the ESS software does for every neutron of your files.",
         hints=["Compare with your answer to the question above: the arrival time is proportional to λ."],
         title="Q#. From the time to the wavelength")
"""))

# ------------------------------------------------------------------------------------------------------------- 5
section("m5_choppers", 5, "The choppers: keeping the pulses apart, and sharpening them", ("md", r"""
ODIN has ten chopper discs (figure of part 2), of four kinds. Each answers one problem of the simple picture of
part 4.

**Problem 1: the pulses overlap.** A new pulse leaves every 71.4 ms. Look again at the figure of part 4: a 6 Å
neutron of pulse 1 needs 92 ms, so it arrives *after* the fast neutrons of pulse 2. The camera cannot tell them
apart: this is **frame overlap**. Between two pulses the camera can only sort a band of wavelengths
$3956 \times 0.0714 / 60.55$ = **4.7 Å** wide. ODIN's two **band-pass choppers** (BP 1 at 8.4 m, BP 2 at 12.2 m)
turn at 7 turns per second, half the pulse rate, and let through **one pulse in two**: the pulses are then 143 ms
apart, and a band up to $3956 \times 0.143 / 60.55$ = 9.3 Å wide fits without overlap: ODIN uses 1 to 9 Å. Their
opening also sets the edges of the band.

*Try it*: choose a time at the camera with the slider. With the band-pass choppers stopped, neutrons of two pulses
(two different wavelengths) can arrive at that same time; start the choppers: only one remains.
"""), ("code", IW + "iw.odin_band_choppers()"), ("md", r"""
*See it in 3D*: the choppers of ODIN as in its McStas model. In the natural mode only the band-pass discs (purple, 7
turns per second: one turn for two pulses) and the T0 turn; watch the neutrons of one pulse in two stop at the first
band-pass disc. Click a disc to read what it does.
"""), ("code", IW + "iw.beamline_3d('odin', view='Choppers')"), ("md", r"""
**Problem 2: the pulse is long.** The neutrons do not leave at one instant but during 2.86 ms. Two neutrons of the
same wavelength can thus arrive 2.86 ms apart, and the clock mistakes this for a difference of wavelength of
$3956 \times 0.00286 / 60.55$ = **0.19 Å**. At 4 Å this is an uncertainty of about 5 %: too coarse to measure, for
instance, how much a metal is stretched (0.1 %). The two **WFM choppers** (wavelength frame multiplication), 7 m
from the source, turn at 56 turns per second; each disc has six openings, so they cut the long pulse into six short
ones, each for its own slice of the band: the wavelength is then known to **0.2 to 0.8 %**, at a price: only
**about 7 % of the neutrons** of the natural mode are left.

*Try it*: with the WFM choppers stopped, all the neutrons of one wavelength that leave during the 2.86 ms reach the
camera spread over 2.86 ms (left: their lines start all along the red pulse; right: the gray bar of their arrival
times, and the spread of wavelength it is read as). Start them: two discs a distance δ apart let through only those
that left within a short time (green), and the spread shrinks. Change δ and the wavelength: compare the resolution
Δλ/λ and the share of neutrons kept.
"""), ("code", IW + "iw.odin_wfm()"), ("md", r"""
**Problem 3: the six short pulses overlap in their turn.** After the WFM choppers, the six short pulses fly on
side by side, and the slow neutrons of one could catch up with the fast ones of the next before the camera. The five
**frame-overlap choppers** (FO 1 to FO 5, from 8.4 to 33 m, 42 to 14 turns per second) each have six openings, one
per short pulse, placed so that each short pulse passes through its own openings only: the neutrons that would mix
two of them are stopped on the way. They turn only in WFM mode.

**Problem 4: the flash of the proton impact.** When the protons hit the target, they also send out very fast
neutrons and gamma rays. ODIN looks almost straight at the source, so this flash would fly down the beamline and add
a background to the pictures. The **T0 chopper**, at 13.6 m, is a heavy rotating block, 20 cm thick along the beam,
that turns 28 times per second, twice per pulse period: it is **closed at the instant of each proton impact** (for
about 3 ms on each side of it) and open in between, when the 1 to 9 Å neutrons arrive.

Hence the two chopper settings of the twin, which you will choose yourself in the exercises:

| Chopper mode | What turns | Wavelengths | Wavelength known to | Neutrons |
|---|---|---|---|---|
| `natural` | band-pass + T0 | 1 to 9 Å | 0.19 Å (2 to 10 %) | the most (one pulse in two): 100 % |
| `wfm` | WFM + frame-overlap + band-pass + T0 | 1 to 9 Å | 0.2 to 0.8 % | about 7 % of the natural mode |

There is no setting with every chopper stopped: without the band-pass choppers the pulses would overlap (problem 1),
and without the T0 chopper the flash of each proton impact would reach the pictures (problem 4).

*Limit of the twin*: its simulated source sends no fast neutrons and no gamma rays, so the T0 chopper is simulated
(it turns, it stops what it should) but has nothing to stop; the background it removes on the real instrument is
added to the twin's pictures as a small uniform level.
"""), ("code", r"""
q.choice("Why do the band choppers of ODIN let through only one pulse in two?",
         ["So that the slow neutrons of one pulse do not arrive mixed with the fast neutrons of the next.",
          "To protect the camera from too many neutrons: half the pulses is all it can count.",
          "To make the neutrons slower.",
          "To make the picture sharper: fewer neutrons in flight means less blur at the camera."],
         answer=0, why={1: "The camera stands the full beam; the point is to know which pulse each neutron comes from.",
                        2: "A chopper does not change the speed of a neutron: it only lets it pass or stops it.",
                        3: "The sharpness of the picture is set by the pinhole (part 3)."},
         explanation="With pulses 71.4 ms apart only a 4.7 Å band can be sorted by arrival time; with one pulse in two, "
                     "about 9 Å.", hints=["Look at the dashed line of the figure of part 4."], title="Q#. One pulse in two")
q.choice("In the natural mode, the long pulse blurs every wavelength by the same 0.19 Å. At which wavelength is the "
         "wavelength known best, as a fraction of itself?",
         ["8 Å: Δλ / λ = 0.19 / 8 = 2.3 %, against 4.7 % at 4 Å and 9 % at 2 Å.",
          "2 Å: fast neutrons arrive first, so they are timed best.",
          "The same at every wavelength: the pulse is the same for all.",
          "4 Å: the middle of the band."],
         answer=0, why={1: "All neutrons arrive spread over the same 2.86 ms; but a 2 Å neutron flies only 31 ms, so 2.86 ms "
                           "is a large share of its flight time.",
                        2: "The blur is the same in Å (0.19 Å), not as a fraction of the wavelength.",
                        3: "Compare 0.19 Å with 2, 4 and 8 Å."},
         explanation="The same 0.19 Å is 9 % of 2 Å, 4.7 % of 4 Å and 2.3 % of 8 Å: the long wavelengths are known best "
                     "(their flight lasts longer, so the 2.86 ms of the pulse matter less). The WFM mode does better at "
                     "every wavelength: 0.2 to 0.8 %.",
         hints=["The uncertainty is 0.19 Å for every wavelength: what fraction is it of 2 Å, of 8 Å?"],
         title="Q#. Where is the wavelength known best?")
q.choice("You must measure how much a steel part is stretched: its Bragg edge moves by 0.1 % of its wavelength. "
         "Which chopper mode do you choose?",
         ["wfm: the only one that knows the wavelength well enough, even with fewer neutrons.",
          "natural: the most neutrons, so the best measurement of where the edge sits.",
          "Any: the mode does not matter for an edge, only the counting time does."],
         answer=0, why={1: "Natural mode knows the wavelength to about 5 % at 4 Å: 50 times too coarse for 0.1 %.",
                        2: "It does: the edge is smeared by the uncertainty of the wavelength."},
         explanation="Only WFM reaches a fraction of a percent. The price is about 93 % of the neutrons, so a longer count: "
                     "the trade-off between resolution and counting time comes back in every exercise.",
         hints=["Compare the shift given in the question with the last-but-one column of the table."], title="Q#. Which mode?")
"""))

# ------------------------------------------------------------------------------------------------------------- 6
section("m6_detection", 6, "Detecting the neutrons", ("md", r"""
The detector does three things, one after the other: it turns each neutron into a flash of light (6.1); a **lens**
chooses how much of that light the camera films (6.2); the **camera** records it, either as one picture or neutron by
neutron (6.3). Together they set how sharp the pictures are (6.4).

### 6.1 From a neutron to a flash of light

A neutron has no electric charge: no camera sees it directly. ODIN turns each neutron into a flash of light in a
**scintillator**, a thin screen containing lithium-6 that absorbs the neutron and glows; a camera, out of the beam
behind a mirror, films the screen through a lens.
"""), ("fig", "odin_detector.png", "How a neutron becomes a picture: absorbed in the scintillator, it makes a flash of "
       "light, which a mirror sends to the lens and the camera, out of the beam. The neutrons that are not absorbed go on "
       "to the beam stop."), ("md", r"""
Two consequences you meet in every exercise:

- **Thick or thin screen.** A thick scintillator stops more neutrons (a bright picture) but the light spreads in it
  (a blurred picture); a thin one is sharp but stops fewer neutrons.
- **Not every neutron is counted.** The screen stops slow neutrons better than fast ones. In the twin the share of
  neutrons detected is $\varepsilon(\lambda) = 1 - e^{-\lambda / 8\,\text{Å}}$: 22 % at 2 Å, 39 % at 4 Å, 63 % at 8 Å.
  It cancels in a transmission (sample and open beam are detected the same way).
"""), ("fig", "odin_scintillator.png", "Left: in a thick screen the neutrons are absorbed at different depths and the "
       "light of each flash spreads on its way out: a larger spot, so a blurred picture; a thin screen keeps the spot "
       "small but stops fewer neutrons. Right: the share of the neutrons detected in the twin, larger for slow "
       "neutrons."), ("md", r"""
**Read the figure.** **Left**, two screens seen from the side, the neutrons (green arrows) coming from the left.
In the thick screen they are absorbed at different depths (stars), and the light of each flash opens into a cone on
its way to the back face: the spot the camera sees (orange) is wide. In the thin screen the flash starts close to the
back face: a small spot, but more neutrons cross the screen without being absorbed. **Right**, the share of neutrons
detected against their wavelength. It rises because a slow neutron spends more time in the screen, so it is more
likely to be absorbed by a lithium-6 nucleus; it does not reach 100 % because the screen is thin.

### 6.2 The lens: a large field or small pixels

The camera does not look at the neutrons: it photographs the glowing screen, through a lens, as a phone photographs a
page. Its chip has a fixed number of pixels, say $N$ across. The **lens** decides how much of the screen is projected
onto that chip. ODIN has lenses of several magnifications: its fields of view go from **20 mm × 20 mm** to
**300 mm × 300 mm** with the integrating camera, and to 260 mm × 260 mm with the event camera (6.3) (ESS detector
report of ODIN, December 2025). The twin keeps two of them:

- the **full-field lens** films the whole screen: **10 cm × 10 cm** at position 1 (20 cm × 20 cm at position 2,
  where the beam is wider). Each pixel sees 100 mm / $N$ of the screen;
- the **zoom lens** (a high magnification) films only **14 mm × 14 mm** of it. Each pixel sees 14 mm / $N$: pixels
  7 times smaller on each side.
"""), ("md", r"""
**Try it.** Change the thickness of the screen and the wavelength: how many neutrons it stops, how far the light spreads, and what a test pattern looks like through it.
"""), ("code", IW + "iw.odin_screen()"), ("fig", "odin_lens.png", "What the lens does, with the two lenses of the twin. Top: the zoom lens projects a 14 mm "
       "square of the screen onto the chip. Bottom: the full-field lens projects the whole 10 cm screen onto the same "
       "chip. Same number of pixels, so the pixels seen on the screen are 7 times larger with the full field."), ("md", r"""
**With the zoom lens, the camera sees only the part of the sample inside its 14 mm square.** The beam still lights the
whole screen and the whole sample (part 2), but only the 14 mm square in front of the camera is recorded. To see a
larger object with fine pixels, the stage moves it under the camera and the pictures are put side by side; otherwise,
one takes the full field and accepts larger pixels.
"""), ("fig", "odin_fields.png", "The same made-up rock, 7 cm wide, with the two lenses. Left: the rock in the beam; "
       "blue, the 10 cm field; orange, the 14 mm field of the zoom (dotted: the 24 positions of the stage needed to cover "
       "the rock with it). Middle: the full field shows the whole rock but its pixels (0.78 mm) erase the small grains "
       "and the crack. Right: the zoom shows them, but only in its small square. Both pictures have 128 × 128 "
       "pixels."), ("md", r"""
**Which lens?** Take the field that just holds the region you need, no larger:

- the pixels are one of the blurs of the picture (6.4): they must be smaller than the details you look for, but
  pixels much smaller than the blur of the pinhole and of the screen (about 0.15 mm) gain nothing;
- a smaller pixel catches fewer neutrons: pixels 7 times smaller on each side receive 50 times fewer neutrons each,
  so the counting must be longer for the same noise.

**In the twin's exercises** the lens is the **zoom**, at position 1: a field of view of **14 mm × 14 mm**, 5 cm behind
the sample. It is the field of the Timepix3 camera in the ESS template of the ODIN data file, used as model for the
twin's files: its chip has 256 × 256 pixels of 55 µm, 14.1 mm across, and the zoom lens forms the picture of the
screen on it at its real size. It is a little smaller than the smallest field announced for ODIN (20 mm): the twin
is slightly more "zoomed" than the real instrument at its strongest magnification. The samples of the exercises are
chosen **small enough for this field**, so most are seen whole: the iron plate (10 mm × 10 mm), the pieces of the
Martian meteorite (12 mm × 8 mm and 10 mm × 13 mm, sawn from a stone of several hundred grams), the steel bar (9.8 mm
wide). A few are a little larger and overflow the field at their ends: the coil (15.5 mm long), the battery (16 mm
across), the anode bars (20 mm long); what is measured there lies in the middle. For the open beam, the stage moves
the sample 50 cm aside, far out of the field.
"""), ("md", r"""
**Try it.** Choose the lens; with the zoom, move its square over the rock (the stage moves the rock under the camera).
"""), ("code", IW + "iw.odin_lens_field()"), ("code", r"""
q.number("With the full-field lens at position 1, the pictures of the twin have 128 pixels across the 10 cm field. "
         "How large is one pixel on the sample?", value=0.78, tol=0.03, unit="mm",
         mistakes=[(0.11, "that is the zoom lens: 14.1 mm / 128"), (78, "in mm: 100 mm / 128"),
                   (7.8, "the field is 100 mm, not 1000 mm")],
         hints=["The pixels share the field of view equally.", "Pixel size = field of view / number of pixels, in mm."],
         explanation="100 mm / 128 = 0.78 mm: larger than the grains of 0.2–0.7 mm of the rock, which is why they "
                     "melt into the gray in the full field. With the zoom lens, 14.1 mm / 128 = 0.11 mm.",
         title="Q#. A pixel of the full field")
"""), ("md", r"""
### 6.3 Two kinds of camera: one picture, or every neutron

Two kinds of camera can be mounted behind the lens. What really tells them apart is **how they read their chip**:

- an **integrating camera** (sCMOS, a very sensitive cousin of a phone camera) opens for an exposure, from seconds to
  minutes. Each pixel adds up all the light that falls on it, then the whole picture is read at once. It has many
  pixels (ODIN's, a Hamamatsu ORCA-Flash4.0, has 2048 × 2048 pixels of 6.5 µm) and does not mind how many neutrons
  arrive per second; but it does not know **when** each neutron arrived, so it cannot tell their wavelengths apart.
  On ODIN it can be fitted with a **gated image intensifier** that lets the light through only during a few
  milliseconds after each pulse: the picture then holds only one band of arrival times, so of wavelengths, and a
  series of such pictures gives a coarse spectrum in every pixel (the twin does not model this option);
- an **event camera** (a Timepix3 chip; on ODIN, inside the LumaCam camera) has no exposure. Each pixel works on its
  own: as soon as light falls on it, it sends its position and the time, to 1.6 ns. The flash of one neutron lights a
  few neighboring pixels, and their center gives the position 16 times more finely than the pixel (a grid of
  4096 × 4096 points of 3.4 µm over 14 mm). The time gives the **wavelength** of each neutron (part 4). The flash is
  very faint, so an image intensifier amplifies it in front of the chip. Its limits: a small chip (256 × 256 pixels),
  and it loses neutrons above a few million per second.

In the twin, both cameras see the same 14 mm field:

| | Timepix3 camera (event mode) | Integrating camera (scintillator + sCMOS) |
|---|---|---|
| How it reads | each flash at once, with its time | all the light of one exposure, read at the end |
| What it records | **each neutron**: where it arrived and when, hence its wavelength (part 4) | a picture, **no time, no wavelength** (on ODIN, one band of wavelengths per picture with the gated intensifier) |
| Pixels of the pictures | positions kept on the 4096 × 4096 grid (3.4 µm); the pictures are made of 128 × 128 pixels of 110 µm (or 64 × 64 of 220 µm for the pictures per wavelength, to keep more neutrons per pixel) | two setups, below: 128 × 128 pixels of 110 µm, or 512 × 512 pixels of 27.5 µm |
| Limit | a few million neutrons per second | none at ODIN's flux |
| Used for | Bragg edges, strain, polarized imaging | radiography, tomography, battery |
"""), ("fig", "odin_cameras.png", "The same neutrons through an iron disc, seen by the two cameras. The Timepix3 camera "
       "writes one line per neutron; its arrival time gives its wavelength, so the neutrons can be sorted into one "
       "picture per wavelength. The integrating camera only adds up the light: one picture, all wavelengths mixed."),
    ("md", r"""
**Read the figure.** **Left**, what the Timepix3 camera writes: one line per neutron, its position $x$, $y$ and its
arrival time $t$, from which the wavelength follows (part 4). **Middle**, the same neutrons sorted by wavelength into
three pictures of an iron disc: dark at 3 Å, much lighter at 4.5 and 6 Å, because iron lets more neutrons through above
4.05 Å (its Bragg edge, part 7). **Right**, the integrating camera: all wavelengths added into one picture, smoother
(it holds all the neutrons) but the change at 4.05 Å cannot be seen any more.

**The two setups of the integrating camera** are not two cameras: each pairs a screen with a pixel size.

- **standard**: thick screen (bright, blur 0.1 mm), pictures of 128 × 128 pixels of 110 µm;
- **high resolution**: thin screen (blur 0.02 mm), pictures of 512 × 512 pixels of 27.5 µm: 4 times smaller on each
  side, so 16 times fewer neutrons per pixel.

Small pixels behind a thick screen are useless (its blur hides them), and so is a thin screen behind large pixels:
that is why they go together. ODIN's screens: lithium-6 fluoride with zinc sulfide, 100 to 300 µm thick (bright),
or gadolinium oxysulfide, 10 to 40 µm (sharp, gadolinium absorbing the neutron); they are changed by hand between
measurements.

*What the twin simplifies*: its integrating camera does not give the 2048 × 2048 pixels of the real chip (7 µm each
over the 14 mm field) but adds them up by blocks, as the real camera can do itself (**binning**): 16 × 16 for the
standard setup (128 pixels of 110 µm), 4 × 4 for high resolution (512 pixels of 27.5 µm). What this changes in the
data:

- **the counts: nothing.** A large pixel receives exactly the neutrons of the 16 × 16 small ones it replaces, so the
  number of neutrons in any region, and the transmission (sample divided by open beam), are the same;
- **the noise: nothing.** The counting noise of a sum of pixels is that of the sum of their neutrons: a picture added
  up afterwards from the 2048 pixels would be as noisy as the twin's;
- **the sharpness: a little.** The large pixel is one more blur: with the 30 mm pinhole, 0.20 mm in the twin's
  standard setup against 0.17 mm with the 7 µm pixels of the chip; 0.060 mm against 0.054 mm in high resolution with
  the 10 mm pinhole. The twin is slightly less sharp than the real camera, never sharper. Smaller pixels would gain
  little more, because the blur of the pinhole and of the screen dominates; they would mostly make pictures 16 to
  256 times larger, with very few neutrons in each pixel.

### 6.4 How sharp is the picture?

Three blurs add up, and the largest one wins: the pinhole ($l / (L/D)$, part 3), the scintillator, and the pixel.
They combine as $\sqrt{a^2 + b^2 + c^2}$. Standard setup with the 30 mm pinhole: 0.14 mm, 0.1 mm and 0.11 mm, about
**0.2 mm** in all. High resolution with the 10 mm pinhole: 0.05 mm, 0.02 mm and 0.03 mm, about **0.06 mm**, but with
far fewer neutrons per pixel: much longer exposures. (With the full-field lens, the pixel of 0.78 mm would dominate
everything.)

*Try it*: choose the camera (for the integrating camera, also its setup: standard or high resolution) and the pinhole,
and look at the test pattern. The Timepix3 camera gives the same picture as the standard integrating camera: what it
adds is the wavelength, not sharpness. Then choose the integrating camera in high resolution with the 10 mm pinhole:
the 50 µm bars are no longer blurred, but the picture is lost in the noise (4 neutrons per pixel). Count 100 times
longer: they appear.
"""), ("code", IW + "iw.odin_resolution()"), ("md", r"""
In the exercises, the camera and its setup are **your choice**; the measuring position (1), the lens (zoom, 14 mm),
the distance from the sample to the camera and the efficiency are **fixed**. The real ODIN has more to choose from:
the second position, lenses for fields from 2 cm to 30 cm, several screens, the gated intensifier. *Limits of the
twin*: a real Timepix3 camera loses neutrons above a few million per second (in the natural mode with a large
pinhole); the twin does not lose them, it warns you. And the neutrons **scattered** by the sample that still reach the
camera, 5 cm behind it, are left out: on the real instrument they add a faint halo, which matters for thick samples
rich in hydrogen (water, plastics) and makes their transmission look a little higher.
"""), ("code", r"""
q.choice("You want to see details of 0.1 mm in a sample. Which setting do you choose?",
         ["The integrating camera in high resolution, with the 10 mm pinhole, and a long exposure.",
          "The integrating camera in standard resolution, with the 40 mm pinhole: the most neutrons.",
          "The high-resolution camera with the 40 mm pinhole.",
          "The Timepix3 camera: it keeps positions to 3.4 µm."],
         answer=0, why={1: "Its pixels (110 µm), its scintillator (0.1 mm) and the pinhole (0.19 mm with 40 mm) add up to "
                           "about 0.24 mm: larger than the details.",
                        2: "The pinhole then blurs by 5 cm / 262 = 0.19 mm: the thin scintillator does not help.",
                        3: "The positions are written finely, but the light still spreads by about 0.1 mm in the "
                           "screen: the sharpness is that of the blur, not of the grid."},
         explanation="Every blur must be smaller than the details: 10 mm pinhole (0.05 mm), thin scintillator "
                     "(0.02 mm), pixels of 27.5 µm: about 0.06 mm in all. The price: 16 times fewer neutrons per "
                     "pixel, and 6 times fewer through the 10 mm pinhole than the 30 mm one: a much longer exposure.",
         hints=["Compare each blur (pinhole, scintillator, pixels) with the size of the details: all must be well below "
                "it.", "Part 3: blur = l / (L/D) = l × D / L, with l the distance from the sample to the camera."],
         title="Q#. Sharp enough?")
"""))

# ------------------------------------------------------------------------------------------------------------- 7
section("m7_uses", 7, "What ODIN is used for", ("md", r"""
Everything ODIN does combines the three ingredients of this page: a picture (part 3), a wavelength for every neutron
(part 4), and a choice of resolution (part 5). The catalogue of the app has, or will have, an exercise for each use:

| What you look at | What it tells | Typical question | In the catalogue |
|---|---|---|---|
| The picture itself, all wavelengths | where the material is | Where is the water in this fuel cell? | planned |
| Many pictures while the sample turns (**tomography**) | the object in 3D | What is inside this object? | **What is hidden inside a Martian meteorite?** |
| The transmission against the wavelength: **Bragg edges** | the crystal structure, the phases | How much of this anode is reduced? | **Where has the fuel-cell anode been reduced?** |
| The exact position of an edge (WFM mode) | how much the material is stretched | Where is this part under stress? | **Where is a loaded steel part strained?** |
| A sample that changes with time | what happens during operation | How does lithium enter a battery electrode? | **How does lithium enter a battery electrode?** |
| The spin of the neutrons (**polarized** imaging) | magnetic fields inside matter | What is the field inside this coil? | **Seeing a magnetic field with neutrons** |

Two of these uses need a picture to be understood: the Bragg edges and the tomography.
"""), ("fig", "bragg_edge_explained.png", "Left: a family of crystal planes, a distance d apart, reflects neutrons up to "
       "λ = 2d. Right: the transmission of 1 cm of iron against the wavelength (NCrystal): it jumps up at 4.05 Å."),
    ("md", r"""
**Read the figure.** **Left**: the atoms of a crystal sit on planes a distance $d$ apart. A neutron is reflected by
them when Bragg's law $\lambda = 2d \sin\theta$ holds: short wavelengths at a small angle (green), longer ones at a
larger angle (orange), up to $\lambda = 2d$, where the neutron is sent straight back (red). Beyond $2d$, no angle
works: these planes can no longer reflect anything. **Right**: what that does to 1 cm of iron. Below 4.05 Å, some
grains of the metal always reflect part of the neutrons out of the beam: the transmission is low, with small saw teeth,
one per family of planes. At $\lambda = 2d = 4.05$ Å the largest family stops reflecting: the transmission **jumps up**,
the **Bragg edge**. Its position gives $d$, hence which crystal (phase) is there; a shift of the edge gives how much
the crystal is stretched (strain, WFM mode).
"""), ("md", r"""
**Try it.** Move the wavelength and choose a family of planes: the angle of the reflection, or none beyond $2d$, and where you are on the transmission of iron.
"""), ("code", IW + "iw.odin_bragg_edge()"), ("fig", "meteorite_tomography.png", "Tomography seen from above: one radiograph adds up everything along the beam; "
       "turning the sample separates what was one behind the other; putting the projections back together gives the "
       "slice."), ("md", r"""
**Read the figure.** **Left**: a radiograph adds up everything the beam crosses. Two hydrogen-rich clasts one behind
the other give a single bump on the camera: one cannot tell whether there is one clast or two. **Middle**: the stage
turns the sample (here by 60°): the two clasts are now side by side for the beam and give two bumps. **Right**: each
projection is smeared back across the slice along the direction of its beam; where the lines of many angles cross,
the clasts appear. Hundreds of projections over half a turn give every slice of the sample: its inside in 3D.
"""), ("code", r"""
q.choice("With the right-hand figure: why does 1 cm of iron let more neutrons through above 4.05 Å than below?",
         ["Above 4.05 Å = 2d, Bragg's law has no solution for the largest plane spacing: no grain reflects them out of "
          "the beam.",
          "Slow neutrons are absorbed less by iron nuclei, and above 4.05 Å their absorption drops at once.",
          "Above 4.05 Å the neutrons are too slow to reach the camera within the time of the measurement.",
          "The camera detects slow neutrons better."],
         answer=0, why={1: "Absorption grows slowly with the wavelength; it cannot make a sudden jump. The jump is set by "
                           "the distance between planes.",
                        2: "They reach the camera, only later (part 4).",
                        3: "Detection is the same for the sample and for the open beam: it cancels in the transmission "
                           "(part 6)."},
         explanation="λ = 2d sin θ needs sin θ = λ / 2d ≤ 1: beyond 2d = 4.05 Å the (110) planes of iron cannot reflect. "
                     "The position of the edge is a fingerprint of the crystal.",
         hints=["Read the left-hand figure: up to which wavelength can a family of planes reflect?"],
         title="Q#. The Bragg edge")
q.choice("Two hydrogen-rich clasts sit one behind the other along the beam. What does a single radiograph show, and "
         "what does the tomography add?",
         ["One dark spot, as if there were a single clast; turning the sample separates them, and the tomography "
          "places each one.",
          "Two spots: neutrons go through the first clast and see the second one behind it, slightly shifted.",
          "Nothing: a clast behind another one is hidden by it, so the tomography can only find the first one.",
          "Two spots, but only with the Timepix3 camera."],
         answer=0, why={1: "The camera only receives what is left of the beam: both clasts darken the same pixels.",
                        2: "Both clasts remove neutrons, so the spot is darker; but one cannot tell one clast from two.",
                        3: "The camera does not change what the beam crossed: any camera adds up along the beam."},
         explanation="A radiograph adds up the attenuation along each line of the beam. Turning the sample makes the "
                     "lines cross the object in many directions: the tomography finds where each part sits (the "
                     "meteorite exercise).", hints=["Look at the left and middle pictures of the tomography figure."],
         title="Q#. One behind the other")
"""), ("md", r"""
## Summary: everything that sets the instrument

**NICOS** is the program with which the instrument is driven at ESS: from the control room, you type its commands (or
use its windows) to move the sample, choose the pinhole or the chopper mode, and start a measurement; it also writes
the data files. The twin's ODIN is driven with the same NICOS; in the guided exercises, a **panel** of buttons on the
page does the same for you.

What sets a measurement on the twin's ODIN, and who decides: **you** (a setting of NICOS or of the panel), **follows**
(it follows from another setting), or **fixed** (the instrument as built).

| Part | Setting | Values in the twin | Who | What it changes |
|---|---|---|---|---|
| Source | pulses | 14 per second, 2.86 ms long | fixed | the time-of-flight clock (part 4) |
| | distance source → sample | 60.5 m (position 1; the real ODIN also has position 2, 64 m) | fixed | arrival time of each wavelength |
| Choppers | mode | natural (band-pass + T0), WFM (WFM + frame-overlap + band-pass + T0) | you | resolution in wavelength against flux (part 5) |
| | WFM disc separation δ | 0.10, 0.20, 0.30 m | you (WFM) | smaller δ: finer resolution, fewer neutrons |
| | the ten discs: WFM 1–2 (7 m, 56 Hz), FO 1–5 (8.4 to 33 m, 42 to 14 Hz), BP 1–2 (8.4 and 12.2 m, 7 Hz), T0 (13.6 m, 28 Hz) | speeds and phases read in NICOS | follows (mode, δ) | which neutrons pass, when |
| | wavelength band | 1 to 9 Å | follows (mode) | which Bragg edges are seen |
| Beam | experiment shutter | open, closed | you | closed: the dark picture |
| | pinhole width D | 10, 20, 30, 40 mm (a square in the twin, an octagon on ODIN) | you | sharpness against flux (part 3) |
| | distance pinhole → sample L | 10.5 m (L/D from 1050 to 262); real ODIN, position 2: 14 m | fixed | with D, the blur |
| | beam on the sample | about 27 cm × 22 cm at position 1, even to 10 % over the 10 cm field | follows (guide, L) | every sample is lit whole (part 2) |
| | diffuser | in, out | you | a more even beam, about 40 % fewer neutrons (part 3) |
| Sample | sample mounted | the samples of your proposal; none | you | — |
| | stage translation x (across the beam) | −500 to +500 mm (beyond 20 mm: out of the field, open beam) | you | sample in or out of the beam |
| | stage rotation | −180° to +180° | you | the angle (tomography) |
| | load frame | 0 kN up to the limit of the sample (frame: 50 kN) | you (samples that can be loaded) | strain |
| | battery cycler | time in the cycle, 0 to 55 h | you (batteries) | state of charge |
| | polarizer and analyzer | in, out; spin in ±x, ±y, ±z; spin analyzed x, y, z | you | polarized imaging |
| Detection | distance sample → camera | 5 cm (the stage moves the sample across the beam, not along it; on a real instrument this distance can be changed) | fixed | with L/D, the blur |
| | lens, field of view | zoom: 14 mm × 14 mm (real ODIN: lenses for fields from 20 mm × 20 mm to 300 mm × 300 mm) | fixed | the largest object seen at once, against the pixel size |
| | Timepix3 camera | counting time; pictures per wavelength: range, bin (0.01 Å), 128 or 64 pixels | you | wavelength, statistics |
| | integrating camera | exposure (up to 3600 s); standard (110 µm) or high resolution (27.5 µm) | you | sharpness against neutrons per pixel |
| | efficiency of the scintillator | 1 − exp(−λ / 8 Å) | fixed | counts at short wavelengths |
"""))

# ------------------------------------------------------------------------------------------------------------- game
GAME = r"""
## Game: two shifts on ODIN

Maja trusts you with the next two shifts of ODIN: **16 hours of beam time**, and **six samples** waiting in the
queue. For each, choose the **pinhole** and the **chopper mode**, then measure:
- the picture must be **sharp enough**: its blur (pinhole, screen and pixels together, part 6.4, given in the table of
  each sample) must not be larger than the details the client wants to see;
- the wavelength must be **known well enough**: Bragg edges are seen in the natural mode with the Timepix3 camera; a
  strain of 0.1 % needs the WFM mode (part 5);
- the time: 0.5 h with the 30 mm pinhole in natural mode for the noise each client needs, longer in proportion to the
  neutrons lost: the 10 mm pinhole lets 6 times fewer through, the WFM mode keeps 7 % of the neutrons.

**Scoring**: 100 points per sample answered; 0 if the setting does not answer (the time is spent all the same); a
sample that does not fit in the time left is not measured. At the end, 10 points per full hour of beam time left.
"""
GAME_CODE = IW + "iw.odin_game(q)"
NEXT = r"""
**Next.** Click **Catalogue** at the top left of this page, then open your exercise (the first chapter of your
thread).
"""


# ------------------------------------------------------------------------------------------------------------- writing
def _numbered(src, counter):
    """Numbers the "Q#" of the titles of the questions in src (counter: [next number])."""
    def num(_):
        counter[0] += 1
        return f'title="Q{counter[0]}.'
    return re.sub(r'title="Q#\.', num, src)


def _for_module(text):
    """In a page of modules, part N is module N."""
    return re.sub(r"\b[Pp]art (\d)", lambda m: ("Module " if m.group(0)[0] == "P" else "module ") + m.group(1), text)


def section_by_id(mid):
    return next(s for s in SECTIONS if s[0] == mid)


def emit_module(P, mid):
    """Writes the cells of one module into a module page (modules.Page)."""
    _, _, heading, blocks = section_by_id(mid)
    counter = [0]
    P.md(f"## {heading}")
    for b in blocks:
        if b[0] == "md":
            P.md(_for_module(b[1]))
        elif b[0] == "fig":
            P.figure(b[1], _for_module(b[2]))
        else:
            P.code(_numbered(_for_module(b[1]), counter))
