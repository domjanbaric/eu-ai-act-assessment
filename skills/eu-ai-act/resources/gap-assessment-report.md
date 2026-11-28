# EU AI Act Engineering Gap Assessment Report

> **Disclaimer:** Generated as an engineering readiness pre-assessment based on codebase and CI/CD inspection. This document is **not legal advice** and does not constitute formal conformity assessment under Regulation (EU) 2024/1689.

- **Repository / System Name:** `{{system_name}}`
- **Commit / Branch Audited:** `{{git_ref}}`
- **Assessment Date:** `{{date}}`
- **Assumptions Made:** *(List any `[ASSUMPTION]` items not directly verifiable from code.)*

---

## 1. System Inventory (Discovered from Codebase)

| Component | Type (LLM API / Fine-tuned / ML / Agent / UI) | Model / SDK | Code Location |
| :--- | :--- | :--- | :--- |
| `{{component}}` | `{{type}}` | `{{model_or_sdk}}` | `path/to/file:L1-L50` |

---

## 2. Preliminary Classification

- **Territorial & Material Scope (Art. 2):** `{{scope_analysis}}`
- **Open-Source Exemption Check (Art. 2(12) / Art. 53(2)):** `{{oss_status}}`
- **Operator Role (Art. 3 & Art. 25 role-shift check):** `{{role}}`
- **Risk Tier(s):** `{{risk_tier}}` *(e.g., Prohibited Red Flag / High-Risk Annex III §X / Limited Art. 50 / GPAI / Minimal)*
- **Art. 6(3) Derogation Eligibility (if Annex III):** `{{derogation_notes}}`

---

## 3. Prohibited Practice Screening (Art. 5)

- **Result:** `No Red Flags Detected` | `P0 Blocker — Escalate Immediately`
- **Checked Signals:** *(List files/features inspected for Art. 5(1)(a)–(h).)*

---

## 4. Article-by-Article Gap Matrix (Code + Docs + CI/CD)

| Priority | Legal Basis | Requirement | Status | Codebase / CI Evidence | Concrete Remediation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P0/P1/P2` | `Art. XX(Y)` | `{{requirement}}` | `Compliant / Partial / Gap / Legal Review` | `file:line` or `Not found` | `{{specific_fix_and_toolkit}}` |

---

## 5. CI/CD & Release Governance Findings

| Check | Status | Pipeline Location | Recommended Hardening |
| :--- | :--- | :--- | :--- |
| Pinned model & prompt versions | `Pass / Gap` | `{{path}}` | `{{action}}` |
| Automated eval / bias / safety gate | `Pass / Gap` | `{{path}}` | `{{action}}` |
| Audit-log schema & tamper-chain test | `Pass / Gap` | `{{path}}` | `{{action}}` |
| Dependency & model security scan | `Pass / Gap` | `{{path}}` | `{{action}}` |

---

## 6. Prioritized Remediation Roadmap

### Immediate (`P0` / `P1`)
1. `{{action_item_1}}` *(Legal basis: `Art. XX`, Toolkit/Spec: `toolkits/...`)*

### Short-Term (`P2`)
1. `{{action_item_2}}`

### Legal / Organizational Sign-Off Required
- `[ ]` Legal confirmation of risk tier, role, and any Art. 6(3) derogation.
- `[ ]` Organizational governance items (Art. 4 AI literacy records, Art. 17 QMS, Art. 49 EU DB registration, Art. 27 FRIA if deployer).
