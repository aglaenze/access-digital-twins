"""Module 3 of the meteorite: Σ of the matrix from the high-resolution radiograph, the spectrum of the beam, the
contrast of a clast in a radiograph; then the same radiograph neutron by neutron with the Timepix3 and the reduction of
ESS, and the raw data of both detectors. Texts from the former pages of odin/exercises/meteorite_imaging (BSc parts 3, 5,
bonus; MSc part 3; the course page of 2026-11-23: the Timepix3, Reduce and the raw data)."""
from page_texts import measurement_table, transmission_md

PY_SIGMA = r"""
import numpy as np
import odin_reduction as red, odin_radiography as tomo
FOLDER = "@FOLDER@"                 # the folder of your proposal
rows = [r for r in red.measurements(FOLDER) if r.get("detector") == "camera" and r["pixels"] == 512
        and not r["title"].startswith("tomography")]
last = lambda kind: FOLDER + "/" + [r for r in rows if r["kind"] == kind][-1]["file"]
T = tomo.transmission(last("sample"), last("open beam"), last("dark"))
n = T.shape[0]
c, h = n // 2, int(round(1.0 / tomo.pixel_mm(n)))                  # the 2 x 2 mm square at the center
Tc = float(np.nanmean(T[c - h:c + h, c - h:c + h]))
L = 0.2                                                            # cm: the thickness of the piece along the beam
print(f"T = {Tc:.4f}  ->  Σ = -ln T / L = {-np.log(Tc) / L:.3f} cm⁻¹")
"""


def make(P):
    P.md(r"""
## From the transmission to Σ

In a uniform material, the neutrons are removed at the same rate all along their path: each millimeter removes the
same **fraction** of those that are left. That gives the law of attenuation

$$T = e^{-\Sigma L} \qquad\Longrightarrow\qquad \Sigma = -\frac{\ln T}{L}$$

$\Sigma$, the **attenuation coefficient** (cm⁻¹), belongs to the material: it adds up what each kind of atom removes
(by absorption and by scattering), times how many atoms there are per cm³. Measuring $\Sigma$ tells what a region is
made of. At 0° the beam crosses the 2 mm thickness of the piece: $L$ = 0.2 cm, mostly through the matrix (the fine
grains between the clasts).

Show the transmission of your high-resolution images again, then compute $\Sigma$ from the mean $T$ in the cyan
square.
""")
    P.code("R3 = {}\nM.kit.radiograph_box(M, 'high resolution', 0.0, R3)")
    P.code(r"""
btn_s = w.Button(description="Compute Σ", button_style="success", icon="calculator", layout=w.Layout(width="auto"))
res_s = w.HTML()
def compute_sigma(_=None):
    if "T" not in R3:
        res_s.value = "Show the transmission first (above)."
        return
    T_ = R3["T"]
    R3["sigma"] = -np.log(T_) / 0.2
    res_s.value = (f"T = {T_:.4f} through L = 0.2 cm: <b>Σ = −ln T / L = {R3['sigma']:.3f} cm⁻¹</b>")
btn_s.on_click(compute_sigma)
display(w.VBox([btn_s, res_s]))
""")
    P.python("Σ of the matrix from the radiograph", PY_SIGMA)
    P.own(r"""
The transmission in the cyan square is `T_center` (set by the cell below, from your images). Compute the attenuation
coefficient of the matrix, in cm⁻¹, through $L$ = 0.2 cm, and put it in the variable `sigma`. Then run the test.
""", "T_center = R3.get('T')\nprint('T_center =', T_center)\nsigma = None",
          "M.check('Σ of the matrix', sigma, -np.log(T_center) / 0.2, 0.01, unit='cm⁻¹', rel=True)",
          "sigma = -np.log(T_center) / 0.2")
    P.code(r"""
t = M.truth
q.number("**Σ of the matrix.** Your value of Σ from the radiograph (cm⁻¹, in ODIN's beam), two decimals:",
         value=t["sigma_matrix"], accept=(0.9 * t["sigma_matrix"], 1.12 * t["sigma_matrix"]), unit="cm⁻¹",
         mistakes=[(t["icon_matrix"], "that is the value measured at ICON, with faster neutrons; give yours")],
         hints=["Show the transmission, then click *Compute Σ*.", "Σ = −ln T / x, with x the thickness of the piece in cm."],
         explanation=f"About {t['sigma_matrix']:.2f} cm⁻¹ (the twin's matrix: {t['sigma_matrix']:.3f} cm⁻¹ in this "
                     "beam). Your value includes the few clasts on the lines of sight of the square, and the noise.",
         title="Q1. Σ of the matrix")
""")
    P.md(r"""
**Why not the 0.45 cm⁻¹ of Naver *et al.*?** They measured the same matrix at ICON (PSI), whose neutrons are faster
(their spectrum peaks at 1.8 Å). The beam of ODIN comes from a cold moderator: its neutrons are slower (the camera
sees a mean wavelength printed below). Most materials attenuate slow neutrons more (absorption grows as the
wavelength, and so does the scattering by hydrogen): the same rock gives a larger $\Sigma$ on ODIN. **Ratios** between
two materials change much less: this is why the next modules compare a spot with the matrix around it.
""")
    P.code(r"""
t = M.truth
display(Markdown(f"In ODIN's beam (natural mode, 1 cm pinhole) the camera sees neutrons of mean wavelength "
                 f"**{t['lam_mean']:.1f} Å** (computed by the twin from the McStas model of ODIN). The matrix of this "
                 f"piece: Σ = {t['icon_matrix']:.2f} cm⁻¹ at ICON (1.8 Å, measured), {t['sigma_matrix']:.2f} cm⁻¹ in "
                 f"ODIN's beam (computed by NCrystal from its composition)."))
""")
    P.code(r"""
t = M.truth
q.choice(f"Why is Σ of the matrix larger on ODIN than at ICON ({t['icon_matrix']:.2f} cm⁻¹)?",
         ["ODIN's neutrons are slower (longer wavelength), and the rock attenuates slow neutrons more.",
          "The piece is thicker on ODIN.",
          "ODIN's camera is less efficient.",
          "The matrix has changed since it was measured."],
         answer=0, why={1: "It is the same piece: 2 mm along the beam at 0°.",
                        2: "The efficiency of the camera divides out in T = (S − D)/(O − D): the open beam has it too.",
                        3: "A rock 4.4 billion years old does not change in a few years."},
         explanation=f"Mean wavelength {t['lam_mean']:.1f} Å on ODIN against about 1.8 Å at ICON: absorption and "
                     "hydrogen scattering grow with the wavelength. The camera adds all the wavelengths: its Σ is an average "
                     "over the spectrum.",
         hints=["Read the line on the wavelengths above."], title="Q2. Two instruments")
""")
    P.md(r"""
## What one radiograph cannot tell

A hydrogen-rich clast has a much larger $\Sigma$ than the matrix. But in a radiograph the beam crosses the whole
2 mm: a clast of 0.3 mm replaces only 0.3 mm of matrix on its line of sight, and its contrast is only the difference
of $\Sigma$ over its own thickness:

$$\frac{T_\text{line with clast}}{T_\text{matrix}} = e^{-(\Sigma_\text{clast} - \Sigma_\text{matrix})\, d}$$
""")
    P.code(r"""
t = M.truth
dS = t["sigma_h1"] - t["sigma_matrix"]
contrast = 100 * (1 - np.exp(-dS * 0.03))
q.number(f"**The contrast of a clast.** In ODIN's beam an H-rich region has Σ = {t['sigma_h1']:.2f} cm⁻¹ and the matrix "
         f"{t['sigma_matrix']:.2f} cm⁻¹. By how much does a region 0.3 mm thick lower the transmission of a line that "
         "crosses it, compared with the matrix around (%)?",
         value=contrast, tol=0.05, rel=True, unit="%",
         mistakes=[(100 * (1 - np.exp(-dS * 0.3)), "0.3 mm is 0.03 cm, not 0.3 cm"),
                   (100 * (1 - np.exp(-t["sigma_h1"] * 0.03)), "only the difference of Σ counts: the matrix it "
                                                                "replaces attenuated too")],
         hints=["1 − exp(−(Σ_clast − Σ_matrix) × d), with d the size of the clast in cm."],
         explanation=f"1 − e^(−{dS:.2f} × 0.03) = {contrast:.1f} %: a few %, about the noise of one pixel of your "
                     "radiograph, and blurred over the neighbors. The clasts are there, but hard to see in one image.",
         title="Q3. A faint contrast")
q.choice("A dark speck in your high-resolution radiograph: what can't the radiograph tell?",
         ["Where it is along the beam (front, middle or back), and whether it is one grain or several in a row.",
          "Its position across the beam (x, y).",
          "Whether it attenuates more than the matrix.",
          "Nothing: one radiograph tells everything."],
         answer=0, why={1: "x and y are the position on the image: that the radiograph gives.",
                        2: "Darker means more attenuation along that line: that it tells.",
                        3: "A radiograph is a projection: the depth is lost."},
         explanation="A radiograph is a projection: everything along the line of sight is added. To place the speck "
                     "in depth, and to get its own Σ, the sample must be imaged from many angles: a tomography "
                     "(module 4).", hints=["What does the beam add up?"], title="Q4. A projection")
""")
    P.md(r"""
## Neutron by neutron: the other detector of ODIN, and the reduction of ESS

Your camera images add up the light of all the neutrons of the exposure. ODIN has a second detector, the
**Timepix3** camera, which records **each neutron** as one *event*: the pixel it arrived in, and its arrival time
after the pulse (its time of flight, so its wavelength: *Time of flight: the clock that measures the
wavelength*, in "Introduction to ODIN"). A file of the Timepix3 is therefore not an image but a list of millions of
events. Here you take the same three measurements with it, then turn the events into a
transmission with the **data-reduction software of ESS**, the open-source Python packages that will reduce the real
data of ODIN.

**Why the camera for the rest of this experiment?** The Timepix3 records at most a few million neutrons per second
(each neutron lights a cluster of pixels, and the chip reads a limited number of pixel hits per second), and each
neutron is a line of the file. The integrating camera has no such limit and finer pixels; it loses the time of each
neutron, which a radiograph of the whole beam does not need. The Timepix3 is the detector of the measurements that
need the wavelength (Bragg edges, strain: other requests of ODIN).
""" + transmission_md("sample out: stage at 500 mm") + r"""
**The counts to take** with the Timepix3 (natural mode, pinhole 1 cm):

""" + measurement_table([
        ("C1", "dark", "closed", "0 (in)", "4"),
        ("C2", "open beam", "open", "500 (out)", "4"),
        ("C3", "meteorite at 0°", "open", "0 (in)", "4"),
    ], ("Step", "Count", "Shutter", "Stage x (mm)", "Time (s)")) + r"""

Four seconds are enough: millions of neutrons reach the detector (the panel prints how many). A count takes longer
than 4 s here: the twin draws the neutrons one by one and writes each of them to the file. During the count, watch
the detector image fill up, and the **histogram of the arrival times** after each pulse: the slow neutrons, of long
wavelength, arrive late.
""")
    if P.opt["measure"] == "nicos":
        P.md(r"""
### Your counts, in NICOS

Tab **Instrument interaction**, one command at a time (`count(t, title=...)` counts with the Timepix3 and writes the
events to a file of your proposal):

```
move(choppers, 'natural', pinhole, 0.01, diffuser, 'in', stage_rot, 0)
move(shutter, 'closed', stage_x, 0)
count(4, title='dark (Timepix3)')
move(shutter, 'open', stage_x, 500)
count(4, title='open beam (Timepix3)')
move(stage_x, 0)
count(4, title='meteorite 0 deg (Timepix3)')
```
""")
        P.code("M.kit.nicos_box(M)")
    else:
        P.md(r"""
### Your counts, with the panel

The panel below shows the Timepix3 only. Card **Beam**: *Choppers* **natural (band-pass + T0)**, *Pinhole*
**0.01**; card **Each measurement**: *Time* **4** s and a title. Then for each line of the table: set the *Shutter*
and the *Stage x*, and click **Count** (card **Detector A · Timepix3**).
""")
        P.code("M.kit.panel(M, detectors=('timepix',))")
    P.md(r"""
### The reduction, in five steps

*Reduce* processes your three event files with the reduction of ESS:

1. **read** the events of each file (`scippnexus`, into `scipp` arrays with units and uncertainties);
2. **time of flight to wavelength** for each neutron (`essreduce`, in the ESS imaging package `essimaging`), from the
   chopper settings and the distances read in the file;
3. **histogram** the neutrons in 128 × 128 pixels (here all the wavelengths together);
4. **normalize** each run by its **proton charge** (the number of protons that hit the target during the count,
   written in the file: it sets how many neutrons were made) and subtract the dark, scaled to its duration;
5. **divide** by the open beam: $T = (S - D)/(O - D)$, with its uncertainty from the counting noise.
""")
    P.code("R3E = {}\nM.kit.reduce_box(M, R3E)")
    P.code(r"""
t = M.truth
q.choice("Step 4 divides each run by its **proton charge**, not by its duration. Why?",
         ["The neutrons made are proportional to the protons on the target, and the beam varies from pulse to pulse "
          "and can stop for a moment: the charge counts the protons really delivered, the duration does not.",
          "To correct a change of the power of the source between two runs.",
          "Because the Timepix3 does not know how long it counted.",
          "To convert the counts into neutrons per second."],
         answer=0, why={1: "At ESS every pulse carries the same protons; the power sets their energy. A run at 5 MW "
                           "and one at 2 MW with the same charge do not have the same neutrons: the charge does not "
                           "correct that (module 1, Going further).",
                        2: "The file holds the start and end of the run, and the time of every pulse.",
                        3: "Dividing by the duration would do that; the charge gives neutrons per proton."},
         explanation="A short stop of the beam during the open beam would make it too weak, and every T too large, if "
                     "the runs were divided by their durations. Divided by the charge, each run counts per proton "
                     "delivered: the stop is corrected. The dark has no neutrons: it is scaled to its duration (the "
                     "noise of the detector grows with time, not with protons).",
         hints=["What happens to the neutrons when the beam stops for one second?"], title="Q5. Per proton")
q.number("**The same rock, another detector.** The reduction prints the mean T in the cyan square. Which Σ of the "
         "matrix does it give (cm⁻¹, two decimals)?",
         value=t["sigma_matrix"], accept=(0.85 * t["sigma_matrix"], 1.15 * t["sigma_matrix"]), unit="cm⁻¹",
         hints=["Σ = −ln T / L with L = 0.2 cm, as above."],
         explanation=f"About {t['sigma_matrix']:.2f} cm⁻¹, as with the camera: Σ belongs to the rock (for the same "
                     "spectrum of neutrons), not to the detector. With 4 s and 110 µm pixels the clasts are lost in "
                     "the noise and the blur: the tomography (module 4) uses the camera.",
         title="Q6. Σ from the events")
""")
    P.md(r"""
**Curious about what your files contain?** The two sections below show the raw data of each detector and the chain
of analysis from them to the results of this page, with the software used at each step, and a viewer of your own
files.
""")
    P.code("import analysis_chain\nanalysis_chain.section('odin_events', M.instrument, "
           "title='The raw data of the Timepix3 and its analysis chain (click to open)')")
    P.code("import analysis_chain\nanalysis_chain.section('odin_camera', M.instrument, "
           "title='The raw data of the camera and its analysis chain (click to open)')")
    P.further("Beam hardening, for neutrons (for X-ray users).", r"""
q.choice("For X-rays in a white beam, a thick sample **hardens** the beam (the soft photons are absorbed first), which "
         "biases the reconstruction. What happens to ODIN's neutron beam (natural mode: all the wavelengths from 1 to "
         "9 Å, added by the camera) crossing the hydrated meteorite?",
         ["The long wavelengths are removed more (absorption grows as λ, the scattering by hydrogen too): the mean "
          "wavelength goes down, the analog of beam hardening.",
          "Nothing: neutrons are not absorbed.",
          "The short wavelengths are removed more, as for X-rays.",
          "Each neutron changes its wavelength in the sample."],
         answer=0, why={1: "Hydrogen and many nuclei remove neutrons strongly: that is the contrast of this experiment.",
                        2: "For neutrons it is the other way: the cross-sections grow with the wavelength.",
                        3: "Most neutrons that reach the camera crossed without exchanging energy."},
         explanation="A Σ measured with the camera is an average over the spectrum, and the spectrum changes with "
                     "the thickness crossed. ODIN can avoid it by selecting the wavelength (time of flight): one Σ per wavelength.",
         title="X1. Beam hardening, for neutrons")
""")
