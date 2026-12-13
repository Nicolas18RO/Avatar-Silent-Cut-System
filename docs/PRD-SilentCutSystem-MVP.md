# PRD — SilentCut

**Versión:** 1.0  
**Estado:** Aprobado para implementación  
**Tipo:** Aplicación de escritorio Windows, local  
**Propósito:** Automatización personal de eliminación de silencios en videos `.mp4`

---

## 1. Resumen

SilentCut es una aplicación de escritorio para Windows que permite cargar un archivo `.mp4`, detectar automáticamente los segmentos de silencio de su primera pista de audio, eliminarlos y generar un único video `.mp4` resultante.

El objetivo principal es optimizar un proceso repetitivo realizado durante la edición de videos, evitando depender de páginas web o servidores externos.

La aplicación estará orientada principalmente a un equipo personal con **GPU NVIDIA RTX 3050 Laptop**, utilizando FFmpeg como motor multimedia y NVIDIA NVENC cuando resulte beneficioso.

El producto deberá funcionar **completamente de forma local**, sin necesidad de Internet, APIs externas, servidores propios ni servicios de pago.

---

## 2. Problema

El proceso manual de eliminar silencios de videos es repetitivo y consume tiempo durante la edición.

Anteriormente se utilizaba una página web para automatizar esta tarea, pero debido a problemas del servidor dejó de estar disponible de manera confiable.

SilentCut busca eliminar esta dependencia proporcionando una herramienta local, rápida, estable y de fácil uso.

---

## 3. Objetivo del producto

Permitir que el usuario:

1. Seleccione o arrastre un `.mp4`.
2. Seleccione un preset de detección de silencios.
3. Seleccione el modo de rendimiento.
4. Seleccione opcionalmente una carpeta de salida.
5. Presione **Procesar video**.
6. Obtenga automáticamente un único `.mp4` sin los silencios detectados.

Ejemplo:

```text
Entrada:
Cinnamon.mp4
Duración: 02:00

Salida:
SilenCut_Avatar_Cinnamon.mp4
Duración aproximada: 01:48
```

---

## 4. Usuarios

### Usuario principal

Uso personal del desarrollador/usuario del proyecto.

No se requiere una arquitectura multiusuario, autenticación, cuentas, base de datos remota ni sistema de permisos.

### Contexto

La aplicación se utilizará principalmente durante procesos de creación y edición de contenido audiovisual.

---

## 5. Alcance del MVP

### Incluido

- Aplicación Windows.
- Interfaz gráfica intuitiva.
- Carga de `.mp4`.
- Drag & Drop.
- Primera pista de audio para análisis.
- Detección de silencios mediante FFmpeg `silencedetect`.
- Presets de detección.
- Modo personalizado.
- Modo de máximo rendimiento.
- Modo equilibrado.
- Detección automática de disponibilidad de NVIDIA NVENC.
- CPU como fallback.
- Estrategia adaptativa de procesamiento.
- Preservación de resolución.
- Preservación de orientación.
- Preservación de FPS cuando sea técnicamente posible.
- Compatibilidad amplia de audio mediante FFmpeg.
- Generación automática del nombre de salida.
- Carpeta de salida igual a la carpeta del original por defecto.
- Posibilidad de cambiar carpeta.
- Barra de progreso.
- Etapa actual del procesamiento.
- Motor utilizado.
- Cancelación del procesamiento.
- Manejo de errores.
- Logs únicamente cuando ocurre un error.
- Persistencia automática de configuración.
- Restauración de valores recomendados.
- Prevención temporal de suspensión de Windows durante el procesamiento.
- Advertencia ante apagado/reinicio durante procesamiento.
- Instalador `.exe`.
- Acceso directo de escritorio.
- FFmpeg y FFprobe incluidos en la distribución.

### Fuera del MVP

- Aplicación web.
- Backend/API.
- Procesamiento en la nube.
- Servicios de pago.
- Sistema multiusuario.
- Base de datos remota.
- Procesamiento simultáneo de múltiples videos.
- Cola de procesamiento visible.
- Historial.
- Vista previa previa al procesamiento.
- Detección mediante IA.
- Selección manual de múltiples pistas de audio.
- Compatibilidad prioritaria con AMD/Intel.
- Edición general de video.

---

## 6. Requisitos funcionales

### RF-01 — Selección de archivo

El sistema debe permitir seleccionar un archivo `.mp4` mediante un botón.

### RF-02 — Drag & Drop

El sistema debe aceptar un `.mp4` arrastrado desde el Explorador de Windows.

### RF-03 — Validación

Antes de procesar, el sistema debe validar:

- Extensión/formato.
- Existencia del archivo.
- Legibilidad.
- Presencia de video.
- Presencia de al menos una pista de audio.
- Disponibilidad de información multimedia necesaria.

Si no existe pista de audio, el procesamiento debe detenerse y mostrar un error comprensible.

### RF-04 — Información del archivo

Después de seleccionar un video, la interfaz debe mostrar información útil como:

- Nombre.
- Duración.
- Resolución.
- Formato.

No debe realizar un procesamiento adicional únicamente para crear una vista previa.

### RF-05 — Detección de silencios

El sistema debe utilizar `silencedetect` de FFmpeg como mecanismo principal de detección.

La detección debe utilizar la primera pista de audio.

### RF-06 — Presets

Debe existir como mínimo:

- **Recomendado**
- **Agresivo**
- **Conservador**
- **Personalizado**

El preset recomendado debe ser el valor inicial.

### RF-07 — Personalización

El modo personalizado debe permitir controlar los parámetros relevantes de detección, incluyendo:

- Umbral de silencio.
- Duración mínima.
- Margen anterior.
- Margen posterior.

Los valores definitivos de los presets deben establecerse mediante pruebas y benchmarks con videos reales.

### RF-08 — Procesamiento directo

El sistema debe analizar los silencios y utilizar los resultados obtenidos para generar directamente el video final.

No debe repetir el análisis innecesariamente.

### RF-09 — Estrategia adaptativa

El motor debe seleccionar automáticamente la estrategia de generación más eficiente que mantenga un resultado correcto.

Debe evaluar, según las características del archivo y configuración:

- Stream copy cuando sea viable.
- Recodificación.
- CPU.
- NVIDIA NVENC.

La decisión interna no debe requerir conocimiento técnico del usuario.

### RF-10 — NVIDIA NVENC

Cuando exista una ruta compatible y resulte beneficiosa, el sistema debe utilizar NVIDIA NVENC.

La optimización inicial estará enfocada en NVIDIA debido al hardware objetivo: RTX 3050 Laptop.

### RF-11 — Fallback CPU

Si NVENC no está disponible o no es adecuado, el sistema debe utilizar CPU.

### RF-12 — Modos de recursos

Debe existir:

#### Máximo rendimiento

Prioriza velocidad y permite mayor utilización de recursos.

#### Uso equilibrado

Busca reducir el impacto del procesamiento sobre el sistema.

### RF-13 — Resolución

El sistema no debe cambiar deliberadamente la resolución del video.

Debe conservar la resolución original cuando sea técnicamente posible.

### RF-14 — Orientación y FPS

Debe preservar orientación, relación de aspecto y FPS cuando la estrategia de procesamiento lo permita.

### RF-15 — Audio

El sistema debe intentar procesar codecs de audio compatibles con FFmpeg y evitar conversiones innecesarias.

### RF-16 — Nombre de salida

El resultado debe seguir el patrón:

```text
SilenCut_Avatar_<nombre_archivo_original>.mp4
```

Ejemplo:

```text
Cinnamon.mp4
→
SilenCut_Avatar_Cinnamon.mp4
```

### RF-17 — Carpeta de salida

Por defecto, el resultado debe guardarse en la misma carpeta del video original.

Debe existir una opción para cambiar la carpeta.

### RF-18 — Procesamiento único

El MVP debe procesar un solo video a la vez.

La arquitectura interna debe permitir una futura cola de procesamiento sin rediseñar completamente el motor.

### RF-19 — Progreso

Durante el procesamiento se debe mostrar:

- Etapa actual.
- Barra de progreso.
- Porcentaje.
- Tiempo transcurrido.
- Motor utilizado.

Ejemplo:

```text
✓ Analizando archivo
✓ Detectando silencios
● Generando video
○ Finalizando archivo

Motor: NVIDIA NVENC

██████████████░░░░ 72%
```

### RF-20 — Cancelación

El usuario debe poder cancelar un procesamiento activo.

La cancelación debe finalizar correctamente los procesos secundarios y limpiar archivos temporales.

### RF-21 — Resultado

Al finalizar debe mostrar:

- Duración original.
- Duración final.
- Tiempo eliminado.
- Tiempo de procesamiento.
- Nombre del archivo generado.
- Acceso para abrir el video.
- Acceso para abrir la carpeta.
- Opción para procesar otro video.

### RF-22 — Errores

Los errores deben mostrarse con mensajes comprensibles para el usuario.

No deben mostrarse únicamente mensajes crudos de FFmpeg.

### RF-23 — Logs

Solo cuando ocurra un error, SilentCut debe generar un log técnico local con información suficiente para diagnóstico.

Puede incluir:

- Fecha/hora.
- Versión de FFmpeg.
- Versión de FFprobe.
- Comando ejecutado.
- Error de FFmpeg.
- Configuración utilizada.
- Motor utilizado.

### RF-24 — Reintento

No debe existir reintento automático.

El usuario debe poder seleccionar manualmente **Reintentar**.

### RF-25 — Configuración persistente

Los cambios de configuración deben guardarse automáticamente.

Al volver a abrir la aplicación, se debe recuperar la última configuración.

### RF-26 — Restaurar recomendados

Debe existir un botón para restaurar los valores recomendados.

### RF-27 — Información técnica

La configuración avanzada puede mostrar únicamente información relevante para el procesamiento:

- FFmpeg.
- FFprobe.
- GPU.
- Disponibilidad de NVENC.
- Motor utilizado.

No se requiere un monitor general de hardware.

### RF-28 — Suspensión de Windows

Mientras haya un procesamiento activo, SilentCut debe solicitar temporalmente a Windows que mantenga el equipo activo.

Al finalizar, cancelar o producirse un error, debe liberar dicha solicitud.

No debe modificar permanentemente la configuración de energía.

### RF-29 — Apagado/reinicio

Si Windows intenta apagarse o reiniciarse durante un procesamiento activo, SilentCut debe mostrar una advertencia.

No debe bloquear permanentemente el apagado.

---

## 7. Interfaz de usuario

La interfaz debe ser minimalista, intuitiva y centrada en el flujo principal.

### Pantalla principal

Debe priorizar:

1. Seleccionar video.
2. Configurar detección.
3. Configurar recursos.
4. Configurar salida.
5. Procesar.

Conceptualmente:

```text
┌─────────────────────────────────────────────┐
│ 🎬 SilentCut                         ⚙ Ajustes│
│ Elimina silencios automáticamente            │
├─────────────────────────────────────────────┤
│                                             │
│       Arrastra tu video MP4 aquí            │
│                    o                        │
│             [ Seleccionar MP4 ]             │
│                                             │
├─────────────────────────────────────────────┤
│ CONFIGURACIÓN                                │
│                                             │
│ Preset:     ⭐ Recomendado                  │
│ Recursos:   ⚡ Máximo rendimiento           │
│                                             │
│ Salida: Misma carpeta                       │
│ [ Cambiar carpeta ]                         │
│                                             │
│          [ ✂ PROCESAR VIDEO ]              │
└─────────────────────────────────────────────┘
```

### Configuración avanzada

Los parámetros técnicos deben permanecer ocultos por defecto.

El objetivo es:

> Simple por defecto, potente cuando sea necesario.

---

## 8. Arquitectura técnica

### Arquitectura recomendada

Se utilizará una separación entre interfaz y motor de procesamiento.

```text
GUI
 │
 ▼
Application Controller
 │
 ▼
Processing Job / Worker
 │
 ▼
SilentCut Engine
 ├── Validator
 ├── FFprobe Service
 ├── Silence Detector
 ├── Segment Planner
 ├── Encoder Strategy
 ├── Progress Manager
 ├── Cancellation Manager
 └── Hardware Detection
 │
 ▼
FFmpeg
 ├── CPU
 └── NVIDIA NVENC
```

### Principio arquitectónico

Python debe funcionar principalmente como **orquestador**.

FFmpeg será el motor multimedia.

La GUI no debe procesar directamente frames de video.

---

## 9. Tecnologías

### Lenguaje

**Python**

### Multimedia

**FFmpeg**

### Inspección multimedia

**FFprobe**

### Detección

**FFmpeg `silencedetect`**

### GPU

**NVIDIA NVENC**

### Empaquetado

**PyInstaller**

### Instalación

Instalador Windows `.exe`.

La tecnología específica de GUI puede seleccionarse durante la implementación priorizando:

- rendimiento;
- estabilidad;
- facilidad de empaquetado;
- apariencia moderna;
- integración con Windows;
- mantenimiento.

---

## 10. Pipeline de procesamiento

El pipeline conceptual será:

```text
Video MP4
   │
   ▼
ffprobe
   │
   ├── duración
   ├── resolución
   ├── FPS
   ├── codecs
   └── streams
   │
   ▼
silencedetect
   │
   ▼
Intervalos de silencio
   │
   ▼
Segment Planner
   │
   ▼
Intervalos a conservar
   │
   ▼
Encoder Strategy
   │
   ├── Stream Copy si es viable
   ├── NVENC
   └── CPU
   │
   ▼
MP4 final
```

La estrategia debe minimizar:

- procesamiento duplicado;
- archivos temporales;
- recodificaciones innecesarias;
- lecturas repetidas;
- conversiones innecesarias.

---

## 11. Precisión de cortes

El sistema debe buscar un equilibrio entre:

- precisión;
- naturalidad;
- velocidad.

No se requiere precisión matemática de cada frame si eso aumenta significativamente el tiempo.

El resultado debe evitar:

- pérdida de palabras;
- pausas artificiales;
- clics;
- desincronización A/V;
- saltos visuales;
- frames duplicados o perdidos.

Los detalles de timestamps, keyframes y concatenación deben validarse mediante pruebas reales.

---

## 12. Rendimiento

El rendimiento es una prioridad principal del producto.

### Objetivo

Reducir al mínimo el tiempo entre:

```text
Cargar video
→
Procesar
→
Obtener MP4 final
```

### Principios

- Analizar audio una sola vez.
- Evitar preview previa.
- Evitar recodificaciones innecesarias.
- Aprovechar NVENC cuando aporte beneficio.
- Mantener CPU como fallback.
- Procesar en segundo plano.
- Evitar cargar el video completo en memoria desde Python.
- Minimizar archivos temporales.

### Benchmark obligatorio

Antes de fijar definitivamente el pipeline se deben comparar:

- Stream copy.
- CPU + libx264.
- NVIDIA + h264_nvenc.
- Estrategias de concatenación.
- Diferentes parámetros de calidad/velocidad.

Las métricas deben incluir:

- tiempo de análisis;
- tiempo de generación;
- tiempo total;
- duración final;
- precisión;
- sincronización;
- tamaño;
- uso de CPU;
- uso de GPU.

---

## 13. Hardware objetivo

El desarrollo estará principalmente orientado a:

**NVIDIA RTX 3050 Laptop**

No obstante, la aplicación debe funcionar sin NVENC mediante CPU.

La detección de GPU será automática.

No se requiere compatibilidad prioritaria con AMD o Intel en el MVP.

---

## 14. Instalación y distribución

La aplicación debe distribuirse mediante un instalador Windows.

Flujo:

```text
Setup.exe
   ↓
Instalación
   ↓
SilentCut
   ├── SilentCut.exe
   ├── ffmpeg.exe
   ├── ffprobe.exe
   ├── resources
   └── configuración
```

Debe crearse un acceso directo en el escritorio.

La aplicación no debe requerir abrir VS Code, terminal o entorno de desarrollo para ejecutarse.

El usuario debe poder abrir SilentCut directamente desde Windows.

---

## 15. Costos

La solución debe evitar servicios de pago.

### Costos recurrentes

Objetivo:

**$0**

No se requiere:

- servidor;
- API;
- hosting;
- base de datos cloud;
- procesamiento cloud;
- API de IA;
- almacenamiento remoto.

Los costos reales potenciales estarán asociados únicamente al equipo local y, si corresponde, a licencias/distribución de componentes que se deberán verificar antes de publicar la aplicación.

---

## 16. Privacidad

Los videos deben permanecer localmente en el equipo.

SilentCut no debe subir videos a servidores externos.

No se requiere cuenta de usuario.

No se requiere almacenamiento remoto.

---

## 17. Seguridad

El sistema debe:

- validar rutas y archivos;
- utilizar procesos externos de forma controlada;
- evitar ejecutar comandos arbitrarios provenientes del nombre del archivo;
- manejar correctamente rutas con espacios y caracteres especiales;
- limpiar archivos temporales;
- conservar el archivo original intacto.

---

## 18. Manejo de archivos temporales

Los archivos temporales deben:

- utilizar una carpeta temporal controlada;
- tener nombres únicos;
- eliminarse después de completar correctamente;
- eliminarse al cancelar;
- limpiarse después de errores cuando sea seguro hacerlo.

El video original nunca debe modificarse destructivamente.

---

## 19. Estados de la aplicación

Estados principales:

```text
EMPTY
   ↓
FILE_SELECTED
   ↓
READY
   ↓
ANALYZING
   ↓
DETECTING
   ↓
PROCESSING
   ↓
COMPLETED
```

Estados alternativos:

```text
READY → ERROR → RETRY
```

```text
PROCESSING → CANCELLED
```

---

## 20. Criterios de aceptación del MVP

### CA-01

El usuario puede cargar un `.mp4` mediante botón.

### CA-02

El usuario puede arrastrar un `.mp4` a la aplicación.

### CA-03

El sistema rechaza archivos no compatibles.

### CA-04

El sistema detecta silencios utilizando la primera pista de audio.

### CA-05

El usuario puede utilizar el preset recomendado.

### CA-06

El usuario puede seleccionar presets agresivo y conservador.

### CA-07

El usuario puede modificar parámetros mediante Personalizado.

### CA-08

El sistema genera un único `.mp4`.

### CA-09

El nombre generado sigue:

```text
SilenCut_Avatar_<nombre>.mp4
```

### CA-10

La salida se guarda en la misma carpeta por defecto.

### CA-11

El usuario puede cambiar la carpeta de salida.

### CA-12

La interfaz permanece responsive durante el procesamiento.

### CA-13

Se muestra progreso y etapa actual.

### CA-14

Se muestra CPU/NVENC como motor utilizado.

### CA-15

La resolución original se conserva.

### CA-16

El procesamiento puede cancelarse.

### CA-17

Los errores no modifican el archivo original.

### CA-18

Los errores generan logs técnicos.

### CA-19

La configuración se conserva entre ejecuciones.

### CA-20

Existe restauración de valores recomendados.

### CA-21

Windows no entra en suspensión durante un procesamiento activo.

### CA-22

El usuario recibe una advertencia ante apagado/reinicio.

### CA-23

La aplicación puede instalarse mediante `Setup.exe`.

### CA-24

El usuario puede abrir SilentCut desde un acceso directo del escritorio.

---

## 21. Roadmap futuro

### V1.1

Posibles mejoras:

- Procesamiento por lotes.
- Cola de videos.
- Historial opcional.
- Mayor control de parámetros.

### V2

Posibles mejoras:

- Detección avanzada de voz.
- Métodos alternativos de detección.
- Compatibilidad ampliada de aceleración hardware.
- Presets específicos para distintos tipos de contenido.

Estas funcionalidades no deben retrasar el MVP.

---

## 22. Decisiones de producto consolidadas

| Decisión | Estado |
|---|---|
| Aplicación local | Aprobado |
| Windows | Aprobado |
| Solo MP4 | Aprobado |
| Python | Aprobado |
| FFmpeg | Aprobado |
| FFprobe | Aprobado |
| silencedetect | Aprobado |
| NVIDIA/NVENC | Aprobado |
| RTX 3050 como hardware objetivo | Aprobado |
| CPU fallback | Aprobado |
| Drag & Drop | Aprobado |
| Un video por operación | Aprobado |
| Sin preview | Aprobado |
| Sin historial | Aprobado |
| Configuración persistente | Aprobado |
| Carpeta original por defecto | Aprobado |
| Nombre `SilenCut_Avatar_...` | Aprobado |
| Presets | Aprobado |
| Personalizado | Aprobado |
| Progreso + etapa | Aprobado |
| Logs solo ante error | Aprobado |
| Sin reintento automático | Aprobado |
| Bloqueo temporal de suspensión | Aprobado |
| Advertencia de apagado | Aprobado |
| Setup.exe | Aprobado |
| Acceso directo escritorio | Aprobado |
| Procesamiento batch | Futuro |
| IA | Fuera del MVP |
| Servidor/API | Fuera del MVP |
| Servicios pagos | Fuera del MVP |

---

## 23. Principio rector

SilentCut debe seguir una regla fundamental:

> **Máxima eficiencia con la mínima complejidad necesaria.**

La aplicación no debe intentar convertirse en un editor de video completo. Su función es específica:

```text
VIDEO
  ↓
DETECTAR SILENCIOS
  ↓
ELIMINAR SILENCIOS
  ↓
GENERAR MP4
```

La complejidad técnica debe permanecer detrás de la interfaz.

El usuario debe percibir una aplicación sencilla:

> **Cargar → Procesar → Obtener video.**

Mientras internamente SilentCut se encarga de seleccionar la estrategia de procesamiento más adecuada para conseguir el mejor equilibrio entre velocidad, precisión y calidad.
