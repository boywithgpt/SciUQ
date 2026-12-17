"""Independent verification tests for UQ-MULTI-01-r2-dev01.

Expected values were derived and saved in
docs/verification/UQ-MULTI-01-r2-dev01-reference.md before inspecting the
implementation or running any code.  All checks are exact rational/integer
arithmetic on public synthetic benchmarks; no floating point is used.
"""

import sys
from fractions import Fraction as F
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sciuq.multi import conditional_quantiles, evaluate


# ---------------------------------------------------------------------------
# helpers


def check_meta(res, record, model, metric, target="simulation",
               scope="conditional", inputs=("X", "Z"), support=None):
    assert res["record"] == record
    assert res["condition"] == record
    assert res["model"] == model
    assert res["metric"] == metric
    assert res["target"] == target
    assert res["scope"] == scope
    assert res["inputs"] == inputs
    assert res["unit"] == "1"
    assert isinstance(res["response"], str) and res["response"]
    assert isinstance(res["params"], dict)
    assert isinstance(res["assumptions"], dict)
    if support is not None:
        assert res["support"] == support


def assert_ok(res, record, model, metric, target="simulation",
              scope="conditional", inputs=("X", "Z"), support=None):
    check_meta(res, record, model, metric, target, scope, inputs, support)
    assert res["status"] == "OK", res
    assert res["reason"] is None
    assert res["assumptions"]["law"] == "r2"
    assert res["assumptions"]["basis"] is not None
    assert res["values"] is not None


def assert_fail(res, status, record, model, metric, target="simulation",
                scope="conditional", inputs=("X", "Z"), words=None):
    check_meta(res, record, model, metric, target, scope, inputs)
    assert res["status"] == status, res
    assert res["values"] is None
    assert res["ranking"] is None
    reason = res["reason"]
    assert isinstance(reason, str) and reason, res
    if words:
        low = reason.lower()
        for word in words:
            assert word.lower() in low, (word, reason)


def assert_rank(res, metric_key, expected):
    assert res["ranking"] is not None
    assert res["ranking"][metric_key] == expected


# ---------------------------------------------------------------------------
# 1. L-v1


L_CASES = [
    # record, r, V, V_X, V_Z, delta_XZ, delta_ZX, phi, phi_rank
    ("L0", F(0), F(5), F(1), F(4), (F(1), F(4)), (F(1), F(4)),
     (F(1, 5), F(4, 5)), [["Z"], ["X"]]),
    ("L+", F(1, 2), F(7), F(4), F(25, 4), (F(4), F(3)),
     (F(3, 4), F(25, 4)), (F(19, 56), F(37, 56)), [["Z"], ["X"]]),
    ("L-", F(-1, 2), F(3), F(0), F(9, 4), (F(0), F(3)),
     (F(3, 4), F(9, 4)), (F(1, 8), F(7, 8)), [["Z"], ["X"]]),
    ("L+全", F(1), F(9), F(9), F(9), (F(9), F(0)),
     (F(0), F(9)), (F(1, 2), F(1, 2)), [["X", "Z"]]),
    ("L-全", F(-1), F(1), F(1), F(1), (F(1), F(0)),
     (F(0), F(1)), (F(1, 2), F(1, 2)), [["X", "Z"]]),
]


@pytest.mark.parametrize(
    "record,r,V,Vx,Vz,dxz,dzx,phi,phi_rank", L_CASES
)
def test_group1_L_moments_shapley_sobol(
    record, r, V, Vx, Vz, dxz, dzx, phi, phi_rank
):
    base = dict(model="L-v1", law="r2", target="simulation",
                scope="conditional", inputs=("X", "Z"))
    moments = evaluate(record, "moments", **base)
    assert_ok(moments, record, "L-v1", "moments", support="R")
    assert moments["values"]["mean"] == F(0)
    assert moments["values"]["V"] == V
    assert moments["values"]["covariance"] == r
    assert moments["ranking"] is None

    shapley = evaluate(record, "shapley", **base)
    assert_ok(shapley, record, "L-v1", "shapley", support="R")
    sv = shapley["values"]
    assert sv["V"] == V
    assert sv["v_X"] == Vx
    assert sv["v_Z"] == Vz
    assert sv["delta_XZ"] == dxz
    assert sv["delta_ZX"] == dzx
    assert sv["phi"] == phi
    assert_rank(shapley, "phi", phi_rank)

    sobol = evaluate(record, "sobol", **base)
    if r == 0:
        assert_ok(sobol, record, "L-v1", "sobol", support="R")
        values = sobol["values"]
        assert values["V"] == F(5)
        assert values["raw"] == (F(1), F(4), F(0))
        assert values["S"] == (F(1, 5), F(4, 5))
        assert values["S_XZ"] == F(0)
        assert values["ST"] == (F(1, 5), F(4, 5))
        assert_rank(sobol, "S", [["Z"], ["X"]])
        assert_rank(sobol, "ST", [["Z"], ["X"]])
    else:
        assert_fail(sobol, "INCOMPATIBLE", record, "L-v1", "sobol",
                    words=["dependent", "independent"])


# ---------------------------------------------------------------------------
# 2. P-v1


P_CASES = [
    ("P0", F(0), F(4, 45), F(4, 45), F(0), F(0), F(0),
     (F(1), F(0)), (F(1), F(0))),
    ("P1", F(1), F(1, 5), F(4, 45), F(0), F(1, 9), F(5, 9),
     (F(4, 9), F(0)), (F(1), F(5, 9))),
]


@pytest.mark.parametrize(
    "record,b,V,Vx,Vz,Vint,Sint,S,ST", P_CASES
)
def test_group2_P_moments_sobol(record, b, V, Vx, Vz, Vint, Sint, S, ST):
    base = dict(model="P-v1", law="r2", target="simulation",
                scope="conditional", inputs=("X", "Z"))
    moments = evaluate(record, "moments", **base)
    support = "[0,1]" if b == 0 else "[-1/4,2]"
    assert_ok(moments, record, "P-v1", "moments", support=support)
    assert moments["values"] == {"mean": F(1, 3), "V": V}
    assert moments["ranking"] is None

    sobol = evaluate(record, "sobol", **base)
    assert_ok(sobol, record, "P-v1", "sobol", support=support)
    values = sobol["values"]
    assert values["V"] == V
    assert values["raw"] == (Vx, Vz, Vint)
    assert values["S"] == S
    assert values["S_XZ"] == Sint
    assert values["ST"] == ST
    assert_rank(sobol, "S", [["X"], ["Z"]])
    assert_rank(sobol, "ST", [["X"], ["Z"]])


# ---------------------------------------------------------------------------
# 3. T-v1


T_EXPECT = {
    "A": dict(
        q=F(1, 100),
        mean=F(53, 150), ey2=F(19, 75), var=F(2891, 22500),
        Vx=F(4, 45), Vz=F(99, 2500),
        S=(F(2000, 2891), F(891, 2891)),
        rank=[["X"], ["Z"]],
        e32=dict(pi=F(1, 100), V=F(99, 10000), vx=F(0), vz=F(99, 10000),
                 vint=F(0), S=(F(0), F(1)), Sint=F(0),
                 ST=(F(0), F(1))),
        e94=dict(pi=F(1, 200), V=F(199, 40000),
                 vx=F(1, 40000), vz=F(99, 40000), vint=F(99, 40000),
                 S=(F(1, 199), F(99, 199)), Sint=F(99, 199),
                 ST=(F(100, 199), F(198, 199))),
    ),
    "B": dict(
        q=F(1, 25),
        mean=F(31, 75), ey2=F(31, 75), var=F(1364, 5625),
        Vx=F(4, 45), Vz=F(96, 625),
        S=(F(125, 341), F(216, 341)),
        rank=[["Z"], ["X"]],
        e32=dict(pi=F(1, 25), V=F(24, 625), vx=F(0), vz=F(24, 625),
                 vint=F(0), S=(F(0), F(1)), Sint=F(0),
                 ST=(F(0), F(1))),
        e94=dict(pi=F(1, 50), V=F(49, 2500),
                 vx=F(1, 2500), vz=F(6, 625), vint=F(6, 625),
                 S=(F(1, 49), F(24, 49)), Sint=F(24, 49),
                 ST=(F(25, 49), F(48, 49))),
    ),
}


@pytest.mark.parametrize("record", ["A", "B"])
def test_group3_T_moments_sobol_events_and_point_boundaries(record):
    exp = T_EXPECT[record]
    base = dict(model="T-v1", law="r2", target="simulation",
                scope="conditional", inputs=("X", "Z"))
    support = "[0,1] U [2,3]"

    moments = evaluate(record, "moments", **base)
    assert_ok(moments, record, "T-v1", "moments", support=support)
    assert moments["values"]["mean"] == exp["mean"]
    assert moments["values"]["V"] == exp["var"]
    assert moments["ranking"] is None

    sobol = evaluate(record, "sobol", **base)
    assert_ok(sobol, record, "T-v1", "sobol", support=support)
    values = sobol["values"]
    assert values["V"] == exp["var"]
    assert values["raw"] == (exp["Vx"], exp["Vz"], F(0))
    assert values["S"] == exp["S"]
    assert values["S_XZ"] == F(0)
    assert values["ST"] == exp["S"]
    assert_rank(sobol, "S", exp["rank"])
    assert_rank(sobol, "ST", exp["rank"])

    for t, key in ((F(3, 2), "e32"), (F(9, 4), "e94")):
        events = evaluate(record, "event", t=t, **base)
        assert_ok(events, record, "T-v1", "event", support=support)
        ev = exp[key]
        vals = events["values"]
        assert vals["pi"] == ev["pi"]
        assert vals["V"] == ev["V"]
        assert vals["raw"] == (ev["vx"], ev["vz"], ev["vint"])
        assert vals["S"] == ev["S"]
        assert vals["S_XZ"] == ev["Sint"]
        assert vals["ST"] == ev["ST"]
        assert_rank(events, "S", [["Z"], ["X"]])
        assert_rank(events, "ST", [["Z"], ["X"]])

    # Point boundary checks required by group 3.
    for z in (F(1) - exp["q"], -(F(1) - exp["q"])):
        for t in (F(3, 2), F(9, 4)):
            point = evaluate(record, "point", x=F(1, 2), z=z, t=t, **base)
            assert_ok(point, record, "T-v1", "point", support=support)
            assert point["values"] == {
                "I": 0, "Y": F(1, 4), "J": 0,
            }
            assert point["ranking"] is None

    p1 = evaluate(record, "point", x=F(1, 2), z=F(1), t=F(3, 2), **base)
    assert_ok(p1, record, "T-v1", "point", support=support)
    assert p1["values"] == {"I": 1, "Y": F(9, 4), "J": 1}
    p2 = evaluate(record, "point", x=F(1, 2), z=F(1), t=F(9, 4), **base)
    assert_ok(p2, record, "T-v1", "point", support=support)
    assert p2["values"] == {"I": 1, "Y": F(9, 4), "J": 0}


# ---------------------------------------------------------------------------
# 4. T quantiles and pinball loss


T4_EXPECT = {
    "A": [
        (F(1, 2), "LOW", F(2500, 9801), F(394453, 2940300),
         F(1, 100), F(1, 8), F(365050, 394453), F(53831, 788906),
         [["X"], ["Z"]]),
        (F(39, 40), "LOW", F(4225, 4356), F(127517, 4356000),
         F(39, 2000), F(1027, 64000), F(3275, 9809),
         F(70913, 156944), [["Z"], ["X"]]),
        (F(989, 1000), "LOW", F(978121, 980100),
         F(12023273, 588060000), F(989, 50000),
         F(7212777, 1000000000), F(1979, 60785),
         F(393413921, 607850000), [["Z"], ["X"]]),
        (F(99, 100), "PLATEAU", F(1), F(99, 5000), F(99, 5000),
         F(6567, 1000000), F(0), F(401, 600), [["Z"], ["X"]]),
        (F(991, 1000), "HIGH", F(201, 100), F(363, 20000),
         F(891, 50000), F(5919243, 1000000000), F(1, 55),
         F(370629, 550000), [["Z"], ["X"]]),
    ],
    "B": [
        (F(1, 2), "LOW", F(625, 2304), F(55799, 345600),
         F(1, 25), F(1, 8), F(41975, 55799), F(12599, 55799),
         [["X"], ["Z"]]),
        (F(39, 40), "HIGH", F(137, 64), F(3347, 64000),
         F(6, 125), F(1027, 64000), F(275, 3347),
         F(2320, 3347), [["Z"], ["X"]]),
        (F(959, 1000), "LOW", F(919681, 921600),
         F(213955777, 2764800000), F(959, 12500),
         F(25675307, 1000000000), F(1919, 223103),
         F(93175631, 139439375), [["Z"], ["X"]]),
        (F(24, 25), "PLATEAU", F(1), F(48, 625), F(48, 625),
         F(392, 15625), F(0), F(101, 150), [["Z"], ["X"]]),
        (F(961, 1000), "HIGH", F(3201, 1600), F(120341, 1600000),
         F(234, 3125), F(24498773, 1000000000), F(41, 9257),
         F(3901104, 5785625), [["Z"], ["X"]]),
    ],
}


@pytest.mark.parametrize("record", ["A", "B"])
@pytest.mark.parametrize("row", range(5))
def test_group4_T_quantile_and_quantile_loss(record, row):
    (p, branch, Q, R0, RX, RZ, GX, GZ, g_rank) = T4_EXPECT[record][row]
    q = T_EXPECT[record]["q"]
    edge = F(1) - q
    base = dict(model="T-v1", law="r2", target="simulation",
                scope="conditional", inputs=("X", "Z"))
    support = "[0,1] U [2,3]"

    quant = evaluate(record, "quantile", p=p, **base)
    assert_ok(quant, record, "T-v1", "quantile", support=support)
    assert quant["values"] == {"Q": Q, "branch": branch}
    assert quant["ranking"] is None

    # Plateau left-endpoint minimality and branch side checks.
    if p < edge:
        assert Q < 1 and branch == "LOW"
    elif p == edge:
        assert Q == 1 and branch == "PLATEAU"
        q_minus = evaluate(record, "quantile", p=edge - F(1, 1000), **base)
        q_plus = evaluate(record, "quantile", p=edge + F(1, 1000), **base)
        assert q_minus["values"]["Q"] < 1
        assert q_plus["values"]["Q"] > 2
    else:
        assert Q > 2 and branch == "HIGH"

    loss = evaluate(record, "quantile_loss", p=p, **base)
    assert_ok(loss, record, "T-v1", "quantile_loss", support=support)
    vals = loss["values"]
    assert vals["Q"] == Q
    assert vals["branch"] == branch
    assert vals["R0"] == R0
    assert vals["R_X"] == RX
    assert vals["R_Z"] == RZ
    assert vals["G"] == (GX, GZ)
    assert_rank(loss, "G", g_rank)
    assert R0 >= RX and R0 >= RZ and R0 > 0

    # Conditional rules, including the p=edge left-atom case.
    offset = F(2) if p > edge else F(0)
    rules = vals["rules"]
    assert rules == {
        "x_squared_offset": int(offset),
        "z_tail_cut": edge,
        "z_offset": p ** 2,
    }
    assert conditional_quantiles(rules, F(1, 2), F(0)) == (
        F(1, 4) + offset, p ** 2,
    )
    assert conditional_quantiles(rules, F(1, 2), F(1)) == (
        F(1, 4) + offset, p ** 2 + 2,
    )
    # Strict tail boundary |z| = 1-q is not in the tail.
    for z in (edge, -edge):
        assert conditional_quantiles(rules, F(1, 2), z) == (
            F(1, 4) + offset, p ** 2,
        )
    if p == edge:
        # Plateau loss relation: conditioning on X does not lower average loss.
        assert vals["R_X"] == vals["R0"] == F(2) * q * edge
        assert vals["G"] == (F(0), GZ)
        assert offset == 0


# ---------------------------------------------------------------------------
# 5. T population mixture


MIX_CASES = [
    # w, qbar, mean, within, between, V, pi(3/2,9/4), Q, branch
    (F(49, 100), F(253, 10000), F(5759, 15000),
     F(83983, 450000), F(22491, 25000000), F(42193919, 225000000),
     (F(253, 10000), F(253, 20000)), F(128027, 64009), "HIGH"),
    (F(1, 2), F(1, 40), F(23, 60), F(8347, 45000),
     F(9, 10000), F(671, 3600),
     (F(1, 40), F(1, 80)), F(1), "PLATEAU"),
    (F(51, 100), F(247, 10000), F(5741, 15000),
     F(82957, 450000), F(22491, 25000000), F(41680919, 225000000),
     (F(247, 10000), F(247, 20000)), F(10562500, 10569001), "LOW"),
    (F(0), F(1, 25), F(31, 75), F(1364, 5625), F(0),
     F(1364, 5625), (F(1, 25), F(1, 50)), F(137, 64), "HIGH"),
    (F(1), F(1, 100), F(53, 150), F(2891, 22500), F(0),
     F(2891, 22500), (F(1, 100), F(1, 200)), F(4225, 4356), "LOW"),
]


def mixture_call(w, **overrides):
    params = dict(
        model="T-v1", law="r2", target="simulation", scope="population",
        inputs=("X", "Z"), w=w, weight_basis="C", disjoint=True,
        exhaustive=True, aligned=True,
    )
    params.update(overrides)
    return evaluate("A+B", "mixture", **params)


@pytest.mark.parametrize(
    "w,qbar,mean,within,between,V,pi,Q,branch", MIX_CASES
)
def test_group5_mixture_population(w, qbar, mean, within, between, V, pi, Q, branch):
    res = mixture_call(w)
    assert_ok(res, "A+B", "T-v1", "mixture", scope="population",
              support="[0,1] U [2,3]")
    vals = res["values"]
    assert vals["q"] == qbar
    assert vals["mean"] == mean
    assert vals["within"] == within
    assert vals["between"] == between
    assert vals["V"] == V
    assert vals["within"] + vals["between"] == vals["V"]
    assert vals["pi"] == pi
    assert vals["Q"] == Q
    assert vals["branch"] == branch
    # Population mixture must not rank inputs or raw quantities.
    assert res["ranking"] is None
    assert res["params"]["w"] == w
    assert res["assumptions"]["p"] == F(39, 40)
    assert res["assumptions"]["thresholds"] == (F(3, 2), F(9, 4))
    assert res["assumptions"]["q"] == {"A": F(1, 100), "B": F(1, 25)}

    groups = res["groups"]
    assert set(groups) == {"A", "B"}
    for name, qg in (("A", F(1, 100)), ("B", F(1, 25))):
        g = groups[name]
        assert g["moments"]["status"] == "OK"
        assert g["sobol"]["status"] == "OK"
        assert g["moments"]["values"]["mean"] == F(1, 3) + 2 * qg
        assert g["moments"]["values"]["V"] == F(4, 45) + 4 * qg * (1 - qg)
        assert g["events"][0]["values"]["pi"] == qg
        assert g["events"][1]["values"]["pi"] == qg / 2
    assert groups["A"]["quantile"]["values"] == {
        "Q": F(4225, 4356), "branch": "LOW",
    }
    assert groups["B"]["quantile"]["values"] == {
        "Q": F(137, 64), "branch": "HIGH",
    }
    if w == F(1, 2):
        # Equal-weight F(1) checks: F_g(1)=1-q_g, F_mix(1)=1-qbar.
        assert F(1) - groups["A"]["events"][0]["values"]["pi"] == F(99, 100)
        assert F(1) - groups["B"]["events"][0]["values"]["pi"] == F(24, 25)
        assert F(1) - qbar == F(39, 40)
        assert vals["Q"] == 1 and vals["branch"] == "PLATEAU"
    if w in (F(0), F(1)):
        assert vals["between"] == F(0)
        assert vals["within"] == vals["V"]


def test_group5_missing_weight_retains_group_outputs():
    res = evaluate(
        "A+B", "mixture", model="T-v1", law="r2", target="simulation",
        scope="population", inputs=("X", "Z"), weight_basis="C",
        disjoint=True, exhaustive=True, aligned=True,
    )
    assert_fail(res, "MISSING_EVIDENCE", "A+B", "T-v1", "mixture",
                scope="population", words=["missing", "w"])
    groups = res["groups"]
    assert set(groups) == {"A", "B"}
    exp = {
        "A": dict(q=F(1, 100), mean=F(53, 150), V=F(2891, 22500),
                  Q=F(4225, 4356), branch="LOW",
                  pi=(F(1, 100), F(1, 200))),
        "B": dict(q=F(1, 25), mean=F(31, 75), V=F(1364, 5625),
                  Q=F(137, 64), branch="HIGH",
                  pi=(F(1, 25), F(1, 50))),
    }
    for name, e in exp.items():
        g = groups[name]
        assert g["moments"]["status"] == "OK"
        assert g["sobol"]["status"] == "OK"
        assert g["moments"]["values"]["mean"] == e["mean"]
        assert g["moments"]["values"]["V"] == e["V"]
        assert g["events"][0]["values"]["pi"] == e["pi"][0]
        assert g["events"][1]["values"]["pi"] == e["pi"][1]
        assert g["quantile"]["values"] == {"Q": e["Q"], "branch": e["branch"]}


# ---------------------------------------------------------------------------
# 6. D-v1


@pytest.mark.parametrize("record", ["D0", "D1", "D强"])
def test_group6_D_moments(record):
    res = evaluate(record, "moments", model="D-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"))
    assert_ok(res, record, "D-v1", "moments", support="[0,1]")
    assert res["values"] == {
        "mean": F(1, 3), "V": F(4, 45), "covariance": F(0),
    }
    assert res["ranking"] is None


D_SHAP = [
    ("D0", F(0), (F(4, 45), F(0)), (F(4, 45), F(0)),
     (F(1), F(0)), [["X"], ["Z"]]),
    ("D1", F(4, 1125), (F(4, 45), F(0)), (F(32, 375), F(4, 1125)),
     (F(49, 50), F(1, 50)), [["X"], ["Z"]]),
    ("D强", F(4, 45), (F(4, 45), F(0)), (F(0), F(4, 45)),
     (F(1, 2), F(1, 2)), [["X", "Z"]]),
]


@pytest.mark.parametrize("record,Vz,dxz,dzx,phi,phi_rank", D_SHAP)
def test_group6_D_shapley(record, Vz, dxz, dzx, phi, phi_rank):
    res = evaluate(record, "shapley", model="D-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"))
    assert_ok(res, record, "D-v1", "shapley", support="[0,1]")
    vals = res["values"]
    assert vals["V"] == F(4, 45)
    assert vals["v_X"] == F(4, 45)
    assert vals["v_Z"] == Vz
    assert vals["delta_XZ"] == dxz
    assert vals["delta_ZX"] == dzx
    assert vals["phi"] == phi
    assert_rank(res, "phi", phi_rank)


def test_group6_D_sobol_applicability_and_P0_comparison():
    base = dict(model="D-v1", law="r2", target="simulation",
                scope="conditional", inputs=("X", "Z"))
    d0 = evaluate("D0", "sobol", **base)
    assert_ok(d0, "D0", "D-v1", "sobol", support="[0,1]")
    vals = d0["values"]
    assert vals["V"] == F(4, 45)
    assert vals["raw"] == (F(4, 45), F(0), F(0))
    assert vals["S"] == (F(1), F(0))
    assert vals["S_XZ"] == F(0)
    assert vals["ST"] == (F(1), F(0))
    assert_rank(d0, "S", [["X"], ["Z"]])
    assert_rank(d0, "ST", [["X"], ["Z"]])

    p0 = evaluate("P0", "sobol", model="P-v1", law="r2",
                  target="simulation", scope="conditional",
                  inputs=("X", "Z"))
    assert_ok(p0, "P0", "P-v1", "sobol", support="[0,1]")
    assert p0["values"] == d0["values"]

    for record in ("D1", "D强"):
        res = evaluate(record, "sobol", **base)
        assert_fail(res, "INCOMPATIBLE", record, "D-v1", "sobol",
                    words=["dependent", "independent"])


def test_group6_D_unknown_identifiability():
    base = dict(model="D-v1", law="r2", target="simulation",
                scope="conditional", inputs=("X", "Z"))
    moments = evaluate("D未知", "moments", **base)
    assert_ok(moments, "D未知", "D-v1", "moments", support="[0,1]")
    assert moments["values"] == {
        "mean": F(1, 3), "V": F(4, 45), "covariance": F(0),
    }

    shap = evaluate("D未知", "shapley", **base)
    check_meta(shap, "D未知", "D-v1", "shapley", support="[0,1]")
    assert shap["status"] == "UNIDENTIFIABLE", shap
    assert isinstance(shap["reason"], str) and shap["reason"]
    assert shap["ranking"] is None
    vals = shap["values"]
    assert vals["V"] == F(4, 45)
    assert vals["v_X"] == F(4, 45)
    assert vals["v_Z"] is None
    assert vals["delta_XZ"] == (F(4, 45), F(0))
    assert vals["delta_ZX"] is None
    assert vals["phi"] is None

    sobol = evaluate("D未知", "sobol", **base)
    assert_fail(sobol, "MISSING_EVIDENCE", "D未知", "D-v1", "sobol",
                words=["missing", "independence"])


# ---------------------------------------------------------------------------
# 7. Invalid / out-of-scope / incompatible / missing / unidentifiable / degenerate


@pytest.mark.parametrize("record", ["A", "B"])
def test_group7_T_event_t0_t3_degenerate_and_point_zero(record):
    base = dict(model="T-v1", law="r2", target="simulation",
                scope="conditional", inputs=("X", "Z"))
    support = "[0,1] U [2,3]"
    for t, pi in ((F(0), F(1)), (F(3), F(0))):
        res = evaluate(record, "event", t=t, **base)
        check_meta(res, record, "T-v1", "event", support=support)
        assert res["status"] == "DEGENERATE", res
        assert res["ranking"] is None
        assert "V=0" in res["reason"] or "normalization" in res["reason"]
        vals = res["values"]
        assert vals["pi"] == pi
        assert vals["V"] == F(0)
        assert vals["raw"] == (F(0), F(0), F(0))
        assert vals["S"] is None
        assert vals["S_XZ"] is None
        assert vals["ST"] is None

        point = evaluate(record, "point", x=F(0), z=F(0), t=t, **base)
        assert_ok(point, record, "T-v1", "point", support=support)
        assert point["values"] == {"I": 0, "Y": F(0), "J": 0}
        assert point["ranking"] is None

    # Raw moments remain defined independently of the degenerate event cut.
    moments = evaluate(record, "moments", **base)
    assert_ok(moments, record, "T-v1", "moments", support=support)
    assert moments["values"]["V"] == T_EXPECT[record]["var"]


@pytest.mark.parametrize("record", ["A", "B"])
@pytest.mark.parametrize("metric", ["quantile", "quantile_loss"])
@pytest.mark.parametrize("p", [F(0), F(1)])
def test_group7_quantile_domain_edges(record, metric, p):
    res = evaluate(record, metric, model="T-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"), p=p)
    assert_fail(res, "INVALID_DOMAIN", record, "T-v1", metric,
                words=["p", "outside", "(0,1)"])


@pytest.mark.parametrize("w", [F(-1, 10), F(11, 10)])
def test_group7_mixture_invalid_weight(w):
    res = mixture_call(w)
    assert_fail(res, "INVALID_DOMAIN", "A+B", "T-v1", "mixture",
                scope="population", words=["w", "outside", "[0,1]"])


def test_group7_mixture_group_anomalies():
    # Overlap: groups not disjoint -> incompatible.
    res = mixture_call(F(1, 2), disjoint=False)
    assert_fail(res, "INCOMPATIBLE", "A+B", "T-v1", "mixture",
                scope="population", words=["overlap"])
    # Missing group: not exhaustive -> incompatible.
    res = mixture_call(F(1, 2), exhaustive=False)
    assert_fail(res, "INCOMPATIBLE", "A+B", "T-v1", "mixture",
                scope="population", words=["incomplete"])
    # Unaligned units/response -> incompatible.
    res = mixture_call(F(1, 2), aligned=False)
    assert_fail(res, "INCOMPATIBLE", "A+B", "T-v1", "mixture",
                scope="population", words=["unaligned"])
    # Completeness unknown -> missing required exhaustive evidence.
    res = evaluate(
        "A+B", "mixture", model="T-v1", law="r2", target="simulation",
        scope="population", inputs=("X", "Z"), w=F(1, 2),
        weight_basis="C", disjoint=True, aligned=True,
    )
    assert_fail(res, "MISSING_EVIDENCE", "A+B", "T-v1", "mixture",
                scope="population", words=["missing", "exhaustive"])
    # Missing w -> missing required weight evidence, groups retained.
    res = evaluate(
        "A+B", "mixture", model="T-v1", law="r2", target="simulation",
        scope="population", inputs=("X", "Z"), weight_basis="C",
        disjoint=True, exhaustive=True, aligned=True,
    )
    assert_fail(res, "MISSING_EVIDENCE", "A+B", "T-v1", "mixture",
                scope="population", words=["missing", "w"])
    assert set(res["groups"]) == {"A", "B"}


def test_group7_L_domain_and_scope():
    res = evaluate("L0", "moments", model="L-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"), r=F(2))
    assert_fail(res, "INVALID_DOMAIN", "L0", "L-v1", "moments",
                words=["r", "[-1,1]"])
    res = evaluate("L0", "moments", model="L-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"), r=F(1, 3))
    assert_fail(res, "OUT_OF_SCOPE", "L0", "L-v1", "moments",
                words=["r", "unsupported"])


def test_group7_D_invalid_density():
    res = evaluate("D0", "moments", model="D-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"), d=F(3))
    assert_fail(res, "INVALID_DOMAIN", "D0", "D-v1", "moments",
                words=["d", "density"])


@pytest.mark.parametrize("target", ["physical", "observation"])
def test_group7_unsupported_targets(target):
    res = evaluate("P0", "moments", model="P-v1", law="r2",
                   target=target, scope="conditional",
                   inputs=("X", "Z"))
    assert_fail(res, "OUT_OF_SCOPE", "P0", "P-v1", "moments",
                target=target, words=["target"])


def test_group7_three_attribution_inputs_out_of_scope():
    res = evaluate("P0", "moments", model="P-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z", "S"))
    assert_fail(res, "OUT_OF_SCOPE", "P0", "P-v1", "moments",
                inputs=("X", "Z", "S"), words=["input", "dimension"])


def test_group7_only_nominal_no_input_law():
    res = evaluate("P0", "moments", model="P-v1", law="nominal",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"))
    assert_fail(res, "MISSING_EVIDENCE", "P0", "P-v1", "moments",
                words=["missing", "law"])


def test_group7_unknown_labels_and_types():
    res = evaluate("NO-SUCH", "moments", model="L-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"))
    assert_fail(res, "INVALID_DOMAIN", "NO-SUCH", "L-v1", "moments",
                words=["record"])
    res = evaluate("L0", "bogus", model="L-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"))
    assert_fail(res, "INVALID_DOMAIN", "L0", "L-v1", "bogus",
                words=["metric"])
    res = evaluate("L0", "moments", model="T-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"))
    assert_fail(res, "INVALID_DOMAIN", "L0", "T-v1", "moments",
                words=["model"])
    res = evaluate("A", "quantile", model="T-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "Z"), p="1/2")
    assert_fail(res, "INVALID_DOMAIN", "A", "T-v1", "quantile",
                words=["p", "Fraction"])
    res = evaluate("L0", "moments", model="L-v1", law="r2",
                   target="simulation", scope="conditional",
                   inputs=("X", "X"))
    assert_fail(res, "INVALID_DOMAIN", "L0", "L-v1", "moments",
                inputs=("X", "X"), words=["input"])


# ---------------------------------------------------------------------------
# 8. T-A zero_hits


@pytest.mark.parametrize(
    "t,pi,zero",
    [
        (F(3, 2), F(1, 100), F(99, 100) ** 100),
        (F(9, 4), F(1, 200), F(199, 200) ** 100),
    ],
)
def test_group8_zero_hits_iid_exact(t, pi, zero):
    res = evaluate(
        "A", "zero_hits", model="T-v1", law="r2", target="simulation",
        scope="conditional", inputs=("X", "Z"), t=t, n=100,
        design="iid_complete",
    )
    assert_ok(res, "A", "T-v1", "zero_hits", support="[0,1] U [2,3]")
    assert res["values"]["pi"] == pi
    assert res["values"]["zero"] == zero
    assert res["ranking"] is None


def test_group8_zero_hits_alternative_designs_and_limits():
    base = dict(model="T-v1", law="r2", target="simulation",
                scope="conditional", inputs=("X", "Z"), t=F(3, 2), n=100)
    res = evaluate("A", "zero_hits", design="unknown", **base)
    assert_fail(res, "MISSING_EVIDENCE", "A", "T-v1", "zero_hits",
                words=["missing", "design"])
    for design in ("quota", "correlated"):
        res = evaluate("A", "zero_hits", design=design, **base)
        assert_fail(res, "INCOMPATIBLE", "A", "T-v1", "zero_hits",
                    words=["non-independent", "design"])
    res = evaluate("A", "zero_hits", design="bad", **base)
    assert_fail(res, "INVALID_DOMAIN", "A", "T-v1", "zero_hits",
                words=["design"])
    res = evaluate(
        "A", "zero_hits", model="T-v1", law="r2", target="simulation",
        scope="conditional", inputs=("X", "Z"), t=F(0), n=100,
        design="iid_complete",
    )
    assert_fail(res, "OUT_OF_SCOPE", "A", "T-v1", "zero_hits",
                words=["t", "unsupported"])
    res = evaluate(
        "A", "zero_hits", model="T-v1", law="r2", target="simulation",
        scope="conditional", inputs=("X", "Z"), t=F(3, 2), n=99,
        design="iid_complete",
    )
    assert_fail(res, "OUT_OF_SCOPE", "A", "T-v1", "zero_hits",
                words=["n", "unsupported"])
