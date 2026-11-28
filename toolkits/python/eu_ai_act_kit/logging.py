"""EU AI Act Articles 12 & 19: Tamper-evident hash-chained audit logging with PII redaction."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import threading
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Protocol

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX fallback
    fcntl = None  # type: ignore[assignment]

GENESIS_HASH = "GENESIS"
SCHEMA_VERSION = "1.0"
MIN_STATUTORY_RETENTION_DAYS = 180  # ~6 months per Art. 19(1) & Art. 26(6)

_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")
_CARD_CANDIDATE_RE = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_IPV4_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|1?\d\d?)\b")
# Requires explicit '+' country prefix OR separators/parentheses so plain numeric IDs aren't matched.
_PHONE_RE = re.compile(
    r"(?<!\w)(?:"
    r"\+\d{1,3}(?:[-.\s]?\(?\d{1,4}\)?){2,5}"
    r"|"
    r"\(\d{2,4}\)[-.\s]?\d{3,4}[-.\s]?\d{3,4}"
    r"|"
    r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b"
    r")(?!\w)"
)


def _passes_luhn(digits: str) -> bool:
    if not (13 <= len(digits) <= 19) or not digits.isdigit():
        return False
    total = 0
    reverse_digits = digits[::-1]
    for idx, ch in enumerate(reverse_digits):
        n = int(ch)
        if idx % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _normalize_for_canonical_json(value: Any) -> Any:
    """Normalize values so Python and TypeScript produce byte-identical canonical JSON."""
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite float cannot be canonically hashed: {value}")
        if value.is_integer():
            return int(value)
        return value
    if isinstance(value, dict):
        return {str(k): _normalize_for_canonical_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalize_for_canonical_json(item) for item in value]
    return value


def canonical_json(payload: Any) -> str:
    """Serialize payload into deterministic canonical JSON compatible with TypeScript's canonicalJson."""
    normalized = _normalize_for_canonical_json(payload)
    return json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256_canonical(payload: Any) -> str:
    """Return SHA-256 hex digest of a canonically serialized payload."""
    if isinstance(payload, bytes):
        raw = payload
    elif isinstance(payload, str):
        raw = payload.encode("utf-8")
    else:
        raw = canonical_json(payload).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def redact_pii(
    text: str,
    extra_patterns: Iterable[tuple[str, re.Pattern[str]]] = (),
) -> str:
    """Mask common PII (IBAN, Luhn-valid payment cards, emails, IPv4, formatted phones).

    Ordered from most specific to least specific to avoid partial matches leaking card digits.
    """
    cleaned = _IBAN_RE.sub("[REDACTED_IBAN]", text)

    def _replace_card(match: re.Match[str]) -> str:
        raw = match.group(0)
        digits = re.sub(r"\D", "", raw)
        if _passes_luhn(digits):
            return "[REDACTED_CARD]"
        return raw

    cleaned = _CARD_CANDIDATE_RE.sub(_replace_card, cleaned)
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    cleaned = _IPV4_RE.sub("[REDACTED_IP]", cleaned)
    cleaned = _PHONE_RE.sub("[REDACTED_PHONE]", cleaned)

    for label, pattern in extra_patterns:
        cleaned = pattern.sub(f"[REDACTED_{label}]", cleaned)
    return cleaned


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
    last_hash: str | None = None
    error_index: int | None = None
    reason: str | None = None


def _compute_record_hash(record_without_hash: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(record_without_hash).encode("utf-8")).hexdigest()


class AuditSink(Protocol):
    """Pluggable storage backend for Art. 12 hash-chained audit logs (file, Postgres, S3 WORM, etc.)."""

    def append_chained(self, build_payload: Any) -> AuditRecord:
        """Atomically read the current tail hash, build the signed record, and persist it."""
        ...


class InMemoryAuditSink:
    """Thread-safe in-memory sink useful for unit tests or ephemeral buffering."""

    def __init__(self, initial_prev_hash: str = GENESIS_HASH) -> None:
        self._lock = threading.Lock()
        self._records: list[AuditRecord] = []
        self._last_hash = initial_prev_hash

    @property
    def records(self) -> list[AuditRecord]:
        with self._lock:
            return list(self._records)

    def append_chained(self, build_payload: Any) -> AuditRecord:
        with self._lock:
            payload = build_payload(self._last_hash)
            record_hash = _compute_record_hash(payload)
            record = AuditRecord(**payload, record_hash=record_hash)
            self._records.append(record)
            self._last_hash = record_hash
            return record


class JsonlFileSink:
    """Multi-process-safe append-only JSONL sink using advisory file locking (`fcntl.flock`)."""

    def __init__(self, log_path: str | Path, initial_prev_hash: str = GENESIS_HASH) -> None:
        self.log_path = Path(log_path)
        self.initial_prev_hash = initial_prev_hash
        self._thread_lock = threading.Lock()
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _exclusive_file(self) -> Iterator[Any]:
        with self._thread_lock:
            # Open in a+ mode so file is created atomically if absent without truncating.
            with self.log_path.open("a+", encoding="utf-8") as fh:
                if fcntl is not None:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
                try:
                    yield fh
                finally:
                    fh.flush()
                    os.fsync(fh.fileno())
                    if fcntl is not None:
                        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

    def _read_tail_hash_locked(self, fh: Any) -> str:
        fh.seek(0)
        last_line = ""
        for line in fh:
            stripped = line.strip()
            if stripped:
                last_line = stripped
        if not last_line:
            return self.initial_prev_hash
        parsed = json.loads(last_line)
        return str(parsed["record_hash"])

    def append_chained(self, build_payload: Any) -> AuditRecord:
        with self._exclusive_file() as fh:
            prev_hash = self._read_tail_hash_locked(fh)
            payload = build_payload(prev_hash)
            record_hash = _compute_record_hash(payload)
            record = AuditRecord(**payload, record_hash=record_hash)
            fh.seek(0, os.SEEK_END)
            fh.write(canonical_json(record.to_dict()) + "\n")
            return record


class AuditLogger:
    """Tamper-evident audit logger aligned with EU AI Act Articles 12 & 19.

    - Defaults to SHA-256 hashing of raw inputs/outputs (no raw PII logged).
    - Supports multi-process file locking out of the box, or any custom `AuditSink`.
    - Enforces Art. 19(1) minimum 180-day retention policy metadata by default.
    """

    def __init__(
        self,
        log_path: str | Path | None = None,
        system_id: str = "ai-system",
        *,
        sink: AuditSink | None = None,
        include_redacted_previews: bool = False,
        max_preview_chars: int = 160,
        extra_pii_patterns: Iterable[tuple[str, re.Pattern[str]]] = (),
        retention_days: int = MIN_STATUTORY_RETENTION_DAYS,
        allow_short_retention: bool = False,
        initial_prev_hash: str = GENESIS_HASH,
    ) -> None:
        if sink is None and log_path is None:
            raise ValueError("Provide either log_path or a custom AuditSink.")
        if retention_days < MIN_STATUTORY_RETENTION_DAYS and not allow_short_retention:
            raise ValueError(
                f"retention_days={retention_days} is below the Art. 19(1) / Art. 26(6) 6-month "
                f"minimum ({MIN_STATUTORY_RETENTION_DAYS} days). Pass allow_short_retention=True "
                "only for non-high-risk or test environments."
            )

        self.log_path = Path(log_path) if log_path is not None else None
        self.sink: AuditSink = sink or JsonlFileSink(self.log_path, initial_prev_hash=initial_prev_hash)  # type: ignore[arg-type]
        self.system_id = system_id
        self.include_redacted_previews = include_redacted_previews
        self.max_preview_chars = max_preview_chars
        self.extra_pii_patterns = tuple(extra_pii_patterns)
        self.retention_days = retention_days

    def _make_preview(self, value: Any) -> str | None:
        if not self.include_redacted_previews or value is None:
            return None
        text = value if isinstance(value, str) else canonical_json(value)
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
        """Append one tamper-evident event record atomically."""
        merged_meta = dict(metadata or {})
        merged_meta.setdefault("retention_days", self.retention_days)

        def _build(prev_hash: str) -> dict[str, Any]:
            return {
                "schema_version": SCHEMA_VERSION,
                "event_id": str(uuid.uuid4()),
                "timestamp_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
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
                "metadata": merged_meta,
                "prev_hash": prev_hash,
            }

        return self.sink.append_chained(_build)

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

    def rotate_segment(self, new_log_path: str | Path) -> "AuditLogger":
        """Create a new rotated AuditLogger chained cryptographically from this log's last hash."""
        if self.log_path is None:
            raise RuntimeError("rotate_segment requires a file-backed AuditLogger.")
        status = verify_chain(self.log_path)
        if not status.valid:
            raise RuntimeError(f"Refusing to rotate corrupted log: {status.reason}")
        anchor = status.last_hash or GENESIS_HASH
        return AuditLogger(
            new_log_path,
            system_id=self.system_id,
            include_redacted_previews=self.include_redacted_previews,
            max_preview_chars=self.max_preview_chars,
            extra_pii_patterns=self.extra_pii_patterns,
            retention_days=self.retention_days,
            allow_short_retention=True,
            initial_prev_hash=anchor,
        )


def can_delete_log(
    log_path: str | Path,
    *,
    retention_days: int = MIN_STATUTORY_RETENTION_DAYS,
    now_utc: datetime | None = None,
) -> tuple[bool, str]:
    """Art. 19(1) / Art. 26(6) retention guard: prevent deleting logs before the retention window expires."""
    path = Path(log_path)
    if not path.exists():
        return False, "Log file does not exist"
    last_ts: datetime | None = None
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if not stripped:
                continue
            record = json.loads(stripped)
            raw_ts = str(record["timestamp_utc"]).replace("Z", "+00:00")
            ts = datetime.fromisoformat(raw_ts)
            if last_ts is None or ts > last_ts:
                last_ts = ts
    if last_ts is None:
        return True, "Log file is empty"
    reference_now = now_utc or datetime.now(timezone.utc)
    expires_at = last_ts + timedelta(days=retention_days)
    if reference_now < expires_at:
        return False, f"Protected under Art. 19 retention until {expires_at.isoformat()}"
    return True, f"Retention window expired on {expires_at.isoformat()}"


def verify_chain(
    log_path: str | Path,
    *,
    initial_prev_hash: str = GENESIS_HASH,
) -> ChainVerificationResult:
    """Verify full hash-chain integrity of an Art. 12 JSONL audit log (or rotated segment)."""
    path = Path(log_path)
    if not path.exists():
        return ChainVerificationResult(valid=False, count=0, error_index=0, reason="Log file does not exist")

    expected_prev = initial_prev_hash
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

            expected_prev = str(recorded_hash)
            count += 1

    return ChainVerificationResult(
        valid=True,
        count=count,
        last_hash=expected_prev if count > 0 else None,
    )
