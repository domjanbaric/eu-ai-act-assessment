# EU AI Act Engineering Toolkits

This directory provides two layers so the **`eu-ai-act` Agent Skill** works across **any programming language**:

1. **Language-Agnostic Engineering Specs (`specs/`)** — Compact, testable contracts for each compliance control. If your project is written in Go, Rust, Java, C#, Ruby, or PHP, the AI agent reads the spec and generates an idiomatic, tested module directly in your codebase.
2. **Zero-Dependency Reference Toolkits (`python/` and `typescript/`)** — Production-ready, framework-agnostic libraries with CLI verifiers covering the most common AI/ML and web stacks out of the box.

## Available Controls

| Control | Spec (Any Language) | Python (`eu_ai_act_kit`) | TypeScript (`@eu-ai-act-kit/core`) | Legal Basis |
| :--- | :--- | :--- | :--- | :--- |
| **Logging & Traceability** | [logging-traceability.md](specs/logging-traceability.md) | `eu_ai_act_kit.logging` | `src/logging.ts` | Art. 12, Art. 19 |
| **Versioning & Lineage** | [versioning-lineage.md](specs/versioning-lineage.md) | `eu_ai_act_kit.versioning` | `src/versioning.ts` | Art. 11, Art. 12, Annex IV |
| **Transparency & Disclosure** | [transparency-disclosure.md](specs/transparency-disclosure.md) | `eu_ai_act_kit.transparency` | `src/transparency.ts` | Art. 50 |
| **Human Oversight & Kill Switch** | [human-oversight.md](specs/human-oversight.md) | `eu_ai_act_kit.oversight` | `src/oversight.ts` | Art. 14 |
| **Serious Incident Reporting** | [incident-reporting.md](specs/incident-reporting.md) | `eu_ai_act_kit.incidents` | `src/incidents.ts` | Art. 73 |
| **Pre-Release Eval CI Gate** | [eval-gate.md](specs/eval-gate.md) | `eu_ai_act_kit.evals` | `src/evals.ts` | Art. 9, Art. 15 |
| **CI/CD Verifier CLI** | — | `python3 -m eu_ai_act_kit` | `node src/cli.ts` | Arts. 11, 12, 15 |

## Design Principles
- **Zero third-party runtime dependencies:** Uses only standard library crypto, JSON, and file I/O so teams can vendor or install safely without supply-chain bloat.
- **Cross-language hash-chain compatibility:** Python and TypeScript produce byte-identical canonical JSON and SHA-256 chains, so a log written by Python can be verified by TypeScript (and vice versa).
- **Multi-process & pluggable storage:** Includes file-locked JSONL sinks, persistent JSON stores for decisions/kill-switch/versions, and clean interfaces (`AuditSink`, `DecisionStore`, `KillSwitchStore`) for Postgres, Redis, or S3 WORM backends.
- **Privacy-by-design (GDPR + AI Act):** Defaults to SHA-256 hashing of raw inputs/outputs, with Luhn-validated card redaction and strict PII patterns when previews are enabled, plus Art. 19 6-month retention guards.
