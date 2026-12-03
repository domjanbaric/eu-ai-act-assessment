# Changelog

All notable changes to **eu-ai-act-assessment** are documented in this file.

## [0.2.1] - 2026-12-03

### Improved
- Calibrated `skills/eu-ai-act/SKILL.md`, `resources/gap-assessment-report.md`, and `references/transparency-art50.md` based on real-world dogfooding across contrasting production codebases: strictly separates **Mandatory Legal Obligations (Confirmed Tier)**, **Conditional Legal Blockers (Borderline Tier)**, and **Recommended Engineering Hardening**, adds explicit audit scope/assumptions tracking, and clarifies Art. 50(1) UI disclosure vs. optional API headers.
- Ignored local `linkedin/` marketing assets directory in `.gitignore`.

## [0.2.0] - 2026-11-28

### Added
- **Standards-first modern-stack integrations (`integrations/`):**
  - OpenTelemetry GenAI `EuAiActSpanProcessor` (Python & TypeScript) with Art. 12/19 attributes, raw prompt redaction/hashing, and WORM retention guidance.
  - C2PA Content Credentials signing recipes (`c2pa-python` / `c2pa-node`) using official IPTC `trainedAlgorithmicMedia` assertions for Art. 50(2).
  - OpenFeature fail-closed `OpenFeatureKillSwitchStore` adapter + LangGraph `interrupt()` and Temporal HITL blueprints for Art. 14.
  - Ready-to-run Promptfoo EU AI Act red-team & bias CI gate (`promptfooconfig.eu-ai-act.yaml`) for Arts. 5, 9, 10, 15, and 50.
  - Plug-and-play Next.js + Vercel AI SDK, FastAPI ASGI middleware, and Langfuse tagging recipes.
- **New toolkit modules (Python & TypeScript parity):**
  - Art. 73 `SeriousIncidentTracker` with automatic 2 / 10 / 15-day statutory deadline calculation and EU authority notification drafts.
  - Art. 9 & 15 `evaluate_release_gate` / `evaluateReleaseGate` pre-release threshold gate.
  - Zero-dependency CI/CD verifier CLIs (`verify-log`, `check-model`, `check-evals`).
  - Runnable end-to-end Python and TypeScript demos (`examples/`).

### Fixed & Hardened
- Fixed PII redaction precedence and added Luhn validation for payment cards + stricter phone matching to prevent trailing digit leaks and numeric ID false positives.
- Normalized canonical JSON across Python and TypeScript (verified by automated cross-language hash-chain tests).
- Added multi-process file locking (`fcntl.flock` / exclusive lockfile + `fsync`), pluggable `AuditSink`, cryptographic segment rotation, and Art. 19 180-day retention guards.
- Added persistent `VersionRegistry` with Annex IV §6 changelog export, 9 EU locales + ASGI/WSGI/Express/Fetch transparency middleware, and persistent `DecisionStore` / `KillSwitchStore` with terminal state locking and Art. 14(4)(d) post-hoc decision reversal.
- Added strict TypeScript `tsc --noEmit` checking (including `@types/node`) and local Markdown link verification to GitHub Actions CI.

## [0.1.0] - 2026-11-28

### Added
- Initial release of the unified `eu-ai-act` Agent Skill (`SKILL.md`, 7 modular legal reference files, 4 compliance doc templates), plain-English developer guide, language-agnostic toolkit specs, and zero-dependency Python & TypeScript core packages.
