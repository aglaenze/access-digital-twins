# Container image of the digital twins

One Linux image with everything a student session needs: McStas 3.10.3 and NCrystal, the official McStas models of
ODIN and LoKI (ESS/DMSC, fixed commits), the twins of this repository, the ESS reduction software (essimaging, esssans,
scipp), sasmodels (the engine of SasView), JupyterLab and Voilà, NICOS with its window, Kafka and just-bin-it (live
data), and the NICOS window shown in the browser. Students do not run it by hand: the app (`../app/`, installers on
the release `app-latest`) starts it in Podman or Docker and shows the exercises; NICOS opens in the "control room".

## Why a container

The twin needs McStas with a C compiler and MPI, two Python environments (the twins use numpy 2, NICOS numpy < 2),
the official instrument model, NICOS from its sources and precomputed McStas results. Installing this on every
student computer is not realistic; the image is built once, from text files of this repository, with fixed versions,
and runs identically on a laptop, a DTU server, UCloud or ESS's VISA.

## Files

| File | Role |
|---|---|
| `Containerfile` | recipe of the image (base: `mambaorg/micromamba`, Debian, conda-forge packages) |
| `environment-mcstas.yml` | environment of the twins: same versions as on the development computer (Windows), with gcc and Open MPI instead of MSVC and MS-MPI |
| `environment-nicos.yml` | environment of NICOS (Python 3.12, numpy 1.26); NICOS's `requirements.txt` is installed on top |
| `start.sh` | entry point: `jupyter` (default), `voila`, `nicos`, `test`, or any command |
| `twin_app.py`, `twin_kernels.py` | the server side of the app (`../app/`): its API (catalogue, accounts, notebooks, NICOS, Submit), and Python kernels kept ready (faster pages) |
| `app_icon.*` | the icon of the app |
| `control_room_local.py`, `open_nicos.ipynb` | *Open NICOS* without the container (the app in local mode, twins installed by hand): the NICOS window as a window of the computer |
| `app_config/` | Jupyter settings of the app: no JupyterLab interface switcher, no file browser in the notebook view |
| `control_room.sh`, `control_room.py`, `open_nicos.ipynb` | the "desktop" behind *Open NICOS*: NICOS of the instrument of the exercise (asked by the page `open_nicos.ipynb`; otherwise a choice of the instrument), the NICOS window alone, full screen and logged in |
| `desktop_test.sh` | GitHub Actions: the control room (choice of the instrument, then the NICOS window; screenshots kept as an artifact of the run); the app itself is tested by `../app/ci_selftest.sh` |
| `fetch_fronts.py` | downloads the precomputed McStas upstream parts (release `fronts-v1`) into `$TWIN_RUN_ROOT/odin/front/` |
| `versions.py`, `UPDATES.md` | the fixed versions and the latest published; the weekly test with the latest (`../.github/workflows/latest.yml`) and how to raise them |
| `smoke_test.py` | test run after each build: tools, a measurement with the virtual ODIN compared with NCrystal, NICOS services and a measurement recorded through NICOS (`nexusfile_open`, as at ESS) |
| `kubernetes.yaml` | the online version for a class on a Kubernetes cluster (tested on UCloud's Kubernetes platform, 2026-11-17): volume, the `web` entry point, service, and the public address (Ingress; on UCloud, a public link of the same name) |
| `nicos_spawner.py`, `nicos_desk.sh`, `nicos_pods_test.py` | NICOS for every student of an online class: a pod per student, relayed under the class address (section below) |
| `../class_container.py`, `class_container_test.py` | a class opened by the app runs in a container on the teacher's computer, and NICOS for one or two of its students (section below; test: `../.github/workflows/class-container.yml`) |
| `class_results.py` | the results of a class served by the cluster: copies `web_results/` from the server (kubectl) and makes the table (`../web_results.py`) |
| `../.github/workflows/container.yml` | GitHub Actions: build, test, publish to `ghcr.io/aglaenze/access-digital-twins` |

## NICOS for every student of an online class (2026-11-30)

The online version of a class (`start.sh web`, on Kubernetes with `kubernetes.yaml`) gives each student the real NICOS
of ESS, from the address of the class only (nothing to install):

* **`nicos_spawner.py`** (routes of the class server, behind the class password): when a student opens NICOS (link
  *Open NICOS* of the free beamtime, a tab of the class page), the class server creates **a pod of their own**
  (`nicos-<student>`) from the same image, on the same node and with the same volume, through the Kubernetes API (its
  service account `twin-web` and the role `twin-nicos-pods` of `kubernetes.yaml`); it relays the page and the screen of
  the pod (noVNC: HTTP and websocket) under `…/twin-class/nicos/<student>/`. A pod unused for `NICOS_IDLE_MIN` minutes
  is deleted (its files stay); all of them go with the class server (owner references).
* **`nicos_desk.sh`** (`start.sh nicos-desk`, in the pod of a student): a virtual screen (TigerVNC), the NICOS window
  of the instrument with the data chain of ESS (`control_room.sh`, `--ess`), noVNC on port 6080. NICOS, its Kafka and
  its twin server keep their own files in `<volume>/nicos-pods/<student>`; the data of the proposals, the user office,
  the class and the McStas parts are the shared ones, so the files measured in NICOS are read by the pages.
* **Memory**: `NICOS_MEM_REQUEST` / `NICOS_MEM_LIMIT` (2 / 5 GiB per student by default); a worker of 32 vCPU (96 GB)
  holds the class server and some 20–40 students.
* **Test**: `.github/workflows/nicos-pods.yml` (a kind cluster on the runner, after each image): two students, two
  pods, the page and the screen of each through the class address (`nicos_pods_test.py`), a picture of the screen.
* **Limits**: the volume is ReadWriteOnce (one worker node); with several nodes, a ReadWriteMany volume is needed. Two
  students computing the same new McStas configuration at once write the same cache (not yet locked).

## A class on the teacher's computer, in a container (2026-12-02)

*Open the class* in the app (`classes.open_class`) runs `web_class.py --class <code> --container <engine>`: the server
of the class runs in a container (`../class_container.py`), so that a student who found a flaw of the server would
reach only that container, not the teacher's files.

* **The class container** `twin-class-<code>`: the image of the twins, the volume `twin-data` at `/data`, nothing of
  the computer mounted. At start, the code of the repository (the pages built for the class are there; not `work/`,
  `.git`, builds) and the file of the class are copied in; it runs `web_class.py --class <code> --no-tunnel` on port
  7860, published on `127.0.0.1` only (the tunnel of the teacher's computer connects there; every interface for a
  class on the local network). The first time: the image (several GB) and the upstream parts are downloaded.
* **The follow-up** (Live, Excel, calls for help): every 10 s, the files of the students of the class (logbooks,
  submissions, measurement logs) are copied out into `TWIN_RUN_ROOT` of the computer (`export_tar` in the container,
  each file checked on the way out: plain files at known places, `ALLOWED`); clearing a call for help is done in the
  container too. Closing the class makes a last copy, then removes its containers and its network.
* **NICOS for one or two students** (`NICOS_LOCAL_MAX`, default 2; about 1.6 GB each): no cluster here, so the class
  server (`nicos_spawner.py`, host backend) writes a request in `/tmp/desks` of its container; the teacher's computer
  reads it (`exec`), starts a container `twin-desk-<code>-<n>` (`start.sh nicos-desk`) on the network of the class with
  the same volume, and writes its state back; the screen is relayed under the class address as on Kubernetes. A third
  student is told there is no room. Each NICOS needs its own container: its services use fixed ports.
* **No container engine** (no Podman or Docker running): the class is not opened; the app says how to install Podman
  Desktop, and offers *Open without the container (less safe)* after a confirmation (refused for a class whose
  students write code, `classes.code3_in_class`). `classes.runs_in_container()` tells whether the open class is
  isolated.
* **Memory**: on Windows and macOS, Podman runs in a virtual machine of 2 GB by default: raise it for a class
  (`podman machine stop; podman machine set --memory 12288; podman machine start`, or in Podman Desktop).
* **Test**: `.github/workflows/class-container.yml` (Docker on the runner, after each image): the class opens in a
  container that sees only its volume, a student's files come out and show in Live, a call for help is cleared, two
  students get NICOS (page and screen through the class address), a third gets "full", closing removes everything.
  Podman is not tested there (`podman cp -` and the network work the same way).

## Precomputed McStas upstream parts

The upstream part of each chopper mode of ODIN (ESS source → guides → choppers → guide exit, MCPL file) takes minutes
to an hour to compute and weighs up to 0.7 GB: too big for git, too slow to compute at each start; the same holds for
the upstream part of LoKI (source → benders → choppers → collimation → sample aperture, 3 m collimation: 56 MB, ~15 min
on 8 cores). They are attached to the GitHub release `fronts-v1` (one `.tar` per upstream part: `front_<mode>.tar` for
ODIN, `loki_front_<configuration>.tar` for LoKI, ~1.6 GB in total, with SHA-256 checksums) and downloaded by
`fetch_fronts.py` on the first start of a container into `/data/twin/odin/front/` and `/data/twin/loki/front/` (a
volume: kept between containers). The repository is public: no token is needed. To compute them yourself instead:
`odin_mcstas.front(...)` (see `../odin/README.md` § 2), `loki_mcstas.front(...)`.

## Use

```
docker run --rm -p 8888:8888 -v twin-data:/data ghcr.io/aglaenze/access-digital-twins
```
then open the address printed by the server (JupyterLab, for teachers); students use the app, which starts the
container itself and talks to this server. **The NICOS window**: the button *Open NICOS*
(address `/desktop/`) opens the control room in a browser tab (TigerVNC + noVNC through the port of the server,
`jupyter-remote-desktop-proxy`, with `control_room.sh` instead of a Linux desktop): the choice of the instrument, then
NICOS and its window, full screen and logged in (`student`), as in the control room of the instrument. Teachers:
JupyterLab with all the files is still at `/lab`. Other entry points: `... access-digital-twins voila` (student page,
port 8866), `... nicos` (NICOS services of ODIN, port 1301; another instrument: `-e TWIN_INSTRUMENT=...`), `... test`.
Results and NICOS data (`/data/twin/data/<instrument>/<proposal>/raw/`) are in the volume (`/data/twin`).
Live data as at ESS (Kafka broker + just-bin-it, ODIN): `-e TWIN_LIVE=1` with the entry point `nicos`
(`../nicos/README.md`, "Live data").
The ESS file-writer (kafka-to-nexus, Intel/AMD image only): `-e TWIN_FILEWRITER=1` (entry point `nicos`, or the
control room of the app): NICOS then has the files of each `nexusfile_open` block written by it, next to the twin's
own (`../filewriter/README.md`).
The live data reduction of ESS (esslivedata, both images): `-e TWIN_LIVEDATA=1`: its backend services and its
dashboard (port 5009) next to NICOS (`../livedata/README.md`).
The EPICS layer: `-e TWIN_EPICS=1`: every device as an EPICS PV (soft IOC) relayed to Kafka by the ESS forwarder, as
at ESS (`../epics/README.md`).
The image contains the ODIN and LoKI twins (official models at fixed commits, `~/odin_model` and `~/loki_model`). A
LoKI measurement needs about 6 GB of memory (downstream McStas part and its 440 MB of scattered neutrons, computed on
the first measurement of each sample, ~2 min): give Docker enough memory.

The image is built by GitHub Actions on every push to `main` (about 30–60 min the first time, faster afterward
thanks to the build cache); the run, its logs and the smoke test are in the "Actions" tab of the repository.

## On a laptop, as an app

The app (`../app/README.md`): an installer per system on the release
https://github.com/aglaenze/access-digital-twins/releases/tag/app-latest. It needs Podman (free; Podman Desktop on
Windows and macOS) or Docker; it pulls this image the first time (several GB, once), starts the container
`ess-twins-app` (localhost only, random token, volume `twin-data`) while the student signs in, and stops it when the
app is closed. Tested by GitHub Actions in container mode (`../app/ci_selftest.sh`). Limits of a laptop: the first
measurement of a new sample or configuration runs McStas (minutes on 4 cores), and the work reaches the teacher only
through *Submit* (a file to send).

## Fixed versions and updates

Every program has a fixed version (`environment-*.yml`, `ARG` lines of the `Containerfile`). `versions.py` lists them
with the latest published; `.github/workflows/latest.yml` tests the image with the latest versions every week; how to
raise them: `UPDATES.md`.

## Still to do

- JupyterHub (one container per student, accounts) for a course; where to run it (DTU server, UCloud, VISA).
- Check the ARM image on a real Apple Silicon Mac (tested on GitHub's ARM machines only).
