from __future__ import annotations

from pathlib import Path


class OutputService:
    OUTPUT_PREFIX = "SilenCut_Avatar_"

    def resolve_output_path(
        self,
        input_path: str | Path,
        output_directory: str | Path | None = None,
    ) -> Path:
        source = Path(input_path)
        directory = Path(output_directory) if output_directory else source.parent
        directory.mkdir(parents=True, exist_ok=True)

        base_name = f"{self.OUTPUT_PREFIX}{source.stem}.mp4"
        candidate = directory / base_name
        if not candidate.exists():
            return candidate

        counter = 1
        while True:
            numbered = directory / f"{self.OUTPUT_PREFIX}{source.stem} ({counter}).mp4"
            if not numbered.exists():
                return numbered
            counter += 1
