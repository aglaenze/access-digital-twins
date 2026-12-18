"""What the module pages of "Seeing a magnetic field with neutrons" share at run time (module_page.Module.kit).

Two samples, two clients (twin/STORY.md, chapter 7): the coil of the team's workshop (magnet_solenoid, Sales et al.
2018) and the magnetized fragment of NWA 7034 for the Mars team (nwa7034_fragment, Qvistgaard et al. 2026). The texts
that depend on the sample are chosen here (client(), pick()); the physics is the same.

  * instrument(M): the virtual ODIN, writing in the student's proposal folder, the sample mounted;
  * the files of the proposal: series(M) finds the polarized images: P0 (no sample, spin ±y, analyzer y) and the
    polarization matrix (18 images) at 0° and at 90°;
  * the catch-up measurements (NEEDS, have, make): what Maja counts when a module needs data not measured above;
  * analysis(M, rot): the student's matrix, angle, ∫B dl and direction maps (odin_polarized), kept on disk;
  * truth(M): the true values (the field maps of the twin: Biot-Savart for the coil, the authors' reconstruction
    for the fragment), never written in the pages;
  * the benches (anywidget, odin_magnet_*.js, odin_magnet.css): spin_bench, pol_bench, pol_room, matrix_bench,
    field_bench, method_bench, game_bench;
  * panel(M), nicos_box(M), files_box(M): the measuring step; so_far_figure(M, module); the characters (maja).

The fast twin of the game (game_measure) is calibrated on counts of the twin itself (gen_calib.py -> calib.json).
"""
import base64
import html
import json
import os
import pathlib
import threading

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ODIN = HERE.parent.parent                      # twin/odin (the benches, odin_polarized)
TRUTH_VERSION = 2
FIELD = {"magnet_solenoid": "solenoid", "nwa7034_fragment": "nwa7034"}
SETTINGS = dict(choppers="natural", pinhole=0.02, diffuser="in")      # the setup of the whole series
T_IMG = 150.0                                  # s: each image, as at RADEN
REBIN = 4                                      # pixels added for the maps of the benches: 128 -> 32 (0.44 mm)
FIT_RANGE = (2.0, 5.0)                         # Å: the wavelengths of the line through zero
EXT = (-7.05, 7.05, -7.05, 7.05)               # mm: the field of the camera
CURRENT = 0.6                                  # A: the current of the coil (Sales et al. 2018)
GAME_BUDGET_MIN = 20.0                         # min of beam in the game
GAME_POINTS = ((0.01, 100), (0.03, 60), (0.06, 30))   # |I sent - I true| <= A -> points
GAME_COMPONENTS = ("yy", "zz", "yz", "zy")


def calib():
    with open(HERE / "calib.json", encoding="utf-8") as f:
        return json.load(f)


def coil(M):
    return M.sample == "magnet_solenoid"


def pick(M, coil_text, frag_text):
    """The text of the sample mounted."""
    return coil_text if coil(M) else frag_text


# --------------------------------------------------------------------------- the instrument and the files
def instrument(M):
    from odin_virtual import VirtualOdin
    odin = VirtualOdin(session=os.environ.get("ODIN_SESSION", "student"))
    odin.use_folder(M.folder)
    if M.sample:
        odin.move(sample=M.sample)
    return odin


_ROWS = {}


def _sample_name(sample):
    import sample_library as sl
    return sl.load("odin")[sample]["name"]


def rows(M, folder=None):
    """The polarized images of the folder (polarizer in, shutter open), oldest first: dict(file, path, title,
    spin_in, spin_out, rot, empty (sample moved out), sample (its name), t)."""
    import h5py
    folder = folder or M.folder
    out = []
    if not os.path.isdir(folder):
        return out
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith(".nxs"):
            continue
        p = os.path.join(folder, fn)
        key = (p, os.path.getmtime(p))
        if key not in _ROWS:
            r = None
            try:
                with h5py.File(p, "r") as f:
                    if "entry/instrument/camera/wavelength" in f:
                        a = f["entry/instrument/camera"].attrs
                        e = f["entry"]
                        title = e["title"][()]
                        r = dict(file=fn, path=p, title=title.decode() if isinstance(title, bytes) else str(title),
                                 spin_in=str(a.get("spin_in")), spin_out=str(a.get("spin_out")),
                                 polarizer=str(a.get("polarizer")), shutter=str(a.get("shutter")),
                                 rot=round(float(e["sample/rotation_angle"][()]), 3),
                                 empty=abs(float(e["sample/x_translation"][()])) > 0.02,
                                 sample=(e["sample/name"][()].decode() if isinstance(e["sample/name"][()], bytes)
                                         else str(e["sample/name"][()])),
                                 t=float(e["duration"][()]))
            except Exception:                                # noqa: BLE001
                r = None
            _ROWS[key] = r
        if _ROWS[key]:
            out.append(_ROWS[key])
    return out


def series(M, folder=None):
    """{"p0": {spin_in: path} (no sample, ±y, analyzer y) or None, "m0", "m90": {(spin_in, spin_out): path} (the
    newest of each of the 18) or None}."""
    rs = [r for r in rows(M, folder) if r["polarizer"] == "in" and r["shutter"] == "open"]
    p0 = {r["spin_in"]: r["path"] for r in rs if r["empty"] and r["spin_out"] == "y" and r["spin_in"] in ("+y", "-y")}
    name = _sample_name(M.sample) if M.sample else None
    out = {"p0": p0 if len(p0) == 2 else None}
    for rot in (0, 90):
        m = {(r["spin_in"], r["spin_out"]): r["path"] for r in rs
             if not r["empty"] and r["sample"] == name and abs(r["rot"] - rot) < 0.01}
        out[f"m{rot}"] = m if len(m) == 18 else None
    return out


NEEDS = {
    "p0": dict(text="the two images without the sample (spin in +y and −y, analyzer y, 150 s each) that give P0"),
    "m0": dict(text="the polarization matrix of the sample at 0° (18 images of 150 s)"),
    "m90": dict(text="the polarization matrix of the sample turned by 90° (18 images of 150 s)"),
}


def have(M, key):
    return series(M)[key] is not None


def _prepare(odin, sample, stage_x, rot):
    odin.move(sample=sample, **SETTINGS, shutter="open", stage_x=stage_x, stage_rot=float(rot), polarizer="in")


def measure_p0(M, t, say=None, title="no sample"):
    odin = M.instrument
    odin.reset_cancel()
    _prepare(odin, M.sample, 0.5, 0.0)
    for k, s in enumerate(("+y", "-y")):
        if say:
            say(k, 2)
        odin.move(spin_in=s, spin_out="y")
        odin.polarimetry(float(t), title=f"{title} {s} y")
    if say:
        say(2, 2)


def measure_matrix(M, rot, t, say=None, title=None):
    odin = M.instrument
    odin.reset_cancel()
    _prepare(odin, M.sample, 0.0, rot)
    short = "coil" if coil(M) else "fragment"
    odin.polarization_matrix(float(t), title=title or f"{short} {rot:g} deg",
                             progress=(lambda k, n, f: say(k, n)) if say else None)


def make(M, key, say):
    """Counts what is missing, as module 3 does (titles marked "(Maja)")."""
    if key == "p0":
        measure_p0(M, T_IMG, lambda k, n: say(f"Maja: no sample, image {k} of {n}"), title="no sample (Maja)")
    elif key in ("m0", "m90"):
        rot = int(key[1:])
        measure_matrix(M, rot, T_IMG, lambda k, n: say(f"Maja: the matrix at {rot}°, image {k} of {n}"),
                       title=f"{'coil' if coil(M) else 'fragment'} {rot} deg (Maja)")
    else:
        raise KeyError(key)


# --------------------------------------------------------------------------- the student's analysis
def p0_measured(M):
    """(P0, its error) from the two images without the sample: P over 2 to 5 Å, mean over the field."""
    import odin_polarized as pol
    s = series(M)["p0"]
    if not s:
        return None, None
    ca, lam, _ = pol.read(s["+y"])
    cb = pol.read(s["-y"])[0]
    k = (lam >= FIT_RANGE[0]) & (lam <= FIT_RANGE[1])
    a, b = ca[k].sum(0), cb[k].sum(0)
    P, _ = pol.polarization(a, b)
    n = int(np.isfinite(P).sum())
    return float(np.nanmean(P)), float(np.nanstd(P) / np.sqrt(max(n, 1)))


_CUBES = {}


def _cube(files):
    """The 18 images {(i, j): counts (n_lam, 128, 128)} and the wavelengths, kept in memory."""
    import odin_polarized as pol
    key = tuple(sorted(files.values()))
    if key not in _CUBES:
        _CUBES.clear()
        d = {k: pol.read(p) for k, p in files.items()}
        _CUBES[key] = ({k: v[0] for k, v in d.items()}, next(iter(d.values()))[1])
    return _CUBES[key]


def matrix_from(files, P0, rebin):
    """P (n_lam, 3, 3, y, x), dP, lam from the student's 18 images, pixels added rebin × rebin, divided by P0 (None:
    not divided)."""
    import odin_polarized as pol
    cube, lam = _cube(files)
    n_lam, ny, nx = next(iter(cube.values())).shape
    c = {}
    for k, v in cube.items():
        if rebin > 1:
            v = v[:, :ny // rebin * rebin, :nx // rebin * rebin]
            v = v.reshape(n_lam, ny // rebin, rebin, nx // rebin, rebin).sum(axis=(2, 4))
        c[k] = v
    ny, nx = ny // rebin, nx // rebin
    P = np.full((n_lam, 3, 3, ny, nx), np.nan)
    dP = np.full_like(P, np.nan)
    for i, a in enumerate("xyz"):
        for j, b in enumerate("xyz"):
            P[:, i, j], dP[:, i, j] = pol.polarization(c[(f"+{a}", b)], c[(f"-{a}", b)])
    if P0:
        P, dP = P / P0, dP / P0
    return P, dP, lam


def angle_and_error(P, dP):
    """φ from the trace, cos φ = (P_xx + P_yy + P_zz − 1) / 2, and its error from the errors of the diagonal."""
    import odin_polarized as pol
    phi = pol.rotation_angle(P)
    dtr = np.sqrt(dP[:, 0, 0] ** 2 + dP[:, 1, 1] ** 2 + dP[:, 2, 2] ** 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        dphi = dtr / (2 * np.maximum(np.sin(phi), 0.05))
    return phi, np.minimum(dphi, 3.0)


def line_through_zero(lam, phi, dphi, lam_range=FIT_RANGE):
    """∫B dl [T m] and its error: φ = c λ ∫B dl fitted through zero, weighted by 1/dφ², over lam_range (axis 0)."""
    import odin_polarized as pol
    k = (lam >= lam_range[0] - 1e-9) & (lam <= lam_range[1] + 1e-9)
    L = lam[k].reshape((-1,) + (1,) * (phi.ndim - 1))
    w = 1 / np.maximum(np.nan_to_num(dphi[k], nan=3.0), 1e-3) ** 2
    ph = np.nan_to_num(phi[k])
    s = np.sum(w * L * L, axis=0)
    a = np.sum(w * L * ph, axis=0) / s
    return a / pol.C_LARMOR, 1 / np.sqrt(s) / pol.C_LARMOR


def _b64(a, dtype):
    return base64.b64encode(np.ascontiguousarray(a, dtype=dtype).tobytes()).decode()


def analysis(M, rot=0, say=None):
    """The maps of the benches from the student's matrix at rot (rebin 4, divided by the P0 measured): P, φ and dφ
    per wavelength, ∫B dl and its error, the direction, the counts image. Kept on disk (.twin). None if missing."""
    import odin_polarized as pol
    s = series(M)
    files = s[f"m{rot}"]
    if not files:
        return None
    P0, dP0 = p0_measured(M)
    key = "|".join(os.path.basename(p) for p in sorted(files.values())) + f"|P0={P0}"
    cache = os.path.join(os.path.dirname(M.folder), ".twin", f"magnet_{M.sample}_{rot}.json")
    try:
        with open(cache, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("key") == key:
            return d
    except (OSError, ValueError):
        pass
    if say:
        say("reading your 18 images")
    P, dP, lam = matrix_from(files, P0 or pol.P0, REBIN)
    phi, dphi = angle_and_error(P, dP)
    J, dJ = line_through_zero(lam, phi, dphi)
    ax = np.nanmean(pol.rotation_axis(P)[(lam >= FIT_RANGE[0]) & (lam <= FIT_RANGE[1])], axis=0)
    ax = ax / np.maximum(np.linalg.norm(ax, axis=0, keepdims=True), 1e-9)
    cube, _ = _cube(files)
    I = sum(cube[k].sum(0) for k in cube)
    ny = I.shape[0] // REBIN
    I = I[:ny * REBIN, :ny * REBIN].reshape(ny, REBIN, ny, REBIN).sum(axis=(1, 3))
    n = P.shape[-1]
    d = dict(key=key, n=n, nlam=len(lam), lam=[round(float(v), 4) for v in lam], P0=P0, dP0=dP0, rot=rot,
             P=_b64(np.clip(np.rint(np.nan_to_num(P) * 100), -127, 127), "<i1"),
             phi=_b64(np.clip(np.rint(np.nan_to_num(phi) * 1000), 0, 65535), "<u2"),
             dphi=_b64(np.clip(np.rint(np.nan_to_num(dphi, nan=3.0) * 1000), 0, 65535), "<u2"),
             J=[[round(float(v) * 1e6, 3) for v in row] for row in J],
             dJ=[[round(float(v) * 1e6, 3) for v in row] for row in dJ],
             axis=[[[round(float(v), 3) for v in row] for row in a] for a in np.nan_to_num(ax)],
             I=[[round(float(v) / float(I.max()), 3) for v in row] for row in I])
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(d, f)
    return d


def J_at(d, x_mm, y_mm, half=1):
    """The student's ∫B dl [µT·m] (mean of (2·half+1)² pixels) at (x, y) [mm] of the map d."""
    n = d["n"]
    ix = int(np.clip((x_mm - EXT[0]) / (EXT[1] - EXT[0]) * n, half, n - 1 - half))
    iy = int(np.clip((y_mm - EXT[2]) / (EXT[3] - EXT[2]) * n, half, n - 1 - half))
    J = np.array(d["J"])
    return float(np.mean(J[iy - half:iy + half + 1, ix - half:ix + half + 1]))


def mine(M, what):
    """A value of the student's own analysis (nan before it): P0, J_point (∫B dl at the reference point: the center
    of the coil, the strongest line of the fragment), J_max, axis (the direction at the reference point)."""
    st = M._state()
    if what == "P0":
        v = p0_measured(M)[0]
        return float("nan") if v is None else v
    d = None
    try:
        d = analysis(M, 0)
    except Exception:                                    # noqa: BLE001
        d = None
    if not d:
        return float("nan")
    t = M.truth
    if what == "J_point":
        fb = st.get("field_bench") or {}
        return float(fb["J"]) if fb.get("J") is not None and fb.get("near") else J_at(d, t["x_point"], t["y_point"])
    if what == "J_max":
        J = np.array(d["J"])
        from scipy.ndimage import uniform_filter
        return float(np.nanmax(uniform_filter(J, 3)))
    raise KeyError(what)


def diag_at(M, lam_target=4.2):
    """(λ, [P_xx, P_yy, P_zz]) at the student's point of the field bench (its pixel, the wavelength bin nearest
    lam_target), as the bench shows them; None before a point is chosen."""
    pt = (M._state().get("field_bench") or {}).get("pt")
    d = analysis(M, 0) if pt else None
    if not d:
        return None
    n, nl = d["n"], d["nlam"]
    P = np.frombuffer(base64.b64decode(d["P"]), dtype="<i1").reshape(nl, 3, 3, n, n) / 100
    k = int(np.argmin([abs(l - lam_target) for l in d["lam"]]))
    idx = lambda mm: int(np.clip(np.floor((mm - EXT[0]) / (EXT[1] - EXT[0]) * n), 1, n - 2))      # as Math.round(v - 0.5)   # noqa: E731
    iy, ix = idx(pt[1]), idx(pt[0])
    return d["lam"][k], [float(P[k, i, i, iy, ix]) for i in range(3)]


def fit_of(M):
    """The student's fit in the field bench: (a, σ_a) in rad per Å, or (nan, nan)."""
    f = (M._state().get("field_bench") or {}).get("fit")
    return (float(f["a"]), float(f["da"])) if f else (float("nan"), float("nan"))


# --------------------------------------------------------------------------- the true values
def truth(M):
    """The right answers (never written in the pages), from the field maps of the twin."""
    import odin_polarized as pol
    c = pol.C_LARMOR
    name = FIELD[M.sample]
    n = 32
    J0 = pol.true_field_integral(name, 0.0, bins=n) * 1e6           # µT·m, rows y, columns x
    J90 = pol.true_field_integral(name, 90.0, bins=n) * 1e6
    xs = (np.arange(n) + 0.5) / n * (EXT[1] - EXT[0]) + EXT[0]
    B, mu, vox = pol.sample_maps(name)
    S = B.sum(axis=2) * vox                                       # ∫B dl vectors along the beam at 0°, grid (x, y)
    out = dict(c=c, P0=pol.P0, flip=22.0, J_max0=float(J0.max()), J_max90=float(J90.max()), current=CURRENT,
               lam_lo=FIT_RANGE[0], lam_hi=FIT_RANGE[1])
    if name == "solenoid":
        iy, ix = n // 2, n // 2
        m = S.shape[0] // 2
        v = S[m, m]
        L = 11.0                                                  # mm: the diameter crossed at the center
        mu0 = 4e-7 * np.pi
        out.update(L_mm=L, B_long=mu0 * 13.5 * CURRENT / 0.0155 * 1e3,
                   B_finite=mu0 * 13.5 * CURRENT / 0.0155 * 7.75 / np.hypot(7.75, 5.5) * 1e3,
                   B_center=float(np.linalg.norm(B[m, m, m]) * 1e3), x_point=0.0, y_point=0.0)
    else:
        iy, ix = np.unravel_index(np.argmax(J0), J0.shape)
        k = np.unravel_index(np.argmax(np.linalg.norm(S, axis=-1)), S.shape[:2])
        v = S[k]
        L = 2.0
        out.update(L_mm=L, x_point=float(xs[ix]), y_point=float(xs[iy]))
    J = float(np.linalg.norm(v) * 1e6)
    u = v / np.linalg.norm(v)
    out.update(J_point=J, J_point_map=float(J0[iy, ix]), B_mean=J * 1e-6 / (L * 1e-3) * 1e3,
               ux=float(u[0]), uy=float(u[1]), uz=float(u[2]),
               phi4=c * 4.0 * J * 1e-6, phi_lo=c * FIT_RANGE[0] * J * 1e-6, phi_hi=c * FIT_RANGE[1] * J * 1e-6,
               J_limit=np.pi / (c * FIT_RANGE[1]) * 1e6, J_limit6=np.pi / (c * 5.86) * 1e6,
               lam_wrap90=np.pi / (c * float(J90.max()) * 1e-6),
               tomo_h=33 * 18 * 150 / 3600, matrix_min=18 * T_IMG / 60,
               phi_P0=float(np.arccos((3 * pol.P0 - 1) / 2)))
    out["B1"] = np.pi / (c * 4.0 * 0.011) * 1e3                   # mT: the field that turns 4 Å by 180° over 11 mm
    out["phi_ex"] = c * 4.0 * 0.5e-3 * 0.011                      # rad: 4 Å, 0.5 mT, 11 mm
    return {k: (float(v) if isinstance(v, (np.floating, float, int)) else v) for k, v in out.items()}


# --------------------------------------------------------------------------- the benches (anywidget)
_WIDGETS = {}
BENCHES = {"SpinBench": "odin_magnet_spin.js", "PolBench": "odin_magnet_pol.js", "PolRoom": "odin_magnet_room.js",
           "MatrixBench": "odin_magnet_matrix.js", "FieldBench": "odin_magnet_field.js",
           "MethodBench": "odin_magnet_method.js", "GameBench": "odin_magnet_game.js"}


def widget(name):
    """The anywidget class of a bench (declared here: the magnet benches are their own)."""
    if not _WIDGETS:
        import anywidget
        import traitlets
        css = "\n".join((ODIN / f).read_text(encoding="utf-8")
                        for f in ("odin_console.css", "odin_steel.css", "odin_magnet.css"))
        for n, js in BENCHES.items():
            _WIDGETS[n] = type(n, (anywidget.AnyWidget,), dict(
                __doc__=f"A bench of the magnet modules ({js}).", _esm=ODIN / js, _css=css,
                ctx=traitlets.Dict().tag(sync=True), state=traitlets.Dict().tag(sync=True),
                result=traitlets.Dict().tag(sync=True)))
    return _WIDGETS[name]


def _bench(M, name, ctx, key, result=None):
    from IPython.display import display
    wd = widget(name)(ctx=ctx, state=dict(M._state().get(key) or {}), result=result or {})
    wd.observe(lambda ch: M._save_state(**{key: dict(ch["new"])}), "state")
    display(wd)
    return wd


def _sample_ctx(M):
    t = M.truth
    return dict(coil=coil(M), J=t["J_point"], L=t["L_mm"], c=t["c"],
                what=pick(M, "the coil of the workshop, across its 11 mm", "the fragment, across its 2 mm"))


def spin_bench(M):
    """Module 1: a neutron crosses a field, its spin turns (odin_magnet_spin.js)."""
    return _bench(M, "SpinBench", dict(_sample_ctx(M), B1=M.truth["B1"]), "spin_bench")


def pol_bench(M):
    """Module 2: polarizer, field, analyzer; the 3 × 3 matrix predicted, then a mystery field (odin_magnet_pol.js)."""
    return _bench(M, "PolBench", dict(P0=M.truth["P0"], flip=22), "pol_bench")


def _room_result(M, **kw):
    s = series(M)
    rs = [r for r in rows(M) if r["polarizer"] == "in"]
    P0, dP0 = p0_measured(M)
    return dict(have={k: s[k] is not None for k in s}, P0=P0, dP0=dP0,
                files=[[r["file"], f"{r['title'][:34]}", f"{r['t']:g} s"] for r in rs[-12:]], n=len(rs), **kw)


def pol_room(M):
    """Module 3: the polarized room (odin_magnet_room.js): ODIN set (natural pulse, pinhole 20 mm, polarizer and
    analyzer in); the student measures P0 without the sample, then the matrix at 0° (and 90°), in a thread."""
    from IPython.display import display
    wd = widget("PolRoom")(ctx=dict(coil=coil(M), t=T_IMG), state=dict(M._state().get("pol_room") or {}),
                           result=_room_result(M))
    wd.observe(lambda ch: M._save_state(pol_room=dict(ch["new"])), "state")

    def work(content):
        try:
            t = float(content.get("t") or T_IMG)
            prog = lambda k, n: setattr(wd, "result", dict(wd.result, busy=True, k=k, of=n))   # noqa: E731
            if content["what"] == "p0":
                measure_p0(M, t, prog)
            else:
                measure_matrix(M, int(content.get("rot") or 0), t, prog)
            wd.result = _room_result(M, busy=False)
        except Exception as e:                           # noqa: BLE001
            wd.result = _room_result(M, busy=False, error=html.escape(str(e)))

    def on_msg(_w, content, _b):
        if content.get("do") != "measure" or (wd.result or {}).get("busy"):
            return
        wd.result = dict(wd.result, busy=True, k=0, of=2 if content["what"] == "p0" else 18, error="")
        threading.Thread(target=work, args=(content,), daemon=True).start()
    wd.on_msg(on_msg)
    display(wd)
    return wd


def _need_box(text):
    import ipywidgets as w
    from IPython.display import display
    display(w.HTML(f"<div class='tw-note'><i>{text}</i></div>"))


def _maps_step(M, rot, show, label):
    """A button that reads the student's 18 images (a few seconds the first time), then the bench."""
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    out = w.Output()
    btn = w.Button(description=label, icon="th", button_style="primary", layout=w.Layout(width="auto"))
    msg = w.HTML()

    def go(_=None):
        s = series(M)
        if not s["p0"] or not s[f"m{rot}"]:
            miss = ([] if s["p0"] else ["the two images without the sample (P0)"]) + \
                   ([] if s[f"m{rot}"] else [f"the 18 images of the matrix at {rot}°"])
            msg.value = "Not yet: measure " + " and ".join(miss) + " in the room above."
            return
        btn.disabled = True
        msg.value = "Reading your images..."
        try:
            analysis(M, rot)
            msg.value = ""
            with into(out):
                show(M)
        except Exception as e:                           # noqa: BLE001
            msg.value = f"Could not read your images: {html.escape(str(e))}"
        finally:
            btn.disabled = False

    btn.on_click(go)
    display(w.VBox([w.HBox([btn]), msg, out]))
    if have(M, "p0") and have(M, f"m{rot}"):
        go()


def matrix_bench(M):
    """Module 3: the student's polarization matrix, 9 maps at a wavelength, and the 9 curves at a point."""
    def show(M):
        _bench(M, "MatrixBench", dict(data=analysis(M, 0), coil=coil(M)), "matrix_bench")
    _maps_step(M, 0, show, "Show my polarization matrix")


def field_bench(M):
    """Module 4: φ against λ at a point, the line through zero dragged then fitted, the map of ∫B dl."""
    t = M.truth

    def show(M):
        _bench(M, "FieldBench", dict(data=analysis(M, 0), coil=coil(M), c=t["c"], L=t["L_mm"],
                                     point=[t["x_point"], t["y_point"]], lo=FIT_RANGE[0], hi=FIT_RANGE[1]),
               "field_bench")
    _maps_step(M, 0, show, "Open my field bench")


# ---- module 5: the method, computed in Python on request (the student's images at every number of pixels)
def method_map(M, rot, lo, hi, rebin, divide):
    """The ∫B dl map of the student's images at rot with these choices, the true map of the twin on the same grid,
    and the numbers the bench shows: the floor outside the sample, the error inside."""
    import odin_polarized as pol
    s = series(M)
    files = s[f"m{rot}"]
    if not files:
        return dict(error=f"No matrix at {rot}° yet: measure it in module 3 (or let Maja take it, above).")
    P0 = p0_measured(M)[0] or pol.P0
    P, dP, lam = matrix_from(files, P0 if divide else None, int(rebin))
    phi, dphi = angle_and_error(P, dP)
    J, dJ = line_through_zero(lam, phi, dphi, (lo, hi))
    J = J * 1e6
    n = J.shape[0]
    T = pol.true_field_integral(FIELD[M.sample], float(rot), bins=n) * 1e6
    out_mask = T < 0.02 * T.max()
    in_mask = T > 0.3 * T.max()
    iy = int(np.argmax(T.sum(axis=1)))                     # the row of the largest total field
    ix = int(np.argmax(T[iy]))
    st = M._state().get("method_log") or []
    floor = float(np.nanmean(J[out_mask])) if out_mask.any() else float("nan")    # (the coil fills the camera)
    err = float(np.sqrt(np.nanmean((J[in_mask] - T[in_mask]) ** 2)))     # where the field is (over 30 % of its largest)
    bias = float(np.nanmean(J[in_mask] - T[in_mask]))
    rec = dict(rot=rot, lo=lo, hi=hi, rebin=int(rebin), divide=bool(divide), floor=None if np.isnan(floor) else round(floor, 3),
               tmax=round(float(T.max()), 2),
               err=round(err, 3), bias=round(bias, 3), jmax=round(float(np.nanmax(J)), 2))
    M._save_state(method_log=(st + [rec])[-40:])
    q = lambda a: [[round(float(v), 2) for v in r] for r in np.nan_to_num(a)]   # noqa: E731
    return dict(J=q(J), T=q(T), n=n, row=iy, lam=[round(float(v), 4) for v in lam], rec=rec,
                phi=[round(float(v), 3) for v in np.nan_to_num(phi[:, iy, ix])],
                dphi=[round(float(v), 3) for v in np.nan_to_num(dphi[:, iy, ix], nan=3.0)],
                phi_true=[round(float(pol.C_LARMOR * l * T[iy, ix] * 1e-6), 3) for l in lam])


def method_bench(M):
    """Module 5: the fit range, the pixels added, P0, the view; against the truth of the twin (odin_magnet_method.js)."""
    from IPython.display import display
    import ipywidgets as w
    s = series(M)
    if not s["m0"]:
        display(w.HTML("<i>No matrix at 0° yet: measure it in module 3, or let Maja take it above.</i>"))
        return None
    t = M.truth
    wd = widget("MethodBench")(ctx=dict(coil=coil(M), c=t["c"], have90=bool(s["m90"]), lam_min=1.64, lam_max=5.86),
                               state=dict(M._state().get("method_bench") or {}), result={})
    wd.observe(lambda ch: M._save_state(method_bench=dict(ch["new"])), "state")

    def work(c):
        try:
            wd.result = dict(method_map(M, int(c.get("rot", 0)), float(c["lo"]), float(c["hi"]), int(c["rebin"]),
                                        bool(c["divide"])), busy=False, ask=c.get("n"))
        except Exception as e:                           # noqa: BLE001
            wd.result = dict(error=html.escape(str(e)), busy=False)

    def on_msg(_w, content, _b):
        if content.get("do") == "map":
            wd.result = dict(wd.result, busy=True)
            threading.Thread(target=work, args=(content,), daemon=True).start()
    wd.on_msg(on_msg)
    display(wd)
    return wd


def method_log(M, **match):
    """The student's computations in the method bench that match (e.g. rebin=1, divide=True)."""
    return [r for r in (M._state().get("method_log") or []) if all(r.get(k) == v for k, v in match.items())]


# --------------------------------------------------------------------------- the game: the current of the coil
def game_current(M):
    g = M._state().get("game") or {}
    if "I" not in g:
        import hashlib
        rng = np.random.default_rng(int(hashlib.sha1(f"{M.proposal} magnet game".encode()).hexdigest()[:8], 16))
        g = dict(g, I=round(float(rng.uniform(0.3, 1.4)), 3))
        M._save_state(game=g)
    return float(g["I"])


def _rotation(u, th):
    """The matrix of a rotation about the unit vector u by th (Rodrigues), as odin_polarized.spin_through applies it."""
    u = np.asarray(u, float)
    K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def game_P(lam, J_vec_uTm):
    """P[i, j](λ) of a uniform rotation about the direction of J by c λ |J| (the sense of odin_polarized)."""
    import odin_polarized as pol
    J = np.asarray(J_vec_uTm) * 1e-6
    u = J / np.linalg.norm(J)
    out = []
    for l in lam:
        R = _rotation(u, pol.GAMMA_SIGN * pol.C_LARMOR * l * np.linalg.norm(J))
        out.append(R.T)            # P[i, j] = component j of the final spin for the spin in along i: (R e_i)_j
    return np.array(out)


def game_measure(M, comp, t_s, rng=None):
    """One measurement of the game: the component comp ("yy", "zz", "yz", "zy") of the coil's center, t_s seconds
    per image (two images: spin in +i and −i). The calibrated rate of the twin's counts in the 8 × 8 central pixels."""
    c = calib()
    rng = rng or np.random.default_rng()
    I = game_current(M)
    lam = np.array(c["lam"])
    Jv = np.array(c["J_center_vec"]) * I / CURRENT
    P = game_P(lam, Jv)
    i, j = "xyz".index(comp[0]), "xyz".index(comp[1])
    rate = np.array(c["rate"])                            # counts per s per wavelength bin, both spins, no analyzer
    share = c["P0"] * P[:, i, j]
    a = rng.poisson(rate * t_s * 0.5 * (1 + share))
    b = rng.poisson(rate * t_s * 0.5 * (1 - share))
    n = np.maximum(a + b, 1)
    Pm = (a - b) / n / c["P0"]
    dP = np.sqrt(np.maximum(1 - (Pm * c["P0"]) ** 2, 1e-6) / n) / c["P0"]
    return dict(comp=comp, t=t_s, P=[round(float(v), 4) for v in Pm], dP=[round(float(v), 4) for v in dP])


def game_score(M, I_sent):
    g = M._state().get("game") or {}
    err = abs(float(I_sent) - game_current(M))
    pts = next((p for tol, p in GAME_POINTS if err <= tol), 0)
    used = sum(2 * m["t"] for m in g.get("meas", [])) / 60
    left = max(0.0, GAME_BUDGET_MIN - used)
    bonus = int(left) if pts else 0
    return dict(err=err, points=pts, bonus=bonus, score=pts + bonus, left=left)


_ON_SEND = []


def game_bench(M):
    """The game (odin_magnet_game.js): measure components of the coil's center, match the curves, send the current."""
    from IPython.display import display
    c = calib()
    game_current(M)
    t = M.truth
    g = M._state().get("game") or {}
    fb = M._state().get("field_bench") or {}
    J06 = float(fb["J"]) if coil(M) and fb.get("J") and fb.get("near") else float(np.linalg.norm(c["J_center_vec"]))
    wd = widget("GameBench")(ctx=dict(budget=GAME_BUDGET_MIN, lam=c["lam"], P0=c["P0"], c=t["c"], u=c["u_center"],
                                      J06=J06, own=bool(coil(M) and fb.get("J") and fb.get("near")),
                                      points=[list(p) for p in GAME_POINTS]),
                             state=dict(g.get("bench") or {}),
                             result=dict(meas=g.get("meas", []), sent=g.get("sent"), score=g.get("score")))

    def on_state(ch):
        M._save_state(game=dict(M._state().get("game") or {}, bench=dict(ch["new"])))
    wd.observe(on_state, "state")

    def push():
        g = M._state().get("game") or {}
        wd.result = dict(meas=g.get("meas", []), sent=g.get("sent"), score=g.get("score"))
        for f in list(_ON_SEND):
            f()

    def on_msg(_w, content, _buffers):
        g = M._state().get("game") or {}
        if content.get("do") == "measure" and not g.get("sent"):
            used = sum(2 * m["t"] for m in g.get("meas", [])) / 60
            t_s = float(content["t"])
            if content.get("comp") not in GAME_COMPONENTS or used + 2 * t_s / 60 > GAME_BUDGET_MIN + 1e-6:
                return
            r = game_measure(M, content["comp"], t_s)
            M._save_state(game=dict(g, meas=g.get("meas", []) + [r]))
        elif content.get("do") == "again":
            M._save_state(game=dict(I=g.get("I"), meas=[], sent=None, score=None, bench={}))
        elif content.get("do") == "send" and not g.get("sent"):
            s = game_score(M, content["I"])
            M._save_state(game=dict(g, sent=float(content["I"]), score=s))
        push()
    wd.on_msg(on_msg)
    display(wd)
    return wd


def game_epilogue(M):
    """What the workshop answers to the current sent, then Maja's last word (and the Mars team, for the fragment)."""
    import ipywidgets as w
    from IPython.display import display
    box = w.HTML()

    def draw():
        g = M._state().get("game") or {}
        s = g.get("score")
        if not g.get("sent") or not s:
            box.value = "<div class='tw-note'>Send your current from the bench above: the workshop answers here.</div>"
            return
        I, sent = game_current(M), float(g["sent"])
        if s["points"] >= 100:
            ws = (f"We replaced the display this morning: the supply was giving <b>{I:.3f} A</b>, and you said "
                  f"{sent:.3f} A. Spot on. The coil goes on ODIN tonight, and we know its field from your neutrons.")
            mj = ("Mission accomplished. You read a current through the windings of a coil, from the turn of spins "
                  "you never saw, the way we will read the fields of samples nobody can open. "
                  + pick(M, "", "The Mars team now knows what a polarized beam can do for their rock, and where it stops. ")
                  + f"<b>Your score: {s['score']} points</b> ({s['points']} for the current, {s['bonus']} for the "
                  f"{s['left']:.0f} min of beam left).")
        elif s["points"]:
            ws = (f"The supply was giving <b>{I:.3f} A</b>; you said {sent:.3f} A. Close, but we set our coils to "
                  "±0.01 A. Can you do better?")
            mj = ("Your curves were right, your line not quite. Which wavelengths tell the angle best? Where cos φ is "
                  "flat, P hardly moves with the field. And a sine tells the sign that a cosine hides. "
                  f"<b>Your score now: {s['score']} points.</b> Start again with another plan if you like.")
        else:
            ws = (f"The supply was giving <b>{I:.3f} A</b>, and you said {sent:.3f} A. We cannot use that number.")
            mj = ("It happens. Before sending, check that the model passes through your points at every wavelength, "
                  "not only at a few: past φ = π, P_yy climbs back, and a smaller field fits the short wavelengths "
                  f"just as well. <b>Your score now: 0 points.</b> Start again with another plan.")
        box.value = maja_html(ws, "Workshop") + maja_html(mj, "Maja")
    _ON_SEND[:] = [draw]
    draw()
    display(box)


# --------------------------------------------------------------------------- the measuring step, the logbook
def panel(M):
    """The measuring step in the page: the polarized room, then the logbook of the folder."""
    pol_room(M)
    files_box(M)


def nicos_box(M):
    import ipywidgets as w
    from IPython.display import display
    try:
        import nb_tools
        nb_tools.nicos("odin")
    except Exception:                                    # noqa: BLE001
        display(w.HTML("<i>Open NICOS from the app (tab Instrument).</i>"))
    files_box(M)


def checklist_html(M):
    s = series(M)
    what = [("p0", "P0: without the sample", "2 images: spin in +y and −y, analyzer y (stage x = 500 mm)", "module 3"),
            ("m0", "the matrix at 0°", "18 images: spin in ±x, ±y, ±z, analyzer x, y, z", "modules 3 and 4"),
            ("m90", "the matrix at 90°", "18 images, the sample turned by 90°", "module 5")]
    out = "<table class='stl-tbl'><tr><th>measurement</th><th>how</th><th>for</th><th>done</th></tr>"
    for k, a, b, f in what:
        ok = s[k] is not None
        out += (f"<tr><td><b>{a}</b></td><td>{b}</td><td>{f}</td><td class='{'stl-ok' if ok else 'stl-no'}'>"
                f"{'✓' if ok else '—'}</td></tr>")
    return out + "</table>"


def files_box(M):
    """The checklist and the polarized images of the proposal folder, with Refresh."""
    import ipywidgets as w
    from IPython.display import display
    from page_output import into
    css = "<style>" + (ODIN / "odin_steel.css").read_text(encoding="utf-8") + "</style>"
    check = w.HTML()
    out = w.Output()
    btn = w.Button(description="Refresh my files", icon="refresh", layout=w.Layout(width="auto"))

    def show(_=None):
        check.value = css + "<div class='stl' style='padding:8px 12px'><b>Your measurements</b>" + checklist_html(M) + "</div>"
        with into(out):
            rs = rows(M)
            if not rs:
                print("No polarized image yet in the folder of proposal", M.proposal)
            for r in rs:
                where = "no sample" if r["empty"] else f"sample, {r['rot']:g}°"
                print(f"{r['file']}  {r['title'][:30]:30s} spin in {r['spin_in']:>2s}, analyzer {r['spin_out']}  "
                      f"{where:14s} t = {r['t']:g} s")
    btn.on_click(show)
    show()
    display(w.VBox([check, w.HTML("<b>Your files</b> (the folder of your proposal, read from the files):"), out,
                    w.HBox([btn])]))


# --------------------------------------------------------------------------- symbols, figures
def defs(rows_):
    """A box that defines symbols before they are used: [(symbol, formula or '', meaning, unit, example)]."""
    import ipywidgets as w
    from IPython.display import display
    css = "<style>" + (ODIN / "odin_magnet.css").read_text(encoding="utf-8") + "</style>"
    body = "".join(f"<tr><td class='mg-sym'>{s}</td><td>{f}</td><td>{m}</td><td>{u}</td><td>{e}</td></tr>"
                   for s, f, m, u, e in rows_)
    display(w.HTML(css + "<div class='mg-defs'><div class='mg-defs-h'>The symbols of this step</div><table>"
                   "<tr><th>symbol</th><th>formula</th><th>what it is</th><th>unit</th><th>example</th></tr>"
                   + body + "</table></div>"))


def so_far_figure(M, module):
    """The figure of the "Before this module" box: the student's own ∫B dl map, once there is one."""
    import matplotlib.pyplot as plt
    import live_view
    from IPython.display import display
    if module in ("m1_spin", "m2_matrix", "m3_measure", "m6_game"):
        return
    try:
        d = analysis(M, 0)
    except Exception:                                    # noqa: BLE001
        d = None
    if not d:
        return
    view = live_view.FigureImage()
    with view:
        fig, ax = plt.subplots(figsize=(5.6, 4.4))
        im = ax.imshow(np.array(d["J"]), origin="lower", extent=EXT, cmap="magma", vmin=0)
        fig.colorbar(im, ax=ax, label="∫B dl along the beam (µT·m)")
        ax.set(xlabel="x, across the beam (mm)", ylabel="y, vertical (mm)",
               title="Your field map (module 4): ∫B dl at each pixel")
        plt.tight_layout()
    display(view)


# --------------------------------------------------------------------------- the characters
_FACE = ('<svg viewBox="0 0 64 64" width="58" height="58"><circle cx="32" cy="32" r="32" fill="{bg}"/>'
         '<path d="M10 60c3-13 12-18 22-18s19 5 22 18" fill="{shirt}"/><circle cx="32" cy="29" r="12" fill="#F1C7A5"/>'
         '<path d="M20 27c0-9 5-14 12-14s12 5 12 14c-3-5-7-7-12-7s-9 2-12 7z" fill="{hair}"/>'
         '<circle cx="28" cy="29" r="1.4" fill="#2B2B2B"/><circle cx="36" cy="29" r="1.4" fill="#2B2B2B"/>'
         '<path d="M28.5 35c2 1.6 5 1.6 7 0" stroke="#B5634B" stroke-width="1.5" fill="none" stroke-linecap="round"/>'
         '</svg>')
_WORKSHOP = ('<svg viewBox="0 0 64 64" width="58" height="58"><circle cx="32" cy="32" r="32" fill="#4A3B12"/>'
             '<g fill="none" stroke="#F2C230" stroke-width="3">'
             '<ellipse cx="22" cy="32" rx="5" ry="13"/><ellipse cx="32" cy="32" rx="5" ry="13"/>'
             '<ellipse cx="42" cy="32" rx="5" ry="13"/></g>'
             '<path d="M10 32 H54" stroke="#E8EEF2" stroke-width="2" stroke-dasharray="3 3"/></svg>')
_MARS = ('<svg viewBox="0 0 64 64" width="58" height="58"><circle cx="32" cy="32" r="32" fill="#3A1A12"/>'
         '<circle cx="32" cy="32" r="17" fill="#C1440E"/><circle cx="26" cy="27" r="4" fill="#8E2F08"/>'
         '<circle cx="38" cy="38" r="3" fill="#8E2F08"/><circle cx="37" cy="25" r="2" fill="#E07A3F"/></svg>')


def _maja_face():
    import i18n                                   # (the icon the teacher of a class chose, if any)
    return i18n.face("odin", _maja_portrait())


def _maja_portrait():
    p = ODIN.parent / "app" / "shell" / "maja.svg"
    try:
        return p.read_text(encoding="utf-8").strip().replace("<svg ", '<svg width="58" height="58" ', 1)
    except OSError:
        return _FACE.format(bg="#DDEBF7", shirt="#1B5E9A", hair="#8A5A2B")


CHARACTERS = {
    "Maja": dict(name="Maja Holm", role="instrument scientist of ODIN, your mentor", face=None, color="#1B5E9A"),
    "Workshop": dict(name="The workshop", role="of the Neutron Solutions Team, who wound the coil", face=_WORKSHOP,
                     color="#7A5A0F"),
    "Mars team": dict(name="The Mars team", role="planetary scientists and paleomagnetists, your client", face=_MARS,
                      color="#9A3412"),
}
CHAR_CSS = """<style>
.ch {display:flex; gap:12px; align-items:flex-start; margin:10px 0}
.ch-av {flex:0 0 58px; filter:drop-shadow(0 2px 4px rgba(0,0,0,.18))}
.ch-b {position:relative; background:#fff; border:1px solid #D5D9D1; border-radius:14px; padding:9px 14px;
  line-height:1.55; box-shadow:0 2px 8px rgba(0,0,0,.06)}
.ch-b:before {content:""; position:absolute; left:-8px; top:18px; width:14px; height:14px; background:#fff;
  border-left:1px solid #D5D9D1; border-bottom:1px solid #D5D9D1; transform:rotate(45deg)}
.ch-n {font-weight:700; font-size:13px} .ch-n span {font-weight:400; color:#6C7A86; margin-left:6px; font-size:12px}
html[data-theme="dark"] .ch-b, html[data-theme="dark"] .ch-b b, html[data-theme="dark"] .ch-b strong {color:#1B1F24}
</style>"""


def maja_html(text, who="Maja"):
    c = CHARACTERS.get(who) or dict(name=who, role="", face=None, color="#555")
    face = c["face"] or (_maja_face() if who == "Maja" else _FACE.format(bg="#EEE", shirt="#888", hair="#555"))
    return (CHAR_CSS + f"<div class='ch'><div class='ch-av'>{face}</div><div class='ch-b'>"
            f"<div class='ch-n' style='color:{c['color']}'>{c['name']}<span>{c['role']}</span></div>"
            f"<div>{text}</div></div></div>")


def maja(text, who="Maja"):
    import ipywidgets as w
    from IPython.display import display
    display(w.HTML(maja_html(text, who)))


def client(M, coil_text, frag_text):
    """The client of the sample mounted speaks: the workshop for the coil, the Mars team for the fragment."""
    if coil(M):
        maja(coil_text, "Workshop")
    else:
        maja(frag_text, "Mars team")


def say(M, coil_text, frag_text):
    """Maja, with the text of the sample mounted."""
    maja(pick(M, coil_text, frag_text))


def text(M, coil_md, frag_md):
    """A paragraph of the page that depends on the sample (markdown)."""
    from IPython.display import Markdown, display
    display(Markdown(pick(M, coil_md, frag_md)))


# the free block "My own analysis" (module_page.Experiment.free_analysis)
FREE_GIVEN = r"""
import os
import numpy as np, matplotlib.pyplot as plt
import odin_polarized as pol
s = M.kit.series(M)                   # your images: {"p0": {spin_in: path}, "m0": {(spin_in, spin_out): path}, "m90": ...}
for k, v in s.items():
    print(f"{k:4s}", "missing" if v is None else f"{len(v)} files")
"""
FREE_HELP = r"""
Already loaded: `s` (the paths of your images), `np`, `plt`, `pol`. Useful:

| Call | Gives |
|---|---|
| `M.kit.p0_measured(M)` | (P0, its error) from your two images without the sample |
| `P, dP, lam = M.kit.matrix_from(s["m0"], P0, 4)` | the polarization matrix, 4 × 4 pixels added, divided by P0 |
| `phi, dphi = M.kit.angle_and_error(P, dP)` | the angle turned, from the trace |
| `J, dJ = M.kit.line_through_zero(lam, phi, dphi, (2, 5))` | ∫B dl [T m] at each pixel, and its error |
| `pol.rotation_axis(P)` | the direction of the field (the axis of the rotation) |
"""
