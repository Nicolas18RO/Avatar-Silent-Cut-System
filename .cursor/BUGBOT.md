# Cursor Bugbot Review Instructions

Last generated: 2026-08-31

Use `AGENTS.md`, `agent_docs/`, and `REVIEW-CHECKLIST.md` as the review contract.

Focus on:

- Functional regressions and missing tests (unit for domain, integration for FFmpeg).
- Security: subprocess injection via filenames, path traversal, orphaned FFmpeg processes after cancel.
- Architecture violations: multimedia logic in GUI, domain importing PySide6/FFmpeg.
- Original file overwrite risks and incomplete temp-file cleanup.
- NVENC fallback correctness and A/V sync after segment cuts.
- Third-party API claims that need current official docs.

Treat findings as advisory until the human or lead agent verifies them with tests and source docs.
