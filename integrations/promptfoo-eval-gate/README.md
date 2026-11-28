# Promptfoo EU AI Act Evaluation & Red-Team CI Gate (Articles 9, 10, 15 & 50)

**Legal Basis:** Regulation (EU) 2024/1689 — Art. 9(6)–(8) (pre-release risk testing against defined thresholds), Art. 10(2)(f) (bias testing), Art. 15(5) (adversarial robustness / prompt-injection resilience), Art. 50(1) (AI identity disclosure).

Rather than inventing a custom eval runner, wire **[Promptfoo](https://www.promptfoo.dev/)** (or **Inspect AI** / **DeepEval**) directly into GitHub Actions so every prompt or model PR is automatically tested for EU AI Act risks before merge.

## Quick Start

1. Copy [`promptfooconfig.eu-ai-act.yaml`](./promptfooconfig.eu-ai-act.yaml) into your repository root.
2. Point `providers:` to your pinned model / HTTP API endpoint.
3. Run locally or in CI:
   ```bash
   npx promptfoo@latest eval -c promptfooconfig.eu-ai-act.yaml --fail-on-error
   ```

## GitHub Actions PR Gate Snippet

```yaml
name: EU AI Act Eval Gate (Art. 9 & 15)
on:
  pull_request:
    paths:
      - "prompts/**"
      - "src/ai/**"
      - "promptfooconfig.eu-ai-act.yaml"

jobs:
  eu-ai-act-eval:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "22"
      - name: Run Promptfoo EU AI Act Compliance Evals
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: |
          npx promptfoo@latest eval \
            -c integrations/promptfoo-eval-gate/promptfooconfig.eu-ai-act.yaml \
            --output eval-results.json \
            --fail-on-error
      - name: Archive Eval Evidence (Annex IV §2(g))
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: eu-ai-act-eval-evidence
          path: eval-results.json
          retention-days: 90
```
