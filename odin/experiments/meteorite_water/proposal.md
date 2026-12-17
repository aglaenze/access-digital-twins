# Proposal 1250: Water in a Martian meteorite by neutron tomography

The accepted proposal of the beamtime of this experiment (the app's "Beamtime": free_beamtime_page.accepted_proposal),
in the sections of a free proposal (free_beamtime_page.SECTIONS). Shown read-only, as written here.

## 0. Facility and instrument
Facility and instrument: ESS, ODIN
Why this instrument: ODIN images with neutrons, in radiography and tomography, with a choice of cameras (pixels down
to 27.5 µm) and of pinholes, and the wavelength of each neutron from its time of flight.

## 1. Scientific background
Early Mars had rivers and lakes; part of that water was bound in the minerals of its crust, and a rock keeps it for
billions of years. NWA 7034 ("Black Beauty"), a 4.4-billion-year-old piece of that crust, is the Martian meteorite
richest in water (about 6000 ppm).
The open question: is the water spread through the whole rock, or held in some of its fragments (clasts)? And which
clasts are richest, to drill out a tiny grain of them for chemical analysis?

## 2. Proposed experiment
A neutron tomography of the piece: the attenuation at every point inside, to find the clasts rich in hydrogen, their
positions and sizes; a wavelength-resolved image, to test that their extra attenuation is hydrogen (water) and not
another absorber; and the water content of the richest one.
Why neutrons: hydrogen attenuates neutrons strongly, while X-rays hardly see it and are stopped by the heavy atoms
(iron, titanium) instead.

## 3. Preliminary results
This piece was imaged with neutrons at ICON (PSI) by Naver et al. (2026): they found regions rich in hydrogen. ODIN
should confirm them, with its own resolution and statistics.

## 4. Samples
meteorite_nwa7034: a sawn piece of 12 × 8 × 2 mm³ of NWA 7034; its minerals are listed in Table S1 of Naver et al.;
density of the rock about 3.0 g/cm³ (ρ_matrix), its H-rich regions about as dense; water 1.0 g/cm³ (ρ_water).
Mounting: glued to a stick on the rotation stage of ODIN, its 2 mm thickness along the beam at 0°. No sample
environment.

## 5. Experimental plan and beam time
References: a dark (shutter closed) and an open beam (the piece moved out of the beam) for each camera setup and
exposure used.
1. Radiographs: choose the camera setup (pinhole, distance from the piece to the scintillator, camera) that resolves
   grains of about 0.15 mm, then the transmission of the rock.
2. Tomography: projections over 180° with that setup, to find the clasts rich in hydrogen in 3D, their positions and
   sizes.
3. Wavelength: the Timepix3 in histogram mode (counts per wavelength bin), on the piece and on the open beam: Σ(λ)
   of an H-rich clast against the rock around it; its shape tells hydrogen from an absorber such as chlorine (salt).
4. Analysis (step 5 of the page, no code): the transmission and the blur of the radiographs, Σ in the clasts of the
   tomography against the matrix, the shape of Σ(λ); the attenuation of the richest clast, compared with the
   minerals of Table S1, gives its water content.
Beam time awarded: 24 hours (counting time with the shutter open), the references and the choice of the setup
included.

## 6. Additional information
Safety: a unique and valuable sample, handled only by the instrument team; it is not cut. As for every sample, its
activation is checked before it leaves ODIN.
Discussions with the instrument scientist: Maja Holm (ODIN).

## 7. References
E. B. Naver, K. W. Nikolajsen et al., Direct detection of hydrogen reveals a new macroscopic crustal water reservoir
on early Mars, Geophys. Res. Lett. (2026), doi:10.1029/2026GL121841 (arXiv:2601.08390).
