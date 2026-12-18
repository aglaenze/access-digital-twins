"""The server of a class in a container (decision of 2026-12-02): the students reach a server that sees only its own
volume, never the files of the teacher's computer.

"Open the class" in the app (classes.open_class) runs, on the teacher's computer, `web_class.py --class <code>
--container <engine>`. That process stays on the computer (the tunnel, the link) and drives:

  * the class container `twin-class-<code>`: the image of the twins (ghcr.io/aglaenze/access-digital-twins), the
    volume `twin-data` at /data (beams, caches, the work of the students), and a copy of the code of this repository
    and of the file of the class, made at start (nothing of this computer is mounted: the container sees no folder of
    it, and cannot change this repository). Its port 7860 is published on 127.0.0.1 only (the tunnel connects there),
    or on every interface for a class on the local network (no tunnel);
  * the follow-up of the teacher: every SYNC_S seconds, the files of the students of this class (logbooks of the
    pages, submissions, measurement logs, calls for help) are copied out of the container into TWIN_RUN_ROOT of the
    computer (export_tar in the container, checked one by one here: plain files of known places only), so that Live,
    the Excel file and the results work as before, also after the class is closed;
  * NICOS for one or two students (no Kubernetes cluster here): the class server (container/nicos_spawner.py) writes a
    request in /tmp/desks of its container; this process reads it (exec), starts a container `twin-desk-<code>-<n>` (start.sh nicos-desk: NICOS of ESS
    on a virtual screen, noVNC on port 6080) on the network of the class, the same volume, at most DESK_MAX at a time
    (about 1.6 GB of memory each), and writes back its state there. The class server relays its screen as on Kubernetes.

Closing the class (classes.close_class) copies the files out one last time and removes the containers and the
network. Engines: Podman (preferred) or Docker, found as the app finds them (app/backend.js).
"""
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGE = os.environ.get("TWIN_IMAGE", "ghcr.io/aglaenze/access-digital-twins:latest")
VOLUME = os.environ.get("TWIN_CLASS_VOLUME", "twin-data")
DESK_MAX = int(os.environ.get("NICOS_LOCAL_MAX", "2"))
SYNC_S = 10
PY = "/opt/conda/envs/mcstas/bin/python"            # the Python of the image (exec does not go through its entrypoint)
STUDENT_RE = re.compile(r"^anon_[A-Za-z0-9_]{1,40}$")
INSTALL = ("To protect this computer, a class runs in a container: install Podman Desktop (free, "
           "https://podman-desktop.io), start it once, then open the class again. On Windows it needs WSL 2.")
# what this repository holds that the class must not see or does not need
SKIP_DIRS = {".git", "work", "node_modules", "build", "__pycache__", ".pytest_cache", "class_preview"}
SKIP_FILES = {"class.json"}


def run_root():
    return os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))


def _run(args, timeout=60, **kw):
    try:
        return subprocess.run(args, capture_output=True, timeout=timeout,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **kw)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(args, 1, b"", str(e).encode())


def find_engine():
    """(path of podman or docker, None) if one runs; (None, why) otherwise. TWIN_ENGINE chooses one."""
    want = os.environ.get("TWIN_ENGINE")
    extra = ([r"C:\Program Files\RedHat\Podman", r"C:\Program Files\Docker\Docker\resources\bin"] if os.name == "nt"
             else ["/opt/podman/bin", "/usr/local/bin", "/opt/homebrew/bin",
                   "/Applications/Docker.app/Contents/Resources/bin"])
    found = None
    for name in ([want] if want else ["podman", "docker"]):
        found = shutil.which(name) or next((shutil.which(name, path=d) for d in extra if shutil.which(name, path=d)), None)
        if found:
            break
    if not found:
        return None, "No container engine (Podman or Docker) on this computer. " + INSTALL
    if _run([found, "info"], timeout=30).returncode != 0:
        return None, (f"{os.path.basename(found)} is installed but does not run: open Podman Desktop (or Docker Desktop) "
                      "and start it, then open the class again.")
    return found, None


def names(code):
    return dict(server=f"twin-class-{code.lower()}", network=f"twin-class-{code.lower()}",
                desk=f"twin-desk-{code.lower()}-")


# --------------------------------------------------------------------------- start, stop
def _code_tar(code):
    """This repository as a tar (twin_src/...), without what the class must not see (work/: the notebooks of the
    accounts of this computer; .git; builds), and the file of the class (twin_class.json)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        tar.add(os.path.join(run_root(), "classes", f"{code}.json"), "twin_class.json", recursive=False)
        for d, dirs, files in os.walk(HERE):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            di = tarfile.TarInfo(("twin_src/" + os.path.relpath(d, HERE).replace(os.sep, "/")).rstrip("/."))
            di.type, di.mode, di.mtime = tarfile.DIRTYPE, 0o755, int(time.time())
            tar.addfile(di)                       # (readable by the user of the image, whoever extracts it)
            for f in files:
                if f in SKIP_FILES or f.endswith(".pyc"):
                    continue
                p = os.path.join(d, f)
                rel = os.path.relpath(p, HERE).replace(os.sep, "/")
                info = tar.gettarinfo(p, "twin_src/" + rel)
                info.uid = info.gid = 0
                info.uname = info.gname = "root"
                info.mode = 0o755 if f.endswith(".sh") else 0o644
                if info.isfile():
                    with open(p, "rb") as fh:
                        tar.addfile(info, fh)
    return buf.getvalue()


def server_command(code, port_inside=7860):
    """What the class container runs (through start.sh: any command, in the activated environment). Unbuffered (-u):
    its line "Server ready on this computer" must reach `logs -f` at once, or web_class.in_container never starts the
    follow-up loop (files of the students, NICOS requests): CI of 2026-12-03."""
    return ["bash", "-c",
            "set -e; cp -r /tmp/twin_src/. \"$HOME/twin/\"; cd \"$HOME/twin\"; "
            "python container/fetch_fronts.py || echo 'WARNING: upstream parts not downloaded'; "
            f"exec python -u web_class.py --class {code} --port {port_inside} --no-tunnel"]


def start(engine, code, port, tunnel=True, log=print):
    """Creates and starts the class container (removing an older one of the same class). Returns its name."""
    n = names(code)
    stop(engine, code, sync=False)
    ALIVE[code] = {}
    _run([engine, "network", "create", n["network"]])
    if _run([engine, "image", "inspect", IMAGE]).returncode != 0:
        log(f"Downloading the image of the twins ({IMAGE}, several GB, once)...")
        r = _run([engine, "pull", IMAGE], timeout=3 * 3600)
        if r.returncode != 0:
            raise RuntimeError("the image could not be downloaded: " + r.stderr.decode(errors="replace")[-300:])
    publish = f"127.0.0.1:{port}:7860" if tunnel else f"{port}:7860"
    r = _run([engine, "create", "--name", n["server"], "--label", f"twin-class={code}", "--network", n["network"],
              "-p", publish, "-v", f"{VOLUME}:/data",
              "-e", "TWIN_CLASS_CONTAINER=1", "-e", "PYTHONUNBUFFERED=1", "-e", "TWIN_CLASS_FILE=/tmp/twin_class.json",
              "-e", f"TWIN_DESK_REQUESTS={DESKS}",
              "-e", f"TWIN_HEAVY_SLOTS={os.environ.get('TWIN_HEAVY_SLOTS', '2')}",
              # (GitHub Actions: the token of the run, for the download of the upstream parts; never set otherwise)
              *(["-e", "GITHUB_TOKEN"] if os.environ.get("GITHUB_ACTIONS") and os.environ.get("GITHUB_TOKEN") else []),
              IMAGE] + server_command(code))
    if r.returncode != 0:
        raise RuntimeError("the class container could not be created: " + r.stderr.decode(errors="replace")[-400:])
    r = _run([engine, "cp", "-", f"{n['server']}:/tmp"], input=_code_tar(code), timeout=300)
    if r.returncode != 0:
        raise RuntimeError("the code could not be copied into the container: " + r.stderr.decode(errors="replace")[-400:])
    r = _run([engine, "start", n["server"]])
    if r.returncode != 0:
        raise RuntimeError("the class container did not start: " + r.stderr.decode(errors="replace")[-400:])
    return n["server"]


def running(engine, name):
    r = _run([engine, "inspect", "-f", "{{.State.Running}}", name], timeout=30)
    return r.returncode == 0 and r.stdout.decode().strip() == "true"


def stop(engine, code, sync=True):
    """Copies the files of the students out (sync), then removes the containers of the class and its network."""
    n = names(code)
    ALIVE.pop(code, None)
    if sync:
        try:
            pull(engine, code)
        except Exception as e:                    # noqa: BLE001 (the class is closed anyway)
            print("last copy of the results failed:", e)
    r = _run([engine, "ps", "-aq", "--filter", f"label=twin-class={code}"])
    ids = r.stdout.decode().split()
    if ids:
        _run([engine, "rm", "-f"] + ids, timeout=120)
    _run([engine, "network", "rm", n["network"]])


# --------------------------------------------------------------------------- the files of the students
# what export_tar sends, and what pull accepts (relative to TWIN_RUN_ROOT; anon_<sid> = a student of a web class)
ALLOWED = [re.compile(p) for p in (
    r"progress/anon_[A-Za-z0-9_]+/[A-Za-z0-9_.-]+\.(json|jsonl)",
    r"web_results/anon_[A-Za-z0-9_]+/[A-Za-z0-9_.-]+\.json",
    r"(odin|loki)/anon_[A-Za-z0-9_]+/log\.jsonl",
    r"(odin|loki)/anon_[A-Za-z0-9_]+/[A-Za-z0-9_.-]+/raw/log\.jsonl",
    r"data/(odin|loki)/[A-Za-z0-9_.-]+(/raw)?/log\.jsonl",
)]
MAX_FILE = 20 << 20


def export_tar(code):
    """In the class container: the files of the students of this class that the teacher's follow-up reads (live()),
    as a tar (bytes)."""
    import glob
    rr = run_root()
    students = []
    for wj in glob.glob(os.path.join(rr, "progress", "anon_*", "web.json")):
        try:
            with open(wj, encoding="utf-8") as f:
                if json.load(f).get("class") == code:
                    students.append(os.path.basename(os.path.dirname(wj)))
        except (OSError, ValueError):
            pass
    files = []
    for uid in students:
        files += glob.glob(os.path.join(rr, "progress", uid, "*.json*"))
        files += glob.glob(os.path.join(rr, "web_results", uid, "*.json"))
        for instr in ("odin", "loki"):
            files += glob.glob(os.path.join(rr, instr, uid, "log.jsonl"))
            files += glob.glob(os.path.join(rr, instr, uid, "*", "raw", "log.jsonl"))
            try:                                  # the free beamtime of the student: the folder of its proposal
                with open(os.path.join(rr, "progress", uid, f"free_beamtime_{instr}.json"), encoding="utf-8") as f:
                    fb = json.load(f).get("folder") or ""
                files.append(os.path.join(fb, "log.jsonl"))
            except (OSError, ValueError):
                pass
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for p in dict.fromkeys(files):
            rel = os.path.relpath(p, rr).replace(os.sep, "/")
            if os.path.isfile(p) and not os.path.islink(p) and any(a.fullmatch(rel) for a in ALLOWED):
                tar.add(p, rel, recursive=False)
    return buf.getvalue()


def pull(engine, code):
    """Copies the files of the students of the class out of its container into TWIN_RUN_ROOT of this computer. The tar
    comes from the container (not trusted): plain files at the known places only, of a reasonable size."""
    n = names(code)
    r = _run([engine, "exec", "-w", "/home/mambauser/twin", n["server"], PY, "-c",
              f"import sys, class_container as c; sys.stdout.buffer.write(c.export_tar({code!r}))"], timeout=120)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace")[-300:])
    return extract(r.stdout, run_root())


def extract(data, rr):
    """The files of a tar of export_tar written into rr: plain files at the known places only (ALLOWED), not too big;
    returns how many."""
    k = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r") as tar:
        for m in tar.getmembers():
            if (not m.isfile() or m.size > MAX_FILE or not any(a.fullmatch(m.name) for a in ALLOWED)
                    or any(x in (".", "..") for x in m.name.split("/"))):
                continue
            dest = os.path.join(rr, *m.name.split("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            data = tar.extractfile(m).read()
            tmp = dest + ".part"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, dest)
            k += 1
    return k


def clear_help(engine, code, student):
    """The teacher has seen a call for help: cleared in the container too (its file is the one the page reads)."""
    if not STUDENT_RE.match(student or ""):
        return False
    r = _run([engine, "exec", "-w", "/home/mambauser/twin", names(code)["server"], PY, "-c",
              f"import classes; print(classes.clear_help({code!r}, {student!r}, here_only=True))"], timeout=60)
    return r.returncode == 0 and r.stdout.decode().strip() == "True"


def answer_message(engine, code, student, mid, text):
    """The teacher's answer to a question of a student ("Ask your teacher"): written in the container too (its file is
    the one the page reads)."""
    if not STUDENT_RE.match(student or ""):
        return False
    r = _run([engine, "exec", "-w", "/home/mambauser/twin", names(code)["server"], PY, "-c",
              f"import classes; print(classes.answer_message({code!r}, {student!r}, {int(mid)!r}, {str(text)!r}, here_only=True))"],
             timeout=60)
    return r.returncode == 0 and r.stdout.decode().strip() == "True"


# --------------------------------------------------------------------------- NICOS for one or two students
DESKS = "/tmp/desks"                               # in the class container (nicos_spawner.py, host backend)
ALIVE = {}                                         # code -> {student: {host, instrument}}
_ASK = ("cd %s 2>/dev/null || exit 0; for f in *.request *.stop; do [ -f \"$f\" ] || continue; "
        "printf '%%s %%s\n' \"$f\" \"$(head -c 12 \"$f\" | tr -cd 'a-z')\"; rm -f \"$f\"; done" % DESKS)


def _tell(engine, server, student, **st):
    """Writes the state of the NICOS of a student into the class container (<student>.state.json), or removes it."""
    if st:
        _run([engine, "exec", "-i", server, "sh", "-c",
              f"mkdir -p {DESKS} && cat > {DESKS}/{student}.part && mv {DESKS}/{student}.part {DESKS}/{student}.state.json"],
             input=json.dumps(st).encode())
    else:
        _run([engine, "exec", server, "rm", "-f", f"{DESKS}/{student}.state.json"])


def desks(engine, code):
    """Answers the requests of the class server (container/nicos_spawner.py, host backend), read in its container
    (nothing of this computer is shared): <student>.request (an instrument) -> a desk container, its state in
    <student>.state.json; <student>.stop -> removed. At most DESK_MAX desks at a time. The names come from the
    container: only a student id and an instrument are accepted."""
    n = names(code)
    alive = ALIVE.setdefault(code, {})
    for s, st in list(alive.items()):
        if not running(engine, st["host"]):
            alive.pop(s)
            _tell(engine, n["server"], s, state="failed", message="the NICOS of this student stopped")
    r = _run([engine, "exec", n["server"], "sh", "-c", _ASK])
    for line in r.stdout.decode(errors="replace").splitlines():
        m = re.fullmatch(r"(anon_[A-Za-z0-9_]{1,40})\.(request|stop) ?([a-z]*)", line.strip())
        if not m:
            continue
        s, what, instr = m.groups()
        if what == "stop":
            if s in alive:
                _run([engine, "rm", "-f", alive.pop(s)["host"]], timeout=120)
            _tell(engine, n["server"], s)
            continue
        if instr not in ("odin", "loki") or s in alive:
            continue
        if len(alive) >= DESK_MAX:
            _tell(engine, n["server"], s, state="full", message=(
                f"NICOS already runs for {len(alive)} student(s) of this class: the most this computer can hold "
                "(about 1.6 GB of memory each). Ask your teacher; NICOS for every student needs the class on a "
                "cluster (UCloud)."))
            continue
        used = {st["host"] for st in alive.values()}
        host = next(f"{n['desk']}{i}" for i in range(1, DESK_MAX + 2) if f"{n['desk']}{i}" not in used)
        _run([engine, "rm", "-f", host])
        r2 = _run([engine, "run", "-d", "--name", host, "--label", f"twin-class={code}", "--network", n["network"],
                   "-v", f"{VOLUME}:/data", "-e", f"TWIN_STUDENT={s}", "-e", f"TWIN_INSTRUMENT={instr}",
                   "-e", "TWIN_SHARED_ROOT=/data/twin", IMAGE, "nicos-desk"], timeout=120)
        if r2.returncode != 0:
            _tell(engine, n["server"], s, state="failed",
                  message="NICOS could not start: " + r2.stderr.decode(errors="replace")[-200:])
            continue
        alive[s] = dict(host=host, instrument=instr)
        _tell(engine, n["server"], s, state="running", host=host, instrument=instr)


def loop(engine, code, server, stop_flag=lambda: False, log=print):
    """While the class container runs: the requests for NICOS (every 2 s), the files of the students (every SYNC_S)."""
    last = 0.0
    while not stop_flag():
        if not running(engine, server):
            log("The class container stopped.")
            return
        try:
            desks(engine, code)
        except Exception as e:                    # noqa: BLE001
            log(f"NICOS requests: {e}")
        if time.time() - last > SYNC_S:
            last = time.time()
            try:
                pull(engine, code)
            except Exception as e:                # noqa: BLE001
                log(f"copy of the results: {e}")
        time.sleep(2)
