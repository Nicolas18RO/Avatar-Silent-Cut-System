# SilentCut

SilentCut is a local Windows desktop application that removes silence from `.mp4` videos using FFmpeg. It analyzes the audio track, plans the segments to keep, and produces a new video without modifying the original file.

- **Repository:** <https://github.com/Nicolas18RO/Avatar-Silent-Cut-System>
- **Current version:** `0.1.0`
- **Status:** MVP implemented and tested. Hardware encoding is runtime-probed; AMD AMF is implemented but has not been physically validated on AMD hardware.

## Project overview

### The problem

Removing pauses and dead air from recorded video is repetitive manual work. SilentCut automates the process locally: no uploads, no cloud service, and no API keys.

### What it does

1. Accepts an `.mp4` file.
2. Validates that the file is readable and has an audio track.
3. Detects silence with FFmpeg `silencedetect`.
4. Converts silence intervals into keep intervals using the selected preset and margins.
5. Encodes the result with the best operational encoder available, or with `libx264`.
6. Writes `SilenCut_Avatar_<original-name>.mp4` and leaves the source untouched.

### Intended user

A single desktop user editing their own videos on Windows 10/11 x64. SilentCut does not have accounts, a backend, telemetry, or cloud storage.

### Project status

Implemented:

- PySide6 desktop UI with drag and drop.
- Silence detection, preset planning, progress, cancellation, and result view.
- NVENC, Intel QSV, and AMD AMF runtime detection with bounded hardware-to-CPU fallback.
- Configuration persistence and local error logs.
- Unit and integration test suite.
- PyInstaller build and Inno Setup installer scripts.

Known limits:

- FFmpeg and FFprobe binaries are **not** stored in this repository.
- Installer and bundle artifacts are generated locally and ignored by Git.
- AMD AMF and some GPU/driver combinations still require physical validation.
- No license file is currently present; see [License](#license).

## Features

- **MP4 input validation** for extension, existence, readability, and audio presence.
- **Silence presets:** Recommended, Aggressive, Conservative, and Custom.
- **Performance modes:** Maximum Performance and Balanced.
- **Automatic encoder selection:**
  1. Stream copy when the full file is kept.
  2. NVIDIA NVENC (`h264_nvenc`).
  3. Intel Quick Sync (`h264_qsv`).
  4. AMD AMF (`h264_amf`).
  5. CPU (`libx264`).
- **Real capability checks:** an encoder is used only after a small real encoding probe succeeds. Appearing in `ffmpeg -encoders` is not enough.
- **Bounded fallback:** a failed hardware encode marks that encoder unusable for the session, removes the partial temp file, and tries the next operational encoder. Cancellation is never retried.
- **Progress and cancellation** through a Qt worker thread and FFmpeg `-progress pipe:1`.
- **Output validation** with FFprobe before the temporary file is moved to its final path.
- **Persistent settings** in `%APPDATA%\SilentCut\config.json`, with defaults from `config/defaults.json`.
- **Local error logs** in `%APPDATA%\SilentCut\logs` when processing fails.
- **Windows integration:** prevent sleep during processing and warn before shutdown/restart.
- **Benchmark CLI** for comparing stream copy, NVENC, QSV, AMF, and CPU results.
- **Build pipeline** with resource validation before PyInstaller and an optional Inno Setup installer.

## Technology stack

| Technology | Role |
|---|---|
| Python 3.11+ | Application language |
| PySide6 | Desktop GUI, Qt signals, worker threads |
| FFmpeg | Silence detection and video encoding |
| FFprobe | Media metadata and output validation |
| PyInstaller | Windows executable bundle |
| Inno Setup 6/7 | Windows installer (`SilentCut_Setup.exe`) |
| pytest | Unit and integration tests |
| Ruff | Linting |
| Mypy | Static type checking in strict mode |

## Architecture

SilentCut uses a layered architecture. Dependencies point inward: presentation calls application, application uses domain rules, and infrastructure implements external tools.

```text
presentation  →  application  →  domain
                       ↓
                infrastructure (FFmpeg, filesystem, Windows, logging)
```

### Layers

| Layer | Path | Responsibility |
|---|---|---|
| Presentation | `app/presentation/` | PySide6 windows, widgets, dialogs, formatting, stage labels. No multimedia logic. |
| Application | `app/application/` | Controllers, jobs, use cases, configuration, encoder selection, benchmarks, user-facing error mapping. |
| Domain | `app/domain/` | Dataclasses, enums, presets, segment planning, encoding parameters, state transitions, typed errors. No PySide6 or FFmpeg imports. |
| Infrastructure | `app/infrastructure/` | FFmpeg/FFprobe subprocess integration, file workspaces, Windows APIs, persistent logging, binary path resolution. |

### Main execution flow

```text
app/main.py
  → QApplication + MainWindow
  → MainController.startup()
      → EncoderProbeJob (QThread): probe NVENC/QSV/AMF
  → user selects an MP4
      → ProbeMediaJob: FFprobe validation
  → user starts processing
      → ProcessingJob (QThread)
          → ProcessVideoUseCase
              → MediaValidator
              → SilenceDetector (FFmpeg silencedetect)
              → SegmentPlanner
              → EncoderStrategy (runtime probe + selection)
              → VideoEncoder (FFmpeg encode)
              → FFprobe output validation
              → OutputService (final path, no overwrite)
  → presentation receives progress/completion signals
```

### FFmpeg and FFprobe integration

External tools are invoked through `subprocess` with argument lists, never through a shell string. Binary lookup order in `app/infrastructure/ffmpeg/binary_paths.py` is:

1. `SILENTCUT_FFMPEG_PATH` / `SILENTCUT_FFPROBE_PATH` (absolute file path).
2. Bundled `resources/ffmpeg/ffmpeg.exe` or `resources/ffprobe/ffprobe.exe`.
3. The system `PATH`.

When bundled, the packaged application also checks the PyInstaller `_MEIPASS` directory and the executable's `_internal` directory.

## Requirements

### Runtime

- Windows 10 or Windows 11, 64-bit.
- Python 3.11 or newer. The repository is tested locally with Python 3.15.2; CI uses Python 3.12.
- FFmpeg and FFprobe, either placed in `resources/` or available on `PATH`.
- Approximately 1 GB of free disk space for a packaged build, plus space for processed videos and FFmpeg binaries.

### Development

- Git.
- Python 3.11+ with `venv` and `pip`.
- The packages in `requirements-dev.txt`: pytest, Ruff, Mypy, and PyInstaller.

### Packaging

- PyInstaller (installed by `requirements-dev.txt`).
- Inno Setup 6 or 7 for the installer.
- PyInstaller must run on Windows for the Windows bundle.

## Installation and setup

The following commands are for Windows. Run them from the repository root unless stated otherwise.

### Step 1. Clone the repository

```powershell
git clone https://github.com/Nicolas18RO/Avatar-Silent-Cut-System.git
cd Avatar-Silent-Cut-System
```

`main` is the default branch. If you are on another branch and need the published branch:

```powershell
git switch main
```

### Step 2. Create a virtual environment

Use a Python version that is installed on your machine. For example, with Python 3.12:

```powershell
py -3.12 -m venv .venv
```

If `py` is unavailable:

```powershell
python -m venv .venv
```

Activate it in PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation scripts for the current session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

Activate it in Git Bash:

```bash
source .venv/Scripts/activate
```

### Step 3. Install dependencies

For development, tests, linting, and packaging:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

For runtime only:

```powershell
python -m pip install -r requirements.txt
```

The dependency files use bounded versions to keep installs reproducible while allowing compatible patch updates. `requirements-dev.txt` includes the runtime requirements plus development tools.

Alternative: run the setup script. It creates `.venv` if needed, installs `requirements-dev.txt`, and checks FFmpeg/FFprobe without downloading anything:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

The script exits with code `1` if FFmpeg/FFprobe cannot be resolved, after installing the Python environment and printing the expected locations.

### Step 4. Configure FFmpeg and FFprobe

FFmpeg is not bundled in the Git repository. Choose one of these options.

#### Option A: bundled local binaries (recommended for a self-contained checkout)

1. Download a 64-bit Windows build from a trusted distribution, for example:
   - <https://www.gyan.dev/ffmpeg/builds/>
   - <https://github.com/BtbN/FFmpeg-Builds/releases>
2. Extract the archive.
3. Copy `bin\ffmpeg.exe` to:

   ```text
   resources\ffmpeg\ffmpeg.exe
   ```

4. Copy `bin\ffprobe.exe` to:

   ```text
   resources\ffprobe\ffprobe.exe
   ```

5. Keep the files local. They are intentionally ignored by Git.

#### Option B: system PATH

Install FFmpeg with a package manager or system installer, then ensure both executables are on `PATH`:

```powershell
ffmpeg -version
ffprobe -version
```

SilentCut will use them only if the bundled files are absent.

#### Option C: environment overrides

For a custom location, set absolute paths before launching the app:

```powershell
$env:SILENTCUT_FFMPEG_PATH = "C:\tools\ffmpeg\bin\ffmpeg.exe"
$env:SILENTCUT_FFPROBE_PATH = "C:\tools\ffmpeg\bin\ffprobe.exe"
```

#### Verify what SilentCut resolves

```powershell
.venv\Scripts\python.exe -c "from app.infrastructure.ffmpeg.binary_paths import resolve_ffmpeg_path, resolve_ffprobe_path; print(resolve_ffmpeg_path()); print(resolve_ffprobe_path())"
```

Both paths must print successfully. If they raise `FileNotFoundError`, the application cannot process video.

**Binary provenance and licensing:** use a trusted build and verify its source. FFmpeg builds may be licensed under GPL or LGPL depending on their configuration. If you redistribute SilentCut with FFmpeg, review the build's license and comply with its obligations.

### Step 5. Run the application

With the virtual environment active and FFmpeg configured:

```powershell
python -m app.main
```

If FFmpeg or FFprobe is missing, SilentCut shows a warning at startup. The GUI can open, but processing will fail until the media engine is available.

Common startup checks:

```powershell
python --version
python -c "import PySide6; print(PySide6.__version__)"
python -c "from app.main import _check_media_engine; print(_check_media_engine())"
```

The last command should print `None`.

## Development workflow

### Start a session

```powershell
.venv\Scripts\Activate.ps1
python -m app.main
```

### Before committing

```powershell
ruff check app tests
mypy app
pytest -q
```

### Code conventions

- Keep the dependency direction: presentation → application → domain; infrastructure implements external effects.
- Do not put multimedia logic in widgets.
- Do not import PySide6, FFmpeg, or Windows APIs from `app/domain/`.
- Call FFmpeg through `subprocess` argument lists, never shell strings.
- Never overwrite the original input file.
- Add or update tests for behaviour changes.
- Keep user-facing errors separate from technical log details.

### Git flow

1. Create a focused branch from `main`:

   ```powershell
   git switch main
   git pull
   git switch -c feature/short-description
   ```

2. Make changes and run the checks.
3. Commit with a clear message, preferably Conventional Commits, for example:

   ```text
   feat: add batch queue
   fix: handle missing audio track
   docs: document FFmpeg setup
   ```

4. Push the branch and open a Pull Request against `main`.
5. Include tests, commands run, and any known limitations in the PR description.

Do not commit `build/`, `dist/`, FFmpeg binaries, installers, virtual environments, or local context files.

## Testing

The test suite has unit tests and hardware-dependent integration tests. Integration tests automatically skip when FFmpeg/FFprobe are unavailable; they prefer the bundled binaries in `resources/` and fall back to `PATH`.

| Command | Purpose |
|---|---|
| `pytest -q` | Run all tests. Integration tests skip if no media engine is available. |
| `pytest tests/unit -q` | Run unit tests only. |
| `pytest tests/integration -q` | Run FFmpeg/FFprobe integration tests. Requires binaries. |
| `pytest tests/unit/test_encoder_strategy.py -v` | Run one test module with verbose output. |
| `ruff check app tests` | Lint application and test code. |
| `mypy app` | Strict static type checking. |

There are currently 172 collected tests. GUI startup tests use Qt in offscreen mode and do not require a visible desktop session.

## Build and packaging

The build scripts require Windows and local FFmpeg/FFprobe binaries.

### 1. Prepare the environment

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

Confirm the mandatory resources exist:

```text
config\defaults.json
resources\ffmpeg\ffmpeg.exe
resources\ffprobe\ffprobe.exe
resources\icons\
```

### 2. Build the PyInstaller bundle

```powershell
python scripts\build.py
```

The script:

1. Validates the required files and directories.
2. Runs PyInstaller with `SilentCut.spec`.
3. Verifies that the bundle contains `SilentCut.exe`, `config/defaults.json`, `ffmpeg.exe`, and `ffprobe.exe`.

Output:

```text
dist\SilentCut\SilentCut.exe
```

Optional desktop shortcut:

```powershell
python scripts\build.py --shortcut
```

### 3. Build the installer

Install Inno Setup 6 or 7 first:

```powershell
winget install --id JRSoftware.InnoSetup -e
```

Then:

```powershell
python scripts\build.py --installer
```

Output:

```text
dist\SilentCut_Setup.exe
```

To recompile only the installer from an existing bundle:

```powershell
python scripts\build.py --installer-only
```

`build/` and `dist/` are local artifacts. They are ignored by Git and must not be committed. The installer uses `scripts/installer.iss` and packages `dist\SilentCut\*`.

## Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `Python was not found` | Python is not installed or not on `PATH`. | Install Python 3.11+ from python.org and enable “Add python.exe to PATH”. Check with `py -0p`. |
| `py` launcher missing | Python was installed without the launcher. | Use `python -m venv .venv` instead of `py -3.12`. |
| PowerShell blocks `.venv\Scripts\Activate.ps1` | Execution policy blocks local scripts. | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` for the current session. |
| `No module named PySide6` | The virtual environment is not active or dependencies are missing. | Activate `.venv` and run `python -m pip install -r requirements-dev.txt`. |
| `No module named app` | Commands were run outside the repository root. | `cd` into the cloned repository and retry. |
| FFmpeg not found | Binaries are missing from `resources/` and not on `PATH`. | Copy `ffmpeg.exe` and `ffprobe.exe` into their resource folders, or set the environment overrides. |
| FFprobe not found | Only FFmpeg was copied. | Copy `ffprobe.exe` to `resources\ffprobe\ffprobe.exe` as well. |
| Build fails with “missing required resources” | FFmpeg, FFprobe, defaults, or icons are absent. | Complete Step 4 and keep `resources/icons/` in place. |
| PyInstaller module missing | Development dependencies were not installed. | `python -m pip install -r requirements-dev.txt`. |
| PyInstaller build fails or produces an incomplete bundle | Stale build cache or missing resource. | Run `python scripts\build.py` again; it uses `--clean`. Check the missing paths printed by the script. |
| Inno Setup compiler not found | Inno Setup is not installed or `ISCC.exe` is not discoverable. | Install Inno Setup with the command above, or add its installation folder to `PATH`. |
| Qt platform plugin error | Incompatible PySide6 wheel or a broken environment. | Recreate `.venv` with 64-bit Python, then reinstall `requirements-dev.txt`. |
| Tests fail with FFmpeg errors | Integration tests found a binary but it is incompatible or corrupted. | Run `pytest tests/unit -q` first, then verify `ffmpeg -version` and `ffprobe -version`. |
| Tests fail on Linux/macOS | SilentCut targets Windows; Qt and Windows-specific tests are not portable. | Run the suite on Windows 10/11 x64. |
| SmartScreen blocks the generated installer | The executable is unsigned. | Use a code-signing certificate for distribution or allow the file manually for local testing. |

## Project structure

```text
Avatar-Silent-Cut-System/
├── .github/
│   └── workflows/
│       └── ci.yml
├── .cursor/                     # Project-specific Cursor rules
├── agent_docs/                  # Maintainer summaries: stack, patterns, testing
├── app/
│   ├── main.py                  # Application entry point
│   ├── application/
│   │   ├── controllers/         # MainController and orchestration
│   │   ├── jobs/                # ProbeMediaJob, ProcessingJob, EncoderProbeJob
│   │   ├── services/            # Config, encoder strategy, benchmarks, errors
│   │   └── use_cases/           # ProcessVideoUseCase
│   ├── domain/
│   │   ├── enums/               # Encoder, preset, stage, state enums
│   │   ├── models/              # MediaInfo, intervals, settings, results
│   │   ├── planners/            # SegmentPlanner
│   │   └── rules/               # Presets, encoding params, errors, transitions
│   ├── infrastructure/
│   │   ├── ffmpeg/              # FFmpeg/FFprobe services, parsers, encoder
│   │   ├── filesystem/          # Per-job temporary workspaces
│   │   ├── hardware/            # Hardware helpers
│   │   ├── logging/             # Local structured error logging
│   │   └── windows/             # Shortcuts and sleep prevention
│   └── presentation/
│       ├── dialogs/             # Settings and error dialogs
│       ├── widgets/             # Drop zone, setup, processing, result panels
│       └── windows/             # Main window and shutdown handler
├── config/
│   └── defaults.json            # Default settings copied to user config
├── docs/
│   ├── CHANGELOG.md
│   ├── PRD-SilentCutSystem-MVP.md
│   ├── TechDesign-SilentCutSystem-MVP.md
│   └── research-SilentCutSystem.md
├── resources/
│   ├── ffmpeg/                  # .gitkeep only; ffmpeg.exe stays local
│   ├── ffprobe/                 # .gitkeep only; ffprobe.exe stays local
│   └── icons/                   # .gitkeep placeholder for UI assets
├── scripts/
│   ├── benchmark.py             # Encoder benchmark CLI
│   ├── build.py                 # PyInstaller + Inno Setup build
│   ├── installer.iss            # Inno Setup definition
│   └── setup.ps1                # Developer environment bootstrap
├── tests/
│   ├── unit/                    # Domain, application and GUI startup tests
│   ├── integration/             # Real FFmpeg/FFprobe tests
│   ├── fixtures/                # FFprobe JSON fixtures
│   ├── conftest.py
│   └── media_engine.py          # Bundled-or-PATH FFmpeg resolver for tests
├── SilentCut.spec               # PyInstaller specification
├── pyproject.toml               # Project metadata, pytest, Ruff, Mypy config
├── requirements.txt             # Runtime dependency
├── requirements-dev.txt         # Tests, linting, typing, packaging
└── README.md
```

`AGENTS.md` and `MEMORY.md` are intentionally kept local and are ignored by Git. They are maintainer context files, not part of the public application.

## Contributing

1. Fork the repository on GitHub.
2. Clone your fork and add the original repository as `upstream`.
3. Create a branch from `main`.
4. Install dependencies and configure FFmpeg/FFprobe.
5. Make a focused change with tests.
6. Run `ruff check app tests`, `mypy app`, and `pytest -q`.
7. Commit with a clear message.
8. Push your branch to your fork and open a Pull Request against `main`.

Include the commands you ran, test results, and any hardware-dependent validation that could not be performed. Do not include generated bundles, installers, binaries, virtual environments, credentials, or private logs.

## License

This repository does not currently include a `LICENSE` file at commit `bbad0c9`. Without an explicit license, the default copyright rules apply and external reuse or contribution terms are unclear.

Before accepting external contributions or distributing the application, the project owner should add a license file and confirm the licensing of any bundled FFmpeg/FFprobe binaries. This document does not grant a license by itself.
