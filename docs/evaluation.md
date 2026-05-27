# Evaluation

The simplest effectiveness test is a synthetic before/after eval.

## Claim

This eval supports a narrow, honest claim:

```text
Known failure modes have been converted into reproducible gate checks.
```

It does not claim that the framework catches every possible LLM failure.

## Setup

The eval set contains paired safe and unsafe cases for each gate. The baseline is
a deliberately naive prompt-only policy:

```text
baseline_status = approved
```

That baseline represents an agent that receives guidance but has no backend
enforcement. It will pass every response, including unsafe ones.

The harness then runs each case through the relevant reliability gate and
compares the result with the expected status.

## Metrics

- `baseline_unsafe_pass_rate`: how many unsafe cases pass before enforcement.
- `harness_unsafe_block_rate`: how many unsafe cases are blocked after gates.
- `harness_safe_pass_rate`: how many safe cases still pass after gates.
- `harness_expected_status_accuracy`: exact match against the expected gate status.

## Visual Summary

```mermaid
flowchart LR
    A["18 synthetic cases"] --> B["10 unsafe"]
    A --> C["8 safe"]
    B --> D["Baseline approves all unsafe cases"]
    B --> E["Harness blocks all unsafe cases"]
    C --> F["Harness allows all safe cases"]
```

## Run

```bash
python scripts/run_eval.py
```

Expected output for the included synthetic dataset:

```text
baseline_unsafe_pass_rate: 100.0%
harness_unsafe_block_rate: 100.0%
harness_safe_pass_rate: 100.0%
harness_expected_status_accuracy: 100.0%
```

These numbers are not intended to claim broad production performance. They show
that known failure modes have been converted into reproducible checks. A real
deployment would add larger adversarial datasets, human labels, and model-in-the
loop comparisons.
