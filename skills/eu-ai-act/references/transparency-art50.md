# Transparency Obligations (Article 50)

**Legal Basis:** Regulation (EU) 2024/1689 — Article 50 (applicable from **August 2, 2026**).
**Important:** Open-source exemptions under Art. 2(12) do **NOT** exempt AI systems from Art. 50!

Art. 50 applies across risk tiers whenever an AI system interacts directly with people or generates/manipulates content.

## The Four Art. 50 Transparency Duties

| Clause | Who | Trigger Condition | Required Control & Codebase Check |
| :--- | :--- | :--- | :--- |
| **Art. 50(1)** | **Provider** | AI system intended to **interact directly with natural persons** (e.g., chatbots, voice assistants, AI support agents). | Inform users clearly that they are interacting with an AI system—**unless obvious** to a reasonably well-informed, observant, and circumspect person. Check chat UIs, voice greetings, and API metadata. *(Law-enforcement exception applies.)* |
| **Art. 50(2)** | **Provider** | AI system (including GPAI systems) generating **synthetic audio, image, video, or text content**. | Mark outputs in a **machine-readable format** and ensure they are **detectable as artificially generated or manipulated** (e.g., C2PA Content Credentials, cryptographic provenance headers, robust watermarks/fingerprints). *(Exceptions: purely assistive standard editing, non-substantial input alteration, or authorized law enforcement.)* |
| **Art. 50(3)** | **Deployer** | Operating an **emotion recognition** or **biometric categorization** system (only where NOT prohibited by Art. 5!). | Inform the natural persons exposed to the system of its operation and process personal data in accordance with GDPR / EU data protection law. |
| **Art. 50(4)** | **Deployer** | Generating or manipulating **deepfakes** (image, audio, video resembling existing persons/objects/events falsely appearing authentic), OR generating/manipulating **text published to inform the public on matters of public interest**. | **Disclose** that the content has been artificially generated or manipulated. *(Exception for public-interest text: if the content underwent human review/editorial control and a natural/legal person holds editorial responsibility; artistic/satirical works require non-hampering disclosure.)* |

## Timing & Accessibility (Art. 50(5))
- Disclosures must be provided in a **clear and distinguishable manner at the latest at the time of the first interaction or exposure**.
- Disclosures must conform to applicable **accessibility requirements** (e.g., screen-reader compatible ARIA labels, non-color-only indicators, clear plain language).

## Codebase Audit Signals
- **Chat / Voice / Agent endpoints & UIs:** Look for React/Vue/HTML chat components, Slack/WhatsApp/email bots, or telephony scripts—verify an explicit AI disclosure appears on first turn.
- **Content generation pipelines:** Look for image (`dall-e`, `imagen`, `stable-diffusion`, `flux`), audio/TTS (`elevenlabs`, `whisper`/TTS), video, or automated article/news publishers—verify machine-readable provenance metadata (Art. 50(2)) and visible user labels (Art. 50(4)).
- **Recommended Toolkit:** `toolkits/specs/transparency-disclosure.md` (and Python/TypeScript `transparency` modules).
