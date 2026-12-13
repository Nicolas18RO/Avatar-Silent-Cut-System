from pathlib import Path

import pytest

from app.infrastructure.ffmpeg.ffmpeg_service import FFmpegService, clear_encoder_caches
from app.infrastructure.ffmpeg.subprocess_runner import ProcessResult

_ENCODER_LIST = """
 V....D h264_nvenc           NVIDIA NVENC H.264 encoder (codec h264)
 V..... h264_qsv             H.264 / AVC / MPEG-4 AVC (Intel Quick Sync Video acceleration)
 V....D h264_amf             AMD AMF H.264 Encoder (codec h264)
 V....D libx264              libx264 H.264 / AVC (codec h264)
"""


class FakeRunner:
    def __init__(
        self,
        *,
        encoder_list: str = _ENCODER_LIST,
        probe_returncode: int = 0,
        probe_stderr: str = "",
        probe_exception: Exception | None = None,
    ) -> None:
        self.encoder_list = encoder_list
        self.probe_returncode = probe_returncode
        self.probe_stderr = probe_stderr
        self.probe_exception = probe_exception
        self.commands: list[list[str]] = []

    def run(self, command, **_kwargs) -> ProcessResult:
        args = list(command)
        self.commands.append(args)
        if "-encoders" in args:
            return ProcessResult(returncode=0, stdout=self.encoder_list, stderr="")
        if self.probe_exception is not None:
            raise self.probe_exception
        return ProcessResult(
            returncode=self.probe_returncode,
            stdout="",
            stderr=self.probe_stderr,
        )


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    clear_encoder_caches()
    yield
    clear_encoder_caches()


def _service(tmp_path: Path, runner: FakeRunner) -> FFmpegService:
    ffmpeg = tmp_path / "ffmpeg.exe"
    ffmpeg.write_bytes(b"")
    return FFmpegService(runner=runner, ffmpeg_path=ffmpeg)


def test_has_encoder_only_checks_compiled_list(tmp_path: Path) -> None:
    runner = FakeRunner()
    service = _service(tmp_path, runner)

    assert service.has_encoder("h264_nvenc") is True
    assert all("-encoders" in command for command in runner.commands)


def test_has_operational_encoder_false_when_listed_but_probe_fails(tmp_path: Path) -> None:
    runner = FakeRunner(
        probe_returncode=1,
        probe_stderr="Cannot load nvcuda.dll\nNo capable devices found",
    )
    service = _service(tmp_path, runner)

    assert service.has_operational_encoder("h264_nvenc") is False
    assert service.encoder_probe_detail("h264_nvenc") == "Cannot load nvcuda.dll"


def test_probe_detail_prefers_root_cause_over_muxer_noise(tmp_path: Path) -> None:
    runner = FakeRunner(
        probe_returncode=1,
        probe_stderr=(
            "[h264_nvenc] Cannot load nvcuda.dll\n"
            "[out#0/null] Nothing was written into output file\n"
        ),
    )
    service = _service(tmp_path, runner)

    assert service.has_operational_encoder("h264_nvenc") is False
    assert service.encoder_probe_detail("h264_nvenc") == "[h264_nvenc] Cannot load nvcuda.dll"


def test_amf_listed_but_not_operational_reports_driver_cause(tmp_path: Path) -> None:
    runner = FakeRunner(
        probe_returncode=1,
        probe_stderr=(
            "[AMF @ 000001] DLL amfrt64.dll failed to open\n"
            "[h264_amf @ 000002] Failed to create hardware device context (AMF)\n"
            "[vost#0:0/h264_amf @ 000003] Error while opening encoder\n"
        ),
    )
    service = _service(tmp_path, runner)

    assert service.has_encoder("h264_amf") is True
    assert service.has_operational_encoder("h264_amf") is False
    assert service.encoder_probe_detail("h264_amf") == (
        "[AMF @ 000001] DLL amfrt64.dll failed to open"
    )


def test_amf_operational_when_probe_succeeds(tmp_path: Path) -> None:
    runner = FakeRunner(probe_returncode=0)
    service = _service(tmp_path, runner)

    assert service.has_operational_encoder("h264_amf") is True
    assert service.encoder_probe_detail("h264_amf") is None


def test_probe_result_is_cached_per_encoder(tmp_path: Path) -> None:
    runner = FakeRunner(probe_returncode=1)
    service = _service(tmp_path, runner)

    assert service.has_operational_encoder("h264_amf") is False
    calls_after_first = len(runner.commands)
    assert service.has_operational_encoder("h264_amf") is False
    assert len(runner.commands) == calls_after_first
    assert service.has_operational_encoder("h264_nvenc") is False
    assert len(runner.commands) > calls_after_first


def test_has_operational_encoder_true_when_probe_succeeds(tmp_path: Path) -> None:
    runner = FakeRunner(probe_returncode=0)
    service = _service(tmp_path, runner)

    assert service.has_operational_encoder("h264_nvenc") is True
    assert service.encoder_probe_detail("h264_nvenc") is None


def test_has_operational_encoder_false_when_probe_times_out(tmp_path: Path) -> None:
    runner = FakeRunner(probe_exception=TimeoutError("timed out"))
    service = _service(tmp_path, runner)

    assert service.has_operational_encoder("h264_nvenc") is False
    detail = service.encoder_probe_detail("h264_nvenc")
    assert detail is not None
    assert "timed out" in detail


def test_has_operational_encoder_false_when_probe_cannot_start(tmp_path: Path) -> None:
    runner = FakeRunner(probe_exception=FileNotFoundError("missing ffmpeg"))
    service = _service(tmp_path, runner)

    assert service.has_operational_encoder("h264_nvenc") is False


def test_probe_result_is_cached(tmp_path: Path) -> None:
    runner = FakeRunner(probe_returncode=1)
    service = _service(tmp_path, runner)

    assert service.probe_encoder_operational("h264_nvenc") is False
    calls_after_first = len(runner.commands)
    assert service.probe_encoder_operational("h264_nvenc") is False
    assert len(runner.commands) == calls_after_first


def test_clear_encoder_caches_allows_fresh_probe(tmp_path: Path) -> None:
    runner = FakeRunner(probe_returncode=1)
    service = _service(tmp_path, runner)

    assert service.probe_encoder_operational("h264_nvenc") is False
    calls_after_first = len(runner.commands)

    clear_encoder_caches()
    runner.probe_returncode = 0
    assert service.probe_encoder_operational("h264_nvenc") is True
    assert len(runner.commands) > calls_after_first
