"""NICOS for every student of an online class, from the address of the class only (decision of 2026-11-30).

The class server (start.sh web, one pod `twin-web` on the Kubernetes cluster) creates, for each student who opens NICOS,
a pod of their own from the same image (start.sh nicos-desk, container/nicos_desk.sh): the NICOS window of ESS on a
virtual screen, with the twin and the data chain of ESS, shown by noVNC on port 6080. The class server relays it under
the address of the class, so the student only ever uses the link of the class:

    GET  <base>/twin-class/nicos/<student>/open?instrument=odin      the page a tab of the class opens: starts the pod,
                                                                     the loading screen of the pages, then the screen
    GET  <base>/twin-class/nicos/<student>/start?instrument=odin     create the pod if needed -> {state, message}
    GET  <base>/twin-class/nicos/<student>/status                    {state: absent|starting|ready|failed|unavailable}
    GET  <base>/twin-class/nicos/<student>/<file>                    the page of noVNC (vnc_lite.html ...), relayed
    WS   <base>/twin-class/nicos/<student>/websockify                the screen (VNC over a websocket), relayed

<student> is the anonymous id of the student in the class (anon_<sid>, web_user.py); every address is behind the class
password, as the pages. The pod of a student is deleted when nobody has used it for NICOS_IDLE_MIN minutes, and all of
them when the class server stops (they are "owned" by its pod: Kubernetes deletes them with it).

Kubernetes is reached with the service account of the class pod (kubernetes.yaml: ServiceAccount twin-web, a Role to
create, read and delete pods in its namespace); no client library (plain HTTPS). The pods of the students:
  * the image, the node and the volume of the class pod (the volume of the class is ReadWriteOnce: on the same node),
  * requests/limits of memory NICOS_MEM_REQUEST / NICOS_MEM_LIMIT (about 1.6 GB measured for NICOS + the twin + the
    data chain of ESS in Nov. 2026; more with esslivedata),
  * ready when port 6080 answers (readiness probe).

Without a cluster, a class opened by the app runs in a container on the teacher's computer (class_container.py, since
2026-12-02): there, NICOS for ONE or TWO students at most (NICOS_LOCAL_MAX; about 1.6 GB of memory each). The class
server writes a request in TWIN_DESK_REQUESTS (/tmp/desks of its container: <student>.request = the instrument,
<student>.stop); the process of the teacher's computer that runs the class (web_class.py --container) starts a
container of its own for that student (start.sh nicos-desk) on the network of the class, and writes back
<student>.state.json (running + its host name, full, failed). The screen is relayed in the same way.
Anywhere else (the app itself, a class on the teacher's Python): "unavailable", with the reason.
"""
import asyncio
import json
import os
import re
import socket
import ssl
import threading
import time
import urllib.error
import urllib.request

SA = "/var/run/secrets/kubernetes.io/serviceaccount"
PORT = 6080
IDLE_MIN = float(os.environ.get("NICOS_IDLE_MIN", "45"))
MEM_REQUEST = os.environ.get("NICOS_MEM_REQUEST", "2Gi")
MEM_LIMIT = os.environ.get("NICOS_MEM_LIMIT", "5Gi")
CPU_REQUEST = os.environ.get("NICOS_CPU_REQUEST", "1")
STUDENT_RE = re.compile(r"^[A-Za-z0-9_]{1,40}$")
DESKS = os.environ.get("TWIN_DESK_REQUESTS", "")       # the host backend (class_container.py): its folder of requests
LAST = {}                       # student -> time of the last use (a page, a message of the screen)
OPEN_WS = {}                    # student -> number of screens open now
_LOCK = threading.Lock()


# --------------------------------------------------------------------------- Kubernetes (plain HTTPS)
def in_cluster():
    return os.path.isfile(os.path.join(SA, "token")) and bool(os.environ.get("KUBERNETES_SERVICE_HOST"))


def _api(method, path, body=None, timeout=20):
    host, port = os.environ["KUBERNETES_SERVICE_HOST"], os.environ.get("KUBERNETES_SERVICE_PORT", "443")
    with open(os.path.join(SA, "token"), encoding="utf-8") as f:
        token = f.read().strip()
    ctx = ssl.create_default_context(cafile=os.path.join(SA, "ca.crt"))
    req = urllib.request.Request(f"https://{host}:{port}{path}", method=method,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                                          "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def namespace():
    try:
        with open(os.path.join(SA, "namespace"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "default"


_SELF = {}


def _self_pod():
    """The pod of the class server (its image, node, volume, uid): read once (POD_NAME from the downward API, else the
    host name, which is the pod name)."""
    if not _SELF:
        name = os.environ.get("POD_NAME") or os.environ.get("HOSTNAME", "")
        code, pod = _api("GET", f"/api/v1/namespaces/{namespace()}/pods/{name}")
        if code != 200:
            raise RuntimeError(f"cannot read the pod of the class server ({code}): {pod.get('message', '')}")
        _SELF.update(pod)
    return _SELF


def pod_name(student):
    return "nicos-" + re.sub(r"[^a-z0-9-]", "-", student.lower())[:50].strip("-")


def manifest(student, instrument):
    """The pod of a student: the image, node and volume of the class pod, start.sh nicos-desk."""
    me = _self_pod()
    spec, meta = me["spec"], me["metadata"]
    main = spec["containers"][0]
    data = next((v for v in spec.get("volumes", []) if v.get("persistentVolumeClaim")), None)
    mount = next((m for m in main.get("volumeMounts", []) if data and m["name"] == data["name"]), None)
    pod = {
        "apiVersion": "v1", "kind": "Pod",
        "metadata": {"name": pod_name(student),
                     "labels": {"app": "twin-nicos", "class-server": meta["name"][:63]},
                     "annotations": {"twin/student": student, "twin/instrument": instrument},
                     "ownerReferences": [{"apiVersion": "v1", "kind": "Pod", "name": meta["name"], "uid": meta["uid"],
                                          "blockOwnerDeletion": False}]},
        "spec": {
            "nodeName": spec.get("nodeName"),             # the volume of the class (ReadWriteOnce): the same node
            "restartPolicy": "Never",
            "containers": [{
                "name": "nicos", "image": main["image"], "imagePullPolicy": main.get("imagePullPolicy", "IfNotPresent"),
                "args": ["nicos-desk"],
                "env": [{"name": "TWIN_STUDENT", "value": student}, {"name": "TWIN_INSTRUMENT", "value": instrument},
                        {"name": "TWIN_SHARED_ROOT", "value": "/data/twin"}],
                "ports": [{"containerPort": PORT, "name": "novnc"}],
                "readinessProbe": {"tcpSocket": {"port": PORT}, "periodSeconds": 3},
                "resources": {"requests": {"memory": MEM_REQUEST, "cpu": CPU_REQUEST},
                              "limits": {"memory": MEM_LIMIT}},
                "volumeMounts": [{"name": "data", "mountPath": mount["mountPath"] if mount else "/data"}]}],
            "volumes": [{"name": "data", "persistentVolumeClaim": data["persistentVolumeClaim"]}] if data else
                       [{"name": "data", "emptyDir": {}}],
        },
    }
    return pod


# --------------------------------------------------------------------------- the host backend (no cluster)
def on_host():
    return bool(DESKS) and not in_cluster()


def _desk_file(student, ext):
    return os.path.join(DESKS, f"{student}.{ext}")


def _host_status(student):
    try:
        with open(_desk_file(student, "state.json"), encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        return dict(state="starting" if os.path.exists(_desk_file(student, "request")) else "absent", message="")
    if st.get("state") == "running":
        try:
            with socket.create_connection((st["host"], PORT), timeout=2):
                return dict(state="ready", message="", ip=st["host"])
        except OSError:
            return dict(state="starting", message="NICOS is starting (about a minute)")
    return dict(state=st.get("state", "failed"), message=st.get("message", ""))


def _host_start(student, instrument):
    st = _host_status(student)
    if st["state"] in ("ready", "starting"):
        return st
    try:
        os.remove(_desk_file(student, "state.json"))  # (full or failed: asked again)
    except OSError:
        pass
    os.makedirs(DESKS, exist_ok=True)
    with open(_desk_file(student, "request"), "w", encoding="utf-8") as f:
        f.write(instrument)
    touch(student)
    return dict(state="starting", message="asked")


def _host_delete(student):
    os.makedirs(DESKS, exist_ok=True)
    with open(_desk_file(student, "stop"), "w", encoding="utf-8") as f:
        f.write("")


def status(student):
    """{state, message, ip}: absent, starting, ready, failed, full (host backend: no room), unavailable."""
    if on_host():
        return _host_status(student)
    if not in_cluster():
        return dict(state="unavailable", message=(
            "NICOS in a class needs its server in a container (Podman or Docker: the app opens classes so) or on a "
            "Kubernetes cluster (UCloud). This class runs directly on the teacher's computer."))
    code, pod = _api("GET", f"/api/v1/namespaces/{namespace()}/pods/{pod_name(student)}")
    if code == 404:
        return dict(state="absent", message="")
    if code != 200:
        return dict(state="failed", message=f"Kubernetes answered {code}: {pod.get('message', '')}")
    phase = pod.get("status", {}).get("phase", "")
    ready = any(c.get("type") == "Ready" and c.get("status") == "True" for c in pod.get("status", {}).get("conditions", []))
    if phase in ("Failed", "Succeeded"):
        return dict(state="failed", message=f"the NICOS of this student stopped ({phase})")
    if ready:
        return dict(state="ready", message="", ip=pod["status"].get("podIP"))
    waiting = [c.get("state", {}).get("waiting", {}).get("reason", "") for c in pod.get("status", {}).get("containerStatuses", [])]
    return dict(state="starting", message=", ".join(w for w in waiting if w) or phase)


def start(student, instrument):
    """Creates the pod of the student if it does not exist (or has stopped); returns status()."""
    if on_host():
        return _host_start(student, instrument)
    st = status(student)
    if st["state"] in ("ready", "starting", "unavailable"):
        return st
    if st["state"] == "failed":
        delete(student)
        time.sleep(2)
    code, out = _api("POST", f"/api/v1/namespaces/{namespace()}/pods", manifest(student, instrument))
    if code not in (200, 201, 409):
        return dict(state="failed", message=f"the pod could not be created ({code}): {out.get('message', '')}")
    touch(student)
    return dict(state="starting", message="created")


def delete(student):
    if on_host():
        return _host_delete(student)
    _api("DELETE", f"/api/v1/namespaces/{namespace()}/pods/{pod_name(student)}")


def touch(student):
    with _LOCK:
        LAST[student] = time.time()


def cull():
    """Deletes the pods of the students who have not used NICOS for IDLE_MIN minutes (no screen open)."""
    now = time.time()
    for student, t in list(LAST.items()):
        if OPEN_WS.get(student, 0) == 0 and now - t > IDLE_MIN * 60:
            delete(student)
            with _LOCK:
                LAST.pop(student, None)


# the page of a tab "NICOS" of the class page: the loading screen of the pages while the pod of the student starts,
# then the screen of NICOS (noVNC, vnc_lite.html: scaled to the tab, no toolbar)
OPEN_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>NICOS</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="@STATIC@catalogue.css">
<style>html, body { margin: 0; height: 100%; background: #0B0F14; } #cover { position: fixed; inset: 0; }
#err { display: none; position: fixed; left: 50%; bottom: 40px; transform: translateX(-50%); max-width: 560px;
  color: #F5B7B1; font: 14px/1.5 system-ui, sans-serif; text-align: center; }
iframe { position: fixed; inset: 0; width: 100%; height: 100%; border: 0; display: none; background: #1D2433; }</style>
</head><body><div id="cover"></div><p id="err"></p><iframe id="screen" title="NICOS"></iframe>
<script src="@STATIC@catalogue_view.js"></script>
<script>
(function () {
  var stop = window.CatalogueView.loadingCover(document.getElementById("cover"),
    { title: "@NAME@ · NICOS, your control room", instrument: "@INSTR@" });
  var err = document.getElementById("err"), fails = 0;
  function show() {
    stop(); document.getElementById("cover").remove();
    var f = document.getElementById("screen");
    f.src = "@ME@vnc_lite.html?autoconnect=1&resize=scale&reconnect=1&path=" + encodeURIComponent("@WS@");
    f.style.display = "block";
  }
  function poll(first) {
    fetch("@ME@" + (first ? "start?instrument=@INSTR@" : "status"), { cache: "no-store", credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .then(function (s) {
        if (s.state === "ready") return show();
        if (s.state === "unavailable" || s.state === "failed" || s.state === "full") {
          err.style.display = "block"; err.textContent = s.message || s.state;
          if (s.state !== "failed" || ++fails > 3) return;      // (a failed start is tried again 3 times)
        }
        setTimeout(function () { poll(s.state === "failed" || s.state === "absent"); }, 2000);
      })
      .catch(function () { setTimeout(function () { poll(false); }, 3000); });
  }
  poll(true);
})();
</script></body></html>"""


# --------------------------------------------------------------------------- the handlers of the class server
def handlers(server_url):
    """The routes of the class server (voila_launch.py), behind the class password."""
    from jupyter_server.base.handlers import JupyterHandler
    from jupyter_server.utils import url_path_join
    from tornado import httpclient, web, websocket, ioloop

    def check(student):
        if not STUDENT_RE.match(student or ""):
            raise web.HTTPError(400, "bad student")

    class Control(JupyterHandler):
        @web.authenticated
        async def get(self, student, action):
            check(student)
            loop = asyncio.get_running_loop()
            if action == "start":
                instr = self.get_argument("instrument", "odin")
                if instr not in ("odin", "loki"):
                    raise web.HTTPError(400, "bad instrument")
                st = await loop.run_in_executor(None, start, student, instr)
            else:
                st = await loop.run_in_executor(None, status, student)
            st.pop("ip", None)
            self.set_header("Content-Type", "application/json")
            self.set_header("Cache-Control", "no-store")
            self.finish(json.dumps(st))

    class Open(JupyterHandler):
        """The page opened in a tab of the class page: the loading screen of the pages (CatalogueView.loadingCover)
        while the pod starts (about a minute), then noVNC (vnc_lite.html), scaled to the tab."""
        @web.authenticated
        def get(self, student):
            check(student)
            instr = self.get_argument("instrument", "odin")
            if instr not in ("odin", "loki"):
                raise web.HTTPError(400, "bad instrument")
            base = self.base_url.rstrip("/") + "/"
            static = base + "voila/templates/twin/static/"
            me = f"{base}twin-class/nicos/{student}/"
            name = {"odin": "ODIN", "loki": "LoKI"}[instr]
            self.set_header("Cache-Control", "no-store")
            self.finish(OPEN_PAGE.replace("@STATIC@", static).replace("@ME@", me).replace("@INSTR@", instr)
                        .replace("@NAME@", name).replace("@WS@", me[1:] + "websockify"))

    class Screen(websocket.WebSocketHandler, JupyterHandler):
        """The websocket of noVNC, relayed both ways to the pod of the student."""
        async def get(self, student):
            if self.current_user is None:
                raise web.HTTPError(403)
            check(student)
            st = await asyncio.get_running_loop().run_in_executor(None, status, student)
            if st["state"] != "ready":
                raise web.HTTPError(503, "NICOS is not ready")
            self._student, self._url = student, f"ws://{st['ip']}:{PORT}/websockify"
            self._up = None
            await websocket.WebSocketHandler.get(self, student)

        def select_subprotocol(self, subprotocols):
            return "binary" if "binary" in subprotocols else (subprotocols[0] if subprotocols else None)

        async def open(self, student):
            OPEN_WS[student] = OPEN_WS.get(student, 0) + 1
            touch(student)
            try:
                self._up = await websocket.websocket_connect(self._url, subprotocols=["binary"],
                                                             max_message_size=64 << 20)
            except Exception:                    # noqa: BLE001
                self.close(1011, "the screen of NICOS does not answer")
                return
            ioloop.IOLoop.current().spawn_callback(self._pump)

        async def _pump(self):
            while True:
                msg = await self._up.read_message()
                if msg is None:
                    self.close()
                    return
                touch(self._student)
                try:
                    await self.write_message(msg, binary=isinstance(msg, bytes))
                except websocket.WebSocketClosedError:
                    return

        async def on_message(self, message):
            touch(self._student)
            if self._up is not None:
                await self._up.write_message(message, binary=isinstance(message, bytes))

        def on_close(self):
            OPEN_WS[self._student] = max(0, OPEN_WS.get(self._student, 1) - 1)
            if self._up is not None:
                self._up.close()

        def check_origin(self, origin):
            return True                          # (behind the class password; same host in practice)

    class Files(JupyterHandler):
        """The page of noVNC and its scripts, relayed from the pod of the student."""
        @web.authenticated
        async def get(self, student, path):
            check(student)
            st = await asyncio.get_running_loop().run_in_executor(None, status, student)
            if st["state"] != "ready":
                raise web.HTTPError(503, "NICOS is not ready")
            touch(student)
            try:
                r = await httpclient.AsyncHTTPClient().fetch(f"http://{st['ip']}:{PORT}/{path}", raise_error=False,
                                                             request_timeout=30)
            except Exception as e:               # noqa: BLE001
                raise web.HTTPError(502, str(e))
            self.set_status(r.code)
            for k in ("Content-Type", "Cache-Control", "Last-Modified"):
                if r.headers.get(k):
                    self.set_header(k, r.headers[k])
            self.finish(r.body or b"")

    if in_cluster() or on_host():                # the idle pods (desks) are deleted (every 5 min)
        ioloop.PeriodicCallback(lambda: threading.Thread(target=cull, daemon=True).start(), 300_000).start()
    base = url_path_join(server_url, r"/twin-class/nicos/(?P<student>[A-Za-z0-9_]+)")
    return [(base + r"/open", Open),
            (base + r"/(?P<action>start|status)", Control),
            (base + r"/websockify", Screen),
            (base + r"/(?P<path>.*)", Files)]
