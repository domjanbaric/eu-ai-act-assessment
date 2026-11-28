# Deployer Obligations, FRIA & AI Literacy

**Legal Basis:** Regulation (EU) 2024/1689 — Articles 4, 26, 27.

## 1. AI Literacy — Applies to ALL Providers & Deployers (Art. 4)

- **Effective since February 2, 2025** — applies across **all risk tiers** (including Minimal Risk!).
- Providers and deployers must take measures to ensure, to their best extent, a **sufficient level of AI literacy** of their staff and other persons dealing with the operation and use of AI systems on their behalf, considering technical knowledge, experience, education, training, and deployment context.
- **Engineering / Repo Evidence:** Internal AI usage guidelines, engineering runbooks, prompt/model safety docs, operator training records, and documented system limitations.

## 2. Deployer Obligations for High-Risk AI Systems (Art. 26)

If your organization operates a High-Risk AI system provided by a third party (without triggering an Art. 25 role shift):

1. **Follow Instructions for Use (Art. 26(1)):** Implement technical and organizational measures matching the provider's IFU.
2. **Assign Qualified Human Oversight (Art. 26(2)):** Assign oversight to natural persons with the necessary competence, training, authority, and support.
3. **Input Data Quality (Art. 26(4)):** To the extent the deployer controls input data, ensure it is relevant and sufficiently representative for the intended purpose.
4. **Monitoring & Incident Escalation (Art. 26(5)):** Monitor operation per IFU; if risk is suspected, inform the provider/distributor and suspend use; report serious incidents immediately to the provider, importer/distributor, and market surveillance authorities.
5. **Log Retention (Art. 26(6)):** Keep automatically generated logs under deployer control for an appropriate period—**at least 6 months** unless EU/national law (e.g., financial regulation) requires longer.
6. **Workplace Notification (Art. 26(7)):** Before putting a High-Risk AI system into service in the workplace, **inform workers' representatives and affected workers** that they will be subject to the system.
7. **Affected-Person Notification (Art. 26(11)):** Inform natural persons when they are subject to decisions (or assisted decisions) made by Annex III High-Risk AI systems. (See also **Art. 86** right to explanation of individual decision-making.)
8. **GDPR DPIA Cooperation (Art. 26(9)):** Use Art. 13 IFU information to fulfill Data Protection Impact Assessment obligations under GDPR Art. 35 where applicable.

## 3. Fundamental Rights Impact Assessment — FRIA (Art. 27)

Mandatory **prior to first deployment** for:
- Deployers that are **bodies governed by public law** or **private entities providing public services** deploying any Annex III High-Risk AI system (except Annex III §2 critical infrastructure); **AND**
- **Any deployer** (public or private) deploying High-Risk AI systems for **creditworthiness / credit scoring** (Annex III §5(b)) or **life/health insurance risk assessment & pricing** (Annex III §5(c)).

A FRIA must document (Art. 27(1)):
1. The deployer's processes in which the High-Risk AI system will be used in line with its intended purpose;
2. Period of time and frequency of intended use;
3. Categories of natural persons and groups likely to be affected;
4. Specific risks of harm likely to impact those persons/groups;
5. Implementation of human oversight measures per the IFU;
6. Measures to take if risks materialize (internal governance and complaint mechanisms).

- **Notification Duty (Art. 27(3)):** Notify the relevant market surveillance authority of the FRIA results (using the AI Office template once published).
- **Template:** Use [resources/fria-template.md](../resources/fria-template.md).
