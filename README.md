# SilentCut

Aplicación de escritorio Windows para eliminar silencios de videos `.mp4` de forma local con FFmpeg.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Development

```powershell
python -m app.main
pytest tests/ -v
mypy app
ruff check .
ruff format --check .
```

Ver `AGENTS.md` y `docs/` para el plan completo del MVP.
