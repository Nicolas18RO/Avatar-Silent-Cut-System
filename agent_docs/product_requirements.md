# Product Requirements

Resumen build-facing del PRD. Fuente completa: `docs/PRD-SilentCutSystem-MVP.md`.

## Users

- Primary user: Desarrollador/editor personal (uso individual, sin cuentas).
- Main problem: Eliminar silencios de videos manualmente es repetitivo; la herramienta web anterior dejó de ser confiable.

## Primary User Story

> Seleccionar o arrastrar un `.mp4`, elegir preset de detección y modo de rendimiento, opcionalmente carpeta de salida, pulsar **Procesar video**, y obtener automáticamente un único `.mp4` sin los silencios detectados.

## Must-Have Features

- Carga `.mp4` (botón + drag & drop) con validación de formato, audio y legibilidad
- Info del archivo (nombre, duración, resolución, formato) sin preview extra
- Detección `silencedetect` en primera pista de audio
- Presets: Recomendado (default), Agresivo, Conservador, Personalizado (umbral, duración mínima, márgenes)
- Modos: Máximo rendimiento, Equilibrado; NVENC/QSV/AMF auto-detect + CPU fallback
- Salida: `SilenCut_Avatar_<nombre>.mp4`, carpeta original por defecto, opción cambiar carpeta
- Progreso: etapa, barra, %, tiempo transcurrido, motor (CPU/NVENC/QSV/AMF)
- Cancelación con cleanup de temporales y procesos
- Resultado: duraciones, tiempo procesamiento, abrir video/carpeta, procesar otro
- Errores comprensibles + log técnico local solo ante error
- Config persistente + restaurar recomendados
- Prevent sleep Windows durante procesamiento + advertencia apagado/reinicio
- Instalador Setup.exe con FFmpeg/FFprobe y acceso directo escritorio

## Nice-To-Have (V1.1+, no MVP)

- Procesamiento por lotes
- Cola de videos visible
- Historial opcional
- Mayor control de parámetros

## Out Of Scope

- Web, backend/API, cloud, servicios de pago
- Multiusuario, base de datos remota
- Procesamiento simultáneo múltiple, cola visible, historial
- Preview previa, detección IA, selección multi-pista audio
- Compatibilidad prioritaria AMD/Intel, edición general de video

## Success Signals

- Flujo completo: cargar → procesar → MP4 final en tiempo mínimo
- Preservar resolución, orientación, FPS (cuando posible), sync A/V
- Sin pérdida de palabras, clics, saltos visuales ni frames corruptos
- Benchmark confirma estrategia óptima (análisis, generación, total, calidad, sync, tamaño, CPU/GPU)
- 24 criterios de aceptación CA-01 a CA-24 del PRD cumplidos
- Coste recurrente: $0

## Constraints

- Hardware objetivo: NVIDIA RTX 3050 Laptop (CPU fallback obligatorio)
- Offline-first: cero dependencia de Internet
- Privacidad: videos nunca salen del equipo
- Un video por operación en MVP
