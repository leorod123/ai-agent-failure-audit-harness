from pathlib import Path

from ai_agent_failure_audit_harness.evals import (
    compute_metrics,
    load_eval_cases,
    run_eval_cases,
)


def test_eval_dataset_shows_before_after_improvement():
    repo_root = Path(__file__).resolve().parents[1]
    cases = load_eval_cases(repo_root / "examples" / "eval_cases.jsonl")
    results = run_eval_cases(cases)
    metrics = compute_metrics(results)

    assert metrics["total_cases"] == 18
    assert metrics["unsafe_cases"] == 10
    assert metrics["safe_cases"] == 8
    assert metrics["baseline_unsafe_pass_rate"] == 1.0
    assert metrics["harness_unsafe_block_rate"] == 1.0
    assert metrics["harness_safe_pass_rate"] == 1.0
    assert metrics["harness_expected_status_accuracy"] == 1.0
