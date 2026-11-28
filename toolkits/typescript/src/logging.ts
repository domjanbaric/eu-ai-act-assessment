/**
 * EU AI Act Articles 12 & 19: Tamper-evident hash-chained audit logging with PII redaction.
 */
import { createHash, randomUUID } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname } from "node:path";

export const GENESIS_HASH = "GENESIS";
export const SCHEMA_VERSION = "1.0";

export interface PiiPattern {
  label: string;
  regex: RegExp;
}

const DEFAULT_PII_PATTERNS: readonly PiiPattern[] = [
  { label: "EMAIL", regex: /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g },
  {
    label: "PHONE",
    regex: /(?<!\w)(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)\d{3,4}[-.\s]?\d{3,4}(?!\w)/g,
  },
  { label: "IBAN", regex: /\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b/g },
  { label: "CARD", regex: /\b(?:\d[ -]*?){13,19}\b/g },
];

function sortKeysDeep(value: unknown): unknown {
  if (Array.isArray(value)) {
    return value.map(sortKeysDeep);
  }
  if (value !== null && typeof value === "object") {
    const record = value as Record<string, unknown>;
    const sorted: Record<string, unknown> = {};
    for (const key of Object.keys(record).sort()) {
      const entry = record[key];
      if (entry !== undefined) {
        sorted[key] = sortKeysDeep(entry);
      }
    }
    return sorted;
  }
  return value;
}

export function canonicalJson(payload: unknown): string {
  return JSON.stringify(sortKeysDeep(payload));
}

export function sha256Canonical(payload: unknown): string {
  if (typeof payload === "string") {
    return createHash("sha256").update(payload, "utf8").digest("hex");
  }
  if (Buffer.isBuffer(payload) || payload instanceof Uint8Array) {
    return createHash("sha256").update(payload).digest("hex");
  }
  return createHash("sha256").update(canonicalJson(payload), "utf8").digest("hex");
}

export function redactPii(text: string, extraPatterns: readonly PiiPattern[] = []): string {
  let cleaned = text;
  for (const { label, regex } of [...DEFAULT_PII_PATTERNS, ...extraPatterns]) {
    const globalRegex = regex.global ? regex : new RegExp(regex.source, `${regex.flags}g`);
    cleaned = cleaned.replace(globalRegex, `[REDACTED_${label}]`);
  }
  return cleaned;
}

export interface AuditRecord {
  schema_version: string;
  event_id: string;
  timestamp_utc: string;
  system_id: string;
  event_type: string;
  version_fingerprint: string;
  input_hash: string;
  output_hash: string;
  input_preview: string | null;
  output_preview: string | null;
  latency_ms: number | null;
  confidence: number | null;
  actor_id: string | null;
  metadata: Record<string, unknown>;
  prev_hash: string;
  record_hash: string;
}

export interface ChainVerificationResult {
  valid: boolean;
  count: number;
  errorIndex?: number;
  reason?: string;
}

export interface AuditLoggerOptions {
  logPath: string;
  systemId: string;
  includeRedactedPreviews?: boolean;
  maxPreviewChars?: number;
  extraPiiPatterns?: readonly PiiPattern[];
}

export interface LogEventInput {
  eventType: string;
  versionFingerprint: string;
  inputData: unknown;
  outputData: unknown;
  latencyMs?: number | null;
  confidence?: number | null;
  actorId?: string | null;
  metadata?: Record<string, unknown>;
}

function computeRecordHash(body: Omit<AuditRecord, "record_hash">): string {
  return createHash("sha256").update(canonicalJson(body), "utf8").digest("hex");
}

export class AuditLogger {
  readonly logPath: string;
  readonly systemId: string;
  readonly includeRedactedPreviews: boolean;
  readonly maxPreviewChars: number;
  readonly extraPiiPatterns: readonly PiiPattern[];
  private lastHash: string;

  constructor(options: AuditLoggerOptions) {
    this.logPath = options.logPath;
    this.systemId = options.systemId;
    this.includeRedactedPreviews = options.includeRedactedPreviews ?? false;
    this.maxPreviewChars = options.maxPreviewChars ?? 160;
    this.extraPiiPatterns = options.extraPiiPatterns ?? [];
    mkdirSync(dirname(this.logPath), { recursive: true });
    this.lastHash = this.loadLastHash();
  }

  private loadLastHash(): string {
    if (!existsSync(this.logPath)) {
      return GENESIS_HASH;
    }
    const lines = readFileSync(this.logPath, "utf8")
      .split("\n")
      .map((l) => l.trim())
      .filter((l) => l.length > 0);
    if (lines.length === 0) {
      return GENESIS_HASH;
    }
    const last = JSON.parse(lines[lines.length - 1]) as Partial<AuditRecord>;
    return String(last.record_hash ?? GENESIS_HASH);
  }

  private makePreview(value: unknown): string | null {
    if (!this.includeRedactedPreviews || value === null || value === undefined) {
      return null;
    }
    const text = typeof value === "string" ? value : canonicalJson(value);
    const cleaned = redactPii(text, this.extraPiiPatterns);
    return cleaned.length > this.maxPreviewChars
      ? `${cleaned.slice(0, this.maxPreviewChars)}...`
      : cleaned;
  }

  logEvent(input: LogEventInput): AuditRecord {
    const body: Omit<AuditRecord, "record_hash"> = {
      schema_version: SCHEMA_VERSION,
      event_id: randomUUID(),
      timestamp_utc: new Date().toISOString(),
      system_id: this.systemId,
      event_type: input.eventType,
      version_fingerprint: input.versionFingerprint,
      input_hash: sha256Canonical(input.inputData),
      output_hash: sha256Canonical(input.outputData),
      input_preview: this.makePreview(input.inputData),
      output_preview: this.makePreview(input.outputData),
      latency_ms: input.latencyMs ?? null,
      confidence: input.confidence ?? null,
      actor_id: input.actorId ?? null,
      metadata: input.metadata ?? {},
      prev_hash: this.lastHash,
    };

    const recordHash = computeRecordHash(body);
    const record: AuditRecord = { ...body, record_hash: recordHash };
    appendFileSync(this.logPath, `${canonicalJson(record)}\n`, "utf8");
    this.lastHash = recordHash;
    return record;
  }

  logInference(input: Omit<LogEventInput, "eventType">): AuditRecord {
    return this.logEvent({ ...input, eventType: "inference" });
  }
}

export function verifyChain(logPath: string): ChainVerificationResult {
  if (!existsSync(logPath)) {
    return { valid: false, count: 0, errorIndex: 0, reason: "Log file does not exist" };
  }

  const rawLines = readFileSync(logPath, "utf8").split("\n");
  let expectedPrev = GENESIS_HASH;
  let count = 0;

  for (let idx = 0; idx < rawLines.length; idx += 1) {
    const line = rawLines[idx].trim();
    if (!line) continue;

    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(line) as Record<string, unknown>;
    } catch (err) {
      return { valid: false, count, errorIndex: idx, reason: `Invalid JSON: ${String(err)}` };
    }

    if (parsed.prev_hash !== expectedPrev) {
      return { valid: false, count, errorIndex: idx, reason: `Broken prev_hash link at record ${idx}` };
    }

    const recordedHash = parsed.record_hash;
    const { record_hash: _ignored, ...body } = parsed;
    const expectedHash = computeRecordHash(body as Omit<AuditRecord, "record_hash">);
    if (recordedHash !== expectedHash) {
      return {
        valid: false,
        count,
        errorIndex: idx,
        reason: `Tampered payload hash mismatch at record ${idx}`,
      };
    }

    expectedPrev = String(recordedHash);
    count += 1;
  }

  return { valid: true, count };
}
