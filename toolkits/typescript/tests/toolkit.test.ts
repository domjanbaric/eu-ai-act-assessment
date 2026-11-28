import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath } from "node:url";

import {
  AuditLogger,
  HumanOversightGate,
  InMemoryAuditSink,
  JsonFileDecisionStore,
  JsonFileKillSwitchStore,
  SeriousIncidentTracker,
  VersionRegistry,
  buildDisclosureHeaders,
  buildInteractionDisclosure,
  canDeleteLog,
  createExpressTransparencyMiddleware,
  createVersionSnapshot,
  diffVersions,
  evaluateReleaseGate,
  isUnpinnedModelId,
  redactPii,
  renderHtmlDisclosureBanner,
  requiresPublicInterestDisclosure,
  tagSyntheticContent,
  verifyChain,
  verifyContentProvenance,
  withTransparencyHeaders,
} from "../src/index.ts";
import { runCli } from "../src/cli.ts";

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");

describe("EU AI Act TypeScript Toolkit", () => {
  it("logs hash-chained events, enforces retention/rotation, redacts PII accurately, and catches tampering", () => {
    const dir = mkdtempSync(join(tmpdir(), "eu-ai-act-log-"));
    try {
      const log1 = join(dir, "audit-seg1.jsonl");
      const log2 = join(dir, "audit-seg2.jsonl");

      assert.throws(() => new AuditLogger({ logPath: log1, systemId: "credit-scorer", retentionDays: 30 }));

      const logger1 = new AuditLogger({
        logPath: log1,
        systemId: "credit-scorer",
        includeRedactedPreviews: true,
      });

      const r1 = logger1.logInference({
        versionFingerprint: "fp-1",
        inputData:
          "Email alice@example.com phone +49 151 2345 6789 card 4532 0151 1283 0366 order 2026112801",
        outputData: { approved: true },
        latencyMs: 42,
        confidence: 0.92,
        actorId: "user-1",
      });

      const r2 = logger1.logInference({
        versionFingerprint: "fp-1",
        inputData: "Applicant 2",
        outputData: { approved: false },
      });

      assert.equal(r2.prev_hash, r1.record_hash);
      assert.match(r1.input_preview ?? "", /\[REDACTED_EMAIL\]/);
      assert.match(r1.input_preview ?? "", /\[REDACTED_PHONE\]/);
      assert.match(r1.input_preview ?? "", /\[REDACTED_CARD\]/);
      assert.equal((r1.input_preview ?? "").includes("0366"), false);
      assert.equal((r1.input_preview ?? "").includes("2026112801"), true);

      const ok1 = verifyChain(log1);
      assert.equal(ok1.valid, true);
      assert.equal(ok1.count, 2);

      // Art. 19 retention guard
      assert.equal(canDeleteLog(log1).allowed, false);
      assert.equal(
        canDeleteLog(log1, { nowUtc: new Date(Date.now() + 181 * 86_400_000) }).allowed,
        true,
      );

      // Rotated segment links cryptographically to segment 1
      const logger2 = logger1.rotateSegment(log2);
      const r3 = logger2.logInference({
        versionFingerprint: "fp-1",
        inputData: "seg2",
        outputData: "ok",
      });
      assert.equal(r3.prev_hash, ok1.lastHash);
      assert.equal(verifyChain(log2, { initialPrevHash: ok1.lastHash ?? "" }).valid, true);

      // Tamper detection
      const lines = readFileSync(log1, "utf8").trim().split("\n");
      const first = JSON.parse(lines[0]) as Record<string, unknown>;
      first.confidence = 0.99;
      lines[0] = JSON.stringify(first);
      writeFileSync(log1, `${lines.join("\n")}\n`, "utf8");

      const tampered = verifyChain(log1);
      assert.equal(tampered.valid, false);
      assert.equal(tampered.errorIndex, 0);

      assert.match(redactPii("IBAN DE89370400440532013000 IP 10.0.0.1"), /\[REDACTED_IBAN\]/);
      assert.match(redactPii("IP 10.0.0.1"), /\[REDACTED_IP\]/);

      const sink = new InMemoryAuditSink();
      const memLogger = new AuditLogger({ sink, systemId: "mem-sys" });
      memLogger.logInference({ versionFingerprint: "fp", inputData: "a", outputData: "b" });
      assert.equal(sink.records.length, 1);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it("writes a hash chain verifiable by Python CLI (cross-language compatibility)", () => {
    const dir = mkdtempSync(join(tmpdir(), "eu-ai-act-cross-"));
    try {
      const logPath = join(dir, "ts_written.jsonl");
      const logger = new AuditLogger({ logPath, systemId: "cross-lang" });
      logger.logInference({
        versionFingerprint: "fp-ts",
        inputData: { z: 1, a: [10, 20.5] },
        outputData: { ok: true },
        latencyMs: 42,
        confidence: 0.95,
      });

      const py = spawnSync(
        "python3",
        ["-m", "eu_ai_act_kit", "verify-log", logPath],
        {
          env: { ...process.env, PYTHONPATH: join(REPO_ROOT, "toolkits/python") },
          encoding: "utf8",
        },
      );
      assert.equal(py.status, 0, `Python verifier failed: ${py.stderr}`);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it("enforces pinned models, persists VersionRegistry, and exports Annex IV §6 changelog", () => {
    assert.equal(isUnpinnedModelId("gpt-4o-latest"), true);
    assert.equal(isUnpinnedModelId("gpt-4o", { strict: true }), true);
    assert.equal(isUnpinnedModelId("gpt-4o-2024-11-20", { strict: true }), false);

    assert.throws(() =>
      createVersionSnapshot({
        systemId: "hr-screener",
        releaseVersion: "1.0.0",
        modelId: "claude-sonnet-latest",
        modelProvider: "anthropic",
        systemPrompt: "Evaluate candidate fairly.",
      }),
    );

    const dir = mkdtempSync(join(tmpdir(), "eu-ai-act-ver-"));
    try {
      const regPath = join(dir, "versions.json");
      const reg = new VersionRegistry(regPath);
      const v1 = createVersionSnapshot({
        systemId: "hr-screener",
        releaseVersion: "1.0.0",
        modelId: "claude-3-7-sonnet-20250219",
        modelProvider: "anthropic",
        systemPrompt: "Evaluate candidate fairly.",
        parameters: { temperature: 0.1 },
        datasetRefs: [{ name: "eval-hr", version: "v1", sha256: "abc123" }],
      });
      const v2 = createVersionSnapshot({
        systemId: "hr-screener",
        releaseVersion: "1.1.0",
        modelId: "claude-3-7-sonnet-20250219",
        modelProvider: "anthropic",
        systemPrompt: "Evaluate candidate using updated rubric.",
        parameters: { temperature: 0.1 },
        datasetRefs: [{ name: "eval-hr", version: "v1", sha256: "abc123" }],
      });
      reg.register(v1);
      reg.register(v2);

      const reloaded = new VersionRegistry(regPath);
      assert.equal(reloaded.latest("hr-screener")?.fingerprint, v2.fingerprint);
      const changelog = reloaded.exportAnnexIvChangelog("hr-screener");
      assert.match(changelog, /Annex IV §6/);
      assert.match(changelog, /REQUIRED/);

      const diff = diffVersions(v1, v2);
      assert.deepEqual(diff.changedFields, ["prompt_hash"]);
      assert.equal(diff.requiresSubstantialModificationReview, true);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it("supports EU locales, HTML banners, Express/Fetch middleware, and signed provenance", () => {
    const de = buildInteractionDisclosure("support-bot", { systemName: "Acme", locale: "de-DE" });
    assert.equal(de.locale, "de");
    assert.match(de.notice, /KI-System/);

    const banner = renderHtmlDisclosureBanner("bot<1>", { systemName: "Acme & Co", locale: "fr" });
    assert.match(banner, /role="note"/);
    assert.match(banner, /Acme &amp; Co/);
    assert.equal(banner.includes("<1>"), false);

    const headers = buildDisclosureHeaders("support-bot", { versionFingerprint: "fp-xyz" });
    assert.equal(headers["X-AI-Generated"], "true");

    // Fetch Response wrapper
    const res = withTransparencyHeaders(new Response("hello"), "support-bot", {
      versionFingerprint: "fp-xyz",
    });
    assert.equal(res.headers.get("X-AI-Generated"), "true");

    // Express middleware
    const mw = createExpressTransparencyMiddleware("support-bot", { pathPrefixes: ["/api/"] });
    const captured: Record<string, string> = {};
    let nextCalled = false;
    mw(
      { path: "/api/chat" },
      { setHeader: (k, v) => (captured[k] = v) },
      () => {
        nextCalled = true;
      },
    );
    assert.equal(nextCalled, true);
    assert.equal(captured["X-AI-Generated"], "true");

    assert.equal(requiresPublicInterestDisclosure({ humanReviewed: false }), true);
    assert.equal(
      requiresPublicInterestDisclosure({ humanReviewed: true, editorialOwner: "News Desk GmbH" }),
      false,
    );

    const prov = tagSyntheticContent("Synthetic article body", {
      contentType: "text",
      systemId: "news-gen",
      modelId: "model-2026-01",
      signingSecret: "top-secret",
    });
    assert.equal(verifyContentProvenance("Synthetic article body", prov, "top-secret"), true);
    assert.equal(verifyContentProvenance("Tampered article body", prov, "top-secret"), false);
  });

  it("enforces Art. 14 persistent stores, terminal state lock, post-hoc reversal, and shared kill switch", () => {
    const dir = mkdtempSync(join(tmpdir(), "eu-ai-act-oversight-"));
    try {
      const logPath = join(dir, "oversight.jsonl");
      const decisionsPath = join(dir, "decisions.json");
      const ksPath = join(dir, "kill_switch.json");
      const auditLogger = new AuditLogger({ logPath, systemId: "biometric-gate" });

      const gateA = new HumanOversightGate({
        policy: { minAutoApproveConfidence: 0.9, requiredReviewers: 2 },
        auditLogger,
        versionFingerprint: "fp-bio-1",
        decisionStore: new JsonFileDecisionStore(decisionsPath),
        killSwitchStore: new JsonFileKillSwitchStore(ksPath),
      });
      const gateB = new HumanOversightGate({
        policy: { minAutoApproveConfidence: 0.9, requiredReviewers: 2 },
        auditLogger,
        versionFingerprint: "fp-bio-1",
        decisionStore: new JsonFileDecisionStore(decisionsPath),
        killSwitchStore: new JsonFileKillSwitchStore(ksPath),
      });

      const auto = gateA.evaluate({ inputData: "case-1", aiOutput: "match", confidence: 0.95 });
      assert.equal(auto.status, "AUTO_APPROVED");
      const rev = gateB.reverseDecision({
        decisionId: auto.decision_id,
        reviewerId: "supervisor-1",
        rationale: "False positive identified in QA",
        replacementOutput: "no_match",
      });
      assert.equal(rev.status, "HUMAN_REVERSED");
      assert.equal(rev.final_output, "no_match");

      const low = gateA.evaluate({ inputData: "case-2", aiOutput: "match", confidence: 0.6 });
      gateA.recordHumanDecision({ decisionId: low.decision_id, reviewerId: "rev-1", action: "approve" });
      const finalized = gateB.recordHumanDecision({
        decisionId: low.decision_id,
        reviewerId: "rev-2",
        action: "approve",
      });
      assert.equal(finalized.status, "HUMAN_APPROVED");

      // Terminal decision cannot be mutated via recordHumanDecision
      assert.throws(() =>
        gateB.recordHumanDecision({
          decisionId: low.decision_id,
          reviewerId: "rev-3",
          action: "reject",
          rationale: "Too late",
        }),
      );

      // Shared kill switch activated on A blocks B
      gateA.activateKillSwitch("ops-admin", "Drift spike detected");
      const blocked = gateB.evaluate({ inputData: "case-3", aiOutput: "approve", confidence: 0.99 });
      assert.equal(blocked.status, "BLOCKED_KILL_SWITCH");

      assert.equal(verifyChain(logPath).valid, true);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it("tracks Art. 73 incident deadlines, Art. 15 eval gates, and CLI commands", () => {
    const dir = mkdtempSync(join(tmpdir(), "eu-ai-act-inc-"));
    try {
      const logPath = join(dir, "audit.jsonl");
      const logger = new AuditLogger({ logPath, systemId: "med-triage" });
      const tracker = new SeriousIncidentTracker({
        storePath: join(dir, "incidents.json"),
        auditLogger: logger,
      });

      const detected = new Date("2026-11-01T12:00:00.000Z");
      const inc = tracker.recordIncident({
        systemId: "med-triage",
        versionFingerprint: "fp-1",
        category: "widespread_or_critical_infrastructure",
        title: "Critical infra disruption",
        description: "Automated outage",
        reportedBy: "oncall",
        detectedAtUtc: detected,
      });
      assert.equal(inc.statutory_days, 2);
      assert.equal(inc.legal_basis, "Art. 73(4)");
      assert.equal(
        tracker.overdueIncidents(new Date("2026-11-04T12:00:00.000Z")).length,
        1,
      );
      assert.match(tracker.renderAuthorityNotification(inc), /Art\. 73\(4\)/);

      const gateOk = evaluateReleaseGate(
        { accuracy: 0.93, subgroup_disparity: 0.03 },
        [
          { metric: "accuracy", minValue: 0.9 },
          { metric: "subgroup_disparity", maxValue: 0.05 },
        ],
      );
      assert.equal(gateOk.passed, true);

      const gateFail = evaluateReleaseGate(
        { accuracy: 0.8 },
        [
          { metric: "accuracy", minValue: 0.9 },
          { metric: "subgroup_disparity", maxValue: 0.05 },
        ],
      );
      assert.equal(gateFail.passed, false);
      assert.equal(gateFail.failures.length, 2);

      // CLI checks
      assert.equal(runCli(["verify-log", logPath]), 0);
      assert.equal(runCli(["check-model", "gpt-4o-2024-11-20", "--strict"]), 0);
      assert.equal(runCli(["check-model", "gpt-4o-latest"]), 1);

      const metricsFile = join(dir, "metrics.json");
      const thresholdsFile = join(dir, "thresholds.json");
      writeFileSync(metricsFile, JSON.stringify({ accuracy: 0.95 }), "utf8");
      writeFileSync(thresholdsFile, JSON.stringify([{ metric: "accuracy", min_value: 0.9 }]), "utf8");
      assert.equal(runCli(["check-evals", metricsFile, thresholdsFile]), 0);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it("integrates with OpenTelemetry GenAI spans and OpenFeature fail-closed kill switches", async () => {
    const { EuAiActSpanProcessor } = await import(
      "../../../integrations/opentelemetry-genai/ts_processor.ts"
    );
    const { OpenFeatureKillSwitchStore } = await import(
      "../../../integrations/openfeature-hitl/ts_adapter.ts"
    );

    const attrs: Record<string, unknown> = {
      "gen_ai.request.model": "gpt-4o-2024-11-20",
      "gen_ai.prompt": "Sensitive prompt",
      "gen_ai.completion": "Response text",
    };
    const fakeSpan = {
      name: "gen_ai.chat",
      attributes: attrs,
      setAttribute(k: string, v: string | number | boolean) {
        attrs[k] = v;
      },
    };

    const sink = new InMemoryAuditSink();
    const auditLogger = new AuditLogger({ sink, systemId: "otel-ts" });
    const processor = new EuAiActSpanProcessor({
      systemId: "otel-ts",
      versionFingerprint: "fp-otel-ts",
      auditLogger,
    });
    processor.onStart(fakeSpan);
    processor.onEnd(fakeSpan);

    assert.equal(attrs["eu_ai_act.system_id"], "otel-ts");
    assert.equal(attrs["gen_ai.prompt"], "[REDACTED_HASH_RECORDED]");
    assert.equal(typeof attrs["eu_ai_act.input_sha256"], "string");
    assert.equal(sink.records.length, 1);

    const ksOk = new OpenFeatureKillSwitchStore({
      client: { getBooleanValue: () => false },
      flagKey: "ai.ks",
    });
    const gateOk = new HumanOversightGate({ killSwitchStore: ksOk });
    assert.equal(gateOk.killSwitchActive, false);

    const ksFailClosed = new OpenFeatureKillSwitchStore({
      client: {
        getBooleanValue: () => {
          throw new Error("Flag provider offline");
        },
      },
      flagKey: "ai.ks",
      failClosed: true,
    });
    const gateFc = new HumanOversightGate({ killSwitchStore: ksFailClosed });
    const blocked = gateFc.evaluate({ inputData: "x", aiOutput: "y", confidence: 0.99 });
    assert.equal(blocked.status, "BLOCKED_KILL_SWITCH");
  });
});
