"""Materials: what each body is made of, as an NCrystal configuration, with where it comes from.

A material of a scene is one of
    {ncrystal: "Fe_sg229_Iron-alpha.ncmat"}                  a crystal (or any NCrystal configuration)
    {formula: "Fe2O3", density: 5.26}                        a composition at a density (g/cm³): no Bragg edge
    {minerals: {plag: 85, afs: 15}}                          rock-forming minerals by volume (MINERALS)
    {mix: {water: 0.2, quartz: 0.8}}                         other materials of the scene, by volume fraction
    {calibrate: {base: <material>, add: <material>, sigma_cm: 1.9, wavelength_A: 1.8}}
                                                             the fraction of `add` that gives the measured Σ
and may add  density_factor: 0.9 (pores, less than compact),  temperature_K,  source: "where the numbers come from".
A crystal, a composition or minerals may also set the isotopes of some of their elements (atom fractions, normalized):
    isotopes: {Li: {Li6: 0.95, Li7: 0.05}}         ⁶Li-enriched (NCrystal atomdb); {B: {B10: 0.95, B11: 0.05}}
    isotopes: {H: {D: 0.6, H: 0.4}}                60 % of the hydrogen replaced by deuterium (H: natural hydrogen)
The atoms per volume are kept (the isotopes change the mass, hardly the volume of a molecule): a composition given in
g/cm³ gets its density scaled by the ratio of the molar masses (D2O: 1.11 g/cm³ for water's 1.00). Liquid water (the
H2O and D2O of NCrystal) with isotopes of H only is a mixture of the two liquids by volume, each with its own dynamics.
Σ_tot(λ) = (σ_scatter + σ_absorption) × number density, from NCrystal.
"""
import re

import numpy as np

ELEM = {"H": 1.008, "C": 12.011, "O": 15.999, "Na": 22.990, "Mg": 24.305, "Al": 26.982, "Si": 28.085, "P": 30.974,
        "S": 32.06, "Cl": 35.45, "K": 39.098, "Ca": 40.078, "Ti": 47.867, "Fe": 55.845}
# atoms per formula unit, density [g/cm³] (common values of mineralogy handbooks)
MINERALS = {
    "plag": (dict(Na=0.5, Ca=0.5, Al=1.5, Si=2.5, O=8.0), 2.69),       # plagioclase An50
    "opx": (dict(Mg=1.2, Fe=0.8, Si=2.0, O=6.0), 3.55),                # orthopyroxene
    "cpx": (dict(Ca=0.9, Mg=0.7, Fe=0.4, Si=2.0, O=6.0), 3.40),        # clinopyroxene
    "ol": (dict(Mg=1.6, Fe=0.4, Si=1.0, O=4.0), 3.32),                 # olivine Fo80
    "mag": (dict(Fe=3.0, O=4.0), 5.15),                                # magnetite
    "magh": (dict(Fe=2.0, O=3.0), 4.90),                               # maghemite
    "hem": (dict(Fe=2.0, O=3.0), 5.26),                                # hematite
    "ilm": (dict(Fe=1.0, Ti=1.0, O=3.0), 4.72),                        # ilmenite
    "afs": (dict(Na=1.0, Al=1.0, Si=3.0, O=8.0), 2.62),                # alkali feldspar (albite)
    "ap": (dict(Ca=5.0, P=3.0, O=12.0, Cl=1.0), 3.15),                 # chlorapatite
    "py": (dict(Fe=1.0, S=2.0), 5.01),                                 # pyrite
    "qz": (dict(Si=1.0, O=2.0), 2.65),                                 # quartz
    "cc": (dict(Ca=1.0, C=1.0, O=3.0), 2.71),                          # calcite
    "gt": (dict(Fe=1.0, O=2.0, H=1.0), 4.27),                          # goethite FeO(OH)
    "srp": (dict(Mg=3.0, Si=2.0, O=9.0, H=4.0), 2.55),                 # serpentine Mg3Si2O5(OH)4
    "gyp": (dict(Ca=1.0, S=1.0, O=6.0, H=4.0), 2.32),                  # gypsum CaSO4·2H2O
    "kln": (dict(Al=2.0, Si=2.0, O=9.0, H=4.0), 2.60),                 # kaolinite Al2Si2O5(OH)4
}
WATER = "stdlib::LiquidWaterH2O_T293.6K.ncmat"
HEAVY_WATER = "stdlib::LiquidHeavyWaterD2O_T293.6K.ncmat"
# natural abundances [atom %] of the isotopes of the elements that matter most for neutrons (IUPAC); other elements:
# the isotopes NCrystal knows, without abundance
NATURAL_ABUNDANCE = {
    "H": {"H1": 99.9885, "D": 0.0115}, "Li": {"Li6": 7.59, "Li7": 92.41}, "B": {"B10": 19.9, "B11": 80.1},
    "C": {"C12": 98.93, "C13": 1.07}, "N": {"N14": 99.636, "N15": 0.364},
    "O": {"O16": 99.757, "O17": 0.038, "O18": 0.205}, "Cl": {"Cl35": 75.76, "Cl37": 24.24},
    "Ti": {"Ti46": 8.25, "Ti47": 7.44, "Ti48": 73.72, "Ti49": 5.41, "Ti50": 5.18}, "V": {"V50": 0.25, "V51": 99.75},
    "Fe": {"Fe54": 5.845, "Fe56": 91.754, "Fe57": 2.119, "Fe58": 0.282},
    "Ni": {"Ni58": 68.077, "Ni60": 26.223, "Ni61": 1.140, "Ni62": 3.635, "Ni64": 0.926},
    "Cu": {"Cu63": 69.15, "Cu65": 30.85},
    "Cd": {"Cd106": 1.25, "Cd108": 0.89, "Cd110": 12.49, "Cd111": 12.80, "Cd112": 24.13, "Cd113": 12.22,
           "Cd114": 28.73, "Cd116": 7.49},
    "Sm": {"Sm144": 3.07, "Sm147": 14.99, "Sm148": 11.24, "Sm149": 13.82, "Sm150": 7.38, "Sm152": 26.75,
           "Sm154": 22.75},
    "Gd": {"Gd152": 0.20, "Gd154": 2.18, "Gd155": 14.80, "Gd156": 20.47, "Gd157": 15.65, "Gd158": 24.84,
           "Gd160": 21.86},
}
_SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def _nc():
    import NCrystal as NC
    return NC


def isotope_name(name, element):
    """The NCrystal name of an isotope of `element` written as Li6, 6Li, Li-6, ⁶Li, D, H2 (= D), T, H3 (= T), or the
    element itself (its natural mix). ValueError if NCrystal does not know it or it is not of that element."""
    s = str(name).strip().translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")).replace("-", "")
    m = re.fullmatch(r"(\d+)([A-Z][a-z]?)", s)
    if m:
        s = m.group(2) + m.group(1)
    s = {"H2": "D", "H3": "T"}.get(s, s)
    if s == element:
        return s
    try:
        a = _nc().atomDB(s)
    except Exception:
        raise ValueError(f"isotope {name!r}: unknown (e.g. Li6, B10, D, Ni58)") from None
    if a.elementName() != element:
        raise ValueError(f"isotope {name!r} is not an isotope of {element}")
    return s


def isotope_label(name):
    """⁶Li for Li6, D for D (as written in the text)."""
    m = re.fullmatch(r"([A-Z][a-z]?)(\d+)", name)
    return m.group(2).translate(_SUP) + m.group(1) if m else name


_ISO_TABLE = {}


def isotope_table(element):
    """The isotopes of an element NCrystal knows, with their natural abundance [%] (when known), cross sections at
    2200 m/s (1.8 Å) [barn] and coherent scattering length [fm]: what a student compares to choose one. The natural
    element first."""
    if element not in _ISO_TABLE:
        NC = _nc()
        nat = NC.atomDB(element)
        z = nat.Z()
        names = ["H1", "D", "T"] if element == "H" else [f"{element}{a}" for a in range(z, 3 * z + 14)]
        rows = []
        for n in [element] + names:
            try:
                a = NC.atomDB(n)
            except Exception:
                continue
            rows.append(dict(name=n, label="natural" if n == element else isotope_label(n),
                             abundance=None if n == element else NATURAL_ABUNDANCE.get(element, {}).get(n),
                             sigma_abs=round(float(a.captureXS()), 4), sigma_coh=round(float(a.coherentXS()), 4),
                             sigma_inc=round(float(a.incoherentXS()), 4), b_fm=round(float(a.coherentScatLenFM()), 4),
                             mass=round(float(a.averageMassAMU()), 4)))
        _ISO_TABLE[element] = rows
    return _ISO_TABLE[element]


_ELEMS = {}


def elements(cfg):
    """[(element, atom fraction, how NCrystal shows it: 'D' for the H of D2O, 'Li{95%Li6+5%Li7}')] of a configuration."""
    if cfg not in _ELEMS:
        if len(_ELEMS) > 200:
            _ELEMS.clear()
        if cfg.startswith("void"):
            _ELEMS[cfg] = []
        else:
            out = {}
            for f, a in _nc().createInfo(cfg).composition:
                el = a.elementName()
                fr, lab = out.get(el, (0.0, a.displayLabel()))
                out[el] = (fr + float(f), lab)
            _ELEMS[cfg] = [(el, fr, lab) for el, (fr, lab) in out.items()]
    return _ELEMS[cfg]


def _isotope_fractions(isotopes):
    """{element: {NCrystal isotope name: atom fraction}} normalized, from the isotopes of a material spec."""
    if not isinstance(isotopes, dict):
        raise ValueError("isotopes: {element: {isotope: fraction}}, e.g. {Li: {Li6: 0.95, Li7: 0.05}}")
    out = {}
    for el, mix in isotopes.items():
        el = str(el)
        if isinstance(mix, str):                       # Li: Li6 (a pure isotope)
            mix = {mix: 1.0}
        if not isinstance(mix, dict) or not mix:
            raise ValueError(f"isotopes of {el}: {{isotope: fraction}}, e.g. {{Li6: 0.95, Li7: 0.05}}")
        fr = {}
        for k, v in mix.items():
            n = isotope_name(k, el)
            if float(v) < 0:
                raise ValueError(f"isotopes of {el}: fractions must not be negative")
            fr[n] = fr.get(n, 0.0) + float(v)
        tot = sum(fr.values())
        if tot <= 0:
            raise ValueError(f"isotopes of {el}: the fractions add up to 0")
        out[el] = {k: v / tot for k, v in fr.items() if v > 0}
    return out


def isotopes_text(fr):
    """Li: 95 % ⁶Li + 5 % ⁷Li; H: 60 % D + 40 % H."""
    def one(el, mix):
        if len(mix) == 1:
            return f"{el}: {isotope_label(next(iter(mix))) if next(iter(mix)) != el else 'natural'}"
        return f"{el}: " + " + ".join(f"{100 * v:.4g} % {isotope_label(k) if k != el else 'natural ' + el}"
                                      for k, v in sorted(mix.items(), key=lambda kv: -kv[1]))
    return "; ".join(one(el, mix) for el, mix in fr.items())


def _water_d(c, fr):
    """Liquid water of NCrystal with isotopes of H only: (the H2O/D2O mixture, D fraction), else None."""
    base = c if c.startswith("stdlib::") else "stdlib::" + c
    if base not in (WATER, HEAVY_WATER) or set(fr) != {"H"} or set(fr["H"]) - {"H", "H1", "D"}:
        return None
    x = fr["H"].get("D", 0.0)
    if x <= 1e-9:
        return WATER, 0.0
    if x >= 1 - 1e-9:
        return HEAVY_WATER, 1.0
    return f"phases<{1 - x:.6g}*{WATER}&{x:.6g}*{HEAVY_WATER}>", x


def with_isotopes(c, isotopes):
    """(configuration with the isotopes, density factor that keeps the atoms per volume, what was done)."""
    fr = _isotope_fractions(isotopes)
    if not fr:
        return c, 1.0, ""
    if "atomdb=" in c:
        raise ValueError("this NCrystal configuration has its own atomdb: write the isotopes there, or remove it")
    w = _water_d(c, fr)
    if w is not None:
        return w[0], 1.0, (f"H2O/D2O mixture, {100 * w[1]:.4g} % D2O by volume (the two liquids of NCrystal, each with "
                           "its own dynamics)")
    have = {el: lab for el, _, lab in elements(c)}
    for el in fr:
        if el not in have:
            raise ValueError(f"isotopes of {el}: no {el} in this material (it holds {', '.join(have) or 'nothing'})")
    db = "@".join(f"{el}:is:" + (next(iter(mix)) if len(mix) == 1 else
                                 ":".join(f"{v:.6g}:{k}" for k, v in mix.items())) for el, mix in fr.items())
    out = f"{c};atomdb={db}"
    n0, n1 = _nc().createInfo(c).getNumberDensity(), _nc().createInfo(out).getNumberDensity()
    k = n0 / n1 if n1 > 0 else 1.0
    if abs(k - 1) < 1e-6:
        k = 1.0
    return out, k, "isotopes " + isotopes_text(fr) + (f" (atoms per volume kept: density × {k:.4g})" if k != 1 else "")


def solid(vol):
    """NCrystal configuration (solid::, no Bragg edge: a fine-grained mineral or mixture) of minerals by volume."""
    vt = sum(vol.values())
    mass, rho = {}, 0.0
    for k, v in vol.items():
        at, d = MINERALS[k]
        f = v / vt
        rho += f * d
        m = {el: n * ELEM[el] for el, n in at.items()}
        tot = sum(m.values())
        for el, w in m.items():
            mass[el] = mass.get(el, 0.0) + f * d * w / tot
    tot = sum(mass.values())
    at = {el: w / tot / ELEM[el] for el, w in mass.items()}
    mn = min(at.values())
    return "solid::" + "".join(f"{el}{max(1, int(round(v / mn * 10)))}" for el, v in at.items()) + f"/{rho:.3f}gcm3"


def formula_cfg(formula, density):
    """solid:: of a chemical formula (e.g. 'Fe2O3', 'CaSO4H4O2') at a density [g/cm³]."""
    parts = re.findall(r"([A-Z][a-z]?)(\d*\.?\d*)", formula)
    if not parts or "".join(e + n for e, n in parts) != formula:
        raise ValueError(f"formula {formula!r}: elements and counts, e.g. Fe2O3")
    counts = {}
    for e, n in parts:
        counts[e] = counts.get(e, 0) + (float(n) if n else 1.0)
    mn = min(counts.values())
    return "solid::" + "".join(f"{e}{max(1, int(round(c / mn * 10)))}" for e, c in counts.items()) + \
        f"/{float(density):.4g}gcm3"


_SIG = {}


def sigma(cfg, wavelength_A):
    """Σ_tot [1/cm] of an NCrystal configuration at wavelengths [Å] (array)."""
    import NCrystal as NC
    lam = np.atleast_1d(np.asarray(wavelength_A, float))
    if cfg not in _SIG:
        if len(_SIG) > 200:
            _SIG.clear()
        _SIG[cfg] = NC.load(cfg)
    m = _SIG[cfg]
    if cfg.startswith("void"):
        return np.zeros_like(lam)
    return np.asarray(m.scatter.xsect(wl=lam) + m.absorption.xsect(wl=lam)) * m.info.getNumberDensity()


def resolve(materials):
    """{name: NCrystal configuration} of the materials of a scene (mixtures and calibrations resolved in order) and
    {name: note} (how each was obtained)."""
    cfg, notes = {}, {}
    todo = dict(materials)
    for _ in range(len(todo) + 1):
        for name in list(todo):
            spec = todo[name]
            try:
                c, note = _one(spec, cfg)
            except KeyError:
                continue                                  # needs a material not resolved yet
            cfg[name], notes[name] = c, note
            todo.pop(name)
        if not todo:
            return cfg, notes
    raise ValueError(f"materials that cannot be resolved (unknown names, or a loop): {sorted(todo)}")


def _with_density(c, spec, extra=1.0):
    f = float(spec.get("density_factor", 1.0))
    if not 0 < f <= 1.0 + 1e-9:
        raise ValueError("density_factor: between 0 and 1")
    f *= extra
    if abs(f - 1) > 1e-12:
        c = f"{c};density={f:g}x" if extra == 1.0 else f"{c};density={f:.8g}x"
    if spec.get("temperature_K"):
        c = f"{c};temp={float(spec['temperature_K']):g}K"
    return c


def _finish(c, spec, note):
    """The isotopes (if any), then the density factor and the temperature, of a crystal, composition or minerals."""
    if not spec.get("isotopes"):
        return _with_density(c, spec), note
    c, k, how = with_isotopes(c, spec["isotopes"])
    return _with_density(c, spec, k), f"{note}; {how}"


def _phases(parts):
    """phases<...> of [(configuration, fraction)], a part that is itself a mixture (water with some D2O) spread
    into its components (NCrystal does not nest phases<>)."""
    flat = []
    for x, f in parts:
        m = re.fullmatch(r"phases<(.*)>", x)
        if m:
            for p in m.group(1).split("&"):
                g, _, y = p.partition("*")
                flat.append((y, f * float(g)))
        elif x.startswith("phases<"):
            raise ValueError("a mixture inside a mixture with its own density or temperature: give the components "
                             "of the inner mixture directly")
        else:
            flat.append((x, f))
    tot = sum(f for _, f in flat)
    return "phases<" + "&".join(f"{f / tot:.6g}*{x}" for x, f in flat) + ">"


def _one(spec, known):
    if isinstance(spec, str):
        return spec, "NCrystal configuration"
    if spec.get("isotopes") and ("mix" in spec or "calibrate" in spec):
        raise ValueError("isotopes: set them on the materials of the mixture (or of the calibration), not on the "
                         "mixture itself")
    if "ncrystal" in spec:
        return _finish(spec["ncrystal"], spec, spec.get("source", "NCrystal"))
    if "formula" in spec:
        return _finish(formula_cfg(spec["formula"], spec["density"]), spec,
                       spec.get("source", f"composition {spec['formula']}, {spec['density']} g/cm³"))
    if "minerals" in spec:
        return _finish(solid(spec["minerals"]), spec, spec.get(
            "source", "minerals by volume: " + ", ".join(f"{k} {v}" for k, v in spec["minerals"].items())))
    if "mix" in spec:
        parts = [(known[n], float(f)) for n, f in spec["mix"].items()]
        c = _phases(parts)
        return _with_density(c, spec), spec.get("source", "mixture by volume of " + ", ".join(spec["mix"]))
    if "calibrate" in spec:
        cal = spec["calibrate"]
        base = known[cal["base"]] if isinstance(cal["base"], str) and cal["base"] in known else _one(cal["base"], known)[0]
        add = known[cal["add"]] if isinstance(cal.get("add", "water"), str) and cal.get("add", "water") in known \
            else (WATER if cal.get("add", "water") == "water" else _one(cal["add"], known)[0])
        target, lam = float(cal["sigma_cm"]), float(cal.get("wavelength_A", 1.8))
        nested = base.startswith("phases<") or add.startswith("phases<")      # (water with some D2O: spread)
        mix = (lambda w: _phases([(base, 1 - w), (add, w)])) if nested else \
            (lambda w: f"phases<{1 - w:.6f}*{base}&{w:.6f}*{add}>")
        s0 = float(sigma(base, lam)[0])
        if s0 >= target:
            return base, f"Σ({lam:g} Å) of the base, {s0:.3f} cm⁻¹, already above the target {target:g}: base kept"
        lo, hi = 0.0, 0.95
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if sigma(mix(mid), lam)[0] < target else (lo, mid)
        w = 0.5 * (lo + hi)
        return mix(w), spec.get("source", "") + f" [calibrated: {100 * w:.3f} % by volume added so that " \
                                                 f"Σ({lam:g} Å) = {target:g} cm⁻¹]"
    raise ValueError(f"material: unknown form {spec!r}")
