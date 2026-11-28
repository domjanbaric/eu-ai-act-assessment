# High-Risk AI Classification

**Legal Basis:** Regulation (EU) 2024/1689 — Article 6, Annex I, Annex III.

An AI system is **High-Risk** if it falls under **Path A (Product Safety)** or **Path B (Sensitive Use Cases)**—unless the narrow Art. 6(3) derogation applies.

---

## Path A: Safety Component of Regulated Products (Art. 6(1) & Annex I)

High-risk if **both** conditions hold:
1. The AI system is intended to be used as a **safety component** of a product (or is itself a product) covered by EU harmonization legislation listed in **Annex I** (e.g., machinery, toys, radio equipment, medical devices / IVDs, civil aviation, motor vehicles, railway interoperability, marine equipment, lifts, pressure equipment, PPE); **AND**
2. That product is required to undergo a **third-party conformity assessment** under that Annex I legislation.

*(Main application date: August 2, 2027 per Art. 113(c).)*

---

## Path B: Standalone High-Risk Domains (Art. 6(2) & Annex III)

| Annex III Area | Covered Use Cases (Non-Prohibited) | Typical Codebase Indicators |
| :--- | :--- | :--- |
| **1. Biometrics** | Remote biometric identification (non-prohibited); biometric categorization by sensitive attributes (where permitted); emotion recognition (outside prohibited workplace/school contexts). | Face/voice/fingerprint verification vs. 1-to-many identification; biometric embedding matching. *(Note: 1-to-1 identity verification to confirm a user is who they claim to be is excluded from Annex III §1.)* |
| **2. Critical Infrastructure** | Safety components in management/operation of critical digital infrastructure, road traffic, or supply of water, gas, heating, electricity. | SCADA/ICS controllers, grid load-balancing AI, automated traffic control, water treatment control loops. |
| **3. Education & Vocational Training** | Determining access/admission; evaluating learning outcomes; assessing education level; monitoring/detecting prohibited behavior during tests (proctoring). | Automated essay/exam grading, admissions ranking, AI exam proctoring/cheating detection. |
| **4. Employment, Workers Management & Self-Employment** | Recruitment/selection (targeted job ads, filtering/analyzing applications, evaluating candidates); decisions on promotion, termination, task allocation based on behavior/traits, or monitoring/evaluating performance. | CV/resume parser & ranker, interview scoring AI, shift/task allocation ML, employee productivity scoring. |
| **5. Access to Essential Private & Public Services** | Public assistance/benefits eligibility; **creditworthiness / credit scoring** (except fraud detection!); **risk assessment & pricing for life and health insurance**; emergency call dispatch/triage (police, fire, medical). | Loan/credit approval models, insurance underwriting/pricing engines, 911/112 triage bots, welfare eligibility scorers. *(Financial fraud-detection models are explicitly carved out of §5(b).)* |
| **6. Law Enforcement** | Victim-risk assessment; polygraphs; reliability of evidence; re-offending risk (when not solely profiling under Art. 5(1)(d)); crime profiling during investigation. | Evidence analysis tools, policing risk-scoring systems. |
| **7. Migration, Asylum & Border Control** | Polygraphs; security/irregular-migration/health risk assessment; examining asylum/visa/residence applications; identity detection/recognition in border contexts. | Visa/asylum triage models, border biometric screening. |
| **8. Administration of Justice & Democratic Processes** | Assisting judicial authorities in researching/interpreting facts and law or ADR; influencing election/referendum outcomes or voting behavior (excluding purely administrative campaign tools). | Judicial decision-support AI, voter-persuasion microtargeting systems. |

---

## The Art. 6(3) Derogation (Exception to Annex III)

An Annex III system is **NOT** considered High-Risk if it **does not pose a significant risk of harm** to health, safety, or fundamental rights (including by not materially influencing decision outcomes), **AND** meets at least one of these 4 criteria:
1. Performs a **narrow procedural task** (e.g., converting unstructured data to structured form, routing documents);
2. **Improves the result of a previously completed human activity** (e.g., grammar/tone improvement);
3. **Detects decision-making patterns or deviations** from prior decision patterns without replacing or influencing human assessment without proper human review; OR
4. Performs a **preparatory task** to an assessment relevant to Annex III use cases (e.g., document indexing, translation, summarizing files before human review).

### Mandatory Constraints on Art. 6(3)
- **Profiling Override (Art. 6(3) final subparagraph):** If the AI system performs **profiling of natural persons**, it is **ALWAYS High-Risk**—the Art. 6(3) derogation **cannot** be used!
- **Documentation & Registration Duty (Art. 6(4) & Art. 49(2)):** A provider claiming the Art. 6(3) derogation **must document their written assessment before placing the system on the market** and register the system in the EU database.
- **Audit Action:** Never silently assume Art. 6(3) applies. Flag it as `Needs Legal Review + Written Art. 6(4) Assessment`.
