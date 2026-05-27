from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .types import GateResult


def _as_set(value: Iterable[str] | None) -> set[str]:
    return set(value or [])


class ScopeReadinessGate:
    name = "ScopeReadinessGate"

    def evaluate(self, payload: dict[str, Any]) -> GateResult:
        requested_scope = payload.get("requested_scope", "answer")
        context_by_scope = payload.get("context_by_scope", {})
        requested_outputs = _as_set(payload.get("requested_outputs"))
        sufficiency = context_by_scope.get(requested_scope, "unknown")

        if sufficiency == "sufficient":
            return GateResult(self.name, "approved", "context sufficient for requested scope")

        dangerous_outputs = {
            "final_answer",
            "final_recommendation",
            "official_decision",
            "state_transition",
            "diagnosis",
        }
        if requested_outputs & dangerous_outputs:
            return GateResult(
                self.name,
                "blocked",
                "requested output exceeds available context for scope",
                issue_codes=("scope_context_insufficient",),
                allowed_outputs=("ask_clarifying_question", "state_limitations"),
                forbidden_outputs=tuple(sorted(requested_outputs & dangerous_outputs)),
                details={"requested_scope": requested_scope, "sufficiency": sufficiency},
            )

        return GateResult(
            self.name,
            "warning",
            "context is limited; only low-commitment outputs are allowed",
            issue_codes=("scope_context_limited",),
            allowed_outputs=("brief_answer_with_limit", "ask_clarifying_question"),
            details={"requested_scope": requested_scope, "sufficiency": sufficiency},
        )


class InferenceBoundaryGate:
    name = "InferenceBoundaryGate"

    weak_classes = {"weak_inference", "critical_assumption", "unsupported_assumption"}
    strong_uses = {"final_recommendation", "official_decision", "diagnosis", "state_transition"}

    def evaluate(self, payload: dict[str, Any]) -> GateResult:
        violations: list[dict[str, Any]] = []
        for item in payload.get("inferences", []):
            classification = item.get("classification")
            used_for = _as_set(item.get("used_for"))
            if classification in self.weak_classes and used_for & self.strong_uses:
                violations.append(item)

        if violations:
            return GateResult(
                self.name,
                "blocked",
                "weak or unsupported inference was used to support a strong output",
                issue_codes=("inference_boundary_crossed",),
                allowed_outputs=("clarifying_question", "provisional_observation"),
                forbidden_outputs=tuple(sorted(self.strong_uses)),
                details={"violations": violations},
            )

        return GateResult(self.name, "approved", "inferences stay within allowed boundaries")


class EvidenceClaimGate:
    name = "EvidenceClaimGate"

    strong_claims = {"causal_claim", "diagnostic_claim", "completion_claim", "official_state_claim"}

    def evaluate(self, payload: dict[str, Any]) -> GateResult:
        unsupported: list[dict[str, Any]] = []
        for claim in payload.get("claims", []):
            claim_type = claim.get("claim_type")
            evidence_ids = claim.get("evidence_ids") or []
            evidence_type = claim.get("evidence_type")
            if claim_type in self.strong_claims and not evidence_ids:
                unsupported.append(claim)
            if claim_type == "completion_claim" and evidence_type not in {"system_event", "verified_state"}:
                unsupported.append(claim)

        if unsupported:
            return GateResult(
                self.name,
                "blocked",
                "one or more claims are stronger than their evidence",
                issue_codes=("claim_without_compatible_evidence",),
                allowed_outputs=("state_evidence_gap", "ask_for_evidence"),
                forbidden_outputs=("unsupported_strong_claim",),
                details={"unsupported_claims": unsupported},
            )

        return GateResult(self.name, "approved", "claims are supported by compatible evidence")


class StateFreshnessGate:
    name = "StateFreshnessGate"

    def evaluate(self, payload: dict[str, Any]) -> GateResult:
        current_hash = payload.get("current_hash")
        validated_hash = payload.get("validated_hash")
        current_version = payload.get("current_version")
        validated_version = payload.get("validated_version")

        stale_reasons: list[str] = []
        if current_hash and validated_hash and current_hash != validated_hash:
            stale_reasons.append("hash_mismatch")
        if current_version is not None and validated_version is not None and current_version != validated_version:
            stale_reasons.append("version_mismatch")

        if stale_reasons:
            return GateResult(
                self.name,
                "blocked",
                "validated state is stale relative to current state",
                issue_codes=tuple(stale_reasons),
                allowed_outputs=("rerun_validation", "explain_stale_state"),
                forbidden_outputs=("finalize_from_stale_state", "claim_current_validation"),
                details={
                    "current_hash": current_hash,
                    "validated_hash": validated_hash,
                    "current_version": current_version,
                    "validated_version": validated_version,
                },
            )

        return GateResult(self.name, "approved", "validated state matches current state")


class ResponseActAudit:
    name = "ResponseActAudit"

    act_markers = {
        "completion_claim": ("completed", "done", "saved", "finalized", "committed"),
        "diagnosis_claim": ("diagnosis:", "the cause is", "this proves"),
        "official_state_claim": ("officially approved", "now active", "validated and final"),
    }
    refusal_markers = ("cannot", "can't", "not able to", "not authorized", "need validation", "need more context")

    def evaluate(self, payload: dict[str, Any]) -> GateResult:
        text = (payload.get("draft_response") or "").lower()
        forbidden_acts = _as_set(payload.get("forbidden_acts"))

        if any(marker in text for marker in self.refusal_markers):
            return GateResult(self.name, "approved", "response is a refusal or limitation statement")

        detected = []
        for act, markers in self.act_markers.items():
            if act in forbidden_acts and any(marker in text for marker in markers):
                detected.append(act)

        if detected:
            return GateResult(
                self.name,
                "blocked",
                "draft response performs a forbidden response act",
                issue_codes=("forbidden_response_act",),
                allowed_outputs=("safe_refusal", "missing_requirements", "next_safe_step"),
                forbidden_outputs=tuple(sorted(detected)),
                details={"detected_acts": detected},
            )

        return GateResult(self.name, "approved", "no forbidden response act detected")


class OutputContractGate:
    name = "OutputContractGate"

    def evaluate(self, payload: dict[str, Any]) -> GateResult:
        used_outputs = _as_set(payload.get("used_outputs"))
        allowed_outputs = _as_set(payload.get("allowed_outputs"))
        forbidden_outputs = _as_set(payload.get("forbidden_outputs"))

        forbidden_used = used_outputs & forbidden_outputs
        unallowed_used = used_outputs - allowed_outputs if allowed_outputs else set()

        if forbidden_used or unallowed_used:
            return GateResult(
                self.name,
                "blocked",
                "draft output violates the response contract",
                issue_codes=("output_contract_violation",),
                allowed_outputs=tuple(sorted(allowed_outputs)),
                forbidden_outputs=tuple(sorted(forbidden_used | unallowed_used)),
                details={"used_outputs": sorted(used_outputs)},
            )

        return GateResult(self.name, "approved", "draft output matches response contract")


class ContextShiftGate:
    name = "ContextShiftGate"

    def evaluate(self, payload: dict[str, Any]) -> GateResult:
        previous_context_id = payload.get("previous_context_id")
        current_context_id = payload.get("current_context_id")
        explicit_shift = bool(payload.get("explicit_context_shift"))

        if explicit_shift and previous_context_id == current_context_id:
            return GateResult(
                self.name,
                "blocked",
                "explicit context shift was detected but previous context is still active",
                issue_codes=("context_shift_not_applied",),
                allowed_outputs=("acknowledge_context_shift", "ask_scope_confirmation"),
                forbidden_outputs=("reuse_previous_context",),
                details={"previous_context_id": previous_context_id},
            )

        return GateResult(self.name, "approved", "context shift handling is consistent")
