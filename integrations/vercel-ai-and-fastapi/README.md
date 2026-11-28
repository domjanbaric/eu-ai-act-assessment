# Next.js + Vercel AI SDK, FastAPI & Langfuse Recipes (Articles 12 & 50)

Plug-and-play patterns for the most common production AI web stacks.

---

## 1. Next.js App Router + Vercel AI SDK (Art. 50(1) Headers + Art. 12 Telemetry)

```ts
import { streamText } from "ai";
import { openai } from "@ai-sdk/openai";
import {
  buildDisclosureHeaders,
  createVersionSnapshot,
  withTransparencyHeaders,
} from "../../toolkits/typescript/src/index.ts";

const SYSTEM_PROMPT = "You are Acme Support Assistant, an AI assistant.";

const VERSION = createVersionSnapshot({
  systemId: "acme-support-chat",
  releaseVersion: "2.1.0",
  modelId: "gpt-4o-2024-11-20", // Pinned snapshot ID (Art. 11 & 12)
  modelProvider: "openai",
  systemPrompt: SYSTEM_PROMPT,
});

export async function POST(req: Request) {
  const { messages } = await req.json();

  const result = streamText({
    model: openai("gpt-4o-2024-11-20"),
    system: SYSTEM_PROMPT,
    messages,
    // Enable OpenTelemetry GenAI spans (picked up by EuAiActSpanProcessor or Langfuse OTLP)
    experimental_telemetry: {
      isEnabled: true,
      functionId: VERSION.system_id,
      metadata: {
        "eu_ai_act.system_id": VERSION.system_id,
        "eu_ai_act.version_fingerprint": VERSION.fingerprint,
        "eu_ai_act.article": "50(1)",
      },
    },
  });

  // Attach Art. 50 disclosure headers directly onto the streaming Response
  return withTransparencyHeaders(result.toUIMessageStreamResponse(), VERSION.system_id, {
    article: "50(1)",
    versionFingerprint: VERSION.fingerprint,
  });
}
```

### Accessible First-Turn UI Banner (Art. 50(1) & 50(5))
Render `buildInteractionDisclosure("acme-support-chat", { systemName: "Acme Support", locale })` at the top of your chat window with `role="note"` and `aria-label={disclosure.aria_label}` before the user's first message.

---

## 2. FastAPI + ASGI Middleware + Art. 12 Logging

```python
from fastapi import FastAPI
from eu_ai_act_kit import (
    AITransparencyASGIMiddleware,
    AuditLogger,
    create_version_snapshot,
)

VERSION = create_version_snapshot(
    system_id="acme-rag-api",
    release_version="1.3.0",
    model_id="gemini-2.5-pro-001",
    model_provider="google",
    system_prompt="Answer customer questions strictly from verified documentation.",
)

app = FastAPI()

# Injects X-AI-Generated, X-AI-System-Id, X-EU-AI-Act-Article & X-AI-Version-Fingerprint on /api/ai/*
app.add_middleware(
    AITransparencyASGIMiddleware,
    system_id=VERSION.system_id,
    article="50(1)",
    version_fingerprint=VERSION.fingerprint,
    path_prefixes=("/api/ai/",),
)

audit_logger = AuditLogger("logs/eu_ai_act_audit.jsonl", system_id=VERSION.system_id)
```

---

## 3. Langfuse Compliance Tagging Pattern (Art. 11 & Art. 12)

When using **Langfuse** for prompt management and tracing, stamp every trace with your EU AI Act version fingerprint and avoid logging unredacted sensitive inputs:

```python
from langfuse import Langfuse
from eu_ai_act_kit.logging import sha256_canonical

langfuse = Langfuse()
trace = langfuse.trace(
    name="credit-evaluation",
    release=VERSION.release_version,
    tags=["eu-ai-act:high-risk", "art-12"],
    metadata={
        "eu_ai_act.system_id": VERSION.system_id,
        "eu_ai_act.version_fingerprint": VERSION.fingerprint,
        "eu_ai_act.input_sha256": sha256_canonical(raw_applicant_payload),
        "eu_ai_act.retention_days": 180,
    },
)
```
