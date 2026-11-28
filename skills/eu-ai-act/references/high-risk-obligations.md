# High-Risk AI Provider Obligations

**Legal Basis:** Regulation (EU) 2024/1689 — Chapter III, Section 2 (Articles 8–15), Section 3 (Articles 16–22), Section 5 (Articles 43–49), Chapter IX (Articles 72–73), Annex IV.

## 1. Core Engineering Requirements (Arts. 9–15)

| Article | Obligation | What to Verify in Code, Docs & CI/CD |
| :--- | :--- | :--- |
| **Art. 9** | **Risk Management System** | Continuous lifecycle process: identify foreseeable risks & reasonably foreseeable misuse, estimate/evaluate risks, adopt mitigation measures, run targeted pre-market tests against defined metrics/thresholds. Check for a versioned Risk Register + CI eval/regression suite. |
| **Art. 10** | **Data & Data Governance** | For trained/fine-tuned models: governance over design choices, collection/origin, annotation/cleaning, assumptions, availability/quantity/suitability, **bias examination & mitigation**, and gap identification. Datasets must be relevant, sufficiently representative, and as error-free and complete as possible. |
| **Art. 11 & Annex IV** | **Technical Documentation** | Drawn up **before** market placement and kept up to date. Must cover: general description & intended purpose, system architecture & algorithms, model/prompt/software versions, data & training/eval methodologies, validation/test metrics (accuracy, robustness, bias across subgroups), human oversight design, cybersecurity measures, and applied standards. |
| **Art. 12** | **Record-Keeping (Automatic Logging)** | Built-in capability to automatically record events (`logs`) over the system's lifetime enabling traceability of risks, substantial modifications, and post-market monitoring. For Annex III §1(a) biometrics: period of each use, reference DB, matched inputs, verifying human IDs. Logs must be tamper-evident, structured, and retained (Art. 19: at least **6 months** unless law specifies otherwise). |
| **Art. 13** | **Transparency & Instructions for Use** | Sufficiently transparent for deployers to interpret output and use appropriately. Must ship **Instructions for Use (IFU)** specifying: provider identity, capabilities & limitations, accuracy/robustness/cybersecurity levels, known foreseeable misuse risks, human oversight measures, computational/hardware requirements, expected lifetime & maintenance, and logging interpretation. |
| **Art. 14** | **Human Oversight** | Designed to be effectively overseen by natural persons during use: understand capacities/limitations, prevent **automation bias**, correctly interpret outputs, decide not to use/disregard/override/reverse outputs, and **intervene or interrupt via a "stop" button / kill switch**. (For Annex III §1(a) biometrics: dual-person verification before action.) |
| **Art. 15** | **Accuracy, Robustness & Cybersecurity** | Declare accuracy metrics in IFU; resilient to errors, faults, inconsistencies, and **adversarial attacks** (data poisoning, model poisoning, adversarial inputs / prompt injection, confidentiality attacks, model flaws); graceful degradation / fail-safe fallback plans. |

## 2. Organizational & Lifecycle Duties (Arts. 16–22, 43–49, 72–73)

- **Quality Management System (Art. 17):** Written policies/procedures covering compliance strategy, design/development controls, testing/validation, data management, risk management, post-market monitoring, incident reporting, and record-keeping. (Proportionate to company size.)
- **Retention of Docs & Logs (Arts. 18–19):** Keep Annex IV tech docs, QMS docs, and EU Declaration of Conformity for **10 years** after market placement; keep automatically generated logs under provider control for at least **6 months**.
- **Conformity Assessment (Art. 43), EU Declaration of Conformity (Art. 47) & CE Marking (Art. 48):**
  - Most Annex III systems may use **internal control (Annex VI)** if harmonized standards are applied (Annex III §1 biometrics requires Notified Body assessment under Annex VII if standards are not fully applied).
  - Annex I systems follow the sectoral conformity assessment procedure.
- **EU Database Registration (Art. 49):** Register High-Risk Annex III systems in the EU AI database before market placement.
- **Post-Market Monitoring (Art. 72):** Active, systematic plan to collect and analyze performance/risk data throughout the system's lifetime.
- **Serious Incident Reporting (Art. 73):** Report serious incidents (death/serious health harm, critical infrastructure disruption, fundamental rights infringement, serious property/environmental harm) to market surveillance authorities—generally within **15 days** (or **2 days** for widespread infringement/critical infrastructure, **10 days** for death).

## 3. High-Impact CI/CD Checks for High-Risk Repos
- Model & prompt identifiers pinned to immutable versions/hashes (no unpinned `-latest` tags in production).
- Automated evaluation & bias/adversarial test suite runs on model/prompt/data PRs before merge/deploy.
- Annex IV documentation & Risk Register versioned in repo alongside code changes.
- Automated audit-log schema and tamper-chain verification in integration tests.
