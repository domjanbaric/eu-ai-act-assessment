# EU AI Act Engineering Gap Assessment Report

> **Disclaimer:** Generated as an engineering readiness pre-assessment based on codebase and CI/CD inspection. This document is **not legal advice** and does not constitute formal conformity assessment under Regulation (EU) 2024/1689.

- **Repository / System Name:** `{{system_name}}`
- **Commit / Branch Audited:** `{{git_ref}}`
- **Assessment Date:** `{{date}}`
- **Assumptions Made:**
  - `[ASSUMPTION]` *(List every business/deployment assumption not directly verifiable from code.)*
- **Audit Scope / Uninspected Surfaces:** *(List any relevant client scripts, infra repos, or data pipelines not inspected in this pass.)*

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
- **Confirmed Risk Tier(s):** `{{risk_tier}}` *(e.g., Prohibited Red Flag / High-Risk Annex III §X / Limited Art. 50 / GPAI / Minimal)*
- **Borderline Tier Watchout / Art. 6(3) Derogation (if applicable):** `{{derogation_notes}}`

---

## 3. Prohibited Practice Screening (Art. 5)

- **Result:** `No Red Flags Detected` | `P0 Blocker — Escalate Immediately`
- **Checked Signals:** *(List files/features inspected for Art. 5(1)(a)–(h).)*

---

## 4. Calibrated Findings (Code + Docs + CI/CD)

### 4A. Mandatory Legal Obligations (Confirmed Tier Only)
*(Include ONLY Articles legally binding for the confirmed role and risk tier.)*

| Priority | Legal Basis | Requirement | Status | Codebase / CI Evidence | Concrete Remediation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `P0 / P1` | `Art. XX(Y)` | `{{requirement}}` | `Compliant / Partial / Gap / Legal Review` | `file:line` or `Not found` | `{{specific_fix}}` |

### 4B. Conditional Legal Blockers (If Borderline Higher Tier Triggers)
*(Include obligations that become mandatory ONLY if legal counsel classifies a borderline use case into High-Risk or GPAI—e.g., Art. 19 180-day log retention or Art. 27 FRIA.)*

| Trigger Condition | Legal Basis | Requirement | Current State (`file:line`) | Action If Triggered |
| :--- | :--- | :--- | :--- | :--- |
| `If classified High-Risk (Annex III §X)` | `Art. YY` | `{{requirement}}` | `{{evidence}}` | `{{remediation}}` |

### 4C. Recommended Engineering Hardening (Not Legally Mandated by Confirmed Tier)
*(Strong AI engineering hygiene—such as pinned model IDs, CI eval gates, kill switches, or API disclosure headers when not legally required by the confirmed tier.)*

| Priority | Area | Current State (`file:line`) | Recommended Improvement (`integrations/` or `toolkits/`) |
| :--- | :--- | :--- | :--- |
| `P2 / P3` | `{{area}}` | `{{evidence}}` | `{{specific_fix}}` |

---

## 5. CI/CD & Release Governance Summary

| Check | Status | Pipeline Location | Recommended Action |
| :--- | :--- | :--- | :--- |
| Pinned model & prompt versions | `Pass / Gap` | `{{path}}` | `{{action}}` |
| Automated eval / bias / safety gate | `Pass / Gap` | `{{path}}` | `{{action}}` |
| Audit-log schema & tamper-chain test | `Pass / Gap` | `{{path}}` | `{{action}}` |
| Dependency & model security scan | `Pass / Gap` | `{{path}}` | `{{action}}` |

---

## 6. Prioritized Action Plan

### Mandatory Compliance Actions (`P0` / `P1`)
1. `{{mandatory_item_1}}` *(Legal basis: `Art. XX`)*

### Conditional / Legal Sign-Off Items
- `[ ]` Written confirmation of risk tier, operator role, and any Art. 6(3)/(4) derogation.
- `[ ]` Organizational items (Art. 4 AI literacy brief; plus Art. 17 QMS, Art. 27 FRIA, Art. 49 EU DB registration if High-Risk).

### Recommended Engineering Hardening (`P2` / `P3`)
1. `{{hardening_item_1}}` *(Integration/Toolkit: `integrations/...` or `toolkits/...`)*
