from __future__ import annotations


def user_error_title() -> str:
    return "No se pudo procesar el video"


def user_error_body(message: str) -> str:
    lowered = message.lower()

    if "no space" in lowered or "disk full" in lowered or "espacio" in lowered:
        return (
            "No hay espacio suficiente en disco para generar el video de salida.\n\n"
            "Libera espacio en la carpeta de destino e inténtalo de nuevo."
        )
    if "timed out" in lowered or "timeout" in lowered:
        return (
            "El procesamiento tardó demasiado y se detuvo.\n\n"
            "Prueba con un video más corto o con el modo de uso equilibrado."
        )
    if "cancel" in lowered or "cancelad" in lowered:
        return "El procesamiento fue cancelado."
    if (
        "unknown encoder" in lowered
        or "encoder not found" in lowered
        or "incompatible encoder" in lowered
    ):
        return (
            "El encoder de video no es compatible con esta versión de FFmpeg.\n\n"
            "Actualiza FFmpeg o reinstala SilentCut con los binarios incluidos."
        )
    if (
        "amf" in lowered
        or "amfrt" in lowered
        or "amd" in lowered
        or "radeon" in lowered
    ):
        return (
            "La GPU AMD o su driver no están disponibles para AMF.\n\n"
            "SilentCut intentó usar la CPU (libx264) como alternativa. "
            "Si el error continúa, actualiza el driver de AMD o usa otro equipo."
        )
    if (
        "qsv" in lowered
        or "mfx" in lowered
        or "quick sync" in lowered
        or "intel" in lowered
    ):
        return (
            "La GPU Intel o su driver no están disponibles para Quick Sync.\n\n"
            "SilentCut intentó usar la CPU (libx264) como alternativa. "
            "Si el error continúa, actualiza el driver de Intel o usa otro equipo."
        )
    if (
        "nvenc" in lowered
        or "nvcuda" in lowered
        or "nvidia" in lowered
        or "cuda" in lowered
        or "no capable devices" in lowered
        or "gpu" in lowered
    ):
        return (
            "La GPU NVIDIA o su driver no están disponibles para NVENC.\n\n"
            "SilentCut intentó usar la CPU (libx264) como alternativa. "
            "Si el error continúa, actualiza el driver de NVIDIA o usa otro equipo."
        )
    if (
        "ffmpeg not found" in lowered
        or "ffprobe not found" in lowered
        or "no se encontró ffmpeg" in lowered
        or "no está disponible" in lowered
        or "no module named" in lowered
    ):
        return (
            "No se encontró FFmpeg o FFprobe.\n\n"
            "Reinstala SilentCut con los binarios incluidos o instala FFmpeg en el sistema."
        )
    if "audio" in lowered or "pista" in lowered:
        return (
            "El archivo no tiene una pista de audio utilizable.\n\n"
            "SilentCut necesita audio para detectar silencios."
        )
    if (
        ".mp4" in lowered
        or "extension" in lowered
        or "formato" in lowered
        or "corrupt" in lowered
        or "invalid data" in lowered
        or "moov atom" in lowered
        or "no se pudo leer el archivo" in lowered
    ):
        return "Solo se admiten archivos .mp4 válidos y legibles."
    if "no existe" in lowered or "not found" in lowered or "exist" in lowered:
        return "No se encontró el archivo seleccionado."
    if "permission" in lowered or "permiso" in lowered:
        return "No hay permisos suficientes para leer o escribir el archivo."
    if "ffmpeg" in lowered or "ffprobe" in lowered:
        return (
            "FFmpeg no pudo generar el video.\n\n"
            "Verifica que el video no esté corrupto y que haya espacio en disco."
        )

    return (
        "Ocurrió un error durante el procesamiento.\n\n"
        f"Detalle: {message}"
    )
