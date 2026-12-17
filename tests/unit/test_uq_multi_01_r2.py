"""Developer checks for all eight r2 groups. Not independent verification."""

from fractions import Fraction as F
from math import comb

import pytest

from src.sciuq.multi import conditional_quantiles, evaluate


X = [["X"], ["Z"]]
Z = [["Z"], ["X"]]
TIE = [["X", "Z"]]
HALF, HIGH = F(1, 2), F(39, 40)
FIRST, SECOND = F(3, 2), F(9, 4)
GROUPS = [("A", F(1, 100)), ("B", F(1, 25))]
POP = dict(scope="population", disjoint=True, exhaustive=True, aligned=True,
           weight_basis="synthetic r2 §5.5")


def ask(name, metric, **changes):
    model = "T-v1" if name in ("A", "B", "A+B") else name[0] + "-v1"
    options = dict(model=model, law="r2", target="simulation",
                   scope="conditional", inputs=("X", "Z")) | changes
    result = evaluate(name, metric, **options)
    assert result["record"] == result["condition"] == name
    assert result["metric"] == metric and result["unit"] == "1"
    assert result["assumptions"]["law"] == options["law"]
    for key in ("scope", "target", "inputs", "model"):
        assert result[key] == options[key]
    for key in changes.keys() - {"scope", "target", "inputs", "model", "law"}:
        assert result["params"][key] == changes[key]
    return result


def exact_numbers(values):
    if isinstance(values, dict):
        for value in values.values():
            exact_numbers(value)
    elif isinstance(values, tuple):
        for value in values:
            exact_numbers(value)
    elif values is not None and not isinstance(values, str):
        assert type(values) in (int, F)


def ok(result, ranking=None):
    assert result["status"] == "OK" and result["reason"] is None
    assert result["support"] and result["assumptions"]["basis"]
    assert result["ranking"] == ranking
    exact_numbers(result["values"])
    return result["values"]


def rejected(result, status, trigger):
    assert result["status"] == status and trigger in result["reason"]
    assert result["values"] is result["ranking"] is None


def decomposition(result, raw, s, interaction, st, rank, pi=None):
    expected = dict(V=sum(raw), raw=raw, S=s, S_XZ=interaction, ST=st)
    if pi is not None:
        expected["pi"] = pi
        assert sum(raw) == pi*(1-pi)
    assert ok(result, dict(S=rank, ST=rank)) == expected
    assert sum(s) + interaction == 1


def allocations(name, total, forward, reverse, shares, rank):
    assert ok(ask(name, "shapley"), dict(phi=rank)) == dict(
        V=total, v_X=forward[0], v_Z=reverse[1],
        delta_XZ=forward, delta_ZX=reverse, phi=shares)


# 1. X=N1, Z=r*N1+sqrt(1-r²)*N2, and interchange X and Z.
@pytest.mark.parametrize("name,r,total,forward,reverse,shares,rank", [
    ("L0", 0, 5, (1, 4), (1, 4), (F(1, 5), F(4, 5)), Z),
    ("L+", HALF, 7, (4, 3), (F(3, 4), F(25, 4)), (F(19, 56), F(37, 56)), Z),
    ("L-", -HALF, 3, (0, 3), (F(3, 4), F(9, 4)), (F(1, 8), F(7, 8)), Z),
    ("L+全", 1, 9, (9, 0), (0, 9), (HALF, HALF), TIE),
    ("L-全", -1, 1, (1, 0), (0, 1), (HALF, HALF), TIE),
])
def test_gaussian_orders(name, r, total, forward, reverse, shares, rank):
    if abs(r) == 1:
        assert total == (1+2*r)**2
        assert forward == (total, 0) and reverse == (0, total)
    else:
        assert forward == ((1+2*r)**2, 4*(1-r*r))
        assert reverse == (1-r*r, (r+2)**2)
    assert sum(forward) == sum(reverse) == total
    result = ask(name, "moments", r=r)
    assert result["support"] == "R"
    assert ok(result) == dict(covariance=r, mean=0, V=total)
    allocations(name, total, forward, reverse, shares, rank)
    independent = ask(name, "sobol")
    if r:
        rejected(independent, "INCOMPATIBLE", "dependent inputs")
    else:
        decomposition(independent, (1, 4, 0), shares, 0, shares, Z)


def moment(n):
    """Integral of u**n / 2 from -1 to 1."""
    return F(1-(-1)**(n+1), 2*(n+1))


# 2. Integrate the expanded polynomial on the square.
@pytest.mark.parametrize("b,total,s,interaction,st", [
    (0, F(4, 45), (1, 0), 0, (1, 0)),
    (1, F(1, 5), (F(4, 9), 0), F(5, 9), (1, F(5, 9))),
])
def test_interaction(b, total, s, interaction, st):
    name = f"P{b}"
    mean = moment(2) + b*moment(1)**2
    second = moment(4) + 2*b*moment(3)*moment(1) + b*b*moment(2)**2
    assert second - mean**2 == total
    assert ok(ask(name, "moments", b=b)) == dict(mean=mean, V=total)
    raw = (moment(4)-mean**2, 0, b*b*moment(2)**2)
    decomposition(ask(name, "sobol"), raw, s, interaction, st, X)


# 3. Partition by I and |X| > 1/2.
@pytest.mark.parametrize("name,q,total,s,rank", [
    ("A", F(1, 100), F(2891, 22500), (F(2000, 2891), F(891, 2891)), X),
    ("B", F(1, 25), F(1364, 5625), (F(125, 341), F(216, 341)), Z),
])
def test_tail_moments(name, q, total, s, rank):
    mean = sum(m*(moment(2)+2*i) for i, m in enumerate((1-q, q)))
    second = sum(m*(moment(4)+4*i*moment(2)+4*i*i) for i, m in enumerate((1-q, q)))
    assert second-mean**2 == total
    assert ok(ask(name, "moments", q=q)) == dict(mean=mean, V=total)
    decomposition(ask(name, "sobol"), (F(4, 45), 4*q*(1-q), 0), s, 0, s, rank)


@pytest.mark.parametrize("name,q", GROUPS)
@pytest.mark.parametrize("t", [FIRST, SECOND])
def test_strict_events(name, q, t):
    # Each cell has a constant J. Compute averages along both axes.
    cells = [[int(u*u + 2*i > t) for u in (F(1, 4), F(3, 4))] for i in (0, 1)]
    given_x = [(1-q)*low + q*high for low, high in zip(*cells)]
    given_z = [sum(row)*HALF for row in cells]
    pi = sum(given_x)*HALF
    vx = sum((x-pi)**2 for x in given_x)*HALF
    vz = sum(m*(z-pi)**2 for m, z in zip((1-q, q), given_z))
    raw = (vx, vz, pi*(1-pi)-vx-vz)
    if t == FIRST:
        assert pi == q
        s, interaction, st = (0, 1), 0, (0, 1)
    elif name == "A":
        assert pi == F(1, 200)
        s, interaction, st = (F(1, 199), F(99, 199)), F(99, 199), (F(100, 199), F(198, 199))
    else:
        assert pi == F(1, 50)
        s, interaction, st = (F(1, 49), F(24, 49)), F(24, 49), (F(25, 49), F(48, 49))
    decomposition(ask(name, "event", t=t), raw, s, interaction, st, Z, pi)
    for sign in (-1, 1):
        for x, z, i, y in ((1, sign*(1-q), 0, 1), (HALF, sign, 1, SECOND), (1, sign, 1, 3)):
            point = ok(ask(name, "point", x=x, z=z, t=t))
            assert point == dict(I=i, Y=y, J=int(y > t))


# 4. Direct pinball integration over U=|X|, split where U²+shift=a.
def integral(p, a, shift, cut):
    def primitive(u):
        return u**3 / 3 + (shift-a)*u

    return (p-1)*primitive(cut) + p*(primitive(F(1))-primitive(cut))


@pytest.mark.parametrize("name,q", GROUPS)
@pytest.mark.parametrize("level", ["median", "high", "below", "edge", "above"])
def test_left_quantiles_and_risks(name, q, level):
    edge, eps = 1-q, F(1, 1000)
    p = dict(median=HALF, high=HIGH, below=edge-eps, edge=edge, above=edge+eps)[level]
    if level == "median":
        a = F(2500, 9801) if name == "A" else F(625, 2304)
    elif level == "high":
        a = F(4225, 4356) if name == "A" else F(137, 64)
    else:
        a = dict(below=(1-eps/edge)**2, edge=F(1), above=2+(eps/q)**2)[level]
    branch = "LOW" if a < 1 else "PLATEAU" if a == 1 else "HIGH"
    assert ok(ask(name, "quantile", p=p)) == dict(Q=a, branch=branch)
    values = ok(ask(name, "quantile_loss", p=p), dict(G=X if level == "median" else Z))
    assert (values["Q"], values["branch"]) == (a, branch)
    low_cut, high_cut = (p/edge, F(0)) if a <= 1 else (F(1), (p-edge)/q)
    assert edge*low_cut + q*high_cut == p
    assert a == (low_cut**2 if a <= 1 else 2+high_cut**2)
    r0 = edge*integral(p, a, 0, low_cut) + q*integral(p, a, 2, high_cut)
    rz = sum(m*integral(p, 2*i+p*p, 2*i, p) for i, m in enumerate((edge, q)))
    x = HALF
    pred = x*x if p <= edge else x*x+2
    rx = F(0)
    for i, mass in enumerate((edge, q)):
        residual = x*x + 2*i - pred
        rx += mass * residual * (p-int(residual < 0))
    for z in (0, 1, -1, edge, -edge):
        pair = conditional_quantiles(values["rules"], x, z)
        assert pair == (pred, p*p+2*int(abs(z) == 1))
        exact_numbers(pair)
    assert (values["R0"], values["R_X"], values["R_Z"]) == (r0, rx, rz)
    assert values["G"] == (1-rx/r0, 1-rz/r0)
    if level == "edge":
        # F(u²)=edge*u is strictly increasing up to u=1. F is then flat to 2.
        assert low_cut == 1 and edge > 0 and edge*(1-eps) < p == edge
        assert a == 1 and pred == x*x
        assert r0 == rx == 2*p*q > 0 and values["G"] == (0, (5-p)/6)


# 5. Invert the two-group CDF and expand E[Y²] over the four (C,I) cells.
def check_groups(result):
    assert set(result["groups"]) == {"A", "B"}
    for name, q in GROUPS:
        group = result["groups"][name]
        assert group["moments"] == ask(name, "moments")
        assert group["sobol"] == ask(name, "sobol")
        assert group["quantile"] == ask(name, "quantile", p=HIGH)
        assert group["events"] == tuple(ask(name, "event", t=t) for t in (FIRST, SECOND))
        assert group["moments"]["params"]["q"] == q


@pytest.mark.parametrize("w,q,a,branch", [
    (F(49, 100), F(253, 10000), 2+F(3, 253)**2, "HIGH"),
    (HALF, F(1, 40), 1, "PLATEAU"),
    (F(51, 100), F(247, 10000), F(3250, 3251)**2, "LOW"),
    (0, F(1, 25), F(137, 64), "HIGH"),
    (1, F(1, 100), F(4225, 4356), "LOW"),
])
def test_mixture(w, q, a, branch):
    report = ask("A+B", "mixture", **POP, w=w)
    check_groups(report)
    values = ok(report)
    qa, qb = GROUPS[0][1], GROUPS[1][1]
    low = w*(1-qa)+(1-w)*(1-qb)
    high = w*qa+(1-w)*qb
    assert high == q
    assert a == ((HIGH/low)**2 if HIGH <= low else 2+((HIGH-low)/high)**2)
    cells = [(weight*m, i) for weight, tail in ((w, qa), (1-w, qb))
             for i, m in enumerate((1-tail, tail))]
    mean = sum(m*(moment(2)+2*i) for m, i in cells)
    total = sum(m*(moment(4)+4*i*moment(2)+4*i*i) for m, i in cells) - mean**2
    between = w*(moment(2)+2*qa-mean)**2 + (1-w)*(moment(2)+2*qb-mean)**2
    assert values == dict(q=q, mean=mean, V=total, within=total-between, between=between,
                          pi=(q, q/2), Q=a, branch=branch)
    if w == HALF:
        assert (1-qa, 1-qb, low) == (F(99, 100), F(24, 25), HIGH)
        assert (mean, between, total) == (F(23, 60), F(9, 10000), F(671, 3600))
    if w in (0, 1):
        assert not between
        group = report["groups"]["A" if w else "B"]
        assert ok(group["moments"]) == dict(mean=mean, V=total)
        assert ok(group["quantile"]) == dict(Q=a, branch=branch)


# 6. Integrate powers against the density and its conditional numerator.
@pytest.mark.parametrize("d,vz,shares", [
    (0, 0, (1, 0)), (1, F(4, 1125), (F(49, 50), F(1, 50))),
])
def test_legendre_density(d, vz, shares):
    def leg(n):
        return (3*moment(n+2)-moment(n))/2

    def joint(j, k):
        return moment(j)*moment(k) + d*leg(j)*leg(k)

    # P2 spans [-1/2,1]; the bilinear minimum is at a corner.
    assert min(1+d*u*v for u in (-HALF, 1) for v in (-HALF, 1)) >= 0
    assert leg(0) == 0 and joint(0, 0) == 1  # each marginal density is 1/2
    for n in range(5):
        assert joint(0, n) == joint(n, 0) == moment(n)
    assert joint(1, 1)-joint(1, 0)*joint(0, 1) == 0
    mean = joint(2, 0)
    total = joint(4, 0)-mean**2
    # E[X²|Z=z] = c0 + c2*z²
    c0, c2 = mean-d*leg(2)/2, 3*d*leg(2)/2
    assert c0+c2*moment(2) == mean
    assert c0*c0+2*c0*c2*moment(2)+c2*c2*moment(4)-mean**2 == vz
    name = f"D{d}"
    assert ok(ask(name, "moments", d=d)) == dict(mean=mean, V=total, covariance=0)
    allocations(name, total, (total, 0), (total-vz, vz), shares, X)
    if d:
        rejected(ask(name, "sobol"), "INCOMPATIBLE", "dependent inputs")
    else:
        assert ask(name, "sobol")["values"] == ask("P0", "sobol")["values"]
        decomposition(ask(name, "sobol"), (total, 0, 0), (1, 0), 0, (1, 0), X)


def test_singular_sign_law():
    def joint(j, k):
        return sum(HALF*sign**k*moment(j+k) for sign in (-1, 1))

    mean, total = joint(2, 0), joint(4, 0)-joint(2, 0)**2
    assert joint(1, 1) == 0 and joint(0, 2) == mean
    assert joint(4, 0)-2*joint(2, 2)+joint(0, 4) == 0  # E[(Y-Z²)²]
    assert ok(ask("D强", "moments")) == dict(mean=mean, V=total, covariance=0)
    allocations("D强", total, (total, 0), (0, total), (HALF, HALF), TIE)
    rejected(ask("D强", "sobol"), "INCOMPATIBLE", "dependent inputs")


def test_partial_identification():
    total = F(4, 45)
    assert ok(ask("D未知", "moments")) == dict(mean=F(1, 3), V=total, covariance=0)
    result = ask("D未知", "shapley")
    assert result["status"] == "UNIDENTIFIABLE" and "v_Z" in result["reason"]
    assert result["ranking"] is None
    assert result["values"] == dict(V=total, v_X=total, v_Z=None, delta_XZ=(total, 0),
                                    delta_ZX=None, phi=None)


# 7. Status, reason, retained and forbidden fields.
@pytest.mark.parametrize("name", ["A", "B"])
@pytest.mark.parametrize("t,pi", [(0, 1), (3, 0)])
def test_degenerate_indicator(name, t, pi):
    result = ask(name, "event", t=t)
    assert result["status"] == "DEGENERATE" and "V=0" in result["reason"]
    assert result["ranking"] is None
    assert result["values"] == dict(pi=pi, V=0, raw=(0, 0, 0), S=None, ST=None, S_XZ=None)
    assert ok(ask(name, "point", x=0, z=0, t=t)) == dict(I=0, Y=0, J=0)


@pytest.mark.parametrize("name,metric,change,trigger", [
    ("A", "quantile", dict(p=0), "p"), ("B", "quantile", dict(p=1), "p"),
    ("L0", "moments", dict(r=2), "r outside"), ("D1", "shapley", dict(d=3), "negative density"),
    ("A", "moments", dict(q=-1), "q"), ("P0", "moments", dict(b=False), "b"),
    ("B", "event", dict(t=1.5), "t"), ("A", "point", dict(x=2, z=0, t=0), "x"),
    ("A", "zero_hits", dict(n=0, t=FIRST), "n"),
    ("A", "moments", dict(inputs=("X", "Y")), "labels"),
    ("A", "moments", dict(target="other"), "target"),
    ("A", "moments", dict(model="P-v1"), "model"),
    ("A", "other", {}, "metric"), ("L2", "moments", {}, "record"),
    ("L0", "sobol", dict(r=2, target="physical"), "r"),
])
def test_domain(name, metric, change, trigger):
    rejected(ask(name, metric, **change), "INVALID_DOMAIN", trigger)


def test_density_bounds_not_singular_law():
    # The numerator is continuous and strictly negative at (1,0) for d=3.
    assert 1 + 3*1*(-HALF) < 0
    rejected(ask("D1", "moments", d=3), "INVALID_DOMAIN", "negative density")
    rejected(ask("D0", "moments", d=-2), "INVALID_DOMAIN", "negative density")
    rejected(ask("D0", "moments", d=-1), "OUT_OF_SCOPE", "unsupported d")


@pytest.mark.parametrize("name,metric,change,trigger", [
    ("A", "moments", dict(target="physical"), "target"),
    ("A", "moments", dict(target="observation"), "target"),
    ("D0", "moments", dict(inputs=("X", "Z", "S")), "dimension"),
    ("L0", "moments", dict(r=F(1, 3)), "r"),
    ("A", "quantile_loss", dict(p=F(1, 3)), "p"),
    ("B", "event", dict(t=1), "t"), ("P0", "shapley", {}, "metric"),
    ("D1", "sobol", dict(d=2), "d"),
])
def test_scope(name, metric, change, trigger):
    rejected(ask(name, metric, **change), "OUT_OF_SCOPE", trigger)


def test_explicit_correlation_without_law():
    result = evaluate("L+", "sobol", model="L-v1", r=F(1, 2))
    rejected(result, "INCOMPATIBLE", "dependent inputs")
    assert result["assumptions"]["basis"] is None
    rejected(evaluate("L0", "sobol", model="L-v1", r=0), "MISSING_EVIDENCE", "input law")


@pytest.mark.parametrize("law", ["nominal", None])
def test_no_imputed_law(law):
    result = ask("A", "moments", law=law)
    rejected(result, "MISSING_EVIDENCE", "input law")
    assert result["assumptions"]["basis"] is None and "q" not in result["params"]
    rejected(ask("L+", "sobol", law=law), "MISSING_EVIDENCE", "input law")
    report = ask("A+B", "mixture", **POP, w=HALF, law=law)
    rejected(report, "MISSING_EVIDENCE", "input law")
    for group in report["groups"].values():
        rejected(group["moments"], "MISSING_EVIDENCE", "input law")


@pytest.mark.parametrize("change,status,trigger", [
    (dict(w=-F(1, 10)), "INVALID_DOMAIN", "w"),
    (dict(w=F(11, 10)), "INVALID_DOMAIN", "w"),
    (dict(w=F(1, 4)), "OUT_OF_SCOPE", "w"),
    (dict(disjoint=False), "INCOMPATIBLE", "overlapping"),
    (dict(exhaustive=False), "INCOMPATIBLE", "incomplete"),
    (dict(aligned=False), "INCOMPATIBLE", "unaligned"),
    (dict(exhaustive=None), "MISSING_EVIDENCE", "exhaustive"),
    (dict(weight_basis=None), "MISSING_EVIDENCE", "weight_basis"),
    (dict(w=None), "MISSING_EVIDENCE", "missing w"),
    (dict(w=None, disjoint=False), "INCOMPATIBLE", "overlapping"),
])
def test_no_population_fallback(change, status, trigger):
    options = POP | dict(w=HALF) | change
    if options["w"] is None:
        del options["w"]
    result = ask("A+B", "mixture", **options)
    rejected(result, status, trigger)
    check_groups(result)


# 8. Zero binomial counts; never multiply probabilities across thresholds.
@pytest.mark.parametrize("t,miss", [(FIRST, F(99, 100)), (SECOND, F(199, 200))])
def test_zero_counts(t, miss):
    result = ask("A", "zero_hits", t=t, n=100, design="iid_complete")
    expected = comb(100, 0)*(1-miss)**0*miss**100
    assert ok(result) == dict(pi=1-miss, zero=expected)


@pytest.mark.parametrize("t", [FIRST, SECOND])
@pytest.mark.parametrize("design", [None, "unknown", "quota", "correlated"])
def test_design_required(t, design):
    result = ask("A", "zero_hits", t=t, n=100, design=design)
    if design in ("quota", "correlated"):
        rejected(result, "INCOMPATIBLE", "non-independent")
    else:
        rejected(result, "MISSING_EVIDENCE", "design")
