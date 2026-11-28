# OpenTelemetry GenAI Integration (Articles 12 & 19)

**Legal Basis:** Regulation (EU) 2024/1689 — Art. 12 (Automatic record-keeping), Art. 19(1) & Art. 26(6) (≥6-month retention).

If your stack already uses **OpenTelemetry** (with OpenLLMetry, Traceloop, Datadog, Grafana Tempo, Arize Phoenix, Honeycomb, or Langfuse OTLP), do **not** replace it with a local JSONL file. Instead, register the thin `EuAiActSpanProcessor` alongside your existing `BatchSpanProcessor`.

## What `EuAiActSpanProcessor` Adds to Every `gen_ai.*` Span

| OTel Attribute | Purpose | Legal Basis |
| :--- | :--- | :--- |
| `eu_ai_act.system_id` | Logical AI system identifier | Art. 12, Annex IV |
| `eu_ai_act.version_fingerprint` | Deterministic model + prompt + dataset hash | Art. 11, Art. 12 |
| `eu_ai_act.risk_tier` | Declared risk tier (`high_risk`, `limited`, `gpai`, `minimal`) | Art. 6, Art. 50 |
| `eu_ai_act.retention_days` | Minimum statutory retention policy (`>= 180`) | Art. 19(1), Art. 26(6) |
| `eu_ai_act.input_sha256` | SHA-256 of prompt/input (when provided via span attributes or hook) | Art. 12 + GDPR minimization |
| `eu_ai_act.output_sha256` | SHA-256 of completion/output | Art. 12 + GDPR minimization |

It also optionally **tees a tamper-evident hash-chained mirror** to an `AuditLogger` (or S3 Object Lock / GCS Bucket Lock / WORM storage) when cryptographic non-repudiation is required for High-Risk systems.

## Python Usage (`opentelemetry-sdk`)

```python
from opentelemetry.sdk.trace import TracerProvider
from eu_ai_act_kit import EuAiActSpanProcessor  # Or copy ./python_processor.py directly into your repo

provider = TracerProvider()
provider.add_span_processor(
    EuAiActSpanProcessor(
        system_id="credit-assist-eu",
        version_fingerprint=version.fingerprint,
        risk_tier="high_risk",
        retention_days=180,
        redact_raw_prompts=True,  # Replaces raw gen_ai.prompt / gen_ai.completion with SHA-256 hashes
    )
)
```

## TypeScript Usage (`@opentelemetry/sdk-trace-base`)

```ts
import { BasicTracerProvider } from "@opentelemetry/sdk-trace-base";
import { EuAiActSpanProcessor } from "@eu-ai-act-kit/core"; // Or copy ./ts_processor.ts directly into your repo

const provider = new BasicTracerProvider({
  spanProcessors: [
    new EuAiActSpanProcessor({
      systemId: "credit-assist-eu",
      versionFingerprint: version.fingerprint,
      riskTier: "high_risk",
      retentionDays: 180,
      redactRawPrompts: true,
    }),
  ],
});
```

## Production WORM Retention Checklist (Art. 19)
- Configure your OTel Collector exporter to route spans carrying `eu_ai_act.retention_days >= 180` to an **immutable/WORM bucket** (AWS S3 Object Lock in Compliance/Governance mode, GCS Bucket Lock, or Azure Immutable Blob Storage) with a minimum **180-day** lifecycle lock.
- Set `redact_raw_prompts=True` so traces remain GDPR-safe while preserving cryptographic proof via `eu_ai_act.input_sha256` and `eu_ai_act.output_sha256`.
