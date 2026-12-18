"""UQ-SAMPLE-01-r3: exact synthetic sampling with field-specific evidence.

The r2 data vocabulary and pure arithmetic are shared, not its pipelines.
Only compare() produces repeat contributions. No experiment driver or I/O.
"""

from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from random import Random
from types import MappingProxyType

from .sample import (
    BUDGETS, CONFIGS, CONFLICT, FIELDS, INVALID, MISSING, OK, OUT,
    SUPPORT as _SUPPORT, TAIL as _TAIL, WEIGHTS, Failure, Row, Plan as _Plan, _count_issue, _design,
    _domain, _exact, _first, _index, _law, _moments, _truth, _valid_row,
    _weight, estimands, events, label, response, t_support_diagnostic, zero_reason,
)

VERSION = "UQ-SAMPLE-01-r3"
LAW = VERSION + " §1.1"
SUPPORT, TAIL = MappingProxyType(_SUPPORT), MappingProxyType(_TAIL)
DESC = ("DESCRIPTIVE_ONLY",)
UNKNOWN = (None, "unknown", "nominal")


@dataclass(frozen=True)
class Plan(_Plan):
    unit: str | None = "1"
    support_ok: bool | None = True
    partition_ok: bool | None = True
    version: str = VERSION

    @property
    def scopes(self):
        if self.design in UNKNOWN and not self.condition:
            return ("A", "B", "pop", "D")
        return super().scopes


def _require(p):
    if type(p) is not Plan or p.version != VERSION:
        raise ValueError("requires r3 plan")


def _same(p, q):
    # True == 1, and floats may compare equal to rationals.
    _require(q)
    return p == q and all(type(v) is type(vars(q)[k]) for k, v in vars(p).items())


def _evidence(value, name):
    if value is None:
        return MISSING, name + " unknown"
    if type(value) is not bool:
        return INVALID, name + " evidence type"
    if not value:
        return CONFLICT, name + " incompatible"


def _alignment(p, *, local=False):
    unit = None
    if p.unit is None or p.unit == "":
        unit = MISSING, "unit unknown"
    elif type(p.unit) is not str:
        unit = INVALID, "unit type"
    elif not local and p.unit != "1":
        unit = CONFLICT, "unit mismatch"
    return _first(unit, _evidence(p.support_ok, "support"))


def _population(p):
    return _first(_weight(p), _evidence(p.partition_ok, "partition"),
                  p.source is not None and type(p.source) is not str and
                  (INVALID, "weight source type"))


def _basic(p):
    _require(p)
    return _first(_domain(p), p.target != "simulation" and (OUT, "non-simulation"))


def _sampling(p):
    return _first(_design(p), p.basis is not None and type(p.basis) is not str
                  and (INVALID, "design basis type"),
                  any(type(v) is not bool for v in (p.dependent, p.shared))
                  and (INVALID, "dependence evidence type"),
                  p.design == "M" and _population(p))


def _identity(r, seed):
    if not _index(r) or (seed is not None and type(seed) is not int):
        return INVALID, "seed or batch index"


@dataclass(frozen=True)
class Batch:
    plan: Plan
    rows: tuple[Row, ...]
    r: int = 0
    seed: int | None = None
    failures: tuple[Failure, ...] = ()
    draws: tuple[int, ...] = ()

    @property
    def metadata(self):
        p = self.plan
        planned_units = None
        if not _first(_basic(p), _sampling(p)):
            planned_units = p.n//2 if p.design == "C" else p.n
        counts = dict.fromkeys(p.groups, 0)
        counts.update(Counter(a.group for a in self.rows))
        return dict(version=VERSION, plan=p, model=p.model, unit=p.unit, target=p.target,
                    groups={g: SUPPORT.get(g) for g in p.groups}, counts=counts,
                    planned=p.n, completed=len(self.rows), failures=self.failures,
                    planned_independent_units=planned_units, batch=self.r, seed=self.seed,
                    stream="local Random" if self.seed is not None else "fixture",
                    law="non-grid fixture" if p.m is None else "grid")


@dataclass(frozen=True)
class Item:
    condition: str
    metric: str
    value: int | Q | None
    status: str = OK
    reason: str = ""
    flags: tuple[str, ...] = ()
    target: str = "simulation"
    unit: str | None = "1"
    version: str = VERSION


def _item(p, g, metric, value, issue=None, flags=()):
    if issue:
        value, flags = None, ()
    elif not _exact(value):
        raise TypeError("statistic must be int or Fraction")
    unit = p.unit if metric == "desc.Y" else "1"
    return Item(g, metric, value, *(issue or (OK, "")), flags, p.target, unit)


def _put(out, p, g, metric, *args):
    out[g+"."+metric] = _item(p, g, metric, *args)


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


def generate(p, seed, r=0):
    """Local integer stream for replay. Failure returns a non-numeric Item."""
    err = _first(_basic(p), _sampling(p), _alignment(p), _identity(r, seed),
                 seed is None and (INVALID, "seed absent"),
                 p.design != "I" and _population(p),
                 p.m not in (32, 100) and (OUT, "generation grid"))
    if err:
        return _item(p, p.condition or "pop", "generate", None, err)
    rng, rows, draws = Random(seed), [], []

    def draw(n):
        draws.append(rng.randrange(n))
        return draws[-1]

    def coordinate():
        return Q((2*draw(2)-1)*(2*draw(p.m)+1), 2*p.m)

    for i in range(p.n//2 if p.design == "C" else p.n):
        if p.design == "M":
            groups = (label(p.w, draw(10)),)
        elif p.design == "S":
            groups = ("A" if i < p.n//2 else "B",)
        else:
            groups = p.groups
        x, z = coordinate(), coordinate()
        for g in groups:
            rows.append(Row(len(rows), g, x, z, response(g, x, z),
                            i if p.design == "C" else None))
    return Batch(p, tuple(rows), r, seed, draws=tuple(draws))


@dataclass(frozen=True)
class Summary:
    plan: Plan
    r: int
    seed: int | None
    counts: dict
    failures: tuple
    items: MappingProxyType
    pairs: dict | None
    metadata: dict
    version: str = VERSION

    def __getitem__(self, key):
        if key in self.items:
            return self.items[key]
        scope, _, metric = key.partition(".")
        return _item(self.plan, scope, metric, None, (OUT, "unsupported request"))


def _audit(b):
    """Row validity, missing results and pair evidence are distinct channels."""
    p = b.plan
    common = _first(_basic(p), _identity(b.r, b.seed))
    rows = {g: [] for g in p.groups}
    invalid, failures = dict.fromkeys(rows), dict.fromkeys(rows)
    seen, matched, pairing = set(), {}, None
    for a in b.rows:
        if not _index(a.key) or a.key in seen or a.group not in rows:
            common = INVALID, "invalid or duplicate key / wrong group"
        else:
            seen.add(a.key)
        if a.group not in rows:
            continue
        rows[a.group].append(a)
        if a.group in SUPPORT and (p.m is None or (type(p.m) is int and p.m > 0)):
            if not _valid_row(a, p.m):
                invalid[a.group] = INVALID, "coordinate, grid or deterministic response"
        if a.pair is None:
            if p.design == "C":
                pairing = MISSING, "lost pair key"
        elif not _index(a.pair) or a.group in matched.setdefault(a.pair, {}):
            common = INVALID, "invalid or duplicate pair member"
        else:
            matched[a.pair][a.group] = a
    for pair in matched.values():
        if p.design == "C":
            if pair.keys() != {"A", "B"}:
                pairing = _first(pairing, (MISSING, "incomplete pair"))
            elif (pair["A"].x, pair["A"].z) != (pair["B"].x, pair["B"].z):
                pairing = CONFLICT, "pair coordinates differ"
        elif p.design in ("I", "S", "M") and len(pair) > 1:
            pairing = CONFLICT, "shared keys contradict independence"
    for f in b.failures:
        if not _index(f.key) or (f.group is not None and f.group not in rows):
            common = INVALID, "invalid failure record"
            continue
        for g in rows if f.group is None else (f.group,):
            failures[g] = MISSING, f.reason or "selective failure"
    return common, rows, invalid, failures, pairing, matched


def _values(records, field):
    if field == "Y":
        return [Q(a.y) for a in records]
    index = FIELDS.index(field)-1
    return [events(a.y)[index] for a in records]


def _observe(out, p, g, f, hits, n, count_error, zero_error, descriptive=False):
    flags = ("NO_HITS",) if not hits else ("ALL_HITS",) if hits == n else ()
    _put(out, p, g, "K."+f, hits, count_error, flags + (DESC if descriptive else ()))
    _put(out, p, g, "zero."+f, int(not hits), zero_error, flags)


def _marginal(out, p, g, records, raw, complete, inference, *, descriptive=False):
    """Only local desc.Y may retain an original unit other than '1'."""
    n = len(records)
    short = _first(inference, n < 2 and (MISSING, "n < 2"))
    single = ("SINGLE_GROUP_DRAW",) if (
        p.design == "M" and g == "pop" and len({a.group for a in records}) == 1
    ) else ()
    stats = {}
    for f in p.fields:
        local = f == "Y" and g != "pop"
        err = _first(raw, _alignment(p, local=local), not n and (MISSING, "empty group"))
        data = _values(records, f) if not err else []
        mean, second, var = stats[f] = _moments(data, 1) if data else (None, None, None)
        _put(out, p, g, "desc."+f, mean, err, DESC)
        if f != "Y":
            _observe(out, p, g, f, sum(data), n, _first(err, complete), inference,
                     descriptive or bool(inference))
        if descriptive:
            continue
        _put(out, p, g, f, mean, inference, single)
        _put(out, p, g, "V" if f == "Y" else "s2."+f, var, short, single)
        _put(out, p, g, "W."+f, None if short else var/n, short, single)
        if f == "Y":
            _put(out, p, g, "Y2", second, inference, single)
    return stats


def _fixed(out, b, stats, matched, point, linked):
    p = b.plan
    k = p.n//2 if type(p.n) is int else 0
    pop = _first(point, _population(p))
    prec = _first(linked, k < 2 and (MISSING, "k < 2"))
    wp = _first(prec, pop)
    pairs = None
    if p.design != "S":
        _put(out, p, "pair", "n", len(matched), linked)
        if not linked:
            pairs = {key: (pair["A"].key, pair["B"].key) for key, pair in matched.items()}
    for f in p.fields:
        a, aa, va = stats["A"][f]
        z, zz, vb = stats["B"][f]
        # Row-weighted descriptions are not the target population estimator.
        pooled = _first(point, _evidence(p.partition_ok, "partition"))
        _put(out, p, "pop", "desc."+f, None if pooled else (a+z)/2, pooled, DESC)
        if f != "Y":
            hits = 0 if point else sum(out[g+".K."+f].value for g in ("A", "B"))
            # A lost key does not erase the observation. compare checks pair.n.
            _observe(out, p, "pop", f, hits, len(b.rows), point, point)
        diff = None if point else z-a
        w = p.w
        mean = None if pop else w*a+(1-w)*z
        _put(out, p, "D", f, diff, point)
        _put(out, p, "pop", f, mean, pop)
        cov = wd = wm = None
        if not prec:
            cov = 0
            if p.design == "C":
                left, right = (_values([t[g] for t in matched.values()], f) for g in ("A", "B"))
                cov = sum((x-a)*(y-z) for x, y in zip(left, right, strict=True))/(k-1)
            wd = (va+vb-2*cov)/k
            if not wp:
                wm = (w*w*va+(1-w)**2*vb+2*w*(1-w)*cov)/k
        _put(out, p, "pair", "cov."+f, cov, prec,
             ("DESIGN_ZERO",) if p.design == "S" else ())
        _put(out, p, "D", "W."+f, wd, prec)
        _put(out, p, "pop", "W."+f, wm, wp)
        if f == "Y":
            correction = None if prec else diff**2-wd
            flags = ("NEGATIVE_CORRECTION",) if not prec and correction < 0 else ()
            _put(out, p, "D", "correction", correction, prec, flags)
            first = None if wp else w*aa+(1-w)*zz-mean**2+wm
            second = None if wp else w*va+(1-w)*vb+w*(1-w)*correction
            if first != second:
                raise ArithmeticError("population variance identity")
            _put(out, p, "pop", "V", first, wp, flags)
            _put(out, p, "pop", "V_alt", second, wp, flags)
    return pairs


def summarize(b):
    """Validate an r3 batch without consulting any theoretical moments."""
    if type(b) is not Batch:
        raise ValueError("requires r3 batch")
    p = b.plan
    common, rows, invalid, failures, pairing, matched = _audit(b)
    contradiction = pairing if pairing and pairing[0] == CONFLICT else None
    base = _first(common, _sampling(p), _alignment(p), contradiction)
    out, stats, issues = {}, {}, {}
    k = p.n//2 if p.fixed and type(p.n) is int else p.n
    split = set(rows) == {"A", "B"}
    two = split and (p.fixed or p.design in UNKNOWN)
    for g, records in rows.items():
        raw = _first(common, invalid[g])
        quota = not common and (p.fixed or not split) and _count_issue(len(records), k)
        complete = _first(raw, failures[g], quota)
        issue = issues[g] = _first(base, complete)
        only = split and not two
        if only:
            issue = _first(issue, (OUT, "not a conditional design"))
        stats[g] = _marginal(out, p, g, records, raw, complete, issue, descriptive=only)
    point = _first(*issues.values())
    linked = _first(point, pairing)
    pairs = None
    if two:
        pairs = _fixed(out, b, stats, matched, point, linked)
    if split and not p.fixed:
        raw = _first(common, *invalid.values(), contradiction,
                     _evidence(p.partition_ok, "partition"))
        complete = _first(raw, *failures.values(),
                          not common and _count_issue(len(b.rows), p.n))
        linked = _first(complete, base, pairing, _population(p))
        _marginal(out, p, "pop", b.rows, raw, complete, linked)
    _put(out, p, "batch", "units", k if p.design == "C" else p.n, linked)
    meta = b.metadata
    return Summary(p, b.r, b.seed, meta["counts"], b.failures,
                   MappingProxyType(out), pairs, meta)


def reference(p):
    """Law and design only. In particular, a valid law does not certify a batch."""
    basic = _first(_basic(p), _sampling(p), _alignment(p))
    n = None if basic else (p.n//2 if p.fixed else p.n)
    out, truth, variance = {}, {}, {}
    _put(out, p, "batch", "units", n if p.design == "C" else p.n, basic)
    if not basic:
        h, tail, half = _law(p.m)
    for g in p.scopes:
        if g == "D":
            continue
        err = _first(basic, g == "pop" and _population(p))
        if not err:
            t = p.w*tail["A"]+(1-p.w)*tail["B"] if g == "pop" else tail.get(g)
            truth[g] = _truth(h, half, g, t)
        for f in (*p.fields, "V", "m4"):
            _put(out, p, g, f, None if err else truth[g][f], err)
        if p.fixed and g == "pop":
            _put(out, p, g, "W.V", None, _first(err, (OUT, "fixed-design W(V) not specified")))
            continue
        short = _first(err, not err and n < 2 and (MISSING, "n < 2"))
        wv = None if short else (truth[g]["m4"]-Q(n-3, n-1)*truth[g]["V"]**2)/n
        _put(out, p, g, "W.V", wv, short)
        for f in p.fields:
            if not err:
                u = truth[g][f]
                variance[g, f] = truth[g]["V"] if f == "Y" else u*(1-u)
            _put(out, p, g, "W."+f, None if err else variance[g, f]/n, err)
            if f != "Y":
                _put(out, p, g, "miss."+f, None if err else (1-u)**n, err)
    if "D" in p.scopes:
        pop = _first(basic, _population(p))
        for f in p.fields:
            diff = cov = wd = wm = miss = None
            if not basic:
                a, b = truth["A"][f], truth["B"][f]
                va, vb = variance["A", f], variance["B", f]
                diff, cov = b-a, 0
                if p.design == "C":
                    cov = (h[1]-h[0]**2+4*tail["A"]*(1-tail["B"]) if f == "Y"
                           else a*(1-b))
                wd = (va+vb-2*cov)/n
                if not pop:
                    w = p.w
                    wm = (w*w*va+(1-w)**2*vb+2*w*(1-w)*cov)/n
                if f != "Y":
                    miss = ((1-b) if p.design == "C" else (1-a)*(1-b))**n
            _put(out, p, "pair", "cov."+f, cov, basic)
            _put(out, p, "D", f, diff, basic)
            _put(out, p, "D", "W."+f, wd, basic)
            _put(out, p, "pop", "W."+f, wm, pop)
            if f != "Y":
                _put(out, p, "pop", "miss."+f, miss, basic)
    return MappingProxyType(out)


@dataclass(frozen=True)
class Targets:
    plan: Plan
    continuous: MappingProxyType
    grid: MappingProxyType
    decomposition: MappingProxyType
    version: str = VERSION


def _problem(item):
    if item is None:
        return MISSING, "field absent"
    if type(item) is not Item or item.version != VERSION:
        raise ValueError("requires r3 field")
    if item.status != OK:
        return item.status, item.reason
    if "DESCRIPTIVE_ONLY" in item.flags:
        return MISSING, "description only"
    if not _exact(item.value):
        return INVALID, "inexact statistic"
    if item.unit != "1" or item.target != "simulation":
        return CONFLICT, "field not aligned"


def targets(p):
    _require(p)
    cont = reference(replace(p, m=None))
    grid = reference(p) if p.m is not None else MappingProxyType({})
    out = {}
    for g, f in estimands(p):
        key = g+"."+f
        err = _first(_problem(cont[key]), _problem(grid[key]) if grid else (MISSING, "no grid"))
        bias = None if err else grid[key].value-cont[key].value
        _put(out, p, g, "grid_bias."+f, bias, err)
        w = grid.get(g+".W."+f)
        err = _first(err, w and _problem(w))
        _put(out, p, g, "mse_cont."+f, None if err else w.value+bias*bias, err)
    return Targets(p, cont, grid, MappingProxyType(out))


class Contributions(dict):
    """A missing field may be dropped; replacement values are not certified."""

    def __init__(self, s, laws=None):
        fields = _project(s, laws)
        super().__init__(fields)
        self._summary = s
        self._original = MappingProxyType(fields)
        self.plan, self.r, self.seed = s.plan, s.r, s.seed
        self.version, self.failures = VERSION, s.failures


def _sample_field(s, g, metric, *dependencies):
    key = g+"."+metric
    a = s.items.get(key)
    issue = _first(_problem(a), *map(_problem, dependencies))
    if not issue and (a.condition, a.metric) != (g, metric):
        issue = CONFLICT, "wrong sample field"
    return _item(s.plan, g, metric, None, issue) if issue else a


def compare(s, laws=None):
    """Project eligible estimates, errors, W and design-valid zero indicators."""
    return Contributions(s, laws)


def _project(s, laws):
    if type(s) is not Summary or s.version != VERSION:
        raise ValueError("requires r3 summary")
    p = s.plan
    _require(p)
    if (not _same(p, s.metadata["plan"]) or s.metadata["batch"] != s.r
            or s.metadata["seed"] != s.seed):
        raise ValueError("summary identity mismatch")
    expected = targets(p)
    if laws is not None and (type(laws) is not Targets or not _same(p, laws.plan)
                             or laws != expected):
        raise ValueError("different version, cell or law")
    laws = expected
    out = {}
    for g, f in estimands(p):
        key = g+"."+f
        a = out[key] = _sample_field(s, g, f)
        if f != "V":
            out[g+".W."+f] = _sample_field(s, g, "W."+f, a)
        for name, ref in (("continuous", laws.continuous), ("grid", laws.grid)):
            err = _problem(a)
            if not err:
                err = _problem(ref.get(key)) if ref else (MISSING, "no grid")
            e = None if err else a.value-ref[key].value
            _put(out, p, g, name+".error."+f, e, err)
            _put(out, p, g, name+".square."+f, None if err else e*e, err)
        if g != "D" and f in ("J1", "J2"):
            # S/C overall zero depends on the actual design, not on w.
            dependencies = [s[g+".K."+f]]
            if g == "pop" and p.design == "C":
                dependencies.append(s["pair.n"])
            z = _sample_field(s, g, "zero."+f, *dependencies)
            if z.status == OK:
                mk = g+".miss."+f
                cont = laws.continuous[mk]
                actual = laws.grid.get(mk, cont)
                err = _first(_problem(actual), _problem(cont))
                if err:
                    z = _item(p, g, "zero."+f, None, err)
                elif z.value == 1:
                    reason = zero_reason(miss=actual.value, continuous_miss=cont.value)
                    z = replace(z, flags=z.flags+(reason,))
            out[g+".zero."+f] = z
    return out


@dataclass(frozen=True)
class Repeats:
    plan: Plan
    planned: int
    completed: int
    failed: int
    unexecuted: int
    details: dict
    items: dict
    available: dict
    series: dict
    version: str = VERSION


def _metrics(p):
    for g, f in estimands(p):
        yield g, f
        if f != "V":
            yield g, "W."+f
        if g != "D" and f in ("J1", "J2"):
            yield g, "zero."+f
        for name in ("continuous", "grid"):
            for op in ("error", "square"):
                yield g, f"{name}.{op}.{f}"


def repeat(p, details, planned=100):
    """Indices omitted from details are unexecuted; strings record failures.

    series[key][r] preserves item-specific reasons even for absent fields.
    """
    _require(p)
    if type(planned) is not int or planned < 2 or any(
        not _index(i) or i >= planned for i in details
    ):
        raise ValueError("repeat plan or index")
    seeds, done = set(), 0
    for i, h in details.items():
        if isinstance(h, str):
            continue
        if (type(h) is not Contributions or h.version != VERSION
                or not _same(p, h.plan) or h.plan is not h._summary.plan
                or _identity(h.r, h.seed) or h.r != i or h.r != h._summary.r
                or h.seed != h._summary.seed or h.seed in seeds
                or any(k not in h._original or v is not h._original[k] for k, v in h.items())):
            raise ValueError("batch identity, version, field, plan or stream mismatch")
        if h.seed is not None:
            seeds.add(h.seed)
        done += 1
    out, available, series = {}, {}, {}
    for g, metric in _metrics(p):
        key = g+"."+metric
        records = series[key] = {}
        data = []
        for i in range(planned):
            h = details.get(i)
            if isinstance(h, Contributions) and key in h:
                item = h[key]
                issue = _problem(item)
                if not issue:
                    data.append(item.value)
                elif item.status == OK:
                    item = _item(p, g, metric, None, issue)
            else:
                reason = ("unexecuted" if h is None else
                          "failed: "+h if isinstance(h, str) else "field absent")
                item = _item(p, g, metric, None, (MISSING, reason))
            records[i] = item
        available[key] = len(data)
        err = len(data) != planned and (MISSING, "incomplete planned series")
        mean = mcse2 = None
        if not err:
            mean = Q(sum(data), planned)
            mcse2 = sum((x-mean)**2 for x in data)/(planned*(planned-1))
        _put(out, p, g, "mean."+metric, mean, err)
        _put(out, p, g, "mcse2."+metric, mcse2, err)
    return Repeats(p, planned, done, len(details)-done, planned-len(details),
                   dict(details), out, available, series)
