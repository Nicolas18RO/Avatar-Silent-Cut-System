import json
from pathlib import Path

import pytest

from app.application.services.config_service import AppConfig, ConfigService
from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset


@pytest.fixture
def defaults_file(tmp_path: Path) -> Path:
    path = tmp_path / "defaults.json"
    path.write_text(
        json.dumps(
            {
                "silence_preset": "recommended",
                "performance_mode": "balanced",
                "silence_threshold_db": -30.0,
                "minimum_silence_duration": 0.5,
                "pre_margin": 0.1,
                "post_margin": 0.1,
                "output_directory": None,
                "prevent_sleep": True,
            }
        ),
        encoding="utf-8",
    )
    return path


@pytest.fixture
def config_service(tmp_path: Path, defaults_file: Path) -> ConfigService:
    user_path = tmp_path / "SilentCut" / "config.json"
    return ConfigService(user_config_path=user_path, defaults_path=defaults_file)


def test_load_creates_user_config_when_missing(config_service: ConfigService) -> None:
    config = config_service.load()
    assert config.silence_preset is SilencePreset.RECOMMENDED
    assert config_service.user_config_path.exists()


def test_save_and_reload_round_trip(config_service: ConfigService) -> None:
    updated = AppConfig(
        silence_preset=SilencePreset.AGGRESSIVE,
        performance_mode=PerformanceMode.MAXIMUM,
        silence_threshold_db=-35.0,
        minimum_silence_duration=0.3,
        pre_margin=0.05,
        post_margin=0.05,
        output_directory="D:/output",
        prevent_sleep=False,
    )
    config_service.save(updated)
    loaded = config_service.load()
    assert loaded == updated


def test_corrupt_config_falls_back_to_defaults(
    config_service: ConfigService,
    defaults_file: Path,
) -> None:
    config_service.user_config_path.parent.mkdir(parents=True, exist_ok=True)
    config_service.user_config_path.write_text("{not valid json", encoding="utf-8")
    config = config_service.load()
    assert config.silence_preset is SilencePreset.RECOMMENDED
    saved = json.loads(config_service.user_config_path.read_text(encoding="utf-8"))
    assert saved["silence_preset"] == "recommended"


def test_restore_defaults(config_service: ConfigService) -> None:
    config_service.save(
        AppConfig(
            silence_preset=SilencePreset.CUSTOM,
            performance_mode=PerformanceMode.MAXIMUM,
            silence_threshold_db=-40.0,
            minimum_silence_duration=1.0,
            pre_margin=0.2,
            post_margin=0.2,
            output_directory="C:/tmp",
            prevent_sleep=False,
        )
    )
    restored = config_service.restore_defaults()
    assert restored.silence_preset is SilencePreset.RECOMMENDED
    assert restored.performance_mode is PerformanceMode.BALANCED


def test_to_processing_settings(config_service: ConfigService) -> None:
    config = config_service.load_defaults()
    settings = config.to_processing_settings()
    assert settings.preset is SilencePreset.RECOMMENDED
    assert settings.silence_threshold_db == -30.0
