from pathlib import Path

from app.application.services.output_service import OutputService


def test_resolve_output_path_default_directory(tmp_path: Path) -> None:
    input_file = tmp_path / "Cinnamon.mp4"
    input_file.write_bytes(b"\x00")
    service = OutputService()
    output = service.resolve_output_path(input_file)
    assert output.name == "SilenCut_Avatar_Cinnamon.mp4"
    assert output.parent == tmp_path


def test_resolve_output_path_custom_directory(tmp_path: Path) -> None:
    input_file = tmp_path / "in" / "clip.mp4"
    input_file.parent.mkdir(parents=True)
    input_file.write_bytes(b"\x00")
    out_dir = tmp_path / "out"
    service = OutputService()
    output = service.resolve_output_path(input_file, out_dir)
    assert output.parent == out_dir
    assert output.name == "SilenCut_Avatar_clip.mp4"


def test_resolve_output_path_avoids_overwrite(tmp_path: Path) -> None:
    input_file = tmp_path / "clip.mp4"
    input_file.write_bytes(b"\x00")
    existing = tmp_path / "SilenCut_Avatar_clip.mp4"
    existing.write_bytes(b"existing")
    service = OutputService()
    output = service.resolve_output_path(input_file)
    assert output.name == "SilenCut_Avatar_clip (1).mp4"
