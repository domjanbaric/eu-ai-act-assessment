# Modern-Stack EU AI Act Integrations

Modern AI teams already run observability, feature flags, agent orchestrators, and eval suites. Rather than forcing teams to rip out their existing tools, these **standards-first integration playbooks and thin adapters** layer EU AI Act compliance directly onto the stack you already use—and serve as exact ground-truth blueprints for coding agents (`skills/eu-ai-act/SKILL.md`).

## Stack-Detection Matrix

| If your repo uses... | EU AI Act Need | Use This Integration |
| :--- | :--- | :--- |
| **OpenTelemetry**, Datadog, Grafana Tempo, Arize Phoenix, Honeycomb | **Art. 12 & 19** Logging, Traceability & Retention | [opentelemetry-genai/](opentelemetry-genai/README.md) — `EuAiActSpanProcessor` (Python & TS) |
| **Image / Audio / Video generation** (Imagen, DALL-E, Flux, ElevenLabs, Veo, Sora) | **Art. 50(2)** Machine-Readable Synthetic Content Marking | [c2pa-provenance/](c2pa-provenance/README.md) — C2PA Content Credentials (`trainedAlgorithmicMedia`) |
| **OpenFeature**, LaunchDarkly, Flagsmith, PostHog, Statsig, **LangGraph**, **Temporal** | **Art. 14** Distributed Kill Switch & Durable HITL | [openfeature-hitl/](openfeature-hitl/README.md) — `OpenFeatureKillSwitchStore` + LangGraph/Temporal patterns |
| **Promptfoo**, **Inspect AI**, **DeepEval**, GitHub Actions | **Art. 9 & 15** Pre-Release Bias, Safety & Injection CI Gate | [promptfoo-eval-gate/](promptfoo-eval-gate/README.md) — Ready-to-run EU AI Act eval pack |
| **Next.js + Vercel AI SDK**, **FastAPI**, **Langfuse** | **Art. 50(1)** Chat/Agent Disclosures & Compliance Tagging | [vercel-ai-and-fastapi/](vercel-ai-and-fastapi/README.md) — Plug-and-play framework recipes |
| **None of the above** (MVP / custom service / Go / Rust / Java / C#) | Full baseline controls | Fall back to [toolkits/](../toolkits/README.md) (zero-dep Python/TS or language-agnostic `specs/`) |
