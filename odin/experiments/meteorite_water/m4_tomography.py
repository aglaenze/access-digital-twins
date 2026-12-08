"""Module 4 of the meteorite: the tomography (30 images over 180°), the sinogram, filtered back-projection (filter and
number of angles compared), the slices. Texts from gen_page.py (part 4, X9) and gen_notebooks.py (parts 4, 5, Q1-Q3)."""

PY_SINOGRAM = r"""
import numpy as np, matplotlib.pyplot as plt
import odin_reduction as red, odin_radiography as tomo
FOLDER = "@FOLDER@"                 # the folder of your proposal
rows = [r for r in red.measurements(FOLDER) if r.get("detector") == "camera" and r["pixels"] == 512]
path = lambda r: FOLDER + "/" + r["file"]
single = [r for r in rows if not r["title"].startswith("tomography")]
OPEN = path([r for r in single if r["kind"] == "open beam"][-1])
DARK = path([r for r in single if r["kind"] == "dark"][-1])
TOMO = []                           # the last tomography, from its image at 0°
for r in rows:
    if r["title"].startswith("tomography") and r["kind"] == "sample":
        TOMO = [] if r["stage_rot_deg"] == 0 else TOMO
        TOMO.append(path(r))
angles, P = tomo.sinogram(TOMO, OPEN, DARK)          # P[angle, row, x'] = -ln T
n = P.shape[2]
y = @y1@                                             # mm: the height of the slice (the largest clasts)
row = int(round(y / tomo.pixel_mm(n) + (n - 1) / 2))
plt.imshow(P[:, row, :], aspect="auto", origin="lower", cmap="magma",
           extent=(*tomo.extent()[:2], angles[0], angles[-1] + 3))
plt.xlabel("x' on the camera (mm)"); plt.ylabel("angle θ (°)"); plt.show()
sl = tomo.fbp(angles, P[:, row, :], pixel_mm=tomo.pixel_mm(n), filter="ramp + Hamming window")   # Σ(z, x), cm⁻¹
plt.imshow(sl, origin="lower", extent=tomo.extent(), cmap="magma", vmin=0, vmax=2)
plt.xlim(-4.6, 4.6); plt.ylim(-1.6, 1.6); plt.colorbar(label="Σ (cm⁻¹)"); plt.show()
"""


# code level 3: "Write your own analysis"
OWN_SLICE_GIVEN = r"""
import numpy as np, matplotlib.pyplot as plt
rec = M.kit.reconstruction(M)                        # your tomogram: rec.horizontal(y_mm) -> the slice Σ(z, x), cm⁻¹
y_mm = M.truth["y1"]                                 # the height of the largest clasts of this piece
sigma_max = None
"""
OWN_SLICE_SOLUTION = r"""
sl = rec.horizontal(y_mm)
plt.imshow(sl, origin="lower", cmap="magma", vmin=0, vmax=2)
plt.colorbar(label="Σ (cm⁻¹)")
plt.show()
sigma_max = float(np.nanmax(sl))
print(f"the largest Σ in this slice: {sigma_max:.2f} cm⁻¹ (the matrix: about {np.nanmedian(sl[sl > 0.2]):.2f})")
"""


def make(P):
    P.md(r"""
## Why a tomography?

A radiograph adds up everything along the beam. If the sample is turned, the same small clast is seen along other
lines, and from all these lines together the attenuation of each point inside can be found: a **tomography** (from
the Greek *tomos*, a slice). The sample turns on the rotation stage, one radiograph is taken at each angle, and a
computer rebuilds $\Sigma$ at every point, slice by slice.
""")
    P.figure("meteorite_tomography.png", "One horizontal slice of the piece (8 mm × 2 mm), seen from above. A "
             "radiograph adds up everything along the beam (left): two clasts one behind the other make one peak. "
             "Turning the sample and taking radiographs over 180° (middle) gives back each slice by filtered "
             "back-projection (right). The H-rich clasts, about 0.3 mm across, are drawn 3 times larger.")
    P.md(r"""
**Reading the figure.** *Left*: one slice seen from above, the beam coming from the bottom; the profile under it is
what one row of the camera records: two clasts on the same line of sight add up into one peak. *Middle*: the sample
turns; at each angle the camera records another profile, and the two clasts move apart and together again. *Right*:
from all the profiles, the slice is rebuilt, and the two clasts appear separately, each at its depth.

**The measurement.** The high-resolution setup, the sample turned in steps of 6° over 180°, one image of 1200 s at
each angle: 30 images, **10 hours of beam** (the twin computes them in two to three minutes). Why 30 long images rather
than 60 short ones? The noise of the slices depends on the neutrons counted in all, the same in both cases (10 hours):
the twin gives the same contrast for the clasts either way. Fewer angles only add faint streaks near the edges of the
slices, and the computer has half the images to make. The dark and the long open beam of the high-resolution setup divide every image. For comparison, Naver *et al.* took 1125 images of 4 minutes at ICON (75 hours), with pixels of
6.2 µm.
""")
    P.measure(r"""
### Your tomography, with the panel

Card **Beam**: *Choppers* **natural (band-pass + T0)**, *Pinhole* **0.01**, *Shutter* **open**; card **Sample**:
*Stage x* **0**; card **Each measurement**: *Time* **1200** s, title "tomography"; card **Detector B · Camera**:
*Resolution* **high resolution (512 px, 27.5 µm)**, *Projections* **30** (one every 6°), then **Run the tomography**. The bar counts the
images; the rest of the page uses them once the 30 are taken (click *Refresh my files*, then go on).
""", r"""
### Your tomography, in NICOS

`tomography(t, step, title, pixels)`: one image of t seconds every `step` degrees from 0 to 180° (excluded), then back
to 0°.

```
move(choppers, 'natural', pinhole, 0.01, diffuser, 'in', shutter, 'open', stage_x, 0)
tomography(1200, 6, 'tomography', 512)
```

Your files appear below (click *Refresh my files* once NICOS has finished).
""")
    P.md(r"""
## While the tomography runs

The twin computes one image after the other, a few seconds each: the whole tomography takes a few minutes here
(hours of beam on ODIN: question 1). The bar of the panel counts the images, and the panel shows the last
one taken: watch the piece turn. Meanwhile, three questions prepare what you will do with the images.
""")
    P.code(r"""
q.number(f"**Beam time.** Your tomography takes {M.kit.N_TOMO} images of {M.kit.T_TOMO:g} s each. How many **hours** of "
         "beam is that on ODIN (the turns of the stage take no beam)?",
         value=M.kit.N_TOMO * M.kit.T_TOMO / 3600, tol=0.05, rel=True, unit="h",
         mistakes=[(M.kit.N_TOMO * M.kit.T_TOMO / 60, "that is in minutes; divide by 60 again for hours")],
         hints=["Number of images × time per image, in seconds; then 3600 s in an hour."],
         explanation=f"{M.kit.N_TOMO} × {M.kit.T_TOMO:g} s = {M.kit.N_TOMO * M.kit.T_TOMO:g} s = "
                     f"{M.kit.N_TOMO * M.kit.T_TOMO / 3600:g} h. Naver et al. took 1125 images of 4 minutes at ICON: "
                     "75 hours. Beam time is the price of a tomography: the number of images and their length are "
                     "chosen to see what must be seen, no more.", title="Q1. The price of a tomography")
q.choice("Why does a tomography with a parallel beam need 180° only, not 360°?",
         ["Turning by 180° shows the same lines through the sample, crossed in the other direction: the same "
          "projection, mirrored.", "To save time: 360° would be better but too long.",
          "Because the stage cannot turn further."],
         answer=0, why={1: "The extra 180° hold no new information (only less noise, as longer images would).",
                        2: "It can (−180° to 180°)."},
         explanation="With parallel rays, p(θ + 180°, x') = p(θ, −x'). A cone beam (X-ray tubes) needs 360°; ODIN's "
                     "beam is nearly parallel (L/D large).", hints=["Draw the lines through the sample at θ and at θ + 180°."],
         title="Q2. 180°")
q.number("**Where does a clast land on the camera?** Turned by θ, a point of the slice at (x, z) is seen at "
         "x′ = x cos θ + z sin θ on the camera (z: the depth along the beam at 0°). A clast sits at x = 2.0 mm, "
         "z = 0.5 mm. At **θ = 90°**, at which x′ (mm) does it appear?",
         value=0.5, tol=0.05, unit="mm",
         mistakes=[(2.0, "that is where it appears at θ = 0°: cos 90° = 0 and sin 90° = 1"),
                   (2.5, "x′ is not x + z: each is weighted by cos θ or sin θ")],
         hints=["cos 90° = 0 and sin 90° = 1."],
         explanation="x′ = 2.0 × 0 + 0.5 × 1 = 0.5 mm. Turned by 90°, the beam runs along x: what was across becomes "
                     "the depth, and the depth becomes the position on the camera. As θ goes from 0° to 180°, x′ swings "
                     "from 2.0 mm to −2.0 mm along a sine curve: the trace of the clast in the sinogram below.",
         title="Q3. A point on the camera")
""")
    P.md(r"""
## The sinogram

For one row of pixels (one height $y$), the projections $-\ln T$ at all the angles, one line per angle: each point of
the slice draws a sine curve, $x' = x\cos\theta + z\sin\theta$ (hence the name). The piece (8 × 2 mm) makes a band
whose width swings between 2 mm (seen edge-on) and 8 mm (seen face-on). *Show the sinogram* reads your tomography; the
height starts at the largest clasts of this piece.
""")
    P.code(r"""
import odin_radiography as tomo
SINO = {}
ysino = w.FloatSlider(value=round(M.truth["y1"] / 0.0275) * 0.0275, min=-6.0, max=6.0, step=0.0275,
                      description="Height y (mm)", readout_format=".2f", layout=w.Layout(width="460px"))
btn_sino = w.Button(description="Show the sinogram", button_style="success", icon="chart-area",
                    layout=w.Layout(width="auto"))
img_sino, txt_sino = live_view.FigureImage(), w.HTML()
def show_sino(_=None):
    files = M.kit.tomography(M)
    _, O, D = M.kit.images(M, "high resolution")
    if len(files) < 10 or O is None:
        txt_sino.value = "No tomography in your folder yet: run it above, then click again."
        return
    if SINO.get("files") != files:
        txt_sino.value = "Reading the images..."
        a, p = tomo.sinogram(files, O, D)
        SINO.update(files=files, angles=a, P=p)
    a, p = SINO["angles"], SINO["P"]
    n = p.shape[2]
    row = int(round(ysino.value / tomo.pixel_mm(n) + (n - 1) / 2))
    with img_sino:
        fig, ax = plt.subplots(figsize=(7, 4))
        im = ax.imshow(p[:, row, :], aspect="auto", origin="lower", cmap="magma",
                       extent=(*tomo.extent()[:2], a[0], a[-1] + np.median(np.diff(a))))
        fig.colorbar(im, ax=ax, label="−ln T")
        ax.set(xlabel="x' on the camera (mm)", ylabel="angle θ (°)", title=f"Sinogram at y = {ysino.value:.2f} mm")
    txt_sino.value = f"{len(a)} angles from {a[0]:g}° to {a[-1]:g}°, images of {n} × {n} pixels."
btn_sino.on_click(show_sino)
ysino.observe(live_view.throttled(lambda: show_sino() if img_sino.value else None), "value")
display(w.VBox([w.HBox([btn_sino, ysino]), txt_sino, img_sino]))
show_sino()
""")
    P.python("the sinogram and one slice", PY_SINOGRAM)
    P.own(r"""
Your tomogram is loaded below (`rec`). Take the horizontal slice at the height `y_mm` of the largest clasts, show it,
and put in `sigma_max` the largest $\Sigma$ in it (cm⁻¹). Then run the test.
""", OWN_SLICE_GIVEN, "M.check('sigma_max', sigma_max, float(np.nanmax(rec.horizontal(y_mm))), 0.01, rel=True)",
          OWN_SLICE_SOLUTION, name="slice", timeout=120)
    P.md(r"""
**Reading the sinogram.** Bright means more attenuation along that line. At 0° and near 180° the beam crosses the 2 mm
thickness of the piece: the band is wide (the 8 mm of its face) and faint. At 90° the beam crosses its 8 mm width: the
band is narrow (2 mm) and bright, with much more rock on each line of sight. Outside the band, $-\ln T \approx 0$:
nothing in the beam. A small clast traces a thin sine curve through the band, faint, because the clast is small.

## From the sinogram to a slice: filtered back-projection

**Back-projection** smears each projection back across the slice, along the direction it was taken from, and adds
them: a point of the slice that attenuates gets a contribution from every angle, but each projection also smears it
along a whole line. The sum is the slice, blurred (every point becomes a star fading as 1/r). **Filtering** each
projection first with a **ramp** (multiplying its Fourier components by their frequency $|k|$) removes this blur
exactly, and gives $\Sigma$ in cm⁻¹. The ramp also amplifies the noise, which sits at high frequencies; a **window**
(Hamming) rolls the highest frequencies off. With **fewer angles**, the gaps between the directions show: streaks.

Try the combinations; the line below the slice gives $\Sigma$ in the matrix at the center (mean) and its noise
(standard deviation).
""")
    P.code(r"""
flt = w.ToggleButtons(options=list(tomo.FILTERS), value="none", description="Filter")
every = w.ToggleButtons(options=[("all angles", 1), ("1 in 2", 2), ("1 in 4", 4)], value=1, description="Angles")
img_rec, txt_rec = live_view.FigureImage(), w.HTML()
def rec(_=None):
    if "P" not in SINO:
        show_sino()
    if "P" not in SINO:
        txt_rec.value = "No tomography yet."
        return
    a, p = SINO["angles"], SINO["P"]
    n = p.shape[2]
    r = int(round(ysino.value / tomo.pixel_mm(n) + (n - 1) / 2))
    sl_ = tomo.fbp(a[::every.value], p[::every.value, r, :], pixel_mm=tomo.pixel_mm(n), filter=flt.value)
    with img_rec:
        fig, ax = plt.subplots(figsize=(8, 3.6))
        im = ax.imshow(sl_, origin="lower", extent=tomo.extent(), cmap="magma",
                       **({} if flt.value == "none" else dict(vmin=0, vmax=2.0)))
        fig.colorbar(im, ax=ax, label="Σ (cm⁻¹)" if flt.value != "none" else "(not in cm⁻¹)")
        ax.set(xlim=(-4.6, 4.6), ylim=(-1.6, 1.6), xlabel="x (mm)", ylabel="depth z (mm)",
               title=f"y = {ysino.value:.2f} mm: {flt.value}, {len(a[::every.value])} angles")
    m = sl_[n // 2 - 15:n // 2 + 15, n // 2 - 60:n // 2 + 60]
    txt_rec.value = (f"Matrix at the center: Σ = <b>{m.mean():.3f}</b>, noise (std) <b>{m.std():.3f}</b>"
                     + ("  (no filter: not a Σ)" if flt.value == "none" else " cm⁻¹"))
for c_ in (flt, every):
    c_.observe(live_view.throttled(rec), "value")
display(w.VBox([flt, every, img_rec, txt_rec]))
rec()
""")
    P.code(r"""
q.choice("What does the ramp filter do, and what does the window add?",
         ["The ramp removes the blur of plain back-projection (Σ in cm⁻¹, sharp edges) but amplifies the noise; the "
          "window reduces the noise at the cost of a little sharpness.",
          "The ramp reduces the noise; the window sharpens.", "Both only change the colors."],
         answer=0, why={1: "The other way round: compare the noise printed for 'ramp' and for the window.",
                        2: "Compare the values of Σ printed: without a filter they are not Σ at all."},
         explanation="Back-projection weights the low spatial frequencies too much (1/r blur); |k| restores the balance. "
                     "The highest frequencies are mostly noise: the Hamming window rolls them off.",
         hints=["Compare the noise and the sharpness of the three filters."], title="Q4. The filter")
q.choice("Choose *1 in 4* (one projection in four: about 8 angles over 180°), with the ramp and the window. What "
         "happens?",
         ["Streaks: the slice is under-sampled in angle; the outline of the piece stays, the small clasts drown in the "
          "artifacts.",
          "Nothing: the slice is the same with fewer angles.",
          "The slice gets brighter: fewer images, less attenuation.",
          "The slice gets sharper, because each angle weighs more."],
         answer=0, why={1: "Look at the straight lines that cross the slice and leave the piece.",
                        2: "Σ in the matrix stays about the same (compare the mean printed); the artifacts grow.",
                        3: "Sharpness comes from the pixels and the blur of the pinhole, not from the number of angles."},
         explanation="Each projection back-projects a line across the slice; with few directions, the lines do not "
                     "cancel between them and show as streaks. About (π/2) × (pixels across the object) angles are "
                     "needed for a slice without streaks everywhere; fewer angles trade beam time against artifacts, "
                     "worst at the edges and around the bright clasts.",
         hints=["Compare *all angles* and *1 in 4* with the same filter."], title="Q5. The angles")
""")
    P.md(r"""
**Reading the slices.** Without a filter the slice is a blurred glow and its values are not $\Sigma$. With the ramp,
the outline of the piece is sharp and the matrix has the $\Sigma$ of module 3, but the slice is grainy; the window
lowers the grain (compare the noise printed) at the cost of a little sharpness. With 1 angle in 4 (about 8 angles), streaks
cross the slice. The rings centered on the rotation axis are an artifact: the noise of the open beam, the same in every
projection.

""")
    P.code(r"""
q.choice("Where do the **rings** centered on the rotation axis come from?",
         ["From the open beam: its noise is the same in every projection, and a fixed pixel back-projected from all the "
          "angles draws a circle around the axis.",
          "From the clasts, which are round.",
          "From the rotation stage, which wobbles.",
          "From the dark image."],
         answer=0, why={1: "Clasts are where they are; rings are centered on the axis whatever the sample.",
                        2: "The twin's stage does not wobble; a wobble would blur, not draw rings.",
                        3: "The dark is small and also the same in all images, but it is subtracted from both S and O."},
         explanation="A pixel that is always a little too bright (the noise of the open beam that divides every image) "
                     "is at the same distance from the axis at every angle: back-projected, it draws a circle. Hence "
                     "a long open beam.", hints=["What is the same in all the projections?"],
         title="Q6. The rings")
""")
    P.md(r"""
## Look inside

The reconstruction with ramp + Hamming and all the angles, slice by slice. Left: a **horizontal slice** at the height
$y$ you choose, seen from above ($x$ across, $z$ the depth along the beam at 0°). Right: a **vertical slice** at the
depth $z$ you choose. The color is $\Sigma$ in cm⁻¹. Move the sliders through the piece: module 5 will look at the
bright spots.
""")
    P.code("M.kit.explorer_when_ready(M, measure=False)")
    if int(P.opt["code"]) >= 2:
        P.md(r"""
### Tools for your own analysis

The pages show the code behind each figure (*Show this in Python*). The functions it uses, to go further on your own:

- the files: `red.measurements(FOLDER)` (`odin_reduction`): the logbook of the proposal folder, read from the files;
- camera images: `tomo.image(file)`, `tomo.transmission(sample, open, dark)`, `tomo.sinogram(files, open, dark)`,
  `tomo.fbp(angles, sinogram_of_a_row, pixel_mm=tomo.pixel_mm(n), filter=...)` (the filters: `tomo.FILTERS`);
- `rec = tomo.Reconstruction(files, open, dark)`: `rec.horizontal(y_mm)`, `rec.vertical(z_mm)`,
  `rec.value(x_mm, y_mm, z_mm, r_mm)`; `tomo.extent()` for `imshow` (`odin_radiography` as `tomo`);
- `tomo.effective_sigma(ncrystal_cfg, spectrum)` with `VirtualOdin(session="s").camera_spectrum()` (after `move` to
  your chopper mode and pinhole): Σ of a material in ODIN's beam, to compare with Naver *et al.* (Table S1, 25 meV);
- the events of the Timepix3: `odin_reduction.reduce(sample, open, dark)` (module 3).
""")
    P.further("The number of angles of a tomography.", r"""
N = 8 / 0.0275
q.number("A rule of thumb: a tomography needs about (π/2) × N projections over 180°, N the number of pixels across the "
         "object, to sample the edge of the slices as finely as their middle. The piece is 8 mm wide and the pixels "
         "27.5 µm. How many projections?",
         value=np.pi / 2 * N, tol=15,
         mistakes=[(N, "that is N, the pixels across the piece; multiply by π/2"),
                   (np.pi * N, "π × N: the rule is (π/2) × N over 180°"), (30, "that is what you took")],
         hints=["N is the width of the piece divided by the size of a pixel, both in the same unit.", "Then apply the rule of the question: N × π/2."],
         explanation=f"N = 8 / 0.0275 = {N:.0f}, × π/2 = {np.pi / 2 * N:.0f} projections. You took 30, to keep 10 hours "
                     f"of beam; {np.pi / 2 * N:.0f} images of 600 s would take {np.pi / 2 * N * 600 / 3600:.0f} hours. With too few "
                     "angles, the edges of the slices are smeared and streaked while the middle stays good: the usual "
                     "trade between beam time and quality.", title="X1. How many angles?")
""")
