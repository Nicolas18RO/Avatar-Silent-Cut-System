# Changelog

All notable changes to SilentCut are documented here, in [Keep a Changelog](https://keepachangelog.com/) style.

## [SilentCut 0.1.1] - 2026-12-12

Post-audit hardening for the SilentCut desktop app.

### Fixed
- **Encoder detection:** `h264_nvenc` now requires a real initialization probe, not only presence in `ffmpeg -encoders`. Machines without an NVIDIA GPU or with an old driver fall back to `libx264` instead of failing.
- **Runtime fallback:** a real hardware-encoder failure discards the partial temp file, marks that encoder unusable, and retries the next operational encoder (NVENC → QSV → AMF → CPU). One attempt per encoder, no loops; the final CPU error is surfaced. Stream-copy failures retry with CPU.
- **GUI startup:** the encoder probe runs in a `QThread`; startup no longer blocks on FFmpeg and probe failures do not close the window.
- **Logs:** entries now record pipeline stage, selected/failed/final encoder, fallback use and reason, exit code, and a sanitized FFmpeg command. User messages distinguish missing FFmpeg, incompatible encoder, GPU/driver failure, encoding error, invalid input, disk full, timeout, and cancellation.
- **Build portability:** `SilentCut.spec` resolves paths from `SPECPATH`; `scripts/build.py` fails when FFmpeg, FFprobe, config, or icons are missing and verifies the bundle before packaging an installer.
- **Output validation:** the temporary MP4 is probed before moving it to the final path, so invalid containers never become final outputs.
- **Benchmark:** hardware-encoder failures are recorded as unavailable and no longer abort the `libx264` run.

### Added
- **Intel Quick Sync (QSV):** `h264_qsv` is now a supported hardware encoder. Selection order is stream copy → NVENC → QSV → AMF → `libx264`; NVENC keeps priority. QSV is confirmed with the same runtime initialization probe as NVENC, not by `ffmpeg -encoders`.
- **QSV fallback:** a real QSV failure discards the partial temp file, marks QSV unusable for later jobs, and tries the next operational encoder.
- **AMD AMF:** `h264_amf` support with runtime initialization probe, cached capability, and its own parameters (`-quality`, `-rc cqp`, `-qp_i/-qp_p/-qp_b`). Not physically validated on AMD hardware in this environment.
- **Hardware cascade fallback:** NVENC, QSV, and AMF failures move to the next operational encoder; each encoder is attempted at most once per job.
- **Benchmark artifacts:** encoded samples are kept in `<output>/artifacts/` so results can be reviewed and compared after the run.
- Unit tests for runtime encoder probing, NVENC/QSV/AMF/stream-copy fallback, partial cleanup, GUI startup without hardware, structured logs, portable build config, and benchmark continuation.
- Integration tests that prefer the bundled FFmpeg and verify CPU/QSV encoding and AMF capability reporting with synthetic media.
