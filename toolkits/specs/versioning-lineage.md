# Spec: Model, Prompt & Dataset Versioning / Lineage (Art. 11, 12 & Annex IV)

**Legal Basis:** Regulation (EU) 2024/1689 — Art. 11 & Annex IV §1(c), §2(d)–(g), §6; Art. 12 (traceability across versions); Art. 3(23) (tracking substantial modifications).

Use this spec to implement immutable AI release lineage in **any language** (or adopt `toolkits/python/eu_ai_act_kit/versioning.py` / `toolkits/typescript/src/versioning.ts`).

---

## 1. Problem Solved
In modern AI apps, changing a **system prompt**, **temperature**, **RAG index**, or **floating model alias (`gpt-4o-latest`)** changes system behavior just as much as retraining weights. Without a single deterministic version fingerprint, Art. 12 logs cannot prove *which* configuration produced a past decision.

## 2. Snapshot Schema

An immutable `AISystemVersion` snapshot captures:
- `system_id`: string (logical system name)
- `release_version`: string (SemVer, e.g. `"1.4.0"`)
- `model_id`: string — **must be pinned** (reject/warn on floating aliases like `latest`, `default`, `current`)
- `model_provider`: string (e.g. `"openai"`, `"anthropic"`, `"google"`, `"self-hosted"`)
- `prompt_hash`: string (SHA-256 of canonicalized system prompt(s))
- `parameters`: object (sorted inference params: `temperature`, `top_p`, `max_tokens`, tool schema hash, etc.)
- `dataset_refs`: list of `{ name, version, sha256 }` (training, fine-tuning, RAG corpus, or eval datasets)
- `eval_metrics`: object (pre-release evaluation results, e.g. `{ accuracy, subgroup_disparity, red_team_pass_rate }`)
- `git_commit`: string | null
- `created_at_utc`: string (ISO-8601 UTC)
- `fingerprint`: string — deterministic SHA-256 over the canonicalized core fields (`system_id`, `release_version`, `model_id`, `model_provider`, `prompt_hash`, `parameters`, `dataset_refs`)

## 3. Required Behaviors
1. **Deterministic Fingerprinting:** Identical config always yields the same `fingerprint`; changing even one character in a system prompt or parameter changes `fingerprint`.
2. **Unpinned Model Guard:** Provide a validation check flagging floating model aliases (e.g., ending in `-latest`, `:latest`, `auto`, `default`) so CI/CD catches unpinned production models.
3. **Diffing for Substantial Modification Review (Art. 3(23)):** Provide `diff_versions(old, new)` listing exactly which dimensions changed (`model_id`, `prompt_hash`, `parameters`, `dataset_refs`) so teams can decide whether an update triggers a fresh risk/conformity review.
4. **Integration with Art. 12 Logger:** Pass `snapshot.fingerprint` as `version_fingerprint` into every audit log record.
