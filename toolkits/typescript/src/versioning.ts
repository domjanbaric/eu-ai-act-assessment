/**
 * EU AI Act Art. 11, Art. 12 & Annex IV: Deterministic model, prompt & dataset versioning.
 */
import { createHash } from "node:crypto";
import { canonicalJson } from "./logging.ts";

const UNPINNED_PATTERNS: readonly RegExp[] = [
  /(?:^|[-_:/])latest$/i,
  /(?:^|[-_:/])current$/i,
  /(?:^|[-_:/])default$/i,
  /(?:^|[-_:/])auto$/i,
];

export function hashPrompt(prompt: string | readonly string[]): string {
  const payload = typeof prompt === "string" ? prompt : canonicalJson(prompt);
  return createHash("sha256").update(payload, "utf8").digest("hex");
}

export function isUnpinnedModelId(modelId: string): boolean {
  const cleaned = modelId.trim();
  if (!cleaned) return true;
  return UNPINNED_PATTERNS.some((re) => re.test(cleaned));
}

export interface DatasetRef {
  name: string;
  version: string;
  sha256: string;
}

export interface AISystemVersion {
  system_id: string;
  release_version: string;
  model_id: string;
  model_provider: string;
  prompt_hash: string;
  parameters: Record<string, unknown>;
  dataset_refs: readonly DatasetRef[];
  eval_metrics: Record<string, number>;
  git_commit: string | null;
  created_at_utc: string;
  fingerprint: string;
}

export interface CreateVersionInput {
  systemId: string;
  releaseVersion: string;
  modelId: string;
  modelProvider: string;
  systemPrompt: string | readonly string[];
  parameters?: Record<string, unknown>;
  datasetRefs?: readonly DatasetRef[];
  evalMetrics?: Record<string, number>;
  gitCommit?: string | null;
  allowUnpinnedModel?: boolean;
}

export interface VersionDiff {
  changedFields: readonly string[];
  details: Record<string, { old: unknown; new: unknown }>;
  requiresSubstantialModificationReview: boolean;
}

export function createVersionSnapshot(input: CreateVersionInput): AISystemVersion {
  if (!input.allowUnpinnedModel && isUnpinnedModelId(input.modelId)) {
    throw new Error(
      `Model ID '${input.modelId}' appears unpinned (floating alias). ` +
        "Pin an explicit version/snapshot ID for Art. 11 & Art. 12 traceability, " +
        "or pass allowUnpinnedModel: true for non-production experiments.",
    );
  }

  const promptHash = hashPrompt(input.systemPrompt);
  const parameters = { ...(input.parameters ?? {}) };
  const datasetRefs = [...(input.datasetRefs ?? [])];
  const evalMetrics = { ...(input.evalMetrics ?? {}) };

  const corePayload = {
    system_id: input.systemId,
    release_version: input.releaseVersion,
    model_id: input.modelId,
    model_provider: input.modelProvider,
    prompt_hash: promptHash,
    parameters,
    dataset_refs: datasetRefs,
  };

  const fingerprint = createHash("sha256")
    .update(canonicalJson(corePayload), "utf8")
    .digest("hex");

  return Object.freeze({
    system_id: input.systemId,
    release_version: input.releaseVersion,
    model_id: input.modelId,
    model_provider: input.modelProvider,
    prompt_hash: promptHash,
    parameters,
    dataset_refs: datasetRefs,
    eval_metrics: evalMetrics,
    git_commit: input.gitCommit ?? null,
    created_at_utc: new Date().toISOString(),
    fingerprint,
  });
}

export function diffVersions(oldVer: AISystemVersion, newVer: AISystemVersion): VersionDiff {
  const trackedFields = [
    "model_id",
    "model_provider",
    "prompt_hash",
    "parameters",
    "dataset_refs",
  ] as const;

  const changedFields: string[] = [];
  const details: Record<string, { old: unknown; new: unknown }> = {};

  for (const field of trackedFields) {
    if (canonicalJson(oldVer[field]) !== canonicalJson(newVer[field])) {
      changedFields.push(field);
      details[field] = { old: oldVer[field], new: newVer[field] };
    }
  }

  const substantialTriggers = new Set(["model_id", "model_provider", "prompt_hash", "dataset_refs"]);
  const requiresSubstantialModificationReview = changedFields.some((f) => substantialTriggers.has(f));

  return {
    changedFields,
    details,
    requiresSubstantialModificationReview,
  };
}
