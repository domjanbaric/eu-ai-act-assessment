# Prohibited AI Practices (Article 5)

**Legal Basis:** Regulation (EU) 2024/1689 — Article 5 (applicable since **February 2, 2025**).
**Maximum Penalty:** Up to **€35M** or **7%** of worldwide annual turnover (Art. 99(3)).

Always screen for Art. 5 red flags **first** during any codebase audit. Any match is a **P0 Blocker** requiring immediate legal escalation and architectural redesign.

## The 8 Prohibited Practices (Art. 5(1))

| Clause | Prohibition | Codebase / Feature Red Flags to Look For |
| :--- | :--- | :--- |
| **Art. 5(1)(a)** | **Subliminal, purposefully manipulative, or deceptive techniques** that materially distort behavior and cause (or are reasonably likely to cause) significant harm. | Dark-pattern nudging loops optimizing against user welfare, covert persuasion prompts, deceptive impersonation targeting impaired decision-making. |
| **Art. 5(1)(b)** | **Exploitation of vulnerabilities** (age, disability, social/economic situation) to materially distort behavior causing significant harm. | Targeting minors, elderly, or financially distressed users with personalized manipulative pricing, gambling/addiction loops, or predatory financial offers. |
| **Art. 5(1)(c)** | **Social scoring** classifying persons over time based on social behavior or inferred personality characteristics leading to detrimental/unfavorable treatment in unrelated contexts or disproportionate to behavior. | Cross-context citizen/user "trustworthiness" or "social behavior" scores driving access to housing, loans, employment, or public benefits. |
| **Art. 5(1)(d)** | **Individual crime-risk prediction** assessing risk of committing a criminal offence based *solely* on profiling or personality traits/characteristics. *(Exception: supporting human assessment based on objective, verifiable facts directly linked to criminal activity.)* | Recidivism or pre-crime scoring models ingesting demographic/behavioral profiles without objective offence linkage. |
| **Art. 5(1)(e)** | **Untargeted scraping of facial images** from the internet or CCTV footage to create or expand facial recognition databases. | Crawlers/scrapers collecting faces from web/social media/CCTV into face-embedding vector DBs (`face_recognition`, `insightface`, `deepface`, `ArcFace`). |
| **Art. 5(1)(f)** | **Emotion recognition in workplaces and educational institutions.** *(Narrow exception: strictly medical or safety reasons, e.g., driver/pilot fatigue or therapeutic use.)* | Webcam/audio/keystroke sentiment or affect inference (`fer`, `affectiva`, `deepface` emotion, vocal-stress classifiers) inside HR, employee-monitoring, proctoring, or classroom tools. |
| **Art. 5(1)(g)** | **Biometric categorization** inferring sensitive attributes (race, political opinions, trade union membership, religious/philosophical beliefs, sex life, sexual orientation) from biometric data. *(Narrow law-enforcement exception for lawfully acquired datasets.)* | Models classifying race, religion, political leaning, or sexual orientation from face/voice/gait embeddings. |
| **Art. 5(1)(h)** | **Real-time remote biometric identification (RT-RBI) in publicly accessible spaces** for law enforcement, except strictly enumerated, judicially authorized exceptions (targeted search for missing persons/trafficking victims, imminent terrorist threat, locating suspects of specified serious crimes under Art. 5(2)–(7)). | Live CCTV/camera feed matching against biometric watchlists in public venues. |

## Audit Guidance
- If a repository contains facial/biometric embeddings, emotion classifiers, user scoring pipelines, or persuasive/behavioral optimization loops, flag the exact files and verify the deployment context immediately.
- Note that **Art. 2(12) open-source exemptions do NOT apply** to Art. 5 prohibited systems.
