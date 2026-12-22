"""Independent verification for UQ-SAMPLE-01-r4-ver03.

All expectations are derived from the answer-free bound inputs and the
independent reference saved in docs/verification/UQ-SAMPLE-01-r4-ver03-reference.md
(including its dated post-interface errata).  No implementation helper is used
as an expectation oracle; only stdlib random.Random reproduces the prescribed
stream for the eleven first batches.  Imports use the src.sciuq namespace.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction as Q
from functools import lru_cache
from math import comb
from pathlib import Path
import json
import random
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sciuq import sample, sample_r3 as r3, sample_r4 as r4

Row = sample.Row
Failure = sample.Failure

OK = "OK"
INVALID = "INVALID_DOMAIN"
OUT = "OUT_OF_SCOPE"
CONFLICT = "INCOMPATIBLE"
MISSING = "MISSING_EVIDENCE"
VERSION = "UQ-SAMPLE-01-r4"
R3_VERSION = "UQ-SAMPLE-01-r3"
TAIL = {"A": Q(1, 100), "B": Q(1, 25)}
WEIGHTS = (Q(1, 2), Q(9, 10))
SUPPORTS = {
    "P0": "[0,1]",
    "P1": "[-1/4,2]",
    "A": "[0,1] U [2,3]",
    "B": "[0,1] U [2,3]",
}
ORDER = (INVALID, OUT, CONFLICT, MISSING, OK)
_ANY = object()

# ---------------------------------------------------------------------------
# Independent arithmetic, laws and expected references
# ---------------------------------------------------------------------------

def resp(group: str, x, z) -> Q:
    x, z = Q(x), Q(z)
    if group == "P0":
        return x * x
    if group == "P1":
        return x * x + x * z
    q = TAIL[group]
    return x * x + (2 if abs(z) > 1 - q else 0)


def ev(y) -> tuple[int, int]:
    y = Q(y)
    return (int(2 * y > 3), int(4 * y > 9))


def mean_var(values):
    vals = [Q(v) for v in values]
    n = len(vals)
    assert n >= 1
    mean = sum(vals) / n
    raw2 = sum(v * v for v in vals) / n
    var = (sum((v - mean) ** 2 for v in vals) / (n - 1)) if n >= 2 else None
    return Q(mean), (Q(var) if var is not None else None), Q(raw2)


def central4(raw):
    m1 = raw[1]
    var = raw[2] - m1 * m1
    m4 = raw[4] - 4 * m1 * raw[3] + 6 * m1 * m1 * raw[2] - 3 * m1 ** 4
    return Q(m1), Q(var), Q(m4)


def w_var_s2(n: int, var: Q, m4: Q) -> Q:
    return (m4 - Q(n - 3, n - 1) * var ** 2) / n


def raw_continuous(group: str):
    if group == "P0":
        return [Q(1), Q(1, 3), Q(1, 5), Q(1, 7), Q(1, 9)]
    if group == "P1":
        out = [Q(1)]
        for k in range(1, 5):
            s = Q(0)
            for j in range(0, k + 1, 2):
                s += Q(comb(k, j), (2 * k - j + 1) * (j + 1))
            out.append(s)
        return out
    q = TAIL[group]
    u = [Q(1, 2 * r + 1) for r in range(5)]
    out = [Q(1)]
    for k in range(1, 5):
        s = Q(0)
        for j in range(k + 1):
            s += Q(comb(k, j)) * (2 ** j) * (q if j else Q(1)) * u[k - j]
        out.append(s)
    return out


def cont_probs(group: str):
    if group in TAIL:
        q = TAIL[group]
        return q, q / 2
    return None, None


def mix_raw(a, b, w):
    return [w * x + (1 - w) * y for x, y in zip(a, b)]


def grid_law_fresh(plan, m: int):
    """Fresh per-plan explicit enumeration of every signed grid value and co-input."""
    d = 2 * m
    maxnum = 2 * m - 1
    count = (2 * m) ** 2
    d2 = d * d
    if plan.design == "I":
        groups = (plan.condition,)
    elif plan.design in ("M", "S", "C"):
        groups = ("A", "B")
    else:
        raise AssertionError(plan.design)
    acc = {g: [0] * 5 for g in groups}
    hits = {g: [0, 0] for g in groups}
    cross_y = cross_j1 = cross_j2 = 0
    for xi in range(-maxnum, 2 * m, 2):
        for zi in range(-maxnum, 2 * m, 2):
            vals = {}
            for g in groups:
                if g == "P0":
                    ny = xi * xi
                elif g == "P1":
                    ny = xi * xi + xi * zi
                else:
                    qd = TAIL[g].denominator
                    qn = TAIL[g].numerator
                    hit_tail = abs(zi) * qd > d * (qd - qn)
                    ny = xi * xi + (2 * d2 if hit_tail else 0)
                j1 = int(2 * ny > 3 * d2)
                j2 = int(4 * ny > 9 * d2)
                vals[g] = (ny, j1, j2)
                p = ny
                for k in range(1, 5):
                    acc[g][k] += p
                    p *= ny
                hits[g][0] += j1
                hits[g][1] += j2
            if plan.design in ("S", "C"):
                a, b = vals["A"], vals["B"]
                cross_y += a[0] * b[0]
                cross_j1 += a[1] * b[1]
                cross_j2 += a[2] * b[2]
    out = {}
    for g in groups:
        raw = [Q(1)] + [Q(acc[g][k], count * d ** (2 * k)) for k in range(1, 5)]
        out[g] = {
            "raw": raw,
            "pJ1": Q(hits[g][0], count),
            "pJ2": Q(hits[g][1], count),
        }
    if plan.design in ("S", "C"):
        out["crossY"] = Q(cross_y, count * d ** 4)
        out["crossJ1"] = Q(cross_j1, count)
        out["crossJ2"] = Q(cross_j2, count)
    return out


def law_for_plan(plan, m):
    if m is None:
        groups = (plan.condition,) if plan.design == "I" else ("A", "B")
        out = {}
        for g in groups:
            p1, p2 = cont_probs(g)
            out[g] = {"raw": raw_continuous(g), "pJ1": p1, "pJ2": p2}
        return out
    return grid_law_fresh(plan, m)


def fields_of(plan):
    return ("Y",) if plan.condition in ("P0", "P1") else ("Y", "J1", "J2")


def expected_reference(plan, m):
    """Expected r4.reference(plan) mapping for law m (None continuous / int grid)."""
    T = fields_of(plan) != ("Y",)
    fixed = plan.design in ("S", "C")
    n_group = plan.n // 2 if fixed else plan.n
    laws = law_for_plan(plan, m)
    out = {}

    def add(key, val, status=OK):
        out[key] = (val, status)

    def law(g):
        item = laws[g]
        return item["raw"], item["pJ1"], item["pJ2"]

    add("batch.units", plan.n // 2 if plan.design == "C" else plan.n)

    if plan.design == "I":
        g = plan.condition
        raw, p1, p2 = law(g)
        mean, var, m4 = central4(raw)
        add(f"{g}.Y", mean)
        add(f"{g}.V", var)
        add(f"{g}.m4", m4)
        if T:
            for name, p in (("J1", p1), ("J2", p2)):
                add(f"{g}.{name}", p)
                add(f"{g}.W.{name}", p * (1 - p) / n_group)
                add(f"{g}.miss.{name}", (1 - p) ** n_group)
        add(f"{g}.W.Y", var / n_group)
        add(f"{g}.W.V", w_var_s2(n_group, var, m4))
        return out

    if plan.design == "M":
        raw_a, p1a, p2a = law("A")
        raw_b, p1b, p2b = law("B")
        w = plan.w
        raw = mix_raw(raw_a, raw_b, w)
        p1 = w * p1a + (1 - w) * p1b
        p2 = w * p2a + (1 - w) * p2b
        mean, var, m4 = central4(raw)
        add("pop.Y", mean)
        add("pop.V", var)
        add("pop.m4", m4)
        for name, p in (("J1", p1), ("J2", p2)):
            add(f"pop.{name}", p)
            add(f"pop.W.{name}", p * (1 - p) / n_group)
            add(f"pop.miss.{name}", (1 - p) ** n_group)
        add("pop.W.Y", var / n_group)
        add("pop.W.V", w_var_s2(n_group, var, m4))
        return out

    if fixed:
        w = plan.w
        k = plan.n // 2
        groups = {}
        for g in ("A", "B"):
            raw, p1, p2 = law(g)
            mean, var, m4 = central4(raw)
            groups[g] = (mean, var, m4, p1, p2)
            add(f"{g}.Y", mean)
            add(f"{g}.V", var)
            add(f"{g}.m4", m4)
            add(f"{g}.J1", p1)
            add(f"{g}.J2", p2)
            add(f"{g}.W.Y", var / k)
            add(f"{g}.W.J1", p1 * (1 - p1) / k)
            add(f"{g}.W.J2", p2 * (1 - p2) / k)
            add(f"{g}.W.V", w_var_s2(k, var, m4))
            add(f"{g}.miss.J1", (1 - p1) ** k)
            add(f"{g}.miss.J2", (1 - p2) ** k)
        raw_a = law("A")[0]
        raw_b = law("B")[0]
        raw_p = mix_raw(raw_a, raw_b, w)
        mean_p, var_p, m4_p = central4(raw_p)
        p1a, p2a = law("A")[1], law("A")[2]
        p1b, p2b = law("B")[1], law("B")[2]
        p1 = w * p1a + (1 - w) * p1b
        p2 = w * p2a + (1 - w) * p2b
        add("pop.Y", mean_p)
        add("pop.V", var_p)
        add("pop.m4", m4_p)
        add("pop.J1", p1)
        add("pop.J2", p2)
        add("pop.W.V", None, OUT)
        if m is None:
            cov_y = Q(4, 45) + 4 * TAIL["A"] * (1 - TAIL["B"])
            cov_j1 = p1a * (1 - p1b)
            cov_j2 = p2a * (1 - p2b)
        else:
            cov_y = laws["crossY"] - laws["A"]["raw"][1] * laws["B"]["raw"][1]
            cov_j1 = laws["crossJ1"] - p1a * p1b
            cov_j2 = laws["crossJ2"] - p2a * p2b
        covs = {"Y": 0, "J1": 0, "J2": 0}
        if plan.design == "C":
            covs = {"Y": cov_y, "J1": cov_j1, "J2": cov_j2}
        for f in ("Y", "J1", "J2"):
            if f == "Y":
                ma, va = groups["A"][0], groups["A"][1]
                mb, vb = groups["B"][0], groups["B"][1]
            else:
                pa, pb = (p1a, p1b) if f == "J1" else (p2a, p2b)
                ma, mb = pa, pb
                va, vb = pa * (1 - pa), pb * (1 - pb)
            cov = covs[f]
            add(f"pair.cov.{f}", cov)
            add(f"D.{f}", mb - ma)
            add(f"D.W.{f}", (va + vb - 2 * cov) / k)
            add(f"pop.W.{f}", (w * w * va + (1 - w) ** 2 * vb
                               + 2 * w * (1 - w) * cov) / k)
            if f != "Y":
                pa2, pb2 = (p1a, p1b) if f == "J1" else (p2a, p2b)
                miss = ((1 - pb2) ** k if plan.design == "C"
                        else ((1 - pa2) * (1 - pb2)) ** k)
                add(f"pop.miss.{f}", miss)
        return out
    raise AssertionError(plan)


def estimand_keys(plan):
    fields = fields_of(plan)
    if plan.design == "I":
        scopes = (plan.condition,)
    elif plan.design in ("M", None, "unknown", "nominal") and plan.condition is None:
        scopes = ("pop",) if plan.design == "M" else ("A", "B", "pop", "D")
    elif plan.design in ("S", "C"):
        scopes = ("A", "B", "pop", "D")
    else:
        scopes = (plan.condition or "pop",)
    out = []
    for g in scopes:
        for f in fields:
            out.append((g, f))
        if g != "D":
            out.append((g, "V"))
    return out


def compare_keys(plan):
    keys = set()
    for g, f in estimand_keys(plan):
        keys.add(f"{g}.{f}")
        if f != "V":
            keys.add(f"{g}.W.{f}")
        for name in ("continuous", "grid"):
            for op in ("error", "square"):
                keys.add(f"{g}.{name}.{op}.{f}")
        if g != "D" and f in ("J1", "J2"):
            keys.add(f"{g}.zero.{f}")
    return keys


def marginal_keys(g, fields, descriptive):
    keys = {f"{g}.desc.{f}" for f in fields}
    if descriptive:
        for f in fields:
            if f != "Y":
                keys |= {f"{g}.K.{f}", f"{g}.zero.{f}"}
        return keys
    for f in fields:
        keys.add(f"{g}.{f}")
        if f == "Y":
            keys |= {f"{g}.V", f"{g}.W.Y", f"{g}.Y2"}
        else:
            keys |= {f"{g}.K.{f}", f"{g}.zero.{f}", f"{g}.s2.{f}", f"{g}.W.{f}"}
    return keys


def summary_keys(plan):
    fields = fields_of(plan)
    if plan.design == "I":
        keys = marginal_keys(plan.condition, fields, False)
    elif plan.design == "M":
        keys = set()
        for g in ("A", "B"):
            keys |= marginal_keys(g, fields, True)
        keys |= marginal_keys("pop", fields, False)
    elif plan.design in ("S", "C"):
        keys = set()
        for g in ("A", "B"):
            keys |= marginal_keys(g, fields, False)
        if plan.design == "C":
            keys.add("pair.n")
        for f in fields:
            keys |= {f"pop.desc.{f}", f"pop.{f}", f"D.{f}",
                     f"pair.cov.{f}", f"D.W.{f}", f"pop.W.{f}"}
            if f != "Y":
                keys |= {f"pop.K.{f}", f"pop.zero.{f}"}
            if f == "Y":
                keys |= {"D.correction", "pop.V", "pop.V_alt"}
    else:
        raise AssertionError(plan.design)
    keys.add("batch.units")
    return keys


def expected_valid_items(plan, rows):
    T = fields_of(plan) != ("Y",)
    fields = ("Y", "J1", "J2") if T else ("Y",)
    exp = {}

    def add(key, val, *, status=OK, flags=(), unit=_ANY):
        if unit is _ANY:
            unit = plan.unit if key.endswith(".desc.Y") else "1"
        exp[key] = (val, status, tuple(flags), unit)

    def group_full(g, recs, single=()):
        n = len(recs)
        # Response belongs to each input row's own group; the scope label g may
        # be the aggregate 'pop' label in design M.
        ys = [resp(r.group, r.x, r.z) for r in recs]
        mean, var, raw2 = mean_var(ys)
        add(f"{g}.desc.Y", mean, flags=("DESCRIPTIVE_ONLY",))
        add(f"{g}.Y", mean, flags=single)
        add(f"{g}.V", var, flags=single)
        add(f"{g}.W.Y", None if var is None else var / n, flags=single)
        add(f"{g}.Y2", raw2, flags=single)
        if T:
            for name, idx in (("J1", 0), ("J2", 1)):
                vals = [ev(y)[idx] for y in ys]
                hits = sum(vals)
                nf = (("NO_HITS",) if hits == 0 else
                      ("ALL_HITS",) if hits == n else ())
                m, s2, _ = mean_var(vals)
                add(f"{g}.desc.{name}", m, flags=("DESCRIPTIVE_ONLY",))
                add(f"{g}.K.{name}", int(hits), flags=nf)
                add(f"{g}.zero.{name}", int(hits == 0), flags=nf)
                add(f"{g}.{name}", m, flags=single)
                add(f"{g}.s2.{name}", s2, flags=single)
                add(f"{g}.W.{name}", None if s2 is None else s2 / n, flags=single)

    if plan.design == "I":
        g = plan.condition
        group_full(g, [r for r in rows if r.group == g])
    elif plan.design == "M":
        for g in ("A", "B"):
            recs = [r for r in rows if r.group == g]
            if not recs:
                for f in fields:
                    add(f"{g}.desc.{f}", None, status=MISSING)
                for name in ("J1", "J2"):
                    add(f"{g}.K.{name}", None, status=MISSING)
                    add(f"{g}.zero.{name}", None, status=OUT)
                continue
            ys = [resp(g, r.x, r.z) for r in recs]
            m, _, _ = mean_var(ys)
            add(f"{g}.desc.Y", m, flags=("DESCRIPTIVE_ONLY",))
            for name, idx in (("J1", 0), ("J2", 1)):
                vals = [ev(y)[idx] for y in ys]
                hits = sum(vals)
                nf = (("NO_HITS",) if hits == 0 else
                      ("ALL_HITS",) if hits == len(vals) else ())
                add(f"{g}.desc.{name}", Q(sum(vals), len(vals)),
                    flags=("DESCRIPTIVE_ONLY",))
                add(f"{g}.K.{name}", int(hits),
                    flags=nf + ("DESCRIPTIVE_ONLY",))
                add(f"{g}.zero.{name}", None, status=OUT)
        single = ("SINGLE_GROUP_DRAW",) if len({r.group for r in rows}) == 1 else ()
        group_full("pop", rows, single=single)
    elif plan.design in ("S", "C"):
        k = plan.n // 2
        recs = {g: [r for r in rows if r.group == g] for g in ("A", "B")}
        assert len(recs["A"]) == k and len(recs["B"]) == k
        for g in ("A", "B"):
            group_full(g, recs[g])
        ysA = [resp("A", r.x, r.z) for r in recs["A"]]
        ysB = [resp("B", r.x, r.z) for r in recs["B"]]
        stats = {}
        for g, ys in (("A", ysA), ("B", ysB)):
            m, v, raw2 = mean_var(ys)
            d = {"Y": (m, v, raw2)}
            for name, idx in (("J1", 0), ("J2", 1)):
                vals = [ev(y)[idx] for y in ys]
                mm, vv, rr = mean_var(vals)
                d[name] = (Q(mm), Q(vv), Q(rr))
            stats[g] = d
        if plan.design == "C":
            pmap = {}
            for row in rows:
                pmap.setdefault(row.pair, {})[row.group] = row
            assert len(pmap) == k
            paired = {}
            for pk, members in pmap.items():
                assert set(members) == {"A", "B"}
                assert (members["A"].x, members["A"].z) == (
                    members["B"].x, members["B"].z)
                paired[pk] = (members["A"], members["B"])
            pair_list = [paired[p] for p in sorted(paired)]
        w = plan.w

        def cov_calc(valsA, valsB, mA, mB):
            return sum((a - mA) * (b - mB)
                       for a, b in zip(valsA, valsB)) / (k - 1)

        for f in fields:
            if f == "Y":
                va, vb = stats["A"]["Y"][1], stats["B"]["Y"][1]
                ma, mb = stats["A"]["Y"][0], stats["B"]["Y"][0]
            else:
                idx = 0 if f == "J1" else 1
                jA = [ev(y)[idx] for y in ysA]
                jB = [ev(y)[idx] for y in ysB]
                ma, va, _ = mean_var(jA)
                mb, vb, _ = mean_var(jB)
            add(f"pop.desc.{f}", (ma + mb) / 2, flags=("DESCRIPTIVE_ONLY",))
            if f != "Y":
                idx = 0 if f == "J1" else 1
                jA = [ev(y)[idx] for y in ysA]
                jB = [ev(y)[idx] for y in ysB]
                hits = sum(jA) + sum(jB)
                nf = (("NO_HITS",) if hits == 0 else
                      ("ALL_HITS",) if hits == len(rows) else ())
                add(f"pop.K.{f}", int(hits), flags=nf)
                add(f"pop.zero.{f}", int(hits == 0), flags=nf)
            add(f"D.{f}", mb - ma)
            add(f"pop.{f}", w * ma + (1 - w) * mb)
            if plan.design == "C":
                if f == "Y":
                    a_vals = [resp("A", t[0].x, t[0].z) for t in pair_list]
                    b_vals = [resp("B", t[1].x, t[1].z) for t in pair_list]
                else:
                    idx = 0 if f == "J1" else 1
                    a_vals = [ev(resp("A", t[0].x, t[0].z))[idx] for t in pair_list]
                    b_vals = [ev(resp("B", t[1].x, t[1].z))[idx] for t in pair_list]
                cov = cov_calc(a_vals, b_vals, ma, mb)
                wseq = [w * a + (1 - w) * b for a, b in zip(a_vals, b_vals)]
                dseq = [b - a for a, b in zip(a_vals, b_vals)]
                wm = mean_var(wseq)[1] / k
                dw = mean_var(dseq)[1] / k
                assert dw == (va + vb - 2 * cov) / k
                assert wm == (w * w * va + (1 - w) ** 2 * vb
                              + 2 * w * (1 - w) * cov) / k
                add(f"pair.cov.{f}", cov, flags=())
            else:
                cov = 0
                add(f"pair.cov.{f}", 0, flags=("DESIGN_ZERO",))
                dw = (va + vb) / k
                wm = (w * w * va + (1 - w) ** 2 * vb) / k
            add(f"D.W.{f}", dw)
            add(f"pop.W.{f}", wm)
        diff = stats["B"]["Y"][0] - stats["A"]["Y"][0]
        dw_y = exp["D.W.Y"][0]
        correction = diff * diff - dw_y
        flags = ("NEGATIVE_CORRECTION",) if correction < 0 else ()
        add("D.correction", Q(correction), flags=flags)
        pop_y = exp["pop.Y"][0]
        pop_w = exp["pop.W.Y"][0]
        v_raw = (w * stats["A"]["Y"][2] + (1 - w) * stats["B"]["Y"][2]
                 - pop_y * pop_y + pop_w)
        v_alt = (w * stats["A"]["Y"][1] + (1 - w) * stats["B"]["Y"][1]
                 + w * (1 - w) * correction)
        assert v_raw == v_alt
        add("pop.V", Q(v_raw), flags=flags)
        add("pop.V_alt", Q(v_alt), flags=flags)
        if plan.design == "C":
            add("pair.n", int(k))
    else:
        raise AssertionError(plan.design)

    add("batch.units", int(plan.n // 2 if plan.design == "C" else plan.n))
    return exp


# ---------------------------------------------------------------------------
# Assertion helpers
# ---------------------------------------------------------------------------

def check_item(item, value, *, status=OK, flags=None, unit=_ANY,
               target="simulation", version=VERSION):
    assert type(item) is r4.Item, (item, type(item))
    assert item.version == version
    assert item.status == status, (item.condition, item.metric, item.status,
                                   item.reason, status)
    if status != OK:
        assert item.value is None
        assert item.flags == ()
        assert isinstance(item.reason, str) and item.reason
    else:
        if type(value) is int:
            assert type(item.value) is int, (item.condition, item.metric, type(item.value))
            assert item.value == value, (item.condition, item.metric, item.value, value)
        elif isinstance(value, Q):
            assert type(item.value) is Q, (item.condition, item.metric, type(item.value))
            assert item.value == value, (item.condition, item.metric, item.value, value)
        else:
            assert type(item.value) is type(value), (item, value)
            assert item.value == value
        assert item.reason == ""
        if flags is not None:
            assert item.flags == tuple(flags), (item.condition, item.metric,
                                                item.flags, flags)
    if unit is not _ANY:
        assert item.unit == unit, (item.condition, item.metric, item.unit, unit)
    assert item.target == target


def assert_valid_summary(s, plan, rows, *, r=0, seed=None):
    assert type(s) is r4.Summary
    assert s.version == VERSION
    assert s.plan == plan
    assert s.r == r and s.seed == seed
    exp = expected_valid_items(plan, rows)
    assert set(s.items) == set(exp), set(s.items) ^ set(exp)
    assert set(s.items) == summary_keys(plan), set(s.items) ^ summary_keys(plan)
    for key, (val, status, flags, unit) in exp.items():
        item = s.items[key]
        if status == OK:
            check_item(item, val, status=OK, flags=flags, unit=unit)
        else:
            check_item(item, None, status=status, unit=unit)
    expected_counts = dict.fromkeys(plan.groups, 0)
    expected_counts.update(Counter(r.group for r in rows))
    assert s.counts == expected_counts
    meta = s.metadata
    assert meta["version"] == VERSION
    assert meta["plan"] == plan
    assert meta["model"] == ("P-v1" if plan.condition in ("P0", "P1") else "T-v1")
    assert meta["unit"] == plan.unit
    assert meta["target"] == plan.target
    assert meta["groups"] == {g: SUPPORTS[g] for g in plan.groups}
    assert meta["counts"] == expected_counts
    assert meta["planned"] == plan.n
    assert meta["completed"] == len(rows)
    assert meta["failures"] == ()
    assert meta["planned_independent_units"] == (
        plan.n // 2 if plan.design == "C" else plan.n)
    assert meta["batch"] == r and meta["seed"] == seed
    assert meta["stream"] == ("local Random" if seed is not None else "fixture")
    assert meta["law"] == ("non-grid fixture" if plan.m is None else "grid")
    if plan.design == "C":
        assert isinstance(s.pairs, dict) and len(s.pairs) == plan.n // 2
        for r0 in rows:
            if r0.group == "A":
                assert s.pairs[r0.pair][0] == r0.key
            else:
                assert s.pairs[r0.pair][1] == r0.key
    else:
        assert s.pairs is None


def zero_reason_ind(miss, continuous_miss):
    if miss is None:
        return "UNRESOLVED"
    if miss < 1:
        return "SAMPLING_ZERO"
    if miss == 1 and continuous_miss is not None and continuous_miss < 1:
        return "GRID_EXCLUSION"
    return "UNRESOLVED"


def problem_tuple(t):
    val, status, flags, unit = t
    if status != OK:
        return status
    if "DESCRIPTIVE_ONLY" in flags:
        return MISSING
    if unit != "1":
        return CONFLICT
    return None


def problem_ref(t):
    val, status = t
    if status != OK:
        return status
    return None


def check_contributions_from_rows(plan, rows, c, *, r=0, seed=None):
    exp_sum = expected_valid_items(plan, rows)
    exp_cont = expected_reference(plan, None)
    exp_grid = expected_reference(plan, plan.m) if plan.m is not None else None
    assert isinstance(c, r4.Contributions)
    assert c.version == VERSION
    assert c.plan == plan and c.r == r and c.seed == seed
    assert set(c) == compare_keys(plan), set(c) ^ compare_keys(plan)
    for g, f in estimand_keys(plan):
        sk = f"{g}.{f}"
        t = exp_sum[sk]
        val, status, flags, unit = t
        check_item(c[sk], val if status == OK else None, status=status,
                   flags=flags if status == OK else None, unit=unit)
        if f != "V":
            wk = f"{g}.W.{f}"
            tw = exp_sum[wk]
            check_item(c[wk], tw[0] if tw[1] == OK else None,
                       status=tw[1], flags=tw[2] if tw[1] == OK else None,
                       unit=tw[3])
        pstat = problem_tuple(t)
        for name, ref in (("continuous", exp_cont), ("grid", exp_grid)):
            if pstat:
                err = pstat
                refval = None
            elif ref is None:
                err = MISSING
                refval = None
            else:
                rt = ref.get(sk)
                if rt is None:
                    err = MISSING
                    refval = None
                elif rt[1] != OK:
                    err = rt[1]
                    refval = None
                else:
                    err = None
                    refval = rt[0]
            ek = f"{g}.{name}.error.{f}"
            sqk = f"{g}.{name}.square.{f}"
            if err:
                check_item(c[ek], None, status=err, unit="1")
                check_item(c[sqk], None, status=err, unit="1")
            else:
                e_val = val - refval
                check_item(c[ek], e_val, status=OK, flags=(), unit="1")
                check_item(c[sqk], e_val * e_val, status=OK, flags=(), unit="1")
        if g != "D" and f in ("J1", "J2"):
            zk = f"{g}.zero.{f}"
            tz = exp_sum[zk]
            deps = [exp_sum[f"{g}.K.{f}"]]
            if g == "pop" and plan.design == "C":
                deps.append(exp_sum["pair.n"])
            issues = [x for x in [problem_tuple(tz)]
                      + [problem_tuple(d) for d in deps] if x]
            if issues:
                issue = min(issues, key=lambda s: ORDER.index(s))
                check_item(c[zk], None, status=issue, unit="1")
            else:
                zval = tz[0]
                zflags = tuple(tz[2])
                if zval == 1:
                    mk = f"{g}.miss.{f}"
                    cont_item = exp_cont[mk]
                    actual_item = exp_grid[mk] if plan.m is not None else cont_item
                    ps = [x for x in (problem_ref(actual_item),
                                      problem_ref(cont_item)) if x]
                    if ps:
                        issue = min(ps, key=lambda s: ORDER.index(s))
                        check_item(c[zk], None, status=issue, unit="1")
                        continue
                    reason = zero_reason_ind(actual_item[0], cont_item[0])
                    zflags = zflags + (reason,)
                check_item(c[zk], zval, status=OK, flags=zflags, unit="1")


def build_compare_expected(plan, exp_sum):
    """Derive every compare() item from independently expected summary items."""
    exp_cont = expected_reference(plan, None)
    exp_grid = expected_reference(plan, plan.m) if plan.m is not None else None
    out = {}
    for g, f in estimand_keys(plan):
        sk = f"{g}.{f}"
        val, status, flags, unit = exp_sum[sk]
        out[sk] = (status, val if status == OK else None,
                   tuple(flags) if status == OK else (), "1")
        if f != "V":
            wk = f"{g}.W.{f}"
            tw = exp_sum[wk]
            out[wk] = (tw[1], tw[0] if tw[1] == OK else None,
                       tuple(tw[2]) if tw[1] == OK else (), "1")
        pstat = problem_tuple(exp_sum[sk])
        for name, ref in (("continuous", exp_cont), ("grid", exp_grid)):
            if pstat:
                err = pstat
                refval = None
            elif ref is None:
                err = MISSING
                refval = None
            else:
                rt = ref.get(sk)
                if rt is None:
                    err = MISSING
                    refval = None
                elif rt[1] != OK:
                    err = rt[1]
                    refval = None
                else:
                    err = None
                    refval = rt[0]
            ek = f"{g}.{name}.error.{f}"
            sqk = f"{g}.{name}.square.{f}"
            if err:
                out[ek] = (err, None, (), "1")
                out[sqk] = (err, None, (), "1")
            else:
                e_val = val - refval
                out[ek] = (OK, e_val, (), "1")
                out[sqk] = (OK, e_val * e_val, (), "1")
        if g != "D" and f in ("J1", "J2"):
            zk = f"{g}.zero.{f}"
            tz = exp_sum[zk]
            deps = [exp_sum[f"{g}.K.{f}"]]
            if g == "pop" and plan.design == "C":
                deps.append(exp_sum["pair.n"])
            issues = [x for x in [problem_tuple(tz)]
                      + [problem_tuple(d) for d in deps] if x]
            if issues:
                issue = min(issues, key=lambda s: ORDER.index(s))
                out[zk] = (issue, None, (), "1")
            else:
                zval = tz[0]
                zflags = tuple(tz[2])
                if zval == 1:
                    mk = f"{g}.miss.{f}"
                    cont_item = exp_cont[mk]
                    actual_item = (exp_grid[mk] if plan.m is not None
                                   else cont_item)
                    ps = [x for x in (problem_ref(actual_item),
                                      problem_ref(cont_item)) if x]
                    if ps:
                        issue = min(ps, key=lambda s: ORDER.index(s))
                        out[zk] = (issue, None, (), "1")
                        continue
                    zflags = zflags + (
                        zero_reason_ind(actual_item[0], cont_item[0]),)
                out[zk] = (OK, zval, zflags, "1")
    return out


def expected_valid_compare(plan, rows):
    return build_compare_expected(plan, expected_valid_items(plan, rows))


def assert_compare_expected(c, exp_map):
    assert isinstance(c, r4.Contributions)
    assert set(c) == set(exp_map), set(c) ^ set(exp_map)
    for key, (status, val, flags, unit) in exp_map.items():
        item = c[key]
        if status == OK:
            check_item(item, val, status=OK, flags=flags, unit=unit)
        else:
            check_item(item, None, status=status, unit=unit)


def uniform_compare_expected(plan, status):
    return {key: (status, None, (), "1") for key in compare_keys(plan)}


def make_plan(**kw):
    d = dict(design="I", n=1, condition=None, w=None, m=None, basis="L",
             source=None, target="simulation", unit="1", support_ok=True,
             partition_ok=True, dependent=False, shared=False)
    d.update(kw)
    return r4.Plan(**d)


def make_row(key, group, x, z, y=None, pair=None):
    x, z = Q(x), Q(z)
    yy = resp(group, x, z) if y is None else Q(y)
    return Row(key, group, x, z, yy, pair)


def batch_for(plan, rows, r=0, seed=None, failures=()):
    return r4.Batch(plan, tuple(rows), r, seed, tuple(failures), ())


def cont_plan(design, n, condition=None, w=None, m=None):
    return make_plan(design=design, n=n, condition=condition, w=w, m=m,
                     basis="UQ-SAMPLE-01-r4 §1.1",
                     source=("src" if w is not None else None))


# ---------------------------------------------------------------------------
# Group 1: continuous moments and precision
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("design,condition,w", [
    ("I", "P0", None), ("I", "P1", None),
    ("I", "A", None), ("I", "B", None),
    ("M", None, Q(1, 2)), ("M", None, Q(9, 10)),
])
@pytest.mark.parametrize("n", [2, 100, 400])
def test_g1_continuous_reference_and_difference_route(design, condition, w, n):
    plan = cont_plan(design, n, condition, w, None)
    ref = r4.reference(plan)
    exp = expected_reference(plan, None)
    assert set(ref) == set(exp)
    for key, (val, status) in exp.items():
        if status == OK:
            check_item(ref[key], val, flags=(), unit="1")
        else:
            check_item(ref[key], None, status=status, unit="1")
    if design == "I":
        raw = raw_continuous(condition)
        p1, p2 = cont_probs(condition)
        mean, var, m4 = central4(raw)
        assert ref[f"{condition}.Y"].value == mean
        assert ref[f"{condition}.V"].value == var
        assert ref[f"{condition}.m4"].value == m4
        if n == 2:
            assert (m4 + var * var) / 2 == ref[f"{condition}.W.V"].value
            assert var / 2 == ref[f"{condition}.W.Y"].value
        assert ref[f"{condition}.W.Y"].value == var / n
        assert ref[f"{condition}.W.V"].value == w_var_s2(n, var, m4)
        if condition == "P0":
            assert mean == Q(1, 3) and var == Q(4, 45) and m4 == Q(16, 945)
        if condition == "P1":
            assert var == Q(1, 5) and m4 == Q(709, 4725)
        if condition == "A":
            assert mean == Q(53, 150) and var == Q(2891, 22500)
        if condition == "B":
            assert mean == Q(31, 75) and var == Q(1364, 5625)
    else:
        rawA, rawB = raw_continuous("A"), raw_continuous("B")
        raw = mix_raw(rawA, rawB, w)
        mean, var, m4 = central4(raw)
        assert ref["pop.Y"].value == mean
        assert ref["pop.V"].value == var
        assert ref["pop.m4"].value == m4
        if n == 2:
            assert (m4 + var * var) / 2 == ref["pop.W.V"].value
        assert ref["pop.W.V"].value == w_var_s2(n, var, m4)
        p1a, p2a = cont_probs("A")
        p1b, p2b = cont_probs("B")
        p1 = w * p1a + (1 - w) * p1b
        p2 = w * p2a + (1 - w) * p2b
        assert ref["pop.W.J1"].value == p1 * (1 - p1) / n
        assert ref["pop.W.J2"].value == p2 * (1 - p2) / n


def test_g1_later_budget_scaling():
    for design, condition, w in (("I", "P0", None), ("I", "P1", None),
                                 ("I", "A", None), ("I", "B", None),
                                 ("M", None, Q(1, 2)), ("M", None, Q(9, 10))):
        p100 = cont_plan(design, 100, condition, w, None)
        p400 = cont_plan(design, 400, condition, w, None)
        r100, r400 = r4.reference(p100), r4.reference(p400)
        if design == "I":
            g = condition
            assert r400[f"{g}.W.Y"].value * 4 == r100[f"{g}.W.Y"].value
            raw = raw_continuous(g)
            mean, var, m4 = central4(raw)
            assert r100[f"{g}.W.V"].value == w_var_s2(100, var, m4)
            assert r400[f"{g}.W.V"].value == w_var_s2(400, var, m4)
        else:
            raw = mix_raw(raw_continuous("A"), raw_continuous("B"), w)
            mean, var, m4 = central4(raw)
            assert r400["pop.W.Y"].value * 4 == r100["pop.W.Y"].value
            assert r100["pop.W.V"].value == w_var_s2(100, var, m4)
            assert r400["pop.W.V"].value == w_var_s2(400, var, m4)


def test_g1_equal_fraction_weights_and_numeric_types():
    raw = mix_raw(raw_continuous("A"), raw_continuous("B"), Q(9, 10))
    mean, var, m4 = central4(raw)
    for w in (Q(9, 10), Q(18, 20)):
        p = cont_plan("M", 100, None, w, None)
        ref = r4.reference(p)
        assert ref["pop.Y"].value == mean
        assert ref["pop.W.Y"].value == var / 100
        assert ref["pop.W.V"].value == w_var_s2(100, var, m4)
    assert Q(18, 20) == Q(9, 10)
    # bool is not a count
    p_bool = replace(cont_plan("I", 1, "P0", None, None), n=True)
    check_item(r4.reference(p_bool)["batch.units"], None, status=INVALID)
    # bad row coordinate/response types
    p = make_plan(design="I", n=1, condition="P0", basis="L")
    for bad_x, bad_y in [(0.0, Q(0)), (Q(0), Decimal("0")), ("0", Q(0)),
                         (Q(0), 0.0)]:
        row = Row(0, "P0", bad_x, Q(0), bad_y, None)
        s = r4.summarize(r4.Batch(p, (row,), 0, None, (), ()))
        check_item(s["P0.desc.Y"], None, status=INVALID, unit="1")
        check_item(s["P0.Y"], None, status=INVALID, unit="1")
    # bool implementation key is invalid
    s = r4.summarize(r4.Batch(
        p, (Row(True, "P0", Q(1, 2), Q(0), Q(1, 4), None),), 0, None, (), ()))
    check_item(s["P0.desc.Y"], None, status=INVALID, unit="1")
    # invalid weight types/ranges
    for bad_w in (0.9, Decimal("0.9"), "9/10", True, Q(3, 2)):
        pw = make_plan(design="M", n=100, w=bad_w, basis="L", source="src",
                       partition_ok=True)
        ref = r4.reference(pw)
        check_item(ref["pop.Y"], None, status=INVALID, unit="1")
        assert ref["pop.Y"].value is None


# ---------------------------------------------------------------------------
# Group 2: exact arithmetic, P0 fixture and m=2
# ---------------------------------------------------------------------------

def test_g2_p0_fixture_reorder_constant_and_single():
    p3 = make_plan(design="I", n=3, condition="P0", basis="L")
    rows = [make_row(0, "P0", 0, 0), make_row(1, "P0", Q(1, 2), 0),
            make_row(2, "P0", 1, 0)]
    s = r4.summarize(batch_for(p3, rows))
    assert_valid_summary(s, p3, rows)
    check_item(s["P0.Y"], Q(5, 12), unit="1")
    check_item(s["P0.V"], Q(13, 48), unit="1")
    check_item(s["P0.W.Y"], Q(13, 144), unit="1")
    check_item(s["P0.Y2"], Q(17, 48), unit="1")
    s_rev = r4.summarize(batch_for(p3, list(reversed(rows))))
    assert s_rev.items == s.items
    assert_valid_summary(s_rev, p3, list(reversed(rows)))
    # different keys, same constant coordinate/value remain legal
    dup_rows = [make_row(k, "P0", 0, 0) for k in (0, 1, 2)]
    sdup = r4.summarize(batch_for(p3, dup_rows))
    assert_valid_summary(sdup, p3, dup_rows)
    check_item(sdup["P0.Y"], Q(0), unit="1")
    check_item(sdup["P0.V"], Q(0), unit="1")
    # single row: point mean available, V/W.Y unavailable
    p1 = make_plan(design="I", n=1, condition="P0", basis="L")
    one = [make_row(0, "P0", 0, 0)]
    s1 = r4.summarize(batch_for(p1, one))
    assert set(s1.items) == summary_keys(p1)
    check_item(s1["P0.desc.Y"], Q(0), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s1["P0.Y"], Q(0), flags=(), unit="1")
    check_item(s1["P0.V"], None, status=MISSING, unit="1")
    check_item(s1["P0.W.Y"], None, status=MISSING, unit="1")
    check_item(s1["P0.Y2"], Q(0), flags=(), unit="1")
    check_item(s1["batch.units"], 1, flags=(), unit="1")
    c = r4.compare(s1)
    assert set(c) == compare_keys(p1)
    check_item(c["P0.V"], None, status=MISSING, unit="1")
    check_item(c["P0.W.Y"], None, status=MISSING, unit="1")


def test_g2_m2_single_full_grid():
    p = make_plan(design="I", n=16, condition="P0", m=2, basis="L")
    m = 2
    coords = [Q(s * (2 * l + 1), 2 * m) for l in range(m) for s in (-1, 1)]
    assert set(coords) == {Q(-3, 4), Q(-1, 4), Q(1, 4), Q(3, 4)}
    points = [(x, z) for x in coords for z in coords]
    assert len(points) == 16
    full = [make_row(k, "P0", x, z) for k, (x, z) in enumerate(points)]
    s = r4.summarize(batch_for(p, full))
    assert_valid_summary(s, p, full)
    check_item(s["P0.desc.Y"], Q(5, 16), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s["P0.Y"], Q(5, 16), flags=(), unit="1")
    check_item(s["P0.V"], Q(1, 15), flags=(), unit="1")
    check_item(s["P0.W.Y"], Q(1, 240), flags=(), unit="1")
    check_item(s["P0.Y2"], Q(41, 256), flags=(), unit="1")
    # grid distribution moments
    ys = [resp("P0", x, z) for x, z in points]
    mean, _, raw2 = mean_var(ys)
    assert mean == Q(5, 16) and raw2 == Q(41, 256)
    var = raw2 - mean * mean
    assert var == Q(1, 16)
    m4 = sum((y - mean) ** 4 for y in ys) / len(ys)
    assert m4 == Q(1, 256)


def test_g2_m2_all_ordered_double_row_batches():
    p2 = make_plan(design="I", n=2, condition="P0", m=2, basis="L")
    coords = [Q(s * (2 * l + 1), 4) for l in range(2) for s in (-1, 1)]
    points = [(x, z) for x in coords for z in coords]
    assert len(points) == 16
    means, variances, wvars = [], [], []
    for i, (x1, z1) in enumerate(points):
        for j, (x2, z2) in enumerate(points):
            rows = [make_row(0, "P0", x1, z1), make_row(1, "P0", x2, z2)]
            s = r4.summarize(batch_for(p2, rows))
            assert_valid_summary(s, p2, rows)
            y1, y2 = resp("P0", x1, z1), resp("P0", x2, z2)
            mean = (y1 + y2) / 2
            s2 = (y1 - y2) ** 2 / 2
            check_item(s["P0.Y"], mean, flags=(), unit="1")
            check_item(s["P0.V"], s2, flags=(), unit="1")
            check_item(s["P0.W.Y"], s2 / 2, flags=(), unit="1")
            means.append(mean)
            variances.append(s2)
            wvars.append(s2 / 2)
    assert len(means) == 256
    assert Counter(means) == {Q(1, 16): 64, Q(5, 16): 128, Q(9, 16): 64}
    assert Counter(variances) == {Q(0): 128, Q(1, 8): 128}
    assert Counter(wvars) == {Q(0): 128, Q(1, 16): 128}
    assert sum(means) / 256 == Q(5, 16)
    assert sum(variances) / 256 == Q(1, 16)
    assert sum(wvars) / 256 == Q(1, 32)
    assert sum((v - Q(1, 16)) ** 2 for v in variances) / 256 == Q(1, 256)
    assert sum(v * v for v in variances) / 256 == Q(1, 128)


def test_g2_exact_types_int_vs_fraction_accumulation():
    p = make_plan(design="I", n=2, condition="P0", basis="L")
    rows_int = [Row(0, "P0", 0, 0, 0, None), Row(1, "P0", 1, 0, 1, None)]
    rows_q = [Row(0, "P0", Q(0), Q(0), Q(0), None),
              Row(1, "P0", Q(1), Q(0), Q(1), None)]
    s1 = r4.summarize(batch_for(p, rows_int))
    s2 = r4.summarize(batch_for(p, rows_q))
    assert s1.items == s2.items
    assert_valid_summary(s1, p, rows_q)
    check_item(s1["P0.Y"], Q(1, 2), flags=(), unit="1")
    check_item(s1["P0.V"], Q(1, 2), flags=(), unit="1")
    check_item(s1["P0.W.Y"], Q(1, 4), flags=(), unit="1")
    # invalid bool count and decimal/string coordinates already rejected in group 1;
    # direct integer accumulation matches Fraction for three-row fixture too
    p3 = make_plan(design="I", n=3, condition="P0", basis="L")
    rows_i3 = [Row(0, "P0", 0, 0, 0, None),
               Row(1, "P0", Q(1, 2), Q(0), Q(1, 4), None),
               Row(2, "P0", 1, 0, 1, None)]
    s3 = r4.summarize(batch_for(p3, rows_i3))
    assert_valid_summary(s3, p3, rows_i3)
    check_item(s3["P0.Y"], Q(5, 12), flags=(), unit="1")


# ---------------------------------------------------------------------------
# Group 3: events, strict boundaries and grid diagnostics
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("group", ["A", "B"])
def test_g3_t_row_boundaries_and_batches(group):
    q = TAIL[group]
    p4 = make_plan(design="I", n=4, condition=group, basis="L")
    specs = [(group, 0, 0), (group, 1, 1 - q), (group, Q(1, 2), 1), (group, 1, 1)]
    rows = [make_row(i, g, x, z) for i, (g, x, z) in enumerate(specs)]
    ys = [resp(g, x, z) for g, x, z in specs]
    assert ys == [Q(0), Q(1), Q(9, 4), Q(3)]
    assert [ev(y) for y in ys] == [(0, 0), (0, 0), (1, 0), (1, 1)]
    s = r4.summarize(batch_for(p4, rows))
    assert_valid_summary(s, p4, rows)
    c = r4.compare(s)
    check_contributions_from_rows(p4, rows, c)
    check_item(s["batch.units"], 4, flags=(), unit="1")
    # first two rows only: equality |Z|=1-q is NOT in tail
    p2 = make_plan(design="I", n=2, condition=group, basis="L")
    first = rows[:2]
    s2 = r4.summarize(batch_for(p2, first))
    assert_valid_summary(s2, p2, first)
    c2 = r4.compare(s2)
    check_item(s2[f"{group}.K.J1"], 0, flags=("NO_HITS",), unit="1")
    check_item(s2[f"{group}.K.J2"], 0, flags=("NO_HITS",), unit="1")
    check_item(s2[f"{group}.zero.J1"], 1, flags=("NO_HITS",), unit="1")
    check_item(s2[f"{group}.zero.J2"], 1, flags=("NO_HITS",), unit="1")
    for f in ("J1", "J2"):
        check_item(c2[f"{group}.zero.{f}"], 1, status=OK,
                   flags=("NO_HITS", "SAMPLING_ZERO"), unit="1")
    # two distinct keys both at (1,1) -> ALL_HITS
    both = [make_row(0, group, 1, 1), make_row(1, group, 1, 1)]
    s3 = r4.summarize(batch_for(p2, both))
    assert_valid_summary(s3, p2, both)
    check_item(s3[f"{group}.K.J1"], 2, flags=("ALL_HITS",), unit="1")
    check_item(s3[f"{group}.K.J2"], 2, flags=("ALL_HITS",), unit="1")
    check_item(s3[f"{group}.zero.J1"], 0, flags=("ALL_HITS",), unit="1")
    check_item(s3[f"{group}.zero.J2"], 0, flags=("ALL_HITS",), unit="1")


def test_g3_continuous_full_miss_zero_reasons():
    for group in ("A", "B"):
        p = make_plan(design="I", n=100, condition=group, basis="L")
        rows = [make_row(k, group, 0, 0) for k in range(100)]
        s = r4.summarize(batch_for(p, rows))
        assert_valid_summary(s, p, rows)
        c = r4.compare(s)
        check_contributions_from_rows(p, rows, c)
        for field in ("J1", "J2"):
            item = c[f"{group}.zero.{field}"]
            assert item.status == OK and item.value == 1
            assert item.flags == ("NO_HITS", "SAMPLING_ZERO")
    for w in WEIGHTS:
        p = make_plan(design="M", n=100, w=w, basis="L", source="src")
        rows = [make_row(k, "A" if k % 2 == 0 else "B", 0, 0) for k in range(100)]
        s = r4.summarize(batch_for(p, rows))
        assert_valid_summary(s, p, rows)
        c = r4.compare(s)
        check_contributions_from_rows(p, rows, c)
        for field in ("J1", "J2"):
            item = c[f"pop.zero.{field}"]
            assert item.status == OK and item.value == 1
            assert item.flags == ("NO_HITS", "SAMPLING_ZERO")
        # theoretical miss tail positive and strictly below one
        ref = expected_reference(p, None)
        p_mix = (w * cont_probs("A")[0] + (1 - w) * cont_probs("B")[0])
        assert ref["pop.miss.J1"][0] == (1 - p_mix) ** 100
        assert 0 < ref["pop.miss.J1"][0] < 1


def test_g3_support_diagnostics_and_unresolved():
    assert r4.t_support_diagnostic() == "IMPOSSIBLE_EVENT"
    assert sample.zero_reason(empty_support=True) == "IMPOSSIBLE_EVENT"
    assert sample.zero_reason(miss=Q(9, 10), continuous_miss=Q(9, 10)) == "SAMPLING_ZERO"
    assert sample.zero_reason(miss=Q(1), continuous_miss=Q(99, 100)) == "GRID_EXCLUSION"
    assert sample.zero_reason(miss=None, continuous_miss=None) == "UNRESOLVED"
    assert sample.zero_reason(miss=None, continuous_miss=Q(1, 2)) == "UNRESOLVED"
    with pytest.raises(ValueError):
        sample.zero_reason(miss=Q(0), continuous_miss=Q(0))
    # T: max Y is 3, so Y>3 has empty support
    assert max(resp("A", 1, 1), resp("B", 1, 1)) == Q(3)
    # missing support / missing sampling law evidence cannot fabricate SAMPLING_ZERO
    p_unknown = make_plan(design="I", n=100, condition="A", basis="L", support_ok=None)
    rows = [make_row(k, "A", 0, 0) for k in range(100)]
    s = r4.summarize(batch_for(p_unknown, rows))
    assert s["A.zero.J1"].status != OK
    assert "SAMPLING_ZERO" not in s["A.zero.J1"].flags
    c = r4.compare(s)
    assert c["A.zero.J1"].status != OK
    assert "SAMPLING_ZERO" not in c["A.zero.J1"].flags
    p_no_law = make_plan(design="I", n=100, condition="A", basis=None)
    s_law = r4.summarize(batch_for(p_no_law, rows))
    assert s_law["A.zero.J1"].status != OK
    c_law = r4.compare(s_law)
    assert c_law["A.zero.J1"].status != OK
    assert "SAMPLING_ZERO" not in c_law["A.zero.J1"].flags
    # both events checked
    for field in ("J1", "J2"):
        assert s["A.zero." + field].status != OK
        assert c["A.zero." + field].status != OK
        assert s_law["A.zero." + field].status != OK
        assert c_law["A.zero." + field].status != OK


@pytest.mark.parametrize("m,a", [(100, Q(1, 200)), (32, Q(1, 64))])
def test_g3_strict_event_grids_two_events_r2(m, a):
    p = make_plan(design="I", n=2, condition="A", m=m, basis="L")
    rows = [make_row(0, "A", a, a), make_row(1, "A", -a, -a)]
    assert all(ev(resp("A", r.x, r.z)) == (0, 0) for r in rows)
    assert all(resp("A", r.x, r.z) == a * a for r in rows)
    contribs = {}
    exp_map = expected_valid_compare(p, rows)
    for rr in (0, 1):
        b = batch_for(p, rows, r=rr)
        s = r4.summarize(b)
        assert_valid_summary(s, p, rows, r=rr, seed=None)
        c = r4.compare(s)
        assert_compare_expected(c, exp_map)
        contribs[rr] = c
        for field in ("J1", "J2"):
            z = c[f"A.zero.{field}"]
            assert z.status == OK and z.value == 1
            expected = "SAMPLING_ZERO" if m == 100 else "GRID_EXCLUSION"
            assert expected in z.flags, (m, field, z.flags)
            check_item(s[f"A.K.{field}"], 0, flags=("NO_HITS",), unit="1")
            check_item(s[f"A.zero.{field}"], 1, flags=("NO_HITS",), unit="1")
    rep = r4.repeat(p, contribs, planned=2)
    check_repeat_series(rep, p, contribs, 2, {0: exp_map, 1: exp_map})
    assert rep.completed == 2 and rep.failed == 0 and rep.unexecuted == 0
    for field in ("J1", "J2"):
        assert rep.available[f"A.zero.{field}"] == 2
        check_item(rep.items[f"A.mean.zero.{field}"], Q(1), flags=(), unit="1")
        check_item(rep.items[f"A.mcse2.zero.{field}"], Q(0), flags=(), unit="1")


# ---------------------------------------------------------------------------
# Group 4: same-budget continuous T designs M/S/C
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("design", ["M", "S", "C"])
@pytest.mark.parametrize("w", WEIGHTS)
def test_g4_t_designs_continuous_reference(design, w):
    p = cont_plan(design, 100, None, w, None)
    ref = r4.reference(p)
    exp = expected_reference(p, None)
    assert set(ref) == set(exp)
    for key, (val, status) in exp.items():
        if status == OK:
            check_item(ref[key], val, flags=(), unit="1")
        else:
            check_item(ref[key], None, status=status, unit="1")
    check_item(ref["batch.units"], 50 if design == "C" else 100, unit="1")
    if design == "S":
        assert ref["pair.cov.Y"].value == 0
        assert type(ref["pair.cov.Y"].value) is int
        assert ref["D.Y"].value == Q(3, 50)
    if design == "C":
        assert ref["pair.cov.Y"].value == Q(716, 5625)
        assert ref["D.W.Y"].value == Q(291, 2500) * Q(2, 100)
        assert ref["pair.cov.J1"].value == Q(6, 625)
        assert ref["pair.cov.J2"].value == Q(49, 10000)
    if design in ("S", "C"):
        k = 50
        for f, p_a, p_b in (("J1", Q(1, 100), Q(1, 25)),
                            ("J2", Q(1, 200), Q(1, 50))):
            miss = ((1 - p_b) ** k if design == "C"
                    else ((1 - p_a) * (1 - p_b)) ** k)
            assert ref[f"pop.miss.{f}"].value == miss
    if w == Q(9, 10):
        ra, rb = raw_continuous("A"), raw_continuous("B")
        ma, _, _ = central4(ra)
        mb, _, _ = central4(rb)
        assert (ma + mb) / 2 - ref["pop.Y"].value == Q(3, 125)
        p1a, p2a = cont_probs("A")
        p1b, p2b = cont_probs("B")
        assert (p2a + p2b) / 2 - ref["pop.J2"].value == Q(3, 500)


def test_g4_s_c_difference_direction_and_precision():
    pS = cont_plan("S", 100, None, Q(9, 10), None)
    pC = cont_plan("C", 100, None, Q(9, 10), None)
    rS, rC = r4.reference(pS), r4.reference(pC)
    for f in ("Y", "J1", "J2"):
        assert rC[f"D.W.{f}"].value < rS[f"D.W.{f}"].value
        assert rC[f"pop.W.{f}"].value > rS[f"pop.W.{f}"].value
        assert rS[f"D.W.{f}"].value - rC[f"D.W.{f}"].value > 0
    # exact covariance correction for Y difference
    assert rS["pair.cov.Y"].value == 0
    assert rC["pair.cov.Y"].value == Q(716, 5625)
    pCw = cont_plan("C", 100, None, Q(1, 2), None)
    rCw = r4.reference(pCw)
    assert rCw["pop.W.Y"].value - r4.reference(
        cont_plan("S", 100, None, Q(1, 2), None))["pop.W.Y"].value \
        == Q(1, 100) * Q(716, 5625)


def test_g4_s_c_direct_weighted_and_difference_sequences():
    pS = make_plan(design="S", n=100, w=Q(9, 10), basis="L", source="src")
    pC = make_plan(design="C", n=100, w=Q(9, 10), basis="L", source="src")
    coords = [(Q(0), Q(0)), (Q(1), Q(1)), (Q(1, 2), Q(1)),
              (Q(1), Q(49, 50)), (Q(1), Q(1, 2)), (Q(1, 2), Q(0)), (Q(0), Q(1))]
    rows_s = []
    key = 0
    for i in range(50):
        x, z = coords[i % len(coords)]
        rows_s.append(make_row(key, "A", x, z))
        key += 1
    for i in range(50):
        x, z = coords[(i * 3 + 1) % len(coords)]
        rows_s.append(make_row(key, "B", x, z))
        key += 1
    ss = r4.summarize(batch_for(pS, rows_s))
    assert_valid_summary(ss, pS, rows_s)
    cs = r4.compare(ss)
    check_contributions_from_rows(pS, rows_s, cs)
    assert "pair.n" not in ss.items
    check_item(ss["pair.n"], None, status=OUT, unit="1")
    check_item(ss["pair.cov.Y"], 0, flags=("DESIGN_ZERO",), unit="1")
    assert ss.pairs is None
    rows_c = []
    key = 0
    for i in range(50):
        x, z = coords[i % len(coords)]
        rows_c.append(make_row(key, "A", x, z, pair=i))
        key += 1
        rows_c.append(make_row(key, "B", x, z, pair=i))
        key += 1
    sc = r4.summarize(batch_for(pC, rows_c))
    assert_valid_summary(sc, pC, rows_c)
    cc = r4.compare(sc)
    check_contributions_from_rows(pC, rows_c, cc)
    check_item(sc["pair.n"], 50, flags=(), unit="1")
    assert sc["pop.desc.Y"].value - sc["pop.Y"].value == \
        Q(2, 5) * (sc["B.Y"].value - sc["A.Y"].value)
    # direct per-pair difference and weighted-sum sequences for Y and both events
    pairs = {}
    for row in rows_c:
        pairs.setdefault(row.pair, {})[row.group] = row
    pair_list = [pairs[i] for i in range(50)]
    for f, idx in (("Y", None), ("J1", 0), ("J2", 1)):
        if f == "Y":
            a_vals = [resp("A", t["A"].x, t["A"].z) for t in pair_list]
            b_vals = [resp("B", t["B"].x, t["B"].z) for t in pair_list]
        else:
            a_vals = [ev(resp("A", t["A"].x, t["A"].z))[idx] for t in pair_list]
            b_vals = [ev(resp("B", t["B"].x, t["B"].z))[idx] for t in pair_list]
        wseq = [Q(9, 10) * a + Q(1, 10) * b for a, b in zip(a_vals, b_vals)]
        dseq = [b - a for a, b in zip(a_vals, b_vals)]
        mw, vw, _ = mean_var(wseq)
        md, vd, _ = mean_var(dseq)
        assert sc[f"pop.{f}"].value == mw
        assert sc[f"pop.W.{f}"].value == vw / 50
        assert sc[f"D.{f}"].value == md
        assert sc[f"D.W.{f}"].value == vd / 50
        cov = sum((a - mean_var(a_vals)[0]) * (b - mean_var(b_vals)[0])
                  for a, b in zip(a_vals, b_vals)) / 49
        check_item(sc[f"pair.cov.{f}"], cov, flags=(), unit="1")


def test_g4_m_single_group_draw_and_events():
    p = make_plan(design="M", n=100, w=Q(9, 10), basis="L", source="src")
    rows = [make_row(k, "A", Q(1, 2), 1) for k in range(100)]
    s = r4.summarize(batch_for(p, rows))
    assert_valid_summary(s, p, rows)
    check_item(s["pop.Y"], Q(9, 4), flags=("SINGLE_GROUP_DRAW",), unit="1")
    check_item(s["pop.W.Y"], Q(0), flags=("SINGLE_GROUP_DRAW",), unit="1")
    check_item(s["pop.Y2"], Q(81, 16), flags=("SINGLE_GROUP_DRAW",), unit="1")
    check_item(s["pop.J1"], Q(1), flags=("SINGLE_GROUP_DRAW",), unit="1")
    check_item(s["pop.J2"], Q(0), flags=("SINGLE_GROUP_DRAW",), unit="1")
    c = r4.compare(s)
    check_contributions_from_rows(p, rows, c)
    check_item(c["pop.continuous.error.Y"], Q(9, 4) - Q(539, 1500),
               flags=(), unit="1")
    targ = r4.targets(p)
    assert "pop.Y" in targ.continuous
    for key in ("D.Y", "D.J1", "D.W.Y", "pair.cov.Y"):
        assert key not in targ.continuous
    check_item(s["D.Y"], None, status=OUT, unit="1")


# ---------------------------------------------------------------------------
# Group 5: F4 exact fixture, S/C, two weights, reversal, population V
# ---------------------------------------------------------------------------

def _f4_specs():
    return [(Q(0), Q(0)), (Q(1, 2), Q(1)), (Q(1), Q(49, 50)), (Q(1), Q(1))]


def _f4_rows(design, reverse_b=False, w=None):
    specs = _f4_specs()
    rows = []
    if design == "C":
        b_order = list(range(4))
        if reverse_b:
            b_order.reverse()
        akeys = {p: 2 * p for p in range(4)}
        bkeys = {p: 2 * p + 1 for p in range(4)}
        for p in range(4):
            x, z = specs[p]
            rows.append(make_row(akeys[p], "A", x, z, pair=p))
        for p in b_order:
            x, z = specs[p]
            rows.append(make_row(bkeys[p], "B", x, z, pair=p))
    else:
        key = 0
        for p in range(4):
            x, z = specs[p]
            rows.append(make_row(key, "A", x, z))
            key += 1
        for p in (range(4) if not reverse_b else reversed(range(4))):
            x, z = specs[p]
            rows.append(make_row(key, "B", x, z))
            key += 1
    return rows


def test_g5_f4_c_direct_sequences_and_values():
    p = make_plan(design="C", n=8, w=Q(1, 2), basis="L", source="src")
    rows = _f4_rows("C")
    s = r4.summarize(batch_for(p, rows))
    assert_valid_summary(s, p, rows)
    check_item(s["A.Y"], Q(25, 16), flags=(), unit="1")
    check_item(s["B.Y"], Q(33, 16), flags=(), unit="1")
    check_item(s["A.V"], Q(113, 64), flags=(), unit="1")
    check_item(s["B.V"], Q(129, 64), flags=(), unit="1")
    check_item(s["pair.cov.Y"], Q(89, 64), flags=(), unit="1")
    check_item(s["pair.cov.J1"], Q(1, 6), flags=(), unit="1")
    check_item(s["pair.cov.J2"], Q(1, 6), flags=(), unit="1")
    check_item(s["D.Y"], Q(1, 2), flags=(), unit="1")
    check_item(s["D.J1"], Q(1, 4), flags=(), unit="1")
    check_item(s["D.J2"], Q(1, 4), flags=(), unit="1")
    check_item(s["pop.Y"], Q(29, 16), flags=(), unit="1")
    check_item(s["pop.desc.Y"], Q(29, 16), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s["D.correction"], Q(0), flags=(), unit="1")
    check_item(s["pop.V"], Q(121, 64), flags=(), unit="1")
    check_item(s["pop.V_alt"], Q(121, 64), flags=(), unit="1")
    check_item(s["A.K.J1"], 2, flags=(), unit="1")
    check_item(s["B.K.J1"], 3, flags=(), unit="1")
    check_item(s["A.K.J2"], 1, flags=(), unit="1")
    check_item(s["B.K.J2"], 2, flags=(), unit="1")
    check_item(s["pop.K.J1"], 5, flags=(), unit="1")
    check_item(s["pop.K.J2"], 3, flags=(), unit="1")
    # direct weighted-sum and difference sequences by pair key
    by_pair = {}
    for row in rows:
        by_pair.setdefault(row.pair, {})[row.group] = row
    for f, idx in (("Y", None), ("J1", 0), ("J2", 1)):
        if f == "Y":
            a = [Q(0), Q(9, 4), Q(1), Q(3)]
            b = [Q(0), Q(9, 4), Q(3), Q(3)]
        else:
            a = [ev(resp("A", by_pair[k]["A"].x, by_pair[k]["A"].z))[idx]
                 for k in range(4)]
            b = [ev(resp("B", by_pair[k]["B"].x, by_pair[k]["B"].z))[idx]
                 for k in range(4)]
        wseq = [Q(1, 2) * x + Q(1, 2) * y for x, y in zip(a, b)]
        dseq = [y - x for x, y in zip(a, b)]
        wm, wv, _ = mean_var(wseq)
        dm, dv, _ = mean_var(dseq)
        assert s[f"pop.{f}"].value == wm
        assert s[f"D.{f}"].value == dm
        assert s[f"pop.W.{f}"].value == wv / 4
        assert s[f"D.W.{f}"].value == dv / 4
    # reversal of B rows keeps pairing by key
    rows_rev = _f4_rows("C", reverse_b=True)
    s_rev = r4.summarize(batch_for(p, rows_rev))
    assert s_rev.items == s.items
    assert s_rev.pairs == s.pairs
    assert_valid_summary(s_rev, p, rows_rev)
    check_contributions_from_rows(p, rows, r4.compare(s))


@pytest.mark.parametrize("design", ["C", "S"])
@pytest.mark.parametrize("w", WEIGHTS)
def test_g5_f4_s_c_weights_population_variance_and_negative_correction(design, w):
    p = make_plan(design=design, n=8, w=w, basis="L", source="src")
    rows = _f4_rows(design)
    s = r4.summarize(batch_for(p, rows))
    assert_valid_summary(s, p, rows)
    check_contributions_from_rows(p, rows, r4.compare(s))
    check_item(s["A.Y"], Q(25, 16), flags=(), unit="1")
    check_item(s["B.Y"], Q(33, 16), flags=(), unit="1")
    check_item(s["pop.desc.Y"], Q(29, 16), flags=("DESCRIPTIVE_ONLY",), unit="1")
    if w == Q(1, 2):
        check_item(s["pop.Y"], Q(29, 16), flags=(), unit="1")
    else:
        check_item(s["pop.Y"], Q(129, 80), flags=(), unit="1")
        assert s["pop.desc.Y"].value != s["pop.Y"].value
    # independent two-route population V from sample values
    ysA = [resp("A", r.x, r.z) for r in rows if r.group == "A"]
    ysB = [resp("B", r.x, r.z) for r in rows if r.group == "B"]
    mA, vA, raw2A = mean_var(ysA)
    mB, vB, raw2B = mean_var(ysB)
    diff = mB - mA
    if design == "C":
        check_item(s["pair.cov.Y"], Q(89, 64), flags=(), unit="1")
        check_item(s["D.W.Y"], Q(1, 4), flags=(), unit="1")
        dw = Q(1, 4)
        exp_corr = diff * diff - dw
        assert exp_corr == 0
        wv = (w * w * vA + (1 - w) ** 2 * vB + 2 * w * (1 - w) * Q(89, 64)) / 4
        assert s["pop.W.Y"].value == wv
        expected_v = Q(121, 64) if w == Q(1, 2) else Q(573, 320)
        check_item(s["pop.V"], expected_v, flags=(), unit="1")
        check_item(s["pop.V_alt"], expected_v, flags=(), unit="1")
        check_item(s["D.correction"], Q(0), flags=(), unit="1")
        assert s["pop.V"].flags == ()
    else:
        check_item(s["pair.cov.Y"], 0, flags=("DESIGN_ZERO",), unit="1")
        check_item(s["D.W.Y"], Q(121, 128), flags=(), unit="1")
        dw = Q(121, 128)
        exp_corr = diff * diff - dw
        assert exp_corr == Q(-89, 128)
        check_item(s["D.correction"], Q(-89, 128),
                   flags=("NEGATIVE_CORRECTION",), unit="1")
        wv = (w * w * vA + (1 - w) ** 2 * vB) / 4
        assert s["pop.W.Y"].value == wv
        expected_v = Q(879, 512) if w == Q(1, 2) else Q(22119, 12800)
        check_item(s["pop.V"], expected_v,
                   flags=("NEGATIVE_CORRECTION",), unit="1")
        check_item(s["pop.V_alt"], expected_v,
                   flags=("NEGATIVE_CORRECTION",), unit="1")
        assert "pair.n" not in s.items
        check_item(s["pair.n"], None, status=OUT, unit="1")
    # two-route identity directly from summary raw Y2 and correction
    pop_y = s["pop.Y"].value
    pop_w = s["pop.W.Y"].value
    raw_route = (w * raw2A + (1 - w) * raw2B - pop_y ** 2 + pop_w)
    alt_route = (w * vA + (1 - w) * vB + w * (1 - w) * exp_corr)
    assert raw_route == alt_route == s["pop.V"].value == s["pop.V_alt"].value
    for g in ("A", "B"):
        assert s[f"{g}.K.J1"].value in (2, 3)
        assert s[f"{g}.K.J2"].value in (1, 2)


# ---------------------------------------------------------------------------
# Group 6: grid explicit enumeration, targets, bias, precision, MSE
# ---------------------------------------------------------------------------

GRID_CONFIGS = [
    ("I", "P0", None), ("I", "P1", None),
    ("I", "A", None), ("I", "B", None),
    ("M", None, Q(1, 2)), ("M", None, Q(9, 10)),
    ("S", None, Q(1, 2)), ("S", None, Q(9, 10)),
    ("C", None, Q(1, 2)), ("C", None, Q(9, 10)),
]


@pytest.mark.parametrize("m", [32, 100])
@pytest.mark.parametrize("design,condition,w", GRID_CONFIGS)
def test_g6_grid_reference_targets_bias_precision_and_mse(m, design, condition, w):
    p = make_plan(design=design, n=100, condition=condition, w=w, m=m,
                  basis="L", source=("src" if w is not None else None))
    grid_ref = r4.reference(p)
    exp_grid = expected_reference(p, m)
    assert set(grid_ref) == set(exp_grid)
    for key, (val, status) in exp_grid.items():
        if status == OK:
            check_item(grid_ref[key], val, flags=(), unit="1")
        else:
            check_item(grid_ref[key], None, status=status, unit="1")
    cont_ref = r4.reference(replace(p, m=None))
    exp_cont = expected_reference(p, None)
    assert set(cont_ref) == set(exp_cont)
    for key, (val, status) in exp_cont.items():
        if status == OK:
            check_item(cont_ref[key], val, flags=(), unit="1")
        else:
            check_item(cont_ref[key], None, status=status, unit="1")
    targ = r4.targets(p)
    assert type(targ) is r4.Targets and targ.version == VERSION and targ.plan == p
    assert set(targ.continuous) == set(exp_cont)
    assert set(targ.grid) == set(exp_grid)
    for key, (val, status) in exp_cont.items():
        if status == OK:
            check_item(targ.continuous[key], val, flags=(), unit="1")
        else:
            check_item(targ.continuous[key], None, status=status, unit="1")
    for key, (val, status) in exp_grid.items():
        if status == OK:
            check_item(targ.grid[key], val, flags=(), unit="1")
        else:
            check_item(targ.grid[key], None, status=status, unit="1")
    if design == "I" and condition in ("A", "B"):
        q = TAIL[condition]
        if m == 32 and condition == "A":
            check_item(grid_ref["A.J1"], Q(0), flags=(), unit="1")
            check_item(grid_ref["A.J2"], Q(0), flags=(), unit="1")
            check_item(grid_ref["A.miss.J1"], Q(1), flags=(), unit="1")
            check_item(grid_ref["A.miss.J2"], Q(1), flags=(), unit="1")
            check_item(grid_ref["A.W.J1"], Q(0), flags=(), unit="1")
            check_item(grid_ref["A.W.J2"], Q(0), flags=(), unit="1")
        if m == 100 and condition in ("A", "B"):
            check_item(grid_ref[f"{condition}.J1"], q, flags=(), unit="1")
            check_item(grid_ref[f"{condition}.J2"], q / 2, flags=(), unit="1")
            check_item(grid_ref[f"{condition}.miss.J1"], (1 - q) ** 100,
                       flags=(), unit="1")
            check_item(grid_ref[f"{condition}.miss.J2"], (1 - q / 2) ** 100,
                       flags=(), unit="1")
    if design in ("S", "C"):
        check_item(grid_ref["pop.W.V"], None, status=OUT, unit="1")
        assert "D.V" not in grid_ref and "D.V" not in cont_ref
        assert "D.V" not in targ.continuous and "D.V" not in targ.grid
    # decomposition expectation from independently derived maps
    expected_decomp = {}
    for g, f in estimand_keys(p):
        key = f"{g}.{f}"
        cval, cstat = exp_cont[key]
        gval, gstat = exp_grid[key]
        assert cstat == OK and gstat == OK
        bias = gval - cval
        expected_decomp[f"{g}.grid_bias.{f}"] = (bias, OK)
        wkey = f"{g}.W.{f}"
        if wkey in exp_grid and exp_grid[wkey][1] == OK:
            mse = exp_grid[wkey][0] + bias * bias
            expected_decomp[f"{g}.mse_cont.{f}"] = (mse, OK)
        else:
            assert wkey in exp_grid and exp_grid[wkey][1] == OUT
            expected_decomp[f"{g}.mse_cont.{f}"] = (None, OUT)
    assert set(targ.decomposition) == set(expected_decomp)
    for key, (val, status) in expected_decomp.items():
        if status == OK:
            check_item(targ.decomposition[key], val, flags=(), unit="1")
        else:
            check_item(targ.decomposition[key], None, status=status, unit="1")


def test_g6_named_grid_bias_mse_and_fourth_moments():
    # m=32 A and P0 fourth central moments, A J2 MSE
    pA32 = make_plan(design="I", n=100, condition="A", m=32, basis="L")
    gs32 = grid_law_fresh(pA32, 32)
    mA, vA, m4A = central4(raw_continuous("A"))
    gA, gvA, gm4A = central4(gs32["A"]["raw"])
    rA32 = r4.reference(pA32)
    check_item(rA32["A.m4"], gm4A, flags=(), unit="1")
    check_item(rA32["A.Y"], gA, flags=(), unit="1")
    check_item(rA32["A.V"], gvA, flags=(), unit="1")
    assert gm4A != m4A
    tA32 = r4.targets(pA32)
    check_item(tA32.decomposition["A.grid_bias.Y"], gA - mA, flags=(), unit="1")
    check_item(tA32.decomposition["A.grid_bias.J2"], -Q(1, 200), flags=(), unit="1")
    check_item(tA32.decomposition["A.mse_cont.J2"], Q(1, 40000), flags=(), unit="1")
    check_item(tA32.decomposition["A.grid_bias.J1"], -Q(1, 100), flags=(), unit="1")
    check_item(tA32.decomposition["A.mse_cont.J1"], Q(1, 10000), flags=(), unit="1")
    pP0_32 = make_plan(design="I", n=100, condition="P0", m=32, basis="L")
    gsP32 = grid_law_fresh(pP0_32, 32)
    mP0, vP0, m4P0 = central4(raw_continuous("P0"))
    gP0, gvP0, gm4P0 = central4(gsP32["P0"]["raw"])
    rP32 = r4.reference(pP0_32)
    check_item(rP32["P0.m4"], gm4P0, flags=(), unit="1")
    assert gm4P0 != m4P0
    tP0_32 = r4.targets(pP0_32)
    check_item(tP0_32.decomposition["P0.grid_bias.V"], gvP0 - vP0,
               flags=(), unit="1")
    # m=100 two events match continuous; Y bias is nonzero grid discretisation
    for g in ("A", "B"):
        p100 = make_plan(design="I", n=100, condition=g, m=100, basis="L")
        gs100 = grid_law_fresh(p100, 100)
        t100 = r4.targets(p100)
        r100 = r4.reference(p100)
        mg, vg, m4g = central4(gs100[g]["raw"])
        mc, vc, m4c = central4(raw_continuous(g))
        check_item(t100.decomposition[f"{g}.grid_bias.J1"], Q(0),
                   flags=(), unit="1")
        check_item(t100.decomposition[f"{g}.grid_bias.J2"], Q(0),
                   flags=(), unit="1")
        check_item(t100.decomposition[f"{g}.grid_bias.Y"], mg - mc,
                   flags=(), unit="1")
        assert mg - mc != 0
        check_item(r100[f"{g}.m4"], m4g, flags=(), unit="1")
        assert m4g != m4c


# ---------------------------------------------------------------------------
# Group 7 helpers and tests
# ---------------------------------------------------------------------------

def full_keys(s, plan):
    assert set(s.items) == summary_keys(plan), set(s.items) ^ summary_keys(plan)


def item_issue(item):
    if item.status != OK:
        return item.status
    if "DESCRIPTIVE_ONLY" in item.flags:
        return MISSING
    if type(item.value) not in (int, Q):
        return INVALID
    if item.unit != "1" or item.target != "simulation":
        return CONFLICT
    return None


def check_repeat_series(rep, plan, details, planned, expected_maps):
    """Verify repeat identity and aggregation against independent expected maps.

    expected_maps maps each present batch index to either an independently
    derived compare-key map {key: (status, value, flags, unit)} or a failure
    string.  Omitted indices are unexecuted.  Actual Contributions values are
    not used to construct any expectation.
    """
    assert type(rep) is r4.Repeats
    assert rep.version == VERSION
    assert rep.plan == plan
    assert rep.planned == planned
    assert rep.details == dict(details)
    assert set(expected_maps) == set(details)
    done = sum(1 for v in expected_maps.values() if isinstance(v, dict))
    nfail = sum(1 for v in expected_maps.values() if isinstance(v, str))
    assert rep.completed == done
    assert rep.failed == nfail
    assert rep.unexecuted == planned - len(expected_maps)
    assert set(rep.available) == compare_keys(plan)
    expected_items = set()
    for key in compare_keys(plan):
        g, metric = key.split(".", 1)
        expected_items.add(f"{g}.mean.{metric}")
        expected_items.add(f"{g}.mcse2.{metric}")
    assert set(rep.items) == expected_items
    for key in compare_keys(plan):
        g, metric = key.split(".", 1)
        data = []
        expected_records = {}
        for i in range(planned):
            e = expected_maps.get(i)
            if isinstance(e, dict):
                if key in e:
                    st, val, fl, un = e[key]
                    fl = tuple(fl)
                    if st != OK:
                        expected_records[i] = ("nonok", st, un)
                    else:
                        issue = None
                        if "DESCRIPTIVE_ONLY" in fl:
                            issue = MISSING
                        elif type(val) not in (int, Q):
                            issue = INVALID
                        elif un != "1":
                            issue = CONFLICT
                        if issue is None:
                            data.append(val)
                            expected_records[i] = ("ok", val, fl, un)
                        else:
                            expected_records[i] = ("issue", issue)
                else:
                    expected_records[i] = ("reason", "field absent")
            elif isinstance(e, str):
                expected_records[i] = ("reason", "failed: " + e)
            else:
                expected_records[i] = ("reason", "unexecuted")
        assert rep.available[key] == len(data), (key, rep.available[key], len(data))
        assert set(rep.series[key]) == set(range(planned))
        for i in range(planned):
            rec = rep.series[key][i]
            assert type(rec) is r4.Item and rec.version == VERSION
            assert rec.condition == g and rec.metric == metric
            exp_rec = expected_records[i]
            kind = exp_rec[0]
            if kind == "ok":
                _, val, fl, un = exp_rec
                check_item(rec, val, status=OK, flags=fl, unit=un)
            elif kind == "nonok":
                _, st, un = exp_rec
                assert rec.status == st and rec.value is None and rec.flags == ()
                assert rec.unit == un
                assert isinstance(rec.reason, str) and rec.reason
            elif kind == "issue":
                _, issue = exp_rec
                assert rec.status == issue and rec.value is None
                assert rec.flags == () and rec.unit == "1"
                assert isinstance(rec.reason, str) and rec.reason
            else:
                _, head = exp_rec
                assert rec.status == MISSING and rec.value is None
                assert rec.flags == () and rec.unit == "1"
                assert head in rec.reason
        for op in ("mean", "mcse2"):
            out_item = rep.items[f"{g}.{op}.{metric}"]
            assert type(out_item) is r4.Item and out_item.version == VERSION
            assert out_item.condition == g and out_item.metric == f"{op}.{metric}"
            if len(data) != planned:
                check_item(out_item, None, status=MISSING, unit="1")
            else:
                mean = Q(sum(data), planned)
                mcse2 = sum((x - mean) ** 2 for x in data) / (planned * (planned - 1))
                value = mean if op == "mean" else mcse2
                check_item(out_item, Q(value), status=OK, flags=(), unit="1")


def _assert_repeat_unavailable(rep, key, planned=2):
    assert key in rep.series
    assert rep.available[key] < planned
    g, metric = key.split(".", 1)
    for op in ("mean", "mcse2"):
        item = rep.items[f"{g}.{op}.{metric}"]
        assert item.status == MISSING and item.value is None


def _contrib(plan, rows, r=0, seed=None):
    s = r4.summarize(batch_for(plan, rows, r=r, seed=seed))
    return r4.compare(s), s


# --- 7a: missing rows and R=2 ---

@pytest.mark.parametrize("design", ["S", "C"])
def test_g7a_f4_missing_last_or_all_b_and_r2(design):
    p = make_plan(design=design, n=8, w=Q(1, 2), basis="L", source="src")
    full = _f4_rows(design)
    max_b = max(x.key for x in full if x.group == "B")
    miss_last = [x for x in full if not (x.group == "B" and x.key == max_b)]
    miss_allb = [x for x in full if x.group != "B"]
    c_full, s_full = _contrib(p, full, r=1)
    assert_valid_summary(s_full, p, full, r=1)
    full_map = expected_valid_compare(p, full)
    assert_compare_expected(c_full, full_map)
    a_rows = [x for x in full if x.group == "A"]
    syn_a = make_plan(design="I", n=4, condition="A", basis="L")
    a_map = expected_valid_compare(syn_a, a_rows)
    assert set(a_map) == {k for k in compare_keys(p) if k.startswith("A.")}
    miss_map = {key: (a_map[key] if key.startswith("A.")
                      else (MISSING, None, (), "1"))
                for key in compare_keys(p)}
    for missing, label in ((miss_last, "last"), (miss_allb, "allb")):
        c_miss, s_miss = _contrib(p, missing, r=0)
        assert_compare_expected(c_miss, miss_map)
        full_keys(s_miss, p)
        # A unaffected: all inference and zero facts remain
        for key in ("A.Y", "A.V", "A.W.Y", "A.K.J1", "A.K.J2",
                    "A.zero.J1", "A.zero.J2"):
            assert s_miss[key].status == OK, (design, label, key, s_miss[key])
        assert s_miss["A.Y"].value == a_map["A.Y"][1]
        assert s_miss["A.W.Y"].value == a_map["A.W.Y"][1]
        assert s_miss["A.K.J1"].value == 2
        assert s_miss["A.K.J2"].value == 1
        if label == "last":
            b_rows = [x for x in missing if x.group == "B"]
            ys = [resp("B", x.x, x.z) for x in b_rows]
            check_item(s_miss["B.desc.Y"], mean_var(ys)[0],
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            check_item(s_miss["B.desc.J1"], Q(2, 3),
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            check_item(s_miss["B.desc.J2"], Q(1, 3),
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
        else:
            for f in ("Y", "J1", "J2"):
                check_item(s_miss[f"B.desc.{f}"], None, status=MISSING, unit="1")
        for f in ("Y", "J1", "J2"):
            check_item(s_miss[f"B.{f}"], None, status=MISSING, unit="1")
        check_item(s_miss["B.V"], None, status=MISSING, unit="1")
        for field in ("J1", "J2"):
            check_item(s_miss[f"B.K.{field}"], None, status=MISSING, unit="1")
            check_item(s_miss[f"B.zero.{field}"], None, status=MISSING, unit="1")
            check_item(s_miss[f"pop.K.{field}"], None, status=MISSING, unit="1")
            check_item(s_miss[f"pop.zero.{field}"], None, status=MISSING, unit="1")
        for key in ("D.Y", "D.J1", "D.J2", "pop.Y", "pop.J1", "pop.J2",
                    "pop.desc.Y", "pair.cov.Y", "pair.cov.J1", "pair.cov.J2",
                    "D.W.Y", "D.W.J1", "D.W.J2", "pop.W.Y", "pop.W.J1",
                    "pop.W.J2", "D.correction", "pop.V", "pop.V_alt"):
            check_item(s_miss[key], None, status=MISSING, unit="1")
        check_item(s_miss["batch.units"], None, status=MISSING, unit="1")
        if design == "C":
            check_item(s_miss["pair.n"], None, status=MISSING, unit="1")
            assert s_miss.pairs is None
        else:
            assert "pair.n" not in s_miss.items
            check_item(s_miss["pair.n"], None, status=OUT, unit="1")
            assert s_miss.pairs is None
        # comparison items for missing side unavailable; A remains
        for f in ("Y", "J1", "J2"):
            check_item(c_miss[f"A.{f}"], a_map[f"A.{f}"][1],
                       status=OK, flags=a_map[f"A.{f}"][2], unit="1")
            check_item(c_miss[f"B.{f}"], None, status=MISSING, unit="1")
            check_item(c_miss[f"D.{f}"], None, status=MISSING, unit="1")
            check_item(c_miss[f"pop.{f}"], None, status=MISSING, unit="1")
        for field in ("J1", "J2"):
            check_item(c_miss[f"A.zero.{field}"], 0, status=OK, flags=(), unit="1")
            check_item(c_miss[f"B.zero.{field}"], None, status=MISSING, unit="1")
            check_item(c_miss[f"pop.zero.{field}"], None, status=MISSING, unit="1")
        rep = r4.repeat(p, {0: c_miss, 1: c_full}, planned=2)
        check_repeat_series(rep, p, {0: c_miss, 1: c_full}, 2,
                            {0: miss_map, 1: full_map})
        assert rep.available["A.Y"] == 2
        check_item(rep.items["A.mean.Y"], a_map["A.Y"][1], flags=(), unit="1")
        check_item(rep.items["A.mcse2.Y"], Q(0), flags=(), unit="1")
        for key in ("B.Y", "pop.Y", "D.Y", "B.zero.J1"):
            _assert_repeat_unavailable(rep, key, planned=2)
            assert rep.series[key][0].status == MISSING
            assert rep.series[key][1].status == OK


@pytest.mark.parametrize("design", ["S", "C"])
def test_g7a_plan50_missing_b_r2_and_no_cross_n_splice(design):
    p100 = make_plan(design=design, n=100, w=Q(1, 2), basis="L", source="src")
    full = []
    if design == "S":
        for k in range(50):
            full.append(make_row(k, "A", 0, 0))
        for k in range(50):
            full.append(make_row(50 + k, "B", 0, 0))
    else:
        for k in range(50):
            full.append(make_row(2 * k, "A", 0, 0, pair=k))
            full.append(make_row(2 * k + 1, "B", 0, 0, pair=k))
    miss = [x for x in full if x.group == "A"]
    cf, sf = _contrib(p100, full, r=1)
    assert_valid_summary(sf, p100, full, r=1)
    full_map = expected_valid_compare(p100, full)
    assert_compare_expected(cf, full_map)
    cm, sm = _contrib(p100, miss, r=0)
    syn_a = make_plan(design="I", n=50, condition="A", basis="L")
    a_map = expected_valid_compare(syn_a, miss)
    assert set(a_map) == {k for k in compare_keys(p100) if k.startswith("A.")}
    miss_map = {key: (a_map[key] if key.startswith("A.")
                      else (MISSING, None, (), "1"))
                for key in compare_keys(p100)}
    assert_compare_expected(cm, miss_map)
    full_keys(sm, p100)
    check_item(sm["A.Y"], Q(0), flags=(), unit="1")
    check_item(sm["A.K.J1"], 0, flags=("NO_HITS",), unit="1")
    check_item(sm["A.zero.J1"], 1, flags=("NO_HITS",), unit="1")
    check_item(sm["A.K.J2"], 0, flags=("NO_HITS",), unit="1")
    check_item(sm["A.zero.J2"], 1, flags=("NO_HITS",), unit="1")
    for key in ("B.Y", "B.K.J1", "B.zero.J1", "B.K.J2", "B.zero.J2",
                "D.Y", "pop.Y", "pop.W.Y", "pair.cov.Y", "pop.K.J1",
                "pop.zero.J1", "batch.units"):
        check_item(sm[key], None, status=MISSING, unit="1")
    if design == "C":
        check_item(sm["pair.n"], None, status=MISSING, unit="1")
    rep = r4.repeat(p100, {0: cm, 1: cf}, planned=2)
    check_repeat_series(rep, p100, {0: cm, 1: cf}, 2,
                        {0: miss_map, 1: full_map})
    assert rep.available["A.Y"] == 2
    check_item(rep.items["A.mean.Y"], Q(0), flags=(), unit="1")
    check_item(rep.items["A.mcse2.Y"], Q(0), flags=(), unit="1")
    _assert_repeat_unavailable(rep, "B.Y", planned=2)
    _assert_repeat_unavailable(rep, "pop.Y", planned=2)
    p8 = make_plan(design=design, n=8, w=Q(1, 2), basis="L", source="src")
    c8, _ = _contrib(p8, _f4_rows(design), r=1)
    with pytest.raises(ValueError):
        r4.repeat(p100, {0: cm, 1: c8}, planned=2)


# --- 7b: withdrawn evidence, partitions, M all-A / deleted row ---

@pytest.mark.parametrize("design", ["S", "C"])
def test_g7b_f4_withdraw_weight_source_basis_pairkey(design):
    p = make_plan(design=design, n=8, w=Q(1, 2), basis="L", source="src")
    rows = _f4_rows(design)
    s0 = r4.summarize(batch_for(p, rows))
    assert_valid_summary(s0, p, rows)
    # weight absent
    p_nw = replace(p, w=None)
    s = r4.summarize(batch_for(p_nw, rows))
    full_keys(s, p_nw)
    for g in ("A", "B"):
        for key in (f"{g}.Y", f"{g}.V", f"{g}.W.Y", f"{g}.J1", f"{g}.J2",
                    f"{g}.K.J1", f"{g}.K.J2", f"{g}.zero.J1", f"{g}.zero.J2"):
            assert s[key].status == OK, (design, key, s[key])
    for key in ("D.Y", "D.J1", "D.J2", "D.W.Y", "D.W.J1", "D.W.J2",
                "D.correction", "pair.cov.Y", "pair.cov.J1", "pair.cov.J2"):
        assert s[key].status == OK, (design, key, s[key])
    check_item(s["pop.desc.Y"], Q(29, 16), flags=("DESCRIPTIVE_ONLY",), unit="1")
    for key in ("pop.Y", "pop.W.Y", "pop.V", "pop.V_alt", "pop.J1", "pop.W.J1",
                "pop.W.J2", "pop.J2"):
        check_item(s[key], None, status=MISSING, unit="1")
    for field in ("J1", "J2"):
        assert s[f"pop.K.{field}"].status == OK
        assert s[f"pop.zero.{field}"].status == OK
    if design == "C":
        check_item(s["pair.n"], 4, flags=(), unit="1")
    else:
        assert "pair.n" not in s.items
        check_item(s["pair.n"], None, status=OUT, unit="1")
    c = r4.compare(s)
    assert c["A.Y"].status == OK and c["D.Y"].status == OK
    assert c["pop.Y"].status == MISSING
    for field in ("J1", "J2"):
        check_item(c[f"pop.zero.{field}"], 0, status=OK, flags=(), unit="1")
    # source absent
    p_ns = replace(p, source=None)
    s = r4.summarize(batch_for(p_ns, rows))
    full_keys(s, p_ns)
    check_item(s["A.Y"], Q(25, 16), flags=(), unit="1")
    check_item(s["B.Y"], Q(33, 16), flags=(), unit="1")
    check_item(s["D.Y"], Q(1, 2), flags=(), unit="1")
    check_item(s["D.W.Y"], (Q(121, 128) if design == "S" else Q(1, 4)),
               flags=(), unit="1")
    check_item(s["pop.desc.Y"], Q(29, 16), flags=("DESCRIPTIVE_ONLY",), unit="1")
    for key in ("pop.Y", "pop.W.Y", "pop.V", "pop.V_alt", "pop.J1", "pop.J2"):
        check_item(s[key], None, status=MISSING, unit="1")
    c = r4.compare(s)
    assert c["D.Y"].status == OK and c["pop.Y"].status == MISSING
    for field in ("J1", "J2"):
        assert c[f"pop.zero.{field}"].status == OK
        assert c[f"pop.zero.{field}"].value == 0
    # sampling design/basis absent
    p_nd = replace(p, basis=None)
    s = r4.summarize(batch_for(p_nd, rows))
    full_keys(s, p_nd)
    exp_desc = {
        "A": {"Y": Q(25, 16), "J1": Q(1, 2), "J2": Q(1, 4), "KJ1": 2, "KJ2": 1},
        "B": {"Y": Q(33, 16), "J1": Q(3, 4), "J2": Q(1, 2), "KJ1": 3, "KJ2": 2},
    }
    for g in ("A", "B"):
        for f in ("Y", "J1", "J2"):
            check_item(s[f"{g}.desc.{f}"], exp_desc[g][f],
                       status=OK, flags=("DESCRIPTIVE_ONLY",), unit="1")
        check_item(s[f"{g}.K.J1"], exp_desc[g]["KJ1"],
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
        check_item(s[f"{g}.K.J2"], exp_desc[g]["KJ2"],
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
        for key in (f"{g}.Y", f"{g}.V", f"{g}.W.Y", f"{g}.J1", f"{g}.J2",
                    f"{g}.zero.J1", f"{g}.zero.J2"):
            check_item(s[key], None, status=MISSING, unit="1")
    check_keys = ["D.Y", "pop.Y", "pop.desc.Y", "pair.cov.Y", "D.W.Y",
                  "pop.W.Y", "batch.units"]
    if design == "C":
        check_keys.append("pair.n")
    for key in check_keys:
        check_item(s[key], None, status=MISSING, unit="1")
    for field in ("J1", "J2"):
        check_item(s[f"pop.K.{field}"], None, status=MISSING, unit="1")
        check_item(s[f"pop.zero.{field}"], None, status=MISSING, unit="1")
    c = r4.compare(s)
    assert c["A.Y"].status == MISSING and c["A.zero.J1"].status == MISSING
    assert c["A.zero.J2"].status == MISSING
    # C pairing keys removed (all, or one last key)
    if design == "C":
        for lost_all in (True, False):
            r2 = []
            for x in rows:
                pr = x.pair
                if lost_all:
                    pr = None
                elif x.group == "B" and x.pair == 3:
                    pr = None
                r2.append(Row(x.key, x.group, x.x, x.z, x.y, pr))
            s = r4.summarize(batch_for(p, r2))
            full_keys(s, p)
            check_item(s["A.Y"], Q(25, 16), flags=(), unit="1")
            check_item(s["B.Y"], Q(33, 16), flags=(), unit="1")
            check_item(s["D.Y"], Q(1, 2), flags=(), unit="1")
            check_item(s["pop.Y"], Q(29, 16), flags=(), unit="1")
            check_item(s["pop.desc.Y"], Q(29, 16),
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            for field in ("J1", "J2"):
                assert s[f"A.K.{field}"].status == OK
                assert s[f"A.zero.{field}"].status == OK
                assert s[f"B.K.{field}"].status == OK
                assert s[f"B.zero.{field}"].status == OK
                assert s[f"pop.K.{field}"].status == OK
                assert s[f"pop.zero.{field}"].status == OK
            for key in ("pair.cov.Y", "pair.n", "D.W.Y", "pop.W.Y",
                        "D.correction", "pop.V", "pop.V_alt", "batch.units"):
                check_item(s[key], None, status=MISSING, unit="1")
            assert s.pairs is None
            c = r4.compare(s)
            assert c["A.Y"].status == OK and c["D.Y"].status == OK
            assert c["pop.Y"].status == OK
            assert c["A.zero.J1"].status == OK and c["A.zero.J2"].status == OK
            check_item(c["pop.zero.J1"], None, status=MISSING, unit="1")
            check_item(c["pop.zero.J2"], None, status=MISSING, unit="1")
            assert c["D.W.Y"].status == MISSING and c["pop.V"].status == MISSING


@pytest.mark.parametrize("design", ["S", "C"])
@pytest.mark.parametrize("partition_value,status", [(False, CONFLICT), (None, MISSING)])
def test_g7b_partition_fixed(design, partition_value, status):
    p = make_plan(design=design, n=8, w=Q(1, 2), basis="L", source="src",
                  partition_ok=partition_value)
    rows = _f4_rows(design)
    s = r4.summarize(batch_for(p, rows))
    full_keys(s, p)
    for g in ("A", "B"):
        for f in ("Y", "J1", "J2"):
            assert s[f"{g}.{f}"].status == OK
            assert s[f"{g}.W.{f}"].status == OK
            assert s[f"{g}.zero.{f}"].status == OK if f != "Y" else True
    for key in ("D.Y", "D.J1", "D.J2", "D.W.Y", "D.W.J1", "D.W.J2",
                "D.correction", "pair.cov.Y", "pair.cov.J1", "pair.cov.J2"):
        assert s[key].status == OK, (design, key, s[key])
    if design == "C":
        check_item(s["pair.n"], 4, flags=(), unit="1")
    else:
        check_item(s["pair.n"], None, status=OUT, unit="1")
    for key in ("pop.desc.Y", "pop.desc.J1", "pop.desc.J2", "pop.Y",
                "pop.V", "pop.W.Y", "pop.W.J1", "pop.W.J2", "pop.J1", "pop.J2"):
        check_item(s[key], None, status=status, unit="1")
    for field in ("J1", "J2"):
        check_item(s[f"pop.K.{field}"], 5 if field == "J1" else 3,
                   flags=(), unit="1")
        check_item(s[f"pop.zero.{field}"], 0, flags=(), unit="1")
    c = r4.compare(s)
    assert c["A.Y"].status == OK and c["D.Y"].status == OK
    assert c["pop.Y"].status == status
    for field in ("J1", "J2"):
        check_item(c[f"pop.zero.{field}"], 0, flags=(), unit="1")
        assert c[f"A.zero.{field}"].status == OK
        assert c[f"A.zero.{field}"].value == 0


@pytest.mark.parametrize("partition_value,status", [(False, CONFLICT), (None, MISSING)])
def test_g7b_partition_m_descriptive_retained(partition_value, status):
    p = make_plan(design="M", n=2, w=Q(1, 2), basis="L", source="src",
                  partition_ok=partition_value)
    rows = [make_row(0, "A", 0, 0), make_row(1, "B", 1, 1)]
    s = r4.summarize(batch_for(p, rows))
    full_keys(s, p)
    for g, yv in (("A", Q(0)), ("B", Q(3))):
        check_item(s[f"{g}.desc.Y"], yv, flags=("DESCRIPTIVE_ONLY",), unit="1")
        for evname, evval in (("J1", 0 if g == "A" else 1),
                              ("J2", 0 if g == "A" else 1)):
            check_item(s[f"{g}.desc.{evname}"], Q(evval),
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            check_item(s[f"{g}.K.{evname}"], evval,
                       flags=(("NO_HITS",) if evval == 0 else ("ALL_HITS",))
                       + ("DESCRIPTIVE_ONLY",), unit="1")
            # M group-level zeros are not a conditional design: OUT_OF_SCOPE
            # outranks the population partition evidence issue.
            check_item(s[f"{g}.zero.{evname}"], None, status=OUT, unit="1")
    for key in ("pop.desc.Y", "pop.desc.J1", "pop.desc.J2", "pop.Y",
                "pop.J1", "pop.J2", "pop.K.J1", "pop.K.J2",
                "pop.zero.J1", "pop.zero.J2", "pop.V", "pop.W.Y",
                "pop.W.J1", "pop.W.J2"):
        check_item(s[key], None, status=status, unit="1")
    c = r4.compare(s)
    assert c["pop.Y"].status == status
    assert c["pop.zero.J1"].status == status and c["pop.zero.J2"].status == status
    assert all(v.status == status for k, v in c.items() if k.startswith("pop."))


def test_g7b_m_all_a_and_deleted_row():
    p = make_plan(design="M", n=100, w=Q(9, 10), basis="L", source="src")
    rows = [make_row(k, "A", 0, 0) for k in range(100)]
    s = r4.summarize(batch_for(p, rows))
    assert_valid_summary(s, p, rows)
    check_item(s["pop.Y"], Q(0), flags=("SINGLE_GROUP_DRAW",), unit="1")
    check_item(s["pop.V"], Q(0), flags=("SINGLE_GROUP_DRAW",), unit="1")
    check_item(s["pop.W.Y"], Q(0), flags=("SINGLE_GROUP_DRAW",), unit="1")
    check_item(s["pop.J1"], Q(0), flags=("SINGLE_GROUP_DRAW",), unit="1")
    check_item(s["pop.J2"], Q(0), flags=("SINGLE_GROUP_DRAW",), unit="1")
    check_item(s["pop.K.J1"], 0, flags=("NO_HITS",), unit="1")
    check_item(s["pop.K.J2"], 0, flags=("NO_HITS",), unit="1")
    assert s.metadata["counts"] == {"A": 100, "B": 0}
    c = r4.compare(s)
    check_contributions_from_rows(p, rows, c)
    check_item(c["pop.continuous.error.Y"], -Q(539, 1500), flags=(), unit="1")
    for field in ("J1", "J2"):
        check_item(c[f"pop.zero.{field}"], 1, status=OK,
                   flags=("NO_HITS", "SAMPLING_ZERO"), unit="1")
    # deleted last row: incomplete plan; descriptions still available
    s2 = r4.summarize(batch_for(p, rows[:-1]))
    full_keys(s2, p)
    check_item(s2["pop.desc.Y"], Q(0), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s2["pop.desc.J1"], Q(0), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s2["pop.desc.J2"], Q(0), flags=("DESCRIPTIVE_ONLY",), unit="1")
    for key in ("pop.Y", "pop.V", "pop.W.Y", "pop.J1", "pop.J2",
                "pop.K.J1", "pop.K.J2", "pop.zero.J1", "pop.zero.J2",
                "batch.units"):
        check_item(s2[key], None, status=MISSING, unit="1")
    c2 = r4.compare(s2)
    assert c2["pop.Y"].status == MISSING and c2["pop.zero.J1"].status == MISSING
    assert c2["pop.zero.J2"].status == MISSING


def test_g7b_weight_independent_full_miss_and_difference_facts():
    # full-miss f fixture with partition conflict/unknown: difference remains,
    # weight-independent miss-tail fact remains available in compare.
    a = Q(1, 200)
    rows = [make_row(0, "A", a, a, pair=0), make_row(1, "B", a, a, pair=0),
            make_row(2, "A", a, a, pair=1), make_row(3, "B", a, a, pair=1)]
    for change in ({"w": None}, {"source": None},
                   {"partition_ok": False}, {"partition_ok": None}):
        p = make_plan(design="C", n=4, w=Q(1, 2), m=100, basis="L", source="src")
        p = replace(p, **change)
        s = r4.summarize(batch_for(p, rows))
        full_keys(s, p)
        check_item(s["D.Y"], Q(0), flags=(), unit="1")
        check_item(s["D.J1"], Q(0), flags=(), unit="1")
        check_item(s["D.J2"], Q(0), flags=(), unit="1")
        check_item(s["D.W.Y"], Q(0), flags=(), unit="1")
        check_item(s["D.correction"], Q(0), flags=(), unit="1")
        c = r4.compare(s)
        for field in ("J1", "J2"):
            check_item(c[f"pop.zero.{field}"], 1, status=OK,
                       flags=("NO_HITS", "SAMPLING_ZERO"), unit="1")
            check_item(c[f"A.zero.{field}"], 1, status=OK,
                       flags=("NO_HITS", "SAMPLING_ZERO"), unit="1")
            check_item(c[f"B.zero.{field}"], 1, status=OK,
                       flags=("NO_HITS", "SAMPLING_ZERO"), unit="1")
        if "w" in change or "source" in change:
            assert s["pop.Y"].status == MISSING
            assert c["pop.Y"].status == MISSING
        else:
            assert s["pop.Y"].status in (CONFLICT, MISSING)
            assert c["pop.Y"].status in (CONFLICT, MISSING)


# --- 7c/d/f: C mismatch, grid-exclusion points, row contradiction, repeats ---

def _c_variant_rows(kind):
    a = Q(1, 200)
    high = 199 * a
    mid = 197 * a
    three = 3 * a
    if kind == "c":
        return [
            make_row(0, "A", a, a, pair=0),
            make_row(1, "B", three, a, pair=0),
            make_row(2, "A", a, a, pair=1),
            make_row(3, "B", a, a, pair=1),
        ]
    if kind == "d1":
        return [
            make_row(0, "A", a, a, pair=0),
            make_row(1, "B", three, a, pair=0),
            make_row(2, "A", high, high, pair=1),
            make_row(3, "B", high, high, pair=1),
        ]
    if kind == "d2":
        return [
            make_row(0, "A", high, high, pair=0),
            make_row(1, "B", mid, high, pair=0),
            make_row(2, "A", high, high, pair=1),
            make_row(3, "B", high, high, pair=1),
        ]
    if kind == "d2_bad":
        rows = _c_variant_rows("d2")
        rows[1] = Row(rows[1].key, "B", rows[1].x, rows[1].z, Q(1), rows[1].pair)
        return rows
    if kind == "d1_legal":
        return [
            make_row(0, "A", a, a, pair=0),
            make_row(1, "B", a, a, pair=0),
            make_row(2, "A", high, high, pair=1),
            make_row(3, "B", high, high, pair=1),
        ]
    if kind == "d2_legal":
        return [
            make_row(0, "A", high, high, pair=0),
            make_row(1, "B", high, high, pair=0),
            make_row(2, "A", high, high, pair=1),
            make_row(3, "B", high, high, pair=1),
        ]
    if kind == "f":
        return [
            make_row(0, "A", a, a, pair=0),
            make_row(1, "B", a, a, pair=0),
            make_row(2, "A", a, a, pair=1),
            make_row(3, "B", a, a, pair=1),
        ]
    raise AssertionError(kind)


def _check_c_conflict_summary(s, plan, rows, *, conflict_status=CONFLICT):
    full_keys(s, plan)
    for g in ("A", "B"):
        recs = [r for r in rows if r.group == g]
        ys = [Q(r.y) for r in recs] if conflict_status == CONFLICT else []
        if conflict_status == CONFLICT:
            check_item(s[f"{g}.desc.Y"], mean_var(ys)[0],
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            mean, _, _ = mean_var(ys)
            # Y desc is mean; direct check above; event descriptions/K
            for name, idx in (("J1", 0), ("J2", 1)):
                vals = [ev(y)[idx] for y in ys]
                hits = sum(vals)
                nf = (("NO_HITS",) if hits == 0 else
                      ("ALL_HITS",) if hits == len(vals) else ())
                check_item(s[f"{g}.desc.{name}"], Q(sum(vals), len(vals)),
                           flags=("DESCRIPTIVE_ONLY",), unit="1")
                check_item(s[f"{g}.K.{name}"], int(hits),
                           flags=nf + ("DESCRIPTIVE_ONLY",), unit="1")
                check_item(s[f"{g}.zero.{name}"], None, status=conflict_status,
                           unit="1")
            for key in (f"{g}.Y", f"{g}.V", f"{g}.W.Y", f"{g}.Y2",
                        f"{g}.J1", f"{g}.J2", f"{g}.s2.J1", f"{g}.s2.J2",
                        f"{g}.W.J1", f"{g}.W.J2"):
                check_item(s[key], None, status=conflict_status, unit="1")
        else:
            for key in (f"{g}.desc.Y", f"{g}.desc.J1", f"{g}.desc.J2",
                        f"{g}.K.J1", f"{g}.K.J2", f"{g}.zero.J1",
                        f"{g}.zero.J2", f"{g}.Y", f"{g}.V"):
                check_item(s[key], None, status=conflict_status, unit="1")
    for key in ("D.Y", "D.J1", "D.J2", "pop.Y", "pop.J1", "pop.J2",
                "pop.desc.Y", "pop.desc.J1", "pop.desc.J2", "pop.K.J1",
                "pop.K.J2", "pop.zero.J1", "pop.zero.J2", "pair.cov.Y",
                "pair.cov.J1", "pair.cov.J2", "pair.n", "D.W.Y", "D.W.J1",
                "D.W.J2", "pop.W.Y", "pop.W.J1", "pop.W.J2", "D.correction",
                "pop.V", "pop.V_alt", "batch.units"):
        check_item(s[key], None, status=conflict_status, unit="1")
    assert s.pairs is None


def test_g7cd_c_d1_d2_mispaired_and_row_contradiction():
    p = make_plan(design="C", n=4, w=Q(1, 2), m=100, basis="L", source="src")
    a = Q(1, 200)
    high = 199 * a
    # c: coordinate conflict, low all miss
    rows = _c_variant_rows("c")
    s = r4.summarize(batch_for(p, rows))
    _check_c_conflict_summary(s, p, rows)
    check_item(s["A.desc.Y"], a * a, flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s["B.desc.Y"], Q(5, 40000), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s["A.desc.J1"], Q(0), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s["B.desc.J2"], Q(0), flags=("DESCRIPTIVE_ONLY",), unit="1")
    for g in ("A", "B"):
        check_item(s[f"{g}.K.J1"], 0,
                   flags=("NO_HITS", "DESCRIPTIVE_ONLY"), unit="1")
        check_item(s[f"{g}.K.J2"], 0,
                   flags=("NO_HITS", "DESCRIPTIVE_ONLY"), unit="1")
    c = r4.compare(s)
    assert set(c) == compare_keys(p)
    for g in ("A", "B", "pop"):
        assert c[f"{g}.Y"].status == CONFLICT
        assert c[f"{g}.zero.J1"].status == CONFLICT
        assert c[f"{g}.zero.J2"].status == CONFLICT
    # c removing weight: conflict priority over missing evidence
    snw = r4.summarize(batch_for(replace(p, w=None), rows))
    full_keys(snw, replace(p, w=None))
    for key in ("A.desc.Y", "B.desc.Y", "A.K.J1", "A.K.J2"):
        assert snw[key].status == OK
    for key in ("D.Y", "pop.Y", "pair.n", "batch.units"):
        check_item(snw[key], None, status=CONFLICT, unit="1")
    # c removing one key: known coordinate conflict still wins
    rows_lost = [Row(x.key, x.group, x.x, x.z, x.y,
                     None if (x.group == "B" and x.pair == 1) else x.pair)
                 for x in rows]
    sl = r4.summarize(batch_for(p, rows_lost))
    full_keys(sl, p)
    check_item(sl["A.desc.Y"], a * a, flags=("DESCRIPTIVE_ONLY",), unit="1")
    for key in ("D.Y", "pair.n", "batch.units"):
        check_item(sl[key], None, status=CONFLICT, unit="1")
    # d1: partial hits 1 of 2 per group; Y inference conflict
    rows1 = _c_variant_rows("d1")
    s1 = r4.summarize(batch_for(p, rows1))
    _check_c_conflict_summary(s1, p, rows1)
    for g in ("A", "B"):
        check_item(s1[f"{g}.K.J1"], 1,
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
        check_item(s1[f"{g}.K.J2"], 1,
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
        check_item(s1[f"{g}.desc.J1"], Q(1, 2),
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
        check_item(s1[f"{g}.desc.J2"], Q(1, 2),
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
    # verify high grid point values for d1 second pair
    expected_high_y = high * high + 2
    check_item(s1["A.desc.Y"], (a * a + expected_high_y) / 2,
               flags=("DESCRIPTIVE_ONLY",), unit="1")
    # d2: all hits both events; all inference still conflict
    rows2 = _c_variant_rows("d2")
    s2 = r4.summarize(batch_for(p, rows2))
    _check_c_conflict_summary(s2, p, rows2)
    for g in ("A", "B"):
        check_item(s2[f"{g}.K.J1"], 2,
                   flags=("ALL_HITS", "DESCRIPTIVE_ONLY"), unit="1")
        check_item(s2[f"{g}.K.J2"], 2,
                   flags=("ALL_HITS", "DESCRIPTIVE_ONLY"), unit="1")
        check_item(s2[f"{g}.desc.J2"], Q(1),
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
    # d2 plus B first row Y contradiction -> row invalid priority
    rows_bad = _c_variant_rows("d2_bad")
    sb = r4.summarize(batch_for(p, rows_bad))
    full_keys(sb, p)
    check_item(sb["A.desc.Y"], high * high + 2,
               flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(sb["A.desc.J1"], Q(1), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(sb["A.K.J1"], 2,
               flags=("ALL_HITS", "DESCRIPTIVE_ONLY"), unit="1")
    check_item(sb["A.K.J2"], 2,
               flags=("ALL_HITS", "DESCRIPTIVE_ONLY"), unit="1")
    check_item(sb["A.Y"], None, status=CONFLICT, unit="1")
    check_item(sb["A.zero.J1"], None, status=CONFLICT, unit="1")
    for key in ("B.desc.Y", "B.desc.J1", "B.desc.J2", "B.Y", "B.K.J1",
                "B.K.J2", "B.zero.J1", "B.zero.J2"):
        check_item(sb[key], None, status=INVALID, unit="1")
    for key in ("D.Y", "pop.Y", "pair.n", "batch.units",
                "pop.K.J1", "pop.zero.J1"):
        check_item(sb[key], None, status=INVALID, unit="1")


@pytest.mark.parametrize("variant,legal_kind", [
    ("c", "f"), ("d1", "d1_legal"), ("d2", "d2_legal"),
    ("d2_bad", "d2_legal"),
])
def test_g7cd_r2_conflict_legal_and_two_conflicts(variant, legal_kind):
    p = make_plan(design="C", n=4, w=Q(1, 2), m=100, basis="L", source="src")
    bad_rows = _c_variant_rows(variant)
    good_rows = _c_variant_rows(legal_kind)
    cb, _ = _contrib(p, bad_rows, r=0)
    cg, sg = _contrib(p, good_rows, r=1)
    assert_valid_summary(sg, p, good_rows, r=1)
    if variant == "d2_bad":
        bad_map = {key: ((CONFLICT, None, (), "1") if key.startswith("A.")
                         else (INVALID, None, (), "1"))
                   for key in compare_keys(p)}
    else:
        bad_map = uniform_compare_expected(p, CONFLICT)
    assert_compare_expected(cb, bad_map)
    good_map = expected_valid_compare(p, good_rows)
    assert_compare_expected(cg, good_map)
    rep = r4.repeat(p, {0: cb, 1: cg}, planned=2)
    check_repeat_series(rep, p, {0: cb, 1: cg}, 2,
                        {0: bad_map, 1: good_map})
    for key in compare_keys(p):
        assert rep.available[key] == 1, (variant, key, rep.available[key])
        _assert_repeat_unavailable(rep, key, planned=2)
    # two conflicting batches: no successful subset
    cb1, _ = _contrib(p, bad_rows, r=1)
    assert_compare_expected(cb1, bad_map)
    rep2 = r4.repeat(p, {0: cb, 1: cb1}, planned=2)
    check_repeat_series(rep2, p, {0: cb, 1: cb1}, 2,
                        {0: bad_map, 1: bad_map})
    for key in compare_keys(p):
        assert rep2.available[key] == 0, (variant, key)
        _assert_repeat_unavailable(rep2, key, planned=2)
    # two valid full-miss batches
    f_rows = _c_variant_rows("f")
    f0, sf0 = _contrib(p, f_rows, r=0)
    f1, sf1 = _contrib(p, f_rows, r=1)
    assert_valid_summary(sf0, p, f_rows, r=0)
    assert_valid_summary(sf1, p, f_rows, r=1)
    f_map = expected_valid_compare(p, f_rows)
    assert_compare_expected(f0, f_map)
    assert_compare_expected(f1, f_map)
    rep3 = r4.repeat(p, {0: f0, 1: f1}, planned=2)
    check_repeat_series(rep3, p, {0: f0, 1: f1}, 2,
                        {0: f_map, 1: f_map})
    for key in compare_keys(p):
        assert rep3.available[key] == 2
    check_item(rep3.items["A.mean.Y"], Q(1, 40000), flags=(), unit="1")
    check_item(rep3.items["A.mcse2.Y"], Q(0), flags=(), unit="1")
    check_item(rep3.items["A.mean.zero.J1"], Q(1), flags=(), unit="1")
    check_item(rep3.items["A.mcse2.zero.J1"], Q(0), flags=(), unit="1")
    check_item(rep3.items["pop.mean.zero.J2"], Q(1), flags=(), unit="1")
    check_item(rep3.items["pop.mcse2.zero.J2"], Q(0), flags=(), unit="1")


def test_g7f_valid_lost_key_and_missing_weight():
    p = make_plan(design="C", n=4, w=Q(1, 2), m=100, basis="L", source="src")
    rows = _c_variant_rows("f")
    s = r4.summarize(batch_for(p, rows))
    assert_valid_summary(s, p, rows)
    a2 = Q(1, 40000)
    check_item(s["A.Y"], a2, flags=(), unit="1")
    check_item(s["B.Y"], a2, flags=(), unit="1")
    check_item(s["A.V"], Q(0), flags=(), unit="1")
    check_item(s["B.V"], Q(0), flags=(), unit="1")
    check_item(s["A.W.Y"], Q(0), flags=(), unit="1")
    check_item(s["B.W.Y"], Q(0), flags=(), unit="1")
    check_item(s["D.Y"], Q(0), flags=(), unit="1")
    check_item(s["D.W.Y"], Q(0), flags=(), unit="1")
    check_item(s["pair.cov.Y"], Q(0), flags=(), unit="1")
    check_item(s["pair.n"], 2, flags=(), unit="1")
    check_item(s["pop.desc.Y"], a2, flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s["pop.Y"], a2, flags=(), unit="1")
    check_item(s["pop.W.Y"], Q(0), flags=(), unit="1")
    check_item(s["D.correction"], Q(0), flags=(), unit="1")
    check_item(s["pop.V"], Q(0), flags=(), unit="1")
    check_item(s["pop.V_alt"], Q(0), flags=(), unit="1")
    for g in ("A", "B", "pop"):
        for field in ("J1", "J2"):
            check_item(s[f"{g}.desc.{field}"], Q(0),
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            check_item(s[f"{g}.K.{field}"], 0, flags=("NO_HITS",), unit="1")
            check_item(s[f"{g}.zero.{field}"], 1, flags=("NO_HITS",), unit="1")
    c = r4.compare(s)
    check_contributions_from_rows(p, rows, c)
    # valid but all pairing keys lost
    lost = [Row(x.key, x.group, x.x, x.z, x.y, None) for x in rows]
    sl = r4.summarize(batch_for(p, lost))
    full_keys(sl, p)
    for g in ("A", "B"):
        check_item(sl[f"{g}.Y"], a2, flags=(), unit="1")
        check_item(sl[f"{g}.W.Y"], Q(0), flags=(), unit="1")
        for field in ("J1", "J2"):
            check_item(sl[f"{g}.zero.{field}"], 1,
                       flags=("NO_HITS",), unit="1")
    check_item(sl["D.Y"], Q(0), flags=(), unit="1")
    check_item(sl["pop.Y"], a2, flags=(), unit="1")
    for key in ("pair.cov.Y", "pair.n", "D.W.Y", "pop.W.Y", "pop.V",
                "pop.V_alt", "D.correction", "batch.units"):
        check_item(sl[key], None, status=MISSING, unit="1")
    for field in ("J1", "J2"):
        check_item(sl[f"pop.K.{field}"], 0, flags=("NO_HITS",), unit="1")
        check_item(sl[f"pop.zero.{field}"], 1, flags=("NO_HITS",), unit="1")
    cl = r4.compare(sl)
    assert cl["A.Y"].status == OK and cl["D.Y"].status == OK
    assert cl["pop.Y"].status == OK
    for g in ("A", "B"):
        for field in ("J1", "J2"):
            check_item(cl[f"{g}.zero.{field}"], 1, status=OK,
                       flags=("NO_HITS", "SAMPLING_ZERO"), unit="1")
    for field in ("J1", "J2"):
        check_item(cl[f"pop.zero.{field}"], None, status=MISSING, unit="1")
    check_item(cl["pop.W.Y"], None, status=MISSING, unit="1")
    check_item(cl["D.W.Y"], None, status=MISSING, unit="1")
    check_item(cl["pop.V"], None, status=MISSING, unit="1")
    # valid but missing weight: paired facts and miss-tail facts remain
    pnw = replace(p, w=None)
    snw = r4.summarize(batch_for(pnw, rows))
    full_keys(snw, pnw)
    for key in ("A.Y", "B.Y", "D.Y", "pair.cov.Y", "pair.n", "D.W.Y",
                "D.correction"):
        assert snw[key].status == OK, key
    check_item(snw["pop.desc.Y"], a2, flags=("DESCRIPTIVE_ONLY",), unit="1")
    for key in ("pop.Y", "pop.W.Y", "pop.V", "pop.V_alt", "pop.J1", "pop.J2"):
        check_item(snw[key], None, status=MISSING, unit="1")
    for g in ("A", "B", "pop"):
        for field in ("J1", "J2"):
            check_item(snw[f"{g}.zero.{field}"], 1,
                       flags=("NO_HITS",), unit="1")
    cnw = r4.compare(snw)
    assert cnw["A.Y"].status == OK and cnw["D.Y"].status == OK
    assert cnw["pop.Y"].status == MISSING
    for field in ("J1", "J2"):
        check_item(cnw[f"pop.zero.{field}"], 1, status=OK,
                   flags=("NO_HITS", "SAMPLING_ZERO"), unit="1")
        check_item(cnw[f"A.zero.{field}"], 1, status=OK,
                   flags=("NO_HITS", "SAMPLING_ZERO"), unit="1")


# --- 7e: units/support matrices and double-conflict batches ---

def _e_bases():
    pm = make_plan(design="M", n=2, w=Q(1, 2), basis="L", source="src")
    rows_m = [make_row(0, "A", 0, 0), make_row(1, "B", 1, 1)]
    ps = make_plan(design="S", n=8, w=Q(1, 2), basis="L", source="src")
    pc = make_plan(design="C", n=8, w=Q(1, 2), basis="L", source="src")
    pp = make_plan(design="I", n=3, condition="P0", basis="L")
    rows_p = [make_row(0, "P0", 0, 0), make_row(1, "P0", Q(1, 2), 0),
              make_row(2, "P0", 1, 0)]
    return {
        "M": (pm, rows_m),
        "S": (ps, _f4_rows("S")),
        "C": (pc, _f4_rows("C")),
        "P0": (pp, rows_p),
    }


def _check_e_align_issue(s, plan, status):
    full_keys(s, plan)
    unit_desc = plan.unit
    for key, item in s.items.items():
        st = status
        # M group-level event-zero explanations are not a conditional design;
        # OUT_OF_SCOPE outranks alignment conflict/missing.
        if (plan.design == "M" and key.split(".", 1)[0] in ("A", "B")
                and key.split(".", 1)[1].startswith("zero.")):
            st = OUT
        check_item(item, None, status=st,
                   unit=(unit_desc if key.endswith(".desc.Y") else "1"))


@pytest.mark.parametrize("change_name,change", [
    ("normal", {}),
    ("kg", {"unit": "kg"}),
    ("support_false", {"support_ok": False}),
    ("unit_none", {"unit": None}),
    ("support_none", {"support_ok": None}),
])
def test_g7e_unit_support_matrix_all_bases(change_name, change):
    for name, (basep, rows) in _e_bases().items():
        p = replace(basep, **change) if change else basep
        s = r4.summarize(batch_for(p, rows))
        full_keys(s, p)
        if change_name == "normal":
            assert_valid_summary(s, p, rows)
            check_contributions_from_rows(p, rows, r4.compare(s))
            continue
        if change_name in ("unit_none", "support_none"):
            for key, item in s.items.items():
                st = MISSING
                if (p.design == "M" and key.split(".", 1)[0] in ("A", "B")
                        and key.split(".", 1)[1].startswith("zero.")):
                    st = OUT
                check_item(item, None, status=st,
                           unit=(p.unit if key.endswith(".desc.Y") else "1"))
            continue
        if change_name == "support_false":
            _check_e_align_issue(s, p, CONFLICT)
            continue
        # unit == kg
        u = "kg"
        if name == "P0":
            check_item(s["P0.desc.Y"], Q(5, 12), flags=("DESCRIPTIVE_ONLY",), unit=u)
            for key in ("P0.Y", "P0.V", "P0.W.Y", "P0.Y2", "batch.units"):
                check_item(s[key], None, status=CONFLICT, unit="1")
            continue
        if name == "M":
            # A/B local Y descriptions survive in kg; events/thresholds fail.
            # M group-level estimates do not exist in the summary key set; the
            # group-level zero explanation is OUT_OF_SCOPE (not conditional
            # design), outranking the unit conflict.
            for g in ("A", "B"):
                yv = Q(0) if g == "A" else Q(3)
                check_item(s[f"{g}.desc.Y"], yv, flags=("DESCRIPTIVE_ONLY",), unit=u)
                for f in ("J1", "J2"):
                    check_item(s[f"{g}.desc.{f}"], None, status=CONFLICT, unit="1")
                    check_item(s[f"{g}.K.{f}"], None, status=CONFLICT, unit="1")
                    check_item(s[f"{g}.zero.{f}"], None, status=OUT, unit="1")
                for key in (f"{g}.Y", f"{g}.V", f"{g}.W.Y", f"{g}.Y2",
                            f"{g}.J1", f"{g}.J2", f"{g}.s2.J1", f"{g}.s2.J2",
                            f"{g}.W.J1", f"{g}.W.J2"):
                    assert key not in s.items, (key, s.items.get(key))
                    check_item(s[key], None, status=OUT, unit="1")
            check_item(s["pop.desc.Y"], None, status=CONFLICT, unit=u)
            for key in ("pop.desc.J1", "pop.desc.J2", "pop.Y", "pop.V",
                        "pop.W.Y", "pop.J1", "pop.J2", "pop.K.J1", "pop.K.J2",
                        "pop.zero.J1", "pop.zero.J2", "batch.units"):
                check_item(s[key], None, status=CONFLICT, unit="1")
            continue
        # S/C F4
        for g in ("A", "B"):
            yv = Q(25, 16) if g == "A" else Q(33, 16)
            check_item(s[f"{g}.desc.Y"], yv, flags=("DESCRIPTIVE_ONLY",), unit=u)
            for f in ("J1", "J2"):
                check_item(s[f"{g}.desc.{f}"], None, status=CONFLICT, unit="1")
                check_item(s[f"{g}.K.{f}"], None, status=CONFLICT, unit="1")
                check_item(s[f"{g}.zero.{f}"], None, status=CONFLICT, unit="1")
            for key in (f"{g}.Y", f"{g}.V", f"{g}.W.Y", f"{g}.Y2",
                        f"{g}.J1", f"{g}.J2", f"{g}.s2.J1", f"{g}.s2.J2",
                        f"{g}.W.J1", f"{g}.W.J2"):
                check_item(s[key], None, status=CONFLICT, unit="1")
        check_item(s["pop.desc.Y"], None, status=CONFLICT, unit=u)
        for key in ("pop.desc.J1", "pop.desc.J2", "pop.Y", "pop.V",
                    "pop.W.Y", "pop.J1", "pop.J2", "pop.K.J1", "pop.K.J2",
                    "pop.zero.J1", "pop.zero.J2", "D.Y", "D.J1", "D.J2",
                    "D.W.Y", "D.W.J1", "D.W.J2", "pair.cov.Y", "D.correction",
                    "pop.V_alt", "batch.units"):
            check_item(s[key], None, status=CONFLICT, unit="1")
        if name == "C":
            check_item(s["pair.n"], None, status=CONFLICT, unit="1")
        else:
            check_item(s["pair.n"], None, status=OUT, unit="1")


@pytest.mark.parametrize("name", ["M", "S", "C", "P0"])
@pytest.mark.parametrize("conflict", ["kg", "support_false", "both"])
def test_g7e_double_conflict_batches_and_repeat(name, conflict):
    basep, rows = _e_bases()[name]
    if conflict == "kg":
        p = replace(basep, unit="kg")
        expected = CONFLICT
    elif conflict == "support_false":
        p = replace(basep, support_ok=False)
        expected = CONFLICT
    else:
        p = replace(basep, unit="kg", support_ok=False)
        expected = CONFLICT
    c0, s0 = _contrib(p, rows, r=0)
    c1, s1 = _contrib(p, rows, r=1)
    for s in (s0, s1):
        full_keys(s, p)
        if name == "P0":
            for key in ("P0.Y", "P0.V", "P0.W.Y", "P0.Y2", "batch.units"):
                check_item(s[key], None, status=expected, unit="1")
            if conflict == "kg":
                check_item(s["P0.desc.Y"], Q(5, 12),
                           flags=("DESCRIPTIVE_ONLY",), unit="kg")
            else:
                check_item(s["P0.desc.Y"], None, status=expected, unit=p.unit)
        elif conflict in ("support_false", "both"):
            _check_e_align_issue(s, p, expected)
        else:
            # unit kg: local desc.Y survives on A/B while inference conflicts
            if name == "M":
                for g, yv in (("A", Q(0)), ("B", Q(3))):
                    check_item(s[f"{g}.desc.Y"], yv,
                               flags=("DESCRIPTIVE_ONLY",), unit="kg")
                    for f in ("J1", "J2"):
                        check_item(s[f"{g}.desc.{f}"], None,
                                   status=CONFLICT, unit="1")
                        check_item(s[f"{g}.K.{f}"], None,
                                   status=CONFLICT, unit="1")
                        check_item(s[f"{g}.zero.{f}"], None,
                                   status=OUT, unit="1")
            else:
                for g in ("A", "B"):
                    check_item(s[f"{g}.desc.Y"],
                               Q(25, 16) if g == "A" else Q(33, 16),
                               flags=("DESCRIPTIVE_ONLY",), unit="kg")
            check_item(s["batch.units"], None, status=expected, unit="1")
    conflict_map = uniform_compare_expected(p, CONFLICT)
    assert_compare_expected(c0, conflict_map)
    assert_compare_expected(c1, conflict_map)
    rep = r4.repeat(p, {0: c0, 1: c1}, planned=2)
    check_repeat_series(rep, p, {0: c0, 1: c1}, 2,
                        {0: conflict_map, 1: conflict_map})
    for key in compare_keys(p):
        assert rep.available[key] == 0
        _assert_repeat_unavailable(rep, key, planned=2)


# --- r4: duplicate pair member on full F4 C ---

def _f4_c_dup_rows(dup_group, reverse=False):
    rows = []
    for x in _f4_rows("C"):
        if x.group == dup_group and x.pair == 3:
            x = Row(x.key, x.group, x.x, x.z, x.y, 2)
        rows.append(x)
    if reverse:
        rows = list(reversed(rows))
    return rows


def _check_f4_dup_summary(s, plan, rows, dup_group):
    full_keys(s, plan)
    other = "A" if dup_group == "B" else "B"
    # repeated group loses all local and inference fields
    for key in [k for k in s.items if k.startswith(dup_group + ".")]:
        check_item(s[key], None, status=INVALID, unit="1")
    recs = [r for r in rows if r.group == other]
    ys = [resp(other, r.x, r.z) for r in recs]
    mean_y, _, _ = mean_var(ys)
    check_item(s[f"{other}.desc.Y"], mean_y,
               flags=("DESCRIPTIVE_ONLY",), unit="1")
    for fname, idx in (("J1", 0), ("J2", 1)):
        vals = [ev(y)[idx] for y in ys]
        hits = sum(vals)
        nf = (("NO_HITS",) if hits == 0 else
              ("ALL_HITS",) if hits == len(vals) else ())
        check_item(s[f"{other}.desc.{fname}"], Q(sum(vals), len(vals)),
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
        check_item(s[f"{other}.K.{fname}"], int(hits),
                   flags=nf + ("DESCRIPTIVE_ONLY",), unit="1")
        check_item(s[f"{other}.zero.{fname}"], None, status=INVALID, unit="1")
    for key in (f"{other}.Y", f"{other}.V", f"{other}.W.Y", f"{other}.Y2",
                f"{other}.J1", f"{other}.J2", f"{other}.s2.J1",
                f"{other}.s2.J2", f"{other}.W.J1", f"{other}.W.J2"):
        check_item(s[key], None, status=INVALID, unit="1")
    for key in s.items:
        if not (key.startswith("A.") or key.startswith("B.")):
            check_item(s[key], None, status=INVALID, unit="1")
    assert s.pairs is None


@pytest.mark.parametrize("dup_group", ["A", "B"])
def test_g7_r4_duplicate_pair_member_f4_basic_order(dup_group):
    p = make_plan(design="C", n=8, w=Q(1, 2), basis="L", source="src")
    rows = _f4_c_dup_rows(dup_group)
    s = r4.summarize(batch_for(p, rows))
    _check_f4_dup_summary(s, p, rows, dup_group)
    s_rev = r4.summarize(batch_for(p, _f4_c_dup_rows(dup_group, reverse=True)))
    _check_f4_dup_summary(s_rev, p, _f4_c_dup_rows(dup_group, reverse=True), dup_group)
    assert s_rev.items == s.items
    c = r4.compare(s)
    assert set(c) == compare_keys(p)
    for key, item in c.items():
        check_item(item, None, status=INVALID, unit="1")


@pytest.mark.parametrize("dup_group", ["A", "B"])
@pytest.mark.parametrize("anomaly", ["kg", "support_none", "other_bad"])
def test_g7_r4_duplicate_stacked_anomalies_and_order(dup_group, anomaly):
    base = make_plan(design="C", n=8, w=Q(1, 2), basis="L", source="src")
    other = "A" if dup_group == "B" else "B"
    rows = _f4_c_dup_rows(dup_group)
    if anomaly == "kg":
        p = replace(base, unit="kg")
    elif anomaly == "support_none":
        p = replace(base, support_ok=None)
    else:
        p = base
        other_last = [r for r in rows if r.group == other and r.pair == 3][0]
        new_rows = []
        for r in rows:
            if r.key == other_last.key:
                new_rows.append(Row(r.key, r.group, r.x, r.z, Q(0), r.pair))
            else:
                new_rows.append(r)
        rows = new_rows
    for rev in (False, True):
        rr = list(reversed(rows)) if rev else rows
        s = r4.summarize(batch_for(p, rr))
        full_keys(s, p)
        if anomaly == "other_bad":
            for key, item in s.items.items():
                check_item(item, None, status=INVALID,
                           unit=(p.unit if key.endswith(".desc.Y") else "1"))
            continue
        # repeated group all invalid
        for key in [k for k in s.items if k.startswith(dup_group + ".")]:
            check_item(s[key], None, status=INVALID,
                       unit=("kg" if (anomaly == "kg" and key.endswith(".desc.Y")) else "1"))
        # unrepeated group detailed statuses
        recs = [r for r in rr if r.group == other]
        ys = [resp(other, r.x, r.z) for r in recs]
        if anomaly == "kg":
            mean_y, _, _ = mean_var(ys)
            check_item(s[f"{other}.desc.Y"], mean_y,
                       flags=("DESCRIPTIVE_ONLY",), unit="kg")
            for fname in ("J1", "J2"):
                check_item(s[f"{other}.desc.{fname}"], None,
                           status=CONFLICT, unit="1")
                check_item(s[f"{other}.K.{fname}"], None,
                           status=CONFLICT, unit="1")
                check_item(s[f"{other}.zero.{fname}"], None,
                           status=INVALID, unit="1")
            for key in (f"{other}.Y", f"{other}.V", f"{other}.W.Y",
                        f"{other}.Y2", f"{other}.J1", f"{other}.J2",
                        f"{other}.s2.J1", f"{other}.s2.J2",
                        f"{other}.W.J1", f"{other}.W.J2"):
                check_item(s[key], None, status=INVALID, unit="1")
        else:  # support_none
            for fname in ("Y", "J1", "J2"):
                check_item(s[f"{other}.desc.{fname}"], None,
                           status=MISSING, unit="1")
            for fname in ("J1", "J2"):
                check_item(s[f"{other}.K.{fname}"], None,
                           status=MISSING, unit="1")
                check_item(s[f"{other}.zero.{fname}"], None,
                           status=INVALID, unit="1")
            for key in (f"{other}.Y", f"{other}.V", f"{other}.W.Y",
                        f"{other}.Y2", f"{other}.J1", f"{other}.J2",
                        f"{other}.s2.J1", f"{other}.s2.J2",
                        f"{other}.W.J1", f"{other}.W.J2"):
                check_item(s[key], None, status=INVALID, unit="1")
        for key in s.items:
            if not (key.startswith("A.") or key.startswith("B.")):
                check_item(s[key], None, status=INVALID,
                           unit=("kg" if (anomaly == "kg" and key.endswith(".desc.Y")) else "1"))
        assert s.pairs is None
        if not rev:
            first_items = dict(s.items)
        else:
            assert s.items == first_items


def test_g7_r4_controls_complete_lost_key_coord_conflict_duplicate_impl_key():
    p = make_plan(design="C", n=8, w=Q(1, 2), basis="L", source="src")
    full = _f4_rows("C")
    # complete
    sc = r4.summarize(batch_for(p, full))
    assert_valid_summary(sc, p, full)
    cc = r4.compare(sc)
    check_contributions_from_rows(p, full, cc)
    check_item(sc["pair.n"], 4, flags=(), unit="1")
    assert len(sc.pairs) == 4
    # only lost last key
    lost = []
    for x in full:
        pr = x.pair
        if x.group == "B" and x.pair == 3:
            pr = None
        lost.append(Row(x.key, x.group, x.x, x.z, x.y, pr))
    sl = r4.summarize(batch_for(p, lost))
    full_keys(sl, p)
    for g in ("A", "B"):
        for f in ("Y", "J1", "J2"):
            assert sl[f"{g}.{f}"].status == OK
        for field in ("J1", "J2"):
            assert sl[f"{g}.zero.{field}"].status == OK
    for key in ("pair.cov.Y", "pair.n", "D.W.Y", "pop.W.Y", "D.correction",
                "pop.V", "pop.V_alt", "batch.units"):
        check_item(sl[key], None, status=MISSING, unit="1")
    check_item(sl["D.Y"], Q(1, 2), flags=(), unit="1")
    check_item(sl["pop.Y"], Q(29, 16), flags=(), unit="1")
    check_item(sl["pop.desc.Y"], Q(29, 16), flags=("DESCRIPTIVE_ONLY",), unit="1")
    cl = r4.compare(sl)
    assert cl["A.Y"].status == OK and cl["D.Y"].status == OK
    check_item(cl["pop.zero.J1"], None, status=MISSING, unit="1")
    check_item(cl["pop.zero.J2"], None, status=MISSING, unit="1")
    # same pair key but coordinates differ: alter A pair2 valid row to (1,1)
    changed = []
    for x in full:
        if x.group == "A" and x.pair == 2:
            changed.append(make_row(x.key, "A", 1, 1, pair=2))
        else:
            changed.append(x)
    scf = r4.summarize(batch_for(p, changed))
    full_keys(scf, p)
    for g in ("A", "B"):
        recs = [r for r in changed if r.group == g]
        ys = [resp(g, r.x, r.z) for r in recs]
        check_item(scf[f"{g}.desc.Y"], mean_var(ys)[0],
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
        check_item(scf[f"{g}.Y"], None, status=CONFLICT, unit="1")
        check_item(scf[f"{g}.V"], None, status=CONFLICT, unit="1")
        for field in ("J1", "J2"):
            check_item(scf[f"{g}.zero.{field}"], None,
                       status=CONFLICT, unit="1")
            assert scf[f"{g}.K.{field}"].status == OK
    for key in ("D.Y", "pop.Y", "pair.cov.Y", "pair.n", "D.W.Y",
                "pop.W.Y", "pop.V", "batch.units"):
        check_item(scf[key], None, status=CONFLICT, unit="1")
    ccf = r4.compare(scf)
    for g in ("A", "B", "pop"):
        assert ccf[f"{g}.Y"].status == CONFLICT
        assert ccf[f"{g}.zero.J1"].status == CONFLICT
        assert ccf[f"{g}.zero.J2"].status == CONFLICT
    # duplicate implementation row key -> common INVALID everywhere
    bad = list(full)
    xb = bad[-1]
    bad[-1] = Row(bad[0].key, xb.group, xb.x, xb.z, xb.y, xb.pair)
    sb = r4.summarize(batch_for(p, bad))
    full_keys(sb, p)
    for key, item in sb.items.items():
        check_item(item, None, status=INVALID, unit="1")
    cb = r4.compare(sb)
    assert set(cb) == compare_keys(p)
    for key, item in cb.items():
        check_item(item, None, status=INVALID, unit="1")


@pytest.mark.parametrize("dup_group", ["A", "B"])
def test_g7_r4_duplicate_with_complete_f4_r2(dup_group):
    p = make_plan(design="C", n=8, w=Q(1, 2), basis="L", source="src")
    bad_rows = _f4_c_dup_rows(dup_group)
    good_rows = _f4_rows("C")
    cb, sb = _contrib(p, bad_rows, r=0)
    cg, sg = _contrib(p, good_rows, r=1)
    assert_valid_summary(sg, p, good_rows, r=1)
    bad_map = uniform_compare_expected(p, INVALID)
    good_map = expected_valid_compare(p, good_rows)
    assert_compare_expected(cb, bad_map)
    assert_compare_expected(cg, good_map)
    rep = r4.repeat(p, {0: cb, 1: cg}, planned=2)
    check_repeat_series(rep, p, {0: cb, 1: cg}, 2,
                        {0: bad_map, 1: good_map})
    for key in compare_keys(p):
        expected_avail = 0 if ".grid." in key else 1
        assert rep.available[key] == expected_avail, (dup_group, key,
                                                      rep.available[key], expected_avail)
        _assert_repeat_unavailable(rep, key, planned=2)


# ---------------------------------------------------------------------------
# Group 8: replay, repeat, regression, limits and read-only history
# ---------------------------------------------------------------------------

CONFIGS = [
    ("I", "P0", None, 100),
    ("I", "P1", None, 100),
    ("I", "A", None, 100),
    ("I", "B", None, 100),
    ("M", None, Q(1, 2), 100),
    ("M", None, Q(9, 10), 100),
    ("S", None, Q(1, 2), 100),
    ("S", None, Q(9, 10), 100),
    ("C", None, Q(1, 2), 100),
    ("C", None, Q(9, 10), 100),
    ("I", "A", None, 32),
]
BUDGETS = (100, 400, 1600)


def independent_replay(design, condition, w, m, n, seed):
    rng = random.Random(seed)
    draws = []
    rows = []

    def draw(k):
        val = rng.randrange(k)
        draws.append(val)
        return val

    def coordinate():
        sign = draw(2)
        idx = draw(m)
        return Q((2 * sign - 1) * (2 * idx + 1), 2 * m)

    n_inputs = n // 2 if design == "C" else n
    for i in range(n_inputs):
        if design == "M":
            digit = draw(10)
            threshold = 5 if w == Q(1, 2) else 9
            groups = ("A" if digit < threshold else "B",)
        elif design == "S":
            groups = ("A" if i < n // 2 else "B",)
        elif design == "C":
            groups = ("A", "B")
        else:
            groups = (condition,)
        x, z = coordinate(), coordinate()
        for g in groups:
            pair = i if design == "C" else None
            rows.append(Row(len(rows), g, x, z, resp(g, x, z), pair))
    return rows, tuple(draws)


@pytest.mark.parametrize("i", list(range(11)))
def test_g8_first_batch_replay_and_contributions(i):
    design, condition, w, m = CONFIGS[i]
    p = r4.cell(i, 0)
    assert type(p) is r4.Plan
    assert p.version == VERSION
    assert (p.design, p.n, p.condition, p.w, p.m) == (design, 100, condition, w, m)
    assert p.basis == r4.LAW
    assert p.source == (r4.LAW if w is not None else None)
    seed = r4.seed_for(i, 0, 0)
    assert seed == 1700000 + 10000 * i
    b = r4.generate(p, seed, 0)
    assert type(b) is r4.Batch
    assert b.r == 0 and b.seed == seed and b.failures == ()
    assert b.plan == p
    expected_rows, expected_draws = independent_replay(
        design, condition, w, m, 100, seed)
    assert b.draws == expected_draws
    assert len(b.rows) == len(expected_rows)
    for got, exp in zip(b.rows, expected_rows):
        assert type(got) is Row
        assert type(got.key) is int and got.key == exp.key
        assert type(got.group) is str and got.group == exp.group
        assert type(got.x) is Q and got.x == exp.x
        assert type(got.z) is Q and got.z == exp.z
        assert type(got.y) is Q and got.y == exp.y
        assert got.pair == exp.pair
        if design == "C":
            assert type(got.pair) is int
        else:
            assert got.pair is None
        # Compare against the public interface as well as independent arithmetic.
        assert sample.response(got.group, got.x, got.z) == got.y
        assert got.y == resp(got.group, got.x, got.z)
        if condition not in ("P0", "P1"):
            got_events = sample.events(got.y)
            assert got_events == ev(got.y) == ev(exp.y)
            assert got_events == ev(resp(got.group, got.x, got.z))
            assert got_events == ev(resp(exp.group, exp.x, exp.z))
        else:
            assert got.y == resp(got.group, got.x, got.z)
    s = r4.summarize(b)
    assert_valid_summary(s, p, expected_rows, r=0, seed=seed)
    c = r4.compare(s)
    check_contributions_from_rows(p, expected_rows, c, r=0, seed=seed)
    if i in (7, 9):
        for f in ("Y", "J1", "J2"):
            avals = [resp("A", r.x, r.z) if f == "Y"
                     else ev(resp("A", r.x, r.z))[0 if f == "J1" else 1]
                     for r in expected_rows if r.group == "A"]
            bvals = [resp("B", r.x, r.z) if f == "Y"
                     else ev(resp("B", r.x, r.z))[0 if f == "J1" else 1]
                     for r in expected_rows if r.group == "B"]
            ma, _, _ = mean_var(avals)
            mb, _, _ = mean_var(bvals)
            equal = (ma + mb) / 2
            weighted = w * ma + (1 - w) * mb
            check_item(s[f"pop.desc.{f}"], equal,
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            check_item(s[f"pop.{f}"], weighted, flags=(), unit="1")


def test_g8_seed_budget_label_random_state_and_limits():
    all_seeds = []
    for i in range(11):
        for j in range(3):
            for r in range(100):
                ss = r4.seed_for(i, j, r)
                assert type(ss) is int
                assert ss == 1700000 + 10000 * i + 1000 * j + r
                all_seeds.append(ss)
    assert len(all_seeds) == 3300 and len(set(all_seeds)) == 3300
    for i, (design, condition, w, m) in enumerate(CONFIGS):
        for j, n in enumerate(BUDGETS):
            p = r4.cell(i, j)
            assert type(p) is r4.Plan and p.version == VERSION
            assert (p.design, p.n, p.condition, p.w, p.m) == (design, n, condition, w, m)
            assert p.basis == r4.LAW
            assert p.source == (r4.LAW if w is not None else None)
            assert p.target == "simulation" and p.unit == "1"
            assert p.support_ok is True and p.partition_ok is True
            assert p.dependent is False and p.shared is False
    # Do not modify the global random seed/state; replay only the designated
    # first batch (i=4, j=0, r=0).
    state = random.getstate()
    p = r4.cell(4, 0)
    assert r4.seed_for(4, 0, 0) == 1740000
    b1 = r4.generate(p, 1740000, 0)
    assert random.getstate() == state
    assert len(b1.rows) == 100
    assert r4.label(Q(1, 2), 4) == "A" and r4.label(Q(1, 2), 5) == "B"
    assert r4.label(Q(9, 10), 8) == "A" and r4.label(Q(9, 10), 9) == "B"
    for digit in (-1, 10):
        with pytest.raises(ValueError):
            r4.label(Q(1, 2), digit)
    with pytest.raises(ValueError):
        r4.label(Q(3, 4), 0)
    with pytest.raises(ValueError):
        r4.cell(11, 0)
    with pytest.raises(ValueError):
        r4.cell(0, 3)
    with pytest.raises(ValueError):
        r4.seed_for(0, 0, 100)
    with pytest.raises(ValueError):
        r4.seed_for(0, 0, -1)
    # Non-grid fixtures do not masquerade as random batches; validate metadata
    # through summary of a designated first-batch fixture rather than calling
    # generate on any additional plan (forbidden by the execution brief).


def test_g8_repeat_p0_two_equal_batches_failure_unexecuted_and_missing():
    p = make_plan(design="I", n=2, condition="P0", basis="L")
    rows0 = [make_row(0, "P0", 0, 0), make_row(1, "P0", 0, 1)]
    rows1 = [make_row(0, "P0", 1, 0), make_row(1, "P0", 1, 1)]
    c0, s0 = _contrib(p, rows0, r=0)
    c1, s1 = _contrib(p, rows1, r=1)
    assert_valid_summary(s0, p, rows0, r=0)
    assert_valid_summary(s1, p, rows1, r=1)
    map0 = expected_valid_compare(p, rows0)
    map1 = expected_valid_compare(p, rows1)
    assert_compare_expected(c0, map0)
    assert_compare_expected(c1, map1)
    rep = r4.repeat(p, {0: c0, 1: c1}, planned=2)
    check_repeat_series(rep, p, {0: c0, 1: c1}, 2, {0: map0, 1: map1})
    assert rep.completed == 2 and rep.failed == 0 and rep.unexecuted == 0
    assert rep.available["P0.Y"] == 2
    check_item(rep.items["P0.mean.Y"], Q(1, 2), flags=(), unit="1")
    check_item(rep.items["P0.mcse2.Y"], Q(1, 4), flags=(), unit="1")
    check_item(rep.items["P0.mean.W.Y"], Q(0), flags=(), unit="1")
    check_item(rep.items["P0.mcse2.W.Y"], Q(0), flags=(), unit="1")
    check_item(rep.items["P0.mean.V"], Q(0), flags=(), unit="1")
    check_item(rep.items["P0.mcse2.V"], Q(0), flags=(), unit="1")
    check_item(rep.items["P0.mean.continuous.error.Y"], Q(1, 6), flags=(), unit="1")
    check_item(rep.items["P0.mcse2.continuous.error.Y"], Q(1, 4), flags=(), unit="1")
    check_item(rep.items["P0.mean.continuous.square.Y"], Q(5, 18), flags=(), unit="1")
    check_item(rep.items["P0.mcse2.continuous.square.Y"], Q(1, 36), flags=(), unit="1")
    assert rep.available["P0.grid.error.Y"] == 0
    check_item(rep.items["P0.mean.grid.error.Y"], None, status=MISSING, unit="1")
    check_item(rep.items["P0.mcse2.grid.error.Y"], None, status=MISSING, unit="1")
    # one failed and one unexecuted index
    details_f = {0: c0, 1: "boom-k"}
    expected_f = {0: map0, 1: "boom-k"}
    repf = r4.repeat(p, details_f, planned=3)
    check_repeat_series(repf, p, details_f, 3, expected_f)
    assert repf.completed == 1 and repf.failed == 1 and repf.unexecuted == 1
    assert repf.available["P0.Y"] == 1
    check_item(repf.items["P0.mean.Y"], None, status=MISSING, unit="1")
    assert repf.series["P0.Y"][0].status == OK
    assert repf.series["P0.Y"][1].status == MISSING
    assert "boom-k" in repf.series["P0.Y"][1].reason
    assert repf.series["P0.Y"][2].status == MISSING
    assert "unexecuted" in repf.series["P0.Y"][2].reason
    # missing field on one contribution affects only that metric series
    cm = r4.compare(s0)
    del cm["P0.Y"]
    expected_cm = {k: v for k, v in map0.items() if k != "P0.Y"}
    assert_compare_expected(cm, expected_cm)
    details_m = {0: cm, 1: c1}
    repm = r4.repeat(p, details_m, planned=2)
    check_repeat_series(repm, p, details_m, 2,
                        {0: expected_cm, 1: map1})
    assert repm.available["P0.Y"] == 1
    check_item(repm.items["P0.mean.Y"], None, status=MISSING, unit="1")
    check_item(repm.items["P0.mcse2.Y"], None, status=MISSING, unit="1")
    assert repm.series["P0.Y"][0].status == MISSING
    assert "field absent" in repm.series["P0.Y"][0].reason
    assert repm.series["P0.Y"][1].status == OK
    assert repm.available["P0.W.Y"] == 2
    check_item(repm.items["P0.mean.W.Y"], Q(0), flags=(), unit="1")
    check_item(repm.items["P0.mcse2.W.Y"], Q(0), flags=(), unit="1")


@pytest.mark.parametrize("i", list(range(11)))
def test_g8_version_regression_and_mixed_rejection(i):
    p4 = r4.cell(i, 0)
    p3 = r3.cell(i, 0)
    seed = 1700000 + 10000 * i
    b4 = r4.generate(p4, seed, 0)
    b3 = r3.generate(p3, seed, 0)
    assert type(b4) is r4.Batch and type(b3) is r3.Batch
    assert b4.rows == b3.rows
    assert b4.draws == b3.draws
    s4 = r4.summarize(b4)
    s3 = r3.summarize(b3)
    assert s4.version == VERSION and s3.version == R3_VERSION
    assert s4.metadata["version"] == VERSION and s3.metadata["version"] == R3_VERSION
    assert set(s4.items) == set(s3.items)
    for key in s4.items:
        a, b = s4.items[key], s3.items[key]
        assert a.version == VERSION and b.version == R3_VERSION
        assert (a.value, a.status, a.flags, a.unit, a.target) == (
            b.value, b.status, b.flags, b.unit, b.target)
    c4 = r4.compare(s4)
    c3 = r3.compare(s3)
    assert set(c4) == set(c3) == compare_keys(p4)
    for key in c4:
        a, b = c4[key], c3[key]
        assert a.version == VERSION and b.version == R3_VERSION
        assert (a.value, a.status, a.flags, a.unit, a.target) == (
            b.value, b.status, b.flags, b.unit, b.target)
    with pytest.raises(ValueError):
        r4.compare(s3)
    with pytest.raises(ValueError):
        r3.compare(s4)
    with pytest.raises(ValueError):
        r4.repeat(p4, {0: c3}, planned=2)
    with pytest.raises(ValueError):
        r4.repeat(p4, {0: c4, 1: c3}, planned=2)
    with pytest.raises(ValueError):
        r4.reference(p3)
    with pytest.raises(ValueError):
        r4.targets(p3)
    with pytest.raises(ValueError):
        r4.compare(s4, r3.targets(p3))
    with pytest.raises(ValueError):
        r3.compare(s3, r4.targets(p4))
    with pytest.raises(ValueError):
        r4.summarize(b3)
    with pytest.raises(ValueError):
        r3.summarize(b4)


def test_g8_cross_plan_weight_budget_grid_and_duplicate_stream_rejection():
    # Mixed-plan rejection uses manual fixture batches only; no additional
    # random plans are generated and global random state is untouched.
    def contrib_rows(p, rows, r):
        s = r4.summarize(batch_for(p, rows, r=r, seed=None))
        return r4.compare(s)

    cases = []
    # condition differs (I P0 vs I P1)
    p_p0 = make_plan(design="I", n=2, condition="P0", basis="L")
    p_p1 = make_plan(design="I", n=2, condition="P1", basis="L")
    rows_p0 = [make_row(0, "P0", 0, 0), make_row(1, "P0", Q(1, 2), 0)]
    rows_p1 = [make_row(0, "P1", 0, 0), make_row(1, "P1", Q(1, 2), 0)]
    cases.append((p_p0, rows_p0, p_p1, rows_p1))
    # weight differs (M w=1/2 vs 9/10, same two-row fixture)
    p_m1 = make_plan(design="M", n=2, w=Q(1, 2), basis="L", source="src")
    p_m2 = make_plan(design="M", n=2, w=Q(9, 10), basis="L", source="src")
    rows_m = [make_row(0, "A", 0, 0), make_row(1, "B", 1, 1)]
    cases.append((p_m1, rows_m, p_m2, rows_m))
    # budget differs (I P0 n=2 vs n=4)
    p_b1 = make_plan(design="I", n=2, condition="P0", basis="L")
    p_b2 = make_plan(design="I", n=4, condition="P0", basis="L")
    rows_b1 = [make_row(0, "P0", 0, 0), make_row(1, "P0", 1, 0)]
    rows_b2 = [make_row(0, "P0", 0, 0), make_row(1, "P0", Q(1, 2), 0),
               make_row(2, "P0", 1, 0), make_row(3, "P0", Q(1, 2), 0)]
    cases.append((p_b1, rows_b1, p_b2, rows_b2))
    # grid differs (I A m=32 vs m=100; valid grid coordinates)
    p_g1 = make_plan(design="I", n=2, condition="A", m=32, basis="L")
    p_g2 = make_plan(design="I", n=2, condition="A", m=100, basis="L")
    rows_g1 = [make_row(0, "A", Q(1, 64), Q(3, 64)),
               make_row(1, "A", Q(-1, 64), Q(-3, 64))]
    rows_g2 = [make_row(0, "A", Q(1, 200), Q(3, 200)),
               make_row(1, "A", Q(-1, 200), Q(-3, 200))]
    cases.append((p_g1, rows_g1, p_g2, rows_g2))
    for p1, r1, p2, r2 in cases:
        c1 = contrib_rows(p1, r1, r=1)
        c2 = contrib_rows(p2, r2, r=0)
        with pytest.raises(ValueError):
            r4.repeat(p1, {0: c2, 1: c1}, planned=2)
        with pytest.raises(ValueError):
            r4.repeat(p2, {0: c2, 1: c1}, planned=2)
    # Seed uniqueness over the full declared matrix is checked above; no extra
    # random stream is generated here.


HISTORY_DIR = Path(__file__).resolve().parents[2] / "examples" / "UQ-SAMPLE-01-r2-dev01"


@lru_cache(maxsize=None)
def _load_history():
    with (HISTORY_DIR / "manifest.json").open("r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    with (HISTORY_DIR / "ledger.json").open("r", encoding="utf-8") as fh:
        ledger = json.load(fh)
    cells = [json.loads(line) for line in
             (HISTORY_DIR / "cells.jsonl").read_text(encoding="utf-8").splitlines()
             if line.strip()]
    starts = [json.loads(line) for line in
              (HISTORY_DIR / "starts.jsonl").read_text(encoding="utf-8").splitlines()
              if line.strip()]
    batches = [json.loads(line) for line in
               (HISTORY_DIR / "batches.jsonl").read_text(encoding="utf-8").splitlines()
               if line.strip()]
    return manifest, ledger, cells, starts, batches


def _expected_h_keys(i, j):
    design, condition, w, m = CONFIGS[i]
    T = condition not in ("P0", "P1")
    if design == "I":
        scopes = (condition,)
    elif design == "M":
        scopes = ("pop",)
    else:
        scopes = ("A", "B", "pop", "D")
    fields = ("Y", "J1", "J2") if T else ("Y",)
    keys = set()
    for g in scopes:
        for f in fields:
            keys.add(f"{g}.{f}")
            keys.add(f"{g}.W.{f}")
            if g != "D" and f in ("J1", "J2"):
                keys.add(f"{g}.zero.{f}")
            for name in ("continuous", "grid"):
                for op in ("error", "square"):
                    keys.add(f"{g}.{name}.{op}.{f}")
        if g != "D":
            keys.add(f"{g}.V")
            for name in ("continuous", "grid"):
                for op in ("error", "square"):
                    keys.add(f"{g}.{name}.{op}.V")
    return keys


def _decode_h(raw):
    if isinstance(raw, list):
        assert len(raw) == 4
        val, status, reason, flags = raw
        return status, val, tuple(flags)
    return OK, raw, ()


def _as_q(raw):
    if isinstance(raw, int) and not isinstance(raw, bool):
        return Q(raw)
    return Q(str(raw))


def _assert_no_float(tree):
    if isinstance(tree, float):
        raise AssertionError("inexact float in historical summary")
    if isinstance(tree, dict):
        for v in tree.values():
            _assert_no_float(v)
    elif isinstance(tree, list):
        for v in tree:
            _assert_no_float(v)


def test_g8_history_readonly_33_cells_H_recompute_ledger():
    manifest, ledger, cells, starts, batches = _load_history()
    assert manifest["task"] == "UQ-SAMPLE-01-r2-dev01"
    assert len(manifest["plans"]) == 33
    man = {(r["i"], r["j"]): r for r in manifest["plans"]}
    assert set(man) == {(i, j) for i in range(11) for j in range(3)}
    for (i, j), rec in man.items():
        design, condition, w, m = CONFIGS[i]
        n = BUDGETS[j]
        pl = rec["plan"]
        assert pl["design"] == design and pl["n"] == n and pl["condition"] == condition
        assert pl["m"] == m
        assert pl["w"] == (None if w is None else f"{w.numerator}/{w.denominator}")
        assert pl["basis"] and isinstance(pl["basis"], str)
        assert pl["source"] == (pl["basis"] if w is not None else None)
        assert (pl["target"], pl["unit"], pl["support_ok"], pl["partition_ok"],
                pl["dependent"], pl["shared"]) == (
            "simulation", "1", True, True, False, False)
        assert rec["model"] == ("P-v1" if condition in ("P0", "P1") else "T-v1")
        assert rec["groups"] == (
            {condition: SUPPORTS[condition]} if design == "I"
            else {"A": SUPPORTS["A"], "B": SUPPORTS["B"]})
        assert rec["independent_units"] == (n // 2 if design == "C" else n)
        assert rec["seeds"] == [1700000 + 10000 * i + 1000 * j + r
                                for r in range(100)]
    assert len(starts) == 3300
    expected_starts = {
        (i, j, r, 1700000 + 10000 * i + 1000 * j + r)
        for i in range(11) for j in range(3) for r in range(100)
    }
    got_starts = {(x["i"], x["j"], x["r"], x["seed"]) for x in starts}
    assert got_starts == expected_starts and len(got_starts) == 3300
    assert len(cells) == 33
    cellmap = {(c["i"], c["j"]): c for c in cells}
    assert set(cellmap) == {(i, j) for i in range(11) for j in range(3)}
    assert len(batches) == 3300
    by_cell = {}
    for rec in batches:
        by_cell.setdefault((rec["i"], rec["j"]), []).append(rec)
    assert set(by_cell) == set(cellmap)
    for (i, j), recs in by_cell.items():
        design, condition, w, m = CONFIGS[i]
        n = BUDGETS[j]
        assert len(recs) == 100
        assert sorted(x["r"] for x in recs) == list(range(100))
        exp_keys = _expected_h_keys(i, j)
        vals = {k: [] for k in exp_keys}
        flag_counts = Counter()
        neg_batches = 0
        single_batches = 0
        seen_r = set()
        for rec in recs:
            rr = rec["r"]
            assert rr not in seen_r
            seen_r.add(rr)
            assert rec["seed"] == 1700000 + 10000 * i + 1000 * j + rr
            assert rec["planned"] == n and rec["completed"] == n
            assert rec["failed"] == 0 and rec["unexecuted"] == 0
            assert rec["state"] == "COMPLETE" and rec["failures"] == []
            assert rec["units"] == (n // 2 if design == "C" else n)
            groups = (condition,) if design == "I" else ("A", "B")
            assert set(rec["counts"]) == set(groups)
            assert sum(rec["counts"].values()) == n
            if design in ("S", "C"):
                assert rec["counts"]["A"] == n // 2
                assert rec["counts"]["B"] == n // 2
            if design == "I":
                assert rec["counts"][condition] == n
            _assert_no_float(rec["items"])
            for iv in rec["items"].values():
                if isinstance(iv, list):
                    assert len(iv) == 4 and iv[1] == OK
                else:
                    assert iv is not None
            assert set(rec["H"]) == exp_keys
            h_flags_seen = set()
            for key, raw in rec["H"].items():
                status, val, flags = _decode_h(raw)
                assert status == OK and val is not None
                vals[key].append(_as_q(val))
                for fl in flags:
                    flag_counts[f"{key}:{fl}"] += 1
                    h_flags_seen.add(fl)
            neg_batches += int("NEGATIVE_CORRECTION" in h_flags_seen)
            single_batches += int("SINGLE_GROUP_DRAW" in h_flags_seen)
        cell = cellmap[(i, j)]
        _assert_no_float(cell)
        assert cell["planned"] == n * 100 and cell["completed"] == n * 100
        assert cell["failed"] == 0 and cell["unexecuted"] == 0
        assert cell["units"] == (n // 2 if design == "C" else n) * 100
        assert cell["batches_planned"] == 100 and cell["batches_completed"] == 100
        assert cell["batches_failed"] == 0 and cell["batches_unexecuted"] == 0
        assert cell["min_available"] == 100
        assert cell["negative_corrections"] == neg_batches
        assert cell["single_group_draws"] == single_batches
        assert set(cell["available"]) == exp_keys
        assert all(v == 100 for v in cell["available"].values())
        flags_expected = {k: v for k, v in flag_counts.items() if v}
        assert cell["flags"] == flags_expected
        expected_cell_h_keys = set()
        for key in exp_keys:
            scope, metric = key.split(".", 1)
            expected_cell_h_keys.add(f"{scope}.mean.{metric}")
            expected_cell_h_keys.add(f"{scope}.mcse2.{metric}")
        assert set(cell["H"]) == expected_cell_h_keys
        for key in exp_keys:
            data = vals[key]
            assert len(data) == 100
            mean = sum(data) / 100
            mcse2 = sum((x - mean) ** 2 for x in data) / (100 * 99)
            scope, metric = key.split(".", 1)
            mk = f"{scope}.mean.{metric}"
            vk = f"{scope}.mcse2.{metric}"
            avg_raw = cell["H"][mk]
            m2_raw = cell["H"][vk]
            assert _decode_h(avg_raw)[0] == OK and _decode_h(m2_raw)[0] == OK
            assert _as_q(_decode_h(avg_raw)[1]) == mean
            assert _as_q(_decode_h(m2_raw)[1]) == mcse2
    led_cells = {(c["i"], c["j"]): c for c in ledger["cells"]}
    assert set(led_cells) == set(cellmap)
    numeric_fields = ("planned", "completed", "failed", "unexecuted", "units",
                      "batches_planned", "batches_completed", "batches_failed",
                      "batches_unexecuted", "min_available",
                      "negative_corrections", "single_group_draws")
    for key, cell in cellmap.items():
        for field in numeric_fields:
            assert led_cells[key][field] == cell[field]
    total = ledger["total"]
    assert total["cells"] == 33 and total["min_available"] == 100
    assert total["global_random_unchanged"] is True
    for field in numeric_fields:
        if field == "min_available":
            assert total[field] == min(c[field] for c in cells)
        else:
            assert total[field] == sum(c[field] for c in cells)
    assert total["batches_planned"] == 3300
    assert total["batches_completed"] == 3300
    assert total["batches_failed"] == 0 and total["batches_unexecuted"] == 0


# ---------------------------------------------------------------------------
# Group 7 remaining contract checks
# ---------------------------------------------------------------------------

def test_g7_single_row_s_c_degrees_of_freedom():
    for design in ("S", "C"):
        p = make_plan(design=design, n=2, w=Q(1, 2), basis="L", source="src")
        coord = (Q(1), Q(49, 50))
        if design == "C":
            rows = [make_row(0, "A", *coord, pair=0),
                    make_row(1, "B", *coord, pair=0)]
        else:
            rows = [make_row(0, "A", *coord), make_row(1, "B", *coord)]
        s = r4.summarize(batch_for(p, rows))
        full_keys(s, p)
        for g, yv, j1v, j2v in (("A", Q(1), Q(0), Q(0)),
                                ("B", Q(3), Q(1), Q(1))):
            check_item(s[f"{g}.Y"], yv, flags=(), unit="1")
            check_item(s[f"{g}.J1"], j1v, flags=(), unit="1")
            check_item(s[f"{g}.J2"], j2v, flags=(), unit="1")
            check_item(s[f"{g}.desc.Y"], yv,
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            check_item(s[f"{g}.desc.J1"], j1v,
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            check_item(s[f"{g}.desc.J2"], j2v,
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            for key in (f"{g}.V", f"{g}.W.Y", f"{g}.s2.J1", f"{g}.W.J1",
                        f"{g}.s2.J2", f"{g}.W.J2"):
                check_item(s[key], None, status=MISSING, unit="1")
        check_item(s["D.Y"], Q(2), flags=(), unit="1")
        check_item(s["D.J1"], Q(1), flags=(), unit="1")
        check_item(s["D.J2"], Q(1), flags=(), unit="1")
        check_item(s["pop.Y"], Q(2), flags=(), unit="1")
        check_item(s["pop.J1"], Q(1, 2), flags=(), unit="1")
        check_item(s["pop.J2"], Q(1, 2), flags=(), unit="1")
        check_item(s["pop.K.J1"], 1, flags=(), unit="1")
        check_item(s["pop.zero.J1"], 0, flags=(), unit="1")
        check_item(s["pop.K.J2"], 1, flags=(), unit="1")
        check_item(s["pop.zero.J2"], 0, flags=(), unit="1")
        for key in ("pair.cov.Y", "D.W.Y", "pop.W.Y", "D.correction",
                    "pop.V", "pop.V_alt", "pair.cov.J1", "D.W.J1",
                    "pop.W.J1", "pair.cov.J2", "D.W.J2", "pop.W.J2"):
            check_item(s[key], None, status=MISSING, unit="1")
        if design == "C":
            check_item(s["pair.n"], 1, flags=(), unit="1")
            check_item(s["batch.units"], 1, flags=(), unit="1")
        else:
            assert "pair.n" not in s.items
            check_item(s["pair.n"], None, status=OUT, unit="1")
            check_item(s["batch.units"], 2, flags=(), unit="1")
        c = r4.compare(s)
        assert c["A.J1"].status == OK and c["pop.J1"].status == OK
        assert c["A.W.Y"].status == MISSING and c["pop.W.Y"].status == MISSING
        assert c["pop.V"].status == MISSING
        assert c["A.zero.J1"].status == OK and c["pop.zero.J2"].status == OK


def test_g7_selective_and_global_failure():
    p = make_plan(design="C", n=8, w=Q(1, 2), basis="L", source="src")
    rows = _f4_rows("C")
    b_key = next(x.key for x in rows if x.group == "B")
    s = r4.summarize(batch_for(p, rows, failures=(Failure(b_key, "B", "boom"),)))
    full_keys(s, p)
    check_item(s["A.Y"], Q(25, 16), flags=(), unit="1")
    assert s["A.J1"].status == OK and s["A.zero.J1"].status == OK
    check_item(s["B.desc.Y"], Q(33, 16), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s["B.desc.J1"], Q(3, 4), flags=("DESCRIPTIVE_ONLY",), unit="1")
    check_item(s["B.desc.J2"], Q(1, 2), flags=("DESCRIPTIVE_ONLY",), unit="1")
    for key in ("B.Y", "B.V", "B.W.Y", "B.J1", "B.J2", "B.K.J1", "B.zero.J1",
                "B.K.J2", "B.zero.J2", "D.Y", "pop.Y", "pair.cov.Y",
                "pair.n", "batch.units", "pop.K.J1", "pop.zero.J1"):
        check_item(s[key], None, status=MISSING, unit="1")
    c = r4.compare(s)
    assert c["A.Y"].status == OK and c["B.Y"].status == MISSING
    assert c["A.zero.J1"].status == OK
    assert c["B.zero.J1"].status == MISSING and c["B.zero.J2"].status == MISSING
    sglob = r4.summarize(batch_for(p, rows, failures=(Failure(b_key, None, "all"),)))
    full_keys(sglob, p)
    for g in ("A", "B"):
        assert sglob[f"{g}.desc.Y"].status == OK
        for f in ("Y", "V", "W.Y", "J1", "J2", "K.J1", "zero.J1", "K.J2", "zero.J2"):
            key = f"{g}.{f}"
            if key in sglob.items:
                check_item(sglob[key], None, status=MISSING, unit="1")
    for field in ("J1", "J2"):
        check_item(sglob[f"A.zero.{field}"], None, status=MISSING, unit="1")
        check_item(sglob[f"B.zero.{field}"], None, status=MISSING, unit="1")
    for key in ("D.Y", "pop.Y", "pair.cov.Y", "pair.n", "batch.units"):
        check_item(sglob[key], None, status=MISSING, unit="1")
    assert sglob.pairs is None


@pytest.mark.parametrize("design", [None, "unknown", "nominal"])
def test_g7_unknown_and_nominal_design_descriptive_only(design):
    p = make_plan(design=design, n=8, w=Q(1, 2), basis="L", source="src")
    rows = _f4_rows("S")
    s = r4.summarize(batch_for(p, rows))
    # unknown design summary combines _fixed and pop marginal keys; check fields directly
    for g in ("A", "B"):
        for f in ("Y", "J1", "J2"):
            assert s[f"{g}.desc.{f}"].status == OK
            assert s[f"{g}.desc.{f}"].flags == ("DESCRIPTIVE_ONLY",)
        assert s[f"{g}.K.J1"].status == OK
        assert s[f"{g}.K.J2"].status == OK
        assert "DESCRIPTIVE_ONLY" in s[f"{g}.K.J1"].flags
        assert "DESCRIPTIVE_ONLY" in s[f"{g}.K.J2"].flags
        for key in (f"{g}.Y", f"{g}.V", f"{g}.W.Y", f"{g}.J1", f"{g}.J2",
                    f"{g}.zero.J1", f"{g}.zero.J2"):
            check_item(s[key], None, status=MISSING, unit="1")
    assert s["pop.desc.Y"].status == OK
    assert s["pop.desc.Y"].flags == ("DESCRIPTIVE_ONLY",)
    assert s["pop.desc.J1"].status == OK and s["pop.desc.J2"].status == OK
    assert s["pop.K.J1"].status == OK and s["pop.K.J2"].status == OK
    assert "DESCRIPTIVE_ONLY" in s["pop.K.J1"].flags
    for key in ("pop.Y", "pop.W.Y", "D.Y", "pair.cov.Y", "pair.n",
                "batch.units", "pop.zero.J1", "pop.zero.J2"):
        check_item(s[key], None, status=MISSING, unit="1")
    assert s.pairs is None
    c = r4.compare(s)
    assert set(c) == compare_keys(p)
    for key, item in c.items():
        check_item(item, None, status=MISSING, unit="1")


def test_g7_dependence_shared_and_domain_checks():
    p0 = make_plan(design="I", n=3, condition="P0", basis="L")
    rows_p = [make_row(0, "P0", 0, 0), make_row(1, "P0", Q(1, 2), 0),
              make_row(2, "P0", 1, 0)]
    sp = r4.summarize(batch_for(p0, rows_p))
    assert_valid_summary(sp, p0, rows_p)
    for kw in ({"dependent": True}, {"shared": True}):
        pbad = replace(p0, **kw)
        s = r4.summarize(batch_for(pbad, rows_p))
        full_keys(s, pbad)
        check_item(s["P0.desc.Y"], Q(5, 12),
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
        for key in ("P0.Y", "P0.V", "P0.W.Y", "P0.Y2", "batch.units"):
            check_item(s[key], None, status=CONFLICT, unit="1")
        cp = r4.compare(s)
        assert cp["P0.Y"].status == CONFLICT
        assert cp["P0.continuous.error.Y"].status == CONFLICT
    ps = make_plan(design="S", n=8, w=Q(1, 2), basis="L", source="src")
    rows_s = _f4_rows("S")
    ss = r4.summarize(batch_for(ps, rows_s))
    assert_valid_summary(ss, ps, rows_s)
    sshare = r4.summarize(batch_for(replace(ps, shared=True), rows_s))
    full_keys(sshare, replace(ps, shared=True))
    for g in ("A", "B"):
        check_item(sshare[f"{g}.desc.Y"],
                   Q(25, 16) if g == "A" else Q(33, 16),
                   flags=("DESCRIPTIVE_ONLY",), unit="1")
        assert sshare[f"{g}.K.J1"].status == OK
        assert "DESCRIPTIVE_ONLY" in sshare[f"{g}.K.J1"].flags
    for key in ("A.Y", "B.Y", "D.Y", "pop.Y", "pair.cov.Y", "A.zero.J1",
                "B.zero.J1", "pop.zero.J1", "batch.units"):
        check_item(sshare[key], None, status=CONFLICT, unit="1")
    assert sshare.pairs is None
    cshare = r4.compare(sshare)
    for key in ("A.Y", "B.Y", "D.Y", "pop.Y", "A.zero.J1", "B.zero.J2"):
        assert cshare[key].status == CONFLICT


@pytest.mark.parametrize("design", ["M", "S", "C"])
def test_g7_illegal_and_unsupported_weights(design):
    if design == "M":
        p0 = make_plan(design="M", n=2, w=Q(1, 2), basis="L", source="src")
        rows = [make_row(0, "A", 0, 0), make_row(1, "B", 1, 1)]
    else:
        p0 = make_plan(design=design, n=8, w=Q(1, 2), basis="L", source="src")
        rows = _f4_rows(design)
    valid_map = expected_valid_compare(p0, rows) if design != "M" else None
    for w, expected in ((Q(3, 2), INVALID), (Q(-1, 5), INVALID),
                        (Q(3, 4), OUT)):
        pw = replace(p0, w=w)
        ref = r4.reference(pw)
        if design == "M":
            check_item(ref["pop.Y"], None, status=expected, unit="1")
        else:
            # fixed design: weight only affects the population target fields
            check_item(ref["pop.Y"], None, status=expected, unit="1")
            check_item(ref["A.Y"], Q(53, 150), flags=(), unit="1")
            check_item(ref["B.Y"], Q(31, 75), flags=(), unit="1")
            check_item(ref["D.Y"], Q(3, 50), flags=(), unit="1")
            assert ref["pop.miss.J1"].status == OK
        sw = r4.summarize(batch_for(pw, rows))
        full_keys(sw, pw)
        if design == "M":
            for g in ("A", "B"):
                assert sw[f"{g}.desc.Y"].status == OK
                assert sw[f"{g}.K.J1"].status == OK
                assert sw[f"{g}.K.J2"].status == OK
            check_item(sw["pop.Y"], None, status=expected, unit="1")
            check_item(sw["pop.K.J1"], 1,
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            check_item(sw["pop.K.J2"], 1,
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            check_item(sw["pop.zero.J1"], None, status=expected, unit="1")
            check_item(sw["pop.zero.J2"], None, status=expected, unit="1")
            check_item(sw["pop.desc.Y"], Q(3, 2),
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            assert sw["pop.W.Y"].status == expected
            assert sw["pop.V"].status == expected
        else:
            for g in ("A", "B"):
                check_item(sw[f"{g}.desc.Y"],
                           Q(25, 16) if g == "A" else Q(33, 16),
                           status=OK, flags=("DESCRIPTIVE_ONLY",), unit="1")
                assert sw[f"{g}.K.J1"].status == OK
                assert sw[f"{g}.K.J2"].status == OK
                assert sw[f"{g}.zero.J1"].status == OK
                assert sw[f"{g}.zero.J2"].status == OK
                for key in (f"{g}.Y", f"{g}.V", f"{g}.W.Y", f"{g}.J1",
                            f"{g}.J2"):
                    assert sw[key].status == OK, (design, key, sw[key])
            check_item(sw["pop.desc.Y"], Q(29, 16),
                       flags=("DESCRIPTIVE_ONLY",), unit="1")
            assert sw["pop.desc.J1"].status == OK
            assert sw["pop.desc.J2"].status == OK
            for key in ("pop.Y", "pop.V", "pop.W.Y", "pop.J1", "pop.J2",
                        "pop.W.J1", "pop.W.J2", "pop.V_alt"):
                check_item(sw[key], None, status=expected, unit="1")
            for key in ("D.Y", "D.J1", "D.J2", "D.W.Y", "D.W.J1",
                        "D.W.J2", "pair.cov.Y", "pair.cov.J1",
                        "pair.cov.J2", "D.correction", "batch.units"):
                assert sw[key].status == OK, (design, key, sw[key])
            for field in ("J1", "J2"):
                assert sw[f"pop.K.{field}"].status == OK
                assert sw[f"pop.zero.{field}"].status == OK
            if design == "C":
                check_item(sw["pair.n"], 4, flags=(), unit="1")
            else:
                assert "pair.n" not in sw.items
                check_item(sw["pair.n"], None, status=OUT, unit="1")
        cw = r4.compare(sw)
        if design == "M":
            bad_map = uniform_compare_expected(pw, expected)
        else:
            bad_map = dict(valid_map)
            for key in list(bad_map):
                if key.startswith("pop.") and not key.startswith("pop.zero."):
                    bad_map[key] = (expected, None, (), "1")
        assert_compare_expected(cw, bad_map)
        assert cw["pop.Y"].status == expected
        if design != "M":
            assert cw["A.Y"].status == OK and cw["D.Y"].status == OK
            assert cw["pop.zero.J1"].status == OK
            assert cw["pop.zero.J1"].value == 0
        sw1 = r4.summarize(batch_for(pw, rows, r=1))
        cw1 = r4.compare(sw1)
        assert_compare_expected(cw1, bad_map)
        rm = r4.repeat(pw, {0: cw, 1: cw1}, planned=2)
        check_repeat_series(rm, pw, {0: cw, 1: cw1}, 2,
                            {0: bad_map, 1: bad_map})
        _assert_repeat_unavailable(rm, "pop.Y", planned=2)
        if design == "M":
            for key in compare_keys(pw):
                assert rm.available[key] == 0, (design, key, rm.available[key])
        else:
            assert rm.available["A.Y"] == 2
            assert rm.available["D.Y"] == 2
            assert rm.available["pop.Y"] == 0


def test_row_level_event_assertions_all_fixtures():
    # F4 row-by-row Y and both strict events
    f4 = [((Q(0), Q(0)), Q(0), (0, 0), Q(0), (0, 0)),
          ((Q(1, 2), Q(1)), Q(9, 4), (1, 0), Q(9, 4), (1, 0)),
          ((Q(1), Q(49, 50)), Q(1), (0, 0), Q(3), (1, 1)),
          ((Q(1), Q(1)), Q(3), (1, 1), Q(3), (1, 1))]
    for (x, z), ya, eva, yb, evb in f4:
        assert resp("A", x, z) == ya and ev(ya) == eva
        assert resp("B", x, z) == yb and ev(yb) == evb
        assert sample.response("A", x, z) == ya
        assert sample.response("B", x, z) == yb
        assert sample.events(ya) == eva
        assert sample.events(yb) == evb
    # c/d grid-exclusion fixture rows, including high/mid grid points
    a = Q(1, 200)
    high, mid, three = 199 * a, 197 * a, 3 * a
    cases = [
        ("A", a, a, a * a, (0, 0)),
        ("B", three, a, 9 * a * a, (0, 0)),
        ("A", high, high, high * high + 2, (1, 1)),
        ("B", high, high, high * high + 2, (1, 1)),
        ("B", mid, high, mid * mid + 2, (1, 1)),
        ("B", a, a, a * a, (0, 0)),
    ]
    for g, x, z, exp_y, exp_ev in cases:
        y = resp(g, x, z)
        assert y == exp_y
        assert ev(y) == exp_ev
        assert sample.response(g, x, z) == exp_y
        assert sample.events(y) == exp_ev
    # c first pair B=(3a,a) and second pair low; d1/d2 variants row-by-row
    for kind, expected_rows in (
        ("c", [("A", a, a, a * a, (0, 0)),
               ("B", three, a, 9 * a * a, (0, 0)),
               ("A", a, a, a * a, (0, 0)),
               ("B", a, a, a * a, (0, 0))]),
        ("d1", [("A", a, a, a * a, (0, 0)),
                ("B", three, a, 9 * a * a, (0, 0)),
                ("A", high, high, high * high + 2, (1, 1)),
                ("B", high, high, high * high + 2, (1, 1))]),
        ("d2", [("A", high, high, high * high + 2, (1, 1)),
                ("B", mid, high, mid * mid + 2, (1, 1)),
                ("A", high, high, high * high + 2, (1, 1)),
                ("B", high, high, high * high + 2, (1, 1))]),
    ):
        rows = _c_variant_rows(kind)
        assert len(rows) == len(expected_rows)
        for row, (g, x, z, exp_y, exp_ev) in zip(rows, expected_rows):
            assert row.group == g and row.x == x and row.z == z
            assert resp(row.group, row.x, row.z) == exp_y
            assert ev(resp(row.group, row.x, row.z)) == exp_ev
            assert sample.response(row.group, row.x, row.z) == exp_y
            assert sample.events(exp_y) == exp_ev
            assert row.y == exp_y
            assert ev(row.y) == exp_ev
    # d2_bad row contradiction: B first row supplied Y contradicts its coords
    bad = _c_variant_rows("d2_bad")
    assert bad[1].y == Q(1)
    assert bad[1].y != resp("B", bad[1].x, bad[1].z)
    assert sample.response("B", bad[1].x, bad[1].z) != bad[1].y
    assert ev(resp("B", bad[1].x, bad[1].z)) == (1, 1)
    assert sample.events(resp("B", bad[1].x, bad[1].z)) == (1, 1)
    # duplicate-key F4 rows retain each row's own Y and events
    for dup in ("A", "B"):
        for row in _f4_c_dup_rows(dup):
            assert row.y == resp(row.group, row.x, row.z)
            assert row.y == sample.response(row.group, row.x, row.z)
            assert ev(row.y) == ev(resp(row.group, row.x, row.z))
            assert sample.events(row.y) == ev(row.y)


def test_g7_non_simulation_target_negative_budget_and_odd_quota():
    p0 = make_plan(design="I", n=3, condition="P0", basis="L")
    rows_p = [make_row(0, "P0", 0, 0), make_row(1, "P0", Q(1, 2), 0),
              make_row(2, "P0", 1, 0)]
    pt = replace(p0, target="experiment")
    reft = r4.reference(pt)
    check_item(reft["batch.units"], None, status=OUT, unit="1",
               target="experiment")
    st = r4.summarize(batch_for(pt, rows_p))
    full_keys(st, pt)
    for key, item in st.items.items():
        check_item(item, None, status=OUT, unit="1", target="experiment")
    # No generate call is made for any additional random plan under the
    # execution brief; non-simulation semantics are checked via reference and
    # summary/key-set behavior above.
    # negative budget
    pneg = make_plan(design="I", n=-1, condition="P0", basis="L")
    check_item(r4.reference(pneg)["batch.units"], None, status=INVALID, unit="1")
    sn = r4.summarize(batch_for(pneg, [make_row(0, "P0", 0, 0)]))
    full_keys(sn, pneg)
    for key, item in sn.items.items():
        check_item(item, None, status=INVALID, unit="1")
    # odd S/C quota
    for design in ("S", "C"):
        podd = make_plan(design=design, n=3, w=Q(1, 2), basis="L", source="src")
        check_item(r4.reference(podd)["batch.units"], None,
                   status=INVALID, unit="1")
        rows = _f4_rows("S")[:2]
        so = r4.summarize(batch_for(podd, rows))
        full_keys(so, podd)
        for key, item in so.items.items():
            check_item(item, None, status=INVALID, unit="1")
