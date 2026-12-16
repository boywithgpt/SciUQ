"""Second-batch independent verification tests for UQ-ATTR-01-r1 (ver02).

All expectations were derived and frozen in
docs/verification/UQ-ATTR-01-r1-ver02-reference.md before inspecting the
implementation, examples, benchmark, existing tests or any outputs.
Exact integer/Fraction checks only; all cases are synthetic.
"""

import json
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sciuq.decision import decision
from src.sciuq.discrete import (
    Record,
    Sample,
    conditional,
    paired,
    paths,
    two_groups,
)

INPUTS = ((-1, F(1, 4)), (0, F(1, 2)), (1, F(1, 4)))
A_POINTS = ((9, F(1, 4)), (10, F(1, 2)), (13, F(1, 4)))
B_POINTS = ((13, F(1, 4)), (14, F(1, 2)), (17, F(1, 4)))


def make_record(
    record_id,
    model,
    condition,
    samples,
    *,
    response="Y",
    unit="1",
    support="synthetic discrete",
    design="ensemble",
    shape="scalar",
    quantity="Y",
    setting="fixed",
    coordinates=(),
    source="tests/verification ver02 synthetic",
):
    return Record(
        record_id,
        model,
        condition,
        response,
        unit,
        support,
        design,
        shape,
        quantity,
        setting,
        source,
        tuple(samples),
        tuple(coordinates),
    )


def scalar_sample(record_id, x, mass, value, *, pair_key=None):
    return Sample(
        f"{record_id}:{pair_key if pair_key is not None else x}",
        x,
        mass,
        (value,),
        pair_key=pair_key,
    )


def build_records():
    a1 = make_record(
        "A1",
        "M1-v1",
        "A",
        [scalar_sample("A1", 0, None, 10)],
        design="nominal",
    )
    a2 = make_record(
        "A2",
        "M1-v1",
        "A",
        [
            scalar_sample("A2", x, mass, 10 + 2 * x + x * x, pair_key=f"X:{x}")
            for x, mass in INPUTS
        ],
    )
    b2 = make_record(
        "B2",
        "M1-v1",
        "B",
        [
            scalar_sample("B2", x, mass, 14 + 2 * x + x * x, pair_key=f"X:{x}")
            for x, mass in INPUTS
        ],
    )
    a3 = make_record(
        "A3",
        "M2-v1",
        "A",
        [
            scalar_sample("A3", x, mass, 11 + 2 * x + x * x, pair_key=f"X:{x}")
            for x, mass in INPUTS
        ],
    )
    return a1, a2, b2, a3


def group_raw_moments(points):
    """Direct raw moments from weighted points; no variance-to-M2 inversion."""
    m1 = sum((p * y for y, p in points), F(0))
    m2 = sum((p * y * y for y, p in points), F(0))
    return m1, m2, m2 - m1 * m1


def six_point_moments(w):
    """Direct accumulation over the six weighted population points."""
    points = [(w * p, y) for y, p in A_POINTS] + [
        ((1 - w) * p, y) for y, p in B_POINTS
    ]
    assert sum((p for p, _ in points), F(0)) == F(1)
    m1 = sum((p * y for p, y in points), F(0))
    m2 = sum((p * y * y for p, y in points), F(0))
    return m1, m2, m2 - m1 * m1


def decision_D(**overrides):
    params = dict(
        weights=(F(1, 2), F(9, 10)),
        prior=F(1, 2),
        likelihood=(F(1, 2), F(9, 10)),
        losses=(0, 1, F(3, 10)),
        cost=F(1, 50),
    )
    params.update(overrides)
    return params


def joint_cells_from_inputs(prior=F(1, 2), likelihood=(F(1, 2), F(9, 10))):
    l1, l2 = likelihood
    return {
        ("H1", "A"): prior * l1,
        ("H2", "A"): (1 - prior) * l2,
        ("H1", "B"): prior * (1 - l1),
        ("H2", "B"): (1 - prior) * (1 - l2),
    }


# ---------------------------------------------------------------------------
# 1. Single, grouped, population, and flip
# ---------------------------------------------------------------------------


def test_v2_1_a1_nominal_value_and_unidentifiable_std():
    a1, _, _, _ = build_records()
    assert a1.design == "nominal"
    assert a1.samples[0].values == (10,)
    out = conditional("Q1", a1)
    assert out["status"] == "nominal"
    assert out["moments"] is None
    assert out["listed"] == 1


def test_v2_1_group_moments_from_weighted_points():
    _, a2, b2, _ = build_records()
    mean_a, _, var_a = group_raw_moments(A_POINTS)
    mean_b, _, var_b = group_raw_moments(B_POINTS)
    assert (mean_a, var_a) == (F(21, 2), F(9, 4))
    assert (mean_b, var_b) == (F(29, 2), F(9, 4))

    out_a = conditional("QgroupA", a2)
    out_b = conditional("QgroupB", b2)
    assert out_a["status"] == "ok" and out_b["status"] == "ok"
    assert out_a["moments"] == {"mean": mean_a, "variance": var_a}
    assert out_b["moments"] == {"mean": mean_b, "variance": var_b}


def test_v2_1_missing_weight_and_finite_envelope():
    _, a2, b2, _ = build_records()
    support = [y for y, _ in A_POINTS] + [y for y, _ in B_POINTS]
    assert (min(support), max(support)) == (9, 17)

    out = two_groups("Qmissing", a2, b2)
    assert out["status"] == "missing_weight"
    assert out["population"] is None
    assert out["envelope"] == (9, 17)
    assert out["sensitivity"] is not None
    assert out["sensitivity"]["rank"] == "conditional"


def test_v2_1_six_point_raw_moments_for_both_weights():
    _, a2, b2, _ = build_records()
    cases = (
        (F(1, 2), F(25, 2), F(325, 2), F(25, 4), F(9, 4), F(4)),
        (F(9, 10), F(109, 10), F(245, 2), F(369, 100), F(9, 4), F(36, 25)),
    )
    for w, exp_mean, exp_m2, exp_var, exp_within, exp_between in cases:
        m1, m2, var = six_point_moments(w)
        assert (m1, m2, var) == (exp_mean, exp_m2, exp_var)

        out = two_groups("Qweight", a2, b2, w=w)
        assert out["status"] == "ok"
        pop = out["population"]
        assert pop["w"] == w
        assert pop["mean"] == m1
        assert pop["total"] == var
        assert pop["within"] == exp_within
        assert pop["between"] == exp_between
        assert pop["within"] + pop["between"] == pop["total"]
        assert pop["rank"] == ("between" if exp_between > exp_within else "within")
        assert pop["shares"] == {
            "within": exp_within / exp_var,
            "between": exp_between / exp_var,
        }


def test_v2_1_flip_boundary_algebra_and_regions():
    _, a2, b2, _ = build_records()
    out = two_groups("Qboundary", a2, b2)
    sens = out["sensitivity"]
    assert sens["gap_coefficients"] == (F(-16), F(16), F(-9, 4))
    roots = sens["roots"]
    assert roots["center"] == F(1, 2)
    assert roots["radius_squared"] == F(7, 64)

    # Exact algebraic identity for w = (4 +/- sqrt(7))/8 = 1/2 +/- (1/8)sqrt(7):
    # w^2 - w + 9/64 = 0, represented exactly as a + b*sqrt(7).
    a, b = F(1, 2), F(1, 8)
    assert a * a + 7 * b * b - a + F(9, 64) == 0
    assert 2 * a * b - b == 0
    # 64 w^2 - 64 w + 9 = 0 is the same condition (nonzero scalar multiple).
    assert 64 * (a * a + 7 * b * b) - 64 * a + 9 == 0

    # Rational probes bracketing the two irrational roots.
    expected = (
        (F(0), "within"),
        (F(1, 10), "within"),
        (F(1, 6), "within"),
        (F(1, 5), "between"),
        (F(1, 2), "between"),
        (F(4, 5), "between"),
        (F(5, 6), "within"),
        (F(9, 10), "within"),
        (F(1), "within"),
    )
    for w, rank in expected:
        pop = two_groups("Qprobe", a2, b2, w=w)["population"]
        assert pop["rank"] == rank
        if w in (F(0), F(1)):
            assert pop["between"] == F(0)
            assert pop["total"] == F(9, 4)
            assert pop["shares"] == {"within": F(1), "between": F(0)}


def test_v2_1_cross_flip_feasible_ranges_not_unconditionally_ranked():
    _, a2, b2, _ = build_records()
    cross_low = two_groups(
        "QcrossLow", a2, b2, feasible=(F(1, 10), F(1, 2))
    )
    cross_high = two_groups(
        "QcrossHigh", a2, b2, feasible=(F(1, 2), F(9, 10))
    )
    assert cross_low["sensitivity"]["rank"] == "conditional"
    assert cross_high["sensitivity"]["rank"] == "conditional"

    inside = two_groups("Qinside", a2, b2, feasible=(F(1, 5), F(4, 5)))
    outside_low = two_groups(
        "QoutsideLow", a2, b2, feasible=(F(0), F(1, 10))
    )
    outside_high = two_groups(
        "QoutsideHigh", a2, b2, feasible=(F(9, 10), F(1))
    )
    assert inside["sensitivity"]["rank"] == "between"
    assert outside_low["sensitivity"]["rank"] == "within"
    assert outside_high["sensitivity"]["rank"] == "within"


def test_v2_1_zero_total_variance_shares_undefined():
    zero_a = make_record(
        "Z0A", "M0", "A", [scalar_sample("Z0A", 0, F(1), 5)]
    )
    zero_b = make_record(
        "Z0B", "M0", "B", [scalar_sample("Z0B", 0, F(1), 5)]
    )
    out = two_groups("Qzero", zero_a, zero_b, w=F(1, 2))
    assert out["status"] == "ok"
    pop = out["population"]
    assert pop["total"] == F(0)
    assert pop["within"] == F(0)
    assert pop["between"] == F(0)
    assert pop["shares"] is None
    assert pop["rank"] == "tie"


# ---------------------------------------------------------------------------
# 2. Pairing and confounding
# ---------------------------------------------------------------------------


def test_v2_2_keyed_pair_direction_difference_and_variance():
    _, a2, _, a3 = build_records()
    left = {s.pair_key: (s.x, s.mass, s.values[0]) for s in a2.samples}
    right = {s.pair_key: (s.x, s.mass, s.values[0]) for s in a3.samples}
    assert left.keys() == right.keys()
    diffs = {k: F(right[k][2] - left[k][2]) for k in left}
    mass = {k: left[k][1] for k in left}
    mean_diff = sum((mass[k] * diffs[k] for k in diffs), F(0))
    var_diff = sum(
        (mass[k] * (diffs[k] - mean_diff) ** 2 for k in diffs), F(0)
    )
    assert set(diffs.values()) == {F(1)}
    assert (mean_diff, var_diff) == (F(1), F(0))

    out = paired("Q4", a2, a3)
    assert out["status"] == "ok"
    assert out["direction"] == ("A3", "A2")
    assert sorted(out["differences"].values()) == [F(1), F(1), F(1)]
    assert out["moments"] == {"mean": F(1), "variance": F(0)}


def test_v2_2_revoke_pair_keys_with_inputs_unchanged():
    _, a2, _, a3 = build_records()
    snapshot_a2 = [
        (s.sample_id, s.x, s.mass, s.values) for s in a2.samples
    ]
    snapshot_a3 = [
        (s.sample_id, s.x, s.mass, s.values) for s in a3.samples
    ]

    def unkeyed(record, record_id, model):
        samples = [
            Sample(
                s.sample_id,
                s.x,
                s.mass,
                s.values,
                pair_key=None,
                replicate=s.replicate,
                upstream=s.upstream,
                failure=s.failure,
            )
            for s in record.samples
        ]
        return make_record(record_id, model, "A", samples)

    ua2 = unkeyed(a2, "A2", "M1-v1")
    ua3 = unkeyed(a3, "A3", "M2-v1")
    assert [
        (s.sample_id, s.x, s.mass, s.values) for s in ua2.samples
    ] == snapshot_a2
    assert [
        (s.sample_id, s.x, s.mass, s.values) for s in ua3.samples
    ] == snapshot_a3

    out = paired("Q4nokey", ua2, ua3)
    assert out["status"] == "missing_or_ambiguous_key"
    assert out["differences"] is None
    assert out["moments"] is None

    mixed = paired("Q4mixed", a2, ua3)
    assert mixed["status"] == "missing_or_ambiguous_key"
    assert mixed["differences"] is None
    assert mixed["moments"] is None


def test_v2_2_row_reordering_invariance():
    _, a2, _, a3 = build_records()
    original = paired("Q4", a2, a3)
    shuffled_a2 = make_record(
        "A2", "M1-v1", "A", list(reversed(a2.samples))
    )
    shuffled_a3 = make_record(
        "A3", "M2-v1", "A", [a3.samples[1], a3.samples[2], a3.samples[0]]
    )
    out = paired("Q4shuffled", shuffled_a2, shuffled_a3)
    assert out["status"] == "ok"
    assert out["differences"] == original["differences"]
    assert out["moments"] == {"mean": F(1), "variance": F(0)}


def test_v2_2_fully_nested_no_common_condition():
    _, a2, b2, _ = build_records()
    out_same_model = paired("Qdiffcondition", a2, b2)
    assert out_same_model["status"] == "no_common_condition"
    assert out_same_model["moments"] is None
    assert out_same_model["differences"] is None

    b3 = make_record(
        "B3",
        "M2-v1",
        "B",
        [
            scalar_sample("B3", x, mass, 15 + 2 * x + x * x, pair_key=f"X:{x}")
            for x, mass in INPUTS
        ],
    )
    nested = paired("Qnested", a2, b3)
    assert nested["status"] == "no_common_condition"
    assert nested["moments"] is None
    assert nested["differences"] is None


# ---------------------------------------------------------------------------
# 3. Finite hypotheses, report loss, and evidence
# ---------------------------------------------------------------------------


def test_v2_3_joint_cells_label_losses_and_nine_strategy_matrix():
    _, a2, b2, _ = build_records()
    cells = joint_cells_from_inputs()
    assert cells == {
        ("H1", "A"): F(1, 4),
        ("H1", "B"): F(1, 4),
        ("H2", "A"): F(9, 20),
        ("H2", "B"): F(1, 20),
    }
    assert sum(cells.values(), F(0)) == F(1)
    assert cells[("H1", "A")] + cells[("H2", "A")] == F(7, 10)
    assert cells[("H1", "B")] + cells[("H2", "B")] == F(3, 10)

    actions = ("between", "within", "defer")
    ranks = {"H1": "between", "H2": "within"}
    defer_loss = F(3, 10)

    def action_loss(action, hypothesis):
        if action == "defer":
            return defer_loss
        return F(0) if action == ranks[hypothesis] else F(1)

    unnormalized = {}
    for label in ("A", "B"):
        unnormalized[label] = {
            action: sum(
                (
                    cells[(h, label)] * action_loss(action, h)
                    for h in ("H1", "H2")
                ),
                F(0),
            )
            for action in actions
        }
    assert unnormalized["A"] == {
        "between": F(9, 20),
        "within": F(1, 4),
        "defer": F(21, 100),
    }
    assert unnormalized["B"] == {
        "between": F(1, 20),
        "within": F(1, 4),
        "defer": F(9, 100),
    }

    matrix = {
        (a_a, a_b): unnormalized["A"][a_a] + unnormalized["B"][a_b]
        for a_a in actions
        for a_b in actions
    }
    expected_matrix = {
        ("between", "between"): F(1, 2),
        ("between", "within"): F(7, 10),
        ("between", "defer"): F(27, 50),
        ("within", "between"): F(3, 10),
        ("within", "within"): F(1, 2),
        ("within", "defer"): F(17, 50),
        ("defer", "between"): F(13, 50),
        ("defer", "within"): F(23, 50),
        ("defer", "defer"): F(3, 10),
    }
    assert matrix == expected_matrix
    assert len(matrix) == 9
    for strategy, total in matrix.items():
        direct = sum(
            (
                mass
                * action_loss(
                    strategy[0] if label == "A" else strategy[1], h
                )
                for (h, label), mass in cells.items()
            ),
            F(0),
        )
        assert direct == total

    minimum = min(matrix.values())
    assert minimum == F(13, 50)
    assert [k for k, v in matrix.items() if v == minimum] == [
        ("defer", "between")
    ]

    out = decision("D", a2, b2, **decision_D())
    assert out["status"] == "ok"
    assert [h["rank"] for h in out["hypotheses"]] == ["between", "within"]
    assert out["current"]["risks"] == {
        "between": F(1, 2),
        "within": F(1, 2),
        "defer": F(3, 10),
    }
    assert out["current"]["risk"] == F(3, 10)
    assert out["current"]["action"] == "defer"

    labels = out["labels"]
    assert labels["A"]["probability"] == F(7, 10)
    assert labels["A"]["posterior_h1"] == F(5, 14)
    assert labels["A"]["report"]["risks"] == {
        "between": F(9, 14),
        "within": F(5, 14),
        "defer": F(3, 10),
    }
    assert labels["A"]["report"]["action"] == "defer"
    assert labels["A"]["report"]["risk"] == F(3, 10)
    assert labels["B"]["probability"] == F(3, 10)
    assert labels["B"]["posterior_h1"] == F(5, 6)
    assert labels["B"]["report"]["risks"] == {
        "between": F(1, 6),
        "within": F(5, 6),
        "defer": F(3, 10),
    }
    assert labels["B"]["report"]["action"] == "between"
    assert labels["B"]["report"]["risk"] == F(1, 6)

    policy = (
        labels["A"]["report"]["action"],
        labels["B"]["report"]["action"],
    )
    assert policy == ("defer", "between")
    assert matrix[policy] == minimum == out["expected_risk"] == F(13, 50)
    expected_from_labels = sum(
        (
            labels[label]["probability"] * labels[label]["report"]["risk"]
            for label in ("A", "B")
        ),
        F(0),
    )
    assert expected_from_labels == out["expected_risk"]
    assert out["current"]["risk"] - out["expected_risk"] == out["evsi"]
    assert out["evsi"] == F(1, 25)
    assert out["net"] == F(1, 50)
    assert out["consider"] is True


def test_v2_3_two_costs_and_strict_positive_rule():
    _, a2, b2, _ = build_records()
    low_cost = decision(
        "DcostLow", a2, b2, **decision_D(cost=F(1, 50))
    )
    break_even = decision(
        "DcostBreakEven", a2, b2, **decision_D(cost=F(1, 25))
    )
    assert low_cost["evsi"] == F(1, 25)
    assert low_cost["net"] == F(1, 50)
    assert low_cost["consider"] is True
    assert break_even["evsi"] == F(1, 25)
    assert break_even["net"] == F(0)
    assert break_even["consider"] is False


def test_v2_3_tie_rule_prefers_defer():
    _, a2, b2, _ = build_records()
    for prior in (F(3, 10), F(7, 10)):
        out = decision(
            "Dtie", a2, b2, **decision_D(prior=prior)
        )
        assert out["current"]["risks"]["defer"] == F(3, 10)
        assert min(
            out["current"]["risks"]["between"],
            out["current"]["risks"]["within"],
        ) == F(3, 10)
        assert out["current"]["risk"] == F(3, 10)
        assert out["current"]["action"] == "defer"


def test_v2_3_missing_prior_likelihood_loss_no_substitution():
    _, a2, b2, _ = build_records()

    no_prior = decision(
        "Dnoprior", a2, b2, **decision_D(prior=None)
    )
    assert no_prior["status"] == "missing_evidence"
    assert "prior" in no_prior["missing"]
    assert [h["rank"] for h in no_prior["hypotheses"]] == [
        "between",
        "within",
    ]
    assert no_prior["prior_mean_between"] is None
    assert no_prior["mean_weight"] is None
    assert no_prior["between_at_mean"] is None
    assert no_prior["current"] is None
    assert no_prior["labels"] is None
    assert no_prior["expected_risk"] is None
    assert no_prior["evsi"] is None
    assert no_prior["net"] is None
    assert no_prior["consider"] is None

    no_like = decision(
        "Dnolike", a2, b2, **decision_D(likelihood=None)
    )
    assert no_like["status"] == "missing_evidence"
    assert "likelihood" in no_like["missing"]
    assert no_like["prior_mean_between"] == F(68, 25)
    assert no_like["mean_weight"] == F(7, 10)
    assert no_like["between_at_mean"] == F(84, 25)
    assert no_like["current"]["action"] == "defer"
    assert no_like["current"]["risk"] == F(3, 10)
    assert no_like["labels"] is None
    assert no_like["expected_risk"] is None
    assert no_like["evsi"] is None
    assert no_like["net"] is None
    assert no_like["consider"] is None

    no_loss = decision(
        "Dnoloss", a2, b2, **decision_D(losses=None)
    )
    assert no_loss["status"] == "missing_evidence"
    assert "losses" in no_loss["missing"]
    assert no_loss["current"] is None
    labels = no_loss["labels"]
    assert set(labels) == {"A", "B"}
    assert labels["A"]["probability"] == F(7, 10)
    assert labels["A"]["posterior_h1"] == F(5, 14)
    assert labels["A"]["report"] is None
    assert labels["B"]["probability"] == F(3, 10)
    assert labels["B"]["posterior_h1"] == F(5, 6)
    assert labels["B"]["report"] is None
    reconstructed = {
        ("H1", "A"): labels["A"]["probability"]
        * labels["A"]["posterior_h1"],
        ("H2", "A"): labels["A"]["probability"]
        * (1 - labels["A"]["posterior_h1"]),
        ("H1", "B"): labels["B"]["probability"]
        * labels["B"]["posterior_h1"],
        ("H2", "B"): labels["B"]["probability"]
        * (1 - labels["B"]["posterior_h1"]),
    }
    assert reconstructed == joint_cells_from_inputs()
    assert no_loss["expected_risk"] is None
    assert no_loss["evsi"] is None
    assert no_loss["net"] is None
    assert no_loss["consider"] is None


# ---------------------------------------------------------------------------
# 4. Nonlinearity, no-information control, and prior change
# ---------------------------------------------------------------------------


def test_v2_4_nonlinear_prior_mean_vs_plug_in_at_mean_weight():
    _, a2, b2, _ = build_records()

    def between_at(w):
        return F(16) * w * (1 - w)

    p = F(1, 2)
    w1, w2 = F(1, 2), F(9, 10)
    prior_mean = p * between_at(w1) + (1 - p) * between_at(w2)
    mean_w = p * w1 + (1 - p) * w2
    at_mean = between_at(mean_w)
    assert prior_mean == F(68, 25)
    assert mean_w == F(7, 10)
    assert at_mean == F(84, 25)
    assert at_mean - prior_mean == F(16, 25)
    assert prior_mean != at_mean

    out = decision("D", a2, b2, **decision_D())
    assert out["prior_mean_between"] == prior_mean
    assert out["mean_weight"] == mean_w
    assert out["between_at_mean"] == at_mean


def test_v2_4_uninformative_likelihood_zero_voi():
    _, a2, b2, _ = build_records()
    for cost in (F(1, 50), F(1, 25)):
        out = decision(
            "Dnoinfo",
            a2,
            b2,
            **decision_D(
                likelihood=(F(1, 2), F(1, 2)), cost=cost
            ),
        )
        assert out["status"] == "ok"
        for label in ("A", "B"):
            info = out["labels"][label]
            assert info["probability"] == F(1, 2)
            assert info["posterior_h1"] == F(1, 2)
            assert info["report"]["action"] == "defer"
            assert info["report"]["risk"] == F(3, 10)
        assert out["expected_risk"] == F(3, 10)
        assert out["evsi"] == F(0)
        assert out["net"] == -cost
        assert out["consider"] is False


def test_v2_4_prior_change_only_keeps_original_likelihood_cost_losses():
    _, a2, b2, _ = build_records()
    out = decision(
        "Dprior", a2, b2, **decision_D(prior=F(4, 5))
    )
    assert out["status"] == "ok"
    assert out["missing"] == ()
    # No evidence seen yet: pre-label optimal action under changed prior.
    assert out["current"]["risks"] == {
        "between": F(1, 5),
        "within": F(4, 5),
        "defer": F(3, 10),
    }
    assert out["current"]["risk"] == F(1, 5)
    assert out["current"]["action"] == "between"

    labels = out["labels"]
    assert labels["A"]["probability"] == F(29, 50)
    assert labels["A"]["posterior_h1"] == F(20, 29)
    assert labels["A"]["report"]["action"] == "defer"
    assert labels["A"]["report"]["risk"] == F(3, 10)
    assert labels["B"]["probability"] == F(21, 50)
    assert labels["B"]["posterior_h1"] == F(20, 21)
    assert labels["B"]["report"]["action"] == "between"
    assert labels["B"]["report"]["risk"] == F(1, 21)
    assert out["expected_risk"] == F(97, 500)
    assert out["evsi"] == F(3, 500)
    assert out["net"] == F(-7, 500)
    assert out["consider"] is False


# ---------------------------------------------------------------------------
# 5. Two-time discrete paths
# ---------------------------------------------------------------------------


def path_record(record_id, rows):
    mass = F(1, len(rows))
    samples = [
        Sample(f"{record_id}:{i}", i, mass, tuple(row))
        for i, row in enumerate(rows)
    ]
    return make_record(
        record_id,
        "synthetic-v1",
        record_id,
        samples,
        response="path",
        support="two discrete times",
        shape="series",
        quantity="path",
        coordinates=("t1", "t2"),
    )


def test_v2_5_peak_average_order():
    rows = ((0, 2), (2, 0))
    mass = F(1, len(rows))
    ref_mean_peak = sum((mass * max(row) for row in rows), F(0))
    point_means = tuple(
        sum((mass * row[j] for row in rows), F(0))
        for j in range(2)
    )
    ref_peak_mean = max(point_means)
    assert ref_mean_peak == F(2)
    assert ref_peak_mean == F(1)

    out = paths(
        "P1", path_record("P1", rows), target="simulation"
    )
    assert out["status"] == "ok"
    assert out["mean_peak"] == ref_mean_peak == F(2)
    assert out["peak_mean"] == ref_peak_mean == F(1)
    assert out["mean_peak"] != out["peak_mean"]


def test_v2_5_pointwise_and_simultaneous_coverage_by_path():
    rows = ((2, 0), (0, 2)) + ((0, 0),) * 8
    band = ((0, 1), (0, 1))
    total = len(rows)
    mass = F(1, total)
    hits = [F(0), F(0)]
    both = F(0)
    for row in rows:
        row_hits = [
            lo <= y <= hi for y, (lo, hi) in zip(row, band, strict=True)
        ]
        for j, hit in enumerate(row_hits):
            if hit:
                hits[j] += mass
        if all(row_hits):
            both += mass
    assert tuple(hits) == (F(9, 10), F(9, 10))
    assert both == F(4, 5)

    out = paths(
        "P2",
        path_record("P2", rows),
        target="simulation",
        band=band,
    )
    assert out["status"] == "ok"
    assert out["band"] == ((F(0), F(1)), (F(0), F(1)))
    assert out["pointwise"] == (F(9, 10), F(9, 10))
    assert out["simultaneous"] == F(4, 5)
    assert out["pointwise"][0] * out["pointwise"][1] == F(81, 100)
    assert out["pointwise"][0] * out["pointwise"][1] != out["simultaneous"]


def test_v2_5_T1_F1_metadata_and_unidentified_targets():
    study = json.loads(
        (ROOT / "benchmarks" / "study.example.json").read_text(
            encoding="utf-8"
        )
    )
    records = {r["id"]: r for r in study["records"]}
    assert records["T1"]["model"] == "M3-v1"
    assert records["T1"]["shape"] == "series"
    assert records["T1"]["design"] == "ensemble"
    assert records["F1"]["model"] == "M4-v1"
    assert records["F1"]["shape"] == "field"
    assert records["F1"]["design"] == "planned"
    questions = {q["id"]: q for q in study["questions"]}
    assert "T1" in questions["Q5"]["records"]
    assert questions["Q5"]["target"] == "observation"
    assert "F1" in questions["Q6"]["records"]
    assert questions["Q6"]["target"] == "physical"

    t1 = make_record(
        "T1",
        "M3-v1",
        "C",
        [],
        response="synthetic series",
        support="two future observation times",
        design="ensemble",
        shape="series",
        quantity="Y",
        coordinates=("t1", "t2"),
    )
    out_t1 = paths("Q5", t1, target="observation")
    assert out_t1["status"] == "unidentified"
    assert set(out_t1["missing"]) >= {
        "discrepancy",
        "domain",
        "independent_reference",
        "observation_operator",
        "measurement_error",
    }
    for field in ("mean_peak", "peak_mean", "pointwise", "simultaneous"):
        assert out_t1[field] is None

    f1 = make_record(
        "F1",
        "M4-v1",
        "D",
        [],
        response="proposed field",
        support="proposed physical spatial field",
        design="planned",
        shape="field",
        quantity="field",
        coordinates=("x1", "x2"),
    )
    out_f1 = paths("Q6", f1, target="physical")
    assert out_f1["status"] == "unidentified"
    assert set(out_f1["missing"]) >= {
        "discrepancy",
        "domain",
        "independent_reference",
    }
    for field in ("mean_peak", "peak_mean", "pointwise", "simultaneous"):
        assert out_f1[field] is None
