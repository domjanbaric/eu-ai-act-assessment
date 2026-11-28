"""EU AI Act Articles 12 & 19: Tamper-evident hash-chained audit logging with PII redaction."""

from __future__ import annotations

import hashlib
import json
import re
import threading
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

GENESIS_HASH = "GENESIS"
SCHEMA_VERSION = "1.0"

_DEFAULT_PII_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("PHONE", re.compile(r"(?<!\w)(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)\d{3,4}[-.\s]?\d{3,4}(?!\w)")),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]*?){13,19}\b")),
)


def _canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_canonical(payload: Any) -> str:
    """Return SHA-256 hex digest of a canonically serialized payload."""
    if isinstance(payload, bytes):
        raw = payload
    elif isinstance(payload, str):
        raw = payload.encode("utf-8")
    else:
        raw = _canonical_json(payload).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def redact_pii(
    text: str,
    extra_patterns: Iterable[tuple[str, re.Pattern[str]]] = (),
) -> str:
    """Mask common PII patterns (emails, phones, IBANs, card-like numbers) in log previews."""
    redacted = text
    for label, pattern in (*_DEFAULT_PII_PATTERNS, *extra_patterns):
        redacted = pattern.sub(f"[REDACTED_{label}]", redacted)
    return redacted


@dataclass(frozen=True)
class AuditRecord:
    schema_version: str
    event_id: str
    timestamp_utc: str
    system_id: str
    event_type: str
    version_fingerprint: str
    input_hash: str
    output_hash: str
    input_preview: str | None
    output_preview: str | None
    latency_ms: float | None
    confidence: float | None
    actor_id: str | None
    metadata: dict[str, Any]
    prev_hash: str
    record_hash: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ChainVerificationResult:
    valid: bool
    count: int
    error_index: int | None = None
    reason: str | None = None


def _compute_record_hash(record_without_hash: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_json(record_without_hash).encode("utf-8")).hexdigest()


class AuditLogger:
    """Append-only, hash-chained JSONL audit logger aligned with EU AI Act Arts. 12 & 19.

    By default, raw inputs/outputs are NEVER persisted—only their SHA-256 hashes.
    """

    def __init__(
        self,
        log_path: str | Path,
        system_id: str,
        *,
        include_redacted_previews: bool = False,
        max_preview_chars: int = 160,
        extra_pii_patterns: Iterable[tuple[str, re.Pattern[str]]] = (),
    ) -> None:
        self.log_path = Path(log_path)
        self.system_id = system_id
        self.include_redacted_previews = include_redacted_previews
        self.max_preview_chars = max_preview_chars
        self.extra_pii_patterns = tuple(extra_pii_patterns)
        self._lock = threading.Lock()
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._last_hash = self._load_last_hash()

    def _load_last_hash(self) -> str:
        if not self.log_path.exists():
            return GENESIS_HASH
        last_line = ""
        with self.log_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if stripped:
                    last_line = stripped
        if not last_line:
            return GENESIS_HASH
        parsed = json.loads(last_line)
        return str(parsed["record_hash"])

    def _make_preview(self, value: Any) -> str | None:
        if not self.include_redacted_previews or value is None:
            return None
        text = value if isinstance(value, str) else _canonical_json(value)
        cleaned = redact_pii(text, self.extra_pii_patterns)
        if len(cleaned) > self.max_preview_chars:
            return cleaned[: self.max_preview_chars] + "..."
        return cleaned

    def log_event(
        self,
        *,
        event_type: str,
        version_fingerprint: str,
        input_data: Any,
        output_data: Any,
        latency_ms: float | None = None,
        confidence: float | None = None,
        actor_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditRecord:
        """Append one tamper-evident event record and flush immediately."""
        with self._lock:
            payload: dict[str, Any] = {
                "schema_version": SCHEMA_VERSION,
                "event_id": str(uuid.uuid4()),
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "system_id": self.system_id,
                "event_type": event_type,
                "version_fingerprint": version_fingerprint,
                "input_hash": sha256_canonical(input_data),
                "output_hash": sha256_canonical(output_data),
                "input_preview": self._make_preview(input_data),
                "output_preview": self._make_preview(output_data),
                "latency_ms": latency_ms,
                "confidence": confidence,
                "actor_id": actor_id,
                "metadata": metadata or {},
                "prev_hash": self._last_hash,
            }
            record_hash = _compute_record_hash(payload)
            record = AuditRecord(**payload, record_hash=record_hash)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(_canonical_json(record.to_dict()) + "\n")
                fh.flush()
            self._last_hash = record_hash
            return record

    def log_inference(
        self,
        *,
        version_fingerprint: str,
        input_data: Any,
        output_data: Any,
        latency_ms: float | None = None,
        confidence: float | None = None,
        actor_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditRecord:
        return self.log_event(
            event_type="inference",
            version_fingerprint=version_fingerprint,
            input_data=input_data,
            output_data=output_data,
            latency_ms=latency_ms,
            confidence=confidence,
            actor_id=actor_id,
            metadata=metadata,
        )


def verify_chain(log_path: str | Path) -> ChainVerificationResult:
    """Verify full hash-chain integrity of an Art. 12 JSONL audit log."""
    path = Path(log_path)
    if not path.exists():
        return ChainVerificationResult(valid=False, count=0, error_index=0, reason="Log file does not exist")

    expected_prev = GENESIS_HASH
    count = 0
    with path.open("r", encoding="utf-8") as fh:
        for idx, raw_line in enumerate(fh):
            line = raw_line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                return ChainVerificationResult(
                    valid=False,
                    count=count,
                    error_index=idx,
                    reason=f"Invalid JSON: {exc}",
                )

            if record.get("prev_hash") != expected_prev:
                return ChainVerificationResult(
                    valid=False,
                    count=count,
                    error_index=idx,
                    reason=f"Broken prev_hash link at record {idx}",
                )

            recorded_hash = record.get("record_hash")
            body = {k: v for k, v in record.items() if k != "record_hash"}
            expected_hash = _compute_record_hash(body)
            if recorded_hash != expected_hash:
                return ChainVerificationResult(
                    valid=False,
                    count=count,
                    error_index=idx,
                    reason=f"Tampered payload hash mismatch at record {idx}",
                )

            expected_prev = recorded_hash
            count += 1

    return ChainVerificationResult(valid=True, count=count)
