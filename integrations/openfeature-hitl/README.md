# OpenFeature Kill Switch & Durable HITL (Article 14)

**Legal Basis:** Regulation (EU) 2024/1689 — Art. 14(4)(c)–(e) (human oversight, override/reversal, and immediate "stop" button / kill switch).

In distributed production services, do **not** rely on an in-memory boolean or local file for your Art. 14 kill switch or pending human approvals. Instead:
1. Back `HumanOversightGate`'s kill switch with **OpenFeature** (which works across **LaunchDarkly, Flagsmith, PostHog, Statsig, Split, Unleash**, or env flags) using `OpenFeatureKillSwitchStore`.
2. Use a durable workflow engine (**LangGraph `interrupt()`** or **Temporal**) for human-in-the-loop (HITL) pauses that survive restarts and deploys.

---

## 1. Distributed Kill Switch via OpenFeature

### Python (`openfeature-sdk`)
```python
from openfeature import api
from eu_ai_act_kit import HumanOversightGate
from integrations.openfeature_hitl.python_adapter import OpenFeatureKillSwitchStore

of_client = api.get_client()
ks_store = OpenFeatureKillSwitchStore(
    of_client,
    flag_key="ai.credit_scorer.kill_switch",
    fail_closed=True,  # Art. 14 safe default: halt automation if flag provider is unreachable
)
gate = HumanOversightGate(kill_switch_store=ks_store, audit_logger=logger)
```

### TypeScript (`@openfeature/server-sdk`)
```ts
import { OpenFeature } from "@openfeature/server-sdk";
import { HumanOversightGate } from "../../toolkits/typescript/src/index.ts";
import { OpenFeatureKillSwitchStore } from "./ts_adapter.ts";

const client = OpenFeature.getClient();
const ksStore = new OpenFeatureKillSwitchStore({
  client,
  flagKey: "ai.credit_scorer.kill_switch",
  failClosed: true,
});
const gate = new HumanOversightGate({ killSwitchStore: ksStore, auditLogger });
```

---

## 2. Durable Human-in-the-Loop with LangGraph (`interrupt()`)

```python
from langgraph.types import interrupt
from eu_ai_act_kit import AuditLogger

def human_oversight_node(state: dict, *, audit_logger: AuditLogger, version_fp: str) -> dict:
    # Escalate when confidence is below Art. 14 policy threshold
    if state["confidence"] < 0.85 or state.get("high_impact"):
        human_review = interrupt(
            {
                "article": "Art. 14(4)(d)",
                "ai_output": state["candidate_decision"],
                "confidence": state["confidence"],
                "instructions": "Approve, override (with rationale), or reject this AI output.",
            }
        )
        audit_logger.log_event(
            event_type="human_override" if human_review["action"] == "override" else "human_review",
            version_fingerprint=version_fp,
            input_data={"ai_output": state["candidate_decision"]},
            output_data=human_review,
            actor_id=human_review["reviewer_id"],
            metadata={"article": "14(4)(d)"},
        )
        return {**state, "final_decision": human_review["final_output"], "oversight_status": human_review["action"]}

    return {**state, "final_decision": state["candidate_decision"], "oversight_status": "auto_approved"}
```

## 3. Durable HITL Pattern with Temporal Signals
- Run inference inside an **Activity** (logging to OTel + Art. 12 `AuditLogger`).
- If `confidence < threshold`, block the **Workflow** on `workflow.wait_condition(lambda: review_signal is not None)` with a SLA timeout that routes to a safe fallback (never auto-approving on timeout for high-risk decisions).
- Expose an API endpoint that sends the human reviewer's `{ reviewer_id, action, rationale, override_output }` as a Temporal **Signal**, then logs the Art. 14(4)(d) decision to the Art. 12 audit trail.
