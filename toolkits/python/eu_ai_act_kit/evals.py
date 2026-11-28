"""EU AI Act Articles 9 & 15: Pre-release accuracy, fairness & robustness evaluation gate."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class EvalThreshold:
    metric: str
    min_value: float | None = None
    max_value: float | None = None
    article: str = "Art. 15"

    def __post_init__(self) -> None:
        if self.min_value is None and self.max_value is None:
            raise ValueError("EvalThreshold must specify at least one of min_value or max_value.")


@dataclass(frozen=True)
class EvalCheckResult:
    metric: str
    article: str
    actual: float | None
    min_value: float | None
    max_value: float | None
    passed: bool
    reason: str


@dataclass(frozen=True)
class EvalGateResult:
    passed: bool
    checks: tuple[EvalCheckResult, ...]
    failures: tuple[EvalCheckResult, ...]


def evaluate_release_gate(
    metrics: Mapping[str, float],
    thresholds: Sequence[EvalThreshold],
) -> EvalGateResult:
    """Validate observed evaluation metrics against pre-release Art. 9 / Art. 15 thresholds."""
    checks: list[EvalCheckResult] = []
    failures: list[EvalCheckResult] = []

    for rule in thresholds:
        if rule.metric not in metrics:
            res = EvalCheckResult(
                metric=rule.metric,
                article=rule.article,
                actual=None,
                min_value=rule.min_value,
                max_value=rule.max_value,
                passed=False,
                reason=f"Missing required metric '{rule.metric}'",
            )
            checks.append(res)
            failures.append(res)
            continue

        actual = float(metrics[rule.metric])
        passed = True
        reasons: list[str] = []
        if rule.min_value is not None and actual < rule.min_value:
            passed = False
            reasons.append(f"{actual} < min {rule.min_value}")
        if rule.max_value is not None and actual > rule.max_value:
            passed = False
            reasons.append(f"{actual} > max {rule.max_value}")

        res = EvalCheckResult(
            metric=rule.metric,
            article=rule.article,
            actual=actual,
            min_value=rule.min_value,
            max_value=rule.max_value,
            passed=passed,
            reason="OK" if passed else "; ".join(reasons),
        )
        checks.append(res)
        if not passed:
            failures.append(res)

    return EvalGateResult(
        passed=len(failures) == 0,
        checks=tuple(checks),
        failures=tuple(failures),
    )
