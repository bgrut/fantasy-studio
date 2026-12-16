# Installing Fantasy Studio

This guide gets Fantasy Studio running on **Windows 10/11** end-to-end. macOS and Linux are untested for V1; community contributions welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

> **Just want to use it?** Download **FantasyStudio-Setup.exe** from the
> [latest release](https://github.com/bgrut/fantasy-studio/releases/latest), run it,
> and open Fantasy Studio: its first start installs everything (its own Python,
> the engine, the 3D library and Ollama) with a progress bar. Nothing below is needed.
> This guide is for running from source.

> **TL;DR — desktop app in 3 steps:** install the [prerequisites](#prerequisites)
> (Python, Node, Ollama; Blender + GPU only needed for video), clone, then run
> `desktop\launch.ps1` — it starts the backend, the UI, and opens the native
> **Fantasy Studio** window. Full walkthrough: [Running the desktop app](#running-the-desktop-app).

> **No GPU? You can still play.** 🕹️ **Game mode** (build playable games from
> prompts) runs entirely on CPU + integrated graphics — Ollama extraction, asset
> library, physics, everything. A CUDA GPU is only needed to *generate brand-new
> characters/props* and for 🎬 Video renders.

> **Pre-launch note:** Fantasy Studio is a single monorepo with `backend/` (Python/FastAPI) and `frontend/` (React/Vite) subdirectories. One clone, one install path. (Pre-V0.1.1 the project was split across three sibling repos — that's now collapsed.)

---

## System requirements

What you need depends on what you want to do. Building and playing games needs far less than generating brand-new characters or rendering video.

### Game mode (build and play games from a sentence)
- **OS**: Windows 10 (build 19041+) or Windows 11
- **CPU**: 6-core, 2.5 GHz+ (Intel i5-10400 / Ryzen 5 3600 class)
- **RAM**: 16 GB
- **GPU**: none required. Integrated graphics play the games; a graphics card makes worlds smoother.
- **Disk**: about 20 GB free (engine 1 GB, 3D library 3.2 GB, Ollama and its model about 10 GB, room for the downloads)
- **Network**: for the first-run downloads only; after that it works offline

### New characters and Video mode
- **GPU**: NVIDIA with 8 GB+ VRAM (RTX 3060 12 GB or better recommended). Needed only the first time a character the library has never had is generated, and for Blender video renders.
- **RAM**: 32 GB recommended
- **Disk**: 30 GB+ free (Blender 3 GB, generation models and caches up to 20 GB), NVMe SSD recommended
- **Blender 5.1+**: only for Video mode

---

## Prerequisites

These are for running from source. Ollama, Python, Node and Git are needed for Game mode; Blender is needed only for Video mode, and the Sketchfab key is optional. Verification commands run in PowerShell.

### 1. Blender 5.1 or later (Video mode only)

- Download: <https://www.blender.org/download/>
- Verify:
  ```powershell
  & "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" --version
  ```
  Should print `Blender 5.1.0` or higher.

Fantasy Studio shells out to `blender.exe -b` for every render, so any LTS install in `C:\Program Files\Blender Foundation\` is auto-detected.

### 2. Ollama (local LLM runtime)

- Download: <https://ollama.com/download/windows>
- After install, Ollama runs as a Windows service on `localhost:11434`.
- Verify:
  ```powershell
  ollama --version
  curl http://localhost:11434
  ```
  The curl call should return `Ollama is running`.

### 3. Sketchfab API key (optional but recommended)

Fantasy Studio uses Sketchfab as a fallback asset source when the curated library doesn't have what you need. Sketchfab requires a free API key.

1. Sign up at <https://sketchfab.com> (free account)
2. Go to **Settings → Password & API**
3. Copy your API token
4. Create a `.env` file in `backend/` with:
   ```env
   SKETCHFAB_API_TOKEN=your-token-here
   ```
   No quotes, no spaces around the `=`. Just the token.

If you skip this step, asset fetching will only use Objaverse and your local curated library. This works but limits the asset variety available for prompts not covered by your library — `[SKETCHFAB] skipped (no SKETCHFAB_API_TOKEN)` will appear in the log when a prompt would otherwise have hit Sketchfab.

> **Note**: pre-V1.0 the backend may require you to set `SKETCHFAB_API_TOKEN` as a Windows environment variable instead of via `.env`. If your `.env` token isn't picked up, set it manually:
> ```powershell
> [Environment]::SetEnvironmentVariable("SKETCHFAB_API_TOKEN", "your-token", "User")
> ```
> then restart your terminal. V1.0 ships with `.env` auto-loading.

### 4. Python 3.11+

- Download: <https://www.python.org/downloads/windows/>
- During install, **check "Add Python to PATH"**.
- Verify:
  ```powershell
  python --version
  ```
  Should print `Python 3.11.x` or higher.

### 5. Node.js 20+

- Download (LTS): <https://nodejs.org/en/download>
- Verify:
  ```powershell
  node --version
  npm --version
  ```
  Node should be `v20.x` or higher.

### 6. Git

- Download: <https://git-scm.com/download/win>
- Verify:
  ```powershell
  git --version
  ```

---

## Step-by-step Windows install

Open PowerShell. We'll work in `C:\Users\<you>\Desktop\FantasyAI\` — feel free to substitute another path.

### 0. Windows: Enable PowerShell scripts (one-time setup)

Required before running `setup.ps1`, `launch.ps1`, or any Python venv `Activate.ps1`.

Open PowerShell **as Administrator** and run:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Confirm with `Y`. This is a Windows default-restrictive setting; setting it once for `CurrentUser` is the standard fix and doesn't lower system-wide security.

### 1. Clone the monorepo

```powershell
mkdir C:\Users\$env:USERNAME\Desktop\FantasyAI
cd C:\Users\$env:USERNAME\Desktop\FantasyAI

$env:GIT_LFS_SKIP_SMUDGE = "1"
git clone https://github.com/bgrut/fantasy-studio
cd fantasy-studio
python backend/tools/fetch_assets.py     # the 3D model library (~0.9 GB), from the release asset pack
```

The 3D models are published as a release asset pack instead of being pulled from Git LFS, so a clone
leaves them as small pointer files until `fetch_assets.py` fills them in (it checks each file's
sha256). A model added after the pack was made is listed with the one `git lfs pull --include=...`
command that fetches just that file.

The repo has two subdirectories: `backend/` (Python API + render pipeline) and `frontend/` (React/Vite UI).

### 2. One-command setup

```powershell
.\setup.ps1
```

This script:

- Verifies Python 3.11+ and Node 20+ are on PATH
- Checks Ollama reachability (warns and continues if not running)
- Creates `backend/venv` and installs `backend/requirements.txt`
- Runs `npm install` in `frontend/`
- Scaffolds `backend/.env` and `frontend/.env.local` from their respective `.env.example` files (idempotent — won't overwrite existing files)

Total time: 2–4 minutes depending on network. Re-run anytime; passing `-ForceVenvRecreate` rebuilds the Python venv from scratch.

### 3. Pull the LLM model

```powershell
ollama pull gemma3:12b
```

Downloads ~7 GB. First-time only.

### 4. (Optional) Add your tokens

If you have a Sketchfab API token (recommended — see [Sketchfab API key setup](#3-sketchfab-api-key-optional-but-recommended) above), edit `backend/.env`:

```
SKETCHFAB_API_TOKEN=your-token-here
```

Without it, fallback asset fetch only uses Objaverse + your local curated library.

### Manual setup (advanced)

Prefer to run each step yourself? `setup.ps1` is a thin orchestrator over these:

```powershell
# Backend
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
deactivate
cd ..

# Frontend
cd frontend
npm install
cd ..

# Env files (only if missing)
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env.local
```

---

## First launch (single command)

After installation completes, launch Fantasy Studio with one command from the **`fantasy-studio`** repo root:

```powershell
cd C:\Users\$env:USERNAME\Desktop\FantasyAI\fantasy-studio
.\launch.ps1
```

The launcher opens two PowerShell windows — one for the backend (FastAPI on `:8789`) and one for the frontend (Vite on `:3000`) — and starts them in sequence with a small delay so the backend binds its port before the frontend tries to connect. The launcher verifies the venv exists, the frontend `package.json` is present, and prints clear errors if either is missing.

You should see in the launcher's parent window:

```
Fantasy Studio launching...
  Backend dir:  C:\Users\<you>\Desktop\FantasyAI\fantasy-studio\backend
  Frontend dir: C:\Users\<you>\Desktop\FantasyAI\fantasy-studio\frontend
  Backend port: 8789
Two PowerShell windows opened.
  Backend:  http://localhost:8789  (and /api/health for liveness)
  Frontend: http://localhost:3000  (Vite is configured with strictPort=true)
```

Open <http://localhost:3000> in your browser. To stop, close both PowerShell windows.

If you have repos in non-default locations, override:
```powershell
.\launch.ps1 -BackendDir "D:\code\fantasy-studio\backend" -FrontendDir "D:\code\fantasy-studio\frontend" -BackendPort 8800
```

### Manual launch (advanced / debugging)

If you want manual control over each process — to attach a debugger, capture logs, or pin specific flags — run them in two terminals yourself:

**Terminal 1 — Backend** (in `fantasy-studio/backend`):
```powershell
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --port 8789 --reload
```

You should see `[LLM] Ollama reachable at http://localhost:11434 (model=gemma3:12b)` and `Uvicorn running on http://127.0.0.1:8789`.

**Terminal 2 — Frontend** (in `fantasy-studio/frontend`):
```powershell
npm run dev
```

You should see `Local: http://localhost:3000/`. Open it in your browser.

> macOS / Linux: a `launch.sh` equivalent is on the V1.1 backlog. For now, run the manual two-terminal flow above; substitute `source venv/bin/activate` for the `Activate.ps1` line.

---

## First render walkthrough

> *Screenshot: cast panel + prompt entry — `.github/assets/install-step1.png`*

1. In the prompt box, type: **`a polar bear in the arctic at sunset`**
2. The cast panel auto-populates with the matched hero (polar bear) and environment (arctic). You can swap either via "Change cast".
3. Pick a render tier (start with **Quick Preview** — fastest feedback).
4. Click **Generate**.
5. The pipeline log streams in real time. Watch for `[PIPELINE] +XXX.XXXs RENDER_COMPLETE` (typically 30–90 s for Quick Preview).
6. The MP4 plays in the preview pane. Download buttons surface MP4, GIF, PNG sequence, and the source `.blend`.

If the render aborts with `[HERO_VERIFY] ABORT`, the API surfaces the cause as a user-facing error. See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

---

## macOS / Linux note

V1 is **untested on macOS and Linux**. The pipeline is mostly cross-platform Python plus a Blender subprocess, so it should work — but Blender path detection, Windows-style path separators in some legacy code, and the Ollama service install differ. Community PRs to validate and fix these paths are very welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). If you get it running, please open an issue with your config so we can document it.

---

## Troubleshooting

Common errors and fixes are in **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)**. The top-three first-run issues:

1. **`Ollama not reachable`** → make sure the Ollama service is running (`ollama serve` or restart from system tray).
2. **`Blender executable not found`** → install in the default `C:\Program Files\Blender Foundation\` path or set `BLENDER_EXE` env var.
3. **`CUDA out of memory`** during render → drop to Quick Preview tier, or close other GPU-using apps.

---

## Verification

To confirm everything is wired up before your first render:

```powershell
# Backend reachable
curl http://127.0.0.1:8000/api/health
# Should return: {"ok":true, ...}

# Ollama reachable
curl http://localhost:11434
# Should return: Ollama is running

# Library populated
curl http://127.0.0.1:8000/api/library/browse?limit=1
# Should return: {"ok":true, "total":316, "hits":[...]}

# Blender callable (one-line dummy)
& "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" -b --python-expr "print('blender ok')"
# Should print: blender ok
```

A bundled `tools/healthcheck.py` script does not yet exist — it's on the post-launch list. For now run the four commands above.

---

## Next steps

- 📖 **[docs/USER_GUIDE.md](docs/USER_GUIDE.md)** — full how-to, prompt patterns, scene controls, refining a render
- 🎨 **[docs/GALLERY.md](docs/GALLERY.md)** — see what good output looks like
- 🧠 **[docs/PROMPTING.md](docs/PROMPTING.md)** — prompt engineering deep-dive
- 🏛️ **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** — how the pipeline works under the hood
- 💬 **Discord** — coming soon for launch

---

## Running the desktop app

Fantasy Studio ships as a native desktop window (Tauri 2) that wraps the studio
UI and manages the backend for you.

### Prerequisites (beyond the ones above)
- **Rust toolchain** (dev builds only): `winget install Rustlang.Rustup` then
  `rustup default stable`. Verify: `cargo --version`
- **WebView2** — preinstalled on Windows 11 / current Windows 10

### Run it
```powershell
cd fantasy-studio\desktop
npm install          # first time only (Tauri CLI)
..\desktop\launch.ps1
```
`launch.ps1` starts, in one terminal:
1. the FastAPI backend on `127.0.0.1:8789` (from `backend\venv`)
2. the Vite frontend on `localhost:3000`
3. the native **Fantasy Studio** window (first run compiles the Rust shell,
   ~5-10 min; instant afterward)

Closing the window shuts everything down. Installer builds (`.msi`/`.exe`, no
dev tools needed) are on the roadmap via `build_installer.ps1`.

### Choose your mode
The Studio opens with a **🎬 Video / 🕹️ Game** switch under the title:
- **Video** — cinematic Blender renders (the classic flow; GPU recommended)
- **Game** — type an idea, get a *playable* game embedded in the app in
  ~30-60s. **Every build is a different level** (world seed shown as
  `level #12345`; hit **New level** to reroll). No GPU needed.

---

## Deploying the games you make

Every game build is a **self-contained folder** — no server, no accounts, no
CDN (three.js MIT + Rapier Apache-2.0 are vendored inside):

- Builds from the app land in `backend\renders\game_jobs\job_<n>\dist\`
- CLI builds: `python scripts\export_game.py --prompt "..." --player-glb ... --out my_game`

**Ship it:**
- **Zip + send** — the `dist\` folder runs from any static file server
  (`python -m http.server` locally; browsers block `file://` module loads)
- **itch.io** — zip `dist\`, upload as an HTML5 game, done
- **Any static host** — GitHub Pages, Netlify, your own nginx
- **Desktop/console-grade**: pass `--godot` to also emit a **Godot 4 project**
  (`godot\` beside `dist\`) — open in the free Godot editor, press F5 to play,
  or use its export templates for Windows/macOS/Linux/mobile builds. Godot is
  MIT: no royalties, no strings.

Assets you generate are yours. CMU mocap requires one credit line (included in
`ATTRIBUTION.md`): "The motion data used in this product was obtained from
mocap.cs.cmu.edu."
