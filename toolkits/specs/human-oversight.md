# Spec: Human Oversight, Overrides & Kill Switch (Article 14)

**Legal Basis:** Regulation (EU) 2024/1689 — Article 14(1)–(5) (human oversight, automation bias mitigation, ability to disregard/override/reverse outputs, and "stop" button / kill switch).

Use this spec to implement Art. 14 oversight controls in **any language** (or adopt `toolkits/python/eu_ai_act_kit/oversight.py` / `toolkits/typescript/src/oversight.ts`).

---

## 1. Required Capabilities

1. **Kill Switch / Emergency Stop (Art. 14(4)(e)):**
   - Instant, thread-safe (or distributed flag-backed) switch that halts automated execution and returns a safe fallback state with a logged reason and operator ID.
2. **Confidence-Threshold & Policy Routing (Art. 14(4)(a)–(c)):**
   - Evaluate every candidate AI decision against configurable rules:
     - `min_auto_approve_confidence` (e.g., `0.85`): anything below routes to `PENDING_HUMAN_REVIEW`.
     - `always_require_human_review` (boolean): mandatory HITL mode for high-impact actions (e.g., employment rejections, credit denials, Annex III §1(a) dual-person verification).
     - `required_reviewers` (default `1`; set to `2` for Annex III §1(a) remote biometric identification per Art. 14(5)).
3. **Explicit Human Review & Override Recording (Art. 14(4)(d)):**
   - Operators can `approve`, `override` (with replacement decision + rationale), or `reject` any AI output.
   - Prevents blind rubber-stamping (automation bias mitigation) by requiring an explicit `reviewer_id` and `rationale` for overrides/rejections (and optionally for approvals).
4. **Automatic Art. 12 Audit Trail Integration:**
   - Every kill-switch toggle, review escalation, approval, rejection, and override emits a structured event into the Art. 12 audit logger (if attached).

## 2. Decision States
- `AUTO_APPROVED` — Kill switch inactive, human review not mandatory, confidence ≥ threshold.
- `PENDING_HUMAN_REVIEW` — Escalated to human operator(s); downstream action MUST wait.
- `HUMAN_APPROVED` — Approved by required number of distinct human reviewers.
- `HUMAN_OVERRIDDEN` — Output modified/replaced by a human reviewer (original AI output preserved for audit).
- `HUMAN_REJECTED` — Output discarded by a human reviewer.
- `BLOCKED_KILL_SWITCH` — Execution halted because kill switch is active.
