"""The game of the meteorite (redone on 2026-12-11, her request: "dans l'esprit de tout ce qu'on a fait pour les
modules"): the second piece of the stone, one night of beam. The student plans the night on a planner that shows what
each setting gives (kit.night_planner), runs it once, hunts in the slices with cards (kit.game_hunt: the explorer with
cards of the game), then chooses the target on the drilling table: the cards on the face of the piece, the test of the
five slices, the neighbors, the drill. Score: the clast hit and the beam left."""


def make(P):
    P.md(r"""
## A second piece, and one night of beam

The Mars team is delighted with your report, and they want to go further. As explained in the introduction, the
hydrogen of a clast keeps a record of **where its water came from**: its ratio of heavy hydrogen (deuterium) to ordinary
hydrogen. Only an **ion probe** (SIMS) measures it: a fine beam of ions digs a few µm into a grain, and a mass
spectrometer counts the deuterium and hydrogen atoms it knocks out. For that, a grain of an H-rich clast must be
**drilled out** of the rock and put in the probe.

They have booked a day on an ion probe for the day after tomorrow. They will not drill the piece you have studied; they
send **a second piece of the same stone**, of the same size, that nobody has imaged yet. They ask you **where to drill
it**: the drill takes out a small core at one position, and they get only one try.

So you must find an H-rich clast in this new piece, tonight. ODIN is shared with other teams: Maja can give you
**4 hours of beam**, not the ten hours of your tomography of module 3. With less time, the slices will be noisier or
blurrier: you choose how to spend those 4 hours.

**Your role.** You are the scientist on shift tonight. You plan the measurement, run it, search its slices for the H-rich clasts, and send
one position to the Mars team in the morning.

**The score**, checked on the piece itself:

- **100 points** if the drill hits one of the three large H-rich clasts (the clasts of Naver *et al.*, 0.15 to 0.4 mm:
  the grains the ion probe needs); **60 points** for a smaller H-rich clast; nothing if the drill hits dry rock;
- with a hit, **1 point for every 2 minutes of beam you did not use**: a shorter night scores more, if it still finds
  the clast.
""")
    P.md(r"""
### 1. Plan the night

Everything you learned is in the planner: the blur of module 1, the noise that falls with the neutrons counted, the
ratio of module 4 that tells hydrogen (3 and more), and its blur that makes small clasts look fainter. Change the
settings and watch:

- **A · the night**: the 4 hours, the dark, the open beam and your projections; what is left gives the bonus;
- **B · the ruler of the night**: what *Measure Σ* will read on a water clast, on a dry clast, and the brightest
  specks that only noise makes. You need the water clast above 3, and the noise well below it;
- **C · the gauges**, each with its calculation;
- **D · a slice sketched from these rules**, with a water clast and a dry one.

The planner computes from rules (no image): the real slices come only when you run the night. Maja comments your
plan; she does not choose for you.

> **Start with the questions under the planner (Q1 to Q3).** Each one makes you try settings on the planner and read
> what they give: they are how you find a good plan. Run your night only once you have answered them.
""")
    P.code("M.kit.night_planner(M)")
    P.code(r"""
_a = M.kit.night_numbers(M, 512, 0.03, 20, 300)["s_vox"]
_b = M.kit.night_numbers(M, 128, 0.03, 20, 300)["s_vox"]
_tex = {px: M.kit.night_ctx(M)["noise"][px]["s"] for px in (512, 128)}       # the texture of the matrix, cm⁻¹
_cnt = {px: float(np.sqrt(max(v ** 2 - _tex[px] ** 2, 0))) for px, v in ((512, _a), (128, _b))}
q.numbers("Set the **30 mm** pinhole and **20** angles of **5 min**, then compare the camera **512 px** with **128 px**. "
          "Read the noise of one voxel σ on the gauge for each.",
          [dict(label="σ with 512 px", value=float(f"{_a:.3g}"), tol=0.02 * _a, unit="cm⁻¹"),
           dict(label="σ with 128 px", value=float(f"{_b:.3g}"), tol=0.02 * _b, unit="cm⁻¹"),
           dict(label="how many times smaller with 128 px?", value=round(_a / _b, 1), tol=0.05 * _a / _b)],
          hints=["Set the pinhole, the angles and the exposure; click 512 px, read σ on the gauge *Noise of one voxel σ* "
                 "(panel C); click 128 px, read σ again.",
                 "Divide the first σ by the second."],
          explanation=f"The noise of one voxel has two parts that add in quadrature: σ = √(σ_count² + σ_texture²). "
                      f"**σ_count**, the noise of counting neutrons, goes as 1 / w² for a voxel of width w (the gauge "
                      f"*Noise of one voxel σ* writes it ∝ (pixels across the camera)²): 128 px instead of 512 makes each "
                      f"voxel 4 times wider, so σ_count falls 4² = 16 times, from {_cnt[512]:.3f} to {_cnt[128]:.4f} "
                      f"cm⁻¹. **σ_texture** is not noise at all: the matrix is a mixture of minerals, so Σ really "
                      f"changes from one voxel to the next ({_tex[128]:.3f} cm⁻¹ with 128 px), and no neutron removes "
                      f"that. With 512 px: σ = √({_cnt[512]:.3f}² + {_tex[512]:.3f}²) = {_a:.3f} cm⁻¹, counting "
                      f"dominates. With 128 px: σ = √({_cnt[128]:.4f}² + {_tex[128]:.3f}²) = {_b:.4f} cm⁻¹, the "
                      f"texture dominates. Ratio {_a:.3f} / {_b:.4f} = {_a / _b:.1f}, not 16: once the texture "
                      f"dominates, counting more no longer lowers σ.",
          title="Q1. Pixels and noise")
""")
    P.code(r"""
q.choice("With 128 px the noise is tiny. Why is it still a bad choice tonight?",
         ["The blur of its voxels spreads an H-rich region of 0.08 mm over the matrix: it reads about 1.2, like a dry "
          "mineral.",
          "It is not: the lower the noise, the better, and 128 px gives the lowest noise of all.",
          "128 px cannot see the piece whole: its field is too small for the 8 mm piece.",
          "128 px needs more angles than the night allows: each large voxel needs more directions to rebuild."],
         answer=0, why={1: "Look at the ruler: the blue dot of the water clast falls next to the dry clast.",
                        2: "The field of the camera is the same, 14 mm, whatever the pixels.",
                        3: "Fewer pixels across the piece need fewer angles, not more."},
         explanation="A grain smaller than the blur keeps only 1 − 2^−(d/b)² of its contrast (module 4). With 128 px "
                     "the blur of a slice (its voxels and its thick scintillator) is about 0.24 mm, three times the "
                     "H-rich region: its ratio falls from 4.8 to about 1.2, the ratio of a dry mineral. The test of "
                     "module 4 needs 3: hydrogen can no longer be told.",
         hints=["Click 128 px and look at the blue dot on the ruler B."], title="Q2. Why not 128 px?")
q.choice("With 256 px, what happens on the ruler?",
         ["The water clast reads about 2, between dry and wet: the test of module 4 is lost.",
          "It is the best of both: lower noise, and the clast still reads above 3.",
          "Nothing changes from 512 px: the clast reads the same, only the noise is lower.",
          "The dry clast reads above 3."],
         answer=0, why={1: "Read the blue dot: it is below 3.",
                        2: "The voxels are twice as large: the blur doubles, and the noise falls by 4.",
                        3: "A dry clast stays near 1.2 to 1.3."},
         explanation="With 55 µm voxels the blur of a slice is about 0.11 mm, larger than the 0.08 mm of the H-rich "
                     "region: it keeps about 30 % of its contrast and reads about 2. The noise is lower, but the test is lost. "
                     "Only 512 px keeps the clast above "
                     "3; the game is then to count enough neutrons with it, in as little beam as possible.",
         hints=["Click 256 px and look at the blue dot."], title="Q3. And 256 px?")
""")
    P.md(r"""
Your plan is ready? **Run my night**. The projections arrive one by one on the left; the twin computes them in a few
minutes. Changed your mind while it runs? **Abort the night**: nothing of it is kept. Once it is done, **Start again
with another plan** discards the night, its slices and your cards: only your last night counts for the score.

### 2. Search the slices for bright spots

When the night is done, the tomography is reconstructed and its **slices** appear below: horizontal cuts through the
second piece, one above the other, each a map of Σ (module 3). An H-rich clast is a bright spot in them. Look for the
spots as in module 3: drag the cross onto a spot, *Measure Σ*, and press **＋ Keep as a card** on **the brightest
spots** only: the Mars team wants the richest clast. Your cards go on the drilling table under the slices.
""")
    P.code("M.kit.game_hunt(M)")
    P.md(r"""
### 3. Choose the target

On the **drilling table**, each card sits where you found it on the face of the piece. Choose a card, then:

- read its ratio on the ruler of module 4 (*Is it water?*);
- **the five slices**: open the slices above and below the card, walk through them, and judge: an H-rich region is
  still bright one slice up and down; a speck of noise is not;
- look for **bright neighbors within 1 mm** (the yellow circle): the H-rich clasts come in clusters.

Then **send the target**. You may send again: the last target counts.
""")
    P.code("M.kit.maja(\"Our day on the ion probe is the day after tomorrow. Send us <b>one</b> position to drill, and how sure you are: we only get one try.\", \"The Mars team\")")
    P.code(r"""
q.choice("One of your cards reads a ratio of **1.3**. Do you send it?",
         ["No: 1.3 is what a dry clast reads; hydrogen gives 3 and more.",
          "Yes: it is brighter than the matrix, so it holds water.",
          "Yes: any spot brighter than the matrix is a clast with water.",
          "No: water makes a spot darker."],
         answer=0, why={1: "Dry minerals are brighter than the matrix too (the ruler of module 4).",
                        2: "The clasts without hydrogen are 1.3 times the matrix.",
                        3: "Hydrogen removes neutrons: an H-rich region has a larger Σ, so it is brighter."},
         explanation="The ratio to the matrix is the test of module 4: only hydrogen reaches 3 and more. A grain at "
                     "1.3 is a clast without hydrogen (dry clasts read 1.2 to 1.3, iron oxides up to 1.8): drilling it would bring back dry rock.",
         hints=["The green zone of the ruler on the drilling table."], title="Q4. Bright is not enough")
q.choice("A card reads **2.4**, but its five slices give **1.0, 1.1, 2.4, 1.0, 0.9**. What is it?",
         ["A speck of noise: it is bright in one slice only, while an H-rich region spans two slices or more.",
          "A water clast exactly one slice thick, 27.5 µm: send it, 2.4 is bright enough.",
          "A dry clast seen at an angle.",
          "An error of the five slices: trust the card, it was measured on the spot itself."],
         answer=0, why={1: "The H-rich regions are 55 to 245 µm: two slices or more.",
                        2: "A dry clast reads about 1.3 in every slice where it is.",
                        3: "The five slices measure Σ as Measure Σ does, at other heights."},
         explanation="The noise of different slices is independent (drawn anew in each); a clast is not: an H-rich "
                     "region (55 µm or more) spans two slices of 27.5 µm or more. A real H-rich region is still "
                     "bright one slice up and one slice down; this one falls back to the matrix at once.",
         hints=["What is above and below a clast? and a speck?"], title="Q5. A spot or noise?")
q.choice("The three large clasts of a piece lie within about 1 mm of each other. How does that help you?",
         ["They sit in one cluster: around a card at 3 or more, look for its bright neighbors.",
          "It does not: they are placed at random, each on its own, anywhere in the piece.",
          "It means the piece was cut through a single clast, seen three times in the slices.",
          "It means the hydrogen moved after the rock formed."],
         answer=0, why={1: "Naver et al. found the H-rich phases in localized clusters, and the twin places them so.",
                        2: "They are distinct clasts, of different sizes.",
                        3: "The water is bound in minerals: it does not wander through a rock."},
         explanation="Naver et al. found the H-rich phases in localized clusters: one bright H-rich spot is the best "
                     "clue to where the large ones are. On the drilling table, the yellow circle of 1 mm shows them.",
         hints=["The map of the drilling table: where do your blue dots sit?"], title="Q6. Clusters")
""")
