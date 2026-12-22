"""Independent verification tests for UQ-SAMPLE-01-r3-dev01.

Expected values were derived from research/briefs/UQ-SAMPLE-01-r3-verification-dev01.md
and UQ-SAMPLE-01-r2-verification-dev01.md and saved before reading the
implementation (with a disclosed pre-run mathematical erratum in the reference).
All checks are exact integer/Fraction assertions on public synthetic fixtures.
No implementation arithmetic helper is used as an oracle; no tolerance, no random
pass threshold, no formal experiment/example driver is invoked.
"""

from collections import Counter
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import comb
from pathlib import Path
import json
import random
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sciuq import sample_r3 as u

TAIL = {"A": F(1, 100), "B": F(1, 25)}
WEIGHTS = (F(1, 2), F(9, 10))
FIELDS = ("Y", "J1", "J2")
TGROUPS = ("A", "B")
UNITS = ("P0", "P1", "A", "B")
DESC = ("DESCRIPTIVE_ONLY",)
INVALID, OUT, CONFLICT, MISSING, OK = (
    "INVALID_DOMAIN", "OUT_OF_SCOPE", "INCOMPATIBLE", "MISSING_EVIDENCE", "OK"
)
F4 = ((F(0), F(0)), (F(1, 2), F(1)), (F(1), F(49, 50)), (F(1), F(1)))
P3 = ((F(0), F(0)), (F(1, 2), F(0)), (F(1), F(0)))


# ---------------------------------------------------------------------------
# Independent exact reference arithmetic (from definitions in the briefs)


def resp(group, x, z):
    if group == "P0":
        return x * x
    if group == "P1":
        return x * x + x * z
    return x * x + 2 * int(abs(z) > 1 - TAIL[group])


def ev(y, field):
    return int(2 * y > 3) if field == "J1" else int(4 * y > 9)


def avg(xs):
    return sum(xs, F(0)) / len(xs)


def svar(xs):
    assert len(xs) >= 2
    m = avg(xs)
    return sum((x - m) ** 2 for x in xs) / (len(xs) - 1)


def scov(xs, ys):
    assert len(xs) == len(ys) >= 2
    mx, my = avg(xs), avg(ys)
    return sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / (len(xs) - 1)


@lru_cache(maxsize=None)
def grid_g(m):
    return tuple(
        F(sum((2 * l + 1) ** (2 * k) for l in range(m)), m * (2 * m) ** (2 * k))
        for k in range(1, 5)
    )


def ex_cont(n):
    if n == 0:
        return F(1)
    return F(1, n + 1) if n % 2 == 0 else F(0)


def ex_grid(n, m):
    if n == 0:
        return F(1)
    if n % 2:
        return F(0)
    return grid_g(m)[n // 2 - 1]


def tail_grid(m, q):
    return F(
        sum(1 for l in range(m) if F(2 * l + 1, 2 * m) > 1 - q), m
    )


def half_grid(m):
    return F(
        sum(1 for l in range(m) if F(2 * l + 1, 2 * m) > F(1, 2)), m
    )


def stats(group, m):
    if group in ("P0", "P1"):
        if m is None:
            raw = {k: F(1, 2 * k + 1) for k in range(1, 5)}
            if group == "P1":
                raw = {
                    k: sum(
                        comb(k, j) * ex_cont(2 * k - j) * ex_cont(j)
                        for j in range(k + 1)
                    )
                    for k in range(1, 5)
                }
        else:
            if group == "P0":
                raw = {k: ex_grid(2 * k, m) for k in range(1, 5)}
            else:
                raw = {
                    k: sum(
                        comb(k, j) * ex_grid(2 * k - j, m) * ex_grid(j, m)
                        for j in range(k + 1)
                    )
                    for k in range(1, 5)
                }
        p1 = p2 = None
    else:
        q = TAIL[group]
        if m is None:
            p = q
            half = F(1, 2)
            ex = ex_cont
        else:
            p = tail_grid(m, q)
            half = half_grid(m)
            ex = lambda n: ex_grid(n, m)
        p1, p2 = p, p * half
        raw = {}
        for k in range(1, 5):
            val = ex(2 * k)
            for j in range(1, k + 1):
                val += comb(k, j) * (2 ** j) * p * ex(2 * (k - j))
            raw[k] = val
    mu = raw[1]
    e2 = raw[2]
    var = e2 - mu * mu
    m4 = raw[4] - 4 * raw[1] * raw[3] + 6 * raw[1] ** 2 * raw[2] - 3 * raw[1] ** 4
    return dict(raw=raw, mu=mu, var=var, m4=m4, J1=p1, J2=p2)


def var_x2(m):
    if m is None:
        return F(4, 45)
    return grid_g(m)[1] - grid_g(m)[0] ** 2


def mix_stats(m, w):
    sa, sb = stats("A", m), stats("B", m)
    raw = {k: w * sa["raw"][k] + (1 - w) * sb["raw"][k] for k in range(1, 5)}
    mu = raw[1]
    var = raw[2] - mu * mu
    m4 = raw[4] - 4 * raw[1] * raw[3] + 6 * raw[1] ** 2 * raw[2] - 3 * raw[1] ** 4
    return dict(
        raw=raw, mu=mu, var=var, m4=m4,
        J1=w * sa["J1"] + (1 - w) * sb["J1"],
        J2=w * sa["J2"] + (1 - w) * sb["J2"],
        A=sa, B=sb,
    )


def scopes_for(design, cond):
    if design in ("S", "C"):
        return ("A", "B", "pop", "D")
    if design == "M":
        return ("pop",)
    return (cond,)


def expected_reference(design, cond, w, m, n):
    fixed = design in ("S", "C")
    size = n // 2 if fixed else n
    fields = ("Y",) if cond in ("P0", "P1") else FIELDS
    out = {}

    def put(key, value, flags=(), status=OK, reason="", unit="1"):
        if status != OK:
            value, flags = None, ()
            if not reason:
                reason = "blocked"
        out[key] = dict(status=status, value=value, flags=tuple(flags), reason=reason, unit=unit)

    put("batch.units", size if design == "C" else n)

    st = {}
    if design == "I":
        st[cond] = stats(cond, m)
        st["pop"] = None
    elif design == "M":
        st["pop"] = mix_stats(m, w)
    else:
        st["A"] = stats("A", m)
        st["B"] = stats("B", m)
        st["pop"] = mix_stats(m, w)

    def add_scope(g, is_pop):
        s = st[g]
        for f in fields:
            put(g + "." + f, s["mu"] if f == "Y" else s[f])
        put(g + ".V", s["var"])
        put(g + ".m4", s["m4"])
        if fixed and is_pop:
            put(g + ".W.V", None, status=OUT, reason="fixed-design W(V) not specified")
            return
        put(g + ".W.V", (s["m4"] - F(size - 3, size - 1) * s["var"] ** 2) / size)
        for f in fields:
            u0 = s["mu"] if f == "Y" else s[f]
            varf = s["var"] if f == "Y" else u0 * (1 - u0)
            put(g + ".W." + f, varf / size)
            if f != "Y":
                put(g + ".miss." + f, (1 - u0) ** size)

    if not fixed:
        add_scope(cond if design == "I" else "pop", design == "M")
    else:
        add_scope("A", False)
        add_scope("B", False)
        add_scope("pop", True)
        sa, sb = st["A"], st["B"]
        for f in fields:
            if f == "Y":
                a, b = sa["mu"], sb["mu"]
                va, vb = sa["var"], sb["var"]
                cov = 0 if design == "S" else var_x2(m) + 4 * sa["J1"] * (1 - sb["J1"])
            else:
                a, b = sa[f], sb[f]
                va, vb = a * (1 - a), b * (1 - b)
                cov = 0 if design == "S" else a * (1 - b)
            # reference() carries no DESIGN_ZERO flag; only summarize() does for S
            put("pair.cov." + f, cov)
            put("D." + f, b - a)
            put("D.W." + f, (va + vb - 2 * cov) / size)
            put("pop.W." + f, (w * w * va + (1 - w) ** 2 * vb + 2 * w * (1 - w) * cov) / size)
            if f != "Y":
                put(
                    "pop.miss." + f,
                    ((1 - b) if design == "C" else (1 - a) * (1 - b)) ** size,
                )
    return out


def expected_decomposition(design, cond, w, m, n):
    cont = expected_reference(design, cond, w, None, n)
    grid = expected_reference(design, cond, w, m, n)
    fields = ("Y",) if cond in ("P0", "P1") else FIELDS
    out = {}
    for g in scopes_for(design, cond):
        for f in (fields + (("V",) if g != "D" else ())):
            key = g + "." + f
            c, gg = cont[key], grid[key]
            bias = gg["value"] - c["value"]
            out[g + ".grid_bias." + f] = dict(
                status=OK, value=bias, flags=(), reason="", unit="1"
            )
            wk = g + ".W.V" if f == "V" else g + ".W." + f
            wi = grid[wk]
            mkey = g + ".mse_cont." + f
            if wi["status"] == OK:
                out[mkey] = dict(
                    status=OK, value=wi["value"] + bias * bias, flags=(), reason="", unit="1"
                )
            else:
                out[mkey] = dict(
                    status=wi["status"], value=None, flags=(), reason=wi["reason"], unit="1"
                )
    return out


def mk_plan(design, n, cond=None, w=None, m=None, basis="synthetic", source="stipulated", **kw):
    if design == "I":
        return u.Plan("I", n, cond, m=m, basis=basis, **kw)
    return u.Plan(design, n, w=w, m=m, basis=basis, source=source if w is not None else None, **kw)


def mk_row(key, g, x, z, pair=None):
    return u.Row(key, g, x, z, resp(g, x, z), pair)


def batch_from_coords(plan, coords_by_group, pairs=False, r=0, seed=None):
    rows = []
    for g in plan.groups:
        for j, (x, z) in enumerate(coords_by_group[g] if isinstance(coords_by_group, dict) else coords_by_group):
            rows.append(u.Row(len(rows), g, x, z, resp(g, x, z), j if pairs else None))
    return u.Batch(plan, tuple(rows), r=r, seed=seed)


def assert_ok(item, value, flags=(), unit="1", target="simulation"):
    assert item.status == OK and item.reason == "", item
    assert item.version == u.VERSION and item.target == target and item.unit == unit, item
    assert type(item.value) in (int, F), item
    assert item.value == value, (item, value)
    assert item.flags == tuple(flags), (item, flags)


def assert_absent(item, status, target="simulation"):
    assert item.status == status, item
    assert item.value is None and item.reason, item
    assert item.flags == (), item
    assert item.version == u.VERSION and item.target == target, item


# ---------------------------------------------------------------------------
# Group 1: continuous moments and precision


def test_group_1_continuous_moments_and_precision():
    plans = [
        ("I", c, None) for c in UNITS
    ] + [("M", None, w) for w in WEIGHTS]
    for design, cond, w in plans:
        label = cond or "pop"
        exp = stats(cond, None) if design == "I" else mix_stats(None, w)
        for n in (2, 100, 400):
            p = mk_plan(design, n, cond, w=w)
            ref = u.reference(p)
            assert_ok(ref["batch.units"], n)
            assert_ok(ref[label + ".Y"], exp["mu"])
            assert_ok(ref[label + ".V"], exp["var"])
            assert_ok(ref[label + ".m4"], exp["m4"])
            assert_ok(ref[label + ".W.Y"], exp["var"] / n)
            wv = (exp["m4"] - F(n - 3, n - 1) * exp["var"] ** 2) / n
            assert_ok(ref[label + ".W.V"], wv)
            if label != "P0" and label != "P1" or design == "M":
                for f in ("J1", "J2"):
                    u0 = exp[f]
                    assert_ok(ref[label + "." + f], u0)
                    assert_ok(ref[label + ".W." + f], u0 * (1 - u0) / n)
                    assert_ok(ref[label + ".miss." + f], (1 - u0) ** n)
            else:
                assert label + ".J1" not in ref and label + ".J2" not in ref
            if n == 2:
                # direct difference-square derivation: S^2=(Y1-Y2)^2/2,
                # E[(Y1-Y2)^2]=2*var, E[(Y1-Y2)^4]=2*m4+6*var^2
                direct_wv = F(1, 4) * (2 * exp["m4"] + 6 * exp["var"] ** 2 - 4 * exp["var"] ** 2)
                assert direct_wv == (exp["m4"] + exp["var"] ** 2) / 2 == wv
                assert exp["var"] / 2 == ref[label + ".W.Y"].value
    # explicit anchors
    assert stats("P0", None)["m4"] == F(16, 945)
    assert stats("P1", None)["m4"] == F(709, 4725)
    assert u.reference(mk_plan("I", 2, "P0"))["P0.W.V"].value == F(176, 14175)
    assert u.reference(mk_plan("I", 100, "P0"))["P0.W.V"].value == F(3224, 35083125)
    assert u.reference(mk_plan("I", 2, "A"))["A.W.J2"].value == F(1, 200) * F(199, 200) / 2


# ---------------------------------------------------------------------------
# Group 2: exact arithmetic and P0 m=2 ordered batches


def test_group_2_exact_arithmetic_and_p0_enumeration():
    p = mk_plan("I", 3, "P0")
    rows = tuple(mk_row(i, "P0", x, z) for i, (x, z) in enumerate(P3))
    b = u.Batch(p, rows)
    s = u.summarize(b)
    assert_ok(s["P0.Y"], F(5, 12))
    assert_ok(s["P0.V"], F(13, 48))
    assert_ok(s["P0.W.Y"], F(13, 144))
    assert_ok(s["P0.desc.Y"], F(5, 12), DESC)
    sr = u.summarize(replace(b, rows=rows[::-1]))
    assert sr.items == s.items
    for k, item in s.items.items():
        assert type(item.value) in (int, F) or item.value is None
    # constant values with distinct keys; single-row point estimate retained
    cb = u.Batch(mk_plan("I", 2, "P0"), (mk_row(0, "P0", F(1, 2), F(0)),
                                         mk_row(1, "P0", F(1, 2), F(0))))
    cs = u.summarize(cb)
    assert_ok(cs["P0.Y"], F(1, 4))
    assert_ok(cs["P0.V"], 0)
    assert_ok(cs["P0.W.Y"], 0)
    one = u.summarize(u.Batch(mk_plan("I", 1, "P0"), (mk_row(0, "P0", F(1, 2), F(0)),)))
    assert_ok(one["P0.Y"], F(1, 4))
    assert_absent(one["P0.V"], MISSING)
    assert_absent(one["P0.W.Y"], MISSING)
    assert_ok(one["P0.desc.Y"], F(1, 4), DESC)

    # single full-grid batch (all 16 ordered (X,Z) m=2 points)
    vals = [F(2 * l + 1, 4) for l in range(2)]
    inputs = [(sx * v, sz * v2) for sx in (-1, 1) for v in vals
              for sz in (-1, 1) for v2 in vals]
    assert len(inputs) == 16
    fp = mk_plan("I", 16, "P0", m=2)
    full = u.Batch(fp, tuple(mk_row(i, "P0", x, z) for i, (x, z) in enumerate(inputs)))
    fs = u.summarize(full)
    assert_ok(fs["P0.Y"], F(5, 16))
    assert_ok(fs["P0.V"], F(1, 15))       # n=16 finite-sample variance
    assert_ok(fs["P0.W.Y"], F(1, 240))
    assert_ok(fs["P0.desc.Y"], F(5, 16), DESC)

    # reference m=2 P0 moments
    rp = mk_plan("I", 2, "P0", m=2)
    ref = u.reference(rp)
    assert_ok(ref["P0.Y"], F(5, 16))
    assert_ok(ref["P0.V"], F(1, 16))
    assert_ok(ref["P0.m4"], F(1, 256))
    assert_ok(ref["P0.W.Y"], F(1, 32))
    assert_ok(ref["P0.W.V"], F(1, 256))

    # all ordered with-replacement double-row batches (keys distinct, incl. diagonal)
    means, variances, wvars, sq2 = Counter(), Counter(), Counter(), []
    for (x1, z1), (x2, z2) in product(inputs, repeat=2):
        p2 = mk_plan("I", 2, "P0", m=2)
        rb = u.Batch(p2, (mk_row(0, "P0", x1, z1), mk_row(1, "P0", x2, z2)))
        ss = u.summarize(rb)
        y1, y2 = x1 * x1, x2 * x2
        mval = (y1 + y2) / 2
        sval = (y1 - y2) ** 2 / 2
        wval = (y1 - y2) ** 2 / 4
        assert_ok(ss["P0.Y"], mval)
        assert_ok(ss["P0.V"], sval)
        assert_ok(ss["P0.W.Y"], wval)
        means[mval] += 1
        variances[sval] += 1
        wvars[wval] += 1
        sq2.append((mval - F(5, 16)) ** 2)
    assert len(sq2) == 256 and sum(means.values()) == 256
    assert means == Counter({F(1, 16): 64, F(5, 16): 128, F(9, 16): 64})
    assert variances == Counter({F(0): 128, F(1, 8): 128})
    assert wvars == Counter({F(0): 128, F(1, 16): 128})
    assert avg(list(means.elements())) == F(5, 16)
    assert avg(list(variances.elements())) == F(1, 16)
    assert avg([v for v in variances.elements()]) == F(1, 16)
    assert avg(sq2) == F(1, 32)  # E[(barY-mu)^2] = sigma^2/n
    assert avg([(v - F(1, 16)) ** 2 for v in variances.elements()]) == F(1, 256)

    # M N=100 constructed separately with 9/10 and 18/20; exact equality
    data = []
    for i in range(100):
        g = "A" if i % 2 == 0 else "B"
        x, z = (F(0), F(0)) if g == "A" else (F(1), F(1))
        data.append(mk_row(i, g, x, z))
    p9 = mk_plan("M", 100, w=F(9, 10))
    p18 = mk_plan("M", 100, w=F(18, 20))
    b9, b18 = u.Batch(p9, tuple(data)), u.Batch(p18, tuple(data))
    s9, s18 = u.summarize(b9), u.summarize(b18)
    assert s9.items == s18.items
    assert u.reference(p9) == u.reference(p18)
    assert u.targets(p9) == u.targets(p18)
    assert u.compare(s9) == u.compare(s18)
    assert_ok(s9["pop.Y"], F(3, 2))
    assert type(s9["pop.Y"].value) is F

    # excluded numeric types on row/plan fields and Decimal objects
    cplan = mk_plan("C", 4, w=F(1, 2), m=100)
    cbase = batch_from_coords(cplan, {"A": [(F(1, 200), F(1, 200))] * 2,
                                      "B": [(F(1, 200), F(1, 200))] * 2}, pairs=True)
    for bad in (0.0, 0.9, True, False, "0", Decimal("0.9")):
        for field in ("key", "x", "z", "y", "pair"):
            rr = list(cbase.rows)
            rr[0] = replace(rr[0], **{field: bad})
            h = u.compare(u.summarize(replace(cbase, rows=tuple(rr))))
            assert_absent(h["pop.Y"], INVALID)
            assert_absent(h["D.Y"], INVALID)
        for field in ("r", "seed"):
            ss = u.summarize(replace(cbase, **{field: bad}))
            assert_absent(ss["batch.units"], INVALID)
            assert_absent(ss["pop.Y"], INVALID)
    for field in ("n", "m", "w"):
        pp = replace(p9, **{field: Decimal("0.9")})
        assert_absent(u.reference(pp)["pop.Y"], INVALID)
        assert_absent(u.summarize(replace(b9, plan=pp))["pop.Y"], INVALID)
        pp2 = replace(p9, **{field: 0.9})
        assert_absent(u.reference(pp2)["pop.Y"], INVALID)
        assert_absent(u.summarize(replace(b9, plan=pp2))["pop.Y"], INVALID)
    assert_absent(u.generate(mk_plan("I", 2, "A", m=32), Decimal("0.9")), INVALID)
    assert_absent(u.generate(mk_plan("I", 2, "A", m=32), 1.0), INVALID)


# ---------------------------------------------------------------------------
# Group 3: strict events, tail band, zero diagnostics, repeat


def test_group_3_strict_events_and_zero_diagnostics():
    for g in ("A", "B"):
        q = TAIL[g]
        coords = ((F(0), F(0)), (F(1), 1 - q), (F(1, 2), F(1)), (F(1), F(1)))
        p = mk_plan("I", 4, g)
        b = batch_from_coords(p, coords)
        exp_y = [F(0), F(1), F(9, 4), F(3)]
        exp_ev = [(0, 0), (0, 0), (1, 0), (1, 1)]
        for r, y, e in zip(b.rows, exp_y, exp_ev, strict=True):
            assert r.y == y and (ev(r.y, "J1"), ev(r.y, "J2")) == e
        s = u.summarize(b)
        assert_ok(s[g + ".K.J1"], 2)
        assert_ok(s[g + ".K.J2"], 1)
        assert_ok(s[g + ".J1"], F(1, 2))
        assert_ok(s[g + ".J2"], F(1, 4))
        assert_ok(s[g + ".s2.J1"], F(1, 3))
        assert_ok(s[g + ".s2.J2"], F(1, 4))
        assert_ok(s[g + ".W.J1"], F(1, 12))
        assert_ok(s[g + ".W.J2"], F(1, 16))
        # first two rows alone form a batch with its own N=2 plan
        no = batch_from_coords(mk_plan("I", 2, g), coords[:2])
        sn = u.summarize(no)
        hn = u.compare(sn)
        for f in ("J1", "J2"):
            assert_ok(sn[g + ".K." + f], 0, ("NO_HITS",))
            assert_ok(sn[g + ".zero." + f], 1, ("NO_HITS",))
            assert_ok(hn[g + ".zero." + f], 1, ("NO_HITS", "SAMPLING_ZERO"))
            assert_ok(sn[g + "." + f], 0)
        allh = u.Batch(mk_plan("I", 2, g), (
            mk_row(0, g, F(1), F(1)), mk_row(1, g, F(1), F(1))))
        sh = u.summarize(allh)
        for f in ("J1", "J2"):
            assert_ok(sh[g + ".K." + f], 2, ("ALL_HITS",))
            assert_ok(sh[g + ".zero." + f], 0, ("ALL_HITS",))
            assert_ok(u.compare(sh)[g + ".zero." + f], 0, ("ALL_HITS",))

    # r3 increment 3: I-A N=2 m=100/32, two rows, two batch ids
    for m in (100, 32):
        a = F(1, 2 * m)
        p = mk_plan("I", 2, "A", m=m)
        rows = (mk_row(0, "A", a, a), mk_row(1, "A", -a, -a))
        assert rows[0].y == rows[1].y == a * a
        hs = {}
        for r in (0, 1):
            b = u.Batch(p, rows, r=r)
            s = u.summarize(b)
            assert_ok(s["A.Y"], a * a)
            assert_ok(s["A.V"], 0)
            assert_ok(s["A.W.Y"], 0)
            for f in ("J1", "J2"):
                assert_ok(s["A.K." + f], 0, ("NO_HITS",))
                assert_ok(s["A.zero." + f], 1, ("NO_HITS",))
                assert_ok(s["A." + f], 0)
            h = u.compare(s)
            hs[r] = h
            reason = "SAMPLING_ZERO" if m == 100 else "GRID_EXCLUSION"
            for f in ("J1", "J2"):
                assert_ok(h["A.zero." + f], 1, ("NO_HITS", reason))
        ref = u.reference(p)
        cont = u.reference(replace(p, m=None))
        assert_ok(ref["A.J1"], F(1, 100) if m == 100 else 0)
        assert_ok(ref["A.J2"], F(1, 200) if m == 100 else 0)
        assert_ok(cont["A.J1"], F(1, 100))
        assert_ok(cont["A.J2"], F(1, 200))
        for f, pcont in (("J1", F(1, 100)), ("J2", F(1, 200))):
            assert_ok(cont["A.miss." + f], (1 - pcont) ** 2)
            if m == 100:
                assert_ok(ref["A.miss." + f], (1 - pcont) ** 2)
            else:
                assert_ok(ref["A.miss." + f], 1)
        rep = u.repeat(p, hs, 2)
        assert (rep.completed, rep.failed, rep.unexecuted, rep.planned) == (2, 0, 0, 2)
        assert rep.available["A.zero.J1"] == rep.available["A.zero.J2"] == 2
        assert_ok(rep.items["A.mean.zero.J1"], 1)
        assert_ok(rep.items["A.mean.zero.J2"], 1)
        assert_ok(rep.items["A.mcse2.zero.J1"], 0)
        assert_ok(rep.items["A.mcse2.zero.J2"], 0)
        assert_ok(rep.items["A.mean.continuous.error.J1"], -F(1, 100))
        assert_ok(rep.items["A.mean.continuous.error.J2"], -F(1, 200))
        assert_ok(rep.items["A.mean.grid.error.J1"], -F(1, 100) if m == 100 else 0)
        assert_ok(rep.items["A.mean.grid.error.J2"], -F(1, 200) if m == 100 else 0)
    # support and law-evidence zero diagnostics
    assert u.t_support_diagnostic() == "IMPOSSIBLE_EVENT"
    assert u.zero_reason() == "UNRESOLVED"
    assert u.zero_reason(miss=None, continuous_miss=None) == "UNRESOLVED"
    assert u.zero_reason(miss=1, continuous_miss=1) == "UNRESOLVED"
    assert u.zero_reason(miss=1, continuous_miss=F(1, 2)) == "GRID_EXCLUSION"
    assert u.zero_reason(miss=F(99, 100), continuous_miss=F(99, 100)) == "SAMPLING_ZERO"
    assert u.zero_reason(empty_support=True) == "IMPOSSIBLE_EVENT"
    with pytest.raises(ValueError):
        u.zero_reason(miss=0)
    for bad in (F(11, 10), -1, F(-1, 2)):
        with pytest.raises(ValueError):
            u.zero_reason(miss=bad)
    # missing support evidence blocks zero control interpretation
    p_none = mk_plan("I", 2, "A", m=100, support_ok=None)
    sn = u.summarize(u.Batch(p_none, (mk_row(0, "A", F(1, 200), F(1, 200)),
                                      mk_row(1, "A", F(1, 200), F(1, 200)))))
    hn = u.compare(sn)
    assert_absent(hn["A.zero.J1"], MISSING)


# ---------------------------------------------------------------------------
# Group 4: same-budget continuous T designs


def test_group_4_same_budget_designs():
    for design in ("M", "S", "C"):
        for w in WEIGHTS:
            p = mk_plan(design, 100, w=w)
            ref = u.reference(p)
            assert_ok(ref["batch.units"], 50 if design == "C" else 100)
            exp = mix_stats(None, w)
            assert_ok(ref["pop.Y"], exp["mu"])
            assert_ok(ref["pop.V"], exp["var"])
            assert_ok(ref["pop.J1"], exp["J1"])
            assert_ok(ref["pop.J2"], exp["J2"])
            if design == "M":
                for f in FIELDS:
                    u0 = exp["mu"] if f == "Y" else exp[f]
                    varf = exp["var"] if f == "Y" else u0 * (1 - u0)
                    assert_ok(ref["pop.W." + f], varf / 100)
                    if f != "Y":
                        assert_ok(ref["pop.miss." + f], (1 - u0) ** 100)
                assert_ok(ref["pop.W.V"], (exp["m4"] - F(97, 99) * exp["var"] ** 2) / 100)
                assert "D.Y" not in ref
                s = u.summarize(u.Batch(p, tuple(
                    mk_row(i, "A" if i < 50 else "B",
                           F(0), F(0)) for i in range(100))))
                assert_absent(s["D.Y"], OUT)
            else:
                assert_ok(ref["batch.units"], 50 if design == "C" else 100)
                sa, sb = exp["A"], exp["B"]
                for g, sg in (("A", sa), ("B", sb)):
                    assert_ok(ref[g + ".Y"], sg["mu"])
                    assert_ok(ref[g + ".V"], sg["var"])
                    assert_ok(ref[g + ".W.Y"], sg["var"] / 50)
                    for f in ("J1", "J2"):
                        assert_ok(ref[g + "." + f], sg[f])
                        assert_ok(ref[g + ".W." + f], sg[f] * (1 - sg[f]) / 50)
                        assert_ok(ref[g + ".miss." + f], (1 - sg[f]) ** 50)
                for f, delta in zip(FIELDS, (F(3, 50), F(3, 100), F(3, 200))):
                    assert_ok(ref["D." + f], delta)
                varx2 = F(4, 45)
                covY = 0 if design == "S" else varx2 + 4 * sa["J1"] * (1 - sb["J1"])
                covJ1 = 0 if design == "S" else sa["J1"] * (1 - sb["J1"])
                covJ2 = 0 if design == "S" else sa["J2"] * (1 - sb["J2"])
                assert_ok(ref["pair.cov.Y"], covY)
                assert_ok(ref["pair.cov.J1"], covJ1)
                assert_ok(ref["pair.cov.J2"], covJ2)
                if design == "S":
                    assert_ok(ref["D.W.Y"], F(8347, 1125000))
                    assert_ok(ref["D.W.J1"], F(483, 500000))
                    assert_ok(ref["D.W.J2"], F(983, 2000000))
                else:
                    assert_ok(ref["D.W.Y"], F(291, 125000))
                    assert_ok(ref["D.W.J1"], F(291, 500000))
                    assert_ok(ref["D.W.J2"], F(591, 2000000))
                exp_pop_w_y = {
                    ("S", F(1, 2)): F(8347, 4500000),
                    ("S", F(9, 10)): F(239627, 112500000),
                    ("C", F(1, 2)): F(563, 180000),
                    ("C", F(9, 10)): F(291179, 112500000),
                }[(design, w)]
                assert_ok(ref["pop.W.Y"], exp_pop_w_y)
                for f, delta in (("J1", F(3, 100)), ("J2", F(3, 200))):
                    u0 = mix_stats(None, w)[f]
                    miss = ((1 - sb[f]) if design == "C" else (1 - sa[f]) * (1 - sb[f])) ** 50
                    assert_ok(ref["pop.miss." + f], miss)
                assert_absent(ref["pop.W.V"], OUT)
                if w == F(9, 10):
                    # quota misuse bias vs equal-row mixture of true group means
                    assert_ok(ref["pop.Y"], F(539, 1500))
                    assert (sa["mu"] + sb["mu"]) / 2 - ref["pop.Y"].value == F(3, 125)
                    assert (sa["J1"] + sb["J1"]) / 2 - ref["pop.J1"].value == F(3, 250)
                    assert (sa["J2"] + sb["J2"]) / 2 - ref["pop.J2"].value == F(3, 500)
                # continuous target values for C pair covariance corrected
                if design == "C":
                    assert_ok(ref["pair.cov.Y"], F(716, 5625))
                # all-miss tail formulas explicit
                for f in ("J1", "J2"):
                    u0 = mix_stats(None, w)[f]
                    assert_ok(ref["pop.W." + f], (w * w * sa[f] * (1 - sa[f]) +
                                                  (1 - w) ** 2 * sb[f] * (1 - sb[f]) +
                                                  2 * w * (1 - w) *
                                                  (0 if design == "S" else sa[f] * (1 - sb[f]))) / 50)


# ---------------------------------------------------------------------------
# Group 5: F4 fixture, S/C separated, key-based reorder


def test_group_5_f4_s_and_c():
    ya = [F(0), F(9, 4), F(1), F(3)]
    yb = [F(0), F(9, 4), F(3), F(3)]
    for design in ("S", "C"):
        for w in WEIGHTS:
            p = mk_plan(design, 8, w=w)
            if design == "S":
                rows = []
                for g, ys in (("A", ya), ("B", yb)):
                    for j, ((x, z), y) in enumerate(zip(F4, ys)):
                        rows.append(u.Row(len(rows), g, x, z, y, None))
            else:
                # deliberately list B rows reversed; pair matches key, not row order
                rows = []
                for j, ((x, z), y) in enumerate(zip(F4, ya)):
                    rows.append(u.Row(len(rows), "A", x, z, y, j))
                for j in (3, 2, 1, 0):
                    x, z = F4[j]
                    rows.append(u.Row(len(rows), "B", x, z, yb[j], j))
            b = u.Batch(p, tuple(rows))
            s = u.summarize(b)
            assert s.counts == {"A": 4, "B": 4}
            assert_ok(s["A.Y"], F(25, 16))
            assert_ok(s["B.Y"], F(33, 16))
            assert_ok(s["A.V"], F(113, 64))
            assert_ok(s["B.V"], F(129, 64))
            assert_ok(s["pop.desc.Y"], F(29, 16), DESC)
            assert_ok(s["D.Y"], F(1, 2))
            if design == "S":
                assert s.pairs is None
                assert_ok(s["pair.cov.Y"], 0, ("DESIGN_ZERO",))
                assert_ok(s["pop.W.Y"], (w * w * F(113, 64) +
                                         (1 - w) ** 2 * F(129, 64)) / 4)
                assert_ok(s["D.W.Y"], (F(113, 64) + F(129, 64)) / 4)
                assert_ok(s["D.correction"], -F(89, 128), ("NEGATIVE_CORRECTION",))
                correction = -F(89, 128)
                expected_v = w * F(113, 64) + (1 - w) * F(129, 64) + w * (1 - w) * correction
                assert_ok(s["pop.V"], expected_v, ("NEGATIVE_CORRECTION",))
                assert_ok(s["pop.V_alt"], expected_v, ("NEGATIVE_CORRECTION",))
            else:
                assert s.pairs == {j: (j, 4 + (3 - j)) for j in range(4)}
                assert_ok(s["pair.cov.Y"], F(89, 64))
                assert_ok(s["D.W.Y"], F(1, 4))
                assert_ok(s["D.correction"], 0)
                assert_ok(s["pop.W.Y"], (w * w * F(113, 64) +
                                         (1 - w) ** 2 * F(129, 64) +
                                         2 * w * (1 - w) * F(89, 64)) / 4)
                expected_v = (w * avg([v * v for v in ya]) +
                              (1 - w) * avg([v * v for v in yb]) -
                              s["pop.Y"].value ** 2 + s["pop.W.Y"].value)
                assert_ok(s["pop.V"], expected_v)
                assert_ok(s["pop.V_alt"], expected_v)
                if w == F(1, 2):
                    assert_ok(s["pop.Y"], F(29, 16))
                    assert_ok(s["pop.V"], F(121, 64))
                else:
                    assert_ok(s["pop.Y"], F(129, 80))
            if w == F(9, 10):
                assert_ok(s["pop.Y"], F(129, 80))
                assert s["pop.desc.Y"].value == F(29, 16)
                assert_ok(s["A.Y"], F(25, 16))
                assert_ok(s["B.Y"], F(33, 16))
            # events
            for f, thr in (("J1", F(3, 2)), ("J2", F(9, 4))):
                ea = [F(ev(v, f)) for v in ya]
                eb = [F(ev(v, f)) for v in yb]
                ma, mb = avg(ea), avg(eb)
                sa2, sb2, cov = svar(ea), svar(eb), scov(ea, eb) if design == "C" else F(0)
                assert_ok(s["A." + f], ma)
                assert_ok(s["B." + f], mb)
                assert_ok(s["A.s2." + f], sa2)
                assert_ok(s["B.s2." + f], sb2)
                if design == "C":
                    assert_ok(s["pair.cov." + f], cov)
                else:
                    assert_ok(s["pair.cov." + f], 0, ("DESIGN_ZERO",))
                delta = mb - ma
                assert_ok(s["D." + f], delta)
                wd = (sa2 + sb2 - 2 * cov) / 4
                assert_ok(s["D.W." + f], wd)
                wm = (w * w * sa2 + (1 - w) ** 2 * sb2 + 2 * w * (1 - w) * cov) / 4
                assert_ok(s["pop.W." + f], wm)
                assert_ok(s["pop." + f], w * ma + (1 - w) * mb)
                assert_ok(s["pop.desc." + f], (ma + mb) / 2, DESC)
            assert_ok(s["A.K.J1"], 2)
            assert_ok(s["B.K.J1"], 3)
            assert_ok(s["A.K.J2"], 1)
            assert_ok(s["B.K.J2"], 2)
    # explicit S/C w=1/2 variance correction anchors and reversal invariance
    for design in ("S", "C"):
        p = mk_plan(design, 8, w=F(1, 2))
        coords = {"A": [c for c in F4], "B": [c for c in F4]}
        # with recomputed rows by group
        rows = []
        for g in TGROUPS:
            for j, (x, z) in enumerate(F4):
                rows.append(u.Row(len(rows), g, x, z, resp(g, x, z), j if design == "C" else None))
        b1 = u.Batch(p, tuple(rows))
        b2 = u.Batch(p, tuple(reversed(rows)))
        s1, s2 = u.summarize(b1), u.summarize(b2)
        assert s1.items == s2.items
        assert_ok(s1["pop.desc.Y"], F(29, 16), DESC)
        assert_ok(s1["D.Y"], F(1, 2))
        if design == "S":
            assert_ok(s1["D.correction"], -F(89, 128), ("NEGATIVE_CORRECTION",))
            assert_ok(s1["pop.V"], F(879, 512), ("NEGATIVE_CORRECTION",))
            assert_ok(s1["pop.V_alt"], F(879, 512), ("NEGATIVE_CORRECTION",))
            assert_ok(s1["pop.W.Y"], F(121, 512))
        else:
            assert_ok(s1["pair.cov.Y"], F(89, 64))
            assert_ok(s1["pop.W.Y"], F(105, 256))
            assert_ok(s1["D.W.Y"], F(1, 4))
            assert_ok(s1["pop.V"], F(121, 64))
            assert_ok(s1["pop.V_alt"], F(121, 64))
            assert_ok(s1["D.correction"], 0)
        assert_ok(s1["D.J1"], F(1, 4))
        assert_ok(s1["D.J2"], F(1, 4))
        assert_ok(s1["D.W.J1"], F(7, 48) if design == "S" else F(1, 16))
        assert_ok(s1["D.W.J2"], F(7, 48) if design == "S" else F(1, 16))


# ---------------------------------------------------------------------------
# Group 6: two grids, all 10 designs/weights, continuous vs grid, MSE


def test_group_6_grid_matrix_and_targets():
    configs = [("I", c, None) for c in UNITS] + [
        (d, None, w) for d in ("M", "S", "C") for w in WEIGHTS
    ]
    counts = Counter()
    for m in (32, 100):
        for design, cond, w in configs:
            p = mk_plan(design, 100, cond, w=w, m=m)
            exp_cont = expected_reference(design, cond, w, None, 100)
            exp_grid = expected_reference(design, cond, w, m, 100)
            exp_dec = expected_decomposition(design, cond, w, m, 100)
            laws = u.targets(p)
            assert laws.plan == p and laws.version == u.VERSION
            assert set(laws.continuous.keys()) == set(exp_cont.keys())
            assert set(laws.grid.keys()) == set(exp_grid.keys())
            assert set(laws.decomposition.keys()) == set(exp_dec.keys())
            for key, e in exp_cont.items():
                item = laws.continuous[key]
                if e["status"] == OK:
                    assert_ok(item, e["value"], e["flags"])
                else:
                    assert_absent(item, e["status"])
            for key, e in exp_grid.items():
                item = laws.grid[key]
                if e["status"] == OK:
                    assert_ok(item, e["value"], e["flags"])
                else:
                    assert_absent(item, e["status"])
            for key, e in exp_dec.items():
                item = laws.decomposition[key]
                if e["status"] == OK:
                    assert_ok(item, e["value"])
                    counts["bias" if ".grid_bias." in key else "mse"] += 1
                else:
                    assert_absent(item, e["status"])
                    counts["blocked"] += 1
            # S/C population V theoretical MSE unsupported, grid bias supported
            if design in ("S", "C"):
                assert_absent(laws.decomposition["pop.mse_cont.V"], OUT)
                assert_absent(laws.grid["pop.W.V"], OUT)
                assert_ok(laws.decomposition["pop.grid_bias.V"],
                          laws.grid["pop.V"].value - laws.continuous["pop.V"].value)
            if m == 32 and cond == "A":
                assert_ok(laws.grid["A.J1"], 0)
                assert_ok(laws.grid["A.J2"], 0)
                assert_ok(laws.continuous["A.J1"], F(1, 100))
                assert_ok(laws.continuous["A.J2"], F(1, 200))
                assert_ok(laws.grid["A.m4"], F(18516290793, 1099511627776))
                assert laws.grid["A.m4"].value != laws.continuous["A.m4"].value
                assert_ok(laws.decomposition["A.mse_cont.J2"], F(1, 40000))
                assert_ok(laws.decomposition["A.grid_bias.J2"], -F(1, 200))
                assert_ok(laws.grid["A.miss.J1"], 1)
                assert_ok(laws.grid["A.miss.J2"], 1)
            if m == 100:
                for g in scopes_for(design, cond):
                    if g != "D":
                        key = g + ".Y"
                        assert_ok(laws.decomposition[g + ".grid_bias.Y"], -F(1, 120000))
                    for f in ("J1", "J2"):
                        if g + "." + f in laws.grid and g + "." + f in laws.continuous:
                            assert laws.grid[g + "." + f].value == laws.continuous[g + "." + f].value
                            assert_ok(laws.decomposition[g + ".grid_bias." + f], 0)
                for key in exp_cont:
                    if key.endswith(".miss.J1") or key.endswith(".miss.J2"):
                        assert_ok(laws.continuous[key], exp_cont[key]["value"])
            # grid/continuous tail masses and moments anchors
            if design == "I" and cond in ("A", "B"):
                pg = tail_grid(m, TAIL[cond])
                assert_ok(laws.grid[cond + ".J1"], pg)
                assert_ok(laws.grid[cond + ".J2"], pg * half_grid(m))
                assert_ok(laws.grid[cond + ".miss.J1"], (1 - pg) ** 100)
            if design in ("M", "S", "C") and m == 32:
                # weights affect tail only through q_eff; events grid mass check
                refp = u.reference(p)
                for key, e in exp_grid.items():
                    if key.endswith(".J1") and ".W." not in key:
                        assert_ok(refp[key], e["value"])
    assert counts == Counter(dict(bias=160, mse=152, blocked=8))
    # non-grid arithmetic fixture targets have no grid
    f4p = mk_plan("C", 8, w=F(1, 2))
    t0 = u.targets(f4p)
    assert t0.grid == {}
    for key, item in t0.decomposition.items():
        assert item.status == MISSING and item.reason and item.value is None
    # P1 grid events: J2 impossible, J1 rational anchors
    for m, pj1 in ((32, F(3, 128)), (100, F(231, 10000))):
        rp1 = u.reference(mk_plan("I", 100, "P1", m=m))
        assert_ok(rp1["P1.Y"], F(1365, 4096) if m == 32 else F(13333, 40000))
    p1_32 = u.reference(mk_plan("I", 100, "P1", m=32))
    p1_100 = u.reference(mk_plan("I", 100, "P1", m=100))
    # P1 reference has fields Y,V,m4,W.V,W.Y only (events not applicable to P-v1)
    assert not any(k.endswith(".J1") for k in p1_32)
    # P0/P1 support and T support diagnostic
    assert u.SUPPORT["P0"] == "[0,1]" and u.SUPPORT["P1"] == "[-1/4,2]"
    assert u.SUPPORT["A"] == "[0,1] U [2,3]" and u.SUPPORT["B"] == "[0,1] U [2,3]"


# ---------------------------------------------------------------------------
# Group 7: status, boundaries, retention/forbidden


def f4_batch(design, w=F(1, 2), m=None, r=0):
    p = mk_plan(design, 8, w=w, m=m)
    rows = []
    for g in TGROUPS:
        for j, (x, z) in enumerate(F4):
            rows.append(u.Row(len(rows), g, x, z, resp(g, x, z), j if design == "C" else None))
    return u.Batch(p, tuple(rows), r=r)


def f4_all_miss_batch(design, w=F(1, 2), m=100, r=0, a=F(1, 200)):
    coords = [(a, a)] * 4
    p = mk_plan(design, 8, w=w, m=m)
    rows = []
    for g in TGROUPS:
        for j, (x, z) in enumerate(coords):
            rows.append(u.Row(len(rows), g, x, z, resp(g, x, z), j if design == "C" else None))
    return u.Batch(p, tuple(rows), r=r)


def conflict_batch(kind, r=0, legal=False, w=F(1, 2), key_drop=False, bad_y=False):
    a = F(1, 200)
    if kind == "none":
        coords_a = [(a, a), (a, a)]
        coords_b = [(a, a), (a, a)] if legal else [(3 * a, a), (a, a)]
    elif kind == "mixed":
        coords_a = [(a, a), (199 * a, 199 * a)]
        coords_b = [(a, a), (199 * a, 199 * a)] if legal else [(3 * a, a), (199 * a, 199 * a)]
    elif kind == "all":
        coords_a = [(199 * a, 199 * a), (199 * a, 199 * a)]
        coords_b = [(199 * a, 199 * a), (199 * a, 199 * a)] if legal else \
                   [(197 * a, 199 * a), (199 * a, 199 * a)]
    else:
        raise AssertionError(kind)
    p = mk_plan("C", 4, w=w, m=100)
    rows = []
    for j in range(2):
        x, z = coords_a[j]
        rows.append(u.Row(len(rows), "A", x, z, resp("A", x, z), j))
        x, z = coords_b[j]
        y = resp("B", x, z)
        if bad_y and j == 0:
            y = F(0)
        rows.append(u.Row(len(rows), "B", x, z, y, j))
    if key_drop:
        rows[3] = replace(rows[3], pair=None)
    return u.Batch(p, tuple(rows), r=r)


def test_group_7_statuses_and_retention():
    # --- 7a/8: S/C missing B row, entire B, plan50 missing B ---
    for design in ("S", "C"):
        full = f4_batch(design)
        sfull, hfull = u.summarize(full), u.compare(u.summarize(full))
        b_idx = [i for i, r in enumerate(full.rows) if r.group == "B"]
        cut = u.Batch(full.plan, tuple(r for i, r in enumerate(full.rows)
                                      if i != b_idx[-1]), r=0)
        s, h = u.summarize(cut), u.compare(u.summarize(cut))
        # A unaffected
        for f in FIELDS:
            assert s["A." + f] == sfull["A." + f]
            assert s["A.W." + f] == sfull["A.W." + f]
            assert h["A." + f].value == hfull["A." + f].value
        for key in ("B.Y", "B.V", "B.W.Y", "pop.Y", "pop.V", "pop.W.Y",
                    "D.Y", "D.W.Y", "batch.units"):
            assert_absent(s[key], MISSING)
        assert_absent(h["pop.Y"], MISSING)
        assert_absent(h["D.Y"], MISSING)
        assert_absent(s["pair.n"] if design == "C" else s["B.Y"], MISSING)
        # remaining B desc.Y retained as descriptive only
        rem = [r for r in cut.rows if r.group == "B"]
        assert_ok(s["B.desc.Y"], avg([F(r.y) for r in rem]), DESC)
        assert_absent(s["B.K.J1"], MISSING)
        # delete entire B
        cut_all = u.Batch(full.plan, tuple(r for r in full.rows if r.group == "A"))
        sa = u.summarize(cut_all)
        assert_ok(sa["A.Y"], F(25, 16))
        assert_absent(sa["B.Y"], MISSING)
        assert_absent(sa["pop.Y"], MISSING)
        assert_absent(sa["D.Y"], MISSING)
        assert_absent(sa["batch.units"], MISSING)
        if design == "C":
            assert_absent(sa["pair.n"], MISSING)
        # planned 50 each, missing B
        p50 = mk_plan(design, 100, w=F(1, 2))
        coords = {"A": [(F(0), F(0))] * 50, "B": [(F(0), F(0))] * 50}
        full50 = batch_from_coords(p50, coords, pairs=(design == "C"))
        onlyA = u.Batch(p50, tuple(r for r in full50.rows if r.group == "A"))
        s50 = u.summarize(onlyA)
        assert s50.counts == {"A": 50, "B": 0}
        assert_ok(s50["A.Y"], 0)
        assert_absent(s50["B.Y"], MISSING)
        assert_absent(s50["pop.Y"], MISSING)
        assert_absent(s50["batch.units"], MISSING)
        # R=2 missing + full same plan
        good = replace(full, r=1)
        hg = u.compare(u.summarize(good))
        hb = u.compare(u.summarize(replace(cut, r=0)))
        rep = u.repeat(full.plan, {0: hb, 1: hg}, 2)
        assert rep.completed == 2 and rep.failed == 0 and rep.unexecuted == 0
        assert rep.available["A.Y"] == 2
        assert rep.available["B.Y"] == 1 and rep.available["pop.Y"] == 1
        assert_absent(rep.items["B.mean.Y"], MISSING)
        assert rep.series["B.Y"][0].status == MISSING
        assert rep.series["B.Y"][1].status == OK

    # --- 7b/7f: F4 C/S parameter evidence ---
    for design in ("S", "C"):
        base_b = f4_batch(design)
        base_s = u.summarize(base_b)
        base_h = u.compare(base_s)
        for changes, state in (
            (dict(w=None), MISSING),
            (dict(source=None), MISSING),
            (dict(partition_ok=False), CONFLICT),
            (dict(partition_ok=None), MISSING),
        ):
            bb = replace(base_b, plan=replace(base_b.plan, **changes))
            s, h = u.summarize(bb), u.compare(u.summarize(bb))
            for f in FIELDS:
                assert s["A." + f] == base_s["A." + f]
                assert s["B." + f] == base_s["B." + f]
                assert s["D." + f] == base_s["D." + f]
                assert h["D." + f] == base_h["D." + f]
                assert_absent(s["pop." + f], state)
                assert_absent(s["pop.W." + f], state)
                assert_absent(h["pop." + f], state)
                assert_absent(h["pop.W." + f], state)
            assert_absent(s["pop.V"], state)
            assert_absent(s["pop.V_alt"], state)
            if "partition_ok" in changes:
                # known/unknown partition evidence also blocks the combined row description
                assert_absent(s["pop.desc.Y"], state)
                assert s["pair.cov.Y"] == base_s["pair.cov.Y"]
                assert s["D.correction"] == base_s["D.correction"]
            elif "w" in changes or "source" in changes:
                # equal-row descriptive mean survives missing weight/source
                assert_ok(s["pop.desc.Y"], F(29, 16), DESC)
                assert s["pair.cov.Y"] == base_s["pair.cov.Y"]
                assert s["D.correction"] == base_s["D.correction"]
            assert s.counts == base_s.counts
        # design/basis absent/nominal: only row descriptions survive
        for changes in (dict(basis=None), dict(design=None),
                        dict(design="unknown"), dict(design="nominal")):
            bb = replace(base_b, plan=replace(base_b.plan, **changes))
            s, h = u.summarize(bb), u.compare(u.summarize(bb))
            for g in TGROUPS:
                for f in FIELDS:
                    assert s[g + ".desc." + f] == base_s[g + ".desc." + f]
                    assert_absent(s[g + "." + f], MISSING)
                    assert_absent(h[g + "." + f], MISSING)
            for key in ("batch.units", "pair.n" if design == "C" else "pop.Y"):
                if key in s.items:
                    assert_absent(s[key], MISSING)
            assert_absent(h["pop.Y"], MISSING)
            assert_absent(h["D.Y"], MISSING)
            assert s.pairs is None
        # C lost pair key: marginal point estimates retained, paired precision forbidden
        if design == "C":
            lost = replace(base_b, rows=tuple(replace(r, pair=None) for r in base_b.rows))
            s, h = u.summarize(lost), u.compare(u.summarize(lost))
            assert s.pairs is None
            for f in FIELDS:
                for g in ("A", "B", "pop", "D"):
                    assert s[g + "." + f] == base_s[g + "." + f]
                assert_absent(s["pair.cov." + f], MISSING)
                assert_absent(s["D.W." + f], MISSING)
                assert_absent(s["pop.W." + f], MISSING)
                assert_absent(h["pop.W." + f], MISSING)
                assert_absent(h["D.W." + f], MISSING)
                assert h["pop." + f] == base_h["pop." + f]
                assert h["D." + f] == base_h["D." + f]
            for key in ("batch.units", "pair.n", "pop.V", "pop.V_alt", "D.correction"):
                assert_absent(s[key], MISSING)
            for f in ("J1", "J2"):
                assert s["pop.zero." + f] == base_s["pop.zero." + f]
                assert_absent(h["pop.zero." + f], MISSING)

    # M N=100 all A (w=9/10) complete vs one row deleted
    pm = mk_plan("M", 100, w=F(9, 10))
    rows_a = tuple(u.Row(i, "A", F(0), F(0), resp("A", F(0), F(0)), None) for i in range(100))
    bm = u.Batch(pm, rows_a)
    sm = u.summarize(bm)
    hm = u.compare(sm)
    assert sm.counts == {"A": 100, "B": 0}
    for key in ("pop.Y", "pop.V", "pop.W.Y", "pop.J1", "pop.W.J1",
                "pop.J2", "pop.W.J2", "pop.Y2"):
        assert_ok(sm[key], 0, ("SINGLE_GROUP_DRAW",))
    for f in ("J1", "J2"):
        assert_ok(sm["pop.K." + f], 0, ("NO_HITS",))
        assert_ok(sm["pop.zero." + f], 1, ("NO_HITS",))
        assert_ok(hm["pop.zero." + f], 1, ("NO_HITS", "SAMPLING_ZERO"))
    cutm = u.Batch(pm, rows_a[:-1])
    scm, hcm = u.summarize(cutm), u.compare(u.summarize(cutm))
    assert scm.counts == {"A": 99, "B": 0}
    assert_ok(scm["pop.desc.Y"], 0, DESC)
    for key in ("pop.Y", "pop.V", "pop.W.Y", "batch.units", "pop.J1"):
        assert_absent(scm[key], MISSING)
    for key in ("pop.Y", "pop.V", "pop.W.Y", "pop.J1"):
        assert_absent(hcm[key], MISSING)
    assert scm.plan.n == 100 and cutm.plan.n == 100

    # S/C one row each: point estimates retained, variance-dependent fields missing
    for design in ("S", "C"):
        ptiny = mk_plan(design, 2, w=F(1, 2))
        rows = [u.Row(0, "A", F(0), F(0), resp("A", F(0), F(0)), 0 if design == "C" else None),
                u.Row(1, "B", F(0), F(0), resp("B", F(0), F(0)), 0 if design == "C" else None)]
        st = u.summarize(u.Batch(ptiny, tuple(rows)))
        ht = u.compare(st)
        for g in ("A", "B", "pop", "D"):
            for f in FIELDS:
                assert_ok(st[g + "." + f], 0)
                assert_absent(st[g + ".W." + f], MISSING)
        for g in ("A", "B", "pop"):
            assert_absent(st[g + ".V"], MISSING)
        assert_absent(st["pair.cov.Y"], MISSING)
        assert_absent(st["D.W.Y"], MISSING)
        assert_absent(st["D.correction"], MISSING)
        assert_absent(st["pop.V"], MISSING)
        assert_absent(st["pop.V_alt"], MISSING)
        assert_ok(st["A.K.J1"], 0, ("NO_HITS",))
        assert_ok(st["A.zero.J1"], 1, ("NO_HITS",))
        assert_ok(ht["A.zero.J1"], 1, ("NO_HITS", "SAMPLING_ZERO"))
        assert_ok(ht["pop.zero.J1"], 1, ("NO_HITS", "SAMPLING_ZERO"))

    # selective failure
    for design in ("S", "C"):
        base = f4_batch(design)
        failed = u.Batch(base.plan, base.rows, failures=(u.Failure(0, "B", "selected"),))
        s = u.summarize(failed)
        assert_absent(s["B.Y"], MISSING)
        assert s["B.Y"].reason == "selected"
        assert_ok(s["A.Y"], F(25, 16))
        assert_absent(s["pop.Y"], MISSING)
        assert_absent(s["D.Y"], MISSING)
        assert_absent(s["batch.units"], MISSING)
        assert_absent(s["B.K.J1"], MISSING)
        h = u.compare(s)
        assert_absent(h["B.Y"], MISSING)
        assert_absent(h["pop.Y"], MISSING)

    # dependent forced iid / S known sharing
    pm2 = mk_plan("M", 100, w=F(1, 2))
    rows2 = tuple(u.Row(i, "A" if i < 50 else "B", F(0), F(0), F(0), None)
                  for i in range(100))
    dep = u.Batch(replace(pm2, dependent=True), rows2)
    sd = u.summarize(dep)
    assert_absent(sd["pop.Y"], CONFLICT)
    assert_ok(sd["pop.desc.Y"], 0, DESC)
    assert_absent(u.compare(sd)["pop.Y"], CONFLICT)
    pi = mk_plan("I", 3, "P0")
    depi = u.Batch(replace(pi, dependent=True),
                   tuple(mk_row(i, "P0", x, z) for i, (x, z) in enumerate(P3)))
    sdi = u.summarize(depi)
    assert_absent(sdi["P0.Y"], CONFLICT)
    assert_ok(sdi["P0.desc.Y"], F(5, 12), DESC)
    # S known common inputs (C shares inputs by design, so p.shared=True is not a C conflict)
    base = f4_batch("S")
    sh = u.Batch(replace(base.plan, shared=True), base.rows)
    ss = u.summarize(sh)
    for g in ("A", "B"):
        assert_absent(ss[g + ".Y"], CONFLICT)
        assert_ok(ss[g + ".desc.Y"], F(25, 16) if g == "A" else F(33, 16), DESC)
    assert_absent(ss["pop.Y"], CONFLICT)
    assert_absent(ss["D.Y"], CONFLICT)
    assert_absent(ss["pair.cov.Y"], CONFLICT)
    assert_absent(u.compare(ss)["pop.Y"], CONFLICT)
    # S rows sharing pair keys across A/B contradiction
    sb = f4_batch("S")
    shared_rows = tuple(replace(r, pair=r.key % 4) for r in sb.rows)
    ss2 = u.summarize(u.Batch(sb.plan, shared_rows))
    assert_absent(ss2["pop.Y"], CONFLICT)
    assert_absent(ss2["A.Y"], CONFLICT)

    # --- 7e alignment: M, S/C F4, P0 three rows; normal controls ---
    for design in ("M", "S", "C", "P0"):
        if design == "M":
            b = u.Batch(mk_plan("M", 2, w=F(1, 2)),
                        (mk_row(0, "A", F(0), F(0)),
                         mk_row(1, "B", F(1), F(1))))
            sbase = u.summarize(b)
            assert_ok(sbase["pop.Y"], F(3, 2))
        elif design == "P0":
            b = u.Batch(mk_plan("I", 3, "P0"),
                        tuple(mk_row(i, "P0", x, z) for i, (x, z) in enumerate(P3)))
            sbase = u.summarize(b)
            assert_ok(sbase["P0.Y"], F(5, 12))
        else:
            b = f4_batch(design)
            sbase = u.summarize(b)
            assert_ok(sbase["A.Y"], F(25, 16))
            assert_ok(sbase["B.Y"], F(33, 16))
            assert_ok(sbase["pop.Y"], F(29, 16))
        for changes, state in (
            (dict(unit="kg"), CONFLICT),
            (dict(support_ok=False), CONFLICT),
            (dict(unit=None), MISSING),
            (dict(support_ok=None), MISSING),
        ):
            bb = replace(b, plan=replace(b.plan, **changes))
            s, h = u.summarize(bb), u.compare(u.summarize(bb))
            for key, item in h.items():
                assert item.status == state and item.value is None and item.reason, (key, item)
            if design == "P0":
                assert_absent(s["P0.Y"], state)
                assert_absent(u.reference(bb.plan)["P0.Y"], state)
                if changes.get("unit") == "kg":
                    assert_ok(s["P0.desc.Y"], F(5, 12), DESC, unit="kg")
                else:
                    assert_absent(s["P0.desc.Y"], state)
            else:
                group_list = ("pop",) if design == "M" else ("A", "B", "pop")
                for g in group_list:
                    assert_absent(s[g + ".Y"], state)
                    if g + ".K.J1" in s.items:
                        assert_absent(s[g + ".K.J1"], state)
                    assert_absent(s[g + ".desc.J1"], state)
                if design in ("S", "C"):
                    for key in ("pair.cov.Y", "D.correction", "pop.V_alt"):
                        assert_absent(s[key], state)
                    if changes.get("unit") == "kg":
                        assert_ok(s["A.desc.Y"], F(25, 16), DESC, unit="kg")
                        assert_ok(s["B.desc.Y"], F(33, 16), DESC, unit="kg")
                    else:
                        assert_absent(s["A.desc.Y"], state)
                assert_absent(s["pop.desc.Y"], state)
            for g in b.plan.scopes:
                if g == "D":
                    continue
                for f in (("Y",) if design == "P0" else FIELDS):
                    key = g + "." + f
                    if key in sbase.items:
                        assert_absent(u.reference(bb.plan)[key], state)
            # two abnormal batches same plan -> repeat blocked all available 0
            bad0 = u.Batch(bb.plan, bb.rows, r=0)
            bad1 = u.Batch(bb.plan, bb.rows, r=1)
            h0 = u.compare(u.summarize(bad0))
            h1 = u.compare(u.summarize(bad1))
            rep = u.repeat(bb.plan, {0: h0, 1: h1}, 2)
            assert rep.completed == 2 and rep.failed == 0 and rep.unexecuted == 0
            assert all(n == 0 for n in rep.available.values())
            mean_key = "P0.mean.Y" if design == "P0" else "pop.mean.Y"
            assert_absent(rep.items[mean_key], MISSING)

    # --- 7c/d/7f C mismatch variants and legal counterparts ---
    for kind in ("none", "mixed", "all"):
        bad = conflict_batch(kind, r=0)
        good = conflict_batch(kind, r=1, legal=True)
        sb, hb = u.summarize(bad), u.compare(u.summarize(bad))
        sg, hg = u.summarize(good), u.compare(u.summarize(good))
        # summary facts: valid marginals/facts retained DESC; design fields forbidden
        assert sb.pairs is None
        for g in ("A", "B"):
            rec = [r for r in bad.rows if r.group == g]
            assert_ok(sb[g + ".desc.Y"], avg([F(r.y) for r in rec]), DESC)
            for f in ("J1", "J2"):
                vals = [F(ev(r.y, f)) for r in rec]
                assert_ok(sb[g + ".desc." + f], avg(vals), DESC)
                hits = sum(vals)
                flags = ("NO_HITS",) if hits == 0 else ("ALL_HITS",) if hits == len(vals) else ()
                assert_ok(sb[g + ".K." + f], int(hits), flags + DESC)
                assert_absent(sb[g + ".zero." + f], CONFLICT)
            assert_absent(sb[g + ".Y"], CONFLICT)
        for key in ("pair.n", "batch.units", "pop.Y", "pop.V", "pop.V_alt",
                    "D.Y", "D.correction", "pair.cov.Y"):
            assert_absent(sb[key], CONFLICT)
        for key, item in hb.items():
            assert item.status == CONFLICT and item.value is None
            assert item.reason and item.flags == ()
        # good legal counterpart valid
        for key in ("A.Y", "B.Y", "pop.Y", "D.Y", "pop.V"):
            assert hg[key].status == OK and hg[key].value is not None
        assert sg.pairs is not None and len(sg.pairs) == 2
        # R=2 conflict + legal same plan: only legal contributes
        rep = u.repeat(bad.plan, {0: hb, 1: hg}, 2)
        assert rep.completed == 2 and rep.failed == 0 and rep.unexecuted == 0
        for key in hb.keys():
            assert rep.available[key] == 1, key
            assert rep.series[key][0].status == CONFLICT
            assert rep.series[key][1].status == OK
            assert rep.items[item_key(rep, key, "mean")].status == MISSING
            assert rep.items[item_key(rep, key, "mcse2")].status == MISSING
    # 7c extra variants: withdraw w; remove one second-pair pair key
    for variant in ("no_w", "drop_key"):
        b = conflict_batch("none", r=0, key_drop=(variant == "drop_key"))
        if variant == "no_w":
            b = replace(b, plan=replace(b.plan, w=None))
        s, h = u.summarize(b), u.compare(u.summarize(b))
        for g in ("A", "B"):
            rec = [r for r in b.rows if r.group == g]
            assert_ok(s[g + ".desc.Y"], avg([F(r.y) for r in rec]), DESC)
            assert_absent(s[g + ".Y"], CONFLICT)
        assert_absent(s["pop.Y"], CONFLICT)
        assert_absent(s["D.Y"], CONFLICT)
        assert_absent(s["batch.units"], CONFLICT)
        assert all(item.status == CONFLICT for item in h.values())
    # 7d extra variant: invalid row Y in first B row -> INVALID_DOMAIN
    bad_y = conflict_batch("all", r=0, bad_y=True)
    sy, hy = u.summarize(bad_y), u.compare(u.summarize(bad_y))
    assert_absent(sy["B.desc.Y"], INVALID)
    assert_absent(sy["B.Y"], INVALID)
    assert_ok(sy["A.desc.Y"], F(119601, 40000), DESC)
    assert_absent(sy["A.Y"], CONFLICT)
    assert_absent(sy["pop.Y"], INVALID)
    assert_absent(sy["D.Y"], INVALID)
    assert_absent(sy["batch.units"], INVALID)
    assert all(item.status != OK for item in hy.values())
    assert hy["B.Y"].status == INVALID and hy["pop.Y"].status == INVALID

    # 7f complete / lost key / no weight using all-(a,a) fixture
    p7f = mk_plan("C", 4, w=F(1, 2), m=100)
    a = F(1, 200)
    rows7 = tuple(
        u.Row(i, g, a, a, resp(g, a, a), j)
        for j in range(2) for i, g in ((2 * j, "A"), (2 * j + 1, "B"))
    )
    b7 = u.Batch(p7f, rows7)
    s7, h7 = u.summarize(b7), u.compare(u.summarize(b7))
    assert_ok(s7["pop.Y"], a * a)
    assert_ok(s7["A.Y"], a * a)
    assert_ok(s7["B.Y"], a * a)
    assert_ok(s7["pop.V"], 0)
    assert_ok(s7["pop.V_alt"], 0)
    assert_ok(s7["D.correction"], 0)
    assert_ok(s7["D.Y"], 0)
    assert_ok(s7["pair.cov.Y"], 0)
    for f in ("J1", "J2"):
        assert_ok(s7["A.K." + f], 0, ("NO_HITS",))
        assert_ok(s7["pop.zero." + f], 1, ("NO_HITS",))
        assert_ok(h7["pop.zero." + f], 1, ("NO_HITS", "SAMPLING_ZERO"))
    lost7 = u.Batch(p7f, tuple(replace(r, pair=None) for r in rows7))
    sl, hl = u.summarize(lost7), u.compare(u.summarize(lost7))
    assert sl.pairs is None
    assert_ok(sl["pop.Y"], a * a)
    assert_ok(sl["D.Y"], 0)
    assert_ok(sl["A.Y"], a * a)
    for key in ("pair.n", "batch.units", "pop.V", "pop.V_alt", "D.correction"):
        assert_absent(sl[key], MISSING)
    for f in FIELDS:
        assert_absent(sl["pair.cov." + f], MISSING)
        assert_absent(sl["D.W." + f], MISSING)
        assert_absent(sl["pop.W." + f], MISSING)
    for f in ("J1", "J2"):
        assert_ok(sl["pop.zero." + f], 1, ("NO_HITS",))
        assert_absent(hl["pop.zero." + f], MISSING)
    nw7 = u.Batch(replace(p7f, w=None), rows7)
    snw, hnw = u.summarize(nw7), u.compare(u.summarize(nw7))
    assert_ok(snw["A.Y"], a * a)
    assert_ok(snw["B.Y"], a * a)
    assert_ok(snw["D.Y"], 0)
    assert_ok(snw["D.W.Y"], 0)
    assert_ok(snw["pop.desc.Y"], a * a, DESC)
    for key in ("pop.Y", "pop.W.Y", "pop.V", "pop.V_alt"):
        assert_absent(snw[key], MISSING)
    for f in ("J1", "J2"):
        assert_ok(hnw["pop.zero." + f], 1, ("NO_HITS", "SAMPLING_ZERO"))
        assert_absent(hnw["pop." + f], MISSING)

    # baseline group7 remaining: tiny/unknown/repeat/domain/scope etc
    # duplicate key, illegal probability, negative N, odd S/C quota, unsupported weight, target
    base_c = conflict_batch("none", legal=True)  # all (a,a), valid C m100
    dup = replace(base_c, rows=(replace(base_c.rows[0], key=1),) + base_c.rows[1:])
    sdup = u.summarize(dup)
    assert_absent(sdup["pop.Y"], INVALID)
    assert_absent(u.compare(sdup)["pop.Y"], INVALID)
    for bad_w in (F(11, 10), F(-1, 2), -1, F(3, 2)):
        pp = replace(base_c.plan, w=bad_w)
        assert_absent(u.reference(pp)["pop.Y"], INVALID)
        assert_absent(u.summarize(replace(base_c, plan=pp))["pop.Y"], INVALID)
    for bad_w in (F(1, 3), F(1, 4)):
        pp = replace(base_c.plan, w=bad_w, source="stipulated")
        assert_absent(u.reference(pp)["pop.Y"], OUT)
        assert_absent(u.summarize(replace(base_c, plan=pp))["pop.Y"], OUT)
    for bad_n in (-2, 0):
        pp = replace(base_c.plan, n=bad_n)
        assert_absent(u.reference(pp)["pop.Y"], INVALID)
    for bad_n in (3, 9):
        pp = replace(mk_plan("S", 8, w=F(1, 2)), n=bad_n)
        assert_absent(u.reference(pp)["pop.Y"], INVALID)
    for target in ("physical", "observation", "other"):
        pp = replace(base_c.plan, target=target)
        assert_absent(u.reference(pp)["pop.Y"], OUT, target=target)
        stt = u.summarize(replace(base_c, plan=pp))
        assert_absent(stt["pop.Y"], OUT, target=target)
    # strange design and unsupported grid / condition / I with weight
    assert_absent(u.reference(mk_plan("other", 2, w=F(1, 2)))["pop.Y"], OUT)
    assert_absent(u.reference(u.Plan("I", 2, "other", basis="synthetic"))["other.Y"], OUT)
    assert_absent(u.reference(mk_plan("I", 2, "P0", m=3))["P0.Y"], OUT)
    assert_absent(u.reference(u.Plan("I", 2, "P0", w=F(1, 2),
                                    basis="synthetic", source="stipulated"))["P0.Y"], OUT)
    assert_absent(u.reference(u.Plan("I", 2, "P0", basis="synthetic", unit="kg"))["P0.Y"], CONFLICT)
    assert_absent(u.reference(u.Plan("I", 2, "P0", basis=None))["P0.Y"], MISSING)
    # generate rejects grid/plan/seed/type etc
    assert u.generate(mk_plan("I", 2, "P0", m=3), 1).status == OUT
    assert u.generate(mk_plan("I", 2, "P0"), 1).status == OUT

    # --- 8: two conflict batches, two valid all-miss batches, pool rejection ---
    b0 = conflict_batch("none", r=0)
    b1 = conflict_batch("mixed", r=1)
    h0, h1 = u.compare(u.summarize(b0)), u.compare(u.summarize(b1))
    repc = u.repeat(b0.plan, {0: h0, 1: h1}, 2)
    assert repc.completed == 2 and all(n == 0 for n in repc.available.values())
    assert all(repc.items[item_key(repc, k, "mean")].status == MISSING for k in h0)
    g0 = f4_all_miss_batch("C", r=0)
    g1 = f4_all_miss_batch("C", r=1)
    gh0, gh1 = u.compare(u.summarize(g0)), u.compare(u.summarize(g1))
    repg = u.repeat(g0.plan, {0: gh0, 1: gh1}, 2)
    assert repg.completed == 2 and repg.failed == 0 and repg.unexecuted == 0
    assert all(n == 2 for n in repg.available.values())
    assert_ok(repg.items["pop.mean.Y"], a * a)
    assert_ok(repg.items["pop.mcse2.Y"], 0)
    for f in ("J1", "J2"):
        assert_ok(repg.items["pop.mean.zero." + f], 1)
        assert_ok(repg.items["pop.mcse2.zero." + f], 0)
    # pooling plan / grid / weight / version / seed / field mismatch rejected
    good = conflict_batch("none", legal=True, r=0)
    hg0 = u.compare(u.summarize(good))
    # different grid
    m32plan = mk_plan("C", 4, w=F(1, 2), m=32)
    a32 = F(1, 64)
    rows32 = tuple(
        u.Row(i, g, a32, a32, resp(g, a32, a32), j)
        for j in range(2) for i, g in ((2 * j, "A"), (2 * j + 1, "B"))
    )
    h32 = u.compare(u.summarize(u.Batch(m32plan, rows32, r=1)))
    with pytest.raises(ValueError):
        u.repeat(good.plan, {0: hg0, 1: h32})
    # different weight plan
    w9rows = rows7
    hw9 = u.compare(u.summarize(u.Batch(replace(p7f, w=F(9, 10)), w9rows, r=1)))
    with pytest.raises(ValueError):
        u.repeat(p7f, {0: h7, 1: hw9})
    # different total plan n
    f8 = f4_batch("C", r=1, m=None)
    hf8 = u.compare(u.summarize(f8))
    with pytest.raises(ValueError):
        u.repeat(good.plan, {0: hg0, 1: hf8})
    # different basis/source
    for changes in (dict(basis="other"), dict(source="other")):
        bp = replace(good.plan, **changes)
        # build same rows under changed plan (only plan identity checked by repeat)
        other = u.Batch(bp, good.rows, r=1)
        ho = u.compare(u.summarize(other))
        with pytest.raises(ValueError):
            u.repeat(good.plan, {0: hg0, 1: ho})
    # different version on plan/summary/contribution/targets
    old = "UQ-SAMPLE-01-r2"
    with pytest.raises(ValueError):
        u.summarize(u.Batch(replace(good.plan, version=old), good.rows))
    with pytest.raises(ValueError):
        u.reference(replace(good.plan, version=old))
    with pytest.raises(ValueError):
        u.compare(replace(u.summarize(good), version=old))
    tgoods = u.targets(good.plan)
    with pytest.raises(ValueError):
        u.compare(u.summarize(good), replace(tgoods, version=old))
    hbadver = u.compare(u.summarize(good))
    hbadver.version = old
    with pytest.raises(ValueError):
        u.repeat(good.plan, {0: hbadver}, 2)
    # duplicate seed
    pg = mk_plan("I", 2, "A", m=100)
    bgen0 = u.generate(pg, 12345, r=0)
    bgen1 = u.generate(pg, 12345, r=1)
    hs0 = u.compare(u.summarize(bgen0))
    hs1 = u.compare(u.summarize(bgen1))
    with pytest.raises(ValueError):
        u.repeat(pg, {0: hs0, 1: hs1}, 2)
    # field replacement / non-Contributions rejected
    hrep = u.compare(u.summarize(good))
    hrep["pop.Y"] = u.summarize(good)["pop.desc.Y"]
    with pytest.raises(ValueError):
        u.repeat(good.plan, {0: hrep}, 2)
    with pytest.raises(ValueError):
        u.repeat(good.plan, {0: dict(hg0), 1: hg0}, 2)
    for bad_count in (True, 1, "2", 0, -1):
        with pytest.raises(ValueError):
            u.repeat(good.plan, {}, bad_count)
    # missing field allowed -> field absent reason, incomplete series
    good1 = replace(good, r=1)
    hg1 = u.compare(u.summarize(good1))
    hmiss = u.compare(u.summarize(good))
    del hmiss["pop.Y"]
    repm = u.repeat(good.plan, {0: hmiss, 1: hg1}, 2)
    assert repm.completed == 2
    assert repm.available["pop.Y"] == 1
    assert repm.series["pop.Y"][0].reason == "field absent"
    assert_absent(repm.items["pop.mean.Y"], MISSING)


def item_key(rep, key, op):
    g, metric = key.split(".", 1)
    return g + "." + op + "." + metric


# ---------------------------------------------------------------------------
# Group 8: replay, repeat failure/omission, isolation, historical read-only


def independent_replay(i):
    """Replay from the brief's integer stream definition; returns rows, draws, stats."""
    m = 32 if i == 10 else 100
    seed = 1700000 + 10000 * i
    rng = random.Random(seed)
    draws = []

    def draw(n):
        v = rng.randrange(n)
        draws.append(v)
        return v

    def coord():
        sx = draw(2)
        lx = draw(m)
        sz = draw(2)
        lz = draw(m)
        x = F((1 if sx else -1) * (2 * lx + 1), 2 * m)
        z = F((1 if sz else -1) * (2 * lz + 1), 2 * m)
        return x, z

    rows = []
    if i in (0, 1, 2, 3, 10):
        cond = {0: "P0", 1: "P1", 2: "A", 3: "B", 10: "A"}[i]
        for k in range(100):
            x, z = coord()
            rows.append((cond, len(rows), x, z, resp(cond, x, z), None))
    elif i in (4, 5):
        thr = 5 if i == 4 else 9
        for k in range(100):
            digit = draw(10)
            g = "A" if digit < thr else "B"
            x, z = coord()
            rows.append((g, len(rows), x, z, resp(g, x, z), None))
    elif i in (6, 7):
        for k in range(100):
            g = "A" if k < 50 else "B"
            x, z = coord()
            rows.append((g, len(rows), x, z, resp(g, x, z), None))
    elif i in (8, 9):
        for pair in range(50):
            x, z = coord()
            for g in ("A", "B"):
                rows.append((g, len(rows), x, z, resp(g, x, z), pair))
    return seed, tuple(draws), tuple(rows)


def test_group_8_replay_repeat_isolation_and_history():
    before = random.getstate()
    config_expect = [
        ("I", "P0", None, 100, 100), ("I", "P1", None, 100, 100),
        ("I", "A", None, 100, 100), ("I", "B", None, 100, 100),
        ("M", None, F(1, 2), 100, 100), ("M", None, F(9, 10), 100, 100),
        ("S", None, F(1, 2), 100, 100), ("S", None, F(9, 10), 100, 100),
        ("C", None, F(1, 2), 100, 50), ("C", None, F(9, 10), 100, 50),
        ("I", "A", None, 32, 100),
    ]
    # seeds and budgets for all 11*3*100 planned cells
    seeds = set()
    budget = 0
    for i, j, r in product(range(11), range(3), range(100)):
        seed = u.seed_for(i, j, r)
        assert type(seed) is int and seed == 1700000 + 10000 * i + 1000 * j + r
        seeds.add(seed)
        p = u.cell(i, j)
        budget += p.n
    assert len(seeds) == 3300 and budget == 2310000
    for i, j in product(range(11), range(3)):
        p = u.cell(i, j)
        design, cond, w, m, units = config_expect[i]
        assert p.design == design and p.condition == cond and p.w == w
        assert p.m == m and p.n == (100, 400, 1600)[j]
        assert p.version == u.VERSION and p.unit == "1" and p.target == "simulation"
        assert p.support_ok is True and p.partition_ok is True
        assert p.dependent is False and p.shared is False
        assert type(p.basis) is str and p.basis
        if w is None:
            assert p.source is None
        else:
            assert type(p.source) is str and p.source
    # threshold adjacent labels
    for w, digit in ((F(1, 2), 5), (F(9, 10), 9)):
        assert u.label(w, digit - 1) == "A"
        assert u.label(w, digit) == "B"
    # replay only j=r=0 for each i
    for i in range(11):
        design, cond, w, m, units = config_expect[i]
        p = u.cell(i, 0)
        seed = u.seed_for(i, 0, 0)
        b = u.generate(p, seed)
        exp_seed, exp_draws, exp_rows = independent_replay(i)
        assert seed == exp_seed
        assert b.r == 0 and b.seed == seed and b.plan == p
        assert b.draws == exp_draws
        assert len(b.draws) == len(exp_draws)
        assert all(type(v) is int for v in b.draws)
        assert len(b.rows) == len(exp_rows) == (100 if design != "C" else 100)
        keys = [r.key for r in b.rows]
        assert all(type(k) is int and k >= 0 for k in keys) and len(set(keys)) == len(keys)
        for got, exp in zip(b.rows, exp_rows, strict=True):
            assert (got.group, got.x, got.z, got.y, got.pair) == (
                exp[0], exp[2], exp[3], exp[4], exp[5])
            assert all(type(v) in (int, F) for v in (got.x, got.z, got.y))
        # independent batch statistics
        s = u.summarize(b)
        assert_ok(s["batch.units"], units)
        ys = [F(r[4]) for r in exp_rows]
        scope = cond if design == "I" else "pop"
        assert_ok(s[scope + ".desc.Y"], avg(ys), DESC)
        if design in ("I", "M"):
            assert_ok(s[scope + ".Y"], avg(ys))
            assert_ok(s[scope + ".V"], svar(ys))
        else:
            ays = [F(r[4]) for r in exp_rows if r[0] == "A"]
            bys = [F(r[4]) for r in exp_rows if r[0] == "B"]
            ma, mb = avg(ays), avg(bys)
            assert_ok(s["A.Y"], ma)
            assert_ok(s["B.Y"], mb)
            assert_ok(s["pop.desc.Y"], (ma + mb) / 2, DESC)
            assert_ok(s["pop.Y"], w * ma + (1 - w) * mb)
            assert_ok(s["D.Y"], mb - ma)
            assert_ok(s["A.V"], svar(ays))
            assert_ok(s["B.V"], svar(bys))
            k = 50
            va, vb = svar(ays), svar(bys)
            cov = 0 if design == "S" else scov(ays, bys)
            wm = (w * w * va + (1 - w) ** 2 * vb + 2 * w * (1 - w) * cov) / k
            wd = (va + vb - 2 * cov) / k
            diff = mb - ma
            correction = diff * diff - wd
            flags = ("NEGATIVE_CORRECTION",) if correction < 0 else ()
            assert_ok(s["D.W.Y"], wd)
            assert_ok(s["D.correction"], correction, flags)
            popv = (w * avg([v * v for v in ays]) +
                    (1 - w) * avg([v * v for v in bys]) -
                    (w * ma + (1 - w) * mb) ** 2 + wm)
            assert_ok(s["pop.V"], popv, flags)
            assert_ok(s["pop.V_alt"], popv, flags)
            if design == "C":
                assert_ok(s["pair.cov.Y"], cov)
            else:
                assert_ok(s["pair.cov.Y"], 0, ("DESIGN_ZERO",))
        # compare H errors/squares against independent exact law
        h = u.compare(s)
        cont = expected_reference(design, cond, w, None, 100)
        grid = expected_reference(design, cond, w, m, 100)
        for g in scopes_for(design, cond):
            for f in (("Y",) if cond in ("P0", "P1") else FIELDS):
                key = g + "." + f
                sample_val = s[key].value
                for name, law in (("continuous", cont), ("grid", grid)):
                    if sample_val is None or law[key]["status"] != OK:
                        continue
                    e = sample_val - law[key]["value"]
                    assert_ok(h[g + "." + name + ".error." + f], e)
                    assert_ok(h[g + "." + name + ".square." + f], e * e)
    assert random.getstate() == before

    # P0 two-batch repeat, failure, unexecuted, missing field
    pa = mk_plan("I", 2, "P0")
    b0 = u.Batch(pa, (mk_row(0, "P0", F(0), F(0)), mk_row(1, "P0", F(0), F(0))), r=0)
    b1 = u.Batch(pa, (mk_row(0, "P0", F(1), F(0)), mk_row(1, "P0", F(1), F(0))), r=1)
    h0 = u.compare(u.summarize(b0))
    h1 = u.compare(u.summarize(b1))
    rep = u.repeat(pa, {0: h0, 1: h1}, 2)
    assert (rep.planned, rep.completed, rep.failed, rep.unexecuted) == (2, 2, 0, 0)
    for key, val in (
        ("P0.mean.Y", F(1, 2)),
        ("P0.mean.continuous.error.Y", F(1, 6)),
        ("P0.mean.continuous.square.Y", F(5, 18)),
        ("P0.mean.W.Y", 0),
        ("P0.mcse2.Y", F(1, 4)),
        ("P0.mcse2.continuous.square.Y", F(1, 36)),
    ):
        assert_ok(rep.items[key], val)
    assert_ok(rep.items[item_key(rep, "P0.Y", "mean")], F(1, 2))
    # failure and unexecuted
    for failed in (True, False):
        det = {0: h0}
        if failed:
            det[1] = "synthetic failure"
        r = u.repeat(pa, det, 2)
        assert r.completed == 1 and r.failed == int(failed) and r.unexecuted == int(not failed)
        assert r.available["P0.Y"] == 1
        assert_absent(r.items["P0.mean.Y"], MISSING)
        assert_absent(r.items["P0.mcse2.Y"], MISSING)
        assert r.series["P0.Y"][1].reason == (
            "failed: synthetic failure" if failed else "unexecuted")
        assert r.series["P0.Y"][1].status == MISSING
    # missing field
    det = {0: h0, 1: h1}
    del det[1]["P0.W.Y"]
    r = u.repeat(pa, det, 2)
    assert r.completed == 2 and r.available["P0.W.Y"] == 1 and r.available["P0.Y"] == 2
    assert r.series["P0.W.Y"][1].reason == "field absent"
    assert_absent(r.items["P0.mean.W.Y"], MISSING)
    assert_ok(r.items["P0.mean.Y"], F(1, 2))

    # historical 33-cell archive read-only (no example driver / no new runs)
    archive = ROOT / "examples" / "UQ-SAMPLE-01-r2-dev01"
    manifest = json.loads((archive / "manifest.json").read_text(encoding="utf-8"))
    ledger = json.loads((archive / "ledger.json").read_text(encoding="utf-8"))
    assert manifest["task"] == "UQ-SAMPLE-01-r2-dev01"
    assert manifest["target"] == "simulation" and manifest["unit"] == "1"
    for name, rel in (("sample.py", ROOT / "src/sciuq/sample.py"),
                      ("uq_sample_01_r2.py", ROOT / "examples/uq_sample_01_r2.py")):
        assert manifest["sha256"][name] == sha256(rel.read_bytes()).hexdigest()
    assert len(manifest["plans"]) == len(ledger["cells"]) == 33
    total = ledger["total"]
    assert (total["planned"], total["completed"], total["failed"], total["unexecuted"],
            total["units"], total["batches_planned"], total["batches_completed"],
            total["batches_failed"], total["batches_unexecuted"], total["cells"],
            total["min_available"], total["global_random_unchanged"]) == (
        2310000, 2310000, 0, 0, 2100000, 3300, 3300, 0, 0, 33, 100, True)
    assert total["negative_corrections"] == 183 and total["single_group_draws"] == 0

    def parse_frac(text):
        if text.startswith("-"):
            sign = -1
            text = text[1:]
        else:
            sign = 1
        v = 0
        for k in range(0, len(text), 500):
            ch = text[k:k + 500]
            v = v * 10 ** len(ch) + int(ch)
        return sign * v

    def parse_val(val):
        if type(val) is int:
            return val
        if isinstance(val, str):
            if "/" in val:
                a, b = val.split("/")
                return F(parse_frac(a), parse_frac(b))
            return int(val)
        raise TypeError(val)

    def parse_record(record):
        if isinstance(record, list):
            val, status, reason, tags = record
            return status, None if val is None else parse_val(val), tuple(tags)
        if record is None:
            return OUT, None, ()
        return OK, parse_val(record), ()

    def iter_lines(name):
        with (archive / name).open(encoding="utf-8") as fp:
            for line in fp:
                yield json.loads(line)

    starts = iter(iter_lines("starts.jsonl"))
    batches = iter(iter_lines("batches.jsonl"))
    cells = iter(iter_lines("cells.jsonl"))
    start_count = batch_count = cell_count = 0
    for index, (i, j) in enumerate(product(range(11), range(3))):
        design, cond, w, m_base, units_base = config_expect[i]
        n = (100, 400, 1600)[j]
        m = 32 if i == 10 else 100
        units = n // 2 if design == "C" else n
        entry = manifest["plans"][index]
        assert (entry["i"], entry["j"], entry["independent_units"]) == (i, j, units)
        assert entry["model"] == ("P-v1" if cond in ("P0", "P1") else "T-v1")
        groups = (cond,) if cond in UNITS else ("A", "B")
        assert entry["groups"] == {g: u.SUPPORT[g] for g in groups}
        pp = entry["plan"]
        assert (pp["design"], pp["n"], pp["condition"], pp["w"], pp["m"]) == (
            design, n, cond, str(w) if w else None, m)
        assert pp["unit"] == "1" and pp["target"] == "simulation"
        assert pp["support_ok"] and pp["partition_ok"] and not pp["dependent"] and not pp["shared"]
        exp_seeds = [1700000 + 10000 * i + 1000 * j + r for r in range(100)]
        assert entry["seeds"] == exp_seeds
        diagnostics = Counter()
        batch_keys = None
        for r, seed in enumerate(exp_seeds):
            start = next(starts)
            batch = next(batches)
            start_count += 1
            batch_count += 1
            assert start == dict(i=i, j=j, r=r, seed=seed)
            assert all(batch[k] == v for k, v in start.items())
            assert (batch["planned"], batch["completed"], batch["units"]) == (n, n, units)
            assert batch["state"] == "COMPLETE" and not batch["failures"]
            assert batch["failed"] == batch["unexecuted"] == 0
            assert set(batch["counts"]) == set(groups)
            assert sum(batch["counts"].values()) == n
            if design in ("S", "C"):
                assert batch["counts"] == {"A": n // 2, "B": n // 2}
            # parse H tags only for diagnostics counts
            for key, rec in batch["H"].items():
                if isinstance(rec, list):
                    status, val, tags = parse_record(rec)
                    if status == OK:
                        for tag in tags:
                            diagnostics[key + ":" + tag] += 1
            if batch_keys is None:
                batch_keys = set(batch["H"])
            else:
                assert set(batch["H"]) == batch_keys
            assert len(batch["H"]) > 0
        cell = next(cells)
        cell_count += 1
        rec = dict(i=i, j=j, planned=n * 100, completed=n * 100, failed=0, unexecuted=0,
                   units=units * 100, batches_planned=100, batches_completed=100,
                   batches_failed=0, batches_unexecuted=0, min_available=100,
                   negative_corrections=diagnostics["pop.V:NEGATIVE_CORRECTION"],
                   single_group_draws=diagnostics["pop.Y:SINGLE_GROUP_DRAW"])
        assert ledger["cells"][index] == rec
        assert all(cell[k] == v for k, v in rec.items())
        assert cell["flags"] == dict(diagnostics)
        assert set(cell["available"]) == set(batch_keys) and set(cell["available"].values()) == {100}
        # independent target check for stored continuous / grid / decomposition
        exp_cont = expected_reference(design, cond, w, None, n)
        exp_grid = expected_reference(design, cond, w, m, n)
        exp_dec = expected_decomposition(design, cond, w, m, n)
        for name, exp in (("continuous", exp_cont), ("grid", exp_grid),
                          ("decomposition", exp_dec)):
            stored = cell[name]
            assert set(stored) == set(exp)
            for key, rec_st in stored.items():
                status, val, tags = parse_record(rec_st)
                e = exp[key]
                if e["status"] == OK:
                    assert status == OK and val == e["value"], (i, j, name, key)
                else:
                    assert status == e["status"] and val is None
    assert next(starts, None) is None and next(batches, None) is None and next(cells, None) is None
    assert (start_count, batch_count, cell_count) == (3300, 3300, 33)
