# Spec: Serious Incident Reporting & Deadline Tracking (Article 73)

**Legal Basis:** Regulation (EU) 2024/1689 — Article 73(1)–(6) (Reporting of serious incidents).

Use this spec to implement Art. 73 incident tracking in **any language** (or adopt `toolkits/python/eu_ai_act_kit/incidents.py` / `toolkits/typescript/src/incidents.ts`).

---

## 1. Statutory Deadlines (Art. 73(2)–(4))

| Category | Statutory Deadline | Legal Basis | Examples |
| :--- | :--- | :--- | :--- |
| `widespread_or_critical_infrastructure` | **2 days** | Art. 73(4) | Widespread infringement of fundamental rights or serious & irreversible disruption of critical infrastructure |
| `death` | **10 days** | Art. 73(3) | Death of a person |
| `general_serious_incident` | **15 days** | Art. 73(2) | Serious harm to health, property, environment, or fundamental rights |

## 2. Required Behaviors
1. **Automatic Deadline Calculation:** Given `category` and `detected_at_utc`, compute `reporting_deadline_utc` and attach exact Article citation.
2. **Audit Log Linkage:** Emit an `"incident"` event to the Art. 12 `AuditLogger` capturing `incident_id`, `version_fingerprint`, and `reporting_deadline_utc`.
3. **Overdue Alerting:** Provide `overdue_incidents(now_utc)` returning unnotified incidents past their statutory deadline.
4. **Authority Notification Export:** Render a structured Markdown notification draft for EU Market Surveillance Authorities including system ID, version fingerprint, affected groups, summary, and immediate containment actions (e.g., Art. 14 kill-switch activation).
