# Scope, Operator Roles & Open-Source Rules

**Legal Basis:** Regulation (EU) 2024/1689 — Articles 2, 3, 25, 28, 113.

## 1. Territorial & Material Scope (Art. 2)

The EU AI Act applies to:
- **Providers** placing AI systems or General-Purpose AI (GPAI) models on the EU market or putting AI systems into service in the EU, regardless of where the provider is established (Art. 2(1)(a)).
- **Deployers** of AI systems located in the EU (Art. 2(1)(b)).
- **Providers and Deployers outside the EU** where the **output produced by the AI system is used in the EU** (Art. 2(1)(c)).
- **Importers, Distributors, Product Manufacturers**, and **Authorized Representatives** in the EU supply chain (Art. 2(1)(d)–(f)).

### Key Exclusions (Art. 2(3)–(12))
- **Military, defence, and national security** exclusive use (Art. 2(3)).
- **Scientific research and development:** AI systems/models specifically developed and put into service for the sole purpose of scientific R&D (Art. 2(6)), plus pre-market R&D/testing activities prior to market placement (Art. 2(8), excluding real-world testing under Art. 60).
- **Purely personal, non-professional activity** by natural persons (Art. 2(10)).
- **Free and open-source AI systems (Art. 2(12)):** Exempt **UNLESS** the AI system:
  1. Is placed on the market or put into service as a **High-Risk AI system** (Art. 6), **OR**
  2. Falls under **Prohibited practices** (Art. 5), **OR**
  3. Falls under **Transparency obligations** (Art. 50).
  - *Recital 103 caveat:* Monetization (paid access, paid technical support beyond cost, ads, or personal-data monetization except for security/compatibility) removes the free & open-source exemption.

## 2. Definition of "AI System" (Art. 3(1))

A machine-based system designed to operate with varying levels of autonomy, that may exhibit adaptiveness after deployment, and that—for explicit or implicit objectives—infers from input it receives how to generate outputs such as predictions, content, recommendations, or decisions that can influence physical or virtual environments.
- *Excluded in practice (Recital 12):* Purely deterministic traditional software or fixed hand-coded rules without inference capability.

## 3. Operator Roles (Art. 3)

| Role | Definition | Typical Repo Pattern |
| :--- | :--- | :--- |
| **Provider** (Art. 3(3)) | Develops (or has developed) an AI system/GPAI model and places it on the market or puts it into service under its own name/trademark. | Product repo shipping an AI feature/API/SaaS or training/packaging a model. |
| **Deployer** (Art. 3(4)) | Natural or legal person using an AI system under its authority (outside personal non-professional use). | Internal tooling or ops integrating a vendor's AI product without modifying it. |
| **Importer** (Art. 3(6)) | EU-based entity placing an AI system bearing a non-EU entity's trademark on the EU market. | EU reseller/subsidiary distributing a non-EU AI system. |
| **Distributor** (Art. 3(7)) | Supply chain entity making an AI system available on the EU market (other than provider/importer). | Marketplace or channel partner. |

## 4. The Art. 25 "Role Shift" Trap (Critical for AI App Builders!)

Under **Article 25(1)**, any distributor, importer, **deployer**, or third party **becomes legally considered the Provider of a High-Risk AI system** if they:
1. Put their **name or trademark** on an already marketed/in-service High-Risk AI system (Art. 25(1)(a));
2. Make a **substantial modification** to a High-Risk AI system such that it remains high-risk (Art. 25(1)(b)); OR
3. **Modify the intended purpose** of an AI system (including a **General-Purpose AI system / LLM API** like GPT/Claude/Gemini/Llama!) that was not previously high-risk, turning it into a **High-Risk AI system** (Art. 25(1)(c)).

> **Engineering Takeaway:** Calling a third-party foundation model API via prompt engineering or RAG to screen job applicants (Annex III §4) or score creditworthiness (Annex III §5(b)) makes **your organization the Provider** of a High-Risk AI system under Art. 25(1)(c).

## 5. Key Timeline Milestones (Art. 113)

- **Feb 2, 2025:** Prohibited AI practices (Art. 5) & AI literacy (Art. 4).
- **Aug 2, 2025:** GPAI model obligations (Chapter V), governance & penalties.
- **Aug 2, 2026:** General application date (Annex III High-Risk, Art. 50 Transparency, Deployer duties).
- **Aug 2, 2027:** Annex I High-Risk AI systems embedded in regulated products.
- *(Note: Always verify whether newer EU Commission implementing acts or transitional amendments affect specific deadlines.)*
