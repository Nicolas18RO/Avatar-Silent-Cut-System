# Code Patterns

Convenciones específicas de SilentCut. Inspeccionar código existente antes de añadir abstracciones.

## Architecture

- Primary pattern: **Layered** — presentation → application → domain → infrastructure
- La GUI solo orquesta; cero lógica FFmpeg ni planificación de segmentos en widgets.
- El motor (domain + infrastructure) debe ser testeable sin importar PySide6.
- Reutilizar módulos existentes antes de crear nuevas abstracciones.

## Domain Layer

- Modelos como `@dataclass`: `MediaInfo`, `SilenceInterval`, `KeepInterval`, `ProcessingSettings`, `ProcessingResult`.
- `SegmentPlanner` convierte silencios + márgenes en `KeepInterval[]`.
- Sin dependencias de PySide6, subprocess, ni win32 en `domain/`.

## FFmpeg Integration

- Siempre `subprocess.Popen([ffmpeg_path, "-i", input_path, ...])` — lista de args, nunca shell string.
- Rutas con espacios, Unicode y paréntesis deben funcionar sin escape manual.
- Progreso vía `-progress pipe:1`; parser en infrastructure.
- Detectar NVENC/QSV/AMF con una prueba real de inicialización, no solo consultando `ffmpeg -encoders` ni la GPU del sistema.

## Jobs & Threading

- Un `ProcessingJob` por operación con workspace temporal único.
- Ejecutar en `QThread`/`QThreadPool`; señales Qt hacia presentation para progreso.
- Cancelación: terminar procesos FFmpeg, limpiar temporales, liberar prevent-sleep.
- No dejar procesos FFmpeg huérfanos tras cancelación.

## Errors And Validation

- Validar archivo en boundary: extensión `.mp4`, existencia, legibilidad, pista de audio.
- Errores tipados en domain/application → mensajes comprensibles en GUI.
- Log técnico solo ante error (comando FFmpeg, config, encoder, contexto del Job).
- Sin reintento automático; botón Reintentar manual.

## Naming

- Files: `snake_case.py` en Python
- Classes: PascalCase (`SegmentPlanner`, `FFmpegService`)
- Functions/variables: snake_case
- Constants/env: UPPER_SNAKE_CASE

## Config Persistence

- `%APPDATA%\SilentCut\config.json` — auto-save al cambiar settings.
- Botón "Restaurar recomendados" resetea a `config/defaults.json`.
