# EU AI Act Assessment — AI Agent Skill & Engineering Toolkit

[![CI](https://github.com/domjanbaric/eu-ai-act-assessment/actions/workflows/ci.yml/badge.svg)](https://github.com/domjanbaric/eu-ai-act-assessment/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Regulation (EU) 2024/1689](https://img.shields.io/badge/EU_AI_Act-2024%2F1689-003399.svg)](docs/eu-ai-act-for-engineers.md)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](toolkits/python/)
[![Node 22+ / TypeScript](https://img.shields.io/badge/TypeScript-Node_22%2B-3178C6.svg)](toolkits/typescript/)

An **AI-first Agent Skill**, **standards-based modern-stack integrations**, and **zero-dependency engineering toolkits** that help software teams understand the **EU AI Act (Regulation (EU) 2024/1689)**, audit real codebases and CI/CD pipelines directly with their coding agent, trace every gap to exact Articles and `file:line` locations, and ship production compliance controls.

> **Disclaimer:** This repository is an open-source engineering readiness tool—**not legal advice** and not formal conformity certification. Always review high-risk classifications, legal exemptions, and conformity assessments with qualified legal counsel.

---

## How It Works

```mermaid
flowchart LR
    A["Your Codebase & CI/CD<br/>(Any Language / Stack)"] --> B["eu-ai-act Agent Skill<br/>(Antigravity · Claude · Codex · Cursor)"]
    B --> C["Article-Traceable Audit<br/>(Role · Risk Tier · file:line Gaps)"]
    C --> D["Evidence-Backed Docs<br/>(Annex IV · Risk Register · FRIA)"]
    C --> E{"Existing Modern Stack?"}
    E -->|Yes| F["integrations/<br/>OTel · C2PA · OpenFeature<br/>LangGraph · Promptfoo · Vercel AI"]
    E -->|No / Custom Lang| G["toolkits/<br/>Zero-Dep Python & TS Core<br/>+ Language-Agnostic Specs"]
```

Most compliance tools force developers to answer 50-question forms or maintain static YAML manifests that immediately drift from reality. Instead, the **`eu-ai-act` Agent Skill** reads your actual code, prompts, SDK calls, UI surfaces, logging, and CI/CD workflows—asking only the handful of business-context questions code cannot answer.

---

## What an Audit Output Looks Like

When you ask your coding agent *"Audit this repo for EU AI Act compliance"*, it inspects your source files and produces an article-traceable gap matrix like:

| Priority | Legal Basis | Requirement | Status | Codebase / CI Evidence | Concrete Remediation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P1` | `Art. 11`, `Art. 12` | Pinned model versions | `Gap` | `src/llm/client.py:L18` uses `"gpt-4o-latest"` | Pin explicit snapshot ID & register via `create_version_snapshot()` |
| `P1` | `Art. 12`, `Art. 19` | Automatic tamper-evident logging (≥6 mo) | `Partial` | `src/telemetry.py:L42` has OTel, no `eu_ai_act.*` attrs or WORM lock | Add `EuAiActSpanProcessor` + 180-day S3/GCS WORM retention |
| `P1` | `Art. 14(4)(e)` | Human oversight & kill switch | `Gap` | `src/scoring/decision.py:L77` auto-rejects without override/stop | Wire `OpenFeatureKillSwitchStore` (fail-closed) + LangGraph `interrupt()` |
| `P2` | `Art. 50(1)` | First-interaction AI disclosure | `Gap` | `app/api/chat/route.ts:L24` streams without Art. 50 headers/banner | Wrap response with `withTransparencyHeaders()` + accessible UI banner |

---

## Quick Start

### 1. Install the Agent Skill

Works with any coding agent supporting the open `SKILL.md` standard:

| Agent | Install / Discovery Path |
| :--- | :--- |
| **Antigravity** | Place repo in `.agents/plugins/eu-ai-act-assessment/` (uses `plugin.json`) or copy `skills/eu-ai-act/` to `.agents/skills/eu-ai-act/` |
| **Claude Code** | Install plugin (uses `.claude-plugin/plugin.json`) or copy `skills/eu-ai-act/` to `.claude/skills/eu-ai-act/` |
| **Codex / Cursor / Other** | Copy `skills/eu-ai-act/` into `.agents/skills/eu-ai-act/` or `.codex/skills/eu-ai-act/` |

### 2. Prompt Your Coding Agent Inside Any AI Repo

- **Understand:** *"Explain how the EU AI Act applies to an LLM RAG app."*
- **Audit Code & CI/CD:** *"Audit this repository for EU AI Act compliance, flag gaps with exact Article citations and file paths, and prioritize fixes."*
- **Draft Compliance Docs:** *"Generate our Annex IV technical documentation and Art. 9 risk register from this codebase."*
- **Implement Controls:** *"Wire OpenTelemetry EU AI Act span attributes, an OpenFeature fail-closed kill switch, and Art. 50 disclosure headers into this repo."*

---

## Modern-Stack Integrations vs. Zero-Dep Toolkits

- **Already running OpenTelemetry, Langfuse, C2PA, OpenFeature / LaunchDarkly, LangGraph, Temporal, Promptfoo, Next.js / Vercel AI SDK, or FastAPI?** Start with [`integrations/`](integrations/README.md)—the `eu-ai-act` Agent Skill detects these tools and wires compliance natively into your stack without rip-and-replace.
- **Starting from scratch or building in Go / Rust / Java / C#?** Use the zero-dependency Python & TypeScript core packages in [`toolkits/`](toolkits/README.md) (with cross-language verified SHA-256 hash chains and CLI verifiers) or let your coding agent implement them idiomatically from [`toolkits/specs/`](toolkits/specs/).

| Capability | EU AI Act Basis | Modern-Stack Integration | Zero-Dep Fallback (`toolkits/`) |
| :--- | :--- | :--- | :--- |
| **Logging & Traceability** | Art. 12, Art. 19 | [OTel GenAI `EuAiActSpanProcessor`](integrations/opentelemetry-genai/README.md) + WORM | Multi-process hash-chained JSONL logger, Luhn PII redaction, rotation & 180d retention guard |
| **Versioning & Lineage** | Art. 11, Annex IV | Git + MLflow / Langfuse tagging | `create_version_snapshot`, `VersionRegistry` & Annex IV §6 changelog export |
| **Transparency & Media** | Art. 50 | [C2PA Content Credentials](integrations/c2pa-provenance/README.md) + [Vercel AI / FastAPI](integrations/vercel-ai-and-fastapi/README.md) | 9 EU locales, accessible HTML banner, ASGI/WSGI/Express/Fetch middleware, signed provenance |
| **Human Oversight** | Art. 14 | [OpenFeature `KillSwitchStore` + LangGraph / Temporal](integrations/openfeature-hitl/README.md) | Confidence gating, dual review (Art. 14(5)), persistent stores & Art. 14(4)(d) reversal |
| **Serious Incidents** | Art. 73 | Connects to OTel / PagerDuty / Issue tracker | `SeriousIncidentTracker` (2 / 10 / 15-day statutory deadlines + authority draft) |
| **Pre-Release Eval Gate** | Art. 9, Art. 15 | [Promptfoo EU AI Act CI Gate](integrations/promptfoo-eval-gate/README.md) | Fail-closed metric threshold gate + CLI (`verify-log`, `check-model`, `check-evals`) |

---

## Repository Structure

```text
.
├── docs/
│   └── eu-ai-act-for-engineers.md       # Plain-English developer crash course on Regulation (EU) 2024/1689
├── skills/
│   └── eu-ai-act/
│       ├── SKILL.md                     # Unified AI-first skill workflow (progressive disclosure)
│       ├── references/                  # 7 modular, article-cited legal ground-truth files
│       └── resources/                   # 4 agent-populated templates (Gap Report, Annex IV, Risk Register, FRIA)
├── integrations/                        # Standards-first modern-stack adapters & playbooks (preferred!)
│   ├── opentelemetry-genai/             # Art. 12/19: OTel GenAI SpanProcessor (Python + TS) & WORM guide
│   ├── c2pa-provenance/                 # Art. 50(2): C2PA Content Credentials (trainedAlgorithmicMedia)
│   ├── openfeature-hitl/                # Art. 14: OpenFeature KillSwitchStore + LangGraph / Temporal HITL
│   ├── promptfoo-eval-gate/             # Art. 9/15: Ready-to-run Promptfoo EU AI Act CI eval pack
│   └── vercel-ai-and-fastapi/           # Art. 50(1)/12: Next.js + Vercel AI SDK, FastAPI & Langfuse recipes
├── toolkits/
│   ├── specs/                           # 6 language-agnostic engineering specifications
│   ├── python/                          # Zero-dependency Python 3.10+ package (`eu_ai_act_kit`) + CLI
│   └── typescript/                      # Zero-dependency TypeScript/ESM package (`@eu-ai-act-kit/core`) + CLI
├── examples/                            # Runnable end-to-end Python & TypeScript demos
├── plugin.json                          # Antigravity native plugin manifest
└── .claude-plugin/plugin.json           # Claude Code plugin manifest
```

---

## Running Tests & Demos

```bash
# Python tests (includes Python → TypeScript cross-language log verification)
python3 -m unittest discover -s toolkits/python/tests -v

# TypeScript tests (includes TypeScript → Python cross-language log verification)
node --test toolkits/typescript/tests/toolkit.test.ts

# Runnable end-to-end demos
python3 examples/python/end_to_end_demo.py
node examples/typescript/end_to_end_demo.ts
```

---

## Contributing & Security

- See [CONTRIBUTING.md](CONTRIBUTING.md) for regulatory update PRs, new language toolkits, or integration playbooks.
- See [SECURITY.md](SECURITY.md) for private vulnerability reporting.
- See [CHANGELOG.md](CHANGELOG.md) for version history.

## License

Licensed under the [Apache License 2.0](LICENSE).
