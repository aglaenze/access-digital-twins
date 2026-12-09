"""Module 8 of the meteorite: the game (as the game of the iron exercise, odin/odin_games.py: a beamtime budget, a
hidden answer, a score). The second piece of the stone: plan a tomography within 4 hours of beam, find the richest
clast and send its position to the Mars team (kit.game)."""


def make(P):
    P.md(r"""
## A second piece, and one night of beam

The Mars team is delighted, and in a hurry: their ion probe is booked for the day after tomorrow. They send **a
second piece of the same stone**, of the same size, and ask where to drill it too. ODIN is shared: Maja can give you
**4 hours of beam tonight**, not the hours of your tomography of module 3.

**Your mission.** Plan the measurement yourself, run it, then put the cross on the richest clast you can find and
send its position. The answer is checked against the piece itself:

- **100 points** if the drill hits one of the three large H-rich clasts (those of 0.15 to 0.4 mm, the grains the ion
  probe needs); **60 points** for a smaller H-rich clast; nothing if the drill hits dry rock;
- with a hit, **1 point for every 2 minutes of beam you did not use**: beam time is precious.

**What to weigh** (the camera lab and the tomography): the high-resolution setup sees small clasts but counts few neutrons per pixel;
the standard setup counts many more but blurs 0.17 mm. The noise of the slices depends on the neutrons counted in all
the projections together; fewer angles add streaks near the edges. And every image needs the dark and the open beam,
which count in the budget too. Your tomography is taken once: think before you click.
""")
    P.code("M.kit.game(M)")
    P.md(r"""
### While it runs

Three questions to choose where to put the cross.
""")
    P.code(r"""
q.choice("You found a bright spot. Its Σ is **1.8 times** that of the matrix around it. Do you send it?",
         ["Not yet: 1.8 times the matrix is what magnetite or ilmenite give, without any hydrogen; an H-rich clast gives "
          "3 to 4 times.",
          "Yes: it is brighter than the matrix, so it holds water.",
          "Yes: any spot brighter than the matrix is a clast.",
          "No: water makes a spot darker."],
         answer=0, why={1: "Iron oxides are brighter than the matrix too (the ruler of the suspects, module 4).",
                        2: "Clasts without hydrogen are only 1.3 times the matrix; oxides 1.6 to 1.8 times.",
                        3: "Hydrogen removes neutrons: an H-rich region has a larger Σ, so it is brighter."},
         explanation="The ratio to the matrix is the test of module 4: only hydrogen reaches 3 to 4 times. A bright grain "
                     "of 1.8 is an iron oxide: drilling it would bring back a dry grain.",
         hints=["Naver et al.: no mineral without hydrogen reaches twice the matrix."], title="Q1. Bright is not enough")
q.choice("With fewer neutrons than in module 3, the slices are noisier. How do you avoid sending a spot of noise?",
         ["Measure Σ in the ball around the cross (it averages about 40 voxels), and check the spot on the slices "
          "above and below: a clast is there in several slices, a speck of noise in one.",
          "Take the single brightest pixel of the slice.",
          "Choose the spot in the middle of the piece: the clasts are always there.",
          "Noise cannot look like a clast."],
         answer=0, why={1: "The brightest single pixel of a noisy slice is very often noise.",
                        2: "The clasts are drawn anywhere in the piece.",
                        3: "A noise of 0.3 to 0.6 cm⁻¹ per voxel can make one voxel as bright as a clast."},
         explanation="An average over N voxels lowers the noise by √N (about 6 for 40 voxels); a real clast of 0.15 mm "
                     "or more spans several slices of 27.5 µm, noise does not.",
         hints=["What does *Measure Σ* average over?"], title="Q2. A spot or noise?")
q.choice("The three large clasts of a piece are close to each other (within about 1 mm). What does that tell you?",
         ["They sit in one cluster: once you have found one bright H-rich spot, look around it for the larger ones.",
          "Nothing: they are placed at random, each on its own.",
          "That the piece was cut through a single clast.",
          "That the hydrogen moved after the rock formed."],
         answer=0, why={1: "Naver et al. found the H-rich clasts in clusters, and the twin places them so.",
                        2: "They are distinct clasts, of different sizes.",
                        3: "The water is bound in minerals: it does not wander through a rock."},
         explanation="Naver et al. found the H-rich phases in localized clusters: one bright H-rich spot is the best clue to "
                     "where the large ones are.", hints=["Module 3: Alone or not?"], title="Q3. Clusters")
""")
