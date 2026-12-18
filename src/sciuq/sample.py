"""UQ-SAMPLE-01-r2. Exact synthetic rows, design-aware estimates and references.

No solver interface. Plan describes one cell; evidence is explicit, not fitted.
Keys are scope.metric, e.g. A.Y, pop.W.J2, D.Y, pair.cov.Y. All units are 1.
"""

from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from functools import cache
from random import Random


LAW = "UQ-SAMPLE-01-r2 §1"
WEIGHTS = (Q(1, 2), Q(9, 10))
TAIL = {"A": Q(1, 100), "B": Q(1, 25)}
SUPPORT = {"P0": "[0,1]", "P1": "[-1/4,2]", **dict.fromkeys(TAIL, "[0,1] U [2,3]")}
FIELDS = ("Y", "J1", "J2")
INVALID, OUT, CONFLICT, MISSING, OK = (
    "INVALID_DOMAIN", "OUT_OF_SCOPE", "INCOMPATIBLE", "MISSING_EVIDENCE", "OK"
)
ORDER = (INVALID, OUT, CONFLICT, MISSING, OK)


@dataclass(frozen=True)
class Plan:
    design: str | None
    n: int                         # planned scalar evaluations
    condition: str | None = None   # I only
    w: Q | int | None = None
    m: int | None = None           # None: continuous reference / arithmetic fixture
    basis: str | None = None
    source: str | None = None      # population weight source
    target: str = "simulation"
    unit: str = "1"
    support_ok: bool = True
    partition_ok: bool = True
    dependent: bool = False        # dependence between declared independent units
    shared: bool = False           # known common inputs

    @property
    def groups(self):
        return (self.condition,) if self.condition else ("A", "B")

    @property
    def model(self):
        return "P-v1" if self.condition in ("P0", "P1") else "T-v1"

    @property
    def fixed(self):
        return self.design in ("S", "C")

    @property
    def scopes(self):
        return self.groups + ("pop", "D") if self.fixed else (self.condition or "pop",)

    @property
    def fields(self):
        return ("Y",) if self.model == "P-v1" else FIELDS


@dataclass(frozen=True, slots=True)
class Row:
    key: int
    group: str
    x: Q | int
    z: Q | int
    y: Q | int
    pair: int | None = None


@dataclass(frozen=True)
class Failure:
    key: int
    group: str | None
    reason: str


@dataclass(frozen=True)
class Batch:
    plan: Plan
    rows: tuple[Row, ...]
    r: int = 0
    seed: int | None = None
    failures: tuple[Failure, ...] = ()

    @property
    def metadata(self):
        p = self.plan
        planned_units = None
        if not _first(_domain(p), _design(p)):
            planned_units = p.n//2 if p.design == "C" else p.n
        return dict(model=p.model, groups={g: SUPPORT.get(g) for g in p.groups},
                    plan=p, planned=p.n, completed=len(self.rows),
                    planned_independent_units=planned_units,
                    counts={g: sum(row.group == g for row in self.rows) for g in p.groups},
                    batch=self.r, seed=self.seed, stream="local Random" if self.seed is not None
                    else "fixture", law="non-grid fixture" if p.m is None else "grid",
                    failures=self.failures)


@dataclass(frozen=True)
class Item:
    condition: str
    metric: str
    value: int | Q | None
    status: str = OK
    reason: str = ""
    flags: tuple[str, ...] = ()
    target: str = "simulation"
    unit: str = "1"


@dataclass
class Summary:
    plan: Plan
    r: int
    seed: int | None
    counts: dict
    failures: tuple
    items: dict[str, Item]
    pairs: dict | None

    def __getitem__(self, key):
        if key in self.items:
            return self.items[key]
        scope, _, metric = key.partition(".")
        if (self.plan.design in (None, "unknown", "nominal") and
                scope in ("A", "B", "D", "pair") and not self.plan.condition and
                metric in ("Y", "V", "J1", "J2", "W.Y", "W.J1", "W.J2",
                           "cov.Y", "cov.J1", "cov.J2", "n")):
            return Item(scope, metric, None, MISSING, "sampling design absent",
                        target=self.plan.target)
        return Item(scope, metric, None, OUT, "unsupported request", target=self.plan.target)


def _exact(x):
    return type(x) in (int, Q)


def _index(x):
    return type(x) is int and x >= 0


def _first(*issues):
    return min(filter(None, issues), default=None, key=lambda e: ORDER.index(e[0]))


def _weight(p):
    if p.w is None:
        return MISSING, "weight absent"
    if not _exact(p.w) or not 0 <= p.w <= 1:
        return INVALID, "weight type or range"
    if p.w not in WEIGHTS:
        return OUT, "unsupported weight"
    if not p.source:
        return MISSING, "weight source absent"


def _domain(p):
    if type(p.n) is not int or p.n <= 0 or (p.fixed and p.n % 2):
        return INVALID, "budget or quota"
    if p.m is not None:
        if type(p.m) is not int or p.m <= 0:
            return INVALID, "grid size"
        if p.m not in (32, 100) and not (p.m == 2 and p.condition == "P0"):
            return OUT, "unsupported grid"
    if p.condition is not None and p.condition not in SUPPORT:
        return OUT, "unknown condition"
    if p.design == "I" and p.w is not None:
        return _first(_weight(p), (OUT, "I does not use a mixture weight"))
    if p.design == "I" and not p.condition:
        return MISSING, "I condition absent"
    if p.design in ("M", "S", "C") and p.condition is not None:
        return CONFLICT, "requires both T groups"


def _design(p):
    if p.design not in ("I", "M", "S", "C", None, "unknown", "nominal"):
        return OUT, "unsupported design"
    if p.dependent or (p.shared and p.design in ("S", "I", "M")):
        return CONFLICT, "dependence contradicts design"
    if not p.basis or p.design in (None, "unknown", "nominal"):
        return MISSING, "sampling design or basis absent"


def _alignment(p):
    if p.unit != "1" or not p.support_ok:
        return CONFLICT, "unit or support mismatch"


def _population(p):
    return _first(_weight(p), not p.partition_ok and (CONFLICT, "not a partition"))


def _put(out, p, scope, metric, value, issue=None, flags=()):
    if issue:
        value, flags = None, ()
    elif not _exact(value):
        raise TypeError("statistic must be int or Fraction")
    out[f"{scope}.{metric}"] = Item(scope, metric, value, *(issue or (OK, "")), flags, p.target)


def response(group, x, z):
    """Arithmetic fixture helper. Low-level invalid inputs raise ValueError."""
    if group not in SUPPORT or any(not _exact(u) or abs(u) > 1 for u in (x, z)):
        raise ValueError("condition or coordinate")
    if group in TAIL:
        return x*x + 2*int(abs(z) > 1-TAIL[group])
    return x*x + (x*z if group == "P1" else 0)


def events(y):
    if not _exact(y) or not (0 <= y <= 1 or 2 <= y <= 3):
        raise ValueError("T value")
    return int(2*y > 3), int(4*y > 9)


def label(w, digit):
    if not _exact(w) or w not in WEIGHTS or type(digit) is not int or not 0 <= digit < 10:
        raise ValueError("weight or digit")
    return "A" if digit < (5 if w == WEIGHTS[0] else 9) else "B"


@cache
def _grid(m):
    return tuple(tuple(Q(s*(2*i+1), 2*m) for i in range(m)) for s in (-1, 1))


def _scaled(u, d):
    return u.numerator * (d // u.denominator)


def _numerator(g, x, z, d):
    # x, z are signed odd numerators, d=2m. Common Y denominator d².
    if g in TAIL:
        den = TAIL[g].denominator
        return x*x + (2*d*d if abs(z)*den > d*(den-1) else 0)
    return x*x + (x*z if g == "P1" else 0)


def generate(p, seed, r=0, *, progress=None):
    """Return Batch or a rejected generation Item. Optional progress receives row keys."""
    err = _first(_domain(p), _design(p), _alignment(p),
                 p.design != "I" and _population(p),
                 p.target != "simulation" and (OUT, "non-simulation"),
                 p.m not in (32, 100) and (OUT, "generation grid"),
                 (type(seed) is not int or not _index(r)) and (INVALID, "seed or batch"))
    if err:
        return Item(p.condition or "pop", "generate", None, *err, target=p.target)
    rand = Random(seed).randrange
    table, d = _grid(p.m), 2*p.m
    rows = []
    for i in range(p.n//2 if p.design == "C" else p.n):
        if p.design == "M":
            groups = (label(p.w, rand(10)),)
        elif p.design == "S":
            groups = ("A" if i < p.n//2 else "B",)
        else:
            groups = p.groups
        x = table[rand(2)][rand(p.m)]
        z = table[rand(2)][rand(p.m)]
        for g in groups:
            y = Q(_numerator(g, _scaled(x, d), _scaled(z, d), d), d*d)
            rows.append(Row(len(rows), g, x, z, y, i if p.design == "C" else None))
            if progress is not None:
                progress(rows[-1])
    return Batch(p, tuple(rows), r, seed)


def _valid_row(a, m):
    if not all(map(_exact, (a.x, a.z, a.y))) or abs(a.x) > 1 or abs(a.z) > 1:
        return False
    if m is None:
        return a.y == response(a.group, a.x, a.z)
    d = 2*m
    if d % a.x.denominator or d % a.z.denominator:
        return False
    x, z = _scaled(a.x, d), _scaled(a.z, d)
    return (x % 2 and z % 2 and
            a.y.numerator*d*d == a.y.denominator*_numerator(a.group, x, z, d))


def _audit(b):
    p = b.plan
    domain = _domain(p)
    common = _first(domain, p.target != "simulation" and (OUT, "non-simulation"),
                    (not _index(b.r) or (b.seed is not None and type(b.seed) is not int))
                    and (INVALID, "seed or batch"))
    seen, matched = set(), {}
    rows = {g: [] for g in p.groups}
    errors = dict.fromkeys(rows)
    pairing = None
    for a in b.rows:
        if not _index(a.key) or a.key in seen or a.group not in rows:
            common = INVALID, "invalid or duplicate key / wrong group"
        else:
            seen.add(a.key)
        if a.group not in rows:
            continue
        rows[a.group].append(a)
        if a.group in SUPPORT and (p.m is None or (type(p.m) is int and p.m > 0)) and not _valid_row(a, p.m):
            errors[a.group] = INVALID, "coordinate, grid or deterministic response"
        if a.pair is not None:
            if not _index(a.pair) or a.group in matched.setdefault(a.pair, {}):
                common = INVALID, "invalid or duplicate pair member"
            else:
                matched[a.pair][a.group] = a
        elif p.design == "C":
            pairing = MISSING, "lost pair key"
    if p.design == "C":
        for pair in matched.values():
            if len(pair) != 2:
                pairing = _first(pairing, (MISSING, "incomplete pair"))
            elif (pair["A"].x, pair["A"].z) != (pair["B"].x, pair["B"].z):
                pairing = CONFLICT, "pair coordinates differ"
    elif p.design in ("S", "M", "I") and any(len(v) == 2 for v in matched.values()):
        pairing = CONFLICT, "shared keys contradict independence"
    for f in b.failures:
        if not _index(f.key) or (f.group is not None and f.group not in rows):
            common = INVALID, "invalid failure record"
        elif f.group is None:
            common = _first(common, (MISSING, f.reason or "selective failure"))
        else:
            errors[f.group] = _first(errors[f.group], (MISSING, f.reason or "selective failure"))
    return common, rows, errors, pairing, matched


def _columns(rows, scale):
    y = [_scaled(a.y, scale) if scale else Q(a.y) for a in rows]
    d = scale or 1
    return {"Y": y, "J1": [int(2*v > 3*d) for v in y], "J2": [int(4*v > 9*d) for v in y]}


def _moments(values, d):
    n = len(values)
    s, t = sum(values), sum(x*x for x in values)
    return (Q(s, n*d), Q(t, n*d*d),
            Q(n*t-s*s, n*(n-1)*d*d) if n >= 2 else None)


def _count_issue(actual, planned):
    if actual != planned:
        return (INVALID, "excess rows") if actual > planned else (MISSING, "planned rows absent")


def _observation(out, p, scope, field, hits, n, issue):
    flags = ("NO_HITS",) if not hits else ("ALL_HITS",) if hits == n else ()
    _put(out, p, scope, "K."+field, hits, issue, flags)
    _put(out, p, scope, "zero."+field, int(not hits), issue, flags)


def summarize(b):
    """Sample layer only. Descriptive means never substitute for inference."""
    p = b.plan
    common, rows, errors, pairing, matched = _audit(b)
    out, stats = {}, {}
    base = _first(common, _design(p), _alignment(p),
                  pairing if pairing and pairing[0] == CONFLICT else None)
    if not p.fixed:
        if not p.condition and p.design != "M":
            for g, records in rows.items():
                raw = _first(common, errors[g], not records and (MISSING, "empty"))
                cols = _columns(records, None) if not raw else {}
                for f in p.fields:
                    _put(out, p, g, "desc."+f, Q(sum(cols[f]), len(records)) if not raw else None,
                         raw, ("DESCRIPTIVE_ONLY",))
        rows = {p.condition or "pop": b.rows}
        errors = {p.condition or "pop": _first(*errors.values())}
    size = p.n//2 if p.fixed and type(p.n) is int else p.n
    scale = 4*p.m*p.m if type(p.m) is int else None
    observed, inference = {}, {}
    for g, records in rows.items():
        n = len(records)
        raw = _first(common, errors[g])
        count_err = None if _domain(p) else _count_issue(n, size)
        observed[g] = _first(raw, count_err)
        point = inference[g] = _first(base, observed[g], g == "pop" and _population(p))
        prec = _first(point, n < 2 and (MISSING, "n < 2"))
        single = ("SINGLE_GROUP_DRAW",) if (
            p.design == "M" and len({a.group for a in records}) == 1 and not observed[g]
        ) else ()
        cols = _columns(records, scale) if not raw and n else {}
        for f in p.fields:
            d = (scale or 1) if f == "Y" else 1
            values = cols.get(f, [])
            mean, second, var = stats[g, f] = (
                _moments(values, d) if values else (None, None, None)
            )
            _put(out, p, g, "desc."+f, mean, raw or (not n and (MISSING, "empty")),
                 ("DESCRIPTIVE_ONLY",))
            if f != "Y":
                _observation(out, p, g, f, sum(values), n, observed[g])
            _put(out, p, g, f, mean, point, single)
            _put(out, p, g, "V" if f == "Y" else "s2."+f, var, prec, single)
            _put(out, p, g, "W."+f, var/n if not prec else None, prec, single)
            if f == "Y":
                _put(out, p, g, "Y2", second, point, single)
    pair_keys = None
    if p.fixed and set(rows) == {"A", "B"}:
        k = size
        point = _first(*inference.values())
        pop = _first(point, _population(p))
        linked = _first(point, pairing)
        prec = _first(linked, type(k) is int and k < 2 and (MISSING, "k < 2"))
        wp = _first(prec, pop)
        if p.design == "C":
            _put(out, p, "pair", "n", len(matched), linked)
            if not linked:
                pair_keys = {i: (t["A"].key, t["B"].key) for i, t in matched.items()}
        if not prec and p.design == "C":
            ca, cb = (_columns([t[g] for t in matched.values()], scale) for g in ("A", "B"))
        for f in p.fields:
            a, aa, va = stats["A", f]
            bmean, bb, vb = stats["B", f]
            if f != "Y":
                obs = _first(*observed.values())
                hits = sum(out[g+".K."+f].value for g in rows) if not obs else 0
                _observation(out, p, "pop", f, hits, len(b.rows), obs)
            diff = bmean-a if not point else None
            w = p.w
            mean = w*a+(1-w)*bmean if not pop else None
            _put(out, p, "D", f, diff, point)
            _put(out, p, "pop", f, mean, pop)
            cov = wd = wm = None
            if not prec:
                cov = 0
                if p.design == "C":
                    d = (scale or 1) if f == "Y" else 1
                    xy = sum(x*y for x, y in zip(ca[f], cb[f], strict=True))
                    cov = (Q(xy, d*d)-k*a*bmean)/(k-1)
                wd = (va+vb-2*cov)/k
                if not wp:
                    wm = (w*w*va+(1-w)**2*vb+2*w*(1-w)*cov)/k
            _put(out, p, "pair", "cov."+f, cov, prec,
                 ("DESIGN_ZERO",) if p.design == "S" else ())
            _put(out, p, "D", "W."+f, wd, prec)
            _put(out, p, "pop", "W."+f, wm, wp)
            if f == "Y":
                correction = diff**2-wd if not prec else None
                flags = ("NEGATIVE_CORRECTION",) if not prec and correction < 0 else ()
                _put(out, p, "D", "correction", correction, prec, flags)
                v1 = w*aa+(1-w)*bb-mean**2+wm if not wp else None
                v2 = w*va+(1-w)*vb+w*(1-w)*correction if not wp else None
                if v1 != v2:
                    raise ArithmeticError("population variance identity")
                _put(out, p, "pop", "V", v1, wp, flags)
                _put(out, p, "pop", "V_alt", v2, wp, flags)
    unit_err = _first(base, *observed.values(), pairing)
    _put(out, p, "batch", "units", size if p.design == "C" else p.n, unit_err)
    counts = dict.fromkeys(p.groups, 0)
    counts.update(Counter(a.group for a in b.rows))
    return Summary(p, b.r, b.seed, counts, b.failures, out, pair_keys)


@cache
def _law(m):
    if m is None:
        return tuple(Q(1, 2*j+1) for j in range(1, 5)), TAIL, Q(1, 2)
    u = _grid(m)[1]
    moments = tuple(sum(x**(2*j) for x in u)/m for j in range(1, 5))
    tail = {g: Q(sum(x > 1-q for x in u), m) for g, q in TAIL.items()}
    return moments, tail, Q(sum(2*x > 1 for x in u), m)


def _truth(h, half, g, t):
    a, b, c, d = h
    v = b-a*a
    fourth = d-4*a*c+6*a*a*b-3*a**4
    if g in ("P0", "P1"):
        slope = int(g == "P1")
        return {"Y": a, "V": v+slope*a*a,
                "m4": fourth+slope*(6*a*(c-2*a*b+a**3)+b*b)}
    z = t*(1-t)
    return {"Y": a+2*t, "V": v+4*z, "m4": fourth+24*v*z+16*z*(1-3*z),
            "J1": t, "J2": t*half}


def reference(p):
    """Ideal law, never fitted to a Batch. m=None is continuous."""
    out = {}
    basic = _first(_domain(p), _alignment(p), _design(p),
                   p.target != "simulation" and (OUT, "non-simulation"))
    size = (p.n//2 if p.fixed else p.n) if not basic else None
    _put(out, p, "batch", "units", size if p.design == "C" else p.n, basic)
    if not basic:
        h, tail, half = _law(p.m)
    truth, variances = {}, {}
    for g in p.scopes:
        if g == "D":
            continue
        err = _first(basic, g == "pop" and _population(p))
        if not err:
            t = p.w*tail["A"]+(1-p.w)*tail["B"] if g == "pop" else tail.get(g)
            truth[g] = _truth(h, half, g, t)
        for key in (*p.fields, "V", "m4"):
            _put(out, p, g, key, truth[g][key] if not err else None, err)
        if p.fixed and g == "pop":
            _put(out, p, g, "W.V", None, _first(err, (OUT, "fixed-design W(V) not specified")))
            continue
        short = _first(err, not err and size < 2 and (MISSING, "n < 2"))
        wv = None
        if not short:
            wv = (truth[g]["m4"]-Q(size-3, size-1)*truth[g]["V"]**2)/size
        _put(out, p, g, "W.V", wv, short)
        for f in p.fields:
            if not err:
                u = truth[g][f]
                variances[g, f] = truth[g]["V"] if f == "Y" else u*(1-u)
            _put(out, p, g, "W."+f, variances[g, f]/size if not err else None, err)
            if f != "Y":
                _put(out, p, g, "miss."+f, (1-u)**size if not err else None, err)
    if p.fixed:
        pop = _first(basic, _population(p))
        for f in p.fields:
            diff = cov = wd = wm = miss = None
            if not basic:
                a, b = truth["A"][f], truth["B"][f]
                va, vb = variances["A", f], variances["B", f]
                diff, cov = b-a, 0
                if p.design == "C":
                    cov = (h[1]-h[0]**2+4*tail["A"]*(1-tail["B"]) if f == "Y"
                           else a*(1-b))
                wd = (va+vb-2*cov)/size
                if not pop:
                    w = p.w
                    wm = (w*w*va+(1-w)**2*vb+2*w*(1-w)*cov)/size
                if f != "Y":
                    miss = ((1-b) if p.design == "C" else (1-a)*(1-b))**size
            _put(out, p, "pair", "cov."+f, cov, basic)
            _put(out, p, "D", f, diff, basic)
            _put(out, p, "D", "W."+f, wd, basic)
            _put(out, p, "pop", "W."+f, wm, pop)
            if f != "Y":
                _put(out, p, "pop", "miss."+f, miss, basic)
    return out


def zero_reason(*, miss=None, continuous_miss=None, empty_support=False):
    """Interpret a NO_HITS observation only. Empty support needs a separate proof."""
    for q in (miss, continuous_miss):
        if q is not None and (not _exact(q) or not 0 <= q <= 1):
            raise ValueError("miss probability")
    if miss == 0:
        raise ValueError("record impossible under declared law")
    if empty_support:
        return "IMPOSSIBLE_EVENT"
    if miss is not None and miss < 1:
        return "SAMPLING_ZERO"
    if miss == 1 and continuous_miss is not None and continuous_miss < 1:
        return "GRID_EXCLUSION"
    return "UNRESOLVED"


def t_support_diagnostic():
    """§4.3 fixture only: on [0,1] U [2,3], the strict event Y>3 is empty."""
    return zero_reason(empty_support=max(1, 3) <= 3)


def estimands(p):
    for g in p.scopes:
        for f in p.fields:
            yield g, f
        if g != "D":
            yield g, "V"


@dataclass
class Targets:
    plan: Plan
    continuous: dict
    grid: dict
    decomposition: dict


def targets(p):
    """Cell constants shared by every comparison; arithmetic fixtures have no grid."""
    cont = reference(replace(p, m=None))
    grid = reference(p) if p.m is not None else {}
    out = {}
    for g, f in estimands(p):
        key = g+"."+f
        vals = [t[key] for t in (cont, grid) if key in t]
        err = _first(*[(i.status, i.reason) for i in vals if i.status != OK],
                     not grid and (MISSING, "no grid"))
        bias = None if err else grid[key].value-cont[key].value
        _put(out, p, g, "grid_bias."+f, bias, err)
        w = grid.get(g+".W."+f)
        err = _first(err, w and w.status != OK and (w.status, w.reason))
        _put(out, p, g, "mse_cont."+f, None if err else w.value+bias*bias, err)
    return Targets(p, cont, grid, out)


class Contributions(dict):
    """Batch identity travels with H until aggregation."""

    def __init__(self, s):
        super().__init__()
        self.plan, self.r, self.seed = s.plan, s.r, s.seed


def compare(s, laws=None):
    """Return per-batch signed errors, squares, estimates, estimated W and zero flags."""
    p = s.plan
    laws = laws or targets(p)
    if laws.plan != p or _domain(p) != _domain(laws.plan) or _weight(p) != _weight(laws.plan):
        raise ValueError("different cell")
    out = Contributions(s)
    for g, f in estimands(p):
        key = g+"."+f
        a = out[key] = s[key]
        if f != "V":
            wk = g+".W."+f
            out[wk] = s[wk]
        for name, ref in (("continuous", laws.continuous), ("grid", laws.grid)):
            t = ref.get(key)
            err = _first(a.status != OK and (a.status, a.reason),
                         not t and (MISSING, "no grid"),
                         t and t.status != OK and (t.status, t.reason))
            e = a.value-t.value if not err else None
            _put(out, p, g, name+".error."+f, e, err)
            _put(out, p, g, name+".square."+f, e*e if not err else None, err)
        if g != "D" and f in ("J1", "J2"):
            zkey = g+".zero."+f
            z = s[zkey]
            if z.value == 1:
                mk = g+".miss."+f
                c = laws.continuous[mk].value
                miss = laws.grid[mk].value if laws.grid else c
                z = replace(z, flags=z.flags+(zero_reason(miss=miss, continuous_miss=c),))
            out[zkey] = z
    return out


@dataclass
class Repeats:
    planned: int
    completed: int
    failed: int
    unexecuted: int
    details: dict
    items: dict
    available: dict


def repeat(p, details, planned=100):
    """r -> compare output or failure string. Missing indices are unexecuted."""
    if type(planned) is not int or planned < 2 or any(
        not _index(i) or i >= planned for i in details
    ):
        raise ValueError("repeat plan or index")
    seeds = set()
    for i, data in details.items():
        if isinstance(data, str):
            continue
        if (not isinstance(data, Contributions) or not _index(data.r) or data.r != i
                or data.plan != p or _domain(data.plan) != _domain(p)
                or _weight(data.plan) != _weight(p) or data.seed in seeds):
            raise ValueError("batch identity, cell or stream mismatch")
        if data.seed is not None:
            seeds.add(data.seed)
    done = [v for v in details.values() if isinstance(v, dict)]
    keys = []
    for g, f in estimands(p):
        keys.append((g, f))
        if f != "V":
            keys.append((g, "W."+f))
        if g != "D" and f in ("J1", "J2"):
            keys.append((g, "zero."+f))
        for name in ("continuous", "grid"):
            for op in ("error", "square"):
                keys.append((g, f"{name}.{op}.{f}"))
    out, available = {}, {}
    for g, metric in keys:
        key = g+"."+metric
        data = [v[key].value for v in done if key in v and v[key].status == OK]
        if not all(map(_exact, data)):
            raise TypeError("inexact batch statistic")
        available[key] = len(data)
        err = len(data) != planned and (MISSING, "incomplete planned series")
        mean = mcse2 = None
        if not err:
            mean = Q(sum(data), planned)
            mcse2 = sum((x-mean)**2 for x in data)/(planned*(planned-1))
        _put(out, p, g, "mean."+metric, mean, err)
        _put(out, p, g, "mcse2."+metric, mcse2, err)
    return Repeats(planned, len(done), len(details)-len(done), planned-len(details),
                   details, out, available)


CONFIGS = (tuple(("I", g, None, 100) for g in SUPPORT) +
           tuple((d, None, w, 100) for d in ("M", "S", "C") for w in WEIGHTS) +
           (("I", "A", None, 32),))
BUDGETS = (100, 400, 1600)


def cell(i, j):
    if not _index(i) or not _index(j) or i >= len(CONFIGS) or j >= len(BUDGETS):
        raise ValueError("cell index")
    d, g, w, m = CONFIGS[i]
    return Plan(d, BUDGETS[j], g, w, m, LAW, LAW if w else None)


def seed_for(i, j, r):
    cell(i, j)
    if not _index(r) or r >= 100:
        raise ValueError("batch index")
    return 1700000 + 10000*i + 1000*j + r
