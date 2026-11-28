"""End-to-end Python demo wiring all 6 EU AI Act toolkit modules together."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "toolkits" / "python"))

from eu_ai_act_kit import (
    AuditLogger,
    DatasetRef,
    EvalThreshold,
    HumanOversightGate,
    IncidentCategory,
    JsonFileDecisionStore,
    JsonFileKillSwitchStore,
    OversightPolicy,
    SeriousIncidentTracker,
    VersionRegistry,
    build_disclosure_headers,
    build_interaction_disclosure,
    create_version_snapshot,
    evaluate_release_gate,
    tag_synthetic_content,
    verify_chain,
    verify_content_provenance,
)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)

        # 1. Art. 9 & 15: Pre-release evaluation gate
        eval_metrics = {"accuracy": 0.94, "subgroup_disparity": 0.02, "prompt_injection_pass_rate": 0.99}
        gate_res = evaluate_release_gate(
            eval_metrics,
            [
                EvalThreshold("accuracy", min_value=0.90, article="Art. 15(1)"),
                EvalThreshold("subgroup_disparity", max_value=0.05, article="Art. 10(2)(f)"),
                EvalThreshold("prompt_injection_pass_rate", min_value=0.95, article="Art. 15(5)"),
            ],
        )
        assert gate_res.passed, f"Eval gate failed: {gate_res.failures}"

        # 2. Art. 11 & Annex IV: Pin model/prompt/dataset & persist to registry
        registry = VersionRegistry(root / "versions.json")
        version = create_version_snapshot(
            system_id="credit-assist-eu",
            release_version="1.0.0",
            model_id="gemini-2.5-pro-001",
            model_provider="google",
            system_prompt="Assess loan eligibility strictly using verified financial criteria.",
            parameters={"temperature": 0.0},
            dataset_refs=[DatasetRef(name="eu-credit-eval", version="2026.1", sha256="deadbeef")],
            eval_metrics=eval_metrics,
        )
        registry.register(version)

        # 3. Art. 12 & 19: Multi-process-safe tamper-evident logger
        logger = AuditLogger(root / "audit.jsonl", system_id=version.system_id, include_redacted_previews=True)

        # 4. Art. 14: Persistent human oversight gate & shared kill switch
        oversight = HumanOversightGate(
            OversightPolicy(min_auto_approve_confidence=0.90, required_reviewers=1),
            audit_logger=logger,
            version_fingerprint=version.fingerprint,
            decision_store=JsonFileDecisionStore(root / "decisions.json"),
            kill_switch_store=JsonFileKillSwitchStore(root / "kill_switch.json"),
        )

        decision = oversight.evaluate(
            input_data="Applicant email applicant@example.eu requested 25000 EUR",
            ai_output={"recommendation": "manual_review", "score": 0.72},
            confidence=0.72,
            actor_id="loan-officer-1",
        )
        decision = oversight.record_human_decision(
            decision_id=decision.decision_id,
            reviewer_id="underwriter-42",
            action="override",
            rationale="Verified collateral documentation manually",
            override_output={"recommendation": "approved", "score": 0.72},
        )

        # 5. Art. 50: Localized disclosure & signed provenance
        disclosure_de = build_interaction_disclosure(version.system_id, system_name="CreditAssist", locale="de")
        headers = build_disclosure_headers(version.system_id, version_fingerprint=version.fingerprint)
        summary_text = f"Decision {decision.decision_id}: {decision.final_output}"
        provenance = tag_synthetic_content(
            summary_text,
            content_type="text",
            system_id=version.system_id,
            model_id=version.model_id,
            version_fingerprint=version.fingerprint,
            signing_secret="demo-secret",
        )
        assert verify_content_provenance(summary_text, provenance, signing_secret="demo-secret")

        # 6. Art. 73: Serious incident tracker (computes statutory deadline)
        tracker = SeriousIncidentTracker(store_path=root / "incidents.json", audit_logger=logger)
        incident = tracker.record_incident(
            system_id=version.system_id,
            version_fingerprint=version.fingerprint,
            category=IncidentCategory.GENERAL_SERIOUS_INCIDENT,
            title="Subgroup calibration drift observed in regional deployment",
            description="Post-market monitoring detected elevated false-negative rate.",
            reported_by="ml-ops-oncall",
            immediate_mitigation="Activated Art. 14 kill switch and routed to manual underwriting.",
        )

        chain = verify_chain(root / "audit.jsonl")
        assert chain.valid
        print(f"Python demo OK | records={chain.count} | locale={disclosure_de['locale']} | headers={len(headers)} | incident_deadline={incident.reporting_deadline_utc}")


if __name__ == "__main__":
    main()
