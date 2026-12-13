from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.processing_settings import ProcessingSettings


@dataclass(frozen=True, slots=True)
class AppConfig:
    silence_preset: SilencePreset
    performance_mode: PerformanceMode
    silence_threshold_db: float
    minimum_silence_duration: float
    pre_margin: float
    post_margin: float
    output_directory: str | None
    prevent_sleep: bool

    def to_processing_settings(self) -> ProcessingSettings:
        return ProcessingSettings(
            silence_threshold_db=self.silence_threshold_db,
            minimum_silence_duration=self.minimum_silence_duration,
            pre_margin=self.pre_margin,
            post_margin=self.post_margin,
            preset=self.silence_preset,
            performance_mode=self.performance_mode,
            output_directory=self.output_directory,
            prevent_sleep=self.prevent_sleep,
        )

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["silence_preset"] = self.silence_preset.value
        data["performance_mode"] = self.performance_mode.value
        return data

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> AppConfig:
        def _float(key: str) -> float:
            value = data[key]
            if isinstance(value, (int, float, str)):
                return float(value)
            msg = f"Expected numeric value for {key}"
            raise TypeError(msg)

        return cls(
            silence_preset=SilencePreset(str(data["silence_preset"])),
            performance_mode=PerformanceMode(str(data["performance_mode"])),
            silence_threshold_db=_float("silence_threshold_db"),
            minimum_silence_duration=_float("minimum_silence_duration"),
            pre_margin=_float("pre_margin"),
            post_margin=_float("post_margin"),
            output_directory=(
                None if data.get("output_directory") is None else str(data["output_directory"])
            ),
            prevent_sleep=bool(data.get("prevent_sleep", True)),
        )


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _default_config_path() -> Path:
    return _project_root() / "config" / "defaults.json"


def _default_user_config_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "SilentCut" / "config.json"
    return Path.home() / ".silentcut" / "config.json"


class ConfigService:
    def __init__(
        self,
        user_config_path: Path | None = None,
        defaults_path: Path | None = None,
    ) -> None:
        self._user_config_path = user_config_path or _default_user_config_path()
        self._defaults_path = defaults_path or _default_config_path()

    @property
    def user_config_path(self) -> Path:
        return self._user_config_path

    def load_defaults(self) -> AppConfig:
        return self._load_from_file(self._defaults_path)

    def load(self) -> AppConfig:
        if not self._user_config_path.exists():
            config = self.load_defaults()
            self.save(config)
            return config

        try:
            return self._load_from_file(self._user_config_path)
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
            config = self.load_defaults()
            self.save(config)
            return config

    def save(self, config: AppConfig) -> None:
        self._user_config_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(config.to_dict(), indent=2)
        self._user_config_path.write_text(payload, encoding="utf-8")

    def restore_defaults(self) -> AppConfig:
        config = self.load_defaults()
        self.save(config)
        return config

    def _load_from_file(self, path: Path) -> AppConfig:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            msg = f"Config file must contain a JSON object: {path}"
            raise ValueError(msg)
        return AppConfig.from_dict(raw)
