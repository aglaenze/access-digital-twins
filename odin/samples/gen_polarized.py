"""Writes the two samples of polarized imaging (exercise 7): magnet_solenoid.yml and nwa7034_fragment.yml.

    python gen_polarized.py

Their magnetic fields are maps on a grid (odin_polarized.py); the volumes written here give their attenuation in the
ordinary images (camera, Timepix) and their drawing.

  * magnet_solenoid: the solenoid of M. Sales et al., Three Dimensional Polarimetric Neutron Tomography of Magnetic
    Fields, Sci. Rep. 8, 2214 (2018), measured at RADEN (J-PARC): 13.5 windings of aluminium wire 1 mm thick, length
    15.5 mm, radius 5.5 mm, 0.6 A, its axis along x tilted by about 9° (as in the paper). The wire is a samplecraft
    scene: a cylinder of 1 mm per chord of the helix (about 30 per turn, each turned along its chord), and its two leads,
    going up. Its field: odin_polarized.solenoid_field (Biot–Savart, along the same helix).
  * nwa7034_fragment: the fragment of NWA 7034 of C. Qvistgaard et al., Geochem. Geophys. Geosyst. 27, e2025GC012641
    (2026): 2 mm thick, about 10 mm wide and 13 mm tall, magnetized with a small whiteboard magnet before the
    measurement (no remanent field was left in it); measured at RADEN at 33 angles. Its field and its attenuation: the
    authors' reconstruction (data DTU Data, doi:10.11583/DTU.30775208, CC BY 4.0). Its shape: segmented from their
    attenuation tomogram (a samplecraft voxel body, fragment_labels()), in the matrix of the meteorite (same material
    as meteorite_nwa7034.yml), so that the ordinary images and the polarized ones show the same piece.
"""
import os
import sys

import numpy as np
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))          # twin/: samplecraft


WIRE_D = 1.0                # [mm] diameter of the aluminium wire
CHORDS_PER_TURN = 30.4      # the helix drawn by straight pieces of wire (chords of 1.14 mm); not a whole number, so
                            # that the joints of successive turns do not line up (in a radiograph their small gaps
                            # would draw faint lines across the coil)
LEAD_MM = 8.5               # the two leads, straight up from the ends of the helix (the old drawing: 8 spheres of 1 mm)


def _cylinder_between(a, b, trim_a, trim_b, diameter=WIRE_D):
    """A samplecraft cylinder along the segment a -> b, shortened by trim_a at a and trim_b at b (mm); its local y axis
    is turned onto the segment (rotation matrix: local -> parent)."""
    d = b - a
    L = float(np.linalg.norm(d))
    d = d / L
    e1 = np.cross(d, [0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.cross(d, [1.0, 0.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e3 = np.cross(e1, d)                                       # (e1, d, e3): right-handed, det +1
    R = np.c_[e1, d, e3]
    c = a + d * (trim_a + 0.5 * (L - trim_a - trim_b))
    return {"type": "cylinder", "diameter": diameter, "height": round(L - trim_a - trim_b, 6),
            "position": [round(float(x), 6) for x in c], "rotation": {"matrix": np.round(R, 12).tolist()}}


def solenoid():
    """The coil as a samplecraft scene: one cylinder of wire per chord of the helix (about 30 per turn), turned along it, the
    two leads (one cylinder each, a sphere at the corner where they leave the helix) and the terminal block. The
    pieces meet without overlapping (a point is of one body only): at each bend of angle a between two chords, each
    is shortened by r·tan(a/2) (r the radius of the wire), so that the inner sides of the two just touch; the outer
    side keeps a wedge-shaped gap, at most 2·r·tan(a/2) = 0.11 mm wide (a 12° bend). These gaps leave out r/R = 9 %
    of the volume of a bent wire (whatever the number of chords: R the radius of the helix); the former drawing, by
    tangent spheres of 1 mm, left out 33 %. The helix is the path of the Biot–Savart field
    (odin_polarized.solenoid_field): same length, radius, turns and tilt; there the leads go up 20 mm, out of the
    field of view."""
    length, radius, turns, tilt = 15.5, 5.5, 13.5, np.radians(9.0)
    r = 0.5 * WIRE_D
    n = int(round(CHORDS_PER_TURN * turns))
    s = np.linspace(0, 1, n + 1)
    th = 2 * np.pi * turns * s
    helix = np.c_[length * (s - 0.5), radius * np.cos(th), radius * np.sin(th)]
    up = np.array([0.0, LEAD_MM, 0.0])
    R = np.array([[np.cos(tilt), 0, np.sin(tilt)], [0, 1, 0], [-np.sin(tilt), 0, np.cos(tilt)]])
    helix, up = helix @ R.T, R @ up
    margin = 1e-3                                              # [mm] so that touching pieces do not share points
    d = np.diff(helix, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    bend = np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))   # angle between successive chords
    trim = r * np.tan(bend / 2) + margin                       # at each inner vertex of the helix
    lead_d = up / np.linalg.norm(up)
    # at the two corners with the leads (about 90°, a sphere of wire there): r, or r·tan(a/2) if more (the cylinders
    # must not overlap each other either)
    corner = [np.arccos(np.clip(-lead_d @ d[0], -1, 1)), np.arccos(np.clip(d[-1] @ lead_d, -1, 1))]
    end_trim = [max(r, r * np.tan(a / 2)) + margin for a in corner]
    bodies = []
    for k in range(n):
        ta = end_trim[0] if k == 0 else trim[k - 1]
        tb = end_trim[1] if k == n - 1 else trim[k]
        bodies.append({"name": f"wire {k + 1}", "material": "aluminium wire",
                       "shape": _cylinder_between(helix[k], helix[k + 1], ta, tb)})
    for name, p, et in (("lead 1", helix[0], end_trim[0]), ("lead 2", helix[-1], end_trim[1])):
        bodies.append({"name": name + " (corner)", "material": "aluminium wire",
                       "shape": {"type": "sphere", "diameter": WIRE_D, "position": [round(float(x), 6) for x in p]}})
        bodies.append({"name": name, "material": "aluminium wire",
                       "shape": _cylinder_between(p, p + up, et, 0.0)})
    # the holder (assumed): the coil hangs from its two leads, screwed in a terminal block of aluminium above the field
    # of view (it also brings the current)
    top = float(max(helix[0, 1], helix[-1, 1]) + up[1])
    bodies.append({"name": "terminal block", "material": "aluminium", "holder": True,
                   "shape": {"type": "box", "size": [20.0, 4.0, 6.0], "position": [0.0, round(top + 2.0, 3), 0.0]}})
    import samplecraft as sc
    recipe = {
        "samplecraft": 1, "name": "Solenoid (Sales et al. 2018), 0.6 A",
        "provenance": {
            "sources": ["M. Sales et al., Sci. Rep. 8, 2214 (2018): 13.5 windings of aluminium wire 1 mm thick, length "
                        "15.5 mm, radius 5.5 mm, axis tilted by about 9°"],
            "assumptions": [f"the helix drawn by {n} straight pieces ({n / turns:.1f} per turn, chords of "
                            f"{2 * radius * np.sin(np.pi / CHORDS_PER_TURN):.2f} mm, 0.03 mm inside the helix at most)",
                            f"the two leads go straight up {LEAD_MM} mm from the ends of the helix; the terminal block "
                            "that holds them is assumed (aluminium, 20 × 4 × 6 mm)"]},
        "materials": {"aluminium wire": {"ncrystal": "Al_sg225.ncmat"}, "aluminium": {"ncrystal": "Al_sg225.ncmat"}},
        "bodies": bodies,
    }
    scene = sc.Scene.from_dict(recipe)
    problems = scene.check()
    print(f"solenoid: {n} chords, bends {np.degrees(bend.min()):.2f}-{np.degrees(bend.max()):.2f}°, trims "
          f"{trim.min():.4f}-{trim.max():.4f} mm; corners with the leads {np.degrees(corner[0]):.1f}° and "
          f"{np.degrees(corner[1]):.1f}°; check: {problems or 'no problem'}")
    if problems:
        raise ValueError(problems)
    return {
        "name": "Solenoid (Sales et al. 2018), 0.6 A",
        "description": (
            "A small coil of aluminium wire (1 mm thick): 13.5 windings, 15.5 mm long, 11 mm in diameter, its axis "
            "horizontal (x, across the beam, tilted by about 9°), a current of 0.6 A. The current makes a magnetic field "
            "of about half a millitesla inside it, along its axis, which turns the spin of the neutrons that cross it. "
            "The sample of a polarized-imaging tomography at RADEN (J-PARC), Sales et al. (2018). It hangs from its two "
            "leads, held in a terminal block above the field of view."),
        "formula": "Al (wire); field of 0.5 mT inside",
        "hybrid_only": True,
        "field": "solenoid",
        "reference": ("M. Sales et al., Three Dimensional Polarimetric Neutron Tomography of "
                      "Magnetic Fields, Sci. Rep. 8, 2214 (2018). Generated by odin/samples/gen_polarized.py."),
        "scene": scene.to_dict(),
    }


MU_THRESHOLD = 0.5          # the surface of the fragment: half of the median attenuation of its inside (partial volume)


def fragment_labels():
    """The fragment segmented from the authors' attenuation tomogram (80³ voxels of 0.186 mm, the grid of their field
    map): smoothed a little (σ = 0.7 voxel, against the noise of the reconstruction), cut at MU_THRESHOLD of the
    median inside, holes filled, the largest connected piece kept, cropped to it. Returns (labels (1 = rock),
    voxel [mm], center of the cropped grid [mm] in the frame of the field map, information)."""
    from scipy import ndimage
    z = np.load(os.path.join(HERE, "data", "nwa7034_qvistgaard2026.npz"))
    mu, vox = z["mu_voxel"].astype(float), float(z["voxel"]) * 1e3
    s = ndimage.gaussian_filter(mu, 0.7)
    inside = np.median(s[s > 0.5 * s.max()])
    rock = ndimage.binary_fill_holes(s > MU_THRESHOLD * inside)
    lab, n = ndimage.label(rock)
    rock = lab == 1 + int(np.argmax(ndimage.sum(rock, lab, range(1, n + 1))))
    idx = np.argwhere(rock)
    i0, i1 = idx.min(0), idx.max(0) + 1
    labels = rock[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]].astype(np.uint8)
    center = (0.5 * (i0 + i1) - 0.5 * np.array(mu.shape)) * vox
    thick = labels.sum(2)
    info = dict(volume_mm3=float(labels.sum() * vox ** 3), size_mm=((i1 - i0) * vox).tolist(),
                thickness_mm=float(np.median(thick[thick > 0]) * vox), mu_inside_per_voxel=float(inside),
                mu_inside_cm=float(inside / (vox / 10)), pieces=int(n), y_bottom_mm=float(center[1] - 0.5 * (i1 - i0)[1] * vox))
    return labels, vox, center, info


def fragment():
    """The fragment as a samplecraft scene: its true shape, from the tomogram of the authors (a voxel body), in the
    matrix of NWA 7034 (the material of meteorite_nwa7034.yml, calibrated on Naver et al. 2026), on its pin."""
    import samplecraft as sc
    from samplecraft.scene import pack_labels
    import gen_nwa7034 as g
    labels, vox, c, info = fragment_labels()
    recipe = {
        "samplecraft": 1, "name": "Magnetized fragment of NWA 7034 (Qvistgaard et al. 2026)",
        "provenance": {
            "sources": ["C. H. Qvistgaard, E. B. Naver et al., G-cubed 27, e2025GC012641 (2026); attenuation tomogram "
                        "Structure_Recon_rot.tiff, DTU Data, doi:10.11583/DTU.30775208 (CC BY 4.0)",
                        "matrix: E. B. Naver et al., arXiv:2601.08390 (2026), Table S2 (0.45 cm⁻¹ at 1.8 Å)"],
            "assumptions": [f"surface at {MU_THRESHOLD} of the median attenuation inside (smoothed σ = 0.7 voxel); "
                            "one material: the variations inside the reconstruction (streaks, a ring on the rotation "
                            "axis) are mostly artefacts of the reconstruction",
                            "the pin (aluminium, 3 mm) is not in the field of view of the tomogram: placed under the "
                            "lowest point of the fragment, on the rotation axis"]},
        "materials": {"matrix": {"calibrate": {"base": {"minerals": g.PHASES["matrix"]}, "add": "water", "sigma_cm": 0.45,
                                     "wavelength_A": 1.8}, "source": "Naver et al. (2026), Table S2: matrix, 0.45 cm⁻¹ at ICON"},
                      "aluminium": {"ncrystal": "Al_sg225.ncmat"}},
        "bodies": [
            {"name": "fragment (RADEN tomogram)", "position": [round(float(x), 5) for x in c],
             "voxels": {"packed": pack_labels(labels), "voxel_mm": vox, "materials": {1: "matrix"}}},
            {"name": "pin", "material": "aluminium", "holder": True,
             "shape": {"type": "cylinder", "diameter": 3.0, "height": 6.0,
                       "position": [0.0, round(info["y_bottom_mm"] - 3.0, 4), 0.0]}},
        ],
    }
    scene = sc.Scene.from_dict(recipe)
    problems = scene.check()
    sig = sc.sigma(scene.cfg()["matrix"], [1.8, 3.0, 4.5])
    print("fragment:", {k: (np.round(v, 3).tolist() if isinstance(v, list) else round(v, 4)) for k, v in info.items()})
    print(f"  Σ matrix (1.8, 3.0, 4.5 Å) = {np.round(sig, 3).tolist()} cm⁻¹; check: {problems or 'no problem'}")
    return {
        "name": "Magnetized fragment of NWA 7034 (Qvistgaard et al. 2026)",
        "description": (
            f"A fragment of the Martian meteorite NWA 7034, about {info['thickness_mm']:.1f} mm thick, "
            f"{info['size_mm'][0]:.0f} mm wide and {info['size_mm'][1]:.0f} mm tall, its true shape (from the tomogram of "
            "the authors), standing on the rotation stage (its thickness along the beam at 0°). It held no field of its own: it was magnetized "
            "with a small whiteboard magnet before the measurement; its magnetic minerals (iron oxides) keep a field "
            "of a few millitesla. Measured by polarized imaging at RADEN (J-PARC) at 33 angles, Qvistgaard et al. "
            "(2026). It is glued on an aluminium pin (3 mm in diameter) on the axis of the rotation stage."),
        "formula": "matrix of NWA 7034 (plagioclase, pyroxenes, Fe oxides); magnetized Fe oxides",
        "hybrid_only": True,
        "field": "nwa7034",
        "reference": ("C. H. Qvistgaard, E. B. Naver et al., Geochem. Geophys. Geosyst. 27, e2025GC012641 (2026); field "
                      "and data: DTU Data, doi:10.11583/DTU.30775208 (CC BY 4.0). Generated by "
                      "odin/samples/gen_polarized.py."),
        "scene": scene.to_dict(),
    }


def main():
    for name, spec in (("magnet_solenoid", solenoid()), ("nwa7034_fragment", fragment())):
        with open(os.path.join(HERE, name + ".yml"), "w", encoding="utf-8") as f:
            f.write("# Generated by gen_polarized.py (do not edit by hand).\n")
            yaml.safe_dump(spec, f, sort_keys=False, allow_unicode=True, width=120)
        print(name, len(spec["volumes"]) if "volumes" in spec else "samplecraft scene")


if __name__ == "__main__":
    main()
