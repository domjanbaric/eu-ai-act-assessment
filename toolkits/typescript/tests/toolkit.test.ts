import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, it } from "node:test";

import {
  AuditLogger,
  HumanOversightGate,
  buildDisclosureHeaders,
  buildInteractionDisclosure,
  createVersionSnapshot,
  diffVersions,
  isUnpinnedModelId,
  redactPii,
  requiresPublicInterestDisclosure,
  tagSyntheticContent,
  verifyChain,
  verifyContentProvenance,
} from "../src/index.ts";

describe("EU AI Act TypeScript Toolkit", () => {
  it("logs hash-chained events, redacts PII previews, and catches tampering", () => {
    const dir = mkdtempSync(join(tmpdir(), "eu-ai-act-log-"));
    try {
      const logPath = join(dir, "audit.jsonl");
      const logger = new AuditLogger({
        logPath,
        systemId: "credit-scorer",
        includeRedactedPreviews: true,
      });

      const r1 = logger.logInference({
        versionFingerprint: "fp-1",
        inputData: "Applicant email alice@example.com phone +49 151 2345 6789",
        outputData: { approved: true },
        latencyMs: 38.2,
        confidence: 0.92,
        actorId: "user-1",
      });

      const r2 = logger.logInference({
        versionFingerprint: "fp-1",
        inputData: "Applicant 2",
        outputData: { approved: false },
      });

      assert.equal(r2.prev_hash, r1.record_hash);
      assert.match(r1.input_preview ?? "", /\[REDACTED_EMAIL\]/);
      assert.match(r1.input_preview ?? "", /\[REDACTED_PHONE\]/);
      assert.equal((r1.input_preview ?? "").includes("alice@example.com"), false);

      const ok = verifyChain(logPath);
      assert.equal(ok.valid, true);
      assert.equal(ok.count, 2);

      // Tamper with first record and confirm verification fails
      const lines = readFileSync(logPath, "utf8").trim().split("\n");
      const first = JSON.parse(lines[0]) as Record<string, unknown>;
      first.confidence = 0.99;
      lines[0] = JSON.stringify(first);
      writeFileSync(logPath, `${lines.join("\n")}\n`, "utf8");

      const tampered = verifyChain(logPath);
      assert.equal(tampered.valid, false);
      assert.equal(tampered.errorIndex, 0);

      assert.match(redactPii("IBAN DE89370400440532013000"), /\[REDACTED_IBAN\]/);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });

  it("enforces pinned model IDs and detects substantial modification triggers", () => {
    assert.equal(isUnpinnedModelId("gpt-4o-latest"), true);
    assert.equal(isUnpinnedModelId("gpt-4o-2024-11-20"), false);

    assert.throws(() =>
      createVersionSnapshot({
        systemId: "hr-screener",
        releaseVersion: "1.0.0",
        modelId: "claude-sonnet-latest",
        modelProvider: "anthropic",
        systemPrompt: "Evaluate candidate fairly.",
      }),
    );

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

    assert.notEqual(v1.fingerprint, v2.fingerprint);
    const diff = diffVersions(v1, v2);
    assert.deepEqual(diff.changedFields, ["prompt_hash"]);
    assert.equal(diff.requiresSubstantialModificationReview, true);
  });

  it("builds Art. 50 disclosures and verifies signed synthetic content provenance", () => {
    const disclosure = buildInteractionDisclosure("support-bot", { systemName: "Acme Bot" });
    assert.equal(disclosure.article, "50(1)");
    assert.match(disclosure.notice, /Acme Bot/);

    const headers = buildDisclosureHeaders("support-bot", { versionFingerprint: "fp-xyz" });
    assert.equal(headers["X-AI-Generated"], "true");
    assert.equal(headers["X-AI-Version-Fingerprint"], "fp-xyz");

    assert.equal(requiresPublicInterestDisclosure({ humanReviewed: false }), true);
    assert.equal(requiresPublicInterestDisclosure({ humanReviewed: true, editorialOwner: "" }), true);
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
    assert.equal(verifyContentProvenance("Synthetic article body", prov, "wrong-secret"), false);
  });

  it("enforces Art. 14 thresholds, dual verification, overrides, and kill switch", () => {
    const dir = mkdtempSync(join(tmpdir(), "eu-ai-act-oversight-"));
    try {
      const logPath = join(dir, "oversight.jsonl");
      const auditLogger = new AuditLogger({ logPath, systemId: "biometric-gate" });
      const gate = new HumanOversightGate({
        policy: { minAutoApproveConfidence: 0.9, requiredReviewers: 2 },
        auditLogger,
        versionFingerprint: "fp-bio-1",
      });

      const auto = gate.evaluate({ inputData: "case-1", aiOutput: "match", confidence: 0.95 });
      assert.equal(auto.status, "AUTO_APPROVED");

      const low = gate.evaluate({ inputData: "case-2", aiOutput: "match", confidence: 0.6 });
      assert.equal(low.status, "PENDING_HUMAN_REVIEW");

      gate.recordHumanDecision({ decisionId: low.decision_id, reviewerId: "rev-1", action: "approve" });
      assert.equal(low.status, "PENDING_HUMAN_REVIEW");

      assert.throws(() =>
        gate.recordHumanDecision({ decisionId: low.decision_id, reviewerId: "rev-1", action: "approve" }),
      );

      gate.recordHumanDecision({ decisionId: low.decision_id, reviewerId: "rev-2", action: "approve" });
      assert.equal(low.status, "HUMAN_APPROVED");

      const overridden = gate.evaluate({ inputData: "case-3", aiOutput: "deny", confidence: 0.4 });
      gate.recordHumanDecision({
        decisionId: overridden.decision_id,
        reviewerId: "rev-1",
        action: "override",
        rationale: "Manual verification passed",
        overrideOutput: "approve",
      });
      assert.equal(overridden.status, "HUMAN_OVERRIDDEN");
      assert.equal(overridden.final_output, "approve");

      gate.activateKillSwitch("ops-admin", "Drift spike detected");
      const blocked = gate.evaluate({ inputData: "case-4", aiOutput: "approve", confidence: 0.99 });
      assert.equal(blocked.status, "BLOCKED_KILL_SWITCH");
      assert.equal(blocked.final_output, null);

      const chain = verifyChain(logPath);
      assert.equal(chain.valid, true);
      assert.ok(chain.count >= 7);
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });
});
