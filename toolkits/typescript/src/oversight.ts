/**
 * EU AI Act Article 14: Human oversight gating, overrides, dual verification & kill switch.
 */
import { randomUUID } from "node:crypto";
import type { AuditLogger } from "./logging.ts";

export type DecisionStatus =
  | "AUTO_APPROVED"
  | "PENDING_HUMAN_REVIEW"
  | "HUMAN_APPROVED"
  | "HUMAN_OVERRIDDEN"
  | "HUMAN_REJECTED"
  | "BLOCKED_KILL_SWITCH";

export type HumanActionType = "approve" | "override" | "reject";

export interface OversightPolicy {
  minAutoApproveConfidence?: number;
  alwaysRequireHumanReview?: boolean;
  requiredReviewers?: number;
  requireRationaleOnApproval?: boolean;
}

export interface HumanReviewAction {
  reviewer_id: string;
  action: HumanActionType;
  rationale: string;
  timestamp_utc: string;
}

export interface OversightDecision<TOutput = unknown> {
  decision_id: string;
  status: DecisionStatus;
  ai_output: TOutput;
  final_output: TOutput | null;
  confidence: number | null;
  required_reviewers: number;
  reviews: HumanReviewAction[];
  reason: string | null;
}

export interface EvaluateInput<TOutput = unknown> {
  inputData: unknown;
  aiOutput: TOutput;
  confidence?: number | null;
  actorId?: string | null;
}

export interface RecordHumanDecisionInput<TOutput = unknown> {
  decisionId: string;
  reviewerId: string;
  action: HumanActionType;
  rationale?: string;
  overrideOutput?: TOutput;
}

export class HumanOversightGate {
  readonly minAutoApproveConfidence: number;
  readonly alwaysRequireHumanReview: boolean;
  readonly requiredReviewers: number;
  readonly requireRationaleOnApproval: boolean;
  readonly auditLogger?: AuditLogger;
  readonly versionFingerprint: string;

  private _killSwitchActive = false;
  private _killSwitchReason: string | null = null;
  private readonly decisions = new Map<string, OversightDecision<unknown>>();

  constructor(options: {
    policy?: OversightPolicy;
    auditLogger?: AuditLogger;
    versionFingerprint?: string;
  } = {}) {
    const policy = options.policy ?? {};
    const threshold = policy.minAutoApproveConfidence ?? 0.85;
    const reviewers = policy.requiredReviewers ?? 1;

    if (threshold < 0 || threshold > 1) {
      throw new Error("minAutoApproveConfidence must be between 0.0 and 1.0");
    }
    if (reviewers < 1) {
      throw new Error("requiredReviewers must be >= 1");
    }

    this.minAutoApproveConfidence = threshold;
    this.alwaysRequireHumanReview = policy.alwaysRequireHumanReview ?? false;
    this.requiredReviewers = reviewers;
    this.requireRationaleOnApproval = policy.requireRationaleOnApproval ?? false;
    this.auditLogger = options.auditLogger;
    this.versionFingerprint = options.versionFingerprint ?? "unversioned";
  }

  get killSwitchActive(): boolean {
    return this._killSwitchActive;
  }

  activateKillSwitch(operatorId: string, reason: string): void {
    if (!reason.trim()) {
      throw new Error("A non-empty reason is required to activate the kill switch.");
    }
    this._killSwitchActive = true;
    this._killSwitchReason = reason;
    this.auditLogger?.logEvent({
      eventType: "kill_switch",
      versionFingerprint: this.versionFingerprint,
      inputData: { action: "activate", reason },
      outputData: { kill_switch_active: true },
      actorId: operatorId,
      metadata: { article: "14(4)(e)" },
    });
  }

  deactivateKillSwitch(operatorId: string, reason: string): void {
    if (!reason.trim()) {
      throw new Error("A non-empty reason is required to deactivate the kill switch.");
    }
    this._killSwitchActive = false;
    this._killSwitchReason = null;
    this.auditLogger?.logEvent({
      eventType: "kill_switch",
      versionFingerprint: this.versionFingerprint,
      inputData: { action: "deactivate", reason },
      outputData: { kill_switch_active: false },
      actorId: operatorId,
      metadata: { article: "14(4)(e)" },
    });
  }

  evaluate<TOutput>(input: EvaluateInput<TOutput>): OversightDecision<TOutput> {
    const decisionId = randomUUID();
    const confidence = input.confidence ?? null;

    let decision: OversightDecision<TOutput>;
    if (this._killSwitchActive) {
      decision = {
        decision_id: decisionId,
        status: "BLOCKED_KILL_SWITCH",
        ai_output: input.aiOutput,
        final_output: null,
        confidence,
        required_reviewers: this.requiredReviewers,
        reviews: [],
        reason: this._killSwitchReason,
      };
    } else if (
      this.alwaysRequireHumanReview ||
      confidence === null ||
      confidence < this.minAutoApproveConfidence
    ) {
      decision = {
        decision_id: decisionId,
        status: "PENDING_HUMAN_REVIEW",
        ai_output: input.aiOutput,
        final_output: null,
        confidence,
        required_reviewers: this.requiredReviewers,
        reviews: [],
        reason: "Escalated for human oversight per Art. 14 policy",
      };
    } else {
      decision = {
        decision_id: decisionId,
        status: "AUTO_APPROVED",
        ai_output: input.aiOutput,
        final_output: input.aiOutput,
        confidence,
        required_reviewers: this.requiredReviewers,
        reviews: [],
        reason: null,
      };
    }

    this.decisions.set(decisionId, decision as OversightDecision<unknown>);
    this.auditLogger?.logInference({
      versionFingerprint: this.versionFingerprint,
      inputData: input.inputData,
      outputData: decision.final_output,
      confidence,
      actorId: input.actorId ?? null,
      metadata: {
        decision_id: decision.decision_id,
        oversight_status: decision.status,
      },
    });
    return decision;
  }

  recordHumanDecision<TOutput = unknown>(
    input: RecordHumanDecisionInput<TOutput>,
  ): OversightDecision<TOutput> {
    const rationale = input.rationale ?? "";
    if (!input.reviewerId.trim()) {
      throw new Error("reviewerId is required");
    }
    if ((input.action === "override" || input.action === "reject") && !rationale.trim()) {
      throw new Error(`Non-empty rationale is required for action='${input.action}'`);
    }
    if (input.action === "approve" && this.requireRationaleOnApproval && !rationale.trim()) {
      throw new Error("Policy requires rationale on approval to mitigate automation bias");
    }

    const decision = this.decisions.get(input.decisionId) as OversightDecision<TOutput> | undefined;
    if (!decision) {
      throw new Error(`Unknown decisionId: ${input.decisionId}`);
    }
    if (decision.status === "BLOCKED_KILL_SWITCH") {
      throw new Error("Cannot approve/override a decision blocked by an active kill switch");
    }
    if (decision.reviews.some((r) => r.reviewer_id === input.reviewerId)) {
      throw new Error(`Reviewer '${input.reviewerId}' has already reviewed decision '${input.decisionId}'`);
    }

    decision.reviews.push({
      reviewer_id: input.reviewerId,
      action: input.action,
      rationale,
      timestamp_utc: new Date().toISOString(),
    });

    if (input.action === "reject") {
      decision.status = "HUMAN_REJECTED";
      decision.final_output = null;
      decision.reason = rationale;
    } else if (input.action === "override") {
      decision.status = "HUMAN_OVERRIDDEN";
      decision.final_output = (input.overrideOutput ?? null) as TOutput | null;
      decision.reason = rationale;
    } else {
      const approvals = decision.reviews.filter((r) => r.action === "approve").length;
      if (approvals >= decision.required_reviewers) {
        decision.status = "HUMAN_APPROVED";
        decision.final_output = decision.ai_output;
        decision.reason = rationale || "Approved by required human reviewers";
      }
    }

    this.auditLogger?.logEvent({
      eventType: input.action === "override" ? "human_override" : "human_review",
      versionFingerprint: this.versionFingerprint,
      inputData: { decision_id: input.decisionId, ai_output: decision.ai_output },
      outputData: { status: decision.status, final_output: decision.final_output },
      actorId: input.reviewerId,
      metadata: { action: input.action, rationale, article: "14(4)(d)" },
    });

    return decision;
  }
}
