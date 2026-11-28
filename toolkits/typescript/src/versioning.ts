/**
 * EU AI Act Art. 11, Art. 12 & Annex IV: Deterministic model, prompt & dataset versioning + registry.
 */
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { canonicalJson } from "./logging.ts";

const UNPINNED_PATTERNS: readonly RegExp[] = [
  /(?:^|[-_:/])latest$/i,
  /(?:^|[-_:/])current$/i,
  /(?:^|[-_:/])default$/i,
  /(?:^|[-_:/])auto$/i,
  /(?:^|[-_:/])edge$/i,
  /(?:^|[-_:/])nightly$/i,
  /(?:^|[-_:/])preview$/i,
];

const PINNED_SUFFIX_RE =
  /(?:20\d{2}[-_]?\d{2}[-_]?\d{2}|[-_:]v?\d+(?:\.\d+)*[-_]?\d{3}|@sha256:[0-9a-f]{8,}|[-_]00\d+)$/i;

export function hashPrompt(prompt: string | readonly string[]): string {
  const payload = typeof prompt === "string" ? prompt : canonicalJson(prompt);
  return createHash("sha256").update(payload, "utf8").digest("hex");
}

export function isUnpinnedModelId(modelId: string, options: { strict?: boolean } = {}): boolean {
  const cleaned = modelId.trim();
  if (!cleaned) return true;
  if (UNPINNED_PATTERNS.some((re) => re.test(cleaned))) return true;
  if (options.strict && !PINNED_SUFFIX_RE.test(cleaned)) return true;
  return false;
}

export function detectGitCommit(repoRoot = "."): string | null {
  for (const key of ["GIT_SHA", "GITHUB_SHA", "CI_COMMIT_SHA"]) {
    const val = process.env[key]?.trim();
    if (val) return val;
  }
  const headPath = join(repoRoot, ".git", "HEAD");
  if (!existsSync(headPath)) return null;
  const head = readFileSync(headPath, "utf8").trim();
  if (head.startsWith("ref: ")) {
    const refPath = join(repoRoot, ".git", head.slice(5).trim());
    return existsSync(refPath) ? readFileSync(refPath, "utf8").trim() : null;
  }
  return head || null;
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
  strictModelPinning?: boolean;
}

export interface VersionDiff {
  changedFields: readonly string[];
  details: Record<string, { old: unknown; new: unknown }>;
  requiresSubstantialModificationReview: boolean;
}

export function createVersionSnapshot(input: CreateVersionInput): AISystemVersion {
  if (
    !input.allowUnpinnedModel &&
    isUnpinnedModelId(input.modelId, { strict: input.strictModelPinning })
  ) {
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
    git_commit: input.gitCommit !== undefined ? input.gitCommit : detectGitCommit(),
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

export class VersionRegistry {
  readonly registryPath: string;
  private versions: AISystemVersion[];

  constructor(registryPath: string) {
    this.registryPath = registryPath;
    mkdirSync(dirname(this.registryPath), { recursive: true });
    this.versions = this.load();
  }

  private load(): AISystemVersion[] {
    if (!existsSync(this.registryPath)) return [];
    return JSON.parse(readFileSync(this.registryPath, "utf8")) as AISystemVersion[];
  }

  private save(): void {
    writeFileSync(this.registryPath, `${JSON.stringify(this.versions, null, 2)}\n`, "utf8");
  }

  register(snapshot: AISystemVersion): AISystemVersion {
    if (this.versions.some((v) => v.fingerprint === snapshot.fingerprint)) {
      return snapshot;
    }
    this.versions.push(snapshot);
    this.save();
    return snapshot;
  }

  get(fingerprint: string): AISystemVersion | undefined {
    return this.versions.find((v) => v.fingerprint === fingerprint);
  }

  listVersions(systemId?: string): AISystemVersion[] {
    if (!systemId) return [...this.versions];
    return this.versions.filter((v) => v.system_id === systemId);
  }

  latest(systemId: string): AISystemVersion | undefined {
    const matches = this.listVersions(systemId);
    return matches.length > 0 ? matches[matches.length - 1] : undefined;
  }

  exportAnnexIvChangelog(systemId: string): string {
    const list = this.listVersions(systemId);
    const lines = [
      `## Lifecycle Change Log — \`${systemId}\` (Annex IV §6)`,
      "",
      "| Date (UTC) | Release | Model ID | Fingerprint | Changed Fields | Substantial Mod Review (Art. 3(23)) |",
      "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ];
    let prev: AISystemVersion | null = null;
    for (const v of list) {
      let changedStr = "Initial release";
      let reviewStr = "Baseline";
      if (prev) {
        const d = diffVersions(prev, v);
        changedStr = d.changedFields.length > 0 ? d.changedFields.join(", ") : "Metadata only";
        reviewStr = d.requiresSubstantialModificationReview ? "REQUIRED" : "No";
      }
      lines.push(
        `| \`${v.created_at_utc}\` | \`${v.release_version}\` | \`${v.model_id}\` | \`${v.fingerprint.slice(0, 12)}\` | ${changedStr} | ${reviewStr} |`,
      );
      prev = v;
    }
    return `${lines.join("\n")}\n`;
  }
}
