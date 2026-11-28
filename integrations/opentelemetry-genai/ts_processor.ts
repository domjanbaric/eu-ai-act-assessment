/**
 * Duck-typed OpenTelemetry SpanProcessor adding EU AI Act Art. 12 & 19 compliance attributes.
 * Compatible with `@opentelemetry/sdk-trace-base` without requiring it at import time.
 */
import { createHash } from "node:crypto";
import type { AuditLogger } from "../../toolkits/typescript/src/logging.ts";

export interface OTelLikeSpan {
  readonly name?: string;
  readonly attributes?: Record<string, unknown>;
  setAttribute(key: string, value: string | number | boolean): unknown;
}

export interface EuAiActSpanProcessorOptions {
  systemId: string;
  versionFingerprint: string;
  riskTier?: "high_risk" | "limited" | "gpai" | "minimal";
  retentionDays?: number;
  redactRawPrompts?: boolean;
  auditLogger?: AuditLogger;
}

function sha256Text(value: unknown): string {
  return createHash("sha256").update(String(value), "utf8").digest("hex");
}

export class EuAiActSpanProcessor {
  readonly systemId: string;
  readonly versionFingerprint: string;
  readonly riskTier: string;
  readonly retentionDays: number;
  readonly redactRawPrompts: boolean;
  readonly auditLogger?: AuditLogger;

  constructor(options: EuAiActSpanProcessorOptions) {
    const riskTier = options.riskTier ?? "high_risk";
    const retentionDays = options.retentionDays ?? 180;
    if (retentionDays < 180 && riskTier === "high_risk") {
      throw new Error("High-risk systems require retentionDays >= 180 per Art. 19(1).");
    }
    this.systemId = options.systemId;
    this.versionFingerprint = options.versionFingerprint;
    this.riskTier = riskTier;
    this.retentionDays = retentionDays;
    this.redactRawPrompts = options.redactRawPrompts ?? true;
    this.auditLogger = options.auditLogger;
  }

  onStart(span: OTelLikeSpan): void {
    span.setAttribute("eu_ai_act.system_id", this.systemId);
    span.setAttribute("eu_ai_act.version_fingerprint", this.versionFingerprint);
    span.setAttribute("eu_ai_act.risk_tier", this.riskTier);
    span.setAttribute("eu_ai_act.retention_days", this.retentionDays);
  }

  onEnd(span: OTelLikeSpan): void {
    const attrs = span.attributes ?? {};
    const isGenAi =
      Object.keys(attrs).some((k) => k.startsWith("gen_ai.")) ||
      attrs["eu_ai_act.system_id"] === this.systemId;
    if (!isGenAi) return;

    const rawInput = attrs["gen_ai.prompt"] ?? attrs["gen_ai.input.messages"];
    const rawOutput = attrs["gen_ai.completion"] ?? attrs["gen_ai.output.messages"];

    if (this.redactRawPrompts && typeof span.setAttribute === "function") {
      if (rawInput !== undefined) {
        span.setAttribute("eu_ai_act.input_sha256", sha256Text(rawInput));
        span.setAttribute("gen_ai.prompt", "[REDACTED_HASH_RECORDED]");
      }
      if (rawOutput !== undefined) {
        span.setAttribute("eu_ai_act.output_sha256", sha256Text(rawOutput));
        span.setAttribute("gen_ai.completion", "[REDACTED_HASH_RECORDED]");
      }
    }

    if (this.auditLogger) {
      const modelId = attrs["gen_ai.request.model"] ?? attrs["gen_ai.response.model"] ?? null;
      this.auditLogger.logInference({
        versionFingerprint: this.versionFingerprint,
        inputData: rawInput ?? span.name ?? "span",
        outputData: rawOutput ?? "completed",
        metadata: {
          otel_span_name: span.name ?? null,
          gen_ai_model: modelId,
          risk_tier: this.riskTier,
        },
      });
    }
  }

  async forceFlush(): Promise<void> {
    return undefined;
  }

  async shutdown(): Promise<void> {
    return undefined;
  }
}
