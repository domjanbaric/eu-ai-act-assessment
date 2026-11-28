/**
 * EU AI Act Article 73: Serious incident tracker with statutory reporting deadline calculation.
 */
import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import type { AuditLogger } from "./logging.ts";

export type IncidentCategory =
  | "widespread_or_critical_infrastructure" // 2 days (Art. 73(4))
  | "death" // 10 days (Art. 73(3))
  | "general_serious_incident"; // 15 days (Art. 73(2))

const STATUTORY_DEADLINES: Record<IncidentCategory, { days: number; article: string }> = {
  widespread_or_critical_infrastructure: { days: 2, article: "Art. 73(4)" },
  death: { days: 10, article: "Art. 73(3)" },
  general_serious_incident: { days: 15, article: "Art. 73(2)" },
};

export interface SeriousIncident {
  incident_id: string;
  system_id: string;
  version_fingerprint: string;
  category: IncidentCategory;
  legal_basis: string;
  title: string;
  description: string;
  detected_at_utc: string;
  reporting_deadline_utc: string;
  statutory_days: number;
  affected_groups: readonly string[];
  immediate_mitigation: string;
  reported_by: string;
  authority_notified_at_utc: string | null;
}

export interface RecordIncidentInput {
  systemId: string;
  versionFingerprint: string;
  category: IncidentCategory;
  title: string;
  description: string;
  reportedBy: string;
  immediateMitigation?: string;
  affectedGroups?: readonly string[];
  detectedAtUtc?: Date;
}

export function calculateReportingDeadline(
  category: IncidentCategory,
  detectedAtUtc: Date = new Date(),
): { deadlineUtc: Date; statutoryDays: number; legalBasis: string } {
  const rule = STATUTORY_DEADLINES[category];
  return {
    deadlineUtc: new Date(detectedAtUtc.getTime() + rule.days * 86_400_000),
    statutoryDays: rule.days,
    legalBasis: rule.article,
  };
}

export class SeriousIncidentTracker {
  readonly storePath?: string;
  readonly auditLogger?: AuditLogger;
  private incidents: SeriousIncident[];

  constructor(options: { storePath?: string; auditLogger?: AuditLogger } = {}) {
    this.storePath = options.storePath;
    this.auditLogger = options.auditLogger;
    if (this.storePath) {
      mkdirSync(dirname(this.storePath), { recursive: true });
    }
    this.incidents = this.load();
  }

  private load(): SeriousIncident[] {
    if (!this.storePath || !existsSync(this.storePath)) return [];
    return JSON.parse(readFileSync(this.storePath, "utf8")) as SeriousIncident[];
  }

  private save(): void {
    if (!this.storePath) return;
    writeFileSync(this.storePath, `${JSON.stringify(this.incidents, null, 2)}\n`, "utf8");
  }

  recordIncident(input: RecordIncidentInput): SeriousIncident {
    const detected = input.detectedAtUtc ?? new Date();
    const { deadlineUtc, statutoryDays, legalBasis } = calculateReportingDeadline(
      input.category,
      detected,
    );
    const incident: SeriousIncident = {
      incident_id: randomUUID(),
      system_id: input.systemId,
      version_fingerprint: input.versionFingerprint,
      category: input.category,
      legal_basis: legalBasis,
      title: input.title,
      description: input.description,
      detected_at_utc: detected.toISOString(),
      reporting_deadline_utc: deadlineUtc.toISOString(),
      statutory_days: statutoryDays,
      affected_groups: [...(input.affectedGroups ?? [])],
      immediate_mitigation: input.immediateMitigation ?? "",
      reported_by: input.reportedBy,
      authority_notified_at_utc: null,
    };

    this.incidents.push(incident);
    this.save();

    this.auditLogger?.logEvent({
      eventType: "incident",
      versionFingerprint: input.versionFingerprint,
      inputData: {
        incident_id: incident.incident_id,
        title: input.title,
        category: input.category,
      },
      outputData: { reporting_deadline_utc: incident.reporting_deadline_utc },
      actorId: input.reportedBy,
      metadata: { article: legalBasis, statutory_days: statutoryDays },
    });
    return incident;
  }

  overdueIncidents(nowUtc: Date = new Date()): SeriousIncident[] {
    return this.incidents.filter(
      (inc) =>
        inc.authority_notified_at_utc === null &&
        nowUtc.getTime() > Date.parse(inc.reporting_deadline_utc),
    );
  }

  renderAuthorityNotification(incident: SeriousIncident): string {
    const groups =
      incident.affected_groups.length > 0 ? incident.affected_groups.join(", ") : "Not specified";
    return (
      `# Serious Incident Notification Draft (${incident.legal_basis})\n\n` +
      `- **Incident ID:** \`${incident.incident_id}\`\n` +
      `- **AI System:** \`${incident.system_id}\` (Version Fingerprint: \`${incident.version_fingerprint}\`)\n` +
      `- **Category:** \`${incident.category}\` (${incident.statutory_days}-day statutory window)\n` +
      `- **Detected (UTC):** \`${incident.detected_at_utc}\`\n` +
      `- **Reporting Deadline (UTC):** \`${incident.reporting_deadline_utc}\`\n` +
      `- **Reported By:** \`${incident.reported_by}\`\n` +
      `- **Affected Persons / Groups:** ${groups}\n\n` +
      `## Incident Summary\n**${incident.title}**\n\n${incident.description}\n\n` +
      `## Immediate Mitigation Taken\n${incident.immediate_mitigation || "[TODO: Document kill-switch / containment actions]"}\n`
    );
  }
}
