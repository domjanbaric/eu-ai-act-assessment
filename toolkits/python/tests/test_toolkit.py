"""Unit tests for the zero-dependency Python EU AI Act engineering toolkit."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eu_ai_act_kit import (
    AuditLogger,
    DatasetRef,
    DecisionStatus,
    HumanOversightGate,
    OversightPolicy,
    build_disclosure_headers,
    build_interaction_disclosure,
    create_version_snapshot,
    diff_versions,
    is_unpinned_model_id,
    redact_pii,
    requires_public_interest_disclosure,
    tag_synthetic_content,
    verify_chain,
    verify_content_provenance,
)


class TestLoggingAndTraceability(unittest.TestCase):
    def test_hash_chain_and_tamper_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "audit.jsonl"
            logger = AuditLogger(log_path, system_id="credit-scorer", include_redacted_previews=True)

            r1 = logger.log_inference(
                version_fingerprint="fp-1",
                input_data="Applicant email alice@example.com phone +49 151 2345 6789",
                output_data={"approved": True},
                latency_ms=42.5,
                confidence=0.91,
                actor_id="user-1",
            )
            r2 = logger.log_inference(
                version_fingerprint="fp-1",
                input_data="Applicant 2",
                output_data={"approved": False},
            )

            self.assertEqual(r2.prev_hash, r1.record_hash)
            self.assertIn("[REDACTED_EMAIL]", r1.input_preview or "")
            self.assertIn("[REDACTED_PHONE]", r1.input_preview or "")
            self.assertNotIn("alice@example.com", r1.input_preview or "")

            res = verify_chain(log_path)
            self.assertTrue(res.valid)
            self.assertEqual(res.count, 2)

            # Tamper with record 0 and ensure verify_chain catches it.
            lines = log_path.read_text(encoding="utf-8").splitlines()
            tampered = json.loads(lines[0])
            tampered["confidence"] = 0.99
            lines[0] = json.dumps(tampered)
            log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            tampered_res = verify_chain(log_path)
            self.assertFalse(tampered_res.valid)
            self.assertEqual(tampered_res.error_index, 0)

    def test_pii_redaction_helper(self) -> None:
        cleaned = redact_pii("Contact bob@corp.eu or IBAN DE89370400440532013000")
        self.assertIn("[REDACTED_EMAIL]", cleaned)
        self.assertIn("[REDACTED_IBAN]", cleaned)


class TestVersioningAndLineage(unittest.TestCase):
    def test_unpinned_model_rejected_and_diff_detects_substantial_change(self) -> None:
        self.assertTrue(is_unpinned_model_id("gpt-4o-latest"))
        self.assertFalse(is_unpinned_model_id("gpt-4o-2024-11-20"))

        with self.assertRaises(ValueError):
            create_version_snapshot(
                system_id="hr-screener",
                release_version="1.0.0",
                model_id="gemini-pro-latest",
                model_provider="google",
                system_prompt="Screen resumes fairly.",
            )

        v1 = create_version_snapshot(
            system_id="hr-screener",
            release_version="1.0.0",
            model_id="gemini-2.5-pro-001",
            model_provider="google",
            system_prompt="Screen resumes fairly.",
            parameters={"temperature": 0.1},
            dataset_refs=[DatasetRef(name="eval-hr", version="v1", sha256="abc123")],
        )
        v2 = create_version_snapshot(
            system_id="hr-screener",
            release_version="1.1.0",
            model_id="gemini-2.5-pro-001",
            model_provider="google",
            system_prompt="Screen resumes with updated rubric.",
            parameters={"temperature": 0.1},
            dataset_refs=[DatasetRef(name="eval-hr", version="v1", sha256="abc123")],
        )

        self.assertNotEqual(v1.fingerprint, v2.fingerprint)
        diff = diff_versions(v1, v2)
        self.assertEqual(diff.changed_fields, ("prompt_hash",))
        self.assertTrue(diff.requires_substantial_modification_review)


class TestTransparency(unittest.TestCase):
    def test_headers_interaction_and_provenance_verification(self) -> None:
        disclosure = build_interaction_disclosure("support-bot", system_name="Acme Assistant")
        self.assertEqual(disclosure["article"], "50(1)")
        self.assertIn("Acme Assistant", disclosure["notice"])

        headers = build_disclosure_headers("support-bot", version_fingerprint="fp-abc")
        self.assertEqual(headers["X-AI-Generated"], "true")
        self.assertEqual(headers["X-AI-Version-Fingerprint"], "fp-abc")

        self.assertTrue(requires_public_interest_disclosure(human_reviewed=False, editorial_owner=None))
        self.assertTrue(requires_public_interest_disclosure(human_reviewed=True, editorial_owner=""))
        self.assertFalse(requires_public_interest_disclosure(human_reviewed=True, editorial_owner="News Desk GmbH"))

        prov = tag_synthetic_content(
            "Breaking AI summary text",
            content_type="text",
            system_id="news-gen",
            model_id="model-2026-01",
            signing_secret="top-secret",
        )
        self.assertTrue(verify_content_provenance("Breaking AI summary text", prov, signing_secret="top-secret"))
        self.assertFalse(verify_content_provenance("Altered text", prov, signing_secret="top-secret"))
        self.assertFalse(verify_content_provenance("Breaking AI summary text", prov, signing_secret="wrong-secret"))


class TestHumanOversight(unittest.TestCase):
    def test_threshold_dual_review_override_and_kill_switch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "oversight.jsonl"
            logger = AuditLogger(log_path, system_id="biometric-gate")
            gate = HumanOversightGate(
                OversightPolicy(min_auto_approve_confidence=0.9, required_reviewers=2),
                audit_logger=logger,
                version_fingerprint="fp-bio-1",
            )

            # High confidence auto-approved
            d_auto = gate.evaluate(input_data="case-1", ai_output="match", confidence=0.95)
            self.assertEqual(d_auto.status, DecisionStatus.AUTO_APPROVED)

            # Low confidence escalated; requires 2 distinct reviewers (Art. 14(5))
            d_low = gate.evaluate(input_data="case-2", ai_output="match", confidence=0.60)
            self.assertEqual(d_low.status, DecisionStatus.PENDING_HUMAN_REVIEW)

            gate.record_human_decision(decision_id=d_low.decision_id, reviewer_id="rev-1", action="approve")
            self.assertEqual(d_low.status, DecisionStatus.PENDING_HUMAN_REVIEW)

            with self.assertRaises(ValueError):
                gate.record_human_decision(decision_id=d_low.decision_id, reviewer_id="rev-1", action="approve")

            gate.record_human_decision(decision_id=d_low.decision_id, reviewer_id="rev-2", action="approve")
            self.assertEqual(d_low.status, DecisionStatus.HUMAN_APPROVED)

            # Human override requires rationale
            d_over = gate.evaluate(input_data="case-3", ai_output="deny", confidence=0.50)
            gate.record_human_decision(
                decision_id=d_over.decision_id,
                reviewer_id="rev-1",
                action="override",
                rationale="Manual verification passed",
                override_output="approve",
            )
            self.assertEqual(d_over.status, DecisionStatus.HUMAN_OVERRIDDEN)
            self.assertEqual(d_over.final_output, "approve")

            # Kill switch halts execution
            gate.activate_kill_switch(operator_id="ops-admin", reason="Drift spike detected")
            d_blocked = gate.evaluate(input_data="case-4", ai_output="approve", confidence=0.99)
            self.assertEqual(d_blocked.status, DecisionStatus.BLOCKED_KILL_SWITCH)
            self.assertIsNone(d_blocked.final_output)

            # All oversight & kill-switch events recorded cleanly in tamper-evident Art. 12 log
            chain = verify_chain(log_path)
            self.assertTrue(chain.valid)
            self.assertGreaterEqual(chain.count, 7)


if __name__ == "__main__":
    unittest.main()
