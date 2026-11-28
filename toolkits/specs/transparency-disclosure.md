# Spec: Transparency & Synthetic Content Disclosure (Article 50)

**Legal Basis:** Regulation (EU) 2024/1689 — Article 50(1)–(5).

Use this spec to implement Art. 50 disclosures and machine-readable provenance in **any language** (or adopt `toolkits/python/eu_ai_act_kit/transparency.py` / `toolkits/typescript/src/transparency.ts`).

---

## 1. Direct Human Interaction Disclosure (Art. 50(1) & 50(5))

For chatbots, voice assistants, and interactive AI agents:
- Provide a standard disclosure payload rendered at **first interaction** in clear, accessible language (including ARIA/screen-reader friendly text for web UIs).
- Attach machine-readable HTTP response headers on AI-backed endpoints:
  - `X-AI-Generated: true`
  - `X-AI-System-Id: <system_id>`
  - `X-AI-Disclosure: <short human-readable notice>`
  - `X-EU-AI-Act-Article: 50(1)` (or `50(2)` / `50(4)`)

## 2. Synthetic Content Provenance Envelope (Art. 50(2) & 50(4))

For AI-generated or AI-manipulated text, audio, image, or video:
- Wrap or accompany generated outputs with a **machine-readable provenance record**:
  - `ai_generated`: boolean (`true`)
  - `content_type`: `"text" | "image" | "audio" | "video" | "multimodal"`
  - `manipulation_type`: `"generated" | "manipulated" | "deepfake"`
  - `system_id`: string
  - `model_id`: string
  - `version_fingerprint`: string | null
  - `generated_at_utc`: string (ISO-8601 UTC)
  - `content_sha256`: string (SHA-256 of the generated content bytes/text)
  - `human_reviewed`: boolean (tracks Art. 50(4) editorial-control exception for public-interest text)
  - `editorial_owner`: string | null
  - `disclosure_notice`: string (accessible human-readable label)
  - `signature_hmac_sha256`: string | null (optional HMAC signature using a server secret so provenance metadata is tamper-evident; for media binaries, pair with C2PA Content Credentials in production)

## 3. Required Behaviors
1. **Header Builder:** One-call helper returning Art. 50 HTTP headers for any web framework (FastAPI, Flask, Express, Next.js, Go `net/http`, Axum, etc.).
2. **Envelope Tagger & Verifier:** Wrap generated content with canonical provenance metadata and verify both `content_sha256` and optional HMAC signature.
3. **Editorial Exception Guard (Art. 50(4)):** Only allow skipping public-interest text disclosure when `human_reviewed === true` AND `editorial_owner` is non-empty.
