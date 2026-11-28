# Annex IV Technical Documentation (Article 11)

> **Legal Basis:** Regulation (EU) 2024/1689 — Article 11 & Annex IV.
> **Retention:** Must be kept up to date and retained for **10 years** after the AI system is placed on the market or put into service (Art. 18).
> **Disclaimer:** Engineering draft populated from codebase inspection. Review with legal/compliance counsel prior to conformity assessment.

---

## 1. General Description of the AI System (Annex IV §1)
- **System Name & Version:** `{{system_name}}` (`{{version}}`)
- **Provider Identity:** `[TODO: Legal Entity Name, Address, Contact]`
- **Intended Purpose (Art. 3(12)):** `{{intended_purpose}}`
- **Hardware / Software Interactions & Interfaces:** *(APIs, SDKs, databases, external services found in codebase)*
- **Software / Model Versions & Release Tracking:** *(Cite pinned model IDs, prompt hashes, dependency lockfiles)*
- **User Interface & Delivery Form:** *(Web UI, API, CLI, embedded service)*
- **Instructions for Use (Art. 13) Reference:** `{{link_to_ifu}}`

## 2. Detailed Description of Elements & Development Process (Annex IV §2)
- **Development Methodology & Third-Party Components:** *(Foundation models, pre-trained checkpoints, OSS libraries — cite exact files)*
- **System Architecture & Design Specifications:** *(Data flow, inference pipeline, agent/tool loop, deterministic vs. probabilistic stages)*
- **Data Requirements & Governance (Art. 10):**
  - Training / fine-tuning / RAG corpus sources & provenance
  - Labeling, cleaning, preprocessing, and bias mitigation procedures
  - Known data gaps or representativeness constraints
- **Human Oversight Measures (Art. 14):**
  - Oversight UI/workflow, confidence gating, override hooks, kill switch (`file:line`)
  - Measures to mitigate automation bias
- **Pre-Determined Changes & Versioning Strategy:** *(How updates to weights, prompts, or thresholds are tested and rolled out without unassessed risk drift)*
- **Validation & Testing Procedures & Metrics (Art. 15):**
  - Eval datasets, metrics (accuracy, precision/recall, hallucination rate, latency, subgroup fairness)
  - Adversarial / prompt-injection / cybersecurity test coverage
  - Test logs & CI/CD verification pipeline (`file:line`)

## 3. Monitoring, Functioning & Control (Annex IV §3)
- **Capabilities & Performance Limits:** *(Accuracy bounds across intended groups and out-of-distribution inputs)*
- **Foreseeable Unintended Outcomes & Misuse Risks:** *(Cross-reference Art. 9 Risk Management Register)*
- **Automatic Logging & Traceability (Art. 12):**
  - Logged fields, tamper-evident mechanism, PII redaction, retention period (≥6 months per Art. 19)
  - Log implementation location (`file:line`)
- **Input Data Specifications:** *(Expected schema, bounds, validation logic)*

## 4. Appropriateness of Performance Metrics (Annex IV §4)
- Rationale for why the chosen metrics adequately capture safety, accuracy, and fundamental-rights impacts for the specific intended purpose.

## 5. Risk Management System Description (Annex IV §5)
- Reference to the Art. 9 Risk Management Register (`risk-management-register.md`) and summary of residual risks and mitigations.

## 6. Lifecycle Change Log (Annex IV §6)

| Date | Version | Summary of Change | Substantial Modification Check (Art. 3(23)) | Author |
| :--- | :--- | :--- | :--- | :--- |
| `{{date}}` | `{{version}}` | Initial Annex IV technical documentation draft | N/A | `{{author}}` |

## 7. Harmonized Standards & Common Specifications (Annex IV §7)
- `[TODO: List applied CEN-CENELEC harmonized standards (e.g., ISO/IEC 42001, ISO/IEC 23894, EN AI Act standards) or technical solutions adopted.]`

## 8. EU Declaration of Conformity (Annex IV §8 & Art. 47)
- `[TODO: Attach signed EU Declaration of Conformity reference once conformity assessment (Art. 43) is complete.]`

## 9. Post-Market Monitoring Plan (Annex IV §9 & Art. 72)
- Telemetry & drift alerting setup
- User/deployer feedback & incident escalation channel (Art. 73 timelines: 2 / 10 / 15 days)
