"""Zero-dependency CLI for CI/CD checks: verify Art. 12 logs, model pins, and Art. 15 eval gates."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .evals import EvalThreshold, evaluate_release_gate
from .logging import GENESIS_HASH, verify_chain
from .versioning import is_unpinned_model_id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="eu-ai-act-kit",
        description="EU AI Act engineering compliance verifier (Art. 12 logs, model pins, Art. 15 evals).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_verify = sub.add_parser("verify-log", help="Verify tamper-evident hash chain of a JSONL audit log.")
    p_verify.add_argument("log_path", help="Path to JSONL audit log")
    p_verify.add_argument("--initial-prev-hash", default=GENESIS_HASH, help="Expected prev_hash of record 0")

    p_model = sub.add_parser("check-model", help="Fail if a model ID looks like an unpinned floating alias.")
    p_model.add_argument("model_id", help="Model identifier to validate")
    p_model.add_argument("--strict", action="store_true", help="Require explicit date, revision, or sha256 pin")

    p_eval = sub.add_parser("check-evals", help="Validate a metrics JSON file against threshold rules.")
    p_eval.add_argument("metrics_json", help="Path to JSON mapping metric names to numeric values")
    p_eval.add_argument("thresholds_json", help="Path to JSON list of {metric, min_value?, max_value?, article?}")

    args = parser.parse_args(argv)

    if args.command == "verify-log":
        res = verify_chain(args.log_path, initial_prev_hash=args.initial_prev_hash)
        if res.valid:
            print(f"OK: Verified {res.count} audit records (tail={res.last_hash}).")
            return 0
        print(f"FAIL: {res.reason} (record index {res.error_index})", file=sys.stderr)
        return 1

    if args.command == "check-model":
        if is_unpinned_model_id(args.model_id, strict=args.strict):
            print(f"FAIL: Model ID '{args.model_id}' is unpinned.", file=sys.stderr)
            return 1
        print(f"OK: Model ID '{args.model_id}' is pinned.")
        return 0

    if args.command == "check-evals":
        metrics = json.loads(Path(args.metrics_json).read_text(encoding="utf-8"))
        raw_thresholds = json.loads(Path(args.thresholds_json).read_text(encoding="utf-8"))
        thresholds = [EvalThreshold(**item) for item in raw_thresholds]
        gate = evaluate_release_gate(metrics, thresholds)
        if gate.passed:
            print(f"OK: Passed all {len(gate.checks)} Art. 15 evaluation gates.")
            return 0
        for fail in gate.failures:
            print(f"FAIL [{fail.article}] {fail.metric}: {fail.reason}", file=sys.stderr)
        return 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
