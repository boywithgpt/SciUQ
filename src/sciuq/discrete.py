"""UQ-ATTR-01-r1: exact enumeration of aligned deterministic simulations."""

from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product


Number = int | F


def exact(value: Number) -> F:
    if type(value) not in (int, F):
        raise TypeError("use int or Fraction, not floating point")
    return F(value)


def probability(value: Number) -> F:
    p = exact(value)
    if not 0 <= p <= 1:
        raise ValueError("probability outside [0, 1]")
    return p


@dataclass(frozen=True)
class Sample:
    """One input realization, not one row per coordinate."""

    sample_id: str
    x: Number
    mass: Number | None
    values: tuple[Number, ...]
    pair_key: str | None = None
    replicate: int = 1
    upstream: str | None = None
    failure: str | None = None

    def __post_init__(self):
        if not isinstance(self.sample_id, str) or not self.sample_id.strip():
            raise ValueError("missing sample ID")
        if type(self.replicate) is not int:
            raise TypeError("integer replicate required")
        if not isinstance(self.values, tuple):
            raise TypeError("values must be a tuple")
        exact(self.x)
        if self.mass is not None:
            probability(self.mass)
        for v in self.values:
            exact(v)


@dataclass(frozen=True)
class Record:
    record_id: str
    model: str
    condition: str
    response: str
    unit: str
    support: str
    design: str
    shape: str
    quantity: str  # Common response definition, distinct from a model's formula.
    setting: str
    source: str
    samples: tuple[Sample, ...]
    coordinates: tuple[str, ...] = ()
    omissions: tuple[str, ...] = ()

    def __post_init__(self):
        labels = (self.record_id, self.model, self.condition, self.response,
                  self.unit, self.support, self.quantity, self.setting, self.source)
        if not all(isinstance(v, str) and v.strip() for v in labels):
            raise ValueError("missing record metadata")
        if self.design not in ("nominal", "ensemble", "planned"):
            raise ValueError("unsupported design")
        if self.shape not in ("scalar", "series", "field"):
            raise ValueError("unsupported shape")
        if not all(isinstance(v, tuple) for v in (self.samples, self.coordinates, self.omissions)):
            raise TypeError("samples, coordinates and omissions must be tuples")
        width = 1 if self.shape == "scalar" else len(self.coordinates)
        if len(set(self.coordinates)) != len(self.coordinates):
            raise ValueError("duplicate coordinates")
        if self.design == "nominal" and len(self.samples) != 1:
            raise ValueError("nominal means one realization")
        if self.design == "planned" and self.samples:
            raise ValueError("planned record cannot contain simulations")
        seen = set()
        for s in self.samples:
            key = (s.sample_id, s.replicate)
            if key in seen:
                raise ValueError("duplicate sample/replicate ID")
            seen.add(key)
            if s.failure is None and (not width or len(s.values) != width):
                raise ValueError("unaligned values; record missing runs as failures")


def _audit(r: Record) -> dict:
    failed = tuple(s for s in r.samples if s.failure is not None)
    status = "ok"
    mass = None
    if r.design != "ensemble":
        status = r.design
    elif not r.samples or any(s.mass is None for s in r.samples):
        status = "missing_law"
    else:
        mass = sum(exact(s.mass) for s in r.samples)
        if mass != 1:
            status = "incomplete_law"
    if failed or r.omissions:
        status = "incomplete_support"
    return dict(record=r, listed=len(r.samples), successful=len(r.samples) - len(failed),
                failures=failed, mass=mass, status=status)


def _context(question: str, *groups: dict) -> dict:
    records = tuple(g["record"] for g in groups)
    if not question or len({r.record_id for r in records}) != len(records):
        raise ValueError("question and distinct record IDs required")
    levels = [(r.model, r.condition, r.setting) for r in records]
    grid = product(*(sorted(set(axis)) for axis in zip(*levels)))
    return dict(question=question, groups=groups,
                empty_cells=tuple(cell for cell in grid if cell not in levels))


def _moments(weighted):
    points = tuple(weighted)
    mean = sum(p * y for p, y in points)
    return dict(mean=mean, variance=sum(p * (y - mean)**2 for p, y in points))


def conditional(question: str, r: Record) -> dict:
    """No estimated moments (in particular no SD) from a nominal result."""
    if not question:
        raise ValueError("missing question ID")
    if r.shape != "scalar":
        raise ValueError("expected scalar response")
    result = _audit(r)
    result["question"] = question
    result["moments"] = None
    if result["status"] == "ok":
        result["moments"] = _moments((exact(s.mass), s.values[0]) for s in r.samples)
    return result


def _aligned(a, b):
    return (a.unit, a.quantity, a.setting, a.coordinates) == (
        b.unit, b.quantity, b.setting, b.coordinates)


def _rank(gap):
    return "between" if gap > 0 else "within" if gap < 0 else "tie"


def _sensitivity(d2, va, vb, feasible):
    """Gap = -d2*w² + linear*w - vb. Represent roots without rounding."""
    lo, hi = map(probability, feasible)
    if lo > hi:
        raise ValueError("reversed feasible interval")
    linear = d2 + vb - va

    def gap(w):
        return w * (linear - d2 * w) - vb

    values = [gap(lo), gap(hi)]
    roots = None
    if d2:
        center = linear / (2 * d2)
        radius2 = gap(center) / d2
        if radius2 >= 0:
            roots = dict(center=center, radius_squared=radius2)
        if lo < center < hi:
            values.append(gap(center))
    elif linear:
        roots = dict(center=vb / linear, radius_squared=F(0))
    elif not vb:
        roots = "all"
    low, high = min(values), max(values)
    rank = _rank(low) if _rank(low) == _rank(high) else "conditional"
    return dict(feasible=(lo, hi), gap_coefficients=(-d2, linear, -vb),
                roots=roots, gap_range=(low, high), rank=rank)


def two_groups(question: str, a: Record, b: Record, *, w=None, feasible=(0, 1)) -> dict:
    """Population conditional on fixed w=P(first condition); no empirical weights."""
    ga, gb = conditional(question, a), conditional(question, b)
    result = _context(question, ga, gb)
    result.update(population=None, sensitivity=None, envelope=None)
    if a.model != b.model or a.condition == b.condition or not _aligned(a, b):
        return dict(result, status="incompatible_groups")
    listed = [s.values[0] for r in (a, b) for s in r.samples if s.failure is None]
    if listed:
        result["envelope"] = min(listed), max(listed)
    if ga["moments"] is None or gb["moments"] is None:
        return dict(result, status="missing_conditional_moments")
    ma, mb = ga["moments"], gb["moments"]
    va, vb = ma["variance"], mb["variance"]
    d2 = (ma["mean"] - mb["mean"])**2
    result["sensitivity"] = _sensitivity(d2, va, vb, feasible)
    if w is None:
        return dict(result, status="missing_weight")
    return dict(result, status="ok", population=_population(result, w))


def _population(result, w):
    w = probability(w)
    lo, hi = result["sensitivity"]["feasible"]
    if not lo <= w <= hi:
        raise ValueError("weight outside feasible interval")
    ma, mb = (g["moments"] for g in result["groups"])
    within = w * ma["variance"] + (1 - w) * mb["variance"]
    between = w * (1 - w) * (ma["mean"] - mb["mean"])**2
    total = within + between
    shares = None if total == 0 else dict(within=within / total, between=between / total)
    return dict(w=w, mean=w * ma["mean"] + (1 - w) * mb["mean"],
                within=within, between=between, total=total, shares=shares,
                rank=_rank(between - within))


def paired(question: str, baseline: Record, other: Record) -> dict:
    """Directed contrast other - baseline; never join on row position."""
    result = _context(question, _audit(baseline), _audit(other))
    result.update(moments=None, differences=None,
                  direction=(other.record_id, baseline.record_id))
    if baseline.condition != other.condition:
        return dict(result, status="no_common_condition")
    if (baseline.model == other.model or not _aligned(baseline, other)
            or baseline.shape != "scalar" or other.shape != "scalar"):
        return dict(result, status="incompatible_contrast")
    if any(g["status"] != "ok" for g in result["groups"]):
        return dict(result, status="missing_conditional_law")
    indices = []
    for r in (baseline, other):
        index = {}
        for s in r.samples:
            key = (s.pair_key, s.replicate, s.upstream)
            if not s.pair_key or not s.pair_key.strip() or key in index:
                return dict(result, status="missing_or_ambiguous_key")
            index[key] = s
        indices.append(index)
    left, right = indices
    if left.keys() != right.keys() or any(
        (s.x, s.mass) != (right[k].x, right[k].mass) for k, s in left.items()
    ):
        return dict(result, status="unmatched_inputs")
    differences = {k: right[k].values[0] - s.values[0] for k, s in left.items()}
    moments = _moments((exact(left[k].mass), d) for k, d in differences.items())
    return dict(result, status="ok", differences=differences, moments=moments)


def paths(question: str, record: Record, *, target: str, band=None) -> dict:
    """Only simulated full paths on the given discrete coordinates are enumerable."""
    result = _context(question, _audit(record))
    result.update(target=target, band=band, mean_peak=None, peak_mean=None,
                  pointwise=None, simultaneous=None)
    if target in ("observation", "physical"):
        missing = ("discrepancy", "domain", "independent_reference")
        if target == "observation":
            missing += ("observation_operator", "measurement_error")
        return dict(result, status="unidentified", missing=missing)
    if target != "simulation" or record.shape != "series":
        raise ValueError("expected a synthetic simulation series")
    status = result["groups"][0]["status"]
    if status != "ok":
        return dict(result, status=status)
    rows = record.samples
    means = tuple(sum(exact(s.mass) * s.values[j] for s in rows)
                  for j in range(len(record.coordinates)))
    result.update(status="ok", mean_peak=sum(exact(s.mass) * max(s.values) for s in rows),
                  peak_mean=max(means))
    if band is not None:
        bounds = tuple((exact(lo), exact(hi)) for lo, hi in band)
        if len(bounds) != len(means) or any(lo > hi for lo, hi in bounds):
            raise ValueError("one ordered closed band per coordinate required")
        points = [F(0)] * len(bounds)
        simultaneous = F(0)
        for s in rows:
            hits = [lo <= y <= hi for y, (lo, hi) in zip(s.values, bounds, strict=True)]
            for j, hit in enumerate(hits):
                if hit:
                    points[j] += exact(s.mass)
            if all(hits):
                simultaneous += exact(s.mass)
        result.update(band=bounds, pointwise=tuple(points), simultaneous=simultaneous)
    return result
