/**
 * EU AI Act Article 14: Human oversight gating, persistent stores, reversal & shared kill switch.
 */
import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import type { AuditLogger } from "./logging.ts";

export type DecisionStatus =
  | "AUTO_APPROVED"
  | "PENDING_HUMAN_REVIEW"
  | "HUMAN_APPROVED"
  | "HUMAN_OVERRIDDEN"
  | "HUMAN_REJECTED"
  | "HUMAN_REVERSED"
  | "BLOCKED_KILL_SWITCH";

export type HumanActionType = "approve" | "override" | "reject";

const TERMINAL_REVIEW_STATES = new Set<DecisionStatus>([
  "HUMAN_APPROVED",
  "HUMAN_OVERRIDDEN",
  "HUMAN_REJECTED",
  "HUMAN_REVERSED",
  "BLOCKED_KILL_SWITCH",
]);

const REVERSIBLE_STATES = new Set<DecisionStatus>(["AUTO_APPROVED", "HUMAN_APPROVED"]);

export interface OversightPolicy {
  minAutoApproveConfidence?: number;
  alwaysRequireHumanReview?: boolean;
  requiredReviewers?: number;
  requireRationaleOnApproval?: boolean;
}

export interface HumanReviewAction {
  reviewer_id: string;
  action: HumanActionType | "reverse";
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

export interface DecisionStore {
  get(decisionId: string): OversightDecision<unknown> | undefined;
  save(decision: OversightDecision<unknown>): void;
}

export interface KillSwitchStore {
  getState(): { active: boolean; reason: string | null };
  setState(active: boolean, reason: string | null): void;
}

export class InMemoryDecisionStore implements DecisionStore {
  private readonly maxFinalized: number;
  private readonly data = new Map<string, OversightDecision<unknown>>();

  constructor(maxFinalized = 10_000) {
    this.maxFinalized = maxFinalized;
  }

  get(decisionId: string): OversightDecision<unknown> | undefined {
    return this.data.get(decisionId);
  }

  save(decision: OversightDecision<unknown>): void {
    this.data.delete(decision.decision_id);
    this.data.set(decision.decision_id, decision);

    const finalizedKeys: string[] = [];
    for (const [k, v] of this.data.entries()) {
      if (v.status !== "PENDING_HUMAN_REVIEW") finalizedKeys.push(k);
    }
    while (finalizedKeys.length > this.maxFinalized) {
      const evictKey = finalizedKeys.shift();
      if (evictKey) this.data.delete(evictKey);
    }
  }
}

export class JsonFileDecisionStore implements DecisionStore {
  readonly path: string;

  constructor(path: string) {
    this.path = path;
    mkdirSync(dirname(this.path), { recursive: true });
  }

  private readAll(): Record<string, OversightDecision<unknown>> {
    if (!existsSync(this.path)) return {};
    return JSON.parse(readFileSync(this.path, "utf8")) as Record<string, OversightDecision<unknown>>;
  }

  get(decisionId: string): OversightDecision<unknown> | undefined {
    return this.readAll()[decisionId];
  }

  save(decision: OversightDecision<unknown>): void {
    const all = this.readAll();
    all[decision.decision_id] = decision;
    writeFileSync(this.path, `${JSON.stringify(all, null, 2)}\n`, "utf8");
  }
}

export class InMemoryKillSwitchStore implements KillSwitchStore {
  private active = false;
  private reason: string | null = null;

  getState(): { active: boolean; reason: string | null } {
    return { active: this.active, reason: this.reason };
  }

  setState(active: boolean, reason: string | null): void {
    this.active = active;
    this.reason = reason;
  }
}

export class JsonFileKillSwitchStore implements KillSwitchStore {
  readonly path: string;

  constructor(path: string) {
    this.path = path;
    mkdirSync(dirname(this.path), { recursive: true });
  }

  getState(): { active: boolean; reason: string | null } {
    if (!existsSync(this.path)) return { active: false, reason: null };
    const data = JSON.parse(readFileSync(this.path, "utf8")) as {
      active?: boolean;
      reason?: string | null;
    };
    return { active: Boolean(data.active), reason: data.reason ?? null };
  }

  setState(active: boolean, reason: string | null): void {
    writeFileSync(
      this.path,
      `${JSON.stringify({ active, reason, updated_at_utc: new Date().toISOString() }, null, 2)}\n`,
      "utf8",
    );
  }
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

export interface ReverseDecisionInput<TOutput = unknown> {
  decisionId: string;
  reviewerId: string;
  rationale: string;
  replacementOutput?: TOutput | null;
}

export class HumanOversightGate {
  readonly minAutoApproveConfidence: number;
  readonly alwaysRequireHumanReview: boolean;
  readonly requiredReviewers: number;
  readonly requireRationaleOnApproval: boolean;
  readonly auditLogger?: AuditLogger;
  readonly versionFingerprint: string;
  readonly decisionStore: DecisionStore;
  readonly killSwitchStore: KillSwitchStore;

  constructor(options: {
    policy?: OversightPolicy;
    auditLogger?: AuditLogger;
    versionFingerprint?: string;
    decisionStore?: DecisionStore;
    killSwitchStore?: KillSwitchStore;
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
    this.decisionStore = options.decisionStore ?? new InMemoryDecisionStore();
    this.killSwitchStore = options.killSwitchStore ?? new InMemoryKillSwitchStore();
  }

  get killSwitchActive(): boolean {
    return this.killSwitchStore.getState().active;
  }

  activateKillSwitch(operatorId: string, reason: string): void {
    if (!reason.trim()) {
      throw new Error("A non-empty reason is required to activate the kill switch.");
    }
    this.killSwitchStore.setState(true, reason);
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
    this.killSwitchStore.setState(false, null);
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
    const ks = this.killSwitchStore.getState();

    let decision: OversightDecision<TOutput>;
    if (ks.active) {
      decision = {
        decision_id: decisionId,
        status: "BLOCKED_KILL_SWITCH",
        ai_output: input.aiOutput,
        final_output: null,
        confidence,
        required_reviewers: this.requiredReviewers,
        reviews: [],
        reason: ks.reason,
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

    this.decisionStore.save(decision as OversightDecision<unknown>);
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

    const decision = this.decisionStore.get(input.decisionId) as OversightDecision<TOutput> | undefined;
    if (!decision) {
      throw new Error(`Unknown decisionId: ${input.decisionId}`);
    }
    if (TERMINAL_REVIEW_STATES.has(decision.status)) {
      throw new Error(
        `Decision '${input.decisionId}' is already finalized (${decision.status}). ` +
          "Use reverseDecision() for post-hoc Art. 14(4)(d) reversal.",
      );
    }
    if (decision.status !== "PENDING_HUMAN_REVIEW") {
      throw new Error(
        `Decision '${input.decisionId}' is not pending review (${decision.status}). ` +
          "Use reverseDecision() to reverse an auto-approved decision.",
      );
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

    this.decisionStore.save(decision as OversightDecision<unknown>);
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

  reverseDecision<TOutput = unknown>(
    input: ReverseDecisionInput<TOutput>,
  ): OversightDecision<TOutput> {
    if (!input.reviewerId.trim()) {
      throw new Error("reviewerId is required");
    }
    if (!input.rationale.trim()) {
      throw new Error("Non-empty rationale is required to reverse a decision");
    }

    const decision = this.decisionStore.get(input.decisionId) as OversightDecision<TOutput> | undefined;
    if (!decision) {
      throw new Error(`Unknown decisionId: ${input.decisionId}`);
    }
    if (!REVERSIBLE_STATES.has(decision.status)) {
      throw new Error(`Cannot reverse decision '${input.decisionId}' in state '${decision.status}'`);
    }

    const previousOutput = decision.final_output;
    decision.reviews.push({
      reviewer_id: input.reviewerId,
      action: "reverse",
      rationale: input.rationale,
      timestamp_utc: new Date().toISOString(),
    });
    decision.status = "HUMAN_REVERSED";
    decision.final_output = (input.replacementOutput ?? null) as TOutput | null;
    decision.reason = input.rationale;
    this.decisionStore.save(decision as OversightDecision<unknown>);

    this.auditLogger?.logEvent({
      eventType: "human_reversal",
      versionFingerprint: this.versionFingerprint,
      inputData: { decision_id: input.decisionId, previous_output: previousOutput },
      outputData: { status: decision.status, replacement_output: decision.final_output },
      actorId: input.reviewerId,
      metadata: { rationale: input.rationale, article: "14(4)(d)" },
    });

    return decision;
  }
}
