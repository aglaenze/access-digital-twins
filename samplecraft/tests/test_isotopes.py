"""Isotopes of a material (materials.py: isotopes: {element: {isotope: fraction}}), against NCrystal directly."""
import numpy as np
import pytest

NC = pytest.importorskip("NCrystal")
from samplecraft import materials as M  # noqa: E402
from samplecraft import resolve_materials, sigma  # noqa: E402


def _nc_sigma(cfg, lam):
    m = NC.load(cfg)
    return float((m.scatter.xsect(wl=lam) + m.absorption.xsect(wl=lam)) * m.info.getNumberDensity())


def test_water_and_heavy_water():
    cfg, _ = resolve_materials({"h": {"ncrystal": M.WATER, "isotopes": {"H": {"D": 1.0}}},
                                "half": {"ncrystal": M.WATER, "isotopes": {"H": {"D": 0.5, "H": 0.5}}}})
    assert cfg["h"] == M.HEAVY_WATER                               # all D: the D2O of NCrystal itself
    s_h, s_d = _nc_sigma(M.WATER, 1.8), _nc_sigma(M.HEAVY_WATER, 1.8)
    assert sigma(cfg["half"], [1.8])[0] == pytest.approx(0.5 * (s_h + s_d), rel=1e-6)
    assert s_h / s_d > 7                                         # H2O: about 3.6 /cm, D2O about 0.47 /cm at 1.8 Å


def test_li6_enriched_keeps_atoms_per_volume():
    nat = {"formula": "LiF", "density": 2.635}
    cfg, notes = resolve_materials({"nat": nat, "li6": dict(nat, isotopes={"Li": {"Li6": 0.95, "Li7": 0.05}})})
    n_nat = NC.createInfo(cfg["nat"]).getNumberDensity()
    n_li6 = NC.createInfo(cfg["li6"]).getNumberDensity()
    assert n_li6 == pytest.approx(n_nat, rel=1e-6)
    # Σ_abs by hand: n(Li) × (0.95 σ(⁶Li) + 0.05 σ(⁷Li)) at 1.8 Å (σ ∝ λ, tabulated at 1.798 Å)
    li = n_nat / 2
    by_hand = li * (0.95 * 940.0 + 0.05 * 0.0454) * 1.8 / 1.798
    m = NC.load(cfg["li6"])
    assert float(m.absorption.xsect(wl=1.8)) * n_li6 == pytest.approx(by_hand, rel=2e-3)
    assert sigma(cfg["li6"], [1.8])[0] / sigma(cfg["nat"], [1.8])[0] > 10
    assert "⁶Li" in notes["li6"]


def test_crystal_isotopes_and_errors():
    cfg, _ = resolve_materials({"ni58": {"ncrystal": "Ni_sg225.ncmat", "isotopes": {"Ni": "Ni58"}},
                                "ni62": {"ncrystal": "Ni_sg225.ncmat", "isotopes": {"Ni": {"62Ni": 1}}}})
    assert cfg["ni58"] == "Ni_sg225.ncmat;atomdb=Ni:is:Ni58"       # a crystal: the cell, so no density change
    assert np.isfinite(sigma(cfg["ni62"], [3.0])).all()
    for bad in ({"formula": "LiF", "density": 2.6, "isotopes": {"Cu": "Cu63"}},
                {"formula": "LiF", "density": 2.6, "isotopes": {"Li": {"B10": 1}}},
                {"mix": {"a": 1}, "isotopes": {"Li": "Li6"}}):
        with pytest.raises(ValueError):
            resolve_materials({"a": {"formula": "LiF", "density": 2.6}, "x": bad})


def test_mixture_of_deuterated_water_is_flat():
    cfg, _ = resolve_materials({"w": {"ncrystal": M.WATER, "isotopes": {"H": {"D": 0.3, "H": 0.7}}},
                                "q": {"formula": "SiO2", "density": 2.2}, "wet": {"mix": {"w": 0.2, "q": 0.8}}})
    assert cfg["wet"].count("phases<") == 1
    assert np.isfinite(sigma(cfg["wet"], [1.8])).all()
