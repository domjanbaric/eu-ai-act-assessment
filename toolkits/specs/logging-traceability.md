# Spec: Logging & Traceability (Articles 12 & 19)

**Legal Basis:** Regulation (EU) 2024/1689 — Art. 12 (Record-keeping), Art. 19 (Automatically generated logs, ≥6-month retention), Art. 26(6) (Deployer log retention).

Use this spec to implement Art. 12 audit logging in **any language** (or adopt `toolkits/python/eu_ai_act_kit/logging.py` / `toolkits/typescript/src/logging.ts`).

---

## 1. Required Record Schema (JSONL)

Each inference, decision, oversight override, or safety event writes one JSON object per line with:

| Field | Type | Required | Purpose |
| :--- | :--- | :--- | :--- |
| `schema_version` | string (`"1.0"`) | Yes | Forward-compatible log parsing |
| `event_id` | string (UUIDv4) | Yes | Unique correlation ID |
| `timestamp_utc` | string (ISO-8601 UTC) | Yes | Exact event time |
| `system_id` | string | Yes | Logical AI system identifier |
| `event_type` | string | Yes | `"inference"`, `"human_override"`, `"kill_switch"`, `"incident"`, `"config_change"` |
| `version_fingerprint` | string | Yes | Links to immutable model/prompt/dataset snapshot (see `versioning-lineage.md`) |
| `input_hash` | string (SHA-256 hex) | Yes | Tamper-proof hash of canonicalized input (without storing raw PII by default) |
| `output_hash` | string (SHA-256 hex) | Yes | Tamper-proof hash of canonicalized output |
| `input_preview` | string \| null | No | Optional redacted/truncated preview (only if explicitly enabled) |
| `output_preview` | string \| null | No | Optional redacted/truncated preview (only if explicitly enabled) |
| `latency_ms` | number \| null | No | Operational performance telemetry |
| `confidence` | number \| null | No | Model confidence score (`0.0–1.0`) when applicable |
| `actor_id` | string \| null | No | Pseudonymized user/operator/verifier ID |
| `metadata` | object | No | Domain-specific fields (e.g., Annex III §1(a) reference DB & verifying person IDs) |
| `prev_hash` | string | Yes | `record_hash` of previous entry (`"GENESIS"` for entry 0) |
| `record_hash` | string (SHA-256 hex) | Yes | SHA-256 of canonical JSON of all fields above (sorted keys, compact separators) |

---

## 2. Integrity & Privacy Invariants

1. **Hash Chaining:** Every record commits to `prev_hash`, so deleting, inserting, reordering, or mutating any historical record breaks verification.
2. **Chain Verification Utility:** Provide `verify_chain(path)` that replays every line, recomputes canonical SHA-256 hashes, verifies `prev_hash` links, and returns `{ valid, count, error_index, reason }`.
3. **GDPR-Safe Defaults:** Never log raw prompts/inputs by default—store `input_hash` and `output_hash`. When previews are enabled, apply PII redaction (emails, phone numbers, IBAN/card-like patterns, custom regexes).
4. **Retention Policy:** Configure storage lifecycle retention for **at least 6 months** (Art. 19(1) / Art. 26(6)), or longer if sector law requires.
5. **Atomic Append:** Open log sink in append mode and flush each event; in multi-process deployments, route through a central append-only log sink (e.g., WORM S3/GCS bucket, PostgreSQL append-only table, or dedicated audit service).
