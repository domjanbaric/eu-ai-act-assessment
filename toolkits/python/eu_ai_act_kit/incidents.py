"""EU AI Act Article 73: Serious incident tracker with statutory reporting deadline calculation."""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from .logging import AuditLogger


class IncidentCategory(str, Enum):
    """Statutory EU AI Act Art. 73(2)-(4) reporting deadline categories."""

    WIDESPREAD_OR_CRITICAL_INFRASTRUCTURE = "widespread_or_critical_infrastructure"  # 2 days (Art. 73(4))
    DEATH = "death"  # 10 days (Art. 73(3))
    GENERAL_SERIOUS_INCIDENT = "general_serious_incident"  # 15 days (Art. 73(2))


_STATUTORY_DEADLINE_DAYS: dict[IncidentCategory, tuple[int, str]] = {
    IncidentCategory.WIDESPREAD_OR_CRITICAL_INFRASTRUCTURE: (2, "Art. 73(4)"),
    IncidentCategory.DEATH: (10, "Art. 73(3)"),
    IncidentCategory.GENERAL_SERIOUS_INCIDENT: (15, "Art. 73(2)"),
}


@dataclass(frozen=True)
class SeriousIncident:
    incident_id: str
    system_id: str
    version_fingerprint: str
    category: IncidentCategory
    legal_basis: str
    title: str
    description: str
    detected_at_utc: str
    reporting_deadline_utc: str
    statutory_days: int
    affected_groups: tuple[str, ...]
    immediate_mitigation: str
    reported_by: str
    authority_notified_at_utc: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["category"] = self.category.value
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SeriousIncident":
        return cls(
            incident_id=str(data["incident_id"]),
            system_id=str(data["system_id"]),
            version_fingerprint=str(data["version_fingerprint"]),
            category=IncidentCategory(data["category"]),
            legal_basis=str(data["legal_basis"]),
            title=str(data["title"]),
            description=str(data["description"]),
            detected_at_utc=str(data["detected_at_utc"]),
            reporting_deadline_utc=str(data["reporting_deadline_utc"]),
            statutory_days=int(data["statutory_days"]),
            affected_groups=tuple(data.get("affected_groups", ())),
            immediate_mitigation=str(data.get("immediate_mitigation", "")),
            reported_by=str(data["reported_by"]),
            authority_notified_at_utc=data.get("authority_notified_at_utc"),
        )


def calculate_reporting_deadline(
    category: IncidentCategory,
    detected_at_utc: datetime | None = None,
) -> tuple[datetime, int, str]:
    """Return (deadline_utc, statutory_days, article_citation) per Art. 73(2)-(4)."""
    detected = detected_at_utc or datetime.now(timezone.utc)
    days, citation = _STATUTORY_DEADLINE_DAYS[category]
    return detected + timedelta(days=days), days, citation


class SeriousIncidentTracker:
    """Tracks Art. 73 serious incidents, deadlines, and authority notification drafts."""

    def __init__(
        self,
        *,
        store_path: str | Path | None = None,
        audit_logger: AuditLogger | None = None,
    ) -> None:
        self.store_path = Path(store_path) if store_path is not None else None
        self.audit_logger = audit_logger
        if self.store_path is not None:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self._incidents: list[SeriousIncident] = self._load()

    def _load(self) -> list[SeriousIncident]:
        if self.store_path is None or not self.store_path.exists():
            return []
        raw = json.loads(self.store_path.read_text(encoding="utf-8"))
        return [SeriousIncident.from_dict(item) for item in raw]

    def _save(self) -> None:
        if self.store_path is None:
            return
        self.store_path.write_text(
            json.dumps([i.to_dict() for i in self._incidents], indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def record_incident(
        self,
        *,
        system_id: str,
        version_fingerprint: str,
        category: IncidentCategory,
        title: str,
        description: str,
        reported_by: str,
        immediate_mitigation: str = "",
        affected_groups: tuple[str, ...] = (),
        detected_at_utc: datetime | None = None,
    ) -> SeriousIncident:
        detected = detected_at_utc or datetime.now(timezone.utc)
        deadline, days, citation = calculate_reporting_deadline(category, detected)
        incident = SeriousIncident(
            incident_id=str(uuid.uuid4()),
            system_id=system_id,
            version_fingerprint=version_fingerprint,
            category=category,
            legal_basis=citation,
            title=title,
            description=description,
            detected_at_utc=detected.isoformat().replace("+00:00", "Z"),
            reporting_deadline_utc=deadline.isoformat().replace("+00:00", "Z"),
            statutory_days=days,
            affected_groups=affected_groups,
            immediate_mitigation=immediate_mitigation,
            reported_by=reported_by,
        )
        self._incidents.append(incident)
        self._save()

        if self.audit_logger:
            self.audit_logger.log_event(
                event_type="incident",
                version_fingerprint=version_fingerprint,
                input_data={"incident_id": incident.incident_id, "title": title, "category": category.value},
                output_data={"reporting_deadline_utc": incident.reporting_deadline_utc},
                actor_id=reported_by,
                metadata={"article": citation, "statutory_days": days},
            )
        return incident

    def overdue_incidents(self, now_utc: datetime | None = None) -> list[SeriousIncident]:
        now = now_utc or datetime.now(timezone.utc)
        overdue: list[SeriousIncident] = []
        for inc in self._incidents:
            if inc.authority_notified_at_utc is not None:
                continue
            deadline = datetime.fromisoformat(inc.reporting_deadline_utc.replace("Z", "+00:00"))
            if now > deadline:
                overdue.append(inc)
        return overdue

    def render_authority_notification(self, incident: SeriousIncident) -> str:
        """Render a Markdown notification draft for EU Market Surveillance Authorities (Art. 73)."""
        groups = ", ".join(incident.affected_groups) if incident.affected_groups else "Not specified"
        return (
            f"# Serious Incident Notification Draft ({incident.legal_basis})\n\n"
            f"- **Incident ID:** `{incident.incident_id}`\n"
            f"- **AI System:** `{incident.system_id}` (Version Fingerprint: `{incident.version_fingerprint}`)\n"
            f"- **Category:** `{incident.category.value}` ({incident.statutory_days}-day statutory window)\n"
            f"- **Detected (UTC):** `{incident.detected_at_utc}`\n"
            f"- **Reporting Deadline (UTC):** `{incident.reporting_deadline_utc}`\n"
            f"- **Reported By:** `{incident.reported_by}`\n"
            f"- **Affected Persons / Groups:** {groups}\n\n"
            f"## Incident Summary\n**{incident.title}**\n\n{incident.description}\n\n"
            f"## Immediate Mitigation Taken\n{incident.immediate_mitigation or '[TODO: Document kill-switch / containment actions]'}\n"
        )
