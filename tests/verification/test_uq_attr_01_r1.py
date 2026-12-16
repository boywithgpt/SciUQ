"""Independent verification tests for UQ-ATTR-01-r1.

Expected values were derived and saved in
docs/verification/UQ-ATTR-01-r1-reference.md before inspecting the
implementation or running any code.  All checks are exact and synthetic.
"""

import sys
from fractions import Fraction as F
from pathlib import Path

import pytest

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
    source="tests/verification synthetic",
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


INPUTS = ((-1, F(1, 4)), (0, F(1, 2)), (1, F(1, 4)))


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


# ---------------------------------------------------------------------------
# 1. Single, grouped, population, and flip
# ---------------------------------------------------------------------------


def test_1_a1_single_nominal_standard_deviation_not_identifiable():
    a1, _, _, _ = build_records()
    assert a1.samples[0].values == (10,)
    out = conditional("Q1", a1)
    assert out["status"] == "nominal"
    assert out["moments"] is None
    assert out["listed"] == 1


def test_1_group_moments_and_envelope():
    _, a2, b2, _ = build_records()
    qa = conditional("QgroupA", a2)
    qb = conditional("QgroupB", b2)
    assert qa["status"] == "ok" and qb["status"] == "ok"
    assert qa["moments"] == {"mean": F(21, 2), "variance": F(9, 4)}
    assert qb["moments"] == {"mean": F(29, 2), "variance": F(9, 4)}

    out = two_groups("QgroupEnvelope", a2, b2, feasible=(F(0), F(1)))
    assert out["envelope"] == (9, 17)


def test_1_missing_weight_state():
    _, a2, b2, _ = build_records()
    out = two_groups("Qmissing", a2, b2)
    assert out["status"] == "missing_weight"
    assert out["population"] is None
    assert out["envelope"] == (9, 17)
    assert out["sensitivity"] is not None
    assert out["sensitivity"]["roots"] == {
        "center": F(1, 2),
        "radius_squared": F(7, 64),
    }
    assert out["sensitivity"]["rank"] == "conditional"


def test_1_population_exact_for_w_half_and_nine_tenths():
    _, a2, b2, _ = build_records()

    half = two_groups("Qhalf", a2, b2, w=F(1, 2))
    assert half["status"] == "ok"
    p = half["population"]
    assert p["w"] == F(1, 2)
    assert p["within"] == F(9, 4)
    assert p["between"] == F(4)
    assert p["total"] == F(25, 4)
    assert p["mean"] == F(25, 2)
    assert p["shares"] == {"within": F(9, 25), "between": F(16, 25)}
    assert p["rank"] == "between"

    nine = two_groups("Qnine", a2, b2, w=F(9, 10))
    assert nine["status"] == "ok"
    p = nine["population"]
    assert p["w"] == F(9, 10)
    assert p["within"] == F(9, 4)
    assert p["between"] == F(36, 25)
    assert p["total"] == F(369, 100)
    assert p["mean"] == F(109, 10)
    assert p["shares"] == {"within": F(25, 41), "between": F(16, 41)}
    assert p["rank"] == "within"


def test_1_flip_boundary_algebraic_identity_and_regions():
    _, a2, b2, _ = build_records()
    out = two_groups("Qboundary", a2, b2, feasible=(F(0), F(1)))
    roots = out["sensitivity"]["roots"]
    center = roots["center"]
    radius_sq = roots["radius_squared"]
    # (w - center)^2 = radius_sq is the exact quadratic for gap = between - within.
    # Here it must be 64 w^2 - 64 w + 9 = 0, whose roots are (4 +/- sqrt(7))/8.
    assert center == F(1, 2)
    assert radius_sq == F(7, 64)
    # Substitute w = c +/- r symbolically into w^2 - w + 9/64 = 0:
    # c = 1/2 gives c^2 - c + 9/64 = 1/4 - 1/2 + 9/64 = 1/64; radius_sq = 7/64.
    # For w = c +/- sqrt(radius_sq): w^2 - w = c^2 - c + radius_sq
    # = -1/4 + 7/64 = -9/64, hence 64w^2 - 64w + 9 = 0.
    assert center * center - center + radius_sq == F(-9, 64)
    assert out["sensitivity"]["gap_coefficients"] == (F(-16), F(16), F(-9, 4))

    # Exact rational points on each side of both roots.
    assert two_groups("Q1/6", a2, b2, w=F(1, 6))["population"]["rank"] == "within"
    assert two_groups("Q1/5", a2, b2, w=F(1, 5))["population"]["rank"] == "between"
    assert two_groups("Q4/5", a2, b2, w=F(4, 5))["population"]["rank"] == "between"
    assert two_groups("Q5/6", a2, b2, w=F(5, 6))["population"]["rank"] == "within"


def test_1_feasible_range_crossing_flip_not_unconditionally_ranked():
    _, a2, b2, _ = build_records()
    cross = two_groups("Qcross", a2, b2, feasible=(F(1, 10), F(1, 2)))
    assert cross["sensitivity"]["rank"] == "conditional"
    inside = two_groups("Qinside", a2, b2, feasible=(F(1, 2), F(4, 5)))
    assert inside["sensitivity"]["rank"] == "between"
    outside = two_groups("Qoutside", a2, b2, feasible=(F(9, 10), F(1)))
    assert outside["sensitivity"]["rank"] == "within"


def test_1_endpoints_and_zero_total_share_domain():
    _, a2, b2, _ = build_records()
    for w, expected_mean in ((F(0), F(29, 2)), (F(1), F(21, 2))):
        p = two_groups("Qend", a2, b2, w=w)["population"]
        assert p["mean"] == expected_mean
        assert p["within"] == F(9, 4)
        assert p["between"] == F(0)
        assert p["total"] == F(9, 4)
        assert p["shares"] == {"within": F(1), "between": F(0)}
        assert p["rank"] == "within"

    # Synthetic zero-total-variance case: shares are 0/0 and must be undefined.
    zero_a = make_record(
        "Z0A", "M0", "A", [scalar_sample("Z0A", 0, F(1), 5)]
    )
    zero_b = make_record(
        "Z0B", "M0", "B", [scalar_sample("Z0B", 0, F(1), 5)]
    )
    p = two_groups("Qzero", zero_a, zero_b, w=F(1, 2))["population"]
    assert p["total"] == F(0)
    assert p["shares"] is None
    assert p["rank"] == "tie"


# ---------------------------------------------------------------------------
# 2. Paired and confounding
# ---------------------------------------------------------------------------


def test_2_keyed_paired_difference_and_variance():
    _, a2, _, a3 = build_records()
    out = paired("Q4", a2, a3)
    assert out["status"] == "ok"
    assert out["direction"] == ("A3", "A2")
    assert sorted(out["differences"].values()) == [1, 1, 1]
    assert out["moments"] == {"mean": F(1), "variance": F(0)}


def test_2_row_order_invariance():
    _, a2, _, a3 = build_records()
    shuffled_a2 = make_record(
        "A2", "M1-v1", "A", list(reversed(a2.samples))
    )
    shuffled_a3 = make_record(
        "A3", "M2-v1", "A", [a3.samples[1], a3.samples[2], a3.samples[0]]
    )
    out = paired("Q4shuffle", shuffled_a2, shuffled_a3)
    assert out["status"] == "ok"
    assert sorted(out["differences"].values()) == [1, 1, 1]
    assert out["moments"] == {"mean": F(1), "variance": F(0)}


def test_2_removing_key_and_unmatched_key():
    _, a2, _, a3 = build_records()
    keep = [s for s in a2.samples if s.pair_key != "X:0"]
    keep_other = [s for s in a3.samples if s.pair_key != "X:0"]
    # Renormalize remaining masses so both conditional laws remain complete.
    renorm_a = [
        Sample(s.sample_id, s.x, F(1, 2), s.values, pair_key=s.pair_key)
        for s in keep
    ]
    renorm_other = [
        Sample(s.sample_id, s.x, F(1, 2), s.values, pair_key=s.pair_key)
        for s in keep_other
    ]
    ra = make_record("A2", "M1-v1", "A", renorm_a)
    ro = make_record("A3", "M2-v1", "A", renorm_other)
    out = paired("Q4drop", ra, ro)
    assert out["status"] == "ok"
    assert sorted(out["differences"].values()) == [1, 1]
    assert out["moments"] == {"mean": F(1), "variance": F(0)}

    # Removing a key on only one side must not be paired by row or zero-filled.
    partial = make_record("A3", "M2-v1", "A", renorm_other)
    unmatched = paired("Q4unmatched", a2, partial)
    assert unmatched["status"] == "unmatched_inputs"
    assert unmatched["moments"] is None
    assert unmatched["differences"] is None

    # Removing without renormalizing leaves an incomplete law.
    incomplete = paired(
        "Q4incomplete",
        make_record("A2", "M1-v1", "A", keep),
        make_record("A3", "M2-v1", "A", keep_other),
    )
    assert incomplete["status"] == "missing_conditional_law"
    assert incomplete["moments"] is None


def test_2_nested_no_common_condition_cannot_pair_or_claim_accuracy():
    _, a2, b2, _ = build_records()
    out = paired("Qnested", a2, b2)
    assert out["status"] == "no_common_condition"
    assert out["moments"] is None
    assert out["differences"] is None

    # Fully nested models/conditions (M1 only in A, M2 only in B).
    b3 = make_record(
        "B3",
        "M2-v1",
        "B",
        [
            scalar_sample("B3", x, mass, 15 + 2 * x + x * x, pair_key=f"X:{x}")
            for x, mass in INPUTS
        ],
    )
    nested = paired("Qnested2", a2, b3)
    assert nested["status"] == "no_common_condition"
    assert nested["moments"] is None
    assert nested["differences"] is None


# ---------------------------------------------------------------------------
# 3. Finite hypotheses, report loss, and evidence
# ---------------------------------------------------------------------------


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


def test_3_pre_evidence_and_four_cell_strategy_enumeration():
    _, a2, b2, _ = build_records()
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

    # Direct four-cell joint enumeration P(H, label).
    cells = {
        ("H1", "A"): F(1, 4),
        ("H2", "A"): F(9, 20),
        ("H1", "B"): F(1, 4),
        ("H2", "B"): F(1, 20),
    }
    assert sum(cells.values()) == F(1)
    assert cells[("H1", "A")] + cells[("H2", "A")] == F(7, 10)
    assert cells[("H1", "B")] + cells[("H2", "B")] == F(3, 10)

    loss = {
        ("between", "H1"): F(0),
        ("between", "H2"): F(1),
        ("within", "H1"): F(1),
        ("within", "H2"): F(0),
        ("defer", "H1"): F(3, 10),
        ("defer", "H2"): F(3, 10),
    }
    actions = ("between", "within", "defer")
    expected = {
        (a, b): F(0)
        for a in actions
        for b in actions
    }
    for (h, label), mass in cells.items():
        for a in actions:
            for b in actions:
                act = a if label == "A" else b
                expected[(a, b)] += mass * loss[(act, h)]
    assert expected[("between", "between")] == F(1, 2)
    assert expected[("between", "within")] == F(7, 10)
    assert expected[("between", "defer")] == F(123, 200)
    assert expected[("within", "between")] == F(3, 10)
    assert expected[("within", "within")] == F(1, 2)
    assert expected[("within", "defer")] == F(83, 200)
    assert expected[("defer", "between")] == F(13, 50)
    assert expected[("defer", "within")] == F(23, 50)
    assert expected[("defer", "defer")] == F(3, 10)
    assert min(expected.values()) == F(13, 50)
    assert expected[("defer", "between")] == min(expected.values())


def test_3_labels_posteriors_actions_and_value_of_information():
    _, a2, b2, _ = build_records()
    out = decision("D", a2, b2, **decision_D())
    labels = out["labels"]
    assert set(labels) == {"A", "B"}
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

    assert out["expected_risk"] == F(13, 50)
    assert out["evsi"] == F(1, 25)
    assert out["net"] == F(1, 50)
    assert out["consider"] is True


def test_3_cost_equal_to_voi_not_strictly_positive():
    _, a2, b2, _ = build_records()
    out = decision("Dcost", a2, b2, **decision_D(cost=F(1, 25)))
    assert out["evsi"] == F(1, 25)
    assert out["net"] == F(0)
    assert out["consider"] is False


def test_3_missing_prior_likelihood_or_loss_no_substitution():
    _, a2, b2, _ = build_records()

    # No prior: per-hypothesis information remains, aggregates/posteriors do not.
    no_prior = decision("Dnoprior", a2, b2, **decision_D(prior=None))
    assert no_prior["status"] == "missing_evidence"
    assert "prior" in no_prior["missing"]
    assert [h["rank"] for h in no_prior["hypotheses"]] == ["between", "within"]
    assert no_prior["current"] is None
    assert no_prior["labels"] is None
    assert no_prior["expected_risk"] is None
    assert no_prior["evsi"] is None
    assert no_prior["net"] is None
    assert no_prior["consider"] is None

    # No likelihood: pre-evidence decision remains, evidence outputs do not.
    no_like = decision("Dnolike", a2, b2, **decision_D(likelihood=None))
    assert no_like["status"] == "missing_evidence"
    assert "likelihood" in no_like["missing"]
    assert no_like["current"]["action"] == "defer"
    assert no_like["current"]["risk"] == F(3, 10)
    assert no_like["prior_mean_between"] == F(68, 25)
    assert no_like["mean_weight"] == F(7, 10)
    assert no_like["between_at_mean"] == F(84, 25)
    assert no_like["labels"] is None
    assert no_like["expected_risk"] is None
    assert no_like["evsi"] is None
    assert no_like["net"] is None
    assert no_like["consider"] is None

    # No loss: joint/posterior quantities remain, decisions do not.
    no_loss = decision("Dnoloss", a2, b2, **decision_D(losses=None))
    assert no_loss["status"] == "missing_evidence"
    assert "losses" in no_loss["missing"]
    assert no_loss["current"] is None
    assert no_loss["labels"]["A"]["probability"] == F(7, 10)
    assert no_loss["labels"]["A"]["posterior_h1"] == F(5, 14)
    assert no_loss["labels"]["A"]["report"] is None
    assert no_loss["labels"]["B"]["probability"] == F(3, 10)
    assert no_loss["labels"]["B"]["posterior_h1"] == F(5, 6)
    assert no_loss["labels"]["B"]["report"] is None
    assert no_loss["expected_risk"] is None
    assert no_loss["evsi"] is None
    assert no_loss["net"] is None
    assert no_loss["consider"] is None


# ---------------------------------------------------------------------------
# 4. Nonlinearity, no-information control, and prior change
# ---------------------------------------------------------------------------


def test_4_nonlinear_prior_mean_versus_plug_in_at_mean_weight():
    _, a2, b2, _ = build_records()
    out = decision("D", a2, b2, **decision_D())
    assert out["prior_mean_between"] == F(68, 25)
    assert out["mean_weight"] == F(7, 10)
    assert out["between_at_mean"] == F(84, 25)
    assert out["between_at_mean"] - out["prior_mean_between"] == F(16, 25)
    assert out["prior_mean_between"] < out["between_at_mean"]


def test_4_no_information_label_yields_zero_voi():
    _, a2, b2, _ = build_records()
    out = decision(
        "Dnoinfo", a2, b2, **decision_D(likelihood=(F(1, 2), F(1, 2)))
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
    assert out["net"] == F(-1, 50)
    assert out["consider"] is False


def test_4_prior_change_only_no_evidence_optimal_report():
    _, a2, b2, _ = build_records()
    out = decision(
        "Dprior", a2, b2, **decision_D(prior=F(4, 5), likelihood=None)
    )
    assert out["status"] == "missing_evidence"
    assert out["current"]["risks"] == {
        "between": F(1, 5),
        "within": F(4, 5),
        "defer": F(3, 10),
    }
    assert out["current"]["action"] == "between"
    assert out["current"]["risk"] == F(1, 5)


# ---------------------------------------------------------------------------
# 5. Two-time discrete paths
# ---------------------------------------------------------------------------


def path_record(record_id, model, condition, rows):
    mass = F(1, len(rows))
    samples = [
        Sample(f"{record_id}:{i}", i, mass, tuple(row))
        for i, row in enumerate(rows)
    ]
    return make_record(
        record_id,
        model,
        condition,
        samples,
        response="path",
        support="two discrete times",
        shape="series",
        quantity="path",
        coordinates=("t1", "t2"),
    )


def test_5_peak_average_noncommutation():
    rec = path_record("P1", "synthetic-v1", "P1", ((0, 2), (2, 0)))
    out = paths("P1", rec, target="simulation")
    assert out["status"] == "ok"
    assert out["mean_peak"] == 2
    assert out["peak_mean"] == 1
    assert out["mean_peak"] != out["peak_mean"]


def test_5_pointwise_and_simultaneous_coverage():
    rows = ((2, 0), (0, 2)) + ((0, 0),) * 8
    rec = path_record("P2", "synthetic-v1", "P2", rows)
    out = paths(
        "P2", rec, target="simulation", band=((0, 1), (0, 1))
    )
    assert out["status"] == "ok"
    assert out["band"] == ((F(0), F(1)), (F(0), F(1)))
    assert out["pointwise"] == (F(9, 10), F(9, 10))
    assert out["simultaneous"] == F(4, 5)
    # Multiplying pointwise coverages would be wrong without independence.
    assert out["pointwise"][0] * out["pointwise"][1] == F(81, 100)
    assert out["pointwise"][0] * out["pointwise"][1] != out["simultaneous"]


def test_5_t1_and_f1_unidentified_without_observation_or_physical_basis():
    t1 = make_record(
        "T1",
        "M3-v1",
        "C",
        [],
        response="Y",
        support="two future times",
        design="planned",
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
    assert out_t1["mean_peak"] is None
    assert out_t1["peak_mean"] is None
    assert out_t1["pointwise"] is None
    assert out_t1["simultaneous"] is None

    f1 = make_record(
        "F1",
        "M4-v1",
        "D",
        [],
        response="field",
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
    assert out_f1["mean_peak"] is None
    assert out_f1["peak_mean"] is None
    assert out_f1["pointwise"] is None
    assert out_f1["simultaneous"] is None
