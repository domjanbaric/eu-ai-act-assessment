"""EU AI Act Art. 11, Art. 12 & Annex IV: Deterministic model, prompt & dataset versioning + registry."""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from .logging import canonical_json

_UNPINNED_PATTERNS = (
    re.compile(r"(?:^|[-_:/])latest$", re.IGNORECASE),
    re.compile(r"(?:^|[-_:/])current$", re.IGNORECASE),
    re.compile(r"(?:^|[-_:/])default$", re.IGNORECASE),
    re.compile(r"(?:^|[-_:/])auto$", re.IGNORECASE),
    re.compile(r"(?:^|[-_:/])edge$", re.IGNORECASE),
    re.compile(r"(?:^|[-_:/])nightly$", re.IGNORECASE),
    re.compile(r"(?:^|[-_:/])preview$", re.IGNORECASE),
)

_PINNED_SUFFIX_RE = re.compile(
    r"(?:20\d{2}[-_]?\d{2}[-_]?\d{2}|[-_:]v?\d+(?:\.\d+)*[-_]?\d{3}|@sha256:[0-9a-f]{8,}|[-_]00\d+)$",
    re.IGNORECASE,
)


def hash_prompt(prompt: str | Sequence[str]) -> str:
    """Return a deterministic SHA-256 hash of one or more system prompts."""
    if isinstance(prompt, str):
        raw = prompt.encode("utf-8")
    else:
        raw = canonical_json(list(prompt)).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def is_unpinned_model_id(model_id: str, *, strict: bool = False) -> bool:
    """Detect floating model aliases (e.g. 'gpt-4o-latest', 'llama3:latest').

    When strict=True, also requires an explicit date, revision number (e.g. -001), or sha256 digest.
    """
    cleaned = model_id.strip()
    if not cleaned:
        return True
    if any(pattern.search(cleaned) for pattern in _UNPINNED_PATTERNS):
        return True
    if strict and not _PINNED_SUFFIX_RE.search(cleaned):
        return True
    return False


def detect_git_commit(repo_root: str | Path = ".") -> str | None:
    """Read the current git commit SHA from CI env vars or .git/HEAD without spawning subprocesses."""
    for env_key in ("GIT_SHA", "GITHUB_SHA", "CI_COMMIT_SHA"):
        val = os.environ.get(env_key, "").strip()
        if val:
            return val
    head_file = Path(repo_root) / ".git" / "HEAD"
    if not head_file.exists():
        return None
    head_content = head_file.read_text(encoding="utf-8").strip()
    if head_content.startswith("ref: "):
        ref_path = Path(repo_root) / ".git" / head_content[5:].strip()
        if ref_path.exists():
            return ref_path.read_text(encoding="utf-8").strip()
        return None
    return head_content or None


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

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AISystemVersion":
        refs = tuple(DatasetRef(**r) for r in data.get("dataset_refs", ()))
        return cls(
            system_id=str(data["system_id"]),
            release_version=str(data["release_version"]),
            model_id=str(data["model_id"]),
            model_provider=str(data["model_provider"]),
            prompt_hash=str(data["prompt_hash"]),
            parameters=dict(data.get("parameters", {})),
            dataset_refs=refs,
            eval_metrics={str(k): float(v) for k, v in data.get("eval_metrics", {}).items()},
            git_commit=data.get("git_commit"),
            created_at_utc=str(data.get("created_at_utc", "")),
            fingerprint=str(data.get("fingerprint", "")),
        )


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
    strict_model_pinning: bool = False,
) -> AISystemVersion:
    """Create an immutable, fingerprinted AI system version snapshot."""
    if not allow_unpinned_model and is_unpinned_model_id(model_id, strict=strict_model_pinning):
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
    fingerprint = hashlib.sha256(canonical_json(core_payload).encode("utf-8")).hexdigest()

    return AISystemVersion(
        system_id=system_id,
        release_version=release_version,
        model_id=model_id,
        model_provider=model_provider,
        prompt_hash=prompt_hash,
        parameters=params,
        dataset_refs=refs,
        eval_metrics=metrics,
        git_commit=git_commit if git_commit is not None else detect_git_commit(),
        created_at_utc=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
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

    substantial_triggers = {"model_id", "model_provider", "prompt_hash", "dataset_refs"}
    needs_review = bool(substantial_triggers.intersection(changed))

    return VersionDiff(
        changed_fields=tuple(changed),
        details=details,
        requires_substantial_modification_review=needs_review,
    )


class VersionRegistry:
    """JSON-backed persistent registry for AI system versions and Annex IV §6 changelog export."""

    def __init__(self, registry_path: str | Path) -> None:
        self.registry_path = Path(registry_path)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self._versions: list[AISystemVersion] = self._load()

    def _load(self) -> list[AISystemVersion]:
        if not self.registry_path.exists():
            return []
        raw = json.loads(self.registry_path.read_text(encoding="utf-8"))
        return [AISystemVersion.from_dict(item) for item in raw]

    def _save(self) -> None:
        data = [v.to_dict() for v in self._versions]
        self.registry_path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def register(self, snapshot: AISystemVersion) -> AISystemVersion:
        if any(v.fingerprint == snapshot.fingerprint for v in self._versions):
            return snapshot
        self._versions.append(snapshot)
        self._save()
        return snapshot

    def get(self, fingerprint: str) -> AISystemVersion | None:
        for version in self._versions:
            if version.fingerprint == fingerprint:
                return version
        return None

    def list_versions(self, system_id: str | None = None) -> list[AISystemVersion]:
        if system_id is None:
            return list(self._versions)
        return [v for v in self._versions if v.system_id == system_id]

    def latest(self, system_id: str) -> AISystemVersion | None:
        matches = self.list_versions(system_id)
        return matches[-1] if matches else None

    def export_annex_iv_changelog(self, system_id: str) -> str:
        """Render a Markdown lifecycle changelog table ready for Annex IV §6."""
        versions = self.list_versions(system_id)
        lines = [
            f"## Lifecycle Change Log — `{system_id}` (Annex IV §6)",
            "",
            "| Date (UTC) | Release | Model ID | Fingerprint | Changed Fields | Substantial Mod Review (Art. 3(23)) |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
        prev: AISystemVersion | None = None
        for v in versions:
            if prev is None:
                changed_str = "Initial release"
                review_str = "Baseline"
            else:
                d = diff_versions(prev, v)
                changed_str = ", ".join(d.changed_fields) or "Metadata only"
                review_str = "REQUIRED" if d.requires_substantial_modification_review else "No"
            lines.append(
                f"| `{v.created_at_utc}` | `{v.release_version}` | `{v.model_id}` | "
                f"`{v.fingerprint[:12]}` | {changed_str} | {review_str} |"
            )
            prev = v
        return "\n".join(lines) + "\n"
