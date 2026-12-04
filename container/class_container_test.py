"""Test of a class opened in a container on a computer without a Kubernetes cluster (class_container.py), as the app
opens it (classes.open_class): GitHub Actions, .github/workflows/class-container.yml, with Docker and the image just
published.

    TWIN_RUN_ROOT=/tmp/host TWIN_ENGINE=docker TWIN_IMAGE=<image> python container/class_container_test.py

Checks:
  1. the class opens in a container, which sees no folder of this computer (only its volume), and its start page
     answers on 127.0.0.1;
  2. the files of a student written in the container come out to TWIN_RUN_ROOT of this computer, and classes.live
     shows the student;
  3. a call for help cleared by the teacher is cleared in the container;
  4. NICOS for two students: each gets a desk container, ready within the time limit, its noVNC page and its screen
     (the banner of the VNC protocol) come through the class address; a third student gets "full";
  5. closing the class removes its containers and its network.
Exit code 0 if all pass.
"""
import asyncio
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import classes                         # noqa: E402
import class_container as cc           # noqa: E402

FAIL = []
PORT = 7860


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what, flush=True)
    if not ok:
        FAIL.append(what)


def engine(*args, input=None):
    r = subprocess.run([ENGINE, *args], capture_output=True, input=input, timeout=300)
    return r.returncode, r.stdout.decode(errors="replace").strip()


def get(path, token, timeout=60):
    url = f"http://127.0.0.1:{PORT}{path}{'&' if '?' in path else '?'}token={token}"
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


async def banner(student, token):
    import websockets
    url = f"ws://127.0.0.1:{PORT}/twin-class/nicos/{student}/websockify?token={token}"
    async with websockets.connect(url, subprotocols=["binary"], max_size=None, open_timeout=30) as ws:
        msg = await asyncio.wait_for(ws.recv(), 30)
        return msg if isinstance(msg, bytes) else msg.encode()


def main():
    global ENGINE
    ENGINE, why = cc.find_engine()
    check(ENGINE is not None, f"a container engine runs ({ENGINE or why})")
    if not ENGINE:
        sys.exit(1)
    page = next(p["id"] for p in classes.offer() if p["level"] == "free" and p["instrument"] == "odin")
    c = classes.new("CI class in a container", [page], identity="anonymous", settings=dict(power_mw=2))
    code = c["code"]
    st = classes.open_class(code, tunnel=False, port=PORT)
    check(bool(st.get("container")) and st.get("isolated"), f"the class {code} opens in a container ({st.get('container')})")
    server = cc.names(code)["server"]
    t0, up = time.time(), False
    while time.time() - t0 < 45 * 60:          # the first start downloads the upstream parts and prepares the beams
        try:
            up = get("/", code, timeout=10)[0] == 200
            if up:
                break
        except (urllib.error.URLError, OSError):
            pass
        if classes.open_status() is None:
            break
        time.sleep(10)
    check(up, f"the start page of the class answers on 127.0.0.1:{PORT} ({time.time() - t0:.0f} s)")
    if not up:
        print(open(os.path.join(classes.run_root(), "web_class_app.log"), encoding="utf-8").read()[-3000:])
        classes.close_class()
        sys.exit(1)
    rc, mounts = engine("inspect", "-f", "{{json .Mounts}}", server)
    mounts = json.loads(mounts or "[]")
    check(all(m.get("Type") == "volume" for m in mounts) and len(mounts) == 1,
          f"the class container sees only its volume ({[(m.get('Type'), m.get('Destination')) for m in mounts]})")
    rc, ports = engine("port", server)
    # opened without a tunnel (no cloudflared here): a class for the local network, published on every interface
    # (class_container.start); with a tunnel, on 127.0.0.1 only
    check(f":{PORT}" in ports and "7860/tcp" in ports, f"its port is published, as for a class on the local network ({ports})")
    rc, out = engine("exec", server, "sh", "-c", "ls /home/mambauser/twin/work 2>/dev/null | wc -l")
    check(out.strip() == "0", "the notebooks of the accounts of this computer (work/) are not copied in")

    # 2. the files of a student come out
    student = "anon_ci00000001"
    web = json.dumps({"class": code, "seen": time.strftime("%Y-%m-%dT%H:%M:%S"),
                      "help": {"since": time.strftime("%Y-%m-%dT%H:%M:%S"), "page": page}})
    engine("exec", "-i", server, "sh", "-c", f"mkdir -p /data/twin/progress/{student} && "
           f"cat > /data/twin/progress/{student}/web.json", input=web.encode())
    host = os.path.join(classes.run_root(), "progress", student, "web.json")
    for _ in range(30):
        if os.path.isfile(host):
            break
        time.sleep(2)
    check(os.path.isfile(host), "the files of a student come out of the container (progress/)")
    rows = classes.live(code)
    check(any(r["student"] == student for r in rows), f"Live shows the student ({len(rows)} row(s))")

    # 3. a call for help cleared in the container
    classes.clear_help(code, student)
    rc, out = engine("exec", server, "cat", f"/data/twin/progress/{student}/web.json")
    check(rc == 0 and "help" not in json.loads(out or "{}"), "a call for help cleared by the teacher is cleared in the container")

    # 4. NICOS for two students, the third is told there is no room
    students = ["anon_ci00000002", "anon_ci00000003"]
    for s in students:
        stn = json.loads(get(f"/twin-class/nicos/{s}/start?instrument=odin", code)[1])
        check(stn.get("state") in ("starting", "ready"), f"{s}: NICOS asked through the class address ({stn})")
    ready, t0 = {}, time.time()
    while time.time() - t0 < 900 and len(ready) < len(students):
        for s in students:
            if s not in ready and json.loads(get(f"/twin-class/nicos/{s}/status", code)[1]).get("state") == "ready":
                ready[s] = time.time() - t0
                print(f"  {s} ready after {ready[s]:.0f} s", flush=True)
        time.sleep(5)
    for s in students:
        check(s in ready, f"{s}: its NICOS (a desk container) is ready")
    for s in ready:
        rc_, page_ = get(f"/twin-class/nicos/{s}/vnc_lite.html", code)
        check(rc_ == 200 and b"noVNC" in page_, f"{s}: the page of noVNC comes through the class address")
        try:
            b = asyncio.run(banner(s, code))
            check(b.startswith(b"RFB "), f"{s}: the screen of NICOS comes through the class address ({b[:12]!r})")
        except Exception as e:                   # noqa: BLE001
            check(False, f"{s}: the screen of NICOS comes through the class address ({type(e).__name__}: {e})")
    third = "anon_ci00000004"
    get(f"/twin-class/nicos/{third}/start?instrument=odin", code)
    state = None
    for _ in range(20):
        state = json.loads(get(f"/twin-class/nicos/{third}/status", code)[1])
        if state.get("state") == "full":
            break
        time.sleep(2)
    check(state.get("state") == "full", f"a third student is told there is no room ({state})")
    if os.environ.get("CI_SCREENSHOT") and ready:      # a picture of the screen of the first student, kept by the run
        desk = cc.names(code)["desk"] + "1"
        time.sleep(60)
        engine("exec", desk, "sh", "-c", "DISPLAY=:1 scrot /tmp/nicos_screen.png")
        engine("cp", f"{desk}:/tmp/nicos_screen.png", os.environ["CI_SCREENSHOT"])

    # 5. closed: no container, no network
    classes.close_class()
    rc, out = engine("ps", "-aq", "--filter", f"label=twin-class={code}")
    check(out == "", "closing the class removes its containers")
    rc, out = engine("network", "ls", "-q", "--filter", f"name={cc.names(code)['network']}")
    check(out == "", "and its network")
    print(f"{len(FAIL)} failure(s)")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
