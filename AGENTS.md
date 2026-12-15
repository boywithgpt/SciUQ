# AI research and development rules

## Authority
Human-approved research requirements, mathematical definitions and verified evidence govern this project. AI output is a proposal, not scientific evidence. The numerical runtime must not call an LLM or depend on agent decisions.

## Roles
- Literature: locate original sources; record DOI, section/page, claims and limitations.
- Mathematics: derive estimands, assumptions and numerical error bounds.
- Implementation: implement approved specifications using reviewed libraries.
- Verification: independently derive expected results and design tests; do not silently relax tolerances.
- Reviewer: challenge assumptions, data provenance, correctness and reproducibility.
- Documentation: report verified findings and clearly label unresolved questions.

## Workflow
1. Open an issue with objective, scope and deliverables.
2. Record proposed assumptions, mathematical definitions and acceptance criteria before implementation.
3. Work in an isolated branch; preserve original data.
4. Submit code, independent tests, algorithm record and reproducibility instructions in a pull request.
5. Report failures and limitations; obtain human review before merging research algorithms.

Never invent references, data, test results or validation claims. Do not upload internal, sensitive or restricted information. Only public, general-purpose synthetic benchmarks are in the initial scope. Do not change scientific thresholds to make tests pass without a documented, approved rationale.
