"""Independent fix01 regression checks for UQ-MULTI-01-r2-dev01-fix01.

Supplementary expected statuses were derived and saved in
docs/verification/UQ-MULTI-01-r2-dev01-fix01-reference.md before inspecting
the revised implementation.  Exact arithmetic only; synthetic scope only.
"""

import sys
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sciuq.multi import evaluate


def check_common(res, record):
    assert res["record"] == record
    assert res["condition"] == record
    assert res["model"] == "L-v1"
    assert res["metric"] == "sobol"
    assert res["target"] == "simulation"
    assert res["scope"] == "conditional"
    assert res["inputs"] == ("X", "Z")
    assert res["unit"] == "1"
    assert res["support"] == "R"
    assert isinstance(res["response"], str) and res["response"]
    assert isinstance(res["params"], dict)
    assert isinstance(res["assumptions"], dict)


def assert_empty_failure(res, record, status, words):
    check_common(res, record)
    assert res["status"] == status, res
    assert res["values"] is None
    assert res["ranking"] is None
    reason = res["reason"]
    assert isinstance(reason, str) and reason
    low = reason.lower()
    for word in words:
        assert word.lower() in low, (word, reason)


def test_fix01_case1_Lplus_explicit_r_half_without_law():
    """Nonzero explicit r conflicts with independent sobol before missing law."""
    res = evaluate(
        "L+", "sobol", model="L-v1", target="simulation",
        scope="conditional", inputs=("X", "Z"), r=F(1, 2),
    )
    assert_empty_failure(
        res, "L+", "INCOMPATIBLE",
        words=["dependent", "independent", "sobol"],
    )
    assert res["params"]["r"] == F(1, 2)
    assert res["assumptions"]["law"] is None
    assert res["assumptions"]["basis"] is None


def test_fix01_case2_Lplus_no_r_and_no_law():
    """Neither r nor full joint law: no inference from record name."""
    res = evaluate(
        "L+", "sobol", model="L-v1", target="simulation",
        scope="conditional", inputs=("X", "Z"),
    )
    assert_empty_failure(
        res, "L+", "MISSING_EVIDENCE",
        words=["missing", "law"],
    )
    assert "r" not in res["params"]
    assert res["params"].get("r") is None
    assert res["assumptions"]["law"] is None
    assert res["assumptions"]["basis"] is None


def test_fix01_case3_L0_explicit_r_zero_without_law():
    """Zero explicit r does not establish independence without full law."""
    res = evaluate(
        "L0", "sobol", model="L-v1", target="simulation",
        scope="conditional", inputs=("X", "Z"), r=F(0),
    )
    assert_empty_failure(
        res, "L0", "MISSING_EVIDENCE",
        words=["missing", "law"],
    )
    assert res["params"]["r"] == F(0)
    assert res["assumptions"]["law"] is None
    assert res["assumptions"]["basis"] is None


def test_fix01_case4_Lplus_declared_law_and_r_half():
    """Declared stipulated law with r=1/2 is dependent -> incompatible."""
    res = evaluate(
        "L+", "sobol", model="L-v1", law="r2",
        target="simulation", scope="conditional",
        inputs=("X", "Z"), r=F(1, 2),
    )
    assert_empty_failure(
        res, "L+", "INCOMPATIBLE",
        words=["dependent", "independent", "sobol"],
    )
    assert res["params"]["r"] == F(1, 2)
    assert res["assumptions"]["law"] == "r2"
    assert res["assumptions"]["basis"] == "joint standard Gaussian"


def test_fix01_regression_declared_L0_sobol_remains_ok():
    """Original declared-law positive contract is unchanged."""
    res = evaluate(
        "L0", "sobol", model="L-v1", law="r2",
        target="simulation", scope="conditional",
        inputs=("X", "Z"),
    )
    check_common(res, "L0")
    assert res["status"] == "OK", res
    assert res["reason"] is None
    assert res["assumptions"]["law"] == "r2"
    assert res["assumptions"]["basis"] == "joint standard Gaussian"
    vals = res["values"]
    assert vals["V"] == F(5)
    assert vals["raw"] == (F(1), F(4), F(0))
    assert vals["S"] == (F(1, 5), F(4, 5))
    assert vals["S_XZ"] == F(0)
    assert vals["ST"] == (F(1, 5), F(4, 5))
    assert res["ranking"]["S"] == [["Z"], ["X"]]
    assert res["ranking"]["ST"] == [["Z"], ["X"]]
