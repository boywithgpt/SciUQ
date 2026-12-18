"""Developer checks, r3 §4 + r2 §6. No experiment entry point is imported."""

from collections import Counter, defaultdict
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction as F
from functools import cache
from hashlib import sha256
from itertools import product
import json
from math import comb
from pathlib import Path
import random

import pytest

from src.sciuq import sample_r3 as u


W = (F(1, 2), F(9, 10))
Q = {"A": F(1, 100), "B": F(1, 25)}
SUPPORT = {"P0": "[0,1]", "P1": "[-1/4,2]", "A": "[0,1] U [2,3]", "B": "[0,1] U [2,3]"}
EVENTS = ("J1", "J2")
FIELDS = ("Y", *EVENTS)
P3 = ((0, 0), (W[0], 0), (1, 0))
F4 = ((0, 0), (W[0], 1), (1, F(49, 50)), (1, 1))
VERSION = "UQ-SAMPLE-01-r3"
BAD, OUT, CONFLICT, MISS = "INVALID_DOMAIN", "OUT_OF_SCOPE", "INCOMPATIBLE", "MISSING_EVIDENCE"
DESC = ("DESCRIPTIVE_ONLY",)
CONFIG = (("P0", None), ("P1", None), ("A", None), ("B", None),
          *product(("M", "S", "C"), W), ("A", None))


def plan(d, n, w=None, m=None):
    if d in SUPPORT:
        return u.Plan("I", n, d, m=m, basis="synthetic")
    return u.Plan(d, n, w=w, m=m, basis="synthetic", source="stipulated")


def row(i, g, x, z, pair=None):
    y = x*x+(2*int(abs(z) > 1-Q[g]) if g in Q else x*z*int(g == "P1"))
    return u.Row(i, g, x, z, y, pair)


def batch(d, coords=F4, w=W[0], m=None, labels=None):
    groups = ("A", "B") if d in ("S", "C") else (d,)
    rows = []
    for g in groups:
        for j, (x, z) in enumerate(coords):
            rows.append(row(len(rows), labels[j] if labels else g, x, z,
                            j if d == "C" else None))
    return u.Batch(plan(d, len(rows), w if d not in SUPPORT else None, m), tuple(rows))


def change(b, **kwargs):
    return replace(b, plan=replace(b.plan, **kwargs))


def alter(b, i, **kwargs):
    rows = list(b.rows)
    rows[i] = replace(rows[i], **kwargs)
    return replace(b, rows=tuple(rows))


def check(obj, key, value, flags=None, unit="1"):
    item = obj[key]
    assert (item.condition, item.metric) == tuple(key.split(".", 1))
    assert (item.version, item.target, item.unit) == (VERSION, "simulation", unit)
    assert (item.status, item.reason) == ("OK", "")
    assert type(item.value) in (int, F) and item.value == value, (key, item, value)
    if flags is not None:
        assert item.flags == flags
    if item.metric.startswith(("K.", "zero.")) or key in ("batch.units", "pair.n"):
        assert type(item.value) is int


def absent(obj, status, *keys, target="simulation"):
    for key in keys:
        a = obj[key]
        assert (a.condition, a.metric) == tuple(key.split(".", 1))
        assert (a.target, a.version) == (target, VERSION)
        assert a.status == status and a.reason and a.value is None and not a.flags, (key, a)


def metadata(b, s):
    p, meta = b.plan, b.metadata
    groups = (p.condition,) if p.condition else ("A", "B")
    assert meta == s.metadata and meta["plan"] == s.plan == p
    assert s.version == p.version == meta["version"] == VERSION
    assert meta["model"] == ("P-v1" if p.condition in ("P0", "P1") else "T-v1")
    assert meta["groups"] == {g: SUPPORT[g] for g in groups}
    assert (meta["target"], meta["unit"]) == (p.target, p.unit)
    assert (meta["planned"], meta["completed"]) == (p.n, len(b.rows))
    assert meta["counts"] == s.counts == {g: sum(a.group == g for a in b.rows) for g in groups}
    assert meta["batch"] == s.r == b.r and meta["seed"] == s.seed == b.seed
    assert meta["failures"] == s.failures == b.failures
    assert meta["stream"] == ("fixture" if b.seed is None else "local Random")
    assert meta["law"] == ("grid" if p.m else "non-grid fixture")
    for key, item in s.items.items():
        assert item.unit == (p.unit if item.metric == "desc.Y" else "1")
        if item.status != "OK":
            absent(s, item.status, key, target=p.target)
        else:
            check(s, key, item.value, unit=item.unit)


def avg(xs):
    return F(sum(xs), len(xs))


def var(xs):
    a = avg(xs)
    return sum((x-a)**2 for x in xs)/(len(xs)-1)


@cache
def moments(m):
    """Independent raw moments, event masses and common-input difference moments."""
    raw, prob, delta2 = {}, {}, {}
    if m is None:
        for g in ("P0", "P1"):
            raw[g] = [sum(F(comb(j, l)*int(g == "P1")**l, (2*j-l+1)*(l+1))
                          for l in range(0, j+1, 2)) for j in range(5)]
        for g, q in Q.items():
            raw[g] = [sum(F(comb(j, l)*2**l, 2*(j-l)+1)*(q if l else 1)
                          for l in range(j+1)) for j in range(5)]
            prob[g, "J1"], prob[g, "J2"] = q, q/2
        # Difference on the band 0.96 < |Z| <= 0.99; J2 also needs |X|>1/2.
        band = F(3, 100)
        delta2 = {"Y": 4*band, "J1": band, "J2": band/2}
    else:
        d, scale = 2*m, (2*m)**2
        sums = {g: [0]*5 for g in SUPPORT}
        hits, diff = Counter(), Counter()
        for x, z in product(range(1-d, d, 2), repeat=2):
            y = {"P0": x*x, "P1": x*(x+z)}
            for g, cutoff in (("A", 99), ("B", 96)):
                y[g] = x*x+2*scale*int(100*abs(z) > cutoff*d)
            for g in SUPPORT:
                for j in range(5):
                    sums[g][j] += y[g]**j
            diff["Y"] += (y["B"]-y["A"])**2
            for f, a, b in (("J1", 2, 3), ("J2", 4, 9)):
                left, right = (int(a*y[g] > b*scale) for g in Q)
                hits["A", f] += left
                hits["B", f] += right
                diff[f] += (right-left)**2
        raw = {g: [F(v, scale**(j+1)) for j, v in enumerate(sums[g])] for g in SUPPORT}
        prob = {key: F(v, scale) for key, v in hits.items()}
        delta2 = {f: F(diff[f], scale**(3 if f == "Y" else 1)) for f in FIELDS}
    return raw, prob, delta2


def law(d, n, w, m):
    raw, prob, delta2 = moments(m)
    fixed = d in ("S", "C")
    size = n//2 if fixed else n
    out = {"batch.units": size if d == "C" else n}
    scopes = ("A", "B", "pop") if fixed else (d if d in SUPPORT else "pop",)
    for g in scopes:
        r = ([w*x+(1-w)*y for x, y in zip(raw["A"], raw["B"])] if g == "pop" else raw[g])
        mu, v = r[1], r[2]-r[1]**2
        fourth = sum(comb(4, j)*r[j]*(-mu)**(4-j) for j in range(5))
        out[g+".Y"], out[g+".V"], out[g+".m4"] = mu, v, fourth
        if fixed and g == "pop":
            out["pop.W.V"] = None
        else:
            wv = (fourth-v*v)/size+2*v*v/(size*(size-1))
            if size == 2:
                assert v == sum(comb(2, j)*r[j]*r[2-j]*(-1)**j for j in range(3))/2
                assert wv == sum(comb(4, j)*r[j]*r[4-j]*(-1)**j for j in range(5))/4-v*v
            out[g+".W.V"], out[g+".W.Y"] = wv, v/size
        if g in ("A", "B", "pop"):
            for f in EVENTS:
                p = w*prob["A", f]+(1-w)*prob["B", f] if g == "pop" else prob[g, f]
                out[g+"."+f] = p
                if not (fixed and g == "pop"):
                    out[g+".W."+f] = p*(1-p)/size
                    out[g+".miss."+f] = (1-p)**size
    if fixed:
        for f in FIELDS:
            a, b = (out[g+"."+f] for g in Q)
            va, vb = (out[g+".W."+f]*size for g in Q)
            vd = delta2[f]-(b-a)**2 if d == "C" else va+vb
            out["pair.cov."+f] = (va+vb-vd)/2
            out["D."+f], out["D.W."+f] = b-a, vd/size
            out["pop.W."+f] = (w*va+(1-w)*vb-w*(1-w)*vd)/size
            if f in EVENTS:
                out["pop.miss."+f] = (1-b)**size*(1 if d == "C" else (1-a)**size)
    return out


def decomposition(cont, grid):
    out = {}
    for key, value in grid.items():
        g, f = key.split(".", 1)
        if f not in (*FIELDS, "V"):
            continue
        bias, w = value-cont[key], grid[g+".W."+f]
        out[g+".grid_bias."+f] = bias
        out[g+".mse_cont."+f] = None if w is None else w+bias**2
    return out


def check_law(actual, expected):
    assert actual.keys() == expected.keys()
    for key, x in expected.items():
        if x is None:
            absent(actual, OUT, key)
        else:
            check(actual, key, x, ())


@pytest.mark.parametrize("d,w", CONFIG[:6])
def test_1_continuous(d, w):
    refs = {}
    for n in (2, 100, 400):
        refs[n] = u.reference(plan(d, n, w))
        check_law(refs[n], law(d, n, w, None))
    g = d if d != "M" else "pop"
    assert refs[100][g+".V"] == refs[400][g+".V"]
    assert refs[100][g+".W.Y"].value == 4*refs[400][g+".W.Y"].value
    if d == "P0":
        check(refs[2], "P0.V", F(4, 45))
        check(refs[2], "P0.m4", F(16, 945))
    if d == "P1":
        check(refs[2], "P1.V", F(1, 5))
        check(refs[2], "P1.m4", F(709, 4725))
    if d == "A":
        check(refs[2], "A.m4", F(16, 945)+F(1092597, 6250000))


def test_2_exact():
    b = batch("P0", P3)
    s = u.summarize(b)
    metadata(b, s)
    check(s, "P0.Y", F(5, 12))
    check(s, "P0.V", F(13, 48))
    check(s, "P0.W.Y", F(13, 144))
    absent(s, OUT, "P0.J1", "P0.J2", "P0.K.J1", "P0.zero.J2")
    assert s == u.summarize(replace(b, rows=b.rows[::-1]))
    check(u.summarize(batch("P0", [(1, 0)]*2)), "P0.V", 0)
    s = u.summarize(batch("P0", [(1, 0)]))
    check(s, "P0.Y", 1)
    absent(s, MISS, "P0.V", "P0.W.Y")
    ref = u.reference(s.plan)
    check(ref, "P0.W.Y", F(4, 45))
    absent(ref, MISS, "P0.W.V")
    a, b = (batch("M", [(0, 0), (1, 1)]*50, w, labels="AB"*50)
            for w in (F(9, 10), F(18, 20)))
    check(u.summarize(a), "pop.Y", F(3, 2))
    assert u.summarize(a) == u.summarize(b)
    assert u.targets(a.plan) == u.targets(b.plan)
    assert u.compare(u.summarize(a)) == u.compare(u.summarize(b))


def test_2_ordered_pairs():
    inputs = list(product([F(i, 4) for i in (-3, -1, 1, 3)], repeat=2))
    check(u.summarize(batch("P0", inputs, m=2)), "P0.V", F(1, 15))
    values, diagonal = [], 0
    for a, b in product(inputs, repeat=2):
        fixture = batch("P0", (a, b), m=2)
        assert [r.key for r in fixture.rows] == [0, 1]
        diagonal += int(a == b)
        s = u.summarize(fixture)
        metadata(fixture, s)
        x, y = a[0]**2, b[0]**2
        check(s, "P0.Y", (x+y)/2)
        check(s, "P0.V", (x-y)**2/2)
        check(s, "P0.W.Y", (x-y)**2/4)
        values.append(s["P0.V"].value)
    assert (len(values), diagonal) == (256, 16)
    assert Counter(values) == {0: 128, F(1, 8): 128}
    assert avg(values) == F(1, 16)
    assert avg([(v-F(1, 16))**2 for v in values]) == F(1, 256)
    p = plan("P0", 2, m=2)
    check(u.reference(p), "P0.V", F(1, 16))
    check(u.reference(p), "P0.W.V", F(1, 256))
    rejected = u.generate(p, 1)
    assert rejected.status == OUT and rejected.value is None and rejected.reason


@pytest.mark.parametrize("bad", [0.0, 0.9, True, "0", Decimal("0.9")])
def test_2_types(bad):
    b = batch("C")
    for field in ("x", "z", "y", "key", "pair"):
        absent(u.summarize(alter(b, 0, **{field: bad})), BAD, "pop.Y", "D.Y")
    for field in ("r", "seed"):
        absent(u.summarize(replace(b, **{field: bad})), BAD, "batch.units", "pop.Y")
    for field in ("n", "m", "w"):
        p = replace(b.plan, **{field: bad})
        absent(u.reference(p), BAD, "pop.Y", "pop.W.J2")
        absent(u.summarize(replace(b, plan=p)), BAD, "pop.V", "pop.J1")
    assert u.generate(plan("A", 2, m=32), bad).status == BAD
    for call in (lambda: u.response("A", bad, 0), lambda: u.events(bad),
                 lambda: u.zero_reason(miss=bad), lambda: u.label(W[0], bad)):
        with pytest.raises(ValueError):
            call()


@pytest.mark.parametrize("g", ["A", "B"])
def test_3_strict(g):
    coords = [(0, 0), (1, 1-Q[g]), (W[0], 1), (1, 1)]
    b = batch(g, coords)
    expected = [(0, 0, 0), (1, 0, 0), (F(9, 4), 1, 0), (3, 1, 1)]
    for a, result in zip(b.rows, expected, strict=True):
        assert a.y == u.response(g, a.x, a.z) == result[0]
        assert (a.y, *u.events(a.y)) == result
        assert all(type(v) is int for v in u.events(a.y))
    s = u.summarize(b)
    for f, k in zip(EVENTS, (2, 1)):
        check(s, g+".K."+f, k, ())
        check(s, g+"."+f, F(k, 4))
        check(s, g+".W."+f, F(k*(4-k), 48))
    for points, hit in ((coords[:2], 0), (coords[-1:]*2, 1)):
        s = u.summarize(batch(g, points))
        h = u.compare(s)
        flag = ("ALL_HITS",) if hit else ("NO_HITS",)
        for f in EVENTS:
            check(s, g+".K."+f, 2*hit, flag)
            check(s, g+"."+f, hit)
            check(s, g+".W."+f, 0)
            check(s, g+".zero."+f, 1-hit, flag)
            check(h, g+".zero."+f, 1-hit, flag if hit else flag+("SAMPLING_ZERO",))
    for d, w in ((g, None), ("M", W[0]), ("M", W[1])):
        p = Q[g] if not w else w*Q["A"]+(1-w)*Q["B"]
        for f, rate in zip(EVENTS, (p, p/2)):
            check(u.reference(plan(d, 100, w)), (g if not w else "pop")+".miss."+f,
                  (1-rate)**100)


@pytest.mark.parametrize("m,reason", [(100, "SAMPLING_ZERO"), (32, "GRID_EXCLUSION")])
def test_3_zero(m, reason):
    a = F(1, 2*m)
    for coords in (((a, a), (-a, -a)), ((a, a), (a, a))):
        b = batch("A", coords, m=m)
        assert [r.key for r in b.rows] == [0, 1]
        for r in b.rows:
            assert r.y == a*a and u.events(r.y) == (0, 0)
        hs = {}
        for i in (0, 1):
            s = u.summarize(replace(b, r=i))
            hs[i] = u.compare(s)
            for f in EVENTS:
                check(s, "A.K."+f, 0, ("NO_HITS",))
                check(s, "A.zero."+f, 1, ("NO_HITS",))
                check(hs[i], "A.zero."+f, 1, ("NO_HITS", reason))
                check(hs[i], "A."+f, 0)
                check(hs[i], "A.W."+f, 0)
        rep = u.repeat(b.plan, hs, 2)
        for f, p in zip(EVENTS, (F(1, 100), F(1, 200))):
            assert rep.available["A.zero."+f] == 2
            check(rep.items, "A.mean.zero."+f, 1)
            check(rep.items, "A.mcse2.zero."+f, 0)
            check(rep.items, "A.mean.continuous.error."+f, -p)
            check(rep.items, "A.mean.grid.error."+f, -p if m == 100 else 0)
    assert u.t_support_diagnostic() == "IMPOSSIBLE_EVENT"
    assert u.zero_reason() == "UNRESOLVED"
    with pytest.raises(ValueError):
        u.zero_reason(miss=0)


@pytest.mark.parametrize("d,w", CONFIG[4:10])
def test_4_design(d, w):
    ref = u.reference(plan(d, 100, w))
    check_law(ref, law(d, 100, w, None))
    if d != "M":
        for f, delta in zip(FIELDS, (F(3, 50), F(3, 100), F(3, 200))):
            check(ref, "D."+f, delta)
        if w == W[1]:
            assert F(1, 3)+F(1, 20)-ref["pop.Y"].value == F(3, 125)
            assert F(1, 80)-ref["pop.J2"].value == F(3, 500)


def test_6_grid_matrix():
    counts = Counter()
    for m, (d, w) in product((32, 100), CONFIG[:10]):
        counts["plans"] += 1
        cont, grid = (law(d, 100, w, size) for size in (None, m))
        decomp = decomposition(cont, grid)
        laws = u.targets(plan(d, 100, w, m))
        assert laws.version == VERSION
        check_law(laws.continuous, cont)
        check_law(laws.grid, grid)
        check_law(laws.decomposition, decomp)
        for k, v in decomp.items():
            counts["bias" if ".grid_bias." in k else "blocked" if v is None else "mse"] += 1
        if m == 32 and d in Q:
            check(laws.grid, d+".J1", 0 if d == "A" else F(1, 32))
            if d == "A":
                check(laws.grid, "A.W.J2", 0)
                check(laws.decomposition, "A.mse_cont.J2", F(1, 40000))
                check(laws.grid, "A.m4", law("P0", 100, None, 32)["P0.m4"])
                assert laws.grid["A.m4"].value != cont["A.m4"]
        if m == 100:
            for k in grid:
                if k.endswith(".Y") and k.count(".") == 1 and not k.startswith("D."):
                    check(laws.decomposition, k[:-1]+"grid_bias.Y", -F(1, 120000))
                if k.split(".", 1)[1] in EVENTS:
                    check(laws.grid, k, cont[k])
    assert counts == dict(plans=20, bias=160, mse=152, blocked=8)


def column(rows, f):
    if f == "Y":
        return [F(r.y) for r in rows]
    return [int(r.y > (F(3, 2) if f == "J1" else F(9, 4))) for r in rows]


def hit_flags(k, n):
    return ("NO_HITS",) if k == 0 else ("ALL_HITS",) if k == n else ()


def observed(s, g, f, data):
    k = sum(data)
    flags = hit_flags(k, len(data))
    check(s, g+".K."+f, k, flags)
    check(s, g+".zero."+f, int(k == 0), flags)


def iid(s, g, rows, fields):
    n = len(rows)
    for f in fields:
        xs = column(rows, f)
        check(s, g+".desc."+f, avg(xs), DESC)
        check(s, g+"."+f, avg(xs))
        check(s, g+".W."+f, var(xs)/n)
        if f == "Y":
            check(s, g+".V", var(xs))
            check(s, g+".Y2", avg([x*x for x in xs]))
        else:
            check(s, g+".s2."+f, var(xs))
            observed(s, g, f, xs)


def valid(b):
    p, s = b.plan, u.summarize(b)
    metadata(b, s)
    n, w = p.n, p.w
    units = n//2 if p.design == "C" else n
    assert b.metadata["planned_independent_units"] == units
    check(s, "batch.units", units)
    if p.design in ("I", "M"):
        iid(s, p.condition or "pop", b.rows,
            ("Y",) if p.condition in ("P0", "P1") else FIELDS)
        if p.design == "M":
            absent(s, OUT, "D.Y", "D.J1", "D.J2", "pair.n")
        return s
    k = n//2
    groups = {g: [r for r in b.rows if r.group == g] for g in Q}
    for g in Q:
        iid(s, g, groups[g], FIELDS)
    if p.design == "C":
        for rs in groups.values():
            rs.sort(key=lambda r: r.pair)
        assert s.pairs == {a.pair: (a.key, z.key) for a, z in zip(*groups.values())}
        check(s, "pair.n", k)
    else:
        assert s.pairs is None
        absent(s, OUT, "pair.n")
    for f in FIELDS:
        a, z = (column(rs, f) for rs in groups.values())
        target, delta = w*avg(a)+(1-w)*avg(z), avg(z)-avg(a)
        if p.design == "C":
            wm = var([w*x+(1-w)*y for x, y in zip(a, z)])/k
            wd = var([y-x for x, y in zip(a, z)])/k
            cov = (sum(x*y for x, y in zip(a, z))-k*avg(a)*avg(z))/(k-1)
            check(s, "pair.cov."+f, cov, ())
        else:
            wm = (w*w*var(a)+(1-w)**2*var(z))/k
            wd = (var(a)+var(z))/k
            check(s, "pair.cov."+f, 0, ("DESIGN_ZERO",))
        check(s, "pop.desc."+f, avg(a+z), DESC)
        check(s, "pop."+f, target)
        check(s, "D."+f, delta)
        check(s, "pop.W."+f, wm)
        check(s, "D.W."+f, wd)
        if f in EVENTS:
            observed(s, "pop", f, a+z)
        else:
            correction = delta**2-wd
            flags = ("NEGATIVE_CORRECTION",) if correction < 0 else ()
            first = w*avg([x*x for x in a])+(1-w)*avg([x*x for x in z])-target**2+wm
            second = w*var(a)+(1-w)*var(z)+w*(1-w)*correction
            assert first == second
            check(s, "D.correction", correction, flags)
            check(s, "pop.V", first, flags)
            check(s, "pop.V_alt", second, flags)
    return s


@pytest.mark.parametrize("d,w", CONFIG[6:10])
def test_5_f4(d, w):
    b = batch(d, w=w)
    s = valid(b)
    assert s == valid(replace(b, rows=b.rows[:4]+b.rows[4:][::-1]))
    check(s, "pop.desc.Y", F(29, 16), DESC)
    check(s, "D.Y", W[0])
    if w == W[1]:
        assert s["pop.Y"].value != F(29, 16)
    elif d == "C":
        check(s, "pop.Y", F(29, 16))
        check(s, "pair.cov.Y", F(89, 64))
        check(s, "pop.W.Y", F(105, 256))
        check(s, "D.W.Y", F(1, 4))
        check(s, "pop.V", F(121, 64))
    else:
        check(s, "pop.W.Y", F(121, 512))
        check(s, "pop.V", F(879, 512))
        check(s, "D.correction", -F(89, 128), ("NEGATIVE_CORRECTION",))


def pipeline(b):
    s = u.summarize(b)
    metadata(b, s)
    h = u.compare(s, u.targets(b.plan))
    assert (h.plan, h.r, h.seed, h.version, h.failures) == (b.plan, b.r, b.seed, VERSION, b.failures)
    for key, item in h.items():
        assert item.unit == "1" and "DESCRIPTIVE_ONLY" not in item.flags
        if item.status != "OK":
            absent(h, item.status, key, target=b.plan.target)
        else:
            check(h, key, item.value)
    return s, h


def blocked(s, h, status, groups, fields=FIELDS):
    for g in groups:
        for f in (*fields, *(() if g == "D" else ("V",))):
            key = g+"."+f
            absent(s, status, key)
            absent(h, status, key, *(g+"."+name+"."+op+"."+f
                                     for name, op in product(("continuous", "grid"),
                                                             ("error", "square"))))
            if f in fields:
                absent(s, status, g+".W."+f)
                absent(h, status, g+".W."+f)
            if f in EVENTS and g != "D":
                absent(s, status, g+".zero."+f)
                absent(h, status, g+".zero."+f)


def combine(a, b):
    hs = {i: pipeline(replace(v, r=i))[1] for i, v in enumerate((a, b))}
    rep = u.repeat(a.plan, hs, 2)
    assert (rep.planned, rep.completed, rep.failed, rep.unexecuted) == (2, 2, 0, 0)
    assert rep.version == VERSION and rep.plan == a.plan and rep.details == hs
    assert rep.available.keys() == rep.series.keys() == hs[0].keys() == hs[1].keys()
    for key, n in rep.available.items():
        assert rep.series[key] == {i: h[key] for i, h in hs.items()}
        g, metric = key.split(".", 1)
        mean, mc = (g+"."+op+"."+metric for op in ("mean", "mcse2"))
        xs = [h[key].value for h in hs.values() if h[key].status == "OK"]
        assert type(n) is int and n == len(xs)
        if n == 2:
            check(rep.items, mean, avg(xs))
            check(rep.items, mc, (xs[0]-xs[1])**2*F(1, 4))
        else:
            absent(rep.items, MISS, mean, mc)
    return rep


@pytest.mark.parametrize("d,cut", tuple(product(("S", "C"), (1, 4, 50))))
def test_7a_8_partial(d, cut):
    full = batch(d, F4 if cut != 50 else [(0, 0)]*50)
    b = replace(full, rows=full.rows[:-cut])
    s, h = pipeline(b)
    k = 4 if cut != 50 else 50
    assert s.plan.n == 2*k and s.counts == {"A": k, "B": k-cut}
    iid(s, "A", b.rows[:k], FIELDS)
    blocked(s, h, MISS, ("B", "pop", "D"))
    absent(s, MISS, "batch.units", "pop.K.J1", "pop.K.J2", "pop.V_alt",
           "D.correction", *("pair.cov."+f for f in FIELDS))
    if d == "C":
        absent(s, MISS, "pair.n")
        assert s.pairs is None
    rep = combine(b, full)
    for key, n in rep.available.items():
        assert n == (0 if ".grid." in key else 2 if key.startswith("A.") else 1)
        if not key.startswith("A."):
            absent(h, MISS, key)


@pytest.mark.parametrize("d", ["S", "C"])
def test_7b_levels(d):
    b = batch(d)
    base = valid(b)
    for changes, state in ((dict(w=None), MISS), (dict(source=None), MISS),
                           (dict(partition_ok=False), CONFLICT), (dict(partition_ok=None), MISS),
                           (dict(w=F(1, 3)), OUT), (dict(w=-1), BAD), (dict(w=F(11, 10)), BAD)):
        s, h = pipeline(change(b, **changes))
        assert s.pairs == base.pairs
        for key in base.items:
            if not key.startswith("pop.") or key.startswith(("pop.K.", "pop.zero.")):
                assert s[key] == base[key]
        for f in (*FIELDS, "V"):
            absent(s, state, "pop."+f)
            absent(h, state, "pop."+f, "pop.continuous.error."+f, "pop.continuous.square."+f)
        absent(s, state, "pop.V_alt")
        for f in FIELDS:
            absent(h, state, "pop.W."+f)
            absent(s, state, "pop.W."+f)
            check(h, "D."+f, base["D."+f].value)
            check(h, "D.W."+f, base["D.W."+f].value)
        for f in EVENTS:
            check(h, "pop.zero."+f, 0, ())
    for changes in (dict(basis=None), dict(design=None), dict(design="unknown"),
                    dict(design="nominal")):
        s, h = pipeline(change(b, **changes))
        blocked(s, h, MISS, ("A", "B", "D", "pop"))
        absent(s, MISS, "batch.units", *("pair.cov."+f for f in FIELDS))
        for g in Q:
            for f in FIELDS:
                assert s[g+".desc."+f] == base[g+".desc."+f]
    tiny = batch(d, ((0, 0),))
    s, h = pipeline(tiny)
    for g, f in product(("A", "B", "pop", "D"), FIELDS):
        check(s, g+"."+f, 0)
        absent(s, MISS, g+".W."+f, "pair.cov."+f)
        absent(h, MISS, g+".W."+f)
        if g != "D":
            absent(s, MISS, g+".V")
            if f in EVENTS:
                check(s, g+".K."+f, 0, ("NO_HITS",))
    failed = replace(b, failures=(u.Failure(5, "B", "selected"),))
    s, h = pipeline(failed)
    blocked(s, h, MISS, ("B", "D", "pop"))
    assert s["B.Y"].reason == "selected"
    iid(s, "A", b.rows[:4], FIELDS)


def test_7b_m_i():
    m = batch("M", [(0, 0)]*100, W[1], labels="A"*100)
    s = valid(m)
    assert s.counts == {"A": 100, "B": 0}
    for f in (*FIELDS, "V", "W.Y", "W.J1", "W.J2"):
        check(s, "pop."+f, 0, ("SINGLE_GROUP_DRAW",))
    for b, g in ((m, "pop"), (batch("A", [(0, 0)]*100), "A")):
        for partial in (replace(b, rows=b.rows[:-1]),
                        replace(b, failures=(u.Failure(4, "A", "selected"),))):
            s, h = pipeline(partial)
            blocked(s, h, MISS, (g,))
            absent(s, MISS, g+".K.J1", g+".K.J2", "batch.units")
            assert s.plan.n == 100
        s, h = pipeline(change(b, dependent=True))
        blocked(s, h, CONFLICT, (g,))
        check(s, g+".desc.Y", 0, DESC)
    for changes in (dict(source=None), dict(w=None), dict(basis=None), dict(design=None)):
        s, h = pipeline(change(m, **changes))
        blocked(s, h, MISS, ("pop",))
        check(s, "pop.desc.Y", 0, DESC)
        for f in EVENTS:
            check(s, "pop.K."+f, 0, ("NO_HITS", *DESC))
    for changes, status in ((dict(partition_ok=False), CONFLICT), (dict(partition_ok=None), MISS),
                            (dict(unit="kg"), CONFLICT), (dict(support_ok=None), MISS)):
        s, h = pipeline(change(m, **changes))
        blocked(s, h, status, ("pop",))
        absent(s, status, "pop.desc.Y", "pop.K.J1", "pop.K.J2")


def mismatch(kind, legal=False):
    a = F(1, 200)
    first = (199*a, 199*a) if kind == "all" else (a, a)
    wrong = (197*a, 199*a) if kind == "all" else (3*a, a)
    second = (a, a) if kind == "none" else (199*a, 199*a)
    b = batch("C", (first, second), m=100)
    if legal:
        return b
    return replace(b, rows=b.rows[:2]+(row(2, "B", *wrong, 0), b.rows[3]))


@pytest.mark.parametrize("kind,hits", [("none", 0), ("mixed", 1), ("all", 2)])
def test_7cd_8_conflict(kind, hits):
    bad, good = mismatch(kind), mismatch(kind, True)
    valid(good)
    for b in (bad, change(bad, w=None), alter(bad, 3, pair=None)):
        s, h = pipeline(b)
        assert s.pairs is None
        absent(s, CONFLICT, "pair.n", "batch.units", "pop.V_alt", "D.correction",
               *("pair.cov."+f for f in FIELDS), *("pop.desc."+f for f in FIELDS))
        blocked(s, h, CONFLICT, ("A", "B", "pop", "D"))
        for g in Q:
            records = [a for a in b.rows if a.group == g]
            for f in FIELDS:
                check(s, g+".desc."+f, avg(column(records, f)), DESC)
            for f in EVENTS:
                check(s, g+".K."+f, hits, hit_flags(hits, 2)+DESC)
                absent(s, CONFLICT, "pop.K."+f)
        assert all(item.status == CONFLICT and "coordinates" in item.reason for item in h.values())
    s, h = pipeline(alter(bad, 2, y=0))
    blocked(s, h, BAD, ("B", "pop", "D"))
    absent(s, BAD, "pair.n", "B.desc.Y", "B.K.J1", "B.K.J2", "batch.units")
    for other, number in ((good, 1), (bad, 0)):
        rep = combine(bad, other)
        assert set(rep.available.values()) == {number}
        for records in rep.series.values():
            assert records[0].status == CONFLICT and "coordinates" in records[0].reason
    if kind == "none":
        rep = combine(good, good)
        assert set(rep.available.values()) == {2}
        for g, f in product(("A", "B", "pop"), EVENTS):
            check(rep.items, g+".mean.zero."+f, 1)
            check(rep.items, g+".mcse2.zero."+f, 0)


@pytest.mark.parametrize("d", ["M", "S", "C", "P0"])
def test_7e_8_alignment(d):
    b = (batch("M", [(0, 0), (1, 1)], labels="AB") if d == "M" else
         batch("P0", P3) if d == "P0" else batch(d))
    base = valid(b)
    if d == "M":
        check(base, "pop.Y", F(3, 2))
    for changes, state in ((dict(unit="kg"), CONFLICT), (dict(support_ok=False), CONFLICT),
                           (dict(unit=None), MISS), (dict(support_ok=None), MISS)):
        c = change(b, **changes)
        s, h = pipeline(c)
        blocked(s, h, state, c.plan.scopes, c.plan.fields)
        assert all(v.status == state for v in h.values())
        assert set(s.counts) == set(c.plan.groups)
        for g in c.plan.groups:
            if c.plan.unit == "kg":
                check(s, g+".desc.Y", avg([r.y for r in c.rows if r.group == g]), DESC, "kg")
            else:
                absent(s, state, g+".desc.Y")
        if d != "P0":
            absent(s, state, "pop.desc.Y")
            for g, f in product(("A", "B", "pop"), EVENTS):
                absent(s, state, g+".K."+f, g+".desc."+f)
            if d in ("S", "C"):
                absent(s, state, "pop.V_alt", "D.correction", *("pair.cov."+f for f in FIELDS))
        for key in ("Y", "W.Y", "V"):
            absent(u.reference(c.plan), state, ("P0." if d == "P0" else "pop.")+key)
        if state == CONFLICT:
            rep = combine(c, c)
            assert set(rep.available.values()) == {0}


def test_7f_pair_evidence():
    for b in (batch("C"), mismatch("none", True)):
        base = valid(b)
        lost = replace(b, rows=tuple(replace(a, pair=None) for a in b.rows))
        s, h = pipeline(lost)
        assert s.pairs is None
        absent(s, MISS, "pair.n", "batch.units", "pop.V", "pop.V_alt", "D.correction")
        for f in FIELDS:
            absent(s, MISS, "pair.cov."+f, "pop.W."+f, "D.W."+f)
            absent(h, MISS, "pop.W."+f, "D.W."+f)
            for g in ("A", "B", "pop", "D"):
                assert h[g+"."+f] == s[g+"."+f] == base[g+"."+f]
                if g in Q:
                    assert s[g+".W."+f] == base[g+".W."+f]
        for f in EVENTS:
            for metric in ("K", "zero"):
                key = "pop."+metric+"."+f
                assert s[key] == base[key]
            absent(h, MISS, "pop.zero."+f)
        if b.plan.m:
            for c in (b, change(b, w=None)):
                s, h = pipeline(c)
                check(s, "pair.n", 2)
                for f in EVENTS:
                    check(h, "pop.zero."+f, 1, ("NO_HITS", "SAMPLING_ZERO"))
                    check(h, "D.W."+f, 0)
                    if c.plan.w is None:
                        absent(h, MISS, "pop."+f, "pop.W."+f)


def test_7_remaining_domain_and_priority():
    b = batch("C")
    for change_row in (dict(key=0), dict(pair=2), dict(y=0), dict(z=4)):
        s, h = pipeline(alter(b, -1, **change_row))
        blocked(s, h, BAD, ("B", "pop", "D"))
    for w in (None, W[0]):
        s, h = pipeline(change(alter(b, -1, x=0, y=2), w=w))
        blocked(s, h, CONFLICT, ("A", "B", "pop", "D"))
        check(s, "B.desc.Y", avg([a.y for a in b.rows[4:7]]+[2]), DESC)
    for kwargs, state in ((dict(n=-2), BAD), (dict(n=9), BAD), (dict(m=0), BAD),
                          (dict(design="other"), OUT), (dict(target="physical"), OUT),
                          (dict(target="observation"), OUT)):
        c = change(b, **kwargs)
        absent(u.summarize(c), state, "pop.Y", "pop.W.J2", "pop.V", target=c.plan.target)
        absent(u.reference(c.plan), state, "pop.Y", "pop.J1", target=c.plan.target)
    absent(u.reference(plan("A", 0)), BAD, "A.Y")
    absent(u.reference(u.Plan("I", 2, "other", basis="known")), OUT, "other.Y")
    absent(u.summarize(batch("A", [(0, 0)]*2, m=32)), BAD, "A.Y")
    for c in (change(batch("S"), shared=True), change(b, design="S")):
        s, h = pipeline(c)
        blocked(s, h, CONFLICT, ("A", "B", "pop", "D"))
        for g in Q:
            check(s, g+".desc.Y", avg([a.y for a in b.rows if a.group == g]), DESC)
    for v in (-1, F(11, 10)):
        with pytest.raises(ValueError):
            u.zero_reason(miss=v)


def expected_h(items, flags, cont, grid):
    result, diagnostics = {}, {}
    for key in cont:
        g, f = key.split(".", 1)
        if f not in (*FIELDS, "V"):
            continue
        result[key] = items[key]
        if flags.get(key):
            diagnostics[key] = flags[key]
        if f != "V":
            wk = g+".W."+f
            result[wk] = items[wk]
            if flags.get(wk):
                diagnostics[wk] = flags[wk]
        for name, target in (("continuous", cont), ("grid", grid)):
            e = items[key]-target[key]
            result[g+"."+name+".error."+f] = e
            result[g+"."+name+".square."+f] = e*e
        if g != "D" and f in EVENTS:
            z = g+".zero."+f
            result[z] = int(items[g+".K."+f] == 0)
            if result[z]:
                diagnostics[z] = ("NO_HITS", "GRID_EXCLUSION" if grid[g+".miss."+f] == 1
                                  else "SAMPLING_ZERO")
            elif flags.get(z):
                diagnostics[z] = flags[z]
    return result, diagnostics


def test_8_streams():
    before = random.getstate()
    seeds, budget = set(), 0
    for i, j, r in product(range(11), range(3), range(100)):
        seed = u.seed_for(i, j, r)
        assert type(seed) is int and seed == 1700000+10000*i+1000*j+r
        seeds.add(seed)
        budget += u.cell(i, j).n
    assert (len(seeds), budget) == (3300, 2310000)
    for w, digit in zip(W, (5, 9)):
        assert [u.label(w, k) for k in (digit-1, digit)] == ["A", "B"]
    for i, (d, w) in enumerate(CONFIG):
        m = 32 if i == 10 else 100
        p = u.cell(i, 0)
        assert p.design == ("I" if d in SUPPORT else d)
        assert p.condition == (d if d in SUPPORT else None)
        assert (p.n, p.m, p.w, p.basis, p.source) == (
            100, m, w, VERSION+" §1.1", VERSION+" §1.1" if w else None)
        seed = 1700000+10000*i
        b = u.generate(p, seed)
        assert b.r == 0 and b.seed == seed and b.plan == p
        stream, expected, rand = [], [], random.Random(seed).randrange
        for j in range(50 if d == "C" else 100):
            if d == "M":
                digit = rand(10)
                stream.append(digit)
                groups = ("A" if digit < (5 if i == 4 else 9) else "B",)
            elif d == "S":
                groups = ("A" if j < 50 else "B",)
            else:
                groups = ("A", "B") if d == "C" else (d,)
            sx, x, sz, z = rand(2), rand(m), rand(2), rand(m)
            stream.extend((sx, x, sz, z))
            for g in groups:
                expected.append(row(len(expected), g, F((1 if sx else -1)*(2*x+1), 2*m),
                                    F((1 if sz else -1)*(2*z+1), 2*m), j if d == "C" else None))
        assert tuple(stream) == b.draws and all(type(x) is int for x in b.draws)
        assert b.rows == tuple(expected)
        for a in b.rows:
            assert type(a.key) is int and (a.pair is None or type(a.pair) is int)
            assert all(type(v) in (int, F) for v in (a.x, a.z, a.y))
        s = valid(b)
        if i in (7, 9):
            check(s, "pop.desc.Y", F(309659 if i == 7 else 345401, 1000000), DESC)
            check(s, "pop.Y", F(1474543, 5000000) if i == 7 else F(313401, 1000000))
        h = u.compare(s)
        values, flags = expected_h({k: a.value for k, a in s.items.items()},
                                   {k: a.flags for k, a in s.items.items()},
                                   law(d, 100, w, None), law(d, 100, w, m))
        assert h.keys() == values.keys()
        for k, v in values.items():
            check(h, k, v, flags.get(k, ()))
    assert random.getstate() == before


def test_8_repeat_failure_and_omission():
    a, b = (batch("P0", [(i, 0)]*2) for i in (0, 1))
    rep = combine(a, b)
    for key, x in (("mean.Y", W[0]), ("mean.continuous.error.Y", F(1, 6)),
                   ("mean.continuous.square.Y", F(5, 18)), ("mean.W.Y", 0),
                   ("mcse2.Y", F(1, 4)), ("mcse2.continuous.square.Y", F(1, 36))):
        check(rep.items, "P0."+key, x)
    for failed in (True, False):
        details = {0: rep.details[0]}
        if failed:
            details[1] = "synthetic failure"
        r = u.repeat(a.plan, details, 2)
        assert r.details == details and r.available["P0.Y"] == 1
        assert (r.planned, r.completed, r.failed, r.unexecuted) == (2, 1, int(failed), int(not failed))
        absent(r.items, MISS, "P0.mean.Y", "P0.mcse2.Y")
        assert r.series["P0.Y"][1].reason == ("failed: synthetic failure" if failed else "unexecuted")
    details = rep.details
    del details[1]["P0.W.Y"]
    r = u.repeat(a.plan, details, 2)
    assert r.completed == 2 and r.available["P0.W.Y"] == 1 and r.available["P0.Y"] == 2
    assert r.series["P0.W.Y"][1].reason == "field absent"
    absent(r.items, MISS, "P0.mean.W.Y", "P0.mcse2.W.Y")
    check(r.items, "P0.mean.Y", W[0])


def test_8_isolation():
    b = mismatch("none", True)
    a = u.summarize(b)
    h = u.compare(a)
    for changes in (dict(m=32), dict(n=8), dict(design="S"), dict(w=W[1]),
                    dict(w=0.5), dict(source="other"), dict(basis="other")):
        c = change(b, **changes)
        with pytest.raises(ValueError):
            u.compare(a, u.targets(c.plan))
        with pytest.raises(ValueError):
            u.repeat(b.plan, {0: h, 1: u.compare(u.summarize(replace(c, r=1)))}, 2)
    for other in (dict(h), {k: v.value for k, v in h.items()}, h):
        with pytest.raises(ValueError):
            u.repeat(b.plan, {0: h, 1: other}, 2)
    old = "UQ-SAMPLE-01-r2"
    with pytest.raises(ValueError):
        u.compare(replace(a, version=old))
    with pytest.raises(ValueError):
        u.compare(a, replace(u.targets(b.plan), version=old))
    with pytest.raises(ValueError):
        u.summarize(change(b, version=old))
    h.version = old
    with pytest.raises(ValueError):
        u.repeat(b.plan, {0: h}, 2)
    h = u.compare(a)
    h["pop.Y"] = a["pop.desc.Y"]
    with pytest.raises(ValueError):
        u.repeat(b.plan, {0: h}, 2)
    for count in (True, 1, "2"):
        with pytest.raises(ValueError):
            u.repeat(b.plan, {}, count)
    with pytest.raises(ValueError):
        u.repeat(b.plan, {i: pipeline(replace(b, r=i, seed=8))[1] for i in (0, 1)}, 2)


# Historical audit only: never import the driver or use a stored H as an r3 batch.
ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT/"examples"/"UQ-SAMPLE-01-r2-dev01"


def integer(text):
    # Some historical miss probabilities exceed the decimal conversion limit.
    if text.startswith("-"):
        return -integer(text[1:])
    v = 0
    for i in range(0, len(text), 500):
        chunk = text[i:i+500]
        v = v*10**len(chunk)+int(chunk)
    return v


def unpack(data, allow_out=False):
    values, flags = {}, {}
    for key, record in data.items():
        if isinstance(record, list):
            record, status, reason, tags = record
            if status != "OK":
                assert allow_out and status == OUT and reason and not tags and record is None
                values[key] = None
                continue
            assert not reason and tags
            flags[key] = tuple(tags)
        if type(record) is int:
            values[key] = record
        else:
            a, z = map(integer, record.split("/"))
            value = F(a, z)
            assert (a, z) == (value.numerator, value.denominator)
            values[key] = value
    return values, flags


def historical_batch(b, d, w, n, cont, grid):
    values, flags = unpack(b["items"])
    assert values["batch.units"] == b["units"]
    fixed = d in ("S", "C")
    size = n//2 if fixed else n
    scopes = ("A", "B") if fixed else (d if d in SUPPORT else "pop",)
    fields = ("Y",) if d in ("P0", "P1") else FIELDS
    for g in scopes:
        for f in fields:
            key = g+"."+f
            assert values[g+".desc."+f] == values[key] and flags[g+".desc."+f] == DESC
            if f == "Y":
                variance = (values[g+".Y2"]-values[key]**2)*size/(size-1)
                assert variance == values[g+".V"]
            else:
                hits = values[g+".K."+f]
                assert type(hits) is int and 0 <= hits <= size and values[key] == F(hits, size)
                variance = F(hits*(size-hits), size*(size-1))
                assert variance == values[g+".s2."+f]
            assert variance/size == values[g+".W."+f]
    if fixed:
        if d == "C":
            assert values["pair.n"] == size
        for f in FIELDS:
            a, z = (values[g+"."+f] for g in Q)
            va, vz = (values[g+".W."+f] for g in Q)
            c = F(values["pair.cov."+f], size)
            if d == "S":
                assert c == 0 and flags["pair.cov."+f] == ("DESIGN_ZERO",)
            assert values["pop."+f] == w*a+(1-w)*z and values["D."+f] == z-a
            assert values["pop.W."+f] == w*w*va+(1-w)**2*vz+2*w*(1-w)*c
            assert values["D.W."+f] == va+vz-2*c
            if f == "Y":
                correction = (z-a)**2-va-vz+2*c
                assert values["D.correction"] == correction
                assert values["pop.V"] == values["pop.V_alt"] == (
                    size*(w*va+(1-w)*vz)+w*(1-w)*correction)
                for key in ("D.correction", "pop.V", "pop.V_alt"):
                    assert flags.get(key, ()) == (("NEGATIVE_CORRECTION",) if correction < 0 else ())
            else:
                assert values["pop.K."+f] == sum(values[g+".K."+f] for g in Q)
    for g in (*scopes, "pop") if fixed else scopes:
        if g in ("P0", "P1"):
            continue
        for f in EVENTS:
            hits = values[g+".K."+f]
            assert values[g+".zero."+f] == int(hits == 0)
            for metric in ("K.", "zero."):
                assert flags.get(g+"."+metric+f, ()) == hit_flags(hits, n if g == "pop" else size)
    h, tags = unpack(b["H"])
    assert (h, tags) == expected_h(values, flags, cont, grid)
    return h, tags


def test_8_history_read_only():
    def read(name):
        return json.loads((ARCHIVE/name).read_text(encoding="utf-8"))

    def lines(name):
        with (ARCHIVE/name).open(encoding="utf-8") as fp:
            for line in fp:
                yield json.loads(line)

    manifest, ledger = read("manifest.json"), read("ledger.json")
    assert manifest["task"] == ARCHIVE.name
    assert manifest["target"] == "simulation" and manifest["unit"] == "1"
    assert manifest["sha256"] == {path.name: sha256(path.read_bytes()).hexdigest()
                                  for path in (ROOT/"src/sciuq/sample.py",
                                               ROOT/"examples/uq_sample_01_r2.py")}
    starts, batches, cells = (lines(f+".jsonl") for f in ("starts", "batches", "cells"))
    assert len(manifest["plans"]) == len(ledger["cells"]) == 33
    totals = Counter()
    for index, (i, j) in enumerate(product(range(11), range(3))):
        d, w = CONFIG[i]
        n, m = (100, 400, 1600)[j], (32 if i == 10 else 100)
        units = n//2 if d == "C" else n
        entry = manifest["plans"][index]
        p = entry["plan"]
        assert (entry["i"], entry["j"], entry["independent_units"]) == (i, j, units)
        assert entry["model"] == ("P-v1" if d in ("P0", "P1") else "T-v1")
        groups = (d,) if d in SUPPORT else ("A", "B")
        assert entry["groups"] == {g: SUPPORT[g] for g in groups}
        assert (p["design"], p["n"], p["condition"], p["w"], p["m"]) == (
            "I" if d in SUPPORT else d, n, d if d in SUPPORT else None, str(w) if w else None, m)
        assert p["basis"] == "UQ-SAMPLE-01-r2 §1" and p["source"] == (p["basis"] if w else None)
        assert p["unit"] == "1" and p["target"] == "simulation"
        assert p["support_ok"] and p["partition_ok"] and not p["dependent"] and not p["shared"]
        seeds = [1700000+10000*i+1000*j+r for r in range(100)]
        assert entry["seeds"] == seeds
        cont, grid = (law(d, n, w, size) for size in (None, m))
        all_h, diagnostics = defaultdict(list), Counter()
        for r, seed in enumerate(seeds):
            start, b = next(starts), next(batches)
            assert start == dict(i=i, j=j, r=r, seed=seed)
            assert all(b[k] == v for k, v in start.items())
            assert (b["planned"], b["completed"], b["units"]) == (n, n, units)
            assert b["state"] == "COMPLETE" and not b["failures"]
            assert b["failed"] == b["unexecuted"] == 0
            assert set(b["counts"]) == set(groups) and sum(b["counts"].values()) == n
            if d in ("S", "C"):
                assert b["counts"] == {"A": n//2, "B": n//2}
            if d == "M":
                assert min(b["counts"].values()) > 0  # stored ledger: zero single-group draws
            h, flags = historical_batch(b, d, w, n, cont, grid)
            for k, v in h.items():
                all_h[k].append(v)
            diagnostics.update(k+":"+tag for k, tags in flags.items() for tag in tags)
        cell = next(cells)
        record = dict(i=i, j=j, planned=n*100, completed=n*100, failed=0, unexecuted=0,
                      units=units*100, batches_planned=100, batches_completed=100,
                      batches_failed=0, batches_unexecuted=0, min_available=100,
                      negative_corrections=diagnostics["pop.V:NEGATIVE_CORRECTION"],
                      single_group_draws=diagnostics["pop.Y:SINGLE_GROUP_DRAW"])
        assert ledger["cells"][index] == record and all(cell[k] == v for k, v in record.items())
        totals.update({k: v for k, v in record.items() if k not in ("i", "j", "min_available")})
        assert cell["flags"] == dict(diagnostics)
        assert cell["available"] == dict.fromkeys(all_h, 100)
        assert unpack(cell["continuous"], True) == (cont, {})
        assert unpack(cell["grid"], True) == (grid, {})
        assert unpack(cell["decomposition"], True) == (decomposition(cont, grid), {})
        expected = {}
        for key, xs in all_h.items():
            assert len(xs) == 100
            g, f = key.split(".", 1)
            expected[g+".mean."+f] = avg(xs)
            expected[g+".mcse2."+f] = var(xs)/100
        assert unpack(cell["H"]) == (expected, {})
    assert all(next(it, None) is None for it in (starts, batches, cells))
    assert ledger["total"] == dict(totals, cells=33, min_available=100, global_random_unchanged=True)
    assert (totals["completed"], totals["units"], totals["batches_completed"]) == (2310000, 2100000, 3300)
    assert totals["negative_corrections"] == 183 and totals["single_group_draws"] == 0
