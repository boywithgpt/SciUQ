"""UQ-MULTI-01-r2. Exact synthetic scalar benchmarks, not a sample estimator."""

from dataclasses import dataclass
from fractions import Fraction as F
from math import isqrt


_HALF = F(1, 2)
_LEVEL = F(39, 40)
_THRESHOLDS = (F(3, 2), F(9, 4))
_Q = {"A": F(1, 100), "B": F(1, 25)}
_MEAN_X2 = F(1, 3)
_VAR_X2 = F(1, 5) - _MEAN_X2**2


@dataclass(frozen=True)
class _Case:
    model: str
    support: str
    basis: str
    parameter: str | None = None
    value: F | None = None


# Input definitions only (§1, §4). Selecting a record does not assert its law.
_CASES = {
    name: _Case("L-v1", "R", "joint standard Gaussian", "r", F(r))
    for name, r in (("L0", 0), ("L+", _HALF), ("L-", -_HALF), ("L+全", 1), ("L-全", -1))
}
_CASES.update({
    "P0": _Case("P-v1", "[0,1]", "independent U[-1,1]", "b", F(0)),
    "P1": _Case("P-v1", "[-1/4,2]", "independent U[-1,1]", "b", F(1)),
    "D0": _Case("D-v1", "[0,1]", "Legendre density", "d", F(0)),
    "D1": _Case("D-v1", "[0,1]", "Legendre density", "d", F(1)),
    "D强": _Case("D-v1", "[0,1]", "Z=S*X, independent fair sign, X uniform"),
    "D未知": _Case("D-v1", "[0,1]", "uniform margins and zero covariance only"),
    "A+B": _Case("T-v1", "[0,1] U [2,3]", "A and B conditional laws; C labels groups"),
})
for _name, _q in _Q.items():
    _CASES[_name] = _Case("T-v1", "[0,1] U [2,3]", "independent U[-1,1]", "q", _q)

_METRICS = {
    "moments": (), "sobol": (), "shapley": (), "event": ("t",),
    "quantile": ("p",), "quantile_loss": ("p",), "point": ("x", "z", "t"),
    "mixture": ("w", "weight_basis", "disjoint", "exhaustive", "aligned"),
    "zero_hits": ("t", "n", "design"),
}
_METHODS = {
    "L-v1": ("moments", "sobol", "shapley"),
    "P-v1": ("moments", "sobol"),
    "T-v1": ("moments", "sobol", "event", "quantile", "quantile_loss", "point", "zero_hits"),
    "D-v1": ("moments", "sobol", "shapley"),
}
_BOUNDS = {"w": (0, 1), "q": (0, 1), "r": (-1, 1), "d": (-1, 2),
           "x": (-1, 1), "z": (-1, 1)}


def _parameter_error(key, value):
    if value is None:
        return None  # Decide missing evidence after checking scope and conflicts.
    if key in ("disjoint", "exhaustive", "aligned"):
        valid = type(value) is bool
    elif key == "weight_basis":
        valid = isinstance(value, str) and bool(value.strip())
    elif key == "design":
        valid = value in ("iid_complete", "quota", "correlated", "unknown")
    elif key == "n":
        valid = type(value) is int and value > 0
    elif type(value) not in (int, F):
        return f"{key} requires int or Fraction"
    elif key == "p":
        return None if 0 < value < 1 else "p outside (0,1)"
    elif key in _BOUNDS:
        low, high = _BOUNDS[key]
        if not low <= value <= high:
            reason = f"{key} outside [{low},{high}]"
            return reason + (": negative density" if key == "d" else "")
        return None
    else:
        valid = True
    return None if valid else f"invalid {key}"


def _domain(record, case, model, metric, target, scope, inputs, law, args):
    if case is None:
        return "unknown record"
    if model != case.model:
        return "invalid model version for record"
    if not isinstance(metric, str) or metric not in _METRICS:
        return "unknown metric"
    if target not in ("simulation", "physical", "observation"):
        return "unknown target"
    if scope not in ("conditional", "population", "envelope", "joint", "contrast"):
        return "unknown scope"
    if (not isinstance(inputs, (list, tuple)) or not inputs
            or any(not isinstance(i, str) or not i.strip() for i in inputs)
            or len(set(inputs)) != len(inputs)
            or (len(inputs) == 2 and set(inputs) != {"X", "Z"})):
        return "invalid input labels"
    if law not in ("r2", "nominal", None):
        return "unknown law evidence"
    for key, value in args.items():
        if key not in _METRICS[metric] and key != case.parameter:
            return f"invalid parameter {key} for {record}/{metric}"
        error = _parameter_error(key, value)
        if error:
            return error
    return None


def _scope_error(record, case, metric, target, scope, inputs, args):
    if target != "simulation":
        return "unsupported target"
    if len(inputs) != 2:
        return "unsupported input dimension"
    population = record == "A+B"
    if scope != ("population" if population else "conditional"):
        return "unsupported scope for record"
    if metric not in (("mixture",) if population else _METHODS[case.model]):
        return "unsupported metric for record"
    if case.parameter and args.get(case.parameter) not in (None, case.value):
        return f"unsupported {case.parameter} for {record}"
    if metric == "zero_hits":
        if record != "A":
            return "zero_hits only supports A"
        if args.get("n") not in (None, 100):
            return "unsupported n"
    if metric == "mixture" and args.get("w") not in (None, 0, F(49, 100), _HALF, F(51, 100), 1):
        return "unsupported w"
    thresholds = _THRESHOLDS if metric == "zero_hits" else (*_THRESHOLDS, 0, 3)
    if args.get("t") is not None and args["t"] not in thresholds:
        return "unsupported t"
    if args.get("p") is not None:
        edge = 1 - _Q[record]
        eps = F(1, 1000)
        if args["p"] not in (_HALF, _LEVEL, edge - eps, edge, edge + eps):
            return "unsupported p"
    return None


def _conflict(record, metric, law, args):
    if metric == "sobol":
        # Nonzero correlation alone rules out independence, even without a full law.
        if args.get("r") or (law == "r2" and (record == "D强" or args.get("d"))):
            return "dependent inputs contradict independent sobol"
    if metric == "mixture":
        for key, reason in (("disjoint", "overlapping groups"), ("exhaustive", "incomplete groups"),
                            ("aligned", "unaligned units or response")):
            if args.get(key) is False:
                return reason
    if args.get("design") in ("quota", "correlated"):
        return "non-independent design contradicts iid zero_hits"
    return None


def _rank(pair):
    x, z = pair
    if x == z:
        return [["X", "Z"]]
    return [["X"], ["Z"]] if x > z else [["Z"], ["X"]]


def _sobol(total, vx, vz):
    interaction = total - vx - vz
    values = dict(V=total, raw=(vx, vz, interaction), S=None, S_XZ=None, ST=None)
    if total:
        values.update(S=(vx / total, vz / total), S_XZ=interaction / total,
                      ST=((vx + interaction) / total, (vz + interaction) / total))
    return values


def _shapley(total, vx, vz):
    forward = (vx, total - vx)
    values = dict(V=total, v_X=vx, v_Z=vz, delta_XZ=forward, delta_ZX=None, phi=None)
    if vz is not None:
        reverse = (total - vz, vz)
        values["delta_ZX"] = reverse
        values["phi"] = tuple((a + b) / (2 * total) for a, b in zip(forward, reverse))
    return values


def _t_variance(q):
    return _VAR_X2 + 4 * q * (1 - q)


def _response(record, model, metric, args):
    """Mean, variance and variances of the conditional means."""
    mean, total, vx, vz = _MEAN_X2, _VAR_X2, _VAR_X2, F(0)
    covariance = None
    if model == "L-v1":
        r = covariance = args["r"]
        mean, total = F(0), 5 + 4*r
        vx, vz = (1 + 2*r)**2, (2 + r)**2
    elif model == "P-v1":
        total += args["b"]**2 * _MEAN_X2**2
    elif model == "T-v1":
        q = args["q"]
        mean, total = mean + 2*q, _t_variance(q)
        vz = 4*q*(1-q)
    else:
        covariance = F(0)
        if record == "D强":
            vz = total
        elif record == "D未知":
            vz = None
        else:
            vz = (2 * args["d"] / 15)**2 * F(1, 5)
    if metric == "moments":
        values = dict(mean=mean, V=total)
        if covariance is not None:
            values["covariance"] = covariance
        return values
    if metric == "shapley":
        return _shapley(total, vx, vz)
    return _sobol(total, vx, vz)


def _root(square):
    root = F(isqrt(square.numerator), isqrt(square.denominator))
    if root**2 != square:
        raise ArithmeticError("non-rational root outside the r2 construction")
    return root


def _survival(t):
    """P(X² > t) at the admitted event cuts."""
    if t <= 0:
        return F(1)
    return F(0) if t >= 1 else 1 - _root(t)


def _event_probabilities(q, t):
    a, b = _survival(t), _survival(t - 2)
    return (1-q)*a + q*b, a, b


def _event(q, t):
    pi, a, b = _event_probabilities(q, t)
    # Given X the two exceedance sets are nested; intersection has mass a.
    vx = (1-q)**2*a + q**2*b + 2*q*(1-q)*a - pi**2
    vz = q*(1-q)*(b-a)**2
    return dict(pi=pi, **_sobol(pi*(1-pi), vx, vz))


def _tail(q, z):
    return int(abs(z) > 1-q)


def _quantile(q, p):
    edge = 1 - q
    if p < edge:
        return dict(Q=(p / edge)**2, branch="LOW")
    if p == edge:
        return dict(Q=F(1), branch="PLATEAU")
    return dict(Q=2 + ((p - edge) / q)**2, branch="HIGH")


def _positive_part(s):
    """E[(s-X²)+]. Interior arguments are rational squares by construction."""
    if s <= 0:
        return F(0)
    return s - _MEAN_X2 if s >= 1 else 2*s*_root(s)/3


def _loss(q, p):
    values = _quantile(q, p)
    a = values["Q"]
    r0 = (p*(_MEAN_X2 + 2*q - a) + (1-q)*_positive_part(a)
          + q*_positive_part(a - 2))
    rx, rz = 2*min(p*q, (1-p)*(1-q)), (p-p**3)/3
    # Store the two rules as coefficients, evaluable without callables.
    rules = dict(x_squared_offset=2*int(p > 1-q), z_tail_cut=1-q, z_offset=p**2)
    return dict(values, rules=rules, R0=r0, R_X=rx, R_Z=rz, G=((r0-rx)/r0, (r0-rz)/r0))


def conditional_quantiles(rules, x, z):
    """Evaluate a successful quantile_loss result's rules, in (X,Z) order."""
    for key, value in (("x", x), ("z", z)):
        if value is None or _parameter_error(key, value):
            raise ValueError(f"{key} must be an exact number in [-1,1]")
    return (x**2 + rules["x_squared_offset"],
            rules["z_offset"] + 2*int(abs(z) > rules["z_tail_cut"]))


def _mixture(w):
    a, b = _Q["A"], _Q["B"]
    q = w*a + (1-w)*b
    within = w*_t_variance(a) + (1-w)*_t_variance(b)
    between = 4*w*(1-w)*(a-b)**2
    return dict(q=q, mean=_MEAN_X2+2*q, within=within, between=between, V=within+between,
                pi=tuple(_event_probabilities(q, t)[0] for t in _THRESHOLDS),
                **_quantile(q, _LEVEL))


def _calculate(record, model, metric, args):
    if metric in ("moments", "sobol", "shapley"):
        return _response(record, model, metric, args)
    if metric == "mixture":
        return _mixture(args["w"])
    q = args["q"]
    if metric == "point":
        i = _tail(q, args["z"])
        y = args["x"]**2 + 2*i
        return dict(I=i, Y=y, J=int(y > args["t"]))
    if metric == "event":
        return _event(q, args["t"])
    if metric == "zero_hits":
        pi = _event_probabilities(q, args["t"])[0]
        return dict(pi=pi, zero=(1-pi)**args["n"])
    if metric == "quantile":
        return _quantile(q, args["p"])
    return _loss(q, args["p"])


def _groups(law, target, inputs):
    """Conditional questions require no population evidence, even at w=0 or 1."""
    def group(name):
        def ask(metric, **params):
            return evaluate(name, metric, model="T-v1", law=law, target=target,
                            inputs=inputs, **params)

        return dict(moments=ask("moments"), sobol=ask("sobol"),
                    events=tuple(ask("event", t=t) for t in _THRESHOLDS),
                    quantile=ask("quantile", p=_LEVEL))

    return {name: group(name) for name in _Q}


def evaluate(record, metric, *, model, law=None, target="simulation", scope="conditional",
             inputs=("X", "Z"), **params):
    """Evaluate one metric. law='r2' explicitly asserts only the named §4 evidence.

    Use record='A+B', scope='population' for mixture. No implicit weights, group
    properties or sampling design. All numerical vectors have fixed (X,Z) order.
    """
    case = _CASES.get(record) if isinstance(record, str) else None
    if case and case.parameter and law == "r2":
        params.setdefault(case.parameter, case.value)
    basis = case.basis if case and law == "r2" else None
    result = dict(record=record, condition=record, model=model, metric=metric,
                  target=target, scope=scope, inputs=inputs, params=params, unit="1",
                  support=case.support if case else None, response="Y (single raw scalar)",
                  assumptions=dict(law=law, basis=basis), values=None, ranking=None)
    if record == "A+B" and metric == "mixture" and case and model == case.model:
        result["groups"] = _groups(law, target, inputs)
        result["assumptions"].update(p=_LEVEL, thresholds=_THRESHOLDS, q=dict(_Q) if basis else None)
    reason = _domain(record, case, model, metric, target, scope, inputs, law, params)
    if reason:
        return dict(result, status="INVALID_DOMAIN", reason=reason)
    reason = _scope_error(record, case, metric, target, scope, inputs, params)
    if reason:
        return dict(result, status="OUT_OF_SCOPE", reason=reason)
    reason = _conflict(record, metric, law, params)
    if reason:
        return dict(result, status="INCOMPATIBLE", reason=reason)

    missing = [] if basis else ["input law"]
    required = _METRICS[metric]
    if basis and case.parameter:
        required += (case.parameter,)
    missing.extend(k for k in required if params.get(k) is None)
    if params.get("design") == "unknown":
        missing.append("design")
    if metric == "sobol" and record == "D未知":
        missing.append("independence")
    if missing:
        return dict(result, status="MISSING_EVIDENCE", reason="missing " + ", ".join(missing))

    args = {k: F(v) if type(v) is int and k != "n" else v for k, v in params.items()}
    values = result["values"] = _calculate(record, model, metric, args)
    if metric == "shapley" and values["v_Z"] is None:
        return dict(result, status="UNIDENTIFIABLE", reason="joint law does not identify v_Z")
    if metric in ("event", "sobol") and not values["V"]:
        return dict(result, status="DEGENERATE", reason="V=0 prevents normalization")
    ranked = {k: _rank(values[k]) for k in ("S", "ST", "phi", "G") if k in values}
    return dict(result, status="OK", reason=None, ranking=ranked or None)
