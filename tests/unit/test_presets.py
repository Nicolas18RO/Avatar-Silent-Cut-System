from app.domain.enums.performance_mode import PerformanceMode
from app.domain.enums.silence_preset import SilencePreset
from app.domain.models.processing_settings import ProcessingSettings
from app.domain.rules.presets import preset_detection_params, resolve_detection_settings


def _base_settings(**overrides: object) -> ProcessingSettings:
    defaults = {
        "silence_threshold_db": -40.0,
        "minimum_silence_duration": 1.0,
        "pre_margin": 0.2,
        "post_margin": 0.2,
        "preset": SilencePreset.RECOMMENDED,
        "performance_mode": PerformanceMode.BALANCED,
        "output_directory": None,
        "prevent_sleep": True,
    }
    defaults.update(overrides)
    return ProcessingSettings(**defaults)  # type: ignore[arg-type]


def test_recommended_preset_overrides_manual_values() -> None:
    settings = _base_settings(preset=SilencePreset.RECOMMENDED)
    resolved = resolve_detection_settings(settings)
    params = preset_detection_params(SilencePreset.RECOMMENDED)
    assert params is not None
    assert resolved.silence_threshold_db == params.silence_threshold_db
    assert resolved.minimum_silence_duration == params.minimum_silence_duration
    assert resolved.pre_margin == params.pre_margin
    assert resolved.post_margin == params.post_margin
    assert resolved.performance_mode is PerformanceMode.BALANCED


def test_aggressive_preset_is_more_sensitive_than_conservative() -> None:
    aggressive = preset_detection_params(SilencePreset.AGGRESSIVE)
    conservative = preset_detection_params(SilencePreset.CONSERVATIVE)
    assert aggressive is not None
    assert conservative is not None
    assert aggressive.silence_threshold_db < conservative.silence_threshold_db
    assert aggressive.minimum_silence_duration < conservative.minimum_silence_duration


def test_custom_preset_keeps_manual_values() -> None:
    settings = _base_settings(
        preset=SilencePreset.CUSTOM,
        silence_threshold_db=-22.0,
        minimum_silence_duration=0.7,
        pre_margin=0.12,
        post_margin=0.08,
    )
    resolved = resolve_detection_settings(settings)
    assert resolved.silence_threshold_db == -22.0
    assert resolved.minimum_silence_duration == 0.7
    assert resolved.pre_margin == 0.12
    assert resolved.post_margin == 0.08
