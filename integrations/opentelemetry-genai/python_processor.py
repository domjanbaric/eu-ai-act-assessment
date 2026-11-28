"""Duck-typed OpenTelemetry SpanProcessor adding EU AI Act Art. 12 & 19 compliance attributes.

Compatible with `opentelemetry.sdk.trace.SpanProcessor` without requiring opentelemetry-sdk at import time.
"""

from __future__ import annotations

import hashlib
from typing import Any


def _sha256_text(value: Any) -> str:
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()


class EuAiActSpanProcessor:
    """Enriches OpenTelemetry GenAI spans with EU AI Act Art. 12 & 19 attributes.

    - Stamps `eu_ai_act.system_id`, `eu_ai_act.version_fingerprint`, `eu_ai_act.risk_tier`,
      and `eu_ai_act.retention_days` on span start.
    - When `redact_raw_prompts=True`, hashes raw `gen_ai.prompt` / `gen_ai.completion`
      attributes into `eu_ai_act.input_sha256` / `eu_ai_act.output_sha256` and strips raw text.
    - Optionally mirrors completed GenAI spans into a tamper-evident `AuditLogger`.
    """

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
