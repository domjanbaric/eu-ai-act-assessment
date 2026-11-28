# Spec: Pre-Release Evaluation & CI Gate (Articles 9 & 15)

**Legal Basis:** Regulation (EU) 2024/1689 — Article 9(6)–(8) (testing against prior defined metrics & probabilistic thresholds) and Article 15 (accuracy, robustness & cybersecurity).

Use this spec to implement CI/CD evaluation gates in **any language** (or adopt `toolkits/python/eu_ai_act_kit/evals.py` / `toolkits/typescript/src/evals.ts`).

---

## 1. Threshold Rule Schema
Each rule defines:
- `metric`: string (e.g., `"accuracy"`, `"subgroup_disparity"`, `"prompt_injection_pass_rate"`, `"hallucination_rate"`)
- `min_value`: number | null (fail if `actual < min_value`)
- `max_value`: number | null (fail if `actual > max_value`)
- `article`: string (default `"Art. 15"`, or `"Art. 10"` for fairness/bias metrics)

## 2. Required Behaviors
1. **Fail-Closed on Missing Metrics:** If a required metric is absent from the observed eval report, the gate **must fail**.
2. **Structured Report:** Return `{ passed, checks, failures }` so CI logs clearly print which Article-linked threshold failed and why.
3. **CLI Integration:** Exit code `0` on pass, `1` on gate failure, so teams can enforce it directly in GitHub Actions / GitLab CI on model or prompt PRs.
