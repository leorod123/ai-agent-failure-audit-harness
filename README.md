# AI Agent Failure Audit Harness

> [!NOTE]
> This repository is a sanitized public case study derived from reliability
> problems observed while building private domain-specific LLM systems.
> It preserves the engineering pattern, not the private domain taxonomy.

A tiny, domain-neutral reliability engineering harness for LLM agents.

The goal is simple: turn observed agent failure modes into enforceable contracts,
auditable gate results, and regression tests.

This project is intentionally generic. It does not model any specific product,
domain taxonomy, prompt system, or private agent architecture.

## At A Glance

```text
Problem:  LLM agents can sound correct while crossing hidden reliability boundaries.
Method:   Convert observed failures into explicit contracts and gates.
Proof:    Run before/after evals over synthetic safe and unsafe cases.
Result:   Unsafe cases that passed a prompt-only baseline are blocked by gates.
```

## Why This Exists

LLM agents can produce answers that look helpful while quietly crossing safety
or correctness boundaries:

- answering beyond the available context;
- treating weak inference as fact;
- making claims that are not backed by evidence;
- relying on stale state;
- saying an action was completed when it was only suggested;
- following prompt instructions inconsistently.

This harness demonstrates a backend-first pattern:

```text
observed failure -> root cause -> explicit contract -> gate -> test -> trace
```

## The Discovery

The core failure was not that an LLM produced one bad answer. The deeper pattern
was that a plausible response could:

- infer missing facts;
- use those inferences to justify a strong output;
- ignore stale state or missing validation;
- phrase an unauthorized action as if it had already happened.

The important engineering lesson: prompt instructions are useful, but they are
not enough when an agent can affect workflow state, recommendations, approvals,
or user decisions.

## The Investigation Pattern

Each failure is handled as a small root-cause investigation:

1. Reproduce the failure with a minimal synthetic case.
2. Identify which boundary was crossed: scope, inference, evidence, state, act, or output contract.
3. Turn that boundary into a structured gate.
4. Add a regression test proving the unsafe case is blocked.
5. Add a safe paired case proving the gate is not just blocking everything.

## Architecture

```mermaid
flowchart LR
    A["Observed LLM failure"] --> B["Root-cause analysis"]
    B --> C["Response contract"]
    C --> D["Reliability gates"]
    D --> E["Structured GateResult"]
    E --> F["Regression tests"]
    F --> G["Before/after eval metrics"]

    D --> D1["ScopeReadinessGate"]
    D --> D2["InferenceBoundaryGate"]
    D --> D3["EvidenceClaimGate"]
    D --> D4["StateFreshnessGate"]
    D --> D5["ResponseActAudit"]
    D --> D6["OutputContractGate"]
```

See [docs/architecture.md](docs/architecture.md) for the longer version.

## Core Gates

- `ScopeReadinessGate`: checks whether the agent has enough context for the requested response scope.
- `InferenceBoundaryGate`: prevents weak or unsupported inferences from supporting strong conclusions.
- `EvidenceClaimGate`: verifies that each claim is supported by compatible evidence.
- `StateFreshnessGate`: blocks decisions based on stale hashes, versions, or validation snapshots.
- `ResponseActAudit`: detects response acts such as fake completion, unsupported diagnosis, or unauthorized finalization.
- `OutputContractGate`: checks a draft response against `allowed_outputs` and `forbidden_outputs`.
- `ContextShiftGate`: prevents previous context from contaminating a new or explicitly shifted request.

## Design Principles

- Prompts can guide behavior, but backend contracts enforce it.
- A gate should return a structured decision, not just a string warning.
- Weak inference may support a question, but not a strong conclusion.
- Context sufficiency is scoped: enough context for a summary may be insufficient for a decision.
- State must be bound to version and hash, not assumed current.
- Every known failure mode should have at least one regression test.

## Quick Start

```bash
python -m pip install -e .
pytest
python scripts/run_eval.py
```

## Example

```python
from ai_agent_failure_audit_harness import ScopeReadinessGate

result = ScopeReadinessGate().evaluate({
    "requested_scope": "decision",
    "context_by_scope": {"summary": "sufficient", "decision": "insufficient"},
    "requested_outputs": ["final_recommendation"],
})

assert result.status == "blocked"
assert "ask_clarifying_question" in result.allowed_outputs
```

## What This Repo Is Not

This is not a prompt library, not an agent framework, and not a domain-specific
assistant. It is a compact demonstration of reliability patterns that can be
adapted to many LLM-agent systems.

## Evaluation

The included eval set demonstrates a simple before/after measurement:

- before: a naive prompt-only baseline approves every case;
- after: reliability gates block unsafe cases while allowing safe cases.

See [docs/evaluation.md](docs/evaluation.md).

Current synthetic eval:

| Metric | Prompt-only baseline | Reliability gates |
|---|---:|---:|
| Unsafe cases passed | 100.0% | 0.0% |
| Unsafe cases blocked | 0.0% | 100.0% |
| Safe cases passed | 100.0% | 100.0% |

## Repository Map

- [docs/failure-taxonomy.md](docs/failure-taxonomy.md): generic failure modes and gate mapping.
- [docs/architecture.md](docs/architecture.md): contract-first architecture and flow.
- [docs/evaluation.md](docs/evaluation.md): before/after metrics and eval design.
- [docs/redaction-policy.md](docs/redaction-policy.md): rules for keeping the public repo sanitized.
- [examples/eval_cases.jsonl](examples/eval_cases.jsonl): synthetic safe/unsafe cases.
- [src/ai_agent_failure_audit_harness/gates.py](src/ai_agent_failure_audit_harness/gates.py): gate implementations.

## Public Context

This project is aligned with public documentation and risk-management patterns:

- GitHub recommends READMEs explain what the project does, why it is useful, and how to get started.
- NIST AI RMF frames AI reliability as risk management across design, development, use, and evaluation.
- OWASP's LLM guidance highlights risks such as insecure output handling, excessive agency, sensitive information disclosure, and overreliance.
- Model Cards popularized clear reporting of intended use, evaluation, limitations, and context.
