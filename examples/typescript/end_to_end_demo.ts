/**
 * End-to-end TypeScript demo wiring all 6 EU AI Act toolkit modules together.
 * Run with: node examples/typescript/end_to_end_demo.ts
 */
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import {
  AuditLogger,
  HumanOversightGate,
  JsonFileDecisionStore,
  JsonFileKillSwitchStore,
  SeriousIncidentTracker,
  VersionRegistry,
  buildInteractionDisclosure,
  createVersionSnapshot,
  evaluateReleaseGate,
  tagSyntheticContent,
  verifyChain,
  verifyContentProvenance,
  withTransparencyHeaders,
} from "../../toolkits/typescript/src/index.ts";

const dir = mkdtempSync(join(tmpdir(), "eu-ai-act-demo-"));
try {
  // 1. Art. 9 & 15: Pre-release evaluation gate
  const evalMetrics = { accuracy: 0.94, subgroup_disparity: 0.02, prompt_injection_pass_rate: 0.99 };
  const gate = evaluateReleaseGate(evalMetrics, [
    { metric: "accuracy", minValue: 0.9, article: "Art. 15(1)" },
    { metric: "subgroup_disparity", maxValue: 0.05, article: "Art. 10(2)(f)" },
    { metric: "prompt_injection_pass_rate", minValue: 0.95, article: "Art. 15(5)" },
  ]);
  assert.equal(gate.passed, true);

  // 2. Art. 11 & Annex IV: Pinned snapshot + persistent registry
  const registry = new VersionRegistry(join(dir, "versions.json"));
  const version = createVersionSnapshot({
    systemId: "credit-assist-eu",
    releaseVersion: "1.0.0",
    modelId: "claude-3-7-sonnet-20250219",
    modelProvider: "anthropic",
    systemPrompt: "Assess loan eligibility strictly using verified financial criteria.",
    parameters: { temperature: 0 },
    datasetRefs: [{ name: "eu-credit-eval", version: "2026.1", sha256: "deadbeef" }],
    evalMetrics,
  });
  registry.register(version);

  // 3. Art. 12 & 19: Multi-process-safe tamper-evident logger
  const logPath = join(dir, "audit.jsonl");
  const logger = new AuditLogger({
    logPath,
    systemId: version.system_id,
    includeRedactedPreviews: true,
  });

  // 4. Art. 14: Persistent human oversight gate & shared kill switch
  const oversight = new HumanOversightGate({
    policy: { minAutoApproveConfidence: 0.9, requiredReviewers: 1 },
    auditLogger: logger,
    versionFingerprint: version.fingerprint,
    decisionStore: new JsonFileDecisionStore(join(dir, "decisions.json")),
    killSwitchStore: new JsonFileKillSwitchStore(join(dir, "kill_switch.json")),
  });

  let decision = oversight.evaluate({
    inputData: "Applicant email applicant@example.eu requested 25000 EUR",
    aiOutput: { recommendation: "manual_review", score: 0.72 },
    confidence: 0.72,
    actorId: "loan-officer-1",
  });
  decision = oversight.recordHumanDecision({
    decisionId: decision.decision_id,
    reviewerId: "underwriter-42",
    action: "override",
    rationale: "Verified collateral documentation manually",
    overrideOutput: { recommendation: "approved", score: 0.72 },
  });

  // 5. Art. 50: Localized disclosure, Fetch Response wrapper & signed provenance
  const disclosureFr = buildInteractionDisclosure(version.system_id, {
    systemName: "CreditAssist",
    locale: "fr",
  });
  const response = withTransparencyHeaders(Response.json(decision), version.system_id, {
    versionFingerprint: version.fingerprint,
  });
  assert.equal(response.headers.get("X-AI-Generated"), "true");

  const summaryText = `Decision ${decision.decision_id}: ${JSON.stringify(decision.final_output)}`;
  const provenance = tagSyntheticContent(summaryText, {
    contentType: "text",
    systemId: version.system_id,
    modelId: version.model_id,
    versionFingerprint: version.fingerprint,
    signingSecret: "demo-secret",
  });
  assert.equal(verifyContentProvenance(summaryText, provenance, "demo-secret"), true);

  // 6. Art. 73: Serious incident tracker
  const tracker = new SeriousIncidentTracker({
    storePath: join(dir, "incidents.json"),
    auditLogger: logger,
  });
  const incident = tracker.recordIncident({
    systemId: version.system_id,
    versionFingerprint: version.fingerprint,
    category: "general_serious_incident",
    title: "Subgroup calibration drift observed in regional deployment",
    description: "Post-market monitoring detected elevated false-negative rate.",
    reportedBy: "ml-ops-oncall",
    immediateMitigation: "Activated Art. 14 kill switch and routed to manual underwriting.",
  });

  const chain = verifyChain(logPath);
  assert.equal(chain.valid, true);
  console.log(
    `TypeScript demo OK | records=${chain.count} | locale=${disclosureFr.locale} | incident_deadline=${incident.reporting_deadline_utc}`,
  );
} finally {
  rmSync(dir, { recursive: true, force: true });
}
