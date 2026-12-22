"""Single-score inversion for UQ-SAMPLE-02-v1-plan01, not batch validation."""

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Result:
    """Bracket for the inversion endpoint. Only hi is a rate upper limit."""

    lo: Fraction
    hi: Fraction
    complete: bool
    calls: int


def _integer(name, value):
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer (not bool)")


def _prefix(q, n, stop):
    """Sum coefficients through stop of Q**n using Q R' = n Q' R."""
    degree = len(q) - 1
    lags = [(j, c) for j, c in enumerate(q) if j and c]
    history = [0] * degree
    total = history[0] = q[0] ** n
    for ell in range(1, stop + 1):
        numerator = 0
        for j, c in lags:
            if j > ell:
                break
            numerator += ((n + 1) * j - ell) * c * history[(ell - j) % degree]
        coefficient, remainder = divmod(numerator, ell * q[0])
        if remainder or coefficient < 0:
            raise ArithmeticError("invalid polynomial coefficient")
        history[ell % degree] = coefficient
        total += coefficient
    return total


def _counts(block, n, s):
    first = next(i for i, c in enumerate(block) if c)
    last = len(block) - 1
    while not block[last]:
        last -= 1
    u = s - n * first
    span = n * (last - first)
    if u < 0:
        return 0, 1
    if u >= span:
        return 1, 1
    q = block[first:last + 1]
    denominator = sum(q) ** n
    if u + 1 <= span - u:
        return _prefix(q, n, u), denominator
    # Reverse only the strict complement; ties belong to the left tail.
    return denominator - _prefix(q[::-1], n, span - u - 1), denominator


def tail(block, n, s):
    """Exact P(sum <= s) for n iid draws from integer masses indexed by score."""
    if type(block) is not tuple:
        raise TypeError("block must be a tuple")
    _integer("n", n)
    _integer("s", s)
    for c in block:
        _integer("mass", c)
    if not any(block) or any(c < 0 for c in block):
        raise ValueError("need nonnegative masses with positive sum")
    if n < 1:
        raise ValueError("n must be positive")
    return Fraction(*_counts(block, n, s))


class _Exhausted(Exception):
    """An undecided point remains, not a failed tail comparison."""


@dataclass
class _Search:
    n: int
    s: int
    budget: int
    calls: int = 0

    def feasible(self, block):
        if self.calls >= self.budget:
            raise _Exhausted
        numerator, denominator = _counts(block, self.n, self.s)
        self.calls += 1
        return 20 * numerator >= denominator


def _bisect(search, scale):
    left, right = 0, scale + 1
    while right - left > 1:
        mid = (left + right) // 2
        if search.feasible((scale - mid, mid)):
            left = mid
        else:
            right = mid
    return Fraction(left, scale)


def _scan(search, scale, a, paired):
    i, j, best = 0, scale, 0
    while i <= scale and j >= 0:
        if paired:
            # Equal weights: single and double hits, not two marginals.
            if i + j > scale:
                j -= 1
                continue
            block = (scale - i - j, i, j)
            objective = i + 2 * j
        else:
            # Independent strata: combine the two single-hit terms when a=1.
            block = [0] * (a + 2)
            block[0] = (scale - i) * (scale - j)
            block[1] = (scale - i) * j
            block[a] += i * (scale - j)
            block[a + 1] = i * j
            objective = a * i + j
        if search.feasible(block):
            best = max(best, objective)
            i += 1
        else:
            j -= 1
    return Fraction(best, (a + 1) * scale)


def _lines(scale):
    # Yield (fixed x numerator or None for x=y, z numerator), denominator D.
    for j in range(scale + 1):
        yield None, 32 * j
    for i in range(scale + 1):
        for j in range(i + 1):
            yield 32 * i, 32 * j


def _weighted_pairs(search, scale):
    # Work in 8H units: 10D*theta = X + 8Y + Z, D=32*scale.
    d = 32 * scale
    units = 10 * d
    factor = {50: 4, 200: 2, 800: 1}.get(search.n)
    low, cap = Fraction(0), Fraction(1)
    if factor is not None:
        t = Fraction(search.s, 10 * search.n)
        low = max(low, t - Fraction(41 * factor, 10000))
        cap = min(cap, t + Fraction(44 * factor, 1000))
    best = low * units
    ceiling = cap * units
    for x, z in _lines(scale):
        if x is None:
            offset, slope, end = z, 9, d
        else:
            offset, slope, end = x + z, 8, x
        start = max(z, (best - offset) // slope + 1)
        stop = min(end, (ceiling - offset) // slope)
        for y in range(start, stop + 1):
            actual_x = y if x is None else x
            block = (d - actual_x, actual_x - y) + (0,) * 7 + (y - z, z)
            try:
                if not search.feasible(block):
                    break
            except _Exhausted:
                # Retain the current suffix and every future whole line.
                # The final ordinary line X=Z=D has maximum 1, so R=1
                # bounds this union and the live certificate clips to cap.
                return Result(best / units, cap, False, search.calls)
            best = Fraction(offset + slope * y)
    lo = best / units
    return Result(lo, min(cap, lo + Fraction(9, 40 * scale)), True, search.calls)


def upper(design, N, s, *, a, scale, budget):
    """Bracket max theta subject to P(T <= s) >= 1/20 for a fixed design.

    I/M count hits in N iid rows. S/C score a*K_A + K_B for N/2 rows
    per stratum or N/2 iid pairs. The caller must establish batch validity.
    Budget counts exact tail decisions, not coordinate checks or time.
    """
    if type(design) is not str:
        raise TypeError("design must be a string")
    if design not in ("I", "M", "S", "C"):
        raise ValueError("unknown design")
    for name, value in (("N", N), ("s", s), ("scale", scale), ("budget", budget)):
        _integer(name, value)
    if design != "I" or a is not None:
        _integer("a", a)
        if design == "I" or a not in (1, 9):
            raise ValueError("incompatible weight")
    if N < 1 or scale < 1 or budget < 0:
        raise ValueError("need positive N and scale, nonnegative budget")
    iid = design in ("I", "M")
    if not iid and N % 2:
        raise ValueError("S and C require even N")
    n = N if iid else N // 2
    maximum = N if iid else (a + 1) * n
    # Largest possible K_A leaves the smallest nonnegative residual K_B.
    if not 0 <= s <= maximum or (not iid and s - a * min(n, s // a) > n):
        raise ValueError("unreachable score")
    if s == maximum:
        return Result(Fraction(1), Fraction(1), True, 0)

    search = _Search(n, s, budget)
    if design == "C" and a == 9:
        return _weighted_pairs(search, scale)
    try:
        lo = _bisect(search, scale) if iid else _scan(search, scale, a, design == "C")
    except _Exhausted:
        return Result(Fraction(0), Fraction(1), False, search.calls)
    error = Fraction(3, 2 * scale) if design == "C" else Fraction(1, scale)
    return Result(lo, min(Fraction(1), lo + error), True, search.calls)
