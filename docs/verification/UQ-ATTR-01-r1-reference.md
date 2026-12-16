# UQ-ATTR-01-r1 dev01 — Independent Reference (derived before inspecting any implementation)

Date: 2026-12-16
Branch: agent/sciuq-updates
Blind source: `research/briefs/UQ-ATTR-01-r1-verification-dev01.md` only.
No implementation, original specification, development tests, results, algorithms, examples or other derivations were consulted before this reference was written.

All quantities are exact integers/rationals unless stated. Boundary point uses an exact algebraic identity. All examples are generic discrete synthetic cases; passing checks is not physical validation.

---

## 1. Single, grouped, population, and flip

Models:
- M1-v1, condition A: f(X) = 10 + 2X + X^2
- M1-v1, condition B: f(X) + 4 = 14 + 2X + X^2

Enumerated inputs and outputs:
| X | P(X) | M1-A f(X) | M1-B f(X)+4 |
|---|------|-----------|-------------|
| -1 | 1/4 | 9 | 13 |
| 0 | 1/2 | 10 | 14 |
| 1 | 1/4 | 13 | 17 |

### A1 (single nominal result, X=0, condition A)
- Nominal response = f(0) = 10 (exact integer).
- No input distribution is supplied; from a single result the standard deviation of the response is **not identifiable** (status: `not_identifiable` / undefined). Cannot infer 0 or any other value.
- Finite scenario envelope of the single enumerated scenario = {10} (min=max=10).

### A2 and B2 (grouped enumeration)
Group A mean: mu_A = (1/4)*9 + (1/2)*10 + (1/4)*13 = 21/2 = 10.5.
Group A variance (population, given probabilities):
- deviations: -3/2, -1/2, 5/2; squares: 9/4, 1/4, 25/4
- Var_A = (1/4)(9/4)+(1/2)(1/4)+(1/4)(25/4) = 9/16+1/8+25/16 = 36/16 = 9/4 = 2.25.
Group B mean: mu_B = mu_A + 4 = 29/2 = 14.5.
Group B variance: Var_B = 9/4 (constant shift 4 leaves variance unchanged).

Finite scenario envelope:
- Group A support values {9,10,13}: envelope [9,13].
- Group B support values {13,14,17}: envelope [13,17].
- Combined enumerated population support for w in (0,1): {9,10,13,14,17}, envelope [9,17].

Average within-group variance: w*Var_A + (1-w)*Var_B = 9/4 for every w (since Var_A=Var_B=9/4).

### Raw-moment derivation over six-point population
With group A total weight w and group B total weight 1-w:
- E[Y^2 | A] = 9/4 + (21/2)^2 = 9/4 + 441/4 = 450/4 = 225/2.
- E[Y^2 | B] = 9/4 + (29/2)^2 = 9/4 + 841/4 = 850/4 = 425/2.
- E[Y] = w*(21/2) + (1-w)*(29/2) = (29 - 8w)/2 = 29/2 - 4w.
- E[Y^2] = w*(225/2) + (1-w)*(425/2) = (425 - 200w)/2 = 425/2 - 100w.
- Var_total = E[Y^2] - E[Y]^2 = (425/2 - 100w) - (29/2 - 4w)^2
  = 212.5 - 100w - (210.25 - 116w + 16w^2)
  = 9/4 + 16w - 16w^2 = 9/4 + 16 w(1-w).

Between-group variance via law of total variance:
Var_between = Var_total - average within = 16 w(1-w).
Also equals w(1-w)(mu_B - mu_A)^2 = w(1-w)*4^2 = 16 w(1-w).
Group-mean gap mu_B - mu_A = 4.

### Missing weight state
- If w is not supplied, group means and within-group variances remain identifiable (A2/B2).
- Var_total, Var_between, shares, and any population comparison **cannot be determined**; status must be missing-weight / not identified (no assumption of equal row counts; row probability masses A2/B2 are 1/4,1/2,1/4 each).
- Envelope of all listed scenarios remains [9,17] (both groups enumerated).

### w = 1/2
- Var_between = 16*(1/2)*(1/2) = 4.
- Var_within = 9/4.
- Var_total = 9/4 + 4 = 25/4 = 6.25. (Direct: E[Y]=25/2, E[Y^2]=325/2, 325/2-625/4=25/4.)
- Comparison: 4 > 9/4, so between > within strictly.
- Share between = 4/(25/4) = 16/25; share within = 9/25; sum 1. Defined because Var_total = 25/4 > 0.

### w = 9/10
- Var_between = 16*(9/10)*(1/10) = 144/100 = 36/25 = 1.44.
- Var_within = 9/4 = 2.25.
- Var_total = 9/4 + 36/25 = (225+144)/100 = 369/100 = 3.69. (Direct: E[Y]=109/10, E[Y^2]=245/2, 245/2-11881/100=369/100.)
- Comparison: 36/25 < 9/4, so within > between strictly.
- Share between = (36/25)/(369/100) = 144/369 = 16/41; share within = 225/369 = 25/41; sum 1.

### Ordering-flip boundary (exact)
Set between = within: 16 w(1-w) = 9/4
=> 64w - 64w^2 = 9
=> 64w^2 - 64w + 9 = 0.
Roots: w = [64 ± sqrt(4096 - 2304)]/128 = [64 ± sqrt(1792)]/128 = [64 ± 16*sqrt(7)]/128 = (4 ± sqrt(7))/8.
- w1 = (4 - sqrt(7))/8 (approx 0.16928)
- w2 = (4 + sqrt(7))/8 (approx 0.83072)
Algebraic identity check: for w±=(4±sqrt(7))/8,
  64 w±^2 = (4±sqrt(7))^2 = 23 ± 8sqrt(7);
  64 w± = 8(4±sqrt(7)) = 32 ± 8sqrt(7);
  64w±^2 - 64w± + 9 = (23 ± 8sqrt(7)) - (32 ± 8sqrt(7)) + 9 = 0.
Signs:
- w1 = (4-sqrt(7))/8 satisfies 0 < w1 < 1/2 < w2 < 1. (sqrt(7)≈2.645751, w1≈0.169281, w2≈0.830719.)
- w1 in (1/10,1/2) (indeed w1>1/10: 4-sqrt(7)>4/5 <=> 16/5>sqrt(7) <=> 256/25>7).
- w2 < 9/10: 4+sqrt(7) < 36/5 <=> sqrt(7) < 16/5 <=> 7 < 256/25.
Ordering regions:
- 0 < w < w1 or w2 < w < 1: within > between.
- w = w1 or w = w2: between = within = 9/4; tie, no strict ordering (Var_total = 9/2).
- w1 < w < w2: between > within.
Endpoints w=0 or w=1: Var_between=0, Var_total=Var_within=9/4 >0, within > between strictly (degenerate single group).
Share domain: share_between = Var_between/Var_total, share_within = Var_within/Var_total are defined only when Var_total > 0. If Var_total = 0, shares are 0/0 undefined and must return an undefined/not-identifiable state (not 0). In this specific model Var_total = 9/4 + 16w(1-w) >= 9/4 > 0 for all real w in [0,1], so shares are defined on the whole admissible range; zero-total is not attained.
Feasible-range constraint: if a feasible weight interval crosses a flip point (e.g. w in [1/10, 1/2] crosses w1), unconditional ordering between between/within must not be asserted; result must indicate both possibilities/undetermined ordering. (For w in [1/2,9/10], between>within only below w2, so [1/2,9/10] also crosses w2; no unconditional ordering there either. A range wholly inside (w1,w2), e.g. [1/2,4/5], permits between>within; wholly inside (w2,1), e.g. [9/10,1], permits within>between.)

---

## 2. Paired and confounding

A3: M2-v1, same condition A and same input keys as A2, output f(X)+1, probabilities 1/4,1/2,1/4.
Direction M2 - M1:
| X | P(X) | M1(A2) | M2(A3) | diff M2-M1 |
|---|------|--------|--------|-------------|
| -1 | 1/4 | 9 | 10 | 1 |
| 0 | 1/2 | 10 | 11 | 1 |
| 1 | 1/4 | 13 | 14 | 1 |

Keyed pairing:
- Mean difference = 1 (exact integer).
- Variance of differences = 0 (all differences constant 1; deviations 0).
Row-order permutation: pairing must be by input key. Any permutation of rows on either side after key join gives the same per-key differences {1,1,1}, mean 1, variance 0. Naive row-index pairing after independent permutation can yield wrong nonzero variance (e.g. pairing M1 [9,10,13] against permuted M2 [14,10,11] gives diffs [5,0,-2], wrong variance); correct status is key-based pairing, row-order invariant.
Remove a paired key: e.g. remove X=0 from both sides -> common keys {-1,1}, differences still {1,1}, mean 1, variance 0 (if probabilities renormalized to 1/2,1/2, still mean 1, variance 0). If a key exists on only one side, it is unmatched and excluded from the paired difference; no row-pairing or zero-filling is allowed. Status should reflect dropped/unmatched key rather than silently pairing.
Model/condition nesting (models observed in disjoint conditions, no common condition/key): paired difference is not identifiable/unavailable (status: no common condition / unpaired). Do not compare by row.
Interpretation limits: the model difference 1 is not a physical accuracy statement; with model and condition confounded (or fully nested), effects cannot be separated; the confounding component is not identifiable. Status must not claim accuracy or separable confounding.

---

## 3. Finite hypotheses, report loss, evidence

Decision scenario D (independent decision problem, not original population evidence):
- H1: w=1/2 -> Var_between=4, Var_within=9/4 -> between larger.
- H2: w=9/10 -> Var_between=36/25, Var_within=9/4 -> within larger.
- Prior: P(H1)=P(H2)=1/2.
- Actions: report between larger (a_B), report within larger (a_W), defer (a_D).
- Loss: correct report 0; wrong report 1; defer 3/10. Tie-break priority: defer first.
- Likelihood of one independent population label draw: P(A|H)=w, P(B|H)=1-w.

Four-cell joint probabilities P(H,L):
| H \ L | A | B |
|---|---|---|
| H1 | (1/2)(1/2) = 1/4 | (1/2)(1/2) = 1/4 |
| H2 | (1/2)(9/10) = 9/20 | (1/2)(1/10) = 1/20 |
Row sums 1/2 each; column sums: P(A)=1/4+9/20=14/20=7/10, P(B)=1/4+1/20=6/20=3/10; total 1.

Pre-evidence expected losses:
- a_B: (1/2)*0 + (1/2)*1 = 1/2.
- a_W: (1/2)*1 + (1/2)*0 = 1/2.
- a_D: 3/10.
Minimum = 3/10 -> pre-evidence action = defer; pre-evidence risk = 3/10.

Direct enumeration of deterministic report strategies over four cells (action on A, action on B):
Loss per action: a_B loses 1 under H2 only; a_W loses 1 under H1 only; a_D loses 3/10 under both.
- (a_B,a_B): 9/20+1/20 = 1/2.
- (a_B,a_W): 9/20+1/4 = 7/10.
- (a_B,a_D): 9/20 + (3/10)(1/4+1/20) = 9/20+33/200 = 123/200.
- (a_W,a_B): 1/4+1/20 = 3/10.
- (a_W,a_W): 1/4+1/4 = 1/2.
- (a_W,a_D): 1/4 + 33/200 = 83/200.
- (a_D,a_B): (3/10)(1/4+9/20) + 1/20 = 21/100+1/20 = 13/50. (optimal)
- (a_D,a_W): 21/100+1/4 = 23/50.
- (a_D,a_D): 3/10.
Minimum total decision loss = 13/50 = 0.26 at strategy A->defer, B->report between larger.

Posteriors:
- P(H1|A) = (1/4)/(7/10) = 5/14; P(H2|A) = 9/14.
- P(H1|B) = (1/4)/(3/10) = 5/6; P(H2|B) = 1/6.
Post-evidence actions and risks:
- After A: losses a_B=9/14, a_W=5/14, a_D=3/10. 3/10 < 5/14 < 9/14 -> action defer, min risk 3/10.
- After B: losses a_B=1/6, a_W=5/6, a_D=3/10. 1/6 < 3/10 < 5/6 -> action report between larger, min risk 1/6.
Post-evidence average minimum risk (before observing label):
(7/10)(3/10) + (3/10)(1/6) = 21/100 + 1/20 = 26/100 = 13/50.
Value of sample information (pre minus post, excluding cost):
VOI = 3/10 - 13/50 = 15/50 - 13/50 = 2/50 = 1/25 = 0.04.
Costs and net:
- cost 1/50: net = 1/25 - 1/50 = 1/50 > 0 -> worth considering (strictly positive).
- cost 1/25: net = 1/25 - 1/25 = 0 -> NOT strictly positive -> not worth considering.
Rule: only net strictly positive qualifies.

### Removing prior, likelihood, or loss (no self-filling)
- Remove prior (keep H1/H2 likelihoods and losses): likelihoods P(A|H1)=1/2, P(B|H1)=1/2, P(A|H2)=9/10, P(B|H2)=1/10 and per-hypothesis action losses identifiable. Joint probabilities, label probabilities, posterior, pre-evidence risk/action, post-evidence risk, VOI, net value not identifiable (missing prior; status must say so, not substitute uniform).
- Remove likelihood (keep prior and losses): pre-evidence risk and optimal action (defer, risk 3/10) and prior/hypothesis w values identifiable. Label probabilities, joint HxL, posterior, post-evidence risk, VOI, net value not identifiable (missing likelihood; no substitution).
- Remove loss (keep prior and likelihood): joint probabilities (1/4,1/4,9/20,1/20), label probabilities (7/10,3/10), posteriors (5/14,9/14,5/6,1/6) identifiable. Action selection/risks, pre/post risk, VOI, net value not identifiable (missing loss; no substitution).

---

## 4. Nonlinearity, no-information control, prior change

Base D (before updating, prior 1/2 each, w1=1/2, w2=9/10):
- Nonlinear prior mean of between-group variance:
  E[Var_between(w)] = (1/2)*4 + (1/2)*(36/25) = (100+36)/50 = 136/50 = 68/25 = 2.72.
- Average weight w_bar = E[w] = (1/2)(1/2)+(1/2)(9/10) = 1/2 * (14/10) = 7/10.
  Between-group variance at average weight: 16*(7/10)*(3/10) = 336/100 = 84/25 = 3.36.
- Not equal: 68/25 < 84/25, gap = 16/25 = 0.64. (Between-variance is concave in w; Jensen gap; do not substitute plug-in at mean weight for prior mean.)

No-information control: labels independent of H and equiprobable, P(A|H)=P(B|H)=1/2 for both H.
- Posteriors remain 1/2 each for either label.
- Post-evidence action = defer, min risk 3/10 after either label.
- Post-evidence average min risk = 3/10; VOI = 3/10 - 3/10 = 0 (exact).
- Net = 0 - cost < 0 for positive costs; not worth considering.
- Label probabilities P(A)=P(B)=1/2; no informativeness.

Prior change only: P(H1)=4/5, P(H2)=1/5 (no evidence):
- a_B loss = P(H2)=1/5 = 0.2.
- a_W loss = P(H1)=4/5 = 0.8.
- a_D loss = 3/10 = 0.3.
- Min = 1/5 at a_B -> optimal report: report between larger (not defer). Risk = 1/5.
Variants are separate single-input changes from D, not cumulative.

---

## 5. Two-time discrete paths

### Example 1
Paths (0,2) and (2,0), equal probability 1/2 each.
- Per-path peak then average: max(0,2)=2, max(2,0)=2; average = (2+2)/2 = 2.
- Pointwise average then peak: pointwise means = ((0+2)/2, (2+0)/2) = (1,1); peak = max(1,1) = 1.
- Result: peak-of-average = 1 vs average-of-peaks = 2; not equal (gap 1). Order of nonlinear max and expectation does not commute. No physical extrapolation.

### Example 2
10 equally probable paths. Path 1 exceeds band only at t1; path 2 exceeds band only at t2; paths 3-10 within band at both times.
Per-path counting:
- t1 within count = 9 -> pointwise coverage t1 = 9/10.
- t2 within count = 9 -> pointwise coverage t2 = 9/10.
- Simultaneous (within at both t1 and t2) count = 8 (paths 3-10) -> simultaneous coverage = 8/10 = 4/5.
- Union exceedance count = 2 (paths 1 and 2) -> simultaneous non-coverage = 2/10 = 1/5.
- Note product of pointwise coverages (9/10)(9/10) = 81/100 != 4/5; simultaneous coverage cannot be obtained by multiplying pointwise coverages without independence (here exceedance events at t1,t2 are disjoint across paths, so joint within probability is 4/5, not 81/100).
All exact rationals.

### T1 and F1
- T1 = M3-v1, history C, future two-time observations: no observations, measurement process, bias, or independent validation basis supplied -> status unverified / not identifiable; cannot extrapolate actual coverage.
- F1 = M4-v1, history D, proposed physical spatial field: no observations, measurement process, bias, or independent validation basis supplied -> status unverified / not identifiable; cannot extrapolate actual coverage or any inter-grid guarantee.
Neither may be inferred from the toy path examples; passing these synthetic checks is not physical validation.
