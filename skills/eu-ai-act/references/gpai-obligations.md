# General-Purpose AI (GPAI) Model Obligations

**Legal Basis:** Regulation (EU) 2024/1689 — Chapter V (Articles 51–55), Annex XI, Annex XII, Annex XIII (applicable since **August 2, 2025**).

## 1. Who Is Covered?

Applies to **providers of GPAI models**—models trained with large-scale data displaying significant generality, capable of competently performing a wide range of distinct tasks and integrated into downstream systems (Art. 3(63)).

- **Important Distinction:** Merely *calling* an LLM API (OpenAI, Anthropic, Google, Mistral, etc.) does **not** make you a GPAI model provider—you are building a downstream **AI system** (check High-Risk / Art. 50 / Art. 25 instead).
- **Fine-tuning / Modification Threshold (Recital 109):** Downstream modifiers only become GPAI providers for the *modification* when fine-tuning uses substantial compute (EU AI Office guidance uses a threshold of >1/3 of the original model's training compute, or >1/3 of the systemic-risk threshold for systemic-risk models). Verify current EU AI Office GPAI guidelines for borderline fine-tuning repos.

## 2. Obligations for All GPAI Model Providers (Art. 53)

1. **Technical Documentation (Art. 53(1)(a) & Annex XI):** Draw up and maintain up-to-date model documentation (architecture, parameters, training/testing process, compute used, energy consumption, eval results) for the AI Office and national authorities upon request.
2. **Downstream Provider Information (Art. 53(1)(b) & Annex XII):** Provide clear documentation enabling downstream AI system providers to understand capabilities, limitations, acceptable use, and integration requirements.
3. **EU Copyright Policy (Art. 53(1)(c)):** Put in place a policy to comply with EU copyright law—specifically respecting **text and data mining (TDM) opt-outs** under Article 4(3) of Directive (EU) 2019/790 (e.g., `robots.txt` and machine-readable opt-out protocols).
4. **Public Training-Data Summary (Art. 53(1)(d)):** Draw up and make **publicly available** a sufficiently detailed summary of the content used for training, following the AI Office's official template.

### Open-Source GPAI Model Exemption (Art. 53(2))
GPAI models released under a **free and open-source license** (allowing access, usage, modification, and distribution, with weights, architecture, and usage info made publicly available) are **exempt from Art. 53(1)(a) and (b)** (Annex XI & XII docs)—**EXCEPT**:
- **Copyright policy (Art. 53(1)(c))** and **public training-data summary (Art. 53(1)(d))** STILL APPLY.
- The exemption does **NOT** apply if the model presents **systemic risk** (Art. 51).
- Monetization removes the open-source exemption (Recital 103).

## 3. Additional Obligations for GPAI Models with Systemic Risk (Arts. 51 & 55)

A GPAI model has **systemic risk** if it has high-impact capabilities—presumed when cumulative training compute exceeds **$10^{25}$ FLOPs** (Art. 51(2))—or is designated by the European Commission based on Annex XIII criteria.

Additional duties under **Art. 55(1)**:
1. **Model Evaluations & Adversarial Testing (Red-Teaming):** Perform standardized evaluations and adversarial testing to identify and mitigate systemic risks (Art. 55(1)(a)).
2. **Systemic Risk Assessment & Mitigation:** Continuously assess and mitigate possible EU-level systemic risks (Art. 55(1)(b)).
3. **Serious Incident Tracking & Reporting:** Document and report serious incidents and corrective measures without undue delay to the AI Office and national authorities (Art. 55(1)(c)).
4. **Cybersecurity Protection:** Ensure adequate cybersecurity protection for the model weights and physical infrastructure (Art. 55(1)(d)).
5. **AI Office Notification (Art. 52):** Notify the European Commission within **2 weeks** of meeting the systemic-risk criteria.
