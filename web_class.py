"""The online version for a class, served from a teacher's computer (Windows, Linux, macOS), with a free public
address (a Cloudflare "quick tunnel": no account, the address changes at each start).

    python web_class.py --class <code>                               # a class prepared by the teacher (classes.py)
    python web_class.py --password <class password>                  # in the "mcstas" environment
    python web_class.py --password <class password> --no-tunnel      # this computer / local network only
    python web_class.py --password <class password> --preheat odin/experiments/meteorite_water/pages/default/experiment.ipynb --pool 3
                        # pages of the class opened faster: kernels kept ready, their modules already loaded

With --class, the start page shows only the pages of that class (classes.py: chosen by the teacher, anonymous or
named), the code of the class is the password, and the address printed for the students already holds it (?token=):
they just open it. Without --class, the start page of the template (its own cards) and the password given.

The same server as the container (container/start.sh web): Voila alone serves the start page and the guided pages
(no notebook, no code, no NICOS), behind the class password, each student anonymous (web_user.py). It prints the
address to give to the students; Ctrl+C stops everything. The computer must stay on (and awake) during the class.

The results of the class (pages opened, submissions: answers, times, comments) are kept on this computer, in
TWIN_RUN_ROOT/web_results (and also sent to a dataset of Hugging Face if HF_TOKEN and TWIN_RESULTS_REPO are set).
The table of the class:  python web_results.py <TWIN_RUN_ROOT>/web_results results.xlsx

With --container <engine> (what the app does, classes.open_class): the server of the class runs in a container
(class_container.py: the image of the twins, its own volume; it sees no folder of this computer); this process keeps
the tunnel, copies the files of the students out for the follow-up of the teacher, and starts NICOS for one or two
students when they ask (no Kubernetes cluster here).

cloudflared (the tunnel) is looked for on the PATH, then in ~/McStas_runs/tools/; download it from
https://github.com/cloudflare/cloudflared/releases (one executable).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def run_root():
    return os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))


def cloudflared():
    exe = shutil.which("cloudflared")
    if exe:
        return exe
    for name in ("cloudflared.exe", "cloudflared"):
        p = os.path.join(os.path.expanduser("~"), "McStas_runs", "tools", name)
        if os.path.isfile(p):
            return p
    return None


def start_tunnel(port, password, log, pump):
    """The Cloudflare quick tunnel to 127.0.0.1:<port>: (process, link) or (None, None). The link is also written to
    TWIN_RUN_ROOT/web_class_link.txt (read by the app)."""
    exe = cloudflared()
    if not exe:
        print("cloudflared not found: no public address (see the help of this script).")
        return None, None
    tunnel, url = subprocess.Popen([exe, "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                   errors="replace"), []
    threading.Thread(target=pump, args=(tunnel, "[tunnel]", r"https://[a-z0-9-]+\.trycloudflare\.com", url),
                     daemon=True).start()
    for _ in range(60):
        if url:
            break
        time.sleep(1)
    if not url:
        print("No public address from cloudflared after 60 s: see", log.name)
        return tunnel, None
    link = f"{url[0]}/?token={password}"
    print("\n" + "=" * 70 + f"\n  Link for the students:  {link}\n  (or {url[0]} and the password "
          f"{password})\n" + "=" * 70 + "\n")
    with open(os.path.join(run_root(), "web_class_link.txt"), "w", encoding="utf-8") as f:
        f.write(link + "\n")                              # read by the app (the teacher view shows it)
    return tunnel, link


def in_container(a):
    """The server of the class in a container (class_container.py); here: the tunnel, the files of the students
    copied out, NICOS for one or two students. Stopped by Ctrl+C or by classes.close_class (which removes the
    containers)."""
    import class_container as cc
    import classes
    if not a.klass:
        sys.exit("--container needs --class")
    cls = classes.load(a.klass)
    log = open(os.path.join(run_root(), "web_class.log"), "a", encoding="utf-8")
    ready = threading.Event()

    def pump(proc, tag, pattern=None, found=None):
        for line in proc.stdout:
            log.write(f"{tag} {line}")
            log.flush()
            if "Server ready on this computer" in line:      # (printed by web_class.py in the container)
                ready.set()
            if pattern and found is not None and not found and re.search(pattern, line):
                found.append(re.search(pattern, line).group(0))

    print(f"Class {cls['code']}: {cls['title']}, in a container ({os.path.basename(a.container)})")
    server = cc.start(a.container, cls["code"], a.port, tunnel=not a.no_tunnel, log=print)
    logs = subprocess.Popen([a.container, "logs", "-f", server], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace",
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    threading.Thread(target=pump, args=(logs, "[class container]"), daemon=True).start()
    # the first start downloads the upstream parts of the beams into the volume (minutes, once)
    while not ready.wait(5):
        if not cc.running(a.container, server):
            print("The class container stopped: see", log.name)
            cc.stop(a.container, cls["code"], sync=False)
            return 1
    print(f"Server ready on this computer: http://localhost:{a.port}/?token={cls['code']}")
    tunnel = None
    if not a.no_tunnel:
        tunnel, _ = start_tunnel(a.port, cls["code"], log, pump)
    print("Ctrl+C to stop.")
    try:
        cc.loop(a.container, cls["code"], server, log=print)
    except KeyboardInterrupt:
        pass
    for p in (tunnel, logs):
        if p is not None and p.poll() is None:
            p.terminate()
    cc.stop(a.container, cls["code"])
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--class", dest="klass", metavar="CODE", help="a class prepared by the teacher (classes.py)")
    ap.add_argument("--password", help="the class password, asked once by the site (with --class: the code)")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--no-tunnel", action="store_true", help="no public address")
    ap.add_argument("--no-warmup", action="store_true", help="do not prepare the beams")
    ap.add_argument("--preview", action="store_true",
                    help="the teacher tries a class as a student (classes.preview): a copy of the start page of its own, "
                         "so that a class open at the same time keeps its own; no tunnel, no warm-up")
    ap.add_argument("--preheat", nargs="*", default=[], metavar="PAGE",
                    help="pages (paths below twin/) for which Voila keeps kernels ready, their modules loaded, so "
                         "that they open faster (the page waits for the student in web_user.sign_in)")
    ap.add_argument("--container", metavar="ENGINE",
                    help="run the server of the class in a container (podman or docker: its path), class_container.py")
    ap.add_argument("--pool", type=int, default=2, help="kernels kept ready for each page of --preheat (default 2; "
                                                        "about 0.5 GB of memory each)")
    a = ap.parse_args()
    if a.container:
        return in_container(a)
    app_data = os.path.join(HERE, "container", "app_data")
    # who can reach the server: through the tunnel (or a preview), only this computer (the tunnel connects locally), so
    # that nobody on the same network reaches it directly; --no-tunnel (the local network) needs every interface
    ip = "0.0.0.0" if a.no_tunnel and not a.preview else "127.0.0.1"
    if a.preview:                                   # its own copy of the templates (the start page reads class.json)
        a.no_tunnel = a.no_warmup = True
        copy = os.path.join(run_root(), "class_preview", "app_data")
        for _ in range(10):                         # (Windows may hold a file of the previous copy a moment)
            shutil.rmtree(copy, ignore_errors=True)
            if not os.path.exists(copy):
                break
            time.sleep(1)
        shutil.copytree(app_data, copy, dirs_exist_ok=True)
        app_data = copy
    # the class: its pages for the start page (static/class.json, read by tree-lab.html), its code as the password
    class_json = os.path.join(app_data, "voila", "templates", "twin", "static", "class.json")
    if os.path.isfile(class_json):
        os.remove(class_json)                       # no class: the start page of the template
    cls = None
    if a.klass:
        import classes
        if os.environ.get("TWIN_CLASS_FILE") and re.fullmatch(r"[A-Za-z0-9]{4,16}", a.klass):
            # in the class container (class_container.py): the file of the class, copied in at start
            os.makedirs(classes.folder(), exist_ok=True)
            shutil.copy(os.environ["TWIN_CLASS_FILE"], os.path.join(classes.folder(), f"{a.klass}.json"))
        try:
            cls = classes.load(a.klass)
        except (OSError, ValueError):
            sys.exit(f"no class {a.klass!r} (python classes.py list)")
        with open(class_json, "w", encoding="utf-8") as f:
            json.dump(classes.student_view(cls), f, indent=1, ensure_ascii=False)
    import i18n                                     # the catalogs of the class page (i18n.js): static/i18n_<lang>.json
    for code in i18n.LANGS:
        if code != i18n.DEFAULT:
            with open(os.path.join(os.path.dirname(class_json), f"i18n_{code}.json"), "w", encoding="utf-8") as f:
                json.dump(i18n.entries(code, ["shell", "common"]), f, ensure_ascii=False)
        a.password = a.password or cls["code"]
        print(f"Class {cls['code']}: {cls['title']} ({cls['identity']}, {len(cls['pages'])} page(s))")
    if not a.password:
        sys.exit("--password or --class is needed")

    env = dict(os.environ, TWIN_WEB="1", TWIN_CLASS=cls["code"] if cls else "", PYTHONIOENCODING="utf-8", TWIN_HEAVY_SLOTS=os.environ.get("TWIN_HEAVY_SLOTS", "2"),
               JUPYTER_PATH=app_data,
               PYTHONPATH=os.pathsep.join([os.path.join(HERE, "container")] +
                                          ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else [])))
    # the beams of the pages are prepared while the server starts, not before (they are kept on disk after the first
    # time: the link is ready in seconds; a student who counts before the end only waits for what is not ready yet)
    warm = None
    if not a.no_warmup:
        print("Preparing the beams in the background (seconds if done before; minutes the very first time)...")
        warm = subprocess.Popen([sys.executable, os.path.join(HERE, "container", "web_warmup.py")], env=env,
                                stdout=open(os.path.join(run_root(), "web_warmup.log"), "w", encoding="utf-8"),
                                stderr=subprocess.STDOUT)
    extra = []
    if a.preheat:
        # pre-heated kernels for the pages of the class only (none for the others): a configuration file, read by
        # Voila from the folder given; pools named by the path of the page with "/" (container/voila_launch.py)
        pools = {"default": {"pool_size": 0}}
        for page in a.preheat:
            page = page.replace("\\", "/").strip("/")
            if not os.path.isfile(os.path.join(HERE, page)):
                sys.exit(f"--preheat: no page {page}")
            pools[page] = {"pool_size": a.pool}
        cfg_dir = os.path.join(run_root(), "voila_config")
        os.makedirs(cfg_dir, exist_ok=True)
        with open(os.path.join(cfg_dir, "voila.json"), "w", encoding="utf-8") as f:
            json.dump({"VoilaConfiguration": {"preheat_kernel": True, "default_pool_size": 0},
                       "VoilaKernelManager": {"kernel_pools_config": pools}}, f, indent=1)
        extra = [f"--Voila.config_file_paths=['{cfg_dir.replace(os.sep, '/')}']"]
        print(f"Pre-heated kernels: {a.pool} for each of {len(a.preheat)} page(s)")
    voila = subprocess.Popen(
        [sys.executable, os.path.join(HERE, "container", "voila_launch.py"), "--no-browser", f"--Voila.ip={ip}", f"--port={a.port}", "--template=twin",
         f"--Voila.root_dir={HERE}", "--Voila.tornado_settings={'websocket_ping_interval': 30000}",
         "--MappingKernelManager.cull_idle_timeout=7200", "--MappingKernelManager.cull_interval=300",
         f"--token={a.password}", "--Voila.identity_provider_class=web_login.ClassPassword"] + extra,
        env=env, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
        errors="replace")
    log = open(os.path.join(run_root(), "web_class.log"), "a", encoding="utf-8")
    ready = threading.Event()

    def pump(proc, tag, pattern=None, found=None):
        for line in proc.stdout:
            log.write(f"{tag} {line}")
            log.flush()
            if "is running at" in line:
                ready.set()
            if pattern and found is not None and not found and re.search(pattern, line):
                found.append(re.search(pattern, line).group(0))

    threading.Thread(target=pump, args=(voila, "[voila]"), daemon=True).start()
    if not ready.wait(120):
        print("The server did not start: see", log.name)
        voila.terminate()
        return 1
    print(f"Server ready on this computer: http://localhost:{a.port}/?token={a.password}  (password: {a.password})")
    tunnel = None
    if not a.no_tunnel:
        tunnel, _ = start_tunnel(a.port, a.password, log, pump)
    print("Results of the class:", os.path.join(run_root(), "web_results"))
    print("Ctrl+C to stop.")
    try:
        while voila.poll() is None:
            time.sleep(2)
    except KeyboardInterrupt:
        pass
    if os.path.isfile(class_json):
        os.remove(class_json)
    for p in (tunnel, voila, warm):
        if p is not None and p.poll() is None:
            p.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
