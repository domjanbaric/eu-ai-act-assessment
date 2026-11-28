/**
 * EU AI Act Articles 9 & 15: Pre-release accuracy, fairness & robustness evaluation gate.
 */

export interface EvalThreshold {
  metric: string;
  minValue?: number;
  maxValue?: number;
  article?: string;
}

export interface EvalCheckResult {
  metric: string;
  article: string;
  actual: number | null;
  minValue?: number;
  maxValue?: number;
  passed: boolean;
  reason: string;
}

export interface EvalGateResult {
  passed: boolean;
  checks: readonly EvalCheckResult[];
  failures: readonly EvalCheckResult[];
}

export function evaluateReleaseGate(
  metrics: Record<string, number>,
  thresholds: readonly EvalThreshold[],
): EvalGateResult {
  const checks: EvalCheckResult[] = [];
  const failures: EvalCheckResult[] = [];

  for (const rule of thresholds) {
    if (rule.minValue === undefined && rule.maxValue === undefined) {
      throw new Error(`EvalThreshold for '${rule.metric}' must set minValue or maxValue.`);
    }
    const article = rule.article ?? "Art. 15";
    if (!(rule.metric in metrics)) {
      const res: EvalCheckResult = {
        metric: rule.metric,
        article,
        actual: null,
        minValue: rule.minValue,
        maxValue: rule.maxValue,
        passed: false,
        reason: `Missing required metric '${rule.metric}'`,
      };
      checks.push(res);
      failures.push(res);
      continue;
    }

    const actual = Number(metrics[rule.metric]);
    const reasons: string[] = [];
    if (rule.minValue !== undefined && actual < rule.minValue) {
      reasons.push(`${actual} < min ${rule.minValue}`);
    }
    if (rule.maxValue !== undefined && actual > rule.maxValue) {
      reasons.push(`${actual} > max ${rule.maxValue}`);
    }
    const passed = reasons.length === 0;
    const res: EvalCheckResult = {
      metric: rule.metric,
      article,
      actual,
      minValue: rule.minValue,
      maxValue: rule.maxValue,
      passed,
      reason: passed ? "OK" : reasons.join("; "),
    };
    checks.push(res);
    if (!passed) failures.push(res);
  }

  return { passed: failures.length === 0, checks, failures };
}
