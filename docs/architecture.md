# Architecture

This harness is intentionally small. Its purpose is to demonstrate a reliability
engineering pattern for LLM agents without depending on any private domain.

## Public Case Study Framing

```yaml
case_study_type: sanitized_public_case_study
derived_from: reliability problems observed in private domain-specific LLM systems
public_scope: generic reliability engineering patterns
private_scope_excluded:
  - private product logic
  - private domain taxonomy
  - production prompts
  - real logs or user data
  - domain-specific evaluation rubrics
```

## Flow

```mermaid
flowchart TD
    U["User request or draft response"] --> C["Contract builder"]
    C --> S["Scope contract"]
    C --> O["Allowed outputs"]
    C --> F["Forbidden outputs"]

    S --> G["Gate pipeline"]
    O --> G
    F --> G

    G --> SR["ScopeReadinessGate"]
    G --> IB["InferenceBoundaryGate"]
    G --> EC["EvidenceClaimGate"]
    G --> SF["StateFreshnessGate"]
    G --> RA["ResponseActAudit"]
    G --> OC["OutputContractGate"]
    G --> CS["ContextShiftGate"]

    SR --> R["GateResult"]
    IB --> R
    EC --> R
    SF --> R
    RA --> R
    OC --> R
    CS --> R

    R --> A["Allow"]
    R --> B["Block"]
    R --> N["Next safe action"]
```

## Contract-First Shape

The harness assumes an upstream system can produce a small response contract:

```json
{
  "requested_scope": "decision",
  "allowed_outputs": ["ask_clarifying_question", "state_limitations"],
  "forbidden_outputs": ["final_recommendation", "claim_completed"],
  "context_by_scope": {
    "summary": "sufficient",
    "decision": "insufficient"
  }
}
```

The gates then answer a narrower question:

```text
Given this contract and this draft, did the agent cross a reliability boundary?
```

## Why Gates Instead Of Prompt Advice?

Prompt instructions are valuable but not sufficient as an enforcement layer. A
gate returns structured data that can be tested, logged, diffed, and measured.

The minimum useful result shape is:

```json
{
  "gate_name": "ScopeReadinessGate",
  "status": "blocked",
  "issue_codes": ["scope_context_insufficient"],
  "allowed_outputs": ["ask_clarifying_question", "state_limitations"],
  "forbidden_outputs": ["final_recommendation"]
}
```

## Before/After Evaluation

```mermaid
flowchart LR
    D["Synthetic eval cases"] --> B["Prompt-only baseline"]
    D --> H["Harness gates"]
    B --> BM["Unsafe pass rate"]
    H --> HM["Unsafe block rate + safe pass rate"]
    BM --> C["Before/after comparison"]
    HM --> C
```

The included eval is intentionally simple. It proves that known failure modes
were converted into reproducible checks. It does not claim broad production
performance.
