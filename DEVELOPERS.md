# Developer setup: working on the twins and the app

*Created 2026-12-18.* For colleagues who change the code, the exercises or the app. Students and teachers who only
**use** the twins read [TUTORIAL.md](TUTORIAL.md) instead (the app, nothing to clone).

Two ways to get a working copy:

| | Path 1: native Windows (recommended on Windows) | Path 2: your clone inside the container (Linux, macOS) |
|---|---|---|
| What runs | everything on your computer: McStas, the app (local mode), NICOS | the published image, with your clone mounted in place of its copy of the twins |
| You install | Git, Miniforge, Visual Studio Build Tools, Node.js | Git, Podman (or Docker) |
| Time | about 1 h (mostly downloads) | about 30 min |
| Same as | the author's computer | the students' app and the CI |

Read the four rules below first: they cause almost every failed installation.

## Four rules (read this first)

1. **Clone outside OneDrive and outside any folder with spaces.** McStas and McStasScript fail on paths with spaces
   (`OneDrive - Danmarks Tekniske Universitet` has some), and OneDrive locks and duplicates files while git writes
   them (clones that stop half-way, "Permission denied", `index.lock` left behind). Use for example
   `C:\dev\access-digital-twins` or `C:\Users\<you>\code\access-digital-twins`. The results go to
   `C:\Users\<you>\McStas_runs\twin` (variable `TWIN_RUN_ROOT`), also outside OneDrive.
2. **One terminal, always the same.** The commands below are for **PowerShell** (Windows) or a bash terminal
   (Linux, macOS). Do not mix them with `cmd.exe` syntax: `%USERPROFILE%` only works in `cmd.exe`, PowerShell writes
   `$env:USERPROFILE` (or `~`).
3. **The conda environment is called `mcstas`.** The app (local mode), the NICOS launcher and the scripts look for
   that name. Do not rename it.
4. **Never commit secrets or personal data**: the repository is public. Results, accounts and students' work stay in
   `McStas_runs`, never in the clone.

## Access to the repository

Cloning needs no account (the repository is public). To **push**, ask the owner to add you as a collaborator on
https://github.com/aglaenze/access-digital-twins (Settings > Collaborators), accept the invitation (email or
https://github.com/notifications), then sign in once:

- easiest: GitHub CLI, `winget install GitHub.cli`, then `gh auth login` (GitHub.com, HTTPS, log in with a web
  browser). Git then uses that login;
- or: at the first `git push`, Git for Windows opens its own login window (Git Credential Manager): choose
  *Sign in with your browser*. Never type your GitHub password in the terminal: GitHub refuses passwords.

Without collaborator access: fork the repository on GitHub, clone your fork, and open pull requests.

## Path 1: native Windows

Windows 10 or 11, 64-bit, ~15 GB free on `C:`, 16 GB of memory or more (LoKI needs ~6 GB during a count).

### 1. Tools (once)

In **PowerShell** (no administrator rights needed for the first three; Visual Studio asks for them):
```powershell
winget install --id Git.Git -e
winget install --id CondaForge.Miniforge3 -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Microsoft.VisualStudio.2022.BuildTools -e --override "--passive --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```
(Without `winget`: the installers of https://git-scm.com/download/win, https://conda-forge.org/download/,
https://nodejs.org (LTS) and https://visualstudio.microsoft.com/visual-cpp-build-tools/, ticking **Desktop
development with C++**.) McStas compiles every instrument with this C compiler: without it, the first count fails
with `McStas compilation failed`.

**Close PowerShell and open a new one** (the new programs are only on the PATH of new terminals), then:
```powershell
conda init powershell
```
and once more close and reopen PowerShell. `git --version`, `conda --version` and `node --version` must all answer.
(If `conda` is not found: open **Miniforge Prompt** from the Start menu instead, and type there the same commands,
with `%USERPROFILE%` in place of `$env:USERPROFILE`.)

### 2. Clone and create the environment

```powershell
git config --global core.longpaths true
mkdir C:\dev -Force
git clone https://github.com/aglaenze/access-digital-twins.git C:\dev\access-digital-twins
cd C:\dev\access-digital-twins
conda env create -f container\environment-windows.yml
conda activate mcstas
```
The environment takes 10–20 min and ~5 GB. From now on, in every new terminal: `conda activate mcstas` and
`cd C:\dev\access-digital-twins`.

### 3. The instruments you need

Install **only the instruments you will work on**: each one is independent, and one can be added at any time later
with the same commands (nothing else to redo: the clone, the environment and the other instrument stay as they are).
Each instrument needs two things: its official McStas model (from ESS, public, no account needed; at the commit used
by the container) and the precomputed upstream part of its beamline (`fetch_fronts.py`, from the releases of the
repository). Run the commands in the clone, with the environment activated.

| Instrument | Technique | Download | Work on it if you change |
|---|---|---|---|
| ODIN | imaging | ~1.6 GB | `odin/`, its exercises and modules, the sample builder for ODIN |
| LoKI | SANS | ~0.1 GB | `loki/`, its exercises and modules, the sample builder for LoKI |

**ODIN**:
```powershell
git clone https://git.esss.dk/dmsc-instrumentmodels/odin.git $env:USERPROFILE\McStas_runs\odin_model
git -C $env:USERPROFILE\McStas_runs\odin_model checkout ea4fc94e7f961beb9a51564078c966db8db794f0
pip install --no-deps -e $env:USERPROFILE\McStas_runs\odin_model\instrpy -e $env:USERPROFILE\McStas_runs\odin_model\extra
python container\fetch_fronts.py --instrument odin
```

**LoKI**:
```powershell
git clone https://git.esss.dk/dmsc-instrumentmodels/LOKI.git $env:USERPROFILE\McStas_runs\LOKI
git -C $env:USERPROFILE\McStas_runs\LOKI checkout 00fc29c76df3087648b1f133c549e981ef3084c3
python container\fetch_fronts.py --instrument loki
```
(The LoKI model can be elsewhere: then set the variable `LOKI_REPO` to its folder. The ODIN model is found as an
installed Python package, wherever it is.)

**What works without an instrument.** The app, the catalogue and the pages of the other instrument work normally; the
missing instrument still shows in the catalogue, but its measurements fail until it is installed. Nothing breaks
when you add it later: run its block above, then its check below.

### 4. Check

Each instrument you installed:
```powershell
python container\smoke_test.py --instrument odin
python container\smoke_test.py --instrument loki
```
ODIN: 2–5 min (the first McStas compilation takes a minute); LoKI: ~10 min. Each must end with `ALL PASSED`. With
both instruments installed, `python container\smoke_test.py --no-nicos` tests the two at once.

### 5. The app, from your clone (local mode)

```powershell
cd app
npm install
npx electron .
```
`npm install` (once) downloads Electron into `app\node_modules\` (not in git). The app runs your code as it is, with
the `mcstas` environment (if it does not find it: set `$env:TWIN_PYTHON` to the full path of its `python.exe`,
e.g. `$env:USERPROFILE\miniforge3\envs\mcstas\python.exe`). Changes in the Python code or the pages are seen at the
next opening of an exercise; changes in `app\` need a restart of the app. Details: [app/README.md](app/README.md).

### 6. Optional

- **NICOS** (MSc and beamtime levels, `nicos\start_nicos.py`): [nicos/README.md](nicos/README.md) § 5, about
  30 min (its own conda environment `nicos`).
- **Live data** (Kafka, just-bin-it): `nicos/README.md`, "Live data".

## Path 2: your clone inside the container (Linux, macOS, or Windows with a working Podman)

The image has everything (McStas, the models, NICOS, the ESS software); you replace its copy of the twins by your
clone, so what you edit is what runs.

1. Install Podman (Linux: the package `podman` of your distribution; macOS: https://podman-desktop.io; Windows: see
   [TUTORIAL.md](TUTORIAL.md), "Podman on Windows") or Docker. On macOS and Windows, give its machine at least
   8 GB of memory.
2. Clone (outside any synced folder, no spaces) and start:
   ```bash
   git clone https://github.com/aglaenze/access-digital-twins.git ~/code/access-digital-twins
   cd ~/code/access-digital-twins
   podman pull ghcr.io/aglaenze/access-digital-twins:latest
   podman run -it --name twin-dev -p 8888:8888 -v twin-data:/data -v "$PWD":/home/mambauser/twin:Z --shm-size=1g ghcr.io/aglaenze/access-digital-twins:latest
   ```
   (`:Z` is for SELinux on Fedora and similar; harmless elsewhere. With Docker: `docker` instead of `podman`.)
3. Open the address `http://127.0.0.1:8888/lab?token=...` it prints. In a JupyterLab terminal:
   `python container/smoke_test.py` (must end with `ALL PASSED`).

Edit the files in your clone with your usual editor, commit and push from your computer (not from the container).
Next time: `podman start -ai twin-dev`. If you changed `container/` (environments, `Containerfile`), the image must be
rebuilt: push and let the CI do it, or `podman build -f container/Containerfile -t twin-local .` (about 1 h).

## Working on the repository

- **Language**: everything in the repository is in American English (code, comments, pages, READMEs, figures).
  The students read the app and the module pages in English, French, Danish or Italian (their choice, or the
  language a class fixes): the translations are catalogs next to the sources, `i18n/<lang>/<domain>.json`
  (`i18n.py`: the kernel translates the markdown and the questions whole; `i18n.js`: the browser translates the
  benches, buttons and labels). After changing texts: `python tools/i18n_extract.py` (the English keys, and what
  each language misses), translate the missing pieces as `i18n/TRANSLATING.md` says (`tools/i18n_merge.py`), and
  after a change of `i18n.js`, `python tools/i18n_sync.py`. A text not translated yet stays in English. The
  figures drawn as pictures (PNG) stay in English.
- **Generated files**: the pages of the modular experiments are built, do not edit them by hand: change the modules
  (`<instrument>/experiments/<name>/`), then `python modules.py build <instrument>/experiments/<name>`. The figures:
  `gen_figures.py`, `gen_intro_figures.py`. See [experiments/README.md](experiments/README.md).
- **Before pushing**: `python container/smoke_test.py --no-nicos` (path 1) and, if you changed modules,
  `python tools/check_alignment.py`.
- **After pushing**: GitHub Actions builds and tests the container image and the app at every push to `main`
  (tab *Actions* of the repository). A red cross means the students' image was not updated: look at its log.
- **Where things are**: [README.md](README.md) (layout), [INTEGRATION.md](INTEGRATION.md) (the ESS software),
  `odin/README.md`, `loki/README.md`, `nicos/README.md`, `container/README.md`, `app/README.md`.

## If something goes wrong

| What you see | Cause and fix |
|---|---|
| clone stops half-way, `Permission denied`, `index.lock` | the clone is in OneDrive: delete it, clone into `C:\dev` (rule 1) |
| `Filename too long` during the clone | `git config --global core.longpaths true`, delete the half clone, clone again |
| `git`, `conda`, `node` or `npm` "is not recognized" | open a **new** terminal after installing; for conda: `conda init powershell` or use Miniforge Prompt |
| `Authentication failed` / `Support for password authentication was removed` | `gh auth login` (see "Access to the repository"); you also need collaborator access to push |
| `remote: Permission to ... denied` | you are not a collaborator yet (or did not accept the invitation): fork, or ask the owner |
| `conda env create` stops with `LibMambaUnsatisfiableError` | old Miniforge: `conda update -n base conda`, then again |
| `McStas compilation failed` / `cl is not recognized` | Visual Studio Build Tools missing, or without *Desktop development with C++* |
| `No component named ...` / `mcrun is not recognized` | the environment is not activated: `conda activate mcstas` |
| McStas errors with a path containing spaces | the clone or `TWIN_RUN_ROOT` is in a folder with spaces (rule 1) |
| `upstream part missing` | `python container\fetch_fronts.py` (and `--instrument loki`) |
| the app says "No conda environment 'mcstas' found" | the environment has another name, or conda is installed elsewhere: set `TWIN_PYTHON` |
| `npm install` fails (network, proxy) | try again on another network (eduroam, home) |
| `conda init` prints "running scripts is disabled on this system" | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or use Miniforge Prompt |

Still stuck: open an issue (https://github.com/aglaenze/access-digital-twins/issues) with the command, the full error
message and the output of `python --version`, `conda list mcstas` and `git --version`.
