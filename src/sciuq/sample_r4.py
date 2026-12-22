"""UQ-SAMPLE-01-r4. Exact synthetic sampling; no solver or experiment I/O.

Reuse the fixed generator, theoretical laws and within-batch arithmetic.
Row audit, admissibility, projection and repeat identities are local to r4.
"""

from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from types import MappingProxyType

from . import sample_r3 as _base
from .sample import (
    BUDGETS, CONFIGS, CONFLICT, FIELDS, INVALID, MISSING, OK, OUT, WEIGHTS,
    Failure, Row, _count_issue, _domain, _exact, _first, _index, _valid_row,
    estimands, events, label, response, t_support_diagnostic, zero_reason,
)
from .sample_r3 import (
    DESC, SUPPORT, TAIL, UNKNOWN, _alignment, _evidence, _fixed, _identity,
    _marginal, _metrics, _population, _sampling, seed_for,
)

VERSION = "UQ-SAMPLE-01-r4"
LAW = VERSION + " §1.1"  # Inherited model and design definitions (r3 §1.1).


@dataclass(frozen=True)
class Plan(_base.Plan):
    version: str = VERSION


def _require(p):
    if type(p) is not Plan or p.version != VERSION:
        raise ValueError("requires r4 plan")


def _same(p, q):
    _require(q)
    return p == q and all(type(v) is type(vars(q)[k]) for k, v in vars(p).items())


def _law_input(p):
    """Only plan parameters cross this boundary, never old sample evidence."""
    _require(p)
    return _base.Plan(**{**vars(p), "version": _base.VERSION})


def _basic(p):
    _require(p)
    return _first(_domain(p), p.target != "simulation" and (OUT, "non-simulation"))


@dataclass(frozen=True)
class Batch(_base.Batch):
    plan: Plan

    @property
    def metadata(self):
        p = self.plan
        units = None
        if not _first(_basic(p), _sampling(p)):
            units = p.n//2 if p.design == "C" else p.n
        counts = dict.fromkeys(p.groups, 0)
        counts.update(Counter(a.group for a in self.rows))
        return dict(version=VERSION, plan=p, model=p.model, unit=p.unit, target=p.target,
                    groups={g: SUPPORT.get(g) for g in p.groups}, counts=counts,
                    planned=p.n, completed=len(self.rows), failures=self.failures,
                    planned_independent_units=units, batch=self.r, seed=self.seed,
                    stream="local Random" if self.seed is not None else "fixture",
                    law="non-grid fixture" if p.m is None else "grid")


@dataclass(frozen=True)
class Item(_base.Item):
    version: str = VERSION


def _item(p, g, metric, value, issue=None, flags=()):
    if issue:
        value, flags = None, ()
    elif not _exact(value):
        raise TypeError("statistic must be int or Fraction")
    unit = p.unit if metric == "desc.Y" else "1"
    return Item(g, metric, value, *(issue or (OK, "")), flags, p.target, unit)


def _freeze(fields):
    return MappingProxyType({k: Item(**{**vars(a), "version": VERSION})
                             for k, a in fields.items()})


def cell(i, j):
    if not _index(i) or not _index(j) or i >= len(CONFIGS) or j >= len(BUDGETS):
        raise ValueError("cell index")
    d, g, w, m = CONFIGS[i]
    return Plan(d, BUDGETS[j], g, w, m, LAW, LAW if w else None)


def generate(p, seed, r=0):
    generated = _base.generate(_law_input(p), seed, r)
    if isinstance(generated, _base.Item):
        return Item(**{**vars(generated), "version": VERSION})
    return Batch(p, generated.rows, r, seed, generated.failures, generated.draws)


@dataclass(frozen=True)
class Summary(_base.Summary):
    plan: Plan
    version: str = VERSION

    def __getitem__(self, key):
        if key in self.items:
            return self.items[key]
        g, _, metric = key.partition(".")
        return _item(self.plan, g, metric, None, (OUT, "unsupported request"))


def _audit(b):
    p = b.plan
    common = _first(_basic(p), _identity(b.r, b.seed))
    rows = {g: [] for g in p.groups}
    invalid, failures = dict.fromkeys(rows), dict.fromkeys(rows)
    seen, matched, repeated = set(), {}, set()
    pairing = None
    for a in b.rows:
        g = a.group
        if not _index(a.key) or a.key in seen or g not in rows:
            common = INVALID, "invalid or duplicate key / wrong group"
        else:
            seen.add(a.key)
        if g not in rows:
            continue
        rows[g].append(a)
        if g in SUPPORT and (p.m is None or (type(p.m) is int and p.m > 0)):
            if not _valid_row(a, p.m):
                invalid[g] = INVALID, "coordinate, grid or deterministic response"
        if a.pair is None:
            if p.design == "C":
                pairing = MISSING, "lost pair key"
        elif not _index(a.pair):
            common = INVALID, "invalid pair key"
        elif g in matched.setdefault(a.pair, {}):
            if p.design == "C":
                repeated.add(g)
            else:
                common = INVALID, "duplicate pair member"
        else:
            matched[a.pair][g] = a

    # No arbitrary first/last member can certify a pair. The design issue
    # applies to both margins; only offending groups lose local descriptions.
    for g in repeated:
        invalid[g] = INVALID, "duplicate pair member"
        pairing = invalid[g]
    for pair in matched.values():
        if p.design == "C":
            if pair.keys() != {"A", "B"}:
                pairing = _first(pairing, (MISSING, "incomplete pair"))
            elif (pair["A"].x, pair["A"].z) != (pair["B"].x, pair["B"].z):
                pairing = _first(pairing, (CONFLICT, "pair coordinates differ"))
        elif p.design in ("I", "S", "M") and len(pair) > 1:
            pairing = CONFLICT, "shared keys contradict independence"
    for f in b.failures:
        if not _index(f.key) or (f.group is not None and f.group not in rows):
            common = INVALID, "invalid failure record"
            continue
        for g in rows if f.group is None else (f.group,):
            failures[g] = MISSING, f.reason or "selective failure"
    return common, rows, invalid, failures, pairing, matched


def summarize(b):
    if type(b) is not Batch:
        raise ValueError("requires r4 batch")
    p = b.plan
    common, rows, invalid, failures, pairing, matched = _audit(b)
    contradiction = pairing if pairing and pairing[0] in (CONFLICT, INVALID) else None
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
    pairs = _fixed(out, b, stats, matched, point, linked) if two else None
    if split and not p.fixed:
        raw = _first(common, *invalid.values(), contradiction,
                     _evidence(p.partition_ok, "partition"))
        complete = _first(raw, *failures.values(),
                          not common and _count_issue(len(b.rows), p.n))
        linked = _first(complete, base, pairing, _population(p))
        _marginal(out, p, "pop", b.rows, raw, complete, linked)
    out["batch.units"] = _item(p, "batch", "units", k if p.design == "C" else p.n, linked)
    meta = b.metadata
    return Summary(p, b.r, b.seed, meta["counts"], b.failures, _freeze(out), pairs, meta)


def reference(p):
    return _freeze(_base.reference(_law_input(p)))


@dataclass(frozen=True)
class Targets(_base.Targets):
    plan: Plan
    version: str = VERSION


def targets(p):
    laws = _base.targets(_law_input(p))
    return Targets(p, _freeze(laws.continuous), _freeze(laws.grid), _freeze(laws.decomposition))


def _problem(a):
    if a is None:
        return MISSING, "field absent"
    if type(a) is not Item or a.version != VERSION:
        raise ValueError("requires r4 field")
    if a.status != OK:
        return a.status, a.reason
    if "DESCRIPTIVE_ONLY" in a.flags:
        return MISSING, "description only"
    if not _exact(a.value):
        return INVALID, "inexact statistic"
    if a.unit != "1" or a.target != "simulation":
        return CONFLICT, "field not aligned"


def _sample_field(s, g, metric, *dependencies):
    a = s.items.get(g+"."+metric)
    issue = _first(_problem(a), *map(_problem, dependencies))
    if not issue and (a.condition, a.metric) != (g, metric):
        issue = CONFLICT, "wrong sample field"
    return _item(s.plan, g, metric, None, issue) if issue else a


class Contributions(dict):
    def __init__(self, s, laws=None):
        fields = _project(s, laws)
        super().__init__(fields)
        self._summary = s
        self._original = MappingProxyType(fields)
        self.plan, self.r, self.seed = s.plan, s.r, s.seed
        self.version, self.failures = VERSION, s.failures


def compare(s, laws=None):
    return Contributions(s, laws)


def _project(s, laws):
    if type(s) is not Summary or s.version != VERSION:
        raise ValueError("requires r4 summary")
    p = s.plan
    _require(p)
    if (not _same(p, s.metadata["plan"]) or s.metadata["batch"] != s.r
            or s.metadata["seed"] != s.seed):
        raise ValueError("summary identity mismatch")
    expected = targets(p)
    if laws is not None and (type(laws) is not Targets or not _same(p, laws.plan)
                             or laws != expected):
        raise ValueError("different version, cell or law")
    out = {}
    for g, f in estimands(p):
        key = g+"."+f
        a = out[key] = _sample_field(s, g, f)
        if f != "V":
            out[g+".W."+f] = _sample_field(s, g, "W."+f, a)
        for name, ref in (("continuous", expected.continuous), ("grid", expected.grid)):
            err = _problem(a)
            if not err:
                err = _problem(ref.get(key)) if ref else (MISSING, "no grid")
            e = None if err else a.value-ref[key].value
            for op, value in (("error", e), ("square", None if err else e*e)):
                metric = f"{name}.{op}.{f}"
                out[g+"."+metric] = _item(p, g, metric, value, err)
        if g != "D" and f in ("J1", "J2"):
            deps = [s[g+".K."+f]]
            if g == "pop" and p.design == "C":
                deps.append(s["pair.n"])
            z = _sample_field(s, g, "zero."+f, *deps)
            if z.status == OK:
                mk = g+".miss."+f
                cont = expected.continuous[mk]
                actual = expected.grid.get(mk, cont)
                err = _first(_problem(actual), _problem(cont))
                if err:
                    z = _item(p, g, "zero."+f, None, err)
                elif z.value == 1:
                    reason = zero_reason(miss=actual.value, continuous_miss=cont.value)
                    z = replace(z, flags=z.flags+(reason,))
            out[g+".zero."+f] = z
    return out


@dataclass(frozen=True)
class Repeats(_base.Repeats):
    plan: Plan
    version: str = VERSION


def repeat(p, details, planned=100):
    """Never impute an absent contribution or pool a successful subset."""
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
        for op, value in (("mean", mean), ("mcse2", mcse2)):
            out[f"{g}.{op}.{metric}"] = _item(p, g, op+"."+metric, value, err)
    return Repeats(p, planned, done, len(details)-done, planned-len(details),
                   dict(details), out, available, series)
