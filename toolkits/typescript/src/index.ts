export {
  AuditLogger,
  GENESIS_HASH,
  InMemoryAuditSink,
  JsonlFileSink,
  MIN_STATUTORY_RETENTION_DAYS,
  SCHEMA_VERSION,
  canDeleteLog,
  canonicalJson,
  redactPii,
  sha256Canonical,
  verifyChain,
} from "./logging.ts";
export type {
  AuditLoggerOptions,
  AuditRecord,
  AuditSink,
  ChainVerificationResult,
  LogEventInput,
  PiiPattern,
} from "./logging.ts";

export {
  VersionRegistry,
  createVersionSnapshot,
  detectGitCommit,
  diffVersions,
  hashPrompt,
  isUnpinnedModelId,
} from "./versioning.ts";
export type {
  AISystemVersion,
  CreateVersionInput,
  DatasetRef,
  VersionDiff,
} from "./versioning.ts";

export {
  buildDisclosureHeaders,
  buildInteractionDisclosure,
  createExpressTransparencyMiddleware,
  renderHtmlDisclosureBanner,
  requiresPublicInterestDisclosure,
  tagSyntheticContent,
  verifyContentProvenance,
  withTransparencyHeaders,
} from "./transparency.ts";
export type {
  ContentProvenance,
  ContentType,
  DisclosureHeaderOptions,
  InteractionDisclosure,
  ManipulationType,
  TagSyntheticContentOptions,
} from "./transparency.ts";

export {
  HumanOversightGate,
  InMemoryDecisionStore,
  InMemoryKillSwitchStore,
  JsonFileDecisionStore,
  JsonFileKillSwitchStore,
} from "./oversight.ts";
export type {
  DecisionStatus,
  DecisionStore,
  EvaluateInput,
  HumanActionType,
  HumanReviewAction,
  KillSwitchStore,
  OversightDecision,
  OversightPolicy,
  RecordHumanDecisionInput,
  ReverseDecisionInput,
} from "./oversight.ts";

export { SeriousIncidentTracker, calculateReportingDeadline } from "./incidents.ts";
export type {
  IncidentCategory,
  RecordIncidentInput,
  SeriousIncident,
} from "./incidents.ts";

export { evaluateReleaseGate } from "./evals.ts";
export type { EvalCheckResult, EvalGateResult, EvalThreshold } from "./evals.ts";

export { EuAiActSpanProcessor, OpenFeatureKillSwitchStore } from "./adapters.ts";
export type {
  EuAiActSpanProcessorOptions,
  OTelLikeSpan,
  OpenFeatureKillSwitchOptions,
  OpenFeatureSyncLikeClient,
} from "./adapters.ts";
