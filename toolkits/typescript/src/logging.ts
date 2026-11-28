/**
 * EU AI Act Articles 12 & 19: Tamper-evident hash-chained audit logging with PII redaction,
 * cross-process lockfile safety, pluggable sinks, rotation, and retention guards.
 */
import { createHash, randomUUID } from "node:crypto";
import {
  closeSync,
  existsSync,
  fsyncSync,
  mkdirSync,
  openSync,
  readFileSync,
  statSync,
  unlinkSync,
  writeSync,
} from "node:fs";
import { dirname } from "node:path";

export const GENESIS_HASH = "GENESIS";
export const SCHEMA_VERSION = "1.0";
export const MIN_STATUTORY_RETENTION_DAYS = 180; // ~6 months per Art. 19(1) & Art. 26(6)

export interface PiiPattern {
  label: string;
  regex: RegExp;
}

const IBAN_RE = /\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b/g;
const CARD_CANDIDATE_RE = /(?<!\d)(?:\d[ -]?){13,19}(?!\d)/g;
const EMAIL_RE = /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g;
const IPV4_RE = /\b(?:(?:25[0-5]|2[0-4]\d|1?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|1?\d\d?)\b/g;
// Requires explicit '+' country prefix OR separators/parentheses so plain numeric IDs aren't matched.
const PHONE_RE =
  /(?<!\w)(?:\+\d{1,3}(?:[-.\s]?\(?\d{1,4}\)?){2,5}|\(\d{2,4}\)[-.\s]?\d{3,4}[-.\s]?\d{3,4}|\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b)(?!\w)/g;

function passesLuhn(digits: string): boolean {
  if (digits.length < 13 || digits.length > 19 || !/^\d+$/.test(digits)) {
    return false;
  }
  let total = 0;
  for (let i = 0; i < digits.length; i += 1) {
    let n = Number(digits[digits.length - 1 - i]);
    if (i % 2 === 1) {
      n *= 2;
      if (n > 9) n -= 9;
    }
    total += n;
  }
  return total % 10 === 0;
}

function sortKeysDeep(value: unknown): unknown {
  if (typeof value === "number" && !Number.isFinite(value)) {
    throw new Error(`Non-finite number cannot be canonically hashed: ${String(value)}`);
  }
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
  let cleaned = text.replace(IBAN_RE, "[REDACTED_IBAN]");
  cleaned = cleaned.replace(CARD_CANDIDATE_RE, (raw) => {
    const digits = raw.replace(/\D/g, "");
    return passesLuhn(digits) ? "[REDACTED_CARD]" : raw;
  });
  cleaned = cleaned.replace(EMAIL_RE, "[REDACTED_EMAIL]");
  cleaned = cleaned.replace(IPV4_RE, "[REDACTED_IP]");
  cleaned = cleaned.replace(PHONE_RE, "[REDACTED_PHONE]");

  for (const { label, regex } of extraPatterns) {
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
  lastHash?: string | null;
  errorIndex?: number;
  reason?: string;
}

export interface AuditSink {
  appendChained(buildPayload: (prevHash: string) => Omit<AuditRecord, "record_hash">): AuditRecord;
}

function computeRecordHash(body: Omit<AuditRecord, "record_hash">): string {
  return createHash("sha256").update(canonicalJson(body), "utf8").digest("hex");
}

export class InMemoryAuditSink implements AuditSink {
  private readonly items: AuditRecord[] = [];
  private lastHash: string;

  constructor(initialPrevHash = GENESIS_HASH) {
    this.lastHash = initialPrevHash;
  }

  get records(): readonly AuditRecord[] {
    return [...this.items];
  }

  appendChained(buildPayload: (prevHash: string) => Omit<AuditRecord, "record_hash">): AuditRecord {
    const body = buildPayload(this.lastHash);
    const recordHash = computeRecordHash(body);
    const record: AuditRecord = { ...body, record_hash: recordHash };
    this.items.push(record);
    this.lastHash = recordHash;
    return record;
  }
}

export class JsonlFileSink implements AuditSink {
  readonly logPath: string;
  readonly initialPrevHash: string;

  constructor(logPath: string, initialPrevHash = GENESIS_HASH) {
    this.logPath = logPath;
    this.initialPrevHash = initialPrevHash;
    mkdirSync(dirname(this.logPath), { recursive: true });
  }

  private withExclusiveLock<T>(fn: () => T): T {
    const lockPath = `${this.logPath}.lock`;
    const deadline = Date.now() + 5_000;
    let lockFd: number | null = null;

    while (lockFd === null) {
      try {
        lockFd = openSync(lockPath, "wx");
      } catch (err) {
        const code = (err as NodeJS.ErrnoException).code;
        if (code !== "EEXIST") throw err;
        // Clear stale lockfile left behind by crashed process (>30s old)
        try {
          if (Date.now() - statSync(lockPath).mtimeMs > 30_000) {
            unlinkSync(lockPath);
            continue;
          }
        } catch {
          // Lock was released concurrently
        }
        if (Date.now() > deadline) {
          throw new Error(`Timed out waiting for audit log lock: ${lockPath}`);
        }
        // Brief spin-wait without external dependencies
        const waitUntil = Date.now() + 5;
        while (Date.now() < waitUntil) {
          // intentional short busy wait
        }
      }
    }

    try {
      return fn();
    } finally {
      try {
        closeSync(lockFd);
      } finally {
        try {
          unlinkSync(lockPath);
        } catch {
          // Ignore if already removed
        }
      }
    }
  }

  private readTailHashLocked(): string {
    if (!existsSync(this.logPath)) {
      return this.initialPrevHash;
    }
    const lines = readFileSync(this.logPath, "utf8")
      .split("\n")
      .map((l) => l.trim())
      .filter((l) => l.length > 0);
    if (lines.length === 0) {
      return this.initialPrevHash;
    }
    const last = JSON.parse(lines[lines.length - 1]) as Partial<AuditRecord>;
    return String(last.record_hash ?? this.initialPrevHash);
  }

  appendChained(buildPayload: (prevHash: string) => Omit<AuditRecord, "record_hash">): AuditRecord {
    return this.withExclusiveLock(() => {
      const prevHash = this.readTailHashLocked();
      const body = buildPayload(prevHash);
      const recordHash = computeRecordHash(body);
      const record: AuditRecord = { ...body, record_hash: recordHash };
      const fd = openSync(this.logPath, "a");
      try {
        writeSync(fd, `${canonicalJson(record)}\n`, undefined, "utf8");
        fsyncSync(fd);
      } finally {
        closeSync(fd);
      }
      return record;
    });
  }
}

export interface AuditLoggerOptions {
  logPath?: string;
  sink?: AuditSink;
  systemId: string;
  includeRedactedPreviews?: boolean;
  maxPreviewChars?: number;
  extraPiiPatterns?: readonly PiiPattern[];
  retentionDays?: number;
  allowShortRetention?: boolean;
  initialPrevHash?: string;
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

export class AuditLogger {
  readonly logPath?: string;
  readonly sink: AuditSink;
  readonly systemId: string;
  readonly includeRedactedPreviews: boolean;
  readonly maxPreviewChars: number;
  readonly extraPiiPatterns: readonly PiiPattern[];
  readonly retentionDays: number;

  constructor(options: AuditLoggerOptions) {
    if (!options.sink && !options.logPath) {
      throw new Error("Provide either logPath or a custom AuditSink.");
    }
    const retentionDays = options.retentionDays ?? MIN_STATUTORY_RETENTION_DAYS;
    if (retentionDays < MIN_STATUTORY_RETENTION_DAYS && !options.allowShortRetention) {
      throw new Error(
        `retentionDays=${retentionDays} is below the Art. 19(1) / Art. 26(6) 6-month minimum ` +
          `(${MIN_STATUTORY_RETENTION_DAYS} days). Pass allowShortRetention: true only for non-high-risk or test environments.`,
      );
    }

    this.logPath = options.logPath;
    this.sink =
      options.sink ??
      new JsonlFileSink(options.logPath!, options.initialPrevHash ?? GENESIS_HASH);
    this.systemId = options.systemId;
    this.includeRedactedPreviews = options.includeRedactedPreviews ?? false;
    this.maxPreviewChars = options.maxPreviewChars ?? 160;
    this.extraPiiPatterns = options.extraPiiPatterns ?? [];
    this.retentionDays = retentionDays;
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
    const mergedMeta: Record<string, unknown> = {
      retention_days: this.retentionDays,
      ...(input.metadata ?? {}),
    };

    return this.sink.appendChained((prevHash) => ({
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
      metadata: mergedMeta,
      prev_hash: prevHash,
    }));
  }

  logInference(input: Omit<LogEventInput, "eventType">): AuditRecord {
    return this.logEvent({ ...input, eventType: "inference" });
  }

  rotateSegment(newLogPath: string): AuditLogger {
    if (!this.logPath) {
      throw new Error("rotateSegment requires a file-backed AuditLogger.");
    }
    const status = verifyChain(this.logPath);
    if (!status.valid) {
      throw new Error(`Refusing to rotate corrupted log: ${status.reason}`);
    }
    return new AuditLogger({
      logPath: newLogPath,
      systemId: this.systemId,
      includeRedactedPreviews: this.includeRedactedPreviews,
      maxPreviewChars: this.maxPreviewChars,
      extraPiiPatterns: this.extraPiiPatterns,
      retentionDays: this.retentionDays,
      allowShortRetention: true,
      initialPrevHash: status.lastHash ?? GENESIS_HASH,
    });
  }
}

export function canDeleteLog(
  logPath: string,
  options: { retentionDays?: number; nowUtc?: Date } = {},
): { allowed: boolean; reason: string } {
  if (!existsSync(logPath)) {
    return { allowed: false, reason: "Log file does not exist" };
  }
  const retentionDays = options.retentionDays ?? MIN_STATUTORY_RETENTION_DAYS;
  const lines = readFileSync(logPath, "utf8")
    .split("\n")
    .map((l) => l.trim())
    .filter((l) => l.length > 0);
  if (lines.length === 0) {
    return { allowed: true, reason: "Log file is empty" };
  }
  let latestMs = 0;
  for (const line of lines) {
    const parsed = JSON.parse(line) as { timestamp_utc: string };
    const ts = Date.parse(parsed.timestamp_utc);
    if (ts > latestMs) latestMs = ts;
  }
  const expiresAt = new Date(latestMs + retentionDays * 86_400_000);
  const now = options.nowUtc ?? new Date();
  if (now.getTime() < expiresAt.getTime()) {
    return {
      allowed: false,
      reason: `Protected under Art. 19 retention until ${expiresAt.toISOString()}`,
    };
  }
  return {
    allowed: true,
    reason: `Retention window expired on ${expiresAt.toISOString()}`,
  };
}

export function verifyChain(
  logPath: string,
  options: { initialPrevHash?: string } = {},
): ChainVerificationResult {
  if (!existsSync(logPath)) {
    return { valid: false, count: 0, errorIndex: 0, reason: "Log file does not exist" };
  }

  const rawLines = readFileSync(logPath, "utf8").split("\n");
  let expectedPrev = options.initialPrevHash ?? GENESIS_HASH;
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

  return { valid: true, count, lastHash: count > 0 ? expectedPrev : null };
}
