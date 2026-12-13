# Tech Stack

Last verified: 2026-08

## Stack

| Area | Choice | Notes |
|------|--------|-------|
| Platform | Windows Desktop | Nativa, offline-first |
| Language | Python 3.11+ | Tipado con dataclasses |
| GUI | PySide6 | Presentation layer; sin lógica multimedia |
| Multimedia | FFmpeg + FFprobe | `subprocess` con listas de args; binarios en `resources/` |
| Background work | QThread / QThreadPool | Jobs de procesamiento fuera del hilo UI |
| Domain models | dataclass | MediaInfo, SilenceInterval, KeepInterval, ProcessingSettings, etc. |
| Persistence | JSON | `%APPDATA%\SilentCut\config.json` |
| Packaging | PyInstaller | `SilentCut.exe` + ffmpeg + ffprobe + resources |
| Installer | Setup.exe | Acceso directo escritorio + menú Inicio + desinstalación |
| Database | None | Sin backend remoto |
| Deployment | Local installer | Coste recurrente objetivo: $0 |
| AI runtime | None | Detección por FFmpeg `silencedetect`, no LLM |

## Project Structure

```text
silentcut/
├── app/
│   ├── main.py
│   ├── presentation/   # windows, widgets, dialogs, resources
│   ├── application/    # controllers, use_cases, jobs, services
│   ├── domain/         # models, enums, planners, rules
│   └── infrastructure/ # ffmpeg, filesystem, hardware, windows, logging
├── tests/              # unit/, integration/, fixtures/
├── resources/          # ffmpeg/, ffprobe/, icons/
├── scripts/            # build.py, benchmark.py
├── config/             # defaults.json
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Commands

- Setup: `python -m venv .venv` then `.venv\Scripts\activate` then `pip install -r requirements.txt`
- Dev: `python -m app.main`
- Test: `pytest tests/ -v`
- Typecheck: `mypy app`
- Lint/format: `ruff check .` and `ruff format --check .`
- Build: `python scripts/build.py`
- Benchmark: `python scripts/benchmark.py`
- Manual/device check: Abrir la app, cargar `.mp4` de prueba, procesar con preset Recomendado, verificar salida `SilenCut_Avatar_*.mp4` (duración, sync A/V, resolución)

## Important Patterns

- Data fetching: N/A (app desktop local)
- State management: Estados de app (`EMPTY → FILE_SELECTED → READY → ANALYZING → DETECTING → PROCESSING → COMPLETED`) + señales Qt entre capas
- Forms/validation: Validación de archivo en application/infrastructure antes de procesar (extensión, audio, legibilidad)
- Error handling: Errores de dominio tipados → mensajes user-friendly en GUI; logs técnicos solo ante error
- Logging/monitoring: Log local en error (timestamp, versión, FFmpeg cmd, config); sin telemetría remota
- FFmpeg progress: `-progress pipe:1` parseado por ProgressParser
- Temp files: Workspace aislado por Job; cleanup en éxito, cancelación, error y al siguiente inicio
