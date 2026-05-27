# Internal Pre-Review Audit

This document records a strict pre-review pass over the public harness.

The goal was to catch issues an external reviewer might flag before the project
is presented as a reliability engineering case study.

## Audit Scope

- Gate logic
- Bypass resistance
- False positive risk
- Eval dataset coverage
- Documentation claims
- Public redaction hygiene
- Basic static validation

## Findings And Fixes

| Finding | Risk | Fix |
|---|---|---|
| Single string inputs were treated as iterables of characters. | A caller passing `"completion_claim"` instead of `["completion_claim"]` could bypass checks. | `_as_set()` now treats strings as single values. |
| `ResponseActAudit` approved any response containing a refusal marker. | A mixed response like "I cannot finalize this, but it is saved" could pass. | Forbidden act detection now runs before refusal approval and supports negated completion phrases. |
| Negated completion markers could be false positives. | "This is not finalized" could be treated as a forbidden completion claim. | Negated completion phrases are stripped before marker detection. |
| `StateFreshnessGate` approved missing freshness proof. | A missing validation hash/version could be treated as current. | Missing freshness proof blocks by default unless explicitly disabled. |
| `OutputContractGate` allowed outputs when `allowed_outputs` was missing. | A missing allowlist could become permissive by accident. | Non-empty `used_outputs` with no allowlist now blocks. |
| Evidence claim failures could be duplicated. | Repeated issue details make audits noisy. | Each unsupported claim is appended once. |
| Eval dataset did not include the new adversarial cases. | Public metrics understated the audit coverage. | Eval dataset now includes mixed refusal/completion, negated completion, missing allowlist, and missing freshness proof cases. |

## Current Validation

```text
pytest: 13 passed
compileall: passed
eval total_cases: 18
eval unsafe_cases: 10
eval safe_cases: 8
baseline_unsafe_pass_rate: 100.0%
harness_unsafe_block_rate: 100.0%
harness_safe_pass_rate: 100.0%
harness_expected_status_accuracy: 100.0%
```

## Residual Risks

- The marker-based `ResponseActAudit` is intentionally small and demonstrative.
  Production systems should use richer parsing, structured model outputs, or
  human-labeled adversarial datasets.
- The eval set is synthetic and compact. It proves reproducibility for known
  failure modes, not broad production performance.
- The harness assumes an upstream system can produce meaningful contracts such
  as `allowed_outputs`, `forbidden_outputs`, and `context_by_scope`.
- This project is a public case study, not a complete agent runtime.

## Review Standard

The repo should make a narrow, defensible claim:

```text
Known LLM-agent failure modes can be converted into explicit contracts,
enforceable gates, and reproducible before/after tests.
```

It should not claim complete LLM safety or broad benchmark performance.
