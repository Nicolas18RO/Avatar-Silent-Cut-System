from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MediaInfo:
    path: str
    duration: float
    width: int
    height: int
    fps: float
    video_codec: str
    audio_codec: str | None
    has_audio: bool
