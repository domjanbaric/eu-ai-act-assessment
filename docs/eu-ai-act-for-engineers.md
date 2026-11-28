# The EU AI Act for Software & AI Engineers

A practical, plain-English guide to **Regulation (EU) 2024/1689**—focused on what actually changes in your architecture, code, documentation, and CI/CD pipelines.

> **Note:** This guide summarizes the enacted text of Regulation (EU) 2024/1689 for engineering orientation. It is not legal advice.

---

## 1. Does the EU AI Act Apply to Your Software?

The Act has **extraterritorial reach (Art. 2(1))**. Even if your company is outside the EU, it applies if:
- You place an AI system or General-Purpose AI (GPAI) model on the EU market, **or**
- The **output** produced by your AI system is used in the EU.

### Major Exclusions (Art. 2)
- Purely personal, non-professional use.
- Scientific R&D prior to placing on the market or putting into service (Art. 2(6)–(8)).
- **Open-source AI systems (Art. 2(12)):** Exempt **unless** they are prohibited (Art. 5), high-risk (Art. 6), or subject to transparency obligations (Art. 50). Monetizing, restricting use, or bundling into a commercial service can remove the exemption.
- **Open-source GPAI models (Art. 53(2)):** Exempt from certain documentation duties **unless** they pose **systemic risk** (Art. 51); copyright policy and training-data summary still apply.

---

## 2. Your Role Determines Your Obligations

| Role | Engineering Translation | Primary Duties |
| :--- | :--- | :--- |
| **Provider** (Art. 3(3)) | You build/train/fine-tune an AI system (or put your brand on it) and release it. | Full technical compliance (Arts. 8–17 for High-Risk; Art. 50 for Transparency; Arts. 53–55 for GPAI). |
| **Deployer** (Art. 3(4)) | You integrate and operate someone else's AI system in your product or internal ops. | Use per instructions, assign human oversight, monitor operation, retain logs (≥6 months), conduct FRIA if required (Arts. 26–27). |
| **Role Shift Trap (Art. 25)** | You take a general-purpose or third-party AI system, **substantially modify** it, or repurpose it into a **High-Risk** use case under your brand. | You legally **become the Provider** of that High-Risk system. |

---

## 3. The Four Risk Tiers (+ GPAI Models)

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. UNACCEPTABLE RISK (Art. 5) — BANNED                                  │
│    Social scoring, manipulative/exploitative AI, untargeted facial      │
│    scraping, workplace/school emotion recognition, most public RT-RBI.  │
├─────────────────────────────────────────────────────────────────────────┤
│ 2. HIGH-RISK (Art. 6, Annex I & Annex III) — STRICT ENGINEERING DUTIES  │
│    Safety components of regulated products (medical, automotive, etc.)  │
│    OR sensitive use cases: hiring/HR, credit scoring, education,        │
│    biometrics, critical infrastructure, law enforcement, justice.       │
├─────────────────────────────────────────────────────────────────────────┤
│ 3. LIMITED RISK / TRANSPARENCY (Art. 50) — DISCLOSURE & MARKING         │
│    Chatbots/assistants, synthetic audio/image/video/text, deepfakes,    │
│    emotion recognition or biometric categorization (where permitted).   │
├─────────────────────────────────────────────────────────────────────────┤
│ 4. MINIMAL RISK — VOLUNTARY CODES + AI LITERACY (Art. 4)                │
│    Spam filters, recommendation tweaks, code autocompletion, etc.       │
└─────────────────────────────────────────────────────────────────────────┘

+ GENERAL-PURPOSE AI (GPAI) MODELS (Chapter V, Arts. 51–55)
  Applies to foundation model providers: technical docs (Annex XI),
  downstream provider info (Annex XII), EU copyright policy, public
  training-data summary — plus red-teaming, risk mitigation, and incident
  reporting for systemic-risk models (e.g., > 10^25 FLOPs training compute).
```

---

## 4. What High-Risk Compliance Means in Engineering Terms

If your system is High-Risk, legal Articles translate directly into engineering artifacts:

| Article | Legal Requirement | Concrete Engineering Control |
| :--- | :--- | :--- |
| **Art. 9** | Risk Management System | Living risk register in repo, pre-release threat/failure evals, automated regression tests in CI. |
| **Art. 10** | Data & Data Governance | Dataset cards, provenance tracking, train/val/test split hygiene, bias & representativeness checks. |
| **Art. 11 & Annex IV** | Technical Documentation | Versioned system architecture doc, model/prompt specs, eval benchmarks, known limitations. |
| **Art. 12** | Record-Keeping (Logging) | Automatic, tamper-evident operational logs (input/output hashes, model+prompt versions, timestamps, overrides). |
| **Art. 13** | Transparency to Deployers | Clear Instructions for Use (accuracy metrics, hardware/API assumptions, human oversight requirements). |
| **Art. 14** | Human Oversight | Confidence gating, HITL approval workflows, override hooks, documented stop/kill switch. |
| **Art. 15** | Accuracy, Robustness & Cybersecurity | Adversarial/prompt-injection tests, drift monitoring, fallback behavior, dependency & model security. |
| **Art. 4** | AI Literacy (All Tiers!) | Team onboarding/runbooks so engineers and operators understand AI risks, limits, and safe use. |

---

## 5. Phased Implementation Timeline (Art. 113)

- **Aug 1, 2024:** Regulation entered into force.
- **Feb 2, 2025:** Prohibited AI practices (Art. 5) and AI literacy obligations (Art. 4) apply.
- **Aug 2, 2025:** GPAI model obligations (Chapter V), governance bodies, and penalty frameworks apply.
- **Aug 2, 2026:** General application date—including Annex III High-Risk obligations and Art. 50 transparency rules (check latest EU AI Office implementing acts/extensions for any sector-specific transition adjustments).
- **Aug 2, 2027:** Annex I High-Risk AI systems embedded in regulated products (e.g., medical devices, machinery, toys) apply.

---

## 6. Penalties Overview (Art. 99)

- **Prohibited AI (Art. 5):** Up to **€35M** or **7%** of worldwide annual turnover (whichever is higher).
- **High-Risk / Transparency / Other core obligations:** Up to **€15M** or **3%** of worldwide annual turnover.
- **Incorrect information to authorities:** Up to **€7.5M** or **1%** of worldwide annual turnover.
- *(Proportionate caps apply to SMEs and startups.)*

---

## Next Step: Audit Your Own Repo

Instead of mapping all of this manually, install the **`eu-ai-act` Agent Skill** from [`skills/eu-ai-act/`](../skills/eu-ai-act/SKILL.md) and ask your coding agent to inspect your repository, find exact gaps, and wire up the toolkits in [`toolkits/`](../toolkits/README.md).
