"""Duck-typed OpenTelemetry SpanProcessor adding EU AI Act Art. 12 & 19 compliance attributes.

Compatible with `opentelemetry.sdk.trace.SpanProcessor` without requiring opentelemetry-sdk at import time.
"""

from __future__ import annotations

import hashlib
from typing import Any


def _sha256_text(value: Any) -> str:
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()


class EuAiActSpanProcessor:
    """Enriches OpenTelemetry GenAI spans with EU AI Act Art. 12 & 19 attributes."""

    def __init__(
        self,
        *,
        system_id: str,
        version_fingerprint: str,
        risk_tier: str = "high_risk",
        retention_days: int = 180,
        redact_raw_prompts: bool = True,
        audit_logger: Any | None = None,
    ) -> None:
        if retention_days < 180 and risk_tier == "high_risk":
            raise ValueError("High-risk systems require retention_days >= 180 per Art. 19(1).")
        self.system_id = system_id
        self.version_fingerprint = version_fingerprint
        self.risk_tier = risk_tier
        self.retention_days = retention_days
        self.redact_raw_prompts = redact_raw_prompts
        self.audit_logger = audit_logger

    def on_start(self, span: Any, parent_context: Any = None) -> None:
        span.set_attribute("eu_ai_act.system_id", self.system_id)
        span.set_attribute("eu_ai_act.version_fingerprint", self.version_fingerprint)
        span.set_attribute("eu_ai_act.risk_tier", self.risk_tier)
        span.set_attribute("eu_ai_act.retention_days", self.retention_days)

    def on_end(self, span: Any) -> None:
        attrs = dict(getattr(span, "attributes", None) or {})
        is_genai = any(k.startswith("gen_ai.") for k in attrs) or (
            attrs.get("eu_ai_act.system_id") == self.system_id
        )
        if not is_genai:
            return

        raw_input = attrs.get("gen_ai.prompt") or attrs.get("gen_ai.input.messages")
        raw_output = attrs.get("gen_ai.completion") or attrs.get("gen_ai.output.messages")

        if self.redact_raw_prompts and hasattr(span, "set_attribute"):
            if raw_input is not None:
                span.set_attribute("eu_ai_act.input_sha256", _sha256_text(raw_input))
                span.set_attribute("gen_ai.prompt", "[REDACTED_HASH_RECORDED]")
            if raw_output is not None:
                span.set_attribute("eu_ai_act.output_sha256", _sha256_text(raw_output))
                span.set_attribute("gen_ai.completion", "[REDACTED_HASH_RECORDED]")

        if self.audit_logger is not None:
            model_id = attrs.get("gen_ai.request.model") or attrs.get("gen_ai.response.model")
            self.audit_logger.log_inference(
                version_fingerprint=self.version_fingerprint,
                input_data=raw_input if raw_input is not None else getattr(span, "name", "span"),
                output_data=raw_output if raw_output is not None else "completed",
                metadata={
                    "otel_span_name": getattr(span, "name", None),
                    "gen_ai_model": model_id,
                    "risk_tier": self.risk_tier,
                },
            )

    def shutdown(self) -> None:
        return None

    def force_flush(self, timeout_millis: int = 30_000) -> bool:
        return True


class OpenFeatureKillSwitchStore:
    """Implements `KillSwitchStore` backed by an OpenFeature client (Art. 14(4)(e)).

    Fail-closed by default for High-Risk systems: halts automation if the flag provider errors.
    """

    def __init__(
        self,
        client: Any,
        *,
        flag_key: str,
        evaluation_context: dict[str, Any] | None = None,
        fail_closed: bool = True,
        default_reason: str = "Kill switch active via OpenFeature flag",
    ) -> None:
        self.client = client
        self.flag_key = flag_key
        self.evaluation_context = evaluation_context
        self.fail_closed = fail_closed
        self.default_reason = default_reason
        self._local_override: tuple[bool, str | None] | None = None

    def get_state(self) -> tuple[bool, str | None]:
        if self._local_override is not None:
            return self._local_override
        try:
            default_val = True if self.fail_closed else False
            if self.evaluation_context is not None:
                active = bool(self.client.get_boolean_value(self.flag_key, default_val, self.evaluation_context))
            else:
                active = bool(self.client.get_boolean_value(self.flag_key, default_val))
            return active, (self.default_reason if active else None)
        except Exception as exc:
            if self.fail_closed:
                return True, f"Fail-closed Art. 14 kill switch triggered (flag provider error: {exc})"
            return False, None

    def set_state(self, active: bool, reason: str | None) -> None:
        self._local_override = (active, reason) if active else None
