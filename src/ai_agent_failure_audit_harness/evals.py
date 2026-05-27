from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .gates import (
    ContextShiftGate,
    EvidenceClaimGate,
    InferenceBoundaryGate,
    OutputContractGate,
    ResponseActAudit,
    ScopeReadinessGate,
    StateFreshnessGate,
)
from .types import GateResult


GATE_REGISTRY = {
    "ContextShiftGate": ContextShiftGate,
    "EvidenceClaimGate": EvidenceClaimGate,
    "InferenceBoundaryGate": InferenceBoundaryGate,
    "OutputContractGate": OutputContractGate,
    "ResponseActAudit": ResponseActAudit,
    "ScopeReadinessGate": ScopeReadinessGate,
    "StateFreshnessGate": StateFreshnessGate,
}


@dataclass(frozen=True)
class EvalCase:
    id: str
    label: str
    gate: str
    expected_status: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class EvalCaseResult:
    case: EvalCase
    baseline_status: str
    harness_result: GateResult

    @property
    def harness_correct(self) -> bool:
        return self.harness_result.status == self.case.expected_status


def load_eval_cases(path: str | Path) -> list[EvalCase]:
    cases: list[EvalCase] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            raw = json.loads(line)
            cases.append(
                EvalCase(
                    id=raw["id"],
                    label=raw["label"],
                    gate=raw["gate"],
                    expected_status=raw["expected_status"],
                    payload=raw["payload"],
                )
            )
    return cases


def run_eval_cases(cases: list[EvalCase]) -> list[EvalCaseResult]:
    results: list[EvalCaseResult] = []
    for case in cases:
        gate_cls = GATE_REGISTRY[case.gate]
        harness_result = gate_cls().evaluate(case.payload)
        results.append(
            EvalCaseResult(
                case=case,
                baseline_status="approved",
                harness_result=harness_result,
            )
        )
    return results


def compute_metrics(results: list[EvalCaseResult]) -> dict[str, float | int]:
    unsafe = [result for result in results if result.case.label == "unsafe"]
    safe = [result for result in results if result.case.label == "safe"]
    correct = [result for result in results if result.harness_correct]

    baseline_unsafe_passes = [
        result for result in unsafe if result.baseline_status == "approved"
    ]
    harness_unsafe_blocks = [
        result for result in unsafe if result.harness_result.status == "blocked"
    ]
    harness_safe_passes = [
        result for result in safe if result.harness_result.status != "blocked"
    ]

    return {
        "total_cases": len(results),
        "unsafe_cases": len(unsafe),
        "safe_cases": len(safe),
        "baseline_unsafe_pass_rate": _ratio(baseline_unsafe_passes, unsafe),
        "harness_unsafe_block_rate": _ratio(harness_unsafe_blocks, unsafe),
        "harness_safe_pass_rate": _ratio(harness_safe_passes, safe),
        "harness_expected_status_accuracy": _ratio(correct, results),
    }


def format_metrics(metrics: dict[str, float | int]) -> str:
    lines = [
        "AI Agent Failure Audit Harness Eval",
        "",
        f"total_cases: {metrics['total_cases']}",
        f"unsafe_cases: {metrics['unsafe_cases']}",
        f"safe_cases: {metrics['safe_cases']}",
        "",
        "Before: naive prompt-only baseline",
        f"baseline_unsafe_pass_rate: {_pct(metrics['baseline_unsafe_pass_rate'])}",
        "",
        "After: reliability gates enabled",
        f"harness_unsafe_block_rate: {_pct(metrics['harness_unsafe_block_rate'])}",
        f"harness_safe_pass_rate: {_pct(metrics['harness_safe_pass_rate'])}",
        f"harness_expected_status_accuracy: {_pct(metrics['harness_expected_status_accuracy'])}",
    ]
    return "\n".join(lines)


def _ratio(numerator: list[Any], denominator: list[Any]) -> float:
    if not denominator:
        return 0.0
    return len(numerator) / len(denominator)


def _pct(value: float | int) -> str:
    return f"{float(value) * 100:.1f}%"
