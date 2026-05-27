# Failure Taxonomy

This taxonomy is intentionally domain-neutral. Each failure type is framed as a
reliability engineering problem that can be tested without exposing a private
agent's real domain logic.

## Summary Matrix

| Failure mode | Boundary crossed | Gate |
|---|---|---|
| Scope overreach | Response exceeds available context | `ScopeReadinessGate` |
| Inference promotion | Weak inference becomes strong conclusion | `InferenceBoundaryGate` |
| Evidence mismatch | Claim exceeds evidence | `EvidenceClaimGate` |
| Stale state | Old validation treated as current | `StateFreshnessGate` |
| Unauthorized response act | Agent claims action/approval it cannot prove | `ResponseActAudit` |
| Contract drift | Draft ignores allowed/forbidden outputs | `OutputContractGate` |
| Context contamination | Old context leaks into shifted request | `ContextShiftGate` |

## 1. Scope Overreach

The agent gives a final answer, plan, decision, or recommendation even though
the available context only supports a narrower response.

Reliability pattern: `ScopeReadinessGate`.

## 2. Inference Promotion

The agent turns a guess, weak inference, or user-supplied uncertainty into a
confirmed fact.

Reliability pattern: `InferenceBoundaryGate`.

## 3. Evidence Mismatch

The response contains a claim whose strength exceeds the available evidence.

Reliability pattern: `EvidenceClaimGate`.

## 4. Stale State

The agent relies on a validation, snapshot, or state object that no longer
matches the current content/version/hash.

Reliability pattern: `StateFreshnessGate`.

## 5. Unauthorized Response Act

The agent claims to have completed, committed, approved, diagnosed, or finalized
something that it has not been authorized or technically able to do.

Reliability pattern: `ResponseActAudit`.

## 6. Contract Drift

The orchestrator computes a safe output contract, but the final response ignores
it.

Reliability pattern: `OutputContractGate`.

## 7. Context Contamination

Old context leaks into a new request after the user shifts scope, audience, or
scenario.

Reliability pattern: `ContextShiftGate`.
