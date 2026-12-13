# Testing

## Required Before Completion

- [ ] Relevant tests pass.
- [ ] Typecheck/build passes.
- [ ] User-visible changes are checked manually in la app Windows when applicable.
- [ ] No tests were skipped or weakened without human approval.
- [ ] Evidence is reported in the final response.

## Commands

- All tests: `pytest tests/ -v`
- Single test: `pytest tests/unit/test_segment_planner.py -v` (ajustar ruta)
- Typecheck: `mypy app`
- Lint/format: `ruff check .` and `ruff format --check .`
- Build: `python scripts/build.py`
- Benchmark: `python scripts/benchmark.py`
- Manual/device check: Ejecutar app → seleccionar/arrastrar `.mp4` → preset Recomendado → procesar → abrir resultado y verificar duración, sync A/V, resolución, FPS

## What To Test

| Change type | Minimum check |
|-------------|---------------|
| Domain (SegmentPlanner, presets, márgenes) | Unit test |
| FFmpeg/FFprobe parsing, silencedetect | Integration test con binarios reales |
| Encoding (NVENC, CPU, cancelación) | Integration test |
| GUI (drag & drop, progreso, cancelar) | Manual check en Windows |
| Packaging/installer | Manual check post-build |
| Windows (prevent sleep, shutdown warning) | Manual check |

## Unit Tests (Tech Design §37)

- Parsing de MediaInfo
- Parsing de silencios
- SegmentPlanner, márgenes, presets
- OutputService, configuración, estados, cálculo de duración

## Integration Tests

- FFprobe real, FFmpeg real
- Detección de silencios y generación de video
- NVENC, QSV, AMF y CPU fallback
- Cancelación y cleanup de temporales/workspaces

## End-to-End

```text
Seleccionar → Procesar → Resultado → Abrir archivo
```

## Benchmark (obligatorio antes de fijar presets)

Comparar stream copy, NVENC, QSV, AMF, CPU. Métricas: analysis_time, processing_time, total_time, duraciones, output_size, video_quality, audio_sync, CPU/GPU usage.

Salida esperada en `benchmark/results.json`, `benchmark/summary.csv`.
