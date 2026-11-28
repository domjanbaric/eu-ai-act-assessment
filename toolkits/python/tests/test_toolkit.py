"""Comprehensive tests for the zero-dependency Python EU AI Act engineering toolkit."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "toolkits" / "python"))

from eu_ai_act_kit import (
    AITransparencyASGIMiddleware,
    AITransparencyWSGIMiddleware,
    AuditLogger,
    DatasetRef,
    DecisionStatus,
    EvalThreshold,
    HumanOversightGate,
    InMemoryAuditSink,
    IncidentCategory,
    JsonFileDecisionStore,
    JsonFileKillSwitchStore,
    OversightPolicy,
    SeriousIncidentTracker,
    VersionRegistry,
    build_disclosure_headers,
    build_interaction_disclosure,
    can_delete_log,
    create_version_snapshot,
    diff_versions,
    evaluate_release_gate,
    is_unpinned_model_id,
    redact_pii,
    render_html_disclosure_banner,
    requires_public_interest_disclosure,
    tag_synthetic_content,
    verify_chain,
    verify_content_provenance,
)
from eu_ai_act_kit.__main__ import main as cli_main


class TestLoggingAndTraceability(unittest.TestCase):
    def test_hash_chain_rotation_retention_and_tamper_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log1 = Path(tmp) / "audit-seg1.jsonl"
            log2 = Path(tmp) / "audit-seg2.jsonl"

            # Reject < 180-day retention unless explicitly opted out
            with self.assertRaises(ValueError):
                AuditLogger(log1, system_id="credit-scorer", retention_days=30)

            logger1 = AuditLogger(log1, system_id="credit-scorer", include_redacted_previews=True)
            r1 = logger1.log_inference(
                version_fingerprint="fp-1",
                input_data="Email alice@example.com phone +49 151 2345 6789 card 4532 0151 1283 0366 order 2026112801",
                output_data={"approved": True},
                latency_ms=42.0,  # integer-valued float for cross-language canonicalization
                confidence=0.91,
                actor_id="user-1",
            )
            r2 = logger1.log_inference(
                version_fingerprint="fp-1",
                input_data="Applicant 2",
                output_data={"approved": False},
            )

            self.assertEqual(r2.prev_hash, r1.record_hash)
            preview = r1.input_preview or ""
            self.assertIn("[REDACTED_EMAIL]", preview)
            self.assertIn("[REDACTED_PHONE]", preview)
            self.assertIn("[REDACTED_CARD]", preview)
            self.assertNotIn("alice@example.com", preview)
            self.assertNotIn("0366", preview)
            # Plain 10-digit order ID must NOT be falsely redacted as phone
            self.assertIn("2026112801", preview)

            res1 = verify_chain(log1)
            self.assertTrue(res1.valid)
            self.assertEqual(res1.count, 2)

            # Art. 19 retention guard blocks deletion now, allows after 181 days
            allowed_now, _ = can_delete_log(log1)
            self.assertFalse(allowed_now)
            allowed_later, _ = can_delete_log(
                log1, now_utc=datetime.now(timezone.utc) + timedelta(days=181)
            )
            self.assertTrue(allowed_later)

            # Segment rotation chains cryptographically from seg1 tail
            logger2 = logger1.rotate_segment(log2)
            r3 = logger2.log_inference(version_fingerprint="fp-1", input_data="seg2", output_data="ok")
            self.assertEqual(r3.prev_hash, res1.last_hash)
            res2 = verify_chain(log2, initial_prev_hash=res1.last_hash or "")
            self.assertTrue(res2.valid)
            self.assertEqual(res2.count, 1)

            # Tamper with record 0 and ensure verify_chain catches it
            lines = log1.read_text(encoding="utf-8").splitlines()
            tampered = json.loads(lines[0])
            tampered["confidence"] = 0.99
            lines[0] = json.dumps(tampered)
            log1.write_text("\n".join(lines) + "\n", encoding="utf-8")

            tampered_res = verify_chain(log1)
            self.assertFalse(tampered_res.valid)
            self.assertEqual(tampered_res.error_index, 0)

    def test_pii_redaction_card_luhn_and_in_memory_sink(self) -> None:
        # Valid Luhn Visa test number (4532015112830366) must be fully redacted without trailing leak
        cleaned = redact_pii("Card 4532 0151 1283 0366, IBAN DE89370400440532013000, IP 192.168.1.42, Order 2026112801")
        self.assertIn("[REDACTED_CARD]", cleaned)
        self.assertNotIn("0366", cleaned)
        self.assertIn("[REDACTED_IBAN]", cleaned)
        self.assertIn("[REDACTED_IP]", cleaned)
        self.assertIn("Order 2026112801", cleaned)

        sink = InMemoryAuditSink()
        mem_logger = AuditLogger(sink=sink, system_id="mem-sys")
        mem_logger.log_inference(version_fingerprint="fp", input_data="a", output_data="b")
        self.assertEqual(len(sink.records), 1)

    def test_cross_language_verification_with_typescript(self) -> None:
        """Python writes a log (including float 42.0) and TypeScript CLI verifies the hash chain."""
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "cross_lang.jsonl"
            logger = AuditLogger(log_path, system_id="cross-lang")
            logger.log_inference(
                version_fingerprint="fp-x",
                input_data={"score": 10.0, "nested": {"b": 2, "a": 1}},
                output_data={"ok": True},
                latency_ms=42.0,
                confidence=0.95,
            )
            logger.log_inference(
                version_fingerprint="fp-x",
                input_data="second",
                output_data="done",
                latency_ms=13.5,
            )

            ts_cli = REPO_ROOT / "toolkits" / "typescript" / "src" / "cli.ts"
            proc = subprocess.run(
                ["node", str(ts_cli), "verify-log", str(log_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=f"TS verifier failed: {proc.stderr}")


class TestVersioningAndRegistry(unittest.TestCase):
    def test_pinning_registry_and_annex_iv_changelog(self) -> None:
        self.assertTrue(is_unpinned_model_id("gpt-4o-latest"))
        self.assertTrue(is_unpinned_model_id("gpt-4o", strict=True))
        self.assertFalse(is_unpinned_model_id("gpt-4o-2024-11-20", strict=True))

        with self.assertRaises(ValueError):
            create_version_snapshot(
                system_id="hr-screener",
                release_version="1.0.0",
                model_id="gemini-pro-latest",
                model_provider="google",
                system_prompt="Screen resumes fairly.",
            )

        with tempfile.TemporaryDirectory() as tmp:
            reg_path = Path(tmp) / "versions.json"
            reg = VersionRegistry(reg_path)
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
            reg.register(v1)
            reg.register(v2)

            # Reload from disk
            reg_reloaded = VersionRegistry(reg_path)
            self.assertEqual(reg_reloaded.latest("hr-screener"), v2)
            self.assertEqual(reg_reloaded.get(v1.fingerprint), v1)

            changelog = reg_reloaded.export_annex_iv_changelog("hr-screener")
            self.assertIn("Annex IV §6", changelog)
            self.assertIn("REQUIRED", changelog)

            diff = diff_versions(v1, v2)
            self.assertEqual(diff.changed_fields, ("prompt_hash",))
            self.assertTrue(diff.requires_substantial_modification_review)


class TestTransparencyAndMiddleware(unittest.TestCase):
    def test_eu_locales_html_banner_provenance_and_middlewares(self) -> None:
        de = build_interaction_disclosure("support-bot", system_name="Acme", locale="de-DE")
        self.assertEqual(de["locale"], "de")
        self.assertIn("KI-System", de["notice"])

        fr = build_interaction_disclosure("support-bot", system_name="Acme", locale="fr")
        self.assertIn("système d'IA", fr["notice"])

        banner = render_html_disclosure_banner("bot<1>", system_name="Acme & Co", locale="en")
        self.assertIn('role="note"', banner)
        self.assertIn("Acme &amp; Co", banner)
        self.assertNotIn("<1>", banner)

        headers = build_disclosure_headers("support-bot", version_fingerprint="fp-abc")
        self.assertEqual(headers["X-AI-Generated"], "true")

        # WSGI middleware test
        captured_wsgi_headers: list[tuple[str, str]] = []

        def wsgi_app(environ: dict, start_response):
            start_response("200 OK", [("Content-Type", "application/json")])
            return [b"{}"]

        wrapped_wsgi = AITransparencyWSGIMiddleware(
            wsgi_app, system_id="support-bot", path_prefixes=("/api/",)
        )
        wrapped_wsgi(
            {"PATH_INFO": "/api/chat"},
            lambda status, hdrs, exc=None: captured_wsgi_headers.extend(hdrs),
        )
        wsgi_map = dict(captured_wsgi_headers)
        self.assertEqual(wsgi_map["X-AI-Generated"], "true")

        # ASGI middleware test
        captured_asgi_headers: list[tuple[bytes, bytes]] = []

        async def asgi_app(scope, receive, send):
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        async def fake_send(msg):
            if msg["type"] == "http.response.start":
                captured_asgi_headers.extend(msg["headers"])

        wrapped_asgi = AITransparencyASGIMiddleware(
            asgi_app, system_id="support-bot", path_prefixes=("/v1/",)
        )
        asyncio.run(wrapped_asgi({"type": "http", "path": "/v1/ask"}, None, fake_send))
        asgi_map = {k.decode(): v.decode() for k, v in captured_asgi_headers}
        self.assertEqual(asgi_map["x-ai-generated"], "true")

        self.assertTrue(requires_public_interest_disclosure(human_reviewed=False, editorial_owner=None))
        self.assertFalse(requires_public_interest_disclosure(human_reviewed=True, editorial_owner="News Desk"))

        prov = tag_synthetic_content(
            "Breaking AI summary text",
            content_type="text",
            system_id="news-gen",
            model_id="model-2026-01",
            signing_secret="top-secret",
        )
        self.assertTrue(verify_content_provenance("Breaking AI summary text", prov, signing_secret="top-secret"))
        self.assertFalse(verify_content_provenance("Altered text", prov, signing_secret="top-secret"))


class TestHumanOversightStateMachineAndPersistence(unittest.TestCase):
    def test_persistent_stores_terminal_lock_reversal_and_shared_kill_switch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "oversight.jsonl"
            decisions_path = Path(tmp) / "decisions.json"
            ks_path = Path(tmp) / "kill_switch.json"

            logger = AuditLogger(log_path, system_id="biometric-gate")
            gate_pod_a = HumanOversightGate(
                OversightPolicy(min_auto_approve_confidence=0.9, required_reviewers=2),
                audit_logger=logger,
                version_fingerprint="fp-bio-1",
                decision_store=JsonFileDecisionStore(decisions_path),
                kill_switch_store=JsonFileKillSwitchStore(ks_path),
            )
            # Second instance simulates a separate worker/pod sharing persistent stores
            gate_pod_b = HumanOversightGate(
                OversightPolicy(min_auto_approve_confidence=0.9, required_reviewers=2),
                audit_logger=logger,
                version_fingerprint="fp-bio-1",
                decision_store=JsonFileDecisionStore(decisions_path),
                kill_switch_store=JsonFileKillSwitchStore(ks_path),
            )

            # High confidence auto-approved, then reversed post-hoc under Art. 14(4)(d)
            d_auto = gate_pod_a.evaluate(input_data="case-1", ai_output="match", confidence=0.95)
            self.assertEqual(d_auto.status, DecisionStatus.AUTO_APPROVED)
            reversed_d = gate_pod_b.reverse_decision(
                decision_id=d_auto.decision_id,
                reviewer_id="supervisor-1",
                rationale="False positive identified during QA",
                replacement_output="no_match",
            )
            self.assertEqual(reversed_d.status, DecisionStatus.HUMAN_REVERSED)
            self.assertEqual(reversed_d.final_output, "no_match")

            # Low confidence pending decision approved across two pods (dual verification)
            d_low = gate_pod_a.evaluate(input_data="case-2", ai_output="match", confidence=0.60)
            gate_pod_a.record_human_decision(decision_id=d_low.decision_id, reviewer_id="rev-1", action="approve")
            finalized = gate_pod_b.record_human_decision(
                decision_id=d_low.decision_id, reviewer_id="rev-2", action="approve"
            )
            self.assertEqual(finalized.status, DecisionStatus.HUMAN_APPROVED)

            # Terminal state cannot be mutated via record_human_decision
            with self.assertRaises(RuntimeError):
                gate_pod_b.record_human_decision(
                    decision_id=d_low.decision_id,
                    reviewer_id="rev-3",
                    action="reject",
                    rationale="Too late",
                )

            # Kill switch activated on Pod A immediately blocks Pod B
            gate_pod_a.activate_kill_switch(operator_id="ops-admin", reason="Drift spike")
            d_blocked = gate_pod_b.evaluate(input_data="case-3", ai_output="approve", confidence=0.99)
            self.assertEqual(d_blocked.status, DecisionStatus.BLOCKED_KILL_SWITCH)

            chain = verify_chain(log_path)
            self.assertTrue(chain.valid)
            self.assertGreaterEqual(chain.count, 7)


class TestIncidentsEvalsAndCli(unittest.TestCase):
    def test_art73_deadlines_art15_evals_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            logger = AuditLogger(root / "audit.jsonl", system_id="med-triage")
            tracker = SeriousIncidentTracker(store_path=root / "incidents.json", audit_logger=logger)

            detected = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)
            inc_2d = tracker.record_incident(
                system_id="med-triage",
                version_fingerprint="fp-1",
                category=IncidentCategory.WIDESPREAD_OR_CRITICAL_INFRASTRUCTURE,
                title="Grid outage",
                description="Critical infra disruption",
                reported_by="oncall",
                detected_at_utc=detected,
            )
            self.assertEqual(inc_2d.statutory_days, 2)
            self.assertEqual(inc_2d.legal_basis, "Art. 73(4)")
            self.assertEqual(len(tracker.overdue_incidents(now_utc=detected + timedelta(days=3))), 1)
            draft = tracker.render_authority_notification(inc_2d)
            self.assertIn("Art. 73(4)", draft)

            # Art. 15 eval gate
            gate_ok = evaluate_release_gate(
                {"accuracy": 0.93, "subgroup_disparity": 0.03},
                [
                    EvalThreshold("accuracy", min_value=0.90),
                    EvalThreshold("subgroup_disparity", max_value=0.05),
                ],
            )
            self.assertTrue(gate_ok.passed)

            gate_fail = evaluate_release_gate(
                {"accuracy": 0.80},
                [
                    EvalThreshold("accuracy", min_value=0.90),
                    EvalThreshold("subgroup_disparity", max_value=0.05),
                ],
            )
            self.assertFalse(gate_fail.passed)
            self.assertEqual(len(gate_fail.failures), 2)

            # CLI smoke tests
            self.assertEqual(cli_main(["verify-log", str(root / "audit.jsonl")]), 0)
            self.assertEqual(cli_main(["check-model", "gpt-4o-2024-11-20", "--strict"]), 0)
            self.assertEqual(cli_main(["check-model", "gpt-4o-latest"]), 1)

            metrics_file = root / "metrics.json"
            thresholds_file = root / "thresholds.json"
            metrics_file.write_text(json.dumps({"accuracy": 0.95}), encoding="utf-8")
            thresholds_file.write_text(json.dumps([{"metric": "accuracy", "min_value": 0.90}]), encoding="utf-8")
            self.assertEqual(cli_main(["check-evals", str(metrics_file), str(thresholds_file)]), 0)


class TestModernStackAdapters(unittest.TestCase):
    def test_opentelemetry_genai_processor_and_openfeature_kill_switch(self) -> None:
        import importlib.util

        def _load_module(name: str, path: Path):
            spec = importlib.util.spec_from_file_location(name, path)
            assert spec is not None and spec.loader is not None
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod

        otel_mod = _load_module(
            "otel_proc", REPO_ROOT / "integrations" / "opentelemetry-genai" / "python_processor.py"
        )
        of_mod = _load_module(
            "of_adapter", REPO_ROOT / "integrations" / "openfeature-hitl" / "python_adapter.py"
        )

        # Fake duck-typed OTel span
        class FakeSpan:
            def __init__(self) -> None:
                self.name = "gen_ai.chat"
                self.attributes: dict[str, object] = {
                    "gen_ai.request.model": "gpt-4o-2024-11-20",
                    "gen_ai.prompt": "Sensitive prompt text",
                    "gen_ai.completion": "Model output",
                }

            def set_attribute(self, key: str, value: object) -> None:
                self.attributes[key] = value

        sink = InMemoryAuditSink()
        logger = AuditLogger(sink=sink, system_id="otel-sys")
        processor = otel_mod.EuAiActSpanProcessor(
            system_id="otel-sys",
            version_fingerprint="fp-otel-1",
            audit_logger=logger,
        )
        span = FakeSpan()
        processor.on_start(span)
        processor.on_end(span)

        self.assertEqual(span.attributes["eu_ai_act.system_id"], "otel-sys")
        self.assertEqual(span.attributes["gen_ai.prompt"], "[REDACTED_HASH_RECORDED]")
        self.assertIn("eu_ai_act.input_sha256", span.attributes)
        self.assertEqual(len(sink.records), 1)

        # Fake duck-typed OpenFeature client (test normal + fail-closed error behavior)
        class FakeOpenFeatureClient:
            def __init__(self, value: bool = False, fail: bool = False) -> None:
                self.value = value
                self.fail = fail

            def get_boolean_value(self, key: str, default: bool, ctx=None) -> bool:
                if self.fail:
                    raise RuntimeError("Flag provider unreachable")
                return self.value

        ks_ok = of_mod.OpenFeatureKillSwitchStore(FakeOpenFeatureClient(value=False), flag_key="ai.ks")
        gate = HumanOversightGate(kill_switch_store=ks_ok)
        self.assertFalse(gate.kill_switch_active)

        ks_fail_closed = of_mod.OpenFeatureKillSwitchStore(
            FakeOpenFeatureClient(fail=True), flag_key="ai.ks", fail_closed=True
        )
        gate_fc = HumanOversightGate(kill_switch_store=ks_fail_closed)
        blocked = gate_fc.evaluate(input_data="x", ai_output="y", confidence=0.99)
        self.assertEqual(blocked.status, DecisionStatus.BLOCKED_KILL_SWITCH)


if __name__ == "__main__":
    unittest.main()
