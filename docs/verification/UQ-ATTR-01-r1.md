# UQ-ATTR-01-r1 dev01 — Independent Verification Report (First Run)

Date: 2026-12-16
Branch checked: `agent/sciuq-updates`
Pre-run `git status --short --branch`:
```
## agent/sciuq-updates
 M opencode.json
?? ai_research/runs/
?? docs/algorithms/
?? examples/
?? research/
?? src/
?? tests/
```
Existing modifications/untracked paths were preserved. No commit, push, merge, or package installation was performed.

## Independence and sequence

1. Before inspecting any implementation, examples, algorithm records, development tests, original specification, results, or other derivations, I read only the approved blind brief `research/briefs/UQ-ATTR-01-r1-verification-dev01.md`.
2. I independently derived all expected values, statuses, exact rational comparisons, boundary algebra, and output states from that brief and saved them to `docs/verification/UQ-ATTR-01-r1-reference.md` first.
3. Only after that reference was written did I inspect `src/sciuq/discrete.py`, `src/sciuq/decision.py`, and `examples/uq_attr_01.py` to learn the interfaces.
4. I wrote independent verification tests in `tests/verification/test_uq_attr_01_r1.py` and ran the trusted suite once with the authorized command.
5. `docs/verification/UQ-ATTR-01-r1-reference.md` and `tests/verification/test_uq_attr_01_r1.py` were not edited after the first run. No retry was made.

Independence limits: the implementation under test was written by another agent in the same repository; this verification had no prior exposure to the implementation, original specification, development tests, algorithm records, or run outputs before saving the reference, but both derive selectively from the same public synthetic brief. A passing synthetic check is not physical validation. No shared model or agent agreement was counted as a test.

## Command and first-run result

Command (run once from repository root):
```
.venv/Scripts/python.exe -m pytest tests/verification
```

Environment: Windows (win32), Python 3.13.0, pytest 9.2.0, pluggy 1.7.0, rootdir `<repository-root>`.

First-run summary:
- Collected: 21 items (`tests/verification/test_uq_attr_01_r1.py`)
- Passed: 20
- Failed: 1
- Exit code: 1
- Skipped: 0
- Untested suites: none in `tests/verification`; development tests, examples runner, and other suites were not run (not part of this verification run).

### Passing checks (20)

Group 1 (7 tests passed):
- Single nominal A1 (X=0) response 10; `conditional` status `nominal`, moments/SD `None` (unidentifiable from a single result).
- Group A/B moments exact: A mean 21/2 variance 9/4; B mean 29/2 variance 9/4; combined finite scenario envelope `(9, 17)`.
- Missing weight status `missing_weight`, population `None`, envelope `(9, 17)`, exact sensitivity roots center 1/2 and radius_squared 7/64, rank `conditional`.
- w=1/2 population exact: within 9/4, between 4, total 25/4, mean 25/2, shares within 9/25 and between 16/25, rank `between`.
- w=9/10 population exact: within 9/4, between 36/25, total 369/100, mean 109/10, shares within 25/41 and between 16/41, rank `within`.
- Flip boundary algebraic identity check passed: exact quadratic `64 w^2 - 64 w + 9 = 0` equivalent to `(w - 1/2)^2 = 7/64`, roots `(4 ± sqrt(7))/8`; rational points 1/6 (within), 1/5 (between), 4/5 (between), 5/6 (within) checked.
- Feasible ranges: `(1/10, 1/2)` gives `conditional` (crosses flip point, no unconditional ranking); `(1/2, 4/5)` gives `between`; `(9/10, 1)` gives `within`.

Group 1 additional checks (included in above):
- Endpoints w=0 and w=1: within 9/4 > between 0; shares defined (within 1, between 0).
- Synthetic zero-total-variance case: total 0, shares `None` (domain check), rank `tie`.

Group 2 (4 tests passed):
- Keyed A2/A3 paired difference: differences {1,1,1}, mean 1, variance 0, direction `("A3","A2")`.
- Row-order permutations on either side preserve keyed differences and moments (mean 1, variance 0); no row-index pairing.
- Removing paired key X=0 with renormalized masses gives differences {1,1}, mean 1, variance 0. Removing key on one side gives `unmatched_inputs`; removing without renormalizing gives `missing_conditional_law`.
- Nested/disjoint conditions give `no_common_condition`, moments/differences `None` (no pairing, no accuracy or separability claim).

Group 3 (3 of 4 tests passed; see failure):
- Labels/posteriors/actions/VOI exact: label A probability 7/10, posterior H1 5/14, action defer risk 3/10; label B probability 3/10, posterior H1 5/6, action between risk 1/6; pre-evidence risk 3/10 defer; expected post risk 13/50; EVSI 1/25; net at cost 1/50 = 1/50 and `consider=True`.
- Cost 1/25: net 0, `consider=False` (only strictly positive net qualifies).
- Missing prior/likelihood/loss: statuses `missing_evidence`; no default substitution; per-hypothesis ranks, pre-evidence defer/risk and prior means remain where identified; posteriors/joint label probabilities remain when only losses missing; dependent outputs are `None`.

Group 4 (3 tests passed):
- Nonlinear prior mean between 68/25, mean weight 7/10, plug-in between at mean weight 84/25, gap 16/25; prior mean < plug-in.
- No-information label (independent, equiprobable): posteriors 1/2, action defer risk 3/10, EVSI 0, net -1/50, `consider=False`.
- Prior change P(H1)=4/5 alone (no evidence): risks between 1/5, within 4/5, defer 3/10; optimal action `between`, risk 1/5.

Group 5 (3 tests passed):
- Example 1: per-path peak then average 2 vs pointwise average then peak 1; non-commutation verified.
- Example 2: pointwise coverage (9/10, 9/10), simultaneous coverage 4/5; product 81/100 differs from simultaneous 4/5 (no independence assumption).
- T1 (`target="observation"`) and F1 (`target="physical"`) both status `unidentified` with required missing bases; all coverage/peak outputs `None`; no extrapolation.

### Failure (1)

`tests/verification/test_uq_attr_01_r1.py::test_3_pre_evidence_and_four_cell_strategy_enumeration`

First failing assertion:
```
assert expected[("between", "defer")] == F(123, 200)
AssertionError: assert Fraction(27, 50) == Fraction(123, 200)
```
Diagnosis: this is an arithmetic error in the verification reference's auxiliary enumeration table, not a disagreement on implementation outputs already checked above (current action/risk, labels, posteriors, expected risk, EVSI and net all passed in the neighboring test). For strategy action `between` on label A and `defer` on label B, exact four-cell loss is:
`(9/20)*1 + (1/4)*(3/10) + (1/20)*(3/10) = 9/20 + 3/40 + 3/200 = 90/200 + 15/200 + 3/200 = 108/200 = 27/50`, not 123/200. (The reference also listed `(within, "defer")` as 83/200; independent arithmetic gives `1/4 + 3/40 + 3/200 = 50/200+15/200+3/200 = 68/200 = 17/50`; that later assertion was not reached because the test stopped at the first failure.)
Per instructions, the failed test/reference was preserved without editing and the suite was not rerun or retried. The optimal-strategy loss 13/50, minimum policy A->defer B->between, expected risk, EVSI, and net values were independently checked and passed in `test_3_labels_posteriors_actions_and_value_of_information`.

## Gaps and limitations

- The single failure above remains unresolved in the saved verification test/reference because editing references/tests or retrying after results was prohibited. It concerns verification-side strategy-table arithmetic; the implementation's reported decision outputs passed all direct exact checks.
- T1 and F1 remain unverified/unidentified by design; no observation operator, measurement error, discrepancy, domain, or independent physical reference was supplied, and no inter-grid coverage guarantee was tested or claimed.
- No physical validation is established by these synthetic exact tests.
- No development tests, examples script, or other suite was executed; only the authorized `tests/verification` command was run once.
