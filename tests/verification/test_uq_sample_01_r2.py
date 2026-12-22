"""Independent verification tests for UQ-SAMPLE-01-r2-dev01.

Expected values and criteria were derived and saved in
docs/verification/UQ-SAMPLE-01-r2-dev01-reference.md before inspecting the
implementation, examples, development tests or outputs.  Only the approved
public points of research/briefs/UQ-SAMPLE-01-r2-verification-dev01.md are used.
All assertions are exact integer/Fraction checks on public synthetic data;
no tolerance, random pass line or physical/observational inference is used.
"""

from collections import Counter
from functools import lru_cache
from fractions import Fraction as F
from math import comb
from pathlib import Path
from random import Random
import csv
import hashlib
import json
import random
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sciuq import sample as u

UNITS = ("P0", "P1", "A", "B")
TGROUPS = ("A", "B")
WEIGHTS = (F(1, 2), F(9, 10))
TAIL = {"A": F(1, 100), "B": F(1, 25)}
SUPPORT = {
    "P0": "[0,1]",
    "P1": "[-1/4,2]",
    "A": "[0,1] U [2,3]",
    "B": "[0,1] U [2,3]",
}


# ---------------------------------------------------------------------------
# independent helpers (no implementation arithmetic functions used as oracle)


def svar(values):
    n = len(values)
    assert n >= 2
    m = sum(values, F(0)) / n
    return sum((x - m) ** 2 for x in values) / (n - 1)


def scov(xs, ys):
    assert len(xs) == len(ys) >= 2
    mx = sum(xs, F(0)) / len(xs)
    my = sum(ys, F(0)) / len(ys)
    return sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / (len(xs) - 1)


def central4(raw):
    m1, m2, m3, m4 = raw[1], raw[2], raw[3], raw[4]
    return m4 - 4 * m1 * m3 + 6 * m1 * m1 * m2 - 3 * m1 ** 4


def T_cont_raw(q):
    ex = {0: F(1), 1: F(1, 3), 2: F(1, 5), 3: F(1, 7), 4: F(1, 9)}
    raw = {}
    for k in range(1, 5):
        s = ex[k]
        for j in range(1, k + 1):
            s += comb(k, j) * (2 ** j) * q * ex[k - j]
        raw[k] = s
    return raw


def make_stats(raw, pJ1=None, pJ2=None):
    mean = raw[1]
    var = raw[2] - mean * mean
    m4 = central4(raw)
    return {
        "raw": {k: raw[k] for k in range(1, 5)},
        "mean": mean,
        "var": var,
        "m4": m4,
        "pJ1": pJ1,
        "pJ2": pJ2,
    }


CONT = {
    "P0": make_stats({1: F(1, 3), 2: F(1, 5), 3: F(1, 7), 4: F(1, 9)}),
    "P1": make_stats({1: F(1, 3), 2: F(14, 45), 3: F(12, 35), 4: F(688, 1575)}),
    "A": make_stats(T_cont_raw(F(1, 100)), F(1, 100), F(1, 200)),
    "B": make_stats(T_cont_raw(F(1, 25)), F(1, 25), F(1, 50)),
}


@lru_cache(maxsize=None)
def grid_enum(m):
    """Independent exact enumeration of amplitudes, signs and T group tails."""
    d = 2 * m
    d2 = d * d
    odd = [2 * l + 1 for l in range(m)]
    out = {}
    # P0: Y = X^2; signs cancel; each magnitude probability 1/m.
    sums0 = [sum((x * x) ** k for x in odd) for k in range(1, 5)]
    raw0 = {k: F(sums0[k - 1], m * (d2 ** k)) for k in range(1, 5)}
    out["P0"] = make_stats(raw0)

    # P1: (lx,lz) and relative sign product +/- are equiprobable (2*m^2).
    sums1 = [0, 0, 0, 0]
    for xn in odd:
        for zn in odd:
            base = xn * xn
            cross = xn * zn
            for sgn in (1, -1):
                ynum = base + sgn * cross
                for k in range(1, 5):
                    sums1[k - 1] += ynum ** k
    count1 = 2 * m * m
    raw1 = {k: F(sums1[k - 1], count1 * (d2 ** k)) for k in range(1, 5)}
    out["P1"] = make_stats(raw1)

    # T A/B: enumerate X and Z magnitudes; signs do not affect X^2, |Z| or Y.
    for g in TGROUPS:
        q = TAIL[g]
        zq, qq = q.denominator, q.numerator
        zhits = [zn * zq > d * (zq - qq) for zn in odd]  # |Z| > 1-q strict
        sums = [0, 0, 0, 0]
        hits1 = hits2 = 0
        count = m * m
        for xn in odd:
            for j, zn in enumerate(odd):
                hit = 1 if zhits[j] else 0
                ynum = xn * xn + (2 * d2 if hit else 0)
                for k in range(1, 5):
                    sums[k - 1] += ynum ** k
                if hit:
                    hits1 += 1
                    if 4 * ynum > 9 * d2:
                        hits2 += 1
        raw = {k: F(sums[k - 1], count * (d2 ** k)) for k in range(1, 5)}
        out[g] = make_stats(raw, F(hits1, count), F(hits2, count))
    return out


def grid(m):
    ans = grid_enum(m)
    # Independent anchors cross-check the enumeration helper itself.
    if m == 2:
        assert ans["P0"]["mean"] == F(5, 16)
        assert ans["P0"]["var"] == F(1, 16)
        assert ans["P0"]["m4"] == F(1, 256)
    if m == 32:
        assert ans["A"]["pJ1"] == 0 and ans["A"]["pJ2"] == 0
        assert ans["B"]["pJ1"] == F(1, 32) and ans["B"]["pJ2"] == F(1, 64)
        assert ans["A"]["m4"] == ans["P0"]["m4"] == F(18516290793, 1099511627776)
    if m == 100:
        assert ans["A"]["pJ1"] == F(1, 100) and ans["A"]["pJ2"] == F(1, 200)
        assert ans["B"]["pJ1"] == F(1, 25) and ans["B"]["pJ2"] == F(1, 50)
        assert ans["P0"]["mean"] == F(13333, 40000)
    return ans


def stat_set(m, model):
    return CONT[model] if m is None else grid(m)[model]


def plan_I(cond, n, m=None, **kw):
    return u.Plan(design="I", n=n, condition=cond, m=m, basis="verify-r2", **kw)


def plan_M(w, n, m=None, **kw):
    return u.Plan(design="M", n=n, w=w, m=m, basis="verify-r2",
                  source="verify-weight-basis", **kw)


def plan_fixed(design, w, n, m=None, **kw):
    return u.Plan(design=design, n=n, w=w, m=m, basis="verify-r2",
                  source="verify-weight-basis", **kw)


def expect_ok(item, expected=None):
    assert item.status == "OK", (item, item.reason)
    assert isinstance(item.reason, str) and item.reason == ""
    assert type(item.value) in (int, F)  # exclude bool, float, Decimal, str
    if expected is not None:
        assert item.value == expected, (item.value, expected)
    assert item.target == "simulation"
    assert item.unit == "1"
    return item.value


def expect_fail(item, status):
    assert item.status == status, (item.status, status, item.reason)
    assert item.value is None, item
    assert isinstance(item.reason, str) and item.reason
    return item


def check_I_reference(ref, model, n, m=None):
    st = stat_set(m, model)
    expect_ok(ref[f"{model}.Y"], st["mean"])
    expect_ok(ref[f"{model}.V"], st["var"])
    expect_ok(ref[f"{model}.m4"], st["m4"])
    expect_ok(ref["batch.units"], n)
    expect_ok(ref[f"{model}.W.Y"], st["var"] / n)
    expect_ok(ref[f"{model}.W.V"],
              (st["m4"] - F(n - 3, n - 1) * st["var"] ** 2) / n)
    if model in TGROUPS:
        for f, p in (("J1", st["pJ1"]), ("J2", st["pJ2"])):
            expect_ok(ref[f"{model}.{f}"], p)
            expect_ok(ref[f"{model}.W.{f}"], p * (1 - p) / n)
            expect_ok(ref[f"{model}.miss.{f}"], (1 - p) ** n)


def check_M_reference(ref, w, n, m=None):
    sa, sb = stat_set(m, "A"), stat_set(m, "B")
    raw = {k: w * sa["raw"][k] + (1 - w) * sb["raw"][k] for k in range(1, 5)}
    mix = make_stats(raw)
    p1 = w * sa["pJ1"] + (1 - w) * sb["pJ1"]
    p2 = w * sa["pJ2"] + (1 - w) * sb["pJ2"]
    expect_ok(ref["pop.Y"], mix["mean"])
    expect_ok(ref["pop.V"], mix["var"])
    expect_ok(ref["pop.m4"], mix["m4"])
    expect_ok(ref["batch.units"], n)
    expect_ok(ref["pop.W.Y"], mix["var"] / n)
    expect_ok(ref["pop.W.V"],
              (mix["m4"] - F(n - 3, n - 1) * mix["var"] ** 2) / n)
    for f, p in (("J1", p1), ("J2", p2)):
        expect_ok(ref[f"pop.{f}"], p)
        expect_ok(ref[f"pop.W.{f}"], p * (1 - p) / n)
        expect_ok(ref[f"pop.miss.{f}"], (1 - p) ** n)


def check_fixed_reference(ref, design, w, n, m=None):
    assert n % 2 == 0
    size = n // 2
    sa, sb = stat_set(m, "A"), stat_set(m, "B")
    p0 = stat_set(m, "P0")  # Var(X^2) = P0 var
    for g, st in (("A", sa), ("B", sb)):
        expect_ok(ref[f"{g}.Y"], st["mean"])
        expect_ok(ref[f"{g}.V"], st["var"])
        expect_ok(ref[f"{g}.m4"], st["m4"])
        expect_ok(ref[f"{g}.W.Y"], st["var"] / size)
        expect_ok(ref[f"{g}.W.V"],
                  (st["m4"] - F(size - 3, size - 1) * st["var"] ** 2) / size)
        for f, p in (("J1", st["pJ1"]), ("J2", st["pJ2"])):
            expect_ok(ref[f"{g}.{f}"], p)
            expect_ok(ref[f"{g}.W.{f}"], p * (1 - p) / size)
            expect_ok(ref[f"{g}.miss.{f}"], (1 - p) ** size)
    covY = p0["var"] + 4 * sa["pJ1"] * (1 - sb["pJ1"]) if design == "C" else F(0)
    expect_ok(ref["pair.cov.Y"], covY)
    expect_ok(ref["D.Y"], sb["mean"] - sa["mean"])
    expect_ok(ref["D.W.Y"],
              (sa["var"] + sb["var"] - 2 * covY) / size)
    expect_ok(ref["pop.Y"], w * sa["mean"] + (1 - w) * sb["mean"])
    expect_ok(ref["pop.W.Y"],
              (w * w * sa["var"] + (1 - w) ** 2 * sb["var"]
               + 2 * w * (1 - w) * covY) / size)
    expect_ok(ref["batch.units"], size if design == "C" else n)
    for f, pa, pb in (("J1", sa["pJ1"], sb["pJ1"]),
                      ("J2", sa["pJ2"], sb["pJ2"])):
        va, vb = pa * (1 - pa), pb * (1 - pb)
        cov = pa * (1 - pb) if design == "C" else F(0)
        expect_ok(ref[f"pair.cov.{f}"], cov)
        expect_ok(ref[f"D.{f}"], pb - pa)
        expect_ok(ref[f"D.W.{f}"], (va + vb - 2 * cov) / size)
        expect_ok(ref[f"pop.{f}"], w * pa + (1 - w) * pb)
        expect_ok(ref[f"pop.W.{f}"],
                  (w * w * va + (1 - w) ** 2 * vb
                   + 2 * w * (1 - w) * cov) / size)
        miss = (1 - pb) ** size if design == "C" else ((1 - pa) * (1 - pb)) ** size
        expect_ok(ref[f"pop.miss.{f}"], miss)


def ref_y(group, x, z):
    if group == "P0":
        return x * x
    if group == "P1":
        return x * x + x * z
    assert group in TGROUPS
    return x * x + (2 if abs(z) > 1 - TAIL[group] else 0)


def ref_events(y):
    return int(2 * y > 3), int(4 * y > 9)


def draw_coord(rng, m):
    sign = rng.randrange(2)
    l = rng.randrange(m)
    a = F(2 * l + 1, 2 * m)
    return -a if sign == 0 else a


def independent_generate(plan, seed, r=0):
    rng = Random(seed)
    m = plan.m
    rows = []
    if plan.design == "I":
        for _ in range(plan.n):
            x = draw_coord(rng, m)
            z = draw_coord(rng, m)
            rows.append((plan.condition, x, z, ref_y(plan.condition, x, z), None))
    elif plan.design == "M":
        threshold = 5 if plan.w == F(1, 2) else 9
        for _ in range(plan.n):
            digit = rng.randrange(10)
            g = "A" if digit < threshold else "B"
            x = draw_coord(rng, m)
            z = draw_coord(rng, m)
            rows.append((g, x, z, ref_y(g, x, z), None))
    elif plan.design == "S":
        for i in range(plan.n):
            g = "A" if i < plan.n // 2 else "B"
            x = draw_coord(rng, m)
            z = draw_coord(rng, m)
            rows.append((g, x, z, ref_y(g, x, z), None))
    elif plan.design == "C":
        for i in range(plan.n // 2):
            x = draw_coord(rng, m)
            z = draw_coord(rng, m)
            for g in ("A", "B"):
                rows.append((g, x, z, ref_y(g, x, z), i))
    else:
        raise AssertionError(plan.design)
    return rows


# ---------------------------------------------------------------------------
# group 1: continuous I four conditions and M two weights


def test_group1_continuous_I_moments_variances_and_n2_direct():
    for model in UNITS:
        for n in (2, 100, 400):
            ref = u.reference(plan_I(model, n))
            check_I_reference(ref, model, n)
            if n == 2:
                st = CONT[model]
                expect_ok(ref[f"{model}.W.V"],
                          (st["m4"] + st["var"] ** 2) / 2)
        # n=2 direct squared-difference check on a valid two-row fixture
        if model == "P0":
            rows = [(0, F(0), F(0), F(0)), (1, F(1), F(0), F(1))]
        elif model == "P1":
            rows = [(0, F(0), F(0), F(0)),
                    (1, F(1, 2), F(1), F(3, 4))]
        else:
            rows = [(0, F(0), F(0), F(0)), (1, F(1), F(1), F(3))]
        batch = u.Batch(plan_I(model, 2), tuple(
            u.Row(k, model, x, z, ref_y(model, x, z)) for k, x, z, _ in rows))
        sm = u.summarize(batch)
        y0, y1 = [ref_y(model, x, z) for _, x, z, _ in rows]
        mean = (y0 + y1) / 2
        v = (y0 - y1) ** 2 / 2
        expect_ok(sm[f"{model}.Y"], mean)
        expect_ok(sm[f"{model}.V"], v)
        expect_ok(sm[f"{model}.W.Y"], v / 2)
        expect_ok(sm["batch.units"], 2)


def test_group1_budget_comparison_100_vs_400():
    for model in UNITS:
        r100 = u.reference(plan_I(model, 100))
        r400 = u.reference(plan_I(model, 400))
        st = CONT[model]
        expect_ok(r100[f"{model}.W.Y"], st["var"] / 100)
        expect_ok(r400[f"{model}.W.Y"], st["var"] / 400)
        assert r100[f"{model}.W.Y"].value == 4 * r400[f"{model}.W.Y"].value
        expect_ok(r100[f"{model}.W.V"],
                  (st["m4"] - F(97, 99) * st["var"] ** 2) / 100)
        expect_ok(r400[f"{model}.W.V"],
                  (st["m4"] - F(397, 399) * st["var"] ** 2) / 400)


def test_group1_continuous_M_two_weights():
    expected_specific = {
        (F(1, 2), 100): (F(23, 60), F(671, 3600), F(1, 40), F(1, 80)),
        (F(9, 10), 100): (F(539, 1500), F(315479, 2250000),
                          F(13, 1000), F(13, 2000)),
    }
    for w in WEIGHTS:
        for n in (2, 100, 400):
            ref = u.reference(plan_M(w, n))
            check_M_reference(ref, w, n)
            if n == 2:
                # direct two-observation formula for mixture m4/var
                sa, sb = CONT["A"], CONT["B"]
                raw = {k: w * sa["raw"][k] + (1 - w) * sb["raw"][k]
                       for k in range(1, 5)}
                mix = make_stats(raw)
                expect_ok(ref["pop.W.V"],
                          (mix["m4"] + mix["var"] ** 2) / 2)
        for n, (mu, var, p1, p2) in [(100, expected_specific[w, 100])]:
            ref = u.reference(plan_M(w, n))
            expect_ok(ref["pop.Y"], mu)
            expect_ok(ref["pop.V"], var)
            expect_ok(ref["pop.J1"], p1)
            expect_ok(ref["pop.J2"], p2)


# ---------------------------------------------------------------------------
# group 2: P0 exact arithmetic, reorder, single, m=2 enumeration and input types


def p0_rows(spec, keys=None):
    if keys is None:
        keys = list(range(len(spec)))
    return tuple(
        u.Row(k, "P0", x, z, ref_y("P0", x, z))
        for k, (x, z) in zip(keys, spec)
    )


def test_group2_p0_hand_rows_and_reorder_and_equal_values():
    spec = [(F(0), F(0)), (F(1, 2), F(0)), (F(1), F(0))]
    rows = p0_rows(spec)
    sm = u.summarize(u.Batch(plan_I("P0", 3), rows))
    expect_ok(sm["P0.Y"], F(5, 12))
    expect_ok(sm["P0.V"], F(13, 48))
    expect_ok(sm["P0.Y2"], F(17, 48))
    expect_ok(sm["P0.W.Y"], F(13, 144))
    expect_ok(sm["batch.units"], 3)
    expect_ok(sm["P0.desc.Y"], F(5, 12))
    assert sm["P0.desc.Y"].flags == ("DESCRIPTIVE_ONLY",)
    assert sm.counts == {"P0": 3}

    # Reordered rows retain keys and every statistic.
    reordered = tuple(reversed(rows))
    sm2 = u.summarize(u.Batch(plan_I("P0", 3), reordered, 3, 99))
    for key in ("P0.Y", "P0.V", "P0.Y2", "P0.W.Y", "P0.desc.Y"):
        assert sm2[key].status == sm[key].status == "OK"
        assert sm2[key].value == sm[key].value

    # Different keys, equal coordinates/values are not deduplicated.
    same = tuple(u.Row(k, "P0", F(1, 2), F(1, 3), F(1, 4)) for k in (5, 9, 12))
    sm3 = u.summarize(u.Batch(plan_I("P0", 3), same))
    expect_ok(sm3["P0.Y"], F(1, 4))
    expect_ok(sm3["P0.V"], F(0))
    expect_ok(sm3["P0.Y2"], F(1, 16))
    expect_ok(sm3["batch.units"], 3)
    assert sm3.counts == {"P0": 3}


def test_group2_single_row_point_vs_variance_dependent():
    batch = u.Batch(plan_I("P0", 1), (u.Row(0, "P0", F(1, 2), F(0), F(1, 4)),))
    sm = u.summarize(batch)
    expect_ok(sm["P0.Y"], F(1, 4))
    expect_ok(sm["P0.Y2"], F(1, 16))
    expect_ok(sm["P0.desc.Y"], F(1, 4))
    expect_fail(sm["P0.V"], "MISSING_EVIDENCE")
    expect_fail(sm["P0.W.Y"], "MISSING_EVIDENCE")
    ref = u.reference(plan_I("P0", 1))
    expect_ok(ref["P0.Y"], F(1, 3))
    expect_ok(ref["P0.V"], F(4, 45))
    expect_ok(ref["P0.m4"], F(16, 945))
    expect_ok(ref["P0.W.Y"], F(4, 45))  # theoretical Var(mean) for n=1
    expect_fail(ref["P0.W.V"], "MISSING_EVIDENCE")


def test_group2_exact_fractions_and_strict_input_types():
    # Equivalent exact fractions accepted; value reduces to 1/4.
    rows = (u.Row(0, "P0", F(2, 4), F(0), F(1, 4)),)
    sm = u.summarize(u.Batch(plan_I("P0", 1), rows))
    expect_ok(sm["P0.Y"], F(1, 4))
    # Equivalent supported weight 2/4 accepted as 1/2.
    r_eq = u.reference(plan_M(F(2, 4), 2))
    check_M_reference(r_eq, F(1, 2), 2)

    # Floats, bools and numeric strings are rejected by strict native types.
    with pytest.raises(ValueError):
        u.response("P0", 0.0, 0)
    with pytest.raises(ValueError):
        u.response("P0", 0.9, 0)
    with pytest.raises(ValueError):
        u.response("P0", True, 0)
    with pytest.raises(ValueError):
        u.response("P0", "0", 0)
    with pytest.raises(ValueError):
        u.events(F(3, 2))  # not in either support interval [0,1] or [2,3]

    # Coordinate 0.0 float in a row -> INVALID_DOMAIN.
    bad_row = u.Row(0, "P0", 0.0, F(0), F(0))
    sm_bad = u.summarize(u.Batch(plan_I("P0", 1), (bad_row,)))
    expect_fail(sm_bad["P0.Y"], "INVALID_DOMAIN")
    expect_fail(sm_bad["P0.desc.Y"], "INVALID_DOMAIN")

    # Float and invalid weight -> INVALID_DOMAIN; bool/string counts -> INVALID.
    for w_bad in (0.9, True, "1/2"):
        ref_bad = u.reference(plan_M(w_bad, 2))
        expect_fail(ref_bad["pop.Y"], "INVALID_DOMAIN")
    for n_bad in (True, "2", 0, -2):
        ref_n = u.reference(plan_I("P0", n_bad))
        expect_fail(ref_n["P0.Y"], "INVALID_DOMAIN")
        expect_fail(ref_n["batch.units"], "INVALID_DOMAIN")
    # Seed/batch index bools are invalid in generation/audit.
    sm_rbad = u.summarize(u.Batch(plan_I("P0", 1), (u.Row(0, "P0", F(0), F(0), F(0)),),
                                  r=True))
    expect_fail(sm_rbad["P0.Y"], "INVALID_DOMAIN")


def test_group2_m2_all_ordered_inputs_equal_weight():
    ref = u.reference(plan_I("P0", 2, m=2))
    expect_ok(ref["P0.Y"], F(5, 16))
    expect_ok(ref["P0.V"], F(1, 16))
    expect_ok(ref["P0.m4"], F(1, 256))
    expect_ok(ref["P0.W.Y"], F(1, 32))       # Var(sample mean), n=2
    expect_ok(ref["P0.W.V"], F(1, 256))      # (mu4 + var^2)/2
    expect_ok(ref["batch.units"], 2)
    # m=2 is enumeration only, not a formal generation grid.
    rej = u.generate(u.Plan(design="I", n=2, condition="P0", m=2,
                            basis="verify-r2"), 1, 0)
    assert isinstance(rej, u.Item)
    assert rej.status == "OUT_OF_SCOPE" and rej.value is None

    # Explicit 16 ordered (X,Z) grid points at m=2: integer-scaled internal
    # accumulation must agree with direct Fraction enumeration.
    mags = (F(1, 4), F(3, 4))
    values = [-mags[1], -mags[0], mags[0], mags[1]]
    rows = []
    key = 0
    for x in values:
        for z in values:
            rows.append(u.Row(key, "P0", x, z, x * x))
            key += 1
    sm = u.summarize(u.Batch(plan_I("P0", 16, m=2), tuple(rows)))
    expect_ok(sm["P0.Y"], F(5, 16))
    expect_ok(sm["P0.Y2"], F(41, 256))
    expect_ok(sm["P0.V"], F(1, 15))  # 16/15 * population variance 1/16
    expect_ok(sm["P0.W.Y"], F(1, 240))


# ---------------------------------------------------------------------------
# group 3: T rows/events, all-miss, grid-min magnitudes, support diagnostics


def test_group3_T_rows_and_events():
    for g in TGROUPS:
        q = TAIL[g]
        coords = [(F(0), F(0)), (F(1), 1 - q), (F(1, 2), F(1)), (F(1), F(1))]
        ys = [F(0), F(1), F(9, 4), F(3)]
        evs = [(0, 0), (0, 0), (1, 0), (1, 1)]
        rows = []
        for i, ((x, z), y, ev) in enumerate(zip(coords, ys, evs)):
            assert u.response(g, x, z) == y == ref_y(g, x, z)
            assert u.events(y) == ev == ref_events(y)
            rows.append(u.Row(i, g, x, z, y))
        sm = u.summarize(u.Batch(plan_I(g, 4), tuple(rows)))
        expect_ok(sm[f"{g}.Y"], F(25, 16))
        expect_ok(sm[f"{g}.V"], F(113, 64))
        expect_ok(sm[f"{g}.Y2"], F(241, 64))
        expect_ok(sm[f"{g}.W.Y"], F(113, 256))
        expect_ok(sm[f"{g}.K.J1"], 2)
        expect_ok(sm[f"{g}.J1"], F(1, 2))
        expect_ok(sm[f"{g}.s2.J1"], F(1, 3))
        expect_ok(sm[f"{g}.W.J1"], F(1, 12))
        expect_ok(sm[f"{g}.K.J2"], 1)
        expect_ok(sm[f"{g}.J2"], F(1, 4))
        expect_ok(sm[f"{g}.s2.J2"], F(1, 4))
        expect_ok(sm[f"{g}.W.J2"], F(1, 16))
        expect_ok(sm[f"{g}.zero.J1"], 0)
        expect_ok(sm[f"{g}.zero.J2"], 0)
        assert sm[f"{g}.K.J1"].flags == ()
        assert sm[f"{g}.K.J2"].flags == ()


def test_group3_first_two_rows_and_distinct_keys_same_values():
    for g in TGROUPS:
        q = TAIL[g]
        rows = (u.Row(0, g, F(0), F(0), F(0)),
                u.Row(1, g, F(1), 1 - q, F(1)))
        plan = plan_I(g, 2)
        sm = u.summarize(u.Batch(plan, rows))
        expect_ok(sm[f"{g}.Y"], F(1, 2))
        expect_ok(sm[f"{g}.V"], F(1, 2))
        expect_ok(sm[f"{g}.W.Y"], F(1, 4))
        for ev in ("J1", "J2"):
            expect_ok(sm[f"{g}.K.{ev}"], 0)
            expect_ok(sm[f"{g}.zero.{ev}"], 1)
            assert "NO_HITS" in sm[f"{g}.K.{ev}"].flags
            assert "NO_HITS" in sm[f"{g}.zero.{ev}"].flags
        comp = u.compare(sm, u.targets(plan))
        for ev in ("J1", "J2"):
            assert comp[f"{g}.zero.{ev}"].value == 1
            assert "SAMPLING_ZERO" in comp[f"{g}.zero.{ev}"].flags

    # Two distinct keys with identical coordinates (1,1) and Y=3.
    rows = (u.Row(7, "A", F(1), F(1), F(3)),
            u.Row(3, "A", F(1), F(1), F(3)))
    sm = u.summarize(u.Batch(plan_I("A", 2), rows))
    expect_ok(sm["A.Y"], F(3))
    expect_ok(sm["A.V"], F(0))
    expect_ok(sm["A.Y2"], F(9))
    for ev in ("J1", "J2"):
        expect_ok(sm[f"A.K.{ev}"], 2)
        expect_ok(sm[f"A.zero.{ev}"], 0)
        assert "ALL_HITS" in sm[f"A.K.{ev}"].flags
        assert "ALL_HITS" in sm[f"A.zero.{ev}"].flags


def test_group3_all_miss_continuous_I_and_M():
    rows_base = [u.Row(k, "A", F(1, 3), F(0), F(1, 9)) for k in range(100)]
    for g in TGROUPS:
        rows = [u.Row(k, g, F(1, 3), F(0), F(1, 9)) for k in range(100)]
        plan = plan_I(g, 100)
        sm = u.summarize(u.Batch(plan, tuple(rows)))
        ref = u.reference(plan)
        for ev in ("J1", "J2"):
            expect_ok(sm[f"{g}.K.{ev}"], 0)
            expect_ok(sm[f"{g}.zero.{ev}"], 1)
            assert "NO_HITS" in sm[f"{g}.K.{ev}"].flags
            p = F(1, 100) if (g, ev) == ("A", "J1") else (
                F(1, 200) if g == "A" else (F(1, 25) if ev == "J1" else F(1, 50)))
            expect_ok(ref[f"{g}.miss.{ev}"], (1 - p) ** 100)
        comp = u.compare(sm, u.targets(plan))
        for ev in ("J1", "J2"):
            assert "SAMPLING_ZERO" in comp[f"{g}.zero.{ev}"].flags

    # M with both groups drawn still follows the M mixture design.
    rows = []
    for k in range(100):
        g = "A" if k < 50 else "B"
        rows.append(u.Row(k, g, F(1, 3), F(0), F(1, 9)))
    for w in WEIGHTS:
        plan = plan_M(w, 100)
        sm = u.summarize(u.Batch(plan, tuple(rows)))
        for ev in ("J1", "J2"):
            expect_ok(sm[f"pop.K.{ev}"], 0)
            expect_ok(sm[f"pop.zero.{ev}"], 1)
            assert "NO_HITS" in sm[f"pop.K.{ev}"].flags
        comp = u.compare(sm, u.targets(plan))
        for ev in ("J1", "J2"):
            assert "SAMPLING_ZERO" in comp[f"pop.zero.{ev}"].flags


def test_group3_A_grid_min_magnitude_rows():
    for m, y in ((100, F(1, 40000)), (32, F(1, 4096))):
        a0 = F(1, 2 * m)
        rows = (u.Row(11, "A", a0, a0, y),
                u.Row(22, "A", -a0, -a0, y))
        sm = u.summarize(u.Batch(plan_I("A", 2, m=m), rows))
        expect_ok(sm["A.Y"], y)
        expect_ok(sm["A.V"], F(0))
        expect_ok(sm["A.Y2"], y * y)
        expect_ok(sm["A.W.Y"], F(0))
        expect_ok(sm["A.K.J1"], 0)
        expect_ok(sm["A.K.J2"], 0)
        assert "NO_HITS" in sm["A.K.J1"].flags


def test_group3_support_and_zero_count_diagnostics():
    assert u.t_support_diagnostic() == "IMPOSSIBLE_EVENT"
    assert u.zero_reason() == "UNRESOLVED"
    assert u.zero_reason(empty_support=True) == "IMPOSSIBLE_EVENT"
    assert u.zero_reason(miss=F(1, 2)) == "SAMPLING_ZERO"
    assert u.zero_reason(miss=F(1), continuous_miss=F(1, 2)) == "GRID_EXCLUSION"
    assert u.zero_reason(miss=None, continuous_miss=F(1, 2)) == "UNRESOLVED"
    for bad in (F(0), F(-1, 2), F(3, 2), 0.5):
        with pytest.raises(ValueError):
            u.zero_reason(miss=bad)
    # m=32 A grid excludes I/J1/J2 although continuous allows them.
    rows = tuple(u.Row(k, "A", F(1, 64), F(1, 64), F(1, 4096)) for k in range(2))
    plan = plan_I("A", 2, m=32)
    sm = u.summarize(u.Batch(plan, rows))
    comp = u.compare(sm, u.targets(plan))
    for ev in ("J1", "J2"):
        expect_ok(sm[f"A.zero.{ev}"], 1)
        assert "GRID_EXCLUSION" in comp[f"A.zero.{ev}"].flags


# ---------------------------------------------------------------------------
# group 4: continuous T N=100 M/S/C two weights and paired difference/bias


def test_group4_T_reference_M_S_C_both_weights():
    for w in WEIGHTS:
        for n in (100,):
            check_M_reference(u.reference(plan_M(w, n)), w, n)
            for design in ("S", "C"):
                check_fixed_reference(
                    u.reference(plan_fixed(design, w, n)), design, w, n)
    # Exact anchors derived before implementation.
    for w, c_w, s_w in (
        (F(1, 2), F(563, 180000), F(8347, 4500000)),
        (F(9, 10), F(291179, 112500000), F(239627, 112500000)),
    ):
        rc = u.reference(plan_fixed("C", w, 100))
        rs = u.reference(plan_fixed("S", w, 100))
        expect_ok(rc["pop.W.Y"], c_w)
        expect_ok(rs["pop.W.Y"], s_w)
        expect_ok(rc["D.W.Y"], F(291, 125000))
        expect_ok(rs["D.W.Y"], F(8347, 1125000))
        expect_ok(rc["pair.cov.Y"], F(716, 5625))
        expect_ok(rc["pair.cov.J1"], F(6, 625))
        expect_ok(rc["pair.cov.J2"], F(49, 10000))
        expect_ok(rc["pop.miss.J1"], (F(24, 25)) ** 50)
        expect_ok(rc["pop.miss.J2"], (F(49, 50)) ** 50)
        expect_ok(rs["pop.miss.J1"], (F(99, 100) * F(24, 25)) ** 50)
        expect_ok(rs["pop.miss.J2"], (F(199, 200) * F(49, 50)) ** 50)


def test_group4_C_direct_paired_difference_and_wrong_quota_bias():
    # Two paired inputs: D = 0 then 2; direct difference mean/variance.
    rows = (
        u.Row(0, "A", F(0), F(0), F(0), 0),
        u.Row(1, "B", F(0), F(0), F(0), 0),
        u.Row(2, "A", F(1), F(49, 50), F(1), 1),
        u.Row(3, "B", F(1), F(49, 50), F(3), 1),
    )
    plan = plan_fixed("C", F(1, 2), 4)
    sm = u.summarize(u.Batch(plan, rows))
    expect_ok(sm["D.Y"], F(1))
    expect_ok(sm["D.W.Y"], F(1))  # D=[0,2], s_D^2=2, /k=2 ->1
    expect_ok(sm["pair.n"], 2)
    expect_ok(sm["batch.units"], 2)

    # Incorrect equal fixed-quota mix (1/2,1/2) vs approved w=9/10.
    r_half = u.reference(plan_M(F(1, 2), 100))
    r_nine = u.reference(plan_M(F(9, 10), 100))
    expect_ok(r_half["pop.Y"], F(23, 60))
    assert r_half["pop.Y"].value - r_nine["pop.Y"].value == F(3, 125)
    assert r_half["pop.J2"].value - r_nine["pop.J2"].value == F(3, 500)
    assert r_half["pop.J1"].value - r_nine["pop.J1"].value == F(3, 250)


# ---------------------------------------------------------------------------
# group 5: exact four-pair C fixture, reverse keys, S arithmetic fixture


def group5_C_batch(reverse_B=False, pairless=False):
    coords = [(F(0), F(0)), (F(1, 2), F(1)),
              (F(1), F(49, 50)), (F(1), F(1))]
    arows, brows = [], []
    for i, (x, z) in enumerate(coords):
        pair = None if pairless else i
        arows.append(u.Row(i, "A", x, z, ref_y("A", x, z), pair))
        brows.append(u.Row(4 + i, "B", x, z, ref_y("B", x, z), pair))
    if reverse_B:
        brows = list(reversed(brows))
    plan = plan_fixed("C", F(1, 2), 8)
    return plan, tuple(arows + brows)


def group5_S_batch():
    coords = [(F(0), F(0)), (F(1, 2), F(1)),
              (F(1), F(49, 50)), (F(1), F(1))]
    rows = []
    for i, (x, z) in enumerate(coords):
        rows.append(u.Row(i, "A", x, z, ref_y("A", x, z)))
        rows.append(u.Row(4 + i, "B", x, z, ref_y("B", x, z)))
    return plan_fixed("S", F(1, 2), 8), tuple(rows)


def check_group5_common_C(sm):
    # rows
    expect_ok(sm["A.Y"], F(25, 16))
    expect_ok(sm["B.Y"], F(33, 16))
    expect_ok(sm["A.V"], F(113, 64))
    expect_ok(sm["B.V"], F(129, 64))
    expect_ok(sm["A.W.Y"], F(113, 256))
    expect_ok(sm["B.W.Y"], F(129, 256))
    expect_ok(sm["D.Y"], F(1, 2))
    expect_ok(sm["pop.Y"], F(29, 16))
    expect_ok(sm["pair.cov.Y"], F(89, 64))
    expect_ok(sm["D.W.Y"], F(1, 4))
    expect_ok(sm["pop.W.Y"], F(105, 256))
    expect_ok(sm["D.correction"], F(0))
    assert "NEGATIVE_CORRECTION" not in sm["D.correction"].flags
    expect_ok(sm["pop.V"], F(121, 64))
    expect_ok(sm["pop.V_alt"], F(121, 64))
    assert "NEGATIVE_CORRECTION" not in sm["pop.V"].flags
    expect_ok(sm["pair.n"], 4)
    expect_ok(sm["batch.units"], 4)
    # events: direct per-pair weighted sums and differences
    evA = {"J1": [F(0), F(1), F(0), F(1)],
           "J2": [F(0), F(0), F(0), F(1)]}
    evB = {"J1": [F(0), F(1), F(1), F(1)],
           "J2": [F(0), F(0), F(1), F(1)]}
    for ev in ("J1", "J2"):
        a, b = evA[ev], evB[ev]
        w = F(1, 2)
        s_pair = [w * x + (1 - w) * y for x, y in zip(a, b)]
        d_pair = [y - x for x, y in zip(a, b)]
        expect_ok(sm[f"A.{ev}"], sum(a, F(0)) / 4)
        expect_ok(sm[f"B.{ev}"], sum(b, F(0)) / 4)
        expect_ok(sm[f"D.{ev}"], sum(b, F(0)) / 4 - sum(a, F(0)) / 4)
        expect_ok(sm[f"pop.{ev}"], sum(s_pair, F(0)) / 4)
        expect_ok(sm[f"pair.cov.{ev}"], scov(a, b))
        expect_ok(sm[f"D.W.{ev}"], svar(d_pair) / 4)
        expect_ok(sm[f"pop.W.{ev}"], svar(s_pair) / 4)
        expect_ok(sm[f"A.K.{ev}"], int(sum(a)))
        expect_ok(sm[f"B.K.{ev}"], int(sum(b)))
    expect_ok(sm["pop.J1"], F(5, 8))
    expect_ok(sm["pop.J2"], F(3, 8))
    expect_ok(sm["pop.W.J1"], F(11, 192))
    expect_ok(sm["pop.W.J2"], F(11, 192))
    expect_ok(sm["D.W.J1"], F(1, 16))
    expect_ok(sm["D.W.J2"], F(1, 16))


def test_group5_C_four_pairs_exact_and_reverse_B_keys():
    plan, rows = group5_C_batch()
    sm = u.summarize(u.Batch(plan, rows))
    check_group5_common_C(sm)

    plan2, rows_rev = group5_C_batch(reverse_B=True)
    sm_rev = u.summarize(u.Batch(plan2, rows_rev))
    check_group5_common_C(sm_rev)
    # every item identical under B row reversal because keys are retained
    for key, item in sm.items.items():
        assert key in sm_rev.items
        assert sm_rev.items[key].value == item.value
        assert sm_rev.items[key].status == item.status
        assert sm_rev.items[key].flags == item.flags


def test_group5_S_arithmetic_fixture_and_negative_correction():
    plan, rows = group5_S_batch()
    sm = u.summarize(u.Batch(plan, rows))
    expect_ok(sm["A.Y"], F(25, 16))
    expect_ok(sm["B.Y"], F(33, 16))
    expect_ok(sm["A.V"], F(113, 64))
    expect_ok(sm["B.V"], F(129, 64))
    expect_ok(sm["D.Y"], F(1, 2))
    expect_ok(sm["pop.Y"], F(29, 16))
    expect_ok(sm["pair.cov.Y"], F(0))
    assert sm["pair.cov.Y"].flags == ("DESIGN_ZERO",)
    expect_ok(sm["D.W.Y"], F(121, 128))
    expect_ok(sm["pop.W.Y"], F(121, 512))
    expect_ok(sm["D.correction"], F(-89, 128))
    assert "NEGATIVE_CORRECTION" in sm["D.correction"].flags
    expect_ok(sm["pop.V"], F(879, 512))
    expect_ok(sm["pop.V_alt"], F(879, 512))
    assert "NEGATIVE_CORRECTION" in sm["pop.V"].flags
    assert "NEGATIVE_CORRECTION" in sm["pop.V_alt"].flags
    # negative value preserved (not truncated)
    assert sm["D.correction"].value < 0
    # events direct independent check for S (unweighted group variance sum)
    expect_ok(sm["pop.J1"], F(5, 8))
    expect_ok(sm["pop.J2"], F(3, 8))
    expect_ok(sm["D.J1"], F(1, 4))
    expect_ok(sm["D.J2"], F(1, 4))


# ---------------------------------------------------------------------------
# group 6: grid m=32,100 targets, designs, precision, MSE decomposition


def test_group6_grid_I_targets_and_precision():
    for m in (32, 100):
        for model in UNITS:
            ref = u.reference(plan_I(model, 100, m=m))
            check_I_reference(ref, model, 100, m=m)
            st = grid(m)[model]
            if model in ("P0", "P1"):
                # only Y fields exist for P-v1
                assert f"{model}.m4" in ref
            if model in TGROUPS:
                expect_ok(ref[f"{model}.J1"], st["pJ1"])
                expect_ok(ref[f"{model}.J2"], st["pJ2"])
    # anchors from independent enumeration
    expect_ok(u.reference(plan_I("A", 100, m=32))["A.m4"],
              F(18516290793, 1099511627776))
    expect_ok(u.reference(plan_I("A", 100, m=32))["A.J1"], 0)
    expect_ok(u.reference(plan_I("B", 100, m=32))["B.J1"], F(1, 32))
    expect_ok(u.reference(plan_I("B", 100, m=32))["B.J2"], F(1, 64))
    expect_ok(u.reference(plan_I("A", 100, m=100))["A.J2"], F(1, 200))


def test_group6_grid_M_S_C_both_weights_and_miss():
    for m in (32, 100):
        for w in WEIGHTS:
            check_M_reference(u.reference(plan_M(w, 100, m=m)), w, 100, m=m)
            for design in ("S", "C"):
                check_fixed_reference(
                    u.reference(plan_fixed(design, w, 100, m=m)),
                    design, w, 100, m=m)
    # m=32 grid exclusion propagates to fixed and mixture designs
    r = u.reference(plan_fixed("S", F(1, 2), 100, m=32))
    expect_ok(r["pop.miss.J1"], (F(1) * F(31, 32)) ** 50)
    expect_ok(r["pop.miss.J2"], (F(1) * F(63, 64)) ** 50)
    rc = u.reference(plan_fixed("C", F(1, 2), 100, m=32))
    expect_ok(rc["pop.miss.J1"], F(31, 32) ** 50)
    expect_ok(rc["pop.miss.J2"], F(63, 64) ** 50)
    rm = u.reference(plan_M(F(1, 2), 100, m=32))
    expect_ok(rm["pop.J1"], F(1, 64))
    expect_ok(rm["pop.J2"], F(1, 128))


def test_group6_grid_mse_decomposition_and_m32_special():
    # m=32 A and P0 fourth central moments, and A J2 MSE vs continuous.
    ag = u.reference(plan_I("A", 100, m=32))
    ac = u.reference(plan_I("A", 100))
    pg = u.reference(plan_I("P0", 100, m=32))
    pc = u.reference(plan_I("P0", 100))
    expect_ok(ag["A.m4"])
    expect_ok(pg["P0.m4"])
    assert ag["A.m4"].value == pg["P0.m4"].value == F(18516290793, 1099511627776)
    expect_ok(ag["A.m4"], F(18516290793, 1099511627776))
    expect_ok(ac["A.m4"], F(226500833, 1181250000))
    expect_ok(pc["P0.m4"], F(16, 945))
    assert ag["A.m4"].value - ac["A.m4"].value == \
        -F(14197995692826167963, 81174881894400000000)
    assert pg["P0.m4"].value - pc["P0.m4"].value == \
        -F(94291245031, 1039038488248320)

    plan = plan_I("A", 100, m=32)
    laws = u.targets(plan)
    expect_ok(laws.grid["A.J2"], F(0))
    expect_ok(laws.continuous["A.J2"], F(1, 200))
    expect_ok(laws.decomposition["A.grid_bias.J2"], F(-1, 200))
    expect_ok(laws.decomposition["A.mse_cont.J2"], F(1, 40000))
    # direct reference difference test for m4 bias
    assert ag["A.m4"].value - ac["A.m4"].value == \
        laws.grid["A.m4"].value - laws.continuous["A.m4"].value

    # m=100 Y mean bias and two event biases
    for model in ("A", "B"):
        p = plan_I(model, 100, m=100)
        laws = u.targets(p)
        expect_ok(laws.decomposition[f"{model}.grid_bias.Y"], F(-1, 120000))
        expect_ok(laws.decomposition[f"{model}.grid_bias.J1"], F(0))
        expect_ok(laws.decomposition[f"{model}.grid_bias.J2"], F(0))
        grid_w = laws.grid[f"{model}.W.Y"].value
        expect_ok(laws.decomposition[f"{model}.mse_cont.Y"],
                  grid_w + F(1, 120000) ** 2)
    # m=32 B biases
    lb = u.targets(plan_I("B", 100, m=32))
    expect_ok(lb.decomposition["B.grid_bias.J1"], F(-7, 800))
    expect_ok(lb.decomposition["B.grid_bias.J2"], F(-7, 1600))


def expected_estimands(p):
    if p.design in ("S", "C"):
        scopes = ("A", "B", "pop", "D")
    elif p.condition is not None:
        scopes = (p.condition,)
    else:
        scopes = ("pop",)
    fields = ("Y",) if p.condition in ("P0", "P1") else ("Y", "J1", "J2")
    for g in scopes:
        for f in fields:
            yield g, f
        if g != "D":
            yield g, "V"


def test_group6_all_designs_mse_decomposition_consistency():
    plans = [
        plan_I("P0", 100, m=32), plan_I("P1", 100, m=100),
        plan_I("A", 100, m=32), plan_I("B", 100, m=100),
        plan_M(F(1, 2), 100, m=32),
        plan_M(F(9, 10), 100, m=100),
        plan_fixed("S", F(1, 2), 100, m=32),
        plan_fixed("C", F(9, 10), 100, m=100),
    ]
    for p in plans:
        laws = u.targets(p)
        for g, f in expected_estimands(p):
            key = f"{g}.{f}"
            cont_item = laws.continuous[key]
            grid_item = laws.grid[key]
            bias_item = laws.decomposition[f"{g}.grid_bias.{f}"]
            mse_item = laws.decomposition[f"{g}.mse_cont.{f}"]
            if cont_item.status != "OK" or grid_item.status != "OK":
                continue
            expect_ok(bias_item, grid_item.value - cont_item.value)
            wkey = f"{g}.W.{f}"
            w_item = laws.grid.get(wkey)
            if w_item is not None and w_item.status == "OK":
                expect_ok(mse_item, w_item.value + bias_item.value ** 2)
            else:
                expect_fail(mse_item, "OUT_OF_SCOPE")


# ---------------------------------------------------------------------------
# group 7: missing evidence, conflicts, invalid inputs, scope, retention


def group5_C_plan(**changes):
    kw = dict(design="C", n=8, w=F(1, 2), m=None,
              basis="verify-r2", source="verify-weight-basis")
    kw.update(changes)
    return u.Plan(**kw)


def base_C_rows():
    return group5_C_batch()[1]


def test_group7_remove_weight_source_and_design():
    rows = base_C_rows()
    # baseline all OK
    sm0 = u.summarize(u.Batch(group5_C_plan(), rows))
    expect_ok(sm0["pop.Y"], F(29, 16))
    expect_ok(sm0["pop.V"], F(121, 64))

    # (a) remove w
    p = group5_C_plan(w=None)
    sm = u.summarize(u.Batch(p, rows))
    for key, val in (("A.Y", F(25, 16)), ("B.Y", F(33, 16)),
                     ("A.W.Y", F(113, 256)), ("B.W.Y", F(129, 256)),
                     ("pair.cov.Y", F(89, 64)), ("D.Y", F(1, 2)),
                     ("D.W.Y", F(1, 4)), ("D.correction", F(0)),
                     ("pop.K.J1", 5), ("pop.K.J2", 3)):
        expect_ok(sm[key], val)
    for key in ("pop.Y", "pop.W.Y", "pop.W.J1", "pop.W.J2", "pop.V", "pop.V_alt"):
        expect_fail(sm[key], "MISSING_EVIDENCE")
    expect_ok(sm["batch.units"], 4)

    # (b) remove weight source/basis while retaining w
    p = group5_C_plan(source=None)
    sm = u.summarize(u.Batch(p, rows))
    expect_ok(sm["pair.cov.Y"], F(89, 64))
    expect_ok(sm["D.Y"], F(1, 2))
    for key in ("pop.Y", "pop.W.Y", "pop.V"):
        expect_fail(sm[key], "MISSING_EVIDENCE")

    # (c) remove design basis; design remains C but evidence absent
    p = group5_C_plan(basis=None)
    sm = u.summarize(u.Batch(p, rows))
    expect_fail(sm["A.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["B.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["D.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["pop.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["pair.cov.Y"], "MISSING_EVIDENCE")
    # descriptive counts/means retained only as descriptions
    expect_ok(sm["A.desc.Y"], F(25, 16))
    expect_ok(sm["pop.K.J1"], 5)

    # (d) remove design completely -> descriptive counts/means only
    p = group5_C_plan(design=None)
    sm = u.summarize(u.Batch(p, rows))
    assert sm["A.desc.Y"].status == "OK"
    expect_ok(sm["A.desc.Y"], F(25, 16))
    assert sm["A.desc.Y"].flags == ("DESCRIPTIVE_ONLY",)
    expect_ok(sm["pop.desc.Y"], F(29, 16))
    expect_ok(sm["pop.K.J1"], 5)
    expect_fail(sm["A.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["pop.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["pop.W.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["D.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["A.V"], "MISSING_EVIDENCE")


def test_group7_pair_key_missing_and_coordinate_conflict():
    plan = group5_C_plan()
    # lost pairing keys: marginals and point estimates remain; paired precision gone
    _, rows_pairless = group5_C_batch(pairless=True)
    sm = u.summarize(u.Batch(plan, rows_pairless))
    for key, val in (("A.Y", F(25, 16)), ("B.Y", F(33, 16)),
                     ("A.V", F(113, 64)), ("B.V", F(129, 64)),
                     ("A.W.Y", F(113, 256)), ("B.W.Y", F(129, 256)),
                     ("D.Y", F(1, 2)), ("pop.Y", F(29, 16)),
                     ("A.K.J1", 2), ("B.K.J1", 3)):
        expect_ok(sm[key], val)
    for key in ("pair.cov.Y", "pair.cov.J1", "D.W.Y", "D.W.J1",
                "pop.W.Y", "pop.W.J1", "D.correction", "pop.V",
                "pop.V_alt", "pair.n"):
        expect_fail(sm[key], "MISSING_EVIDENCE")

    # same pair key but coordinates inconsistent while each row's Y matches
    # its own coordinate.  Only valid marginal descriptions survive.
    rows = list(base_C_rows())
    rows[5] = u.Row(5, "B", F(1), F(0), F(1), 1)  # pair 1 B coordinate changed
    rows = tuple(rows)
    sm = u.summarize(u.Batch(plan, rows))
    expect_ok(sm["A.desc.Y"], F(25, 16))
    expect_ok(sm["B.desc.Y"], F(7, 4))
    # counts are valid marginal descriptions, but inferential items conflict
    expect_ok(sm["A.K.J1"], 2)
    expect_ok(sm["B.K.J1"], 2)
    for key in ("A.Y", "B.Y", "A.V", "B.V", "A.W.Y", "B.W.Y",
                "pair.cov.Y", "D.Y", "D.W.Y", "pop.Y", "pop.W.Y",
                "D.correction", "pop.V"):
        expect_fail(sm[key], "INCOMPATIBLE")

    # superpose missing w: conflict has priority over missing evidence
    p_no_w = group5_C_plan(w=None)
    sm2 = u.summarize(u.Batch(p_no_w, rows))
    expect_fail(sm2["A.Y"], "INCOMPATIBLE")
    expect_fail(sm2["D.Y"], "INCOMPATIBLE")
    expect_fail(sm2["pop.Y"], "INCOMPATIBLE")
    expect_ok(sm2["A.desc.Y"], F(25, 16))


def test_group7_M_all_A_complete_and_deleted_row():
    rows = tuple(u.Row(k, "A", F(1, 2), F(0), F(1, 4)) for k in range(100))
    plan = plan_M(F(9, 10), 100)
    sm = u.summarize(u.Batch(plan, rows))
    expect_ok(sm["pop.Y"], F(1, 4))
    expect_ok(sm["pop.V"], F(0))
    expect_ok(sm["pop.W.Y"], F(0))
    expect_ok(sm["pop.K.J1"], 0)
    expect_ok(sm["pop.K.J2"], 0)
    assert "NO_HITS" in sm["pop.K.J1"].flags
    assert "SINGLE_GROUP_DRAW" in sm["pop.Y"].flags
    assert "SINGLE_GROUP_DRAW" in sm["pop.V"].flags
    expect_ok(sm["batch.units"], 100)
    assert sm.counts == {"A": 100, "B": 0}
    # M does not estimate between-group difference
    expect_fail(sm["D.Y"], "OUT_OF_SCOPE")

    # delete one planned row: incomplete batch, no valid inference/no all-miss
    sm_del = u.summarize(u.Batch(plan, rows[:-1]))
    expect_fail(sm_del["pop.Y"], "MISSING_EVIDENCE")
    expect_fail(sm_del["pop.W.Y"], "MISSING_EVIDENCE")
    expect_fail(sm_del["pop.K.J1"], "MISSING_EVIDENCE")
    expect_fail(sm_del["batch.units"], "MISSING_EVIDENCE")
    assert "NO_HITS" not in sm_del["pop.K.J1"].flags
    expect_ok(sm_del["pop.desc.Y"], F(1, 4))


def test_group7_S_and_C_planned_50_missing_B():
    for design in ("S", "C"):
        rows = []
        for k in range(50):
            rows.append(u.Row(k, "A", F(1, 2), F(0), F(1, 4),
                              k if design == "C" else None))
        plan = plan_fixed(design, F(1, 2), 100)
        sm = u.summarize(u.Batch(plan, tuple(rows)))
        expect_ok(sm["A.Y"], F(1, 4))
        expect_ok(sm["A.V"], F(0))
        expect_ok(sm["A.K.J1"], 0)
        expect_fail(sm["B.Y"], "MISSING_EVIDENCE")
        expect_fail(sm["D.Y"], "MISSING_EVIDENCE")
        expect_fail(sm["pop.Y"], "MISSING_EVIDENCE")
        expect_fail(sm["pop.W.Y"], "MISSING_EVIDENCE")
        expect_fail(sm["pop.K.J1"], "MISSING_EVIDENCE")
        expect_fail(sm["pair.cov.Y"], "MISSING_EVIDENCE")


def test_group7_group_definition_insufficient_sample_and_selective_failure():
    # incomplete group definition (not a partition)
    plan = plan_fixed("S", F(1, 2), 8, partition_ok=False)
    _, rows = group5_S_batch()
    sm = u.summarize(u.Batch(plan, rows))
    expect_ok(sm["A.Y"], F(25, 16))
    expect_ok(sm["B.Y"], F(33, 16))
    expect_fail(sm["pop.Y"], "INCOMPATIBLE")
    expect_fail(sm["pop.W.Y"], "INCOMPATIBLE")
    expect_fail(sm["pop.V"], "INCOMPATIBLE")

    # S and C with one row per group: separate point estimates from variances
    for design in ("S", "C"):
        rows = (
            u.Row(0, "A", F(0), F(0), F(0), 0 if design == "C" else None),
            u.Row(1, "B", F(0), F(0), F(0), 0 if design == "C" else None),
        )
        plan = plan_fixed(design, F(1, 2), 2)
        sm = u.summarize(u.Batch(plan, rows))
        expect_ok(sm["A.Y"], F(0))
        expect_ok(sm["B.Y"], F(0))
        expect_ok(sm["D.Y"], F(0))
        expect_ok(sm["pop.Y"], F(0))
        for key in ("A.V", "B.V", "A.W.Y", "B.W.Y", "D.W.Y",
                    "pop.W.Y", "pair.cov.Y", "pop.V"):
            expect_fail(sm[key], "MISSING_EVIDENCE")
        # event point counts still available; event sample variances are not
        expect_ok(sm["A.K.J1"], 0)
        expect_ok(sm["pop.K.J1"], 0)
        expect_fail(sm["A.s2.J1"], "MISSING_EVIDENCE")

    # selective failure in group A affects A and batch, not independent B
    plan, rows = group5_C_batch()
    batch = u.Batch(plan, rows, failures=(u.Failure(99, "A", "selective failure"),))
    sm = u.summarize(batch)
    expect_fail(sm["A.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["A.K.J1"], "MISSING_EVIDENCE")
    expect_ok(sm["B.Y"], F(33, 16))
    expect_ok(sm["B.K.J1"], 3)
    expect_fail(sm["D.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["pop.Y"], "MISSING_EVIDENCE")
    expect_fail(sm["pair.cov.Y"], "MISSING_EVIDENCE")
    assert sm.failures and sm.failures[0].group == "A"


def test_group7_unknown_nominal_dependence_shared_unit_support():
    _, rows = group5_C_batch()
    # unknown design and nominal design: descriptive counts/means only
    for design in ("unknown", "nominal"):
        p = group5_C_plan(design=design)
        sm = u.summarize(u.Batch(p, tuple(rows)))
        expect_ok(sm["A.desc.Y"], F(25, 16))
        expect_ok(sm["B.desc.Y"], F(33, 16))
        expect_ok(sm["pop.desc.Y"], F(29, 16))
        assert sm["A.desc.Y"].flags == ("DESCRIPTIVE_ONLY",)
        expect_ok(sm["pop.K.J1"], 5)
        expect_fail(sm["A.Y"], "MISSING_EVIDENCE")
        expect_fail(sm["pop.Y"], "MISSING_EVIDENCE")
        expect_fail(sm["pop.W.Y"], "MISSING_EVIDENCE")
        expect_fail(sm["D.Y"], "MISSING_EVIDENCE")

    # dependent data forcibly labelled iid -> INCOMPATIBLE
    rows_i = (u.Row(0, "P0", F(0), F(0), F(0)),
              u.Row(1, "P0", F(1), F(0), F(1)))
    p_dep = u.Plan(design="I", n=2, condition="P0", m=None,
                   basis="verify-r2", dependent=True)
    sm_dep = u.summarize(u.Batch(p_dep, rows_i))
    expect_fail(sm_dep["P0.Y"], "INCOMPATIBLE")
    expect_ok(sm_dep["P0.desc.Y"], F(1, 2))
    expect_fail(u.reference(p_dep)["P0.Y"], "INCOMPATIBLE")

    # S with known shared inputs -> INCOMPATIBLE
    p_shared = plan_fixed("S", F(1, 2), 8, shared=True)
    _, rows_s = group5_S_batch()
    sm_shared = u.summarize(u.Batch(p_shared, rows_s))
    expect_fail(sm_shared["A.Y"], "INCOMPATIBLE")
    expect_fail(sm_shared["pop.Y"], "INCOMPATIBLE")
    expect_ok(sm_shared["A.desc.Y"], F(25, 16))

    # unit or support mismatch -> INCOMPATIBLE, no inferential values
    for kw in ({"unit": "kg"}, {"support_ok": False}):
        p = plan_I("P0", 2, **kw)
        sm_bad = u.summarize(u.Batch(p, rows_i))
        expect_fail(sm_bad["P0.Y"], "INCOMPATIBLE")
        expect_fail(sm_bad["batch.units"], "INCOMPATIBLE")
        expect_ok(sm_bad["P0.desc.Y"], F(1, 2))
        expect_fail(u.reference(p)["P0.Y"], "INCOMPATIBLE")


def test_group7_duplicate_key_probability_budget_scope_cases():
    rows_i = (u.Row(0, "P0", F(0), F(0), F(0)),
              u.Row(0, "P0", F(1), F(0), F(1)))
    sm = u.summarize(u.Batch(plan_I("P0", 2), rows_i))
    expect_fail(sm["P0.Y"], "INVALID_DOMAIN")
    expect_fail(sm["P0.desc.Y"], "INVALID_DOMAIN")
    expect_fail(sm["batch.units"], "INVALID_DOMAIN")

    # illegal probability w outside [0,1]
    for w in (F(-1, 10), F(3, 2)):
        p = plan_M(w, 8)
        rows_m = (u.Row(0, "A", F(1, 3), F(0), F(1, 9)),)
        sm_bad = u.summarize(u.Batch(p, rows_m))
        expect_fail(sm_bad["pop.Y"], "INVALID_DOMAIN")
        expect_fail(u.reference(p)["pop.Y"], "INVALID_DOMAIN")

    # negative/zero budget and odd S/C quota
    for n in (-4, 0):
        p = plan_I("P0", n)
        expect_fail(u.reference(p)["P0.Y"], "INVALID_DOMAIN")
        expect_fail(u.reference(p)["batch.units"], "INVALID_DOMAIN")
    for design in ("S", "C"):
        p = plan_fixed(design, F(1, 2), 9)
        expect_fail(u.reference(p)["pop.Y"], "INVALID_DOMAIN")
        expect_fail(u.reference(p)["batch.units"], "INVALID_DOMAIN")

    # legal but unsupported weight -> OUT_OF_SCOPE (before missing source)
    for source in ("verify-weight-basis", None):
        p = u.Plan(design="M", n=8, w=F(1, 3), m=None,
                   basis="verify-r2", source=source)
        expect_fail(u.reference(p)["pop.Y"], "OUT_OF_SCOPE")

    # non-simulation target -> OUT_OF_SCOPE for all simulation results
    p = plan_I("P0", 2, target="physical")
    rows2 = (u.Row(0, "P0", F(0), F(0), F(0)),
             u.Row(1, "P0", F(1), F(0), F(1)))
    sm_t = u.summarize(u.Batch(p, rows2))
    expect_fail(sm_t["P0.Y"], "OUT_OF_SCOPE")
    expect_fail(sm_t["P0.desc.Y"], "OUT_OF_SCOPE")
    expect_fail(u.reference(p)["P0.Y"], "OUT_OF_SCOPE")
    gen = u.generate(plan_I("P0", 2, m=32, target="physical"), 1, 0)
    assert isinstance(gen, u.Item)
    assert gen.status == "OUT_OF_SCOPE" and gen.value is None


# ---------------------------------------------------------------------------
# group 8: PRNG replay, configurations, seeds, repeats, read-only results


def test_group8_cell_configs_seed_formula_budget_and_thresholds():
    expected_configs = [
        ("I", "P0", None, 100), ("I", "P1", None, 100),
        ("I", "A", None, 100), ("I", "B", None, 100),
        ("M", None, F(1, 2), 100), ("M", None, F(9, 10), 100),
        ("S", None, F(1, 2), 100), ("S", None, F(9, 10), 100),
        ("C", None, F(1, 2), 100), ("C", None, F(9, 10), 100),
        ("I", "A", None, 32),
    ]
    budgets = (100, 400, 1600)
    seeds = []
    total_eval = 0
    for i, (d, cond, w, m) in enumerate(expected_configs):
        for j, n in enumerate(budgets):
            p = u.cell(i, j)
            assert (p.design, p.condition, p.w, p.m, p.n) == (d, cond, w, m, n)
            assert p.target == "simulation" and p.unit == "1"
            assert p.basis and (p.source if w is not None else True)
            cell_seeds = [u.seed_for(i, j, r) for r in range(100)]
            assert all(type(s) is int for s in cell_seeds)
            assert cell_seeds == [1700000 + 10000 * i + 1000 * j + r
                                  for r in range(100)]
            seeds.extend(cell_seeds)
            total_eval += 100 * n
    assert len(seeds) == 3300 and len(set(seeds)) == 3300
    assert total_eval == 2310000
    assert min(seeds) == 1700000 and max(seeds) == 1802099
    for bad in ((11, 0, 0), (0, 3, 0), (0, 0, -1), (0, 0, 100)):
        with pytest.raises(ValueError):
            u.seed_for(*bad)

    # threshold adjacent integers (strict < threshold chooses A)
    assert u.label(F(1, 2), 4) == "A"
    assert u.label(F(1, 2), 5) == "B"
    assert u.label(F(9, 10), 8) == "A"
    assert u.label(F(9, 10), 9) == "B"
    for w, digit in ((F(1, 2), -1), (F(1, 2), 10), (F(1, 3), 4),
                     (F(1, 2), True)):
        with pytest.raises(ValueError):
            u.label(w, digit)

    # actual M stream with first randrange(10) on both sides of thresholds
    def first_seed(target_digit):
        s = 1700000
        while True:
            if Random(s).randrange(10) == target_digit:
                return s
            s += 1

    for w, target_digit, expected_group in (
        (F(1, 2), 4, "A"), (F(1, 2), 5, "B"),
        (F(9, 10), 8, "A"), (F(9, 10), 9, "B"),
    ):
        seed = first_seed(target_digit)
        p = plan_M(w, 2, m=100)
        b = u.generate(p, seed, 0)
        exp = independent_generate(p, seed, 0)
        assert b.rows[0].group == expected_group == exp[0][0]
        assert (b.rows[0].x, b.rows[0].z, b.rows[0].y) == exp[0][1:4]


def check_batch_summary_from_rows(p, batch, sm):
    rows = list(batch.rows)
    ys = [r.y for r in rows]
    has_events = p.condition not in ("P0", "P1")
    if p.design == "I":
        g = p.condition
        n = len(ys)
        expect_ok(sm[f"{g}.Y"], sum(ys, F(0)) / n)
        expect_ok(sm[f"{g}.Y2"], sum((y * y for y in ys), F(0)) / n)
        if n >= 2:
            expect_ok(sm[f"{g}.V"], svar(ys))
            expect_ok(sm[f"{g}.W.Y"], svar(ys) / n)
        if has_events:
            for field, idx in (("J1", 0), ("J2", 1)):
                hits = [F(ref_events(y)[idx]) for y in ys]
                k = int(sum(hits, F(0)))
                expect_ok(sm[f"{g}.K.{field}"], k)
                expect_ok(sm[f"{g}.{field}"], F(k, n))
                if n >= 2:
                    expect_ok(sm[f"{g}.s2.{field}"], svar(hits))
                    expect_ok(sm[f"{g}.W.{field}"], svar(hits) / n)
    elif p.design == "M":
        n = len(ys)
        mean = sum(ys, F(0)) / n
        expect_ok(sm["pop.Y"], mean)
        expect_ok(sm["pop.Y2"], sum((y * y for y in ys), F(0)) / n)
        if n >= 2:
            expect_ok(sm["pop.V"], svar(ys))
            expect_ok(sm["pop.W.Y"], svar(ys) / n)
        for field, idx in (("J1", 0), ("J2", 1)):
            hits = [F(ref_events(y)[idx]) for y in ys]
            k = int(sum(hits, F(0)))
            expect_ok(sm[f"pop.K.{field}"], k)
            expect_ok(sm[f"pop.{field}"], F(k, n))
            if n >= 2:
                expect_ok(sm[f"pop.s2.{field}"], svar(hits))
                expect_ok(sm[f"pop.W.{field}"], svar(hits) / n)
    else:
        by = {g: [r for r in rows if r.group == g] for g in ("A", "B")}
        assert len(by["A"]) == len(by["B"]) == p.n // 2
        n_j = p.n // 2
        stats = {}
        for g in ("A", "B"):
            vals = [r.y for r in by[g]]
            mean = sum(vals, F(0)) / n_j
            var = svar(vals)
            stats[g] = (mean, var)
            expect_ok(sm[f"{g}.Y"], mean)
            expect_ok(sm[f"{g}.Y2"],
                      sum((v * v for v in vals), F(0)) / n_j)
            expect_ok(sm[f"{g}.V"], var)
            expect_ok(sm[f"{g}.W.Y"], var / n_j)
            for field, idx in (("J1", 0), ("J2", 1)):
                hits = [F(ref_events(v)[idx]) for v in vals]
                expect_ok(sm[f"{g}.{field}"], sum(hits, F(0)) / n_j)
                expect_ok(sm[f"{g}.s2.{field}"], svar(hits))
                expect_ok(sm[f"{g}.W.{field}"], svar(hits) / n_j)
        ma, va = stats["A"]
        mb, vb = stats["B"]
        w = p.w
        if p.design == "C":
            pairs = {}
            for r in rows:
                pairs.setdefault(r.pair, {})[r.group] = r
            ordered = [pairs[k] for k in sorted(pairs)]
            ya = [t["A"].y for t in ordered]
            yb = [t["B"].y for t in ordered]
            cov = scov(ya, yb)
            evA = {"J1": [F(ref_events(t["A"].y)[0]) for t in ordered],
                   "J2": [F(ref_events(t["A"].y)[1]) for t in ordered]}
            evB = {"J1": [F(ref_events(t["B"].y)[0]) for t in ordered],
                   "J2": [F(ref_events(t["B"].y)[1]) for t in ordered]}
        else:
            cov = F(0)
            evA = {"J1": [F(ref_events(r.y)[0]) for r in by["A"]],
                   "J2": [F(ref_events(r.y)[1]) for r in by["A"]]}
            evB = {"J1": [F(ref_events(r.y)[0]) for r in by["B"]],
                   "J2": [F(ref_events(r.y)[1]) for r in by["B"]]}
        expect_ok(sm["pair.cov.Y"], cov)
        if p.design == "S":
            assert sm["pair.cov.Y"].flags == ("DESIGN_ZERO",)
        expect_ok(sm["D.Y"], mb - ma)
        expect_ok(sm["D.W.Y"], (va + vb - 2 * cov) / n_j)
        expect_ok(sm["pop.Y"], w * ma + (1 - w) * mb)
        expect_ok(sm["pop.W.Y"],
                  (w * w * va + (1 - w) ** 2 * vb
                   + 2 * w * (1 - w) * cov) / n_j)
        d_w = (va + vb - 2 * cov) / n_j
        correction = (mb - ma) ** 2 - d_w
        expect_ok(sm["D.correction"], correction)
        if correction < 0:
            assert "NEGATIVE_CORRECTION" in sm["D.correction"].flags
        else:
            assert "NEGATIVE_CORRECTION" not in sm["D.correction"].flags
        ra = sum((v * v for v in [r.y for r in by["A"]]), F(0)) / n_j
        rb = sum((v * v for v in [r.y for r in by["B"]]), F(0)) / n_j
        mu_hat = w * ma + (1 - w) * mb
        wm = (w * w * va + (1 - w) ** 2 * vb
              + 2 * w * (1 - w) * cov) / n_j
        v_raw = w * ra + (1 - w) * rb - mu_hat ** 2 + wm
        v_alt = w * va + (1 - w) * vb + w * (1 - w) * correction
        expect_ok(sm["pop.V"], v_raw)
        expect_ok(sm["pop.V_alt"], v_alt)
        for field in ("J1", "J2"):
            pa = sum(evA[field], F(0)) / n_j
            pb = sum(evB[field], F(0)) / n_j
            va_e = svar(evA[field])
            vb_e = svar(evB[field])
            cov_e = scov(evA[field], evB[field]) if p.design == "C" else F(0)
            expect_ok(sm[f"A.{field}"], pa)
            expect_ok(sm[f"B.{field}"], pb)
            expect_ok(sm[f"pair.cov.{field}"], cov_e)
            expect_ok(sm[f"D.{field}"], pb - pa)
            expect_ok(sm[f"D.W.{field}"],
                      (va_e + vb_e - 2 * cov_e) / n_j)
            expect_ok(sm[f"pop.{field}"], w * pa + (1 - w) * pb)
            expect_ok(sm[f"pop.W.{field}"],
                      (w * w * va_e + (1 - w) ** 2 * vb_e
                       + 2 * w * (1 - w) * cov_e) / n_j)


def test_group8_replay_each_i_j0_r0_and_global_random_state():
    snapshots = {
        0: (F(62019, 200000), F(4005259, 44000000), 0, 0),
        1: (F(402807, 1000000), F(214382212301, 990000000000), 1, 0),
        2: (F(356429, 1000000), F(976195111, 6875000000), 1, 1),
        3: (F(476731, 1000000), F(100298120491, 247500000000), 7, 4),
        4: (F(391563, 1000000), None, 3, 1),
        5: (F(332659, 1000000), None, 0, 0),
        6: (F(382917, 1000000), None, 3, 2),
        7: (F(309659, 1000000), None, 2, 0),
        8: (F(467637, 1000000), None, 2, 2),
        9: (F(345401, 1000000), None, 2, 1),
        10: (F(5813, 20480), F(343397, 4325376), 0, 0),
    }
    for i in range(11):
        p = u.cell(i, 0)
        seed = u.seed_for(i, 0, 0)
        state = random.getstate()
        batch = u.generate(p, seed, 0)
        assert random.getstate() == state  # local stream only
        assert isinstance(batch, u.Batch)
        exp = independent_generate(p, seed, 0)
        assert len(batch.rows) == len(exp) == 100
        keys = [a.key for a in batch.rows]
        assert len(keys) == len(set(keys))
        assert all(type(k) is int and k >= 0 for k in keys)
        for a, e in zip(batch.rows, exp):
            assert a.group == e[0]
            assert a.x == e[1] and a.z == e[2] and a.y == e[3]
            assert type(a.x) in (int, F) and type(a.z) in (int, F)
            assert type(a.y) in (int, F)
            if p.design == "C":
                assert type(a.pair) is int
            else:
                assert a.pair is None
        if p.design == "C":
            pairs = {}
            for a in batch.rows:
                pairs.setdefault(a.pair, []).append(a)
            assert len(pairs) == 50 and all(len(v) == 2 for v in pairs.values())
            for two in pairs.values():
                assert {r.group for r in two} == {"A", "B"}
                assert two[0].x == two[1].x and two[0].z == two[1].z
        sm = u.summarize(batch)
        check_batch_summary_from_rows(p, batch, sm)
        mus, v, c1, c2 = snapshots[i]
        # pre-recorded anchors from the reference saved before implementation
        if p.design == "I":
            g = p.condition
            expect_ok(sm[f"{g}.Y"], mus)
            if p.condition in TGROUPS:
                expect_ok(sm[f"{g}.K.J1"], c1)
                expect_ok(sm[f"{g}.K.J2"], c2)
            if v is not None:
                expect_ok(sm[f"{g}.V"], v)
        elif p.design == "M":
            expect_ok(sm["pop.Y"], mus)
            expect_ok(sm["pop.K.J1"], c1)
            expect_ok(sm["pop.K.J2"], c2)
        else:
            if p.w == F(1, 2):
                expect_ok(sm["pop.Y"], mus)
            hit1 = sum(ref_events(a.y)[0] for a in batch.rows)
            hit2 = sum(ref_events(a.y)[1] for a in batch.rows)
            expect_ok(sm["pop.K.J1"], hit1)
            expect_ok(sm["pop.K.J2"], hit2)
        # metadata identity/counters
        md = batch.metadata
        assert md["model"] == ("P-v1" if p.condition in ("P0", "P1") else "T-v1")
        assert md["planned"] == p.n and md["completed"] == len(batch.rows)
        assert md["planned_independent_units"] == (p.n // 2 if p.design == "C" else p.n)
        assert md["batch"] == 0 and md["seed"] == seed
        assert md["stream"] == "local Random" and md["law"] == "grid"
        assert md["groups"] == {g: SUPPORT[g] for g in p.groups}
        expect_ok(sm["batch.units"], p.n // 2 if p.design == "C" else p.n)


def test_group8_repeat_two_P0_batches_and_failed_batch():
    p = plan_I("P0", 2)
    b0 = u.Batch(p, (u.Row(0, "P0", F(0), F(0), F(0)),
                     u.Row(1, "P0", F(0), F(0), F(0))), r=0)
    b1 = u.Batch(p, (u.Row(0, "P0", F(1), F(0), F(1)),
                     u.Row(1, "P0", F(1), F(0), F(1))), r=1)
    laws = u.targets(p)
    c0 = u.compare(u.summarize(b0), laws)
    c1 = u.compare(u.summarize(b1), laws)
    stats = u.repeat(p, {0: c0, 1: c1}, planned=2)
    assert (stats.planned, stats.completed, stats.failed, stats.unexecuted) == (2, 2, 0, 0)
    expect_ok(stats.items["P0.mean.Y"], F(1, 2))
    expect_ok(stats.items["P0.mcse2.Y"], F(1, 4))
    expect_ok(stats.items["P0.mean.continuous.error.Y"], F(1, 6))
    expect_ok(stats.items["P0.mcse2.continuous.error.Y"], F(1, 4))
    expect_ok(stats.items["P0.mean.continuous.square.Y"], F(5, 18))
    expect_ok(stats.items["P0.mcse2.continuous.square.Y"], F(1, 36))
    expect_ok(stats.items["P0.mean.W.Y"], F(0))
    expect_ok(stats.items["P0.mcse2.W.Y"], F(0))
    expect_ok(stats.items["P0.mean.V"], F(0))
    expect_fail(stats.items["P0.mean.grid.square.Y"], "MISSING_EVIDENCE")

    # two planned batches, one failed: no successful-only aggregate
    stats_one_failed = u.repeat(
        p, {0: c0, 1: "RuntimeError: failed"}, planned=2)
    assert (stats_one_failed.planned, stats_one_failed.completed,
            stats_one_failed.failed, stats_one_failed.unexecuted) == (2, 1, 1, 0)
    assert stats_one_failed.available["P0.Y"] == 1
    for key in ("P0.mean.Y", "P0.mcse2.Y",
                "P0.mean.continuous.error.Y", "P0.mcse2.continuous.error.Y",
                "P0.mean.continuous.square.Y"):
        expect_fail(stats_one_failed.items[key], "MISSING_EVIDENCE")
        assert stats_one_failed.items[key].value is None

    # one failed batch in a planned 3-batch series: no successful-only aggregate
    stats3 = u.repeat(p, {0: c0, 1: c1, 2: "RuntimeError: failed"}, planned=3)
    assert (stats3.planned, stats3.completed, stats3.failed, stats3.unexecuted) == (3, 2, 1, 0)
    assert stats3.available["P0.Y"] == 2
    for key in ("P0.mean.Y", "P0.mcse2.Y",
                "P0.mean.continuous.square.Y", "P0.mcse2.continuous.square.Y"):
        expect_fail(stats3.items[key], "MISSING_EVIDENCE")
    assert stats3.items["P0.mean.Y"].value is None

    # missing unexecuted batch also blocks partial aggregation
    stats_missing = u.repeat(p, {0: c0, 1: c1}, planned=3)
    assert (stats_missing.planned, stats_missing.completed,
            stats_missing.failed, stats_missing.unexecuted) == (3, 2, 0, 1)
    expect_fail(stats_missing.items["P0.mean.Y"], "MISSING_EVIDENCE")

    with pytest.raises(ValueError):
        u.repeat(p, {0: c0}, planned=1)


def test_group8_existing_not_run_ledger_plan_only():
    path = ROOT / "examples" / "UQ-SAMPLE-01-r2-dev01-not-run.csv"
    assert path.exists()
    with path.open(encoding="utf-8", newline="") as fp:
        rows = list(csv.DictReader(fp))
    assert len(rows) == 33
    seen = set()
    for row in rows:
        i, j = int(row["i"]), int(row["j"])
        seen.add((i, j))
        p = u.cell(i, j)
        assert (row["model"], row["design"], row["m"], row["N"]) == (
            ("P-v1" if p.condition in ("P0", "P1") else "T-v1"),
            p.design, str(p.m) if p.m is not None else "", str(p.n))
        assert row["condition"] == (p.condition or "A+B")
        assert row["w"] == ("" if p.w is None else
                            (f"{p.w.numerator}" if p.w.denominator == 1
                             else f"{p.w.numerator}/{p.w.denominator}"))
        assert int(row["seed_first"]) == u.seed_for(i, j, 0)
        assert int(row["seed_last"]) == u.seed_for(i, j, 99)
        units = p.n // 2 if p.design == "C" else p.n
        assert (int(row["batches_planned"]), int(row["batches_completed"]),
                int(row["batches_failed"]), int(row["batches_unexecuted"])) == (
            100, 0, 0, 100)
        assert (int(row["eval_planned"]), int(row["eval_completed"]),
                int(row["eval_failed"]), int(row["eval_unexecuted"])) == (
            100 * p.n, 0, 0, 100 * p.n)
        assert (int(row["units_planned"]), int(row["units_observed"])) == (
            100 * units, 0)
        assert row["status"] == "MISSING_EVIDENCE"
        assert row["reason"] == "UNIT_GATE"
    assert seen == {(i, j) for i in range(11) for j in range(3)}


# ---------------------------------------------------------------------------
# group 8 formal results: read-only exact verification (no re-evaluation)


FORMAL_CONFIGS = (
    ("I", "P0", None, 100), ("I", "P1", None, 100),
    ("I", "A", None, 100), ("I", "B", None, 100),
    ("M", None, F(1, 2), 100), ("M", None, F(9, 10), 100),
    ("S", None, F(1, 2), 100), ("S", None, F(9, 10), 100),
    ("C", None, F(1, 2), 100), ("C", None, F(9, 10), 100),
    ("I", "A", None, 32),
)
FORMAL_BUDGETS = (100, 400, 1600)


def formal_plan(i, j):
    d, cond, w, m = FORMAL_CONFIGS[i]
    return u.Plan(design=d, n=FORMAL_BUDGETS[j], condition=cond, w=w, m=m,
                  basis="verify-r2", source="verify-r2" if w is not None else None)


def parse_decimal_text(text):
    """Parse an arbitrarily long decimal integer without int max-str limits."""
    assert isinstance(text, str) and text
    neg = text[0] == "-"
    digits = text[1:] if neg else text
    assert digits and digits.isdigit()
    value = 0
    for start in range(0, len(digits), 1000):
        chunk = digits[start:start + 1000]
        value = value * (10 ** len(chunk)) + int(chunk)
    return -value if neg else value


def parse_fraction_text(text):
    assert isinstance(text, str) and text
    if "/" in text:
        num, den = text.split("/")
        n, d = parse_decimal_text(num), parse_decimal_text(den)
        assert d > 0
        return F(n, d)
    return F(parse_decimal_text(text), 1)


def parse_scalar(raw):
    if raw is None:
        return None
    if type(raw) is int:
        return raw
    if isinstance(raw, str):
        return parse_fraction_text(raw)
    raise TypeError(f"unexpected formal scalar type: {type(raw)}")


def parse_packed(raw):
    """Return (value, status, reason, flags) from the documented pack format."""
    if isinstance(raw, list):
        assert len(raw) == 4
        value, status, reason, flags = raw
        assert isinstance(status, str) and isinstance(reason, str)
        assert isinstance(flags, list) and all(isinstance(x, str) for x in flags)
        parsed = parse_scalar(value)
        if status != "OK":
            assert parsed is None
        return (parsed, status, reason, tuple(flags))
    return (parse_scalar(raw), "OK", "", ())


def ok_pack(value):
    return (value, "OK", "", ())


def out_pack(status, reason):
    return (None, status, reason, ())


def expected_reference_values(p, m):
    size = p.n // 2 if p.design in ("S", "C") else p.n
    fixed = p.design in ("S", "C")
    fields = ("Y",) if p.condition in ("P0", "P1") else ("Y", "J1", "J2")
    if fixed:
        scopes = ("A", "B", "pop", "D")
    elif p.condition is not None:
        scopes = (p.condition,)
    else:
        scopes = ("pop",)
    out = {"batch.units": ok_pack(size if p.design == "C" else p.n)}
    stats = {}
    for g in scopes:
        if g == "D":
            continue
        if g in ("A", "B", "P0", "P1"):
            stats[g] = stat_set(m, g)
        else:
            sa, sb = stat_set(m, "A"), stat_set(m, "B")
            raw = {k: p.w * sa["raw"][k] + (1 - p.w) * sb["raw"][k]
                   for k in range(1, 5)}
            stats[g] = make_stats(
                raw,
                p.w * sa["pJ1"] + (1 - p.w) * sb["pJ1"],
                p.w * sa["pJ2"] + (1 - p.w) * sb["pJ2"],
            )
    for g in scopes:
        if g == "D":
            continue
        st = stats[g]
        out[f"{g}.Y"] = ok_pack(st["mean"])
        out[f"{g}.V"] = ok_pack(st["var"])
        out[f"{g}.m4"] = ok_pack(st["m4"])
        if fixed and g == "pop":
            out["pop.W.V"] = out_pack(
                "OUT_OF_SCOPE", "fixed-design W(V) not specified")
        else:
            out[f"{g}.W.V"] = ok_pack(
                (st["m4"] - F(size - 3, size - 1) * st["var"] ** 2) / size)
        if fixed and g == "pop":
            for f in fields:
                if f != "Y":
                    pj = st["pJ1"] if f == "J1" else st["pJ2"]
                    out[f"{g}.{f}"] = ok_pack(pj)
        else:
            for f in fields:
                if f == "Y":
                    out[f"{g}.W.{f}"] = ok_pack(st["var"] / size)
                else:
                    pj = st["pJ1"] if f == "J1" else st["pJ2"]
                    out[f"{g}.{f}"] = ok_pack(pj)
                    out[f"{g}.W.{f}"] = ok_pack(pj * (1 - pj) / size)
                    out[f"{g}.miss.{f}"] = ok_pack((1 - pj) ** size)
    if fixed:
        sa, sb = stats["A"], stats["B"]
        p0 = stat_set(m, "P0")
        w = p.w
        cov_y = (p0["var"] + 4 * sa["pJ1"] * (1 - sb["pJ1"])
                 if p.design == "C" else F(0))
        out["pair.cov.Y"] = ok_pack(cov_y)
        out["D.Y"] = ok_pack(sb["mean"] - sa["mean"])
        out["D.W.Y"] = ok_pack((sa["var"] + sb["var"] - 2 * cov_y) / size)
        out["pop.W.Y"] = ok_pack(
            (w * w * sa["var"] + (1 - w) ** 2 * sb["var"]
             + 2 * w * (1 - w) * cov_y) / size)
        for f in ("J1", "J2"):
            sk = "pJ1" if f == "J1" else "pJ2"
            pa, pb = sa[sk], sb[sk]
            va, vb = pa * (1 - pa), pb * (1 - pb)
            cov = pa * (1 - pb) if p.design == "C" else F(0)
            out[f"pair.cov.{f}"] = ok_pack(cov)
            out[f"D.{f}"] = ok_pack(pb - pa)
            out[f"D.W.{f}"] = ok_pack((va + vb - 2 * cov) / size)
            out[f"pop.{f}"] = ok_pack(w * pa + (1 - w) * pb)
            out[f"pop.W.{f}"] = ok_pack(
                (w * w * va + (1 - w) ** 2 * vb
                 + 2 * w * (1 - w) * cov) / size)
            miss = ((1 - pb) ** size if p.design == "C"
                    else ((1 - pa) * (1 - pb)) ** size)
            out[f"pop.miss.{f}"] = ok_pack(miss)
    return out


def expected_decomposition(p, cont, grid_map):
    out = {}
    for g, f in expected_estimands(p):
        key = f"{g}.{f}"
        assert cont[key][1] == "OK" and grid_map[key][1] == "OK"
        bias = grid_map[key][0] - cont[key][0]
        out[f"{g}.grid_bias.{f}"] = ok_pack(bias)
        w_item = grid_map.get(f"{g}.W.{f}")
        if w_item is None:
            out[f"{g}.mse_cont.{f}"] = out_pack("MISSING_EVIDENCE", "no grid")
        elif w_item[1] != "OK":
            out[f"{g}.mse_cont.{f}"] = out_pack(w_item[1], w_item[2])
        else:
            out[f"{g}.mse_cont.{f}"] = ok_pack(w_item[0] + bias * bias)
    return out


def expected_h_base_keys(p):
    keys = set()
    for g, f in expected_estimands(p):
        keys.add(f"{g}.{f}")
        if f != "V":
            keys.add(f"{g}.W.{f}")
        if g != "D" and f in ("J1", "J2"):
            keys.add(f"{g}.zero.{f}")
        for name in ("continuous", "grid"):
            keys.add(f"{g}.{name}.error.{f}")
            keys.add(f"{g}.{name}.square.{f}")
    return keys


def expected_item_base_keys(p):
    keys = {"batch.units"}
    if p.design in ("S", "C"):
        for g in ("A", "B"):
            keys.update({f"{g}.desc.Y", f"{g}.Y", f"{g}.V",
                         f"{g}.W.Y", f"{g}.Y2"})
            for f in ("J1", "J2"):
                keys.update({f"{g}.desc.{f}", f"{g}.K.{f}",
                             f"{g}.zero.{f}", f"{g}.{f}",
                             f"{g}.s2.{f}", f"{g}.W.{f}"})
        keys.update({"D.Y", "pop.Y", "pair.cov.Y", "D.W.Y",
                     "pop.W.Y", "D.correction", "pop.V", "pop.V_alt"})
        if p.design == "C":
            keys.add("pair.n")
        for f in ("J1", "J2"):
            keys.update({f"pop.K.{f}", f"pop.zero.{f}", f"D.{f}",
                         f"pop.{f}", f"pair.cov.{f}", f"D.W.{f}",
                         f"pop.W.{f}"})
    else:
        g = p.condition or "pop"
        keys.update({f"{g}.desc.Y", f"{g}.Y", f"{g}.V",
                     f"{g}.W.Y", f"{g}.Y2"})
        if p.condition not in ("P0", "P1"):
            for f in ("J1", "J2"):
                keys.update({f"{g}.desc.{f}", f"{g}.K.{f}",
                             f"{g}.zero.{f}", f"{g}.{f}",
                             f"{g}.s2.{f}", f"{g}.W.{f}"})
    return keys


def check_formal_batch_items(p, items):
    units = p.n // 2 if p.design == "C" else p.n
    assert type(items["batch.units"][0]) is int
    assert items["batch.units"] == (units, "OK", "", ())
    fields_have_j = p.condition not in ("P0", "P1")

    def check_scope(g, n):
        mean, fl = items[f"{g}.Y"][0], items[f"{g}.Y"][3]
        assert fl == ()
        desc, dfl = items[f"{g}.desc.Y"][0], items[f"{g}.desc.Y"][3]
        assert desc == mean and dfl == ("DESCRIPTIVE_ONLY",)
        y2 = items[f"{g}.Y2"][0]
        v = items[f"{g}.V"][0]
        wv = items[f"{g}.W.Y"][0]
        assert all(type(z) in (int, F) for z in (mean, desc, y2, v, wv))
        assert v == F(n, n - 1) * (y2 - mean * mean)
        assert wv == v / n
        if fields_have_j:
            for f in ("J1", "J2"):
                k, flk = items[f"{g}.K.{f}"][0], items[f"{g}.K.{f}"][3]
                z, flz = items[f"{g}.zero.{f}"][0], items[f"{g}.zero.{f}"][3]
                prop = items[f"{g}.{f}"][0]
                descj = items[f"{g}.desc.{f}"][0]
                descj_flags = items[f"{g}.desc.{f}"][3]
                s2 = items[f"{g}.s2.{f}"][0]
                wj = items[f"{g}.W.{f}"][0]
                assert type(k) is int and 0 <= k <= n
                assert type(z) is int and z == int(k == 0)
                assert prop == F(k, n) == descj
                assert descj_flags == ("DESCRIPTIVE_ONLY",)
                assert s2 == F(n, n - 1) * prop * (1 - prop)
                assert wj == s2 / n
                base = ("NO_HITS",) if k == 0 else (
                    ("ALL_HITS",) if k == n else ())
                assert flk == base and flz == base

    if p.design in ("S", "C"):
        size = p.n // 2
        for g in ("A", "B"):
            check_scope(g, size)
        cov_y = items["pair.cov.Y"][0]
        cfl = items["pair.cov.Y"][3]
        if p.design == "S":
            assert cov_y == 0 and cfl == ("DESIGN_ZERO",)
        else:
            assert cfl == ()
            assert items["pair.n"] == (size, "OK", "", ())
        a_y, b_y = items["A.Y"][0], items["B.Y"][0]
        a_v, b_v = items["A.V"][0], items["B.V"][0]
        a_y2, b_y2 = items["A.Y2"][0], items["B.Y2"][0]
        w = p.w
        assert items["D.Y"][0] == b_y - a_y
        assert items["pop.Y"][0] == w * a_y + (1 - w) * b_y
        assert items["D.W.Y"][0] == (a_v + b_v - 2 * cov_y) / size
        assert items["pop.W.Y"][0] == (
            w * w * a_v + (1 - w) ** 2 * b_v
            + 2 * w * (1 - w) * cov_y) / size
        corr = items["D.correction"][0]
        assert corr == items["D.Y"][0] ** 2 - items["D.W.Y"][0]
        assert items["pop.V"][0] == items["pop.V_alt"][0]
        assert items["pop.V"][0] == (
            w * a_y2 + (1 - w) * b_y2
            - items["pop.Y"][0] ** 2 + items["pop.W.Y"][0])
        assert items["pop.V_alt"][0] == (
            w * a_v + (1 - w) * b_v + w * (1 - w) * corr)
        neg = ("NEGATIVE_CORRECTION",) if corr < 0 else ()
        assert items["D.correction"][3] == neg
        assert items["pop.V"][3] == items["pop.V_alt"][3] == neg
        for f in ("J1", "J2"):
            pa, pb = items[f"A.{f}"][0], items[f"B.{f}"][0]
            assert items[f"D.{f}"][0] == pb - pa
            assert items[f"pop.{f}"][0] == w * pa + (1 - w) * pb
            s2a, s2b = items[f"A.s2.{f}"][0], items[f"B.s2.{f}"][0]
            cov = items[f"pair.cov.{f}"][0]
            cfl = items[f"pair.cov.{f}"][3]
            if p.design == "S":
                assert cov == 0 and cfl == ("DESIGN_ZERO",)
            else:
                assert cfl == ()
            assert items[f"D.W.{f}"][0] == (s2a + s2b - 2 * cov) / size
            assert items[f"pop.W.{f}"][0] == (
                w * w * s2a + (1 - w) ** 2 * s2b
                + 2 * w * (1 - w) * cov) / size
            ka, kb = items[f"A.K.{f}"][0], items[f"B.K.{f}"][0]
            kp, flk = items[f"pop.K.{f}"][0], items[f"pop.K.{f}"][3]
            zp, flz = items[f"pop.zero.{f}"][0], items[f"pop.zero.{f}"][3]
            assert type(kp) is int and kp == ka + kb
            assert type(zp) is int and zp == int(kp == 0)
            base = ("NO_HITS",) if kp == 0 else (
                ("ALL_HITS",) if kp == p.n else ())
            assert flk == flz == base
    else:
        check_scope(p.condition or "pop", p.n)


def check_formal_batch_H(p, items, h_items, cont, grid_map, expected_h):
    assert set(h_items) == expected_h
    for key, hv in h_items.items():
        assert hv[1] == "OK" and hv[2] == "", (key, hv)
        assert type(hv[0]) in (int, F), (key, hv)
        parts = key.split(".")
        if (len(parts) >= 4 and parts[1] in ("continuous", "grid")
                and parts[2] in ("error", "square")):
            scope, name, op = parts[0], parts[1], parts[2]
            field = ".".join(parts[3:])
            est_key = f"{scope}.{field}"
            target = (cont if name == "continuous" else grid_map)[est_key][0]
            est = items[est_key][0]
            diff = est - target
            exp_val = diff if op == "error" else diff * diff
            assert hv == (exp_val, "OK", "", ()), (key, hv, exp_val)
        elif len(parts) >= 3 and parts[1] == "zero":
            iv = items[key]
            field = ".".join(parts[2:])
            scope = parts[0]
            assert hv[0] == iv[0] and hv[1] == "OK" and hv[2] == ""
            exp_flags = iv[3]
            if hv[0] == 1:
                cmiss = cont[f"{scope}.miss.{field}"][0]
                gmiss = grid_map[f"{scope}.miss.{field}"][0]
                assert type(cmiss) in (int, F) and type(gmiss) in (int, F)
                if gmiss < 1:
                    reason = "SAMPLING_ZERO"
                elif gmiss == 1 and cmiss < 1:
                    reason = "GRID_EXCLUSION"
                else:
                    reason = "UNRESOLVED"
                exp_flags = exp_flags + (reason,)
            assert hv[3] == exp_flags, (key, hv[3], exp_flags)
        else:
            assert hv == items[key], (key, hv, items[key])


def test_group8_formal_results_full_readonly():
    dest = ROOT / "examples" / "UQ-SAMPLE-01-r2-dev01"
    if not dest.exists():
        pytest.skip("formal results absent; formal 33-cell run is unverified")
    required = ["manifest.json", "starts.jsonl", "batches.jsonl",
                "cells.jsonl", "ledger.json"]
    for name in required:
        assert (dest / name).exists()

    manifest = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["task"] == "UQ-SAMPLE-01-r2-dev01"
    assert "3.13" in manifest["python"] and manifest["implementation"] == "cpython"
    for fname, path in (
        ("uq_sample_01_r2.py", ROOT / "examples" / "uq_sample_01_r2.py"),
        ("sample.py", ROOT / "src" / "sciuq" / "sample.py"),
    ):
        assert manifest["sha256"][fname] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert len(manifest["plans"]) == 33
    seeds = []
    plan_order = []
    for i in range(11):
        for j in range(3):
            plan_order.append((i, j))
    for rec, (i, j) in zip(manifest["plans"], plan_order):
        p = formal_plan(i, j)
        assert rec["i"] == i and rec["j"] == j
        pd = rec["plan"]
        assert (pd["design"], pd["n"], pd["condition"], pd["m"]) == (
            p.design, p.n, p.condition, p.m)
        assert parse_scalar(pd["w"]) == p.w
        assert isinstance(pd["basis"], str) and pd["basis"]
        if p.w is None:
            assert pd["source"] is None
        else:
            assert isinstance(pd["source"], str) and pd["source"]
        assert (pd["target"], pd["unit"], pd["support_ok"], pd["partition_ok"],
                pd["dependent"], pd["shared"]) == (
            "simulation", "1", True, True, False, False)
        groups = (p.condition,) if p.condition else ("A", "B")
        assert rec["model"] == ("P-v1" if p.condition in ("P0", "P1") else "T-v1")
        assert rec["groups"] == {g: SUPPORT[g] for g in groups}
        units = p.n // 2 if p.design == "C" else p.n
        assert rec["independent_units"] == units
        exp_seeds = [1700000 + 10000 * i + 1000 * j + r for r in range(100)]
        assert rec["seeds"] == exp_seeds
        assert all(type(s) is int for s in rec["seeds"])
        seeds.extend(exp_seeds)
    assert len(seeds) == 3300 and len(set(seeds)) == 3300

    expected_starts = [(i, j, r, 1700000 + 10000 * i + 1000 * j + r)
                       for i in range(11) for j in range(3) for r in range(100)]
    starts = []
    with (dest / "starts.jsonl").open(encoding="utf-8") as fp:
        for line in fp:
            obj = json.loads(line)
            assert set(obj) == {"i", "j", "r", "seed"}
            assert all(type(obj[k]) is int for k in ("i", "j", "r", "seed"))
            starts.append((obj["i"], obj["j"], obj["r"], obj["seed"]))
    assert starts == expected_starts

    ref_cache = {}
    stores = {}
    hidden = 0
    max_line = 0
    batch_order = []
    with (dest / "batches.jsonl").open(encoding="utf-8") as fp:
        for line in fp:
            max_line = max(max_line, len(line))
            b = json.loads(line)
            idx = hidden
            assert idx < len(expected_starts)
            i, j, r, seed = expected_starts[idx]
            hidden += 1
            batch_order.append((i, j, r, seed))
            assert (b["i"], b["j"], b["r"], b["seed"]) == (i, j, r, seed)
            p = formal_plan(i, j)
            units = p.n // 2 if p.design == "C" else p.n
            assert b["planned"] == p.n and b["completed"] == p.n
            assert b["failed"] == 0 and b["unexecuted"] == 0
            assert b["state"] == "COMPLETE" and b["failures"] == []
            assert type(b["units"]) is int and b["units"] == units
            counts = b["counts"]
            if p.design in ("S", "C"):
                assert counts == {"A": p.n // 2, "B": p.n // 2}
            elif p.design == "I":
                assert counts == {p.condition: p.n}
            else:
                assert set(counts) == {"A", "B"}
                assert all(type(v) is int and v >= 0 for v in counts.values())
                assert sum(counts.values()) == p.n
            key = (i, j)
            if key not in ref_cache:
                cont = expected_reference_values(p, None)
                grid_map = expected_reference_values(p, p.m)
                decomp = expected_decomposition(p, cont, grid_map)
                ref_cache[key] = (cont, grid_map, decomp,
                                  expected_h_base_keys(p),
                                  expected_item_base_keys(p))
                stores[key] = {
                    "H": {k: [] for k in expected_h_base_keys(p)},
                    "flags": Counter(),
                }
            cont, grid_map, decomp, expected_h, expected_items = ref_cache[key]
            items = {k: parse_packed(v) for k, v in b["items"].items()}
            h_items = {k: parse_packed(v) for k, v in b["H"].items()}
            assert set(items) == expected_items
            for item in items.values():
                assert item[1] == "OK" and item[2] == ""
            check_formal_batch_items(p, items)
            check_formal_batch_H(p, items, h_items, cont, grid_map, expected_h)
            store = stores[key]
            for k, item in h_items.items():
                store["H"][k].append(item[0])
                for flag in item[3]:
                    store["flags"][k + ":" + flag] += 1
    assert hidden == 3300 and batch_order == expected_starts
    assert max_line > 0

    cells = []
    with (dest / "cells.jsonl").open(encoding="utf-8") as fp:
        for line in fp:
            cells.append(json.loads(line))
    assert len(cells) == 33
    assert [(c["i"], c["j"]) for c in cells] == plan_order
    cells_by_key = {(c["i"], c["j"]): c for c in cells}
    for i in range(11):
        for j in range(3):
            cell = cells[(i * 3 + j)]
            p = formal_plan(i, j)
            key = (i, j)
            cont, grid_map, decomp, expected_h, expected_items = ref_cache[key]
            store = stores[key]
            units = p.n // 2 if p.design == "C" else p.n
            assert cell["planned"] == 100 * p.n
            assert cell["completed"] == 100 * p.n
            assert cell["failed"] == 0 and cell["unexecuted"] == 0
            assert (cell["batches_planned"], cell["batches_completed"],
                    cell["batches_failed"], cell["batches_unexecuted"]) == (
                100, 100, 0, 0)
            assert type(cell["units"]) is int and cell["units"] == 100 * units
            assert cell["min_available"] == 100
            assert set(cell["available"]) == expected_h
            assert all(v == 100 for v in cell["available"].values())
            computed_flags = dict(store["flags"])
            assert cell["flags"] == computed_flags
            assert cell["negative_corrections"] == computed_flags.get(
                "pop.V:NEGATIVE_CORRECTION", 0)
            assert cell["single_group_draws"] == computed_flags.get(
                "pop.Y:SINGLE_GROUP_DRAW", 0)
            for field, exp_map in (
                ("continuous", cont), ("grid", grid_map),
                ("decomposition", decomp),
            ):
                assert set(cell[field]) == set(exp_map), (i, j, field)
                for k, exp in exp_map.items():
                    got = parse_packed(cell[field][k])
                    assert got == exp, (i, j, field, k, got, exp)
            expected_cell_h = set()
            for base in expected_h:
                scope, metric = base.split(".", 1)
                expected_cell_h.add(f"{scope}.mean.{metric}")
                expected_cell_h.add(f"{scope}.mcse2.{metric}")
            assert set(cell["H"]) == expected_cell_h
            for base in expected_h:
                scope, metric = base.split(".", 1)
                vals = store["H"][base]
                assert len(vals) == 100
                assert all(type(v) in (int, F) for v in vals)
                mean = sum(vals, F(0)) / 100
                mcse2 = sum((v - mean) ** 2 for v in vals) / (100 * 99)
                m_item = parse_packed(cell["H"][f"{scope}.mean.{metric}"])
                c_item = parse_packed(cell["H"][f"{scope}.mcse2.{metric}"])
                assert m_item == ok_pack(mean), (i, j, base, m_item, mean)
                assert c_item == ok_pack(mcse2), (i, j, base, c_item, mcse2)

    ledger = json.loads((dest / "ledger.json").read_text(encoding="utf-8"))
    assert len(ledger["cells"]) == 33
    basic_keys = [
        "planned", "completed", "failed", "unexecuted", "units",
        "batches_planned", "batches_completed", "batches_failed",
        "batches_unexecuted", "min_available",
        "negative_corrections", "single_group_draws",
    ]
    sums = {k: sum(c[k] for c in cells) for k in basic_keys if k != "min_available"}
    for entry, cell in zip(ledger["cells"], cells):
        assert entry["i"] == cell["i"] and entry["j"] == cell["j"]
        for k in basic_keys:
            assert entry[k] == cell[k]
    total = ledger["total"]
    for k, val in sums.items():
        assert total[k] == val, (k, total[k], val)
    assert total["cells"] == 33
    assert total["min_available"] == 100
    assert total["global_random_unchanged"] is True
    assert total["planned"] == 2310000
    assert total["completed"] == 2310000
    assert total["batches_planned"] == total["batches_completed"] == 3300
    assert total["failed"] == total["unexecuted"] == 0
    assert total["batches_failed"] == total["batches_unexecuted"] == 0
    assert total["units"] == sum(c["units"] for c in cells)
    assert total["negative_corrections"] == sum(c["negative_corrections"] for c in cells)
    assert total["single_group_draws"] == sum(c["single_group_draws"] for c in cells)
    assert cells_by_key[(0, 0)] is cells[0]
