from dataclasses import dataclass

from app.domain.enums.encoder_mode import EncoderMode


@dataclass(frozen=True, slots=True)
class EncoderSelection:
    mode: EncoderMode
    video_encoder: str
    video_args: tuple[str, ...]
    audio_encoder: str
    audio_args: tuple[str, ...]
