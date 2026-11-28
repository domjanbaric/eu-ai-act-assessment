# EU AI Act Engineering Toolkits

This directory provides two layers so the **`eu-ai-act` Agent Skill** works across **any programming language**:

1. **Language-Agnostic Engineering Specs (`specs/`)** — Compact, testable contracts for each compliance control. If your project is written in Go, Rust, Java, C#, Ruby, or PHP, the AI agent reads the spec and generates an idiomatic, tested module directly in your codebase.
2. **Zero-Dependency Reference Toolkits (`python/` and `typescript/`)** — Production-ready, framework-agnostic libraries covering the most common AI/ML and web stacks out of the box.

## Available Controls

| Control | Spec (Any Language) | Python (`eu_ai_act_kit`) | TypeScript (`@eu-ai-act-kit/core`) | Legal Basis |
| :--- | :--- | :--- | :--- | :--- |
| **Logging & Traceability** | [logging-traceability.md](specs/logging-traceability.md) | `eu_ai_act_kit.logging` | `src/logging.ts` | Art. 12, Art. 19 |
| **Versioning & Lineage** | [versioning-lineage.md](specs/versioning-lineage.md) | `eu_ai_act_kit.versioning` | `src/versioning.ts` | Art. 11, Art. 12, Annex IV |
| **Transparency & Disclosure** | [transparency-disclosure.md](specs/transparency-disclosure.md) | `eu_ai_act_kit.transparency` | `src/transparency.ts` | Art. 50 |
| **Human Oversight & Kill Switch** | [human-oversight.md](specs/human-oversight.md) | `eu_ai_act_kit.oversight` | `src/oversight.ts` | Art. 14 |

## Design Principles
- **Zero third-party runtime dependencies:** Uses only standard library crypto, JSON, and file I/O so teams can vendor or install safely without supply-chain bloat.
- **Privacy-by-design (GDPR + AI Act):** Defaults to SHA-256 hashing of raw inputs/outputs plus optional PII redaction, so audit logs prove *what happened* without turning logs into an unencrypted PII leak.
- **Tamper-evident by default:** Append-only JSONL records linked via SHA-256 hash chains with a built-in `verify_chain()` / `verifyChain()` check you can run in CI or audits.
