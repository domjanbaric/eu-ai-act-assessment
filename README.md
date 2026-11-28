# EU AI Act Assessment — AI Agent Skill & Engineering Toolkit

An **AI-first Agent Skill** and drop-in **engineering toolkit** that helps software teams understand the **EU AI Act (Regulation (EU) 2024/1689)**, audit real codebases and CI/CD pipelines directly with their coding agent, identify compliance gaps traced to exact Articles, and ship the required engineering controls (logging, versioning, transparency, and human oversight).

> **Disclaimer:** This repository is an open-source engineering readiness tool, **not legal advice** and not formal conformity certification. Always review high-risk classifications, legal exemptions, and conformity assessments with qualified legal counsel.

---

## Why AI-First Instead of Static Checklists?

Most compliance tools ask developers to fill out 50-question forms or maintain static YAML manifests that immediately go out of date.

With this repo, your coding agent (**Antigravity, Claude Code, Codex, Cursor, Gemini CLI**, or any agent supporting the open `SKILL.md` standard) inspects your **actual codebase**:
- Reads your model SDK calls, prompts, data pipelines, APIs, UI components, logging setup, and CI/CD workflows.
- Asks only the few business-context questions code cannot answer (EU deployment scope, intended use, Provider vs. Deployer role).
- Maps every finding directly to **exact EU AI Act Articles & Annexes** and **exact `file:line` locations** in your repo.
- Generates evidence-backed compliance docs (Annex IV Technical Documentation, Risk Register, FRIA) from real facts in your codebase.
- Wires in production-ready toolkits for **Art. 12 logging & traceability**, **model/prompt versioning**, **Art. 50 transparency**, and **Art. 14 human oversight**—or implements them in any language using the bundled language-agnostic specs.

---

## Quick Start

### 1. Install the Agent Skill

Copy or symlink `skills/eu-ai-act/` into your agent's skills directory—or install the repo directly as a plugin:

| Agent | Install / Discovery Path |
| :--- | :--- |
| **Antigravity** | Place repo in `.agents/plugins/eu-ai-act-assessment/` (uses `plugin.json`) or copy `skills/eu-ai-act/` to `.agents/skills/eu-ai-act/` |
| **Claude Code** | Install plugin (uses `.claude-plugin/plugin.json`) or copy `skills/eu-ai-act/` to `.claude/skills/eu-ai-act/` |
| **Codex / Cursor / Other** | Copy `skills/eu-ai-act/` into `.agents/skills/eu-ai-act/` or `.codex/skills/eu-ai-act/` |

### 2. Ask Your Coding Agent

Once installed, just prompt your agent inside any AI project:

- **Learn:** *"Explain how the EU AI Act applies to an LLM RAG app."*
- **Assess & Audit:** *"Audit this repository for EU AI Act compliance, flag gaps in our code and CI/CD with exact Article citations, and prioritize fixes."*
- **Generate Docs:** *"Draft our Annex IV technical documentation and Art. 9 risk register based on this codebase."*
- **Fix Gaps:** *"Implement Art. 12 tamper-evident inference logging and Art. 50 disclosure headers across our API endpoints."*

---

## Repository Structure

```text
.
├── docs/
│   └── eu-ai-act-for-engineers.md       # Plain-English developer crash course on Regulation (EU) 2024/1689
├── skills/
│   └── eu-ai-act/
│       ├── SKILL.md                     # Unified AI-first skill workflow
│       ├── references/                  # Modular, article-cited legal ground truth (progressive disclosure)
│       │   ├── roles-and-scope.md       # Roles, extraterritoriality, Art. 2(12) open-source rules
│       │   ├── prohibited-art5.md       # Art. 5 prohibited practices & code red flags
│       │   ├── high-risk-classification.md # Art. 6, Annex I & III, Art. 6(3) derogation, Art. 25 role shift
│       │   ├── high-risk-obligations.md # Arts. 8–15, Annex IV, QMS, conformity, monitoring/incidents
│       │   ├── gpai-obligations.md      # Arts. 51–55, Annex XI/XII, systemic risk
│       │   ├── transparency-art50.md    # Art. 50 chatbots, deepfakes, synthetic media, biometric notice
│       │   └── deployer-and-literacy.md # Art. 4 AI literacy, Art. 26 deployer duties, Art. 27 FRIA
│       └── resources/                   # Templates populated by the agent from real codebase evidence
│           ├── gap-assessment-report.md
│           ├── annex-iv-technical-doc.md
│           ├── risk-management-register.md
│           └── fria-template.md
├── integrations/                        # Standards-first modern-stack adapters & playbooks (preferred!)
│   ├── README.md                        # Stack-detection matrix (OTel, C2PA, OpenFeature, Promptfoo, etc.)
│   ├── opentelemetry-genai/             # Art. 12/19: OTel GenAI SpanProcessor (Python + TS) & WORM guide
│   ├── c2pa-provenance/                 # Art. 50(2): C2PA Content Credentials (trainedAlgorithmicMedia)
│   ├── openfeature-hitl/                # Art. 14: OpenFeature KillSwitchStore + LangGraph / Temporal HITL
│   ├── promptfoo-eval-gate/             # Art. 9/15: Ready-to-run Promptfoo EU AI Act CI eval pack
│   └── vercel-ai-and-fastapi/           # Art. 50(1)/12: Next.js + Vercel AI SDK, FastAPI & Langfuse recipes
├── toolkits/
│   ├── README.md                        # Zero-dep fallback libraries + language-agnostic specs
│   ├── specs/                           # Language-agnostic specs (for Go, Rust, Java, C#, etc.)
│   │   ├── logging-traceability.md      # Art. 12 & 19 tamper-evident audit logging
│   │   ├── versioning-lineage.md        # Model, prompt, dataset & eval lineage
│   │   ├── transparency-disclosure.md   # Art. 50 disclosures & synthetic content provenance
│   │   ├── human-oversight.md           # Art. 14 HITL gates, overrides & kill switches
│   │   ├── incident-reporting.md        # Art. 73 statutory deadline tracking (2 / 10 / 15 days)
│   │   └── eval-gate.md                 # Art. 9 & 15 pre-release metric threshold gate
│   ├── python/                          # Zero-dependency Python 3.10+ package (`eu_ai_act_kit`)
│   └── typescript/                      # Zero-dependency TypeScript/ESM package (`@eu-ai-act-kit/core`)
├── examples/                            # Runnable end-to-end Python & TypeScript compliance demos
├── plugin.json                          # Antigravity native plugin manifest
└── .claude-plugin/plugin.json           # Claude Code plugin manifest
```

---

## Modern-Stack Integrations vs. Zero-Dep Toolkits

- **Already using OpenTelemetry, Langfuse, C2PA, OpenFeature / LaunchDarkly, LangGraph, Temporal, Promptfoo, Next.js / Vercel AI SDK, or FastAPI?** Start with [`integrations/`](integrations/README.md)—the `eu-ai-act` Agent Skill automatically detects these tools and layers compliance natively into your stack with thin adapters.
- **Starting from scratch or using Go / Rust / Java / C#?** Use the zero-dependency reference libraries in [`toolkits/`](toolkits/README.md) or let your coding agent implement them idiomatically from [`toolkits/specs/`](toolkits/specs/).

| Capability | EU AI Act Basis | What It Provides |
| :--- | :--- | :--- |
| **Logging & Traceability** | Art. 12, Art. 19 | Multi-process-safe hash-chained JSONL audit logs, pluggable `AuditSink`, Luhn-validated PII redaction, rotation & 6-month retention guards, cross-language chain verifier |
| **Versioning & Lineage** | Art. 11, Art. 12, Annex IV | Immutable snapshots binding model ID, prompt hash, parameters, dataset refs & git commit, `VersionRegistry`, and Annex IV §6 Markdown changelog export |
| **Transparency & Disclosure** | Art. 50 | Localized EU disclosures (9 languages), accessible HTML banner, ASGI/WSGI & Express/Fetch middleware, HMAC-signed synthetic content provenance |
| **Human Oversight** | Art. 14 | Confidence gating, dual-reviewer verification (Art. 14(5)), persistent `DecisionStore` & `KillSwitchStore`, explicit post-hoc reversal (Art. 14(4)(d)) |
| **Serious Incident Tracker** | Art. 73 | Automatic statutory deadline calculation (2 / 10 / 15 days), overdue detection, and EU market surveillance notification drafts |
| **Eval & CI/CD Gate + CLI** | Art. 9, Art. 15 | Threshold gate for accuracy/fairness/security metrics + CLI (`verify-log`, `check-model`, `check-evals`) for GitHub Actions |

---

## Running Tests

### Python (3.10+)
```bash
python3 -m unittest discover -s toolkits/python/tests -v
```

### TypeScript (Node 22+)
```bash
node --test toolkits/typescript/tests/toolkit.test.ts
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on updating EU AI Act references (as EU AI Office guidelines and CEN-CENELEC harmonized standards evolve), adding new toolkit language implementations, or improving skill workflows.

## License

Licensed under the [Apache License 2.0](LICENSE).
