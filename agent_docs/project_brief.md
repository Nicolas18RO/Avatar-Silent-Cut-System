# Project Brief

## Product

- One-line vision: Aplicación Windows local que elimina silencios de videos `.mp4` automáticamente con FFmpeg.
- Target users: Desarrollador/editor personal (equipo con NVIDIA RTX 3050 Laptop; CPU fallback).
- Primary user outcome: Cargar un `.mp4` → configurar preset y rendimiento → procesar → obtener `SilenCut_Avatar_<nombre>.mp4` sin silencios.

## Scope

- Must ship:
  - GUI PySide6 minimalista (drag & drop, selección de archivo, presets, modos de rendimiento)
  - Detección de silencios con FFmpeg `silencedetect` (primera pista de audio)
  - Presets: Recomendado, Agresivo, Conservador, Personalizado
  - Estrategia adaptativa NVENC (`h264_nvenc`) / Intel QSV (`h264_qsv`) / AMD AMF (`h264_amf`) / CPU (`libx264`)
  - Progreso, cancelación, manejo de errores, logs solo ante error
  - Persistencia de configuración (JSON), prevención temporal de suspensión Windows
  - Instalador `Setup.exe` con FFmpeg/FFprobe empaquetados y acceso directo de escritorio
- Not in v1:
  - Web, backend, cloud, multiusuario, historial, preview previa
  - Procesamiento batch/cola visible, detección por IA
  - Compatibilidad prioritaria AMD/Intel, edición general de video

## Principles

- **Máxima eficiencia con la mínima complejidad necesaria.**
- Simple por defecto, potente cuando sea necesario (parámetros técnicos ocultos).
- Analizar audio una sola vez; minimizar recodificaciones y temporales.
- El original nunca se modifica; videos permanecen 100 % locales.
- Benchmark antes de congelar parámetros de calidad/velocidad.

## UI Vibe

- Minimalista, intuitiva, centrada en el flujo: Seleccionar → Configurar → Procesar.
- Pantalla principal prioriza: video, preset, recursos, salida, botón procesar.
- Configuración avanzada colapsada por defecto.
