"""EU AI Act Article 14: Human oversight gating, overrides, dual verification & kill switch."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from .logging import AuditLogger


class DecisionStatus(str, Enum):
    AUTO_APPROVED = "AUTO_APPROVED"
    PENDING_HUMAN_REVIEW = "PENDING_HUMAN_REVIEW"
    HUMAN_APPROVED = "HUMAN_APPROVED"
    HUMAN_OVERRIDDEN = "HUMAN_OVERRIDDEN"
    HUMAN_REJECTED = "HUMAN_REJECTED"
    BLOCKED_KILL_SWITCH = "BLOCKED_KILL_SWITCH"


@dataclass(frozen=True)
class OversightPolicy:
    min_auto_approve_confidence: float = 0.85
    always_require_human_review: bool = False
    required_reviewers: int = 1
    require_rationale_on_approval: bool = False

    def __post_init__(self) -> None:
        if not 0.0 <= self.min_auto_approve_confidence <= 1.0:
            raise ValueError("min_auto_approve_confidence must be between 0.0 and 1.0")
        if self.required_reviewers < 1:
            raise ValueError("required_reviewers must be >= 1")


@dataclass(frozen=True)
class HumanReviewAction:
    reviewer_id: str
    action: str
    rationale: str
    timestamp_utc: str


@dataclass
class OversightDecision:
    decision_id: str
    status: DecisionStatus
    ai_output: Any
    final_output: Any
    confidence: float | None
    required_reviewers: int
    reviews: list[HumanReviewAction] = field(default_factory=list)
    reason: str | None = None


class HumanOversightGate:
    """Enforces Art. 14 oversight controls: confidence gating, overrides, dual-review & kill switch."""

    def __init__(
        self,
        policy: OversightPolicy | None = None,
        *,
        audit_logger: AuditLogger | None = None,
        version_fingerprint: str = "unversioned",
    ) -> None:
        self.policy = policy or OversightPolicy()
        self.audit_logger = audit_logger
        self.version_fingerprint = version_fingerprint
        self._lock = threading.Lock()
        self._kill_switch_active = False
        self._kill_switch_reason: str | None = None
        self._decisions: dict[str, OversightDecision] = {}

    @property
    def kill_switch_active(self) -> bool:
        with self._lock:
            return self._kill_switch_active

    def activate_kill_switch(self, *, operator_id: str, reason: str) -> None:
        """Art. 14(4)(e): Immediately halt automated AI execution."""
        if not reason.strip():
            raise ValueError("A non-empty reason is required to activate the kill switch.")
        with self._lock:
            self._kill_switch_active = True
            self._kill_switch_reason = reason
        if self.audit_logger:
            self.audit_logger.log_event(
                event_type="kill_switch",
                version_fingerprint=self.version_fingerprint,
                input_data={"action": "activate", "reason": reason},
                output_data={"kill_switch_active": True},
                actor_id=operator_id,
                metadata={"article": "14(4)(e)"},
            )

    def deactivate_kill_switch(self, *, operator_id: str, reason: str) -> None:
        if not reason.strip():
            raise ValueError("A non-empty reason is required to deactivate the kill switch.")
        with self._lock:
            self._kill_switch_active = False
            self._kill_switch_reason = None
        if self.audit_logger:
            self.audit_logger.log_event(
                event_type="kill_switch",
                version_fingerprint=self.version_fingerprint,
                input_data={"action": "deactivate", "reason": reason},
                output_data={"kill_switch_active": False},
                actor_id=operator_id,
                metadata={"article": "14(4)(e)"},
            )

    def evaluate(
        self,
        *,
        input_data: Any,
        ai_output: Any,
        confidence: float | None = None,
        actor_id: str | None = None,
    ) -> OversightDecision:
        """Route a candidate AI output through Art. 14 oversight rules."""
        with self._lock:
            decision_id = str(uuid.uuid4())
            if self._kill_switch_active:
                decision = OversightDecision(
                    decision_id=decision_id,
                    status=DecisionStatus.BLOCKED_KILL_SWITCH,
                    ai_output=ai_output,
                    final_output=None,
                    confidence=confidence,
                    required_reviewers=self.policy.required_reviewers,
                    reason=self._kill_switch_reason,
                )
            elif (
                self.policy.always_require_human_review
                or confidence is None
                or confidence < self.policy.min_auto_approve_confidence
            ):
                decision = OversightDecision(
                    decision_id=decision_id,
                    status=DecisionStatus.PENDING_HUMAN_REVIEW,
                    ai_output=ai_output,
                    final_output=None,
                    confidence=confidence,
                    required_reviewers=self.policy.required_reviewers,
                    reason="Escalated for human oversight per Art. 14 policy",
                )
            else:
                decision = OversightDecision(
                    decision_id=decision_id,
                    status=DecisionStatus.AUTO_APPROVED,
                    ai_output=ai_output,
                    final_output=ai_output,
                    confidence=confidence,
                    required_reviewers=self.policy.required_reviewers,
                )
            self._decisions[decision_id] = decision

        if self.audit_logger:
            self.audit_logger.log_inference(
                version_fingerprint=self.version_fingerprint,
                input_data=input_data,
                output_data=decision.final_output,
                confidence=confidence,
                actor_id=actor_id,
                metadata={
                    "decision_id": decision.decision_id,
                    "oversight_status": decision.status.value,
                },
            )
        return decision

    def record_human_decision(
        self,
        *,
        decision_id: str,
        reviewer_id: str,
        action: str,
        rationale: str = "",
        override_output: Any = None,
    ) -> OversightDecision:
        """Record a human approve / override / reject action (supports dual verification per Art. 14(5))."""
        if action not in {"approve", "override", "reject"}:
            raise ValueError("action must be one of: 'approve', 'override', 'reject'")
        if not reviewer_id.strip():
            raise ValueError("reviewer_id is required")
        if action in {"override", "reject"} and not rationale.strip():
            raise ValueError(f"Non-empty rationale is required for action='{action}'")
        if action == "approve" and self.policy.require_rationale_on_approval and not rationale.strip():
            raise ValueError("Policy requires rationale on approval to mitigate automation bias")

        with self._lock:
            decision = self._decisions.get(decision_id)
            if decision is None:
                raise KeyError(f"Unknown decision_id: {decision_id}")
            if decision.status == DecisionStatus.BLOCKED_KILL_SWITCH:
                raise RuntimeError("Cannot approve/override a decision blocked by an active kill switch")
            if any(r.reviewer_id == reviewer_id for r in decision.reviews):
                raise ValueError(f"Reviewer '{reviewer_id}' has already reviewed decision '{decision_id}'")

            review = HumanReviewAction(
                reviewer_id=reviewer_id,
                action=action,
                rationale=rationale,
                timestamp_utc=datetime.now(timezone.utc).isoformat(),
            )
            decision.reviews.append(review)

            if action == "reject":
                decision.status = DecisionStatus.HUMAN_REJECTED
                decision.final_output = None
                decision.reason = rationale
            elif action == "override":
                decision.status = DecisionStatus.HUMAN_OVERRIDDEN
                decision.final_output = override_output
                decision.reason = rationale
            else:
                approvals = sum(1 for r in decision.reviews if r.action == "approve")
                if approvals >= decision.required_reviewers:
                    decision.status = DecisionStatus.HUMAN_APPROVED
                    decision.final_output = decision.ai_output
                    decision.reason = rationale or "Approved by required human reviewers"

        if self.audit_logger:
            self.audit_logger.log_event(
                event_type="human_override" if action == "override" else "human_review",
                version_fingerprint=self.version_fingerprint,
                input_data={"decision_id": decision_id, "ai_output": decision.ai_output},
                output_data={"status": decision.status.value, "final_output": decision.final_output},
                actor_id=reviewer_id,
                metadata={"action": action, "rationale": rationale, "article": "14(4)(d)"},
            )
        return decision
