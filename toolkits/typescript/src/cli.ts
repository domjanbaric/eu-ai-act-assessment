#!/usr/bin/env node
/**
 * Zero-dependency CLI for CI/CD checks: verify Art. 12 logs, model pins, and Art. 15 eval gates.
 */
import { readFileSync } from "node:fs";
import { evaluateReleaseGate } from "./evals.ts";
import type { EvalThreshold } from "./evals.ts";
import { GENESIS_HASH, verifyChain } from "./logging.ts";
import { isUnpinnedModelId } from "./versioning.ts";

export function runCli(argv: readonly string[]): number {
  const [command, ...rest] = argv;

  if (command === "verify-log" && rest[0]) {
    const initialIdx = rest.indexOf("--initial-prev-hash");
    const initialPrevHash = initialIdx >= 0 ? rest[initialIdx + 1] : GENESIS_HASH;
    const res = verifyChain(rest[0], { initialPrevHash });
    if (res.valid) {
      console.log(`OK: Verified ${res.count} audit records (tail=${res.lastHash}).`);
      return 0;
    }
    console.error(`FAIL: ${res.reason} (record index ${res.errorIndex})`);
    return 1;
  }

  if (command === "check-model" && rest[0]) {
    const strict = rest.includes("--strict");
    if (isUnpinnedModelId(rest[0], { strict })) {
      console.error(`FAIL: Model ID '${rest[0]}' is unpinned.`);
      return 1;
    }
    console.log(`OK: Model ID '${rest[0]}' is pinned.`);
    return 0;
  }

  if (command === "check-evals" && rest[0] && rest[1]) {
    const metrics = JSON.parse(readFileSync(rest[0], "utf8")) as Record<string, number>;
    const rawThresholds = JSON.parse(readFileSync(rest[1], "utf8")) as Array<
      EvalThreshold & { min_value?: number; max_value?: number }
    >;
    const thresholds: EvalThreshold[] = rawThresholds.map((t) => ({
      metric: t.metric,
      minValue: t.minValue ?? t.min_value,
      maxValue: t.maxValue ?? t.max_value,
      article: t.article,
    }));
    const gate = evaluateReleaseGate(metrics, thresholds);
    if (gate.passed) {
      console.log(`OK: Passed all ${gate.checks.length} Art. 15 evaluation gates.`);
      return 0;
    }
    for (const fail of gate.failures) {
      console.error(`FAIL [${fail.article}] ${fail.metric}: ${fail.reason}`);
    }
    return 1;
  }

  console.error(
    "Usage:\n" +
      "  verify-log <logPath> [--initial-prev-hash <hash>]\n" +
      "  check-model <modelId> [--strict]\n" +
      "  check-evals <metrics.json> <thresholds.json>",
  );
  return 2;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  process.exitCode = runCli(process.argv.slice(2));
}
