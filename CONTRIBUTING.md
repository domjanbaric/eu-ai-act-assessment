# Contributing to EU AI Act Skill & Engineering Toolkit

Contributions are welcome from software engineers, ML practitioners, security researchers, and legal/compliance reviewers.

## Areas Where Contributions Help Most

1. **Legal & Regulatory Accuracy (`skills/eu-ai-act/references/`)**
   - Cite exact Articles, paragraphs, and Annex sections of Regulation (EU) 2024/1689.
   - Include official EU AI Office guidelines, delegated/implementing acts, or CEN-CENELEC harmonized standard references with effective dates when updating rules.
   - Keep each reference file focused and concise so agent progressive disclosure stays token-efficient.

2. **Language-Agnostic Specs & New Toolkit Languages (`toolkits/`)**
   - Every new toolkit capability starts with a concise specification in `toolkits/specs/`.
   - Reference implementations (`toolkits/python/`, `toolkits/typescript/`, or new languages like Go, Rust, Java, C#) should prefer **zero or minimal runtime dependencies** so teams can adopt or vendor them easily.
   - Include unit tests covering happy paths, edge cases, and tamper/failure detection.

3. **Real-World Audit Patterns (`skills/eu-ai-act/SKILL.md`)**
   - Improve detection heuristics for AI SDKs, agent frameworks, vector stores, biometric libraries, CI/CD pipelines, and evaluation harnesses.

## Running Checks Before Opening a PR

```bash
# Python toolkit tests
python3 -m unittest discover -s toolkits/python/tests -v

# TypeScript toolkit tests (Node 22+)
node --test toolkits/typescript/tests/toolkit.test.ts
```

## Disclaimer Principle

Never present any skill output, template, or toolkit as formal legal advice or conformity certification. Keep outputs factual, traceable to Articles, and explicit about what still requires human legal review.
