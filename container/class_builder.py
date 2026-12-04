"""The sample builder in an online class: the page of the app (builder/index.html for ODIN, builder/loki.html for LoKI)
served by the server of the class (Voila, web_class.py; container/voila_launch.py adds these handlers), each anonymous
student in their own proposal.

    GET  <base>/twin/builder?instrument=odin|loki&sid=<id>     the page (the link of the free beamtime page: link())
    GET  <base>/twin/builder/static/<file>                     its script, style, three.js, help pictures
    GET  <base>/twin/builder/api/thumb?...&sid=<id>            the pictures of the gallery
    POST <base>/twin/builder/api/<what>   {"sid": <id>, ...}   what the page asks (builder_api.py, builder_loki.py)

What keeps it safe on a server shared by a class:
  * behind the class password, as every page of the class (@web.authenticated: the Voila token);
  * the proposal is never taken from the page: it is the one the student made on the free beamtime page, found from
    the anonymous id (progress/anon_<sid>/free_beamtime_<instr>.json) and checked in the user office (owner anon_<sid>);
    without it the student can build, look and download, not save. Samples are written only in that proposal's folder
    (data/<instr>/<proposal>/samples, by sample_library.save, whose names are checked);
  * only what a student needs: no "save as a model" (a folder shared by everybody), no fit to measurements;
  * no file of the server is read from a recipe: no "file" anywhere (meshes and voxels from files), NCrystal
    configurations limited to the names of its data library, compositions (solid::) and mixtures of them; requests
    must be JSON (a form of another site cannot post here) and at most MAX_BODY bytes;
  * the computations (seconds each) run in WORKERS processes apart (TWIN_BUILDER_WORKERS, default 2): the server of
    the class stays responsive for the pages; a student has at most PER_STUDENT requests computing at a time, the
    queue at most MAX_QUEUE; each answer waits at most TIMEOUT_S.
"""
import asyncio
import concurrent.futures as cf
import json
import os
import re
import sys
import threading

from jupyter_server.base.handlers import AuthenticatedFileHandler, JupyterHandler
from jupyter_server.utils import url_path_join
from tornado import web

TWIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TWIN not in sys.path:
    sys.path.insert(0, TWIN)

WORKERS = int(os.environ.get("TWIN_BUILDER_WORKERS", "2"))
PER_STUDENT = 3            # requests of one student computing at a time (the page asks preview, sigmas, checks...)
MAX_QUEUE = 64             # requests computing or waiting for a worker, all students together
TIMEOUT_S = 180.0
MAX_BODY = 8 * 1024 * 1024
ODIN_CALLS = ("info", "load", "preview", "radiograph", "check", "sigmas", "catalogue_sigmas", "yaml", "parse", "save")
LOKI_CALLS = ("info", "load", "view", "check", "save", "download")
SID = re.compile(r"[a-z0-9]{6,16}")


def _run_root():
    return os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))


# --------------------------------------------------------------------------- the student and their proposal
def proposal_of(instrument, sid):
    """The proposal of the student (anon_<sid>) for an instrument: the one of their free beamtime page, else their
    newest free proposal; checked in the user office (owner). "" if none."""
    import user_office
    uid = "anon_" + sid
    mine = lambda p: bool(p) and p.get("owner") == uid and p.get("instrument") == instrument   # noqa: E731
    try:
        with open(os.path.join(_run_root(), "progress", uid, f"free_beamtime_{instrument}.json"), encoding="utf-8") as f:
            pid = str(json.load(f).get("proposal") or "")
        if pid and mine(user_office.get(pid)):
            return pid
    except (OSError, ValueError):
        pass
    own = [p for p in user_office.proposals(instrument, owner=uid) if mine(p)]
    return str(own[0]["id"]) if own else ""


# --------------------------------------------------------------------------- what a recipe may hold
_DATA_NAME = re.compile(r"(stdlib::)?[A-Za-z0-9_+.\-]+\.ncmat")


def check_cfg(c):
    """An NCrystal configuration a student may give: data of the NCrystal library (by name), compositions (solid::),
    gases (freegas::), mixtures of them (phases<...>), with parameters; no path."""
    c = str(c).strip()
    if "\\" in c or ".." in c:
        raise ValueError(f"material {c!r}: not allowed in a class")
    m = re.fullmatch(r"phases<(.*)>((?:;[^<>]*)?)", c)
    parts = [p.partition("*")[2] for p in m.group(1).split("&")] if m else [c]
    tail = m.group(2) if m else ""
    for p in parts + ([tail] if tail else []):
        name, _, params = p.partition(";")
        if "/" in params:
            raise ValueError(f"material {c!r}: not allowed in a class")
        if p is tail or (name.startswith(("solid::", "freegas::")) and re.fullmatch(r"[A-Za-z0-9:/.\-+_]+", name)):
            continue
        if not _DATA_NAME.fullmatch(name):
            raise ValueError(f"material {c!r}: in a class, a material of NCrystal's library by name, a composition "
                             "(formula and density) or a mixture of them")


def check_recipe(obj, names=()):
    """ValueError if a recipe (or holder) would make the server read a file: a "file" anywhere (meshes, voxels), or
    an NCrystal configuration with a path. names: the materials of the recipe (a calibration may name them)."""
    def go(x, key=""):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "file":
                    raise ValueError("a recipe of a class cannot read files of the server (meshes and voxels from "
                                     "files): use the shapes of the builder")
                if k in ("ncrystal", "base", "add") and isinstance(v, str) and v not in names and v != "water":
                    check_cfg(v)
                go(v, k)
        elif isinstance(x, list):
            for v in x:
                go(v, key)

    if not isinstance(obj, dict):
        return
    mats = obj.get("materials") or {}
    names = set(names) | set(mats)
    for v in mats.values():
        if isinstance(v, str):
            check_cfg(v)
    go(obj)


# --------------------------------------------------------------------------- the workers
_POOL, _POOL_LOCK = None, threading.Lock()
_BUSY = {}                 # sid -> requests computing
_QUEUED = [0]


def _init_worker():
    import builder_api as B
    B.warm()


def call(module, name, *a):
    """Runs builder_api.<name> or builder_loki.<name> (in a worker process)."""
    import importlib
    return getattr(importlib.import_module(module), name)(*a)


def pool():
    global _POOL
    with _POOL_LOCK:
        if _POOL is None:
            import multiprocessing as mp
            _POOL = cf.ProcessPoolExecutor(max_workers=WORKERS, mp_context=mp.get_context("spawn"),
                                           initializer=_init_worker)
        return _POOL


async def run(sid, module, name, *a, own_limit=True):
    if (own_limit and _BUSY.get(sid, 0) >= PER_STUDENT) or _QUEUED[0] >= MAX_QUEUE:
        raise ValueError("The builder is busy: wait a few seconds, then try again.")
    _BUSY[sid] = _BUSY.get(sid, 0) + 1
    _QUEUED[0] += 1
    try:
        fut = asyncio.get_event_loop().run_in_executor(pool(), call, module, name, *a)
        return await asyncio.wait_for(fut, TIMEOUT_S)
    except asyncio.TimeoutError:
        raise ValueError(f"Not done after {TIMEOUT_S:.0f} s: a simpler sample (fewer or larger grains).") from None
    except cf.process.BrokenProcessPool:
        global _POOL
        with _POOL_LOCK:
            _POOL = None                      # (a worker died, out of memory?): new workers next time
        raise ValueError("The computation stopped (too large a sample?): a simpler one.") from None
    finally:
        _QUEUED[0] -= 1
        _BUSY[sid] -= 1
        if not _BUSY[sid]:
            _BUSY.pop(sid)


# --------------------------------------------------------------------------- handlers
def _thumb_ready(instrument, kind, ref, proposal):
    """An ODIN thumbnail already made (shipped with the code, or cached on disk), else None."""
    if instrument != "odin":
        return None
    import builder_api as B
    name = B.thumb_key(instrument, kind, ref, proposal) + ".png"
    for f in (os.path.join(B.SHIPPED_THUMBS, name), os.path.join(B.run_root(), "builder", "thumbs", name)):
        if os.path.isfile(f):
            with open(f, "rb") as fh:
                return fh.read()
    return None


def _sid(v):
    sid = re.sub(r"[^a-z0-9]", "", str(v or "").lower())[:16]
    if not SID.fullmatch(sid):
        raise web.HTTPError(400, "open the sample builder from the page of your class")
    return sid


class Page(JupyterHandler):
    @web.authenticated
    def get(self):
        _sid(self.get_argument("sid", ""))
        page = "loki.html" if self.get_argument("instrument", "odin").lower() == "loki" else "index.html"
        with open(os.path.join(TWIN, "builder", page), encoding="utf-8") as f:
            self.set_header("Content-Type", "text/html; charset=utf-8")
            self.set_header("Cache-Control", "no-store")
            self.finish(f.read())


class Static(AuthenticatedFileHandler):
    def set_extra_headers(self, path):
        self.set_header("Cache-Control", "no-cache")


class Api(JupyterHandler):
    @web.authenticated
    async def get(self, what):
        if what != "thumb":
            raise web.HTTPError(404)
        sid = _sid(self.get_argument("sid", ""))
        a = lambda k, d="": self.get_argument(k, d)        # noqa: E731
        ins = "loki" if a("instrument", "odin") == "loki" else "odin"
        try:
            prop = proposal_of(ins, sid) if a("kind") == "sample" else ""
            png = _thumb_ready(ins, a("kind"), a("ref"), prop)       # made before (shipped, or cached): at once
            if png is None:                   # (the gallery asks for all its pictures at once: not counted per student)
                png = await (run(sid, "builder_loki", "thumb", a("kind"), a("ref"), prop, own_limit=False)
                             if ins == "loki" else
                             run(sid, "builder_api", "thumb", ins, a("kind"), a("ref"), prop, own_limit=False))
        except Exception:                               # noqa: BLE001 (a picture: never an error page)
            raise web.HTTPError(404) from None
        self.set_header("Content-Type", "image/png")
        self.set_header("Cache-Control", "max-age=600")
        self.finish(png)

    @web.authenticated
    async def post(self, what):
        if not self.request.headers.get("Content-Type", "").startswith("application/json"):
            raise web.HTTPError(400, "JSON expected")
        if len(self.request.body) > MAX_BODY:
            raise web.HTTPError(413, "too large a sample for a class")
        try:
            d = json.loads(self.request.body or b"{}")
        except ValueError:
            raise web.HTTPError(400, "JSON expected") from None
        sid = _sid(d.get("sid"))
        ins = "loki" if d.get("instrument") == "loki" else "odin"
        if what not in (LOKI_CALLS if ins == "loki" else ODIN_CALLS):
            raise web.HTTPError(404)
        try:
            prop = proposal_of(ins, sid)
            out = await (self._loki(what, d, sid, prop) if ins == "loki" else self._odin(what, d, sid, prop))
        except (ValueError, KeyError, TypeError, OSError) as e:
            out = dict(error=str(e))
        except Exception as e:                          # noqa: BLE001 (a recipe that samplecraft cannot build)
            self.log.exception("class builder %s", what)
            out = dict(error=f"{type(e).__name__}: {e}")
        self.set_header("Content-Type", "application/json")
        self.set_header("Cache-Control", "no-store")
        self.finish(json.dumps(out))

    @staticmethod
    def _class_info(out, prop):
        out.update(class_mode=True, proposal=prop)
        return out

    async def _odin(self, what, d, sid, prop):
        import builder_api as B
        rec, hol = d.get("recipe"), d.get("holder")
        names = (rec.get("materials") or {}) if isinstance(rec, dict) else {}
        for x in (rec, hol):
            check_recipe(x, names)
        R = lambda name, *a: run(sid, "builder_api", name, *a)          # noqa: E731
        if what == "info":
            return self._class_info(await R("info", "odin", prop, str(d.get("start", ""))), prop)
        if what == "load":
            return await R("load", "odin", str(d.get("kind", "scratch")), str(d.get("ref", "")), prop)
        if what == "preview":
            return await R("preview", rec, hol, max(16, min(int(d.get("n", 56)), 72)), bool(d.get("grains", True)))
        if what == "radiograph":
            return await R("radiograph", rec, hol, min(max(float(d.get("lam", 3.0)), 0.5), 12.0),
                           B.field_mm(d.get("field_mm")))
        if what == "check":
            return dict(items=await R("check", rec, hol, B.field_mm(d.get("field_mm"))))
        if what == "sigmas":
            lams = tuple(float(x) for x in (d.get("lams") or (1.8, 3.0))[:6])
            return dict(rows=await R("sigmas", rec, hol, lams))
        if what == "catalogue_sigmas":
            return dict(sigma=await R("catalogue_sigmas", min(max(float(d.get("lam", 3.0)), 0.5), 12.0)))
        if what == "yaml":
            return dict(text=B.to_yaml(d.get("obj")))
        if what == "parse":
            obj = B.from_yaml(str(d.get("text", ""))[:MAX_BODY])
            check_recipe(obj if isinstance(obj, dict) else {})
            return dict(obj=obj)
        if not prop:                                    # save
            raise ValueError("Submit your proposal first (the free beamtime page): your samples go with it.")
        return await R("save", "odin", prop, str(d.get("name", "")), str(d.get("title", "")),
                       str(d.get("description", "")), rec, hol)

    async def _loki(self, what, d, sid, prop):
        st = d.get("state")
        R = lambda name, *a: run(sid, "builder_loki", name, *a)         # noqa: E731
        if what == "info":
            return self._class_info(await R("info", prop, str(d.get("start", ""))), prop)
        if what == "load":
            return await R("load", str(d.get("kind", "scratch")), str(d.get("ref", "")), prop,
                           str(d.get("text", ""))[:MAX_BODY])
        if what == "view":
            return await R("view", st)
        if what == "check":
            return dict(items=await R("check", st))
        if what == "download":
            return dict(text=await R("download", str(d.get("title", "")), str(d.get("description", "")), st))
        if not prop:
            raise ValueError("Submit your proposal first (the free beamtime page): your samples go with it.")
        return await R("save", prop, str(d.get("name", "")), str(d.get("title", "")), str(d.get("description", "")), st)


# --------------------------------------------------------------------------- "Which instrument for my sample?"
FINDER_BODY = 4096          # a sample described in a few fields, and a question


def finder_on():
    """Whether the teacher gave the class of this server (TWIN_CLASS) the button "Which instrument for my sample?"
    (classes.py: settings.finder, read at each request: the teacher may switch it on or off during the class)."""
    try:
        import classes
        return bool(classes.setting("finder", False))
    except Exception:                                # noqa: BLE001 (no class file: no button)
        return False


_FINDER_OPTIONS = []


def _finder_options():
    """What the form offers (the same for every student: the library is read once, ~8 s, in a thread of the server)."""
    if not _FINDER_OPTIONS:
        import instrument_finder
        _FINDER_OPTIONS.append(instrument_finder.options())
    return _FINDER_OPTIONS[0]


class Finder(JupyterHandler):
    """GET  <base>/twin-class/finder?sid=<id>                     what the form offers (instrument_finder.options)
    POST <base>/twin-class/finder {sid, sample, question}       what each instrument would see (instrument_finder.analyze)
    Only when the teacher ticked it; behind the class password; the computation in the workers of the builder (a
    sample of the library, a rock: up to ~20 s the first time, then cached). instrument_finder checks the sample: a
    material of the catalogue by its label, a sample of the instruments' library by its name, sizes in ranges; it
    reads no file named by the student and writes nothing of theirs."""
    @web.authenticated
    async def get(self):
        _ = self.xsrf_token                      # sets the _xsrf cookie that the POST sends back (X-XSRFToken)
        if not finder_on():
            raise web.HTTPError(404)
        _sid(self.get_argument("sid", ""))
        self.set_header("Content-Type", "application/json")
        self.finish(json.dumps(await asyncio.get_event_loop().run_in_executor(None, _finder_options)))

    @web.authenticated
    async def post(self):
        if not finder_on():
            raise web.HTTPError(404)
        if not self.request.headers.get("Content-Type", "").startswith("application/json"):
            raise web.HTTPError(400, "JSON expected")
        if len(self.request.body) > FINDER_BODY:
            raise web.HTTPError(413, "too long a request")
        try:
            d = json.loads(self.request.body or b"{}")
        except ValueError:
            raise web.HTTPError(400, "JSON expected") from None
        sid = _sid(d.get("sid"))
        sample = d.get("sample") if isinstance(d.get("sample"), dict) else {}
        try:
            out = await run(sid, "instrument_finder", "analyze", sample, str(d.get("question", ""))[:40])
        except (ValueError, KeyError, TypeError) as e:
            out = dict(error=str(e))
        except Exception as e:                   # noqa: BLE001 (a sample the twin cannot build)
            out = dict(error=f"The twin could not compute this sample ({type(e).__name__}).")
        self.set_header("Content-Type", "application/json")
        self.finish(json.dumps(out))


def handlers(server_url):
    """The handlers to put before Voila's own (container/voila_launch.py)."""
    j = lambda *p: url_path_join(server_url, *p)                       # noqa: E731
    return [(j("twin-class", "finder"), Finder),
            (j("twin", "builder"), Page),
            (j("twin", "builder", "static", "(.*)"), Static, {"path": os.path.join(TWIN, "builder")}),
            (j("twin", "builder", "api", r"(\w+)"), Api)]


# --------------------------------------------------------------------------- the link of a page of the class
def link(instrument="odin"):
    """The address of the sample builder for the student of this kernel (a page of the class: web_user.sign_in has set
    TWIN_USER = anon_<sid>), relative to the server; "" outside a class."""
    uid = os.environ.get("TWIN_USER", "")
    if os.environ.get("TWIN_WEB") != "1" or not uid.startswith("anon_"):
        return ""
    page = os.environ.get("SCRIPT_NAME", "") + os.environ.get("PATH_INFO", "")
    base = re.sub(r"voila/render/.*$", "", page) or "/"
    return f"{base.rstrip('/')}/twin/builder?instrument={'loki' if instrument == 'loki' else 'odin'}&sid={uid[5:]}"


def nicos_link(instrument="odin"):
    """The address of the NICOS of this student (nicos_spawner.py: a pod of their own, relayed under the address of the
    class), relative to the server; "" outside a class."""
    uid = os.environ.get("TWIN_USER", "")
    if os.environ.get("TWIN_WEB") != "1" or not uid.startswith("anon_"):
        return ""
    page = os.environ.get("SCRIPT_NAME", "") + os.environ.get("PATH_INFO", "")
    base = re.sub(r"voila/render/.*$", "", page) or "/"
    return f"{base.rstrip('/')}/twin-class/nicos/{uid}/open?instrument={'loki' if instrument == 'loki' else 'odin'}"


def nicos_link_html(instrument="odin", text="Open NICOS"):
    """A button-like link to the NICOS of this student, in a tab of the class page (data-twin-tab); "" outside a
    class."""
    url = nicos_link(instrument)
    name = {"odin": "ODIN", "loki": "LoKI"}.get(instrument, instrument.upper())
    return (f'<a class="fb-builder" href="{url}" target="_blank" rel="noopener" data-twin-tab="{name} · NICOS" '
            f'data-instrument="{instrument}">{text}</a>' if url else "")


def link_html(instrument="odin", text="Open the sample builder"):
    """A button-like link to the sample builder, "" outside a class. On the class page it opens in a tab next to the
    catalogue (data-twin-tab: tree-lab.html), as in the app; elsewhere (the page alone) in a new tab of the browser."""
    url = link(instrument)
    name = {"odin": "ODIN", "loki": "LoKI"}.get(instrument, instrument.upper())
    return (f'<a class="fb-builder" href="{url}" target="_blank" rel="noopener" data-twin-tab="{name} · Sample builder" '
            f'data-instrument="{instrument}">{text}</a>' if url else "")
