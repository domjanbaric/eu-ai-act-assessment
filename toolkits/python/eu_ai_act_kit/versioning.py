"""EU AI Act Art. 11, Art. 12 & Annex IV: Deterministic model, prompt & dataset versioning."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Sequence

_UNPINNED_PATTERNS = (
    re.compile(r"(?:^|[-_:/])latest$", re.IGNORECASE),
    re.compile(r"(?:^|[-_:/])current$", re.IGNORECASE),
    re.compile(r"(?:^|[-_:/])default$", re.IGNORECASE),
    re.compile(r"(?:^|[-_:/])auto$", re.IGNORECASE),
)


def _canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def hash_prompt(prompt: str | Sequence[str]) -> str:
    """Return a deterministic SHA-256 hash of one or more system prompts."""
    if isinstance(prompt, str):
        raw = prompt.encode("utf-8")
    else:
        raw = _canonical_json(list(prompt)).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def is_unpinned_model_id(model_id: str) -> bool:
    """Detect floating model aliases (e.g. 'gpt-4o-latest', 'llama3:latest')."""
    cleaned = model_id.strip()
    if not cleaned:
        return True
    return any(pattern.search(cleaned) for pattern in _UNPINNED_PATTERNS)


@dataclass(frozen=True)
class DatasetRef:
    name: str
    version: str
    sha256: str


@dataclass(frozen=True)
class AISystemVersion:
    system_id: str
    release_version: str
    model_id: str
    model_provider: str
    prompt_hash: str
    parameters: dict[str, Any] = field(default_factory=dict)
    dataset_refs: tuple[DatasetRef, ...] = ()
    eval_metrics: dict[str, float] = field(default_factory=dict)
    git_commit: str | None = None
    created_at_utc: str = ""
    fingerprint: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class VersionDiff:
    changed_fields: tuple[str, ...]
    details: dict[str, dict[str, Any]]
    requires_substantial_modification_review: bool


def create_version_snapshot(
    *,
    system_id: str,
    release_version: str,
    model_id: str,
    model_provider: str,
    system_prompt: str | Sequence[str],
    parameters: dict[str, Any] | None = None,
    dataset_refs: Sequence[DatasetRef] = (),
    eval_metrics: dict[str, float] | None = None,
    git_commit: str | None = None,
    allow_unpinned_model: bool = False,
) -> AISystemVersion:
    """Create an immutable, fingerprinted AI system version snapshot."""
    if not allow_unpinned_model and is_unpinned_model_id(model_id):
        raise ValueError(
            f"Model ID '{model_id}' appears unpinned (floating alias). "
            "Pin an explicit version/snapshot ID for Art. 11 & Art. 12 traceability, "
            "or pass allow_unpinned_model=True for non-production experiments."
        )

    prompt_hash = hash_prompt(system_prompt)
    params = dict(parameters or {})
    refs = tuple(dataset_refs)
    metrics = dict(eval_metrics or {})

    core_payload = {
        "system_id": system_id,
        "release_version": release_version,
        "model_id": model_id,
        "model_provider": model_provider,
        "prompt_hash": prompt_hash,
        "parameters": params,
        "dataset_refs": [asdict(ref) for ref in refs],
    }
    fingerprint = hashlib.sha256(_canonical_json(core_payload).encode("utf-8")).hexdigest()

    return AISystemVersion(
        system_id=system_id,
        release_version=release_version,
        model_id=model_id,
        model_provider=model_provider,
        prompt_hash=prompt_hash,
        parameters=params,
        dataset_refs=refs,
        eval_metrics=metrics,
        git_commit=git_commit,
        created_at_utc=datetime.now(timezone.utc).isoformat(),
        fingerprint=fingerprint,
    )


def diff_versions(old: AISystemVersion, new: AISystemVersion) -> VersionDiff:
    """Compare two snapshots to flag changes relevant to Art. 3(23) substantial modification review."""
    tracked_fields = ("model_id", "model_provider", "prompt_hash", "parameters", "dataset_refs")
    changed: list[str] = []
    details: dict[str, dict[str, Any]] = {}

    for field_name in tracked_fields:
        old_val = getattr(old, field_name)
        new_val = getattr(new, field_name)
        if old_val != new_val:
            changed.append(field_name)
            details[field_name] = {"old": old_val, "new": new_val}

    # Model, prompt, or dataset changes may alter intended behavior/risk profile (Art. 3(23)).
    substantial_triggers = {"model_id", "model_provider", "prompt_hash", "dataset_refs"}
    needs_review = bool(substantial_triggers.intersection(changed))

    return VersionDiff(
        changed_fields=tuple(changed),
        details=details,
        requires_substantial_modification_review=needs_review,
    )
