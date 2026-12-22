"""Developer checks for r4. No benchmark driver, solver or verification imports."""

from collections import Counter, defaultdict
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction as F
from itertools import product
import json
import random

import pytest

from src.sciuq import sample_r3 as old, sample_r4 as u
from tests.unit import test_uq_sample_01_r3 as oracle


VERSION = "UQ-SAMPLE-01-r4"
BAD, OUT, CON, MISS = "INVALID_DOMAIN", "OUT_OF_SCOPE", "INCOMPATIBLE", "MISSING_EVIDENCE"
DESC = ("DESCRIPTIVE_ONLY",)
W = (F(1, 2), F(9, 10))
Q = {"A": F(1, 100), "B": F(1, 25)}
EVENTS = ("J1", "J2")
FIELDS = ("Y", *EVENTS)
P3 = ((0, 0), (W[0], 0), (1, 0))
F4 = ((0, 0), (W[0], 1), (1, F(49, 50)), (1, 1))
CONFIG = (("P0", None), ("P1", None), ("A", None), ("B", None),
          *product(("M", "S", "C"), W), ("A", None))
avg, var, column, hit_flags = oracle.avg, oracle.var, oracle.column, oracle.hit_flags


def plan(d, n, w=None, m=None):
    if d in oracle.SUPPORT:
        return u.Plan("I", n, d, m=m, basis="synthetic")
    return u.Plan(d, n, w=w, m=m, basis="synthetic", source="stipulated")


def row(i, g, x, z, pair=None):
    y = x*x+(2*int(abs(z) > 1-Q[g]) if g in Q else x*z*int(g == "P1"))
    return u.Row(i, g, x, z, y, pair)


def batch(d, points=F4, w=W[0], m=None, labels=None):
    rows = []
    for g in Q if d in ("S", "C") else (d,):
        for i, (x, z) in enumerate(points):
            rows.append(row(len(rows), labels[i] if labels else g, x, z, i if d == "C" else None))
    return u.Batch(plan(d, len(rows), w, m), tuple(rows))


def change(b, **kw):
    return replace(b, plan=replace(b.plan, **kw))


def alter(b, i, **kw):
    rows = list(b.rows)
    rows[i] = replace(rows[i], **kw)
    return replace(b, rows=tuple(rows))


def check(obj, key, value, flags=(), unit="1", target="simulation", reason=None):
    a = obj[key]
    assert type(a) is u.Item and a.version == VERSION
    assert (a.condition, a.metric) == tuple(key.split(".", 1))
    assert (a.unit, a.target) == (unit, target)
    if isinstance(value, str):
        assert a.status == value and a.value is None and not a.flags and a.reason, (key, a, value)
        if reason:
            assert reason in a.reason, (key, a.reason)
    else:
        assert (a.status, a.reason, a.flags) == ("OK", "", flags), (key, a, flags)
        assert type(a.value) in (int, F) and a.value == value, (key, a, value)
        if a.metric.startswith(("K.", "zero.")) or key in ("batch.units", "pair.n"):
            assert type(a.value) is int


def exact_map(actual, values, flags=None, unit="1"):
    assert actual.keys() == values.keys()
    for k, v in values.items():
        check(actual, k, OUT if v is None else v, (flags or {}).get(k, ()),
              unit if k.endswith(".desc.Y") else "1")


def pipeline(b):
    p = b.plan
    s = u.summarize(b)
    h = u.compare(s, u.targets(p))
    meta = b.metadata
    groups = (p.condition,) if p.condition else ("A", "B")
    assert s.metadata == meta and meta["plan"] == s.plan == h.plan == p
    assert s.version == p.version == meta["version"] == h.version == VERSION
    assert meta["model"] == ("P-v1" if p.condition in ("P0", "P1") else "T-v1")
    assert meta["groups"] == {g: oracle.SUPPORT[g] for g in groups}
    assert (meta["target"], meta["unit"]) == (p.target, p.unit)
    assert (meta["planned"], meta["completed"]) == (p.n, len(b.rows))
    assert meta["counts"] == s.counts == {g: sum(a.group == g for a in b.rows) for g in groups}
    assert meta["batch"] == s.r == h.r == b.r and meta["seed"] == s.seed == h.seed == b.seed
    assert meta["failures"] == s.failures == h.failures == b.failures
    assert meta["stream"] == ("fixture" if b.seed is None else "local Random")
    assert meta["law"] == ("grid" if p.m else "non-grid fixture")
    return s, h


def regression(b, s, h):
    # Regression only, after checking the independently calculated expectation.
    p = old.Plan(**{**vars(b.plan), "version": old.VERSION})
    prior = old.summarize(old.Batch(p, b.rows, b.r, b.seed, b.failures, b.draws))
    assert old.VERSION != VERSION and s.pairs == prior.pairs and s.counts == prior.counts
    for current, previous in ((s.items, prior.items), (h, old.compare(prior)),
                              (u.reference(b.plan), old.reference(p))):
        assert current.keys() == previous.keys()
        for k, a in current.items():
            assert a.version == VERSION and previous[k].version == old.VERSION
            assert vars(a) == {**vars(previous[k]), "version": VERSION}


@pytest.mark.parametrize("d,w", CONFIG[:6])
def test_1_continuous(d, w):
    # Pure raw-moment expansion from the developer baseline, including
    # E[(Y1-Y2)^2/2] and E[(Y1-Y2)^4/4] at n=2, mixed before centering.
    refs = {}
    for n in (2, 100, 400):
        refs[n] = u.reference(plan(d, n, w))
        exact_map(refs[n], oracle.law(d, n, w, None))
    g = d if d != "M" else "pop"
    assert refs[100][g+".V"] == refs[400][g+".V"]
    assert refs[100][g+".W.Y"].value == 4*refs[400][g+".W.Y"].value
    if d in ("P0", "P1"):
        check(refs[2], d+".V", F(4, 45) if d == "P0" else F(1, 5))
        check(refs[2], d+".m4", F(16, 945) if d == "P0" else F(709, 4725))
    if d == "A":
        check(refs[2], "A.m4", F(16, 945)+F(1092597, 6250000))


def test_2_exact():
    b = batch("P0", P3)
    s, _ = valid(b)
    check(s, "P0.Y", F(5, 12))
    check(s, "P0.V", F(13, 48))
    check(s, "P0.W.Y", F(13, 144))
    for f in EVENTS:
        for prefix in ("", "K.", "zero.", "W."):
            check(s, "P0."+prefix+f, OUT)
    assert s == u.summarize(replace(b, rows=b.rows[::-1]))
    check(u.summarize(batch("P0", [(1, 0)]*2)), "P0.V", 0)
    s, h = pipeline(batch("P0", [(1, 0)]))
    check(s, "P0.Y", 1)
    for obj in (s, h):
        for k in ("P0.V", "P0.W.Y"):
            check(obj, k, MISS)
    check(u.reference(s.plan), "P0.W.Y", F(4, 45))
    check(u.reference(s.plan), "P0.W.V", MISS)
    a, b = (batch("M", [(0, 0), (1, 1)]*50, w, labels="AB"*50)
            for w in (F(9, 10), F(18, 20)))
    left, right = valid(a), valid(b)
    check(left[0], "pop.Y", F(3, 2))
    assert left == right and u.targets(a.plan) == u.targets(b.plan)


def test_2_ordered_pairs():
    points = tuple(product([F(i, 4) for i in (-3, -1, 1, 3)], repeat=2))
    check(u.summarize(batch("P0", points, m=2)), "P0.V", F(1, 15))
    values, diagonal = [], 0
    for a, b in product(points, repeat=2):
        sample = batch("P0", (a, b), m=2)
        assert [r.key for r in sample.rows] == [0, 1]
        diagonal += int(a == b)
        s = u.summarize(sample)
        x, y = a[0]**2, b[0]**2
        check(s, "P0.Y", (x+y)/2)
        check(s, "P0.V", (x-y)**2/2)
        check(s, "P0.W.Y", (x-y)**2/4)
        values.append(s["P0.V"].value)
    assert (len(values), diagonal) == (256, 16)
    assert Counter(values) == {0: 128, F(1, 8): 128}
    assert avg(values) == F(1, 16) and avg([(v-F(1, 16))**2 for v in values]) == F(1, 256)
    p = plan("P0", 2, m=2)
    check(u.reference(p), "P0.V", F(1, 16))
    check(u.reference(p), "P0.W.V", F(1, 256))
    check({"P0.generate": u.generate(p, 1)}, "P0.generate", OUT)


@pytest.mark.parametrize("bad", [0.0, 0.9, True, "0", Decimal("0.9")])
def test_2_types(bad):
    b = batch("C")
    for field in ("x", "z", "y", "key", "pair"):
        s = u.summarize(alter(b, 0, **{field: bad}))
        for k in ("pop.Y", "D.Y"):
            check(s, k, BAD)
    for field in ("r", "seed"):
        s = u.summarize(replace(b, **{field: bad}))
        for k in ("batch.units", "pop.Y"):
            check(s, k, BAD)
    for field in ("n", "m", "w"):
        c = change(b, **{field: bad})
        for obj in (u.reference(c.plan), u.summarize(c)):
            for k in ("pop.Y", "pop.W.J2", "pop.V", "pop.J1"):
                check(obj, k, BAD)
    check({"A.generate": u.generate(plan("A", 2, m=32), bad)}, "A.generate", BAD)
    for fn, args in ((u.response, ("A", bad, 0)), (u.events, (bad,)), (u.label, (W[0], bad))):
        with pytest.raises(ValueError):
            fn(*args)
    with pytest.raises(ValueError):
        u.zero_reason(miss=bad)


@pytest.mark.parametrize("g", tuple(Q))
def test_3_strict(g):
    coords = [(0, 0), (1, 1-Q[g]), (W[0], 1), (1, 1)]
    b = batch(g, coords)
    expected = [(0, 0, 0), (1, 0, 0), (F(9, 4), 1, 0), (3, 1, 1)]
    for a, result in zip(b.rows, expected, strict=True):
        assert a.y == u.response(g, a.x, a.z) == result[0]
        assert (a.y, *u.events(a.y)) == result
        assert all(type(v) is int for v in u.events(a.y))
    s, _ = valid(b)
    for f, hits in zip(EVENTS, (2, 1)):
        check(s, g+".K."+f, hits)
        check(s, g+"."+f, F(hits, 4))
        check(s, g+".W."+f, F(hits*(4-hits), 48))
    for points, hit in ((coords[:2], 0), (coords[-1:]*2, 1)):
        s, h = valid(batch(g, points))
        flag = ("ALL_HITS",) if hit else ("NO_HITS",)
        for f in EVENTS:
            check(s, g+".K."+f, 2*hit, flag)
            check(s, g+".W."+f, 0)
            check(h, g+".zero."+f, 1-hit, flag if hit else flag+("SAMPLING_ZERO",))
    for w in (None, *W):
        p = Q[g] if not w else w*Q["A"]+(1-w)*Q["B"]
        ref = u.reference(plan("M" if w else g, 100, w))
        for f, rate in zip(EVENTS, (p, p/2)):
            check(ref, ("pop" if w else g)+".miss."+f, (1-rate)**100)


@pytest.mark.parametrize("m,reason", [(100, "SAMPLING_ZERO"), (32, "GRID_EXCLUSION")])
def test_3_zero(m, reason):
    a = F(1, 2*m)
    for coords in (((a, a), (-a, -a)), ((a, a), (a, a))):
        b = batch("A", coords, m=m)
        assert [r.key for r in b.rows] == [0, 1]
        for r in b.rows:
            assert r.y == a*a and u.events(r.y) == (0, 0)
        s, h = valid(b)
        rep = combine(b, b)
        for f, p in zip(EVENTS, (F(1, 100), F(1, 200))):
            check(s, "A.K."+f, 0, ("NO_HITS",))
            check(s, "A.zero."+f, 1, ("NO_HITS",))
            check(h, "A.zero."+f, 1, ("NO_HITS", reason))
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
    exact_map(ref, oracle.law(d, 100, w, None))
    if d == "M":
        return
    # Integrate the three common |Z| bands. For J2 split each band at
    # |X|=1/2. For Y add the independent X² moments after integrating I.
    bands = ((F(96, 100), 0, 0), (F(3, 100), 0, 1), (F(1, 100), 1, 1))
    for f, delta in zip(FIELDS, (F(3, 50), F(3, 100), F(3, 200))):
        check(ref, "D."+f, delta)
        if d == "C":
            for g, coeff in (("D", (-1, 1)), ("pop", (w, 1-w))):
                a, z = coeff
                seq = [(p, a*x+z*y) for p, x, y in bands]
                first, second = (sum(p*v**j for p, v in seq) for j in (1, 2))
                if f == "Y":
                    second = F((a+z)**2, 5)+4*(a+z)*first/3+4*second
                    first = F(a+z, 3)+2*first
                if f == "J2":
                    first, second = first/2, second/2
                check(ref, g+"."+f, first)
                check(ref, g+".W."+f, (second-first**2)/50)
        else:
            va, vb = (oracle.law(g, 50, None, None)[g+".W."+f] for g in Q)
            check(ref, "pop.W."+f, w*w*va+(1-w)**2*vb)
            check(ref, "D.W."+f, va+vb)
    if w == W[1]:
        for f, wrong, bias in (("Y", F(1, 3)+F(1, 20), F(3, 125)),
                               ("J1", F(1, 40), F(3, 250)), ("J2", F(1, 80), F(3, 500))):
            assert wrong-ref["pop."+f].value == bias


def sample_values(p, rows):
    """Complete samples only. Input is fixture rows or independent replay rows."""
    n, w = p.n, p.w
    k = n//2 if p.design in ("C", "S") else n
    vals = {"batch.units": k if p.design == "C" else n}
    flags = {}
    groups = {g: [r for r in rows if r.group == g] for g in Q}
    fields = ("Y",) if p.condition in ("P0", "P1") else FIELDS

    def counts(g, f, xs, local=False):
        count = sum(xs)
        tag = hit_flags(count, len(xs))
        vals[g+".K."+f] = count
        flags[g+".K."+f] = tag+(DESC if local else ())
        vals[g+".zero."+f] = OUT if local else int(not count)
        flags[g+".zero."+f] = () if local else tag

    def marginal(g, records, local=False):
        single = ("SINGLE_GROUP_DRAW",) if g == "pop" and not all(groups.values()) else ()
        for f in fields:
            data = column(records, f)
            vals[g+".desc."+f] = avg(data) if data else MISS
            flags[g+".desc."+f] = DESC
            if f in EVENTS:
                if data:
                    counts(g, f, data, local)
                else:
                    vals[g+".K."+f], vals[g+".zero."+f] = MISS, OUT
            if not local:
                values = {f: avg(data), "W."+f: var(data)/len(data)}
                if f == "Y":
                    values.update(V=var(data), Y2=avg([x*x for x in data]))
                else:
                    values["s2."+f] = var(data)
                for metric, value in values.items():
                    vals[g+"."+metric] = value
                    flags[g+"."+metric] = single

    if p.design in ("I", "M"):
        if p.design == "M":
            for g in Q:
                marginal(g, groups[g], True)
        marginal(p.condition or "pop", rows)
        return vals, flags, None
    for g in Q:
        marginal(g, groups[g])
    pairs = None
    if p.design == "C":
        left, right = ({r.pair: r for r in groups[g]} for g in Q)
        assert len(left) == len(right) == k and left.keys() == right.keys()
        pairs = {key: (left[key].key, right[key].key) for key in left}
        vals["pair.n"] = k
    for f in fields:
        a, z = (column(groups[g], f) for g in Q)
        if p.design == "C":
            seq = [(column([left[j]], f)[0], column([right[j]], f)[0]) for j in left]
            weighted = [w*x+(1-w)*y for x, y in seq]
            differences = [y-x for x, y in seq]
            mean, delta = avg(weighted), avg(differences)
            wm, wd = var(weighted)/k, var(differences)/k
            cov = (sum(x*y for x, y in seq)-k*avg(a)*avg(z))/(k-1)
        else:
            mean, delta = w*avg(a)+(1-w)*avg(z), avg(z)-avg(a)
            wm, wd = (w*w*var(a)+(1-w)**2*var(z))/k, (var(a)+var(z))/k
            cov = 0
            flags["pair.cov."+f] = ("DESIGN_ZERO",)
        vals["pair.cov."+f] = cov
        vals["pop.desc."+f], flags["pop.desc."+f] = avg(a+z), DESC
        vals["pop."+f], vals["D."+f] = mean, delta
        vals["pop.W."+f], vals["D.W."+f] = wm, wd
        if f in EVENTS:
            counts("pop", f, a+z)
        else:
            correction = delta**2-wd
            first = w*avg([x*x for x in a])+(1-w)*avg([x*x for x in z])-mean**2+wm
            second = w*var(a)+(1-w)*var(z)+w*(1-w)*correction
            assert first == second
            vals["D.correction"], vals["pop.V"], vals["pop.V_alt"] = correction, first, second
            if correction < 0:
                for key in ("D.correction", "pop.V", "pop.V_alt"):
                    flags[key] = ("NEGATIVE_CORRECTION",)
    return vals, flags, pairs


def contributions(p, values, flags):
    d = p.condition or p.design
    cont = oracle.law(d, p.n, p.w, None)
    grid = oracle.law(d, p.n, p.w, p.m) if p.m else cont
    # Only independently computed values, tags and moments enter this oracle.
    want, tags = oracle.expected_h(values, flags, cont, grid)
    if p.m is None:
        for key in want:
            if ".grid." in key:
                want[key] = MISS
    return want, tags


def valid(b, expected_rows=None):
    p = b.plan
    rows = b.rows if expected_rows is None else expected_rows
    values, flags, pairs = sample_values(p, rows)
    want, tags = contributions(p, values, flags)
    s, h = pipeline(b)
    assert b.metadata["planned_independent_units"] == values["batch.units"]
    assert s.pairs == pairs
    exact_map(s.items, values, flags)
    exact_map(h, want, tags)
    if p.design == "M":
        for key in ("D.Y", "D.J1", "D.J2", "pair.n"):
            check(s, key, OUT)
    if p.design == "S":
        check(s, "pair.n", OUT)
    regression(b, s, h)
    return s, h


@pytest.mark.parametrize("d,w", CONFIG[6:10])
def test_5_f4(d, w):
    b = batch(d, w=w)
    s, h = valid(b)
    assert (s, h) == valid(replace(b, rows=b.rows[:4]+b.rows[4:][::-1]))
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
        check(s, "pop.V", F(879, 512), ("NEGATIVE_CORRECTION",))
        check(s, "D.correction", -F(89, 128), ("NEGATIVE_CORRECTION",))


def enumerate_plan(d, w, m):
    """Enumerate signed X,Z afresh per plan, and both groups on each C input."""
    den, size = 2*m, (2*m)**2
    groups = (d,) if d in oracle.SUPPORT else tuple(Q)
    sums = {g: [0]*5 for g in groups}
    hits, products, pair_sums, missed = Counter(), Counter(), Counter(), Counter()
    seen = 0
    for x, z in product(range(1-den, den, 2), repeat=2):
        seen += 1
        cols = {}
        for g in groups:
            y = x*x
            if g == "P1":
                y += x*z
            if g in Q:
                y += 2*size*int(100*abs(z) > (99 if g == "A" else 96)*den)
                cols[g] = (y, int(2*y > 3*size), int(4*y > 9*size))
                for f, indicator in zip(EVENTS, cols[g][1:]):
                    hits[g, f] += indicator
            for j in range(5):
                sums[g][j] += y**j
        if d == "C":
            for f, a, b in zip(FIELDS, cols["A"], cols["B"]):
                products[f] += a*b
                if f in EVENTS:
                    missed[f] += int(not (a or b))
                weighted = w.numerator*a+(w.denominator-w.numerator)*b
                for g, v in (("pop", weighted), ("D", b-a)):
                    pair_sums[g, f, 1] += v
                    pair_sums[g, f, 2] += v*v
    assert seen == size
    raw = {g: [F(v, size**(j+1)) for j, v in enumerate(sums[g])] for g in groups}
    prob = {(g, f): F(hits[g, f], size) for g in groups if g in Q for f in EVENTS}
    if d not in oracle.SUPPORT:
        raw["pop"] = [w*x+(1-w)*y for x, y in zip(raw["A"], raw["B"])]
        for f in EVENTS:
            prob["pop", f] = w*prob["A", f]+(1-w)*prob["B", f]
    fixed = d in ("C", "S")
    n = 50 if fixed else 100
    out = {"batch.units": 50 if d == "C" else 100}
    for g in ("pop",) if d == "M" else raw:
        _, mu, r2, r3, r4 = raw[g]
        v = r2-mu**2
        fourth = r4-4*mu*r3+6*mu**2*r2-3*mu**4
        out[g+".Y"], out[g+".V"], out[g+".m4"] = mu, v, fourth
        if g in (*Q, "pop"):
            for f in EVENTS:
                p = out[g+"."+f] = prob[g, f]
                if g != "pop" or not fixed:
                    out[g+".W."+f] = p*(1-p)/n
                    out[g+".miss."+f] = (1-p)**n
        if g == "pop" and fixed:
            out["pop.W.V"] = None
        else:
            out[g+".W.Y"] = v/n
            out[g+".W.V"] = (fourth-v**2)/n+2*v**2/(n*(n-1))
    if fixed:
        for f in FIELDS:
            a, b = out["A."+f], out["B."+f]
            out["D."+f] = b-a
            if d == "S":
                va, vb = out["A.W."+f], out["B.W."+f]
                out["pair.cov."+f] = 0
                out["D.W."+f] = va+vb
                out["pop.W."+f] = w*w*va+(1-w)**2*vb
                if f in EVENTS:
                    out["pop.miss."+f] = ((1-a)*(1-b))**n
            else:
                scale = size if f == "Y" else 1
                out["pair.cov."+f] = F(products[f], size*scale**2)-a*b
                for g, factor in (("D", scale), ("pop", scale*w.denominator)):
                    mu, r2 = (F(pair_sums[g, f, j], size*factor**j) for j in (1, 2))
                    assert mu == out[g+"."+f]
                    out[g+".W."+f] = (r2-mu**2)/n
                if f in EVENTS:
                    out["pop.miss."+f] = F(missed[f], size)**n
    return out


def test_6_grid_matrix():
    counts = Counter()
    for m, (d, w) in product((32, 100), CONFIG[:10]):
        counts["plans"] += 1
        cont = oracle.law(d, 100, w, None)
        grid = enumerate_plan(d, w, m)
        decomp = oracle.decomposition(cont, grid)
        p = plan(d, 100, w, m)
        laws = u.targets(p)
        assert laws.version == VERSION and laws.plan == p
        previous = old.targets(old.Plan(**{**vars(p), "version": old.VERSION}))
        assert previous.version == old.VERSION != VERSION
        exact_map(laws.continuous, cont)
        exact_map(laws.grid, grid)
        exact_map(u.reference(p), grid)
        exact_map(laws.decomposition, decomp)
        for name in ("continuous", "grid", "decomposition"):
            left, right = getattr(laws, name), getattr(previous, name)
            assert left.keys() == right.keys()
            for key in left:
                assert vars(left[key]) == {**vars(right[key]), "version": VERSION}
        for k, v in decomp.items():
            counts["bias" if ".grid_bias." in k else "blocked" if v is None else "mse"] += 1
        if m == 32 and d in Q:
            check(laws.grid, d+".J1", 0 if d == "A" else F(1, 32))
            if d == "A":
                check(laws.grid, "A.W.J2", 0)
                check(laws.decomposition, "A.mse_cont.J2", F(1, 40000))
                check(laws.grid, "A.m4", enumerate_plan("P0", None, m)["P0.m4"])
                assert laws.grid["A.m4"].value != cont["A.m4"]
        if m == 100:
            for k in grid:
                if k.endswith(".Y") and k.count(".") == 1 and not k.startswith("D."):
                    check(laws.decomposition, k[:-1]+"grid_bias.Y", -F(1, 120000))
                if k.split(".", 1)[1] in EVENTS:
                    check(laws.grid, k, cont[k])
    assert counts == dict(plans=20, bias=160, mse=152, blocked=8)


def combine(a, b):
    assert a.plan == b.plan
    hs = {i: pipeline(replace(v, r=i))[1] for i, v in enumerate((a, b))}
    rep = u.repeat(a.plan, hs, 2)
    assert (rep.planned, rep.completed, rep.failed, rep.unexecuted) == (2, 2, 0, 0)
    assert rep.version == VERSION and rep.plan == a.plan and rep.details == hs
    assert rep.available.keys() == rep.series.keys() == hs[0].keys() == hs[1].keys()
    assert len(rep.items) == 2*len(rep.available)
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
            for k in (mean, mc):
                check(rep.items, k, MISS, reason="incomplete planned series")
    return rep


def blocked(s, h, status, groups, fields=FIELDS):
    for g in groups:
        for f in (*fields, *(() if g == "D" else ("V",))):
            check(s, g+"."+f, status)
            check(h, g+"."+f, status)
            for name, op in product(("continuous", "grid"), ("error", "square")):
                check(h, f"{g}.{name}.{op}.{f}", status)
            if f in fields:
                check(s, g+".W."+f, status)
                check(h, g+".W."+f, status)
            if f in EVENTS and g != "D":
                check(s, g+".zero."+f, status)
                check(h, g+".zero."+f, status)


def local_descriptions(s, b, g, state=None):
    records = [r for r in b.rows if r.group == g]
    unit = b.plan.unit
    for f in FIELDS:
        problem = state or (CON if unit != "1" and f != "Y" else None)
        xs = column(records, f)
        check(s, g+".desc."+f, problem or avg(xs), DESC, unit if f == "Y" else "1")
        if f in EVENTS:
            check(s, g+".K."+f, problem or sum(xs), hit_flags(sum(xs), len(xs))+DESC)


def design_failure(b, template, status, local_issues=None, reason=None):
    """Require the complete sample and H schemas, including both event channels."""
    values, flags, _ = sample_values(template.plan, template.rows)
    want, _ = contributions(template.plan, values, flags)
    s, h = pipeline(b)
    assert s.items.keys() == values.keys() and h.keys() == want.keys()
    assert s.pairs is None
    for g in Q:
        local_descriptions(s, b, g, (local_issues or {}).get(g))
    for key in values:
        if not key.startswith(("A.desc.", "B.desc.", "A.K.", "B.K.")):
            check(s, key, status, unit=b.plan.unit if key.endswith(".desc.Y") else "1",
                  reason=reason)
    for key in want:
        check(h, key, status, reason=reason)
    return s, h


@pytest.mark.parametrize("d,cut", tuple(product(("S", "C"), (1, 4, 50))))
def test_7a_8_partial(d, cut):
    full = batch(d, F4 if cut != 50 else [(0, 0)]*50)
    b = replace(full, rows=full.rows[:-cut])
    valid(full)
    values, flags, _ = sample_values(full.plan, full.rows)
    want, tags = contributions(full.plan, values, flags)
    s, h = pipeline(b)
    k = 4 if cut != 50 else 50
    assert s.plan.n == 2*k and s.counts == {"A": k, "B": k-cut} and s.pairs is None
    assert s.items.keys() == values.keys() and h.keys() == want.keys()
    for key, v in values.items():
        if key.startswith("A."):
            check(s, key, v, flags.get(key, ()))
        elif key.startswith("B.desc.") and cut == 1:
            check(s, key, avg(column(b.rows[k:], key.split(".")[-1])), DESC)
        else:
            check(s, key, MISS)
    blocked(s, h, MISS, ("B", "pop", "D"))
    rep = combine(b, full)
    for key, v in want.items():
        g, metric = key.split(".", 1)
        if g == "A":
            check(h, key, v, tags.get(key, ()))
        else:
            check(h, key, MISS, reason="planned rows absent")
        assert rep.series[key][0] == h[key]
        check(rep.details[1], key, v, tags.get(key, ()))
        count = 0 if ".grid." in key else 2 if g == "A" else 1
        assert rep.available[key] == count
        check(rep.items, g+".mean."+metric, v if count == 2 else MISS)
        check(rep.items, g+".mcse2."+metric, 0 if count == 2 else MISS)


@pytest.mark.parametrize("d", ["S", "C"])
def test_7b_levels(d):
    b = batch(d)
    base, ref = valid(b)
    for changes, status in ((dict(w=None), MISS), (dict(source=None), MISS),
                            (dict(partition_ok=False), CON), (dict(partition_ok=None), MISS),
                            (dict(w=F(1, 3)), OUT), (dict(w=-1), BAD), (dict(w=F(11, 10)), BAD)):
        s, h = pipeline(change(b, **changes))
        assert s.pairs == base.pairs
        assert s.items.keys() == base.items.keys() and h.keys() == ref.keys()
        for obj, normal in ((s.items, base.items), (h, ref)):
            for key in normal:
                if (not key.startswith("pop.") or key.startswith(("pop.K.", "pop.zero."))
                        or key.startswith("pop.desc.") and "partition_ok" not in changes):
                    assert obj[key] == normal[key]
                else:
                    check(obj, key, status)
    for changes in (dict(basis=None), dict(design=None), dict(design="unknown"),
                    dict(design="nominal")):
        c = change(b, **changes)
        s, h = pipeline(c)
        blocked(s, h, MISS, ("A", "B", "D", "pop"))
        check(s, "batch.units", MISS)
        for f in FIELDS:
            check(s, "pair.cov."+f, MISS)
        for g in Q:
            local_descriptions(s, c, g)
    tiny = batch(d, ((0, 0),))
    s, h = pipeline(tiny)
    for g, f in product(("A", "B", "pop", "D"), FIELDS):
        check(s, g+"."+f, 0)
        check(h, g+"."+f, 0)
        for obj in (s, h):
            check(obj, g+".W."+f, MISS)
            if g != "D":
                check(obj, g+".V", MISS)
        check(s, "pair.cov."+f, MISS)
        if g != "D" and f in EVENTS:
            check(s, g+".K."+f, 0, ("NO_HITS",))
            check(h, g+".zero."+f, 1, ("NO_HITS", "SAMPLING_ZERO"))
    failed = replace(b, failures=(u.Failure(5, "B", "selected"),))
    s, h = pipeline(failed)
    blocked(s, h, MISS, ("B", "D", "pop"))
    assert s["B.Y"].reason == "selected"
    for key in ref:
        if key.startswith("A."):
            assert h[key] == ref[key]
    s, h = pipeline(change(batch(d, [(0, 0)]*50), partition_ok=False))
    for key in ("pop.Y", "pop.V", "pop.J1", "pop.J2"):
        check(s, key, CON)
        check(h, key, CON)


def test_7b_m_i():
    m = batch("M", [(0, 0)]*100, W[1], labels="A"*100)
    s, _ = valid(m)
    assert s.counts == {"A": 100, "B": 0}
    for f in (*FIELDS, "V", "W.Y", "W.J1", "W.J2"):
        check(s, "pop."+f, 0, ("SINGLE_GROUP_DRAW",))
    for b, g in ((m, "pop"), (batch("A", [(0, 0)]*100), "A")):
        for partial in (replace(b, rows=b.rows[:-1]),
                        replace(b, failures=(u.Failure(4, "A", "selected"),))):
            s, h = pipeline(partial)
            blocked(s, h, MISS, (g,))
            for key in ("batch.units", g+".K.J1", g+".K.J2"):
                check(s, key, MISS)
            assert s.plan.n == 100 and s.counts["A"] == len(partial.rows)
        s, h = pipeline(change(b, dependent=True))
        blocked(s, h, CON, (g,))
        check(s, g+".desc.Y", 0, DESC)
    for changes in (dict(source=None), dict(w=None), dict(basis=None),
                    dict(design=None), dict(design="unknown")):
        s, h = pipeline(change(m, **changes))
        blocked(s, h, MISS, ("pop",))
        check(s, "pop.desc.Y", 0, DESC)
        for f in EVENTS:
            check(s, "pop.K."+f, 0, ("NO_HITS", *DESC))
    for changes, status in ((dict(partition_ok=False), CON), (dict(partition_ok=None), MISS),
                            (dict(unit="kg"), CON), (dict(support_ok=None), MISS)):
        s, h = pipeline(change(m, **changes))
        blocked(s, h, status, ("pop",))
        check(s, "pop.desc.Y", status, unit=s.plan.unit)
        for f in EVENTS:
            check(s, "pop.K."+f, status)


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
        s, h = design_failure(b, good, CON, reason="coordinates")
        for g, f in product(Q, EVENTS):
            check(s, g+".K."+f, hits, hit_flags(hits, 2)+DESC)
            check(s, g+".zero."+f, CON)
            check(s, "pop.K."+f, CON)
            check(s, "pop.zero."+f, CON)
            check(h, "pop.zero."+f, CON)
        for f in FIELDS:
            check(s, "pop.desc."+f, CON)
    s, h = pipeline(alter(bad, 2, y=0))
    blocked(s, h, BAD, ("B", "pop", "D"))
    blocked(s, h, CON, ("A",))
    for k in ("pair.n", "B.desc.Y", "B.K.J1", "B.K.J2", "batch.units"):
        check(s, k, BAD)
    for other, number in ((good, 1), (bad, 0)):
        rep = combine(bad, other)
        assert set(rep.available.values()) == {number}
        for key, records in rep.series.items():
            for i in range(2-number):
                check(rep.details[i], key, CON, reason="coordinates")
                assert records[i] == rep.details[i][key]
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
    base, ref = valid(b)
    if d == "M":
        check(base, "pop.Y", F(3, 2))
    for changes, state in ((dict(unit="kg"), CON), (dict(support_ok=False), CON),
                           (dict(unit=None), MISS), (dict(support_ok=None), MISS)):
        c = change(b, **changes)
        s, h = pipeline(c)
        assert s.items.keys() == base.items.keys() and h.keys() == ref.keys()
        assert s.pairs is None
        for key in base.items:
            g, field = key.split(".", 1)
            if field == "desc.Y" and g != "pop" and c.plan.unit == "kg":
                check(s, key, avg([r.y for r in c.rows if r.group == g]), DESC, "kg")
            elif d == "M" and g in Q and field.startswith("zero."):
                check(s, key, OUT, reason="not a conditional design")
            else:
                check(s, key, state, unit=c.plan.unit if field == "desc.Y" else "1")
        if d == "M" and c.plan.unit == "kg":
            check(s, "A.desc.Y", 0, DESC, "kg")
            check(s, "B.desc.Y", 3, DESC, "kg")
            check(s, "pop.desc.Y", CON, unit="kg")
        if d != "P0":
            for g, f in product(("A", "B", "pop"), EVENTS):
                check(s, g+".K."+f, state)
                check(s, g+".desc."+f, state)
                check(s, g+".zero."+f, OUT if d == "M" and g in Q else state)
        for key in ref:
            check(h, key, state)
        theory = u.reference(c.plan)
        for key in u.reference(b.plan):
            check(theory, key, OUT if d in ("S", "C") and key == "pop.W.V" else state)
        if state == CON:
            rep = combine(c, c)
            assert set(rep.available.values()) == {0}
            for key in ref:
                for i in (0, 1):
                    check(rep.details[i], key, CON)


def lost_pairs(b, good):
    base, ref = valid(good)
    s, h = pipeline(b)
    assert s.pairs is None and s.items.keys() == base.items.keys() and h.keys() == ref.keys()
    for key in base.items:
        if (key in ("batch.units", "pair.n", "pop.V", "pop.V_alt", "D.correction")
                or key.startswith(("pair.cov.", "pop.W.", "D.W."))):
            check(s, key, MISS)
        else:
            assert s[key] == base[key]
    for key in ref:
        if (key.startswith(("pop.W.", "D.W.", "pop.zero."))
                or key.startswith("pop.") and key.endswith(".V")):
            check(h, key, MISS)
        else:
            assert h[key] == ref[key]


def test_7f_pair_evidence():
    for b in (batch("C"), mismatch("none", True)):
        lost_pairs(replace(b, rows=tuple(replace(a, pair=None) for a in b.rows)), b)
        lost_pairs(alter(b, -1, pair=None), b)
        if b.plan.m:
            base, ref = valid(b)
            s, h = pipeline(change(b, w=None))
            check(s, "pair.n", 2)
            for obj, normal in ((s.items, base.items), (h, ref)):
                for key in normal:
                    if key.startswith("pop.") and not key.startswith(("pop.K.", "pop.zero.", "pop.desc.")):
                        check(obj, key, MISS)
                    else:
                        assert obj[key] == normal[key]
            for f in EVENTS:
                check(h, "pop.zero."+f, 1, ("NO_HITS", "SAMPLING_ZERO"))
                check(h, "D.W."+f, 0)


def test_7_remaining_domain_and_priority():
    b = batch("C")
    for change_row in (dict(key=0), dict(pair=2), dict(y=0), dict(z=4)):
        s, h = pipeline(alter(b, -1, **change_row))
        blocked(s, h, BAD, ("B", "pop", "D"))
    for w in (None, W[0]):
        c = change(alter(b, -1, x=0, y=2), w=w)
        design_failure(c, b, CON, reason="coordinates")
    for kwargs, state in ((dict(n=-2), BAD), (dict(n=9), BAD), (dict(m=0), BAD),
                          (dict(design="other"), OUT), (dict(target="physical"), OUT),
                          (dict(target="observation"), OUT)):
        c = change(b, **kwargs)
        for obj in (u.summarize(c), u.reference(c.plan)):
            for key in ("pop.Y", "pop.W.J2", "pop.V", "pop.J1"):
                check(obj, key, state, target=c.plan.target)
    check(u.reference(plan("A", 0)), "A.Y", BAD)
    check(u.reference(u.Plan("I", 2, "other", basis="known")), "other.Y", OUT)
    check(u.summarize(batch("A", [(0, 0)]*2, m=32)), "A.Y", BAD)
    for c in (change(batch("S"), shared=True), change(b, design="S")):
        design_failure(c, batch("S"), CON)
    for v in (-1, F(11, 10)):
        with pytest.raises(ValueError):
            u.zero_reason(miss=v)
    for changes in (dict(unit="cm"), dict(support_ok=False)):
        s, h = pipeline(change(b, **changes))
        blocked(s, h, CON, ("A", "B", "pop", "D"))


@pytest.mark.parametrize("g,other,i,j,mu", [
    ("B", "A", 7, 3, F(25, 16)), ("A", "B", 3, 7, F(33, 16)),
])
@pytest.mark.parametrize("reverse", [False, True])
def test_r4_members(g, other, i, j, mu, reverse):
    def ordered(b):
        return replace(b, rows=b.rows[::-1]) if reverse else b

    b = batch("C")
    good = ordered(b)
    _, ref = valid(good)
    lost_pairs(ordered(alter(b, i, pair=None)), good)
    design_failure(ordered(alter(b, i, x=0, y=2)), good, CON, reason="coordinates")
    design_failure(ordered(alter(b, i, key=0)), good, BAD, dict.fromkeys(Q, BAD))
    duplicate = alter(b, i, pair=2)
    bad = ordered(duplicate)
    original = tuple(bad.rows)
    s, h = design_failure(bad, good, BAD, {g: BAD}, "duplicate pair member")
    assert bad.rows == original and [r.key for r in bad.rows] == [r.key for r in good.rows]
    assert s.counts == {"A": 4, "B": 4} and not s.failures
    assert s.metadata["planned_independent_units"] == 4
    assert s.metadata["completed"] == 8 and s.metadata["planned"] == 8
    check(s, other+".desc.Y", mu, DESC)
    for f, hits in zip(EVENTS, (2, 1) if other == "A" else (3, 2)):
        check(s, other+".desc."+f, F(hits, 4), DESC)
        check(s, other+".K."+f, hits, DESC)
        check(s, "pop.K."+f, BAD)
        check(s, "pop.zero."+f, BAD)
        check(h, other+".zero."+f, BAD)
    kg, _ = design_failure(change(bad, unit="kg"), good, BAD, {g: BAD})
    check(kg, other+".desc.Y", mu, DESC, "kg")
    design_failure(change(bad, support_ok=None), good, BAD, {g: BAD, other: MISS})
    design_failure(ordered(alter(duplicate, j, y=0)), good, BAD, dict.fromkeys(Q, BAD))
    rep = combine(bad, good)
    assert rep.available.keys() == ref.keys()
    for key in ref:
        assert rep.series[key][0] == h[key] and rep.series[key][1] == ref[key]
        assert rep.available[key] == (0 if ".grid." in key else 1)
        scope, metric = key.split(".", 1)
        for op in ("mean", "mcse2"):
            check(rep.items, f"{scope}.{op}.{metric}", MISS)


def test_8_streams():
    before = random.getstate()
    seeds, budget = set(), 0
    for i, j, r in product(range(11), range(3), range(100)):
        seed = u.seed_for(i, j, r)
        assert type(seed) is int and seed == 1700000+10000*i+1000*j+r
        seeds.add(seed)
        p = u.cell(i, j)
        assert type(p.n) is int and p.n == (100, 400, 1600)[j]
        budget += p.n
    assert (len(seeds), budget) == (3300, 2310000)
    for w, digit in zip(W, (5, 9)):
        assert [u.label(w, k) for k in (digit-1, digit)] == ["A", "B"]
    for i, (d, w) in enumerate(CONFIG):
        m = 32 if i == 10 else 100
        p = u.cell(i, 0)
        assert p.design == ("I" if d in oracle.SUPPORT else d)
        assert p.condition == (d if d in oracle.SUPPORT else None)
        assert (p.n, p.m, p.w, p.basis, p.source) == (
            100, m, w, VERSION+" §1.1", VERSION+" §1.1" if w else None)
        seed = 1700000+10000*i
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
        b = u.generate(p, seed)
        assert b.r == 0 and b.seed == seed and b.plan == p
        assert tuple(stream) == b.draws and all(type(x) is int for x in b.draws)
        assert b.rows == tuple(expected)
        for a, e in zip(b.rows, expected, strict=True):
            assert (a.key, a.group, a.pair, a.x, a.z, a.y) == (e.key, e.group, e.pair, e.x, e.z, e.y)
            assert type(a.key) is int and (a.pair is None or type(a.pair) is int)
            assert all(type(v) in (int, F) for v in (a.x, a.z, a.y))
            if e.group in Q:
                result = u.events(a.y)
                assert result == (int(e.y > F(3, 2)), int(e.y > F(9, 4)))
                assert all(type(v) is int for v in result)
        s, _ = valid(b, expected)
        if i in (7, 9):
            check(s, "pop.desc.Y", F(309659 if i == 7 else 345401, 1000000), DESC)
            check(s, "pop.Y", F(1474543, 5000000) if i == 7 else F(313401, 1000000))
        assert random.getstate() == before


def test_8_repeat_failure_and_omission():
    a, b = (batch("P0", [(i, 0)]*2) for i in (0, 1))
    valid(a)
    valid(b)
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
        for key in ("P0.mean.Y", "P0.mcse2.Y"):
            check(r.items, key, MISS)
        assert r.series["P0.Y"][1].reason == ("failed: synthetic failure" if failed else "unexecuted")
    details = rep.details
    del details[1]["P0.W.Y"]
    r = u.repeat(a.plan, details, 2)
    assert r.completed == 2 and r.available["P0.W.Y"] == 1 and r.available["P0.Y"] == 2
    assert r.series["P0.W.Y"][1].reason == "field absent"
    for k in ("P0.mean.W.Y", "P0.mcse2.W.Y"):
        check(r.items, k, MISS)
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
    p = old.Plan(**{**vars(b.plan), "version": old.VERSION})
    prior = old.Batch(p, b.rows, r=1)
    for other in (dict(h), {k: v.value for k, v in h.items()}, h, old.compare(old.summarize(prior))):
        with pytest.raises(ValueError):
            u.repeat(b.plan, {0: h, 1: other}, 2)
    with pytest.raises(ValueError):
        u.summarize(prior)
    with pytest.raises(ValueError):
        u.compare(old.summarize(prior))
    with pytest.raises(ValueError):
        u.compare(a, old.targets(p))
    for v in (old.VERSION, "UQ-SAMPLE-01-r2"):
        with pytest.raises(ValueError):
            u.compare(replace(a, version=v))
        with pytest.raises(ValueError):
            u.compare(a, replace(u.targets(b.plan), version=v))
        with pytest.raises(ValueError):
            u.summarize(change(b, version=v))
        h.version = v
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


def test_8_history_read_only():
    # Reuse the fixed, purely archival audit (manifest hashes, plans, starts,
    # diagnostics and ledger). No r2/r3 batch is fed to the r4 pipeline.
    oracle.test_8_history_read_only()

    def lines(name):
        with (oracle.ARCHIVE/name).open(encoding="utf-8") as fp:
            for line in fp:
                yield json.loads(line)

    batches, cells = lines("batches.jsonl"), lines("cells.jsonl")
    for i, j in product(range(11), range(3)):
        d, w = CONFIG[i]
        n, m = (100, 400, 1600)[j], (32 if i == 10 else 100)
        cont, grid = (oracle.law(d, n, w, size) for size in (None, m))
        laws = u.targets(u.cell(i, j))
        exact_map(laws.continuous, cont)
        exact_map(laws.grid, grid)
        exact_map(laws.decomposition, oracle.decomposition(cont, grid))
        data = defaultdict(list)
        for r in range(100):
            b = next(batches)
            assert (b["i"], b["j"], b["r"]) == (i, j, r)
            values, flags = oracle.unpack(b["items"])
            expected = oracle.expected_h(values, flags, cont, grid)
            assert oracle.unpack(b["H"]) == expected
            for key, value in expected[0].items():
                data[key].append(value)
        cell = next(cells)
        assert (cell["i"], cell["j"]) == (i, j)
        assert cell["available"] == dict.fromkeys(data, 100)
        want = {}
        for key, xs in data.items():
            g, metric = key.split(".", 1)
            assert len(xs) == 100
            total = sum(xs)
            want[g+".mean."+metric] = F(total, 100)
            want[g+".mcse2."+metric] = F(100*sum(x*x for x in xs)-total**2, 100**2*99)
        assert oracle.unpack(cell["H"]) == (want, {})
    assert next(batches, None) is next(cells, None) is None
