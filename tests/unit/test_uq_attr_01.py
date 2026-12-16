"""Developer checks for r1 §4. No random samples or floating tolerances."""

from dataclasses import replace
from fractions import Fraction as F
from itertools import product

import pytest

from examples.uq_attr_01 import D, records, run, simulated
from src.sciuq.decision import decision
from src.sciuq.discrete import conditional, paired, paths, two_groups


@pytest.fixture
def r():
    return records()


# §4.1: conditional, population and envelope are different questions.
def test_nominal_and_no_target_weight(r):
    nominal = conditional("Q1", r["A1"])
    assert nominal["status"] == "nominal" and nominal["moments"] is None
    assert nominal["record"].samples[0].values == (10,)
    result = two_groups("Q2/Q3", r["A2"], r["B2"])
    assert result["status"] == "missing_weight" and result["population"] is None
    assert result["envelope"] == (9, 17)
    for group, mean in zip(result["groups"], (F(21, 2), F(29, 2)), strict=True):
        assert group["moments"] == dict(mean=mean, variance=F(9, 4))
        assert group["listed"] == group["successful"] == 3
        assert group["mass"] == 1


@pytest.mark.parametrize("w,between,rank", [
    (F(1, 2), 4, "between"), (F(9, 10), F(36, 25), "within"),
])
def test_six_point_raw_moments(r, w, between, rank):
    pop = two_groups("Q2", r["A2"], r["B2"], w=w)["population"]
    weights = (w/4, w/2, w/4, (1-w)/4, (1-w)/2, (1-w)/4)
    points = list(zip(weights, (9, 10, 13, 13, 14, 17), strict=True))
    mean = sum(p*y for p, y in points)
    variance = sum(p*y*y for p, y in points) - mean**2
    assert pop["mean"] == mean and pop["total"] == variance
    assert pop["within"] == F(9, 4)
    assert pop["between"] == variance - F(9, 4) == between
    assert pop["rank"] == rank
    assert pop["shares"] == dict(within=F(9, 4)/variance, between=between/variance)


def test_algebraic_ties_and_reversals(r):
    a, b = r["A2"], r["B2"]
    s = two_groups("Q2", a, b)["sensitivity"]
    assert s["rank"] == "conditional"
    c, t = s["roots"]["center"], s["roots"]["radius_squared"]
    assert (c, t) == (F(1, 2), F(7, 64))
    # Both the rational and ±sqrt(t) coefficients vanish at c ± sqrt(t).
    u, v, k = s["gap_coefficients"]
    assert u*(c*c + t) + v*c + k == 0
    assert 2*u*c + v == 0 and u < 0
    for lo, hi, rank in [(0, 16, "within"), (16, 17, "conditional"),
                         (17, 83, "between"), (83, 84, "conditional"), (84, 100, "within")]:
        result = two_groups("Q2", a, b, feasible=(F(lo, 100), F(hi, 100)))
        assert result["sensitivity"]["rank"] == rank
        assert result["population"] is None


def test_zero_total_and_undefined_shares(r):
    a, b = (replace(g, samples=tuple(replace(s, values=(10,)) for s in g.samples))
            for g in (r["A2"], r["B2"]))
    pop = two_groups("Q2", a, b, w=F(1, 2))["population"]
    assert pop["total"] == 0 and pop["rank"] == "tie" and pop["shares"] is None


def test_incomplete_support_keeps_denominators_and_failure(r):
    a, b = r["A2"], r["B2"]
    failure = replace(a.samples[0], values=(), failure="synthetic missing run")
    incomplete = replace(a, samples=(failure,) + a.samples[1:], omissions=("X=-1",))
    result = two_groups("Q2", incomplete, b, w=F(1, 2))
    bad, good = result["groups"]
    assert (bad["listed"], bad["successful"], bad["failures"]) == (3, 2, (failure,))
    assert bad["record"].omissions == ("X=-1",)
    assert bad["moments"] is result["population"] is None
    stopped = decision("D", incomplete, b, **D)
    assert stopped["conditional"]["groups"][0]["failures"] == (failure,)
    assert stopped["current"] is stopped["labels"] is None
    assert good["moments"]["variance"] == F(9, 4)
    assert conditional("Q2", replace(a, samples=a.samples[1:]))["moments"] is None
    unknown = replace(a, samples=tuple(replace(s, mass=None) for s in a.samples))
    assert conditional("Q2", unknown)["status"] == "missing_law"
    with pytest.raises(TypeError):
        two_groups("Q2", a, b, w=0.5)


# §4.2: join the same realization, not the same row number.
def test_directed_paired_permutation(r):
    a, other = r["A2"], r["A3"]
    result = paired("Q4", a, other)
    shuffled = paired("Q4", a, replace(other, samples=other.samples[::-1]))
    assert result["direction"] == ("A3", "A2")
    assert result["differences"] == shuffled["differences"]
    assert tuple(result["differences"].values()) == (1, 1, 1)
    assert result["moments"] == shuffled["moments"] == dict(mean=1, variance=0)
    assert paired("Q4", other, a)["moments"]["mean"] == -1


def test_reject_unidentified_contrasts(r):
    a, other = r["A2"], r["A3"]
    for changes in (dict(pair_key=None), dict(pair_key="X:0"), dict(x=1),
                    dict(upstream="other"), dict(replicate=2)):
        modified = replace(other.samples[0], **changes)
        bad = replace(other, samples=(modified,) + other.samples[1:])
        assert paired("Q4", a, bad)["moments"] is None
    for changes in (dict(unit="other"), dict(setting="other"), dict(quantity="other")):
        assert paired("Q4", a, replace(other, **changes))["moments"] is None
    nested = paired("Q4", r["B2"], other)
    assert nested["status"] == "no_common_condition" and nested["moments"] is None
    assert set(nested["empty_cells"]) == {("M1-v1", "A", "fixed"), ("M2-v1", "B", "fixed")}


# §4.3–4: hypotheses are separate from the inventory's missing population law.
def evaluate(r, **changes):
    return decision("D", r["A2"], r["B2"], **(D | changes))


def test_decision_and_four_cell_policies(r):
    d = evaluate(r)
    assert d["current"]["action"] == "defer" and d["current"]["risk"] == F(3, 10)
    for label, mass, posterior, action in (
        ("A", F(7, 10), F(5, 14), "defer"), ("B", F(3, 10), F(5, 6), "between")
    ):
        z = d["labels"][label]
        assert z["probability"] == mass and z["posterior_h1"] == posterior
        assert z["report"]["action"] == action
    # Rows H1,H2; columns A,B. Enumerate all nine label-dependent policies.
    joint = ((F(1, 4), F(1, 4)), (F(9, 20), F(1, 20)))
    losses = ((0, 1, F(3, 10)), (1, 0, F(3, 10)))

    def loss(policy):
        return sum(joint[h][z] * losses[h][policy[z]] for h, z in product(range(2), repeat=2))

    assert min(loss((i, i)) for i in range(3)) == d["current"]["risk"]
    assert min(map(loss, product(range(3), repeat=2))) == d["expected_risk"] == F(13, 50)
    assert d["evsi"] == F(1, 25) and d["net"] == F(1, 50) and d["consider"] is True
    neutral = evaluate(r, cost=F(1, 25))
    assert neutral["net"] == 0 and neutral["consider"] is False


def test_missing_decision_evidence(r):
    for key in D.keys() - {"weights"}:
        d = evaluate(r, **{key: None})
        assert d["missing"] == (key,)
        assert [case["rank"] for case in d["hypotheses"]] == ["between", "within"]
        assert d["net"] is d["consider"] is None
        if key in ("prior", "likelihood"):
            assert d["labels"] is None
        if key in ("prior", "losses"):
            assert d["current"] is None
        if key == "losses":
            assert d["labels"]["A"]["posterior_h1"] == F(5, 14)
            assert d["labels"]["A"]["report"] is None
        assert d["evsi"] == (F(1, 25) if key == "cost" else None)


def test_nonlinear_prior_average_and_sensitivity(r):
    d = evaluate(r)
    assert d["prior_mean_between"] == F(68, 25)
    assert d["mean_weight"] == F(7, 10) and d["between_at_mean"] == F(84, 25)
    assert evaluate(r, likelihood=(F(1, 2),)*2)["evsi"] == 0
    assert evaluate(r, prior=F(4, 5))["current"]["action"] == "between"
    for p in (F(3, 10), F(7, 10)):
        assert evaluate(r, prior=p)["current"]["action"] == "defer"


# §4.5: retain the joint realization and keep the simulation target separate.
def test_path_order_and_hit_counts():
    report = run()
    peak, cover = report["P1"], report["P2"]
    assert (peak["mean_peak"], peak["peak_mean"]) == (2, 1)
    rows = cover["groups"][0]["record"].samples
    misses = [{s.sample_id for s in rows if not 0 <= s.values[j] <= 1} for j in (0, 1)]
    assert len(rows) == 10 and misses[0].isdisjoint(misses[1])
    assert cover["pointwise"] == tuple(1 - F(len(m), 10) for m in misses) == (F(9, 10),)*2
    assert cover["simultaneous"] == 1 - F(len(set.union(*misses)), 10) == F(8, 10)
    for q, name, target in (("Q5", "T1", "observation"), ("Q6", "F1", "physical")):
        result = report[q]
        assert result["groups"][0]["record"].record_id == name and result["target"] == target
        assert result["status"] == "unidentified" and "independent_reference" in result["missing"]
        assert result["pointwise"] is result["simultaneous"] is None


def test_path_boundaries_and_missing_runs():
    p = simulated("P", ((0, 2), (2, 0)))
    band = ((0, 2), (0, 2))
    assert paths("P", p, target="simulation", band=band)["simultaneous"] == 1
    assert paths("P", p, target="observation", band=band)["simultaneous"] is None
    failed = replace(p.samples[0], values=(0,), failure="missing t2")
    incomplete = replace(p, samples=(failed, p.samples[1]))
    result = paths("P", incomplete, target="simulation", band=band)
    assert result["groups"][0]["failures"] == (failed,)
    assert result["mean_peak"] is result["simultaneous"] is None
    with pytest.raises(ValueError):
        paths("P", p, target="simulation", band=band[:1])
