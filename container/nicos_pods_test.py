"""Test of NICOS for every student of an online class (container/nicos_spawner.py), on a Kubernetes cluster (GitHub
Actions: kind, .github/workflows/nicos-pods.yml): the class server is deployed with container/kubernetes.yaml and
reached through a port-forward; two students open NICOS through the address of the class only.

    python container/nicos_pods_test.py http://127.0.0.1:7860 <class password>

Checks, for each student: the pod is created (start), becomes ready (status) within the time limit, the page of
noVNC comes through the class address, and the screen too (the websocket answers with the banner of the VNC protocol,
"RFB 003.xxx"). The two students have two pods. Exit code 0 if all pass.
"""
import asyncio
import json
import sys
import time
import urllib.error
import urllib.request

BASE, TOKEN = sys.argv[1].rstrip("/"), sys.argv[2]
STUDENTS = ["anon_ci0000001", "anon_ci0000002"]
FAIL = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what, flush=True)
    if not ok:
        FAIL.append(what)


def get(path, timeout=60):
    url = f"{BASE}{path}{'&' if '?' in path else '?'}token={TOKEN}"
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


def state(student, action="status", instrument="odin"):
    _, body = get(f"/twin-class/nicos/{student}/{action}" + (f"?instrument={instrument}" if action == "start" else ""))
    return json.loads(body)


async def banner(student):
    import websockets
    url = BASE.replace("http", "ws", 1) + f"/twin-class/nicos/{student}/websockify?token={TOKEN}"
    async with websockets.connect(url, subprotocols=["binary"], max_size=None, open_timeout=30) as ws:
        msg = await asyncio.wait_for(ws.recv(), 30)
        return msg if isinstance(msg, bytes) else msg.encode()


def main():
    t0 = time.time()
    for s in STUDENTS:
        st = state(s, "start")
        check(st.get("state") in ("starting", "ready"), f"{s}: NICOS requested through the class address ({st})")
    ready = {}
    while time.time() - t0 < 900 and len(ready) < len(STUDENTS):
        for s in STUDENTS:
            if s not in ready and state(s).get("state") == "ready":
                ready[s] = time.time() - t0
                print(f"  {s} ready after {ready[s]:.0f} s", flush=True)
        time.sleep(5)
    for s in STUDENTS:
        check(s in ready, f"{s}: its NICOS pod is ready" + (f" ({ready[s]:.0f} s)" if s in ready else ""))
    for s in ready:
        code, page = get(f"/twin-class/nicos/{s}/vnc_lite.html")
        check(code == 200 and b"noVNC" in page, f"{s}: the page of noVNC comes through the class address")
        code, page = get(f"/twin-class/nicos/{s}/open?instrument=odin")
        check(code == 200 and b"loadingCover" in page, f"{s}: the page of the NICOS tab (loading screen, then noVNC)")
        try:
            b = asyncio.run(banner(s))
            check(b.startswith(b"RFB "), f"{s}: the screen of NICOS comes through the class address ({b[:12]!r})")
        except Exception as e:                   # noqa: BLE001
            check(False, f"{s}: the screen of NICOS comes through the class address ({type(e).__name__}: {e})")
    try:                                         # a student id that is not one is refused
        get("/twin-class/nicos/not-a-student!/status")
        check(False, "a bad student id is refused")
    except urllib.error.HTTPError as e:
        check(e.code in (400, 404), f"a bad student id is refused ({e.code})")
    print(f"{len(FAIL)} failure(s)")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
