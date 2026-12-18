"""Module 6 of the battery: "The game: supplier B's cell". Two planning questions first (the pristine image, when to
read the loss), then the game (kit.game_bench): 8 images of 10 minutes placed on the cycle of another supplier's cell,
charged faster, measured by the fast twin, read and sent to Fyr; a question on the faster charge after the score."""


def make(P):
    P.md(r"""
## 1. Tonight's cell

Fyr's supplier B sends a cell of the same design, with its own graphite, and wants it charged faster: at C/10, the electrode would fill in 10 hours instead of 35. It runs
its cycle once, tonight, on ODIN's sample stage. ODIN is shared: another user needs the beam too, and you may take only
**8 images of 10 minutes** during the 24 hours of the record. The cycler's program is known in advance: you see its current on the
timeline. Each image you leave to the other user adds points.
""")
    P.code(r"""
M.kit.symbols([
    ("Δμ̄", "the mean of Δμ over the rows of the electrode", "the change of attenuation of the electrode since 0 h", "cm⁻¹",
     "Δμ̄ = 0.80 cm⁻¹"),
    ("x", "read where Δμ̄ meets the curve Δμ(x) of module 4", "the mean lithium content, LiₓC₆", "no unit", "Δμ̄ = 0.50: x ≈ 0.45"),
    ("C_irr", "C_irr = x_left × 372 mAh/g", "the lithium lost after the cycle, per gram of graphite", "mAh/g", "x_left = 0.10: 37 mAh/g"),
])
M.kit.maja("Think before you click: which moments of the cycle answer which of Fyr's three questions? You cannot run it twice.", "Maja")
""")
    P.code(r"""
q.choice("Which image can you **not** do without?",
         ["The pristine cell, at 0 h: without it nothing can be divided, no Δμ at all.",
          "An image in the middle of the delithiation.",
          "An image every 5 hours.",
          "An image at the very end, at 55 h."],
         answer=0,
         why={1: "Useful to watch the lithium leave, but not needed for Fyr's three answers.",
              2: "That would take 12 images: you have 8.", 3: "Any image at rest gives the loss."},
         explanation="Δμ = −ln(T(t) / T(0)) / L: every answer is measured against the pristine cell.",
         hints=["What is Δμ divided by?"], title="Q1. The pristine image")
q.choice("When can the lithium lost for good be read?",
         ["Once the current is back to zero, after the delithiation: what is still in the electrode then stays.",
          "At the end of the charge, when the current reverses.",
          "At any time: the loss does not change during the cycle.",
          "In the middle of the charge."],
         answer=0,
         why={1: "Then the electrode is at its fullest: the reversible lithium is still in it.",
              2: "The SEI grows early, and the reversible lithium comes and goes.",
              3: "The reversible lithium is still in the electrode."},
         explanation="On the timeline: the rest, after the negative current. Two images there average out the noise.",
         hints=["Look at the current on the timeline: when is it zero after the discharge?"], title="Q2. When to read the loss")
""")
    P.code("M.kit.game_bench(M)")
    P.code(r"""
q.choice("Once you have sent your answers: supplier B's cell was charged faster than Fyr's first one (C/10 against C/35). "
         "Compare the near and the far side of its electrode at the end of the charge with those of your film of "
         "module 3. What does a faster charge do to a thick electrode?",
         ["The faster the charge, the less time the ions have to cross the 0.4 mm: a gradient stays, and part of the "
          "thickness is not used.",
          "Supplier B's graphite cannot take lithium.",
          "The far side is damaged.",
          "Nothing: the gradient is in the noise."],
         answer=0,
         why={1: "Its near side is full: the graphite takes lithium.", 2: "Nothing in the images says so.",
              3: "Compare the gradient with the noise of a row in B."},
         explanation="Thick electrodes trade energy for rate: the ions must cross the whole thickness while the current "
                     "pushes. Fyr's next test: how fast can a 0.4 mm electrode be charged before the far side is lost? "
                     "(The twin's model of B is an assumption built on that physics, not a measurement.)",
         hints=["What limits how far the lithium gets during the charge?"], title="Q3. The faster charge")
""")
