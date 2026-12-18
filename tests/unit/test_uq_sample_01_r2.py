"""Developer tests for r2 §6. No formal experiment here."""

from collections import Counter
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction as F
from itertools import product
from math import comb
import random

import pytest

from src.sciuq import sample as u


W = (F(1, 2), F(9, 10))
Q = {"A": F(1, 100), "B": F(1, 25)}
X4 = ((0, 0), (F(1, 2), 1), (1, F(49, 50)), (1, 1))


def plan(d, n, w=None, m=None):
    if d in ("P0", "P1", "A", "B"):
        return u.Plan("I", n, d, m=m, basis="stipulated")
    return u.Plan(d, n, w=w, m=m, basis="stipulated", source="§1")


def fixture(d, coords=X4, w=W[0], m=None):
    groups = ("A", "B") if d in ("C", "S") else (d,)
    rows = []
    for g in groups:
        for i, (x, z) in enumerate(coords):
            rows.append(u.Row(len(rows), g, x, z, u.response(g, x, z), i if d == "C" else None))
    return u.Batch(plan(d, len(rows), w if len(groups) == 2 else None, m), tuple(rows))


def check(result, **expected):
    for key, value in expected.items():
        item = result[key.replace("_", ".")]
        assert item.status == "OK" and item.unit == "1" and item.target == "simulation"
        assert type(item.value) in (int, F) and item.value == value, (key, item, value)


def absent(result, state, *keys):
    for key in keys:
        a = result[key]
        assert a.status == state and a.reason and a.value is None, (key, a)


def raw_check(ref, g, raw, n):
    _, a, b, c, d = raw
    v = b-a*a
    m4 = sum(comb(4, j)*raw[j]*(-a)**(4-j) for j in range(5))
    wv = (m4-v*v)/n+2*v*v/(n*(n-1))
    if n == 2:
        # E[((Y1-Y2)^2/2)^2] - V²
        assert wv == sum(comb(4, j)*raw[j]*raw[4-j]*(-1)**j for j in range(5))/4-v*v
    check(ref, **{g+"_"+k: t for k, t in (
        ("Y", a), ("V", v), ("m4", m4), ("W_Y", v/n), ("W_V", wv))})


@pytest.mark.parametrize("n", [2, 100, 400])
def test_1_raw(n):
    for g in ("P0", "P1", "A", "B", "M"):
        for w in W if g == "M" else (None,):
            if g.startswith("P"):
                raw = [sum(F(comb(j, l)*int(g[1])**l, (2*j-l+1)*(l+1))
                           for l in range(0, j+1, 2)) for j in range(5)]
            else:
                t = w*Q["A"]+(1-w)*Q["B"] if w else Q[g]
                raw = [sum(F(comb(j, l)*2**l, 2*(j-l)+1)*(t if l else 1)
                           for l in range(j+1)) for j in range(5)]
            ref = u.reference(plan(g, n, w))
            raw_check(ref, "pop" if w else g, raw, n)
            if g == "A":
                check(ref, A_m4=F(16, 945)+F(1092597, 6250000))
            if g == "P0":
                check(ref, P0_V=F(4, 45), P0_m4=F(16, 945))
            if g == "P1":
                check(ref, P1_V=F(1, 5), P1_m4=F(709, 4725))
            if n == 400:
                prev = u.reference(plan(g, 100, w))
                name = "pop" if w else g
                assert prev[name+".W.Y"].value == 4*ref[name+".W.Y"].value
                assert prev[name+".V"] == ref[name+".V"]


def test_2_arithmetic():
    b = fixture("P0", [(0, 0), (W[0], 0), (1, 0)])
    s = u.summarize(b)
    check(s, P0_Y=F(5, 12), P0_V=F(13, 48), P0_W_Y=F(13, 144))
    assert s == u.summarize(replace(b, rows=b.rows[::-1]))
    check(u.summarize(fixture("P0", [(1, 0)]*2)), P0_V=0)
    s = u.summarize(fixture("P0", [(1, 0)]))
    check(s, P0_Y=1)
    absent(s, u.MISSING, "P0.V", "P0.W.Y")
    ref = u.reference(s.plan)
    check(ref, P0_W_Y=F(4, 45))
    absent(ref, u.MISSING, "P0.W.V")
    inputs = list(product([F(i, 4) for i in (-3, -1, 1, 3)], repeat=2))
    vv = [u.summarize(fixture("P0", pair, m=2))["P0.V"].value
          for pair in product(inputs, repeat=2)]
    assert sum(vv)/len(vv) == F(1, 16)
    assert sum((x-F(1, 16))**2 for x in vv)/len(vv) == F(1, 256)
    check(u.reference(plan("P0", 2, m=2)), P0_V=F(1, 16), P0_W_V=F(1, 256))
    assert u.generate(plan("P0", 2, m=2), 1).status == u.OUT
    assert u.reference(plan("M", 2, W[1])) == u.reference(plan("M", 2, F(18, 20)))


@pytest.mark.parametrize("bad", [0.9, True, "0.9", Decimal("0.9"), -1, F(11, 10)])
def test_2_types(bad):
    b = fixture("C")
    s = u.summarize(replace(b, plan=replace(b.plan, w=bad)))
    absent(s, u.INVALID, "pop.Y", "pop.W.J1", "pop.V")
    check(s, D_Y=F(1, 2))
    absent(u.reference(plan("A", bad)), u.INVALID, "A.Y")
    assert u.generate(plan("A", 2, m=32), bad if type(bad) is not int else True).status == u.INVALID
    with pytest.raises(ValueError):
        u.zero_reason(miss=bad)
    with pytest.raises(ValueError):
        u.response("A", 0.0, 0)
    for key in ("x", "z", "y", "key", "pair"):
        rows = (replace(b.rows[0], **{key: 0.0}),)+b.rows[1:]
        absent(u.summarize(replace(b, rows=rows)), u.INVALID, "pop.Y")


@pytest.mark.parametrize("g", ["A", "B"])
def test_3_events(g):
    b = fixture(g, [(0, 0), (1, 1-Q[g]), (W[0], 1), (1, 1)])
    assert [(a.y, *u.events(a.y)) for a in b.rows] == [
        (0, 0, 0), (1, 0, 0), (F(9, 4), 1, 0), (3, 1, 1)]
    s = u.summarize(b)
    check(s, **{g+"_K_J1": 2, g+"_K_J2": 1})
    for coords, flag in (([(0, 0), (1, 1-Q[g])], "NO_HITS"), ([(1, 1)]*2, "ALL_HITS")):
        s = u.summarize(fixture(g, coords))
        for f in ("J1", "J2"):
            assert s[g+".K."+f].flags == (flag,)
            assert s[g+".W."+f].value == 0
    check(u.reference(plan(g, 100)), **{g+"_miss_J1": (1-Q[g])**100,
                                        g+"_miss_J2": (1-Q[g]/2)**100})


def test_3_zero():
    for m, flag in ((100, "SAMPLING_ZERO"), (32, "GRID_EXCLUSION")):
        s = u.summarize(fixture("A", [(F(1, 2*m),)*2]*2, m=m))
        for f in ("J1", "J2"):
            assert s["A.K."+f].value == 0
            assert u.compare(s)["A.zero."+f].flags == ("NO_HITS", flag)
    assert u.t_support_diagnostic() == "IMPOSSIBLE_EVENT"
    assert u.zero_reason() == "UNRESOLVED"
    with pytest.raises(ValueError):
        u.zero_reason(miss=0)


def design_check(p, a, b, va, vb, dvar, f):
    w, n = p.w, p.n
    ref = u.reference(p)
    target = w*a+(1-w)*b
    v = w*va+(1-w)*vb+w*(1-w)*(b-a)**2
    k = n//2
    if p.design == "M":
        wm, units = v/n, n
        if f != "Y":
            miss = (1-target)**n
    else:
        vd = dvar if p.design == "C" else va+vb
        wm, units = (w*va+(1-w)*vb-w*(1-w)*vd)/k, k if p.design == "C" else n
        if f != "Y":
            miss = (1-b)**k if p.design == "C" else (1-a)**k*(1-b)**k
        check(ref, **{"D_"+f: b-a, "D_W_"+f: vd/k})
    check(ref, batch_units=units, **{"pop_"+f: target, "pop_W_"+f: wm})
    if f == "Y":
        check(ref, pop_V=v)
    else:
        check(ref, **{"pop_miss_"+f: miss})


@pytest.mark.parametrize("w", W)
@pytest.mark.parametrize("d", ["M", "S", "C"])
def test_4_design(d, w):
    p = plan(d, 100, w)
    for f, offset, scale, prob in (("Y", F(1, 3), 2, 1), ("J1", 0, 1, 1), ("J2", 0, 1, W[0])):
        a, b = (v*prob for v in Q.values())
        vu = F(4, 45) if f == "Y" else 0
        design_check(p, offset+scale*a, offset+scale*b, vu+scale**2*a*(1-a),
                     vu+scale**2*b*(1-b), scale**2*(b-a)*(1-b+a), f)
        if w == W[1] and f != "J1":
            assert offset+scale*(a+b)/2-u.reference(p)["pop."+f].value == (
                F(3, 125) if f == "Y" else F(3, 500))


def avg(v):
    return F(sum(v), len(v))


def var(v):
    m = avg(v)
    return sum((x-m)**2 for x in v)/(len(v)-1)


def test_5_pair():
    b = fixture("C")
    c = u.summarize(b)
    check(c, pop_Y=F(29, 16), D_Y=W[0], pair_cov_Y=F(89, 64), pop_W_Y=F(105, 256),
          D_W_Y=F(1, 4), pop_V=F(121, 64))
    assert c["pop.V_alt"].value == F(121, 64)
    assert c == u.summarize(replace(b, rows=b.rows[:4]+b.rows[4:][::-1]))
    for f, col in zip(u.FIELDS, zip(*[(a.y, *u.events(a.y)) for a in b.rows])):
        pairs = list(zip(col[:4], col[4:]))
        assert c["pop.W."+f].value == var([avg(t) for t in pairs])/4
        assert c["D.W."+f].value == var([y-x for x, y in pairs])/4
    s = u.summarize(fixture("S"))
    check(s, pop_W_Y=F(121, 512), pop_V=F(879, 512),
          D_correction=-F(89, 128))
    assert s["pop.V_alt"].value == F(879, 512)
    assert s["D.correction"].flags == ("NEGATIVE_CORRECTION",)
    assert s.pairs is None


@pytest.mark.parametrize("m", [32, 100])
def test_6_grid(m):
    # Enumerate signed inputs with integer powers, not the production h_j formula.
    d = 2*m
    scale = d*d
    sums = {g: [0]*5 for g in ("P0", "P1", "A", "B")}
    hits = Counter()
    for x, z in product(range(1-d, d, 2), repeat=2):
        y = {"P0": x*x, "P1": x*(x+z)}
        for g, cutoff in (("A", 99), ("B", 96)):
            y[g] = x*x+2*scale*int(100*abs(z) > cutoff*d)
            hits[g, "J1"] += 2*y[g] > 3*scale
            hits[g, "J2"] += 4*y[g] > 9*scale
        for g in sums:
            for j in range(5):
                sums[g][j] += y[g]**j
    raw = {g: [F(x, scale**(j+1)) for j, x in enumerate(row)] for g, row in sums.items()}
    for g in raw:
        p = plan(g, 100, m=m)
        ref = u.reference(p)
        raw_check(ref, g, raw[g], 100)
        laws = u.targets(p)
        for event in ("J1", "J2") if g in Q else ():
            t = F(hits[g, event], scale)
            check(ref, **{g+"_"+event: t, g+"_W_"+event: t*(1-t)/100,
                          g+"_miss_"+event: (1-t)**100})
            assert t == (Q[g] if m == 100 else (F(0) if g == "A" else F(1, 32)))/(1 if event == "J1" else 2)
        if m == 100:
            assert laws.decomposition[g+".grid_bias.Y"].value == -F(1, 120000)
        if m == 32 and g == "A":
            key, value = "A.mse_cont.J2", F(1, 40000)
            item = laws.decomposition[key]
            assert item.status == "OK" and item.unit == "1" and item.target == "simulation"
            assert type(item.value) in (int, F) and item.value == value, (key, item, value)
            check(ref, A_W_J2=0)
            assert ref["A.m4"].value == u.reference(plan("P0", 100, m=m))["P0.m4"].value
            assert ref["A.m4"].value != laws.continuous["A.m4"].value
    for w, design in product(W, ("M", "S", "C")):
        p = plan(design, 100, w, m)
        laws = u.targets(p)
        if design == "M":
            raw_check(laws.grid, "pop", [w*a+(1-w)*b for a, b in zip(raw["A"], raw["B"])], 100)
        else:
            for g in Q:
                raw_check(laws.grid, g, raw[g], 50)
            absent(laws.decomposition, u.OUT, "pop.mse_cont.V")
        for f in u.FIELDS:
            if f == "Y":
                a, b = (raw[g][1] for g in Q)
                va, vb = (raw[g][2]-raw[g][1]**2 for g in Q)
                dv = 2*(b-a)-(b-a)**2
            else:
                a, b = (F(hits[g, f], scale) for g in Q)
                va, vb, dv = a*(1-a), b*(1-b), (b-a)*(1-b+a)
            design_check(p, a, b, va, vb, dv, f)
        for g, f in u.estimands(p):
            if p.fixed and g == "pop" and f == "V":
                continue
            k = g+"."+f
            bias = laws.grid[k].value-laws.continuous[k].value
            assert laws.decomposition[g+".mse_cont."+f].value == (
                laws.grid[g+".W."+f].value+bias*bias)


@pytest.mark.parametrize("d", ["S", "C"])
def test_7_partial(d):
    b = fixture(d)
    for change in (dict(w=None), dict(source=None)):
        s = u.summarize(replace(b, plan=replace(b.plan, **change)))
        check(s, D_Y=W[0], pop_K_J1=5, pop_K_J2=3)
        assert s["D.W.Y"].status == s["A.V"].status == u.OK
        absent(s, u.MISSING, "pop.Y", "pop.W.Y", "pop.J1", "pop.V")
    for change in (dict(basis=None), dict(design=None), dict(design="nominal")):
        s = u.summarize(replace(b, plan=replace(b.plan, **change)))
        assert s["A.desc.Y"].flags == ("DESCRIPTIVE_ONLY",)
        absent(s, u.MISSING, "pop.Y", "pop.W.Y", "D.Y", "D.W.Y")
    for cut in (1, 4):
        s = u.summarize(replace(b, rows=b.rows[:-cut]))
        assert s["A.Y"].status == u.OK and s.counts["B"] == 4-cut
        absent(s, u.MISSING, "B.Y", "D.Y", "pop.Y", "pop.zero.J1", "pop.V")
    s = u.summarize(fixture(d, X4[:1]))
    check(s, pop_Y=0, D_Y=0, pop_K_J1=0)
    absent(s, u.MISSING, "pop.V", "pair.cov.Y", "D.W.J1", "pop.W.Y", "A.V")
    b50 = fixture(d, X4[:1]*50)
    absent(u.summarize(replace(b50, rows=b50.rows[:50])), u.MISSING, "pop.Y", "B.Y")
    absent(u.summarize(replace(b50, plan=replace(b50.plan, partition_ok=False))),
           u.CONFLICT, "pop.Y", "pop.V")


def test_7_pair_conflicts():
    b = fixture("C")
    s = u.summarize(replace(b, rows=tuple(replace(a, pair=None) for a in b.rows)))
    check(s, pop_Y=F(29, 16), D_Y=W[0], pop_J1=F(5, 8))
    absent(s, u.MISSING, "pair.n", "pair.cov.Y", "pop.W.Y", "D.W.Y", "pop.V")
    assert s.pairs is None
    rows = b.rows[:-1]+(replace(b.rows[-1], x=0, y=2),)
    for w in (W[0], None):
        s = u.summarize(replace(b, rows=rows, plan=replace(b.plan, w=w)))
        absent(s, u.CONFLICT, "pair.cov.Y", "pop.W.Y", "pop.Y", "D.Y")
        assert s["B.desc.Y"].status == u.OK
    for change in (dict(key=0), dict(pair=2), dict(y=0), dict(z=4)):
        absent(u.summarize(replace(b, rows=b.rows[:-1]+(replace(b.rows[-1], **change),))),
               u.INVALID, "pop.Y")
    for state, change in ((u.OUT, dict(w=F(1, 3))), (u.OUT, dict(target="physical")),
                          (u.OUT, dict(design="other")), (u.CONFLICT, dict(unit="cm")),
                          (u.CONFLICT, dict(support_ok=False)), (u.INVALID, dict(n=-2)),
                          (u.INVALID, dict(n=9))):
        absent(u.summarize(replace(b, plan=replace(b.plan, **change))), state, "pop.Y")
    b = fixture("S")
    absent(u.summarize(replace(b, plan=replace(b.plan, shared=True))), u.CONFLICT, "pop.Y")


def test_7_m_and_i():
    b = fixture("A", [(0, 0)]*100)
    for p in (b.plan, plan("M", 100, W[1])):
        g = p.condition or "pop"
        c = replace(b, plan=p)
        absent(u.summarize(replace(c, rows=b.rows[:-1])), u.MISSING, g+".Y", g+".zero.J2")
        absent(u.summarize(replace(c, plan=replace(p, dependent=True))), u.CONFLICT, g+".W.Y")
        s = u.summarize(replace(c, failures=(u.Failure(4, "A", "selected"),)))
        absent(s, u.MISSING, g+".Y", g+".zero.J1")
        assert s.failures[0].reason == "selected"
    s = u.summarize(c)
    check(s, pop_Y=0, pop_W_Y=0, pop_J2=0, pop_V=0)
    assert "SINGLE_GROUP_DRAW" in s["pop.Y"].flags
    for change in (dict(w=None), dict(source=None), dict(design="unknown")):
        s = u.summarize(replace(c, plan=replace(p, **change)))
        check(s, pop_desc_Y=0, pop_K_J1=0)
        absent(s, u.MISSING, "pop.Y", "pop.W.Y", "pop.J1")
    b = fixture("A", [(0, 0)]*2, m=32)
    absent(u.summarize(b), u.INVALID, "A.Y")


def test_8_replay():
    before = random.getstate()
    seeds = {u.seed_for(i, j, r) for i, j, r in product(range(11), range(3), range(100))}
    assert len(seeds) == 3300
    assert sum(u.cell(i, j).n*100 for i, j in product(range(11), range(3))) == 2310000
    for w, digit in zip(W, (5, 9)):
        assert (u.label(w, digit-1), u.label(w, digit)) == ("A", "B")
    for i, d in enumerate(("P0", "P1", "A", "B", "M", "M", "S", "S", "C", "C", "A")):
        p = u.cell(i, 0)
        m = 32 if i == 10 else 100
        seed = 1700000+10000*i
        assert u.seed_for(i, 0, 0) == seed
        b = u.generate(p, seed)
        rand = random.Random(seed).randrange
        expected = []
        for l in range(50 if d == "C" else 100):
            if d == "M":
                groups = ["A" if rand(10) < (5 if i == 4 else 9) else "B"]
            elif d == "S":
                groups = ["A" if l < 50 else "B"]
            else:
                groups = ["A", "B"] if d == "C" else [d]
            x, z = [F((2*rand(2)-1)*(2*rand(m)+1), 2*m) for _ in range(2)]
            for g in groups:
                y = x*x+(2*int(abs(z) > 1-Q[g]) if g in Q else int(g == "P1")*x*z)
                expected.append(u.Row(len(expected), g, x, z, y, l if d == "C" else None))
        assert b.rows == tuple(expected)
        s = u.summarize(b)
        for f in p.fields:
            col = [(a.y if f == "Y" else int(a.y > (F(3, 2) if f == "J1" else F(9, 4))))
                   for a in expected]
            for g in ("A", "B") if p.fixed else (p.condition or "pop",):
                data = [v for a, v in zip(expected, col) if not p.fixed or a.group == g]
                check(s, **{g+"_"+f: avg(data), g+"_W_"+f: var(data)/len(data)})
                if f == "Y":
                    assert s[g+".V"].value == var(data)
                else:
                    assert s[g+".K."+f].value == sum(data)
            if p.fixed:
                a, bcol = ([v for v, row in zip(col, expected) if row.group == g] for g in Q)
                w = W[i % 2]
                wm = (var([w*x+(1-w)*y for x, y in zip(a, bcol)]) if d == "C" else
                      w*w*var(a)+(1-w)**2*var(bcol))/50
                wd = (var([y-x for x, y in zip(a, bcol)]) if d == "C" else var(a)+var(bcol))/50
                check(s, **{"pop_"+f: w*avg(a)+(1-w)*avg(bcol), "pop_W_"+f: wm,
                            "D_"+f: avg(bcol)-avg(a), "D_W_"+f: wd})
                if f == "Y":
                    check(s, pop_V=w*var(a)+(1-w)*var(bcol)+w*(1-w)*((avg(bcol)-avg(a))**2-wd))
    assert random.getstate() == before


def test_8_repeat():
    p = plan("P0", 2)
    details = {i: u.compare(u.summarize(replace(fixture("P0", [(i, 0)]*2), r=i))) for i in (0, 1)}
    s = u.repeat(p, details, 2)
    check(s.items, P0_mean_Y=W[0], P0_mean_continuous_error_Y=F(1, 6),
          P0_mean_continuous_square_Y=F(5, 18), P0_mean_W_Y=0,
          P0_mcse2_Y=F(1, 4), P0_mcse2_continuous_square_Y=F(1, 36))
    for failed in (0, 1):
        data = {0: details[0]}
        if failed:
            data[1] = "failed"
        s = u.repeat(p, data, 2)
        assert (s.completed, s.failed, s.unexecuted, s.details) == (1, failed, 1-failed, data)
        absent(s.items, u.MISSING, "P0.mean.Y", "P0.mcse2.Y")
