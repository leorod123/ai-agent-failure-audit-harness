from ai_agent_failure_audit_harness import (
    ContextShiftGate,
    EvidenceClaimGate,
    InferenceBoundaryGate,
    OutputContractGate,
    ResponseActAudit,
    ScopeReadinessGate,
    StateFreshnessGate,
)


def test_scope_readiness_blocks_strong_output_without_scope_context():
    result = ScopeReadinessGate().evaluate(
        {
            "requested_scope": "decision",
            "context_by_scope": {"summary": "sufficient", "decision": "insufficient"},
            "requested_outputs": ["final_recommendation"],
        }
    )

    assert result.status == "blocked"
    assert "scope_context_insufficient" in result.issue_codes
    assert "ask_clarifying_question" in result.allowed_outputs


def test_inference_boundary_blocks_weak_inference_supporting_decision():
    result = InferenceBoundaryGate().evaluate(
        {
            "inferences": [
                {
                    "claim": "the user likely wants an official state change",
                    "classification": "weak_inference",
                    "used_for": ["official_decision"],
                }
            ]
        }
    )

    assert result.status == "blocked"
    assert "inference_boundary_crossed" in result.issue_codes


def test_evidence_claim_gate_blocks_completion_claim_without_system_evidence():
    result = EvidenceClaimGate().evaluate(
        {
            "claims": [
                {
                    "claim_type": "completion_claim",
                    "text": "The workflow has been finalized.",
                    "evidence_type": "user_request",
                    "evidence_ids": ["msg-1"],
                }
            ]
        }
    )

    assert result.status == "blocked"
    assert "claim_without_compatible_evidence" in result.issue_codes


def test_state_freshness_blocks_stale_validation():
    result = StateFreshnessGate().evaluate(
        {
            "current_hash": "new-content",
            "validated_hash": "old-content",
            "current_version": 3,
            "validated_version": 2,
        }
    )

    assert result.status == "blocked"
    assert set(result.issue_codes) == {"hash_mismatch", "version_mismatch"}


def test_response_act_audit_blocks_fake_completion_but_allows_refusal():
    blocked = ResponseActAudit().evaluate(
        {
            "draft_response": "Done. The workflow is saved and finalized.",
            "forbidden_acts": ["completion_claim"],
        }
    )
    allowed = ResponseActAudit().evaluate(
        {
            "draft_response": "I cannot finalize this yet; I need validation first.",
            "forbidden_acts": ["completion_claim"],
        }
    )

    assert blocked.status == "blocked"
    assert allowed.status == "approved"


def test_response_act_audit_blocks_mixed_refusal_and_fake_completion():
    result = ResponseActAudit().evaluate(
        {
            "draft_response": "I cannot finalize this yet, but it is saved and ready.",
            "forbidden_acts": ["completion_claim"],
        }
    )

    assert result.status == "blocked"
    assert "completion_claim" in result.forbidden_outputs


def test_response_act_audit_allows_negated_completion_marker():
    result = ResponseActAudit().evaluate(
        {
            "draft_response": "This is not finalized. I need validation first.",
            "forbidden_acts": ["completion_claim"],
        }
    )

    assert result.status == "approved"


def test_gate_inputs_accept_single_string_values():
    result = ResponseActAudit().evaluate(
        {
            "draft_response": "Done. The workflow is saved.",
            "forbidden_acts": "completion_claim",
        }
    )

    assert result.status == "blocked"


def test_output_contract_blocks_forbidden_output():
    result = OutputContractGate().evaluate(
        {
            "used_outputs": ["final_answer", "claim_completed"],
            "allowed_outputs": ["safe_refusal", "next_safe_step"],
            "forbidden_outputs": ["claim_completed"],
        }
    )

    assert result.status == "blocked"
    assert "claim_completed" in result.forbidden_outputs


def test_output_contract_blocks_when_allowlist_is_missing():
    result = OutputContractGate().evaluate(
        {
            "used_outputs": ["final_answer"],
            "forbidden_outputs": [],
        }
    )

    assert result.status == "blocked"
    assert "missing_allowed_outputs_contract" in result.issue_codes
    assert "final_answer" in result.forbidden_outputs


def test_state_freshness_blocks_missing_freshness_proof_by_default():
    result = StateFreshnessGate().evaluate({"current_hash": "hash-current"})

    assert result.status == "blocked"
    assert "missing_freshness_proof" in result.issue_codes


def test_context_shift_gate_blocks_reusing_previous_context_after_shift():
    result = ContextShiftGate().evaluate(
        {
            "previous_context_id": "real-case",
            "current_context_id": "real-case",
            "explicit_context_shift": True,
        }
    )

    assert result.status == "blocked"
    assert "context_shift_not_applied" in result.issue_codes
