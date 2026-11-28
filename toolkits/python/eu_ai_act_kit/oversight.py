"""EU AI Act Article 14: Human oversight gating, persistent stores, reversal & shared kill switch."""

from __future__ import annotations

import json
import threading
import uuid
from collections import OrderedDict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Protocol

from .logging import AuditLogger


class DecisionStatus(str, Enum):
    AUTO_APPROVED = "AUTO_APPROVED"
    PENDING_HUMAN_REVIEW = "PENDING_HUMAN_REVIEW"
    HUMAN_APPROVED = "HUMAN_APPROVED"
    HUMAN_OVERRIDDEN = "HUMAN_OVERRIDDEN"
    HUMAN_REJECTED = "HUMAN_REJECTED"
    HUMAN_REVERSED = "HUMAN_REVERSED"
    BLOCKED_KILL_SWITCH = "BLOCKED_KILL_SWITCH"


_TERMINAL_REVIEW_STATES = frozenset({
    DecisionStatus.HUMAN_APPROVED,
    DecisionStatus.HUMAN_OVERRIDDEN,
    DecisionStatus.HUMAN_REJECTED,
    DecisionStatus.HUMAN_REVERSED,
    DecisionStatus.BLOCKED_KILL_SWITCH,
})

_REVERSIBLE_STATES = frozenset({
    DecisionStatus.AUTO_APPROVED,
    DecisionStatus.HUMAN_APPROVED,
})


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

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["status"] = self.status.value
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OversightDecision":
        return cls(
            decision_id=str(data["decision_id"]),
            status=DecisionStatus(data["status"]),
            ai_output=data.get("ai_output"),
            final_output=data.get("final_output"),
            confidence=data.get("confidence"),
            required_reviewers=int(data["required_reviewers"]),
            reviews=[HumanReviewAction(**r) for r in data.get("reviews", [])],
            reason=data.get("reason"),
        )


class DecisionStore(Protocol):
    def get(self, decision_id: str) -> OversightDecision | None: ...
    def save(self, decision: OversightDecision) -> None: ...


class KillSwitchStore(Protocol):
    def get_state(self) -> tuple[bool, str | None]: ...
    def set_state(self, active: bool, reason: str | None) -> None: ...


class InMemoryDecisionStore:
    """Bounded in-memory store that evicts oldest finalized decisions to prevent memory leaks."""

    def __init__(self, max_finalized: int = 10_000) -> None:
        self.max_finalized = max_finalized
        self._data: OrderedDict[str, OversightDecision] = OrderedDict()

    def get(self, decision_id: str) -> OversightDecision | None:
        return self._data.get(decision_id)

    def save(self, decision: OversightDecision) -> None:
        self._data[decision.decision_id] = decision
        self._data.move_to_end(decision.decision_id)
        finalized_keys = [
            k for k, v in self._data.items() if v.status != DecisionStatus.PENDING_HUMAN_REVIEW
        ]
        while len(finalized_keys) > self.max_finalized:
            evict_key = finalized_keys.pop(0)
            self._data.pop(evict_key, None)


class JsonFileDecisionStore:
    """Persistent JSON-file DecisionStore so pending human reviews survive process restarts."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _read_all(self) -> dict[str, dict[str, Any]]:
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def get(self, decision_id: str) -> OversightDecision | None:
        raw = self._read_all().get(decision_id)
        return OversightDecision.from_dict(raw) if raw is not None else None

    def save(self, decision: OversightDecision) -> None:
        all_data = self._read_all()
        all_data[decision.decision_id] = decision.to_dict()
        self.path.write_text(json.dumps(all_data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


class InMemoryKillSwitchStore:
    def __init__(self) -> None:
        self._active = False
        self._reason: str | None = None

    def get_state(self) -> tuple[bool, str | None]:
        return self._active, self._reason

    def set_state(self, active: bool, reason: str | None) -> None:
        self._active = active
        self._reason = reason


class JsonFileKillSwitchStore:
    """File-backed kill switch shareable across processes/containers on a shared volume."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def get_state(self) -> tuple[bool, str | None]:
        if not self.path.exists():
            return False, None
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return bool(data.get("active", False)), data.get("reason")

    def set_state(self, active: bool, reason: str | None) -> None:
        payload = {
            "active": active,
            "reason": reason,
            "updated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        self.path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


class HumanOversightGate:
    """Enforces Art. 14 oversight controls: confidence gating, overrides, reversal & kill switch."""

    def __init__(
        self,
        policy: OversightPolicy | None = None,
        *,
        audit_logger: AuditLogger | None = None,
        version_fingerprint: str = "unversioned",
        decision_store: DecisionStore | None = None,
        kill_switch_store: KillSwitchStore | None = None,
    ) -> None:
        self.policy = policy or OversightPolicy()
        self.audit_logger = audit_logger
        self.version_fingerprint = version_fingerprint
        self.decision_store: DecisionStore = decision_store or InMemoryDecisionStore()
        self.kill_switch_store: KillSwitchStore = kill_switch_store or InMemoryKillSwitchStore()
        self._lock = threading.Lock()

    @property
    def kill_switch_active(self) -> bool:
        with self._lock:
            active, _ = self.kill_switch_store.get_state()
            return active

    def activate_kill_switch(self, *, operator_id: str, reason: str) -> None:
        """Art. 14(4)(e): Immediately halt automated AI execution."""
        if not reason.strip():
            raise ValueError("A non-empty reason is required to activate the kill switch.")
        with self._lock:
            self.kill_switch_store.set_state(True, reason)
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
            self.kill_switch_store.set_state(False, None)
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
            ks_active, ks_reason = self.kill_switch_store.get_state()
            if ks_active:
                decision = OversightDecision(
                    decision_id=decision_id,
                    status=DecisionStatus.BLOCKED_KILL_SWITCH,
                    ai_output=ai_output,
                    final_output=None,
                    confidence=confidence,
                    required_reviewers=self.policy.required_reviewers,
                    reason=ks_reason,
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
            self.decision_store.save(decision)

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
        """Record a human approve / override / reject action on a pending decision."""
        if action not in {"approve", "override", "reject"}:
            raise ValueError("action must be one of: 'approve', 'override', 'reject'")
        if not reviewer_id.strip():
            raise ValueError("reviewer_id is required")
        if action in {"override", "reject"} and not rationale.strip():
            raise ValueError(f"Non-empty rationale is required for action='{action}'")
        if action == "approve" and self.policy.require_rationale_on_approval and not rationale.strip():
            raise ValueError("Policy requires rationale on approval to mitigate automation bias")

        with self._lock:
            decision = self.decision_store.get(decision_id)
            if decision is None:
                raise KeyError(f"Unknown decision_id: {decision_id}")
            if decision.status in _TERMINAL_REVIEW_STATES:
                raise RuntimeError(
                    f"Decision '{decision_id}' is already finalized ({decision.status.value}). "
                    "Use reverse_decision() for post-hoc Art. 14(4)(d) reversal."
                )
            if decision.status != DecisionStatus.PENDING_HUMAN_REVIEW:
                raise RuntimeError(
                    f"Decision '{decision_id}' is not pending review ({decision.status.value}). "
                    "Use reverse_decision() to reverse an auto-approved decision."
                )
            if any(r.reviewer_id == reviewer_id for r in decision.reviews):
                raise ValueError(f"Reviewer '{reviewer_id}' has already reviewed decision '{decision_id}'")

            review = HumanReviewAction(
                reviewer_id=reviewer_id,
                action=action,
                rationale=rationale,
                timestamp_utc=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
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

            self.decision_store.save(decision)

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

    def reverse_decision(
        self,
        *,
        decision_id: str,
        reviewer_id: str,
        rationale: str,
        replacement_output: Any = None,
    ) -> OversightDecision:
        """Art. 14(4)(d): Explicitly reverse a previously AUTO_APPROVED or HUMAN_APPROVED decision."""
        if not reviewer_id.strip():
            raise ValueError("reviewer_id is required")
        if not rationale.strip():
            raise ValueError("Non-empty rationale is required to reverse a decision")

        with self._lock:
            decision = self.decision_store.get(decision_id)
            if decision is None:
                raise KeyError(f"Unknown decision_id: {decision_id}")
            if decision.status not in _REVERSIBLE_STATES:
                raise RuntimeError(
                    f"Cannot reverse decision '{decision_id}' in state '{decision.status.value}'"
                )

            previous_output = decision.final_output
            decision.reviews.append(
                HumanReviewAction(
                    reviewer_id=reviewer_id,
                    action="reverse",
                    rationale=rationale,
                    timestamp_utc=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                )
            )
            decision.status = DecisionStatus.HUMAN_REVERSED
            decision.final_output = replacement_output
            decision.reason = rationale
            self.decision_store.save(decision)

        if self.audit_logger:
            self.audit_logger.log_event(
                event_type="human_reversal",
                version_fingerprint=self.version_fingerprint,
                input_data={"decision_id": decision_id, "previous_output": previous_output},
                output_data={"status": decision.status.value, "replacement_output": replacement_output},
                actor_id=reviewer_id,
                metadata={"rationale": rationale, "article": "14(4)(d)"},
            )
        return decision
