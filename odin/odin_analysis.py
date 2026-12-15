"""The analysis bench of a beamtime on ODIN (free_beamtime_page.FreeBeamtime.analyze, her request of 2026-12-15: every
big step of the modules of the meteorite must be possible in a beamtime, without code). One widget (odin_analysis.js),
three tabs, on the files of the proposal folder:

    1. Images: the transmission T = (I − dark) / (open beam − dark) of a camera image; a box gives the mean of T, its
       scatter, the number of pixels and the error of the mean, −ln T and Σ = −ln T / L for a thickness L; a line gives
       a profile, and an edge fitted on it gives the blur (an error function: its FWHM);
    2. Tomography: a series of projections (one title, angles over 180°) rebuilt by filtered back-projection
       (odin_radiography.Reconstruction); a horizontal and a vertical slice; a ball measures Σ (mean, scatter, number
       of voxels, error of the mean), the matrix around it (a shell), their ratio and the excess summed in the ball;
       each measurement can be kept as a card; a line across an edge of a slice gives the blur of the tomography;
    3. Wavelength: a histogram image of the Timepix3 (counts per wavelength bin) and its open beam: T(λ) in two
       boxes, −ln T(λ) and their ratio, in bins of wavelength chosen.

    import odin_analysis
    odin_analysis.bench(folder)           # displays the bench; its cards and kept results in <folder>/../analysis.json
"""
import base64
import glob
import json
import os
import re
import threading

import numpy as np

_META = {}                 # file -> (mtime, metadata)
_REC = {}                  # key of a tomography -> Reconstruction


def _f32(a):
    return base64.b64encode(np.ascontiguousarray(a, "<f4").tobytes()).decode()


def meta(path):
    """What the bench needs to know of a file: its kind (camera, hist, events, other), title, exposure, pixels,
    shutter, sample moved out (open beam), rotation angle, field (mm)."""
    import h5py
    mt = os.path.getmtime(path)
    if path in _META and _META[path][0] == mt:
        return _META[path][1]
    d = dict(name=os.path.basename(path), kind="other", title="", t=0.0, px=0, shutter="", out=False, rot=0.0)
    try:
        with h5py.File(path, "r") as h:
            e = h["entry"]
            d["title"] = e["title"][()].decode() if "title" in e else ""
            d["t"] = float(e["duration"][()]) if "duration" in e else 0.0
            if "sample" in e:
                s = e["sample"]
                d["rot"] = float(s["rotation_angle"][()]) if "rotation_angle" in s else 0.0
                d["out"] = abs(float(s["x_translation"][()])) > 0.05 if "x_translation" in s else False
                d["sample"] = s["name"][()].decode() if "name" in s else ""
            if "instrument/camera/data" in e:
                cam = e["instrument/camera"]
                shp = cam["data"].shape
                d["kind"] = "hist" if cam.attrs.get("mode", "") == "tof histogram" else "camera"
                d["px"] = int(shp[-1])
                d["shutter"] = str(cam.attrs.get("shutter", ""))
                d["choppers"] = str(cam.attrs.get("choppers", ""))
                d["pinhole_mm"] = round(1000 * float(cam.attrs.get("pinhole_m", 0)), 1)
                d["l_mm"] = round(1000 * float(cam.attrs.get("detector_distance_m", 0)), 1)
                if "x_pixel_offset" in cam:
                    x = cam["x_pixel_offset"][()]
                    y = cam["y_pixel_offset"][()]
                    step = float(abs(x[1] - x[0])) if len(x) > 1 else 0.0
                    u = 1000.0 if float(np.max(np.abs(x))) < 1 else 1.0          # offsets in m: the bench uses mm
                    d["field"] = [u * float(x[0] - step / 2), u * float(x[-1] + step / 2), u * float(y[0] - step / 2),
                                  u * float(y[-1] + step / 2)]
            elif "instrument/timepix3" in e:
                d["kind"] = "events"
    except (OSError, KeyError, ValueError):
        pass
    d["role"] = ("dark" if d["shutter"] == "closed" else "open beam" if d["out"] else "sample")
    m = re.match(r"(.*?)\s*rot=\s*[-0-9.]+\s*$", d["title"])
    d["series"] = m.group(1) if m else ""
    _META[path] = (mt, d)
    return d


def list_files(folder):
    """The camera and histogram files of the folder (newest first), and the tomographies (series of one title)."""
    fs = sorted(glob.glob(os.path.join(folder, "*.nxs")), key=os.path.getmtime, reverse=True)
    out = [meta(f) for f in fs]
    images = [m for m in out if m["kind"] == "camera" and not m["series"]]
    hists = [m for m in out if m["kind"] == "hist"]
    series = {}
    for m in out:
        if m["kind"] == "camera" and m["series"]:
            series.setdefault((m["series"], m["px"]), []).append(m)
    tomos = [dict(key=f"{k[0]}|{k[1]}", title=k[0], px=k[1], n=len(v), names=[x["name"] for x in
                  sorted(v, key=lambda x: x["rot"])], angles=sorted(x["rot"] for x in v), t=v[0]["t"])
             for k, v in series.items() if len(v) >= 5]
    refs = [m for m in out if m["kind"] == "camera"]      # darks and open beams: any camera image (series or not)
    return dict(images=images, hists=hists, tomos=tomos, refs=[m for m in refs if m["role"] != "sample"])


def _read(folder, name):
    import h5py
    with h5py.File(os.path.join(folder, name), "r") as h:
        return h["entry/instrument/camera/data"][()].astype(float)


def transmission(folder, sample, open_beam, dark=None):
    """T of a camera image: (I − D) / (O − D), each normalized by its exposure."""
    ms, mo = meta(os.path.join(folder, sample)), meta(os.path.join(folder, open_beam))
    I, O = _read(folder, sample), _read(folder, open_beam)
    if I.shape != O.shape:
        raise ValueError(f"the image has {I.shape[0]} pixels across, the open beam {O.shape[0]}: take both with the "
                         "same camera")
    if dark:
        md = meta(os.path.join(folder, dark))
        D = _read(folder, dark)
        if D.shape != I.shape:
            raise ValueError("the dark was taken with another camera")
        dI, dO = D * ms["t"] / max(md["t"], 1e-9), D * mo["t"] / max(md["t"], 1e-9)
    else:
        dI = dO = 0.0
    T = (I - dI) / ms["t"] / np.maximum((O - dO) / mo["t"], 1e-9)
    return T, ms


def tof_counts(folder, sample, open_beam, max_bins=60):
    """The counts (λ, y, x) of a histogram image of the Timepix3 and of its open beam, their exposures, and the bin
    edges [Å]; bins of λ grouped by whole numbers so that there are at most max_bins (the page gets them all)."""
    import h5py
    out = []
    for name in (sample, open_beam):
        with h5py.File(os.path.join(folder, name), "r") as h:
            cam = h["entry/instrument/camera"]
            out.append((cam["data"][()].astype(float), float(h["entry/duration"][()]), cam["wavelength"][()]))
    (S, ts, e1), (O, to, e2) = out
    if S.shape != O.shape or not np.allclose(e1, e2):
        raise ValueError("the image and the open beam were not taken with the same wavelength bins and pixels")
    g = int(np.ceil(S.shape[0] / max_bins))
    if g > 1:
        nb = S.shape[0] // g
        S = S[:nb * g].reshape(nb, g, *S.shape[1:]).sum(1)
        O = O[:nb * g].reshape(nb, g, *O.shape[1:]).sum(1)
        e1 = e1[:nb * g + 1:g]
    return S, O, ts, to, e1


# the materials whose Σ(λ) the wavelength tab compares with an excess (module 4 of the meteorite: is it water?)
REFERENCES = [("water (H₂O)", "stdlib::LiquidWaterH2O_T293.6K.ncmat"), ("salt (NaCl)", "NaCl_sg225_SodiumChloride.ncmat"),
              ("iron (Fe)", "Fe_sg229_Iron-alpha.ncmat")]


def references(lams):
    """Σ(λ) [cm⁻¹] of the reference materials at the wavelengths lams [Å] (NCrystal: scattering + absorption)."""
    import NCrystal as NC
    out = []
    for name, cfg in REFERENCES:
        m = NC.load(cfg)
        n = m.info.getNumberDensity()
        out.append(dict(name=name, sigma=[float((m.scatter.xsect(wl=float(L)) + m.absorption.xsect(wl=float(L))) * n)
                                          for L in lams]))
    return out


def reconstruction(folder, key, open_beam, dark=None):
    """The reconstruction of a tomography (cached): key "title|pixels" of list_files()."""
    import odin_radiography as tomo
    ck = (folder, key, open_beam, dark)
    if ck in _REC:
        return _REC[ck]
    title, px = key.rsplit("|", 1)
    files = [os.path.join(folder, m["name"]) for m in (meta(f) for f in glob.glob(os.path.join(folder, "*.nxs")))
             if m["series"] == title and m["px"] == int(px) and m["kind"] == "camera"]
    rec = tomo.Reconstruction(sorted(files), os.path.join(folder, open_beam),
                              os.path.join(folder, dark) if dark else None)
    _REC.clear()                       # one at a time (memory)
    _REC[ck] = rec
    return rec


def ball(rec, x, y, z, r, shell=(0.4, 0.6)):
    """Σ in a ball of radius r around (x, y, z) [mm]: its voxels, and the matrix in a shell around it (median)."""
    p = rec.pixel

    def voxels(rmin, rmax, step=1):
        d = np.arange(-rmax, rmax + 1e-9, p * step)
        X, Y, Z = np.meshgrid(d, d, d, indexing="ij")
        R = np.sqrt(X ** 2 + Y ** 2 + Z ** 2)
        m = (R <= rmax) & (R >= rmin)
        vals = []
        for dy in np.unique(Y[m]):
            sel = m & (Y == dy)
            vals.append(rec._bp([rec._row(y + dy)], x + X[sel], z + Z[sel])[0])
        return np.concatenate(vals) if vals else np.array([])

    v = voxels(0.0, r)
    # the shell: thinned out when large (every other voxel: the matrix needs a median, not every voxel)
    step = 1 if shell[1] / p < 12 else 2
    sh = voxels(shell[0], shell[1], step)
    bg = float(np.median(sh)) if sh.size else float("nan")
    n = int(v.size)
    mean = float(np.mean(v)) if n else float("nan")
    sd = float(np.std(v, ddof=1)) if n > 1 else float("nan")
    vol = n * p ** 3                                  # mm³
    return dict(x=x, y=y, z=z, r=r, n=n, mean=mean, sd=sd, err=sd / np.sqrt(n) if n > 1 else float("nan"),
                matrix=bg, matrix_sd=float(np.std(sh)) if sh.size else float("nan"),
                ratio=mean / bg if bg else float("nan"), excess=float((mean - bg) * vol), vol=vol, pixel=p)


# --------------------------------------------------------------------------- the widget
def bench(folder, show=True):
    """The analysis bench on the files of `folder` (the raw folder of a proposal); displayed unless show=False."""
    import anywidget
    import traitlets as t
    from IPython.display import display
    import pathlib

    here = pathlib.Path(__file__).parent

    class AnalysisBench(anywidget.AnyWidget):
        _esm = here / "odin_analysis.js"
        _css = here / "odin_analysis.css"
        files = t.Dict().tag(sync=True)
        request = t.Dict().tag(sync=True)
        result = t.Dict().tag(sync=True)
        kept = t.List().tag(sync=True)
        busy = t.Unicode("").tag(sync=True)

    store = os.path.join(os.path.dirname(folder.rstrip("/\\")), "analysis.json")

    def load():
        try:
            with open(store, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    wd = AnalysisBench(files=list_files(folder), kept=list(load().get("kept") or []))

    def save_kept(change):
        d = load()
        d["kept"] = list(change["new"])
        os.makedirs(os.path.dirname(store), exist_ok=True)
        with open(store, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1)

    wd.observe(save_kept, "kept")

    def work(rq):
        kind = rq.get("kind")
        try:
            if kind == "files":
                wd.files = list_files(folder)
                return
            if kind == "T":
                T, ms = transmission(folder, rq["sample"], rq["open"], rq.get("dark") or None)
                fld = ms.get("field") or [-7.04, 7.04, -7.04, 7.04]
                wd.result = dict(kind="T", n=int(T.shape[0]), T=_f32(T), field=fld, title=ms["title"],
                                 px=int(T.shape[0]), rid=rq.get("rid"))
            elif kind == "tomo":
                wd.busy = "Rebuilding your tomography: the projections are filtered (a few seconds to a minute)..."
                rec = reconstruction(folder, rq["key"], rq["open"], rq.get("dark") or None)
                wd.busy = ""
                wd.result = dict(kind="tomo", n=rec.n, pixel=rec.pixel, half=float(rec.mm[-1] + rec.pixel / 2),
                                 rid=rq.get("rid"))
            elif kind == "slice":
                rec = reconstruction(folder, rq["key"], rq["open"], rq.get("dark") or None)
                if rq["axis"] == "h":
                    S = rec.horizontal(float(rq["at"]))          # rows z, columns x
                else:
                    S = rec.vertical(float(rq["at"]))            # rows y, columns x
                wd.result = dict(kind="slice", axis=rq["axis"], at=float(rq["at"]), n=int(S.shape[0]), S=_f32(S),
                                 rid=rq.get("rid"))
            elif kind == "ball":
                rec = reconstruction(folder, rq["key"], rq["open"], rq.get("dark") or None)
                b = ball(rec, float(rq["x"]), float(rq["y"]), float(rq["z"]), float(rq["r"]),
                         (float(rq.get("s0", 0.4)), float(rq.get("s1", 0.6))))
                wd.result = dict(kind="ball", rid=rq.get("rid"), **b)
            elif kind == "tof":
                S, O, ts, to, e = tof_counts(folder, rq["sample"], rq["open"])
                fld = meta(os.path.join(folder, rq["sample"])).get("field") or [-7.04, 7.04, -7.04, 7.04]
                lam = (np.asarray(e[1:]) + np.asarray(e[:-1])) / 2
                wd.result = dict(kind="tof", nl=int(S.shape[0]), n=int(S.shape[1]), S=_f32(S), O=_f32(O), ts=ts,
                                 to=to, edges=[float(v) for v in e], field=fld, refs=references(lam),
                                 rid=rq.get("rid"))
        except Exception as ex:                          # noqa: BLE001
            wd.busy = ""
            wd.result = dict(kind="error", text=str(ex), rid=rq.get("rid"))

    def on_req(change):
        rq = dict(change["new"] or {})
        if rq:
            threading.Thread(target=work, args=(rq,), daemon=True).start()

    wd.observe(on_req, "request")
    if show:
        display(wd)
    return wd
