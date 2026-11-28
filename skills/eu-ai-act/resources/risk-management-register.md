# Risk Management Register (Article 9)

> **Legal Basis:** Regulation (EU) 2024/1689 — Article 9 (continuous iterative risk management across the AI system lifecycle).
> **Disclaimer:** Engineering risk register template. Review risk acceptance thresholds with legal/compliance leadership.

- **System Name:** `{{system_name}}`
- **Owner:** `[TODO: Engineering & Product Owners]`
- **Last Reviewed:** `{{date}}`

---

## 1. Risk Register

| Risk ID | Category (Safety / Fundamental Rights / Bias / Security / Misuse) | Description & Foreseeable Trigger | Likelihood (L/M/H) | Severity (L/M/H) | Engineering Mitigation & Code Location | Verification Test / CI Gate | Residual Risk | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `RSK-001` | Fundamental Rights / Bias | Model systematically under-scores protected demographic subgroup | `M` | `H` | Subgroup eval + prompt/feature audit (`file:line`) | CI fairness eval threshold | `L` | `Open / Mitigated` |
| `RSK-002` | Security / Robustness (Art. 15) | Prompt injection or adversarial input hijacks downstream tool call | `H` | `H` | Input sanitization, strict schema validation, tool allowlist (`file:line`) | Red-team test suite | `L` | `Open / Mitigated` |
| `RSK-003` | Human Oversight (Art. 14) | Automation bias causes operator to rubber-stamp low-confidence outputs | `M` | `M` | Confidence gating + mandatory rationale/review UI (`file:line`) | Oversight unit tests | `L` | `Open / Mitigated` |
| `RSK-004` | Traceability (Art. 12) | Model/prompt update degrades decisions without audit trail | `M` | `M` | Immutable version snapshots + hash-chained Art. 12 logs (`file:line`) | Chain-integrity test | `L` | `Open / Mitigated` |

---

## 2. Testing & Risk Acceptance Thresholds (Art. 9(6)–(8))
- **Pre-release evaluation gates:** `[Specify minimum accuracy, max subgroup disparity, adversarial pass rate]`
- **Escalation & Stop Conditions:** `[Specify when the Art. 14 kill switch is triggered]`
- **Review Cadence:** Re-evaluate on every major model/prompt/data update, post-market incident (Art. 73), or quarterly review.
