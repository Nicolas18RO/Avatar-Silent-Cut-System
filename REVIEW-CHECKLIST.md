# Review Checklist

Do not mark work complete until the relevant checks pass.

## Basic Checks

- [ ] Diff is focused on the requested task.
- [ ] No unrelated files were rewritten.
- [ ] No secrets, tokens, private logs, or production exports were exposed.
- [ ] Protected areas were not changed without approval.
- [ ] Tests/typecheck/build passed or failures are explained.
- [ ] UI changes were checked in a browser/device when applicable.

## Security

- [ ] Dependencies audited (`npm audit` or equivalent) — no unaddressed high-severity findings.
- [ ] All user input is validated and sanitized at the boundary (forms, API payloads, URL params).
- [ ] Auth-protected routes and actions were tested while logged out.
- [ ] Rate limiting (or equivalent abuse protection) considered for public endpoints.

## AI Checks

Use only if AI, MCP, tool calls, RAG, local models, or builders are involved.

- [ ] Model-visible data is documented.
- [ ] Retrieved docs/web/issues/uploads/tool output are treated as untrusted data.
- [ ] Risky actions require approval.
- [ ] Direct, bad/indirect, auth-required, failure, and tool/action checks passed.
- [ ] Logs/traces do not expose secrets or customer data.
- [ ] Provider retention/training settings were checked before launch.
- [ ] Builder output passed export, local build, secrets, auth/RLS, and rollback review.

## SilentCut Media/Build Checks

- [ ] NVENC, QSV and AMF are confirmed by a runtime probe, not only by `ffmpeg -encoders`.
- [ ] A failed hardware encode moves to the next operational encoder and keeps the real final error.
- [ ] Each hardware encoder is attempted at most once per job; CPU is the last resort.
- [ ] Cancellation does not leave partial outputs, temp workspaces, or orphan FFmpeg processes.
- [ ] The original file is never modified or overwritten.
- [ ] Logs identify stage, selected/failed/final encoder, fallback reason, and exit code.
- [ ] The temp MP4 is probed before it is moved to the final path.
- [ ] `SilentCut.spec` has no absolute developer-machine paths.
- [ ] `scripts/build.py` fails instead of producing an incomplete bundle.
- [ ] Real-hardware validation (NVIDIA, Intel/AMD-only, old driver) is reported as pending when not performed.

## Final Evidence

The final response should include:

- Files changed
- Commands run
- Test/build/browser results
- AI/tool eval results, if applicable
- Remaining risks
