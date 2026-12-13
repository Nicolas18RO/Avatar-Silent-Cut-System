# SilentCut — Technical Design Document Generator

**Documento:** Technical Design Document (TDD)  
**Versión:** 1.0  
**Estado:** Listo para implementación  
**Producto:** SilentCut  
**Plataforma objetivo:** Windows Desktop  
**Uso:** Personal / local  
**PRD de referencia:** SilentCut PRD v1.0

---

# 1. Propósito

Este documento transforma las decisiones del PRD de SilentCut en una especificación técnica orientada a implementación.

SilentCut será una aplicación de escritorio nativa para Windows desarrollada en Python. Su función principal será detectar automáticamente silencios en videos `.mp4`, eliminar dichos segmentos y generar un nuevo `.mp4` localmente.

El diseño prioriza:

- rendimiento;
- simplicidad de uso;
- procesamiento local;
- estabilidad;
- mantenibilidad;
- aprovechamiento de NVENC, Intel QSV o AMD AMF cuando estén disponibles;
- CPU como mecanismo de fallback;
- separación clara entre GUI y motor multimedia.

---

# 2. Decisiones técnicas consolidadas

| Área | Decisión |
|---|---|
| Plataforma | Windows Desktop |
| Tipo de aplicación | Nativa |
| Lenguaje | Python |
| GUI | PySide6 |
| Arquitectura | Capas |
| Multimedia | FFmpeg |
| Inspección multimedia | FFprobe |
| Comunicación con FFmpeg | `subprocess` |
| Procesamiento en background | `QThread` / `QThreadPool` |
| Modelo de dominio | `dataclass` |
| Persistencia | JSON |
| Detección de silencios | FFmpeg `silencedetect` |
| Estrategia de segmentos | Intervalos lógicos a conservar |
| Archivos temporales | Workspace aislado por Job |
| Recuperación | Limpieza de workspaces abandonados |
| Progreso FFmpeg | `-progress pipe:1` |
| Detección de encoder hardware | Prueba real de inicialización + caché por ruta |
| Encoders GPU | `h264_nvenc`, `h264_qsv`, `h264_amf` |
| Encoder CPU | `libx264` |
| Calidad NVENC | CQ + preset |
| Calidad QSV | `-global_quality` + preset |
| Calidad AMF | `-rc cqp` + `-qp_i/-qp_p/-qp_b` + `-quality` |
| Calidad CPU | CRF + preset |
| Hardware prioritario | El primer encoder operativo: NVENC → QSV → AMF |
| Entrada MVP | `.mp4` |
| Salida MVP | `.mp4` |
| Procesamiento | Un video por operación |
| Distribución | Instalador `.exe` |
| Acceso | Acceso directo de escritorio |
| Backend remoto | No |
| API remota | No |
| Base de datos | No |

---

# 3. Arquitectura

SilentCut utilizará una arquitectura por capas:

```text
┌─────────────────────────────────────────────┐
│              Presentation Layer             │
│                  PySide6                    │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│              Application Layer              │
│ Controllers / Use Cases / Jobs / Progress   │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│                Domain Layer                 │
│ Models / Segment Planning / Rules / States  │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│             Infrastructure Layer            │
│ FFmpeg / FFprobe / Windows / Filesystem     │
└─────────────────────────────────────────────┘
```

## Principio fundamental

La GUI no debe contener lógica multimedia.

El motor debe poder probarse sin iniciar PySide6.

---

# 4. Estructura propuesta del proyecto

```text
silentcut/
│
├── app/
│   ├── main.py
│   │
│   ├── presentation/
│   │   ├── windows/
│   │   ├── widgets/
│   │   ├── dialogs/
│   │   └── resources/
│   │
│   ├── application/
│   │   ├── controllers/
│   │   ├── use_cases/
│   │   ├── jobs/
│   │   └── services/
│   │
│   ├── domain/
│   │   ├── models/
│   │   ├── enums/
│   │   ├── planners/
│   │   └── rules/
│   │
│   └── infrastructure/
│       ├── ffmpeg/
│       ├── filesystem/
│       ├── hardware/
│       ├── windows/
│       └── logging/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
├── resources/
│   ├── ffmpeg/
│   ├── ffprobe/
│   └── icons/
│
├── scripts/
│   ├── build.py
│   └── benchmark.py
│
├── config/
│   └── defaults.json
│
├── requirements.txt
├── pyproject.toml
├── README.md
└── LICENSE
```

Los nombres concretos de módulos podrán ajustarse durante la implementación, pero la separación de responsabilidades debe mantenerse.

---

# 5. Domain Layer

El Domain Layer no debe depender de PySide6, FFmpeg ni APIs de Windows.

## 5.1 `MediaInfo`

Representará información relevante del archivo.

Conceptualmente:

```python
@dataclass
class MediaInfo:
    path: str
    duration: float
    width: int
    height: int
    fps: float
    video_codec: str
    audio_codec: str | None
    has_audio: bool
```

Los campos pueden ampliarse si el motor requiere información adicional.

---

## 5.2 `SilenceInterval`

Representa un intervalo detectado como silencio.

```python
@dataclass
class SilenceInterval:
    start: float
    end: float
    duration: float
```

---

## 5.3 `KeepInterval`

Representa un intervalo que debe conservarse.

```python
@dataclass
class KeepInterval:
    start: float
    end: float
```

---

## 5.4 `ProcessingSettings`

Representa las preferencias de procesamiento.

```python
@dataclass
class ProcessingSettings:
    silence_threshold_db: float
    minimum_silence_duration: float
    pre_margin: float
    post_margin: float
    preset: str
    performance_mode: str
    output_directory: str | None
    prevent_sleep: bool
```

---

## 5.5 `ProcessingResult`

```python
@dataclass
class ProcessingResult:
    input_path: str
    output_path: str
    original_duration: float
    final_duration: float
    removed_duration: float
    processing_time: float
    encoder: str
```

---

## 5.6 Estados

Se utilizará un enum para representar el estado del procesamiento:

```text
IDLE
VALIDATING
ANALYZING
DETECTING
PLANNING
PROCESSING
FINALIZING
COMPLETED
CANCELLED
ERROR
```

---

# 6. Application Layer

La Application Layer coordinará los casos de uso.

## Componentes principales

### `ProcessingController`

Responsable de iniciar, cancelar y coordinar un `ProcessingJob`.

### `ProcessingJob`

Representa una ejecución completa de SilentCut.

### `ProgressManager`

Normaliza información de FFmpeg y genera eventos de progreso.

### `ConfigService`

Carga y guarda configuración.

### `OutputService`

Determina nombre y ubicación del archivo final.

---

# 7. Infrastructure Layer

## 7.1 FFprobe Service

Responsable de obtener metadata.

Flujo:

```text
Input MP4
   ↓
ffprobe.exe
   ↓
JSON
   ↓
MediaInfo
```

FFprobe debe ejecutarse mediante `subprocess`.

La salida debe solicitarse en formato estructurado cuando sea posible.

---

# 8. FFmpeg Service

El `FFmpegService` será el adaptador principal entre SilentCut y FFmpeg.

Responsabilidades:

- construir comandos;
- iniciar procesos;
- capturar progreso;
- capturar errores;
- cancelar procesos;
- comprobar códigos de salida;
- trabajar con archivos temporales;
- generar el archivo final.

No debe decidir reglas de negocio de detección de silencios.

---

# 9. Detección de silencios

El detector utilizará:

```text
FFmpeg silencedetect
```

La entrada será la primera pista de audio.

Flujo:

```text
MediaInfo
   ↓
SilenceDetector
   ↓
FFmpeg
   ↓
silence_start / silence_end
   ↓
Parser
   ↓
SilenceInterval[]
```

El parser deberá tolerar pequeñas variaciones en la salida de FFmpeg y no depender de posiciones rígidas de texto cuando exista una alternativa más robusta.

---

# 10. Segment Planner

El `SegmentPlanner` convertirá:

```text
SilenceInterval[]
```

en:

```text
KeepInterval[]
```

Ejemplo:

```text
Video
0 ───── 10 ── 12 ───────── 25 ── 28 ───── 40
           SILENCIO            SILENCIO

Keep:
0 ───── 10
12 ───────── 25
28 ───── 40
```

Los márgenes definidos por el usuario deben aplicarse aquí.

Esto es importante porque los márgenes son una regla de dominio y no una responsabilidad de FFmpeg.

---

# 11. Presets

Se implementarán cuatro modos:

## Recommended

Equilibrio entre eliminación de pausas y naturalidad.

## Aggressive

Elimina más pausas.

## Conservative

Protege más pausas naturales.

## Custom

Utiliza los valores configurados manualmente.

Los valores definitivos de los presets se determinarán mediante benchmarks con videos reales.

No deben fijarse arbitrariamente antes de realizar las pruebas.

---

# 12. Encoder Strategy

El componente `EncoderStrategy` decidirá cómo generar el resultado.

Conceptualmente:

```text
KeepIntervals
      ↓
EncoderStrategy
      │
      ├── Stream Copy
      │
      ├── NVENC / QSV / AMF
      │
      └── CPU
```

La estrategia debe priorizar:

1. corrección;
2. calidad;
3. velocidad;
4. tamaño razonable.

La estrategia exacta podrá cambiar después de los benchmarks.

---

# 13. Stream Copy

Debe evaluarse si una estrategia de `stream copy` es viable para determinadas operaciones.

Sin embargo, no debe asumirse que siempre será posible.

Los cortes arbitrarios de video están condicionados por keyframes y características del contenedor/codec.

Por ello:

> Stream copy es una optimización opcional, no un requisito obligatorio.

Si produce resultados incorrectos o una pérdida de precisión inaceptable, el motor deberá utilizar recodificación.

---

# 14. NVIDIA NVENC

Cuando sea viable, SilentCut podrá utilizar:

```text
h264_nvenc
```

La disponibilidad se determina en dos pasos:

1. `ffmpeg -encoders` confirma que `h264_nvenc` está compilado.
2. Una prueba mínima de inicialización (`lavfi color` → `-c:v h264_nvenc` → `-f null -`) confirma que el hardware y el driver pueden usarlo.

No se debe asumir NVENC únicamente por detectar una GPU NVIDIA, ni por ver `h264_nvenc` en `ffmpeg -encoders`. Un FFmpeg compilado con NVENC sigue listando el encoder en equipos sin GPU NVIDIA.

Flujo:

```text
FFmpeg
 ↓
h264_nvenc compilado?
 ↓
Sí → prueba de inicialización con timeout
         ↓
         OK → NVENC
         Falla / timeout → CPU
No → CPU
```

La prueba se cachea por ruta de FFmpeg y encoder. La GUI la ejecuta en un `QThread` (`EncoderProbeJob`) y no bloquea el arranque.

Si NVENC falla durante una codificación real:

1. se descarta el temporal parcial;
2. se marca NVENC como no usable para los siguientes jobs;
3. se reintenta con el siguiente encoder operativo (QSV, AMF o `libx264`);
4. el resultado conserva el motivo del fallback para el log.

---

# 14b. Intel Quick Sync y AMD AMF

SilentCut también admite:

```text
h264_qsv
h264_amf
```

Se aplican las mismas reglas que en NVENC:

- no basta con que el encoder aparezca en `ffmpeg -encoders`;
- se ejecuta una prueba real de inicialización y codificación con timeout;
- el resultado se cachea por ruta de FFmpeg y encoder;
- si falla durante una codificación real, se limpia el temporal y se reintenta con el siguiente encoder operativo;
- la cancelación no se reintenta nunca.

Orden de selección:

```text
stream copy (solo si no se elimina silencio)
 ↓
NVENC operativo → h264_nvenc
 ↓
QSV operativo → h264_qsv
 ↓
AMF operativo → h264_amf
 ↓
libx264
```

NVENC conserva prioridad para no cambiar el comportamiento existente. `libx264` sigue siendo el fallback universal.

Parámetros AMF validados con el FFmpeg empaquetado (`ffmpeg -h encoder=h264_amf`):

```text
-quality speed | balanced
-rc cqp
-qp_i 23 -qp_p 23 -qp_b 23
```

`-global_quality 23` se usa en QSV. Ambos son provisionales y se validarán con benchmark real.

La decodificación por hardware no se habilita: QSV y AMF se usan solo como encoder.

---

# 15. CPU Encoding

El fallback principal será:

```text
libx264
```

La calidad se controlará mediante:

```text
CRF + preset
```

Los valores definitivos serán establecidos mediante benchmark.

---

# 16. NVENC Quality Strategy

Para NVENC se utilizará conceptualmente:

```text
h264_nvenc
+
preset
+
CQ
```

Los valores exactos de CQ y preset se determinarán experimentalmente.

El objetivo será encontrar el punto óptimo entre:

- calidad visual;
- velocidad;
- tamaño;
- uso de GPU.

---

# 17. Performance Modes

## Maximum Performance

Prioriza el menor tiempo posible.

Puede utilizar:

- NVENC/QSV/AMF cuando estén disponibles;
- presets de encoder orientados a velocidad;
- mayor utilización de recursos.

## Balanced

Busca reducir el impacto sobre el equipo.

Puede utilizar parámetros menos agresivos y limitar determinadas operaciones cuando sea apropiado.

La implementación exacta debe validarse mediante benchmarks.

---

# 18. Processing Job

Cada ejecución tendrá un identificador único.

```text
ProcessingJob
   ↓
TemporaryWorkspace
   ↓
Validation
   ↓
FFprobe
   ↓
Silence Detection
   ↓
Segment Planning
   ↓
Encoding
   ↓
Finalization
   ↓
Cleanup
```

Solo se permitirá un job activo en el MVP.

---

# 19. Temporary Workspace

Cada Job debe utilizar un directorio temporal aislado.

Conceptualmente:

```text
%TEMP%\SilentCut\
    job_<uuid>\
```

Dentro podrán existir:

```text
segments
metadata
temporary outputs
logs
```

No se deben escribir archivos auxiliares directamente junto al video original salvo el resultado final.

---

# 20. Cleanup

### Éxito

Eliminar workspace.

### Cancelación

Intentar eliminar workspace.

### Error

Intentar eliminar workspace cuando sea seguro.

### Crash

Al siguiente inicio:

```text
Scan abandoned workspaces
        ↓
Validate ownership/age
        ↓
Cleanup
```

SilentCut no reanudará automáticamente jobs interrumpidos.

---

# 21. Output File

El archivo final seguirá:

```text
SilenCut_Avatar_<original_name>.mp4
```

Ejemplo:

```text
Cinnamon.mp4
→
SilenCut_Avatar_Cinnamon.mp4
```

Si el archivo de destino ya existe, el sistema debe evitar sobrescribirlo silenciosamente.

La estrategia recomendada es generar un nombre alternativo:

```text
SilenCut_Avatar_Cinnamon (1).mp4
SilenCut_Avatar_Cinnamon (2).mp4
```

---

# 22. Progress System

FFmpeg será ejecutado utilizando:

```text
-progress pipe:1
```

El flujo será:

```text
FFmpeg
   ↓
stdout
   ↓
ProgressParser
   ↓
ProcessingProgress
   ↓
Qt Signal
   ↓
GUI
```

El parser deberá interpretar al menos:

- `out_time`;
- `speed`;
- `progress`.

El porcentaje se calculará respecto a la duración conocida del material correspondiente.

---

# 23. Progress Model

Conceptualmente:

```python
@dataclass
class ProcessingProgress:
    stage: str
    percent: float
    elapsed: float
    speed: float | None
```

La GUI no debe calcular directamente el progreso de FFmpeg.

---

# 24. Background Processing

PySide6 utilizará:

```text
QThread / QThreadPool
```

El hilo principal será responsable de:

- GUI;
- interacción;
- renderizado.

El worker será responsable de:

- FFprobe;
- detección;
- planificación;
- FFmpeg;
- procesamiento.

Comunicación:

```text
Worker
  │
  ├── progress
  ├── state
  ├── result
  └── error
       ↓
Qt Signals
       ↓
Main Thread
```

Nunca se debe modificar directamente un widget desde el worker.

---

# 25. Cancellation

El usuario podrá presionar:

```text
Cancelar
```

El sistema deberá:

1. marcar el Job como cancelado;
2. solicitar terminación del proceso FFmpeg;
3. esperar su finalización;
4. limpiar temporales;
5. restaurar el estado de la GUI.

La cancelación no debe dejar procesos FFmpeg huérfanos.

---

# 26. Configuration Service

La configuración persistirá en:

```text
%APPDATA%\SilentCut\config.json
```

Ejemplo conceptual:

```json
{
  "silence_preset": "recommended",
  "performance_mode": "balanced",
  "output_directory": null,
  "prevent_sleep": true
}
```

El servicio debe:

- crear el directorio si no existe;
- aplicar valores por defecto si el archivo no existe;
- tolerar configuración corrupta;
- permitir restaurar valores recomendados.

---

# 27. GUI Design

La interfaz principal debe seguir el principio:

> Simple por defecto, potente cuando sea necesario.

Flujo principal:

```text
Seleccionar MP4
      ↓
Elegir preset
      ↓
Elegir recursos
      ↓
Procesar
      ↓
Resultado
```

La configuración avanzada estará separada de la pantalla principal.

---

# 28. Main Window

Debe incluir:

- área Drag & Drop;
- botón Seleccionar MP4;
- información del video;
- selector de preset;
- selector de recursos;
- carpeta de salida;
- botón Procesar Video;
- estado de la aplicación.

Estado inicial:

```text
● Listo para procesar
```

---

# 29. Processing View

Durante el procesamiento:

```text
✓ Analizando archivo
✓ Detectando silencios
● Generando video
○ Finalizando archivo

Motor: Intel Quick Sync

██████████████░░░░ 72%

Tiempo transcurrido: 00:18

[ Cancelar ]
```

La interfaz debe permanecer responsive.

---

# 30. Result View

Al terminar:

```text
✓ Video completado

Cinnamon.mp4

Duración original       02:00
Duración final          01:48
Tiempo eliminado        00:12
Procesamiento           00:18

SilenCut_Avatar_Cinnamon.mp4

[ Abrir video ]
[ Abrir carpeta ]

[ Procesar otro video ]
```

---

# 31. Advanced Settings

Debe incluir únicamente configuraciones útiles.

Ejemplo:

```text
Procesamiento
  Máximo rendimiento
  Uso equilibrado

Detección
  Umbral
  Duración mínima
  Margen anterior
  Margen posterior

Salida
  Carpeta

Sistema
  Evitar suspensión
```

Información técnica:

```text
FFmpeg
FFprobe
Encoder disponible
```

No se requiere un monitor de CPU/GPU.

---

# 32. Windows Integration

Durante procesamiento activo se utilizará una API nativa de Windows para solicitar que el sistema permanezca despierto.

La solicitud deberá:

- comenzar al iniciar procesamiento;
- permanecer activa durante el Job;
- liberarse al finalizar;
- liberarse al cancelar;
- liberarse ante error.

No se modificarán permanentemente las opciones de energía.

---

# 33. Shutdown Handling

Si Windows intenta apagarse/reiniciarse durante procesamiento:

```text
Processing active
       ↓
Shutdown event
       ↓
Warning
       ↓
User can cancel/allow
```

El objetivo es evitar pérdida accidental del procesamiento sin modificar permanentemente el comportamiento de Windows.

---

# 34. Error Handling

Los errores se dividirán en categorías:

### InputError

Archivo inexistente, corrupto o incompatible.

### AudioError

No existe una pista de audio utilizable.

### FFmpegError

FFmpeg devuelve error.

### ProcessingError

Error interno durante planificación/procesamiento.

### OutputError

No se puede crear el resultado.

### SystemError

Problema del sistema operativo o permisos.

La GUI debe mostrar mensajes orientados al usuario.

Ejemplo:

```text
No se pudo procesar el video.

FFmpeg no pudo generar el archivo final.

[ Reintentar ]
```

Los detalles técnicos estarán disponibles en el log.

---

# 35. Logging

No se requiere logging permanente detallado.

Cuando exista un error, SilentCut debe generar un log técnico.

Debe incluir:

- timestamp;
- versión SilentCut;
- FFmpeg;
- FFprobe;
- configuración;
- encoder;
- comando;
- error;
- contexto del Job.

Los logs deben almacenarse localmente.

No deben enviarse a Internet.

---

# 36. Security

Los comandos FFmpeg deben construirse mediante listas de argumentos de `subprocess`, evitando concatenar comandos directamente en una shell.

Preferir:

```python
subprocess.Popen([
    ffmpeg_path,
    "-i",
    input_path,
    ...
])
```

sobre comandos concatenados.

Las rutas deben manejarse correctamente aunque contengan:

- espacios;
- caracteres Unicode;
- paréntesis;
- múltiples puntos.

El archivo original nunca debe sobrescribirse.

---

# 37. Testing Strategy

## Unit Tests

Probar:

- parsing de MediaInfo;
- parsing de silencios;
- SegmentPlanner;
- márgenes;
- presets;
- OutputService;
- configuración;
- estados;
- cálculo de duración.

## Integration Tests

Probar:

- FFprobe real;
- FFmpeg real;
- detección de silencios;
- generación de video;
- NVENC/QSV/AMF (cuando el hardware exista);
- CPU;
- cancelación;
- cleanup.

## End-to-End

Probar:

```text
Seleccionar
→ Procesar
→ Resultado
→ Abrir archivo
```

---

# 38. Benchmark Strategy

Los benchmarks son obligatorios antes de fijar parámetros definitivos.

Se deben probar videos representativos con:

- silencios cortos;
- silencios largos;
- múltiples pausas;
- diferentes resoluciones;
- diferentes codecs;
- diferentes duraciones;
- contenido hablado real.

Comparaciones:

```text
Stream Copy
NVENC
QSV
AMF
CPU
```

Métricas:

```text
analysis_time
processing_time
total_time
original_duration
final_duration
removed_duration
output_size
video_quality
audio_sync
CPU usage
GPU usage
```

---

# 39. Benchmark Output

Se recomienda generar un reporte estructurado:

```text
benchmark/
├── results.json
├── summary.csv
└── reports/
```

Esto permitirá seleccionar objetivamente:

- CQ;
- CRF;
- presets;
- estrategia de encoding;
- thresholds;
- márgenes.

---

# 40. Calidad y sincronización

Cada resultado debe validarse visual y técnicamente.

Debe comprobarse:

- duración;
- sincronización A/V;
- continuidad;
- ausencia de frames corruptos;
- audio audible;
- ausencia de cortes inesperados;
- resolución;
- FPS;
- codec final.

El sistema debe priorizar no cortar palabras por accidente sobre eliminar una pequeña pausa adicional.

---

# 41. Performance Requirements

La aplicación debe:

- no cargar el video completo en RAM;
- ejecutar FFmpeg como proceso externo;
- procesar en background;
- evitar análisis duplicados;
- minimizar archivos temporales;
- utilizar aceleración hardware cuando resulte beneficiosa;
- mantener la GUI responsive.

No se fija todavía un tiempo absoluto de procesamiento porque debe establecerse mediante benchmark.

---

# 42. Resource Management

El motor debe liberar correctamente:

- procesos FFmpeg;
- handles de archivos;
- threads;
- temporales;
- solicitudes de suspensión;
- recursos de GUI asociados al Job.

No deben existir procesos FFmpeg huérfanos después de una cancelación normal.

---

# 43. Packaging

La aplicación será empaquetada para Windows.

Se utilizará:

```text
PyInstaller
```

La distribución deberá incluir:

```text
SilentCut.exe
ffmpeg.exe
ffprobe.exe
config/defaults.json
resources/icons
```

`SilentCut.spec` resuelve rutas desde su propia ubicación (`SPECPATH`), sin rutas absolutas de la máquina del desarrollador. `scripts/build.py` usa ese spec como única fuente de recursos y falla antes de empaquetar si falta `ffmpeg.exe`, `ffprobe.exe`, `config/defaults.json` o `resources/icons`. Después del build verifica que el bundle contenga el ejecutable y los binarios; un bundle incompleto no puede producir instalador.

`scripts/installer.iss` usa rutas relativas al script (`..\dist\SilentCut\*`) y `x64compatible`, por lo que puede compilarse desde cualquier checkout.

El usuario final no debe necesitar instalar Python.

---

# 44. Installer

Debe existir un instalador:

```text
SilentCut_Setup.exe
```

El instalador debe:

- instalar la aplicación;
- incluir FFmpeg/FFprobe;
- crear acceso directo de escritorio;
- crear acceso desde menú Inicio;
- permitir desinstalación.

---

# 45. Dependencias

Las dependencias deben mantenerse al mínimo.

Dependencias principales:

```text
Python
PySide6
FFmpeg
FFprobe
PyInstaller
```

No se debe incorporar una librería adicional para FFmpeg si `subprocess` cubre las necesidades.

---

# 46. Offline First

SilentCut debe funcionar sin Internet.

No se debe depender de:

- APIs;
- servidores;
- autenticación;
- telemetría;
- servicios cloud.

Todas las operaciones de procesamiento deben ejecutarse localmente.

---

# 47. Data Privacy

Los videos permanecen en el equipo.

No se enviarán:

- videos;
- audio;
- metadata;
- logs;
- información del hardware

a servidores externos.

---

# 48. Non-Goals

SilentCut no será:

- un editor de video completo;
- una aplicación web;
- un servicio cloud;
- una plataforma colaborativa;
- una aplicación de edición profesional;
- una herramienta de generación de contenido;
- una solución basada en IA durante el MVP.

---

# 49. Implementation Order

La implementación recomendada es:

## Phase 1 — Foundation

- Crear estructura.
- Configuración.
- Modelos.
- Estados.
- Logging.

## Phase 2 — Media Engine

- FFprobeService.
- FFmpegService.
- Validación.
- SilenceDetector.

## Phase 3 — Segment Planning

- SilenceInterval.
- KeepInterval.
- SegmentPlanner.
- Presets.

## Phase 4 — Encoding

- Stream copy experimental.
- NVENC/QSV/AMF.
- CPU.
- EncoderStrategy.

## Phase 5 — Progress & Cancellation

- `-progress pipe:1`.
- ProgressParser.
- QThread/QThreadPool.
- Cancelación.

## Phase 6 — Benchmarks

- Videos de prueba.
- Comparaciones.
- Selección de parámetros.
- Validación de calidad.

## Phase 7 — GUI

- Main Window.
- Drag & Drop.
- Configuration.
- Processing View.
- Result View.
- Error dialogs.

## Phase 8 — Windows Integration

- Prevent sleep.
- Shutdown handling.
- Installer.
- Desktop shortcut.

## Phase 9 — QA

- Unit tests.
- Integration tests.
- End-to-end.
- Stress tests.
- Cleanup tests.

---

# 50. Definition of Done

SilentCut podrá considerarse MVP terminado cuando:

- [ ] La aplicación abre desde Windows.
- [ ] Existe acceso directo de escritorio.
- [ ] Se puede seleccionar un `.mp4`.
- [ ] Funciona Drag & Drop.
- [ ] FFprobe obtiene metadata.
- [ ] Se valida la pista de audio.
- [ ] `silencedetect` identifica silencios.
- [ ] SegmentPlanner genera intervalos correctos.
- [ ] Los presets funcionan.
- [ ] Custom funciona.
- [ ] NVENC/QSV/AMF se detectan con una prueba real, no solo con FFmpeg.
- [ ] CPU fallback funciona.
- [ ] Se genera un `.mp4` válido.
- [ ] El original no se modifica.
- [ ] Se conserva la resolución.
- [ ] Audio y video permanecen sincronizados.
- [ ] El progreso funciona.
- [ ] Cancelación funciona.
- [ ] No quedan procesos FFmpeg huérfanos.
- [ ] Temporales se limpian.
- [ ] Workspaces abandonados se limpian al siguiente inicio.
- [ ] Configuración persiste.
- [ ] Errores generan logs.
- [ ] Windows no se suspende durante procesamiento.
- [ ] Existe advertencia ante apagado/reinicio.
- [ ] El instalador funciona.
- [ ] Los benchmarks permiten seleccionar los parámetros finales.

---

# 51. Riesgos técnicos

## R1 — Cortes no precisos

**Mitigación:** SegmentPlanner + márgenes + pruebas reales.

## R2 — Problemas de keyframes

**Mitigación:** no asumir que stream copy siempre es viable; utilizar recodificación cuando sea necesario.

## R3 — Desincronización A/V

**Mitigación:** validación de timestamps y pruebas end-to-end.

## R4 — Aceleración hardware no disponible

**Mitigación:** prueba real de inicialización + cascade NVENC → QSV → AMF → `libx264`.

## R5 — FFmpeg falla con determinados archivos

**Mitigación:** validación previa + mensajes de error + logs.

## R6 — GUI congelada

**Mitigación:** procesamiento mediante QThread/QThreadPool.

## R7 — Archivos temporales abandonados

**Mitigación:** workspace por Job + cleanup al siguiente inicio.

## R8 — Parámetros de calidad inadecuados

**Mitigación:** benchmark antes de congelar presets.

---

# 52. Decisiones deliberadamente no fijadas

Estas decisiones se deben cerrar mediante pruebas, no por suposición:

- valores finales de `silence_threshold_db`;
- duración mínima de silencio;
- márgenes exactos;
- CQ NVENC;
- preset NVENC;
- CRF CPU;
- preset CPU;
- condiciones exactas para stream copy;
- estrategia final de concatenación;
- límites concretos del modo Balanced;
- límites concretos del modo Maximum Performance.

La razón es que estas decisiones afectan directamente la relación:

```text
Velocidad
   ↕
Calidad
   ↕
Precisión
   ↕
Tamaño
```

y deben optimizarse utilizando videos reales representativos del uso del producto.

---

# 53. Principio de diseño final

La arquitectura debe ocultar la complejidad técnica.

El usuario debe experimentar:

```text
┌──────────────┐
│ Seleccionar  │
│    MP4       │
└──────┬───────┘
       ↓
┌──────────────┐
│  Procesar    │
└──────┬───────┘
       ↓
┌──────────────┐
│ Video final  │
└──────────────┘
```

Mientras internamente:

```text
PySide6
   ↓
Application Layer
   ↓
Domain
   ↓
Segment Planner
   ↓
Encoder Strategy
   ↓
FFmpeg
   ↓
NVENC / QSV / AMF / CPU
```

La regla principal de SilentCut es:

> **Máxima eficiencia con la mínima complejidad necesaria.**

El motor debe ser técnicamente sólido, pero la experiencia de usuario debe permanecer simple.
