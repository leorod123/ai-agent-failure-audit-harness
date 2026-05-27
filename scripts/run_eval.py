from __future__ import annotations

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from ai_agent_failure_audit_harness.evals import (
    compute_metrics,
    format_metrics,
    load_eval_cases,
    run_eval_cases,
)


def main() -> None:
    cases_path = REPO_ROOT / "examples" / "eval_cases.jsonl"
    cases = load_eval_cases(cases_path)
    results = run_eval_cases(cases)
    metrics = compute_metrics(results)
    print(format_metrics(metrics))


if __name__ == "__main__":
    main()
