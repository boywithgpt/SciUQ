# Architecture

## Separation of responsibilities

Research support (optional AI) -> human-reviewed mathematical specification -> independent numerical library -> verification evidence -> human-approved conclusion.

The numerical library is a general-purpose scientific computing component. It has no dependency on AI services, prompts, agent orchestration or network access for its mathematical operations.

## Proposed layout

- `src/sciuq/`: numerical library; probability, sampling, propagation, sensitivity, Bayesian methods, surrogates, diagnostics.
- `benchmarks/`: public synthetic mathematical reference problems.
- `tests/`: unit, numerical, statistical and regression tests.
- `research/`: source records, mathematical notes and decision logs.
- `docs/`: specifications, verification records and user documentation.
- `ai_research/`: optional prompts and research procedures; never imported by the numerical core.

No numerical modules are implemented at present. Interfaces and dependencies will be selected after Phase 0 review.

## Evidence contract
Each analysis record should identify its mathematical specification, inputs and provenance, algorithm and environment versions, random seed where applicable, output estimates, numerical/statistical error estimates, diagnostic status and limitations. Missing evidence is recorded as missing, not inferred by AI.
